"""Reads the documents. They are Markdown files, so people can read and change them too.

## 2. Water                                         a section
> Sudden water damage is covered...                its summary
### 2.1 Sudden water damage | Covered | yes        a rule: number, title, and maybe a tag and its kind
We pay for...                                      the text of the rule
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

FOLDER = Path(__file__).parent / "documents"


@dataclass
class RuleText:
    number: str
    title: str
    text: str
    tag: str | None = None
    tag_kind: str | None = None


@dataclass
class SectionText:
    number: str
    title: str
    summary: str
    rules: list[RuleText] = field(default_factory=list)


def read_document(file: str) -> list[SectionText]:
    text = (FOLDER / file).read_text(encoding="utf-8")
    return [_section(part) for part in re.split(r"^## ", text, flags=re.MULTILINE)[1:]]


def apply_changes(before: list[SectionText], changes: list[SectionText]) -> list[SectionText]:
    """A new version of a document lists only what changed. The rest is the same as before."""
    sections = {section.number: section for section in changes}
    rules = {rule.number: rule for section in changes for rule in section.rules}
    return [
        SectionText(
            number=old.number,
            title=old.title,
            summary=sections.get(old.number, old).summary,
            rules=[rules.get(rule.number, rule) for rule in old.rules],
        )
        for old in before
    ]


def _section(part: str) -> SectionText:
    head, *rules = re.split(r"^### ", part, flags=re.MULTILINE)
    title, summary = head.split("\n", 1)
    number, title = title.split(". ", 1)
    return SectionText(number, title.strip(), summary.strip().removeprefix("> "), [_rule(rule) for rule in rules])


def _rule(part: str) -> RuleText:
    head, text = part.split("\n", 1)
    name, *tag = [piece.strip() for piece in head.split("|")]
    number, title = name.split(" ", 1)
    return RuleText(number, title, text.strip(), *tag)
