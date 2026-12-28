"""The boot the backbone gives by itself (ADR-103 point 1; ADR-125 point 2): its
source on each platform, why where it cannot be read, and that no process's name
holds it."""

from __future__ import annotations

import json

import pytest
from click.testing import CliRunner

from project_kit import recorded_processes as rp
from project_kit.cli import main
from tests.fake_processes import FakeSystem

LINUX = rp.RawSpace("machine-1", "boot-1", "pid:[1]", True, False)
#: The space as macOS gives it inside the harness's sandbox, which refuses the boot's
#: session identity.
SANDBOXED_MAC = rp.RawSpace("machine-1", None, None, False, False, "refused")


def _boot(monkeypatch: pytest.MonkeyPatch, system: FakeSystem) -> dict[str, object]:
    monkeypatch.setattr(rp, "this_system", lambda: system)
    result = CliRunner().invoke(main, ["recorded-process", "boot", "--json"])
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout)


def test_on_macos_the_boot_is_the_first_processs_start_inside_the_sandbox_too(
    monkeypatch: pytest.MonkeyPatch,
):
    first = {1: rp.Entry(True, "100.000001")}
    outside = _boot(monkeypatch, FakeSystem(entries=first))
    inside = _boot(monkeypatch, FakeSystem(raw=SANDBOXED_MAC, entries=first))
    restarted = _boot(monkeypatch, FakeSystem(entries={1: rp.Entry(True, "200.000001")}))
    assert outside == {
        "schema_version": 1,
        "boot": "macos-first-process:100.000001",
        "why": None,
    }
    assert inside == outside
    assert restarted["boot"] != outside["boot"]


def test_on_linux_the_boot_is_its_own_identity_from_any_process_space(
    monkeypatch: pytest.MonkeyPatch,
):
    # No machine identity, as in a plain container, and another namespace.
    apart = rp.RawSpace(None, "boot-1", "pid:[2]", True, False, "the machine's id reads nowhere")
    here = _boot(monkeypatch, FakeSystem(platform="linux", raw=LINUX))
    assert here["boot"] == "linux-boot-id:boot-1"
    assert _boot(monkeypatch, FakeSystem(platform="linux", raw=apart)) == here


@pytest.mark.parametrize(
    ("system", "says"),
    [
        (FakeSystem(entries={1: rp.Entry(None, why="denied")}), "denied"),
        (FakeSystem(), "the process table gives none"),
        (
            FakeSystem(platform="linux", raw=rp.RawSpace("m", None, "n", True, False)),
            "does not read",
        ),
        (FakeSystem(platform="win32"), "no boot on win32"),
    ],
    ids=["read-refused", "no-first-process", "linux-unread", "another-platform"],
)
def test_a_boot_that_cannot_be_read_says_why(
    monkeypatch: pytest.MonkeyPatch, system: FakeSystem, says: str
):
    document = _boot(monkeypatch, system)
    assert document["boot"] is None
    assert says in str(document["why"])


def test_this_system_gives_one_boot_at_every_read():
    first, second = (
        CliRunner().invoke(main, ["recorded-process", "boot", "--json"]).stdout for _ in range(2)
    )
    assert json.loads(first)["boot"] is not None, first
    assert first == second


def test_a_processs_name_is_as_before_and_holds_no_part_of_the_boot():
    """The name's whole text, as the releases before the boot wrote it."""
    entries = {1: rp.Entry(True, "555.000001"), 42: rp.Entry(True, "100.000001")}
    system = FakeSystem(entries=entries)
    reader = rp.Reader(rp.space_of(system.space(), "github.com/owner/repo"), system.platform)
    named = rp.name(42, reader, system)
    assert named.name == "p1:98460101bbe6a445:f3fee9ba67b6938c:-:42:100.000001"
    system.entries[1] = rp.Entry(True, "777.000001")
    assert rp.name(42, reader, system) == named
