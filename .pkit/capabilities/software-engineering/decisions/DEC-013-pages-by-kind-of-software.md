---
id: DEC-013
title: A project declares the kinds of its software once, and only those kinds' pages of good practice reach its agents
status: proposed
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** software-engineering ships a page of good practice for each kind of software, such as a command-line tool or a web service, and a language's capability may ship a page for a kind in its language. A project says once, in a file of its own, which kinds its code is and which files each kind covers. Only the pages of those kinds reach its builder and reviewers, and each binds only on its kind's files. A project that says nothing has no kind, and its agents read the pages they read before. Where two pages speak to one choice, a fixed order of the kinds of page decides: the project's conventions hold over every page, a page for a kind in one language over both the kind's page and the language's page, and either of those over the general page. How the pages reach the agents is decided by [ADR-114](../../../../tech-docs/architecture/decisions/ADR-114-pages-by-kind-reach-agents.md).

Say a project keeps a command-line tool in Python under `src/` and its build scripts under `scripts/`. It declares one kind, a command-line tool covering `src/**`. A builder changing `src/cli/export.py` reads four pages: the general page, the command-line tool page, the Python page and Python's page for command-line tools, and then the project's conventions. A change to `scripts/release.py` is judged by the general and Python pages alone. The web service page reaches no agent, and the project dropped nothing to keep it out.

## Context

The pages of good practice reach the builder and the reviewers through the *point of pages*, a list software-engineering keeps, which each language's capability adds its page to, and from which a project drops a page with its reason ([ADR-113](../../../../tech-docs/architecture/decisions/ADR-113-shipped-conventions-pages.md); [software-engineering:DEC-007-page-of-good-practice] point 6). The general page holds what holds for every kind of software ([software-engineering:DEC-008-senior-engineer-method] point 5), and a language's page what its language adds (DEC-007 point 5).

Code also differs by what it is to those who use it. A command-line tool has exit codes and output streams, a web service has requests and their errors, a library has an interface others import, and none of that belongs on the general page. Listing a page for each kind by default, for a project to drop where the kind does not fit, has three faults, which a review of that design found (project-kit#3751). Each language's capability would add a page for each kind, so the drops would multiply with every capability installed. A language's page, read after a kind's page, would override the kind's line on the kind's own code, though it knows nothing of the kind. And nothing would say which code a kind's page binds on, nor what binds on code of no kind.

DEC-007 point 6 sets what the pages' reach must give and leaves how they reach the agents to an architecture record. This record does the same: it decides what the kinds' pages must give, and ADR-114 decides how (Implications).

## Decision

**software-engineering names the kinds of software and ships a page for each, and a language's capability may ship a page for a kind in its language. A project declares once which kinds its code is, and which files each covers. Only the declared kinds' pages reach the agents, each binding on its kind's files, and a project that declares nothing has no kind. Where two pages speak to one choice, a fixed order of the kinds of page decides which holds.**

### 1. Kinds of software, and who names them

- **A kind of software** is what code is to those who use it: such as a command-line tool, run as a command by a person or a script; a web service, answering requests over a network; a web frontend, run in a browser for a person; and a library, imported by other code as its interface.
- **software-engineering names the kinds.** It keeps the one list of their names, and adds a name only with that kind's page, in one change. A language's capability gives a page a kind only by a name on that list, and a project declares only those names.
- **software-engineering ships a page for each kind** it names.
- **A kind no name covers** has no page. The project writes its practice in its own conventions, which win wherever they speak.

### 2. A project declares its kinds once

- **In a file of its own,** the project declares each kind its code is, with the files it covers, by path pattern, as a bundle of the floor declares the files it covers ([software-engineering:DEC-005-floor-of-checks] point 4).
- **Once for every language.** One declaration selects the pages of every capability installed, those installed later among them.
- **Checked.** Validation fails on a declaration that names a kind not on the list, and on one that cannot be read.
- **No declaration, no kind.** A project that has written no declaration has no kind, and so has one that saved its declaration under a name the backbone does not read, which validation only warns of. Its agents read the pages that carry no kind, and none stops or withholds approval for the declaration's absence.
- **A declaration that cannot be read is never taken for none.** Where the project's declaration exists and cannot be read, such as one naming a kind not on the list, one written for a form no longer read, or one that does not parse, the pages to read are unresolved. The builder then reports it, with the fix validation names, and changes nothing. A reviewer withholds approval, naming it. So a misspelt kind stops the agents at their next run, whether or not anyone ran validation first.
- **Uninstalling software-engineering** leaves the project's declaration as its own, read by no agent.

### 3. Which pages reach the agents

- **A page that carries no kind** reaches the agents whatever the project declares: the general page and each language's page.
- **A page that carries a kind** reaches the agents only where the project declares that kind.
- **One answer for the builder and every reviewer:** each page to read, with the files each kind's page binds on, worked out once for all of them and taken when the agent runs, so a declaration changed reaches the next run with no step between.
- **A page whose kind software-engineering does not name** reaches no agent, and is reported as information.
- **A removal override** still drops any page, a kind's among them, with its reason (ADR-113 point 4).

### 4. Which code a kind's page binds on

- **A kind's page binds only on the files its kind covers.** A language's page for a kind binds on that language's files among them.
- **Code of no declared kind,** such as a build script outside every kind's patterns, is bound by the general page and its language's page alone.
- **A file two kinds cover** is bound by both kinds' pages.

### 5. A language's practice for one kind lives in a page of its own

- **The language's capability ships it,** such as Python's practice for a command-line tool's entry point, as a page that carries the kind's name. A project drops it apart from the language's page.
- **A language's page holds only what holds for every kind in its language.** A line that holds for one kind alone moves to its page for that kind.
- **A kind's page names no language** and holds only what holds for that kind in every language.

### 6. A fixed order of the kinds of page decides which holds

- **The order,** from the one that holds over all: the project's conventions, wherever they speak; a language's page for a kind; a kind's page and a language's page, as peers; the general page. Where two pages speak to one choice on one file, the one higher in the order holds.
- **What a page is, not how many files it reaches.** A page's place in the order is set by what it is written for. The number of files it binds on in a project moves it nowhere.
- **Peers.** Pages at one place in the order are peers, whatever puts them there: a kind's page and a language's page, two kinds' pages on a file both cover, and two languages' pages, or their pages for kinds, on one file. By point 5 a kind's page and a language's page hold different matters, so they do not speak to one choice. Where a project finds that two peers do, its conventions settle it.
- **A clash between peers the conventions leave open.** The builder names it as a judgement call ([software-engineering:DEC-008-senior-engineer-method] point 1). Where one of the two lines is marked blocking, the block holds.
- **Two blocking peers.** Where both lines are marked blocking, the builder can follow only one. The reviewer that judges the pages' lines, in the panel the `code-reviewer` ([software-engineering:DEC-007-page-of-good-practice] point 7), writes its block on the line the change leaves unfollowed. Whether two peers speak to one choice takes a reading, so the block is a judged block in the form of [project-management:DEC-091-judged-blocks] point 1. It names the clashing peer line the change follows instead. The builder may contest it to the person who authorises the merge, as DEC-091 decides. Two blocking Security lines are settled otherwise, with the lines DEC-009 decides (below).
- **A blocking line stays blocking.** A page higher in the order may refine the form a blocking line of a page below it takes on its files, but never makes it advisory. This binds the pages only: the project's conventions still win wherever they speak (DEC-008 point 2).
- **The lines [software-engineering:DEC-009-structure-lines-block] decides are outside the order,** and block as it decides: its structural lines on the general page (its points 2 and 3; its point 1 is a check of the floor, no page's line) and every page's Security lines, a kind's page's among them (point 7). Being outside the order puts each such line's mark, and how it blocks, beyond any page's reach; a language's page may still give the form the line takes there (DEC-007 point 5). Where two pages' blocking Security lines clash, no block is a judged block (DEC-009 point 2): the builder stops and names the clash, for the project's conventions to settle, and the clash is a fault of the pages.
- **The codebase's own patterns** rank against every page's lines, a kind's and a language's among them, as DEC-008 point 3 ranks them against the general page's: below the blocking lines, above the advisory ones.
- **The order holds among the pages** and the project's conventions. What an accepted record asks binds above them all (DEC-008 point 2).
- **The order of reading carries no precedence.** An agent reads the pages in whatever order ADR-114 sets, and a page read later holds nothing over one read earlier.

### 7. What enters a kind's page

- **The admission of every shipped page:** an established practice as an advisory line on its standing, and a blocking line only on evidence (DEC-008 point 5), each line marked (DEC-007 point 1).
- **Its Security section,** where it has one, is placed and marked as the general page's ([software-engineering:DEC-009-structure-lines-block] point 2): the security-reviewer judges it, so one defect draws one block.
- **A structural line it marks blocking** blocks only where a finding names what it sees, as DEC-009 point 2 has for the general page's.

## Rationale

**Why a declaration, not a drop for each page that does not fit.** The kinds a project's code is are one fact about the project. Under drops, that fact is restated in a removal override for every page of every kind it is not, from software-engineering and from every language's capability, and a capability installed later brings pages that reach the agents until someone drops them. Declared once, the fact selects every page, a later capability's among them.

**Why patterns of files.** A repository rarely holds one kind alone: a tool and its build scripts, or a service and the library it shares. A kind's line, such as how a command reports its exit, has no meaning on a build script. Patterns say which code a kind's page binds on, and leave code of no kind to the pages that hold for all code, the same form a project already writes for the floor's bundles.

**Why software-engineering owns the names.** A language's page for a kind and a project's declaration must meet on one name. One owner with one list makes a misspelling a validation error, rather than a page that reaches nobody in silence. Adding a name only with its page keeps every declared kind meaning a page the agents read.

**Why no declaration means no kind, and a broken one stops the agents.** A project installed before the declaration ships has none. Were its absence unresolved, every builder would stop and every review would be withheld on the day this ships. A declaration that cannot be read is another matter: the project meant to select pages, and which it meant is unknown. Read as none, a misspelt kind would leave its pages unread in silence, and a review would pass a change judged against fewer pages than the builder was meant to follow. ADR-113 has the point of pages fail closed for the same reason.

**Why a fixed order, not the later page nor the fewer files.** ADR-113 point 3 lets the page read later hold. With kinds, a language's page read after a kind's page would override the kind's line on the kind's own code, though it holds only what its language adds. Counting the files a page binds on fails too: a project whose tool covers `**` and whose Python sits in four scripts would have Python's page hold over the tool's page, and one that moved a file would change which line holds. What a page is written for measures what it knows of a file: the page for a kind in one language knows the most, and the general page the least.

**Why a blocking line holds, in the order and between peers.** A line is marked blocking only on evidence that its break costs (DEC-008 point 5), so no page that speaks to the same choice, narrower or a peer, may lift that mark by speaking. Where two peers' lines both block, the builder can follow only one, so the block on the other is a judged block, and the person rules on it through the contest DEC-091 gives. A page's blocking line breaks objectively on a diff, but whether two peers speak to one choice takes a reading, which is what DEC-091 lets a builder contest. A Security line carries no judged block (DEC-009 point 2), so a clash of two blocking Security lines has no block for the person to rule on, and the builder stops instead. A clash between peers is a fault of the pages: the line belongs in the language's page for that kind, which the builder's hand-off names.

**Why one answer for every agent.** Were each agent to join the declaration and the pages by the words of its own definition, the join would be written once in the builder's definition and again in each reviewer's, and a join written in several places drifts. One answer, worked out once and taken when the agent runs, is never out of date, as ADR-113's reasons for reading the pages at run time ask.

### Alternatives considered

- **Every kind's page listed by default, and a project dropping those that do not fit.** Rejected: the drops multiply with each capability, a later capability's pages reach the agents until dropped, and nothing says which code a kind's page binds on.
- **A capability for each kind, installed as the project's declaration.** Rejected: a contribution is listed whether or not another capability is installed, so a language's page for a kind would reach every project its language reaches, and the drops would return. Each kind would also be a capability to install and version for one page.
- **Each kind as a section of one page.** Rejected: a page is dropped only whole (DEC-007 point 6), so a project would read every kind's text or none.
- **The kinds stated in the project's conventions, in prose.** Rejected: every kind's page would still reach the agents, and nothing would check the names.
- **No declaration read as unresolved.** Rejected: every installed project's agents would stop (Rationale).
- **A declaration that cannot be read taken for none.** Rejected: a misspelt kind would leave its pages unread in silence (Rationale).
- **The later page holds,** as ADR-113 point 3 has it. Rejected (Rationale).
- **The page binding on fewer files holds.** Rejected: a page's standing would follow the project's file counts (Rationale).
- **Each agent's definition joins the declaration and the pages.** Rejected (Rationale).

## Implications

- **ADR-113 is overturned in part, by ADR-114.** ADR-113 point 2 has each agent read the point of pages alone, and its point 3 has the page read later hold, so neither can give what points 2, 3 and 6 here require. A record overturns only within its own id-space, so this record names no point of ADR-113's. ADR-114 decides how the kinds' pages reach the agents, meets each requirement of this record, names ADR-113 points 2 and 3 in its `overturns`, and names its own edits to ADR-113. A person accepts both records in this change, ADR-114's words shown first, and nothing rests on this record until ADR-114 is accepted too.
- **Edits to accepted records,** each a refinement, made in this change once a person accepts this record, their words shown to that person first (COR-066 point 5):
  - **DEC-007:** its summary names pages for kinds, reaching a project only for the kinds it declares, and every page reaching the agents through the one answer ADR-114 decides; point 5 holds in a language's page only what holds for every kind in its language, its practice for one kind going to a page of its own, and has the page reach the agents as ADR-113 and ADR-114 decide; point 6 names ADR-114 beside ADR-113 as deciding how the pages reach the agents, makes the declaration of its kinds the one line a project writes for the pages' reach, and asks that a kind's page, and a language's page for a kind, reach the agents only where the project declares the kind, binding on its files, that a project declaring nothing read the pages it read before, and that the order of point 6 here decide which page holds.
  - **DEC-008 point 2:** its citation for the project's conventions winning over a page points to point 6 here, in place of ADR-113 point 3, which ADR-114 overturns.
  - **DEC-008 and DEC-009:** the item of each one's Implications that leaves pages for kinds of software undecided points here.
- **Tasks filed under project-kit#3628,** each citing this record:
  - the list of kinds, the declaration, the pages' kind and the means ADR-114 decides, with the builder's and each reviewer's definitions taking its answer, and tests that an undeclared kind's page stays out of the answer, that no declaration gives the pages that carry no kind, and that a declaration naming no listed kind fails validation and leaves the answer unresolved; built with the point of pages (project-kit#3737) where that has not landed, else as a Task of its own;
  - a page for each of the four kinds point 1 gives as examples, each adding its kind's name with its page, the command-line tool's with project-kit's own declaration;
  - software-engineering's README and user guide; and its analysis (project-kit#3740).
- **Not decided here,** and relied on by nothing: how the declaration is kept and read, and how the agents take the answer, which are ADR-114's; checks of the floor for one kind in any language (DEC-005 point 4 stays a bundle for each language); and whether a walking skeleton proposes the project's declaration of kinds.
- **Surface change:** each Task declares its changeset. **No migration:** no file a project owns changes, a project with no declaration reads the pages it read before (point 2), and the declaration is a file the project adds when it chooses.
