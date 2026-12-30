from sqlalchemy import select

from app.ai.samples import SampleAi
from app.models import Rule
from app.search import find_rules, join_lists, make_missing_vectors, search_by_words


def refs(rules):
    return [rule.ref for rule in rules]


def find(session, client, question):
    return find_rules(session, client, question, SampleAi().embed([question])[0])


def test_words_find_other_forms_of_the_word(session, clients):
    assert "insurance:3.2" in refs(search_by_words(session, clients["giulia"], "Is my bicycle covered?"))[:2]


def test_each_client_searches_their_own_contract_version(session, clients):
    def bicycle_rule(name):
        return next(rule for rule in find(session, clients[name], "bicycles locked") if rule.ref == "insurance:3.2")

    assert "€800" in bicycle_rule("giulia").text
    assert "€1,000" in bicycle_rule("ana").text


def test_rules_for_other_people_are_left_out(session, clients):
    found = refs(find(session, clients["giulia"], "accepted water damage zone citizens banks money arrives"))
    assert "area:2" in found and "area:1" not in found
    assert not {"identity:3", "payments:2"} & set(found)


def test_search_works_without_vectors(session, clients):
    assert "insurance:3.2" in refs(find_rules(session, clients["giulia"], "bicycles", None))


def test_strange_questions_do_not_break_the_search(session, clients):
    for question in ("???", "the", "a & b | ! (", "'); DROP TABLE rules; --"):
        find(session, clients["giulia"], question)


def test_a_rule_in_both_lists_comes_first(session):
    first, second, third = session.scalars(select(Rule).limit(3)).all()
    assert join_lists([first, second], [third, second])[0] is second


def test_vectors_are_made_again_when_the_model_changes(session):
    class OtherModel(SampleAi):
        embedding_model = "other"

    make_missing_vectors(session, OtherModel())
    assert set(session.scalars(select(Rule.embedding_model))) == {"other"}


def test_common_words_do_not_count(session, clients):
    assert search_by_words(session, clients["giulia"], "Is it covered? Do you pay?") == []
    assert refs(search_by_words(session, clients["giulia"], "Is rust covered?"))[0] == "insurance:2.2"
