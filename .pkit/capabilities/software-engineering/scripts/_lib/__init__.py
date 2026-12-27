"""Shared internals of software-engineering's scripts: the floor's check and its validator
([software-engineering:DEC-005-floor-of-checks]), the answer that gives the agents their
pages of good practice (ADR-116), and the check of a design brief's form
([software-engineering:DEC-020-design-brief]).

Each script puts its own folder on `sys.path` and imports this package. Every module but
those below is standard library only and runs on Python 3.9, since the floor's check runs
under the bare `python3`: a runner such as `uv run` would replace the variable that names
the environment the person has active, which the floor's check passes to each bundle. These
read YAML with ruamel.yaml, themselves or through a module they import, and only the scripts
that run under `uv run --script` import them:

- `floor_yaml`: `read-floor` and `check-settings`;
- `commit_tree`, `conventions`, `practice_source` and `practice_answer`: `pages`;
- `own_records`, through `conventions`: `check-briefs`.
"""
