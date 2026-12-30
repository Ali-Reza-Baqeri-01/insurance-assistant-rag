"""The exact JSON shapes the AI must answer with."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator


class Shape(BaseModel):
    # The AI service needs this to follow the shape strictly.
    model_config = ConfigDict(extra="forbid")


class Understood(Shape):
    kind: Literal["money_back", "price", "contract", "other"]
    # The question in clear English, with other words for the same thing. Used only to search.
    search: str


class Quote(Shape):
    rule: str
    words: str
    # One short sentence: what these words mean for this question.
    why: str

    @field_validator("rule")
    @classmethod
    def without_brackets(cls, rule: str) -> str:
        """We send "[insurance:2.1]", so the AI sometimes copies the brackets."""
        return rule.strip("[] ")


class Draft(Shape):
    # The rules come first, so the AI joins them before it decides.
    quotes: list[Quote]
    # "unsure" means: I need to read more. It is allowed only at the first look.
    verdict: Literal["yes", "no", "depends", "info", "not_found", "unsure"]
    title: str
    answer: str
    # The ID of an answer our team already approved, such as "A1", if it fits the question.
    approved_answer: str | None
