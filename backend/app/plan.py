"""The money back plan. Normal code does the maths, so the result is always the same."""

from app.models import Client, ConnectionStep, Rule
from app.rules import fits, source
from app.schemas import Answer, Plan, PlanLine, PlanStep
from app.text import euro


class NoRuleFits(Exception):
    """The rules leave this client without an answer."""


def build_plan(client: Client, steps: list[ConnectionStep], rules: list[Rule]) -> Plan:
    """Go through the connected steps in order, and use the rule that fits the client in each one."""
    bill = client.claim.repair_bill_cents
    connected = [step for step in sorted(steps, key=lambda step: step.position) if step.is_on]
    keys = {step.key for step in connected}

    first_rule = _pick(rules, "customer_pays_first_cents", client)
    area_rule = _pick(rules, "pay_percent", client)
    pays_first = first_rule.value["customer_pays_first_cents"] if "first" in keys else 0
    percent = area_rule.value["pay_percent"] if "cover" in keys else 100

    after_first = max(0, bill - pays_first)
    # Money is in whole cents. Adding 50 rounds to the nearest cent.
    total = (after_first * percent + 50) // 100

    lines = [PlanLine(label="Repair bill", value=euro(bill))]
    if "first" in keys:
        lines.append(PlanLine(label="You pay first", value=f"− {euro(pays_first)}"))
    if "cover" in keys:
        lines.append(PlanLine(label=f"We pay in the {client.zone} zone", value=f"{percent}%"))
    lines.append(PlanLine(label="You get", value=euro(total), is_total=True))

    plan_steps: list[PlanStep] = []
    office_visit = False
    for step in connected:
        if step.key == "first":
            plan_steps.append(
                PlanStep(
                    key="first",
                    title=f"You pay the first {euro(pays_first)}",
                    text="We take it off the repair bill.",
                    sources=[source(first_rule)],
                )
            )
        elif step.key == "cover":
            plan_steps.append(
                PlanStep(
                    key="cover",
                    title=f"We pay {percent}% of the rest",
                    text=f"Your home is in the {client.zone} zone.",
                    sources=[source(area_rule)],
                )
            )
        elif step.key == "visit":
            visit_rules = [rule for rule in rules if rule.value.get("office_visit") and fits(rule, client, total)]
            if visit_rules:
                office_visit = True
                papers_rule = _pick(rules, "papers", client)
                over = euro(visit_rules[0].conditions["payment_over_cents"])
                plan_steps.append(
                    PlanStep(
                        key="visit",
                        title="Visit our office before the payment",
                        text=f"This is needed because the amount is over {over}. Bring:",
                        bring=papers_rule.value["papers"] + visit_rules[0].value["papers"],
                        sources=[source(visit_rules[0]), source(papers_rule)],
                    )
                )
        elif step.key == "check":
            plan_steps.append(
                PlanStep(
                    key="check",
                    title="We check your bank account",
                    text="It must be in your name.",
                    sources=[source(_pick(rules, "account_check", client))],
                )
            )
        elif step.key == "money":
            money_rule = _pick(rules, "working_days", client)
            low, high = money_rule.value["working_days"]
            plan_steps.append(
                PlanStep(
                    key="money",
                    title=f"The money arrives in {low} to {high} working days",
                    text=f"That is the usual time for {client.bank}.",
                    sources=[source(money_rule)],
                )
            )

    return Plan(pays_back_cents=total, office_visit=office_visit, lines=lines, steps=plan_steps)


def plan_answer(plan: Plan) -> Answer:
    if plan.pays_back_cents == 0:
        title, text = "You would not get money back", "This is how we calculated it, with the rules that apply to you."
    else:
        title = f"You could get {euro(plan.pays_back_cents)} back"
        text = "If your claim is accepted, this is what happens. Each step comes from a rule that applies to you."
    tone = "yes" if plan.pays_back_cents else "info"
    return Answer(kind="plan", made_by="code", tone=tone, title=title, text=text, plan=plan)


def order_warnings(steps: list[ConnectionStep]) -> list[str]:
    """What would go wrong for customers with these connections."""
    order = [step.key for step in sorted(steps, key=lambda step: step.position) if step.is_on]
    question = {step.key: step.question for step in steps}
    warnings = []

    if "first" not in order:
        warnings.append("The insurance contract is not connected. Nothing is taken off the repair bill.")
    if "cover" not in order:
        warnings.append("The area rules are not connected. Every customer would get 100%.")
    if "visit" not in order:
        warnings.append(
            "The legal rules are not connected. Customers would not know they must visit us before a large payment."
        )
    if "check" not in order:
        warnings.append("The security rules are not connected. The bank account would not be checked.")
    if "money" not in order:
        warnings.append("The payment rules are not connected. Customers would not know when the money arrives.")
    else:
        after_payment = order[order.index("money") + 1 :]
        if "visit" in after_payment:
            warnings.append(f'The visit must come before the payment. Move "{question["visit"]}" up.')
        if "check" in after_payment:
            warnings.append(f'The bank check must come before the payment. Move "{question["check"]}" up.')
    return warnings


def _pick(rules: list[Rule], value: str, client: Client) -> Rule:
    """The rule that gives this value to this client."""
    for rule in rules:
        # A rule that depends on the amount is checked by the caller, not here.
        if value in rule.value and "payment_over_cents" not in rule.conditions and fits(rule, client):
            return rule
    raise NoRuleFits(f"No rule gives {client.first_name} the value {value}")
