"""The conversion of the existing `## Dependencies` sections into waits —
`_lib/wait_conversion`, `convert-waits` ([project-management:DEC-085-issue-waits] point 10,
[pkit:ADR-109] points 3 and 5) — and the check of the project's waits, `check-waits`.

The conversion proposes the waits each open issue's section means, sorting each issue it
names as a proposed wait, no wait or unclear, flags each proposed wait the writer would
refuse, and proposes the declaration for a Task that records and is proposed none. It writes
only what a person accepted, through the writer, paced beneath GitHub's limits, and
proposes nothing already recorded, so it may run again.

GitHub is faked by `World` (`tests/pm_waits_world`): EPIC #1 holds Features #5 and #6.
"""

from __future__ import annotations

import io
import json
from types import SimpleNamespace
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.in_process import CAPABILITIES, load, run_main
from tests.pm_waits_world import Issue, World

(
    waits,
    wait_graph,
    wait_writes,
    wait_links,
    wait_conversion,
    containment,
    axis_labels,
    convert_waits,
    check_waits,
) = load(
    "project-management",
    "waits",
    "wait_graph",
    "wait_writes",
    "wait_links",
    "wait_conversion",
    "containment",
    "axis_labels",
    "convert-waits.py",
    "check-waits.py",
)

ROOT = CAPABILITIES / "project-management"
ISSUE_TYPES = YAML(typ="safe").load((ROOT / "schemas" / "issue-types.yaml").read_text("utf-8"))
NATIVE = axis_labels.WaitsSelection()


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch) -> World:
    fake = World()
    for module in (waits, containment, wait_links, wait_writes):
        monkeypatch.setattr(module, "_gh_call", fake)
    monkeypatch.setattr(waits, "_default_branch", lambda config: "main")
    waits.forget_service_answers()
    fake.add(
        Issue(1, title="[EPIC] An epic", body="Milestone: [#3](../milestone/3)\n"),
        Issue(5, title="[Feature] A feature", body="EPIC: #1\n", parent=1),
        Issue(6, title="[Feature] Another", body="EPIC: #1\n", parent=1),
    )
    return fake


def _task(number: int, deps: str | None = None, parent: int = 5, **kw: Any) -> Issue:
    section = f"\n\n## Dependencies\n\n{deps}\n" if deps is not None else "\n\n## What\n\nx\n"
    return Issue(number, body=f"Feature: #{parent}{section}", parent=parent, **kw)


def _run(*, gh_call=None) -> tuple[Any, Any, Any]:
    reader = waits.Reader({}, selection=NATIVE, issue_types=ISSUE_TYPES)
    graph = wait_graph.Graph.read({}, reader, selection=NATIVE)
    writer = wait_writes.Writer(
        {},
        reader=reader,
        selection=NATIVE,
        key_on=False,
        issue_types=ISSUE_TYPES,
        capability_root=ROOT,
        gh_call=gh_call,
        graph=graph,
    )
    return reader, graph, writer


def _proposals() -> dict[int, Any]:
    reader, graph, writer = _run()
    return {proposal.issue: proposal for proposal in wait_conversion.propose(graph, writer, reader)}


def _sorts(proposal: Any) -> dict[int, str]:
    return {named.number: named.sort for named in proposal.named}


# ---- sorting what a section names -----------------------------------------------------


def test_each_issue_a_section_names_is_sorted_by_what_its_line_says(world) -> None:
    deps = (
        "- After #20 lands\n"
        "- Blocks #21, which builds on this\n"
        "- #22: the record this rests on\n"
        "- Depends on #23 and #24\n"
        "- #10 is this Task itself\n"
        "- Part of #5"
    )
    world.add(_task(10, deps), *(_task(n, parent=6) for n in range(20, 25)))
    proposal = _proposals()[10]
    assert _sorts(proposal) == {
        20: wait_conversion.PROPOSED,
        21: wait_conversion.NO_WAIT,
        22: wait_conversion.UNCLEAR,
        23: wait_conversion.PROPOSED,
        24: wait_conversion.PROPOSED,
        10: wait_conversion.NO_WAIT,
        5: wait_conversion.NO_WAIT,
    }
    why = {named.number: named.why for named in proposal.named}
    assert why[5] == "#5 is #10's own ancestor"
    assert why[10] == "the issue itself"
    assert why[21] == "its line says that #21 waits on #10"
    assert all(named.refused is None for named in proposal.proposed)


def test_a_list_takes_what_the_line_that_opens_it_says(world) -> None:
    world.add(
        _task(10, "Depends on:\n- #20\n- #21\n\nRelated:\n- #22"),
        *(_task(n, parent=6) for n in (20, 21, 22)),
    )
    assert _sorts(_proposals()[10]) == {
        20: wait_conversion.PROPOSED,
        21: wait_conversion.PROPOSED,
        22: wait_conversion.UNCLEAR,
    }


def test_lines_that_say_both_leave_the_issue_unclear(world) -> None:
    world.add(_task(10, "- After #20\n- Blocks #20 too"), _task(20, parent=6))
    (named,) = _proposals()[10].named
    assert named.sort == wait_conversion.UNCLEAR


def test_a_wait_already_recorded_is_proposed_no_more(world) -> None:
    world.add(
        _task(10, "- Blocked by: #20\n- After #21\n- After #22", blocked_by=[21]),
        *(_task(n, parent=6) for n in (20, 21, 22)),
    )
    assert _sorts(_proposals()[10]) == {22: wait_conversion.PROPOSED}


def test_a_proposed_wait_the_writer_would_refuse_is_flagged_with_why(world) -> None:
    world.add(_task(10, "- Needs #20"), _task(20, parent=6, blocked_by=[10]))
    (named,) = _proposals()[10].named
    assert named.sort == wait_conversion.PROPOSED
    assert named.refused is not None and "closes a loop of waits" in named.refused


def test_closed_issues_are_not_converted(world) -> None:
    world.add(_task(10, "- After #20", state="closed", reason="completed"), _task(20, parent=6))
    assert 10 not in _proposals()


# ---- the declaration -------------------------------------------------------------------------


def test_a_task_that_records_and_is_proposed_no_wait_is_proposed_the_declaration(world) -> None:
    world.add(
        _task(10, "- #20: context"),
        _task(11),
        _task(12, "- Blocked by: nothing"),
        _task(13, "- After #20"),
        _task(14, blocked_by=[20]),
        _task(20, parent=6, deps="- Blocked by: nothing"),
    )
    proposals = _proposals()
    assert proposals[10].declare and proposals[11].declare
    assert 12 not in proposals and 14 not in proposals
    assert not proposals[13].declare
    assert not any(proposal.declare for proposal in proposals.values() if not proposal.task)


def test_a_task_whose_links_cannot_be_read_is_proposed_no_declaration(world) -> None:
    world.add(_task(10))
    world.listed_only[10] = 0
    world.issues[10].blocked_by = [6]
    world.links_fail.add(10)
    proposal = _proposals()[10]
    assert not proposal.declare
    assert proposal.note is not None and "could not be read" in proposal.note


# ---- the file ------------------------------------------------------------------------------


def test_the_file_accepts_nothing_until_a_person_says_so(world) -> None:
    world.add(_task(10, "- After #20"), _task(20, parent=6, deps="- Blocked by: nothing"))
    reader, graph, writer = _run()
    text = wait_conversion.dump(wait_conversion.propose(graph, writer, reader))
    assert text.startswith("# The waits each open issue's")
    accepted = wait_conversion.load(text)
    assert isinstance(accepted, wait_conversion.Accepted) and accepted.empty
    document = YAML(typ="safe").load(text)
    (entry,) = document["issues"]
    assert entry["issue"] == 10
    assert entry["waits"][0] == {
        "on": 20,
        "sorted": "proposed",
        "why": "its line says that #10 waits on #20",
        "lines": ["- After #20"],
        "accept": False,
    }
    assert entry["declare_nothing"] == {"proposed": False, "accept": False}


def _file(*issues: dict[str, Any], version: int = 1) -> str:
    buffer = io.StringIO()
    YAML().dump({"version": version, "issues": list(issues)}, buffer)
    return buffer.getvalue()


def test_the_file_gives_what_the_person_accepted_and_their_own_waits() -> None:
    text = _file(
        {"issue": 10, "waits": [{"on": 20, "accept": True}, {"on": 21, "accept": False}]},
        {"issue": 11, "waits": [{"on": 22, "accept": True}]},
        {"issue": 12, "declare_nothing": {"proposed": True, "accept": True}},
    )
    accepted = wait_conversion.load(text)
    assert accepted == wait_conversion.Accepted(((10, 20), (11, 22)), (12,))


@pytest.mark.parametrize(
    ("text", "said"),
    [
        (_file({"issue": 10}, version=2), "`version` is 2, not 1"),
        (_file({"issue": "x"}), "issue entry 1 names no issue number"),
        (_file({"issue": 10, "waits": [{"on": 20, "accept": "yes"}]}), "not true or false"),
        (
            _file(
                {
                    "issue": 10,
                    "waits": [{"on": 20, "accept": True}],
                    "declare_nothing": {"accept": True},
                }
            ),
            "do not stand together",
        ),
        (_file({"issue": 10}, {"issue": 10}), "appears more than once"),
        ("- [", "the file is not YAML"),
    ],
)
def test_a_file_that_does_not_read_counts_for_nothing(text: str, said: str) -> None:
    problems = wait_conversion.load(text)
    assert isinstance(problems, list) and any(said in problem for problem in problems)


# ---- writing what the person accepted --------------------------------------------------------


def _pacer(world: World, **kw: Any) -> Any:
    clock = SimpleNamespace(now=0.0, slept=[])

    def sleep(seconds: float) -> None:
        clock.slept.append(seconds)
        clock.now += seconds

    pacer = wait_conversion.Pacer(world, clock=lambda: clock.now, sleep=sleep, **kw)
    return pacer, clock


def test_the_accepted_waits_and_declarations_are_written_through_the_writer(world) -> None:
    world.add(
        _task(10, "- After #20, which decides the form"),
        _task(11, "- #20: context"),
        _task(20, parent=6, deps="- Blocked by: nothing"),
    )
    pacer, _ = _pacer(world)
    _, _, writer = _run(gh_call=pacer)
    accepted = wait_conversion.Accepted(((10, 20),), (11,))
    applied = wait_conversion.apply(accepted, writer, pacer)
    assert [result.outcome for result in applied.results] == [wait_writes.WRITTEN] * 2
    assert world.writes == [("body", 10), ("link", 10, 20), ("body", 11)]
    # The prose stays as it stood; the writer adds its own line beside it.
    assert "- After #20, which decides the form" in world.issues[10].body
    assert "Blocked by: nothing" in world.issues[11].body.splitlines()
    assert pacer.made == 3


def test_two_accepted_waits_that_close_a_loop_between_them_are_not_both_written(world) -> None:
    world.add(_task(10, "- After #20"), _task(20, parent=6, deps="- After #10"))
    pacer, _ = _pacer(world)
    _, _, writer = _run(gh_call=pacer)
    applied = wait_conversion.apply(
        wait_conversion.Accepted(((10, 20), (20, 10)), ()), writer, pacer
    )
    first, second = applied.results
    assert first.outcome == wait_writes.WRITTEN
    assert second.outcome == wait_writes.REFUSED and "closes a loop of waits" in second.detail
    assert ("link", 20, 10) not in world.writes


def test_the_writes_wait_out_a_minutes_limit(world) -> None:
    world.add(*(_task(n) for n in (10, 11, 12)))
    pacer, clock = _pacer(world, per_minute=2)
    _, _, writer = _run(gh_call=pacer)
    applied = wait_conversion.apply(wait_conversion.Accepted((), (10, 11, 12)), writer, pacer)
    assert all(result.ok for result in applied.results)
    assert clock.slept == [60.0]


def test_a_run_stops_at_the_hours_limit_and_running_it_again_writes_the_rest(world) -> None:
    world.add(*(_task(n) for n in (10, 11, 12)))
    pacer, clock = _pacer(world, per_hour=2)
    _, _, writer = _run(gh_call=pacer)
    accepted = wait_conversion.Accepted((), (10, 11, 12))
    applied = wait_conversion.apply(accepted, writer, pacer)
    assert len(applied.results) == 2
    assert (
        applied.paused is not None and "run the same command again in 60 minutes" in applied.paused
    )
    clock.now += 3600
    world.writes.clear()
    waits.forget_service_answers()
    _, _, writer = _run(gh_call=pacer)
    again = wait_conversion.apply(accepted, writer, pacer)
    assert [result.outcome for result in again.results] == [
        wait_writes.ALREADY,
        wait_writes.ALREADY,
        wait_writes.WRITTEN,
    ]
    assert world.writes == [("body", 12)]


# ---- the commands ----------------------------------------------------------------------------


def _wire(script: Any, world: World, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(script, "resolve_capability_root", lambda _explicit: ROOT)
    monkeypatch.setattr(script.bootstrap_gate, "enforce", lambda *a, **k: True)
    monkeypatch.setattr(script, "load_adopter_config", lambda _root: {})
    monkeypatch.setattr(script, "check_membership", lambda *a: SimpleNamespace(allowed=True))
    monkeypatch.setattr(script, "resolve_invoker_identity", lambda **k: None)
    monkeypatch.setattr(script.axis_labels, "load_substrate_map", lambda *_a, **_k: None)


def test_convert_waits_proposes_into_a_file_and_applies_what_it_accepts(
    world, monkeypatch, tmp_path
) -> None:
    world.add(_task(10, "- After #20"), _task(20, parent=6, deps="- Blocked by: nothing"))
    _wire(convert_waits, world, monkeypatch)
    monkeypatch.setattr(convert_waits.session_guard, "enforce", lambda **k: True)
    monkeypatch.setattr(convert_waits, "gh_run", lambda argv, config, **_: world(argv, config))
    monkeypatch.setattr(
        convert_waits.waits_key,
        "read",
        lambda *_a, **_k: convert_waits.waits_key.Key("off", "`waits_checks` is off"),
    )
    proposal = tmp_path / "waits.yaml"
    done = run_main(convert_waits, "--out", str(proposal))
    assert done.returncode == 0, done.stderr
    assert "1 proposed wait(s)" in done.stdout and world.writes == []
    nothing = run_main(convert_waits, "--apply", str(proposal), "--yes")
    assert nothing.returncode == 0 and "nothing is accepted" in nothing.stdout
    proposal.write_text(
        proposal.read_text(encoding="utf-8").replace("accept: false", "accept: true", 1),
        encoding="utf-8",
    )
    applied = run_main(convert_waits, "--apply", str(proposal), "--yes")
    assert applied.returncode == 0, applied.stderr
    assert world.writes == [("body", 10), ("link", 10, 20)]


def test_convert_waits_writes_nothing_of_a_file_that_does_not_read(
    world, monkeypatch, tmp_path
) -> None:
    _wire(convert_waits, world, monkeypatch)
    bad = tmp_path / "waits.yaml"
    bad.write_text("version: 7\nissues: []\n", encoding="utf-8")
    done = run_main(convert_waits, "--apply", str(bad), "--yes")
    assert done.returncode == 2 and "`version` is 7" in done.stderr
    assert world.writes == []


def test_check_waits_reports_loops_and_refused_waits_as_a_document(world, monkeypatch) -> None:
    world.add(
        _task(10, blocked_by=[20]),
        _task(20, parent=6, blocked_by=[10]),
        _task(30, blocked_by=[5]),
    )
    _wire(check_waits, world, monkeypatch)
    done = run_main(check_waits, "--json")
    assert done.returncode == 1, done.stderr
    document = json.loads(done.stdout)
    assert document["schema_version"] == 1 and document["whole"] is True
    (loop,) = document["loops"]
    assert loop["issues"] == [10, 20] and loop["holds"] is True
    assert [edge["kind"] for edge in loop["edges"]] == ["wait", "wait"]
    (refused,) = document["refused"]
    assert refused["issue"] == 30 and refused["kind"] == "on-ancestor"


def test_check_waits_says_when_the_graph_is_not_whole(world, monkeypatch) -> None:
    world.add(_task(10))
    _wire(check_waits, world, monkeypatch)
    monkeypatch.setattr(check_waits.wait_graph, "LIMIT", 2)
    done = run_main(check_waits)
    assert done.returncode == 3
    assert "[not whole]" in done.stdout and "ceiling of 2 issues" in done.stdout


def test_check_waits_finds_nothing_over_a_whole_graph(world, monkeypatch) -> None:
    world.add(_task(10, blocked_by=[20]), _task(20, parent=6))
    _wire(check_waits, world, monkeypatch)
    done = run_main(check_waits)
    assert done.returncode == 0
    assert "No loop of waits, and no wait the writer would refuse." in done.stdout


def test_convert_waits_reports_what_the_graphs_checks_find(world, monkeypatch, tmp_path) -> None:
    world.add(_task(10, blocked_by=[20]), _task(20, parent=6, blocked_by=[10]))
    _wire(convert_waits, world, monkeypatch)
    done = run_main(convert_waits, "--out", str(tmp_path / "waits.yaml"))
    assert done.returncode == 0, done.stderr
    assert "[warning] a loop of waits: #10 waits on #20; #20 waits on #10" in done.stderr
