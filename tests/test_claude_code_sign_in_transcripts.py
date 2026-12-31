"""The means that keep the harness's session transcripts from a working run's programs
(ADR-120 point 2, project-kit#4032): the folders denied and made, the settings and the
checks' denies, and the refusal where no probe confirmed them.

Every home and every transcript here is made up.
"""

from __future__ import annotations

import importlib
import os
import stat
import sys
from pathlib import Path

import pytest

ADAPTER = Path(__file__).resolve().parents[1] / ".pkit" / "adapters" / "claude-code"
if str(ADAPTER) not in sys.path:
    sys.path.insert(0, str(ADAPTER))
SIGN_IN = importlib.import_module("_sign_in")
TRANSCRIPTS = importlib.import_module("_sign_in_transcripts")


@pytest.fixture
def home(tmp_path: Path) -> Path:
    folder = (tmp_path / "home").resolve()
    folder.mkdir()
    return folder


def _denied(env: dict[str, str]) -> list[str]:
    TRANSCRIPTS.make_transcript_folders(env)
    means = TRANSCRIPTS.transcript_means(env)
    paths = [entry["path"] for entry in means.files]
    assert list(means.check_denies) == paths  # the checks' sandbox denies what the run's does
    return paths


def test_the_means_deny_the_whole_folder_and_keep_the_file_tools_to_the_clone(
    home: Path,
) -> None:
    """The folder whole, the run's own session's files among it; and no `Read` deny, which
    would hide from the agent the output the harness saved for it."""
    env = {"HOME": str(home)}
    folder = str(home / ".claude" / "projects")
    TRANSCRIPTS.make_transcript_folders(env)
    means = TRANSCRIPTS.transcript_means(env)
    assert means.files == ({"path": folder, "mode": "deny"},)
    assert means.permissions == {"blockFileToolReadsOutsideWorkingDirectories": True}
    assert means.check_denies == (folder,)
    # The entries have the shape the runner's check of the credential setting holds.
    assert SIGN_IN.denied_problems(list(means.files), "files", "path") == []


def test_the_folder_is_denied_in_each_configuration_folder_and_by_its_real_path(
    tmp_path: Path, home: Path
) -> None:
    elsewhere = (tmp_path / "elsewhere").resolve()
    elsewhere.mkdir()
    (home / ".claude").mkdir()
    (home / ".claude" / "projects").symlink_to(elsewhere)
    config = (tmp_path / "config").resolve()
    env = {"HOME": str(home), "CLAUDE_CONFIG_DIR": str(config)}
    assert _denied(env) == [
        str(config / "projects"),
        str(home / ".claude" / "projects"),
        str(elsewhere),
    ]


def test_a_project_s_folder_that_a_link_keeps_elsewhere_is_denied_there_too(
    tmp_path: Path, home: Path
) -> None:
    folder = home / ".claude" / "projects"
    (folder / "-work-here").mkdir(parents=True)
    moved = (tmp_path / "moved").resolve()
    moved.mkdir()
    (folder / "-work-moved").symlink_to(moved)
    (folder / "-work-renamed").symlink_to(folder / "-work-here")
    (folder / "-work-gone").symlink_to(tmp_path / "gone")
    assert _denied({"HOME": str(home)}) == [str(folder), str(moved)]


def test_a_missing_folder_is_made_for_the_person_alone_and_one_there_is_left_as_it_is(
    tmp_path: Path, home: Path
) -> None:
    config = tmp_path / "config"
    kept = config / "projects" / "-work" / "a.jsonl"
    kept.parent.mkdir(parents=True)
    kept.write_text("{}\n", encoding="utf-8")
    (config / "projects").chmod(0o755)
    env = {"HOME": str(home), "CLAUDE_CONFIG_DIR": str(config)}
    TRANSCRIPTS.make_transcript_folders(env)
    for made in (home / ".claude", home / ".claude" / "projects"):
        assert stat.S_IMODE(made.stat().st_mode) == 0o700
    assert kept.read_text(encoding="utf-8") == "{}\n"
    assert stat.S_IMODE((config / "projects").stat().st_mode) == 0o755


def test_the_means_name_no_missing_folder(home: Path) -> None:
    """On Linux a deny of a folder made only later hides nothing."""
    with pytest.raises(FileNotFoundError, match="projects"):
        TRANSCRIPTS.transcript_means({"HOME": str(home)})


@pytest.mark.parametrize(
    ("release", "runtime", "platform", "root", "open_to"),
    [
        ("2.1.358", "0.0.84", "linux", False, []),
        ("2.1.358", "0.0.83", "linux", False, ["a check"]),
        ("2.1.347", "0.0.84", "linux", False, ["a command of the shell", "a file tool"]),
        (
            "2.1.358",
            "0.0.84",
            "darwin",
            False,
            ["a command of the shell", "a file tool", "a check"],
        ),
        ("2.1.358", "0.0.84", "linux", True, ["a command of the shell", "a file tool", "a check"]),
    ],
)
def test_the_shipped_declaration_closes_the_transcripts_only_where_the_probe_confirmed_it(
    home: Path, release: str, runtime: str, platform: str, root: bool, open_to: list[str]
) -> None:
    """The routes are open in every working run (ADR-120 point 3)."""
    routes, problems = TRANSCRIPTS.transcript_routes({"HOME": str(home)})
    assert problems == []
    assert [route.route.removeprefix("transcript-to-") for route in routes] == [
        "shell",
        "file-tools",
        "check",
    ]
    reasons = ""
    for route in routes:
        on = runtime if route.route in SIGN_IN.CHECK_ROUTES else release
        reasons += SIGN_IN.refusal([route], [], on, platform, SIGN_IN.WORKING, root) or ""
    named = [
        program
        for program in ("a command of the shell", "a file tool", "a check")
        if f"the harness's session transcripts, to {program}" in reasons
    ]
    assert named == open_to


def test_a_confirmation_of_each_means_lets_a_working_run_start_there(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    routes, _problems = TRANSCRIPTS.transcript_routes({"HOME": str(home)})
    confirmation = SIGN_IN.Confirmation("9.9.9", "linux", (SIGN_IN.WORKING,), False)
    declared = tuple(
        entry._replace(confirmations=(confirmation,)) if "transcript" in entry.route else entry
        for entry in SIGN_IN.DECLARATION
    )
    monkeypatch.setattr(SIGN_IN, "DECLARATION", declared)
    assert SIGN_IN.refusal(routes, [], "9.9.9", "linux", SIGN_IN.WORKING, False) is None
    assert SIGN_IN.refusal(routes, [], "9.9.8", "linux", SIGN_IN.WORKING, False) is not None


def test_a_folder_no_deny_can_name_is_a_problem_and_a_relative_one_is_not_made(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    odd = tmp_path / "home[1]"
    odd.mkdir()
    env = {"HOME": str(odd), "CLAUDE_CONFIG_DIR": "config"}
    TRANSCRIPTS.make_transcript_folders(env)
    assert not os.path.lexists(tmp_path / "config")
    _routes, problems = TRANSCRIPTS.transcript_routes(env)
    assert "config/projects is a relative path" in problems[0]
    assert "holds a character a deny rule reads as a pattern" in problems[1]
