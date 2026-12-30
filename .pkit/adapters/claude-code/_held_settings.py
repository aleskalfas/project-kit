"""The settings of a run that loads no settings file and is held by its own: a confined
run's (ADR-066 point 3) and a looking run's (ADR-132 point 2).

- **What they always hold** (`RUN_SETTINGS_FIXED`), and an object made of it (`placed`).
- **The denies carried over** from the settings files such a run leaves out
  (`left_out_settings`, `settings_denies`), less those its tool list holds
  (`held_by_tools`).
- **The harness's schema of them** (`SETTINGS_SCHEMA`, `schema_problems`): a `-p` run
  skips a value the harness rejects, so each form checks its settings first.

Each fact about the harness rests on Claude Code's documentation and its 2.1.302 release
until the probe (`probe-confined-run.py`, ADR-066 point 12) confirms it. Standard library
only, and Python 3.9's, as the runner.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import _sign_in as sign_in
from _run_answer import Refused
from _run_stream import RUN_MODE, RUN_TOOLS

#: Where Claude Code keeps the person's settings for one checkout, out of git
#: (ADR-029 point 1): the file an unconfined run carries from the person's
#: checkout into its folder where the request asks (ADR-066 point 10), and whose
#: denies a confined run carries (ADR-066 point 3).
LOCAL_SETTINGS = (".claude", "settings.local.json")

#: The part of the harness's settings schema the runner writes, as data
#: (ADR-066 point 3). A nested dict is an object with only those keys, `bool` a
#: boolean, `RULES` a list of permission rules, `STRINGS` a list of strings,
#: `PLUGINS_OFF` an object of plugin ids each set to `false`, and a tuple the
#: values the schema accepts. The credential setting's part is the sign-in
#: module's. The names and types are Claude Code 2.1.302's,
#: `enabledPlugins`, `blockReadsExemptPaths` and `sandbox.filesystem`'s two
#: 2.1.337's, and `sandbox.credentials` 2.1.347's (ADR-120's Context), a probe
#: fact: a `-p` run skips a value it rejects, so the runner checks first. The
#: harness's `enabledPlugins` also takes `true`, and its credential setting the
#: mode `mask`, which a confined run never writes.
RULES = "permission rules"
STRINGS = "strings"
PLUGINS_OFF = "plugins switched off"
SETTINGS_SCHEMA: dict[str, Any] = {
    "permissions": {
        "allow": RULES,
        "deny": RULES,
        "defaultMode": ("acceptEdits", "auto", "bypassPermissions", "default", "dontAsk", "plan"),
        "disableBypassPermissionsMode": ("disable",),
        "blockReadsOutsideWorkingDirectories": bool,
        "blockReadsExemptPaths": STRINGS,
    },
    "sandbox": {
        "enabled": bool,
        "failIfUnavailable": bool,
        "autoAllowBashIfSandboxed": bool,
        "allowUnsandboxedCommands": bool,
        "excludedCommands": STRINGS,
        "network": {"allowedDomains": STRINGS},
        "filesystem": {"allowRead": STRINGS, "denyRead": STRINGS},
        "credentials": sign_in.CREDENTIALS_SCHEMA,
    },
    "autoMemoryEnabled": bool,
    "enabledPlugins": PLUGINS_OFF,
}

#: What a confined run's settings always hold (ADR-066 points 3, 4 and 6): the
#: mode that refuses rather than asks, no bypass mode, the harness's block on
#: reads outside the working folder, which only the runner's two lists lift
#: (`read_lists`, ADR-118), the sandbox on and failing closed, no auto-approval,
#: no retry outside it, no allowed host, and the harness's memory off.
RUN_SETTINGS_FIXED: dict[tuple[str, ...], Any] = {
    ("permissions", "defaultMode"): RUN_MODE,
    ("permissions", "disableBypassPermissionsMode"): "disable",
    ("permissions", "blockReadsOutsideWorkingDirectories"): True,
    ("sandbox", "enabled"): True,
    ("sandbox", "failIfUnavailable"): True,
    ("sandbox", "autoAllowBashIfSandboxed"): False,
    ("sandbox", "allowUnsandboxedCommands"): False,
    ("sandbox", "network", "allowedDomains"): [],
    ("autoMemoryEnabled",): False,
}

#: A permission rule as the harness's schema takes it: `Tool` or
#: `Tool(content)`. A file tool takes no `:*` prefix form, and an MCP tool no
#: content. A probe fact, as the schema above is.
PERMISSION_RULE = re.compile(r"([A-Za-z][A-Za-z0-9_-]*)(?:\((.+)\))?", re.DOTALL)

FILE_TOOLS = frozenset({"Read", "Edit", "Write", "Glob", "Grep", "NotebookEdit", "MultiEdit"})
CONTROL = re.compile(r"[\x00-\x1f\x7f]")

#: A plugin's id, as `enabledPlugins` keys it: `<name>@<marketplace>`.
PLUGIN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*@[A-Za-z0-9][A-Za-z0-9._-]*")

#: The rule family of each file tool: the harness matches a path only against
#: `Read(...)` rules for the tools that read, and only against `Edit(...)` rules
#: for the tools that write. So a folder rule is written in its family's name,
#: and any other tool is a family of its own. A probe fact.
RULE_FAMILY = {
    "Read": "Read",
    "Grep": "Read",
    "Glob": "Read",
    "Write": "Edit",
    "Edit": "Edit",
    "MultiEdit": "Edit",
    "NotebookEdit": "Edit",
}

#: The rule families a run's tools fall in.
RUN_FAMILIES = frozenset(RULE_FAMILY.get(tool, tool) for tool in RUN_TOOLS)


def placed(values: dict[tuple[str, ...], Any]) -> dict[str, Any]:
    """A settings object that holds each of *values* at the place its keys name."""
    settings: dict[str, Any] = {}
    for path, value in values.items():
        place = settings
        for key in path[:-1]:
            place = place.setdefault(key, {})
        place[path[-1]] = list(value) if isinstance(value, list) else value
    return settings


def left_out_settings(env: dict[str, str], working_copy: Path, project_root: Path) -> list[Path]:
    """The settings files a confined run leaves out, whose deny rules it
    carries (ADR-066 point 3): the person's user settings, the working copy's
    project settings, and the person's checkout's project and local
    settings."""
    config = env.get("CLAUDE_CONFIG_DIR") or os.path.join(
        env.get("HOME") or str(Path.home()), ".claude"
    )
    return [
        Path(config) / "settings.json",
        working_copy / ".claude" / "settings.json",
        project_root / ".claude" / "settings.json",
        project_root.joinpath(*LOCAL_SETTINGS),
    ]


def settings_denies(paths: list[Path]) -> list[str]:
    """The deny rules of each settings file, copied as written. A file that
    is absent has none; one that cannot be read refuses the run, since its
    denies might be lost."""
    denies: list[str] = []
    for path in paths:
        if not os.path.lexists(path):
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise Refused(f"the deny rules of {path} cannot be read: {exc}") from None
        if not isinstance(data, dict):
            raise Refused(f"the deny rules of {path} cannot be read: it is not a JSON object")
        permissions = data.get("permissions")
        if permissions is None:
            continue
        if not isinstance(permissions, dict):
            raise Refused(f"the deny rules of {path} cannot be read: its permissions are no object")
        deny = permissions.get("deny")
        if deny is None:
            continue
        if not isinstance(deny, list) or not all(isinstance(rule, str) for rule in deny):
            raise Refused(f"the deny rules of {path} are not a list of rules")
        denies.extend(deny)
    return denies


def held_by_tools(rule: str) -> bool:
    """Whether a deny copied from a settings file names only what the run's
    tool list already takes away: a tool outside it, with no content the
    harness matches a run's tool against. `Edit` alone is one; `Edit(path)` is
    not, since the harness matches `Write` against it. A rule the harness's
    schema would reject is kept, so the settings' check refuses it."""
    match = PERMISSION_RULE.fullmatch(rule)
    if match is None or rule_problem(rule) is not None:
        return False
    tool, content = match.groups()
    if tool in RUN_TOOLS:
        return False
    return content is None or RULE_FAMILY.get(tool, tool) not in RUN_FAMILIES


def rule_problem(rule: Any) -> str | None:
    """What makes `rule` one the harness's schema would reject, or None."""
    if not isinstance(rule, str) or not rule.strip():
        return "is empty"
    if CONTROL.search(rule):
        return "holds a control character"
    match = PERMISSION_RULE.fullmatch(rule)
    if match is None:
        return "is not of the form Tool or Tool(content)"
    tool, content = match.groups()
    if "_" not in tool and not tool[0].isupper():
        return "names a tool that does not start with a capital"
    if tool.startswith("mcp__") and content is not None:
        return "gives an MCP tool a pattern"
    if content is not None and tool in FILE_TOOLS and ":*" in content:
        return "uses the :* prefix form on a file tool"
    if content == ":*":
        return "has no prefix before :*"
    return None


def schema_problems(value: Any, schema: Any, where: str) -> list[str]:
    if isinstance(schema, dict):
        if not isinstance(value, dict):
            return [f"{where or 'the settings'} is not an object"]
        inner = [(key, f"{where}.{key}" if where else key) for key in value]
        problems = [
            f"{name} is not a key the runner writes" for key, name in inner if key not in schema
        ]
        for key, name in inner:
            if key in schema:
                problems += schema_problems(value[key], schema[key], name)
        return problems
    if schema is bool:
        return [] if isinstance(value, bool) else [f"{where} is not a boolean"]
    if isinstance(schema, tuple):
        return [] if value in schema else [f"{where} {value!r} is not one of {', '.join(schema)}"]
    if schema == PLUGINS_OFF:
        return _plugins_off_problems(value, where)
    if schema in sign_in.DENIED_KEYS:
        return sign_in.denied_problems(value, where, sign_in.DENIED_KEYS[schema])
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        return [f"{where} is not a list of strings"]
    if schema == RULES:
        return [
            f"{where} rule {rule!r} {problem}"
            for rule in value
            for problem in [rule_problem(rule)]
            if problem
        ]
    return []


def _plugins_off_problems(value: Any, where: str) -> list[str]:
    """What makes *value* other than an object of plugin ids each set to
    `false`: a confined run's settings switch plugins off, and turn none on."""
    if not isinstance(value, dict):
        return [f"{where} is not an object"]
    problems = [
        f"{where} key {key!r} is not a plugin's id" for key in value if not PLUGIN_ID.fullmatch(key)
    ]
    problems += [
        f"{where} sets {key!r} to {json.dumps(setting)}; a confined run only switches a plugin off"
        for key, setting in value.items()
        if setting is not False
    ]
    return problems
