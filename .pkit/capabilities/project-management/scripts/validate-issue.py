#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
# ]
# ///
"""Project-management capability — validate-issue (verb-subject per DEC-020).

Validates an existing GitHub issue against the methodology's body
shape: titles.yaml's title checks per type, per-type required sections,
classification axes presence + uniqueness, parent-ref first line, and
the use cases the body cites in its `## Use cases` section against the
use-case point, read only for a Feature or Task body that cites one
(DEC-054), the decision ids the body cites, asked of the backbone
only for a body that cites one (DEC-010), and, on a Task, each hint of a
wait no wait of the Task names, as filing and editing flag it, a warning
([project-management:DEC-085-issue-waits] point 7, `_lib/wait_filing`).
Emits findings tagged by the
severity tokens from validation-severity.yaml (hard-reject /
bypassable-with-audit / warning).
The body's required sections and universal rules are read by
`_lib/body_rules`, the reader create-issue and edit-issue share.

The issue's parent is held to issue-types.yaml's containment graph
([project-management:DEC-005-linking-and-containment]), under either hierarchy
mode: an issue already under a parent its type may not sit under is reported —
never rewritten — at a hard-reject under `--phase create` and a warning under
`--phase transition` (`containment_graph.existing_violation_severity`). The
parent judged is the one the containment seam resolves
(`containment.resolve_parent`, one read of the issue's record): the native parent
wherever one was read, else the one the first line asserts under an issue
type's own label. Its type is read once more, only where there is a parent to
judge; both types are told through the substrate map's vocabulary where one is
present (`containment_graph.issue_type`). A parent that cannot be read, or one in
another repository, is reported at warning as not checked, never as a
violation; an issue or a parent whose type cannot be told draws nothing.

Which substrate carries each classification axis — and therefore what the
presence gate may demand — is asked of `_lib/axis_carriage`, never of the board
flag directly ([project-management:DEC-051-axis-carriage-activation] decision
point 4). The file's one remaining flag read serves board MEMBERSHIP (DEC-019),
a different question from carriage.

Membership is read through the board read seam, as every card is
([pkit:ADR-096] point 5): the issue's card on the configured board, found among
the issue's own cards, in the request that shows the board answered. It has
three outcomes: a card, which satisfies the check; a board that answered with no
card, the drift DEC-019 names (`board_membership.missing`); and a board that did
not answer (`board_membership.unverified`), reported in the seam's words at
DEC-019's drift severity and never as an issue off the board. That severity
lets the issue through, so the check exits as it does. A project with no board
makes no call, and nor does a state issue, which takes no card (DEC-058 point
3).

Membership predicate per DEC-021 runs at startup; closed mode refuses
non-members (the gate applies to all mutating + read commands in the
v0.3.0 stub).

Self-contained via PEP 723; runs via
  uv run --script .pkit/capabilities/project-management/scripts/validate-issue.py 42

Or via the dispatcher:
  pkit project-management validate-issue 42

Exit codes:
  0  every check passed or only warning-level findings
  1  one or more hard-reject (or unbypassed bypassable-with-audit) findings
  2  usage error (issue not found; gh failure)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib import (
    axis_carriage,
    axis_labels,
    board_fields,
    board_status,
    body_parent_ref,
    body_rules,
    bootstrap_gate,
    build_claims,
    classification_rules,
    containment,
    containment_graph,
    decision_ids,
    missing_card,
    title_rules,
    use_case_citations,
    wait_filing,
    wait_writes,
    waits,
    waits_key,
)
from _lib import lifecycle_inference as infer
from _lib.gh import gh_get_issue, load_adopter_config
from _lib.membership import (
    CAPABILITY_NAME,
    check_membership,
    resolve_capability_root,
    resolve_invoker_identity,
)
from _lib.placeholder_detection import (
    PHASE_CREATE,
    PHASE_TRANSITION,
    detect_placeholder_residuals,
)
from _lib.state_issues import is_state_issue
from _lib.structural_type import infer_structural_type
from _lib.sync_switch import repo_root

SEVERITY_HARD_REJECT = "hard-reject"
SEVERITY_BYPASSABLE = "bypassable-with-audit"
SEVERITY_WARNING = "warning"


@dataclass(frozen=True)
class Finding:
    """One validation finding."""

    severity: str
    label: str
    detail: str


#: Reads an issue's card on the configured board: given the config and the
#: issue, the seam's :class:`board_fields.ItemLookup`.
MembershipReader = Callable[[dict, dict], board_fields.ItemLookup]


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Validate an existing GitHub issue against the project-management "
            "methodology's body + classification rules. Reports findings by "
            "severity; exit code is the contract for CI gating."
        ),
    )
    parser.add_argument(
        "issue_number",
        type=int,
        help="GitHub issue number to validate.",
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
        "--phase",
        choices=(PHASE_CREATE, PHASE_TRANSITION),
        default=PHASE_TRANSITION,
        help=(
            "Validation phase. 'create' — body was just stamped from the "
            "template (empty-checkbox-section is a warning, not a hard-reject). "
            "'transition' (default) — body is being validated at a lifecycle "
            "transition; empty-checkbox-section is a hard-reject per DEC-031."
        ),
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON instead of human-readable text.",
    )
    args = parser.parse_args()

    capability_root = resolve_capability_root(args.capability_root)
    if capability_root is None:
        print(
            f"error: {CAPABILITY_NAME} capability not found.",
            file=sys.stderr,
        )
        return 2

    # Prerequisite gate (#747): refuse on an un-bootstrapped project rather
    # than operating on assumed defaults. See _lib/bootstrap_gate.py.
    if not bootstrap_gate.enforce("validate-issue", capability_root=capability_root):
        return 2

    yaml_loader = YAML(typ="safe")

    config = load_adopter_config(capability_root)

    members = _read_members(capability_root, yaml_loader)
    invoker = resolve_invoker_identity(config=config)
    membership = check_membership(members, invoker)
    if not membership.allowed:
        print(membership.refusal_message, file=sys.stderr)
        return 1

    # Read schemas + adopter config.
    issue_types = _read_yaml(capability_root / "schemas" / "issue-types.yaml", yaml_loader)
    titles = _read_yaml(capability_root / "schemas" / "titles.yaml", yaml_loader)
    body_format = _read_yaml(capability_root / "schemas" / "body-format.yaml", yaml_loader)
    classification = _read_yaml(capability_root / "schemas" / "classification.yaml", yaml_loader)
    config = _read_yaml(capability_root / "project" / "config.yaml", yaml_loader)
    mandatory_state = _read_yaml(
        capability_root / "schemas" / "mandatory-issue-state.yaml", yaml_loader
    )

    issue = _gh_get_issue(args.issue_number, config)
    if issue is None:
        return 2

    # The adopter's substrate-map (DEC-036 / ADR-026), loaded once and threaded
    # into the validation. None ⇒ greenfield (no map). The type-presence gate
    # and the hierarchy mode below both read it, so load it here rather than
    # re-walking the tree per consumer.
    substrate_map = axis_labels.load_substrate_map(capability_root)

    # The adopter's hierarchy MODE (DEC-036 D4). Governs whether a missing /
    # malformed parent-ref first line hard-rejects (gated / greenfield) or
    # degrades to a warning (advisory) — the body-format.yaml parent-ref rule
    # is one of the two parent-requiredness rules advisory relaxes. None map ⇒
    # gated (greenfield, byte-unchanged); a present map carries its own mode.
    hierarchy = (
        axis_labels.hierarchy_disposition(substrate_map)
        if substrate_map is not None
        else axis_labels.HIERARCHY_GATED
    )

    # One lookup of the records the body cites, shared by the check of its ids
    # and of its hints of a wait.
    lookup = decision_ids.once(decision_ids.lookup)
    findings = _validate_issue(
        issue=issue,
        issue_types=issue_types,
        titles=titles,
        body_format=body_format,
        classification=classification,
        config=config,
        mandatory_state=mandatory_state,
        capability_root=capability_root,
        phase=args.phase,
        hierarchy=hierarchy,
        substrate_map=substrate_map,
        issue_number=args.issue_number,
        # The use-case point (DEC-054): read only for a Feature or Task body
        # that cites a use case.
        use_cases=use_case_citations.read_point,
        # The records (DEC-010): asked of the backbone only for a body that
        # cites a decision id.
        records=lookup,
        # The issue's card on the configured board (DEC-019): read through the
        # board read seam only where a board is configured.
        membership=_read_membership,
        # The hints of a wait in a Task's body that no wait names (DEC-085
        # point 7), read only for a Task.
        wait_hints=_wait_hints(capability_root, config, issue_types, classification, lookup),
    )

    if args.json:
        out = {
            "issue_number": args.issue_number,
            "issue_title": issue.get("title", ""),
            "findings": [
                {"severity": f.severity, "label": f.label, "detail": f.detail} for f in findings
            ],
        }
        print(json.dumps(out, indent=2))
    else:
        _print_findings(args.issue_number, issue, findings)

    # Exit code: non-zero on any hard-reject or bypassable.
    has_blocking = any(f.severity in (SEVERITY_HARD_REJECT, SEVERITY_BYPASSABLE) for f in findings)
    return 1 if has_blocking else 0


# ---- validation -----------------------------------------------------


def _validate_issue(
    *,
    issue: dict,
    issue_types: dict,
    titles: dict,
    body_format: dict,
    classification: dict | None = None,
    config: dict,
    mandatory_state: dict | None = None,
    capability_root: Path | None = None,
    phase: str = PHASE_TRANSITION,
    hierarchy: str = axis_labels.HIERARCHY_GATED,
    substrate_map: axis_labels.SubstrateMap | None = None,
    issue_number: int | None = None,
    use_cases: use_case_citations.Reader | None = None,
    records: decision_ids.Reader | None = None,
    membership: MembershipReader | None = None,
    wait_hints: WaitHints | None = None,
) -> list[Finding]:
    """The issue's findings. ``issue_number`` given, the containment check is
    made — the one check that reads the tracker: the issue's record, for its
    native parent, and its parent's, for the parent's type; omitted, it is
    not."""
    findings: list[Finding] = []
    title = str(issue.get("title", ""))
    body = str(issue.get("body") or "")
    labels = [
        lbl.get("name", "") if isinstance(lbl, dict) else str(lbl)
        for lbl in (issue.get("labels") or [])
    ]
    assignees = issue.get("assignees") or []

    # Infer structural type from the title prefix, substrate-aware (#553): the
    # kit's own prefix vocabulary in greenfield, the ADOPTER's declared prefixes
    # when the substrate-map binds `type` via title-prefix.
    # `classification` IS passed so greenfield recognises the kind-driven Task
    # prefixes (`[Bug]` / `[Docs]` / `[Test]` / `[Refactor]` / `[Chore]`) that
    # create-issue writes and titles.yaml's `issue-task` pattern allows (#895).
    # Brownfield is unaffected: a present `substrate_map` short-circuits the
    # resolver before the kind-driven vocabulary is consulted, so an adopter
    # non-match still resolves to None (the undeterminable close-gate failure
    # below relies on it). `labels` is deliberately NOT passed — a title whose
    # prefix is missing must still fail `title.format`, not be recovered from
    # its `type:*` label.
    structural_type = infer_structural_type(
        title,
        issue_types,
        classification=classification,
        substrate_map=substrate_map,
    )

    # Title format / pattern.
    #
    # The kit's title vocabulary (issue-types prefixes + the titles.yaml regex)
    # is the authority ONLY where the kit's own labels carry `type`: with no map,
    # or under `type: {kit-label: true}`, which reads as no map does (DEC-062
    # point 4). Elsewhere under a substrate-map:
    #   * `type` bound to title-prefix ⇒ the type IS title-carried, and the
    #     yardstick is the ADOPTER's prefixes (resolved above). A title matching
    #     none of them resolves to NO structural type — an undeterminable
    #     close-gate failure, so it hard-rejects `title.format` exactly as
    #     greenfield hard-rejects an unknown prefix (only the message vocabulary
    #     differs, naming the adopter's declared prefixes rather than the kit's;
    #     architect ruling (b), #553); the kit's titles.yaml regex (which
    #     hardcodes `[EPIC]` etc.) does NOT additionally apply (the adopter owns
    #     the title format).
    #   * `type` bound to label/derive/unsupported/absent ⇒ the type is NOT
    #     title-carried; no title-format demand is made (its presence gate / the
    #     capability matrix covers the axis via its own substrate).
    kit_type = axis_labels.axis_expects_kit_labels("type", substrate_map)
    type_title_carried = kit_type or axis_labels.axis_is_title_carried("type", substrate_map)
    if type_title_carried and structural_type is None:
        expected = _expected_type_prefixes(issue_types, substrate_map, classification)
        if kit_type:
            findings.append(
                Finding(
                    SEVERITY_HARD_REJECT,
                    "title.format",
                    f"title {title!r} does not match any known type prefix "
                    f"(expected one of {', '.join(expected)}).",
                )
            )
        else:
            findings.append(
                Finding(
                    SEVERITY_HARD_REJECT,
                    "title.format",
                    f"title {title!r} matches none of the adopter's declared "
                    f"substrate-map type prefixes "
                    f"(expected one of {', '.join(expected)}).",
                )
            )
    elif structural_type is not None and kit_type:
        # Greenfield: also run the type's titles.yaml checks — the pattern and
        # every declared wording rule (#803). Under a present map they do not
        # apply (the adopter owns the title format). At a transition a blocking
        # wording rule reports as a warning: it is refused where a title is
        # written, and does not wall the move of a title written before it.
        for severity, label, detail in title_rules.check_title(
            titles,
            title_rules.issue_key(structural_type),
            title,
            at_transition=phase == PHASE_TRANSITION,
        ):
            findings.append(Finding(severity, label, detail))

    # Type axis presence (per DEC-012), fully substrate-aware per-binding (#553).
    #
    # The kit's `type:*` labels are the type substrate ONLY in greenfield. Under a
    # substrate-map the type axis resolves through the adopter's OWN substrate, so
    # the presence demand is per-binding — and it mirrors pre-check's disposition
    # on the same repo, so the two gates agree across every binding:
    #   * kit labels (greenfield)  — require exactly one `type:*` label, and
    #                                cross-check its kind vs the structural type
    #                                (DEC-011). Byte-unchanged.
    #   * title-prefix             — the type IS the title prefix; a missing /
    #                                unrecognised one is the `title.format` finding
    #                                above. No label is written or demanded.
    #   * label remap              — require one of the adopter's remapped type
    #                                labels (resolve_read). A missing one is a
    #                                genuine missing-value, gated as greenfield
    #                                gates a missing `type:*`.
    #   * derive / unsupported     — nothing to carry; no presence demand.
    # Every arm routes through the ONE carriage accessor — no second source of
    # truth for "which substrate?" ([project-management:DEC-051-axis-carriage-
    # activation] decision point 4). `type` is never board-carried (it is always
    # a label: PR-title alignment reads it, and a board field is invisible from a
    # PR), so the accessor's answer here is the seam's answer and this arm's
    # behaviour is unchanged — but it is now the same question the priority /
    # workstream block below asks, of the same answerer, rather than a second
    # predicate that happens to agree.
    type_carriage = axis_carriage.carriage("type", config, substrate_map)
    if type_carriage == "kit-label":
        # --- Greenfield: the kit's `type:*` labels are the substrate. ---
        type_labels = [lbl for lbl in labels if axis_labels.is_axis_label(lbl, "type")]
        if len(type_labels) == 0:
            findings.append(
                Finding(
                    SEVERITY_HARD_REJECT,
                    "classification.type.missing",
                    "no `type:*` label present (required by classification.yaml).",
                )
            )
        elif len(type_labels) > 1:
            findings.append(
                Finding(
                    SEVERITY_HARD_REJECT,
                    "classification.type.multiple",
                    f"multiple `type:*` labels — must be mutually exclusive: "
                    f"{', '.join(type_labels)}",
                )
            )
        else:
            # Exactly one `type:*` label — cross-check the kind against the issue's
            # structural type (DEC-011's kind/structural restriction). A
            # non-`feature` kind on an epic/feature/umbrella manufactures the
            # kind/structural mismatch that breaks the closing PR's Conventional-
            # Commits `<type>` derivation. This is the validate-issue enforcement
            # point DEC-011 names ("refused at create-issue and at validate-issue").
            # Reads `allowed_structural_types_per_kind` via the SAME shared
            # predicate create-issue / set-field call — single source of truth.
            # Fires only when the structural type is known (the title.format
            # finding above already covers an unrecognised prefix).
            #
            # DEC-011 cross-check stays inert in brownfield BY CONSTRUCTION: it
            # lives inside this greenfield-only branch, and in brownfield the kit
            # writes no `type:*` label to cross-check (kind and structural type are
            # the same title-derived signal there — nothing to cross-check).
            #
            # Severity is phase-split (architect review, #410), mirroring the
            # placeholder-residual phase pattern (detect_placeholder_residuals):
            #   - `--phase create` — hard-reject: refuse the mismatch at the point
            #     of manufacture, using the schema's authored `mismatch_severity`
            #     token (hard-reject in the shipped classification).
            #   - `--phase transition` (validate-issue's default) — the SAME
            #     finding at warning: a pre-existing container-kind mismatch
            #     corrupts the closing-PR conv-type derivation (a create-PR-time
            #     concern), NOT the transition in flight. Reporting rather than
            #     blocking keeps a lifecycle transition from being walled on
            #     traversal of a mismatched live ancestor (e.g. EPIC #128).
            # Any phase other than `transition` (only `create` today) keeps the
            # schema-authored severity — the hard-reject is the default posture,
            # and only the transition gate relaxes it.
            kind = axis_labels.read("type", labels)
            if (
                kind is not None
                and structural_type is not None
                and not classification_rules.kind_allowed_for_structural_type(
                    kind, structural_type, classification or {}
                )
            ):
                if phase == PHASE_TRANSITION:
                    severity = SEVERITY_WARNING
                else:
                    severity = _severity_from_token(
                        classification_rules.mismatch_severity_token(classification or {})
                    )
                findings.append(
                    Finding(
                        severity,
                        "classification.type.structural-mismatch",
                        f"kind {kind!r} (its type:* label) is not valid for "
                        f"structural type {structural_type!r} — epic/feature/"
                        "umbrella carry kind 'feature' by definition "
                        "(classification.yaml structural_restriction / DEC-011). "
                        "Re-file the non-feature kind as a Task, or set the kind "
                        "to 'feature'.",
                    )
                )
            # Title prefix vs kind label (titles.yaml's `issue-task` validation
            # with `check: kind-prefix` — "Title prefix matches the issue's kind
            # label per classification.yaml's `title_prefix_by_value` map" — the
            # one title check that needs the label, so it runs here rather than
            # in title_rules). Applies only where the kind drives the title
            # (`task` today, read from the restriction table) and only in
            # greenfield, where the kit owns the title format.
            #
            # Phase-split exactly like the structural mismatch above (#410):
            # the declared severity (hard-reject) at `--phase create` refuses the mismatch
            # where it is manufactured; at `--phase transition` it is a warning,
            # because a pre-existing prefix/kind drift is cosmetic to the move
            # in flight (the closing PR's conv-type reads the label, not the
            # prefix). Hard-rejecting at transition would newly wall every
            # already-filed drifted Task that validated clean before #895.
            if (
                kind is not None
                and structural_type is not None
                and kit_type
                and classification_rules.kind_drives_title(structural_type, classification or {})
            ):
                expected_prefix = classification_rules.title_prefix_by_value(
                    classification or {}
                ).get(kind)
                if isinstance(expected_prefix, str) and not title.startswith(
                    f"[{expected_prefix}] "
                ):
                    findings.append(
                        Finding(
                            SEVERITY_WARNING
                            if phase == PHASE_TRANSITION
                            else title_rules.declared_severity(
                                title_rules.format_entry(
                                    titles, title_rules.issue_key(structural_type)
                                ),
                                title_rules.CHECK_KIND_PREFIX,
                                SEVERITY_HARD_REJECT,
                            ),
                            "title.kind-prefix-mismatch",
                            f"title prefix does not match the issue's kind: "
                            f"kind {kind!r} (its type:* label) takes "
                            f"`[{expected_prefix}]` per classification.yaml "
                            "title_prefix_by_value. Retitle the issue, or change "
                            "its kind (set-field --kind rewrites both together).",
                        )
                    )
    elif type_carriage == "adopter-label":
        # --- Present map, `type` bound to an adopter LABEL remap. ---
        # The adopter's own type labels are the substrate; require one present
        # (resolve_read reverse-maps it to the kit value, or None if absent). A
        # missing one is a genuine missing-value — hard-reject, exactly as
        # greenfield gates a missing `type:*` (G1). No DEC-011 cross-check: the
        # kind/structural cross-check is greenfield-only (above).
        if axis_labels.resolve_read("type", labels, substrate_map) is None:
            findings.append(
                Finding(
                    SEVERITY_HARD_REJECT,
                    "classification.type.missing",
                    "no type label present — substrate-map.yaml binds `type` to a "
                    "label remap; one of the adopter's remapped type labels is "
                    "required (see the `type` binding in project/substrate-map.yaml).",
                )
            )
    # else: `type` bound to title-prefix (handled by title.format above), derive,
    # unsupported, or absent — nothing to carry, so no presence demand (mirrors
    # pre-check reporting the axis served/degraded via its own substrate).

    # Carriage FIRST, per axis — the composition ordering ADR-026 pins and
    # [project-management:DEC-051-axis-carriage-activation] decision point 4
    # restores. This block used to open `if not has_board:`, a board-versus-label
    # decision taken BEFORE the seam was consulted, so under a configured board
    # `priority` and `workstream` never reached the seam at all and the adopter's
    # own binding was not consulted by the reader. That is the reader half of the
    # reported ordering inversion (#708); the `type` axis above already resolved
    # in the pinned order, which is why it was never affected and is the in-tree
    # oracle for the shape these two now follow.
    #
    # The demand now FOLLOWS the carriage — never demand a label the adopter's
    # substrate does not carry:
    #
    #   * `kit-label`     — greenfield with no board claiming the axis: the kit's
    #                       own `<axis>:*` label, required and mutually exclusive.
    #                       Byte-unchanged.
    #   * `adopter-label` — the adopter's remapped label (resolve_read); a missing
    #                       one is a genuine missing value, gated exactly as
    #                       greenfield gates a missing kit label. This is the arm
    #                       a configured board used to hide (#742 fixed it only
    #                       for the no-board adopter; the board adopter kept the
    #                       silent miss).
    #   * `board`         — reported as unverified, below.
    #   * `title` / `derived` / `degrade` — nothing kit-side to carry, so no
    #                       presence demand (mirrors the `type` arm's else, and
    #                       DEC-036 D2's degrade).
    for axis, kit_label_glob in (
        ("priority", "`priority:*`"),
        ("workstream", "`workstream:*`"),
    ):
        carried = axis_carriage.carriage(axis, config, substrate_map)
        if carried == "adopter-label":
            # The adopter's own labels are the substrate; require one.
            # Presence-only, mirroring the `type` bound arm (no multiplicity
            # check there either — the remap's own shape governs).
            if axis_labels.resolve_read(axis, labels, substrate_map) is None:
                findings.append(
                    Finding(
                        SEVERITY_HARD_REJECT,
                        f"classification.{axis}.missing",
                        f"no {axis} label present — substrate-map.yaml binds "
                        f"`{axis}` to a label remap; one of the adopter's "
                        f"remapped {axis} labels is required (see the "
                        f"`{axis}` binding in project/substrate-map.yaml).",
                    )
                )
        elif carried == "kit-label":
            # Greenfield, no board claiming the axis: the kit's own `<axis>:*`
            # label. Unchanged.
            present = [lbl for lbl in labels if axis_labels.is_axis_label(lbl, axis)]
            if len(present) == 0:
                findings.append(
                    Finding(
                        SEVERITY_HARD_REJECT,
                        f"classification.{axis}.missing",
                        f"no {kit_label_glob} label present (required in "
                        "label-fallback mode per classification.yaml).",
                    )
                )
            elif len(present) > 1:
                findings.append(
                    Finding(
                        SEVERITY_HARD_REJECT,
                        f"classification.{axis}.multiple",
                        f"multiple {kit_label_glob} labels: {', '.join(present)}",
                    )
                )
        elif carried == "board":
            # UNVERIFIED is not MISSING, and it is not satisfied either — the
            # same distinction `board_membership.unverified` draws below, and
            # its precedent for both the wording and the severity.
            #
            # This gate deliberately does NOT read the board field. The board
            # value read, and the rule that an unreadable board raises, are the
            # board read-path contract's to settle. That read is specified but
            # not yet built here, so the abstention is deliberate and stays
            # until it is — a later change wires it, and this comment goes with
            # it rather than the abstention quietly outliving its reason. So the
            # honest report is the one this gate can stand behind without a
            # network call: the axis is SERVED (a board field carries it), no
            # label is demanded — and this gate did not check the value.
            #
            # Reported at `warning`, the severity DEC-019's `board_membership`
            # drift knob already resolves to for its own `.unverified` finding.
            # The constant is used directly rather than borrowed from that knob:
            # membership ("is this issue ON a board") is a different question
            # from carriage, and keying a classification finding on the
            # membership field's severity would tie two unrelated rules
            # together. No new severity token is introduced.
            findings.append(
                Finding(
                    SEVERITY_WARNING,
                    f"classification.{axis}.unverified",
                    f"{axis} is carried "
                    f"{axis_carriage.describe(axis, config, substrate_map)}, so "
                    f"no {kit_label_glob} label is required — and this gate does "
                    f"NOT read the board, so the value is UNVERIFIED here. This "
                    f"is NOT a report that the value is missing.",
                )
            )
        # else: `title` / `derived` / `degrade` — no presence demand.

    # Mandatory assignment (per DEC-019 / mandatory-issue-state.yaml).
    state_fields = (mandatory_state or {}).get("required_fields") or {}
    if not assignees:
        assignee_field = state_fields.get("assignee") or {}
        sev = (
            _severity_from_token(assignee_field.get("drift_severity"))
            if assignee_field
            else SEVERITY_WARNING
        )
        findings.append(
            Finding(
                sev,
                "assignment.missing",
                "no assignee. Mandatory per DEC-019 (mandatory-issue-state.yaml).",
            )
        )

    # Board membership drift (per DEC-019 / mandatory-issue-state.yaml).
    # Only fires for board-substrate adopters, and only where the caller gives
    # `membership`, the reader of the issue's card on the configured board.
    #
    # This is the file's ONE read of the board flag, and it must stay a flag
    # read: MEMBERSHIP ("is this issue ON the configured board") is a different
    # question from CARRIAGE ("which substrate holds this axis's value"). Routing
    # it through `axis_carriage` would silently drop DEC-019's requirement for any
    # board adopter who wrote a single label binding — see the carriage accessor's
    # own "What this module does NOT decide".
    #
    # A state issue holds no work and takes no card, so its place on the board is
    # no rule of its ([project-management:DEC-058-state-issues] point 3): the check
    # leaves it out, reading nothing.
    has_board = bool(config.get("has_projects_v2_board", False))
    if (
        has_board
        and state_fields.get("board_membership")
        and membership is not None
        and not is_state_issue(body)
    ):
        board_field = state_fields["board_membership"]
        sev = _severity_from_token(board_field.get("drift_severity"))
        card = membership(config, issue)
        if card.ok and card.item_id is None:
            findings.append(
                Finding(
                    sev,
                    "board_membership.missing",
                    "issue is not on the configured Projects v2 board. Mandatory per DEC-019."
                    + _card_remedy(issue, config, substrate_map),
                )
            )
        elif not card.ok:
            # UNVERIFIED is not MISSING, and it is not satisfied either (#740):
            # the board did not answer, so nothing is known of the issue's card
            # ([pkit:ADR-096] point 5). Reported at DEC-019's OWN
            # `drift_severity`, wherever the check runs: a fault of the check's
            # credential is none of the issue's, so it takes neither the reject
            # DEC-019 gives an issue off the board at filing nor the broken
            # tool's code. Sending an adopter to "add this issue to the board"
            # when it may already be on it is the wrong diagnosis.
            findings.append(
                Finding(
                    sev,
                    "board_membership.unverified",
                    "could not determine Projects v2 board membership: "
                    f"{card.error or 'the board did not answer'}. Membership is "
                    "mandatory per DEC-019; this is NOT a report that the issue "
                    "is off the board.",
                )
            )

    # Per-type required body sections, read by the reader create-issue and
    # edit-issue share (DEC-010).
    if structural_type is not None:
        for sev, label, detail in body_rules.required_sections(body, structural_type, body_format):
            findings.append(Finding(sev, label, detail))

        # DEC-013 marker form (#763 AC3). When the first content line *attempts*
        # an integration marker (`Integration:` key) but does not match the valid
        # `integration/<slug>` form, flag it precisely here. Otherwise the malformed
        # line falls through to the parent-ref check below and produces a misleading
        # `body.parent-ref` message. The marker's shape is owned by body-format.yaml
        # (`integration_marker.pattern`); we surface that pattern in the message.
        # Always hard-reject — the marker is agent-managed and, when present, must
        # be the strict form regardless of hierarchy.
        malformed_marker = infer.malformed_integration_marker(body)
        if malformed_marker is not None:
            marker_pattern = str((body_format.get("integration_marker") or {}).get("pattern") or "")
            findings.append(
                Finding(
                    SEVERITY_HARD_REJECT,
                    "body.integration-marker",
                    f"first body line looks like a DEC-013 integration marker but "
                    f"does not match the required form "
                    f"`Integration: integration/<slug>` (pattern {marker_pattern!r}); "
                    f"got {malformed_marker!r}.",
                )
            )

        # Parent-ref first line.
        type_entry = (issue_types.get("types") or {}).get(structural_type)
        if isinstance(type_entry, dict):
            # A watch issue sits under no parent (DEC-087 point 2), so none is
            # required of it: `_lib/claim_filing` refuses one given.
            parent_ref_optional = (
                bool(type_entry.get("parent_ref_optional", False))
                or build_claims.read(body).is_watch
            )
            parent_ref_form = str(type_entry.get("parent_ref_form", ""))
            # Skip when the marker is malformed — the marker finding above already
            # names the real problem; a parent-ref finding here would be misleading.
            if parent_ref_form and not parent_ref_optional and malformed_marker is None:
                # The first line as every reader of an issue's parent takes it
                # (`body_parent_ref.first_line`): past a leading DEC-013
                # `Integration:` marker, which sits ABOVE the parent-ref (#763).
                # The form check below is this script's own.
                first_line = body_parent_ref.first_line(body)
                # New canonical form: `Milestone: [#<N>](../milestone/<N>)`
                _NEW_MILESTONE_RE = re.compile(r"^Milestone:\s+\[#(\d+)\]\(\.\./milestone/\1\)\s*$")
                # Old (deprecated) form: `Milestone: #<N>` — accepted with
                # a warning during the grace period; suggests upgrading.
                _OLD_MILESTONE_RE = re.compile(r"^Milestone:\s+#\d+\s*$")
                # Plain issue-parent form: `<Label>: #<N>` (EPIC, Feature, etc.)
                _ISSUE_PARENT_RE = re.compile(r"^[A-Za-z]+:\s+#\d+\s*$")

                if _NEW_MILESTONE_RE.match(first_line):
                    # New form — clean pass.
                    pass
                elif _OLD_MILESTONE_RE.match(first_line):
                    # Old plain form — accepted with a deprecation warning.
                    findings.append(
                        Finding(
                            SEVERITY_WARNING,
                            "body.parent-ref.milestone-old-form",
                            "milestone parent-ref uses the old `Milestone: #<N>` "
                            "form; update to "
                            "`Milestone: [#<N>](../milestone/<N>)` so the link "
                            "points to the milestone rather than an issue.",
                        )
                    )
                elif not _ISSUE_PARENT_RE.match(first_line):
                    # Neither milestone form nor a valid issue-parent ref.
                    #
                    # Hierarchy-aware per DEC-036 D4: the body-format.yaml
                    # parent-ref rule is one of the two parent-requiredness rules
                    # advisory relaxes. Under `hierarchy: advisory` (a flat
                    # brownfield tracker that records the parent-ref as plain
                    # body-text, or has none) this degrades to a warning so the
                    # flat adopter is NOT walled at the first transition after
                    # create-issue already let them file parentless. Under
                    # `gated` / greenfield it stays a hard-reject, byte-unchanged.
                    # (Containment is untouched — advisory relaxes requiredness,
                    # never nesting.)
                    if hierarchy == axis_labels.HIERARCHY_ADVISORY:
                        findings.append(
                            Finding(
                                SEVERITY_WARNING,
                                "body.parent-ref",
                                f"first body line does not match the parent-ref "
                                f"form {parent_ref_form!r}; got {first_line!r}. "
                                f"Advisory under hierarchy: advisory — a flat "
                                f"tracker is not required to carry a "
                                f"machine-checkable parent-ref.",
                            )
                        )
                    else:
                        findings.append(
                            Finding(
                                SEVERITY_HARD_REJECT,
                                "body.parent-ref",
                                f"first body line does not match the parent-ref "
                                f"form {parent_ref_form!r}; got {first_line!r}. "
                                f"If your tracker is flat / brownfield, set "
                                f"`hierarchy: advisory` in substrate-map.yaml so "
                                f"parent-refs are recorded but not required.",
                            )
                        )

        # The issue's parent, held to the containment graph (DEC-005) whatever
        # the hierarchy mode, since the graph carries no knob to soften
        # (DEC-036 D4), and not rewritten. The parent judged is the one the
        # containment seam resolves — the native parent wherever one was read,
        # else the one the first line asserts — and both types are told as every
        # check tells them, by `containment_graph.issue_type`: through the
        # substrate map where one is present. Here it agrees with this verb's own
        # reading of the issue's type above; asking it keeps the writers and
        # this report from typing a pair two ways.
        if issue_number is not None:
            child_type = containment_graph.issue_type(
                title,
                issue_types,
                classification=classification,
                substrate_map=substrate_map,
                labels=labels,
            )
            resolution = containment.resolve_parent(
                config,
                issue_number=issue_number,
                structural_type=child_type,
                issue_types=issue_types,
                body=body,
            )
            for severity, label, detail in containment_graph.parent_findings(
                resolution,
                child_type,
                issue_types,
                phase=phase,
                read=lambda number: containment_graph.read_parent(
                    number,
                    config,
                    issue_types,
                    classification=classification,
                    substrate_map=substrate_map,
                ),
            ):
                findings.append(Finding(severity, label, detail))

        # Residual-placeholder detection per DEC-031.
        if capability_root is not None:
            for sev, label, detail in detect_placeholder_residuals(
                body=body,
                structural_type=structural_type,
                body_format=body_format,
                capability_root=capability_root,
                phase=phase,
            ):
                findings.append(Finding(sev, label, detail))

    # The universal body rules the shared reader checks (DEC-010), each at the
    # severity body-format.yaml gives it.
    for sev, label, detail in body_rules.universal(body, body_format):
        findings.append(Finding(sev, label, detail))
    # The use cases a Feature or Task body cites (DEC-054), at the severity the
    # body-format schema gives the rule: those the use-case point does not hold,
    # or that they could not be checked. `use_cases` reads the point, and only
    # for a body that cites; None reads nothing.
    for sev, label, detail in use_case_citations.findings(
        body, structural_type, body_format, use_cases
    ):
        findings.append(Finding(sev, label, detail))
    # The decision ids the body cites that no record holds (DEC-010), or that
    # they could not be checked. `records` asks the backbone, and only for a
    # body that cites one; None asks nothing.
    for sev, label, detail in decision_ids.findings(body, body_format, records):
        findings.append(Finding(sev, label, detail))
    # The hints of a wait in a Task's body that no wait of the Task names
    # (DEC-085 point 7), each a warning. `wait_hints` reads the issue's waits,
    # and only for a Task; None reads nothing.
    if wait_hints is not None and structural_type == "task":
        number = issue.get("number")
        for sev, label, detail in wait_hints(body, number if isinstance(number, int) else None):
            findings.append(Finding(sev, label, detail))

    return findings


#: The hints of a wait in a Task's body, given the body and the issue's number.
WaitHints = Callable[[str, "int | None"], "list[tuple[str, str, str]]"]


def _wait_hints(
    capability_root: Path,
    config: dict,
    issue_types: dict,
    classification: dict | None,
    lookup: decision_ids.Reader,
) -> WaitHints:
    """The reader of the hints of a wait in a Task's body (``_lib/wait_filing``), with
    the key of waits as the copy at hand holds it, as an edit reads it."""

    def read(body: str, number: int | None) -> list[tuple[str, str, str]]:
        substrate_map = axis_labels.load_substrate_map(capability_root)
        selection = axis_labels.waits_selection(substrate_map)
        reader = waits.Reader(
            config,
            selection=selection,
            issue_types=issue_types,
            classification=classification,
            substrate_map=substrate_map,
        )
        writer = wait_writes.Writer(
            config,
            reader=reader,
            selection=selection,
            key_on=waits_key.read(capability_root).on,
            issue_types=issue_types,
            capability_root=capability_root,
        )
        given = wait_filing.Body(body=body, before=None, issue=number, task=True)
        records = wait_filing.record_states(repo_root(capability_root), issue=number, lookup=lookup)
        return wait_filing.hints(given, writer=writer, reader=reader, records=records)

    return read


def _expected_type_prefixes(
    issue_types: dict,
    substrate_map: axis_labels.SubstrateMap | None = None,
    classification: dict | None = None,
) -> list[str]:
    """The bracketed type prefixes a title is expected to carry, for the error text.

    Greenfield ⇒ the kit's own rendered structural prefixes, followed by the
    kind-driven Task prefixes from ``classification`` (``title_prefix_by_value``)
    when one is supplied; a ``title-prefix``-bound ``type`` ⇒ the adopter's
    declared prefixes (already bracketed, e.g. ``[Task]``). Kept in step with
    :func:`infer_structural_type` (called with the same arguments) so the
    ``title.format`` message names the SAME vocabulary the inference actually
    validated against.
    """
    if substrate_map is not None:
        remap = axis_labels.axis_title_prefix_remap("type", substrate_map)
        if remap is not None:
            return sorted(remap.values())
    prefixes: list[str] = []
    for entry in (issue_types.get("types") or {}).values():
        if not isinstance(entry, dict):
            continue
        prefix = entry.get("title_prefix", "")
        case = entry.get("title_case", "title")
        rendered = str(prefix).upper() if case == "upper" else str(prefix)
        if rendered:
            prefixes.append(f"[{rendered}]")
    for kind_prefix in classification_rules.title_prefix_by_value(classification or {}).values():
        bracketed = f"[{kind_prefix}]"
        if isinstance(kind_prefix, str) and kind_prefix and bracketed not in prefixes:
            prefixes.append(bracketed)
    return prefixes


def _severity_from_token(token: Any) -> str:
    """Parse a `[validation-severity:<sev>]` token to a string severity."""
    if not isinstance(token, str):
        return SEVERITY_WARNING
    m = re.match(r"\[validation-severity:([a-z-]+)\]", token)
    if not m:
        return SEVERITY_WARNING
    return m.group(1)


# ---- I/O helpers ----------------------------------------------------


def _read_yaml(path: Path, yaml_loader: YAML) -> dict:
    if not path.is_file():
        return {}
    try:
        data = yaml_loader.load(path.read_text(encoding="utf-8"))
    except (OSError, YAMLError):
        return {}
    return data if isinstance(data, dict) else {}


def _read_members(capability_root: Path, yaml_loader: YAML) -> list[dict]:
    data = _read_yaml(capability_root / "project" / "members.yaml", yaml_loader)
    members = data.get("members") or []
    return members if isinstance(members, list) else []


def _gh_get_issue(issue_number: int, config: dict) -> dict | None:
    """Fetch issue title/body/labels/assignees via `gh issue view`, with the
    issue's node id and url, by which its card on the board is read
    (:func:`_read_membership`), and its number and state, by which a missing
    card's finding names the sync (:func:`_card_remedy`). The issue's own list
    of cards is not asked: it names no board, so it cannot tell the configured
    board from another, and its empty answer cannot tell no card from none
    visible ([pkit:ADR-096] point 5)."""
    return gh_get_issue(
        issue_number,
        config,
        fields="id,number,url,state,title,body,labels,assignees",
    )


def _read_membership(config: dict, issue: dict) -> board_fields.ItemLookup:
    """The issue's card on the configured board, read through the board read
    seam ([pkit:ADR-096] point 5): an archived card counts, and the absence of
    one counts only where the request shows the board answered. The board is
    read under its owner (`board_fields.board_owner`): `gh.default_owner`, else
    the repository's, which the issue's url names."""
    node = issue.get("id")
    if not isinstance(node, str) or not node:
        return board_fields.ItemLookup(
            ok=False, error="the issue's read carried no node id, so its card was not looked up"
        )
    url = issue.get("url")
    owner = board_fields.board_owner(
        config, repository_owner=board_fields.url_owner(url if isinstance(url, str) else None)
    )
    return board_fields.resolve_item_id(config, issue_node_id=node, owner=owner)


def _card_remedy(issue: dict, config: dict, substrate_map: axis_labels.SubstrateMap | None) -> str:
    """What gives the issue its missing card, as a sentence the finding ends on:
    the sync, run for the issue ([project-management:DEC-072-sync-gives-missing-cards]
    point 4). Empty unless the issue's read shows it open, since the sync gives a
    closed issue no card, and where the read carries no number."""
    if str(issue.get("state") or "").upper() != "OPEN":
        return ""
    number = issue.get("number")
    if not isinstance(number, int):
        return ""
    holds = board_status.role(config, substrate_map) == "source"
    return f" {missing_card.remedy(number, board_holds_state=holds)}."


def _print_findings(issue_number: int, issue: dict, findings: list[Finding]) -> None:
    title = issue.get("title", "")
    print(f"validating issue #{issue_number}: {title}")
    print()
    if not findings:
        print("[ok] no findings.")
        return
    by_severity: dict[str, list[Finding]] = {}
    for f in findings:
        by_severity.setdefault(f.severity, []).append(f)
    for sev in (SEVERITY_HARD_REJECT, SEVERITY_BYPASSABLE, SEVERITY_WARNING):
        group = by_severity.get(sev, [])
        if not group:
            continue
        print(f"[{sev}]")
        for f in group:
            print(f"  - {f.label}: {f.detail}")
        print()
    n_blocking = len(by_severity.get(SEVERITY_HARD_REJECT, [])) + len(
        by_severity.get(SEVERITY_BYPASSABLE, [])
    )
    n_warn = len(by_severity.get(SEVERITY_WARNING, []))
    print(f"summary: {n_blocking} blocking, {n_warn} warning(s).")


if __name__ == "__main__":
    sys.exit(main())
