"""The whole app through its API, with a fake AI."""

import pytest

from app.ai.client import AiError
from app.ai.samples import SampleAi
from app.ai.shapes import Draft, Quote
from app.assistant import reply
from app.rules import can_concern, rules_for

DAMP = "I found damp behind a wardrobe. Is it covered?"


def draft(verdict="no", answer="Slow damage is not covered.", rule="insurance:2.2", words="builds up slowly"):
    quotes = [Quote(rule=rule, words=words, why="Damp is slow.")] if rule else []
    return Draft(verdict=verdict, title="Probably not", answer=answer, quotes=quotes, approved_answer=None)


def approved(key="A1"):
    return Draft(verdict="info", title="", answer="", quotes=[], approved_answer=key)


def ask(api, text, client="giulia"):
    response = api.post("/api/me/messages", json={"text": text}, headers={"X-Demo-Client": client})
    assert response.status_code == 201
    return response.json()


def amounts(connections):
    return {row["client"]["id"]: row["pays_back"] for row in connections["results"]}


def test_money_back_is_calculated_by_code(api, ai):
    ai.kind = "money_back"
    answer = ask(api, "When do I get my money back?")["answer"]
    assert answer["title"] == "You could get €1,440 back"
    assert answer["made_by"] == "code"
    assert len(answer["plan"]["steps"]) == 5
    # The AI only sorted the question. It never saw an amount or a name.
    assert ai.sent == ["When do I get my money back?"]


def test_price_comes_from_the_invoices(api, ai):
    ai.kind = "price"
    assert "from €24 to €26.50" in ask(api, "Why did my price go up?")["answer"]["text"]
    assert ask(api, "Why did my price go up?", "marco")["answer"]["title"] == "Your price has not changed"


def test_an_answer_shows_its_rule_and_the_exact_words(api, ai):
    ai.answers = [draft()]
    answer = ask(api, DAMP)["answer"]
    assert (answer["kind"], answer["tone"], answer["made_by"]) == ("rules", "no", "ai")
    assert answer["sources"][0]["label"] == "Insurance contract, clause 2.2"
    assert answer["sources"][0]["marks"] == ["builds up slowly"]
    assert answer["sources"][0]["why"] == "Damp is slow."


def test_a_clear_answer_needs_only_the_first_look(api, ai):
    ai.answers = [draft()]
    assert ask(api, DAMP)["answer"]["depth"] == "quick"
    # Every section has its summary, but only the best rules are sent.
    assert "Insurance contract, Water: Sudden water damage is covered" in ai.sent[-1]
    assert ai.sent[-1].count("\n[") == 8


@pytest.mark.parametrize("verdict", ["unsure", "not_found"])
def test_if_the_first_look_is_not_enough_the_ai_reads_everything(session, api, ai, clients, verdict):
    ai.answers = [draft(verdict=verdict, rule=None), draft()]
    answer = ask(api, DAMP)["answer"]
    assert (answer["depth"], answer["tone"]) == ("full", "no")
    rules = [rule for rule in rules_for(session, clients["giulia"]) if can_concern(rule, clients["giulia"])]
    assert len(rules) > 100
    assert all(f"[{rule.ref}]" in ai.sent[-1] for rule in rules)
    # The rules for the hill zone, for other banks and for other citizens are not sent.
    assert not any(f"[{ref}]" in ai.sent[-1] for ref in ("area:1", "payments:2", "identity:3", "identity:7"))


@pytest.mark.parametrize(("verdict", "kind"), [("not_found", "not_found"), ("unsure", "failed")])
def test_if_the_full_read_fails_the_first_look_still_counts(api, ai, verdict, kind):
    ai.answers = [draft(verdict=verdict, rule=None), AiError("limit")]
    assert ask(api, DAMP)["answer"]["kind"] == kind


def test_a_bad_answer_is_asked_again_with_the_reason(api, ai):
    ai.answers = [draft(answer="We pay €9,999."), draft()]
    assert ask(api, DAMP)["answer"]["kind"] == "rules"
    assert "The number 9999 is not in the rules" in ai.sent[-1]


def test_bad_answers_in_both_readings_offer_a_person(api, ai):
    ai.answers = [draft(words="not in the rule")] * 4
    answer = ask(api, DAMP)["answer"]
    assert answer["kind"] == "failed"
    assert "not in the rule" not in str(answer)


def test_not_found_always_uses_our_own_words(api, ai):
    ai.answers = [draft(verdict="not_found", answer="Maybe it is covered!", rule=None)] * 2
    answer = ask(api, "Can I rent a room to tourists?")["answer"]
    assert answer["kind"] == "not_found"
    assert "Maybe" not in answer["text"]


def test_the_ai_gets_no_private_details(api, ai):
    ai.answers = [draft()]
    ask(api, "I am giulia@example.com, +39 011 555 0174. Is damp covered?")
    sent = "\n".join(ai.sent)
    assert "giulia" not in sent.lower() and "555" not in sent


def test_a_lower_percentage_changes_only_the_river_zone(api):
    before = api.get("/api/admin/connections").json()
    river = next(rule for step in before["steps"] for rule in step["rules"] if rule["when"] == "River zone")
    after = api.patch(f"/api/admin/rules/{river['id']}", json={"pay_percent": 50}).json()
    assert amounts(before) == {"giulia": "€1,440", "lena": "€1,800", "marco": "€700", "ana": "€2,640"}
    assert amounts(after) == {"giulia": "€900", "lena": "€1,800", "marco": "€700", "ana": "€1,650"}
    assert not after["results"][0]["office_visit"]


def test_moving_the_payment_before_the_visit_gives_a_warning(api):
    steps = [{"key": key, "is_on": True} for key in ("first", "cover", "check", "money", "visit")]
    warnings = api.put("/api/admin/connections", json={"steps": steps}).json()["warnings"]
    assert warnings == ['The visit must come before the payment. Move "Does the customer need to visit us?" up.']


@pytest.mark.parametrize("percent", [-1, 101, "many"])
def test_wrong_percentages_are_refused(api, percent):
    steps = api.get("/api/admin/connections").json()["steps"]
    rule = next(rule for step in steps for rule in step["rules"] if rule["percent"])
    assert api.patch(f"/api/admin/rules/{rule['id']}", json={"pay_percent": percent}).status_code == 422


def test_only_percentages_can_be_changed(api):
    first = api.get("/api/admin/connections").json()["steps"][0]["rules"][0]
    assert api.patch(f"/api/admin/rules/{first['id']}", json={"pay_percent": 50}).status_code == 404


def test_from_a_question_to_a_person_and_back(api, ai):
    ai.answers = [draft(), draft(answer="Slow damp is not covered. A pipe that broke may be."), approved()]
    message = ask(api, DAMP)
    api.post(f"/api/me/messages/{message['id']}/rating", json={"rating": "asked"})

    problem = next(p for p in api.get("/api/admin/problems").json() if p["question"] == DAMP)
    # Giulia joined the 6 customers who asked the same.
    assert problem["customers"] == 7
    assert [asker["client"]["id"] for asker in problem["askers"]] == ["giulia"]

    suggestion = api.post(f"/api/admin/problems/{problem['id']}/suggest").json()
    assert "pipe that broke" in suggestion["text"]
    # A suggestion is only a draft: the customer has received nothing.
    assert len(api.get("/api/me/messages").json()) == 1

    text = "It depends on the cause. Please send us photos within 5 days."
    saved = api.post(f"/api/admin/problems/{problem['id']}/answer", json={"text": text}).json()
    assert not saved["is_open"]
    messages = api.get("/api/me/messages").json()
    assert messages[-1]["answer"]["text"] == text
    assert messages[-1]["answer"]["made_by"] == "person"

    # Another customer with the same contract gets the words of the person, not of the AI.
    assert ask(api, "Is damp behind a wardrobe covered?", "lena")["answer"]["text"] == text


def test_the_same_person_is_answered_only_once(api, ai):
    ai.answers = [draft()]
    message = ask(api, DAMP)
    api.post(f"/api/me/messages/{message['id']}/rating", json={"rating": "asked"})
    problem = next(p for p in api.get("/api/admin/problems").json() if p["question"] == DAMP)
    for text in ("The first good answer.", "The second good answer."):
        api.post(f"/api/admin/problems/{problem['id']}/answer", json={"text": text})
    assert len(api.get("/api/me/messages").json()) == 2


def test_an_approved_answer_is_only_for_the_same_contract_version(api, ai):
    problem = next(p for p in api.get("/api/admin/problems").json() if "bike" in p["question"])
    api.post(f"/api/admin/problems/{problem['id']}/answer", json={"text": "Not from an open courtyard."})
    # Ana has version 2, so the AI does not receive the answer about version 1.
    ai.answers = [draft(rule="insurance:3.2", words="locked room", answer="Not covered.")]
    ask(api, "My bike was stolen from the courtyard. Am I covered?", "ana")
    assert "APPROVED ANSWERS" not in ai.sent[-1]


def test_customers_cannot_reach_the_messages_of_others(api, ai):
    ai.answers = [draft()]
    message = ask(api, DAMP)
    lena = {"X-Demo-Client": "lena"}
    assert api.get("/api/me/messages", headers=lena).json() == []
    answer = api.post(f"/api/me/messages/{message['id']}/rating", json={"rating": "helps"}, headers=lena)
    assert answer.status_code == 404
    assert api.get("/api/me", headers={"X-Demo-Client": "nobody"}).status_code == 404


def test_without_the_ai_the_rest_still_works(api, ai):
    ai.is_down = True
    message = ask(api, DAMP)
    assert message["answer"]["kind"] == "failed"
    rated = api.post(f"/api/me/messages/{message['id']}/rating", json={"rating": "asked"}).json()
    assert rated["rating"] == "asked"
    for path in ("me", "me/documents", "me/invoices", "admin/clients", "admin/connections", "admin/problems"):
        assert api.get(f"/api/{path}").status_code == 200
    problem = api.get("/api/admin/problems").json()[0]
    assert api.post(f"/api/admin/problems/{problem['id']}/suggest").status_code == 503


def test_documents_say_what_applies_to_you(api):
    def applies(client):
        documents = api.get("/api/me/documents", headers={"X-Demo-Client": client}).json()
        return {rule["ref"] for document in documents for rule in document["rules"] if rule["applies"]}

    assert applies("giulia") == {"area:2", "identity:1", "identity:2", "payments:1"}
    assert applies("marco") == {"area:1", "identity:2", "payments:1"}


def test_empty_and_long_questions_are_refused(api):
    for text in ("", "   ", "a" * 501):
        assert api.post("/api/me/messages", json={"text": text}).status_code == 422


def test_reset_puts_everything_back(api, ai):
    ai.answers = [draft()]
    ask(api, DAMP)
    steps = api.get("/api/admin/connections").json()["steps"]
    rule = next(rule for step in steps for rule in step["rules"] if rule["percent"] == 80)
    api.patch(f"/api/admin/rules/{rule['id']}", json={"pay_percent": 10})
    assert api.post("/api/demo/reset").status_code == 204
    assert api.get("/api/me/messages").json() == []
    assert amounts(api.get("/api/admin/connections").json())["giulia"] == "€1,440"


def test_the_admin_can_take_a_question_out_of_a_group(api, ai):
    ai.answers = [draft()]
    message = ask(api, DAMP)
    api.post(f"/api/me/messages/{message['id']}/rating", json={"rating": "asked"})
    group = next(p for p in api.get("/api/admin/problems").json() if p["askers"])
    own = api.post(f"/api/admin/problems/{group['id']}/split/{message['id']}").json()
    assert own["id"] != group["id"] and own["customers"] == 1
    # An answer for the old group does not reach Giulia any more.
    api.post(f"/api/admin/problems/{group['id']}/answer", json={"text": "An answer for the others."})
    assert len(api.get("/api/me/messages").json()) == 1


@pytest.mark.parametrize(
    ("question", "rule"),
    [
        ("My bike was stolen from the courtyard. Am I covered?", "insurance:3.2"),
        ("I found damp behind a wardrobe. Is it covered?", "insurance:2.2"),
        ("I’ll be away for two months. Am I covered?", "insurance:6.1"),
        ("How do I cancel?", "insurance:7.1"),
    ],
)
def test_the_sample_answers_work_without_a_key(session, clients, question, rule):
    for client in clients.values():
        assert [source.ref for source in reply(session, SampleAi(), client, question).sources] == [rule]
