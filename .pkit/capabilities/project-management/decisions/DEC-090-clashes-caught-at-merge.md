---
id: DEC-090
title: A clash between running Tasks is caught when a change merges and before a review runs, and no lane locks code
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

**In plain terms:** two Tasks that run at once and change the same code clash when the second one merges, and someone has to untangle them. This record catches the clash early, rather than locking code ahead of the work.

- **Right after a change merges,** the command that merged it test-merges each other running Task's branch with the new default branch, in memory, and tells each Task that now clashes which files clash. Its session merges the default branch in while its work is still fresh.
- **Before any reviewer runs,** the command that starts the review makes the same test, so no review is spent on a change that must change again.
- **Tasks plainly about the same code** are still ordered at planning, by an ordinary wait.
- **Lanes,** the locks on areas of the code that the record on parallel work named for later, are not built. No Task lists the files it will change, and nothing waits on a lock.

Say two Tasks each add a check to the same function of the merge command, and the first merges. A minute later the second Task holds a note naming the merged change and the function's file. Its builder merges the default branch, resolves the clash in a few minutes, and the second Task is reviewed once, on code that already holds the first.

## Context

The record on parallel work keeps two conflicts apart: two Tasks that change the same code, and a Task that needs another's outcome ([project-management:DEC-025-parallelization-primitive]). Waits meet the second ([project-management:DEC-085-issue-waits]). For the first, DEC-025 named lanes, each a lock on one area of the code, gave them a starting design, and left them to be built once lived parallel work answered its open questions on them (its point 7). Meanwhile the planner orders Tasks whose notes name a file both change ([project-management:DEC-066-fold-tasks-that-share-a-file]), and the merge settles any other overlap.

Parallel work in this capability's own source project shows what the merge costs. Two Tasks of one Feature each added a check to the same functions of the commands that merge a change. Each was built and reviewed apart. The first merged, and the second then clashed with it in both commands. Its builder resolved the clash, and every reviewer and the continuous integration ran again, about an hour and a half more. A third change to the landing command, from another session, merged next and clashed with the second once more. On the same day two more clashes were in the capability's user guide and one in the command reference, each two changes editing one passage of a long document that nearly every change edits.

The person decided on 3 December 2026 that the conflict over code is met now, from parallel work that can be foreseen, rather than after more is lived. Weighing lanes against that day's clashes showed two things:

- **Which files a Task changes is not known before it starts.** The main file usually is. The tests, the helpers it turns out to need, and the guide's lines on its use are found as the work goes.
- **Most clashes were in documents nearly every change edits.** A lock on such a file would have every change wait for every other.

What cost the hour and a half was not the clash itself but finding it late: after reviews and checks had run on a head that then had to change.

## Decision

**A clash between two running Tasks is caught as early as it can be known for sure. Right after a change merges, the command that merged it test-merges each other running Task's branch with the new head and posts a note on each Task that now clashes. Before a reviewer runs on a change, the command that starts the review makes the same test, and stops on a clash. The Task's session takes in the default branch on a clash, while its work is fresh. A branch is pushed as it grows, until its pull request opens, so the test can see it. Tasks plainly about the same code are ordered at planning by an ordinary wait. Lanes are not built.**

Here a Task is *running* from its start until its change merges or it closes: while it is In Progress or in Review ([project-management:DEC-006-state-machine-and-cascade]). Its *branch* is its open pull request's head, or else the branch on the project's remote that the branch convention names for it ([project-management:DEC-013-branch-and-pr-conventions]). A *test merge* merges two heads from the repository's objects alone: it checks nothing out, runs nothing, and writes nothing.

### 1. A merge checks each other running Task's branch against the new head

Right after a change merges into the default branch, the command that merged it test-merges each other running Task's branch with the new head.

- **A clash** posts a note on the Task. The note names the change that merged and each file the two clash in. It is posted once for each merged change and Task.
- **No clash** posts nothing.
- **A branch it cannot read,** one not pushed or whose read failed, is listed in the command's output with its Task, as not checked. It is never passed over in silence.
- **Its cost** is one fetch, and one test merge for each running Task with a branch it can read. It runs after the merge, so it never delays a merge or undoes one. A failure of the test is reported in one line, and the merge stands.
- **A merge made outside the capability's commands,** such as on the host's page, is not checked when it happens. The next merge through them tests against the head as it then stands, and point 2 catches the rest.

### 2. A review starts only on a head that merges cleanly with the default branch

Before a reviewer runs on a change, the command that starts the review test-merges the change's head with the default branch's tip. On a clash it stops before any reviewer runs, naming the files that clash and the merge to make ([project-management:DEC-064-base-merge-named] point 1, "A conflict"). Every command that starts reviewers makes this test. None waits for the host's reading of a conflict, which may not be settled (DEC-064 point 2).

Without a clash the review starts as before. The default branch is not merged in only because it moved on (DEC-064 point 4).

### 3. The Task's session takes in the default branch on a clash, while the work is fresh

Whoever works on a Task named in a note merges the default branch into the Task's branch at its next step, and resolves the clash before it asks for a review (DEC-064 point 4, "A conflict"). In a project with a topology, the seat that holds the Task's claim makes that merge through the build command ([project-management:DEC-063-task-builder] point 1). A build already running ends first, and the seat takes in the default branch at its hand-back, before it pushes and asks for the reviews.

### 4. A branch is pushed as it grows, until its pull request opens

Where whoever builds a Task may push its branch, the branch is pushed after each commit until its pull request opens, so point 1 sees it. Before the pull request opens, a push starts none of the checks a project runs on pull requests.

In a project with a topology, only the seat pushes, once a build ends, and that stands (DEC-063 point 7). A running build's work is tested at its hand-back (point 3). Until then, point 1 lists its Task as one it could not check.

### 5. Tasks plainly about the same code are ordered at planning

Where two Tasks will plainly change the same code, the planner orders them with an ordinary wait, as DEC-066 point 1 says, so the later starts from the earlier's merge. Readiness reckons nothing from the code a Task touches. No Task lists the files it will change, and no lock holds one back.

### 6. Lanes are not built

DEC-025 named lanes, each a lock on an area of the code, with a starting design: a `lane:<slug>` label on each issue, a catalog of lanes, and the commands that keep it (its points 1, 2, 3 and 6). It left their build for later (its point 7). This record overturns those five points. The conflict over code is met by points 1 to 5.

## Rationale

**Why no lock.** A lock acts before the work, so it must know what the work will change. That is known only in part before a Task starts, so a lock either misses a clash or holds back work that would not clash. Reading what a Task will change from its notes is a reading of prose, and no refusal rests on such a reading ([project-management:DEC-085-issue-waits], "Why a hint is flagged, not refused"). Where the files are known, the clashes were mostly in documents nearly every change edits, and a lock there would make most changes wait for each other.

**Why at the merge.** A clash is certain only once one of the two changes is on the default branch, and the merge is the first moment it is. Caught then, it costs the builder a merge while the work is fresh. Caught at the landing, it costs every reviewer and every check a second run.

**Why before the review too.** A note can be missed, a merge can be made outside the capability's commands, and a build may run on while the default branch moves. The test before the review is the last moment the clash costs no review. It merges the default branch only on a clash, so it adds none of the costs DEC-064 sets against merging the base before every landing.

**Why a note, not a stop.** The work on the clashing Task may be half done, and only its session knows when a merge fits. A note leaves that to it, and point 2 holds the review until the clash is gone.

**Why push before the pull request opens.** A branch kept only in a builder's clone is invisible to point 1. A push before the pull request opens starts no check, so it costs nothing but the push.

**Why a topology's builds are not pushed as they grow.** A build's commits run only in its sandbox until a person reviews them, and only the seat pushes them (DEC-063 point 7). Pushing them as they grow would undo that for a cheaper clash. The seat tests at the hand-back instead, which still comes before any review.

**On the day's clashes.** The two Tasks that each added a check to the merge commands would have been ordered at planning (point 5), since one planner filed both as siblings under one Feature. Had they run at once, the note would have reached the second as the first merged, and its review would have run once. The third change, from another session, would have posted a note too. The second Task's session would then have merged before its landing started the reviews. The clashes in the guides would have been found at the merge and resolved before review, with no change waiting on another.

### Alternatives considered

- **Lanes declared by paths, locking a Task's start.** A first draft of this record. Rejected: it reads a Task's files from its notes before it starts, which is a guess, and a lock on the guides would serialise most changes.
- **Each Task lists the files it will change, as exact locks.** Rejected: no one knows the full list before the work, so the list is either short and misses clashes or padded and holds work back.
- **Merge the default branch into every running branch after each merge.** Rejected: every running change pays a new head, its checks and its answers asked again, for clashes most of them do not have (DEC-064, "Why the base is not merged before every landing").
- **Prefer lane-free Tasks in the pool, refusing nothing.** Rejected for now: it still needs to know a Task's files before it starts.
- **Split a long document that many changes edit into small files,** as release notes are one file a change. It would avoid most of the day's clashes with nothing waiting. Not decided here: it is a choice of how each such document is laid out, for a record or a change of its own.

## Implications

- **Built in the capability:**
  - the test merge after each merge, in the commands that merge a change, with the note and the list of Tasks not checked (point 1);
  - the test before the reviewers, in each command that starts them (point 2);
  - the note's place in what a worker reads of its claimed Task, and the seat's test at a build's hand-back (point 3);
  - the instruction to push a branch as it grows (point 4), in the skill a builder follows.
  - A build that runs the default branch's commands needs no change to them beyond these.
- **Edits to DEC-025**, made once this record is accepted: its top line reads "*Partially superseded by [project-management:DEC-090-clashes-caught-at-merge], which overturns points 1, 2, 3, 6 and 7: a clash over code is caught when a change merges and before a review runs, and lanes are not built.*" The rest of its body stays as it stood.
- **Edits to DEC-066**, made once this record is accepted:
  - In its Context, "It names lanes for the first, each a lock on an area of the code, built once lived evidence settles them. Until then it leaves that conflict to a manual discipline, and the rule above is that discipline in batch planning." reads "For the first, [project-management:DEC-090-clashes-caught-at-merge] catches a clash when a change merges and before a review runs, and builds no lock. The rule above orders in batch planning the Tasks that share a file."
  - In point 1, "Saying so in that section lets a reader, and the record that builds lanes, tell the two apart (DEC-025)." reads "Saying so in that section lets a reader tell the two apart (DEC-025)."
  - In its Alternatives, "Not taken here: they wait for lived evidence, and a lock keeps Tasks apart without folding them. The record that builds lanes refines point 1." reads "Not taken: DEC-090 builds no lanes, and a lock keeps Tasks apart without folding them."
- **Edit to DEC-082**, made once this record is accepted: in its Alternatives, "The record that builds lanes may refine point 5." reads "DEC-090 builds no lanes, and catches a clash once a change merges."
- **The scratchpad on parallel work** retires as having produced this record ([COR-012]).
- **This record's change** is a decision only, and declares no surface change. The changes that build it declare theirs.
