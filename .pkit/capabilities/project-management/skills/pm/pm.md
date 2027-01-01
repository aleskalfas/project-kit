---
name: pm
description: Work with the project-management capability — file a new issue against the methodology's body shape, validate an existing issue body, transition an issue through the lifecycle state machine, or take a seat of the project's topology and run its role's loop. Composite skill per COR-020; dispatches to per-operation sub-procedures.
composes:
  - create-issue.md
  - validate-body.md
  - transition-state.md
  - batch-plan.md
  - fix-drift.md
  - work-loop.md
gates:
  - COR-008
  - COR-017
  - COR-018
  - COR-019
  - COR-020
reads:
  records:
    - COR-016
    - COR-021
    - COR-064
    - COR-066
    - COR-072
    - COR-076
  paths:
    - .pkit/capabilities/project-management/README.md
    - .pkit/capabilities/project-management/schemas/issue-types.yaml
    - .pkit/capabilities/project-management/schemas/workflow.yaml
    - .pkit/capabilities/project-management/schemas/body-format.yaml
    - .pkit/capabilities/project-management/schemas/titles.yaml
    - .pkit/capabilities/project-management/schemas/classification.yaml
    - .pkit/capabilities/project-management/schemas/git-conventions.yaml
    - .pkit/capabilities/project-management/schemas/validation-severity.yaml
    - .pkit/capabilities/project-management/schemas/time-containers.yaml
    - .pkit/capabilities/project-management/scripts/pre-check.py
    - .pkit/capabilities/project-management/scripts/bootstrap.py
    - .pkit/capabilities/project-management/scripts/migrate.py
    - .pkit/capabilities/project-management/scripts/move-issue.py
    - .pkit/capabilities/project-management/skills/pm/create-issue.md
    - .pkit/capabilities/project-management/skills/pm/validate-body.md
    - .pkit/capabilities/project-management/skills/pm/transition-state.md
    - .pkit/capabilities/project-management/skills/pm/batch-plan.md
    - .pkit/capabilities/project-management/skills/pm/fix-drift.md
    - .pkit/capabilities/project-management/skills/pm/work-loop.md
    - .pkit/capabilities/project-management/agents/project-manager/storyboard.md
    - .pkit/capabilities/project-management/project/workstreams.yaml
---

# Working with the project-management capability

This is the **project-management capability** engine skill. It composes the three operations the project-manager (and any human operator invoking the skill directly) runs against the methodology — filing, validating, and transitioning issues — all of them reading the same eight schemas at runtime and tagging every check with the severity vocabulary from the validation-severity schema.

## Acceptance gate

The records in `gates:` must be `accepted`:

- **COR-008** — git workflow conventions. The capability's branch and PR conventions inherit the conventional-commits + one-logical-unit-per-commit rules from this record.
- **COR-017** — capability pattern. This skill operates inside an installed capability per the kit's pattern.
- **COR-018** — capabilities adopt the schemas mechanism. This skill reads the capability's eight schemas at runtime; the mechanism is the substrate.
- **COR-019** — schema reference form. Cross-schema typed-token references in schema content (e.g., severity tokens, issue-type tokens) are resolved per this convention.
- **COR-020** — composite-skill folder form. This skill itself follows the convention.

Halt if any is `proposed` or `superseded`.

## Step 0 — run pre-check before any operation

Before dispatching to any of the three operations below, **invoke the capability's pre-check script** and refuse to proceed on any failure. Per [project-management:DEC-017-prerequisites-bootstrap-migrate-discipline], pre-check is the **hard gate**: a missing prerequisite stops the operation cleanly, with a remediation hint, rather than failing mid-mutation with a confusing partial state.

```
.pkit/capabilities/project-management/scripts/pre-check.py
```

The script is read-only and self-contained (PEP 723; runs via `uv run --script`). Exit code is the contract — zero means no check failed (every check passed, was legitimately skipped, or reported a non-blocking `warn`); non-zero means at least one prerequisite is missing. **The project-manager's behaviour on non-zero exit: refuse the requested operation, surface the pre-check's report verbatim to the user, and end.** Don't paraphrase the report; the script's output is already in the right shape.

If pre-check reports missing initial state (no `type:*` labels, no adopter config, etc.), the remediation is to run the **bootstrap** script:

```
.pkit/capabilities/project-management/scripts/bootstrap.py
```

After capability upgrades that ship migration manifests under `migrations/`, the remediation includes **migrate**:

```
.pkit/capabilities/project-management/scripts/migrate.py
```

The install's bootstrap also asks the person, at a terminal, whether to turn the checks of waits on ([project-management:DEC-085-issue-waits] point 11). Run by the project-manager, with no terminal, it asks nothing and writes nothing, and says so: surface that line to the person, and pass `--waits-checks` or `--no-waits-checks` only on their own word.

Bootstrap is additive and idempotent; migrate is destructive on per-change confirmation. Both are programmatic — the project-manager **does not perform their work itself**, it invokes the script and surfaces the output. See [project-management:DEC-017-prerequisites-bootstrap-migrate-discipline] for the full discipline.

## Pick the operation

The three operations don't overlap — they answer different questions. Pick by intent:

| Operation | When to use it | Sub-procedure |
|---|---|---|
| **Create a new issue** | A new EPIC, Feature, Umbrella, Task, or Milestone needs to be filed. Stamps the title, the body skeleton per the type's required sections, the classification axes, and the native sub-issue parent link. | create-issue |
| **Validate an existing issue body** | An existing issue's body is being edited, or the project-manager is checking an inherited issue at first interaction. Walks every body rule the methodology mandates and surfaces issues by severity. Used as a pre-check before any transition. | validate-body |
| **Transition an issue's state** | Move an issue forward (Todo → Backlog → In Progress → Review) or close it (Review → Done via PR merge; any-state → Done via won't-do; cascade-eligibility close for parents). Runs the cascade after every state change. It starts work on a Task, or on several at once, each in a worktree of its own. Its review step requests the reviewer verdicts on the PR of an issue in Review. | transition-state |
| **Run the fixers after a merge** | A pull request merged into the default branch: show the person what it left out of date and the command that starts the granted fixers at their terminal, bring the fixers' proposals to the person in one batch, record what the person refuses or answers, and apply what they accept through an ordinary pull request ([project-management:DEC-056-drift-fixers]). Also when the person asks what the fixers proposed. | fix-drift |
| **Take a seat and run its role** | At the start of each session: take a seat of the project's topology where the session was started for one, and while the clone holds one, run its role's loop. A planner slices and files work with no owner, through batch-plan. A worker takes the next ready Task, builds it in its clone and opens its pull request ([project-management:DEC-059-topology-of-seats]). Also, with a seat or without one, before the session's first subagent: how many runs it may keep going at once ([project-management:DEC-082-pace-of-subagents]). | work-loop |

The project-manager typically invokes them in sequence: create-issue (file) → validate-body (after any edit) → transition-state (advance/close). A project-manager session first runs work-loop's first step, and a session that holds a seat then runs its role's loop, which composes the others. After each merge into the default branch, it runs fix-drift in the same session. For one-off operator use, pick the single relevant one. After picking, open the matching sub-procedure file in this folder and follow its walkthrough.

## Shared framing (applies to all three operations)

### The schemas are the source of truth

Every operation in this family reads the capability's eight schemas:

- `.pkit/capabilities/project-management/schemas/issue-types.yaml` — issue-type vocabulary, containment graph, parent-ref forms.
- `.pkit/capabilities/project-management/schemas/workflow.yaml` — state machine, transitions, cascade rules, closure triggers.
- `.pkit/capabilities/project-management/schemas/body-format.yaml` — per-type required sections, universal rules, checkbox semantics, integration marker, sub-task promotion.
- `.pkit/capabilities/project-management/schemas/titles.yaml` — title regexes per surface (issue per type, milestone, PR).
- `.pkit/capabilities/project-management/schemas/classification.yaml` — Type / Priority / Workstream axes plus the PR-type mapping.
- `.pkit/capabilities/project-management/schemas/git-conventions.yaml` — branch name, PR body, merge mechanics, force-push policy, integration branches.
- `.pkit/capabilities/project-management/schemas/validation-severity.yaml` — three-class severity vocabulary every other schema's validations tag against.
- `.pkit/capabilities/project-management/schemas/time-containers.yaml` — Milestone + Iteration, close-trigger marker, rollforward cascade.

The schemas are the source of truth. Don't paraphrase rules from prose; read them from the YAML and dispatch on the structured fields. When a schema field carries a typed token of the form `[<namespace>:<id>]`, resolve it against the target schema before acting.

### Severity dispatch

Every validation in every operation is tagged with a severity token read from the relevant schema entry. Three classes exist, defined by the validation-severity schema:

- **`hard-reject`** — refuse the operation; surface the failed rule and the failing input; end. No `--bypass` form.
- **`bypassable-with-audit`** — refuse by default. Where a command checks the rule, pass the person's reason to that command's bypass flag ([project-management:DEC-046-override-flag-convention] point 1), such as `open-pr --bypass "<reason>"`, `create-issue --bypass "<reason>"`, `edit-issue --bypass "<reason>"` or `edit-issue --bypass-marker "<reason>"`: the command posts the audit comment **before** the mutation, save `create-issue`, which posts it on the new issue as its first write after filing, so post none yourself ([project-management:DEC-103-comments-read-alike] point 5). Only for a rule no command checks yet, and no git operation's rule (below), post the audit comment template from the validation-severity schema on the affected issue or PR (filled with the reason) before the mutation runs, then run the mutation. The comment names no authoriser beside the account that posts it, and no email ([project-management:DEC-078-one-actor-per-act] point 2).
  - **A git operation no command runs.** No command runs a force-push or `git commit --no-verify`, so none checks their rules in the git-conventions schema. Before you force-push a feature branch after a person's review, or commit with `--no-verify` on the person's authorisation, run `pkit pm record-bypass <N> --rule <name> --reason "<reason>" --yes` on the issue or pull request, naming the rule by its `name` in the schema's `force-push` entry. It posts the audit comment; build none yourself. Run the git operation only once it exits 0, and never where it refuses or cannot post.
- **`warning`** — emit the one-line warning, complete the operation, move on.

Operations never aggregate severities silently — every triggered rule produces its own response. Hard rejects abort early; bypassable rules wait for the user; warnings emit but proceed.

### Reading the upstream lineage

Every schema entry's `source:` block points at the upstream MET (in pm-workflow) it distills from. When the engine surfaces a rule violation, the message cites the local capability DEC rather than the upstream MET — the operator reading the message sees the capability's view, not the pm-workflow view. The lineage stays auditable but isn't the primary surface.

### Adopter-side configuration the agent expects

Some axes carry project-specific values. The project-manager expects the following configuration in the adopter's project namespace (location depends on the harness — typically a project-side YAML the adopter fills in on first run):

- The list of allowed workstream values.
- The Priority default (defaults to Medium; only override if the project's policy differs).
- The default branch (defaults to `main`).
- Optional: code-path → doc-path mappings for the doc-impact convention.
- Optional: pre-close triage lead-time in days (defaults to 3).

When this config is missing on first interaction, the agent prompts the user to fill it in rather than guessing.

### A comment that reports the person's decision

Every clone posts under the same account, so a comment's author does not show which session wrote it. `comment-issue` and `comment-pr` end each comment with a line that names the clone's seat and instance, or says that the clone holds no seat. That line names only the session that posts, and the person may have given the decision in another. So where a comment reports a decision of the person's, name where the person gave it:

- **In a seat's session:** name the seat, such as "the person decided this in the session of seat `planner`". Name it even where the comment's own line names that seat
- **In a session that holds no seat:** say so, and name what tells the session apart, such as its clone's folder

### Citation form in error messages

When surfacing a rule's source, cite the local capability DEC by stem (the `[project-management:DEC-NNN-slug]` form) and the schema entry by file + JSON-pointer path. The DEC gives the *why*; the schema pointer gives the *what*. Together they make the rejection auditable without forcing the operator to chase the rule across multiple files. See the per-operation sub-procedures for exact error-message templates.

## Conventions adopted from elsewhere

- **Conventional commits + one logical unit per commit** (per COR-008) — applies to the kit-level commits that author or evolve this capability; also applies to PR squash-merge subjects per the capability's own git-conventions schema, which is the project-management-specific instance of the same discipline.
- **Capability decision citations** use the form `[project-management:DEC-NNN-slug]` per COR-017.
- **Cross-schema references** use the typed-token form `[<namespace>:<id>]` per COR-019; the validator resolves them automatically.
- **Composite skill layout** (this folder, with dispatcher + sub-procedures) per COR-020. The dispatcher carries the shared framing; sub-procedures carry the per-operation walkthrough.

## Skill-thinning status — DEC-020 rollout

[project-management:DEC-020-methodology-as-executable-commands] specifies a shift from skill-prose-the-LLM-interprets to deterministic verb-subject scripts under `scripts/`. The thinning lands incrementally as each script ships:

| Sub-procedure | Status | Backing script |
|---|---|---|
| [create-issue](create-issue.md) | Thinned (v0.3.x) | `scripts/create-issue.py` |
| [validate-body](validate-body.md) | Thinned (v0.3.x) | `scripts/validate-issue.py` |
| [transition-state](transition-state.md) | v0.2.0 prose (script lands at v0.4.0) | `scripts/move-issue.py` (pending) |

For thinned sub-procedures, the file is an intent-to-command router: it recognises the user's intent in plain language, picks the right `pkit project-management <verb> <subject>` invocation, and surfaces the script's output verbatim. The methodology rules live in the schemas + the deterministic scripts; the sub-procedure's prose no longer carries them.

For sub-procedures whose backing script hasn't shipped yet, the v0.2.0 walkthrough stays authoritative. Each sub-procedure carries its own "implementation status" note so the reader knows which mode it's in.
