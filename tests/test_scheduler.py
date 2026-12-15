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
