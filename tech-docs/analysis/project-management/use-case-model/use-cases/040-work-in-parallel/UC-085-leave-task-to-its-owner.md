---
id: UC-085
title: Never work on a Task another agent already works on
status: active
actor: ACT-worker-agent
other-actors:
  - core:ACT-developer
requirements:
  - REQ-061
  - REQ-040
  - REQ-041
after:
  - [UC-083, UC-060, UC-063]
shortfalls:
  - at: "3b"
    issue: "#521"
    record: project-management:DEC-035#4
  - at: "3c"
    issue: "#2136"
    record: project-management:DEC-059#9
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/project-management/scripts/start-work.py
        - .pkit/capabilities/project-management/scripts/handoff-issue.py
        - .pkit/capabilities/project-management/scripts/_lib/instance_ownership.py
        - .pkit/capabilities/project-management/scripts/_lib/instance_claims.py
        - .pkit/capabilities/project-management/scripts/done-work.py
        - .pkit/capabilities/project-management/scripts/edit-issue.py
        - .pkit/capabilities/project-management/scripts/move-issue.py
        - .pkit/capabilities/project-management/scripts/_lib/wait_gates.py
      record:
        - project-management:DEC-035
        - project-management:DEC-035#3
        - project-management:DEC-035#4
        - project-management:DEC-035#6
        - project-management:DEC-035#8
        - project-management:DEC-093#1
        - project-management:DEC-043#3
        - project-management:DEC-059
        - project-management:DEC-059#6
        - project-management:DEC-059#9
        - project-management:DEC-085#8
        - project-management:DEC-014
        - project-management:DEC-026
        - project-management:DEC-021
        - project-management:DEC-012
        - COR-017
        - COR-021
        - COR-009
        - ADR-061#3
        - PRJ-002#D1
        - PRJ-002#D2
        - COR-050#3
        - COR-050#6
        - COR-050#9
        - COR-051#4
        - COR-066#1
        - COR-066#2
        - ADR-041
      artefact:
        - ACT-worker-agent
        - REQ-061
        - REQ-040
        - REQ-041
---

# UC-085 — Never work on a Task another agent already works on

**Goal:** Never work on a Task that another agent already works on.

**Other actors:** **Developer** (`core:ACT-developer`): only a person makes a [bypass](../../../glossary.md#term-bypass--bypass), with a reason that an [audit comment](../../../glossary.md#term-audit-comment--audit-comment) records before the start ([DEC-014](../../../../../../.pkit/capabilities/project-management/decisions/DEC-014-validation-severity-model.md)).

**Preconditions:** **From [UC-083](UC-083-plan-across-scopes.md), [UC-060](../020-file-and-move/UC-060-file-task.md) or [UC-063](../010-plan/UC-063-plan-intent.md):** The [Task](../../../glossary.md#term-task--task) is filed, with its [workstream](../../../glossary.md#term-workstream--workstream) ([DEC-012](../../../../../../.pkit/capabilities/project-management/decisions/DEC-012-classification-axes.md)).

**Assumptions:**

- The [project](../../../../core/glossary.md#term-project--project) has project-management installed, and the CLI registers `pkit pm` and the commands of `pkit pm` ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md) and [COR-021](../../../../../../.pkit/decisions/core/COR-021-capability-command-dispatch.md)).

**Trigger:** The worker starts a [Task](../../../glossary.md#term-task--task) that another [instance](../../../glossary.md#term-instance--instance) owns, or that another instance starts at the same instant.

**Main path:**

1. The worker starts a [Task](../../../glossary.md#term-task--task): `pkit pm start-work <N>`.
2. Before changing anything, the [system](../../../../core/glossary.md#term-system--system) reads the Task's [owner](../../../glossary.md#term-owner--owner) ([DEC-035 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#6-the-clash-guard-catches-and-resolves-it-does-not-lock)). With a [topology](../../../glossary.md#term-topology--topology), the system first confirms on the [seat](../../../glossary.md#term-seat--seat)'s [state issue](../../../glossary.md#term-state-issue--state-issue) that the worker's [clone](../../../glossary.md#term-clone--clone) still holds the seat ([DEC-059 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology)).
3. Another [instance](../../../glossary.md#term-instance--instance) owns the Task. The system refuses the start, names that instance, and writes nothing (DEC-035 point 6).
4. The worker leaves the Task to the Task's owner, and takes another Task, as `UC-084` describes.

**Variants:**

- **1a.** The worker acts on the [Task](../../../glossary.md#term-task--task) with another ordinary command: `edit-issue` or `move-issue`. Or the worker runs `done-work`, which posts a [bypass](../../../glossary.md#term-bypass--bypass)'s [audit comment](../../../glossary.md#term-audit-comment--audit-comment), or moves the Task to Review ahead of the merge. The [system](../../../../core/glossary.md#term-system--system) refuses as at step 3 ([DEC-035 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#6-the-clash-guard-catches-and-resolves-it-does-not-lock)).
- **1b.** The [checks of waits](../../../glossary.md#term-checks-of-waits--checks-of-waits) are on, and the Task is in Backlog. A [wait](../../../glossary.md#term-wait--wait) of its own or of an ancestor's is open, or the Task declares none. `start-work` refuses before it reads the Task's [owner](../../../glossary.md#term-owner--owner), and writes nothing. It names each wait that holds the Task, as `UC-061` variant 6n describes ([DEC-085 point 8](../../../../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#8-the-lifecycles-gates-read-the-waits)), and the worker takes another Task.
- **1c.** A person lands the Task's [pull request](../../../../core/glossary.md#term-pull-request--pull-request) from the worker's [clone](../../../glossary.md#term-clone--clone), with `land-work`, or with `done-work` and no bypass. The system refuses neither the landing nor the merge and the moves after it, since the person's [authorisation](../../../glossary.md#term-authorisation--authorisation) decides the merge. After the merge, it posts one comment on the Task, as `UC-062` variant 1c describes. The comment names the Task's [owner](../../../glossary.md#term-owner--owner), and the [seat](../../../glossary.md#term-seat--seat) the clone holds, or that it holds none ([DEC-093 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-093-landing-anywhere-without-ci.md#1-the-landing-and-the-merge-are-outside-the-ownership-guard)).
- **2a.** No [instance](../../../glossary.md#term-instance--instance) owns the Task, and another instance starts the Task at the same instant. Each instance writes itself as the Task's owner, reads the Task again and finds two owners. The higher-numbered instance gives the Task up and says so, and the lower-numbered instance keeps the Task ([DEC-035 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#6-the-clash-guard-catches-and-resolves-it-does-not-lock)).
- **2b.** The Task is assigned to another person's account. `start-work` refuses, points to `handoff-issue`, and changes nothing (`start-work.py`).
- **3a.** The developer decides that the worker takes the Task all the same, and makes a [bypass](../../../glossary.md#term-bypass--bypass) with a reason. The worker passes that reason with the worker's start, and an [audit comment](../../../glossary.md#term-audit-comment--audit-comment) records the reason before the start ([DEC-035 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#6-the-clash-guard-catches-and-resolves-it-does-not-lock) and [DEC-014](../../../../../../.pkit/capabilities/project-management/decisions/DEC-014-validation-severity-model.md)).
- **3b.** The owner's agent no longer works on the Task, such as an agent whose [scope](../../../glossary.md#term-scope--scope) changed. The worker takes the Task over: `pkit pm handoff-issue <N> --to-instance self --reason "<R>"`. The worker's instance becomes the owner, and the assignee stays ([DEC-035 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#4-ownership-releases-when-the-work-ends-or-stops-and-transfers-on-reclaim)).

> [!WARNING]
> **Not built yet:** `handoff-issue` hands an [issue](../../../glossary.md#term-issue--issue) from one person to another only. DEC-035 point 4 decides the hand-over between instances, and #521 tracks it.

- **3c.** The owner's [ownership](../../../glossary.md#term-ownership--ownership) no longer counts, since the ownership lapsed or the owner's [seat](../../../glossary.md#term-seat--seat) was released. The system does not refuse, and the worker takes the Task over, as `UC-084` variant 2b describes ([DEC-059 point 9](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#9-a-tasks-claim-is-released-renewed-lapses-and-is-checked-again) and [DEC-035 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#6-the-clash-guard-catches-and-resolves-it-does-not-lock)).

> [!WARNING]
> **Not built yet:** no ownership lapses. DEC-059 point 9 decides that an ownership that lapsed is no ownership, and #2136 tracks it.

**Postconditions:** The [Task](../../../glossary.md#term-task--task) has one [owner](../../../glossary.md#term-owner--owner). The worker works on no Task that the worker's [instance](../../../glossary.md#term-instance--instance) does not own. A person's [bypass](../../../glossary.md#term-bypass--bypass), or a person's landing of the Task's pull request (1c), is the exception.

**Minimal guarantees:**

- A start the [system](../../../../core/glossary.md#term-system--system) refuses writes nothing (`start-work.py`).
- Two [instances](../../../glossary.md#term-instance--instance) that take one [Task](../../../glossary.md#term-task--task) at the same instant end with one [owner](../../../glossary.md#term-owner--owner) ([DEC-035 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#6-the-clash-guard-catches-and-resolves-it-does-not-lock)).
- A refusal never moves the Task in the [issue lifecycle](../../../glossary.md#term-issue-lifecycle--issue-lifecycle), since the owner is no input to a move ([DEC-035 point 8](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#8-the-instance-marker-is-a-pm-domain-side-effect-never-engine-state)).

## Open for the design

What the worker needs here that no accepted record decides yet:

- **Instances of two people** that take one [Task](../../../glossary.md#term-task--task) at the same instant. [project-management DEC-035](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md) leaves the tie-break between people for later. A [topology](../../../glossary.md#term-topology--topology) numbers its [seats](../../../glossary.md#term-seat--seat) across the whole [project](../../../../core/glossary.md#term-project--project) ([DEC-059 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology)), and no record says whether the lower number then wins between people.
- **Agents with GitHub accounts of their own.** Today every agent acts under its person's account, so only the [instances](../../../glossary.md#term-instance--instance) tell the agents apart. [DEC-059](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md) names accounts for agents for later, as [EPIC](../../../glossary.md#term-epic--epic) #1673 does, and no [issue](../../../glossary.md#term-issue--issue) tracks accounts for agents.
