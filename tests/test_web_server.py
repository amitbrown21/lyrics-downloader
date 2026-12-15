import base64
import json
import logging
import threading
import urllib.error
import urllib.parse
import urllib.request

import pytest

from app.settings import Settings
from app.web.logbuffer import LogRingHandler
from app.web.server import WebContext, create_server
from app.web.state import JobQueue, ServiceState
from app.web.store import SettingsStore


def _open(request):
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, response.read(), dict(response.headers)
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), dict(exc.headers)


def _post_json(console, path, payload):
    request = urllib.request.Request(
        console["base"] + path, data=json.dumps(payload).encode("utf-8"),
        method="POST", headers={"Content-Type": "application/json"})
    status, body, _ = _open(request)
    return status, json.loads(body)


@pytest.fixture()
def console(tmp_path):
    static = tmp_path / "static"
    static.mkdir()
    (static / "index.html").write_text("<!doctype html><title>t</title>", encoding="utf-8")
    (static / "app.js").write_text("console.log('hi');", encoding="utf-8")

    store = SettingsStore(str(tmp_path / "settings.json"), Settings.from_env({}))
    state = ServiceState(version="9.9.9")
    ring = LogRingHandler()
    calls = []
    ctx = WebContext(store=store, state=state, logs=ring,
                     request_run=lambda: calls.append("run"))
    server = create_server(ctx, "127.0.0.1", 0, token="", static_dir=str(static))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    yield {"base": base, "store": store, "state": state, "ring": ring, "calls": calls}
    server.shutdown()
    server.server_close()


def test_serves_index_and_assets(console):
    status, body, headers = _open(urllib.request.Request(console["base"] + "/"))
    assert status == 200
    assert b"<!doctype html>" in body
    assert headers["Content-Type"].startswith("text/html")
    assert "Content-Security-Policy" in headers
    status, body, headers = _open(urllib.request.Request(console["base"] + "/app.js"))
    assert status == 200
    assert b"console.log" in body


def test_status_and_logs_endpoints(console):
    console["state"].set_progress(1, 2)
    status, body, _ = _open(urllib.request.Request(console["base"] + "/api/status"))
    assert status == 200
    payload = json.loads(body)
    assert payload["version"] == "9.9.9"
    assert payload["progress"] == {"done": 1, "total": 2}

    record = logging.LogRecord("app.runner", logging.INFO, __file__, 1, "hello", None, None)
    console["ring"].emit(record)
    status, body, _ = _open(urllib.request.Request(console["base"] + "/api/logs?after=0"))
    payload = json.loads(body)
    assert payload["lines"][0]["message"] == "hello"
    assert payload["next"] == 1


def test_settings_round_trip(console):
    status, body, _ = _open(urllib.request.Request(console["base"] + "/api/settings"))
    assert status == 200
    fields = json.loads(body)["fields"]
    assert len(fields) == 10
    assert all(row["source"] == "env" for row in fields)

    status, body = _post_json(console, "/api/settings", {"interval_hours": 2})
    assert status == 200
    rows = {row["key"]: row for row in body["fields"]}
    assert rows["interval_hours"]["value"] == 2.0
    assert rows["interval_hours"]["source"] == "saved"
    assert console["store"].effective().interval_hours == 2.0

    status, body = _post_json(console, "/api/settings", {"interval_hours": "bad"})
    assert status == 400
    assert "interval" in body["error"].lower()


def test_post_requires_json_content_type(console):
    request = urllib.request.Request(
        console["base"] + "/api/settings", data=b"{}", method="POST",
        headers={"Content-Type": "text/plain"})
    status, body, _ = _open(request)
    assert status == 415


def test_run_endpoint(console):
    status, body = _post_json(console, "/api/run", {})
    assert status == 202
    assert console["calls"] == ["run"]
    console["state"].begin_cycle()
    status, body = _post_json(console, "/api/run", {})
    assert status == 409


def test_missing_paths(console):
    status, body, _ = _open(urllib.request.Request(console["base"] + "/api/nope"))
    assert status == 404
    assert json.loads(body)["error"] == "not found"
    status, body, _ = _open(urllib.request.Request(console["base"] + "/nope"))
    assert status == 404


def test_token_auth_guards_everything(tmp_path):
    static = tmp_path / "static"
    static.mkdir()
    (static / "index.html").write_text("<html>ok</html>", encoding="utf-8")
    store = SettingsStore(str(tmp_path / "s.json"), Settings.from_env({}))
    state = ServiceState(version="1")
    ctx = WebContext(store=store, state=state, logs=LogRingHandler(),
                     request_run=lambda: None)
    server = create_server(ctx, "127.0.0.1", 0, token="sekret", static_dir=str(static))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        status, body, headers = _open(urllib.request.Request(base + "/"))
        assert status == 401
        assert "Basic" in headers.get("WWW-Authenticate", "")
        status, _, _ = _open(urllib.request.Request(base + "/api/status"))
        assert status == 401

        bearer = {"Authorization": "Bearer sekret"}
        status, body, _ = _open(urllib.request.Request(base + "/api/status", headers=bearer))
        assert status == 200

        basic = "Basic " + base64.b64encode(b"admin:sekret").decode()
        status, body, _ = _open(urllib.request.Request(base + "/", headers={"Authorization": basic}))
        assert status == 200

        bad = "Basic " + base64.b64encode(b"admin:wrong").decode()
        status, _, _ = _open(urllib.request.Request(base + "/", headers={"Authorization": bad}))
        assert status == 401
    finally:
        server.shutdown()
        server.server_close()


def test_shipped_static_assets_are_complete():
    import os

    from app.web.server import build_assets

    static = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "app", "web", "static")
    assets = build_assets(static)
    assert "/index.html" in assets
    assert "/style.css" in assets
    assert "/app.js" in assets
    assert any(path.startswith("/fonts/") and path.endswith(".woff2")
               for path in assets)
    with open(assets["/index.html"][0], encoding="utf-8") as handle:
        html = handle.read()
    assert '<script src="/app.js"></script>' in html
    assert 'href="/style.css"' in html


def test_library_fs_and_download_endpoints(tmp_path):
    static = tmp_path / "static"
    static.mkdir()
    (static / "index.html").write_text("<html>ok</html>", encoding="utf-8")
    music = tmp_path / "music"
    (music / "Artist" / "Album").mkdir(parents=True)
    song = music / "Artist" / "Album" / "01 Song.mp3"
    song.write_bytes(b"")

    store = SettingsStore(str(tmp_path / "s.json"),
                          Settings.from_env({"MUSIC_DIR": str(music)}))
    queue = JobQueue()
    woken = []
    ctx = WebContext(store=store, state=ServiceState(version="1"),
                     logs=LogRingHandler(), request_run=lambda: None,
                     job_queue=queue, browse_root=str(tmp_path),
                     wake=lambda: woken.append(True))
    server = create_server(ctx, "127.0.0.1", 0, token="", static_dir=str(static))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        status, body, _ = _open(urllib.request.Request(base + "/api/library"))
        assert status == 200
        library = json.loads(body)
        assert library["counts"]["tracks"] == 1
        assert library["counts"]["missing"] == 1
        assert library["artists"][0]["name"] == "Artist"

        query = urllib.parse.quote(str(music))
        status, body, _ = _open(
            urllib.request.Request(base + "/api/fs?path=" + query))
        assert status == 200
        listing = json.loads(body)
        assert listing["dirs"][0]["name"] == "Artist"
        assert listing["parent"] is not None

        query = urllib.parse.quote(str(tmp_path.parent))
        status, body, _ = _open(
            urllib.request.Request(base + "/api/fs?path=" + query))
        assert status == 400
        assert "outside" in json.loads(body)["error"]

        payload = json.dumps({"paths": [str(song)]}).encode("utf-8")
        request = urllib.request.Request(
            base + "/api/download", data=payload, method="POST",
            headers={"Content-Type": "application/json"})
        status, body, _ = _open(request)
        assert status == 202
        assert json.loads(body) == {"queued": 1, "pending": 1}
        assert len(queue) == 1
        assert woken == [True]

        payload = json.dumps({"paths": []}).encode("utf-8")
        request = urllib.request.Request(
            base + "/api/download", data=payload, method="POST",
            headers={"Content-Type": "application/json"})
        status, body, _ = _open(request)
        assert status == 400
    finally:
        server.shutdown()
        server.server_close()

