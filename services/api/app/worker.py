"""Run the grading worker on its own: python -m app.worker"""

import logging
import signal
import threading

from app.jobs import run_forever


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    stop = threading.Event()
    for name in (signal.SIGINT, signal.SIGTERM):
        signal.signal(name, lambda *_: stop.set())
    run_forever(stop)


if __name__ == "__main__":
    main()
