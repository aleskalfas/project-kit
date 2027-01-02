"""A browser of Chrome's engine, driven over a pipe with every request it makes held
([software-engineering:DEC-022-page-looked-at-in-browser] points 3 and 7).

This module alone starts and drives the browser `pkit software-engineering look` opens a page
in. It knows no page file and no fault: whoever opens a tab answers each of its requests, and
reads the page through the tab. visual-communication keeps its own driver, and neither imports
the other (point 7 there), so a fault found in one is looked for in the other.

- **Which browser.** `find_browser` takes the program named, or the first it finds where Chrome
  and Chromium install themselves. It installs nothing and starts nothing.
- **Its own sandbox stays on.** No option in `OPTIONS` turns off or weakens the sandbox of any
  of its processes, or is one its maker marks unsafe
  ([visual-communication:DEC-024-outside-programs-sandbox] point 1).
- **Over a pipe, never a port.** Messages of JSON, each ended by a NUL, on the descriptors the
  browser reads (3) and writes (4).
- **No way out.** All its traffic goes to a proxy at a port where nothing can listen, the
  machine's own addresses included, and it makes no direct connection (`WAY_OUT`).
- **Every request held, from the first line.** Each new tab, window, frame and worker is held
  at its start until its requests are caught, then let run. Each request goes to the caller's
  answer: served from what it gives, or refused.
- **Each tab in a context of its own,** so nothing one page stores, such as its local storage,
  its cookies or a service worker, reaches a page opened after it. Closing the tab ends its
  context, and every window a press opened in it.
- **A throwaway profile,** in a folder under the one the caller names, removed at the end. It
  ends only the process group its own start made.

`holds=False` leaves out the way out and the holds at the start, and catches only the first
tab's requests. It exists only for the test that proves the holds, which must hear what gets
out without them; the command never passes it.
"""

from __future__ import annotations

import base64
import contextlib
import json
import os
import re
import select
import shutil
import signal
import sys
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

#: Where Chrome and Chromium install themselves, by platform, then their names on the PATH.
INSTALLED: Mapping[str, Sequence[str]] = {
    "darwin": (
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "~/Applications/Chromium.app/Contents/MacOS/Chromium",
    ),
    "linux": ("/opt/google/chrome/chrome", "/usr/bin/chromium", "/snap/bin/chromium"),
}
ON_PATH = ("google-chrome-stable", "google-chrome", "chromium", "chromium-browser")

#: What every start asks, beside its profile. None touches the browser's own sandbox.
OPTIONS = (
    "--headless",
    "--remote-debugging-pipe",
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-background-networking",
    "--disable-component-update",
    "--disable-sync",
    "--hide-scrollbars",
    "--mute-audio",
)

#: The proxy all traffic goes to, at port 0, where nothing listens, and the rule that sends the
#: machine's own addresses to it too, which Chrome otherwise sends around a proxy.
PROXY = "http://127.0.0.1:0"
PROXY_BYPASS = "<-loopback>"

#: The way out, closed: the proxy, for the browser and each context that names none of its
#: own; and no direct connection that does not go through it, as a video call makes.
WAY_OUT = (
    f"--proxy-server={PROXY}",
    f"--proxy-bypass-list={PROXY_BYPASS}",
    "--webrtc-ip-handling-policy=disable_non_proxied_udp",
)

#: The descriptors the browser reads its messages on, and writes its answers on.
BROWSER_READS = 3
BROWSER_WRITES = 4

#: Seconds the browser has to start, to answer one call, and to close.
START_SECONDS = 60.0
CALL_SECONDS = 30.0
CLOSE_SECONDS = 10.0

#: How much of what the browser said a stop keeps, from its end.
SAID_KEPT = 2000

#: What the browser says where a sandbox around it stopped it, and where it runs as root and
#: so refuses its own sandbox. The second names the sandbox too, so it is read first.
SANDBOXED = re.compile(r"sandbox|Operation not permitted", re.IGNORECASE)
AS_ROOT = re.compile(r"Running as root without --no-sandbox is not supported")

#: The kinds of target whose own requests are caught, and which may start others.
_HOLDS_REQUESTS = frozenset({"page", "iframe", "worker", "shared_worker", "service_worker"})
_STARTS_OTHERS = frozenset({"page", "iframe", "worker"})


class BrowserStopped(Exception):
    """The browser could not be found, did not start, or stopped. `looked` is where it was
    looked for, `program` what was started and `said` what it said; `as_root` and `sandboxed`
    are what those words tell of why."""

    def __init__(
        self, what: str, *, looked: Sequence[str] = (), program: str = "", said: str = ""
    ) -> None:
        super().__init__(what)
        self.what = what
        self.looked = tuple(looked)
        self.program = program
        self.said = said[-SAID_KEPT:]
        self.as_root = bool(AS_ROOT.search(said))
        self.sandboxed = not self.as_root and bool(SANDBOXED.search(said))

    def __str__(self) -> str:
        parts = [self.what]
        if self.looked:
            parts.append("looked at " + ", ".join(self.looked))
        if self.program:
            parts.append(f"started {self.program}")
        if self.said:
            parts.append(f"it said: {self.said.strip()}")
        return "; ".join(parts)


class Refused(Exception):
    """The browser, still running, refused a call or could not evaluate a script, as where
    the page it asks left before the answer."""


@dataclass(frozen=True)
class Request:
    """A request the page made: its address, its method and what the browser calls its kind."""

    url: str
    method: str
    kind: str


@dataclass(frozen=True)
class Served:
    """What answers a request: a status, its content type and its bytes."""

    status: int
    content_type: str
    body: bytes


#: The caller's answer to each request: what serves it, or None to refuse it.
Answer = Callable[[Request], "Served | None"]


def find_browser(named: Path | None = None) -> Path:
    """The browser to start: `named`, or the first found where Chrome and Chromium install
    themselves, then on the PATH. Raises BrowserStopped, naming where it looked."""
    if named is not None:
        if _runs(named):
            return named
        raise BrowserStopped("the browser named is no program that runs", looked=[str(named)])
    places = [Path(place).expanduser() for place in INSTALLED.get(sys.platform, ())]
    for place in places:
        if _runs(place):
            return place
    for name in ON_PATH:
        found = shutil.which(name)
        if found:
            return Path(found)
    looked = [str(place) for place in places] + [f"{name} on the PATH" for name in ON_PATH]
    raise BrowserStopped("no browser of Chrome's engine was found", looked=looked)


def _runs(path: Path) -> bool:
    return path.is_file() and os.access(path, os.X_OK)


@dataclass
class _Session:
    """One target the browser is attached to."""

    target: str
    kind: str
    ready: bool = False


@dataclass
class _Pending:
    """A call sent and not yet answered, and what to do with its answer."""

    then: Callable[[Mapping[str, Any]], None] | None = None
    answer: Mapping[str, Any] | None = None


@dataclass
class Browser:
    """A browser started over a pipe, for as long as a `with` block runs.

    `answer` decides each request; `on_error` hears each error a script throws, and
    `on_dialog` each dialog a page opens, which is accepted."""

    program: Path
    folder: Path
    answer: Answer
    on_error: Callable[[str], None] = lambda _text: None
    on_dialog: Callable[[str], None] = lambda _text: None
    holds: bool = True
    _pid: int = 0
    _to_browser: int = -1
    _from_browser: int = -1
    _place: Path | None = None
    _said: Path | None = None
    _buffer: bytes = b""
    _next_id: int = 0
    _pending: dict[int, _Pending] = field(default_factory=lambda: {})
    _sessions: dict[str, _Session] = field(default_factory=lambda: {})
    _loaded: set[str] = field(default_factory=lambda: set())

    def __enter__(self) -> Browser:
        self.folder.mkdir(parents=True, exist_ok=True)
        self._place = Path(tempfile.mkdtemp(prefix="browser-", dir=self.folder))
        try:
            self._start()
            self.call("Browser.getVersion", within=START_SECONDS)
            self.call("Browser.setDownloadBehavior", behavior="deny")
            if self.holds:
                self._hold_new(None)
        except BaseException:
            self._end()
            raise
        return self

    def __exit__(self, *_exc: object) -> None:
        self._end()

    def open_tab(self, width: int, height: int, *, mobile: bool) -> Tab:
        """A new tab, `width` by `height` pixels, taking touch where `mobile`, in a context of
        its own that starts empty. It is held at its start until its requests are caught, and
        shows nothing yet. `Tab.close` ends it."""
        way_out = {"proxyServer": PROXY, "proxyBypassList": PROXY_BYPASS} if self.holds else {}
        context = self.call("Target.createBrowserContext", **way_out)["browserContextId"]
        try:
            self.call("Browser.setDownloadBehavior", behavior="deny", browserContextId=context)
            target = self.call("Target.createTarget", url="about:blank", browserContextId=context)[
                "targetId"
            ]
            if not self.holds:
                session = self.call("Target.attachToTarget", targetId=target, flatten=True)
                self._attached(session["sessionId"], target, "page", waiting=False)
            tab = Tab(self, self._wait_for_session(target), target, context)
            tab.size(width, height, mobile=mobile)
        except Refused:
            self.end_context(context)
            raise
        return tab

    def end_context(self, context: str) -> None:
        """End a context, and every tab and window in it."""
        # A context the browser already ended is no fault of the caller's.
        with contextlib.suppress(Refused):
            self.call("Target.disposeBrowserContext", browserContextId=context)

    def call(
        self,
        method: str,
        session: str | None = None,
        within: float = CALL_SECONDS,
        **params: Any,
    ) -> dict[str, Any]:
        """Send a call and wait for its answer. Raises Refused where the browser answers
        with an error, and BrowserStopped where it stops or takes longer than `within`
        seconds."""
        message_id = self.send(method, session, **params)
        deadline = time.monotonic() + within
        pending = self._pending[message_id]
        while pending.answer is None:
            self._read_one(deadline, method)
        del self._pending[message_id]
        if "error" in pending.answer:
            raise Refused(f"the browser refused {method}: {pending.answer['error']}")
        return dict(pending.answer.get("result", {}))

    def send(
        self,
        method: str,
        session: str | None = None,
        then: Callable[[Mapping[str, Any]], None] | None = None,
        **params: Any,
    ) -> int:
        """Send a call without waiting; `then` hears its answer."""
        self._next_id += 1
        message: dict[str, Any] = {"id": self._next_id, "method": method, "params": params}
        if session is not None:
            message["sessionId"] = session
        self._pending[self._next_id] = _Pending(then)
        data = json.dumps(message).encode("utf-8") + b"\0"
        while data:
            try:
                written = os.write(self._to_browser, data)
            except OSError as exc:
                raise self._stopped(f"the browser stopped reading, at {method}") from exc
            data = data[written:]
        return self._next_id

    def wait(self, seconds: float) -> None:
        """Let `seconds` pass while answering what the browser asks."""
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            self._read_one(deadline, None)

    def _start(self) -> None:
        assert self._place is not None
        if not hasattr(os, "posix_spawn"):
            raise BrowserStopped(
                "a browser is driven over a pipe only on a POSIX system, which this is not",
                program=str(self.program),
            )
        profile = self._place / "profile"
        self._said = self._place / "said.txt"
        options = [*OPTIONS, *(WAY_OUT if self.holds else ()), f"--user-data-dir={profile}"]
        browser_reads, to_browser = _pipe_ends_above_browsers()
        from_browser, browser_writes = _pipe_ends_above_browsers()
        actions = [
            (os.POSIX_SPAWN_OPEN, 0, os.devnull, os.O_RDONLY, 0),
            (os.POSIX_SPAWN_OPEN, 1, str(self._said), os.O_WRONLY | os.O_CREAT, 0o600),
            (os.POSIX_SPAWN_DUP2, 1, 2),
            (os.POSIX_SPAWN_DUP2, browser_reads, BROWSER_READS),
            (os.POSIX_SPAWN_DUP2, browser_writes, BROWSER_WRITES),
        ]
        try:
            self._pid = os.posix_spawn(
                str(self.program),
                [str(self.program), *options, "about:blank"],
                dict(os.environ),
                file_actions=actions,
                setsid=True,
            )
        except OSError as exc:
            raise BrowserStopped(
                f"the browser could not be started: {exc}", program=str(self.program)
            ) from exc
        finally:
            os.close(browser_reads)
            os.close(browser_writes)
        self._to_browser = to_browser
        self._from_browser = from_browser

    def _end(self) -> None:
        """Close the browser, end its process group if it does not close, and remove its
        throwaway folder."""
        if self._pid:
            if self._to_browser >= 0:
                with contextlib.suppress(BrowserStopped):
                    self.send("Browser.close")
            if not self._exited_within(CLOSE_SECONDS):
                with contextlib.suppress(ProcessLookupError, PermissionError):
                    os.killpg(self._pid, signal.SIGKILL)
                self._exited_within(CLOSE_SECONDS)
            self._pid = 0
        for descriptor in (self._to_browser, self._from_browser):
            if descriptor >= 0:
                os.close(descriptor)
        self._to_browser = self._from_browser = -1
        if self._place is not None:
            shutil.rmtree(self._place, ignore_errors=True)
            self._place = None

    def _exited_within(self, seconds: float) -> bool:
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            done, _status = os.waitpid(self._pid, os.WNOHANG)
            if done:
                return True
            time.sleep(0.05)
        return False

    def _stopped(self, what: str) -> BrowserStopped:
        said = ""
        if self._said is not None and self._said.exists():
            said = self._said.read_text(encoding="utf-8", errors="replace")
        return BrowserStopped(what, program=str(self.program), said=said)

    def _read_one(self, deadline: float, doing: str | None) -> None:
        """Read and handle one message, or return once `deadline` passes where `doing` is
        None. Raises BrowserStopped where the browser stops or `doing` runs past it."""
        while b"\0" not in self._buffer:
            left = deadline - time.monotonic()
            if left <= 0:
                if doing is None:
                    return
                raise self._stopped(f"the browser did not answer {doing} in time")
            ready, _, _ = select.select([self._from_browser], [], [], left)
            if not ready:
                continue
            chunk = os.read(self._from_browser, 1 << 20)
            if not chunk:
                raise self._stopped("the browser stopped")
            self._buffer += chunk
        raw, self._buffer = self._buffer.split(b"\0", 1)
        self._handle(json.loads(raw))

    def _handle(self, message: Mapping[str, Any]) -> None:
        if "id" in message:
            pending = self._pending.get(message["id"])
            if pending is None:
                return
            if pending.then is not None:
                del self._pending[message["id"]]
                pending.then(message)
            else:
                pending.answer = message
            return
        method = message.get("method")
        params = message.get("params", {})
        session = message.get("sessionId")
        if method == "Target.attachedToTarget":
            info = params["targetInfo"]
            self._attached(
                params["sessionId"], info["targetId"], info["type"], params["waitingForDebugger"]
            )
        elif method == "Target.detachedFromTarget":
            self._sessions.pop(params.get("sessionId", ""), None)
        elif method == "Fetch.requestPaused":
            self._answer(session, params)
        elif method == "Runtime.exceptionThrown":
            self.on_error(_exception_text(params["exceptionDetails"]))
        elif method == "Page.loadEventFired" and session is not None:
            self._loaded.add(session)
        elif method == "Page.javascriptDialogOpening":
            self.on_dialog(params.get("message", ""))
            self.send("Page.handleJavaScriptDialog", session, accept=True)

    def _attached(self, session: str, target: str, kind: str, waiting: bool) -> None:
        """Catch a new target's requests, hold what it starts, then let it run."""
        self._sessions[session] = _Session(target, kind)
        steps: list[tuple[str, dict[str, Any]]] = []
        if kind in _HOLDS_REQUESTS:
            steps.append(("Fetch.enable", {"patterns": [{"urlPattern": "*"}]}))
            steps.append(("Runtime.enable", {}))
        if kind == "page":
            steps.append(("Page.enable", {}))
        if self.holds and kind in _STARTS_OTHERS:
            steps.append(("Target.setAutoAttach", _HOLD_ALL))
        left = [len(steps)]

        def step_done(_answer: Mapping[str, Any]) -> None:
            left[0] -= 1
            if left[0] == 0:
                self._let_run(session, waiting)

        for method, params in steps:
            self.send(method, session, then=step_done, **params)
        if not steps:
            self._let_run(session, waiting)

    def _let_run(self, session: str, waiting: bool) -> None:
        known = self._sessions.get(session)
        if known is not None:
            known.ready = True
        if waiting:
            self.send("Runtime.runIfWaitingForDebugger", session)

    def _hold_new(self, session: str | None) -> None:
        self.call("Target.setAutoAttach", session, **_HOLD_ALL)

    def wait_for_load(self, session: str, within: float = CALL_SECONDS) -> None:
        """Wait until the page in `session` has fired its load since `forget_load`."""
        deadline = time.monotonic() + within
        while session not in self._loaded:
            self._read_one(deadline, "the page's load")

    def forget_load(self, session: str) -> None:
        self._loaded.discard(session)

    def _wait_for_session(self, target: str) -> str:
        deadline = time.monotonic() + CALL_SECONDS
        while True:
            for session_id, session in self._sessions.items():
                if session.target == target and session.ready:
                    return session_id
            self._read_one(deadline, "the start of a new tab")

    def _answer(self, session: str | None, params: Mapping[str, Any]) -> None:
        request = params["request"]
        served = self.answer(
            Request(request["url"], request.get("method", "GET"), params.get("resourceType", ""))
        )
        if served is None:
            self.send(
                "Fetch.failRequest", session, requestId=params["requestId"],
                errorReason="BlockedByClient",
            )  # fmt: skip
            return
        self.send(
            "Fetch.fulfillRequest",
            session,
            requestId=params["requestId"],
            responseCode=served.status,
            responseHeaders=[{"name": "Content-Type", "value": served.content_type}],
            body=base64.b64encode(served.body).decode("ascii"),
        )


#: Attach to every target a session starts, holding each at its start.
_HOLD_ALL: Mapping[str, Any] = {
    "autoAttach": True,
    "waitForDebuggerOnStart": True,
    "flatten": True,
}


def _pipe_ends_above_browsers() -> tuple[int, int]:
    """A pipe whose two ends lie above the descriptors the browser is handed, so that handing
    one of them over never overwrites the other, and never leaves one that closes at start."""
    import fcntl  # POSIX alone has it, and `_start` refuses any other system first.

    ends = os.pipe()
    try:
        raised = tuple(fcntl.fcntl(end, fcntl.F_DUPFD_CLOEXEC, _ABOVE_BROWSERS) for end in ends)
    finally:
        for end in ends:
            os.close(end)
    return raised[0], raised[1]


#: The lowest descriptor a pipe's end is moved to before the browser is started.
_ABOVE_BROWSERS = 10


def _exception_text(details: Mapping[str, Any]) -> str:
    exception = details.get("exception", {})
    text = exception.get("description") or details.get("text", "an error")
    first = str(text).splitlines()[0] if text else "an error"
    where = details.get("url", "")
    line = details.get("lineNumber")
    if where and line is not None:
        return f"{first} ({where}, line {int(line) + 1})"
    return first


@dataclass
class Tab:
    """A tab of the browser, and what a page in it can be asked and pressed."""

    browser: Browser
    session: str
    target: str
    context: str

    def close(self) -> None:
        """Close the tab, and end its context with every window a press opened in it."""
        self.browser.end_context(self.context)

    def size(self, width: int, height: int, *, mobile: bool) -> None:
        self.call(
            "Emulation.setDeviceMetricsOverride",
            width=width, height=height, deviceScaleFactor=1, mobile=mobile,
        )  # fmt: skip
        self.call("Emulation.setTouchEmulationEnabled", enabled=mobile, maxTouchPoints=1)
        self.call("Emulation.setFocusEmulationEnabled", enabled=True)

    def open(self, url: str) -> None:
        """Open `url` and wait for its load."""
        self.browser.forget_load(self.session)
        answer = self.call("Page.navigate", url=url)
        if answer.get("errorText"):
            raise Refused(f"the page did not open: {answer['errorText']}")
        self.browser.wait_for_load(self.session)
        self.settle(0.0)

    def settle(self, seconds: float) -> None:
        """Let `seconds` pass, then wait for the page's fonts and two frames painted. A page
        that left meanwhile, as a form sent does, is waited for again."""
        self.browser.wait(seconds)
        for _attempt in range(_SETTLE_ATTEMPTS):
            try:
                self.ask(_PAINTED)
                return
            except Refused:
                self.browser.wait(_SETTLE_RETRY_SECONDS)

    def ask(self, expression: str, within: float = CALL_SECONDS) -> Any:
        """The value of `expression` in the page, a promise awaited."""
        answer = self.call(
            "Runtime.evaluate",
            within=within,
            expression=expression,
            awaitPromise=True,
            returnByValue=True,
        )
        if "exceptionDetails" in answer:
            detail = _exception_text(answer["exceptionDetails"])
            raise Refused(f"the page could not be read: {detail}")
        return answer.get("result", {}).get("value")

    def picture(self) -> bytes:
        """What the window shows, as a PNG."""
        answer = self.call("Page.captureScreenshot", format="png")
        return base64.b64decode(answer["data"])

    def touch(self, x: float, y: float) -> None:
        point = [{"x": x, "y": y}]
        self.call("Input.dispatchTouchEvent", type="touchStart", touchPoints=point)
        self.call("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])

    def hover(self, x: float, y: float) -> None:
        self.call("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y)

    def click(self, x: float, y: float) -> None:
        self.hover(x, y)
        for kind in ("mousePressed", "mouseReleased"):
            self.call("Input.dispatchMouseEvent", type=kind, x=x, y=y, button="left", clickCount=1)

    def call(self, method: str, within: float = CALL_SECONDS, **params: Any) -> dict[str, Any]:
        return self.browser.call(method, self.session, within=within, **params)


#: How often a page that left is waited for, and how long between.
_SETTLE_ATTEMPTS = 3
_SETTLE_RETRY_SECONDS = 0.5

#: Waits for the page's fonts, and two frames painted.
_PAINTED = """document.fonts.ready.then(() => new Promise((done) => {
  requestAnimationFrame(() => requestAnimationFrame(() => done(true)));
  setTimeout(() => done(false), 1000);
}))"""
