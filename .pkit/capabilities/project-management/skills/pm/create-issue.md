# pm create-issue — file a new EPIC, Feature, Umbrella, or Task

Sub-procedure of the pm composite skill (`pm.md` in this folder). Per [project-management:DEC-020-methodology-as-executable-commands], this sub-procedure has thinned to an intent-to-command router: methodology rules live in the schemas + the deterministic `create-issue.py` script; this file maps user intent to a script invocation and surfaces the result.

## When to use this operation

- The user wants to file a new EPIC, Feature, Umbrella, or Task.
- A markdown sub-task in a Task body needs **promotion** to a standalone Task — sub-task promotion is a `create-issue` invocation with the new Task's parent set to the *original Task's parent* (per [project-management:DEC-005-linking-and-containment] and `body-format.yaml`'s `sub_task_promotion` block).
- A record names **deferred builds**, so each needs an issue that claims it — see "Claiming a record's deferred builds" below.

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
- **Validation refusals** — a workstream that `project/workstreams.yaml` does not hold as active (the legacy `workstreams:` key of `config.yaml` is read only where that file is absent), parent type not in the issue type's `parent_issue_types` (no `--bypass`, no `--force`), a parent number that names a pull request, `--parent` on an EPIC (its container is a milestone — pass `--milestone`), a title `titles.yaml` refuses, and a non-`feature` `--kind` on an epic/feature/umbrella (the kind/structural hard-reject per [project-management:DEC-011-title-formats] / `classification.yaml`'s `structural_restriction` — an EPIC/Feature/Umbrella always carries kind `feature`) — all surface as structured error messages before `gh` is invoked.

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
- **`gh` failure** (exit 3) — surface the stderr (auth, network, repo not found, a board that did not answer before filing, or a `--parent` that could not be read to hold it to the containment graph). Nothing is filed. The remediation usually lies outside the methodology (`gh auth refresh`, network connectivity, a credential the board answers).
- **Filed, a later step failed** (exit 5) — the issue IS filed: its card was not added to the board, or, where the board carries the state, its first Status was not written. Surface the issue's URL and the step the script names, and never file the issue again.

## Claiming a record's deferred builds

A record may leave a point to build later, once something outside the planned work happens: a *deferred build*, named in its front matter with that *start* ([pkit:COR-076]). Before the record is accepted, an open issue claims each one, and its work waits until the record has landed and the start holds ([project-management:DEC-087-deferred-builds-claimed]). Do this in the session that drafts the record, before a person is asked to accept it, and again where a change adds such a name to a record already accepted.

1. **Read the builds.** Run `pkit decisions deferred-builds --json` on the record's branch, or with `--at <branch>` from another checkout. Each entry of `builds` whose `record` is the record gives the point as `key`, the form its claim names it in, and its `start` word for word. A capability's record is always named with its capability, `<capability>:DEC-NNN#N`; a bare `DEC-NNN#N` is no claim.
2. **Find or file the watch issue for each start.** A *watch issue* stands for the start, and one serves every claim with the same start. A start whose points are all parts already built, each claimed by the issue that adds its name (step 3), needs none ([project-management:DEC-087-deferred-builds-claimed] point 2). Look for an open one whose `## Deferred builds` section gives that start word for word: `gh issue list --state open --limit 10000 --json number,body --jq '.[] | select(.body | test("watches:"; "i")) | .number'` lists the candidates, and `pkit pm show-issue <N> --field body` shows each one's line. The list reads the repository's open issues, not GitHub's search, so it misses none up to its limit. Where `gh issue list --state open --limit 10000 --json number --jq length` prints 10000, the project may have more open issues than the list holds: raise `--limit` in both commands until the count prints less than it, and list the candidates again. Where none gives the start, file one:
   - a Task with no `--parent` and no `--milestone`, and `--waits-on-nothing`, its body given with `--body-file`. Its body opens with no parent line: leave out the Task template's first line, `Feature: #`, and open at `## What`, since a watch issue sits under no parent and filing refuses one that names a parent. Beside the Task's required sections, it holds the start and names no record:

     ```
     ## Deferred builds

     Watches: <the start, word for word from the record's name>
     ```

   - Its criterion is what a person finds, such as `- [ ] A person finds that the start holds, and names the evidence`, and its `## Doc impact` says it has none, since watching is no work.
   - It stays in Todo: never schedule or start it, and `move-issue` refuses to move it into Backlog or In Progress. Once a person finds that the start holds, they tick its criterion and close it with `close-issue <N> --mode=completed --result "<the evidence>"`, and the claims that wait on it may start.
3. **Find, name or file the claim on each point.**
   - **Claimed already:** an open issue whose `## Deferred builds` section holds a `Builds:` line with the point: `gh issue list --state open --limit 10000 --json number,body --jq '.[] | select(.body | test("builds:"; "i")) | .number'` lists the candidates, every open issue up to its limit as step 2 says, and `pkit pm show-issue <N> --field body` shows each one's lines. Check that it records both waits below, and add one it lacks with `pkit pm edit-issue <N> --add-wait <M>`.
   - **Named:** an open issue whose work will build the part, and holds no such line. Add the section and its line with `pkit pm edit-issue <N> --body-file <file> --yes`, then its waits with `--add-wait`, which goes alone of any other edit.
   - **Filed:** otherwise, file the issue that builds the part: a Task under the work it belongs to, or a Feature or an EPIC that gathers the work, its body given with `--body-file`. Its `## What` says what is built, and its section names the point, one plain line a point with no list marker, words after the point explaining it:

     ```
     ## Deferred builds

     Builds: PRJ-NNN#4
     Builds: <capability>:DEC-NNN#2, the cache's read path
     ```

   - **Never the record's own issue.** The issue whose change proposes the record closes when that change lands, so it claims nothing. The one exception is a name added to a record already accepted for a part already built: the issue whose change adds the name may claim the point itself (COR-076 point 4).
   - **Its two waits,** with `--waits-on` at filing, save for a part already built (below): one on the issue whose change proposes the record, or adds the name to it, while the default branch does not yet hold the record accepted with that point; and one on the watch issue of its start. The first is the wait asked for by the warning that the body cites a record not yet accepted, which still shows, since the body cannot tell which issue proposes the record. `create-issue` and `edit-issue` warn of a claim missing either wait.
   - **A part already built takes neither wait** ([project-management:DEC-087-deferred-builds-claimed] point 2). Where the issue whose change adds the name claims the point itself, add its line as for a named issue, and no wait: it cannot wait on itself, and no start holds back work already done, so it waits on no watch issue. `edit-issue` then warns that it records no wait on a watch issue, and, where it records no open wait on an issue other than a watch issue, that the default branch holds no such deferred build. Both warnings are expected there, as the record says, and ask for nothing.
4. **Say what claims each point.** When the record is put to a person to accept, name for each deferred build the issue that claims it and the watch issue of its start, or, for a part already built, that the issue adding the name claims it and needs no watch issue (DEC-087 point 2). The record waits until an open issue claims each one.

## Intent recognition before invocation

Nine judgments belong to the LLM before invoking the script — these are interpretation, not deterministic:

1. **Pick the structural type.** Map the user's natural-language intent to one of `epic|feature|umbrella|task`. Default to Task for code-change intents from Implementer-role callers; default to EPIC or Feature for outcome-shaped intents from PM-role callers (per [project-management:DEC-008-pm-and-implementer-roles]). When ambiguous, ask.
2. **Pick the parent.** From recent context, prior conversation, or by asking. If the type requires a parent (`parent_ref_optional: false` in `issue-types.yaml`) and none is supplied, the script refuses — pre-empt the refusal by asking up front.
3. **Pick the workstream and priority defaults.** Infer the workstream from file paths or topic when possible; ask if ambiguous. Priority defaults to `Medium`; only override on explicit user signal.
4. **Draft the body as a definition, not a history.** When you compose the body — especially via `--body-file`, which bypasses the template's outcome-first `## What` prompt — the body must **define the current desired state**: what the issue *is*, and what's true when it closes. Lead with that; keep rationale minimal and after it; put "how we got here" (splits, renames, prior decisions, the discovery story) in the timeline, comments, or a linked decision — never in the lead. A fresh reader should learn the task from the definition, not reconstruct it from the history. Per [project-management:DEC-010-issue-body-minimum-structure]. (PR bodies are the exception: a PR body legitimately describes *what was done* — the why-and-how of a completed change, per [project-management:DEC-013-branch-and-pr-conventions] — so this "lead with the current state" rule is issue-body-only.)
5. **Scope a follow-up a reviewer produced.** A follow-up gets a Milestone only when it blocks an acceptance criterion of that Milestone's work or is a correctness defect in a check that already enforces something. Otherwise file it without a Milestone — or on the current period of the project's rolling maintenance Milestone, where it keeps one (the standing-theme pattern in [project-management:DEC-016-time-bound-containers]) — and it waits: it is not built in the wave whose review found it.
6. **Order a Task after an open one it shares a file with, or fold it into one** — [batch-plan](batch-plan.md)'s slicing step, by [project-management:DEC-066-fold-tasks-that-share-a-file] points 1 and 4.
   - **Fold it** only into a Task not started, of the same parent, Milestone and priority, and only on the user's approval. Ask before you widen that Task's body, with your estimate that one review can read it and one build finish it. The work takes that Task's classification, Milestone and state, so show where those differ from what filing would give it. A worker may take a Task in Backlog at once, so say so where the work would otherwise wait. On approval, write the body as batch-plan's filing step says, with the work's dependencies, and file nothing.
   - **Otherwise file it** after that Task: pass `--waits-on` with that Task's number, and say in the new Task's `## Dependencies` section that they share a file. File it so too where you cannot ask the user.
7. **Say what a Task waits on.** Pass `--waits-on` for each open issue whose work must land before the Task can start, or `--waits-on-nothing` where none must ([project-management:DEC-085-issue-waits] point 6). A Task waits on the issue whose change proposes a record it rests on that is not accepted yet, and on a Task whose branch its own work will build on. Where software-engineering is installed, a change to a main choice of a standing design brief is a Task of its own, which writes the new brief: file it first, and have the piece that needs the change wait on it ([software-engineering:DEC-020-design-brief] points 1 and 6). Where words in the body place the Task after an issue, pass that issue as a wait or reword the body, so no hint is left that no wait names. With the checks on, a wait left out is found late: the Task's change is refused at review or at merge until the wait is recorded (points 8 and 9).
8. **Claim each deferred build a record names.** Where the issue you file proposes a record that names deferred builds, or a record you draft names them, file or name each claim and its watch issue as "Claiming a record's deferred builds" above says ([project-management:DEC-087-deferred-builds-claimed]).
9. **Ask about a new kind of software before you file a Task as scheduled.** Filing with `--milestone` schedules the Task. Where software-engineering is installed, and the Task would add the project's first files of a kind its declaration of kinds does not cover, ask first, as [transition-state](transition-state.md), "Ask about a new kind of software", says ([software-engineering:DEC-015-kinds-declared-by-engineer] point 4). A Task filed into Todo is asked about when it is scheduled.

Everything else is the script's job — pass the inferred arguments through and surface the result.
