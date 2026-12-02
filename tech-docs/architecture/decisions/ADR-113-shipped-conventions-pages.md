---
id: ADR-113
title: Shipped pages of good practice are composed into the conventions category, beneath the project's own
status: proposed
date: 2026-12-03
author: Aleš Kalfas <kalfas.ales@gmail.com>
takes-up:
  - "ADR-013#4"
---

**In plain terms:** software-engineering ships a page of good practice, and a capability for a language may ship one for its language ([software-engineering:DEC-007-page-of-good-practice]). This record decides how the pages reach the builder and the reviewers with nobody naming them. Each capability declares its page in a slot that software-engineering defines. Whenever the installed capabilities may have changed, the backbone writes the pages the slot resolves to into a file of its own. The deploy then tells each agent that reads the conventions category those pages first, the general page before each language's, and the project's own entries after them. Where two speak to one choice, the later one holds. A project drops a shipped page with a removal override and its reason, and its text never reaches an agent. Uninstalling a capability writes the file again without its page, so nothing of it stays. Nothing is ever written into the project's overlay. This rests on a core record, proposed first, that lets a slot add values to a category agents read.

## Context

DEC-007, proposed beside this record, has the pages reach the agents through `<project-conventions>`, beneath the project's own entries, and leaves the mechanism to an architecture record. [ADR-013](ADR-013-conventions-discovery-seam.md) shaped that category so that a second source of conventions changes only what it resolves to (point 3), and deferred the union of sources until a second source appeared (point 4). The shipped pages are that source.

The person deciding DEC-007 refused an interim in which a project names a shipped page in its overlay by hand. The pages reach the agents wherever the capabilities that ship them are installed, and only there.

Two accepted rules close the obvious routes. The statement that tells a running agent its values is made from its definition and the overlay alone ([COR-075](../../../.pkit/decisions/core/COR-075-agent-told-overlay.md) point 2), so a value from anywhere else needs a core change. And the overlay is the project's file: a capability writes a default into it only on a line the project has not set, and never a path into the capability's own folder ([ADR-088](ADR-088-capability-default-write-paths.md) points 3 and 4).

## Decision

**Each capability declares its page of good practice in a slot software-engineering defines, which composes `<project-conventions>`. The backbone writes what the slot resolves to into a file of its own, and the deploy tells each agent that reads the category those pages first, software-engineering's before each language's, then what the overlay gives, the later holding where two speak to one choice. A project drops a page by a removal override with its reason, uninstall leaves nothing, and nothing is written into the overlay.**

### 1. A slot declares the pages

- **The point** is `pkit::good-practice:pages`, a data point under a role software-engineering provides ([COR-052](../../../.pkit/decisions/core/COR-052-slots.md)). Its declaration names the one category it *composes*, `project-conventions`, in a key `composes`.
- **An entry** is one capability's page: its id is the capability's name, and its `page` is the page's path inside that capability's folder. software-engineering's own page is the point's default, always included.
- **Additive, and inert `fallback`.** A page leaves only through a removal override with its reason. A filler that cannot answer, such as one targeting an older version of the point, drops out with a warning naming it, and the other pages still reach the agents.
- **Data only.** Every filler gives its entries as a value, never through a command, so what the point resolves to depends on the tree's files alone.
- **The project's file for the point holds removal overrides only.** Its companion schema admits no project entry: the project's own pages reach the category through its overlay.

The pages do not ride in the floor's slot ([software-engineering:DEC-005-floor-of-checks] point 4). There a page could leave only with its bundle's checks, and a broken page would fail the floor, whose inert policy is `fail`.

### 2. The backbone writes the composition

- **The composition** is a file the backbone owns, `.pkit/agents/composed.json`. It maps each composed category to the list of its composed values: each page's path in the repository, software-engineering's first, then the others in the order of their ids.
- **Derivable state,** as the capabilities' rules index is ([ADR-076](ADR-076-capability-rules-index.md)). First install, sync and each transition write it, and so do a capability's install, register, upgrade and uninstall, each before it deploys. It is committed with the rest of `.pkit/`.
- **Out of date is an error.** Where the file differs from what the slot resolves to now, validation reports an error naming `pkit sync`. So a removal override added without a sync is caught before a page it drops reaches an agent.
- **Where the point does not resolve,** such as over a project file that does not validate, the writer leaves the file as it is and says why. An absent file composes nothing.

### 3. The agent is told the composed values first, then the overlay's

- **The value** an agent is given for a composed category is its composed values, then what the overlay gives that agent: its override where it has one, else the top-level value. It is `null` only where neither gives anything, and `[]` only where the overlay gives `[]` and nothing is composed.
- **One reader.** The overlay's reader ([ADR-110](ADR-110-overlay-statement-deploy.md) point 1) reads the composition from the same tree, by the same rules, and computes the stated mapping from both. A composition that does not read is answered as an overlay that does not read.
- **Reads only.** Composed values reach an agent only where its definition names the category in `reads.patterns` alone, as an optional read ([ADR-052](ADR-052-optional-read-category-empty-tolerance.md)). Validation refuses a slot that composes a category any definition names in another field.
- **The rest follows from the mapping.** The mark records the mapping as stated, composed values included. A kept copy and a copy out of date are judged against what the overlay and the composition give now. A run at a pinned commit reads both at that commit, so the runner states what the deploy states.

For example, a project that installed software-engineering and its Python capability, and whose overlay names `docs/conventions.md`, tells its builder and its reviewers three pages, in this order: software-engineering's, Python's, then `docs/conventions.md`.

### 4. The order is the precedence

Where two listed pages speak to one choice, the later one holds. So a language's page refines the general page, and the project's own lines win wherever they speak. The definitions of the agents that read the category say so. The builder and the reviewers read one list from one tree, so a reviewer judges by the text the builder followed.

### 5. A project drops a page with a reason

- **A removal override** in the project's file for the point names the page's id and the reason. The composition leaves the page out, so no statement lists it and no agent reads its text. The status report shows the removal with its reason.
- **For the whole project.** An agent's override in the overlay replaces the overlay's value, never the composed values.
- **To replace a page,** the project removes it with its reason and names its own page in the overlay.

### 6. Uninstall leaves nothing

Uninstalling a capability takes its entry out of the slot, then writes the composition again and deploys, so no file and no deployed copy names its page. The uninstall's scan for references to the capability's files does not read the composition. A removal override the project wrote names the page's id, never its path, and stays the project's.

## Rationale

**Why compose, rather than write the pages into the overlay.** The pages are the capabilities' files, so they should come and go with the capabilities, and composition keeps them out of every file the project owns. Written into the overlay, they fail where they matter most: a project with conventions of its own has set the category's line, and a writer leaves such a line alone (ADR-088 point 4). Reaching those projects would make the project and the writers share one value, which no file allows ([COR-001](../../../.pkit/decisions/core/COR-001-content-mechanisms.md)). The line would also name a path into the capability's folder, which uninstall removes while the line stays, and a dropped page would come back at the next write unless a second mark, beside the slot's removal overrides, recorded the refusal. That route keeps COR-075 as it is, but needs core changes of its own, to how a capability's defaults are written and how uninstall treats them.

**Why a file the backbone writes.** The deploy's resolver and the runner work where the backbone's code cannot be loaded, and a run reads the definition and the overlay at a pinned commit or at the default branch's head (ADR-110). A file in the tree is there at every commit they read. So the deploy, the runner and the reports compute one mapping with one reader, and the backbone's own resolution reads the slot, once.

**Why a slot.** It brings what was asked: a page reaches every project that installs its capability, leaves with it, and leaves before then only by a removal override with its reason (COR-052 point 3). The status report shows each removal. Additive, since a page that leaves in silence defeats its point. `fallback`, since the pages guide judgement and nothing refuses on the slot's value. A language capability behind the point's version should not keep every agent that reads the category from deploying.

**Why the order carries the precedence.** The statement gives a category a list, and its form stays as it is. An order says what a field on each entry would say, and every agent reads it alike.

**Why reads only.** A composed value is given by install, with no answer from the project. A page to read costs the project nothing, while a grant to write is the project's to give ([COR-073](../../../.pkit/decisions/core/COR-073-capability-grant-defaults.md)).

### Alternatives considered

- **The shipped paths written into the overlay with a mark** (ADR-088). Rejected, for the reasons above.
- **The page named in the floor bundle's entry.** Rejected (point 1).
- **The backbone resolves the slot at each deploy, and passes the values in.** Rejected: a run reads its definition at a pinned commit or the default branch's head, so the backbone would resolve the slot at that tree, and the runner's contract would carry the values.
- **The resolver resolves the slot itself.** Rejected: a second reading of slots beside the backbone's, the kind of copy ADR-110 removed for the overlay.
- **The agent asks a command for the pages when it runs.** Rejected: the search COR-075 removed.
- **A category of its own for the shipped pages.** Rejected: every reading agent's declaration would change, where ADR-013 shaped `<project-conventions>` so that a new source changes only what it resolves to.
- **Inert policy `fail`.** Not taken (Rationale).

## Implications

- **A core record comes first.** This record changes what COR-075 point 2 decides: the mapping becomes a function of the definition, the overlay and a file of composed values core keeps in the tree. That change is proposed as a core record, "A slot may compose a category agents read" (COR-077), whose Implications edit COR-075 points 1, 2, 6, 7 and 9, COR-013 point 5 and COR-052 point 1. It is accepted before this record, and nothing is built on either until both are.
- **Edits to accepted records,** made in this change once this record is accepted, which accepts them (COR-066 point 5). Each takes a pointer to this record:
  - **ADR-013 point 2** says the project's corpus stays capability-independent, and that the pages installed capabilities ship are composed beneath it from a file the backbone writes, never from the overlay.
  - **ADR-013 point 3** says the category resolves to the composed pages, then the adopter's locations.
  - **ADR-013 point 4** says the aggregation is the slot that composes the category, with no `depends_on` between capabilities.
  - **ADR-013 point 5** says the project's corpus is the project's prose, and what the composed pages say is DEC-007's.
  - **ADR-013's Implications** say the reviewers read the same composed list as the producer, and that the aggregation is built.
  - **ADR-110 point 1** says what an agent is given for a composed category, and that the module reads the composition from the same tree by the same rules.
  - **ADR-110 point 2** words the statement for values that come from installed capabilities as well as the overlay.
  - **ADR-110 points 5 and 6** judge a kept copy and a copy out of date against the overlay and the composition, and have a confined run read both at its commit. Point 4 needs no edit, since the mark records the mapping as stated.
  - **ADR-087 point 4** keeps a copy only where its recorded mapping is what the overlay and the composition give now.
  - **ADR-066 point 3** says the values the overlay and the composition give reach the run in its statement.
  - **ADR-052 point 3** says composed values resolve whether or not the overlay defines the category, and only an undefined category with nothing composed is dropped.
  - **ADR-065 point 11** lists the composition among the derivable state, with its writers.
- **DEC-007 is revised by its author** to cite this record: its point 5 declares a language's page in this slot, not in the floor bundle's entry, and its point 6 replaces a shipped page by a removal override with its reason. Its drafted edit to DEC-005 point 4 is then not made.
- **The build** is the Task for the union under project-kit#3628. Its body names the code, the four agents' definitions, which state point 4's reading, the documents and the tests.
- **Changesets.** The backbone declares a `minor` change. The `claude-code` adapter declares a `minor`, with a `requires_backbone` of this release. software-engineering declares a `minor` for the slot and its page, with the same floor. The Python capability declares its entry.
- **No migration.** No file a project owns changes. The composition is new derivable state, which the next sync writes before it deploys every copy again.
