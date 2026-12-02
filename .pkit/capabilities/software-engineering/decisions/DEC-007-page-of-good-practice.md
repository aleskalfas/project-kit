---
id: DEC-007
title: software-engineering ships a short page of good practice, the standard wherever a project's own conventions are silent
status: proposed
date: 2026-12-02
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** software-engineering ships one short page of good practice, and a capability for a language may ship a page for its language. The software-engineer builds to them, and the code-review panel judges by them, wherever the project's own conventions say nothing. They reach the agents the way the project's conventions do, and the project's own page wins wherever it speaks. A line goes onto any page only where evidence shows builders get it wrong without it. A comment gives only a reason the code cannot show, a suppressed check's reason, or a public interface's short docstring. Explanations of the code are generated from the code as it stands, never stored in it.

## Context

[software-engineering:DEC-001-producer-agent-and-conventions-seam] has the software-engineer write code to the project's conventions corpus, and work by ordinary judgement where the corpus is empty (point 5). An adopting project that named no conventions showed what that judgement gives: 202 builder runs wrote about 13,500 lines of Python with short functions and a whole not written for a reader. Its files ran to thousands of lines doing many jobs. Helpers were copied between scripts, modules were loaded by their file path, names were vague, and tests asserted a document's sentences. 140 runs noted the missing conventions and followed the style they found, and a second agent-written project showed the same faults (project-kit#2658, its comments of 27 November 2026).

[software-engineering:DEC-005-floor-of-checks] has tools hold what a tool can. [software-engineering:DEC-006-development-process] names "the page of good practice that software-engineering ships" as the standard where the corpus is silent (point 7), and leaves to it practice and test design. A long corpus is no answer: the model knows the patterns and applies them inconsistently (DEC-001, Context), and each line builders follow anyway hides the lines that matter (project-kit#2658, its comment of 28 November 2026).

## Decision

**software-engineering ships a short page of good practice, and each language's capability may ship a page of its language's, which the software-engineer builds to and the code-review panel judges by wherever a project's own conventions are silent. The pages reach both through the conventions corpus, beneath the project's own entries. A line enters any page, a project's own included, only where evidence shows builders get it wrong without it and no tool or accepted record holds it already. A comment is written only for a reason the code cannot show, a suppressed check's reason, or a public interface's short docstring, and every other explanation of the code is generated from the current code when a person asks.**

### 1. A page, and the test a line passes

- **A page of good practice** is a short document of rules for how code is written, read by the agents before they write or judge code. It opens with one statement of the bar the code meets, then gives each rule in one sentence a builder can follow and a reviewer can check against a diff.
- **The test.** A line enters only where evidence shows builders get its choice wrong without it: a reading of code builders wrote with no such line, or a build run without it.
- **Never on a page:** what a tool of the floor holds (DEC-005 point 1), what an accepted record decides, which the page cites, and another page's line.
- **A line leaves** once a measure shows builders do as well without it.

### 2. What software-engineering's page holds

- **The bar,** in one statement.
- **The faults no tool holds** that project-kit#2658's readings found: a function or module doing more than one job; a helper copied between modules, not kept once in a module both use; a module loaded by its file path, not by name; a name that does not say what its thing is or does; a file split only at its limit, not by its jobs as it grows; and a test asserting a document's wording, not a behaviour.
- **Comments** (point 3) and **explanations** (point 4).
- **The practice DEC-006 leaves to it:** a piece's riskiest path built first; a spike that answers one question, its code thrown away; the code a piece touches restructured within the piece once its tests pass; and a fix's test written as the fault's reproduction, which DEC-006 point 5 sees failing at the base.
- **A few test defaults,** where a project's page is silent: a test runs on fixtures committed with it, never on live data, and one command runs every test.

The trial projects' builds (project-kit#3633) hold these first lines to point 1's test.

### 3. Comments say only what the code cannot

- **Written only** for a reason the code cannot show, such as why something that looks wrong is right; for a suppressed check's reason, which DEC-005 point 8 asks for; or as a short docstring saying what a public interface is for.
- **Never written** to restate what the code does or to tell its history, which the commits hold.
- **No docstring is required,** so the page declares no duty to document that a reviewer could block on.

### 4. Explanations are generated from the current code

A person who wants code explained has an agent explain it from the code as it stands. Interface documentation is generated from types, signatures and their docstrings, by the tool a language's page names. Neither is stored as comments, nor as a document each change must bring up to date.

### 5. A language's page

- **Shipped with its bundle.** A capability for a language may ship a page of its language's practice, named in the entry its bundle adds to the floor's slot (DEC-005 point 4). The floor's check does not read the name.
- **Only what the language adds,** on point 1's test: the form the general lines take there, such as a real package for Python rather than a patched import path, and its own faults no tool holds.
- **Read where it applies:** by the builder and the reviewers, for the languages whose files the piece or the change touches.

### 6. The pages reach the agents through the conventions corpus

- **One category.** `<project-conventions>` resolves to the shipped pages, software-engineering's and each installed language's, followed by the project's own entries: the union of sources [ADR-013](../../../../tech-docs/architecture/decisions/ADR-013-conventions-discovery-seam.md) points 3 and 4 foresaw. A project that names nothing gets the shipped pages alone. No agent's declaration or read changes.
- **The project's page wins.** Where it speaks to a choice a shipped page makes, its line holds. It replaces a shipped page whole with one line naming it.
- **One text for builder and reviewers,** so a reviewer judges by the text the builder followed (DEC-006 point 7), and blocks as [software-engineering:DEC-002-code-review-panel] point 3 says: on an objective break, and as advisory on a judgement.
- **Nothing left behind.** Uninstalling a capability takes its page out of the union, and no file of the project's names it.
- **How the backbone composes the union** is for an architecture record, which takes up ADR-013 point 4.

### 7. A project's own page stays short

It holds the project's own choices, such as those a walking skeleton settles ([software-engineering:DEC-004-skeleton-conventions-in-corpus]), and its bar where it differs. A line of practice enters only on point 1's test, and no shipped page's line is restated.

## Rationale

**Why short, with a test for each line.** A model that applies known patterns inconsistently does not apply them better from a longer page. Each line costs every builder and reviewer, so only a line builders are shown to need earns its place; the rest is left to the tools, the records and judgement.

**Why a shipped default.** Without one, ordinary judgement produced project-kit#2658's faults, which hold in any project, so the capability that writes code ships the page against them once. The page stays outside the agent's definition and reaches it through the corpus, so the definition holds no coding opinion (DEC-001 point 3), and a build without the page is still possible through a project page that replaces it.

**Why strict comments, and explanations generated.** An agent reads the code itself, so a comment that restates it tells nothing and turns false when the code changes without it; the commits hold the history. Only what the code cannot say is worth keeping beside it. An explanation generated from the current code cannot go stale, for the reason DEC-006 stores no run.

**Why through the category, with the project winning.** ADR-013 shaped the category so that a new source changes only what it resolves to. One read gives builder and reviewers the same text, and nothing lingers in the project when a capability goes. The project's choices are its own (DEC-001), so a shipped page lies beneath them. A language's page rides on the one entry its capability already brings (DEC-005 point 4), so it arrives only where its language is installed.

### Alternatives considered

- **Opinions in the agent's definition.** Rejected by DEC-001 point 3.
- **A comprehensive corpus,** such as the sixteen points of project-kit#2658's comment of 27 November 2026. Rejected: most belong to the floor, and the rest enter only on point 1's test.
- **Shipped pages only where a project names no conventions.** Not taken: a project with its own page would lose every line it did not copy, and a language page installed later would never reach it.
- **The default written into the overlay at install, with a mark** ([ADR-088](../../../../tech-docs/architecture/decisions/ADR-088-capability-default-write-paths.md)). Not taken: the line would name a path in the capability's folder, which uninstall removes while the line stays.
- **A docstring required on every public interface.** Not taken: whether code needs one is a judgement, and a reviewer would block every project lacking one.

## Implications

- **Edits to accepted records,** made in this change once this record is accepted, which accepts them (COR-066 point 5):
  - **DEC-001:** point 3 says the capability's own coding opinions live in its pages of good practice, reached through the category, never in the body. Point 5 says that where the project names no conventions, the agent says so and builds to the shipped pages, using ordinary judgement only on a choice no page settles. "Why conventions-thin" says a build without the pages is made through a project page that replaces them. Its Implications no longer defer the shipped content.
  - **DEC-002 point 4:** each reviewer reads the shipped pages through the same category, and judges by the text the builder followed.
  - **DEC-003:** its first aim and its bullets on the producer and the reviewers name the page of good practice where the project's conventions are silent.
  - **DEC-005 point 4:** a bundle's entry may also name its language's page, which the check does not read. Its Implications bullet leaving the page undecided points here.
  - **DEC-006:** point 7, and its "Not decided here" bullets on test design and practice, point here.
- **An architecture record** decides how the backbone composes point 6's union, takes up ADR-013 point 4, and makes ADR-013's edits. The union is built only once it is accepted.
- **Texts the building Tasks change,** each citing this record: software-engineering's page, a new file; the four agents' definitions where they handle an empty or silent corpus; the software-engineering README; the slot's companion schema and the Python bundle's entry; software-engineering-python's page and README; the agents README on what the category resolves to; and software-engineering's analysis.
- **The Tasks that write the pages,** filed under project-kit#3628: software-engineering's page, with the definitions and the README; the Python page, with its bundle's entry; and the union, after its architecture record. A project's own page, project-kit's among them, is rewritten to point 7 once the trial projects have built with the shipped page (project-kit#3633).
- **Surface change:** each Task that ships a page, an agent's definition or the schema declares its own changeset. **No migration:** no file a project has changes.
