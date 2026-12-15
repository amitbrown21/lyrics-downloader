from app import entrypoint


def test_drop_privileges_when_root(monkeypatch):
    calls = {}
    monkeypatch.setenv("PUID", "1234")
    monkeypatch.setenv("PGID", "5678")
    monkeypatch.setattr(entrypoint.os, "getuid", lambda: 0, raising=False)
    monkeypatch.setattr(entrypoint.os, "setgroups", lambda g: calls.update(groups=g), raising=False)
    monkeypatch.setattr(entrypoint.os, "setgid", lambda g: calls.update(gid=g), raising=False)
    monkeypatch.setattr(entrypoint.os, "setuid", lambda u: calls.update(uid=u), raising=False)

    entrypoint.drop_privileges()

    assert calls["gid"] == 5678
    assert calls["uid"] == 1234


def test_no_drop_when_not_root(monkeypatch):
    monkeypatch.delenv("PUID", raising=False)
    monkeypatch.setattr(entrypoint.os, "getuid", lambda: 1000, raising=False)
    with monkeypatch.context() as m:
        m.setattr(entrypoint.os, "setuid",
                  lambda u: (_ for _ in ()).throw(AssertionError("no drop expected")),
                  raising=False)
        entrypoint.drop_privileges()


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
