---
id: UC-092
title: Take a seat of my project's topology for my clone, and act as that seat's agent
status: active
actor: core:ACT-ai-agent
other-actors:
  - core:ACT-operator
  - core:ACT-adopter
requirements: []
after:
  - [UC-082]
shortfalls:
  - at: 3
    issue: "#2136"
    record: project-management:DEC-059#8
  - at: "3b"
    issue: "#2136"
    record: project-management:DEC-059#8
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/project-management/scripts/set-instance.py
        - .pkit/capabilities/project-management/scripts/_lib/instance_identity.py
        - .pkit/capabilities/project-management/agents/project-manager/project-manager.md
        - .pkit/capabilities/project-management/skills/pm/work-loop.md
        - .pkit/capabilities/project-management/scripts/take-seat.py
        - .pkit/capabilities/project-management/scripts/release-seat.py
        - .pkit/capabilities/project-management/scripts/_lib/instance_claims.py
        - .pkit/capabilities/project-management/scripts/_lib/seat_sessions.py
        - .pkit/capabilities/project-management/scripts/_lib/state_issues.py
        - .pkit/capabilities/project-management/scripts/_lib/processes.py
        - src/project_kit/recorded_processes.py
        - src/project_kit/session_process.py
      record:
        - project-management:DEC-035#1
        - project-management:DEC-045#1
        - project-management:DEC-058#5
        - project-management:DEC-058#6
        - project-management:DEC-059#1
        - project-management:DEC-059#3
        - project-management:DEC-059#4
        - project-management:DEC-059#5
        - project-management:DEC-059#6
        - project-management:DEC-059#8
        - project-management:DEC-061#9
        - project-management:DEC-061#10
        - project-management:DEC-076#6
        - project-management:DEC-081#4
        - project-management:DEC-084#1
        - project-management:DEC-084#3
        - project-management:DEC-029
        - project-management:DEC-008
        - COR-013
        - COR-017
        - COR-021
        - COR-024
        - COR-044#2
        - COR-057#5
        - COR-068
        - COR-028
        - COR-039
        - PRJ-004
        - ADR-063
        - COR-001
        - COR-010
        - COR-053#8
        - COR-059#3
        - ADR-071
        - ADR-103#5
        - COR-047
---

# UC-092 — Take a seat of my project's topology for my clone, and act as that seat's agent

**Goal:** Take a seat of my project's topology for my clone, and act as that seat's agent.

**Other actors:**

- **Operator** (`core:ACT-operator`): starts the agent's session in the agent's [harness](../../../../core/glossary.md#term-harness--harness), in a [clone](../../../glossary.md#term-clone--clone) on the machine or the sandbox where the clone lies.
- **Adopter** (`core:ACT-adopter`): set up the [topology](../../../glossary.md#term-topology--topology), as `UC-082` describes, so the agent must act as the adopter set the agent's [seat](../../../glossary.md#term-seat--seat) up. The adopter may also release a seat by force, from any clone ([DEC-059 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#5-in-the-first-mode-a-seat-stays-taken-until-it-is-released)).

**Preconditions:** **From [UC-082](UC-082-set-up-topology.md):** The [topology](../../../glossary.md#term-topology--topology) is on the [default branch](../../../../core/glossary.md#term-default-branch--default-branch) ([DEC-059 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#1-the-topology-is-committed-configuration-read-from-the-default-branch)).

**Assumptions:**

- The [project](../../../../core/glossary.md#term-project--project) has project-management installed, and the CLI registers `pkit pm` and the commands of `pkit pm` ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md) and [COR-021](../../../../../../.pkit/decisions/core/COR-021-capability-command-dispatch.md)).
- The [harness](../../../../core/glossary.md#term-harness--harness) hosts the agent's session in a [clone](../../../glossary.md#term-clone--clone) of the project's repository ([COR-047](../../../../../../.pkit/decisions/core/COR-047-harness-requirement-declaration.md) and [DEC-059 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#4-a-clone-takes-a-seat-by-its-name-or-the-first-free-seat)). The session follows the [agent definition](../../../../core/glossary.md#term-agent-definition--agent-definition) it is started with ([COR-013](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md)).
- Where a platform runs agents in sandboxes, the platform may start the session for the operator (DEC-059 point 4).

**Trigger:** The operator starts an agent session in the agent's [harness](../../../../core/glossary.md#term-harness--harness), in a [clone](../../../glossary.md#term-clone--clone) of the [project](../../../../core/glossary.md#term-project--project).

**Main path:**

1. The agent asks the [system](../../../../core/glossary.md#term-system--system) to take a [seat](../../../glossary.md#term-seat--seat) for the agent's [clone](../../../glossary.md#term-clone--clone): `pkit pm take-seat`. The agent names the seat where whoever started the session named a seat ([DEC-059 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#4-a-clone-takes-a-seat-by-its-name-or-the-first-free-seat)). Otherwise the agent asks for the first free seat, or the first free seat for a worker agent, the planning agent or a lead agent.

2. The system reads the [topology](../../../glossary.md#term-topology--topology) from the [default branch](../../../../core/glossary.md#term-default-branch--default-branch), and prints the commit the system read. The system takes only a free seat whose [agent definition](../../../../core/glossary.md#term-agent-definition--agent-definition) is the definition the session follows (DEC-059 points [1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#1-the-topology-is-committed-configuration-read-from-the-default-branch) and 4). The agent names that definition with `--agent`, or the session's environment names it in `PKIT_AGENT` (`take-seat.py`).

5. The system takes the seat with a comment on the seat's [state issue](../../../glossary.md#term-state-issue--state-issue). The [clone key](../../../glossary.md#term-clone-key--clone-key) was generated when the clone first took a seat. The clone keeps the key in a file that is never committed ([DEC-035 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#1-activation-is-per-clone-and-opt-in)). The comment names these ([DEC-058 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#5-a-claim-on-a-state-issue-takes-the-shape-of-a-claim-on-a-task)):
   - the account
   - the clone key
   - where the clone lies, such as the clone's machine and folder

6. The system reads the state issue again, and finds that the clone holds the seat. The first taking of a free seat holds ([DEC-058 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#6-the-first-claim-on-a-free-state-holds)). The clone is now an [instance](../../../glossary.md#term-instance--instance) named by the clone's seat, with the seat's number ([DEC-059 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology) and [DEC-045 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-045-named-per-user-instances.md#1-instances-gain-a-human-readable-name)). The system prints these:
   - the seat's name
   - the seat's number
   - the agent definition the seat names

7. Where the agent takes the seat to run the seat's [loop](../../../glossary.md#term-loop--loop), the agent passes `--loop` with the session's name ([DEC-081 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-081-delegation-between-seats.md#4-each-seats-state-issue-records-the-session-that-runs-the-seats-loop)). The system then records the session as the seat's [recorded session](../../../glossary.md#term-recorded-session--recorded-session), on the seat's state issue. The record holds the session's name and machine, its [messaging address](../../../glossary.md#term-messaging-address--messaging-address) and its operating-system <!-- pkit:not-the-term -->process ([DEC-084 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-084-seat-session-address.md#1-the-state-issue-records-the-sessions-messaging-address-and-process)). The system records without asking where the seat has no recorded session, or one whose <!-- pkit:not-the-term -->process ended or is this session's own ([DEC-084 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-084-seat-session-address.md#3-a-loop-records-itself-without-asking-only-where-no-other-live-session-holds-the-record)).

3. The agent follows the agent definition the seat names, the project-manager agent's by default. The agent reads whether the seat's agent plans, builds or does both, and runs that loop of the `pm` [skill](../../../../core/glossary.md#term-skill--skill), in `work-loop.md`. The seat sets the agent's direction in place of the agent's request ([DEC-059 point 8](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#8-the-agent-a-seat-names-runs-the-seats-role-through-the-pm-skill), [DEC-029](../../../../../../.pkit/capabilities/project-management/decisions/DEC-029-project-manager-agent-shape.md) and [DEC-008](../../../../../../.pkit/capabilities/project-management/decisions/DEC-008-pm-and-implementer-roles.md)).

> [!WARNING]
> **Not built yet:** `work-loop.md` holds no loop for a seat whose agent does both. DEC-059 point 8 decides that the agent runs the procedure for what the seat's agent does, and #2136 tracks it.

4. The agent goes on as the planning agent (`UC-083`), a worker agent (`UC-084`) or a lead agent (`UC-088`).

**Variants:**

- **1a.** The agent types a number into the agent's [clone](../../../glossary.md#term-clone--clone): `pkit pm set-instance <N>`. In a [project](../../../../core/glossary.md#term-project--project) with a [topology](../../../glossary.md#term-topology--topology), the [system](../../../../core/glossary.md#term-system--system) refuses the number, since a typed number could take a [seat](../../../glossary.md#term-seat--seat)'s number ([DEC-059 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology)).
- **1b.** The clone already holds a seat, which an earlier session in the clone took. The new session takes up that seat, since the [clone key](../../../glossary.md#term-clone-key--clone-key) outlives every session in the clone ([DEC-059 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#4-a-clone-takes-a-seat-by-its-name-or-the-first-free-seat)). Where the new session runs the seat's [loop](../../../glossary.md#term-loop--loop), the path goes on at step 7. Otherwise the new session records nothing of itself, and the path goes on at step 3 ([DEC-081 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-081-delegation-between-seats.md#4-each-seats-state-issue-records-the-session-that-runs-the-seats-loop)).
- **1c.** No free seat matches what the agent asked for. The clone takes no seat, so the clone marks no [issue](../../../glossary.md#term-issue--issue) and is guarded by nothing ([DEC-059 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology)). Under a credential that names no user's account, the clone starts no [Task](../../../glossary.md#term-task--task) either ([DEC-076 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-076-app-credentials.md#6-in-a-project-with-a-topology-a-clone-under-such-a-credential-builds-nothing)). The use case ends.
- **2a.** The topology names no [state issue](../../../glossary.md#term-state-issue--state-issue) for the seat, or the state issue cannot be read. The seat cannot be taken until a reviewed [change](../../../../core/glossary.md#term-change--change) names a state issue for the seat ([DEC-059 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#3-each-seat-has-a-state-issue-which-the-topology-names)).
- **2b.** The [default branch](../../../../core/glossary.md#term-default-branch--default-branch) cannot be resolved. The system takes no seat, and the use case ends ([DEC-059 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#1-the-topology-is-committed-configuration-read-from-the-default-branch)).
- **2c.** The clone's code cannot read the topology in full, such as a key it does not know. The system takes no seat, says what it did not understand, and the use case ends ([DEC-061 point 9](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#9-code-that-cannot-read-the-topology-in-full-uses-none-of-the-authority-it-grants)). Updating the clone's checkout mends the refusal, where a retry does not.
- **2d.** The topology declares [pools](../../../glossary.md#term-pool--pool). The system shows each pool's open [Milestones](../../../glossary.md#term-milestone--milestone), and warns of the work left stranded, as `UC-090` variant 3b describes ([DEC-061 point 10](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#10-the-check-refuses-an-undeclared-pool-and-the-listings-warn-of-stranded-work)). Where the Milestones cannot be read, the system says so, and still takes the seat.
- **2e.** The clone works under a credential that names no user's account, such as a GitHub App's. The system takes no seat that builds, a worker agent's or a lead agent's, since no claim of the clone's on a Task would count. The system takes the planning agent's seat only where the team's list of members, on the default branch, names the clone's own account. Otherwise the system takes no seat, and the use case ends ([DEC-076 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-076-app-credentials.md#6-in-a-project-with-a-topology-a-clone-under-such-a-credential-builds-nothing)).
- **3a.** The seat's agent plans and builds, as a lead agent does, and the request does not show which of the two the request asks for. The agent asks, and goes on once the agent is told (`project-manager.md`).
- **3b.** The seat names another [agent definition](../../../../core/glossary.md#term-agent-definition--agent-definition), such as a specialist's. That agent takes the seat and the seat's work, and lands that work through the same procedures of the `pm` [skill](../../../../core/glossary.md#term-skill--skill) ([DEC-059 point 8](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#8-the-agent-a-seat-names-runs-the-seats-role-through-the-pm-skill)).

> [!WARNING]
> **Not built yet:** the `pm` skill holds no procedure for an agent of another definition to follow. DEC-059 point 8 decides that every agent a seat names follows the same procedures, and #2136 tracks it.

- **4a.** The agent's work in the seat ends, and the agent releases the seat: `pkit pm release-seat`. Each issue the agent's clone owned then counts as having no [owner](../../../glossary.md#term-owner--owner), with no write to the issue ([DEC-059 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#5-in-the-first-mode-a-seat-stays-taken-until-it-is-released)). The release also clears the seat's [recorded session](../../../glossary.md#term-recorded-session--recorded-session) ([ADR-071 point 4](../../../../../architecture/decisions/ADR-071-state-issue-seam.md#4-the-fold-keeps-the-first-claim-on-a-free-state)).
- **4b.** The clone of a seat is gone for good, such as with the clone's sandbox. The [organizer seat](../../../glossary.md#term-organizer-seat--organizer-seat)'s clone, or a person in any clone, releases the seat by force, with a reason the seat's state issue logs: `pkit pm release-seat <name> --force --reason "<R>"`. A person who releases a seat by force decides the release, and no agent makes that decision for the person ([DEC-059 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#5-in-the-first-mode-a-seat-stays-taken-until-it-is-released)). Code that cannot read the topology in full releases no seat by force ([DEC-061 point 9](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#9-code-that-cannot-read-the-topology-in-full-uses-none-of-the-authority-it-grants)).
- **4c.** The adopter retired the seat while the clone holds the seat. The clone releases the seat at the clone's next command, as in variant 4a ([DEC-059 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#5-in-the-first-mode-a-seat-stays-taken-until-it-is-released)).
- **5a.** Another clone took the seat first. This clone's taking counts for nothing, so the clone holds no seat, and writes nothing more ([DEC-058 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#6-the-first-claim-on-a-free-state-holds)). This clone's agent takes another free seat that matches what the agent asked for, or stops, as the agent judges ([DEC-059 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#4-a-clone-takes-a-seat-by-its-name-or-the-first-free-seat)).
- **7a.** The seat's recorded session is another session, whose operating-system <!-- pkit:not-the-term -->process runs or is one the system cannot tell of. The system records this session only on the operator's word, given in the session ([DEC-084 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-084-seat-session-address.md#3-a-loop-records-itself-without-asking-only-where-no-other-live-session-holds-the-record)). Without that word, the agent runs the loop unrecorded, and is told so. The agent takes the seat for the loop again at each round, and the system records the session once the recorded <!-- pkit:not-the-term -->process ends.
- **7b.** The record already names this session as it is. The system posts nothing, so the seat's state issue grows by one comment only when the recorded session changes ([DEC-081 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-081-delegation-between-seats.md#4-each-seats-state-issue-records-the-session-that-runs-the-seats-loop)).
- **7c.** The system cannot read the session's [messaging address](../../../glossary.md#term-messaging-address--messaging-address). The record then holds the session's name and machine only, and the system says so ([DEC-084 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-084-seat-session-address.md#1-the-state-issue-records-the-sessions-messaging-address-and-process)).
- **7d.** The system reads the messaging address, and cannot show by more than its id that the operating-system <!-- pkit:not-the-term -->process is the session's own ([ADR-103 point 5](../../../../../architecture/decisions/ADR-103-process-liveness-reading.md#5-the-declaration-is-data-and-the-sessions-values-are-checked-where-a-reading-rests-on-them)). The record then holds no <!-- pkit:not-the-term -->process, so nobody can tell later whether that session still runs. Another session then records itself only on the operator's word, as in 7a.

**Postconditions:** The [clone](../../../glossary.md#term-clone--clone) holds the [seat](../../../glossary.md#term-seat--seat), and the clone's agent works as the [instance](../../../glossary.md#term-instance--instance) the seat names, in the direction the seat sets. Where the agent runs the seat's [loop](../../../glossary.md#term-loop--loop), the agent's session is the seat's [recorded session](../../../glossary.md#term-recorded-session--recorded-session), save as variant 7a says.

**Minimal guarantees:**

- A [clone](../../../glossary.md#term-clone--clone) that holds no [seat](../../../glossary.md#term-seat--seat) marks no [issue](../../../glossary.md#term-issue--issue) and is guarded by nothing, as a clone with no number ([DEC-059 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology)). Under a credential that names no user's account, such a clone starts no [Task](../../../glossary.md#term-task--task) ([DEC-076 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-076-app-credentials.md#6-in-a-project-with-a-topology-a-clone-under-such-a-credential-builds-nothing)).
- A clone holds at most one seat, and a seat is held by at most one clone ([DEC-059 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#4-a-clone-takes-a-seat-by-its-name-or-the-first-free-seat)).
- No commit carries the [clone key](../../../glossary.md#term-clone-key--clone-key). The clone keeps the key in a file that is never committed ([DEC-035 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#1-activation-is-per-clone-and-opt-in)). Only issues and [state issues](../../../glossary.md#term-state-issue--state-issue) name the key ([DEC-058 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#5-a-claim-on-a-state-issue-takes-the-shape-of-a-claim-on-a-task)).
- Every command that acts as an [instance](../../../glossary.md#term-instance--instance) confirms the clone's seat on the seat's state issue before the command writes (DEC-059 point 6).
- A linked worktree of the clone that keeps no identity of its own shares the clone's seat and clone key. So a session in the worktree confirms the clone's seat by the clone's key, and acts as that seat's instance (DEC-059 point 6).
- A session that does not run the seat's [loop](../../../glossary.md#term-loop--loop) records nothing of itself on the seat's state issue ([DEC-081 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-081-delegation-between-seats.md#4-each-seats-state-issue-records-the-session-that-runs-the-seats-loop)).

## Open for the design

What the agent needs here that no accepted record decides yet:

- **Stricter modes.** In the first mode, the one decided, a [seat](../../../glossary.md#term-seat--seat) stays taken until the seat is released ([project-management DEC-059 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#5-in-the-first-mode-a-seat-stays-taken-until-it-is-released)). Modes that free a seat after the silence of the seat's [clone](../../../glossary.md#term-clone--clone) are named, and no record decides any of these modes yet.

## Sources

The goal rests on [project-management DEC-059 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#4-a-clone-takes-a-seat-by-its-name-or-the-first-free-seat). That point holds the maintainer's decision of 26 October that a [clone](../../../glossary.md#term-clone--clone) takes a [seat](../../../glossary.md#term-seat--seat) of the [topology](../../../glossary.md#term-topology--topology), and acts as that seat's agent.
