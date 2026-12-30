---
id: DEC-110
title: A merge stops neither for a small finding nor for a checked answer
status: accepted
date: 2026-12-30
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** two kinds of detail no longer stop a merge, where the person has handed them on. One is a finding its reviewer calls small. The other is an answer on a document that a reviewer has checked, such as a note that a page waits for a later step. The command that merges says each in one sentence, and asks nothing.

Say a change to a café app adds a page with the note "the prices follow in the next change". The delegate decided the note, and the documentation reviewer checked it. The person says yes to the merge, and then the change takes in what others merged meanwhile. Today that note makes the person say yes again. With this decision, the change merges.

## Context

[pkit:COR-086] makes a small finding advice at the delegation level answer or higher. It leaves to this capability how a reviewer writes one, and what the landing command does with it.

Answers on documents have the same trouble. At answer, the ones no change owes are the delegate's ([pkit:COR-072] point 4), and a reviewer checks each. Yet the landing command still stops for them in two places:

- **When the change moved on** after the person authorised the merge, though only in ways that authorisation covers ([project-management:DEC-055-pr-lists-answers] point 3, [project-management:DEC-065-answers-read-from-check] point 4).
- **Before a merge the setting authorises,** which then asks the person after all ([project-management:DEC-109-merges-on-the-setting] point 1).

It stops because it cannot tell an answer a reviewer checked from one nobody read.

**Terms.** An *answer* here is one no change owes, a reason for having no anchors, or a note that a document stays out of date until a later step. It is *left to the delegate* where the setting hands the answers on its file to them.

## Decision

**The landing command stops neither for a finding its reviewer marks small, nor for an answer left to the delegate that a required reviewer says it checked.**

### 1. A small finding is advice that says it is small

The reviewer writes it as advice, marked small, and names the file. Where the file's level is ask, or the file binds or instructs agents, the landing command reads it as a finding for a person. The rest of [pkit:COR-086]'s test is the reviewer's to judge. A small finding starts no round of fixes.

### 2. A reviewer says how many answers it checked

Its verdict ends with the number. The reviewer is the one the project chose for these answers. The merge requires it, and it is neither the delegate nor the agent that drafted the answer ([pkit:COR-064] point 4).

### 3. The number has to match

The landing command compares it with the answers left to the delegate that the change check finds at the head that merges.

- **The same number,** from one required reviewer: no such answer stops the merge.
- **No line:** the command names the reviewer to run again, and asks the person nothing. Where the merge rests on the setting alone, it asks the person instead.
- **Only other numbers:** the person is asked. So an answer that a component keeps for a person still stops the merge, since the reviewer leaves it out of its number.

### 4. The person is told in one sentence for each kind

As in "2 answers your setting leaves to project-manager were checked by docs-reviewer".

## Rationale

**Why a number, and not the approval alone.** An approval does not say that its reviewer looked at the answers. A number that matches shows it knew of each one.

**Why the mark is a form of advice.** A verdict already holds advice, which stops nothing. The mark only makes these findings countable.

**What this cannot hold.** The command cannot tell whether the reviewer read each answer with care, or whether it is the one the project chose for them. A mark that names the wrong file is believed.

### Alternatives considered

- **Only drop the stops.** Not taken. An answer that no reviewer read would then merge unseen.
- **The delegate confirms each answer at the merge.** Not taken. The delegate decided it, so its word adds no check.
- **The person confirms them once for each change.** Not taken. This is the question the person handed on.

## Implications

Each edit to an accepted record is made once this one and COR-086 are accepted:

- **[project-management:DEC-028-agent-as-approver-paths],** overturned in part: a finding under an accepted rule may be written as small advice, and a mark that does not count is read as one for a person. The record gains the form of the mark and of the number.
- **DEC-055 point 3, DEC-065 point 4 and DEC-109 point 1,** overturned in part: a checked answer left to the delegate no longer stops the merge.
- **DEC-109 points 3, 6, 7 and 10,** refined: such an answer is read once the reviewers have finished, the person is asked where no number matches, and what the command keeps of a merge gains the number and the small findings.
- **[project-management:DEC-089-landing-checks-slot] point 7,** refined: its restatement of DEC-055 leaves out a checked answer.
- **[pkit:ADR-126],** refined: the backbone says for each file whether a small finding on it is advice, holds the one list of files that bind or instruct agents, and has the setting's words tell of both.
- **No migration:** no file a project owns changes.
