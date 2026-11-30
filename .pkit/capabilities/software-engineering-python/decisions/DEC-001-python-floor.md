---
id: DEC-001
title: Python code meets the floor through ruff, pyright and a counter of the bundle's own
status: proposed
date: 2026-11-30
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** `software-engineering-python` fills software-engineering's floor for Python. ruff lints and formats the code, pyright checks its types in standard mode, and a counter of the bundle's own measures sizes and complexity. The starting numbers are the ones Python's linters ship as their defaults: 1,000 lines a file, 50 statements a function, a complexity of 10 and five parameters. Tests meet the same numbers, but a test function's parameters are not counted, since its fixtures arrive through them. Every tool runs from the project's own Python environment, which the project installs, and reaches no network. The bundle ships the tools' settings as its own files, and the software-engineer adds one line for each tool to the project's configuration, writing that configuration where the project has none, in the change it builds.

## Context

[software-engineering:DEC-005-floor-of-checks] decides a floor of checks that tools hold on a project's code, and a slot through which a capability for each language fills it (point 4). A bundle's entry declares the files it covers, its tools, the settings files it ships, the files of its environment, its command and the command's time bound. The command prints its findings, its measures and each tool's effective settings in the forms the point's schema gives. Each bundle's record says how its language counts each limit, how it names a function where one name holds several definitions, how its base's run resolves the project's modules to the base's copy (point 7), and the forms of suppression its tools honour (point 8).

Python is the first language. Both code bases read for project-kit#2658 were Python, written by agents with no linter, no type checker and no limit. Their worst files held 2,000 lines and more, and their hardest logic sat in functions of about 200 lines (project-kit#2658, its comment of 27 November 2026).

## Decision

**`software-engineering-python` fills the floor for Python with ruff for lint and format, pyright in standard mode for types, and a counter of its own for sizes and complexity, all run from the project's own environment, starting at the linters' defaults: 1,000 lines a file, 50 statements a function, a complexity of 10 and five parameters.**

### 1. The files it covers

Python source and stub files, `*.py` and `*.pyi`, wherever they lie in the repository. A notebook is not covered, so a touched notebook is reported as covered by no bundle.

### 2. Its tools, and its command's time bound

- **ruff** lints and formats. Each reads one file at a time.
- **pyright** checks types. It reads the whole program.
- **The bundle's counter** measures each file's lines, and each function's lines, complexity and parameters, from Python's own syntax tree. It reads one file at a time.
- **Five minutes a call.** The bundle's entry declares that one call of its command may run five minutes (DEC-005 point 5). A project whose program needs longer sets a longer bound in the floor's project file.

### 3. The project's environment

- **One environment, the project's.** The bundle's command runs ruff, pyright and its counter from the project's Python environment: the virtual environment the run has active, and otherwise the one at the repository's root under the name `.venv`. It says which it used. Where it finds neither, or a tool is not in it, that tool is missing (DEC-005 point 6).
- **The project installs the tools.** ruff and pyright are among the project's own development packages, at the versions its lock fixes. The bundle installs nothing.
- **Never through `uv run`.** The bundle's command runs the tools of the environment it found directly, and never through `uv run` or another runner that first brings the environment in line with its lock, since that may reach the network and write the environment (DEC-005 point 5).
- **pyright brings its runtime and itself.** pyright runs on Node. The project installs pyright with its `nodejs` extra, so the runtime comes from the lock. pyright's Python package carries the pyright it runs. The bundle runs it so that it uses that pyright, and with its check for a newer release switched off, so a run fetches nothing and reaches no network (DEC-005 point 5).
- **pyright reads the project's packages.** The bundle's command gives pyright that environment's interpreter, so it resolves imports against the packages the project installs.
- **The base's run resolves the project's modules to the base's copy** (DEC-005 point 7). The bundle runs pyright on the base's copy with the copy as its project root, so the extra paths and the roots of the execution environments the configuration names resolve at the copy, never in the working tree. The path entries that an install of the project's own package in place adds to the environment, its editable `.pth` entries, point at the working tree, which is the head's, so the bundle keeps them out of the base's run. ruff and the counter read each file alone and follow no import, so they read the copy's files as given.
- **The counter parses with the project's interpreter.** The counter is a script of the bundle's, run by the environment's interpreter, so it reads the syntax of the Python the project writes. It uses the standard library alone, and runs on every version of Python the bundle's README names.

### 4. Its starting numbers, and how each is counted

- **A file: 1,000 lines,** pylint's default for a module, counted as the file has them, blank lines and comments included.
- **A function: 50 statements,** the default of ruff's rule PLR0915 and of pylint's, counted as that rule counts them, so a docstring, a comment and a blank line do not count.
- **Complexity: 10,** the default of ruff's rule C901, a function's McCabe complexity counted as that rule counts it, nested functions as that rule treats them.
- **Parameters: five,** the default of ruff's rule PLR0913 and of pylint's: each parameter of a function, keyword-only and variadic ones included, but the first parameter of a method that takes its instance or class.

Tests meet the same numbers, with one exception: a test function's parameters, and a fixture's, are not counted. A test function is one whose name starts with `test` in a test file, which is a file named `test_*.py` or `*_test.py`, or `conftest.py`. A fixture is a function decorated as a pytest fixture. A test file that would pass its limit is split by what it tests.

### 5. How it names a function

A function's name, in the floor's key (DEC-005 point 7), is its qualified name: the classes and functions that enclose it and its own name, joined by dots.

- **A property's accessors** share one name, so a setter and a deleter take the accessor's name after it, as `Account.balance.setter`. The getter takes the property's name alone.
- **A declaration under `typing.overload`** holds no body, and is not measured. The definition that implements it is the item.
- **Other definitions of one name in one scope,** such as one under each branch of a condition, are one item, measured at the largest of their values (DEC-005 point 7).

### 6. What its settings select

- **ruff's lint** starts from ruff's own default rules, which find code that cannot run or does not do what it says. It adds the family that finds likely bugs (`B`), and refuses a suppression that names no rule (`PGH004`). It does not select ruff's rules on complexity or on the number of parameters, since the counter measures them, so no measure is counted twice.
- **ruff's format** keeps ruff's defaults.
- **pyright** checks in its standard mode, and honours no `# type: ignore`, since that comment names no rule.
- **A tightening is the project's,** such as pyright's strict mode for a directory, or a family of rules ruff offers. It asks for no reason (DEC-005 point 10).

### 7. The forms of suppression, and where each reason goes

Each form names its rules, and gives its reason in a comment after the form on the same line, where the tool reads it so. Where the tool reads the form only alone on its line, the reason is a comment on the line directly above it.

- **Exceptions, for one line:** ruff's `# noqa: <rules>` and pyright's `# pyright: ignore[<rules>]`, each followed by `# <reason>`.
- **Exceptions, for one item:** the counter's `# floor: allow[<measures>]`, followed by `# <reason>`, on a function's `def` line, or for a file's lines, on a line of its own before the file's first statement. Its measures are `file-lines`, `function-lines`, `complexity` and `parameters`.
- **Loosenings, wider than a line** (DEC-005 point 8): ruff's `# ruff: noqa: <rules>` for a whole file, followed by `# <reason>`; the formatter's `# fmt: skip`, followed by `# <reason>`; the formatter's `# fmt: off`, which ruff reads only alone on its line, with its reason above it; and a pyright comment for a file that lowers its mode, such as `# pyright: basic`, or a rule's severity, which pyright also reads only alone, with its reason above it.
- **Refused:** a `# ruff: noqa` or `# noqa` that names no rule, and a `# pyright: ignore` that names none. Each is a finding of the bundle's own (DEC-005 point 8).

### 8. How it reads each tool's effective settings

- **ruff** shows the settings it applies to a file, once it has read every configuration that reaches it, and the bundle's command reads them there.
- **pyright** shows no such list, so the bundle's command resolves them as pyright does: the configuration pyright reads for the file, what that configuration extends, the execution environment the file falls under, and the file's own comments.

### 9. How its settings reach the project

The bundle ships ruff's settings, pyright's settings and the counter's numbers as files of its own. The floor's check prints the line each tool's configuration takes, and the software-engineer writes it in the change it builds (DEC-005 point 9). Where the project has no `pyproject.toml`, it writes one, listing ruff and `pyright[nodejs]` as development tools, and for a project of scripts rather than a package, telling uv not to install the project itself; it runs `uv sync` and commits the lock with it. The lines:

- **ruff:** `extend`, naming the bundle's file, in the project's ruff configuration.
- **pyright:** `extends`, naming the bundle's file, in the project's pyright configuration.
- **The counter** reads the bundle's numbers, and any the project sets in a table of its own in the project's `pyproject.toml`.

The bundle keeps the paths these lines name for good, and a settings file it ever moves leaves at its old path a file that extends the new one (DEC-005 point 9). A project changes a number where each tool reads it, and gives each loosening its reason as DEC-005 point 10 says.

### 10. The files of its environment

The project's `pyproject.toml`, its ruff and pyright configuration files where it has them apart, the lock file that fixes the versions of its tools and of the packages pyright reads, and the bundle's own settings files. A change to one of them may change what is reported for code that did not change, so it touches every file the bundle covers (DEC-005 point 7).

### 11. Code that runs on another interpreter

pyright checks code in the environment the project's configuration gives it. Code that runs on another interpreter or import path, such as a script run by the system's `python3`, gets an execution environment of its own in the project's pyright configuration. Until it has one, the project excludes it from pyright with its reason (DEC-005 points 8 and 11). ruff and the counter hold such code as any other, since neither reads an environment.

## Rationale

**Why ruff.** One tool lints and formats, fast enough to run on every change, and reads its settings from the configuration a Python project already keeps. Its `extend` takes a file the bundle owns, with the project's own settings over it.

**Why pyright.** The floor's settings reach a project through one line that extends the bundle's file (DEC-005 point 9). pyright's configuration can extend another file, so the bundle ships pyright's settings and the project's configuration takes them in a line. mypy's configuration cannot extend another file, so the bundle could not ship mypy's settings for a project to extend, and each project would copy them.

**Why standard mode.** It reports the defects a run of the tests can miss, such as an optional value used unchecked or an argument of the wrong type, without asking every function and every test fixture to be annotated. Strict mode is a tightening a project may take where its code is used through its types, such as a package that others import, and may hold to it module by module.

**Why five minutes a call.** A call runs pyright over the whole program twice, at the head and at the base, beside ruff and the counter on the touched files, and pyright's time grows with the program and the packages it reads. Five minutes leaves room for a program of ordinary size on a slow machine, and still stops a call that hangs. The project of a larger program sets its own bound.

**Why the project's own environment.** pyright's findings depend on the packages it reads, and the floor's check measures the base and the head under one environment (DEC-005 point 7). The project's environment is the one its code runs in, and its lock fixes the versions of the tools beside the packages they read. A bundle that installed its own tools would keep a second environment beside the project's, and report on packages the code never runs with.

**Why pyright's runtime from the lock.** pyright's Python package runs pyright on Node: the Node its `nodejs` extra installs where there is one, else the host's, else one it downloads on its first run. A run that downloaded would break the floor's rule of no network, and a host without Node would fail the floor's check. The `nodejs` extra puts the runtime in the lock like any dependency.

**What a first run fetches, probed.** A probe in project-kit's own environment, on 29 November 2026, ran pyright 1.1.409 with nodejs-wheel-binaries 24.19.0, both from its lock, under an empty cache directory, logging every connection and every process the package started. The package's wheel carries pyright itself, and the package ran it with the Node of the `nodejs` extra, fetched nothing and wrote nothing to the cache. Run plainly, it made one connection, to PyPI, to check for a newer release, and printed a warning that one was out. Run with its JSON output, or with its warnings switched off, it made none. Its code fetches pyright through npm only where it is told to run a version other than the one it carries. So the `nodejs` extra, the pyright the package carries and its check for a newer release switched off are what keep a run off the network, and the bundle's command, which reads pyright's JSON output, holds all three on every run.

**Why never through `uv run`.** `uv run` brings the environment in line with the project's lock before it runs a command, which may download packages and write the environment. The floor's check measures the base and the head under one environment (DEC-005 point 7), so the environment must stay as it is through the run, and a bundle's command reaches no network (DEC-005 point 5).

**Why the base's run keeps the editable entries out.** An install of the project's own package in place, as `uv sync` makes of a project's package by default, adds to the environment a path entry that resolves the package's modules to the working tree. pyright reads those entries as it reads the environment's packages, so a base's run through them would type the base's callers against the head's code, and a signature change would break at both sides and pass (DEC-005 point 7).

**Why the counter runs on the project's interpreter.** Python's syntax grows from version to version, and a parser older than the project's code would fail on it. The project's interpreter reads what the project writes.

**Why a counter of its own.** The floor compares a size's measured value at the head with its value at the base (DEC-005 point 7). ruff reports complexity and parameters as findings, which count one item over its limit once whatever its value, so a function over its limit could grow unseen. ruff has no rule on the lines of a file. One counter on Python's own syntax tree measures all four as values, the same way.

**Why each measure is counted as a ruff rule counts it.** Statements and McCabe's measure leave choices open, such as how a boolean operator or a comprehension counts. Defining each as one rule counts it gives one answer, which a project can check against ruff, and a test of the counter can compare with it.

**Why the linters' defaults.** They are numbers Python's developers already know, from tools they already run, so the floor adds no number of its own to defend. They bind on the outliers that harmed the projects read for project-kit#2658, and leave ordinary code alone: a build of six steps an agent wrote under no floor, measured for project-kit#2658, met all four with no finding, while the agent-setup-advisor skill's scripts, grown by agents over ten days, broke them 46 times and held two files of about 3,600 lines. Each is the project's to change (DEC-005 point 10).

**Why tests meet the same numbers, but their parameters.** Agents wrote tests as they wrote the rest. A test file of thousands of lines is as hard to read, and split by what it tests it reads better. But a test function and a fixture receive their fixtures as parameters, so their parameters name what they use, not how much they do, and a limit on them would push tests to bundle fixtures for no reader's sake.

**Why likely bugs, and no rule of taste, in the lint.** The floor holds what a tool decides the same on every run, and asks a change to fix what it adds. A family that finds likely bugs earns its findings. A family of taste, such as the order of imports, would ask every change to fix findings that change nothing the code does. A project that wants one adds it as a tightening.

**Why each reason goes beside its form.** The bundle's command reads a reason where it reads the form. Where a tool would no longer read a form with text after it, as ruff's formatter does with `# fmt: off`, the line above is the nearest place the reason does not break it.

### Alternatives considered

- **flake8, black and isort.** Rejected: three tools and three configurations where one serves.
- **mypy.** Rejected: its configuration cannot extend a file the bundle ships, so the floor's one line could not reach it.
- **pyright in basic mode.** Rejected: it leaves out findings standard reports, which a run of the tests can miss.
- **pyright in strict mode.** Rejected as the start: it asks every function and fixture to be annotated, a cost a project may choose and the floor does not impose.
- **ruff's own rules for complexity and parameters, counted as findings.** Rejected: a finding per item cannot see an item over its limit grow.
- **The order of imports (`I`) in the lint.** Rejected: taste, which a change would pay to fix in every file it touches.
- **Limits of the floor's own choosing,** such as 600 lines a file, 60 lines a function and a complexity of 15. Rejected: numbers no tool ships, which each project would have to learn, for no gain the defaults miss.
- **A function's lines counted as the file shows them, docstring included.** Rejected: no linter ships a default for it, and a long docstring is not code a reader must follow.
- **A test function's parameters counted.** Rejected, as "Why tests meet the same numbers, but their parameters" says.
- **Tools installed by the bundle in an environment of its own.** Rejected, as "Why the project's own environment" says.

## Implications

- **The capability** fills software-engineering's slot with a contribution that carries the mandatory mark, at the point's version that ships the floor (DEC-005 point 4), and registers the command the floor's check runs. Its `requires_backbone` floor follows the backbone release that reads the mark on a contribution (DEC-005, Implications). Its README names the versions of ruff and pyright its settings are written for, and the versions of Python the counter runs on.
- **Built by project-kit#3631** (ruff end to end), **project-kit#3634** (the counter and the comparison of sizes) and **project-kit#3636** (pyright).
- **Until then, the capability ships this record and its README alone.** It is not registered, so no project installs a capability that fills nothing; project-kit#3631 registers it with the first tool it builds.
- **Surface change:** a new capability, declared by the Tasks that build it.
- **No migration.** A new capability changes nothing a project already has.
