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
