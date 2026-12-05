"""Shared internals of software-engineering's scripts: the floor's check and its validator
([software-engineering:DEC-005-floor-of-checks]).

Each script puts its own folder on `sys.path` and imports this package. Every module but
`floor_yaml` is standard library only and runs on Python 3.9, since the floor's check runs
under the bare `python3`: a runner such as `uv run` would replace the variable that names
the environment the person has active, which the floor's check passes to each bundle.
`floor_yaml` reads YAML with ruamel.yaml, and only the scripts that run under `uv run
--script`, `read-floor` and `check-settings`, import it.
"""
