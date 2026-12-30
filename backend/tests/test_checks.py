import pytest

from app.ai.checks import find_mistakes, find_words, numbers
from app.ai.hide import hide_private_details
from app.ai.shapes import Draft, Quote

RULES = {
    "insurance:2.3": "Finding the leak: We pay up to €1,500 to find the leak.",
    "insurance:3.2": "Bicycles: Bicycles are covered when they are kept in a locked part of the building.",
}


def draft(verdict="info", title="", answer="", quotes=(), approved=None, why=""):
    quotes = [Quote(rule=rule, words=words, why=why) for rule, words in quotes]
    return Draft(verdict=verdict, title=title, answer=answer, quotes=quotes, approved_answer=approved)


def mistakes(value, facts=("The next renewal date is 14 March 2027.",), approved=frozenset(), **more):
    return find_mistakes(value, RULES, list(facts), set(approved), **more)


def test_a_good_answer_passes():
    assert mistakes(draft(answer="Up to €1500.", quotes=[("insurance:2.3", "up to €1,500")])) == []


def test_numbers_can_come_from_the_facts():
    assert mistakes(draft(answer="It renews on 14 March 2027.", quotes=[("insurance:3.2", "locked")])) == []


@pytest.mark.parametrize(
    "bad",
    [
        draft(answer="Yes.", quotes=[("insurance:9.9", "locked")]),  # a rule we did not send
        draft(answer="Yes.", quotes=[("insurance:3.2", "kept in a garden")]),  # words that are not in the rule
        draft(answer="Yes.", quotes=[("insurance:3.2", " ")]),
        draft(answer="You get €2,000.", quotes=[("insurance:2.3", "€1,500")]),  # a new number
        draft(answer="Up to €1,500.", quotes=[("insurance:3.2", "locked")]),  # a number from a rule not quoted
        draft(answer="Yes.", quotes=[("insurance:3.2", "locked")], why="The limit is €900."),  # a new number in "why"
        draft(answer="Yes, you are covered."),  # no rule
        draft(verdict="not_found", quotes=[("insurance:3.2", "locked")]),
        draft(approved="A7"),  # an approved answer that does not exist
    ],
)
def test_bad_answers_are_rejected(bad):
    assert mistakes(bad, approved={"A1"})


def test_numbers_can_come_from_the_customer():
    good = draft(answer="Your 30 day trip is fine.", quotes=[("insurance:3.2", "locked")])
    assert mistakes(good)
    assert mistakes(good, question="I am away for 30 days. Is my bike covered?") == []


def test_brackets_around_a_rule_are_removed():
    assert mistakes(draft(answer="Yes.", quotes=[("[insurance:3.2]", "locked")])) == []


def test_unsure_is_allowed_only_at_the_first_look():
    assert mistakes(draft(verdict="unsure")) == []
    assert mistakes(draft(verdict="unsure"), is_last=True)


def test_not_found_and_approved_answers_need_no_rule():
    assert mistakes(draft(verdict="not_found")) == []
    assert mistakes(draft(approved="A1"), approved={"A1"}) == []


def test_find_words_returns_the_words_of_the_rule():
    rule = "If water comes from a neighbour’s home, we pay."
    assert find_words("a neighbour's  home", rule) == "a neighbour’s home"
    assert find_words("Water comes", rule) == "water comes"
    assert find_words("our home", rule) is None


def test_numbers():
    assert numbers("€1,500, 26.50 and 14 March 2027.") == {"1500", "26.5", "14", "2027"}


@pytest.mark.parametrize(
    ("text", "secret"),
    [
        ("Write to giulia.rossi@example.com please", "giulia.rossi"),
        ("Pay to IT60 X054 2811 1010 0000 0123 456", "0123"),
        ("My tax code is RSSGLI85A41L219X", "RSSGLI"),
        ("My number is +39 011 555 0174", "555"),
        ("my password is Blue42", "Blue42"),
    ],
)
def test_private_details_are_hidden(text, secret):
    assert secret not in hide_private_details(text)


def test_normal_numbers_stay():
    text = "I paid €2,000 for repairs in 2026"
    assert hide_private_details(text) == text
