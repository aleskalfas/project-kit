---
id: DEC-010
title: A project declares the kinds of its software once, and only those kinds' pages of good practice reach its agents
status: proposed
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** software-engineering ships a page of good practice for each kind of software, such as a command-line tool or a web service, and a language's capability may ship a page for a kind in its language. A project says once, in a file of its own, which kinds its code is and which files each kind covers. Only the pages of those kinds reach its builder and reviewers, and each binds only on its kind's files. Where two pages speak to one choice, the one that covers fewer files holds: a page for a kind in one language holds over both the kind's page and the language's page.

Say a project keeps a command-line tool in Python under `src/` and its build scripts under `scripts/`. It declares one kind, a command-line tool covering `src/**`. A builder changing `src/cli/export.py` reads the general page, the command-line tool page, the Python page and Python's page for command-line tools, then the project's conventions. A change to `scripts/release.py` is judged by the general and Python pages alone. The web service page reaches no agent, and the project dropped nothing to keep it out.

## Context

The pages of good practice reach the builder and the reviewers through the *point of pages*, a list software-engineering keeps, which each language's capability adds its page to, and from which a project drops a page with its reason ([ADR-113](../../../../tech-docs/architecture/decisions/ADR-113-shipped-conventions-pages.md); [software-engineering:DEC-007-page-of-good-practice] point 6). The general page holds what holds for every kind of software ([software-engineering:DEC-008-senior-engineer-method] point 5), and a language's page what its language adds (DEC-007 point 5).

Code also differs by what it is to those who use it. A command-line tool has exit codes and output streams, a web service has requests and their errors, a library has an interface others import, and none of that belongs on the general page. Listing a page for each kind by default, for a project to drop where the kind does not fit, has three faults, which a review of that design found (project-kit#3751). Each language's capability would add a page for each kind, so the drops would multiply with every capability installed. A language's page, read after a kind's page, would override the kind's line on the kind's own code, though it knows nothing of the kind. And nothing would say which code a kind's page binds on, nor what binds on code of no kind.

## Decision

**software-engineering names the kinds of software and ships a page for each, and a language's capability may ship a page for a kind in its language. A project declares once which kinds its code is, and which files each covers, in a data point it fills. Only the declared kinds' pages reach the agents, each binding on its kind's files, and where two pages speak to one choice, the page covering fewer files holds.**

### 1. Kinds of software, and who names them

- **A kind of software** is what code is to those who use it: such as a command-line tool, run as a command by a person or a script; a web service, answering requests over a network; a web frontend, run in a browser for a person; and a library, imported by other code as its interface.
- **software-engineering names the kinds.** It lists each kind's name in the companion schema of the point of kinds (point 2), and adds a name only with that kind's page, in one change. A language's capability names a kind only by one of those names, and a project declares only those.
- **software-engineering ships a page for each kind** it names, an entry of its default in the point of pages that carries the kind's name.
- **A kind no name covers** has no page. The project writes its practice in its own conventions, which win wherever they speak.

### 2. A project declares its kinds once

- **The point of kinds,** `pkit::good-practice:kinds`, is a data point software-engineering defines beside the point of pages ([COR-052](../../../decisions/core/COR-052-slots.md)). Each entry names one kind and the files it covers, by path pattern, as a bundle of the floor declares the files it covers ([software-engineering:DEC-005-floor-of-checks] point 4).
- **The project's file fills it.** The point has no default, so a project that declares nothing has no kind. It is `single`, the project's file answering, and its inert policy is `fail`, as the point of pages' is, since the reviewers block on what it selects.
- **Once for every language.** One declaration selects the pages of every capability installed, those installed later among them.
- **A name the schema does not list** fails validation, so a misspelt kind never leaves a page silently unread.
- **Uninstalling software-engineering** leaves the project's file as its own, inert, as any filler of a point no installed capability defines.

### 3. Which pages reach the agents

- **A page that carries no kind** reaches the agents as ADR-113 has it: the general page and each language's page.
- **A page that carries a kind** reaches the agents only where the project declares that kind.
- **One answer for every agent.** A query command software-engineering registers reads both points and answers each page to read, with the files each kind's page binds on. The builder and every reviewer read that answer, in place of reading the point of pages alone. Where either point is unresolved, the answer is unresolved, and the agents act as ADR-113 point 2 has them act on an unresolved point.
- **A page whose kind software-engineering does not name** reaches no agent, and the command reports it as information.
- **A removal override** still drops any page, a kind's among them, with its reason (ADR-113 point 4).

### 4. Which code a kind's page binds on

- **A kind's page binds only on the files its kind covers.** A language's page for a kind binds on that language's files among them.
- **Code of no declared kind,** such as a build script outside every kind's patterns, is bound by the general page and its language's page alone.
- **A file two kinds cover** is bound by both kinds' pages.

### 5. A language's practice for one kind lives in a page of its own

- **The language's capability ships it,** such as Python's practice for a command-line tool's entry point, as an entry of the point of pages that carries the kind's name. A project drops it apart from the language's page.
- **A language's page holds only what holds for every kind in its language.** A line that holds for one kind alone moves to its page for that kind.
- **A kind's page names no language** and holds only what holds for that kind in every language.

### 6. The page covering fewer files holds

- **Precedence by reach.** A page's *reach* is the files its lines bind on. Where two pages speak to one choice on one file, the page of narrower reach holds: a language's page for a kind over the kind's page and the language's page, and either of those over the general page. The project's conventions win over every page wherever they speak.
- **The order of reading** follows the reach: the general page, the kinds' pages, the languages' pages, the languages' pages for kinds, then the project's conventions.
- **Peers.** A kind's page and a language's page are peers, and so are two kinds' pages on a file both cover. By point 5 a kind's page and a language's page hold different matters, so they do not speak to one choice. Where a project finds that two peers do, its conventions settle it. Where its conventions are silent, the builder names the clash as a judgement call ([software-engineering:DEC-008-senior-engineer-method] point 1), and no reviewer blocks on either line for that choice.

### 7. What enters a kind's page

- **The admission of every shipped page:** an established practice as an advisory line on its standing, and a blocking line only on evidence (DEC-008 point 5), each line marked (DEC-007 point 1).
- **Its Security section,** where it has one, is placed and marked as the general page's ([software-engineering:DEC-009-structure-lines-block] point 2): the security-reviewer judges it, so one defect draws one block.
- **A structural line it marks blocking** blocks only where a finding names what it sees, as DEC-009 point 2 has for the general page's.

## Rationale

**Why a declaration, not a drop for each page that does not fit.** The kinds a project's code is are one fact about the project. Under drops, that fact is restated in a removal override for every page of every kind it is not, from software-engineering and from every language's capability, and a capability installed later brings pages that reach the agents until someone drops them. Declared once, the fact selects every page, a later capability's among them.

**Why patterns of files.** A repository rarely holds one kind alone: a tool and its build scripts, or a service and the library it shares. A kind's line, such as how a command reports its exit, has no meaning on a build script. Patterns say which code a kind's page binds on, and leave code of no kind to the pages that hold for all code, the same form a project already writes for the floor's bundles.

**Why software-engineering owns the names.** A language's page for a kind and a project's declaration must meet on one name. One owner with one list makes a misspelling a validation error, rather than a page that reaches nobody in silence. Adding a name only with its page keeps every declared kind meaning a page the agents read.

**Why the narrower page holds, not the later one.** ADR-113 point 3 lets the page read later win. With kinds, a language's page read after a kind's page would override the kind's line on the kind's own code, though it holds only what its language adds. The reach measures what a page knows of a file: the page for a kind in one language knows the most, and the general page the least.

**Why a clash between peers blocks on neither line.** The builder can follow only one of two lines that speak to one choice, so a block on either fails a builder that followed the other. Such a clash is a fault of the pages: the line belongs in the language's page for that kind, which the builder's hand-off names.

**Why one command reads both points.** Each agent would otherwise join the two answers by the words of its own definition, four times over, and a join written four times drifts. One command, with its tests, gives every agent one answer, read when it runs and never out of date, as ADR-113's reasons for reading the point at run time ask.

### Alternatives considered

- **Every kind's page listed by default, and a project dropping those that do not fit.** Rejected: the drops multiply with each capability, a later capability's pages reach the agents until dropped, and nothing says which code a kind's page binds on.
- **A capability for each kind, installed as the project's declaration.** Rejected: a contribution is listed whether or not another capability is installed, so a language's page for a kind would reach every project its language reaches, and the drops would return. Each kind would also be a capability to install and version for one page.
- **Each kind as a section of one page.** Rejected: a page is dropped only whole (DEC-007 point 6), so a project would read every kind's text or none.
- **The kinds stated in the project's conventions, in prose.** Rejected: every kind's page would still reach the agents, and nothing would check the names.
- **The later page holds,** as ADR-113 point 3 has it. Rejected, as the Rationale says.
- **Each agent's definition joins the two points.** Not taken, as the Rationale says.

## Implications

- **Edits to accepted records,** each a refinement, made in this change once a person accepts this record, their words shown to that person first (COR-066 point 5):
  - **DEC-007:** its summary names pages for kinds, reaching a project only for the kinds it declares; point 5 holds in a language's page only what holds for every kind in its language, its practice for one kind going to a page of its own; point 6 asks that a kind's page, and a language's page for a kind, reach the agents only where the project declares the kind, binding on its files, and that the page of narrower reach hold.
  - **DEC-008 and DEC-009:** the item of each one's Implications that leaves pages for kinds of software undecided points here.
  - **ADR-113,** refined by its custodian, the architect: its summary; point 1, each entry an id of its own, a capability's page for all kinds keeping the capability's name and a page for a kind taking the capability's name and the kind's, and an optional field carrying the kind; software-engineering's default listing its kinds' pages, and a capability adding one page or more; point 2, the agents reading the answer of software-engineering's command for both points; point 3, the order of reading and the precedence of this record's point 6; and its Implications' build.
- **Tasks filed under project-kit#3628,** each citing this record:
  - the point of kinds and its companion schema, the pages' kind field, the command, and the four definitions reading its answer, with tests that an undeclared kind's page stays out of the answer and that a declaration naming no listed kind fails validation; built with the point of pages (project-kit#3737) where that has not landed, else as a Task of its own;
  - a page for each of the four kinds point 1 gives as examples, each adding its kind's name with its page, the command-line tool's with project-kit's own declaration;
  - software-engineering's README and user guide; and its analysis (project-kit#3740).
- **Not decided here,** and relied on by nothing: checks of the floor for one kind in any language (DEC-005 point 4 stays a bundle for each language); and whether a walking skeleton proposes the project's declaration of kinds.
- **Surface change:** each Task declares its changeset. **No migration:** no file a project owns changes, and the declaration is a file the project adds when it chooses.
