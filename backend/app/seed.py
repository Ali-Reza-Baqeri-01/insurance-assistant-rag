"""Fills the database with the made-up data in seed.json.

python -m app.seed           adds the data if the database is empty
python -m app.seed --reset   puts the starting data back
"""

import json
import sys
from datetime import date
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.documents import SectionText, apply_changes, read_document
from app.models import (
    Claim,
    Client,
    ConnectionStep,
    Document,
    DocumentVersion,
    Invoice,
    Message,
    Policy,
    Problem,
    Rule,
    Section,
)

SEED = json.loads((Path(__file__).parent / "seed.json").read_text(encoding="utf-8"))


def seed(session: Session) -> None:
    """Add everything, if it is not there yet."""
    if session.scalar(select(Client.id).limit(1)):
        return
    versions = _add_documents(session)
    _add_clients(session, versions)
    session.flush()
    reset(session)


def reset(session: Session) -> None:
    """Undo what visitors changed. The rules keep their vectors, so a reset does not use the AI."""
    session.execute(delete(Message))
    session.execute(delete(Problem).where(Problem.seed_key.is_(None)))
    session.execute(delete(ConnectionStep))
    session.flush()

    values = {
        (document["id"], version["number"], number): data.get("value", {})
        for document in SEED["documents"]
        for version in document["versions"]
        for number, data in _values_of(document, version).items()
    }
    for rule in session.scalars(select(Rule)):
        rule.value = values.get((rule.version.document_id, rule.version.number, rule.number), {})

    for position, step in enumerate(SEED["steps"]):
        session.add(
            ConnectionStep(
                key=step["key"], document_id=step["document"], question=step["question"], position=position, is_on=True
            )
        )

    first_version = session.scalar(
        select(DocumentVersion.id).where(DocumentVersion.document_id == "insurance", DocumentVersion.number == 1)
    )
    for data in SEED["problems"]:
        problem = session.scalar(select(Problem).where(Problem.seed_key == data["seed_key"])) or Problem()
        for name, value in data.items():
            setattr(problem, name, value)
        problem.insurance_version_id = first_version
        problem.is_open, problem.fix_in_next_version = True, False
        problem.approved_text = problem.approved_at = None
        session.add(problem)
    session.commit()


def _add_documents(session: Session) -> dict[int, DocumentVersion]:
    """Returns the versions of the insurance contract by number."""
    insurance = {}
    for position, data in enumerate(SEED["documents"]):
        document = Document(id=data["id"], name=data["name"], tab=data["tab"], about=data["about"], position=position)
        session.add(document)
        session.flush()
        for version_data in data["versions"]:
            version = DocumentVersion(
                document_id=document.id,
                number=version_data["number"],
                valid_from=date.fromisoformat(version_data["valid_from"]),
            )
            session.add(version)
            session.flush()
            if document.id == "insurance":
                insurance[version.number] = version
            values = _values_of(data, version_data)
            for section in _sections_of(data, version_data):
                session.add(Section(version_id=version.id, title=section.title, summary=section.summary))
                for rule in section.rules:
                    session.add(
                        Rule(
                            version_id=version.id,
                            number=rule.number,
                            topic=section.title,
                            title=rule.title,
                            template=rule.text,
                            tag=rule.tag,
                            tag_kind=rule.tag_kind,
                            conditions=values.get(rule.number, {}).get("conditions", {}),
                            value=values.get(rule.number, {}).get("value", {}),
                        )
                    )
            session.flush()
    return insurance


def _sections_of(document: dict, version: dict) -> list[SectionText]:
    sections = read_document(version["file"])
    before = _version_before(document, version)
    return apply_changes(_sections_of(document, before), sections) if before else sections


def _values_of(document: dict, version: dict) -> dict[str, dict]:
    """What code needs to know about a rule: who it is for, and its amounts. The key is the number of the rule."""
    before = _version_before(document, version)
    return (_values_of(document, before) if before else {}) | version["values"]


def _version_before(document: dict, version: dict) -> dict | None:
    return next((other for other in document["versions"] if other["number"] == version.get("changes_from")), None)


def _add_clients(session: Session, versions: dict[int, DocumentVersion]) -> None:
    fields = ["id", "name", "colour", "city", "zone", "citizenship", "citizenship_group", "bank", "bank_group"]
    for position, data in enumerate(SEED["clients"]):
        session.add(Client(position=position, **{name: data[name] for name in fields}))
        session.flush()
        session.add(
            Policy(
                client_id=data["id"],
                insurance_version_id=versions[data["insurance_version"]].id,
                signed=date.fromisoformat(data["signed"]),
            )
        )
        session.add(Claim(client_id=data["id"], repair_bill_cents=data["repair_bill_cents"]))
        for month, cents in _invoices(data["prices"], SEED["last_invoice"]):
            session.add(Invoice(client_id=data["id"], month=month, cents=cents))


def _invoices(prices: list[list], last: str) -> list[tuple[date, int]]:
    """[["2025-03", 2400], ["2026-03", 2650]] -> one row for each month."""
    changes = {date.fromisoformat(f"{month}-01"): cents for month, cents in prices}
    month, end, cents, rows = min(changes), date.fromisoformat(f"{last}-01"), 0, []
    while month <= end:
        cents = changes.get(month, cents)
        rows.append((month, cents))
        month = date(month.year + month.month // 12, month.month % 12 + 1, 1)
    return rows


if __name__ == "__main__":
    with SessionLocal() as db:
        seed(db)
        if "--reset" in sys.argv:
            reset(db)
    print("The database is ready")
