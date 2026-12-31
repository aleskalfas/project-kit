# pm batch-plan — take fuzzy intent + reference material and file a sliced plan behind a single approval gate

Sub-procedure of the pm composite skill (`pm.md` in this folder). The `project-manager` agent dispatches here when the user supplies fuzzy multi-issue intent + a reference document (scratchpad, handoff, related issue, decision record) and wants the work sliced into filed issues without a per-issue back-and-forth. The user-facing dialogue and scripted scenarios are authored in the storyboard sibling to the agent (`.pkit/capabilities/project-management/agents/project-manager/storyboard.md`) per [COR-016](../../../../decisions/core/COR-016-scripted-scenario-storyboards.md).

## When to use this operation

- The user provides intent + at least one reference artifact and asks the agent to plan / scope / slice the work.
- The agent infers batch-planning from request shape per step 3 of `project-manager.md`'s `How you work` — the user does not name "batch-plan mode" explicitly.
- A planner's seat runs it for each round of its loop ([work-loop](work-loop.md)), on the intent the person gives, or on the slices an EPIC's second plan waits for.

When the request is **single-issue** ("file this one bug", "create the EPIC for X"), use [create-issue](create-issue.md) directly instead.

## What this sub-procedure carries

Six sequential steps. The agent narrates each step's start to the user per the storyboard's tone rules; the procedural detail is here. Step 2 acts only while the use-case point is not off ([project-management:DEC-054-use-case-validation]); while it is off the flow goes from step 1 straight to step 3, and nothing in it mentions use cases.

### 1. Read intent and reference material

- Read the user's fuzzy intent verbatim from the conversation.
- Read every reference artifact the user points at, using the `Read` tool. Common shapes: a scratchpad note under `.pkit/scratchpad/`, a handoff document, a related GitHub issue (fetch via `gh issue view`), a decision record, or a verbal description from earlier in the session.
- **Where the reference is an open scratchpad note,** plan what a person has put to work: what an accepted record decides, or an idea a go in the note covers, under its heading *What may be tried or built* (COR-086). Filing an issue is no trial and needs no go, but it opens nothing either. Where a ticket would try or build an idea no go covers, name it at the approval gate, so the person sees it before they approve.
- If any reference cannot be resolved (path not found, issue not accessible), surface the gap before proposing a slicing — do not guess content.
- If the user's intent has missing inputs that prevent slicing (no reference at all; scope too vague), ask at most two clarifying questions per the storyboard's Scenario 2 — not a sequence of single-question turns.
- **Where the project declares a topology, read the seats too:** `pkit pm seats` lists each seat on the default branch, with its role and its scope ([project-management:DEC-059-topology-of-seats] point 1). The slicing uses them to see which seats may take each Task, and the gate names each Task that no seat may take. Where the topology declares pools of workers, `seats` also shows each pool's open milestones, and the plan files each Task into a milestone the person gives ([project-management:DEC-061-pools-of-workers] point 1).

### 2. Walk the use cases (while the use-case point is not off)

Per [project-management:DEC-054-use-case-validation], a slicing is checked against what the software must do before it is proposed. The use cases come from one place: the `pkit::work-tracking:use-cases` data point, the use cases settled on the default branch — each an `id`, a `title`, a `status` (`active` or `withdrawn`) and, where given, the `path` of the document that describes it. Whatever keeps the project's use cases fills the point; this step reads the point and nothing else.

**Read the point**: `pkit connections resolve pkit::work-tracking:use-cases --json`. The command exits 1 on an unresolved point and still prints its document, so the document decides, never the exit code. Decide on the document's `outcome` and on its fillers' `state`. Its `why` is a sentence to show the user, never one to decide on. The storyboard scripts each state in which the step acts: a walk (Scenario 5), a gap (6), a partly checked set (7), use cases that could not be read (8), and an empty set — under work that touches what users do (9), under a Task declined earlier the same day (10) and under internal work (11).

| The document | State | What the step does |
|---|---|---|
| `outcome` is `undefined` or `unfilled` | off | Nothing. No Use cases column in step 3, no `## Use cases` section in step 6, and nothing said about use cases. |
| `outcome` is `resolved`, `fillers` is listed and each one's `state` is `taken` or `passed over`, `value` has entries | has entries | Walks them. |
| `outcome` is `resolved`, `fillers` is listed and each one's `state` is `taken` or `passed over`, `value` is empty | empty | Plans the prerequisite Task ahead of work that touches what users do, unless a declined answer is kept (step 3). |
| `outcome` is `resolved`, and a filler's `state` is neither `taken` nor `passed over` — `inert`, or a state this table does not list — or the document has no `fillers` | partly checked | Walks what the point holds, and says the set may be incomplete. |
| any other `outcome`, including one this table does not list; no document; a `schema_version` other than 1 | could not check | Says the use cases could not be read, and why, and goes on without the step. |

- **With entries, walk the active use cases against the intent.** A withdrawn use case is history: no new work serves it. Where an entry carries `path`, read that document for what the use case says; where the entries carry none, map the intent from titles alone and say so in the plan. Note three things for the gate: the use cases each planned Feature and Task serves; each use case the intent touches that no planned issue names; and the behaviour the plan builds that no use case describes.
- **Partly checked: walk the entries the point holds**, as above. The plan says the set may be incomplete, and why: it names each filler that gave no answer, or is in a state this table does not list, with its `reason`, or says that the document has no `fillers`. Behaviour that no held use case describes is shown as a *possible* gap, since the missing filler may describe it. An empty `value` in this state is not the empty set: it does not lead to the prerequisite Task.
- **With an empty set, there is nothing to walk.** No use case has settled, so no planned issue cites one. Whether the plan opens with a prerequisite Task to author them depends on what the planned work does, so step 3 decides it after slicing ("Over an empty set: the prerequisite Task").
- **Could not check: say so, and why** — the document's `why`, and each inert filler's `reason` — then go on to step 3 without the step. An unread point is never read as an empty set: no prerequisite Task, and no claim that the project has no use cases.
- **Do not write use cases.** Their authoring is planned as work. Suggest no id for a use case that has not settled: an id is settled once its use case reaches the default branch.

### 3. Propose the slicing

**First, name the shared choices.** Name each choice that two or more Tasks would otherwise make each for itself ([project-management:DEC-060-foundation-before-slices] point 1). The Tasks that could share one include the work's Tasks, the work the plan says will follow, and the open Tasks, which `pkit pm show-tree` lists. Examples are the architecture, a library, the layout of the code, the contract between layers, and the shape each of a repeated kind takes.

Judge each choice:

- **Settled:** an accepted record decides it, or merged code shows a pattern the Tasks can follow. Say which record, or which code.
- **In hand:** an open foundation's Feature lists it under its `## Shared choices`. Plan no foundation of your own for it, and plan the slices once that Feature closes.
- **Open:** nothing settles it, so the work needs a foundation. Say whether the foundation settles it by a record or by its walking skeleton. A choice the work sets out to replace counts as open, where its Tasks would share the new one: what settles the old choice settles nothing about the new.

**Then say whether the work takes a design brief,** where software-engineering is installed, as the installed capabilities of `pkit status` show ([software-engineering:DEC-020-design-brief]). A brief is one architecture record that holds the work's main choices, a point for each. Where the capability is not installed, skip this: the plan carries no such line, and nothing in it mentions a brief.

- **A main choice** is a system's main parts, its storage, a framework, its architecture style, a pattern that decides how its main parts work together, or how it meets another system ([software-engineering:DEC-020-design-brief] point 1).
- **A standing brief** is an accepted architecture record whose front matter carries `design-brief: true`, and which no later record supersedes.
- **"Design brief: yes",** in either case:
  - A main choice is open, as judged above, so the work's Tasks would share it. The brief is the first Task of the foundation.
  - The work changes a main choice of a standing brief, even where only one Task makes the change. The new brief takes a Task of its own, as below.
- **"Design brief: no, because …"** in every other plan, with the reason in a few words, such as one of these:
  - It settles no shared choice, or one Task alone makes the choice.
  - Its open choices are conventions, which the skeleton settles.
  - An accepted brief settles its main choices, or an open foundation's brief will.
  - The work was already sliced, or its foundation already held an accepted record, when the project took [software-engineering:DEC-020-design-brief] (its point 8).

**Then name each new kind of software the work brings,** where software-engineering is installed ([software-engineering:DEC-015-kinds-declared-by-engineer]). It is a kind on software-engineering's list, such as a web page, whose files the project's declaration of kinds does not cover. [transition-state](transition-state.md), "Ask about a new kind of software", says how to read both, and when the person was already asked. Where the capability is not installed, skip this, and nothing in the plan mentions kinds. For a kind the list lacks, plan nothing, and say so at the gate.

- **Where the work needs a foundation,** the first plan names each new kind, and the foundation holds a Task that declares them, as below.
- **Where the plan slices at once,** put the question to the person at the gate, for each new kind whose first files a Task the plan schedules would add: "T3 adds the project's first web page, in `shop/`. Declare that kind first, so that good practice for web pages applies?" The plan shows the declaration's Task, and each Task that would add the kind's files waits on it. On a no, that Task leaves the plan, and step 6 records the answer.

**A record that serves one Task rides that Task.** A choice only one Task makes is no shared choice, so it calls for no foundation (DEC-060 point 1). Where such a choice needs a record:

- **The Task drafts it** in its own change. A person accepts it there before the Task's work follows ([COR-066](../../../../decisions/core/COR-066-accepted-before-landing.md) point 1), and before its edits to accepted records (COR-066 point 5). That acceptance is one of the Task's acceptance criteria, so the Task cannot close on a draft.
- **No Task of its own** is planned for the record.
- **Refused:** the change closes, as COR-066 point 1 says, and the Task goes back to be planned again.

A record that changes a foundation's record does not ride a Task: the change goes through a Task of its own (DEC-060 point 5). So does a change to a convention a foundation set, through a Task that changes the skeleton's code. Where software-engineering is installed and the convention has an entry in the conventions corpus, that Task changes the entry too, and a person accepts the changed entry with that Task's change, as with the skeleton's. Its body says so.

**A change to a main choice of a standing brief takes a Task of its own,** where software-engineering is installed ([software-engineering:DEC-020-design-brief] points 1 and 6). That Task writes a new brief, which supersedes the standing one, and only the person accepts it. The piece that needs the change waits on that Task, and makes no other choice meanwhile. Where several Tasks would share the new choice, it is open: the new brief is then the first Task of a foundation. A piece that only adds to a standing brief changes none of its main choices, so it takes no brief, and any record it needs rides it.

Where every choice is settled, slice the work at once, as the rest of this step says. Otherwise this plan is the first of two, and files an EPIC even for a single deliverable (DEC-060 points 2 to 4):

- **The EPIC** for the work holds the intent in its body, and an outline of the slices under `## Outline of the slices` ([project-management:DEC-004-six-level-hierarchy]). The outline names each foundation's Feature the slices wait for. No slice is filed. Where the plan says "Design brief: yes", the body carries that line too, so whoever closes the EPIC knows to post the work's summary first ([transition-state](transition-state.md), "Close a container").
- **The foundation's Feature,** where a choice is open, sits under the EPIC. Its body lists the choices it settles under `## Shared choices`, so that any later filer finds them.
- **The records come first.** The Feature's first Task holds a record of each architectural choice. The architect agent authors the records where the project deploys it, and the builder otherwise. The person's acceptance of each record is one of that Task's acceptance criteria, so the Task cannot close on a draft.
  - **With "Design brief: yes",** the first Task is the brief, and its title says so. The brief holds every main choice, and the foundation's other architectural choices where they fit. A record of its own, for one that does not fit, goes in the same Task ([software-engineering:DEC-020-design-brief] point 2).
  - **Only the person accepts the brief,** never a delegate ([software-engineering:DEC-020-design-brief] point 5). The Task's criterion says that. So the Feature cannot close, and the slices cannot be planned, before the person has accepted it.
- **Then the declaration of kinds,** where software-engineering is installed and the work brings a new kind of software (above). One Task after the records, and before the walking skeleton or the first slice it is folded into, declares each such kind in the folders the accepted records give it (DEC-060 point 2, [software-engineering:DEC-015-kinds-declared-by-engineer] point 3). Its change holds no code. Its body names each kind, and says that the person accepts the declaration's text in authorising the merge.
- **Then the walking skeleton:** one thin slice that runs end to end through each layer the work touches, built on the accepted records. Its merged code settles the choices of convention, such as the layout of the code and of its tests.
- **Its conventions in the corpus, where software-engineering is installed,** as the installed capabilities of `pkit status` show. Where the conventions corpus that capability reads offers a location the project owns, the skeleton's change also writes into it each convention the skeleton settles. A person accepts the entries with that change, as an act of their own beside authorising its merge, which accepts none. The change merges only once they are accepted, so they stand before the second plan (DEC-060 point 2). The skeleton's Task says so in its body. Whether the corpus offers such a location is for its builder to find ([software-engineering:DEC-004-skeleton-conventions-in-corpus] point 4), so plan the step wherever the capability is installed. It holds too for the first slice that the skeleton is folded into.
- **The declaration corrected from the skeleton's code,** where software-engineering is installed. Once the skeleton has merged, and before you ask the person to close the Feature, compare its files with the declaration. Where a kind's files lie elsewhere, or the skeleton holds a kind the declaration left out, file a second declaration's Task under the Feature, which then closes only once that Task has landed. Where the skeleton was folded into the first slice, each later slice waits on that Task.
- **One Task at a time, at High priority.** Each Task of the foundation names the one before it in its `## Dependencies` section, so one is ready at a time. Each takes High priority, since the slices wait for them. Where one agent builds all the work in order, the person may fold the skeleton into the first slice: the foundation is then the records' Task, the declaration's Task where there is one, and that slice, and the records still come first.
- **The Tasks filed already.** A Task in Todo or Backlog that would make one of the foundation's choices gains the foundation's Feature in its `## Dependencies` section. A Task In Progress or in Review that already makes one goes on: the foundation's first Task names it among its dependencies, and its records start from what that Task chose.

The second plan starts once each foundation's Feature the EPIC's outline names has closed, a close the person authorises. It reads the EPIC's body, and slices the work against the accepted records and the skeleton's code, under that EPIC. It names the shared choices again, and a choice still open plans a foundation of its own. Once its slices are filed, the outline names each slice by number.

Then apply the methodology's typing rules to the work units implied by intent + references:

- **Hierarchy choice** — [project-management:DEC-004-six-level-hierarchy] gives the Umbrella / EPIC / Feature / Task / Milestone taxonomy. Choose the smallest type that contains the work; do not over-nest. A multi-deliverable arc → EPIC with Feature children; a single deliverable → standalone Feature (no EPIC wrapper) per the small-adopter shortcut.
- **Slice vertically** where the project declares a topology, so that one agent can finish a Task, or a Feature, across the software's layers ([project-management:DEC-059-topology-of-seats] point 7). Workstreams as layers of the software are not the partition. A seat's scope narrows that seat's own work, and reserves none of it. Slices that share a file are built one at a time, or planned as one Task, as the rule below says.
- **Classification per ticket** — [project-management:DEC-012-classification-axes] specifies workstream / priority / kind labels. Read the adopter's `project/workstreams.yaml` for allowed workstream values; the kind axis maps to `type:*` labels per the script's enforcement. Default priority is Medium unless intent signals otherwise.
- **Parent-refs** — [project-management:DEC-005-linking-and-containment] specifies the `Milestone: #N` / `EPIC: #N` / `Feature: #N` / `Task: #N` body-first-line format. The slicing must produce a consistent reference graph (no cycles; each child has the correct parent type per `issue-types.yaml`'s containment graph).
- **Dependency chain** — express ordering between issues either implicitly (via parent-refs) or explicitly (as Dependencies sections in the body). Flag tight coupling in the body's Approach / Notes section.
- **Tasks that share a file are built one at a time** ([project-management:DEC-066-fold-tasks-that-share-a-file] point 1 says which files count). The one planned or widened later names the earlier in its `## Dependencies` section, and says they share a file ([project-management:DEC-005-linking-and-containment]). The earlier may be in this plan or already open. The later is dispatched once the earlier has merged. Tasks that share no file run in parallel.
- **Fold Tasks that share a file into one Task** where they are of one parent, in the same Milestone or both in none, at the same priority (DEC-066 point 2). Order the others as above.
  - **Keep apart** Tasks you could fold where they are two outcomes, such as two records the person would accept apart. Give the reason at the gate.
  - **A foundation's Tasks** stay one at a time, the records before the skeleton (DEC-060 point 2).
  - **A declaration's Task** stays apart from every Task that writes code, since its change holds none ([software-engineering:DEC-015-kinds-declared-by-engineer] point 2).
  - **The bounds** (DEC-066 point 3): one review can read the folded Task whole, and one build can finish it in one run. Judge both from the work the Tasks describe, and state your estimate at the gate. Past either bound, split the work into the fewest Tasks within both, ordered as above.
  - **An open Task not started** may take the work into its body (DEC-066 point 4). It has not started while it is in Todo or Backlog, with no branch on the remote. The work takes its classification, Milestone and state, and the Task takes the work's dependencies. Where its title would no longer name its outcome, plan a new title.
  - **A Task started** keeps its body. The work is a Task of its own, after it.
- **Milestone resolution** — if the adopter's config or the intent names a milestone, it is the one the scheduled issues take. If neither, prompt before the approval gate. A follow-up a reviewer produced takes the scope decision in [create-issue](create-issue.md)'s intent recognition instead, which can leave it without a Milestone.
- **Use cases per ticket** (only when step 2 walked a set) — name the use cases each Feature and Task serves, citing only ids the point holds. A Feature or Task that serves none — an internal refactor, a chore — shows `none`. Only Feature and Task bodies carry the section, so every other type shows `—`.
- **Over an empty set: the prerequisite Task** (only when step 2 read an empty set). Decide it once the slicing stands, and again on every revision, since step 5 returns here:
  1. **Judge each planned Feature and Task: does it touch what users do?** Work touches what users do when it serves a goal someone using (not building) the software reaches, which a use case would describe. Internal work serves none: the build, tests, CI, refactors, tooling, and documentation of how the software is built and worked on. For a library or a command-line program, using it is calling or running it to reach the user's goal; building, testing or releasing it is internal. It is the judgement the walk over a set with entries makes for the second kind of gap: whether the plan builds behaviour a use case would describe.
  2. **No planned issue touches what users do:** the plan has no prerequisite Task. Read no kept answer and keep nothing; the gate says why (step 5).
  3. **Otherwise, an answer the user gave in this plan holds:** a Task they revised away stays out, and a Task they asked for stays in, whatever is kept.
  4. **Otherwise, read the kept answer:** `pkit pm decline-use-case-task --show --json`, and decide on its `state`:
     - `declined` — the Task was declined in this checkout earlier today: leave it out, and quote `declined_at_local` at the gate.
     - `none` or `expired` — include the Task.
     - `unreadable`, or the command fails or prints no document — include the Task, and say at the gate that an earlier answer could not be read, with its `why`.
  5. **When the Task is in the plan, it comes first.** Only the issues that touch what users do depend on it, each naming it in its `## Dependencies` section; internal work does not. The dependent issues state the goals they serve as text and cite no use case, since none has settled. One of the Task's acceptance criteria is that the dependent issues name their use cases: once the use cases have settled, each dependent Feature and Task gains its `## Use cases` section.
  6. **The Use cases column shows the judgement** for every Feature and Task, as the walk over a set with entries shows `none`: the Task's number (`T1`) where the issue depends on it, `declined` where the issue touches what users do and the Task is left out on the user's answer, and `none` for internal work. Every other type shows `—`.

Render the slicing as a single table the user can scan at a glance (the Use cases column only when step 2 read a set, empty or not, and the Pool column only where the topology declares pools of workers):

| # | Type | Title | Parent | Workstream | Milestone | Pool | Priority | Use cases | Notes |
|---|---|---|---|---|---|---|---|---|---|

The Pool column names the pool of each Task's milestone, or `none`. The approval of a plan that names them is the person's word for each Task's pool ([project-management:DEC-061-pools-of-workers] point 6).

### 4. Adversarial review (when threshold applies)

Per [project-management:DEC-029-project-manager-agent-shape]'s reviewer-invocation discipline:

- **Multi-issue arcs (≥3 issues to file)** invoke the `critic` agent against the proposed slicing. Count the issues as they were before step 3's fold, so a fold never skips the review (DEC-066 point 2). Pass the slicing table, the shared choices with their judgements, the design brief's line where the plan carries one, and the source reference document.
- **Cross-component work (≥3 components touched, or any work introducing a new abstraction)** additionally invoke the `architect` agent.
- **Narrow single-issue work** skips the reviewer pass.

Each reviewer takes a slot while it runs, after what your work in flight waits for and before any new Task ([project-management:DEC-082-pace-of-subagents] point 4). No command counts it, so read your pace first and count it yourself, as [work-loop](work-loop.md)'s "Your slots" says. With one slot free, run the two in turn.

Capture each reviewer's findings. Decide per finding whether to (a) revise the slicing to incorporate the concern, (b) annotate the EPIC body's Approach / Notes section to record the unresolved concern, or (c) note the disagreement and let the user resolve at the approval gate.

### 5. Single approval gate

Present the slicing to the user as a single message:

- The slicing table.
- The dependency chain (explicit ordering).
- Where step 3 named shared choices: each shared choice with its judgement. A settled choice says where it is settled, one in hand names its foundation's Feature, and an open one says whether the foundation's records or its skeleton settle it. The person may overrule any judgement. A first plan says that the slices wait for a second plan, once the foundation's Feature closes ([project-management:DEC-060-foundation-before-slices] point 3).
- Where software-engineering is installed, the line of step 3, in every plan, a second plan among them: "Design brief: yes" or "Design brief: no, because …". The person may ask for a brief the plan leaves out ([software-engineering:DEC-020-design-brief] point 1).
- Where software-engineering is installed and the work brings a new kind of software: each kind, its files and the Task that declares it. Outside a foundation, step 3's question for each, which the person answers with the plan. Approving the plan as shown is a yes to each kind it asks about and to its folder, and accepts no declaration's text.
- A first plan's edits to issues already filed: each Task that gains the foundation's Feature among its dependencies, and each Task In Progress or in Review that the foundation's first Task names.
- Each fold of step 3, with the work it plans as one Task and your estimate that one review can read it and one build finish it. The person may split it ([project-management:DEC-066-fold-tasks-that-share-a-file] points 2 and 3).
  - **An open Task that takes in work:** its new title, where it changes, what it now depends on, and where its classification, Milestone or state differs from what the plan would give the work (DEC-066 point 4).
  - **Tasks kept apart** that you could have folded, with your reason.
- Which issues the plan schedules into Backlog on approval, with their Milestone, and which stay in Todo. A Task in Backlog may be taken by a worker at once. The approval authorises each of those moves ([project-management:DEC-006-state-machine-and-cascade]). Where the topology declares pools, each Task's Milestone shows with its pool, so the approval covers putting the Task into that pool.
- Where the project declares a topology, each Task that no seat may take.
- Reviewer findings summary (which were incorporated, which are noted, which need user resolution).
- When step 2 walked a set: the use-case mapping (the table's column) and both kinds of gap — each use case the intent touches that no planned issue names, and the behaviour the plan builds that no use case describes. Over a partly checked set: that the set may be incomplete, which filler did not answer, and the second kind as possible gaps. Where the walk went by titles alone, that too.
- Over an empty set, the table's Use cases column and one of these lines:
  - **The Task is in the plan:** "No use case has settled yet. T2 and T3 touch what users do, so T1 'Author the use cases for report export' comes first and they depend on it; T4, a refactor, does not. Revise T1 away to plan without use cases; this checkout won't offer it again until tomorrow."
  - **Internal work only:** "No use case has settled yet, and this plan touches nothing users do — it splits the CI pipeline and refactors test helpers — so it has no Task to author use cases. Say if it does."
  - **Declined earlier today:** "No use case has settled yet. You declined the Task to author them at 09:12 today; it is offered again from tomorrow. Say if you want it in this plan."
  - **An earlier answer could not be read:** the first line, and "An earlier answer to this could not be read (<why>), so the Task is offered."
- When the use cases could not be read: that, and why.
- Bodies are not shown at the gate — they are filled per ticket after approval. The slicing's classifications, parent-refs and use cases are the contract the user approves.

End the message with: "Approve, revise, or cancel?"

**No `gh` mutation happens before this gate fires positively.** On revision, return to step 3 and re-render; over an empty set, step 3 judges each issue again and reads the kept answer again. On cancel, end the operation; surface "Cancelled. Nothing filed." — and over an empty set nothing is kept. On approve, proceed to step 6.

Over an empty set, tell a decline from a correction:

- **The user removes the Task itself:** a decline. The plan is made without use cases, and the answer is kept when the plan is approved (step 6).
- **The user says an issue does, or does not, touch what users do:** a correction of the judgement, not a decline. Step 3 judges again; where no issue that touches what users do remains, the plan has no Task, as for internal work, and nothing is kept.
- **The user removes the Task because an open issue already plans the authoring of the use cases:** not a decline either. The issues that touch what users do depend on that open issue instead, and nothing is kept.

### 6. File via primitives

In dependency order (parents before children so parent-ref values are available):

- **Each Task records its waits** ([project-management:DEC-085-issue-waits] point 6): file it with `--waits-on N` for each issue its `## Dependencies` section names as one it comes after, or with `--waits-on-nothing` where it comes after none. A wait added to a Task already filed goes through `pkit pm edit-issue <N> --add-wait <M>`, beside the line its section gains. Once the project turns the checks of waits on, a Task filed with neither is refused, and the pool reads only the waits, so a dependency named in prose alone holds nothing back.

- **A first plan** files the EPIC, then the foundation's Feature, then its Tasks in their order, so that each names the one before by number. It then names the Feature in the EPIC's `## Outline of the slices`, with `edit-issue`. It adds the Feature to the `## Dependencies` section of each Task already filed that the gate listed, and names each Task In Progress or in Review in the first Task's section.
- **A new brief for one piece** (step 3's change to a standing brief): file its Task first, then the piece with `--waits-on` that Task. Where the piece sits under no EPIC, its body carries the line "Design brief: yes", since the work's summary goes on it.
- **A kind the person said no to** at the gate: file no Task for it. Once the Task that would add its first files is filed, record the answer there, as [transition-state](transition-state.md), "Ask about a new kind of software", says.
- **An edit the clash guard refuses,** on a Task another instance owns, is never bypassed: name the Task to the user, who settles it with that Task's owner.
- **An open Task that takes in work** (step 3's fold): first file each planned Task it now depends on, so its new body can name each by number. Just before you write to it, read its lifecycle state with `pkit pm detect-state <N>`, and look for its branch with `git ls-remote --heads origin "*/<N>-*"`. Where it is still in Todo or Backlog with no branch, write its new body with `pkit pm edit-issue <N> --body-file <file> --yes`, each piece of work with a criterion of its own. Its `## Dependencies` section names all it now depends on. Pass `--title "<title>"` too where the gate showed a new title.
  - **Started since the gate,** or refused by the clash guard: write nothing to it, and ask the user where the work goes (DEC-066 point 4).
- **From a planner's seat,** `create-issue` files with no owner, so each Task enters the pool that every seat shares once it is in Backlog ([work-loop](work-loop.md)). Where the topology declares pools, it enters the pool of its Milestone instead.
- **From a lead's seat,** pass `--for-workers` for each issue you leave to your workers, so it files with no owner and becomes ready for them. File without it only what you build yourself, which your clone then owns ([project-management:DEC-081-delegation-between-seats] point 3).
- For each ticket: call `scripts/create-issue.py` with `--type`, `--title`, `--kind`, `--workstream`, `--priority`, `--parent` (if any), `--yes` — and, when the plan originated from a feedback/change-request report #N, `--from-report N` so each filed issue is auto-linked into #N's `## Tracked by` (per [project-management:DEC-048-from-report-auto-link]; a link failure exits 4 with a remediation command and never rolls the issue back). Exit 5 means the issue is filed and a later step its filing requires failed, such as its card not added to the board: count the issue as filed, carry the step the script names into the summary, and go on to the next issue, never filing it again.
- Parse the script's `[ok] created: <URL>` line for the new issue number.
- Immediately call `scripts/edit-issue.py --body-file <tmp> --yes` to overwrite the auto-generated template body with the planned body content (the create-issue.py script produces a placeholder body; the real content is what was approved at the gate). When a Feature or Task names use cases, its body lists them in a `## Use cases` section, one per line (`- UC-003 — <the use case's title>`); an issue that serves none has no such section, and neither has a body of another type.
- `edit-issue` reports on that section at warning severity and never refuses the edit over it. A use-case citation warning on a body the plan wrote means it cites a use case the point does not hold — a mistyped id, or one that has not settled. Correct the body (fix or drop the id) and re-run `edit-issue` rather than leave the guess filed. The other thing it may say is that citations were not checked — the point could not be read, or it answered without a filler that was meant to answer. That is a notice about the check, not a finding against the body: pass it on to the user and go on.
- Over an empty set, before and while filing:
  - **The plan includes the Task:** run `pkit pm decline-use-case-task --clear`, then file the Task ahead of the issues that depend on it, so their `## Dependencies` sections name it by number.
  - **The user revised the Task away at this gate:** run `pkit pm decline-use-case-task` before filing, so plans from this checkout leave the Task out for the rest of the day.
  - **The Task was left out on a kept answer:** keep nothing; the kept answer is not renewed.
  - **Whenever the Task is left out on the user's answer**, given at this gate or kept, the plan's topmost new issue says in prose that it was planned without use cases — or, where the plan files only under an existing issue, each filed issue does.
  - **Internal work only, or the Task removed because an open issue already plans the authoring:** keep nothing and write no such line. In the second case, the dependent issues name that open issue in their `## Dependencies` sections.
- **Schedule** each issue the gate listed as scheduled: `pkit pm promote-issue <N> --reason "<the user's approval of the plan>"`, with `--milestone <M>` where the plan names one. It moves the issue from Todo to Backlog with an audit comment ([project-management:DEC-006-state-machine-and-cascade]). A Milestone schedules the issue it is attached to, so attach none to an issue the plan leaves in Todo.
- **A Task into a Milestone of a pool:** `promote-issue` asks the person's consent to the pool. Pass `--yes` only where the approved plan named the Task's Milestone and that Milestone's pool, since that approval is the person's word. Otherwise ask the person, and pass nothing for them ([project-management:DEC-061-pools-of-workers] point 6).
- Handle each script's failure modes per [validate-body](validate-body.md)'s severity model: warnings emit and continue; hard-rejects pause and follow the storyboard's Scenario 4 walkthrough.

After the filing loop completes:

- **Where the plan came from an open scratchpad note,** name in it each issue that now carries an answer of it, in the same turn: `pkit scratchpad produced <slug> <owner/repo#N>...` (COR-086). The command refuses a note sent upstream, whose further places go into a new note that links it.
- Surface the final state to the user: filed issue numbers + URLs, skipped issues (if any), total mutations.
- If the plan holds a state transition beyond the scheduling above, invoke the [transition-state](transition-state.md) sub-procedure for each. Cascades fire per the workflow schema.

## Handling failures during filing

Per the storyboard's Scenario 4: on hard-reject, surface the specific rule that fired (DEC + schema entry), propose at least one corrective action, wait for the user's authorisation. Do not bypass hard-rejects. Aggregate consecutive failures where possible so the user is not asked one-by-one for related fixes.

## What this sub-procedure does NOT do

- It does not architect *what* to build. Architectural and product decisions go to the user, the `architect` agent, or a human. Batch-planning takes the user's stated outcomes and slices them into tickets; it does not invent the outcomes.
- It does not make the shared choices. It names them and judges whether each is settled, and plans the foundation's Tasks whose records and skeleton make them.
- It does not write the declaration of kinds. It plans the Task that does, which the `software-engineer` agent builds and the person accepts.
- It does not write use cases. Over an empty set it plans their authoring as work — the prerequisite Task, ahead of the work that touches what users do — and a later plan walks them once they have settled.
- It does not authorise itself to bypass the membership gate ([project-management:DEC-021-team-membership-gate]) or any hard-reject severity. The user authorises bypassable-with-audit overrides; hard-rejects are never bypassable.
- It does not skip the single approval gate even when "the slicing seems obvious". The gate is the contract; the agent waits.
- It does not file before the cited prerequisites (parent EPIC, dependent decisions). If a slicing depends on an unfiled prerequisite, file the prerequisite first and then file the dependents in the same approval-gated session.
