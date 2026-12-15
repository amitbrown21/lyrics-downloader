"""Console infrastructure configuration (env vars that are not editable settings)."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _bool(raw: str | None, default: bool) -> bool:
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _int(raw: str | None, default: int) -> int:
    try:
        return int(str(raw).strip())
    except (TypeError, ValueError):
        return default


@dataclass(frozen=True)
class WebConfig:
    enabled: bool
    host: str
    port: int
    token: str
    settings_file: str
    browse_root: str = "/"

    @classmethod
    def from_env(cls, environ: dict[str, str] | None = None) -> "WebConfig":
        env = os.environ if environ is None else environ
        return cls(
            enabled=_bool(env.get("WEB_UI"), False),
            host=(env.get("WEB_UI_HOST", "0.0.0.0").strip() or "0.0.0.0"),
            port=max(1, min(65535, _int(env.get("WEB_UI_PORT"), 8080))),
            token=(env.get("WEB_UI_TOKEN") or "").strip(),
            settings_file=(
                (env.get("SETTINGS_FILE") or "").strip() or "/data/settings.json"
            ),
            browse_root=(
                (env.get("WEB_UI_BROWSE_ROOT") or "").strip() or "/"
            ),
        )
