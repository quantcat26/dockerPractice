from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = Path(os.environ.get("DATA_FILE", str(BASE_DIR / "data" / "entries.json")))
DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

_store_lock = Lock()


def _load_entries() -> list[dict]:
    if not DATA_FILE.exists():
        return []

    try:
        with DATA_FILE.open("r", encoding="utf-8") as file_handle:
            data = json.load(file_handle)
    except (OSError, json.JSONDecodeError):
        return []

    if not isinstance(data, list):
        return []

    entries: list[dict] = []
    for item in data:
        if isinstance(item, dict) and "id" in item and "message" in item:
            entries.append(item)
    return entries


def _save_entries(entries: list[dict]) -> None:
    temp_file = DATA_FILE.with_suffix(".tmp")
    with temp_file.open("w", encoding="utf-8") as file_handle:
        json.dump(entries, file_handle, ensure_ascii=False, indent=2)
    temp_file.replace(DATA_FILE)


def _next_id(entries: list[dict]) -> int:
    return max((int(entry["id"]) for entry in entries), default=0) + 1


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class GuestbookHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        return

    def _send_json(self, payload: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_text(self, content: bytes, content_type: str = "text/html; charset=utf-8") -> None:
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _send_error_json(self, message: str, status: HTTPStatus) -> None:
        self._send_json({"error": message}, status=status)

    def _read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return b""
        return self.rfile.read(length)

    def _parse_message(self) -> str:
        body = self._read_body()
        content_type = self.headers.get("Content-Type", "")

        if "application/json" in content_type:
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
            except json.JSONDecodeError:
                return ""
            return str(payload.get("message", "")).strip()

        if body:
            text = body.decode("utf-8")
            for part in text.split("&"):
                key, _, value = part.partition("=")
                if key == "message":
                    return value.replace("+", " ").strip()

        return ""

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path

        if path in {"/", "/index.html"}:
            try:
                content = (BASE_DIR / "index.html").read_bytes()
            except OSError:
                self._send_error_json("index file not found", HTTPStatus.INTERNAL_SERVER_ERROR)
                return
            self._send_text(content)
            return

        if path == "/health":
            self._send_json({"status": "ok"})
            return

        if path == "/api/entries":
            with _store_lock:
                entries = _load_entries()
            self._send_json({"entries": entries, "count": len(entries)})
            return

        self._send_error_json("not found", HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/entries":
            message = self._parse_message()
            if not message:
                self._send_error_json("message is required", HTTPStatus.BAD_REQUEST)
                return
            if len(message) > 200:
                self._send_error_json("message must be 200 characters or less", HTTPStatus.BAD_REQUEST)
                return

            with _store_lock:
                entries = _load_entries()
                entry = {
                    "id": _next_id(entries),
                    "message": message,
                    "created_at": _utc_now(),
                }
                entries.insert(0, entry)
                _save_entries(entries)

            self._send_json({"entry": entry}, HTTPStatus.CREATED)
            return

        if path == "/api/clear":
            with _store_lock:
                _save_entries([])
            self._send_json({"cleared": True})
            return

        self._send_error_json("not found", HTTPStatus.NOT_FOUND)

    def do_DELETE(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path

        prefix = "/api/entries/"
        if not path.startswith(prefix):
            self._send_error_json("not found", HTTPStatus.NOT_FOUND)
            return

        try:
            entry_id = int(path[len(prefix) :])
        except ValueError:
            self._send_error_json("invalid entry id", HTTPStatus.BAD_REQUEST)
            return

        with _store_lock:
            entries = _load_entries()
            filtered_entries = [entry for entry in entries if int(entry["id"]) != entry_id]
            if len(filtered_entries) == len(entries):
                self._send_error_json("entry not found", HTTPStatus.NOT_FOUND)
                return
            _save_entries(filtered_entries)

        self._send_json({"deleted": entry_id})


def main() -> None:
    port = int(os.environ.get("PORT", "5000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), GuestbookHandler)
    print(f"Serving on http://0.0.0.0:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
