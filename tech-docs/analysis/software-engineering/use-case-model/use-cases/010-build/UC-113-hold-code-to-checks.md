---
id: UC-113
title: Hold every change to my code to checks that tools run
status: active
actor: core:ACT-developer
other-actors:
  - core:ACT-ai-agent
requirements: []
shortfalls:
  - at: "3b"
    issue: "#3634"
    record: software-engineering:DEC-005#2
  - at: "3d"
    issue: "#3634"
    record: software-engineering:DEC-005#7
  - at: "3e"
    issue: "#3634"
    record: software-engineering:DEC-005#7
  - at: "3f"
    issue: "#3634"
    record: software-engineering:DEC-005#10
  - at: "3h"
    issue: "#3634"
    record: software-engineering:DEC-005#7
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/software-engineering/rule-sets/swe.md
        - .pkit/capabilities/software-engineering/agents/software-engineer.md
        - .pkit/capabilities/software-engineering/scripts/check.py
        - .pkit/capabilities/software-engineering/scripts/_lib/**
      record:
        - "software-engineering:DEC-005"
        - "software-engineering:DEC-005#2"
        - "software-engineering:DEC-005#4"
        - "software-engineering:DEC-005#6"
        - "software-engineering:DEC-005#7"
        - "software-engineering:DEC-005#9"
        - "software-engineering:DEC-005#10"
        - "software-engineering:DEC-002#4"
        - "project-management:DEC-089"
        - COR-052#8
        - ADR-111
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

- **AI agent** (`core:ACT-ai-agent`): the `software-engineer` agent, which builds the change. While it builds, it runs the tests of what the change changes and the project's fast checks ([RS-SWE-001](../../../../../../.pkit/capabilities/software-engineering/rule-sets/swe.md#rs-swe-001--while-building-run-the-tests-of-what-you-changed)). Where the project installed a capability for a language it writes, the agent also runs the code checks.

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
5. The agent hands the change on for review, as [UC-001](UC-001-build-under-conventions.md) describes from its step 5 ([COR-024](../../../../../../.pkit/decisions/core/COR-024-critic-and-architect-agents.md)). Where the code checks ran on the change, no reviewer repeats a finding they report ([software-engineering DEC-002 point 4](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-002-code-review-panel.md#4-knowledge-split)).

**Variants:**

- **3a.** The project names no fast checks, such as a project with no linter and no type checker. The agent runs only the tests of what the change changes, and nothing else checks the change's code while the agent builds it. The path goes on at step 4.
- **3b.** The project installed a capability for a language it writes, such as `software-engineering-python` ([software-engineering DEC-005 point 4](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#4-a-capability-for-each-language-fills-the-floors-slot)). The agent also runs the code checks on the touched files, at the change and at its base (DEC-005 points [2](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#2-one-check-runs-the-floor-on-what-a-change-touches) and [7](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#7-what-is-new-is-measured-against-the-changes-base)). The code checks find nothing new, and report each touched file that no language's checks cover ([DEC-005 point 6](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#6-no-file-passes-in-silence)). The path goes on at step 4.

> [!WARNING]
> **Not built yet:** the code checks, `pkit software-engineering check`, run on the touched files at the change alone, and not at its base. DEC-005 point 2 decides that they run at both, and #3634 tracks it.

- **3c.** On the path of 3b, as after a first install, a tool is missing, or a tool's configuration does not extend its language's settings. The code checks fail, and print the line each tool's configuration takes and how to install each missing tool. The agent adds them in its change, with the configuration file and the tools' lock where the project has none ([DEC-005 point 9](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#9-settings-reach-the-project-through-one-line-written-in-a-change-the-project-reviews)). The path goes on at 3b.
- **3d.** On the path of 3b, the change adds findings the base did not have. The code checks fail and list them. The agent fixes them, or excepts a line with its reason where the code is right on purpose ([DEC-005 point 8](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#8-exclusions-exceptions-and-loosenings-carry-their-reason-and-the-check-reports-them)). The path goes on at 3b.

> [!WARNING]
> **Not built yet:** no command compares a change's findings with its base's, so the code checks fail on every finding in a touched file. [DEC-005 point 7](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#7-what-is-new-is-measured-against-the-changes-base) decides that the code checks fail only on what the change added, and #3634 tracks it.

- **3e.** On the path of 3b, the change grows a file or a function already over its limit. The code checks fail. The agent splits it, or does not grow it ([DEC-005 point 7](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#7-what-is-new-is-measured-against-the-changes-base)). The path goes on at 3b.

> [!WARNING]
> **Not built yet:** no language's checks measure the size of files and functions. DEC-005 point 7 decides that an item over its limit fails when it grows, and #3634 tracks it.

- **3f.** On the path of 3b, the project loosened a number, or excluded a path, with its reason. The code checks hold the code to the project's number. They report the loosening or the exclusion with its reason ([DEC-005 point 10](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#10-the-project-owns-the-numbers-and-the-check-reads-the-settings-in-force)). The path goes on at step 4.

> [!WARNING]
> **Not built yet:** the code checks report no loosening or exclusion, and read no reason for one. DEC-005 point 10 decides that the code checks report each loosening with its reason, and #3634 tracks it.

- **3g.** On the path of 3b, a language's checks give no answer: their command crashes, or runs past its time bound. A missing tool is not this case but 3c's. The code checks fail, and name the language's checks that gave no answer ([DEC-005 point 6](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#6-no-file-passes-in-silence)). The use case ends.
- **3h.** On the path of 3b, the project added a check of its own: a script in its repository. The project names it among its own entries for the code checks, not in the file of its exclusions. Its findings are judged against the base beside those of the languages' checks ([DEC-005 point 4](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#4-a-capability-for-each-language-fills-the-floors-slot)). The path goes on at step 4.

> [!WARNING]
> **Not built yet:** the code checks run a project's own check at the change alone, and do not judge its findings against the base. [DEC-005 point 7](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#7-what-is-new-is-measured-against-the-changes-base) decides that what is new is judged against the base, and #3634 tracks it.

- **4a.** The project does not run its full suite on each change before the change lands. The agent runs the full suite once before it hands the change on, or says that it could not ([RS-SWE-001](../../../../../../.pkit/capabilities/software-engineering/rule-sets/swe.md#rs-swe-001--while-building-run-the-tests-of-what-you-changed)). The path goes on at step 5.

**Postconditions:** The tests of what the change changes, and the project's fast checks, ran on the change while it was built. Where the project installed a capability for a language it writes, the code checks passed on the change. One of these holds of the full suite:

- The project runs its full suite on the change before the change lands.
- The agent ran it.
- The agent said that it could not.

**Minimal guarantees:** None.

## Open for the design

- **Requiring the checks.** A project could require the code checks to pass before a change merges, in its own gate. project-management's landing command warns at the merge with what the code checks find failing, whether or not the project's gate requires them. The warning slows the merge and never refuses it ([project-management DEC-089](../../../../../../.pkit/capabilities/project-management/decisions/DEC-089-landing-checks-slot.md)). Where the gate does not require the checks, nothing holds a merge on them.

## Sources

- **The goal:** Aleš Kalfas decided it in #2658, in two comments.
  - **On 27 November 2026:** he named, as conventions for every project, "a linter, a formatter and, where the language has one, a type checker, run on every change". He also named "limits on files, functions and complexity, which a check enforces".
  - **On 28 November 2026:** he named "A floor that tools hold" as one source of the quality of code an agent writes. Its checks are "a linter, a formatter, types, limits and tests on every change".
- **The cases:** [software-engineering DEC-005 point 11](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#11-the-cases-the-floor-serves).
