import re

import pytest
from sqlalchemy import select

from app.ai.checks import numbers
from app.documents import FOLDER, read_document
from app.models import Rule, Section
from app.seed import SEED, _sections_of

FILES = sorted(path.name for path in FOLDER.glob("*.md"))


def test_a_rule_is_read_with_its_tag():
    rule = read_document("insurance-v1.md")[2].rules[1]
    assert (rule.number, rule.title, rule.tag, rule.tag_kind) == ("3.2", "Bicycles", "Up to €800", "limit")
    assert rule.text.startswith("Bicycles are covered") and "electric bicycle" in rule.text


def test_no_file_is_forgotten():
    used = {version["file"] for document in SEED["documents"] for version in document["versions"]}
    assert used == set(FILES)


@pytest.mark.parametrize("file", FILES)
def test_every_rule_is_read(file):
    titles = re.findall(r"^### ", (FOLDER / file).read_text(encoding="utf-8"), re.MULTILINE)
    rules = [rule for section in read_document(file) for rule in section.rules]
    assert len(rules) == len(titles)
    assert all(rule.text and "#" not in rule.text for rule in rules)
    assert {rule.tag_kind for rule in rules} <= {"yes", "no", "limit", "info", None}


def test_every_number_in_a_summary_is_in_its_section():
    """The summaries were written by AI, once. If a rule changes and its summary does not, this test fails."""
    for document in SEED["documents"]:
        for version in document["versions"]:
            for section in _sections_of(document, version):
                text = " ".join(f"{rule.title} {rule.tag} {rule.text}" for rule in section.rules)
                assert section.summary, section.title
                # "You pay the first €200" is the same rule in every document.
                assert numbers(section.summary) - numbers(text) <= {"200"}, (document["id"], section.title)


def test_a_new_version_changes_only_what_it_lists(session):
    def texts(number):
        rules = session.scalars(select(Rule)).all()
        return {rule.number: rule.text for rule in rules if rule.version.number == number and "insurance:" in rule.ref}

    old, new = texts(1), texts(2)
    assert old.keys() == new.keys()
    assert {number for number in old if old[number] != new[number]} == {"3.2", "5.1"}


def test_each_contract_version_has_its_own_summary(session):
    theft = {s.version.number: s.summary for s in session.scalars(select(Section)) if s.title == "Theft"}
    assert "€800" in theft[1] and "€1,000" in theft[2]
