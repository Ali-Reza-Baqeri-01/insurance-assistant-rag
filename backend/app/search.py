"""Finds the rules for a question. This is the "R" (retrieval) in RAG."""

import logging

from sqlalchemy import cast, func, or_, select, text
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.orm import Session

from app.ai.client import Ai, AiError
from app.models import Client, Problem, Rule
from app.rules import can_concern, only_versions_of

log = logging.getLogger(__name__)

RULES_TO_SEND = 8

# A word that is in more than 1 of 10 rules is too common to help.
COMMON_SHARE = 0.1

# The words of the question, without endings ("bicycles" -> "bicycl"), that few rules have.
RARE_WORDS = text("""
    SELECT asked.word FROM unnest(tsvector_to_array(to_tsvector('english', :question))) AS asked(word)
    JOIN ts_stat('SELECT words FROM rules') AS used ON used.word = asked.word
    WHERE used.ndoc < :share * (SELECT count(*) FROM rules) AND asked.word ~ '^[a-z0-9]+$'
""")


def find_rules(session: Session, client: Client, question: str, vector: list[float] | None) -> list[Rule]:
    """Search by meaning and by words, then join the two lists."""
    by_meaning = search_by_meaning(session, client, vector) if vector else []
    return join_lists(by_meaning, search_by_words(session, client, question))[:RULES_TO_SEND]


def search_by_meaning(session: Session, client: Client, vector: list[float]) -> list[Rule]:
    # With a few hundred rules, PostgreSQL can compare all of them. Many thousands would need an index.
    query = only_versions_of(select(Rule), client).where(Rule.embedding.is_not(None))
    return _for_client(session.scalars(query.order_by(Rule.embedding.cosine_distance(vector))), client)


def search_by_words(session: Session, client: Client, question: str) -> list[Rule]:
    """Only rare words count. "Covered" is in many rules, so it says nothing about the topic."""
    rare = session.scalars(RARE_WORDS, {"question": question, "share": COMMON_SHARE}).all()
    if not rare:
        return []
    # "|" means: one of these words is enough.
    any_word = cast(" | ".join(f"'{word}'" for word in rare), TSQUERY)
    query = only_versions_of(select(Rule), client).where(Rule.words.op("@@")(any_word))
    return _for_client(session.scalars(query.order_by(func.ts_rank(Rule.words, any_word).desc(), Rule.id)), client)


def join_lists(*lists: list[Rule]) -> list[Rule]:
    """Reciprocal rank fusion: a rule gets points for being high in a list, and more if it is in both."""
    points: dict[int, float] = {}
    rules: dict[int, Rule] = {}
    for found in lists:
        for place, rule in enumerate(found[:RULES_TO_SEND], start=1):
            rules[rule.id] = rule
            points[rule.id] = points.get(rule.id, 0) + 1 / (60 + place)
    return sorted(rules.values(), key=lambda rule: points[rule.id], reverse=True)


def similar_problems(session: Session, client: Client, vector: list[float], limit: int) -> list[tuple[Problem, float]]:
    """Questions like this one, from customers with the same contract version. 1.0 means the same meaning."""
    distance = Problem.embedding.cosine_distance(vector)
    rows = session.execute(
        select(Problem, 1 - distance)
        .where(Problem.insurance_version_id == client.policy.insurance_version_id, Problem.embedding.is_not(None))
        .order_by(distance)
        .limit(limit)
    )
    return [(problem, likeness) for problem, likeness in rows]


def make_missing_vectors(session: Session, ai: Ai) -> None:
    """Give each new rule and problem its vector. Without vectors, search uses only words."""
    for table, words in (
        (Rule, lambda rule: f"{rule.topic}: {rule.title}. {rule.text}"),
        (Problem, lambda p: p.question),
    ):
        rows = list(
            session.scalars(
                select(table).where(or_(table.embedding.is_(None), table.embedding_model != ai.embedding_model))
            )
        )
        if not rows:
            continue
        try:
            vectors = ai.embed([words(row) for row in rows])
        except AiError as error:
            log.warning("No vectors for now: %s", error)
            # Vectors from another model cannot be compared with new questions.
            for row in rows:
                row.embedding = None
            session.commit()
            return
        for row, vector in zip(rows, vectors, strict=True):
            row.embedding, row.embedding_model = vector, ai.embedding_model
        session.commit()


def _for_client(rules, client: Client) -> list[Rule]:
    return [rule for rule in rules if can_concern(rule, client)]
