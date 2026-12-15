"""Entry point: parse env/args, configure logging, run once or forever."""

from __future__ import annotations

import argparse
import dataclasses
import functools
import logging
import os
import sys

from .runner import run_cycle
from .scheduler import Stoppable, run_forever
from .settings import Settings

# Must match the HEALTHCHECK path in the Dockerfile.
DEFAULT_LAST_RUN_FILE = "/tmp/last_run.json"


def configure_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        stream=sys.stdout,
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="lyrics-sync",
        description="Periodically add .lrc lyrics to a music library.",
    )
    parser.add_argument("--once", action="store_true",
                        help="run a single cycle and exit")
    parser.add_argument("--interval", type=float, default=None,
                        help="hours between cycles (overrides INTERVAL_HOURS)")
    parser.add_argument("--music-dir", default=None,
                        help="music library path (overrides MUSIC_DIR)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    settings = Settings.from_env()
    if args.music_dir:
        settings = dataclasses.replace(settings, music_dir=args.music_dir)
    if args.interval is not None:
        settings = dataclasses.replace(settings, interval_hours=args.interval)

    configure_logging(settings.log_level)

    from lyricsdl import config as engine_config

    settings.apply_to_engine(engine_config.config)

    stoppable = Stoppable()
    last_run = os.environ.get("LAST_RUN_FILE") or DEFAULT_LAST_RUN_FILE
    cycle = functools.partial(
        run_cycle,
        settings.music_dir,
        cancel=stoppable,
        last_run_path=last_run,
        upgrade_plain=settings.upgrade_plain,
    )

    if args.once or settings.run_once or settings.interval_hours <= 0:
        cycle()
        return 0
    run_forever(cycle, settings.interval_hours, stoppable=stoppable)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
