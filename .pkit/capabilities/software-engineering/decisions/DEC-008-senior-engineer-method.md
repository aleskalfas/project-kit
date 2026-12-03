---
id: DEC-008
title: The software-engineer works by a senior engineer's method, and the pages of good practice hold established principles and a page for each kind of software
status: proposed
date: 2026-12-03
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the software-engineer reads what is there before it writes, designs before it codes, and weighs what a change can break. Its definition says so, says nothing of how code is shaped, and yields to the project's conventions wherever they speak. How code is shaped stays on the pages of good practice. The general page becomes a checklist of well-known principles of modular, extensible code, each entering as advisory on its standing; a line a reviewer blocks on still needs evidence. software-engineering also ships a page for each kind of software, such as a command-line tool, and a project drops each that does not fit it, with its reason.

Say a builder adds a CSV export to a command-line tool written in Python. It reads the JSON exporter first and reuses its file helper. Its short design puts the new module beside the JSON one, behind the interface the command already calls, dependencies pointing from the command to the exporters, and names no pattern beyond that interface. It builds to the general page, the command-line tool page, the Python page and the project's conventions, then checks its diff against them and its design. A project of web services alone dropped the command-line tool page, and no agent reads it there.

## Context

software-engineering's page of good practice admits only lines with evidence that builders get them wrong ([software-engineering:DEC-007-page-of-good-practice] point 1), so it says nothing of boundaries, dependencies or when to abstract: the principles a senior engineer builds by. The person deciding this asks that code an agent writes be well organised, modular, easy to extend and readable.

[software-engineering:DEC-001-producer-agent-and-conventions-seam] point 3 keeps the agent's definition free of coding opinions, so that opinions live in one place and a build with the conventions compares fairly with one without. Yet a way of working holds where the builder reads it: an adopting trip planner's rule in its agent's definition went on being followed, while its process ladder, kept elsewhere, was given up within four days ([software-engineering:DEC-006-development-process], Context).

Code also differs by kind, and a project drops a page whole, with its reason, from the point of pages ([ADR-113](../../../../tech-docs/architecture/decisions/ADR-113-shipped-conventions-pages.md) point 4).

## Decision

**The software-engineer's definition carries a senior engineer's method: what to read, when to design and what to weigh, and never how code is shaped; the project's conventions win wherever they speak to it. The pages of good practice hold how code is shaped: a general page of established principles as a checklist, with no fixed cap, where an established practice enters as an advisory line on its standing and a blocking line still only on evidence, and no catalogue of patterns; and a page for each kind of software, which software-engineering ships and a project drops by ADR-113's removal override.**

### 1. The definition carries a senior engineer's method

The definition says the agent works as a senior software engineer, answerable for the structure of what it builds, by this method:

- **Read before writing.** Read the code the piece touches and around it, and search for an existing helper, module or pattern before writing a new one.
- **Follow the codebase,** as point 3 places its patterns.
- **Make the change easy, then make the easy change.** Where the code resists the change, restructure it first, under its tests.
- **Design before code.** Frame the structure in the short design before writing code: the modules added or changed, the boundary each sits behind, which way their dependencies point, each pattern used and why, "none" a full answer, and the trade-offs weighed.
- **Weigh what a change can break:** how errors reach a caller, security, performance where it matters, the compatibility of each public interface changed, the cost of each dependency added, and the code left dead.
- **Check before handing over:** the diff against the conventions, the pages and its own short design, as a check of conformance. Whether the design is good stays the reviewers' to judge.

### 2. The method asks, and the conventions and the pages answer

- **The method holds no answer on how code is shaped,** such as when to extract or how to name. The answers come from the conventions, the codebase (point 3), the pages, and judgement where none speaks. So the definition's step on cheap upfront robustness and speculative abstraction moves to the general page, its one home.
- **The project's conventions win** wherever they speak to what the method asks, as they win over a page (ADR-113 point 3). What an accepted record asks, such as the short design, binds above both.
- **The definition asks nothing it cannot do.** Its expectation that `critic` pressure-tests an approach goes: the software-engineer starts no agent, as a subagent or under the build command ([project-management:DEC-063-task-builder] point 4). Its design is judged with its diff.

### 3. The codebase's own patterns

- **Where the conventions and the pages are silent,** the codebase's established patterns are its conventions in fact: new code names things, lays out modules, reports errors and uses libraries as the code around it does.
- **A pattern that breaks a page's line is not copied:** new code follows the page, and the builder names the pattern in its hand-off, for the project to write into its conventions, where it then wins, or to restructure.

### 4. The general page is a checklist of principles, with no fixed cap

- **It holds the core principles of modular, extensible code,** each line a question a builder answers of its design or diff and a reviewer can check, such as one job for each module, or a seam built for a change already planned and none for one nobody planned. The builder works to it and the reviewers judge by it.
- **No number caps its length.** Point 5 keeps it lean.
- **It names no language and no kind of software.**

### 5. What enters a page

- **Established practice enters as an advisory line on its standing:** a principle of wide standing, named by its common name, written as a check on a design or a diff, with no evidence asked.
- **A blocking line enters only on evidence,** as DEC-007 point 1 has it, where its break is objective on a diff.
- **Practices that pull against each other enter as one line naming what selects between them.** "Don't repeat yourself" against "avoid hasty abstractions" becomes: code is kept in one home once two places must change together for the same reason, and code that only looks alike stays apart. Where nothing checkable selects, neither enters.
- **Never on a page,** beside what DEC-007 point 1 keeps off: a catalogue of patterns, since the model knows them and the short design names any it uses; a matter of taste; and a rule a tool could hold with a setting the project writes, such as which way imports may point.

### 6. A page for each kind of software

- **A kind of software** is what code is to those who use it. software-engineering starts with a command-line tool, a web service, a web frontend and a library. A project's code may be of several kinds.
- **software-engineering ships a page for each kind,** an entry of its own in the point of pages, listed by default. It holds what the kind adds to the general page, enters by point 5, and names no language.
- **A kind's lines bind only on code of that kind,** so a page not dropped asks nothing of other code.
- **A project drops a kind's page** by ADR-113's removal override, with its reason, as it drops any page.

### 7. A language's practice for one kind, and the order of the pages

- **A language's practice for one kind,** such as how a Python command-line tool declares its entry point, goes in a page of its own that the language's capability ships, an entry a project drops apart. Neither the kind's page nor the language's page holds it.
- **The order is the precedence,** most general first: software-engineering's general page, its kind pages, each language's page, that language's pages for kinds, then the project's conventions. Where two speak to one choice, the later holds (ADR-113 point 3).
- **Two kinds' pages speaking to one choice,** for code of both kinds, are settled by the project's conventions, as two languages' pages are.

## Rationale

**Why the method in the definition.** The method keeps DEC-001 point 3's two reasons. It holds no answer on how code is shaped, so nothing it says is said again elsewhere; and it is the same with pages and conventions as without, so dropping either still measures what it adds. It sits where the builder reads it every run, as the trip planner's rule did. The cost: a project changes it only through its conventions, and it is measured only by builds under two versions of the definition.

**Why the codebase below the pages.** The faults the pages exist for, such as copied helpers and modules loaded by their path, were the established patterns of the codebases that showed them (project-kit#2658). Followed first, the codebase would spread them. Below the pages, it still settles what no page speaks to, such as naming and error idiom.

**Why established practice without evidence, and blocking only with it.** The model knows the principles and applies them unevenly (DEC-001, Context); a line naming one has the builder apply it every run and gives the reviewer a question. An advisory line costs a comment at most, and a blocking line can hold a merge.

**Why one line for practices that contradict.** Two slogans left side by side make each run pick, the inconsistency a page exists to remove.

**Why no fixed cap.** A number would turn away a line that passes the test. What swelled project-kit#2658's sixteen points was what the test keeps out: catalogues, taste and what tools hold.

**Why kinds as pages software-engineering ships.** Each project gets its kinds' practice with no step, through the point and the removal override already decided; a page not dropped costs reading and nothing else. Each kind is a page, since a removal drops a page only whole (DEC-007 point 6).

### Alternatives considered

- **A role sentence in the definition, the bar on the page, the method in the development process.** Not taken: no reviewer checks the method on a diff, and as a page's line it could be dropped and followed unevenly.
- **The codebase's patterns above the pages.** Rejected, as the Rationale says.
- **A capability for each kind, installed as the project's declaration.** Not taken: the person deciding this chose that a project drops what does not fit, with no capability more to install and version.
- **A size limit on each page.** Rejected, as the Rationale says.
- **The kinds as sections of the general page.** Rejected: a project could not drop one.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record, their words shown to that person first (COR-066 point 5):
  - **DEC-001:** a *Partially superseded by DEC-008* top line. Overturned, and kept as they stood: its Context's "the agent must carry no coding opinions of its own" and point 3's "nothing more". Point 4 refined: the self-check covers the pages and the short design, and judgement is deferred to the change's reviewers and the architect.
  - **DEC-003:** its bullets leave the design's judgement to the reviewers and the architect, and say the definition carries the method and no opinion on how code is shaped; its Rationale's agent "with no opinions of its own" holds none on how code is shaped.
  - **DEC-006 point 4:** the short design's structure also names the existing code reused, the modules, their boundaries, the direction of their dependencies, each pattern and why, and the trade-offs weighed.
  - **DEC-007:** its title, summary and Decision speak of a general page and pages for kinds; point 1 sets no cap, admits established practice as advisory and a blocking line only on evidence, and keeps off catalogues, taste and what a project's tool setting holds; point 2 holds the principles; point 5 admits a language's page for a kind; point 6 takes point 7's order; its Rationale holds the length by the test, not a number, and its alternative "A comprehensive corpus" rejects catalogues too.
  - **ADR-113,** for its custodian, the architect: each entry an id of its own, a page for a kind taking its capability's name and the kind's; software-engineering's default listing its kind pages; a language's capability adding pages; and point 7's order.
- **Tasks filed under project-kit#3628,** each citing this record: the software-engineer's definition; the general page, on project-kit#3735's; the four kind pages, with ADR-113's build (project-kit#3737) taking a page's own id; software-engineering's README and user guide; and its analysis (project-kit#3740).
- **Not decided here,** open and relied on by nothing: when a design is reviewed before code, who reads whole modules and how often, and whether the architect reads a walking skeleton, for project-kit#3629's records (project-kit#3711, project-kit#3712); whether a review blocks where a diff breaks its own short design (project-kit#3711); and dependency contracts the floor holds (project-kit#3747).
- **No measure yet:** whether the method and the established lines pay is for a comparison in project-kit#2658's trial form.
- **Surface change:** each Task declares its changeset. **No migration:** no file a project owns changes.
