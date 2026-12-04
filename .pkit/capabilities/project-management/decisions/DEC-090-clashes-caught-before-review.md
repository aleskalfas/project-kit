---
id: DEC-090
title: A clash between changes is caught before review and before merge
status: accepted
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

**In plain terms:** two changes made at once that edit the same lines clash when the second one merges, and someone untangles it. Found after reviews have run, the clash costs a second round of reviews and checks. This record finds it before reviews run, from the changes themselves, with nothing predicted, nothing locked, and nothing stored but the audit of a person's bypass:

- **Each open change has a place in line:** the moment its pull request was last marked ready for review, which the host records in every project. Every session reads the same line.
- **Before reviewers run on a change, and again before it merges,** the command that starts the reviewers, or merges, tests it, in memory, on top of the base and the changes ahead of it in line. A clash with a change ahead holds it until that change lands. The held change then takes in the base, resolves the clash once, and is reviewed once.
- **A hold is read afresh each time that command runs,** and it says what to run again once the change ahead lands. After two rounds of resolving a clash, it stops and asks the person.
- **Tasks plainly about the same code** are still ordered at planning, and **lanes**, the locks on areas of the code that the record on parallel work named for later, are not built.

Say A's pull request was marked ready for review at 10:00 and B's at 10:20, and both add a check to the same function. B's review is held behind A, and its command says so. Once A lands, B's command, run again, sees no hold: B takes in the base, and is reviewed once, on code that already holds A.

## Context

The record on parallel work keeps two conflicts apart: two Tasks that change the same code, and a Task that needs another's outcome ([project-management:DEC-025-parallelization-primitive]). Waits meet the second ([project-management:DEC-085-issue-waits]). For the first, DEC-025 named lanes, each a lock on one area of the code, and left them to be built once lived parallel work answered its open questions (its point 7). Meanwhile the planner orders Tasks whose notes name a file both change ([project-management:DEC-066-fold-tasks-that-share-a-file]), and the merge settles any other overlap.

Parallel work in this capability's own source project shows what that merge costs. Two Tasks of one Feature each added a check to the same functions of the commands that merge a change (#3659 and #3660). Neither Task's body named those files, so DEC-066 did not order them. Both were built and reviewed side by side. The first merged, and the second, already reviewed, then clashed with it. Its builder resolved the clash, and every reviewer and the continuous integration ran again, about an hour and a half more. A change to the landing command from another session merged next and clashed with the second once more. On the same day three more clashes were in long documents nearly every change edits.

The person decided on 3 December 2026 to meet the conflict over code now, from parallel work that can be foreseen, rather than after more is lived, and that the order is read from what the host already records. Two things followed from that day:

- **Which files a Task changes is not known before it starts.** The main file usually is. The tests, the helpers and the guide's lines are found as the work goes.
- **What cost the time was finding the clash late:** after reviews and checks had run on a head that then had to change.

## Decision

**Each open change has a place in line, read from the host. Before reviewers run on a change, and before it merges, the capability's commands test it on top of its base and the changes ahead of it. A clash with a change ahead holds it until that change lands; a clash with the base stops it until it takes the base in. A hold is recomputed each run, and nothing is stored but the audit of a person's bypass. After two rounds of resolving a clash, the command stops and asks the person. Planning orders Tasks as DEC-066 decides. Lanes are not built. A project may turn the checks off with one key.**

### 1. Each open change has a place in line

From here on, a *change* is an open pull request that is not a draft. Its *place* is the moment it was last marked ready for review, as the host records it, or the moment it was opened where it never was a draft. Two places in the same second fall to the lower pull-request number first.

- **One source for every change,** whether its pull request closes one Task, several or none, and whatever way the project carries an issue's state: a label, a board field, the title, a derivation, or none. The host records this moment in every project. The command that moves a Task to Review marks its pull request ready, so where the capability's commands are used the two moments are one.
- **A change ahead** of another is an open pull request into the same base with an earlier place. The order is total, so no two changes are ahead of each other.
- **A place does not move** while the change stays ready: not in a fix round, and not while it is held. A pull request turned back into a draft leaves the line, and takes a new place when it is marked ready again.
- **A draft, and a review run before the pull request is ready,** such as one a session dispatches before the pull request opens, are outside the line. They hold nothing and are held by nothing.

### 2. The test

The *test* builds, from the repository's objects and with no working tree, the change's head merged onto its base's tip with each change ahead of it added in their order. It adds the changes ahead one at a time, and tests the change after each:

- **A clash with the base** is a conflict of the change's head with the base's tip.
- **A clash with a change ahead** is the first change ahead whose addition makes the change conflict. A change ahead that conflicts with the base, or with those before it, is left out of the stack, since its own test holds it. The change is still tested against it: its head merged with that change ahead onto the base alone, and a conflict there is a clash with that change ahead.
- **The test checks nothing out and moves no branch.** It adds objects to the repository, and it runs no program the head carries ([project-management:DEC-067-heads-that-start-programs]): a merge driver it uses is one the clone's own configuration declares.
- **A test that errors,** where git could not build the merge or a head could not be read, is no clash. The change is reported as not tested, with its reason, and is never passed over in silence. Points 3 and 4 say what follows.

Two changes that merge cleanly but no longer work together are no clash. [project-management:DEC-064-base-merge-named] point 7 names that gap.

### 3. A review waits for each change ahead it clashes with

Before reviewers run on a change, the command that starts them makes the test.

- **A clash with a change ahead** holds the review, save where that change is idle, which the command returns to draft before it tests again (refinement per [project-management:DEC-092-idle-changes-leave-line]): no reviewer runs, and the command names the change ahead and each file the two clash in.
- **A clash with the base** stops the review, naming the files and the merge to make (DEC-064 point 1, "A conflict").
- **Neither clash** starts the review as before. The base is not merged in only because it moved on (DEC-064 point 4).
- **A test that errors** lets the review go on. The command names the change ahead, or the base, it could not test, and why.

### 4. A merge waits too

Before a command of the capability merges a change, it makes the test again. A clash with a change ahead holds the merge, save where that change is idle, as in point 3, and a clash with the base stops it, as in point 3. A test that errors stops the merge with an exit code of its own, *not tested*, apart from the held one, naming the reason: a merge made untested is the one the test exists to prevent. So a change marked ready later cannot land on top of a change ahead it clashes with, whether that change ahead is in the stack or left out of it, though either may have pushed since its review started.

### 5. The change takes in the base once, at its next step

- **A held change** takes in the base once its hold ends, resolves the clash, and goes on to its review or its merge.
- **A change already reviewed** that a merge ahead of it brought into clash takes in the base in its next fix round, or when its merge names the merge of the base (DEC-064 point 1), never as a round of its own. Only the verdicts whose reviewers check the files resolved go stale ([project-management:DEC-028-agent-as-approver-paths], "Stale-verdict handling").
- **In a project with a topology,** the seat takes it in through the build command, and the brief carries the clash ([project-management:DEC-063-task-builder] points 1 and 3).

### 6. A hold is read afresh each run

Nothing records a hold. Each run of a command that makes the test reads the line and the heads again, so a hold ends when the change ahead lands, closes or goes back to draft, which the test makes it do where it is idle (refinement per [project-management:DEC-092-idle-changes-leave-line]).

- **The stop.** A held review or merge ends the command with an exit code of its own, which no other stop uses, naming the change ahead, how long it has been ready, and the command to run again once it lands. The landing command does not wait through a hold, since a change ahead may stay in review for days.
- **Who runs it again.** In a project with a topology, the worker's round runs again the command of each change of its own that is held. Without one, whoever runs the change's commands runs them again, as the output says.
- **The view of the work** shows a held change as held, and by which change, and marks a holding change that is idle, from the same test made when it renders.

### 7. A person may let a held change go first

A person may let a held change go ahead of the change that holds it, with a reason, posted on the held change's pull request as any bypass is ([project-management:DEC-014-validation-severity-model]). The audit names the change it goes ahead of, and from then on the line reads the held change's place as just before that change's. It keeps that place where the change it went ahead of leaves the line and comes back with a new place (refinement per [project-management:DEC-092-idle-changes-leave-line]). The order stays total: the change it went ahead of is now behind it, and is held by it where they clash. It is the one thing this record posts.

### 8. A third clash stops and asks the person

A change whose branch holds two merges of the base that each resolved a clash, and that clashes a third time, is stopped. A merge of the base resolved a clash where the test of its two parents conflicts, as the stale-verdict reading of DEC-028 tells a resolved conflict. Every such merge since the change's place counts, whatever caught the clash. The command names the clashes and the changes that brought them, and asks the person. The person may hold other changes, fold the Tasks (DEC-066 point 2), split the document they keep clashing in, or let the change go on.

### 9. Planning orders Tasks as DEC-066 decides

Where Tasks will change the same code, the planner orders them as DEC-066 points 1 and 2 decide. This record decides nothing new there. Readiness reckons nothing from the code a Task touches, and no Task lists the files it will change.

### 10. Lanes are not built

DEC-025 named lanes, each a lock on an area of the code, with a starting design: a `lane:<slug>` label on each issue, a catalog of lanes, and the commands that keep it (its points 1, 2, 3 and 6). It left their build for later (its point 7). This record overturns those five points. A clash over code is met by points 1 to 9. DEC-025's open questions on lanes are set aside by the person's decision, not answered.

This record leaves out of its scope a lock on a shared resource a test merge cannot see, such as a deployment target or a fixture set, which DEC-025 point 2 counted among a lane's possible domains.

### 11. A project may turn the checks off

A key in the capability's project configuration, `clash_checks: false`, turns off everything this record decides: the line, the tests before review and before merge, the holds and the stop (points 1 to 8). The commands then behave as before this record, and a clash with the base is caught when the change lands ([project-management:DEC-064-base-merge-named] point 1). The checks are on where the key is absent. The key counts as the default branch holds it, as the key that turns on the checks of waits does ([project-management:DEC-085-issue-waits] point 11).

## Rationale

**Why the line comes from the pull request.** Every session on every machine reads the same moment the host records of a pull request marked ready, in every project and whatever way it carries an issue's state. An issue's move to Review leaves no such event where a board field, the title or a derivation carries the state. So the order needs nothing written and nothing kept in step. A stored order, such as a label naming what a change waits behind, can go stale when a session ends half-way.

**Why a held change keeps its place.** Were a held change out of the line, a later change that clashes with it but not with the change ahead could land first, and send it back again. Kept in the line, and tested against even where it is left out of the stack (point 2), it holds that later change in turn.

**Why the merge tests again.** A change ahead may push a fix round after a change behind it started its review. Tested only at review, the change behind could then land first and send the change ahead back. Tested again before the merge, a change behind never lands on top of a change ahead it clashes with.

**Why the changes ahead are stacked.** Merged one by one onto the base, the test names the change ahead that brings the clash, and catches three changes that merge cleanly in pairs but not together. Two heads merged with each other alone would show differences between the base commits each started from.

**The day's case.** #3660 was marked ready while #3659 was in review, and both changed the same functions. Point 3 would have held #3660's review until #3659 landed, and #3660 would have been reviewed once, after taking #3659 in. The change from another session would have been held behind #3660, or held it, by its place.

**What it costs.** A hold saves the reviewers' second round, not the first run of the checks, which in some projects runs before reviewers start. A document nearly every change edits will chain holds, one change after another. Splitting such a document into parts that changes add to apart is the cure for that, and is left to its own decision. A merge made outside the commands, such as on the host's page or through a queue, is not held; the base test catches what it brought at the next run. A change ahead that stays open and ready holds every change behind it that clashes with it, for as long as it stays so: an abandoned pull request, or a Task sent back to work for days. Where such a change has gone idle and holds another, the test returns it to draft, which takes it out of the line; otherwise a person turns it back into a draft, rather than letting each held change go first one by one (point 7) (refinement per [project-management:DEC-092-idle-changes-leave-line]).

**Why a hold and not a lock.** A lock acts before the work, so it must know what the work will change, and that is known only in part before a Task starts. Reading a Task's files from its notes is a reading of prose, and no refusal rests on such a reading (DEC-085, "Why a hint is flagged, not refused"). A hold acts on heads that exist, so it guesses nothing.

### Alternatives considered

- **Lanes declared by paths, locking a Task's start.** Rejected: it reads a Task's files from its notes before it starts, and a lock on a document nearly every change edits would serialise most changes.
- **Each Task lists the files it will change, as exact locks.** Rejected: no one knows the full list before the work.
- **Test after each merge, and post a note on each running Task that now clashes.** Rejected: in the day's case the note would have come after the second change's review, and a builder mid-run reads no note.
- **A stored order,** such as a label naming the change a held change waits behind. Rejected for the reason under "Why the line comes from the pull request".
- **The moment a Task moved to Review.** Rejected: it leaves no event the host records where a board field, the title or a derivation carries an issue's state, and a pull request may close several Tasks or none.
- **Merge the base into every open change after each merge.** Rejected: every change pays a new head, its checks and its answers asked again, for clashes most do not have (DEC-064, "Why the base is not merged before every landing").
- **Split a long document many changes edit into small files,** as release notes are one file a change. It would avoid most of the day's clashes with nothing held. Not decided here: it is a choice of how each such document is laid out.

## Implications

- **Built in the capability:**
  - one test, in a shared module, built on the merge without a working tree that the change check already makes;
  - the test and the hold in `review-pr`, before reviewers run, so `land-work` gets it through `review-pr`, and in `done-work` and `merge-pr` before they merge. `review-work` makes the test where it requests a person's review, and reports a hold where it only moves the Task to Review;
  - the held stop's exit code in `review-pr`, `land-work`, `done-work` and `merge-pr`, and the not-tested stop's in `land-work`, `done-work` and `merge-pr`, a row for each in the capability README's exit-code tables, and a line in its section "When the branch takes in its base";
  - the bypass of point 7, and the stop of point 8;
  - the `clash_checks` key of point 11, read as the default branch holds it, and its row in the capability README's configuration reference;
  - the held change in the view of the work, and the clash in a merge build's brief;
  - in the pm skill's review and landing steps (`transition-state`), what a held stop means and that the command is run again once the change ahead lands; in the work-loop skill, a bullet in the worker's step on what this clone has in flight: a change whose command stopped held is run again each round, and holds back no new Task.
- **A follow-up issue** asks whether a lock on a shared resource a test merge cannot see, such as a deployment target or a fixture set, is needed, and which record would decide it.
- **DEC-025 is overturned in part.** Its top line reads "*Partially superseded by [project-management:DEC-090-clashes-caught-before-review], which overturns points 1, 2, 3, 6 and 7: a clash over code is caught before a review runs and before a merge, and lanes are not built.*" Points 1, 2, 3, 6 and 7 stay as they stood, and so do the Implications bullets on `project/lanes.yaml`, the lane scripts, hooks and the mesh, which belong to them. Elsewhere, each edit with the pointer "(refinement per DEC-090)":
  - In its summary, "Lanes, each a lock on one area of the code, are named here, and are built once lived evidence answers the open questions below." reads "The conflict over code is met by the record that catches a clash between changes before review and before merge, DEC-090, and the lanes named here are not built (refinement per DEC-090)."
  - In its Context, "Nothing answers the first question for two Tasks that touch the same code. Agent-driven workflows make the gap acute: an orchestrator computing "what is safe to start now" needs both conflicts in a form it can read." reads "For two Tasks that touch the same code, DEC-090 answers the first question: they may be in flight at once, and a clash between them is caught before either is reviewed or merged. So an orchestrator computing "what is safe to start now" reads only the conflict of sequence (refinement per DEC-090).", and "These need lived experience to settle. This record fixes the split and the terms, and the build of lanes waits for the evidence." reads "This record fixes the split and the terms. DEC-090 meets the conflict over code without lanes, and sets these questions aside (refinement per DEC-090)."
  - In its Decision's lead, "lanes for code surface" reads "for code surface, the test before review and merge that DEC-090 decides", and "Lanes are named here, and are built once lived evidence answers the open questions below ([COR-007]). The shape this record gives them is the starting design, which the record that builds them settles." reads "Lanes are not built (refinement per DEC-090)."
  - In its design table, the code-surface row reads "Code-surface conflict | Caught before review and before merge, as DEC-090 decides | Decided there", and the lane catalog row is removed.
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
  - In "Why a shared file rides the dependencies", "which DEC-025 leaves to lanes until lived evidence settles them. Builds run at once give that evidence, and the merge settles any other overlap." reads "which are not built. The record that catches a clash between changes before review and before merge, [project-management:DEC-090-clashes-caught-before-review], catches a clash over code instead (refinement per DEC-090)."
  - In its Alternatives, "The record that builds lanes may refine point 5." reads "DEC-090 builds no lanes, and catches a clash before a review runs and before a merge."
- **DEC-085 is refined in place:**
  - In point 12, "is answered for waits and stays open for lanes." reads "is answered for waits.", and "Lanes still wait for the evidence the question asks for." reads "For lanes the question is set aside, since the record that catches a clash between changes before review and before merge, [project-management:DEC-090-clashes-caught-before-review], builds none (refinement per DEC-090)."
  - In its Implications, under "**DEC-025 is refined in place.**", "Their lead then says that the record that builds lanes answers the rest." reads "Their lead then says that the rest are set aside, since DEC-090 builds no lanes (refinement per DEC-090).", "then say that a record of their own builds lanes," reads "then say that no lanes are built (refinement per DEC-090),", and "Its source scratchpad then retires with the record that builds lanes." reads "Its source scratchpad then retires with DEC-090."
  - "**The scratchpad on parallel work** stays open for lanes, and retires when the record that builds lanes is accepted ([COR-012])." reads "**The scratchpad on parallel work** retires with DEC-090, which builds no lanes ([COR-012])."
- **DEC-087 is refined in place:** in its Implications, "[project-management:DEC-025-parallelization-primitive] is in sections, not points, so it is converted first (COR-058 point 9); its lanes, built through a record of their own, are a deferred build that record takes up (COR-076 point 4)." reads "[project-management:DEC-025-parallelization-primitive] was converted to points first (COR-058 point 9); its lanes, named a deferred build, are overturned by the record that catches a clash between changes before review and before merge, [project-management:DEC-090-clashes-caught-before-review], so they owe nothing (COR-076 point 4)."
- **DEC-064 is refined in place:**
  - In its Decision's lead, after "…reading the branch as behind." it adds "A command that starts the reviewers, or merges, names it too, on a clash with the base, as the record that catches a clash between changes before review and before merge decides (refinement per [project-management:DEC-090-clashes-caught-before-review])."
  - In point 4, "**A named merge.** The landing command names the merge (point 1)." reads "**A named merge.** The landing command names the merge (point 1), or a command that starts the reviewers does, on a clash (refinement per DEC-090)."
- **DEC-063 is refined in place:** in point 3, "for a resumed build, the question and the answer (point 6)." reads "for a resumed build, the question and the answer (point 6); for a merge of the base on a clash, the files that clash and the change whose merge brought it, as the record that catches a clash between changes before review and before merge decides (refinement per [project-management:DEC-090-clashes-caught-before-review])."
- **DEC-024 is refined in place:** in its point on bounded growth, "as `project/workstreams.yaml` ([project-management:DEC-018-workstream-taxonomy-and-lifecycle]) and `project/lanes.yaml` (forthcoming)." reads "as `project/workstreams.yaml` ([project-management:DEC-018-workstream-taxonomy-and-lifecycle])."
- **DEC-045 is refined in place:** "a third overlapping partition (DEC-018 workstreams, DEC-025 lanes, and now instances)" reads "a second overlapping partition (DEC-018 workstreams, and now instances)". Its line on the mesh, "the same stance DEC-025 takes for lanes", stands, since DEC-025's mesh bullet stands with the points it belongs to.
- **The claim on DEC-025 point 7** ends, since this record overturns the point (COR-076 point 4): its issue closes as not planned. The work that builds this record is planned work, under an issue of its own.
- **The scratchpad on parallel work** retires as having produced this record ([COR-012]).
- **This record's change** is a decision only, and declares no surface change. The changes that build it declare theirs.
