---
id: DEC-009
title: Code's structure is held by the floor's measures, by reviews that point at a fault, and by no change adding to code that does several jobs
status: proposed
date: 2026-12-03
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** badly organised code builds up one change at a time. So the floor's tools refuse what they can measure, a reviewer blocks only where it can point at the fault, and work added to code already doing several jobs goes in a place of its own. Say a module loads orders and prints reports, and a change adds a CSV export to it: the reviewer names the export as one more job, and it moves into a module of its own. A fix to the loading code there passes.

## Context

[software-engineering:DEC-002-code-review-panel] point 3 blocks only on objective failures, and [software-engineering:DEC-007-page-of-good-practice] point 1 and [software-engineering:DEC-008-senior-engineer-method] points 4 and 5 keep the general page's structural lines advisory and its Security section unmarked. project-kit#2658's readings found files of 2,000 to 5,600 lines doing many jobs, and helpers copied between scripts, each built up one diff at a time.

## Decision

**Code's structure is held in three layers: the floor refuses what a tool can measure; a review blocks on a structural line only where it names the second job or the second copy it sees, and every Security line is marked `[block]`; and work added to a function, module or file already doing several jobs goes in a place of its own.**

### 1. The floor refuses what a tool can measure

- **A file over its limit never grows:** a change shrinks it or leaves it. [software-engineering:DEC-005-floor-of-checks] point 7 already holds this.
- **Duplicated blocks of code are refused.** A duplicate-code check joins the floor (refinement of DEC-005 point 1), each language's capability deciding its tool and the smallest block it counts.
- **Import cycles are refused** through the dependency contracts that project-kit#3747's record decides. That issue is open.
- **Unused code** stays with the floor's existing checks.

### 2. A review blocks only on what it can point at

The general page marks these `[block]`:

- **One job.** A function, module or file does one job, with one reason to change. A block names the second job, or the "and" the thing's name would need.
- **One home.** Logic that must change together has one home: no function is copied whole into another module, and no rule, format or calculation is written twice where both copies must change for one reason. A block names both copies and the reason, and code that only looks alike breaks nothing. This line replaces the page's line on a copied function.
- **Every Security line,** so the page shows which lines block. The mark changes no threshold: the security-reviewer's definition still decides which break blocks, and the `code-reviewer` leaves the section to that reviewer.

A finding on a structural `[block]` line that names no job or copy is advisory. The page's other lines stay advisory, dependency direction until its tool holds it. A line enters as blocking only on evidence, and only where a reviewer can point at its break on the diff.

### 3. No change makes it worse

A change that adds work to a function, module or file already doing several jobs puts the new work in a place of its own. A change that only fixes or edits work already there passes. This extends DEC-002 point 3's list of what a change owns with the job it adds. The jobs already there stay pre-existing, and advisory.

### 4. A design approved before the code

Where code follows a design the design reviewer approved under project-kit#3711, and the `code-reviewer` would block the same layout on a line of point 2, the finding is `[person]`: it withholds no approval, and the person who authorises the merge decides.

## Rationale

**Why three layers.** A measure cannot be argued away, so the floor carries what it can measure of project-kit#2658's faults. The third layer stops drift at the diff that adds to it, without asking that diff to repair what it found.

**Why a judgement may block.** DEC-002 point 3 blocks only on objective failures, so that a veto on taste does not train the bypass reflex. Whether code does a second job remains a judgement, and this record overturns that point in part. Its anchor is the job the reviewer names, which the author can dispute and the person settle through the per-reviewer override. The first layer holds the bypass risk: sizes and copies are the floor's, so review blocks on structure in fewer places, and only by naming.

**Why fold the lines.** One reason to change and one job are one fault, as are a copied function and logic with two homes, and two lines would block each twice.

### Alternatives considered

- **Six structural lines blocking by judgement,** adding splitting a file, cohesion, dependency direction and unused code. Rejected: such blocks can be argued away, several need the whole repository rather than the diff, cohesion and one job block one fault twice, and unused code is the floor's.
- **Structure advisory, with designs reviewed before code** (project-kit#3711). Not taken alone: drift enters through diffs no design showed.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record, their words shown first (COR-066 point 5): a *Partially superseded by DEC-009* line on DEC-002, DEC-007 and DEC-008; in DEC-002 point 3, what a change owns gains the job it adds; in DEC-005 point 1 and its summary, the duplicate-code check joins the floor.
- **The general page, its changeset and the README** take points 2 and 3, the changeset saying the review gate gets stricter for adopters.
- **Tasks the coordinator files under project-kit#3628,** each citing this record: software-engineering-python's record of its duplicate-code check; that check's build in the Python bundle; and the floor's import-cycle check, built on project-kit#3747's record. The Task that points the `code-reviewer`'s lens to the pages takes points 2 to 4.
- **project-kit#3711's record** brings point 4's case to project-management DEC-028's `[person]` tag, which cites only an accepted rule today.
- **No migration:** no file a project owns changes.
