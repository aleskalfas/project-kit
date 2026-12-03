---
id: DEC-009
title: The general page of good practice blocks on structure that compounds, and on every Security line
status: proposed
date: 2026-12-03
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** six structural lines of the general page of good practice become blocking, because badly organised code builds up one change at a time and no later change repairs it. A reviewer blocks on one only by naming what it sees. Every Security line blocks too, as the security-reviewer judges. Say a change adds a CSV export to a module that loads orders: the reviewer names the two jobs and blocks, and the export moves into a module of its own.

## Context

[software-engineering:DEC-007-page-of-good-practice] point 1 marks a line blocking only where its break is objective on a diff, naming whether a function does one job as advisory, and [software-engineering:DEC-002-code-review-panel] point 3 blocks only on objective failures. project-kit#2658's readings found files of thousands of lines doing many jobs and helpers copied between scripts, built up one diff at a time and never repaired by a later one.

## Decision

**The general page of good practice marks `[block]` six of its structural lines and every Security line, and a reviewer blocks on a structural line only by naming the job, the cycle, the reason or the copy it sees on the diff.**

### 1. Six structural lines block

Each blocks on what the change owns, adds or grows (DEC-002 point 3):

- **One job:** a function or module the change adds or grows with a second job; the block names both.
- **A file split by its jobs as it grows:** a file the change grows that holds jobs the reviewer can name apart; the block names them, and the change moves the job it grows into a file of its own.
- **Dependencies toward the more stable code, with no cycles:** an import the change adds that closes a cycle, or makes the more depended-on of two modules depend on the other; the block names the import and the cycle or the modules.
- **Code that changes for one reason lives together, for different reasons apart:** code the change adds to a module for a reason of change the reviewer can name apart from the module's own, or spreads so one change for one reason must edit several modules; the block names the reasons.
- **Code that must change together has one home:** a second copy the change adds of a rule, a format or a calculation that must change with the first for one reason; the block names both copies and the reason. Code that only looks alike, whose copies would change for different reasons, breaks nothing.
- **Code a change leaves unused is removed:** a function, class or setting left with no caller, or a branch no path reaches; the block names it.

A finding that names none of these is advisory, and the page's other advisory lines stay advisory.

### 2. Every Security line blocks

Each line of the Security section is marked `[block]`, and the section opens: a break blocks when it is a real vulnerability in the change, as the security-reviewer judges. The `code-reviewer` still leaves the section to the security-reviewer, so one defect draws one block. The marks add no block that reviewer's remit did not give (DEC-002 points 1 and 3), and rest on that remit, not on evidence.

### 3. A blocking line may be a structural judgement

A page's line is blocking where its break is objective on a diff, or where it asks a structural judgement and evidence shows its fault compounds, change by change, with no later change repairing it. Such a line says what a reviewer names to block, and enters only on evidence.

## Rationale

**Why block on structure.** An advisory finding is answered in the pull request, and the next change builds on the code as it landed, following its patterns where no blocking line forbids them ([software-engineering:DEC-008-senior-engineer-method] point 3). The diff that adds the second job is the cheapest place to stop it.

**Why a block names what it sees.** DEC-002 keeps blocks objective so that a veto on taste does not train the bypass reflex. A named job, cycle or copy can be checked and argued, and taste stays advisory.

**Why these six.** They guard against the drift project-kit#2658 found: many jobs in one place, one rule kept in many. A line such as composition over inheritance bears on one site, which a later change can mend where it stands.

### Alternatives considered

- **Keep structure advisory and review designs before code** (project-kit#3711). Not taken alone: drift enters through diffs no design showed.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record, their words shown first (COR-066 point 5):
  - **DEC-007:** a *Partially superseded by DEC-009* line. Point 1: a line blocks where its break is objective on a diff or is point 3's structural judgement; its advisory example becomes reaching an object through another's parts; Security lines are marked `[block]` under point 2's opening, resting on the security-reviewer's remit. Point 2: a function or module doing several jobs, a helper copied and a file split only at its limit are blocking faults.
  - **DEC-008:** a *Partially superseded by DEC-009* line. Point 4: Security lines marked `[block]`, opening as point 2 says. Point 5: established practice enters advisory and blocks only on evidence.
  - **DEC-002 point 3:** an objective failure includes a break of a page's `[block]` line, a structural one where the reviewer names what point 1 asks (refinement per DEC-009).
- **The general page, its changeset and the software-engineering README:** the six lines and the Security lines marked `[block]`, the file-split and one-home lines reworded, the Security opening, and the `code-reviewer`'s row blocking on a page's `[block]` line.
- **The `code-reviewer`'s definition:** the Task that points its lens to the pages (DEC-008) has it block on a structural line only where it names what point 1 asks.
- **project-kit#3711** keeps when a design is reviewed and its workflow; which structure lines block is decided here.
- **No migration:** no file a project owns changes.
