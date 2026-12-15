from app.web.state import ConsoleReporter, ServiceState


def test_snapshot_tracks_cycle_phases():
    state = ServiceState(version="9.9.9", started_at=1_000_000.0)
    snap = state.snapshot(now=1_000_060.0)
    assert snap["phase"] == "idle"
    assert snap["version"] == "9.9.9"
    assert snap["uptime_seconds"] == 60
    assert snap["started_at"] == "1970-01-12T13:46:40Z"
    assert snap["last_run"] is None
    assert snap["next_run_at"] is None

    state.begin_cycle()
    snap = state.snapshot(now=1_000_060.0)
    assert snap["phase"] == "scanning"
    assert state.is_busy() is True

    state.set_progress(3, 10)
    snap = state.snapshot(now=1_000_060.0)
    assert snap["phase"] == "downloading"
    assert snap["progress"] == {"done": 3, "total": 10}

    receipt = {"total": 10, "succeeded": 8, "failed": 2}
    state.finish_cycle(receipt, next_run_at=1_010_000.0)
    snap = state.snapshot(now=1_000_060.0)
    assert snap["phase"] == "idle"
    assert snap["last_run"] == receipt
    assert snap["next_run_at"] == "1970-01-12T16:33:20Z"
    assert state.is_busy() is False


def test_abort_cycle_returns_to_idle():
    state = ServiceState(version="1")
    state.begin_cycle()
    state.abort_cycle()
    assert state.snapshot()["phase"] == "idle"


def test_run_request_flag_round_trip():
    state = ServiceState(version="1")
    state.note_run_requested()
    assert state.snapshot()["run_requested"] is True
    state.begin_cycle()
    assert state.snapshot()["run_requested"] is False


def test_console_reporter_mirrors_progress():
    state = ServiceState(version="1")
    reporter = ConsoleReporter(state)
    reporter.progress(2, 5)
    assert state.snapshot()["progress"] == {"done": 2, "total": 5}
    assert reporter.ask_upgrade("Song", lambda: False) == (False, False)
