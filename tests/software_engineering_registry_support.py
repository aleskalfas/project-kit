"""What the tests of the registries' reader and of the check of libraries share: a server on
this machine that answers as PyPI, OSV and the dataset of download counts do, in the parts
software-engineering-python's `read-registry` reads, and the documents it holds (#4137,
#4126)."""

from __future__ import annotations

import contextlib
import json
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from types import ModuleType
from typing import Any

import pytest

#: The modules of the reader's `_lib` that `read_from` points at a server.
MODULES = ("pypi", "osv", "downloads", "web")


class Sources:
    """The sources' documents by path, each a document, a status, or a list of either that
    answers one call after another; and the questions asked of them."""

    def __init__(self) -> None:
        self.held: dict[str, Any] = {}
        self.asked: list[tuple[str, Any]] = []

    def answer(self, path: str, body: Any) -> Any:
        self.asked.append((path, body))
        held = self.held.get(path, 404)
        return held.pop(0) if isinstance(held, list) else held


@contextlib.contextmanager
def serving() -> Iterator[tuple[Sources, str]]:
    """The sources, and the address of the server that answers for them."""
    held = Sources()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self._answer(None)

        def do_POST(self) -> None:
            self._answer(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))

        def _answer(self, body: Any) -> None:
            answer = held.answer(self.path, body)
            elsewhere = isinstance(answer, str)
            self.send_response(answer if isinstance(answer, int) else 302 if elsewhere else 200)
            if elsewhere:
                self.send_header("Location", answer)
            self.end_headers()
            if not isinstance(answer, int | str):
                self.wfile.write(
                    answer if isinstance(answer, bytes) else json.dumps(answer).encode()
                )

        def log_message(self, format: str, *args: Any) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever)
    thread.start()
    try:
        yield held, f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


def read_from(
    address: str, modules: tuple[ModuleType, ...], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Point the reader's `MODULES`, as loaded, at the server at `address`."""
    pypi, osv, downloads, web = modules
    # The loopback server is asked directly, whatever proxy this machine names.
    monkeypatch.setenv("no_proxy", "*")
    monkeypatch.setattr(pypi, "ADDRESS", f"{address}/pypi")
    monkeypatch.setattr(osv, "QUERY", f"{address}/osv")
    monkeypatch.setattr(downloads, "DATASET", f"{address}/downloads")
    monkeypatch.setattr(web, "PAUSES", (0.0, 0.0))


def pypi_file(day: str, digest: str, *, yanked: bool = False) -> dict[str, Any]:
    return {
        "upload_time_iso_8601": f"{day}T10:00:00.000001Z",
        "digests": {"sha256": digest, "md5": "m"},
        "yanked": yanked,
    }


def pypi_version(name: str, *files: dict[str, Any], **info: Any) -> dict[str, Any]:
    stated = {"name": name, "license_expression": None, "license": None, "classifiers": []}
    return {"info": {**stated, **info}, "urls": list(files)}
