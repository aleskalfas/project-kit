---
id: UC-060
title: File a Task under its parent, its title and body checked as it is filed
status: active
actor: core:ACT-developer
other-actors:
  - core:ACT-ai-agent
  - core:ACT-operator
requirements:
  - REQ-040
  - REQ-041
after:
  - [UC-064]
  - [UC-063, UC-064]
shortfalls:
  - at: 6
    issue: "#1313"
    record: project-management:DEC-005
  - at: 8
    issue: "#1314"
    record: project-management:DEC-005
  - at: "6c"
    issue: "#1313"
    record: project-management:DEC-005
  - at: "6e"
    issue: "#1314"
    record: project-management:DEC-005
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/project-management/scripts/create-issue.py
        - .pkit/capabilities/project-management/scripts/link-parent.py
        - .pkit/capabilities/project-management/scripts/_lib/title_rules.py
        - .pkit/capabilities/project-management/scripts/_lib/body_parent_ref.py
        - .pkit/capabilities/project-management/scripts/_lib/body_rules.py
        - .pkit/capabilities/project-management/scripts/_lib/placeholder_detection.py
        - .pkit/capabilities/project-management/scripts/_lib/use_case_citations.py
        - .pkit/capabilities/project-management/scripts/_lib/decision_ids.py
        - .pkit/capabilities/project-management/scripts/_lib/containment.py
        - .pkit/capabilities/project-management/scripts/_lib/session_guard.py
        - .pkit/capabilities/project-management/scripts/_lib/membership.py
        - .pkit/capabilities/project-management/scripts/_lib/bootstrap_gate.py
        - .pkit/capabilities/project-management/scripts/_lib/wait_filing.py
        - .pkit/capabilities/project-management/scripts/_lib/wait_writes.py
        - .pkit/capabilities/project-management/scripts/_lib/wait_graph.py
        - .pkit/capabilities/project-management/scripts/_lib/wait_lines.py
        - .pkit/capabilities/project-management/scripts/_lib/wait_links.py
        - .pkit/capabilities/project-management/scripts/_lib/waits.py
        - .pkit/capabilities/project-management/scripts/_lib/waits_key.py
        - .pkit/capabilities/project-management/scripts/_lib/body_sections.py
        - .pkit/capabilities/project-management/scripts/_lib/build_claims.py
        - .pkit/capabilities/project-management/scripts/_lib/claim_filing.py
        - .pkit/capabilities/project-management/scripts/edit-issue.py
        - .pkit/capabilities/project-management/scripts/set-field.py
        - .pkit/capabilities/project-management/schemas/issue-types.yaml
        - .pkit/capabilities/project-management/schemas/body-format.yaml
        - .pkit/capabilities/project-management/schemas/titles.yaml
        - .pkit/capabilities/project-management/schemas/classification.yaml
        - .pkit/capabilities/project-management/templates/Task.md
        - .pkit/capabilities/project-management/skills/pm/create-issue.md
      record:
        - project-management:DEC-036
        - project-management:DEC-004
        - project-management:DEC-005
        - project-management:DEC-010
        - project-management:DEC-011
        - project-management:DEC-012
        - project-management:DEC-014
        - project-management:DEC-018
        - project-management:DEC-019
        - project-management:DEC-021
        - project-management:DEC-003
        - project-management:DEC-031
        - project-management:DEC-039
        - project-management:DEC-041
        - project-management:DEC-054#4
        - project-management:DEC-061#6
        - project-management:DEC-076#3
        - project-management:DEC-079#1
        - project-management:DEC-085
        - project-management:DEC-087#1
        - project-management:DEC-087#2
        - project-management:DEC-087#3
        - COR-076#4
        - project-management:DEC-046#2
        - COR-005
        - COR-013
        - COR-017
        - COR-021
        - COR-031
        - COR-039
        - ADR-034#1
        - ADR-035#3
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
        - COR-024
        - COR-044#2
        - COR-057#5
        - COR-068
        - COR-028
        - PRJ-004
        - ADR-063
      artefact:
        - REQ-040
        - REQ-041
---

# UC-060 — File a Task under its parent, its title and body checked as it is filed

**Goal:** File a Task under its parent, with its title and the sections its body needs checked as it is filed.

**Other actors:**

- **AI agent** (`core:ACT-ai-agent`): files the [Task](../../../glossary.md#term-task--task) for the developer, through the `pm` [skill](../../../../core/glossary.md#term-skill--skill)'s `create-issue.md`, which runs the same command.
- **Operator** (`core:ACT-operator`): is asked before `pkit pm create-issue` writes in a repository other than the session's own, so no such write happens silently ([core:REQ-012](../../../../core/requirements/functional/REQ-012-ask-before-another-repository.md)).

**Preconditions:**

- **From [UC-064](../010-plan/UC-064-define-milestones-and-workstreams.md):** The [project](../../../../core/glossary.md#term-project--project) declares the [workstreams](../../../glossary.md#term-workstream--workstream) its work falls into ([DEC-018](../../../../../../.pkit/capabilities/project-management/decisions/DEC-018-workstream-taxonomy-and-lifecycle.md)).
- **From [UC-063](../010-plan/UC-063-plan-intent.md), or UC-064:** The [issue](../../../glossary.md#term-issue--issue) the [Task](../../../glossary.md#term-task--task) goes under is filed, or the [Milestone](../../../glossary.md#term-milestone--milestone) it goes straight under is created ([DEC-004](../../../../../../.pkit/capabilities/project-management/decisions/DEC-004-six-level-hierarchy.md)).

**Assumptions:**

- The [project](../../../../core/glossary.md#term-project--project) has project-management installed, or registered in place where project-management is developed ([COR-017](../../../../../../.pkit/decisions/core/COR-017-capability-pattern.md) and [COR-031](../../../../../../.pkit/decisions/core/COR-031-capability-origin.md)). The CLI registers `pkit pm` and its commands from the [capability](../../../../core/glossary.md#term-capability--capability)'s [package metadata](../../../../core/glossary.md#term-package-metadata--package-metadata) ([COR-021](../../../../../../.pkit/decisions/core/COR-021-capability-command-dispatch.md)). The [adapter](../../../../core/glossary.md#term-adapter--adapter) deploys the `pm` [skill](../../../../core/glossary.md#term-skill--skill) ([COR-005](../../../../../../.pkit/decisions/core/COR-005-bundle-pattern.md) and [COR-013](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md)).
- Where the body cites [use-case entries](../../../glossary.md#term-use-case-entry--use-case-entry), the [backbone](../../../../core/glossary.md#term-backbone--backbone) resolves the [data point](../../../../core/glossary.md#term-data-point--data-point) that holds them ([DEC-054 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#4-the-rule)).
- Where the body cites a decision id, the backbone looks up the [decision record](../../../../core/glossary.md#term-decision-record--decision-record) that holds it ([COR-013 point 3](../../../../../../.pkit/decisions/core/COR-013-agent-architecture.md#3-reference-graph-and-bidirectional-consistency)).

**Trigger:** The developer has a unit of work to track, such as a bug found while working on a [Feature](../../../glossary.md#term-feature--feature).

**Main path:**

1. The developer chooses the [Task](../../../glossary.md#term-task--task)'s parent, its title, its [kind of work](../../../glossary.md#term-kind-of-work--kind-of-work), its priority and its [workstream](../../../glossary.md#term-workstream--workstream) ([DEC-004](../../../../../../.pkit/capabilities/project-management/decisions/DEC-004-six-level-hierarchy.md) and [DEC-012](../../../../../../.pkit/capabilities/project-management/decisions/DEC-012-classification-axes.md)).
2. The developer writes the body in a file, opening with the [parent reference](../../../glossary.md#term-parent-reference--parent-reference), or leaves the body to the Task's template ([DEC-010](../../../../../../.pkit/capabilities/project-management/decisions/DEC-010-issue-body-minimum-structure.md)).
3. The developer runs `pkit pm create-issue --type task --title "<title>" --parent <N>`, with `--kind`, `--priority`, `--workstream` and, where they wrote one, `--body-file`. They pass `--waits-on <M>` for each [issue](../../../glossary.md#term-issue--issue) the Task waits on, or `--waits-on-nothing` where it waits on none.
4. At its entry, the [system](../../../../core/glossary.md#term-system--system) checks the [project](../../../../core/glossary.md#term-project--project)'s prerequisites, and that whoever runs the command is a member where the team keeps a list ([REQ-041](../../../requirements/functional/REQ-041-gates-before-writing.md)). Wherever GitHub names a user's account the command runs as, that account is whoever runs the command, not the person an agent works for. The system then checks that the repository it would write in is the session's own. Where it is another, the system asks the operator, and with nobody to ask it refuses ([core:REQ-012](../../../../core/requirements/functional/REQ-012-ask-before-another-repository.md)).
5. The system composes the title from the prefix of the Task's kind of work and `<title>`, such as `[Bug] <title>`. It checks the title against the title formats the [capability](../../../../core/glossary.md#term-capability--capability) declares ([DEC-011](../../../../../../.pkit/capabilities/project-management/decisions/DEC-011-title-formats.md)).
6. The system reads the parent's type, and checks that a Task may sit under it: a [Feature](../../../glossary.md#term-feature--feature), an [Umbrella](../../../glossary.md#term-umbrella--umbrella) or an [EPIC](../../../glossary.md#term-epic--epic) ([DEC-005](../../../../../../.pkit/capabilities/project-management/decisions/DEC-005-linking-and-containment.md)).

> [!WARNING]
> **Not built yet:** `create-issue` reads the parent's type only to label the body's first line, and checks no containment. DEC-005 decides that a filing that breaks the containment graph is refused, and #1313 tracks it.

7. The system checks that the Task takes a value on each [classification axis](../../../glossary.md#term-classification-axis--classification-axis), from the values the project allows. Its workstream must be one that the project's workstreams file holds as active (DEC-012 and [DEC-018](../../../../../../.pkit/capabilities/project-management/decisions/DEC-018-workstream-taxonomy-and-lifecycle.md)).
8. The system composes the body: its first line is the parent reference, such as `Feature: #12`, then the Task's sections (DEC-010). Where the developer gave a file, the system checks that the file's first line is a Task's parent reference, naming the parent of `--parent` (DEC-005).

> [!WARNING]
> **Not built yet:** the template opens with a comment, and the composed body puts the parent reference below it. So the body's first line names no parent. DEC-005 decides that every body opens with its parent reference, and #1314 tracks it.

9. The system checks that the body holds each section a Task requires: `## What`, `## Acceptance criteria` and `## Doc impact`. It checks too that the body holds no heading of the first level, since the title is that heading. It warns of what a body should not hold, such as a reference to a line of a file (DEC-010).

10. The system lists each placeholder of the template left in the body, and each [use-case entry](../../../glossary.md#term-use-case-entry--use-case-entry) the body cites that the [data point](../../../../core/glossary.md#term-data-point--data-point) lacks. It lists too each decision id the body cites that no [decision record](../../../../core/glossary.md#term-decision-record--decision-record) holds (DEC-010). It also lists each [hint of a wait](../../../glossary.md#term-hint-of-a-wait--hint-of-a-wait), save one naming an issue that a [wait](../../../glossary.md#term-wait--wait) of the Task names. None of these stops the filing ([DEC-031](../../../../../../.pkit/capabilities/project-management/decisions/DEC-031-reject-unauthored-placeholder-bodies.md), [DEC-054 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-054-use-case-validation.md#4-the-rule) and [DEC-085 point 7](../../../../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#7-a-hint-of-a-wait-with-no-wait-is-flagged)).
11. The system prints the Task it is about to file, with its title, type, kind of work, priority, workstream, parent and labels. At a terminal, without `--yes`, it asks before it writes.
12. The system files the Task, with its labels and its assignee ([DEC-019](../../../../../../.pkit/capabilities/project-management/decisions/DEC-019-mandatory-issue-state.md)), and prints `[ok] created: <url>`. It posts a comment that records the [versions](../../../../core/glossary.md#term-version--version) it was filed under ([DEC-041](../../../../../../.pkit/capabilities/project-management/decisions/DEC-041-version-provenance-stamp.md)).
13. The system links the Task to its parent as a GitHub sub-issue, and prints `[ok] linked #<n> as a native sub-issue of #<N>` (DEC-005 and [DEC-039](../../../../../../.pkit/capabilities/project-management/decisions/DEC-039-containment-substrate-selection.md)).

**Variants:**

- **1a.** An AI agent files the [Task](../../../glossary.md#term-task--task) for the developer, through the `pm` [skill](../../../../core/glossary.md#term-skill--skill)'s `create-issue.md`. It infers the [kind of work](../../../glossary.md#term-kind-of-work--kind-of-work) and the [workstream](../../../glossary.md#term-workstream--workstream) from the request, and asks where it is unsure ([DEC-012](../../../../../../.pkit/capabilities/project-management/decisions/DEC-012-classification-axes.md)). The path goes on at step 3.
- **2a.** The developer rewrites the body of a Task already filed: `pkit pm edit-issue <n> --body-file <file>`. The [system](../../../../core/glossary.md#term-system--system) checks its `## Deferred builds` section as variants 6f, 9d and 10b do, counting a [watch issue](../../../glossary.md#term-watch-issue--watch-issue)'s own parent and [Milestone](../../../glossary.md#term-milestone--milestone) among its parents. Where those variants refuse, it writes nothing, unless `--force` writes past the refusal with an [audit comment](../../../glossary.md#term-audit-comment--audit-comment) ([DEC-087 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#3-one-reader-reads-the-lines-and-the-writer-checks-them) and [DEC-046 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-046-override-flag-convention.md#2---force--the-operators-override-of-a-hard-reject-finding-or-a-hard-precondition)). The use case ends.
- **2b.** The developer gives a watch issue a parent: `pkit pm set-field <n> --parent <N>`, or `pkit pm edit-issue <n> --milestone <M>`. The system refuses, says that a watch issue has no parent, and writes nothing ([DEC-087 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#2-the-claiming-issue-waits-on-the-records-issue-and-on-a-watch-issue)). The use case ends.
- **3a.** The developer passes `--dry-run`. The system makes the checks of steps 4 to 10, prints the Task as step 11 does, and writes nothing. The use case ends.
- **4a.** The [project](../../../../core/glossary.md#term-project--project) does not meet the prerequisites, or whoever runs the command is no member of a team that keeps a list. The system refuses, names the cause, and writes nothing ([REQ-041](../../../requirements/functional/REQ-041-gates-before-writing.md)). The use case ends.
- **4b.** The repository is another, and the operator declines, or nobody can reply and the developer passed no `--allow-foreign-repo`. The system refuses and writes nothing. The use case ends.
- **5a.** The composed title fails a check that blocks, such as one on a conventional-commits prefix. The system refuses, naming the check, and writes nothing ([DEC-011](../../../../../../.pkit/capabilities/project-management/decisions/DEC-011-title-formats.md)). A check that only warns, such as one on a short title, is printed, and the path goes on.
- **6a.** No parent is given. The system refuses, naming the types a Task may sit under, and writes nothing ([DEC-004](../../../../../../.pkit/capabilities/project-management/decisions/DEC-004-six-level-hierarchy.md)). The use case ends.
- **6b.** The developer passes `--milestone <M>` in place of a parent, since the project skips the [EPIC](../../../glossary.md#term-epic--epic) for that Milestone ([DEC-004](../../../../../../.pkit/capabilities/project-management/decisions/DEC-004-six-level-hierarchy.md)). The [parent reference](../../../glossary.md#term-parent-reference--parent-reference) names the Milestone, as `Milestone: [#<M>](../milestone/<M>)`, and the Task is filed in it. The path goes on at step 7.
- **6c.** The parent is of a type a Task may not sit under, such as another Task. The system refuses, naming the types a Task may sit under, and writes nothing ([DEC-005](../../../../../../.pkit/capabilities/project-management/decisions/DEC-005-linking-and-containment.md)). The use case ends.

> [!WARNING]
> **Not built yet:** `create-issue` warns at most, and files the Task under that parent. DEC-005 decides that the filing is refused, and #1313 tracks it.

- **6d.** The project declares its hierarchy advisory, since its tracker cannot carry one ([DEC-036](../../../../../../.pkit/capabilities/project-management/decisions/DEC-036-substrate-pluggable-adoption.md)). With no parent, the system warns, and files the Task. The path goes on at step 7.
- **6e.** The developer passes both `--parent <N>` and `--milestone <M>`. The parent reference names `<N>`, and the Task is filed in the Milestone as well ([DEC-005](../../../../../../.pkit/capabilities/project-management/decisions/DEC-005-linking-and-containment.md)).

> [!WARNING]
> **Not built yet:** `create-issue` writes the Milestone into the body's first line, while it links the Task under `<N>`. DEC-005 decides that the first line names the parent, and #1314 tracks it.

- **6f.** The body given with `--body-file` holds a `Watches:` line in its `## Deferred builds` section, so the Task is a watch issue, which needs no parent. With none given, the path goes on at step 7, and step 13 links nothing. Where `--parent`, `--milestone` or the body's first line gives one, the system refuses, says a watch issue has none, and writes nothing ([DEC-087 point 2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#2-the-claiming-issue-waits-on-the-records-issue-and-on-a-watch-issue)). The use case ends.
- **7a.** A label carries the workstream, none is given, and the project's settings give no default. The system refuses, and writes nothing ([DEC-012](../../../../../../.pkit/capabilities/project-management/decisions/DEC-012-classification-axes.md)). The use case ends.
- **7b.** The workstreams file lacks the given workstream, or holds it as deprecated. The system refuses, naming the active workstreams, and writes nothing ([DEC-012](../../../../../../.pkit/capabilities/project-management/decisions/DEC-012-classification-axes.md) and [DEC-018](../../../../../../.pkit/capabilities/project-management/decisions/DEC-018-workstream-taxonomy-and-lifecycle.md)). The use case ends.
- **8a.** The file's first line is no parent reference of a Task's forms, or it names a parent other than `--parent`. The system refuses, quoting the forms, and writes nothing ([DEC-005](../../../../../../.pkit/capabilities/project-management/decisions/DEC-005-linking-and-containment.md)). The use case ends.
- **9a.** The body lacks a section a Task requires, or holds a heading of the first level. The system refuses, naming what is wrong, and writes nothing ([DEC-010](../../../../../../.pkit/capabilities/project-management/decisions/DEC-010-issue-body-minimum-structure.md)). The use case ends.
- **9b.** The Task declares neither a [wait](../../../glossary.md#term-wait--wait) nor that it waits for nothing, by `--waits-on`, `--waits-on-nothing` or a line of its `## Dependencies` section. Where the project's configuration on its [default branch](../../../../core/glossary.md#term-default-branch--default-branch) holds `waits_checks: true`, the system refuses, writes nothing, and the use case ends. Otherwise it warns, and the path goes on ([DEC-085 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#6-a-task-declares-its-waits-or-that-it-waits-for-nothing)).
- **9c.** A wait of `--waits-on` is on the Task's own parent or another of its ancestors, or names no [issue](../../../glossary.md#term-issue--issue) of the repository. Or it closes a [loop of waits](../../../glossary.md#term-loop-of-waits--loop-of-waits), such as a wait on an issue that waits on the Task's parent. The system refuses, says why, and writes nothing, and the use case ends. A line of the body that names such a wait is reported, and the path goes on ([DEC-085 point 4](../../../../../../.pkit/capabilities/project-management/decisions/DEC-085-issue-waits.md#4-a-wait-is-checked-when-it-is-written)).
- **9d.** The body's `## Deferred builds` section holds a `Builds:` line in none of the forms `COR-NNN#N`, `PRJ-NNN#N`, `ADR-NNN#N` and `<capability>:DEC-NNN#N`, such as a bare `DEC-NNN#N`. Or it holds a `Watches:` line that gives no condition, or one beside a `Builds:` line. The system refuses, says why, and writes nothing (DEC-087 points [1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#1-an-issue-claims-a-deferred-build-with-a-typed-builds-line) and [3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#3-one-reader-reads-the-lines-and-the-writer-checks-them)). The use case ends.

- **10a.** The body still holds a placeholder of the template. The system warns, and files the Task. Its first move of the [issue lifecycle](../../../glossary.md#term-issue-lifecycle--issue-lifecycle) is then refused until the body is written ([DEC-031](../../../../../../.pkit/capabilities/project-management/decisions/DEC-031-reject-unauthored-placeholder-bodies.md)).
- **10b.** The body holds a [build claim](../../../glossary.md#term-build-claim--build-claim). The system warns where the default branch does not hold its point as a [deferred build](../../../glossary.md#term-deferred-build--deferred-build) owed, or where the [backbone](../../../../core/glossary.md#term-backbone--backbone) cannot tell. That warning is left out where the Task records an open wait on an issue other than a watch issue. It also warns where the Task records no wait on a watch issue, and neither warning stops the filing (DEC-087 points [2](../../../../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#2-the-claiming-issue-waits-on-the-records-issue-and-on-a-watch-issue) and [3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-087-deferred-builds-claimed.md#3-one-reader-reads-the-lines-and-the-writer-checks-them)).
- **11a.** The developer says no at the terminal. The system writes nothing, and the use case ends.
- **11b.** The Milestone of `--milestone` is in a [pool](../../../glossary.md#term-pool--pool), so the Task would enter that pool. The system asks the developer at the terminal, or takes `--yes` as [consent](../../../../core/glossary.md#term-consent--consent), and with neither refuses and writes nothing ([DEC-061 point 6](../../../../../../.pkit/capabilities/project-management/decisions/DEC-061-pools-of-workers.md#6-putting-work-into-a-pool-is-the-persons-act)). Once the Task is filed, an audit comment on the Task records the consent.
- **11c.** The developer names no assignee, and nothing names a person. GitHub names no user's account that the command runs as, such as under a GitHub App's credential, and `PM_INVOKER_LOGIN` names nobody. The system refuses before it prints the Task, says why and that `PM_INVOKER_LOGIN` names a person, and writes nothing ([DEC-076 point 3](../../../../../../.pkit/capabilities/project-management/decisions/DEC-076-app-credentials.md#3-the-person-the-agent-works-for-serves-only-where-naming-a-person-grants-nothing)). The use case ends.
- **11d.** The assignee names a bot's account, such as `<name>[bot]`, or a bare login that GitHub does not confirm as a user's account. The system refuses before it prints the Task, names the login and the cause, and writes nothing ([DEC-079 point 1](../../../../../../.pkit/capabilities/project-management/decisions/DEC-079-bots-are-no-person.md#1-an-assignee-is-never-a-bots-account)). The use case ends.
- **12a.** GitHub refuses the filing. The system says so and exits `3`, and nothing is filed. The use case ends.
- **13a.** The link to the parent fails. The system warns that the Task is filed under its parent by its body alone, and names `pkit pm link-parent <n>`, which makes the link ([DEC-005](../../../../../../.pkit/capabilities/project-management/decisions/DEC-005-linking-and-containment.md)). The use case ends with the Task filed.
- **13b.** The project keeps containment as text, where its GitHub has no sub-issues. The system makes no link, and rewrites the comment on the parent that lists its children ([DEC-039](../../../../../../.pkit/capabilities/project-management/decisions/DEC-039-containment-substrate-selection.md)).
- **13c.** A wait of `--waits-on` is not written after the Task is filed. The system says what it wrote and what it left, names `pkit pm edit-issue <n> --add-wait <M>`, which writes it, and exits `5`. The use case ends with the Task filed.

**Postconditions:**

- The [Task](../../../glossary.md#term-task--task) is open, under its parent as a GitHub sub-issue and in its body's first line, wherever the [project](../../../../core/glossary.md#term-project--project)'s hierarchy is not advisory. A [watch issue](../../../glossary.md#term-watch-issue--watch-issue) has no parent.
- The Task's title carries the prefix of its [kind of work](../../../glossary.md#term-kind-of-work--kind-of-work).
- The Task takes a value on each [classification axis](../../../glossary.md#term-classification-axis--classification-axis).
- The Task's body holds each section a Task requires.

**Minimal guarantees:**

- A refusal before step 12 files nothing (`create-issue.py`).
- The [system](../../../../core/glossary.md#term-system--system) never files the [Task](../../../glossary.md#term-task--task) in another repository without the operator's yes, or a confirmation passed with the call ([core:REQ-012](../../../../core/requirements/functional/REQ-012-ask-before-another-repository.md)).
- A comment of the [versions](../../../../core/glossary.md#term-version--version) that fails to post never stops the filing ([DEC-041](../../../../../../.pkit/capabilities/project-management/decisions/DEC-041-version-provenance-stamp.md)).
