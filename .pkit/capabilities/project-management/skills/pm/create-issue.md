# pm create-issue — file a new EPIC, Feature, Umbrella, or Task

Sub-procedure of the pm composite skill (`pm.md` in this folder). Per [project-management:DEC-020-methodology-as-executable-commands], this sub-procedure has thinned to an intent-to-command router: methodology rules live in the schemas + the deterministic `create-issue.py` script; this file maps user intent to a script invocation and surfaces the result.

## When to use this operation

- The user wants to file a new EPIC, Feature, Umbrella, or Task.
- A markdown sub-task in a Task body needs **promotion** to a standalone Task — sub-task promotion is a `create-issue` invocation with the new Task's parent set to the *original Task's parent* (per [project-management:DEC-005-linking-and-containment] and `body-format.yaml`'s `sub_task_promotion` block).

Filing a sub-task (markdown checkbox in a Task body) is *not* this operation — it's an edit to the parent Task's body, validated via [validate-body](validate-body.md).

## What the script enforces

The deterministic enforcement lives in `scripts/create-issue.py`. It reads `issue-types.yaml`, `titles.yaml`, `body-format.yaml`'s template, `classification.yaml`, and the adopter's `project/config.yaml` at every invocation; rule changes propagate automatically without skill edits.

Behaviour summary (the script is the source of truth — read it for the exact contract):

- **Membership gate** (per [project-management:DEC-021-team-membership-gate]) — closed mode refuses non-members with the standard refusal template; the user fixes by getting added via `add-member` before the operation will proceed.
- **Title composition** — prepends the type's `title_prefix` (EPIC for epic, Feature/Umbrella/Task for the others) and runs every check `titles.yaml` declares for the type before any `gh` call: the pattern and the wording rules. A refusal (a Conventional Commits prefix after the bracket) stops filing; a warning (a lowercase `scope:` token after the bracket; a Task title under 30 characters after its prefix — EPIC, Feature and Umbrella titles have no length floor) is shown and filing goes on. Write the title in the type's house style from `titles.yaml`'s `description` and `examples_good`: an EPIC, Feature or Umbrella names a territory; a Task says what is true once the work is done, or the work in the imperative for a decision, a document or an exploration.
- **Body composition** — reads `templates/<Prefix>.md`, strips frontmatter, substitutes the parent-ref line when `--parent` is provided.
- **Body check** (per [project-management:DEC-010-issue-body-minimum-structure]) — checks the body, from `--body-file` or the template, against `body-format.yaml` before any `gh` call, `--dry-run` included. A missing required section or a heading of the first level refuses, naming what is wrong. A `file:line` reference, a `## Implementation` / `## How` section, or a decision id that no record holds (read through `pkit refs lookup`) is a warning, and filing goes on. Cite only a decision whose record exists, and describe one not yet written without an id.
- **Classification labels** — resolves each axis's SUBSTRATE first, then labels only the axes a label carries (per [project-management:DEC-051-axis-carriage-activation]): `type:<kind>` always, plus `priority` / `workstream` when greenfield or when `substrate-map.yaml` binds them to your own labels. An axis your map binds to the board (or a configured board on an axis your map is silent about) is written as a board field by the `after_create_issue` hook, not as a label.
- **Mandatory assignment** (per [project-management:DEC-019-mandatory-issue-state]) — defaults the assignee to the filer: the user's account the credential acts as, or, under a credential that names no user's account, such as an App installation's token, the person `PM_INVOKER_LOGIN` names, the person the agent works for ([project-management:DEC-076-app-credentials] point 3). Where neither names a person, the filing refuses unless `--assignee=<login>` names one; `--assignee` overrides in every case.
- **Auto-add to board** (per DEC-019) — for board-substrate adopters, the script reads the board before it files anything, `--dry-run` included, and files nothing where the board does not answer (exit 3) or, where the board carries the state, has no Status option for the issue's first state (exit 1). The new issue is added to the configured Projects v2 board as the final filing step, and the add counts only where the board answers with the issue's card.
- **`--board` is refused unless it names the configured board** (per [project-management:DEC-071-filing-only-configured-board]) — every issue belongs on the configured board, which every command reads and writes. So the script refuses, with exit 2, a `--board` naming another board, a number below 1, or any board in a project that configures none, before anything is written or asked and before the board is read, `--dry-run` included. Leave `--board` out: without it, the issue goes onto the configured board where one is configured. Where the issue belongs on another board too, file it, then add a card there with the host's own command, as the refusal says.
- **Waits** (per [project-management:DEC-085-issue-waits]) — each `--waits-on N`, repeatable, is checked before anything is filed: a wait on the new issue's own ancestor, or on what names no issue of this repository, refuses the filing with exit 2 and says why. The script writes each wait in the form the project selects, after filing, through the one waits writer; a wait it could not write exits 5 and names `pkit pm edit-issue <N> --add-wait <M>`, which writes it. `--waits-on-nothing` writes the declaration `Blocked by: nothing` in the `## Dependencies` section, for a Task that waits for nothing. A body given whole is filed as given: each typed line in it that the writer would refuse, or that lies in the form the project did not select, is reported, not refused. With the project's waits checks on, a Task filed with neither a wait nor the declaration is refused; with them off it is reported. A hint of a wait that no wait names is reported too, and `validate-issue` reports it as well: words that place the Task after an open issue, or a record it cites that its branch does not hold as accepted, a superseded one among them, save a record the Task's own change carries. Once the checks are on, the waits hold the Task back: `next-task` takes it only when no wait of its own or of an ancestor's is open, `start-work` refuses to start it until then unless `--bypass-waits "<reason>"` posts why, and its change is refused at review and at merge where it rests on another issue's unfinished work that no wait of the Task names.
- **Validation refusals** — a workstream that `project/workstreams.yaml` does not hold as active (the legacy `workstreams:` key of `config.yaml` is read only where that file is absent), parent type not in the issue type's `parent_issue_types`, a title `titles.yaml` refuses, and a non-`feature` `--kind` on an epic/feature/umbrella (the kind/structural hard-reject per [project-management:DEC-011-title-formats] / `classification.yaml`'s `structural_restriction` — an EPIC/Feature/Umbrella always carries kind `feature`) — all surface as structured error messages before `gh` is invoked.

## How to invoke

Dispatch to the script via the kit-level capability-command dispatcher (per [pkit:COR-021]):

```
pkit project-management create-issue \
  --type <epic|feature|umbrella|task> \
  --title "<title text in the type's house style (no [Type] prefix)>" \
  [--kind <feature|bug|docs|test|refactor|maintenance>] \
  [--priority <High|Medium|Low>] \
  [--workstream <slug>] \
  [--parent <issue-number>] \
  [--assignee <github-login>] \
  [--milestone <number>] \
  [--board <the configured board's number>] \
  [--from-report <report-issue-number>] \
  [--waits-on <issue-number> ... | --waits-on-nothing] \
  [--dry-run] [--yes]
```

**`--from-report <N>`** (per [project-management:DEC-048-from-report-auto-link]): when the issue being filed is a fix for feedback/change-request #N, pass this flag — after a successful create the script links the new issue into #N's `## Tracked by` list by invoking the backbone's canonical editor (`pkit report link`). This is the flag the [batch-plan](batch-plan.md) filing loop passes on every issue when the plan originated from a report. The link runs maintainer-side in the report-target repo (the backbone verb enforces that; surface its refusal verbatim). A link failure after a successful create exits 4 with the exact remediation command — the issue is created and never rolled back; surface the warning and the remediation to the user. Where a step the filing requires failed beside the link, the script exits 5 instead, naming each.

Direct-path is equivalent for adopters whose kit predates the dispatcher:

```
.pkit/capabilities/project-management/scripts/create-issue.py --type task --title "Install CLI" --parent 42
```

## Handling the script's output

- **Success** — the script prints the new issue URL on the final line. Surface it verbatim to the user.
- **Refusal** — surface the script's stderr message verbatim. The script writes the structured refusal exactly as DEC-021 prescribes; do not paraphrase.
- **`gh` failure** (exit 3) — surface the stderr (auth, network, repo not found, or a board that did not answer before filing). Nothing is filed. The remediation usually lies outside the methodology (`gh auth refresh`, network connectivity, a credential the board answers).
- **Filed, a later step failed** (exit 5) — the issue IS filed: its card was not added to the board, or, where the board carries the state, its first Status was not written. Surface the issue's URL and the step the script names, and never file the issue again.

## Intent recognition before invocation

Seven judgments belong to the LLM before invoking the script — these are interpretation, not deterministic:

1. **Pick the structural type.** Map the user's natural-language intent to one of `epic|feature|umbrella|task`. Default to Task for code-change intents from Implementer-role callers; default to EPIC or Feature for outcome-shaped intents from PM-role callers (per [project-management:DEC-008-pm-and-implementer-roles]). When ambiguous, ask.
2. **Pick the parent.** From recent context, prior conversation, or by asking. If the type requires a parent (`parent_ref_optional: false` in `issue-types.yaml`) and none is supplied, the script refuses — pre-empt the refusal by asking up front.
3. **Pick the workstream and priority defaults.** Infer the workstream from file paths or topic when possible; ask if ambiguous. Priority defaults to `Medium`; only override on explicit user signal.
4. **Draft the body as a definition, not a history.** When you compose the body — especially via `--body-file`, which bypasses the template's outcome-first `## What` prompt — the body must **define the current desired state**: what the issue *is*, and what's true when it closes. Lead with that; keep rationale minimal and after it; put "how we got here" (splits, renames, prior decisions, the discovery story) in the timeline, comments, or a linked decision — never in the lead. A fresh reader should learn the task from the definition, not reconstruct it from the history. Per [project-management:DEC-010-issue-body-minimum-structure]. (PR bodies are the exception: a PR body legitimately describes *what was done* — the why-and-how of a completed change, per [project-management:DEC-013-branch-and-pr-conventions] — so this "lead with the current state" rule is issue-body-only.)
5. **Scope a follow-up a reviewer produced.** A follow-up gets a Milestone only when it blocks an acceptance criterion of that Milestone's work or is a correctness defect in a check that already enforces something. Otherwise file it without a Milestone — or on the current period of the project's rolling maintenance Milestone, where it keeps one (the standing-theme pattern in [project-management:DEC-016-time-bound-containers]) — and it waits: it is not built in the wave whose review found it.
6. **Order a Task after an open one it shares a file with, or fold it into one** — [batch-plan](batch-plan.md)'s slicing step, by [project-management:DEC-066-fold-tasks-that-share-a-file] points 1 and 4.
   - **Fold it** only into a Task not started, of the same parent, Milestone and priority, and only on the user's approval. Ask before you widen that Task's body, with your estimate that one review can read it and one build finish it. The work takes that Task's classification, Milestone and state, so show where those differ from what filing would give it. A worker may take a Task in Backlog at once, so say so where the work would otherwise wait. On approval, write the body as batch-plan's filing step says, with the work's dependencies, and file nothing.
   - **Otherwise file it** after that Task: pass `--waits-on` with that Task's number, and say in the new Task's `## Dependencies` section that they share a file. File it so too where you cannot ask the user.
7. **Say what a Task waits on.** Pass `--waits-on` for each open issue whose work must land before the Task can start, or `--waits-on-nothing` where none must ([project-management:DEC-085-issue-waits] point 6). A Task waits on the issue whose change proposes a record it rests on that is not accepted yet, and on a Task whose branch its own work will build on. Where words in the body place the Task after an issue, pass that issue as a wait or reword the body, so no hint is left that no wait names. With the checks on, a wait left out is found late: the Task's change is refused at review or at merge until the wait is recorded (points 8 and 9).

Everything else is the script's job — pass the inferred arguments through and surface the result.
