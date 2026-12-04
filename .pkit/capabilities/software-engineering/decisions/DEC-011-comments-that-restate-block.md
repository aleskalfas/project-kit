---
id: DEC-011
title: A review blocks on a comment a change adds that restates the code or tells its history
status: proposed
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the general page of good practice already says that no comment restates what the code does or tells its history, but only as advice, so no review holds up a change for one. This record makes that line blocking. Say a change adds `# increment the counter` above `count += 1`, and `# changed in March to fix the export` above a function. A reviewer blocks on both, naming the code the first restates and the history the second tells, and the builder deletes them. A docstring that says what a public function is for passes. Where seeing the break takes a reading, the block is a judged one, which the builder may take to the person.

## Context

The general page of good practice holds that no comment restates what the code does or tells its history, as an advisory line ([software-engineering:DEC-007-page-of-good-practice] point 3). DEC-007 point 1 marks a line *advisory* where judging it takes judgement, and [software-engineering:DEC-008-senior-engineer-method] point 5 lets a blocking line enter only on evidence, where its break is objective on a diff. [software-engineering:DEC-002-code-review-panel] point 3 blocks only on objective failures of the change.

Both of project-kit#2658's readings, of two projects built by agents, found comments that restate the code. [software-engineering:DEC-009-structure-lines-block] made three structural lines blocking on the same readings, overturning those points in part for its lines, and kept the page's other lines at their marks (point 2). [project-management:DEC-091-judged-blocks] lets a reviewer block on a judgement it names against a line marked as blocking, and lets the builder contest it to the person who authorises the merge.

## Decision

**The general page's line that no comment restates what the code does or tells its history is marked `[block]`, for the comments a change adds; a block names the comment and what it restates or tells, and where seeing it takes a reading it is a judged block the builder may contest.**

### 1. The page's line becomes `[block]`

The general page's line that no comment restates what the code does or tells its history is marked `[block]`, under DEC-009 point 2's test: both of project-kit#2658's readings found such comments, and a reviewer can name each on the diff.

### 2. What the change owns

- **Only a comment the change adds.** A comment already there is pre-existing, and advisory (DEC-002 point 3).
- **A docstring** that says what a public interface is for falls under the page's line on what a comment is for, never this one.

### 3. What a block names

- **The comment,** with the code it restates or the history it tells, such as an earlier state of the code, the change that made it or a date.
- **Where seeing it takes a reading,** such as whether a comment says why or only what, the block is a judged block, written in DEC-091's form, which the builder may contest (DEC-091 points 1 and 2).

### 4. What tools hold stays with the floor

A rule on comments that a tool of a language's floor holds, such as code left commented out, is the floor's ([software-engineering:DEC-005-floor-of-checks] point 1), and the page keeps its line only for the languages whose floor does not (DEC-007 point 1).

## Rationale

**Why such a comment blocks.** An agent reads the code itself, so a comment that restates it tells nothing, and turns false when the code changes; history lives in the commits (DEC-007, "Why strict comments"). Both readings found such comments, and the fix costs a deleted line. An advisory finding reaches no one (DEC-091, Rationale), so the line has never held up a change.

**Why the points it overturns, and for this line alone.** Seeing such a comment may take a reading, so the line blocks though its break is not always objective, as DEC-009 let its structural lines block. That decides otherwise than DEC-002 point 3, DEC-007 point 1, DEC-008 point 5 and DEC-009 point 2, so each is overturned in part, for this line, and stays as it stood. Where a reading is needed, the builder may contest, so a disputed comment costs the person a ruling, not a forced change.

**Why a record of its own.** The line binds every change a code reviewer judges, whatever its design, so it stands on its own evidence and is accepted, or refused, apart from any record on how a design is approved.

### Alternatives considered

- **Comments left advisory.** Not taken: both readings found them, and an advisory finding reaches no one (DEC-091, Rationale).
- **Every comment line of the page made blocking,** a TODO that links no issue among them. Not taken: no reading showed those faults, so they would enter as blocking without evidence (DEC-008 point 5).
- **The line kept in the record that has a design approved before its code** (project-kit#3711). Not taken: comments are no part of a design, and a record that bundled them would make one wait on the other.

## Implications

- **This record rests on [project-management:DEC-091-judged-blocks]** and on DEC-009, both accepted.
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown first (COR-066 point 5):
  - **[software-engineering:DEC-002-code-review-panel]** folds DEC-011 into its *Partially superseded* line. That line names as overturned point 3's "only on objective failures of the change", for a judged block on the comment line. Point 3 stays as it stood.
  - **[software-engineering:DEC-007-page-of-good-practice]** folds DEC-011 into its *Partially superseded* line. That line names as overturned point 1's "*advisory* where judging it takes judgement", for the comment line. Point 1 stays as it stood.
  - **[software-engineering:DEC-008-senior-engineer-method]** folds DEC-011 into its *Partially superseded* line. That line names as overturned point 5's "A blocking line enters only on evidence, where its break is objective on a diff", for the comment line. Point 5 stays as it stood.
  - **[software-engineering:DEC-009-structure-lines-block]** takes a *Partially superseded by DEC-011* line, or, where [software-engineering:DEC-010-design-before-code] gave it one first, folds DEC-011 into that line. It names as overturned point 2's "The page's other lines keep their marks", for the comment line, which becomes `[block]` under point 2's own test. Point 2 stays as it stood.
- **A Task the coordinator files under project-kit#3628,** citing this record: the general page's comment line marked `[block]`, its changeset saying the review gate gets stricter for adopters.
- **No migration:** no file a project owns changes.
