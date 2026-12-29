---
id: DEC-018
title: The code reviewer tries what the tests leave out, and a task's silence excuses no silent fault
status: accepted
date: 2026-12-25
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a task can't list every case its software will meet. So the code reviewer tries a change on input its tests don't hold, and blocks where a reasonable user would silently get a wrong answer or lose something, even if the task never mentions the case. Say a command finds a sentence in a book, also where the sentence runs over a page break. The reviewer tries a book that prints its page numbers as `- 14 -`, and the command says the sentence is not there. The task said nothing about how page numbers are printed, yet the user gets a wrong answer and can't tell. The reviewer blocks, showing the page, the command and what it printed. A builder who thinks no real user would meet the case says why, and the person decides.

## Context

The `code-reviewer`'s definition has it walk a diff for faults, and never asks it to try input the tests leave out. [software-engineering:DEC-002-code-review-panel] point 3 has it block only on objective failures of the change, and it advises where it is unsure whether a finding is one. A case the task leaves out raises that doubt each time, and an advisory finding reaches no fix round ([project-management:DEC-091-judged-blocks], Rationale).

Six changes built by the software-engineer were read blind (project-kit#4117). The readers named twelve faults of medium or high weight. The `code-reviewer` named nothing about six of them, gave four as advice, one because the task didn't say how the case is treated, and blocked on two. A reviewer told that a spec's silence is no permission found two of the six in another build of the same change, while that build ran.

DEC-091 lets a reviewer block on a judgement it names, only against a line that a document other than its own definition marks as blocking.

## Decision

**The `code-reviewer` tries a change on input its tests do not hold. The general page of good practice has a `[block]` line for what such input shows: a case the task leaves out gives no user a silent wrong result and loses nothing of theirs. A block on it is a judged block that shows the input and what comes out.**

### 1. The reviewer looks

- **Input the tests do not hold.** Before its verdict, the `code-reviewer` names the kinds of input the change will meet in ordinary use, and tries the change on those no test of the change holds. Where the change alters what existing code gives, it tries the same input at the base.
- **Where it may not run the change's code,** as under the build command ([software-engineering:DEC-006-development-process] point 1), it follows such input through the changed code by reading.
- **What it let pass.** Its verdict gives as advice each case it tried that went wrong and did not block, with the reason.
- **No claim without its ground.** Where a verdict says that something holds, it says what was tried.

### 2. The line

The general page marks this `[block]`: for a case its task leaves out that a reasonable user or caller would meet, code gives no wrong result they cannot tell is wrong and loses, overwrites or damages nothing of theirs; a limit counts as told only where the wrong result appears; and a block shows the input, what comes out and the changed lines that cause it (silence is no permission).

- **It binds the `code-reviewer` alone,** which reads the change's task to see whether it names the case.
- **A judged block,** in DEC-091's form, since what a reasonable user would meet takes a reading. The builder may contest it, and the person who authorises the merge rules.
- **It shows** the input and what comes out, by a run or by the path through the code; the changed lines that cause it; and what ordinary use brings that input.
- **A limit counts as told only where the wrong result appears,** such as a warning beside it. A sentence in the documentation excuses nothing.

### 3. What the line does not cover

- **An objective failure stays one,** and no one contests it: each failure mode the `code-reviewer`'s definition names, a case that worked at the change's base and no longer does, and a break of what the change's description promises, and a break of what the task says the change does (refinement per [software-engineering:DEC-021-focus-of-the-code-reviewers-readings] point 2). The line covers only a case where what a user would meet takes a reading.
- **The security-reviewer's defects.** A case in a defect class of that reviewer's stays that reviewer's, with no judged block (DEC-009 point 2).
- **Advice:** a finding that shows no input and result, a case refused with a plain message, and a defect the change does not own (DEC-002 point 3).

### 4. Later rounds end

- **A later review is bounded.** Where the `code-reviewer` has reviewed the change before, it searches only what the author changed since, and blocks on this line only for a case those commits changed, or one it blocked on before that still fails. Another case it comes upon is advice. Each reading's focus applies within this bound (refinement per [software-engineering:DEC-021-focus-of-the-code-reviewers-readings] point 3).
- **How it knows.** It finds its own latest verdict on the pull request, which names the head it reviewed. A verdict that could not review does not count, nor does one a missing reading left incomplete (refinement per [software-engineering:DEC-019-code-reviewer-reads-twice]), and a head that is unnamed or gone makes this the first review. A clean merge of the base branch is no change of the author's.
- **A case ruled for the builder** is not raised again (DEC-091 point 4).

## Rationale

**Why the search comes first.** Half of the faults were never named, so a stricter line alone would not have caught them. A builder's tests hold the cases the builder thought of, so what they leave out is where a second reader is worth its price.

**Why silence is no permission.** Whoever writes a task can't foresee each case, and an agent that builds with nobody to ask meets every gap alone. If a gap excuses a fault, each task must list every case.

**Why a line on the page, and not only the reviewer's definition.** The builder reads the page before it builds, so it can meet the case itself, and a fault it avoids costs no fix round. DEC-091 also lets no reviewer block on a judgement that only its own definition backs.

**Why only silent wrong results and losses.** A user told that something can't be done can act on it. One given a wrong answer, or whose file is gone, can't.

**Why documentation excuses nothing.** A sentence in a README is the cheapest way past a block, and the user who gets the wrong answer has not read it.

**Why later rounds are bounded.** Input is endless, so a fresh search at each head could find something each time, and a change would never land.

**Why the line enters as blocking.** It passes [software-engineering:DEC-009-structure-lines-block] point 2's test: builders got it wrong without it, and a block names the changed lines at fault. About five of the twelve faults were silent wrong results or losses in a case the task left out. Most of the others broke what the task or the base already gave, and only the search finds those.

**Why no general rule yet for how such a line comes to block.** Each such line so far carried its own overturn. This one differs from the others in kind, since it judges what code does and not how it is written, so it is a poor case to draw that rule from.

**The cost.** A review takes longer and more changes take a fix round. Each contest holds its change until the person rules, and a change the person rules for the builder on needs their word to merge (DEC-091 point 5). How often builders will contest is not known. DEC-091 point 6's trail will show it, and is the evidence for keeping the line. Where the reviewer may only read, it will find less. A real fault it finds only in a later review lands as advice.

### Alternatives considered

- **The builder has its own reviewer while it builds.** Not taken now: a builder starts no agent ([project-management:DEC-063-task-builder] point 4). It stays open if the search after the build finds too little.
- **Each such fault an objective failure, with no contest.** Not taken: whether a reasonable user would meet a case is a reading, so a wrong one needs a way out other than an override.
- **The task's author lists every case.** Not taken: it moves the work to the person, and still misses cases.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record, their words shown first (COR-066 point 5):
  - **DEC-002** folds DEC-018 into its *Partially superseded* line. That line names as overturned point 3's "only on objective failures of the change", for a judged block on the line of point 2. Point 3 stays as it stood.
  - **DEC-007** folds DEC-018 into its *Partially superseded* line. That line names as overturned point 1's "*advisory* where judging it takes judgement", for the line of point 2. Point 1 stays as it stood.
  - **DEC-008** folds DEC-018 into its *Partially superseded* line. That line names as overturned point 5's "A blocking line enters only on evidence, where its break is objective on a diff", for the line of point 2. Point 5 stays as it stood.
  - **Refinements,** each saying what the passage now also has:
    - **DEC-002 point 1,** the `code-reviewer`: it tries the change on input the tests do not hold.
    - **DEC-002 point 3,** the criteria: it reads the task also to see whether it names a case.
    - **DEC-002 point 4 and DEC-007 point 7:** the page also holds the line of point 2, on a wrong result, beside the failure modes the definition keeps.
    - **DEC-006 point 1,** tracking the work: whether a change meets its criteria stays that role's question, and the reviewer reads them for the line of point 2 too.
- **The general page, the `code-reviewer`'s definition and the README** take points 1 to 4 in this change, with a changeset saying the review gate gets stricter for adopters.
- **No migration:** no file a project owns changes.
