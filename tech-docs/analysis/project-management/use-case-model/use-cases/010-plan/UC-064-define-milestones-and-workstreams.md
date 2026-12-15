---
id: UC-064
title: Define the Milestones and workstreams the work falls into, and roll a date-based Milestone forward
status: active
actor: ACT-planner
other-actors:
  - core:ACT-ai-agent
  - core:ACT-operator
requirements:
  - REQ-040
  - REQ-041
shortfalls:
  - at: 4
    issue: "#1939"
    record: project-management:DEC-016
  - at: 9
    issue: "#1939"
    record: project-management:DEC-016
  - at: "11a"
    issue: "#1939"
    record: project-management:DEC-016
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/project-management/scripts/create-milestone.py
        - .pkit/capabilities/project-management/scripts/close-milestone.py
        - .pkit/capabilities/project-management/scripts/set-pool.py
        - .pkit/capabilities/project-management/scripts/_lib/milestone.py
        - .pkit/capabilities/project-management/scripts/_lib/pools.py
        - .pkit/capabilities/project-management/scripts/_lib/board_answer.py
        - .pkit/capabilities/project-management/scripts/_lib/board_fields.py
        - .pkit/capabilities/project-management/scripts/_lib/board_status.py
        - .pkit/capabilities/project-management/scripts/edit-issue.py
        - .pkit/capabilities/project-management/scripts/add-workstream.py
        - .pkit/capabilities/project-management/scripts/edit-workstream.py
        - .pkit/capabilities/project-management/scripts/rename-workstream.py
        - .pkit/capabilities/project-management/scripts/merge-workstream.py
        - .pkit/capabilities/project-management/scripts/split-workstream.py
        - .pkit/capabilities/project-management/scripts/remove-workstream.py
        - .pkit/capabilities/project-management/scripts/_lib/workstreams.py
        - .pkit/capabilities/project-management/scripts/_lib/workstream_sync.py
        - .pkit/capabilities/project-management/scripts/_lib/membership.py
        - .pkit/capabilities/project-management/scripts/_lib/bootstrap_gate.py
        - .pkit/capabilities/project-management/schemas/time-containers.yaml
        - .pkit/capabilities/project-management/schemas/workstreams.schema.json
      record:
        - project-management:DEC-012
        - project-management:DEC-016
        - project-management:DEC-018
        - project-management:DEC-021
        - project-management:DEC-003
        - project-management:DEC-046
        - project-management:DEC-051
        - project-management:DEC-058#3
        - project-management:DEC-061#2
        - project-management:DEC-061#6
        - project-management:DEC-061#7
        - project-management:DEC-061#9
        - COR-017
        - COR-021
        - COR-039
        - ADR-034#1
        - COR-013
        - COR-024
        - COR-044#2
        - COR-057#5
        - COR-068
        - COR-028
        - PRJ-004
        - ADR-063
        - ADR-074#5
        - ADR-074#6
        - ADR-096#2
      artefact:
        - ACT-planner
        - REQ-040
        - REQ-041
---

# UC-064 — Define the Milestones and workstreams the work falls into, and roll a date-based Milestone forward

**Goal:** Define the Milestones and long-lived workstreams the work falls into, and have a date-based Milestone roll its open work forward when it closes.

**Other actors:**

- **AI agent** (`core:ACT-ai-agent`): runs the commands for the planner, and lists a [Milestone](../../../glossary.md#term-milestone--milestone)'s open issues for the planner to triage before its due date ([DEC-016](../../../../../../.pkit/capabilities/project-management/decisions/DEC-016-time-bound-containers.md)).
- **Operator** (`core:ACT-operator`): is asked before a command changes a repository other than the session's own, so no such write happens silently ([core:REQ-012](../../../../core/requirements/functional/REQ-012-ask-before-another-repository.md)).

**Preconditions:** None.

**Assumptions:**

- The [project](../../../../core/glossary.md#term-project--project) has project-management installed, and the CLI registers `pkit pm` and its commands ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md) and [COR-021](../../../../../../.pkit/decisions/core/COR-021-capability-command-dispatch.md)).

**Trigger:** The planner plans a [Milestone](../../../glossary.md#term-milestone--milestone) or a [workstream](../../../glossary.md#term-workstream--workstream), or a Milestone reaches its due date.

**Main path:**

1. The planner declares the [project](../../../../core/glossary.md#term-project--project)'s [Milestone categories](../../../glossary.md#term-milestone-category--milestone-category) in the [capability](../../../../core/glossary.md#term-capability--capability)'s settings. Each has its title format, its default [close trigger](../../../glossary.md#term-close-trigger--close-trigger) and what it means ([DEC-016](../../../../../../.pkit/capabilities/project-management/decisions/DEC-016-time-bound-containers.md)).
2. The planner creates a [Milestone](../../../glossary.md#term-milestone--milestone): `pkit pm create-milestone <category> --name "<name>" --due-on <date>`.
3. At its entry, the [system](../../../../core/glossary.md#term-system--system) checks the project's prerequisites, and that whoever runs the command is a member where the team keeps a list ([REQ-041](../../../requirements/functional/REQ-041-gates-before-writing.md)). Wherever GitHub names a user's account the command runs as, that account is whoever runs the command, not the person an agent works for. The system then checks that the repository it would write in is the session's own, and asks the operator where it is another ([core:REQ-012](../../../../core/requirements/functional/REQ-012-ask-before-another-repository.md)).
4. The system checks that the category is declared, and builds the title from its format. Where the format holds a number, the system numbers the Milestone after the last of its category (DEC-016).

> [!WARNING]
> **Not built yet:** `create-milestone` refuses a format that holds no number. DEC-016 decides that a Milestone's number is optional, and #1939 tracks it.

5. The system creates the Milestone, its description opening with `Close trigger: <trigger>`, and prints `[ok] created: <url>` (DEC-016).
6. The planner adds a [workstream](../../../glossary.md#term-workstream--workstream): `pkit pm add-workstream <slug> --name "<name>" --description "<text>"`. The system runs the checks of step 3. It writes a workstream only with the planner's [consent](../../../../core/glossary.md#term-consent--consent), at the terminal or by `--yes` (`add-workstream.py`).
7. The system checks the slug and each attribute against what [project-management DEC-018](../../../../../../.pkit/capabilities/project-management/decisions/DEC-018-workstream-taxonomy-and-lifecycle.md) decides of their form, and writes the workstream into the project's workstreams file. It creates the label `workstream:<slug>`, or adds the workstream to the board's field where a board carries the [classification axis](../../../glossary.md#term-classification-axis--classification-axis) (DEC-018).
8. Work is filed into the Milestone and the workstream, as `UC-060` and `UC-063` describe.
9. A few days before a date-based Milestone's due date, the agent lists its open issues for the planner to triage (DEC-016).

> [!WARNING]
> **Not built yet:** nothing reads `pre_close_triage_lead_days`, and nothing lists the open issues. DEC-016 decides that the triage is offered before the due date, and #1939 tracks it.

10. Once the due date has passed, the planner closes the Milestone: `pkit pm close-milestone <M>`. The system runs the checks of step 3. It closes the Milestone only with the planner's consent, at the terminal or by `--yes` (`close-milestone.py`).
11. The system reads the close trigger, and finds the Milestone's issues. A date-based Milestone closes whether issues are still open or not (DEC-016).
12. The system finds where the open issues roll forward to. That is the Milestone the description names as `Rollforward target:`, or else the next open one of its category (DEC-016). Where the [topology](../../../glossary.md#term-topology--topology) declares [pools](../../../glossary.md#term-pool--pool), the next is sought within the closing Milestone's pool ([DEC-061 point 7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#7-closing-a-milestone-rolls-its-open-tasks-forward-within-its-pool)). A Milestone in no pool then rolls into one in no pool.
13. The system closes the Milestone, with a line that records its trigger and what rolled forward. It moves each open [issue](../../../glossary.md#term-issue--issue) to the target, each with an [audit comment](../../../glossary.md#term-audit-comment--audit-comment), and keeps each issue's state. It prints `[ok] rolled <n> open child issue(s) forward to <target>` (DEC-016).

**Variants:**

- **2a.** The planner passes `--dry-run` to any of these commands. The [system](../../../../core/glossary.md#term-system--system) makes its checks, prints what it would create, edit or move, and writes nothing. The use case ends.
- **2b.** The planner puts the new [Milestone](../../../glossary.md#term-milestone--milestone) into a [pool](../../../glossary.md#term-pool--pool): `--pool <name>`. The system refuses a pool that the [topology](../../../glossary.md#term-topology--topology) does not declare. It writes the `Pool: <name>` line only with the planner's [consent](../../../../core/glossary.md#term-consent--consent), at the terminal or by `--yes`, logged in the description ([DEC-061 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#6-putting-work-into-a-pool-is-the-persons-act)). With no terminal and no `--yes`, it refuses and creates nothing.
- **2c.** The planner sets or clears an open Milestone's pool: `pkit pm set-pool <M> <pool>`, or `pkit pm set-pool <M> --clear`. The system asks for consent as in variant 2b, and reads the description again right before it writes. It replaces the `Pool:` line, never adds a second, and logs the edit in the description ([DEC-061 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#2-a-milestone-joins-a-pool-by-a-line-in-its-description)).
- **3a.** The [project](../../../../core/glossary.md#term-project--project) does not meet the prerequisites, whoever runs the command is no member, or the operator declines a write in another repository. The system refuses and writes nothing ([REQ-041](../../../requirements/functional/REQ-041-gates-before-writing.md) and [core:REQ-012](../../../../core/requirements/functional/REQ-012-ask-before-another-repository.md)). The use case ends.
- **4a.** The [Milestone category](../../../glossary.md#term-milestone-category--milestone-category) is not declared, or the project declares none. The system refuses, names the declared categories, and creates nothing ([DEC-016](../../../../../../.pkit/capabilities/project-management/decisions/DEC-016-time-bound-containers.md)). The use case ends.
- **4b.** A Milestone of that title exists. The system refuses, and asks for `--number` (`create-milestone.py`). The use case ends.
- **6a.** This command, or a command of 7b to 7e, runs with no terminal and no `--yes`, so nobody can give consent. The system refuses, names the command to run with `--yes`, and writes nothing (`add-workstream.py`). The use case ends.
- **7a.** The slug is malformed, or a [workstream](../../../glossary.md#term-workstream--workstream) of that slug exists. The system refuses, and writes nothing ([DEC-018](../../../../../../.pkit/capabilities/project-management/decisions/DEC-018-workstream-taxonomy-and-lifecycle.md)). The use case ends.
- **7b.** The planner renames a workstream: `pkit pm rename-workstream <old> <new>`. The system checks the new slug, and the old and the new label or board option, before it changes anything. Where both exist, it refuses and changes nothing. Otherwise it renames the label or board option first, then renames the entry, so the workstream's issues carry the new label or board option ([DEC-018](../../../../../../.pkit/capabilities/project-management/decisions/DEC-018-workstream-taxonomy-and-lifecycle.md)).
- **7c.** The planner merges workstreams: `pkit pm merge-workstream --survivor <S> <L>`. The system counts the issues of each workstream it removes, and moves them to the survivor. It rewrites the references to the removed workstreams, and deletes their labels or board options ([DEC-018](../../../../../../.pkit/capabilities/project-management/decisions/DEC-018-workstream-taxonomy-and-lifecycle.md)).
- **7d.** The planner splits a workstream: `pkit pm split-workstream --source <S> --into <A> --into <B>`. The system adds the new workstreams, and asks of each [issue](../../../glossary.md#term-issue--issue) of the source which one it moves to ([DEC-018](../../../../../../.pkit/capabilities/project-management/decisions/DEC-018-workstream-taxonomy-and-lifecycle.md)). Where the system cannot ask, it takes the values `--assign` and `--default` give, and refuses while an issue has none (`split-workstream.py`).
- **7e.** The planner removes a workstream: `pkit pm remove-workstream <slug>`. The system refuses while any issue carries it, on whatever part of GitHub carries the `workstream` [classification axis](../../../glossary.md#term-classification-axis--classification-axis). Otherwise it asks the planner to type the slug, removes the entry and deletes the label ([DEC-018](../../../../../../.pkit/capabilities/project-management/decisions/DEC-018-workstream-taxonomy-and-lifecycle.md)).
- **7f.** A board carries the workstream, and holds a card the system cannot count that may hold a workstream 7c, 7d or 7e would remove. Such a card holds a [state issue](../../../glossary.md#term-state-issue--state-issue) ([DEC-058 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#3-it-sits-outside-the-work-hierarchy-and-the-lifecycle)), or an issue in a repository `gh` may not read. The system refuses and changes nothing: in 7c and 7d, deleting the workstream's board option would clear that card's value unseen ([ADR-096 point 2](../../../../../architecture/decisions/ADR-096-board-did-not-answer.md#2-a-read-that-is-not-whole-answers-nothing)). In 7e, the system's count of the issues that carry the workstream leaves that card out (`remove-workstream.py`), and `--force` removes the workstream anyway ([DEC-046](../../../../../../.pkit/capabilities/project-management/decisions/DEC-046-override-flag-convention.md)).
- **10a.** The command runs with no terminal and no `--yes`, so nobody can give consent. The system refuses, names the command to run with `--yes`, and closes and moves nothing (`close-milestone.py`). The use case ends.
- **11a.** The Milestone's description holds no [close trigger](../../../glossary.md#term-close-trigger--close-trigger). The system infers one, date-based where the Milestone has a due date, and warns. It offers to write the trigger into the description ([DEC-016](../../../../../../.pkit/capabilities/project-management/decisions/DEC-016-time-bound-containers.md)).

> [!WARNING]
> **Not built yet:** `close-milestone` prints `(inferred)` beside the trigger, and neither warns nor offers to write it. DEC-016 decides that it warns and offers, and #1939 tracks it.

- **11b.** A content-based Milestone, or one marked `either` before its due date, still holds open issues. The system refuses to close it, and closes nothing ([DEC-016](../../../../../../.pkit/capabilities/project-management/decisions/DEC-016-time-bound-containers.md)). The use case ends.
- **11c.** The planner passes `--force` on such a Milestone. The system warns, and closes it, with its open issues left in it ([DEC-046](../../../../../../.pkit/capabilities/project-management/decisions/DEC-046-override-flag-convention.md)). Where the topology declares pools, the system names each [Task](../../../glossary.md#term-task--task) in Backlog or In Progress that the close leaves in no pool ([DEC-061 point 7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#7-closing-a-milestone-rolls-its-open-tasks-forward-within-its-pool)).
- **11d.** No issue under the Milestone is open. The system closes it, and rolls nothing forward ([DEC-016](../../../../../../.pkit/capabilities/project-management/decisions/DEC-016-time-bound-containers.md)). The use case ends.
- **11e.** The close of variant 11c leaves Tasks in no pool, and the project's [substrate map](../../../glossary.md#term-substrate-map--substrate-map) binds the state to the board. The system reads those Tasks' cards, and each repository's fixed page of recent issues only as a sign `gh` reads the board ([ADR-074 point 6](../../../../../architecture/decisions/ADR-074-board-carried-state-read.md#6-a-command-reads-the-cards-of-the-issues-it-acts-on-and-others-only-to-find-a-sign-that-the-board-answered-or-where-it-acts-on-the-whole-board-to-learn-from-its-walk-where-its-own-repositorys-open-issues-stand-refinement-per-adr-096-and-project-managementdec-072)). It names each Task its card does not place, with why ([DEC-051 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-051-axis-carriage-activation.md#6-a-board-carried-state-is-read-from-the-boards-status-and-never-guessed)). Where the board cannot be read, the system says so in place of the list, and closes the Milestone all the same.
- **12a.** No Milestone of the category comes next, or more than one could. The system refuses, moves and closes nothing, and asks for `--target` (`close-milestone.py`). The planner runs the command again with it, and the path rejoins at step 10.
- **12b.** The `Rollforward target:` line, or `--target`, names a Milestone in another pool than the closing one's. The system names that Milestone and its pool in the close's consent prompt, so the planner's consent covers the move ([DEC-061 point 7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#7-closing-a-milestone-rolls-its-open-tasks-forward-within-its-pool)).
- **12c.** The system cannot read the topology in full, so it takes each Milestone's `Pool:` line to stand ([DEC-061 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#6-putting-work-into-a-pool-is-the-persons-act)). It rolls to the next Milestone of the category only where its line names the closing one's pool, or neither names one. Otherwise it refuses as in variant 12a. Where variant 12b's target is in another pool by its line, the consent prompt names that pool and says the pools could not be read.
- **13a.** A move of an issue fails. The system has closed the Milestone, names the issues it did not move, and exits `4`. Running the command again finishes the moves, to the target it recorded (`close-milestone.py`).

**Postconditions:** The [Milestones](../../../glossary.md#term-milestone--milestone) and [workstreams](../../../glossary.md#term-workstream--workstream) the planner defined exist, and the [project](../../../../core/glossary.md#term-project--project)'s workstreams file holds each workstream. A closed date-based Milestone holds its closed issues, and its open ones are in the next, of its [pool](../../../glossary.md#term-pool--pool) where the [topology](../../../glossary.md#term-topology--topology) declares pools.

**Minimal guarantees:**

- A [Milestone](../../../glossary.md#term-milestone--milestone) whose [close trigger](../../../glossary.md#term-close-trigger--close-trigger) has not fired never closes with open issues, unless the planner passes `--force` ([DEC-016](../../../../../../.pkit/capabilities/project-management/decisions/DEC-016-time-bound-containers.md) and [DEC-046](../../../../../../.pkit/capabilities/project-management/decisions/DEC-046-override-flag-convention.md)).
- Rolling an [issue](../../../glossary.md#term-issue--issue) forward never changes its state in the [issue lifecycle](../../../glossary.md#term-issue-lifecycle--issue-lifecycle) (`edit-issue.py`).
- A rollforward that stops part-way is finished by running the same command again (`close-milestone.py`).
