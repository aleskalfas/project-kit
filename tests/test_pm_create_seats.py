"""create-seats (DEC-059 point 3): each new seat's state issue, created and numbered.

The command runs on the change that adds seats. For each seat that names no
state issue and is not retired, it creates the seat's state issue through the
state-issue seam and writes its number into `project/topology.yaml` in the
working tree. These tests pin the creation, its idempotence (a second run, an
issue an earlier run created, a creation left half done), the filter it prints
and the one question it asks about the seats' labels (DEC-095), its refusals,
and the guard ADR-071 point 1 sets on the seam's callers. GitHub is the in-memory
fake of the state-issue tests, and the backbone's reading and git are fakes.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
CAPABILITY = REPO_ROOT / ".pkit" / "capabilities" / "project-management"
SCRIPTS = CAPABILITY / "scripts"
TESTS = Path(__file__).resolve().parent
for entry in (SCRIPTS, TESTS):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from _lib import audit_log, consent, default_branch, provenance  # noqa: E402
from _lib import instance_ownership as ownership  # noqa: E402
from _lib import state_issues as si  # noqa: E402
from _lib import topology as tp  # noqa: E402

from pm_state_issue_fakes import FakeRepo  # noqa: E402

VERSIONS = provenance.Versions(tree="1.2.3", capability="0.9.0", cli="1.2.3")
TIP = "c0ffee"
MEMBERS_REL = ".pkit/capabilities/project-management/project/members.yaml"

TOPOLOGY = """\
schema_version: 1
# The seats of this project's agents.
seats:
  - name: planner   # plans, builds nothing
    role: planner
    organizer: true
    state_issue: 7
  - name: worker-1
    role: worker
  - name: old
    role: worker
    retired: true
  - name: tester
    role: worker
    scope:
      types: [test]
"""


def _script():
    spec = importlib.util.spec_from_file_location(
        "pm_create_seats_under_test", SCRIPTS / "create-seats.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


CS = _script()


@pytest.fixture(autouse=True)
def fresh_branch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(default_branch, "_read", {})
    monkeypatch.setattr(default_branch, "_warned", set())


def _capability(tmp_path: Path, text: str = TOPOLOGY) -> Path:
    root = tmp_path / ".pkit" / "capabilities" / "project-management"
    (root / "project").mkdir(parents=True)
    tp.path(root).write_text(text, encoding="utf-8")
    return root


def _backbone(tip: str | None = TIP, problem: str | None = None) -> Any:
    def run(argv: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        document = {
            "schema_version": 1,
            "default_branch": {
                "name": "main",
                "source": "default",
                "ref": "origin/main",
                "commit": tip,
                "resolved": "remote" if tip else None,
                "problem": problem,
                "unborn": False,
            },
            "base": {
                "ref": "origin/main",
                "tip": tip,
                "fork": tip,
                "resolved": "remote" if tip else None,
                "problem": problem,
            },
        }
        return subprocess.CompletedProcess(argv, 0, json.dumps(document), "")

    return run


def _git(members: list[str] | None = None) -> Any:
    """A git whose default branch holds ``members``, or no members file."""
    text = None
    if members is not None:
        text = json.dumps({"schema_version": 1, "members": [{"github_login": m} for m in members]})

    def run(args: list[str]) -> subprocess.CompletedProcess[str]:
        if args[0] == "ls-tree":
            held = f"{MEMBERS_REL}\0" if text is not None and args[-1] == MEMBERS_REL else ""
            return subprocess.CompletedProcess(args, 0, held, "")
        assert args[:2] == ["cat-file", "blob"] and text is not None
        return subprocess.CompletedProcess(args, 0, text, "")

    return run


def _create(root: Path, repo: FakeRepo, **kw: Any) -> int:
    kw.setdefault("yes", True)
    kw.setdefault("run", _backbone())
    kw.setdefault("git", _git(["me"]))
    return CS.create_seats(root, gh=repo, versions=VERSIONS, **kw)


def _numbers(root: Path) -> dict[str, int | None]:
    topology = tp.read_working_tree(root)
    assert topology is not None
    return {seat.name: seat.state_issue for seat in topology.seats}


def _state_issue(
    repo: FakeRepo, number: int, key: str, *, comment: bool = True, opener: str | None = None
) -> None:
    repo.add(
        number,
        si.description("seat", key, si.Fold(None), VERSIONS),
        title=f"Seat {key}",
        opener=opener,
    )
    if comment:
        repo.post(number, si.marker_comment("seat", key, VERSIONS))


# ---- creation ----------------------------------------------------------------------


def test_it_creates_each_new_seat_s_state_issue_and_writes_its_number(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    repo = FakeRepo()
    assert _create(root, repo) == 0
    numbers = _numbers(root)
    assert numbers == {"planner": 7, "worker-1": 101, "old": None, "tester": 102}
    for number, key in ((101, "worker-1"), (102, "tester")):
        issue = repo.issues[number]
        assert issue.title == f"Seat {key}"
        marker = si.read_marker(issue.body)
        assert marker is not None and marker.names("seat", key)
        assert (
            si.read(
                number, "seat", key, si.StateRun(repo, si.Writers.closed(["me"]), VERSIONS)
            ).outcome
            == si.READ
        )
    text = tp.path(root).read_text("utf-8")
    assert "# The seats of this project's agents." in text and "# plans, builds nothing" in text
    assert tp.parse(tp.load(text)).problems == ()


def test_a_second_run_creates_nothing_and_leaves_the_file_as_it_is(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    repo = FakeRepo()
    _create(root, repo)
    before = tp.path(root).read_text("utf-8")
    calls = len(repo.calls)
    assert _create(root, repo) == 0
    assert tp.path(root).read_text("utf-8") == before and len(repo.calls) == calls


def test_a_state_issue_an_earlier_run_created_is_found_not_created_again(
    tmp_path: Path,
) -> None:
    root = _capability(tmp_path)
    repo = FakeRepo()
    _state_issue(repo, 40, "worker-1")
    assert _create(root, repo) == 0
    assert _numbers(root)["worker-1"] == 40
    created = [argv for argv in repo.writes() if argv[2] == "create"]
    assert len(created) == 1  # the tester's alone


def test_a_creation_left_half_done_is_finished(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    repo = FakeRepo()
    _state_issue(repo, 40, "worker-1", comment=False)
    assert _create(root, repo) == 0
    assert _numbers(root)["worker-1"] == 40
    marker = si.read_marker(repo.bodies(40)[0])
    assert marker is not None and marker.names("seat", "worker-1")
    assert any(provenance.FILING_MARKER in body for body in repo.bodies(40))
    assert repo.issues[40].locked


def test_a_half_done_issue_an_author_who_may_not_write_opened_is_left_alone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """An issue that carries the seat's marker, opened by an account that may
    not write, is never adopted: the seat gets a state issue of its own (#2149)."""
    root = _capability(tmp_path)
    repo = FakeRepo()
    _state_issue(repo, 40, "worker-1", comment=False, opener="mallory")
    assert _create(root, repo) == 0
    assert _numbers(root)["worker-1"] not in (None, 40)
    assert repo.bodies(40) == [] and not repo.issues[40].locked
    err = capsys.readouterr().err
    assert "#40" in err and "mallory" in err and "left alone" in err


def test_a_closed_or_foreign_state_issue_is_not_taken_for_the_seat(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    repo = FakeRepo()
    _state_issue(repo, 40, "worker-1")
    repo.issues[40].state = "CLOSED"
    _state_issue(repo, 41, "worker-2")
    assert _create(root, repo) == 0
    assert _numbers(root)["worker-1"] not in (40, 41)


def test_the_members_come_from_the_default_branch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A marker comment from an author the default branch names no member of does
    not make an issue the seat's state issue (ADR-071 point 3), so no number is
    written for one that no clone would read as such."""
    root = _capability(tmp_path)
    repo = FakeRepo()  # every comment it posts is by `me`
    assert _create(root, repo, git=_git(["bob"])) == 3
    assert _numbers(root)["worker-1"] is None
    assert "does not read as the seat's state issue" in capsys.readouterr().err


# ---- the filter, the seats' labels and the place of owner summaries (DEC-095) -------

#: The seats in use of TOPOLOGY, whose labels an owner summaries' setup uses.
IN_USE = ("planner", "worker-1", "tester")

#: The rights of an account below write access, as the read of the repository
#: gives them. Such an account likely may not create labels, though a role
#: such as GitHub's Moderate one may still.
TRIAGE = {"admin": False, "maintain": False, "push": False, "triage": True, "pull": True}

#: The question that lets the person choose where owner summaries live.
CHOICE = "Owner summaries on seat-label or description? [seat-label/description/N] "

LABEL = ownership.SUMMARY_SEAT_LABEL
BLOCK = ownership.SUMMARY_DESCRIPTION


def _created_labels(repo: FakeRepo) -> list[str]:
    return [argv[3] for argv in repo.calls if argv[1:3] == ["label", "create"]]


def _answering(monkeypatch: pytest.MonkeyPatch, answer: str) -> list[str]:
    """A terminal at which the person gives ``answer``; the questions asked."""
    asked: list[str] = []

    def reply(question: str) -> str:
        asked.append(question)
        return answer

    monkeypatch.setattr(consent, "at_a_terminal", lambda: True)
    monkeypatch.setattr("builtins.input", reply)
    return asked


def _recorded(root: Path) -> str | None:
    topology = tp.read_working_tree(root)
    assert topology is not None
    return topology.owner_summary


def _recording(root: Path, place: str) -> None:
    """The topology records ``place`` as where owner summaries live."""
    file = tp.path(root)
    file.write_text(
        file.read_text(encoding="utf-8") + f"settings:\n  owner_summary: {place}\n",
        encoding="utf-8",
    )


def test_creating_state_issues_prints_the_filter_that_hides_them(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Each new state issue is locked, so the filter of unlocked issues hides
    the seats' state issues from GitHub's list (DEC-095 point 1)."""
    root = _capability(tmp_path)
    repo = FakeRepo()
    assert _create(root, repo) == 0
    assert repo.issues[101].locked and repo.issues[102].locked
    assert "is:issue is:open is:unlocked" in capsys.readouterr().out
    assert not any(argv[1] == "label" for argv in repo.calls)


def test_the_setup_asks_once_and_the_person_chooses_the_seats_labels(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """One question, before anything is created, says what each place gives,
    names each seat's label with the exact text to create it by, and takes the
    person's choice; the labels come first, and no step after it asks again."""
    root = _capability(tmp_path)
    repo = FakeRepo()
    asked = _answering(monkeypatch, "seat-label")
    assert _create(root, repo, yes=False, owner_summaries=True) == 0
    assert asked == [CHOICE]
    out = capsys.readouterr().out
    assert "    seat-label, on the seats' labels:" in out
    assert "    description, in a block of each Task's description:" in out
    for seat in IN_USE:
        assert f"    seat:{seat}: create it" in out
        assert f"description: {ownership.seat_label_description(seat)}" in out
    assert "word for word" in out
    assert sorted(_created_labels(repo)) == sorted(f"seat:{seat}" for seat in IN_USE)
    first_issue = next(i for i, a in enumerate(repo.calls) if a[1:3] == ["issue", "create"])
    last_label = max(i for i, a in enumerate(repo.calls) if a[1:3] == ["label", "create"])
    assert last_label < first_issue
    assert _recorded(root) == LABEL


def test_an_account_that_may_create_labels_may_choose_the_description(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The person chooses where owner summaries live, whatever the read of
    rights says: no label is created, and the description is recorded."""
    root = _capability(tmp_path)
    repo = FakeRepo()  # write access
    _answering(monkeypatch, "description")
    assert _create(root, repo, yes=False, owner_summaries=True) == 0
    assert _created_labels(repo) == []
    assert _numbers(root)["worker-1"] == 101
    assert _recorded(root) == BLOCK


def test_a_refusal_creates_nothing_and_leaves_the_text_to_ask_for(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A person who answers no, to ask the repository's manager first, has the
    exact names and descriptions the question printed (DEC-095 point 2)."""
    root = _capability(tmp_path)
    repo = FakeRepo()
    _answering(monkeypatch, "n")
    assert _create(root, repo, yes=False, owner_summaries=True) == 0  # declined
    assert repo.writes() == [] and _created_labels(repo) == []
    out = capsys.readouterr().out
    assert "name: seat:worker-1" in out
    assert f"description: {ownership.seat_label_description('worker-1')}" in out


def test_the_read_of_rights_only_advises(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Below write access, the question says the account likely may not create
    labels; a role such as Moderate may still, so where the person chooses the
    labels, the run tries them, and records them once created."""
    root = _capability(tmp_path)
    repo = FakeRepo()
    repo.permissions = TRIAGE
    asked = _answering(monkeypatch, "seat-label")
    assert _create(root, repo, yes=False, owner_summaries=True) == 0
    assert asked == [CHOICE]
    out = capsys.readouterr().out
    question = out[: out.index("owner summaries live on")]
    assert "it likely" in question and "may not create labels" in question
    assert "name: seat:tester" in question
    assert len(_created_labels(repo)) == 3
    assert _recorded(root) == LABEL


def test_a_label_that_fails_to_be_created_stops_the_run_before_anything_else(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Whatever GitHub said, a failure is never read as a want of rights: the
    run exits 3 having created no state issue and recorded nothing, names the
    labels for whoever manages the repository and the way to go without them,
    and the next run goes on."""
    root = _capability(tmp_path)
    repo = FakeRepo()
    repo.failing.add("label-create")  # an HTTP 403
    assert _create(root, repo, owner_summaries=True, place=LABEL) == 3
    assert repo.writes() == [] and _numbers(root)["worker-1"] is None
    assert _recorded(root) is None
    err = capsys.readouterr().err
    assert "HTTP 403" in err and "name: seat:tester" in err
    assert "--owner-summaries=description" in err
    assert _create(root, repo, owner_summaries=True, place=LABEL) == 0
    assert _numbers(root)["worker-1"] == 101


def test_rights_github_does_not_give_are_said_and_the_labels_tried(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _capability(tmp_path)
    repo = FakeRepo()
    repo.permissions = None  # a credential that is no person's
    assert _create(root, repo, owner_summaries=True, place=LABEL) == 0
    assert "GitHub did not say whether your credential may create labels" in (
        capsys.readouterr().out
    )
    assert len(_created_labels(repo)) == 3


def test_a_read_of_rights_that_fails_only_says_it_cannot_tell(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The read only advises, so its failure stops nothing."""
    root = _capability(tmp_path)
    repo = FakeRepo()
    repo.failing.add("repo")
    assert _create(root, repo, owner_summaries=True, place=LABEL) == 0
    assert "GitHub did not say whether your credential may create labels (" in (
        capsys.readouterr().out
    )
    assert len(_created_labels(repo)) == 3


def test_under_yes_the_place_must_be_chosen_where_none_is_recorded(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _capability(tmp_path)
    repo = FakeRepo()
    assert _create(root, repo, owner_summaries=True) == 1
    assert repo.writes() == [] and _recorded(root) is None
    err = capsys.readouterr().err
    assert "--owner-summaries=seat-label or --owner-summaries=description" in err


def test_under_yes_the_recorded_place_stands(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    _recording(root, BLOCK)
    repo = FakeRepo()
    assert _create(root, repo, owner_summaries=True) == 0
    assert _created_labels(repo) == [] and _recorded(root) == BLOCK


def test_off_a_terminal_without_yes_nobody_chooses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _capability(tmp_path)
    repo = FakeRepo()
    monkeypatch.setattr(consent, "at_a_terminal", lambda: False)
    assert _create(root, repo, yes=False, owner_summaries=True) == 1
    assert repo.writes() == [] and _created_labels(repo) == []
    assert "no terminal is here to ask them" in capsys.readouterr().err


def test_a_later_run_moves_the_summaries_from_the_description_to_the_labels(
    tmp_path: Path,
) -> None:
    """A place recorded is no place for good: choosing the labels later
    creates them and records them."""
    root = _capability(tmp_path)
    _recording(root, BLOCK)
    repo = FakeRepo()
    assert _create(root, repo, owner_summaries=True, place=LABEL) == 0
    assert len(_created_labels(repo)) == 3 and _recorded(root) == LABEL


def test_a_label_without_the_seats_marker_is_named_while_the_person_chooses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The question names it; the description goes on, and the labels are
    refused, since the label may be the project's own."""
    root = _capability(tmp_path)
    repo = FakeRepo()
    repo.repo_labels["seat:tester"] = "the project's own"
    _answering(monkeypatch, "seat-label")
    assert _create(root, repo, yes=False, owner_summaries=True) == 1
    assert "seat:tester: held without the seat's marker" in capsys.readouterr().out
    assert repo.writes() == [] and _recorded(root) is None
    _answering(monkeypatch, "description")
    assert _create(root, repo, yes=False, owner_summaries=True) == 0
    assert _recorded(root) == BLOCK and repo.repo_labels["seat:tester"] == "the project's own"


def test_where_the_labels_are_recorded_the_dry_run_shows_the_question(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """An account below write access, with a seat's label missing, is told so
    in the question, and the dry run prints it whole and writes nothing."""
    root = _capability(tmp_path)
    _recording(root, LABEL)
    repo = FakeRepo()
    repo.permissions = TRIAGE
    assert _create(root, repo, dry_run=True) == 0
    out = capsys.readouterr().out
    assert "may not create labels" in out and "--owner-summaries=description" in out
    assert repo.writes() == [] and _created_labels(repo) == []


def test_the_flag_names_the_place_or_leaves_it_to_be_chosen() -> None:
    """`--owner-summaries=PLACE` chooses ahead, bare it leaves the place to the
    question, and a place it does not know is a usage error."""
    parse = CS.arguments().parse_args
    assert parse(["--owner-summaries=description"]).owner_summaries == BLOCK
    assert parse(["--owner-summaries", "seat-label"]).owner_summaries == LABEL
    assert parse(["--owner-summaries", "--yes"]).owner_summaries is True
    assert parse([]).owner_summaries is None
    with pytest.raises(SystemExit):
        parse(["--owner-summaries=labels"])


def test_a_run_that_sets_nothing_up_asks_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every seat names its state issue and no summaries are set up: no
    question, and no call to GitHub."""
    root = _capability(tmp_path)
    repo = FakeRepo()
    _create(root, repo)
    calls = len(repo.calls)
    asked = _answering(monkeypatch, "y")
    assert _create(root, repo, yes=False) == 0
    assert asked == [] and len(repo.calls) == calls


# ---- refusals ----------------------------------------------------------------------


def test_a_dry_run_creates_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = _capability(tmp_path)
    repo = FakeRepo()
    assert _create(root, repo, dry_run=True) == 0
    assert repo.calls == [] and _numbers(root)["worker-1"] is None
    out = capsys.readouterr().out
    assert "seat 2 (worker-1, worker)" in out and "seat 3" not in out
    assert f"the 1 member(s) origin/main at {TIP} names" in out


def test_off_a_terminal_without_yes_it_refuses(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    repo = FakeRepo()
    assert _create(root, repo, yes=False) == 1
    assert repo.calls == []


def test_it_refuses_a_file_with_other_problems(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _capability(tmp_path, TOPOLOGY + "  - name: tester\n    role: lead\n")
    repo = FakeRepo()
    assert _create(root, repo) == 1
    assert repo.calls == []
    assert "share the name 'tester'" in capsys.readouterr().err


def test_it_refuses_where_the_default_branch_cannot_be_resolved(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    repo = FakeRepo()
    assert _create(root, repo, run=_backbone(None, "origin/main is not fetched")) == 1
    assert repo.calls == [] and _numbers(root)["worker-1"] is None


def test_with_no_topology_or_no_new_seat_there_is_nothing_to_do(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    tp.path(root).unlink()
    assert _create(root, FakeRepo()) == 0
    tp.path(root).write_text(
        "schema_version: 1\nseats:\n  - name: planner\n    role: planner\n    state_issue: 7\n",
        encoding="utf-8",
    )
    repo = FakeRepo()
    assert _create(root, repo) == 0 and repo.calls == []


def test_a_listing_that_fails_creates_nothing(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    repo = FakeRepo()
    repo.failing.add("list")
    assert _create(root, repo) == 3
    assert repo.writes() == [] and _numbers(root)["worker-1"] is None
    assert _create(root, repo) == 0  # the next run goes on
    assert _numbers(root)["tester"] == 102


def test_a_creation_that_fails_stops_and_keeps_the_numbers_already_written(
    tmp_path: Path,
) -> None:
    root = _capability(tmp_path)
    repo = FakeRepo()
    _state_issue(repo, 40, "worker-1")  # found, so its number is written first
    repo.failing.add("create")
    assert _create(root, repo) == 3
    assert _numbers(root) == {"planner": 7, "worker-1": 40, "old": None, "tester": None}


# ---- the guard (ADR-071 point 1) ------------------------------------------------------


def test_construction_every_write_it_runs_comes_from_the_seam(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    repo = FakeRepo()
    _state_issue(repo, 40, "worker-1", comment=False)
    _create(root, repo)
    writes = repo.writes()
    assert writes
    for argv in writes:
        verb = argv[2]
        if verb == "create":
            assert argv[:3] == ["gh", "issue", "create"] and "--body-file" in argv
            assert not {"--label", "--assignee", "--milestone", "--project"} & set(argv)
        elif verb == "lock":
            assert argv == si.lock_args(int(argv[3]))
        else:
            assert verb == "comment" and argv == si.comment_args(int(argv[3]), argv[5])
            body = argv[5]
            assert si.read_marker(body) is not None or provenance.FILING_MARKER in body
            assert audit_log.parse(body) is None
    listed = [argv for argv in repo.calls if argv[1:3] == ["issue", "list"]]
    assert len(listed) == 1 and "--search" not in listed[0]
