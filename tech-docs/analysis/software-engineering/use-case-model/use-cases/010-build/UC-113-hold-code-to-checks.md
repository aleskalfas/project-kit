---
id: UC-113
title: Hold every change to my code to checks that tools run
status: active
actor: core:ACT-developer
other-actors:
  - core:ACT-ai-agent
requirements: []
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/software-engineering/rule-sets/swe.md
        - .pkit/capabilities/software-engineering/agents/software-engineer.md
      record:
        - COR-070#2
        - COR-070#3
        - COR-017
        - COR-031
        - COR-013
        - COR-024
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
        - COR-044#2
        - COR-057#5
        - COR-068
---

# UC-113 — Hold every change to my code to checks that tools run

**Goal:** Hold every change to my code to checks that tools run, such as a linter, a type checker and limits on size and complexity.

**Other actors:**

- **AI agent** (`core:ACT-ai-agent`): the `software-engineer` agent, which builds the change. While it builds, it runs the tests of what the change changes, and the checks the project names as its fast checks ([RS-SWE-001](../../../../../../.pkit/capabilities/software-engineering/rule-sets/swe.md#rs-swe-001--while-building-run-the-tests-of-what-you-changed)).

**Preconditions:** None.

**Assumptions:**

- The project has software-engineering installed, or registered in place where software-engineering is developed ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md) and [COR-031](../../../../../../.pkit/decisions/core/COR-031-capability-origin.md)). The adapter deploys software-engineering's `software-engineer` agent definition ([COR-013](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md)).
- [RS-SWE-001](../../../../../../.pkit/capabilities/software-engineering/rule-sets/swe.md#rs-swe-001--while-building-run-the-tests-of-what-you-changed) binds on every session in a project where software-engineering is installed (COR-070 points [2](../../../../../../.pkit/decisions/core/COR-070-capability-loaded-rules.md#2-the-adapter-delivers-the-loaded-file-by-the-route-that-carries-cores-rules) and [3](../../../../../../.pkit/decisions/core/COR-070-capability-loaded-rules.md#3-installing-a-capability-accepts-its-loaded-set)). Only that rule holds the agent to running the checks, and no check confirms that it ran them.
- The project names its own fast checks. It also says whether it runs its full suite on each change before the change lands. RS-SWE-001 reads both from the project.

**Trigger:** The developer asks the `software-engineer` agent to make a change, such as the code an issue asks for.

**Main path:**

1. The developer asks the `software-engineer` agent to make the change.
2. While the agent builds the change, the agent runs the tests of what the change changes ([RS-SWE-001](../../../../../../.pkit/capabilities/software-engineering/rule-sets/swe.md#rs-swe-001--while-building-run-the-tests-of-what-you-changed)).
3. The agent runs the checks the project names as its fast checks, such as a linter or a formatter the project set up itself (RS-SWE-001).
4. The agent does not run the project's full suite, which the project runs on each change before the change lands (RS-SWE-001).
5. The agent hands the change on for review, as [UC-001](UC-001-build-under-conventions.md) describes from its step 5 ([COR-024](../../../../../../.pkit/decisions/core/COR-024-critic-and-architect-agents.md)).

**Variants:**

- **3a.** The project names no fast checks, such as a project with no linter and no type checker. The agent runs only the tests of what the change changes, and nothing else checks the change's code while the agent builds it. The path goes on at step 4.
- **4a.** The project does not run its full suite on each change before the change lands. The agent runs the full suite once before it hands the change on, or says that it could not ([RS-SWE-001](../../../../../../.pkit/capabilities/software-engineering/rule-sets/swe.md#rs-swe-001--while-building-run-the-tests-of-what-you-changed)). The path goes on at step 5.

**Postconditions:** The tests of what the change changes, and the project's fast checks, ran on the change while it was built. One of these holds of the full suite:

- The project runs its full suite on the change before the change lands.
- The agent ran it.
- The agent said that it could not.

**Minimal guarantees:** None.

## Open for the design

What the developer needs here that no accepted decision record decides yet. #3630 and #3632 plan the records that decide each. Once those records are accepted, this use case anchors them, and its steps describe what they decide.

- **Checks the system ships.** software-engineering ships no check of code. A project's code meets a linter, a formatter, a type checker or a limit only where the project sets each up itself.
- **A capability for each language.** The tools, their settings and their numbers for a language would come in a capability of their own, such as `software-engineering-python` (#2658).
- **The cases the design must serve:**
  - a change that passes the checks
  - a change that fails on new findings
  - a change that grows a file already over its limit
  - a change to a file in a language that no installed capability for a language covers
  - a project that loosened a number, with its reason, which the checks report
- **Requiring the checks.** A project could require the checks before a change merges. project-management would warn at the merge where nothing requires them (#3632).
- **Code already there.** The findings and the sizes the code already has would be held where they stand, so they only go down.

## Sources

- **The goal:** Aleš Kalfas decided it in #2658, in two comments.
  - **On 27 November 2026:** he named, as conventions for every project, "a linter, a formatter and, where the language has one, a type checker, run on every change". He also named "limits on files, functions and complexity, which a check enforces".
  - **On 28 November 2026:** he named "A floor that tools hold" as one source of the quality of code an agent writes. Its checks are "a linter, a formatter, types, limits and tests on every change".
- **The cases left open:** #3625, the Task that asked for this use case, names them from the plan of #2658.
