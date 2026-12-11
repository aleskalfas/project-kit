---
id: DEC-098
title: A change's base is the merge base of its head and its base branch, and the briefs name it
status: accepted
date: 2026-12-06
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** this record decides which commit a change's *base* is. It is the merge base of the change's head and its base branch: the newest commit of the base branch that the change holds. The builder's brief and each reviewer's brief name it, so the builder and every reviewer read one commit, whatever the tip of the base branch is in their clone. The verdict's marker keeps the base branch's head, which it needs to tell a retargeted or rewritten base.

Say a builder starts a Task's change from the default branch at commit A, and two other changes land before the review starts, so the tip is now C. The change's base is still A, since the change holds A and not C. The review command names A in each reviewer's brief, and every reviewer reads the documents it judges as they stand at A. Once the change takes in C, its head is new and its base is C.

## Context

No record says which commit a change's base is. A judged block is judged against its document "as it stands at the change's base" ([project-management:DEC-091-judged-blocks] point 1). The verdict's marker stamps the head of the base branch that the review command read ([project-management:DEC-028-agent-as-approver-paths], "Stale-verdict handling"), and that head moves between a build and its review, and differs from clone to clone. Where software-engineering is installed, its agents read the conventions corpus and the pages of good practice at the change's base too ([software-engineering:DEC-013-pages-by-kind-of-software] point 4).

## Decision

**A change's base is the merge base of its head and its base branch. The build's and the review's briefs name it, and the verdict's marker keeps the base branch's head.**

### 1. A change's base is its merge base, and the briefs name it

- **The change's base** is the merge base of the change's head and its base branch: the newest commit of the base branch that the head holds. It is one commit for each head, read from any copy of the base branch that holds what the head took in. It moves when the change takes in a later commit of its base branch, which makes a new head, and when its pull request is retargeted or its base branch rewritten.
- **The briefs name it.** The build command's brief names it beside the commit the build starts from, and the review command's brief names it beside the head each reviewer reviews. A build that takes in a later commit of its base branch names the commit it takes in, which is the change's base once merged.
- **The verdict's marker keeps the base branch's head.** It keeps the head of the base branch the review command read, by which a verdict finds its base retargeted or rewritten (DEC-028, "The base it was reviewed against"). The change's base is the merge base of that head and the reviewed head.
- **A verdict that stands across a clean merge of the base** was judged at the earlier base (DEC-028, "Stale-verdict handling").

## Rationale

**Why the merge base.** The tip of the base branch moves between a build and its review and differs from clone to clone, so a builder and a reviewer could judge one change against two documents. The merge base is one commit for each head. Judged there, a change cannot edit the document that judges it in the diff that breaks it, the edit DEC-091 point 1 keeps out. Named in the briefs, it reaches a reader whose clone holds an older tip.

**Why the marker keeps the base branch's head.** A verdict is stale once its reviewed base is no ancestor of the base branch's head (DEC-028). That test needs the tip the review command read, not the merge base, so the two are named apart.

### Alternatives considered

- **The tip of the base branch as the change's base.** Rejected: it moves between the build and the review, and differs from clone to clone.
- **Each agent working out the merge base from its own clone.** Not taken: a clone whose copy of the base branch is older could find an older commit, and a reader given only the head could not tell which copy to read. Named in the brief, it is one commit for every reader.

## Implications

- **What accepting this record authorises:** its point; the edits to accepted records named below; and the Task below.
- **Accepted together.** [project-management:DEC-097-step-back] and [project-management:DEC-099-stuck-tasks] rest on point 1 here, and so do [software-engineering:DEC-013-pages-by-kind-of-software] point 4 and [pkit:ADR-116]. [project-management:DEC-100-escalation-label-name], which names the label DEC-099 has mirror open escalations, and [software-engineering:DEC-014-design-round-limit], which bounds the design rounds once DEC-099 drops the limit on a Task's questions, are accepted with them. This record rests on nothing in the other six, and its build is a Task of its own. A person accepts the seven in one change, their words shown together, and nothing rests on any of them until all seven are accepted.
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown to that person first (COR-066 point 5). Each changes what its record decides, so it is a decision of its own, which accepting this record accepts, and it carries the pointer *(refinement per [project-management:DEC-098-change-base] point 1)*:
  - **DEC-091 point 1,** completed by defining the term it uses: its bullet "The document as it stands at the base" reads, after "the change's base", *, the merge base of the change's head and its base branch*.
  - **DEC-028,** completed: in "The verdict names the head it reviewed and the base it reviewed it against", after the sentence that ends with the verdict marker's form, it adds *It names beside the head, in the brief, the change's base, the merge base of that head and the base branch's head it read; the marker keeps that base branch's head.* Its Implications' item on `review-pr`'s brief ends with *It names the change's base beside the head.*
  - **[project-management:DEC-063-task-builder] point 3,** completed: "What it holds" ends *its branch, the commit the build starts from and the change's base*. "What a later build adds" adds, before its clause on a merge of the base on a clash, *for every merge of the base, a merge on a clash of changes among them ([project-management:DEC-090-clashes-caught-before-review]), the commit of the base branch it takes in, which is the change's base once merged;*. A field added to the brief breaks no builder that conforms, so the builder point's version stays (DEC-063 point 2).
- **A Task of this capability's, citing this record,** with its changeset, makes the build command name in its brief the change's base and the commit a merge of the base takes in, and the review command name the change's base in each reviewer's brief, where its reviewers that judge a block read the document, as DEC-091 point 1 already has them. It posts no record the tracker reads back, so it waits on nothing the other six records add.
- **Order of the Tasks.** software-engineering's mechanism Task waits on this Task, since its agents take the change's base from these briefs ([software-engineering:DEC-013-pages-by-kind-of-software], Implications).
- **Surface change:** this Task declares a `minor` changeset. **No migration:** no file a project owns changes.
