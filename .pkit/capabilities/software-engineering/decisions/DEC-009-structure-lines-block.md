---
id: DEC-009
title: The floor and named blocks hold code's structure, and no change makes it worse
status: accepted
date: 2026-12-03
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

*Partially superseded by [software-engineering:DEC-010-design-before-code] and [software-engineering:DEC-011-comments-that-restate-block].* DEC-010 overturns point 2's "A line enters as blocking only on evidence" and its "A finding on a structural `[block]` line that names no job or copy is advisory", for the line of its point 7, whose block names the building block and the modules that call it, or the dependency. DEC-011 overturns point 2's "The page's other lines keep their marks", for the comment line of its point 1, which becomes `[block]` under point 2's own test.

**In plain terms:** badly organised code builds up one change at a time. So the floor's tools refuse duplicated code, a reviewer blocks on a structural line only where it names what it sees, and new work never goes into code that already does several jobs. Say a module loads orders and prints reports, and a change adds a CSV export to it. The reviewer names the export as new work in a module doing two jobs, and the export moves into a module of its own. A fix to the loading code there passes. Where the builder holds that the module does one job, it says why, and the person decides.

## Context

[software-engineering:DEC-002-code-review-panel] point 3 blocks only on objective failures. [software-engineering:DEC-007-page-of-good-practice] point 1 marks a line advisory where judging it takes judgement, such as whether a function does one job, and leaves the general page's Security section unmarked. [software-engineering:DEC-008-senior-engineer-method] point 4 has that section carry no marks. DEC-008 point 5 lets a line enter as blocking only where its break is objective on a diff. project-kit#2658's readings found files of 2,000 to 5,600 lines doing many jobs, and helpers copied between scripts, each built up one diff at a time. [project-management:DEC-091-judged-blocks] lets a reviewer block on a judgement it names on the diff, and lets the builder take it to the person.

## Decision

**Code's structure is held in three layers: the floor refuses duplicated code; a review blocks on a structural line only where it names the second job or the copies it sees, and every Security line is marked `[block]`; and no change adds work to a function, module or file that already does several jobs.**

### 1. The floor refuses duplicated code

A duplicate-code check joins the floor ([software-engineering:DEC-005-floor-of-checks] point 1). Each language's capability decides its tool and the smallest *stretch* it counts, a piece of code alike other code. The check reports every block of code alike other code at the head and at the base, and the floor's comparison gives each block its standing from where its lines came, so a change fails on each copy it wrote or wrote into and never on the code it copied (refinement per [software-engineering:DEC-012-copy-findings-by-origin]).

### 2. A review blocks only on what it names

The general page marks these `[block]`:

- **One job.** A function, module or file does one job, with one reason to change. A block names the second job, or the "and" the thing's name would need.
- **One home for a helper.** A function is never copied whole from one module into another: the second imports it from the first, or both from a module they share. A block names both copies. Where a language's floor holds a duplicate-code check, the line leaves this case to the floor, save the copies that language's page of good practice names as left to the reviewer (DEC-007 point 1).
- **Every Security line.** The mark shows the builder which lines a reviewer blocks on. It changes no threshold: the security-reviewer's definition still decides which break blocks, and the `code-reviewer` leaves the section to that reviewer. No block on a Security line is a judged block (DEC-091 point 1), so the mark lets no reviewer block there on a judgement it names.

A finding on a structural `[block]` line that names no job or copy is advisory. A block on such a line is a judged block, written in DEC-091's form, which the builder may contest to the person who authorises the merge (DEC-091). The page's other lines keep their marks. A line enters as blocking only on evidence, and only where a reviewer can name its break on the diff. The trail of a line's judged blocks, fixed, contested and ruled on, is the evidence for keeping it blocking or retuning it (DEC-091 point 6).

### 3. No change makes it worse

No change adds work to a function, module or file that already does several jobs, even work inside one of the jobs it already does: the new work goes in a place of its own. A change that only fixes or edits work already there passes.

- **What a change owns.** Beside what DEC-002 point 3 lists, a change owns the work it adds to such a place. The jobs already there stay pre-existing, and advisory.
- **A judged block.** A block under this point names the jobs the place already does and the work the change adds there, in DEC-091's form, and the builder may contest it as any judged block.
- **Whom it binds.** The code reviewers alone: those that judge code by the pages' structural lines, in the panel the `code-reviewer`. The security-reviewer and the `docs-reviewer` judge what a change owns by DEC-002 point 3 as it stands.

## Rationale

**Why three layers.** A measure cannot be argued away, so the floor carries what it can measure of project-kit#2658's faults. The third layer stops drift at the diff that adds to it, without asking that diff to repair what it found.

**Why a judgement may block.** DEC-002 point 3 blocks only on objective failures, so that a veto on taste does not train the bypass reflex. Whether code does a second job remains a judgement, and this record overturns that point in part. Its anchor is the job the reviewer names, which the builder can contest and the person settle (DEC-091). The floor holds the copies it can measure, so review blocks on structure in fewer places, and only by naming.

**Why new work never goes into code doing several jobs.** Each job added to such a place is how project-kit#2658's large files grew, one reviewed diff at a time. A rule that let work in under a job the place already does would leave the reviewer to judge where one job ends, the reading this layer keeps out. Fixes and edits pass, so the rule never makes a change repair what it found.

**Why the copy's lines carry the finding.** The floor's comparison gives each block of code alike other code its standing from where its lines came (refinement per [software-engineering:DEC-012-copy-findings-by-origin]). So the change that wrote the copy, or wrote into it, fails on the copy's lines and never on the code it copied, and the finding names the code that change can mend.

**Why mark the Security lines.** Unmarked, the section reads as advice to the builder, who cannot tell which lines a reviewer blocks on. The mark is for the builder: the security-reviewer's definition still sets which breaks block, so one defect still draws one block. A judged block on a Security line would let a reviewer block on a reading the definition does not settle, so the mark carries none.

**Why only the copied helper has one home.** Both of project-kit#2658's readings found helpers copied between scripts and already drifting apart. No reading showed a rule, a format or a calculation written twice, so a wider line would enter as blocking without evidence (DEC-008 point 5).

### Alternatives considered

- **Six structural lines blocking by judgement,** adding splitting a file, cohesion, dependency direction and unused code. Rejected: such blocks can be argued away, several need the whole repository rather than the diff, cohesion and one job block one fault twice, and unused code is the floor's.
- **Structure advisory, with designs reviewed before code.** Not taken alone: drift enters through diffs no design showed.
- **New work allowed inside a job the place already does.** Rejected by the person deciding this record: whether new work falls inside a job is the reading that lets a file grow.

## Implications

- **This record rests on [project-management:DEC-091-judged-blocks],** and is accepted no earlier than it.
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown first (COR-066 point 5):
  - **DEC-002, DEC-007 and DEC-008:** each takes a *Partially superseded by DEC-009* line. DEC-002 point 3, DEC-007 point 1 and DEC-008 points 4 and 5 stay as they stood.
  - **DEC-005 point 1 and its summary:** the duplicate-code check joins the floor's list of checks.
- **The general page, its changeset and the README** take points 2 and 3, the changeset saying the review gate gets stricter for adopters.
- **Tasks the coordinator files under project-kit#3628,** each citing this record:
  - software-engineering-python's record of its duplicate-code check: its tool, the smallest block it counts, and the finding on the copy's lines;
  - that check's build in the Python bundle.
- **Tasks already named under project-kit#3628:** the one that points the `code-reviewer`'s lens to the pages takes points 2 and 3, and the one that writes the software-engineer's definition takes the builder's contest of a judged block.
- **Not decided here, and relied on by nothing:** code that follows a design approved before it (project-kit#3711's record); import cycles and dependency contracts (project-kit#3747's record); and pages for kinds of software, with any blocking line on structure they hold, which [software-engineering:DEC-013-pages-by-kind-of-software] decides.
- **No migration:** no file a project owns changes.
