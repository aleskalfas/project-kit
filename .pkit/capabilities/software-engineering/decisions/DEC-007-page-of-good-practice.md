---
id: DEC-007
title: software-engineering ships a short page of good practice, the standard wherever a project's own conventions are silent
status: proposed
date: 2026-12-02
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** software-engineering ships one short page of good practice, and a capability for a language may ship a page for its language. The software-engineer builds to them and the code-review panel judges by them, wherever the project's own conventions say nothing. They reach the agents the way the project's conventions do, so a project that names no conventions gets them, and a project's own page wins wherever it speaks. A line goes onto a page only where evidence shows that builders get it wrong without it. A comment is written only to give a reason the code cannot show, the reason a check is suppressed, or a short docstring on a public interface. A person who wants the code explained has the explanation generated from the code as it stands, never stored in it.

## Context

[software-engineering:DEC-001-producer-agent-and-conventions-seam] has the software-engineer write code to the project's conventions corpus, and keeps coding opinions out of its definition. Where the corpus is empty, it works by ordinary judgement (point 5). An adopting project that named no conventions showed what that judgement gives. Over ten days, 202 builder runs wrote about 13,500 lines of Python whose functions were short and whose whole was not written for a reader: files of thousands of lines doing many jobs, helpers copied between scripts and drifting apart, modules loaded by their file path, vague names, and tests that asserted a document's sentences. 140 runs noted that the project had no conventions, and followed the style they found. A second agent-written project, read apart, showed the same faults (project-kit#2658, its comments of 27 November 2026).

[software-engineering:DEC-005-floor-of-checks] has tools hold what a tool can, such as a file's size. [software-engineering:DEC-006-development-process] makes each piece of work land working and tested. It names "the page of good practice that software-engineering ships" as the standard where the corpus is silent (point 7), and leaves to that page the practice and the test design it does not decide. A long corpus is no answer: the model knows the patterns and applies them inconsistently (DEC-001, Context), and a line that builders follow anyway costs every reader and hides the lines that matter (project-kit#2658, its comment of 28 November 2026).

## Decision

**software-engineering ships a short page of good practice, and each language's capability may ship a page of its language's, which the software-engineer builds to and the code-review panel judges by wherever a project's own conventions are silent. The pages reach both through the conventions corpus, beneath the project's own entries. A line enters any page, a project's own included, only where evidence shows builders get it wrong without it and no tool or accepted record holds it already. A comment is written only for a reason the code cannot show, a suppressed check's reason, or a public interface's short docstring, and every other explanation of the code is generated from the current code when a person asks.**

### 1. A page, and the test a line passes

- **A page of good practice** is a short document of rules for how code is written, which the agents read before they write or judge code. It opens with one statement of the bar the code meets. Each rule is then one sentence that a builder can follow and a reviewer can check against a diff.
- **The test.** A line enters only where evidence shows builders get that choice wrong without it: a reading of code that builders wrote with no such line, or a build run without it.
- **What never enters.** What a tool of the floor holds stays in the tools' settings (DEC-005 point 1). What an accepted record decides is cited, never restated. No page repeats another's line.
- **A line leaves** once a measure shows builders do as well without it.

### 2. What software-engineering's page holds

- **The bar,** in one statement.
- **The faults no tool holds** that both readings of project-kit#2658 found: a function or module that does more than one job; a helper copied between modules, rather than kept once in a module both use; a module loaded by its file path, rather than by name; a name that does not say what its thing is or does; a file split only once it reaches its limit, rather than by its jobs as it grows; and a test that asserts a document's wording, rather than a behaviour.
- **The rule on comments** (point 3), and **how a person gets explanations** (point 4).
- **The practice DEC-006 leaves to it:** a piece's riskiest path framed and built first; a spike written only to answer its one question, its code not kept, and the piece's code written afresh under its tests; the code a piece touches restructured within the piece, once its tests pass; and a fix's test written as the fault's reproduction, which DEC-006 point 5 sees failing at the base.
- **A few defaults on test design,** where a project's page is silent: a test runs on fixtures committed with it, never on live data, and one command runs every test. Where the project's own code ends, for a test, stays DEC-006 point 5's default.

These first lines rest on the readings of project-kit#2658 and on DEC-006's reasons. The builds of the trial projects (project-kit#3633) test each, and a line they show changes nothing that builders do leaves, as point 1 says.

### 3. Comments say only what the code cannot

- **Written only** for a reason the code cannot show, such as why something that looks wrong is right; for the reason on a suppressed check, which DEC-005 point 8 asks for; or as a short docstring on a public interface, saying what it is for.
- **Never written:** a comment that restates what the code does, or that tells its history, which the commits hold.
- **No docstring is asked for.** The page allows a short one on a public interface and requires none, so it declares no duty to document that a reviewer could block on.

### 4. Explanations are generated from the current code

- **On request.** A person who wants the code explained has an agent explain it from the code as it stands.
- **Interface documentation** is generated from the types, the signatures and their short docstrings, by the tool a language's page names.
- **Never stored.** Neither is kept as comments in the code, nor as a document that each change must bring up to date.

### 5. A language's page

- **Shipped with its bundle.** A capability for a language may ship a page of its language's practice in its own subtree, named in the entry its bundle adds to the floor's slot (DEC-005 point 4). The floor's check does not read the name.
- **Only what the language adds:** the form the general page's lines take in that language, such as a real package for Python rather than an import path patched at run time, and the language's own faults no tool holds, each on point 1's test.
- **Read where it applies.** The software-engineer reads the general page, and the page of each language whose files its piece touches. A reviewer reads those whose files the change touches.

### 6. The pages reach the agents through the conventions corpus

- **One category.** `<project-conventions>` resolves to the shipped pages, software-engineering's and that of each installed language's capability, followed by the entries the project's overlay names. This is the union of sources that [ADR-013](../../../../tech-docs/architecture/decisions/ADR-013-conventions-discovery-seam.md) points 3 and 4 foresaw. A project that names nothing gets the shipped pages alone, and every agent declares and reads the category as before.
- **The project's page wins.** Where a project's own page speaks to a choice a shipped page makes, the project's line holds. A project's page replaces a shipped page whole by saying so in one line that names it.
- **One text for the builder and the reviewers.** Both read the same pages, so a reviewer judges a change by the text its builder followed (DEC-006 point 7). It blocks as [software-engineering:DEC-002-code-review-panel] point 3 has it: on an objective break, and as advisory on a judgement.
- **Nothing left behind.** The shipped pages are the capabilities' own files, refreshed by sync. Uninstalling a capability takes its page out of what the category resolves to, and no file of the project's names it.
- **How the backbone composes the union** is decided by an architecture record, which takes up ADR-013 point 4.

### 7. A project's own page stays short

A project's own page holds the project's own choices, such as those a walking skeleton settles ([software-engineering:DEC-004-skeleton-conventions-in-corpus]), and a statement of its bar where it differs from the shipped page's. A line of practice enters it only on point 1's test, and it restates no shipped page's line.

## Rationale

**Why short, with a test for each line.** The model applies the patterns it knows inconsistently, so a longer page does not make it apply them more consistently. It costs every builder and reviewer more reading, and hides the lines that matter among those builders follow anyway. A line earns its place where builders are shown to get its choice wrong without it, and everything else is left to the floor's tools, the records and judgement. The trials hold the first lines to the same test.

**Why a page shipped as the default.** With no page, ordinary judgement produced project-kit#2658's faults: each builder saw one issue and copied the style it found. The faults are true of any project, so the capability that writes code ships the page that guards against them, and no project has to write it again. The page lives outside the agent's definition and reaches it through the same seam as the project's conventions, so the definition holds no coding opinion (DEC-001 point 3). A build with the page can still be compared with one without, through a project page that replaces it whole.

**Why comments so strict, and explanations generated.** An agent reads the code itself, so a comment that says what the code does tells it nothing, and turns false the first time the code changes without it. The commits already hold the history. What the code cannot say is the only thing worth keeping beside it: why it is as it is, why a check is suppressed, and what a public interface is for. An explanation generated from the current code cannot go stale, for the reason DEC-006 stores no run of the tests.

**Why through the category.** ADR-013 shaped `<project-conventions>` so that a new source changes only what it resolves to, never how an agent reads it. One read gives the builder and every reviewer the same text. A page that reaches the agents through the deploy leaves nothing in the project's files when its capability goes.

**Why a language's page in its bundle's entry.** A language's capability already brings one entry to software-engineering, tied to it by its mandatory mark (DEC-005 point 4), and a project installs only the languages it writes. Naming the page there keeps one contribution for each language, and brings each page only where its language is installed.

**Why the project's page wins.** The project's choices are its own, and DEC-001 keeps its corpus the authority on them. A shipped page is the practice beneath those choices, not a law above them.

### Alternatives considered

- **Opinions in the agent's definition.** Rejected, as DEC-001 point 3 says.
- **A comprehensive corpus,** such as the sixteen points of project-kit#2658's comment of 27 November 2026. Rejected: most of them belong to the floor's tools, and the rest enter only on point 1's test.
- **The shipped page only for a project that names no conventions,** a project listing it in its overlay to keep it. Not taken: a project with a page of its own would lose every line it did not copy, and a language's page installed later would not reach it.
- **The default written into the overlay at install, with a mark, as a capability's default for a write category is** ([ADR-088](../../../../tech-docs/architecture/decisions/ADR-088-capability-default-write-paths.md)). Not taken: the line would name a path in the capability's folder, which uninstall removes while the line stays.
- **The pages listed by a command of the capability's, beside the category.** Not taken: a second route to the conventions, beside ADR-013's one.
- **The page as a rule set.** Not taken: rules bind on artefacts, and a source file is none (DEC-005, "Why no rule set").
- **A docstring required on every public interface.** Not taken: whether code needs one is a judgement, and a required one would let a reviewer block every project that lacks one.

## Implications

- **The edits this record names,** made in its change once it is accepted. Accepting this record accepts them (COR-066 point 5):
  - **DEC-001 point 3** says the capability's own coding opinions live in its page of good practice, which reaches the agent through the category like the project's corpus, and never in the agent's body. **Point 5** says that where only the shipped pages speak, the agent says the project names no conventions of its own and builds to the shipped pages, and works by ordinary judgement only on a choice no page settles. Its Rationale, "Why conventions-thin", says a build with the page is compared with one without through a project page that replaces it. Its Implications no longer defer the conventions' content. Each takes a pointer to this record.
  - **DEC-002 point 4** says each reviewer reads the shipped pages through the same category as the project's own rules, and judges a change by the text its builder followed. It takes a pointer to this record.
  - **DEC-003:** its first aim says code follows the project's own conventions and, where they are silent, software-engineering's page of good practice. Its bullet on an agent with no opinions says that where the project has none yet, the agent builds to that page.
  - **DEC-005 point 4** says a bundle's entry may also name its language's page of practice, which the floor's check does not read. Its Implications bullet that leaves a language's page undecided points here.
  - **DEC-006 point 7** and its "Not decided here" bullets on test design and practice point here for the page's content and how it reaches the agents.
- **An architecture record** decides how the backbone composes the union of point 6, takes up ADR-013 point 4, and makes the edits to ADR-013 it needs, its point 5 among them, since the methodology then ships content of the corpus. Point 6's union is built only once that record is accepted.
- **Texts changed by the Tasks that build this record,** each citing it and restating none of it: software-engineering's page of good practice, a new file; the definitions of the software-engineer and of the three reviewers, where they handle an empty or silent corpus; the software-engineering README, "Installing it" and "The conventions corpus"; the floor's slot's companion schema, which gains the optional name of a page, and the Python bundle's entry; software-engineering-python's page of Python practice and its README; the agents README, on what the category resolves to; and software-engineering's analysis, for UC-001 and the term "page of good practice".
- **The Tasks that write the pages,** filed under project-kit#3628: software-engineering's page, with the agents' definitions and the README; the Python page, with its bundle's entry; and the union, after its architecture record. A project's own page, project-kit's among them, is rewritten to point 7 once the trial projects have built with the shipped page (project-kit#3633).
- **Surface change:** each Task that ships a page, changes an agent's definition or changes the slot's companion schema declares its own changeset. This record ships nothing.
- **No migration.** No file a project has changes. The agents read more.
