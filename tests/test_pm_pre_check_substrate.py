"""pre-check degrades to a capability matrix under a substrate-map (DEC-036 / ADR-026, Task B).

Greenfield (no substrate-map.yaml) behaviour is unchanged: every axis is served
via the kit's own labels, so the per-axis kit-label checks run exactly as
before. With a map present, pre-check reports a per-axis capability matrix
(served via binding / degraded) and SKIPS the kit-label existence checks for
every axis — it never hard-refuses on labels a brownfield adopter cannot create.

These exercise the pure (non-gh) pieces pre-check uses for the matrix: the
substrate-map loader, `_check_substrate_capability_matrix`, and the per-axis
kit-label gating. The gh-dependent checks (`_check_labels`'s `gh label list`)
are not invoked here — the gating decision is what Task B changed and is what we
pin. That decision now goes through `_lib/axis_carriage` rather than the seam
predicate alone ([project-management:DEC-051-axis-carriage-activation] decision
point 4), so the gating tests below thread a `config` too: the board flag is
part of the answer wherever the map is silent.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / ".pkit" / "capabilities" / "project-management" / "scripts"
SCRIPT = SCRIPTS_DIR / "pre-check.py"


@pytest.fixture(scope="module")
def pc():
    sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location("pm_pre_check_substrate", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["pm_pre_check_substrate"] = module
    spec.loader.exec_module(module)
    yield module
    sys.path.remove(str(SCRIPTS_DIR))


@pytest.fixture(scope="module")
def axis_labels():
    sys.path.insert(0, str(SCRIPTS_DIR))
    from _lib import axis_labels as mod

    yield mod


def _write_map(cap_root: Path, body: str) -> None:
    (cap_root / "project").mkdir(parents=True, exist_ok=True)
    (cap_root / "project" / "substrate-map.yaml").write_text(body, encoding="utf-8")


AUJ_BODY = """\
schema_version: 1
axes:
  priority:
    label:
      remap:
        High: P0
        Medium: P1
        Low: P2
    default: P1
  type:
    title-prefix:
      remap:
        task: "[Task]"
        epic: "[Epic]"
  workstream:
    unsupported: true
  state:
    derive:
      from: open-closed
      states:
        open: open & not Blocked
        done: closed
"""


# --- loader ----------------------------------------------------------------


def test_no_map_loads_as_none(axis_labels, tmp_path: Path) -> None:
    """No file ⇒ greenfield (None), the seam stays inert."""
    cap_root = tmp_path / "cap"
    (cap_root / "project").mkdir(parents=True)
    assert axis_labels.load_substrate_map(cap_root) is None


def test_present_map_loads_axes(axis_labels, tmp_path: Path) -> None:
    cap_root = tmp_path / "cap"
    _write_map(cap_root, AUJ_BODY)
    sm = axis_labels.load_substrate_map(cap_root)
    assert sm is not None
    assert set(sm.axes) == {"priority", "type", "workstream", "state"}


def test_present_map_loads_containment_from_file(axis_labels, tmp_path: Path) -> None:
    """The top-level `containment:` key round-trips through the loader (DEC-039 D2
    / ADR-035): an explicit `textual` parses to the textual mode, and a body with
    no `containment:` key defaults to native."""
    cap_root = tmp_path / "cap"
    _write_map(cap_root, AUJ_BODY + "containment: textual\n")
    sm = axis_labels.load_substrate_map(cap_root)
    assert sm is not None
    assert sm.containment == "textual"
    assert axis_labels.containment_mode(sm) == "textual"

    cap_root2 = tmp_path / "cap2"
    _write_map(cap_root2, AUJ_BODY)
    sm2 = axis_labels.load_substrate_map(cap_root2)
    assert sm2 is not None
    assert sm2.containment == "native"  # absent key ⇒ native default


@pytest.mark.parametrize(
    ("extra", "form", "no_links", "ignored"),
    [
        pytest.param("", "native", False, False, id="no-key"),
        pytest.param("waits: textual\n", "textual", False, False, id="textual"),
        pytest.param(
            "waits: textual\nno-blocked-by-links: true\n", "textual", True, False, id="declared"
        ),
        pytest.param("no-blocked-by-links: true\n", "native", False, True, id="under-native"),
        pytest.param("waits: links\n", "native", False, False, id="unknown-value"),
    ],
)
def test_the_map_parses_the_waits_selector_and_the_no_links_declaration(
    pc, axis_labels, tmp_path: Path, extra: str, form: str, no_links: bool, ignored: bool
) -> None:
    """The `waits:` selector and the no-links declaration beside it are read by the
    map's one parse (ADR-109 point 2). Under `waits: native` the declaration counts
    for nothing, and pre-check reports it."""
    cap_root = tmp_path / "cap"
    _write_map(cap_root, AUJ_BODY + extra)
    sm = axis_labels.load_substrate_map(cap_root)
    assert sm is not None
    selection = axis_labels.waits_selection(sm)
    assert (selection.form, selection.no_links) == (form, no_links)
    assert axis_labels.waits_selection(cap_root) == selection
    warned = pc._check_waits_selection(sm)
    assert [result.status for result in warned] == (["warn"] if ignored else [])
    if ignored:
        assert "counts for nothing under `waits: native`" in warned[0].detail


def test_no_map_selects_native_waits(axis_labels, tmp_path: Path) -> None:
    assert axis_labels.waits_selection(tmp_path / "cap") == axis_labels.WaitsSelection()


def test_unparseable_map_fails_closed_to_degrade_all(axis_labels, tmp_path: Path) -> None:
    """A present-but-broken map degrades every axis — it never re-enters
    greenfield (fail closed)."""
    cap_root = tmp_path / "cap"
    _write_map(cap_root, "axes: [this is not a mapping\n")
    sm = axis_labels.load_substrate_map(cap_root)
    assert sm is not None  # present, not None
    for axis in axis_labels.AXES:
        assert axis_labels.axis_disposition(axis, sm) == "unsupported"


# --- the capability matrix -------------------------------------------------


def test_matrix_reports_served_and_degraded(pc, axis_labels) -> None:
    assert callable(axis_labels.load_substrate_map)  # sanity: callable present
    parsed = axis_labels.SubstrateMap(
        axes={
            "priority": {"label": {"remap": {"High": "P0"}}},
            "type": {"title-prefix": {"remap": {"task": "[Task]"}}},
            "workstream": {"unsupported": True},
            # state absent ⇒ treated as unsupported
        }
    )
    results = pc._check_substrate_capability_matrix(parsed)
    by_label = {r.label: r for r in results}

    # Header present.
    assert any(r.label == "substrate-map present" for r in results)
    # Bound axes report served (ok).
    assert by_label["axis `priority` served"].status == "ok"
    assert by_label["axis `type` served"].status == "ok"
    # Unsupported + absent axes report degraded (skip, NOT fail).
    assert by_label["axis `workstream` degraded"].status == "skip"
    assert by_label["axis `state` degraded"].status == "skip"
    # The matrix never fails.
    assert all(r.status != "fail" for r in results)


def test_absent_axis_matrix_line_says_not_greenfield(pc, axis_labels) -> None:
    parsed = axis_labels.SubstrateMap(axes={"priority": {"label": {"remap": {"High": "P0"}}}})
    results = pc._check_substrate_capability_matrix(parsed)
    state_line = next(r for r in results if r.label == "axis `state` degraded")
    assert "NOT greenfield" in state_line.detail


# --- per-axis kit-label gating --------------------------------------------


def test_kit_labels_expected_only_in_greenfield(pc, axis_labels) -> None:
    """No map and no board ⇒ kit labels expected (the original hard-check runs).
    Map present ⇒ no axis expects kit labels (each is bound or degraded)."""
    for axis in axis_labels.AXES:
        assert pc.axis_carriage.expects_kit_labels(axis, {}, None) is True

    parsed = axis_labels.SubstrateMap(
        axes={"priority": {"label": {"remap": {"High": "P0"}}}, "workstream": {"unsupported": True}}
    )
    for axis in axis_labels.AXES:
        assert pc.axis_carriage.expects_kit_labels(axis, {}, parsed) is False


def test_kit_labels_expected_under_a_board_the_map_binds_nothing_to(pc, axis_labels) -> None:
    """The board flag carries no axis (DEC-062 point 1): with no map, a
    configured board leaves every axis on the kit's own labels, `type` and the
    other three alike."""
    board = {"has_projects_v2_board": True}
    for axis in ("type", "priority", "workstream", "state"):
        assert pc.axis_carriage.expects_kit_labels(axis, board, None) is True


def test_kit_labels_expected_for_a_kit_label_binding(pc, axis_labels) -> None:
    """A map binding an axis with `kit-label: true` keeps the kit-label check on
    for that axis, and that axis alone (DEC-062 points 3 and 4)."""
    parsed = axis_labels.SubstrateMap(
        axes={"priority": {"kit-label": True}, "workstream": {"board": True}}
    )
    board = {"has_projects_v2_board": True}
    assert pc.axis_carriage.expects_kit_labels("priority", board, parsed) is True
    assert pc.axis_carriage.expects_kit_labels("workstream", board, parsed) is False
    assert pc.axis_carriage.expects_kit_labels("type", board, parsed) is False


def test_skip_line_distinguishes_bound_from_degraded(pc, axis_labels) -> None:
    parsed = axis_labels.SubstrateMap(
        axes={"priority": {"label": {"remap": {"High": "P0"}}}, "workstream": {"unsupported": True}}
    )
    bound = pc._axis_label_check_skipped("priority", {}, parsed)
    degraded = pc._axis_label_check_skipped("workstream", {}, parsed)
    assert bound.status == "skip" and "OWN labels" in bound.detail
    assert degraded.status == "skip" and "unsupported" in degraded.detail


def test_skip_line_names_the_board_for_a_board_carried_axis(pc, axis_labels) -> None:
    """An axis the map binds `board: true` is named as on the board, never as
    unsupported."""
    parsed = axis_labels.SubstrateMap(axes={"priority": {"board": True}})
    line = pc._axis_label_check_skipped("priority", {"has_projects_v2_board": True}, parsed)
    assert line.status == "skip"
    assert "board" in line.detail
    assert "unsupported" not in line.detail


def test_skip_line_says_an_axis_omitted_under_a_board_degrades(pc, axis_labels) -> None:
    """An axis a present map omits degrades under a board as without one
    (DEC-062 point 2), and the line says so."""
    parsed = axis_labels.SubstrateMap(axes={"type": {"label": {"remap": {"bug": "kind/bug"}}}})
    line = pc._axis_label_check_skipped("priority", {"has_projects_v2_board": True}, parsed)
    assert line.status == "skip"
    assert "unsupported" in line.detail


def test_state_label_check_degrades_under_derive_binding(pc, axis_labels) -> None:
    """`_check_state_labels` returns a skip (not a gh-dependent fail) when the
    state axis is bound to a derive predicate — no `state:*` labels to demand."""
    parsed = axis_labels.SubstrateMap(
        axes={"state": {"derive": {"from": "open-closed", "states": {"done": "closed"}}}}
    )
    result = pc._check_state_labels(Path("/nonexistent"), {}, parsed)
    assert result.status == "skip"
    assert "derive" in result.detail or "not required" in result.detail


def test_state_label_check_skips_where_the_board_carries_the_state(pc, axis_labels) -> None:
    """A map binding `state: {board: true}` puts the state on the board's Status,
    so the kit's `state:*` labels are not demanded — and the check SAYS so (no
    `gh` call is made either; the path below would fail on the nonexistent
    capability root if it reached it)."""
    parsed = axis_labels.SubstrateMap(axes={"state": {"board": True}})
    result = pc._check_state_labels(Path("/nonexistent"), {"has_projects_v2_board": True}, parsed)
    assert result.status == "skip"
    assert "board" in result.detail


# --- title-prefix alignment: the RF-1 hard-refuse hole (DEC-036 / ADR-026) -

# A capability_root with the kit schemas — the title-prefix check reads
# issue-types.yaml + classification.yaml from there. Point at the live install
# so the kit prefix vocabulary is the real one.
_LIVE_CAP_ROOT = REPO_ROOT / ".pkit" / "capabilities" / "project-management"


class _FakeProc:
    def __init__(self, returncode: int, stdout: str = "") -> None:
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = ""


def _stub_issue_list(pc, monkeypatch, issues: list[dict]) -> None:
    """Make `gh issue list` (the only subprocess this check runs) return `issues`."""

    def fake_run(cmd, *args, **kwargs):
        if cmd[:3] == ["gh", "issue", "list"]:
            return _FakeProc(0, json.dumps(issues))
        return _FakeProc(1, "")

    monkeypatch.setattr(pc.subprocess, "run", fake_run)


# A native-prefixed issue: `[Epic]` (title case) is the adopter's own declared
# prefix in the AUJ map, but the kit uses `EPIC` (upper) — so this prefix is in
# the adopter's vocabulary yet NOT the kit's. It proves the present-map path
# validates against the ADOPTER's prefixes, not the kit set. A no-prefix issue
# stresses the second hard-refuse arm.
_NATIVE_PREFIX_ISSUE = {"number": 1, "title": "[Epic] do the thing"}
_NO_PREFIX_ISSUE = {"number": 2, "title": "untitled work item"}


def _auj_map(axis_labels):
    """The AUJ fixture: `type` bound to a `[Task]`/`[Epic]` title-prefix remap."""
    return axis_labels.SubstrateMap(
        axes={
            "priority": {"label": {"remap": {"High": "P0"}}},
            "type": {"title-prefix": {"remap": {"task": "[Task]", "epic": "[Epic]"}}},
            "workstream": {"unsupported": True},
        }
    )


def test_title_prefix_present_map_never_fails_on_native_prefix(
    pc, axis_labels, monkeypatch
) -> None:
    """RF-1: under a present map with `type` title-prefix-bound, an adopter's
    NATIVE-prefixed issue does NOT make the check fail — it validates against the
    adopter's own declared prefixes (advisory)."""
    _stub_issue_list(pc, monkeypatch, [_NATIVE_PREFIX_ISSUE])
    results = pc._check_title_prefix_alignment(_LIVE_CAP_ROOT, _auj_map(axis_labels))
    assert all(r.status != "fail" for r in results)


def test_title_prefix_present_map_never_fails_on_no_prefix(pc, axis_labels, monkeypatch) -> None:
    """RF-1: under a present map, an issue with NO bracket prefix degrades to a
    skip, never a fail — the second hard-refuse arm is closed too."""
    _stub_issue_list(pc, monkeypatch, [_NO_PREFIX_ISSUE])
    results = pc._check_title_prefix_alignment(_LIVE_CAP_ROOT, _auj_map(axis_labels))
    assert all(r.status != "fail" for r in results)
    # The no-prefix issue is reported (advisory), not silently dropped.
    assert any("without bracket prefix" in r.label for r in results)


def test_title_prefix_present_map_unrecognised_prefix_degrades(
    pc, axis_labels, monkeypatch
) -> None:
    """RF-1: even a prefix outside the adopter's OWN declared set degrades to a
    skip advisory under a present map — the check never returns fail with a map."""
    _stub_issue_list(pc, monkeypatch, [{"number": 9, "title": "[Wat] mystery"}])
    results = pc._check_title_prefix_alignment(_LIVE_CAP_ROOT, _auj_map(axis_labels))
    assert all(r.status != "fail" for r in results)


def test_title_prefix_type_unsupported_skips_entirely(pc, axis_labels, monkeypatch) -> None:
    """When `type` is not title-prefix-bound under a present map (here absent ⇒
    unsupported), the kit prefix vocabulary does not apply — skip, never fail."""
    _stub_issue_list(pc, monkeypatch, [_NO_PREFIX_ISSUE, _NATIVE_PREFIX_ISSUE])
    parsed = axis_labels.SubstrateMap(axes={"priority": {"label": {"remap": {"High": "P0"}}}})
    results = pc._check_title_prefix_alignment(_LIVE_CAP_ROOT, parsed)
    assert len(results) == 1
    assert results[0].status == "skip"
    assert "not served via kit title-prefixes" in results[0].detail


def test_title_prefix_greenfield_warns_on_unknown_prefix(pc, axis_labels, monkeypatch) -> None:
    """Greenfield: an unrecognised prefix is a non-blocking `warn`, never a
    `fail`. The check is a drift detector, not a prerequisite — an
    already-mis-titled issue cannot make the next mutation fail mid-way — the
    failure mode DEC-017 frames the hard gate around. Refusing on it held every
    filing operation shut for no safety gain."""
    _stub_issue_list(pc, monkeypatch, [{"number": 9, "title": "[Wat] mystery"}])
    results = pc._check_title_prefix_alignment(_LIVE_CAP_ROOT, None)
    assert any(r.status == "warn" and "#9 [Wat]" in r.detail for r in results)
    assert not any(r.status == "fail" for r in results)


def test_title_prefix_greenfield_warns_on_no_prefix(pc, axis_labels, monkeypatch) -> None:
    """Greenfield: a no-prefix issue is a non-blocking `warn`, never a `fail`
    (same reasoning as the unknown-prefix case)."""
    _stub_issue_list(pc, monkeypatch, [_NO_PREFIX_ISSUE])
    results = pc._check_title_prefix_alignment(_LIVE_CAP_ROOT, None)
    assert any(r.status == "warn" for r in results)
    assert not any(r.status == "fail" for r in results)


def test_title_prefix_excludes_report_channel_issues(pc, axis_labels, monkeypatch) -> None:
    """Issues filed by the kit's own report command carry a `report:<kind>`
    label and their own prefix vocabulary (`[CR]` / `[Feedback]` / `[Bug]`).
    They are not work items: the check skips them from the sample and says
    so, rather than counting the kit's own output as drift. (`[Bug]` reports
    only ever passed by coincidence of sharing the pm `bug` kind's prefix.)"""
    _stub_issue_list(
        pc,
        monkeypatch,
        [
            {
                "number": 797,
                "title": "[CR] widen the thing",
                "labels": [{"name": "report:change-request"}],
            },
            {"number": 798, "title": "[Feedback] nice", "labels": [{"name": "report:feedback"}]},
            {"number": 12, "title": "[Task] real work item", "labels": []},
        ],
    )
    results = pc._check_title_prefix_alignment(_LIVE_CAP_ROOT, None)
    assert not any(r.status in ("fail", "warn") for r in results)
    ok = [r for r in results if r.status == "ok"]
    assert len(ok) == 1
    assert "all 1 sampled" in ok[0].detail
    assert "2 report-channel issue(s) excluded" in ok[0].detail


def test_title_prefix_ok_line_counts_prefixless_issues(pc, axis_labels, monkeypatch) -> None:
    """A sample with a prefix-less issue must not be summarised as "all N have
    recognised prefixes": the `ok` line states recognised-of-sampled and what
    was set aside, with the no-prefix issue still reported separately (#904)."""
    _stub_issue_list(
        pc,
        monkeypatch,
        [
            {"number": 12, "title": "[Task] real work item", "labels": []},
            _NO_PREFIX_ISSUE,
            {"number": 797, "title": "[CR] widen", "labels": [{"name": "report:change-request"}]},
        ],
    )
    results = pc._check_title_prefix_alignment(_LIVE_CAP_ROOT, None)
    ok = [r for r in results if r.status == "ok"]
    assert len(ok) == 1
    assert ok[0].detail == (
        "1 of 2 sampled open issue(s) have recognised prefixes "
        "(1 without a `[Prefix] ` title, reported separately) "
        "(1 report-channel issue(s) excluded)"
    )
    assert any(
        r.status == "warn" and "without bracket prefix" in r.label and "#2" in r.detail
        for r in results
    )


def test_title_prefix_all_report_channel_skips(pc, axis_labels, monkeypatch) -> None:
    """When every sampled issue is report-channel there is nothing to validate;
    the check says so as a `skip` rather than claiming "all 0 sampled ... ok"."""
    _stub_issue_list(
        pc,
        monkeypatch,
        [
            {"number": 1, "title": "[CR] x", "labels": [{"name": "report:change-request"}]},
        ],
    )
    results = pc._check_title_prefix_alignment(_LIVE_CAP_ROOT, None)
    assert len(results) == 1 and results[0].status == "skip"
    assert "1 report-channel issue(s) excluded" in results[0].detail


def test_title_prefix_present_map_carries_exclusion_note(pc, axis_labels, monkeypatch) -> None:
    """Under a present map the findings degrade to `skip`; the report-channel
    exclusion count must still be stated there, not only on the greenfield
    `warn` / `ok` paths (PR #858 review)."""
    _stub_issue_list(
        pc,
        monkeypatch,
        [
            {"number": 9, "title": "[Wat] mystery", "labels": []},
            {"number": 797, "title": "[CR] widen", "labels": [{"name": "report:change-request"}]},
        ],
    )
    results = pc._check_title_prefix_alignment(_LIVE_CAP_ROOT, _auj_map(axis_labels))
    assert all(r.status != "fail" for r in results)
    assert any("1 report-channel issue(s) excluded" in r.detail for r in results)


def test_title_prefix_never_samples_a_state_issue(pc, axis_labels, monkeypatch) -> None:
    """#2139: the sample is read through the one read of issues, which leaves a
    state issue out (DEC-058 point 3). Its title, which carries no prefix, is no
    drift, and it is not counted as sampled."""
    state = {
        "number": 512,
        "title": "Seat planner",
        "labels": [],
        "body": "<!-- pkit:state-issue v=1 key=seat-planner -->\n## Current state\n",
    }
    _stub_issue_list(
        pc,
        monkeypatch,
        [{"number": 12, "title": "[Task] real work item", "labels": [], "body": ""}, state],
    )
    results = pc._check_title_prefix_alignment(_LIVE_CAP_ROOT, None)
    assert not any("512" in r.detail for r in results)
    assert [r.status for r in results] == ["ok"]
    assert "all 1 sampled" in results[0].detail
