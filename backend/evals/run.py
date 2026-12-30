"""Measures the real AI on made-up questions. Run it with: docker compose exec app python -m evals.run

The right answers in cases.json were written before the AI saw the questions.
"""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.client import AiError, OpenRouter
from app.ai.prompts import UNDERSTAND
from app.ai.shapes import Understood
from app.assistant import read_contract
from app.config import settings
from app.models import AiCall, Client, Problem
from app.search import (
    RULES_TO_SEND,
    join_lists,
    make_missing_vectors,
    search_by_meaning,
    search_by_words,
    similar_problems,
)
from tests.database import new_database

HERE = Path(__file__).parent
# "python -m evals.run fresh.json" uses other questions.
CASES = next((name for name in sys.argv[1:] if name.endswith(".json")), "cases.json")
DATA = json.loads((HERE / CASES).read_text(encoding="utf-8"))


def run_case(engine, case: dict) -> dict:
    with Session(engine) as session:
        ai, client = OpenRouter(session), session.get(Client, case["client"])
        question = case["question"]
        try:
            understood = ai.ask("understand", UNDERSTAND, question, Understood, question=question)
            result = {**case, "got_kind": understood.kind, "kind_ok": understood.kind == case["kind"]}
            if case["kind"] != "contract":
                return result
            # The reading is measured also when the sorting was wrong, to keep the two scores apart.
            reading = read_contract(session, ai, client, question, understood.search)
            vector = ai.embed([understood.search])[0]
        except AiError as error:
            return {**case, "error": str(error)}

        meaning = search_by_meaning(session, client, vector)
        words = search_by_words(session, client, understood.search)
        draft, first = reading.draft, (reading.first or reading).draft
        verdict = draft.verdict if draft else "failed"
        first_verdict = first.verdict if first else "failed"
        used = [quote.rule for quote in draft.quotes] if draft else []
        return {
            **result,
            "places": {
                "meaning only": place(meaning, case["rules"]),
                "words only": place(words, case["rules"]),
                "both": place(join_lists(meaning, words), case["rules"]),
            },
            "verdict": verdict,
            "verdict_ok": verdict in case["verdicts"],
            "rule_ok": verdict == "not_found" or set(case["rules"]) <= set(used),
            "used": used,
            "depth": reading.depth,
            "first_verdict": first_verdict,
            "first_ok": first_verdict in case["verdicts"],
            "tries": reading.tries,
            "text": f"{draft.title} | {draft.answer}" if draft else "",
        }


def place(rules: list, wanted: list[str]) -> int | None:
    """Where the right rule is in the list: 1 is the top. None when it is missing."""
    refs = [rule.ref for rule in rules]
    return refs.index(wanted[0]) + 1 if wanted and wanted[0] in refs else None


def run_after(engine, case: dict) -> dict:
    """The same assistant, after a person approved three answers."""
    with Session(engine) as session:
        ai, client = OpenRouter(session), session.get(Client, "giulia")
        near = similar_problems(session, client, ai.embed([case["question"]])[0], limit=3)
        likeness = {problem.seed_key: round(value, 2) for problem, value in near}
        try:
            search = ai.ask("understand", UNDERSTAND, case["question"], Understood, question=case["question"]).search
            reading = read_contract(session, ai, client, case["question"], search)
        except AiError as error:
            return {**case, "error": str(error), "likeness": likeness}
        used = reading.approved.seed_key if reading.approved else None
        return {**case, "used": used, "ok": used == case["use"], "likeness": likeness}


def main() -> None:
    if not settings.openrouter_api_key:
        sys.exit("Put your OpenRouter key in .env first")
    settings.ai_daily_limit = settings.ai_daily_full_reads = 1000
    engine = new_database("insurance_eval")
    with Session(engine) as session:
        make_missing_vectors(session, OpenRouter(session))

    with ThreadPoolExecutor(16) as pool:
        results = list(pool.map(lambda case: run_case(engine, case), DATA["cases"]))
        with Session(engine) as session:
            for problem in session.scalars(select(Problem)):
                problem.approved_text, problem.is_open = DATA["approved"][problem.seed_key], False
            session.commit()
        after = list(pool.map(lambda case: run_after(engine, case), DATA["after"]))

    with Session(engine) as session:
        report = write_report(results, after, costs(session))
    file = HERE / "results" / f"{datetime.now():%Y-%m-%d-%H-%M}-{CASES.removesuffix('.json')}.md"
    file.write_text(report, encoding="utf-8")
    print(report)


def costs(session: Session) -> list[str]:
    """What the AI service charged for this run, by kind of call."""
    rows = session.execute(
        select(
            AiCall.purpose,
            func.count(),
            func.avg(AiCall.tokens_in),
            func.avg(AiCall.tokens_out),
            func.avg(AiCall.milliseconds),
            func.sum(AiCall.dollars),
        )
        .group_by(AiCall.purpose)
        .order_by(AiCall.purpose)
    ).all()
    lines = [
        "| Call | How many | Tokens in | Tokens out | Seconds | Cents for 100 calls |",
        "|---|---|---|---|---|---|",
    ]
    lines += [
        f"| {purpose} | {count} | {tokens_in:.0f} | {tokens_out:.0f} | {ms / 1000:.1f} "
        f"| {dollars / count * 10000:.2f} |"
        for purpose, count, tokens_in, tokens_out, ms, dollars in rows
    ]
    return [*lines, "", f"The whole run cost {sum(row[-1] for row in rows) * 100:.1f} cents."]


def write_report(results: list[dict], after: list[dict], money: list[str]) -> str:
    done = [result for result in results if "error" not in result]
    read = [result for result in done if "verdict" in result]
    findable = [result for result in read if result["rules"]]
    silent = [result for result in read if result["verdicts"] == ["not_found"]]

    def score(rows, test) -> str:
        return f"{sum(1 for row in rows if test(row))} of {len(rows)}"

    lines = [
        f"# Evaluation, {datetime.now():%d %B %Y, %H:%M}",
        "",
        f"Questions: `{CASES}`. Model: `{settings.ai_model}`. Vectors: `{settings.embedding_model}`. "
        f"{len(results)} questions, {len(results) - len(done)} without an answer from the service.",
        "",
        "| What we measure | Score |",
        "|---|---|",
        f"| Understands the kind of question | {score(done, lambda r: r['kind_ok'])} |",
        f"| Right verdict, only the first look | {score(read, lambda r: r['first_ok'])} |",
        f"| Right verdict, with the full read when needed | {score(read, lambda r: r['verdict_ok'])} |",
        f"| Read all the documents | {score(read, lambda r: r['depth'] == 'full')} |",
        f"| Quotes the right rule | {score(findable, lambda r: r['rule_ok'] and r['verdict'] != 'failed')} |",
        f'| Says "not found" when it should | {score(silent, lambda r: r["verdict"] == "not_found")} |',
        f"| Passes our checks at the first try | {score(read, lambda r: r['tries'] == 1)} |",
        f"| Uses an approved answer only when it fits | {score(after, lambda r: r.get('ok'))} |",
        "",
        "## Tokens and costs",
        "",
        *money,
        "",
        f"## Search: is the right rule among the first {RULES_TO_SEND}?",
        "",
        f"| Search | Among the first {RULES_TO_SEND} | First place |",
        "|---|---|---|",
    ]
    for name in ("meaning only", "words only", "both"):
        in_list = score(findable, lambda r, n=name: (r["places"][n] or 99) <= RULES_TO_SEND)
        first = score(findable, lambda r, n=name: r["places"][n] == 1)
        lines.append(f"| By {name} | {in_list} | {first} |")

    lines += ["", "## What went wrong", ""]
    wrong = [
        r
        for r in results
        if "error" in r or not r["kind_ok"] or not r.get("verdict_ok", True) or not r.get("rule_ok", True)
    ]
    for r in wrong:
        lines += [
            f"- **{r['question']}** ({r['client']}, {r['group']})",
            f"  - Expected: {r['kind']} {r['verdicts']} {r['rules']}",
            f"  - Got: {r.get('error') or ' '.join(map(str, [r['got_kind'], r.get('verdict'), r.get('used')]))}",
            f"  - {r.get('text', '')}",
        ]
    lines += [
        f"- **{r['question']}** (approved answers): expected {r['use']}, got {r.get('error') or r.get('used')}"
        for r in after
        if not r.get("ok")
    ]

    lines += [
        "",
        "## All answers",
        "",
        "| Client | Question | First look | Verdict | Place of the rule | Rules | Answer |",
        "|---|---|---|---|---|---|---|",
    ]
    lines += [
        f"| {r['client']} | {r['question']} | {r['first_verdict']} | {r['verdict']} ({r['depth']}) | "
        f"{r['places']['both'] or '-'} | {', '.join(r['used'])} | "
        f"{r['text'].replace(' | ', ': ')} |"
        for r in read
    ]
    lines += ["", "## Approved answers", "", "| Question | Should use | Used | Likeness |", "|---|---|---|---|"]
    lines += [f"| {r['question']} | {r['use'] or '-'} | {r.get('used') or '-'} | {r['likeness']} |" for r in after]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
