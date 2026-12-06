---
id: DEC-095
title: A judged block reads its document in the tree the change would land, and a clash of two blocking lines goes to the person
status: proposed
date: 2026-12-06
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a judged block judges a change against a document's blocking line. It reads that document as it would stand once the change lands: the change's head merged onto the base its verdict names. An edit the change makes to a document the project writes, such as its conventions, counts only once a person has accepted it in the change, so no change chooses for itself what blocks it, and the edit and the code resting on it still land in one pull request. Where a change can follow one blocking line only by breaking another, and nothing settles which holds, the builder asks the person, as a decision question, rather than contesting the block. A block that no answer can clear leaves the person a change built another way, or an override of that reviewer at the merge.

Say a project's conventions mark as blocking the line "a module's name says what it holds", and a pull request rewords it to add "save `util`, which holds the helpers the commands share", with a new helper in `util`. The reviewer reads the merge onto the base. Until a person accepts the reworded line in the pull request, it reads the line as the base holds it, so its judged block on the helper stands, naming the edit. Once the person accepts it, the next review reads it, and blocks no more.

## Context

A judged block is a `[block]` finding that judges a change against a line a document marks as blocking, where seeing the break takes a reading ([project-management:DEC-091-judged-blocks] point 1). DEC-091 point 1 judges it against the document as it stands at the change's base. The builder may contest it, saying why the change does not break the line, and the person who authorises the merge rules (DEC-091 points 2 and 3).

The documents a judged block reads are, for the most part, the pages of good practice and the project's conventions. [software-engineering:DEC-013-pages-by-kind-of-software] point 3 has software-engineering's builder and reviewers read those, for every block they raise, in the merge of the change's head onto its base, with an edit the change makes to a file the project writes counting only once a person accepts it in the change. Judged at the base while every other block is judged in that merge, a builder that followed an edit the person accepted would meet a judged block on the line the edit settles.

[software-engineering:DEC-013-pages-by-kind-of-software] point 6 also has two blocking lines that the order of its pages leaves equal go to the person, since the builder can follow only one. Under DEC-091 a builder answers a judged block by fixing it or contesting it, and the build command's decision questions name no such clash ([project-management:DEC-063-task-builder] point 6). project-management decides both for its own records. A record replaces only a record of its own id-space (the decisions README, "Statuses"), and a point is overturned in part the same way, as DEC-091 overturned DEC-028 and DEC-050.

## Decision

**A judged block judges the change against its document in the merge of the change's head onto the base its verdict names, an edit the change makes to a document the project writes counting only once a person accepts it in the change. Where a change can follow one blocking line only by breaking another, and nothing settles which holds, the builder's step is a decision question to the person, never a contest.**

### 1. The tree a judged block reads

- **The merge onto the base the verdict names.** A judged block judges the change against its document as it stands in the merge of the change's head onto the base its verdict names ([project-management:DEC-028-agent-as-approver-paths], "Stale-verdict handling"). That is the tree the change would land, as near as a review can read it.
- **An edit to a document the project writes counts once accepted.** A document the project writes is one the methodology's ownership predicates count as the project's (the lifecycle README, "The ownership predicates"), such as its conventions corpus or a page it lists of its own. An edit the change makes to one binds the change only once a person has accepted it in the change. Until then the reviewer reads the document as the base holds it, so the block the edit would lift stands, and the finding names the edit as waiting for the person's acceptance where the reviewer sees that it would lift it.
- **How it is accepted** is the document's owner's to say. For the pages and the conventions software-engineering's agents read, [software-engineering:DEC-013-pages-by-kind-of-software] point 3 says it. Where no record says, the person accepts it in the change's description. Authorising the merge accepts no edit.
- **A document the project receives,** such as a page a capability ships, is read as the merge holds it.
- **A remote reviewer** gets no brief, so whoever sets it up has it read its documents so, as they have it write the finding tags (DEC-028, "What a reviewer tags").
- **A conflict in the merge.** A reviewer that cannot build the merge withholds its approval, naming the conflict, as for a change it cannot read. The change takes in its base, as [project-management:DEC-064-base-merge-named] names that merge for a conflict.

### 2. A clash of two blocking lines is a decision question, never a contest

- **A clash.** A change meets a clash where it can follow one blocking line only by breaking another, and no line or entry of the documents its reviewers read settles which holds.
- **The builder asks.** It names the clash, both lines and the files, as a decision question to the person ([project-management:DEC-063-task-builder] point 6). It does not contest the block on the line it breaks: a contest says the change does not break the line (DEC-091 point 2), and here it does. A builder that holds its change breaks neither line contests the block as DEC-091 point 2 has it.
- **The answer is carried by the documents.** What the person's answer becomes, and how a reviewer of a later head reads it, is the documents' owner's to say. For the pages and the conventions software-engineering's agents read, [software-engineering:DEC-013-pages-by-kind-of-software] point 6 says it.
- **A block no answer clears.** Where the person's answer leaves a block standing that no document can lift, such as one on a break a reviewer's own definition holds, the person's ways out are a change built another way, or the override of that reviewer at the merge ([project-management:DEC-050-per-reviewer-override]), their own act, which binds that merge alone (DEC-050 point 3).

### 3. The fix round and the worker's loop carry both

- **A clash a builder names** goes to the person as a question, from whoever runs the fix round. A worker that builds in its own session asks the person itself. The change waits on the person, not on its builder.
- **A block waiting on an acceptance.** Where a block's finding names an edit waiting for a person's acceptance, and the change names the person's answer that edit writes, the change waits on the person's acceptance, and no fix round carries the block. Where the change names no such answer, a fix round carries it as any block, and the builder fixes its code.

## Rationale

**Why the merge onto the base the verdict names.** A change lands onto the base, so what judges it is the base's documents with the change's own edits. Judged at the head alone, a convention the base tightened after the branch was cut would go unread. Judged at the base alone, an edit the person accepted would bind only the changes after it, so the edit and the code resting on it would land in two pull requests where one does. The merge gives one tree, the one software-engineering's agents read, so an objective block and a judged block on one change read the same documents. For a merge on a standing authorisation, [pkit:COR-072] point 5 judges the change by the state it lands onto. The merge differs from that state only by the change's own edits, and an edit to a document the project writes binds only once a person accepts it. The base moves on after the review, so the verdict reads the merge as the base it names held it, and the merging component's records bound the tip a change lands onto (COR-072 point 13).

**Why an edit counts only once accepted.** A blocking line binds because the document's owner chose it (DEC-091, "Why never the reviewer's own definition"). An edit no person accepted is its author's choice, so letting it bind would let a change choose what blocks it. The person's acceptance is an act within the change, so it costs no second pull request. Read as not made until then, an unaccepted edit errs toward the block. A document the project receives is written where it is kept and reaches the project by a version it chose, and COR-072's floor holds every change to what a project receives, and to the conventions its reviewers judge by, for a person at the merge at every level (point 7).

**Why a clash is a question, not a contest.** A ruling settles one finding on one line. Upheld or not, the fix that follows one line breaks the other, whose block is a new finding, so the clash would come back for a second ruling. A decision question says which line holds, so it settles the pair.

**Why the override is the way out of a block no answer clears.** An answer can only change what a document says. A reviewer that blocks on its own definition, such as on a security defect, is not moved by any document, and only the person may judge it wrong for this change. The per-reviewer override is that judgement, given at the merge and audited.

### Alternatives considered

- **DEC-091 point 1 refined in place by software-engineering's record, to read at the head any document a record has its readers read there.** Rejected: it decides otherwise than DEC-091, and project-management's rule would change with any record of any component that said so.
- **The head alone.** Rejected: a convention the base tightened after the branch was cut would not be read.
- **The base, as DEC-091 had it.** Not taken: an accepted edit and the code resting on it would land in two pull requests, and a judged block would read a tree the change's other blocks do not.
- **An unaccepted edit binding, with the reviewer reporting each edit the change's code relies on as a `[person]` finding.** Rejected: a `[person]` finding cites an accepted rule (DEC-028, "Finding tags"), and whether code relies on an edit is a judgement of what would block without it, which passes unseen where the reviewer misses it.
- **A clash contested as a judged block.** Rejected: a ruling settles one finding, and the clash returns on the other line (Rationale).

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record, their words shown first ([pkit:COR-066] point 5):
  - **[project-management:DEC-091-judged-blocks]** takes a *Partially superseded by DEC-095* line: a judged block reads its document in the merge of the change's head onto the base its verdict names, an edit the change makes to a document the project writes counting once a person accepts it in the change. It names as overturned point 1's "A judged block judges the change against the document as it stands at the change's base". Point 1 stays as it stood.
  - **DEC-091 point 2,** a refinement: a bullet, "A clash is no contest", saying that a builder whose change can follow one blocking line only by breaking another names the clash as a decision question, and contests neither block on that ground, with a pointer `(refinement per [project-management:DEC-095-judged-blocks-landing-tree])`.
  - **[project-management:DEC-063-task-builder] point 6,** a refinement: its decision row adds "a clash of two blocking lines", with the same pointer. The build contract's version stays (point 2), since a builder that never names a clash builds as before.
- **Not edited:** DEC-028 and its finding tags stand. A `[person]` finding still cites an accepted rule.
- **The pm skill,** in this change once this record is accepted: the fix-round rule of `transition-state`'s review step, and the step of `work-loop` for a verdict that asks for changes, bring a builder's named clash to the person as point 3 says, and leave to the person a block waiting on the acceptance of an edit that writes a person's answer.
- **A Task under project-kit#3628,** citing this record and declaring its changeset: `review-pr`'s brief and this capability's README, "Findings a person judges", say that a judged block reads the merge onto the base the verdict names, reads an edit no person accepted as not made, and withholds approval on a conflict.
- **[software-engineering:DEC-013-pages-by-kind-of-software] and [ADR-114](../../../../tech-docs/architecture/decisions/ADR-114-pages-by-kind-reach-agents.md)** are accepted with this record, and nothing rests on any of the three until all are.
- **No migration:** no file a project owns changes.
