"""`pkit software-engineering look`: a page file opened in a real browser at three sizes, each
button pressed, its plain faults reported and pictures saved
([software-engineering:DEC-022-page-looked-at-in-browser]).

The tests that start a real browser skip where none is found, or where a sandbox stops it, as
the visual-communication tests of a real browser do. The tests of how the browser is started
and of a browser that cannot run use a stand-in program, and need none.
"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import socket
import stat
import threading
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "software-engineering" / "look"

look_command, browser, look_files, look_run = load(
    "software-engineering", "look.py", "browser", "look_files", "look_run"
)
(png,) = load("visual-communication", "png")

#: The options the browser must start with: its way out closed, driven over a pipe.
REQUIRED_OPTIONS = (
    "--proxy-server=http://127.0.0.1:0",
    "--proxy-bypass-list=<-loopback>",
    "--webrtc-ip-handling-policy=disable_non_proxied_udp",
    "--remote-debugging-pipe",
)

#: Options that weaken the browser's own sandbox, or let a page read past its file.
WEAKENING = (
    "--no-sandbox",
    "--disable-setuid-sandbox",
    "--disable-gpu-sandbox",
    "--single-process",
    "--no-zygote",
    "--disable-web-security",
    "--allow-file-access-from-files",
    "--remote-debugging-port",
)

#: The colour the sound page draws a part in, only once that part is scrolled to.
DRAWN_WHEN_SEEN = (0, 160, 80)

#: The ways out the network page starts, each by a press.
WAYS = (
    "new window",
    "written window",
    "fetch",
    "web socket",
    "worker",
    "shared worker",
    "service worker",
    "beacon",
    "direct over udp",
    "direct over tcp",
)

#: The ways out that get past requests refused in the first tab alone.
HEARD_WITHOUT_HOLDS = ("new window", "web socket", "shared worker")
DIRECT = ("direct over udp", "direct over tcp")


def found_browser() -> Path | None:
    try:
        return browser.find_browser()
    except browser.BrowserStopped:
        return None


real_browser = pytest.mark.skipif(found_browser() is None, reason="no browser on this machine")


def look(page: Path, cwd: Path, *args: str) -> tuple[int, dict[str, Any]]:
    """Run the command on `page`, from `cwd`, and read its document."""
    printed = io.StringIO()
    with (
        pytest.MonkeyPatch.context() as patch,
        contextlib.redirect_stdout(printed),
        contextlib.redirect_stderr(io.StringIO()),
    ):
        patch.chdir(cwd)
        code = look_command.main([str(page), "--json", *args])
    document = json.loads(printed.getvalue())
    stopped = document["stopped"]
    if stopped is not None and (stopped["sandboxed"] or stopped["as_root"]):
        pytest.skip(f"a sandbox stopped the browser: {stopped['text']}")
    return code, document


def copy_of(folder: str, into: Path) -> Path:
    target = into / folder
    shutil.copytree(
        FIXTURES / folder, target, symlinks=True, ignore=shutil.ignore_patterns("__pycache__")
    )
    return target


def kinds(document: Mapping[str, Any]) -> set[str]:
    return {fault["kind"] for fault in document["faults"]}


# A sound page passes, and what it shows is listed and pictured.


@pytest.fixture(scope="module")
def sound(tmp_path_factory: pytest.TempPathFactory) -> tuple[int, dict[str, Any], Path]:
    if found_browser() is None:
        pytest.skip("no browser on this machine")
    place = tmp_path_factory.mktemp("sound")
    page = copy_of("sound", place) / "index.html"
    code, document = look(page, place)
    return code, document, place / document["pictures_folder"]


def test_a_sound_page_passes_with_its_scripts_in_parts_and_the_files_it_reads(sound):
    """It names no icon, so the browser's own ask for one is no missing file."""
    code, document, _pictures = sound
    assert (code, document["outcome"], document["faults"]) == (0, "passed", [])
    shown = {press["name"] for press in document["presses"]}
    assert "Show the repairs" in shown, "the script in parts, reading its data, made the button"


def test_the_report_says_how_long_the_run_took(sound):
    _code, document, _pictures = sound
    assert document["seconds"] > 0


def test_the_whole_page_is_taken_in_overlapping_bands_as_it_is_scrolled(sound):
    _code, document, pictures = sound
    bands = sorted(name for name in document["pictures"] if name.startswith("360x740-page-"))
    assert len(bands) >= 2, "the page is taller than the phone's window"
    heights = [png.read((pictures / name).read_bytes()).height for name in bands]
    assert all(height <= 1568 for height in heights)
    assert any(_holds_colour(pictures / name, DRAWN_WHEN_SEEN) for name in bands), (
        "the part drawn only once scrolled to is in a band"
    )


def test_a_press_that_changed_nothing_or_only_scrolled_gets_a_line_and_no_picture(sound):
    """The quiet button lies below the window, so the scroll that brings it into view comes
    before the page it is compared with."""
    _code, document, _pictures = sound
    by_name: dict[str, set[tuple[str, Any]]] = {}
    for press in document["presses"]:
        by_name.setdefault(press["name"], set()).add((press["outcome"], press["picture"]))
    assert by_name.get("Nothing happens here") == {("nothing", None)}
    assert by_name.get("Back to the repairs") == {("scrolled", None)}
    assert all(picture is not None for _outcome, picture in by_name.get("Menu", set()))


def test_a_link_kept_outside_the_window_until_focused_is_listed_and_never_covered(sound):
    _code, document, _pictures = sound
    skip = [item for item in document["not_pressed"] if item["name"] == "Skip to the page"]
    assert [item["reason"] for item in skip] == ["outside-window"] * 3
    assert all(fault["kind"] != "covered" for fault in document["faults"])


def test_a_button_only_another_press_shows_and_a_further_link_are_listed(sound):
    _code, document, _pictures = sound
    reasons = {(item["name"], item["reason"]) for item in document["not_pressed"]}
    assert ("Call the shop", "hidden") in reasons
    assert ("Up to the repairs", "same-address") in reasons


def _holds_colour(picture: Path, colour: tuple[int, int, int]) -> bool:
    image = png.read(picture.read_bytes())
    samples = png.samples(image)
    step = image.channels
    wanted = bytes(colour)
    return any(samples[at : at + 3] == wanted for at in range(0, len(samples), step))


# Each planted fault fails the page.


@real_browser
@pytest.mark.parametrize(
    ("page", "kind"),
    [
        ("no-viewport.html", "shrunk-to-fit"),
        ("throws.html", "script-error"),
        ("throws-on-press.html", "script-error"),
        ("covered.html", "covered"),
        ("missing.html", "missing-file"),
        ("missing-icon.html", "missing-file"),
    ],
)
def test_a_page_with_a_planted_fault_fails_on_it(tmp_path: Path, page: str, kind: str):
    code, document = look(copy_of("planted", tmp_path) / page, tmp_path)
    assert (code, document["outcome"], kinds(document)) == (1, "failed", {kind})


@real_browser
def test_a_file_the_page_reaches_through_a_link_out_of_its_folder_is_refused(tmp_path: Path):
    outside = tmp_path / "outside.txt"
    outside.write_text("what the page must not read", encoding="utf-8")
    folder = copy_of("planted", tmp_path / "project")
    (folder / "outside.txt").symlink_to(outside)
    code, document = look(folder / "reads-outside.html", tmp_path)
    assert (code, kinds(document)) == (1, {"missing-file"})
    assert "leads out of the folder" in document["faults"][0]["text"]


@real_browser
@pytest.mark.parametrize("page", ["wide.html", "wide-unshrunk.html"])
def test_a_page_wider_than_the_phone_fails_for_its_width_and_its_presses_land(
    tmp_path: Path, page: str
):
    code, document = look(copy_of("planted", tmp_path) / page, tmp_path)
    assert code == 1
    assert "text-off-side" in kinds(document)
    assert kinds(document) <= {"text-off-side", "shrunk-to-fit"}
    assert {press["outcome"] for press in document["presses"]} == {"changed"}
    assert len(document["presses"]) == 3


# The browser reaches no network.


@dataclass
class Listener:
    """A port for each way out, on every address of the machine, and what each heard."""

    ports: dict[str, int] = field(default_factory=lambda: {})
    heard: dict[str, set[str]] = field(default_factory=lambda: {})
    _sockets: list[socket.socket] = field(default_factory=lambda: [])

    def start(self) -> None:
        for way in WAYS:
            kind = socket.SOCK_DGRAM if way == "direct over udp" else socket.SOCK_STREAM
            listening = socket.socket(socket.AF_INET, kind)
            listening.bind(("0.0.0.0", 0))
            if kind == socket.SOCK_STREAM:
                listening.listen(64)
            self._sockets.append(listening)
            self.ports[way] = listening.getsockname()[1]
            threading.Thread(target=self._hear, args=(way, listening), daemon=True).start()

    def stop(self) -> None:
        for listening in self._sockets:
            listening.close()

    def _hear(self, way: str, listening: socket.socket) -> None:
        while True:
            try:
                if listening.type == socket.SOCK_DGRAM:
                    _data, (address, _port) = listening.recvfrom(4096)
                else:
                    connection, (address, _port) = listening.accept()
                    connection.close()
            except OSError:
                return
            self.heard.setdefault(way, set()).add(address)


def own_address() -> str | None:
    """The machine's own address on its network, where it has one; no packet is sent."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("192.0.2.1", 9))
        address = probe.getsockname()[0]
    except OSError:
        return None
    finally:
        probe.close()
    return None if address.startswith("127.") else address


@pytest.fixture
def listener() -> Iterator[Listener]:
    heard = Listener()
    heard.start()
    yield heard
    heard.stop()


def network_page(tmp_path: Path, listener: Listener) -> tuple[Path, list[str]]:
    folder = copy_of("network", tmp_path)
    addresses = ["127.0.0.1", *filter(None, [own_address()])]
    plan = {"addresses": addresses, "ports": listener.ports}
    (folder / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    return folder / "index.html", addresses


@real_browser
def test_every_way_out_a_press_starts_is_held_and_the_listener_hears_nothing(
    tmp_path: Path, listener: Listener
):
    page, addresses = network_page(tmp_path, listener)
    _code, document = look(page, tmp_path)
    pressed = {press["name"] for press in document["presses"]}
    assert pressed == {f"{way} to {at}" for way in WAYS for at in addresses}
    assert listener.heard == {}


@real_browser
def test_without_the_holds_the_same_page_gets_out(tmp_path: Path, listener: Listener):
    """So the silence of the test before proves the holds, not a page that never leaks."""
    page, _addresses = network_page(tmp_path, listener)
    pictures = tmp_path / "pictures"
    pictures.mkdir()
    folder = look_files.Folder(page.parent)
    program = found_browser()
    assert program is not None
    report = look_run.look_at(
        page, folder, program, pictures, tmp_path / "work", {}, lambda _line: None, holds=False
    )
    if report.stop is not None and (report.stop.sandboxed or report.stop.as_root):
        pytest.skip(f"a sandbox stopped the browser: {report.stop.text}")
    assert set(HEARD_WITHOUT_HOLDS) <= set(listener.heard)
    assert set(DIRECT) & set(listener.heard)


# How the browser is started, and where it cannot run: a stand-in program, no browser.


def stand_in(folder: Path, said: str) -> Path:
    """A program that writes down the options it was started with, says `said` and stops."""
    program = folder / "stand-in-browser"
    record = folder / "options.json"
    program.write_text(
        f'#!/bin/sh\nprintf "%s\\n" "$@" > "{record}"\necho {json.dumps(said)} >&2\nexit 1\n',
        encoding="utf-8",
    )
    program.chmod(program.stat().st_mode | stat.S_IXUSR)
    return program


def test_the_browser_starts_with_its_way_out_closed_and_its_sandbox_on(tmp_path: Path):
    program = stand_in(tmp_path, "it stopped")
    page = copy_of("sound", tmp_path) / "index.html"
    look(page, tmp_path, "--browser", str(program))
    record = tmp_path / "options.json"
    assert record.exists(), "the look started the browser named"
    options = record.read_text(encoding="utf-8").split()
    assert set(REQUIRED_OPTIONS) <= set(options)
    assert not [o for o in options if any(o.startswith(w) for w in WEAKENING)]


def test_where_no_browser_can_run_the_page_is_not_looked_at_and_the_builder_is_told(
    tmp_path: Path,
):
    program = stand_in(tmp_path, "it stopped before it began")
    page = copy_of("sound", tmp_path) / "index.html"
    code, document = look(page, tmp_path, "--browser", str(program))
    assert (code, document["outcome"]) == (3, "not-looked-at")
    assert "it stopped before it began" in document["stopped"]["text"]
