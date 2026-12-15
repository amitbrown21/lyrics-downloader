# TrueNAS Lyrics Downloader (Docker) — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a new GitHub repo containing a headless Docker app (built for TrueNAS SCALE) that periodically scans a designated music folder and downloads synced `.lrc` lyrics for every track missing them, reusing the headless core of `amitbrown21/synced-lyrics-downloader`.

**Architecture:** The upstream project's engine (`lyricsdl/` core, no GUI) is vendored at a pinned commit. A small `app/` wrapper maps environment variables onto the engine's config, runs one scan-and-download cycle (`find_missing` → `download_targets`), and loops on a configurable interval with graceful SIGTERM shutdown. The image is `python:3.12-slim`, drops privileges to `PUID:PGID` before writing files, and is published to GHCR by GitHub Actions.

**Tech Stack:** Python 3.12, `syncedlyrics>=1.0.0,<2.0.0`, pytest, Docker, GitHub Actions + GHCR, TrueNAS SCALE "Custom App" (docker-compose).

---

## Background — what the base project gives us (read first)

Upstream: <https://github.com/amitbrown21/synced-lyrics-downloader> — a Python 3.10+/tkinter GUI app, MIT (stated in its README; there is **no LICENSE file** in the repo). The engine is headless and reusable:

- `lyricsdl/library.py` — `find_missing(paths) -> list[str]` returns audio files under the roots that have **no sibling `.lrc`**; also `lrc_path_for(song)`, `analyze_lrc(path)`, `infer_artist_from_path(song, music_dir)`, `normalize_title(title)`. Only `.mp3`/`.flac` are recognized (`AUDIO_EXTS`). Assumes `Artist/Album/Track.ext` layout for artist inference.
- `lyricsdl/downloader.py` — engine entry point (exact signature verified against the pinned commit):

```python
def download_targets(
    targets: list[str],
    *,
    music_dir: str,
    reporter: Reporter,
    cancel: Callable[[], bool],
    prompt_upgrades: bool = True,
    headline: str = "Processing",
) -> Summary:
```

  `Summary(total, succeeded, failed, cancelled, artists, message())`. `Reporter` is a no-op base with `log/status/progress/track/ask_upgrade` — subclass it for console output. **The headless "missing" flow passes `prompt_upgrades=False`** so plain-file upgrades happen silently. Upstream's own test stubs the engine by monkeypatching `downloader.run_provider` (it is imported into the `downloader` namespace).
- `lyricsdl/config.py` — singleton `config` (a dict) read by the engine. Keys used: `music_dir`, `providers_order`, `providers_enabled` (dict name→bool), `lang`, `allow_plain_fallback`, `upgrade_plain_to_synced`, `auto_upgrade_plain`, `strip_cjk`, `reject_non_ascii`, `reject_non_ascii_ratio`, `concurrency`. **Import side effect:** module import calls `config.save()`, writing `lyrics_gui_config.json` next to the package (silently ignored if it fails — keep the file git-ignored).
- `lyricsdl/providers.py` — wraps the `syncedlyrics` CLI (preferred when on PATH) or the in-process library; `LYRICSDL_BACKEND=cli|inproc|none` forces one. Per-lookup timeout is 120 s. Before a bulk run the engine probes providers with the `HEALTH_QUERY` ("Bohemian Rhapsody Queen") and drops providers that fail it.
- Upstream ships offline **self-check tests** (`tests/test_library.py`, `tests/test_downloader.py`) that run as plain scripts (`python tests/test_x.py`, print `ok`). They do no network I/O (they stub `run_provider` and the `syncedlyrics` module) — we vendor and run them in CI.
- **Pinned commit for vendoring:** `ac72ca318e43a264978206395247ca5703f63788` (current `main` at plan time).

## Target repository layout

```
truenas-lyrics-downloader/
├── .github/workflows/ci.yml
├── .dockerignore
├── .gitignore
├── LICENSE
├── UPSTREAM.md
├── README.md
├── docker-compose.example.yml
├── Dockerfile
├── requirements.txt
├── requirements-dev.txt
├── lyricsdl/                  # vendored upstream core (5 files, pinned SHA)
│   ├── __init__.py
│   ├── config.py
│   ├── library.py
│   ├── downloader.py
│   └── providers.py
├── app/                       # our headless service
│   ├── __init__.py
│   ├── settings.py
│   ├── reporter.py
│   ├── runner.py
│   ├── scheduler.py
│   ├── main.py
│   └── entrypoint.py
├── scripts/sync_upstream.sh
└── tests/
    ├── test_settings.py
    ├── test_reporter.py
    ├── test_runner.py
    ├── test_scheduler.py
    ├── test_main.py
    ├── test_entrypoint.py
    └── upstream/              # vendored upstream self-checks (run as scripts)
        ├── test_library.py
        └── test_downloader.py
```

## Conventions

- All commands run from the **repo root**. Run tests with `python -m pytest tests --ignore=tests/upstream -v` (works because `python -m` puts the repo root on `sys.path`).
- Commit style: `feat:` / `test:` / `chore:` / `docs:` prefixes, one commit per task.
- Prerequisites on the executing machine: git, Python 3.10+, Docker, `gh` CLI (for repo creation; web UI fallback given).

---

### Task 0: Create the repository

**Files:**
- Create: the GitHub repo `truenas-lyrics-downloader` (or your chosen name)

- [ ] **Step 1: Create the repo via gh CLI (or GitHub web UI)**

```bash
export GH_USER=$(gh api user --jq .login)   # your GitHub username
gh repo create truenas-lyrics-downloader --public \
  --description "Headless Docker app that periodically adds synced .lrc lyrics to a music library — built for TrueNAS SCALE"
```

Expected: `gh` prints the new repo URL. (Web fallback: github.com → New repository → name `truenas-lyrics-downloader`, Public, no README/gitignore/license yet.)

- [ ] **Step 2: Clone it and copy this plan in**

```bash
git clone https://github.com/$GH_USER/truenas-lyrics-downloader.git
cd truenas-lyrics-downloader
mkdir -p docs/plans
cp ../dsf/docs/superpowers/plans/2026-12-15-truenas-lyrics-downloader.md docs/plans/
```

(Adjust the source path to wherever this plan file lives on the executing machine.)

- [ ] **Step 3: First commit**

```bash
git add docs/plans/2026-12-15-truenas-lyrics-downloader.md
git commit -m "docs: add implementation plan"
git push -u origin main
```

Expected: push succeeds, `git log --oneline` shows the commit.

### Task 1: Repo scaffolding

**Files:**
- Create: `.gitignore`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`, `LICENSE`, `UPSTREAM.md`, `scripts/sync_upstream.sh`

- [ ] **Step 1: Create `.gitignore`**

```gitignore
__pycache__/
*.py[cod]
.venv/
venv/
.pytest_cache/
.coverage
*.egg-info/
dist/
build/
# Written by the vendored engine at import time (lyricsdl/config.py).
lyrics_gui_config.json
```

- [ ] **Step 2: Create `.dockerignore`**

```dockerignore
.git
.github
docs
tests
scripts
*.md
.gitignore
.dockerignore
docker-compose.example.yml
requirements-dev.txt
```

- [ ] **Step 3: Create `requirements.txt`**

```
syncedlyrics>=1.0.0,<2.0.0
```

- [ ] **Step 4: Create `requirements-dev.txt`**

```
pytest>=8.0,<9.0
```

- [ ] **Step 5: Create `LICENSE`** (MIT; upstream has no LICENSE file, only the README statement)

```
MIT License

Copyright (c) 2026 the truenas-lyrics-downloader contributors

Portions derived from "Synced Lyrics Downloader"
(https://github.com/amitbrown21/synced-lyrics-downloader),
released under the MIT License.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

- [ ] **Step 6: Create `UPSTREAM.md`**

```markdown
# Upstream provenance

This repository vendors the headless core of
[amitbrown21/synced-lyrics-downloader](https://github.com/amitbrown21/synced-lyrics-downloader)
(`lyricsdl/` minus `lyricsdl/ui/`).

- Source repo: https://github.com/amitbrown21/synced-lyrics-downloader
- Pinned commit: `ac72ca318e43a264978206395247ca5703f63788`
- Upstream license: MIT (stated in the upstream README)
- Vendored files:
  - `lyricsdl/__init__.py`
  - `lyricsdl/config.py`
  - `lyricsdl/library.py`
  - `lyricsdl/downloader.py`
  - `lyricsdl/providers.py`
  - `tests/upstream/test_library.py`
  - `tests/upstream/test_downloader.py`
- To update: change the pinned commit above, then run `scripts/sync_upstream.sh`.

The vendored code is imported as-is. The service wrapper in `app/` drives it
headlessly: `library.find_missing()` to discover tracks, then
`downloader.download_targets(..., prompt_upgrades=False)` to fetch lyrics.
```

- [ ] **Step 7: Create `scripts/sync_upstream.sh`**

```sh
#!/bin/sh
# Refresh the vendored lyricsdl core from the upstream repo at the pinned SHA.
set -eu

UPSTREAM_REPO="amitbrown21/synced-lyrics-downloader"
UPSTREAM_SHA="${UPSTREAM_SHA:-$(sed -n 's/^- Pinned commit: `\(.*\)`$/\1/p' UPSTREAM.md)}"
BASE="https://raw.githubusercontent.com/$UPSTREAM_REPO/$UPSTREAM_SHA"

mkdir -p lyricsdl tests/upstream
for f in __init__.py config.py library.py downloader.py providers.py; do
  curl -fsSL "$BASE/lyricsdl/$f" -o "lyricsdl/$f"
done
for f in test_library.py test_downloader.py; do
  curl -fsSL "$BASE/tests/$f" -o "tests/upstream/$f"
done
echo "Vendored lyricsdl core + upstream self-checks at $UPSTREAM_SHA"
```

- [ ] **Step 8: Verify and commit**

```bash
git status --short
git add .gitignore .dockerignore requirements.txt requirements-dev.txt LICENSE UPSTREAM.md scripts/sync_upstream.sh
git commit -m "chore: scaffold repo metadata and upstream provenance"
git push
```

Expected: 7 new files staged, nothing else.

### Task 2: Vendor the upstream engine core

**Files:**
- Create: `lyricsdl/__init__.py`, `lyricsdl/config.py`, `lyricsdl/library.py`, `lyricsdl/downloader.py`, `lyricsdl/providers.py`

- [ ] **Step 1: Download the 5 core files at the pinned commit**

```bash
SHA=ac72ca318e43a264978206395247ca5703f63788
BASE="https://raw.githubusercontent.com/amitbrown21/synced-lyrics-downloader/$SHA/lyricsdl"
mkdir -p lyricsdl
for f in __init__.py config.py library.py downloader.py providers.py; do
  curl -fsSL "$BASE/$f" -o "lyricsdl/$f"
done
```

Windows (PowerShell) equivalent: for each file run
`Invoke-WebRequest -UseBasicParsing "$BASE/__init__.py" -OutFile "lyricsdl\__init__.py"` (etc.).

- [ ] **Step 2: Install deps and smoke-test the vendored core**

```bash
pip install -r requirements.txt
python -c "import inspect; from lyricsdl import downloader, library; print(inspect.signature(downloader.download_targets)); print(library.lrc_path_for('X/01 Song.mp3'))"
```

Expected output:

```
(targets: list[str], *, music_dir: str, reporter: Reporter, cancel: Callable[[], bool], prompt_upgrades: bool = True, headline: str = 'Processing') -> Summary
X/01 Song.lrc
```

If the signature differs, the pinned commit has drifted — stop and re-pin `UPSTREAM.md`/`SHA` to what you actually downloaded.

- [ ] **Step 3: Confirm no GUI dependency is pulled in**

```bash
python -c "import lyricsdl; import sys; assert 'customtkinter' not in sys.modules and 'tkinter' not in sys.modules, sys.modules.keys(); print('headless import ok')"
```

Expected: `headless import ok`.

- [ ] **Step 4: Commit**

```bash
git add lyricsdl/
git commit -m "chore: vendor upstream lyricsdl core at ac72ca3"
git push
```

### Task 3: Vendor and run the upstream self-checks

**Files:**
- Create: `tests/upstream/test_library.py`, `tests/upstream/test_downloader.py`

- [ ] **Step 1: Download the self-check scripts**

```bash
SHA=ac72ca318e43a264978206395247ca5703f63788
BASE="https://raw.githubusercontent.com/amitbrown21/synced-lyrics-downloader/$SHA/tests"
mkdir -p tests/upstream
curl -fsSL "$BASE/test_library.py"   -o tests/upstream/test_library.py
curl -fsSL "$BASE/test_downloader.py" -o tests/upstream/test_downloader.py
```

- [ ] **Step 2: Run both self-checks**

```bash
python tests/upstream/test_library.py
python tests/upstream/test_downloader.py
```

Expected: each prints `ok` and exits 0. These are offline (they stub `run_provider` and the `syncedlyrics` module).

- [ ] **Step 3: Commit**

```bash
git add tests/upstream/
git commit -m "test: vendor upstream offline self-checks"
git push
```

### Task 4: `app/settings.py` — env vars → engine config (TDD)

**Files:**
- Create: `app/__init__.py`, `app/settings.py`
- Test: `tests/test_settings.py`

- [ ] **Step 1: Create `app/__init__.py`**

```python
"""NAS lyrics service: headless wrapper around the vendored lyricsdl core."""

__version__ = "0.1.0"
```

- [ ] **Step 2: Write the failing test — `tests/test_settings.py`**

```python
from app.settings import Settings


def test_defaults():
    s = Settings.from_env({})
    assert s.music_dir == "/music"
    assert s.interval_hours == 24.0
    assert s.run_once is False
    assert s.providers == ["Lrclib", "Musixmatch", "Megalobiz", "NetEase"]
    assert s.allow_plain_fallback is False
    assert s.lang == "en"
    assert s.concurrency == 4
    assert s.upgrade_plain is False
    assert s.strip_cjk is True
    assert s.reject_non_ascii is True
    assert s.log_level == "INFO"


def test_custom_env():
    s = Settings.from_env({
        "MUSIC_DIR": "/mnt/music",
        "INTERVAL_HOURS": "0.5",
        "RUN_ONCE": "1",
        "PROVIDERS": "Genius, Lrclib",
        "ALLOW_PLAIN_FALLBACK": "yes",
        "LANG": "de",
        "CONCURRENCY": "16",
        "UPGRADE_PLAIN": "true",
        "STRIP_CJK": "0",
        "REJECT_NON_ASCII": "off",
        "LOG_LEVEL": "debug",
    })
    assert s.music_dir == "/mnt/music"
    assert s.interval_hours == 0.5
    assert s.run_once is True
    assert s.providers == ["Genius", "Lrclib"]
    assert s.allow_plain_fallback is True
    assert s.lang == "de"
    assert s.concurrency == 16
    assert s.upgrade_plain is True
    assert s.strip_cjk is False
    assert s.reject_non_ascii is False
    assert s.log_level == "DEBUG"


def test_concurrency_clamped():
    assert Settings.from_env({"CONCURRENCY": "99"}).concurrency == 16
    assert Settings.from_env({"CONCURRENCY": "0"}).concurrency == 1
    assert Settings.from_env({"CONCURRENCY": "abc"}).concurrency == 4


def test_apply_to_engine():
    s = Settings.from_env({
        "MUSIC_DIR": "/x",
        "PROVIDERS": "Lrclib,Genius",
        "LANG": "de",
        "CONCURRENCY": "2",
        "UPGRADE_PLAIN": "1",
        "ALLOW_PLAIN_FALLBACK": "1",
    })
    cfg = {}
    s.apply_to_engine(cfg)
    assert cfg["music_dir"] == "/x"
    assert cfg["providers_enabled"] == {"Lrclib": True, "Genius": True}
    assert cfg["providers_order"] == [
        "Lrclib", "Genius", "Musixmatch", "Megalobiz", "NetEase"]
    assert cfg["lang"] == "de"
    assert cfg["concurrency"] == 2
    assert cfg["auto_upgrade_plain"] is True
    assert cfg["upgrade_plain_to_synced"] is True
    assert cfg["allow_plain_fallback"] is True
    assert cfg["strip_cjk"] is True
    assert cfg["reject_non_ascii"] is True
```

- [ ] **Step 3: Run the test to verify it fails**

Run: `python -m pytest tests/test_settings.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.settings'`.

- [ ] **Step 4: Implement `app/settings.py`**

```python
"""Environment-driven settings for the headless service.

Maps a small set of env vars onto the vendored ``lyricsdl.config`` dict, so
the engine keeps its single source of truth and this service stays stateless.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

# Must match upstream lyricsdl/config.py ALL_PROVIDERS.
ALL_PROVIDERS = ["Lrclib", "Musixmatch", "Megalobiz", "NetEase", "Genius"]
DEFAULT_PROVIDERS = ["Lrclib", "Musixmatch", "Megalobiz", "NetEase"]


def _parse_bool(raw: str | None, default: bool) -> bool:
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _parse_float(raw: str | None, default: float) -> float:
    if raw is None:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _parse_int(raw: str | None, default: int) -> int:
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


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
    def from_env(cls, environ: dict[str, str] | None = None) -> "Settings":
        env = os.environ if environ is None else environ
        providers = [
            p.strip()
            for p in env.get("PROVIDERS", ",".join(DEFAULT_PROVIDERS)).split(",")
            if p.strip()
        ]
        return cls(
            music_dir=env.get("MUSIC_DIR", "/music"),
            interval_hours=_parse_float(env.get("INTERVAL_HOURS"), 24.0),
            run_once=_parse_bool(env.get("RUN_ONCE"), False),
            providers=providers,
            allow_plain_fallback=_parse_bool(env.get("ALLOW_PLAIN_FALLBACK"), False),
            lang=env.get("LANG", "en"),
            concurrency=max(1, min(16, _parse_int(env.get("CONCURRENCY"), 4))),
            upgrade_plain=_parse_bool(env.get("UPGRADE_PLAIN"), False),
            strip_cjk=_parse_bool(env.get("STRIP_CJK"), True),
            reject_non_ascii=_parse_bool(env.get("REJECT_NON_ASCII"), True),
            log_level=env.get("LOG_LEVEL", "INFO").upper(),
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
        cfg["upgrade_plain_to_synced"] = self.upgrade_plain
        cfg["strip_cjk"] = self.strip_cjk
        cfg["reject_non_ascii"] = self.reject_non_ascii
        cfg["concurrency"] = self.concurrency
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `python -m pytest tests/test_settings.py -v`
Expected: `4 passed`.

- [ ] **Step 6: Commit**

```bash
git add app/__init__.py app/settings.py tests/test_settings.py
git commit -m "feat: env-driven settings mapped onto the engine config"
git push
```

### Task 5: `app/reporter.py` — console Reporter (TDD)

**Files:**
- Create: `app/reporter.py`
- Test: `tests/test_reporter.py`

- [ ] **Step 1: Write the failing test — `tests/test_reporter.py`**

```python
import logging

from app.reporter import LogReporter


def test_track_and_status_routing(caplog):
    reporter = LogReporter()
    with caplog.at_level(logging.DEBUG, logger="app.engine"):
        reporter.log("hello", "warn")
        reporter.status("Done", "success")
        reporter.track("a.mp3", "synced", "Lrclib")
        reporter.track("b.mp3", "failed", "not found")
        reporter.track("c.mp3", "working")

    records = [r for r in caplog.records if r.name == "app.engine"]
    msgs = [(r.levelname, r.message) for r in records]
    assert ("WARNING", "hello") in msgs
    assert ("INFO", "status: Done") in msgs
    assert ("INFO", "track a.mp3: synced (Lrclib)") in msgs
    assert ("WARNING", "track b.mp3: failed (not found)") in msgs
    assert ("DEBUG", "track c.mp3: working") in msgs


def test_ask_upgrade_defaults_to_no():
    reporter = LogReporter()
    assert reporter.ask_upgrade("Song", lambda: False) == (False, False)
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest tests/test_reporter.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.reporter'`.

- [ ] **Step 3: Implement `app/reporter.py`**

```python
"""A Reporter that writes engine events to the service log."""

from __future__ import annotations

import logging

from lyricsdl.downloader import Reporter

logger = logging.getLogger("app.engine")

_LEVELS = {
    "info": logging.INFO,
    "step": logging.INFO,
    "ok": logging.INFO,
    "warn": logging.WARNING,
    "error": logging.ERROR,
}


class LogReporter(Reporter):
    """Forward every engine event to stdout via the ``app.engine`` logger.

    ``queued``/``working``/progress chatter goes to DEBUG so a 24-hour cycle
    stays quiet; per-track outcomes land at INFO/WARNING.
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
        elif state == "kept":
            logger.info("track %s: %s", path, state)
        elif state in ("synced", "plain", "upgraded", "skipped"):
            logger.info("track %s: %s (%s)", path, state, detail)
        else:  # failed, cancelled
            logger.warning("track %s: %s (%s)", path, state, detail)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python -m pytest tests/test_reporter.py -v`
Expected: `2 passed`.

- [ ] **Step 5: Commit**

```bash
git add app/reporter.py tests/test_reporter.py
git commit -m "feat: logging reporter for the download engine"
git push
```

### Task 6: `app/runner.py` — one scan-and-download cycle (TDD)

**Files:**
- Create: `app/runner.py`
- Test: `tests/test_runner.py`

- [ ] **Step 1: Write the failing test — `tests/test_runner.py`**

```python
import json
import os

from lyricsdl import downloader

from app import runner


def _summary(**kw):
    s = downloader.Summary()
    for k, v in kw.items():
        setattr(s, k, v)
    return s


def test_run_cycle_downloads_missing(tmp_path, monkeypatch):
    calls = {}
    cancel = lambda: False

    def fake_find_missing(paths):
        calls["paths"] = paths
        return [str(tmp_path / "Artist" / "Album" / "01 Track.mp3")]

    def fake_download_targets(targets, *, music_dir, reporter, cancel, **kw):
        calls["targets"] = targets
        calls["music_dir"] = music_dir
        calls["cancel"] = cancel
        calls["kw"] = kw
        return _summary(total=1, succeeded=1, artists={"Artist"})

    monkeypatch.setattr(runner.library, "find_missing", fake_find_missing)
    monkeypatch.setattr(runner.downloader, "download_targets", fake_download_targets)

    summary = runner.run_cycle(str(tmp_path), cancel=cancel)

    assert calls["paths"] == [str(tmp_path)]
    assert calls["music_dir"] == str(tmp_path)
    assert calls["cancel"] is cancel
    assert calls["kw"]["prompt_upgrades"] is False
    assert summary.succeeded == 1


def test_run_cycle_nothing_to_do_skips_engine(tmp_path, monkeypatch):
    monkeypatch.setattr(runner.library, "find_missing", lambda paths: [])
    monkeypatch.setattr(
        runner.downloader,
        "download_targets",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not be called")),
    )
    summary = runner.run_cycle(str(tmp_path))
    assert summary.total == 0


def test_run_cycle_missing_dir_reports_zero(tmp_path):
    summary = runner.run_cycle(str(tmp_path / "does-not-exist"))
    assert summary.total == 0


def test_write_last_run(tmp_path):
    out = tmp_path / "last_run.json"
    runner.write_last_run(
        str(out), _summary(total=2, succeeded=1, failed=1, artists={"A", "B"})
    )
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["total"] == 2
    assert data["succeeded"] == 1
    assert data["failed"] == 1
    assert sorted(data["artists"]) == ["A", "B"]
    assert "finished_at_utc" in data
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest tests/test_runner.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.runner'`.

- [ ] **Step 3: Implement `app/runner.py`**

```python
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


def write_last_run(path: str, summary: downloader.Summary) -> None:
    """Write a JSON receipt of the last cycle (used by the HEALTHCHECK)."""
    payload = {
        "finished_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "succeeded": summary.succeeded,
        "failed": summary.failed,
        "total": summary.total,
        "cancelled": summary.cancelled,
        "artists": sorted(summary.artists),
    }
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
    except OSError:
        logger.exception("could not write last-run receipt to %s", path)


def run_cycle(
    music_dir: str,
    cancel: Callable[[], bool] | None = None,
    last_run_path: str | None = None,
) -> downloader.Summary:
    """Find tracks without lyrics and fetch them. Returns the engine summary."""
    cancel = cancel or (lambda: False)
    if not os.path.isdir(music_dir):
        logger.error("music dir does not exist: %s", music_dir)
        return downloader.Summary(total=0)

    missing = library.find_missing([music_dir])
    logger.info("scan found %d track(s) missing lyrics under %s", len(missing), music_dir)

    if missing:
        summary = downloader.download_targets(
            missing,
            music_dir=music_dir,
            reporter=LogReporter(),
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
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python -m pytest tests/test_runner.py -v`
Expected: `4 passed`.

- [ ] **Step 5: Commit**

```bash
git add app/runner.py tests/test_runner.py
git commit -m "feat: headless scan-and-download cycle"
git push
```

### Task 7: `app/scheduler.py` — periodic loop with graceful shutdown (TDD)

**Files:**
- Create: `app/scheduler.py`
- Test: `tests/test_scheduler.py`

- [ ] **Step 1: Write the failing test — `tests/test_scheduler.py`**

```python
from app.scheduler import Stoppable, run_forever


def test_run_forever_runs_then_stops_on_signal():
    ran = []
    stoppable = Stoppable(sleep_fn=lambda s: stoppable.stop())
    run_forever(lambda: ran.append(1), interval_hours=24.0, stoppable=stoppable)
    assert ran == [1]


def test_cycle_crash_does_not_kill_loop():
    ran = []
    calls = []

    def fake_sleep(seconds):
        calls.append(seconds)
        stoppable.stop()

    stoppable = Stoppable(sleep_fn=fake_sleep)

    def cycle():
        ran.append(1)
        if len(ran) == 1:
            raise RuntimeError("boom")

    run_forever(cycle, interval_hours=24.0, stoppable=stoppable)
    assert ran == [1, 1]
    assert calls == [24.0 * 3600.0]


def test_nonpositive_interval_runs_once_without_sleeping():
    ran = []
    stoppable = Stoppable(
        sleep_fn=lambda s: (_ for _ in ()).throw(AssertionError("must not sleep"))
    )
    run_forever(lambda: ran.append(1), interval_hours=0.0, stoppable=stoppable)
    assert ran == [1]


def test_stoppable_callable_reflects_event():
    stoppable = Stoppable(sleep_fn=lambda s: None)
    assert stoppable() is False
    stoppable.stop()
    assert stoppable() is True
    assert stoppable.sleep(1.0) is True
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest tests/test_scheduler.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.scheduler'`.

- [ ] **Step 3: Implement `app/scheduler.py`**

```python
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


def install_signal_handlers(stoppable: Stoppable) -> None:
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            signal.signal(sig, lambda *_: stoppable.stop())
        except (ValueError, OSError):
            pass  # not the main thread (tests)


def run_forever(
    run_cycle_fn: Callable[[], object],
    interval_hours: float,
    stoppable: Stoppable | None = None,
) -> None:
    """Run one cycle now, then every *interval_hours* until stopped.

    A crashed cycle is logged and the loop survives — the next interval still
    fires. A non-positive interval runs exactly once and returns.
    """
    stoppable = stoppable or Stoppable()
    install_signal_handlers(stoppable)
    while True:
        try:
            run_cycle_fn()
        except Exception:
            logger.exception("cycle crashed; retrying after the next interval")
        if interval_hours <= 0:
            logger.info("non-positive interval — ran once, exiting")
            return
        if stoppable.sleep(max(interval_hours * 3600.0, 60.0)):
            logger.info("shutdown requested — exiting")
            return
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python -m pytest tests/test_scheduler.py -v`
Expected: `4 passed`.

- [ ] **Step 5: Commit**

```bash
git add app/scheduler.py tests/test_scheduler.py
git commit -m "feat: periodic loop with graceful shutdown"
git push
```

### Task 8: `app/main.py` — CLI entry point (TDD)

**Files:**
- Create: `app/main.py`
- Test: `tests/test_main.py`

- [ ] **Step 1: Write the failing test — `tests/test_main.py`**

```python
from app import main as main_mod


def test_parse_args_defaults():
    args = main_mod.parse_args([])
    assert args.once is False
    assert args.interval is None
    assert args.music_dir is None


def test_parse_args_overrides():
    args = main_mod.parse_args(["--once", "--interval", "6", "--music-dir", "/data"])
    assert args.once is True
    assert args.interval == 6.0
    assert args.music_dir == "/data"


def test_main_run_once_calls_one_cycle(monkeypatch):
    cycles = []
    monkeypatch.setattr(
        main_mod, "run_cycle",
        lambda *a, **k: cycles.append((a, k)),
    )
    monkeypatch.setattr(
        main_mod, "run_forever",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("not for run-once")),
    )
    monkeypatch.setenv("RUN_ONCE", "1")
    monkeypatch.setenv("MUSIC_DIR", "/music")
    monkeypatch.setenv("INTERVAL_HOURS", "24")
    assert main_mod.main(["--once"]) == 0
    assert len(cycles) == 1
    (args, kwargs) = cycles[0]
    assert args[0] == "/music"
    assert kwargs["last_run_path"] == "/tmp/last_run.json"


def test_main_loops_with_interval(monkeypatch):
    monkeypatch.setattr(main_mod, "run_cycle", lambda *a, **k: None)
    forever = []
    monkeypatch.setattr(
        main_mod, "run_forever",
        lambda cycle, interval, stoppable=None: forever.append((cycle, interval)),
    )
    monkeypatch.delenv("RUN_ONCE", raising=False)
    monkeypatch.setenv("INTERVAL_HOURS", "12")
    assert main_mod.main([]) == 0
    assert forever[0][1] == 12.0
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest tests/test_main.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.main'`.

- [ ] **Step 3: Implement `app/main.py`**

```python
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
    last_run = os.environ.get("LAST_RUN_FILE", "/tmp/last_run.json")
    cycle = functools.partial(
        run_cycle, settings.music_dir, cancel=stoppable, last_run_path=last_run
    )

    if args.once or settings.run_once or settings.interval_hours <= 0:
        cycle()
        return 0
    run_forever(cycle, settings.interval_hours, stoppable=stoppable)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python -m pytest tests/test_main.py -v`
Expected: `4 passed`.

- [ ] **Step 5: Run the whole suite so far**

```bash
python -m pytest tests --ignore=tests/upstream -v
python tests/upstream/test_library.py
python tests/upstream/test_downloader.py
```

Expected: `18 passed` plus two `ok` lines.

- [ ] **Step 6: Commit**

```bash
git add app/main.py tests/test_main.py
git commit -m "feat: CLI entry point wiring settings, cycle and scheduler"
git push
```

### Task 9: `app/entrypoint.py` — PUID/PGID privilege drop (TDD)

**Files:**
- Create: `app/entrypoint.py`
- Test: `tests/test_entrypoint.py`

Why: TrueNAS host-path mounts keep their on-disk ownership. A root container would write root-owned `.lrc` files onto the share, invisible to your SMB user. The entrypoint drops to `PUID:PGID` (default 1000:1000) before exec'ing the app.

- [ ] **Step 1: Write the failing test — `tests/test_entrypoint.py`**

```python
from app import entrypoint


def test_drop_privileges_when_root(monkeypatch):
    calls = {}
    monkeypatch.setenv("PUID", "1234")
    monkeypatch.setenv("PGID", "5678")
    monkeypatch.setattr(entrypoint.os, "getuid", lambda: 0)
    monkeypatch.setattr(entrypoint.os, "setgroups", lambda g: calls.update(groups=g))
    monkeypatch.setattr(entrypoint.os, "setgid", lambda g: calls.update(gid=g))
    monkeypatch.setattr(entrypoint.os, "setuid", lambda u: calls.update(uid=u))

    entrypoint.drop_privileges()

    assert calls["gid"] == 5678
    assert calls["uid"] == 1234


def test_no_drop_when_not_root(monkeypatch):
    monkeypatch.delenv("PUID", raising=False)
    monkeypatch.setattr(entrypoint.os, "getuid", lambda: 1000)
    with monkeypatch.context() as m:
        m.setattr(entrypoint.os, "setuid",
                  lambda u: (_ for _ in ()).throw(AssertionError("no drop expected")))
        entrypoint.drop_privileges()


def test_main_execs_app_module(monkeypatch):
    calls = {}
    monkeypatch.setattr(entrypoint.os, "getuid", lambda: 1000)
    monkeypatch.setattr(entrypoint.sys, "argv", ["app/entrypoint.py"])
    monkeypatch.setattr(entrypoint.sys, "executable", "/usr/local/bin/python")
    monkeypatch.setattr(entrypoint.os, "execv",
                        lambda path, argv: calls.update(path=path, argv=argv))

    entrypoint.main()

    assert calls["path"] == "/usr/local/bin/python"
    assert calls["argv"] == ["/usr/local/bin/python", "-m", "app"]
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest tests/test_entrypoint.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.entrypoint'`.

- [ ] **Step 3: Implement `app/entrypoint.py`**

```python
"""Container entrypoint: drop to PUID:PGID (when root), then exec the app."""

from __future__ import annotations

import os
import sys


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, str(default)))
    except ValueError:
        return default


def drop_privileges() -> None:
    """If running as root, setgid/setuid to PUID:PGID (default 1000)."""
    if not hasattr(os, "getuid") or os.getuid() != 0:
        return
    uid = _env_int("PUID", 1000)
    gid = _env_int("PGID", 1000)
    if uid == 0 and gid == 0:
        return
    try:
        os.setgroups([])
    except (OSError, PermissionError, AttributeError):
        pass
    os.setgid(gid)
    os.setuid(uid)


def main() -> None:
    drop_privileges()
    argv = [sys.executable] + (sys.argv[1:] or ["-m", "app"])
    os.execv(argv[0], argv)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python -m pytest tests/test_entrypoint.py -v`
Expected: `3 passed`.

- [ ] **Step 5: Commit**

```bash
git add app/entrypoint.py tests/test_entrypoint.py
git commit -m "feat: entrypoint that drops to PUID/PGID before running"
git push
```

### Task 10: Docker image

**Files:**
- Create: `Dockerfile`, `docker-compose.example.yml`

- [ ] **Step 1: Create `Dockerfile`**

```dockerfile
# syntax=docker/dockerfile:1
FROM python:3.12-slim

LABEL org.opencontainers.image.title="truenas-lyrics-downloader" \
      org.opencontainers.image.description="Periodically adds synced .lrc lyrics to a music library (headless, TrueNAS-friendly)"

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    MUSIC_DIR=/music \
    INTERVAL_HOURS=24 \
    PUID=1000 \
    PGID=1000

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY lyricsdl/ lyricsdl/
COPY app/ app/

RUN mkdir -p /music

# Healthy while the last completed cycle is newer than 48 hours (2x the
# default interval). Raise this window if you set INTERVAL_HOURS > 48.
HEALTHCHECK --interval=10m --timeout=10s --start-period=5m \
    CMD python -c "import os,time; p='/tmp/last_run.json'; exit(0 if os.path.exists(p) and time.time()-os.path.getmtime(p)<172800 else 1)"

ENTRYPOINT ["python", "/app/app/entrypoint.py"]
CMD ["-m", "app"]
```

- [ ] **Step 2: Create `docker-compose.example.yml`** (copy the image name from the CI build later; replace `<your-username>` with your GitHub username)

```yaml
services:
  lyrics:
    image: ghcr.io/<your-username>/truenas-lyrics-downloader:latest
    container_name: truenas-lyrics
    restart: unless-stopped
    environment:
      MUSIC_DIR: /music
      INTERVAL_HOURS: "24"              # scan every N hours (0.5 = 30 min)
      RUN_ONCE: "0"                     # 1 = one scan, then exit
      PUID: "1000"                      # owner of the music share (see README)
      PGID: "1000"
      PROVIDERS: "Lrclib,Musixmatch,Megalobiz,NetEase"   # order = priority
      ALLOW_PLAIN_FALLBACK: "0"         # 1 = accept plain-text lyrics (Genius)
      UPGRADE_PLAIN: "0"                # 1 = replace plain .lrc with synced
      LANG: "en"
      CONCURRENCY: "4"
      STRIP_CJK: "1"
      REJECT_NON_ASCII: "1"
      LOG_LEVEL: "INFO"
    volumes:
      - /mnt/tank/music:/music          # your music dataset (read/write!)
```

- [ ] **Step 3: Build the image**

```bash
docker build -t truenas-lyrics-downloader:dev .
```

Expected: build finishes with no errors (takes a few minutes on first run).

- [ ] **Step 4: Smoke-test with RUN_ONCE against a tiny fixture**

```bash
mkdir -p /tmp/lyrics-smoke/Queen/"A Night At The Opera"
touch "/tmp/lyrics-smoke/Queen/A Night At The Opera/01 Bohemian Rhapsody.mp3"
docker run --rm \
  -e MUSIC_DIR=/music -e RUN_ONCE=1 -e PUID=0 -e PGID=0 \
  -v /tmp/lyrics-smoke:/music \
  truenas-lyrics-downloader:dev
```

(Windows: replace the fixture path with e.g. `C:\temp\lyrics-smoke` in both the `mkdir` and the `-v` mapping; `PUID=0` keeps the test run as root so it can write into your temp dir.)

Expected: logs show `scan found 1 track(s) missing lyrics`, then either `Saved [Lrclib/synced]` with a new `01 Bohemian Rhapsody.lrc` next to the mp3, or `not found` (network/provider dependent). Exit code 0 either way. If a `.lrc` appeared, delete it and re-run to confirm idempotency: second run reports nothing missing.

- [ ] **Step 5: Test graceful shutdown** (Linux/macOS)

```bash
docker run --rm -e MUSIC_DIR=/music -e RUN_ONCE=0 -e INTERVAL_HOURS=24 -v /tmp/lyrics-smoke:/music truenas-lyrics-downloader:dev &
sleep 15 && docker stop $(docker ps -q --filter ancestor=truenas-lyrics-downloader:dev)
```

Expected: the container exits within ~10 seconds of `docker stop` (sliced sleep + SIGTERM handler), logging `shutdown requested — exiting`.

- [ ] **Step 6: Commit**

```bash
git add Dockerfile docker-compose.example.yml
git commit -m "feat: docker image with privilege drop and healthcheck"
git push
```

### Task 11: CI — tests + image publish to GHCR

**Files:**
- Create: `.github/workflows/ci.yml`

- [ ] **Step 1: Create `.github/workflows/ci.yml`**

```yaml
name: ci

on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:

permissions:
  contents: read
  packages: write

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -r requirements.txt -r requirements-dev.txt
      - name: Run unit tests
        run: python -m pytest tests --ignore=tests/upstream -v
      - name: Run vendored upstream self-checks
        run: |
          python tests/upstream/test_library.py
          python tests/upstream/test_downloader.py

  build:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: docker/setup-qemu-action@v3
      - uses: docker/setup-buildx-action@v3
      - uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - uses: docker/metadata-action@v5
        id: meta
        with:
          images: ghcr.io/${{ github.repository }}
          tags: |
            type=sha
            type=raw,value=latest,enable=${{ github.ref == 'refs/heads/main' }}
            type=semver,pattern={{version}}
      - uses: docker/build-push-action@v6
        with:
          context: .
          platforms: linux/amd64,linux/arm64
          push: ${{ github.event_name == 'push' }}
          tags: ${{ steps.meta.outputs.tags }}
          labels: ${{ steps.meta.outputs.labels }}
```

- [ ] **Step 2: Push and watch the pipeline**

```bash
git add .github/workflows/ci.yml
git commit -m "ci: test suite, upstream self-checks, GHCR image publish"
git push
```

Then open the repo → Actions tab. Expected: both jobs green. The `build` job pushes `ghcr.io/<your-username>/truenas-lyrics-downloader:latest` (tagged from `main`) — note: new GHCR packages are **private by default**; TrueNAS must be able to pull it.

- [ ] **Step 3: Make the package public**

GitHub web → your profile → Packages → `truenas-lyrics-downloader` → Package settings → Danger Zone → Change visibility → **Public**. (Alternatively use a Docker registry login credential in TrueNAS; public is simpler.)

- [ ] **Step 4: Verify the published image**

```bash
docker pull ghcr.io/<your-username>/truenas-lyrics-downloader:latest
docker run --rm -e RUN_ONCE=1 -e PUID=0 -e PGID=0 -v /tmp/lyrics-smoke:/music ghcr.io/<your-username>/truenas-lyrics-downloader:latest
```

Expected: same smoke-test output as Task 10 Step 4, now from the published image.

### Task 12: README with TrueNAS SCALE setup guide

**Files:**
- Create: `README.md`

- [ ] **Step 1: Create `README.md` (part 1 — overview, env table)**

````markdown
# TrueNAS Lyrics Downloader

A headless Docker app that periodically scans a music folder and downloads
synced (`.lrc`) lyrics for every track missing them. Built on the headless
core of [amitbrown21/synced-lyrics-downloader](https://github.com/amitbrown21/synced-lyrics-downloader)
(vendored — see [UPSTREAM.md](UPSTREAM.md)).

- Saves `Track Name.lrc` next to each audio file (same name, `.lrc` extension)
- Synced lyrics first (Lrclib, Musixmatch, Megalobiz, NetEase), optional plain
  fallback via Genius
- Scans only what is missing; already-lyric'd tracks are never touched
- Runs forever on an interval, or once (`RUN_ONCE=1`) for testing/cron
- Writes files as `PUID:PGID` so they stay readable over SMB
- Multi-arch image published to GHCR (amd64 + arm64)

## How it works

Each cycle: walk `MUSIC_DIR` for `.mp3`/`.flac` files → find those with no
sibling `.lrc` → fetch lyrics through `syncedlyrics` (several tracks in
parallel) → write the `.lrc` beside the track → log a summary and update
`/tmp/last_run.json` (used by the healthcheck) → sleep `INTERVAL_HOURS`.

## Environment variables

| Variable             | Default                                  | Description                                            |
|----------------------|------------------------------------------|--------------------------------------------------------|
| `MUSIC_DIR`          | `/music`                                 | Music library to scan (bind-mount your dataset here)   |
| `INTERVAL_HOURS`     | `24`                                     | Hours between cycles (`0.5` = 30 min; `0` = run once)  |
| `RUN_ONCE`           | `0`                                      | `1` = run a single cycle and exit                      |
| `PUID` / `PGID`      | `1000` / `1000`                          | UID/GID used to write files (must own the music dir)   |
| `PROVIDERS`          | `Lrclib,Musixmatch,Megalobiz,NetEase`    | Comma list, order = priority; add `Genius` for plain   |
| `ALLOW_PLAIN_FALLBACK`| `0`                                     | `1` = accept plain-text lyrics when synced fail        |
| `UPGRADE_PLAIN`      | `0`                                      | `1` = replace existing plain `.lrc` with synced        |
| `LANG`               | `en`                                     | Preferred lyrics language code                          |
| `CONCURRENCY`        | `4`                                      | Parallel lookups (1–16)                                |
| `STRIP_CJK`          | `1`                                      | Remove CJK lines from results                          |
| `REJECT_NON_ASCII`   | `1`                                      | Reject mostly-non-ASCII results                        |
| `LOG_LEVEL`          | `INFO`                                   | `DEBUG` shows per-lookup chatter                       |
| `LAST_RUN_FILE`      | `/tmp/last_run.json`                     | Last-cycle receipt (healthcheck reads the default)     |

CLI overrides (useful for `docker run --rm`): `--once`, `--interval HOURS`,
`--music-dir PATH`.
````

- [ ] **Step 2: Append the TrueNAS guide and the rest of `README.md`**

````markdown
## Deploying on TrueNAS SCALE

Requires TrueNAS SCALE (Docker/containers). TrueNAS **CORE** (FreeBSD jails)
cannot run Docker images.

1. **Find the music dataset owner.** In the TrueNAS shell run `id` for the
   user that owns the music share (often the `apps` user, uid 568 on newer
   SCALE, or 1000 on older). Note the uid and gid — you will set `PUID`/`PGID`
   to these values so written `.lrc` files stay readable over SMB.
2. **Apps → Discover Apps → Custom App** (24.10+: "Custom App" YAML; older
   SCALE: "Launch Docker Image"). Set:
   - **Image repository:** `ghcr.io/<your-username>/truenas-lyrics-downloader:latest`
   - **Container Environment Variables:** add the variables from the table
     above. Start with `RUN_ONCE: "1"` to verify before switching to the loop.
   - **Storage:** add a **Host Path** volume: host `/mnt/tank/music` →
     container `/music`. The dataset must be writable by `PUID`.
   - **Resources:** 256 MB RAM / 1 CPU is plenty.
   - Enable **Auto-start** once verified.
3. **First run:** keep `RUN_ONCE=1`, open the app's **Logs** (Workloads → your
   app → Logs). You should see `scan found N track(s) missing lyrics` and
   per-track results. Check that `.lrc` files appear next to the tracks and
   are owned by your SMB user.
4. **Go periodic:** set `RUN_ONCE=0` (or remove it) and `INTERVAL_HOURS`
   (default 24). The app scans immediately on start, then every interval.
   `docker stop`/TrueNAS stop shuts it down within seconds.

The app needs **outbound internet** to reach the lyric providers — no
inbound ports are used.

### Updating

```text
ghcr.io/<your-username>/truenas-lyrics-downloader:latest  → rebuilds on every push to main
ghcr.io/<your-username>/truenas-lyrics-downloader:vX.Y.Z  → immutable release tags
```

In TrueNAS: edit the app, update the image tag, Save. Pin to a `vX.Y.Z` tag
if you prefer updates you control.

### Limitations (inherited from the upstream engine)

- Only `.mp3` and `.flac` files are scanned.
- Artist/album detection assumes the `Artist/Album/Track.ext` layout; a flat
  folder still works for *finding* tracks, but artist-based queries degrade.
- Plain `.txt` lyric files are not treated as existing lyrics — such tracks
  are re-fetched (saved as `.lrc`).
- Providers are third-party services; some tracks will simply not be found.

### Attribution

Lyrics engine vendored from
[amitbrown21/synced-lyrics-downloader](https://github.com/amitbrown21/synced-lyrics-downloader)
(MIT) at commit `ac72ca318e43a264978206395247ca5703f63788` — see
[UPSTREAM.md](UPSTREAM.md).
````

- [ ] **Step 3: Render-check and commit**

```bash
git status --short
git add README.md
git commit -m "docs: usage, env reference and TrueNAS SCALE setup guide"
git push
```

Expected: only `README.md` staged. Give the table a quick visual check on GitHub after the push.

### Task 13: Release and final verification

- [ ] **Step 1: Full local verification pass**

```bash
python -m pytest tests --ignore=tests/upstream -v      # 21 passed
python tests/upstream/test_library.py                  # ok
python tests/upstream/test_downloader.py               # ok
docker build -t truenas-lyrics-downloader:dev .        # builds
```

- [ ] **Step 2: Cut a release tag (also builds a pinned `v0.1.0` image)**

```bash
git tag v0.1.0
git push origin v0.1.0
```

Expected: Actions runs again; `ghcr.io/<your-username>/truenas-lyrics-downloader:v0.1.0` appears under Packages.

- [ ] **Step 3: Confirm the acceptance criteria**

1. New repo exists and CI is green.
2. `docker run` with `RUN_ONCE=1` adds `.lrc` files to a music folder for tracks missing them, and touches nothing that already has lyrics.
3. The container runs periodically (`INTERVAL_HOURS`) and stops cleanly on `docker stop`.
4. TrueNAS SCALE can install it via Custom App using only the README.

Done.

---

## Self-review notes (run by the plan author)

- **Spec coverage:** new repo (T0) · reuse of the base project's engine (T2–T3 vendoring at a pinned SHA with provenance) · Docker app (T10) · TrueNAS guidance (T12 + compose example) · periodic scanning (T7 scheduler, T8 main) · designated folder (`MUSIC_DIR`) · only-missing tracks (engine `find_missing`, T6).
- **Placeholder scan:** the only substitution points are deliberately user-specific (`<your-username>` for GHCR/compose, the local plan path) and are each flagged inline.
- **Type consistency:** `Settings` fields (`music_dir, interval_hours, run_once, providers, allow_plain_fallback, lang, concurrency, upgrade_plain, strip_cjk, reject_non_ascii, log_level`) are used identically in `main.py` and all tests; engine config keys match `lyricsdl/config.py`; `Stoppable(sleep_fn=...)` and `run_forever(cycle, interval_hours, stoppable=...)` signatures match every call site and test.
















