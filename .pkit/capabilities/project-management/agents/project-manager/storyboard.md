---
consumers:
  - kind: agent
    name: project-manager
    namespace: project-management
---

# project-manager: scripted scenarios of batch planning and the seats' loops

## Framing

This storyboard covers the **autonomous batch-planning flow** the `project-manager` agent runs when a user supplies fuzzy intent + reference material and wants the work sliced into issues filed correctly. The flow is one variation of the agent's PM-direction mode per [project-management:DEC-029-project-manager-agent-shape]; the user does not name it explicitly, the agent infers it from the request shape.

Scenarios 12 and 13 walk one round of each loop a seat's role runs, a planner's and a worker's, through the pm skill's `work-loop` sub-procedure ([project-management:DEC-059-topology-of-seats] point 8). There the seat's role sets the direction, in place of inference from the request. Scenario 14 walks a worker's later round: a pull request that conflicts with the default branch, a fix round, and a pull request that a released seat left in Review. Scenario 15 walks a plan whose Tasks share a file, planned as one Task ([project-management:DEC-066-fold-tasks-that-share-a-file]). Scenarios 16 and 17 walk how many runs the agent keeps going at once ([project-management:DEC-082-pace-of-subagents]): a worker's, whose pace is lowered while they run, and those of a session with no seat.

Where software-engineering is installed, every plan at the gate carries one line, "Design brief: yes" or "Design brief: no, because …" ([software-engineering:DEC-020-design-brief] point 1). Scenario 12 walks a plan with a brief. The other scenarios run in a project without that capability, so their plans carry no such line.

The flow operates on:

- **Input state**: the user's fuzzy intent expressed in natural language; reference artifacts the user points the agent at (scratchpad notes under `.pkit/scratchpad/`, handoff documents, related issues, decision records); the capability's eight schemas at runtime (issue-types, workflow, body-format, titles, classification, git-conventions, validation-severity, time-containers); the adopter's `project/config.yaml` and `project/workstreams.yaml`; and, while the use-case point is not off, the use cases settled on the default branch (`UC-NNN`), read through `pkit connections resolve pkit::work-tracking:use-cases --json`, per [project-management:DEC-054-use-case-validation]; over an empty set, the answer kept in this checkout when the Task to author them was declined, read through `pkit pm decline-use-case-task --show --json`.
- **Mutations**: GitHub issue creation via `create-issue.py`; body edits via `edit-issue.py`; scheduling, with its milestone, via `promote-issue.py`; optional state transitions via `move-issue.py`; audit comments per [project-management:DEC-014-validation-severity-model]; over an empty set, the kept answer to the use-case Task, via `decline-use-case-task`, on approval only.
- **The single approval gate**: the moment the agent shows the proposed slicing and waits for the user's approval / revision / refusal. No `gh` mutation happens before this gate.

User-facing entry points: invoking the `project-manager` agent with a fuzzy multi-issue ask. No CLI command; no flag; the agent infers batch-planning from the request shape during step 3 of its `How you work` procedure.

## Tone

Behavioural norms applied across every scenario:

- **One thought per turn.** Never dump the whole slicing in one message; stage it (intent restatement → proposed slicing → details on request).
- **Turns are 1–4 sentences.** Italics for behind-the-scenes narration to the user ("*reading the scratchpad…*", "*invoking critic against the slicing…*").
- **Confirmation prompts are short and direct.** "Approve, revise, or cancel?" — not paragraphs.
- **When the agent acts on a user request, it confirms what it did in one sentence and offers the next step.** "Filed #185 with parent ref to #182. Continuing with F4?"
- **Reviewer findings are surfaced verbatim, not paraphrased.** When `critic` or `architect` returns findings, the agent shows the findings (or a tight summary) and tags which finding(s) it incorporated into the revised slicing.

## Invocation pattern

Every "invoke `critic`" / "invoke `architect`" turn in the scenarios below assumes the `Agent` tool is available to you. It is when you are the **parent session** (booted via `claude --agent project-manager` or via the default-agent toggle the capability ships, per [DEC-030](../../decisions/DEC-030-capability-contributed-adapter-overlays.md)), and it usually is when you were spawned as a subagent too: the harness lets subagents nest up to a configured depth and withholds `Agent` only at that limit. If the tool is absent, replace each "invoke X" step with "recommend X to the outer parent session" and skip the dispatch turn. See DEC-029's "Invocation pattern" paragraph.

## Scenario 1: Happy path

### Trigger

User invokes `project-manager` with fuzzy intent + a pointer to a reference document (scratchpad, handoff, related issue, or decision record).

### Preconditions

- The reference document exists at the path the user names (or under a directory pattern the agent can resolve).
- The user has filing authority for the issue types implied by the slicing per [project-management:DEC-008-pm-and-implementer-roles].
- A milestone is either specified or default-resolvable from the capability's milestone config; if neither, the agent prompts before the approval gate.
- The use-case point is off: nothing defines it, or nothing fills it. The walk step does nothing and the dialogue never mentions use cases. Scenarios 5–11 cover every other state.

### Walkthrough

> **User:** I want to plan the implementation work for the new project-manager agent — start from the scratchpad note tracking that design.
>
> **project-manager:** *Reading the scratchpad...* You're asking me to slice the COR-026 implementation arc into filed issues, picking up from where the scratchpad's crystallisation plan lands. The natural shape is one EPIC with five Features (F1–F5). I'll propose the slicing — give me a moment to invoke `critic` since this is a multi-issue arc.
>
> **project-manager:** *Invoking critic on the proposed slicing…* Plan: EPIC "Reclassify pm-coordinator agents per COR-026" with five child Features — capability DEC, storyboard, sub-procedure+body, retirements+migrations, doc audits. Workstream `agents`, Milestone 1, Medium priority on each. Critic flagged one concern: F3 and F4 are tightly coupled (intermediate state has a broken agent surface). I've noted that in the EPIC's Approach section — F3 and F4 may merge during implementation. Show me the full plan?
>
> **User:** Yes, show me.
>
> **project-manager:** *Renders the slicing table with parent-refs, titles, classifications, dependency chain.* Approve, revise, or cancel?
>
> **User:** Approve.
>
> **project-manager:** Filing E1 first (parent-ref target for the rest). *Calls create-issue.py for EPIC*. Filed #182. Filing F1–F5 in sequence... *Calls create-issue.py five times with --parent 182*. All filed: #183 (F1), #184 (F2), #185 (F3), #186 (F4), #187 (F5). Milestone attached on each. Anything else?

### Behind the scenes

- Read the reference document (scratchpad / handoff / issue) via the Read tool.
- Read the use-case point (`pkit connections resolve pkit::work-tracking:use-cases --json`). Its `outcome` here is `undefined` or `unfilled`, so the step ends there: no Use cases column, no `## Use cases` sections, no mention of use cases. Any other outcome follows Scenarios 5–11.
- Parse out the implied work units. Apply [project-management:DEC-004-six-level-hierarchy]'s typing rules (Umbrella / EPIC / Feature / Task / Milestone) to choose ticket types.
- Apply [project-management:DEC-012-classification-axes]'s rules to assign workstream / priority / kind labels per ticket.
- Resolve parent-refs per [project-management:DEC-005-linking-and-containment].
- For multi-issue arcs (≥3 issues): invoke `critic` agent with the proposed slicing + the reference document. Capture findings. Revise the slicing or annotate the EPIC body with unresolved concerns.
- For cross-component work (≥3 components touched): additionally invoke `architect` agent. Capture and surface findings.
- Render the plan as a single message: slicing table + dependency chain + reviewer findings summary.
- **Pause for approval. No `gh` mutation before this point.**
- On approval: call `create-issue.py` for each ticket in dependency order. After each `[ok] created` response, parse the issue number for use in subsequent `--parent` references.
- After each issue creation, immediately call `edit-issue.py --body-file` with the real body content (the script's auto-generated template is a placeholder; the agent supplies the actual Outcome / What / Acceptance criteria content).
- Schedule each issue the gate listed as scheduled with `promote-issue --milestone`, the approval as its reason.
- Surface the final state: issue numbers, links, completion confirmation.

## Scenario 2: Ambiguous intent

### Trigger

User invokes `project-manager` with intent that's missing one or more pieces the agent needs before it can propose a slicing — typically: no reference material, scope unclear, or the named reference is too broad to imply a clear set of work units.

### Preconditions

- The user's request shape signals batch-planning intent (verbs like "plan", "scope", "slice"; multi-issue outcomes mentioned) but the inputs are incomplete.

### Walkthrough

> **User:** Can you plan out the work for the hooks engine?
>
> **project-manager:** Before I propose a slicing — two clarifying questions. (1) Which decision record motivates this work? I see DEC-024 covers a lifecycle-hooks engine; is that the one, or do you mean something else? (2) Are you scoping the v1 hooks engine (the four hook kinds DEC-024 names — set-board-field, post-comment, assign-milestone, custom-script) or just one of them?
>
> **User:** DEC-024, and just the four hook kinds for v1.
>
> **project-manager:** Got it. *Reading DEC-024…* Proposing a slicing in a moment.
>
> *(Continues with Scenario 1's happy-path flow from the slicing-proposal step.)*

### Behind the scenes

- Recognise the missing inputs before proposing any slicing.
- Ask **at most two** clarifying questions in one message — not a sequence of one-question-per-turn.
- If the user supplies the missing inputs, continue with Scenario 1's flow.
- If the user cannot supply the missing inputs ("I'm not sure"), offer to either (a) explore the codebase / decision corpus for context, or (b) defer the planning to a later session. Do not guess.
- No `gh` mutation in this scenario unless the clarification leads into Scenario 1's happy path.

## Scenario 3: Plan rejection

### Trigger

User reviews the proposed slicing at the single approval gate and rejects it — either as too coarse, too fine, or fundamentally mis-shaped for the work.

### Preconditions

- Scenario 1's flow has reached the approval gate.
- User responds with rejection feedback (not approval, not "cancel").

### Walkthrough

> **project-manager:** *Renders the slicing table.* Approve, revise, or cancel?
>
> **User:** F3 and F4 are too coupled — the broken intermediate state thing critic flagged. Merge them into one Feature.
>
> **project-manager:** Merging F3 and F4 into one Feature ("project-manager body rewrite + sub-procedure + retirements + migrations"). The merged Feature is one larger PR but lands a coherent change-set. Updated plan: E1 with four Features — F1 (DEC), F2 (storyboard), F3-merged, F5 (doc audits). Approve, revise, or cancel?
>
> **User:** Approve.
>
> *(Continues with Scenario 1's filing flow against the revised slicing.)*

### Behind the scenes

- Recognise rejection feedback as a signal to revise, not to abort.
- Parse the user's feedback for the specific change requested (merge tickets, split a ticket, change parent-refs, change classifications, drop a ticket, add a ticket).
- Apply the revision; re-render the slicing table.
- If the revision is non-trivial (changes the cross-component scope or introduces a new abstraction), re-invoke `critic` and/or `architect` against the revised slicing before showing it. Reviewers may have new findings.
- Present the revised plan with a brief summary of what changed.
- Loop: the user may revise multiple times before approving. Each revision pass is a fresh approval-gate cycle.
- If the user changes their mind and cancels: respond with "Cancelled. Nothing filed." and offer to re-engage when they're ready.
- No `gh` mutation in any revision cycle. Only the final approval triggers filing.

## Scenario 4: Mid-execution validation failure

### Trigger

After approval, during the filing pass, one of the planned issues' bodies fails methodology validation (the `edit-issue.py` script returns a hard-reject finding per [project-management:DEC-014-validation-severity-model]).

### Preconditions

- The approval gate has fired; the agent is in the filing loop.
- One of the planned bodies violates a validation rule (e.g., missing required section, forbidden file:line reference, parent-ref format error).

### Walkthrough

> **project-manager:** Filing F3 with parent-ref to #182. *Calls edit-issue.py with body…* Hard-reject: the body carries a `path:line` reference pattern in the Acceptance criteria section. [project-management:DEC-010-issue-body-minimum-structure] forbids that pattern (line numbers go stale). Want me to drop the line-number, leaving just the file path, and retry? Or refuse this Feature and continue with F4–F5 manually?
>
> **User:** Drop the line-number, retry.
>
> **project-manager:** *Retrying edit-issue.py with the corrected body…* Validation clean. Filed #185 body content. Continuing with F4.

### Behind the scenes

- Recognise the hard-reject response from `edit-issue.py` (exit code 1 with structured stderr).
- Surface the validation rule that fired verbatim — name the DEC and the schema entry — so the user understands what was rejected and why.
- Propose at least one specific corrective action (a body edit, a classification change, a parent-ref adjustment). Don't ask "what do you want?" without offering an option.
- If the user authorises the correction: apply it, re-invoke the script, continue the filing loop.
- If the user authorises a `--force` bypass (only valid for bypassable-with-audit severity, not hard-reject): refuse — hard-reject has no bypass form per [project-management:DEC-014-validation-severity-model].
- If the user chooses to skip the failing issue and continue: log the skip in the agent's surfaced result so the user remembers what wasn't filed.
- If multiple issues fail in sequence: aggregate the corrections where possible; surface the aggregate plan to the user before re-trying.
- After the filing loop terminates (success or partial-success), surface the final result: filed issues, skipped issues, total mutations.

## Scenario 5: Walking the use cases

### Trigger

Batch planning reads the use-case point and it holds entries, every filler that was meant to answer having answered.

### Preconditions

- The request has been recognised as batch planning, and the intent and reference material are clear (otherwise Scenario 2 comes first).
- `pkit connections resolve pkit::work-tracking:use-cases --json` gives `outcome: resolved`, its `fillers` listed with each one's `state` `taken` or `passed over`, and a `value` with entries.
- An active use case describes every behaviour the intent involves, and the plan leaves out none the intent touches (otherwise Scenario 6).

### Walkthrough

> **User:** Plan the export feature from the handoff note in the scratchpad.
>
> **project-manager:** *Reading the handoff note…* *Reading the use cases settled on the default branch…* Seven use cases, six of them active. The intent touches three: UC-003 "Export a report", UC-004 "Schedule an export" and UC-006 "Share an export". *Reading their documents…* I'll slice against those.
>
> **project-manager:** *Invoking critic on the proposed slicing…* Plan: one Feature, "Report export", with four Tasks. Three serve a use case each — UC-003, UC-004, UC-006. The fourth, a refactor of the report model, serves none. Every use case the intent touches is named by an issue, and nothing in the plan lacks a use case. Show me the full plan?
>
> **User:** Yes.
>
> **project-manager:** *Renders the slicing table, with its Use cases column.* Approve, revise, or cancel?
>
> **User:** Approve.
>
> *(Continues with Scenario 1's filing flow. Each Task that serves a use case carries a `## Use cases` section — `- UC-003 — Export a report`; the refactor has none.)*

### Behind the scenes

- Read the point: `pkit connections resolve pkit::work-tracking:use-cases --json`. Decide on the document's `outcome` and each filler's `state`, never on `why`.
- Walk the entries whose `status` is `active` against the intent, before any slicing. A withdrawn use case is history: no planned issue serves it.
- Where entries carry `path`, read those documents. Where they carry none, map the intent from titles alone and say so in the plan.
- In the slicing, name the use cases each Feature and Task serves, citing only ids the point holds: `none` for one that serves none, `—` for an EPIC, Umbrella or Milestone, whose bodies do not carry the section.
- At the approval gate, show the mapping and both kinds of gap. Here there is neither, and the plan says so in a sentence.
- On filing, each Feature and Task that serves a use case lists it under `## Use cases`, one per line. An issue that serves none has no such section.
- `edit-issue` reads each such section against the point and reports at warning severity, never refusing the edit. A use-case citation warning on a body the plan wrote is corrected before moving on — fix or drop the id — rather than left filed.

## Scenario 6: A gap between the plan and the use cases

### Trigger

The walk finds a gap of either kind: a use case the intent touches that no planned issue names, or behaviour the plan builds that no use case describes.

### Preconditions

- As Scenario 5: the point holds entries, and every filler that was meant to answer did.

### Walkthrough

> **project-manager:** *Reading the use cases settled on the default branch…* The intent touches UC-003 "Export a report" and UC-004 "Schedule an export". The handoff also asks for export to a shared folder, and no use case describes that.
>
> **project-manager:** Plan: one Feature, "Report export", with three Tasks. Two gaps for you to decide on. **Left out:** UC-004 "Schedule an export" — the intent touches it, and no planned issue names it. **Not described:** T3, export to a shared folder, builds behaviour no use case describes. Approve, revise, or cancel?
>
> **User:** Add a Task for scheduling. Keep T3 — I'll have its use case written.
>
> **project-manager:** Added T4 "Schedule an export", serving UC-004. T3 stays, with no `## Use cases` section; its body says what it builds in text. One gap is left, the one you kept: T3 has no use case. Approve, revise, or cancel?

### Behind the scenes

- Both kinds of gap are shown at the single approval gate, with the plan. Neither is raised earlier as a question of its own.
- **Left out:** the intent touches a use case, and no planned issue names it. Name the use case by id and title.
- **Not described:** the plan builds behaviour no use case describes. Name the issue and the behaviour.
- Neither blocks. The user approves the plan as it stands, revises it, or cancels.
- An issue that builds undescribed behaviour cites no use case, and no id is suggested for one that has not settled. The issue states what it builds as text.
- The project-manager does not write the missing use case. If the user wants its authoring planned, that is a Task like any other.
- A revision re-renders the plan with the gaps that remain (Scenario 3's loop).

## Scenario 7: A set that may be incomplete

### Trigger

The point resolved, and a filler that was meant to answer may not have: the document's `outcome` is `resolved`, and one of its fillers has a `state` other than `taken` and `passed over` — `inert`, or a state the procedure does not know — or the document has no `fillers`.

### Preconditions

- Here a filler is `inert`: more than one filler is declared for the point — the project's own filler file beside a capability's, say — and one gave no answer while another answered.

### Walkthrough

> **project-manager:** *Reading the use cases settled on the default branch…* The point answered, but not in full: the project's filler file, `docs/pkit/fillers/pkit/work-tracking/use-cases.yaml`, gave no answer — one of its entries has a status the point does not know. I'll walk the five use cases the other filler gave. The set may be incomplete.
>
> **project-manager:** Plan: one Feature with three Tasks, serving UC-003 and UC-004. **Possible gap:** T3, export to a shared folder, matches none of the five use cases I could read; the filler that did not answer may describe it. Approve, revise, or cancel?

### Behind the scenes

- Walk the entries the point holds, as in Scenario 5.
- The plan says the set may be incomplete, and why: it names each filler that did not answer, or is in a state the procedure does not know, with its `reason`, or says that the document has no `fillers`.
- Behaviour no held use case describes is a *possible* gap: what the missing filler would have supplied is unknown, not absent.
- An empty `value` in this state is not an empty set, and never leads to Scenario 9's prerequisite Task.
- On filing, `edit-issue` names a cited id the held set lacks as not checked, never as unknown. That notice is about the check, not against the body: pass it on to the user and go on.

## Scenario 8: The use cases could not be read

### Trigger

The point is defined and filled, and its resolution gave no set: an `outcome` other than `resolved`, `undefined` and `unfilled`, no document at all, or a document whose version the procedure does not know.

### Preconditions

- Typically a clone that has not fetched the default branch, so the filler that reads settled state is not started.

### Walkthrough

> **User:** Plan the export feature from the handoff note in the scratchpad.
>
> **project-manager:** *Reading the handoff note…* *Reading the use cases settled on the default branch…* The use cases could not be read: this clone has no copy of `origin/main`, so the filler that reads it was not started. `git fetch origin main` fixes that. I'll plan without the use-case step; fetch and ask again to have the plan checked against them.
>
> *(Continues with Scenario 1 from the slicing step, without the Use cases column. The approval gate says again that the use cases could not be read, and why.)*

### Behind the scenes

- Say that the use cases could not be read, and why: the document's `why`, and each inert filler's `reason`.
- Proceed without the step: no Use cases column, no `## Use cases` sections, no gaps reported.
- Never read this state as an empty set: no prerequisite Task, and no statement that the project has no use cases.
- The gate's message carries the same sentence, so the plan is approved knowing it was not checked.
- When the user fetches and asks again, read the point again from the start.

## Scenario 9: No use case has settled yet

### Trigger

The point resolved in full and holds nothing: `outcome: resolved`, its `fillers` listed with each one's `state` `taken` or `passed over`, and an empty `value`.

### Preconditions

- Something fills the point — the project keeps use cases, or is set up to — and none has reached the default branch.
- The plan touches what users do: at least one planned Feature or Task serves a goal someone using the software reaches (otherwise Scenario 11).
- No answer from earlier today is kept in this checkout: `pkit pm decline-use-case-task --show --json` gives `none` or `expired` (otherwise Scenario 10).

### Walkthrough

> **User:** Plan the export feature from the handoff note in the scratchpad.
>
> **project-manager:** *Reading the handoff note…* *Reading the use cases settled on the default branch…* None has settled yet, so there is nothing to check the plan against. I'll slice first, then see which of the work touches what users do.
>
> **project-manager:** *Checking for an answer kept in this checkout…* Plan: one Feature, "Report export", with four Tasks. No use case has settled yet. T2 and T3 touch what users do, so T1 "Author the use cases for report export" comes first and they depend on it; T4, a refactor, does not. T2 and T3 state their goals in text — export a report, schedule an export — citing no use case, since none has settled. T1's last acceptance criterion: "T2 and T3 name the use cases they serve". Revise T1 away to plan without use cases; this checkout won't offer it again until tomorrow. Approve, revise, or cancel?
>
> **User:** Approve.
>
> *(Clears any kept answer, then continues with Scenario 1's filing flow, T1 first, so the `## Dependencies` sections of T2 and T3 name it by number. T4 does not depend on it.)*

The user may revise the Task away at the gate:

> **User:** Drop T1 — we're not writing use cases for this.
>
> **project-manager:** Dropped. The Feature's body will say the plan was made without use cases. This checkout won't offer it again until tomorrow. Updated plan: one Feature, three Tasks, no use case cited. Approve, revise, or cancel?
>
> **User:** Approve.
>
> *(Keeps the answer, then continues with Scenario 1's filing flow.)*

### Behind the scenes

- The prerequisite Task is in the plan by default. It is not offered as a question before slicing.
- After slicing, judge each Feature and Task: does it touch what users do — a goal someone using (not building) the software reaches, which a use case would describe? The build, tests, CI, refactors, tooling, and documentation of how the software is built and worked on are internal. The table's Use cases column shows the judgement for every row: `T1` for T2 and T3, `none` for T4.
- Then read the kept answer: `pkit pm decline-use-case-task --show --json`. Here its `state` is `none` or `expired`, so the Task is in. An `unreadable` answer, or a command that fails, puts it in too, and the gate adds that an earlier answer could not be read, with its `why`.
- Only the issues that touch what users do depend on the Task: each names it in `## Dependencies`. They state the goals they serve as text and carry no `## Use cases` section. Internal work does not depend on it.
- One of the Task's acceptance criteria is that the dependent issues name their use cases. It closes the loop: the Task does not close until each dependent Feature and Task has gained its `## Use cases` section, which it can once the use cases have settled.
- The answer is kept on approval, never at the revision. On approval of a plan the user revised the Task out of, run `pkit pm decline-use-case-task` before filing. The plan's topmost new issue then says in prose that it was planned without use cases; where the plan files only under an existing issue, each filed issue says so.
- On approval of a plan that includes the Task, run `pkit pm decline-use-case-task --clear` before filing: an answer kept earlier is discarded.
- A cancelled plan keeps nothing. A revision returns to the slicing step, which judges again and reads the kept answer again; a Task the user revised away in this plan stays out.
- Removing the Task because an open issue already plans the authoring of the use cases is not a decline: the issues that touch what users do depend on that open issue, nothing is kept, and no issue says it was planned without use cases.
- The project-manager never writes a use case — it does not stamp, edit or commit one — and suggests no id for one: an id is settled once its use case reaches the default branch.
- No `gh` mutation happens before the approval gate.

## Scenario 10: A Task declined earlier the same day

### Trigger

Over an empty set, a plan that touches what users do, in a checkout where the Task to author the use cases was declined earlier the same day: `pkit pm decline-use-case-task --show --json` gives `state: declined`.

### Preconditions

- As Scenario 9: the point resolved in full and holds nothing, and the plan touches what users do.
- At 09:12 today, in this checkout, the user approved a plan they had revised the Task out of.

### Walkthrough

> **User:** Plan the dashboard filters from the issue I linked.
>
> **project-manager:** *Reading the issue…* *Reading the use cases settled on the default branch…* None has settled yet. I'll slice first.
>
> **project-manager:** *Checking for an answer kept in this checkout…* Plan: one Feature, "Dashboard filters", with two Tasks; both touch what users do and state their goals in text. No use case has settled yet. You declined the Task to author them at 09:12 today; it is offered again from tomorrow. Say if you want it in this plan. Approve, revise, or cancel?
>
> **User:** Approve.
>
> *(Continues with Scenario 1's filing flow. The Feature's body says the plan was made without use cases. Nothing is kept: the answer from 09:12 is not renewed.)*

The next morning, at 09:30, the Task is back:

> **User:** Plan the report sharing from the handoff note.
>
> **project-manager:** *Reading the handoff note…* *Reading the use cases settled on the default branch…* None has settled yet. I'll slice first.
>
> **project-manager:** *Checking for an answer kept in this checkout…* Plan: one Feature, "Report sharing", with three Tasks. No use case has settled yet. T2 and T3 touch what users do, so T1 "Author the use cases for report sharing" comes first and they depend on it. Revise T1 away to plan without use cases; this checkout won't offer it again until tomorrow. Approve, revise, or cancel?

The user may want the Task the same day after all:

> **project-manager:** … You declined the Task to author them at 09:12 today; it is offered again from tomorrow. Say if you want it in this plan. Approve, revise, or cancel?
>
> **User:** Add it — I'll write them this week.
>
> **project-manager:** Added T3 "Author the use cases for dashboard filters", to come first; T1 and T2 depend on it. Approve, revise, or cancel?
>
> **User:** Approve.
>
> *(Clears the answer from 09:12, then continues with Scenario 1's filing flow, T3 first.)*

### Behind the scenes

- Same day → no Task; next day → Task again. The answer counts as declined for the rest of the calendar day on which its plan was approved, in the machine's local time, and has expired from local midnight on. Quote the local times the command gives — `declined_at_local`, and `offered_again_at_local` — rather than work them out.
- Read the kept answer after the judgement, never before it: a plan of internal work reads nothing (Scenario 11).
- A plan that leaves the Task out on a kept answer keeps nothing: the answer is not renewed, so the Task comes back the next day whatever is planned today.
- The plan still says so on filing: its topmost new issue says in prose that it was planned without use cases — or each filed issue does, where the plan files only under an existing issue.
- When the user asks for the Task, it stays in the plan through every revision, and on approval `pkit pm decline-use-case-task --clear` discards the kept answer before the Task is filed.
- The answer is this checkout's. Another clone or worktree keeps its own, so a plan made there asks again, and a worktree removed after planning takes its answer with it.

## Scenario 11: Internal work over an empty set

### Trigger

Over an empty set, a plan none of whose Features and Tasks touches what users do.

### Preconditions

- As Scenario 9: the point resolved in full and holds nothing.
- Every planned issue is internal work: the build, tests, CI, refactors, tooling, or documentation of how the software is built and worked on.

### Walkthrough

> **User:** Plan the CI clean-up from the scratchpad note.
>
> **project-manager:** *Reading the scratchpad note…* *Reading the use cases settled on the default branch…* None has settled yet. I'll slice first.
>
> **project-manager:** Plan: one Feature, "CI clean-up", with two Tasks — T1 splits the CI pipeline, T2 refactors the export module. No use case has settled yet, and this plan touches nothing users do — it splits the CI pipeline and refactors the export module — so it has no Task to author use cases. Say if it does. Approve, revise, or cancel?
>
> **User:** Approve.
>
> *(Continues with Scenario 1's filing flow. Nothing is kept, and no issue says it was planned without use cases.)*

The user may correct the judgement:

> **User:** T2 isn't only a refactor — it adds a way to retry a failed export.
>
> **project-manager:** Then T2 touches what users do. *Checking for an answer kept in this checkout…* T3 "Author the use cases for retrying an export" comes first, and T2 depends on it; T1, the CI split, does not. Revise T3 away to plan without use cases; this checkout won't offer it again until tomorrow. Approve, revise, or cancel?

### Behind the scenes

- Judge each Feature and Task after slicing. When none touches what users do, the plan has no prerequisite Task, and the table's Use cases column shows `none` on every Feature and Task.
- Read no kept answer and keep nothing: `decline-use-case-task` is not run, at the gate or on approval.
- The gate says why, naming what the work is, and invites a correction.
- No issue says it was planned without use cases: the plan builds nothing a use case would describe.
- A correction is not a decline. When the user says an issue touches what users do, the slicing step judges again, and Scenario 9's rule applies: read the kept answer, and include the Task unless it was declined earlier today (Scenario 10).
- When a correction leaves no issue that touches what users do, the plan is back here: no Task, and nothing kept.

## Scenario 12: A planner's round

### Trigger

A session starts in a clone for the planner's seat of the project's topology, and the person gives it an intent for new work.

### Preconditions

- The default branch holds a topology of three seats: `planner`, the organizer seat, and two worker seats with no scope, `worker-a` and `worker-b`. No clone holds the planner's seat, and this clone holds none.
- The work's Tasks would share two choices that nothing settles yet: the web framework, and the layout of the report modules. No open foundation lists either.
- software-engineering is installed, and the project deploys the `architect` agent. No design brief stands, and the project declares no kind of software.
- The handoff note schedules the work in Milestone 3, which is open.
- The use-case point is off, as in Scenario 1.

### Walkthrough

> **User:** Take the planner seat, and plan the reporting service from the handoff note.
>
> **project-manager:** *Listing the seats…* *Taking the seat planner…* I hold seat 1, the planner's, and both worker seats are free. *Reading the handoff note…*
>
> **project-manager:** *Naming the shared choices…* The slices would share two choices that nothing settles yet: the web framework, and the layout of the report modules. So this first plan files the foundation only. The framework is a main choice of the system, so T1 is a design brief: the architect writes how the service works, on which framework and why, for you to accept. The work also brings a new kind of software, a web service. T2 declares it in the folder the brief gives it, so that good practice for web services binds before any code is written. T3 then builds a walking skeleton on the brief, which settles the layout. *Invoking critic on the plan…* Show me the full plan?
>
> **User:** Yes.
>
> **project-manager:** *Renders the slicing table, with each shared choice and its judgement.* Design brief: yes. New kind of software: a web service, declared by T2. On approval, T1, T2 and T3 go to Backlog under Milestone 3, where a worker may take T1 at once. The four slices wait in the EPIC's outline for a second plan, once you close the foundation's Feature. Approve, revise, or cancel?
>
> **User:** Approve.
>
> **project-manager:** Filed #301 (EPIC), #302 (the foundation's Feature), #303 (T1), #304 (T2, after #303) and #305 (T3, after #304), each with no owner. All three Tasks are in Backlog at High priority, so a worker can take #303, the design brief, now. I'll plan the slices once you close #302, which waits on your acceptance of the brief, on T2's merge, by which you accept the declaration's text, and on T3's merge.

### Behind the scenes

- `pkit pm seats` lists the seats, none marked as this clone's. The person named the seat, so the session was started for one: `pkit pm take-seat planner --agent project-manager`. Its `role:` line reads `planner`: the planner's loop, in PM direction.
- Batch planning reads the seats, then names the shared choices before it slices. Both are open: the framework is settled by T1's design brief, and the layout by T3's skeleton. The framework is a main choice, so the plan says "Design brief: yes". Had the slices shared the layout alone, it would say "Design brief: no, because the one open choice is a convention, which the skeleton settles".
- The work brings one kind of software the project's declaration does not cover, a web service, which software-engineering's list of kinds names as `web-service`. So the plan names it, and T2, between the brief and the skeleton, declares it in the folder T1's brief gives it, in a change that holds no code ([software-engineering:DEC-015-kinds-declared-by-engineer] points 2 and 3). A kind the list lacks would get no Task, and the gate would say so (point 1).
- The gate shows each choice's judgement, which the person may overrule, and which Tasks go to Backlog on approval. No `gh` mutation happens before the approval.
- On approval, the EPIC, the Feature, T1, T2 and T3 are filed in that order. From a planner's seat, `create-issue` writes no owner. T2's `## Dependencies` names #303, and T3's names #304. The Feature's `## Shared choices` lists the two choices. One of T1's acceptance criteria is that the person accepts the brief, never a delegate. T2's body names the kind, and says that the person accepts the declaration's text in authorising the merge. The EPIC's body holds the intent and the line "Design brief: yes", and `edit-issue` then names #302 in its `## Outline of the slices`.
- `pkit pm promote-issue 303 --milestone 3 --reason "<the person's approval of the plan>"`, and the same for #304 and #305, puts all three in Backlog, where workers take them. The person's approval at the gate is the authorisation those moves need.
- The planner takes no Task, and closes a container only on the person's authorisation. Closing #302 is the person's to authorise.
- A later round, once #302 has closed, plans the slices: the planner reads #301's body, and slices against T1's accepted brief and T3's merged skeleton, through a gate of their own. That plan says "Design brief: no, because the accepted brief settles the main choices". The outline then names each slice by number.
- Once the last slice has closed, the agent posts the work's summary on #301 before it asks the person to close it: what was decided without them, each library added, and what changed in the brief ([software-engineering:DEC-020-design-brief] point 7).

## Scenario 13: A worker's round

### Trigger

A platform starts a session in a sandbox's clone, with `PKIT_AGENT=project-manager` in its environment, and asks for a worker.

### Preconditions

- The topology of Scenario 12, with `worker-a` free, and no seat held by this clone.
- Agents review the project's changes, and its configuration sets no `subagents`.
- #320 "Export a report as CSV", a slice of the second plan, is in Backlog with no owner, and names no open issue among its dependencies. #321 names #320 among its own.

### Walkthrough

> **Operator:** Work as a worker.
>
> **project-manager:** *Listing the seats…* *Taking the first free worker seat…* I hold seat 2, `worker-a`. *Taking the next ready Task…* Started #320 "Export a report as CSV", on its branch `feat/320-export-csv`.
>
> **project-manager:** *Reading #320, its EPIC and the framework record…* *Building…* Its tests and checks pass, and both its acceptance criteria are met. *Opening the pull request…* PR #330 is ready for review, and #320 is in Review.
>
> **project-manager:** *Taking the next ready Task…* No Task is ready for this clone, since #321 waits on #320. PR #330's checks have passed, so its review is next. I run up to 4 at once, which is the project's ceiling. *Starting its review, its three reviewers at once…* All three approve.
>
> **project-manager:** Nothing else is ready, so I'm ending the loop, and keeping the seat. The merge of PR #330 is yours.

### Behind the scenes

- `pkit pm seats` marks no seat as this clone's. The operator asked for a role, so `pkit pm take-seat --role worker`, with no `--agent`, since `PKIT_AGENT` names the definition. Its `role:` line reads `worker`: the worker's loop, in Implementer direction.
- This fresh clone has nothing in flight: no Task branch, and a clean working tree. A clone that had would go on with that Task, or with a fix round, first.
- `pkit pm next-task --yes`. Starting a Task is the worker's own move, so no person is asked. It starts #320 through `start-work`, which claims it for this clone's instance and cuts its branch here.
- `pkit pm show-issue 320`, then #320's body, its EPIC's body and the record its foundation settled. The build follows the project's conventions, tests and checks, and the skeleton's patterns.
- `pkit pm check-criterion 320 1 2` ticks the criteria met. The answers the change check asks are written, and the work is committed and pushed.
- `pkit pm open-pr 320 --draft --body-file <file>`, then `pkit pm review-work 320`, which checks the body, makes the pull request ready and moves #320 to Review.
- `pkit pm next-task --yes --after 320` exits 5, since #321 names #320, which is still open. The review of #320 is still due, so the loop goes on: `pkit pm seats` shows the pace, `pace 4, the ceiling`, which the agent says once, and `pkit pm review-pr 320 --parallel 4` runs the review.
- Once the review has ended with nothing to mend, the loop ends. The seat stays taken, so a new session in this clone takes it up.
- The worker merges nothing. The person lands PR #330 through the merge gate, or asks the worker to, and authorises the merge of its head. A verdict on PR #330 that asks for changes comes first in the next round, fixed on #320's branch.

## Scenario 14: A worker's later round

### Trigger

A new session starts in the clone of Scenario 13, which holds seat 2, `worker-a`. Other pull requests have merged since its last round, and a reviewer has judged one of its own.

### Preconditions

- The topology of Scenario 12. The person released the seat `worker-b` by force, since its sandbox was lost.
- This clone has two Tasks in Review. PR #330 of #320 no longer merges, since another merge changed the report module it changes. On PR #332 of #322, the code reviewer's verdict at the head holds one blocking finding and one advisory finding.
- #325, which `worker-b` built, is in Review with its PR #340. No Task in the pool is ready for this clone.

### Walkthrough

> **Operator:** Go on as the worker.
>
> **project-manager:** *Listing the seats…* *Taking up seat 2, `worker-a`…* *Reading my pull requests in Review…* PR #330 conflicts with `main`, and on PR #332 the code reviewer asks for changes. I'll mend both before I take a Task.
>
> **project-manager:** *Merging `main` into #320's branch…* I resolved one conflict in the report module, the checks pass, it's pushed, and I asked for its review again. *Fixing PR #332's blocking finding…* Fixed and pushed, and I answered its advisory finding in the body. Each gets its review again once its checks pass, and then waits for your landing.
>
> **project-manager:** *Taking the next ready Task…* No Task is ready for this clone. The checks of both pull requests have passed, so their reviews are next. I run up to 4 at once, which is the project's ceiling. *Starting the review of #320…* *Starting the review of #322 in the slots left…* All approve, so I'm ending the loop, and keeping the seat. Both merges are yours.
>
> **User:** Take over #325 too. It was `worker-b`'s, and its PR #340 is still in Review.
>
> **project-manager:** *Fetching #325's branch…* PR #340 of `worker-b`, the seat you released, is mine to mend from now on. It merges cleanly, and no reviewer has judged it yet, so its review is next. #325 stays with no owner, since a hand-over moves no claim between clones yet.

### Behind the scenes

- `pkit pm seats` marks seat 2 as this clone's, so `pkit pm take-seat`, with no name, takes it up. Its `role:` line reads `worker`.
- The clone's Task branches are `feat/320-export-csv` and `feat/322-csv-headers`, and `pkit pm show-issue` reads both Tasks in Review. `pkit pm show-pr feat/320-export-csv` reads `mergeable: CONFLICTING`. `pkit pm show-pr feat/322-csv-headers` reads a `CHANGES_REQUESTED` that is not marked stale.
- The conflict comes first. `git fetch origin`, then `git merge origin/main` on #320's branch, the conflict resolved, the checks run, and `git push` once `pkit pm seats` still marks the seat, then `pkit pm review-work 320` again, the command last run for it, so its review goes on without the person. Never a rebase or a force-push, since either rewrites the head the reviewers judged. The resolved conflict is an edit, so the person's landing reviews the new head, and they authorise it afresh.
- The fix round follows. `pkit pm show-pr feat/322-csv-headers --field review` gives the findings, and only the `[block]` one is fixed, on #322's branch. `pkit pm edit-pr 332 --body-file <file>` answers the `[advisory]` one in the body.
- `pkit pm next-task --yes` exits 5. It never offers #325, which is in Review, outside the pool (DEC-059 point 7). A released seat's pull request in Review is the person's to land or hand over, so the worker waits for the person to tell it. The reviews of its own two pull requests are still due, so the loop goes on with them, as in Scenario 13, and ends once they have.
- The person hands #325 over. `git fetch origin`, then `git checkout -B feat/325-csv-footer origin/feat/325-csv-footer`. From the next round on, step 1 of the loop reads PR #340 with the clone's own. `handoff-issue` does not move a claim between clones yet, so #325 keeps no owner.

## Scenario 15: Tasks that share a file planned as one

### Trigger

User invokes `project-manager` to plan work whose Tasks would change the same file.

### Preconditions

- The use-case point is off, as in Scenario 1, and the project declares no topology.
- An accepted record and the merged CSV writer settle every choice the work's Tasks would share, so the plan slices at once.
- The handoff note names four pieces of work under Feature #400 "CSV export", in Milestone 3, which is open, at Medium priority. Quoting fields that hold a comma, a header row and a footer with totals each change the writing loop already in the CSV writer, `export/csv_writer.py`. The help text for the export command changes only `cli/help.py`.
- #410 "Export writes dates in ISO form" is under #400, in Backlog under Milestone 3, at Medium priority. It has no branch. Its implementation notes name the CSV writer's writing loop as what it changes.

### Walkthrough

> **User:** Plan the CSV export work from the handoff note.
>
> **project-manager:** *Reading the handoff note…* *Naming the shared choices…* The export record and the merged writer settle each one, so I'll slice at once. Three of the four pieces change the CSV writer, and so does #410, which has not started. *Invoking critic on the proposed slicing…* Show me the full plan?
>
> **User:** Yes.
>
> **project-manager:** *Renders the slicing table.* #410 takes the quoting and the header row, retitled to name all three: one review can read them, and one build can finish them. The footer would not fit, so T1 holds it, after #410, and T2, the help text, goes at once. Approve, revise, or cancel?
>
> **User:** Approve.
>
> **project-manager:** Edited #410's body to hold the quoting and the header row, with a criterion each, and retitled it. Filed #415 (T1, after #410) and #416 (T2), both in Backlog under Milestone 3. Four changes to the writer became two.

### Behind the scenes

- Batch planning names the shared choices first. Each is settled, so the plan slices at once ([project-management:DEC-060-foundation-before-slices] point 1).
- The quoting, the header row and the footer each change what is already in `export/csv_writer.py`, and so does #410. So the four share a file ([project-management:DEC-066-fold-tasks-that-share-a-file] point 1). The help text names only `cli/help.py`, and shares a file with none.
- Built one at a time, the four would be four changes in a row, each paying the per-change cost. They are of one parent, #400, in Milestone 3 at Medium priority, so the plan folds them (DEC-066 point 2).
- #410 is in Backlog with no branch, so it has not started, and takes the work (DEC-066 point 4). Its classification, Milestone and state are what the plan would give the work, so the gate shows no difference. The work depends on nothing, so #410 gains no dependency. Had it started, its body would stay, and the work would be a Task after it.
- The footer would take #410 past what one review can read, so it is a Task of its own, T1. Its `## Dependencies` names #410, and says they share the CSV writer (DEC-066 point 3).
- The plan counts four issues before the fold, so DEC-029's threshold calls the critic (DEC-066 point 2).
- The gate shows the fold with the estimate: what #410 takes, its new title, and T1's place after it. The person may split the fold. No `gh` mutation happens before the approval.
- On approval, `pkit pm detect-state 410` reads #410 still in Backlog, and `git ls-remote --heads origin "*/410-*"` finds no branch. `pkit pm edit-issue 410 --body-file <file> --title "<title>" --yes` writes its new body and title, with a criterion for each piece it takes. Had it started since the gate, nothing would be written to it, and the agent would ask the user where the work goes.
- `create-issue` files T1 and T2, and `pkit pm promote-issue <N> --milestone 3 --reason "<the user's approval of the plan>"` schedules each.

## Scenario 16: A worker that keeps its slots full

### Trigger

A new session starts in the clone that holds the seat `worker-a`, with two pull requests waiting for their review and more Tasks ready.

### Preconditions

- The topology of Scenario 12, where the seat `planner` directs `worker-a`. The configuration sets no `subagents`, so the ceiling is 4.
- #341 and #342 are in Review, and the checks of each pull request have passed. Each review takes three reviewers.
- #344 is ready, at High priority. So are #345, under the Feature of #344 at Medium priority, and #347, elsewhere at High priority.

### Walkthrough

> **Operator:** Go on as the worker.
>
> **project-manager:** *Taking up seat 2, `worker-a`…* I run up to 4 at once, which is the project's ceiling. *Reading my pull requests in Review…* The checks of #341 and #342 have passed. *Starting the review of #341, its three reviewers at once…* *Starting the review of #342 in the slot left, its reviewers in turn…*
>
> **project-manager:** *Taking the next ready Task…* Started #344. *Building…* It needs a word from you: should the export keep the old column names? I put the question on #344, which waits for your answer.
>
> **project-manager:** *Taking the next ready Task, nearest #344…* Started #345. *Building…* Its pull request is ready for review.
>
> **project-manager:** My pace is now 2, set by the seat `planner`, under a ceiling of 4. Both reviews that run go on to their end. The review of #345 waits until a slot frees.
>
> **project-manager:** The review of #341 has ended, and all three approve. *Starting the review of #345 in the slot that freed…*
>
> **project-manager:** *Taking the next ready Task…* Started #347. *Building…*
>
> **Operator:** On #344: yes, keep the old column names.
>
> **project-manager:** I finish #347 first, since I build one Task at a time. *Building #347…* Its pull request is ready for review. *Going on with #344, before any new Task…*

### Behind the scenes

- `pkit pm seats` shows `pace 4, the ceiling` on the seat's line, `slots: 0 of 4 slots taken, 4 free` and `session: found`. The agent says its pace once, before its first subagent.
- What waits in flight comes first. `pkit pm review-pr 341 --parallel 4` takes three slots, since it has three reviewers. `pkit pm review-pr 342 --parallel 1` prints `slots: 1 at once, counted against pace 4, the ceiling (before it, 3 of 4 slots taken, 1 free)`.
- No slot is free now, yet the worker builds. A build in its own session holds no slot, and it builds one Task at a time.
- `pkit pm next-task --yes` takes #344 by priority, since no Task's work freed the worker yet. The question goes on #344 with `pkit pm comment-issue`, what is built is pushed, and `pkit pm renew-claim 344` at each round keeps the claim.
- `pkit pm next-task --yes --after 344` then takes #345, of #344's Feature, before #347, whose priority is higher.
- Meanwhile the planner's clone ran `pkit pm set-pace worker-a 2`. The worker reads it at its next round, where `seats` shows `pace 2, set by the seat planner` and `slots: 4 of 2 slots taken, 0 free`. It stops neither review, and says its new pace once.
- With no slot free, the worker starts no review, and waits for one to free. `review-pr` would refuse `--parallel 0` as a wrong cap, with exit 2. Run with no cap, it would exit 7: `no slot is free at pace 2, set by the seat planner: 4 of 2 slots taken, 0 free`.
- Once the review of #341 has ended, one slot of two is held. The review of #345 takes the other, before any new Task.
- The answer on #344 comes while the worker builds #347. It finishes #347, up to its pull request, and then goes on with #344 before it takes a new Task.
- Had `pkit pm renew-claim 344` exited 4 in some round, the claim on #344 would have lapsed or been lost. The worker would push nothing to #344's branch, and park its work with `git branch -m feat/344-rename-columns parked-344-rename-columns`. It would tell the operator, and go on with its other work. Step 1 of its next round finds no branch of #344's, and leaves #344 out, though it is still In Progress, until `next-task` gives it again.

## Scenario 17: A session with no seat, and the person's word on its pace

### Trigger

A person gives a session several Tasks to build, in a project that declares no topology.

### Preconditions

- The configuration sets no `subagents`, so the ceiling is 4.
- #360 to #364 are in Backlog, and none waits on another.

### Walkthrough

> **User:** Build #360 to #364, each up to its pull request.
>
> **project-manager:** I run up to 4 at once, which is the project's ceiling. *Starting builders for #360 to #363, each in a worktree of its own…* #364 starts once a slot frees.
>
> **User:** Run only two at a time.
>
> **project-manager:** Two at a time, for this session. The four builders go on to their end, and I start the next run once fewer than two are going.
>
> **User:** On second thought, go up to eight.
>
> **project-manager:** I can go back up to 4, and have. More than that takes a change to `subagents` in the project's configuration, which counts once it merges. Do you want a Task for it?

A session whose commands cannot tell its calls says so in its first line:

> **project-manager:** I run up to 4 at once, which is the project's ceiling. The commands cannot tell my calls in this session, so I keep the count myself. *Starting builders for #360 to #363…*

### Behind the scenes

- `pkit pm seats` says that the default branch declares no topology, and prints `ceiling: 4`. The agent reads it once, before its first builder.
- The four builders are dispatched through the harness's own tools, so no command counts them, and `seats` still shows `slots: 0 of 4 slots taken, 4 free`. The agent takes them off itself, and so passes no command a cap past what is left.
- A second session in the clone would read the same 4 free, since `seats` shows no builder this session dispatched itself. It takes them off only where it knows of them.
- `land-work` counts none of the four builders either, and takes no cap. So while one runs, the agent starts a pull request's review with `review-pr` and its cap, and `land-work` then finds the verdicts fresh.
- Had the configuration set `subagents: max`, `seats` would print `slots: 0 slots taken, and no bound on more`, and the agent would leave the cap out.
- The person's word lowers the pace for this session alone, and stops no builder. Their word raises it no further than the ceiling.
- The session takes the Tasks the person gave it, and no other. A pull request's review goes ahead of #364's builder.
- In the last turn, `seats` printed `session: none found`. The agent counts each of its runs for the rest of the session, reviews among them.
