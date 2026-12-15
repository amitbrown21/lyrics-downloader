import os

import pytest

from app.web.library import list_directory, scan_library, validate_selection

SYNCED = "\n".join(f"[00:{i:02d}.00] line {i} with enough words" for i in range(8)) + "\n"
PLAIN = "\n".join(f"line {i} of the lyrics" for i in range(8)) + "\n"
INCOMPLETE = "[00:01.00] one\n[00:02.00] two\n"


def _touch(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").close()


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


@pytest.fixture()
def music(tmp_path):
    root = tmp_path / "music"
    _touch(str(root / "Queen" / "A Night At The Opera" / "01 Bohemian Rhapsody.mp3"))
    _write(str(root / "Queen" / "A Night At The Opera" / "01 Bohemian Rhapsody.lrc"),
           SYNCED)
    _touch(str(root / "Queen" / "A Night At The Opera" / "02 Love of My Life.mp3"))
    _write(str(root / "Queen" / "A Night At The Opera" / "02 Love of My Life.lrc"),
           PLAIN)
    _touch(str(root / "Queen" / "A Night At The Opera" / "03 Don't Stop Me Now.mp3"))
    _touch(str(root / "Queen" / "Innuendo" / "01 Innuendo.mp3"))
    _write(str(root / "Queen" / "Innuendo" / "01 Innuendo.lrc"), INCOMPLETE)
    _touch(str(root / "No One" / "Demo Tape" / "01 Placeholder Track.mp3"))
    _touch(str(root / "loose.flac"))
    return str(root)


def test_scan_library_reports_states_and_counts(music):
    result = scan_library(music)
    assert result["exists"] is True
    assert result["counts"] == {
        "tracks": 6, "synced": 1, "plain": 1, "incomplete": 1, "missing": 3}
    names = [artist["name"] for artist in result["artists"]]
    assert names == ["(root)", "No One", "Queen"]
    queen = result["artists"][2]
    assert queen["counts"]["tracks"] == 4
    assert queen["counts"]["missing"] == 1
    albums = {album["name"]: album for album in queen["albums"]}
    assert list(albums) == ["A Night At The Opera", "Innuendo"]
    tracks = {t["name"]: t["state"]
              for t in albums["A Night At The Opera"]["tracks"]}
    assert tracks == {
        "01 Bohemian Rhapsody.mp3": "synced",
        "02 Love of My Life.mp3": "plain",
        "03 Don't Stop Me Now.mp3": "missing",
    }
    assert albums["Innuendo"]["tracks"][0]["state"] == "incomplete"
    loose = result["artists"][0]["albums"][0]["tracks"][0]
    assert loose["name"] == "loose.flac" and loose["state"] == "missing"


def test_scan_library_missing_dir(tmp_path):
    result = scan_library(str(tmp_path / "nope"))
    assert result["exists"] is False
    assert result["counts"]["tracks"] == 0
    assert result["artists"] == []


def test_list_directory_reports_child_audio_and_parent(music):
    listing = list_directory(music, music)
    assert listing["parent"] is None
    names = [entry["name"] for entry in listing["dirs"]]
    assert names == ["No One", "Queen"]
    queen = listing["dirs"][1]
    assert queen["audio"] == 0 and queen["dirs"] == 2

    inside = list_directory(queen["path"], music)
    assert inside["path"].endswith("Queen")
    assert inside["parent"] is not None
    album = [entry for entry in inside["dirs"]
             if entry["name"] == "A Night At The Opera"][0]
    assert album["audio"] == 3


def test_list_directory_confined_to_browse_root(music, tmp_path):
    with pytest.raises(ValueError):
        list_directory(str(tmp_path), music)
    with pytest.raises(ValueError):
        list_directory(str(tmp_path / "music" / "Nope"), music)


def test_validate_selection(music):
    root = music
    song = os.path.join(root, "Queen", "A Night At The Opera",
                        "03 Don't Stop Me Now.mp3")
    assert validate_selection([song, song], root) == [os.path.realpath(song)]
    with pytest.raises(ValueError):
        validate_selection([], root)
    with pytest.raises(ValueError):
        validate_selection("not a list", root)
    with pytest.raises(ValueError):
        validate_selection([os.path.join(root, "missing.mp3")], root)
    with pytest.raises(ValueError):
        validate_selection(
            [os.path.join(root, "Queen", "A Night At The Opera",
                          "01 Bohemian Rhapsody.lrc")], root)
    with pytest.raises(ValueError):
        validate_selection([os.path.join(root, "..", "outside.mp3")], root)
