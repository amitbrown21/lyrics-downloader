from lyricsdl import downloader

from app import main as main_mod


def test_parse_args_defaults():
    args = main_mod.parse_args([])
    assert args.once is False
    assert args.interval is None
    assert args.music_dir is None


def test_parse_args_overrides():
    args = main_mod.parse_args(["--once", "--interval", "6", "--music-dir", "/data"])
    assert args.once is True
    assert args.interval == 6.0
    assert args.music_dir == "/data"


def test_main_run_once_calls_one_cycle(monkeypatch):
    cycles = []

    def fake_run_cycle(*args, **kwargs):
        cycles.append((args, kwargs))
        return downloader.Summary()

    monkeypatch.setattr(main_mod, "run_cycle", fake_run_cycle)
    monkeypatch.setattr(
        main_mod, "run_forever",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("not for run-once")),
    )
    monkeypatch.setenv("RUN_ONCE", "1")
    monkeypatch.setenv("MUSIC_DIR", "/music")
    monkeypatch.setenv("INTERVAL_HOURS", "24")
    monkeypatch.setenv("UPGRADE_PLAIN", "1")
    monkeypatch.delenv("LAST_RUN_FILE", raising=False)
    monkeypatch.delenv("WEB_UI", raising=False)
    assert main_mod.main(["--once"]) == 0
    assert len(cycles) == 1
    (args, kwargs) = cycles[0]
    assert args[0] == "/music"
    assert kwargs["last_run_path"] == "/tmp/last_run.json"
    assert kwargs["upgrade_plain"] is True
    assert kwargs["reporter"] is not None


def test_main_loops_with_interval(monkeypatch):
    monkeypatch.setattr(main_mod, "run_cycle", lambda *a, **k: downloader.Summary())
    forever = []
    monkeypatch.setattr(
        main_mod, "run_forever",
        lambda cycle, interval, stoppable=None, interval_fn=None:
            forever.append((cycle, interval, interval_fn)),
    )
    monkeypatch.delenv("RUN_ONCE", raising=False)
    monkeypatch.delenv("UPGRADE_PLAIN", raising=False)
    monkeypatch.delenv("MUSIC_DIR", raising=False)
    monkeypatch.delenv("WEB_UI", raising=False)
    monkeypatch.setenv("INTERVAL_HOURS", "12")
    assert main_mod.main([]) == 0
    assert forever[0][1] == 12.0
    assert forever[0][2]() == 12.0


def test_main_starts_console_when_enabled(monkeypatch):
    monkeypatch.setattr(main_mod, "run_cycle", lambda *a, **k: downloader.Summary())
    monkeypatch.setattr(main_mod, "run_forever", lambda *a, **k: None)
    started = []
    monkeypatch.setattr(
        main_mod, "start_console",
        lambda web, ctx: started.append((web, ctx)),
    )
    monkeypatch.setenv("RUN_ONCE", "1")
    monkeypatch.setenv("WEB_UI", "1")
    monkeypatch.setenv("WEB_UI_PORT", "8099")
    monkeypatch.setenv("MUSIC_DIR", "/music")
    monkeypatch.delenv("LAST_RUN_FILE", raising=False)
    assert main_mod.main(["--once"]) == 0
    assert len(started) == 1
    (web, ctx) = started[0]
    assert web.enabled is True
    assert web.port == 8099
    assert ctx.store.effective().music_dir == "/music"
    assert ctx.job_queue is not None
    assert ctx.state is not None


def test_main_runs_queued_selection_before_cycle(monkeypatch):
    captured = {}
    monkeypatch.setattr(
        main_mod, "start_console",
        lambda web, ctx: captured.setdefault("ctx", ctx),
    )
    monkeypatch.delenv("RUN_ONCE", raising=False)
    monkeypatch.setenv("WEB_UI", "1")
    monkeypatch.setenv("MUSIC_DIR", "/music")
    monkeypatch.delenv("LAST_RUN_FILE", raising=False)

    calls = {"cycle": 0, "selection": []}

    def fake_cycle(*args, **kwargs):
        calls["cycle"] += 1
        return downloader.Summary()

    def fake_selection(paths, *, music_dir, cancel=None, reporter=None):
        calls["selection"].append((list(paths), music_dir))
        return downloader.Summary(total=len(paths))

    monkeypatch.setattr(main_mod, "run_cycle", fake_cycle)
    monkeypatch.setattr(main_mod, "download_selection", fake_selection)

    def fake_forever(step_fn, interval, stoppable=None, interval_fn=None):
        captured["step"] = step_fn

    monkeypatch.setattr(main_mod, "run_forever", fake_forever)
    assert main_mod.main([]) == 0

    ctx = captured["ctx"]
    ctx.job_queue.put(["/music/a.mp3"])
    captured["step"]()
    captured["step"]()
    assert calls["selection"] == [(["/music/a.mp3"], "/music")]
    assert calls["cycle"] == 1


def test_module_entrypoint_runs_once(tmp_path):
    import os
    import subprocess
    import sys

    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env = dict(os.environ)
    env.update({
        "MUSIC_DIR": str(tmp_path),
        "RUN_ONCE": "1",
        "LOG_LEVEL": "INFO",
        "WEB_UI": "0",
        "LAST_RUN_FILE": str(tmp_path / "last_run.json"),
        "SETTINGS_FILE": str(tmp_path / "settings.json"),
    })
    env.pop("PROVIDERS", None)
    env.pop("UPGRADE_PLAIN", None)
    result = subprocess.run(
        [sys.executable, "-m", "app", "--once"],
        capture_output=True,
        text=True,
        env=env,
        cwd=repo_root,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "nothing to do" in result.stdout
    assert (tmp_path / "last_run.json").exists()
