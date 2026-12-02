"""Shared internals of software-engineering's scripts: the floor's check and its validator
([software-engineering:DEC-005-floor-of-checks]).

Each script puts its own folder on `sys.path` and imports this package. Every module is
standard library only and runs on Python 3.9, since the scripts run under the bare
`python3`: a runner such as `uv run` would replace the variable that names the
environment the person has active, which the floor's check passes to each bundle.
"""
