"""`enter-helper` and `end-helper`: a lead's helper holds its share of the slots until its
lead ends its entry (DEC-082 points 2 and 7, ADR-100 point 8, ADR-125 point 3; #4107)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests import test_pm_pace as paces
from tests.fake_register import Backbone, files

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from _lib import default_branch, instance_identity, register, register_entries  # noqa: E402

from pm_state_issue_fakes import FakeRepo  # noqa: E402

ENTER = paces.seats._script("enter-helper.py")
END = paces.seats._script("end-helper.py")


@pytest.fixture(autouse=True)
def fresh_branch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(default_branch, "_read", {})


@pytest.fixture
def desk(tmp_path: Path) -> Path:
    """A clone that holds no seat, in a project whose ceiling is 3."""
    return paces._root(tmp_path, "desk")


@pytest.fixture
def backbone() -> Backbone:
    return Backbone(found=True)


def _enter(
    root: Path,
    backbone: Backbone,
    share: int = 1,
    called: str = "the helper",
    seats: list[dict] | None = None,
    ceiling: str = "3",
) -> int:
    return ENTER.enter(
        root,
        called,
        share=share,
        login="me",
        gh=FakeRepo(),
        run=backbone,
        git=paces._git(f"subagents: {ceiling}\n", seats),
        versions=paces.VERSIONS,
    )


def _end(root: Path, entry: str, monkeypatch: pytest.MonkeyPatch) -> int:
    monkeypatch.setattr(sys, "argv", ["end-helper", entry, "--capability-root", str(root)])
    monkeypatch.setattr(END.bootstrap_gate, "enforce", lambda *_a, **_k: True)
    monkeypatch.setattr(END.session_guard, "enforce", lambda **_k: True)
    return END.main()


def test_a_lead_enters_a_helper_with_its_share_and_ends_its_entry(
    desk: Path, backbone: Backbone, capsys: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = register.folder_of(desk)
    assert _enter(desk, backbone, share=2) == 0
    printed = capsys.readouterr()
    name = printed.out.strip()
    assert register_entries.is_helper(name), "its name alone is on standard output"
    assert f"end-helper {name}" in printed.err
    assert register.count(folder, run=backbone).taken == 2
    assert _end(desk, name, monkeypatch) == 0
    assert register.count(folder, run=backbone).taken == 0
    assert _end(desk, name, monkeypatch) == 0, "an entry that is gone is no error"
    assert "nothing to end" in capsys.readouterr().out


def test_a_share_past_the_free_slots_is_refused(
    desk: Path, backbone: Backbone, capsys: Any
) -> None:
    assert _enter(desk, backbone, share=2) == 0
    capsys.readouterr()
    assert _enter(desk, backbone, share=2) == ENTER.NOT_FREE
    printed = capsys.readouterr()
    assert printed.out == ""
    assert "pace 3, the ceiling: 2 of 3 slots taken, 1 free" in printed.err
    assert _enter(desk, backbone, share=1) == 0


def test_a_ceiling_that_does_not_read_gives_one_slot_and_says_why(
    desk: Path, backbone: Backbone, capsys: Any
) -> None:
    assert _enter(desk, backbone, share=2, ceiling="none") == ENTER.NOT_FREE
    assert "warn: `subagents` does not read" in capsys.readouterr().err
    assert _enter(desk, backbone, share=1, ceiling="none") == 0


def test_no_helper_is_entered_where_no_session_is_found(
    desk: Path, backbone: Backbone, capsys: Any
) -> None:
    backbone.found = False
    assert _enter(desk, backbone) == ENTER.NO_SESSION
    assert files(register.folder_of(desk)) == []
    assert "Count the share yourself" in capsys.readouterr().err


def test_a_seat_that_cannot_be_confirmed_enters_nothing(
    desk: Path, backbone: Backbone, capsys: Any
) -> None:
    instance_identity.write_seat_hint(desk, "worker-1")
    assert _enter(desk, backbone, seats=paces.DIRECTED) == 1
    assert "[refused] enter-helper" in capsys.readouterr().err
    assert files(register.folder_of(desk)) == ["clone.json"]


def test_a_helper_whose_session_has_no_name_is_listed_for_what_it_may_be(
    desk: Path, backbone: Backbone, capsys: Any
) -> None:
    """The backbone gives a name only for a process shown to be the session's."""
    backbone.process, backbone.process_why = None, "the command does not descend from it"
    assert _enter(desk, backbone, share=2, called="the tests of\n#12") == 0
    printed = capsys.readouterr()
    assert "stands until you end it" in printed.err
    name = printed.out.strip()
    assert _enter(desk, backbone, share=1) == 0, "a hold is listed where slots are free too"
    listed = capsys.readouterr().err
    assert f"hold: the helper 'the tests of\\n#12' ({name}): 2 slots, entered 20" in listed
    assert str(register.folder_of(desk) / f"{name}.json") in listed
    assert "does not descend from it" in listed
    assert "may still be at work" in listed and f"end-helper {name}" in listed


def test_an_unreadable_entry_is_named_and_lets_nothing_start(
    desk: Path, backbone: Backbone, capsys: Any
) -> None:
    folder = register.folder_of(desk)
    folder.mkdir(parents=True)
    (folder / "helper-0123456789ab.json").write_text("a secret", encoding="utf-8")
    assert _enter(desk, backbone) == ENTER.NOT_FREE
    said = capsys.readouterr().err
    assert str(folder / "helper-0123456789ab.json") in said
    assert "secret" not in said


@pytest.mark.parametrize(
    ("script", "words"),
    [
        (ENTER, ["a helper", "--share", "0"]),
        (ENTER, ["a helper"]),
        (ENTER, [" ", "--share", "1"]),
        (END, ["../clone"]),
    ],
)
def test_arguments_that_do_not_read_are_a_usage_error(
    script: Any, words: list[str], monkeypatch: pytest.MonkeyPatch, capsys: Any
) -> None:
    monkeypatch.setattr(sys, "argv", ["it", *words])
    with pytest.raises(SystemExit) as stopped:
        script.main()
    assert stopped.value.code == 2
    assert capsys.readouterr().out == ""


@pytest.mark.process("the two commands are found and run through `pkit pm`, as a lead runs them")
@pytest.mark.parametrize("verb", ["enter-helper", "end-helper"])
def test_each_command_answers_through_pkit(verb: str) -> None:
    done = subprocess.run(
        ["pkit", "pm", verb, "--help"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert done.returncode == 0, done.stderr
    assert "Example: pkit pm" in " ".join(done.stdout.split())
