---
id: DEC-007
title: software-engineering ships a page of good practice, the standard wherever a project's own conventions are silent
status: accepted
date: 2026-12-02
author: Aleš Kalfas <kalfas.ales@gmail.com>
nothing-to-carry-out:
  "8": "It guides whoever writes a project's own page, and no artefact the capability ships carries it."
---

*Partially superseded by [software-engineering:DEC-009-structure-lines-block], [software-engineering:DEC-010-design-before-code], [software-engineering:DEC-011-comments-that-restate-block], [software-engineering:DEC-013-pages-by-kind-of-software] and [software-engineering:DEC-018-what-the-task-leaves-unsaid].* DEC-010 overturns point 1's "*advisory* where judging it takes judgement" and its "A blocking line enters only on evidence", for the line of its point 7. DEC-011 overturns point 1's "*advisory* where judging it takes judgement", for the comment line of its point 1. DEC-013 overturns point 1's "A blocking line enters only on evidence", for the Security lines of a kind's page and of a language's page for a kind, which its point 12 marks with no evidence asked; and point 6's "with no line a project writes", for pages for kinds, which reach the agents only where the project declares the kind, through the one answer [pkit:ADR-116] decides (DEC-013 point 2). DEC-018 overturns point 1's "*advisory* where judging it takes judgement", for the line of its point 2. Each passage stays as it stood.

**In plain terms:** software-engineering ships a general page of good practice and a page for each kind of software, such as a command-line tool, and a capability for a language may ship one for its language and one for each kind in it (refinement per [software-engineering:DEC-013-pages-by-kind-of-software] point 1). The software-engineer builds to them and the reviewers judge by them where the project's own conventions say nothing. Each agent reads them, when it runs, from the *point of pages*: a list software-engineering keeps of the shipped pages, to which each installed language's capability adds its page ([ADR-113](../../../../tech-docs/architecture/decisions/ADR-113-shipped-conventions-pages.md)). A kind's page reaches a project only where the project declares that kind, and binds only on that kind's files (refinement per [software-engineering:DEC-013-pages-by-kind-of-software] points 3 and 6). A project drops a page with its reason. Each line says whether a reviewer blocks on it. An established practice enters as an advisory line on its standing, because it is widely established, and any other line on evidence or as a trial. A comment gives only what the code cannot show.

## Decision

**software-engineering ships pages of good practice, and a language's capability may ship its own, and the builder and the reviewers read them through the point of pages where a project's own conventions are silent, each line marked, an established practice entering as an advisory line on its standing and any other line on evidence or as a trial.** (refinement per [software-engineering:DEC-013-pages-by-kind-of-software] point 1)

### 1. A page, its marks, and the test a line passes

- **A page of good practice** is a document of rules for how code is written, opening with one statement of the bar the code meets, and on the general page with the rank of the codebase's own patterns among its lines, then giving each rule in one sentence that ends with its name in brackets: the common name of the practice it states where it has one, and otherwise a short name for what it holds that no other line of the page uses. A line of a language's page ends as point 5 says. No number caps its length: the test a line passes keeps it lean (refinement per [software-engineering:DEC-008-senior-engineer-method] points 3 and 4).
- **Each line is marked:** *blocking* where a break is objective and visible on a diff, such as a helper copied from another module, so a reviewer blocks on it ([software-engineering:DEC-002-code-review-panel] point 3); *advisory* where judging it takes judgement, such as whether a function does one job. The general page's Security section carries no marks, and opens by saying that the security-reviewer's definition decides which breaks block (refinement per [software-engineering:DEC-008-senior-engineer-method] point 4).
- **A page may also ask questions,** in a section of their own, which the short design of a piece answers. A question is no rule, so it carries no mark and no name in brackets. It enters as an advisory line does (refinement per [software-engineering:DEC-022-page-looked-at-in-browser]).
- **Never on a page:** a rule a tool of the language's floor holds, or could hold with a setting its capability ships ([software-engineering:DEC-005-floor-of-checks] point 1), which goes into the floor's settings, and on the project's own page, a rule a tool holds with a setting the project has written; what an accepted record decides, which a line may cite but never restates; another page's line; a catalogue of patterns; a matter of taste no one can check on a design or a diff; and a contract of which module may import which. The general page names no language, and keeps a line one language's floor holds, written for any language, for the languages whose floor does not, such as a module loaded by its path, which the Python floor is to hold for its loaders (refinement per [software-engineering:DEC-008-senior-engineer-method] point 5).
- **A line enters a shipped page,** a language's among them, on evidence that builders get its choice wrong without it, from a reading of code built without it or a build run without it; or, as an advisory line, on its standing as an established practice that bears on the page's bar or on a fault project-kit#2658 shows, named by its common name and written as a check on a design or a diff, practices that pull against each other entering as one line that names what selects between them (refinement per [software-engineering:DEC-008-senior-engineer-method] point 5). A blocking line enters only on evidence. Otherwise it enters only as a *trial line*, listed in the issue of the run that judges it, such as a comparison of builds with the line and without it (project-kit#3633, project-kit#3708). The page carries no mark of a trial line. Any line leaves once such a comparison shows it does not pay, one that entered on its standing too.

### 2. What software-engineering's page holds

- **The core principles of modular, extensible code that holds up in use,** as a checklist the builder works to and the reviewers judge by, each entering by point 1 (refinement per [software-engineering:DEC-008-senior-engineer-method] point 4).
- **The faults no tool holds** that both of project-kit#2658's readings found: a function or module doing more than one job; a helper copied between modules, not kept once in a module both use; a module loaded by its file path, not by name; a name that does not say what its thing is or does; a file split only at its limit, not by its jobs as it grows; and a test asserting a document's wording, not a behaviour, advisory as [software-engineering:DEC-006-development-process] point 8 has it.
- **Comments** (point 3), and a test running on fixtures committed with it, never on live data.
- **Trial lines:** one command runs every test; explanations (point 4); and the practice DEC-006 leaves to the page: a piece's riskiest path built first; a spike's code thrown away, and the piece's code written under its tests; the code a piece touches restructured within the piece, only under tests that pass, before the change where the code resists it and once the piece's tests pass (refinement per [software-engineering:DEC-008-senior-engineer-method]); and a fix's first test reproducing the reported fault.

### 3. Comments say only what the code cannot

- **Written only** for what the code cannot show: why something that looks wrong is right; a suppressed check's reason (DEC-005 point 8); a short docstring saying what a public interface is for; a licence or SPDX header; a generated file's marker; or a link to the specification the code implements.
- **Not written:** a comment that restates what the code does or tells its history; code commented out; and a TODO that links no issue.
- **A docstring is allowed and never required,** so no reviewer blocks on a missing one, save where a language's floor enables rules on docstrings.

### 4. Explanations are generated from the current code

- **On request.** A person who wants code explained has an agent explain it from the code as it stands, and interface documentation is generated from types, signatures and docstrings by the tool a language's page names.
- **Never stored:** an explanation that restates the code, in comments or in a document each change must bring up to date. Documentation of a behaviour ([project-management:DEC-015-doc-update-obligations]) and the architect's documents ([COR-024](../../../decisions/core/COR-024-critic-and-architect-agents.md)) are no such explanation.

### 5. A language's page

It holds only what the language adds, on point 1's test: the form a general line takes there, ending with that general line's name in brackets, and the language's own faults no tool holds, each ending with a bracket that says the fault is the language's own and names it. It holds only what holds for every kind of software in its language, and its practice for one kind goes in a page of its own for that kind (refinement per [software-engineering:DEC-013-pages-by-kind-of-software] point 7). It reaches the agents as ADR-113 and ADR-116 decide, so DEC-005 point 4 stands as it is.

### 6. What the pages' reach must give

How the pages reach the agents is ADR-113's and ADR-116's (refinement per [software-engineering:DEC-013-pages-by-kind-of-software] point 3), and it must give: one text for the builder and every reviewer (DEC-006 point 7), wherever the capabilities that ship the pages are installed, with no line a project writes; a language's page refining the general one, and the project's own conventions winning where they speak; a page dropped or replaced only whole, by a removal override with its reason, after which its text reaches no agent; and nothing left behind when a capability is uninstalled.

### 7. One home for universal opinions on how code is written

Each reviewer's definition keeps only the universal failure modes of its remit, such as wrong results, leaks and security defects. The `code-reviewer`'s lens on code quality points to the pages and lists no opinions of its own, so a project that drops a page drops it for its builder and reviewers alike. The general page's Security section is what a builder does to avoid the defect classes the security-reviewer's definition blocks on; that reviewer judges it, and the `code-reviewer`'s lens leaves it to that reviewer, so one defect draws one block (refinement per [software-engineering:DEC-008-senior-engineer-method] point 4). A kind's page, and a language's page for a kind, give their lines to the `code-reviewer` and the `security-reviewer` as the general page gives its own. A kind's page ships a Security line on a defect class the security-reviewer's definition lacks only in the change that adds the class to it, and a language's page for a kind only on a class the definition holds (refinement per [software-engineering:DEC-013-pages-by-kind-of-software] point 12). One line of the general page is on a wrong result, for a case the task leaves out, beside the failure modes the `code-reviewer`'s definition keeps (refinement per [software-engineering:DEC-018-what-the-task-leaves-unsaid] points 2 and 3).

### 8. A project's own page stays short

It holds the project's own choices, such as those a walking skeleton settles ([software-engineering:DEC-004-skeleton-conventions-in-corpus]), and its bar where it differs. Point 1's test guides what else enters it, and it restates no shipped page's line.

## Context

With no project conventions, [software-engineering:DEC-001-producer-agent-and-conventions-seam] has the software-engineer work by ordinary judgement (point 5). In one adopting project, 202 builder runs gave 13,500 lines of Python with files of thousands of lines doing many jobs, helpers copied between scripts, modules loaded by their file path, vague names, and tests asserting a document's sentences. A second agent-written project showed the same, with tests reading live data, and both restated the code in comments (project-kit#2658, its comments of 27 November 2026). DEC-006 makes software-engineering's page the standard where the corpus is silent (point 7), and leaves practice and test design to it.

## Rationale

**Why each line tested and marked.** The model knows the patterns and applies them inconsistently (DEC-001, Context), and each line costs every builder and reviewer and hides the lines that matter (project-kit#2658, its comment of 28 November 2026), so a line enters only on point 1's test, and that test, not a number, keeps a page lean. A tool holds a rule the same on every run (DEC-005); a page does not. Unmarked, each run would draw the line between blocking and advisory differently (DEC-002 point 3).

**Why shipped, in one home, beneath the project.** project-kit#2658's faults hold in any project, and a page a project must name by hand reaches only those that know to. Opinions also kept in a reviewer's body would drift, and still judge a project that dropped the page. The project's choices are its own (DEC-001), and a dropped page reaches no agent, so a build without it is a true comparison.

**Why strict comments.** An agent reads the code itself, so a comment that restates it tells nothing and turns false when the code changes. History and plans live in the commits and the tracker.

### Alternatives considered

- **A comprehensive corpus,** such as the sixteen points of project-kit#2658's comment of 27 November 2026, or a catalogue of patterns. Rejected: most of the sixteen belong to the floor, a catalogue costs every reader what the model already knows, and the rest enter only on point 1's test.
- **A project names a shipped page in its overlay by hand.** Rejected by the person deciding this record.
- **A line in the project's page asking that a shipped page be ignored.** Rejected: the shipped text would still reach the agent.
- **A docstring required on every public interface.** Not taken: whether code needs one is a judgement.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record (COR-066 point 5), each holding before the point of pages is built, when no page reaches the agents, and after:
  - **DEC-001:** point 2's last clause, and the conventions content, their aggregation and the last sentence of its Implications' "Deferred" item, narrowed to the project's own conventions, the pages reaching the agent through the point of pages; point 3 keeps the capability's coding opinions in the pages, never the body; point 5 has the agent build to them, and by ordinary judgement where none settles a choice; and its Rationale's "Why conventions-thin" compares a build with the pages to one without by dropping them.
  - **DEC-002 point 4:** the pages are the one home of universal opinions on how code is written, and the `code-reviewer`'s quality lens points to them.
  - **DEC-003:** its first aim, and its third and sixth bullets, name the pages where the project's conventions are silent.
  - **DEC-005 Implications, "A language's page of good practice is not decided here":** points here.
  - **DEC-006 point 7, "To the project's standard", and its "Not decided here" items "Test design" and "Practice":** name the pages, or point here.
- **ADR-113,** proposed beside this record, is accepted with it or before it.
- **The Tasks, filed under project-kit#3628,** each citing this record: software-engineering's page and README; ADR-113's build, with the `code-reviewer`'s quality lens pointing to the pages; software-engineering-python's page and README, with its contribution to the point; ruff's banned-api rule (TID251) there, refusing a module loaded by its file path, refining [software-engineering-python:DEC-001-python-floor] point 6; and software-engineering's analysis.
- **Surface change:** each Task declares its own changeset. **No migration:** no file a project has changes.
