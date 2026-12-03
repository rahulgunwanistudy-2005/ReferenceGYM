"""A sliding window per client. In memory, because the API runs as one process."""

import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException, Request

from app.settings import settings

WINDOW = 60.0
MAX_CLIENTS = 10_000


class SlidingWindow:
    def __init__(self) -> None:
        self._hits: defaultdict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def allow(self, client: str, limit: int, now: float) -> bool:
        with self._lock:
            if len(self._hits) > MAX_CLIENTS:
                self._hits.clear()
            hits = self._hits[client]
            while hits and hits[0] <= now - WINDOW:
                hits.popleft()
            if len(hits) >= limit:
                return False
            hits.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


window = SlidingWindow()


def limit_submissions(request: Request) -> None:
    forwarded = request.headers.get("x-forwarded-for", "")
    peer = request.client.host if request.client else "unknown"
    client = forwarded.split(",")[0].strip() or peer
    if not window.allow(client, settings().reviews_per_minute, time.monotonic()):
        raise HTTPException(429, "Too many reviews in one minute. Wait a little and try again.")
