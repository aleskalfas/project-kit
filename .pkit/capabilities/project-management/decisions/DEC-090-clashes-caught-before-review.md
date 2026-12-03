---
id: DEC-090
title: A clash between changes is caught before a review runs, and the change that reached review first lands first
status: proposed
date: 2026-12-03
author: Aleš Kalfas <kalfas.ales@gmail.com>
overturns:
  - "project-management:DEC-025#1"
  - "project-management:DEC-025#2"
  - "project-management:DEC-025#3"
  - "project-management:DEC-025#6"
  - "project-management:DEC-025#7"
---

**In plain terms:** two changes made at once that edit the same lines clash when the second one merges, and someone untangles it. Found after reviews have run, the clash costs a second round of reviews and checks. This record finds it before any review runs, from the changes themselves, with nothing predicted and nothing locked:

- **Before reviewers run on a change,** the command that starts them test-merges the change with the default branch and with each change already ahead of it in review. A clash with a change ahead holds the review until that change lands. The held change then takes in the default branch, resolves the clash once, and is reviewed once.
- **So the change that reached review first lands first,** and a change is sent back to resolve a clash a bounded number of times. After two such rounds the command stops and asks the person.
- **Tasks plainly about the same code** are still ordered at planning, as before.
- **Lanes,** the locks on areas of the code that the record on parallel work named for later, are not built.

Say two Tasks each add a check to the same function. The first is in review when the second asks for its own. The test finds both edit that function, so the second waits until the first lands, then takes it in and is reviewed once, on code that already holds the first.

## Context

The record on parallel work keeps two conflicts apart: two Tasks that change the same code, and a Task that needs another's outcome ([project-management:DEC-025-parallelization-primitive]). Waits meet the second ([project-management:DEC-085-issue-waits]). For the first, DEC-025 named lanes, each a lock on one area of the code, and left them to be built once lived parallel work answered its open questions (its point 7). Meanwhile the planner orders Tasks whose notes name a file both change ([project-management:DEC-066-fold-tasks-that-share-a-file]), and the merge settles any other overlap.

Parallel work in this capability's own source project shows what that merge costs. Two Tasks of one Feature each added a check to the same functions of the commands that merge a change (#3659 and #3660). Neither Task's body named those files, so DEC-066 did not order them. Both were built and reviewed side by side. The first merged, and the second, already reviewed, then clashed with it. Its builder resolved the clash, and every reviewer and the continuous integration ran again, about an hour and a half more. A change to the landing command from another session merged next and clashed with the second once more. On the same day three more clashes were in long documents nearly every change edits.

The person decided on 3 December 2026 to meet the conflict over code now, from parallel work that can be foreseen, rather than after more is lived. Two things followed from that day:

- **Which files a Task changes is not known before it starts.** The main file usually is. The tests, the helpers and the guide's lines are found as the work goes.
- **What cost the time was finding the clash late:** after reviews and checks had run on a head that then had to change.

## Decision

**Before reviewers run on a change, the command that starts them test-merges the change's head with the default branch and with the head of each change ahead of it. A clash with the default branch stops the review until the change takes it in. A clash with a change ahead holds the review until that change lands. A change already in review takes in what it needs in its next fix round or at its landing. After two rounds of resolving a clash, the command stops and asks the person. The clashes are told in the command's output. Planning orders Tasks as DEC-066 decides. Lanes are not built.**

Three terms:

- **A change ahead** of another is an open pull request into the same base whose review the capability's commands started before the other's, and which has neither merged nor closed. Reviews start one after another, so no two changes are ahead of each other.
- **A test merge** builds the merge of two heads from the repository's objects, without a working tree. It checks nothing out and moves no branch. It may add objects to the repository, and a merge driver the project declares may run, as in any merge.
- **A clash** is a test merge that conflicts. Two changes that merge cleanly but no longer work together are no clash; DEC-064 point 7 names that gap.

### 1. A review waits for each change ahead of it that it clashes with

Before reviewers run on a change, the command that starts them test-merges the change's head with each change ahead of it. Where one clashes, the review does not start: the command names the change ahead and each file the two clash in, and holds this one until that change lands. Its review then starts as point 2 and point 3 say.

- **A change ahead that closes** without merging ends the hold, and the review starts as before.
- **A person may let a held change go first,** with a reason, posted on it as any bypass is ([project-management:DEC-014-validation-severity-model]). The change it was held for then waits on it in turn.
- **Its cost** is one test merge for each change ahead, run when a review would start.

### 2. A review starts only on a head that merges cleanly with the default branch

The same command test-merges the change's head with the default branch's tip. On a clash it stops before any reviewer runs, naming the files and the merge to make ([project-management:DEC-064-base-merge-named] point 1, "A conflict"). Without a clash the review starts as before, and the default branch is not merged in only because it moved on (DEC-064 point 4).

This catches what point 1 cannot: a change merged on the host's page or through a merge queue, and a pull request whose review the commands never started.

### 3. The change takes in the default branch once, at its next step

- **A change held by point 1** takes in the default branch when its hold ends, resolves the clash, and then asks for its review.
- **A change already in review** that a merge ahead of it brought into clash takes in the default branch in its next fix round, or when its landing names the merge (DEC-064 point 1), never as a round of its own. Only the verdicts whose reviewers check the files resolved go stale ([project-management:DEC-028-agent-as-approver-paths], "Stale-verdict handling").
- **In a project with a topology,** the seat takes it in through the build command, and the brief carries the clash ([project-management:DEC-063-task-builder] points 1 and 3).

### 4. What the test reads

The test reads each change's pull-request head. A change whose review starts has one, since its branch is pushed before its review is asked for; in a project with a topology the seat pushes it at the build's hand-back (DEC-063 point 7). No branch is pushed earlier for this test.

- **A head it cannot read** is listed in the command's output, with its change, as not tested. It is never passed over in silence.
- **A reviewer a session dispatches itself,** outside the commands that start reviewers, runs after the same test, made through the command that makes it alone. The skill that dispatches reviewers says so.
- **A pull request with no Task,** such as a person's own or a release's, is a change ahead like any other once its review started through the commands. One whose review did not is caught by point 2 once it lands.

### 5. A third clash stops and asks the person

A change that has taken in the default branch twice to resolve a clash, and clashes a third time, is stopped. The command names the clashes and the changes that brought them, and asks the person. The person may hold other landings, fold the Tasks (DEC-066 point 2), split the document they keep clashing in, or let the change go on.

### 6. The clashes are told in the command's output

Each test's result is printed where the command runs: the clashing changes and files, the holds, and the heads not tested. Nothing is posted on an issue. The view of the work shows a held change as held, and by which change.

### 7. Planning orders Tasks as DEC-066 decides

Where Tasks will change the same code, the planner orders them as DEC-066 points 1 and 2 decide. This record decides nothing new there. Readiness reckons nothing from the code a Task touches, and no Task lists the files it will change.

### 8. Lanes are not built

DEC-025 named lanes, each a lock on an area of the code, with a starting design: a `lane:<slug>` label on each issue, a catalog of lanes, and the commands that keep it (its points 1, 2, 3 and 6). It left their build for later (its point 7). This record overturns those five points. A clash over code is met by points 1 to 7.

Two things stay open, decided by no record:

- **A lock on a shared resource a test merge cannot see,** such as a deployment target or a fixture set, which DEC-025 point 2 counted among a lane's possible domains.
- **DEC-025's open questions on lanes,** which the person's decision sets aside rather than answers.

## Rationale

**Why before the review.** A clash costs least before reviews and checks have run on the head that must change. The day's costly clash was found after the second change's review. Point 1 would have held that review while the first change was in review, and the second change would have been reviewed once, after taking the first in. The change from another session would have been held behind it, or held it, by the same rule.

**Why the change that reached review first lands first.** A change is held only by changes ahead of it, and holds only changes behind it, so no two hold each other. A change behind cannot land on top of one it clashes with, so it cannot send that one back to resolve again. What can still do so is a change merged outside the commands, or two changes that each merge cleanly with a third but not together. Those are rare, and point 5 bounds them.

**Why a hold and not a lock.** A lock acts before the work, so it must know what the work will change, and that is known only in part before a Task starts. Reading a Task's files from its notes is a reading of prose, and no refusal rests on such a reading (DEC-085, "Why a hint is flagged, not refused"). A hold acts on two heads that exist, so it guesses nothing, and it holds back only a review, never the work.

**Why the output, not a note on the issue.** A builder mid-run reads no issue's comments, and the session that starts the review is the one that acts on the clash.

**Why nothing is pushed earlier.** A change is tested when its review would start, and by then its branch is pushed. In some projects every push runs the whole suite, so a push after each commit would cost more than the clashes it finds.

### Alternatives considered

- **Lanes declared by paths, locking a Task's start.** A first draft. Rejected: it reads a Task's files from its notes before it starts, and a lock on a document nearly every change edits would serialise most changes.
- **Each Task lists the files it will change, as exact locks.** Rejected: no one knows the full list before the work.
- **Test after each merge, and post a note on each running Task that now clashes.** A second draft. Rejected: in the day's case the note would have come after the second change's review, and a builder mid-run reads no note.
- **Merge the default branch into every open change after each merge.** Rejected: every change pays a new head, its checks and its answers asked again, for clashes most do not have (DEC-064, "Why the base is not merged before every landing").
- **Split a long document many changes edit into small files,** as release notes are one file a change. It would avoid most of the day's clashes with nothing held. Not decided here: it is a choice of how each such document is laid out.

## Implications

- **Built in the capability:**
  - the tests of points 1 and 2 in each command that starts reviewers, the hold and its bypass, and the stop of point 5;
  - a command that makes the test alone, for a session that dispatches reviewers itself (point 4), and the line in the skill that dispatches reviewers;
  - the held change in the view of the work (point 6), and the clash in a merge build's brief (point 3).
- **DEC-025 is overturned in part.** Its top line reads "*Partially superseded by [project-management:DEC-090-clashes-caught-before-review], which overturns points 1, 2, 3, 6 and 7: a clash over code is caught before a review runs, and lanes are not built.*" Points 1, 2, 3, 6 and 7 stay as they stood, and so do the Implications bullets on the classification axes, `project/lanes.yaml`, the lane scripts, hooks and the mesh, which belong to them. Elsewhere, each edit with the pointer "(refinement per DEC-090)":
  - In its summary, "Lanes, each a lock on one area of the code, are named here, and are built once lived evidence answers the open questions below." reads "A clash over code is caught before a review runs, and the lanes this record named are not built (refinement per DEC-090)."
  - In its Context, "These need lived experience to settle. This record fixes the split and the terms, and the build of lanes waits for the evidence." reads "This record fixes the split and the terms, and DEC-090 meets the conflict over code without lanes (refinement per DEC-090)."
  - In its Decision's lead, "lanes for code surface" reads "a test before each review for code surface", and "Lanes are named here, and are built once lived evidence answers the open questions below ([COR-007]). The shape this record gives them is the starting design, which the record that builds them settles." reads "A clash over code is caught before a review runs, and lanes are not built (refinement per DEC-090)."
  - In its design table, the code-surface row reads "Code-surface conflict | A test merge before each review, with the default branch and the changes ahead (DEC-090) | Decided there", and the lane catalog row is removed.
  - In point 5, "Readiness on code surface waits for lanes." reads "Readiness reckons nothing from the code a Task touches, and a clash over code is caught before a review runs (refinement per DEC-090)."
  - In its open questions' lead, "The record that builds lanes answers these from lived experience." reads "DEC-090 sets aside the questions on lanes, 1, 2, 3, 5, 9, 10 and 11, since lanes are not built (refinement per DEC-090).", and "Field notes accumulate in the source scratchpad (`.pkit/scratchpad/active/2026-05-26-parallelization-primitive.md`)." reads "The source scratchpad is `.pkit/scratchpad/done/2026-05-26-parallelization-primitive.md`."
  - In its Rationale, the paragraph "**Why lanes wait.** …" reads "**Why lanes are not built.** The pool, the owner and the foundation of DEC-060 keep agents from colliding on one Task or on one shared choice, and DEC-090 catches a clash over code before a review runs, with no lock (refinement per DEC-090). Waits had their evidence first: prose read as waits held Tasks back for good, so DEC-085 decides them."
  - In its Alternatives, "It is what stands until lanes are built." reads "DEC-090 meets the code-surface conflict with a test before each review (refinement per DEC-090).", and "The bridge until lanes are built. Adopters keep the discipline by hand, and its field notes are the evidence the build reads." reads "Not taken: DEC-085 builds waits, and DEC-090 catches a clash over code (refinement per DEC-090)."
  - In its Implications, "A record of their own builds lanes once evidence answers the open questions, and adopters keep the manual discipline until then." reads "DEC-090 catches a clash over code, and builds no lanes (refinement per DEC-090).", and in its versioning bullet "The build of lanes, and that of waits, is" reads "The build of waits is".
  - Its source scratchpad paragraph opens with `.pkit/scratchpad/done/2026-05-26-parallelization-primitive.md`, and "The scratchpad stays open for the field notes, and retires per [COR-012] when the record that builds lanes is accepted." reads "The scratchpad retired per [COR-012] with DEC-090, which it produced."
- **DEC-066 is refined in place:**
  - In its Context, "It names lanes for the first, each a lock on an area of the code, built once lived evidence settles them. Until then it leaves that conflict to a manual discipline, and the rule above is that discipline in batch planning." reads "For the first, [project-management:DEC-090-clashes-caught-before-review] catches a clash before a review runs, and builds no lock. The rule above orders in batch planning the Tasks that share a file."
  - In point 1, "Saying so in that section lets a reader, and the record that builds lanes, tell the two apart (DEC-025)." reads "Saying so in that section lets a reader tell the two apart (DEC-025)."
  - In its Alternatives, "Not taken here: they wait for lived evidence, and a lock keeps Tasks apart without folding them. The record that builds lanes refines point 1." reads "Not taken: DEC-090 builds no lanes, and a lock keeps Tasks apart without folding them."
- **DEC-082 is refined in place:**
  - In "Why a shared file rides the dependencies", "which DEC-025 leaves to lanes until lived evidence settles them. Builds run at once give that evidence, and the merge settles any other overlap." reads "which no record builds. A clash over code is caught before a review runs instead (refinement per DEC-090)."
  - In its Alternatives, "The record that builds lanes may refine point 5." reads "DEC-090 builds no lanes, and catches a clash before a review runs."
- **DEC-085 is refined in place:**
  - In point 12, "is answered for waits and stays open for lanes." reads "is answered for waits.", and "Lanes still wait for the evidence the question asks for." reads "For lanes the question is set aside, since DEC-090 builds none (refinement per DEC-090)."
  - In its Implications, the bullet "**DEC-025 is refined in place.**" adds "Where those edits say that lanes wait, DEC-090 has DEC-025 say that they are not built (refinement per DEC-090).", and "Its source scratchpad then retires with the record that builds lanes." reads "Its source scratchpad then retires with DEC-090."
  - "**The scratchpad on parallel work** stays open for lanes, and retires when the record that builds lanes is accepted ([COR-012])." reads "**The scratchpad on parallel work** retires with DEC-090, which builds no lanes ([COR-012])."
- **DEC-064 is refined in place:**
  - In its Decision's lead, after "…reading the branch as behind." it adds "A command that starts the reviewers names it too, on a clash with the base or with a change ahead in review (refinement per DEC-090)."
  - In point 4, "**A named merge.** The landing command names the merge (point 1)." reads "**A named merge.** The landing command names the merge (point 1), or a command that starts the reviewers does, on a clash (refinement per DEC-090)."
- **DEC-063 is refined in place:** in point 3, "for a resumed build, the question and the answer (point 6)." reads "for a resumed build, the question and the answer (point 6); for a merge of the base on a clash, the files that clash and the change whose merge brought it (refinement per DEC-090)."
- **DEC-024 is refined in place:** in its point on bounded growth, "as `project/workstreams.yaml` ([project-management:DEC-018-workstream-taxonomy-and-lifecycle]) and `project/lanes.yaml` (forthcoming)." reads "as `project/workstreams.yaml` ([project-management:DEC-018-workstream-taxonomy-and-lifecycle])."
- **DEC-045 is refined in place:** "a third overlapping partition (DEC-018 workstreams, DEC-025 lanes, and now instances)" reads "a second overlapping partition (DEC-018 workstreams, and now instances)". Its line on the mesh, "the same stance DEC-025 takes for lanes", stands, since DEC-025's mesh bullet stands with the points it belongs to.
- **The claim on DEC-025 point 7** ends, since this record overturns the point (COR-076 point 4): its issue closes as not planned, and an issue of its own claims this record's build.
- **The scratchpad on parallel work** retires as having produced this record ([COR-012]).
- **This record's change** is a decision only, and declares no surface change. The changes that build it declare theirs.
