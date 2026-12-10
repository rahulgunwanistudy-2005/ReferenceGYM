import json
from typing import Any

from fastapi import APIRouter
from sqlalchemy import text

from app.catalogue import listing
from app.db import Db
from app.llm import providers
from app.settings import settings
from engine.catalogue import DATA

router = APIRouter(tags=["meta"])


@router.get("/health")
def health(db: Db) -> dict[str, Any]:
    db.execute(text("select 1"))
    return {"status": "ok", "papers": len(listing())}


@router.get("/version")
def version() -> dict[str, Any]:
    chain = [p.model for p in providers()]
    return {
        "git_sha": settings().git_sha,
        "matcher": "logistic regression over 8 features (engine/grader/matcher.json)",
        "judge_model": chain[0] if chain else None,
        "judge_fallbacks": chain[1:],
    }


@router.get("/eval/latest")
def latest_eval() -> dict[str, Any]:
    results: dict[str, Any] = json.loads(
        (DATA.parent / "eval" / "results" / "latest.json").read_text()
    )
    return results
