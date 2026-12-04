---
id: DEC-002
title: Python's copies are found on the syntax tree, with local names set aside
status: accepted
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** `software-engineering-python` finds duplicated code with a script of its own, which reads Python's syntax tree as its counter does. Two pieces of code are copies where they are the same once layout, comments and docstrings are set aside, even where the copy renamed its local variables. It counts a run of eight statements or more, and a function copied whole from two statements in its body. It reports each block of code alike other code, and the floor's check tells the copy a change wrote from the code it copied, from where each block's lines came. Say a change copies twelve statements from `orders.py` into `report.py`. The check fails on one finding, on the first line of the copy in `report.py`, naming the lines in `orders.py` it matches. `orders.py` carries no finding, since the change did not write it. Copies already in the code before the change are reported as held, and fail nothing while a change writes nothing into them.

## Context

[software-engineering:DEC-009-structure-lines-block] point 1 adds a check for duplicated code to the floor of checks ([software-engineering:DEC-005-floor-of-checks] point 1). Each language's capability decides its tool and the smallest *stretch* it counts, a piece of code alike other code ([software-engineering:DEC-010-copy-findings-by-origin] point 1). The general page of good practice leaves the copied helper to this check: a function is never copied whole from one module into another, and where the language's floor holds a check for duplicated code, that case is the floor's (DEC-009 point 2).

[software-engineering:DEC-010-copy-findings-by-origin] decides how the floor tells a copy from the code it copied, for every language. A bundle reports, from the code alone, each block of code alike other code as a copy finding that names the block's lines. The floor's check gives each block its standing from where its lines came at the base, so a change fails on the copy it wrote and never on the code it copied. Each language's record decides what makes two pieces of code alike and the smallest stretch counted.

[software-engineering-python:DEC-001-python-floor] decides Python's bundle for the floor: ruff, pyright, and a counter of the bundle's own that reads Python's syntax tree. This record adds the duplicate-code check to it.

No Python linter reports copies as DEC-010 asks. ruff has no rule on duplicated code. pylint's `duplicate-code` compares lines of text, not syntax, and reports each set of alike lines as one message that lists every place in its text, not as a finding on a block's lines.

A probe on project-kit's own Python, on 4 December 2026, read its 1,232 files and its last 300 commits that changed Python, from 5 November to 3 December 2026. It compared code as point 2 does, but with names kept, and counted a commit's added lines as git's diff gives them, so moved code counted as added. For each smallest size, it counted the commits that would have failed because they added a line to a stretch alike another:

| Smallest size, in statements | 1 | 2 | 3 | 4 | 5 | 6 | 8 | 10 | 12 |
|---|---|---|---|---|---|---|---|---|---|
| A run of statements: commits failed, of 300 | | | | 124 | | 47 | 18 | 7 | 2 |
| A function copied whole: commits failed, of 300 | 85 | 56 | 41 | 26 | 13 | | | | |

Each failure sampled was a real copy: a test's set-up copied into another test file, a whole test copied into another, a fixture, a helper copied between two packages, code copied within one file. Comparing local names by their first appearance, in a form a little looser than point 2's, found between 7 and 18 per cent more copies in the tree, and those sampled were copies adapted by a rename.

## Decision

**Python's duplicate-code check is a finder of copies of the bundle's own, on Python's syntax tree with local names set aside, counting a run of eight statements or a function copied whole from two statements in its body, and reporting each block of code alike other code as [software-engineering:DEC-010-copy-findings-by-origin] has a bundle do.**

### 1. A finder of the bundle's own, reading the whole program

- **A script of the bundle's.** The finder is run by the project's interpreter, with the standard library alone, as the counter is ([software-engineering-python:DEC-001-python-floor] point 3), so it parses the syntax of the Python the project writes.
- **The whole program.** A copy's original may lie in any file, so the finder reads every file the bundle covers in the tree under check, and the bundle's entry declares it a tool that reads the whole program. It runs over the program at the head and at the base, as [software-engineering:DEC-005-floor-of-checks] point 2 runs such a tool, and, where DEC-010 point 3 asks, once more on the base as ruff's formatter writes it, each run within the command's time bound.
- **Stub files are not read,** neither for copies nor as originals. A stub mirrors an interface written elsewhere, as DEC-001 point 1 says in leaving it unmeasured, and stubs repeat one shape by design.
- **A file that does not parse** gives ruff's finding alone, as DEC-001 point 1 decides for the counter, and is read as no original.

### 2. What makes two pieces of code alike

Two pieces of code are alike where their syntax trees are the same once these are set aside:

- **Layout, comments and docstrings.**
- **Local names.** Each name the function holding the code binds, its parameters among them, is compared by the order in which it first appears in the code, not by its spelling. At a module's or a class's top level, each name the code itself binds is compared so. A copy whose local variables were renamed is still a copy.
- **A function's own name,** where its definition is compared whole (point 3), since a copy may be renamed.

Every other name, each attribute and each constant must be the same, so two pieces of code that call different functions or read different fields are not alike. An import statement belongs to no stretch, so a list of imports that modules share is no copy.

### 3. The stretches it counts, and the blocks it reports

A *stretch* is a piece of code alike other code (DEC-010 point 1). Its size is its statements, counted as the counter counts a function's ([software-engineering-python:DEC-001-python-floor] point 4).

- **A run of eight statements.** Consecutive statements in one body, such as a module's, a class's, a function's or a branch's, alike consecutive statements elsewhere, taken as far before and after as the two stay alike, where that holds eight statements or more.
- **A function copied whole, from two statements.** A function whose parameters and body are alike another function's, whose body holds two statements or more. So the helper the general page leaves to the floor is found below a run's size. A body that counts fewer, such as one that only makes a call or returns one, is not counted, nor a declaration under `typing.overload`. The stretch runs from its `def` line to its last line.
- **Blocks, as DEC-010 point 1 forms them.** The stretches of one file that share a line form one block. So a function copied whole, whose body is also a run of eight, is one block; a run inside a branch that lies within a longer run around it is one block; and code alike other code at two lengths, such as part of an old copy copied again, is one block in each file.
- **A block's lines of code** are the lines that hold its statements, leaving out blank lines, lines that hold only a comment, and the lines of a docstring, which the comparison sets aside.
- **One finding for each block,** on its first line, whose message names each stretch alike a part of it by file and lines.

### 4. The floor's check sets the finding on the copy

The finder reports every block at the head and at the base, from the code alone, as [software-engineering:DEC-010-copy-findings-by-origin] point 1 asks. The floor's check gives each block its standing as DEC-010 point 2 decides, and point 5 there traces each case.

The floor traces those origins against the base as the bundle's formatter writes it (DEC-010 point 3). Asked by the floor's check for the base's touched files so, the command prints each as ruff's formatter writes it under the settings in force, and a file that does not parse as it stands. Asked for its copy findings alone, on the base formatted, it runs only its finder: neither ruff's checks, nor pyright, nor the counter.

### 5. Exceptions, and the numbers a project owns

- **An exception for one copy:** the counter's form, `# floor: allow[duplicate-code]` followed by `# <reason>`, on any line of the block, written by custom on its first line, which for a function copied whole is its `def` line, or, for a whole file, on a line of its own before the file's first statement. Any line of the block, and not its first alone, since a block is every stretch of a file that shares a line: its first line moves where another stretch comes to overlap it, also through a change in another file, and an exception tied to the first line would then stop applying with no warning, leaving a held finding in its place. `duplicate-code` is the finder's rule, and joins the names that form takes ([software-engineering-python:DEC-001-python-floor] point 7). The finder still reports an excepted block, marked excepted, as DEC-010 point 1 asks. Code that must stand alone on purpose, such as scripts shipped apart that cannot import each other, takes the exception, or an exclusion from the finder, with its reason ([software-engineering:DEC-005-floor-of-checks] point 8).
- **The numbers:** `duplicate-run`, eight, and `duplicate-function`, two, in the bundle's numbers beside the counter's. A project sets its own in the same table of its `pyproject.toml`, and the command prints the numbers in force with the counter's (DEC-001 points 8 and 9). A higher number finds fewer copies, so it is a loosening, which carries its reason (DEC-005 point 10).

### 6. Tests meet the same numbers

Test code is held as other code ([software-engineering:DEC-005-floor-of-checks] point 11). A test that copies another's set-up shares it instead, through a fixture or a helper both import.

## Rationale

**Why a finder of the bundle's own.** The floor needs each block of code alike other code with its lines of code (DEC-010 point 1), and no Python linter reports one. pylint's check would add a linter and its parser to every project's lock for one rule, compares lines rather than syntax, and reports a set of places as one message, so the bundle would parse text no tool promises to keep. The counter already reads Python's syntax tree with the standard library on the project's interpreter, and the finder reads it the same way.

**Why the syntax tree.** Layout and comments change nothing the code does, so a copy reformatted or recommented is still a copy. The formatter already makes layout one way, but a docstring or a comment added to a copy should not hide it.

**Why local names are set aside.** A finding names the copy, and a change can clear it by deleting the copy or by importing the original. A finder fooled by renaming one variable would teach the change a third way, which keeps the copy, the reflex the floor exists to prevent. Names from outside the code, the functions it calls and the fields it reads, are what the code does, so they must match, and two pieces of one shape doing different work stay apart.

**Why a run is taken as far as it stays alike.** A run cut at a fixed size would report one copy as several, and a copy longer than its smallest size would carry a finding for each window of it. Taken as far as both sides stay alike, one copy is one stretch. Where code is alike other code at two lengths, the stretches of one file join into one block (point 3), so no line is reported twice.

**Why eight statements.** No Python linter ships a size counted in statements. A run of four statements would have failed 124 of project-kit's last 300 commits that changed Python, and pylint's default of four lines catches at least as many, since each statement takes a line or more. Six statements would have failed 47. Eight failed 18, each of those sampled a real copy, and ten missed copies between packages and within one file. The probe is an upper bound, since it counted moved code as added and kept names, and the number is the project's to change (DEC-005 point 10).

**Why a function copied whole from two statements.** The general page leaves the copied helper to the floor (DEC-009 point 2), and the helpers project-kit#2658 found copied between scripts were short. A function whose parameters and body are both alike another's is a copy whatever its size, so it needs no run's margin against shapes repeated by chance. Two statements would have failed 56 of the 300 commits, 19 of them outside tests, and every one sampled was a copy, from a helper that walks nested keys to a whole test copied into another file. A body that counts fewer than two is left out, since a one-line wrapper repeated is rarely a helper worth sharing, and a declaration under `typing.overload` holds no body.

**Why the failures cost little.** The builder runs the floor while it builds (RS-SWE-001), so a copy fails in the builder's own run, and the builder imports the original or moves both into a module they share before a reviewer reads the change.

**Why tests too.** Agents wrote tests as they wrote the rest, and the probe's failures were most often a test's set-up copied into another file. A shared fixture says once what each test needs, and a fix to it reaches every test.

**The costs.**

- **Many changes fail at first.** Together, the two sizes would have failed between 56 and 74 of project-kit's 300 commits, in code agents wrote under no such check. Each failure asks the change to share the code it copied.
- **The whole program read up to three times.** The finder reads every covered file at the head and at the base, and, where the head holds a copy and ruff's formatter changes a touched file of the base, again at the base as that formatter writes it (DEC-010 point 3). That third run is the finder's alone, so pyright, the bundle's costliest tool, runs twice as before. Where the formatter leaves the base's touched files as they stand, the common case, the finder runs twice. The probe read project-kit's 1,232 files at eight sizes in about 25 seconds, so three reads at one size fit well within the command's bound.
- **The costs of telling the copy by its lines,** such as an old copy whose local names a change renames failing, or a statement added to both copies of an old pair, are DEC-010's, as its costs say.

### Alternatives considered

- **pylint's `duplicate-code`.** Rejected, as "Why a finder of the bundle's own" says.
- **jscpd, or PMD's copy finder.** Rejected: each comes from another language's package manager, so it is not in the project's Python lock, which the bundle runs every tool from (DEC-001 point 3).
- **Pieces of code compared with every name kept.** Rejected: a renamed variable would hide a copy, as "Why local names are set aside" says.
- **Every name erased.** Rejected: two pieces of one shape calling different functions would match, and a finding the change cannot clear by sharing code would be argued away.
- **Four lines, pylint's default.** Rejected: a run of four statements would have failed 124 of 300 commits, two in five, and four lines catch at least as many.
- **Six or ten statements.** Not taken: six failed 47 of 300 commits, ten let copies between packages pass. Each is a number a project may set.
- **A function copied whole from three statements or more.** Not taken: three would have failed 41 commits rather than 56, and a helper of two statements copied whole would pass both the floor and the review, which leaves that case to the floor.
- **The finder told the lines the change added, picking the copy itself.** Rejected, as [software-engineering:DEC-010-copy-findings-by-origin] decides: its findings would depend on the change, and each language would carry the rule again.
- **Runs counted in windows of a fixed size.** Rejected, as "Why a run is taken as far as it stays alike" says.
- **Tests left out.** Rejected, as "Why tests too" says.

## Implications

- **This record rests on [software-engineering:DEC-009-structure-lines-block] and [software-engineering:DEC-010-copy-findings-by-origin],** is accepted no earlier than DEC-010, and refines [software-engineering-python:DEC-001-python-floor].
- **Edits to [software-engineering-python:DEC-001-python-floor],** made in this change once a person accepts this record, their words shown first (COR-066 point 5), each with *(refinement per [software-engineering-python:DEC-002-duplicate-code-check])*:
  - **Its summary and its Decision's top line** name a finder of copies of the bundle's own beside the counter.
  - **Point 1** says that, of a file that does not parse, the command drops what the finder reports too, and the finder reads it as no original, and that a stub file is also not read for copies.
  - **Point 2** adds the finder as a tool that reads the whole program, and says that the command, asked by the floor's check, prints the base's touched files as ruff's formatter writes them, and, asked for copy findings alone, runs only the finder.
  - **Point 3** names the finder among the tools the command runs from the project's environment, and says that the finder, as the counter, is a script of the bundle's that the environment's interpreter runs with the standard library alone.
  - **Point 7** adds `duplicate-code` to the names the form `# floor: allow[...]` takes, on any line of a copy's block or, for a whole file, on a line of its own before the file's first statement.
  - **Point 8** says the numbers in force include the finder's.
  - **Point 9** says the bundle's numbers file holds the finder's numbers, and the project's table takes `duplicate-run` and `duplicate-function`, which the bundle keeps for good.
- **The software-engineering-python README** lists this record under its decisions once it is accepted. It describes the finder in the Task that builds it.
- **A Task the coordinator files under project-kit#3628,** citing this record: the finder's build in the Python bundle, which DEC-009 names: its comparison, its stretches and blocks, its numbers, its exception, its answer with the base as ruff's formatter writes it, its run of the finder alone when asked for copy findings alone, and its tests on the cases of DEC-010 point 5 in Python, a function copied whole with a long body, a run inside a branch, code written into an old copy and an old copy reformatted among them. Its tests also hold an exception to its block where the block's first line moves, as another stretch comes to overlap it, in the same file or through a change in another. It is built with or after DEC-010's Task, which gives the floor copy findings.
- **Surface change:** declared by the Task that builds it. This record ships nothing.
- **No migration:** no file a project owns changes.
