"""Which tests a pull request's full run runs, by a map `main` records (ADR-114).

A traced run of the whole suite on each push to `main` records the files each test
reaches, into a map kept with that run (`tests/reach/`). On a pull request, the
base's copy of this package reads the newest map such a run kept, and the change
between the map's commit and the merge the run tests, and keeps each test the map
ties to a changed file and every test the map does not know. Doubt runs the whole
suite.

- `reach_map`: the map's format, and what it answers of a path.
- `change`: the files a change adds, changes and removes.
- `run_all`: the files and the cases that run the whole suite (ADR-114 point 4).
- `switch`: whether selection is on, and whether the proof still covers it.
- `document`: the selection a run hands its parts.
- `decision`: the selection, from all of these.
- `github`: what the selector, the finder of misses and the proof read of GitHub.
- `select`, `misses` and `proof`: the commands, run as `python -m scripts.suite_selection`.
"""
