"""Local HTTP adapter. It serves the console UI and read-only JSON."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from console.data.guard import GuardError
from console.data.model import (
    ProjectNotFound,
    health,
    list_agents,
    list_projects,
    read_activity,
    read_dispatches,
    read_organization,
    read_project,
    read_tasks,
)

STATIC_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
}


class ConsoleServer(ThreadingHTTPServer):
    allow_reuse_address = False
    daemon_threads = True

    def __init__(self, root: Path, port: int) -> None:
        self.root = root.resolve()
        self.static_root = (Path(__file__).resolve().parent / "static").resolve()
        super().__init__(("127.0.0.1", port), ConsoleHandler)

    def server_bind(self) -> None:
        super().server_bind()
        host, _port = self.server_address[:2]
        if host != "127.0.0.1":
            raise RuntimeError("console refused to bind outside 127.0.0.1")


class ConsoleHandler(BaseHTTPRequestHandler):
    server: ConsoleServer
    protocol_version = "HTTP/1.1"

    def do_GET(self) -> None:
        try:
            parts = _parts(self.path)
        except GuardError as error:
            self._send_json(400, {"error": {"code": error.code, "message": error.message}})
            return
        if not parts:
            self._send_static("index.html")
            return
        if parts[0] == "api":
            self._api(parts[1:])
            return
        if parts[0] in {"css", "js"} and len(parts) == 2:
            self._send_static("/".join(parts))
            return
        self._send_json(404, {"error": {"code": "not-found", "message": "resource was not found"}})

    def do_POST(self) -> None:
        self._reject_write()

    def do_PUT(self) -> None:
        self._reject_write()

    def do_PATCH(self) -> None:
        self._reject_write()

    def do_DELETE(self) -> None:
        self._reject_write()

    def _reject_write(self) -> None:
        self._send_json(405, {"error": {"code": "read-only", "message": "the console does not modify records"}})

    def _api(self, parts: list[str]) -> None:
        root = self.server.root
        try:
            if parts == ["health"]:
                payload = health()
            elif parts == ["organization"]:
                payload = read_organization(root)
            elif parts == ["projects"]:
                payload = list_projects(root)
            elif len(parts) == 2 and parts[0] == "projects":
                payload = read_project(root, parts[1])
            elif len(parts) == 3 and parts[0] == "projects" and parts[2] == "tasks":
                payload = read_tasks(root, parts[1])
            elif len(parts) == 3 and parts[0] == "projects" and parts[2] == "dispatches":
                payload = read_dispatches(root, parts[1])
            elif parts == ["agents"]:
                payload = list_agents(root)
            elif parts == ["activity"]:
                payload = read_activity(root)
            else:
                self._send_json(404, {"error": {"code": "not-found", "message": "resource was not found"}})
                return
        except ProjectNotFound as error:
            self._send_json(404, {"error": {"code": error.code, "message": error.message}})
            return
        except GuardError as error:
            self._send_json(400, {"error": {"code": error.code, "message": error.message}})
            return
        except OSError:
            self._send_json(500, {"error": {"code": "read-failed", "message": "repository could not be read"}})
            return
        self._send_json(200, payload)

    def _send_static(self, relative: str) -> None:
        if relative.startswith(("/", "\\")) or ".." in relative:
            self._send_json(400, {"error": {"code": "path-rejected", "message": "path is not allowed"}})
            return
        candidate = (self.server.static_root / relative).resolve()
        try:
            candidate.relative_to(self.server.static_root)
        except ValueError:
            self._send_json(400, {"error": {"code": "path-rejected", "message": "path is not allowed"}})
            return
        if not candidate.is_file() or candidate.is_symlink():
            self._send_json(404, {"error": {"code": "not-found", "message": "resource was not found"}})
            return
        content_type = STATIC_TYPES.get(candidate.suffix, "application/octet-stream")
        body = candidate.read_bytes()
        self._send_bytes(200, body, content_type)

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, body, "application/json; charset=utf-8")

    def _send_bytes(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        return


def _parts(raw_path: str) -> list[str]:
    path = unquote(urlsplit(raw_path).path)
    if "\\" in path or "\x00" in path or path.startswith("//"):
        raise GuardError("path-rejected", "path is not allowed")
    parts = []
    for part in path.split("/"):
        if part in {"", "."}:
            continue
        if part == "..":
            raise GuardError("path-rejected", "path is not allowed")
        parts.append(part)
    return parts


def serve(root: Path, port: int = 8765) -> ConsoleServer:
    return ConsoleServer(root, port)
