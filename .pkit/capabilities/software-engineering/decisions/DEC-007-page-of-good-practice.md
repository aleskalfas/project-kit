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

**In plain terms:** software-engineering ships one short page of good practice, and a capability for a language may ship a page for its language. The software-engineer builds to them, and the code-review panel judges by them, wherever the project's own conventions say nothing. They reach the agents by themselves wherever their capabilities are installed, and the project's own lines win wherever they speak. Each line says whether a reviewer blocks on it. A line goes onto a shipped page only where evidence shows builders get it wrong without it, or as a trial that a named run judges. A comment gives only what the code cannot show, and explanations of how the code works are generated from the code as it stands, never stored beside it.

## Context

[software-engineering:DEC-001-producer-agent-and-conventions-seam] has the software-engineer write code to the project's conventions corpus, and work by ordinary judgement where the corpus is empty (point 5). An adopting project that named no conventions showed what that judgement gives: 202 builder runs wrote about 13,500 lines of Python with short functions and a whole not written for a reader. Its files ran to thousands of lines doing many jobs. Helpers were copied between scripts, modules were loaded by their file path, names were vague, and tests asserted a document's sentences. 140 runs noted the missing conventions and followed the style they found, and a second agent-written project showed the same faults (project-kit#2658, its comments of 27 November 2026).

[software-engineering:DEC-005-floor-of-checks] has tools hold what a tool can. [software-engineering:DEC-006-development-process] names "the page of good practice that software-engineering ships" as the standard where the corpus is silent (point 7), and leaves to it practice and test design. A long corpus is no answer: the model knows the patterns and applies them inconsistently (DEC-001, Context), and each line builders follow anyway hides the lines that matter (project-kit#2658, its comment of 28 November 2026).

## Decision

**software-engineering ships a short page of good practice, and each language's capability may ship a page of its language's, which the software-engineer builds to and the code-review panel judges by wherever a project's own conventions are silent. The pages are the one home of universal opinions on how code is written, and reach the agents wherever their capabilities are installed, beneath the project's own lines, as [ADR-113](../../../../tech-docs/architecture/decisions/ADR-113-shipped-conventions-pages.md) decides. Each line is marked as one a reviewer blocks on or as advisory. A line enters a shipped page only on evidence that builders get it wrong without it, or as a trial line that a named run judges, and never where a tool of the floor holds or could hold it or an accepted record decides it. A comment is written only for what the code cannot show, and every explanation of how the code works is generated from the current code when a person asks.**

### 1. A page, its marks, and the test a line passes

- **A page of good practice** is a short document of rules for how code is written, read by the builder and the reviewers before they write or judge code. It opens with one statement of the bar the code meets, then gives each rule in one sentence.
- **Each line is marked.** *Blocking* where a break is objective and visible on a diff, such as a helper copied from another module: a reviewer blocks on it as [software-engineering:DEC-002-code-review-panel] point 3 says. *Advisory* where judging it takes judgement, such as whether a function does one job.
- **Never on a page:** a rule a tool of the page's language's floor holds, or could hold with a setting its capability ships (DEC-005 point 1), which goes into the floor's settings instead; what an accepted record decides, which a line may cite but never restates or overrides; and another page's line. The general page names no language, and where a language's floor holds one of its lines, a reviewer leaves it to the check there (DEC-002 point 4).
- **The test, for a shipped page.** A line enters on evidence that builders get its choice wrong without it: a reading of code built with no such line, or a build run without it. A line with no evidence yet enters only as a *trial line*, marked so and naming the run that judges it, such as the trial projects' builds (project-kit#3633).
- **A line leaves** once the comparison of builds with it and without it, of project-kit#3633 or project-kit#3708, shows it does not pay.

### 2. What software-engineering's page holds

- **The bar,** in one statement.
- **The faults no tool holds** that both of project-kit#2658's readings found: a function or module doing more than one job; a helper copied between modules, not kept once in a module both use; a module loaded by its file path, not by name; a name that does not say what its thing is or does; a file split only at its limit, not by its jobs as it grows; and a test asserting a document's wording, not a behaviour, advisory as DEC-006 point 8 has it.
- **Comments** (point 3) and **explanations** (point 4).
- **Test defaults,** from the same readings: a test runs on fixtures committed with it, never on live data, and one command runs every test.
- **Trial lines on the practice DEC-006 leaves to it:** a piece's riskiest path built first; a spike's code thrown away, and the piece's code written under its tests; the code a piece touches restructured within the piece once its tests pass; and a fix's first test reproducing the reported fault.

### 3. Comments say only what the code cannot

- **Written only** for a reason the code cannot show, such as why something that looks wrong is right; a suppressed check's reason, which DEC-005 point 8 asks for; a short docstring saying what a public interface is for; a licence or SPDX header; a marker that a file is generated; or a link to the specification the code implements.
- **Not written:** a comment that restates what the code does or tells its history, which the commits hold; code commented out; and a TODO that links no issue.
- **A docstring is allowed and never required,** so no reviewer blocks on a missing one. Where a language's floor enables rules on docstrings, the page defers to the floor's settings.

### 4. Explanations are generated from the current code

- **On request.** A person who wants code explained has an agent explain it from the code as it stands. Interface documentation is generated from types, signatures and their docstrings, by the tool a language's page names.
- **What is never stored** is an explanation of how code works that restates the code, whether in comments or in a document each change must bring up to date. Documentation that describes a behaviour, which changes with the code under [project-management:DEC-015-doc-update-obligations], and the architecture documents the architect keeps ([COR-024](../../../decisions/core/COR-024-critic-and-architect-agents.md)) are no such explanation, and stay as those records have them.

### 5. A language's page

- **Declared in the pages' slot** that ADR-113 defines, never in its bundle's entry in the floor's slot.
- **Only what the language adds,** on point 1's test: the form a general line takes there, and the language's own faults no tool holds. It restates no general line.

### 6. What the pages' reach must give

The pages reach the builder and the reviewers through `<project-conventions>` wherever the capabilities that ship them are installed, with no line a project writes. ADR-113 decides how, and gives:

- **One text** for the builder and every reviewer, so a reviewer judges by the text the builder followed (DEC-006 point 7).
- **Precedence.** A language's page refines the general one, and the project's own lines win wherever they speak.
- **A page dropped whole.** A project drops a shipped page by a removal override that gives its reason, and the page's text then reaches no agent.
- **Nothing left behind.** Uninstalling a capability leaves no file of the project naming its page.

### 7. One home for universal opinions on how code is written

The pages are that home. Each reviewer's definition keeps the universal failure modes of its remit, such as wrong results, leaks, races, security defects and incomplete documentation. The `code-reviewer`'s lens on code quality points to the pages and lists no opinions of its own, so a project that drops a page drops it for its builder and its reviewers alike.

### 8. A project's own page stays short

It holds the project's own choices, such as those a walking skeleton settles ([software-engineering:DEC-004-skeleton-conventions-in-corpus]), and its bar where it differs. Point 1's test guides what else enters it, and it restates no shipped page's line.

### 9. project-kit's own page is rewritten after the trials

project-kit's own conventions page is rewritten to point 8 once the trial projects have built with software-engineering's page, so that what it keeps is judged against what the shipped page gave them.

## Rationale

**Why short, with a test for each line.** A model that applies known patterns inconsistently does not apply them better from a longer page. Each line costs every builder and reviewer, so only a line builders are shown to need earns its place. A line not yet shown is worth trying only as a marked trial with the run that judges it, so it never stays by default. What a tool holds, or could, is held the same on every run (DEC-005), and a line on a page is not.

**Why each line is marked.** A reviewer blocks only on an objective failure (DEC-002 point 3). Left to each reviewer, the line between blocking and advisory would be drawn differently on each run.

**Why a shipped default, and one home.** Without one, ordinary judgement produced project-kit#2658's faults, which hold in any project, so the capability that writes code ships the page against them once. Kept outside the agents' definitions, the pages leave the definitions free of coding opinion (DEC-001 point 3). Opinions held both on the page and in a reviewer's body drift apart, and a project that dropped the page would still be judged by the body's copy.

**Why strict comments, and explanations generated.** An agent reads the code itself, so a comment that restates it tells nothing and turns false when the code changes without it. The comments allowed carry what the code cannot: a reason, a licence, a mark of generation, a source. Code commented out and an unlinked TODO are history and plans, which the commits and the tracker hold. An explanation generated from the current code cannot go stale, for the reason DEC-006 stores no run.

**Why the pages arrive by themselves, the project winning.** A page a project must name by hand reaches only the projects that already know to name it. The project's choices are its own (DEC-001), so a shipped page lies beneath them. A page dropped with its reason never reaches an agent, so a build without it is a true comparison, and the reason stays visible.

### Alternatives considered

- **Opinions in the agents' definitions.** Rejected by DEC-001 point 3.
- **A comprehensive corpus,** such as the sixteen points of project-kit#2658's comment of 27 November 2026. Rejected: most belong to the floor, and the rest enter only on point 1's test.
- **A project names a shipped page in its overlay by hand.** Rejected by the person deciding this record (Rationale).
- **A line in the project's page that replaces a shipped page.** Rejected: the shipped text would still reach the agent, beside a line asking it to be ignored.
- **The page named in the floor bundle's entry.** Rejected (ADR-113 point 1).
- **A docstring required on every public interface.** Not taken: whether code needs one is a judgement, and a reviewer would block every project lacking one.

## Implications

- **Edits to accepted records,** made in this change once this record is accepted, which accepts them (COR-066 point 5). Each holds before the pages reach the agents and after: until then the category gives no shipped page, and the agent works by ordinary judgement.
  - **DEC-001:** point 3 says the capability's own coding opinions live only in its pages of good practice, never in the body. Point 5 says the agent builds to the pages of good practice the conventions category gives it, and by ordinary judgement on a choice none settles. "Why conventions-thin" says a build without the pages is made by dropping them (point 6). Its deferred conventions content points here.
  - **DEC-002 point 4:** the pages are the one home of universal opinions on how code is written; each reviewer keeps its remit's universal failure modes, and the `code-reviewer`'s quality lens points to the pages.
  - **DEC-003:** its first aim and its bullets on the producer and the reviewers name the pages where the project's conventions are silent.
  - **DEC-004 point 2:** "In an empty corpus" becomes "Where the project's own conventions give entries no form yet", since the corpus then holds shipped pages.
  - **DEC-005:** its Implications bullet leaving a language's page undecided points here.
  - **DEC-006:** point 7, and its "Not decided here" bullets on test design and practice, point here.
- **ADR-113,** proposed beside this record, decides how the pages reach the agents, and rests on a core record proposed before it. This record is accepted with ADR-113 or after it, since point 5 declares a page in its slot.
- **The Tasks, filed under project-kit#3628,** each citing this record:
  - software-engineering's page, a new file, with the software-engineering README;
  - the Task that builds ADR-113's slot also changes the agents' definitions: the software-engineer's, the `code-reviewer`'s quality lens pointing to the pages, and each reviewer's handling of a silent corpus, with the agents README on what the category resolves to;
  - software-engineering-python's page and README, with its entry in the pages' slot;
  - in software-engineering-python, ruff's banned-api rule (TID251) set to refuse loading a module by its file path, with the refinement of [software-engineering-python:DEC-001-python-floor] point 6 that selects it;
  - software-engineering's analysis.
- **Surface change:** each Task that ships a page, an agent's definition or a setting declares its own changeset. **No migration:** no file a project has changes.
