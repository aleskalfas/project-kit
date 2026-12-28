---
reader: act-ai-agent
kind: reference
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/software-engineering-python/decisions/**
        - .pkit/capabilities/software-engineering-python/scripts/**
        - .pkit/capabilities/software-engineering-python/settings/**
        - .pkit/capabilities/software-engineering-python/package.yaml
        - .pkit/capabilities/software-engineering-python/good-practice.md
        - .pkit/capabilities/software-engineering/scripts/check.py
        - .pkit/capabilities/software-engineering/scripts/_lib/**
        - tests/test_software_engineering_floor.py
        - tests/test_software_engineering_floor_comparison.py
        - tests/test_software_engineering_python_*.py
        - pyproject.toml
      record:
        - "software-engineering-python:DEC-001"
        - "software-engineering-python:DEC-002"
        - "software-engineering:DEC-005"
        - "software-engineering:DEC-007#1"
        - "software-engineering:DEC-007#5"
        - "software-engineering:DEC-016#3"
        - "ADR-116#4"
      artefact:
        - .pkit/capabilities/software-engineering/README.md#the-point-of-pages
        - .pkit/capabilities/software-engineering/README.md#what-the-check-of-libraries-reads
---

# software-engineering-python capability

This capability brings Python's checks to software-engineering's floor of checks, the checks that tools run on every change to a project's code ([software-engineering:DEC-005-floor-of-checks]), and its page of Python practice to software-engineering's pages of good practice ("Its page of good practice" below). A project that writes Python and has software-engineering installed installs it.

## What it holds

The floor's check runs these tools on the Python files a change touches, pyright over the whole program, and on the code fails only on what the change made worse than its base, save that each touched file must be formatted:

- **ruff**, which lints and formats the code.
- **pyright**, which checks types in its standard mode, over the whole program, so a change answers for a caller it broke and did not touch.
- **A counter of its own**, which measures each `.py` file's lines, and each function's statements, complexity and parameters, and holds each comment block and docstring to its cap.
- **A finder of copies of its own**, which finds duplicated code on Python's syntax tree, over the whole program.

The command, `scripts/check.py`, runs on the bare `python3`; the counter and the finder run on the project's own interpreter, as `python -I <scripts> count` and `python -I <scripts> find`. pyright runs on Node, and is given `scripts/interpreter.py` as its interpreter, which also runs on the bare `python3`. Each reaches the code the bundle shares, under `scripts/_lib/`, by its name: the command and `interpreter.py` because their own folder is `scripts/`, the counter and the finder because the interpreter runs the `scripts/` folder itself. No script adds a folder to the import path. `_lib/__init__.py` names which modules each interpreter runs.

Its starting numbers, in its `settings/limits.toml`, are the ones Python's linters ship as their defaults, where a linter ships one:

- **A file:** 1,000 lines, `file-lines`, counted as the file has them.
- **A function:** 50 statements, `function-statements`, and a complexity of 10, `complexity`.
- **Parameters:** five for each function, `parameters`. A test function's parameters, and a fixture's, are not counted, since its fixtures arrive through them.
- **A copy:** a run of eight statements, `duplicate-run`, or a function copied whole from two statements in its body, `duplicate-function`.
- **Comments:** a comment block of three lines in a row, `comment-lines`, and a docstring of one paragraph, `docstring-paragraphs`. These two are starting numbers, which the floor's trial (project-kit#3626) tries before they are held for good.

The project may change any number. Each loosening needs its reason.

## How the counter counts

The counter counts each measure as the ruff rule that ships its default counts it, and its tests compare the two on the same code:

- **Statements** as PLR0915: a docstring and an expression count, a `return` does not, and an `else` or an `except` counts beside what it holds.
- **Complexity** as C901, save that a function nested in another is an item of its own, and its complexity counts in it alone.
- **Parameters** as PLR0913: positional and keyword-only ones, but neither `*args` nor `**kwargs`, nor a method's `self` or `cls`, nor a name ruff reads as a dummy, such as `_`.

A function is named by its qualified name, such as `Account.deposit`, and an accessor after its property, such as `Account.balance.setter`. A declaration under `typing.overload` is not measured. Other definitions of one name in one scope are one item, at the largest of their values. A stub file, `.pyi`, is linted and not measured. A test file and a test function are those pytest collects, by its defaults or by the `python_files` and `python_functions` its settings give. A fixture is a function its decorator names as one, under any name it is imported as.

## How the counter holds comments

The counter holds comments to what it can count. What a comment says is the reviewers' to judge.

- **A comment block** is the lines in a row that each hold a comment alone on its line. A blank line or a line of code ends it, and a comment after code on its line is in no block. A block of more than three lines fails.
- **A docstring** of a module, a class or a function holds one paragraph: the runs of its lines that a blank line separates count as its paragraphs, whatever their length.
- **What counts toward no block:** a line that holds a form of suppression, such as `# floor: allow[parameters]  # the protocol's signature`, the reason on the line above a `# fmt: off`, and the comments in a row from the file's first line, such as a shebang or a licence header.
- **Each line or paragraph past the cap is a finding,** of the rule `comment-lines` on each line a block counts past its third, or `docstring-paragraphs` on the first line of each paragraph past a docstring's first, counted per file as a lint finding is. Say a file has a comment of two lines, and your change adds two more lines to it: the fourth line is a finding, and the check fails. A comment of five lines before your change gives two findings, listed as held, and a sixth line your change adds to it is a third finding, which fails.
- **No exception for one block.** A project that wants longer comments raises the number, with its reason. A stub, `.pyi`, is not held to the caps.

## The files that make the program

The finder and pyright read the whole program:

- **In a checkout,** it is each file git tracks, and each it would add.
- **In a copy of a commit,** it is each file in the tree, less git's own folder.
- **An environment hides no code.** An environment is a folder that holds a `pyvenv.cfg`, a file any change can add. So each file git tracks in that folder stays in the program. In a checkout, the program leaves out only the files git does not track in the folder's `site-packages`, where an installer puts packages.

Say a change adds a `pyvenv.cfg` to `src/`. Both still read every file git tracks in `src/`.

## How the finder finds copies

The finder reads every `.py` file of the program, never a stub, `.pyi`. [The files that make the program](#the-files-that-make-the-program) says which files those are. A file that does not parse is read as no original. Two pieces of code are alike where their syntax trees are the same once layout, comments and docstrings are set aside, and each name the code binds, its parameters among them, is compared by the order it first appears in rather than by its spelling. Every other name, each attribute and each constant must be the same. An import is in no stretch.

- **A run** is consecutive statements of one body alike consecutive statements elsewhere, taken as far before and after as the two stay alike, where that holds eight statements or more, counted as the counter counts a function's.
- **A function copied whole** is a function whose parameters and body are alike another's, its body two statements or more, from its `def` line to its last line. A declaration under `typing.overload` is not counted.
- **A block** is the stretches of one file that share a line. The finder reports each block alike other code on its first line, with its lines of code, those that are neither blank, nor a comment alone, nor a docstring's, and each stretch alike a part of it, by file and lines.

The finder reports every block, the same way at the change and at its base, and software-engineering's floor tells the copy a change wrote from the code it copied, from where each block's lines came at the base ([software-engineering:DEC-012-copy-findings-by-origin]). Asked for the base's touched files formatted, the command prints each as ruff's formatter writes it; asked for its copy findings alone, it runs only the finder.

## How pyright checks types

pyright checks every `.py` and `.pyi` file of the program, at the change and at its base, so a change that breaks a caller in a file it did not touch fails on that caller's file. Each of its diagnostics is a finding, at whatever severity, keyed by its rule, or by `unnamed` where pyright names none, and counted per file and rule against the base. Where a file the change touches does not parse, ruff's finding counts the fault, and what pyright reports of that file is dropped.

- **Its project is the tree under check.** pyright reads the tree's `pyrightconfig.json`, else the `[tool.pyright]` table of its `pyproject.toml`, at the repository's root, and no configuration in a folder below it. Where the root holds neither, pyright would read one from the folders above the repository, so it is not run, and the check fails with the line that adds one.
- **The program is named to pyright file by file,** as [The files that make the program](#the-files-that-make-the-program) gives it. pyright's own `exclude` still leaves out what it names, and, where it names nothing, every folder whose name starts with a dot, such as `.pkit/`.
- **The project's modules resolve to the tree under check.** pyright asks `interpreter.py` for the import path. `interpreter.py` asks the environment's interpreter, and answers with each editable entry, the path an install of the project's own package in place adds, pointed at the same path in the tree under check. So the base's callers are typed against the base's code. An editable entry that points into no checkout of the repository, such as one made in another clone, makes pyright missing, naming the entry, rather than read that code.
- **Offline.** pyright runs on the Node of its `nodejs` extra, with its check for a newer release switched off, and without the variables that would have its package fetch another version of pyright or Node. An environment without that Node makes pyright missing, since pyright would fetch one.

## pyright's settings in force

pyright shows no list of the settings it applies, so the command resolves them as pyright does, for each file the change touches:

- **The configuration and what it extends,** the extended first. One that sets its own `typeCheckingMode` starts again from that mode, so it drops the bundle's `enableTypeIgnoreComments = false` unless it restates it.
- **The execution environment** the file falls under, by its `root`, and the rules it sets.
- **The `strict` paths,** which turn on strict mode's rules.
- **The file's own `# pyright:` comments,** each alone on its line: `basic`, `standard`, `strict`, or a rule set to a severity, or on or off.

A rule is in force at any severity but `none`, since a warning counts as an error does. A rule set on or off, such as `analyzeUnannotatedFunctions`, is in force where it is on. A rule of the bundle's that is not in force for a file is a loosening, which needs its reason in software-engineering's floor's project file, under the rule's name. `# type: ignore` honoured again is the loosening `enableTypeIgnoreComments=false`. Strict mode, or a rule the bundle does not turn on, is a tightening, and asks for nothing.

## A module loaded by its file path

ruff's banned-api rule, `TID251`, refuses the calls that load or run a module from a file's path and those that add a folder to the import path, so a module is imported by its name, from a package the project installs:

- `importlib.util.spec_from_file_location`, `importlib.machinery.SourceFileLoader` and `importlib.machinery.SourcelessFileLoader`
- `runpy.run_path`
- `sys.path.insert`, `sys.path.append` and `sys.path.extend`

ruff matches a call by its name, also where it is imported under another, and prints why it is banned and what to do instead. A read of `sys.path` is not banned. Code whose job is to load a file by its path, such as a loader of plugins, excepts the line: `# noqa: TID251  # loads the plugins the project's folder holds`.

## Code left commented out, and a TODO with no issue

ruff refuses both, with `ERA001` and `TD003`. A `TODO`, `FIXME` or `XXX` names its issue, as a link or a number such as `#123`, on its line or the line after: `# TODO: handle an empty table (#123)`. ERA001 reads some forms of suppression alone on their line as code, such as `# floor: allow[file-lines]  # <reason>`, so the check drops its findings on a line that holds a form.

## The rule families its lint selects

Beyond ruff's own defaults, ruff's lint selects the families of rules below, each less the rules its settings turn off, with each rule's reason beside it in `settings/ruff.toml`:

- **Likely bugs,** `B`, all but B008, which refuses a call in an argument's default that frameworks such as FastAPI ask for.
- **Security,** `S`: a command run through a shell, data from outside evaluated or unpickled, a URL opened in any scheme, a certificate check switched off, a weak hash or cipher, an archive extracted unchecked, a request with no timeout. Not an `assert`, a process started without a shell or by a program's name, a string given to a name such as `token`, read as a password, a path under `/tmp`, a draw from `random`, nor a parse by the standard library's XML parsers.
- **An error caught whole,** `BLE`: `except Exception` or `except BaseException`, neither raised again nor logged. A bare `except` is one of ruff's default rules already (`E722`). A handler that only passes or continues is found once: by BLE001, or by E722 where the `except` is bare.
- **A date and time with no zone,** `DTZ`, such as `datetime.now()`. Not `date.today()`, a local date.
- **Async code,** `ASYNC`, such as a blocking call that holds up every task. Not an async function that takes a timeout.
- **A test that can pass without its behaviour,** `PT`, such as an assertion in an `except` the code never reaches, or a `pytest.raises` that holds more than the call it tests. Not how a fixture, a mark or a parametrized case is written, nor unittest's assertions.
- **Of `SIM`,** a file opened outside a `with` block, `SIM115`, and a condition always true or always false, `SIM220` to `SIM223`.

It selects no print rule, `T20`, no rule that asks for `pathlib`, `PTH`, no other rule of `SIM`, no rule on docstrings, `D`, and no rule on the case of names, `N`. A docstring is never required, and one paragraph wrapped over several lines passes, as the cap on a docstring allows: `D` would ask for a docstring, refuse that wrap, and ask choices of taste such as the imperative mood. `N` finds choices of taste, such as an exception named without `Error`, and names chosen on purpose, such as a method whose name a library dictates, not names a builder gets wrong.

Code already in the project is held under a rule the capability adds, while a change writes no more of it: say a file holds a blind `except` before the change, and the change adds a second, the second fails.

## Exceptions and loosenings in the code

Each form names its rules and gives its reason after it, on its line. The floor's check reports each with its reason. One with no reason is a finding of the rule `reason-missing`, which fails where the change wrote it.

- **An exception for one line:** ruff's `# noqa: F401  # the plugin loader imports it`, or pyright's `# pyright: ignore[reportAttributeAccessIssue]  # set by the plugin at import`. A `# pyright: ignore` that names no rule is a finding of the rule `ignore-names-no-rule`, which fails where the change wrote it. pyright honours no `# type: ignore`.
- **An exception for one item:** the counter's `# floor: allow[parameters]  # the protocol's signature`, on a function's `def` line, or, for a file's lines, on a line of its own before the file's first statement. It names one or more of `file-lines`, `function-statements`, `complexity` and `parameters`.
- **An exception for one copy:** the finder's `# floor: allow[duplicate-code]  # the two parsers must stay apart`, on any line of the copy's block, by custom its first, or, for every copy in a file, on a line of its own before the file's first statement. The finder still reports the block, marked excepted, and the floor's check reports the form with its reason.
- **A loosening for a whole file:** ruff's `# ruff: noqa: E501  # generated tables`.
- **A loosening for the formatter:** `# fmt: skip  # <reason>` after a statement. `# fmt: off` and `# yapf: disable` stand alone on their line, so their reason is a comment on the line directly above.
- **A loosening of pyright for a whole file:** a `# pyright:` comment alone on its line that lowers the file's mode, `# pyright: basic`, or lowers a rule the bundle's settings turn on, to a lower severity, as `# pyright: reportOptionalMemberAccess=warning`, or, for a rule set on or off, to `false`, as `# pyright: analyzeUnannotatedFunctions=false`. One that sets a rule the bundle leaves off, as `# pyright: reportUnusedCallResult=warning`, is a tightening, and asks for nothing. pyright reads nothing else on that line, so its reason is a comment on the line directly above. The `# pyright:` comment also loosens the file's settings in force, whose loosened rules each need their reason in the floor's project file.

The check reads a `noqa` as ruff reads it: in any case, such as `# NOQA: F401`, and with any text after its rules, and `# flake8: noqa` as `# ruff: noqa`. Only the text after a second `#` is a reason, so `# noqa: F401 kept for re-export` gives none. A `# noqa`, `# ruff: noqa` or `# flake8: noqa` that names no rule is ruff's PGH004.

## What a project needs

- **ruff and pyright in its own environment.** List them, pyright with its `nodejs` extra, among the project's development packages, and fix their versions in the lock, such as with `uv add --dev ruff`. The counter and the finder run on the environment's own interpreter, its `bin/python`. The capability installs nothing, and its checks reach no network. Only `read-registry`, which the floor never runs, does ([What PyPI holds](#what-pypi-holds)).
- **One line in ruff's configuration and one in pyright's,** each extending the capability's settings file for that tool. The floor's check prints each line where it is missing, and the `software-engineer` agent adds each missing line in the change it builds, with a `pyproject.toml` and the lock where the project has none. ruff's line, in the `[tool.ruff]` table of `pyproject.toml` or at the top of `ruff.toml`:

  ```toml
  extend = ".pkit/capabilities/software-engineering-python/settings/ruff.toml"
  ```

  pyright's, in the `[tool.pyright]` table of the `pyproject.toml` at the repository's root, or as `"extends"` in its `pyrightconfig.json`:

  ```toml
  extends = ".pkit/capabilities/software-engineering-python/settings/pyright.json"
  ```

- **The capability's banned calls restated, where it bans calls of its own.** A project's own `[lint.flake8-tidy-imports.banned-api]` table replaces the capability's rather than adding to it. So a project that bans a call of its own copies each of the capability's entries into its table beside it. Each it leaves out is a loosening, named as `TID251[sys.path.insert]`, whose reason goes in software-engineering's floor's project file.
- **Its own numbers, where it wants others.** The counter and the finder take no line. A project sets a number in the `[tool.software-engineering-python]` table of the `pyproject.toml` at its root, under its name. A higher number than the capability's is a loosening, whose reason goes in software-engineering's floor's project file. A key that names no number, or a value that is not a whole number from 0, is a finding of the rule `unknown-number`, which fails the change that writes it.

  ```toml
  [tool.software-engineering-python]
  file-lines = 1200
  ```

  The command reads this table, and pytest's settings, in a plain form, since it runs on Python 3.9, which reads no TOML: the table's header, then one `name = value` line for each, the value a number, a string or a list of strings on one line.

## The versions it is written for

- **ruff:** its settings are written for ruff 0.15.12, the version its decision's probes used. The bundle's tests run ruff from project-kit's own development packages. They name the oldest ruff that knows each rule they name, 0.5.0, in ruff's `required-version`. An older ruff stops as it reads them, naming the rule it does not know. The check reads the settings in force from ruff's `--show-settings`, a form ruff does not promise to keep, as 0.15.12 prints it, its `per-file-ignores` and its banned-api table among them. It names the files to ruff with `--no-force-exclude`, so a path ruff's own settings leave out is checked all the same: the floor's exclusions are the floor's project file's.
- **pyright:** its settings, and the rules each of its modes turns on, are written for pyright 1.1.409, and the bundle's tests hold the table of rules to the pyright project-kit installs. The oldest pyright that reads them is 1.1.365, the first whose configuration takes `extends`. The command passes the files to check on pyright's standard input and reads its `--outputjson`.
- **Python:** the bundle's command, its counter and its finder run on Python 3.9 or newer, with the standard library alone. The counter and the finder run on the project's own interpreter, so they read the syntax of the Python the project writes. The tools run from the project's environment, whatever Python it holds.

## The project's environment

The bundle's command runs each tool from the project's Python environment: the one the run has active, and otherwise the one at the repository's root under the name `.venv`. It says which it used. A tool not in it is missing, which fails the check and names how to install it.

A change to one of these files changes the environment, so the check runs the bundle on every Python file the project owns, not only on those the change touches:

- `pyproject.toml`, `ruff.toml`, `.ruff.toml`, `pyrightconfig.json`, `pytest.ini`, `tox.ini` and `setup.cfg`, at any depth
- `.python-version`, at any depth
- the locks: `uv.lock`, `poetry.lock` and `pdm.lock`, at any depth
- the capability's own settings, under `settings/`

## What it answers about a project's packages

software-engineering's check of libraries asks which packages a project's files name and what PyPI holds about them ([software-engineering:DEC-016-technology-choices] point 3; [software-engineering's README, "What the check of libraries reads"](../software-engineering/README.md#what-the-check-of-libraries-reads)). This capability answers both.

### The packages the files name

Asked for `dependencies`, the bundle's command reads the tree under check with no network:

- **Declared packages,** from each `pyproject.toml`: `[project]` and its extras, `[dependency-groups]`, `[build-system]`, and the tables of uv, Poetry and PDM. From each script, the packages its own `# /// script` block names. It reads the whole tree, scripts that the core or a capability owns among it, and gives each package's file and what the file asks for. Beside that stands what says where a package is taken from: the file's own `[tool.uv]` or a source of Poetry's or PDM's, the `[tool.uv]` of the uv workspace's root, and each `uv.toml` at or above the file's folder.
- **A package of the project's own repository** is no dependency, but only while the file takes it from the folder the lock file holds it in. Say `[tool.uv.sources]` gave `lib` as `{ path = "libs/lib" }`, and a change makes that a git address and leaves the lock file as it was. The command now gives `lib` as a dependency that no lock file pins, which fails the check of libraries. The same holds for:
  - a requirement that gives an address elsewhere, where no source of uv's gives the folder
  - a source that is dropped, so the name alone is left
  - one of several sources that lies elsewhere, or a source whose marker leaves some machines to an index
  - uv's `no-sources`, save for a member of the workspace, and an override of uv's or PDM's that takes the package from elsewhere
- **Which requirements uv answers from the folder** the command tells as uv does. A source that names a group or an extra counts for that one alone. But uv takes a package from one place wherever it installs it together with others, and a folder goes before an index. Say `lib` stands in `dependencies` and in the group `dev`, and its source names only `dev`. uv then takes both from the folder, so `lib` is no dependency. It is one where a marker, uv's `conflicts`, or the versions of Python that a group is for keep the two apart. What a build or a script asks for is told by itself, since uv installs it beside nothing else.
  - **Markers** the command reads as uv does, which knows little of how two names go together. So uv, and the command with it, leaves some machine to an index where one source is under `sys_platform == 'win32'` and the other under `os_name != 'nt' and sys_platform != 'win32'`.
  - **Where releases of uv differ,** the command names the package if one of them takes it from elsewhere.
- **Locked packages,** from `uv.lock` (version 1), `poetry.lock` (versions 1 and 2) and `pdm.lock` (version 4). No lock pins what a build or a script installs. PDM's lock names no index, so where the project names one of its own the source is `unknown`.
- **What the check tools and tests run:** every package of a dependency group, of an extra named for development, such as `test` or `dev`, and each common check tool by its name, such as `mypy`, wherever it is declared; and every package one of these brings in. A group for documentation counts too, since a group's name cannot be trusted to say what it is for.
- **Plugins,** from the records of the project's environment, importing nothing: what pytest, flake8, tox and hypothesis load unasked, and, under the tool `python`, a `.pth` file that runs code at every start. Only pytest's settings are read for what they name: `-p` in `addopts`, and `required_plugins`. A package whose plugins the environment does not tell is named as unknown. So with neither a lock nor an environment, each package declared for the project's code and its checks is.
- **Lock files that no longer fit,** named as `stale`, by what each says that it was made for:
  - `uv.lock` holds the requirements, constraints and overrides it was made for, with the workspace's members, the versions of Python and the settings of its resolution: its modes, `environments`, `required-environments`, `conflicts`, `exclude-dependencies`, `dependency-metadata` and whether a newest day is set. The command compares each with the files, and, where they name an index, each one the lock file takes a package from. It compares versions by value, so a lock file for Python `==3.11.*` fits a file that asks for `>=3.11,<3.12`.
  - **Which projects are in the lock file's workspace** the command tells as uv does. A project above or beside the lock file's folder is a member only where a pattern names it by a `..`. A package taken by its path takes the sources of the workspace it lies in itself, which may be another than the lock file's, or none. Releases of uv read a pattern such as `libs/b/` in different ways, and a lock file fits where it fits as any of them reads it.
  - `poetry.lock` and `pdm.lock` hold a hash of what they were made for, which the command works out again as Poetry, from its version 1, and PDM, from its version 2.7, do.
  - The command runs none of these tools, since each can run a project's own build.
  - **What it does not compare,** though uv, or an older release of it, makes the lock file again for it:
    - **What uv writes in a form of its own:** a marker, and the day `exclude-newer` gives. The marker is a requirement's or a source's, of which the command tells only whether the two can hold together, or one of `environments` or `required-environments`, of which the command compares only how many there are. A group's own versions of Python are such a marker too.
    - **What asks for no other package:** the project's own version, whether one of its packages is built or editable, an extra with nothing in it, which extra or group asks for a requirement, the extras `dependency-metadata` names, what it says of a package the lock file does not hold, the order of `conflicts`, and a clause given twice.
    - **What a whole path names:** a path such as `/home/me/repo/lib` is another on each machine, so the command compares only the name at its end, and not what a package the lock file holds by such a path asks for.
    - **What a `uv.toml` sets.** uv takes its settings from that file in place of the `[tool.uv]` beside it. The command compares only the second, so it may name a lock file made under a `uv.toml` that uv would keep.
    - **A member a linked folder adds.** The command reads through a link only the packages the lock file already holds there.
  - **`~=1.16` is not `~=1.16.0`,** since only the first takes 1.17. An older release of uv, such as 0.9.8, takes one for the other and keeps the lock file. There, delete the lock file and lock again.
- **The one form of a name** is PyPI's: in lower case, each run of `-`, `_` and `.` a `-`.
- **Environments and git's own folder** are left out when the packages are read, whether or not git ignores them. Where the commit holds an environment's `pyvenv.cfg`, that file is named as `unread`, so a change cannot hide files behind one it adds.
- **What it does not read it names** as `unread`: requirements files, `Pipfile`, `pylock.toml`, a script's own lock, packages named in `setup.py`, `setup.cfg`, `tox.ini`, a conda environment or Hatch's environments, dependencies marked dynamic, and a `uv.toml` that says where packages are taken from. That is one that sets an index, `no-index`, `index-strategy`, `find-links`, `no-sources`, `no-sources-package`, a constraint or an override, also under `[pip]`. A `uv.toml` that sets none of these, such as only `cache-dir`, is not named. It does not see packages named in code, such as in a `noxfile.py`.
- **Reading TOML needs Python 3.11 or newer,** as `python3` or in the project's environment. Without either, there is no answer.

### What PyPI holds

`read-registry` fills the slot `pkit::code-checks:registries` for PyPI. It reads three services, each over HTTPS, and follows no redirect to another host:

| Service | Address | What it gives |
|---|---|---|
| PyPI's JSON API | `pypi.org` | the versions, when each was last added to, the files' digests, the licence |
| OSV | `api.osv.dev` | the known vulnerabilities, and reports of malicious packages |
| top-pypi-packages | `hugovk.dev` | the download counts |

- **The service that gives the download counts is [top-pypi-packages](https://github.com/hugovk/top-pypi-packages),** a dataset made on the first of each month from PyPI's public download records, of the 15,000 packages most downloaded in the month before. A package outside it has no count. Every package more used than one in it is in it too, so a more used neighbour is never missed.
- **A licence is given only where its words are read:** the version's SPDX expression, else its classifiers and its short text together. `BSD License` gives both the two-clause and the three-clause licence, since it may mean either. Words it does not know, or that do not agree, give `unavailable`.
- **A version is as old as its newest file,** since a file may be added to an old version.
- **An answer has limits:** 64 MiB for one document, and ten pages of vulnerabilities for one version. One past them ends the command with no answer.
- **A failed read** ends the command with exit code 1 and no answer. Where a service cannot be reached, or answers with the status 429 or one of 500 or more, the command first repeats the read, at most twice. Any other failure, such as a status 403 or an answer in a form it does not know, ends the command at once. One line says which service failed, and how.

This asks about one version, without the download counts:

```sh
echo '{"packages": [{"name": "pendulum", "version": "3.0.0"}], "downloads": false}' | pkit connections run pkit::code-checks:registries python
```

## Its page of good practice

[`good-practice.md`](good-practice.md) is the capability's page of Python practice. It holds only what Python adds to software-engineering's page of good practice: the form one of that page's lines takes in Python, where no tool of the floor holds it, and a fault of Python's own that no line of that page covers, each line marked `[block]` or `[advisory]` ([software-engineering:DEC-007-page-of-good-practice] point 5).

- **How it ties to software-engineering's page.** Its sections are that page's, in that page's order, and each line ends with the name of the line of that page whose form it gives, in brackets, or marks a fault of Python's own. `tests/test_software_engineering_python_page.py` fails where a bracket names no line of that page in the same section, or quotes a line's opening words rather than its name.

- **How it reaches the agents.** The capability adds the page to software-engineering's point of pages under its own name, `software-engineering-python`. So the software-engineer and the code-review panel read it wherever this capability is installed, and a project drops it by that name, with its reason ([software-engineering's README, "The point of pages"](../software-engineering/README.md#the-point-of-pages)).
- **The files it binds on.** Its entry names neither a kind nor the files it covers, so it binds on every file, beside software-engineering's page. Its lines speak to Python code alone ([pkit:ADR-116] point 4).

## Its decisions

- [software-engineering-python:DEC-001-python-floor]: the files it covers, its tools, the project's environment, its numbers and how each is counted, its caps on comments, how it names a function, its settings, the forms of suppression and where each reason goes.
- [software-engineering-python:DEC-002-duplicate-code-check]: its finder of copies, on Python's syntax tree with local names set aside, the stretches it counts and the blocks it reports, its exception for one copy, and its numbers.

## Dependencies

- **The floor's slot, at the version that ships the floor.** The capability's contribution is marked as needing it, so it installs only where the floor's slot is provided.
- **Python** and a project environment, at `.venv` or active in the run. Where the project installs its own package in place, the type check relies on an install by path entry, as uv makes, rather than by an import hook.
