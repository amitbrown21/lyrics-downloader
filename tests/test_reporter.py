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
