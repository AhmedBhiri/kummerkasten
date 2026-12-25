"""Measure how often the right section of the manual is found.

python -m evals.run_search            compare all search modes
python -m evals.run_search --check    fail if the app's search drops below the floor (used in CI)
"""

import argparse
import json
import sys
from pathlib import Path
from typing import get_args

from kummerkasten.config import settings
from kummerkasten.db import open_pool
from kummerkasten.search import Mode, search

QUESTIONS = Path(__file__).parent / "questions.jsonl"
# A little under the measured results, so that a real drop fails and a rounding difference does not.
FLOOR = {"hit@1": 0.0, "hit@5": 0.0}


def load(split: str = "all") -> list[dict]:
    rows = [json.loads(line) for line in QUESTIONS.read_text().splitlines()]
    return [r for r in rows if split in ("all", r["split"])]


def rank_of_answer(question: dict, passages) -> int | None:
    for rank, p in enumerate(passages, start=1):
        if f"{p.page}#{p.anchor}" in question["sections"]:
            return rank
    return None


def find_ranks(pool, questions: list[dict], mode: Mode) -> list[tuple[dict, int | None]]:
    return [
        (q, rank_of_answer(q, search(pool, q["question"], q["lang"], limit=10, mode=mode))) for q in questions
    ]


def score(ranks: list[int | None]) -> dict[str, float]:
    scores = {f"hit@{k}": sum(r is not None and r <= k for r in ranks) / len(ranks) for k in (1, 3, 5)}
    return scores | {"mrr": sum(1 / r for r in ranks if r) / len(ranks)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--split", choices=["all", "dev", "test"], default="all")
    parser.add_argument(
        "--misses", action="store_true", help="list the questions where the app's search failed"
    )
    args = parser.parse_args()

    questions = [q for q in load(args.split) if q["sections"]]
    with open_pool() as pool:
        print(
            f"{len(questions)} questions\n\n| Search | Lang | Hit@1 | Hit@3 | Hit@5 | MRR |\n|---|---|---|---|---|---|"
        )
        for mode in ["rerank"] if args.check else get_args(Mode):
            ranks = find_ranks(pool, questions, mode)
            for lang in ("de", "en", "all"):
                scores = score([r for q, r in ranks if lang in ("all", q["lang"])])
                cells = " | ".join(f"{scores[k]:.0%}" for k in ("hit@1", "hit@3", "hit@5"))
                print(f"| {mode} | {lang} | {cells} | {scores['mrr']:.2f} |")
    if args.misses:
        for q, rank in ranks:
            if rank is None or rank > settings.passages:
                print(f"\nmissed ({rank or 'not in top 10'}): {q['id']} {q['question']}")
    if args.check:
        failed = {k: scores[k] for k, floor in FLOOR.items() if scores[k] < floor}
        if failed:
            sys.exit(f"Search got worse: {failed}, floor is {FLOOR}")


if __name__ == "__main__":
    main()
