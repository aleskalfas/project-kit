---
id: DEC-008
title: The software-engineer works by a senior engineer's method, and the general page of good practice holds established principles
status: proposed
date: 2026-12-03
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the software-engineer reads what is there before it writes, designs before it codes, and weighs what a change can break. Its definition says so, says nothing of how code is shaped, and yields to the project's conventions wherever they speak. How code is shaped stays on the pages of good practice. The general page becomes a checklist of well-known principles of modular, extensible code that holds up in use, each entering as advisory on its standing; a line a reviewer blocks on still needs evidence.

Say a builder adds a CSV export to a Python tool. It reads the JSON exporter first and reuses its file helper. Its short design puts the new module beside the JSON one, behind the interface the command already calls, and names no pattern beyond it. The exporters there subclass a base exporter where the page's advisory line would compose small parts, so the builder follows the codebase and names the clash in its hand-off.

## Context

software-engineering's page of good practice admits only lines with evidence that builders get them wrong ([software-engineering:DEC-007-page-of-good-practice] point 1), so it says nothing of boundaries, dependencies or when to abstract: the principles a senior engineer builds by. The person deciding this asks that code an agent writes be well organised, modular, easy to extend and readable.

[software-engineering:DEC-001-producer-agent-and-conventions-seam] point 3 keeps the agent's definition free of coding opinions, so that opinions live in one place and a build with the conventions compares fairly with one without. The definition says how to apply the conventions, yet nothing of how a senior engineer works. And it expects `critic` to pressure-test an approach, which no software-engineer can start ([project-management:DEC-063-task-builder] point 4).

## Decision

**The software-engineer's definition carries a senior engineer's method: what to read, when to design, what to weigh and what to name, and never how code is shaped; the project's conventions win wherever they speak to it. The general page of good practice holds how code is shaped, as a checklist of established principles with no fixed cap and no catalogue of patterns: a practice that bears on the page's bar or on a fault project-kit#2658 shows enters as an advisory line on its standing, a blocking line only on evidence, and any line leaves once a comparison shows it does not pay. The codebase's own patterns rank below the page's blocking lines and above its advisory ones.**

### 1. The definition carries a senior engineer's method

The definition says the agent works as a senior software engineer, answerable for the structure of what it builds, by this method:

- **Read before writing.** Read the code the piece touches and around it, and search for an existing helper, module or pattern before writing a new one.
- **Follow the codebase,** as point 3 ranks its patterns.
- **Make the change easy, then make the easy change.** Where the code resists the change, restructure first, under its tests, only the code the change touches. Larger restructuring, and tests that pin what untested code does before it changes, are named in the hand-off as work of their own.
- **Design before code.** Frame the structure in the short design before writing code: the modules added or changed, the boundary each sits behind, which way their dependencies point, each pattern used and why, "none" a full answer, and the trade-offs weighed.
- **Weigh what a change can break:** how errors reach a caller, security, performance where it matters, the compatibility of each public interface and of stored data changed, and the cost of each dependency added.
- **Name the judgement calls.** A real fork that no convention, page or pattern settles is named, with its trade-off, in the short design or the hand-off, never picked in silence. This is the definition's present step, kept.
- **Check before handing over:** the diff against the conventions, the pages and its own short design, as a check of conformance. Whether the design is good stays the reviewers' to judge.

### 2. The method asks, and the conventions and the pages answer

- **The method holds no answer on how code is shaped,** such as when to extract or how to name. The answers come from the conventions, the pages, the codebase (point 3), and judgement where none speaks. So the definition's step on cheap upfront robustness and speculative abstraction moves to the general page, its one home.
- **The project's conventions win** wherever they speak to what the method asks, as they win over a page ([ADR-113](../../../../tech-docs/architecture/decisions/ADR-113-shipped-conventions-pages.md) point 3). What an accepted record asks, such as the short design, binds above both.
- **The definition asks nothing it cannot do.** Its expectation that `critic` pressure-tests an approach goes: the software-engineer starts no agent, as a subagent or under the build command. Its design is judged with its diff, by the change's reviewers, and by the architect where it touches the big picture.

### 3. The codebase's own patterns

- **Below the page's blocking lines.** A pattern that breaks one is not copied: new code follows the page, and the builder names the pattern in its hand-off, for the project to restructure or to write into its conventions, where it then wins.
- **Above the page's advisory lines,** and above judgement: new code names things, lays out modules, reports errors and uses its framework as the code around it does. Where that departs from an advisory line, the builder follows the codebase and names the clash in its hand-off.

### 4. The general page is a checklist of principles, with no fixed cap

- **It holds the core principles of modular, extensible code that holds up in use,** each line a question a builder answers of its design or diff and a reviewer can check. The builder works to it and the reviewers judge by it.
- **No number caps its length.** Point 5 keeps it lean.
- **Its security lines** are what a builder does to avoid the defect classes the security-reviewer's definition blocks on. That reviewer judges them, as its remit ([software-engineering:DEC-002-code-review-panel] point 1), and its definition decides which breaks block (DEC-007 point 7), so a line's mark never loosens a block it decides. Builder and reviewer read one text for the practice.

### 5. What enters a page

- **Established practice enters as an advisory line on its standing,** with no evidence asked, where it bears on the page's bar or on a fault project-kit#2658 shows: a principle of wide standing, named by its common name and written as a check on a design or a diff.
- **A blocking line enters only on evidence,** as DEC-007 point 1 has it, where its break is objective on a diff.
- **Any line leaves once a comparison shows it does not pay,** one that entered on its standing too.
- **Practices that pull against each other enter as one line naming what selects between them.** Information hiding against "you aren't gonna need it" becomes: hide what already varies, and build no seam for a change nobody has planned. Where nothing checkable selects, neither enters.
- **Never on a page,** beside what DEC-007 point 1 keeps off: a catalogue of patterns, since the model knows them and the short design names any it uses; a matter of taste; and a rule a tool holds with a setting the capability ships, or, on the project's own page, one the project has written.
- **A rule one language's floor holds** stays on the general page, written for any language, for the languages whose floor does not: a module loaded by its path, which the Python floor's banned-api rule holds, is one. The reviewers repeat no finding of the floor (DEC-002 point 4).
- **Which way dependencies point** is on the general page as a principle, advisory: toward stable, inner code, with no cycles. A project's own contracts, which module may import which, are the floor's once project-kit#3747 decides how.

## Rationale

**Why the method in the definition.** The method is how the agent works, not how code is shaped, so DEC-001 point 3's reasons hold: nothing it says is said on a page or in the conventions, and it is the same with them and without, so dropping a page or the conventions still measures what each adds. The definition is the one text the agent reads on every run in every project; on a page, the method would leave with any project that dropped the page. The cost: the method changes only with the definition, and it is measured only by builds under two versions of it.

**Why the codebase between the blocking and the advisory lines.** The faults the blocking lines exist for, such as functions copied and modules loaded by their path, were the established patterns of the codebases that showed them (project-kit#2658), so followed first, the codebase would spread them. An advisory line is generic advice, where the codebase's own idiom, such as its framework's, knows its code better, and a codebase written one way is easier to change than one half moved to the advice.

**Why established practice without evidence, within a bound.** The model knows the principles and applies them unevenly (DEC-001, Context); a line naming one has the builder apply it every run and gives the reviewer a question. An advisory line costs a comment at most, and a blocking line can hold a merge. The bar and project-kit#2658's faults keep the route to what this page is for, and a comparison removes a line whatever brought it in.

**Why one line for practices that pull apart.** Two slogans left side by side make each run pick, the inconsistency a page exists to remove.

**Why no fixed cap.** A number would turn away a line that passes the test. What swelled project-kit#2658's sixteen points was what the test keeps out: catalogues, taste and what tools hold.

### Alternatives considered

- **A role sentence in the definition, the bar on the page, the method in the development process.** Not taken: no reviewer checks the method on a diff, and as a page's line it could be dropped.
- **The codebase's patterns above the whole page,** or below it whole. Rejected, as the Rationale says.
- **A size limit on the page.** Rejected, as the Rationale says.

## Implications

- **Edits to accepted records,** made in this change once a person accepts this record, their words shown to that person first (COR-066 point 5):
  - **DEC-001:** a *Partially superseded by DEC-008* top line. Overturned, and kept as they stood: its Context's "the agent must carry no coding opinions of its own", point 3's "nothing more", and point 4's deferral of judgement "to `critic` and `architect`", since the software-engineer starts no agent and its design is judged by its change's reviewers and the architect. Point 4 refined: the self-check covers the pages and the short design.
  - **DEC-003:** its bullets leave the design's judgement to the reviewers and the architect, and say the definition carries the method and no opinion on how code is shaped; its Rationale's agent "with no opinions of its own" holds none on how code is shaped.
  - **DEC-006 point 4:** the short design's structure also names the existing code reused, the modules, their boundaries, the direction of their dependencies, each pattern and why, and the trade-offs weighed.
  - **DEC-007:** its title, summary and Decision drop "short" and admit established practice; point 1 sets no cap, admits established practice as advisory within point 5's bound and a blocking line only on evidence, removes any line a comparison shows does not pay, and keeps off catalogues, taste and what a project's written setting holds; point 2 holds the principles; point 7 places the security lines; its Rationale holds the length by the test, not a number, and its alternative "A comprehensive corpus" rejects catalogues too.
- **Tasks filed under project-kit#3628,** each citing this record: the software-engineer's definition; the general page, on project-kit#3735's; software-engineering's README and user guide; and its analysis (project-kit#3740).
- **Not decided here,** open and relied on by nothing: pages for kinds of software, for a record of their own; when a design is reviewed before code, who reads whole modules and how often, and whether the architect reads a walking skeleton, for project-kit#3629's records (project-kit#3711, project-kit#3712); whether a review blocks where a diff breaks its own short design (project-kit#3711); and dependency contracts the floor holds (project-kit#3747).
- **No measure yet:** whether the method and the established lines pay is for a comparison in project-kit#2658's trial form.
- **Surface change:** each Task declares its changeset. **No migration:** no file a project owns changes.
