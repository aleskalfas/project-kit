"""What the runner (`run-agent.py`) starts the harness with: a command line of a closed set
of flags, and, for a run held by its own settings, the person's variables it keeps.

Standard library only, and Python 3.9's, as the runner.
"""

from __future__ import annotations

import json
from typing import Any

import _carried_rules as carried_rules
import _sign_in as sign_in
from _run_answer import Refused
from _run_stream import RUN_MODE, RUN_TOOLS

#: The marker of a run (ADR-066 point 8). The runner refuses when it is in its
#: own environment, and sets it in the harness's. Nothing else sets or unsets it.
MARKER = "PKIT_AGENT_RUN"

#: The prefix of a run's agent name: the definition is passed under a name
#: unique to the run, so no other agent answers to it.
RUN_AGENT_PREFIX = "pkit-run-"

#: The closed set of flags of the confined form (ADR-066 point 4), each with
#: whether it takes a value. None of them approves a call, or loads
#: configuration other than the run's own. `--setting-sources ""` leaves out
#: every settings file; `--restricted` would also confine the file tools to the
#: workspace, and with no `--add-dir` the run could not read the clone. Which
#: of the two holds is a probe fact (ADR-066 point 3).
CONFINED_FLAGS = {
    "-p": False,
    "--setting-sources": True,
    "--settings": True,
    "--agents": True,
    "--agent": True,
    "--permission-mode": True,
    "--permission-prompts": True,
    "--tools": True,
    "--strict-mcp-config": False,
    "--disable-slash-commands": False,
    "--no-session-persistence": False,
    "--output-format": True,
    "--verbose": False,
    "--include-hook-events": False,
    "--effort": True,
}

#: The value each of those flags always takes in a confined run.
CONFINED_VALUES = {
    "--setting-sources": "",
    "--permission-mode": RUN_MODE,
    "--permission-prompts": "none",
    "--tools": ",".join(RUN_TOOLS),
    "--output-format": "stream-json",
}

#: The person's variables a confined run keeps, besides the sign-in ones and
#: the locale's `LC_*`: who the person is, and how the harness reaches its
#: model through a proxy or a gateway. No variable that changes the harness's
#: permissions, its sandbox or its configuration folder is among them, and no
#: `UV_*` (ADR-066 point 4).
KEPT_VARIABLES = (
    "HOME",
    "USER",
    "LOGNAME",
    "SHELL",
    "LANG",
    "HTTPS_PROXY",
    "https_proxy",
    "HTTP_PROXY",
    "http_proxy",
    "NO_PROXY",
    "no_proxy",
    "ANTHROPIC_BASE_URL",
)

#: The system's own folders, last on a confined run's PATH.
SYSTEM_PATH = ("/usr/bin", "/bin", "/usr/sbin", "/sbin")


def persons_variables(env: dict[str, str]) -> dict[str, str]:
    """The person's variables a held run keeps: `KEPT_VARIABLES`, the sign-in ones and
    the locale's."""
    return {
        key: value
        for key, value in env.items()
        if key in KEPT_VARIABLES or key in sign_in.SIGN_IN_VARIABLES or key.startswith("LC_")
    }


def agents_argument(run_name: str, definition: dict[str, Any]) -> str:
    """The value of `--agents`: the *definition* under the run's own name. Refuses one too
    long for one argument (ADR-123 point 5)."""
    agents = carried_rules.argument({run_name: definition})
    problem = carried_rules.argument_problem(agents)
    if problem is not None:
        raise Refused(problem)
    return agents


def held_command(
    harness: str,
    run_name: str,
    agents: str,
    settings: dict[str, Any],
    effort: str | None,
    flags: dict[str, bool],
    values: dict[str, str],
) -> list[str]:
    """The command line of a run held by its own settings: its form's closed set of
    *flags*, each with the value it always takes, *values*, and nothing else. *agents* is
    `agents_argument`'s for *run_name*."""
    argv = [
        harness,
        "-p",
        *(["--restricted"] if "--restricted" in flags else []),
        "--setting-sources",
        values["--setting-sources"],
        "--settings",
        json.dumps(settings),
        "--agents",
        agents,
        "--agent",
        run_name,
        "--permission-mode",
        RUN_MODE,
        "--permission-prompts",
        values["--permission-prompts"],
        "--tools",
        values["--tools"],
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--no-session-persistence",
        "--output-format",
        values["--output-format"],
        "--verbose",
        "--include-hook-events",
    ]
    if effort is not None:
        argv += ["--effort", effort]
    check_flags(argv, flags, values)
    return argv


def check_flags(
    argv: list[str], flags: dict[str, bool], values: dict[str, str] | None = None
) -> None:
    """Raise `Refused` when the command line passes a flag outside the closed
    set, a flag twice, a flag's value that reads as a flag, or a value other
    than the one the form always passes."""
    seen: set[str] = set()
    index = 1
    while index < len(argv):
        token = argv[index]
        if token not in flags:
            raise Refused(f"the command line passes {token!r}, which is not in the closed set")
        if token in seen:
            raise Refused(f"the command line passes {token!r} twice")
        seen.add(token)
        if flags[token]:
            index += 1
            if index >= len(argv) or argv[index].startswith("-"):
                raise Refused(f"the command line passes {token!r} with no value")
            if values is not None and token in values and argv[index] != values[token]:
                raise Refused(
                    f"the command line passes {token} {argv[index]!r}; the form passes only "
                    f"{values[token]!r}"
                )
        index += 1
