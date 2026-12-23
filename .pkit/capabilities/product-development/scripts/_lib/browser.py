"""A browser the person already has, started, asked and ended (DEC-009 points 1, 2, 3, 7 and 8).
This module alone starts one, and names nothing of what it is asked: a caller hands it a page's
text, asks what it wants of the page, and judges the answers. It stands on the standard library.

- **Which browser.** `working` starts the browsers found of `KNOWN` one after another, and gives the
  first that starts and passes the caller's trial. No setting names a program.
- **How it is driven.** Over a pipe, by the browser's debugging protocol: messages of JSON, each
  ended by a NUL, on its descriptors 3 and 4. It runs in a process group of its own, its own sandbox
  on (`FLAGS`), its profile in a throwaway folder under `WORKSPACE`, which a later run removes where
  a command was cut off.
- **A fresh page.** `Browser.open` opens a page's text in a browser context of its own, so nothing a
  page kept reaches the next. It is the one load the module lets through.
- **What a page may reach.** Nothing. The browser is started with no way out (`NO_WAY_OUT`), and
  each request but the page's own file and `data:` addresses is refused and named, as are a window,
  a download, a reload and any move of the page (`Page.tried`). Peer connections and early lookups
  are stopped by the start alone, and so are not named.
- **Asked apart from the page.** `Page.ask` runs in a world of its own, which shares the page's
  elements and nothing its scripts redefine.
- **What stops it.** `NoBrowser` where none works here, `Stopped` where one did not start, stopped,
  hung or did not answer as a browser does, `OutOfTime` past the whole run's limit, `PageGone` where
  the page moved away, and `AskFailed` where what was asked raised an error."""

from __future__ import annotations

import base64
import contextlib
import fcntl
import json
import os
import re
import select
import shutil
import signal
import sys
import tempfile
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NoReturn

# --- limits -----------------------------------------------------------------------------------

#: How long a browser has to start, to answer one call or load a page, and to close, in seconds.
#: The first start after an update is the slowest.
START_SECONDS = 30.0
CALL_SECONDS = 20.0
CLOSE_SECONDS = 5.0

#: How long a whole run has, every browser tried included, its close beyond it. A harness gives one
#: command two minutes, and the caller has work of its own to do in them.
WHOLE_SECONDS = 90.0

#: How long an answer that a page is gone may lag behind the call it broke.
GONE_SECONDS = 1.0

#: How many different things a page tried, and how many messages, are kept, and how much of the text
#: of one: a page may write without end.
MOST_KEPT = 200
TEXT_LENGTH = 500

#: How much of what the browser said a stop keeps, from its end.
SAID_LENGTH = 2000

# --- which browsers ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Known:
    """A browser built on Chrome's engine: its name, where it installs itself on each system, and
    the names it goes by on the path."""

    name: str
    places: Mapping[str, tuple[str, ...]]
    names: tuple[str, ...]


def _mac_app(name: str) -> tuple[str, ...]:
    """Where the Mac app `name` keeps its program, installed for everyone or for one person."""
    program = f"Applications/{name}.app/Contents/MacOS/{name}"
    return (f"/{program}", f"~/{program}")


#: The browsers looked for, in this order (DEC-009 point 1). Chrome alone was tried.
KNOWN = (
    Known(
        "Google Chrome",
        {"darwin": _mac_app("Google Chrome"), "linux": ("/opt/google/chrome/chrome",)},
        ("google-chrome-stable", "google-chrome"),
    ),
    Known(
        "Chromium",
        {"darwin": _mac_app("Chromium"), "linux": ("/snap/bin/chromium",)},
        ("chromium", "chromium-browser"),
    ),
    Known(
        "Microsoft Edge",
        {"darwin": _mac_app("Microsoft Edge"), "linux": ("/opt/microsoft/msedge/msedge",)},
        ("microsoft-edge-stable", "microsoft-edge"),
    ),
    Known(
        "Brave",
        {"darwin": _mac_app("Brave Browser"), "linux": ("/opt/brave.com/brave/brave",)},
        ("brave-browser-stable", "brave-browser", "brave"),
    ),
    Known(
        "Vivaldi",
        {"darwin": _mac_app("Vivaldi"), "linux": ("/opt/vivaldi/vivaldi",)},
        ("vivaldi-stable", "vivaldi"),
    ),
)

#: The systems whose processes can be handed the pipe.
SYSTEMS = ("darwin", "linux")

# --- how it is started ------------------------------------------------------------------------

#: What each start asks of the browser, beside its profile. None touches its own sandbox, or lets a
#: page read a file beside its own.
FLAGS = (
    "--headless",
    "--remote-debugging-pipe",
    "--force-device-scale-factor=1",
    "--hide-scrollbars",
    "--disable-gpu",
    "--mute-audio",
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-default-apps",
    "--disable-extensions",
    "--disable-component-extensions-with-background-pages",
    "--disable-component-update",
    "--disable-background-networking",
    "--disable-sync",
    # The person's own store of passwords is never opened for the throwaway profile.
    "--use-mock-keychain",
    "--password-store=basic",
)

#: What leaves the browser no way out, whatever a page tries: no name resolves, every address, the
#: machine's own included, goes through a proxy that is not there, and a peer connection takes no
#: path around it. Each address is a name to the first, so nothing reaches the proxy's own either.
NO_WAY_OUT = (
    "--host-resolver-rules=MAP * ~NOTFOUND",
    "--proxy-server=127.0.0.1:9",
    "--proxy-bypass-list=<-loopback>",
    "--webrtc-ip-handling-policy=disable_non_proxied_udp",
    "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
)

#: The descriptors the browser reads its messages on and writes its answers on.
BROWSER_READS = 3
BROWSER_WRITES = 4

#: The page's window, in px.
WINDOW = (1600, 1000)

#: The reader's settings every page is opened under.
READER = {"prefers-color-scheme": "light", "prefers-reduced-motion": "no-preference"}

#: The folder of the throwaway profiles, under the project's root, and what each one's name starts
#: with while it is being made and once its command holds it.
WORKSPACE = ".agent-workspace/product-development/browser"
MAKING = "making-"
RUN = "run-"

#: How often a throwaway folder's removal is tried, and the wait between: a part of the browser may
#: outlive it by a moment, and write as it goes.
REMOVALS = 5
REMOVAL_WAIT = 0.2

#: How every window, frame and worker is held before it runs.
HOLD_TARGETS = {"autoAttach": True, "waitForDebuggerOnStart": True, "flatten": True}

#: What is asked of a tab, a frame or a worker before it runs: to tell what it does, and to hold
#: each request it makes and all it starts.
HOLDS: tuple[tuple[str, Mapping[str, Any]], ...] = (
    ("Page.enable", {}),
    ("Runtime.enable", {}),
    ("Network.enable", {}),
    ("Audits.enable", {}),
    ("Fetch.enable", {"patterns": [{"urlPattern": "*"}]}),
    ("Target.setAutoAttach", HOLD_TARGETS),
)

#: The name of the world the module asks its questions in.
WORLD = "pkit"

# --- what stops it ----------------------------------------------------------------------------

#: What became of a browser that stopped.
NOT_STARTED = "did not start"
STOPPED = "stopped"
HUNG = "hung"
UNFIT = "did not answer as a browser does"

#: What a browser says where a sandbox stopped it: its own that could not start, or one around it
#: that refused the socket every start binds. Other words that something was not permitted are none
#: of these: the updater a browser starts says such in a run that ends well.
SANDBOX = re.compile(
    r"sandbox|SingletonSocket: Operation not permitted|Failed to move to new namespace",
    re.IGNORECASE,
)

#: What a browser says where it runs as root, and so refuses to start with its own sandbox on. The
#: words name its sandbox, so they are read before `SANDBOX`.
AS_ROOT = re.compile(r"Running as root without --no-sandbox is not supported")

#: What opens a line of a browser's own log: its process, the time and the place in its code. No
#: browser is started to log at length, so a line that does is of the updater it may start.
LOG_PREFIX = re.compile(r"^\[[^\]]*\]\s*")
LOGGED_AT_LENGTH = re.compile(r"^\[[^\]]*:VERBOSE\d")

#: A flag that turns a browser's own sandbox off, which its words may name as a way on, and a stop
#: never does.
WAY_OUT = re.compile(r"--[\w-]*sandbox[\w-]*")


class Stopped(Exception):
    """A browser that did not do its work: its program, what `became` of it, one of `NOT_STARTED`,
    `STOPPED`, `HUNG` and `UNFIT`, on `what`, and what it `said`. As far as its words tell,
    `as_root` is whether it was run as root and so refused its own sandbox, and `sandbox` whether a
    sandbox stopped it otherwise."""

    def __init__(
        self,
        program: Path,
        became: str,
        what: str,
        said: str = "",
        *,
        sandbox: bool = False,
        as_root: bool = False,
    ) -> None:
        super().__init__(program, became, what)
        self.program = program
        self.became = became
        self.what = what
        self.said = said
        self.sandbox = sandbox
        self.as_root = as_root

    def __str__(self) -> str:
        why = ""
        if self.as_root:
            why = ", as it was run as root"
        elif self.sandbox:
            why = ", as a sandbox stopped it"
        said = f"; it said: {self.said}" if self.said else ""
        return f"{self.program} {self.became}{why}: {self.what}{said}"


class NoBrowser(Exception):
    """No browser works here: `why`, where each was `looked` for, and what became of each `tried`,
    none where none was found."""

    def __init__(self, why: str, looked: Sequence[str] = (), tried: Sequence[Stopped] = ()) -> None:
        super().__init__(why)
        self.why = why
        self.looked = tuple(looked)
        self.tried = tuple(tried)

    def __str__(self) -> str:
        return "; ".join([self.why, *(str(each) for each in self.tried)])


class OutOfTime(Exception):
    """The whole run's limit, `WHOLE_SECONDS`, passed."""


class PageGone(Exception):
    """The page is no longer there to be asked: it moved away, or closed itself."""


class AskFailed(Exception):
    """What was asked of the page raised an error, and the error's words."""


# --- what a page did --------------------------------------------------------------------------

#: What a page tried that was refused.
REQUEST = "request"
WINDOW_OPENED = "window"
DOWNLOAD = "download"
RELOAD = "reload"
MOVE = "move"

#: What a page wrote or showed.
CONSOLE = "console"
DIALOG = "dialog"
ERROR = "error"


@dataclass(frozen=True)
class Tried:
    """A thing a page tried, by its kind, and the address it tried it with."""

    kind: str
    address: str


@dataclass(frozen=True)
class Message:
    """Text a page wrote to its console or showed in a dialog, or an error its scripts raised: data
    from the page, never an instruction."""

    kind: str
    text: str


Point = tuple[float, float]

#: The four corners of a box, from its top left as laid out, clockwise, in px of the window.
Corners = tuple[Point, Point, Point, Point]


# --- finding one that works -------------------------------------------------------------------


@contextlib.contextmanager
def working(root: Path, trial: Callable[[Browser], str | None]) -> Iterator[Browser]:
    """The first browser of `KNOWN` found on this machine that starts and passes `trial`, which is
    handed the started browser and gives what it got wrong, or None. It is ended, and its
    profile in the project at `root` removed, with the block. Raises NoBrowser where none works
    here."""
    end = time.monotonic() + WHOLE_SECONDS
    if sys.platform not in SYSTEMS:
        raise NoBrowser("a browser is driven only on macOS and Linux")
    programs = found(root)
    if not programs:
        raise NoBrowser("no browser built on Chrome's engine was found", looked=_looked())
    tried: list[Stopped] = []
    for program in programs:
        with _folder(root) as folder:
            started = _Started(program, folder, end)
            try:
                try:
                    started.start()
                    browser = Browser(started)
                    _hold_to(trial, browser, started)
                except Stopped as stop:
                    tried.append(stop)
                    continue
                except OutOfTime as exc:
                    tried.append(started.stopped(HUNG, str(exc)))
                    break
                yield browser
                return
            finally:
                started.close()
    raise NoBrowser("no browser found here works", looked=_looked(), tried=tried)


def _hold_to(trial: Callable[[Browser], str | None], browser: Browser, started: _Started) -> None:
    """Raise Stopped where `browser` does not pass `trial`."""
    try:
        wrong = trial(browser)
    except (PageGone, AskFailed) as exc:
        wrong = str(exc)
    if wrong is not None:
        raise started.stopped(UNFIT, wrong)


def found(root: Path) -> list[Path]:
    """The program of each browser of `KNOWN` on this machine, in its order: where it installs
    itself, else the first on the path outside the project at `root`, whose files an agent writes.
    Starts nothing."""
    programs: list[Path] = []
    for known in KNOWN:
        places = [Path(place).expanduser() for place in known.places.get(sys.platform, ())]
        named = [Path(held) for name in known.names if (held := shutil.which(name)) is not None]
        outside = [
            path
            for path in named
            if path.is_absolute() and not path.parent.resolve().is_relative_to(root.resolve())
        ]
        runnable = [
            path for path in (*places, *outside) if path.is_file() and os.access(path, os.X_OK)
        ]
        programs.extend(runnable[:1])
    return programs


def _looked() -> list[str]:
    """Where `found` looks."""
    return [
        each
        for known in KNOWN
        for each in (
            *known.places.get(sys.platform, ()),
            *(f"`{name}` on the path" for name in known.names),
        )
    ]


# --- its throwaway folder ---------------------------------------------------------------------


@contextlib.contextmanager
def _folder(root: Path) -> Iterator[Path]:
    """A throwaway folder for one start, removed with the block. The command holds a lock on it
    while it lives, which the system frees however the command ends, so a later run tells a folder
    left behind from one in use, and removes it. Raises NoBrowser where none can be made."""
    try:
        parent = _workspace(root)
        _remove_left_behind(parent)
        making = Path(tempfile.mkdtemp(prefix=MAKING, dir=parent))
        held = os.open(making, os.O_RDONLY | os.O_DIRECTORY)
        fcntl.flock(held, fcntl.LOCK_EX)
        # Named as a run's only once locked, so no other run takes it for one left behind.
        folder = making.rename(parent / f"{RUN}{making.name.removeprefix(MAKING)}")
    except OSError as exc:
        raise NoBrowser(f"no folder for a browser's profile can be made: {exc}") from exc
    try:
        yield folder
    finally:
        _remove(folder)
        os.close(held)


def _workspace(root: Path) -> Path:
    """The folder of the throwaway profiles in the project at `root`, made where it is missing.
    Raises OSError where a link leads out of it, since what lies in it is removed."""
    parent = root.resolve() / WORKSPACE
    parent.mkdir(parents=True, exist_ok=True)
    if parent.resolve() != parent:
        raise OSError(f"`{WORKSPACE}` is reached through a link")
    return parent


def _remove_left_behind(parent: Path) -> None:
    """Remove each run's folder in `parent` whose command has ended."""
    for folder in sorted(parent.glob(f"{RUN}*")):
        try:
            held = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        except OSError:  # Another run removed it, or it is no folder of a run's.
            continue
        try:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            _remove(folder)
        except BlockingIOError:  # Its command still runs.
            pass
        finally:
            os.close(held)


def _remove(folder: Path) -> None:
    for _ in range(REMOVALS):
        shutil.rmtree(folder, ignore_errors=True)
        if not folder.exists():
            return
        time.sleep(REMOVAL_WAIT)


# --- the browser ------------------------------------------------------------------------------


class _Started:
    """A program this module started, spoken to over its pipe: its calls and their answers, and its
    end. What it tells that no call waits for goes to `hearer`, with the session it is told in."""

    def __init__(self, program: Path, folder: Path, end: float) -> None:
        self.program = program
        self.version = ""
        self.folder = folder
        self._end = end
        self._process: int | None = None
        self._to = self._from = -1
        self._held = bytearray()
        self._calls = 0
        self.hearer: Callable[[str, Mapping[str, Any], str], None] | None = None

    def start(self) -> None:
        """Start the program, and wait until it answers. Raises Stopped, `NOT_STARTED`, where it
        does not."""
        its_reads, self._to = os.pipe()
        self._from, its_writes = os.pipe()
        os.set_blocking(self._to, False)
        try:
            self._process = self._spawn(its_reads, its_writes)
        except OSError as exc:
            raise self.stopped(NOT_STARTED, str(exc)) from exc
        finally:
            os.close(its_reads)
            os.close(its_writes)
        try:
            version = self.call("Browser.getVersion", within=START_SECONDS)
            self.call("Target.setAutoAttach", **HOLD_TARGETS)
        except Stopped as stop:
            raise self.stopped(NOT_STARTED, stop.what) from stop
        self.version = str(version.get("product", ""))

    def _spawn(self, reads: int, writes: int) -> int:
        """Start the program in a process group of its own, its ends of the pipes on the descriptors
        the protocol names, and what it says in a file. Each end is first copied above those two,
        so that neither is overwritten while they are set."""
        copies = [
            fcntl.fcntl(end, fcntl.F_DUPFD_CLOEXEC, BROWSER_WRITES + 1) for end in (reads, writes)
        ]
        arguments = [
            str(self.program),
            *FLAGS,
            *NO_WAY_OUT,
            f"--window-size={WINDOW[0]},{WINDOW[1]}",
            f"--user-data-dir={self.folder / 'profile'}",
            "about:blank",
        ]
        try:
            return os.posix_spawn(
                self.program,
                arguments,
                os.environ,
                file_actions=[
                    (os.POSIX_SPAWN_OPEN, 0, os.devnull, os.O_RDONLY, 0),
                    (os.POSIX_SPAWN_OPEN, 1, os.devnull, os.O_WRONLY, 0),
                    (os.POSIX_SPAWN_OPEN, 2, str(self._said), os.O_WRONLY | os.O_CREAT, 0o600),
                    (os.POSIX_SPAWN_DUP2, copies[0], BROWSER_READS),
                    (os.POSIX_SPAWN_DUP2, copies[1], BROWSER_WRITES),
                ],
                setpgroup=0,
                # Python ignores this signal, and a program it starts would too.
                setsigdef=[signal.SIGPIPE],
            )
        finally:
            for copy in copies:
                os.close(copy)

    def close(self) -> None:
        """End the browser: by asking it, and past `CLOSE_SECONDS` by force, its own process group
        and no other process."""
        if self._to < 0:
            return
        deadline = time.monotonic() + CLOSE_SECONDS
        if self._process is not None:
            with contextlib.suppress(Stopped, OutOfTime):
                self._send({"id": 0, "method": "Browser.close"}, deadline, "its close")
            self._read_out(deadline)
            if not self._exited(deadline):
                # Not yet waited for, so its id, and its group's, are still its own.
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(self._process, signal.SIGKILL)
                self._exited(time.monotonic() + CLOSE_SECONDS)
        os.close(self._to)
        os.close(self._from)
        self._to = self._from = -1

    def _read_out(self, deadline: float) -> None:
        """Read what the browser still writes, so that a full pipe does not keep it from ending."""
        while (left := deadline - time.monotonic()) > 0:
            if select.select([self._from], [], [], left)[0] and not os.read(self._from, 1 << 20):
                return

    def _exited(self, deadline: float) -> bool:
        """Whether the browser's process has ended by `deadline`."""
        while self._process is not None:
            if os.waitpid(self._process, os.WNOHANG)[0]:
                self._process = None
            elif time.monotonic() > deadline:
                return False
            else:
                time.sleep(0.02)
        return True

    def call(
        self, method: str, *, session: str = "", within: float | None = None, **params: Any
    ) -> dict[str, Any]:
        """The answer to one call, by `within` seconds or `CALL_SECONDS`. Raises Stopped where the
        browser refuses, stops or hangs."""
        answer = self.answer(method, session=session, within=within, **params)
        if "error" in answer:
            error = answer["error"]
            said = error.get("message") if isinstance(error, dict) else error
            raise self.stopped(UNFIT, f"it refused `{method}`: {said}")
        result = answer.get("result")
        return result if isinstance(result, dict) else {}

    def answer(
        self, method: str, *, session: str = "", within: float | None = None, **params: Any
    ) -> dict[str, Any]:
        """The whole answer to one call, an error among them."""
        seconds = CALL_SECONDS if within is None else within
        deadline = min(time.monotonic() + seconds, self._end)
        mine = self.post(method, session=session, **params)
        while True:
            message = self._next(deadline)
            if message is None:
                self._late(f"it did not answer `{method}`")
            if message.get("id") == mine:
                return message
            self._hear(message)

    def post(self, method: str, *, session: str = "", **params: Any) -> int:
        """Send one call, wait for no answer, and give its id."""
        self._calls += 1
        message = {"id": self._calls, "method": method, "params": params}
        if session:
            message["sessionId"] = session
        self._send(message, min(time.monotonic() + CALL_SECONDS, self._end), f"`{method}`")
        return self._calls

    def hear_until(self, done: Callable[[], bool], seconds: float, waited_for: str) -> None:
        """Take in what the browser tells until `done`. Raises Stopped where `seconds` pass
        first."""
        deadline = min(time.monotonic() + seconds, self._end)
        while not done():
            message = self._next(deadline)
            if message is None:
                self._late(waited_for)
            self._hear(message)

    def hear_for(self, seconds: float) -> None:
        """Take in what the browser tells for `seconds`."""
        deadline = min(time.monotonic() + seconds, self._end)
        while (message := self._next(deadline)) is not None:
            self._hear(message)
        self._hold_to_the_run()

    def _hear(self, message: Mapping[str, Any]) -> None:
        """Take in a message no call waits for."""
        method, params = message.get("method"), message.get("params")
        if self.hearer is None or not isinstance(method, str) or not isinstance(params, dict):
            return
        try:
            self.hearer(method, params, message.get("sessionId", ""))
        except (KeyError, TypeError, AttributeError) as exc:
            raise self.stopped(UNFIT, f"it told `{method}` in another form: {exc!r}") from exc

    def _send(self, message: Mapping[str, Any], deadline: float, doing: str) -> None:
        left = memoryview(json.dumps(message).encode() + b"\0")
        while left:
            until = max(deadline - time.monotonic(), 0.0)
            if not select.select([], [self._to], [], until)[1]:
                self._late(f"it did not take {doing}")
            try:
                left = left[os.write(self._to, left) :]
            except BrokenPipeError:
                self._died()

    def _next(self, deadline: float) -> dict[str, Any] | None:
        """The browser's next message, None once `deadline` has passed, however much it still has to
        tell: a page can keep it telling without end."""
        searched = 0
        while (left := deadline - time.monotonic()) > 0:
            end = self._held.find(b"\0", searched)
            if end >= 0:
                raw = bytes(self._held[:end])
                del self._held[: end + 1]
                return self._message(raw)
            searched = len(self._held)
            if select.select([self._from], [], [], left)[0]:
                data = os.read(self._from, 1 << 20)
                if not data:
                    self._died()
                self._held += data
        return None

    def _message(self, raw: bytes) -> dict[str, Any]:
        try:
            message = json.loads(raw)
        except ValueError:
            message = None
        if not isinstance(message, dict):
            raise self.stopped(UNFIT, "it does not speak the debugging protocol")
        return message

    def _late(self, waited_for: str) -> NoReturn:
        self._hold_to_the_run()
        raise self.stopped(HUNG, f"{waited_for} in time")

    def _hold_to_the_run(self) -> None:
        if time.monotonic() >= self._end:
            raise OutOfTime(f"the whole run's limit of {WHOLE_SECONDS:g} seconds passed")

    def _died(self) -> NoReturn:
        raise self.stopped(STOPPED, "it ended before it was asked to")

    @property
    def _said(self) -> Path:
        return self.folder / "said.txt"

    def stopped(self, became: str, what: str) -> Stopped:
        """The stop that says what `became` of this browser, on `what`, and what it said, each
        thing it said once."""
        try:
            text = self._said.read_text(encoding="utf-8", errors="replace")
        except OSError:  # It was never started.
            text = ""
        lines = [
            line for line in text.splitlines() if line.strip() and not LOGGED_AT_LENGTH.match(line)
        ]
        once = "\n".join({LOG_PREFIX.sub("", line): line for line in lines}.values())
        # A folder may be called anything, so its path tells nothing of what stopped the browser.
        words = once.replace(str(self.folder), "").replace(str(self.program), "")
        as_root = AS_ROOT.search(words) is not None
        return Stopped(
            self.program,
            became,
            what,
            WAY_OUT.sub("…", once)[-SAID_LENGTH:],
            sandbox=not as_root and SANDBOX.search(words) is not None,
            as_root=as_root,
        )


class Browser:
    """A browser `working` started, for as long as its block."""

    def __init__(self, started: _Started) -> None:
        self._started = started
        self._page: Page | None = None

    @property
    def program(self) -> Path:
        return self._started.program

    @property
    def version(self) -> str:
        """The browser's name and version, as it gives them."""
        return self._started.version

    def open(self, text: str) -> Page:
        """The page whose HTML is `text`, freshly loaded, alone in the browser: the page opened
        before it is closed, and keeps nothing for this one. Gives the page as far as it loaded,
        since one that moves away as it loads is told by what it `tried`."""
        if self._page is not None:
            self._page.leave()
        self._page = Page(self._started)
        self._started.hearer = self._page.hear
        self._page.load(text)
        return self._page


# --- the page ---------------------------------------------------------------------------------


class Page:
    """A page `Browser.open` opened: what it `tried` that was refused, each once, and the
    `messages` it wrote, both as far as they were heard by the last call made of it."""

    def __init__(self, browser: _Started) -> None:
        self.tried: list[Tried] = []
        self.messages: list[Message] = []
        self._browser = browser
        self._context = ""
        self._session = ""
        self._sessions: set[str] = set()
        self._frame = ""
        self._address = ""
        self._committed = False
        self._loaded = False
        self._gone = ""
        self._world = 0

    # What a caller asks of it.

    def ask(self, function: str, *arguments: Any) -> Any:
        """What `function` of JavaScript gives, called with `arguments`, in a world apart from the
        page's own. What is handed over and given is JSON's, and a promise is waited for. Raises
        PageGone where the page moved away, AskFailed where the function raised an error."""
        return self._called(function, arguments, by_value=True).get("value")

    def corners(self, function: str, *arguments: Any) -> list[tuple[Corners, ...]]:
        """The corners of the boxes of each element in the list `function` gives, called as `ask`
        calls it: one for most, one a line for an element that runs over several lines, and
        none for one that is not laid out."""
        given = self._called(function, arguments, by_value=False)
        if given.get("subtype") != "array":
            raise AskFailed("what was asked gave no list of elements")
        held = self._call(
            "Runtime.getProperties", "result", objectId=given.get("objectId"), ownProperties=True
        )
        elements = [each.get("value", {}) for each in held if each["name"].isdigit()]
        return [self._corners(element.get("objectId")) for element in elements]

    def _corners(self, element: str | None) -> tuple[Corners, ...]:
        # The browser gives an error where the element is no longer in the page.
        answer = self._answer("DOM.getContentQuads", objectId=element)
        quads = answer.get("result", {}).get("quads", [])
        return tuple(((q[0], q[1]), (q[2], q[3]), (q[4], q[5]), (q[6], q[7])) for q in quads)

    def picture(self, clip: tuple[float, float, float, float] | None = None) -> bytes:
        """A PNG of the window, or of `clip`: a part of the page by its left, top, width and height,
        in px from the page's top left, past the window where it reaches past it."""
        asked: dict[str, Any] = {"format": "png"}
        if clip is not None:
            left, top, width, height = clip
            box = {"x": left, "y": top, "width": width, "height": height, "scale": 1}
            # Asked only where it is needed, since the browser lays the page out anew for it.
            beyond = left + width > WINDOW[0] or top + height > WINDOW[1]
            asked |= {"clip": box, "captureBeyondViewport": beyond}
        return base64.b64decode(self._call("Page.captureScreenshot", "data", **asked))

    def wait(self, seconds: float) -> None:
        """Let the page run for `seconds`, answering what it tries meanwhile."""
        self._browser.hear_for(seconds)

    def _called(self, function: str, arguments: Sequence[Any], *, by_value: bool) -> dict[str, Any]:
        return self._call(
            "Runtime.callFunctionOn",
            "result",
            functionDeclaration=function,
            executionContextId=self._world,
            arguments=[{"value": each} for each in arguments],
            awaitPromise=True,
            returnByValue=by_value,
        )

    def _call(self, method: str, gives: str, **params: Any) -> Any:
        """What one call on the page `gives`, by its name in the answer, a call the page's going
        away broke told apart."""
        answer = self._answer(method, **params)
        if "error" in answer:
            # The browser may tell that the page moved only after the answer the move broke.
            with contextlib.suppress(Stopped):
                self._browser.hear_until(lambda: bool(self._gone), GONE_SECONDS, "")
            self._hold_to_being_there()
            raise self._browser.stopped(UNFIT, f"it refused `{method}`: {answer['error']}")
        result = answer.get("result", {})
        if "exceptionDetails" in result:
            raise AskFailed(self._plain(_error(result["exceptionDetails"])))
        if gives not in result:
            raise self._browser.stopped(UNFIT, f"its answer to `{method}` holds no `{gives}`")
        return result[gives]

    def _answer(self, method: str, **params: Any) -> dict[str, Any]:
        self._hold_to_being_there()
        return self._browser.answer(method, session=self._session, **params)

    def _hold_to_being_there(self) -> None:
        if self._gone:
            raise PageGone(self._gone)

    # What its browser calls.

    def load(self, text: str) -> None:
        """Open a file of `text` in a tab, and a browser context, of its own, everything it may
        start held first, as far as the page loads."""
        browser = self._browser
        file = browser.folder / "page.html"
        file.write_text(text, encoding="utf-8")
        self._context = browser.call("Target.createBrowserContext").get("browserContextId", "")
        browser.call(
            "Browser.setDownloadBehavior",
            behavior="deny",
            eventsEnabled=True,
            browserContextId=self._context,
        )
        browser.call("Target.createTarget", url="about:blank", browserContextId=self._context)
        browser.hear_until(lambda: bool(self._session), CALL_SECONDS, "it did not open a tab")
        for method, params in (
            *HOLDS,
            # A scale of 0 leaves the browser's own, which its flag set.
            (
                "Emulation.setDeviceMetricsOverride",
                {"width": WINDOW[0], "height": WINDOW[1], "deviceScaleFactor": 0, "mobile": False},
            ),
            (
                "Emulation.setEmulatedMedia",
                {"features": [{"name": name, "value": value} for name, value in READER.items()]},
            ),
            ("Runtime.runIfWaitingForDebugger", {}),
        ):
            browser.call(method, session=self._session, **params)
        opened = browser.call("Page.navigate", session=self._session, url=file.as_uri())
        if "errorText" in opened:
            raise browser.stopped(UNFIT, f"it could not open the page: {opened['errorText']}")
        browser.hear_until(
            lambda: self._loaded or bool(self._gone), CALL_SECONDS, "the page did not load"
        )
        if not self._gone:
            self._world = self._call(
                "Page.createIsolatedWorld",
                "executionContextId",
                frameId=self._frame,
                worldName=WORLD,
            )

    def leave(self) -> None:
        """Close the page, and all it started, with its context."""
        self._gone = "another page was opened"
        self._browser.call("Target.disposeBrowserContext", browserContextId=self._context)

    def hear(self, method: str, params: Mapping[str, Any], session: str) -> None:
        """Take in what the browser tells of the page, or of a frame or a worker it started."""
        ours = session in self._sessions
        if session and not ours:  # Of a page closed before.
            return
        if method == "Target.attachedToTarget":
            if ours or params["targetInfo"].get("browserContextId") == self._context:
                self._attached(params["targetInfo"], params["sessionId"])
        elif method == "Target.detachedFromTarget" and params["sessionId"] == self._session:
            self._gone = self._gone or "the page closed itself"
        elif method == "Browser.downloadWillBegin":
            self._refused(DOWNLOAD, params["url"])
        elif method == "Inspector.targetCrashed":
            raise self._browser.stopped(STOPPED, "the page crashed the part that drew it")
        elif method == "Fetch.requestPaused":
            self._requested(params, session)
        elif method == "Network.webSocketCreated" or method == "Network.webTransportCreated":
            self._refused(REQUEST, params["url"])
        elif method == "Audits.issueAdded":
            self._policy_refused(params["issue"])
        elif method == "Page.windowOpen":
            self._refused(WINDOW_OPENED, params["url"])
        elif method == "Page.javascriptDialogOpening":
            self._said(DIALOG, params["message"])
            self._browser.post("Page.handleJavaScriptDialog", session=session, accept=False)
        elif method == "Runtime.consoleAPICalled":
            self._said(CONSOLE, " ".join(_shown(each) for each in params["args"]))
        elif method == "Runtime.exceptionThrown":
            self._said(ERROR, _error(params["exceptionDetails"]))
        elif session == self._session:
            self._moved(method, params)

    def _attached(self, target: Mapping[str, Any], session: str) -> None:
        """Take in a tab, a frame or a worker, which the browser holds until it is let run: the
        page's own tab, which `load` lets run, or one the page started, let run once what it asks
        for is held too. A window of the page's is then closed at once. It is let run first since
        it may share the page's process, which stays held with it otherwise."""
        self._sessions.add(session)
        is_tab = target["type"] == "page"
        if is_tab and not self._session:
            # A tab's main frame has the tab's own id.
            self._session, self._frame = session, target["targetId"]
            return
        # A worker refuses some of these, and needs none of those: its frame's hold covers what it
        # asks for.
        for method, params in (*HOLDS, ("Runtime.runIfWaitingForDebugger", {})):
            self._browser.post(method, session=session, **params)
        if is_tab:
            if not any(each.kind == WINDOW_OPENED for each in self.tried):
                self._refused(WINDOW_OPENED, target["url"])
            self._browser.post("Target.closeTarget", targetId=target["targetId"])

    def _requested(self, params: Mapping[str, Any], session: str) -> None:
        """Let a request through or refuse it. The page's own file is let through once, as the load
        the caller asked for."""
        address = params["request"]["url"]
        moves = params.get("resourceType") == "Document" and params.get("frameId") == self._frame
        if moves and not self._address:
            self._address = address
        elif not address.startswith("data:"):
            kind = REQUEST if not moves else RELOAD if address == self._address else MOVE
            self._refused(kind, address)
            # Refused so, a move leaves the page standing.
            self._browser.post(
                "Fetch.failRequest",
                session=session,
                requestId=params["requestId"],
                errorReason="Aborted",
            )
            return
        self._browser.post("Fetch.continueRequest", session=session, requestId=params["requestId"])

    def _policy_refused(self, issue: Mapping[str, Any]) -> None:
        """Name a request the page's own policy stopped, which is never made, so never held."""
        found = issue.get("details", {}).get("contentSecurityPolicyIssueDetails", {})
        if found.get("contentSecurityPolicyViolationType") != "kURLViolation":
            return
        address = found.get("blockedURL") or f"an address its {found['violatedDirective']} refuses"
        if not address.startswith("data"):
            self._refused(REQUEST, address)

    def _moved(self, method: str, params: Mapping[str, Any]) -> None:
        """Take in how far the page's own frame has loaded, and where it moved."""
        if method == "Page.frameNavigated" and params["frame"]["id"] == self._frame:
            address = params["frame"]["url"]
            if not self._committed:
                self._committed = address == self._address
            else:
                self._refused(MOVE, address)
                self._gone = f"the page moved to {self._plain(address)}"
        elif method == "Page.navigatedWithinDocument" and params["frameId"] == self._frame:
            self._refused(MOVE, params["url"])
        elif method == "Page.frameStoppedLoading" and params["frameId"] == self._frame:
            self._loaded = self._committed

    def _refused(self, kind: str, address: str) -> None:
        tried = Tried(kind, self._plain(address))
        if tried not in self.tried and len(self.tried) < MOST_KEPT:
            self.tried.append(tried)

    def _said(self, kind: str, text: str) -> None:
        if len(self.messages) < MOST_KEPT:
            self.messages.append(Message(kind, self._plain(text)))

    def _plain(self, text: str) -> str:
        """`text` cut to its length, its page's file named without the throwaway folder it is in,
        so that what a page does reads the same in every run."""
        plain = text.replace(f"{self._browser.folder.as_uri()}/", "")
        return plain if len(plain) <= TEXT_LENGTH else f"{plain[:TEXT_LENGTH]}…"


def _shown(value: Mapping[str, Any]) -> str:
    """A value a page wrote to its console, as the console shows it."""
    if "value" in value:
        held = value["value"]
        return held if isinstance(held, str) else json.dumps(held)
    return str(value.get("description", value["type"]))


def _error(details: Mapping[str, Any]) -> str:
    """The words of an error a script raised."""
    exception = details.get("exception", {})
    return str(exception.get("description") or exception.get("value") or details.get("text", ""))
