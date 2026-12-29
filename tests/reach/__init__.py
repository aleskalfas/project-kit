"""The traced run: what each test of the suite reaches, recorded into a map (ADR-114).

A workflow of its own, `.github/workflows/test-reach.yml`, runs the whole suite traced
on each push to `main`, in parts, and keeps the map once every part passed:

    python -m tests.reach run --out <records> -- <pytest arguments>
    python -m tests.reach map --records <records>... --parts <n> --out <map>

- `hook/`: the recorder every Python process of the run loads (`pkit_reach.py`).
- `plugin.py`: the pytest plugin that tells the recorder whose work is being done.
- `build.py`: the map, built from the records.

The selector that reads the map is `scripts/suite_selection/`.
"""
