"""Shared internals of software-engineering's scripts: the floor's check and its validator
([software-engineering:DEC-005-floor-of-checks]), the check of libraries
([software-engineering:DEC-016-technology-choices] point 3), the answer that gives the agents
their pages of good practice (ADR-116), the check of a design brief's form
([software-engineering:DEC-020-design-brief]), and the look at a page in a real browser
([software-engineering:DEC-022-page-looked-at-in-browser]).

Each script puts its own folder on `sys.path` and imports this package. Every module but
those below is standard library only and runs on Python 3.9, since the floor's check and the
check of libraries run under the bare `python3`: a runner such as `uv run` would replace the
variable that names the environment the person has active, which both pass to each bundle.
These read YAML with ruamel.yaml, themselves or through a module they import, and only the
scripts that run under `uv run --script` import them:

- `plain_yaml`, `floor_yaml`: `read-floor` and `check-settings`;
- `plain_yaml`, `libraries_yaml`, which also reads a JSON schema with jsonschema:
  `read-libraries`;
- `commit_tree`, `conventions`, `practice_source` and `practice_answer`: `pages`;
- `own_records`, through `conventions`: `check-briefs`.
"""
