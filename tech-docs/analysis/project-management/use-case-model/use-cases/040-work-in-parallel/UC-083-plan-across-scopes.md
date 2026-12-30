---
id: UC-083
title: Plan an intent into Tasks that one agent can each finish
status: active
actor: ACT-planner
other-actors:
  - ACT-planning-agent
  - ACT-worker-agent
  - ACT-lead-agent
  - core:ACT-ai-agent
  - core:ACT-operator
requirements:
  - REQ-040
  - REQ-041
after:
  - [UC-082]
  - [UC-064]
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/project-management/skills/pm/batch-plan.md
        - .pkit/capabilities/project-management/scripts/create-issue.py
        - .pkit/capabilities/project-management/scripts/edit-issue.py
        - .pkit/capabilities/project-management/scripts/promote-issue.py
        - .pkit/capabilities/project-management/scripts/seats.py
      record:
        - project-management:DEC-029
        - project-management:DEC-054#5
        - project-management:DEC-005
        - project-management:DEC-012
        - project-management:DEC-018
        - project-management:DEC-035#3
        - project-management:DEC-059#1
        - project-management:DEC-059#2
        - project-management:DEC-059#6
        - project-management:DEC-059#7
        - project-management:DEC-060
        - project-management:DEC-066#1
        - project-management:DEC-066#2
        - project-management:DEC-066#3
        - project-management:DEC-066#4
        - project-management:DEC-061#1
        - project-management:DEC-061#6
        - project-management:DEC-061#10
        - project-management:DEC-081#3
        - project-management:DEC-085#1
        - project-management:DEC-085#6
        - software-engineering:DEC-015#3
        - COR-013
        - COR-017
        - COR-024
        - COR-044#2
        - COR-057#5
        - COR-068
        - COR-028
        - COR-039
        - PRJ-004
        - ADR-034#1
        - ADR-063
      artefact:
        - ACT-planner
        - ACT-planning-agent
        - ACT-worker-agent
        - ACT-lead-agent
        - REQ-040
        - REQ-041
---

# UC-083 — Plan an intent into Tasks that one agent can each finish

**Goal:** Plan my intent into Tasks that one agent can each finish, ordered where one Task needs another Task's work.

**Other actors:**

- **Planning agent** (`ACT-planning-agent`): plans the intent on the planner's direction, and files nothing before the planner approves the whole [batch plan](../../../glossary.md#term-batch-plan--batch-plan) ([DEC-029](../../../../../../.pkit/capabilities/project-management/decisions/DEC-029-project-manager-agent-shape.md)).
- **Worker agent** (`ACT-worker-agent`) and **Lead agent** (`ACT-lead-agent`): take the Tasks from the [ready Tasks](../../../glossary.md#term-ready-task--ready-task) that every [seat](../../../glossary.md#term-seat--seat) shares, or from their seats' [pools](../../../glossary.md#term-pool--pool). Each [Task](../../../glossary.md#term-task--task) records a [wait](../../../glossary.md#term-wait--wait) on each Task it comes after, so these agents never start a Task too early (`batch-plan.md`).
- **AI agent** (`core:ACT-ai-agent`): the critic and the architect, each of which reviews the plan where `UC-063` step 5 asks for it ([DEC-029](../../../../../../.pkit/capabilities/project-management/decisions/DEC-029-project-manager-agent-shape.md)).
- **Operator** (`core:ACT-operator`): is asked before a filing changes a repository other than the session's own, so no such write happens silently ([core:REQ-012](../../../../core/requirements/functional/REQ-012-ask-before-another-repository.md)).

**Preconditions:**

- **From [UC-082](UC-082-set-up-topology.md):** The [topology](../../../glossary.md#term-topology--topology) on the [default branch](../../../../core/glossary.md#term-default-branch--default-branch) declares the [seats](../../../glossary.md#term-seat--seat), and the [scope](../../../glossary.md#term-scope--scope) of each seat that has a scope (DEC-059 points [1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#1-the-topology-is-committed-configuration-read-from-the-default-branch) and [2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#2-a-seat-has-a-name-a-role-an-agent-and-an-optional-scope)).
- **From [UC-064](../010-plan/UC-064-define-milestones-and-workstreams.md):** The [project](../../../../core/glossary.md#term-project--project) declares the [workstreams](../../../glossary.md#term-workstream--workstream) its work falls into ([DEC-018](../../../../../../.pkit/capabilities/project-management/decisions/DEC-018-workstream-taxonomy-and-lifecycle.md)).

**Assumptions:**

- The [project](../../../../core/glossary.md#term-project--project) has project-management installed, and the [adapter](../../../../core/glossary.md#term-adapter--adapter) deploys the `project-manager` agent and the `pm` [skill](../../../../core/glossary.md#term-skill--skill) ([COR-013](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md) and [COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md)).

**Trigger:** The planner gives the planning agent an intent to plan for the [topology](../../../glossary.md#term-topology--topology)'s agents.

**Main path:**

1. The planner gives the planning agent an intent, with the intent's reference material, as `UC-063` step 1 describes.
2. The planning agent reads the intent, the intent's references and the [project](../../../../core/glossary.md#term-project--project)'s use cases, as `UC-063` steps 2 and 3 describe ([DEC-054 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#5-the-planning-step)). The agent reads too the [topology](../../../glossary.md#term-topology--topology) from the [default branch](../../../../core/glossary.md#term-default-branch--default-branch), with each [seat](../../../glossary.md#term-seat--seat) and the seat's [scope](../../../glossary.md#term-scope--scope), through `pkit pm seats` ([DEC-059 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#1-the-topology-is-committed-configuration-read-from-the-default-branch) and `batch-plan.md`). Where the topology declares [pools](../../../glossary.md#term-pool--pool), the listing shows each pool's open [Milestones](../../../glossary.md#term-milestone--milestone) too ([DEC-061 point 10](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#10-the-check-refuses-an-undeclared-pool-and-the-listings-warn-of-stranded-work)).
3. The agent slices the intent into an [EPIC](../../../glossary.md#term-epic--epic), Features and Tasks. The agent slices vertically, so that one agent can finish a [Task](../../../glossary.md#term-task--task) or a [Feature](../../../glossary.md#term-feature--feature) across the software's layers ([DEC-059 point 7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#7-work-reaches-agents-through-one-shared-pool) and `batch-plan.md`). The agent gives each Task its [workstream](../../../glossary.md#term-workstream--workstream) and its [kind of work](../../../glossary.md#term-kind-of-work--kind-of-work) ([DEC-012](../../../../../../.pkit/capabilities/project-management/decisions/DEC-012-classification-axes.md)). A Task falls in each scope whose parts the Task matches.

10. The agent names each Task of the [batch plan](../../../glossary.md#term-batch-plan--batch-plan) that no seat may take, for the planner to see with the batch plan (`batch-plan.md`).

4. Where Tasks of one parent, Milestone and priority share a file, the agent plans the Tasks as one Task ([DEC-066 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-066-fold-tasks-that-share-a-file.md#2-tasks-of-one-parent-milestone-and-priority-that-share-a-file-are-planned-as-one-task) and `batch-plan.md`). That Task stays within what one review can read and one build can finish ([DEC-066 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-066-fold-tasks-that-share-a-file.md#3-the-one-task-stays-within-what-one-review-can-read-and-one-build-can-finish)). Where Tasks share a file and stay apart, the Task planned or widened later waits on the earlier Task, and says they share a file. The later Task is built once the earlier Task has merged ([DEC-066 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-066-fold-tasks-that-share-a-file.md#1-tasks-that-share-a-file-are-built-one-at-a-time) and [DEC-005](../../../../../../.pkit/capabilities/project-management/decisions/DEC-005-linking-and-containment.md)).
5. Where a Task needs the work of another scope's Task, the first Task waits on that Task too ([DEC-085 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#1-a-wait-and-its-two-forms) and `batch-plan.md`).
6. The agent has the plan reviewed, and shows the plan to the planner, as `UC-063` steps 5 and 6 describe ([DEC-029](../../../../../../.pkit/capabilities/project-management/decisions/DEC-029-project-manager-agent-shape.md)).
7. The planner approves the plan (DEC-029). Where the topology declares pools, the plan names each Task's Milestone and that Milestone's pool. The approval then puts each Task into its pool ([DEC-061 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#6-putting-work-into-a-pool-is-the-persons-act)).
8. The agent files the issues, as `UC-063` steps 8 and 9 describe. The agent files the issues with no [owner](../../../glossary.md#term-owner--owner), so the issues join the [ready Tasks](../../../glossary.md#term-ready-task--ready-task) that every seat shares (DEC-059 point 7). Where the topology declares pools, each Task joins the pool of the Milestone the planner gave it instead ([DEC-061 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#1-the-topology-declares-pools-and-each-seat-that-builds-names-those-it-serves)). The agent of each seat takes the seat's Tasks from there, as `UC-084` describes.
9. The agent lists each [issue](../../../glossary.md#term-issue--issue) the agent filed, with the issue's number, link and workstream.

**Variants:**

- **1a.** A lead agent plans the work of the lead agent's own [scope](../../../glossary.md#term-scope--scope), in place of a planning agent. The lead agent files with no [owner](../../../glossary.md#term-owner--owner) the work it leaves to its workers, so that the work becomes ready for them ([DEC-081 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-081-delegation-between-seats.md#3-the-topology-names-the-seat-that-directs-each-worker)). The lead agent's [instance](../../../glossary.md#term-instance--instance) owns only the issues the lead agent files to build itself ([DEC-035 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#3-a-clone-claims-at-creation-for-the-whole-tree) and [DEC-059 point 7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#7-work-reaches-agents-through-one-shared-pool)).
- **3a.** The intent's Tasks would share a choice that nothing settles yet, such as a library or the layout of the code. The path of the plan is then:
  - The first [batch plan](../../../glossary.md#term-batch-plan--batch-plan) files only the [EPIC](../../../glossary.md#term-epic--epic), with an outline of the slices, and the [Feature](../../../glossary.md#term-feature--feature) of the work's [foundation](../../../glossary.md#term-foundation--foundation).
  - The foundation's Tasks follow one another: first the records of the shared choices, then a walking skeleton built on the records the planner accepted. Where the intent brings a [kind of software](../../../glossary.md#term-kind-of-software--kind-of-software) the [project](../../../../core/glossary.md#term-project--project) has not declared, a [Task](../../../glossary.md#term-task--task) between the two declares that kind ([software-engineering's DEC-015 point 3](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-015-kinds-declared-by-engineer.md#3-in-a-foundation-it-comes-before-the-skeleton-and-is-corrected-after-it)).
  - Once the planner closes the foundation's Feature, the agent's second plan slices the work against the records and the skeleton's code ([DEC-060](../../../../../../.pkit/capabilities/project-management/decisions/DEC-060-foundation-before-slices.md) and `batch-plan.md`).
- **4a.** A planned Task shares a file with an open Task of the same parent, [Milestone](../../../glossary.md#term-milestone--milestone) and priority, which has not started. In the plan, the open Task takes the planned work and the work's dependencies into its body, replacing the planned Task ([DEC-066 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-066-fold-tasks-that-share-a-file.md#4-a-task-already-filed-takes-in-work-only-before-it-starts-with-the-persons-approval)). The plan shows the planner each such open Task, and where its classification, Milestone or state differs from what the plan would give the work. An open Task that has started keeps its body, and the planned Task waits on the open Task.
- **7a.** The planner asks for edits to the plan, or cancels the plan, as `UC-063` variants 7a and 7c describe.
- **8a.** The planning agent's [clone](../../../glossary.md#term-clone--clone) holds no [seat](../../../glossary.md#term-seat--seat). The clone marks no [issue](../../../glossary.md#term-issue--issue), and the agent files as step 8 does, with no owner ([DEC-059 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology)).
- **8b.** The approved plan named no [pool](../../../glossary.md#term-pool--pool) for a Task's Milestone, which is in a pool. The command that files or schedules the Task asks the planner for [consent](../../../../core/glossary.md#term-consent--consent) to the pool, and off a terminal it refuses ([DEC-061 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#6-putting-work-into-a-pool-is-the-persons-act)). The agent never gives that consent for the planner.
- **8c.** Several planning agents each plan separate work at once, each in a seat of its own. Each files into the Milestones the planner gives it, and only those Milestones keep their work apart ([DEC-061 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#1-the-topology-declares-pools-and-each-seat-that-builds-names-those-it-serves)).

**Postconditions:** Each [Task](../../../glossary.md#term-task--task) of the approved [batch plan](../../../glossary.md#term-batch-plan--batch-plan) is filed with no [owner](../../../glossary.md#term-owner--owner), with its [workstream](../../../glossary.md#term-workstream--workstream) and its [kind of work](../../../glossary.md#term-kind-of-work--kind-of-work). Each Task records a [wait](../../../glossary.md#term-wait--wait) on each Task it comes after, or that it waits for nothing ([DEC-085 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#6-a-task-declares-its-waits-or-that-it-waits-for-nothing)). Where the [topology](../../../glossary.md#term-topology--topology) declares [pools](../../../glossary.md#term-pool--pool), each Task is in the pool of its [Milestone](../../../glossary.md#term-milestone--milestone).

**Minimal guarantees:**

- No [issue](../../../glossary.md#term-issue--issue) is filed before the planner approves the whole [batch plan](../../../glossary.md#term-batch-plan--batch-plan) ([DEC-029](../../../../../../.pkit/capabilities/project-management/decisions/DEC-029-project-manager-agent-shape.md)).
- A [Task](../../../glossary.md#term-task--task) that shares a file with an earlier Task waits on the earlier Task (`batch-plan.md`).

## Open for the design

What the planner needs here that no accepted record decides yet:

- **How the agent of one scope gives the agent of another scope what that agent needs,** such as an interface two scopes share. A contract between scopes is proposed only, in an unmerged [scratchpad note](../../../../core/glossary.md#term-scratchpad-note--scratchpad-note) (draft [pull request](../../../../core/glossary.md#term-pull-request--pull-request) #566).
- **Work that passes through stages,** such as design, development and testing, where each stage needs the work of the stage before. No record decides how such work is planned.
