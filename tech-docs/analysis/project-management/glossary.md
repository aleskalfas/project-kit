---
builds-on:
  - analysis: core
    version: 2.0.0
    terms:
      - {id: TERM-adapter, name: adapter}
      - {id: TERM-agent-definition, name: agent definition}
      - {id: TERM-anchor, name: anchor}
      - {id: TERM-answer, name: answer}
      - {id: TERM-answer-file, name: answer file}
      - {id: TERM-artefact, name: artefact}
      - {id: TERM-artefact-type, name: artefact type}
      - {id: TERM-backbone, name: backbone}
      - {id: TERM-base, name: base}
      - {id: TERM-capability, name: capability}
      - {id: TERM-change, name: change}
      - {id: TERM-change-check, name: change check}
      - {id: TERM-component, name: component}
      - {id: TERM-consent, name: consent}
      - {id: TERM-data-point, name: data point}
      - {id: TERM-decision-record, name: decision record}
      - {id: TERM-default-branch, name: default branch}
      - {id: TERM-distribution, name: distribution}
      - {id: TERM-finding, name: finding}
      - {id: TERM-harness, name: harness}
      - {id: TERM-head, name: head}
      - {id: TERM-install, name: install}
      - {id: TERM-methodology, name: methodology}
      - {id: TERM-package-metadata, name: package metadata}
      - {id: TERM-process, name: process}
      - {id: TERM-project, name: project}
      - {id: TERM-pull-request, name: pull request}
      - {id: TERM-report, name: report}
      - {id: TERM-revalidation-answer, name: revalidation answer}
      - {id: TERM-reviewer, name: reviewer}
      - {id: TERM-role, name: role}
      - {id: TERM-rule, name: rule}
      - {id: TERM-scratchpad-note, name: scratchpad note}
      - {id: TERM-skill, name: skill}
      - {id: TERM-system, name: system}
      - {id: TERM-validation, name: validation}
      - {id: TERM-version, name: version}
    actors:
      - id: ACT-adopter
        name: Adopter
        needs:
          - Set up my project's topology in the project's committed configuration, so that every clone reads the same seats from the default branch.
          - Measure one topology against another on comparable work, by figures GitHub holds.
      - id: ACT-developer
        name: Developer
        needs:
          - File a Task under its parent, with its title and the sections its body needs checked as it is filed.
          - Move my issue through its lifecycle, with each move checked and the moves that need my authorisation never made without it.
          - Have the reviewer agents my change requires review my pull request, each verdict standing only while I change nothing its reviewer checks.
      - id: ACT-ai-agent
        name: AI agent
        needs:
          - Take a seat of my project's topology for my clone, and act as that seat's agent.
      - id: ACT-ci-pipeline
        name: CI pipeline
      - id: ACT-merge-authoriser
        name: Merge authoriser
      - id: ACT-operator
        name: Operator
TERM-audit-comment:
  name: audit comment
  noun-forms: [audit comments]
  status: active
  definition: "message project-management posts recording a person's reason or consent for a write project-management governs, or at the project's fullest setting each governed write"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/audit.py
          - .pkit/capabilities/project-management/scripts/edit-issue.py
          - .pkit/capabilities/project-management/scripts/_lib/pools.py
        record:
          - project-management:DEC-049
          - project-management:DEC-014
          - project-management:DEC-061#6
          - COR-001
          - COR-002
          - COR-010
          - COR-048#5
          - COR-059#4
          - project-management:DEC-078#2
TERM-authorisation:
  name: authorisation
  noun-forms: [authorisations]
  status: active
  definition: "person's decision that one issue may make a move the issue lifecycle leaves to a person, given in the session and for that issue alone"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/workflow.yaml
        record:
          - project-management:DEC-006
          - project-management:DEC-014
          - project-management:DEC-055#3
TERM-batch-plan:
  name: batch plan
  noun-forms: [batch plans]
  status: active
  definition: "outline of issues for one intent, each with its parent and use-case entries, approved whole by a person before the project-manager agent files any"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/skills/pm/batch-plan.md
          - .pkit/capabilities/project-management/agents/project-manager/project-manager.md
        record:
          - project-management:DEC-029
          - project-management:DEC-054#5
          - project-management:DEC-061#6
TERM-build-claim:
  name: build claim
  noun-forms: [build claims]
  status: active
  definition: "typed line in an issue's `## Deferred builds` section, naming a point a decision record leaves for later that the issue's work carries out"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/build_claims.py
          - .pkit/capabilities/project-management/scripts/_lib/claim_filing.py
        record:
          - project-management:DEC-087#1
          - COR-076#4
          - COR-006
          - COR-025
          - COR-058#1
          - COR-066#1
TERM-builder-agent:
  name: builder agent
  noun-forms: [builder agents]
  status: active
  definition: "assistant the build command starts in a fresh session for one worker's Task, in a sandboxed clone of its own, seeing only the Task's brief"
  pkit:
    friction:
      anchors:
        record:
          - project-management:DEC-063#1
          - project-management:DEC-063#3
          - project-management:DEC-063#4
TERM-bypass:
  name: bypass
  status: active
  definition: "override of a check that refuses by default, made with a person's explicit reason, recorded before the write where the project keeps audit comments"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/validation-severity.yaml
        record:
          - project-management:DEC-014
          - project-management:DEC-046#1
          - COR-001
          - COR-010
TERM-cascade:
  name: cascade
  status: active
  definition: "effect of an issue's move on issues above it, each brought forward where it is behind, and offered for closing once no child is open"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/move-issue.py
          - .pkit/capabilities/project-management/scripts/close-issue.py
        record:
          - project-management:DEC-006
          - project-management:DEC-034
TERM-check-at-the-landing:
  name: check at the landing
  noun-forms: [checks at the landing]
  status: active
  definition: "test a capability or a project has project-management's merge command run on each change, whose failures warn before a merge and never refuse it"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/landing_checks.py
          - .pkit/capabilities/project-management/schemas/landing-checks.schema.json
        record:
          - project-management:DEC-089#1
          - project-management:DEC-089#3
          - project-management:DEC-089#4
          - project-management:DEC-089#7
TERM-checkbox:
  name: checkbox
  noun-forms: [checkboxes]
  status: active
  definition: "box in an issue's body beside one claim, which is ticked once the claim is checked and must be ticked before the issue closes"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/body-format.yaml
          - .pkit/capabilities/project-management/scripts/_lib/checkbox_gate.py
        record:
          - project-management:DEC-007
          - project-management:DEC-038
TERM-checks-of-waits:
  name: checks of waits
  status: active
  definition: "refusals and holds that keep a Task behind unfinished work it rests on, turned on or off by one key in the project's configuration"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/waits_key.py
        record:
          - project-management:DEC-085#11
          - COR-001
          - COR-010
TERM-classification-axis:
  name: classification axis
  noun-forms: [classification axes]
  status: active
  definition: "dimension giving every issue one value, from a fixed set or the project's own, carried where a substrate map puts it, by default a label"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/classification.yaml
        record:
          - project-management:DEC-012
          - project-management:DEC-036#1
          - project-management:DEC-036#2
          - COR-001
          - COR-010
TERM-clone:
  name: clone
  noun-forms: [clones]
  status: active
  definition: "working copy of a project's repository on one machine, which keeps the number, key and seat it takes in a file it never commits"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/instance_identity.py
        record:
          - project-management:DEC-035#1
          - project-management:DEC-058#5
          - project-management:DEC-059#4
          - project-management:DEC-059#6
          - COR-001
          - COR-010
TERM-clone-key:
  name: clone key
  noun-forms: [clone keys]
  status: active
  definition: "generated identifier that tells one working copy apart from another under one account, kept in a file it never commits"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/instance_identity.py
        record:
          - project-management:DEC-058#5
          - project-management:DEC-035#1
          - project-management:DEC-059#6
TERM-close-trigger:
  name: close trigger
  noun-forms: [close triggers]
  status: active
  definition: "line opening a Milestone's description that names when it ends: at its due date, once its issues are done, or at whichever comes first"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/time-containers.yaml
          - .pkit/capabilities/project-management/scripts/_lib/milestone.py
        record:
          - project-management:DEC-016
TERM-completed-close:
  name: completed close
  noun-forms: [completed closes]
  status: active
  definition: "end of a Task whose work was no pull request, which a person authorises once every checkbox is ticked, naming where the result lives"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/close-issue.py
          - .pkit/capabilities/project-management/schemas/workflow.yaml
        record:
          - project-management:DEC-006
          - project-management:DEC-007
          - COR-009#1
          - COR-009#2
          - COR-009#3
          - COR-009#5
TERM-contest:
  name: contest
  status: active
  definition: "comment on a pull request in which the builder holds that a judged block does not break its line, with the builder's reason"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/judged_block_verbs.py
          - .pkit/capabilities/project-management/scripts/_lib/judged_blocks.py
        record:
          - project-management:DEC-091#2
          - project-management:DEC-091#4
          - COR-009#1
          - COR-009#2
          - COR-009#3
          - COR-009#5
TERM-deferred-build:
  name: deferred build
  noun-forms: [deferred builds]
  status: active
  definition: "point of a decision record committing to alter the system once a condition outside the planned work holds, which the record's front matter names"
  pkit:
    friction:
      anchors:
        path:
          - src/project_kit/deferred_builds.py
          - .pkit/capabilities/project-management/scripts/_lib/build_claims.py
        record:
          - COR-076#1
          - COR-076#2
          - COR-006
          - COR-025
          - COR-058#1
          - COR-066#1
TERM-directing-seat:
  name: directing seat
  noun-forms: [directing seats]
  status: active
  definition: "planning agent's or lead agent's place in a topology that a worker agent's place names, whose recorded session alone may direct that worker by message"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/topology.py
          - .pkit/capabilities/project-management/schemas/topology.schema.json
          - .pkit/capabilities/project-management/scripts/_lib/seat_sessions.py
        record:
          - project-management:DEC-081#3
          - project-management:DEC-059#2
          - project-management:DEC-084#2
TERM-epic:
  name: EPIC
  noun-forms: [EPICs]
  status: active
  definition: "issue that states an outcome spanning several quarters, under which the work that delivers it is filed"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/issue-types.yaml
        record:
          - project-management:DEC-004
TERM-feature:
  name: Feature
  status: active
  definition: "issue that claims one coherent piece of functionality, with checkboxes that verify it, under which the Tasks that deliver it are filed"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/issue-types.yaml
        record:
          - project-management:DEC-004
TERM-fixer:
  name: fixer
  noun-forms: [fixers]
  status: active
  definition: "agent declared for artefact types, which a command starts, where the project granted it, to propose answers for out-of-date artefacts of those artefact types"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/fixers.py
          - .pkit/capabilities/project-management/scripts/fix-drift.py
          - .pkit/capabilities/project-management/scripts/grant-fixer.py
        record:
          - project-management:DEC-056#1
          - project-management:DEC-056#2
          - COR-056#1
          - COR-056#2
          - COR-056#3
          - COR-056#5
          - project-management:DEC-056#3
          - COR-050#1
          - COR-050#3
          - COR-050#4
          - COR-062#1
          - COR-001
          - COR-010
TERM-foundation:
  name: foundation
  noun-forms: [foundations]
  status: active
  definition: "first part of new work, filed as one Feature, whose Tasks settle the choices its slices would share before they are planned"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/skills/pm/batch-plan.md
        record:
          - project-management:DEC-060
TERM-hint-of-a-wait:
  name: hint of a wait
  noun-forms: [hints of a wait]
  status: active
  definition: "Task-body text placing the Task after an open issue, or citing decision records its branch leaves unchanged, unaccepted on the branch it merges into"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/wait_filing.py
        record:
          - project-management:DEC-085#7
          - COR-006
          - COR-025
          - COR-058#1
          - COR-066#1
          - COR-009#1
          - COR-009#5
          - COR-050#3
          - COR-050#6
TERM-idle-change:
  name: idle change
  noun-forms: [idle changes]
  status: active
  definition: "pull request ready for review, untouched for the days the project sets, waiting on no person and clashing ahead only with its own kind"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/idle_changes.py
        record:
          - project-management:DEC-092#1
          - project-management:DEC-090#1
          - COR-009#1
          - COR-009#2
          - COR-009#3
          - COR-009#5
TERM-instance:
  name: instance
  noun-forms: [instances]
  status: active
  definition: "clone of a project's repository with a separate number, which tells work in the clone apart from work in the same person's other clones"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/instance_identity.py
          - .pkit/capabilities/project-management/scripts/set-instance.py
        record:
          - project-management:DEC-035#1
          - project-management:DEC-045#1
          - project-management:DEC-058#5
          - project-management:DEC-059#6
          - project-management:DEC-076#4
          - COR-001
          - COR-010
TERM-integration-branch:
  name: integration branch
  status: active
  noun-forms: [integration branches]
  definition: "long-running shared line of commits named in an issue's body, which its Tasks' changes merge into and which lands as one change closing that issue"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/git-conventions.yaml
          - .pkit/capabilities/project-management/scripts/_lib/wait_gates.py
        record:
          - project-management:DEC-013
          - project-management:DEC-085#8
          - COR-009#1
          - COR-009#5
          - COR-050#3
          - COR-050#6
TERM-issue:
  name: issue
  status: active
  definition: "item of work a GitHub repository tracks, with a title, a body and labels, which project-management files as one of four types"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/issue-types.yaml
        record:
          - project-management:DEC-003
          - project-management:DEC-004
TERM-issue-lifecycle:
  name: issue lifecycle
  status: active
  definition: "process that takes an item of tracked work from Todo through Backlog, In Progress and Review to Done, a person holding its scheduling and end"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/workflow.yaml
          - .pkit/capabilities/project-management/scripts/move-issue.py
        record:
          - project-management:DEC-006
          - project-management:DEC-033
          - project-management:DEC-062#5
          - COR-033
          - COR-044
          - COR-053#2
TERM-journal:
  name: journal
  noun-forms: [journals]
  status: active
  definition: "record the backbone's engine appends of each move of a process, with who made it, kept only where the project turns it on"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/move_journal.py
        record:
          - project-management:DEC-049#1
          - project-management:DEC-033
          - COR-033#P7
          - COR-033
          - COR-044
          - COR-053#2
          - COR-059#1
          - COR-001
          - COR-010
TERM-judged-block:
  name: judged block
  noun-forms: [judged blocks]
  status: active
  definition: "finding that withholds an approval where, on a reading, what it names on the diff breaks a line its document marks as stopping the merge"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/judged_blocks.py
        record:
          - project-management:DEC-091#1
          - COR-050#12
          - COR-055#4
          - COR-055#5
          - COR-057#3
TERM-kind-of-software:
  name: kind of software
  noun-forms: [kinds of software]
  status: active
  definition: "class that code falls in by what the code is to those who use it, such as a terminal command or a browser page"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/software-engineering/schemas/good-practice-kinds.schema.json
        record:
          - software-engineering:DEC-013#1
TERM-kind-of-work:
  name: kind of work
  noun-forms: [kinds of work]
  status: active
  definition: "value an issue takes on the `type` classification axis, such as `bug`, `docs` or `test`, which sets the prefix a Task's title opens with"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/classification.yaml
          - .pkit/capabilities/project-management/scripts/_lib/title_rules.py
        record:
          - project-management:DEC-012
          - project-management:DEC-011
          - project-management:DEC-059#7
TERM-lifecycle-hook:
  name: lifecycle hook
  noun-forms: [lifecycle hooks]
  status: active
  definition: "step a project declares in a file of its own for one of project-management's commands, which the command runs after its own writes succeed"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/hooks.py
        record:
          - project-management:DEC-024
          - COR-001
          - COR-010
TERM-loop:
  name: loop
  status: active
  definition: "series of rounds that a seat's agent runs through the pm skill's procedure for what the seat says the agent does: planning, building or both"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/skills/pm/work-loop.md
        record:
          - project-management:DEC-059#8
          - COR-005
          - COR-006
          - COR-020
TERM-loop-of-waits:
  name: loop of waits
  noun-forms: [loops of waits]
  status: active
  definition: "chain in which each issue is not to start until the next one's work has landed, leading back to the issue it starts from"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/wait_graph.py
        record:
          - project-management:DEC-085#4
TERM-merge-gate:
  name: merge gate
  status: active
  definition: "set of conditions a pull request must meet before project-management lands it, such as its verdicts standing, its checks green and its issues' checkboxes ticked"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/done-work.py
          - .pkit/capabilities/project-management/scripts/_lib/ci_checks.py
        record:
          - project-management:DEC-028
          - project-management:DEC-007
          - project-management:DEC-026
          - project-management:DEC-085#8
          - project-management:DEC-085#9
          - COR-009#1
          - COR-009#2
          - COR-009#3
          - COR-009#5
TERM-messaging-address:
  name: messaging address
  noun-forms: [messaging addresses]
  status: active
  definition: "location at which the harness delivers the messages sent to one session it hosts, in the one form the backbone gives, which names no user"
  pkit:
    friction:
      anchors:
        path:
          - src/project_kit/harness_session.py
          - .pkit/capabilities/project-management/scripts/_lib/processes.py
        record:
          - project-management:DEC-084#1
          - COR-006
          - COR-047
          - COR-010
          - COR-059#1
TERM-milestone:
  name: Milestone
  noun-forms: [Milestones]
  status: active
  definition: "container of issues, kept by GitHub apart from them, that closes at its due date, once its issues close, or at whichever comes first"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/time-containers.yaml
          - .pkit/capabilities/project-management/scripts/_lib/milestone.py
        record:
          - project-management:DEC-016
          - project-management:DEC-004
TERM-milestone-category:
  name: Milestone category
  noun-forms: [Milestone categories]
  status: active
  definition: "class of GitHub's containers of issues that a project declares, with the title format, default close trigger and meaning its members share"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/create-milestone.py
        record:
          - project-management:DEC-016
          - COR-001
          - COR-010
TERM-organizer-seat:
  name: organizer seat
  noun-forms: [organizer seats]
  status: active
  definition: "topology's one place, if any, whose clone may release any other place by force, a privilege the reviewed topology grants"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/topology.py
          - .pkit/capabilities/project-management/schemas/topology.schema.json
        record:
          - project-management:DEC-059#2
          - project-management:DEC-059#5
TERM-owner:
  name: owner
  noun-forms: [owners]
  status: active
  definition: "instance an issue belongs to, paired with the issue's assignee, whose other instances leave the issue alone"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/instance_ownership.py
          - .pkit/capabilities/project-management/schemas/instance-ownership.yaml
        record:
          - project-management:DEC-035#2
          - project-management:DEC-035#6
          - project-management:DEC-043
          - project-management:DEC-059#9
TERM-ownership:
  name: ownership
  noun-forms: [ownerships]
  status: active
  definition: "instance's mark on an issue it owns, counting until the mark lapses or, under a topology, the seat the mark names is released"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/instance_claims.py
          - .pkit/capabilities/project-management/scripts/_lib/instance_ownership.py
        record:
          - project-management:DEC-035#2
          - project-management:DEC-035#3
          - project-management:DEC-043#3
          - project-management:DEC-059#9
TERM-pace:
  name: pace
  status: active
  definition: "most run slots that may be held at once in one clone, all its sessions together: one, a larger number, or no bound"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/pace.py
          - .pkit/capabilities/project-management/scripts/_lib/clone_pace.py
        record:
          - project-management:DEC-082#1
          - project-management:DEC-082#2
          - project-management:DEC-082#6
          - project-management:DEC-082#8
TERM-parent-reference:
  name: parent reference
  status: active
  definition: "first line of an issue's body that names the issue or Milestone it sits under, in the form its type declares"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/issue-types.yaml
          - .pkit/capabilities/project-management/scripts/_lib/body_parent_ref.py
        record:
          - project-management:DEC-005
TERM-pool:
  name: pool
  noun-forms: [pools]
  status: active
  definition: "set of open Milestones a person marks with one name, whose work only the seats serving that name take of their own choosing"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/pools.py
        record:
          - project-management:DEC-061
TERM-ready-task:
  name: ready Task
  noun-forms: [ready Tasks]
  status: active
  definition: "issue for one unit of work, in Backlog with no owner and shown free of unfinished prerequisites, or In Progress whose ownership no longer counts"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/next-task.py
          - .pkit/capabilities/project-management/scripts/_lib/task_pool.py
        record:
          - project-management:DEC-059#7
          - project-management:DEC-059#9
          - project-management:DEC-005
          - project-management:DEC-085#8
          - project-management:DEC-085#11
TERM-recorded-session:
  name: recorded session
  noun-forms: [recorded sessions]
  status: active
  definition: "AI agent's run in its harness that a seat's state issue names as the one running the seat's loop"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/seat_sessions.py
          - .pkit/capabilities/project-management/scripts/take-seat.py
        record:
          - project-management:DEC-081#4
          - project-management:DEC-084#1
          - project-management:DEC-084#3
          - COR-006
          - COR-047
TERM-required-reviewer:
  name: required reviewer
  noun-forms: [required reviewers]
  status: active
  definition: "agent whose approving verdict a pull request needs to merge, named in the project's settings or contributed by a capability whose condition the change meets"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/required_reviewers.py
          - .pkit/capabilities/project-management/schemas/review-contributions.yaml
        record:
          - project-management:DEC-032#D1
          - project-management:DEC-032#D2
          - project-management:DEC-027
          - COR-009#1
          - COR-009#2
          - COR-009#3
          - COR-009#5
          - COR-001
          - COR-010
          - COR-017
          - COR-026
          - COR-031
          - COR-050#3
          - COR-050#6
TERM-ruling:
  name: ruling
  noun-forms: [rulings]
  status: active
  definition: "decision on a contest by the person who authorises the merge, upheld or for the builder, posted with their reason on the pull request"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/judged_block_verbs.py
          - .pkit/capabilities/project-management/scripts/_lib/judged_blocks.py
          - .pkit/capabilities/project-management/scripts/_lib/judged_block_landing.py
        record:
          - project-management:DEC-091#3
          - project-management:DEC-091#4
          - project-management:DEC-091#5
          - COR-009#1
          - COR-009#2
          - COR-009#3
          - COR-009#5
TERM-run-slot:
  name: run slot
  noun-forms: [run slots]
  status: active
  definition: "room in a clone for one execution of an agent that the clone's own agent starts or resumes, such as a reviewer"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/register.py
          - .pkit/capabilities/project-management/scripts/_lib/register_count.py
        record:
          - project-management:DEC-082#1
          - project-management:DEC-082#2
          - project-management:DEC-082#7
TERM-scope:
  name: scope
  status: active
  definition: "part of a project's work that one AI agent of a topology takes issues from"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/topology.py
          - .pkit/capabilities/project-management/scripts/_lib/task_pool.py
        record:
          - project-management:DEC-045#3
          - project-management:DEC-059#7
          - project-management:DEC-018
          - project-management:DEC-061#1
          - project-management:DEC-061#5
          - COR-001
          - COR-010
TERM-seat:
  name: seat
  noun-forms: [seats]
  status: active
  definition: "topology's place, held by at most one clone, saying whether that clone's agent plans, builds or does both, and which agent definition the agent follows"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/topology.py
          - .pkit/capabilities/project-management/scripts/take-seat.py
          - .pkit/capabilities/project-management/scripts/release-seat.py
        record:
          - project-management:DEC-045#1
          - project-management:DEC-045#3
          - project-management:DEC-059#2
          - project-management:DEC-059#4
          - project-management:DEC-029
          - COR-006
          - COR-013#1
          - COR-013#2
          - COR-013#5
TERM-state-issue:
  name: state issue
  noun-forms: [state issues]
  status: active
  definition: "GitHub item outside the work's hierarchy, whose comments log each new value of one piece of shared data, and whose description shows the current value"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/state_issues.py
        record:
          - project-management:DEC-058
          - project-management:DEC-043#3
          - project-management:DEC-043#4
TERM-substrate-map:
  name: substrate map
  noun-forms: [substrate maps]
  status: active
  definition: "file of the project's own that says, for each classification axis and an issue's state, which part of GitHub carries it, or that none does"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/substrate-map.yaml
          - .pkit/capabilities/project-management/schemas/substrate-map.schema.json
          - .pkit/capabilities/project-management/scripts/_lib/axis_labels.py
        record:
          - project-management:DEC-036#1
          - project-management:DEC-036#2
          - project-management:DEC-062#4
          - project-management:DEC-062#5
          - COR-001
          - COR-010
TERM-task:
  name: Task
  status: active
  definition: "issue for one unit of work, which one pull request delivers or, where the work is no pull request, a completed close ends"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/issue-types.yaml
        record:
          - project-management:DEC-004
          - project-management:DEC-006
          - COR-009#1
          - COR-009#2
          - COR-009#3
          - COR-009#5
TERM-topology:
  name: topology
  noun-forms: [topologies]
  status: active
  definition: "set of seats a project declares for the AI agents that work on the project at once"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/topology.py
        record:
          - project-management:DEC-045
          - project-management:DEC-059#1
          - project-management:DEC-059#2
          - project-management:DEC-008
          - COR-001
          - COR-010
TERM-umbrella:
  name: Umbrella
  status: active
  definition: "issue that groups related work by a theme it shares, and claims no functionality of its own"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/issue-types.yaml
        record:
          - project-management:DEC-004
TERM-use-case-entry:
  name: use-case entry
  noun-forms: [use-case entries]
  status: active
  definition: "item a component or the project fills into a work-tracking data point, naming one goal the project's software serves, by its id, title and status"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/use-cases.schema.json
          - .pkit/capabilities/project-management/scripts/_lib/use_case_citations.py
        record:
          - project-management:DEC-054#1
          - COR-010
          - COR-052#1
          - COR-052#2
          - COR-052#3
          - COR-052#6
          - COR-053#2
          - COR-061#1
          - COR-053#1
          - COR-053#7
          - COR-001
TERM-verdict:
  name: verdict
  noun-forms: [verdicts]
  status: active
  definition: "comment a reviewer agent posts on a pull request, carrying a marker, whose first line approves the change or requests changes to it"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/agent_verdicts.py
          - .pkit/capabilities/project-management/scripts/_lib/verdict_freshness.py
        record:
          - project-management:DEC-028
          - COR-024
          - COR-050#3
          - COR-057#1
          - COR-057#3
          - COR-064#4
          - COR-057#5
          - COR-009#1
          - COR-009#2
          - COR-009#3
          - COR-009#5
          - COR-050#6
TERM-wait:
  name: wait
  other-senses: [wait for, wait until, wait to, the wait ends, that wait, after the wait]
  status: active
  definition: "recorded relation between two issues, in which one is not to start until the other's work has landed"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/waits.py
          - .pkit/capabilities/project-management/scripts/_lib/wait_writes.py
        record:
          - project-management:DEC-085#1
TERM-watch-issue:
  name: watch issue
  noun-forms: [watch issues]
  status: active
  definition: "Task with no parent, kept in Todo, stating a condition that starts a deferred build, until a completed close records that the condition holds"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/_lib/build_claims.py
          - .pkit/capabilities/project-management/scripts/_lib/claim_filing.py
          - .pkit/capabilities/project-management/scripts/move-issue.py
        record:
          - project-management:DEC-087#2
TERM-wont-do-close:
  name: won't-do close
  noun-forms: [won't-do closes]
  status: active
  definition: "ending of an issue in Todo or Backlog whose work is dropped, authorised by a person with a reason, every checkbox ticked or removed"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/scripts/close-issue.py
          - .pkit/capabilities/project-management/schemas/workflow.yaml
        record:
          - project-management:DEC-006
          - project-management:DEC-007
TERM-workstream:
  name: workstream
  noun-forms: [workstreams]
  status: active
  definition: "long-lived area the project invests in over many outcomes, declared in a file of the project's own, and one value of a classification axis"
  pkit:
    friction:
      anchors:
        path:
          - .pkit/capabilities/project-management/schemas/workstreams.yaml
          - .pkit/capabilities/project-management/scripts/_lib/workstreams.py
        record:
          - project-management:DEC-018
          - project-management:DEC-012
          - COR-001
          - COR-010
---

# Glossary

The words of the domain and what each means. A term's id is stable, and its name may change. The names it replaces are kept.

- **From core at 2.0.0:** the areas up to `030-change`, at project-management's floor. The core's glossary at 2.0.0 holds no answer file and no revalidation answer, which the core defined after that release.
  - **Term:** [adapter](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-adapter--adapter)
  - **Term:** [agent definition](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-agent-definition--agent-definition)
  - **Term:** [anchor](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-anchor--anchor)
  - **Term:** [answer](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-answer--answer)
  - **Term:** [answer file](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-answer-file--answer-file)
  - **Term:** [artefact](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-artefact--artefact)
  - **Term:** [artefact type](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-artefact-type--artefact-type)
  - **Term:** [backbone](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-backbone--backbone)
  - **Term:** [base](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-base--base)
  - **Term:** [capability](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-capability--capability)
  - **Term:** [change](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-change--change)
  - **Term:** [change check](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-change-check--change-check)
  - **Term:** [component](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-component--component)
  - **Term:** [consent](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-consent--consent)
  - **Term:** [data point](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-data-point--data-point)
  - **Term:** [decision record](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-decision-record--decision-record)
  - **Term:** [default branch](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-default-branch--default-branch)
  - **Term:** [distribution](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-distribution--distribution)
  - **Term:** [finding](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-finding--finding)
  - **Term:** [harness](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-harness--harness)
  - **Term:** [head](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-head--head)
  - **Term:** [install](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-install--install)
  - **Term:** [methodology](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-methodology--methodology)
  - **Term:** [package metadata](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-package-metadata--package-metadata)
  - **Term:** [process](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-process--process)
  - **Term:** [project](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-project--project)
  - **Term:** [pull request](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-pull-request--pull-request)
  - **Term:** [report](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-report--report)
  - **Term:** [revalidation answer](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-revalidation-answer--revalidation-answer)
  - **Term:** [reviewer](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-reviewer--reviewer)
  - **Term:** [role](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-role--role)
  - **Term:** [rule](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-rule--rule)
  - **Term:** [scratchpad note](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-scratchpad-note--scratchpad-note)
  - **Term:** [skill](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-skill--skill)
  - **Term:** [system](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-system--system)
  - **Term:** [validation](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-validation--validation)
  - **Term:** [version](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/glossary.md#term-version--version)
  - **Actor:** [Adopter](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/use-case-model/actors/ACT-adopter.md)
    - Set up my project's topology in the project's committed configuration, so that every clone reads the same seats from the default branch.
    - Measure one topology against another on comparable work, by figures GitHub holds.
  - **Actor:** [Developer](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/use-case-model/actors/ACT-developer.md)
    - File a Task under its parent, with its title and the sections its body needs checked as it is filed.
    - Move my issue through its lifecycle, with each move checked and the moves that need my authorisation never made without it.
    - Have the reviewer agents my change requires review my pull request, each verdict standing only while I change nothing its reviewer checks.
  - **Actor:** [AI agent](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/use-case-model/actors/ACT-ai-agent.md)
    - Take a seat of my project's topology for my clone, and act as that seat's agent.
  - **Actor:** [CI pipeline](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/use-case-model/actors/ACT-ci-pipeline.md)
  - **Actor:** [Merge authoriser](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/use-case-model/actors/ACT-merge-authoriser.md)
  - **Actor:** [Operator](https://github.com/aleskalfas/project-kit/blob/v2.0.0/tech-docs/analysis/core/use-case-model/actors/ACT-operator.md)

## TERM-audit-comment — audit comment

Explained in [VIEW-the-issue-lifecycle](domain-model/030-the-issue-lifecycle.md#audit-comment).

**Example:** `promote-issue 1712 --reason "scheduled this week"` posts an audit comment on #1712 that says why the check was bypassed, before it moves #1712 to Backlog. The account that posted it, which GitHub shows beside it, is who bypassed the check ([DEC-078 point 2](../../../.pkit/capabilities/project-management/decisions/DEC-078-one-actor-per-act.md#2-no-comment-names-an-authoriser-beside-its-poster-or-carries-an-email)).

**Distinctions:**

- **The timeline:** GitHub's own record of each label added or removed, with who did it and when. An audit comment adds what the timeline cannot: the reason, and the [version](../core/glossary.md#term-version--version) that made the edit ([DEC-049](../../../.pkit/capabilities/project-management/decisions/DEC-049-audit-journal-model.md)).
- **The journal:** the core's record of each move of a [process](../core/glossary.md#term-process--process), kept where the [project](../core/glossary.md#term-project--project) turns it on. Where it is kept, it is the canonical record, and the comments project it ([DEC-049 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-049-audit-journal-model.md#1-where-the-canonical-audit-trail-lives-follows-the-projects-journal-setting)).

## TERM-authorisation — authorisation

Explained in [VIEW-the-issue-lifecycle](domain-model/030-the-issue-lifecycle.md#authorisation).

**Example:** the developer authorises #1712's move from Todo to Backlog with `promote-issue 1712 --reason "scheduled this week"`. They authorise its landing by naming the [head](../core/glossary.md#term-head--head), in `land-work 1712 --yes --expect-head <sha>`.

**Distinctions:**

- **Consent:** the core's word for a person's agreement to a write. An authorisation decides that an [issue](#term-issue--issue) may make a move the team is bound by, whatever the command writes ([DEC-006](../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)).
- **Approval:** a [verdict](#term-verdict--verdict) that a [pull request](../core/glossary.md#term-pull-request--pull-request)'s [change](../core/glossary.md#term-change--change) may merge. It is no authorisation to merge, which stays the person's ([DEC-055 point 3](../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#3-the-review-and-the-authorisation)).
- **Bypass:** the override, with a reason, of a check that refuses by default. It is how a person authorises a move the [issue lifecycle](#term-issue-lifecycle--issue-lifecycle) refuses unless a person overrides it ([DEC-014](../../../.pkit/capabilities/project-management/decisions/DEC-014-validation-severity-model.md) and [DEC-046 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-046-override-flag-convention.md#1---bypass-gate--the-sanctioned-override-of-a-bypassable-with-audit-gate)).

## TERM-batch-plan — batch plan

Explained in [VIEW-batch-planning](domain-model/050-batch-planning.md#batch-plan).

**Example:** for the intent "let a [project](../core/glossary.md#term-project--project) rename a [workstream](#term-workstream--workstream)", the batch plan holds a [Feature](#term-feature--feature) under an [EPIC](#term-epic--epic) and three Tasks under the Feature. Each row gives its type, title, parent, workstream, [Milestone](#term-milestone--milestone), priority and [use-case entries](#term-use-case-entry--use-case-entry). Where the [topology](#term-topology--topology) declares [pools](#term-pool--pool), each row gives its Milestone's pool too, so the person's approval covers each [Task](#term-task--task)'s pool ([DEC-061 point 6](../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#6-putting-work-into-a-pool-is-the-persons-act)).

**Distinctions:**

- **The `batch-plan` procedure:** the sub-procedure of the `pm` [skill](../core/glossary.md#term-skill--skill) that the agent follows to draft a batch plan, ask for its approval and file it ([DEC-029](../../../.pkit/capabilities/project-management/decisions/DEC-029-project-manager-agent-shape.md)).
- **Filing:** what the agent does once the person approves the batch plan. It files each [issue](#term-issue--issue) through the [capability](../core/glossary.md#term-capability--capability)'s own commands, which check it as they file it (DEC-029).

## TERM-build-claim — build claim

**Example:** the record `PRJ-104` names its point 4 a [deferred build](#term-deferred-build--deferred-build), a cache for the read path. #1712's `## Deferred builds` section holds `Builds: PRJ-104#4`, a build claim on that point. #1712 also waits on #1700, whose [change](../core/glossary.md#term-change--change) proposes `PRJ-104`, and on the [watch issue](#term-watch-issue--watch-issue) #1705 (DEC-087 points [1](../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#1-an-issue-claims-a-deferred-build-with-a-typed-builds-line) and [2](../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#2-the-claiming-issue-waits-on-the-records-issue-and-on-a-watch-issue)).

**Distinctions:**

- **Wait:** the relation that keeps the claiming [issue](#term-issue--issue)'s work from starting. A build claim plans the work and holds nothing back. The issue's waits on the record's issue and on a watch issue hold it (DEC-087 point 2).
- **Ownership:** an [instance](#term-instance--instance)'s hold on an issue, which the code calls a claim. A build claim ties an issue to a deferred build, never to an instance (DEC-087 point 1).
- **A `Builds:` line elsewhere in the body:** such as one a description quotes. Only a line of the `## Deferred builds` section is a build claim, outside comments, fenced code and code spans (DEC-087 point 1).
- **A bare `DEC-NNN#N`:** a [capability](../core/glossary.md#term-capability--capability)'s record named without its capability. It is no build claim, and filing refuses it (DEC-087 points 1 and [3](../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#3-one-reader-reads-the-lines-and-the-writer-checks-them)).

## TERM-builder-agent — builder agent

Explained in [VIEW-parallel-work](domain-model/060-parallel-work.md#builder-agent).

**Example:** the worker of the [seat](#term-seat--seat) `api-worker` starts #1712, and the build command starts a builder agent on a brief written from #1712. The builder agent ends with its commits, and the worker pushes them and opens the [pull request](../core/glossary.md#term-pull-request--pull-request).

**Distinctions:**

- **Worker agent:** the actor whose seat holds the [Task](#term-task--task). The worker agent writes to GitHub and pushes, and a builder agent does neither ([DEC-063 point 4](../../../.pkit/capabilities/project-management/decisions/DEC-063-task-builder.md#4-the-builder-runs-in-a-sandboxed-clone-of-its-own-under-rules-that-leave-the-seats-writes-to-the-seat)).
- **Helper agent:** an agent a lead agent starts for a Task of the lead's [scope](#term-scope--scope). A helper agent acts as the lead's [instance](#term-instance--instance), and a builder agent acts as no instance ([DEC-059 point 6](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology)).

## TERM-bypass — bypass

Explained in [VIEW-the-issue-lifecycle](domain-model/030-the-issue-lifecycle.md#bypass).

**Example:** `promote-issue 1712 --reason "scheduled this week"` moves #1712 to Backlog as a bypass, with that reason.

**Distinctions:**

- **`--force`:** the operator's override of a check that guards what must never happen. That check takes no bypass (DEC-046 points [1](../../../.pkit/capabilities/project-management/decisions/DEC-046-override-flag-convention.md#1---bypass-gate--the-sanctioned-override-of-a-bypassable-with-audit-gate) and [2](../../../.pkit/capabilities/project-management/decisions/DEC-046-override-flag-convention.md#2---force--the-operators-override-of-a-hard-reject-finding-or-a-hard-precondition)).
- **Authorisation:** a person's decision that an [issue](#term-issue--issue) may make a move they hold. A bypass is how a person authorises a move that is refused unless a person overrides it ([DEC-006](../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md) and [DEC-014](../../../.pkit/capabilities/project-management/decisions/DEC-014-validation-severity-model.md)).

## TERM-cascade — cascade

Explained in [VIEW-the-issue-lifecycle](domain-model/030-the-issue-lifecycle.md#cascade).

**Example:** `start-work 1712` moves #1712 to In Progress. The cascade brings the [EPIC](#term-epic--epic) #1643 from Backlog to In Progress too, and [journals](#term-journal--journal) the step with the reason `forward cascade from #1712: backlog → in-progress`.

**Distinctions:**

- **A move asked for directly:** a move of the [issue](#term-issue--issue) named, which its [authorisation](#term-authorisation--authorisation) governs. A move of the cascade asks for none, since the person gave it on the issue below ([DEC-006](../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)).
- **Downward cascade:** a parent's move changing its children. The [issue lifecycle](#term-issue-lifecycle--issue-lifecycle) never makes one (DEC-006).
- **Closing a parent:** the cascade never closes one. It makes the parent eligible to close, and a person authorises the close (DEC-006 and [DEC-034](../../../.pkit/capabilities/project-management/decisions/DEC-034-cascade-slot-binding.md)).

## TERM-check-at-the-landing — check at the landing

**Example:** a [project](../core/glossary.md#term-project--project) fills the point `pkit::work-tracking:landing-checks` with an entry of its own, `project.licence-headers` ([DEC-089 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-089-landing-checks-slot.md#1-the-slot)). Its script checks that each new file opens with the licence's header. #1712's [change](../core/glossary.md#term-change--change) adds a file without one. `land-work 1712` runs the script on the [base](../core/glossary.md#term-base--base)'s tip and the [head](../core/glossary.md#term-head--head), and warns of that file above its `ready:` line (DEC-089 points [3](../../../.pkit/capabilities/project-management/decisions/DEC-089-landing-checks-slot.md#3-how-the-landing-command-runs-it) and [4](../../../.pkit/capabilities/project-management/decisions/DEC-089-landing-checks-slot.md#4-what-the-warning-shows)).

**Distinctions:**

- **Change check:** the core's check that asks for what a change owes its documents. A check at the landing is neither the [change check](../core/glossary.md#term-change-check--change-check) nor that check run on the merge as it would land (DEC-089 point 1).
- **Merge gate:** the conditions a [pull request](../core/glossary.md#term-pull-request--pull-request) must meet before project-management lands it. No check at the landing is among the [merge gate](#term-merge-gate--merge-gate)'s conditions, since what it finds only slows the merge ([DEC-089 point 7](../../../.pkit/capabilities/project-management/decisions/DEC-089-landing-checks-slot.md#7-how-it-slows-the-merge)).

## TERM-checkbox — checkbox

Explained in [VIEW-issues-and-their-hierarchy](domain-model/010-issues-and-their-hierarchy.md#checkbox).

**Example:** #1712's acceptance criteria are eight checkboxes, such as one that `pkit analysis check-numbers` passes. A checkbox that names an [issue](#term-issue--issue), such as `- [ ] #99`, is ticked by GitHub when that issue closes.

**Distinctions:**

- **Sub-task:** a checkbox of a [Task](#term-task--task)'s body that names a piece of work. It holds up the close as any checkbox does ([DEC-004](../../../.pkit/capabilities/project-management/decisions/DEC-004-six-level-hierarchy.md) and [DEC-007](../../../.pkit/capabilities/project-management/decisions/DEC-007-checkbox-validation.md)).
- **Acceptance criteria:** the section of a [Feature](#term-feature--feature)'s or a Task's body that holds its checkboxes. An [EPIC](#term-epic--epic) holds its own under *Success criteria* ([DEC-010](../../../.pkit/capabilities/project-management/decisions/DEC-010-issue-body-minimum-structure.md)).

## TERM-checks-of-waits — checks of waits

**Example:** #1712 is in Backlog and declares no waits. With no `waits_checks` key on the [default branch](../core/glossary.md#term-default-branch--default-branch), the checks of waits are off, and `start-work` starts #1712. Once a [change](../core/glossary.md#term-change--change) a person authorises sets `waits_checks: true` there, the checks are on. `start-work` then refuses #1712 until it declares its waits, or that it has none, or `--bypass-waits` gives a reason (DEC-085 points [6](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#6-a-task-declares-its-waits-or-that-it-waits-for-nothing), [8](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#8-the-lifecycles-gates-read-the-waits) and [11](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#11-a-project-turns-the-checks-on-with-a-key)).

**Distinctions:**

- **Wait:** the recorded relation the checks read. The [capability](../core/glossary.md#term-capability--capability) records and reports a [wait](#term-wait--wait) with the checks off too, yet then it holds no [Task](#term-task--task) back (DEC-085 point 11).
- **A writer's refusal of a wait:** the refusal of a wait the capability would write, such as one that closes a [loop of waits](#term-loop-of-waits--loop-of-waits). It applies with the key off too, since it refuses a wait, never a Task (DEC-085 points [4](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#4-a-wait-is-checked-when-it-is-written) and 11).
- **Merge gate:** the conditions a [pull request](../core/glossary.md#term-pull-request--pull-request) must meet before project-management lands it. With the checks of waits on, the [merge gate](#term-merge-gate--merge-gate) refuses a change whose Task's own waits are open, among its other conditions. With them off, it reads no wait (DEC-085 point 8).

## TERM-classification-axis — classification axis

Explained in [VIEW-classification-of-issues](domain-model/020-classification-of-issues.md#classification-axis).

**Example:** #1712 takes one value on each of the three axes: `type:docs`, `priority:Medium` and `workstream:docs`.

**Distinctions:**

- **Type of an issue:** [EPIC](#term-epic--epic), [Feature](#term-feature--feature), [Umbrella](#term-umbrella--umbrella) or [Task](#term-task--task), which places the [issue](#term-issue--issue) in the hierarchy. The `type` axis gives its [kind of work](#term-kind-of-work--kind-of-work) instead, such as `bug` or `docs` ([DEC-004](../../../.pkit/capabilities/project-management/decisions/DEC-004-six-level-hierarchy.md) and [DEC-012](../../../.pkit/capabilities/project-management/decisions/DEC-012-classification-axes.md)).
- **Label:** GitHub's tag on an issue. With no [substrate map](#term-substrate-map--substrate-map), it always carries the `type` axis, and carries the other two where no board field does (DEC-012 and [DEC-036 point 2](../../../.pkit/capabilities/project-management/decisions/DEC-036-substrate-pluggable-adoption.md#2-activation-is-emergent-not-a-global-mode-flag)).

## TERM-clone — clone

Explained in [VIEW-parallel-work](domain-model/060-parallel-work.md#clone).

**Example:** a person keeps two clones of a [project](../core/glossary.md#term-project--project) on one laptop. One clone takes the [seat](#term-seat--seat) `api-worker` and generates its key. The other takes no seat, so it marks no [issue](#term-issue--issue).

**Distinctions:**

- **Instance:** a clone with a number, typed into it or taken from its seat. A clone with no number is no [instance](#term-instance--instance) ([DEC-035 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#1-activation-is-per-clone-and-opt-in)).
- **Session:** one run of an AI agent in a clone. A session ends or dies, and the clone keeps its number, its key and its seat.
- **Linked worktree:** a further working tree of a clone. A linked worktree that keeps no identity of its own shares its clone's number, key and seat. One that keeps its own reads that one alone (DEC-035 point 1 and [DEC-059 point 6](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology)).
- **Git's clone:** the same working copy, by git's name for it. The term adds what the [system](../core/glossary.md#term-system--system) keeps in the copy: a number, a key and a seat.

## TERM-clone-key — clone key

Explained in [VIEW-parallel-work](domain-model/060-parallel-work.md#clone-key).

**Example:** the [clone](#term-clone--clone) that takes the [seat](#term-seat--seat) `api-worker` generates its clone key. The seat's [state issue](#term-state-issue--state-issue) names that clone key, and the clone's commands read it there before they write.

**Distinctions:**

- **Clone:** the working copy itself. The clone key is one thing a clone keeps, beside its number and its seat ([DEC-058 point 5](../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#5-a-claim-on-a-state-issue-takes-the-shape-of-a-claim-on-a-task)).
- **A seat's number:** the number a clone takes with a seat, which passes to the next clone that holds that seat. A clone key stays with its clone (DEC-059 points [6](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology) and [9](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#9-a-tasks-claim-is-released-renewed-lapses-and-is-checked-again)).
- **A state issue's key:** the name of the data a state issue holds, such as a seat's name. A clone key names a clone, and no data ([DEC-058 point 2](../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#2-a-state-issue-holds-one-piece-of-state-named-by-its-key)).

## TERM-close-trigger — close trigger

Explained in [VIEW-issues-and-their-hierarchy](domain-model/010-issues-and-their-hierarchy.md#close-trigger).

**Example:** `Close trigger: date-based` opens the description of a [Milestone](#term-milestone--milestone) of project-kit's category `housekeeping`. The Milestone closes at its due date, and its open issues roll forward to the next.

**Distinctions:**

- **Due date:** the date GitHub keeps on the Milestone. It ends the Milestone only where the close trigger is `date-based` or `either` ([DEC-016](../../../.pkit/capabilities/project-management/decisions/DEC-016-time-bound-containers.md)).
- **The cascade's close of a parent:** the close of an [issue](#term-issue--issue) whose children are all done. A Milestone is no issue, and closes by its own trigger (DEC-016).

## TERM-completed-close — completed close

**Example:** #1712 is an audit, with nothing to merge. Once its [checkboxes](#term-checkbox--checkbox) are ticked, `pkit pm close-issue 1712 --mode=completed --result "#1801"` ends it, and its close comment names #1801 as where the result lives.

**Distinctions:**

- **Won't-do close:** the end of dropped work. A completed close ends finished work, so it brings each [issue](#term-issue--issue) above that is behind up to In Progress ([DEC-006](../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)).
- **A close through a merge:** a [Task](#term-task--task) whose [pull request](../core/glossary.md#term-pull-request--pull-request) merges closes through that merge, and takes no completed close (DEC-006).
- **Close trigger:** the line on a [Milestone](#term-milestone--milestone) that says when the Milestone closes. A completed close ends a Task, and no Milestone takes one ([DEC-016](../../../.pkit/capabilities/project-management/decisions/DEC-016-time-bound-containers.md)).

## TERM-contest — contest

**Example:** the code-reviewer's [verdict](#term-verdict--verdict) on #1712's [pull request](../core/glossary.md#term-pull-request--pull-request) holds `[block] (judged: a function does one job)`. The builder holds that the CSV export is part of printing reports. `pkit pm contest-block 1712` posts a contest of that [judged block](#term-judged-block--judged-block), with this reason ([DEC-091 point 2](../../../.pkit/capabilities/project-management/decisions/DEC-091-judged-blocks.md#2-a-fix-round-carries-it-and-the-builder-may-contest-it)).

**Distinctions:**

- **Fixing the finding:** what the builder does with every other `[block]` [finding](../core/glossary.md#term-finding--finding), and with a judged block a [ruling](#term-ruling--ruling) upheld. Neither may be contested (DEC-091 point 2).
- **Bypass:** an override of a [reviewer](../core/glossary.md#term-reviewer--reviewer)'s verdict, made with a person's reason. A contest overrides nothing and holds the merge until the person rules on the contest ([DEC-091 point 3](../../../.pkit/capabilities/project-management/decisions/DEC-091-judged-blocks.md#3-the-person-rules)).

## TERM-deferred-build — deferred build

**Example:** the record `PRJ-104` names its point 4 a deferred build, a cache for the read path built once measurements show the same reads repeating. From before `PRJ-104` is accepted, an open [issue](#term-issue--issue)'s [build claim](#term-build-claim--build-claim) names the point (COR-076 points [2](../../../.pkit/decisions/core/COR-076-deferred-builds-named.md#2-a-deferred-build-is-a-point-of-its-own-named-in-the-front-matter-with-its-start) and [4](../../../.pkit/decisions/core/COR-076-deferred-builds-named.md#4-an-open-issue-claims-each-deferred-build-and-the-record-names-none)).

**Distinctions:**

- **Work ordered after other work:** a part a record means to be built now, once another [change](../core/glossary.md#term-change--change) lands. No condition outside the planned work starts it, so it is no deferred build ([COR-076 point 1](../../../.pkit/decisions/core/COR-076-deferred-builds-named.md#1-a-deferred-build-is-a-change-the-record-commits-to-make-once-a-condition-outside-the-planned-work-holds)).
- **A question left open:** what a record leaves undecided commits to nothing. It owes no build claim (COR-076 point 1).
- **Built:** a deferred build counts as built only once an [artefact](../core/glossary.md#term-artefact--artefact) marks its point as carried out. A closed issue, or an [anchor](../core/glossary.md#term-anchor--anchor) on the point, shows nothing built ([COR-076 point 5](../../../.pkit/decisions/core/COR-076-deferred-builds-named.md#5-a-deferred-build-is-built-only-once-an-artefact-marks-its-point)).
- **Build claim:** the line by which an open issue says that its work carries a deferred build out. The record names no issue (COR-076 point 4).

## TERM-directing-seat — directing seat

**Example:** the [seat](#term-seat--seat) `api-worker` names `planner` as its directing seat. A message from the [recorded session](#term-recorded-session--recorded-session) of `planner` may then name the [ready Task](#term-ready-task--ready-task) that the worker agent of `api-worker` takes next.

**Distinctions:**

- **Organizer seat:** the one seat whose [clone](#term-clone--clone) may release other seats by force. A directing seat holds no such privilege, and directs only the worker agents whose seats name it ([DEC-081 point 3](../../../.pkit/capabilities/project-management/decisions/DEC-081-delegation-between-seats.md#3-the-topology-names-the-seat-that-directs-each-worker)).
- **Planning agent's seat:** a directing seat only of the worker agents whose seats name it. It names no directing seat itself, since a person directs its agent, so directing has one level (DEC-081 point 3).

## TERM-epic — EPIC

Explained in [VIEW-issues-and-their-hierarchy](domain-model/010-issues-and-their-hierarchy.md#epic).

**Example:** #1643 is an EPIC, and #1890 is filed under it, since its body opens `EPIC: #1643`.

**Distinctions:**

- **Milestone:** a container of issues that GitHub keeps apart from them. An EPIC sits directly under one, and never deeper ([DEC-004](../../../.pkit/capabilities/project-management/decisions/DEC-004-six-level-hierarchy.md)).
- **Feature:** an [issue](#term-issue--issue) that claims one coherent piece of functionality, with [checkboxes](#term-checkbox--checkbox) that verify it. It sits under an EPIC or an [Umbrella](#term-umbrella--umbrella), or straight under a [Milestone](#term-milestone--milestone) where the [project](../core/glossary.md#term-project--project) skips the EPIC (DEC-004).
- **Umbrella:** an issue that groups related work by a theme, and claims nothing (DEC-004).

## TERM-feature — Feature

Explained in [VIEW-issues-and-their-hierarchy](domain-model/010-issues-and-their-hierarchy.md#feature).

**Example:** a Feature claims that a [project](../core/glossary.md#term-project--project) can rename a [workstream](#term-workstream--workstream). Three Tasks under the Feature deliver the command, its tests and its documentation. The Feature's [checkboxes](#term-checkbox--checkbox) say how the claim is verified.

**Distinctions:**

- **Umbrella:** an [issue](#term-issue--issue) that groups related work by a theme, and claims nothing. It may hold Features, and a Feature never holds an [Umbrella](#term-umbrella--umbrella) ([DEC-004](../../../.pkit/capabilities/project-management/decisions/DEC-004-six-level-hierarchy.md) and [DEC-005](../../../.pkit/capabilities/project-management/decisions/DEC-005-linking-and-containment.md)).
- **EPIC:** an issue that states an outcome spanning several quarters. A Feature sits under one or under an Umbrella, or straight under a [Milestone](#term-milestone--milestone) where the project skips the [EPIC](#term-epic--epic) (DEC-004).
- **Capability:** the core's word for a [component](../core/glossary.md#term-component--component) a project chooses to [install](../core/glossary.md#term-install--install). project-management's records say that a Feature claims "a [capability](../core/glossary.md#term-capability--capability)", meaning a piece of functionality in any component (DEC-004).

## TERM-fixer — fixer

Explained in [VIEW-reviews-and-the-merge](domain-model/040-reviews-and-the-merge.md#fixer).

**Example:** software-analysis declares `analysis-resolver` the fixer of its use cases, and the [project](../core/glossary.md#term-project--project) grants it. After #1712's [pull request](../core/glossary.md#term-pull-request--pull-request) merges, `pkit pm fix-drift` starts `analysis-resolver` on [UC-084](use-case-model/use-cases/040-work-in-parallel/UC-084-take-next-task.md), which the merge left out of date.

**Distinctions:**

- **Reviewer:** reports on a [change](../core/glossary.md#term-change--change) before it merges. A fixer works after a merge, on what the [default branch](../core/glossary.md#term-default-branch--default-branch) left out of date.
- **Answer:** the statement that settles an [artefact](../core/glossary.md#term-artefact--artefact). A fixer only proposes one, which waits until a person, or the delegate they named, decides it ([DEC-056 point 6](../../../.pkit/capabilities/project-management/decisions/DEC-056-drift-fixers.md#6-the-proposals-wait-for-a-decision)).
- **An agent a person starts:** a person may start any agent by hand, in a session of their own. Only a granted fixer starts through the command ([DEC-056 point 3](../../../.pkit/capabilities/project-management/decisions/DEC-056-drift-fixers.md#3-a-command-starts-the-granted-fixers)).

## TERM-foundation — foundation

Explained in [VIEW-batch-planning](domain-model/050-batch-planning.md#foundation).

**Example:** the slices of a new product would each choose a web framework, and they bring its first web pages. So a first [batch plan](#term-batch-plan--batch-plan) files an [EPIC](#term-epic--epic) and a [Feature](#term-feature--feature), #1900, whose body lists that choice. One [Task](#term-task--task) under #1900 records it, the next declares which files are web pages, and the last builds one thin slice end to end. Once #1900 closes, a second batch plan files the slices.

**Distinctions:**

- **Feature:** an [issue](#term-issue--issue) that claims one coherent piece of functionality. A foundation is filed as one, and what it settles is the choices its body lists ([DEC-060 point 2](../../../.pkit/capabilities/project-management/decisions/DEC-060-foundation-before-slices.md#2-the-foundation-is-one-feature-built-one-task-at-a-time)).
- **A settled choice:** one an accepted record decides, or merged code shows a pattern for. Work whose shared choices are all settled plans no foundation ([DEC-060 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-060-foundation-before-slices.md#1-a-choice-that-tasks-would-share-and-nothing-settles-calls-for-a-foundation)). A choice the work replaces is not settled, where its Tasks would share the new one.
- **Design brief:** one record of the work's main choices, which only a person accepts. Where software-engineering is installed and a main choice is open, the design brief is the foundation's first Task. A foundation also holds what follows, the thin slice ([software-engineering's DEC-020 point 1](../../../.pkit/capabilities/software-engineering/decisions/DEC-020-design-brief.md#1-which-work-takes-a-brief)).

## TERM-hint-of-a-wait — hint of a wait

**Example:** #1712's body says "once #1698 lands", while #1698 is open and no [wait](#term-wait--wait) of #1712 names it. Filing #1712 warns of that hint of a wait, and the developer records the wait with `--waits-on 1698`, or rewords the text ([DEC-085 point 7](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#7-a-hint-of-a-wait-with-no-wait-is-flagged)).

**Distinctions:**

- **Wait:** the recorded relation itself. A hint of a wait is never counted as one, and holds no [Task](#term-task--task) back (DEC-085 points [5](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#5-the-prose-of-the--dependencies-section-explains) and 7).
- **A record the Task's own change carries:** a record whose file the Task's own branch changes. It is no hint of a wait, while a superseded record is a hint of a wait (DEC-085 point 7).
- **A decision id no record holds:** an id the body cites that no [decision record](../core/glossary.md#term-decision-record--decision-record) holds at all, which the check of the ids a body cites reports ([DEC-010](../../../.pkit/capabilities/project-management/decisions/DEC-010-issue-body-minimum-structure.md)). A hint of a wait cites a record that exists, though not as accepted on the branch the Task's [change](../core/glossary.md#term-change--change) merges into.

## TERM-idle-change — idle change

**Example:** #1698 was marked ready for review on 2026-11-02, when its [reviewer](../core/glossary.md#term-reviewer--reviewer) asked for changes, and has had no commit, review or [verdict](#term-verdict--verdict) since. No review of it is asked of a person, and no [pull request](../core/glossary.md#term-pull-request--pull-request) ahead of it clashes with it. So on 2026-11-10, with the default of seven days, #1698 is an idle change. `land-work 1712`, for a pull request behind it that clashes with it, turns #1698 back into a draft (DEC-092 points [1](../../../.pkit/capabilities/project-management/decisions/DEC-092-idle-changes-leave-line.md#1-an-idle-change) and [2](../../../.pkit/capabilities/project-management/decisions/DEC-092-idle-changes-leave-line.md#2-a-change-held-by-an-idle-change-sends-it-back-to-draft)).

**Distinctions:**

- **A held pull request:** one that a pull request ahead of it clashes with, where that one is no idle change itself. It waits because the line tells it to, and is no idle change however long it waits ([DEC-090 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-090-clashes-caught-before-review.md#1-each-open-change-has-a-place-in-line) and DEC-092 point 1).
- **A pull request that waits on a person:** one whose review is asked of a person, or whose verdict at its [head](../core/glossary.md#term-head--head) carries a [finding](../core/glossary.md#term-finding--finding) for a person. So is one whose verdicts the [merge gate](#term-merge-gate--merge-gate) requires all approve its head, which waits on the person who authorises the merge. None is an idle change, however long since its last commit (DEC-092 point 1).
- **A comment:** a commit, a review, a verdict or a mark as ready touches a pull request. Any other comment, such as an author's "still on it" or a bot's notice, does not. So a comment neither keeps a pull request from becoming an idle change nor hides one (DEC-092 point 1).
- **A draft:** a draft pull request is outside the line, so it is never an idle change. An idle change turned back into a draft keeps its commits, reviews and verdicts. Marked ready again, it takes a new place at the end of the line ([DEC-092 point 3](../../../.pkit/capabilities/project-management/decisions/DEC-092-idle-changes-leave-line.md#3-how-it-returns-and-what-it-keeps)).

## TERM-instance — instance

Explained in [VIEW-parallel-work](domain-model/060-parallel-work.md#instance).

**Example:** `set-instance 2` makes a [clone](#term-clone--clone) instance 2 of the instances of the clone's person. A session that starts in that clone after a crash works as instance 2 again.

**Distinctions:**

- **Session:** one run of an AI agent in a clone. A session ends or dies, and the instance's number stays, held by a file in the clone ([DEC-035 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#1-activation-is-per-clone-and-opt-in)).
- **A clone with no number:** a clone that never set a number. Such a clone marks nothing and is guarded by nothing, as before instances existed, with two exceptions. It cannot move back from In Progress an [issue](#term-issue--issue) an instance owns, since it cannot release the [owner](#term-owner--owner) (DEC-035 point 1). Under a credential that names no user's account, the clash guard reads the owner for every clone, this one among them ([DEC-076 point 4](../../../.pkit/capabilities/project-management/decisions/DEC-076-app-credentials.md#4-start-work-keeps-its-refusal-against-the-person-the-agent-works-for)).
- **A linked worktree:** a further working tree of a clone. A linked worktree that keeps no identity of its own reads and writes the clone's. So a session in it works as the clone's instance. One that keeps an identity of its own reads and writes that one alone (DEC-035 point 1 and [DEC-059 point 6](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology)).
- **Seat:** a place in a [topology](#term-topology--topology), taken by a clone. The clone's name and number are then the [seat](#term-seat--seat)'s, and never typed (DEC-059 point 6).

## TERM-integration-branch — integration branch

**Example:** a [Feature](#term-feature--feature)'s body names `integration/new-sync` on its first line, and so does the body of each [Task](#term-task--task) under it. Each Task's [change](../core/glossary.md#term-change--change) merges into `integration/new-sync`. Once the last of those Tasks closes, one change brings the branch into `main` and closes the Feature ([DEC-013](../../../.pkit/capabilities/project-management/decisions/DEC-013-branch-and-pr-conventions.md)).

**Distinctions:**

- **Default branch:** the branch a [project](../core/glossary.md#term-project--project)'s work lands on in the end. An integration branch merges into it once, with the change that closes the [issue](#term-issue--issue) that names it (DEC-013).
- **A Task's own branch:** the branch of one Task's work, `<type>/<N>-<slug>`. Once a project turns the [checks of waits](#term-checks-of-waits--checks-of-waits) on, a Task whose body names an integration branch merges its change only into it. A Task whose body names none merges into no integration branch ([DEC-085 point 8](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#8-the-lifecycles-gates-read-the-waits)).

## TERM-issue — issue

Explained in [VIEW-issues-and-their-hierarchy](domain-model/010-issues-and-their-hierarchy.md#issue).

**Example:** #1712 is an issue of the [Task](#term-task--task) type. Its title opens with `[Docs]`, and its labels are `type:docs`, `priority:Medium` and `workstream:docs`.

**Distinctions:**

- **Pull request:** a proposal to land one [change](../core/glossary.md#term-change--change), which closes the Task it names. It takes none of the four types ([DEC-005](../../../.pkit/capabilities/project-management/decisions/DEC-005-linking-and-containment.md)).
- **Milestone:** a container that GitHub keeps apart from issues. It holds issues, and is none itself ([DEC-004](../../../.pkit/capabilities/project-management/decisions/DEC-004-six-level-hierarchy.md)).
- **Report:** an issue an adopter files on the repository of the [distribution](../core/glossary.md#term-distribution--distribution) they use, through the core's command. It takes none of the four types, and a [project](../core/glossary.md#term-project--project) files Tasks of its own to fix one ([DEC-048](../../../.pkit/capabilities/project-management/decisions/DEC-048-from-report-auto-link.md)).

## TERM-issue-lifecycle — issue lifecycle

Explained in [VIEW-the-issue-lifecycle](domain-model/030-the-issue-lifecycle.md#issue-lifecycle).

**Example:** #1712 is in Backlog. `start-work 1712` moves it to In Progress, `review-work 1712` moves it to Review, and the merge of its [pull request](../core/glossary.md#term-pull-request--pull-request) moves it to Done.

**Distinctions:**

- **Process:** the core's word for any declared course of a subject through states. The issue lifecycle is the [process](../core/glossary.md#term-process--process) project-management defines for issues, which the core's engine checks ([DEC-033](../../../.pkit/capabilities/project-management/decisions/DEC-033-rebind-issue-lifecycle-onto-process-substrate.md)).
- **Review:** the state of a [Task](#term-task--task) whose pull request is open. A parent [issue](#term-issue--issue) never enters it, and goes from In Progress to Done by its own close ([DEC-006](../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)).
- **A board's Status column:** where a [project](../core/glossary.md#term-project--project)'s [substrate map](#term-substrate-map--substrate-map) binds the state to its Projects v2 board, the source of where an open issue stands ([DEC-062 point 5](../../../.pkit/capabilities/project-management/decisions/DEC-062-axes-chosen-in-the-map.md#5-where-the-map-puts-state-on-the-board-the-boards-status-is-the-source-of-an-open-issues-position)). Elsewhere it is a projection of the state, and the state the issue itself carries wins where the two disagree (DEC-006).

## TERM-journal — journal

Explained in [VIEW-the-issue-lifecycle](domain-model/030-the-issue-lifecycle.md#journal).

**Example:** in a [project](../core/glossary.md#term-project--project) that turns its journal on, `start-work 1712` appends the move of #1712 to In Progress. The [cascade](#term-cascade--cascade)'s move of the [EPIC](#term-epic--epic) #1643 follows it, with the reason `forward cascade from #1712: backlog → in-progress`.

**Distinctions:**

- **Audit comment:** a comment on GitHub that carries a reason, or the [versions](../core/glossary.md#term-version--version) of a write. Where the journal is kept, the journal is the canonical record, and the comments project it ([DEC-049 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-049-audit-journal-model.md#1-where-the-canonical-audit-trail-lives-follows-the-projects-journal-setting)).
- **The timeline:** GitHub's own record of each label added or removed. Where no journal is kept, the timeline is the canonical record (DEC-049 point 1).
- **A journal kept in one clone:** one the project does not commit. It records only the moves made from that [clone](#term-clone--clone), and goes with the clone (DEC-049 point 1).

## TERM-judged-block — judged block

**Example:** a [reviewer](../core/glossary.md#term-reviewer--reviewer) judges by a page whose blocking line reads "a function does one job". Its [verdict](#term-verdict--verdict) on #1712's [pull request](../core/glossary.md#term-pull-request--pull-request) holds `[block] (judged: a function does one job)`, naming the CSV export the [change](../core/glossary.md#term-change--change) adds as the function's third job ([DEC-091 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-091-judged-blocks.md#1-a-judged-block)).

**Distinctions:**

- **Any other `[block]` finding:** one not written in the judged block's form, `[block] (judged: <the line>)`. Only a judged block may be contested (DEC-091 point 1).
- **A `[person]` finding:** one that cites an accepted [rule](../core/glossary.md#term-rule--rule) of a rule set. A judged block judges a line of another document, such as a page of good practice, and never a rule (DEC-091 point 1).
- **An `[advisory]` finding on a blocking line:** one that names nothing on the diff it sees break the line (DEC-091 point 1).

## TERM-kind-of-software — kind of software

**Example:** a repair shop's product holds only a command-line tool, and #1712 adds its first web page. The web page is of another kind of software, so the session that schedules #1712 asks the developer whether to declare that kind first.

**Distinctions:**

- **Kind of work:** what an [issue](#term-issue--issue)'s work is, such as `docs` or `test`. A kind of software follows from the code, never from the issue.
- **Language:** what the code is written in, such as Python. A command-line tool and a library in one language are of two kinds of software ([software-engineering's DEC-013 point 1](../../../.pkit/capabilities/software-engineering/decisions/DEC-013-pages-by-kind-of-software.md#1-software-engineering-names-the-kinds-and-ships-a-page-for-each)).

## TERM-kind-of-work — kind of work

Explained in [VIEW-classification-of-issues](domain-model/020-classification-of-issues.md#kind-of-work).

**Example:** #1712's kind of work is `docs`, so its label is `type:docs` and its title opens with `[Docs]`. A testing [seat](#term-seat--seat)'s [scope](#term-scope--scope) names the kind of work `test`.

**Distinctions:**

- **Type of an issue:** [EPIC](#term-epic--epic), [Feature](#term-feature--feature), [Umbrella](#term-umbrella--umbrella) or [Task](#term-task--task), which places the [issue](#term-issue--issue) in the hierarchy. An EPIC, a Feature and an Umbrella always take the kind of work `feature` ([DEC-004](../../../.pkit/capabilities/project-management/decisions/DEC-004-six-level-hierarchy.md) and [DEC-012](../../../.pkit/capabilities/project-management/decisions/DEC-012-classification-axes.md)).
- **Workstream:** the long-lived area an issue belongs to, the value of another axis. A scope may name [workstreams](#term-workstream--workstream) and kinds of work alike ([DEC-059 point 7](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#7-work-reaches-agents-through-one-shared-pool)).
- **A discipline:** a sort of work, such as design, that no kind of work carries yet. No record decides how a Task carries one (DEC-059 point 7).

## TERM-lifecycle-hook — lifecycle hook

**Example:** a [project](../core/glossary.md#term-project--project)'s `hooks.yaml` lists a lifecycle hook of the kind `set-board-field` under `after_create_issue`. Once `create-issue` files the [issue](#term-issue--issue) #1712 and adds it to the board, the hook sets #1712's `Workstream` field to `Spyre`.

**Distinctions:**

- **Issue lifecycle:** the [process](../core/glossary.md#term-process--process) that takes an issue from Todo to Done. A lifecycle hook is no move of it. It runs after a command of project-management files, moves or closes an issue, or opens or merges a [pull request](../core/glossary.md#term-pull-request--pull-request) ([DEC-024](../../../.pkit/capabilities/project-management/decisions/DEC-024-lifecycle-hooks.md)).
- **Cascade:** the moves that bring the issues above a moved issue forward, which [project-management DEC-006](../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md) decides for every project. A lifecycle hook runs only where a project declares it (DEC-024).
- **Permission hook:** the core's word for an [adapter](../core/glossary.md#term-adapter--adapter)'s script that has its [harness](../core/glossary.md#term-harness--harness) ask the permission code before each tool call. It shares only the word.
- **GitHub Action:** a workflow GitHub runs by itself, later, when something happens in the repository, such as an issue opened. A lifecycle hook runs within the command, before the command ends (DEC-024).

## TERM-loop — loop

**Example:** the agent of the [seat](#term-seat--seat) `api-worker` runs the worker's loop. Each round first goes on with the seat's Tasks in flight, such as one whose review asks for changes. It then builds the next [ready Task](#term-ready-task--ready-task) in the seat's [clone](#term-clone--clone), and opens its [pull request](../core/glossary.md#term-pull-request--pull-request).

**Distinctions:**

- **One operation:** what a person asks of a session in the seat's clone, such as a look at something. Such a session takes up the seat, runs no loop and records nothing of itself ([DEC-081 point 4](../../../.pkit/capabilities/project-management/decisions/DEC-081-delegation-between-seats.md#4-each-seats-state-issue-records-the-session-that-runs-the-seats-loop)).
- **Round:** one pass through a loop, which ends where the next round begins (`work-loop.md`).

## TERM-loop-of-waits — loop of waits

**Example:** the [Task](#term-task--task) #1712 sits under the [Feature](#term-feature--feature) #1690, which waits on #1698. A [wait](#term-wait--wait) of #1698 on #1712 would close a loop of waits: #1698 would wait on #1712, and #1712 holds its parent's wait on #1698. So the [system](../core/glossary.md#term-system--system) refuses that wait, saying it `closes a loop of waits` and naming the chain. `check-waits` lists each loop of waits it finds, however it closed, under `loops` ([DEC-085 point 4](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#4-a-wait-is-checked-when-it-is-written)).

**Distinctions:**

- **Loop:** the series of rounds a [seat](#term-seat--seat)'s agent runs. It shares only the word.
- **A wait on an ancestor:** the system refuses it with a reason of its own. It is the shortest loop of waits, since a Task holds each wait of its ancestors. An [issue](#term-issue--issue) with children also counts as waiting on them, since it reaches Done only after they have (DEC-085 point 4).

## TERM-merge-gate — merge gate

Explained in [VIEW-reviews-and-the-merge](domain-model/040-reviews-and-the-merge.md#merge-gate).

**Example:** `done-work 1712` reads each [required reviewer](#term-required-reviewer--required-reviewer)'s latest [verdict](#term-verdict--verdict) on #1712's [pull request](../core/glossary.md#term-pull-request--pull-request), its checks and #1712's [checkboxes](#term-checkbox--checkbox). It merges only once each holds, at the [head](../core/glossary.md#term-head--head) it judged.

**Distinctions:**

- **Branch protection:** GitHub's own protection of a branch, which the hosting service holds. The merge gate is project-management's, and it runs before the merge is asked for ([DEC-003](../../../.pkit/capabilities/project-management/decisions/DEC-003-github-bound-substrate.md) and [DEC-028](../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md)).
- **A start held by waits:** once a [project](../core/glossary.md#term-project--project) turns the [checks of waits](#term-checks-of-waits--checks-of-waits) on, the merge gate also refuses a [change](../core/glossary.md#term-change--change) that rests on work not landed. A [wait](#term-wait--wait) holds a [Task](#term-task--task)'s start too, which the merge gate does not judge (DEC-085 points [8](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#8-the-lifecycles-gates-read-the-waits) and [9](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#9-a-change-that-rests-on-unfinished-work-waits-on-it)).
- **Authorisation to merge:** the person's go-ahead for the pull request at its head. A gate that passes gives no [authorisation](#term-authorisation--authorisation), and an authorisation passes no gate ([DEC-055 point 3](../../../.pkit/capabilities/project-management/decisions/DEC-055-pr-lists-answers.md#3-the-review-and-the-authorisation)).
- **Change check:** the core's comparison of a head with its [base](../core/glossary.md#term-base--base). The landing command runs it to derive a change's answers ([DEC-065 point 2](../../../.pkit/capabilities/project-management/decisions/DEC-065-answers-read-from-check.md#2-the-answers-are-derived-from-the-change-check)), and the merge gate judges none of them (DEC-055 point 3).

## TERM-messaging-address — messaging address

**Example:** the session that runs the [loop](#term-loop--loop) of the [seat](#term-seat--seat) `planner` reads its messaging address, which the [state issue](#term-state-issue--state-issue) of `planner` then records. A worker agent compares the reply address of each message from `planner` with that messaging address.

**Distinctions:**

- **Reply address:** what a message carries as the place to reply to, in the [harness](../core/glossary.md#term-harness--harness)'s own form. The [backbone](../core/glossary.md#term-backbone--backbone) brings it into the form of a messaging address before any comparison ([DEC-084 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-084-seat-session-address.md#1-the-state-issue-records-the-sessions-messaging-address-and-process)).
- **A session's name:** what the harness shows of a session, which whoever starts the session may give. A messaging address belongs to one running session, while two sessions may share a name ([DEC-084](../../../.pkit/capabilities/project-management/decisions/DEC-084-seat-session-address.md)).

## TERM-milestone — Milestone

Explained in [VIEW-issues-and-their-hierarchy](domain-model/010-issues-and-their-hierarchy.md#milestone).

**Example:** project-kit's Milestones of the category `housekeeping` close at their due date, and roll their open issues forward to the next. Those of the category `milestone` close once every [EPIC](#term-epic--epic) under them closes.

**Distinctions:**

- **EPIC:** an [issue](#term-issue--issue) that states one outcome. It sits directly under a Milestone, which may hold several ([DEC-004](../../../.pkit/capabilities/project-management/decisions/DEC-004-six-level-hierarchy.md) and [DEC-016](../../../.pkit/capabilities/project-management/decisions/DEC-016-time-bound-containers.md)).
- **Workstream:** a long-lived area that classifies issues and never holds them. A theme that never closes is a [workstream](#term-workstream--workstream), never a Milestone (DEC-016).
- **Iteration:** an optional field of a Projects v2 board for a shorter window, which nothing requires (DEC-016).

## TERM-milestone-category — Milestone category

Explained in [VIEW-issues-and-their-hierarchy](domain-model/010-issues-and-their-hierarchy.md#milestone-category).

**Example:** project-kit declares two categories: `milestone`, an outcome bundle titled `Milestone {n}: {name}`, and `housekeeping`, a rolling period titled `Housekeeping {n}: {name}`.

**Distinctions:**

- **Close trigger:** the line on one [Milestone](#term-milestone--milestone) that says when it closes. The category gives a default, and the Milestone's own line overrides it ([DEC-016](../../../.pkit/capabilities/project-management/decisions/DEC-016-time-bound-containers.md)).
- **Workstream:** a long-lived area that classifies issues. A category classifies Milestones, by their titles (DEC-016).

## TERM-organizer-seat — organizer seat

Explained in [VIEW-parallel-work](domain-model/060-parallel-work.md#organizer-seat).

**Example:** the [topology](#term-topology--topology) marks the [seat](#term-seat--seat) `planner` as its organizer seat. The [clone](#term-clone--clone) of the seat `api-worker` is gone for good, so the clone of `planner` releases `api-worker` by force, with a reason.

**Distinctions:**

- **Seat:** any place in a topology. An organizer seat is a seat with one privilege more ([DEC-059 point 2](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#2-a-seat-has-a-name-a-role-an-agent-and-an-optional-scope)).
- **A person's release by force:** a person in any clone may release a seat by force too, whichever seat that clone holds ([DEC-059 point 5](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#5-in-the-first-mode-a-seat-stays-taken-until-it-is-released)).

## TERM-owner — owner

Explained in [VIEW-parallel-work](domain-model/060-parallel-work.md#owner).

**Example:** [instance](#term-instance--instance) 2 starts #1712 and becomes the owner of #1712. When instance 1 then tries to start #1712, instance 1 is refused, unless a person sets the refusal aside with a reason ([DEC-035 point 6](../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#6-the-clash-guard-catches-and-resolves-it-does-not-lock)).

**Distinctions:**

- **Assignee:** the GitHub account an [issue](#term-issue--issue) is assigned to. One person's instances all share the assignee, so the owner pairs the assignee with one instance ([DEC-035 point 2](../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#2-ownership-is-carried-by-a-marker-paired-with-the-assignee)).
- **A lock:** a hold that no one else can take at the same moment. GitHub offers no lock, so two instances may both take one issue at once. The higher-numbered instance then gives the issue up (DEC-035 point 6).
- **A file's owner:** the [methodology](../core/glossary.md#term-methodology--methodology) or the [project](../core/glossary.md#term-project--project), under the core's [rule](../core/glossary.md#term-rule--rule) that every file has one owner. A file's owner has nothing to do with an issue.
- **A seat's holder:** the [clone](#term-clone--clone) that holds a [seat](#term-seat--seat). The seat's [state issue](#term-state-issue--state-issue) shows which clone that is. An owner holds an issue of work, and a holder holds a seat ([DEC-058 point 5](../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#5-a-claim-on-a-state-issue-takes-the-shape-of-a-claim-on-a-task)).

## TERM-ownership — ownership

Explained in [VIEW-parallel-work](domain-model/060-parallel-work.md#ownership).

**Example:** `start-work 1712`, run in the [clone](#term-clone--clone) that holds the [seat](#term-seat--seat) `api-worker`, writes an ownership of #1712. It names `api-worker`, the seat's number and the clone's key. Once the seat is released, the ownership no longer counts.

**Distinctions:**

- **Owner:** the [instance](#term-instance--instance) an [issue](#term-issue--issue) belongs to. An ownership makes that instance the [owner](#term-owner--owner), and may lapse or stop counting while the instance goes on ([DEC-035 point 2](../../../.pkit/capabilities/project-management/decisions/DEC-035-instance-ownership.md#2-ownership-is-carried-by-a-marker-paired-with-the-assignee) and [DEC-059 point 9](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#9-a-tasks-claim-is-released-renewed-lapses-and-is-checked-again)).
- **A seat's holder:** the clone that holds a seat, which the seat's [state issue](#term-state-issue--state-issue) shows. An ownership marks an issue of work instead ([DEC-058 point 5](../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#5-a-claim-on-a-state-issue-takes-the-shape-of-a-claim-on-a-task)).
- **Claim:** the code's word for an ownership. The analysis writes *ownership* for the same thing.

## TERM-pace — pace

**Example:** the [project](../core/glossary.md#term-project--project)'s configuration gives a pace of 4. The [seat](#term-seat--seat) `planner`, which directs the seat `api-worker`, sets the pace of `api-worker` to 2. The [clone](#term-clone--clone) that holds `api-worker` then has at most two [run slots](#term-run-slot--run-slot) held at once, whichever of its sessions holds them.

**Distinctions:**

- **Ceiling:** the pace the project's committed configuration gives, which no seat's own pace passes (DEC-082 points [1](../../../.pkit/capabilities/project-management/decisions/DEC-082-pace-of-subagents.md#1-one-committed-setting-gives-the-ceiling-and-4-where-it-is-absent) and [6](../../../.pkit/capabilities/project-management/decisions/DEC-082-pace-of-subagents.md#6-a-workers-directing-seat-may-set-its-pace-and-a-person-may-set-any-seats)). A clone that holds no seat has the ceiling as its pace ([DEC-082 point 8](../../../.pkit/capabilities/project-management/decisions/DEC-082-pace-of-subagents.md#8-a-clone-that-holds-no-seat-runs-at-the-ceiling-or-a-session-lower-on-the-persons-word)).
- **Agents at work at once:** a count that may pass the pace, since a lead's helper agent hands its run slot to an agent it starts. At a pace of N, up to twice N agents may be at work ([DEC-082 point 2](../../../.pkit/capabilities/project-management/decisions/DEC-082-pace-of-subagents.md#2-every-subagent-takes-a-slot-whatever-starts-it)).

## TERM-parent-reference — parent reference

Explained in [VIEW-issues-and-their-hierarchy](domain-model/010-issues-and-their-hierarchy.md#parent-reference).

**Example:** #1712's body opens with `EPIC: #1643`, its parent reference. A [Task](#term-task--task) straight under a [Milestone](#term-milestone--milestone) opens with `Milestone: [#7](../milestone/7)` instead.

**Distinctions:**

- **Sub-issue link:** GitHub's own field that holds an [issue](#term-issue--issue)'s parent. Where the two disagree, the sub-issue link wins, and the first line is rewritten to match it ([DEC-005](../../../.pkit/capabilities/project-management/decisions/DEC-005-linking-and-containment.md)).
- **A reference in a section of the body,** such as "blocked by #12". It relates two issues in text, and makes neither the parent of the other (DEC-005).

## TERM-pool — pool

Explained in [VIEW-parallel-work](domain-model/060-parallel-work.md#pool).

**Example:** the [topology](#term-topology--topology) declares the pools `alpha` and `bravo`. The [Milestone](#term-milestone--milestone) `Sprint 7: auth` carries the line `Pool: alpha`, so only the [seats](#term-seat--seat) that serve `alpha` take its Tasks of their own choosing ([DEC-061 point 2](../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#2-a-milestone-joins-a-pool-by-a-line-in-its-description)).

**Distinctions:**

- **Scope:** what narrows one seat's own work, and reserves nothing for that seat. A pool reserves its work for the seats that serve the pool, and a seat's [scope](#term-scope--scope) narrows what its pools hold ([DEC-061 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#1-the-topology-declares-pools-and-each-seat-that-builds-names-those-it-serves)).
- **The shared pool:** the [ready Tasks](#term-ready-task--ready-task) that every seat shares where the topology declares no pool ([DEC-059 point 7](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#7-work-reaches-agents-through-one-shared-pool)). Where the topology declares pools, each seat that builds takes from its own pools instead.
- **Milestone:** the container whose work joins a pool. A Milestone joins a pool by its `Pool:` line, and a pool holds the work of its open Milestones (DEC-061 point 2).
- **Workstream:** a long-lived area that classifies issues. A pool says which seats take a Milestone's work, and changes as a person marks new Milestones.

## TERM-ready-task — ready Task

Explained in [VIEW-parallel-work](domain-model/060-parallel-work.md#ready-task).

**Example:** #1712 is in Backlog with no [owner](#term-owner--owner), and its `## Dependencies` section names only #1700, which is closed. So #1712 is a ready Task, and `pkit pm next-task` may start it. Once the [project](../core/glossary.md#term-project--project) turns the [checks of waits](#term-checks-of-waits--checks-of-waits) on, `next-task` reads #1712's waits instead. #1712 then stays ready only while none is open and it declares them ([DEC-085 point 11](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#11-a-project-turns-the-checks-on-with-a-key)).

**Distinctions:**

- **A Task in Backlog:** scheduled, yet not ready while an [instance](#term-instance--instance) owns it or what it comes after holds it back. With the checks of waits off, that is an open [issue](#term-issue--issue) its dependencies name. With them on, it is an open [wait](#term-wait--wait) of its own or of an ancestor's, or waits not read in full or not declared. A [Task](#term-task--task) in Backlog that a worker's own instance owns comes first for that worker (`next-task.py`).
- **The shared pool:** the ready Tasks every [seat](#term-seat--seat) shares where the [topology](#term-topology--topology) declares no [pool](#term-pool--pool) ([DEC-059 point 7](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#7-work-reaches-agents-through-one-shared-pool)). Where it declares pools, a seat takes only the ready Tasks of its pools ([DEC-061 point 5](../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#5-a-seat-that-builds-chooses-its-work-only-from-its-pools)).

## TERM-recorded-session — recorded session

**Example:** the session that runs the [loop](#term-loop--loop) of the [seat](#term-seat--seat) `api-worker` takes the seat with `--loop`. The [state issue](#term-state-issue--state-issue) of `api-worker` then names that session as the seat's recorded session. The state issue records the session's name, machine and [messaging address](#term-messaging-address--messaging-address), and its operating-system <!-- pkit:not-the-term -->process.

**Distinctions:**

- **A session that runs no loop:** any other session in the seat's [clone](#term-clone--clone), such as one a person opens to look at something. It takes up the seat, records nothing of itself, and messages nobody as the seat ([DEC-081 point 4](../../../.pkit/capabilities/project-management/decisions/DEC-081-delegation-between-seats.md#4-each-seats-state-issue-records-the-session-that-runs-the-seats-loop)).
- **A loop run unrecorded:** a session may run the seat's loop while the state issue names another session that may still run. The new session records itself only on the person's word, and without that word runs the loop unrecorded ([DEC-084 point 3](../../../.pkit/capabilities/project-management/decisions/DEC-084-seat-session-address.md#3-a-loop-records-itself-without-asking-only-where-no-other-live-session-holds-the-record)).
- **The seat's holder:** the clone that holds the seat, which the state issue names too. The clone outlives every session in it, and the seat's release clears the recorded session (DEC-081 point 4).

## TERM-required-reviewer — required reviewer

Explained in [VIEW-reviews-and-the-merge](domain-model/040-reviews-and-the-merge.md#required-reviewer).

**Example:** software-engineering contributes `code-reviewer` under the condition `touches-code`. A [pull request](../core/glossary.md#term-pull-request--pull-request) that changes `x.py` needs an approving [verdict](#term-verdict--verdict) of `code-reviewer`, beside one of `pm-reviewer`, which project-kit's settings name.

**Distinctions:**

- **Reviewer:** the core's word for any agent or person who reports on a [change](../core/glossary.md#term-change--change). A required reviewer is one whose verdict project-management waits for ([DEC-032 point D1](../../../.pkit/capabilities/project-management/decisions/DEC-032-conditional-reviewer-requirements.md#d1--the-required-local-reviewer-set-resolves-from-the-prs-closing-issues)).
- **An opted-out reviewer:** a contributed one that the [project](../core/glossary.md#term-project--project) declines in its settings, with its reason. It is not required ([DEC-032 point D2](../../../.pkit/capabilities/project-management/decisions/DEC-032-conditional-reviewer-requirements.md#d2--capabilities-contribute-reviewer-requirements-pm-collects-them-by-walking-the-manifest)).

## TERM-ruling — ruling

**Example:** shown the [contest](#term-contest--contest) on #1712's [pull request](../core/glossary.md#term-pull-request--pull-request), the developer rules for the builder. At their word, `pkit pm rule-contest 1712 --for-builder` posts the ruling with their reason, and `land-work 1712` lets that [finding](../core/glossary.md#term-finding--finding) pass (DEC-091 points [3](../../../.pkit/capabilities/project-management/decisions/DEC-091-judged-blocks.md#3-the-person-rules) and [5](../../../.pkit/capabilities/project-management/decisions/DEC-091-judged-blocks.md#5-a-ruling-for-the-builder-lands-through-the-landing-command-alone)).

**Distinctions:**

- **Authorising the merge:** the person's word that a [change](../core/glossary.md#term-change--change) may merge. Given before the contest, or standing, it decides no contest. A ruling is the person's own word, given after they were shown the contest (DEC-091 point 3).
- **Verdict:** a [reviewer](../core/glossary.md#term-reviewer--reviewer)'s judgement of a change at its [head](../core/glossary.md#term-head--head). A ruling decides one contested finding and leaves the [verdict](#term-verdict--verdict) as it is: the finding keeps its `[block]` tag (DEC-091 point 3).

## TERM-run-slot — run slot

**Example:** a [clone](#term-clone--clone)'s [pace](#term-pace--pace) is 4. A review its agent starts has three [reviewers](../core/glossary.md#term-reviewer--reviewer) at work, so three of the clone's run slots are held and one is free. The run slot of each reviewer is free again once that reviewer ends.

**Distinctions:**

- **Data point:** an interface that takes input from files and [capabilities](../core/glossary.md#term-capability--capability). Its former name is *slot*, so the analysis never writes *slot* alone for a run slot.
- **Share:** the run slots a lead hands to one helper agent. The clone's register holds the share whole until the helper agent's entry ends ([DEC-082 point 2](../../../.pkit/capabilities/project-management/decisions/DEC-082-pace-of-subagents.md#2-every-subagent-takes-a-slot-whatever-starts-it)).
- **A person's own run:** a command a person runs at a terminal. The agents it starts hold no run slot ([DEC-082 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-082-pace-of-subagents.md#1-one-committed-setting-gives-the-ceiling-and-4-where-it-is-absent)).
- **A Task that waits:** a [Task](#term-task--task) that waits on a person, on its review's [verdicts](#term-verdict--verdict) or on the checks of what was pushed. It holds no run slot (DEC-082 point 2).

## TERM-scope — scope

Explained in [VIEW-parallel-work](domain-model/060-parallel-work.md#scope).

**Example:** a worker agent whose [seat](#term-seat--seat)'s scope is the [workstream](#term-workstream--workstream) `api` takes Tasks from `api`. A worker agent whose seat has no scope takes from all the [project](../core/glossary.md#term-project--project)'s [ready Tasks](#term-ready-task--ready-task). Where the [topology](#term-topology--topology) declares [pools](#term-pool--pool), such an agent takes from all the ready Tasks of its seat's pools. A testing seat's scope names the [kind of work](#term-kind-of-work--kind-of-work) `test` ([DEC-059 point 7](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#7-work-reaches-agents-through-one-shared-pool) and [DEC-061 point 5](../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#5-a-seat-that-builds-chooses-its-work-only-from-its-pools)).

**Distinctions:**

- **Workstream:** a long-lived area that classifies issues. A scope may name workstreams, and never changes them ([DEC-045 point 3](../../../.pkit/capabilities/project-management/decisions/DEC-045-named-per-user-instances.md#3-instances-reference-workstreams-1many-they-never-rebind-the-taxonomy)).
- **Pool:** a set of open [Milestones](#term-milestone--milestone) whose work only the seats that serve the pool take. A pool reserves its work for those seats, and a scope narrows what its seat's pools hold ([DEC-061 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#1-the-topology-declares-pools-and-each-seat-that-builds-names-those-it-serves)).
- **Kind of work:** the value a [Task](#term-task--task) takes on the `type` [classification axis](#term-classification-axis--classification-axis), such as `test`. A scope may name kinds of work, and never changes them (DEC-059 point 7).
- **Instance:** the [clone](#term-clone--clone) an agent works in. The scope says which work the agent takes, and the [instance](#term-instance--instance)'s number says which clone the agent works in.
- **The scope of a set of rules:** what selects the [artefacts](../core/glossary.md#term-artefact--artefact) a [rule](../core/glossary.md#term-rule--rule) set's rules bind on ([COR-051](../../../.pkit/decisions/core/COR-051-rule-sets.md)). Such a scope is no part of a topology.
- **The scope of a grant:** where an entry of the permission model allows or denies a privilege ([COR-028](../../../.pkit/decisions/core/COR-028-permission-model-realization.md)). Such a scope is no part of a topology either.

## TERM-seat — seat

Explained in [VIEW-parallel-work](domain-model/060-parallel-work.md#seat).

**Example:** the seat `api-worker` says that its agent builds, and that this agent follows the project-manager agent's definition. A [clone](#term-clone--clone) that takes the seat works under the name `api-worker`, and the clone's agent builds Tasks.

**Distinctions:**

- **Instance:** a clone with a separate number. A clone takes a seat, and the clone's identity is then the seat's name ([DEC-059 point 6](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#6-a-clones-identity-is-its-seats-name-and-its-number-comes-from-the-topology)).
- **Actor:** the planning agent, a worker agent and a lead agent are actors of this analysis. A seat says which of these actors the agent of the clone holding the seat is.
- **DEC-045's named instance:** a clone with a name, listed in one person's file with the [workstreams](#term-workstream--workstream) the clone handles (DEC-045 points [1](../../../.pkit/capabilities/project-management/decisions/DEC-045-named-per-user-instances.md#1-instances-gain-a-human-readable-name) and [2](../../../.pkit/capabilities/project-management/decisions/DEC-045-named-per-user-instances.md#2-a-per-user-machine-local-topology-file--not-committed-not-team-shared)). The adopter writes seats in the [project](../core/glossary.md#term-project--project)'s committed configuration instead ([DEC-059 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#1-the-topology-is-committed-configuration-read-from-the-default-branch)).
- **Agent definition:** the file that defines an agent. A seat names the [agent definition](../core/glossary.md#term-agent-definition--agent-definition) its agent follows, the project-manager agent's by default.

## TERM-state-issue — state issue

Explained in [VIEW-parallel-work](domain-model/060-parallel-work.md#state-issue).

**Example:** the [seat](#term-seat--seat) `api-worker` has a state issue. A comment on the state issue records each [clone](#term-clone--clone) that takes or releases the seat. The state issue's description names the clone that holds the seat now.

**Distinctions:**

- **Issue:** an item of work, filed as one of four types. A state issue holds no work. A state issue takes none of the four types, and sits under no parent ([DEC-058 point 3](../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#3-it-sits-outside-the-work-hierarchy-and-the-lifecycle)).
- **The owner's comment log:** the comments on an [issue](#term-issue--issue) of work that record the issue's [owner](#term-owner--owner), with a summary in the issue's description (DEC-043 points [3](../../../.pkit/capabilities/project-management/decisions/DEC-043-ownership-substrate-selection.md#3-in-comment-mode-the-source-of-truth-is-a-per-instance-append-only-ownership-event-log) and [4](../../../.pkit/capabilities/project-management/decisions/DEC-043-ownership-substrate-selection.md#4-the-current-owner-is-mirrored-into-the-issue-description-as-a-derived-regenerable-view)). A state issue keeps its own data the same way.
- **Committed configuration:** what a person reviews before the configuration changes, such as the [topology](#term-topology--topology). A state issue holds what changes while agents work ([DEC-058 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-058-state-issues.md#1-what-a-person-reviews-is-configuration-and-what-changes-at-run-time-is-a-state-issue)).

## TERM-substrate-map — substrate map

Explained in [VIEW-classification-of-issues](domain-model/020-classification-of-issues.md#substrate-map).

**Example:** a [project](../core/glossary.md#term-project--project) whose tracker labels its priorities `P0` to `P2` writes a substrate map. The map remaps the `priority` axis onto those labels, and binds an [issue](#term-issue--issue)'s state to the project's board.

**Distinctions:**

- **The board flag:** says only that the project has a Projects v2 board, and carries no axis. An axis is on the board only where the substrate map puts it there ([DEC-062 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-062-axes-chosen-in-the-map.md#1-the-flag-says-only-that-a-board-exists)).
- **No substrate map:** every axis then reads project-management's own labels ([DEC-036 point 2](../../../.pkit/capabilities/project-management/decisions/DEC-036-substrate-pluggable-adoption.md#2-activation-is-emergent-not-a-global-mode-flag)).
- **An axis a map leaves out:** unsupported, so the checks that need it warn instead of refusing. The [system](../core/glossary.md#term-system--system) never falls back to writing a label for it (DEC-036 point 2).

## TERM-task — Task

Explained in [VIEW-issues-and-their-hierarchy](domain-model/010-issues-and-their-hierarchy.md#task).

**Example:** #1712 is a Task under the [EPIC](#term-epic--epic) #1643, and one [pull request](../core/glossary.md#term-pull-request--pull-request) delivers it.

**Distinctions:**

- **Sub-task:** a [checkbox](#term-checkbox--checkbox) in a Task's body, and no [issue](#term-issue--issue). Once it needs its own pull request, it becomes a Task under the parent of the Task that held it ([DEC-004](../../../.pkit/capabilities/project-management/decisions/DEC-004-six-level-hierarchy.md) and [DEC-010](../../../.pkit/capabilities/project-management/decisions/DEC-010-issue-body-minimum-structure.md)).
- **Feature:** an issue that claims a coherent piece of functionality, which several Tasks deliver (DEC-004).
- **Kind of work:** the value a Task takes on the `type` [classification axis](#term-classification-axis--classification-axis), such as `bug` or `docs`. It sets the prefix of the Task's title, and a Task of any kind is still a Task ([DEC-012](../../../.pkit/capabilities/project-management/decisions/DEC-012-classification-axes.md)).

## TERM-topology — topology

Explained in [VIEW-parallel-work](domain-model/060-parallel-work.md#topology).

**Example:** one [project](../core/glossary.md#term-project--project)'s topology holds a planning agent's [seat](#term-seat--seat), and two worker agents' seats with no [scope](#term-scope--scope). Another project's topology holds three lead agents' seats, whose scopes are that project's [workstreams](#term-workstream--workstream) `api`, `web` and `docs`.

**Distinctions:**

- **DEC-045's topology file:** one person's file, kept on one machine and never committed, that lists the person's [instances](#term-instance--instance) and the workstreams each instance handles ([DEC-045 point 2](../../../.pkit/capabilities/project-management/decisions/DEC-045-named-per-user-instances.md#2-a-per-user-machine-local-topology-file--not-committed-not-team-shared)). [DEC-059 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#1-the-topology-is-committed-configuration-read-from-the-default-branch) overturns that file: a topology is the project's committed configuration.
- **Seat:** one place in a topology, held by at most one [clone](#term-clone--clone) at a time. The topology says nothing of who holds a seat now. The seat's [state issue](#term-state-issue--state-issue) shows the holder.
- **Instance:** one clone of the project. The clone takes a seat of the topology by the seat's name, or the first free seat ([DEC-059 point 4](../../../.pkit/capabilities/project-management/decisions/DEC-059-topology-of-seats.md#4-a-clone-takes-a-seat-by-its-name-or-the-first-free-seat)).
- **Batch plan:** the outline of the issues for one intent. A topology says who works, and a [batch plan](#term-batch-plan--batch-plan) says what is worked on.

## TERM-umbrella — Umbrella

Explained in [VIEW-issues-and-their-hierarchy](domain-model/010-issues-and-their-hierarchy.md#umbrella).

**Example:** an Umbrella groups the work that tidies the CLI's messages. Its body needs only a `## Purpose` section, which says what holds that work together.

**Distinctions:**

- **Feature:** an [issue](#term-issue--issue) that claims functionality, with [checkboxes](#term-checkbox--checkbox) that verify it. An Umbrella may hold Features and other Umbrellas, and a [Feature](#term-feature--feature) holds neither ([DEC-004](../../../.pkit/capabilities/project-management/decisions/DEC-004-six-level-hierarchy.md) and [DEC-005](../../../.pkit/capabilities/project-management/decisions/DEC-005-linking-and-containment.md)).
- **Workstream:** a long-lived area that classifies issues across many outcomes, and holds none. An Umbrella holds its Tasks, and closes (DEC-004 and [DEC-018](../../../.pkit/capabilities/project-management/decisions/DEC-018-workstream-taxonomy-and-lifecycle.md)).

## TERM-use-case-entry — use-case entry

Explained in [VIEW-batch-planning](domain-model/050-batch-planning.md#use-case-entry).

**Example:** in project-kit, software-analysis fills the [data point](../core/glossary.md#term-data-point--data-point). One of its entries is `UC-060`, `active`, with the path of its file. Its title is "File a [Task](#term-task--task) under its parent, its title and body checked as it is filed".

**Distinctions:**

- **Use case:** another [component](../core/glossary.md#term-component--component)'s description of how the software fulfils one goal, with its steps. A use-case entry names one by its id and title, and holds none of its steps ([DEC-054 point 1](../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#1-the-point)).
- **A citation in an issue's body:** a line of the body's `## Use cases` section, such as `- UC-060 — File a Task under its parent, its title and body checked as it is filed`. It names an entry by its id, and [validation](../core/glossary.md#term-validation--validation) warns where the data point holds no such id ([DEC-054 point 4](../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#4-the-rule)).

## TERM-verdict — verdict

Explained in [VIEW-reviews-and-the-merge](domain-model/040-reviews-and-the-merge.md#verdict).

**Example:** `pm-reviewer` posts a comment on #1712's [pull request](../core/glossary.md#term-pull-request--pull-request) that opens with `Reviewer agent (local, pm-reviewer): APPROVED`. Its marker names the [head](../core/glossary.md#term-head--head) and the [base](../core/glossary.md#term-base--base) it reviewed.

**Distinctions:**

- **Native review:** GitHub's own review state, which `review-pr` posts beside the verdict for branch protection to read. project-management reads the verdict, never the native review ([DEC-028](../../../.pkit/capabilities/project-management/decisions/DEC-028-agent-as-approver-paths.md)).
- **Finding:** a statement inside a verdict, tagged `[block]`, `[person]` or `[advisory]`. A `[block]` [finding](../core/glossary.md#term-finding--finding) makes the verdict request changes, and only the first line counts at the gate (DEC-028).
- **A free comment:** one posted with `comment-pr`. That command refuses a body whose first line would read as a verdict ([DEC-047 point 5](../../../.pkit/capabilities/project-management/decisions/DEC-047-freeform-comment-verb.md#5-the-freeform-comment-may-not-impersonate-a-structured-one)).
- **A person's approval:** in the `human` review mode, a person's approving review counts in a verdict's place ([DEC-027](../../../.pkit/capabilities/project-management/decisions/DEC-027-review-modes.md)).

## TERM-wait — wait

**Example:** #1712 is not to start until #1698's work has landed, so #1712 has a wait on #1698. Under `waits: native` the wait is GitHub's "blocked by" link from #1712 to #1698. Under `waits: textual` it is the line `Blocked by: #1698` in #1712's `## Dependencies` section (DEC-085 points [1](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#1-a-wait-and-its-two-forms) and [2](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#2-the-project-selects-the-form-and-links-are-the-default)).

**Distinctions:**

- **Parent:** the [issue](#term-issue--issue) a [Task](#term-task--task) sits under. A parent is no wait: a Task may start while its parent is open. A wait of the parent's is the Task's too, and holds back its start (DEC-085 point 1).
- **Dependency:** an issue the prose of a Task's `## Dependencies` section names. The prose records no wait. Until the [project](../core/glossary.md#term-project--project) turns the [checks of waits](#term-checks-of-waits--checks-of-waits) on, readiness is still reckoned from the issues the section names (DEC-085 points [5](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#5-the-prose-of-the--dependencies-section-explains) and [11](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#11-a-project-turns-the-checks-on-with-a-key)).
- **Waiting, as a dictionary has it:** a command, a [pull request](../core/glossary.md#term-pull-request--pull-request) or a person waiting for something, such as `land-work` waiting for checks to finish. That is no relation the [system](../core/glossary.md#term-system--system) records between two issues.
- **Hint of a wait:** text in a Task's body that places the Task after an open issue, or cites a record not yet accepted. The system flags it, save where a wait names its issue, and never counts it as a wait ([DEC-085 point 7](../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#7-a-hint-of-a-wait-with-no-wait-is-flagged)).

## TERM-watch-issue — watch issue

**Example:** #1705 is a [Task](#term-task--task) with no parent, whose `## Deferred builds` section holds only `Watches: once measurements show the same reads repeating`. It stays in Todo, and #1712, whose [build claim](#term-build-claim--build-claim) names `PRJ-104#4`, waits on it. Once a person finds that the reads repeat, `pkit pm close-issue 1705 --mode=completed --result "<evidence>"` ends it, and #1712 may start ([DEC-087 point 2](../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#2-the-claiming-issue-waits-on-the-records-issue-and-on-a-watch-issue)).

**Distinctions:**

- **Build claim:** the line of the [issue](#term-issue--issue) whose work carries the [deferred build](#term-deferred-build--deferred-build) out. A watch issue holds none, and filing refuses a `Watches:` line beside a `Builds:` line (DEC-087 points 2 and [3](../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#3-one-reader-reads-the-lines-and-the-writer-checks-them)).
- **Ready Task:** a Task whose work may start. A watch issue holds no work to start, so `move-issue` refuses to move it into Backlog or In Progress (DEC-087 point 2).
- **Won't-do close:** the end of dropped work. A watch issue that takes one leaves each [wait](#term-wait--wait) on it open, and the reader of waits reports such a wait. So a condition nobody watches for any more is seen (DEC-087 point 2).

## TERM-wont-do-close — won't-do close

**Example:** #1712 stands in Backlog, and nobody wants it any more. `pkit pm close-issue 1712 --reason "superseded by #1801"` ends it, and its close comment records that reason.

**Distinctions:**

- **Completed close:** the end of finished work. A won't-do close ends dropped work, so it moves no [issue](#term-issue--issue) above ([DEC-006](../../../.pkit/capabilities/project-management/decisions/DEC-006-state-machine-and-cascade.md)).
- **Not planned:** what GitHub records for a won't-do close, so every reader of it takes the work as dropped (DEC-006).
- **Close trigger:** the line on a [Milestone](#term-milestone--milestone) that says when the Milestone closes. A won't-do close ends an issue, and no Milestone takes one ([DEC-016](../../../.pkit/capabilities/project-management/decisions/DEC-016-time-bound-containers.md)).

## TERM-workstream — workstream

Explained in [VIEW-classification-of-issues](domain-model/020-classification-of-issues.md#workstream).

**Example:** project-kit declares the workstream `docs` in `.pkit/capabilities/project-management/project/workstreams.yaml`, and #1712 carries it as `workstream:docs`.

**Distinctions:**

- **EPIC:** an [issue](#term-issue--issue) that scopes one outcome inside a workstream. A workstream outlasts its [EPICs](#term-epic--epic), and never closes ([DEC-018](../../../.pkit/capabilities/project-management/decisions/DEC-018-workstream-taxonomy-and-lifecycle.md)).
- **Milestone:** a container that closes. A theme that never ends takes a workstream to group its issues, and a rolling date-based [Milestone](#term-milestone--milestone) where it needs a parent that closes ([DEC-016](../../../.pkit/capabilities/project-management/decisions/DEC-016-time-bound-containers.md)).
