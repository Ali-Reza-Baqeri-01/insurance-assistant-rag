"""Which rules apply to a client. Normal code, no AI."""

from datetime import date, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import Client, DocumentVersion, Policy, Rule, Section
from app.schemas import Source


def fits(rule: Rule, client: Client, payment_cents: int | None = None) -> bool:
    """True when every condition of the rule matches the client."""
    for name, wanted in rule.conditions.items():
        if name == "payment_over_cents":
            if payment_cents is None or payment_cents <= wanted:
                return False
        elif getattr(client, name) != wanted:
            return False
    return True


def rules_for(session: Session, client: Client) -> list[Rule]:
    """All the rules in the versions that apply to this client, including the ones for other people."""
    return list(session.scalars(only_versions_of(select(Rule), client).order_by(Rule.id)))


def can_concern(rule: Rule, client: Client) -> bool:
    """False for rules about other people, such as the hill zone for somebody in the river zone."""
    return "payment_over_cents" in rule.conditions or fits(rule, client)


def sections_for(session: Session, client: Client) -> list[Section]:
    return list(session.scalars(only_versions_of(select(Section), client, Section).order_by(Section.id)))


def only_versions_of(query, client: Client, table: type[Rule] | type[Section] = Rule):
    """Only the contract version the client signed. The other documents have one version for everyone."""
    return (
        query.join(table.version)
        .where(
            or_(DocumentVersion.id == client.policy.insurance_version_id, DocumentVersion.document_id != "insurance")
        )
        .options(joinedload(table.version).joinedload(DocumentVersion.document))
    )


def source(rule: Rule, marks: list[str] | None = None, why: str = "") -> Source:
    return Source(
        ref=rule.ref,
        document=rule.version.document_id,
        label=rule.label,
        title=rule.title,
        topic=rule.topic,
        text=rule.text,
        marks=marks or [],
        why=why,
    )


def next_renewal(policy: Policy, today: date) -> date:
    """The next yearly anniversary of the signature."""
    renews = policy.signed.replace(year=today.year)
    return renews if renews > today else policy.signed.replace(year=today.year + 1)


def last_day_to_cancel(policy: Policy, days_before: int, today: date) -> date:
    return next_renewal(policy, today) - timedelta(days=days_before)
