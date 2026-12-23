"""Blind AI reviewers on every practice paper, graded by the same grader as students.

Writes data/baseline.json (read by the API's "You and the AI" page and by the skill model as
findability) and publishes the summary to eval/results. Each reviewer is a "provider:model"
entry, as in JUDGE_MODELS, and needs that provider's key in services/api/.env. Free tiers are
rate limited: the script waits and tries again, and every answer is cached in data/cache/, so a
run stopped by a daily cap resumes where it left off.

make baseline MODELS=groq:openai/gpt-oss-120b,openrouter:google/gemma-4-31b-it:free
"""

import argparse
import hashlib
import json
import time
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.settings import settings
from engine.baseline import PROMPTS, BaselineRun, findability, run
from engine.builder import PracticeItem
from engine.catalogue import DATA, load_item, load_manifest
from engine.grader import Grader
from engine.grader.judge import Judge
from engine.grader.types import Verdict
from engine.llm import LLM, LLMError, RateLimited
from engine.llm.client import Provider, RawResponse
from engine.llm.providers import chain
from eval.report import publish

CACHE = DATA / "cache"
MIN_REVIEWERS = 3  # one weak model says little about how hard a flaw is to find
CREDIT: dict[Verdict, float] = {"caught": 1.0, "partial": 0.5, "missed": 0.0}


class FileCache:
    """One JSON file per response, outside git."""

    def __init__(self, root: Path) -> None:
        root.mkdir(parents=True, exist_ok=True)
        self.root = root

    def _path(self, key: str) -> Path:
        return self.root / f"{hashlib.sha256(key.encode()).hexdigest()}.json"

    def get(self, key: str) -> RawResponse | None:
        path = self._path(key)
        return RawResponse(**json.loads(path.read_text())) if path.exists() else None

    def put(self, key: str, model: str, response: RawResponse) -> None:
        body = {"text": response.text, "input_tokens": response.input_tokens,
                "output_tokens": response.output_tokens}  # fmt: skip
        self._path(key).write_text(json.dumps(body))


WAITS = (60, 120, 300)  # seconds to wait out a rate limit before giving up


def providers(spec: str) -> list[Provider]:
    found = chain(spec, settings().llm_env())
    if not found:
        raise SystemExit(f"No key is set for any of {spec!r}; see services/api/.env.example.")
    return found


def patiently(item: PracticeItem, llm: LLM, prompt: str, grader: Grader) -> BaselineRun:
    for wait in (*WAITS, None):
        try:
            return run(item, llm, prompt, grader)
        except RateLimited:
            if wait is None:
                raise SystemExit(
                    f"{llm.model} is still rate limited. Run again later: answers so far are cached."
                ) from None
            print(f"{llm.model} is rate limited; waiting {wait} s")
            time.sleep(wait)
    raise AssertionError("unreachable")


@lru_cache
def _item(item_id: str) -> PracticeItem:
    return next(load_item(e) for e in load_manifest() if e.item_id == item_id)


def _recall(done: BaselineRun, omission: bool | None = None) -> float | None:
    """Severity-weighted recall, optionally on omissions only or on everything else."""
    flaws = {f.id: f for f in _item(done.item_id).flaws}
    grades = [
        g for g in done.card.grades
        if not g.abstained and (omission is None or flaws[g.flaw_id].omission == omission)
    ]  # fmt: skip
    if not grades:
        return None
    weight = sum(flaws[g.flaw_id].severity for g in grades)
    return sum(flaws[g.flaw_id].severity * CREDIT[g.verdict] for g in grades) / weight


def _mean(values: list[float | None]) -> float | None:
    kept = [v for v in values if v is not None]
    return round(sum(kept) / len(kept), 3) if kept else None


def verdict_counts(runs: list[BaselineRun]) -> dict[str, int]:
    grades = [g for r in runs for g in r.card.grades]
    decided = Counter(g.verdict for g in grades if not g.abstained)
    return {**{str(v): decided[v] for v in CREDIT}, "undecided": sum(g.abstained for g in grades)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--models", default=settings().judge_models, help="reviewers, comma-separated"
    )
    parser.add_argument("--prompts", default=",".join(PROMPTS))
    parser.add_argument(
        "--judge", default=settings().judge_models, help="grades close calls, or none"
    )
    parser.add_argument("--max-cost", type=float, default=5.0, help="stop above this many US$")
    args = parser.parse_args()

    cache = FileCache(CACHE)
    grader = Grader(None if args.judge == "none" else Judge(LLM(providers(args.judge), cache)))
    reviewers = [LLM(p, cache) for p in providers(args.models)]
    runs: list[BaselineRun] = []
    failed: Counter[str] = Counter()
    spent = 0.0
    for entry in load_manifest():
        item = _item(entry.item_id)
        for llm in reviewers:
            for prompt in args.prompts.split(","):
                if spent > args.max_cost:
                    raise SystemExit(f"Stopped at US${spent:.2f}; raise --max-cost to go on.")
                try:
                    done = patiently(item, llm, prompt, grader)
                except LLMError as e:
                    failed[f"{llm.model}, {prompt} prompt"] += 1
                    print(f"{item.id} {llm.model} {prompt}: no usable review ({str(e)[:120]})")
                    continue
                spent += done.cost_usd
                runs.append(done)
                print(
                    f"{item.id} {llm.model} {prompt}: recall {_recall(done)}, US${spent:.3f}",
                    flush=True,
                )

    items: dict[str, Any] = defaultdict(lambda: {"runs": []})
    for r in runs:
        items[r.item_id]["runs"].append({
            "model": r.model, "prompt": r.prompt, "recall": _mean([_recall(r)]),
            "verdicts": {g.flaw_id: g.verdict for g in r.card.grades if not g.abstained},
            "cost_usd": round(r.cost_usd, 5), "seconds": round(r.seconds, 1),
        })  # fmt: skip
    for item_id, entry in items.items():
        cards = [r.card for r in runs if r.item_id == item_id]
        if len(cards) >= MIN_REVIEWERS:
            entry["findability"] = findability(_item(item_id), cards)
    (DATA / "baseline.json").write_text(json.dumps({"items": items}, indent=1) + "\n")

    groups: dict[str, list[BaselineRun]] = defaultdict(list)
    for r in runs:
        groups[f"{r.model}, {r.prompt} prompt"].append(r)
    publish(
        "ai_baseline",
        {
            "what": "AI models reviewing the seeded papers blind, graded by the same grader as "
            "students. Recall is severity-weighted and leaves out undecided verdicts; omissions are "
            "flaws made by deleting text.",
            "papers": len(items),
            "judge": "none, matcher only" if args.judge == "none" else args.judge,
            "reviewers": {
                name: {
                    "reviews": len(rs),
                    "no_usable_review": failed[name],
                    "flaw_verdicts": sum(len(r.card.grades) for r in rs),
                    **verdict_counts(rs),
                    "recall": _mean([_recall(r) for r in rs]),
                    "recall_on_omissions": _mean([_recall(r, True) for r in rs]),
                    "recall_on_other_flaws": _mean([_recall(r, False) for r in rs]),
                    "cost_usd": round(sum(r.cost_usd for r in rs), 4),
                }
                for name, rs in groups.items()
            },
            "total_cost_usd": round(spent, 4),
        },
    )


if __name__ == "__main__":
    main()
