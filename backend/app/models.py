"""The database tables."""

from datetime import date, datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import Computed, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

VECTOR_SIZE = 1536


class Base(DeclarativeBase):
    type_annotation_map = {dict: JSONB, list: JSONB, datetime: DateTime(timezone=True)}


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    tab: Mapped[str]
    about: Mapped[str]
    position: Mapped[int]


class DocumentVersion(Base):
    """A customer keeps the version of the contract they signed."""

    __tablename__ = "document_versions"
    __table_args__ = (UniqueConstraint("document_id", "number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"))
    number: Mapped[int]
    valid_from: Mapped[date]

    document: Mapped[Document] = relationship()


class Section(Base):
    """A part of a document, with a short summary. The AI reads the summaries first."""

    __tablename__ = "sections"
    __table_args__ = (UniqueConstraint("version_id", "title"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("document_versions.id"))
    title: Mapped[str]
    summary: Mapped[str]

    version: Mapped[DocumentVersion] = relationship()


class Rule(Base):
    __tablename__ = "rules"
    __table_args__ = (UniqueConstraint("version_id", "number"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("document_versions.id"))
    number: Mapped[str]
    # The title of its section.
    topic: Mapped[str]
    title: Mapped[str]
    template: Mapped[str]
    tag: Mapped[str | None]
    tag_kind: Mapped[str | None]
    # Who the rule is for, such as {"zone": "river"}. Empty means everyone.
    conditions: Mapped[dict]
    # What the rule gives, such as {"pay_percent": 80}.
    value: Mapped[dict]
    embedding: Mapped[list[float] | None] = mapped_column(Vector(VECTOR_SIZE))
    embedding_model: Mapped[str | None]
    # PostgreSQL keeps this column up to date by itself. It is used to search by words.
    words: Mapped[str] = mapped_column(
        TSVECTOR, Computed("to_tsvector('english', title || ' ' || template)", persisted=True)
    )

    version: Mapped[DocumentVersion] = relationship()

    @property
    def ref(self) -> str:
        """A short name for the rule, such as "insurance:3.2"."""
        return f"{self.version.document_id}:{self.number}"

    @property
    def text(self) -> str:
        """The rule as people read it, with the values filled in."""
        return self.template.format(**self.value)

    @property
    def label(self) -> str:
        word = {"insurance": "clause", "claims": "part", "help": "part"}.get(self.version.document_id, "rule")
        return f"{self.version.document.name}, {word} {self.number}"


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    colour: Mapped[str]
    city: Mapped[str]
    zone: Mapped[str]
    citizenship: Mapped[str]
    citizenship_group: Mapped[str]
    bank: Mapped[str]
    bank_group: Mapped[str]
    position: Mapped[int]

    policy: Mapped["Policy"] = relationship()
    claim: Mapped["Claim"] = relationship()

    @property
    def first_name(self) -> str:
        return self.name.split()[0]


class Policy(Base):
    __tablename__ = "policies"

    client_id: Mapped[str] = mapped_column(ForeignKey("clients.id"), primary_key=True)
    insurance_version_id: Mapped[int] = mapped_column(ForeignKey("document_versions.id"))
    signed: Mapped[date]

    version: Mapped[DocumentVersion] = relationship()


class Claim(Base):
    __tablename__ = "claims"

    client_id: Mapped[str] = mapped_column(ForeignKey("clients.id"), primary_key=True)
    repair_bill_cents: Mapped[int]


class Invoice(Base):
    __tablename__ = "invoices"

    client_id: Mapped[str] = mapped_column(ForeignKey("clients.id"), primary_key=True)
    month: Mapped[date] = mapped_column(primary_key=True)
    cents: Mapped[int]


class ConnectionStep(Base):
    """One question in "Money back after damage", and the document that answers it."""

    __tablename__ = "connection_steps"

    key: Mapped[str] = mapped_column(primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"))
    question: Mapped[str]
    position: Mapped[int]
    is_on: Mapped[bool]

    document: Mapped[Document] = relationship()


class Problem(Base):
    """A question that needs a person. When it is fixed, it holds the approved answer."""

    __tablename__ = "problems"

    id: Mapped[int] = mapped_column(primary_key=True)
    seed_key: Mapped[str | None] = mapped_column(unique=True)
    insurance_version_id: Mapped[int] = mapped_column(ForeignKey("document_versions.id"))
    question: Mapped[str]
    why: Mapped[str]
    # Customers who asked the same before the demo started.
    other_customers: Mapped[int] = mapped_column(default=0)
    ai_title: Mapped[str]
    ai_text: Mapped[str]
    rules: Mapped[list]
    marks: Mapped[list]
    is_open: Mapped[bool] = mapped_column(default=True)
    approved_text: Mapped[str | None]
    approved_at: Mapped[datetime | None]
    fix_in_next_version: Mapped[bool] = mapped_column(default=False)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(VECTOR_SIZE))
    embedding_model: Mapped[str | None]

    version: Mapped[DocumentVersion] = relationship()


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    client_id: Mapped[str] = mapped_column(ForeignKey("clients.id"), index=True)
    question: Mapped[str]
    answer: Mapped[dict]
    # "helps", or "asked" when the customer wants a person.
    rating: Mapped[str | None]
    problem_id: Mapped[int | None] = mapped_column(ForeignKey("problems.id"))
    # True when our team has answered this question.
    is_answered: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    client: Mapped[Client] = relationship()


class AiCall(Base):
    """One row for each call to the AI service. Used for the daily limits, the costs and the saved answers."""

    __tablename__ = "ai_calls"

    id: Mapped[int] = mapped_column(primary_key=True)
    purpose: Mapped[str]
    model: Mapped[str]
    milliseconds: Mapped[int]
    error: Mapped[str | None]
    tokens_in: Mapped[int]
    tokens_out: Mapped[int]
    dollars: Mapped[float]
    # The same request gets the saved answer, so it is paid only once.
    request_hash: Mapped[str | None] = mapped_column(index=True)
    saved_answer: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)
