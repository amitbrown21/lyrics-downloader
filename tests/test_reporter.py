import logging

from app.reporter import LogReporter


def test_track_and_status_routing(caplog):
    reporter = LogReporter()
    with caplog.at_level(logging.DEBUG, logger="app.engine"):
        reporter.log("hello", "warn")
        reporter.log("trying synced: Lrclib", "step")
        reporter.log("mystery", "bogus")
        reporter.status("Done", "success")
        reporter.status("Stopped", "error")
        reporter.progress(1, 2)
        reporter.track("a.mp3", "synced", "Lrclib")
        reporter.track("b.mp3", "failed", "not found")
        reporter.track("c.mp3", "working")
        reporter.track("d.mp3", "upgraded")
        reporter.track("e.mp3", "cancelled")
        reporter.track("f.mp3", "kept", "no synced found")

    records = [r for r in caplog.records if r.name == "app.engine"]
    msgs = [(r.levelname, r.message) for r in records]
    assert ("WARNING", "hello") in msgs
    assert ("DEBUG", "trying synced: Lrclib") in msgs
    assert ("INFO", "mystery") in msgs
    assert ("INFO", "status: Done") in msgs
    assert ("ERROR", "status: Stopped") in msgs
    assert ("DEBUG", "progress: 1/2") in msgs
    assert ("INFO", "track a.mp3: synced (Lrclib)") in msgs
    assert ("WARNING", "track b.mp3: failed (not found)") in msgs
    assert ("DEBUG", "track c.mp3: working") in msgs
    assert ("INFO", "track d.mp3: upgraded") in msgs
    assert ("WARNING", "track e.mp3: cancelled") in msgs
    assert ("INFO", "track f.mp3: kept (no synced found)") in msgs


def test_ask_upgrade_defaults_to_no():
    reporter = LogReporter()
    assert reporter.ask_upgrade("Song", lambda: False) == (False, False)
