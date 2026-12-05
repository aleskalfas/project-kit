"""The owner summary the listings read, and the comments every write on one issue
folds (project-management DEC-086, ADR-108).

Where the topology records where owner summaries live, pkit keeps a summary of
each issue's owner on a seat's label or in a block of the description, written
at each change of owner, and the listings read it. Every write on one issue
still folds the issue's whole comment log, and no summary allows or refuses
one. These tests pin, each against GitHub faked in memory:

- the seam's one reader of a summary, for each of its four answers, and its
  constructors: the label's write, which removes before it adds, and the block's
- the end events, which name the seat, its number and the key of the claim they
  end, while the fold ends claims by number
- the setting in the topology, and the state-issue seam's machine line, its
  reader and the seat's label it writes
- the summary each change of owner writes, the guard and the claim that judge
  by the fold and mend a stale summary, a failed write listed and retried, and
  a project that records no setting, which writes none
- the clears at a seat's release and take, the proof at a take, and the setup
- the pool's reading of summaries and regions, and the listing of seats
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
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from _lib import (  # noqa: E402
    audit_log,
    default_branch,
    instance_identity,
    provenance,
    summary_retries,
    task_pool,
)
from _lib import instance_claims as ic  # noqa: E402
from _lib import instance_ownership as ownership  # noqa: E402
from _lib import state_issues as si  # noqa: E402
from _lib import topology as tp  # noqa: E402

from tests.pm_ownership_support import EARLIEST_TAKE, FakeGitHub  # noqa: E402
from tests.pm_state_issue_fakes import FakeRepo  # noqa: E402

VERSIONS = provenance.Versions(tree="1.2.3", capability="0.9.0", cli="1.2.3")
SEAT_NAMES = ("planner", "worker-1", "worker-2", "worker-3")
LABEL = ownership.SUMMARY_SEAT_LABEL
BLOCK = ownership.SUMMARY_DESCRIPTION


def _label(seat: str) -> dict[str, str]:
    """A seat's label as a listing gives it, with its marker."""
    return {
        "name": ownership.seat_label_name(seat),
        "description": ownership.seat_label_description(seat),
    }


def _summary(labels: list[Any] | None = None, body: str = "", place: str = LABEL) -> Any:
    return ownership.read_summary(labels=labels or [], body=body, place=place, seats=SEAT_NAMES)


# ---- the seam's reader and constructors (ADR-108 point 4) -----------------------------


def test_the_reader_reads_a_seats_label_as_each_of_its_four_answers() -> None:
    assert _summary([]) == ownership.Summary(ownership.NO_OWNER)
    assert _summary([_label("worker-1"), {"name": "type:task"}]).seat == "worker-1"
    doubled = _summary([_label("worker-1"), _label("worker-2")])
    assert doubled.reading == ownership.DOUBLED
    assert doubled.names("worker-2") and not doubled.holds()
    unreadable = _summary([_label("gone")])
    assert unreadable.reading == ownership.UNREADABLE and not unreadable.holds()


def test_a_label_of_a_seats_name_without_the_marker_is_no_seats() -> None:
    """A label is a seat's only where its description carries the seat's marker,
    so the adopter's own label of that name is never read as a summary."""
    assert _summary([{"name": "seat:worker-1", "description": "ours"}]).reading == (
        ownership.NO_OWNER
    )
    assert _summary(["seat:worker-1"]).reading == ownership.NO_OWNER
    marked = {"name": "seat:worker-1", "description": ownership.seat_label_description("worker-2")}
    assert ownership.seat_of_label(marked) is None


def test_the_reader_reads_a_block_as_each_of_its_four_answers() -> None:
    named = ownership.summary_body("## What\n\nx\n", "worker-2")
    assert _summary(body=named, place=BLOCK).seat == "worker-2"
    assert _summary(body="## What\n\nx\n", place=BLOCK).reading == ownership.NO_OWNER
    assert _summary(body=ownership.summary_body("", None), place=BLOCK).reading == (
        ownership.NO_OWNER
    )
    twice = named + "\n" + ownership.summary_block("worker-1")
    assert _summary(body=twice, place=BLOCK) == ownership.Summary(
        ownership.DOUBLED, ("worker-2", "worker-1")
    )
    other = ownership.summary_body("", "gone")
    assert _summary(body=other, place=BLOCK).reading == ownership.UNREADABLE
    bad = "<!-- pkit:owner-summary v=9 seat=worker-1 -->\n"
    assert _summary(body=bad, place=BLOCK).reading == ownership.UNREADABLE
    fenced = "```\n" + ownership.summary_block("worker-1") + "\n```\n"
    assert _summary(body=fenced, place=BLOCK).reading == ownership.NO_OWNER


def test_the_label_write_removes_each_other_seats_label_before_it_adds_its_own() -> None:
    writes = ownership.summary_label_writes(
        issue_number=7, labels=[_label("worker-1"), {"name": "type:task"}], seat="worker-2"
    )
    assert writes == [
        ["gh", "issue", "edit", "7", "--remove-label", "seat:worker-1"],
        ["gh", "issue", "edit", "7", "--add-label", "seat:worker-2"],
    ]
    assert (
        ownership.summary_label_writes(issue_number=7, labels=[_label("worker-2")], seat="worker-2")
        == []
    )
    assert ownership.summary_label_writes(
        issue_number=7, labels=[_label("worker-2")], seat=None
    ) == [["gh", "issue", "edit", "7", "--remove-label", "seat:worker-2"]]


def test_the_label_creation_carries_the_seats_marker_within_githubs_bounds() -> None:
    argv = ownership.seat_label_create_args(seat="w" * 40)
    assert argv[:4] == ["gh", "label", "create", "seat:" + "w" * 40]
    description = argv[argv.index("--description") + 1]
    assert len(argv[3]) <= 50 and len(description) <= 100
    assert ownership.seat_of_label({"name": argv[3], "description": description}) == "w" * 40


def test_the_block_takes_the_mirrors_place_and_leaves_one_where_two_were() -> None:
    mirror = ownership.render_mirror_body(
        "## What\n\nx\n",
        "<!-- pkit:instance-owner-mirror:begin -->\nold\n<!-- pkit:instance-owner-mirror:end -->",
    )
    placed = ownership.summary_body(mirror, "worker-1")
    assert "old" not in placed and placed.count(ownership.MIRROR_BEGIN) == 1
    twice = placed + "\n" + ownership.summary_block("worker-2") + "\n"
    once = ownership.summary_body(twice, "worker-3")
    assert _summary(body=once, place=BLOCK).seat == "worker-3"
    assert once.count(ownership.MIRROR_BEGIN) == 1
    assert ownership.summary_body(once, "worker-3") == once
    assert ownership.summary_body("## What\n\nx\n", None) == "## What\n\nx\n"


def test_the_descriptions_clear_leaves_no_region_and_no_block() -> None:
    """Where owner summaries live on the seats' labels, the region holds
    nothing (ADR-108 point 4): the clear takes each region, a mirror's among
    them, and each stray stamp, and leaves a description without one as it is
    (DEC-095 point 2)."""
    plain = "## What\n\nx\n"
    assert ownership.summary_body_cleared(plain) == plain
    assert ownership.summary_body_cleared(ownership.summary_body(plain, "worker-1")) == plain
    inside = "## What\n\n" + ownership.summary_block("worker-1") + "\n\n## Then\n\ny\n"
    assert ownership.summary_body_cleared(inside) == "## What\n\n## Then\n\ny\n"
    mirror = ownership.render_mirror_body(
        plain,
        "<!-- pkit:instance-owner-mirror:begin -->\nold\n<!-- pkit:instance-owner-mirror:end -->",
    )
    assert ownership.summary_body_cleared(mirror) == plain
    stray = plain + "<!-- pkit:owner-summary v=1 seat=worker-2 -->\n"
    assert ownership.summary_body_cleared(stray) == plain
    assert ownership.summary_body_cleared(ownership.summary_body("", "worker-1")) == ""


def test_no_script_builds_a_summary_inline() -> None:
    """ADR-041's guard reaches each of the summary's constructors (ADR-108 point
    4): the block's stamp and the label's marker live in the seam alone."""
    seam = SCRIPTS / "_lib" / "instance_ownership.py"
    for path in sorted(SCRIPTS.rglob("*.py")):
        if path == seam or "__pycache__" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        assert "pkit:owner-summary" not in text, path
        assert "(pkit:seat=" not in text, path
    assert "pkit:owner-summary" in seam.read_text(encoding="utf-8")


# ---- the end events (ADR-108 point 3) --------------------------------------------------


def _stamp(seat: str, number: int, key: str, event: str = "claim", **extra: Any) -> str:
    return ownership.format_event_comment(
        event=event, instance=number, seat=seat, seat_number=number, clone=key, **extra
    )


def _held(key: str, login: str = "me") -> Any:
    return ownership.Holder(ownership.SEAT_HELD, login, key, EARLIEST_TAKE)


def test_an_end_event_names_the_claim_it_ends_and_the_fold_ends_claims_by_number() -> None:
    gh = FakeGitHub()
    gh.add(7)
    gh.post(7, _stamp("worker-2", 2, "k2"))
    holders = {"worker-2": _held("k2")}
    folded = ownership.resolve_owner(
        comments=gh.issues[7].comments, labels=[], assignee_login="me", holders=holders
    )
    assert ownership.end_fields(folded, 2) == {"seat": "worker-2", "seat_number": 2, "clone": "k2"}
    # A release that names another key still ends the claims of its number.
    gh.post(7, _stamp("worker-2", 2, "k9", event="release"))
    after = ownership.resolve_owner(
        comments=gh.issues[7].comments, labels=[], assignee_login="me", holders=holders
    )
    assert not after.claimants


def test_a_handoffs_target_is_named_by_the_event_that_ends_its_claim() -> None:
    comment = ownership.format_event_comment(
        event="handoff", instance=1, to=3, seat="worker-3", seat_number=3, clone="k3"
    )
    folded = ownership.resolve_owner(
        comments=[{"body": comment, "author": {"login": "me"}, "id": 2000}],
        labels=[],
        assignee_login="me",
        holders={"worker-3": _held("k3")},
    )
    assert ownership.end_fields(folded, 3)["clone"] == "k3"


# ---- the setting (DEC-086 point 2) -------------------------------------------------------


def _doc(summary: Any = None) -> dict[str, Any]:
    seats = [
        {"name": "planner", "role": "planner", "organizer": True, "state_issue": 11},
        {"name": "worker-1", "role": "worker", "state_issue": 12},
        {"name": "worker-2", "role": "worker", "state_issue": 13},
        {"name": "worker-3", "role": "worker", "state_issue": 14},
    ]
    doc: dict[str, Any] = {"schema_version": 1, "seats": seats}
    if summary is not None:
        doc["settings"] = {"owner_summary": summary}
    return doc


def test_the_topology_records_where_summaries_live_or_none() -> None:
    assert tp.parse(_doc()).owner_summary is None
    assert tp.parse(_doc(LABEL)).owner_summary == LABEL
    assert tp.parse(_doc(BLOCK)).owner_summary == BLOCK
    wrong = tp.parse(_doc("label"))
    assert wrong.owner_summary is None
    assert wrong.not_understood and "owner_summary" in wrong.not_understood[0]
    assert tp.SUMMARY_PLACES == ownership.SUMMARY_PLACES
    assert not set(ownership.SUMMARY_PLACES) & set(ownership.SUBSTRATES)


def test_the_schema_holds_the_setting() -> None:
    schema = json.loads((CAPABILITY / "schemas" / "topology.schema.json").read_text())
    setting = schema["properties"]["settings"]["properties"]["owner_summary"]
    assert setting["enum"] == list(ownership.SUMMARY_PLACES)


# ---- the state-issue seam: the region's machine line, and the seat's label --------------


def test_the_regions_machine_line_names_the_holder_and_its_take() -> None:
    held = si.Fold(si.Holder("me", "k 2", "host:/x"), take=1234)
    body = si.description("seat", "worker-1", held, VERSIONS)
    assert si.read_region(body) == si.RegionHolder(si.REGION_HELD, "me", "k 2", 1234)
    free = si.description("seat", "worker-1", si.Fold(None), VERSIONS)
    assert si.read_region(free).state == si.REGION_FREE
    assert si.read_region("no region").state == si.REGION_UNKNOWN
    edited = body.replace("state=held", "state=held state=free")
    assert si.read_region(edited).state == si.REGION_UNKNOWN


def test_each_seats_holder_comes_from_its_row_or_is_unknown() -> None:
    rows = [
        {"number": 12, "body": si.description("seat", "worker-1", si.Fold(None), VERSIONS)},
        {"number": 13, "body": si.description("seat", "worker-1", si.Fold(None), VERSIONS)},
    ]
    regions = si.region_holders(rows, "seat", {"worker-1": 12, "worker-2": 13, "worker-3": 14})
    assert regions["worker-1"].state == si.REGION_FREE
    assert regions["worker-2"].state == si.REGION_UNKNOWN  # its marker names another seat
    assert regions["worker-3"].state == si.REGION_UNKNOWN  # no row: closed, say


def test_the_seats_label_is_removed_and_then_added_on_its_state_issue() -> None:
    repo = FakeRepo(repo_labels={"seat:worker-1": ownership.seat_label_description("worker-1")})
    repo.add(12, "x", labels=("seat:worker-1",))
    run = si.StateRun(repo, si.Writers.closed(["me"]), VERSIONS)
    remove = ownership.seat_label_args(issue_number=12, seat="worker-1", remove=True)
    add = ownership.seat_label_args(issue_number=12, seat="worker-1")
    assert si.write_label(remove, add, run).outcome == si.WROTE
    assert [argv[4] for argv in repo.writes()] == ["--remove-label", "--add-label"]
    repo.failing.add("add-label")
    failed = si.write_label(remove, add, run)
    assert failed.outcome == si.FAILED and "the addition of the label failed" in str(failed.cause)


# ---- the summary each change of owner writes (DEC-086 points 3 and 5) --------------------


@pytest.fixture
def root(tmp_path: Path) -> Path:
    path = tmp_path / ".pkit" / "capabilities" / "project-management"
    (path / "project" / "instance").mkdir(parents=True)
    return path


def _clone(root: Path, place: str | None = LABEL, holders: dict | None = None, me: int = 2) -> Any:
    seated = (
        holders
        if holders is not None
        else {
            "worker-1": _held("k1"),
            "worker-2": _held("k2"),
            "worker-3": _held("k3"),
        }
    )
    name = f"worker-{me}"
    return ic.Clone(
        me, "comment", "me", root, ic.Seat(name, me, "worker"), f"k{me}", seated, summary=place
    )


def _gh(*names: str) -> FakeGitHub:
    gh = FakeGitHub()
    for seat in names or SEAT_NAMES:
        gh.repo_labels.add(ownership.seat_label_name(seat))
        gh.label_descriptions[ownership.seat_label_name(seat)] = ownership.seat_label_description(
            seat
        )
    return gh


def _events(gh: FakeGitHub, n: int) -> list[audit_log.Event]:
    return [e for e in (audit_log.parse(c["body"]) for c in gh.issues[n].comments) if e]


def test_a_claim_that_wins_writes_the_seats_label_and_renders_no_mirror(root: Path) -> None:
    gh = _gh()
    gh.add(7, labels=("seat:worker-3",))
    result = ic.claim(7, _clone(root), {}, run=gh)
    assert result.outcome == ic.CLAIMED
    assert gh.issues[7].labels == ["seat:worker-2"]
    assert ownership.MIRROR_BEGIN not in gh.issues[7].body


def test_a_claim_that_wins_writes_the_block_where_the_description_holds_it(root: Path) -> None:
    gh = _gh()
    gh.add(7)
    assert ic.claim(7, _clone(root, BLOCK), {}, run=gh).outcome == ic.CLAIMED
    assert _summary(body=gh.issues[7].body, place=BLOCK).seat == "worker-2"


def test_a_block_a_concurrent_edit_lost_is_written_once_more_and_no_third_time(root: Path) -> None:
    gh = _gh()
    gh.add(7)

    def lose(number: int, seen: int) -> None:
        if seen < 2:
            gh.issues[number].body = "## What\n\nedited by a person\n"

    gh.on_body = lose
    ic.claim(7, _clone(root, BLOCK), {}, run=gh)
    assert gh.bodies_written[7] == 2
    assert _summary(body=gh.issues[7].body, place=BLOCK).reading == ownership.NO_OWNER


def test_with_no_setting_no_summary_is_written(root: Path) -> None:
    """DEC-086 point 2: where the topology records none, the mirror stands, and
    no label or block is written."""
    gh = _gh()
    gh.add(7)
    ic.claim(7, _clone(root, None), {}, run=gh)
    assert gh.issues[7].labels == []
    assert "**Owner:** instance 2 (worker-2)" in gh.issues[7].body
    assert "pkit:owner-summary" not in gh.issues[7].body


def test_the_guard_judges_by_the_fold_whatever_the_summary_says_and_mends_it(root: Path) -> None:
    """A summary that names this clone's seat lets no write through, and one
    that names another seat refuses none: the comments decide (DEC-086 point
    1). Refusing on another seat's claim, the guard mends the summary."""
    gh = _gh()
    gh.add(7, labels=("seat:worker-2",))
    gh.post(7, _stamp("worker-1", 1, "k1"))
    decision = ic.guard(
        7, _clone(root), {}, verb="start-work", flag="--bypass", bypass=None, run=gh
    )
    assert decision.refused
    assert gh.issues[7].labels == ["seat:worker-1"]
    gh.add(8, labels=("seat:worker-1",))
    passed = ic.guard(8, _clone(root), {}, verb="start-work", flag="--bypass", bypass=None, run=gh)
    assert passed.outcome == ic.PASSED
    assert gh.issues[8].labels == ["seat:worker-1"]


def test_a_dry_runs_guard_mends_nothing(root: Path) -> None:
    gh = _gh()
    gh.add(7)
    gh.post(7, _stamp("worker-1", 1, "k1"))
    ic.guard(7, _clone(root), {}, verb="x", flag="--bypass", bypass=None, dry_run=True, run=gh)
    assert gh.issues[7].labels == []


def test_a_claim_that_finds_another_seats_claim_mends_the_summary(root: Path) -> None:
    gh = _gh()
    gh.add(7)
    gh.post(7, _stamp("worker-1", 1, "k1"))
    assert ic.claim(7, _clone(root), {}, run=gh).outcome == ic.ELSEWHERE
    assert gh.issues[7].labels == ["seat:worker-1"]


def test_the_loser_abandons_naming_its_seat_and_key_and_leaves_the_winners_summary(
    root: Path,
) -> None:
    gh = _gh()
    gh.add(7)

    def rival(number: int, seen: int) -> None:
        if seen == 1:
            gh.post(number, _stamp("worker-1", 1, "k1"))

    gh.on_view = rival
    assert ic.claim(7, _clone(root), {}, run=gh).outcome == ic.LOST
    abandon = _events(gh, 7)[-1]
    assert abandon.type == "abandon"
    assert (abandon.get("seat"), abandon.get("seat_number"), abandon.get("clone")) == (
        "worker-2",
        "2",
        "k2",
    )
    assert gh.issues[7].labels == ["seat:worker-1"]


def test_a_release_names_the_claim_it_ends_and_clears_the_summary(root: Path) -> None:
    gh = _gh()
    gh.add(7, labels=("seat:worker-2",))
    gh.post(7, _stamp("worker-2", 2, "k2"))
    assert ic.release(7, _clone(root), {}, run=gh).outcome == ic.RELEASED
    release = _events(gh, 7)[-1]
    assert (release.type, release.get("seat"), release.get("clone")) == (
        "release",
        "worker-2",
        "k2",
    )
    assert gh.issues[7].labels == []


def test_a_fold_that_leaves_a_claim_unjudged_writes_none_and_lists_the_issue(root: Path) -> None:
    """A claim that wins against a higher claim it cannot judge, posted in the
    same instant, writes no summary: the issue is listed for the next command."""
    gh = _gh()
    gh.add(7)

    def rival(number: int, seen: int) -> None:
        if seen == 1:
            gh.post(number, _stamp("worker-3", 3, "k3"))

    gh.on_view = rival
    holders = {"worker-2": _held("k2"), "worker-3": ownership.Holder(ownership.SEAT_UNREAD)}
    result = ic.claim(7, _clone(root, holders=holders), {}, run=gh)
    assert result.outcome == ic.CLAIMED
    assert gh.issues[7].labels == []
    assert summary_retries.read(root) == (summary_retries.Entry(7),)
    assert any("cannot judge" in note for note in result.notes)


def test_a_failed_write_is_listed_and_the_next_command_writes_what_the_comments_say(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    gh = _gh()
    gh.add(7)
    gh.failing.add("add-label")
    result = ic.claim(7, _clone(root), {}, run=gh)
    assert result.outcome == ic.CLAIMED
    assert gh.issues[7].labels == []
    assert summary_retries.read(root) == (summary_retries.Entry(7),)
    ic.retry_summaries(_clone(root), {}, run=gh)
    assert gh.issues[7].labels == ["seat:worker-2"]
    assert summary_retries.read(root) == ()
    assert "is written" in capsys.readouterr().err


def test_a_write_refused_for_want_of_rights_is_reported_and_not_retried(root: Path) -> None:
    gh = _gh()
    gh.add(7, labels=("seat:worker-1",))
    gh.failing.add("remove-label-forbidden")
    result = ic.claim(7, _clone(root), {}, run=gh)
    assert any("for want of rights under `owner_summary: seat-label`" in n for n in result.notes)
    assert summary_retries.read(root) == ()


def test_a_retry_of_a_closed_issue_leaves_the_list(root: Path) -> None:
    gh = _gh()
    gh.add(7).state = "CLOSED"
    summary_retries.add(root, [summary_retries.Entry(7)])
    ic.retry_summaries(_clone(root), {}, run=gh)
    assert summary_retries.read(root) == ()


def test_a_list_this_code_does_not_write_refuses_work(root: Path) -> None:
    (root / summary_retries.LIST_RELATIVE).write_text("not json", encoding="utf-8")
    assert "takes no work" in (ic.clears_pending(root) or "")
    with pytest.raises(summary_retries.Unreadable) as raised:
        summary_retries.read(root)
    assert "not json" not in str(raised.value)


# ---- the clears at a seat's release and take (DEC-086 point 6) ---------------------------


def test_a_seats_clear_reaches_every_open_issue_and_lists_what_failed_as_the_takes(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ic, "CLEAR_LIMIT", 2)
    repo = FakeRepo(
        repo_labels={
            ownership.seat_label_name(s): ownership.seat_label_description(s) for s in SEAT_NAMES
        }
    )
    for number, labels in (
        (21, ("seat:worker-2",)),
        (22, ("seat:worker-1", "seat:worker-2")),
        (23, ("seat:worker-1",)),
        (24, ("seat:worker-2",)),
    ):
        repo.add(number, "x", labels=labels)

    def clear() -> Any:
        return ic.clear_seat(
            "worker-2",
            place=LABEL,
            seats=SEAT_NAMES,
            gh=repo,
            capability_root=root,
            versions=VERSIONS,
            take=True,
        )

    repo.failing.add("remove-label")
    cleared = clear()
    assert {n for n, _ in cleared.failed} == {24}
    assert set(cleared.cleared) == {21, 22}
    assert repo.issues[23].labels == ["seat:worker-1"]
    assert summary_retries.read(root) == (summary_retries.Entry(24, "worker-2"),)
    assert "#24" in (ic.clears_pending(root) or "")
    retried = _clone(root, holders={"worker-2": _held("k2")})
    ic.retry_summaries(retried, {}, run=repo)
    assert repo.issues[24].labels == []
    assert ic.clears_pending(root) is None


# ---- the proof and the clears at a take, and the release (take-seat, release-seat) ------


SEATS = [
    {"name": "planner", "role": "planner", "organizer": True, "state_issue": 11},
    {"name": "worker-1", "role": "worker", "state_issue": 12},
    {"name": "worker-2", "role": "worker", "state_issue": 13},
]
TOPOLOGY_REL = ".pkit/capabilities/project-management/project/topology.yaml"
MEMBERS_REL = ".pkit/capabilities/project-management/project/members.yaml"
TIP = "c0ffee"


def _script(file: str) -> Any:
    name = "pm_summary_" + file.removesuffix(".py").replace("-", "_") + "_under_test"
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / file)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


TAKE = _script("take-seat.py")
RELEASE = _script("release-seat.py")
CREATE = _script("create-seats.py")


@pytest.fixture(autouse=True)
def fresh_branch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(default_branch, "_read", {})
    monkeypatch.setattr(default_branch, "_warned", set())


def _backbone() -> Any:
    def run(argv: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        branch = {"ref": "origin/main", "tip": TIP, "fork": TIP, "resolved": "remote"}
        document = {
            "schema_version": 1,
            "default_branch": {
                "name": "main",
                "source": "default",
                "ref": "origin/main",
                "commit": TIP,
                "resolved": "remote",
                "problem": None,
                "unborn": False,
            },
            "base": {**branch, "problem": None},
        }
        return subprocess.CompletedProcess(argv, 0, json.dumps(document), "")

    return run


def _git(place: str | None) -> Any:
    doc: dict[str, Any] = {"schema_version": 1, "seats": SEATS}
    if place is not None:
        doc["settings"] = {"owner_summary": place}
    files = {
        MEMBERS_REL: json.dumps({"members": [{"github_login": "me"}, {"github_login": "you"}]}),
        TOPOLOGY_REL: json.dumps(doc),
    }

    def run(args: list[str]) -> subprocess.CompletedProcess[str]:
        if args[0] == "ls-tree":
            rel = args[-1]
            return subprocess.CompletedProcess(args, 0, f"{rel}\0" if rel in files else "", "")
        return subprocess.CompletedProcess(args, 0, files[args[2].partition(":")[2]], "")

    return run


def _seat_repo(*, labels: bool = True) -> FakeRepo:
    repo = FakeRepo()
    if labels:
        repo.repo_labels.update(
            {
                ownership.seat_label_name(s["name"]): ownership.seat_label_description(s["name"])
                for s in SEATS
            }
        )
    for seat in SEATS:
        number, name = seat["state_issue"], seat["name"]
        repo.add(
            number, si.description("seat", name, si.Fold(None), VERSIONS), title=f"Seat {name}"
        )
        repo.post(number, si.marker_comment("seat", name, VERSIONS))
    return repo


def _take(root: Path, repo: FakeRepo, place: str | None, **kw: Any) -> int:
    return TAKE.take_seat(
        root,
        name="worker-1",
        role=None,
        agent="project-manager",
        login="me",
        gh=repo,
        run=_backbone(),
        git=_git(place),
        versions=VERSIONS,
        **kw,
    )


def test_a_take_proves_its_label_write_on_its_state_issue_then_clears(root: Path) -> None:
    repo = _seat_repo()
    repo.add(30, "## What\n\nx\n", labels=("seat:worker-1",))
    repo.add(31, "## What\n\nx\n", labels=("seat:worker-2",))
    assert _take(root, repo, LABEL) == 0
    label_writes = [
        argv for argv in repo.writes() if argv[2] == "edit" and "--body-file" not in argv
    ]
    assert label_writes[:2] == [
        ["gh", "issue", "edit", "12", "--remove-label", "seat:worker-1"],
        ["gh", "issue", "edit", "12", "--add-label", "seat:worker-1"],
    ]
    assert repo.issues[30].labels == []
    assert repo.issues[31].labels == ["seat:worker-2"]
    assert instance_identity.read_seat_hint(root) == "worker-1"


def test_a_take_whose_proof_fails_refuses_names_the_setting_and_releases_the_seat(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _seat_repo(labels=False)
    assert _take(root, repo, LABEL) == 1
    err = capsys.readouterr().err
    assert "under `owner_summary: seat-label`" in err and "is released" in err
    found = si.read(12, "seat", "worker-1", si.StateRun(repo, si.Writers.closed(["me"]), VERSIONS))
    assert found.fold is not None and found.fold.holder is None
    assert instance_identity.read_seat_hint(root) is None


def test_under_the_description_the_takes_region_is_its_proof(root: Path) -> None:
    repo = _seat_repo()
    repo.add(30, ownership.summary_body("## What\n\nx\n", "worker-1"))
    assert _take(root, repo, BLOCK) == 0
    region = si.read_region(repo.issues[12].body)
    assert region.state == si.REGION_HELD and region.take is not None
    assert _summary(body=repo.issues[30].body, place=BLOCK).reading == ownership.NO_OWNER
    repo2 = _seat_repo()
    repo2.failing.add("edit")
    other = root.parent / "other" / "project-management"
    (other / "project").mkdir(parents=True)
    assert _take(other, repo2, BLOCK) == 1


def test_with_no_setting_a_take_proves_and_clears_nothing(root: Path) -> None:
    repo = _seat_repo()
    repo.add(30, "## What\n\nx\n", labels=("seat:worker-1",))
    assert _take(root, repo, None) == 0
    assert repo.issues[30].labels == ["seat:worker-1"]
    assert all("--add-label" not in argv for argv in repo.writes())


def test_a_release_clears_the_seats_summaries(root: Path) -> None:
    repo = _seat_repo()
    assert _take(root, repo, LABEL) == 0
    repo.add(30, "## What\n\nx\n", labels=("seat:worker-1",))
    code = RELEASE.release_own(
        root, name=None, login="me", gh=repo, run=_backbone(), git=_git(LABEL), versions=VERSIONS
    )
    assert code == 0
    assert repo.issues[30].labels == []


# ---- the setup (create-seats --owner-summaries) ----------------------------------------


def _write_topology(root: Path, place: str | None = None) -> None:
    doc: dict[str, Any] = {"schema_version": 1, "seats": SEATS}
    if place is not None:
        doc["settings"] = {"owner_summary": place}
    (root / "project" / "topology.yaml").write_text(json.dumps(doc), encoding="utf-8")


def _recorded(root: Path) -> str | None:
    """Where the working tree's topology records that owner summaries live."""
    tree = tp.read_working_tree(root)
    assert tree is not None
    return tree.owner_summary


def _setup(
    root: Path, repo: FakeRepo, place: str | None = None, *, chosen: str | None = LABEL
) -> int:
    """The setup under --yes, over a topology that records ``place``, with
    ``chosen`` the place --owner-summaries names, or None for the bare flag."""
    _write_topology(root, place)
    return CREATE.create_seats(
        root,
        gh=repo,
        yes=True,
        owner_summaries=True,
        place=chosen,
        run=_backbone(),
        git=_git(place),
        versions=VERSIONS,
    )


def test_the_setup_creates_each_seats_label_records_it_and_writes_every_summary(
    root: Path,
) -> None:
    repo = _seat_repo(labels=False)
    repo.add(30, "## What\n\nx\n", assignees=("me",))
    repo.post(30, _stamp("worker-2", 3, "k9"), author="me")
    repo.add(31, "## What\n\nx\n", assignees=("me",), labels=("seat:worker-1",))
    repo.repo_labels["seat:worker-1"] = ownership.seat_label_description("worker-1")
    assert _setup(root, repo) == 0
    assert _recorded(root) == LABEL
    assert set(repo.repo_labels) == {f"seat:{s['name']}" for s in SEATS}
    # The claim names a seat whose state issue shows it free: it counts for none.
    assert repo.issues[30].labels == []
    assert repo.issues[31].labels == []


def test_the_setups_sweep_writes_the_seat_whose_claim_counts(root: Path) -> None:
    repo = _seat_repo()
    hold = audit_log.event(si.CLAIM, key="worker-2", clone="k9", place="host:/clone")
    repo.post(13, audit_log.build(hold, versions=VERSIONS), author="me")
    repo.add(30, "## What\n\nx\n", assignees=("me",))
    repo.post(30, _stamp("worker-2", 3, "k9"), author="me")
    assert _setup(root, repo) == 0
    assert repo.issues[30].labels == ["seat:worker-2"]


def test_the_setup_records_the_description_where_the_person_chooses_it(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """An account that may create labels may still keep owner summaries in
    each Task's description: the setup creates no label (DEC-095 point 2)."""
    repo = _seat_repo(labels=False)
    assert _setup(root, repo, chosen=BLOCK) == 0
    assert _recorded(root) == BLOCK
    assert repo.repo_labels == {}
    assert not any(argv[1:3] == ["label", "create"] for argv in repo.calls)
    assert "owner summaries live on: description, as chosen" in capsys.readouterr().out


def test_the_setup_records_nothing_where_a_seats_label_fails_to_be_created(
    root: Path,
) -> None:
    """GitHub answers some of its own failures as it answers a refusal for
    want of rights, so a label that fails to be created, whatever GitHub said,
    never chooses the summaries' place (DEC-095 point 2)."""
    repo = _seat_repo(labels=False)
    repo.failing.add("label-create")  # an HTTP 403, from an account the read says may
    assert _setup(root, repo) == 3
    assert _recorded(root) is None


def test_the_setup_adopts_no_label_of_a_seats_name_that_lacks_the_marker(root: Path) -> None:
    repo = _seat_repo(labels=False)
    repo.repo_labels["seat:worker-2"] = "the adopter's own"
    assert _setup(root, repo) == 1
    assert _recorded(root) is None
    assert "seat:worker-1" not in repo.repo_labels


def test_where_the_labels_are_recorded_a_seat_whose_label_cannot_be_created_stops(
    root: Path,
) -> None:
    repo = _seat_repo(labels=False)
    repo.failing.add("label-create")
    assert _setup(root, repo, LABEL, chosen=None) == 3


def test_where_the_labels_are_recorded_the_read_of_rights_stops_nothing(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Below write access, the account likely may not create a seat's label,
    and the question says so; the read only advises, so the run tries the
    labels, which a role such as GitHub's Moderate one may create."""
    repo = _seat_repo(labels=False)
    repo.permissions = {"admin": False, "maintain": False, "push": False}
    assert _setup(root, repo, LABEL, chosen=None) == 0
    assert set(repo.repo_labels) == {f"seat:{s['name']}" for s in SEATS}
    out = capsys.readouterr().out
    assert "may not create labels" in out
    assert f"description: {ownership.seat_label_description('worker-1')}" in out


def test_a_setup_that_chooses_the_labels_clears_each_block_from_the_descriptions(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """One place holds the summaries: moving them to the seats' labels takes
    each block out of the descriptions, which pkit would no longer read and
    no clone would keep true (DEC-095 point 2)."""
    repo = _seat_repo()
    repo.add(30, ownership.summary_body("## What\n\nx\n", "worker-1"), assignees=("me",))
    repo.add(31, "## What\n\ny\n", assignees=("me",))
    assert _setup(root, repo, BLOCK, chosen=LABEL) == 0
    assert _recorded(root) == LABEL
    assert ownership.MIRROR_BEGIN not in repo.issues[30].body
    assert _summary(body=repo.issues[30].body, place=BLOCK).reading == ownership.NO_OWNER
    assert repo.issues[31].body == "## What\n\ny\n"
    assert "1 cleared from the place not chosen" in capsys.readouterr().out


def test_a_setup_that_chooses_the_description_removes_each_seats_label(root: Path) -> None:
    repo = _seat_repo()
    repo.add(30, "## What\n\nx\n", assignees=("me",), labels=("seat:worker-1", "type:task"))
    assert _setup(root, repo, LABEL, chosen=BLOCK) == 0
    assert _recorded(root) == BLOCK
    assert repo.issues[30].labels == ["type:task"]


def test_a_setup_run_again_sweeps_the_place_not_chosen_again(root: Path) -> None:
    """Until the change lands, clones that read the default branch keep
    writing in the place it records; the setup run again once it lands, with
    the place already recorded, clears what they wrote (DEC-095 point 2)."""
    repo = _seat_repo()
    repo.add(30, ownership.summary_body("## What\n\nx\n", "worker-1"), assignees=("me",))
    assert _setup(root, repo, LABEL, chosen=None) == 0
    assert ownership.MIRROR_BEGIN not in repo.issues[30].body


def test_a_clear_that_fails_is_named_and_fails_nothing(
    root: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _seat_repo()
    repo.add(30, "## What\n\nx\n", assignees=("me",), labels=("seat:worker-1",))
    repo.failing.add("remove-label")
    assert _setup(root, repo, LABEL, chosen=BLOCK) == 0
    assert _recorded(root) == BLOCK
    assert repo.issues[30].labels == ["seat:worker-1"]
    assert "#30's summary in the place not chosen was not cleared" in capsys.readouterr().err


# ---- the pool (DEC-086 point 7) -------------------------------------------------------


def _candidate(number: int, state: str = task_pool.BACKLOG) -> task_pool.Candidate:
    return task_pool.Candidate(number, "t", state, None, None, None, 0, assigned=True)


def _offers(rows: list[dict], regions: dict, among: bool = True) -> dict[int, task_pool.Offer]:
    asked: list[Any] = []

    def answer(pairs: Any) -> list[bool]:
        asked.extend(pairs)
        return [among] * len(pairs)

    out = task_pool.summary_offers(
        rows,
        [_candidate(r["number"]) for r in rows],
        place=LABEL,
        seats=SEAT_NAMES,
        own_seat="worker-2",
        regions=regions,
        among=answer,
    )
    return out


def test_the_pool_offers_what_no_owner_holds_and_passes_by_what_another_seat_holds() -> None:
    held = si.RegionHolder(si.REGION_HELD, "you", "k1", 5)
    rows = [
        {"number": 1, "labels": [], "assignees": [{"login": "you"}]},
        {"number": 2, "labels": [_label("worker-1"), _label("worker-3")], "assignees": []},
        {"number": 3, "labels": [_label("gone")], "assignees": []},
        {"number": 4, "labels": [_label("worker-2")], "assignees": [{"login": "me"}]},
        {"number": 5, "labels": [_label("worker-1")], "assignees": [{"login": "you"}]},
        {"number": 6, "labels": [_label("worker-3")], "assignees": [{"login": "you"}]},
        {"number": 7, "labels": [_label("planner")], "assignees": [{"login": "you"}]},
    ]
    regions = {
        "worker-1": held,
        "worker-3": si.RegionHolder(si.REGION_FREE),
        "planner": si.RegionHolder(si.REGION_UNKNOWN),
    }
    offers = _offers(rows, regions)
    verdicts = {n: o.verdict for n, o in offers.items()}
    assert verdicts == {
        1: task_pool.OFFERED,
        2: task_pool.OFFERED,
        3: task_pool.OFFERED,
        4: task_pool.OWN,
        5: task_pool.HELD,
        6: task_pool.OFFERED,
        7: task_pool.OFFERED,
    }
    assert _offers([rows[4]], regions, among=False)[5].verdict == task_pool.OFFERED


def test_the_pools_fold_of_an_offered_task_mends_its_summary(root: Path) -> None:
    gh = _gh()
    gh.add(7)
    gh.post(7, _stamp("worker-1", 1, "k1"))
    resolution = ic.read_owner(7, _clone(root), {}, run=gh, mend=True)
    assert resolution is not None and resolution.winner == 1
    assert gh.issues[7].labels == ["seat:worker-1"]
    gh.issues[7].labels.clear()
    ic.read_owner(7, _clone(root), {}, run=gh)
    assert gh.issues[7].labels == []
