---
builds-on:
  - analysis: core
    version: 2.0.0
    terms:
      - {id: TERM-adapter, name: adapter}
      - {id: TERM-agent-definition, name: agent definition}
      - {id: TERM-anchor, name: anchor}
      - {id: TERM-answer, name: answer}
      - {id: TERM-artefact, name: artefact}
      - {id: TERM-base, name: base}
      - {id: TERM-capability, name: capability}
      - {id: TERM-change, name: change}
      - {id: TERM-change-check, name: change check}
      - {id: TERM-debt, name: debt}
      - {id: TERM-decision-record, name: decision record}
      - {id: TERM-default-branch, name: default branch}
      - {id: TERM-deferral, name: deferral}
      - {id: TERM-delegate, name: delegate}
      - {id: TERM-finding, name: finding}
      - {id: TERM-head, name: head}
      - {id: TERM-link-target, name: link target}
      - {id: TERM-methodology, name: methodology}
      - {id: TERM-passage-for-a-person, name: passage for a person}
      - {id: TERM-permission-model, name: permission model}
      - {id: TERM-project, name: project}
      - {id: TERM-pull-request, name: pull request}
      - {id: TERM-revalidation-answer, name: revalidation answer}
      - {id: TERM-reviewer, name: reviewer}
      - {id: TERM-revisit, name: revisit}
      - {id: TERM-revisit-entry, name: revisit entry}
      - {id: TERM-rule, name: rule}
      - {id: TERM-rule-set, name: rule set}
      - {id: TERM-trigger-field, name: trigger field}
      - {id: TERM-whole-repository-check, name: whole-repository check}
    actors:
      - id: ACT-developer
        name: Developer
        needs:
          - Build my change with an agent that writes the change's code to my project's own conventions, read from wherever I keep them.
          - Decide each answer the change check did not ask of my change, named for me in the agent's hand-off, before anything writes it.
          - Hold every change to my code to checks that tools run, such as a linter, a type checker and limits on size and complexity.
          - Build each piece of work so it lands working, each promised behaviour tested on its real path and seen failing at its change's base.
      - id: ACT-ai-agent
        name: AI agent
      - id: ACT-merge-authoriser
        name: Merge authoriser
        needs:
          - Have a reviewer other than their writer check a change's answers, so no merge I authorise rests on an answer that does not hold.
          - Have a change's code reviewed for correctness and security before I authorise its merge.
  - analysis: project-management
    version: 3.0.0
    terms:
      - {id: TERM-authorisation, name: authorisation}
      - {id: TERM-bypass, name: bypass}
      - {id: TERM-contest, name: contest}
      - {id: TERM-feature, name: Feature}
      - {id: TERM-foundation, name: foundation}
      - {id: TERM-issue, name: issue}
      - {id: TERM-judged-block, name: judged block}
      - {id: TERM-kind-of-software, name: kind of software}
      - {id: TERM-merge-gate, name: merge gate}
      - {id: TERM-required-reviewer, name: required reviewer}
      - {id: TERM-ruling, name: ruling}
      - {id: TERM-task, name: Task}
      - {id: TERM-verdict, name: verdict}
TERM-check-of-libraries:
  name: check of libraries
  status: active
  definition: "tool run on the packages a change adds or moves, which fails the change where one is not safe to take without a person"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/software-engineering/scripts/check-libraries.py
          - .pkit/capabilities/software-engineering/scripts/_lib/libraries_judge.py
        record:
          - software-engineering:DEC-016#3
          - COR-081#4
          - COR-009#1
          - COR-009#5
          - COR-050#3
          - COR-050#6
TERM-code-checks:
  name: code checks
  status: active
  definition: "set of tool runs on the files a change touches, at the change and its base, which fail the change on the findings it added"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/software-engineering/scripts/check.py
          - .pkit/capabilities/software-engineering/schemas/code-checks-bundles.schema.json
        record:
          - software-engineering:DEC-005#2
          - software-engineering:DEC-005#3
          - software-engineering:DEC-005#6
          - COR-009#1
          - COR-009#5
          - COR-050#3
          - COR-050#6
TERM-code-review-panel:
  name: code-review panel
  status: active
  definition: "set of reviewer agents software-engineering ships, judging a pull request's correctness, security and documentation, each a required reviewer where its condition holds"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/software-engineering/review-contributions.yaml
          - .pkit/capabilities/software-engineering/agents/code-reviewer.md
          - .pkit/capabilities/software-engineering/agents/security-reviewer.md
          - .pkit/capabilities/software-engineering/agents/docs-reviewer.md
        record:
          - software-engineering:DEC-002#1
          - software-engineering:DEC-002#3
          - project-management:DEC-032#D1
          - project-management:DEC-032#D2
          - COR-024
          - COR-050#3
          - COR-057#1
          - COR-057#3
          - COR-057#5
          - COR-064#4
          - COR-009#1
          - COR-009#2
          - COR-009#3
          - COR-009#5
          - project-management:DEC-027
          - COR-001
          - COR-010
          - COR-017
          - COR-026
          - COR-031
          - COR-050#6
TERM-conventions-corpus:
  name: conventions corpus
  status: active
  definition: set of a project's own coding standards, kept where the project names it, which the agents that write and review its code read
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/software-engineering/agents/software-engineer.md
          - .pkit/capabilities/software-engineering/agents/code-reviewer.md
          - .pkit/capabilities/software-engineering/agents/security-reviewer.md
          - .pkit/capabilities/software-engineering/agents/docs-reviewer.md
        record:
          - software-engineering:DEC-001#2
          - software-engineering:DEC-001#4
          - software-engineering:DEC-002#4
          - ADR-013
          - COR-001
          - COR-010
TERM-criterion:
  name: criterion
  status: active
  noun-forms: [criteria]
  definition: "promise of a piece of work that a person can check, such as an item under a Task's `## Acceptance criteria`"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/software-engineering/agents/code-reviewer.md
        record:
          - software-engineering:DEC-006#1
          - software-engineering:DEC-021#2
          - project-management:DEC-007
          - project-management:DEC-004
          - project-management:DEC-006
          - COR-009#1
          - COR-009#2
          - COR-009#3
          - COR-009#5
TERM-exclusion:
  name: exclusion
  status: active
  definition: "path a project leaves out of the code checks, with its reason, which the code checks report on each run"
  pkit:
    friction:
      anchors:
        record:
          - software-engineering:DEC-005#8
          - COR-001
          - COR-010
TERM-hand-off:
  name: hand-off
  status: active
  definition: "report an AI agent gives the person it works for on a change it passes on, with what that person must decide"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/software-engineering/agents/software-engineer.md
        record:
          - software-engineering:DEC-001#4
          - COR-050#3
          - COR-009#1
          - COR-009#5
          - COR-050#6
TERM-languages-checks:
  name: language's checks
  status: active
  definition: "bundle of tools, settings and numbers for one kind of source file, or several the same tools read, brought by a capability of its own"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/software-engineering-javascript/scripts/**
          - .pkit/capabilities/software-engineering-javascript/settings/**
          - .pkit/capabilities/software-engineering-python/scripts/**
          - .pkit/capabilities/software-engineering-python/settings/**
        record:
          - software-engineering:DEC-005#4
          - software-engineering:DEC-005#9
          - software-engineering:DEC-023#1
          - COR-017
          - COR-026
          - COR-031
TERM-loosening:
  name: loosening
  status: active
  definition: "setting a project makes in a language's checks that lets through code they would fail, which the code checks report with its reason"
  pkit:
    friction:
      anchors:
        record:
          - software-engineering:DEC-005#8
          - software-engineering:DEC-005#10
          - COR-001
          - COR-010
TERM-page-of-good-practice:
  name: page of good practice
  status: active
  definition: "document that sets how code is written, which code is built to and judged by where the conventions corpus is silent"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/software-engineering/schemas/good-practice-pages.schema.json
        record:
          - software-engineering:DEC-007#1
          - software-engineering:DEC-007#6
TERM-piece-of-work:
  name: piece of work
  status: active
  noun-forms: [pieces of work]
  definition: "unit that lands as one change, works end to end and a person can take as done, such as a Task"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/software-engineering/agents/software-engineer.md
        record:
          - software-engineering:DEC-006#1
          - software-engineering:DEC-006#2
          - project-management:DEC-004
          - project-management:DEC-006
          - COR-009#1
          - COR-009#2
          - COR-009#3
          - COR-009#5
          - COR-050#3
          - COR-050#6
TERM-real-path:
  name: real path
  status: active
  noun-forms: [real paths]
  definition: "route from the entry point a user or a caller uses, through the project's own code, to the effect a criterion promises"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/software-engineering/agents/software-engineer.md
          - .pkit/capabilities/software-engineering/agents/code-reviewer.md
        record:
          - software-engineering:DEC-006#5
          - COR-001
          - COR-010
TERM-short-design:
  name: short design
  status: active
  noun-forms: [short designs]
  definition: "framing of a piece of work in its change's description, naming the test of each criterion and where the new code goes"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/software-engineering/agents/software-engineer.md
        record:
          - software-engineering:DEC-006#4
          - COR-009#1
          - COR-009#5
          - COR-050#3
          - COR-050#6
TERM-walking-skeleton:
  name: walking skeleton
  status: active
  definition: "Task building one thin path of new work end to end, whose merged code sets the conventions that work's other Tasks share"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/software-engineering/agents/software-engineer.md
        record:
          - software-engineering:DEC-004#1
          - project-management:DEC-060#2
          - project-management:DEC-004
          - COR-009#1
          - COR-009#2
          - COR-009#3
          - COR-009#5
---

# Glossary

The words of the domain and what each means. A term's id is stable, and its name may change. The names it replaces are kept.

- **From core at 2.0.0:** the areas up to `030-change`. The links name software-engineering's floor, 2.0.0.
  - **Term:** [adapter](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-adapter--adapter)
  - **Term:** [agent definition](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-agent-definition--agent-definition)
  - **Term:** [anchor](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-anchor--anchor)
  - **Term:** [answer](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-answer--answer)
  - **Term:** [artefact](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-artefact--artefact)
  - **Term:** [base](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-base--base)
  - **Term:** [capability](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-capability--capability)
  - **Term:** [change](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-change--change)
  - **Term:** [change check](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-change-check--change-check)
  - **Term:** [debt](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-debt--debt)
  - **Term:** [decision record](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-decision-record--decision-record)
  - **Term:** [default branch](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-default-branch--default-branch)
  - **Term:** [deferral](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-deferral--deferral)
  - **Term:** [delegate](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-delegate--delegate)
  - **Term:** [finding](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-finding--finding)
  - **Term:** [head](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-head--head)
  - **Term:** [link target](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-link-target--link-target)
  - **Term:** [methodology](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-methodology--methodology)
  - **Term:** [passage for a person](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-passage-for-a-person--passage-for-a-person)
  - **Term:** [permission model](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-permission-model--permission-model)
  - **Term:** [project](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-project--project)
  - **Term:** [pull request](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-pull-request--pull-request)
  - **Term:** [revalidation answer](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-revalidation-answer--revalidation-answer)
  - **Term:** [reviewer](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-reviewer--reviewer)
  - **Term:** [revisit](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-revisit--revisit)
  - **Term:** [revisit entry](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-revisit-entry--revisit-entry)
  - **Term:** [rule](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-rule--rule)
  - **Term:** [rule set](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-rule-set--rule-set)
  - **Term:** [trigger field](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-trigger-field--trigger-field)
  - **Term:** [whole-repository check](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-whole-repository-check--whole-repository-check)
  - **Actor:** [Developer](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/use-case-model/actors/ACT-developer.md)
    - Build my change with an agent that writes the change's code to my project's own conventions, read from wherever I keep them.
    - Decide each answer the change check did not ask of my change, named for me in the agent's hand-off, before anything writes it.
    - Hold every change to my code to checks that tools run, such as a linter, a type checker and limits on size and complexity.
    - Build each piece of work so it lands working, each promised behaviour tested on its real path and seen failing at its change's base.
  - **Actor:** [AI agent](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/use-case-model/actors/ACT-ai-agent.md)
  - **Actor:** [Merge authoriser](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/use-case-model/actors/ACT-merge-authoriser.md)
    - Have a reviewer other than their writer check a change's answers, so no merge I authorise rests on an answer that does not hold.
    - Have a change's code reviewed for correctness and security before I authorise its merge.
- **From project-management at 3.0.0:** its terms of planning work into Tasks, reviewing a pull request and merging it. No release holds its terms judged block, contest, kind of software and ruling yet, so the links name the next release, 3.0.0. That release also raises software-engineering's floor of project-management to the version that ships the terms.
  - **Term:** [authorisation](https://github.com/aleskalfas/project-kit/blob/v3.0.0/tech-docs/analysis/project-management/glossary.md#term-authorisation--authorisation)
  - **Term:** [bypass](https://github.com/aleskalfas/project-kit/blob/v3.0.0/tech-docs/analysis/project-management/glossary.md#term-bypass--bypass)
  - **Term:** [contest](https://github.com/aleskalfas/project-kit/blob/v3.0.0/tech-docs/analysis/project-management/glossary.md#term-contest--contest)
  - **Term:** [Feature](https://github.com/aleskalfas/project-kit/blob/v3.0.0/tech-docs/analysis/project-management/glossary.md#term-feature--feature)
  - **Term:** [foundation](https://github.com/aleskalfas/project-kit/blob/v3.0.0/tech-docs/analysis/project-management/glossary.md#term-foundation--foundation)
  - **Term:** [issue](https://github.com/aleskalfas/project-kit/blob/v3.0.0/tech-docs/analysis/project-management/glossary.md#term-issue--issue)
  - **Term:** [judged block](https://github.com/aleskalfas/project-kit/blob/v3.0.0/tech-docs/analysis/project-management/glossary.md#term-judged-block--judged-block)
  - **Term:** [kind of software](https://github.com/aleskalfas/project-kit/blob/v3.0.0/tech-docs/analysis/project-management/glossary.md#term-kind-of-software--kind-of-software)
  - **Term:** [merge gate](https://github.com/aleskalfas/project-kit/blob/v3.0.0/tech-docs/analysis/project-management/glossary.md#term-merge-gate--merge-gate)
  - **Term:** [required reviewer](https://github.com/aleskalfas/project-kit/blob/v3.0.0/tech-docs/analysis/project-management/glossary.md#term-required-reviewer--required-reviewer)
  - **Term:** [ruling](https://github.com/aleskalfas/project-kit/blob/v3.0.0/tech-docs/analysis/project-management/glossary.md#term-ruling--ruling)
  - **Term:** [Task](https://github.com/aleskalfas/project-kit/blob/v3.0.0/tech-docs/analysis/project-management/glossary.md#term-task--task)
  - **Term:** [verdict](https://github.com/aleskalfas/project-kit/blob/v3.0.0/tech-docs/analysis/project-management/glossary.md#term-verdict--verdict)

## TERM-check-of-libraries — check of libraries

**Example:** a change adds a library that reads spreadsheets, which brings in two more packages. The check of libraries reads all three, and fails one published yesterday.

**Distinctions:**

- **The code checks:** they run tools on the files a change touches, and need no network. The check of libraries reads what the change brings in from elsewhere, and asks registries over the network ([software-engineering DEC-016 point 3](../../../.pkit/capabilities/software-engineering/decisions/DEC-016-technology-choices.md#3-the-check)).
- **The `security-reviewer`:** it judges the change's dependencies too, and the check of libraries stands in for no review.

## TERM-code-checks — code checks

**Example:** a change adds `src/report.py` with an import it never uses. The code checks run Python's checks on the file, and fail the change on ruff's finding.

**Distinctions:**

- **A project's fast checks:** the checks a project names for a builder to run, such as a linter it set up itself. The code checks are software-engineering's, and run what the installed capabilities bring ([RS-SWE-001](../../../.pkit/capabilities/software-engineering/rule-sets/swe.md#rs-swe-001--while-building-run-the-tests-of-what-you-changed)).
- **The code-review panel:** reviewer agents that judge what no tool decides. They repeat no finding the code checks report ([software-engineering DEC-002 point 4](../../../.pkit/capabilities/software-engineering/decisions/DEC-002-code-review-panel.md#4-knowledge-split)).

## TERM-code-review-panel — code-review panel

**Example:** a pull request whose diff changes a script needs the approval of the whole code-review panel. One that changes only documents, and closes an issue with a `type`, needs the `docs-reviewer` alone.

**Distinctions:**

- **The core's reviewers:** the `critic`, the `architect` and the other reviewer agents the core ships. They judge a draft or a diff against the methodology's disciplines and rules, and none judges a change's correctness or its security ([COR-024](../../../.pkit/decisions/core/COR-024-critic-and-architect-agents.md)).
- **The `pm-reviewer`:** project-management's reviewer, which judges a pull request against project-management's conventions, never the pull request's code ([software-engineering DEC-002](../../../.pkit/capabilities/software-engineering/decisions/DEC-002-code-review-panel.md)).
- **The `software-engineer` agent:** it writes the code the panel judges, and posts no verdict ([software-engineering DEC-001 point 1](../../../.pkit/capabilities/software-engineering/decisions/DEC-001-producer-agent-and-conventions-seam.md#1-producer-agent)).

## TERM-conventions-corpus — conventions corpus

**Example:** the `software-engineer` agent reads the conventions corpus before it writes a change's code, and checks its own diff against it.

**Distinctions:**

- **The methodology's conventions:** conventional commits, branch names and the no-shared-files invariant, which bind every project. The `convention-compliance-reviewer` checks them, and never reads the corpus ([software-engineering DEC-001 point 4](../../../.pkit/capabilities/software-engineering/decisions/DEC-001-producer-agent-and-conventions-seam.md#4-producer--checker-boundary)).
- **The reviewers' knowledge:** what each code-review agent knows of any project. The project's own rules come from the corpus alone ([software-engineering DEC-002 point 4](../../../.pkit/capabilities/software-engineering/decisions/DEC-002-code-review-panel.md#4-knowledge-split)).

## TERM-criterion — criterion

**Example:** a Task's criterion says that `report --since <date>` prints only the entries after the date. It names one behaviour, so one test runs it. The `code-reviewer` blocks the change that closes the Task where no test runs that command ([software-engineering DEC-006 point 8](../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#8-land-passing-at-the-head-and-reviewed)).

**Distinctions:**

- **A criterion that names no behaviour:** one a user or a caller cannot see the software do, such as a document brought up to date. It asks for no test of a real path ([DEC-006 point 1](../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#1-a-piece-of-work-and-the-roles-it-meets)).
- **Whether a change meets its criteria:** a question for the work tracker, which ticks the criteria (DEC-006 point 1). The `code-reviewer` reads whether each criterion has its test. The `code-reviewer` also checks that the change does what its Task says, and a shown break blocks the change ([DEC-021 point 2](../../../.pkit/capabilities/software-engineering/decisions/DEC-021-focus-of-the-code-reviewers-readings.md#2-a-break-of-what-the-task-says)).

## TERM-exclusion — exclusion

**Example:** a project keeps a deliberately broken Python file as a test's input. It leaves the file out of the code checks, with the reason that the test needs it broken.

**Distinctions:**

- **A file no language's checks cover:** a touched file of a language no installed capability brings, such as a `README.md`. The code checks report it on each run, and the project wrote no exclusion for it ([DEC-005 point 6](../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#6-no-file-passes-in-silence)).
- **A loosening:** it lowers what the checks hold a file to, and the file is still checked.

## TERM-hand-off — hand-off

**Example:** the `software-engineer` agent's hand-off says that the change wrote answers. The hand-off also names, for the developer to decide, a revalidation of a document the change check did not ask about.

**Distinctions:**

- **A process's hand-off:** the point where one process's subject passes to another process. A connection may declare that point checkable ([COR-042](../../../.pkit/decisions/core/COR-042-process-health.md)). A process's hand-off is no report to a person.
- **The pull request's description:** what the change's author writes for its reviewers and for the merge authoriser. A hand-off goes to the person the agent works for.

## TERM-languages-checks — language's checks

**Example:** `software-engineering-python` brings ruff and its settings for Python. A project that writes Python installs it beside software-engineering ([DEC-005 point 4](../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#4-a-capability-for-each-language-fills-the-floors-slot)). `software-engineering-javascript` brings Biome and its settings for JavaScript, TypeScript and style sheets together, since Biome reads all three.

**Distinctions:**

- **A project's own check:** a script the project keeps and names among the entries of the code checks. It runs beside a language's checks, and ships no settings.

## TERM-loosening — loosening

**Example:** a project raises the size a file may reach, or turns off a rule of ruff's that the language's settings turn on. Each needs its reason, and the code checks report it ([DEC-005 point 10](../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#10-the-project-owns-the-numbers-and-the-check-reads-the-settings-in-force)).

**Distinctions:**

- **A tightening:** a stricter number, or a rule the project adds. It asks for no reason.
- **An exception:** it lets one line through, with its reason, and loosens nothing else ([DEC-005 point 8](../../../.pkit/capabilities/software-engineering/decisions/DEC-005-floor-of-checks.md#8-exclusions-exceptions-and-loosenings-carry-their-reason-and-the-check-reports-them)).

## TERM-page-of-good-practice — page of good practice

**Example:** a project declares that `shop/` holds web pages. The page of good practice for web pages then binds on `shop/index.html`, beside the general one, which binds on every file.

**Distinctions:**

- **The conventions corpus:** the project's own standards, which hold over every page of good practice wherever they speak ([software-engineering DEC-013 point 8](../../../.pkit/capabilities/software-engineering/decisions/DEC-013-pages-by-kind-of-software.md#8-a-fixed-order-of-the-kinds-of-page-decides-which-holds)).
- **The code checks:** tools run them, and a rule a tool holds stands on no page of good practice ([software-engineering DEC-007 point 1](../../../.pkit/capabilities/software-engineering/decisions/DEC-007-page-of-good-practice.md#1-a-page-its-marks-and-the-test-a-line-passes)).
- **A web page:** what a person opens in a browser. A page of good practice for web pages sets how their code is written.

## TERM-piece-of-work — piece of work

**Example:** one export in three formats, built in one change, since the three share a design. It lands working before the piece that builds on it starts ([software-engineering DEC-006 point 2](../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#2-the-software-grows-piece-by-piece)).

**Distinctions:**

- **A layer:** the code of many behaviours in one part, such as their storage, which works only once later changes land. A piece of work is never one (DEC-006 point 2).
- **A spike:** code that answers one question about a path before a piece of work is framed. It lands as no piece of work ([DEC-006 point 3](../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#3-the-steps-of-one-piece)).

## TERM-real-path — real path

**Example:** a test runs `report --since 2026-01-01` on real files and reads what it prints. A stand-in may replace a web service the project calls, and never the project's own code that filters the entries ([software-engineering DEC-006 point 5](../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#5-tests-one-for-each-promised-behaviour-of-its-real-path-seen-failing-at-the-base)).

**Distinctions:**

- **A test of a unit with its collaborators replaced:** where the conventions corpus draws the edge of the project's own code at a unit, such a test runs a real path. Where the corpus is silent, it does not (DEC-006 point 5).

## TERM-short-design — short design

**Example:** the description of a change that adds `report --since` says what the option does and where it goes in the code. It names a test for each of the Task's criteria. For a new web page, it also says who opens the page and what they must see first ([software-engineering DEC-006 point 4](../../../.pkit/capabilities/software-engineering/decisions/DEC-006-development-process.md#4-frame-a-short-design-and-one-home-for-each-choice)).

**Distinctions:**

- **A decision record:** it holds a choice that binds beyond one piece of work. A short design holds only what binds nothing beyond its piece (DEC-006 point 4).
- **A design document:** a file of its own beside the code. No piece of work keeps one (DEC-006 point 4).

## TERM-walking-skeleton — walking skeleton

**Example:** each Task of new reporting work would lay out its code alone. A walking skeleton builds one report end to end first. The `software-engineer` agent writes the layout the skeleton settles into the conventions corpus, in the skeleton's change.

**Distinctions:**

- **Foundation:** the Feature that comes first where the Tasks of new work would share a choice nothing settles. Its Tasks hold the records of the architectural choices, then the walking skeleton. Between them, a Task declares each kind of software the project gains, such as a web page (project-management DEC-060 points [1](../../../.pkit/capabilities/project-management/decisions/DEC-060-foundation-before-slices.md#1-a-choice-that-tasks-would-share-and-nothing-settles-calls-for-a-foundation) and [2](../../../.pkit/capabilities/project-management/decisions/DEC-060-foundation-before-slices.md#2-the-foundation-is-one-feature-built-one-task-at-a-time)).
- **Slice:** a Task of the new work, planned once the foundation is done, against the accepted records and the skeleton's code ([project-management DEC-060 point 3](../../../.pkit/capabilities/project-management/decisions/DEC-060-foundation-before-slices.md#3-the-first-plan-files-the-foundation-and-the-second-plans-the-slices)).
- **The first slice:** where one agent builds all the work in order, the person may fold the skeleton into it. The first slice's merged code then sets the conventions (project-management DEC-060 point 2).
