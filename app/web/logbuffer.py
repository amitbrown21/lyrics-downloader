"""In-memory ring buffer holding the tail of the service log for the console."""

from __future__ import annotations

import logging
import threading
import time
from collections import deque

CAPACITY = 400


class LogRingHandler(logging.Handler):
    """Keep the most recent formatted log records; bounded and thread-safe."""

    def __init__(self, capacity: int = CAPACITY) -> None:
        super().__init__(level=logging.NOTSET)
        self._records: deque[dict] = deque(maxlen=capacity)
        self._lock = threading.Lock()
        self._seq = 0

    def emit(self, record: logging.LogRecord) -> None:
        try:
            entry = {
                "ts": self._format_time(record),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
            }
        except Exception:  # a broken record must never break logging
            return
        with self._lock:
            self._seq += 1
            entry["seq"] = self._seq
            self._records.append(entry)

    @staticmethod
    def _format_time(record: logging.LogRecord) -> str:
        stamp = time.strftime("%H:%M:%S", time.localtime(record.created))
        return f"{stamp}.{int(record.msecs):03d}"

    def lines(self, after: int = 0) -> tuple[list[dict], int]:
        """Entries newer than sequence *after*, plus the latest sequence."""
        with self._lock:
            entries = [entry for entry in self._records if entry["seq"] > after]
            return entries, self._seq
