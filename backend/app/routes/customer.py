"""The customer side. Every route uses get_me, so a customer can only reach their own data."""

from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.client import Ai
from app.assistant import money_back, reply
from app.db import get_session
from app.models import Client, Document, Invoice, Message
from app.problems import ask_a_person
from app.routes.shared import client_name, get_ai, get_me
from app.rules import fits, last_day_to_cancel, next_renewal, rules_for, sections_for
from app.schemas import DocumentOut, InvoiceOut, Me, MessageOut, PolicyOut, QuestionIn, RatingIn, RuleOut, SectionOut
from app.text import euro

router = APIRouter(prefix="/api/me", tags=["customer"])


@router.get("")
def read_me(me: Client = Depends(get_me), session: Session = Depends(get_session)) -> Me:
    today, values = date.today(), {}
    for rule in rules_for(session, me):
        if rule.version.document_id == "insurance":
            values |= rule.value
    renews = next_renewal(me.policy, today)
    year = renews - renews.replace(year=renews.year - 1)
    days_left = (renews - today).days
    return Me(
        client=client_name(me),
        policy=PolicyOut(
            signed=me.policy.signed,
            version=me.policy.version.number,
            renews=renews,
            days_left=days_left,
            year_done_percent=round(100 * (1 - timedelta(days=days_left) / year)),
            cancel_by=last_day_to_cancel(me.policy, values["days_to_cancel"], today),
            pays_first=euro(values["customer_pays_first_cents"]),
            days_to_report=values["days_to_report"],
            days_to_cancel=values["days_to_cancel"],
        ),
    )


@router.get("/documents")
def read_documents(me: Client = Depends(get_me), session: Session = Depends(get_session)) -> list[DocumentOut]:
    rules, sections = rules_for(session, me), sections_for(session, me)
    # Some rules depend on the amount of the payment, so the plan is needed to know if they apply.
    plan = money_back(session, me).plan
    documents = []
    for document in session.scalars(select(Document).order_by(Document.position)):
        own = [rule for rule in rules if rule.version.document_id == document.id]
        documents.append(
            DocumentOut(
                id=document.id,
                name=document.name,
                tab=document.tab,
                about=document.about,
                version=own[0].version.number,
                sections=[
                    SectionOut(title=section.title, summary=section.summary)
                    for section in sections
                    if section.version.document_id == document.id
                ],
                rules=[
                    RuleOut(
                        ref=rule.ref,
                        number=rule.number,
                        topic=rule.topic,
                        title=rule.title,
                        text=rule.text,
                        tag=rule.tag,
                        tag_kind=rule.tag_kind,
                        applies=fits(rule, me, plan and plan.pays_back_cents) if rule.conditions else None,
                    )
                    for rule in own
                ],
            )
        )
    return documents


@router.get("/invoices")
def read_invoices(me: Client = Depends(get_me), session: Session = Depends(get_session)) -> list[InvoiceOut]:
    rows = session.scalars(select(Invoice).where(Invoice.client_id == me.id).order_by(Invoice.month))
    return [InvoiceOut(month=row.month, cents=row.cents) for row in rows]


@router.get("/messages")
def read_messages(me: Client = Depends(get_me), session: Session = Depends(get_session)) -> list[MessageOut]:
    return [
        _out(row) for row in session.scalars(select(Message).where(Message.client_id == me.id).order_by(Message.id))
    ]


@router.post("/messages", status_code=201)
def ask(
    body: QuestionIn, me: Client = Depends(get_me), session: Session = Depends(get_session), ai: Ai = Depends(get_ai)
) -> MessageOut:
    question = body.text.strip()
    if not question:
        raise HTTPException(422, "The question is empty")
    answer = reply(session, ai, me, question)
    message = Message(client_id=me.id, question=question, answer=answer.model_dump(mode="json"))
    session.add(message)
    session.commit()
    return _out(message)


@router.post("/messages/{message_id}/rating")
def rate(
    message_id: int,
    body: RatingIn,
    me: Client = Depends(get_me),
    session: Session = Depends(get_session),
    ai: Ai = Depends(get_ai),
) -> MessageOut:
    message = session.get(Message, message_id)
    # The same answer for "not yours" and "does not exist", so nobody learns which messages exist.
    if message is None or message.client_id != me.id or not message.question:
        raise HTTPException(404, "This message does not exist")
    if body.rating == "helps":
        message.rating = "helps"
    elif message.rating != "asked":
        ask_a_person(session, ai, message)
    session.commit()
    return _out(message)


def _out(message: Message) -> MessageOut:
    return MessageOut(id=message.id, question=message.question, answer=message.answer, rating=message.rating)
