---
id: COR-086
title: Small findings wait for a person only where they decide everything
status: accepted
date: 2026-12-30
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a reviewer sometimes leaves a person a question that changes nothing for any reader, such as whether a sentence should be a list. A person who has handed on some decisions is no longer asked such questions. They become advice, and the person is told in one sentence how many there were. A person who decides everything themselves is still asked each one.

Say a café app's manual gets three findings: make a sentence a list, add a reference, and "this page says refunds take a day, and the code says a week". Where the person has handed on some decisions, only the third reaches them.

## Context

A reviewer that finds a passage breaking a rule, where only a judgement can say so, leaves the finding to a person ([COR-057](COR-057-rule-set-reviewer.md) point 3). It does so at every level of the delegation setting, by which a person hands on decisions ([COR-072](COR-072-delegation-levels.md) point 5).

Nothing tells a finding that matters from one that does not. In one project, a single change brought its maintainer three questions on wording beside five notes on documents. The maintainer answered that such details are not theirs to assess ([project-kit#4308](https://github.com/aleskalfas/project-kit/issues/4308)). Of 21 such findings on six changes there, about half would have changed nothing for a reader. Asked about those, a person starts to answer unread, and then misses the one that matters.

**Terms.** A *finding* here is one a reviewer leaves to a person. The levels are COR-072 point 2's: ask, where a person decides everything, then answer, land and accept.

## Decision

**At the level answer or higher, a small finding is advice and waits for nobody. At ask, it waits for a person, as every finding does.**

### 1. The delegation level decides

The level of the file the finding is on decides whether a small one waits. There is no setting of its own for it.

### 2. A finding is small where leaving the passage harms no reader

The reviewer found the passage true, and as it stands it misleads nobody and has nobody do anything differently. Whether a sentence should be a list is small. So is a missing reference for a statement the reviewer checked. Where the reviewer cannot tell whether the statement is true, the finding is not small.

### 3. Some findings always reach the person

No finding is small that bears on how the product works or looks, on the text of a decision or a rule, on words a person accepts word for word, on a cost, or on what agents may do. Nor is one on a file that binds or instructs agents, where a word can change what they do.

### 4. The reviewer that raises it says so, and only where sure

A finding its reviewer does not call small waits for the person.

### 5. The person is told, and not asked

Before a merge, or in the record of one without them, the person reads how many small findings there were and on which files.

## Rationale

**Why the level decides.** A person hands on decisions to be asked less. Asking them once more whether they also want fewer small questions is itself such a question.

**Why advice, with no agent to settle it.** Leaving the passage harms no reader, so a second judgement would cost more than the finding is worth.

**Why the harm of leaving it is the test.** A test of how much text a finding touches would call one wrong word in a manual small.

**What this cannot hold.** Nobody independent reads a finding again once its reviewer calls it small. If the reviewer is wrong, only the sentence of point 5 can lead the person to it.

### Alternatives considered

- **A switch of its own, off by default.** Not taken. It keeps a delegation made earlier exactly as it was, but it is one more thing to know and set, for the answer the level already gives.
- **The delegate settles each small finding.** Not taken. It adds a step to every merge, and a finding sent back for mending starts a new review, which may raise more.
- **Every reviewer writes small findings as advice, at every level.** Not taken. A person who chose to decide everything would lose a question without having let it go.
- **As before: each one waits.** Not taken, for the reason in the Context.

## Implications

Each edit to an accepted record is made once this one is accepted:

- **COR-057 point 3,** overturned in part: a small finding no longer waits for a person's judgement at answer or higher.
- **COR-072 point 5,** overturned in part, for the same findings. Its text on the upgrade that moves an earlier delegate into the setting says this hands on "nothing more" than the answers. That no longer holds for small findings.
- **COR-072 points 2 and 11,** refined: answer and the levels above it name this, and so do the setting's words, which each clone shows once ([COR-084](COR-084-one-place-and-cleanup.md)).
- **Who had chosen answer or higher before** gets this with the upgrade. Those words are shown again first, before an agent decides anything in their place.
- **How a reviewer writes it, and which files bind or instruct agents,** are left to the records of the parts that do so.
- **No migration:** the setting's form does not change.
