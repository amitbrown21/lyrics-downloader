"""Saved console settings layered over the environment defaults.

Precedence: a value saved from the console wins over the environment variable
(or its built-in default). The store renders the editable field list and
validates every change before anything is written to disk.
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import replace

from ..settings import ALL_PROVIDERS, Settings


class SettingsError(ValueError):
    """A submitted change cannot be accepted; the message names the field."""


FIELD_SPECS = (
    {"key": "music_dir", "kind": "text", "label": "Music folder",
     "help": "Path inside the container where the music library is mounted"},
    {"key": "interval_hours", "kind": "number", "label": "Scan interval (hours)",
     "min": 0.1, "max": 8760, "step": 0.5,
     "help": "Time between the end of one cycle and the start of the next"},
    {"key": "providers", "kind": "providers", "label": "Providers (priority order)",
     "help": "Known providers only: Lrclib, Musixmatch, Megalobiz, NetEase, Genius"},
    {"key": "allow_plain_fallback", "kind": "toggle",
     "label": "Allow plain-text fallback",
     "help": "Accept untimed lyrics when no synced result exists"},
    {"key": "upgrade_plain", "kind": "toggle",
     "label": "Upgrade plain .lrc to synced",
     "help": "Re-queries tracks whose .lrc is plain on every cycle"},
    {"key": "lang", "kind": "text", "label": "Lyrics language code",
     "help": "Preferred language code passed to the providers"},
    {"key": "concurrency", "kind": "number", "label": "Parallel lookups",
     "min": 1, "max": 16, "step": 1,
     "help": "Tracks looked up at the same time"},
    {"key": "strip_cjk", "kind": "toggle", "label": "Strip CJK lines"},
    {"key": "reject_non_ascii", "kind": "toggle",
     "label": "Reject mostly non-ASCII results"},
    {"key": "log_level", "kind": "select", "label": "Log level",
     "options": ["DEBUG", "INFO", "WARNING", "ERROR"],
     "help": "Level for the container log and the activity view"},
)

EDITABLE_KEYS = tuple(spec["key"] for spec in FIELD_SPECS)
LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR")
_CANONICAL_PROVIDERS = {name.lower(): name for name in ALL_PROVIDERS}


def _normalize(key: str, value) -> object:
    """Strictly validate one submitted value, or raise SettingsError."""
    if key == "music_dir":
        if not isinstance(value, str) or not value.strip():
            raise SettingsError("Music folder must not be empty")
        return value.strip()
    if key == "interval_hours":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise SettingsError("Scan interval must be a number of hours")
        number = float(value)
        if not math.isfinite(number) or not (0.1 <= number <= 8760):
            raise SettingsError("Scan interval must be between 0.1 and 8760 hours")
        return number
    if key == "providers":
        if isinstance(value, str):
            names = [part.strip() for part in value.split(",")]
        elif isinstance(value, list) and all(isinstance(v, str) for v in value):
            names = [part.strip() for part in value]
        else:
            raise SettingsError("Providers must be a list of provider names")
        out: list[str] = []
        for name in names:
            if not name:
                continue
            canonical = _CANONICAL_PROVIDERS.get(name.lower())
            if canonical is None:
                raise SettingsError(f"Unknown provider: {name}")
            if canonical not in out:
                out.append(canonical)
        if not out:
            raise SettingsError("Choose at least one provider")
        return out
    if key in ("allow_plain_fallback", "upgrade_plain", "strip_cjk",
               "reject_non_ascii"):
        if not isinstance(value, bool):
            raise SettingsError(f"{key} must be true or false")
        return value
    if key == "lang":
        if not isinstance(value, str) or not value.strip():
            raise SettingsError("Lyrics language code must not be empty")
        return value.strip()
    if key == "concurrency":
        if isinstance(value, bool) or not isinstance(value, int):
            raise SettingsError("Parallel lookups must be a whole number")
        if not (1 <= value <= 16):
            raise SettingsError("Parallel lookups must be between 1 and 16")
        return value
    if key == "log_level":
        if not isinstance(value, str) or value.strip().upper() not in LOG_LEVELS:
            raise SettingsError("Log level must be DEBUG, INFO, WARNING or ERROR")
        return value.strip().upper()
    raise SettingsError(f"Unknown setting: {key}")


def _apply(env: Settings, overrides: dict) -> Settings:
    """Leniently apply saved overrides (a bad saved value is skipped)."""
    changes = {}
    for key, value in overrides.items():
        if key not in EDITABLE_KEYS:
            continue
        try:
            changes[key] = _normalize(key, value)
        except SettingsError:
            continue
    return replace(env, **changes) if changes else env


class SettingsStore:
    """Console-editable settings persisted as JSON over the env defaults."""

    def __init__(self, path: str, env: Settings) -> None:
        self.path = path
        self.env = env
        self._saved: dict = {}
        self._load()

    def _load(self) -> None:
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return
        if isinstance(data, dict):
            self._saved = {
                key: value for key, value in data.items() if key in EDITABLE_KEYS
            }

    def effective(self) -> Settings:
        """The settings the service runs with: saved values over env."""
        return _apply(self.env, self._saved)

    def describe(self) -> list[dict]:
        """Field rows for the console: value, source, and UI metadata."""
        active = self.effective()
        rows = []
        for spec in FIELD_SPECS:
            key = spec["key"]
            row = dict(spec)
            row["value"] = getattr(active, key)
            row["source"] = "saved" if key in self._saved else "env"
            rows.append(row)
        return rows

    def save(self, updates: dict) -> Settings:
        """Validate and persist *updates* atomically; return effective settings."""
        if not isinstance(updates, dict) or not updates:
            raise SettingsError("Nothing to save")
        normalized = {}
        for key, value in updates.items():
            if key not in EDITABLE_KEYS:
                raise SettingsError(f"Unknown setting: {key}")
            normalized[key] = _normalize(key, value)
        merged = dict(self._saved)
        merged.update(normalized)
        self._write(merged)
        self._saved = merged
        return self.effective()

    def _write(self, data: dict) -> None:
        directory = os.path.dirname(os.path.abspath(self.path))
        temp = self.path + ".tmp"
        try:
            os.makedirs(directory, exist_ok=True)
            with open(temp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            os.replace(temp, self.path)
        except OSError as exc:
            raise SettingsError(f"Could not save settings: {exc}") from exc

