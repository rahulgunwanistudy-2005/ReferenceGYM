import json
from collections.abc import Iterator

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import catalogue, jobs, llm
from app.db import transaction
from app.main import app
from app.ratelimit import window
from app.settings import Settings
from engine.grader.types import FlawGrade
from engine.llm.client import RawResponse

ITEM = "pmc13612416"
ADMIN = {"X-Admin-Token": "test-admin-token"}


@pytest.fixture(scope="module", autouse=True)
def schema() -> None:
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def clean() -> None:
    window.reset()
    with transaction() as db:
        db.execute(text("truncate sessions, jobs, llm_cache restart identity cascade"))


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c


def submit(client: TestClient, *texts: str, leaf_ids: list[str] | None = None) -> str:
    comments = [{"text": t, "leaf_ids": leaf_ids or []} for t in texts]
    response = client.post("/reviews", json={"practice_id": ITEM, "comments": comments})
    assert response.status_code == 202, response.text
    review_id: str = response.json()["review_id"]
    return review_id


def graded(client: TestClient, *texts: str) -> str:
    review_id = submit(client, *texts)
    assert jobs.run_one()
    return review_id


def test_catalogue_never_reveals_flaws(client: TestClient) -> None:
    listing = client.get("/practice").json()
    assert len(listing) >= 20
    paper = client.get(f"/practice/{ITEM}").json()
    assert "DELIBERATELY INSERTED ERRORS" in paper["watermark"]
    assert "flaw" not in json.dumps([listing[0], {**paper, "blocks": []}]).lower()
    assert client.get("/practice/nope").status_code == 404


def test_the_whole_loop(client: TestClient) -> None:
    assert client.get(f"/practice/{ITEM}/ledger").status_code == 403
    flaw = catalogue.item(ITEM).flaws[0]
    review_id = submit(client, "There is no sample size justification or power analysis.")
    assert client.get(f"/reviews/{review_id}/grade").json() == {"status": "queued"}
    assert jobs.run_one()
    assert not jobs.run_one()

    with client.stream("GET", f"/reviews/{review_id}/events") as stream:
        body = "".join(stream.iter_text())
    stages = [x.removeprefix("event: ") for x in body.splitlines() if x.startswith("event")]
    assert list(dict.fromkeys(stages)) == ["matching", "judging", "scoring", "coaching", "done"]

    card = client.get(f"/reviews/{review_id}/grade").json()
    assert card["status"] == "graded"
    assert len(card["grades"]) == len(catalogue.item(ITEM).flaws)
    assert "false alarm" in card["formula"]
    ledger = client.get(f"/practice/{ITEM}/ledger").json()
    assert ledger[0]["id"] == flaw.id
    assert client.get(f"/practice/{ITEM}/ai-baseline").json()["status"] in ("not_run", "ready")
    skills = client.get("/skills").json()
    assert skills["history"][0]["item_id"] == ITEM
    following = client.get("/next").json()
    assert following["item"]["id"] != ITEM


def test_reviews_are_private_to_their_session(client: TestClient) -> None:
    review_id = graded(client, "Hello, interesting paper.")
    client.cookies.clear()
    assert client.get(f"/reviews/{review_id}/grade").status_code == 404
    assert client.get(f"/practice/{ITEM}/ledger").status_code == 403
    client.cookies.set("rg_session", "not-a-uuid")
    assert client.get("/skills").json()["history"] == []


def test_session_cookie_is_locked_down(client: TestClient) -> None:
    body = {"practice_id": ITEM, "comments": [{"text": "x"}]}
    cookie = client.post("/reviews", json=body).headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie


def test_abstentions_can_be_settled_by_a_person(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    real = jobs.Grader.grade

    def unsure(self, doc, flaws, comments, progress):  # type: ignore[no-untyped-def]
        card = real(self, doc, flaws, comments, progress)
        first, *rest = card.grades
        held = FlawGrade(first.flaw_id, "missed", abstained=True)
        return type(card)(
            **{**{k: getattr(card, k) for k in card.__slots__}, "grades": [held, *rest]}
        )

    monkeypatch.setattr(jobs.Grader, "grade", unsure)
    review_id = graded(client, "Nice paper, I have no concerns.")
    flaws = catalogue.item(ITEM).flaws
    url = f"/reviews/{review_id}/flaws"
    sure = client.post(f"{url}/{flaws[1].id}/override", json={"verdict": "caught"})
    assert sure.status_code == 409
    assert client.post(f"{url}/zzz/override", json={"verdict": "caught"}).status_code == 404
    card = client.post(f"{url}/{flaws[0].id}/override", json={"verdict": "caught"}).json()
    settled = next(g for g in card["grades"] if g["flaw_id"] == flaws[0].id)
    assert (settled["verdict"], settled["method"], settled["overridden"]) == (
        "caught",
        "human",
        True,
    )
    assert card["recall"] > 0
    again = client.post(f"{url}/{flaws[0].id}/override", json={"verdict": "missed"})
    assert again.json()["recall"] == 0


@pytest.mark.parametrize(
    "body",
    [
        {"practice_id": ITEM, "comments": []},
        {"practice_id": ITEM, "comments": [{"text": "   "}]},
        {"practice_id": ITEM, "comments": [{"text": "x" * 5000}, {"text": "y" * 5000}]},
    ],
)
def test_bad_reviews_are_rejected(client: TestClient, body: dict[str, object]) -> None:
    assert client.post("/reviews", json=body).status_code == 422


def test_unknown_paper_and_stray_anchors(client: TestClient) -> None:
    body = {"practice_id": "nope", "comments": [{"text": "x"}]}
    assert client.post("/reviews", json=body).status_code == 404
    submit(client, "A comment.", leaf_ids=["not-a-leaf"])
    with transaction() as db:
        assert db.scalar(text("select leaf_ids from review_comments")) == []


def test_submissions_are_rate_limited(client: TestClient) -> None:
    body = {"practice_id": ITEM, "comments": [{"text": "x"}]}
    codes = [client.post("/reviews", json=body).status_code for _ in range(8)]
    assert codes.count(429) == 2


def test_failing_jobs_retry_then_stop(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    review_id = submit(client, "A comment about the paper.")

    def broken(_: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(jobs, "grade_review", broken)
    assert [jobs.run_one() for _ in range(4)] == [True, True, True, False]
    assert client.get(f"/reviews/{review_id}/grade").json() == {"status": "failed"}
    with client.stream("GET", f"/reviews/{review_id}/events") as stream:
        assert "event: failed" in "".join(stream.iter_text())


def test_abandoned_jobs_are_picked_up_again(client: TestClient) -> None:
    submit(client, "A comment about the paper.")
    assert jobs.claim() is not None
    assert jobs.claim() is None
    with transaction() as db:
        db.execute(text("update jobs set started_at = now() - interval '10 minutes'"))
    assert jobs.claim() is not None


def test_labelling_needs_the_token_and_hides_the_grader(client: TestClient) -> None:
    graded(client, "There is no power analysis.")
    assert client.get("/admin/label?labeller=a").status_code == 401
    task = client.get("/admin/label?labeller=a", headers=ADMIN).json()
    assert "verdict" not in json.dumps(task)
    label = {
        "review_id": task["task"]["review_id"], "flaw_id": task["task"]["flaw_id"],
        "labeller": "a", "verdict": "missed",
    }  # fmt: skip
    assert client.post("/admin/label", json=label, headers=ADMIN).status_code == 204
    after = client.get("/admin/label?labeller=a", headers=ADMIN).json()
    assert after["remaining"] == task["remaining"] - 1
    exported = client.get("/admin/labels", headers=ADMIN).json()
    assert exported[0]["human"] == "missed"
    missing = label | {"flaw_id": "zzz"}
    assert client.post("/admin/label", json=missing, headers=ADMIN).status_code == 404


def test_meta_routes(client: TestClient) -> None:
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/version").json()["judge_model"] is None
    assert isinstance(client.get("/eval/latest").json(), dict)


def test_llm_cache_and_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    cache = llm.PostgresCache()
    assert cache.get("k") is None
    cache.put("k", "m", RawResponse("{}", 1, 2))
    cache.put("k", "m", RawResponse("other", 1, 2))
    assert cache.get("k") == RawResponse("{}", 1, 2)
    assert llm.judge() is None
    configured = Settings(gemini_api_key="x", llm_daily_calls=1)
    monkeypatch.setattr(llm, "settings", lambda: configured)
    assert llm.judge() is None
    configured.llm_daily_calls = 2
    judging = llm.judge()
    assert judging is not None
    assert judging.model == "gemini-4-hydrogen"


def test_database_urls_name_the_driver() -> None:
    for given in ("postgres://u@h/d", "postgresql://u@h/d", "postgresql+psycopg://u@h/d"):
        assert Settings(database_url=given).database_url == "postgresql+psycopg://u@h/d"
