"""Shared runtime state the console reads: cycle phase, progress, last receipt."""

from __future__ import annotations

import threading
import time
from collections import deque

from ..reporter import LogReporter


class JobQueue:
    """Thread-safe FIFO of selected-track fetch requests."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._jobs: deque[list[str]] = deque()

    def put(self, paths: list[str]) -> None:
        with self._lock:
            self._jobs.append(list(paths))

    def pop(self) -> list[str] | None:
        with self._lock:
            return self._jobs.popleft() if self._jobs else None

    def __len__(self) -> int:
        with self._lock:
            return len(self._jobs)


def _iso(epoch: float | None) -> str | None:
    if epoch is None:
        return None
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(epoch))


class ServiceState:
    """Snapshot-able state shared between the worker and the console."""

    def __init__(self, version: str, started_at: float | None = None,
                 jobs: JobQueue | None = None) -> None:
        self._lock = threading.Lock()
        self.version = version
        self.started_at = time.time() if started_at is None else started_at
        self._jobs = jobs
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

    def begin_selection(self) -> None:
        """A targeted fetch (selected tracks) is starting; no scan step."""
        with self._lock:
            self._phase = "downloading"
            self._done = 0
            self._total = 0
            self._cycle_started_at = time.time()
            self._run_requested = False

    def finish_selection(self, next_run_at: float | None) -> None:
        """A targeted fetch ended; keep the last full-cycle receipt untouched."""
        with self._lock:
            self._phase = "idle"
            self._done = 0
            self._total = 0
            self._cycle_started_at = None
            self._next_run_at = next_run_at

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
                "pending_jobs": len(self._jobs) if self._jobs is not None else 0,
                "last_run": dict(self._last_run) if self._last_run else None,
            }


class ConsoleReporter(LogReporter):
    """LogReporter that also mirrors engine progress into the console state."""

    def __init__(self, state: ServiceState) -> None:
        self._state = state

    def progress(self, done: int, total: int) -> None:
        super().progress(done, total)
        self._state.set_progress(done, total)
