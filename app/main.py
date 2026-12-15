"""Entry point: parse env/args, configure logging, run once or forever."""

from __future__ import annotations

import argparse
import dataclasses
import logging
import os
import sys
import threading
import time

from . import __version__
from .runner import run_cycle, summary_payload
from .scheduler import Stoppable, run_forever
from .settings import Settings
from .web.config import WebConfig
from .web.logbuffer import LogRingHandler
from .web.server import WebContext, create_server
from .web.state import ConsoleReporter, ServiceState
from .web.store import SettingsStore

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


def start_console(web: WebConfig, store: SettingsStore, state: ServiceState,
                  on_request_run) -> None:
    """Attach the log ring buffer and serve the console on a daemon thread."""
    ring = LogRingHandler()
    logging.getLogger().addHandler(ring)
    ctx = WebContext(store=store, state=state, logs=ring,
                     request_run=on_request_run)
    server = create_server(ctx, web.host, web.port, web.token)
    threading.Thread(target=server.serve_forever, name="console",
                     daemon=True).start()
    logging.getLogger("app.web").info(
        "console listening on http://%s:%d", web.host, web.port)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    settings = Settings.from_env()
    if args.music_dir:
        settings = dataclasses.replace(settings, music_dir=args.music_dir)
    if args.interval is not None:
        settings = dataclasses.replace(settings, interval_hours=args.interval)

    configure_logging(settings.log_level)

    from lyricsdl import config as engine_config

    web = WebConfig.from_env()
    store = SettingsStore(web.settings_file, settings)
    active = store.effective()
    active.apply_to_engine(engine_config.config)

    stoppable = Stoppable()
    last_run = os.environ.get("LAST_RUN_FILE") or DEFAULT_LAST_RUN_FILE
    state = ServiceState(version=__version__)

    def run_one_cycle() -> None:
        current = store.effective()
        current.apply_to_engine(engine_config.config)
        state.begin_cycle()
        try:
            summary = run_cycle(
                current.music_dir,
                cancel=stoppable,
                last_run_path=last_run,
                upgrade_plain=current.upgrade_plain,
                reporter=ConsoleReporter(state),
            )
        except Exception:
            state.abort_cycle()
            raise
        interval = current.interval_hours
        next_run_at = time.time() + interval * 3600.0 if interval > 0 else None
        state.finish_cycle(summary_payload(summary), next_run_at)

    if web.enabled:
        def request_run() -> None:
            state.note_run_requested()
            stoppable.request_run()

        start_console(web, store, state, request_run)

    if args.once or active.run_once or active.interval_hours <= 0:
        run_one_cycle()
        return 0
    run_forever(run_one_cycle, active.interval_hours, stoppable=stoppable,
                interval_fn=lambda: store.effective().interval_hours)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
