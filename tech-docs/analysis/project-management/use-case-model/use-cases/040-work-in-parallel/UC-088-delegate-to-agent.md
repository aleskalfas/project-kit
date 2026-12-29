---
id: UC-088
title: Delegate a Task of my scope to a helper agent
status: active
actor: ACT-lead-agent
other-actors:
  - core:ACT-ai-agent
requirements:
  - REQ-061
  - REQ-062
after:
  - [UC-092]
  - [UC-083, UC-060, UC-063]
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/project-management/scripts/start-work.py
        - .pkit/capabilities/project-management/scripts/review-work.py
        - .pkit/capabilities/project-management/scripts/enter-helper.py
        - .pkit/capabilities/project-management/scripts/end-helper.py
        - .pkit/capabilities/project-management/scripts/_lib/register.py
        - .pkit/capabilities/project-management/scripts/_lib/instance_identity.py
        - .pkit/capabilities/project-management/scripts/_lib/wait_gates.py
        - .pkit/capabilities/project-management/scripts/_lib/change_waits.py
      record:
        - project-management:DEC-029
        - project-management:DEC-035#3
        - project-management:DEC-026
        - project-management:DEC-012
        - project-management:DEC-059#4
        - project-management:DEC-059#6
        - project-management:DEC-059#7
        - project-management:DEC-082#2
        - project-management:DEC-082#7
        - project-management:DEC-085#8
        - project-management:DEC-085#9
        - COR-013
        - COR-017
        - COR-024
        - COR-044#2
        - COR-057#5
        - COR-068
      artefact:
        - ACT-lead-agent
        - REQ-061
        - REQ-062
---

# UC-088 — Delegate a Task of my scope to a helper agent

**Goal:** Delegate a Task of my scope to a helper agent, which acts as my instance while the helper agent builds the Task.

**Other actors:** **AI agent** (`core:ACT-ai-agent`): the helper agent the lead starts, which the [topology](../../../glossary.md#term-topology--topology) does not name. The helper agent builds the [Task](../../../glossary.md#term-task--task) and returns the whole result to the lead ([DEC-029](../../../../../../.pkit/capabilities/project-management/decisions/DEC-029-project-manager-agent-shape.md)).

**Preconditions:**

- **From [UC-092](UC-092-take-seat.md):** The lead's [clone](../../../glossary.md#term-clone--clone) holds a lead agent's [seat](../../../glossary.md#term-seat--seat), whose [scope](../../../glossary.md#term-scope--scope) names what the lead takes work from (DEC-059 points [4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#4-a-clone-takes-a-seat-by-its-name-or-the-first-free-seat) and [7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#7-work-reaches-agents-through-one-shared-pool)).
- **From [UC-083](UC-083-plan-across-scopes.md), [UC-060](../020-file-and-move/UC-060-file-task.md) or [UC-063](../010-plan/UC-063-plan-intent.md):** The [Task](../../../glossary.md#term-task--task) is filed in the lead's scope ([DEC-012](../../../../../../.pkit/capabilities/project-management/decisions/DEC-012-classification-axes.md)).

**Assumptions:**

- The [project](../../../../core/glossary.md#term-project--project) has project-management installed, and the [adapter](../../../../core/glossary.md#term-adapter--adapter) deploys the helper agents the lead starts ([COR-013](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md) and [COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md)).
- The [harness](../../../../core/glossary.md#term-harness--harness) lets a session start agents, down to a limit on how deep agents nest ([DEC-029](../../../../../../.pkit/capabilities/project-management/decisions/DEC-029-project-manager-agent-shape.md)).

**Trigger:** The lead decides to have a helper agent build a [Task](../../../glossary.md#term-task--task) of the lead's [scope](../../../glossary.md#term-scope--scope).

**Main path:**

1. The lead starts the [Task](../../../glossary.md#term-task--task): `pkit pm start-work <N>`, as `UC-084` steps 4 to 6 describe. The lead's [instance](../../../glossary.md#term-instance--instance) becomes the Task's [owner](../../../glossary.md#term-owner--owner) ([DEC-035 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#3-a-clone-claims-at-creation-for-the-whole-tree)).
7. The lead enters the helper agent with `pkit pm enter-helper "<name>" --share <N>`. The [system](../../../../core/glossary.md#term-system--system) holds that share of the lead's free [run slots](../../../glossary.md#term-run-slot--run-slot). It prints the entry's name ([DEC-082 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-082-pace-of-subagents.md#2-every-subagent-takes-a-slot-whatever-starts-it)).
2. The lead starts a helper agent for the Task through the [harness](../../../../core/glossary.md#term-harness--harness), and passes the helper agent no name. The helper agent's whole result then comes back ([DEC-029](../../../../../../.pkit/capabilities/project-management/decisions/DEC-029-project-manager-agent-shape.md)). The helper agent acts as the lead's instance while the helper agent builds the Task ([DEC-059 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology)).
3. The helper agent builds the Task on the Task's branch, then commits and pushes the work.
4. The helper agent ends, and returns its result to the lead.
8. The lead ends the helper agent's entry with `pkit pm end-helper <entry>`, which frees the share (DEC-082 point 2).
6. The lead opens the Task's [pull request](../../../../core/glossary.md#term-pull-request--pull-request) with `pkit pm review-work <N>`, as `UC-084` step 7 describes, which moves the Task to Review ([DEC-026](../../../../../../.pkit/capabilities/project-management/decisions/DEC-026-work-ownership-lifecycle.md)).
5. The lead reviews the result, and lands the Task, as `UC-089` describes.

**Variants:**

- **1a.** The [checks of waits](../../../glossary.md#term-checks-of-waits--checks-of-waits) are on, and a [wait](../../../glossary.md#term-wait--wait) of the [Task](../../../glossary.md#term-task--task)'s own or of an ancestor's is open, or the Task declares none. `start-work` refuses and writes nothing, as `UC-061` variant 6n describes. The lead delegates the Task once its waits have landed ([DEC-085 point 8](../../../../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#8-the-lifecycles-gates-read-the-waits)).
- **3a.** The lead's session dies while the helper agent works, and the helper agent's session ends with the lead's session. A new session of the lead takes up the Task, as `UC-086` describes, and finds on the Task's branch what the helper agent pushed.
- **7a.** Fewer [run slots](../../../glossary.md#term-run-slot--run-slot) are free than the share. The [system](../../../../core/glossary.md#term-system--system) enters nothing, and says how many are free. The lead asks for a smaller share, or waits until a run slot frees ([DEC-082 point 7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-082-pace-of-subagents.md#7-a-seat-reads-its-pace-before-each-subagent-it-starts-and-the-commands-hold-the-agents-calls-to-it)).
- **7b.** The system finds no session of the [harness](../../../../core/glossary.md#term-harness--harness) that runs the command, so it enters nothing. The lead counts the share itself ([DEC-082 point 7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-082-pace-of-subagents.md#7-a-seat-reads-its-pace-before-each-subagent-it-starts-and-the-commands-hold-the-agents-calls-to-it)).
- **6a.** The checks of waits are on, and the helper agent's work rests on another [issue](../../../glossary.md#term-issue--issue)'s work that has not landed. No wait of the Task names that issue, so `review-work` refuses before it opens the [pull request](../../../../core/glossary.md#term-pull-request--pull-request), as `UC-061` variant 7c describes. Where the [change](../../../../core/glossary.md#term-change--change) into the [default branch](../../../../core/glossary.md#term-default-branch--default-branch) cites a record of the [project](../../../../core/glossary.md#term-project--project)'s own that branch lacks, no wait clears the refusal. Otherwise the lead records each wait the refusal names, then opens the pull request, which merges once that work has landed ([DEC-085 point 9](../../../../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#9-a-change-that-rests-on-unfinished-work-waits-on-it)).

**Postconditions:** The [Task](../../../glossary.md#term-task--task)'s work is on the Task's branch, and the lead's [instance](../../../glossary.md#term-instance--instance) still owns the Task. The Task is in Review, with its [pull request](../../../../core/glossary.md#term-pull-request--pull-request) open, as step 6 leaves it.

**Minimal guarantees:**

- The lead's [instance](../../../glossary.md#term-instance--instance) stays the [Task](../../../glossary.md#term-task--task)'s [owner](../../../glossary.md#term-owner--owner), whichever session builds the Task ([DEC-035 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#3-a-clone-claims-at-creation-for-the-whole-tree)).
- A helper agent that runs a command of project-management in a linked worktree of the lead's [clone](../../../glossary.md#term-clone--clone) acts as the lead's instance there too. That holds where the worktree keeps no identity of its own, since it shares the clone's ([DEC-059 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology)).
- The helper agent's result reaches the lead whole, since the lead passes the helper agent no name ([DEC-029](../../../../../../.pkit/capabilities/project-management/decisions/DEC-029-project-manager-agent-shape.md)).

## Open for the design

What the lead needs here that no accepted record decides yet:

- **Several delegations at once.** `start-work` checks each [Task](../../../glossary.md#term-task--task)'s branch out in the lead's own [clone](../../../glossary.md#term-clone--clone), so the lead delegates one Task at a time. A second delegation at once needs a linked worktree. Such a worktree shares the lead's identity where it keeps none of its own ([project-management DEC-059 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology)). No record decides yet how `start-work` checks a Task's branch out in a linked worktree.
- **Which helper agents a lead may start.** A [scratchpad note](../../../../core/glossary.md#term-scratchpad-note--scratchpad-note) on which agent may start which other agent, `2026-07-02-agent-dispatch-privilege-model`, has produced no record yet.
