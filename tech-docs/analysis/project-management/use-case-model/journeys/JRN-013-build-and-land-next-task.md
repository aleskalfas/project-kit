---
id: JRN-013
title: Build my next Task, and land it while other agents land theirs
status: active
actor: ACT-worker-agent
steps:
  - UC-084
  - UC-089
relies-on:
  - UC-092
  - UC-083
  - UC-060
requirements: []
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/project-management/scripts/review-work.py
        - .pkit/capabilities/project-management/scripts/land-work.py
      record:
        - project-management:DEC-026
        - project-management:DEC-055#3
        - project-management:DEC-055#6
        - project-management:DEC-064
        - project-management:DEC-090#3
        - project-management:DEC-090#6
        - project-management:DEC-092#2
        - project-management:DEC-059#7
        - COR-050#3
        - COR-051#4
        - COR-066#1
        - COR-066#3
      artefact:
        - ACT-worker-agent
        - UC-084
        - UC-089
        - UC-092
        - UC-083
        - UC-060
---

# JRN-013 — Build my next Task, and land it while other agents land theirs

**Goal:** Take my next ready Task, build it, and land it on the default branch while other agents land theirs.

**Steps:**

1. [UC-084](../use-cases/040-work-in-parallel/UC-084-take-next-task.md) — Take my next ready Task, and build it up to its merge
   - **Needs from [UC-092](../use-cases/040-work-in-parallel/UC-092-take-seat.md) (outside this journey):** the worker's [clone](../../glossary.md#term-clone--clone) holds a worker agent's [seat](../../glossary.md#term-seat--seat), and the worker acts as that seat's agent. The seat's [scope](../../glossary.md#term-scope--scope) narrows the Tasks the worker takes ([project-management DEC-059 point 7](../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#7-work-reaches-agents-through-one-shared-pool)).
   - **Needs from [UC-083](../use-cases/040-work-in-parallel/UC-083-plan-across-scopes.md) (outside this journey):** Tasks the planning agent filed, each with its [workstream](../../glossary.md#term-workstream--workstream). A [Task](../../glossary.md#term-task--task) whose `## Dependencies` section names an [issue](../../glossary.md#term-issue--issue) still open is not ready. The worker takes such a Task only once that issue closes (UC-084 step 2).
   - **Needs from [UC-060](../use-cases/020-file-and-move/UC-060-file-task.md) (outside this journey):** Tasks a developer filed, each with its workstream. Tasks either use case filed are enough.
2. [UC-089](../use-cases/040-work-in-parallel/UC-089-land-alongside-others.md) — Land my Task while other agents land theirs
   - **Needs from step 1 (UC-084):** the Task in Review, and its [pull request](../../../core/glossary.md#term-pull-request--pull-request) open, which `pkit pm review-work` opened on the Task's branch ([project-management DEC-026](../../../../../.pkit/capabilities/project-management/decisions/DEC-026-work-ownership-lifecycle.md)). Step 1 ends by landing the Task, as UC-089 describes, and other agents' pull requests may first move the [default branch](../../../core/glossary.md#term-default-branch--default-branch) past the worker's [base](../../../core/glossary.md#term-base--base). The worker takes in the default branch only on a conflict, a named merge, or a check judged to need the default branch. Such a check fails only on the hosting service's merge or the queue's ([DEC-064 point 4](../../../../../.pkit/capabilities/project-management/decisions/DEC-064-base-merge-named.md#4-where-the-pull-requests-author-takes-in-the-base)).

**Variants:**

- **1a.** The listing holds no [ready Task](../../glossary.md#term-ready-task--ready-task). The worker starts nothing, and the path ends ([UC-084](../use-cases/040-work-in-parallel/UC-084-take-next-task.md) variant 1a).
- **2a.** The [Task](../../glossary.md#term-task--task) is a piece of work that the Task of another [scope](../../glossary.md#term-scope--scope) depends on. The worker hands the next piece on as [UC-087](../use-cases/040-work-in-parallel/UC-087-hand-over-to-next-scope.md) describes, landing this Task through step 2, and the next piece's Task can start.
- **2b.** The Task's [pull request](../../../core/glossary.md#term-pull-request--pull-request) conflicts with the [default branch](../../../core/glossary.md#term-default-branch--default-branch). The worker merges the default branch into the Task's branch and resolves the conflict. The new [head](../../../core/glossary.md#term-head--head) needs a new [authorisation](../../glossary.md#term-authorisation--authorisation), so the path rejoins at step 2 ([UC-089](../use-cases/040-work-in-parallel/UC-089-land-alongside-others.md) variant 4a).
- **2c.** The pull request's head moves while a merge queue holds the pull request, and the queue merges that later head (UC-089 variant 6b). The path ends with only the minimal guarantees holding.
- **2d.** Another agent's pull request, ahead of the worker's in line, clashes with the worker's [change](../../../core/glossary.md#term-change--change), and is no [idle change](../../glossary.md#term-idle-change--idle-change) (2e). The worker's review and merge wait until that pull request lands ([project-management DEC-090 point 3](../../../../../.pkit/capabilities/project-management/decisions/DEC-090-clashes-caught-before-review.md#3-a-review-waits-for-each-change-ahead-it-clashes-with)). Meanwhile the worker goes on to the next Task, through step 1. Once the pull request ahead lands, the worker resolves the clash once, and the path rejoins at step 2 (UC-089 variant 1a).
- **2e.** The pull request ahead that clashes is an idle change. The [system](../../../core/glossary.md#term-system--system) turns it back into a draft, and the worker's review goes on ([project-management DEC-092 point 2](../../../../../.pkit/capabilities/project-management/decisions/DEC-092-idle-changes-leave-line.md#2-a-change-held-by-an-idle-change-sends-it-back-to-draft) and UC-089 variant 1b).

**Postconditions:** The [Task](../../glossary.md#term-task--task)'s [pull request](../../../core/glossary.md#term-pull-request--pull-request) merged at the [head](../../../core/glossary.md#term-head--head) the [merge gate](../../glossary.md#term-merge-gate--merge-gate) judged, after the other agents' changes, and the Task is in Done.

**Minimal guarantees:**

- Nothing merges at a [head](../../../core/glossary.md#term-head--head) the merge authoriser has not authorised, but for two exceptions. One is a later head whose every edit since lies in the [answer files](../../../core/glossary.md#term-answer-file--answer-file) the [change](../../../core/glossary.md#term-change--change) adds ([project-management DEC-055 point 3](../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#3-the-review-and-the-authorisation)). A merge of the [base](../../../core/glossary.md#term-base--base) without a conflict counts as no edit there. The other is a later head of the [pull request](../../../core/glossary.md#term-pull-request--pull-request) that a merge queue merges, as variant 2c describes ([project-management DEC-026](../../../../../.pkit/capabilities/project-management/decisions/DEC-026-work-ownership-lifecycle.md)).
- A merge after which the [change check](../../../core/glossary.md#term-change-check--change-check) fails on a document merges nothing, and names each such document ([project-management DEC-055 point 6](../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#6-the-merge-as-it-would-land)).
