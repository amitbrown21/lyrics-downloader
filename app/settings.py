"""Environment-driven settings for the headless service.

Maps a small set of env vars onto the vendored ``lyricsdl.config`` dict, so
the engine keeps its single source of truth and this service stays stateless.
"""

from __future__ import annotations

import math
import os
from collections.abc import Mapping
from dataclasses import dataclass

# Must match upstream lyricsdl/config.py ALL_PROVIDERS (guarded by a test).
ALL_PROVIDERS = ["Lrclib", "Musixmatch", "Megalobiz", "NetEase", "Genius"]
DEFAULT_PROVIDERS = ["Lrclib", "Musixmatch", "Megalobiz", "NetEase"]


def _parse_bool(raw: str | None, default: bool) -> bool:
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _parse_float(raw: str | None, default: float) -> float:
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw)
    except ValueError:
        return default
    return value if math.isfinite(value) else default


def _parse_int(raw: str | None, default: int) -> int:
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _parse_providers(raw: str | None) -> list[str]:
    """Canonicalize a PROVIDERS value: known names only, deduped, order kept.

    Unknown names are dropped (a typo must not silently disable every lookup);
    an empty result falls back to the default set.
    """
    if raw is None or not raw.strip():
        return list(DEFAULT_PROVIDERS)
    canonical = {p.lower(): p for p in ALL_PROVIDERS}
    seen: set[str] = set()
    out: list[str] = []
    for item in raw.split(","):
        name = canonical.get(item.strip().lower())
        if name and name not in seen:
            seen.add(name)
            out.append(name)
    return out or list(DEFAULT_PROVIDERS)


@dataclass(frozen=True)
class Settings:
    music_dir: str
    interval_hours: float
    run_once: bool
    providers: list[str]
    allow_plain_fallback: bool
    lang: str
    concurrency: int
    upgrade_plain: bool
    strip_cjk: bool
    reject_non_ascii: bool
    log_level: str

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> "Settings":
        env = os.environ if environ is None else environ
        return cls(
            music_dir=(env.get("MUSIC_DIR", "/music").strip() or "/music"),
            interval_hours=_parse_float(env.get("INTERVAL_HOURS"), 24.0),
            run_once=_parse_bool(env.get("RUN_ONCE"), False),
            providers=_parse_providers(env.get("PROVIDERS")),
            allow_plain_fallback=_parse_bool(env.get("ALLOW_PLAIN_FALLBACK"), False),
            lang=(env.get("LANG", "en").strip() or "en"),
            concurrency=max(1, min(16, _parse_int(env.get("CONCURRENCY"), 4))),
            upgrade_plain=_parse_bool(env.get("UPGRADE_PLAIN"), False),
            strip_cjk=_parse_bool(env.get("STRIP_CJK"), True),
            reject_non_ascii=_parse_bool(env.get("REJECT_NON_ASCII"), True),
            log_level=(env.get("LOG_LEVEL", "INFO").strip().upper() or "INFO"),
        )

    def apply_to_engine(self, cfg: dict) -> None:
        """Push these settings into the vendored engine config dict."""
        enabled = {name: True for name in self.providers}
        # User order first (priority), remaining known providers appended
        # (disabled, so the engine's order filter drops them).
        order = list(self.providers) + [p for p in ALL_PROVIDERS if p not in enabled]
        cfg["music_dir"] = self.music_dir
        cfg["providers_order"] = order
        cfg["providers_enabled"] = enabled
        cfg["lang"] = self.lang
        cfg["allow_plain_fallback"] = self.allow_plain_fallback
        cfg["auto_upgrade_plain"] = self.upgrade_plain
        # The engine's planning logic treats a *false* upgrade_plain_to_synced
        # as "force upgrade", so always write the neutral value and let
        # auto_upgrade_plain carry the intent.
        cfg["upgrade_plain_to_synced"] = True
        cfg["strip_cjk"] = self.strip_cjk
        cfg["reject_non_ascii"] = self.reject_non_ascii
        cfg["concurrency"] = self.concurrency
