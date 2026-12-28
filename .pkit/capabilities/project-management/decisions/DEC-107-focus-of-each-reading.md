---
id: DEC-107
title: A capability may give each reading of its reviewer a focus of its own
status: accepted
date: 2026-12-26
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

> **Partially superseded by [project-management:DEC-108].** A project may list a reviewer's focuses, and the review command says what the other readings look for. Overturned there: point 1's "which asks for anything else found too"; point 2's "A reviewer that reads once takes none, whoever set the number", for a project's list of one, and its "since a focus may tell of a reading that never runs"; point 3's "It may say that another reading exists"; and the rejected alternative "The project names the focuses".

**In plain terms:** where a reviewer reads a change more than once, the capability that brings it may tell each reading what to look for first. One reading may check that the change does what its task says, while the other tries to break it. Each still reports whatever else it finds, and the pull request still gets one verdict.

## Context

A required reviewer may read a change more than once, side by side, and its readings make one verdict ([project-management:DEC-106-readings-of-one-reviewer]). Every reading there has one brief, so what differs between two of them is chance.

On 26 December 2026 the `code-reviewer` read four finished changes twice with one brief, and twice with a paragraph added to each brief that gave it a focus. The mark to pass was set before the run.
- With one brief, the two readings together blocked 9 distinct real faults. With a focus each, they blocked 15.
- One more block of the second pair could not be reproduced by hand and is not counted. No other block on behaviour was false, and the price was about the same.

The test is small: four changes to one tool, one pair of readings each way. It counted faults in behaviour alone, so it does not show whether readings with a focus see less of the rest, such as structure. The focus and the knowledge of the other reading came together, so it does not tell their effects apart.

## Decision

**A rule of the reviewer contribution may name a *focus* for each reading its reviewer takes: a short text added to that reading's brief, which says what to look for first. The reading still reports whatever else it finds, and what binds does not change. The joined verdict names each reading by its focus.**

### 1. What the capability names

- **A list of focuses,** optional, beside the rule's number of readings (DEC-106 point 1). Each has a name of a few words, on one line, which people see, and a text, which the brief carries and which asks for anything else found too.
- **As many as the readings.** A list longer or shorter than the rule's number of readings, or a focus without its name or its text, fails the review, as a number that cannot be read does. Two focuses of one list never share a name, a key the list does not know fails the review, and a released focus keeps its name (refinement per [project-management:DEC-108-project-sets-the-focuses] points 5 and 6).
- **One rule's list counts.** Where several rules require one reviewer of a change, the focuses come from the rule whose number of readings counts, the first of them on a tie. Where that rule names none, the reviewer has none. A project's list wins over the rule's (refinement per [project-management:DEC-108-project-sets-the-focuses] point 1).

### 2. Which reading takes which

- **In order.** The first reading takes the first focus, the second the second.
- **None where fewer readings run than there are focuses,** as where the project sets the number to 1, since a focus may tell of a reading that never runs. A reviewer that reads once takes none, whoever set the number. A number set alone does not say which focuses to keep, so fewer readings than focuses take none (refinement per [project-management:DEC-108-project-sets-the-focuses]).
- **Readings past the list,** where the project sets a higher number, take none.

### 3. A focus directs a reading, and changes nothing else

- **Added to the brief.** The rest of the brief, the reviewer's definition, the head and the documents it judges by are the same for every reading.
- **It may say that another reading exists,** and what that one looks for, so a reading spends its effort on its own part. It hands over no finding of another's.
- **The verdict names it.** The comment heads each reading's part with its number and its focus's name. Each reading's brief also names the other readings' focuses, and the verdict names a single reading's focus too (refinement per [project-management:DEC-108-project-sets-the-focuses] point 4). How the readings join, what binds and what the gate counts stay as DEC-106 point 3 says.

## Rationale

**Why a focus, and not another reviewer.** Two reviewers would be two definitions to keep, two names in the gate and two to override, as DEC-106 found. A focus is one paragraph.

**Why the capability names it.** It knows what its reviewer judges. A project that wants another focus can list its own (refinement per [project-management:DEC-108-project-sets-the-focuses]), set the number to 1, or contribute a reviewer of its own.

**Why a reading may know of the other.** DEC-106 kept that from it, so that one reading would not confirm the other's findings. Knowing what the other looks for hands over no finding.

### Alternatives considered

- **The focus in the reviewer's definition, chosen by the run.** Not taken: the run would have to be told which reading it is anyway, and the definition would carry both.
- **The project names the focuses.** Not taken: no project has asked for it, and the field can be added later without breaking anything.

## Implications

- **Edits to accepted records,** made once a person accepts this one ([pkit:COR-066] point 5), each citing this record:
  - **DEC-106,** overturned in part. It takes the line: *"**Partially superseded by [project-management:DEC-107].** Where a rule names focuses, a reading is told that another exists and what it looks for. Overturned there: point 2's "In that run it is told nothing of another reading"; and "Each reading has the brief … a single review has", for the focus added to it."*
  - **[project-management:DEC-032-conditional-reviewer-requirements] D2,** refined: *it may also name a focus for each of those readings (DEC-107 point 1).*
  - **DEC-106 point 3,** refined: *each reading's part of the comment is headed by its number and, where it has one, its focus's name (DEC-107 point 3).*
- **Built in the change that lands this record,** with [software-engineering:DEC-021-focus-of-the-code-reviewers-readings]: the field and its check, the brief, the comment's headings and the README.
- **No migration.** The field is optional, and without it every reading has the same brief.
