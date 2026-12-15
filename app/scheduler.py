"""Sleep-until-next-run loop with graceful shutdown and run-now requests."""

from __future__ import annotations

import logging
import signal
import threading
import time
from typing import Callable

logger = logging.getLogger("app.scheduler")


class Stoppable:
    """Thread-safe stop flag, run-now request and an interruptible sleep.

    In production ``sleep()`` slices the wait so a SIGTERM or a run request
    lands within half a second. Tests inject a single-call ``sleep_fn``.
    """

    def __init__(self, sleep_fn: Callable[[float], None] | None = None) -> None:
        self.sleep_fn = sleep_fn
        self._event = threading.Event()
        self._wake = threading.Event()

    def stop(self) -> None:
        self._event.set()

    def __call__(self) -> bool:
        return self._event.is_set()

    def request_run(self) -> None:
        """Ask the loop to start a cycle now instead of waiting out the sleep."""
        self._wake.set()

    def take_run_request(self) -> bool:
        """Consume a pending run request: True exactly once per request."""
        if self._wake.is_set():
            self._wake.clear()
            return True
        return False

    def sleep(self, seconds: float) -> bool:
        """Sleep up to *seconds*; return True when stopped early."""
        if self.sleep_fn is not None:
            self.sleep_fn(seconds)
        else:
            waited = 0.0
            while (waited < seconds and not self._event.is_set()
                   and not self._wake.is_set()):
                step = min(0.5, seconds - waited)
                time.sleep(step)
                waited += step
        return self._event.is_set()


def install_signal_handlers(stoppable: Stoppable) -> dict:
    """Route SIGTERM/SIGINT to *stoppable.stop()*; return the old handlers."""
    previous = {}
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            previous[sig] = signal.getsignal(sig)
            signal.signal(sig, lambda *_: stoppable.stop())
        except (ValueError, OSError):
            pass  # not the main thread (tests)
    return previous


def restore_signal_handlers(previous: dict) -> None:
    for sig, handler in previous.items():
        try:
            signal.signal(sig, handler)
        except (ValueError, OSError, TypeError):
            pass


def run_forever(
    run_cycle_fn: Callable[[], object],
    interval_hours: float,
    stoppable: Stoppable | None = None,
    interval_fn: Callable[[], float] | None = None,
) -> None:
    """Run one cycle now, then every interval until stopped.

    The interval comes from *interval_fn* when given (a change saved in the
    console applies to the next sleep), else from *interval_hours*. A run
    request wakes the sleep early. A crashed cycle is logged and the loop
    survives: the first crash retries right away, while repeated crashes wait
    out the full interval. A non-positive interval runs exactly once.
    """
    stoppable = stoppable or Stoppable()
    previous = install_signal_handlers(stoppable)
    consecutive_crashes = 0

    def current_interval() -> float:
        if interval_fn is not None:
            try:
                return float(interval_fn())
            except Exception:
                return interval_hours
        return interval_hours

    try:
        while True:
            if stoppable.take_run_request():
                logger.info("run requested — starting now")
            try:
                run_cycle_fn()
            except Exception:
                consecutive_crashes += 1
                retry_now = (
                    consecutive_crashes == 1
                    and current_interval() > 0
                    and not stoppable()
                )
                logger.exception(
                    "cycle crashed; %s",
                    "retrying immediately" if retry_now else "will retry later",
                )
                if retry_now:
                    continue
            else:
                consecutive_crashes = 0
            interval = current_interval()
            if interval <= 0:
                logger.info("non-positive interval — ran once, exiting")
                return
            if stoppable.sleep(max(interval * 3600.0, 60.0)):
                logger.info("shutdown requested — exiting")
                return
    finally:
        restore_signal_handlers(previous)
