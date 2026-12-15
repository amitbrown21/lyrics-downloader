"""Shared runtime state the console reads: cycle phase, progress, last receipt."""

from __future__ import annotations

import threading
import time

from ..reporter import LogReporter


def _iso(epoch: float | None) -> str | None:
    if epoch is None:
        return None
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(epoch))


class ServiceState:
    """Snapshot-able state shared between the worker and the console."""

    def __init__(self, version: str, started_at: float | None = None) -> None:
        self._lock = threading.Lock()
        self.version = version
        self.started_at = time.time() if started_at is None else started_at
        self._phase = "idle"
        self._done = 0
        self._total = 0
        self._cycle_started_at: float | None = None
        self._next_run_at: float | None = None
        self._last_run: dict | None = None
        self._run_requested = False

    def begin_cycle(self) -> None:
        with self._lock:
            self._phase = "scanning"
            self._done = 0
            self._total = 0
            self._cycle_started_at = time.time()
            self._run_requested = False

    def set_progress(self, done: int, total: int) -> None:
        with self._lock:
            self._phase = "downloading"
            self._done = done
            self._total = total

    def finish_cycle(self, receipt: dict, next_run_at: float | None) -> None:
        with self._lock:
            self._phase = "idle"
            self._done = 0
            self._total = 0
            self._cycle_started_at = None
            self._last_run = receipt
            self._next_run_at = next_run_at

    def abort_cycle(self) -> None:
        with self._lock:
            self._phase = "idle"
            self._done = 0
            self._total = 0
            self._cycle_started_at = None

    def note_run_requested(self) -> None:
        with self._lock:
            self._run_requested = True

    def is_busy(self) -> bool:
        with self._lock:
            return self._phase != "idle"

    def snapshot(self, now: float | None = None) -> dict:
        now = time.time() if now is None else now
        with self._lock:
            return {
                "version": self.version,
                "started_at": _iso(self.started_at),
                "uptime_seconds": max(0, int(now - self.started_at)),
                "phase": self._phase,
                "progress": {"done": self._done, "total": self._total},
                "cycle_started_at": _iso(self._cycle_started_at),
                "next_run_at": _iso(self._next_run_at),
                "run_requested": self._run_requested,
                "last_run": dict(self._last_run) if self._last_run else None,
            }


class ConsoleReporter(LogReporter):
    """LogReporter that also mirrors engine progress into the console state."""

    def __init__(self, state: ServiceState) -> None:
        self._state = state

    def progress(self, done: int, total: int) -> None:
        super().progress(done, total)
        self._state.set_progress(done, total)
