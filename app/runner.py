"""One scan-and-download cycle over the music directory."""

from __future__ import annotations

import json
import logging
import os
import time
from typing import Callable

from lyricsdl import downloader, library

from .reporter import LogReporter

logger = logging.getLogger("app.runner")


def summary_payload(summary: downloader.Summary) -> dict:
    """The receipt of one cycle: written to disk and shown in the console."""
    return {
        "finished_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "succeeded": summary.succeeded,
        "failed": summary.failed,
        "total": summary.total,
        "cancelled": summary.cancelled,
        "artists": sorted(summary.artists),
    }


def write_last_run(path: str, summary: downloader.Summary) -> None:
    """Write a JSON receipt of the last cycle (used by the HEALTHCHECK)."""
    payload = summary_payload(summary)
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    except OSError:
        logger.exception("could not write last-run receipt to %s", path)


def _plain_lrc_tracks(music_dir: str) -> list[str]:
    """Audio files whose sibling ``.lrc`` holds plain (untimed) lyrics."""
    out: list[str] = []
    for song in library.find_audio_files(music_dir):
        if library.analyze_lrc(library.lrc_path_for(song)) == "plain":
            out.append(song)
    return out


def run_cycle(
    music_dir: str,
    cancel: Callable[[], bool] | None = None,
    last_run_path: str | None = None,
    upgrade_plain: bool = False,
    reporter: downloader.Reporter | None = None,
) -> downloader.Summary:
    """Find tracks without lyrics and fetch them. Returns the engine summary.

    *reporter* defaults to the plain log reporter; the console passes its own
    reporter so engine progress also reaches the live status endpoint.
    """
    cancel = cancel or (lambda: False)
    if not os.path.isdir(music_dir):
        logger.error("music dir does not exist: %s", music_dir)
        return downloader.Summary(total=0)

    missing = library.find_missing([music_dir])
    logger.info("scan found %d track(s) missing lyrics under %s", len(missing), music_dir)

    targets = list(missing)
    if upgrade_plain:
        plain = _plain_lrc_tracks(music_dir)
        if plain:
            logger.info("%d plain-lyrics track(s) eligible for a synced upgrade", len(plain))
        targets.extend(plain)

    if targets:
        summary = downloader.download_targets(
            targets,
            music_dir=music_dir,
            reporter=reporter or LogReporter(),
            cancel=cancel,
            prompt_upgrades=False,
        )
    else:
        logger.info("nothing to do — every track has lyrics")
        summary = downloader.Summary(total=0)

    logger.info("%s", summary.message())
    if last_run_path:
        write_last_run(last_run_path, summary)
    return summary


def download_selection(
    paths: list[str],
    *,
    music_dir: str,
    cancel: Callable[[], bool] | None = None,
    reporter: downloader.Reporter | None = None,
) -> downloader.Summary:
    """Fetch lyrics for a chosen list of tracks (console Library actions)."""
    cancel = cancel or (lambda: False)
    logger.info("fetching lyrics for %d selected track(s)", len(paths))
    summary = downloader.download_targets(
        paths,
        music_dir=music_dir,
        reporter=reporter or LogReporter(),
        cancel=cancel,
        prompt_upgrades=False,
    )
    logger.info("%s", summary.message())
    return summary
