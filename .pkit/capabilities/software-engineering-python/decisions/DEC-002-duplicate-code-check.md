---
id: DEC-002
title: Python's copies are found on the syntax tree and reported on the copy a change added
status: proposed
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** `software-engineering-python` finds duplicated code with a script of its own, which reads Python's syntax tree as its counter does. Two pieces of code are copies where they are the same once layout, comments and docstrings are set aside, even where the copy renamed its local variables. It counts a run of eight statements or more, and a function copied whole from two statements in its body. Say a change copies a block of twelve statements from `orders.py` into `report.py`. The check reports one finding, on the first line of the copy in `report.py`, naming the lines in `orders.py` it matches, and the change fails. `orders.py` gets no finding, since the change did not write it. Copies already in the code before the change are reported as held, and fail nothing.

## Context

[software-engineering:DEC-009-structure-lines-block] point 1 adds a check for duplicated code to the floor of checks ([software-engineering:DEC-005-floor-of-checks] point 1). Each language's capability decides its tool and the smallest block of code it counts. The check reports its finding on the lines of the copy the change added, so the comparison with the base sets it on the change that wrote the copy. The general page of good practice leaves the copied helper to this check: a function is never copied whole from one module into another, and where the language's floor holds a check for duplicated code, that case is the floor's (DEC-009 point 2).

[software-engineering-python:DEC-001-python-floor] decides Python's bundle for the floor: ruff, pyright, and a counter of the bundle's own that reads Python's syntax tree. This record adds the duplicate-code check to it.

Two facts shape the choice:

- **One side cannot tell the copy from the original.** The floor counts findings by bundle, tool, rule and file, each under the file its line came from at the base, and a finding is new where its file's count rises (DEC-005 point 7). A copy is two blocks alike, and one call of the bundle's command checks one side and sees both. A finding on each block raises the original's count too, so the change fails on a file it did not write. Only the floor's check knows which lines the change added.
- **No Python linter reports on the copy's lines.** ruff has no rule on duplicated code. pylint's `duplicate-code` compares lines of text, not syntax, and reports each set of alike lines as one message that lists every place in its text, not as a finding on a line of the copy.

A probe on project-kit's own Python, on 4 December 2026, read its 1,232 files and its last 300 commits that changed Python, from 5 November to 3 December 2026. It compared blocks as point 2 does, but with names kept, and counted a commit's added lines as git's diff gives them, so a moved block counted as added. For each smallest size, it counted the commits that would have failed because they added a line to a block alike another:

| Smallest size, in statements | 1 | 2 | 3 | 4 | 5 | 6 | 8 | 10 | 12 |
|---|---|---|---|---|---|---|---|---|---|
| A run of statements: commits failed, of 300 | | | | 124 | | 47 | 18 | 7 | 2 |
| A function copied whole: commits failed, of 300 | 85 | 56 | 41 | 26 | 13 | | | | |

Each failure sampled was a real copy: a test's set-up copied into another test file, a whole test copied into another, a fixture, a helper copied between two packages, a block copied within one file. Comparing local names by their first appearance, in a form a little looser than point 2's, found between 7 and 18 per cent more copies in the tree, and those sampled were copies adapted by a rename.

## Decision

**Python's duplicate-code check is a finder of copies of the bundle's own, on Python's syntax tree with local names set aside, counting a run of eight statements or a function copied whole from two statements in its body, and reporting a finding on each copy the change added, never on the block it copied.**

### 1. A finder of the bundle's own, reading the whole program

- **A script of the bundle's.** The finder is run by the project's interpreter, with the standard library alone, as the counter is ([software-engineering-python:DEC-001-python-floor] point 3), so it parses the syntax of the Python the project writes.
- **The whole program.** A copy's original may lie in any file, so the finder reads every file the bundle covers in the tree under check, and the bundle's entry declares it a tool that reads the whole program. It runs over the program at the head and at the base, as [software-engineering:DEC-005-floor-of-checks] point 2 runs such a tool, within the command's time bound.
- **Stub files are not read,** neither for copies nor as originals. A stub mirrors an interface written elsewhere, as DEC-001 point 1 says in leaving it unmeasured, and stubs repeat one shape by design.
- **A file that does not parse** gives ruff's finding alone, as DEC-001 point 1 decides for the counter, and is read as no original.

### 2. What makes two blocks alike

Two blocks are alike where their syntax trees are the same once these are set aside:

- **Layout, comments and docstrings.**
- **Local names.** Each name the function holding the block binds, its parameters among them, is compared by the order in which it first appears in the block, not by its spelling. At a module's or a class's top level, each name the block itself binds is compared so. A copy whose local variables were renamed is still a copy.
- **A function's own name,** where its definition is compared whole (point 3), since a copy may be renamed.

Every other name, each attribute and each constant must be the same, so two blocks that call different functions or read different fields are not alike. An import statement belongs to no block, so a list of imports that modules share is no copy.

### 3. The smallest blocks it counts

A block's size is its statements, counted as the counter counts a function's ([software-engineering-python:DEC-001-python-floor] point 4).

- **A run of eight statements.** Consecutive statements in one body, such as a module's, a class's, a function's or a branch's, that hold eight statements or more, alike another such run.
- **A function copied whole, from two statements.** A function whose parameters and body are alike another function's, whose body holds two statements or more. So the helper the general page leaves to the floor is found below a run's size. A body that counts fewer, such as one that only makes a call or returns one, is not counted, nor a declaration under `typing.overload`.
- **One finding for each copy, however long.** A *group* is the blocks alike one another, and each block in it is the longest alike the others. A block that carries a finding (point 4) gives one, on its first line, whose message names the other blocks of its group by file and line.

### 4. The finding lands on the copy the change added

The floor's check gives the bundle's command, at the head, the lines the change added in each file it touches: the lines with no origin at the base ([software-engineering:DEC-005-floor-of-checks] point 7).

- **The original carries none.** In each group, the one block that holds no line the change added, where there is exactly one, is the block the change copied, and carries no finding. Every other block of the group carries one.
- **At the base, nothing is added,** so every block of a group carries a finding there.

So a change that copies a block fails on the copy's file alone. A group the base already held carries the same findings at both sides, held, also where the change edits one of its blocks or renames a file that holds one. A change that writes two blocks alike fails on both, since it wrote each.

### 5. Exceptions, and the numbers a project owns

- **An exception for one copy:** the counter's form, `# floor: allow[duplicate-code]` followed by `# <reason>`, on the copy's first line, which for a function copied whole is its `def` line, or, for a whole file, on a line of its own before the file's first statement. `duplicate-code` is the finder's rule, and joins the names that form takes ([software-engineering-python:DEC-001-python-floor] point 7). Code that must stand alone on purpose, such as scripts shipped apart that cannot import each other, takes the exception, or an exclusion from the finder, with its reason ([software-engineering:DEC-005-floor-of-checks] point 8).
- **The numbers:** `duplicate-run`, eight, and `duplicate-function`, two, in the bundle's numbers beside the counter's. A project sets its own in the same table of its `pyproject.toml`, and the command prints the numbers in force with the counter's (DEC-001 points 8 and 9). A higher number finds fewer copies, so it is a loosening, which carries its reason (DEC-005 point 10).

### 6. Tests meet the same numbers

Test code is held as other code ([software-engineering:DEC-005-floor-of-checks] point 11). A test that copies another's set-up shares it instead, through a fixture or a helper both import.

## Rationale

**Why a finder of the bundle's own.** The finding must land on the copy (DEC-009 point 1), and no tool knows which block is the copy without the lines the change added. pylint's check would add a linter and its parser to every project's lock for one rule, compares lines rather than syntax, and reports a set of places as one message, so the bundle would parse text no tool promises to keep. The counter already reads Python's syntax tree with the standard library on the project's interpreter, and the finder reads it the same way.

**Why the syntax tree.** Layout and comments change nothing the code does, so a copy reformatted or recommented is still a copy. The formatter already makes layout one way, but a docstring or a comment added to a copy should not hide it.

**Why local names are set aside.** A finding names the copy, and a change can clear it by deleting the copy or by importing the original. A finder fooled by renaming one variable would teach the change a third way, which keeps the copy, the reflex the floor exists to prevent. Names from outside the block, the functions it calls and the fields it reads, are what the code does, so they must match, and two blocks of one shape doing different work stay apart.

**Why eight statements.** No Python linter ships a size counted in statements. A run of four statements would have failed 124 of project-kit's last 300 commits that changed Python, and pylint's default of four lines catches at least as many, since each statement takes a line or more. Six statements would have failed 47. Eight failed 18, each of those sampled a real copy, and ten missed copies between packages and within one file. The probe is an upper bound, since it counted moved blocks as added and kept names, and the number is the project's to change (DEC-005 point 10).

**Why a function copied whole from two statements.** The general page leaves the copied helper to the floor (DEC-009 point 2), and the helpers project-kit#2658 found copied between scripts were short. A function whose parameters and body are both alike another's is a copy whatever its size, so it needs no run's margin against shapes repeated by chance. Two statements would have failed 56 of the 300 commits, 19 of them outside tests, and every one sampled was a copy, from a helper that walks nested keys to a whole test copied into another file. A body that counts fewer than two is left out, since a one-line wrapper repeated is rarely a helper worth sharing, and a declaration under `typing.overload` holds no body.

**Why the failures cost little.** The builder runs the floor while it builds (RS-SWE-001), so a copy fails in the builder's own run, and the builder imports the original or moves both into a module they share before a reviewer reads the change.

**Why the original carries no finding, and only a lone one.** A block that holds no added line and has no other such block in its group was alike nothing before the change, so the change copied it. Where two or more blocks of a group hold no added line, they were copies of each other at the base, so each keeps its finding, held, and a new copy beside them is new in whatever file it lands. A change that edits an old copy, a formatter's reflow among them, leaves a group the base held at the count it had.

**Why old copies are reported.** The floor reports what the base held as held, and fails nothing on it (DEC-005 point 3). Reporting every block of a group at the base keeps the comparison the same at both sides, and shows the project the copies it already carries.

**Why tests too.** Agents wrote tests as they wrote the rest, and the probe's failures were most often a test's set-up copied into another file. A shared fixture says once what each test needs, and a fix to it reaches every test.

**The costs.**

- **Many changes fail at first.** Together, the two sizes would have failed between 56 and 74 of project-kit's 300 commits, in code agents wrote under no such check. Each failure asks the change to share the code it copied.
- **A floor older than the added lines.** A floor's check that gives the command no added lines leaves every block of a group carrying a finding, so a change that copies fails on the original's file too. It still fails, and names both.
- **A copy hidden behind an edit.** A change that edits one block of an old pair and adds a new copy in the file of the other leaves the counts as they were, so the new copy passes.
- **The whole program read twice.** The finder reads every covered file at the head and at the base. The probe read project-kit's 1,232 files at eight sizes in about 25 seconds, so one size fits well within the command's bound.

### Alternatives considered

- **pylint's `duplicate-code`.** Rejected, as "Why a finder of the bundle's own" says.
- **jscpd, or PMD's copy finder.** Rejected: each comes from another language's package manager, so it is not in the project's Python lock, which the bundle runs every tool from (DEC-001 point 3).
- **Blocks compared with every name kept.** Rejected: a renamed variable would hide a copy, as "Why local names are set aside" says.
- **Every name erased.** Rejected: two blocks of one shape calling different functions would match, and a finding the change cannot clear by sharing code would be argued away.
- **Four lines, pylint's default.** Rejected: a run of four statements would have failed 124 of 300 commits, two in five, and four lines catch at least as many.
- **Six or ten statements.** Not taken: six failed 47 of 300 commits, ten let copies between packages pass. Each is a number a project may set.
- **A function copied whole from three statements or more.** Not taken: three would have failed 41 commits rather than 56, and a helper of two statements copied whole would pass both the floor and the review, which leaves that case to the floor.
- **A finding on every block of a group.** Rejected: a change that copies a block would fail on the original's file too, which DEC-009 point 1 rules out.
- **The original picked by path and line.** Rejected: it picks the copy wherever the copy's path sorts first, and a rename that reorders two files makes a held copy new.
- **Findings on added blocks alone, and none at the base.** Rejected: a change that reflows one block of an old pair would fail on a copy it did not make.
- **Tests left out.** Rejected, as "Why tests too" says.

## Implications

- **This record rests on [software-engineering:DEC-009-structure-lines-block]** and refines [software-engineering-python:DEC-001-python-floor].
- **What it asks of the slot's companion schema:** that the document a bundle's command takes at the head names, for each file to check, the lines the change added. The Task that builds it decides whether the addition raises the point's version (COR-053 point 5), and until a floor gives the lines, the cost above holds. A schema that decides otherwise comes with an edit to this record, for a person to accept.
- **Edits to [software-engineering-python:DEC-001-python-floor],** made in this change once a person accepts this record, their words shown first (COR-066 point 5), each with *(refinement per [software-engineering-python:DEC-002-duplicate-code-check])*:
  - **Its summary and its Decision's top line** name a finder of copies of the bundle's own beside the counter.
  - **Point 1** says that a stub file is also not read for copies.
  - **Point 2** adds the finder as a tool that reads the whole program.
  - **Point 7** adds `duplicate-code` to the names the form `# floor: allow[...]` takes, on a copy's first line.
  - **Point 8** says the numbers in force include the finder's.
  - **Point 9** says the bundle's numbers file holds the finder's numbers, and the project's table takes `duplicate-run` and `duplicate-function`, which the bundle keeps for good.
- **The software-engineering-python README** lists this record under its decisions once it is accepted. It describes the finder in the Task that builds it.
- **Tasks the coordinator files under project-kit#3628,** each citing this record:
  - the finder's build in the Python bundle, which DEC-009 names: its comparison, its numbers, its exception and its tests on the cases of point 4;
  - the floor's check giving the head's document the lines the change added, a change to software-engineering's check and its companion schema, built before or with the finder.
- **Surface change:** declared by the Tasks that build it. This record ships nothing.
- **No migration:** no file a project owns changes.
