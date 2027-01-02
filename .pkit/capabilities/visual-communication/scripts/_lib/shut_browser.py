"""The browser's start for code a piece holds: its network shut, its downloads refused, and nothing
of the machine served to it but the files named (visual-communication DEC-099 point 2, DEC-024
point 8, DEC-101 point 3).

A 3D scene's file is code, which may ask for anything a page can. Refusing its requests is not
enough, since some routes out of a page raise none, WebRTC among them. So each guard here stands
without the others:

- **No way out.** Every connection goes by a proxy that does not exist (`SHUT`), those to this
  machine and to its own network among them, which Chrome sends past a proxy unless told not to.
  WebRTC takes no route the proxy does not carry.
- **No file of the machine.** The page is served from an origin that no host has (`ORIGIN`), never
  from a file, so it may open none. Each request is answered from the files the caller named, and
  every other is refused (`ShutOff.refused`).
- **Nothing kept.** Downloads are refused, and the profile is thrown away with the start.
- **A policy of its own** (`POLICY`) refuses frames and forms in the page too.

Chrome's own sandbox stays on, and the start never takes `--disable-gpu`, since a 3D scene is drawn
on the graphics card.
"""

from __future__ import annotations

import base64
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import chromium

#: The origin the page is served from. `.invalid` names no host, by the rule that reserves it.
ORIGIN = "https://scene.invalid/"

#: The name of the page among the files served.
PAGE = "index.html"

#: The flags that shut the network: a proxy on a port nothing listens on, which takes the
#: machine's own addresses too, and WebRTC kept to it. WebRTC's flag has had two names, and a
#: Chrome that knows one alone ignores the other, so both are given.
SHUT = (
    "--proxy-server=socks5://127.0.0.1:1",
    "--proxy-bypass-list=<-loopback>",
    "--webrtc-ip-handling-policy=disable_non_proxied_udp",
    "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
)

#: What the page may load: scripts, data and workers of its own origin, and pictures it made.
POLICY = (
    f"default-src 'none'; script-src {ORIGIN} 'unsafe-inline' 'wasm-unsafe-eval' blob:; "
    f"connect-src {ORIGIN} data: blob:; worker-src {ORIGIN} blob:; style-src 'unsafe-inline'; "
    "img-src data: blob:; form-action 'none'; base-uri 'none'"
)

#: The type each file is served as, by its extension.
TYPES = {".js": "text/javascript", ".html": "text/html; charset=utf-8"}
ANY_TYPE = "application/octet-stream"

#: How much of a refused address a message keeps.
ADDRESS_LENGTH = 200


@dataclass(frozen=True)
class Served:
    """What the page may ask for: each file by its name under the origin, as its bytes or as the
    file that holds them."""

    files: Mapping[str, bytes | Path]

    def answer(self, name: str) -> bytes | None:
        """The bytes of the file `name`; None where none is served under it."""
        held = self.files.get(name or PAGE)
        if isinstance(held, Path):
            return held.read_bytes() if held.is_file() else None
        return held


class ShutOff(chromium.Started):
    """A start whose page reaches nothing but the files `served` names."""

    flags = (*(flag for flag in chromium.FLAGS if flag != "--disable-gpu"), *SHUT)

    def __init__(self, *held: Any, **named: Any) -> None:
        super().__init__(*held, **named)
        self.served = Served({})

    def open_served(self, served: Served) -> None:
        """Open the page among the files `served`, in a tab of its own, downloads refused."""
        self.served = served
        self.call("Browser.setDownloadBehavior", behavior="deny")
        self.open_tab()
        self.open(ORIGIN)

    def _heard(self, message: Mapping[str, Any]) -> None:
        if message.get("method") != "Fetch.requestPaused":
            super()._heard(message)
            return
        params = message["params"]
        url, request = params["request"]["url"], {"requestId": params["requestId"]}
        deadline = time.monotonic() + chromium.CALL_SECONDS
        if url.startswith(("data:", "blob:")):
            self._post("Fetch.continueRequest", request, deadline)
            return
        name = url[len(ORIGIN) :] if url.startswith(ORIGIN) else None
        data = self.served.answer(name) if name is not None else None
        if name is None or data is None:
            self.refused.append(url[:ADDRESS_LENGTH])
            self._post("Fetch.failRequest", {**request, "errorReason": "BlockedByClient"}, deadline)
            return
        kind = TYPES.get(Path(name or PAGE).suffix, ANY_TYPE)
        headers = [
            {"name": "Content-Type", "value": kind},
            {"name": "Content-Security-Policy", "value": POLICY},
        ]
        answer = {
            **request,
            "responseCode": 200,
            "responseHeaders": headers,
            "body": base64.b64encode(data).decode("ascii"),
        }
        self._post("Fetch.fulfillRequest", answer, deadline)


@contextmanager
def serving(program: Path, folder: Path, served: Served) -> Iterator[tuple[ShutOff, str]]:
    """The browser `program` started shut off, open on the page among the files `served`, for as
    long as the block runs, with its version. Its throwaway folder lies under `folder`. Raises
    chromium.Stopped."""
    with chromium.running(program, folder, 800, 1, kind=ShutOff) as started:
        assert isinstance(started, ShutOff)
        product = started.call("Browser.getVersion", within=chromium.START_SECONDS)["product"]
        started.open_served(served)
        yield started, product
