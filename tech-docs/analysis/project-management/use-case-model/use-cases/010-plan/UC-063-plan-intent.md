---
id: UC-063
title: Plan an intent into an EPIC and its work, filed once I approve the batch plan
status: active
actor: ACT-planner
other-actors:
  - core:ACT-ai-agent
  - core:ACT-operator
requirements:
  - REQ-040
  - REQ-041
  - REQ-042
after:
  - [UC-064]
shortfalls:
  - at: 8
    issue: "#1761"
    record: project-management:DEC-014
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/project-management/agents/project-manager/project-manager.md
        - .pkit/capabilities/project-management/agents/project-manager/storyboard.md
        - .pkit/capabilities/project-management/skills/pm/batch-plan.md
        - .pkit/capabilities/project-management/scripts/decline-use-case-task.py
        - .pkit/capabilities/project-management/scripts/_lib/use_case_task.py
        - .pkit/capabilities/project-management/scripts/_lib/use_case_citations.py
        - .pkit/capabilities/project-management/scripts/edit-issue.py
        - .pkit/capabilities/project-management/scripts/create-issue.py
        - .pkit/capabilities/project-management/scripts/promote-issue.py
        - .pkit/capabilities/project-management/schemas/use-cases.schema.json
      record:
        - project-management:DEC-014
        - project-management:DEC-004
        - project-management:DEC-005
        - project-management:DEC-006
        - project-management:DEC-008
        - project-management:DEC-012
        - project-management:DEC-029
        - project-management:DEC-054#1
        - project-management:DEC-054#3
        - project-management:DEC-054#4
        - project-management:DEC-054#5
        - project-management:DEC-060
        - project-management:DEC-066#2
        - project-management:DEC-061#6
        - software-engineering:DEC-020#1
        - software-engineering:DEC-020#5
        - software-engineering:DEC-015#3
        - software-engineering:DEC-015#4
        - COR-013
        - COR-017
        - COR-024
        - COR-052
        - COR-053
        - COR-039
        - ADR-034#1
        - COR-044#2
        - COR-057#5
        - COR-068
        - COR-028
        - PRJ-004
        - ADR-063
      artefact:
        - ACT-planner
        - REQ-040
        - REQ-041
        - REQ-042
---

# UC-063 — Plan an intent into an EPIC and its work, filed once I approve the batch plan

**Goal:** Plan an intent against my project's use cases into an EPIC and its work, which are filed once I approve the batch plan.

**Other actors:**

- **AI agent** (`core:ACT-ai-agent`): the `project-manager` agent, which drafts the [batch plan](../../../glossary.md#term-batch-plan--batch-plan), has it reviewed and files it. It files nothing before the planner approves the plan ([DEC-029](../../../../../../.pkit/capabilities/project-management/decisions/DEC-029-project-manager-agent-shape.md)).
- **Operator** (`core:ACT-operator`): is asked before a filing changes a repository other than the session's own, so no such write happens silently ([core:REQ-012](../../../../core/requirements/functional/REQ-012-ask-before-another-repository.md)).

**Preconditions:** **From [UC-064](UC-064-define-milestones-and-workstreams.md):** The [project](../../../../core/glossary.md#term-project--project) declares the [workstreams](../../../glossary.md#term-workstream--workstream) its work falls into ([DEC-012](../../../../../../.pkit/capabilities/project-management/decisions/DEC-012-classification-axes.md)).

**Assumptions:**

- The [project](../../../../core/glossary.md#term-project--project) has project-management installed, and the [adapter](../../../../core/glossary.md#term-adapter--adapter) deploys the `project-manager` agent and the `pm` [skill](../../../../core/glossary.md#term-skill--skill) ([COR-013](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md) and [COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md)).
- Where a [component](../../../../core/glossary.md#term-component--component) fills the use-case [data point](../../../../core/glossary.md#term-data-point--data-point), the [backbone](../../../../core/glossary.md#term-backbone--backbone) resolves it, with the [use-case entries](../../../glossary.md#term-use-case-entry--use-case-entry) settled on the [default branch](../../../../core/glossary.md#term-default-branch--default-branch) ([COR-052](../../../../../../.pkit/decisions/core/COR-052-slots.md) and [COR-053](../../../../../../.pkit/decisions/core/COR-053-connection-points.md)). Which component fills it, and how, is that component's.
- The [harness](../../../../core/glossary.md#term-harness--harness) lets the agent hand the [batch plan](../../../glossary.md#term-batch-plan--batch-plan) to the critic and the architect for review ([COR-024](../../../../../../.pkit/decisions/core/COR-024-critic-and-architect-agents.md)).

**Trigger:** The planner gives the agent an intent, with the reference material that frames it.

**Main path:**

1. The planner gives the `project-manager` agent an intent, such as "let a [project](../../../../core/glossary.md#term-project--project) rename a [workstream](../../../glossary.md#term-workstream--workstream)", with its reference material.
2. The agent reads the intent and each reference. Where the intent is unclear, it asks at most two questions, in one message (`batch-plan.md`).
3. The agent reads the [use-case entries](../../../glossary.md#term-use-case-entry--use-case-entry) with `pkit connections resolve pkit::work-tracking:use-cases --json` ([DEC-054 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#3-the-states-the-rule-distinguishes)). It walks the active entries against the intent, reading each one's document where its path is given ([DEC-054 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#5-the-planning-step)).
4. The agent slices the intent into an [EPIC](../../../glossary.md#term-epic--epic), Features, Umbrellas and Tasks. It gives each its parent, its value on each [classification axis](../../../glossary.md#term-classification-axis--classification-axis), and the use-case entries it serves ([DEC-004](../../../../../../.pkit/capabilities/project-management/decisions/DEC-004-six-level-hierarchy.md), [DEC-012](../../../../../../.pkit/capabilities/project-management/decisions/DEC-012-classification-axes.md) and DEC-054 point 5). Where the Tasks would share a choice nothing settles yet, the [batch plan](../../../glossary.md#term-batch-plan--batch-plan) files only the EPIC, with an outline, and the [foundation](../../../glossary.md#term-foundation--foundation)'s [Feature](../../../glossary.md#term-feature--feature). The agent plans the slices in a second plan, once the planner closes that Feature ([DEC-060](../../../../../../.pkit/capabilities/project-management/decisions/DEC-060-foundation-before-slices.md)).
5. Where the plan holds three issues or more, counted before Tasks are planned as one, the agent has the critic review it ([DEC-066 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-066-fold-tasks-that-share-a-file.md#2-tasks-of-one-parent-milestone-and-priority-that-share-a-file-are-planned-as-one-task)). Where its work crosses three parts of the software or more, or brings in a new abstraction, the architect reviews it too ([DEC-029](../../../../../../.pkit/capabilities/project-management/decisions/DEC-029-project-manager-agent-shape.md)).
6. The agent shows the batch plan: its rows, the order of the work, the [reviewers](../../../../core/glossary.md#term-reviewer--reviewer)' [findings](../../../../core/glossary.md#term-finding--finding) and the use-case entries each [issue](../../../glossary.md#term-issue--issue) serves. It names the active entries the intent touches that no issue names, and the work that no entry describes (DEC-054 point 5). Where the [topology](../../../glossary.md#term-topology--topology) declares [pools](../../../glossary.md#term-pool--pool), the plan names each [Task](../../../glossary.md#term-task--task)'s [Milestone](../../../glossary.md#term-milestone--milestone) and that Milestone's pool ([DEC-061 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#6-putting-work-into-a-pool-is-the-persons-act)).
7. The planner approves the plan (DEC-029).
8. The agent files the issues, parents before children, each with `pkit pm create-issue`. It then writes each body with `pkit pm edit-issue`, which checks the body (DEC-029). No issue is left half filed ([DEC-014](../../../../../../.pkit/capabilities/project-management/decisions/DEC-014-validation-severity-model.md)).

> [!WARNING]
> **Not built yet:** filing an issue and writing its body are two calls. A body refused after its issue is filed leaves the template's body there. DEC-014 decides that no issue is left half filed, and #1761 tracks it.

9. The agent attaches each issue the plan schedules to its Milestone with `pkit pm promote-issue <n> --milestone <M>`. The planner's approval of the plan is the command's reason ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md), DEC-029 and `batch-plan.md`). That approval covers putting a Task into a pool only where the approved plan named the Task's Milestone and that Milestone's pool (DEC-061 point 6).
10. The agent lists each issue it filed, with its number and its link.

**Variants:**

- **3a.** Nothing fills the [data point](../../../../core/glossary.md#term-data-point--data-point). The agent skips the step, and the [batch plan](../../../glossary.md#term-batch-plan--batch-plan) names no [use-case entry](../../../glossary.md#term-use-case-entry--use-case-entry) ([DEC-054 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#3-the-states-the-rule-distinguishes)).
- **3b.** The data point cannot be read, such as in a [clone](../../../glossary.md#term-clone--clone) that never fetched the [default branch](../../../../core/glossary.md#term-default-branch--default-branch). The agent says why, and plans without the step. It never takes that outcome for an empty set ([DEC-054 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#3-the-states-the-rule-distinguishes)).
- **3c.** The data point resolved, but a source the [backbone](../../../../core/glossary.md#term-backbone--backbone) asked may have given nothing, in one of these ways:
  - a source gave nothing
  - a source is in a state the agent does not know
  - the backbone lists no source

  The agent walks what the data point holds, and names each such source, or says that the backbone listed none. The gaps it finds are shown as possible ones ([DEC-054 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#3-the-states-the-rule-distinguishes) and [point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#5-the-planning-step)).
- **4a.** The data point holds no entry, and the plan builds work that touches what users do. The plan opens with a [Task](../../../glossary.md#term-task--task) to describe what users do with the software, and only that work depends on it ([DEC-054 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#5-the-planning-step)).
- **4b.** The planner declined that Task earlier the same day, in this checkout. The agent leaves it out, and says when it was declined ([DEC-054 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#5-the-planning-step)).
- **4c.** The Tasks would share a choice that replaces a settled one, such as another database. The choice counts as one nothing settles yet, and the batch plan files the [foundation](../../../glossary.md#term-foundation--foundation) as in step 4 ([DEC-060 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-060-foundation-before-slices.md#1-a-choice-that-tasks-would-share-and-nothing-settles-calls-for-a-foundation)).
- **6a.** The [project](../../../../core/glossary.md#term-project--project) has software-engineering installed. The batch plan then carries the line `Design brief: yes`, or `Design brief: no, because …` with its reason. The planner may ask the agent to turn a no into a yes ([software-engineering's DEC-020 point 1](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-020-design-brief.md#1-which-work-takes-a-brief)). The line says yes in two cases:
  - **A choice the whole software rests on is open,** such as its framework, and the Tasks would share it. The foundation's first Task writes one [decision record](../../../../core/glossary.md#term-decision-record--decision-record) that holds each such choice. The agent plans the slices only once the planner has accepted the record ([software-engineering's DEC-020 point 5](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-020-design-brief.md#5-the-person-accepts-it-at-every-level)).
  - **The work replaces a choice such an accepted record holds.** A new record takes a Task of its own, and the Task that needs the new choice waits on that Task.
- **6b.** The project has software-engineering installed, and the intent brings a [kind of software](../../../glossary.md#term-kind-of-software--kind-of-software) the project has not declared, such as its first web page. The batch plan names that kind and its files:
  - **With a foundation,** a Task between the foundation's records and its thin slice declares the kind ([software-engineering's DEC-015 point 3](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-015-kinds-declared-by-engineer.md#3-in-a-foundation-it-comes-before-the-skeleton-and-is-corrected-after-it)).
  - **Without one,** the plan asks the planner whether to declare the kind first. On a yes, a Task of its own declares the kind, and each Task that would add such files waits on that Task. On a no, the agent files no such Task. It records the no on the Task that would add the first files ([software-engineering's DEC-015 point 4](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-015-kinds-declared-by-engineer.md#4-outside-a-foundation-the-person-is-asked-when-the-task-is-scheduled)).
- **7a.** The planner asks for edits to the plan. The agent drafts the plan again, and runs the [reviewers](../../../../core/glossary.md#term-reviewer--reviewer) again where the revision is not trivial. The path rejoins at step 6.
- **7b.** The planner revises the Task of variant 4a away. Once the plan is approved, the agent keeps the decline with `pkit pm decline-use-case-task`, until the next day ([DEC-054 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#5-the-planning-step)). The path goes on at step 8.
- **7c.** The planner cancels the plan. The agent files nothing, and the use case ends ([DEC-029](../../../../../../.pkit/capabilities/project-management/decisions/DEC-029-project-manager-agent-shape.md)).
- **8a.** A filing is refused. The agent stops, says which [issue](../../../glossary.md#term-issue--issue) failed and why, and proposes a fix to the planner. What it filed before stays filed (`batch-plan.md`).
- **8b.** A body cites a use-case entry the data point does not hold, and every source the backbone asked gave its entries. The [system](../../../../core/glossary.md#term-system--system) warns, and the agent mends the body and writes it again ([DEC-054 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#4-the-rule)). Where a source may have given nothing, as in variant 3c, the system names the entry as not checked, never as unknown ([DEC-054 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#3-the-states-the-rule-distinguishes)).
- **9a.** The approved plan named no [pool](../../../glossary.md#term-pool--pool) for a Task's [Milestone](../../../glossary.md#term-milestone--milestone), which is in a pool. `promote-issue` asks the planner for [consent](../../../../core/glossary.md#term-consent--consent) to the pool, and off a terminal it refuses ([DEC-061 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#6-putting-work-into-a-pool-is-the-persons-act)). The agent asks the planner, and never gives that consent for the planner.

**Postconditions:** Each [issue](../../../glossary.md#term-issue--issue) of the approved [batch plan](../../../glossary.md#term-batch-plan--batch-plan) is filed under its parent, with its value on each [classification axis](../../../glossary.md#term-classification-axis--classification-axis) and the [use-case entries](../../../glossary.md#term-use-case-entry--use-case-entry) it serves. The planner saw every issue of the plan before any was filed.

**Minimal guarantees:**

- No [issue](../../../glossary.md#term-issue--issue) is filed before the planner approves the whole [batch plan](../../../glossary.md#term-batch-plan--batch-plan) ([DEC-029](../../../../../../.pkit/capabilities/project-management/decisions/DEC-029-project-manager-agent-shape.md)).
- A plan never cites an id the [data point](../../../../core/glossary.md#term-data-point--data-point) does not hold, and never suggests one ([DEC-054 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#5-the-planning-step)).
- A data point that cannot be read is never taken for an empty set ([DEC-054 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#3-the-states-the-rule-distinguishes)).
