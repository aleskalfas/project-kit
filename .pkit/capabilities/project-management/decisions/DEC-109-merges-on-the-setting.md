---
id: DEC-109
title: The landing command merges on the person's delegation setting
status: accepted
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

> **Partially superseded by [DEC-110](DEC-110-small-findings-and-checked-answers.md).** An answer nobody asked for, or a reason for no anchors, on a file whose answers the setting leaves to the delegate, makes no run an ordinary one, and asks nobody once a reviewer checked it. Overturned, for such an answer: point 1's "it holds an answer nobody asked for, or a reason for no anchors".

**In plain terms:** a person's delegation setting can let changes merge without them. The landing command, `pkit pm land-work`, then merges a change once its checks pass and every reviewer approves it. It asks each reviewer whether the change weakens a check or lets agents do more, and whether it always waits for a person, as a release does. It also reads *plain signs* in the files, such as a deleted test. At *few*, a change that weakens something waits on one short question. At *off*, it merges and heads the list they read afterwards. At *ask*, nothing changes: every merge is the person's.

This holds in every project that installs project-management. Each project keeps its own setting, which reads ask until a person raises it, and its own reviewers, as many as its configuration and the change's files call for.

**An example, at few.** An approved change deletes a test. The person sees:

```
This change deletes the test that a refund is paid once. Merge it?
  seen in the files: tests/test_refund.py is deleted
  said by: code-reviewer
  yes: pkit pm land-work 412 --yes --expect-head 1a2b3c4...
```

## Context

A merging component's record says how it merges on a person's setting ([pkit:COR-072] point 13, [pkit:COR-082]). [pkit:COR-083] says when a verdict carries over. The backbone reads the setting and most signs ([pkit:ADR-126]), and makes the clones ([pkit:ADR-130]).

**Terms.** *Loosens* and *marked* are COR-082's. The *landing state* is what the merge would give, and the *tip* the default branch's commit at the host (ADR-126). A *run on the setting* may merge with no person's word, an *ordinary run* only on one. Each starts in its *start folder*. *The person's clone* is the one that folder belongs to, never ADR-130's copies.

## Decision

**The landing command alone merges into the default branch on the person's delegation setting. The tip's own code judges, on verdicts of reviewers it started. What waits for the person stops it with one question.**

### 1. When a run is on the setting

Where the setting hands merges on, a run given no `--yes` or bypass is on the setting, at a terminal too. The first in a clone, and the first after the words change, shows the setting's words and stops (ADR-126 point 7).

It is an ordinary run, and says why in one line, in continuous integration, where the clones or point 7's store cannot be had, and where the person is asked whatever reviewers say:

- the backbone's answer, or a sign, asks (point 6);
- both the hook and the sandbox are off, and the setting does not accept that (ADR-130 point 3);
- the base is not the default branch, or merges through a queue, or the head is from elsewhere ([project-management:DEC-067-heads-that-start-programs]);
- a person or a remote reviewer reviews, or the project declares that it runs no checks;
- a block is contested or ruled on ([project-management:DEC-091-judged-blocks] point 5), a deferred build is not shown built ([project-management:DEC-087-deferred-builds-claimed] point 5), or the change clashes a third time ([project-management:DEC-090-clashes-caught-before-review] point 8);
- it holds an answer nobody asked for, or a reason for no anchors.

Where the setting hands merges on, and the clones and the store can be had, an ordinary run still goes by points 2 to 9. Only its merge waits, for the person's yes. Otherwise it runs as at ask.

### 2. The tip's own code judges, in a clone

- **Before the clone,** the run finds the pull request, and refuses unpushed commits.
- **The copy that judges and merges** is the tip's landing command, in ADR-130's clone. It is handed the head, any `--lower` and the start folder, whose lowering counts too.
- **Each reviewer** works in a clone at that tip, and counts in the start folder's register ([project-management:DEC-082-pace-of-subagents] point 7).
- **The checks at the landing** need installed tools, so they run in the start folder. The tip says which there are, and one the two define differently gives no answer.
- **After the merge,** the existing completion of a merged pull request runs in the start folder, asking nothing.

### 3. Who reviews, and what comes first

- **Who:** each reviewer the tip requires of the change, and each merge reviewer the setting declares.
- **Whose verdicts count:** only those the command recorded itself, of reviewers a run under point 2 started (point 7). Each is still posted, but one read from the pull request approves nothing.
- **First, what needs no reviewer:** the merge command's gates, such as open boxes, waits, claims and clashes; the answers, save that one [project-management:DEC-110-small-findings-and-checked-answers] point 3 may cover is read once the reviewers have finished (refinement per DEC-110); the checks at the landing; and every check on the pull request.
- **One retry.** A reading that failed, or that lacks one of point 4's two lines, runs once more. What it still lacks is a missing answer. A reviewer that cannot review says `Could not review: <why>`, and has failed, not refused.

### 4. Two questions, asked in the brief

Where the setting hands merges on, the brief asks each reading to end with two lines:

```
Loosens: no
Always waits: unsure: may change which merges the report lists first
```

- **An answer** is `no`, `yes: <what>` or `unsure: <what>`, whose words finish "This change ...", read as leniently as a finding's tag ([project-management:DEC-028-agent-as-approver-paths]). A "no" with a "but" is unsure.
- **The brief** points to COR-082's Terms and point 2. It says that neither answer is a reason to withhold approval, and that a change to the guard's code always waits only where it loosens the guard.
- **Joined,** yes beats unsure, and unsure beats no.

### 5. The signs this capability reads

Each compares the tip with the landing state.

- **A test is gone** (loosens): a file the setting's `tests` matches deleted, or moved to where it matches nothing.
- **A reviewer is gone** (loosens): a reviewer or a reading dropped, a rule that requires one dropped or altered, an opt-out added, or a person's review handed to agents, in the configuration or a component's contribution.
- **A check is gone** (loosens): a workflow of the host's, its pull-request trigger, a job or a step removed or altered.
- **A consent changed** (always waits): the fixers' grant list, and the switches that let an unwatched run start a fixer or add a card ([project-management:DEC-069-when-fixers-start] point 4, [project-management:DEC-072-sync-gives-missing-cards] point 3).
- **The declaration of kinds changed** (always waits): any difference in the project's file for it ([project-management:DEC-055-pr-lists-answers] point 3).

### 6. What asks, what is marked, and what goes back

- **Asks, at few and off:** what always waits, by a sign, a yes or an unsure; a file kept below land; a missing answer of a reviewer, a sign or a check at the landing; and answers left to the delegate that no reviewer's number matches (refinement per DEC-110).
- **Asks at few, merges marked at off:** what loosens, by a sign, a yes or an unsure.
- **Back to the builder, with nobody asked:** a failed check; a conflict; a refusal; a missing or unchecked sentence ([project-management:DEC-055-pr-lists-answers] point 3); and a revalidation the merge would leave answered apart.
- **A failing check at the landing** goes back too, but may be the start folder's fault. Its stop names that folder and the person's command, with `--expect-warning`. A builder whose change is not the cause runs again where the tools are, or hands the command on.
- **A finding for a person** (`[person]`) holds no merge, and goes into the record.

### 7. What the command remembers

- **The store** is one folder of the command's own in the person's clone, in the part of the project's folder that agents are kept out of ([pkit:ADR-130] point 2). Each entry is a small file, written whole. It is no link, and writable by nobody else.
- **It holds:**
  - each approval, with its head, tip, two answers, findings for a person, small findings, its count of the answers it checked (refinement per DEC-110), and a code of the title and description;
  - each refusal, yes and unsure of any run where the setting hands merges on, with its words, by the change's code;
  - each stop with its causes, and each finding judged.
- **What reaches it:** a command outside the sandbox could forge an approval there.
- **A kept approval counts** where COR-083 point 1 lets it, as the backbone tells (DEC-055 point 3), and the title and description are unchanged. New answers go to each reviewer that judges more than the kind of file it is required for (DEC-028, "Stale-verdict handling") or, with none, to all. A reviewer whose rules changed, or may have, reads again.
- **The change's code** stands for its difference from its base, less the answer files it adds. A rebase, a clean merge of the base, an empty commit or a new answer keeps it. Any other change, even of a space or a file's mode, gives another.
- **A refusal with this code ends the run before any reviewer starts,** from the store or as a request for changes on this pull request, whoever made it. A yes or unsure counts beside the new answers. Once the code differs, the brief hands each reviewer the words.
- **A refusal lapses** once what it names has changed, where each of its blocks rests only on the title, the description or a label (COR-083 point 2), or on an answer file, whose mending changes the diff (COR-072 point 5). The brief has the reviewer mark such a block.
- **Only a person lifts another,** by a ruling (DEC-091) or an override of the reviewer ([project-management:DEC-050-per-reviewer-override]), and the merge is then theirs.

### 8. The last look

Just before the merge, the run takes a lock in the person's clone, and holds it until the merge, so reviews run side by side. It asks the host whether the tip, or the pull request's head, title or description, moved. It also reads again the setting, with any lowering, and each request for changes on the pull request. A new request, or a setting that hands the merge on no more, ends the run. Where only the tip moved, it lets go and starts again at the new one, with the approvals that still count, up to three times. Else it ends. The merge is pinned to the head judged.

### 9. The question of a stop

- **Its words:** "This change", each cause in a reviewer's words or else the program's, then "Merge it?", with who said each below.
- **Where an answer is missing,** it says whose, what the change alters and what others said.
- **Shown with it:** each finding for a person, and the text of a decision they accept.
- **The answer.** At a terminal the run asks. Elsewhere it ends ready and prints the command with its flags. An agent shows the question word for word, and acts only on the person's yes.

### 10. The record, and the report

- **The record** ends the squash commit's body, headed *Merged without asking*. The merge request carries it, so no merge lands without it, and nothing in it closes an issue. It gives the level, area and step; who approved; what a marked change loosens; how to undo the merge, though not what ran meanwhile; each finding for a person, by rule and file; how many small findings there were, and on which files (refinement per DEC-110); and what the answers tell the person ([project-management:DEC-065-answers-read-from-check] point 4).
- **The report** is `pkit pm list-merges`: the last 30 days' marked merges, then the others; each finding not yet judged, however old, in full; and the stops in the person's clone by cause. `--judged <PR>`, on the person's word, clears that pull request's findings from that clone's list, and nothing else.

## Rationale

**Why the command trusts its own store.** Any session can post a verdict as a comment. One that can forge the store can as well merge by the host's own command.

**What this cannot hold.**
- The first step and the checks at the landing are the start folder's code, which a change can rewrite.
- A merge past the landing command, or just after the last look, one from another clone among them.
- A refused change altered by a line, or brought back from another clone.

## Implications

**Overturned in part** once this record is accepted, each by a top paragraph that opens *"**Partially superseded by [DEC-109](DEC-109-merges-on-the-setting.md).** Where a run may merge on the person's delegation setting,"* and goes on:

- **[project-management:DEC-006-state-machine-and-cascade]:** *"the setting authorises each merge it lets through. Overturned there: "User (per-PR approval)" for Review → Done; "are per-issue and in-session — no standing "go ahead with everything" applies in a later turn"; and "user authorises merge" in the closure triggers."*
- **DEC-028:** *"a finding for a person holds no merge, and a reviewer that could not review has not refused. Overturned there: what the `[person]` bullet and its index row say of a landing run authorised in advance; and "A reviewer that could not review the change requests changes and says why"."*
- **DEC-055:** *"a finding for a person holds no run, and a revalidation left answered apart goes back. Overturned there: the Decision's "it merges only if the run found, at its start, every verdict carrying such a finding, and each stands for the head the run merges"; point 3's "The findings' hold", as to such findings; and its "This is information, as the list is, and stops nothing"."*
- **[project-management:DEC-063-task-builder]:** *"the landing command starts the reviewers, and the setting authorises the merge. Overturned there: point 8's "The seat asks for the verdicts" and "The person authorises the merge"."*
- **DEC-069:** *"turning the switch off asks too. Overturned there: point 4's "A change that turns the switch off is not held"."*
- **[project-management:DEC-089-landing-checks-slot]:** *"the default branch names the checks, they run before the review, and one that fails sends the change back. Overturned there: point 3's "From the tree the landing command runs in", as to the entries, and "After the review, before the check of the merge"; point 5's "that it only slows this merge"; and point 7's "never refuses the merge"."*

**Refined in place,** each opening *"Where a run may merge on the delegation setting,"* and ending *"(refinement per DEC-109)"*:

- **[pkit:ADR-061] point 8,** on the body a direct merge carries: *"a caller may hand the command lines to add after that body, on a base with no queue."*
- **[project-management:DEC-013-branch-and-pr-conventions],** after "squash-commit body = PR body": *"the merge's record follows it."*
- **DEC-028, "Stale-verdict handling":** *"only verdicts the landing command recorded itself count."*
- **[project-management:DEC-032-conditional-reviewer-requirements] D4:** *"the landing command also starts each merge reviewer the setting declares."*
- **DEC-065 point 4:** *"these lines go into the merge's record."*
- **DEC-072 point 3:** *"a change that turns it off asks too."*
- **DEC-087 point 5, "Not shown built":** *"it holds the merge, which a finding for a person does not."*
- **[project-management:DEC-106-readings-of-one-reviewer] point 3:** *"a reading that failed, or lacks an answer asked for, runs once more before the join."*

**COR-009 is not edited:** it lets a project diverge by a record.

**Built in three steps,** nothing merging before the third:
1. the backbone's part (ADR-130), after ADR-126's;
2. the run in the tip's copy, with the questions, signs, store and stops, still asking every time, and saying what few would have done;
3. the merge, its record and the report, with the pm skill and agent, and the README.

**Rests on** COR-083 and ADR-130, accepted first or with it. **No migration:** no file a project owns changes.
