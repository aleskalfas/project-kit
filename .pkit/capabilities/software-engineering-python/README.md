---
reader: act-ai-agent
kind: reference
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/software-engineering-python/decisions/**
      record: ["software-engineering-python:DEC-001", "software-engineering:DEC-005"]
---

# software-engineering-python capability

This capability brings Python's checks to software-engineering's floor of checks, the checks that tools run on every change to a project's code ([software-engineering:DEC-005-floor-of-checks]). A project that writes Python and has software-engineering installed installs it.

> [!WARNING]
> **Not built yet.** This capability holds its record and this page, and nothing that runs or installs. project-kit#3631 builds its first tool, ruff, and makes it installable. project-kit#3634 builds its counter of sizes and complexity, and project-kit#3636 its type checker.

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

- **ruff and pyright in its own environment.** List them, pyright with its `nodejs` extra, among the project's development packages, and fix their versions in the lock. The capability installs nothing, and its checks reach no network.
- **One line in ruff's configuration and one in pyright's,** each extending the capability's settings file for that tool. The floor's check prints each line where it is missing, and the `software-engineer` agent adds each missing line in the change it builds, with a `pyproject.toml` and the lock where the project has none. The counter takes no line: a project changes its numbers in the `[tool.software-engineering-python]` table of its `pyproject.toml`.

## Its decisions

- [software-engineering-python:DEC-001-python-floor]: the files it covers, its tools, the project's environment, its numbers and how each is counted, how it names a function, its settings, the forms of suppression and where each reason goes.

## Dependencies

- **The floor's slot, at the version that ships the floor.** The capability's contribution is marked as needing it, so it installs only where the floor's slot is provided.
- **Python** and a project environment, at `.venv` or active in the run. Where the project installs its own package in place, the type check relies on an install by path entry, as uv makes, rather than by an import hook.
