---
id: DEC-091
title: A reviewer may block on a judgement it names, and the builder may take it to the person
status: accepted
date: 2026-12-03
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a reviewer may block a change on a line that the document it judges by marks as blocking, even where seeing the break takes a judgement, as long as the finding names what it sees and says it is judged. The builder gets the finding in a fix round, as it gets any block, and no person is asked. A builder that disagrees contests it, with its reason. The contest waits on the person who authorises the merge, who rules on it, and both are kept on the pull request. A ruling for the builder lets that one finding pass, only through the landing command.

Say a reviewer judges by a page whose blocking line reads "a function does one job", and a change adds a CSV export to a function that already loads orders and prints reports. The reviewer writes `[block] (judged: a function does one job)`, naming the export as the function's third job. The builder either moves the export into a function of its own, or contests: the export is part of printing reports. The contest goes on the pull request, and the change waits for the person. Upheld, the next fix round moves the export. Ruled for the builder, the landing command passes that reviewer on that finding, and posts the audit of it.

## Context

Each finding in a verdict carries one of three tags ([project-management:DEC-028-agent-as-approver-paths], "Finding tags"). A `[block]` finding names an objective failure the change owns, one the reviewer's remit settles with no reading left to choose. A `[person]` finding cites an accepted rule and goes to the person who authorises the merge. Every other finding is `[advisory]`: it rides an approval, and no step brings it to anyone.

A reviewer may judge by a document that marks some of its lines as blocking, such as a page of good practice ([software-engineering:DEC-007-page-of-good-practice] point 1). Some such lines take a reading to judge, such as whether a function does one job. Under DEC-028 a finding on one is `[advisory]`, since it is no objective failure, and it cannot be `[person]`, since the page is no rule set. Yet the faults such lines exist for are built up one diff at a time, each diff reviewed with its structure advisory (project-kit#2658). The person deciding this record chose that such a finding blocks, and that the builder may contest it.

A contest has to outlive the session it was made in. A builder's hand-off reaches only whoever started it. A push makes a verdict stale, and the reviewer then judges the new head afresh. The per-reviewer override is given at the merge and kept nowhere ([project-management:DEC-050-per-reviewer-override] point 3). A merge through `done-work` skips the landing command's steps: the list of answers it writes for the head ([project-management:DEC-055-pr-lists-answers] points 3 and 5), the checks at the landing ([project-management:DEC-089-landing-checks-slot]) and the check of the merge.

## Decision

**A `[block]` finding may rest on a judgement, written `[block] (judged: <the line>)`, where it judges a line that a document its reviewer's instructions point to marks as blocking, and names on the diff what it sees break the line. A fix round carries it to the builder with no person asked. A builder that contests it, with its reason, holds the merge for the person who authorises it, who rules. The contest and the ruling are kept on the pull request, and a ruling for the builder lands only through the landing command, which lets that finding pass.**

### 1. A judged block

- **What it is.** A *judged block* is a `[block]` finding that judges a change against a line a document marks as blocking, where seeing the line's break takes a reading. It names on the diff what it sees break the line, such as the second job a function takes on.
- **Its form.** It is written `[block] (judged: <the line, as its document words it>)`, in the place DEC-028 gives a reviewer's grade. A reviewer that also grades the finding writes its grade after that, as `[block] (judged: <the line>) (hard-reject)`. Only a finding in that form is a judged block, and only it may be contested.
- **The document.** It is a document the reviewer's instructions point it to judge by, which marks each of its lines as blocking or not, such as a page of good practice. It is never the reviewer's own definition. The builder reads the document before it builds, and the document's owner, not the reviewer's author, chooses what blocks. A project's conventions corpus counts where it marks a line as blocking, as a page does, since the project owns it and chose the mark. A rule of a rule set is never judged this way: a reviewer cites it in a `[block]` or a `[person]` finding as DEC-028 has it cite a rule.
- **The document as it stands at the base.** A judged block judges the change against the document as it stands at the change's base, the merge base of the change's head and its base branch (refinement per [project-management:DEC-098-change-base] point 1). An edit the change makes to the document is reviewed with the rest of its diff.
- **A finding that names nothing** on such a line is `[advisory]`.
- **Only on a line the reviewer's instructions have it judge,** as a reviewer cites a rule only when its instructions have it judge that rule (DEC-028, "What a reviewer tags"). The tag widens no remit.
- **Otherwise a block like any other.** It names what the change owns, by its reviewer's own discipline, and it withholds the approval. The verdict line alone decides the gate.

### 2. A fix round carries it, and the builder may contest it

- **No person is asked.** A fix round carries a judged block to the builder, word for word, as it carries any `[block]` finding.
- **The builder fixes it, or contests it in its hand-off,** with its reason: why what the finding names does not break the line.
- **What may be contested.** Only a judged block, and none that a ruling upheld (point 3). A builder fixes every other `[block]` finding, as before. A judged block two readings of one reviewer word alike is one block for its contest and its ruling (refinement per [project-management:DEC-106-readings-of-one-reviewer] point 3).
- **Whoever runs the fix round posts the contest** on the pull request, with the builder's reason word for word, and tells the person. A worker that builds in its own session runs its own fix round, so it posts its own contest.
- **Under the build command** ([project-management:DEC-063-task-builder]), a contest is a decision question (DEC-063 point 6). The command posts it on the Task, and on the pull request as the contest (refinement per [project-management:DEC-099-stuck-tasks] point 1). One question names each judged block the builder contests in that fix round, each with its reason, so the person rules on each at once. The build resumes with the person's answer in its brief, and the command posts that answer on the pull request as the ruling (point 4).
- **A contested change waits on the person,** not on its builder. A worker takes other work meanwhile, as it does while a change waits on its conventions' entries.

### 3. The person rules

- **Shown as a `[person]` finding is.** The person who authorises the merge is shown the finding whole, with the builder's reason. The finding keeps its `[block]` tag in the verdict.
- **It holds the merge as a block does** until the person rules. An authorisation to merge given before the contest decides nothing of it. Nor does a standing authorisation, or a delegate ([pkit:COR-072]): a ruling is the person's own word, given after they were shown the contest.
- **Upheld:** the next fix round carries the finding with the ruling, and the builder fixes it.
- **For the builder:** the landing command lets that finding pass (point 5).

### 4. The contest and the ruling are kept on the pull request

- **Each is a comment in a fixed form,** carrying the audit marker ([project-management:DEC-049-audit-journal-model]). It names the reviewer, the head of the verdict, the line the finding judged and the finding's first line.
- **The contest** gives the builder's reason.
- **The ruling** says upheld or for the builder, with the person's reason. It is posted only at the person's word, as a person's word on a clash is ([project-management:DEC-090-clashes-caught-before-review] point 7).
- **So every later step can read them.** A fix round's brief carries each ruling on a finding it carries. A reviewer that reviews a later head is given the rulings, and raises no finding a ruling decided. From the release in which the landing command reads rulings, that reviewer is given only the rulings the landing command counts (point 5) (refinement per [project-management:DEC-101-machine-notes-one-mechanism] point 7). A judged block it raises anyway is a new finding, contested as any other.
- **No security boundary.** Where every clone works under one account, a comment's author does not prove who ruled. Like the guard of [project-management:DEC-035-instance-ownership], this catches mistakes.

### 5. A ruling for the builder lands through the landing command alone

- **The landing command reads the rulings.** Where every `[block]` finding in a reviewer's verdict that stands for the head is a judged block a ruling for the builder names, it passes `done-work` that command's own `--bypass-reviewer` for that reviewer, with the ruling's reason (DEC-050 point 1). The override is DEC-050's, audited as its point 4 has it, and its audit names the ruling. The slot counts as satisfied by override, never as an approval (DEC-050 point 2). Any other `[block]` finding stops the run as before. It counts a ruling only where the writer of rulings of the capability's mechanism for machine-read notes wrote it, as that mechanism's frame check tells: a ruling posted with the free-form comment command carries that command's marker and counts for nothing, and the person posts it again through a command that writes rulings. Where two rulings that count on one contest differ, the run stops until a person deletes one (refinement per [project-management:DEC-101-machine-notes-one-mechanism] points 5 and 7).
- **Read afresh at each run.** The ruling is kept on the pull request, and each run of the landing command reads it again, for the verdict that stands for the head it merges. So it is the persisted signal a later run reads back that DEC-050 point 3 refuses, and this record overturns that point in part.
- **A contest with no ruling** stops the run as waiting on the person's ruling, never as a change to hand back to its builder.
- **Never through another merge command.** `done-work` run on its own, or `merge-pr`, skips the answers' list, the checks at the landing and the check of the merge, so no change a ruling lets pass merges through either.
- **A run authorised up front** merges past a ruling only if it found the ruling when it started, as it merges past a `[person]` finding only if it found that finding's verdict (DEC-055 point 3). An authorisation for an earlier head that covers a later head never covers that head's merge past a ruling.
- **No standing authorisation merges it.** A ruling for the builder is no approval, so the change does not meet the reviewers' approval a standing authorisation rests on (COR-072). The person authorises its merge.

### 6. The cost, and the trail

- **Every contest waits on the person.** Nothing settles one without them, and a change stays held until they rule.
- **The verdicts are the trail.** Each judged block stays in its verdict on the pull request in its form, with the line it judged, whether the builder fixed it or contested it, and the contests and rulings stand beside it. So a line's blocks can be counted: how often they were fixed, contested, upheld and ruled for the builder. That count is the evidence for keeping a line blocking or retuning it, as the override trail is a reviewer's (DEC-050, "The override trail is the retune signal"). Counting them is not built here.

## Rationale

**Why a judgement may block.** An `[advisory]` finding reaches no one (DEC-028, "Why three finding tags"), so a fault built up one diff at a time passes every review that sees it. A line the document's owner marks as blocking is that owner's choice of what holds up a change, as an accepted rule is.

**Why the finding must name what it sees, in a fixed form.** DEC-028 blocks only on objective failures so that a veto on taste does not train the override reflex. A finding that names what it sees can be answered: the builder can say why the named thing does not break the line, and the person can check both. A finding that names nothing gives neither anything to answer, so it stays advisory. The form lets a builder, a command and a count tell a judged block from an objective one, which no one may contest.

**Why never the reviewer's own definition.** A line in a reviewer's definition would let the reviewer's author choose what blocks, out of the builder's sight. A document the builder reads before it builds tells it what will block, and its owner answers for the mark. A project's corpus meets both tests. A rule set has its own path, through DEC-028's citation of a rule.

**Why the builder first, with no person asked.** Most such findings are right and cheap to fix, and a fix round costs less than a person's attention. Sending every one to the person would make each structural finding a question at the merge.

**Why a contest goes to the person.** The reviewer and the builder then disagree on a reading, and neither can settle it. The person who authorises the merge is placed to judge it, as for a `[person]` finding. Siding with the builder takes the person's own word, with its reason on record, so no builder clears a block alone, and no authorisation given before the person saw the contest stands in for it.

**Why the contest and the ruling are kept on the pull request.** The steps after a contest run in other sessions: a fix round, a review of a later head, the landing. A hand-off reaches only the agent that started its builder. Kept on the pull request, the contest and the ruling reach each step, so no finding is contested twice once ruled, and no ruled finding goes back to a fix round.

**Why a decision question in the build command's flow.** A builder there ends with a result or a question, and the command reads each ending mechanically (DEC-063 point 5). A contest set among what a result left undone reaches no one, and the next brief carries the same finding back. As a decision question it reaches the person and waits on the Task, so it cannot loop without the person (refinement per [project-management:DEC-099-stuck-tasks] point 1).

**Why through the landing command alone.** That command writes the list of answers for the head it merges, runs the checks at the landing and checks the merge as it would land. Another merge command skips each. It merges through `done-work`, so it overrides with that command's own flag, and the override keeps DEC-050's audit and its distinct state.

**Why DEC-028 and DEC-050 are overturned in part, not refined.** DEC-028 decides that a `[block]` names only an objective failure, and a judged block rests on a reading. DEC-050 point 3 decides that no later run reads an override back, and the landing command reads a ruling kept on the pull request. Each decides otherwise than this record, so each stays as it stood, under a *Partially superseded by* line. DEC-050 rejected a persisted override because it risks overriding once and merging anything after. A ruling covers that risk in part: it names one finding at one verdict's head, and it lets a reviewer pass only while that verdict stands for the head merged. A later head whose verdict goes stale brings a new verdict, and a judged block raised there is contested afresh.

**Why a run authorised up front must find the ruling.** A ruling posted after such a run started came after the authorisation, so the person authorised without knowing it, as with a `[person]` finding (DEC-055 point 3). A covered later head merges only where nothing there needs the person, and a ruling is the person's.

**Why the tag stays `[block]`.** The verdict line alone decides the gate, and a reviewer's finding does not change because the builder disagrees with it. The person's ruling is what changes the outcome, and it is kept beside the finding.

### Alternatives considered

- **Such findings as `[person]`, never blocking.** Rejected by the person deciding this record: every structural finding would wait for the person at the merge, and none would reach the builder in a fix round.
- **A judged block with no contest.** Rejected: a reviewer's reading would bind the change, with only an override to appeal to, the reflex DEC-028 exists to avoid.
- **A `[person]` finding citing a page's line as its rule.** Rejected: a page is no rule set, and its lines bind no artefact (COR-051 point 1).
- **The contest in the builder's hand-off, and the person overriding through `done-work`.** Rejected: the hand-off reaches no later session, a push brings the finding back with nothing to show it was ruled on, and `done-work` skips the landing command's steps.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record, their words shown first (COR-066 point 5):
  - **[project-management:DEC-028-agent-as-approver-paths]** takes a *Partially superseded by DEC-091* line. It names as overturned: the `[block]` bullet's "an objective failure the change owns, one the reviewer's remit settles with no reading left to choose", and the sub-decisions index's "`[block]` is an objective failure the change owns", as the only ground of a block; and the Rationale's "So does a judgement call within the reviewer's remit that no rule backs", for a judged block. The rest stands, and each passage stays as it stood.
  - **[project-management:DEC-050-per-reviewer-override]** folds DEC-091 into its *Partially superseded* line. That line names as overturned point 3's "**not** a persisted signal a later `done-work` run reads back", for a ruling for the builder, which the landing command reads at each run (point 5). Point 3 stays as it stood.
  - **[project-management:DEC-055-pr-lists-answers] point 3, "The findings' hold",** a refinement: a run authorised up front merges past a ruling only if it found the ruling when it started, and a covered later head never merges past one.
  - **[project-management:DEC-063-task-builder],** each a refinement:
    - **Point 3, "What a later build adds":** a fix round's brief carries each ruling on a finding it carries.
    - **Point 5, "A question":** a contest of judged blocks is one decision question, naming each with its reason.
    - **Point 6, the decision row:** a builder's contest of a judged block.
    - **Point 6, "The question waits on the Task":** a question that contests judged blocks is posted on the pull request too, as the contest, and the person's answer is posted there as the ruling.
    - **The build contract's version stays** (point 2): a builder that never contests fixes every block as before, so the addition breaks no builder that conforms.
- **The pm skill,** in this change once this record is accepted: the fix-round rule of `transition-state`'s review step, and the worker's loop in `work-loop`, carry a judged block like any block, post a contest on the pull request, and leave a contested change to the person. A change ruled for the builder waits in Review until the landing command reads rulings.
- **Tasks the coordinator files under project-kit#3628,** each citing this record and declaring its changeset:
  - `review-pr`'s brief, its finding tags' text and this capability's README, "Findings a person judges": the judged block, its form, its contest, and the rulings given to a reviewer of a later head.
  - The posting of a contest and a ruling in their form, and the landing command's reading of them (point 5): the override it passes `done-work`, its stop on a contest that waits for a ruling, and its hold on a run authorised up front.
- **The build command** takes the contest as a decision question and posts the contest and the ruling, as part of DEC-063's build, project-kit#2287.
- **Until the landing command reads rulings,** whoever runs a fix round posts a contest and a ruling with the command that comments on a pull request, in the form point 4 gives. A change the person ruled for the builder on waits in Review until that build lands.
- **No migration:** no file a project owns changes.
