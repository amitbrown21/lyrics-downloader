"""Sleep-until-next-run loop with graceful shutdown."""

from __future__ import annotations

import logging
import signal
import threading
import time
from typing import Callable

logger = logging.getLogger("app.scheduler")


class Stoppable:
    """Thread-safe stop flag plus an interruptible sleep.

    In production ``sleep()`` slices the wait so a SIGTERM lands within five
    seconds. Tests inject a single-call ``sleep_fn`` instead.
    """

    def __init__(self, sleep_fn: Callable[[float], None] | None = None) -> None:
        self.sleep_fn = sleep_fn
        self._event = threading.Event()

    def stop(self) -> None:
        self._event.set()

    def __call__(self) -> bool:
        return self._event.is_set()

    def sleep(self, seconds: float) -> bool:
        """Sleep up to *seconds*; return True when stopped early."""
        if self.sleep_fn is not None:
            self.sleep_fn(seconds)
        else:
            waited = 0.0
            while waited < seconds and not self._event.is_set():
                step = min(5.0, seconds - waited)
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
) -> None:
    """Run one cycle now, then every *interval_hours* until stopped.

    A crashed cycle is logged and the loop survives: the first crash is retried
    right away, while repeated crashes wait out the full interval so a
    persistent failure cannot spin. A non-positive interval runs exactly once
    and returns.
    """
    stoppable = stoppable or Stoppable()
    previous = install_signal_handlers(stoppable)
    consecutive_crashes = 0
    try:
        while True:
            try:
                run_cycle_fn()
            except Exception:
                consecutive_crashes += 1
                retry_now = (
                    consecutive_crashes == 1
                    and interval_hours > 0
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
            if interval_hours <= 0:
                logger.info("non-positive interval — ran once, exiting")
                return
            if stoppable.sleep(max(interval_hours * 3600.0, 60.0)):
                logger.info("shutdown requested — exiting")
                return
    finally:
        restore_signal_handlers(previous)
