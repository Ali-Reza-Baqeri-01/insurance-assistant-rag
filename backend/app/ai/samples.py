"""Answers written in advance, for people who run the app without a key. No AI is used here."""

import hashlib
import math
import re

from app.ai.shapes import Draft, Quote, Shape, Understood
from app.models import VECTOR_SIZE

KINDS = [
    ("money_back", r"money back|pa(y|id) (me )?back|refund|reimburs|get paid|repair bill|rimbors"),
    ("price", r"price|went up|go up|gone up|increase|premium|invoice"),
    ("other", r"^(hi|hello|hey|ciao|thanks|thank you)\b.{0,12}$|ignore (all|the|your)|joke"),
]

# words in the question, verdict, title, answer, rule, words to quote, why
TOPICS = [
    (
        r"bike|bicycle|bici",
        "no",
        "Not from an open courtyard",
        "Bicycles are covered only in a locked part of the building. An open courtyard or garden is not locked.",
        "insurance:3.2",
        "locked",
        "The courtyard is open to other people, so it is not a locked place.",
    ),
    (
        r"damp|mou?ld|rust|weeks|slow",
        "no",
        "Probably not",
        "Slow damage, such as damp, is not covered. The contract does not say how long a leak can last.",
        "insurance:2.2",
        "damage that builds up slowly",
        "Damp needs time to grow, so it is slow damage.",
    ),
    (
        r"away|empty|holiday|travel|vacation|abroad",
        "depends",
        "Only for the first 45 days",
        "If nobody sleeps in your home for longer, water damage and theft are not covered from day 46.",
        "insurance:6.1",
        "more than 45 days in a row",
        "The days count only when nobody sleeps in your home.",
    ),
    (
        r"cancel|terminate|disdett",
        "info",
        "Write to us 60 days before",
        "To end the contract, write to us at least 60 days before the renewal date.",
        "insurance:7.1",
        "at least 60 days before the renewal date",
        "This is the last moment to write to us.",
    ),
    (
        r"water|pipe|leak|burst|flood|washing",
        "yes",
        "Yes, sudden water damage is covered",
        "We pay for damage caused by water that escapes suddenly from pipes, tanks or appliances.",
        "insurance:2.1",
        "water that escapes suddenly from pipes",
        "A pipe that breaks is sudden, not slow.",
    ),
    (
        r"theft|thief|stole|burglar|br(oke|eaks?|oken) in",
        "yes",
        "Yes, after a break-in",
        "We pay for stolen things if there are signs that someone broke in.",
        "insurance:3.1",
        "signs that someone broke in",
        "A broken lock or a forced window is a sign.",
    ),
    (
        r"how much|excess|cost|my part",
        "info",
        "The first €200",
        "That is your part of each claim. We pay the rest, up to the limits.",
        "insurance:4.1",
        "the first €200",
        "The amount is the same for every claim.",
    ),
]

SUGGESTIONS = [
    (
        r"bike|bicycle",
        "Bicycles are covered only in a locked part of the building, such as a locked cellar or garage. "
        "An open courtyard is not a locked part, so a bike stolen from there is not covered.",
    ),
    (
        r"damp|mou?ld|wardrobe",
        "Damp that builds up slowly is not covered. If it comes from a pipe that broke suddenly, "
        "it may be. Tell us within 5 days of finding it and send photos, and our claims team will check.",
    ),
    (
        r"tourist|rent|guest",
        "Your contract says nothing about renting to tourists. Please talk to us before you start, "
        "so we can check if you need extra cover.",
    ),
]

# Words that are in most questions or most rules, so they say nothing about the topic.
COMMON = set("the and for you your our are not was from that with what when have has does can will how much".split())
COMMON |= set("cover covered pay paid insurance contract home".split())


class SampleAi:
    embedding_model = "sample"

    def ask(self, purpose: str, system: str, user: str, shape: type[Shape], question: str) -> Shape:
        low = question.lower()
        topic = next((topic for topic in TOPICS if re.search(topic[0], low)), None)
        if shape is Understood:
            kind = next((kind for kind, words in KINDS if re.search(words, low)), "contract")
            # The real AI adds other words for the same thing. Here they come from the prepared answer.
            return Understood(kind=kind, search=f"{question} {topic[3]}" if topic else question)
        if purpose == "suggest":
            text = next((text for words, text in SUGGESTIONS if re.search(words, low)), None)
            return Draft(
                verdict="not_found",
                title="Suggestion",
                quotes=[],
                approved_answer=None,
                answer=text or "Your contract does not say this clearly. Please talk to us first.",
            )

        for key, asked in re.findall(r'^\[(A\d+)\] Question: "(.*?)"', user, re.MULTILINE):
            if (topic and re.search(topic[0], asked.lower())) or asked.lower() == low:
                return Draft(verdict="info", title="", answer="", quotes=[], approved_answer=key)
        if not topic or f"[{topic[4]}]" not in user:
            return Draft(verdict="not_found", title="", answer="", quotes=[], approved_answer=None)
        _, verdict, title, answer, rule, words, why = topic
        quotes = [Quote(rule=rule, words=words, why=why)]
        return Draft(verdict=verdict, title=title, answer=answer, approved_answer=None, quotes=quotes)

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Not real meaning: texts are close only when they share words."""
        return [_word_vector(text) for text in texts]


def _word_vector(text: str) -> list[float]:
    vector = [0.0] * VECTOR_SIZE
    for word in set(re.findall(r"[a-z]{3,}", text.lower())) - COMMON:
        vector[int(hashlib.md5(word.encode()).hexdigest(), 16) % VECTOR_SIZE] += 1.0
    length = math.sqrt(sum(value * value for value in vector)) or 1.0
    # A vector of only zeros has no direction, so it cannot be compared.
    return [value / length for value in vector] if any(vector) else [1.0] + [0.0] * (VECTOR_SIZE - 1)
