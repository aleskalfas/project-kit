"""The adapter's declaration of a session, and the session a command finds through
it (ADR-100 point 9, ADR-103 point 5)."""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from project_kit import harness_session as hs
from project_kit import recorded_processes as rp
from tests.fake_processes import DECLARED, HARNESS, FakeSystem, in_session, project

ROOT = Path(__file__).resolve().parents[1]
CLAUDE_CODE = ROOT / ".pkit" / "adapters" / "claude-code" / hs.DECLARATION

ENV = {
    "HARNESS_PID": "42",
    "HARNESS_PROGRAM": HARNESS,
    "HARNESS_SOCKET": "/tmp/socks/42.sock",
}


# ---- the declaration --------------------------------------------------------------------------


def test_the_claude_code_adapter_declares_its_session():
    declared = hs.parse("claude-code", YAML(typ="safe").load(CLAUDE_CODE.read_text()))
    assert declared.process_variable == "CLAUDE_PID"
    assert declared.program_variable == "CLAUDE_CODE_EXECPATH"
    assert declared.address_variable == "CLAUDE_CODE_MESSAGING_SOCKET"
    assert declared.names_process is not None
    assert declared.names_process.fullmatch("/tmp/cc-socks/48754.sock")
    assert not declared.names_process.fullmatch("/Users/someone/cc-socks/48754.sock")
    assert declared.id_alone_platforms == ()


@pytest.mark.parametrize(
    ("change", "said"),
    [
        (lambda d: {**d, "schema_version": 2}, "schema_version"),
        (lambda d: {**d, "extra": 1}, "extra"),
        (lambda d: {**d, "process": {}}, "process.variable"),
        (lambda d: {**d, "process": {"variable": "lower"}}, "environment variable"),
        (
            lambda d: {**d, "process": {**d["process"], "program_variable": "/bin/x"}},
            "process.program_variable",
        ),
        (
            lambda d: {**d, "messaging": {**d["messaging"], "names_process": "/tmp/x"}},
            "group `pid`",
        ),
        (lambda d: {**d, "messaging": {**d["messaging"], "names_process": "("}}, "no pattern"),
        (lambda d: {**d, "id_alone_platforms": ["Mac OS"]}, "platform"),
    ],
)
def test_a_declaration_of_another_form_is_refused(
    change: Callable[[dict[str, Any]], object], said: str
):
    document = YAML(typ="safe").load(DECLARED)
    with pytest.raises(hs.DeclarationError, match=said):
        hs.parse("h", change(document))


def test_a_harness_with_no_messaging_declares_only_its_process(tmp_path: Path):
    declared = hs.parse("h", {"schema_version": 1, "process": {"variable": "H_PID"}})
    assert declared.address_variable is None
    root = project(tmp_path, {"h": "schema_version: 1\nprocess:\n  variable: H_PID\n"})
    session = hs.read(root, {"H_PID": "42"}, in_session(42))
    assert session.found and not session.messaging and session.address is None
    assert hs.reply(hs.Found(declared), "uds:/tmp/x").address is None


def test_the_one_registered_adapter_that_declares_a_session_is_read(tmp_path: Path):
    root = project(tmp_path, {"h": DECLARED, "other": None})
    found = hs.declaration(root)
    assert found.declaration is not None and found.declaration.adapter == "h"


@pytest.mark.parametrize(
    ("declarations", "said"),
    [
        ({}, "no registered adapter"),
        ({"h": DECLARED, "g": DECLARED}, "more than one"),
        ({"h": "schema_version: 1\n"}, "cannot be read"),
    ],
)
def test_no_declaration_where_none_one_cannot_be_read_or_two_are(
    tmp_path: Path, declarations: dict[str, str | None], said: str
):
    found = hs.declaration(project(tmp_path, declarations))
    assert found.declaration is None
    assert found.why is not None and said in found.why


# ---- the session ------------------------------------------------------------------------------


def test_the_session_its_process_and_its_address(tmp_path: Path):
    root = project(tmp_path, {"h": DECLARED})
    session = hs.read(root, ENV, in_session(42))
    assert session.found and session.messaging
    assert session.address == "/tmp/socks/42.sock"
    assert session.process is not None
    parsed = rp.parse(session.process)
    assert parsed is not None and parsed.pid == 42
    document = session.document()
    assert document["schema_version"] == 1
    assert set(document) == {
        "schema_version",
        "adapter",
        "found",
        "why",
        "messaging",
        "process",
        "process_why",
        "address",
        "address_why",
        "replies",
    }


def test_no_session_where_the_variable_names_no_process(tmp_path: Path):
    root = project(tmp_path, {"h": DECLARED})
    session = hs.read(root, {}, in_session(42))
    assert not session.found
    assert session.why is not None and "HARNESS_PID" in session.why
    assert session.process is None and session.address is None


def test_no_process_and_no_address_where_a_signal_does_not_find_the_process(tmp_path: Path):
    root = project(tmp_path, {"h": DECLARED})
    session = hs.read(root, ENV, FakeSystem(entries={42: rp.Entry(True, "1.0")}))
    assert session.found
    assert session.process is None and session.address is None
    assert session.process_why is not None and "null signal" in session.process_why


def _below(pid: int, ancestor: int) -> dict[int, rp.Entry]:
    """This command, a child of ``ancestor``, beside another process ``pid``."""
    return {
        pid: rp.Entry(True, "100.0", parent=1),
        ancestor: rp.Entry(True, "110.0", parent=1),
        FakeSystem.own: rp.Entry(True, "120.0", parent=ancestor),
    }


#: Each way a command cannot show that the process with the declared id is its session's.
not_shown = pytest.mark.parametrize(
    ("system", "env", "says"),
    [
        (in_session(42, entries=_below(42, 50)), {}, "does not descend from process 42"),
        (in_session(42, entries=_below(42, 1)), {}, "does not descend from process 42"),
        # A sandbox's own space: its first process holds the id the harness gave.
        (in_session(1, entries=_below(1, 1)), {"HARNESS_PID": "1"}, "the first of this command"),
        (in_session(42, programs={42: "/bin/other"}), {}, "runs another program"),
        (in_session(42, programs={}), {}, "program process 42 runs could not be read"),
        (in_session(42), {"HARNESS_PROGRAM": ""}, "`HARNESS_PROGRAM` names no program"),
        (
            in_session(
                42,
                entries={
                    42: rp.Entry(True, "100.0", parent=1),
                    FakeSystem.own: rp.Entry(None, why="denied"),
                },
            ),
            {},
            "parent of process 1000 could not be read",
        ),
        (
            in_session(42, raw=rp.RawSpace("m", None, None, False, False, "not permitted")),
            {},
            "not permitted",
        ),
    ],
    ids=[
        "another-processs-id",
        "beneath-the-first-process",
        "the-first-process",
        "another-program",
        "program-unread",
        "no-program-named",
        "descent-unread",
        "space-unread",
    ],
)


@not_shown
def test_no_process_where_it_is_not_shown_to_be_the_sessions(
    tmp_path: Path, system: FakeSystem, env: dict[str, str], says: str
):
    root = project(tmp_path, {"h": DECLARED})
    session = hs.read(root, {**ENV, **env}, system)
    assert session.found
    assert session.process is None
    assert session.process_why is not None and says in session.process_why


def _by_the_id_alone(root: Path, env: dict[str, str], system: FakeSystem) -> rp.Answer:
    """Whether process 77, recorded in ``system``'s space with no start time and gone since,
    reads as running, by the command that asks there."""
    asking = hs.reader(root, hs.declaration(root), env, system)
    (answer,) = rp.read([rp.Name(asking.space, 77, None).text()], asking, _gone(77, system))
    return answer


def _gone(pid: int, system: FakeSystem) -> FakeSystem:
    """``system`` where the table shows ``pid`` without a start time and no signal finds it."""
    return replace(system, entries={**system.entries, pid: rp.Entry(None, why="denied")})


@not_shown
def test_the_guard_cannot_tell_where_the_process_is_not_shown_to_be_the_sessions(
    tmp_path: Path, system: FakeSystem, env: dict[str, str], says: str
):
    root = project(tmp_path, {"h": DECLARED})
    answer = _by_the_id_alone(root, {**ENV, **env}, replace(system, platform="linux"))
    assert (answer.state, answer.by) == (rp.CANNOT_TELL, None)
    assert says in answer.why


def test_the_guard_rests_on_the_sessions_process_where_the_command_shows_it(tmp_path: Path):
    root = project(tmp_path, {"h": DECLARED})
    system = in_session(42, platform="linux")
    answer = _by_the_id_alone(root, ENV, system)
    assert (answer.state, answer.by) == (rp.ENDED, rp.BY_ID_ALONE)
    system.signals[42] = rp.NONE
    assert _by_the_id_alone(root, ENV, system).state == rp.CANNOT_TELL
    assert _by_the_id_alone(root, {}, system).state == rp.CANNOT_TELL


def test_no_process_where_the_adapter_declares_no_program(tmp_path: Path):
    root = project(tmp_path, {"h": DECLARED.replace("  program_variable: HARNESS_PROGRAM\n", "")})
    session = hs.read(root, ENV, in_session(42))
    assert session.found and session.process is None
    assert session.process_why is not None and "declares no program" in session.process_why
    assert session.address == "/tmp/socks/42.sock"


def test_the_harnesss_program_may_be_named_through_a_link(tmp_path: Path):
    program = tmp_path / "versions" / "harness"
    program.parent.mkdir()
    program.touch()
    link = tmp_path / "harness"
    link.symlink_to(program)
    root = project(tmp_path, {"h": DECLARED})
    system = in_session(42, programs={42: str(program.resolve())})
    assert hs.read(root, {**ENV, "HARNESS_PROGRAM": str(link)}, system).process is not None


@pytest.mark.skipif(sys.platform not in ("darwin", "linux"), reason="read on macOS and Linux")
@pytest.mark.parametrize("beneath", [True, False], ids=["beneath-the-process", "beside-it"])
def test_on_this_machine_only_a_command_beneath_the_process_names_it_and_rests_on_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, beneath: bool
):
    system = rp.this_system()
    space = system.space()
    if space.boot is None or space.machine is None:
        pytest.skip(f"this command reads no whole process space here: {space.why}")
    root = project(tmp_path, {"h": DECLARED.replace("[linux]", "[darwin, linux]")})
    pid = os.getpid()
    program = system.program(pid)
    assert program is not None
    env = {"HARNESS_PID": str(pid), "HARNESS_PROGRAM": program}
    # A child asks: `sleep` stands for one, read as this command by its id.
    with subprocess.Popen(["sleep", "60"]) as child:
        try:
            other = os.getppid() if not beneath else child.pid
            monkeypatch.setattr(type(system), "own_pid", lambda _self: other)
            session = hs.read(root, env, system)
            asking = hs.reader(root, hs.declaration(root), env, system)
        finally:
            child.kill()
    assert (session.process is not None) == beneath, session.process_why
    assert (asking.session_pid == pid) == beneath, asking.session_why


@pytest.mark.parametrize("address", ["/tmp/socks/43.sock", "/home/someone/42.sock", ""])
def test_no_address_where_it_does_not_name_the_sessions_process(tmp_path: Path, address: str):
    root = project(tmp_path, {"h": DECLARED})
    session = hs.read(root, {**ENV, "HARNESS_SOCKET": address}, in_session(42))
    assert session.process is not None
    assert session.address is None
    assert session.address_why is not None


def test_a_reply_address_is_brought_into_the_addresss_form(tmp_path: Path):
    root = project(tmp_path, {"h": DECLARED})
    session = hs.read(
        root, ENV, in_session(42), replies=("uds:/tmp/socks/9.sock", "/tmp/socks/9.sock", "uds:/x")
    )
    assert [r.address for r in session.replies] == ["/tmp/socks/9.sock", None, None]


def test_the_reader_reads_by_the_id_alone_only_on_a_declared_platform(tmp_path: Path):
    root = project(tmp_path, {"h": DECLARED})
    found = hs.declaration(root)
    assert not hs.reader(root, found, ENV, in_session(42)).id_alone
    linux = hs.reader(root, found, ENV, in_session(42, platform="linux"))
    assert linux.id_alone
    assert linux.session_pid == 42
    assert linux.space.whole
