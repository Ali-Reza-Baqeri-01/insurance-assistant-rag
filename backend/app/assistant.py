"""How a question becomes an answer."""

import logging
from dataclasses import dataclass, field
from datetime import date
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.checks import find_mistakes, find_words
from app.ai.client import Ai, AiError
from app.ai.hide import hide_private_details
from app.ai.prompts import ANSWER, FIRST_LOOK, FULL_READ, SUGGEST, UNDERSTAND, question_text
from app.ai.shapes import Draft, Understood
from app.models import Client, ConnectionStep, Invoice, Problem, Rule
from app.plan import NoRuleFits, build_plan, plan_answer
from app.rules import can_concern, last_day_to_cancel, next_renewal, rules_for, sections_for, source
from app.schemas import Answer, InvoiceOut
from app.search import find_rules, similar_problems
from app.text import euro, long_date

log = logging.getLogger(__name__)

NOT_FOUND = Answer(
    kind="not_found",
    made_by="ai",
    tone="depends",
    title="Not in your documents",
    text="I found nothing about this in your documents, so I won’t guess.",
)
HELP = Answer(
    kind="help",
    made_by="code",
    tone="info",
    title="I can help with your home insurance",
    text="Ask me what is covered, how to cancel, or when you get your money back.",
)
FAILED = Answer(
    kind="failed",
    made_by="code",
    tone="depends",
    title="I can’t answer this now",
    text="I have no answer that I can trust at the moment. A person can help you.",
)


@dataclass
class Reading:
    """Everything that happened between the question and the draft. The evaluation looks inside."""

    rules: list[Rule] = field(default_factory=list)
    depth: Literal["quick", "full"] = "quick"
    draft: Draft | None = None
    approved: Problem | None = None
    tries: int = 0
    # The first look, when it was not enough.
    first: "Reading | None" = None

    @property
    def is_good_enough(self) -> bool:
        """It passed the checks. "It depends" is fine too: in our tests, reading more almost never changed it."""
        return self.draft is not None and self.draft.verdict not in ("not_found", "unsure")


def reply(session: Session, ai: Ai, client: Client, question: str) -> Answer:
    # The AI service never sees the original text, or the name of the customer.
    safe = hide_private_details(question)
    try:
        understood = ai.ask("understand", UNDERSTAND, safe, Understood, question=safe)
        if understood.kind == "money_back":
            return money_back(session, client)
        if understood.kind == "price":
            return price_history(session, client)
        if understood.kind == "other":
            return HELP
        return to_answer(read_contract(session, ai, client, safe, understood.search))
    except AiError as error:
        log.warning("No AI answer: %s", error)
        return FAILED


def money_back(session: Session, client: Client) -> Answer:
    """No AI here: code chooses the rules and does the maths."""
    steps = list(session.scalars(select(ConnectionStep)))
    try:
        return plan_answer(build_plan(client, steps, rules_for(session, client)))
    except NoRuleFits as error:
        log.warning("No plan: %s", error)
        return FAILED


def price_history(session: Session, client: Client) -> Answer:
    """No AI here either: the amounts come from the invoices."""
    invoices = list(session.scalars(select(Invoice).where(Invoice.client_id == client.id).order_by(Invoice.month)))
    changes = [(old, new) for old, new in zip(invoices, invoices[1:], strict=False) if old.cents != new.cents]
    if changes:
        old, new = changes[-1]
        up = new.cents > old.cents
        title = f"Your price went {'up' if up else 'down'} in {new.month:%B %Y}"
        text = (
            f"Your monthly price went from {euro(old.cents)} to {euro(new.cents)}. "
            f"That is {euro(abs(new.cents - old.cents))} {'more' if up else 'less'} each month."
        )
    else:
        title = "Your price has not changed"
        text = f"You have paid {euro(invoices[-1].cents)} each month since {invoices[0].month:%B %Y}."
    rule = next(rule for rule in rules_for(session, client) if rule.ref == "insurance:4.2")
    return Answer(
        kind="price",
        made_by="code",
        tone="info",
        title=title,
        text=text,
        sources=[source(rule, ["once a year, on the renewal date"])],
        invoices=[InvoiceOut(month=invoice.month, cents=invoice.cents) for invoice in invoices],
    )


def read_contract(session: Session, ai: Ai, client: Client, question: str, search: str) -> Reading:
    """RAG: find the rules, let the AI write with them, then check what it wrote.

    The first look is cheap: the summaries, and the few rules that the search found. If that is not enough,
    the AI reads all the documents. "search" is the question in clear English, so a question in Italian
    finds the English rules.
    """
    try:
        vector = ai.embed([search])[0]
    except AiError as error:
        log.warning("Searching only by words: %s", error)
        vector = None
    approved = approved_answers(session, client, vector)

    first = _read(session, ai, client, question, "answer", find_rules(session, client, search, vector), approved)
    if first.is_good_enough:
        return first
    try:
        full = _read(session, ai, client, question, "full_answer", _all_rules(session, client), approved)
    except AiError as error:
        log.warning("Could not read all the documents: %s", error)
        # An unsure draft is no answer. "Not found" still is.
        if first.draft and first.draft.verdict == "unsure":
            first.draft = None
        return first
    full.first = first
    return full


def suggest_answer(session: Session, ai: Ai, client: Client, question: str) -> Reading:
    """A draft for the admin. The first answer was not good, so the AI reads everything."""
    return _read(session, ai, client, question, "suggest", _all_rules(session, client), {})


# What each reading adds to the instructions.
INSTRUCTIONS = {
    "answer": ANSWER + FIRST_LOOK,
    "full_answer": ANSWER + FULL_READ,
    "suggest": ANSWER + FULL_READ + SUGGEST,
}


def _read(
    session: Session,
    ai: Ai,
    client: Client,
    question: str,
    purpose: str,
    rules: list[Rule],
    approved: dict[str, Problem],
) -> Reading:
    """Ask the AI, check the answer, and ask once more if it has mistakes."""
    is_first_look = purpose == "answer"
    reading = Reading(rules=rules, depth="quick" if is_first_look else "full")
    facts = contract_facts(client, rules, rules_for(session, client))
    summaries = sections_for(session, client) if is_first_look else []
    rule_texts = {rule.ref: f"{rule.title}: {rule.text}" for rule in rules}

    mistakes: list[str] = []
    for _ in range(2):
        reading.tries += 1
        user = question_text(
            question,
            summaries=[(section.version.document.name, section.title, section.summary) for section in summaries],
            rules=[(rule.ref, rule.title, rule.text) for rule in rules],
            facts=facts,
            approved=[(key, problem.question, problem.approved_text) for key, problem in approved.items()],
            mistakes=mistakes,
        )
        draft = ai.ask(purpose, INSTRUCTIONS[purpose], user, Draft, question=question)
        mistakes = find_mistakes(draft, rule_texts, facts, set(approved), question, is_last=not is_first_look)
        if not mistakes:
            reading.draft = draft
            reading.approved = approved.get(draft.approved_answer) if draft.approved_answer else None
            return reading
        log.warning("Answer rejected: %s", mistakes)
    return reading


def _all_rules(session: Session, client: Client) -> list[Rule]:
    return [rule for rule in rules_for(session, client) if can_concern(rule, client)]


def to_answer(reading: Reading) -> Answer:
    draft = reading.draft
    if draft is None:
        return FAILED
    if reading.approved:
        return team_answer(reading.approved, [rule for rule in reading.rules if rule.ref in reading.approved.rules])
    if draft.verdict == "not_found":
        return NOT_FOUND.model_copy(update={"depth": reading.depth})
    return Answer(
        kind="rules",
        made_by="ai",
        tone=draft.verdict,
        title=draft.title.strip().rstrip("."),
        text=draft.answer.strip(),
        sources=quoted_sources(draft, reading.rules),
        depth=reading.depth,
    )


def quoted_sources(draft: Draft, rules: list[Rule]) -> list:
    by_ref = {rule.ref: rule for rule in rules}
    quotes: dict[str, list] = {}
    for quote in draft.quotes:
        quotes.setdefault(quote.rule, []).append(quote)
    return [
        source(
            by_ref[ref],
            marks=[words for quote in group if (words := find_words(quote.words, by_ref[ref].text))],
            why=" ".join(quote.why.strip() for quote in group),
        )
        for ref, group in quotes.items()
    ]


def team_answer(problem: Problem, rules: list[Rule]) -> Answer:
    """The words of our team, exactly as a person approved them."""
    return Answer(
        kind="team",
        made_by="person",
        tone="info",
        title="Answer from our team",
        text=problem.approved_text,
        sources=[source(rule) for rule in rules],
    )


def approved_answers(session: Session, client: Client, vector: list[float] | None) -> dict[str, Problem]:
    """The approved answers closest to the question. The AI decides if one of them really fits."""
    if not vector:
        return {}
    near = [problem for problem, _ in similar_problems(session, client, vector, limit=10)]
    fixed = [problem for problem in near if problem.approved_text and not problem.is_open]
    return {f"A{number}": problem for number, problem in enumerate(fixed[:3], start=1)}


def contract_facts(client: Client, sent: list[Rule], rules: list[Rule]) -> list[str]:
    """What the rules need to know about this customer. The dates are only for questions about the end or the price."""
    zone = f"The home of this customer is in the {client.zone} zone."
    if not any(rule.topic in ("Ending", "Costs") for rule in sent):
        return [zone]
    today = date.today()
    days = next(rule.value["days_to_cancel"] for rule in rules if "days_to_cancel" in rule.value)
    cancel_by = last_day_to_cancel(client.policy, days, today)
    renews = next_renewal(client.policy, today)
    return [
        zone,
        f"The contract was signed on {long_date(client.policy.signed)}.",
        f"The next renewal date is {long_date(renews)}.",
        f"The last day to write to us to end it on that date {'is' if cancel_by >= today else 'was'} "
        f"{long_date(cancel_by)}.",
    ]
