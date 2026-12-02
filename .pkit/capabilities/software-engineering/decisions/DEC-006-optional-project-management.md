---
id: DEC-006
title: software-engineering works without project-management, and its reviewers review a change on request there
status: proposed
date: 2026-12-02
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a project can install software-engineering without project-management. Where project-management is installed, nothing changes: its merge gate requires the code-review panel on a pull request, as it does today. Where it is not, a person or an agent has the panel review a change before the change lands. A reviewer then takes the change as two commits, its base and its head, so it needs no pull request and no forge. A finding that blocks holds the change until it is fixed, or until the person who authorises the landing lands it past the finding and says why. Nothing mechanical holds it there, and the capability claims no gate it does not have.

## Context

software-engineering declares project-management a required dependency ([COR-030]). The reason is the code-review panel ([software-engineering:DEC-002-code-review-panel]): it registers its reviewers through project-management's reviewer-contribution socket, and their verdicts fold through project-management's merge gate. So a project that wants the producer, the floor of checks or the reviewers must also install an issue tracker's workflow, whether it tracks its work there or not. The floor's record names the cost: a project that wants a language's floor installs project-management too ([software-engineering:DEC-005-floor-of-checks]).

Only the gate needs project-management. The producer reads the project's conventions and writes code ([software-engineering:DEC-001-producer-agent-and-conventions-seam]). The floor's check runs on a change named by its base and head ([software-engineering:DEC-005-floor-of-checks] point 2). A reviewer judges a diff against universal knowledge and the project's conventions. Each works without a tracker. The reviewers do start from a pull request's number today, and fetch it from GitHub, so outside project-management's flow, and away from GitHub, nothing of the panel runs.

[COR-030] lets a capability mark a dependency optional where it works without it, and has the dependent record its own runtime guard: what it does where the dependency is absent. This record makes that choice for software-engineering, and decides how the panel's reviews reach a project with no merge gate.

## Decision

**project-management is an optional dependency of software-engineering. Where it is installed, its merge gate requires the panel as before. Where it is not, a person or an agent has the panel review a change, named by its base and head, before the change lands, and each reviewer's verdict comes back to whoever asked for it.**

### 1. The dependency is optional

The capability keeps project-management among its declared dependencies, with the range its reviewer contributions need, and marks it optional ([COR-030]).

- **Its lifecycle.** The capability installs without project-management. An installed project-management must satisfy the range, at install and upgrade from either side. Uninstalling project-management is never refused on this capability's account.
- **Its runtime guard.** No part of the capability refuses to run because project-management is absent. Each part that rests on project-management does without it, as point 5 lists. The producer, the floor's check and the reviewers run alone.

### 2. A reviewer reviews a change named by its base and head

Each reviewer of the panel takes a change in one of two forms, and reviews either the same way.

- **A pull request,** by its number, as with project-management's commands. The reviewer reads the pull request's diff, title and description.
- **A base and a head,** two commits of the repository the reviewer runs in, named in its brief. The reviewer reads the diff between them from the checkout. It reads the change's description from its brief, where whoever started it gives one.

Where a pull request's diff cannot be fetched, the reviewer reads it from the checkout, as the panel's reference says. A reviewer that can read the change by neither form requests changes, since it cannot approve what it cannot read.

**What stands as the pull request's.** Where a change has no pull request, the description its brief gives stands in for the pull request's title and description: as a source of the claims a reviewer holds a change to ([software-engineering:DEC-002-code-review-panel] point 3), and as where `docs-reviewer` reads the sentences on updated documents (point 4). A change with no description makes no claim there.

**One verdict.** A reviewer gives its verdict in one form, whoever started it and whether a gate counts it: the verdict line, the findings each tagged `[block]`, `[person]` or `[advisory]`, and the verdict marker. It posts nothing. Its verdict goes to whoever started it.

### 3. Without a merge gate, the review is asked for

Where no merge gate requires the panel, a person, or the agent that lands a change or builds it for them, has the panel review the change before it lands.

- **Which reviewers.** `code-reviewer` and `security-reviewer` review a change that touches code, as the panel's reference defines code. `docs-reviewer` reviews every change the panel reviews.
- **Each apart.** Each reviewer is started on its own, and its verdict stands alone. Nothing folds them into one ([software-engineering:DEC-002-code-review-panel] point 6 holds where the gate is).
- **The same rules of judgement.** Each reviewer applies the threshold, the knowledge split and the floor's boundary that [software-engineering:DEC-002-code-review-panel] points 3 and 4 decide, with a gate or without one.

### 4. What a finding does where no gate counts it

The tags keep their meaning for the change, and whoever lands it acts on them:

- **`[block]`** holds the change until it is fixed. The person who authorises the change's landing may land it past the finding, with a reason written in the change's description, or in its commit message where it has none. That is the review skipped on record, which [COR-050] point 3 accepts.
- **`[person]`** is shown to the person who authorises the landing, before the change lands, by whoever had the change reviewed.
- **`[advisory]`** holds nothing.

**The declared gap.** Nothing mechanical holds a change on a `[block]` where no gate counts the verdicts. The capability claims no boundary there. A project that wants one wires it into its own merge path ([pkit:ADR-019]).

**A change to the default branch.** Where a change is committed straight to the default branch, its author commits it first where the default branch does not yet hold it, such as a branch of its own, and has the panel review that head before the default branch takes it. So `docs-reviewer` checks the change's answers before they reach the default branch, as [COR-050] point 3 asks.

### 5. What holds only where project-management is installed

What rests on project-management's merge gate, its tracker or its configuration holds only where it is installed. Where it is absent, the capability does without it:

- **The gate's requirement.** The reviewer contributions, and so each reviewer's activation by the gate, review mode, opting out of a reviewer, overriding one, and when a verdict goes stale ([project-management:DEC-032-conditional-reviewer-requirements]). The contributions are read only by project-management, and lie inert without it. Point 3 takes the gate's place.
- **The verdict counted and posted.** project-management's commands post each verdict and count it by its marker ([project-management:DEC-028-agent-as-approver-paths]). Without them, the verdict goes to whoever started the reviewer.
- **What the landing shows.** project-management's landing command shows the person who authorises the merge each `[person]` finding, the sentences on updated documents and what is left out of date ([project-management:DEC-055-pr-lists-answers]). Without it, whoever had the change reviewed shows them (point 4), and the author tells those sentences as [COR-050] point 3 asks.
- **A documentation obligation from a code-to-doc mapping.** `docs-reviewer` blocks on undocumented public surface only where an obligation covers it. project-management's mapping is one such obligation ([project-management:DEC-015-doc-update-obligations]). Without it, only a documentation convention the project's corpus declares obliges.
- **The floor's warning at the merge.** project-management's landing command warns with the floor's failing findings ([software-engineering:DEC-005-floor-of-checks] point 2). Without it, the builder's run and any gate the project wires hold the floor.
- **A walking skeleton.** A foundation's skeleton is a Task of project-management's foundation ([project-management:DEC-060-foundation-before-slices]), so [software-engineering:DEC-004-skeleton-conventions-in-corpus] acts only where project-management plans one.

## Rationale

**Why optional, not required.** A capability that uses another only where it is present marks it optional, so the first stands alone and an installed but incompatible version still surfaces ([COR-030]). Of software-engineering, only the gate uses project-management. Requiring it forces a tracker's workflow on every project that wants its conventions applied, its code held to the floor or its code reviewed.

**Why a change named by its base and head.** Two commits are what any review of a change reads, in any repository, with or without a forge. The floor's check already names a change that way ([software-engineering:DEC-005-floor-of-checks] point 2), so the reviewers and the floor read the same change. It also lets the panel review a change before it reaches the default branch, which a reviewer that starts from a pull request cannot.

**Why one verdict form.** A reviewer whose output differed by invoker would carry two contracts, and a project that installs project-management later would meet a second form. The marker costs nothing where no gate reads it.

**Why a `[block]` holds the change, without a gate.** [COR-050] point 3 has the reviewer of a change's answers block the merge where an answer does not hold, and accepts the answers unchecked only where a person skipped the review on record. A `[block]` that held nothing would leave that rule unkept outside project-management. Landing past a finding with a written reason is the same skip on record that a bypass is with the gate. Claiming more than that would claim a boundary the capability does not own ([pkit:ADR-019]).

**Why `docs-reviewer` reviews every change without the gate.** With the gate, the closing issue's type brings `docs-reviewer` to a change that touches only documents. Without a tracker there is no type to read, and a change of documents alone is where documentation review matters most. It also checks the change's answers, which any change may carry.

**Why each reviewer apart.** The panel adds no aggregation of its own ([software-engineering:DEC-002-code-review-panel] point 6). Without the gate, the verdicts reach one person, who reads them side by side.

### Alternatives considered

- **Keep project-management required.** Rejected: only the gate needs it, and requiring it forces a tracker's workflow on projects that track work elsewhere.
- **A merge gate of software-engineering's own, which counts the verdicts.** Rejected: it would duplicate project-management's gate, and the boundary is the project's to wire, not a capability's ([pkit:ADR-019]).
- **Ship the panel only where project-management is installed, and the producer and the floor alone without it.** Rejected: reviewing code before it lands is half of what the capability is for ([software-engineering:DEC-003-purpose]).
- **Move the panel into a capability of its own that requires project-management.** Rejected: the panel's value does not rest on the gate, and the split would part the reviewers from the producer whose knowledge they share ([software-engineering:DEC-002-code-review-panel] point 2).
- **A reviewer that takes only a pull request, with a pull request opened by hand without project-management.** Rejected: it ties the panel to one forge, and leaves a change committed to the default branch unreviewed.
- **A `[block]` that only advises without the gate.** Rejected, as "Why a `[block]` holds the change, without a gate" says.

## Implications

- **Not decided here:**
  - When, in the work on a piece of functionality, the panel reviews it without project-management. The record that decides the development process software-engineering carries decides it.
  - Whether a loaded rule of the capability has a session have the panel review a change before it lands, where no gate requires it. This record makes the review asked for, and no rule requires the asking.
  - Whether the capability ships a skill that starts the three reviewers on a change and gathers their verdicts.
- **The edits this record names to accepted records,** made in its change once it is accepted. Accepting this record accepts them ([COR-066] point 5). Each takes a forward pointer to this record:
  - **[software-engineering:DEC-002-code-review-panel], its opening summary** says the panel gates code-carrying pull requests through project-management's gate where project-management is installed, and is asked for on a change elsewhere.
  - **[software-engineering:DEC-002-code-review-panel] point 1** says the reviewers are registered through the reviewer-contribution declaration where project-management is installed, and give their verdict in one form whether a gate counts it or not.
  - **[software-engineering:DEC-002-code-review-panel] point 6** says the verdicts fold through project-management's gate where it is installed, and stand apart, with no aggregation, where it is not.
  - **[software-engineering:DEC-002-code-review-panel] point 7** says that a reviewer is started by a person, or by project-management's review command where it is installed, on a pull request or on a change named by its base and head.
  - **[software-engineering:DEC-002-code-review-panel], its Implications:** the bullet on `requires_capabilities` says the dependency is optional. The bullet on a direct commit says `docs-reviewer` checks such a commit's answers where its author has the panel review the change, named by its base and head, before the default branch takes it.
  - **[software-engineering:DEC-003-purpose], its Context and its Decision's statement** say that code is reviewed, with its documentation, before it lands: where project-management is installed, its merge gate requires the review, and elsewhere a person or an agent asks for it. Its bullet on the reviewers says their verdicts fold through project-management's merge gate where it is installed, and reach whoever asked for the review where it is not.
  - **[software-engineering:DEC-005-floor-of-checks], its Implications:** the bullet "project-management comes with the floor" says that a project may install the floor without project-management, and then has no warning at the merge.
- **The texts this record changes,** in the change that builds it:
  - **The capability's package metadata** marks project-management optional, and its comment says why.
  - **The capability's README:** what the install needs, its reviewer contributions, how the panel is run, when each reviewer is required with the gate and without it, where no reviewer's check holds the merge, and its dependencies.
  - **The capability's user guide:** installing the capability alone, how the panel runs without project-management, and its line that the panel needs GitHub pull requests.
  - **The three reviewers' definitions:** each takes a change by a pull request or by a base and a head, reads its description from its brief where it has no pull request, and says what its verdict does with a gate and without one.
  - **The producer's definition:** where it writes the sentences on updated documents without project-management, and that a walking skeleton is a Task of project-management's foundation.
  - **The capability's analysis:** the use cases of review and of checking a change's answers take a path without project-management, each step marked not built until it is.
- **Records it leaves as they stand:** [software-engineering:DEC-001-producer-agent-and-conventions-seam], [software-engineering:DEC-004-skeleton-conventions-in-corpus], and project-management's records, which name software-engineering's panel only where both are installed.
- **For the building change to check:**
  - The backbone release that first reads an optional dependency, against the capability's `requires_backbone`.
  - The agents' and the README's reads and anchors of project-management's records and files, in a project that has no project-management: what the deploy, the reference checks and the change check do with them, and where each belongs.
- **Surface change** ([PRJ-002]): a minor change of software-engineering, declared by the building change. No migration: the dependency loosens, and a project with project-management installed sees no change.
