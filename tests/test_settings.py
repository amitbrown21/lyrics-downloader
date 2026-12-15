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


def test_apply_to_engine_defaults_are_neutral():
    cfg = {}
    Settings.from_env({}).apply_to_engine(cfg)
    assert cfg["auto_upgrade_plain"] is False
    assert cfg["upgrade_plain_to_synced"] is True


def test_providers_normalized():
    assert Settings.from_env({"PROVIDERS": "lrclib, Lrclib, Foo"}).providers == ["Lrclib"]
    assert Settings.from_env({"PROVIDERS": "Foo"}).providers == [
        "Lrclib", "Musixmatch", "Megalobiz", "NetEase"]
    assert Settings.from_env({"PROVIDERS": ""}).providers == [
        "Lrclib", "Musixmatch", "Megalobiz", "NetEase"]


def test_bad_numbers_and_blanks_fall_back():
    assert Settings.from_env({"INTERVAL_HOURS": "nan"}).interval_hours == 24.0
    assert Settings.from_env({"STRIP_CJK": ""}).strip_cjk is True


def test_from_env_reads_os_environ(monkeypatch):
    monkeypatch.setenv("MUSIC_DIR", "/from-env")
    assert Settings.from_env().music_dir == "/from-env"


def test_all_providers_matches_vendored_engine():
    from app import settings as app_settings
    from lyricsdl import config as engine_config

    assert app_settings.ALL_PROVIDERS == engine_config.ALL_PROVIDERS
