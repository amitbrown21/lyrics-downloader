import json

import pytest

from app.settings import Settings
from app.web.store import SettingsError, SettingsStore


def _store(tmp_path, **env):
    return SettingsStore(str(tmp_path / "settings.json"), Settings.from_env(env))


def test_describe_lists_editable_fields_with_env_source(tmp_path):
    store = _store(tmp_path, MUSIC_DIR="/music")
    fields = {row["key"]: row for row in store.describe()}
    assert list(fields) == [
        "music_dir", "interval_hours", "providers", "allow_plain_fallback",
        "upgrade_plain", "lang", "concurrency", "strip_cjk",
        "reject_non_ascii", "log_level"]
    assert fields["music_dir"]["value"] == "/music"
    assert fields["music_dir"]["source"] == "env"
    assert fields["log_level"]["options"] == ["DEBUG", "INFO", "WARNING", "ERROR"]


def test_save_persists_and_wins_over_env(tmp_path):
    store = _store(tmp_path, INTERVAL_HOURS="24", MUSIC_DIR="/music")
    store.save({"interval_hours": 2.5})
    assert store.effective().interval_hours == 2.5
    assert store.effective().music_dir == "/music"
    saved = json.loads((tmp_path / "settings.json").read_text(encoding="utf-8"))
    assert saved == {"interval_hours": 2.5}
    fields = {row["key"]: row for row in store.describe()}
    assert fields["interval_hours"]["source"] == "saved"
    assert fields["music_dir"]["source"] == "env"
    reloaded = _store(tmp_path, INTERVAL_HOURS="24", MUSIC_DIR="/music")
    assert reloaded.effective().interval_hours == 2.5


def test_providers_are_canonicalized(tmp_path):
    store = _store(tmp_path)
    store.save({"providers": ["genius", "lrclib", "Lrclib"]})
    assert store.effective().providers == ["Genius", "Lrclib"]
    with pytest.raises(SettingsError):
        store.save({"providers": ["Spotify"]})


@pytest.mark.parametrize("key,value", [
    ("interval_hours", "soon"),
    ("interval_hours", 0),
    ("interval_hours", 99999),
    ("concurrency", 0),
    ("concurrency", 17),
    ("concurrency", 2.5),
    ("log_level", "VERBOSE"),
    ("lang", "   "),
    ("music_dir", ""),
    ("allow_plain_fallback", "yes"),
    ("nonsense", 1),
])
def test_invalid_values_are_rejected(tmp_path, key, value):
    store = _store(tmp_path)
    with pytest.raises(SettingsError):
        store.save({key: value})


def test_save_failure_raises_settings_error(tmp_path):
    blocked = tmp_path / "blocked"
    blocked.write_text("not a directory", encoding="utf-8")
    store = SettingsStore(str(blocked / "settings.json"), Settings.from_env({}))
    with pytest.raises(SettingsError):
        store.save({"interval_hours": 1})


def test_corrupt_saved_file_is_ignored(tmp_path):
    (tmp_path / "settings.json").write_text("{not json", encoding="utf-8")
    store = _store(tmp_path)
    assert store.effective() == store.env
    assert all(row["source"] == "env" for row in store.describe())
