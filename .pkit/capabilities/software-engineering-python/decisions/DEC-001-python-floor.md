---
id: DEC-001
title: Python code meets the floor through ruff, pyright and a counter of the bundle's own
status: accepted
date: 2026-12-01
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** `software-engineering-python` fills software-engineering's floor for Python. ruff lints and formats the code, pyright checks its types in standard mode, a counter of the bundle's own measures sizes and complexity, and a finder of copies of the bundle's own finds duplicated code (refinement per [software-engineering-python:DEC-002-duplicate-code-check]). The starting numbers are the ones Python's linters ship as their defaults: 1,000 lines a file, 50 statements a function, a complexity of 10 and five parameters. Tests meet the same numbers, but a test function's parameters are not counted, since its fixtures arrive through them. The counter also holds comments to what a tool can count: no more than three comment lines in a row, and a docstring of one paragraph, starting numbers the floor's trial tries before they are held for good. ruff refuses code left commented out, and a TODO that links no issue. Every tool runs from the project's own Python environment, which the project installs, and reaches no network. The bundle ships the tools' settings as its own files, and the agent that builds a change, or a person, adds one line for each tool to the project's configuration, writing that configuration where the project has none, in a change the project reviews.

## Context

[software-engineering:DEC-005-floor-of-checks] decides a floor of checks that tools hold on a project's code, and a slot through which a capability for each language fills it (point 4). A bundle's entry declares the files it covers, its tools, the settings files it ships, the files of its environment, its command and the command's time bound. The command prints its findings, its measures and each tool's effective settings in the forms the point's schema gives. Each bundle's record says how its language counts each limit, how it names a function where one name holds several definitions, how its base's run resolves the project's modules to the base's copy (point 7), and the forms of suppression its tools honour (point 8).

Python is the first language. Both code bases read for project-kit#2658 were Python, written by agents with no linter, no type checker and no limit. Their worst files held 2,000 lines and more, and their hardest logic sat in functions of about 200 lines (project-kit#2658, its comment of 27 November 2026).

## Decision

**`software-engineering-python` fills the floor for Python with ruff for lint and format, pyright in standard mode for types, a counter of its own for sizes and complexity, and a finder of copies of its own for duplicated code, all run from the project's own environment, starting at the linters' defaults: 1,000 lines a file, 50 statements a function, a complexity of 10 and five parameters, and holding a comment block to three lines in a row and a docstring to one paragraph (refinement per [software-engineering-python:DEC-002-duplicate-code-check]).**

### 1. The files it covers

Python source and stub files, `*.py` and `*.pyi`, wherever they lie in the repository. A notebook is not covered, nor a script without the `.py` suffix whatever its first line names, so a touched one is reported as covered by no bundle.

- **A file that does not parse** gives one finding of that file, ruff's, which names the line where parsing failed. The command drops what pyright, the counter and the finder report of the same file, so the fault counts once, and it never stops the command. The finder reads such a file as no original (refinement per [software-engineering-python:DEC-002-duplicate-code-check]). Such a file may be Python 2 code, or a deliberately broken test fixture, which the project excludes with its reason.
- **A stub file is linted and checked for types, and neither measured nor read for copies (refinement per [software-engineering-python:DEC-002-duplicate-code-check]).** A stub mirrors an interface written elsewhere, so its length and its parameters are that interface's, not the stub's.

### 2. Its tools, and its command's time bound

- **ruff** lints and formats. Each reads one file at a time.
- **pyright** checks types. It reads the whole program.
- **The bundle's counter** measures each file's lines, and each function's lines, complexity and parameters, from Python's own syntax tree, and holds each comment block and each docstring to its cap (point 12). It reads one file at a time.
- **The bundle's finder of copies** finds duplicated code on Python's syntax tree. It reads the whole program. Asked by the floor's check for the base's touched files as ruff's formatter writes them, the command prints them, and asked for its copy findings alone, it runs only the finder (refinement per [software-engineering-python:DEC-002-duplicate-code-check]).
- **Five minutes a call.** The bundle's entry declares that one call of its command may run five minutes ([software-engineering:DEC-005] point 5). A call checks one side of the comparison, the head or the base. A project whose program needs longer sets a longer bound in the floor's project file.

### 3. The project's environment

- **One environment, the project's.** The bundle's command runs ruff, pyright, its counter and its finder from the project's Python environment: the virtual environment the run has active, and otherwise the one at the repository's root under the name `.venv` (refinement per [software-engineering-python:DEC-002-duplicate-code-check]). It says which it used. Where it finds neither, or a tool is not in it, that tool is missing ([software-engineering:DEC-005] point 6).
- **The project installs the tools.** ruff and pyright are among the project's own development packages, at the versions its lock fixes. The bundle installs nothing.
- **Never through `uv run`.** The bundle's command runs the tools of the environment it found directly, and never through `uv run` or another runner that first brings the environment in line with its lock, since that may reach the network and write the environment ([software-engineering:DEC-005] point 5).
- **pyright brings its runtime and itself.** pyright runs on Node. The project installs pyright with its `nodejs` extra, so the runtime comes from the lock. pyright's Python package carries the pyright it runs. The bundle runs it so that it uses that pyright, with its check for a newer release switched off, and without the variables that tell the package to fetch another version of pyright, so a run fetches nothing and reaches no network ([software-engineering:DEC-005] point 5).
- **pyright reads the project's packages.** pyright asks an interpreter for the paths it searches for imports. The bundle's command gives it, as that interpreter, a small script of the bundle's, which asks the environment's interpreter and answers with its paths. So pyright resolves imports against the packages the project installs.
- **Each run resolves the project's modules to the tree it checks** ([software-engineering:DEC-005] point 7). An install of the project's own package in place adds a path entry to the environment, an editable `.pth` entry, which points at the checkout the environment was made in. That may be the working tree, or another checkout of the repository, such as the main one where the run is in a worktree. The script of the bundle's answers each path that lies in a checkout of the repository with the same path in the tree under check: the working tree, or the copy of a commit, the base's among them. The command learns the tree under check and the repository's checkouts from the document the floor's check passes it. An editable entry that points into no checkout the document names, such as one made in another clone, is a failing finding that names it, never code read in silence. pyright runs on each copy with the copy as its project root, so the extra paths and the roots of the execution environments the configuration names resolve at the copy too. ruff and the counter read each file alone and follow no import, so they read the copy's files as given.
- **The copy holds the environment's files at their paths.** The base's copy holds the head's files of the bundle's environment, the bundle's own settings among them, at the same paths as in the repository ([software-engineering:DEC-005] point 7). So each configuration's line extending the bundle's settings resolves in the copy as in the working tree. The command names the files to check to each tool itself, so a tool's rule that leaves out a hidden folder or a file version control ignores does not hide the copy's files.
- **The counter parses with the project's interpreter.** The counter is a script of the bundle's, run by the environment's interpreter, so it reads the syntax of the Python the project writes. It uses the standard library alone, and runs on every version of Python the bundle's README names. The command reads the numbers and hands them to the counter, so the counter parses only code. The finder, as the counter, is a script of the bundle's that the environment's interpreter runs with the standard library alone (refinement per [software-engineering-python:DEC-002-duplicate-code-check]).

### 4. Its starting numbers, and how each is counted

- **A file: 1,000 lines,** pylint's default for a module, counted as the file has them, blank lines and comments included.
- **A function: 50 statements,** the default of ruff's rule PLR0915 and of pylint's, counted as that rule counts them, so a comment and a blank line do not count, and a docstring counts as one statement. [software-engineering:DEC-005] point 1 names the lines of a function, and leaves to each language how it counts them. Python counts them as statements, the measure its linters ship. The measure's name is `function-statements`, and it counts the kind of limit [software-engineering:DEC-005] point 1 calls a function's lines.
- **Complexity: 10,** the default of ruff's rule C901, a function's McCabe complexity counted as that rule counts it. A nested function is an item of its own, and its complexity counts in it alone, never in the function around it.
- **Parameters: five,** the default of ruff's rule PLR0913 and of pylint's, counted as that rule counts them: positional and keyword-only parameters, and neither `*args` nor `**kwargs`, nor the first parameter of a method that takes its instance or class. A probe with ruff 0.15.12, on 30 November 2026, confirmed each.

Tests meet the same numbers, with one exception: a test function's parameters, and a fixture's, are not counted. A test file and a test function are those pytest collects, by its defaults or by the `python_files` and `python_functions` settings the project gives it. A fixture is a function decorated as a fixture of pytest or of a plugin's, such as `pytest_asyncio.fixture`, whatever name it is imported under. A test file that would exceed its limit is split by what it tests.

### 12. Its caps on comments, and how each is counted

The counter holds comments to what a tool can count. What a comment may say is the page of good practice's and the reviewers' ([software-engineering:DEC-007-page-of-good-practice] point 3, [software-engineering:DEC-011-comments-that-restate-block]). Both numbers are starting numbers, tried in the floor's trial (project-kit#3626) before they are held for good, as the limits of point 4 were.

- **A comment block: 3 lines in a row,** `comment-lines`. A block is the lines in a row that each hold a comment alone on its line. A blank line or a line of code ends it, and a comment after code on its line is in no block.
- **A docstring: one paragraph,** `docstring-paragraphs`. A paragraph is a run of the docstring's lines that a blank line separates, once its indentation is cleaned as Python's `inspect.cleandoc` cleans it. A module's, a class's and a function's docstrings are each held, and a declaration's under `typing.overload` is not, as it is not measured (point 5).
- **A suppression's reason counts toward no block.** A line that holds a form of suppression of point 7, or the reason on the line above a form read only alone on its line, neither counts nor ends a block. So three lines of prose with a `# floor: allow[...]` among them stay within the cap.
- **The comments that open a file are no block.** The lines in a row that hold a comment from a file's first line, such as a shebang, an encoding, a licence or SPDX header, or a generated file's marker, are left out.
- **A cap is a rule of the counter's findings, not a measure, with one finding for each line or paragraph over it.** A comment block over its cap gives one finding for each line it counts past the cap, on that line, and a docstring over its cap one for each paragraph past it, on the paragraph's first line. Each is a finding of the counter, under the cap's name, with the measure, the limit and the value a finding on a limit gives ([software-engineering:DEC-005] point 3): the value is the block's counted lines or the docstring's paragraphs. A docstring's findings give its owner as the item, and a block's give none, since a block is neither a file nor a function. They are counted per file as any finding is ([software-engineering:DEC-005] point 7). So a change fails where it adds a block or a docstring over its cap, or grows one past its cap or further past it, as an item over its limit may not grow. A block or a docstring over its cap at the base is held while it does not grow. As with any finding counted per file, a change that shortens another block or docstring over its cap in the same file, by as many lines or paragraphs as it adds, passes ([software-engineering:DEC-005] point 7).
- **A stub file is not held to them,** as it is not measured (point 1).
- **No exception for one block or docstring.** `# floor: allow[...]` takes neither cap's name. A project that needs longer comments raises the number, with its reason ([software-engineering:DEC-005] point 10).

### 5. How it names a function

A function's name, in the floor's key ([software-engineering:DEC-005] point 7), is its qualified name: the classes and functions that enclose it and its own name, joined by dots.

- **A property's accessors** share one name, so a setter and a deleter take the accessor's name after it, as `Account.balance.setter`. The getter takes the property's name alone.
- **A declaration under `typing.overload`** holds no body, and is not measured. The definition that implements it is the item.
- **Other definitions of one name in one scope,** such as one under each branch of a condition, are one item, measured at the largest of their values ([software-engineering:DEC-005] point 7).

### 6. What its settings select

- **ruff's lint** starts from ruff's own default rules, which find code that cannot run or does not do what it says. It adds the family that finds likely bugs (`B`), all but B008, and refuses a suppression that names no rule (`PGH004`). B008 refuses a call in an argument's default, which some frameworks ask for, such as FastAPI's `Depends()`. It does not select ruff's rules on complexity or on the number of parameters, since the counter measures them, so no measure is counted twice.
- **A module loaded by its file path** is refused, through ruff's banned-api rule (`TID251`), whose settings name each call banned and the message ruff prints for it (refinement per [software-engineering:DEC-007-page-of-good-practice]). It bans the calls that load or run a module from a file's path, such as `importlib.util.spec_from_file_location` and `runpy.run_path`, and those that add a folder to the import path, such as `sys.path.insert`, so a module is imported by its name, from a package the project installs. Code whose job is to load a file by its path, such as a loader of plugins, excepts the line with its reason (point 7). The rule matches a name, never what a call does, so a read of `sys.path` is not banned, nor an edit made other than through a banned call, such as an assignment to a slice of it.
- **Code left commented out and a TODO that links no issue** are refused, through ruff's `ERA001` and `TD003`, as the page of good practice blocks both ([software-engineering:DEC-007-page-of-good-practice] point 3). TD003 holds a `TODO`, a `FIXME` and an `XXX`, and takes as the issue a link or a number such as `#123`, on the tag's line or the line after. ERA001 reads some forms of suppression of point 7 alone on their line as code, such as `# floor: allow[file-lines]  # <reason>` and `# yapf: disable`. The bundle's command drops ERA001's findings on a line that holds a form of point 7, so a form is never code left commented out. A probe with ruff 0.15.12, on 10 December 2026, confirmed each.
- **ruff's oldest version.** ruff's settings name the oldest ruff that knows each rule they select, in ruff's `required-version`, so an older ruff in the project's lock says which version it needs rather than failing on a rule it does not know. The README names the oldest pyright whose configuration reads the bundle's.
- **ruff's format** keeps ruff's defaults.
- **pyright** checks in its standard mode, and honours no `# type: ignore`, since that comment names no rule.
- **A tightening is the project's,** such as pyright's strict mode for a directory, or a family of rules ruff offers. It asks for no reason ([software-engineering:DEC-005] point 10).

### 7. The forms of suppression, and where each reason goes

Each form names its rules, and gives its reason in a comment after the form on the same line, where the tool reads it so. Where the tool reads the form only alone on its line, the reason is a comment on the line directly above it.

- **Exceptions, for one line:** ruff's `# noqa: <rules>` and pyright's `# pyright: ignore[<rules>]`, each followed by `# <reason>`.
- **Exceptions, for one item:** the counter's `# floor: allow[<measures>]`, followed by `# <reason>`, on a function's `def` line, or for a file's lines, on a line of its own before the file's first statement. Its measures are `file-lines`, `function-statements`, `complexity` and `parameters`. The form also takes `duplicate-code`, the finder's rule, on any line of a copy's block or, for a whole file, on a line of its own before the file's first statement (refinement per [software-engineering-python:DEC-002-duplicate-code-check]).
- **Loosenings, wider than a line** ([software-engineering:DEC-005] point 8): ruff's `# ruff: noqa: <rules>` for a whole file, followed by `# <reason>`; the formatter's `# fmt: skip`, followed by `# <reason>`, which a probe with ruff 0.15.12 confirmed still skips; the formatter's `# fmt: off`, and `# yapf: disable`, which ruff reads as it, each read only alone on its line, with its reason above it; and a pyright comment for a file that lowers its mode, such as `# pyright: basic`, or a rule's severity, which pyright also reads only alone, with its reason above it.
- **Refused:** a `# ruff: noqa` or `# noqa` that names no rule, and a `# pyright: ignore` that names none. ruff's PGH004 finds the first two, which the probe confirmed of a bare `# ruff: noqa` too, and the bundle's command finds the third. Each is a finding of the bundle's own ([software-engineering:DEC-005] point 8), keyed by the rule that found it, and counts once.

### 8. How it reads each tool's effective settings

- **ruff** shows the settings it applies to a file, once it has read every configuration that reaches it, and the bundle's command reads them there. Files under one configuration share their settings, so it asks once for each configuration that reaches a touched file.
- **pyright** shows no such list, so the bundle's command resolves them as pyright does: the configuration pyright reads for the file, what that configuration extends, the execution environment the file falls under, and the file's own comments.
- **The counter's and the finder's numbers in force** are the bundle's `limits.toml` with the project's table over it (refinement per [software-engineering-python:DEC-002-duplicate-code-check]), and the command prints them for each touched file, as it prints the tools' settings.
- **Both readings follow the tools' versions.** Neither form is one a tool promises to keep, so each is written for the versions the README names, and the bundle's tests hold it to them.

### 9. How its settings reach the project

The bundle ships ruff's settings, pyright's settings and the counter's numbers as files of its own, under its `settings/` folder: `ruff.toml`, `pyright.json` and `limits.toml`. The floor's check prints the line each tool's configuration takes, and whoever writes it does so in a change the project reviews ([software-engineering:DEC-005] point 9). The lines:

- **ruff:** `extend`, naming the bundle's `ruff.toml`, in the project's ruff configuration.
- **pyright:** `extends`, naming the bundle's `pyright.json`, in the project's pyright configuration.
- **The counter** takes no line. The command reads the bundle's numbers itself, and any the project sets in the table `[tool.software-engineering-python]` of its `pyproject.toml`, under the measures' names, `file-lines`, `function-statements`, `complexity` and `parameters`, and the caps' names, `comment-lines` and `docstring-paragraphs` (point 12). The bundle's `limits.toml` holds the finder's numbers too, and the table takes them as `duplicate-run` and `duplicate-function`, names the bundle keeps for good as it keeps the measures' (refinement per [software-engineering-python:DEC-002-duplicate-code-check]). A key the table holds that names no measure, no cap and no number of the finder's is a failing finding, so a misspelt number never does nothing in silence. The bundle's entry declares that this tool takes no line, so the floor's check prints none for it.

Where the tools are missing, they are added in the form of the project's own package manager, such as uv's, poetry's or pdm's, and the lock is committed with them. Where the project has no `pyproject.toml`, one is written with uv, listing ruff and `pyright[nodejs]` as development tools, and for a project of scripts rather than a package, telling uv not to install the project itself. No `[project]` table is added beside a `setup.py`, which would change how the project builds.

The bundle keeps the paths these lines name for good, and a settings file it ever moves leaves at its old path a file that extends the new one ([software-engineering:DEC-005] point 9). It keeps for good, for the same reason, what projects write into their own files: the table's name, the measures' and the caps' names, and the form `# floor: allow[...]`. A project changes a number where each tool reads it, and gives each loosening its reason as [software-engineering:DEC-005] point 10 says.

### 10. The files of its environment

- **The tools' configuration,** wherever in the repository a tool reads it, since ruff reads the configuration nearest a file: such as `pyproject.toml`, `ruff.toml` and `pyrightconfig.json`.
- **pytest's settings,** which decide what the counter takes for a test: such as `pytest.ini`, `tox.ini` and `setup.cfg`.
- **What fixes the interpreter and the versions** of the tools and of the packages pyright reads: such as `.python-version` and the package manager's lock.
- **The bundle's own settings files.**

The bundle's entry lists the files by name, and its README with it.

A change to one of them may change what is reported for code that did not change, so it touches every file the bundle covers ([software-engineering:DEC-005] point 7).

### 11. Code that runs on another interpreter

pyright checks code in the environment the project's configuration gives it. Code that runs on another import path or Python version, such as a folder of scripts run from their own folder, gets an execution environment of its own in the project's pyright configuration, which sets its root, its extra paths and its version. An execution environment does not bring another interpreter's packages. So code that imports packages only another interpreter has, such as a script run by the system's `python3`, is checked where the project installs those packages too, and otherwise excluded from pyright with its reason ([software-engineering:DEC-005] points 8 and 11). ruff and the counter hold such code as any other, since neither reads an environment.

## Rationale

**Why ruff.** One tool lints and formats, fast enough to run on every change, and reads its settings from the configuration a Python project already keeps. Its `extend` takes a file the bundle owns, with the project's own settings over it.

**Why pyright.** The floor's settings reach a project through one line that extends the bundle's file ([software-engineering:DEC-005] point 9). pyright's configuration can extend another file, so the bundle ships pyright's settings and the project's configuration takes them in a line. mypy's configuration cannot extend another file, so the bundle could not ship mypy's settings for a project to extend, and each project would copy them.

**Why standard mode.** It reports the defects a run of the tests can miss, such as an optional value used unchecked or an argument of the wrong type, without asking every function and every test fixture to be annotated. Strict mode is a tightening a project may take where its code is used through its types, such as a package that others import, and may hold to it module by module.

**Why five minutes a call.** A call checks one side, and runs pyright over the whole program, cold, since pyright's command keeps no cache between runs. On 30 November 2026, pyright 1.1.409 checked project-kit's own Python, 652 files, cold, in about 15 seconds. A change to the environment touches every file, so ruff and the counter then read the whole program too, but each reads a file in a fraction of a second. Five minutes leaves room for a program many times that size on a slower machine, and still stops a call that hangs. The project of a larger program sets its own bound.

**Why the project's own environment.** pyright's findings depend on the packages it reads, and the floor's check measures the base and the head under one environment ([software-engineering:DEC-005] point 7). The project's environment is the one its code runs in, and its lock fixes the versions of the tools beside the packages they read. A bundle that installed its own tools would keep a second environment beside the project's, and report on packages the code never runs with.

**Why pyright's runtime from the lock.** pyright's Python package runs pyright on Node: the Node its `nodejs` extra installs where there is one, else the host's, else one it downloads on its first run. A run that downloaded would break the floor's rule of no network, and a host without Node would fail the floor's check. The `nodejs` extra puts the runtime in the lock like any dependency.

**What a first run fetches, probed.** A probe in project-kit's own environment, on 29 November 2026, ran pyright 1.1.409 with nodejs-wheel-binaries 24.19.0, both from its lock, under an empty cache directory, logging every connection and every process the package started. The package's wheel carries pyright itself, and the package ran it with the Node of the `nodejs` extra, fetched nothing and wrote nothing to the cache. Run plainly, it made one connection, to PyPI, to check for a newer release, and printed a warning that one was out. Run with its JSON output, or with its warnings switched off, it made none. Its code fetches pyright through npm only where it is told to run a version other than the one it carries. So the `nodejs` extra, the pyright the package carries and its check for a newer release switched off are what keep a run off the network, and the bundle's command, which reads pyright's JSON output, holds all three on every run.

**Why uv where the project has no configuration.** A project with none has chosen no package manager, so the bundle picks one. uv writes the standard `pyproject.toml` and a lock in one step, installs the environment fastest, and is the one project-kit's own Python uses. A project that uses another manager keeps it.

**Why notebooks are not covered.** A notebook's cells run in an order the file does not fix, so a size or a type found in it may not hold when it runs, and ruff and pyright read notebooks differently. A project that wants them checked adds a bundle of its own.

**Why never through `uv run`.** `uv run` brings the environment in line with the project's lock before it runs a command, which may download packages and write the environment. The floor's check measures the base and the head under one environment ([software-engineering:DEC-005] point 7), so the environment must stay as it is through the run, and a bundle's command reaches no network ([software-engineering:DEC-005] point 5).

**Why each editable entry points at the tree under check.** An install of the project's own package in place, as `uv sync` makes of a project's package by default, adds to the environment a path entry that resolves the package's modules to the checkout the environment was made in. pyright reads those entries as it reads the environment's packages. A base's run through them would type the base's callers against the head's code, and a signature change would break at both sides and pass ([software-engineering:DEC-005] point 7). Dropping the entries would leave the base's imports of the package unresolved where it does not lie at the copy's root or under its `src`, such as a member of a workspace, and hide the base's errors there, so each would count as new at the head. Pointing each at the same path in the tree under check resolves both sides alike, and also mends a run in a worktree whose environment was made in another checkout.

**Why the counter runs on the project's interpreter.** Python's syntax grows from version to version, and a parser older than the project's code would fail on it. The project's interpreter reads what the project writes.

**Why a counter of its own.** The floor compares a size's measured value at the head with its value at the base ([software-engineering:DEC-005] point 7). ruff reports complexity and parameters as findings, which count one item over its limit once whatever its value, so a function over its limit could grow unseen. ruff has no rule on the lines of a file. One counter on Python's own syntax tree measures all four as values, the same way.

**Why each measure is counted as a ruff rule counts it.** Statements and McCabe's measure leave choices open, such as how a boolean operator or a comprehension counts. Defining each as one rule counts it gives one answer, which a project can check against ruff, and a test of the counter can compare with it. A file's lines have no ruff rule, so they are counted as the file has them. A nested function is measured as an item of its own, so its complexity is not counted again in the function around it, which would count one branch twice.

**Why the linters' defaults.** They are numbers Python's developers already know, from tools they already run, so the floor adds no number of its own to defend. They bind on the outliers that harmed the projects read for project-kit#2658, and leave ordinary code alone: a build of six steps an agent wrote under no floor, measured for project-kit#2658, met all four with no finding, while an adopting project's scripts, grown by agents over ten days, broke them 46 times and held two files of about 3,600 lines. Each is the project's to change ([software-engineering:DEC-005] point 10).

**Why tests meet the same numbers, but their parameters.** Agents wrote tests as they wrote the rest. A test file of thousands of lines is as hard to read, and split by what it tests it reads better. But a test function and a fixture receive their fixtures as parameters, so their parameters name what they use, not how much they do, and a limit on them would push tests to bundle fixtures for no reader's sake.

**Why likely bugs, and no rule of taste, in the lint.** The floor holds what a tool decides the same on every run, and asks a change to fix what it adds. A family that finds likely bugs earns its findings, save B008, whose call in a default is a framework's idiom as often as a bug. A family of taste, such as the order of imports, would ask every change to fix findings that change nothing the code does. A project that wants one adds it as a tightening. A module loaded by its file path is no matter of taste: both code bases read for project-kit#2658 loaded modules so, which ties a module to where a file lies and hides it from the type checker's imports. A tool can find the calls that do it, so the ban sits in the floor's settings rather than on a page of good practice ([software-engineering:DEC-007-page-of-good-practice] point 1). Code left commented out and a TODO that links no issue are no matter of taste either: the page of good practice blocks both, and a rule a tool holds goes into the floor's settings, never onto the page (DEC-007 point 1).

**Why each reason goes beside its form.** The bundle's command reads a reason where it reads the form. Where a tool would no longer read a form with text after it, as ruff's formatter does with `# fmt: off`, the line above is the nearest place the reason does not break it.

**Why caps on comments.** Agents write comments that restate the code and docstrings that run to several paragraphs, and a reviewer reads them one diff at a time. A tool cannot tell what a comment says, but it can count how long it runs. A short cap leaves room for what the page of good practice allows, such as why code that looks wrong is right, or what a public interface is for, and makes a longer text the exception a reader sees. Three lines and one paragraph are a starting point, which the floor's trial measures on code before they are held, since no linter ships a default for either.

**Why a cap gives one finding for each line or paragraph over it.** [software-engineering:DEC-005] point 1 names the four limits a measure counts, and the slot's schema allows no other kind of measure, so a measure of a comment block or a docstring would need software-engineering's record and the slot's contract to widen. Findings need neither: the floor counts them per file, and fails a change where the count rises ([software-engineering:DEC-005] point 7). One finding for each line or paragraph over the cap makes the count rise as the text grows, so a block or a docstring that grows past its cap, or further past it, fails, as an item over its limit may not grow. One finding for each block or docstring would let one already over its cap grow unseen. The cost is a longer report: a block of 30 lines gives 27 findings, all held at the base while the block does not grow.

**Why a docstring's paragraphs, not its lines.** A docstring's lines depend on the width the project wraps at, so one sentence would count as one line in one project and three in another. A paragraph is one thought at any width.

**Why a suppression's reason and a file's opening comments count toward no block.** The floor asks each suppression for its reason, and the page of good practice allows a licence header and a generated file's marker. A cap that counted them would fail a change for doing what the floor and the page ask.

**Why TD003 alone of ruff's TD rules.** It is the rule that asks a TODO for its issue. The others ask for an author, a colon or a capital letter, matters of taste. ruff's FIX rules refuse every TODO, also one that links its issue, which the page allows.

### Alternatives considered

- **flake8, black and isort.** Rejected: three tools and three configurations where one serves.
- **mypy.** Rejected: its configuration cannot extend a file the bundle ships, so the floor's one line could not reach it.
- **pyright in basic mode.** Rejected: it leaves out findings standard reports, which a run of the tests can miss.
- **pyright in strict mode.** Rejected as the start: it asks every function and fixture to be annotated, a cost a project may choose and the floor does not impose.
- **ruff's own rules for complexity and parameters, counted as findings.** Rejected: a finding per item cannot see an item over its limit grow.
- **The order of imports (`I`) in the lint.** Rejected: taste, which a change would pay to fix in every file it touches.
- **Banning every use of `sys.path`.** Rejected: ruff's banned-api rule matches the name, so it would flag each read of the import path too, which loads nothing; it bans the calls that add to it instead.
- **Limits of the floor's own choosing,** such as 600 lines a file, 60 lines a function and a complexity of 15. Rejected: numbers no tool ships, which each project would have to learn, for no gain the defaults miss.
- **A function's lines counted as the file shows them, docstring included.** Rejected: no linter ships a default for it, and a long docstring is not code a reader must follow.
- **A test function's parameters counted.** Rejected, as "Why tests meet the same numbers, but their parameters" says.
- **The caps as measures of the floor, keyed by item.** Rejected, as "Why a cap gives one finding for each line or paragraph over it" says.
- **One finding for each block or docstring over its cap.** Rejected: a block or a docstring already over its cap could grow unseen, as "Why a cap gives one finding for each line or paragraph over it" says.
- **A docstring's lines, rather than its paragraphs.** Rejected, as "Why a docstring's paragraphs, not its lines" says.
- **ruff's whole TD family, or its FIX rules.** Rejected, as "Why TD003 alone of ruff's TD rules" says.
- **The comments that open a file counted as a block.** Rejected: a licence header the page of good practice allows would fail the cap in every file that carries one.
- **An exception for one block or docstring.** Not taken: the floor's trial shows whether the caps need one, and a project raises a number with its reason meanwhile.
- **Tools installed by the bundle in an environment of its own.** Rejected, as "Why the project's own environment" says.
- **The editable entries left out of the base's run.** Rejected, as "Why each editable entry points at the tree under check" says.

## Implications

- **The capability** fills software-engineering's slot with a contribution that carries the mandatory mark, at the point's version that ships the floor ([software-engineering:DEC-005] point 4), and registers the command the floor's check runs. It declares no dependency on software-engineering, since the mark serves in its place ([software-engineering:DEC-005] point 4; COR-053 point 6). Its `requires_backbone` floor follows the backbone release that reads the mark on a contribution ([software-engineering:DEC-005], Implications). Its README names the versions of ruff and pyright its settings are written for, and the versions of Python the counter runs on.
- **What it asks of the slot's companion schema,** which project-kit#3631 builds with the floor's check ([software-engineering:DEC-005] point 4): that one call checks one side of the comparison; that the input document names the tree under check and the repository's checkouts; that the check gives a copy of a head that is a commit, as of the base; that an entry says, tool by tool, whether the tool takes a line; and that each measure names the kind of limit of [software-engineering:DEC-005] point 1 it counts. A schema that decides any of these otherwise comes with an edit to this record, for a person to accept.
- **An editable install by an import hook,** as setuptools makes one by default, is one pyright cannot follow at either side, so the type check sees no types of the project's own package there. The README says that the type check relies on an editable install by path entry, as uv makes.
- **Built by project-kit#3631** (ruff end to end), **project-kit#3634** (the counter and the comparison of sizes), **project-kit#3716** (the caps on comments, and the rules on code left commented out and on TODOs) and **project-kit#3636** (pyright).
- **The caps' numbers are tried before they are held for good.** The floor's trial (project-kit#3626) reports what the caps find on its code, and each number is kept, or changed in an edit to this record, on that evidence.
- **Until then, the capability holds this record and its README alone,** with no package metadata, so no project can install a capability that fills nothing. project-kit#3631 adds its metadata and registers it with the first tool it builds.
- **Surface change:** a new capability, declared by the Tasks that build it.
- **No migration.** A new capability changes nothing a project already has.
