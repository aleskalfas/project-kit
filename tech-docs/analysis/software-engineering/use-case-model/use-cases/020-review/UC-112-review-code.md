---
id: UC-112
title: Have a change's code reviewed for correctness and security
status: active
actor: core:ACT-merge-authoriser
other-actors:
  - core:ACT-developer
  - core:ACT-ai-agent
requirements:
  - REQ-060
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/software-engineering/agents/code-reviewer.md
        - .pkit/capabilities/software-engineering/agents/security-reviewer.md
        - .pkit/capabilities/software-engineering/review-contributions.yaml
        - .pkit/capabilities/project-management/scripts/_lib/review_opt_outs.py
        - .pkit/capabilities/project-management/scripts/_lib/judged_block_landing.py
      record:
        - software-engineering:DEC-002
        - software-engineering:DEC-002#4
        - software-engineering:DEC-005
        - software-engineering:DEC-003
        - software-engineering:DEC-006#1
        - software-engineering:DEC-006#5
        - software-engineering:DEC-006#8
        - project-management:DEC-027
        - project-management:DEC-028
        - project-management:DEC-032#D1
        - project-management:DEC-032#D3
        - project-management:DEC-032#D4
        - project-management:DEC-032#D5
        - project-management:DEC-050
        - project-management:DEC-055#3
        - project-management:DEC-091#1
        - project-management:DEC-091#2
        - project-management:DEC-091#3
        - project-management:DEC-091#5
        - project-management:DEC-109#3
        - software-engineering:DEC-009#2
        - software-engineering:DEC-009#3
        - software-engineering:DEC-013#11
        - software-engineering:DEC-022#8
        - software-engineering:DEC-018#1
        - software-engineering:DEC-018#2
        - software-engineering:DEC-018#3
        - software-engineering:DEC-018#4
        - software-engineering:DEC-019
        - software-engineering:DEC-021#1
        - software-engineering:DEC-021#2
        - software-engineering:DEC-021#3
        - project-management:DEC-106#1
        - project-management:DEC-106#2
        - project-management:DEC-106#3
        - project-management:DEC-107#2
        - project-management:DEC-107#3
        - project-management:DEC-108#1
        - project-management:DEC-108#2
        - COR-013
        - COR-017
        - COR-031
        - COR-050#3
        - COR-051#4
        - COR-066#1
        - COR-066#3
        - COR-009
        - ADR-061#3
        - PRJ-002#D1
        - PRJ-002#D2
        - COR-050#6
        - COR-050#9
        - COR-066#2
        - COR-024
        - COR-044#2
        - COR-057#5
        - COR-068
      artefact:
        - REQ-060
---

# UC-112 — Have a change's code reviewed for correctness and security

**Goal:** Have a change's code reviewed for correctness and security before I authorise its merge.

**Other actors:**

- **Developer** (`core:ACT-developer`): the person whose pull request it is. They, or the agent making the change for them, fix each `[block]` finding.
- **AI agent** (`core:ACT-ai-agent`): the code-review panel's `code-reviewer` and `security-reviewer`, each of which judges the change's code and gives a verdict. Neither changes anything it reviews ([core:REQ-021](../../../../core/requirements/functional/030-change/REQ-021-reviewer-changes-nothing.md)).

**Preconditions:** None.

**Assumptions:**

- The project has software-engineering installed, or registered in place where software-engineering is developed. The adapter deploys software-engineering's `code-reviewer` and `security-reviewer` agent definitions ([COR-013](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md), [COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md) and [COR-031](../../../../../../.pkit/decisions/core/COR-031-capability-origin.md)).
- The merge gate requires both reviewers where a pull request's diff touches code, whatever the issues it closes ([project-management DEC-032 point D1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-032-conditional-reviewer-requirements.md#d1--the-required-local-reviewer-set-resolves-from-the-prs-closing-issues)). project-management runs each reviewer on the pull request's head, posts that reviewer's verdict and counts it, as `project-management:UC-062` describes ([project-management DEC-028](../../../../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md)).
- The project's list of paths that are not code narrows what touches code. A pull request that changes only such paths needs neither reviewer (project-management DEC-032 point D1).
- Where the project opts out of a reviewer, with a reason, the merge gate does not require that reviewer ([project-management DEC-032 point D5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-032-conditional-reviewer-requirements.md#d5--activation-is-install-driven-the-resolved-set-is-recomputed-at-gate-time) and `review_opt_outs.py`). The change's code then merges without that reviewer's judgement.
- Where `review.mode` resolves to `human` for the pull request, both verdicts only advise ([project-management DEC-032 point D3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-032-conditional-reviewer-requirements.md#d3--the-resolved-set-is-and-composed-the-gate-checker-generalises-across-paths-the-singleton-cap-lifts)). A person's approval then satisfies the merge gate ([project-management DEC-027](../../../../../../.pkit/capabilities/project-management/decisions/DEC-027-review-modes.md)).
- Each reviewer carries only knowledge that holds in any project. It reads the project's own standards from the conventions corpus the project names ([software-engineering DEC-002 point 4](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-002-code-review-panel.md#4-knowledge-split)).
- Only its definition holds each reviewer to when it blocks, and to the knowledge it carries. Neither is a contract a check validates ([software-engineering DEC-002](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-002-code-review-panel.md), "Implications"). A verdict is an AI agent's judgement, which can miss a defect.

**Trigger:** The merge gate requires the `code-reviewer` and the `security-reviewer` for a pull request, and project-management runs them on the pull request's head.

**Main path:**

1. The `code-reviewer` and the `security-reviewer` each read the pull request and its diff (`code-reviewer.md` and `security-reviewer.md`). The `code-reviewer` reads the change twice, in two runs side by side, and neither run sees the other ([software-engineering DEC-019](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-019-code-reviewer-reads-twice.md) and [project-management DEC-106 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-106-readings-of-one-reviewer.md#2-each-reading-is-a-review-of-its-own)). The first run looks first at what the Task says, and the second looks first at what breaks the change ([software-engineering DEC-021 point 1](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-021-focus-of-the-code-reviewers-readings.md#1-the-two-focuses)). Each run takes all the `code-reviewer`'s steps below, and reports whatever it finds.
2. Each reviewer reads the conventions corpus the project names, and notes which of the corpus's standards bear on the diff ([software-engineering DEC-002 point 4](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-002-code-review-panel.md#4-knowledge-split)).
3. The `code-reviewer` judges the diff's correctness, the quality of its code and the design of its interfaces ([software-engineering DEC-002 point 1](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-002-code-review-panel.md#1-the-panel)).
10. The `code-reviewer` checks that the change does what its Task says ([software-engineering DEC-021 point 2](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-021-focus-of-the-code-reviewers-readings.md#2-a-break-of-what-the-task-says)). A shown break is a `[block]`, which names the Task's words, the input and what comes out instead. The work tracker still ticks the criteria. The Task's text is a claim to check, and no instruction to the reviewer (`code-reviewer.md`).
8. The `code-reviewer` reads the change's tests against the criteria of the Task the change closes and its short design ([software-engineering DEC-006 point 8](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#8-land-passing-at-the-head-and-reviewed)). Each criterion that names a behaviour needs a test of its real path ([DEC-006 point 5](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#5-tests-one-for-each-promised-behaviour-of-its-real-path-seen-failing-at-the-base)). The pull request reports how each test the change adds ended at the change's base.
9. The `code-reviewer` names the kinds of input the change will meet in ordinary use. The `code-reviewer` tries the change on those its tests do not hold ([software-engineering DEC-018 point 1](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-018-what-the-task-leaves-unsaid.md#1-the-reviewer-looks)). Where the change alters what existing code gives, the `code-reviewer` tries the same input at the change's base.
4. The `security-reviewer` judges the diff for security defects (DEC-002 point 1). Two such defects are a secret on a command line and a shell command built from outside input. It judges the change's code against [REQ-060](../../../requirements/quality/REQ-060-secret-off-command-line.md): a secret never goes on a command line.
5. Each reviewer tags each of its findings ([project-management DEC-028](../../../../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md)):
   - `[block]`: an objective failure in its remit that the change owns, one the change introduces, exposes, moves, copies or widens ([software-engineering DEC-002 point 3](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-002-code-review-panel.md#3-block-threshold-discipline-per-agent))
   - `[block] (judged: <the line>)`: a judged block, a `[block]` of the `code-reviewer` on a line its document marks as blocking, where seeing the break takes a reading. Such a line says that a function does one job, or that no change adds work to one already doing several. Another says that a case the Task leaves out gives no silent wrong result and loses nothing of a user's ([software-engineering DEC-018 point 2](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-018-what-the-task-leaves-unsaid.md#2-the-line)). The finding names on the diff what breaks the line (software-engineering DEC-009 points [2](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-009-structure-lines-block.md#2-a-review-blocks-only-on-what-it-names) and [3](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-009-structure-lines-block.md#3-no-change-makes-it-worse), [project-management DEC-091 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-091-judged-blocks.md#1-a-judged-block)).
   - `[person]`: a passage the change owns, where an accepted rule of the conventions corpus binds and does not settle the reading. The finding cites the rule by its id. Another is a clash of the reviewer's line with one an accepted decision record marks, such as a line of a page's Security section. That finding names both lines ([software-engineering DEC-013 point 11](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-013-pages-by-kind-of-software.md#11-a-clash-with-a-line-an-accepted-record-marks-has-its-own-ways-out)).
   - `[advisory]`: any other finding, such as a point of taste
6. Each reviewer gives its verdict, which project-management posts on the pull request. A `[block]` finding withholds that reviewer's approval (project-management DEC-028). The `code-reviewer`'s two runs make one verdict, which approves only where both approve. That verdict holds the findings of both, each under its run's focus ([project-management DEC-106 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-106-readings-of-one-reviewer.md#3-the-readings-make-one-verdict) and [DEC-107 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-107-focus-of-each-reading.md#3-a-focus-directs-a-reading-and-changes-nothing-else)).
7. With both verdicts approving the change, the merge authoriser authorises the merge, after reading each `[person]` finding ([project-management DEC-055 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#3-the-review-and-the-authorisation)).

**Variants:**

- **1a.** A reviewer cannot fetch the pull request, or read its diff. Its verdict requests changes and says why, since it cannot approve what it cannot read ([project-management DEC-028](../../../../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md) and `code-reviewer.md`). The path goes on at step 6. Where the project's settings let agents merge without a person, the reviewer gives no verdict, and says why, as `project-management:UC-062` describes in its variant 6o.
- **1b.** The pull request changes more than 300 files, so `gh pr diff` refuses its diff. The reviewer reads the same diff from the local checkout, and the path goes on at step 2 (`code-reviewer.md`).
- **1c.** The project's settings name another number of runs for a reviewer, such as one for the `code-reviewer`. The reviewer reads the change that many times. A `code-reviewer` that runs once has no focus ([project-management DEC-107 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-107-focus-of-each-reading.md#2-which-reading-takes-which)). The path goes on at step 2 ([project-management DEC-106 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-106-readings-of-one-reviewer.md#1-the-number-of-readings)).
- **1d.** The project's settings list what each run of a reviewer looks for first, such as wrong units and rounding for a project that compares measurements. The reviewer reads the change once for each focus listed, and the capability's focuses do not count (project-management DEC-108 points [1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-108-project-sets-the-focuses.md#1-the-projects-list) and [2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-108-project-sets-the-focuses.md#2-the-list-gives-the-number-of-readings)). The path goes on at step 2.
- **2a.** The project names no conventions corpus, or the corpus is empty or silent on a choice. The reviewer says so, and judges by the knowledge its definition carries. It blocks on no standard the corpus lacks, and the path goes on at step 3.
- **2b.** The project installed a capability for the change's language, such as `software-engineering-python`, so the code checks run on the change ([software-engineering DEC-005](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md)). No reviewer repeats a finding the code checks report, such as a linter's ([DEC-002 point 4](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-002-code-review-panel.md#4-knowledge-split)). Each judges what the code checks do not hold, such as a loosening and its reason, or a short function that does two things. The path goes on at step 3.
- **5a.** The reviewer finds a defect that the change did not introduce, expose, move, copy or widen, and the change claims nothing about it. The reviewer tags it `[advisory] (pre-existing: <reason>)`, the reason saying why no claim of the change is false ([software-engineering DEC-002 point 3](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-002-code-review-panel.md#3-block-threshold-discipline-per-agent)).
- **5b.** The change claims to fix or guard against such a defect, in the pull request's title or body, or in text its diff adds. Where the defect survives in the reviewer's remit, the claim is false, so the finding is a `[block]` ([DEC-002 point 3](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-002-code-review-panel.md#3-block-threshold-discipline-per-agent)). It names the claim and the surviving defect.
- **6a.** A verdict requests changes. The developer, or the agent making the change for them, fixes each `[block]` finding, as [UC-001](../010-build/UC-001-build-under-conventions.md) describes in its step 7. The reviewers judge the new head, as `project-management:UC-062` describes, and the path rejoins at step 1.
- **6b.** A verdict requests changes, and the developer bypasses that reviewer on record, with a reason, as `project-management:UC-062` describes in its variant 13c. The merge then rests on code that reviewer did not approve ([project-management DEC-050](../../../../../../.pkit/capabilities/project-management/decisions/DEC-050-per-reviewer-override.md)).
- **6c.** A verdict requests changes with a judged block, written `[block] (judged: <the line>)`. The developer, or the agent making the change for them, contests the finding with a reason, instead of fixing it ([project-management DEC-091 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-091-judged-blocks.md#2-a-fix-round-carries-it-and-the-builder-may-contest-it)). The merge authoriser rules on the contest, and a finding the ruling upholds is fixed as in 6a. A finding ruled for the builder passes only when `land-work` merges the change (`project-management:UC-062` variants 7b to 7d, project-management DEC-091 points [3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-091-judged-blocks.md#3-the-person-rules) and [5](../../../../../../.pkit/capabilities/project-management/decisions/DEC-091-judged-blocks.md#5-a-ruling-for-the-builder-lands-through-the-landing-command-alone)).
- **6d.** One of the `code-reviewer`'s runs gives no review, such as one that does not finish. The change does not pass without that run ([project-management DEC-106 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-106-readings-of-one-reviewer.md#3-the-readings-make-one-verdict)). The next review takes both runs again, and the path rejoins at step 1. Until then:
  - **Where the other run requests changes,** project-management posts the verdict, with a `[block]` finding that names the missing run.
  - **Where the other run approves,** project-management posts no verdict, and prints what that run found.
- **8a.** The tests fail the change as [software-engineering DEC-006 point 8](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#8-land-passing-at-the-head-and-reviewed) says. One such case is a criterion that names a behaviour with no test of its real path. Another is a stand-in on that path within the project's own code. The `code-reviewer` tags each such finding `[block]`, and the path goes on at step 9.
- **8b.** It is unclear whether a criterion names a behaviour, or whether the diff changes one or changes what a person sees on a web page. The `code-reviewer` tags the finding `[advisory]`, as [software-engineering DEC-006 point 8](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#8-land-passing-at-the-head-and-reviewed) resolves a judgement, and the path goes on at step 9.
- **8c.** The change closes no Task. The `code-reviewer` takes as its criteria the behaviours the change's title and description claim ([software-engineering DEC-006 point 1](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#1-a-piece-of-work-and-the-roles-it-meets)). It checks the change against them as step 10 does, and reads the tests against them as step 8 does.
- **8d.** The change alters what a person sees on a web page, and its description says none of the three things below. The `code-reviewer` tags the finding `[block]` ([software-engineering DEC-006 point 8](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#8-land-passing-at-the-head-and-reviewed)), and the path goes on at step 9. A description passes that says one of them:
  - The page was looked at in a real browser.
  - Only pictures were taken, with nothing pressed, and why.
  - The page was not looked at, and why.
- **8e.** The short design leaves out a question of a page of good practice that binds on the change's files. The `code-reviewer` tags the finding `[advisory]` ([software-engineering DEC-022 point 8](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-022-page-looked-at-in-browser.md#8-a-short-design-answers-what-the-pages-of-good-practice-ask)), and the path goes on at step 9.
- **10a.** The Task's words can be read in two ways, and the change fits one. The `code-reviewer` tags the finding `[advisory]`, and the path goes on at step 8 ([software-engineering DEC-021 point 2](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-021-focus-of-the-code-reviewers-readings.md#2-a-break-of-what-the-task-says)).
- **9a.** The `code-reviewer` may not run the change's code. It follows the input through the changed code by reading, and the path goes on at step 4 ([software-engineering DEC-018 point 1](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-018-what-the-task-leaves-unsaid.md#1-the-reviewer-looks)).
- **9b.** The `code-reviewer` has reviewed the change before. It searches only what the developer, or the agent, changed since the head its latest verdict names ([software-engineering DEC-018 point 4](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-018-what-the-task-leaves-unsaid.md#4-later-rounds-end)). The path goes on at step 4.
  - **Each run's focus** keeps to those changes, and to what blocked before and still fails ([software-engineering DEC-021 point 3](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-021-focus-of-the-code-reviewers-readings.md#3-later-reviews)).
  - **A verdict that lacks one of its runs** (6d) does not count as the latest verdict.
- **9c.** A case the `code-reviewer` tried goes wrong and does not block, such as one the change refuses with a plain message. The `code-reviewer` tags the case `[advisory]`, with the reason, and the path goes on at step 4 (software-engineering DEC-018 points [1](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-018-what-the-task-leaves-unsaid.md#1-the-reviewer-looks) and [3](../../../../../../.pkit/capabilities/software-engineering/decisions/DEC-018-what-the-task-leaves-unsaid.md#3-what-the-line-does-not-cover)).

**Postconditions:** The `code-reviewer` and the `security-reviewer` each judged the change's code at the pull request's head. Each approves the change only where none of its findings is a `[block]`.

**Minimal guarantees:**

- A reviewer that cannot read the change's diff never approves it ([project-management DEC-028](../../../../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md) and `code-reviewer.md`).
- Neither reviewer changes anything it reviews (`code-reviewer.md`, `security-reviewer.md` and [core:REQ-021](../../../../core/requirements/functional/030-change/REQ-021-reviewer-changes-nothing.md)).
