---
id: DEC-014
title: A design's rounds stop for the person at a limit of their own, or at once where a round mends nothing
status: proposed
date: 2026-12-07
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** when a participant that approves a piece's design blocks it, the builder revises the design and sends it back, and each such exchange is a *round*. This record bounds the rounds. A design gets three rounds by default, a number the project may set to 1 or more, counted across the revisions that answer its blocks. Where a revision mends none of the blocks of the round before, the piece goes to the person at once, rather than spending the rounds left. Only the builder says that a block cannot be met. A round in which only a person blocks does not count, since a person is deciding in it. Each round's result is recorded on the piece, so that the project can judge later whether a second round settles what the first did not.

Say the architect, the design reviewer of a booking Task, blocks its design because it mixes payment into booking, citing a point of an architecture record. The builder moves payment out, and the architect now blocks only on a module's name, citing a line of the conventions. The payment block is gone, so that round made progress, and a third may run. Had the architect blocked again on the payment point, the piece would have gone to the person at once. Once the design has had three rounds, it goes to the person, who approves it, rules on its blocks or sends it back; a design sent back gets three rounds afresh.

## Context

[software-engineering:DEC-010-design-before-code] point 5 has the participants a project binds approve a piece's design before its code. A participant's block holds the step's gate, and the builder answers it by revising the text or contesting the block. DEC-010 bounds those rounds by counting each in which a block holds as one of the piece's questions, toward the limit on questions the builder point's holder keeps, so that a participant and a builder that disagree do not hold a piece with nobody deciding.

[project-management:DEC-099-stuck-tasks] drops that limit, since each question a Task's build asks already stops it for the person. An agent participant's block reaches no person, so without a bound of their own the design rounds would have none.

## Decision

**A design's rounds stop for the person once they reach a limit the project sets, three by default, counted across the revisions that answer its blocks, and at once where a round mends no block of the round before. Only the builder says that a block cannot be met, a round only a person participant blocks does not count, and each round's result is recorded on the piece.**

### 1. A round, and the design it counts for

- **A round** is one in which a participant's block holds the design step's gate on a text (DEC-010 point 5). It *counts* where an agent participant's block holds in it.
- **The count runs for each design** the step is asked to approve: a text, and each revision the builder posts in answer to its blocks, each a new text (DEC-010 point 3), from the first posting to an approval or a stop.
- **A text posted otherwise starts the count again:** a piece's first design, one that a trigger or a departure found while building brings (DEC-010 points 1 and 3), one that a run the hand-back's check ends as a design brings (DEC-010 point 6), and a revision posted after the person's answer sends a design back or the person's ruling upholds a block.
- **A round only a person participant's block holds** counts toward neither the limit nor the stop (points 2 and 3). The builder revises against that participant's reasons, as DEC-010 point 5 has it answer a block, or contests the block, and the contest reaches the person who decides as a decision question. The person participant ends such rounds by approving.

### 2. The limit is the project's, three by default, and applies at once

- **A setting of the design step,** kept as an optional field of the data point that holds the binding of participants (DEC-010 point 5): one value for the project, of 1 or more. Left out, it is 3, so a project that fills the point only to bind its participants keeps the default.
- **The piece stops for the person** once a design's rounds that count reach the limit.
- **A change of the limit applies at once,** to designs under way too, outside DEC-010 point 9's cut-over of a stricter setting.

### 3. A round that mends nothing stops the piece at once

- **Progress.** A round that counts, after another that counted on the same design, makes progress where a block an agent participant made in the earlier round holds no more: no block of that participant on the revised text cites the same line. A block citing a point of an accepted record is matched by the record and the point, and one citing a line of a page or of the conventions by the line it names in its document, so that two wordings of one line match.
- **The stop.** Where a round that counts makes no progress, the piece stops for the person at once, whatever the limit.

### 4. Only the builder says that a block cannot be met

- **The builder** says that a block cannot be met without a change of the piece's scope or of a decision, by ending its design run with a decision question.
- **A participant that judges so** says it in its reasons, as an advisory remark, and the verdict form gains no mark.

### 5. The gate reads the rounds, and a command records them

- **Read, never stored.** The design step's gate predicate reads the count, the limit and each round's progress from the texts and verdicts posted on the piece, on each check, as it reads the rest (DEC-010 point 4). Once the rounds stop, it gives the stop as the reason its gate holds.
- **The builder point's holder turns the stop into its decision question,** through the build command's consultation of the step, which DEC-010's companion record decides (DEC-010 point 6). The person approves the text in the participants' place, rules on its blocks, or sends it back.
- **Each round's result is recorded on the piece:** the blocks it mended, whether it made progress and whether it counted, and, once the design is approved or stopped, how its rounds ended: agreed, stopped for no progress, or stopped at the limit. software-engineering's command that posts an agent participant's verdict (DEC-010, Implications) records it where the verdict it posts completes the verdicts on a text. It posts it through the tracking role's one mechanism for recording events on a piece, today the capability's audit-log facility ([project-management:DEC-044-audit-log-facility]), which gives its form.
- **The record is for the measure alone.** No gate reads it, and a round it misses can be read from the texts and verdicts.
- **Where no command runs the build** and the work is tracked, whoever dispatches the builder keeps the same bounds and record, and brings the design to the person where the rounds stop. Where no capability tracks the work, the step has no rounds to bound (DEC-010 point 8).

## Rationale

**Why a limit of the rounds' own.** They counted toward the limit on a Task's questions, which DEC-099 drops, and an agent participant's block reaches no person. Without a bound of their own, a participant and a builder that disagree would hold a piece with nobody deciding, which DEC-010 rejects. The project sets the limit, since only its own rounds show whether a second settles what the first did not, and the record of each round shows it.

**Why a round that mends nothing stops at once.** It would meet the same block on the same ground next round, so the rest of the limit would only delay the person. Progress is read by participant and cited line, from the verdicts the gate already reads, so it needs no vocabulary DEC-010 lacks. Two blocks on one line, one of them mended, read as no progress and reach the person early, and the same ground under another line reads as progress until the limit.

**Why the count runs across a design's revisions.** Every revision is a new text (DEC-010 point 3), so a count for each text would start again each round and never reach the limit. A design posted afresh, or sent back by the person, starts it again, so it is not cut short by an earlier design's rounds, and each record measures one design.

**Why a round only a person blocks does not count.** A person decides in it, so DEC-010's fear of a block with nobody deciding does not apply, and a person the project named is not overruled after one block. Such a block cites no line, so it has no progress to read.

**Why only the builder says that a block cannot be met.** Only the builder can end its run with a question. A participant's mark for it would be a vocabulary DEC-010 rejects, and the next round's lack of progress brings the piece to the person anyway.

**Why the gate reads the rounds, and a command records them.** The engine stores no position (DEC-010 point 4), so the gate works the rounds out from what is posted, and a record a gate read would be the stored receipt DEC-010's Context warns of. The command that already posts the verdicts writes the record, which only the measure reads. software-engineering reads its own setting and its own verdicts, and project-management, on which it depends, reads nothing of software-engineering's.

**Why the limit applies at once.** A change of it moves only the moment the person is asked, never what a structure must meet, so it holds no work, and DEC-010 point 9's reason to cut over does not reach it.

### Alternatives considered

- **Every blocked design round sent to the person.** Not taken as the default: a block a revision can mend would cost the person a decision each time. A project gets it by setting the limit to 1.
- **A stop on no progress with no limit.** Not taken: revisions that each mend one block and meet another could loop with nobody deciding.
- **The count started again for each text.** Not taken: every revision is a new text, so the limit would never be reached.
- **The count kept for the piece, never started again.** Not taken: after one stop, every later block would go straight to the person, and the record would mix designs.
- **A round only a person participant blocks stopping the piece at once.** Not taken: that participant may not be the person who decides, and a person already decides in it.
- **A participant's verdict marking a block that cannot be met.** Not taken (Rationale).
- **The limit in project-management's configuration, counted by the builder point's holder.** Not taken: project-management would read a setting of software-engineering's, against their dependency.

## Implications

- **What accepting this record authorises:** its five points, and the edits to DEC-010 below, its Tasks' among them.
- **Accepted together.** This record rests on [project-management:DEC-099-stuck-tasks], which drops the limit on questions the rounds counted toward. DEC-099 rests on [project-management:DEC-098-change-base] and [project-management:DEC-097-step-back], and [project-management:DEC-100-escalation-label-name] names its label. [software-engineering:DEC-013-pages-by-kind-of-software] rests on those three, and [pkit:ADR-116] is accepted with it. So a person accepts the seven records in one change, their words shown together, and nothing rests on any of them until all seven are accepted.
- **Edits to DEC-010,** made in this change once a person accepts this record, their words shown to that person first (COR-066 point 5). They change DEC-010's bound on design rounds, its decision that the rounds are bounded and the person decides past the bound standing. They widen it, since the rounds no longer share a limit with the piece's other questions and a round only a person participant blocks counts toward none; narrow it, since a round that mends nothing stops them at once; and complete it, with the setting's home, who reads the rounds and the record of each. They narrow point 9's cut-over of a stricter setting by one exception, the limit, which applies at once. Each is a decision of its own, which accepting this record accepts, and each carries the pointer *(refinement per [software-engineering:DEC-014-design-round-limit] point N)*, N the point it rests on:
  - in "The roles the steps meet", the builder point's "A piece stops for the person once it has asked as many questions as the command allows, its *limit on questions*." reads *Each question a piece's build asks stops the piece for the person ([project-management:DEC-099-stuck-tasks] point 1).*;
  - point 5's bullet "The builder answers a block": "or contests an agent's block, with its reason," reads *or contests a block, an agent's or a person participant's, with its reason,*;
  - point 5's bullet "The rounds are bounded" reads *__The rounds are bounded, and run only while they make progress.__ A round is one in which a participant's block holds the gate on a text, and it counts where an agent participant's block holds in it. The rounds count for each design: a text, and each revision the builder posts in answer to its blocks, from the first posting to an approval or a stop. A text posted otherwise starts the count again: a first design, one that a trigger or a departure found while building brings, one that the hand-back's check brings, and a revision posted after the person sends a design back or upholds a block. The step stops the piece for the person once a design's rounds that count reach the project's limit on design rounds: an optional setting in the data point that holds the binding of participants, one value for the project, of 1 or more, 3 where it is left out, which applies at once. It stops it at once, whatever the limit, where a round that counts mends no agent participant's block of the round that counted before it, a block matched by its participant and the line or point it cites. A round only a person participant's block holds counts toward neither: the builder revises or contests, and that participant ends the rounds by approving. Only the builder says that a block cannot be met without a change of the piece's scope or of a decision, by ending its design run with a decision question; a participant that judges so says it in its reasons, as an advisory remark. The gate's predicate reads the rounds from the texts and verdicts on each check. The command that posts an agent participant's verdict records each round's result on the piece, through the tracking role's mechanism for recording events, for the measure alone. The builder point's holder turns the step's stop into its decision question, through the build command's consultation of the step (point 6), and the person approves the text in the participants' place, rules on its blocks, or sends it back. Where no command runs the build and the work is tracked, whoever dispatches the builder keeps the same bounds and the same record, and brings the design to the person where the rounds stop.*;
  - point 9's "A project's own setting that makes the step stricter, such as a lower share, cuts over at the commit that sets it, the same way." reads *A project's own setting that makes the step stricter, such as a lower share, cuts over at the commit that sets it, the same way, save the limit on design rounds, which applies at once (point 5).*;
  - its Rationale "Why the rounds are bounded": "Counting each binding round as a question puts the design under the same bound as every other question a piece asks, and the person decides past it." reads *A limit of the design's own rounds brings such a piece to the person, and a round that mends no block brings it at once, since another round would meet the same block on the same ground. A round only a person participant blocks has a person deciding in it, so it does not count. The project sets the limit, since only its own rounds show whether a second settles what the first did not, and the record of each round shows it.*;
  - its cost's "each binding round costs one of the piece's questions" reads *a piece whose rounds stop costs the person a decision*;
  - its Implications' "is for the measure project-kit#3629 asks for." reads *is for the measure project-kit#3629 asks for, which reads the record of each design round (point 5).*;
  - its Implications' Task for the process definition: "and the participants' data point with its default." reads *and the participants' data point with its default, the limit on design rounds an optional field of it, and the count, progress and stop of the design rounds its gate predicate reads (point 5).*;
  - its Implications' Task "the command that starts an agent participant on its brief and posts its verdict" adds, after "the gate reading a `[block]` that cites no line as `[advisory]`", *, and records each design round's result on the piece (point 5)*.
- **Built by DEC-010's Tasks,** under project-kit#3629, to DEC-010 as edited here, the build command's consultation turning the stop into its question. The record of each round feeds the measure DEC-010 leaves to that issue, of whether the step pays.
- **Surface change:** DEC-010's Tasks declare their changesets. **No migration:** the limit is an optional field, and with none the default holds.
