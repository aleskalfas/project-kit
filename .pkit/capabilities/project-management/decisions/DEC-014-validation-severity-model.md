---
id: DEC-014
title: Validation severity model — hard reject, bypassable with audit, warning
status: accepted
date: 2026-05-21
author: Ales Kalfas
source:
  upstream: pm-workflow
  upstream_id: MET-013
  commit: 9d1f0237f5d5778ed9811c72f22ae8268e5faff3
  captured_at: 2026-05-21
---

> **Partially superseded by [project-management:DEC-078-one-actor-per-act].** Under every credential, a bypass's audit comment names no authoriser beside the account that posts it, by name or by email, and the template's line reads `Bypassed: <reason>`. Overturned: the audit-comment template's `by <name> <<email>>`, in "`bypassable-with-audit`" and in the Implications' bullet that names the template the canonical form. The rest stands.

## Context

The other DECs in this capability name *what* the project-manager checks at filing, editing, opening PRs, merging, and closing. They don't fix *how strictly* the agent enforces each rule. A uniform "reject anything wrong" policy is too coarse — it gets in the way of legitimate exceptions. A uniform "warn but proceed" policy is too soft — convention-only rules drift in practice.

The capability needs a small, explicit severity vocabulary so each validation rule can be tagged with the response it deserves, and so the project-manager's behaviour is predictable to humans.

## Decision

Three severity classes, encoded in [`schemas/validation-severity.yaml`](../schemas/validation-severity.yaml)'s `severities` mapping. Other schemas typed-token reference them as `[validation-severity:<id>]` per COR-019.

### `hard-reject`

The project-manager refuses the operation. No *in-band, reason-based* `--bypass` path; the operation does not proceed on its own.

An operator who must proceed despite the finding has a *separate, out-of-band* override, `--force`: blunt, boolean, and audited where the substrate can carry the audit. It is *distinct* from the `--bypass` mechanism this record withholds from hard-rejects. The schema entry records it as `force_overridable: true`, beside `bypassable: false`, so an agent dispatching on the severity token sees that an override exists (refinement per [project-management:DEC-046-override-flag-convention]).

Used for rules where allowing through would corrupt downstream logic. Examples in the schema's entry:

- Title doesn't start with `[Type]` (per [project-management:DEC-011-title-formats]).
- PR body has no `Closes #N` (per [project-management:DEC-013-branch-and-pr-conventions]).
- Closing an issue with unticked checkboxes (per [project-management:DEC-007-checkbox-validation] — *the* hard stop).
- Filing a Feature inside a Feature (containment violation per [project-management:DEC-005-linking-and-containment]).
- Issue body missing required sections per its type (per [project-management:DEC-010-issue-body-minimum-structure]).
- New Milestone filing has no `Close trigger:` line (per [project-management:DEC-016-time-bound-containers]).

### `bypassable-with-audit`

The project-manager refuses by default; user may override with an explicit reason. The agent passes the reason through the bypass flag of the capability's command that makes the change the rule governs ([project-management:DEC-046-override-flag-convention] point 1), or, for an operation none of its commands runs, records it with `record-bypass` before running it. **Before** the change, the comment's one writer posts it on the affected issue or PR in the audit comment's form, its text built by the comment composer; the agent posts none itself (refinement per [project-management:DEC-103-comments-read-alike] point 5):

```
Bypassed by <name> <<email>>: <reason>
```

The mutation then proceeds. The comment preserves the why even if subsequent steps fail.

Override syntax: `--bypass "<reason>"` (or the configured equivalent), with a non-empty reason required. A bypass may last for a time its audit names, where a record decides so, as the idle gate's does (refinement per [project-management:DEC-094-idle-changes-gate-new-work]).

Examples encoded in the schema's entry:

- Merging without an `APPROVED` review or `Approved` comment (per [project-management:DEC-006-state-machine-and-cascade]).
- Force-pushing a feature branch after a review has landed (per [project-management:DEC-013-branch-and-pr-conventions]).
- Opening a PR targeting `main` while the closing issue carries an `Integration:` marker (per [project-management:DEC-013-branch-and-pr-conventions]).
- Promoting Todo → Backlog on verbal authorisation without the user touching the Milestone field directly.

### `warning`

The project-manager proceeds but emits a one-line warning the user can react to. No audit comment required.

Examples:

- Task title shorter than ~30 chars after its kind-driven prefix (per [project-management:DEC-011-title-formats]).
- Multi-issue PR with mixed `type:*` labels — agent picks dominant and warns (per [project-management:DEC-013-branch-and-pr-conventions]).
- Existing Milestone read without a `Close trigger:` marker — infer and prompt to write one (per [project-management:DEC-016-time-bound-containers]).
- Code-path / doc-path mapping mismatch in a PR (per [project-management:DEC-015-doc-update-obligations]).

### Agent general behaviour

- **Validation runs on every interaction** — filing, editing, opening PR, merging, closing. Not a one-shot at filing time.
- **Hard rejects abort early.** The agent never partially executes a multi-step operation that fails validation. No half-filed issues.
- **Bypasses post their audit comment *before* the mutation runs**, so the trail survives even if the mutation fails later.
- **Warnings are non-fatal.** The agent emits the warning, completes the operation, and moves on. Warnings aggregate in the agent's status line; the user can review at any time.

## Rationale

Three classes is the smallest vocabulary that distinguishes "must not happen" (hard reject), "may happen with explicit justification" (bypassable), and "should be flagged but isn't worth blocking" (warning). Two classes would force soft conventions to choose between always-blocking and never-enforced; four or more is overhead without proportionate clarity.

Bypassable rules need the audit comment posted *before* the mutation to survive partial failure. If a mutation fails after the comment is posted, the audit trail still records intent. If the comment posts but the mutation fails, the user can re-attempt without re-posting.

Hard rejects protect the methodology's invariants — things downstream logic depends on. Bypassable gates protect the methodology's discipline — things humans should pause for but sometimes have legitimate reason to skip. Warnings flag what looks unusual without blocking work.

### Alternatives considered

- **Two classes (hard / soft).** Rejected — forces every gate to choose between blocking and ignorable; loses the "bypass with audit trail" middle ground that's actually the right answer for many gates.
- **Four classes (hard / blocking-but-bypassable / soft-but-required / advisory).** Rejected — overhead without clear behavioural distinctions; collapses to three in practice.
- **No severity model (case-by-case).** Rejected — produces inconsistent agent behaviour across deployments; humans can't predict whether a given rule blocks.

## Implications

- Every validation rule in this capability is tagged with one of the three severity tokens in its schema entry. The project-manager dispatches on the token at validation time without per-rule logic.
- The schema's `severity_ref` `$def` (a narrowed cross-schema reference token per COR-019) is referenced from every consuming schema's validations field, so the wiring is machine-checkable.
- The bypass flags of [project-management:DEC-046-override-flag-convention] point 1, `--bypass --bypass-reason "<reason>"` and `--bypass-<gate> "<reason>"`, are the uniform override of a `bypassable-with-audit` gate across the project-manager's surface, beside the out-of-band `--force` of a `hard-reject`, and `record-bypass` records the bypass of an operation no command runs; the bypass line the registry of machine-read notes holds is the canonical form posted before any bypassable change (refinement per [project-management:DEC-103-comments-read-alike] point 5).
- The agent's status line aggregates warnings the user can review at any time without blocking the current operation.
- Future validation rules added to this capability inherit this severity vocabulary — there's no path for new severities outside these three without revising this DEC and the corresponding schema.
- The override-flag convention — which of `--bypass[-<gate>]` (over a `bypassable-with-audit` gate) versus `--force` (over a `hard-reject` finding or a hard script precondition) a command exposes — is fixed by [project-management:DEC-046-override-flag-convention]. That record's points 2 and 4 hold the out-of-band `--force` override of a `hard-reject` (`force_overridable: true` in the schema).
