"""What the API sends and receives. The frontend types are made from these classes."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class Source(BaseModel):
    """The rule behind an answer. "marks" are the exact words to highlight, "why" is what they mean for the question."""

    ref: str
    document: str
    label: str
    title: str
    topic: str
    text: str
    marks: list[str] = []
    why: str = ""


class PlanLine(BaseModel):
    label: str
    value: str
    is_total: bool = False


class PlanStep(BaseModel):
    key: str
    title: str
    text: str
    bring: list[str] = []
    sources: list[Source]


class Plan(BaseModel):
    pays_back_cents: int
    office_visit: bool
    lines: list[PlanLine]
    steps: list[PlanStep]


class InvoiceOut(BaseModel):
    month: date
    cents: int


class Answer(BaseModel):
    kind: Literal["plan", "price", "rules", "not_found", "team", "help", "failed"]
    # Who made the answer: normal code, the AI, or a person.
    made_by: Literal["code", "ai", "person"]
    tone: Literal["yes", "no", "depends", "info"]
    title: str
    text: str
    sources: list[Source] = []
    # How much the AI read: the summaries and the best rules, or every document. None when it read nothing.
    depth: Literal["quick", "full"] | None = None
    plan: Plan | None = None
    invoices: list[InvoiceOut] = []


class MessageOut(BaseModel):
    id: int
    # Empty when our team writes first.
    question: str
    answer: Answer
    rating: Literal["helps", "asked"] | None


class QuestionIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)


class RatingIn(BaseModel):
    rating: Literal["helps", "asked"]


class ClientName(BaseModel):
    id: str
    name: str
    first_name: str
    colour: str


class PolicyOut(BaseModel):
    signed: date
    version: int
    renews: date
    days_left: int
    year_done_percent: int
    cancel_by: date
    pays_first: str
    days_to_report: int
    days_to_cancel: int


class Me(BaseModel):
    client: ClientName
    policy: PolicyOut


class RuleOut(BaseModel):
    ref: str
    number: str
    topic: str
    title: str
    text: str
    tag: str | None
    tag_kind: Literal["yes", "no", "limit", "info"] | None
    # None when the rule is for everyone.
    applies: bool | None


class SectionOut(BaseModel):
    title: str
    summary: str


class DocumentOut(BaseModel):
    id: str
    name: str
    tab: str
    about: str
    version: int
    sections: list[SectionOut]
    rules: list[RuleOut]


class ClientRow(BaseModel):
    client: ClientName
    repair_bill: str
    pays_back: str | None
    office_visit: bool


class Fact(BaseModel):
    label: str
    value: str
    detail: str


class ClientDetail(BaseModel):
    client: ClientName
    repair_bill: str
    facts: list[Fact]
    # None when the rules leave the client without an answer.
    answer: Answer | None


class StepRule(BaseModel):
    id: int
    when: str
    then: str
    # Only the percentages can be changed here.
    percent: int | None


class ConnectionStepOut(BaseModel):
    key: str
    document: str
    document_name: str
    question: str
    is_on: bool
    rules: list[StepRule]


class Connections(BaseModel):
    steps: list[ConnectionStepOut]
    warnings: list[str]
    results: list[ClientRow]


class StepIn(BaseModel):
    key: str
    is_on: bool


class ConnectionsIn(BaseModel):
    """All the steps, in the new order."""

    steps: list[StepIn]


class RuleIn(BaseModel):
    pay_percent: int = Field(ge=0, le=100)


class Asker(BaseModel):
    message_id: int
    client: ClientName
    question: str
    is_waiting: bool


class ProblemOut(BaseModel):
    id: int
    question: str
    why: Literal["unclear", "wrong", "missing", "asked", "failed"]
    customers: int
    contract_version: int
    # Demo clients who asked this. They receive the approved answer in their chat.
    askers: list[Asker]
    ai_title: str
    ai_text: str
    sources: list[Source]
    is_open: bool
    approved_text: str | None
    fix_in_next_version: bool


class ApprovedAnswerIn(BaseModel):
    text: str = Field(min_length=10, max_length=600)


class NextVersionIn(BaseModel):
    fix_in_next_version: bool


class Suggestion(BaseModel):
    text: str
    sources: list[Source]


class Health(BaseModel):
    database: Literal["ok"]
    ai: Literal["real", "sample"]
    model: str
    daily_limit: int
    daily_full_reads: int
