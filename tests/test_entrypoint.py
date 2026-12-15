from app import entrypoint


def test_drop_privileges_when_root(monkeypatch):
    calls = []
    monkeypatch.setenv("PUID", "1234")
    monkeypatch.setenv("PGID", "5678")
    monkeypatch.setattr(entrypoint.os, "getuid", lambda: 0, raising=False)
    monkeypatch.setattr(
        entrypoint.os, "setgroups", lambda g: calls.append(("setgroups", g)), raising=False)
    monkeypatch.setattr(
        entrypoint.os, "setgid", lambda g: calls.append(("setgid", g)), raising=False)
    monkeypatch.setattr(
        entrypoint.os, "setuid", lambda u: calls.append(("setuid", u)), raising=False)

    entrypoint.drop_privileges()

    assert calls == [("setgroups", []), ("setgid", 5678), ("setuid", 1234)]


def test_no_drop_when_not_root(monkeypatch):
    monkeypatch.delenv("PUID", raising=False)
    monkeypatch.setattr(entrypoint.os, "getuid", lambda: 1000, raising=False)
    with monkeypatch.context() as m:
        m.setattr(entrypoint.os, "setuid",
                  lambda u: (_ for _ in ()).throw(AssertionError("no drop expected")),
                  raising=False)
        entrypoint.drop_privileges()


def test_root_ids_keep_root(monkeypatch):
    calls = []
    monkeypatch.setenv("PUID", "0")
    monkeypatch.setenv("PGID", "0")
    monkeypatch.setattr(entrypoint.os, "getuid", lambda: 0, raising=False)
    monkeypatch.setattr(
        entrypoint.os, "setgid", lambda g: calls.append(("setgid", g)), raising=False)
    monkeypatch.setattr(
        entrypoint.os, "setuid", lambda u: calls.append(("setuid", u)), raising=False)

    entrypoint.drop_privileges()

    assert calls == []


def test_setgroups_failure_warns_but_still_drops(monkeypatch, capsys):
    calls = []
    monkeypatch.setenv("PUID", "1234")
    monkeypatch.setenv("PGID", "5678")
    monkeypatch.setattr(entrypoint.os, "getuid", lambda: 0, raising=False)

    def boom(groups):
        raise OSError("denied")

    monkeypatch.setattr(entrypoint.os, "setgroups", boom, raising=False)
    monkeypatch.setattr(
        entrypoint.os, "setgid", lambda g: calls.append(("setgid", g)), raising=False)
    monkeypatch.setattr(
        entrypoint.os, "setuid", lambda u: calls.append(("setuid", u)), raising=False)

    entrypoint.drop_privileges()

    assert calls == [("setgid", 5678), ("setuid", 1234)]
    assert "could not clear supplementary groups" in capsys.readouterr().err


def test_main_execs_app_module(monkeypatch):
    calls = {}
    monkeypatch.setattr(entrypoint.os, "getuid", lambda: 1000, raising=False)
    monkeypatch.setattr(entrypoint.sys, "argv", ["app/entrypoint.py"])
    monkeypatch.setattr(entrypoint.sys, "executable", "/usr/local/bin/python")
    monkeypatch.setattr(entrypoint.os, "execv",
                        lambda path, argv: calls.update(path=path, argv=argv))

    entrypoint.main()

    assert calls["path"] == "/usr/local/bin/python"
    assert calls["argv"] == ["/usr/local/bin/python", "-m", "app"]
