from datetime import date

import pytest
from sqlalchemy import select

from app.models import ConnectionStep
from app.plan import NoRuleFits, build_plan, order_warnings, plan_answer
from app.rules import last_day_to_cancel, next_renewal, rules_for
from app.text import euro


def steps_of(session):
    return list(session.scalars(select(ConnectionStep).order_by(ConnectionStep.position)))


def plan_for(session, client):
    return build_plan(client, steps_of(session), rules_for(session, client))


@pytest.mark.parametrize(
    ("name", "pays_back", "visit", "days"),
    [
        ("giulia", 144_000, True, "2 to 3"),
        ("lena", 180_000, True, "4 to 5"),
        ("marco", 70_000, False, "2 to 3"),
        ("ana", 264_000, True, "4 to 5"),
    ],
)
def test_each_client_gets_their_own_plan(session, clients, name, pays_back, visit, days):
    plan = plan_for(session, clients[name])
    assert plan.pays_back_cents == pays_back
    assert plan.office_visit is visit
    assert days in plan.steps[-1].title


@pytest.mark.parametrize(
    ("bill", "pays_back", "visit"),
    [
        (15_000, 0, False),  # less than the part the customer pays
        (20_000, 0, False),
        (145_000, 100_000, False),  # exactly €1,000 does not need a visit
        (145_002, 100_002, True),
        (20_001, 1, False),  # 0.8 cents become 1 cent
    ],
)
def test_amounts_at_the_limits(session, clients, bill, pays_back, visit):
    clients["giulia"].claim.repair_bill_cents = bill
    plan = plan_for(session, clients["giulia"])
    assert (plan.pays_back_cents, plan.office_visit) == (pays_back, visit)


def test_nothing_back_has_its_own_title(session, clients):
    clients["giulia"].claim.repair_bill_cents = 10_000
    assert plan_answer(plan_for(session, clients["giulia"])).title == "You would not get money back"


def test_every_step_names_its_rules(session, clients):
    steps = plan_for(session, clients["giulia"]).steps
    assert [[source.ref for source in step.sources] for step in steps] == [
        ["insurance:4.1"],
        ["area:2"],
        ["identity:1", "identity:2"],
        ["security:1"],
        ["payments:1"],
    ]


def test_papers_depend_on_the_person(session, clients):
    def papers(name):
        return next(step.bring for step in plan_for(session, clients[name]).steps if step.key == "visit")

    assert papers("giulia") == ["Identity card", "Tax code", "Repair invoice"]
    assert papers("lena") == ["Passport", "Tax code", "Residence certificate", "Repair invoice"]


def test_a_client_without_a_rule_gets_no_plan(session, clients):
    clients["giulia"].zone = "island"
    with pytest.raises(NoRuleFits):
        plan_for(session, clients["giulia"])


def test_no_warning_at_the_start(session):
    assert order_warnings(steps_of(session)) == []


def test_warning_when_the_visit_comes_after_the_payment(session):
    steps = {step.key: step for step in steps_of(session)}
    steps["check"].position, steps["money"].position, steps["visit"].position = 2, 3, 4
    warnings = order_warnings(list(steps.values()))
    assert len(warnings) == 1 and "The visit must come before the payment" in warnings[0]


@pytest.mark.parametrize("key", ["first", "cover", "visit", "check", "money"])
def test_warning_when_a_step_is_not_connected(session, key):
    steps = steps_of(session)
    next(step for step in steps if step.key == key).is_on = False
    assert len(order_warnings(steps)) == 1


def test_renewal_dates(clients):
    policy = clients["giulia"].policy
    assert next_renewal(policy, date(2026, 12, 30)) == date(2027, 3, 14)
    assert next_renewal(policy, date(2027, 3, 14)) == date(2028, 3, 14)
    assert last_day_to_cancel(policy, 60, date(2026, 12, 30)) == date(2027, 1, 13)


def test_euro():
    assert [euro(value) for value in (0, 144_000, 2_650, 5)] == ["€0", "€1,440", "€26.50", "€0.05"]
