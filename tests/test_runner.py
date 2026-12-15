import json

from lyricsdl import downloader

from app import runner


def _summary(**kw):
    s = downloader.Summary()
    for k, v in kw.items():
        setattr(s, k, v)
    return s


def test_run_cycle_downloads_missing(tmp_path, monkeypatch):
    calls = {}
    cancel = lambda: False

    def fake_find_missing(paths):
        calls["paths"] = paths
        return [str(tmp_path / "Artist" / "Album" / "01 Track.mp3")]

    def fake_download_targets(targets, *, music_dir, reporter, cancel, **kw):
        calls["targets"] = targets
        calls["music_dir"] = music_dir
        calls["cancel"] = cancel
        calls["kw"] = kw
        return _summary(total=1, succeeded=1, artists={"Artist"})

    monkeypatch.setattr(runner.library, "find_missing", fake_find_missing)
    monkeypatch.setattr(runner.downloader, "download_targets", fake_download_targets)

    summary = runner.run_cycle(str(tmp_path), cancel=cancel)

    assert calls["paths"] == [str(tmp_path)]
    assert calls["music_dir"] == str(tmp_path)
    assert calls["cancel"] is cancel
    assert calls["kw"]["prompt_upgrades"] is False
    assert summary.succeeded == 1


def test_run_cycle_nothing_to_do_skips_engine(tmp_path, monkeypatch):
    monkeypatch.setattr(runner.library, "find_missing", lambda paths: [])
    monkeypatch.setattr(
        runner.downloader,
        "download_targets",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not be called")),
    )
    summary = runner.run_cycle(str(tmp_path))
    assert summary.total == 0


def test_run_cycle_missing_dir_reports_zero(tmp_path):
    summary = runner.run_cycle(str(tmp_path / "does-not-exist"))
    assert summary.total == 0


def test_run_cycle_upgrade_plain_appends_plain_targets(tmp_path, monkeypatch):
    calls = {}
    missing_song = str(tmp_path / "Artist" / "Album" / "01 Missing.mp3")
    plain_song = str(tmp_path / "Artist" / "Album" / "02 Plain.mp3")
    synced_song = str(tmp_path / "Artist" / "Album" / "03 Synced.mp3")

    monkeypatch.setattr(runner.library, "find_missing", lambda paths: [missing_song])
    monkeypatch.setattr(
        runner.library, "find_audio_files",
        lambda root: [missing_song, plain_song, synced_song],
    )

    def fake_analyze_lrc(path):
        return "plain" if path.endswith("02 Plain.lrc") else "synced"

    monkeypatch.setattr(runner.library, "analyze_lrc", fake_analyze_lrc)

    def fake_download_targets(targets, *, music_dir, reporter, cancel, **kw):
        calls["targets"] = targets
        return _summary(total=len(targets))

    monkeypatch.setattr(runner.downloader, "download_targets", fake_download_targets)

    summary = runner.run_cycle(str(tmp_path), upgrade_plain=True)

    assert calls["targets"] == [missing_song, plain_song]
    assert summary.total == 2


def test_run_cycle_default_ignores_plain_lrc(tmp_path, monkeypatch):
    monkeypatch.setattr(runner.library, "find_missing", lambda paths: [])
    monkeypatch.setattr(
        runner.library, "find_audio_files",
        lambda root: (_ for _ in ()).throw(AssertionError("must not scan for plain targets")),
    )
    monkeypatch.setattr(
        runner.downloader, "download_targets",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not be called")),
    )
    summary = runner.run_cycle(str(tmp_path))
    assert summary.total == 0


def test_write_last_run(tmp_path):
    out = tmp_path / "last_run.json"
    runner.write_last_run(
        str(out), _summary(total=2, succeeded=1, failed=1, artists={"A", "B"})
    )
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["total"] == 2
    assert data["succeeded"] == 1
    assert data["failed"] == 1
    assert sorted(data["artists"]) == ["A", "B"]
    assert "finished_at_utc" in data


def test_download_selection_passes_targets_to_engine(monkeypatch):
    calls = {}

    def fake_download_targets(targets, *, music_dir, reporter, cancel, **kw):
        calls["targets"] = targets
        calls["music_dir"] = music_dir
        calls["kw"] = kw
        return downloader.Summary(total=len(targets))

    monkeypatch.setattr(runner.downloader, "download_targets", fake_download_targets)
    summary = runner.download_selection(
        ["a.mp3", "b.flac"], music_dir="/music", cancel=lambda: False)
    assert calls["targets"] == ["a.mp3", "b.flac"]
    assert calls["music_dir"] == "/music"
    assert calls["kw"]["prompt_upgrades"] is False
    assert summary.total == 2
