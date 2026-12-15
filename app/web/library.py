"""Library inspection and folder browsing for the console."""

from __future__ import annotations

import os
import time

from lyricsdl import library as engine

MAX_SELECTION = 2000
MAX_DIRS = 300

_STATE_LABELS = {
    "synced": "synced",
    "plain": "plain",
    "incomplete": "incomplete",
    "none": "missing",
}


def _now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _empty_counts() -> dict:
    return {"tracks": 0, "synced": 0, "plain": 0, "incomplete": 0, "missing": 0}


def _inside(root: str, target: str) -> bool:
    try:
        return os.path.commonpath([root, target]) == root
    except ValueError:
        return False


def _track_state(song: str) -> str:
    state = engine.analyze_lrc(engine.lrc_path_for(song))
    return _STATE_LABELS.get(state, "missing")


def scan_library(music_dir: str) -> dict:
    """Walk *music_dir* and report every track with its lyric state.

    Groups follow the upstream layout (Artist / Album / Track). A track with
    no sibling ``.lrc`` is ``missing``; otherwise the ``.lrc``'s analyzed state
    is used (synced, plain or incomplete).
    """
    counts = _empty_counts()
    result = {
        "music_dir": music_dir,
        "exists": os.path.isdir(music_dir),
        "scanned_at": _now_iso(),
        "counts": counts,
        "artists": [],
    }
    if not result["exists"]:
        return result

    artists: dict[str, dict] = {}
    for song in engine.find_audio_files(music_dir):
        rel = os.path.relpath(song, os.path.abspath(music_dir))
        parts = rel.split(os.sep)
        artist_name = parts[0] if len(parts) >= 2 else "(root)"
        album_name = parts[1] if len(parts) >= 3 else "(no album)"
        state = _track_state(song)

        artist = artists.setdefault(
            artist_name,
            {"name": artist_name, "counts": _empty_counts(), "albums": {}},
        )
        album = artist["albums"].setdefault(
            album_name,
            {"name": album_name, "counts": _empty_counts(), "tracks": []},
        )
        album["tracks"].append({"name": parts[-1], "path": song, "state": state})
        for bucket in (counts, artist["counts"], album["counts"]):
            bucket["tracks"] += 1
            bucket[state] += 1

    for name in sorted(artists, key=str.casefold):
        artist = artists[name]
        albums = [artist["albums"][key]
                  for key in sorted(artist["albums"], key=str.casefold)]
        result["artists"].append(
            {"name": artist["name"], "counts": artist["counts"], "albums": albums})
    return result


def _direct_audio(path: str) -> int:
    count = 0
    try:
        for entry in os.scandir(path):
            if entry.is_file() and engine.is_audio(entry.name):
                count += 1
    except OSError:
        return 0
    return count


def _child_dirs(path: str) -> int:
    count = 0
    try:
        for entry in os.scandir(path):
            if not entry.name.startswith(".") and entry.is_dir():
                count += 1
    except OSError:
        return 0
    return count


def list_directory(path: str, browse_root: str) -> dict:
    """One folder level for the console's folder picker.

    Browsing is confined to *browse_root* (WEB_UI_BROWSE_ROOT). Each child
    directory reports how many audio files it holds directly and how many
    subdirectories it has, so a music folder is recognisable before opening.
    """
    root = os.path.realpath(browse_root)
    target = os.path.realpath(path)
    if not _inside(root, target):
        raise ValueError("That folder is outside the browsable area")
    if not os.path.isdir(target):
        raise ValueError("Folder not found")
    try:
        entries = sorted(os.scandir(target), key=lambda e: e.name.casefold())
    except OSError as exc:
        raise ValueError(f"Cannot read this folder: {exc.strerror or exc}") from exc

    dirs = []
    truncated = False
    for entry in entries:
        if entry.name.startswith("."):
            continue
        try:
            is_dir = entry.is_dir()
        except OSError:
            continue
        if not is_dir:
            continue
        if len(dirs) >= MAX_DIRS:
            truncated = True
            break
        dirs.append({
            "name": entry.name,
            "path": entry.path,
            "audio": _direct_audio(entry.path),
            "dirs": _child_dirs(entry.path),
        })

    parent = os.path.dirname(target)
    parent_out = parent if parent != target and _inside(root, parent) else None
    return {
        "path": target,
        "parent": parent_out,
        "audio_here": _direct_audio(target),
        "dirs": dirs,
        "truncated": truncated,
    }


def validate_selection(paths, music_dir: str) -> list[str]:
    """Validate selected track paths for a targeted fetch; returns real paths."""
    if not isinstance(paths, list) or not paths:
        raise ValueError("No tracks were given")
    if len(paths) > MAX_SELECTION:
        raise ValueError(f"Too many tracks in one request (max {MAX_SELECTION})")
    root = os.path.realpath(music_dir)
    cleaned: list[str] = []
    seen: set[str] = set()
    for raw in paths:
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError("Every track path must be text")
        real = os.path.realpath(raw)
        if not _inside(root, real):
            raise ValueError("A selected track is outside the music folder")
        if not os.path.isfile(real):
            raise ValueError("Track not found: " + os.path.basename(raw))
        if not engine.is_audio(real):
            raise ValueError("Not an audio file: " + os.path.basename(raw))
        if real not in seen:
            seen.add(real)
            cleaned.append(real)
    return cleaned
