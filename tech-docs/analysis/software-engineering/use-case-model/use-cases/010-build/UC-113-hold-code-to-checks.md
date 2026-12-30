---
id: UC-113
title: Hold every change to my code to checks that tools run
status: active
actor: core:ACT-developer
other-actors:
  - core:ACT-ai-agent
  - core:ACT-merge-authoriser
requirements: []
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/software-engineering/rule-sets/swe.md
        - .pkit/capabilities/software-engineering/agents/software-engineer.md
        - .pkit/capabilities/software-engineering/scripts/check.py
        - .pkit/capabilities/software-engineering/scripts/check-libraries.py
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
        - "software-engineering:DEC-012"
        - "software-engineering:DEC-013#2"
        - "software-engineering:DEC-016#1"
        - "software-engineering:DEC-016#2"
        - "software-engineering:DEC-016#3"
        - COR-081#1
        - COR-081#4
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

- **AI agent** (`core:ACT-ai-agent`): the `software-engineer` agent, which builds the change. While it builds, it runs the tests of what the change changes and the project's fast checks ([RS-SWE-001](../../../../../../.pkit/capabilities/software-engineering/rule-sets/swe.md#rs-swe-001--while-building-run-the-tests-of-what-you-changed)). Where the project installed a capability for a language it writes, the agent also runs the code checks. The agent runs them too on a change that adds a file of a web page.
- **Merge authoriser** (`core:ACT-merge-authoriser`): decides at the merge on a change that the check of libraries fails, as variant 3k says.

**Preconditions:** None.

**Assumptions:**

- The project has software-engineering installed, or registered in place where software-engineering is developed ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md) and [COR-031](../../../../../../.pkit/decisions/core/COR-031-capability-origin.md)). The adapter deploys software-engineering's `software-engineer` agent definition ([COR-013](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md)).
- [RS-SWE-001](../../../../../../.pkit/capabilities/software-engineering/rule-sets/swe.md#rs-swe-001--while-building-run-the-tests-of-what-you-changed) binds on every session in a project where software-engineering is installed (COR-070 points [2](../../../../../../.pkit/decisions/core/COR-070-capability-loaded-rules.md#2-the-adapter-delivers-the-loaded-file-by-the-route-that-carries-cores-rules) and [3](../../../../../../.pkit/decisions/core/COR-070-capability-loaded-rules.md#3-installing-a-capability-accepts-its-loaded-set)). Only that rule holds the agent to running the checks, and no check confirms that it ran them.
- The project names its own fast checks. It also says where it runs its full suite: on each change before it lands, after each landing as 4b says, or nowhere. RS-SWE-001 reads both from the project.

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


- **3c.** On the path of 3b, as after a first install, a tool is missing, or a tool's configuration does not extend its language's settings. The code checks fail, and print the line each tool's configuration takes and how to install each missing tool. The agent adds them in its change, with the configuration file and the tools' lock where the project has none ([DEC-005 point 9](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#9-settings-reach-the-project-through-one-line-written-in-a-change-the-project-reviews)). The path goes on at 3b.
- **3d.** On the path of 3b, the change adds findings the base did not have. The code checks fail and list them. The agent fixes them, or excepts a line with its reason where the code is right on purpose ([DEC-005 point 8](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#8-exclusions-exceptions-and-loosenings-carry-their-reason-and-the-check-reports-them)). The path goes on at 3b.


- **3e.** On the path of 3b, the change grows a file or a function already over its limit. The code checks fail. The agent splits it, or does not grow it ([DEC-005 point 7](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#7-what-is-new-is-measured-against-the-changes-base)). The path goes on at 3b.


- **3f.** On the path of 3b, the project loosened a number, or excluded a path, with its reason. The code checks hold the code to the project's number. They report the loosening or the exclusion with its reason ([DEC-005 point 10](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#10-the-project-owns-the-numbers-and-the-check-reads-the-settings-in-force)). The path goes on at step 4.


- **3g.** On the path of 3b, a language's checks give no answer: their command crashes, or runs past its time bound. A missing tool is not this case but 3c's. The code checks fail, and name the language's checks that gave no answer ([DEC-005 point 6](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#6-no-file-passes-in-silence)). The use case ends.
- **3h.** On the path of 3b, the project added a check of its own: a script in its repository. The project names it among its own entries for the code checks, not in the file of its exclusions. Its findings are judged against the base beside those of the languages' checks ([DEC-005 point 4](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#4-a-capability-for-each-language-fills-the-floors-slot)). The path goes on at step 4.
- **3i.** On the path of 3b, the change copies code, such as twelve statements from one file into another. The code checks fail on the copy the change wrote, and its finding names the code it copied, which carries no finding. A copy already in the base is still reported, and does not fail the code checks, also where the change reformats it ([software-engineering DEC-012](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-012-copy-findings-by-origin.md)). The agent shares the code, or excepts the copy with its reason, and the path goes on at 3b.
- **3j.** The change adds a library, with its line in the project's table ([DEC-016 point 1](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-016-technology-choices.md#1-the-table)). The project runs the check of libraries on the change ([DEC-016 point 3](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-016-technology-choices.md#3-the-check)). The library and every package it brings in pass, within the bounds the developer set, such as the licences allowed ([COR-081 point 1](../../../../../../.pkit/decisions/core/COR-081-libraries-handed-to-an-agent.md#1-the-person-declares-the-chooser-and-its-bounds)). The path goes on at step 4.
- **3k.** On the path of 3j, a package fails, such as one whose name is a letter away from a more used package's. The check of libraries also fails where a service it reads does not answer. It names what failed, and the change waits for the merge authoriser, who decides at its merge ([COR-081 point 4](../../../../../../.pkit/decisions/core/COR-081-libraries-handed-to-an-agent.md#4-the-check)). The path goes on at step 4.
- **3l.** The change adds a file of a web page, such as `index.html`, and no kind of software the project declared covers it. The agent runs the code checks, also where the project installed no language's checks. They warn of each such file and fail nothing ([software-engineering DEC-013 point 2](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-013-pages-by-kind-of-software.md#2-a-project-declares-its-kinds-once-in-a-file-of-its-own)). The agent's hand-off names a later Task that declares the kind, as `UC-001` variant 3d says, and the path goes on at step 4.


- **4a.** The project runs its full suite neither on each change before it lands, nor as 4b says. The agent runs the full suite once before it hands the change on, or says that it could not ([RS-SWE-001](../../../../../../.pkit/capabilities/software-engineering/rule-sets/swe.md#rs-swe-001--while-building-run-the-tests-of-what-you-changed)). The path goes on at step 5.
- **4b.** The project runs its full suite on the default branch after each landing. Before each landing it runs only the tests the change reaches, unless in doubt or while the latest run after a landing has failed. The agent does not run the full suite ([RS-SWE-001](../../../../../../.pkit/capabilities/software-engineering/rule-sets/swe.md#rs-swe-001--while-building-run-the-tests-of-what-you-changed)). The path goes on at step 5.

**Postconditions:** The tests of what the change changes, and the project's fast checks, ran on the change while it was built. Where the project installed a capability for a language it writes, the code checks passed on the change. One of these holds of the full suite:

- The project runs its full suite on the change before the change lands.
- The project runs its full suite after the change lands, as 4b says.
- The agent ran it.
- The agent said that it could not.

**Minimal guarantees:** None.

## Open for the design

- **Requiring the checks.** A project could require the code checks to pass before a change merges, in its own gate. project-management's landing command warns at the merge with what the code checks find failing, whether or not the project's gate requires them. The warning slows the merge and never refuses it ([project-management DEC-089](../../../../../../.pkit/capabilities/project-management/decisions/DEC-089-landing-checks-slot.md)). Where the gate does not require the checks, nothing holds a merge on them.
- **Starting the check of libraries.** No workflow of the project's starts it yet, and it takes the developer's bounds from a file. This work is planned:
  - The bounds come from what the developer sets for the project (#4125).
  - The check runs on the names a design proposes (#4138).
  - The project's CI runs the check on a change to a dependency file (#4165).

## Sources

- **The goal:** Aleš Kalfas decided it in #2658, in two comments.
  - **On 27 November 2026:** he named, as conventions for every project, "a linter, a formatter and, where the language has one, a type checker, run on every change". He also named "limits on files, functions and complexity, which a check enforces".
  - **On 28 November 2026:** he named "A floor that tools hold" as one source of the quality of code an agent writes. Its checks are "a linter, a formatter, types, limits and tests on every change".
- **The cases:** [software-engineering DEC-005 point 11](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#11-the-cases-the-floor-serves), for code copied, [software-engineering DEC-012 point 5](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-012-copy-findings-by-origin.md#5-the-cases-it-serves), and for a library added, [software-engineering DEC-016 point 3](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-016-technology-choices.md#3-the-check).
