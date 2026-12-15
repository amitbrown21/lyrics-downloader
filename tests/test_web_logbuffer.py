import logging

from app.web.logbuffer import LogRingHandler


def _record(message, level=logging.INFO, name="app.engine"):
    return logging.LogRecord(name, level, __file__, 1, message, None, None)


def test_ring_keeps_seq_and_filters():
    ring = LogRingHandler(capacity=10)
    ring.emit(_record("first"))
    ring.emit(_record("second", logging.WARNING, "app.runner"))
    entries, latest = ring.lines()
    assert [e["message"] for e in entries] == ["first", "second"]
    assert [e["level"] for e in entries] == ["INFO", "WARNING"]
    assert entries[1]["logger"] == "app.runner"
    assert latest == 2
    newer, _ = ring.lines(after=1)
    assert [e["message"] for e in newer] == ["second"]


def test_ring_is_bounded_and_formats_percent_messages():
    ring = LogRingHandler(capacity=3)
    for index in range(5):
        ring.emit(logging.LogRecord("app.runner", logging.INFO, __file__, 1,
                                    "track %d", (index,), None))
    entries, latest = ring.lines()
    assert [e["message"] for e in entries] == ["track 2", "track 3", "track 4"]
    assert latest == 5
    assert entries[0]["seq"] == 3


def test_ring_format_time_shape():
    ring = LogRingHandler()
    ring.emit(_record("x"))
    entry = ring.lines()[0][0]
    assert len(entry["ts"]) == 12 and entry["ts"][2] == ":" and entry["ts"][8] == "."
