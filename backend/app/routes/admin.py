"""The admin side. The demo has no login, so it must hold only made-up data."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.client import Ai, AiError
from app.ai.hide import hide_private_details
from app.assistant import quoted_sources, suggest_answer
from app.db import get_session
from app.models import Client, ConnectionStep, Message, Problem, Rule
from app.plan import NoRuleFits, build_plan, order_warnings, plan_answer
from app.problems import approve, askers, own_problem, problem_rules
from app.routes.shared import client_name, get_ai
from app.rules import fits, rules_for, source
from app.schemas import (
    ApprovedAnswerIn,
    Asker,
    ClientDetail,
    ClientRow,
    Connections,
    ConnectionsIn,
    ConnectionStepOut,
    Fact,
    NextVersionIn,
    Plan,
    ProblemOut,
    RuleIn,
    StepRule,
    Suggestion,
)
from app.text import euro

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/clients")
def read_clients(session: Session = Depends(get_session)) -> list[ClientRow]:
    return [_row(session, client) for client in _clients(session)]


@router.get("/clients/{client_id}")
def read_client(client_id: str, session: Session = Depends(get_session)) -> ClientDetail:
    client = session.get(Client, client_id)
    if client is None:
        raise HTTPException(404, "This client does not exist")
    plan = _plan(session, client)
    rules = [rule for rule in rules_for(session, client) if fits(rule, client)]
    value = {name: found for rule in rules for name, found in rule.value.items()}
    low, high = value["working_days"]
    visit = "Needed" if plan and plan.office_visit else "Not needed"
    return ClientDetail(
        client=client_name(client),
        repair_bill=euro(client.claim.repair_bill_cents),
        facts=[
            Fact(label="Home", value=f"{client.city}, {client.zone} zone", detail=f"We pay {value['pay_percent']}%"),
            Fact(label="Citizenship", value=client.citizenship, detail=f"Papers: {', '.join(value['papers']).lower()}"),
            Fact(label="Bank", value=client.bank, detail=f"{low} to {high} working days"),
            Fact(
                label="Office visit",
                value=visit,
                detail=f"Payment: {euro(plan.pays_back_cents)}" if plan else "No payment calculated",
            ),
        ],
        answer=plan_answer(plan) if plan else None,
    )


@router.get("/connections")
def read_connections(session: Session = Depends(get_session)) -> Connections:
    steps = list(session.scalars(select(ConnectionStep).order_by(ConnectionStep.position)))
    results = [_row(session, client) for client in _clients(session)]
    stuck = [f"No rule fits {row.client.name}, so there is no answer for them." for row in results if not row.pays_back]
    return Connections(
        steps=[_step(session, step) for step in steps], warnings=order_warnings(steps) + stuck, results=results
    )


@router.put("/connections")
def save_connections(body: ConnectionsIn, session: Session = Depends(get_session)) -> Connections:
    steps = {step.key: step for step in session.scalars(select(ConnectionStep))}
    if sorted(step.key for step in body.steps) != sorted(steps):
        raise HTTPException(422, "Send every step once")
    for position, wanted in enumerate(body.steps):
        steps[wanted.key].position, steps[wanted.key].is_on = position, wanted.is_on
    session.commit()
    return read_connections(session)


@router.patch("/rules/{rule_id}")
def change_rule(rule_id: int, body: RuleIn, session: Session = Depends(get_session)) -> Connections:
    rule = session.get(Rule, rule_id)
    if rule is None or "pay_percent" not in rule.value:
        raise HTTPException(404, "This rule has no percentage")
    rule.value = {**rule.value, "pay_percent": body.pay_percent}
    session.commit()
    return read_connections(session)


@router.get("/problems")
def read_problems(session: Session = Depends(get_session)) -> list[ProblemOut]:
    problems = session.scalars(select(Problem).order_by(Problem.is_open.desc(), Problem.id))
    return [_problem(session, problem) for problem in problems]


@router.post("/problems/{problem_id}/suggest")
def suggest(problem_id: int, session: Session = Depends(get_session), ai: Ai = Depends(get_ai)) -> Suggestion:
    """A draft for the admin. It is not saved, and nobody receives it."""
    problem = _find_problem(session, problem_id)
    # Somebody who signed the version of the contract that this problem is about.
    client = next(c for c in _clients(session) if c.policy.insurance_version_id == problem.insurance_version_id)
    try:
        question = hide_private_details(problem.question)
        reading = suggest_answer(session, ai, client, question)
    except AiError as error:
        raise HTTPException(503, "The AI is not available now. You can still write the answer.") from error
    if reading.draft is None:
        raise HTTPException(503, "The AI made no answer that passed our checks. Please write it yourself.")
    return Suggestion(text=reading.draft.answer, sources=quoted_sources(reading.draft, reading.rules))


@router.post("/problems/{problem_id}/answer")
def save_answer(problem_id: int, body: ApprovedAnswerIn, session: Session = Depends(get_session)) -> ProblemOut:
    problem = _find_problem(session, problem_id)
    if len(body.text.strip()) < 10:
        raise HTTPException(422, "The answer is too short")
    approve(session, problem, body.text)
    session.commit()
    return _problem(session, problem)


@router.post("/problems/{problem_id}/split/{message_id}")
def split(problem_id: int, message_id: int, session: Session = Depends(get_session)) -> ProblemOut:
    """The groups are made by likeness, which can be wrong. The admin can give a question its own place."""
    message = session.get(Message, message_id)
    if message is None or message.problem_id != problem_id or message.is_answered:
        raise HTTPException(404, "This question is not waiting in this group")
    problem = own_problem(session, message)
    session.commit()
    return _problem(session, problem)


@router.patch("/problems/{problem_id}")
def mark_for_next_version(problem_id: int, body: NextVersionIn, session: Session = Depends(get_session)) -> ProblemOut:
    problem = _find_problem(session, problem_id)
    problem.fix_in_next_version = body.fix_in_next_version
    session.commit()
    return _problem(session, problem)


def _clients(session: Session) -> list[Client]:
    return list(session.scalars(select(Client).order_by(Client.position)))


def _plan(session: Session, client: Client) -> Plan | None:
    try:
        return build_plan(client, list(session.scalars(select(ConnectionStep))), rules_for(session, client))
    except NoRuleFits:
        return None


def _row(session: Session, client: Client) -> ClientRow:
    plan = _plan(session, client)
    return ClientRow(
        client=client_name(client),
        repair_bill=euro(client.claim.repair_bill_cents),
        pays_back=euro(plan.pays_back_cents) if plan else None,
        office_visit=bool(plan and plan.office_visit),
    )


# What each step shows about its rules: the value it needs, and how to write it.
STEP_VALUES = {
    "first": ("customer_pays_first_cents", euro),
    "cover": ("pay_percent", lambda percent: f"{percent}%"),
    "visit": ("papers", ", ".join),
    "check": ("account_check", lambda _: "Account in their name"),
    "money": ("working_days", lambda days: f"{days[0]} to {days[1]} working days"),
}


def _step(session: Session, step: ConnectionStep) -> ConnectionStepOut:
    name, write = STEP_VALUES[step.key]
    rules = [
        rule
        for rule in session.scalars(select(Rule).order_by(Rule.id))
        if rule.version.document_id == step.document_id and rule.version.number == 1 and name in rule.value
    ]
    return ConnectionStepOut(
        key=step.key,
        document=step.document_id,
        document_name=step.document.name,
        question=step.question,
        is_on=step.is_on,
        rules=[
            StepRule(
                id=rule.id,
                when=rule.title if rule.conditions else "Everyone",
                then=write(rule.value[name]),
                percent=rule.value.get("pay_percent"),
            )
            for rule in rules
        ],
    )


def _find_problem(session: Session, problem_id: int) -> Problem:
    problem = session.get(Problem, problem_id)
    if problem is None:
        raise HTTPException(404, "This problem does not exist")
    return problem


def _problem(session: Session, problem: Problem) -> ProblemOut:
    messages = askers(session, problem)
    return ProblemOut(
        id=problem.id,
        question=problem.question,
        why=problem.why,
        customers=problem.other_customers + len({message.client_id for message in messages}),
        contract_version=problem.version.number,
        askers=[
            Asker(
                message_id=message.id,
                client=client_name(message.client),
                question=message.question,
                is_waiting=not message.is_answered,
            )
            for message in messages
        ],
        ai_title=problem.ai_title,
        ai_text=problem.ai_text,
        sources=[
            source(rule, [mark for mark in problem.marks if mark in rule.text])
            for rule in problem_rules(session, problem)
        ],
        is_open=problem.is_open,
        approved_text=problem.approved_text,
        fix_in_next_version=problem.fix_in_next_version,
    )
