---
id: UC-062
title: Have the reviewers my change requires review my pull request, and land it
status: active
actor: core:ACT-developer
other-actors:
  - core:ACT-merge-authoriser
  - core:ACT-ai-agent
  - core:ACT-ci-pipeline
  - core:ACT-operator
requirements:
  - REQ-040
  - REQ-041
  - REQ-042
after:
  - [UC-061]
shortfalls:
  - at: "1b"
    issue: "#1938"
    record: COR-004
  - at: 8
    issue: "#2666"
    record: COR-066#3
  - at: 9
    issue: "#2122"
    record: COR-064#2
  - at: 13
    issue: "#2666"
    record: COR-066#2
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/project-management/scripts/review-pr.py
        - .pkit/capabilities/project-management/scripts/review-work.py
        - .pkit/capabilities/project-management/scripts/land-work.py
        - .pkit/capabilities/project-management/scripts/done-work.py
        - .pkit/capabilities/project-management/scripts/move-issue.py
        - .pkit/capabilities/project-management/scripts/merge-pr.py
        - .pkit/capabilities/project-management/scripts/_lib/pr_review.py
        - .pkit/capabilities/project-management/scripts/_lib/review_mode.py
        - .pkit/capabilities/project-management/scripts/_lib/required_reviewers.py
        - .pkit/capabilities/project-management/scripts/_lib/review_contributions.py
        - .pkit/capabilities/project-management/scripts/_lib/reading_numbers.py
        - .pkit/capabilities/project-management/scripts/_lib/reading_focuses.py
        - .pkit/capabilities/project-management/scripts/_lib/project_readings.py
        - .pkit/capabilities/project-management/scripts/_lib/settled_readings.py
        - .pkit/capabilities/project-management/scripts/_lib/reviewer_readings.py
        - .pkit/capabilities/project-management/scripts/_lib/joined_verdict.py
        - .pkit/capabilities/project-management/scripts/_lib/two_answers.py
        - .pkit/capabilities/project-management/scripts/_lib/delegation_levels.py
        - .pkit/capabilities/project-management/scripts/_lib/review_opt_outs.py
        - .pkit/capabilities/project-management/scripts/_lib/verdict_freshness.py
        - .pkit/capabilities/project-management/scripts/_lib/author_delta.py
        - .pkit/capabilities/project-management/scripts/_lib/agent_verdicts.py
        - .pkit/capabilities/project-management/scripts/_lib/approvals.py
        - .pkit/capabilities/project-management/scripts/_lib/ci_checks.py
        - .pkit/capabilities/project-management/scripts/_lib/friction_answers.py
        - .pkit/capabilities/project-management/scripts/_lib/head_programs.py
        - .pkit/capabilities/project-management/scripts/_lib/accepted_records.py
        - .pkit/capabilities/project-management/scripts/_lib/pr_merge.py
        - .pkit/capabilities/project-management/scripts/_lib/merge_queue.py
        - .pkit/capabilities/project-management/scripts/_lib/membership.py
        - .pkit/capabilities/project-management/scripts/_lib/bootstrap_gate.py
        - .pkit/capabilities/project-management/scripts/_lib/sync_switch.py
        - .pkit/capabilities/project-management/agents/pm-reviewer.md
        - .pkit/capabilities/project-management/schemas/review-contributions.yaml
        - .pkit/capabilities/project-management/scripts/_lib/wait_gates.py
        - .pkit/capabilities/project-management/scripts/_lib/change_waits.py
        - .pkit/capabilities/project-management/scripts/_lib/landing_checks.py
        - .pkit/capabilities/project-management/schemas/landing-checks.schema.json
        - .pkit/capabilities/project-management/scripts/_lib/build_claims.py
        - .pkit/capabilities/project-management/scripts/_lib/change_claims.py
        - .pkit/capabilities/project-management/scripts/_lib/clashes.py
        - .pkit/capabilities/project-management/scripts/_lib/judged_blocks.py
        - .pkit/capabilities/project-management/scripts/_lib/judged_block_verbs.py
        - .pkit/capabilities/project-management/scripts/_lib/judged_block_landing.py
        - .pkit/capabilities/project-management/scripts/contest-block.py
        - .pkit/capabilities/project-management/scripts/rule-contest.py
        - .pkit/capabilities/project-management/scripts/_lib/pull_request_checks.py
        - .pkit/capabilities/project-management/scripts/_lib/instance_claims.py
        - .pkit/capabilities/project-management/scripts/_lib/idle_changes.py
        - .pkit/capabilities/project-management/scripts/_lib/agent_call.py
      record:
        - COR-004
        - project-management:DEC-007
        - project-management:DEC-021
        - project-management:DEC-003
        - project-management:DEC-026
        - project-management:DEC-027
        - project-management:DEC-028
        - project-management:DEC-032#D1
        - project-management:DEC-032#D2
        - project-management:DEC-032#D3
        - project-management:DEC-032#D4
        - project-management:DEC-032#D5
        - project-management:DEC-050
        - project-management:DEC-055#3
        - project-management:DEC-055#5
        - project-management:DEC-055#6
        - project-management:DEC-063#8
        - project-management:DEC-064#8
        - project-management:DEC-065#1
        - project-management:DEC-065#2
        - project-management:DEC-065#4
        - project-management:DEC-065#5
        - project-management:DEC-067#1
        - project-management:DEC-067#3
        - project-management:DEC-067#4
        - project-management:DEC-072#3
        - project-management:DEC-079#3
        - project-management:DEC-082#7
        - project-management:DEC-091#2
        - project-management:DEC-091#4
        - project-management:DEC-091#5
        - project-management:DEC-106#1
        - project-management:DEC-106#2
        - project-management:DEC-106#3
        - project-management:DEC-107#1
        - project-management:DEC-107#3
        - project-management:DEC-108#1
        - project-management:DEC-108#2
        - project-management:DEC-108#3
        - project-management:DEC-108#5
        - project-management:DEC-109#3
        - project-management:DEC-109#4
        - COR-013
        - COR-017
        - COR-021
        - COR-039
        - COR-050
        - COR-057
        - COR-062
        - COR-064#2
        - ADR-034#1
        - ADR-061
        - ADR-100#9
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
        - COR-066#3
        - COR-024
        - COR-044#2
        - COR-057#5
        - COR-068
        - COR-054
        - PRJ-002
        - COR-028
        - PRJ-004
        - ADR-063
        - ADR-042
        - ADR-066#1
        - ADR-066#10
        - project-management:DEC-085#8
        - project-management:DEC-085#9
        - project-management:DEC-089#3
        - project-management:DEC-089#4
        - project-management:DEC-089#5
        - project-management:DEC-089#7
        - project-management:DEC-089#8
        - project-management:DEC-087#4
        - project-management:DEC-090#1
        - project-management:DEC-090#3
        - project-management:DEC-090#4
        - project-management:DEC-090#5
        - project-management:DEC-090#6
        - project-management:DEC-090#7
        - project-management:DEC-090#8
        - project-management:DEC-090#11
        - project-management:DEC-093#1
        - project-management:DEC-093#2
        - project-management:DEC-093#3
        - project-management:DEC-092#1
        - project-management:DEC-092#2
        - project-management:DEC-092#3
        - COR-076#4
        - COR-076#5
      artefact:
        - REQ-040
        - REQ-041
        - REQ-042
---

# UC-062 — Have the reviewers my change requires review my pull request, and land it

**Goal:** Have the reviewer agents my change requires review my pull request, each verdict standing only while I change nothing its reviewer checks.

**Other actors:**

- **Merge authoriser** (`core:ACT-merge-authoriser`): authorises the merge of one [head](../../../../core/glossary.md#term-head--head), after reading each `[person]` [finding](../../../../core/glossary.md#term-finding--finding) and what the [system](../../../../core/glossary.md#term-system--system) prints of the answers the [change](../../../../core/glossary.md#term-change--change) wrote. No [verdict](../../../glossary.md#term-verdict--verdict) stands in for that [authorisation](../../../glossary.md#term-authorisation--authorisation) ([DEC-055 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#3-the-review-and-the-authorisation)).
- **AI agent** (`core:ACT-ai-agent`): each [required reviewer](../../../glossary.md#term-required-reviewer--required-reviewer), which posts its verdict and changes nothing it reviews ([DEC-028](../../../../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md)). An agent may also land the change for the developer, through the `pm` [skill](../../../../core/glossary.md#term-skill--skill).
- **CI pipeline** (`core:ACT-ci-pipeline`): runs the checks the merge waits for, at the [pull request](../../../../core/glossary.md#term-pull-request--pull-request)'s head.
- **Operator** (`core:ACT-operator`): is asked before a command changes a repository other than the session's own, so no such write happens silently ([core:REQ-012](../../../../core/requirements/functional/REQ-012-ask-before-another-repository.md)).

**Preconditions:** **From [UC-061](../020-file-and-move/UC-061-move-issue.md):** The developer's [Task](../../../glossary.md#term-task--task) is in Review, and its [pull request](../../../../core/glossary.md#term-pull-request--pull-request) is open ([DEC-026](../../../../../../.pkit/capabilities/project-management/decisions/DEC-026-work-ownership-lifecycle.md)).

**Assumptions:**

- The [project](../../../../core/glossary.md#term-project--project) has project-management installed, the CLI registers `pkit pm`, and the [adapter](../../../../core/glossary.md#term-adapter--adapter) deploys each [reviewer](../../../../core/glossary.md#term-reviewer--reviewer) agent ([COR-013](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md), [COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md) and [COR-021](../../../../../../.pkit/decisions/core/COR-021-capability-command-dispatch.md)).
- The [backbone](../../../../core/glossary.md#term-backbone--backbone) runs each reviewer agent the [system](../../../../core/glossary.md#term-system--system) names, and returns its output (ADR-066 points [1](../../../../../architecture/decisions/ADR-066-unattended-agent-runner.md#1-the-runner-is-a-command-the-adapter-registers-and-the-backbone-runs-it) and [10](../../../../../architecture/decisions/ADR-066-unattended-agent-runner.md#10-what-a-run-in-the-unconfined-form-gets)).
- The backbone tells which [artefacts](../../../../core/glossary.md#term-artefact--artefact) a [change](../../../../core/glossary.md#term-change--change) alters, or brings under a [rule](../../../../core/glossary.md#term-rule--rule), that an accepted rule binds on ([COR-057](../../../../../../.pkit/decisions/core/COR-057-rule-set-reviewer.md)).
- The backbone's [change check](../../../../core/glossary.md#term-change-check--change-check) lists the answers the change wrote, from the [answer files](../../../../core/glossary.md#term-answer-file--answer-file) the change adds ([COR-050](../../../../../../.pkit/decisions/core/COR-050-anchors-and-friction.md) and [COR-062](../../../../../../.pkit/decisions/core/COR-062-answers-in-own-files.md)).
- The backbone merges the [pull request](../../../../core/glossary.md#term-pull-request--pull-request) pinned to a [head](../../../../core/glossary.md#term-head--head), and deletes its branch, as `core:UC-034` describes ([ADR-061](../../../../../architecture/decisions/ADR-061-hosting-service-acts-in-the-backbone.md)).

**Trigger:** The developer's [change](../../../../core/glossary.md#term-change--change) is ready, and its [Task](../../../glossary.md#term-task--task) is in Review.

**Main path:**

1. The developer runs `pkit pm land-work <N>`, with the [Task](../../../glossary.md#term-task--task)'s number.
2. At its entry, the [system](../../../../core/glossary.md#term-system--system) checks the [project](../../../../core/glossary.md#term-project--project)'s prerequisites, and that whoever runs the command is a member where the team keeps a list ([REQ-041](../../../requirements/functional/REQ-041-gates-before-writing.md)). Wherever GitHub names a user's account the command runs as, that account is whoever runs the command, not the person an agent works for. The system then checks that the repository it would write in is the session's own, and asks the operator where it is another ([core:REQ-012](../../../../core/requirements/functional/REQ-012-ask-before-another-repository.md)).
3. The system reads the [pull request](../../../../core/glossary.md#term-pull-request--pull-request)'s [head](../../../../core/glossary.md#term-head--head), prints it, and holds it as the head this run judges.
4. The system waits for the checks at that head, and goes on once each has passed. A head that shows no check never counts as passed (`ci_checks.py`).
5. The system works out the [required reviewers](../../../glossary.md#term-required-reviewer--required-reviewer): those the project's settings name, and each a [capability](../../../../core/glossary.md#term-capability--capability) contributes whose condition the [change](../../../../core/glossary.md#term-change--change) meets ([DEC-032 point D1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-032-conditional-reviewer-requirements.md#d1--the-required-local-reviewer-set-resolves-from-the-prs-closing-issues)). It prints them, with each contributed [reviewer](../../../../core/glossary.md#term-reviewer--reviewer) the project declined and its reason ([DEC-032 point D2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-032-conditional-reviewer-requirements.md#d2--capabilities-contribute-reviewer-requirements-pm-collects-them-by-walking-the-manifest)).
6. For each required reviewer whose latest [verdict](../../../glossary.md#term-verdict--verdict) still stands for the head, the system keeps the verdict. It runs the others at once, through `review-pr`, each on the change at that head ([DEC-028](../../../../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md) and [DEC-032 point D4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-032-conditional-reviewer-requirements.md#d4--review-pr-invokes-the-resolved-set)).
   - **Several readings.** A reviewer may read each change more than once, where its capability or the project's settings ask for it. The system then runs it once for each reading, side by side, and shows no run another's [findings](../../../../core/glossary.md#term-finding--finding) (DEC-106 points [1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-106-readings-of-one-reviewer.md#1-the-number-of-readings) and [2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-106-readings-of-one-reviewer.md#2-each-reading-is-a-review-of-its-own)).
   - **A focus for each.** The reviewer's capability may give each reading a focus, what it looks for first ([DEC-107 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-107-focus-of-each-reading.md#1-what-the-capability-names)). The project may list the focuses instead, and its list gives the number of readings (DEC-108 points [1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-108-project-sets-the-focuses.md#1-the-projects-list) and [2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-108-project-sets-the-focuses.md#2-the-list-gives-the-number-of-readings)). The settings count as the [default branch](../../../../core/glossary.md#term-default-branch--default-branch) holds them ([DEC-108 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-108-project-sets-the-focuses.md#3-the-default-branchs-copy-counts)).
7. Each reviewer posts its verdict, whose first line approves the change or requests changes, and whose marker names the head and the [base](../../../../core/glossary.md#term-base--base) it reviewed. Its findings follow, each tagged `[block]`, `[person]` or `[advisory]` (DEC-028). The readings of one reviewer make one verdict, which approves only where every reading approves. That verdict holds the findings of each reading, under the name of its focus where it has one ([DEC-106 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-106-readings-of-one-reviewer.md#3-the-readings-make-one-verdict) and [DEC-107 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-107-focus-of-each-reading.md#3-a-focus-directs-a-reading-and-changes-nothing-else)).
8. The system prints each `[person]` finding whole, and marks one whose verdict no longer stands for the head ([DEC-055 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#3-the-review-and-the-authorisation)). Beside them, it prints each accepted [decision record](../../../../core/glossary.md#term-decision-record--decision-record) the change alters, with the points the change edits, for the merge authoriser to judge (`accepted_records.py`). It also prints what `pkit decisions check-landing` lists of what the change makes accepted ([COR-066 point 3](../../../../../../.pkit/decisions/core/COR-066-accepted-before-landing.md#3-the-person-sees-what-the-change-makes-accepted)).

> [!WARNING]
> **Not built yet:** `land-work` does not show what the change makes accepted. COR-066 point 3 decides that the merge authoriser is shown it, and #2666 tracks it.

9. The system derives the answers the change wrote from the [change check](../../../../core/glossary.md#term-change-check--change-check) at the head ([DEC-065 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-065-answers-read-from-check.md#2-the-answers-are-derived-from-the-change-check)). It then runs the [checks at the landing](../../../glossary.md#term-check-at-the-landing--check-at-the-landing), on the base's tip and the head, and none finds anything the change added ([DEC-089 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-089-landing-checks-slot.md#3-how-the-landing-command-runs-it)). It runs the change check on the head merged with the base as it stands, and the check passes ([DEC-055 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#6-the-merge-as-it-would-land)). It then prints what the merge authoriser is told ([DEC-065 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-065-answers-read-from-check.md#4-what-the-landing-command-prints)):
   - what changed in each updated document
   - what is left out of date
   - each [answer](../../../../core/glossary.md#term-answer--answer) not asked for, and each reason for having no anchors
   - each friction setting the change alters
   - how many files the change check could not read
   - each [revalidation answer](../../../../core/glossary.md#term-revalidation-answer--revalidation-answer) on a document on the base's tip that the change's answer did not read (DEC-055 point 3)
   - what the change does to the delegate's name ([COR-064 point 2](../../../../../../.pkit/decisions/core/COR-064-answer-delegate.md#2-named-in-committed-configuration-by-the-person-alone))

> [!WARNING]
> **Not built yet:** `land-work` does not show what the change does to the delegate's name. COR-064 point 2 decides that the merge authoriser is shown it, and #2122 tracks it.

10. With no [authorisation](../../../glossary.md#term-authorisation--authorisation) yet, the system stops ready and exits `8`. It names the command that merges: `pkit pm land-work <N> --yes --expect-head <sha>`.
11. The merge authoriser reads the findings and what the system printed, and authorises the merge of the pull request at that head (DEC-055 point 3).
12. The developer runs the command step 10 names, `pkit pm land-work <N> --yes --expect-head <sha>`, and the system runs steps 2 to 9 again at that head.
13. The system holds the pull request to the [merge gate](../../../glossary.md#term-merge-gate--merge-gate). Each required reviewer's latest verdict must be a standing approval, and each [checkbox](../../../glossary.md#term-checkbox--checkbox) of each [issue](../../../glossary.md#term-issue--issue) the pull request closes must be ticked. The pull request's checks must have passed ([DEC-007](../../../../../../.pkit/capabilities/project-management/decisions/DEC-007-checkbox-validation.md), DEC-028 and `done-work.py`). The system then runs `pkit decisions check-landing`, and refuses the merge while that command fails ([COR-066 point 2](../../../../../../.pkit/decisions/core/COR-066-accepted-before-landing.md#2-a-check-of-its-own-refuses-to-land-a-proposal)).

> [!WARNING]
> **Not built yet:** `land-work` does not run `pkit decisions check-landing`, and so refuses no merge on it. COR-066 point 2 decides that a [component](../../../../core/glossary.md#term-component--component) that merges runs it, and #2666 tracks it.

14. The system has the [backbone](../../../../core/glossary.md#term-backbone--backbone) merge the pull request, pinned to the head the gate judged. The system then moves to Done, and closes, each issue the pull request closes, and has the branch deleted. It prints `[ok] merged + closed #<N>` ([DEC-026](../../../../../../.pkit/capabilities/project-management/decisions/DEC-026-work-ownership-lifecycle.md) and DEC-028).

**Variants:**

- **1a.** The developer runs `pkit pm review-pr <N>` alone, to have the [change](../../../../core/glossary.md#term-change--change) reviewed before landing it. The [system](../../../../core/glossary.md#term-system--system) runs steps 2 and 5 to 7, and the use case ends.
- **1b.** The developer passes `--dry-run`. The system makes its checks, says what it would run and merge, and writes nothing ([COR-004](../../../../../../.pkit/decisions/core/COR-004-cli-surface.md)). The use case ends.

> [!WARNING]
> **Not built yet:** the dry run names no move of the [cascade](../../../glossary.md#term-cascade--cascade) that the merge would bring about. COR-004 decides that a dry run names each edit a run would make, and #1938 tracks it.

- **1c.** Another [instance](../../../glossary.md#term-instance--instance) owns the [Task](../../../glossary.md#term-task--task), such as a [seat](../../../glossary.md#term-seat--seat)'s Task the developer lands from the planner's [clone](../../../glossary.md#term-clone--clone). The system refuses no step for it, since the developer's [authorisation](../../../glossary.md#term-authorisation--authorisation) decides the merge. After the merge, the system posts one comment on the Task. The comment names the Task's [owner](../../../glossary.md#term-owner--owner), and the seat the developer's clone holds, or that it holds none ([DEC-093 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-093-landing-anywhere-without-ci.md#1-the-landing-and-the-merge-are-outside-the-ownership-guard)).
- **2a.** The [project](../../../../core/glossary.md#term-project--project) does not meet the prerequisites, whoever runs the command is no member, or the operator declines a write in another repository. The system refuses and writes nothing ([REQ-041](../../../requirements/functional/REQ-041-gates-before-writing.md) and [core:REQ-012](../../../../core/requirements/functional/REQ-012-ask-before-another-repository.md)). The use case ends.
- **3a.** The [change check](../../../../core/glossary.md#term-change-check--change-check) needs a program the [head](../../../../core/glossary.md#term-head--head) holds. The system cannot show that the head lies in the [base](../../../../core/glossary.md#term-base--base)'s own repository and holds no [builder agent](../../../glossary.md#term-builder-agent--builder-agent)'s commit ([DEC-067 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-067-heads-that-start-programs.md#1-a-head-on-the-bases-repository-may-start-programs)). So the system starts nothing the head holds, and asks the developer at a terminal to name the head for this run. Once the developer types the head's short id, the system posts a comment saying so, and the path rejoins at step 4 ([DEC-067 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-067-heads-that-start-programs.md#4-a-person-at-a-terminal-can-name-a-head-for-one-run)).
- **3b.** The system cannot go on from 3a where:
  - nobody is at a terminal
  - the run is authorised up front
  - the developer does not name the head

  So the system merges nothing and exits `9`, which asks a person to act ([DEC-067 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-067-heads-that-start-programs.md#3-what-a-head-from-elsewhere-gets)). The use case ends.
- **3c.** Two open [pull requests](../../../../core/glossary.md#term-pull-request--pull-request) share the branch's name, one perhaps a fork's. The system names both and exits `2` ([DEC-067 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-067-heads-that-start-programs.md#1-a-head-on-the-bases-repository-may-start-programs)). The use case ends.
- **4a.** A check fails at the head. The system names it, and starts no review and no merge. The use case ends.
- **4b.** The checks still run when the wait ends. The system says so and exits `5`, and the developer runs the command again later. The path rejoins at step 1.
- **4c.** The head moves while the system waits. The system stops, names both heads, and exits `3`. The path rejoins at step 1.
- **4d.** Without `--yes` or `--no-wait`, the review starts beside other checks where:
  - each check the project names to start the review has passed
  - no check has failed
  - the others still run

  So the system goes on to step 5, and waits for the others after step 8 ([DEC-063 point 8](../../../../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md#8-the-seat-asks-for-the-reviews-and-the-merge-gate-checks-them)). A check that fails then stops the run, and the system names it and starts no merge. A check run again at that head leaves each [verdict](../../../glossary.md#term-verdict--verdict) standing.
- **4e.** The project's settings set `pull_request_checks` to `false` on the [default branch](../../../../core/glossary.md#term-default-branch--default-branch). So the project declares that it runs no checks on its pull requests ([DEC-093 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-093-landing-anywhere-without-ci.md#2-a-project-declares-that-its-pull-requests-run-no-checks)). The system confirms the declaration three ways, without waiting:
  - the head holds no workflow that runs on a pull request
  - the base requires no check
  - one read of the head shows no check

  Where all three hold, the system says that no check runs, and goes on to step 5 ([DEC-093 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-093-landing-anywhere-without-ci.md#3-the-landing-command-confirms-the-declaration-and-does-not-wait)).
- **4f.** The settings declare that no check runs, as in 4e, and one of the three does not hold. The system warns, names which, and waits for the checks as at step 4 ([DEC-093 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-093-landing-anywhere-without-ci.md#3-the-landing-command-confirms-the-declaration-and-does-not-wait)).
- **5a.** The [required reviewers](../../../glossary.md#term-required-reviewer--required-reviewer) cannot be worked out, such as where a contributed [reviewer](../../../../core/glossary.md#term-reviewer--reviewer)'s agent is not deployed. The system refuses, names the cause, and runs no reviewer ([DEC-032 point D5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-032-conditional-reviewer-requirements.md#d5--activation-is-install-driven-the-resolved-set-is-recomputed-at-gate-time)). The use case ends.
- **5b.** The project's settings name no reviewer the system runs. The system runs each reviewer a [capability](../../../../core/glossary.md#term-capability--capability) contributes that the change requires, as any other ([DEC-032 point D4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-032-conditional-reviewer-requirements.md#d4--review-pr-invokes-the-resolved-set)). Where the change requires no such reviewer, the system says so and runs none.
- **6a.** The developer changed something a reviewer checks since its verdict's head, or the pull request no longer stands on the verdict's base. The verdict is stale, and the system runs that reviewer again ([DEC-028](../../../../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md)).
- **6b.** The developer's only edits since an approving verdict are [answer files](../../../../core/glossary.md#term-answer-file--answer-file) the change adds. The verdict of a reviewer that only the condition `touches-code` requires stands, since an answer file is no code ([DEC-032 point D1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-032-conditional-reviewer-requirements.md#d1--the-required-local-reviewer-set-resolves-from-the-prs-closing-issues)).
- **6c.** A reviewer's output holds no line that reads as a verdict. The system counts no verdict for it, prints the reviewer's whole output, and stops, exiting `6` ([DEC-028](../../../../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md)). The use case ends.
- **6d.** An open pull request ahead in line clashes with the change, and is no [idle change](../../../glossary.md#term-idle-change--idle-change) (6j). A pull request's place in line is the moment it was last marked ready for review ([DEC-090 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-090-clashes-caught-before-review.md#1-each-open-change-has-a-place-in-line)). The system runs no reviewer and exits `10`, as `review-pr` alone exits `4` ([DEC-090 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-090-clashes-caught-before-review.md#3-a-review-waits-for-each-change-ahead-it-clashes-with)). It names the pull request ahead, how long it has been ready, and each file the two clash in.
  - **The hold is read afresh.** Nothing records the hold, so each run reads the line again ([DEC-090 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-090-clashes-caught-before-review.md#6-a-hold-is-read-afresh-each-run)). The developer runs `land-work <N>` again once the pull request ahead lands.
  - **The clash is resolved once.** That run names the merge of the base. The developer merges the base into the branch, resolves the clash, and pushes ([DEC-090 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-090-clashes-caught-before-review.md#5-the-change-takes-in-the-base-once-at-its-next-step)). The path rejoins at step 1.
- **6e.** The change clashes with its base. The system runs no reviewer, names the merge to make, and exits `1` ([DEC-090 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-090-clashes-caught-before-review.md#3-a-review-waits-for-each-change-ahead-it-clashes-with)). The developer merges the base into the branch, resolves the clash, and pushes. The path rejoins at step 1.
- **6f.** The system cannot test the change for a clash, such as where it cannot read the line. The system says against what, and why, and the review goes on ([DEC-090 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-090-clashes-caught-before-review.md#3-a-review-waits-for-each-change-ahead-it-clashes-with)).
- **6g.** The developer lets a held change go first, with `--bypass-clash "<reason>"`. The system posts the reason in an [audit comment](../../../glossary.md#term-audit-comment--audit-comment) on the pull request ([DEC-090 point 7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-090-clashes-caught-before-review.md#7-a-person-may-let-a-held-change-go-first)). From then on, the change's place in line is just before the pull request it clashed with. The path goes on at step 6.
- **6h.** The branch holds two merges of the base, made since the change's place in line, that each resolved a clash. The change clashes a third time. The system stops, names each merge and the pull requests that brought its clash, and exits `12` ([DEC-090 point 8](../../../../../../.pkit/capabilities/project-management/decisions/DEC-090-clashes-caught-before-review.md#8-a-third-clash-stops-and-asks-the-person)). The developer decides how to go on, and `--bypass-clash "<reason>"` lets the change go on.
- **6i.** The project's settings set `clash_checks` to `false`. The system tests no change for a clash, and runs as before ([DEC-090 point 11](../../../../../../.pkit/capabilities/project-management/decisions/DEC-090-clashes-caught-before-review.md#11-a-project-may-turn-the-checks-off)).
- **6j.** An open pull request ahead in line clashes with the change, and is an idle change ([DEC-092 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-092-idle-changes-leave-line.md#1-an-idle-change)). The system turns it back into a draft, comments on it, and tests the change again without it ([DEC-092 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-092-idle-changes-leave-line.md#2-a-change-held-by-an-idle-change-sends-it-back-to-draft)). The path goes on at step 6.
- **6k.** One of a reviewer's several readings gives no review, such as one that does not finish. The system names that reading, and starts no merge ([DEC-106 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-106-readings-of-one-reviewer.md#3-the-readings-make-one-verdict)):
  - **Where another reading requests changes,** the system posts the verdict, with a `[block]` [finding](../../../../core/glossary.md#term-finding--finding) for the missing reading. The run ends as in 7a. No fix or [contest](../../../glossary.md#term-contest--contest) answers that finding.
  - **Where every other reading approves,** the system posts no verdict, prints what those readings found, and exits `6`.

  Either way, the next run takes every reading of that reviewer again.
- **6l.** The project's number or list of focuses for a reviewer cannot be read ([DEC-108 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-108-project-sets-the-focuses.md#5-what-cannot-be-read-stops-the-review)). An example is a list that names a focus no installed capability ships. The system names the file and the reviewer, and starts no merge:
  - **In the change's own copy,** the system runs no reviewer, and exits `2`. The developer mends the list, and the path rejoins at step 1.
  - **On the default branch,** the system runs every other reviewer, and exits `6`. The developer lands the change that mends the list as in 13c, past that one reviewer.
  - **On the default branch, where the lists as a whole cannot be read,** they name no reviewer. The system warns of them, and runs only the reviewers that have no focus from their capability or in the change's own list. Where any reviewer did not run, the system exits `6`. The developer lands the change that mends the lists as in 13c, past the reviewers that did not run.
- **6m.** The default branch cannot be read, so the system cannot tell what the project sets of its reviewers' readings. It runs no reviewer, says why, and exits `2` ([DEC-108 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-108-project-sets-the-focuses.md#3-the-default-branchs-copy-counts)).
- **6n.** The project's settings let agents merge without a person. The system also asks each reviewer whether the change weakens a check or lets agents do more. It asks too whether the change is of a kind that always waits for a person, such as a release ([DEC-109 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-109-merges-on-the-setting.md#4-two-questions-asked-in-the-brief)). It prints each reviewer's two answers, the merge authoriser still decides the merge, and the path goes on at step 7.
- **6o.** A reviewer asked as in 6n says that it could not review the change, and why. It has not refused the change, so the system posts no verdict for that reviewer ([DEC-109 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-109-merges-on-the-setting.md#3-who-reviews-and-what-comes-first)). The system prints the reason, starts no merge, and exits `6`. The use case ends.
- **6p.** An agent runs the command, in a session of the project's [harness](../../../../core/glossary.md#term-harness--harness). The system then holds the review to the [run slots](../../../glossary.md#term-run-slot--run-slot) free in the agent's clone ([DEC-082 point 7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-082-pace-of-subagents.md#7-a-seat-reads-its-pace-before-each-subagent-it-starts-and-the-commands-hold-the-agents-calls-to-it)). A person's own run at a terminal is held to no run slot.
  - **Fewer free run slots than reviews to run.** The system runs as many at once as there are free run slots, and the others in turn.
  - **No free run slot.** The system runs no reviewer, says so, and exits `6`, as `review-pr` alone exits `7`. The path rejoins at step 1 once a run slot is free.
- **7a.** A verdict requests changes, and holds a `[block]` finding the builder is to fix: one no [ruling](../../../glossary.md#term-ruling--ruling) for the builder names (7b to 7d). The system prints the first line of each `[block]` finding, and starts no merge ([DEC-028](../../../../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md)). Where other checks ran beside the review (4d), it also names each that has failed by then. The developer changes the work, and the path rejoins at step 1.
- **7b.** The builder contests a [judged block](../../../glossary.md#term-judged-block--judged-block) with `pkit pm contest-block <PR>` and its reason ([DEC-091 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-091-judged-blocks.md#2-a-fix-round-carries-it-and-the-builder-may-contest-it)). The system posts the contest on the pull request, naming the finding and the verdict's head ([DEC-091 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-091-judged-blocks.md#4-the-contest-and-the-ruling-are-kept-on-the-pull-request)).
- **7c.** No ruling names the contest. The system prints the contest beside the finding, starts no merge and exits `13`, waiting on the merge authoriser's ruling ([DEC-091 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-091-judged-blocks.md#5-a-ruling-for-the-builder-lands-through-the-landing-command-alone)). At their word, the developer posts the ruling with `pkit pm rule-contest <PR>`, and the path rejoins at step 1. Upheld, the finding stops the run as in 7a.
- **7d.** Each `[block]` finding of the verdict standing for the head is a judged block that a ruling, read at this run, rules for the builder. The system goes on, and at step 13 passes `done-work` its `--bypass-reviewer` for that reviewer, with each ruling's reason, as in 13c ([DEC-091 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-091-judged-blocks.md#5-a-ruling-for-the-builder-lands-through-the-landing-command-alone)). A run authorised up front stops ready where it did not find a ruling when it started. So does one authorised for an earlier head that covers this one (12a).
- **8a.** A `[person]` finding's verdict was posted while the run went on, or does not stand for the head. A run authorised up front stops ready, and merges nothing until the merge authoriser has seen the finding ([DEC-055 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#3-the-review-and-the-authorisation)).
- **8b.** The review ran beside other checks (4d). The system takes step 8 before it waits for them, so no stop in that wait hides a finding. It takes the step again after the wait, for a verdict posted during it ([DEC-055 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#3-the-review-and-the-authorisation)).
- **8c.** The review stops the run, as a verdict that requests changes does (7a). The system prints each `[person]` finding before it stops, and warns where it cannot read the verdicts ([DEC-055 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#3-the-review-and-the-authorisation)).
- **9a.** Another pull request landed an [anchor](../../../../core/glossary.md#term-anchor--anchor) on what the change modifies, and the change check fails on that merge. The system names each document the check fails on, merges nothing and exits `1` ([DEC-055 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#6-the-merge-as-it-would-land)). The developer merges the base into the branch, settles each finding, and pushes, and the path rejoins at step 1. Where the change check only warns, it fails nothing, and the system shows those documents and goes on.
- **9b.** The merge with the base as it stands conflicts. The system names each conflicting file, merges nothing and exits `1` ([DEC-055 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#6-the-merge-as-it-would-land)). The developer merges the base into the branch, resolves the conflicts, and pushes, and the path rejoins at step 1.
- **9c.** The pull request's description carries a list of the answers, which an earlier run wrote. The system removes the list before it stops ready, asks or merges. A start marker with no end marker draws a warning, and the description stays as it is ([DEC-065 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-065-answers-read-from-check.md#1-the-description-carries-no-list)).
- **9d.** A sentence in the description reads as a closing reference. The system refuses it, merges nothing and exits `1` ([DEC-065 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-065-answers-read-from-check.md#5-what-goes-with-the-list-and-what-stays)).
- **9e.** The merge with the base needs a program its head did not. Nobody named the head, and the system cannot show the two things 3a names. So the system asks or stops as in 3a and 3b ([DEC-067 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-067-heads-that-start-programs.md#3-what-a-head-from-elsewhere-gets)).
- **9f.** A [rule](../../../../core/glossary.md#term-rule--rule) the base accepted after the head left it binds on what the change alters. So the merge with the base requires a reviewer the head does not. The system names each such reviewer and the merge of the base, merges nothing and exits `1` ([DEC-064 point 8](../../../../../../.pkit/capabilities/project-management/decisions/DEC-064-base-merge-named.md#8-when-the-reviewers-the-merge-requires-are-read)). The developer merges the base into the branch and pushes, and the path rejoins at step 1.
- **9g.** A [check at the landing](../../../glossary.md#term-check-at-the-landing--check-at-the-landing) finds something the change added, ends with no result the system can read, or its [data point](../../../../core/glossary.md#term-data-point--data-point) does not resolve. The system prints a warning with what the merge authoriser is told ([DEC-089 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-089-landing-checks-slot.md#4-what-the-warning-shows)):
  - the tree the checks ran from
  - each failing finding, whole
  - a sentence saying the warning only slows this merge, and the project's own gate is what holds one

  At step 10 the command that merges also names the warning's digest, `--expect-warning <digest>`. A run authorised up front stops ready where its authorisation does not name that digest, and the warning never refuses the merge ([DEC-089 point 7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-089-landing-checks-slot.md#7-how-it-slows-the-merge)).
- **9h.** The head is from elsewhere, as in 3a, and the project has a check at the landing. The system asks at the start, whether or not the change check needs a program, so one word covers both. Where nobody names the head, the system runs no check at the landing. It warns of each as not run, as in 9g ([DEC-089 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-089-landing-checks-slot.md#3-how-the-landing-command-runs-it)).
- **12a.** The head is not the one the authorisation named. The system stops before it checks anything, unless each edit since that head lies in answer files the change adds. Then the authorisation covers the later head ([DEC-055 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#3-the-review-and-the-authorisation)).
- **12b.** An updated document has no sentence, or a later head leaves out of date what the authorised head did not. The system stops ready, and merges nothing ([DEC-065 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-065-answers-read-from-check.md#4-what-the-landing-command-prints)).
- **12c.** The change turns on the project's setting `sync_board.adds_with_no_terminal`, or the system cannot read whether it does. A run authorised up front stops ready, says what turning the setting on means, and merges nothing. The merge authoriser authorises the merge at a terminal, answering the question the system asks there ([project-management DEC-072 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-072-sync-gives-missing-cards.md#3-where-the-board-holds-the-state-it-adds-cards-only-in-a-run-at-a-terminal-or-with-the-projects-switch-on-and-reads-each-back)).
- **13a.** A required reviewer's latest verdict is missing or stale. The system refuses the merge, and lists each reviewer it still needs. It names `pkit pm review-pr <N>`, with the Task's number, to run them again ([DEC-028](../../../../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md)).

- **13b.** A [checkbox](../../../glossary.md#term-checkbox--checkbox) of an [issue](../../../glossary.md#term-issue--issue) the pull request closes is unticked. The system refuses the merge, listing each one ([DEC-007](../../../../../../.pkit/capabilities/project-management/decisions/DEC-007-checkbox-validation.md)). The use case ends.
- **13c.** The developer bypasses one required reviewer: `pkit pm done-work <N> --yes --bypass-reviewer <name> --bypass-reviewer-reason "<R>"`. The system posts the reason in an audit comment before the merge, and counts that reviewer as satisfied ([DEC-050](../../../../../../.pkit/capabilities/project-management/decisions/DEC-050-per-reviewer-override.md)).
- **13d.** The project's settings set `review.mode` to `human`. A person's approval counts in place of the verdicts: an approving review, a comment opening with `Approved`, or a [bypass](../../../glossary.md#term-bypass--bypass). `land-work` runs no reviewer ([DEC-027](../../../../../../.pkit/capabilities/project-management/decisions/DEC-027-review-modes.md)).
  - **Whose approval counts.** A review or a comment counts only from a user's account, and no review carrying a verdict's marker counts. Nor does an approval count from a registered reviewer agent's account, or from one the [backbone](../../../../core/glossary.md#term-backbone--backbone) cannot tell from the author. While an entry of the registered accounts has no spelling, no approval counts ([DEC-079 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-079-bots-are-no-person.md#3-only-a-persons-approval-counts-as-a-persons)).
  - **Who is asked.** `review-work` assigns as reviewers the developers the setting `review.human_review.reviewer_role` selects (DEC-027). It never asks the author, or a member the backbone cannot tell from the author. Nor does it ask a member whose entry names a bot's account or a reviewer agent's (DEC-079 point 3).
- **13e.** The [checks of waits](../../../glossary.md#term-checks-of-waits--checks-of-waits) are on, and a [wait](../../../glossary.md#term-wait--wait) of a closing Task's own is open, save one on an issue the pull request closes. The system refuses the merge, as it does a change resting on unfinished work no wait names (`UC-061` variant 7c). It refuses too a Task's change into any base but the [integration branch](../../../glossary.md#term-integration-branch--integration-branch) the Task names, or, where it names none, into an integration branch. No bypass clears these refusals (DEC-085 points [8](../../../../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#8-the-lifecycles-gates-read-the-waits) and [9](../../../../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#9-a-change-that-rests-on-unfinished-work-waits-on-it)).
- **13f.** The pull request merges into the default branch, and makes a [deferred build](../../../glossary.md#term-deferred-build--deferred-build) owed that no open issue's [build claim](../../../glossary.md#term-build-claim--build-claim) names. The system refuses the merge as `review-work` refuses the change (`UC-061` variant 7d), and neither a bypass nor `--force` clears the refusal. It reads the head and the base at the merge, so a deferred build a later commit makes owed is refused too ([DEC-087 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#4-a-change-that-makes-a-deferred-build-owed-is-refused-while-it-is-unclaimed)). The use case ends.
- **13g.** Just before the merge, the system tests the change for a clash again ([DEC-090 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-090-clashes-caught-before-review.md#4-a-merge-waits-too)). So it catches a pull request ahead that changed after the review. `done-work` and `merge-pr` make the same test, each with exit codes of its own.
  - **A clash with a pull request ahead** holds the merge, and the system exits `10`, as in 6d. Where that pull request is an idle change, the system returns it to draft, as in 6j.
  - **A clash with the base** refuses the merge, and the system exits `1`.
  - **A test the system cannot make** stops the merge, and the system exits `11`.
- **14a.** The base merges through a merge queue. The backbone queues the pull request pinned to the head, and the system waits for the queue to merge it ([ADR-061](../../../../../architecture/decisions/ADR-061-hosting-service-acts-in-the-backbone.md)). Where the pull request still waits in the queue when the wait ends, or at once under `--no-wait`, the system exits `4`. A later run completes what follows the merge, once the queue has merged the pull request.
- **14b.** The system reads the pull request open at another head while it waits for the queue (14a). The system has the backbone take the pull request out of the queue, runs nothing that follows a merge, and exits `3` ([DEC-026](../../../../../../.pkit/capabilities/project-management/decisions/DEC-026-work-ownership-lifecycle.md) and `pr_merge.py`). The system's last line says how that went:
  - **Taken out.** Nothing merged, and the path rejoins at step 1 for the new head.
  - **Merged first.** The queue merged the pull request before it could be taken out, so the merge may hold commits nobody checked. The system names the head the pull request merged at. GitHub still closes each issue the pull request closes, where the base is the default branch, though the system moves none of them to Done. The use case ends, and a later run completes what follows the merge, whether or not anyone has looked at it (#3351).
  - **Not known to be out.** Taking the pull request out failed, or whether that worked is not known. So the pull request may still merge. The system says so, and how to take it out by hand. The use case ends.
- **14c.** The system first reads the moved head after the pull request merged, and warns, naming that head and the head the [merge gate](../../../glossary.md#term-merge-gate--merge-gate) judged. The system then moves to Done, and closes, each issue the pull request closes, as in step 14. So whether anything that follows such a merge runs turns on when the system first reads the moved head (`pr_merge.py` and #3351). The use case ends with only the minimal guarantees holding, since the merge may hold commits nobody checked.
- **14d.** The pull request's head moves, and the system exits `4` (14a) before it reads the moved head. Nothing takes the pull request out, so the queue may merge the later head, with commits nobody checked ([DEC-026](../../../../../../.pkit/capabilities/project-management/decisions/DEC-026-work-ownership-lifecycle.md)). A later run then completes what follows the merge, and compares no heads (`done-work.py` and #3351). The use case ends with only the minimal guarantees holding.

**Postconditions:** The [pull request](../../../../core/glossary.md#term-pull-request--pull-request) merged at the [head](../../../../core/glossary.md#term-head--head) the [merge gate](../../../glossary.md#term-merge-gate--merge-gate) judged, with a standing approval from each [required reviewer](../../../glossary.md#term-required-reviewer--required-reviewer). Each [issue](../../../glossary.md#term-issue--issue) it closed is in Done.

**Minimal guarantees:**

- A [verdict](../../../glossary.md#term-verdict--verdict) that is missing or cannot be read never satisfies the [merge gate](../../../glossary.md#term-merge-gate--merge-gate) ([DEC-028](../../../../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md)).
- Only a comment that carries the verdict's marker counts as a verdict (DEC-028).
- An approval stands only while the developer changes nothing its [reviewer](../../../../core/glossary.md#term-reviewer--reviewer) checks. A commit the [system](../../../../core/glossary.md#term-system--system) cannot read makes it stale (DEC-028).
- Where the [required reviewers](../../../glossary.md#term-required-reviewer--required-reviewer) cannot be worked out, nothing merges on part of them ([DEC-032 point D5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-032-conditional-reviewer-requirements.md#d5--activation-is-install-driven-the-resolved-set-is-recomputed-at-gate-time)).
- The merge is pinned to the [head](../../../../core/glossary.md#term-head--head) the gate judged, so a push after the gate fails a direct merge (DEC-028).
- On a push while the system waits for a merge queue, the system takes the [pull request](../../../../core/glossary.md#term-pull-request--pull-request) out of the queue. The queue may merge it first, so commits nobody checked may merge. The system says so where the queue merged it, or may still merge it. After the system exited `4`, nothing takes the pull request out ([DEC-026](../../../../../../.pkit/capabilities/project-management/decisions/DEC-026-work-ownership-lifecycle.md)).
- Nothing merges through `land-work` without an [authorisation](../../../glossary.md#term-authorisation--authorisation) for that head, given at a terminal or by `--yes` with `--expect-head` ([DEC-055 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#3-the-review-and-the-authorisation) and [REQ-042](../../../requirements/functional/REQ-042-held-moves-authorised.md)). The one exception is a later head that a merge queue merges, as in 14b to 14d (DEC-026 and [DEC-055 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#5-what-this-does-not-verify)).
- A head starts no program where the system cannot show that the head lies in the [base](../../../../core/glossary.md#term-base--base)'s own repository and holds no [builder agent](../../../glossary.md#term-builder-agent--builder-agent)'s commit. Only a person at a terminal, naming the head for one run, makes an exception, and no flag does ([DEC-067](../../../../../../.pkit/capabilities/project-management/decisions/DEC-067-heads-that-start-programs.md)).
- `done-work`, as in variant 13c, pins its merge or its enqueue to the head its gate read (DEC-028 and DEC-055 point 5). A merge queue may still merge a later head, as in 14b to 14d (DEC-026).
