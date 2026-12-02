---
id: DEC-090
title: A lane is an area of the code a project declares by its paths, and a Task does not start while another in flight holds a lane its files fall in
status: proposed
date: 2026-12-03
author: Aleš Kalfas <kalfas.ales@gmail.com>
takes-up:
  - "project-management:DEC-025#7"
---

**In plain terms:** two Tasks that change the same code at once collide when the second one merges, and someone has to untangle the two. A *lane* stops that before it starts. A project names the areas of its code where collisions cost, each by its paths, such as `lane: pm-guide, paths: .pkit/capabilities/project-management/README.md`. Each Task's lanes come from the files it changes: no one tags it. A Task is not started while another Task already in flight holds one of its lanes, and it starts once that Task merges.

- **Say** "fix the login timeout" is in progress and changes `src/auth/session.py`, which falls in the lane `auth`. "Add password reset" plans to change `src/auth/reset.py`, in the same lane. Its start is refused, naming the login fix, and it is offered again once the login fix merges.
- **A lane is not a workstream.** A workstream says what an issue is about, one for each issue, and never holds work back. A lane says which code a Task changes, none or several for each Task, and does nothing but hold work back.
- **A project with no lanes** declared runs as before.

## Context

The record on parallel work keeps two conflicts apart: two Tasks that touch the same code, and a Task that needs another's outcome ([project-management:DEC-025-parallelization-primitive]). Waits handle the second ([project-management:DEC-085-issue-waits]). For the first, DEC-025 named lanes, each a lock on one area of the code, and gave them a starting design: a `lane:<slug>` label on each issue, a catalog of lanes, and four commands to keep it. It left lanes to be built once lived parallel work answered its open questions on them (DEC-025 point 7).

Until now the first conflict has a planning rule only. The planner orders two Tasks whose notes name a file both change, and plans them as one Task where they belong together ([project-management:DEC-066-fold-tasks-that-share-a-file]). It sees only what the notes name, and only within what one planner plans. Work filed apart, planned by other sessions, or whose files the notes did not foresee, still collides.

Parallel work in this capability's own source project shows where. On one day, builders running at once collided four times: twice on the capability's user guide, once on the command reference, and once on the script that lands a change, where two features changed the same function from two sessions. Each time a builder merged the default branch in and resolved the conflict, and the reviewers judged the change again.

The person decided on 3 December 2026 that lanes are designed now, from the parallel work that can be foreseen, rather than after more is lived.

## Decision

**A lane is an area of the code that a project declares by its paths. A Task's lanes are those its files fall in, read from what it plans to change and, once started, from what its branch changes. A Task is not started while another Task in flight holds a lane it would hold: its start is refused, a person may bypass the refusal with an audit, and the shared pool does not offer it. An overlap that appears only after both have started is reported at review, never refused. A lane is no classification and carries no label, so it works the same over labels and over a board, and the one command it needs lists the lanes and what holds each.**

Here a Task is *in flight* from its start until its change merges or it closes: while it is In Progress or in Review ([project-management:DEC-006-state-machine-and-cascade]).

### 1. A lane is an area of the code, declared by its paths

A project declares its lanes in its lane catalog, a file of its own beside its workstream catalog ([project-management:DEC-018-workstream-taxonomy-and-lifecycle]). Each lane has:

- **a slug,** which names it;
- **a description,** which says what code it covers and why changes to it collide;
- **its paths,** one or more patterns relative to the repository's root, such as `src/auth/**` or a single file.

A project declares lanes only where collisions cost it, such as a file every change edits in place or a module several Tasks change at once. A file no lane's paths match holds no lane. A project with no catalog, or an empty one, has no lanes, and nothing in this record applies to it.

### 2. A Task's lanes come from its files

A Task holds each lane that one of its files falls in. Nobody declares a Task's lanes: they are read from two sources.

- **Before it starts:** the files its implementation notes name as changed, as [project-management:DEC-066-fold-tasks-that-share-a-file] point 1 counts them. A file the notes name only for context, or that the Task only adds to, does not count.
- **Once it starts:** those files, and every file its branch changes against the branch it merges into.

A Task whose files fall in two lanes holds both. A Task whose notes name no file holds no lane until its branch changes one. Where the branch cannot be read, the Task holds the lanes its notes give, and the command that reads it says the answer is not whole.

### 3. A Task does not start while another in flight holds one of its lanes

A Task is *held by a lane* when it would hold a lane that another Task in flight holds. A held Task is not ready on code:

- **Its start is refused.** The refusal names each lane and the Task that holds it. It is bypassable with audit ([project-management:DEC-014-validation-severity-model]): a person who chooses to run both at once passes a reason, which is posted on the Task before it starts. No agent bypasses it on its own.
- **The shared pool does not offer it.** Where the project runs a topology of seats, the pool skips a held Task, as it skips a Task with an open wait ([project-management:DEC-059-topology-of-seats] point 7).
- **It is offered again** once the Task that holds the lane merges or closes. The lock writes nothing on either issue. It is read again at each start and each reckoning of the pool, so it ends with no step of anyone's.

Among several Tasks held by one lane, the pool's order decides which starts next, the highest in priority first.

### 4. An overlap that appears after both started is reported, not refused

A Task's branch may come to change a file in a lane another Task in flight holds, which neither Task's notes foresaw. The review of each change reports it, naming the lane and the other Task, so that the second to land expects to merge the first. Nothing is refused: the work is done, and a merge settles the overlap at less cost than holding a finished change back.

### 5. A lane is not a workstream, and joins no axis

A workstream classifies an issue: each issue has one, for planning and reporting, and it never holds work back ([project-management:DEC-018-workstream-taxonomy-and-lifecycle]). A lane only holds work back: a Task holds none, one or several, read from its files. So a lane joins none of the classification axes ([project-management:DEC-012-classification-axes]), and no label or board field carries it. A Task's lanes are read from the catalog, its notes and its branch alone, so they work the same over a label substrate and over a board ([project-management:DEC-036-substrate-pluggable-adoption]).

### 6. The catalog is kept by hand, and one command lists the lanes

The lane catalog is the project's file, edited by hand and checked when the project validates: each lane has a slug, a description and at least one path, and no two lanes share a slug. Since no issue carries a lane, renaming, merging or splitting a lane changes only the catalog, and needs no command of its own. One command lists the lanes, with the Tasks in flight that hold each.

## Rationale

**Why lanes come from paths, not from a label.** A label is set by hand, before the work, by someone guessing which code it will touch, and is forgotten or wrong as the work moves. The files are what collide. Reading the lanes from the files a Task names and changes needs no one to tag anything, and stays true as the branch grows. A lane declared by paths still lets a project choose how coarse its locks are.

**Why a project declares its lanes, rather than every file being one.** Two Tasks may change one file without colliding, such as two new sections in a long guide, and a lock on every shared file would make most Tasks in an active area wait for each other. Declaring only the areas where collisions cost keeps the work parallel elsewhere. In this capability's own source project, a lane on the script that lands a change would have held back the second feature that changed its function. Whether the guides earn a lane is the project's call: each of their collisions cost one merge.

**Why a start is refused, while a later overlap is only reported.** Before a Task starts, holding it back costs nothing but time, and it saves a merge and a second review. After both have started, refusing one throws away work, or holds a finished change for an unrelated one. So the lock acts at the start, and the merge settles what no one foresaw.

**Why in flight means In Progress or Review.** A Task holds its code from the moment someone changes it until its change lands. Review counts, since its change is not yet on the default branch and a second change to the same code would collide with it. An owner's claim or an assignee are not used: they say who works on a Task, and a Task whose claim lapsed still has a branch that will collide.

**Why the bypass needs a person.** Two Tasks in one lane may be planned to run at once, with their merge accepted as a cost. That is a person's call about time against rework, so a person makes it, and the audit keeps the reason.

**Why the lane lifecycle shrinks to one command.** DEC-025's starting design kept a label on each issue, which made renames and merges touch issues. With lanes read from files, the catalog is the only state, and a hand edit checked by validation keeps it ([COR-007]).

### Alternatives considered

- **Every file its own lane.** No catalog to keep. Rejected: most Tasks in an area would wait for each other over files they edit apart without conflict.
- **A `lane:<slug>` label set by hand.** DEC-025's starting design. Rejected for the reasons above: a guess before the work, set by hand, and tied to the label substrate.
- **Report only, never refuse.** Lighter, and keeps all work parallel. Rejected: it leaves the cost this record exists to avoid, a builder's merge and a second review, to be paid every time.
- **Lanes as waits.** Write a wait from the later Task to the holder. Rejected: a wait records that one outcome needs another, and would outlive the lock, needing someone to remove it ([project-management:DEC-085-issue-waits]).

## Implications

- **Built in the capability:** the lane catalog and its validation; reading a Task's lanes from its notes and its branch; the refusal at the start, with its bypass; the pool skipping a held Task; the review's report of a later overlap; and the command that lists the lanes. Tasks under the Feature that claims DEC-025's build of lanes build them.
- **This capability's own source project** declares the lanes it needs in its catalog, starting with the script that lands a change.
- **Answers to DEC-025's open questions:** question 1 by the definition of *in flight* above; question 2 by point 2, a Task holding every lane its files fall in; question 3 by point 5, no axis; question 5 by point 1, a slug, a description and paths; question 9 by point 6, no lifecycle commands but a listing; question 11 by point 5, the same over labels and a board.
- **Edits to DEC-025**, made once this record is accepted:
  - its plain-terms summary's last sentence becomes "Lanes, each a lock on one area of the code, are decided by [project-management:DEC-090-lanes-lock-code-areas].";
  - its Decision's lead replaces "Lanes are named here, and are built once lived evidence answers the open questions below ([COR-007]). The shape this record gives them is the starting design, which the record that builds them settles." with "Lanes are decided by [project-management:DEC-090-lanes-lock-code-areas], which settles the starting design points 2, 3 and 6 gave them.";
  - its design table's rows for the code-surface conflict and the lane catalog read "A lane for each area a project declares by its paths, held by the Tasks whose files fall in it (DEC-090)" and "The project's lane catalog: slug, description and paths (DEC-090)", each "Decided there";
  - points 2, 3 and 6 each end with "DEC-090 settles this starting design: lanes carry no label, a catalog entry gains its paths, and one command lists the lanes (refinement per DEC-090).";
  - the open questions' lead adds "DEC-090 answers questions 1, 2, 3, 5, 9 and 11.";
  - point 7 stays as it stood, taken up by this record (COR-076 point 3).
- **Edit to DEC-059 point 7:** its first kind of ready Task adds "and that no lane holds back ([project-management:DEC-090-lanes-lock-code-areas] point 3)".
- **Edit to DEC-066's Context:** "built once lived evidence settles them" becomes "decided by [project-management:DEC-090-lanes-lock-code-areas]". DEC-066 stands: the planner still orders and folds Tasks whose notes share a file, and lanes catch what planning did not see.
