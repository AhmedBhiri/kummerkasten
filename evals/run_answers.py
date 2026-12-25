"""Measure the whole assistant: is the answer right, is it cited, and does it admit when it doesn't know?

    python -m evals.run_answers --split dev

Needs the language model. Questions that already have a saved answer are skipped, so a run that broke
off can go on; --fresh starts over. A fact check is a plain text search for the words in "facts", so it can be
wrong in both directions. Read the saved answers before trusting a small difference.
"""

import argparse
import asyncio
import json
import statistics
import time
from pathlib import Path

from evals.run_search import load
from kummerkasten.assistant import Assistant
from kummerkasten.config import settings
from kummerkasten.db import open_pool
from kummerkasten.llm import LanguageModel, ModelUnavailable


def has_facts(answer: str, facts: list[list[str]]) -> bool:
    return all(any(word.lower() in answer.lower() for word in either) for either in facts)


async def run(assistant: Assistant, question: dict) -> dict:
    start = time.perf_counter()
    row = {k: question[k] for k in ("id", "lang", "split", "question")} | {
        "answerable": bool(question["sections"])
    }
    try:
        reply = await assistant.answer(question["question"], question["lang"])
    except ModelUnavailable as error:
        return row | {"error": str(error)}
    cited = [f"{p.page}#{p.anchor}" for p in reply.sources]
    return row | {
        "answered": reply.answered,
        "answer": reply.answer,
        "cited": cited,
        "facts_ok": reply.answered and has_facts(reply.answer, question["facts"]),
        "source_ok": any(c in question["sections"] for c in cited),
        "seconds": round(time.perf_counter() - start, 1),
    }


def summary(rows: list[dict]) -> str:
    rows = [r for r in rows if "error" not in r]
    known, unknown = [r for r in rows if r["answerable"]], [r for r in rows if not r["answerable"]]

    def share(part: list[dict], key: str, value: bool = True) -> str:
        hits = sum(r[key] is value for r in part)
        return f"{hits}/{len(part)} ({hits / len(part):.0%})" if part else "-"

    return "\n".join(
        [
            f"Has an answer in the manual: answered {share(known, 'answered')}, "
            f"right facts {share(known, 'facts_ok')}, right section cited {share(known, 'source_ok')}",
            f"No answer in the manual: said so {share(unknown, 'answered', False)}",
            f"Median time {statistics.median(r['seconds'] for r in rows):.0f} s",
        ]
    )


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", choices=["all", "dev", "test"], default="all")
    parser.add_argument("--out", type=Path, default=Path("evals/results") / f"{settings.llm_model}.jsonl")
    parser.add_argument("--fresh", action="store_true")
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)

    saved = {}
    if args.out.exists() and not args.fresh:
        rows = [json.loads(line) for line in args.out.read_text().splitlines()]
        saved = {r["id"]: r for r in rows if "error" not in r}

    model = LanguageModel()
    with open_pool() as pool:
        assistant = Assistant(pool, model)
        for question in load(args.split):
            if question["id"] in saved:
                continue
            saved[question["id"]] = await run(assistant, question)
            args.out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in saved.values()))
    await model.close()
    rows = [saved[q["id"]] for q in load(args.split)]
    for lang in ("de", "en"):
        print(f"\n{lang}\n{summary([r for r in rows if r['lang'] == lang])}")
    print(f"\nall\n{summary(rows)}\nerrors: {sum('error' in r for r in rows)}")


if __name__ == "__main__":
    asyncio.run(main())
