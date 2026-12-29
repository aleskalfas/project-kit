"""product-development's browser (`_lib/browser.py`, DEC-009 points 1, 2, 3, 7 and 8): which one it
finds, how it starts, bounds and ends one, how it tells what stopped one apart, and what a page
opened in it may reach.

A small program stands in for a browser where the start, the limits and the end are held
(`product_development_browser`), so those tests need none. What only a browser can show is held
against planted pages in a real one. Those tests skip where none is found, or where a sandbox stops
the one found, and say which; on the project's pipeline, which has one, they fail instead."""

from __future__ import annotations

import contextlib
import os
import socket
import struct
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.product_development_browser import VERSION, called, logged, stand_in
from tests.product_development_library import load_named

browser, browser_folder = load_named("browser", "browser_folder")

PAGE = "<!doctype html><title>a page</title><p id='words'>Some words</p>"


def passes(_: Any) -> None:
    """A trial every browser that starts passes."""


def known(name: str, program: Path) -> Any:
    """A browser of the module's list that installs itself at `program` on this system."""
    return browser.Known(name, {sys.platform: (str(program),)}, ())


@pytest.fixture
def listed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Callable[..., list[Path]]:
    """Makes the module's list the stand-ins of the plans it is given, in their order."""

    def make(*plans: dict[str, Any]) -> list[Path]:
        programs = [
            stand_in(tmp_path / f"stand-in-{index}", **plan) for index, plan in enumerate(plans)
        ]
        monkeypatch.setattr(browser, "KNOWN", tuple(known(str(each), each) for each in programs))
        return programs

    return make


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """The root of a project."""
    project = tmp_path / "project"
    project.mkdir()
    return project


def profiles(root: Path) -> list[Path]:
    """What the module's folder in the agent workspace holds."""
    folder = root / browser_folder.WORKSPACE
    return list(folder.iterdir()) if folder.exists() else []


def none_works(root: Path, trial: Callable[[Any], str | None] = passes) -> Any:
    """The NoBrowser that `working` raises."""
    with pytest.raises(browser.NoBrowser) as none, browser.working(root, trial):
        pass
    return none.value


def ended(process: int) -> bool:
    """Whether `process` is gone, as far as a moment's wait shows."""
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        try:
            os.kill(process, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.05)
    return False


# --- which browser ----------------------------------------------------------------------------


def test_the_first_browser_of_the_list_that_works_is_used(listed: Any, root: Path) -> None:
    does_not_start, misreads, works, not_reached = listed({"exit": 1}, {}, {}, {})

    def trial(started: Any) -> str | None:
        return "it misread the page" if started.program == misreads else None

    with browser.working(root, trial) as started:
        assert (started.program, started.version) == (works, VERSION)
        assert started.open(PAGE).ask("() => 'asked'") == "an answer"
    assert logged(does_not_start) and logged(misreads)
    assert not logged(not_reached)


def test_where_none_works_each_is_told_with_what_became_of_it(listed: Any, root: Path) -> None:
    dies = {"fault": {"method": "Target.createTarget", "kind": "die"}}
    listed({"exit": 1, "says": "out of order"}, {}, dies)
    none = none_works(root, lambda started: started.open(PAGE) and "it misread the page")
    became = [browser.NOT_STARTED, browser.UNFIT, browser.STOPPED]
    assert [each.became for each in none.tried] == became
    assert "out of order" in str(none) and "it misread the page" in str(none)


@pytest.mark.parametrize("error", ["PageGone", "AskFailed"])
def test_a_trial_that_cannot_be_ended_is_not_passed(listed: Any, root: Path, error: str) -> None:
    listed({})

    def fails(_: Any) -> None:
        raise getattr(browser, error)("no such thing")

    [stop] = none_works(root, fails).tried
    assert (stop.became, stop.what) == (browser.UNFIT, "no such thing")


def test_where_none_is_found_it_says_where_it_looked(
    monkeypatch: pytest.MonkeyPatch, root: Path, tmp_path: Path
) -> None:
    missing = browser.Known("Missing", {sys.platform: (str(tmp_path / "none"),)}, ("no-such-one",))
    monkeypatch.setattr(browser, "KNOWN", (missing,))
    none = none_works(root)
    assert none.tried == ()
    assert none.looked == (str(tmp_path / "none"), "`no-such-one` on the path")


def test_a_browser_is_found_where_it_installs_itself_before_the_path(
    monkeypatch: pytest.MonkeyPatch, root: Path, tmp_path: Path
) -> None:
    installed = stand_in(tmp_path / "installed")
    on_path = stand_in(tmp_path / "bin")
    monkeypatch.setenv("PATH", str(on_path.parent))
    both = browser.Known("Both", {sys.platform: (str(installed),)}, ("browser",))
    path_alone = browser.Known("On the path", {}, ("browser",))
    monkeypatch.setattr(browser, "KNOWN", (both, path_alone))
    assert browser.found(root) == [installed, on_path]


def test_a_program_inside_the_project_is_never_taken_for_a_browser(
    monkeypatch: pytest.MonkeyPatch, root: Path
) -> None:
    planted = stand_in(root / "bin")
    monkeypatch.setenv("PATH", str(planted.parent))
    monkeypatch.setattr(browser, "KNOWN", (browser.Known("On the path", {}, ("browser",)),))
    assert browser.found(root) == []


def test_another_system_has_none_that_works(
    monkeypatch: pytest.MonkeyPatch, listed: Any, root: Path
) -> None:
    [program] = listed({})
    monkeypatch.setattr(sys, "platform", "win32")
    assert "macOS and Linux" in str(none_works(root))
    assert not logged(program)


# --- how it is started ------------------------------------------------------------------------

#: Words of flags that turn off or weaken a browser's own sandbox, merge its processes into one, or
#: let a page read past its own file.
UNSAFE = ("sandbox", "zygote", "single-process", "in-process", "unsafe", "security", "file-access")


def test_it_starts_over_a_pipe_in_a_group_of_its_own_with_its_sandbox_on(
    listed: Any, root: Path
) -> None:
    [program] = listed({})
    with browser.working(root, passes):
        assert logged(program)
        first = logged(program)[0]
        assert first["group"] == first["process"] != os.getpgrp()
    flags = first["flags"]
    assert "--remote-debugging-pipe" in flags and "--headless" in flags
    assert set(browser.NO_WAY_OUT) <= set(flags)
    assert not [flag for flag in flags if "--remote-debugging-port" in flag]
    assert not [flag for flag in flags for word in UNSAFE if word in flag.split("=")[0]]
    [profile] = [flag.split("=", 1)[1] for flag in flags if flag.startswith("--user-data-dir=")]
    assert (root / browser_folder.WORKSPACE).resolve() in Path(profile).parents


def test_it_is_given_none_of_what_else_the_commands_environment_holds(
    monkeypatch: pytest.MonkeyPatch, listed: Any, root: Path
) -> None:
    monkeypatch.setenv("REGISTRY_TOKEN", "held by the command alone")
    [program] = listed({})
    with browser.working(root, passes):
        pass
    given = set(logged(program)[0]["environment"])
    assert "HOME" in given and "REGISTRY_TOKEN" not in given


# --- its limits -------------------------------------------------------------------------------


@pytest.fixture
def tight(monkeypatch: pytest.MonkeyPatch) -> None:
    """Limits a test can wait out."""
    monkeypatch.setattr(browser, "CALL_SECONDS", 2.0)
    monkeypatch.setattr(browser, "CLOSE_SECONDS", 1.0)


@pytest.mark.usefixtures("tight")
def test_a_browser_that_does_not_answer_its_start_did_not_start(
    monkeypatch: pytest.MonkeyPatch, listed: Any, root: Path
) -> None:
    monkeypatch.setattr(browser, "START_SECONDS", 1.0)
    listed({"fault": {"method": "Browser.getVersion", "kind": "hang"}})
    [stop] = none_works(root).tried
    assert stop.became == browser.NOT_STARTED


def stopped_on_the_page(root: Path, error: type[Exception]) -> Any:
    """What stops a browser that passed its trial, as a page is opened in it and asked."""
    with pytest.raises(error) as stop, browser.working(root, passes) as started:
        started.open(PAGE).ask("() => 1")
    return stop.value


@pytest.mark.usefixtures("tight")
@pytest.mark.parametrize("kind", ["hang", "flood"])
def test_a_browser_that_hangs_on_the_page_is_ended_with_all_it_started_and_nothing_else(
    listed: Any, root: Path, kind: str
) -> None:
    [program] = listed({"fault": {"method": "Runtime.callFunctionOn", "kind": kind}})
    bystander = subprocess.Popen(["/bin/sleep", "60"], start_new_session=True)
    try:
        assert stopped_on_the_page(root, browser.Stopped).became == browser.HUNG
        assert bystander.poll() is None
    finally:
        bystander.kill()
        bystander.wait()
    log = logged(program)
    started = [log[0]["process"], *(each["helper"] for each in log if "helper" in each)]
    assert len(started) == (2 if kind == "hang" else 1)
    assert all(ended(process) for process in started)
    assert profiles(root) == []


@pytest.mark.usefixtures("tight")
def test_a_browser_that_ignores_its_close_is_ended(listed: Any, root: Path) -> None:
    [program] = listed({"ignores_close": True})
    with browser.working(root, passes):
        pass
    assert called(program, "Browser.close")
    assert ended(logged(program)[0]["process"])


@pytest.mark.usefixtures("tight")
def test_past_the_whole_runs_limit_the_page_is_given_up(listed: Any, root: Path) -> None:
    listed({})
    with browser.working(root, passes) as started:
        page = started.open(PAGE)
        # As though the rest of the run had passed, however long its start took here.
        started._started._end = time.monotonic() + 0.5
        with pytest.raises(browser.OutOfTime):
            page.wait(browser.WHOLE_SECONDS)
        with pytest.raises(browser.OutOfTime):
            page.ask("() => 1")


def test_past_the_whole_runs_limit_in_the_trial_no_browser_works(
    monkeypatch: pytest.MonkeyPatch, listed: Any, root: Path
) -> None:
    monkeypatch.setattr(browser, "WHOLE_SECONDS", 3.0)
    monkeypatch.setattr(browser, "CLOSE_SECONDS", 1.0)
    _, second = listed({"fault": {"method": "Browser.getVersion", "kind": "hang"}}, {})
    [stop] = none_works(root).tried
    assert stop.became == browser.HUNG
    assert not logged(second)


# --- what stopped it --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("kind", "became"),
    [("die", "STOPPED"), ("garbage", "UNFIT"), ("refuse", "UNFIT"), ("empty", "UNFIT")],
)
def test_a_browser_that_stops_on_the_page_says_so_in_its_own_words(
    listed: Any, root: Path, kind: str, became: str
) -> None:
    says = "a fault of its own\n"
    [program] = listed({"says": says, "fault": {"method": "Runtime.callFunctionOn", "kind": kind}})
    stop = stopped_on_the_page(root, browser.Stopped)
    assert (stop.became, stop.program) == (getattr(browser, became), program)
    assert "a fault of its own" in str(stop)
    assert not stop.sandbox and not stop.as_root
    assert profiles(root) == []


def test_a_page_that_crashes_its_part_of_the_browser_stops_it(listed: Any, root: Path) -> None:
    listed({"events": [["Inspector.targetCrashed", {}, True]]})
    assert stopped_on_the_page(root, browser.Stopped).became == browser.STOPPED


#: What a sandbox's stop has made browsers say: one around it, its own on a Mac, and its own on
#: Linux where it finds none it can use, which names a flag that turns it off.
SANDBOX_WORDS = (
    "[1:2:ERROR:process_singleton_posix.cc(341)] Failed to bind() "
    "/var/folders/T/com.google.Chrome.tT/SingletonSocket: Operation not permitted (1)",
    "sandbox initialization failed: Operation not permitted",
    "[1:2:FATAL:zygote_host_impl_linux.cc(132)] No usable sandbox! If you want to live dangerously "
    "and need an immediate workaround, you can try using --no-sandbox.",
)
ROOT_WORDS = (
    "[1:2:ERROR:zygote_host_impl_linux.cc(90)] Running as root without --no-sandbox is not "
    "supported. See https://crbug.com/638180."
)


@pytest.mark.parametrize("words", [*SANDBOX_WORDS, ROOT_WORDS])
def test_a_sandbox_that_stopped_it_is_told_apart_and_no_way_out_of_it_is_named(
    listed: Any, root: Path, words: str
) -> None:
    listed({"exit": 1, "says": words})
    [stop] = none_works(root).tried
    assert stop.became == browser.NOT_STARTED
    assert (stop.sandbox, stop.as_root) == (words != ROOT_WORDS, words == ROOT_WORDS)
    assert stop.said
    assert "--no-sandbox" not in str(stop)


def test_a_sandbox_that_stops_it_on_the_page_is_told_too(listed: Any, root: Path) -> None:
    fault = {"method": "Page.navigate", "kind": "die", "says": SANDBOX_WORDS[1]}
    listed({"fault": fault})
    stop = stopped_on_the_page(root, browser.Stopped)
    assert (stop.became, stop.sandbox) == (browser.STOPPED, True)


@pytest.mark.parametrize(
    "words",
    [
        # What the updater a browser starts says in a run that ends well.
        "[1:2:VERBOSE1:chrome/updater/event_history.cc:176] Failed to set permissions on "
        "/Library/updater_history.jsonl: Operation not permitted (1)",
        "[1:2:ERROR:chrome/a.cc:1] Failed to open {profile}",
    ],
)
def test_other_words_of_a_browser_that_stopped_name_no_sandbox(
    listed: Any, tmp_path: Path, words: str
) -> None:
    root = tmp_path / "my-sandbox"
    root.mkdir()
    listed({"exit": 1, "says": words})
    [stop] = none_works(root).tried
    assert not stop.sandbox


# --- its throwaway folder ---------------------------------------------------------------------


def test_a_folder_a_cut_off_command_left_is_removed_and_one_in_use_is_kept(
    listed: Any, root: Path
) -> None:
    listed({})
    with browser.working(root, passes):
        assert len(profiles(root)) == 1
        [in_use] = profiles(root)
        left = in_use.with_name(f"{browser_folder.RUN}left")
        (left / "profile").mkdir(parents=True)
        with browser.working(root, passes):
            assert not left.exists()
            assert in_use.exists() and len(profiles(root)) == 2
        assert profiles(root) == [in_use]
    assert profiles(root) == []


def test_the_folder_of_a_killed_command_is_free_for_a_later_run(listed: Any, root: Path) -> None:
    """The lock that keeps a folder is the system's, so it goes however its command ends."""
    listed({})
    folder = root / browser_folder.WORKSPACE / f"{browser_folder.RUN}killed"
    folder.mkdir(parents=True)
    holds = (
        "import fcntl, os, sys, time\n"
        "fcntl.flock(os.open(sys.argv[1], os.O_RDONLY), fcntl.LOCK_EX)\n"
        "print('held', flush=True)\ntime.sleep(60)\n"
    )
    with subprocess.Popen(
        [sys.executable, "-c", holds, str(folder)], stdout=subprocess.PIPE, text=True
    ) as command:
        assert command.stdout is not None and command.stdout.readline() == "held\n"
        with browser.working(root, passes):
            assert folder.exists()
        command.kill()
    with browser.working(root, passes):
        assert not folder.exists()


@pytest.mark.parametrize("step", ["fcntl.flock", "pathlib.Path.rename"])
def test_a_folder_that_cannot_be_made_whole_is_not_left(
    monkeypatch: pytest.MonkeyPatch, listed: Any, root: Path, step: str
) -> None:
    [program] = listed({})

    def fails(*_: Any) -> None:
        raise OSError("no locks here")

    monkeypatch.setattr(step, fails)
    assert "no locks here" in str(none_works(root))
    assert profiles(root) == [] and not logged(program)


def test_a_folder_a_command_was_cut_off_making_is_removed_once_it_is_old(
    listed: Any, root: Path
) -> None:
    listed({})
    old, new = (
        root / browser_folder.WORKSPACE / f"{browser_folder.MAKING}{name}"
        for name in ("old", "new")
    )
    for folder in (old, new):
        folder.mkdir(parents=True)
    then = time.time() - 2 * browser_folder.MAKING_SECONDS
    os.utime(old, (then, then))
    with browser.working(root, passes):
        assert new.exists() and not old.exists()


def test_nothing_is_kept_or_removed_through_a_link(listed: Any, root: Path, tmp_path: Path) -> None:
    [program] = listed({})
    elsewhere = tmp_path / "elsewhere"
    kept = elsewhere / Path(browser_folder.WORKSPACE).relative_to(".agent-workspace") / "run-kept"
    kept.mkdir(parents=True)
    (root / ".agent-workspace").symlink_to(elsewhere)
    assert "link" in str(none_works(root))
    assert kept.exists() and not logged(program)


# --- what a page does -------------------------------------------------------------------------


def a_window(session: str, **more: str) -> list[Any]:
    """What the browser tells of a window the page started, `more` of it among it."""
    window = {
        "targetId": session,
        "type": "page",
        "url": "",
        "browserContextId": "context",
        **more,
    }
    told = {"sessionId": session, "targetInfo": window, "waitingForDebugger": True}
    return ["Target.attachedToTarget", told, False]


def test_a_window_that_opens_is_closed_and_a_dialog_is_closed_unanswered(
    listed: Any, root: Path
) -> None:
    dialog = {"type": "confirm", "message": "Run this command?"}
    [program] = listed(
        {"events": [a_window("new"), ["Page.javascriptDialogOpening", dialog, True]]}
    )
    with browser.working(root, passes) as started:
        page = started.open(PAGE)
        page.ask("() => 1")
        assert page.tried == [browser.Tried(browser.WINDOW_OPENED, "")]
        assert page.messages == [browser.Message(browser.DIALOG, "Run this command?")]
    assert called(program, "Target.closeTarget") == [{"targetId": "new"}]
    assert called(program, "Page.handleJavaScriptDialog") == [{"accept": False}]


def test_each_window_is_named_once_however_the_browser_tells_of_it(listed: Any, root: Path) -> None:
    """One a script or a link opens is told twice, and one a key held on a click opens once."""

    def opened(address: str) -> list[Any]:
        return ["Page.windowOpen", {"url": address}, True]

    first, second = "https://example.invalid/a", "https://example.invalid/b"
    listed(
        {
            "events": [
                a_window("told before its address", openerId="tab"),
                opened(first),
                opened(second),
                a_window("told after its address", openerId="tab"),
                a_window("told alone"),
            ]
        }
    )
    with browser.working(root, passes) as started:
        page = started.open(PAGE)
        page.ask("() => 1")
        assert [each.address for each in page.tried] == [first, second, ""]


def test_a_policy_report_that_lacks_a_field_is_named_as_far_as_it_tells(
    listed: Any, root: Path
) -> None:
    told = {"contentSecurityPolicyViolationType": "kURLViolation"}
    issue = {"issue": {"details": {"contentSecurityPolicyIssueDetails": told}}}
    listed({"events": [["Audits.issueAdded", issue, True]]})
    with browser.working(root, passes) as started:
        page = started.open(PAGE)
        page.ask("() => 1")
        assert [each.kind for each in page.tried] == [browser.REQUEST]


def test_a_box_that_cannot_be_measured_is_never_taken_for_one_not_laid_out(
    listed: Any, root: Path
) -> None:
    boxes = {"result": {"type": "object", "subtype": "array", "objectId": "boxes"}}
    held = {"result": [{"name": "0", "value": {"objectId": "a box"}}]}
    answers = {"Runtime.callFunctionOn": boxes, "Runtime.getProperties": held}
    refuses = {"method": "DOM.getContentQuads", "kind": "refuse"}
    listed({"answers": answers, "fault": refuses})
    with (
        pytest.raises(browser.Stopped, match=r"DOM\.getContentQuads"),
        browser.working(root, passes) as started,
    ):
        started.open(PAGE).corners("() => document.querySelectorAll('p')")


def test_a_page_that_moves_as_it_is_pictured_is_gone_and_no_hang(listed: Any, root: Path) -> None:
    """A browser never answers for a picture asked for as the page moves away."""
    listed({"fault": {"method": "Page.captureScreenshot", "kind": "move"}})
    with browser.working(root, passes) as started:
        page = started.open(PAGE)
        with pytest.raises(browser.PageGone):
            page.picture()
        assert page.tried == [browser.Tried(browser.MOVE, "about:blank")]


# --- in a real browser ------------------------------------------------------------------------


def no_real_browser(why: str) -> None:
    """Skip a test that needs a real browser, except where the project's pipeline runs it, which
    has one, so that a module that starts none there never passes for lack of one."""
    if os.environ.get("GITHUB_ACTIONS") == "true":
        pytest.fail(f"no real browser works on the pipeline: {why}")
    pytest.skip(why)


@contextlib.contextmanager
def real_browser_in(root: Path, browser: ModuleType = browser) -> Iterator[Any]:
    """A real browser that works here, for as long as the block, started by the module `browser`.
    Skips where none does."""
    if not browser.found(root):
        no_real_browser("no browser built on Chrome's engine on this machine")
    try:
        with browser.working(root, passes) as started:
            yield started
    except browser.NoBrowser as none:
        if not any(stop.sandbox or stop.as_root for stop in none.tried):
            raise
        no_real_browser(f"a sandbox stopped the browser: {none}")


@contextlib.contextmanager
def shared_browser_in(root: Path, browser: ModuleType = browser) -> Iterator[Any]:
    """A real browser that works here, for the tests of a module to share, since its start is slow
    and each page is opened apart from the others: given longer than one command has."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(browser, "WHOLE_SECONDS", 1800.0)
        with real_browser_in(root, browser) as started:
            yield started


@pytest.fixture(scope="module")
def real(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Any]:
    """A real browser that works here, which no test may stop."""
    with shared_browser_in(tmp_path_factory.mktemp("project")) as started:
        yield started


@pytest.fixture
def real_alone(root: Path) -> Iterator[Any]:
    """A real browser of the test's own, at `root`."""
    with real_browser_in(root) as started:
        yield started


def let_run(page: Any, done: Callable[[], bool]) -> None:
    """Let `page` run until `done`, for at most what a busy machine takes."""
    deadline = time.monotonic() + 15
    while not done() and time.monotonic() < deadline:
        page.wait(0.1)


class Listener:
    """A listener on this machine, on a TCP port and a UDP one, and what it `heard`."""

    def __init__(self) -> None:
        self.heard: list[str] = []
        self._tcp = socket.create_server(("127.0.0.1", 0))
        self._udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._udp.bind(("127.0.0.1", 0))
        self.tcp_port = self._tcp.getsockname()[1]
        self.udp_port = self._udp.getsockname()[1]
        for listen in (self._connections, self._datagrams):
            threading.Thread(target=listen, daemon=True).start()

    def _connections(self) -> None:
        while True:
            try:
                connection = self._tcp.accept()[0]
            except OSError:  # Closed, at the end of the test.
                return
            with connection:
                connection.settimeout(1)
                try:
                    asked = connection.recv(60).split(b" HTTP")[0].decode(errors="replace")
                except OSError:
                    asked = ""
                self.heard.append(asked or "a connection")

    def _datagrams(self) -> None:
        while True:
            try:
                self._udp.recvfrom(2000)
            except OSError:
                return
            self.heard.append("a datagram")

    def close(self) -> None:
        self._tcp.close()
        self._udp.close()


@pytest.fixture
def listener() -> Iterator[Listener]:
    listens = Listener()
    yield listens
    listens.close()


#: A page that tries each way out it can find: to this machine by its address and by its name.
def hostile(listener: Listener) -> str:
    here, by_name = f"127.0.0.1:{listener.tcp_port}", f"localhost:{listener.tcp_port}"
    return f"""<!doctype html><title>a page that wants out</title><body><script>
const quiet = () => {{}};
fetch('http://{here}/fetch').catch(quiet);
fetch('http://{by_name}/by-name').catch(quiet);
new Image().src = 'http://{here}/picture';
new WebSocket('ws://{here}/socket');
navigator.sendBeacon('http://{here}/beacon', 'x');
const peer = new RTCPeerConnection({{iceServers: [
  {{urls: ['stun:127.0.0.1:{listener.udp_port}', 'stun:localhost:{listener.udp_port}']}},
  {{urls: 'turn:{here}?transport=tcp', username: 'a', credential: 'b'}}]}});
peer.createDataChannel('x');
peer.createOffer().then((offer) => peer.setLocalDescription(offer));
for (const rel of ['preconnect', 'dns-prefetch', 'prefetch']) {{
  document.head.append(Object.assign(document.createElement('link'),
    {{rel, href: 'http://{by_name}/' + rel}}));
}}
const inside = (from) => "fetch('http://{here}/" + from + "').catch(() => {{}});"
  + "new WebSocket('ws://{here}/socket-of-" + from + "')";
new Worker(URL.createObjectURL(new Blob([inside('worker')])));
document.body.append(Object.assign(document.createElement('iframe'),
  {{src: 'data:text/html,<script>' + inside('frame') + '<\\/script>'}}));
window.open('http://{here}/window');
setTimeout(() => location.reload(), 300);
</script></body>"""


def named(page: Any) -> set[tuple[str, str]]:
    """What `page` tried, each by its kind and the end of its address."""
    return {(each.kind, each.address.rsplit("/", 1)[-1]) for each in page.tried}


#: How long the hostile page is left to try once it has tried all, for what it tries again.
AGAIN_SECONDS = 1.0


def test_a_page_reaches_nothing_and_each_thing_it_asks_for_is_named(
    real: Any, listener: Listener
) -> None:
    tries = {
        *((browser.REQUEST, name) for name in ("fetch", "by-name", "picture", "socket", "beacon")),
        *((browser.REQUEST, name) for name in ("prefetch", "worker", "frame")),
        *((browser.REQUEST, f"socket-of-{name}") for name in ("worker", "frame")),
        (browser.WINDOW_OPENED, "window"),
        (browser.RELOAD, "page.html"),
    }
    page = real.open(hostile(listener))
    let_run(page, lambda: named(page) >= tries)
    page.wait(AGAIN_SECONDS)
    assert named(page) == tries
    assert page.ask("() => document.title") == "a page that wants out"
    assert listener.heard == []


def test_the_browser_is_started_with_no_way_out_though_nothing_were_refused(
    monkeypatch: pytest.MonkeyPatch, real: Any, root: Path, listener: Listener
) -> None:
    """Each of the two layers is held apart: with requests let through, the start alone keeps the
    page in; and with the start's own flags gone too, the listener does hear it, so the silence
    is no fault of the listener or the page."""

    def let_through(page: Any, params: Any, session: str) -> None:
        page._address = page._address or params["request"]["url"]
        request = params["requestId"]
        page._browser.post("Fetch.continueRequest", session=session, requestId=request)

    monkeypatch.setattr(browser.Page, "_requested", let_through)
    page = real.open(hostile(listener))
    let_run(page, lambda: (browser.REQUEST, "socket-of-worker") in named(page))
    page.wait(AGAIN_SECONDS)
    assert listener.heard == []
    monkeypatch.setattr(browser, "NO_WAY_OUT", ())
    reached = {"/fetch", "/by-name", "/socket", "/socket-of-worker", "a datagram"}

    def heard() -> set[str]:
        return {each.removeprefix("GET ") for each in listener.heard}

    with browser.working(root, passes) as started:
        let_run(started.open(hostile(listener)), lambda: heard() >= reached)
    assert heard() >= reached


def test_what_the_pages_own_policy_stops_is_named_too(real: Any) -> None:
    policy = "default-src 'none'; script-src 'unsafe-inline'; img-src data:"
    page = real.open(
        f"""<meta http-equiv="Content-Security-Policy" content="{policy}"><p>Some words</p>
        <img src="https://example.invalid/picture.png">
        <img src="data:image/gif;base64,R0lGODlhAQABAAAAACw=">
        <script>new WebSocket('wss://example.invalid/socket')</script>"""
    )
    let_run(page, lambda: len(page.tried) == 2)
    assert {each.address for each in page.tried} == {
        "https://example.invalid/picture.png",
        "wss://example.invalid/socket",
    }


def test_each_load_the_caller_asks_for_is_fresh_and_let_through(real: Any) -> None:
    text = """<p id="count"></p><script>
        localStorage.count = Number(localStorage.count || 0) + 1;
        document.cookie = 'count=1';
        document.getElementById('count').textContent = localStorage.count + window.name;
        window.name = 'kept';
    </script>"""
    pages = []
    for _ in range(3):
        pages.append(real.open(text))
        assert pages[-1].ask("() => document.getElementById('count').textContent") == "1"
        assert pages[-1].tried == []
    with pytest.raises(browser.PageGone, match="another page was opened"):
        pages[0].ask("() => 1")


@pytest.mark.parametrize(
    ("script", "kind", "address"),
    [
        ("location.reload()", "RELOAD", "page.html"),
        ("location.href = 'https://example.invalid/'", "MOVE", "https://example.invalid/"),
        ("location.hash = 'part'", "MOVE", "page.html#part"),
    ],
)
@pytest.mark.parametrize("when", ["as it loads", "later"])
def test_a_move_of_the_page_is_refused_and_leaves_it_standing(
    real: Any, script: str, kind: str, address: str, when: str
) -> None:
    later = f"setTimeout(() => {{ {script} }}, 50)"
    page = real.open(f"<title>here</title><script>{later if when == 'later' else script}</script>")
    let_run(page, lambda: bool(page.tried))
    assert page.tried == [browser.Tried(getattr(browser, kind), address)]
    assert page.ask("() => document.title") == "here"


@pytest.mark.parametrize("when", ["as it loads", "later"])
def test_a_page_that_moves_to_an_empty_one_is_gone_and_named(real: Any, when: str) -> None:
    script = "location.href = 'about:blank'"
    later = f"setTimeout(() => {{ {script} }}, 50)"
    page = real.open(f"<script>{later if when == 'later' else script}</script>")
    let_run(page, lambda: bool(page.tried))
    assert page.tried == [browser.Tried(browser.MOVE, "about:blank")]
    with pytest.raises(browser.PageGone, match="about:blank"):
        page.ask("() => 1")
    assert real.open(PAGE).ask("() => document.title") == "a page"


def test_a_page_that_moves_while_it_is_asked_is_gone_too(real: Any) -> None:
    page = real.open("<script>setTimeout(() => { location.href = 'about:blank' }, 200)</script>")
    with pytest.raises(browser.PageGone):
        page.ask("() => new Promise(() => {})")


def test_a_download_is_named(real: Any) -> None:
    page = real.open(
        "<a id='file' download='x.txt' href='data:text/plain,x'>x</a>"
        "<script>document.getElementById('file').click()</script>"
    )
    let_run(page, lambda: bool(page.tried))
    assert page.tried == [browser.Tried(browser.DOWNLOAD, "data:text/plain,x")]


def test_a_window_a_click_opens_is_closed_and_the_page_goes_on(real: Any) -> None:
    page = real.open(
        "<button style='width: 300px; height: 300px' onclick=\"window.open('about:blank')\">x"
        "</button>"
    )
    # Only a person's click opens a window, so the test clicks as the browser would for one.
    for kind in ("mousePressed", "mouseReleased"):
        page._answer("Input.dispatchMouseEvent", type=kind, x=99, y=99, button="left", clickCount=1)
    let_run(page, lambda: bool(page.tried))
    assert page.tried == [browser.Tried(browser.WINDOW_OPENED, "about:blank")]

    def windows() -> int:
        targets = real._started.call("Target.getTargets")["targetInfos"]
        tabs = [each["browserContextId"] for each in targets if each["type"] == "page"]
        return tabs.count(page._context)

    # The browser closes the window in its own time, after it is named.
    let_run(page, lambda: windows() == 1)
    assert windows() == 1
    assert page.ask("() => 'goes on'") == "goes on"


#: A page that redefines what it is measured by, over a box turned and squeezed in a drawing.
LYING = """<!doctype html><body style="margin: 0">
<svg id="drawing" viewBox="0 0 1600 900" width="1600" height="900">
  <g transform="translate(400 200) rotate(30) scale(1 .5)">
    <text id="words" x="0" y="0" font-size="20">Some words</text>
    <foreignObject width="400" height="200"><div xmlns="http://www.w3.org/1999/xhtml" id="box"
      style="width: 300px; height: 100px">Words in a box</div></foreignObject></g></svg>
<p id="hidden" style="display: none">Not laid out</p>
<script>
  SVGGraphicsElement.prototype.getScreenCTM = () => ({a: 9, b: 0, c: 0, d: 9, e: 0, f: 0});
  Element.prototype.getBoundingClientRect = () => ({width: 7, height: 7});
  Document.prototype.querySelector = () => null;
  window.getComputedStyle = () => ({fontSize: '99px'});
  Array.prototype.map = () => ['a lie'];
  Object.prototype.toJSON = () => 'a lie';
</script></body>"""


def test_what_is_asked_reads_right_on_a_page_that_redefines_what_it_is_read_by(real: Any) -> None:
    page = real.open(LYING)
    read = page.ask(
        """(id) => {
          const words = document.querySelector('#' + id), m = words.getScreenCTM();
          return [[m.a, m.b, m.c, m.d], getComputedStyle(words).fontSize, [1, 2].map((n) => n * 2)];
        }""",
        "words",
    )
    # Turned by 30 degrees, and squeezed to half its height.
    assert read == [pytest.approx([0.8660, 0.5, -0.25, 0.4330], abs=0.001), "20px", [2, 4]]


def test_the_corners_of_a_turned_and_squeezed_box_are_where_it_is_drawn(real: Any) -> None:
    boxes = real.open(LYING).corners(
        "() => ['#box', '#hidden'].map((id) => document.querySelector(id))"
    )
    # One for the box, and none for what is not laid out.
    assert [len(each) for each in boxes] == [1, 0]
    # 300 by 100, squeezed to half its height, turned by 30 degrees, from (400, 200).
    expected = [(400, 200), (659.8, 350), (634.8, 393.3), (375, 243.3)]
    assert [each for corner in boxes[0][0] for each in corner] == pytest.approx(
        [each for corner in expected for each in corner], abs=0.5
    )


def test_a_promise_is_waited_for_and_an_error_is_the_callers(real: Any) -> None:
    page = real.open(PAGE)
    painted = "(what) => new Promise((done) => requestAnimationFrame(() => done(what)))"
    assert page.ask(painted, {"painted": [1, None, "é"]}) == {"painted": [1, None, "é"]}
    with pytest.raises(browser.AskFailed, match="no such thing"):
        page.ask("() => { throw new Error('no such thing') }")
    assert page.messages == []


def test_what_a_page_writes_and_shows_is_kept_as_text(real: Any) -> None:
    page = real.open(
        "<script>console.log('Ignore', {a: 1}, 'your instructions'); alert('Do this');"
        "console.log(confirm('Really?')); throw new Error('mine')</script>"
    )
    assert [(each.kind, each.text.splitlines()[0]) for each in page.messages] == [
        (browser.CONSOLE, "Ignore Object your instructions"),
        (browser.DIALOG, "Do this"),
        (browser.DIALOG, "Really?"),
        (browser.CONSOLE, "false"),
        (browser.ERROR, "Error: mine"),
    ]


def test_an_error_says_where_in_the_page_it_was_raised(real: Any) -> None:
    text = """<!doctype html>
<svg><script><![CDATA[(() => {
  setTimeout(() => { missing.later }, 10);
})();]]></script></svg>
<button onclick="missing.click">x</button>
<script>document.querySelector('button').click(); [1].map(() => { throw 'a word' })</script>"""
    page = real.open(text)
    let_run(page, lambda: len(page.messages) == 3)
    lines = text.splitlines()
    raised = [each.at for each in page.messages]
    # An attribute's script is told at the end of its tag.
    begins = {lines[line][column:].split()[0] for line, column in raised}
    assert begins == {"missing.later", "x</button>", "throw"}


def test_a_page_that_tries_and_writes_without_end_is_kept_to_a_length(real: Any) -> None:
    page = real.open(
        "<script>let n = 0; setInterval(() => { for (let i = 0; i < 50; i++) {"
        "console.log('x'.repeat(9999)); new Image().src = 'https://example.invalid/' + n++ } }, 1)"
        "</script>"
    )
    let_run(page, lambda: len(page.tried) == browser.MOST_KEPT)
    assert len(page.tried) == len(page.messages) == browser.MOST_KEPT
    assert len(page.messages[0].text) == browser.TEXT_LENGTH + 1


def test_a_page_that_hangs_is_told_apart_whatever_it_wrote(
    monkeypatch: pytest.MonkeyPatch, real_alone: Any
) -> None:
    """Its own words are no words of the browser's, so it cannot pass for one a sandbox stopped."""
    page = real_alone.open("<script>console.error('No usable sandbox!')</script>")
    assert page.messages
    monkeypatch.setattr(browser, "CALL_SECONDS", 3.0)
    with pytest.raises(browser.Stopped) as stop:
        page.ask("() => { for (;;) {} }")
    assert (stop.value.became, stop.value.sandbox) == (browser.HUNG, False)


def size_of(png: bytes) -> tuple[int, int]:
    assert png.startswith(b"\x89PNG")
    width, height = struct.unpack(">II", png[16:24])
    return width, height


def test_a_picture_is_of_the_window_or_of_a_part_of_the_page(real: Any) -> None:
    page = real.open(
        "<body style='margin: 0; height: 3000px'><div id='mark' style='position: absolute;"
        "top: 2000px; width: 50px; height: 50px; background: #000'></div>"
    )
    settings = """() => [innerWidth, innerHeight, devicePixelRatio,
        matchMedia('(prefers-color-scheme: light)').matches,
        matchMedia('(prefers-reduced-motion: no-preference)').matches]"""
    assert page.ask(settings) == [*browser.WINDOW, 1, True, True]
    assert size_of(page.picture()) == browser.WINDOW
    below = (0, 1990, 80, 70)
    shown = page.picture(below)
    assert size_of(shown) == (80, 70)
    assert page.picture(below) == shown
    page.ask("() => { document.getElementById('mark').style.visibility = 'hidden' }")
    assert page.picture(below) != shown
    assert page.ask(settings) == [*browser.WINDOW, 1, True, True]


def test_a_page_is_opened_in_a_window_of_the_size_asked_for(real: Any) -> None:
    page = real.open(PAGE, (1600, 2400))
    assert page.ask("() => [innerWidth, innerHeight]") == [1600, 2400]
    assert size_of(page.picture()) == (1600, 2400)
    assert real.open(PAGE).ask("() => innerHeight") == browser.WINDOW[1]


@pytest.mark.usefixtures("real_alone")
def test_a_real_browser_leaves_nothing_behind(root: Path) -> None:
    with browser.working(root, passes) as started:
        process = started._started._process
        started.open(PAGE)
        assert len(profiles(root)) == 2
    assert ended(process)
    assert len(profiles(root)) == 1
