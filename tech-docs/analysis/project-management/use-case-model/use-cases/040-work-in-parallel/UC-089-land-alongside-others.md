---
id: UC-089
title: Land my Task while other agents land theirs
status: active
actor: ACT-worker-agent
other-actors:
  - core:ACT-merge-authoriser
  - core:ACT-ci-pipeline
  - core:ACT-ai-agent
  - core:ACT-operator
requirements:
  - REQ-040
  - REQ-041
  - REQ-042
after:
  - [UC-084, UC-088]
shortfalls:
  - at: "1a"
    issue: "#2287"
    record: project-management:DEC-063#1
  - at: "4a"
    issue: "#2287"
    record: project-management:DEC-063#1
  - at: "5b"
    issue: "#2287"
    record: project-management:DEC-063#1
  - at: "6a"
    issue: "#2287"
    record: project-management:DEC-063#1
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/project-management/scripts/land-work.py
        - .pkit/capabilities/project-management/scripts/fix-drift.py
        - .pkit/capabilities/project-management/scripts/_lib/pr_merge.py
        - .pkit/capabilities/project-management/scripts/_lib/merge_queue.py
        - .pkit/capabilities/project-management/scripts/_lib/clashes.py
        - .pkit/capabilities/project-management/scripts/_lib/idle_changes.py
        - .pkit/capabilities/project-management/skills/pm/transition-state.md
      record:
        - project-management:DEC-013
        - project-management:DEC-026
        - project-management:DEC-028
        - project-management:DEC-055#3
        - project-management:DEC-055#6
        - project-management:DEC-064
        - project-management:DEC-090#3
        - project-management:DEC-090#4
        - project-management:DEC-090#5
        - project-management:DEC-090#6
        - project-management:DEC-092#1
        - project-management:DEC-092#2
        - project-management:DEC-092#3
        - project-management:DEC-056#3
        - project-management:DEC-069#1
        - project-management:DEC-056#4
        - project-management:DEC-056#6
        - ADR-061
        - COR-013
        - COR-017
        - COR-021
        - COR-050#3
        - COR-051#4
        - COR-066#1
        - COR-066#3
        - COR-054
        - COR-050
        - PRJ-002
        - COR-024
        - COR-044#2
        - COR-057#5
        - COR-068
        - project-management:DEC-063#1
        - ADR-073
        - COR-028
        - COR-039
        - PRJ-004
        - ADR-063
        - ADR-034#1
        - ADR-066#1
      artefact:
        - ACT-worker-agent
        - REQ-040
        - REQ-041
        - REQ-042
---

# UC-089 — Land my Task while other agents land theirs

**Goal:** Land my finished Task on the default branch while other agents land theirs, each merge judged at its own head.

**Other actors:**

- **Merge authoriser** (`core:ACT-merge-authoriser`): authorises the merge of one [head](../../../../core/glossary.md#term-head--head) at a time, and no [verdict](../../../glossary.md#term-verdict--verdict) stands in for that [authorisation](../../../glossary.md#term-authorisation--authorisation) ([DEC-055 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#3-the-review-and-the-authorisation)).
- **CI pipeline** (`core:ACT-ci-pipeline`): runs the checks at each new head of the worker's [pull request](../../../../core/glossary.md#term-pull-request--pull-request).
- **AI agent** (`core:ACT-ai-agent`): each [required reviewer](../../../glossary.md#term-required-reviewer--required-reviewer) whose verdict does not stand for the new head, such as after a conflict the worker resolved. Each such [reviewer](../../../../core/glossary.md#term-reviewer--reviewer) reviews the new head again. A merge of the [base](../../../../core/glossary.md#term-base--base) without a conflict keeps every verdict ([DEC-028](../../../../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md)).
- **Operator** (`core:ACT-operator`): is asked before a command changes a repository other than the session's own, so no such write happens silently ([core:REQ-012](../../../../core/requirements/functional/REQ-012-ask-before-another-repository.md)).

**Preconditions:** **From [UC-084](UC-084-take-next-task.md) or [UC-088](UC-088-delegate-to-agent.md):** The [Task](../../../glossary.md#term-task--task) is in Review, and the Task's [pull request](../../../../core/glossary.md#term-pull-request--pull-request) is open ([DEC-026](../../../../../../.pkit/capabilities/project-management/decisions/DEC-026-work-ownership-lifecycle.md)).

**Assumptions:**

- The [project](../../../../core/glossary.md#term-project--project) has project-management installed, and the CLI registers `pkit pm` and the commands of `pkit pm` ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md) and [COR-021](../../../../../../.pkit/decisions/core/COR-021-capability-command-dispatch.md)).
- The [backbone](../../../../core/glossary.md#term-backbone--backbone) merges a [pull request](../../../../core/glossary.md#term-pull-request--pull-request) pinned to a [head](../../../../core/glossary.md#term-head--head), through a merge queue where the [default branch](../../../../core/glossary.md#term-default-branch--default-branch) has one ([ADR-061](../../../../../architecture/decisions/ADR-061-hosting-service-acts-in-the-backbone.md)).

**Trigger:** The worker's [pull request](../../../../core/glossary.md#term-pull-request--pull-request) is ready, while other agents' pull requests wait to merge into the same [default branch](../../../../core/glossary.md#term-default-branch--default-branch).

**Main path:**

1. The worker runs `pkit pm land-work <N>`. The [system](../../../../core/glossary.md#term-system--system) checks, reviews and stops ready at the [head](../../../../core/glossary.md#term-head--head) the system judged, as `UC-062` steps 2 to 10 describe.
2. The merge authoriser authorises the merge of that head, as `UC-062` step 11 describes ([DEC-055 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#3-the-review-and-the-authorisation)).
3. Another agent's [pull request](../../../../core/glossary.md#term-pull-request--pull-request) merges first, so the [default branch](../../../../core/glossary.md#term-default-branch--default-branch) moves past the worker's [base](../../../../core/glossary.md#term-base--base).
4. The worker does not merge the default branch into the [Task](../../../glossary.md#term-task--task)'s branch only because the default branch moved on ([DEC-064 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-064-base-merge-named.md#4-where-the-pull-requests-author-takes-in-the-base)). The worker takes it in where the pull request conflicts with it, or where the system names that merge. The worker takes it in where the worker judges that the merge settles a check failing only on the hosting service's merge or the queue's. The [change check](../../../../core/glossary.md#term-change-check--change-check) names no merge when it reports an outdated base.
5. The worker runs `pkit pm land-work <N> --yes --expect-head <sha>`, naming the head the merge authoriser authorised, as `UC-062` step 12 describes.
6. The system keeps each [required reviewer](../../../glossary.md#term-required-reviewer--required-reviewer)'s [verdict](../../../glossary.md#term-verdict--verdict), which still stands for the head ([DEC-028](../../../../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md)). The system runs the change check on that head merged with the default branch as it stands, and the check passes ([DEC-055 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#6-the-merge-as-it-would-land)). The system then merges at the head the [merge gate](../../../glossary.md#term-merge-gate--merge-gate) judged, as `UC-062` steps 13 and 14 describe.
7. After the merge, the worker runs `pkit pm fix-drift` ([DEC-056 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-056-drift-fixers.md#3-a-command-starts-the-granted-fixers)). Nobody is at a terminal in the worker's session, so the command starts no [fixer](../../../glossary.md#term-fixer--fixer). It lists what the merge left out of date, each with the fixer the [project](../../../../core/glossary.md#term-project--project) granted. It also names the command a person runs at a terminal to start them.

**Variants:**

- **1a.** Another agent's [pull request](../../../../core/glossary.md#term-pull-request--pull-request), ahead of the worker's in line, clashes with the worker's [change](../../../../core/glossary.md#term-change--change), and is no [idle change](../../../glossary.md#term-idle-change--idle-change) (1b). The [system](../../../../core/glossary.md#term-system--system) runs no [reviewer](../../../../core/glossary.md#term-reviewer--reviewer), names that pull request, and exits `10` ([DEC-090 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-090-clashes-caught-before-review.md#3-a-review-waits-for-each-change-ahead-it-clashes-with)).
  - **Waiting.** The hold holds back no new [Task](../../../glossary.md#term-task--task). The worker runs `land-work <N>` again each round, since the system reads the hold afresh each run ([DEC-090 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-090-clashes-caught-before-review.md#6-a-hold-is-read-afresh-each-run)).
  - **Resolving.** Once the pull request ahead lands, the system names the merge of the [default branch](../../../../core/glossary.md#term-default-branch--default-branch). The worker makes it through the build command, resolving the clash once, as in variant 4a ([DEC-090 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-090-clashes-caught-before-review.md#5-the-change-takes-in-the-base-once-at-its-next-step)). The path rejoins at step 1.

> [!WARNING]
> **Not built yet:** no build command exists, so the worker resolves the clash in its own session. [DEC-063 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md#1-the-build-command-is-the-only-way-a-workers-task-is-built) decides that a [builder agent](../../../glossary.md#term-builder-agent--builder-agent) resolves it, and #2287 tracks it.

- **1b.** The pull request ahead that clashes is an idle change, as `UC-062` variant 6j describes. The system turns it back into a draft and comments on it. The system then tests the worker's change again without it, and the path goes on at step 1 ([DEC-092 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-092-idle-changes-leave-line.md#2-a-change-held-by-an-idle-change-sends-it-back-to-draft)).
- **3a.** No other pull request merged since the worker's [base](../../../../core/glossary.md#term-base--base). The system merges at the authorised [head](../../../../core/glossary.md#term-head--head), as `UC-062` steps 12 to 14 describe, and the path goes on at step 7.
- **4a.** The Task's pull request conflicts with the default branch ([DEC-064 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-064-base-merge-named.md#1-the-merges-the-landing-command-names)). The worker merges the default branch into the Task's branch through the build command, resolving the conflict, as `UC-084` step 7 describes ([DEC-063 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md#1-the-build-command-is-the-only-way-a-workers-task-is-built)). The new head holds an edit the merge authoriser has not seen, so the new head needs a new [authorisation](../../../glossary.md#term-authorisation--authorisation) ([DEC-055 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#3-the-review-and-the-authorisation)). The path rejoins at step 1.

> [!WARNING]
> **Not built yet:** no build command exists, so the worker resolves the conflict in its own session. DEC-063 point 1 decides that a builder agent resolves it, and #2287 tracks it.

- **5a.** The default branch merges through a merge queue. The [backbone](../../../../core/glossary.md#term-backbone--backbone) queues the pull request pinned to the pull request's head. The queue merges the agents' pull requests one at a time ([DEC-013](../../../../../../.pkit/capabilities/project-management/decisions/DEC-013-branch-and-pr-conventions.md) and [ADR-061](../../../../../architecture/decisions/ADR-061-hosting-service-acts-in-the-backbone.md)).
- **5b.** The hosting service merges only a branch up to date with the default branch, and reads the pull request as behind it. So the system names the merge to make, at the checks or, where the default branch moved since, at the merge ([DEC-064 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-064-base-merge-named.md#2-when-the-hosts-reading-is-taken)). The worker makes that merge through the build command, as in variant 4a, with no conflict, and pushes the new head ([DEC-063 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md#1-the-build-command-is-the-only-way-a-workers-task-is-built)). The authorisation covers the new head where nothing at it needs the merge authoriser, so the path rejoins at step 5 ([DEC-055 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#3-the-review-and-the-authorisation)).

> [!WARNING]
> **Not built yet:** no build command exists, so the worker makes the merge in its own session. DEC-063 point 1 decides that only a recorded build adds a commit to the Task's branch, and #2287 tracks it.

- **5c.** Another agent's pull request, ahead of the worker's in line, changed after the review and now clashes with the worker's change. The system holds the merge, merges nothing and exits `10` ([DEC-090 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-090-clashes-caught-before-review.md#4-a-merge-waits-too)). The path goes on as in variant 1a, or as in 1b where that pull request is an idle change.
- **6a.** Another agent's pull request landed an [anchor](../../../../core/glossary.md#term-anchor--anchor) on what the worker's change modifies, so the [change check](../../../../core/glossary.md#term-change-check--change-check) fails on the merge. The system names each document the check fails on, and merges nothing ([DEC-055 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#6-the-merge-as-it-would-land)). Through the build command ([DEC-063 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md#1-the-build-command-is-the-only-way-a-workers-task-is-built)), the worker merges the default branch into the Task's branch, settles each [finding](../../../../core/glossary.md#term-finding--finding), and pushes. The path rejoins at step 5, or at step 1 where the worker edits a document itself.

> [!WARNING]
> **Not built yet:** no build command exists, so the worker makes the merge and settles the findings in its own session. DEC-063 point 1 decides that only a recorded build adds a commit to the Task's branch, and #2287 tracks it.

- **6b.** The default branch merges through a merge queue, and the pull request's head moves after the backbone queued the pull request. The queue may merge the later head, as `UC-062` variants 14b to 14d describe ([DEC-026](../../../../../../.pkit/capabilities/project-management/decisions/DEC-026-work-ownership-lifecycle.md) and `pr_merge.py`). Where the queue merges that head, the use case ends with only the minimal guarantees holding.
- **7a.** A person's run of `fix-drift` in the same [clone](../../../glossary.md#term-clone--clone) holds the clone's lock. The worker's run starts no [fixer](../../../glossary.md#term-fixer--fixer) and writes nothing, so it takes no lock and lists what went stale ([DEC-056 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-056-drift-fixers.md#4-the-run-is-bounded)).

**Postconditions:** The worker's [pull request](../../../../core/glossary.md#term-pull-request--pull-request) merged at the [head](../../../../core/glossary.md#term-head--head) the [merge gate](../../../glossary.md#term-merge-gate--merge-gate) judged, after the other agents' changes, and the pull request's [Task](../../../glossary.md#term-task--task) is in Done.

**Minimal guarantees:**

- Nothing merges at a [head](../../../../core/glossary.md#term-head--head) nobody authorised ([DEC-055 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#3-the-review-and-the-authorisation)). One exception is a later head whose every edit since lies in the [answer files](../../../../core/glossary.md#term-answer-file--answer-file) the [change](../../../../core/glossary.md#term-change--change) adds. A clean merge of the [base](../../../../core/glossary.md#term-base--base) counts as no edit there. The other is a later head that a merge queue merges, as variant 6b describes ([DEC-026](../../../../../../.pkit/capabilities/project-management/decisions/DEC-026-work-ownership-lifecycle.md)).
- Nothing merges that the [change check](../../../../core/glossary.md#term-change-check--change-check) fails on, merged with the [default branch](../../../../core/glossary.md#term-default-branch--default-branch) as it stands just before the merge ([DEC-055 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#6-the-merge-as-it-would-land)).
- The merge counts a [verdict](../../../glossary.md#term-verdict--verdict) only where it stands for the head the merge lands. The one exception is a later head that a merge queue merges (DEC-026). A merge of the base without a conflict keeps every verdict ([DEC-028](../../../../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md)).
- No two runs of the [fixers](../../../glossary.md#term-fixer--fixer) start at once in one [clone](../../../glossary.md#term-clone--clone), since the clone's lock holds back a second run (`fix-drift.py`).

## Open for the design

What the worker needs here that no accepted record decides yet:

- **One batch of ready heads** across the agents, which the merge authoriser authorises in one sitting. The maintainer decided on 17 October that decisions reach the person in one batch (#1675), and no record holds that decision yet.
- **The fixers across clones.** Each [clone](../../../glossary.md#term-clone--clone) keeps its own queue and its own lock ([DEC-056 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-056-drift-fixers.md#6-the-proposals-wait-for-a-decision)). So people who start the [fixers](../../../glossary.md#term-fixer--fixer) in separate clones may each start them on the same out-of-date [artefact](../../../../core/glossary.md#term-artefact--artefact), and no record decides who runs them.
