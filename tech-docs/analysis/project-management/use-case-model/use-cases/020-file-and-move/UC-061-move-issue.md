---
id: UC-061
title: Move my issue through its lifecycle, each move checked
status: active
actor: core:ACT-developer
other-actors:
  - core:ACT-ai-agent
  - core:ACT-operator
requirements:
  - REQ-040
  - REQ-041
  - REQ-042
after:
  - [UC-060, UC-063, UC-083]
shortfalls:
  - at: 4
    issue: "#756"
    record: project-management:DEC-052
  - at: 7
    issue: "#1761"
    record: project-management:DEC-013
  - at: "1a"
    issue: "#1938"
    record: COR-004
  - at: "7a"
    issue: "#1215"
    record: project-management:DEC-007
  - at: "5b"
    issue: "#2305"
    record: project-management:DEC-075
  - at: "5d"
    issue: "#2305"
    record: project-management:DEC-075
  - at: "5e"
    issue: "#2305"
    record: project-management:DEC-075
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/project-management/scripts/promote-issue.py
        - .pkit/capabilities/project-management/scripts/start-work.py
        - .pkit/capabilities/project-management/scripts/review-work.py
        - .pkit/capabilities/project-management/scripts/move-issue.py
        - .pkit/capabilities/project-management/scripts/sync-board.py
        - .pkit/capabilities/project-management/scripts/_lib/board_status.py
        - .pkit/capabilities/project-management/scripts/close-issue.py
        - .pkit/capabilities/project-management/scripts/comment-issue.py
        - .pkit/capabilities/project-management/scripts/_lib/composed_move.py
        - .pkit/capabilities/project-management/scripts/_lib/checkbox_gate.py
        - .pkit/capabilities/project-management/scripts/_lib/move_journal.py
        - .pkit/capabilities/project-management/scripts/_lib/audit.py
        - .pkit/capabilities/project-management/scripts/_lib/hooks.py
        - .pkit/capabilities/project-management/scripts/_lib/instance_claims.py
        - .pkit/capabilities/project-management/scripts/_lib/friction_answers.py
        - .pkit/capabilities/project-management/scripts/_lib/head_programs.py
        - .pkit/capabilities/project-management/scripts/_lib/membership.py
        - .pkit/capabilities/project-management/scripts/_lib/bootstrap_gate.py
        - .pkit/capabilities/project-management/schemas/workflow.yaml
        - .pkit/capabilities/project-management/skills/pm/transition-state.md
        - .pkit/capabilities/project-management/scripts/_lib/wait_gates.py
        - .pkit/capabilities/project-management/scripts/_lib/change_waits.py
        - .pkit/capabilities/project-management/scripts/_lib/build_claims.py
        - .pkit/capabilities/project-management/scripts/_lib/change_claims.py
        - .pkit/capabilities/project-management/scripts/_lib/claim_closes.py
        - .pkit/capabilities/project-management/scripts/_lib/idle_gate.py
        - .pkit/capabilities/project-management/scripts/_lib/idle_changes.py
      record:
        - project-management:DEC-013
        - project-management:DEC-006
        - project-management:DEC-007
        - project-management:DEC-061#5
        - project-management:DEC-061#6
        - project-management:DEC-061#9
        - project-management:DEC-062#5
        - project-management:DEC-051#6
        - project-management:DEC-008
        - project-management:DEC-014
        - project-management:DEC-021
        - project-management:DEC-003
        - project-management:DEC-024
        - project-management:DEC-026
        - project-management:DEC-031
        - project-management:DEC-033
        - project-management:DEC-034
        - project-management:DEC-035#4
        - project-management:DEC-046#1
        - project-management:DEC-049
        - project-management:DEC-052
        - project-management:DEC-067#1
        - project-management:DEC-067#3
        - project-management:DEC-067#4
        - project-management:DEC-075
        - project-management:DEC-076#4
        - project-management:DEC-076#6
        - COR-004
        - COR-017
        - COR-021
        - COR-033
        - COR-039
        - ADR-034#1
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
        - COR-013
        - COR-024
        - COR-044#2
        - COR-057#5
        - COR-068
        - COR-028
        - PRJ-004
        - ADR-063
        - ADR-074#1
        - project-management:DEC-085#8
        - project-management:DEC-085#9
        - project-management:DEC-094#1
        - project-management:DEC-094#2
        - project-management:DEC-087#2
        - project-management:DEC-087#4
        - project-management:DEC-087#5
        - software-engineering:DEC-020#7
        - software-engineering:DEC-015#4
        - COR-076#4
        - COR-076#5
      artefact:
        - REQ-040
        - REQ-041
        - REQ-042
---

# UC-061 — Move my issue through its lifecycle, each move checked

**Goal:** Move my issue through its lifecycle, with each move checked and the moves that need my authorisation never made without it.

**Other actors:**

- **AI agent** (`core:ACT-ai-agent`): moves the [issue](../../../glossary.md#term-issue--issue) for the developer, through the `pm` [skill](../../../../core/glossary.md#term-skill--skill)'s `transition-state.md`. It makes on its own only the moves the [issue lifecycle](../../../glossary.md#term-issue-lifecycle--issue-lifecycle) leaves to it ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)).
- **Operator** (`core:ACT-operator`): is asked before a command moves an issue of a repository other than the session's own, so no such move happens silently ([core:REQ-012](../../../../core/requirements/functional/REQ-012-ask-before-another-repository.md)).

**Preconditions:** **From [UC-060](UC-060-file-task.md), [UC-063](../010-plan/UC-063-plan-intent.md) or [UC-083](../040-work-in-parallel/UC-083-plan-across-scopes.md):** The [issue](../../../glossary.md#term-issue--issue) is filed.

**Assumptions:**

- The [project](../../../../core/glossary.md#term-project--project) has project-management installed, and the CLI registers `pkit pm` and its commands ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md) and [COR-021](../../../../../../.pkit/decisions/core/COR-021-capability-command-dispatch.md)).
- The [backbone](../../../../core/glossary.md#term-backbone--backbone)'s [process](../../../../core/glossary.md#term-process--process) engine reads where the [issue](../../../glossary.md#term-issue--issue) stands, checks each move against the [issue lifecycle](../../../glossary.md#term-issue-lifecycle--issue-lifecycle)'s definition, and [journals](../../../glossary.md#term-journal--journal) the move ([COR-033](../../../../../../.pkit/decisions/core/COR-033-process-substrate.md)). Where the engine cannot run, the commands read where the issue stands themselves, and warn that the move was not journaled ([DEC-033](../../../../../../.pkit/capabilities/project-management/decisions/DEC-033-rebind-issue-lifecycle-onto-process-substrate.md)).

**Trigger:** The developer takes up an [issue](../../../glossary.md#term-issue--issue) that is filed, or decides that it will not be done.

**Main path:**

1. The developer schedules the [issue](../../../glossary.md#term-issue--issue): `pkit pm promote-issue <N> --reason "<R>"`, with `--milestone <M>` where the [project](../../../../core/glossary.md#term-project--project) uses [Milestones](../../../glossary.md#term-milestone--milestone) ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md) and [DEC-026](../../../../../../.pkit/capabilities/project-management/decisions/DEC-026-work-ownership-lifecycle.md)).
2. At its entry, the [system](../../../../core/glossary.md#term-system--system) checks the project's prerequisites, and that whoever runs the command is a member where the team keeps a list ([REQ-041](../../../requirements/functional/REQ-041-gates-before-writing.md)). Wherever GitHub names a user's account the command runs as, that account is whoever runs the command, not the person an agent works for. The system then checks that the repository it would write in is the session's own, and asks the operator where it is another ([core:REQ-012](../../../../core/requirements/functional/REQ-012-ask-before-another-repository.md)).
3. The system checks that the [issue lifecycle](../../../glossary.md#term-issue-lifecycle--issue-lifecycle) declares the move from Todo to Backlog for the issue's type. It checks too that the issue's body holds no placeholder of its template (DEC-006 and [DEC-031](../../../../../../.pkit/capabilities/project-management/decisions/DEC-031-reject-unauthored-placeholder-bodies.md)).
4. Unless the project turns [audit comments](../../../glossary.md#term-audit-comment--audit-comment) off, the system posts the reason in an audit comment that names the move, before the move ([DEC-014](../../../../../../.pkit/capabilities/project-management/decisions/DEC-014-validation-severity-model.md)). It then moves the issue to Backlog, and attaches the Milestone. Where the project keeps a [journal](../../../glossary.md#term-journal--journal), the move goes into it with its reason ([DEC-049](../../../../../../.pkit/capabilities/project-management/decisions/DEC-049-audit-journal-model.md)).

> [!WARNING]
> **Not built yet:** the audit comment says why the check was bypassed, and names no move. [DEC-052](../../../../../../.pkit/capabilities/project-management/decisions/DEC-052-comment-house-style.md) decides that the comment of a move names the move it made, and #756 tracks it.

5. The system runs the [cascade](../../../glossary.md#term-cascade--cascade). Each issue above that is behind is brought forward, one declared move at a time (DEC-006). Where a journal is kept, each move goes into it with its cause.
6. The developer starts the work: `pkit pm start-work <N>`. The system cuts the issue's branch, assigns the developer, and moves the issue to In Progress, a move the issue lifecycle leaves to the agent. The cascade runs as in step 5 (DEC-006 and DEC-026).
7. Once the [change](../../../../core/glossary.md#term-change--change) is ready, the developer runs `pkit pm review-work <N>`. The system checks the [pull request](../../../../core/glossary.md#term-pull-request--pull-request)'s title against its conventions, and opens the pull request or marks a draft ready ([DEC-013](../../../../../../.pkit/capabilities/project-management/decisions/DEC-013-branch-and-pr-conventions.md)). It moves the [Task](../../../glossary.md#term-task--task) to Review (DEC-026).

> [!WARNING]
> **Not built yet:** `review-work` checks no title. DEC-013 decides that the title is checked as the pull request opens, and #1761 tracks it.

**Variants:**

- **1a.** The developer passes `--dry-run` to any of these commands. The [system](../../../../core/glossary.md#term-system--system) makes its checks, names each move it would make and each [lifecycle hook](../../../glossary.md#term-lifecycle-hook--lifecycle-hook) that would run, and writes nothing ([COR-004](../../../../../../.pkit/decisions/core/COR-004-cli-surface.md)). The use case ends.

> [!WARNING]
> **Not built yet:** the dry runs of `promote-issue`, `start-work` and `review-work` name neither the [cascade](../../../glossary.md#term-cascade--cascade)'s moves nor the lifecycle hooks that would run. That of `close-issue` lists no lifecycle hook. COR-004 decides that a dry run names each edit a run would make, and #1938 tracks it.

- **1b.** The developer gives no reason. `promote-issue` refuses before it writes, and the use case ends ([DEC-014](../../../../../../.pkit/capabilities/project-management/decisions/DEC-014-validation-severity-model.md)).
- **1c.** The [issue](../../../glossary.md#term-issue--issue) is past Todo already. The system says so, and changes nothing (`promote-issue.py`).
- **2a.** The [project](../../../../core/glossary.md#term-project--project) does not meet the prerequisites, whoever runs the command is no member, or the operator declines a move in another repository. The system refuses and writes nothing ([REQ-041](../../../requirements/functional/REQ-041-gates-before-writing.md) and [core:REQ-012](../../../../core/requirements/functional/REQ-012-ask-before-another-repository.md)). The use case ends.
- **3a.** The [issue lifecycle](../../../glossary.md#term-issue-lifecycle--issue-lifecycle) declares no such move for the issue's type, such as Review for an [EPIC](../../../glossary.md#term-epic--epic). The system refuses, naming the moves the issue lifecycle declares, and writes nothing ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)). The use case ends.
- **3b.** The issue's body still holds a placeholder of its template. The system refuses the move until the body is written ([DEC-031](../../../../../../.pkit/capabilities/project-management/decisions/DEC-031-reject-unauthored-placeholder-bodies.md)). The use case ends.
- **3c.** The issue was put under a parent its type may not sit under, such as another [Task](../../../glossary.md#term-task--task), before such a parent was refused. The system refuses the move, names the re-parent that mends it, `pkit pm set-field <N> --parent <M>`, and writes nothing (`move-issue.py`). The use case ends.
- **3d.** As in variant 3c, but the move is to Done, after the Task's [pull request](../../../../core/glossary.md#term-pull-request--pull-request) merged. The system warns, and makes the move, since the merge is made.
- **4a.** The project keeps a Projects v2 board, and its [substrate map](../../../glossary.md#term-substrate-map--substrate-map) carries the state off it. With each move, the system sets the card's Status to the issue's new state, and the cascade sets the Status of each issue above ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)). A Status the system cannot write is one line, and the move stands. `pkit pm sync-board` sets the cards again from the issues' states.
- **4b.** The project's substrate map binds the state to the board. The system reads where an open issue stands from its card's Status, and each move sets the Status, the cascade's included ([DEC-062 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-062-axes-chosen-in-the-map.md#5-where-the-map-puts-state-on-the-board-the-boards-status-is-the-source-of-an-open-issues-position)). A Status the system cannot write leaves the move unmade, and nothing is journaled. A closed issue is Done whatever its card says.
- **4c.** The board cannot be read, or the issue has no card, no Status, or a Status naming no open state. The command refuses, saying which of the four it is, and writes nothing ([DEC-051 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-051-axis-carriage-activation.md#6-a-board-carried-state-is-read-from-the-boards-status-and-never-guessed)). Nothing falls back to the labels or the [Milestone](../../../glossary.md#term-milestone--milestone). The use case ends.
- **4d.** The issue moves after the system read where it stands, such as while the developer is asked to authorise the move. Just before the system writes anything, it reads again where the issue stands (`move-issue.py`). Where the issue stands elsewhere now, the system writes and [journals](../../../glossary.md#term-journal--journal) nothing, and says where the issue stands. The use case ends.
- **4e.** The read the system makes just before it writes, as in variant 4d, cannot place the issue. The system refuses and writes nothing, as in variant 4c. The use case ends.
- **5a.** A move of the cascade fails part-way. The system warns, and names the issues it did not move. Running the same move again finishes the cascade, since a move already made is not made twice ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)).
- **5b.** The move schedules or starts the work, and GitHub or the board gives no reply to a read the cascade is planned on. A board that cannot be read, as in variant 4c, is one that gives no reply. After steps 2 and 3, the system refuses before it asks or writes anything, naming that read, and the use case ends ([DEC-075 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-075-cascade-unread-ancestor.md#1-a-move-that-schedules-or-starts-work-is-refused-where-a-first-read-gets-no-answer)). Run again once the read gets a reply, the command runs the cascade too, and a run that skips the cascade makes the move alone.

> [!WARNING]
> **Not built yet:** the system makes the move, and the cascade stops at that read, with a warning. `promote-issue` and `start-work` cannot skip the cascade. [DEC-075](../../../../../../.pkit/capabilities/project-management/decisions/DEC-075-cascade-unread-ancestor.md) decides both, and #2305 tracks it.

- **5c.** A read of an issue above gets no reply on a move variant 5b does not refuse, such as the move to Review. The move stands, and the cascade writes nothing to that issue or above it ([DEC-075 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-075-cascade-unread-ancestor.md#4-the-walk-goes-on-past-an-ancestor-left-and-where-it-ends)). The system warns, naming the read that got no reply. Running the same move again once the read gets a reply finishes the cascade, as in variant 5a.
- **5d.** A read places an issue above in no state of the lifecycle, such as its card with no Status. The cascade leaves that issue where it stands, goes on past it, and warns of it (DEC-075 points [2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-075-cascade-unread-ancestor.md#2-the-cascade-writes-to-an-ancestor-only-from-reads-made-after-the-move) and [4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-075-cascade-unread-ancestor.md#4-the-walk-goes-on-past-an-ancestor-left-and-where-it-ends)).

> [!WARNING]
> **Not built yet:** where the substrate map binds the state to the board, the cascade stops at such an issue. Where a label carries the state, the cascade passes the issue with no warning. [DEC-075](../../../../../../.pkit/capabilities/project-management/decisions/DEC-075-cascade-unread-ancestor.md) decides that the cascade goes on past the issue and warns of it, and #2305 tracks it.

- **5e.** An issue above moves, or the moved issue or an issue above changes or loses its parent, after the system planned the cascade. Just before the cascade writes to an issue above, the system reads that issue again, and writes from that read alone ([DEC-075 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-075-cascade-unread-ancestor.md#2-the-cascade-writes-to-an-ancestor-only-from-reads-made-after-the-move)). Where that read gets no reply, the cascade writes nothing to that issue above or higher, and warns. It does the same where an issue below changed or lost its parent.

> [!WARNING]
> **Not built yet:** the cascade writes from the read that planned it, unless the engine places the issue above elsewhere after the move. The cascade checks no parent again. [DEC-075](../../../../../../.pkit/capabilities/project-management/decisions/DEC-075-cascade-unread-ancestor.md) decides both, and #2305 tracks it.

- **6a.** The issue is assigned to someone else. `start-work` refuses, and changes nothing (`start-work.py`).
- **6b.** The issue is still in Todo. `start-work` refuses, names the move to make first, and changes nothing (`composed_move.py`).
- **1d.** While the issue is in Todo or Backlog, the developer decides that it will not be done, and asks for a [won't-do close](../../../glossary.md#term-wont-do-close--wont-do-close): `pkit pm close-issue <N> --reason "<R>"`. The system checks each [checkbox](../../../glossary.md#term-checkbox--checkbox), then asks the developer at the terminal to authorise the close, or takes `--yes` as that [authorisation](../../../glossary.md#term-authorisation--authorisation) ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md) and [DEC-007](../../../../../../.pkit/capabilities/project-management/decisions/DEC-007-checkbox-validation.md)). With no terminal and no `--yes`, the system refuses and writes nothing. Once the close is authorised, the system posts the reason, closes the issue as not planned and moves it to Done (DEC-006 and DEC-007).
- **1e.** A checkbox of the issue is unticked. `close-issue` refuses, listing each one. The developer ticks it, having checked its claim, or removes it, and the path rejoins at variant 1d ([DEC-007](../../../../../../.pkit/capabilities/project-management/decisions/DEC-007-checkbox-validation.md)).
- **1f.** The issue closed is the last open child of its parent. The system asks the [process](../../../../core/glossary.md#term-process--process) engine whether the parent has an open child left, and says that the parent has none ([DEC-034](../../../../../../.pkit/capabilities/project-management/decisions/DEC-034-cascade-slot-binding.md)). A parent whose checkboxes are all ticked too is said to be eligible to close, with the command of variant 6c ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)). That command asks the developer to authorise the close.
- **1g.** The developer schedules a Task into a Milestone in a [pool](../../../glossary.md#term-pool--pool), or moves it from one pool to another. The system asks the developer at the terminal, or takes `--yes` as that [consent](../../../../core/glossary.md#term-consent--consent), and with neither refuses and writes nothing ([DEC-061 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#6-putting-work-into-a-pool-is-the-persons-act)). The [audit comment](../../../glossary.md#term-audit-comment--audit-comment) of step 4 records the consent. A lifecycle hook of the kind `assign-milestone` that sets such a Milestone asks the same way.
- **1h.** The issue is a Task whose work ends with no pull request, such as an audit or a decision walked with the developer. The developer asks for a [completed close](../../../glossary.md#term-completed-close--completed-close), naming where the result lives: `pkit pm close-issue <N> --mode=completed --result "<where>"`. The system checks that each checkbox is ticked, and asks for the authorisation as in variant 1d ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md) and [DEC-007](../../../../../../.pkit/capabilities/project-management/decisions/DEC-007-checkbox-validation.md)). It then posts where the result lives, closes the Task as completed, moves it to Done and runs the cascade as in step 5.
- **1i.** The Task is in Review, with its pull request open, or a checkbox of it is unticked. `close-issue` refuses, naming the pull request's merge or each unticked checkbox, and writes nothing ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md) and [DEC-007](../../../../../../.pkit/capabilities/project-management/decisions/DEC-007-checkbox-validation.md)). The use case ends.
- **1j.** The issue is a [watch issue](../../../glossary.md#term-watch-issue--watch-issue), whose `## Deferred builds` section holds a `Watches:` line. `promote-issue` refuses it, and so does `move-issue` into Backlog or In Progress, and no flag clears the refusal. The system writes nothing, and the use case ends ([DEC-087 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#2-the-claiming-issue-waits-on-the-records-issue-and-on-a-watch-issue)). Once the developer finds that the condition it states holds, the watch issue takes a completed close, as in variant 1h, naming the evidence.
- **1k.** The Task of variant 1h claims a [deferred build](../../../glossary.md#term-deferred-build--deferred-build) that no [artefact](../../../../core/glossary.md#term-artefact--artefact) is shown to mark at the [default branch](../../../../core/glossary.md#term-default-branch--default-branch)'s tip. The system shows each such deferred build with its start and each other open issue that claims it, and holds the close ([DEC-087 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#5-a-completed-close-of-a-claiming-issue-is-held-until-a-mark-shows-the-build)). With `--yes` alone, or with no terminal, the system refuses, writes nothing, and names the run that goes ahead. The developer goes ahead with `--close-unmarked <point>` for each, or a yes at the terminal, and the path rejoins at variant 1h.
- **1l.** The Task would add the project's first files of a [kind of software](../../../glossary.md#term-kind-of-software--kind-of-software) the project has not declared, such as its first web page. The project has software-engineering installed. The AI agent asks the developer, in the question whether to schedule the Task, whether to declare that kind first ([software-engineering's DEC-015 point 4](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-015-kinds-declared-by-engineer.md#4-outside-a-foundation-the-person-is-asked-when-the-task-is-scheduled)). The path then rejoins at step 1:
  - **On a yes,** the agent files and schedules a Task that declares the kind, and the developer's Task waits on that Task.
  - **On a no,** the agent records the no on the developer's Task, and the Task is built with no such declaration.
  - **Asked once.** The agent does not ask where an open scheduled Task already declares the kind, or where the developer said no to the kind before.
  - **No check:** `promote-issue` asks nothing about kinds, so a developer who runs the command without the agent is not asked.
- **6c.** The issue is a parent issue with no open child, and the developer authorises its close: `pkit pm close-issue <N> --mode=cascade-eligibility-close`. The system checks the parent issue's checkboxes, and that it has no open child ([DEC-034](../../../../../../.pkit/capabilities/project-management/decisions/DEC-034-cascade-slot-binding.md)). The authorisation is the developer's yes at the terminal, or `--yes`, and with neither the system refuses and writes nothing ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)). Once the close is authorised, the system closes the parent issue as completed (DEC-006 and DEC-034).
- **6d.** The parent issue still has an open child, or an unticked checkbox. The system refuses, naming what holds it, and closes nothing ([DEC-034](../../../../../../.pkit/capabilities/project-management/decisions/DEC-034-cascade-slot-binding.md)).
- **6e.** The developer's [clone](../../../glossary.md#term-clone--clone) holds a [seat](../../../glossary.md#term-seat--seat), and its code cannot read the [topology](../../../glossary.md#term-topology--topology) in full. `start-work` writes no [ownership](../../../glossary.md#term-ownership--ownership), says what it did not understand, and changes nothing ([DEC-061 point 9](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#9-code-that-cannot-read-the-topology-in-full-uses-none-of-the-authority-it-grants)).
- **6f.** The topology declares pools, and the Task is in none of the pools the developer's seat serves. `start-work` warns, and starts the Task as directed, since the warning is never a gate ([DEC-061 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#5-a-seat-that-builds-chooses-its-work-only-from-its-pools)).
- **6g.** The work stops, and nobody works on the issue any more. The developer moves the issue back with the reason: `pkit pm move-issue <N> --to backlog --reason "<R>"`, or `--to todo` where the issue is in no Milestone. The system asks the developer at the terminal, or takes `--yes` as that authorisation, and posts the reason before the move. The system then releases the issue's [owner](../../../glossary.md#term-owner--owner), where it has one, and the use case ends ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)).
- **6h.** The issue moved back is a parent issue with a child In Progress or in Review. The system refuses, naming each such child, and writes nothing ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)). It refuses too where the children cannot all be told, such as an open child in another repository. The use case ends.
- **6i.** The developer's clone cannot release the issue's owner: the clone is no [instance](../../../glossary.md#term-instance--instance), or a clone of another account made the ownership. The system refuses the move back, naming the owner, and writes nothing ([DEC-035 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#4-ownership-releases-when-the-work-ends-or-stops-and-transfers-on-reclaim)). The use case ends.
- **6j.** The project's substrate map binds the state to the board. The system refuses the move back and writes nothing, releasing no ownership and journaling no move ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)). The use case ends.
- **6k.** The command runs as a user's account other than the developer's, such as one kept for a workflow. `start-work` assigns that account, not the developer. It refuses a Task assigned to the developer as one assigned to someone else, as in variant 6a ([DEC-021](../../../../../../.pkit/capabilities/project-management/decisions/DEC-021-team-membership-gate.md)).
- **6l.** The parent issue of variant 6c stands anywhere but In Progress, where its close starts ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)). The system refuses and writes nothing, naming for a parent in Todo or Backlog the moves that bring it level first ([DEC-075](../../../../../../.pkit/capabilities/project-management/decisions/DEC-075-cascade-unread-ancestor.md)). It refuses the close where the parent's card places it nowhere as in variant 4c. The use case ends.
- **6m.** The command runs under a credential that names no user's account, such as a GitHub App's. `start-work` takes the developer as the person `PM_INVOKER_LOGIN` names, and refuses a Task assigned to someone else, as in variant 6a. It assigns the developer a Task with no assignee, and claims the issue for no instance, yet still refuses a Task that an instance owns. Where `PM_INVOKER_LOGIN` names nobody, or the project has a topology, `start-work` refuses, says why, and changes nothing ([DEC-076 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-076-app-credentials.md#4-start-work-keeps-its-refusal-against-the-person-the-agent-works-for) and [point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-076-app-credentials.md#6-in-a-project-with-a-topology-a-clone-under-such-a-credential-builds-nothing)).
- **6n.** The [checks of waits](../../../glossary.md#term-checks-of-waits--checks-of-waits) are on, and a [wait](../../../glossary.md#term-wait--wait) of the Task's own or of an ancestor's is open, or the Task declares none. `start-work` refuses before it writes anything, and names each wait that holds the Task ([DEC-085 point 8](../../../../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#8-the-lifecycles-gates-read-the-waits)). The developer may pass `--bypass-waits "<R>"`, and the system posts the reason in an audit comment before it starts the Task ([DEC-014](../../../../../../.pkit/capabilities/project-management/decisions/DEC-014-validation-severity-model.md)).
- **6o.** The parent issue of variant 6c claims a deferred build that no artefact is shown to mark at the default branch's tip. The system holds the close as in variant 1k, and refuses `--yes` alone ([DEC-087 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#5-a-completed-close-of-a-claiming-issue-is-held-until-a-mark-shows-the-build)). The developer goes ahead with `--close-unmarked <point>` for each, or a yes at the terminal, and the path rejoins at variant 6c.
- **6p.** The developer's account has a pull request of its own with no work for the days the project sets, waiting on no person. `start-work` refuses before it writes anything, and lists each with how long it has been idle ([DEC-094 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-094-idle-changes-gate-new-work.md#1-starting-a-task-checks-the-authors-idle-pull-requests)). The developer may pass `--bypass-idle "<R>"`, and the system posts the reason, the pull requests and the [bypass](../../../glossary.md#term-bypass--bypass)'s end on the Task ([DEC-094 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-094-idle-changes-gate-new-work.md#2-a-bypass-with-a-reason-opens-the-gate-for-a-while)). Later starts pass those pull requests over until the bypass ends, a day later by default and at most seven.
- **6q.** The parent issue of variant 6c is an EPIC whose [batch plan](../../../glossary.md#term-batch-plan--batch-plan) carried the line `Design brief: yes`, in a project with software-engineering installed. Before the AI agent asks the developer to authorise the close, it posts a summary there with `pkit pm comment-issue` ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md) and [software-engineering's DEC-020 point 7](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-020-design-brief.md#7-a-summary-when-the-work-ends)). The path rejoins at variant 6c.
  - **What the summary says:** it covers the whole work:
    - what was decided without the developer
    - each library added
    - what changed in the [decision record](../../../../core/glossary.md#term-decision-record--decision-record) of the choices the whole software rests on
  - **Work with no EPIC:** the agent posts the summary on the work's Task, before it asks for the merge that closes the Task.
  - **No check:** `close-issue` does not look for the summary. Only the developer asked to close sees whether it was posted.
- **7a.** The developer moves the Task to Done directly: `pkit pm move-issue <N> --to done`. The system checks that each checkbox is ticked before it writes ([DEC-007](../../../../../../.pkit/capabilities/project-management/decisions/DEC-007-checkbox-validation.md)).

> [!WARNING]
> **Not built yet:** `move-issue` writes the Done label without checking the checkboxes, and leaves the issue open. DEC-007 decides that an issue with an unticked checkbox cannot move to Done, and #1215 tracks it.

- **7b.** The [change check](../../../../core/glossary.md#term-change-check--change-check) needs a program the [head](../../../../core/glossary.md#term-head--head) holds. The system cannot show that the head lies in the [base](../../../../core/glossary.md#term-base--base)'s own repository and holds no [builder agent](../../../glossary.md#term-builder-agent--builder-agent)'s commit ([DEC-067 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-067-heads-that-start-programs.md#1-a-head-on-the-bases-repository-may-start-programs)). So the system starts nothing the head holds, and asks the developer at a terminal to name the head for this run. With nobody there the system moves nothing and exits `2`, and `--force` moves on with a warning, starting nothing ([DEC-067 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-067-heads-that-start-programs.md#3-what-a-head-from-elsewhere-gets)).
- **7c.** The checks of waits are on, and the [change](../../../../core/glossary.md#term-change--change) rests on another issue's work that has not landed, which no wait of the Task names. The change cites a record not accepted that the other issue's change proposes, or holds commits of that issue's branch. `review-work` refuses before it opens a pull request or makes one ready, and names the wait to record ([DEC-085 point 9](../../../../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#9-a-change-that-rests-on-unfinished-work-waits-on-it)).
- **7d.** The change merges into the default branch, and makes a deferred build owed that no open issue's [build claim](../../../glossary.md#term-build-claim--build-claim) names. `review-work` refuses before it opens a pull request or makes one ready, and `--force` does not clear the refusal. It names each such deferred build with its decision record and the condition that starts it ([DEC-087 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#4-a-change-that-makes-a-deferred-build-owed-is-refused-while-it-is-unclaimed)). The check reads:
  - **What the change makes owed:** each deferred build its head owes and its base does not. One that an artefact marks at the head is built, and owes nothing. A deferred build the change makes owed is one of these:
    - one in a record the change accepts
    - one whose name the change adds to an accepted record
    - one brought back into force
  - **Whose build claim counts:** an open issue's, where the change does not close that issue. For a name the change adds to a record its base holds accepted, an issue the change closes counts too.
  - **What cannot be told:** where the [backbone](../../../../core/glossary.md#term-backbone--backbone) cannot tell what the head or the base owes, the change is refused the same way. So it is where the open issues cannot be read in full. A reading of the backbone that is not whole is warned of, and each deferred build it lists is checked.
  - **No key:** the check runs whether the checks of waits are on or off. A change into an [integration branch](../../../glossary.md#term-integration-branch--integration-branch) meets none of it.

**Postconditions:** The [Task](../../../glossary.md#term-task--task) is in Review, and its [pull request](../../../../core/glossary.md#term-pull-request--pull-request) is open. Each [issue](../../../glossary.md#term-issue--issue) above the Task is in In Progress or later, except one the [cascade](../../../glossary.md#term-cascade--cascade) leaves behind, as in variants 5a and 5c to 5e. A [won't-do close](../../../glossary.md#term-wont-do-close--wont-do-close) leaves its issue in Done, and a [completed close](../../../glossary.md#term-completed-close--completed-close) leaves its Task there. An issue moved back is in Backlog or Todo.

**Minimal guarantees:**

- A move the [issue lifecycle](../../../glossary.md#term-issue-lifecycle--issue-lifecycle) does not declare is never made ([DEC-006](../../../../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)).
- The [cascade](../../../glossary.md#term-cascade--cascade) never moves a child because its parent moved, and never closes a parent (DEC-006).
- A move refused at its checks writes nothing (`move-issue.py`).
- Unless the [project](../../../../core/glossary.md#term-project--project) turns [audit comments](../../../glossary.md#term-audit-comment--audit-comment) off, the reason for a [bypass](../../../glossary.md#term-bypass--bypass) is posted before the move it allows ([DEC-014](../../../../../../.pkit/capabilities/project-management/decisions/DEC-014-validation-severity-model.md) and [DEC-049](../../../../../../.pkit/capabilities/project-management/decisions/DEC-049-audit-journal-model.md)).
- A move back from In Progress is never made without the reason the work stopped (DEC-006).
