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
      artefact:
        - .pkit/capabilities/software-engineering/README.md#not-built-yet
---

# software-engineering-python capability

This capability brings Python's checks to software-engineering's floor of checks, the checks that tools run on every change to a project's code ([software-engineering:DEC-005-floor-of-checks]). A project that writes Python and has software-engineering installed installs it.

> [!WARNING]
> **Partly built.** ruff, the counter and the finder of copies run today. project-kit#3636 builds the type checker, pyright ([software-engineering's reference, "Not built yet"](../software-engineering/README.md#not-built-yet)).

## What it holds

The floor's check runs these tools on the Python files a change touches, pyright over the whole program, and on the code fails only on what the change made worse than its base, save that each touched file must be formatted:

- **ruff**, which lints and formats the code.
- **pyright**, which checks types in its standard mode.
- **A counter of its own**, which measures each `.py` file's lines, and each function's statements, complexity and parameters, and holds each comment block and docstring to its cap.
- **A finder of copies of its own**, which finds duplicated code on Python's syntax tree, over the whole program.

The command, `scripts/check.py`, runs on the bare `python3`; the counter and the finder run on the project's own interpreter, as `python -I <scripts> count` and `python -I <scripts> find`. Each reaches the code the bundle shares, under `scripts/_lib/`, by its name: the command because its own folder is `scripts/`, the counter and the finder because the interpreter runs the `scripts/` folder itself. No script adds a folder to the import path. `_lib/__init__.py` names which modules each interpreter runs.

Its starting numbers are the ones Python's linters ship as their defaults, in its `settings/limits.toml`:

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
- **Each block or docstring over its cap is a finding,** of the rule `comment-lines` or `docstring-paragraphs`, counted per file as a lint finding is. Say a file has a comment of two lines, and your change adds two more lines to it: the check fails. A comment over its cap before your change is listed as held, also where your change adds to it.
- **No exception for one block.** A project that wants longer comments raises the number, with its reason. A stub, `.pyi`, is not held to the caps.

## How the finder finds copies

The finder reads every `.py` file of the program, never a stub, `.pyi`: in a checkout, each file git tracks or would add, and in a copy of a commit, each file in the tree. A file that does not parse is read as no original. Two pieces of code are alike where their syntax trees are the same once layout, comments and docstrings are set aside, and each name the code binds, its parameters among them, is compared by the order it first appears in rather than by its spelling. Every other name, each attribute and each constant must be the same. An import is in no stretch.

- **A run** is consecutive statements of one body alike consecutive statements elsewhere, taken as far before and after as the two stay alike, where that holds eight statements or more, counted as the counter counts a function's.
- **A function copied whole** is a function whose parameters and body are alike another's, its body two statements or more, from its `def` line to its last line. A declaration under `typing.overload` is not counted.
- **A block** is the stretches of one file that share a line. The finder reports each block alike other code on its first line, with its lines of code, those that are neither blank, nor a comment alone, nor a docstring's, and each stretch alike a part of it, by file and lines.

The finder reports every block, the same way at the change and at its base, and software-engineering's floor tells the copy a change wrote from the code it copied, from where each block's lines came at the base ([software-engineering:DEC-012-copy-findings-by-origin]). Asked for the base's touched files formatted, the command prints each as ruff's formatter writes it; asked for its copy findings alone, it runs only the finder.

## A module loaded by its file path

ruff's banned-api rule, `TID251`, refuses the calls that load or run a module from a file's path and those that add a folder to the import path, so a module is imported by its name, from a package the project installs:

- `importlib.util.spec_from_file_location`, `importlib.machinery.SourceFileLoader` and `importlib.machinery.SourcelessFileLoader`
- `runpy.run_path`
- `sys.path.insert`, `sys.path.append` and `sys.path.extend`

ruff matches a call by its name, also where it is imported under another, and prints why it is banned and what to do instead. A read of `sys.path` is not banned. Code whose job is to load a file by its path, such as a loader of plugins, excepts the line: `# noqa: TID251  # loads the plugins the project's folder holds`.

## Code left commented out, and a TODO with no issue

ruff refuses both, with `ERA001` and `TD003`. A `TODO`, `FIXME` or `XXX` names its issue, as a link or a number such as `#123`, on its line or the line after: `# TODO: handle an empty table (#123)`. ERA001 reads some forms of suppression alone on their line as code, such as `# floor: allow[file-lines]  # <reason>`, so the check drops its findings on a line that holds a form.

## Exceptions and loosenings in the code

Each form names its rules and gives its reason after it, on its line. The floor's check reports each with its reason. One with no reason is a finding of the rule `reason-missing`, which fails where the change wrote it.

- **An exception for one line:** ruff's `# noqa: F401  # the plugin loader imports it`.
- **An exception for one item:** the counter's `# floor: allow[parameters]  # the protocol's signature`, on a function's `def` line, or, for a file's lines, on a line of its own before the file's first statement. It names one or more of `file-lines`, `function-statements`, `complexity` and `parameters`.
- **An exception for one copy:** the finder's `# floor: allow[duplicate-code]  # the two parsers must stay apart`, on any line of the copy's block, by custom its first, or, for every copy in a file, on a line of its own before the file's first statement. The finder still reports the block, marked excepted, and the floor's check reports the form with its reason.
- **A loosening for a whole file:** ruff's `# ruff: noqa: E501  # generated tables`.
- **A loosening for the formatter:** `# fmt: skip  # <reason>` after a statement. `# fmt: off` and `# yapf: disable` stand alone on their line, so their reason is a comment on the line directly above.

The check reads a `noqa` as ruff reads it: in any case, such as `# NOQA: F401`, and with any text after its rules, and `# flake8: noqa` as `# ruff: noqa`. Only the text after a second `#` is a reason, so `# noqa: F401 kept for re-export` gives none. A `# noqa`, `# ruff: noqa` or `# flake8: noqa` that names no rule is ruff's PGH004.

## What a project needs

- **ruff and pyright in its own environment.** List them, pyright with its `nodejs` extra, among the project's development packages, and fix their versions in the lock, such as with `uv add --dev ruff`. The counter and the finder run on the environment's own interpreter, its `bin/python`. The capability installs nothing, and its checks reach no network.
- **One line in ruff's configuration and one in pyright's,** each extending the capability's settings file for that tool. The floor's check prints each line where it is missing, and the `software-engineer` agent adds each missing line in the change it builds, with a `pyproject.toml` and the lock where the project has none. ruff's line, in the `[tool.ruff]` table of `pyproject.toml` or at the top of `ruff.toml`:

  ```toml
  extend = ".pkit/capabilities/software-engineering-python/settings/ruff.toml"
  ```

- **The capability's banned calls restated, where it bans calls of its own.** A project's own `[lint.flake8-tidy-imports.banned-api]` table replaces the capability's rather than adding to it. So a project that bans a call of its own copies each of the capability's entries into its table beside it. Each it leaves out is a loosening, named as `TID251[sys.path.insert]`, whose reason goes in software-engineering's floor's project file.
- **Its own numbers, where it wants others.** The counter and the finder take no line. A project sets a number in the `[tool.software-engineering-python]` table of the `pyproject.toml` at its root, under its name. A higher number than the capability's is a loosening, whose reason goes in software-engineering's floor's project file. A key that names no number, or a value that is not a whole number from 0, is a finding of the rule `unknown-number`, which fails the change that writes it.

  ```toml
  [tool.software-engineering-python]
  file-lines = 1200
  ```

  The command reads this table, and pytest's settings, in a plain form, since it runs on Python 3.9, which reads no TOML: the table's header, then one `name = value` line for each, the value a number, a string or a list of strings on one line.

## The versions it is written for

- **ruff:** its settings are written for ruff 0.15.12, the version its decision's probes used. The bundle's tests run ruff from project-kit's own development packages. They name the oldest ruff that reads them and knows each rule they select, 0.2.0, in ruff's `required-version`, so an older ruff says which version it needs. The check reads the settings in force from ruff's `--show-settings`, a form ruff does not promise to keep, as 0.15.12 prints it, its `per-file-ignores` and its banned-api table among them. It names the files to ruff with `--no-force-exclude`, so a path ruff's own settings leave out is checked all the same: the floor's exclusions are the floor's project file's.
- **pyright:** written for pyright 1.1.409, once project-kit#3636 builds it.
- **Python:** the bundle's command, its counter and its finder run on Python 3.9 or newer, with the standard library alone. The counter and the finder run on the project's own interpreter, so they read the syntax of the Python the project writes. The tools run from the project's environment, whatever Python it holds.

## The project's environment

The bundle's command runs each tool from the project's Python environment: the one the run has active, and otherwise the one at the repository's root under the name `.venv`. It says which it used. A tool not in it is missing, which fails the check and names how to install it.

A change to one of these files changes the environment, so the check runs the bundle on every Python file the project owns, not only on those the change touches:

- `pyproject.toml`, `ruff.toml`, `.ruff.toml`, `pyrightconfig.json`, `pytest.ini`, `tox.ini` and `setup.cfg`, at any depth
- `.python-version`, at any depth
- the locks: `uv.lock`, `poetry.lock` and `pdm.lock`, at any depth
- the capability's own settings, under `settings/`

## Its decisions

- [software-engineering-python:DEC-001-python-floor]: the files it covers, its tools, the project's environment, its numbers and how each is counted, its caps on comments, how it names a function, its settings, the forms of suppression and where each reason goes.
- [software-engineering-python:DEC-002-duplicate-code-check]: its finder of copies, on Python's syntax tree with local names set aside, the stretches it counts and the blocks it reports, its exception for one copy, and its numbers.

## Dependencies

- **The floor's slot, at the version that ships the floor.** The capability's contribution is marked as needing it, so it installs only where the floor's slot is provided.
- **Python** and a project environment, at `.venv` or active in the run. Where the project installs its own package in place, the type check relies on an install by path entry, as uv makes, rather than by an import hook.
