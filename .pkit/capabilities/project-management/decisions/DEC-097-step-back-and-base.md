---
id: DEC-097
title: A change's base is its merge base, and a Task that must wait for a later base steps back
status: proposed
date: 2026-12-06
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** this record decides two things about a change and its Task. First, a change's *base* is the merge base of its head and its base branch: the newest commit of the base branch that the change holds. It is one commit for each head, wherever it is read, and moves only when the change takes in a later commit of its base branch; the builder's and each reviewer's brief name it. Second, where a Task's change must wait on another change that its branch cannot take in, the Task *steps back*. Once the person confirms every act, its pull request is closed, its branch deleted, and it moves back to Backlog or Todo, waits on the other change and is rebuilt from a fresh branch. A Task in Review may take that move back once no pull request of it is open. Where software-engineering is installed, a conventions entry that code would depart from lands first, in a Task of its own.

Say a Task's pull request is in Review when it turns out the change can land only after another change, one that writes a convention, has landed. Its author may take in the base only on a conflict or a merge a command names, so its branch can never hold that change. The step back's checks pass, and the person confirms each act. The pull request is closed unmerged, the branch deleted on the remote and in the clone, and the Task goes back to Backlog, waiting on the other Task. Once that lands, the Task is built again from a branch cut at a base that holds it.

## Context

[project-management:DEC-091-judged-blocks] point 1 judges a block against its document "as it stands at the change's base", and no record says which commit that is. The verdict's marker stamps the base branch's head the review command read ([project-management:DEC-028-agent-as-approver-paths], "Stale-verdict handling"). That head moves between a build and its review, and differs from clone to clone.

An author takes in the base only where [project-management:DEC-064-base-merge-named] point 4 lets them: on a conflict, a merge a command names, or a check that fails only on the host's merge. So a change that can land only once another change lands has no way to hold it, and its Task has no state to wait in. Review means a pull request open, and [project-management:DEC-006-state-machine-and-cascade] lets a Task move back only from In Progress. Yet [project-management:DEC-094-idle-changes-gate-new-work] point 1 already offers the author of an idle pull request to close it and send its Task back to Backlog, a move DEC-006 does not admit from Review.

Where software-engineering is installed, its agents read the conventions corpus at the change's base ([software-engineering:DEC-013-pages-by-kind-of-software] point 4). [project-management:DEC-060-foundation-before-slices] points 2 and 5 have a corpus entry written in the change that brings code to it, where it binds nothing on that change.

## Decision

**A change's base is the merge base of its head and its base branch, and the briefs name it. A Task whose change must wait on another change its branch cannot take in steps back: it gives up its change, every act confirmed by the person before any is made, and is rebuilt from a fresh branch once the other change lands.**

### 1. A change's base is its merge base, and the briefs name it

- **The change's base** is the merge base of the change's head and its base branch: the newest commit of the base branch that the head holds. It is one commit for each head, whoever reads it and from whichever clone. It moves only when the change takes in a later commit of its base branch, which makes a new head.
- **The briefs name it.** The build command's brief names it beside the commit the build starts from, and the review command's brief names it beside the head each reviewer reviews. A build that takes in a later commit of its base branch names the commit it takes in, which is the change's base once merged.
- **The verdict's marker keeps the base branch's head.** Its `base=` stays the head of the base branch the review command read, by which a verdict finds its base retargeted or rewritten (DEC-028, "The base it was reviewed against"). The change's base is the merge base of that head and the reviewed head.
- **A verdict that stands across a clean merge of the base** was judged at the earlier base (DEC-028, "Stale-verdict handling").

### 2. A Task whose change must wait on a change its branch cannot take in steps back

- **When.** A Task steps back where its change can land only once another change has landed and its branch holds it, and no case of DEC-064 point 4 lets its author take that change in. Where software-engineering is installed, a Task whose change meets a clash of two blocking lines waits so on the change that writes the person's answer ([software-engineering:DEC-013-pages-by-kind-of-software] point 10).
- **What it gives up.** Its pull request, where it has one, draft or ready, is closed unmerged. Its branch is deleted where it exists: on the remote, and in the clone with its worktree. The Task moves back to Backlog, or to Todo where it is in no Milestone, by DEC-006's move back (point 4 here). It records its wait on the other change's Task as any wait is recorded ([project-management:DEC-085-issue-waits]). Its work so far is given up.
- **In Progress or Review.** A Task In Progress, with no pull request or only a draft, and perhaps no branch on the remote, steps back the same way. Each act is made only where its target exists.
- **Its rebuild.** The start gate holds the Task while its wait is open (DEC-085 point 8). Once the other change lands, it is built again from a branch cut afresh at a base that holds that change. That build is a first build, and carries nothing an earlier build of the Task left.

### 3. Every act is the person's, confirmed before any is made

- **The checks first.** The move back's checks run first, without writing, before anything is asked or changed. On a refusal they foresee, nothing is made: the Task stays where it stands, keeping its claim. The person clears the cause and the step back starts again, or decides otherwise.
- **Each act confirmed, then made.** The person confirms, in the session that makes them, every act of the step back before any is made. These are the scheduling of the Task it will wait on, where that Task is new, the wait, the close, the deletions and the move back. Where the person refuses any, none is made, and the person decides what becomes of the Task.
- **Where the project's board carries the state,** the move back cannot be made (DEC-006, Implications). The step back stops before it asks for anything, and the person decides what becomes of the Task.

### 4. A Task in Review takes the move back, once no pull request of it is open

- **DEC-006's move back** is widened from In Progress to a Task in Review whose change is given up. It lands, releases the Task's owners and posts its reason as a move back from In Progress does.
- **Refused while a pull request is open.** A move from Review is refused while a pull request of the Task is open. The move changes the state alone, so the pull request is closed first, by the command that closes one. The move's checks without writing name an open pull request as the condition the close will meet, rather than refusing on it.

### 5. Where software-engineering is installed, an entry that code would depart from lands first

- **Two Tasks, the entry's first.** An entry of the conventions corpus whose code would break a line marked blocking at the change's base lands in a Task of its own. A second Task, waiting on it, brings the code to it. Two cases meet this: an entry a person chooses on refusing a walking skeleton's entry (DEC-060 point 2), and a foundation's convention a later Task changes (DEC-060 point 5).
- **In a skeleton's change,** an entry so chosen is not written, and the skeleton's code stays as the base's lines have it. Both Tasks are new, and they join the foundation's chain after the skeleton's Task: the entry's Task waits on the skeleton's Task, and the code's Task waits on the entry's Task.
- **A Task that finds the departure once its build has started** is narrowed to the entry. Its change writes the entry alone, which a person accepts with it and which lands first. Its body's criteria for the code move to the second Task, and any code its build brought to the entry leaves its change.
- **Filing.** Whoever runs the build files each new Task, declaring at filing what it waits on, or that it waits on nothing, and on the integration branch of the Task that met the departure where it names one. For a skeleton's entry, both Tasks go under the foundation's Feature, so the slices still wait for them. For a later change to a foundation's convention, both go under the parent of the Task that changes it. The person schedules each as any Task.
- **Where the person refuses the entry,** the code's Task is closed, or its wait removed, as the person directs.

## Rationale

**Why the merge base.** The tip of the base branch moves between a build and its review and differs from clone to clone, so a builder and a reviewer could judge one change against two documents. The merge base is one commit for each head. Judged there, a change cannot edit the document that judges it in the diff that breaks it, the edit DEC-091 point 1 keeps out. Named in the briefs, it reaches a reader whose clone holds an older tip.

**Why the marker keeps the base branch's head.** A verdict is stale once its reviewed base is no ancestor of the base branch's head (DEC-028). That test needs the tip the review command read, not the merge base, so the two are named apart.

**Why a Task that must wait steps back, rather than waiting in Review.** A blocking verdict stands across a clean merge of the base (DEC-028), so waiting in Review draws a fix round at every look at a block no fix can clear. Taking in the base for the other change is no merge DEC-064 point 4 lets an author make. Stepped back, the start gate holds the Task (DEC-085 point 8). Its work rests on a base without the other change, so none of it binds the rebuild. Its pull request is closed, since an idle draft would refuse its worker's next Task (DEC-094 point 1) and a ready one invites a merge of work given up. Its branch is deleted, since a branch kept under the Task's name would be reused by the command that starts the Task, or refuse the rebuild's push, and the rebuild would go on at the old base.

**Why the checks run first, and every act is confirmed before any is made.** Run first, a refusal comes while nothing has changed, so no Task stands with its claim lapsed while the person decides. A step back half made leaves a Task to wait on scheduled for a Task that never stepped back, or a branch kept at the old base. Each act gives up work or scheduling that is not the session's to give up, so the person confirms each, as the core rules ask before deleting what others made. Where the board carries the state, what a card moved back means is open in DEC-006, so the step back stops before closing a pull request whose Task it cannot move.

**Why a Task in Review takes the move back, and only once its pull request is closed.** Review means a pull request open. A Task whose change is given up states something false while it stands there, as one In Progress whose work stopped does, and DEC-094 point 1 already sends an idle ready pull request's Task back to Backlog. A draft left open by a move back from In Progress invites no review and no merge, but a ready pull request invites both, so a Task leaves Review only once its pull request is closed. With the checks run first, a move refused after the close, for a cause that arose after them, is made once its cause is cleared, and no Task is left in a state no move leaves.

**Why, where software-engineering is installed, a departing entry lands first.** Its agents read the corpus at the change's base, so an entry a change writes binds nothing in that change, and code brought to it there breaks a line every reviewer still holds. Landed first, the entry binds the Task after it. A Task whose build has started has a branch cut ahead of the entry, which cannot hold it at its base, so it writes the entry and hands on the code with the criteria that hold it, since its change merges only with its criteria met. In an empty corpus the skeleton's change sets the entries' form and place, so the entry's Task follows the skeleton's in the chain rather than beside it. A skeleton's own entries are written from code that follows the base's lines, so they do not pay this.

**The cost.** A Task that steps back loses its work so far, and the person confirms each act. A departing entry costs a Task of its own and a second change, and the code waits for the entry to land.

### Alternatives considered

- **The tip of the base branch as the change's base.** Rejected: it moves between the build and the review, and differs from clone to clone.
- **The Task waiting in Review for the other change.** Not taken: it meets the block at every look, and no merge it may make brings the other change in.
- **The move back closing the pull request and deleting its branch itself.** Not taken: the command that changes a state keeps to that one operation ([project-management:DEC-020-methodology-as-executable-commands]).
- **The move from Review admitting an open pull request.** Rejected: a ready pull request left open invites a review and a merge of work given up.
- **The acts confirmed one by one as the step back reaches each.** Not taken: a refusal midway leaves it half made.
- **The branch kept for the rebuild.** Rejected: the rebuild would start at the old base, as the Rationale says.
- **A departing entry and the code brought to it in one change.** Rejected where software-engineering is installed: the entry binds nothing at that change's base.

## Implications

- **What accepting this record authorises:**
  - the change's base defined, and named in the builder's and the reviewers' briefs (point 1);
  - the step back, every act confirmed before any is made (points 2 and 3);
  - DEC-006's move back widened to a Task in Review (point 4);
  - DEC-060 points 2 and 5 overturned in part, where software-engineering is installed (point 5);
  - the edits and the Task below.
- **Overturned in part.** [project-management:DEC-060-foundation-before-slices] opens a *Partially superseded by DEC-097* line, saying its case arises where software-engineering is installed. It names point 2's "are also written into that corpus, in the change that builds it" and point 5's "that Task also changes the entry, and a person accepts the changed entry with that Task's change", for an entry whose code would break a line marked blocking at the change's base, which lands first in a Task of its own (point 5). Both passages stay as they stood, and the rest of DEC-060 stands.
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown to that person first (COR-066 point 5). Each but DEC-026's changes what its record decides, so it is a decision of its own, which accepting this record accepts, and it carries the pointer *(refinement per [project-management:DEC-097-step-back-and-base] point N)*, N the point it rests on:
  - **DEC-091 point 1,** completed by defining the term it uses: its bullet "The document as it stands at the base" reads, after "the change's base", *, the merge base of the change's head and its base branch*.
  - **DEC-028,** completed: in "The verdict names the head it reviewed and the base it reviewed it against", after "names the head in the reviewer's brief", it adds *and beside it the change's base, the merge base of that head and the base branch's head it read; the marker's `base=` stays the base branch's head*. Its Implications' item on `review-pr`'s brief ends with *It names the change's base beside the head.*
  - **DEC-063 point 3,** completed: "What it holds" ends *its branch, the commit the build starts from and the change's base*. "What a later build adds" adds *for a merge of the base, the commit of the base branch it takes in, the change's base once merged*, and ends with *A Task's build on a branch cut afresh after it stepped back is a first build, and its brief adds none of these.* A field added to the brief breaks no builder that conforms, so the builder point's version stays (DEC-063 point 2).
  - **DEC-006,** widened:
    - its table's row "In Progress → Backlog or Todo (move back)" reads *In Progress or Review → Backlog or Todo (move back)*, its authorisation and severity as they stand;
    - the paragraph after the table reads "the move back" in place of "the move back from In Progress";
    - the label "Moving back from In Progress." reads *Moving back from In Progress or Review.*, and after its paragraph's first sentence it adds *A Task in Review whose change is given up takes the same move back, so that Review means a pull request open. The move changes the state alone, so the Task's pull request is closed unmerged first, by the command that closes one, and a move from Review is refused while a pull request of the Task is open. Its checks run first without writing, and name an open pull request as the condition the close will meet, so a refusal they foresee comes before anything is closed.*;
    - its sentence "A Task's branch and draft pull request stay as they are, for the next taker to continue or to replace" reads *The move itself leaves a Task's branch as it is, and a draft left by a move back from In Progress stays for the next taker to continue or to replace, save where the person has it closed and its branch deleted*;
    - the Rationale's "Why a move back, and why it is the user's" adds, after its first paragraph, *A Task in Review whose change is given up states something false while it stands there, so it takes the move back too, as [project-management:DEC-094-idle-changes-gate-new-work] point 1 already has an author send an idle ready pull request's Task back. A draft left open by a move back from In Progress invites no review and no merge, but a ready pull request invites both, so a Task leaves Review only once its pull request is closed. With its checks run first, a move refused after the close, for a cause that arose after them, is made once its cause is cleared, and no Task is left in a state no move leaves.*;
    - the Implications' "A move back from In Progress is refused, and writes nothing, where a condition of "Moving back from In Progress" does not hold or cannot be checked" reads *A move back is refused, and writes nothing, where a condition of "Moving back from In Progress or Review" does not hold or cannot be checked*. Its list of conditions adds *for a Task in Review, that its pull requests can be read and none of them is open or merged, its checks without writing naming an open one as the condition the close will meet rather than refusing on it*. Its citation of the README section "Moving an issue back from In Progress" reads *"Moving an issue back from In Progress or Review"*;
    - the Implications' open item on the board reads "a card dragged back from In Progress or Review" in place of "a card dragged back from In Progress".
  - **DEC-026,** a fact corrected and a pointer added: "`close-issue` and a future `close-pr` wrapper cover that path" reads *`close-issue` and `close-pr` cover that path (for a Task in Review, the move back that follows is [project-management:DEC-006-state-machine-and-cascade]'s, "Moving back from In Progress or Review")*, and its table row's "(handled by `close-issue` + future `close-pr`)" reads *(handled by `close-issue` and `close-pr`)*.
- **A Task of this capability's, citing this record,** with its changeset, makes:
  - the command that changes a state take the move back from Review as point 4 says, and the capability's README name its section *Moving an issue back from In Progress or Review*;
  - the build command name the change's base in its brief, and the commit a merge of the base takes in, and count a Task's build on a branch cut afresh after a step back as a first build (point 1, point 2);
  - the review command name the change's base in each reviewer's brief (point 1);
  - the pm skill run the step back in the worker's loop and the review step: the checks first, every act confirmed before any is made, none made on a refusal, then the acts in an order that leaves none half made where one fails, each only where its target exists (points 2 and 3); and, where software-engineering is installed, the worker's loop file and narrow Tasks for a departing entry as point 5 says.
- **Surface change:** the Task declares a `minor` changeset. **No migration:** no file a project owns changes.
