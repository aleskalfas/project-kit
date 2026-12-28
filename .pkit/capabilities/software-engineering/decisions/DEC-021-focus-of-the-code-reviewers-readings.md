---
id: DEC-021
title: The code reviewer's two readings each have a focus, and a shown break of the task blocks
status: accepted
date: 2026-12-26
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

> **Partially superseded by [project-management:DEC-108].** The review command now says what the other reading looks for and asks for anything else found. Overturned: the first and the last sentence of each focus's text in point 1, and "These are the words tested". A project may list other focuses.

**In plain terms:** the `code-reviewer` reads each change twice. The first reading checks that the change does what its task says. The second tries to break it with odd input. Each still reports anything else it finds. Where the change is shown not to do what the task says, that blocks.

Say a task adds a command that scores a folder of notes and promises to name every bad file. The first reading tries that promise, and may find that one broken folder hides the other bad files. The second leaves a page out of the list, and may find its quotes counted as wrong without a word.

## Context

The `code-reviewer` reads each change twice with one brief ([software-engineering:DEC-019-code-reviewer-reads-twice]). A capability may give each reading a focus ([project-management:DEC-107-focus-of-each-reading], whose Context gives the test). There, the reading on the task blocked 9 real faults alone, and the one on breaking the change blocked 12. Six were found by both. A thirteenth block of the second could not be reproduced and is not counted.

Two accepted records keep the reviewer from the first focus: whether a change meets its criteria is the work tracker's question, never the reviewer's ([software-engineering:DEC-002-code-review-panel] point 3, [software-engineering:DEC-006-development-process] point 1). So the reviewer reads the task only for its tests and for the cases it names.

## Decision

**The `code-reviewer`'s first reading looks first at what the task says, and its second at what breaks the change. The reviewer also checks that the change does what its task says, and a shown break of it is an objective failure.**

### 1. The two focuses

The panel's contribution gives them in this order:

1. **"what the task says":** *Another run of you reads this change beside you, for what breaks on odd input. Your focus is the task: take each thing the task and the description say, work out what must be true for it to hold, and check it in the code and by running it. Report anything else you find too.*
2. **"what breaks it":** *Another run of you reads this change beside you, for whether it does what the task says. Your focus is breaking it: feed it odd, empty, broken and unexpected input, settings, files and order of steps, and look for a wrong result in silence, a crash or a loss. Report anything else you find too.*

These are the words tested. Where the reviewer may not run the change's code, it follows its focus by reading, as its definition says of its other steps.

### 2. A break of what the task says

- **It blocks as an objective failure,** as a break of what the change's description promises does ([software-engineering:DEC-018-what-the-task-leaves-unsaid] point 3), in either reading. The block names the task's words, the input, and what comes out instead.
- **Only behaviour the task states.** Where the task's words can be read in two ways, and the change fits one, the finding is advice.
- **The tracker still ticks the criteria,** and the merge still waits on that. The reviewer adds a check and takes none over.

### 3. Later reviews

In a later review of a change, each focus applies within DEC-018 point 4's bound: what the author changed since, and what blocked before and still fails.

## Rationale

**Why these two.** They are the two halves of the search for faults in behaviour: what was promised, and what nobody promised or thought of. The second alone found more than two readings with one brief, and the first found three faults it missed.

**Why a break of the task blocks.** An agent builds from the task with nobody to ask, and ticks the criteria itself or has another agent do it. A run that shows a stated behaviour missing leaves nothing to judge.

**Why both keep "report anything else".** A fault seen and left out because it is the other reading's would be lost where the other misses it.

### Alternatives considered

- **Both readings on breaking the change.** Not taken: the first focus found faults the second missed. Nothing measured says what two of the second would find together.
- **A third focus, such as structure.** Not taken: the test measured behaviour alone, and the reviewer's structural lines already bind in every reading.

## Implications

- **Rests on** [project-management:DEC-107-focus-of-each-reading], which lands in the same change. The change's changeset declares the project-management version it needs.
- **Edits to accepted records,** made once a person accepts this one ([pkit:COR-066] point 5), each citing this record:
  - **DEC-019's Decision,** refined: *each reading has a focus of its own (DEC-021).*
  - **DEC-002 point 1,** its sentence on the two runs, refined: *each has a focus of its own (DEC-021).*
  - **DEC-002,** overturned in part. DEC-021 joins its *Partially superseded* line, which gains: *"DEC-021 overturns point 3's "Whether the change meets its criteria is the work tracker's question, not the reviewer's" and its "and for nothing else", for the check that the change does what its task says: the reviewer makes that check too, and the tracker still ticks the criteria."*
  - **DEC-006,** overturned in part. DEC-021 joins its *Partially superseded* line, which gains: *"DEC-021 overturns point 1's "never the reviewer's", for the check that a change does what its task says, which the `code-reviewer` makes too."*
  - **DEC-018 point 3,** its list of objective failures, refined: *and a break of what the task says the change does (DEC-021 point 2).*
  - **DEC-018 point 4,** refined: *each reading's focus applies within this bound (DEC-021 point 3).*
- **The `code-reviewer`'s definition** takes points 2 and 3, with a changeset saying that the review gate gets stricter.
- **Documents.** The README and the user guide say what each reading looks for.
- **No migration:** no file a project owns changes.
