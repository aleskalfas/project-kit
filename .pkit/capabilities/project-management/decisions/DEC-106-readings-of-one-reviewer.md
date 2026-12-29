---
id: DEC-106
title: A required reviewer may read a change more than once, and its readings make one verdict
status: accepted
date: 2026-12-26
author: Aleš Kalfas
---

> **Partially superseded by [project-management:DEC-107-focus-of-each-reading].** Where a rule or a project names focuses (refinement per [project-management:DEC-108-project-sets-the-focuses]), a reading is told that another exists and what it looks for. Overturned there: point 2's "In that run it is told nothing of another reading"; and "Each reading has the brief and the head a single review has", for the focus added to it. Each passage stays as it stood. The rest stands.

**In plain terms:** one run of a reviewer misses faults another run of the same reviewer finds. So a capability that brings a reviewer may ask for two or more readings of each change. They run side by side and don't see each other. The pull request still gets one verdict from that reviewer, holding the findings of every reading, and it asks for changes where any reading does. A project may set the number itself, 1 among them.

Say a change loses data when a file is empty. The first reading approves, the second blocks on it. The one verdict posted asks for changes, names the lost data, and shows what each reading said.

## Context

`review-pr` starts each required reviewer once ([project-management:DEC-032-conditional-reviewer-requirements]). The gate counts each reviewer's latest verdict alone ([project-management:DEC-028-agent-as-approver-paths], step 4). So a second run posted on its own would replace the first, and a fault only the first found would be lost.

## Decision

**A capability that contributes a reviewer may name how many times it reads each change, and the project's own number wins over it. The local path starts the readings side by side, each without the others' findings, and posts them as the reviewer's one verdict. That verdict approves only where every reading approved.**

### 1. The number of readings

- **The capability's.** A rule of the reviewer contribution (DEC-032 D2) takes an optional whole number of 1 or more, the *readings* its reviewer takes. Left out, it is 1. Where several rules require one reviewer of a change, the highest among them counts.
- **The project's.** The project's configuration may name a number for any reviewer, a baseline one among them. It wins, whether it is higher or lower. The number counts as the default branch holds it, and a project may list focuses instead, which give the number (refinement per [project-management:DEC-108-project-sets-the-focuses] points 2 and 3).
- **A number that cannot be read** fails the review, naming the file and the reviewer. It is never read as 1. A project's number for a reviewer nothing registers is reported by `pre-check`.

### 2. Each reading is a review of its own

Each reading has the brief and the head a single review has, and a folder of its own in the agent workspace for its files, which the brief names. In that run it is told nothing of another reading and handed none of its findings. The readings run at once, each counted as a run of its own within the bounds on runs at one time ([project-management:DEC-082-pace-of-subagents]).

### 3. The readings make one verdict

- **It approves only where every reading approved.** Where any reading asks for changes, it asks for changes.
- **It keeps every finding.** One comment, under the reviewer's one verdict line, holds each reading's verdict and its findings word for word. Each reading's part of the comment is headed by its number and, where it has one, its focus's name (refinement per [project-management:DEC-107-focus-of-each-reading] point 3). The join closes whatever a reading's text leaves open, so the comment read whole gives the same findings as each reading read alone. A `[block]` binds, a judged block may be contested and a `[person]` finding holds a merge, whichever reading made it. A judged block two readings give with the same judged line and the same first line of the finding counts once for a contest and its ruling. One they word differently is contested in each.
- **An incomplete verdict.** A reading that gave no verdict, or could not review, makes the reviewer's verdict incomplete, and an incomplete verdict never approves. Where a run may merge on the delegation setting, a reading that failed, or lacks an answer asked for, runs once more before the join (refinement per DEC-109).
  - Where a finished reading asks for changes, the verdict is posted, with a `[block]` line the command writes for each missing reading. Nobody may contest that line, so a ruling on another block never lets the change pass without the missing reading.
  - Where every finished reading approved, nothing is posted. The run prints what they found.
  - Either way the run fails and names the reviewer, and the next run takes all its readings again.
- **The gate does not change.** It still counts each reviewer's latest verdict, judges whether it is fresh, and takes an override of the reviewer ([project-management:DEC-050-per-reviewer-override]). A reviewer whose verdict went stale takes all its readings again. A changed number counts from the reviewer's next run, and a verdict that stands goes on counting.

### 4. The local path alone

A reviewer that posts its own verdict through the remote path reads as often as whatever starts it decides.

## Rationale

**Why one verdict.** The gate, its freshness, its overrides and every command that reads a verdict work on one verdict for each reviewer. Joined before posting, the readings reach them all, and only two things learn of them: a contest, that two blocks may be worded alike, and the choice of whom to run again, that a verdict may be incomplete.

**What it costs.** Two readings rarely word one fault alike, so a disputed fault often takes two contests and two rulings. Where the bound on runs at one time is lower than the runs a review needs, some wait their turn.

**Why any reading's block binds.** A block names what is wrong and how it shows. A reading that did not see the fault gives no reason against it. The builder contests a block that is wrong, as before.

**Why the readings are kept apart.** A reading handed the first one's findings tends to confirm them. The gain comes from looking again.

**Why the project's number wins.** The project pays for each reading.

### Alternatives considered

- **A second reviewer under another name.** Not taken: it needs no change here, but keeps two copies of one definition, two names in every gate line and two to override.
- **A vote, or the majority.** Rejected: it would drop the fault only one reading found, which is what a second reading is for.
- **A second reading only on large or risky changes.** Not taken: nothing measured tells which changes hide faults from one reading, so a rule for what is risky would be a guess.
- **Post nothing where a reading is missing.** Not taken: a fault the finished reading found would be lost, and an earlier approval that still stands would let the change merge past it.
- **A run that merges the findings into one list.** Not taken: a third run to pay for, which may drop or soften a finding.

## Implications

- **Edits to accepted records,** made once a person accepts this one ([pkit:COR-066] point 5), each citing this record:
  - **DEC-028, "CHANGES_REQUESTED behaviour",** refined: *a reviewer that reads a change more than once posts one verdict for all its readings, which approves only where every reading approved (DEC-106 point 3). The latest verdict still wins over an earlier one.*
  - **DEC-028, "Finding tags",** refined: *the review command writes a `[block]` line for a reading that gave no review. No fix answers it, nobody may contest it, and the next review clears it (DEC-106 point 3).*
  - **DEC-028, "Verdict-line grammar and the consumer scan contract",** refined: *for a reviewer that reads a change more than once, a reading with no verdict line makes the joined verdict incomplete (DEC-106 point 3).*
  - **DEC-032 D2,** refined: *a rule may also name how many times its reviewer reads a change (DEC-106 point 1).*
  - **DEC-032 D4,** refined: *it starts a reviewer as many times as DEC-106 point 1 gives, side by side, and posts one verdict for them.*
  - **DEC-082 points 2 and 4,** refined alike: *each reading of a reviewer that reads a change more than once counts as a reviewer here (DEC-106 point 2).*
  - **DEC-091 point 2,** refined: *a judged block two readings of one reviewer word alike is one block for its contest and its ruling (DEC-106 point 3).*
  - **[pkit:ADR-102] point 2,** refined: *each reading of a reviewer counts as a reviewer here ([project-management:DEC-106]).*
- **Built in the change that lands this record,** with [software-engineering:DEC-019-code-reviewer-reads-twice]: the contribution's field and its check, the project's setting and `pre-check`'s report of it, the readings in `review-pr`, which `land-work` runs, the slots they take, the contest of a block worded alike, and the README.
- **No migration.** Both the field and the setting are optional, and without them each reviewer reads once.
