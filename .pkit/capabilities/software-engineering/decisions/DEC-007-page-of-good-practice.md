---
id: DEC-007
title: software-engineering ships a short page of good practice, the standard wherever a project's own conventions are silent
status: proposed
date: 2026-12-02
author: Aleš Kalfas <kalfas.ales@gmail.com>
nothing-to-carry-out:
  "8": "It guides whoever writes a project's own page, and no artefact the capability ships carries it."
deferred-builds:
  "9": "once the trial projects have built with software-engineering's shipped page of good practice"
---

**In plain terms:** software-engineering ships one short page of good practice, and a capability for a language may ship one for its language. The software-engineer builds to them and the reviewers judge by them wherever the project's own conventions say nothing. Each agent reads them, when it runs, from a list software-engineering keeps and each installed language adds its page to, and the project's own lines win. A project drops a page by giving its reason. Each line says whether a reviewer blocks on it, and enters only on evidence, or as a trial a named run judges. A comment gives only what the code cannot show, and explanations of how code works are generated, never stored.

## Decision

**software-engineering ships a short page of good practice, and each language's capability may ship a page of its language's, which the software-engineer builds to and the code-review panel judges by wherever a project's own conventions are silent. The pages are the one home of universal opinions on how code is written. They reach the agents through software-engineering's point of pages, which each agent reads beside the conventions category, not through it, beneath the project's own lines, as [ADR-113](../../../../tech-docs/architecture/decisions/ADR-113-shipped-conventions-pages.md) decides. Each line is marked blocking or advisory, and enters a shipped page only on evidence that builders get it wrong without it, or as a trial line a named run judges, never where a tool of the floor holds or could hold it or an accepted record decides it. A comment is written only for what the code cannot show, and an explanation of how code works is generated from the current code when a person asks.**

### 1. A page, its marks, and the test a line passes

- **A page of good practice** is a short document of rules for how code is written. It opens with one statement of the bar the code meets, then gives each rule in one sentence.
- **Each line is marked.** *Blocking* where a break is objective and visible on a diff, such as a helper copied from another module: a reviewer blocks on it as [software-engineering:DEC-002-code-review-panel] point 3 says. *Advisory* where judging it takes judgement, such as whether a function does one job.
- **Never on a page:** a rule a tool of the language's floor holds, or could hold with a setting its capability ships ([software-engineering:DEC-005-floor-of-checks] point 1), which goes into the floor's settings; what an accepted record decides, which a line may cite but never restates; and another page's line. The general page names no language.
- **A line enters a shipped page** on evidence that builders get its choice wrong without it, from a reading of code built without it or a build run without it. Otherwise it enters only as a *trial line*, marked so and naming the run that judges it, such as the trial projects' builds (project-kit#3633).
- **A line leaves** once the comparison of builds with it and without it, of project-kit#3633 or project-kit#3708, shows it does not pay.

### 2. What software-engineering's page holds

- **The bar,** in one statement.
- **The faults no tool holds** that both of project-kit#2658's readings found: a function or module doing more than one job; a helper copied between modules, not kept once in a module both use; a module loaded by its file path, not by name; a name that does not say what its thing is or does; a file split only at its limit, not by its jobs as it grows; and a test asserting a document's wording, not a behaviour, advisory as [software-engineering:DEC-006-development-process] point 8 has it.
- **Comments** (point 3) and **explanations** (point 4).
- **Test defaults:** a test runs on fixtures committed with it, never on live data, and one command runs every test.
- **Trial lines on the practice DEC-006 leaves to it:** a piece's riskiest path built first; a spike's code thrown away, and the piece's code written under its tests; the code a piece touches restructured within the piece once its tests pass; and a fix's first test reproducing the reported fault.

### 3. Comments say only what the code cannot

- **Written only** for a reason the code cannot show, such as why something that looks wrong is right; a suppressed check's reason (DEC-005 point 8); a short docstring saying what a public interface is for; a licence or SPDX header; a marker that a file is generated; or a link to the specification the code implements.
- **Not written:** a comment that restates what the code does or tells its history; code commented out; and a TODO that links no issue.
- **A docstring is allowed and never required,** so no reviewer blocks on a missing one. Where a language's floor enables rules on docstrings, the page defers to them.

### 4. Explanations are generated from the current code

- **On request.** A person who wants code explained has an agent explain it from the code as it stands. Interface documentation is generated from types, signatures and their docstrings, by the tool a language's page names.
- **Never stored** is an explanation that restates the code, in comments or in a document each change must bring up to date. Documentation of a behaviour ([project-management:DEC-015-doc-update-obligations]) and the architect's documents ([COR-024](../../../decisions/core/COR-024-critic-and-architect-agents.md)) are no such explanation.

### 5. A language's page

- **A filler of the point of pages** (ADR-113 point 1), never declared in its bundle's entry in the floor's slot, so DEC-005 point 4 stands as it is.
- **Only what the language adds,** on point 1's test: the form a general line takes there, and the language's own faults no tool holds.

### 6. What the pages' reach must give

The builder and the reviewers read the pages through software-engineering's point of pages when they run, beside `<project-conventions>` and not through it, wherever the capabilities that ship them are installed, with no line a project writes. ADR-113 decides how, and gives:

- **One text** for the builder and every reviewer, so a reviewer judges by the text the builder followed (DEC-006 point 7).
- **Precedence.** A language's page refines the general one, and the project's own conventions win wherever they speak.
- **A page dropped or replaced whole.** A project drops a shipped page by a removal override with its reason, and its text then reaches no agent. To replace it, the project drops it the same way and writes what it wants in its own conventions.
- **Nothing left behind.** Uninstalling a capability leaves no file of the project naming its page.

### 7. One home for universal opinions on how code is written

Each reviewer's definition keeps only the universal failure modes of its remit, such as wrong results, leaks, races, security defects and incomplete documentation. The `code-reviewer`'s lens on code quality points to the pages and lists no opinions of its own, so a project that drops a page drops it for its builder and its reviewers alike.

### 8. A project's own page stays short

It holds the project's own choices, such as those a walking skeleton settles ([software-engineering:DEC-004-skeleton-conventions-in-corpus]), and its bar where it differs. Point 1's test guides what else enters it, and it restates no shipped page's line.

### 9. project-kit's own page is rewritten after the trials

project-kit's own conventions page is rewritten to point 8 once the trial projects have built with software-engineering's page, so that what it keeps is judged against what the shipped page gave them.

## Context

With no project conventions, [software-engineering:DEC-001-producer-agent-and-conventions-seam] has the software-engineer work by ordinary judgement (point 5). In an adopting project that gave 13,500 lines of Python over 202 builder runs: files of thousands of lines doing many jobs, helpers copied between scripts, modules loaded by their file path, vague names, and tests asserting a document's sentences. A second agent-written project showed the same (project-kit#2658, its comments of 27 November 2026). DEC-006 point 7 names software-engineering's page as the standard where the corpus is silent, and leaves practice and test design to it.

## Rationale

**Why short, each line tested and marked.** The model knows the patterns and applies them inconsistently (DEC-001, Context); each line costs every builder and reviewer and hides the lines that matter (project-kit#2658, its comment of 28 November 2026). A tool holds a rule the same on every run (DEC-005), and a page does not. A reviewer blocks only on an objective failure (DEC-002 point 3), and left unmarked, each run would draw that line differently.

**Why shipped, in one home, beneath the project.** project-kit#2658's faults hold in any project, and a page a project must name by hand reaches only those that know to. Opinions also kept in a reviewer's body would drift, and still judge a project that dropped the page. The project's choices are its own (DEC-001), and a page dropped with its reason reaches no agent, so a build without it is a true comparison.

**Why strict comments.** An agent reads the code itself, so a comment that restates it tells nothing and turns false when the code changes. History and plans live in the commits and the tracker.

### Alternatives considered

- **Opinions in the agents' definitions.** Rejected by DEC-001 point 3.
- **A comprehensive corpus,** such as the sixteen points of project-kit#2658's comment of 27 November 2026. Rejected: most belong to the floor, and the rest enter only on point 1's test.
- **A project names a shipped page in its overlay by hand.** Rejected by the person deciding this record.
- **The pages given through `<project-conventions>`, or named in the floor bundle's entry.** Rejected (ADR-113).
- **A line in the project's page asking that a shipped page be ignored.** Rejected: the shipped text would still reach the agent.
- **A docstring required on every public interface.** Not taken: whether code needs one is a judgement.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record, which accepts them (COR-066 point 5). Each holds before the point of pages is built and after, since until then no shipped page reaches the agents.
  - **DEC-001:** point 3 keeps the capability's coding opinions in its pages, read through the point of pages, never in the body; point 5 has the agent build to them, and by ordinary judgement where none settles a choice.
  - **DEC-002 point 4:** the pages, read through the point of pages, are the one home of universal opinions on how code is written, and the `code-reviewer`'s quality lens points to them.
  - **DEC-003's aims, DEC-005's Implications, and DEC-006 point 7 and its "Not decided here" items** name the pages where the project's conventions are silent, or point here.
- **ADR-113,** proposed beside this record, decides how the pages reach the agents. This record is accepted with it or after it.
- **The Tasks, filed under project-kit#3628,** each citing this record:
  - software-engineering's page, with the software-engineering README;
  - ADR-113's build: the point of pages with its schema and default, and the agents' reading of it, a step in the software-engineer's and the three reviewers' definitions, with the `code-reviewer`'s quality lens pointing to the pages;
  - software-engineering-python's page and README, with its contribution to the point;
  - ruff's banned-api rule (TID251) in software-engineering-python, refusing a module loaded by its file path, with the refinement of [software-engineering-python:DEC-001-python-floor] point 6;
  - software-engineering's analysis.
- **Surface change:** each Task declares its own changeset. **No migration:** no file a project has changes.
