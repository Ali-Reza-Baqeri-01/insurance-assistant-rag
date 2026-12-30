"""Hides private details before a text is sent to the AI service."""

import re

PATTERNS = [
    (re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+"), "[email hidden]"),
    # Bank accounts: IT60 X054 2811 1010 0000 0123 456
    (re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]){11,30}\b"), "[bank account hidden]"),
    # Italian tax codes: RSSGLI85A41L219X
    (re.compile(r"\b[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]\b", re.IGNORECASE), "[tax code hidden]"),
    (re.compile(r"\b(password|passcode|pin)(\s+is\s+|\s*[:=]\s*)\S+", re.IGNORECASE), r"\1\2[hidden]"),
    # Phone and card numbers: at least 8 digits, with spaces, dots or dashes between them.
    (re.compile(r"\+?\d(?:[\s().-]*\d){7,}"), "[number hidden]"),
]


def hide_private_details(text: str) -> str:
    for pattern, replacement in PATTERNS:
        text = pattern.sub(replacement, text)
    return text
