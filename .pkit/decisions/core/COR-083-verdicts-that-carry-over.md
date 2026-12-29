---
id: COR-083
title: A verdict carries over to a later head where nothing its reviewer judged changed
status: accepted
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** where a person lets changes merge without them, every reviewer must approve the exact version that merges. So the smallest fix pays for every review again, and a version refused only for its title stays refused, whatever its title says next. This record lets a verdict carry over in two cases. An approval stands for a later version that differs only by the change's own answers on documents, or by taking in the default branch without a conflict. A refusal of the change's description alone ends once that description is corrected. A refusal is remembered in the person's own clone of the project, the one the landing was started from, and on the change itself.

It holds in every project that lets changes merge without a person, whichever reviewers that project requires and however many they are.

Say every reviewer a change requires has approved it, and one answer on a document must then be written again. Only the reviewers of the answers read the new version. If the fix touches a line of code, every reviewer the change requires reads it again.

## Context

[COR-072](COR-072-delegation-levels.md) point 5 lets a change merge on the person's standing authorisation only where each reviewer approves "that head", the version it merges, and where a withheld verdict holds the change's diff "for every later run" until a person lifts it. Both guard against a verdict that was never given for what merges.

Two ordinary cases meet them where nothing a reviewer judged has changed. Where several changes land side by side, each landing can ask the next for an answer that reads both ([COR-062](COR-062-answers-in-own-files.md) point 7), and each such answer makes a new head. And a refusal of a title, a label or a closing line leaves the diff as it is once it is mended, so the hold would never end without a person.

**Terms.** *The merging component*, *the merge reviewers* and a *withheld verdict* are COR-072's. The *description* of a change is what stands beside its commits: its title, its text and its labels. A copy of the project made for one run is no *clone* here.

## Decision

**On a standing authorisation, a reviewer's approval of one head stands for a later one that differs from it only by the change's own answers or by a clean merge of the default branch, where what the reviewer judges by is unchanged. A refusal that rests only on the change's description holds until that description changes.**

### 1. An approval that carries over

An approval of an earlier head counts for the head that merges only where all of these hold:

- **What differs:** the two heads differ only by answer files the change adds for its own answers (COR-062 point 1), by git's merge of the default branch without a conflict, or by both.
- **Who still reads:** each reviewer whose remit takes in those answers approves the later head itself.
- **What it judges by:** at the state the change lands onto, the change still requires that reviewer, and its definition, the rules and conventions it judges by, and how often and for what it reads are as they were. So are the change's title and text.
- **Whose word it is:** the merging component started the run that gave the approval, and reads it from a record it alone keeps. A mark any session can write, such as a comment, carries nothing over.

The project's checks pass on the later head as on any.

### 2. A refusal of the description

A withheld verdict whose every blocking finding rests on the change's description, and none on its files, holds the change until what those findings name has changed. The reviewer that refused then reads the change again, and so does each whose approval rested on the old title or text (point 1). A verdict that also refuses a file holds the diff as before.

### 3. Where a refusal is remembered

The merging component remembers each refusal of a review it started in the person's own clone, the one the run was started from, and holds there every change that carries that diff. It also reads each request for changes on the change it lands, whoever made it. A refusal given in another clone, of another change with the same diff, is not looked for.

## Rationale

**Why these two cases.** In each, what the reviewer read of the project's files is the same. Its judgement would be paid for a second time to say the same thing.

**Why nothing wider,** such as a fix of one line that leaves a reviewer's files alone. What a reviewer reads is not only the files its remit names, so no rule tells safely which fix leaves its judgement standing.

**Why another clone's refusals of other changes are not looked for.** Finding them means reading every change the project ever closed, at each landing, for a case where the same diff was refused elsewhere and brought back as a new change.

**What this cannot hold.** A record the merging component keeps in a clone can be forged by a session that runs commands outside the sandbox there. Such a session could as well merge past the component.

**Not taken: every review again for each head.** The cost falls on each landing beside another, and a project that lands several changes a day would pay for most reviews twice.

## Implications

- **COR-072, overturned in part,** once this record is accepted. Its note gains a third paragraph: *"**Partially superseded by [COR-083](COR-083-verdicts-that-carry-over.md).** On a standing authorisation, an approval may stand for a later head, and a refusal of a change's description ends once that description is corrected. A refusal is remembered in the person's own clone the run was started from, and on the change itself. Overturned: point 5's "approves that head" and "stays held, and only a person lifts that hold", in those two cases; and point 5's "in any change that carries that diff, for every later run", for a refusal of another change in another clone."*
- **A merging component's own records** say where it keeps the approvals it reads, and how it tells a refusal of the description.
- **No migration:** no file a project owns changes.
- **Stands on these records, all accepted:** COR-062 and COR-072.
