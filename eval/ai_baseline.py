"""Blind AI reviewers on every practice paper, graded by the same grader as students.

Writes data/baseline.json (read by the API's "You and the AI" page and by the skill model as
findability) and publishes the summary to eval/results. Needs GEMINI_API_KEY and/or
ANTHROPIC_API_KEY. Responses are cached in data/cache/, so a rerun costs nothing.

make baseline MODELS=gemini-4-hydrogen
"""

import argparse
import hashlib
import json
import os
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from typing import Any

from engine.baseline import PROMPTS, BaselineRun, findability, run
from engine.builder import PracticeItem
from engine.catalogue import DATA, load_item, load_manifest
from engine.grader import Grader
from engine.grader.judge import Judge
from engine.llm import LLM
from engine.llm.client import Provider, RawResponse
from engine.llm.providers import ClaudeProvider, GeminiProvider
from eval.report import publish

CACHE = DATA / "cache"
CREDIT = {"caught": 1.0, "partial": 0.5, "missed": 0.0}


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


def provider(model: str) -> Provider:
    if model.startswith("claude"):
        return ClaudeProvider(os.environ["ANTHROPIC_API_KEY"], model)
    return GeminiProvider(os.environ["GEMINI_API_KEY"], model)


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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", default="gemini-4-hydrogen")
    parser.add_argument("--prompts", default=",".join(PROMPTS))
    parser.add_argument("--judge", default="gemini-4-hydrogen", help="grades close calls")
    parser.add_argument("--max-cost", type=float, default=5.0, help="stop above this many US$")
    args = parser.parse_args()

    cache = FileCache(CACHE)
    grader = Grader(Judge(LLM(provider(args.judge), cache)))
    runs: list[BaselineRun] = []
    spent = 0.0
    for entry in load_manifest():
        item = _item(entry.item_id)
        for model in args.models.split(","):
            llm = LLM(provider(model), cache)
            for prompt in args.prompts.split(","):
                if spent > args.max_cost:
                    raise SystemExit(f"Stopped at US${spent:.2f}; raise --max-cost to go on.")
                done = run(item, llm, prompt, grader)
                spent += done.cost_usd
                runs.append(done)
                print(f"{item.id} {model} {prompt}: recall {_recall(done):.2f}, US${spent:.3f}")

    items: dict[str, Any] = defaultdict(lambda: {"runs": []})
    for r in runs:
        items[r.item_id]["runs"].append({
            "model": r.model, "prompt": r.prompt, "recall": round(r.card.recall, 3),
            "verdicts": {g.flaw_id: g.verdict for g in r.card.grades if not g.abstained},
            "cost_usd": round(r.cost_usd, 5), "seconds": round(r.seconds, 1),
        })  # fmt: skip
    for item_id, entry in items.items():
        cards = [r.card for r in runs if r.item_id == item_id]
        entry["findability"] = findability(_item(item_id), cards)
    (DATA / "baseline.json").write_text(json.dumps({"items": items}, indent=1) + "\n")

    groups: dict[str, list[BaselineRun]] = defaultdict(list)
    for r in runs:
        groups[f"{r.model}, {r.prompt} prompt"].append(r)
    publish(
        "ai_baseline",
        {
            "what": "AI models reviewing the seeded papers blind, graded by the same grader as "
            "students. Recall is severity-weighted; omissions are flaws made by deleting text.",
            "papers": len(items),
            "reviewers": {
                name: {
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
