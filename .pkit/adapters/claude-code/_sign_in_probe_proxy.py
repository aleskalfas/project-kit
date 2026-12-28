"""The forwarding proxy of the probe of the sign-in (`probe-sign-in.py`): a proxy on the
loopback that opens each tunnel a CONNECT asks for, whatever password it carries.
"""

from __future__ import annotations

import contextlib
import socket
import socketserver
import threading
from collections.abc import Callable


class _Tunnel(socketserver.StreamRequestHandler):
    """One client of the forwarding proxy: it opens the tunnel a CONNECT asks for,
    whatever username and password it carries, and refuses any other request."""

    def handle(self) -> None:
        method, _, rest = self.rfile.readline(65537).decode("latin-1").partition(" ")
        while self.rfile.readline(65537) not in (b"\r\n", b"\n", b""):
            pass
        host, _, port = rest.partition(" ")[0].rpartition(":")
        if method != "CONNECT" or not port.isdigit():
            self.wfile.write(b"HTTP/1.1 501 Not Implemented\r\n\r\n")
            return
        try:
            upstream = socket.create_connection((host.strip("[]"), int(port)), timeout=30)
        except OSError:
            self.wfile.write(b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
            return
        with upstream:
            upstream.settimeout(None)
            self.wfile.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
            self.wfile.flush()
            onward = threading.Thread(target=_pump, args=(self.rfile.read1, upstream), daemon=True)
            onward.start()
            _pump(upstream.recv, self.connection)
            onward.join()


def _pump(read: Callable[[int], bytes], sink: socket.socket) -> None:
    """Copy what `read` gives to `sink` until it ends, then end `sink`'s writes."""
    try:
        while data := read(65536):
            sink.sendall(data)
    except OSError:
        pass
    finally:
        with contextlib.suppress(OSError):
            sink.shutdown(socket.SHUT_WR)


class ForwardingProxy:
    """A proxy on the loopback, which the run's stand-in proxy address names, so the
    harness reaches its model through it as through a person's proxy. Close it."""

    def __init__(self) -> None:
        server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _Tunnel)
        server.daemon_threads = True
        server.block_on_close = False
        self._server = server
        threading.Thread(target=server.serve_forever, daemon=True).start()

    @property
    def address(self) -> str:
        host, port = self._server.server_address[:2]
        return f"{host}:{port}"

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
