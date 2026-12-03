---
id: DEC-091
title: A reviewer may block on a judgement it names, and the builder may take it to the person
status: proposed
date: 2026-12-03
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a reviewer may block a change on a line that the document it judges by marks as blocking, even where seeing the break takes a judgement, as long as the finding names what it sees. The builder gets the finding in a fix round, as it gets any block, and no person is asked. A builder that disagrees says why in its hand-off, and the finding then goes to the person who authorises the merge, who decides.

Say a reviewer judges by a page whose blocking line reads "a function does one job", and a change adds a CSV export to a function that already loads orders and prints reports. The reviewer blocks, naming the export as the function's third job. The builder either moves the export into a function of its own, or answers that the export is part of printing reports. In the second case the person decides: they uphold the block, and the next fix round moves the export, or they side with the builder and override that reviewer at the merge.

## Context

Each finding in a verdict carries one of three tags ([project-management:DEC-028-agent-as-approver-paths], "Finding tags"). A `[block]` finding names an objective failure the change owns, one the reviewer's remit settles with no reading left to choose. A `[person]` finding cites an accepted rule and goes to the person who authorises the merge. Every other finding is `[advisory]`: it rides an approval, and no step brings it to anyone.

A reviewer may judge by a document that marks some of its lines as blocking, such as a page of good practice ([software-engineering:DEC-007-page-of-good-practice] point 1). Some such lines take a reading to judge, such as whether a function does one job. Under DEC-028 a finding on one is `[advisory]`, since it is no objective failure, and it cannot be `[person]`, since the page is no rule set. Yet the faults such lines exist for are built up one diff at a time, each diff reviewed with its structure advisory (project-kit#2658). The person deciding this record chose that such a finding blocks, and that the builder may contest it.

## Decision

**A `[block]` finding may rest on a judgement, where it judges a line that the document its reviewer judges by marks as blocking and names on the diff what it sees break the line; a fix round carries it to the builder with no person asked, and a builder that contests it with its reason sends it to the person who authorises the merge, who decides.**

### 1. A judged block

- **What it is.** A *judged block* is a `[block]` finding that judges a change against a line a document marks as blocking, where seeing the line's break takes a reading. It names on the diff what it sees break the line, such as the second job a function takes on.
- **A finding that names nothing** on such a line is `[advisory]`.
- **Only on a line the reviewer's instructions have it judge,** as a reviewer cites a rule only when its instructions have it judge that rule (DEC-028, "What a reviewer tags"). The tag widens no remit.
- **Otherwise a block like any other.** It names what the change owns, by its reviewer's own discipline, and it withholds the approval. The verdict line alone decides the gate.

### 2. A fix round carries it, and the builder may contest it

- **No person is asked.** A fix round carries a judged block to the builder, word for word, as it carries any `[block]` finding.
- **The builder fixes it, or contests it.** It contests it in its hand-off, among what it left undone ([project-management:DEC-063-task-builder] point 5), with its reason: why what the finding names does not break the line.
- **Only a judged block is contested.** A builder fixes every other `[block]` finding, as before.

### 3. A contested judged block goes to the person

- **Shown as a `[person]` finding is.** Whoever runs the fix round shows the person who authorises the merge the finding whole, with the builder's reason. The change does not merge until the person decides. The finding keeps its `[block]` tag in the verdict.
- **Upheld:** the next fix round carries it with the person's word, and the builder fixes it. It does not contest that finding again.
- **Sided with the builder:** the person overrides that reviewer at the merge, with their reason ([project-management:DEC-050-per-reviewer-override]). They do so only once the reviewer's verdict at the head holds no `[block]` finding but those they sided with. A finding they sided with, named again at a later head, goes to no fix round.

## Rationale

**Why a judgement may block.** An `[advisory]` finding reaches no one (DEC-028, "Why three finding tags"), so a fault built up one diff at a time passes every review that sees it. A line the document's owner marks as blocking is that owner's choice of what holds up a change, as an accepted rule is.

**Why the finding must name what it sees.** DEC-028 blocks only on objective failures so that a veto on taste does not train the override reflex. A finding that names what it sees can be answered: the builder can say why the named thing does not break the line, and the person can check both. A finding that names nothing gives neither anything to answer, so it stays advisory.

**Why the builder first, with no person asked.** Most such findings are right and cheap to fix, and a fix round costs less than a person's attention. Sending every one to the person would make each structural finding a question at the merge.

**Why a contest goes to the person.** The reviewer and the builder then disagree on a reading, and neither can settle it. The person who authorises the merge is placed to judge it, as for a `[person]` finding. Siding with the builder takes the person's own override, with its reason on record, so no builder clears a block alone.

**Why the tag stays `[block]`.** The verdict line alone decides the gate, and a reviewer's finding does not change because the builder disagrees with it. The person's decision is what changes the outcome, and DEC-050's override already records it.

### Alternatives considered

- **Such findings as `[person]`, never blocking.** Rejected by the person deciding this record: every structural finding would wait for the person at the merge, and none would reach the builder in a fix round.
- **A judged block with no contest.** Rejected: a reviewer's reading would bind the change, with only an override to appeal to, the reflex DEC-028 exists to avoid.
- **A `[person]` finding citing a page's line as its rule.** Rejected: a page is no rule set, and its lines bind no artefact (COR-051 point 1).

## Implications

- **Edits to [project-management:DEC-028-agent-as-approver-paths],** each a refinement, made in this change once a person accepts this record, their words shown first (COR-066 point 5):
  - **"Finding tags", the `[block]` bullet:** a `[block]` finding is also a judged block, named on the diff, which its builder may contest to the person.
  - **"Finding tags", "What a reviewer tags":** a reviewer writes a judged block only on a line its own instructions have it judge.
  - **The sub-decisions index, its "Finding tags" row:** `[block]` takes the judged block and its contest.
  - **"Why three finding tags":** a judgement it names on a line marked blocking is the one judgement a `[block]` carries, and its builder may take it to the person.
- **The pm skill,** in this change once this record is accepted: the fix-round rule of `transition-state`'s review step, and the fix round of `work-loop`, carry a judged block like any block, and take a contested one to the person, with the builder's reason.
- **A Task the coordinator files under project-kit#3628,** citing this record: `review-pr`'s brief and this capability's README, "Findings a person judges", name the judged block and its contest. It declares its changeset.
- **No command changes.** The landing command reads the tags as before, the contest travels in the builder's hand-off, and the person's side is DEC-050's override.
- **No migration:** no file a project owns changes.
