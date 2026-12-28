---
id: DEC-019
title: The code reviewer reads each change twice
status: accepted
date: 2026-12-26
author: Aleš Kalfas
---

**In plain terms:** the `code-reviewer` reads each change in two runs, side by side, that don't see each other. A fault either one blocks on blocks the change. It is one more run for each change, at about the price of the first, and a project that finds it too dear sets the number to 1.

## Context

On 26 December 2026 the `code-reviewer` read four finished changes twice each. The changes held real faults that independent readers had found and reproduced, or that were reproduced afterwards.
- One run blocked 6 distinct real faults on average. The two together blocked 9.
- No block on behaviour was a false alarm.
- Of 13 faults known before the test, neither run blocked 9.
- A reading cost about $1.30.

The test is small: four changes to one command-line tool, built without this methodology, and two runs. It shows that the runs differ, and only roughly by how much.

[project-management:DEC-106-readings-of-one-reviewer] lets a capability ask for more than one reading of a reviewer.

## Decision

**The panel's contribution asks for two readings of each change by the `code-reviewer`. The `security-reviewer` and the `docs-reviewer` read once.** Each reading has a focus of its own (refinement per [software-engineering:DEC-021-focus-of-the-code-reviewers-readings] point 1).

A project sets another number in its own configuration ([project-management:DEC-106-readings-of-one-reviewer] point 1). It may list focuses instead (refinement per [project-management:DEC-108-project-sets-the-focuses]).

## Rationale

**Why two.** The second reading found half as many faults again. Two readings still miss faults, so the second is one more chance, not a guarantee. Nothing measured says what a third would find.

**Why this reviewer alone.** It is the one the test measured. The others wait for evidence of their own.

**Why every change.** A small change can hide a fault as well as a large one.

### Alternatives considered

- **One reading with stricter instructions.** Tried first ([software-engineering:DEC-018-what-the-task-leaves-unsaid]). It helped, and its two runs still found different faults.
- **A reviewer inside the build.** Barred: a builder starts no agent ([project-management:DEC-063-task-builder] point 4).

## Implications

- **Rests on** [project-management:DEC-106-readings-of-one-reviewer], which lands in the same change. The change's changeset declares the project-management version it needs.
- **Edits to accepted records,** made once a person accepts this one ([pkit:COR-066] point 5), each citing this record:
  - **DEC-002 point 1,** refined: *the `code-reviewer` reads each change twice, in two runs that don't see each other (DEC-019).*
  - **DEC-002 point 6,** refined: *before that, a reviewer's own readings join into its one verdict ([project-management:DEC-106-readings-of-one-reviewer] point 3).*
  - **DEC-018 point 4,** refined: *a verdict a missing reading left incomplete does not count as the earlier review ([project-management:DEC-106-readings-of-one-reviewer] point 3).*
- **Agent's definition.** The `code-reviewer`'s step that finds its own latest verdict passes over an incomplete one.
- **Documents.** The README says how the panel reads a change, what the second reading costs and how to set the number.
- **No migration:** no file a project owns changes.
