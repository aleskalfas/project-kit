---
id: VIEW-capabilities-areas-and-connection-points
title: Capabilities, areas and connection points
status: active
explains:
  - TERM-capability
  - TERM-range
  - TERM-area
  - TERM-connection-point
  - TERM-connection
  - TERM-role
  - TERM-data-point
  - TERM-process
  - TERM-process-subject
  - TERM-event
  - TERM-install-plan
pkit:
  friction:
    anchors:
      record:
        - COR-003
        - COR-011
        - COR-017
        - COR-026
        - COR-027
        - COR-030
        - COR-031#D3
        - COR-033
        - COR-038#1
        - COR-044
        - COR-052
        - COR-053
        - COR-061#1
        - COR-061#5
        - COR-070#1
        - PRJ-002#D4
        - ADR-122#2
        - ADR-122#6
      artefact:
        - TERM-capability
        - TERM-range
        - TERM-area
        - TERM-connection-point
        - TERM-connection
        - TERM-role
        - TERM-data-point
        - TERM-process
        - TERM-process-subject
        - TERM-event
        - TERM-install-plan
---

# VIEW-capabilities-areas-and-connection-points — Capabilities, areas and connection points

Some disciplines suit only some projects, yet forcing them on every [project](../glossary.md#term-project--project) is wrong, and copying them into each loses their reuse ([COR-017](../../../../.pkit/decisions/core/COR-017-capability-pattern.md)). A [component](../glossary.md#term-component--component) can also fail without a word when what it builds on changes incompatibly ([COR-030](../../../../.pkit/decisions/core/COR-030-capability-dependencies.md)). Other components must help each other without either depending on the other ([COR-052](../../../../.pkit/decisions/core/COR-052-slots.md), [COR-053](../../../../.pkit/decisions/core/COR-053-connection-points.md)). Every project also needs fixed homes, with declared layouts, for its kinds of content ([COR-011](../../../../.pkit/decisions/core/COR-011-areas-first-class.md)).

A [capability](../glossary.md#term-capability--capability) packages one discipline, which each project chooses to [install](../glossary.md#term-install--install) beside the [backbone](../glossary.md#term-backbone--backbone) and its [adapters](../glossary.md#term-adapter--adapter). A component's ranges say which [versions](../glossary.md#term-version--version) of what it builds on it works with. [Areas](../glossary.md#term-area--area) are the homes every project holds, with no install. Capabilities work together through [roles](../glossary.md#term-role--role) and [connection points](../glossary.md#term-connection-point--connection-point) without naming each other, and a [data point](../glossary.md#term-data-point--data-point) is the kind that takes data in.

```mermaid
classDiagram
  accTitle: Capabilities, areas and connection points
  accDescr: A capability is a component a project chooses to install. A component declares a range on the backbone, and a capability may declare a range on another capability. An area is a slice of a project's .pkit tree that needs no install. A capability provides roles, and under a role it defines connection points. Other components declare connections to them, each a contribution to a data point, a subscription to an event or a dependency on a process, and a connection may carry a mandatory mark with its reason. A data point is the kind of connection point that takes data in. An event is the kind that signals that a writing command finished. A capability also defines processes, each moving process subjects of one kind through its states, and a connection point may offer one for others to depend on. A capability may ship operational rules of its own. An install plan predicts the connections a capability's install would make and break.
  class Component["Component"]
  class Backbone["Backbone"]
  class Project["Project"]
  class Capability["Capability"]
  class Range["Range"]
  Range : floor
  Range : upper bound
  class Area["Area"]
  Area : README
  class ConnectionPoint["Connection point"]
  ConnectionPoint : address
  ConnectionPoint : kind
  ConnectionPoint : version
  class Connection["Connection"]
  Connection : kind
  Connection : mandatory mark and its reason
  class Role["Role"]
  Role : qualified name
  class DataPoint["Data point"]
  DataPoint : how its fillers combine
  class Event["Event"]
  class Process["Process"]
  Process : states
  Process : moves and their conditions
  class ProcessSubject["Process subject"]
  class InstallPlan["Install plan"]
  class OperationalRule["Operational rule"]
  Capability --|> Component
  Project o-- Capability : installs
  Project *-- Area : holds
  Component --> Range : declares on the backbone
  Capability --> Range : declares on another capability
  Range ..> Backbone : admits versions of
  Capability "1" --> "*" Role : provides
  Capability "1" --> "*" ConnectionPoint : defines
  Role "1" o-- "*" ConnectionPoint : names
  DataPoint --|> ConnectionPoint
  Event --|> ConnectionPoint
  Component "1" --> "*" Connection : declares
  Connection "*" --> "1" ConnectionPoint : ties to
  Capability "1" --> "*" Process : defines
  ConnectionPoint ..> Process : offers, where its kind is a process
  Process "1" --> "*" ProcessSubject : moves through its states
  InstallPlan ..> Capability : predicts the install of
  InstallPlan ..> Connection : lists those the install would make and break
  Capability ..> OperationalRule : may ship
```

```mermaid
flowchart LR
  accTitle: How a capability comes to connect
  accDescr: A capability installs only where what it depends on falls within its ranges, and install refuses otherwise. Installed, it provides roles. Where two capabilities provide one role, that is an error until the project selects one. The capability providing a role defines its connection points, and other components declare connections to each at a version equal to its own, which the backbone resolves and checks. A data point, the kind that takes data in, is filled by a project file, installed capabilities and the providing capability's default. The backbone resolves what it holds. Where one filler alone fills it, or entries merge by id, a project file beats a capability, which beats the default.
  I([A capability is to be installed]) --> K{Its ranges admit what it depends on?}
  K -->|no| N[Install refuses]
  K -->|yes| C[Capability installed]
  C -->|provides| R[Role]
  R -->|two capabilities provide it| E[Error until the project selects one]
  E -->|the project selects one| R
  R -->|its provider defines| P[Connection point]
  O[Other component] -->|declares a connection at an equal version, which the backbone checks| P
  P -->|the kind that takes data in| D[Data point]
  F["Project file, installed capabilities, the default"] -->|fill| D
  D -->|the backbone resolves it, a project file over a capability over the default, unless any collision fails| H[What the data point holds]
```

## Capability

Defined in [TERM-capability](../glossary.md#term-capability--capability).

**Why:** A discipline that suits only some projects must be one each [project](../glossary.md#term-project--project) can choose ([COR-017](../../../../.pkit/decisions/core/COR-017-capability-pattern.md)). Otherwise it is forced on every project, or scattered through each project's own files, where it cannot be reused (COR-017).

A capability is a [component](../glossary.md#term-component--component) that packages one discipline: its [decision records](../glossary.md#term-decision-record--decision-record), [skills](../glossary.md#term-skill--skill), [agent definitions](../glossary.md#term-agent-definition--agent-definition), scripts and schemas. Each project chooses whether to [install](../glossary.md#term-install--install) it. `software-analysis` is one.

**Attributes:**

- its own subtree, `.pkit/capabilities/<name>/`, with its `package.yaml`, its decision records and its skills (COR-017)
- its own [namespace](../glossary.md#term-namespace--namespace) of decision records, DEC, cited with its name, as in `software-analysis:DEC-001` (COR-017)
- the [roles](../glossary.md#term-role--role) it provides ([COR-053 point 1](../../../../.pkit/decisions/core/COR-053-connection-points.md#1-roles))

**Relations:**

- It is a kind of component. The [adapter](../glossary.md#term-adapter--adapter) is the other kind, which carries what one [harness](../glossary.md#term-harness--harness) needs and no discipline ([COR-027](../../../../.pkit/decisions/core/COR-027-alternative-impls-as-capability-data.md)).
- A project installs it, or registers it where the project authors the capability itself ([COR-031 point D3](../../../../.pkit/decisions/core/COR-031-capability-origin.md#d3--registering-an-incubated-capability-does-not-copy)).
- It may depend on other capabilities, each through a [range](../glossary.md#term-range--range) ([COR-030](../../../../.pkit/decisions/core/COR-030-capability-dependencies.md)).
- It ships the agent definitions its discipline needs ([COR-026](../../../../.pkit/decisions/core/COR-026-agent-placement-by-discipline.md)).
- It may ship [operational rules](../glossary.md#term-operational-rule--operational-rule) of its own ([COR-070 point 1](../../../../.pkit/decisions/core/COR-070-capability-loaded-rules.md#1-a-capability-ships-at-most-one-loaded-set-and-its-loaded-file-travels-with-it)).

**States:** None.

**Always true:**

- It owns its subtree, and puts nothing into the [backbone](../glossary.md#term-backbone--backbone)'s own folders (COR-017).
- Registering a capability the project authors copies nothing (COR-031 point D3).

## Range

Defined in [TERM-range](../glossary.md#term-range--range).

**Why:** A [component](../glossary.md#term-component--component) whose dependency changed in a way that breaks it fails without a word when it runs ([COR-030](../../../../.pkit/decisions/core/COR-030-capability-dependencies.md)). A range turns that into a refusal when the [backbone](../glossary.md#term-backbone--backbone) or a component is installed, upgraded or removed (COR-030).

A range is the set of [versions](../glossary.md#term-version--version) a component declares it works with: of the backbone, or of another [capability](../glossary.md#term-capability--capability). It runs from a floor to any upper bound, as in `>=1.149.0,<2.0.0`.

**Attributes:**

- a floor, the lowest version it admits
- an upper bound, the version it stops below, where it has one

**Relations:**

- Each component declares one on the backbone, its `requires_backbone` ([COR-017](../../../../.pkit/decisions/core/COR-017-capability-pattern.md)).
- A capability declares one for each capability it depends on (COR-030).
- [Install](../glossary.md#term-install--install) checks the ranges before it writes anything (COR-030).

**States:** None.

**Always true:**

- A capability installs only where what it depends on falls within its ranges. Install never proceeds silently past one, and never installs a dependency by itself (COR-030).
- In a component project-kit ships, a floor rises only where a declaration asks for it, never by itself ([PRJ-002 D4](../../../../.pkit/decisions/project/PRJ-002-version-bump-policy.md#d4--the-release-step-writes-every-floor-and-upper-bound-and-a-floor-rises-only-in-a-final-release)).

## Area

Defined in [TERM-area](../glossary.md#term-area--area).

**Why:** Each domain of content needs a fixed home, with a layout tools can rely on ([COR-011](../../../../.pkit/decisions/core/COR-011-areas-first-class.md)). Without one, each new home invents its own shape, and tools have nothing to work from (COR-011).

An area is a top-level slice of a [project](../glossary.md#term-project--project)'s `.pkit/` tree, such as `.pkit/decisions/`. Its README declares its layout. Every project holds each area the [methodology](../glossary.md#term-methodology--methodology) ships, with no [install](../glossary.md#term-install--install), and may add areas of its own.

**Attributes:**

- its name, the folder `.pkit/<name>/` (COR-011)
- a README that declares its variant and its layout (COR-011)

**Relations:**

- It sits beside the [capabilities](../glossary.md#term-capability--capability) in `.pkit/`, and is no capability (COR-011).
- The methodology's areas ship with the [backbone](../glossary.md#term-backbone--backbone).
- Where it holds both the methodology's content and the project's, a `core/` folder and a `project/` folder keep them apart ([COR-003](../../../../.pkit/decisions/core/COR-003-artifact-mechanisms.md)).

**States:** None.

**Always true:**

- Every project has every area the methodology ships (COR-011).
- An area a project adds is the project's own, and cannot take the name of an area the methodology ships (COR-011).
- Tools read an area's layout from its README, never from the files they find in it (COR-011).

## Connection point

Defined in [TERM-connection-point](../glossary.md#term-connection-point--connection-point).

**Why:** [Capabilities](../glossary.md#term-capability--capability) need each other's knowledge, and need to react to each other, without depending on each other ([COR-053](../../../../.pkit/decisions/core/COR-053-connection-points.md)). A connection point's address names a [role](../glossary.md#term-role--role), never a capability, so replacing one capability with another touches nothing connected to it (COR-053).

A connection point is a declared interface that one installed capability defines. Other [components](../glossary.md#term-component--component) fill it, depend on it or subscribe to it, without naming that capability. Its address names its role, as in `pkit::analysis:revalidation-evidence`.

**Attributes:**

- an address, `<publisher>::<role>:<point>` ([COR-053 point 2](../../../../.pkit/decisions/core/COR-053-connection-points.md#2-points-addressed-publisherrolepoint-in-three-kinds))
- a kind (COR-053 point 2):
  - a [data point](../glossary.md#term-data-point--data-point), which takes data in
  - a [process](../glossary.md#term-process--process), offered for others to depend on
  - an [event](../glossary.md#term-event--event), which signals that a writing command finished
- a <!-- pkit:not-the-term -->version, an integer that rises only where it breaks what connects to it ([COR-053 point 5](../../../../.pkit/decisions/core/COR-053-connection-points.md#5-versions-per-point-roles-unversioned))
- a description, in prose ([COR-053 point 3](../../../../.pkit/decisions/core/COR-053-connection-points.md#3-declared-in-package-metadata-in-one-block-named-for-the-functionality))

**Relations:**

- The capability that provides its role defines it (COR-053 point 2).
- Other components connect to it at a <!-- pkit:not-the-term -->version equal to its own (COR-053 point 5).
- The [backbone](../glossary.md#term-backbone--backbone) resolves and checks every [connection](../glossary.md#term-connection--connection) to it ([COR-053 point 7](../../../../.pkit/decisions/core/COR-053-connection-points.md#7-one-wiring-resolver-one-graph-two-selection-keys)).

**States:** None.

**Always true:**

- It is optional by default. A connection to it is mandatory only with a reason ([COR-053 point 6](../../../../.pkit/decisions/core/COR-053-connection-points.md#6-optional-by-default-mandatory-only-with-a-reason-on-the-individual-connection)).
- Two of its <!-- pkit:not-the-term -->versions are compatible only when they are equal (COR-053 point 5).

## Connection

Defined in [TERM-connection](../glossary.md#term-connection--connection).

**Why:** The side that needs something knows what it needs, and what the data or the signal means ([COR-053](../../../../.pkit/decisions/core/COR-053-connection-points.md)). So that side declares the connection, and nothing is asked of the other side unless the connection is marked mandatory (COR-053).

A connection is a tie that a [component](../glossary.md#term-component--component) declares, under `extensions`, to a [connection point](../glossary.md#term-connection-point--connection-point) another [capability](../glossary.md#term-capability--capability) defines. `pkit connections graph` draws each one. A connection does one of three things:

- it contributes to a [data point](../glossary.md#term-data-point--data-point)
- it subscribes to an [event](../glossary.md#term-event--event)
- it makes a [process](../glossary.md#term-process--process) depend on another process

**Attributes:**

- its kind, by the key that declares it: `contributes`, `subscribes` or `depends-on` ([COR-053 point 3](../../../../.pkit/decisions/core/COR-053-connection-points.md#3-declared-in-package-metadata-in-one-block-named-for-the-functionality))
- the address of the connection point it ties to, where a `depends-on` connection may name the upstream process's own address instead ([COR-053 point 2](../../../../.pkit/decisions/core/COR-053-connection-points.md#2-points-addressed-publisherrolepoint-in-three-kinds))
- the <!-- pkit:not-the-term -->version of the connection point it targets ([COR-053 point 5](../../../../.pkit/decisions/core/COR-053-connection-points.md#5-versions-per-point-roles-unversioned))
- optionally a mandatory mark, with its reason ([COR-053 point 6](../../../../.pkit/decisions/core/COR-053-connection-points.md#6-optional-by-default-mandatory-only-with-a-reason-on-the-individual-connection))
- optionally a description, in prose (COR-053 point 3)

**Relations:**

- A component declares it. The component's `depends-on` connections are copied from each [process definition](../glossary.md#term-process-definition--process-definition) by a command, and never written by hand ([COR-053 point 4](../../../../.pkit/decisions/core/COR-053-connection-points.md#4-depends-on-is-generated-never-hand-written)).
- The [backbone](../glossary.md#term-backbone--backbone) resolves each one against the connection points of each [role](../glossary.md#term-role--role)'s active [provider](../glossary.md#term-provider--provider), and checks it ([COR-053 point 7](../../../../.pkit/decisions/core/COR-053-connection-points.md#7-one-wiring-resolver-one-graph-two-selection-keys)).
- An [install plan](../glossary.md#term-install-plan--install-plan) lists the connections an [install](../glossary.md#term-install--install) would make, and the conflicts to resolve ([COR-053 point 8](../../../../.pkit/decisions/core/COR-053-connection-points.md#8-discovery-a-plan-predicts-the-wiring-exactly)).

**States:** None.

**Always true:**

- It is optional unless it carries a mandatory mark (COR-053 point 6).
- It ties only to a connection point whose <!-- pkit:not-the-term -->version equals the one it targets. Otherwise it is inert: it ties to nothing (COR-053 point 5).

## Role

Defined in [TERM-role](../glossary.md#term-role--role).

**Why:** A [connection](../glossary.md#term-connection--connection) that names the [capability](../glossary.md#term-capability--capability) at its other end breaks when that capability is replaced ([COR-053](../../../../.pkit/decisions/core/COR-053-connection-points.md)). A role names the job instead, and its publisher qualifies it, so no name is reserved for everyone (COR-053).

A role is a name under which one installed capability provides [connection points](../glossary.md#term-connection-point--connection-point), so that others use them without naming that capability. The publisher that coined the name qualifies it, as in `pkit::documentation`.

**Attributes:**

- its qualified name, `<publisher>::<role>` ([COR-053 point 1](../../../../.pkit/decisions/core/COR-053-connection-points.md#1-roles))
- no <!-- pkit:not-the-term -->version: a role redefined in a way that breaks takes a new name ([COR-053 point 5](../../../../.pkit/decisions/core/COR-053-connection-points.md#5-versions-per-point-roles-unversioned))

**Relations:**

- A capability declares the roles it provides (COR-053 point 1).
- The capability providing a role defines its connection points ([COR-053 point 2](../../../../.pkit/decisions/core/COR-053-connection-points.md#2-points-addressed-publisherrolepoint-in-three-kinds)).
- Another capability may provide the same role, and stand in for the one that coined it (COR-053 point 1).

**States:** None.

**Always true:**

- One installed capability at most provides each role: two are an error until the [project](../glossary.md#term-project--project) selects one (COR-053 points 1 and [7](../../../../.pkit/decisions/core/COR-053-connection-points.md#7-one-wiring-resolver-one-graph-two-selection-keys)).
- An installed capability the project did not select connects nothing under that role, while its own commands still run (COR-053 point 1).

## Data point

Defined in [TERM-data-point](../glossary.md#term-data-point--data-point).

**Why:** A [component](../glossary.md#term-component--component) often needs knowledge that another component, or the [project](../glossary.md#term-project--project), is better able to give ([COR-052](../../../../.pkit/decisions/core/COR-052-slots.md)). The consumer must still work without that other component, and one shared way must settle precedence, collisions and failure (COR-052).

A data point is a declared interface through which the [capability](../glossary.md#term-capability--capability) providing a [role](../glossary.md#term-role--role) accepts input. A project file, installed capabilities and that capability's own default fill it, and the [backbone](../glossary.md#term-backbone--backbone) resolves what it holds. It is the kind of [connection point](../glossary.md#term-connection-point--connection-point) that takes data in.

**Attributes:**

- its address, its schema version and the schema of its data (COR-052 points [1](../../../../.pkit/decisions/core/COR-052-slots.md#1-the-slot-belongs-to-its-consumer) and [5](../../../../.pkit/decisions/core/COR-052-slots.md#5-schemas-and-versions))
- how its fillers combine, one of these ([COR-052 point 3](../../../../.pkit/decisions/core/COR-052-slots.md#3-combination-policy-declared-per-slot)):
  - one filler alone fills it
  - entries merge by id
  - entries merge and any collision fails
- optionally a question, which asks a person about the data point and records the reply ([COR-061 point 1](../../../../.pkit/decisions/core/COR-061-point-questions.md#1-a-data-point-may-declare-a-question))
- optionally, where its entries name commands, whether it accepts commands that read over the network ([ADR-122 point 2](../../../architecture/decisions/ADR-122-networked-slot-commands.md#2-a-slot-accepts-it-in-its-declaration-and-says-whether-a-persons-decision-rests-on-it)). It then says whether a person's decision rests on what its commands print.

**Relations:**

- It is the kind of connection point that takes data in ([COR-053 point 2](../../../../.pkit/decisions/core/COR-053-connection-points.md#2-points-addressed-publisherrolepoint-in-three-kinds)).
- Where one filler alone fills it, or entries merge by id, a project file beats a capability, which beats the default ([COR-052 point 4](../../../../.pkit/decisions/core/COR-052-slots.md#4-precedence-and-collisions)).

**States:** None.

**Always true:**

- A filler that fails gives no result, which is never read as an empty one ([COR-052 point 6](../../../../.pkit/decisions/core/COR-052-slots.md#6-command-fillers-and-failure)).
- A capability's filler counts only where its schema version matches the data point's (COR-052 point 5).
- A question asks only what has no recorded reply. Where nobody can reply, it records nothing (COR-061 points 1 and [5](../../../../.pkit/decisions/core/COR-061-point-questions.md#5-only-the-persons-answer-is-the-consent)).

## Process

Defined in [TERM-process](../glossary.md#term-process--process).

**Why:** Several disciplines move what they handle through stages, and each needs to know where each thing stands and which move it may make next ([COR-033](../../../../.pkit/decisions/core/COR-033-process-substrate.md)). An engine built once in the [backbone](../glossary.md#term-backbone--backbone) tells each discipline, in one way, where a [process subject](../glossary.md#term-process-subject--process-subject) stands and whether it may move. Each [capability](../glossary.md#term-capability--capability) keeps its own stages (COR-033).

A process is the course a capability declares for one kind of process subject of its discipline. It gives the states a process subject can be in, and the moves between them, each with its condition. The backbone's engine reads where a process subject stands from what it observes, on each check. project-management's `issue-lifecycle` is one.

**Attributes:**

- its address, `<capability>:<id>`, and its [process definition](../glossary.md#term-process-definition--process-definition), which the capability ships ([COR-033 P2](../../../../.pkit/decisions/core/COR-033-process-substrate.md#p2--ownership))
- its states, each detected by a script the engine runs, in one mode for the whole process ([COR-033 P5](../../../../.pkit/decisions/core/COR-033-process-substrate.md#p5--name-broad-ship-narrow))
- its moves, each with a condition: a script that decides it, or an authorisation recorded by someone other than the one who moves ([COR-033 P4](../../../../.pkit/decisions/core/COR-033-process-substrate.md#p4--gates-must-be-checkable))

**Relations:**

- A capability defines it, and the backbone's engine runs it (COR-033 P2).
- A [connection point](../glossary.md#term-connection-point--connection-point) of the kind `process` offers it for other [components](../glossary.md#term-component--component) to depend on ([COR-053 point 2](../../../../.pkit/decisions/core/COR-053-connection-points.md#2-points-addressed-publisherrolepoint-in-three-kinds)).
- Its process definition may declare that one of its states depends on another process ([COR-038 point 1](../../../../.pkit/decisions/core/COR-038-process-connections.md#1-a-process-declares-depends_on--inert-schema-validated-connection-metadata)).
- The `process` [skill](../glossary.md#term-skill--skill) writes its shape ([COR-044 point 1](../../../../.pkit/decisions/core/COR-044-process-authoring-layer.md#1-the-shapeteeth-boundary-is-the-carrier-boundary)). An AI agent working by the `process-author` [agent definition](../glossary.md#term-agent-definition--agent-definition) writes the scripts behind the process's states and conditions.

**States:** None.

**Always true:**

- The engine reads a process subject's state from what it observes, never from a stored label ([COR-033 P3](../../../../.pkit/decisions/core/COR-033-process-substrate.md#p3--the-engine-is-a-deterministic-validator-and-a-self-explaining-memory)).
- A script that fails, or prints nothing the engine can read, never counts as a pass. The engine then cannot tell where the process subject stands, and allows no move ([COR-044 point 2](../../../../.pkit/decisions/core/COR-044-process-authoring-layer.md#2-the-teeth-actor-is-a-new-core-agent-owner-scoped) and COR-033 P5).

## Process subject

Defined in [TERM-process-subject](../glossary.md#term-process-subject--process-subject).

**Why:** A discipline needs to know where each thing it handles stands, and which move it may make next ([COR-033](../../../../.pkit/decisions/core/COR-033-process-substrate.md)). Where it stands must be definite, so it comes from what can be observed, never from a label someone wrote ([COR-033 P3](../../../../.pkit/decisions/core/COR-033-process-substrate.md#p3--the-engine-is-a-deterministic-validator-and-a-self-explaining-memory)).

A process subject is one thing of the kind a [process](../glossary.md#term-process--process) is declared for, such as one issue. The process moves it through its states. The [backbone](../glossary.md#term-backbone--backbone)'s engine reads which state it is in from what it observes, and `pkit process status` says so.

**Attributes:**

- the state it is in, read on each check (COR-033 P3)

**Relations:**

- It belongs to the kind one process is declared for, within one [capability](../glossary.md#term-capability--capability)'s discipline ([COR-033 P1](../../../../.pkit/decisions/core/COR-033-process-substrate.md#p1--vocabulary-one-substrate-two-altitudes)).
- It moves between the process's states only by a move whose condition holds ([COR-033 P4](../../../../.pkit/decisions/core/COR-033-process-substrate.md#p4--gates-must-be-checkable)).

**States:** The states of its process.

**Always true:**

- Its state is what a live check finds, over any label or journal entry (COR-033 P3).

## Event

Defined in [TERM-event](../glossary.md#term-event--event).

**Why:** A command finishing in one [capability](../glossary.md#term-capability--capability) should let a connected capability act ([COR-053](../../../../.pkit/decisions/core/COR-053-connection-points.md)). The first must never name the second, and nobody should have to orchestrate the flow (COR-053). Neither a [data point](../glossary.md#term-data-point--data-point) nor a dependency on a [process](../glossary.md#term-process--process) does that (COR-053).

An event is a signal a capability offers when one of its writing commands finishes. Other [components](../glossary.md#term-component--component) subscribe to it with a command of their own, without naming that capability. It is the kind of [connection point](../glossary.md#term-connection-point--connection-point) that signals.

**Attributes:**

- its address, and the schema of its payload, one field of which names what it is about ([COR-053 point 2](../../../../.pkit/decisions/core/COR-053-connection-points.md#2-points-addressed-publisherrolepoint-in-three-kinds))
- the writing commands that emit it, which its capability declares under `offers` (COR-053 point 2)

**Relations:**

- It is the kind of connection point that signals that a writing command finished (COR-053 point 2).
- A component subscribes to it by a [connection](../glossary.md#term-connection--connection), declared under `subscribes` with a command of its own ([COR-053 point 3](../../../../.pkit/decisions/core/COR-053-connection-points.md#3-declared-in-package-metadata-in-one-block-named-for-the-functionality)).
- The [backbone](../glossary.md#term-backbone--backbone) runs each command subscribed to it after the command that emits it finishes (COR-053 point 2).

**States:** None.

**Always true:**

- The component that offers it never names those that subscribe to it (COR-053 point 2).
- Only a writing command emits it, never a reading command or the backbone's engine (COR-053 point 2).
- An edit made by hand emits none ([COR-053 point 9](../../../../.pkit/decisions/core/COR-053-connection-points.md#9-events-bounded-visible-cascading-with-a-guard-no-separate-consent-model)).
- A subscribed command that fails never undoes the command that emitted the event, and is reported (COR-053 point 9).
- Within one command's chain, it is handled once for each thing it is about, and a repeat is reported as a loop (COR-053 point 9).

## Install plan

Defined in [TERM-install-plan](../glossary.md#term-install-plan--install-plan).

**Why:** Nothing showed, before a [capability](../glossary.md#term-capability--capability) was installed, what it would connect to in a given [project](../glossary.md#term-project--project) ([COR-053](../../../../.pkit/decisions/core/COR-053-connection-points.md)).

An install plan is a dry run that predicts, from what a capability declares, the [connections](../glossary.md#term-connection--connection) its [install](../glossary.md#term-install--install) would make and break. The [backbone](../glossary.md#term-backbone--backbone) works it out exactly as it works out the live connections, so the plan matches what the install would do. `pkit capabilities install <name> --plan` prints one.

**Attributes:**

- the connections the install would make and break, and the conflicts to resolve, such as a [role](../glossary.md#term-role--role) another installed capability provides already ([COR-053 point 8](../../../../.pkit/decisions/core/COR-053-connection-points.md#8-discovery-a-plan-predicts-the-wiring-exactly))
- each connection to or from a [data point](../glossary.md#term-data-point--data-point) that accepts commands that read over the network ([ADR-122 point 6](../../../architecture/decisions/ADR-122-networked-slot-commands.md#6-what-a-person-sees))
- each command the capability registers that reads over the network (ADR-122 point 6)

**Relations:**

- It predicts one install of one capability (COR-053 point 8).
- It reads the capability's [connection points](../glossary.md#term-connection-point--connection-point) and roles from what the capability declares, with nothing installed (COR-053 point 8).

**States:** None.

**Always true:**

- The same means that work out the live connections work out the install plan, so it predicts them exactly (COR-053 point 8).

## What is built on these concepts

Each concept below lists the use cases, journeys and requirements whose text links its term.

**Capability:**

- [UC-003 — Declare what my change means for the next release](../use-case-model/use-cases/030-change/UC-003-declare-changeset.md)
- [UC-005 — Say what my document rests on](../use-case-model/use-cases/030-change/UC-005-anchor-document.md)
- [UC-007 — Resolve what the default branch left out of date](../use-case-model/use-cases/030-change/UC-007-resolve-debt.md)
- [UC-008 — Release the backbone so adopters can upgrade and pin to it](../use-case-model/use-cases/040-release/UC-008-release-backbone.md)
- [UC-009 — Release my component on its own version](../use-case-model/use-cases/040-release/UC-009-release-component.md)
- [UC-010 — Never ship a backbone change that breaks installed projects without the migration that carries them across](../use-case-model/use-cases/040-release/UC-010-migrate-backbone-change.md)
- [UC-011 — Carry the projects that installed my component across a breaking change of it](../use-case-model/use-cases/040-release/UC-011-migrate-component-change.md)
- [UC-012 — Report a problem with the system, and follow the report](../use-case-model/use-cases/060-report/UC-012-report-problem.md)
- [UC-014 — Develop the methodology in its source repository](../use-case-model/use-cases/010-develop/UC-014-develop-methodology.md)
- [UC-015 — Package a recurring discipline as a capability](../use-case-model/use-cases/010-develop/UC-015-package-capability.md)
- [UC-016 — Keep a capability I wrote in my own repository](../use-case-model/use-cases/010-develop/UC-016-keep-capability.md)
- [UC-017 — Give my capability roles, data points and processes others connect to](../use-case-model/use-cases/010-develop/UC-017-connect-capability.md)
- [UC-018 — Know my capability is ready to share](../use-case-model/use-cases/010-develop/UC-018-check-shareable.md)
- [UC-019 — Adapt the system to another harness](../use-case-model/use-cases/010-develop/UC-019-adapt-harness.md)
- [UC-020 — Turn recurring work into my project's own skill or agent definition](../use-case-model/use-cases/010-develop/UC-020-own-skill-or-agent.md)
- [UC-022 — Add my own operational rules, the harness's settings, grants and agent paths beside the methodology's](../use-case-model/use-cases/020-set-up/UC-022-add-own-additions.md)
- [UC-023 — Add or remove a capability, and be told of a name collision](../use-case-model/use-cases/020-set-up/UC-023-add-or-remove-capability.md)
- [UC-024 — See what a capability would connect to before I install it](../use-case-model/use-cases/020-set-up/UC-024-see-capability-connections.md)
- [UC-025 — Choose which installed capability provides a role](../use-case-model/use-cases/020-set-up/UC-025-choose-role-provider.md)
- [UC-026 — Start every session with the project's rules loaded](../use-case-model/use-cases/020-set-up/UC-026-start-with-rules.md)
- [UC-027 — Find my agent definition deployed, with the project's paths and my grants](../use-case-model/use-cases/020-set-up/UC-027-find-agent-definition-deployed.md)
- [UC-028 — Keep my intermediate files in a workspace no commit carries](../use-case-model/use-cases/070-work-within-limits/UC-028-keep-intermediate-files.md)
- [UC-032 — Be asked before an agent changes another repository](../use-case-model/use-cases/070-work-within-limits/UC-032-ask-before-other-repository.md)
- [UC-033 — Find out why a command prompted me or was blocked](../use-case-model/use-cases/070-work-within-limits/UC-033-find-why-prompted.md)
- [UC-034 — Land my change on the default branch](../use-case-model/use-cases/030-change/UC-034-land-change.md)
- [UC-037 — Record my decision beside the methodology's](../use-case-model/use-cases/030-change/UC-037-record-decision.md)
- [UC-038 — Author and extend my project's own rule sets](../use-case-model/use-cases/030-change/UC-038-author-rule-sets.md)
- [UC-049 — Install the system into my project with one command](../use-case-model/use-cases/050-adopt/UC-049-install-system.md)
- [UC-050 — Get a fresh clone ready to work with one sync](../use-case-model/use-cases/050-adopt/UC-050-ready-fresh-clone.md)
- [UC-051 — Upgrade the system like a dependency](../use-case-model/use-cases/050-adopt/UC-051-upgrade-system.md)
- [UC-053 — Re-pin an inherited rule set once I have reviewed its new major](../use-case-model/use-cases/050-adopt/UC-053-repin-rule-set.md)
- [UC-054 — Upgrade one capability on its own](../use-case-model/use-cases/050-adopt/UC-054-upgrade-capability.md)
- [JRN-001 — Adopt the system](../use-case-model/journeys/JRN-001-adopt-system.md)
- [JRN-002 — Upgrade the system](../use-case-model/journeys/JRN-002-upgrade-system.md)
- [JRN-003 — Deliver a change](../use-case-model/journeys/JRN-003-deliver-change.md)
- [JRN-005 — Package a discipline as a capability, and make it ready to share](../use-case-model/journeys/JRN-005-package-and-share-capability.md)
- [JRN-007 — Upgrade one capability, and re-pin its rule set](../use-case-model/journeys/JRN-007-upgrade-one-capability.md)
- [JRN-009 — Release a breaking change of my component with its migration](../use-case-model/journeys/JRN-009-release-breaking-component-change.md)
- [REQ-006 · Quality · The backbone stops a command it runs for an anchor, a data point, validation, a capability's default or a process after thirty seconds](../requirements/quality/REQ-006-command-time-bound.md)
- [REQ-007 · Constraint · A query command is offline, read-only and deterministic](../requirements/constraints/REQ-007-offline-same-answer.md)
- [REQ-009 · Quality · A command whose effect reaches past what the person named offers `--dry-run`](../requirements/quality/REQ-009-preview-before-change.md)
- [REQ-010 · Functional · A command that propagates content under another version than the project records stops](../requirements/functional/REQ-010-stop-under-another-version.md)
- [REQ-011 · Constraint · A suggestion of what to install never uses the network](../requirements/constraints/020-set-up/REQ-011-suggestion-offline.md)
- [REQ-013 · Functional · Where an allow and a deny conflict, the deny wins](../requirements/functional/020-set-up/REQ-013-deny-wins.md)
- [REQ-026 · Quality · An interrupted version transition never reads as finished, and the next one completes it](../requirements/quality/050-adopt/REQ-026-interrupted-transition-completes.md)
- [REQ-029 · Functional · A version transition resolves compatibility across components before it writes anything](../requirements/functional/050-adopt/REQ-029-compatibility-before-write.md)

**Range:**

- [UC-003 — Declare what my change means for the next release](../use-case-model/use-cases/030-change/UC-003-declare-changeset.md)
- [UC-008 — Release the backbone so adopters can upgrade and pin to it](../use-case-model/use-cases/040-release/UC-008-release-backbone.md)
- [UC-009 — Release my component on its own version](../use-case-model/use-cases/040-release/UC-009-release-component.md)
- [UC-015 — Package a recurring discipline as a capability](../use-case-model/use-cases/010-develop/UC-015-package-capability.md)
- [UC-016 — Keep a capability I wrote in my own repository](../use-case-model/use-cases/010-develop/UC-016-keep-capability.md)
- [UC-018 — Know my capability is ready to share](../use-case-model/use-cases/010-develop/UC-018-check-shareable.md)
- [UC-019 — Adapt the system to another harness](../use-case-model/use-cases/010-develop/UC-019-adapt-harness.md)
- [UC-023 — Add or remove a capability, and be told of a name collision](../use-case-model/use-cases/020-set-up/UC-023-add-or-remove-capability.md)
- [UC-051 — Upgrade the system like a dependency](../use-case-model/use-cases/050-adopt/UC-051-upgrade-system.md)
- [UC-054 — Upgrade one capability on its own](../use-case-model/use-cases/050-adopt/UC-054-upgrade-capability.md)
- [JRN-005 — Package a discipline as a capability, and make it ready to share](../use-case-model/journeys/JRN-005-package-and-share-capability.md)
- [REQ-029 · Functional · A version transition resolves compatibility across components before it writes anything](../requirements/functional/050-adopt/REQ-029-compatibility-before-write.md)

**Area:**

- [UC-027 — Find my agent definition deployed, with the project's paths and my grants](../use-case-model/use-cases/020-set-up/UC-027-find-agent-definition-deployed.md)
- [UC-049 — Install the system into my project with one command](../use-case-model/use-cases/050-adopt/UC-049-install-system.md)
- [UC-050 — Get a fresh clone ready to work with one sync](../use-case-model/use-cases/050-adopt/UC-050-ready-fresh-clone.md)
- [UC-051 — Upgrade the system like a dependency](../use-case-model/use-cases/050-adopt/UC-051-upgrade-system.md)
- [REQ-008 · Constraint · Until #1600 is done, the only area or adapter a change may add is `rule-sets`, and none may be removed](../requirements/constraints/010-develop/REQ-008-areas-held.md)

**Connection point:**

- [UC-017 — Give my capability roles, data points and processes others connect to](../use-case-model/use-cases/010-develop/UC-017-connect-capability.md)
- [UC-024 — See what a capability would connect to before I install it](../use-case-model/use-cases/020-set-up/UC-024-see-capability-connections.md)
- [UC-025 — Choose which installed capability provides a role](../use-case-model/use-cases/020-set-up/UC-025-choose-role-provider.md)
- [JRN-005 — Package a discipline as a capability, and make it ready to share](../use-case-model/journeys/JRN-005-package-and-share-capability.md)

**Connection:**

- [UC-023 — Add or remove a capability, and be told of a name collision](../use-case-model/use-cases/020-set-up/UC-023-add-or-remove-capability.md)
- [UC-024 — See what a capability would connect to before I install it](../use-case-model/use-cases/020-set-up/UC-024-see-capability-connections.md)
- [UC-049 — Install the system into my project with one command](../use-case-model/use-cases/050-adopt/UC-049-install-system.md)
- [UC-054 — Upgrade one capability on its own](../use-case-model/use-cases/050-adopt/UC-054-upgrade-capability.md)

**Role:**

- [UC-016 — Keep a capability I wrote in my own repository](../use-case-model/use-cases/010-develop/UC-016-keep-capability.md)
- [UC-017 — Give my capability roles, data points and processes others connect to](../use-case-model/use-cases/010-develop/UC-017-connect-capability.md)
- [UC-023 — Add or remove a capability, and be told of a name collision](../use-case-model/use-cases/020-set-up/UC-023-add-or-remove-capability.md)
- [UC-024 — See what a capability would connect to before I install it](../use-case-model/use-cases/020-set-up/UC-024-see-capability-connections.md)
- [UC-025 — Choose which installed capability provides a role](../use-case-model/use-cases/020-set-up/UC-025-choose-role-provider.md)
- [JRN-001 — Adopt the system](../use-case-model/journeys/JRN-001-adopt-system.md)
- [JRN-005 — Package a discipline as a capability, and make it ready to share](../use-case-model/journeys/JRN-005-package-and-share-capability.md)
- [REQ-011 · Constraint · A suggestion of what to install never uses the network](../requirements/constraints/020-set-up/REQ-011-suggestion-offline.md)

**Data point:**

- [UC-016 — Keep a capability I wrote in my own repository](../use-case-model/use-cases/010-develop/UC-016-keep-capability.md)
- [UC-017 — Give my capability roles, data points and processes others connect to](../use-case-model/use-cases/010-develop/UC-017-connect-capability.md)
- [UC-023 — Add or remove a capability, and be told of a name collision](../use-case-model/use-cases/020-set-up/UC-023-add-or-remove-capability.md)
- [UC-024 — See what a capability would connect to before I install it](../use-case-model/use-cases/020-set-up/UC-024-see-capability-connections.md)
- [UC-051 — Upgrade the system like a dependency](../use-case-model/use-cases/050-adopt/UC-051-upgrade-system.md)
- [UC-054 — Upgrade one capability on its own](../use-case-model/use-cases/050-adopt/UC-054-upgrade-capability.md)
- [REQ-004 · Quality · A check never reads a missing result as one that found nothing](../requirements/quality/REQ-004-missing-answer-never-clean.md)
- [REQ-006 · Quality · The backbone stops a command it runs for an anchor, a data point, validation, a capability's default or a process after thirty seconds](../requirements/quality/REQ-006-command-time-bound.md)
- [REQ-007 · Constraint · A query command is offline, read-only and deterministic](../requirements/constraints/REQ-007-offline-same-answer.md)
- [REQ-011 · Constraint · A suggestion of what to install never uses the network](../requirements/constraints/020-set-up/REQ-011-suggestion-offline.md)

**Process:**

- [UC-017 — Give my capability roles, data points and processes others connect to](../use-case-model/use-cases/010-develop/UC-017-connect-capability.md)
- [UC-023 — Add or remove a capability, and be told of a name collision](../use-case-model/use-cases/020-set-up/UC-023-add-or-remove-capability.md)
- [JRN-005 — Package a discipline as a capability, and make it ready to share](../use-case-model/journeys/JRN-005-package-and-share-capability.md)
- [REQ-006 · Quality · The backbone stops a command it runs for an anchor, a data point, validation, a capability's default or a process after thirty seconds](../requirements/quality/REQ-006-command-time-bound.md)
- [REQ-011 · Constraint · A suggestion of what to install never uses the network](../requirements/constraints/020-set-up/REQ-011-suggestion-offline.md)

**Process subject:**

- [UC-017 — Give my capability roles, data points and processes others connect to](../use-case-model/use-cases/010-develop/UC-017-connect-capability.md)
- [JRN-005 — Package a discipline as a capability, and make it ready to share](../use-case-model/journeys/JRN-005-package-and-share-capability.md)

**Event:** None.

**Install plan:**

- [UC-024 — See what a capability would connect to before I install it](../use-case-model/use-cases/020-set-up/UC-024-see-capability-connections.md)
- [JRN-001 — Adopt the system](../use-case-model/journeys/JRN-001-adopt-system.md)
