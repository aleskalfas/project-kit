"""Sites on the web for the tests that take a picture from a page (product-development DEC-010 point
3), none of them on the web: a server on this machine that answers for every name of `NAMES`, over
TLS, with a certificate made for the run. Only the system's part is stood in for, the lookup of a
name and the opening of a connection: each name leads to the public addresses a test gives it, and a
connection to one of them reaches the server. So a test sees which names were looked up and which
addresses were connected to, and nothing leaves the machine."""

from __future__ import annotations

import socket
import ssl
import subprocess
import sys
import threading
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

#: The names the server's certificate holds for.
NAMES = ("cafe.example", "files.example", "old.example")

#: A name the server answers for with a certificate that does not hold.
UNCERTIFIED = "other.example"

#: An address anybody on the internet reaches, which each name leads to until a test says otherwise.
PUBLIC = "93.184.216.34"

#: What a test hands a site to answer in its own way: it writes to the connection itself.
Written = Callable[[BaseHTTPRequestHandler], None]


@dataclass(frozen=True)
class Answer:
    """What a site answers: its status, its headers, and its body, or what writes all of it."""

    body: bytes = b""
    kind: str = "text/html; charset=utf-8"
    status: int = 200
    headers: tuple[tuple[str, str], ...] = ()
    written: Written | None = None


@dataclass
class Web:
    """The sites, by the addresses of their files, and what was asked of them."""

    answers: dict[str, Answer] = field(default_factory=dict)
    #: Where each name leads: each lookup takes the next of its lists, and the last stays.
    names: dict[str, list[list[str]]] = field(default_factory=dict)
    looked_up: list[str] = field(default_factory=list)
    connected: list[tuple[str, int]] = field(default_factory=list)
    asked: list[str] = field(default_factory=list)
    headers: list[dict[str, str]] = field(default_factory=list)

    def give(self, address: str, body: bytes | str = b"", kind: str = "", **more: Any) -> None:
        """Have the site at `address` answer it with `body`."""
        if isinstance(body, str):
            body = body.encode()
        self.answers[address] = Answer(body, kind or Answer.kind, **more)

    def send_on(self, address: str, to: str) -> None:
        """Have the site at `address` send who asks for it on to `to`."""
        self.give(address, status=302, headers=(("Location", to), ("Set-Cookie", "seen=1")))

    def lead(self, name: str, *lists: list[str]) -> None:
        """Have `name` lead to the addresses of each of `lists` in turn."""
        self.names[name] = list(lists)


@pytest.fixture(scope="session")
def certificate(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The key and the certificate of the server, which trusts itself."""
    folder = tmp_path_factory.mktemp("site")
    named = ",".join(f"DNS:{name}" for name in NAMES)
    subprocess.run(
        [
            *("openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2"),
            *("-subj", "/CN=a test's sites", "-addext", f"subjectAltName={named}"),
            *("-addext", "keyUsage=critical,digitalSignature,keyCertSign"),
            *("-keyout", str(folder / "key.pem"), "-out", str(folder / "certificate.pem")),
        ],
        check=True,
        capture_output=True,
    )
    return folder


@pytest.fixture
def web(certificate: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Web]:
    """The sites, answering until the test ends."""
    given = Web(names={name: [[PUBLIC]] for name in (*NAMES, UNCERTIFIED)})

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self) -> None:
            address = f"https://{self.headers['Host']}{self.path}"
            given.asked.append(address)
            given.headers.append(dict(self.headers))
            answer = given.answers.get(address, Answer(status=404))
            self.close_connection = True
            if answer.written is not None:
                answer.written(self)
                return
            self.send_response(answer.status)
            self.send_header("Content-Type", answer.kind)
            self.send_header("Content-Length", str(len(answer.body)))
            for name, value in answer.headers:
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(answer.body)

        def log_message(self, format: str, *args: Any) -> None:
            pass

    class Server(ThreadingHTTPServer):
        daemon_threads = True

        def handle_error(self, request: Any, client_address: Any) -> None:
            """A reader that leaves early, as one that takes no more than it may does."""

        def finish_request(self, request: Any, client_address: Any) -> None:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(certificate / "certificate.pem", certificate / "key.pem")
            with context.wrap_socket(request, server_side=True) as secure:
                super().finish_request(secure, client_address)  # pyright: ignore[reportArgumentType] a TLS socket is one

    server = Server(("127.0.0.1", 0), Handler)
    answering = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
    answering.start()

    def look_up(host: str, port: int, *_: Any, **__: Any) -> list[Any]:
        given.looked_up.append(host)
        lists = given.names.get(host)
        if lists is None:
            raise socket.gaierror(socket.EAI_NONAME, "no such name")
        leads = lists.pop(0) if len(lists) > 1 else lists[0]
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (each, port)) for each in leads]

    def open_connection(address: tuple[str, int], timeout: float) -> socket.socket:
        given.connected.append(address)
        opened = socket.socket()
        opened.settimeout(timeout)
        opened.connect(("127.0.0.1", server.server_port))
        return opened

    monkeypatch.setattr(socket, "getaddrinfo", look_up)
    monkeypatch.setattr(socket, "create_connection", open_connection)
    monkeypatch.setenv("SSL_CERT_FILE", str(certificate / "certificate.pem"))
    monkeypatch.delenv("PKIT_OFFLINE", raising=False)
    try:
        yield given
    finally:
        server.shutdown()
        server.server_close()


def no_proxy(monkeypatch: pytest.MonkeyPatch, fetching: ModuleType) -> None:
    """Have this machine reach the network through no proxy, whatever its own settings say."""
    monkeypatch.setattr(fetching, "getproxies", dict)


@pytest.fixture
def imaging_library(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A `uv` that runs a script with the suite's own interpreter, which holds the pinned library,
    and writes how it was called to the file this gives: no test asks the real one, which keeps the
    library in a cache of the machine's."""
    folder = tmp_path / "bin"
    folder.mkdir()
    called = folder / "called"
    stand_in = folder / "uv"
    stand_in.write_text(
        f'#!/bin/sh\necho "$@" >> "{called}"\n'
        'while [ "$1" != "--script" ]; do shift; done\nshift\n'
        f'exec "{sys.executable}" "$@"\n'
    )
    stand_in.chmod(0o755)
    monkeypatch.setenv("PATH", str(folder), prepend=":")
    return called
