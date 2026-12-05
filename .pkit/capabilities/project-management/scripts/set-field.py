#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
#   "pathspec>=0.12",
# ]
# ///
"""Project-management capability — set-field (verb-subject per DEC-020).

Declaratively set an issue's classification field(s) — priority, workstream,
parent — in one batch call, per [project-management:DEC-038-criterion-addressing]
(D2 names set-field as the looser GitHub-substrate-tier verb in the same batch /
validate-up-front / idempotent family). Replaces the whole-body or ad-hoc
`gh issue edit --add-label` surgery a field change otherwise needs.

Signature (batch-capable — set several fields in one call):
  set-field <issue> [--kind K] [--priority X] [--workstream Y] [--parent N]

  - --kind        one of the adopter's classification type values; swaps the
                  prior `type:*` label and realigns the title prefix.
  - --priority    one of the adopter's classification priority values.
  - --workstream  a slug `project/workstreams.yaml` holds as active (the
                  legacy `workstreams:` key of config.yaml only without it).
  - --parent      a parent issue number; rewrites the body's first parent-ref
                  line to the issue type's `parent_ref_form` AND moves the
                  native sub-issue link to the same parent (see below).

Parent: the first line and the native link move together (#1040)
------------------------------------------------------------------
[project-management:DEC-005-linking-and-containment] keeps an issue's parent in
two records — the first-line parent-ref and GitHub's native sub-issue link — and
`create-issue` / `link-parent` make them agree. A `--parent` that rewrote only
the first line would make them disagree again, so under `native` containment
(the default) `--parent` also moves the native link, through the containment
seam (`_lib.containment.move_sub_issue`; never a raw `gh` call here):

  * The issue's current native parent is read during validation, so the plan
    says whether the link is added, moved or already in place — and a read that
    fails refuses the call before anything is written (exit 1).
  * The native write comes FIRST, the first-line rewrite straight after it. A
    move GitHub refuses stops the call before any write, naming the parent the
    issue stays under (exit 3) — so the two records never end up naming
    different parents because of this verb. So does any other link or move
    GitHub refuses, with GitHub's own message quoted: a 422 is never read as an
    instance without sub-issues (#808, ADR-035), so it stops the call as a
    failure, followed by the `containment: textual` way out. On an instance the
    seam establishes has no native sub-issues the link is skipped and the
    first line stays the record.
  * A parent-ref that names a milestone is not a sub-issue relationship, and
    `textual` containment writes no native links at all; in both cases only
    the first line changes.
  * An issue whose body names an integration branch is not moved out from
    under the branch's owner while the branch has not merged and its owner has
    not closed as not planned ([project-management:DEC-085-issue-waits] point
    8): once the project turns the checks of waits on, a `--parent` that is
    neither the owner nor under it, or that writes a milestone line in place of
    a line that named an issue, is refused before anything is written; where
    the key could not be read, it is warned of and goes on. The owner itself
    moves freely. A Task leaves its integration branch only by being closed as
    not planned and filed anew outside it.
  * A watch issue, whose `## Deferred builds` section states a deferred build's
    start in a `Watches:` line, has no parent, so `--parent` on one is refused
    before anything is written
    ([project-management:DEC-087-deferred-builds-claimed] point 2).
  * The parent is held to the containment graph
    ([project-management:DEC-005-linking-and-containment]; `_lib.containment_graph`),
    after the refusals above, which read no parent: a parent whose type the
    issue's type may not sit under (a Task under a Task), a number that names a
    pull request or a transferred issue, or a parent that cannot be read to
    tell, refuses the whole call before anything is read natively or written —
    `--dry-run` alike; there is no `--bypass`, and no `--force`. The parent is
    read through the containment seam, and both types are told as every check
    tells them (`containment_graph.issue_type`). Where either type cannot be
    told, the parent is accepted with a warning. An EPIC's `--parent` names a
    milestone, never an issue, so no issue is read or checked for it.

It does NOT reinvent classification rules — kind/priority/workstream resolve
through the SAME seam create-issue uses (`axis_labels.resolve_write`, honouring
substrate-map.yaml), the parent-ref line uses the same form create-issue
composes, and the kind→title-prefix realignment reads classification.yaml's
`title_prefix_by_value` (the same map create-issue's title composition uses), so
prefix and label stay coupled. The `type:*` axis is ALWAYS a label (per
classification.yaml), so --kind labels regardless of board substrate.

Board-carried axes (#724, from #723 / report #708)
-------------------------------------------------
Where `_lib/axis_carriage` resolves priority/workstream to the BOARD — a map that
binds the axis `board: true` ([project-management:DEC-051-axis-carriage-activation],
[project-management:DEC-062-axes-chosen-in-the-map]) — the value lives on a
Projects-v2 single-select field rather than a label, and set-field WRITES it. The
board flag carries no axis: an axis the map binds to a label is written as that
label, and one the map does not bind reads as it does with no board.

Everything about the board write is resolved from names the adopter already
speaks, at runtime, through the board READ seam (`_lib/board_fields`): the board
NUMBER in config → the project node id; the field whose NAME matches the axis
(`priority` → `Priority`, the Title-case convention Projects-v2 boards use); the
option whose NAME matches the requested value; and the issue's own card (item) id.

No hand-configured ids — before this, the ONLY writer of a board field was an
`after_create_issue` `set-board-field` hook whose entries carry field/option ids
the adopter had to dig out of the API by hand, which is the pain report #708
describes.

The write itself is constructed and executed only by `_lib/substrate_writes`
(ADR-031's sole constructor for a non-label substrate write) — the same primitive
the hook uses, so there is exactly one field-value write path in the capability.

Four board cases are REFUSED rather than guessed at, each naming what was looked
for and what the board actually offers (the diagnosis an adopter could not get
before). Each is what the board answered; a board that did not answer is apart
from them (below):

  * **no card** — board membership is a post-creation step (DEC-019), so a
    just-filed issue may have no card yet. set-field refuses, naming the sync run
    for the issue as the remediation, instead of adding the card itself: adding an
    issue to a board is a membership decision, explicitly NOT part of the
    field-value substrate (ADR-031 point 3), and a verb asked to set a field must
    not silently enlarge the board's contents. Never a silent no-op either way.
  * **no such field / no such option** — the board has no `Priority` field, or no
    `High` option on it; the refusal lists the board's field names / the field's
    option names, both of which come back on the same read.
  * **not a single-select** — a text / number / date / iteration field has no
    option vocabulary to match a classification value against; out of scope
    (#724) and refused by type name rather than mangled into a text value.

A board that did not answer — its read failed, its answer named no board or
another, the read was not whole, or the issue's card could not be told absent
for want of a witness ([pkit:ADR-096] point 1) — leaves the axis unset and is no
refusal: nothing is known of the board, so it takes the broken tool's code (3),
whatever else the call wrote. The seam's words come through VERBATIM, a missing
`read:project` scope among them (its remedy, `gh auth refresh -s project`, is in
that text), and name the way out the cause gives.

When `config.yaml` claims the board for an axis while `substrate-map.yaml` binds
that same axis to a label, the two declarations disagree (the #708 root cause) and
set-field refuses the axis rather than picking a winner — pre-check fails on that
conflict and names both remediations.

Failure + recovery (DEC-038 D4 family): the whole request is validated up front
(value in the adopter's vocabulary; parent resolvable, and of a type the issue's
type may sit under; and the requested kind is
permitted for the issue's structural type — a non-`feature` kind on an
epic/feature/umbrella is a hard-reject per DEC-011 / classification.yaml's
`structural_restriction`, since it would manufacture the kind/structural mismatch
that breaks the closing PR's conv-type derivation) and refused before any
mutation on a hard inconsistency. Application is idempotent — setting a field to
the value it already holds is a no-op success, so a partial fault recovers on
re-run.

Membership gate per DEC-021 runs at startup. Reuses edit-issue's
`gh issue edit` write-back for the parent-ref body rewrite.

Self-contained via PEP 723; runs via
  uv run --script .pkit/capabilities/project-management/scripts/set-field.py 239 --priority High
Or via the dispatcher (per COR-021):
  pkit project-management set-field 239 --priority High --workstream cli

Exit codes:
  0  applied (or no-op idempotent success; or dry-run reported)
  1  refusal — membership; up-front validation (nothing mutated), including a
     `--parent` of a type the issue's type may not sit under, naming a pull
     request, or that could not be read to tell, or whose issue's native parent
     could not be read, or whose body's first line attempts a DEC-013
     integration marker but is malformed, or that takes the issue out from
     under an unmerged integration branch's owner; or a
     requested axis could not be set on its substrate: the board answered with
     no card, no such field, no such option or an unsupported field type, or the
     board and substrate-map disagree about who owns the axis (#709 / #724).
     Every such refusal happens BEFORE any write for that axis, so nothing is
     half-written. In the mixed case (some axes applied, some refused) the
     applicable writes ARE applied and the exit is still non-zero, with the
     summary naming what was and was not done — a partial application must never
     read as a clean success. `--dry-run` reports the same refusals with the same
     non-zero exit, since all of them are knowable without writing.
  2  usage error (issue not found; no field given; unknown value)
  3  gh failure: a label/title/body edit, or a board field-value write, failed
     at the point of writing; the native parent link could not be added or
     moved (nothing else is written then); or the board did not answer for an
     axis it carries, which is left unset, with or without other axes written
     ([pkit:ADR-096] point 4), and under `--dry-run` alike. Re-running is safe:
     application is idempotent, and sets nothing a second time.
"""

from __future__ import annotations

import argparse
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
import contextlib

from _lib import (
    axis_carriage,
    axis_labels,
    board_fields,
    board_status,
    body_parent_ref,
    bootstrap_gate,
    build_claims,
    classification_rules,
    containment,
    containment_graph,
    missing_card,
    provenance,
    session_guard,
    substrate_writes,
    wait_gates,
    wait_writes,
    waits_key,
    workstreams,
)
from _lib import lifecycle_inference as infer
from _lib.gh import gh_get_issue, gh_run, load_adopter_config
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)
from _lib.structural_type import infer_structural_type


@dataclass(frozen=True)
class FieldResult:
    """One field's outcome. ``unanswered`` marks a field left unset because the
    board did not answer for it, which takes the broken tool's code rather than
    a refusal's ([pkit:ADR-096] point 4)."""

    field: str
    ok: bool
    changed: bool
    message: str
    unanswered: bool = False


@dataclass(frozen=True)
class BoardState:
    """What one board READ round-trip knows, for planning a board field write.

    Gathered once per call (not per axis) by :func:`_read_board_state`; every
    board-carried axis in the same call plans against this one snapshot.
    `error` is why the board did not answer, in the seam's words (gh's stderr
    verbatim where there is one); when it is set the other fields are unknown and
    every board axis is left unset. `item_id` None with no `error` is the
    membership case — the board answered that the issue has no card.
    """

    project_id: str | None = None
    item_id: str | None = None
    fields: tuple[dict, ...] = ()
    error: str | None = None
    board_ref: str = "the Projects-v2 board"
    membership_remediation: str = ""


@dataclass(frozen=True)
class BoardWrite:
    """One resolved, ready-to-execute board single-select write.

    Every id here came from a name the adopter speaks (see the module docstring);
    the write is handed to `substrate_writes.write_field_value` unchanged.
    """

    axis: str
    field_name: str
    field_id: str
    option_name: str
    option_id: str
    item_id: str
    project_id: str


def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()

    if (
        args.kind is None
        and args.priority is None
        and args.workstream is None
        and args.parent is None
    ):
        print(
            "error: nothing to set. Pass at least one of --kind, --priority, "
            "--workstream, --parent.",
            file=sys.stderr,
        )
        return 2

    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(f"error: {CAPABILITY_NAME} capability not found.", file=sys.stderr)
        return 2

    # Prerequisite gate (#747): refuse on an un-bootstrapped project rather
    # than operating on assumed defaults. See _lib/bootstrap_gate.py.
    if not bootstrap_gate.enforce("set-field", capability_root=capability_root):
        return 2

    yaml_loader = YAML(typ="safe")
    config = load_adopter_config(capability_root)
    members = _read_members(capability_root, yaml_loader)
    invoker = resolve_invoker_identity(config=config)
    membership = check_membership(members, invoker)
    if not membership.allowed:
        print(membership.refusal_message, file=sys.stderr)
        return 1

    # Foreign-repo mutation guard (COR-039 / ADR-034) — gate before any gh
    # mutation: target repo (cwd) vs session anchor (CLAUDE_PROJECT_DIR).
    if not session_guard.enforce(override=args.allow_foreign_repo):
        return 1

    issue_types = _read_yaml(capability_root / "schemas" / "issue-types.yaml", yaml_loader)
    classification = _read_yaml(capability_root / "schemas" / "classification.yaml", yaml_loader)
    substrate_map = axis_labels.load_substrate_map(capability_root)

    # `id` + `url` are for the board path: `id` is the issue's GraphQL node id (the
    # key the card lookup asks `projectItems` on) and `url` names the owner the
    # board is read under. Both ride the one `gh issue view` round-trip this call
    # already makes.
    issue = gh_get_issue(args.issue_number, config, fields="title,body,labels,id,url")
    if issue is None:
        return 2
    title = str(issue.get("title", ""))
    # Strip the footer on read; the seam re-stamps one on write (ADR-037).
    body = provenance.strip_footer(str(issue.get("body") or ""))
    current_labels = [
        lbl.get("name", "") if isinstance(lbl, dict) else str(lbl)
        for lbl in (issue.get("labels") or [])
    ]

    print(f"set-field: #{args.issue_number}")

    # ---- validate the whole request up front (DEC-038 hard-reject family) ----
    errors: list[str] = []

    valid_kinds = _axis_values(classification, "type")
    if args.kind is not None and valid_kinds and args.kind not in valid_kinds:
        errors.append(
            f"kind {args.kind!r} is not a declared type value ({', '.join(sorted(valid_kinds))})"
        )
    elif args.kind is not None:
        # Refuse the kind/structural mismatch DEC-011 declares a hard-reject:
        # epic/feature/umbrella carry kind `feature` by definition, so swapping
        # in a non-feature kind while leaving the structural prefix would
        # manufacture exactly the mismatch that breaks PR-conv-type derivation
        # (open-pr/validate-pr read the closing issue's type:* label). Check
        # against `allowed_structural_types_per_kind` (the shared predicate in
        # _lib/classification_rules — the SAME reader create-issue and
        # validate-issue use) before any mutation. `--kind feature` on those
        # types is the allowed kind, so it passes here and lands as a no-op
        # (label already type:feature, no prefix change).
        structural_type = infer_structural_type(title, issue_types, classification=classification)
        if (
            structural_type is not None
            and not classification_rules.kind_allowed_for_structural_type(
                args.kind, structural_type, classification
            )
        ):
            errors.append(
                f"kind {args.kind!r} is not valid for structural type "
                f"{structural_type.upper()} — epic/feature/umbrella carry kind "
                "'feature' by definition (classification.yaml "
                "structural_restriction / DEC-011). Re-file as a Task if this "
                "is genuinely bug work."
            )

    valid_priorities = _axis_values(classification, "priority")
    if args.priority is not None and valid_priorities and args.priority not in valid_priorities:
        errors.append(
            f"priority {args.priority!r} is not a declared value "
            f"({', '.join(sorted(valid_priorities))})"
        )

    # The workstream must be one `project/workstreams.yaml` holds as active
    # (DEC-012 and DEC-018, #1933) — the same reading create-issue makes.
    if args.workstream is not None:
        refusal = workstreams.filing_refusal(
            args.workstream, workstreams.read_declared(capability_root)
        )
        if refusal is not None:
            errors.append(refusal)

    parent_ref_line: str | None = None
    parent_warnings: list[str] = []
    if args.parent is not None:
        if args.parent < 1:
            errors.append(f"parent must be a positive issue number; got {args.parent}")
        elif args.parent == args.issue_number:
            errors.append(f"cannot set --parent: #{args.issue_number} cannot be its own parent")
        elif build_claims.read(body).is_watch:
            errors.append(
                f"cannot set --parent: #{args.issue_number} is a watch issue, whose "
                f"`## {build_claims.SECTION}` section states a build's start, and a watch "
                "issue has no parent (DEC-087 point 2)"
            )
        else:
            structural_type = infer_structural_type(
                title, issue_types, classification=classification
            )
            if structural_type is None:
                errors.append(
                    f"cannot set --parent: issue title {title!r} has no recognised "
                    "[Type] prefix, so the parent-ref form is unknown"
                )
            else:
                # The containment graph first (DEC-005, hard-reject): a parent this
                # type may not sit under, or one that cannot be read to tell, is
                # refused here, with everything else in the request.
                check, parent_label = _parent_check(
                    args.parent,
                    structural_type,
                    config,
                    issue_types,
                    classification,
                    substrate_map,
                    child_title=title,
                    child_labels=current_labels,
                )
                if check is not None and check.refuses:
                    errors.append(f"cannot set --parent: {check.message}")
                else:
                    if check is not None and check.message is not None:
                        parent_warnings.append(check.message)
                    type_entry = (issue_types.get("types") or {}).get(structural_type) or {}
                    parent_line = _parent_line(type_entry, args.parent, parent_label)
                    parent_ref_line = parent_line.line
                    if parent_line.warning is not None:
                        parent_warnings.append(parent_line.warning)
                    if not parent_ref_line:
                        errors.append(
                            f"issue type {structural_type!r} declares no parent_ref_form; "
                            "cannot set a parent-ref"
                        )
        # A first line that attempts a DEC-013 integration marker but is malformed
        # is not skipped as a marker, so a parent-ref written now would land above
        # it and move it off the first line — where validate-issue hard-rejects it
        # (`body.integration-marker`). Refuse as that check does, before any write.
        malformed_marker = infer.malformed_integration_marker(body)
        if malformed_marker is not None:
            errors.append(
                f"cannot set --parent: the first body line {malformed_marker!r} looks "
                "like a DEC-013 integration marker but does not match the required "
                "form `Integration: integration/<slug>`; correct it, or move it off "
                "the first line, then re-run"
            )
        elif not errors and parent_ref_line is not None:
            # A move that takes the issue out from under the owner of an
            # integration branch not merged (DEC-085 point 8).
            errors += _leave_refusals(
                args.issue_number,
                body,
                wait_gates.parent_move(body, body_parent_ref.named_issue(parent_ref_line)),
                capability_root=capability_root,
                config=config,
                issue_types=issue_types,
                substrate_map=substrate_map,
            )

    # The native link follows the first line (DEC-005, #1040). Where the issue
    # sits natively now is read here, as part of validation: a read that fails
    # refuses before anything is written, and the plan can say whether the link
    # is added, moved or already in place.
    native_parent: FieldResult | None = None
    native_holder: containment.NativeParent | None = None
    if (
        not errors
        and parent_ref_line is not None
        and _links_natively(parent_ref_line, capability_root)
    ):
        state = containment.read_link_state(config, issue_number=args.issue_number)
        if state is None:
            errors.append(
                f"cannot set --parent: #{args.issue_number}'s native parent could not "
                "be read, so its native link could not be kept in agreement with the "
                "first line"
            )
        else:
            native_holder = state.parent
            native_parent = _plan_native_parent(native_holder, args.parent)

    if errors:
        for e in errors:
            print(f"  [refused] {e}")
        print(
            "\n[refused] validation failed before any mutation; nothing written.",
            file=sys.stderr,
        )
        return 1

    # ---- build the plan (idempotent) ----
    results: list[FieldResult] = []
    label_add: list[str] = []
    label_remove: list[str] = []
    new_title: str | None = None

    if args.kind is not None:
        kind_results, kind_add, kind_remove, new_title = _plan_kind(
            kind=args.kind,
            title=title,
            current_labels=current_labels,
            issue_types=issue_types,
            classification=classification,
            substrate_map=substrate_map,
        )
        results.extend(kind_results)
        label_add.extend(kind_add)
        label_remove.extend(kind_remove)

    # Route each requested axis to the substrate that owns it, THEN plan on that
    # substrate. Routing is separate from planning so the board path (which needs
    # live reads to turn names into ids) never runs for a label-carried axis, and
    # the label planner stays pure.
    label_axes, board_axes, routing_results = _route_axes(
        priority=args.priority,
        workstream=args.workstream,
        config=config,
        substrate_map=substrate_map,
        board_id=config.get("projects_v2_board_id"),
    )
    results.extend(routing_results)

    board_writes: list[BoardWrite] = []
    if board_axes:
        board_state = _read_board_state(
            config, issue=issue, issue_number=args.issue_number, substrate_map=substrate_map
        )
        board_results, board_writes = _plan_board_fields(
            board_axes=board_axes,
            state=board_state,
            issue_number=args.issue_number,
        )
        results.extend(board_results)

    label_results, axis_add, axis_remove = _plan_labels(
        priority=label_axes.get("priority"),
        workstream=label_axes.get("workstream"),
        current_labels=current_labels,
        substrate_map=substrate_map,
    )
    results.extend(label_results)
    label_add.extend(axis_add)
    label_remove.extend(axis_remove)

    new_body: str | None = None
    if parent_ref_line is not None:
        new_body, parent_result = _plan_parent(body, parent_ref_line)
        results.append(parent_result)
    if native_parent is not None:
        results.append(native_parent)

    for r in results:
        marker = "ok" if r.ok else "error" if r.unanswered else "refused"
        print(f"  [{marker}] {r.message}")
    for warning in parent_warnings:
        print(f"  [warn] parent: {warning}.")

    body_changed = new_body is not None and new_body != body
    title_changed = new_title is not None and new_title != title
    native_changed = native_parent is not None and native_parent.changed
    any_change = (
        bool(label_add or label_remove)
        or body_changed
        or title_changed
        or native_changed
        or bool(board_writes)
    )

    # A refused field — an axis whose board write could not be resolved, or one the
    # board and the substrate-map both claim — must never be summarised as success:
    # neither as "all fields already set" nor as a bare "updated" (#709). It drives
    # a non-zero exit even when the other fields in the same call apply cleanly; the
    # summary says which is which so a partial application is legible.
    refused = [r for r in results if not r.ok]
    # A field left unset because the board did not answer for it is no refusal:
    # nothing is known of the board, so the call takes the broken tool's code,
    # whatever else it wrote, and a dry-run alike ([pkit:ADR-096] point 4).
    unanswered = [r for r in refused if r.unanswered]
    not_set = 3 if unanswered else 1

    if not any_change:
        if refused:
            print(
                f"\n[{'error' if unanswered else 'refused'}] #{args.issue_number}: "
                f"nothing written — {_field_list(refused)} could not be set here "
                "(see above). This is NOT 'already set': the field(s) remain unset."
            )
            return not_set
        print(f"\n[ok] #{args.issue_number}: no change (all fields already set).")
        return 0

    if args.dry_run:
        # The board plan is fully resolved by now (names → ids), so a dry-run can
        # report the concrete write it would make. The resolution itself is a READ:
        # nothing on the board was touched to learn this.
        for w in board_writes:
            print(
                f"  [dry-run] would set board field `{w.field_name}` = "
                f"{w.option_name!r} (field {w.field_id}, option {w.option_id}, "
                f"item {w.item_id})"
            )
        print("\n[dry-run] gh would be invoked; nothing written.")
        if refused:
            print(
                f"[{'error' if unanswered else 'refused'}] {_field_list(refused)} "
                "could not be set here even outside dry-run (see above)."
            )
            return not_set
        return 0
    if not args.yes and sys.stdin.isatty():
        reply = input("Write the change(s)? [y/N] ").strip().lower()
        if reply not in ("y", "yes"):
            print("aborted.", file=sys.stderr)
            return 0

    # The parent's two records are written back to back, the native link first:
    # a link that cannot be made stops the call before the first line changes,
    # so the two never name different parents because of this call.
    if native_changed and not _write_native_parent(
        args.issue_number, args.parent, config, had_parent=native_holder is not None
    ):
        return 3
    if body_changed:
        stamped = provenance.stamp(new_body or "", provenance.read_versions(capability_root))
        if not _gh_write_body(args.issue_number, stamped, config):
            if native_changed:
                print(
                    f"\n[failed] #{args.issue_number}: the native link is now under "
                    f"#{args.parent}, but the first line was NOT rewritten; re-run "
                    "the same set-field to bring the first line along."
                )
            return 3
    if label_add or label_remove:
        if not _gh_edit_labels(args.issue_number, label_add, label_remove, config):
            return 3
    if title_changed:
        if not _gh_write_title(args.issue_number, new_title or "", config):
            return 3
    for write in board_writes:
        if not _write_board_field(write, config):
            # The plan line above read `[ok] priority: set board field …`. That
            # write did not happen, so say so on the same stream the plan was
            # printed on before exiting non-zero — a failed write must never be
            # left looking like the reported plan (#709).
            print(
                f"\n[failed] #{args.issue_number}: board field "
                f"`{write.field_name}` = {write.option_name!r} was NOT written "
                f"(see stderr); {write.axis} remains unset."
            )
            return 3

    if refused:
        applied = [r for r in results if r.ok and r.changed]
        held = [r for r in refused if not r.unanswered]
        parts = [f"applied {_field_list(applied) or 'nothing'}"]
        if held:
            parts.append(f"REFUSED {_field_list(held)}")
        if unanswered:
            parts.append(f"the board did not answer for {_field_list(unanswered)}")
        print(
            f"\n[partial] #{args.issue_number}: {'; '.join(parts)} "
            "(see above — not written on any substrate)."
        )
        if unanswered:
            print("  Re-running sets what is still unset, and nothing a second time.")
        return not_set

    print(f"\n[ok] #{args.issue_number}: updated.")
    return 0


def _field_list(results: list[FieldResult]) -> str:
    """`priority, workstream` — the field names of `results`, for a summary line.

    Deduplicated, order-preserving: the summary names each field once even if a
    field contributed more than one result (a kind change contributes both `kind`
    and `title`).
    """
    seen: list[str] = []
    for r in results:
        if r.field not in seen:
            seen.append(r.field)
    return ", ".join(seen)


# ---- planning -------------------------------------------------------------


def _route_axes(
    *,
    priority: str | None,
    workstream: str | None,
    config: dict,
    substrate_map: axis_labels.SubstrateMap | None,
    board_id: int | str | None = None,
) -> tuple[dict[str, str], dict[str, str], list[FieldResult]]:
    """Split the requested priority/workstream axes by the substrate that owns them.

    Returns ``(label_axes, board_axes, results)`` — the axes to plan as labels, the
    axes to plan as board single-selects, and any result the routing itself
    produced (today: the degrade refusal).

    **Which substrate owns the axis is asked of `_lib/axis_carriage`, and of
    nothing else** ([project-management:DEC-051-axis-carriage-activation] decision
    points 1 and 4). The map's binding is the answer, and `has_projects_v2_board`
    carries no axis ([project-management:DEC-062-axes-chosen-in-the-map] point 1).
    This replaces the previous predicate — the flag crossed with
    `axis_is_label_bound` — so what the writer and the gate share is the ANSWER,
    not a duplicated cross, and one composition is the stronger guarantee of that.

    **The gate agrees with this writer.** Both sides ask the one accessor, which
    is what makes the agreement structural rather than a convention each has to
    remember.
    """
    label_axes: dict[str, str] = {}
    board_axes: dict[str, str] = {}
    results: list[FieldResult] = []
    board_ref = f" #{board_id}" if board_id is not None else ""

    for axis, value in (("priority", priority), ("workstream", workstream)):
        if value is None:
            continue
        carried = axis_carriage.carriage(axis, config, substrate_map)
        if carried == "board":
            board_axes[axis] = value
            continue
        if carried in ("kit-label", "adopter-label"):
            label_axes[axis] = value
            continue
        if carried == "degrade":
            # Declared unsupported (or omitted, which the schema defines as the
            # same): nothing carries the axis by the adopter's own declaration.
            results.append(
                FieldResult(
                    field=axis,
                    ok=True,
                    changed=False,
                    message=(
                        f"{axis}: unsupported under your substrate-map "
                        f"(value {value!r}); not set here"
                    ),
                )
            )
            continue
        # SERVED, but on a substrate this verb does not write. Refuse rather than
        # write nowhere and report success.
        where = axis_carriage.describe(axis, config, substrate_map)
        results.append(
            FieldResult(
                field=axis,
                ok=False,
                changed=False,
                message=(
                    f"{axis}: set-field does not write the substrate that carries "
                    f"`{axis}` — it is carried {where}. NOT SET: {value!r} was not "
                    f"recorded on any substrate. Bind `{axis}` to a label (or "
                    f"`board: true`, with a board configured{board_ref}) in "
                    f"project/substrate-map.yaml, or set the value on its own "
                    f"substrate directly."
                ),
            )
        )

    return label_axes, board_axes, results


def _plan_labels(
    *,
    priority: str | None,
    workstream: str | None,
    current_labels: list[str],
    substrate_map: axis_labels.SubstrateMap | None,
) -> tuple[list[FieldResult], list[str], list[str]]:
    """Resolve priority/workstream to add/remove label sets (idempotent).

    Mirrors create-issue's `_build_labels` resolution through
    `axis_labels.resolve_write` (so a remapped substrate is honoured), then diffs
    against the issue's current labels: a value already present is a no-op; a
    changed value removes the stale `<axis>:*` label(s) and adds the new one.

    Pure — no gh reads. Only axes `_route_axes` assigned to the LABEL substrate
    reach here; a board-carried axis is planned by `_plan_board_fields` instead, so
    this function no longer needs to know whether a board exists.

    A DEGRADE reaching this function therefore means exactly ONE thing, and it is
    not "the axis is unsupported": routing has already established that a label
    carries this axis, so the only way `resolve_write` can decline is the
    value-unresolvable fourth arm (ADR-026) — the adopter's `remap` has no entry
    for this methodology value. That is a REFUSAL, not a no-op. Reporting it as
    `ok=True, changed=False` (which this did) let a value land on no substrate and
    still exit zero — the never-report-success-on-a-declined-write posture
    [project-management:DEC-051-axis-carriage-activation] decision point 5 requires
    be preserved on whichever path the inversion now enters.
    """
    results: list[FieldResult] = []
    to_add: list[str] = []
    to_remove: list[str] = []

    for axis, value in (("priority", priority), ("workstream", workstream)):
        if value is None:
            continue
        resolved = axis_labels.resolve_write(axis, value, substrate_map)
        if not isinstance(resolved, str):
            results.append(
                FieldResult(
                    field=axis,
                    ok=False,
                    changed=False,
                    message=(
                        f"{axis}: your substrate-map binds `{axis}` to your own "
                        f"labels but its `remap` has no entry for {value!r}, so "
                        f"there is no label to write. NOT SET: {value!r} was not "
                        f"recorded on any substrate. Add a `remap` entry for "
                        f"{value!r} in project/substrate-map.yaml (or pass a value "
                        f"your map remaps)."
                    ),
                )
            )
            continue
        if resolved in current_labels:
            results.append(
                FieldResult(
                    field=axis,
                    ok=True,
                    changed=False,
                    message=f"{axis}: already {resolved!r} (no-op)",
                )
            )
            continue
        # Map-aware stale search: under a `label` binding the substrate is the
        # adopter's OWN label name, which carries no `<axis>:` prefix — a
        # prefix-only search would add the new label and leave the old one on the
        # issue, accumulating two values on a single-valued axis.
        stale = [
            lbl
            for lbl in axis_labels.carried_labels(axis, current_labels, substrate_map)
            if lbl != resolved
        ]
        to_remove.extend(stale)
        to_add.append(resolved)
        results.append(
            FieldResult(
                field=axis,
                ok=True,
                changed=True,
                message=f"{axis}: set {resolved!r}"
                + (f" (was {', '.join(stale)})" if stale else ""),
            )
        )

    return results, to_add, to_remove


def _board_field_name(axis: str) -> str:
    """The Projects-v2 field name to look for, for a methodology `axis`.

    The Title-cased axis name (`priority` → `Priority`, `workstream` →
    `Workstream`) — the convention Projects-v2 boards use, and the name the write
    path now RESOLVES against the board's live field list (case-insensitively, per
    `board_fields.find_field`). Deliberately still not a config lookup: a per-axis
    field-name key would be a new adopter surface, and a board that does not carry
    the conventional name gets a refusal that lists the names it does carry — the
    adopter renames the field (or binds the axis to a label) rather than teaching
    the kit a mapping.
    """
    return axis.capitalize()


def _read_board_state(
    config: dict,
    *,
    issue: dict,
    issue_number: int,
    substrate_map: axis_labels.SubstrateMap | None = None,
) -> BoardState:
    """The board's reads a field write needs: the board's node and live field
    list, from its own read, and the issue's card.

    Everything a board write needs that config does not declare. Both reads go
    through the board READ seam (`_lib/board_fields`) and mutate nothing — so this
    runs unchanged under `--dry-run`, which is what lets a dry-run report the
    concrete write (and refuse a knowably-impossible one) without touching the
    board. The board is read under its owner (`board_fields.board_owner`):
    `gh.default_owner`, else the repository's, which the issue's url names.

    A board that did not answer is captured in `BoardState.error` in the seam's
    words, gh's stderr VERBATIM where there is one: the likely cause is a token
    without the `project` scope, and the remedy is in that text. A board that
    answered with no card for the issue yields `item_id=None` — the membership
    case, which the planner refuses with the remediation composed here: the
    sync, run for the issue, which gives an open issue its missing card
    ([project-management:DEC-072-sync-gives-missing-cards] point 4).
    """
    number = board_fields.board_number(config)
    board_ref = f"Projects-v2 board #{number}" if number else "the Projects-v2 board"
    issue_url = issue.get("url") if isinstance(issue.get("url"), str) else None
    owner = board_fields.board_owner(config, repository_owner=board_fields.url_owner(issue_url))
    holds = board_status.role(config, substrate_map) == "source"
    remediation = missing_card.remedy(issue_number, board_holds_state=holds)

    fields_read = board_fields.read_fields(config, owner=owner)
    if not fields_read.ok or not fields_read.project_id:
        return BoardState(
            error=fields_read.error or f"{board_ref}'s answer carries no id.",
            board_ref=board_ref,
            membership_remediation=remediation,
        )
    project_id = fields_read.project_id

    issue_node_id = issue.get("id") if isinstance(issue.get("id"), str) else None
    if not issue_node_id:
        return BoardState(
            project_id=project_id,
            fields=fields_read.fields,
            error=(
                f"`gh issue view {issue_number}` returned no node id, so the "
                f"issue's card on {board_ref} cannot be looked up."
            ),
            board_ref=board_ref,
            membership_remediation=remediation,
        )

    item = board_fields.resolve_item_id(
        config, issue_node_id=issue_node_id, project_node_id=project_id, owner=owner
    )
    if not item.ok:
        return BoardState(
            project_id=project_id,
            fields=fields_read.fields,
            error=item.error,
            board_ref=board_ref,
            membership_remediation=remediation,
        )

    return BoardState(
        project_id=project_id,
        item_id=item.item_id,
        fields=fields_read.fields,
        board_ref=board_ref,
        membership_remediation=remediation,
    )


def _plan_board_fields(
    *,
    board_axes: dict[str, str],
    state: BoardState,
    issue_number: int,
) -> tuple[list[FieldResult], list[BoardWrite]]:
    """Resolve each board-carried axis to a single-select write, or refuse it.

    Pure — it plans against the `state` snapshot `_read_board_state` gathered, so
    every diagnosis below is reachable in a test without a network and is identical
    under `--dry-run`.

    The refusals, in the order they become knowable. Each names what was looked for
    AND what the board actually offers, because "no `Priority` field" without the
    field list leaves the adopter exactly where report #708 left them — guessing:

      1. **the board did not answer** — nothing is known; surface the seam's
         words verbatim. No refusal: the axis is left unset, and the call takes
         the broken tool's code (``unanswered``).
      2. **no card** — the board answered, and the issue has no item on it.
         Refused, naming the sync run for the issue, rather than adding
         the card: membership is a distinct operation (DEC-019; named out of the
         field-value substrate by ADR-031 point 3) and a decision about what
         belongs on the board, which a field write must not make silently.
      3. **no such field** — lists the board's field names.
      4. **not a single-select** — names the type found; #724 keeps text / number /
         date / iteration out of scope rather than inventing a serialisation.
      5. **no such option** — lists the field's option names. This is the
         classification-vocabulary-vs-board-vocabulary mismatch: the value already
         passed the up-front check against classification.yaml, so the board is
         what disagrees.

    A resolved axis returns `ok=True, changed=True` and a :class:`BoardWrite`.
    There is no pre-write value-equality read (unlike the label path's no-op
    detection): learning the card's CURRENT option costs another round-trip, and
    the write is convergent — re-running sets the same value. The reported line
    describes the write that will be made, which is honest either way.
    """
    results: list[FieldResult] = []
    writes: list[BoardWrite] = []

    for axis, value in board_axes.items():
        field_name = _board_field_name(axis)
        unset = f"NOT SET: {value!r} was not recorded anywhere."

        if state.error is not None:
            results.append(
                FieldResult(
                    field=axis,
                    ok=False,
                    changed=False,
                    message=(
                        f"{axis}: {state.board_ref} did not answer, so "
                        f"`{field_name}` = {value!r} could not be resolved to ids. "
                        f"{unset}\n      reason: {state.error}"
                    ),
                    unanswered=True,
                )
            )
            continue

        if state.item_id is None:
            results.append(
                FieldResult(
                    field=axis,
                    ok=False,
                    changed=False,
                    message=(
                        f"{axis}: issue #{issue_number} has NO CARD on "
                        f"{state.board_ref}, so there is no item whose "
                        f"`{field_name}` field could be set. {unset} Add the card, "
                        f"then re-run: {state.membership_remediation}.\n"
                        f"      (set-field writes field VALUES; putting an issue on "
                        f"a board is a separate membership operation — DEC-019 — "
                        f"and not a side effect this verb takes on your behalf.)"
                    ),
                )
            )
            continue

        field = board_fields.find_field(state.fields, field_name)
        if field is None:
            offered = board_fields.field_names(state.fields)
            results.append(
                FieldResult(
                    field=axis,
                    ok=False,
                    changed=False,
                    message=(
                        f"{axis}: {state.board_ref} has NO FIELD named "
                        f"`{field_name}`. It offers: "
                        f"{', '.join(offered) or '(no fields)'}. {unset} Rename or "
                        f"add a `{field_name}` single-select on the board, or bind "
                        f"`{axis}` to a label in project/substrate-map.yaml — a "
                        f"binding wins over the board flag for the axis it names, "
                        f"so the board keeps working for everything else."
                    ),
                )
            )
            continue

        if not board_fields.is_single_select(field):
            results.append(
                FieldResult(
                    field=axis,
                    ok=False,
                    changed=False,
                    message=(
                        f"{axis}: board field `{field_name}` is a "
                        f"{board_fields.field_type(field)}, not a single-select — "
                        f"UNSUPPORTED FIELD TYPE. set-field writes single-select "
                        f"options only (text / number / date / iteration fields are "
                        f"out of scope), so it will not guess a serialisation for "
                        f"{value!r}. {unset}"
                    ),
                )
            )
            continue

        option_id = board_fields.option_id(field, value)
        if option_id is None:
            offered = board_fields.option_names(field)
            results.append(
                FieldResult(
                    field=axis,
                    ok=False,
                    changed=False,
                    message=(
                        f"{axis}: board field `{field_name}` has NO OPTION named "
                        f"{value!r}. It offers: "
                        f"{', '.join(offered) or '(no options)'}. {unset} The value "
                        f"is declared in classification.yaml, so it is the board's "
                        f"option list that disagrees — add the option on the board, "
                        f"or use one of the names it offers."
                    ),
                )
            )
            continue

        field_id = field.get("id")
        if not isinstance(field_id, str) or not field_id:
            results.append(
                FieldResult(
                    field=axis,
                    ok=False,
                    changed=False,
                    message=(
                        f"{axis}: board field `{field_name}` came back without an "
                        f"id, so it cannot be written. {unset}"
                    ),
                )
            )
            continue

        resolved_name = field.get("name")
        writes.append(
            BoardWrite(
                axis=axis,
                field_name=resolved_name if isinstance(resolved_name, str) else field_name,
                field_id=field_id,
                option_name=value,
                option_id=option_id,
                item_id=state.item_id,
                project_id=state.project_id or "",
            )
        )
        results.append(
            FieldResult(
                field=axis,
                ok=True,
                changed=True,
                message=(
                    f"{axis}: set board field `{field_name}` = {value!r} on {state.board_ref}"
                ),
            )
        )

    return results, writes


def _plan_kind(
    *,
    kind: str,
    title: str,
    current_labels: list[str],
    issue_types: dict,
    classification: dict,
    substrate_map: axis_labels.SubstrateMap | None,
) -> tuple[list[FieldResult], list[str], list[str], str | None]:
    """Resolve a kind change to a `type:*` label swap + title-prefix realignment.

    Reached only for a kind permitted on the issue's structural type — the
    up-front gate in `main` refuses the kind/structural mismatch DEC-011 declares
    a hard-reject before any planning runs. In practice that means: a kind-driven
    (task) issue with any kind, or epic/feature/umbrella with kind `feature` (the
    kind they carry by definition, which lands as a no-op here).

    The `type` axis is ALWAYS a label (per classification.yaml, and the map's
    `board:` arm is inadmissible on it), so unlike priority/workstream there is no
    board path here and no carriage question to ask: the kind label resolves
    through the SAME `axis_labels.resolve_write` create-issue uses, then diffs
    against the issue's current type label(s) — already-correct is a no-op, a
    change removes the stale one and adds the new one.

    **Known gap, unfixed here and NOT touched by the carriage rewiring
    (#712).** A `title-prefix`-bound `type` axis is not detected before resolving:
    `resolve_write` returns the PREFIX string (`[Task]`), which this plans as a
    `gh --label` the tracker does not have — the #454 failure, in set-field rather
    than create-issue, where `_build_labels` guards it by consulting the binding
    kind first. It is left alone deliberately rather than patched in passing: the
    right behaviour for such an adopter is a design question (realigning the title
    prefix may BE the correct write for them, in which case this should not refuse
    but retitle), and it is unrelated to which substrate the board flag claims.

    Title-prefix realignment (the create-issue coupling, reused): the new prefix
    is read from classification.yaml's `title_prefix_by_value[<kind>]` — the same
    map create-issue's title composition uses, so prefix and label cannot diverge.
    The prefix is realigned only when the issue's structural type is kind-driven
    (the leaf `task`, per `structural_restriction`); for epic/feature/umbrella the
    only kind that reaches here is `feature`, whose structural prefix is already
    correct, so no realignment is planned. Returns
    ``(results, to_add, to_remove, new_title)`` where ``new_title`` is None when
    no title rewrite is planned.
    """
    results: list[FieldResult] = []
    to_add: list[str] = []
    to_remove: list[str] = []
    new_title: str | None = None

    resolved = axis_labels.resolve_write("type", kind, substrate_map)
    if not isinstance(resolved, str):
        results.append(
            FieldResult(
                field="kind",
                ok=True,
                changed=False,
                message=(
                    f"kind: unsupported under your substrate-map (value {kind!r}); not labelled"
                ),
            )
        )
        return results, to_add, to_remove, new_title

    if resolved in current_labels:
        results.append(
            FieldResult(
                field="kind",
                ok=True,
                changed=False,
                message=f"kind: already {resolved!r} (no-op)",
            )
        )
    else:
        # Map-aware stale search, as in `_plan_labels`: under a `label` binding the
        # substrate is the adopter's own label name, which carries no `type:`
        # prefix, so a prefix-only search would leave the old kind label in place
        # beside the new one.
        stale = [
            lbl
            for lbl in axis_labels.carried_labels("type", current_labels, substrate_map)
            if lbl != resolved
        ]
        to_remove.extend(stale)
        to_add.append(resolved)
        results.append(
            FieldResult(
                field="kind",
                ok=True,
                changed=True,
                message=f"kind: set {resolved!r}" + (f" (was {', '.join(stale)})" if stale else ""),
            )
        )

    # Realign the title prefix only when the issue's structural type is
    # kind-driven (today: the leaf `task`). For epic/feature/umbrella the only
    # kind that reaches here is `feature` (the up-front gate refuses any other),
    # whose structural prefix already matches — so nothing to realign.
    structural_type = infer_structural_type(title, issue_types, classification=classification)
    if structural_type is not None and classification_rules.kind_drives_title(
        structural_type, classification
    ):
        target_prefix = classification_rules.title_prefix_by_value(classification).get(kind)
        if target_prefix:
            realigned = _retitle_prefix(title, target_prefix)
            if realigned is not None and realigned != title:
                new_title = realigned
                results.append(
                    FieldResult(
                        field="title",
                        ok=True,
                        changed=True,
                        message=f"title: realign prefix to [{target_prefix}]",
                    )
                )

    return results, to_add, to_remove, new_title


def _retitle_prefix(title: str, target_prefix: str) -> str | None:
    """Swap a leading `[...]` title prefix for `[<target_prefix>]`.

    Idempotent — an already-correct prefix returns the title unchanged. Returns
    None when the title has no recognisable `[...] ` prefix to swap (the caller
    only reaches here for a kind-driven structural type, which is inferred FROM a
    recognised prefix, so this is a defensive guard rather than an expected path).
    """
    m = re.match(r"^\[[^\]]+\]\s+(.*)$", title, flags=re.DOTALL)
    if not m:
        return None
    return f"[{target_prefix}] {m.group(1)}"


def _plan_parent(body: str, parent_ref_line: str) -> tuple[str, FieldResult]:
    """Write `parent_ref_line` as the body's first line, losing nothing (idempotent).

    The first line is the first non-blank body line, read past a leading DEC-013
    `Integration:` marker, which sits directly above it. Where that line is a
    parent-ref and nothing else (`_is_parent_ref`: `<Label>: #<N>`, or a
    milestone ref in either form), it is replaced. Anywhere else the new
    parent-ref is added above it — directly below the marker on a marked body,
    so the marker stays the first line with no blank line between the two
    (#765), and at the top of an unmarked one, in place of any blank lines
    leading it — with one blank line before the content that follows. That
    includes a line naming a parent and saying more (`Feature: #12 — auth`):
    every reader reads only the first line, so the new parent-ref above it is
    the one they read, and the words an author wrote stay where they were. The
    plan line says which was done. Setting the parent to the value already
    present is a no-op. A malformed marker is refused before this is reached
    (`main`), so it is never mistaken for content to write above.
    """
    lines = body.splitlines()
    content = [i for i, ln in enumerate(lines) if ln.strip()]
    # The marker is found by the same skip every parent-ref reader applies, so
    # this write puts the parent-ref exactly where the readers look for it.
    marker_idx = content[0] if infer.strip_integration_marker(body) != body else None
    ref_candidates = content[1:] if marker_idx is not None else content
    first_idx = ref_candidates[0] if ref_candidates else None
    kept = _kept_line(lines[first_idx]) if first_idx is not None else ""

    if first_idx is not None and _is_parent_ref(lines[first_idx]):
        if lines[first_idx].strip() == parent_ref_line:
            return body, FieldResult(
                field="parent",
                ok=True,
                changed=False,
                message=f"parent: already {parent_ref_line!r} (no-op)",
            )
        old = lines[first_idx].strip()
        lines[first_idx] = parent_ref_line
        return _rejoin(lines, body), FieldResult(
            field="parent",
            ok=True,
            changed=True,
            message=f"parent: set {parent_ref_line!r} (was {old!r})",
        )

    if marker_idx is not None:
        # No bare parent-ref under the marker — insert one directly below it.
        below = marker_idx + 1
        followed_by_content = below < len(lines) and bool(lines[below].strip())
        lines[below:below] = [parent_ref_line, *([""] if followed_by_content else [])]
        return _rejoin(lines, body), FieldResult(
            field="parent",
            ok=True,
            changed=True,
            message=(
                f"parent: set {parent_ref_line!r} (inserted below the integration marker{kept})"
            ),
        )

    # No bare parent-ref present — prepend one with a blank-line separator. The
    # body's own leading blank lines are dropped, so the separator is the only one.
    rest = "".join(body.splitlines(keepends=True)[content[0] :]) if content else ""
    new_body = parent_ref_line + ("\n\n" + rest if rest else "\n")
    return new_body, FieldResult(
        field="parent",
        ok=True,
        changed=True,
        message=f"parent: set {parent_ref_line!r} (prepended{kept})",
    )


def _kept_line(line: str) -> str:
    """What the plan line adds when the new parent-ref goes above a first line
    that names an issue and says more, which is kept: empty for any other line."""
    named = body_parent_ref.named_issue(line)
    if named is None or _is_parent_ref(line):
        return ""
    return f", above {line.strip()!r}, which names #{named} and says more, so it is kept"


def _rejoin(lines: list[str], body: str) -> str:
    """Join edited body `lines` back into a body, keeping `body`'s final newline."""
    joined = "\n".join(lines)
    return joined + "\n" if body.endswith("\n") else joined


def _leave_refusals(
    issue_number: int,
    body: str,
    new_parent: int | wait_gates.NoIssue | None,
    *,
    capability_root: Path,
    config: dict,
    issue_types: dict,
    substrate_map: axis_labels.SubstrateMap | None,
) -> list[str]:
    """Why moving the issue under ``new_parent``, as `wait_gates.parent_move` gives
    it, takes it out from under the owner of an integration branch its body names
    that has not merged (DEC-085 point 8), each a refusal once the project turns the
    checks on: a parent outside the owner, or no issue, as a milestone line puts it
    under. Where the key could not be read, each is printed as a warning and the move
    goes on, as an edit does with the key off (ADR-109 point 10). With the key off,
    or a parent that stays, nothing is read."""
    if new_parent is None or infer.integration_slug(body) is None:
        return []
    key = waits_key.read(capability_root)
    if key.state == waits_key.OFF:
        return []
    reader = wait_gates.reader(capability_root, config)
    writer = wait_writes.Writer(
        config,
        reader=reader,
        selection=substrate_map.waits
        if substrate_map is not None
        else axis_labels.WaitsSelection(),
        key_on=key.on,
        issue_types=issue_types,
        capability_root=capability_root,
    )
    reasons = wait_gates.leave_refusals(
        reader,
        number=issue_number,
        before=body,
        after=body,
        new_parent=new_parent,
        ancestors=writer.ancestors,
    )
    if key.on:
        return [f"cannot set --parent: {reason}" for reason in reasons]
    if reasons:
        print(f"  [warn] {key.said}")
        for reason in reasons:
            print(f"  [warn] parent: {reason}; the checks, once on, refuse it")
    return []


def _links_natively(parent_ref_line: str, capability_root: Path) -> bool:
    """True when setting this parent-ref also sets a native sub-issue link.

    It does when the line names an issue parent — a milestone is not a
    sub-issue relationship — and containment is `native` (DEC-039: `textual`
    writes no native links).
    """
    label = parent_ref_line.split(":", 1)[0].strip()
    return (
        label != body_parent_ref.MILESTONE_LABEL
        and axis_labels.containment_mode(capability_root) == axis_labels.CONTAINMENT_NATIVE
    )


def _plan_native_parent(holder: containment.NativeParent | None, parent: int) -> FieldResult:
    """The native half of `--parent`: add the link, move it, or leave it."""
    if holder is not None and holder.is_issue(parent):
        return FieldResult(
            field="parent",
            ok=True,
            changed=False,
            message=f"parent: native link already under #{parent} (no-op)",
        )
    if holder is not None:
        return FieldResult(
            field="parent",
            ok=True,
            changed=True,
            message=f"parent: native link moves from {holder.ref} to #{parent}",
        )
    return FieldResult(
        field="parent",
        ok=True,
        changed=True,
        message=f"parent: native link added under #{parent}",
    )


def _is_parent_ref(line: str) -> bool:
    """True when `line` is a parent-ref and nothing else — the only first line
    `--parent` replaces (`body_parent_ref.is_only_a_parent_ref`). A line naming a
    parent and saying more (`Feature: #12 — auth`) is kept below the new one."""
    return body_parent_ref.is_only_a_parent_ref(line)


# ---- schema / config readers (mirroring create-issue + edit-issue) --------


def _axis_values(classification: dict, axis: str) -> set[str]:
    """The declared values for a classification axis (e.g. priority levels)."""
    axes = classification.get("axes") if isinstance(classification, dict) else None
    if not isinstance(axes, dict):
        return set()
    entry = axes.get(axis)
    if not isinstance(entry, dict):
        return set()
    values = entry.get("values")
    out: set[str] = set()
    if isinstance(values, list):
        for v in values:
            if isinstance(v, str):
                out.add(v)
            elif isinstance(v, dict) and isinstance(v.get("value"), str):
                out.add(v["value"])
    return out


def _parent_ref_line(type_entry: dict, parent_num: int, parent_label: str | None = None) -> str:
    """Build the `<Label>: #<N>` parent-ref line (:func:`_parent_line`'s line)."""
    return _parent_line(type_entry, parent_num, parent_label).line


def _parent_line(
    type_entry: dict, parent_num: int, parent_label: str | None = None
) -> body_parent_ref.ParentLine:
    """The `<Label>: #<N>` parent-ref line, through the writer create-issue shares
    (`body_parent_ref.issue_parent_line`): labelled with ``parent_label`` — the
    parent's own label — where the type's form offers it, else with the form's
    first option, a warning saying so where the parent's label was known. Empty
    when the type declares no form."""
    form = type_entry.get("parent_ref_form")
    if not form:
        return body_parent_ref.ParentLine("")
    return body_parent_ref.issue_parent_line(str(form), parent_num, parent_label)


def _parent_check(
    parent_num: int,
    structural_type: str,
    config: dict,
    issue_types: dict,
    classification: dict,
    substrate_map: axis_labels.SubstrateMap | None,
    *,
    child_title: str,
    child_labels: list[str],
) -> tuple[containment_graph.ParentCheck | None, str | None]:
    """Issue ``parent_num`` held to the containment graph for the issue being
    re-parented ([project-management:DEC-005-linking-and-containment]), and the
    label a first line names it with: its type's own
    (`body_parent_ref.type_label`). The label is ``None`` — the form's first
    option is written — where the parent's type cannot be told.

    The parent is read through the containment seam, and both types are told by
    `containment_graph.issue_type` — the issue's from ``child_title`` and
    ``child_labels`` — in ``substrate_map``'s vocabulary where a map is
    present, so the check judges a pair as `validate-issue` judges it.
    ``structural_type`` is the issue's type as this verb reads it for the form
    it writes.

    ``(None, None)`` for a type whose forms name no issue (an EPIC), and for a
    type that declares no form to write: an EPIC's number is a milestone's, so
    issue ``parent_num`` is not its parent and is not read."""
    if not containment_graph.takes_an_issue_parent(issue_types, structural_type):
        return None, None
    child_type = containment_graph.issue_type(
        child_title,
        issue_types,
        classification=classification,
        substrate_map=substrate_map,
        labels=child_labels,
    )
    parent = containment_graph.read_parent(
        parent_num,
        config,
        issue_types,
        classification=classification,
        substrate_map=substrate_map,
    )
    check = containment_graph.check_parent(issue_types, child_type, parent)
    parent_type = parent.structural_type
    return check, body_parent_ref.type_label(issue_types, parent_type) if parent_type else None


# ---- gh write-back --------------------------------------------------------


def _gh_edit_labels(issue_number: int, add: list[str], remove: list[str], config: dict) -> bool:
    cmd = ["gh", "issue", "edit", str(issue_number)]
    for lbl in add:
        cmd.extend(["--add-label", lbl])
    for lbl in remove:
        cmd.extend(["--remove-label", lbl])
    try:
        proc = gh_run(cmd, config, check=False)
    except FileNotFoundError:
        print("error: `gh` not on PATH. Install GitHub CLI.", file=sys.stderr)
        return False
    if proc.returncode != 0:
        print(
            f"error: gh issue edit (labels) failed (exit {proc.returncode}).\n"
            f"stderr: {proc.stderr.strip()}",
            file=sys.stderr,
        )
        return False
    return True


def _write_native_parent(issue_number: int, parent: int, config: dict, *, had_parent: bool) -> bool:
    """Put the issue natively under `parent` through the containment seam.

    True when the caller may go on to rewrite the first line: the link is in
    place (added, moved, or found already there), or the instance has no native
    sub-issues and the issue had no native parent — then the first line is the
    only record, as in `create-issue`. False, with the reason printed, when the
    link could not be put in place: a move GitHub refused on the one-parent
    rule (the issue stays under the parent it has), an "unsupported" answer for
    an issue that does have a native parent, or a failed write. Any 422 GitHub
    refused for another reason is a failed write — the seam never reads one as
    "unsupported" (#808, ADR-035) — reported with GitHub's own words and
    followed by the `containment: textual` way out. Nothing else has been
    written at that point.
    """
    result = containment.move_sub_issue(config, parent_number=parent, child_number=issue_number)
    if result.ok:
        print(f"  [ok] {result.detail}")
        return True
    if result.outcome is containment.LinkOutcome.UNSUPPORTED and not had_parent:
        print(f"  [warn] {result.detail}; the first line alone records the parent")
        return True
    print(
        f"\n[failed] #{issue_number}: parent NOT set — {result.detail}. Nothing "
        "was written: the first line and the native link are as they were."
    )
    if result.refused:
        print(f"  → {axis_labels.TEXTUAL_CONTAINMENT_WAY_OUT}")
    return False


def _write_board_field(write: BoardWrite, config: dict) -> bool:
    """Execute one resolved board single-select write; True on success.

    The write is obtained from `substrate_writes.write_field_value` — ADR-031's
    sole constructor for a non-label substrate write, the same primitive the
    `set-board-field` hook uses. set-field never string-builds a `gh project
    item-edit` argv itself; the difference between this call site and the hook's is
    only WHERE the ids came from (resolved here from names, hand-authored there).

    On failure the primitive's `error` — gh's stderr verbatim — is printed and the
    caller exits 3. Nothing is retried and nothing else is rolled back: application
    is idempotent, so a re-run converges.
    """
    result = substrate_writes.write_field_value(
        config,
        item_id=write.item_id,
        field_id=write.field_id,
        project_id=write.project_id,
        single_select_option_id=write.option_id,
    )
    if not result.ok:
        print(
            f"error: writing board field `{write.field_name}` = "
            f"{write.option_name!r} for {write.axis} failed.\n"
            f"stderr: {result.error or 'no stderr'}",
            file=sys.stderr,
        )
        return False
    return True


def _gh_write_title(issue_number: int, title: str, config: dict) -> bool:
    """Write the realigned title via `gh issue edit --title` (edit-issue's pattern)."""
    cmd = ["gh", "issue", "edit", str(issue_number), "--title", title]
    try:
        proc = gh_run(cmd, config, check=False)
    except FileNotFoundError:
        print("error: `gh` not on PATH. Install GitHub CLI.", file=sys.stderr)
        return False
    if proc.returncode != 0:
        print(
            f"error: gh issue edit (title) failed (exit {proc.returncode}).\n"
            f"stderr: {proc.stderr.strip()}",
            file=sys.stderr,
        )
        return False
    return True


def _gh_write_body(issue_number: int, body: str, config: dict) -> bool:
    """Write the rewritten body via `gh issue edit --body-file` (edit-issue's pattern)."""
    with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8", delete=False) as f:
        f.write(body)
        body_path = f.name
    try:
        cmd = ["gh", "issue", "edit", str(issue_number), "--body-file", body_path]
        try:
            proc = gh_run(cmd, config, check=False)
        except FileNotFoundError:
            print("error: `gh` not on PATH. Install GitHub CLI.", file=sys.stderr)
            return False
        if proc.returncode != 0:
            print(
                f"error: gh issue edit failed (exit {proc.returncode}).\n"
                f"stderr: {proc.stderr.strip()}",
                file=sys.stderr,
            )
            return False
    finally:
        with contextlib.suppress(OSError):
            Path(body_path).unlink(missing_ok=True)
    return True


# ---- argument parsing -----------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="set-field",
        description=(
            "Declaratively set an issue's kind / priority / workstream / parent "
            "classification field(s) in one batch call. Validates up front and "
            "refuses before any mutation on an unknown value; idempotent on "
            "re-run. Reuses create-issue's classification resolution (DEC-038); "
            "a kind change swaps the type:* label and realigns the title prefix. "
            "Under a Projects-v2 board, priority/workstream are written as board "
            "single-select values — field and option resolved by NAME at runtime — "
            "and refused with a diagnosis (naming what the board offers) when the "
            "issue has no card, or the field / option / field type cannot serve it."
        ),
    )
    parser.add_argument("issue_number", type=int, help="GitHub issue number.")
    parser.add_argument(
        "--kind",
        default=None,
        help=(
            "Classification `type:*` value (one of the adopter's classification "
            "type values, e.g. bug/feature/docs/test/refactor/maintenance). "
            "Swaps the prior type:* label and realigns the title prefix per "
            "classification.yaml's title_prefix_by_value when the title is "
            "kind-driven."
        ),
    )
    parser.add_argument(
        "--priority",
        default=None,
        help=(
            "Priority value (one of the adopter's classification priority values). "
            "Written as a label, or — under a Projects-v2 board — as the board's "
            "`Priority` single-select option."
        ),
    )
    parser.add_argument(
        "--workstream",
        default=None,
        help=(
            "Workstream slug, one project/workstreams.yaml holds as active. Written "
            "as a label, or — under a Projects-v2 board — as the board's "
            "`Workstream` single-select option."
        ),
    )
    parser.add_argument(
        "--parent",
        type=int,
        default=None,
        help=(
            "Parent issue number; rewrites the body's first parent-ref line and "
            "moves the native sub-issue link. Refused before anything is written "
            "(--dry-run included) when the parent's type is not one this issue's "
            "type may sit under (issue-types.yaml's parent_issue_types, DEC-005; "
            "no --bypass, and no --force), when the number names a pull request, "
            "or when the parent cannot be read to tell; where either type cannot "
            "be told the parent is accepted with a warning. For an EPIC the "
            "number names a milestone, not an issue."
        ),
    )
    parser.add_argument(
        "--capability-root",
        type=Path,
        default=None,
        help=(
            "Path to the installed capability's directory "
            f"(default: <repo-root>/.pkit/capabilities/{CAPABILITY_NAME}/)."
        ),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate + show the plan; do not invoke gh.",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip the confirmation prompt.",
    )
    session_guard.add_override_argument(parser)
    return parser


# ---- helpers --------------------------------------------------------------


def _read_yaml(path: Path, yaml_loader: YAML) -> dict:
    if not path.is_file():
        return {}
    try:
        data = yaml_loader.load(path.read_text(encoding="utf-8"))
    except (OSError, YAMLError):
        return {}
    return data if isinstance(data, dict) else {}


def _read_members(capability_root: Path, yaml_loader: YAML) -> list[dict]:
    path = capability_root / "project" / "members.yaml"
    if not path.is_file():
        return []
    try:
        data = yaml_loader.load(path.read_text(encoding="utf-8")) or {}
    except (OSError, YAMLError):
        return []
    members = data.get("members") if isinstance(data, dict) else None
    return members if isinstance(members, list) else []


if __name__ == "__main__":
    sys.exit(main())
