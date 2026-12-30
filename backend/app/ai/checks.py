"""Checks the AI's answer. Normal code: it does not trust the AI."""

import re

from app.ai.shapes import Draft

NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def find_mistakes(
    draft: Draft, rules: dict[str, str], facts: list[str], approved: set[str], question: str = "", is_last: bool = False
) -> list[str]:
    """ "rules" are the ones we sent: their ID and their text. An empty list means the answer is good."""
    if draft.approved_answer is not None:
        if draft.approved_answer in approved:
            return []
        return [f'"{draft.approved_answer}" is not one of the approved answers.']

    if draft.verdict == "unsure":
        return ["You have all the documents now, so choose another verdict."] if is_last else []

    if draft.verdict == "not_found":
        return ['"not_found" must have no quotes.'] if draft.quotes else []

    mistakes = []
    if not draft.quotes:
        mistakes.append("Quote at least one rule, or use not_found.")

    for quote in draft.quotes:
        if quote.rule not in rules:
            mistakes.append(f'"{quote.rule}" is not one of the rules you received.')
        elif find_words(quote.words, rules[quote.rule]) is None:
            mistakes.append(f'"{quote.words}" is not in {quote.rule}, word for word.')

    # Every number must come from a rule the answer quotes, from the facts, or from the customer.
    allowed = numbers(" ".join([rules.get(quote.rule, "") for quote in draft.quotes] + facts + [question]))
    written = " ".join([draft.title, draft.answer] + [quote.why for quote in draft.quotes])
    for number in sorted(numbers(written) - allowed):
        mistakes.append(f"The number {number} is not in the rules you quoted.")
    return mistakes


def find_words(words: str, text: str) -> str | None:
    """The words as they are written in the rule, or None. Spaces and the kind of apostrophe do not matter."""
    wanted = [re.escape(word) for word in _same_quotes(words).strip(' ."').split()]
    if not wanted:
        return None
    match = re.search(r"\s+".join(wanted), _same_quotes(text), re.IGNORECASE)
    return text[match.start() : match.end()] if match else None


def numbers(text: str) -> set[str]:
    """ "€1,500 and 26.50" -> {"1500", "26.5"}"""
    found = set()
    for number in NUMBER.findall(text):
        # A comma before three digits is only for reading: 1,500.
        number = re.sub(r",(?=\d{3}\b)", "", number).replace(",", ".")
        found.add(number.rstrip("0").rstrip(".") if "." in number else number)
    return found


def _same_quotes(text: str) -> str:
    # One character becomes one character, so positions stay the same.
    return text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
