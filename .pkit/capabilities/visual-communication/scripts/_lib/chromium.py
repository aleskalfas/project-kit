"""A browser of the Chromium family, started, spoken to and closed (visual-communication DEC-020
points 6 and 8, DEC-024 points 1 and 4, DEC-097 point 4).

This module alone starts the browser. It knows no page, no drawing and no read: `viewing_browser`
reads a renderer's page files through it, and the producer of drawings has it make a picture. It
stands on the standard library alone.

- **Which browser.** `find` takes the program it is given, or else the first it finds where
  Chrome and Chromium install themselves, and starts nothing. It installs and pins none.
- **How it is spoken to.** `running` starts it over a pipe, with no port and no driver: messages
  of JSON, each ended by a NUL, on file descriptors 3 and 4. The pages share the one device scale
  the caller gives, set by the browser's own flag.
- **Requests.** Each but the opened file's own and a `data:` address is refused, and named.
- **Bounds.** The browser's start has `START_SECONDS`, each call `CALL_SECONDS` unless its caller
  gives it more, and its close `CLOSE_SECONDS`. A browser that hangs counts as one that stopped,
  at its close too, and is ended: its own process group, which only its start made, and no other
  process.
- **A stop.** `Stopped` says where `find` looked, or the program started and what that said.
  From those words it tells a sandbox that stopped the browser apart from a browser run as root,
  which refuses to start with its own sandbox on.
- **Its own sandbox.** No flag here turns off or weakens the sandbox of any of the browser's
  processes, merges them into one, or lets a page read past its own file (`FLAGS`).
- **Its profile** lies in a throwaway folder under the one the caller names, removed even on
  a stop, with what the browser said.

The browser's pipe needs a POSIX system, so `PLACES` names none for another.
"""

from __future__ import annotations

import base64
import contextlib
import json
import math
import os
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any, NoReturn

#: How long the browser has to start, for one call, and to close, in seconds. A start after an
#: update is the slowest. A page's image is the longest call: a tall page takes a second or two.
#: Chrome closes at once, or waits ten seconds of its own first and then closes by itself.
START_SECONDS = 60.0
CALL_SECONDS = 30.0
CLOSE_SECONDS = 30.0

#: Where Chrome and Chromium install themselves, then the names they go by on the PATH.
PLACES: Mapping[str, tuple[str, ...]] = {
    "darwin": (
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "~/Applications/Chromium.app/Contents/MacOS/Chromium",
    ),
    "linux": ("/opt/google/chrome/chrome", "/snap/bin/chromium"),
}
NAMES = ("google-chrome-stable", "google-chrome", "chromium", "chromium-browser")

#: What each start asks of the browser, beside its profile, its window and its scale. None
#: touches its own sandbox (DEC-024 point 1).
FLAGS = (
    "--headless",
    "--remote-debugging-pipe",
    "--hide-scrollbars",
    "--disable-gpu",
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-background-networking",
    "--disable-component-update",
    "--disable-sync",
)

#: The browser's own flag that forces its colours, as a reader's forced palette does, which a
#: start that draws under forced colours adds to `FLAGS` (DEC-027 point 3). It touches no
#: sandbox either.
FORCING = "--force-high-contrast"

#: How high a window starts. Only its width bears on a page, and an image reaches past it.
WINDOW_HEIGHT = 800

#: The descriptors the browser reads its messages on and writes its answers on.
BROWSER_READS = 3
BROWSER_WRITES = 4

#: How much of what the browser said a stop keeps, from its end.
SAID_LENGTH = 2000

#: What a browser says where a sandbox stopped it: its own that could not start, or one around
#: it that refused the local socket every start binds.
SANDBOX = re.compile(r"sandbox|SingletonSocket: Operation not permitted", re.IGNORECASE)

#: What Chrome says where it runs as root, and so refuses to start with its own sandbox on, as
#: a container may run it. Its words name its sandbox, so they are read before `SANDBOX`.
AS_ROOT = re.compile(r"Running as root without --no-sandbox is not supported")

#: How often a throwaway folder is tried, and the wait between: a helper of the browser may
#: outlive it by a moment, and write as it goes.
REMOVALS = 5
REMOVAL_WAIT = 0.2

#: What the throwaway folder holds beside the profile.
PROFILE = "profile"
SAID = "said.txt"

#: A wait until the page has painted twice, after its signals were set.
SETTLE = """() => new Promise((done) => {
  requestAnimationFrame(() => requestAnimationFrame(() => done(null)));
})"""


class Stopped(Exception):
    """What stopped a drawing: `what`, where `find` looked, or the program started and what
    it said. As far as those words tell, `as_root` is whether the browser ran as root and so
    refused its own sandbox, and `sandbox` whether a sandbox stopped it otherwise."""

    def __init__(
        self, what: str, *, looked: Sequence[str] = (), program: str = "", said: str = ""
    ) -> None:
        super().__init__(what)
        self.what = what
        self.looked = tuple(looked)
        self.program = program
        self.said = said
        self.as_root = bool(AS_ROOT.search(said))
        self.sandbox = not self.as_root and bool(SANDBOX.search(said))

    def __str__(self) -> str:
        parts = [self.what]
        if self.looked:
            parts.append(f"looked at: {', '.join(self.looked)}")
        if self.program:
            parts.append(f"started: {self.program}")
        if self.said:
            parts.append(f"it said: {self.said}")
        return "; ".join(parts)


def find(path: Path | None = None) -> Path:
    """The program to draw with: `path`, or else the first browser found where Chrome and
    Chromium install themselves. Starts nothing. Raises Stopped, naming where it looked."""
    if path is not None:
        if _runnable(path):
            return path
        raise Stopped("the browser named is no program that runs", looked=[str(path)])
    places = [Path(place).expanduser() for place in PLACES.get(sys.platform, ())]
    for place in places:
        if _runnable(place):
            return place
    for name in NAMES:
        found = shutil.which(name)
        if found:
            return Path(found)
    looked = [*(str(place) for place in places), *(f"`{name}` on the PATH" for name in NAMES)]
    raise Stopped("no browser of the Chromium family was found", looked=looked)


def _runnable(path: Path) -> bool:
    return path.is_file() and os.access(path, os.X_OK)


@contextlib.contextmanager
def running(
    program: Path,
    folder: Path,
    width: float,
    scale: float,
    *,
    forced: bool = False,
    kind: type[Started] | None = None,
) -> Iterator[Started]:
    """`program` started for as long as the block runs, its window `width` px wide, at `scale`
    device pixels to a px; `forced` is whether it forces its colours, and `kind` the kind of
    start, where it is not `Started` itself. Its throwaway folder lies
    under `folder`, which is made where it is missing, and which keeps nothing of this run. Raises
    Stopped where it does not start, or does not close by itself."""
    folder.mkdir(parents=True, exist_ok=True)
    place = Path(tempfile.mkdtemp(prefix="browser-", dir=folder))
    try:
        started = (kind or Started)(program, place, width, scale, forced=forced)
        try:
            yield started
        except BaseException:
            started.close()
            raise
        if not started.close():
            raise started.stop("the browser did not close, so it was ended")
    finally:
        _remove(place)


class Started:
    """A browser this module started, and the one tab it reads in. `place` is its throwaway
    folder, where a caller lays a file of its own to open."""

    #: What this kind of start asks of the browser, beside its profile, window and scale.
    flags: tuple[str, ...] = FLAGS

    def __init__(
        self, program: Path, place: Path, width: float, scale: float, *, forced: bool = False
    ) -> None:
        self.program = str(program)
        self.place = place
        self.scale = scale
        self.window = math.ceil(width)
        self.refused: list[str] = []
        self._said = place / SAID
        self._held = bytearray()
        self._calls = 0
        self._session = ""
        self._own = ""
        self._loaded: set[str] = set()
        self._ended = False
        flags = [
            *self.flags,
            *((FORCING,) if forced else ()),
            f"--user-data-dir={place / PROFILE}",
            f"--force-device-scale-factor={scale:g}",
            f"--window-size={self.window},{WINDOW_HEIGHT}",
            "about:blank",
        ]
        its_reads, self._to = os.pipe()
        self._from, its_writes = os.pipe()
        os.set_blocking(self._to, False)
        self._process = self._start(flags, its_reads, its_writes)

    def _start(self, flags: Sequence[str], reads: int, writes: int) -> subprocess.Popen[bytes]:
        """Start the program in a process group of its own, its messages on the descriptors the
        protocol names. Python cannot set them itself, so a shell puts them there first. The
        pipes took the lowest free descriptors, so a copy of an end lies above those two. It
        opens each by its path, since a redirect of the form `3<&12` takes one digit in some
        shells, dash among them."""
        handed = [os.dup(reads), os.dup(writes)]
        redirected = f"{BROWSER_READS}</dev/fd/{handed[0]} {BROWSER_WRITES}>/dev/fd/{handed[1]}"
        try:
            with self._said.open("wb") as said:
                return subprocess.Popen(
                    ["/bin/sh", "-c", f'exec "$0" "$@" {redirected}', self.program, *flags],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=said,
                    pass_fds=handed,
                    start_new_session=True,
                )
        except OSError as exc:
            os.close(self._to)
            os.close(self._from)
            raise Stopped(f"the browser did not start: {exc}", program=self.program) from exc
        finally:
            for end in (reads, writes, *handed):
                os.close(end)

    def stop(self, what: str) -> Stopped:
        """A stop that says what the program said so far."""
        said = self._said.read_bytes()[-SAID_LENGTH:].decode("utf-8", "replace").strip()
        return Stopped(what, program=self.program, said=said)

    def open_tab(self) -> None:
        """Open the tab every read lies in, with each request held for `_heard`."""
        target = self.call("Target.createTarget", url="about:blank")["targetId"]
        self._session = self.call("Target.attachToTarget", targetId=target, flatten=True)[
            "sessionId"
        ]
        for domain in ("Page", "DOM", "CSS"):
            self.call(f"{domain}.enable")
        self.call("Page.setLifecycleEventsEnabled", enabled=True)
        self.call("Fetch.enable", patterns=[{"urlPattern": "*"}])

    def open(self, url: str) -> None:
        """Read `url` in the tab, as far as its load event."""
        self._own = url
        self.refused = []
        opened = self.call("Page.navigate", url=url)
        if "errorText" in opened:
            raise self.stop(f"the browser could not open {url}: {opened['errorText']}")
        deadline = time.monotonic() + CALL_SECONDS
        while opened.get("loaderId") not in self._loaded:
            self._heard(self._next(deadline, "the page's load"))

    def emulate(self, signals: Mapping[str, str]) -> None:
        """Set each of `signals` by the browser's emulation of a reader's media features, every
        other one at the browser's own, and wait until the page has painted."""
        features = [{"name": name, "value": value} for name, value in sorted(signals.items())]
        self.call("Emulation.setEmulatedMedia", features=features)
        self.ask(SETTLE)

    def ask(self, function: str, *arguments: Any, within: float | None = None) -> Any:
        """What `function` of JavaScript gives, called in the page with `arguments`, `within`
        seconds or `CALL_SECONDS`."""
        answer = self.call(
            "Runtime.evaluate",
            within,
            expression=f"({function})(...{json.dumps(arguments)})",
            awaitPromise=True,
            returnByValue=True,
        )
        if "exceptionDetails" in answer:
            details = answer["exceptionDetails"]
            said = details.get("exception", {}).get("description") or details.get("text")
            raise self.stop(f"the browser could not read the page: {said}")
        return answer["result"].get("value")

    def picture(self, clip: Mapping[str, float]) -> bytes:
        """The PNG of a part of the document, past the window where it reaches past it."""
        taken = self.call(
            "Page.captureScreenshot",
            format="png",
            captureBeyondViewport=True,
            clip={**clip, "scale": 1},
        )
        return base64.b64decode(taken["data"])

    def call(self, method: str, within: float | None = None, **params: Any) -> dict[str, Any]:
        """The browser's answer to one call, `within` seconds or `CALL_SECONDS`. Raises Stopped
        where it refuses, stops or hangs."""
        deadline = time.monotonic() + (within or CALL_SECONDS)
        mine = self._post(method, params, deadline)
        while True:
            got = self._next(deadline, f"`{method}`")
            if got.get("id") != mine:
                self._heard(got)
            elif "error" in got:
                raise self.stop(f"the browser refused `{method}`: {got['error'].get('message')}")
            else:
                return got.get("result", {})

    def close(self) -> bool:
        """Bring the browser down: by asking, then within `CLOSE_SECONDS` by force, unless it
        hung already. Gives whether it closed by itself."""
        self._session = ""
        with contextlib.suppress(Stopped):
            if not self._ended:
                self._post("Browser.close", {}, time.monotonic() + CLOSE_SECONDS)
        closed = True
        try:
            self._process.wait(0 if self._ended else CLOSE_SECONDS)
        except subprocess.TimeoutExpired:
            closed = False
            # Not yet waited for, so its id, and the group's, are still its own.
            with contextlib.suppress(OSError):
                os.killpg(self._process.pid, signal.SIGKILL)
            with contextlib.suppress(subprocess.TimeoutExpired):
                self._process.wait(CLOSE_SECONDS)
        os.close(self._to)
        os.close(self._from)
        return closed

    def _post(self, method: str, params: Mapping[str, Any], deadline: float) -> int:
        """Send one call by `deadline`, and give its id."""
        self._calls += 1
        message: dict[str, Any] = {"id": self._calls, "method": method, "params": params}
        if self._session:
            message["sessionId"] = self._session
        self._send(message, deadline, f"`{method}`")
        return self._calls

    def _send(self, message: Mapping[str, Any], deadline: float, doing: str) -> None:
        left = memoryview(json.dumps(message).encode() + b"\0")
        while left:
            if not select.select([], [self._to], [], self._until(deadline))[1]:
                self._hung(doing)
            try:
                left = left[os.write(self._to, left) :]
            except BrokenPipeError:
                self._died(doing)

    def _next(self, deadline: float, doing: str) -> dict[str, Any]:
        """The browser's next message, by `deadline`."""
        searched = 0
        while True:
            end = self._held.find(b"\0", searched)
            if end >= 0:
                message = bytes(self._held[:end])
                del self._held[: end + 1]
                try:
                    return json.loads(message)
                except ValueError:
                    raise self.stop("the program does not speak a browser's protocol") from None
            searched = len(self._held)
            if not select.select([self._from], [], [], self._until(deadline))[0]:
                self._hung(doing)
            data = os.read(self._from, 1 << 20)
            if not data:
                self._died(doing)
            self._held += data

    def _until(self, deadline: float) -> float:
        return max(deadline - time.monotonic(), 0.0)

    def _hung(self, doing: str) -> NoReturn:
        self._ended = True
        raise self.stop(f"the browser did not answer {doing} in time, and was ended")

    def _died(self, doing: str) -> NoReturn:
        self._ended = True
        with contextlib.suppress(subprocess.TimeoutExpired):
            self._process.wait(CLOSE_SECONDS)
        raise self.stop(f"the browser stopped at {doing}, exit {self._process.returncode}")

    def _heard(self, message: Mapping[str, Any]) -> None:
        """A message no call waits for: a load, or a request held, let through or refused."""
        params = message.get("params", {})
        if message.get("method") == "Page.lifecycleEvent" and params["name"] == "load":
            self._loaded.add(params["loaderId"])
        elif message.get("method") == "Fetch.requestPaused":
            url, request = params["request"]["url"], {"requestId": params["requestId"]}
            deadline = time.monotonic() + CALL_SECONDS
            if url == self._own or url.startswith("data:"):
                self._post("Fetch.continueRequest", request, deadline)
            else:
                self.refused.append(url)
                refusal = {**request, "errorReason": "BlockedByClient"}
                self._post("Fetch.failRequest", refusal, deadline)


def _remove(place: Path) -> None:
    """Remove a throwaway folder, trying again while a helper of the browser still writes."""
    for _ in range(REMOVALS):
        shutil.rmtree(place, ignore_errors=True)
        if not place.exists():
            return
        time.sleep(REMOVAL_WAIT)
