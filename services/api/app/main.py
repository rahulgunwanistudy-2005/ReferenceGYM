import logging
import threading
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import catalogue
from app.jobs import run_forever
from app.routes import admin, meta, practice, reviews, skills
from app.settings import settings

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    catalogue.listing()  # Build every practice item before taking traffic.
    stop = threading.Event()
    worker = threading.Thread(target=run_forever, args=(stop,), daemon=True)
    if settings().run_worker:
        worker.start()
    yield
    stop.set()
    if worker.is_alive():
        worker.join(timeout=5)


app = FastAPI(
    title="Referee Gym API", version="1.0.0", lifespan=lifespan,
    description="Referee Gym seeds provable flaws into real papers and grades your peer review "
    "against them — so students learn to catch what AI reviewers miss.",
)  # fmt: skip
app.add_middleware(
    CORSMiddleware, allow_origins=[settings().web_origin], allow_credentials=True,
    allow_methods=["GET", "POST"], allow_headers=["Content-Type", "X-Admin-Token"],
)  # fmt: skip
for module in (meta, practice, reviews, skills, admin):
    app.include_router(module.router)


@app.exception_handler(catalogue.UnknownItem)
def unknown_item(_: Request, __: catalogue.UnknownItem) -> JSONResponse:
    return JSONResponse({"detail": "No such paper."}, 404)
