---
id: UC-084
title: Take my next ready Task, and build it up to its merge
status: active
actor: ACT-worker-agent
other-actors:
  - core:ACT-ai-agent
  - core:ACT-operator
requirements:
  - REQ-061
  - REQ-040
  - REQ-041
after:
  - [UC-092]
  - [UC-083, UC-060, UC-063]
shortfalls:
  - at: 7
    issue: "#2287"
    record: project-management:DEC-063#1
  - at: "3a"
    issue: "#2136"
    record: project-management:DEC-045#5
  - at: "9a"
    issue: "#2136"
    record: project-management:DEC-059#9
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/project-management/scripts/next-task.py
        - .pkit/capabilities/project-management/scripts/_lib/task_pool.py
        - .pkit/capabilities/project-management/scripts/_lib/nearness.py
        - .pkit/capabilities/project-management/scripts/_lib/pools.py
        - .pkit/capabilities/project-management/scripts/_lib/board_answer.py
        - .pkit/capabilities/project-management/scripts/_lib/board_status.py
        - .pkit/capabilities/project-management/scripts/start-work.py
        - .pkit/capabilities/project-management/scripts/review-work.py
        - .pkit/capabilities/project-management/scripts/handoff-issue.py
        - .pkit/capabilities/project-management/scripts/list-issues.py
        - .pkit/capabilities/project-management/scripts/comment-issue.py
        - .pkit/capabilities/project-management/scripts/_lib/instance_ownership.py
        - .pkit/capabilities/project-management/scripts/_lib/instance_claims.py
        - .pkit/capabilities/project-management/scripts/_lib/wait_gates.py
        - .pkit/capabilities/project-management/scripts/_lib/idle_gate.py
        - .pkit/capabilities/project-management/scripts/_lib/idle_changes.py
        - .pkit/capabilities/project-management/scripts/_lib/instance_handoff.py
        - .pkit/capabilities/project-management/scripts/_lib/signed_listing.py
        - .pkit/capabilities/project-management/scripts/renew-claim.py
        - .pkit/capabilities/project-management/skills/pm/work-loop.md
        - .pkit/capabilities/project-management/scripts/_lib/claim_renewal.py
        - .pkit/capabilities/project-management/scripts/_lib/claim_lapse.py
        - .pkit/capabilities/project-management/scripts/_lib/claim_check.py
        - .pkit/capabilities/project-management/scripts/_lib/issue_list.py
      record:
        - project-management:DEC-026
        - project-management:DEC-021
        - project-management:DEC-029
        - project-management:DEC-005
        - project-management:DEC-012
        - project-management:DEC-025
        - project-management:DEC-035#3
        - project-management:DEC-035#4
        - project-management:DEC-035#6
        - project-management:DEC-035#7
        - project-management:DEC-035#8
        - project-management:DEC-045#5
        - project-management:DEC-059
        - project-management:DEC-059#4
        - project-management:DEC-059#7
        - project-management:DEC-059#8
        - project-management:DEC-059#9
        - project-management:DEC-061#5
        - project-management:DEC-061#8
        - project-management:DEC-061#9
        - project-management:DEC-062#5
        - project-management:DEC-051#6
        - project-management:DEC-086#2
        - project-management:DEC-086#4
        - project-management:DEC-086#5
        - project-management:DEC-086#7
        - COR-013
        - COR-017
        - COR-021
        - COR-039
        - ADR-034#1
        - COR-028
        - PRJ-004
        - ADR-063
        - project-management:DEC-063#1
        - project-management:DEC-063#4
        - ADR-072
        - ADR-073
        - COR-024
        - COR-044#2
        - COR-047
        - COR-057#5
        - COR-068
        - ADR-041#1
        - ADR-074#6
        - project-management:DEC-085#8
        - project-management:DEC-085#11
        - project-management:DEC-082#2
        - project-management:DEC-082#5
        - project-management:DEC-094#1
        - project-management:DEC-094#2
      artefact:
        - ACT-worker-agent
        - REQ-061
        - REQ-040
        - REQ-041
---

# UC-084 — Take my next ready Task, and build it up to its merge

**Goal:** Take my next ready Task, one that no other agent works on, and build it up to its merge.

**Other actors:**

- **AI agent** (`core:ACT-ai-agent`): the [builder agent](../../../glossary.md#term-builder-agent--builder-agent) the build command starts for the [Task](../../../glossary.md#term-task--task), which leaves each write to GitHub to the worker ([DEC-063 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md#4-the-builder-runs-in-a-sandboxed-clone-of-its-own-under-rules-that-leave-the-seats-writes-to-the-seat)).
- **Operator** (`core:ACT-operator`): makes each choice a Task meets that only a person can make, once the worker tells the operator of it ([DEC-082 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-082-pace-of-subagents.md#5-a-new-task-is-the-next-that-nothing-blocks-nearest-the-work-just-done)). The operator is also asked before a command changes a repository other than the session's own, so no such write happens silently ([core:REQ-012](../../../../core/requirements/functional/REQ-012-ask-before-another-repository.md)).

**Preconditions:**

- **From [UC-092](UC-092-take-seat.md):** The worker's [clone](../../../glossary.md#term-clone--clone) holds a worker agent's [seat](../../../glossary.md#term-seat--seat), and the worker acts as that seat's agent (DEC-059 points [4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#4-a-clone-takes-a-seat-by-its-name-or-the-first-free-seat) and [8](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#8-the-agent-a-seat-names-runs-the-seats-role-through-the-pm-skill)).
- **From [UC-083](UC-083-plan-across-scopes.md), [UC-060](../020-file-and-move/UC-060-file-task.md) or [UC-063](../010-plan/UC-063-plan-intent.md):** Tasks are filed, each with its [workstream](../../../glossary.md#term-workstream--workstream) ([DEC-012](../../../../../../.pkit/capabilities/project-management/decisions/DEC-012-classification-axes.md)).

**Assumptions:**

- The [project](../../../../core/glossary.md#term-project--project) has project-management installed, and the CLI registers `pkit pm` and the commands of `pkit pm` ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md) and [COR-021](../../../../../../.pkit/decisions/core/COR-021-capability-command-dispatch.md)).
- The [harness](../../../../core/glossary.md#term-harness--harness) hosts the worker's session in the worker's own [clone](../../../glossary.md#term-clone--clone) ([COR-047](../../../../../../.pkit/decisions/core/COR-047-harness-requirement-declaration.md) and [DEC-059 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#4-a-clone-takes-a-seat-by-its-name-or-the-first-free-seat)).

**Trigger:** All of these hold:

- The worker builds no other [Task](../../../glossary.md#term-task--task) in its session.
- No work of the worker's own needs mending.
- Tasks wait to be built.

The worker's other Tasks may still be in their checks, in review or with a person ([DEC-082 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-082-pace-of-subagents.md#2-every-subagent-takes-a-slot-whatever-starts-it)).

**Main path:**

1. The worker lists the open issues with `pkit pm list-issues`. Among them it reads the Tasks in Backlog and In Progress, each [Task](../../../glossary.md#term-task--task) signed with the Task's [owner](../../../glossary.md#term-owner--owner) ([DEC-035 point 7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#7-listings-show-every-issue-signed-by-owner)). The owner is the worker's own [instance](../../../glossary.md#term-instance--instance), another instance, or none.

2. The worker asks for the next Task to build: `pkit pm next-task`. Of the Tasks in Backlog with no owner, the [system](../../../../core/glossary.md#term-system--system) keeps those whose `## Dependencies` section names no [issue](../../../glossary.md#term-issue--issue) still open. These Tasks are ready, as are the Tasks In Progress of variant 2b. Where the [topology](../../../glossary.md#term-topology--topology) declares no [pools](../../../glossary.md#term-pool--pool), every [seat](../../../glossary.md#term-seat--seat) shares the [ready Tasks](../../../glossary.md#term-ready-task--ready-task) ([DEC-059 point 7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#7-work-reaches-agents-through-one-shared-pool) and [DEC-005](../../../../../../.pkit/capabilities/project-management/decisions/DEC-005-linking-and-containment.md)).
3. Where the worker's seat gives the worker a [scope](../../../glossary.md#term-scope--scope), the system keeps the Tasks that fall in the scope. The system chooses the highest in priority among the Tasks in Backlog that the worker's instance owns and whose dependencies name no open issue. Where there is none, the system chooses the highest in priority among the ready Tasks (DEC-059 point 7 and [DEC-012](../../../../../../.pkit/capabilities/project-management/decisions/DEC-012-classification-axes.md)).
4. The system starts the chosen Task through `pkit pm start-work <N>`. That command checks the move, cuts the Task's branch, assigns the worker's account and moves the Task to In Progress ([DEC-026](../../../../../../.pkit/capabilities/project-management/decisions/DEC-026-work-ownership-lifecycle.md)).
5. The system makes the worker's instance the Task's owner ([DEC-035 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#3-a-clone-claims-at-creation-for-the-whole-tree)). The [ownership](../../../glossary.md#term-ownership--ownership) names the worker's seat, the seat's number and the [clone key](../../../glossary.md#term-clone-key--clone-key) ([DEC-059 point 9](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#9-a-tasks-claim-is-released-renewed-lapses-and-is-checked-again)).
6. The system reads the Task again after writing, and finds the worker's instance the Task's only owner ([DEC-035 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#6-the-clash-guard-catches-and-resolves-it-does-not-lock)).

9. As the worker builds, the worker's work renews the ownership, each renewal by a separate comment. The worker renews the ownership before each push, and at least once within a part of the limit the topology sets (DEC-059 point 9). Before each push, the worker also checks that the worker's [clone](../../../glossary.md#term-clone--clone) still holds the seat, and that the ownership still counts.

7. The worker builds the Task on the Task's branch through the build command, which starts a [builder agent](../../../glossary.md#term-builder-agent--builder-agent) for the Task ([DEC-063 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md#1-the-build-command-is-the-only-way-a-workers-task-is-built)). The worker then checks the work and pushes it. The worker opens the Task's [pull request](../../../../core/glossary.md#term-pull-request--pull-request) with `pkit pm review-work <N>`, as `UC-061` step 7 describes (DEC-026).

> [!WARNING]
> **Not built yet:** no build command exists, so the worker builds the Task in its own session. DEC-063 point 1 decides the build command, and #2287 tracks it.

8. The worker lands the Task, as `UC-089` describes.

**Variants:**

- **1a.** The listing holds no [ready Task](../../../glossary.md#term-ready-task--ready-task). The worker starts nothing, and the use case ends.
- **2a.** A [Task](../../../glossary.md#term-task--task) in Backlog is owned by the [instance](../../../glossary.md#term-instance--instance) that filed the Task, such as a lead agent's instance no longer working on the Task. The worker takes the Task over: `pkit pm handoff-issue <N> --to-instance self --reason "<R>"`. The worker's instance becomes the [owner](../../../glossary.md#term-owner--owner), and the path goes on at step 3 ([DEC-035 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#4-ownership-releases-when-the-work-ends-or-stops-and-transfers-on-reclaim)).

- **2b.** A Task In Progress has an [ownership](../../../glossary.md#term-ownership--ownership) that no longer counts, since the ownership lapsed or the ownership's [seat](../../../glossary.md#term-seat--seat) was released ([DEC-059 point 9](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#9-a-tasks-claim-is-released-renewed-lapses-and-is-checked-again)). The Task is ready, and the worker takes the Task over and goes on from the Task's branch ([DEC-059 point 7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#7-work-reaches-agents-through-one-shared-pool) and [DEC-035 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#4-ownership-releases-when-the-work-ends-or-stops-and-transfers-on-reclaim)). A [project](../../../../core/glossary.md#term-project--project) may also mark each Task's owner on the Task, by a label or in the Task's description. There, the [system](../../../../core/glossary.md#term-system--system) also offers a Task marked for a held seat, once the Task has gone unchanged past the limit ([DEC-086 point 7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-086-owner-summary.md#7-what-the-pool-offers-and-how-a-stale-summary-ends)).
- **2c.** Where the [topology](../../../glossary.md#term-topology--topology) declares [pools](../../../glossary.md#term-pool--pool), the system reads the open [Milestones](../../../glossary.md#term-milestone--milestone) once. It keeps only the ready Tasks whose Milestone is an open Milestone of a pool the worker's seat serves. The worker's own Tasks are kept only where its pools hold them ([DEC-061 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#5-a-seat-that-builds-chooses-its-work-only-from-its-pools)). The seat's [scope](../../../glossary.md#term-scope--scope) then narrows what its pools hold, as step 3 describes.
- **2d.** The Milestones cannot be read, where the topology declares pools. The system starts nothing, never falls back to the whole Backlog, and the use case ends ([DEC-061 point 8](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#8-without-pools-the-shared-pool-stands-and-with-them-a-failure-takes-nothing)).
- **2e.** The worker's seat names no pool, or no ready Task is in its pools. The system starts nothing, and says why in terms of the seat's pools, such as a pool with no open Milestone ([DEC-061 point 8](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#8-without-pools-the-shared-pool-stands-and-with-them-a-failure-takes-nothing)). The use case ends.
- **2f.** The worker's code cannot read the topology in full. The system takes nothing, says what it did not understand, and the use case ends ([DEC-061 point 9](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#9-code-that-cannot-read-the-topology-in-full-uses-none-of-the-authority-it-grants)).
- **2g.** Where the project's [substrate map](../../../glossary.md#term-substrate-map--substrate-map) binds the state to the board, the system reads where each Task stands from its card's Status ([DEC-062 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-062-axes-chosen-in-the-map.md#5-where-the-map-puts-state-on-the-board-the-boards-status-is-the-source-of-an-open-issues-position)). It reads the listed issues' cards, where an archived card still places its Task ([ADR-074 point 6](../../../../../architecture/decisions/ADR-074-board-carried-state-read.md#6-a-command-reads-the-cards-of-the-issues-it-acts-on-and-others-only-to-find-a-sign-that-the-board-answered-or-where-it-acts-on-the-whole-board-to-learn-from-its-walk-where-its-own-repositorys-open-issues-stand-refinement-per-adr-096-and-project-managementdec-072)). It reads a fixed page of each repository's recent issues only as a sign `gh` reads the board (ADR-074 point 6). The system skips a Task its card does not place, such as one with no Status, and warns of the Task ([DEC-051 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-051-axis-carriage-activation.md#6-a-board-carried-state-is-read-from-the-boards-status-and-never-guessed)).
- **2h.** The board cannot be read, where the map binds the state to it. The system starts nothing, as where the Milestones cannot be read, and the use case ends ([DEC-051 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-051-axis-carriage-activation.md#6-a-board-carried-state-is-read-from-the-boards-status-and-never-guessed)).
- **2i.** The project turns the [checks of waits](../../../glossary.md#term-checks-of-waits--checks-of-waits) on with `waits_checks: true` on its [default branch](../../../../core/glossary.md#term-default-branch--default-branch). The system then reads no `## Dependencies` section, and keeps a Task only where no [wait](../../../glossary.md#term-wait--wait) of its own or of an ancestor's is open. The Task must also declare its waits, or that it waits for nothing (DEC-085 points [8](../../../../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#8-the-lifecycles-gates-read-the-waits) and [11](../../../../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#11-a-project-turns-the-checks-on-with-a-key)). Where the key cannot be read, the system keeps only the Tasks both readings keep, and warns of the key.
- **2j.** The worker's account has a [pull request](../../../../core/glossary.md#term-pull-request--pull-request) of its own with no work for the days the project sets, waiting on no person. Only one that closes a Task the worker's seat owns counts. The system takes no Task, lists each such pull request with how long it has been idle, and the use case ends ([DEC-094 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-094-idle-changes-gate-new-work.md#1-starting-a-task-checks-the-authors-idle-pull-requests)). The worker deals with each first, or asks the person for a [bypass](../../../glossary.md#term-bypass--bypass), posted on the Task it then starts ([DEC-094 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-094-idle-changes-gate-new-work.md#2-a-bypass-with-a-reason-opens-the-gate-for-a-while)).

- **3a.** The worker chooses a Task that only another seat may take. The system warns that the other seat is expected to take the Task, and goes on ([DEC-059 point 7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#7-work-reaches-agents-through-one-shared-pool) and [DEC-045 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-045-named-per-user-instances.md#5-ownership-derivation-feeds-the-pm-layer-guard-only-and-degrades-gracefully)). Where the topology declares pools, `start-work` warns of a Task outside the pools of the worker's seat ([DEC-061 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#5-a-seat-that-builds-chooses-its-work-only-from-its-pools)).

> [!WARNING]
> **Not built yet:** nothing reads which seat alone may take a Task by its scope, so nothing warns of such a Task. DEC-045 point 5 decides the warning, and #2136 tracks it.

- **3b.** The work of a Task `<N>` just freed the worker, which names it: `pkit pm next-task --after <N>`. The system then chooses by nearness to `<N>` first: a Task of its [Feature](../../../glossary.md#term-feature--feature), then of its [EPIC](../../../glossary.md#term-epic--epic), then of its Milestone, then any other. Among Tasks equally near, it chooses the highest in priority ([DEC-082 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-082-pace-of-subagents.md#5-a-new-task-is-the-next-that-nothing-blocks-nearest-the-work-just-done)).
- **4a.** The Task is assigned to another person's account. `start-work` refuses, points to `handoff-issue`, and changes nothing (`start-work.py`).
- **4b.** The map binds the state to the board, and the Task's card no longer places the Task, or the board cannot be read. `start-work` refuses, as `UC-061` variant 4c describes, and changes nothing ([DEC-051 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-051-axis-carriage-activation.md#6-a-board-carried-state-is-read-from-the-boards-status-and-never-guessed)).
- **5a.** Another instance owns the Task already, or takes the Task at the same instant. The path goes on as `UC-085` describes.
- **7a.** The Task meets a choice that only a person can make. The worker pushes what is built, and tells the operator of the question it puts on the Task. The Task keeps its owner, and the worker takes its next ready Task meanwhile ([DEC-082 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-082-pace-of-subagents.md#5-a-new-task-is-the-next-that-nothing-blocks-nearest-the-work-just-done)). Once the operator has chosen, the path rejoins at step 9.
- **9a.** The check before a push finds that the ownership lapsed, or passed to another [clone](../../../glossary.md#term-clone--clone). Where another seat's ownership of a lower number counts beside the worker's, the system first ends the worker's ownership ([DEC-086 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-086-owner-summary.md#5-a-take-keeps-its-claim-only-where-it-wins)). The worker parks the work on a separate branch, and writes nothing to the Task's branch or pull request. The worker says on the Task where the parked work lies ([DEC-059 point 9](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#9-a-tasks-claim-is-released-renewed-lapses-and-is-checked-again)).

> [!WARNING]
> **Not built yet:** no session parks its work. DEC-059 point 9 decides how a session parks the work, and #2136 tracks it.

**Postconditions:** The worker's [instance](../../../glossary.md#term-instance--instance) owns the [Task](../../../glossary.md#term-task--task), which is in Review, as step 7 leaves it. The Task's [pull request](../../../../core/glossary.md#term-pull-request--pull-request) is open on the Task's own branch, which the worker's [clone](../../../glossary.md#term-clone--clone) holds.

**Minimal guarantees:**

- A start refused at its checks writes no branch and no assignee (`start-work.py`).
- A run that stops after step 6 leaves the [Task](../../../glossary.md#term-task--task) In Progress, with the worker's [instance](../../../glossary.md#term-instance--instance) its [owner](../../../glossary.md#term-owner--owner) (`start-work.py`). The worker's [clone](../../../glossary.md#term-clone--clone) holds the Task's own branch.
- The owner is never an input to a move of the [issue lifecycle](../../../glossary.md#term-issue-lifecycle--issue-lifecycle) ([DEC-035 point 8](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#8-the-instance-marker-is-a-pm-domain-side-effect-never-engine-state)).
- A worker whose [ownership](../../../glossary.md#term-ownership--ownership) no longer counts writes nothing to the Task's branch or [pull request](../../../../core/glossary.md#term-pull-request--pull-request) ([DEC-059 point 9](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#9-a-tasks-claim-is-released-renewed-lapses-and-is-checked-again)).
- Renewal and lapse use the time GitHub records for each comment, so no clone's clock decides them (DEC-059 point 9).

## Open for the design

What the worker needs here that no accepted record decides yet:

- **Taking over a Task in Backlog.** [project-management DEC-035 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#4-ownership-releases-when-the-work-ends-or-stops-and-transfers-on-reclaim) adds the takeover to `handoff-issue`, which [project-management DEC-026](../../../../../../.pkit/capabilities/project-management/decisions/DEC-026-work-ownership-lifecycle.md) lets act only on an [issue](../../../glossary.md#term-issue--issue) In Progress or in Review. No record says which of the two holds for a [Task](../../../glossary.md#term-task--task) in Backlog.
- **One batch of questions.** The worker tells the operator of each question as a Task meets it ([project-management DEC-082 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-082-pace-of-subagents.md#5-a-new-task-is-the-next-that-nothing-blocks-nearest-the-work-just-done)). The maintainer decided on 17 October that agents bring the person's decisions in one batch (#1675), and no record holds that decision yet.
