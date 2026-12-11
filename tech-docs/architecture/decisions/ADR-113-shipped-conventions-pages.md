---
id: ADR-113
title: The builder and the reviewers read the shipped pages of good practice from a data point software-engineering defines
status: accepted
date: 2026-12-03
author: Aleš Kalfas <kalfas.ales@gmail.com>
overturns:
  - "ADR-013#3"
  - "ADR-013#4"
---

> **Partially superseded by [ADR-116](ADR-116-pages-by-kind-reach-agents.md).** Pages for kinds of software reach the agents through one answer, taken at the change's base, that joins the point of pages with the project's declaration of kinds, and a fixed order of the kinds of page decides which holds; points 2 and 3 are overturned, and points 1, 4 and 5 stand.

**In plain terms:** software-engineering ships a page of good practice, and a capability for a language may ship one for its language ([software-engineering:DEC-007-page-of-good-practice]). This record decides how the pages reach the software-engineer and the code-review panel with nobody naming them. software-engineering defines the *point of pages*, a data point that lists the pages: its own pages are the point's default, and each language's capability adds its pages to it. When one of those agents runs, it asks the backbone what the point lists, through the command that already reads one point, and reads each listed page before the project's own conventions, which win wherever they speak. A project drops a page by writing the page's id and a reason into its file for the point, and from then on no answer lists it. Uninstalling a capability takes its page out of the point, so nothing of it stays. No core record changes, and the backbone keeps no file for it.

## Context

DEC-007, proposed beside this record, leaves to an architecture record how the pages reach the agents. The person deciding it set four requirements: no manual step; the pages reach the builder and the reviewers wherever the capabilities that ship them are installed; a project drops a page with a reason, and its text then never reaches an agent; uninstalling leaves nothing.

[ADR-013](ADR-013-conventions-discovery-seam.md) shaped `<project-conventions>` so that a second source of conventions would change only what the category resolves to (point 3), and deferred that union until a second source appeared (point 4). Two accepted records have since closed that road. The value an agent is told for a category is made from its definition and the overlay alone ([COR-075](../../../.pkit/decisions/core/COR-075-agent-told-overlay.md) point 2). And a capability writes a default into the overlay only on a line the project has not set, and never a path into the capability's own folder ([ADR-088](ADR-088-capability-default-write-paths.md) points 3 and 4). So the pages ride in the category only through a core change.

## Decision

**software-engineering defines the point of pages, a data point that lists the pages of good practice: its own pages as the default, always included, and each language's capability adding its pages, additive, and unresolved whole where a filler cannot answer. The software-engineer and the code-review panel read what the point resolves to through the backbone's command for reading one point, then each page it lists, software-engineering's beneath each language's, and then the project's conventions, which win where they speak. A project drops a page by a removal override with its reason, uninstall leaves nothing, no core record changes, and the backbone keeps no file for the point.**

### 1. The point lists the pages

- **The point of pages** is `pkit::good-practice:pages`, a data point under a role software-engineering provides ([COR-052](../../../.pkit/decisions/core/COR-052-slots.md)). Its companion schema gives each entry an `id`, a `page`, the page's path in the repository, and optionally a `kind` and `covers`. A page's `id` is the name of the capability that ships it, and for a page written for a kind, `<capability>.<kind>` (refinement per [ADR-116](ADR-116-pages-by-kind-reach-agents.md)).
- **software-engineering's pages are the default,** its general page and a page for each kind of software, taking part always. A language's capability adds its page and its pages for kinds as a contribution. Each gives its entries as values, never through a command, so what the point lists depends on the tree's files alone (refinement per [ADR-116](ADR-116-pages-by-kind-reach-agents.md)).
- **Additive.** A page leaves only through the project's removal override with its reason (COR-052 point 3).
- **Inert policy `fail`.** The reviewers block on a rule a page declares ([software-engineering:DEC-002-code-review-panel] point 3), so the point has an enforcing use, and COR-052 point 6 has such a point fail closed. A filler that cannot answer leaves the whole point unresolved, and validation fails on it, naming the filler. That holds for a language's capability targeting an older version of the point, and for a project file for the point that does not validate, whose removals would otherwise be lost.
- **The project's file for the point** holds its removal overrides. Its own conventions belong in its overlay's category. A page it lists in the point is read as a shipped page is.

The pages do not ride in the floor's slot ([software-engineering:DEC-005-floor-of-checks] point 4), where a page could leave only with its bundle's checks.

### 2. Each agent reads the point when it runs

- **The command** is the backbone's for reading one point, `pkit connections resolve pkit::good-practice:pages --json`. Its document says how the resolution ended, in `outcome`, and lists each entry (the lifecycle reference's manifest schema, "How a data point resolves"). The four definitions name it in their procedure, before they read `<project-conventions>`. A command written in a definition's text reaches the agent as written (COR-075, "Why only placeholders get a statement").
- **Resolved:** where the outcome is `resolved`, the agent reads each listed page. Under `fail`, that outcome means every filler answered.
- **Anything else is unresolved:** another outcome, a command that cannot run, or a listed page the agent cannot read. The software-engineer then reports it, with the fix validation names, and changes nothing. A reviewer withholds approval, naming it, as it does for a diff it cannot read. Neither reads a page the answer does not list.
- **One answer for the builder and the reviewers.** Each reads the point in the tree it works in. A run in a clone at a pinned commit reads that commit's point, so a reviewer judges by the pages the reviewed tree lists.

### 3. The order is the precedence

The agent reads software-engineering's page, then each language's page, then what `<project-conventions>` gives. Where two speak to one choice, the later one holds: a language's page refines the general page, and the project's conventions win wherever they speak. Two languages' pages do not speak to one choice, since each holds only what its language adds, for that language's files (DEC-007 point 5). Where a project finds that two do, its conventions settle it. The four definitions say so.

### 4. A project drops a page with a reason

- **A removal override** in the project's file for the point names the page's id and the reason. From the next run on, no answer lists the page, so no agent reads its text, and nothing must be written again first. The status report shows the removal with its reason.
- **Any page,** software-engineering's included: a removal drops its id from the default as from a contribution.
- **For the whole project.** The point holds one value for the project (COR-052 point 6), so no override drops a page for one agent alone.
- **Later pages still arrive.** A removal drops its own id only, so a language's capability installed later reaches the agents, whatever the project removed before.
- **A removal that matches no page,** such as one for a capability not installed, is reported as information and stays the project's: the page stays dropped if the capability comes back.
- **To replace a page,** the project removes it and writes what it wants in its own conventions.

### 5. Uninstall leaves nothing

An uninstalled capability's contribution leaves with its package, so the point lists its page nowhere. No file of the project's names the page's path, since a removal override names only its id.

## Rationale

**Why the agents read the point, rather than being told it.** To be told the pages at deploy, through the category, the statement would have to take values from outside the overlay. That is a core change to COR-075 point 2, and about a dozen edits to the records that build on it: the one reader, the kept copy, the runner, the optional read and the derivable state. It would be a mechanism for every category, built for one ([COR-007](../../../.pkit/decisions/core/COR-007-pattern-extraction.md)). Reading the point costs one step in four definitions, all of the capability that defines the point, and the command exists. The living-docs agent reads its own points the same way. This is not the search COR-075 removed: there an agent resolved the overlay by its own lights, while here the backbone resolves the point and the agent reads its answer.

**Why not a file the backbone writes from the point,** which the definitions would name by its path. Such a file must have an owner, stay out of sync's copies and out of the bundle, be written again at every operation that changes the installed capabilities or the project's file, be checked for being out of date, and be merged where two branches change it. Between a removal override and the next write, the dropped page would still reach the agents, against the requirement. And the backbone could write it only by naming software-engineering's point, or through a new kind of slot declaration in core. A point read when the agent runs is never out of date.

**What reading at run time costs.** An agent that skips the step reads no shipped page. That is the same reliance as on its reading `<project-conventions>`, and the step sits in each definition's procedure beside that read. A run that cannot start the command reads the point as unresolved, so the cost shows rather than passing in silence.

**Why a data point.** It gives what was asked: a page reaches every project that installs its capability, leaves with it, and leaves before then only by a removal override with its reason, which the status report shows (COR-052 points 3 and 7). Additive, since a page that left in silence would defeat it. A contribution names no dependency, so a language's capability works with or without software-engineering, and the backbone acts on no category for it.

**Why `fail`.** A reviewer that blocks on a page's line is an enforcing use (COR-052 point 6). Under `fallback` it would pass a change judged against fewer pages than the builder was meant to follow, and a project file that did not validate would let its dropped pages back in. An unresolved point fails validation too, so the project learns of it before a review.

**Why the order carries the precedence.** The project's choices are its own ([software-engineering:DEC-001-producer-agent-and-conventions-seam]), and a language's page says what the general page means in its language.

### Alternatives considered

- **The point composed into `<project-conventions>`, by a core record letting a slot add values to a category agents read.** Rejected (Rationale).
- **A file the backbone writes from the point, named by its path in the definitions.** Rejected (Rationale).
- **software-engineering's page named by its path in the definitions, with only the languages' pages read from a point.** Rejected: the general page could not be dropped with a reason.
- **The shipped paths written into the overlay with a mark** (ADR-088). Rejected: a project with conventions of its own has set the category's line, which a writer leaves alone (point 4), and the line would name a path in the capability's folder, which uninstall removes while the line stays.
- **The page named in the floor bundle's entry.** Rejected (point 1).
- **Inert policy `fallback`.** Rejected (Rationale).

## Implications

- **ADR-013 is overturned in part.** Its point 3 said a second source would change only what the category resolves to, and its point 4 deferred the union so that it would land without changing the consumer. Here the shipped pages reach the consumers through a point they read beside the category, a step added to each consumer. So its points 3 and 4 are named overturned whole, its top line reads *Partially superseded by ADR-113*, and its points stay as they stood. What stands is that the project's own conventions are found through the category, owned by the project and by no capability (points 1, 2 and 5).
- **No core record changes.** COR-075, COR-013, COR-052 and the records that build them stay as they are: nothing is told through the statement, and no file is kept. software-engineering's DEC-001 repeats ADR-013 points 3 and 4, in its point 2 and its deferral of aggregation, and DEC-007's edits narrow both to the project's own conventions.
- **The build** is the Task for the union under project-kit#3628: the role, the point, its companion schema and its default in software-engineering's package; the step and the order in the four definitions; the Python capability's contribution; the README; and tests that a removal override keeps a page out of the answer, and that an inert contribution or a project file that does not validate leaves the point unresolved.
- **Changesets.** software-engineering declares a `minor` change, and the Python capability a `minor` for its contribution. A contribution to a point no installed capability provides is silent, so the Python capability needs no floor on software-engineering for its page alone; a language's capability that ships `covers` or a page for a kind declares the optional floor of ADR-116 point 2 (refinement per [ADR-116](ADR-116-pages-by-kind-reach-agents.md)). The backbone and the adapter change nothing.
- **No migration.** No file a project owns changes, and nothing is renamed or removed.
