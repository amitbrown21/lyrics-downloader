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
    monkeypatch.setattr(
        main_mod, "run_cycle",
        lambda *a, **k: cycles.append((a, k)),
    )
    monkeypatch.setattr(
        main_mod, "run_forever",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("not for run-once")),
    )
    monkeypatch.setenv("RUN_ONCE", "1")
    monkeypatch.setenv("MUSIC_DIR", "/music")
    monkeypatch.setenv("INTERVAL_HOURS", "24")
    monkeypatch.setenv("UPGRADE_PLAIN", "1")
    monkeypatch.delenv("LAST_RUN_FILE", raising=False)
    assert main_mod.main(["--once"]) == 0
    assert len(cycles) == 1
    (args, kwargs) = cycles[0]
    assert args[0] == "/music"
    assert kwargs["last_run_path"] == "/tmp/last_run.json"
    assert kwargs["upgrade_plain"] is True


def test_main_loops_with_interval(monkeypatch):
    monkeypatch.setattr(main_mod, "run_cycle", lambda *a, **k: None)
    forever = []
    monkeypatch.setattr(
        main_mod, "run_forever",
        lambda cycle, interval, stoppable=None: forever.append((cycle, interval)),
    )
    monkeypatch.delenv("RUN_ONCE", raising=False)
    monkeypatch.delenv("UPGRADE_PLAIN", raising=False)
    monkeypatch.delenv("MUSIC_DIR", raising=False)
    monkeypatch.setenv("INTERVAL_HOURS", "12")
    assert main_mod.main([]) == 0
    assert forever[0][1] == 12.0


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
        "LAST_RUN_FILE": str(tmp_path / "last_run.json"),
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
