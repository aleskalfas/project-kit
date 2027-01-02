---
id: UC-114
title: Build a piece of work, from its short design to its landing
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
        - .pkit/capabilities/software-engineering/agents/software-engineer.md
        - .pkit/capabilities/software-engineering/agents/code-reviewer.md
        - .pkit/capabilities/software-engineering/rule-sets/swe.md
        - .pkit/capabilities/software-engineering/scripts/look.py
        - .pkit/capabilities/software-engineering/scripts/_lib/browser.py
        - .pkit/capabilities/software-engineering/scripts/_lib/look_files.py
        - .pkit/capabilities/software-engineering/scripts/_lib/look_page.py
        - .pkit/capabilities/software-engineering/scripts/_lib/look_report.py
        - .pkit/capabilities/software-engineering/scripts/_lib/look_run.py
      record:
        - software-engineering:DEC-006
        - software-engineering:DEC-022#8
        - software-engineering:DEC-022#5
        - software-engineering:DEC-001
        - software-engineering:DEC-002#1
        - software-engineering:DEC-002#3
        - software-engineering:DEC-005
        - project-management:DEC-060#2
        - project-management:DEC-063#3
        - project-management:DEC-063#5
        - project-management:DEC-007
        - project-management:DEC-028
        - project-management:DEC-032
        - COR-024
        - COR-070#3
        - COR-065#3
        - COR-013
        - COR-017
        - COR-031
        - COR-050#3
        - COR-051#4
        - COR-066#1
        - COR-066#3
---

# UC-114 — Build a piece of work, from its short design to its landing

**Goal:** Build each piece of work so it lands working, each promised behaviour tested on its real path and seen failing at its change's base.

**Other actors:**

- **AI agent** (`core:ACT-ai-agent`): the `software-engineer` agent, which builds the piece of work, and the `code-reviewer`, which reads its tests. Each follows the development process through its agent definition ([software-engineering DEC-006 point 10](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#10-how-the-process-reaches-the-builder-and-the-reviewers)).
- **Merge authoriser** (`core:ACT-merge-authoriser`): authorises the merge only once the change's required reviewers approved its head ([project-management DEC-028](../../../../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md)).

**Preconditions:** None.

**Assumptions:**

- The project has software-engineering installed, and the adapter deployed its `software-engineer` and `code-reviewer` agent definitions ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md), [COR-031](../../../../../../.pkit/decisions/core/COR-031-capability-origin.md) and [COR-013](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md)).
- project-management tracks the piece of work as a Task, and lands its change as the pull request that closes the Task ([software-engineering DEC-006 point 1](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#1-a-piece-of-work-and-the-roles-it-meets)).
- The project names its test command: the one its gate runs the tests with, or one it names for them (DEC-006 point 1).
- The conventions corpus says where the project's own code ends for a test. Where it is silent, the project's own code is all the code the project keeps ([DEC-006 point 5](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#5-tests-one-for-each-promised-behaviour-of-its-real-path-seen-failing-at-the-base)).
- [RS-SWE-002](../../../../../../.pkit/capabilities/software-engineering/rule-sets/swe.md#rs-swe-002--test-a-change-of-behaviour-or-say-why-not) binds on every session in the project ([COR-070 point 3](../../../../../../.pkit/decisions/core/COR-070-capability-loaded-rules.md#3-installing-a-capability-accepts-its-loaded-set)). A session that changes the behaviour of the project's code ships a test of its real path, or says why it has none. No check runs the added tests at the base ([DEC-006](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md), "Implications"). Only the agent definitions and that rule hold a change to the process.

**Trigger:** The developer asks the `software-engineer` agent to build a piece of work, such as a Task.

**Main path:**

1. The developer asks the `software-engineer` agent to build the piece of work.
2. The agent frames the piece with a short design in the change's description. For each criterion that names a behaviour, the short design names its test and the real path it runs ([software-engineering DEC-006 point 4](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#4-frame-a-short-design-and-one-home-for-each-choice)).
3. The agent builds the code and its tests, applying the conventions corpus, as [UC-001](UC-001-build-under-conventions.md) describes in its steps 2 to 4 ([DEC-006 point 7](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#7-build-to-the-projects-standard)).
4. The agent runs the change's tests against the code as the change's base had it, under the project's test command. Where what a test calls is new, it adds only a stub that lets the test run. Each test the change adds for a behaviour fails on an assertion of the promised effect ([DEC-006 point 5](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#5-tests-one-for-each-promised-behaviour-of-its-real-path-seen-failing-at-the-base)).
5. The agent runs the tests at its last commit, and they pass ([DEC-006 point 8](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#8-land-passing-at-the-head-and-reviewed)).
6. The agent writes in the change's description how it ran the base, and how each test ended there and at the head (DEC-006 point 5). It also writes what the piece taught that the plan did not know ([DEC-006 point 2](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#2-the-software-grows-piece-by-piece)). It hands the change on for review ([COR-024](../../../../../../.pkit/decisions/core/COR-024-critic-and-architect-agents.md)).
7. The `code-reviewer` reads the change's tests against the Task's criteria and the short design (DEC-006 point 8). [UC-112](../020-review/UC-112-review-code.md) describes it in its step 8.
8. With every required reviewer approving the head, the merge authoriser authorises the merge, and the change lands. The piece of work is done (DEC-006 point 8).

**Variants:**

- **1a.** The developer builds the piece of work without the agent. They take each of the agent's steps, as the capability's user guide walks them ([DEC-006 point 10](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#10-how-the-process-reaches-the-builder-and-the-reviewers)). The path goes on at step 2.
- **1b.** project-management's build command builds the Task. The agent reports each test's runs, and each criterion's test or the reason for none, in its result ([project-management DEC-063 point 5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md#5-the-builder-ends-its-run-with-a-result-or-a-question)). The reviewers judge the base run from that report ([software-engineering DEC-006 point 1](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#1-a-piece-of-work-and-the-roles-it-meets)). The path goes on at step 2.
- **1c.** The piece of work is a foundation's walking skeleton, built like any other, with the first tests ([software-engineering DEC-006 point 9](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#9-a-new-project-or-component-starts-from-a-foundation)). The agent also writes the conventions it settles, as [UC-001](UC-001-build-under-conventions.md) describes in its variant 2b ([project-management DEC-060 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-060-foundation-before-slices.md#2-the-foundation-is-one-feature-built-one-task-at-a-time)). The path goes on at step 2.
- **2a.** The change closes no Task. Its criteria are the behaviours its title and description claim ([DEC-006 point 1](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#1-a-piece-of-work-and-the-roles-it-meets)), and the path goes on at step 3.
- **2b.** Framing finds a choice that binds beyond the piece of work, such as a convention or an architectural choice. The piece waits until a person accepts the record that decides it, or the conventions corpus holds it ([software-engineering DEC-006 point 4](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#4-frame-a-short-design-and-one-home-for-each-choice), [COR-065 point 3](../../../../../../.pkit/decisions/core/COR-065-records-and-projection.md#3-a-choice-that-later-work-will-build-on-starts-with-its-record)). The path then rejoins at step 2.
- **2c.** The agent cannot yet say what a path must do, or whether it can be built. It first writes code that answers that one question, and writes the answer into the short design ([software-engineering DEC-006 point 3](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#3-the-steps-of-one-piece)). That code lands as no piece of work. The path rejoins at step 2.
- **2d.** A page of good practice that binds on the piece's files asks questions, as the one for web pages does. One is "Who opens this page, and what must they see first?". The short design answers each, if only with "does not apply" and the reason ([software-engineering DEC-022 point 8](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-022-page-looked-at-in-browser.md#8-a-short-design-answers-what-the-pages-of-good-practice-ask)). The path goes on at step 3.
- **3a.** The change alters the project's code but no behaviour, such as a tidying. It ships no test seen failing at its base, and its description gives the reason in a line ([DEC-006 point 6](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#6-a-change-to-code-with-no-such-test-says-why)). The path goes on at step 5.
- **3b.** The change touches no code, such as a change to documents alone. It gives no reason ([DEC-006 point 6](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#6-a-change-to-code-with-no-such-test-says-why)), and the path goes on at step 6.
- **4a.** A test the change adds pins a behaviour the base already has, or the change only restructures tests. The test passes at the base by design, the description says so, and the path goes on at step 5 ([DEC-006 point 6](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#6-a-change-to-code-with-no-such-test-says-why)).
- **4b.** A test cannot run where the agent builds. The agent asks, and never weakens the test to fit ([DEC-006 point 5](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#5-tests-one-for-each-promised-behaviour-of-its-real-path-seen-failing-at-the-base)). Once answered, the path rejoins at step 4.
- **5a.** The change alters what a person sees on a web page. The agent also runs `pkit software-engineering look` on the page, mends each fault it names and opens each picture it saves ([software-engineering DEC-022 point 5](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-022-page-looked-at-in-browser.md#5-what-is-left-to-eyes)). The path goes on at step 6.
- **6a.** The change alters what a person sees on a web page. The description also says one of these of the page ([DEC-006 point 8](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#8-land-passing-at-the-head-and-reviewed)), and the path goes on at step 7:
  - It was looked at in a real browser.
  - Only pictures were taken, with nothing pressed, and why.
  - It was not looked at, and why.
- **7a.** The tests fail the change as [software-engineering DEC-006 point 8](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#8-land-passing-at-the-head-and-reviewed) says, such as a criterion whose real path no test runs. A description that leaves out what variant 6a has it say fails the change too. The `code-reviewer`'s verdict requests changes ([software-engineering DEC-002 point 3](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-002-code-review-panel.md#3-block-threshold-discipline-per-agent)). The agent fixes each `[block]` finding and runs the tests again, and the path rejoins at step 7.

**Postconditions:** The piece of work works end to end at the head that landed. Each of its criteria that names a behaviour has a test of its real path. That test failed at the change's base and passes at that head, or the change gives a reason that holds. The change's reviewers approved that head.

**Minimal guarantees:**

- A change may report no run of its tests at the base while one of its criteria names a behaviour. A `code-reviewer` that finds it withholds its approval ([software-engineering DEC-006 point 8](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#8-land-passing-at-the-head-and-reviewed)).
- Nothing about a run of the tests is stored, so a later commit asks for the tests again (DEC-006 point 8).
