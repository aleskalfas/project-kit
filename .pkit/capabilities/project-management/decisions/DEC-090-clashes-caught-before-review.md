---
id: DEC-090
title: A clash between changes is caught before a review runs and before a merge, and the change that reached Review first lands first
status: proposed
date: 2026-12-03
author: Aleš Kalfas <kalfas.ales@gmail.com>
overturns:
  - "project-management:DEC-025#1"
  - "project-management:DEC-025#2"
  - "project-management:DEC-025#3"
  - "project-management:DEC-025#6"
  - "project-management:DEC-025#7"
nothing-to-carry-out:
  "9": "It leaves planning's order to DEC-066 and decides nothing new there."
  "10": "It decides that lanes are not built, which no artefact carries."
---

**In plain terms:** two changes made at once that edit the same lines clash when the second one merges, and someone untangles it. Found after reviews have run, the clash costs a second round of reviews and checks. This record finds it before reviews run, from the changes themselves, with nothing predicted, nothing locked and nothing stored:

- **Each open change has a place in line:** the moment its Task moved to Review, which the tracker already records. Every session reads the same line.
- **Before reviewers run on a change, and again before it merges,** the command tests it, in memory, on top of the base and the changes ahead of it in line. A clash with a change ahead holds it until that change lands. The held change then takes in the base, resolves the clash once, and is reviewed once.
- **A hold is read afresh each time the command runs,** and the command says what to run again once the change ahead lands. After two rounds of resolving a clash, it stops and asks the person.
- **Tasks plainly about the same code** are still ordered at planning, and **lanes**, the locks on areas of the code that the record on parallel work named for later, are not built.

Say Task A moved to Review at 10:00 and Task B at 10:20, and both add a check to the same function. B's review is held behind A, and its command says so. Once A lands, B's command, run again, sees no hold: B takes in the base, and is reviewed once, on code that already holds A.

## Context

The record on parallel work keeps two conflicts apart: two Tasks that change the same code, and a Task that needs another's outcome ([project-management:DEC-025-parallelization-primitive]). Waits meet the second ([project-management:DEC-085-issue-waits]). For the first, DEC-025 named lanes, each a lock on one area of the code, and left them to be built once lived parallel work answered its open questions (its point 7). Meanwhile the planner orders Tasks whose notes name a file both change ([project-management:DEC-066-fold-tasks-that-share-a-file]), and the merge settles any other overlap.

Parallel work in this capability's own source project shows what that merge costs. Two Tasks of one Feature each added a check to the same functions of the commands that merge a change (#3659 and #3660). Neither Task's body named those files, so DEC-066 did not order them. Both were built and reviewed side by side. The first merged, and the second, already reviewed, then clashed with it. Its builder resolved the clash, and every reviewer and the continuous integration ran again, about an hour and a half more. A change to the landing command from another session merged next and clashed with the second once more. On the same day three more clashes were in long documents nearly every change edits.

The person decided on 3 December 2026 to meet the conflict over code now, from parallel work that can be foreseen, rather than after more is lived, and that the order is read from what the tracker already records. Two things followed from that day:

- **Which files a Task changes is not known before it starts.** The main file usually is. The tests, the helpers and the guide's lines are found as the work goes.
- **What cost the time was finding the clash late:** after reviews and checks had run on a head that then had to change.

## Decision

**Each open change has a place in line, read from the tracker. Before reviewers run on a change, and before it merges, the capability's commands test it on top of its base and the changes ahead of it. A clash with a change ahead holds it until that change lands; a clash with the base stops it until it takes the base in. A hold is recomputed each run and nothing is stored. After two rounds of resolving a clash, the command stops and asks the person. Planning orders Tasks as DEC-066 decides. Lanes are not built.**

### 1. Each open change has a place in line

A change is an open pull request. Its *place* is the moment its Task first moved into Review, as the tracker records the move: the event that gave the issue its Review state, its label or its board field. A pull request whose closing keywords name no Task takes the moment it was made ready for review, or opened where it never was a draft. Two places in the same second fall to the lower issue or pull-request number first.

- **A change ahead** of another is an open pull request into the same base with an earlier place. The order is total, so no two changes are ahead of each other.
- **A place does not move** while the change stays open: not in a fix round, not while it is held, and not when its Task goes back to In Progress and returns.
- **A review run before the Task moves to Review,** such as one a session dispatches before the pull request opens, is outside the line. It holds nothing and is held by nothing.

### 2. The test

The *test* builds, from the repository's objects and with no working tree, the change's head merged onto its base's tip with each change ahead of it added in their order. It adds the changes ahead one at a time, and tests the change after each:

- **A clash with the base** is a conflict of the change's head with the base's tip.
- **A clash with a change ahead** is the first change ahead whose addition makes the change conflict. A change ahead that conflicts with those before it is left out of the stack, since its own test holds it.
- **The test checks nothing out and moves no branch.** It adds objects to the repository, and it runs no program the head carries ([project-management:DEC-067-heads-that-start-programs]): a merge driver it uses is one the clone's own configuration declares.
- **A test that errors,** where git could not build the merge or a head could not be read, is no clash. The change is reported as not tested, with its reason, and is never passed over in silence.

Two changes that merge cleanly but no longer work together are no clash. DEC-064 point 7 names that gap.

### 3. A review waits for each change ahead it clashes with

Before reviewers run on a change, the command that starts them makes the test.

- **A clash with a change ahead** holds the review: no reviewer runs, and the command names the change ahead and each file the two clash in.
- **A clash with the base** stops the review, naming the files and the merge to make ([project-management:DEC-064-base-merge-named] point 1, "A conflict").
- **Neither** starts the review as before. The base is not merged in only because it moved on (DEC-064 point 4).

### 4. A merge waits too

Before a command of the capability merges a change, it makes the test again. A clash with a change ahead holds the merge, and a clash with the base stops it, as in point 3. So a change that reached Review later cannot land on top of a change ahead it clashes with, though either may have pushed since its review started.

### 5. The change takes in the base once, at its next step

- **A held change** takes in the base once its hold ends, resolves the clash, and goes on to its review or its merge.
- **A change already reviewed** that a merge ahead of it brought into clash takes in the base in its next fix round, or when its merge names the merge of the base (DEC-064 point 1), never as a round of its own. Only the verdicts whose reviewers check the files resolved go stale ([project-management:DEC-028-agent-as-approver-paths], "Stale-verdict handling").
- **In a project with a topology,** the seat takes it in through the build command, and the brief carries the clash ([project-management:DEC-063-task-builder] points 1 and 3).

### 6. A hold is read afresh each run

Nothing records a hold. Each run of a command that makes the test reads the line and the heads again, so a hold ends when the change ahead lands or closes, with no step of anyone's.

- **The stop.** A held review or merge ends the command with an exit code of its own, which no other stop uses, naming the change ahead, how long it has been in Review, and the command to run again once it lands. The landing command does not wait through a hold, since a change ahead may stay in review for days.
- **Who runs it again.** In a project with a topology, the worker's round runs again the command of each change of its own that is held. Without one, whoever runs the change's commands runs them again, as the output says.
- **The view of the work** shows a held change as held, and by which change, from the same test made when it renders.

### 7. A person may let a held change go first

A person may let a held change go ahead of the change that holds it, with a reason, posted on the held change's pull request as any bypass is ([project-management:DEC-014-validation-severity-model]). The audit names the change it goes ahead of, and from then on the line reads the held change's place as just before that change's. The order stays total: the change it went ahead of is now behind it, and is held by it where they clash. It is the one thing this record posts.

### 8. A third clash stops and asks the person

A change whose branch holds two merges of the base that each resolved a clash, and that clashes a third time, is stopped. A merge of the base resolved a clash where the test of its two parents conflicts, as the stale-verdict reading of DEC-028 tells a resolved conflict. Every such merge since the change's place counts, whatever caught the clash. The command names the clashes and the changes that brought them, and asks the person. The person may hold other changes, fold the Tasks (DEC-066 point 2), split the document they keep clashing in, or let the change go on.

### 9. Planning orders Tasks as DEC-066 decides

Where Tasks will change the same code, the planner orders them as DEC-066 points 1 and 2 decide. This record decides nothing new there. Readiness reckons nothing from the code a Task touches, and no Task lists the files it will change.

### 10. Lanes are not built

DEC-025 named lanes, each a lock on an area of the code, with a starting design: a `lane:<slug>` label on each issue, a catalog of lanes, and the commands that keep it (its points 1, 2, 3 and 6). It left their build for later (its point 7). This record overturns those five points. A clash over code is met by points 1 to 9. DEC-025's open questions on lanes are set aside by the person's decision, not answered.

A lock on a shared resource a test merge cannot see, such as a deployment target or a fixture set, which DEC-025 point 2 counted among a lane's possible domains, is decided by no record.

## Rationale

**Why the line comes from the tracker.** Every session on every machine reads the same moment of a Task's move to Review, so the order needs nothing written and nothing kept in step. A stored order, such as a label naming what a change waits behind, can go stale when a session ends half-way.

**Why a held change keeps its place.** Were a held change out of the line, a later change that clashes with it but not with the change ahead could land first, and send it back again. Kept in the line, it holds that later change in turn.

**Why the merge tests again.** A change ahead may push a fix round after a change behind it started its review. Tested only at review, the change behind could then land first and send the change ahead back. Tested again before the merge, a change behind never lands on top of a change ahead it clashes with.

**Why the changes ahead are stacked.** Merged one by one onto the base, the test names the change ahead that brings the clash, and catches three changes that merge cleanly in pairs but not together. Two heads merged with each other alone would show differences between the base commits each started from.

**The day's case.** #3660 moved to Review while #3659 was in review, and both changed the same functions. Point 3 would have held #3660's review until #3659 landed, and #3660 would have been reviewed once, after taking #3659 in. The change from another session would have been held behind #3660, or held it, by its place.

**What it costs.** A hold saves the reviewers' second round, not the first run of the checks, which in some projects runs before reviewers start. A document nearly every change edits will chain holds, one change after another. Splitting such a document into parts that changes add to apart is the cure for that, and is left to its own decision. A merge made outside the commands, such as on the host's page or through a queue, is not held; the base test catches what it brought at the next run.

**Why a hold and not a lock.** A lock acts before the work, so it must know what the work will change, and that is known only in part before a Task starts. Reading a Task's files from its notes is a reading of prose, and no refusal rests on such a reading (DEC-085, "Why a hint is flagged, not refused"). A hold acts on heads that exist, so it guesses nothing.

### Alternatives considered

- **Lanes declared by paths, locking a Task's start.** Rejected: it reads a Task's files from its notes before it starts, and a lock on a document nearly every change edits would serialise most changes.
- **Each Task lists the files it will change, as exact locks.** Rejected: no one knows the full list before the work.
- **Test after each merge, and post a note on each running Task that now clashes.** Rejected: in the day's case the note would have come after the second change's review, and a builder mid-run reads no note.
- **A stored order,** such as a label naming the change a held change waits behind. Rejected for the reason under "Why the line comes from the tracker".
- **Merge the base into every open change after each merge.** Rejected: every change pays a new head, its checks and its answers asked again, for clashes most do not have (DEC-064, "Why the base is not merged before every landing").
- **Split a long document many changes edit into small files,** as release notes are one file a change. It would avoid most of the day's clashes with nothing held. Not decided here: it is a choice of how each such document is laid out.

## Implications

- **Built in the capability:**
  - one test, in a shared module, built on the merge without a working tree the change check already makes (`_lib/friction_answers.py`);
  - the test and the hold in `review-pr`, before reviewers run, so `land-work` gets it through `review-pr`, and in `done-work` and `merge-pr` before they merge. `review-work` makes the test where it requests a person's review, and reports a hold where it only moves the Task to Review;
  - the held stop's exit code in `review-pr`, `land-work`, `done-work` and `merge-pr`, a row for it in the capability README's exit-code tables, and a line in its section "When the branch takes in its base";
  - the bypass of point 7, and the stop of point 8;
  - the held change in the view of the work, and the clash in a merge build's brief;
  - in the pm skill's review and landing steps (`transition-state`), what a held stop means and that the command is run again once the change ahead lands; in the work-loop skill, a bullet in the worker's step on what this clone has in flight: a change whose command stopped held is run again each round, and holds back no new Task.
- **A follow-up issue** asks whether a lock on a shared resource a test merge cannot see, such as a deployment target or a fixture set, is needed, and which record would decide it.
- **DEC-025 is overturned in part.** Its top line reads "*Partially superseded by [project-management:DEC-090-clashes-caught-before-review], which overturns points 1, 2, 3, 6 and 7: a clash over code is caught before a review runs and before a merge, and lanes are not built.*" Points 1, 2, 3, 6 and 7 stay as they stood, and so do the Implications bullets on `project/lanes.yaml`, the lane scripts, hooks and the mesh, which belong to them. Elsewhere, each edit with the pointer "(refinement per DEC-090)":
  - Its title, "Parallelization primitive — lanes for code surface and dependencies for sequence, neither carried by workstreams", reads "Parallelization primitive — a test before review and merge for code surface and dependencies for sequence, neither carried by workstreams".
  - In its summary, "Lanes, each a lock on one area of the code, are named here, and are built once lived evidence answers the open questions below." reads "A clash over code is caught before a review runs and before a merge, and the lanes this record named are not built (refinement per DEC-090)."
  - In its Context, the heading "Why the mechanisms wait for evidence" reads "Why lanes waited for evidence", and "These need lived experience to settle. This record fixes the split and the terms, and the build of lanes waits for the evidence." reads "This record fixes the split and the terms, and DEC-090 meets the conflict over code without lanes (refinement per DEC-090)."
  - In its Decision's lead, "lanes for code surface" reads "a test before review and merge for code surface", and "Lanes are named here, and are built once lived evidence answers the open questions below ([COR-007]). The shape this record gives them is the starting design, which the record that builds them settles." reads "A clash over code is caught before a review runs and before a merge, and lanes are not built (refinement per DEC-090)."
  - In its design table, the code-surface row reads "Code-surface conflict | A test before each review and each merge, on top of the base and the changes ahead (DEC-090) | Decided there", and the lane catalog row is removed.
  - In point 5, "Readiness on code surface waits for lanes." reads "Readiness reckons nothing from the code a Task touches, and a clash over code is caught before a review runs and before a merge (refinement per DEC-090)."
  - In its open questions' lead, "The record that builds lanes answers these from lived experience." reads "DEC-090 sets aside the questions on lanes, 1, 2, 3, 5, 9, 10 and 11, since lanes are not built (refinement per DEC-090).", and "Field notes accumulate in the source scratchpad (`.pkit/scratchpad/active/2026-05-26-parallelization-primitive.md`)." reads "The source scratchpad is `.pkit/scratchpad/done/2026-05-26-parallelization-primitive.md`."
  - In its Rationale, the paragraph "**Why lanes wait.** …" reads "**Why lanes are not built.** The pool, the owner and the foundation of DEC-060 keep agents from colliding on one Task or on one shared choice, and DEC-090 catches a clash over code before a review runs and before a merge, with no lock (refinement per DEC-090). Waits had their evidence first: prose read as waits held Tasks back for good, so DEC-085 decides them."
  - In its Alternatives, "It is what stands until lanes are built." reads "DEC-090 meets the code-surface conflict with a test before each review and merge (refinement per DEC-090).", and "The bridge until lanes are built. Adopters keep the discipline by hand, and its field notes are the evidence the build reads." reads "Not taken: DEC-085 builds waits, and DEC-090 catches a clash over code (refinement per DEC-090)."
  - In its Implications, "A record of their own builds lanes once evidence answers the open questions, and adopters keep the manual discipline until then." reads "DEC-090 catches a clash over code, and builds no lanes (refinement per DEC-090).", the bullet "**DEC-012 axis-model decision** — open question 3 either adds a fourth axis, which updates DEC-012, or places lanes outside the axis model, which leaves it as it stands." reads "**DEC-012 axis-model decision** — stands as it is: lanes are not built, so no fourth axis is added (refinement per DEC-090).", and in its versioning bullet "The build of lanes, and that of waits, is" reads "The build of waits is".
  - Its source scratchpad paragraph opens with `.pkit/scratchpad/done/2026-05-26-parallelization-primitive.md`, and "The scratchpad stays open for the field notes, and retires per [COR-012] when the record that builds lanes is accepted." reads "The scratchpad retired per [COR-012] with DEC-090, which it produced."
- **DEC-066 is refined in place:**
  - In its Context, "It names lanes for the first, each a lock on an area of the code, built once lived evidence settles them. Until then it leaves that conflict to a manual discipline, and the rule above is that discipline in batch planning." reads "For the first, [project-management:DEC-090-clashes-caught-before-review] catches a clash before a review runs and before a merge, and builds no lock. The rule above orders in batch planning the Tasks that share a file."
  - In point 1, "Saying so in that section lets a reader, and the record that builds lanes, tell the two apart (DEC-025)." reads "Saying so in that section lets a reader tell the two apart (DEC-025)."
  - In its Alternatives, "Not taken here: they wait for lived evidence, and a lock keeps Tasks apart without folding them. The record that builds lanes refines point 1." reads "Not taken: DEC-090 builds no lanes, and a lock keeps Tasks apart without folding them."
  - In its Implications, the bullet "**The record on parallel work is refined in place** at its sentence on readiness before lanes are built, …" adds "That sentence sits in DEC-025 point 2, which DEC-090 overturns; DEC-090 point 9 keeps the order it states (refinement per DEC-090)."
- **DEC-082 is refined in place:**
  - In "Why a shared file rides the dependencies", "which DEC-025 leaves to lanes until lived evidence settles them. Builds run at once give that evidence, and the merge settles any other overlap." reads "which no record builds. A clash over code is caught before a review runs and before a merge instead (refinement per DEC-090)."
  - In its Alternatives, "The record that builds lanes may refine point 5." reads "DEC-090 builds no lanes, and catches a clash before a review runs and before a merge."
- **DEC-085 is refined in place:**
  - In point 12, "is answered for waits and stays open for lanes." reads "is answered for waits.", and "Lanes still wait for the evidence the question asks for." reads "For lanes the question is set aside, since DEC-090 builds none (refinement per DEC-090)."
  - In its Implications, the bullet "**DEC-025 is refined in place.**" adds "Where those edits say that lanes wait, DEC-090 has DEC-025 say that they are not built (refinement per DEC-090).", and "Its source scratchpad then retires with the record that builds lanes." reads "Its source scratchpad then retires with DEC-090."
  - "**The scratchpad on parallel work** stays open for lanes, and retires when the record that builds lanes is accepted ([COR-012])." reads "**The scratchpad on parallel work** retires with DEC-090, which builds no lanes ([COR-012])."
- **DEC-087 is refined in place:** in its Implications, "[project-management:DEC-025-parallelization-primitive] is in sections, not points, so it is converted first (COR-058 point 9); its lanes, built through a record of their own, are a deferred build that record takes up (COR-076 point 4)." reads "[project-management:DEC-025-parallelization-primitive] was converted to points first (COR-058 point 9); its lanes, named a deferred build, are overturned by DEC-090, so they owe nothing (COR-076 point 4)."
- **DEC-064 is refined in place:**
  - In its Decision's lead, after "…reading the branch as behind." it adds "A command that starts the reviewers, or merges, names it too, on a clash with the base (refinement per DEC-090)."
  - In point 4, "**A named merge.** The landing command names the merge (point 1)." reads "**A named merge.** The landing command names the merge (point 1), or a command that starts the reviewers does, on a clash (refinement per DEC-090)."
- **DEC-063 is refined in place:** in point 3, "for a resumed build, the question and the answer (point 6)." reads "for a resumed build, the question and the answer (point 6); for a merge of the base on a clash, the files that clash and the change whose merge brought it (refinement per DEC-090)."
- **DEC-024 is refined in place:** in its point on bounded growth, "as `project/workstreams.yaml` ([project-management:DEC-018-workstream-taxonomy-and-lifecycle]) and `project/lanes.yaml` (forthcoming)." reads "as `project/workstreams.yaml` ([project-management:DEC-018-workstream-taxonomy-and-lifecycle])."
- **DEC-045 is refined in place:** "a third overlapping partition (DEC-018 workstreams, DEC-025 lanes, and now instances)" reads "a second overlapping partition (DEC-018 workstreams, and now instances)". Its line on the mesh, "the same stance DEC-025 takes for lanes", stands, since DEC-025's mesh bullet stands with the points it belongs to.
- **The claim on DEC-025 point 7** ends, since this record overturns the point (COR-076 point 4): its issue closes as not planned. The work that builds this record is planned work, under an issue of its own.
- **The scratchpad on parallel work** retires as having produced this record ([COR-012]).
- **This record's change** is a decision only, and declares no surface change. The changes that build it declare theirs.
