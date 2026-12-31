---
id: VIEW-parallel-work
title: Parallel work
status: active
explains:
  - TERM-topology
  - TERM-seat
  - TERM-organizer-seat
  - TERM-scope
  - TERM-pool
  - TERM-ready-task
  - TERM-clone
  - TERM-clone-key
  - TERM-instance
  - TERM-owner
  - TERM-ownership
  - TERM-state-issue
  - TERM-builder-agent
pkit:
  friction:
    anchors:
      record:
        - project-management:DEC-029
        - project-management:DEC-035
        - project-management:DEC-043
        - project-management:DEC-045
        - project-management:DEC-058
        - project-management:DEC-059
        - project-management:DEC-061
        - project-management:DEC-063
        - project-management:DEC-076
        - project-management:DEC-081#3
        - project-management:DEC-081#4
        - project-management:DEC-082#6
        - project-management:DEC-083#1
        - project-management:DEC-085#8
        - project-management:DEC-085#11
      artefact:
        - TERM-topology
        - TERM-seat
        - TERM-organizer-seat
        - TERM-scope
        - TERM-pool
        - TERM-ready-task
        - TERM-clone
        - TERM-clone-key
        - TERM-instance
        - TERM-owner
        - TERM-ownership
        - TERM-state-issue
        - TERM-builder-agent
---

# VIEW-parallel-work — Parallel work

Several AI agents may work on one [project](../../core/glossary.md#term-project--project) at the same time, each agent in a separate [clone](../glossary.md#term-clone--clone) and often under one person's account. Each agent must know the agent's own job, and no two agents may work on one [issue](../glossary.md#term-issue--issue). A [topology](../glossary.md#term-topology--topology) declares a [seat](../glossary.md#term-seat--seat) for each job, and a seat may give the seat's agent a [scope](../glossary.md#term-scope--scope). Each agent works in an [instance](../glossary.md#term-instance--instance), and the [owner](../glossary.md#term-owner--owner) of an issue says which instance works on the issue ([DEC-035](../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md) and [DEC-059](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md)).

Three more concepts serve that work:

- An [ownership](../glossary.md#term-ownership--ownership) makes an instance the owner, and stops counting once the seat it names is released ([DEC-059 point 9](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#9-a-tasks-claim-is-released-renewed-lapses-and-is-checked-again)).
- The seats that build take their work from the [ready Tasks](../glossary.md#term-ready-task--ready-task) ([DEC-059 point 7](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#7-work-reaches-agents-through-one-shared-pool)).
- A [builder agent](../glossary.md#term-builder-agent--builder-agent) builds each [Task](../glossary.md#term-task--task) a worker takes ([DEC-063](../../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md)).

Each seat has a [state issue](../glossary.md#term-state-issue--state-issue), which shows which clone holds the seat now ([DEC-058](../../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md) and [DEC-059 point 3](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#3-each-seat-has-a-state-issue-which-the-topology-names)). The state issue also names the seat's [recorded session](../glossary.md#term-recorded-session--recorded-session) (DEC-059 point 3).

A topology may also declare [pools](../glossary.md#term-pool--pool). Each seat that builds then takes its work only from the pools it serves. A person puts a [Milestone](../glossary.md#term-milestone--milestone)'s work into a pool by marking the Milestone ([DEC-061](../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md)).

These concepts serve the use cases in [040-work-in-parallel](../overview/README.md#040-work-in-parallel). The journey [JRN-004](../use-case-model/journeys/JRN-004-set-up-and-adjust-topology.md) follows the adopter across those use cases, from setting up the topology to adjusting the topology on what the adopter measures.

```mermaid
classDiagram
  accTitle: Parallel work
  accDescr: A topology declares seats, the settings the seats share, and may declare pools. One seat may be the organizer seat. A seat may give the seat's agent a scope, which names workstreams and kinds of work. A seat that builds serves pools, and a pool holds open Milestones. A seat that builds takes ready Tasks. A worker agent's seat may name one directing seat. A seat has one state issue, keyed by the seat's name. A clone generates a clone key. A clone with a number is an instance. An instance holds at most one seat, and takes the seat's name and number. An issue belongs to at most one owner, which is one instance, paired with the issue's assignee. An ownership makes the owner. A builder agent builds one Task.
  class Topology {
    seats
    shared settings
    pools
  }
  class Pool {
    name
  }
  class Milestone
  class Seat {
    name
    number
    what its agent does
    agent definition
    organizer seat or not
  }
  class OrganizerSeat["Organizer seat"]
  class Scope {
    workstreams
    kinds of work
  }
  class ReadyTask["Ready Task"]
  class Clone {
    seat it holds
  }
  class CloneKey["Clone key"]
  class Instance {
    number
    name
    clone key
  }
  class Owner {
    assignee
    instance
  }
  class Ownership {
    seat
    seat's number
    clone key
  }
  class StateIssue["State issue"] {
    key
    comments
    description
  }
  class BuilderAgent["Builder agent"] {
    brief
  }
  class Workstream
  class Issue
  Topology "1" --> "1..*" Seat : declares
  Topology "1" --> "*" Pool : may declare
  Seat <|-- OrganizerSeat
  Seat "*" --> "*" Pool : serves
  Pool "1" --> "*" Milestone : holds the open
  Seat "1" --> "0..1" Scope : may give its agent
  Seat "*" ..> "*" ReadyTask : takes from
  Seat "*" --> "0..1" Seat : may name as its directing seat
  Seat "1" --> "1" StateIssue : has
  Clone "1" *-- "0..1" CloneKey : generates
  Clone "1" --> "0..1" Instance : is, with a number
  Instance "0..1" --> "0..1" Seat : holds
  Scope "*" --> "*" Workstream : names
  Owner "*" --> "1" Instance : is one
  Ownership "*" --> "1" Owner : makes
  Issue "*" --> "0..1" Owner : belongs to
  BuilderAgent "*" --> "1" Issue : builds a Task
```

```mermaid
flowchart LR
  accTitle: How an issue's owner moves
  accDescr: An issue has no owner until an instance starts the issue, or files the issue and so claims it. Two filings claim nothing: the planning agent's, and a lead agent's for the work it leaves to worker agents. Where two instances take the issue at the same instant, the lower number keeps the issue. A hand-over moves the issue to another instance. A close, a move back from In Progress, or a new assignee clears the owner. In a project with a topology, an ownership that lapses, or whose seat is released, stops counting. An ownership whose build waits does not lapse.
  none[No owner] --> taken([Started by an instance, or filed by one])
  taken --> owned[Owned by that instance]
  owned --> clash([Taken by another instance at the same instant])
  clash -->|the lower number keeps the issue| owned
  owned --> handed([Handed over to another instance])
  handed --> owned
  owned --> stopped([Lapsed, or its seat released])
  stopped --> none
  owned --> cleared([Closed, moved back from In Progress, or assigned to another person])
  cleared --> none
```

```mermaid
flowchart LR
  accTitle: How a seat is taken and released
  accDescr: A seat is free until a clone takes the seat on the seat's state issue, where the first taking of a free seat holds. The clone holds the seat until the clone releases the seat, or until a release by force. A seat retired from the topology stays in the topology's list, and a seat retired while held is released first.
  free[Seat free] --> taken([Taken by a clone on the seat's state issue])
  taken --> held[Held by that clone]
  held --> released([Released by the seat's clone, or by force])
  released --> free
  free --> retired[Retired, kept in the topology]
  released --> retired
```

## Topology

Defined in [TERM-topology](../glossary.md#term-topology--topology).

**Why:** Every [clone](../glossary.md#term-clone--clone), on one machine or on a platform's sandboxes, must read the same [seats](../glossary.md#term-seat--seat). The planning agent must see what each seat covers ([DEC-059](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md)).

A topology is the set of seats a [project](../../core/glossary.md#term-project--project) declares for the AI agents that work on the project at the same time. The topology is the project's committed configuration, which every clone reads from the [default branch](../../core/glossary.md#term-default-branch--default-branch) ([DEC-059 point 1](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#1-the-topology-is-committed-configuration-read-from-the-default-branch)). A [change](../../core/glossary.md#term-change--change) to the topology binds once the change merges.

**Attributes:**

- its seats, in a list where each seat keeps its place (DEC-059 points [2](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#2-a-seat-has-a-name-a-role-an-agent-and-an-optional-scope) and [6](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology))
- the settings its seats share, such as the mode in which a seat is released (DEC-059 point 2)
- the [pools](../glossary.md#term-pool--pool) it declares, where it declares any ([DEC-061 point 1](../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#1-the-topology-declares-pools-and-each-seat-that-builds-names-those-it-serves))

**Relations:**

- It declares one seat or more (DEC-059 point 2).
- It may declare pools, which the seats that build serve (DEC-061 point 1).

**States:** None.

**Always true:**

- A topology names [workstreams](../glossary.md#term-workstream--workstream), and never changes a workstream ([DEC-045 point 3](../../../../.pkit/capabilities/project-management/decisions/DEC-045-named-per-user-instances.md#3-instances-reference-workstreams-1many-they-never-rebind-the-taxonomy)).
- Seats are only added at the end of the topology's list, and a seat that leaves stays in the list, marked retired (DEC-059 point 6).
- A topology never says which clone holds a seat ([DEC-058 point 1](../../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#1-what-a-person-reviews-is-configuration-and-what-changes-at-run-time-is-a-state-issue)).
- Code that cannot read the topology in full uses none of the authority the topology grants. Such code takes no work, no seat and no release by force ([DEC-061 point 9](../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#9-code-that-cannot-read-the-topology-in-full-uses-none-of-the-authority-it-grants)).

## Seat

Defined in [TERM-seat](../glossary.md#term-seat--seat).

**Why:** Each [clone](../glossary.md#term-clone--clone) runs with a job of its own, and the other clones must see which jobs are held. Which seats exist, and what each does, is what a person decides and reviews ([DEC-059](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md)).

A seat is one place in a [topology](../glossary.md#term-topology--topology), and at most one clone holds the seat at a time. The seat says whether the clone's agent plans, builds or does both, and which [agent definition](../../core/glossary.md#term-agent-definition--agent-definition) that agent follows. A clone takes a seat, and the clone's agent then acts as the seat says (DEC-059 points [2](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#2-a-seat-has-a-name-a-role-an-agent-and-an-optional-scope) and [4](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#4-a-clone-takes-a-seat-by-its-name-or-the-first-free-seat)).

**Attributes:**

- its name, which never changes and becomes the identity of the clone that holds the seat (DEC-059 points 2 and [6](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology), and [DEC-045 point 1](../../../../.pkit/capabilities/project-management/decisions/DEC-045-named-per-user-instances.md#1-instances-gain-a-human-readable-name))
- its number, its place in the topology's list, counted from one (DEC-059 point 6)
- whether its agent plans, builds or does both, as the planning agent, a worker agent or a lead agent (DEC-059 point 2)
- the agent definition its agent follows, the project-manager agent's by default (DEC-059 points 2 and [8](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#8-the-agent-a-seat-names-runs-the-seats-role-through-the-pm-skill))
- a [scope](../glossary.md#term-scope--scope), which is optional (DEC-059 point 2)
- the [pools](../glossary.md#term-pool--pool) it serves, where it builds and the topology declares pools ([DEC-061 point 1](../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#1-the-topology-declares-pools-and-each-seat-that-builds-names-those-it-serves))
- for a worker agent's seat, the worker's [directing seat](../glossary.md#term-directing-seat--directing-seat), a planning agent's or a lead agent's, which is optional (DEC-059 point 2)
- the number of its [state issue](../glossary.md#term-state-issue--state-issue) ([DEC-059 point 3](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#3-each-seat-has-a-state-issue-which-the-topology-names))
- its [pace](../glossary.md#term-pace--pace), the one the [project](../../core/glossary.md#term-project--project)'s configuration gives unless a lower one is set ([DEC-082 point 6](../../../../.pkit/capabilities/project-management/decisions/DEC-082-pace-of-subagents.md#6-a-workers-directing-seat-may-set-its-pace-and-a-person-may-set-any-seats))
- whether it is the [organizer seat](../glossary.md#term-organizer-seat--organizer-seat), whose clone may release other seats by force (DEC-059 point 2)

**Relations:**

- A topology declares the seat (DEC-059 point 2).
- At most one clone holds the seat at a time, and a clone holds at most one seat (DEC-059 point 4).
- A worker agent's seat may name one directing seat. A directing seat directs only the worker agents whose seats name it (DEC-059 point 2). It may set such a worker agent's pace, up to the one the project's configuration gives (DEC-082 point 6).
- A person may set any seat's pace within the same limit. No directing seat sets a pace past one a person set (DEC-082 point 6). A person's setting counts only where a user's account posts it, never a bot's ([DEC-083 point 1](../../../../.pkit/capabilities/project-management/decisions/DEC-083-person-pace-account.md#1-only-a-users-account-writes-a-persons-setting)).
- The seat has one state issue, which logs each clone that takes the seat or releases the seat. The state issue also names the seat's [recorded session](../glossary.md#term-recorded-session--recorded-session) (DEC-059 point 3). It logs each setting of the seat's pace too (DEC-082 point 6). The state issue logs a new recorded session only when the session changes ([DEC-081 point 4](../../../../.pkit/capabilities/project-management/decisions/DEC-081-delegation-between-seats.md#4-each-seats-state-issue-records-the-session-that-runs-the-seats-loop)).

**States:** A seat is free until a clone takes the seat, and is held until that clone releases the seat. In the first and most tolerant mode, nothing else frees the seat but a release by force, which the seat's state issue logs. A retired seat stays in the list. A clone that holds a retired seat releases the seat at the clone's next command (DEC-059 points [5](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#5-in-the-first-mode-a-seat-stays-taken-until-it-is-released) and 6).

**Always true:**

- A seat keeps its name and its number for as long as the topology lists the seat (DEC-059 points 2 and 6).

## Organizer seat

Defined in [TERM-organizer-seat](../glossary.md#term-organizer-seat--organizer-seat).

**Why:** A [seat](../glossary.md#term-seat--seat) that stays taken holds back its [clone](../glossary.md#term-clone--clone)'s work. The organizer seat's clone, or a person, frees such a seat, which frees that work too ([DEC-059](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md)).

An organizer seat is the one seat of a [topology](../glossary.md#term-topology--topology), where it has one, whose clone may release other seats by force. It is typically the planning agent's seat. Each release by force carries its reason, which the released seat's [state issue](../glossary.md#term-state-issue--state-issue) logs (DEC-059 points [2](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#2-a-seat-has-a-name-a-role-an-agent-and-an-optional-scope) and [5](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#5-in-the-first-mode-a-seat-stays-taken-until-it-is-released)).

**Attributes:** None.

**Relations:**

- A topology marks at most one seat as the organizer seat (DEC-059 point 2).
- Its clone may release any other seat by force (DEC-059 point 5).

**States:** None.

**Always true:**

- The release by force is its one privilege, which a reviewed [change](../../core/glossary.md#term-change--change) to the topology grants (DEC-059).
- That privilege rests on a [clone key](../glossary.md#term-clone-key--clone-key) each clone asserts, so the privilege catches mistakes and is no security boundary (DEC-059).

## Scope

Defined in [TERM-scope](../glossary.md#term-scope--scope).

**Why:** Some [seats](../glossary.md#term-seat--seat) do one [kind of work](../glossary.md#term-kind-of-work--kind-of-work) only, such as testing. A scope narrows the work such a seat's agent takes, and reserves nothing for that seat ([DEC-059](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md)).

A scope is the part of a [project](../../core/glossary.md#term-project--project)'s work that one agent of a [topology](../glossary.md#term-topology--topology) takes issues from. A scope names [workstreams](../glossary.md#term-workstream--workstream), kinds of work such as `test` or `docs`, or both ([DEC-059 point 7](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#7-work-reaches-agents-through-one-shared-pool)). A [Task](../glossary.md#term-task--task) falls in a scope where the Task matches each part the scope names. A seat with no scope takes from all the project's [ready Tasks](../glossary.md#term-ready-task--ready-task), or from all those of its [pools](../glossary.md#term-pool--pool) where the topology declares pools.

**Attributes:**

- the workstreams it names ([DEC-045 point 3](../../../../.pkit/capabilities/project-management/decisions/DEC-045-named-per-user-instances.md#3-instances-reference-workstreams-1many-they-never-rebind-the-taxonomy))
- the kinds of work it names (DEC-059 point 7)

**Relations:**

- A seat may give the seat's agent a scope ([DEC-059 point 2](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#2-a-seat-has-a-name-a-role-an-agent-and-an-optional-scope)).
- A scope names workstreams and kinds of work, and changes no workstream and no kind of work (DEC-045 point 3 and DEC-059 point 7).

**States:** None.

**Always true:**

- A scope reserves nothing for its seat, so the other seats keep all the ready Tasks (DEC-059 point 7).
- Where the topology declares pools, a scope narrows what its seat's pools hold ([DEC-061 point 1](../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#1-the-topology-declares-pools-and-each-seat-that-builds-names-those-it-serves)).
- A workstream that no seat may take is warned of, and never blocked. Several seats that may take one workstream draw no warning (DEC-059 point 7).

## Pool

Defined in [TERM-pool](../glossary.md#term-pool--pool).

**Why:** A person decides what each worker may take, and how many workers each [Milestone](../glossary.md#term-milestone--milestone)'s work gets. Milestones open and close often, so putting a Milestone's work into a pool changes no committed configuration ([DEC-061](../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md)).

A pool is a named set of a [project](../../core/glossary.md#term-project--project)'s open Milestones, whose work only the [seats](../glossary.md#term-seat--seat) serving the pool take of their own choosing. The [topology](../glossary.md#term-topology--topology) declares the pools, and each seat that builds names the pools it serves ([DEC-061 point 1](../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#1-the-topology-declares-pools-and-each-seat-that-builds-names-those-it-serves)). A person puts a Milestone, with each [Task](../glossary.md#term-task--task) in it, into a pool by a `Pool:` line in its description ([DEC-061 point 2](../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#2-a-milestone-joins-a-pool-by-a-line-in-its-description)). Where the topology declares no pool, every seat takes from the one shared pool of [ready Tasks](../glossary.md#term-ready-task--ready-task).

**Attributes:**

- its name, neutral and never changed, such as `alpha` (DEC-061 point 1)
- the open Milestones whose `Pool:` line names it (DEC-061 point 2)

**Relations:**

- A topology may declare it, and each seat that builds may serve it (DEC-061 point 1).
- A Milestone is in at most one pool, and a Task is in the pool of its own Milestone ([DEC-061 point 4](../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#4-a-task-is-in-the-pool-of-its-milestone)).
- A seat's [scope](../glossary.md#term-scope--scope) narrows what the seat's pools hold (DEC-061 point 1).
- Where the topology declares pools, a [batch plan](../glossary.md#term-batch-plan--batch-plan) names the pool of each [issue](../glossary.md#term-issue--issue)'s Milestone. So the person's approval covers each Task's pool ([DEC-061 point 6](../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#6-putting-work-into-a-pool-is-the-persons-act)).

**States:** None.

**Always true:**

- Only a person puts a Milestone or a Task into a pool, at a terminal or by `--yes` on the person's word (DEC-061 point 6). A Milestone's description logs that [consent](../../core/glossary.md#term-consent--consent) to its pool.
- A seat that builds takes of its own choosing only a ready Task in an open Milestone of its pools ([DEC-061 point 5](../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#5-a-seat-that-builds-chooses-its-work-only-from-its-pools)).
- Where the Milestones cannot be read, a seat takes nothing, never the whole Backlog ([DEC-061 point 8](../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#8-without-pools-the-shared-pool-stands-and-with-them-a-failure-takes-nothing)).
- Closing a Milestone rolls its open Tasks forward within its pool ([DEC-061 point 7](../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#7-closing-a-milestone-rolls-its-open-tasks-forward-within-its-pool)).

## Ready Task

Defined in [TERM-ready-task](../glossary.md#term-ready-task--ready-task).

**Why:** An agent that builds needs work that no other agent holds, and whose prerequisites are done. A [Task](../glossary.md#term-task--task) that meets both is ready, and the [seats](../glossary.md#term-seat--seat) that build take their work from the ready Tasks ([DEC-059 point 7](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#7-work-reaches-agents-through-one-shared-pool)).

A ready Task is a Task in Backlog that no [instance](../glossary.md#term-instance--instance) owns, and that is shown free of unfinished prerequisites (DEC-059 point 7). With the [checks of waits](../glossary.md#term-checks-of-waits--checks-of-waits) off, its `## Dependencies` section names no open [issue](../glossary.md#term-issue--issue). With them on, no [wait](../glossary.md#term-wait--wait) of its own or of an ancestor's is open (DEC-085 points [8](../../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#8-the-lifecycles-gates-read-the-waits) and [11](../../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#11-a-project-turns-the-checks-on-with-a-key)).

With the checks on, its waits must also be read in full, and it must declare them or that it waits for nothing. Otherwise nothing shows it free of unfinished prerequisites, so it is held back (DEC-085 point 8).

In a [project](../../core/glossary.md#term-project--project) with a [topology](../glossary.md#term-topology--topology), a Task In Progress whose [ownership](../glossary.md#term-ownership--ownership) no longer counts is ready too ([DEC-059 point 9](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#9-a-tasks-claim-is-released-renewed-lapses-and-is-checked-again)). Where the topology declares no [pool](../glossary.md#term-pool--pool), every seat shares the ready Tasks.

**Attributes:** None.

**Relations:**

- A seat that builds takes its next Task from the ready Tasks that fall in its [scope](../glossary.md#term-scope--scope) (DEC-059 point 7).
- Where the topology declares pools, a seat that builds takes only the ready Tasks of its pools ([DEC-061 point 5](../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#5-a-seat-that-builds-chooses-its-work-only-from-its-pools)).

**States:** A Task becomes ready once it is in Backlog with no [owner](../glossary.md#term-owner--owner) and is shown free of unfinished prerequisites. It stops being ready once an instance owns it. A Task In Progress becomes ready again once its ownership stops counting (DEC-059 point 9).

**Always true:**

- A Task in Backlog that a worker's own instance owns is no ready Task (DEC-059 point 7).

## Clone

Defined in [TERM-clone](../glossary.md#term-clone--clone).

**Why:** One person's agents often work at once, each in a working copy of its own under one account. The [system](../../core/glossary.md#term-system--system) must tell each copy's work apart, so each copy keeps an identity of its own ([DEC-035 point 1](../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#1-activation-is-per-clone-and-opt-in) and [DEC-059 point 6](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology)).

A clone is a working copy of a [project](../../core/glossary.md#term-project--project)'s repository on one machine. A clone becomes an [instance](../glossary.md#term-instance--instance) once it sets a number, or once it takes a [seat](../glossary.md#term-seat--seat) in a project with a [topology](../glossary.md#term-topology--topology). The clone keeps its number, its [clone key](../glossary.md#term-clone-key--clone-key) and its seat in a file it never commits.

**Attributes:**

- its number, where it set one or took a seat (DEC-035 point 1 and DEC-059 point 6)
- its clone key, which it generates the first time it takes a seat ([DEC-058 point 5](../../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#5-a-claim-on-a-state-issue-takes-the-shape-of-a-claim-on-a-task))
- the name of the seat it holds, where it holds one ([DEC-059 point 4](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#4-a-clone-takes-a-seat-by-its-name-or-the-first-free-seat))

**Relations:**

- A clone with a number is an instance (DEC-035 point 1).
- A clone holds at most one seat (DEC-059 point 4).
- A linked worktree of a clone that keeps no identity of its own shares the clone's number, clone key and seat. So a session in the worktree acts as the clone (DEC-035 point 1 and DEC-059 point 6).

**States:** None.

**Always true:**

- In a project with a topology, a clone that holds no seat marks no [issue](../glossary.md#term-issue--issue), and is guarded by nothing (DEC-059 point 6).
- Under a credential that names no user's account, such as a GitHub App's, a clone claims no issue, whatever its number. The system still reads the [owner](../glossary.md#term-owner--owner) for such a clone. So the system refuses a [Task](../glossary.md#term-task--task) an instance owns, unless a [bypass](../glossary.md#term-bypass--bypass) gives a reason ([DEC-076 point 4](../../../../.pkit/capabilities/project-management/decisions/DEC-076-app-credentials.md#4-start-work-keeps-its-refusal-against-the-person-the-agent-works-for)). In a project with a topology, such a clone takes no seat that builds, and starts no Task ([DEC-076 point 6](../../../../.pkit/capabilities/project-management/decisions/DEC-076-app-credentials.md#6-in-a-project-with-a-topology-a-clone-under-such-a-credential-builds-nothing)).

## Clone key

Defined in [TERM-clone-key](../glossary.md#term-clone-key--clone-key).

**Why:** One person's [clones](../glossary.md#term-clone--clone) act under one GitHub account, and a clone may have no number yet, since a [seat](../glossary.md#term-seat--seat) may be what gives it one. So a read after a clone takes a seat must tell that clone apart by something else ([DEC-058](../../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md)).

A clone key is the identifier a clone generates the first time it takes a seat. The clone keeps it beside its number, in a file it never commits ([DEC-058 point 5](../../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#5-a-claim-on-a-state-issue-takes-the-shape-of-a-claim-on-a-task)). It outlives every session in the clone, so a new session takes up the seat the clone holds ([DEC-059 point 4](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#4-a-clone-takes-a-seat-by-its-name-or-the-first-free-seat)).

**Attributes:** None.

**Relations:**

- A clone generates one clone key, and keeps it (DEC-058 point 5).
- A clone's taking of a seat names its clone key, on the seat's [state issue](../glossary.md#term-state-issue--state-issue) (DEC-058 point 5).
- An [ownership](../glossary.md#term-ownership--ownership) in a [project](../../core/glossary.md#term-project--project) with a [topology](../glossary.md#term-topology--topology) names the clone key ([DEC-059 point 9](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#9-a-tasks-claim-is-released-renewed-lapses-and-is-checked-again)).

**States:** None.

**Always true:**

- No commit carries a clone key ([DEC-035 point 1](../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#1-activation-is-per-clone-and-opt-in) and DEC-058 point 5).

## Instance

Defined in [TERM-instance](../glossary.md#term-instance--instance).

**Why:** One person's [clones](../glossary.md#term-clone--clone) all act under one GitHub account. Without a mark for each clone, no clone can tell which work in flight is the clone's own. The clones then step on each other ([DEC-035](../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md)).

An instance is a clone of a [project](../../core/glossary.md#term-project--project)'s repository with a separate number. In a project with a [topology](../glossary.md#term-topology--topology), a clone that holds a [seat](../glossary.md#term-seat--seat) is an instance, with the seat's name and number ([DEC-059 point 6](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology)). Sessions start and end in an instance, and the instance's identity stays. A clone with no number works as clones did before instances existed.

**Attributes:**

- its number, typed into the clone from a set of four numbers for each person (DEC-035 points [1](../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#1-activation-is-per-clone-and-opt-in) and [2](../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#2-ownership-is-carried-by-a-marker-paired-with-the-assignee)). In a project with a topology, the number is the number of the clone's seat (DEC-059 point 6)
- its name, such as `data`, which is the name of the clone's seat in a project with a topology ([DEC-045 point 1](../../../../.pkit/capabilities/project-management/decisions/DEC-045-named-per-user-instances.md#1-instances-gain-a-human-readable-name))
- its [clone key](../glossary.md#term-clone-key--clone-key), which the clone generates the first time the clone takes a seat ([DEC-058 point 5](../../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#5-a-claim-on-a-state-issue-takes-the-shape-of-a-claim-on-a-task))

**Relations:**

- An agent of a topology works in one instance ([DEC-059 point 4](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#4-a-clone-takes-a-seat-by-its-name-or-the-first-free-seat)).
- An instance holds at most one seat (DEC-059 point 4).
- An instance may be the [owner](../glossary.md#term-owner--owner) of issues ([DEC-035 point 3](../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#3-a-clone-claims-at-creation-for-the-whole-tree)).
- A helper agent that a lead agent starts acts as the lead's instance (DEC-059 point 6).
- A [builder agent](../glossary.md#term-builder-agent--builder-agent) that the build command starts for a worker agent's [Task](../glossary.md#term-task--task) acts as no instance. The worker agent makes each write as the worker agent's seat (DEC-059 point 6).

**States:** A clone becomes an instance once the clone sets a number, or, in a project with a topology, once the clone takes a seat. The clone stops being an instance when the number is cleared, or when the clone's seat is released (DEC-035 point 1 and DEC-059 point 6).

**Always true:**

- A typed number and the clone key are kept in a file of the clone that is never committed. The clone key is named only on issues and [state issues](../glossary.md#term-state-issue--state-issue) (DEC-035 point 1 and DEC-058 point 5).
- Every command that acts as an instance confirms the clone's seat before the command writes (DEC-059 point 6).
- An instance is never an input to a move of the [issue lifecycle](../glossary.md#term-issue-lifecycle--issue-lifecycle) ([DEC-035 point 8](../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#8-the-instance-marker-is-a-pm-domain-side-effect-never-engine-state)).

## Owner

Defined in [TERM-owner](../glossary.md#term-owner--owner).

**Why:** Each [clone](../glossary.md#term-clone--clone) must see which work is another clone's, and be kept from acting on that work. GitHub offers no atomic claim, so the owner lets a clash be caught and resolved, though not prevented ([DEC-035](../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md)).

The owner of an [issue](../glossary.md#term-issue--issue) is the [instance](../glossary.md#term-instance--instance) the issue belongs to, paired with the issue's assignee. The same person's other instances see the issue as another instance's, and leave the issue alone. Different people's instances never mix, since the owner pairs the number with the assignee ([DEC-035 point 2](../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#2-ownership-is-carried-by-a-marker-paired-with-the-assignee)). An [ownership](../glossary.md#term-ownership--ownership) makes an instance the owner of an issue.

**Attributes:**

- the assignee and the instance's number (DEC-035 point 2)
- where the owner is written: a label, or a log of comments on the issue with a summary in the issue's description. A [project](../../core/glossary.md#term-project--project) with a [topology](../glossary.md#term-topology--topology) keeps the log of comments ([DEC-043](../../../../.pkit/capabilities/project-management/decisions/DEC-043-ownership-substrate-selection.md) points 2 to 4).

**Relations:**

- An issue has at most one owner once a clash is resolved ([DEC-035 point 6](../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#6-the-clash-guard-catches-and-resolves-it-does-not-lock)).
- An instance that files work owns all of that work, the parents and the Tasks under the parents ([DEC-035 point 3](../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#3-a-clone-claims-at-creation-for-the-whole-tree)). In a project with a topology, a lead agent's instance owns only the work the lead agent files to build itself ([DEC-081 point 3](../../../../.pkit/capabilities/project-management/decisions/DEC-081-delegation-between-seats.md#3-the-topology-names-the-seat-that-directs-each-worker)).
- The planning agent files all its work with no owner. So does a lead agent, for the work the lead agent leaves to worker agents. That work joins the [ready Tasks](../glossary.md#term-ready-task--ready-task) that every [seat](../glossary.md#term-seat--seat) shares ([DEC-059 point 7](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#7-work-reaches-agents-through-one-shared-pool) and DEC-081 point 3). Where the topology declares [pools](../glossary.md#term-pool--pool), that work joins the pool of each [Task](../glossary.md#term-task--task)'s [Milestone](../glossary.md#term-milestone--milestone) ([DEC-061 point 4](../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#4-a-task-is-in-the-pool-of-its-milestone)).

**States:** An issue has no owner until an instance starts the issue, or files the issue and so claims it. A hand-over moves the owner to another instance. A close, a move back from In Progress, or a new assignee clears the owner (DEC-035 points 3 to 5).

**Always true:**

- Two instances that take one issue at the same instant end with one owner, the lower number (DEC-035 point 6).
- The owner is never an input to a check the [backbone](../../core/glossary.md#term-backbone--backbone)'s engine makes, a move of the [issue lifecycle](../glossary.md#term-issue-lifecycle--issue-lifecycle) or the [cascade](../glossary.md#term-cascade--cascade). [DEC-035 point 8](../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#8-the-instance-marker-is-a-pm-domain-side-effect-never-engine-state) and [DEC-043 point 6](../../../../.pkit/capabilities/project-management/decisions/DEC-043-ownership-substrate-selection.md#6-realm-blindness-is-preserved) decide this.
- In the comment log, the comments are the record, and the summary in the description is rebuilt from the comments (DEC-043 points [3](../../../../.pkit/capabilities/project-management/decisions/DEC-043-ownership-substrate-selection.md#3-in-comment-mode-the-source-of-truth-is-a-per-instance-append-only-ownership-event-log) and [4](../../../../.pkit/capabilities/project-management/decisions/DEC-043-ownership-substrate-selection.md#4-the-current-owner-is-mirrored-into-the-issue-description-as-a-derived-regenerable-view)).

## Ownership

Defined in [TERM-ownership](../glossary.md#term-ownership--ownership).

**Why:** In a [project](../../core/glossary.md#term-project--project) with a [topology](../glossary.md#term-topology--topology), a [clone](../glossary.md#term-clone--clone) may die or lose its [seat](../glossary.md#term-seat--seat) while it owns work. Its ownership must then stop counting, so that another agent can take the work over ([DEC-059 point 9](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#9-a-tasks-claim-is-released-renewed-lapses-and-is-checked-again)).

An ownership is the mark that makes an [instance](../glossary.md#term-instance--instance) the [owner](../glossary.md#term-owner--owner) of an [issue](../glossary.md#term-issue--issue). In a project with a topology, an ownership names the seat, the seat's number and the [clone key](../glossary.md#term-clone-key--clone-key). It counts only while that clone holds that seat. The owner's work renews it (DEC-059 point 9).

**Attributes:**

- the instance it makes the owner, paired with the assignee ([DEC-035 point 2](../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#2-ownership-is-carried-by-a-marker-paired-with-the-assignee))
- the seat, the seat's number and the clone key, in a project with a topology (DEC-059 point 9)
- the time GitHub records for its writing and for each renewal (DEC-059 point 9)

**Relations:**

- It makes one instance the owner of one issue (DEC-035 point 2).
- A release, a close or a hand-over ends it ([DEC-035 point 4](../../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#4-ownership-releases-when-the-work-ends-or-stops-and-transfers-on-reclaim)).

**States:** An ownership counts from its writing. In a project with a topology, an ownership of a [Task](../glossary.md#term-task--task) In Progress lapses once nothing renews it, unless the Task's build waits. Any ownership stops counting once its seat is released (DEC-059 point 9 and [DEC-063 point 6](../../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md#6-a-question-goes-to-whoever-may-answer-it-and-the-build-resumes)).

**Always true:**

- An ownership that no longer counts is no ownership, so such an ownership never makes a command refuse (DEC-059 point 9).
- Renewal and lapse use the time GitHub records for each comment, never a clone's clock (DEC-059 point 9).
- An ownership of a Task in Review, or of a Task in Backlog, never lapses (DEC-059 point 9).

## State issue

Defined in [TERM-state-issue](../glossary.md#term-state-issue--state-issue).

**Why:** Some shared data takes new values while agents work, with no review of each value, such as which [clone](../glossary.md#term-clone--clone) holds a [seat](../glossary.md#term-seat--seat). That data belongs to no [issue](../glossary.md#term-issue--issue) of work. Committed configuration would need a merge for each new value. An issue of work would come under every check that work is held to: its type, its parent, its classification and its state ([DEC-058](../../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md)).

A state issue holds one piece of shared data that changes while agents work, named by a key, such as a seat's name. A state issue sits outside the hierarchy of work, and no one builds a state issue. The state issue's comments log each new value. The state issue's description shows the current value, rebuilt from the comments (DEC-058 points 2 to 4).

**Attributes:**

- its key, such as the name of one seat ([DEC-058 point 2](../../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#2-a-state-issue-holds-one-piece-of-state-named-by-its-key))
- the parts its data holds, such as who holds a seat and the seat's [pace](../glossary.md#term-pace--pace) (DEC-058 point 2)
- a hidden marker that says the issue is a state issue, and gives the state issue's key (DEC-058 point 2)
- its comments, each logging one new value, and its description, which shows the current value ([DEC-058 point 4](../../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#4-the-comments-are-the-record-and-the-description-shows-the-current-state))

**Relations:**

- Each seat has one state issue, which the [topology](../glossary.md#term-topology--topology) names by the state issue's number ([DEC-059 point 3](../../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#3-each-seat-has-a-state-issue-which-the-topology-names)).
- A state issue is no issue of work. A state issue takes none of the four types, and has no parent and no children ([DEC-058 point 3](../../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#3-it-sits-outside-the-work-hierarchy-and-the-lifecycle)).

**States:** A state issue is open while its data is in use, and closed once the data leaves use. A state issue closed by hand while still in use is reopened by the next command that writes to the state issue (DEC-058 point 3).

**Always true:**

- A comment counts only where its author may write to the repository (DEC-058 point 4).
- Where a state issue's data says who holds a seat or the like, the first comment that takes a free seat holds. A later comment, while the seat is held, counts for nothing ([DEC-058 point 6](../../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#6-the-first-claim-on-a-free-state-holds)).
- Every listing, check and plan of work leaves state issues out. A state issue is never an input to a check the [backbone](../../core/glossary.md#term-backbone--backbone)'s engine makes, a move of the [issue lifecycle](../glossary.md#term-issue-lifecycle--issue-lifecycle) or the [cascade](../glossary.md#term-cascade--cascade). DEC-058 point 3 decides both.

## Builder agent

Defined in [TERM-builder-agent](../glossary.md#term-builder-agent--builder-agent).

**Why:** A worker that builds [Task](../glossary.md#term-task--task) after Task in one session carries each Task's context into the next. A fresh agent for each Task sees only what the Task says, and the [seat](../glossary.md#term-seat--seat) keeps each write that is the seat's to make ([DEC-063](../../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md)).

A builder agent is an AI agent that the build command starts in a fresh session, for one of a worker agent's Tasks. It runs in a sandboxed [clone](../glossary.md#term-clone--clone) of its own, and sees only a brief the command writes from the Task. It ends with a result or a question. The worker agent then checks the work, pushes it and opens the [pull request](../../core/glossary.md#term-pull-request--pull-request) (DEC-063 points [1](../../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md#1-the-build-command-is-the-only-way-a-workers-task-is-built), [3](../../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md#3-the-brief-is-written-from-the-task-never-from-the-seats-session) and [5](../../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md#5-the-builder-ends-its-run-with-a-result-or-a-question)).

**Attributes:**

- its brief, kept on the Task with the build's record (DEC-063 point 3)
- how its run ended: with a result, or with a question (DEC-063 point 5)

**Relations:**

- The build command starts one for each build of a worker agent's Task, fix rounds and merges that resolve a conflict included (DEC-063 point 1).
- Its question goes to a person, or for advice to an agent the [project](../../core/glossary.md#term-project--project) names. It never goes to the seat's own session ([DEC-063 point 6](../../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md#6-a-question-goes-to-whoever-may-answer-it-and-the-build-resumes)).

**States:** A builder agent runs until it ends with a result or a question. A question waits on the Task, and the build resumes once the question has its reply (DEC-063 points 5 and 6).

**Always true:**

- A builder agent writes nothing to GitHub, pushes nothing, starts no agent, and acts as no [instance](../glossary.md#term-instance--instance) ([DEC-063 point 4](../../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md#4-the-builder-runs-in-a-sandboxed-clone-of-its-own-under-rules-that-leave-the-seats-writes-to-the-seat)).
- A commit on a worker agent's Task branch that no recorded build produced is refused before the Task moves on (DEC-063 point 1).

## What is built on these concepts

Each concept below lists the use cases, journeys and requirements whose text links its term.

**Topology:**

- [UC-061 — Move my issue through its lifecycle, each move checked](../use-case-model/use-cases/020-file-and-move/UC-061-move-issue.md)
- [UC-063 — Plan an intent into an EPIC and its work, filed once I approve the batch plan](../use-case-model/use-cases/010-plan/UC-063-plan-intent.md)
- [UC-064 — Define the Milestones and workstreams the work falls into, and roll a date-based Milestone forward](../use-case-model/use-cases/010-plan/UC-064-define-milestones-and-workstreams.md)
- [UC-082 — Set up my project's topology in the project's committed configuration, so that every clone reads the same seats](../use-case-model/use-cases/040-work-in-parallel/UC-082-set-up-topology.md)
- [UC-083 — Plan an intent into Tasks that one agent can each finish](../use-case-model/use-cases/040-work-in-parallel/UC-083-plan-across-scopes.md)
- [UC-084 — Take my next ready Task, and build it up to its merge](../use-case-model/use-cases/040-work-in-parallel/UC-084-take-next-task.md)
- [UC-085 — Never work on a Task another agent already works on](../use-case-model/use-cases/040-work-in-parallel/UC-085-leave-task-to-its-owner.md)
- [UC-087 — Hand the next piece of the work to the agent of the scope that holds that piece](../use-case-model/use-cases/040-work-in-parallel/UC-087-hand-over-to-next-scope.md)
- [UC-088 — Delegate a Task of my scope to a helper agent](../use-case-model/use-cases/040-work-in-parallel/UC-088-delegate-to-agent.md)
- [UC-090 — See which agent works on which issue, without visiting each agent](../use-case-model/use-cases/040-work-in-parallel/UC-090-see-who-works-on-what.md)
- [UC-091 — Measure one topology against another on comparable work](../use-case-model/use-cases/040-work-in-parallel/UC-091-measure-topologies.md)
- [UC-092 — Take a seat of my project's topology for my clone, and act as that seat's agent](../use-case-model/use-cases/040-work-in-parallel/UC-092-take-seat.md)
- [JRN-004 — Set up the topology my project runs, and adjust the topology on what I measure](../use-case-model/journeys/JRN-004-set-up-and-adjust-topology.md)
- [REQ-062 · Functional · An instance's work in flight is found again only from GitHub, the instance's number and, under a topology, the clone key](../requirements/functional/040-work-in-parallel/REQ-062-work-found-from-tracker.md)

**Seat:**

- [UC-061 — Move my issue through its lifecycle, each move checked](../use-case-model/use-cases/020-file-and-move/UC-061-move-issue.md)
- [UC-062 — Have the reviewers my change requires review my pull request, and land it](../use-case-model/use-cases/030-review-and-land/UC-062-review-and-land.md)
- [UC-082 — Set up my project's topology in the project's committed configuration, so that every clone reads the same seats](../use-case-model/use-cases/040-work-in-parallel/UC-082-set-up-topology.md)
- [UC-083 — Plan an intent into Tasks that one agent can each finish](../use-case-model/use-cases/040-work-in-parallel/UC-083-plan-across-scopes.md)
- [UC-084 — Take my next ready Task, and build it up to its merge](../use-case-model/use-cases/040-work-in-parallel/UC-084-take-next-task.md)
- [UC-085 — Never work on a Task another agent already works on](../use-case-model/use-cases/040-work-in-parallel/UC-085-leave-task-to-its-owner.md)
- [UC-086 — Take up my instance's work after my session died](../use-case-model/use-cases/040-work-in-parallel/UC-086-resume-after-session-died.md)
- [UC-087 — Hand the next piece of the work to the agent of the scope that holds that piece](../use-case-model/use-cases/040-work-in-parallel/UC-087-hand-over-to-next-scope.md)
- [UC-088 — Delegate a Task of my scope to a helper agent](../use-case-model/use-cases/040-work-in-parallel/UC-088-delegate-to-agent.md)
- [UC-090 — See which agent works on which issue, without visiting each agent](../use-case-model/use-cases/040-work-in-parallel/UC-090-see-who-works-on-what.md)
- [UC-091 — Measure one topology against another on comparable work](../use-case-model/use-cases/040-work-in-parallel/UC-091-measure-topologies.md)
- [UC-092 — Take a seat of my project's topology for my clone, and act as that seat's agent](../use-case-model/use-cases/040-work-in-parallel/UC-092-take-seat.md)
- [JRN-004 — Set up the topology my project runs, and adjust the topology on what I measure](../use-case-model/journeys/JRN-004-set-up-and-adjust-topology.md)
- [JRN-013 — Build my next Task, and land it while other agents land theirs](../use-case-model/journeys/JRN-013-build-and-land-next-task.md)
- [REQ-062 · Functional · An instance's work in flight is found again only from GitHub, the instance's number and, under a topology, the clone key](../requirements/functional/040-work-in-parallel/REQ-062-work-found-from-tracker.md)

**Organizer seat:**

- [UC-082 — Set up my project's topology in the project's committed configuration, so that every clone reads the same seats](../use-case-model/use-cases/040-work-in-parallel/UC-082-set-up-topology.md)
- [UC-092 — Take a seat of my project's topology for my clone, and act as that seat's agent](../use-case-model/use-cases/040-work-in-parallel/UC-092-take-seat.md)

**Scope:**

- [UC-082 — Set up my project's topology in the project's committed configuration, so that every clone reads the same seats](../use-case-model/use-cases/040-work-in-parallel/UC-082-set-up-topology.md)
- [UC-083 — Plan an intent into Tasks that one agent can each finish](../use-case-model/use-cases/040-work-in-parallel/UC-083-plan-across-scopes.md)
- [UC-084 — Take my next ready Task, and build it up to its merge](../use-case-model/use-cases/040-work-in-parallel/UC-084-take-next-task.md)
- [UC-085 — Never work on a Task another agent already works on](../use-case-model/use-cases/040-work-in-parallel/UC-085-leave-task-to-its-owner.md)
- [UC-087 — Hand the next piece of the work to the agent of the scope that holds that piece](../use-case-model/use-cases/040-work-in-parallel/UC-087-hand-over-to-next-scope.md)
- [UC-088 — Delegate a Task of my scope to a helper agent](../use-case-model/use-cases/040-work-in-parallel/UC-088-delegate-to-agent.md)
- [JRN-004 — Set up the topology my project runs, and adjust the topology on what I measure](../use-case-model/journeys/JRN-004-set-up-and-adjust-topology.md)
- [JRN-013 — Build my next Task, and land it while other agents land theirs](../use-case-model/journeys/JRN-013-build-and-land-next-task.md)

**Pool:**

- [UC-060 — File a Task under its parent, its title and body checked as it is filed](../use-case-model/use-cases/020-file-and-move/UC-060-file-task.md)
- [UC-061 — Move my issue through its lifecycle, each move checked](../use-case-model/use-cases/020-file-and-move/UC-061-move-issue.md)
- [UC-063 — Plan an intent into an EPIC and its work, filed once I approve the batch plan](../use-case-model/use-cases/010-plan/UC-063-plan-intent.md)
- [UC-064 — Define the Milestones and workstreams the work falls into, and roll a date-based Milestone forward](../use-case-model/use-cases/010-plan/UC-064-define-milestones-and-workstreams.md)
- [UC-082 — Set up my project's topology in the project's committed configuration, so that every clone reads the same seats](../use-case-model/use-cases/040-work-in-parallel/UC-082-set-up-topology.md)
- [UC-083 — Plan an intent into Tasks that one agent can each finish](../use-case-model/use-cases/040-work-in-parallel/UC-083-plan-across-scopes.md)
- [UC-084 — Take my next ready Task, and build it up to its merge](../use-case-model/use-cases/040-work-in-parallel/UC-084-take-next-task.md)
- [UC-087 — Hand the next piece of the work to the agent of the scope that holds that piece](../use-case-model/use-cases/040-work-in-parallel/UC-087-hand-over-to-next-scope.md)
- [UC-090 — See which agent works on which issue, without visiting each agent](../use-case-model/use-cases/040-work-in-parallel/UC-090-see-who-works-on-what.md)
- [UC-092 — Take a seat of my project's topology for my clone, and act as that seat's agent](../use-case-model/use-cases/040-work-in-parallel/UC-092-take-seat.md)
- [JRN-004 — Set up the topology my project runs, and adjust the topology on what I measure](../use-case-model/journeys/JRN-004-set-up-and-adjust-topology.md)

**Ready Task:**

- [UC-082 — Set up my project's topology in the project's committed configuration, so that every clone reads the same seats](../use-case-model/use-cases/040-work-in-parallel/UC-082-set-up-topology.md)
- [UC-083 — Plan an intent into Tasks that one agent can each finish](../use-case-model/use-cases/040-work-in-parallel/UC-083-plan-across-scopes.md)
- [UC-084 — Take my next ready Task, and build it up to its merge](../use-case-model/use-cases/040-work-in-parallel/UC-084-take-next-task.md)
- [UC-086 — Take up my instance's work after my session died](../use-case-model/use-cases/040-work-in-parallel/UC-086-resume-after-session-died.md)
- [JRN-013 — Build my next Task, and land it while other agents land theirs](../use-case-model/journeys/JRN-013-build-and-land-next-task.md)

**Clone:**

- [UC-061 — Move my issue through its lifecycle, each move checked](../use-case-model/use-cases/020-file-and-move/UC-061-move-issue.md)
- [UC-062 — Have the reviewers my change requires review my pull request, and land it](../use-case-model/use-cases/030-review-and-land/UC-062-review-and-land.md)
- [UC-063 — Plan an intent into an EPIC and its work, filed once I approve the batch plan](../use-case-model/use-cases/010-plan/UC-063-plan-intent.md)
- [UC-082 — Set up my project's topology in the project's committed configuration, so that every clone reads the same seats](../use-case-model/use-cases/040-work-in-parallel/UC-082-set-up-topology.md)
- [UC-083 — Plan an intent into Tasks that one agent can each finish](../use-case-model/use-cases/040-work-in-parallel/UC-083-plan-across-scopes.md)
- [UC-084 — Take my next ready Task, and build it up to its merge](../use-case-model/use-cases/040-work-in-parallel/UC-084-take-next-task.md)
- [UC-085 — Never work on a Task another agent already works on](../use-case-model/use-cases/040-work-in-parallel/UC-085-leave-task-to-its-owner.md)
- [UC-086 — Take up my instance's work after my session died](../use-case-model/use-cases/040-work-in-parallel/UC-086-resume-after-session-died.md)
- [UC-088 — Delegate a Task of my scope to a helper agent](../use-case-model/use-cases/040-work-in-parallel/UC-088-delegate-to-agent.md)
- [UC-089 — Land my Task while other agents land theirs](../use-case-model/use-cases/040-work-in-parallel/UC-089-land-alongside-others.md)
- [UC-090 — See which agent works on which issue, without visiting each agent](../use-case-model/use-cases/040-work-in-parallel/UC-090-see-who-works-on-what.md)
- [UC-092 — Take a seat of my project's topology for my clone, and act as that seat's agent](../use-case-model/use-cases/040-work-in-parallel/UC-092-take-seat.md)
- [JRN-004 — Set up the topology my project runs, and adjust the topology on what I measure](../use-case-model/journeys/JRN-004-set-up-and-adjust-topology.md)
- [JRN-013 — Build my next Task, and land it while other agents land theirs](../use-case-model/journeys/JRN-013-build-and-land-next-task.md)
- [REQ-062 · Functional · An instance's work in flight is found again only from GitHub, the instance's number and, under a topology, the clone key](../requirements/functional/040-work-in-parallel/REQ-062-work-found-from-tracker.md)

**Clone key:**

- [UC-084 — Take my next ready Task, and build it up to its merge](../use-case-model/use-cases/040-work-in-parallel/UC-084-take-next-task.md)
- [UC-086 — Take up my instance's work after my session died](../use-case-model/use-cases/040-work-in-parallel/UC-086-resume-after-session-died.md)
- [UC-092 — Take a seat of my project's topology for my clone, and act as that seat's agent](../use-case-model/use-cases/040-work-in-parallel/UC-092-take-seat.md)
- [REQ-062 · Functional · An instance's work in flight is found again only from GitHub, the instance's number and, under a topology, the clone key](../requirements/functional/040-work-in-parallel/REQ-062-work-found-from-tracker.md)

**Instance:**

- [UC-061 — Move my issue through its lifecycle, each move checked](../use-case-model/use-cases/020-file-and-move/UC-061-move-issue.md)
- [UC-062 — Have the reviewers my change requires review my pull request, and land it](../use-case-model/use-cases/030-review-and-land/UC-062-review-and-land.md)
- [UC-083 — Plan an intent into Tasks that one agent can each finish](../use-case-model/use-cases/040-work-in-parallel/UC-083-plan-across-scopes.md)
- [UC-084 — Take my next ready Task, and build it up to its merge](../use-case-model/use-cases/040-work-in-parallel/UC-084-take-next-task.md)
- [UC-085 — Never work on a Task another agent already works on](../use-case-model/use-cases/040-work-in-parallel/UC-085-leave-task-to-its-owner.md)
- [UC-086 — Take up my instance's work after my session died](../use-case-model/use-cases/040-work-in-parallel/UC-086-resume-after-session-died.md)
- [UC-087 — Hand the next piece of the work to the agent of the scope that holds that piece](../use-case-model/use-cases/040-work-in-parallel/UC-087-hand-over-to-next-scope.md)
- [UC-088 — Delegate a Task of my scope to a helper agent](../use-case-model/use-cases/040-work-in-parallel/UC-088-delegate-to-agent.md)
- [UC-090 — See which agent works on which issue, without visiting each agent](../use-case-model/use-cases/040-work-in-parallel/UC-090-see-who-works-on-what.md)
- [UC-092 — Take a seat of my project's topology for my clone, and act as that seat's agent](../use-case-model/use-cases/040-work-in-parallel/UC-092-take-seat.md)
- [REQ-061 · Functional · No two instances keep working on one issue](../requirements/functional/040-work-in-parallel/REQ-061-one-owner-per-issue.md)
- [REQ-062 · Functional · An instance's work in flight is found again only from GitHub, the instance's number and, under a topology, the clone key](../requirements/functional/040-work-in-parallel/REQ-062-work-found-from-tracker.md)

**Owner:**

- [UC-061 — Move my issue through its lifecycle, each move checked](../use-case-model/use-cases/020-file-and-move/UC-061-move-issue.md)
- [UC-062 — Have the reviewers my change requires review my pull request, and land it](../use-case-model/use-cases/030-review-and-land/UC-062-review-and-land.md)
- [UC-082 — Set up my project's topology in the project's committed configuration, so that every clone reads the same seats](../use-case-model/use-cases/040-work-in-parallel/UC-082-set-up-topology.md)
- [UC-083 — Plan an intent into Tasks that one agent can each finish](../use-case-model/use-cases/040-work-in-parallel/UC-083-plan-across-scopes.md)
- [UC-084 — Take my next ready Task, and build it up to its merge](../use-case-model/use-cases/040-work-in-parallel/UC-084-take-next-task.md)
- [UC-085 — Never work on a Task another agent already works on](../use-case-model/use-cases/040-work-in-parallel/UC-085-leave-task-to-its-owner.md)
- [UC-086 — Take up my instance's work after my session died](../use-case-model/use-cases/040-work-in-parallel/UC-086-resume-after-session-died.md)
- [UC-087 — Hand the next piece of the work to the agent of the scope that holds that piece](../use-case-model/use-cases/040-work-in-parallel/UC-087-hand-over-to-next-scope.md)
- [UC-088 — Delegate a Task of my scope to a helper agent](../use-case-model/use-cases/040-work-in-parallel/UC-088-delegate-to-agent.md)
- [UC-090 — See which agent works on which issue, without visiting each agent](../use-case-model/use-cases/040-work-in-parallel/UC-090-see-who-works-on-what.md)
- [UC-092 — Take a seat of my project's topology for my clone, and act as that seat's agent](../use-case-model/use-cases/040-work-in-parallel/UC-092-take-seat.md)
- [JRN-004 — Set up the topology my project runs, and adjust the topology on what I measure](../use-case-model/journeys/JRN-004-set-up-and-adjust-topology.md)
- [REQ-062 · Functional · An instance's work in flight is found again only from GitHub, the instance's number and, under a topology, the clone key](../requirements/functional/040-work-in-parallel/REQ-062-work-found-from-tracker.md)

**Ownership:**

- [UC-061 — Move my issue through its lifecycle, each move checked](../use-case-model/use-cases/020-file-and-move/UC-061-move-issue.md)
- [UC-082 — Set up my project's topology in the project's committed configuration, so that every clone reads the same seats](../use-case-model/use-cases/040-work-in-parallel/UC-082-set-up-topology.md)
- [UC-084 — Take my next ready Task, and build it up to its merge](../use-case-model/use-cases/040-work-in-parallel/UC-084-take-next-task.md)
- [UC-085 — Never work on a Task another agent already works on](../use-case-model/use-cases/040-work-in-parallel/UC-085-leave-task-to-its-owner.md)
- [UC-086 — Take up my instance's work after my session died](../use-case-model/use-cases/040-work-in-parallel/UC-086-resume-after-session-died.md)
- [UC-091 — Measure one topology against another on comparable work](../use-case-model/use-cases/040-work-in-parallel/UC-091-measure-topologies.md)
- [REQ-061 · Functional · No two instances keep working on one issue](../requirements/functional/040-work-in-parallel/REQ-061-one-owner-per-issue.md)
- [REQ-062 · Functional · An instance's work in flight is found again only from GitHub, the instance's number and, under a topology, the clone key](../requirements/functional/040-work-in-parallel/REQ-062-work-found-from-tracker.md)

**State issue:**

- [UC-064 — Define the Milestones and workstreams the work falls into, and roll a date-based Milestone forward](../use-case-model/use-cases/010-plan/UC-064-define-milestones-and-workstreams.md)
- [UC-082 — Set up my project's topology in the project's committed configuration, so that every clone reads the same seats](../use-case-model/use-cases/040-work-in-parallel/UC-082-set-up-topology.md)
- [UC-085 — Never work on a Task another agent already works on](../use-case-model/use-cases/040-work-in-parallel/UC-085-leave-task-to-its-owner.md)
- [UC-090 — See which agent works on which issue, without visiting each agent](../use-case-model/use-cases/040-work-in-parallel/UC-090-see-who-works-on-what.md)
- [UC-092 — Take a seat of my project's topology for my clone, and act as that seat's agent](../use-case-model/use-cases/040-work-in-parallel/UC-092-take-seat.md)

**Builder agent:**

- [UC-061 — Move my issue through its lifecycle, each move checked](../use-case-model/use-cases/020-file-and-move/UC-061-move-issue.md)
- [UC-062 — Have the reviewers my change requires review my pull request, and land it](../use-case-model/use-cases/030-review-and-land/UC-062-review-and-land.md)
- [UC-084 — Take my next ready Task, and build it up to its merge](../use-case-model/use-cases/040-work-in-parallel/UC-084-take-next-task.md)
- [UC-089 — Land my Task while other agents land theirs](../use-case-model/use-cases/040-work-in-parallel/UC-089-land-alongside-others.md)
