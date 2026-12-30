"""When a customer wants a person: the list of answers to fix."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.client import Ai, AiError
from app.ai.hide import hide_private_details
from app.assistant import team_answer
from app.models import Message, Problem, Rule
from app.rules import rules_for
from app.search import similar_problems

# From this likeness, two questions go in the same group. Chosen with the numbers in evals/results.
SAME_QUESTION = 0.5

WHY = {"not_found": "missing", "failed": "failed"}


def ask_a_person(session: Session, ai: Ai, message: Message) -> None:
    """Join a group of similar questions, or start a new one."""
    try:
        vector = ai.embed([hide_private_details(message.question)])[0]
    except AiError:
        vector = None

    message.rating = "asked"
    near = similar_problems(session, message.client, vector, limit=1) if vector else []
    if near and near[0][1] >= SAME_QUESTION:
        problem = near[0][0]
        # If the approved answer did not help, a person looks at it again.
        problem.is_open = True
        message.problem_id = problem.id
    else:
        problem = own_problem(session, message)
        problem.embedding, problem.embedding_model = vector, ai.embedding_model if vector else None


def own_problem(session: Session, message: Message) -> Problem:
    """A new group with only this question."""
    answer = message.answer
    problem = Problem(
        insurance_version_id=message.client.policy.insurance_version_id,
        question=message.question,
        why=WHY.get(answer["kind"], "asked"),
        ai_title=answer["title"],
        ai_text=answer["text"],
        rules=[source["ref"] for source in answer["sources"]],
        marks=[mark for source in answer["sources"] for mark in source["marks"]],
    )
    session.add(problem)
    session.flush()
    message.problem_id = problem.id
    return problem


def approve(session: Session, problem: Problem, text: str) -> None:
    """Save the answer of a person, and send it to the customers who asked."""
    problem.approved_text = text.strip()
    problem.approved_at = datetime.now(UTC)
    problem.is_open = False

    waiting: dict[str, Message] = {}
    for message in askers(session, problem):
        if not message.is_answered:
            waiting[message.client_id] = message
            message.is_answered = True
    for message in waiting.values():
        rules = [rule for rule in rules_for(session, message.client) if rule.ref in problem.rules]
        answer = team_answer(problem, rules)
        answer.title = f"{message.client.first_name}, our team has answered you"
        session.add(Message(client_id=message.client_id, question="", answer=answer.model_dump(mode="json")))


def askers(session: Session, problem: Problem) -> list[Message]:
    return list(session.scalars(select(Message).where(Message.problem_id == problem.id).order_by(Message.id)))


def problem_rules(session: Session, problem: Problem) -> list[Rule]:
    """The rules behind a problem: from the contract version of the people who asked."""
    refs = [ref.split(":") for ref in problem.rules]
    found = []
    for document_id, number in refs:
        for rule in session.scalars(select(Rule).where(Rule.number == number)):
            right_version = document_id != "insurance" or rule.version_id == problem.insurance_version_id
            if rule.version.document_id == document_id and right_version:
                found.append(rule)
    return found
