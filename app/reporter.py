"""A Reporter that writes engine events to the service log."""

from __future__ import annotations

import logging

from lyricsdl.downloader import Reporter

logger = logging.getLogger("app.engine")

_LEVELS = {
    "info": logging.INFO,
    "step": logging.DEBUG,
    "ok": logging.INFO,
    "warn": logging.WARNING,
    "error": logging.ERROR,
}


class LogReporter(Reporter):
    """Forward every engine event to stdout via the ``app.engine`` logger.

    Per-lookup chatter (``step``/``queued``/``working``/progress) goes to
    DEBUG so a 24-hour cycle stays quiet; per-track outcomes land at
    INFO/WARNING.
    """

    def log(self, msg: str, level: str = "info") -> None:
        logger.log(_LEVELS.get(level, logging.INFO), "%s", msg)

    def status(self, text: str, kind: str = "normal") -> None:
        level = logging.ERROR if kind == "error" else logging.INFO
        logger.log(level, "status: %s", text)

    def progress(self, done: int, total: int) -> None:
        logger.debug("progress: %d/%d", done, total)

    def track(self, path: str, state: str, detail: str = "") -> None:
        if state in ("queued", "working"):
            logger.debug("track %s: %s", path, state)
            return
        suffix = f" ({detail})" if detail else ""
        if state in ("failed", "cancelled"):
            logger.warning("track %s: %s%s", path, state, suffix)
        else:
            logger.info("track %s: %s%s", path, state, suffix)
