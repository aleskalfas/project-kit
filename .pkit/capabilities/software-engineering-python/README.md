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
        - pyproject.toml
      record: ["software-engineering-python:DEC-001", "software-engineering:DEC-005"]
      artefact:
        - .pkit/capabilities/software-engineering/README.md#not-built-yet
---

# software-engineering-python capability

This capability brings Python's checks to software-engineering's floor of checks, the checks that tools run on every change to a project's code ([software-engineering:DEC-005-floor-of-checks]). A project that writes Python and has software-engineering installed installs it.

> [!WARNING]
> **Partly built.** ruff runs today, its lint and its format. project-kit#3634 builds the comparison with the base and the counter of sizes and complexity, and project-kit#3636 the type checker, pyright. Until the comparison is built, the floor's check fails on every finding in a Python file a change touches, not only on what the change made worse ([software-engineering's reference, "Not built yet"](../software-engineering/README.md#not-built-yet)).

## What it holds

The floor's check runs these tools on the Python files a change touches, pyright over the whole program, and on the code fails only on what the change made worse than its base, save that each touched file must be formatted:

- **ruff**, which lints and formats the code.
- **pyright**, which checks types in its standard mode.
- **A counter of its own**, which measures each `.py` file's lines, and each function's statements, complexity and parameters.

Its starting numbers are the ones Python's linters ship as their defaults:

- **A file:** 1,000 lines.
- **A function:** 50 statements, and a complexity of 10.
- **Parameters:** five for each function. A test function's parameters are not counted, since its fixtures arrive through them.

The project may change any number. Each loosening needs its reason.

## What a project needs

- **ruff and pyright in its own environment.** List them, pyright with its `nodejs` extra, among the project's development packages, and fix their versions in the lock, such as with `uv add --dev ruff`. The capability installs nothing, and its checks reach no network.
- **One line in ruff's configuration and one in pyright's,** each extending the capability's settings file for that tool. The floor's check prints each line where it is missing, and the `software-engineer` agent adds each missing line in the change it builds, with a `pyproject.toml` and the lock where the project has none. The counter takes no line: a project changes its numbers in the `[tool.software-engineering-python]` table of its `pyproject.toml`. ruff's line, in the `[tool.ruff]` table of `pyproject.toml` or at the top of `ruff.toml`:

  ```toml
  extend = ".pkit/capabilities/software-engineering-python/settings/ruff.toml"
  ```

## The versions it is written for

- **ruff:** its settings are written for ruff 0.15.12, the version its decision's probes used. The bundle's tests run ruff from project-kit's own development packages. They name the oldest ruff that reads them and knows each rule they select, 0.2.0, in ruff's `required-version`, so an older ruff says which version it needs. The check reads the settings in force from ruff's `--show-settings`, a form ruff does not promise to keep, as 0.15.12 prints it.
- **pyright:** written for pyright 1.1.409, once project-kit#3636 builds it.
- **Python:** the bundle's command runs on Python 3.9 or newer, with the standard library alone, and so will its counter. The tools run from the project's environment, whatever Python it holds.

## The project's environment

The bundle's command runs each tool from the project's Python environment: the one the run has active, and otherwise the one at the repository's root under the name `.venv`. It says which it used. A tool not in it is missing, which fails the check and names how to install it.

A change to one of these files changes the environment, so the check runs the bundle on every Python file the project owns, not only on those the change touches:

- `pyproject.toml`, `ruff.toml`, `.ruff.toml`, `pyrightconfig.json`, `pytest.ini`, `tox.ini` and `setup.cfg`, at any depth
- `.python-version`, at any depth
- the locks: `uv.lock`, `poetry.lock` and `pdm.lock`, at any depth
- the capability's own settings, under `settings/`

## Its decisions

- [software-engineering-python:DEC-001-python-floor]: the files it covers, its tools, the project's environment, its numbers and how each is counted, how it names a function, its settings, the forms of suppression and where each reason goes.

## Dependencies

- **The floor's slot, at the version that ships the floor.** The capability's contribution is marked as needing it, so it installs only where the floor's slot is provided.
- **Python** and a project environment, at `.venv` or active in the run. Where the project installs its own package in place, the type check relies on an install by path entry, as uv makes, rather than by an import hook.
