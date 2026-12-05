"""create-seats (DEC-059 point 3): each new seat's state issue, created and numbered.

The command runs on the change that adds seats. For each seat that names no
state issue and is not retired, it creates the seat's state issue through the
state-issue seam and writes its number into `project/topology.yaml` in the
working tree. These tests pin the creation, its idempotence (a second run, an
issue an earlier run created, a creation left half done), its refusals, the
labels the seats use, asked for once before anything is created (DEC-095), and
the guard ADR-071 point 1 sets on the seam's callers. GitHub is the in-memory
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

from _lib import (  # noqa: E402
    audit_log,
    consent,
    default_branch,
    provenance,
)
from _lib import setup_labels as sil  # noqa: E402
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


def _repo() -> FakeRepo:
    """A repository that holds the planner's state issue, #7, as TOPOLOGY names it."""
    repo = FakeRepo()
    _state_issue(repo, 7, "planner")
    return repo


# ---- creation ----------------------------------------------------------------------


def test_it_creates_each_new_seat_s_state_issue_and_writes_its_number(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    repo = _repo()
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
    repo = _repo()
    _create(root, repo)
    before = tp.path(root).read_text("utf-8")
    labelled = [si.label_args(n, sil.NAME) for n in (7, 101, 102)]
    writes = len(repo.writes())
    assert _create(root, repo) == 0
    assert tp.path(root).read_text("utf-8") == before
    # Only the label is added again, which changes nothing (DEC-095 point 3).
    assert repo.writes()[writes:] == labelled


def test_a_state_issue_an_earlier_run_created_is_found_not_created_again(
    tmp_path: Path,
) -> None:
    root = _capability(tmp_path)
    repo = _repo()
    _state_issue(repo, 40, "worker-1")
    assert _create(root, repo) == 0
    assert _numbers(root)["worker-1"] == 40
    created = [argv for argv in repo.writes() if argv[2] == "create"]
    assert len(created) == 1  # the tester's alone


def test_a_creation_left_half_done_is_finished(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    repo = _repo()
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
    repo = _repo()
    _state_issue(repo, 40, "worker-1", comment=False, opener="mallory")
    assert _create(root, repo) == 0
    assert _numbers(root)["worker-1"] not in (None, 40)
    assert repo.bodies(40) == [] and not repo.issues[40].locked
    err = capsys.readouterr().err
    assert "#40" in err and "mallory" in err and "left alone" in err


def test_a_closed_or_foreign_state_issue_is_not_taken_for_the_seat(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    repo = _repo()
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
    repo = _repo()  # every comment it posts is by `me`
    assert _create(root, repo, git=_git(["bob"])) == 3
    assert _numbers(root)["worker-1"] is None
    assert "does not read as the seat's state issue" in capsys.readouterr().err


# ---- the labels the seats use (DEC-095) ----------------------------------------------

#: A topology whose seats all name their state issues, #40 and #41.
IN_PLACE = """\
schema_version: 1
seats:
  - name: planner
    role: planner
    state_issue: 40
  - name: worker-1
    role: worker
    state_issue: 41
"""


def _in_place(
    tmp_path: Path, repo: FakeRepo, *, labelled: tuple[int, ...] = (), label: bool = False
) -> Path:
    """A topology whose seats' state issues exist, those in ``labelled`` with
    the label, which the repository holds where ``label`` or ``labelled`` says."""
    root = _capability(tmp_path, IN_PLACE)
    if label or labelled:
        repo.repo_labels[sil.NAME] = sil.DESCRIPTION
    for number, key in ((40, "planner"), (41, "worker-1")):
        _state_issue(repo, number, key)
        if number in labelled:
            repo.issues[number].labels.append(sil.NAME)
    return root


def _created_labels(repo: FakeRepo) -> list[str]:
    return [argv[3] for argv in repo.calls if argv[1:3] == ["label", "create"]]


def test_the_setup_asks_once_naming_each_label_before_it_creates_anything(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """One question, before anything is created, covers every label the
    seats use, each with what it gives and what the seats do without it, and
    no step after it asks again: the owner summaries' setup asks none of its
    own, nor does the label's add on the state issues."""
    root = _capability(tmp_path)
    repo = _repo()
    asked: list[tuple[str, int, int]] = []

    def answer(question: str) -> str:
        asked.append((question, len(repo.writes()), len(_created_labels(repo))))
        return "y"

    monkeypatch.setattr(consent, "at_a_terminal", lambda: True)
    monkeypatch.setattr("builtins.input", answer)
    assert _create(root, repo, yes=False, owner_summaries=True) == 0
    assert asked == [("Proceed? [y/N] ", 0, 0)]
    out = capsys.readouterr().out
    for name in ("seat:planner", "seat:worker-1", "seat:tester", sil.NAME):
        assert f"    {name}: create it" in out
    assert out.count("with it, ") == 4 and out.count("without it, ") == 4
    assert f"-label:{sil.NAME}" in out and "block of its description" in out
    assert set(repo.repo_labels) == {"seat:planner", "seat:worker-1", "seat:tester", sil.NAME}
    first_create = next(i for i, a in enumerate(repo.calls) if a[1:3] == ["issue", "create"])
    last_label = max(i for i, a in enumerate(repo.calls) if a[1:3] == ["label", "create"])
    assert last_label < first_create
    topology = tp.read_working_tree(root)
    assert topology is not None and topology.owner_summary == "seat-label"
    for number in (7, 101, 102):
        assert repo.issues[number].labels == [sil.NAME]


def test_off_a_terminal_without_yes_the_setup_creates_no_label_and_no_issue(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _capability(tmp_path)
    repo = _repo()
    assert _create(root, repo, yes=False) == 1
    assert repo.writes() == [] and _created_labels(repo) == []
    assert f"    {sil.NAME}: create it" in capsys.readouterr().out


def test_a_run_with_nothing_to_set_up_asks_nothing_and_creates_no_label(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A rerun from a script finds no question it cannot answer: it creates
    no label, and says how to have the one the repository lacks."""
    repo = FakeRepo()
    root = _in_place(tmp_path, repo)
    assert _create(root, repo, yes=False) == 0
    assert repo.writes() == [] and _created_labels(repo) == []
    out = capsys.readouterr().out
    assert f"name: {sil.NAME}" in out and f"description: {sil.DESCRIPTION}" in out


def test_seats_already_in_place_get_the_label_the_repository_holds(tmp_path: Path) -> None:
    repo = FakeRepo()
    root = _in_place(tmp_path, repo, labelled=(40,))
    assert _create(root, repo, yes=False) == 0
    assert repo.issues[40].labels == [sil.NAME] and repo.issues[41].labels == [sil.NAME]
    assert repo.writes() == [si.label_args(40, sil.NAME), si.label_args(41, sil.NAME)]


def test_it_reads_no_issue_s_labels_and_a_label_already_there_stays_one(
    tmp_path: Path,
) -> None:
    """The add changes nothing where the label is there already, so no call
    reads an issue's labels (DEC-095 point 2, ADR-071 point 7)."""
    repo = FakeRepo()
    root = _in_place(tmp_path, repo, labelled=(40, 41))
    assert _create(root, repo) == 0
    assert repo.issues[40].labels == [sil.NAME] and repo.issues[41].labels == [sil.NAME]
    listed = [argv for argv in repo.calls if argv[1:3] == ["issue", "list"]]
    assert len(listed) == 1
    assert "labels" not in listed[0][listed[0].index("--json") + 1].split(",")
    assert not any(argv[1:3] == ["issue", "view"] for argv in repo.calls)


def test_a_number_that_names_no_open_state_issue_of_its_seat_is_not_labelled(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The seam labels only an issue the one read of issues lists open with
    the seat's marker: a wrong number labels no issue of work, and a closed
    state issue is neither labelled nor reopened (DEC-095 point 5)."""
    repo = FakeRepo()
    repo.repo_labels[sil.NAME] = sil.DESCRIPTION
    root = _capability(tmp_path, IN_PLACE.replace("state_issue: 41", "state_issue: 50"))
    _state_issue(repo, 40, "planner")
    repo.issues[40].state = "CLOSED"
    repo.add(50, "An issue of work.")
    assert _create(root, repo) == 0
    assert repo.writes() == []
    assert repo.issues[40].labels == [] and repo.issues[40].state == "CLOSED"
    assert repo.issues[50].labels == []
    err = capsys.readouterr().err
    assert "#40" in err and "#50" in err


def test_a_label_of_that_name_without_the_marker_is_never_adopted(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The label may be the project's own (DEC-036 point 5): the run labels
    nothing, names it, and does not fail, since a state issue needs no label."""
    repo = FakeRepo()
    repo.repo_labels["State-Issue"] = "Our own triage label"
    root = _in_place(tmp_path, repo)
    assert _create(root, repo) == 0
    assert repo.writes() == [] and repo.issues[41].labels == []
    assert repo.repo_labels == {"State-Issue": "Our own triage label"}
    assert "State-Issue exists without pkit's marker" in capsys.readouterr().err


def test_a_label_github_refuses_for_want_of_rights_is_named_for_the_manager(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The seats work without it, and the run gives its exact name and
    description, for whoever manages the repository."""
    root = _capability(tmp_path)
    repo = _repo()
    repo.failing.add("label-create")
    assert _create(root, repo) == 0
    assert _numbers(root)["worker-1"] == 101 and repo.issues[101].labels == []
    err = capsys.readouterr().err
    assert "want of rights" in err
    assert f"name: {sil.NAME}" in err and f"description: {sil.DESCRIPTION}" in err


def test_a_label_github_fails_to_create_stops_the_run_before_anything_else(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A failure that is GitHub's, not a refusal for want of rights, is never
    read as a repository that cannot hold the label: the run exits 3, having
    created no state issue and recorded nothing, and the next run goes on."""
    root = _capability(tmp_path)
    repo = _repo()
    repo.failing.add("label-create-down")
    assert _create(root, repo, owner_summaries=True) == 3
    assert repo.writes() == [] and _numbers(root)["worker-1"] is None
    topology = tp.read_working_tree(root)
    assert topology is not None and topology.owner_summary is None
    assert "HTTP 502" in capsys.readouterr().err
    assert _create(root, repo, owner_summaries=True) == 0
    assert _numbers(root)["worker-1"] == 101


def test_a_label_that_cannot_be_added_fails_the_run_and_the_next_run_adds_it(
    tmp_path: Path,
) -> None:
    repo = FakeRepo()
    root = _in_place(tmp_path, repo, label=True)
    repo.failing.add("add-label")
    assert _create(root, repo) == 3
    assert repo.issues[40].labels == [] and repo.issues[41].labels == [sil.NAME]
    assert _create(root, repo) == 0
    assert repo.issues[40].labels == [sil.NAME]


def test_a_label_step_that_fails_stops_not_the_owner_summaries_setup(tmp_path: Path) -> None:
    """The label's add is the run's last step (DEC-095 point 5): the owner
    summaries are set up before it, and its failure leaves them set up."""
    repo = FakeRepo()
    root = _in_place(tmp_path, repo)
    repo.failing.add("add-label")
    assert _create(root, repo, owner_summaries=True) == 3
    topology = tp.read_working_tree(root)
    assert topology is not None and topology.owner_summary is not None
    seat_label = next(i for i, a in enumerate(repo.calls) if a[1:3] == ["label", "create"])
    first_add = repo.calls.index(si.label_args(40, sil.NAME))
    assert seat_label < first_add and repo.issues[41].labels == [sil.NAME]


def test_a_dry_run_labels_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = FakeRepo()
    root = _in_place(tmp_path, repo)
    calls = len(repo.calls)
    assert _create(root, repo, dry_run=True) == 0
    assert len(repo.calls) == calls
    assert sil.NAME in capsys.readouterr().out


def test_the_label_never_makes_an_issue_a_state_issue_nor_its_absence_work(
    tmp_path: Path,
) -> None:
    """pkit judges no issue by the label (DEC-095 point 2): the one read of
    issues tells a state issue by its marker alone."""
    from _lib import issue_list

    repo = FakeRepo()
    _in_place(tmp_path, repo)  # #40 and #41, state issues with no label
    repo.repo_labels[sil.NAME] = sil.DESCRIPTION
    repo.add(50, "An issue of work.", labels=(sil.NAME,))
    listing = issue_list.list_issues(
        {}, ["--state", "open"], fields="number", gh_call=lambda argv, _c, **_k: repo(argv)
    )
    assert [row["number"] for row in listing.rows or ()] == [50]
    assert sorted(row["number"] for row in listing.state_rows) == [40, 41]


# ---- refusals ----------------------------------------------------------------------


def test_a_dry_run_creates_nothing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = _capability(tmp_path)
    repo = _repo()
    assert _create(root, repo, dry_run=True) == 0
    assert repo.writes() == [] and _created_labels(repo) == []
    assert _numbers(root)["worker-1"] is None
    out = capsys.readouterr().out
    assert "seat 2 (worker-1, worker)" in out and "seat 3" not in out
    assert f"the 1 member(s) origin/main at {TIP} names" in out


def test_it_refuses_a_file_with_other_problems(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _capability(tmp_path, TOPOLOGY + "  - name: tester\n    role: lead\n")
    repo = _repo()
    assert _create(root, repo) == 1
    assert repo.calls == []
    assert "share the name 'tester'" in capsys.readouterr().err


def test_it_refuses_where_the_default_branch_cannot_be_resolved(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    repo = _repo()
    assert _create(root, repo, run=_backbone(None, "origin/main is not fetched")) == 1
    assert repo.calls == [] and _numbers(root)["worker-1"] is None


def test_with_no_topology_or_no_new_seat_there_is_nothing_to_create(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    tp.path(root).unlink()
    assert _create(root, FakeRepo()) == 0
    tp.path(root).write_text(
        "schema_version: 1\nseats:\n  - name: planner\n    role: planner\n    state_issue: 7\n",
        encoding="utf-8",
    )
    repo = _repo()
    assert _create(root, repo) == 0 and repo.writes() == []
    repo.repo_labels[sil.NAME] = sil.DESCRIPTION
    assert _create(root, repo) == 0 and repo.writes() == [si.label_args(7, sil.NAME)]


def test_a_listing_that_fails_creates_nothing(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    repo = _repo()
    repo.failing.add("list")
    assert _create(root, repo) == 3
    assert repo.writes() == [] and _numbers(root)["worker-1"] is None
    assert _create(root, repo) == 0  # the next run goes on
    assert _numbers(root)["tester"] == 102


def test_a_creation_that_fails_stops_and_keeps_the_numbers_already_written(
    tmp_path: Path,
) -> None:
    root = _capability(tmp_path)
    repo = _repo()
    _state_issue(repo, 40, "worker-1")  # found, so its number is written first
    repo.failing.add("create")
    assert _create(root, repo) == 3
    assert _numbers(root) == {"planner": 7, "worker-1": 40, "old": None, "tester": None}


# ---- the guard (ADR-071 point 1) ------------------------------------------------------


def test_construction_every_write_it_runs_comes_from_the_seam(tmp_path: Path) -> None:
    root = _capability(tmp_path)
    repo = _repo()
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
        elif verb == "edit":  # the label a person filters state issues by (DEC-095)
            assert argv == si.label_args(int(argv[3]), sil.NAME)
        else:
            assert verb == "comment" and argv == si.comment_args(int(argv[3]), argv[5])
            body = argv[5]
            assert si.read_marker(body) is not None or provenance.FILING_MARKER in body
            assert audit_log.parse(body) is None
    listed = [argv for argv in repo.calls if argv[1:3] == ["issue", "list"]]
    assert listed and not any("--search" in argv for argv in listed)
