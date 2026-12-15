"""Stdlib HTTP server for the operator console."""

from __future__ import annotations

import base64
import hmac
import json
import logging
import os
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable
from urllib.parse import parse_qs, urlparse

from .library import list_directory, scan_library, validate_selection
from .logbuffer import LogRingHandler
from .state import JobQueue, ServiceState
from .store import SettingsError, SettingsStore

logger = logging.getLogger("app.web")

MAX_BODY = 256 * 1024

_CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".woff2": "font/woff2",
}

_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; style-src 'self'; "
        "script-src 'self'; base-uri 'none'; frame-ancestors 'none'"
    ),
}

_NO_STORE_TYPES = ("application/json", "text/html", "text/javascript", "text/css")


@dataclass
class WebContext:
    store: SettingsStore
    state: ServiceState
    logs: LogRingHandler
    request_run: Callable[[], None]
    job_queue: JobQueue | None = None
    browse_root: str = "/"
    wake: Callable[[], None] | None = None


def build_assets(static_dir: str) -> dict[str, tuple[str, str]]:
    """Map URL path -> (file path, content type) for the shipped static files."""
    assets: dict[str, tuple[str, str]] = {}
    for root, _dirs, files in os.walk(static_dir):
        for name in files:
            full = os.path.join(root, name)
            rel = os.path.relpath(full, static_dir).replace(os.sep, "/")
            content_type = _CONTENT_TYPES.get(os.path.splitext(name)[1].lower())
            if content_type:
                assets["/" + rel] = (full, content_type)
    return assets


class ConsoleServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, handler, *, ctx: WebContext, token: str,
                 assets: dict[str, tuple[str, str]]):
        super().__init__(address, handler)
        self.ctx = ctx
        self.token = token
        self.assets = assets


class ConsoleHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "lyrics-console"
    server: ConsoleServer

    def log_message(self, fmt: str, *args) -> None:  # access log at DEBUG only
        logger.debug("%s %s", self.address_string(), fmt % args)

    # -- response helpers -----------------------------------------------------

    def _send(self, status: int, body: bytes, content_type: str,
              extra: dict[str, str] | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for key, value in _SECURITY_HEADERS.items():
            self.send_header(key, value)
        if content_type.split(";")[0] in _NO_STORE_TYPES:
            self.send_header("Cache-Control", "no-store")
        for key, value in (extra or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, payload: object) -> None:
        self._send(status, json.dumps(payload).encode("utf-8"),
                   "application/json; charset=utf-8")

    def _not_found(self) -> None:
        if self.path.startswith("/api/"):
            self._json(404, {"error": "not found"})
        else:
            self._send(404, b"Not found\n", "text/plain; charset=utf-8")

    # -- authentication -------------------------------------------------------

    def _authorized(self) -> bool:
        token = self.server.token
        if not token:
            return True
        header = self.headers.get("Authorization", "")
        if header.startswith("Bearer "):
            return hmac.compare_digest(header[7:].strip(), token)
        if header.startswith("Basic "):
            try:
                decoded = base64.b64decode(header[6:].strip()).decode("utf-8", "replace")
            except Exception:
                return False
            _user, _, password = decoded.partition(":")
            return hmac.compare_digest(password, token)
        return False

    def _require_auth(self) -> bool:
        if self._authorized():
            return True
        self._send(401, b"Authentication required\n", "text/plain; charset=utf-8",
                   {"WWW-Authenticate": 'Basic realm="Lyrics console"'})
        return False


    # -- HTTP methods ---------------------------------------------------------

    def do_GET(self) -> None:  # noqa: N802
        if not self._require_auth():
            return
        parsed = urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            asset = self.server.assets.get("/index.html")
            if asset is None:
                self._not_found()
                return
            with open(asset[0], "rb") as f:
                self._send(200, f.read(), asset[1])
            return

        if path == "/api/status":
            self._json(200, self.server.ctx.state.snapshot())
            return

        if path == "/api/logs":
            try:
                after = int(parse_qs(parsed.query).get("after", ["0"])[0])
            except ValueError:
                after = 0
            lines, latest = self.server.ctx.logs.lines(after)
            self._json(200, {"lines": lines, "next": latest})
            return

        if path == "/api/settings":
            self._json(200, {"fields": self.server.ctx.store.describe()})
            return

        if path == "/api/library":
            self._json(200, scan_library(
                self.server.ctx.store.effective().music_dir))
            return

        if path == "/api/fs":
            requested = parse_qs(parsed.query).get("path", [""])[0]
            if not requested:
                requested = self.server.ctx.store.effective().music_dir
            try:
                listing = list_directory(requested, self.server.ctx.browse_root)
            except ValueError as exc:
                self._json(400, {"error": str(exc)})
                return
            self._json(200, listing)
            return

        if path == "/favicon.ico":
            self._send(204, b"", "image/x-icon")
            return

        asset = self.server.assets.get(path)
        if asset is not None:
            with open(asset[0], "rb") as f:
                self._send(200, f.read(), asset[1])
            return
        self._not_found()

    def do_POST(self) -> None:  # noqa: N802
        if not self._require_auth():
            return
        body = self._read_body()
        if body is None:
            return
        if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
            self._json(415, {"error": "send JSON with Content-Type: application/json"})
            return
        path = urlparse(self.path).path

        if path == "/api/run":
            if self.server.ctx.state.is_busy():
                self._json(409, {"error": "a scan is already running"})
                return
            self.server.ctx.request_run()
            self._json(202, {"requested": True})
            return

        if path == "/api/download":
            queue = self.server.ctx.job_queue
            if queue is None:
                self._json(503, {"error": "download queue is not available"})
                return
            try:
                payload = json.loads(body)
            except ValueError:
                self._json(400, {"error": "body is not valid JSON"})
                return
            paths = payload.get("paths") if isinstance(payload, dict) else None
            try:
                selection = validate_selection(
                    paths, self.server.ctx.store.effective().music_dir)
            except ValueError as exc:
                self._json(400, {"error": str(exc)})
                return
            queue.put(selection)
            wake = self.server.ctx.wake or self.server.ctx.request_run
            wake()
            self._json(202, {"queued": len(selection), "pending": len(queue)})
            return

        if path == "/api/settings":
            try:
                updates = json.loads(body)
            except ValueError:
                self._json(400, {"error": "body is not valid JSON"})
                return
            try:
                self.server.ctx.store.save(updates)
            except SettingsError as exc:
                self._json(400, {"error": str(exc)})
                return
            self._json(200, {"fields": self.server.ctx.store.describe()})
            return

        self._not_found()

    def _read_body(self) -> bytes | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._json(400, {"error": "invalid Content-Length"})
            return None
        if length < 0 or length > MAX_BODY:
            self._json(413, {"error": "request body too large"})
            return None
        return self.rfile.read(length) if length else b""

    def do_PUT(self) -> None:  # noqa: N802
        self._json(405, {"error": "method not allowed"})

    def do_DELETE(self) -> None:  # noqa: N802
        self._json(405, {"error": "method not allowed"})


def create_server(ctx: WebContext, host: str, port: int, token: str,
                  static_dir: str | None = None) -> ConsoleServer:
    static_dir = static_dir or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "static")
    assets = build_assets(static_dir)
    return ConsoleServer((host, port), ConsoleHandler, ctx=ctx, token=token,
                         assets=assets)

