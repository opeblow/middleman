"""The steward loop: the desk's custodian wakes on a timer and acts on its own."""

from __future__ import annotations

import logging
import threading

from .services import DeskService

_log = logging.getLogger(__name__)


class Steward:
    def __init__(self, service: DeskService, interval_seconds: float = 15.0) -> None:
        self.service = service
        self.interval = interval_seconds
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def tick(self) -> None:
        try:
            self.service.sweep()
        except Exception:  # a bad tick must never kill the custodian
            _log.exception('steward tick failed')

    def _run(self) -> None:
        while not self._stop.wait(self.interval):
            self.tick()

    def start(self) -> None:
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name='steward', daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self._stop.set()
