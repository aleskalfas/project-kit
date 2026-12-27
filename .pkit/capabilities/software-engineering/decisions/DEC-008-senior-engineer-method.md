---
id: DEC-008
title: The software-engineer works by a senior engineer's method, and the general page of good practice holds established principles
status: accepted
date: 2026-12-03
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

*Partially superseded by [software-engineering:DEC-009-structure-lines-block], [software-engineering:DEC-010-design-before-code], [software-engineering:DEC-011-comments-that-restate-block], [software-engineering:DEC-013-pages-by-kind-of-software] and [software-engineering:DEC-018-what-the-task-leaves-unsaid].* DEC-010 overturns point 5's "A blocking line enters only on evidence, where its break is objective on a diff", for the line of its point 7. DEC-011 overturns point 5's "A blocking line enters only on evidence, where its break is objective on a diff", for the comment line of its point 1. DEC-013 overturns point 5's "A blocking line enters only on evidence, where its break is objective on a diff", for the Security lines of a kind's page and of a language's page for a kind, which its point 12 marks with no evidence asked. DEC-018 overturns point 5's "A blocking line enters only on evidence, where its break is objective on a diff", for the line of its point 2. The passage stays as it stood.

**In plain terms:** the software-engineer reads before it writes, designs before it codes, weighs what a change can break, names its judgement calls and checks its work. How code is shaped stays on the pages of good practice, where the general page becomes a checklist of well-known principles, each an advisory line entering on its standing: because it is widely established, with no evidence asked.

Say a builder adds a CSV export to a Python tool. It reads the JSON exporter first and reuses its file helper. Its short design puts the new module beside the JSON one, behind the interface the command already calls. The exporters there subclass a base exporter where the page's advisory line would compose small parts, so the builder follows the codebase and names the clash in its hand-off.

## Context

The page of good practice admits only lines with evidence that builders get them wrong ([software-engineering:DEC-007-page-of-good-practice] point 1), so it says nothing of boundaries, dependencies or when to abstract. The person deciding this asks for well organised, modular, extensible and readable code.

[software-engineering:DEC-001-producer-agent-and-conventions-seam] point 3 keeps coding opinions out of the agent's definition. The definition says nothing of how a senior engineer works, and expects `critic` to pressure-test an approach, which no software-engineer can start ([project-management:DEC-063-task-builder] point 4).

## Decision

**The software-engineer's definition carries a senior engineer's method and no answer on how code is shaped, which the general page of good practice holds as a checklist of established principles, each entering as an advisory line on its standing.**

### 1. The definition carries a senior engineer's method

The definition says the agent works as a senior software engineer, answerable for the structure of what it builds, by five steps it words:

- **Read** the code the piece touches and around it, and search for what it can reuse, before writing; follow the codebase as the page ranks it (point 3).
- **Design** the structure in the short design before writing code.
- **Weigh** what a change can break: how errors reach a caller, security, performance where it matters, the compatibility of public interfaces and stored data, and a dependency's cost.
- **Name** each real fork no convention, page or pattern settles, with its trade-off, and any restructuring the piece did or leaves as work of its own.
- **Check** the diff against the conventions, the pages and its short design before handing it over, for conformance only.

### 2. The method asks, and the conventions and the pages answer

- **The method holds no answer on how code is shaped,** such as when to extract, how to name or when to restructure. The definition's step on cheap upfront robustness and speculative abstraction moves to the general page.
- **The project's conventions win** wherever they speak to what the method asks, as they win over a page ([software-engineering:DEC-013-pages-by-kind-of-software] point 8). What an accepted record asks, such as the short design, binds above both.
- **The definition asks nothing it cannot do.** Its expectation of `critic` goes, since it starts no agent. Its design is judged by others: its change's reviewers, and the architect where it touches the big picture.

### 3. The codebase's patterns, ranked in the page's preamble

The general page's preamble, read by builder and reviewers alike, ranks the codebase's own patterns:

- **Below the page's blocking lines.** A pattern that breaks one is not copied, and the builder names it in its hand-off, for the project to restructure or to write into its conventions, where it then wins.
- **Above the page's advisory lines** and judgement: new code names things, lays out modules, reports errors and uses its framework as the code around it does, and the builder names where that departs from an advisory line.

### 4. The general page is a checklist of principles

- **It holds the core principles of modular, extensible code that holds up in use,** each line a question a builder answers of its design or diff and a reviewer can check. No number caps its length; point 5 keeps it lean.
- **Its Security section carries no marks** and opens with one sentence: the security-reviewer's definition decides which breaks block. That reviewer judges it ([software-engineering:DEC-002-code-review-panel] point 1), and the `code-reviewer` leaves it to that reviewer, so one defect draws one block.

### 5. What enters a shipped page

These hold for every shipped page, a language's among them.

- **Established practice enters as an advisory line on its standing,** where it bears on the page's bar or on a fault project-kit#2658 shows, named by its common name and written as a check on a design or a diff. A general-page line holds for every kind of software.
- **A blocking line enters only on evidence,** where its break is objective on a diff (DEC-007 point 1).
- **Any line leaves once a comparison shows it does not pay,** one that entered on its standing too.
- **Practices that pull against each other enter as one line naming what selects between them,** such as: hide what already varies, and build no seam for a change nobody has planned. Where nothing checkable selects, neither enters.
- **Never on a page,** beside what DEC-007 point 1 keeps off: a catalogue of patterns; a matter of taste; a rule a tool holds with a setting the capability ships, or, on the project's page, one the project wrote; and a contract of which module may import which. Which way dependencies point is a principle, and enters as one.

## Rationale

**Why the method in the definition.** The method says how the agent works, not how code is shaped, so DEC-001 point 3's reasons hold: it is the same with the conventions and the pages and without them, so dropping either still measures what it adds. On a page, the method would leave with any project that dropped it. The cost: only builds under two versions of the definition measure it.

**Why the codebase between the blocking and the advisory lines.** The faults the blocking lines exist for were the established patterns of the codebases that showed them (project-kit#2658), so followed first, the codebase would spread them. Against generic advice, the codebase's own idiom knows its code better, and code written one way is easier to change than code half moved.

**Why established practice without evidence.** The model knows the principles and applies them unevenly (DEC-001, Context); a line naming one has the builder apply it every run and gives the reviewer a question. An advisory line costs a comment at most. The bar and project-kit#2658's faults bound what enters, and a comparison removes a line whatever brought it in.

**Why one line for practices that pull apart.** Two slogans side by side make each run pick, the inconsistency a page exists to remove.

**Why the test, not a number.** What swelled project-kit#2658's sixteen points was what the test keeps out: catalogues, taste and what tools hold.

### Alternatives considered

- **The method in the development process, a role sentence in the definition.** Not taken: no reviewer checks the method on a diff, and as a page's line a project could drop it.

## Implications

- **Edits to accepted records,** each a refinement, made in this change once a person accepts this record, their words shown to that person first (COR-066 point 5):
  - **DEC-001:** point 3 adds the method, no coding opinion; point 4 leaves the design's judgement to the change's reviewers and the architect, and self-checks against the pages and the short design; its Rationale holds the method the same with the conventions and pages and without.
  - **DEC-003:** its bullets leave the design's judgement to the reviewers and the architect, and say the definition carries the method and no opinion on how code is shaped.
  - **DEC-006:** point 4's short design names the code reused, the modules, their boundaries and dependencies, each pattern and the trade-offs; its "Practice" item restructures only under tests that pass.
  - **DEC-007:** drops "short"; point 1 takes the preamble's ranking, the unmarked Security section, no cap, point 5, and a general-page line one language's floor holds, for the others; point 2 holds the principles and widens its restructuring trial line; point 7 places the Security section. Its edit of point 1's fourth bullet follows project-kit#3735's edit of that bullet, keeping its wording.
- **Tasks filed under project-kit#3628,** each citing this record: the software-engineer's definition; the `code-reviewer`'s lens, leaving the page's Security section to the security-reviewer; the general page; software-engineering's README and user guide; and its analysis (project-kit#3740).
- **Not decided here,** and relied on by nothing: pages for kinds of software, which [software-engineering:DEC-013-pages-by-kind-of-software] decides; when a design is reviewed before code, who reads whole modules, and whether a review blocks where a diff breaks its own short design (project-kit#3629, project-kit#3711, project-kit#3712); and how the floor holds dependency contracts (project-kit#3747).
- **No measure yet:** a comparison in project-kit#2658's trial form judges whether the method and the established lines pay.
- **Surface change:** each Task declares its changeset. **No migration:** no file a project owns changes.
