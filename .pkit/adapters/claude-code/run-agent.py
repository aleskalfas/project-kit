#!/usr/bin/env python3
"""The Claude Code adapter's agent runner (ADR-066 points 1 to 4, 6, 8 to 10 and 12).

The backbone's run command, `pkit agents run`, starts this script as the
command the adapter registers under `run-agent`. It never runs on its own
behalf: a command that starts an agent asks the backbone, and the backbone
starts this runner, which starts Claude Code. The tie to `claude` lives here,
and nowhere in a capability.

**The request**, one JSON document on standard input: `schema_version` (1),
`agent`, `brief`, `limit_seconds`, `effort` (a level or null), and either
`folder` (the unconfined form, the review command's runs and a drift command's
run a person watches, ADR-066 point 10) or `confined` (the confined form, which
every fixer's run takes where the harness holds it) with `carried_rules`, the
text the agent's instructions end with (ADR-123). With `folder`, the request
may carry `local_settings_from`, the person's checkout, and, for a run in a
reviewer's clone, `seat_permissions` (ADR-102 point 3). A request that carries
any other key is refused, never run without it.

**The marker** (ADR-066 point 8). The runner refuses whenever `PKIT_AGENT_RUN`
is in its own environment, empty included, and sets `PKIT_AGENT_RUN=1` in the
harness's environment, so every process of a run inherits it.

**The unconfined form** (ADR-066 point 10, ADR-087 point 3). The runner
refuses when `claude` is not on the path. For a name some place of the
methodology ships, it asks the agents area's picker, through the deploy's
resolver beside it, which definition is the agent, in the project's tree it lies
in. It passes that definition as the confined form resolves it, under a name
unique to the run (`--agents`, `--agent`), so the harness loads that agent and no
other copy of the name, and it refuses where the confined form refuses the
definition. For a name no place ships, it refuses when the agent is not
deployed, and starts `claude -p --agent <agent>`, which loads an agent the
project wrote straight into the harness's own folder. Either way `--effort
<level>` is passed where one is set, and the harness starts in the request's
folder. The run takes the person's and the project's settings there, as a
session started in that folder would. Where the request names the person's
checkout, the runner first carries their local settings from it into the
folder (`carry_local_settings`, ADR-066 point 10). The harness gets the runner's
environment, less the backbone's variables for its run of this runner
(`RUN_VARIABLES`).

**In a reviewer's clone** (ADR-102 point 3), the request's `seat_permissions`
names the seat's clone and a settings folder beside the run's folder. The
runner writes there the allow, ask and deny rules of the seat's clone's
settings file, and nothing else, and passes that file with `--settings`, the
one flag this run adds to the unconfined form's closed set (`REVIEWER_FLAGS`).
No snapshot of a realized model binds a seat's clone yet (ADR-095), so it names
no bound and registers no hook of its own.

**The confined form** (ADR-066 points 2 to 6 and 9). Before the harness starts,
the runner refuses, naming the cause, when the run's rules allow a file tool to
read past the clone, when the harness's version lies outside `TESTED_RANGE`
(empty until the adapter's author widens it to a release the probe passed on, so
every confined run is refused today), when the
platform has no sandbox the harness can use, when a route to the harness's
sign-in stays open that no means the adapter declares closes (`check_sign_in`,
ADR-120 point 3), when this runner is not the working copy's own, when the
agent's definition fails its check, when that definition with the project's
operational rules at its end is too long for one argument
(`_carried_rules.py`, ADR-123), when a folder of the run's own programs
would open the person's files (ADR-118 point 2), or when the run's settings fail
the part of the harness's settings schema the runner writes. It then starts the
harness in the run's workspace with only the run's settings, which lift the
harness's read block for the clone, for the file tools and the shell, and for
the run's own programs, for the shell alone, deny the shell the person's
checkout and the folders outside the home folder where other programs or people
leave files, which the block leaves open (`read_lists`, `_shared_folders.py`,
ADR-118), switch off
each plugin built into the harness that the adapter declares for its release
(`BUILTIN_PLUGINS`), and deny the harness's sign-in to the run's programs
(`sign_in_means`, ADR-120 point 2), the checked definition
under a name unique to the run, and a closed set of flags. The harness is given
the run's temp folder by a short link to it, since it keeps the shell's temp
files out of a folder whose path is long (`watch_with_temp_link`, ADR-066 point
6), as a working run's harness is too. The runner removes the link once the run
ends. It reads the
harness's stream: a start report that does not match the run's settings, any
plugin it lists among them, or a hook, ends the run at once. The adapter's
README, "The agent runner", states each part.

**Both forms.** The brief goes on standard input, so no word of it is read as
a flag. The harness starts in a session of its own. At the limit the runner
ends the harness and every process still descended from it (`end_harness`).
Asked to stop (`SIGTERM`, `SIGHUP`, `SIGINT`), it ends the harness the same
way, then exits with no answer.

**The answer**, one JSON document on standard output, exit 0: `schema_version`
(1), `ending` (`finished`, `not-started`, `timed-out` or `refused`),
`exit_code` (the harness's when it finished, else null), `output`,
`diagnostics` (the harness's standard error), `reason`. For the unconfined form
`output` is the harness's standard output. For a confined request the answer
also carries `refused_calls` and `start_report`, and `output` is the agent's
final message, never a tool's result.

Runs under the system `python3`, standard library only, as the permission hook
does: no `uv`, nothing to provision.
"""

from __future__ import annotations

import contextlib
import importlib.util
import json
import os
import queue
import re
import secrets
import shutil
import signal
import stat
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterable
from pathlib import Path
from types import ModuleType
from typing import Any

# The clone's check after a confined run reads a new file in it, a bytecode cache among
# them, as a breach (ADR-066 point 7), so nothing this runner imports writes one.
sys.dont_write_bytecode = True

import _carried_rules as carried_rules  # noqa: E402  # imported by name from the runner's own folder, once its bytecode is kept out of the clone
import _process_gate as process_gate  # noqa: E402  # likewise
import _shared_folders as shared_folders  # noqa: E402  # likewise
import _sign_in as sign_in  # noqa: E402  # likewise
import _temp_link as temp_link  # noqa: E402  # likewise
import _working_run as working_run  # noqa: E402  # likewise

REQUEST_VERSION = 1
ANSWER_VERSION = 1

#: The harness's command line.
HARNESS = "claude"

#: The marker of a run (ADR-066 point 8). The runner refuses when it is in its
#: own environment, and sets it in the harness's. Nothing else sets or unsets it.
MARKER = "PKIT_AGENT_RUN"

#: The part of the offline marker a command reads. The backbone's run command
#: sets it for a confined run, and the runner keeps it in the harness's
#: environment, so the run is held offline (ADR-122 point 1).
OFFLINE = "PKIT_OFFLINE"

#: The keys of an unconfined request, `local_settings_from` among them where
#: the caller asks for the person's local settings, and `seat_permissions` for
#: a run in a reviewer's clone (ADR-102 point 3). Any other key is refused.
REQUEST_KEYS = frozenset(
    {
        "schema_version",
        "agent",
        "brief",
        "folder",
        "local_settings_from",
        "seat_permissions",
        "limit_seconds",
        "effort",
    }
)

#: The keys only an unconfined request carries.
UNCONFINED_KEYS = frozenset({"folder", "local_settings_from", "seat_permissions"})

#: The keys of a confined request: the unconfined form's, without
#: `UNCONFINED_KEYS`, with `confined` and the carried rules (ADR-123 point 2).
CONFINED_REQUEST_KEYS = (REQUEST_KEYS - UNCONFINED_KEYS) | {"confined", carried_rules.KEY}

#: The keys of a request's `seat_permissions`: the seat's clone whose settings
#: file gives the run's rules, and the folder the runner writes them in.
SEAT_PERMISSIONS_KEYS = frozenset({"seat_clone", "settings_folder"})

#: Where Claude Code keeps a project's settings, in git: the file whose allow,
#: ask and deny rules a run in a reviewer's clone takes from the seat's clone
#: (ADR-102 point 3). The harness keeps it from sandboxed writes (ADR-095's
#: precondition).
PROJECT_SETTINGS = (".claude", "settings.json")

#: The rules of that file a reviewer's run takes, and nothing else of it.
SEAT_RULES = ("allow", "ask", "deny")

#: The file the runner writes those rules in, in the request's settings folder,
#: and the most of the seat's settings file it reads.
SEAT_SETTINGS_FILE = "settings.json"
SEAT_SETTINGS_LIMIT = 1024 * 1024

#: Where Claude Code keeps the person's settings for one checkout, out of git
#: (ADR-029 point 1): the file an unconfined run carries from the person's
#: checkout into its folder where the request asks (ADR-066 point 10), and whose
#: denies a confined run carries (ADR-066 point 3).
LOCAL_SETTINGS = (".claude", "settings.local.json")

#: How the runner writes the copy of the local settings: a new file, never
#: through a link.
NEW_FILE_FLAGS = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW

#: The keys of a request's `confined` object, and the ones that name a folder.
#: `backbone_folders` names the folders the run's `pkit` reads the backbone's
#: code from (ADR-118 point 2).
CONFINED_KEYS = frozenset(
    {
        "working_copy",
        "workspace",
        "temp",
        "pkit_folder",
        "backbone_folders",
        "project_root",
        "rules",
        "excluded",
    }
)
CONFINED_FOLDERS = ("working_copy", "workspace", "temp", "pkit_folder", "project_root")

#: The closed set of flags of the unconfined form (ADR-066 point 4), each with
#: whether it takes a value. No member approves a call by itself. `--agents`
#: passes the agent's checked definition, for a name some place ships (ADR-087
#: point 3).
FLAGS = {"-p": False, "--agents": True, "--agent": True, "--effort": True}

#: The closed set of a run in a reviewer's clone: the unconfined form's, and
#: `--settings`, the file of the seat's allow, ask and deny rules the runner
#: writes, which carries nothing else (ADR-102 point 3).
REVIEWER_FLAGS = {**FLAGS, "--settings": True}

#: A confined run's tools (ADR-066 point 4): reading, searching, writing new
#: files and the shell.
RUN_TOOLS = ("Read", "Glob", "Grep", "Write", "Bash")

#: The one mode a confined run starts in: it refuses every call that would ask.
RUN_MODE = "dontAsk"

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

#: The harness's effort levels, the methodology's vocabulary.
EFFORT_LEVELS = ("low", "medium", "high", "xhigh", "max")

#: The longest limit a run takes, as the backbone bounds it: a week.
MAX_LIMIT_SECONDS = 7 * 24 * 60 * 60

#: An agent's name, as the backbone admits it: no flag, no path.
AGENT_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")

#: The backbone's own variables for its run of this runner. The harness's run
#: is not part of that run, so they are not passed on.
RUN_VARIABLES = ("PKIT_COMMAND_DEADLINE", "PKIT_COMMAND_STRAYS", "PKIT_RUN_CACHE")

#: Where the process table is read: the system's own `ps` only, so no `ps` on
#: the run's PATH stands in for it.
PS_CANDIDATES = ("/bin/ps", "/usr/bin/ps")

#: How many times the runner walks the process table for descendants it has not
#: stopped yet. A stopped process starts nothing, so a few walks find them all.
END_ROUNDS = 10

FINISHED = "finished"
NOT_STARTED = "not-started"
TIMED_OUT = "timed-out"
REFUSED = "refused"

# --- the confined form's facts about the harness -----------------------------------
#
# Each value below rests on Claude Code's documentation and its 2.1.302 release,
# and the lists that lift the read block on its 2.1.337 settings schema (ADR-118),
# until the probe (`probe-confined-run.py`, ADR-066 point 12) confirms it.

#: The harness versions the confined form was tested on: the lowest and the
#: highest, both included (ADR-066 points 2 and 12). Empty until the adapter's
#: author widens it to a release the probe passed on. Only that author widens it
#: (COR-047 point 2).
TESTED_RANGE: tuple[str, ...] = ()

#: How the harness prints its version: the first `X.Y.Z` of `claude --version`.
VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)")

#: The plugins built into Claude Code 2.1.337, on which later releases build.
_BUILTIN_PLUGINS_2_1_337 = (
    "cc-plugin-agents-md",
    "cc-plugin-diff",
    "cc-plugin-easel",
    "cc-plugin-plugin-authoring",
    "cc-plugin-privacy",
    "cc-plugin-telemetry",
    "cc-plugin-verbs",
    "cc-plugin-you-should-know",
)

#: The plugins built into the harness, by the release they are declared from: a
#: confined run's settings switch off those of the latest release at or below
#: the harness's, and none below the first. A release that adds one still ends
#: every run at its start report until it is declared here (ADR-066 point 9).
#: A built-in plugin may load only in some sessions, as `cc-plugin-easel` does
#: only under a claude.ai subscription sign-in, so one `claude plugin list`
#: omits it. So the list holds those the harness's documentation names as
#: switchable too, beside the ones a session lists, `cc-plugin-you-should-know`
#: off by its own default among them. Each release's list is whole, since the
#: latest one alone is switched off.
BUILTIN_PLUGINS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("2.1.337", _BUILTIN_PLUGINS_2_1_337),
    ("2.1.353", (*_BUILTIN_PLUGINS_2_1_337, "cc-plugin-flag", "cc-plugin-flag-gate")),
)

#: The marketplace a built-in plugin's id names: `<name>@builtin`.
BUILTIN_MARKETPLACE = "builtin"

#: A plugin's id, as `enabledPlugins` keys it: `<name>@<marketplace>`.
PLUGIN_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*@[A-Za-z0-9][A-Za-z0-9._-]*")

#: What the harness's sandbox needs (ADR-066 point 6). On macOS it is the
#: system's own `sandbox-exec`. On Linux it is bubblewrap and socat, found on
#: the run's PATH. Any other platform has no sandbox the harness can use.
MACOS_SANDBOX = "/usr/bin/sandbox-exec"
LINUX_SANDBOX = ("bwrap", "socat")

#: The harness's sign-in variables, as the sign-in module lists them.
SIGN_IN_VARIABLES = sign_in.SIGN_IN_VARIABLES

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

#: The variables that place the temp folders in the run's temp folder, each by
#: a short link to it (`_temp_link.py`): the system's, which on Linux also
#: places the sandbox's sockets, and the harness's own, which places the
#: shell's. That the shell's temp folder lies there is a probe fact (ADR-066
#: points 6 and 12).
TEMP_VARIABLES = ("TMPDIR", "CLAUDE_CODE_TMPDIR")

#: The system's own folders, last on a confined run's PATH.
SYSTEM_PATH = ("/usr/bin", "/bin", "/usr/sbin", "/sbin")

#: Where the backbone runs this runner from: the working copy's adapter folder
#: (ADR-066 point 3). The deploy's resolver lies beside it, and so does the
#: adapter's declaration of tool access, which the reader reads (ADR-086 point 4).
ADAPTER_FOLDER = Path(__file__).resolve().parent
ADAPTER_PATH = (".pkit", "adapters", "claude-code")
RESOLVER = "_resolve_agent.py"

#: The flag that has the resolver keep the methodology's keys of tool access,
#: `tools` and `withheld`, which the runner reads and then writes in Claude
#: Code's (ADR-086 point 4).
METHODOLOGY_KEYS_FLAG = "--methodology-keys"

#: The resolver's entry that answers which definition of a name is the agent, as
#: the agents area's picker answers it (ADR-087 point 2): the runner has no YAML
#: library, and the picker's reader of the records needs one.
PICK_FLAG = "--pick"

#: The agents area's reader of an agent's tool access, in the working copy
#: (ADR-086 point 1), and the functions the runner calls in it.
READER_PATH = (".pkit", "agents", "tool_access.py")
READER_FUNCTIONS = (
    "tool_access",
    "read_declaration",
    "declaration_path",
    "harness_refusal",
    "BadDeclaration",
)

#: The longest the runner waits for the harness's version, and for the
#: deploy's resolution of the agent. Both count against the run's limit.
VERSION_SECONDS = 30
RESOLVE_SECONDS = 120

#: How long the runner waits for the stream's last lines once the harness has
#: exited, and how often it looks whether it has.
STREAM_GRACE_SECONDS = 2
POLL_SECONDS = 0.5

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

#: The harness's two lists that lift its block on reads outside the working
#: folder (ADR-118): the paths the block lets the file tools read, which the
#: harness reads only from `--settings`, and the paths the sandbox lets the
#: shell read. And the paths the sandbox denies the shell, over which the
#: second list takes precedence.
EXEMPT_PATHS = ("permissions", "blockReadsExemptPaths")
SHELL_READS = ("sandbox", "filesystem", "allowRead")
SHELL_DENIES = ("sandbox", "filesystem", "denyRead")

#: Where the run's settings carry the credential setting (ADR-120 point 2).
CREDENTIALS = ("sandbox", "credentials")

#: A permission rule as the harness's schema takes it: `Tool` or
#: `Tool(content)`. A file tool takes no `:*` prefix form, and an MCP tool no
#: content. A probe fact, as the schema above is.
PERMISSION_RULE = re.compile(r"([A-Za-z][A-Za-z0-9_-]*)(?:\((.+)\))?", re.DOTALL)
FILE_TOOLS = frozenset({"Read", "Edit", "Write", "Glob", "Grep", "NotebookEdit", "MultiEdit"})
CONTROL = re.compile(r"[\x00-\x1f\x7f]")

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

#: A tool's name in a rule.
TOOL_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]*")

#: A command token a rule may hold: none holds whitespace, a quote, `*`, `(`,
#: `)` or a control character, so no token widens the rule it is rendered into.
TOKEN_REFUSED = re.compile(r"[\s'\"`*()\x00-\x1f\x7f]")

# --- the agent's definition ----------------------------------------------------

#: The front-matter fields of the methodology's shape (ADR-066 point 3): those
#: of `refs.Declared`, the shape the methodology gives its agents and skills,
#: with `reads` holding its three lists, and an agent's name, description,
#: tool access (`tools` or `withheld`, COR-013 point 7), model and effort. A
#: parity test holds this set to `src/project_kit/refs.py`. Any other field
#: refuses the run, Claude Code's own `disallowedTools` among them.
DEFINITION_FIELDS = frozenset(
    {
        "name",
        "description",
        "tools",
        "withheld",
        "model",
        "effort",
        "reads",
        "owns",
        "needs",
        "answers",
        "gates",
        "storyboards",
        "composes",
    }
)

#: The prefix of a run's agent name: the definition is passed under a name
#: unique to the run, so no other agent answers to it.
RUN_AGENT_PREFIX = "pkit-run-"

#: The front matter and the body of a resolved definition, as the resolver
#: splits them.
FRONT_MATTER = re.compile(r"^---\n(.*?\n)---\n(.*)$", re.DOTALL)

#: A top-level field of the front matter.
FIELD_LINE = re.compile(r"([A-Za-z_][A-Za-z0-9_-]*):(?:[ \t]+(.*))?")

#: A block scalar's header: its style and chomping, no indentation indicator.
BLOCK_HEADER = re.compile(r"([|>])([+-]?)(?:[ \t]+#.*)?")

#: The first characters of a node the reader does not take as a plain value.
PLAIN_REFUSED = tuple("[]{}&*!|>%@`,?#")

#: The escapes of a double-quoted scalar, as YAML reads them.
ESCAPES = {
    "\\": "\\",
    '"': '"',
    "/": "/",
    " ": " ",
    "0": "\0",
    "a": "\x07",
    "b": "\b",
    "t": "\t",
    "n": "\n",
    "v": "\x0b",
    "f": "\f",
    "r": "\r",
    "e": "\x1b",
    "N": "\x85",
    "_": "\xa0",
    "L": chr(0x2028),
    "P": chr(0x2029),
}
ESCAPE = re.compile(r"\\(x[0-9A-Fa-f]{2}|u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8}|.)", re.DOTALL)

#: The resolver's warnings: a line with this prefix. One that drops the model
#: or the effort refuses the run, and only the optional-read warning and the
#: warning of an overlay value written as a list or a mapping, which the
#: resolver deploys as its text (ADR-110 point 1), do not.
WARNING_PREFIX = "warning: "
DROPPED_POLICY = re.compile(r"warning: (model|effort) ")
OPTIONAL_READ = "warning: optional category <"
OVERLAY_VALUE = "warning: overlay value "
PASSING_WARNINGS = (OPTIONAL_READ, OVERLAY_VALUE)

# The harness, once started: what a signal to stop ends first.
_harness: list[subprocess.Popen[bytes]] = []


class Refused(Exception):
    """The run is refused before it starts; the message is the reason."""


def answer(
    ending: str,
    *,
    exit_code: int | None = None,
    output: str = "",
    diagnostics: str = "",
    reason: str = "",
    confined: bool = False,
    refused_calls: list[dict[str, str]] | None = None,
    start_report: dict[str, Any] | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "schema_version": ANSWER_VERSION,
        "ending": ending,
        "exit_code": exit_code,
        "output": output,
        "diagnostics": diagnostics,
        "reason": reason,
    }
    if confined:
        result["refused_calls"] = refused_calls or []
        result["start_report"] = start_report
    return result


def check_marker(env: dict[str, str]) -> None:
    """Refuse when the marker of a run is set at all, empty included."""
    if MARKER in env:
        raise Refused(
            f"{MARKER} is set, so this runner was started inside an agent run, and a run "
            "starts no other agent (ADR-066 point 8)"
        )


# --- the request ----------------------------------------------------------------------


def carries_confined(text: str) -> bool:
    """Whether the request asks for the confined form, read before its check,
    so even a refusal of it answers with the confined form's keys."""
    with contextlib.suppress(ValueError):
        request = json.loads(text)
        return isinstance(request, dict) and "confined" in request
    return False


def read_request(text: str) -> dict[str, Any]:
    """The request, checked. Raises `Refused` naming what is wrong."""
    try:
        request = json.loads(text)
    except ValueError as exc:
        raise Refused(f"the request is not a JSON document: {exc}") from None
    if not isinstance(request, dict):
        raise Refused("the request is not a JSON object")
    confined = "confined" in request
    unknown = sorted(set(request) - (CONFINED_REQUEST_KEYS if confined else REQUEST_KEYS))
    if unknown:
        raise Refused(
            "the request carries keys this runner does not run: "
            + ", ".join(unknown)
            + (". The confined form takes no folder" if confined and "folder" in unknown else "")
        )
    version = request.get("schema_version")
    if version != REQUEST_VERSION or isinstance(version, bool):
        raise Refused(f"the request's schema_version is {version!r}; this runner reads 1")
    agent = request.get("agent")
    if not isinstance(agent, str) or not AGENT_NAME.fullmatch(agent):
        raise Refused(f"the agent {agent!r} is not a name")
    brief = request.get("brief")
    if not isinstance(brief, str) or not brief.strip() or "\0" in brief:
        raise Refused("the brief is empty, or not text")
    if confined:
        request["confined"] = read_confined(request["confined"])
        problem = carried_rules.request_problem(request)
        if problem is not None:
            raise Refused(problem)
    else:
        folder = request.get("folder")
        if (
            not isinstance(folder, str)
            or not Path(folder).is_absolute()
            or not Path(folder).is_dir()
        ):
            raise Refused(f"the folder {folder!r} is not a directory")
        checkout = request.get("local_settings_from", "")
        if "local_settings_from" in request and (
            not isinstance(checkout, str)
            or not Path(checkout).is_absolute()
            or not Path(checkout).is_dir()
        ):
            raise Refused(
                f"the checkout the local settings come from, {checkout!r}, is not a directory"
            )
        if "seat_permissions" in request:
            read_seat_permissions(request["seat_permissions"], folder)
    limit = request.get("limit_seconds")
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= MAX_LIMIT_SECONDS:
        raise Refused(f"the limit {limit!r} is not from 1 to {MAX_LIMIT_SECONDS} seconds")
    effort = request.get("effort")
    if effort is not None and effort not in EFFORT_LEVELS:
        raise Refused(f"the effort {effort!r} is not one of {', '.join(EFFORT_LEVELS)}")
    return request


def _real(path: str) -> Path:
    return Path(os.path.realpath(path))


def _inside(path: str | Path, folder: str | Path) -> bool:
    """Whether `path` lies strictly inside `folder`, links followed."""
    return _real(str(folder)) in _real(str(path)).parents


def read_seat_permissions(permissions: Any, folder: str) -> None:
    """Check a request's `seat_permissions` (ADR-102 point 3): the seat's clone and
    the settings folder, each an absolute directory, the settings folder no link and
    lying outside the run's folder, which the run writes."""
    if not isinstance(permissions, dict) or set(permissions) != SEAT_PERMISSIONS_KEYS:
        raise Refused(
            "the request's seat_permissions is not an object of seat_clone and settings_folder"
        )
    for key in sorted(SEAT_PERMISSIONS_KEYS):
        value = permissions[key]
        if not isinstance(value, str) or not os.path.isabs(value) or not os.path.isdir(value):
            raise Refused(f"the request's {key} {value!r} is not an absolute directory")
    settings_folder = permissions["settings_folder"]
    if (
        os.path.islink(settings_folder)
        or _real(settings_folder) == _real(folder)
        or _inside(settings_folder, folder)
        or _inside(folder, settings_folder)
    ):
        raise Refused(
            "the request's settings folder is a link, or lies in or around the run's folder, "
            "which the run writes (ADR-102 point 3)"
        )


def read_confined(confined: Any) -> dict[str, Any]:
    """The request's `confined` object, checked: its folders, its rules and its
    exclusions."""
    if not isinstance(confined, dict):
        raise Refused("the request's confined is not a JSON object")
    unknown = sorted(set(confined) - CONFINED_KEYS)
    if unknown:
        raise Refused(
            "the request's confined carries keys this runner does not run: " + ", ".join(unknown)
        )
    missing = sorted(CONFINED_KEYS - set(confined))
    if missing:
        raise Refused("the request's confined lacks " + ", ".join(missing))
    for key in CONFINED_FOLDERS:
        value = confined[key]
        if not isinstance(value, str) or not os.path.isabs(value) or not os.path.isdir(value):
            raise Refused(f"the confined run's {key} {value!r} is not an absolute directory")
    if os.path.islink(confined["workspace"]) or not _inside(
        confined["workspace"], confined["working_copy"]
    ):
        raise Refused("the confined run's workspace is not a folder inside its working copy")
    if not _inside(confined["temp"], confined["workspace"]):
        raise Refused(
            "the confined run's temp folder is not inside its workspace, so the shell's temp "
            "folder could not lie there (ADR-066 point 6)"
        )
    if _real(confined["pkit_folder"]) == _real(confined["workspace"]) or _inside(
        confined["pkit_folder"], confined["workspace"]
    ):
        raise Refused(
            "the confined run's pkit folder lies in its workspace, a folder the run writes "
            "(ADR-066 point 6)"
        )
    for key in ("working_copy", "pkit_folder", "project_root"):
        if any(sign_in.PATTERN.search(spelling) for spelling in sign_in.spellings(confined[key])):
            raise Refused(
                f"the confined run's {key} holds a character a listed path could read as a pattern"
            )
    read_backbone_folders(confined["backbone_folders"])
    rules = confined["rules"]
    if not isinstance(rules, dict) or set(rules) != {"allow", "deny"}:
        raise Refused("the confined run's rules are not an object of allow and deny")
    for side in ("allow", "deny"):
        if not isinstance(rules[side], list):
            raise Refused(f"the confined run's {side} rules are not a list")
        for rule in rules[side]:
            render_rule(rule)
    for rule in rules["allow"]:
        if reads_past(rule, confined["working_copy"]):
            raise Refused(
                f"the allow {render_rule(rule)} lets a file tool read past the clone, and "
                "no read rule of a confined run reaches past it (ADR-118 point 1)"
            )
    excluded = confined["excluded"]
    if not isinstance(excluded, list):
        raise Refused("the confined run's excluded commands are not a list")
    allowed = [rule["command"] for rule in rules["allow"] if "command" in rule]
    for prefix in excluded:
        render_command(prefix)
        if prefix not in allowed:
            raise Refused(
                f"the excluded command {prefix!r} is not one the run's rules allow "
                "(ADR-066 point 6)"
            )
    return confined


def read_backbone_folders(folders: Any) -> None:
    """Check the request's `backbone_folders`: a list of absolute directories, each
    a plain path with no character a listed path could read as a pattern."""
    if not isinstance(folders, list):
        raise Refused("the confined run's backbone_folders is not a list")
    for folder in folders:
        if (
            not isinstance(folder, str)
            or not os.path.isabs(folder)
            or not os.path.isdir(folder)
            or sign_in.PATTERN.search(folder)
        ):
            raise Refused(
                f"the confined run's backbone folder {folder!r} is not an absolute directory "
                "with a plain path"
            )


def reads_past(rule: dict[str, Any], clone: str) -> bool:
    """Whether *rule* lets a file tool read past the clone (ADR-118 point 1): a
    rule in the `Read` family on the whole tool, or on a folder whose real path
    lies outside the clone's."""
    if "command" in rule or RULE_FAMILY.get(rule["tool"]) != "Read":
        return False
    if "folder" not in rule:
        return True
    return not sign_in.within(os.path.realpath(rule["folder"]), os.path.realpath(clone))


# --- the run's rules and settings -----------------------------------------------------


def render_command(tokens: Any) -> str:
    """A command's tokens, joined by one space. Raises `Refused` for a token
    that could widen the rule it is rendered into."""
    if not isinstance(tokens, list) or not tokens:
        raise Refused(f"the command {tokens!r} is not a list of tokens")
    for token in tokens:
        if not isinstance(token, str) or not token or TOKEN_REFUSED.search(token):
            raise Refused(
                f"the command token {token!r} is empty, or holds whitespace, a quote, `*`, "
                "a parenthesis or a control character"
            )
    return " ".join(tokens)


def render_rule(rule: Any) -> str:
    """One rule of the request, in the harness's terms. `{"tool": T}` is the
    whole tool; `{"tool": T, "folder": F}` is the tool on F and everything
    under it, written in T's rule family (`Write` as `Edit`, `Grep` and `Glob`
    as `Read`); `{"command": [...]}` is a shell command starting with those
    tokens."""
    if not isinstance(rule, dict):
        raise Refused(f"the rule {rule!r} is not an object")
    keys = set(rule)
    if keys == {"command"}:
        return f"Bash({render_command(rule['command'])}:*)"
    if keys not in ({"tool"}, {"tool", "folder"}):
        raise Refused(f"the rule {rule!r} is in none of the three forms")
    tool = rule["tool"]
    if not isinstance(tool, str) or not TOOL_NAME.fullmatch(tool):
        raise Refused(f"the rule's tool {tool!r} is not a tool's name")
    if keys == {"tool"}:
        return tool
    folder = rule["folder"]
    if (
        not isinstance(folder, str)
        or not folder.startswith("/")
        or sign_in.PATTERN.search(folder)
        or os.path.normpath(folder) != (folder.rstrip("/") or "/")
    ):
        raise Refused(
            f"the rule's folder {folder!r} is not a plain absolute path, or holds a character "
            "a path rule reads as a pattern"
        )
    family = RULE_FAMILY.get(tool, tool)
    inner = folder.strip("/")
    return f"{family}(//{inner}/**)" if inner else f"{family}(//**)"


def _family(rule: dict[str, Any]) -> str:
    return "Bash" if "command" in rule else RULE_FAMILY.get(rule["tool"], rule["tool"])


def rules_meet(one: dict[str, Any], other: dict[str, Any]) -> bool:
    """Whether two of the request's rules reach a common call: they fall in one
    rule family, and one's folder or command lies within the other's. A rule of
    the whole tool reaches everything its family reaches."""
    if _family(one) != _family(other):
        return False
    if set(one) == {"tool"} or set(other) == {"tool"} or set(one) != set(other):
        return True
    if "command" in one:
        shorter, longer = sorted((one["command"], other["command"]), key=len)
        return longer[: len(shorter)] == shorter
    return sign_in.within(one["folder"], other["folder"]) or sign_in.within(
        other["folder"], one["folder"]
    )


def held_denies(rules: dict[str, Any]) -> list[str]:
    """The request's denies the run's settings hold as native rules (ADR-066
    point 5). A deny of a tool that is not among the run's tools, such as
    `Edit`, is held by the tool list and not written: a bare `Edit` rule would
    take `Write` away from the workspace. Any other deny that reaches a call an
    allow reaches, in the same rule family, refuses the run."""
    held = []
    for deny in rules["deny"]:
        if deny.get("tool", "Bash") not in RUN_TOOLS:
            continue
        for allow in rules["allow"]:
            if rules_meet(deny, allow):
                raise Refused(
                    f"the deny {render_rule(deny)} would take away the allow "
                    f"{render_rule(allow)} in the same rule family, so the run's rules cannot "
                    "be held as native rules (ADR-066 point 5)"
                )
        held.append(render_rule(deny))
    return held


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


def git_folders(git: str | None) -> list[str]:
    """The folder git lies in, as the runner found it to put it on the run's
    path, and its real folder (ADR-118 point 2); none where it found no git."""
    if git is None:
        return []
    return list(dict.fromkeys((os.path.dirname(git), os.path.dirname(os.path.realpath(git)))))


def read_lists(
    confined: dict[str, Any], git: str | None, link_folder: str | None = None
) -> dict[tuple[str, ...], list[str]]:
    """The run's lists of reads, by where its settings carry each (ADR-118).

    Two lift the harness's read block, each folder in each spelling (points 1 and 2):
    the clone alone for the file tools; and for the shell the clone, the run's `pkit`
    folder, the folders that `pkit` reads the backbone's code from, git's and, where
    the runner made one, *link_folder*, which holds its short link to the run's temp
    folder. Each comes from the request's folders, from where the runner found git or
    from the runner itself, never from the run's rules. The third denies the shell
    what the block leaves open (`_shared_folders.py`, point 6)."""
    clone = sign_in.spellings(confined["working_copy"])
    folders = [confined["pkit_folder"], *confined["backbone_folders"], *git_folders(git)]
    if link_folder is not None:
        folders.append(link_folder)
    shell = clone + [spelling for folder in folders for spelling in sign_in.spellings(folder)]
    try:
        denied = shared_folders.denied(confined["project_root"], sys.platform)
    except OSError as exc:
        raise Refused(
            f"the folders a confined run's shell is denied cannot be named: {exc} (ADR-118 point 6)"
        ) from None
    return {
        EXEMPT_PATHS: clone,
        SHELL_READS: list(dict.fromkeys(shell)),
        SHELL_DENIES: denied,
    }


def opens_persons_files(folder: str, home: str, checkout: str, *, home_too: bool) -> str | None:
    """What makes *folder* one whose reading opens the person's files, in any
    spelling of it, of the home folder or of the checkout, or None (ADR-118
    point 2): it is the file system's root, holds the person's home folder, or
    holds, is or lies in the person's checkout; with *home_too*, it also lies
    in the person's home folder."""
    for spelling in sign_in.spellings(folder):
        if spelling == os.path.sep:
            return "is the root of the file system"
        for place in sign_in.spellings(home):
            if sign_in.within(place, spelling):
                return f"holds the person's home folder {home}"
            if home_too and sign_in.within(spelling, place):
                return f"lies in the person's home folder {home}"
        for place in sign_in.spellings(checkout):
            if sign_in.within(place, spelling) or sign_in.within(spelling, place):
                return f"holds, is or lies in the person's checkout {checkout}"
    return None


def check_program_folders(confined: dict[str, Any], git: str | None, env: dict[str, str]) -> None:
    """Refuse the run where a folder of its own programs, the backbone's code or
    git's, would open the person's files to the shell (ADR-118 point 2): git's
    also where it lies in the person's home folder, among the person's own
    programs and files."""
    home = env.get("HOME") or os.path.expanduser("~")
    checkout = confined["project_root"]
    for folder in confined["backbone_folders"]:
        problem = opens_persons_files(folder, home, checkout, home_too=False)
        if problem is not None:
            raise Refused(
                f"the backbone's code lies in {folder}, which {problem}, so the run's shell "
                "could read the person's files there (ADR-118 point 2)"
            )
    for folder in git_folders(git):
        if sign_in.PATTERN.search(folder):
            raise Refused(f"git lies in {folder}, a path a listed path could read as a pattern")
        problem = opens_persons_files(folder, home, checkout, home_too=True)
        if problem is not None:
            raise Refused(
                f"git lies in {folder}, which {problem}, so the run's shell could read the "
                "person's files there (ADR-118 point 2)"
            )


def run_settings(
    confined: dict[str, Any],
    env: dict[str, str],
    version: tuple[int, int, int],
    lists: dict[tuple[str, ...], list[str]],
    means: sign_in.Means,
) -> dict[str, Any]:
    """The run's own settings (ADR-066 points 3 to 6 and 9): its allow list, its
    denies and those of each settings file it leaves out, less those the tool
    list holds, the fixed values, the *lists* of its reads (`read_lists`), each
    plugin built into the harness's *version* switched off, and the *means* that
    hide the harness's sign-in (ADR-120 point 2)."""
    settings: dict[str, Any] = {}
    for path, value in {**RUN_SETTINGS_FIXED, **lists}.items():
        place = settings
        for key in path[:-1]:
            place = place.setdefault(key, {})
        place[path[-1]] = list(value) if isinstance(value, list) else value
    rules = confined["rules"]
    copied = settings_denies(
        left_out_settings(env, Path(confined["working_copy"]), Path(confined["project_root"]))
    )
    denies = held_denies(rules) + [rule for rule in copied if not held_by_tools(rule)]
    denies += means.denies
    settings["permissions"]["allow"] = list(
        dict.fromkeys(render_rule(rule) for rule in rules["allow"])
    )
    settings["permissions"]["deny"] = list(dict.fromkeys(denies))
    settings["sandbox"]["excludedCommands"] = [
        render_command(prefix) for prefix in confined["excluded"]
    ]
    settings["enabledPlugins"] = {
        f"{name}@{BUILTIN_MARKETPLACE}": False for name in builtin_plugins(version)
    }
    if means.credentials is not None:
        settings["sandbox"]["credentials"] = {
            key: [dict(entry) for entry in entries] for key, entries in means.credentials.items()
        }
    return settings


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


def _schema_problems(value: Any, schema: Any, where: str) -> list[str]:
    if isinstance(schema, dict):
        if not isinstance(value, dict):
            return [f"{where or 'the settings'} is not an object"]
        inner = [(key, f"{where}.{key}" if where else key) for key in value]
        problems = [
            f"{name} is not a key the runner writes" for key, name in inner if key not in schema
        ]
        for key, name in inner:
            if key in schema:
                problems += _schema_problems(value[key], schema[key], name)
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


def settings_problems(
    settings: dict[str, Any],
    schema: dict[str, Any],
    expected: dict[tuple[str, ...], Any],
    denies: Iterable[str],
) -> list[str]:
    """What makes *settings* other than a run's own: a key or a value outside *schema*, the
    part of the harness's settings schema the run's form writes; a path whose value is not
    the one *expected* gives it; and each of *denies* the deny rules lack."""
    problems = _schema_problems(settings, schema, "")
    for path, value in expected.items():
        place: Any = settings
        for key in path:
            place = place.get(key) if isinstance(place, dict) else None
        if place != value:
            problems.append(f"{'.'.join(path)} is not {json.dumps(value)}")
    permissions = settings.get("permissions")
    held = permissions.get("deny") if isinstance(permissions, dict) else None
    held = held if isinstance(held, list) else []
    return problems + [f"permissions.deny lacks {deny}" for deny in denies if deny not in held]


def check_settings(
    settings: dict[str, Any], lists: dict[tuple[str, ...], list[str]], means: sign_in.Means
) -> None:
    """Refuse settings that fail the part of the harness's settings schema the
    runner writes, that miss a value a confined run always holds, whose lists of
    reads, those that lift the read block and the shell's denied ones, are other
    than *lists*, as `read_lists` names them (ADR-118), or that carry other than
    *means*: its credential setting exactly, and each of its denies (ADR-120
    point 2)."""
    expected = {**RUN_SETTINGS_FIXED, **lists, CREDENTIALS: means.credentials}
    problems = settings_problems(settings, SETTINGS_SCHEMA, expected, means.denies)
    if problems:
        raise Refused(
            "the run's settings fail the harness's settings schema, or the confined form: "
            + "; ".join(problems)
        )


# --- the harness, its version and its platform -------------------------------------------


def find_harness(env: dict[str, str]) -> str:
    """The harness on the runner's PATH, made absolute. A relative PATH entry
    gives a relative path, found from the runner's folder: keep that one, not
    one the run's folder holds."""
    harness = shutil.which(HARNESS, path=env.get("PATH"))
    if harness is None:
        raise Refused(f"the `{HARNESS}` command line is not on PATH")
    return os.path.abspath(harness)


def harness_version(
    harness: str, env: dict[str, str], cwd: str, timeout: float = VERSION_SECONDS
) -> tuple[int, int, int]:
    """The harness's version, as `claude --version` prints it."""
    try:
        done = subprocess.run(
            [harness, "--version"],
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=max(timeout, 1),
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise Refused(f"`{HARNESS} --version` could not be read: {exc}") from None
    version = _version_of(done.stdout.decode("utf-8", errors="replace"))
    if done.returncode != 0 or version is None:
        raise Refused(f"`{HARNESS} --version` printed no version (exit {done.returncode})")
    return version


def _version_of(text: str) -> tuple[int, int, int] | None:
    match = VERSION.search(text)
    if match is None:
        return None
    major, minor, patch = (int(part) for part in match.groups())
    return (major, minor, patch)


def check_tested_range() -> None:
    """Refuse every confined run while no harness version is tested."""
    if len(TESTED_RANGE) != 2 or None in (_version_of(bound) for bound in TESTED_RANGE):
        raise Refused(
            "no harness version lies in the range the confined form was tested on: the range "
            "is empty until the adapter's author runs the probe (probe-confined-run.py) on a "
            "harness and widens it (ADR-066 points 2 and 12)"
        )


def check_version(version: tuple[int, int, int]) -> None:
    """Refuse a harness whose version lies outside `TESTED_RANGE`."""
    check_tested_range()
    shown = ".".join(str(part) for part in version)
    low, high = (_version_of(bound) for bound in TESTED_RANGE)
    assert low is not None and high is not None
    if not low <= version <= high:
        raise Refused(
            f"the harness's version {shown} lies outside the range the confined form was "
            f"tested on, {TESTED_RANGE[0]} to {TESTED_RANGE[1]}. Only the adapter's author "
            "widens it, after the probe passes on a newer harness (ADR-066 points 2 and 12)"
        )


def builtin_plugins(version: tuple[int, int, int]) -> tuple[str, ...]:
    """The plugins built into the harness at *version*, as `BUILTIN_PLUGINS`
    declares them: those of the latest release at or below it, and none below
    the first."""
    reached = [
        (start, names)
        for release, names in BUILTIN_PLUGINS
        for start in [_version_of(release)]
        if start is not None and start <= version
    ]
    return max(reached)[1] if reached else ()


def sandbox_gap(platform: str, path: str) -> str | None:
    """Why the platform offers no sandbox the harness can use, or None."""
    if platform == "darwin":
        if os.access(MACOS_SANDBOX, os.X_OK):
            return None
        return f"macOS's sandbox, {MACOS_SANDBOX}, is not there"
    if platform.startswith("linux"):
        missing = [name for name in LINUX_SANDBOX if shutil.which(name, path=path) is None]
        if not missing:
            return None
        return f"the sandbox needs {' and '.join(missing)} on the run's PATH"
    return f"the platform {platform} offers no sandbox the harness can use"


def resolver_of(working_copy: Path) -> Path:
    """The deploy's resolver beside this runner, once this runner is the
    working copy's own: the backbone runs the clone's copy, so the resolution
    it applies is the pinned commit's (ADR-066 point 3)."""
    expected = _real(str(working_copy)).joinpath(*ADAPTER_PATH)
    if _real(str(ADAPTER_FOLDER)) != expected:
        raise Refused(
            f"this runner lies in {ADAPTER_FOLDER}, not in the working copy's adapter folder "
            f"{expected}, so the deploy's resolution it applies would not be the pinned "
            "commit's (ADR-066 point 3)"
        )
    return ADAPTER_FOLDER / RESOLVER


def find_git(env: dict[str, str]) -> str | None:
    """Git on the runner's PATH, made absolute, or None."""
    git = shutil.which("git", path=env.get("PATH"))
    return None if git is None else os.path.abspath(git)


def confined_environment(
    env: dict[str, str], confined: dict[str, Any], harness: str, git: str | None
) -> dict[str, str]:
    """The harness's environment in a confined run (ADR-066 point 4): only what
    the harness and the run's commands need. PATH puts the run's `pkit` first,
    then the folders of the harness and of *git*, where the runner found it,
    then the system's. The temp variables name the run's temp folder as
    *confined* does, and the marker is set. The offline marker the backbone set
    is kept. The harness's credential scrub is never set, even where *env* sets
    it: on the releases probed it forces the mode, and the adapter declares no
    release on which it changes nothing else the run rests on (ADR-105 point 1).
    The sign-in variables are kept, since the harness signs in through them, and
    the run's settings deny them to its commands (`sign_in_means`, ADR-120 point
    2)."""
    folders = [confined["pkit_folder"], os.path.dirname(harness)]
    if git is not None:
        folders.append(os.path.dirname(git))
    folders.extend(SYSTEM_PATH)
    kept = {
        key: value
        for key, value in env.items()
        if key in KEPT_VARIABLES
        or key in SIGN_IN_VARIABLES
        or key.startswith("LC_")
        or key == OFFLINE
    }
    return {
        **kept,
        "PATH": os.pathsep.join(dict.fromkeys(folders)),
        **dict.fromkeys(TEMP_VARIABLES, confined["temp"]),
        MARKER: "1",
    }


# --- the agent's definition ------------------------------------------------------------


def picked_source(
    resolver: Path, tree: Path, agent: str, env: dict[str, str], timeout: float = RESOLVE_SECONDS
) -> Path | None:
    """The file of the agent's definition in *tree*, as the agents area's picker
    answers it through the deploy's resolver (ADR-087 point 2); None where no
    place of the methodology ships the name. Refuses where the picker cannot tell
    which definition is the agent, where none of its definitions counts, where
    the one that is the agent is refused before its text is read, or where the
    resolver gives no answer the runner reads."""
    try:
        done = subprocess.run(
            [str(resolver), PICK_FLAG, agent],
            cwd=str(tree),
            env={key: value for key, value in env.items() if key not in RUN_VARIABLES},
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=max(timeout, 1),
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise Refused(f"the deploy's pick of the agent's definition could not run: {exc}") from None
    try:
        picked = json.loads(done.stdout.decode("utf-8", errors="replace"))
    except ValueError:
        picked = None
    if done.returncode != 0 or not isinstance(picked, dict):
        errors = done.stderr.decode("utf-8", errors="replace")
        first = next((line for line in errors.splitlines() if line.strip()), "")
        raise Refused(
            "the deploy's resolver gave no answer which definition of the agent is the agent: "
            + (first.strip() or f"it exited with {done.returncode}")
        )
    return pick_of(picked, agent)


def pick_of(picked: dict, agent: str) -> Path | None:
    """The file the resolver's pick names for *agent*, read by its keys (ADR-097 point
    3): None where it says no place ships the name. Refuses where it says why the name
    has no agent the runner may run, and where it does not say whether a place ships the
    name, or which file is the agent's: never a pick it did not make."""
    shipped = picked.get("shipped")
    if not isinstance(shipped, bool):
        raise Refused("the deploy's resolver did not say whether a place ships the agent")
    if not shipped:
        return None
    for key, says in (
        ("untold", "the runner cannot tell which definition of {agent} is the agent: {why}"),
        ("none", "{agent} has no agent: {why}"),
        ("refused", "the definition that is the agent {agent} is refused: {why}"),
    ):
        why = picked.get(key)
        if isinstance(why, str):
            raise Refused(says.format(agent=agent, why=why))
    source = picked.get("agent")
    if not isinstance(source, str) or not source:
        raise Refused("the deploy's resolver named no file of the agent's definition")
    return Path(source)


def _unreadable(field: str, why: str) -> Refused:
    return Refused(f"the agent's definition is not in the form the runner reads: {field} {why}")


def front_matter(text: str) -> dict[str, list[str]]:
    """Each top-level field of the front matter with its lines: first the text
    after its colon, then each line below it, as the resolver wrote them."""
    fields: dict[str, list[str]] = {}
    current: list[str] | None = None
    for line in text.split("\n"):
        if line.startswith("#"):
            continue
        if not line.strip() or line[0] in " \t" or line == "-" or line.startswith("- "):
            if current is None:
                if line.strip():
                    raise _unreadable("the front matter", f"opens with {line!r}")
                continue
            current.append(line)
            continue
        match = FIELD_LINE.fullmatch(line.rstrip())
        if match is None:
            raise _unreadable("the front matter", f"holds {line!r}")
        name = match.group(1)
        if name in fields:
            raise _unreadable(name, "is written twice")
        current = fields[name] = [match.group(2) or ""]
    return fields


def _fold(parts: list[str]) -> str:
    """Lines folded as YAML folds a flow scalar: one space between lines, and
    a line break for each empty line."""
    text = ""
    breaks = 0
    for part in parts:
        if part == "":
            breaks += 1
        elif not text:
            text, breaks = part, 0
        else:
            text += ("\n" * breaks or " ") + part
            breaks = 0
    return text


def _without_comment(text: str) -> str:
    return re.split(r"[ \t]#", text, maxsplit=1)[0].rstrip()


def _plain(head: str, rest: list[str], field: str) -> str:
    if head.startswith(PLAIN_REFUSED):
        raise _unreadable(field, "is not a plain value")
    parts = [_without_comment(head)]
    for line in rest:
        text = line.strip()
        if text.startswith("#"):
            raise _unreadable(field, "holds a comment line")
        parts.append(_without_comment(text))
    if any(": " in part or part.endswith(":") for part in parts):
        raise _unreadable(field, "holds a mapping")
    return _fold(parts)


def _unescape(text: str, field: str) -> str:
    def one(match: re.Match[str]) -> str:
        code = match.group(1)
        if code[0] in "xuU" and len(code) > 1:
            return chr(int(code[1:], 16))
        if code in ESCAPES:
            return ESCAPES[code]
        raise _unreadable(field, f"holds the escape \\{code}")

    return ESCAPE.sub(one, text)


def _quoted(head: str, rest: list[str], field: str) -> str:
    raw, quote = "\n".join([head, *rest]), head[0]
    index = 1
    while index < len(raw):
        if quote == '"' and raw[index] == "\\":
            index += 2
            continue
        if raw[index] == quote:
            if quote == "'" and raw[index + 1 : index + 2] == "'":
                index += 2
                continue
            break
        index += 1
    else:
        raise _unreadable(field, "has no closing quote")
    body, tail = raw[1:index], raw[index + 1 :].strip()
    if tail and not tail.startswith("#"):
        raise _unreadable(field, "goes on after its closing quote")
    lines = body.split("\n")
    if quote == '"' and any(line.rstrip().endswith("\\") for line in lines[:-1]):
        raise _unreadable(field, "holds an escaped line break")
    if len(lines) > 1:
        lines = [lines[0].rstrip(), *(line.strip() for line in lines[1:-1]), lines[-1].lstrip()]
    text = _fold(lines)
    return text.replace("''", "'") if quote == "'" else _unescape(text, field)


def _block(head: str, rest: list[str], field: str) -> str:
    match = BLOCK_HEADER.fullmatch(head)
    if match is None:
        raise _unreadable(field, "has a block header the runner does not read")
    style, chomp = match.groups()
    indent = next((len(line) - len(line.lstrip(" ")) for line in rest if line.strip()), None)
    if indent is None:
        return ""
    lines: list[str] = []
    for line in rest:
        if not line.strip():
            lines.append("")
        elif len(line) - len(line.lstrip(" ")) < indent:
            raise _unreadable(field, "is indented less than its first line")
        else:
            lines.append(line[indent:])
    while lines and lines[-1] == "":
        lines.pop()
    if style == ">":
        if any(line[:1] in (" ", "\t") for line in lines):
            raise _unreadable(field, "holds a line indented more than its first")
        text = _fold(lines)
    else:
        text = "\n".join(lines)
    return text if chomp == "-" else text + "\n"


def scalar(lines: list[str], field: str) -> str:
    """A field's value as text: plain, quoted, or a block."""
    head, rest = lines[0].strip(), lines[1:]
    if head[:1] in ("|", ">"):
        return _block(head, rest, field)
    if head[:1] in ('"', "'"):
        return _quoted(head, rest, field)
    return _plain(head, rest, field)


def load_module(path: Path, name: str) -> ModuleType:
    """The module at *path*, loaded from its file, writing no bytecode beside it.
    Raises `Refused`, naming the file, where it is absent or cannot load."""
    if not path.is_file():
        raise Refused(f"{path} is not there. Run `pkit sync`, which copies it with this runner")
    spec = importlib.util.spec_from_file_location(name, path)  # noqa: TID251  # the .pkit tree's modules are no installed package, so they load by path
    if spec is None or spec.loader is None:
        raise Refused(f"{path} cannot be loaded")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise Refused(f"{path} cannot be loaded: {exc}") from None
    finally:
        sys.dont_write_bytecode = previous
    return module


def tool_access(
    working_copy: Path, text: str, fields: dict[str, list[str]]
) -> tuple[str, list[str]] | None:
    """The tool access of the resolved definition *text*, as the working copy's
    reader answers it (ADR-086): Claude Code's key for its form, and its
    entries, each whole; None where it names neither form. Refuses where the
    working copy has no reader with the functions the runner calls, where the
    adapter's declaration of tool access cannot be read, where the reader
    refuses the definition, or where Claude Code cannot enforce or translate its
    access, by that declaration."""
    reader = load_module(working_copy.joinpath(*READER_PATH), "pkit_agents_tool_access")
    missing = [name for name in READER_FUNCTIONS if not callable(getattr(reader, name, None))]
    if missing:
        raise Refused(
            f"the working copy's reader of an agent's tool access has no {', '.join(missing)}. "
            "Run `pkit sync`, which copies it with this runner (ADR-086 point 5)"
        )
    try:
        declaration = reader.read_declaration(ADAPTER_FOLDER)
    except reader.BadDeclaration as exc:
        raise Refused(
            "the adapter's declaration of tool access cannot be read: "
            f"{exc}. Run `pkit sync`, which copies it with this runner"
        ) from None
    if declaration is None:
        raise Refused(
            "the adapter declares no tool access: "
            f"{reader.declaration_path(ADAPTER_FOLDER)} is not there. Run `pkit sync`, which "
            "copies it with this runner"
        )
    try:
        access = reader.tool_access(text)
    except reader.Refused as exc:
        raise Refused(f"the agent's tool access is refused: {exc}") from None
    problem = reader.harness_refusal(access, list(fields), declaration)
    if problem is not None:
        raise Refused(
            f"the agent's tool access is refused, since {declaration.harness} cannot enforce or "
            f"translate it: {problem}"
        )
    if access.form is None:
        return None
    return declaration.keys[access.form], [str(entry) for entry in access.entries]


def resolve_definition(
    resolver: Path,
    source: Path,
    agent: str,
    overlay: Path,
    cwd: Path,
    env: dict[str, str],
    timeout: float = RESOLVE_SECONDS,
) -> str:
    """The deploy's resolution of the agent's file, with the methodology's keys
    of tool access: its text. Refuses where the resolver fails, a definition
    refused for its tool access among them, or warns that it drops a value the
    run passes."""
    try:
        done = subprocess.run(
            [str(resolver), str(source), agent, str(overlay), METHODOLOGY_KEYS_FLAG],
            cwd=str(cwd),
            env={key: value for key, value in env.items() if key not in RUN_VARIABLES},
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=max(timeout, 1),
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise Refused(f"the deploy's resolution of the agent could not run: {exc}") from None
    errors = done.stderr.decode("utf-8", errors="replace")
    if done.returncode != 0:
        first = next((line for line in errors.splitlines() if line.strip()), "")
        raise Refused(
            "the deploy would not resolve the agent's definition: "
            + (first.strip() or f"its resolver exited with {done.returncode}")
        )
    for line in errors.splitlines():
        if not line.startswith(WARNING_PREFIX) or line.startswith(PASSING_WARNINGS):
            continue
        if DROPPED_POLICY.match(line):
            raise Refused(
                "the deploy would drop a value the run passes, and nobody watches the run to "
                f"read its warning: {line[len(WARNING_PREFIX) :]}"
            )
        raise Refused(
            "the deploy warns, and the runner cannot tell whether it drops a value the run "
            f"passes: {line[len(WARNING_PREFIX) :]}"
        )
    return done.stdout.decode("utf-8", errors="replace")


def checked_definition(
    working_copy: Path,
    agent: str,
    effort: str | None,
    resolver: Path,
    env: dict[str, str],
    timeout: float = RESOLVE_SECONDS,
) -> dict[str, Any]:
    """The agent's definition as a confined run passes it (ADR-066 point 3):
    the deploy's resolution of the file the agents area's picker names (ADR-087
    point 2), checked against the methodology's shape. It holds the description,
    the body as the prompt, the tool access in Claude Code's key (ADR-085 point
    1), the model and the effort, the caller's effort over the definition's. The
    other fields of the shape are read and never passed. The tool access is the
    reader's answer, refused where the reader or the adapter refuses it
    (ADR-086)."""
    source = picked_source(resolver, working_copy, agent, env, timeout)
    if source is None:
        raise Refused(
            f"the working copy holds no definition of {agent}: no place of the methodology "
            "ships the name, in .pkit/agents/project, an installed capability's agents folder "
            "or .pkit/agents/core"
        )
    return checked_source(working_copy, source, agent, effort, resolver, env, timeout)


def checked_source(
    working_copy: Path,
    source: Path,
    agent: str,
    effort: str | None,
    resolver: Path,
    env: dict[str, str],
    timeout: float = RESOLVE_SECONDS,
) -> dict[str, Any]:
    """The definition at *source*, the agent's, checked as `checked_definition`
    checks it."""
    if not _inside(source, working_copy):
        raise Refused(f"the agent's file {source} leads outside the working copy")
    overlay = working_copy / ".pkit" / "agents" / "project" / "overlay.yaml"
    if os.path.lexists(overlay) and not _inside(overlay, working_copy):
        raise Refused(f"the overlay {overlay} leads outside the working copy")
    text = resolve_definition(resolver, source, agent, overlay, working_copy, env, timeout)
    match = FRONT_MATTER.match(text)
    if match is None:
        raise Refused("the deploy's resolution of the agent gave no front matter")
    fields = front_matter(match.group(1))
    outside = sorted(set(fields) - DEFINITION_FIELDS)
    if outside:
        raise Refused(
            "the agent's definition carries fields outside the methodology's shape: "
            + ", ".join(outside)
            + ". A confined run refuses them rather than trim them (ADR-066 point 3)"
        )
    description = scalar(fields["description"], "description") if "description" in fields else ""
    if not description.strip():
        raise Refused("the agent's definition has no description")
    prompt = match.group(2)
    if not prompt.strip():
        raise Refused("the agent's definition has no instructions")
    definition: dict[str, Any] = {"description": description, "prompt": prompt}
    access = tool_access(working_copy, text, fields)
    if access is not None:
        key, entries = access
        definition[key] = entries
    model = scalar(fields["model"], "model").strip() if "model" in fields else ""
    if model:
        definition["model"] = model
    chosen = effort
    if chosen is None and "effort" in fields:
        chosen = scalar(fields["effort"], "effort").strip() or None
    if chosen is not None:
        if chosen not in EFFORT_LEVELS:
            raise Refused(f"the agent's effort {chosen!r} is not one of {', '.join(EFFORT_LEVELS)}")
        definition["effort"] = chosen
    return definition


# --- the command line --------------------------------------------------------------------


def command(
    harness: str,
    agent: str,
    effort: str | None,
    definition: dict[str, Any] | None = None,
    settings: Path | None = None,
) -> list[str]:
    """The unconfined form's command line: the closed set's flags, and nothing
    else. With *definition*, the agent's checked definition passed under *agent*,
    a name unique to the run (ADR-087 point 3). With *settings*, the file of the
    seat's rules for a run in a reviewer's clone, from that run's closed set
    (ADR-102 point 3)."""
    argv = [harness, "-p"]
    if definition is not None:
        argv += ["--agents", json.dumps({agent: definition})]
    argv += ["--agent", agent]
    if effort is not None:
        argv += ["--effort", effort]
    if settings is not None:
        argv += ["--settings", str(settings)]
    check_flags(argv, FLAGS if settings is None else REVIEWER_FLAGS)
    return argv


def agents_argument(run_name: str, definition: dict[str, Any]) -> str:
    """The value of `--agents`: the *definition* under the run's own name. Refuses one too
    long for one argument (ADR-123 point 5)."""
    agents = carried_rules.argument({run_name: definition})
    problem = carried_rules.argument_problem(agents)
    if problem is not None:
        raise Refused(problem)
    return agents


def confined_command(
    harness: str,
    run_name: str,
    agents: str,
    settings: dict[str, Any],
    effort: str | None,
) -> list[str]:
    """The confined form's command line: the closed set's flags, each with
    the value it always takes, and nothing else. *agents* is `agents_argument`'s for
    *run_name*."""
    argv = [
        harness,
        "-p",
        "--setting-sources",
        CONFINED_VALUES["--setting-sources"],
        "--settings",
        json.dumps(settings),
        "--agents",
        agents,
        "--agent",
        run_name,
        "--permission-mode",
        RUN_MODE,
        "--permission-prompts",
        CONFINED_VALUES["--permission-prompts"],
        "--tools",
        CONFINED_VALUES["--tools"],
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--no-session-persistence",
        "--output-format",
        CONFINED_VALUES["--output-format"],
        "--verbose",
        "--include-hook-events",
    ]
    if effort is not None:
        argv += ["--effort", effort]
    check_flags(argv, CONFINED_FLAGS, CONFINED_VALUES)
    return argv


def check_flags(
    argv: list[str],
    flags: dict[str, bool] | None = None,
    values: dict[str, str] | None = None,
) -> None:
    """Raise `Refused` when the command line passes a flag outside the closed
    set, a flag twice, a flag's value that reads as a flag, or a value other
    than the one the form always passes."""
    flags = FLAGS if flags is None else flags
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


def harness_environment(env: dict[str, str]) -> dict[str, str]:
    """The unconfined form's environment: the runner's, less the backbone's
    variables for its run, with the marker set."""
    kept = {key: value for key, value in env.items() if key not in RUN_VARIABLES}
    return {**kept, MARKER: "1"}


# --- the end of a run ---------------------------------------------------------------------


def process_table() -> dict[int, tuple[int, int]]:
    """Each process's parent and process group, as the system's `ps` lists
    them, by pid. Empty when no such `ps` can be read: the harness's own group
    is then all the runner ends."""
    ps = next((path for path in PS_CANDIDATES if os.access(path, os.X_OK)), None)
    if ps is None:
        return {}
    try:
        listed = subprocess.run(
            [ps, "-A", "-o", "pid=,ppid=,pgid="],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    table: dict[int, tuple[int, int]] = {}
    for line in listed.stdout.decode("ascii", errors="replace").splitlines():
        fields = line.split()
        if len(fields) != 3:
            continue
        try:
            pid, ppid, pgid = (int(field) for field in fields)
        except ValueError:
            continue
        table[pid] = (ppid, pgid)
    return table


def descendants(root: int, table: dict[int, tuple[int, int]]) -> set[int]:
    """Every process the table shows descended from `root`."""
    children: dict[int, list[int]] = {}
    for pid, (ppid, _pgid) in table.items():
        children.setdefault(ppid, []).append(pid)
    found: set[int] = set()
    waiting = [root]
    while waiting:
        for child in children.get(waiting.pop(), ()):
            if child != root and child not in found:
                found.add(child)
                waiting.append(child)
    return found


def _signal_group(pgid: int, signum: int) -> None:
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(pgid, signum)


def end_harness(process: subprocess.Popen[bytes]) -> None:
    """End the harness and every process still descended from it.

    The harness leads a process group of its own, but Claude Code starts each
    shell command in a session of its own, so a kill of that one group would
    leave the commands running. The runner stops the harness's group first, so
    the harness starts nothing more. It then walks the process table for the
    harness's descendants and stops each one's group, until a walk finds no
    group it has not stopped, and then kills every group it stopped. A process
    that left the tree before the limit, as one that daemonises leaves it, is
    not found. Never the runner's own group, nor a group of 0 or 1."""
    own = os.getpgrp()
    stopped: list[int] = []

    def stop_group(pgid: int) -> bool:
        if pgid <= 1 or pgid == own or pgid in stopped:
            return False
        stopped.append(pgid)
        _signal_group(pgid, signal.SIGSTOP)
        return True

    stop_group(process.pid)
    for _ in range(END_ROUNDS):
        table = process_table()
        new = False
        for pid in sorted(descendants(process.pid, table)):
            new = stop_group(table[pid][1]) or new
        if not new:
            break
    for pgid in stopped:
        _signal_group(pgid, signal.SIGKILL)


# --- the unconfined form -------------------------------------------------------------------


def agent_file(agent: str, folder: Path, env: dict[str, str]) -> Path | None:
    """Where Claude Code finds the agent's definition: `.claude/agents/<agent>.md`
    in the folder or a folder above it, else in the person's own agents folder
    (`$CLAUDE_CONFIG_DIR/agents`, else `~/.claude/agents`). None when neither has
    it."""
    name = f"{agent}.md"
    for place in (folder, *folder.parents):
        candidate = place / ".claude" / "agents" / name
        if candidate.is_file():
            return candidate
    config = env.get("CLAUDE_CONFIG_DIR") or str(Path.home() / ".claude")
    candidate = Path(config) / "agents" / name
    return candidate if candidate.is_file() else None


def unconfined_command(
    harness: str,
    agent: str,
    folder: Path,
    effort: str | None,
    env: dict[str, str],
    deadline: float,
    settings: Path | None = None,
) -> list[str]:
    """The unconfined form's command line for *agent* (ADR-087 point 3), with the
    file of the seat's rules where *settings* names one (`command`).

    For a name some place of the methodology ships, the definition the agents
    area's picker names in the project's tree this runner lies in, checked as a
    confined run checks it, under a name unique to the run. For a name no place
    ships, the agent by name, which the harness loads where it finds it; refused
    where it finds none. In a reviewer's clone, the runner lies in the clone, so
    a name no place ships is refused where the clone's commit deploys no copy of
    it and the person's own agents folder holds none (ADR-102 point 2).
    """
    tree = ADAPTER_FOLDER.parents[2]
    resolver = ADAPTER_FOLDER / RESOLVER
    source = picked_source(
        resolver, tree, agent, env, min(RESOLVE_SECONDS, deadline - time.monotonic())
    )
    if source is None:
        if agent_file(agent, folder, env) is None:
            raise Refused(
                f"the agent {agent} is not deployed: no .claude/agents/{agent}.md in {folder} "
                "or a folder above it, nor in the person's own agents folder"
            )
        return command(harness, agent, effort, settings=settings)
    definition = checked_source(
        tree,
        source,
        agent,
        effort,
        resolver,
        env,
        min(RESOLVE_SECONDS, deadline - time.monotonic()),
    )
    return command(harness, RUN_AGENT_PREFIX + secrets.token_hex(8), effort, definition, settings)


def carry_local_settings(checkout: Path, folder: Path) -> None:
    """Copy the person's local settings from `checkout` into the run's
    `folder`, where the checkout has them and the folder is another (ADR-066
    point 10). Raises `Refused` where a link lies on the way, or the copy
    fails.

    The file holds the person's settings for that machine (ADR-029 point 1):
    the seal of the retry outside the sandbox (ADR-028), their own denies of
    credential reads, and on macOS the exclusion of `pkit` and `uv` from the
    sandbox (ADR-027 condition 4). A file the folder holds at that path stays
    as the folder has it: in a clone at a commit, it is the project's. A link
    on the way refuses the run, so the copy writes nothing outside the
    folder. The file stays in the folder after the run, which its caller
    owns."""
    source = checkout.joinpath(*LOCAL_SETTINGS)
    if _real(str(checkout)) == _real(str(folder)) or not source.is_file():
        return
    parent = folder / LOCAL_SETTINGS[0]
    target = parent / LOCAL_SETTINGS[1]
    shown = "/".join(LOCAL_SETTINGS)
    if parent.is_symlink() or target.is_symlink():
        raise Refused(f"the run's folder holds a symbolic link on the way to `{shown}`")
    if os.path.lexists(target):
        return
    try:
        held = source.read_bytes()
        parent.mkdir(mode=0o700, exist_ok=True)
        with os.fdopen(os.open(target, NEW_FILE_FLAGS, 0o600), "wb") as written:
            written.write(held)
    except OSError as exc:
        raise Refused(
            f"the local settings, `{shown}`, cannot be copied into the run's folder: "
            f"{exc.strerror or exc}"
        ) from None


def seat_settings(seat_clone: Path) -> dict[str, Any]:
    """The settings a run in a reviewer's clone is passed (ADR-102 point 3): the
    allow, ask and deny rules of the seat's clone's settings file, and nothing else
    of it, no mode, sandbox setting, added folder, hook or server. A list the file
    does not hold, or a file it does not have, gives none.

    The file is read only as a regular file, through no link at it or at its
    folder, never waited on as a pipe, and up to `SEAT_SETTINGS_LIMIT` bytes.
    Raises `Refused` where it cannot be read so, is no JSON object, or holds a list
    of rules that is not a list of strings, rather than run the reviewer without
    the seat's rules.

    No snapshot of a realized model binds the seat's clone while realizing keeps
    none (ADR-095 point 3), so the runner names no bound, and registers no hook of
    its own: the clone's own settings register the hook, as the seat's do, and
    the reviewer is held as it would be in the seat's clone."""
    shown = "/".join(PROJECT_SETTINGS)
    parent = seat_clone / PROJECT_SETTINGS[0]
    if parent.is_symlink():
        raise Refused(f"the seat's clone holds a symbolic link on the way to `{shown}`")
    try:
        handle = os.open(parent / PROJECT_SETTINGS[1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return {"permissions": {side: [] for side in SEAT_RULES}}
    except OSError as exc:
        raise Refused(
            f"the seat's settings, `{shown}`, cannot be read: {exc.strerror or exc}"
        ) from None
    try:
        if not stat.S_ISREG(os.fstat(handle).st_mode):
            raise Refused(f"the seat's settings, `{shown}`, are not a regular file")
        raw = os.read(handle, SEAT_SETTINGS_LIMIT + 1)
    except OSError as exc:
        raise Refused(
            f"the seat's settings, `{shown}`, cannot be read: {exc.strerror or exc}"
        ) from None
    finally:
        os.close(handle)
    if len(raw) > SEAT_SETTINGS_LIMIT:
        raise Refused(f"the seat's settings, `{shown}`, pass {SEAT_SETTINGS_LIMIT} bytes")
    try:
        settings = json.loads(raw.decode("utf-8"))
    except ValueError:
        raise Refused(f"the seat's settings, `{shown}`, are not a JSON document") from None
    permissions = settings.get("permissions", {}) if isinstance(settings, dict) else None
    if not isinstance(permissions, dict):
        raise Refused(f"the seat's settings, `{shown}`, hold no object of permissions")
    rules: dict[str, list[str]] = {}
    for side in SEAT_RULES:
        listed = permissions.get(side, [])
        if not isinstance(listed, list) or not all(isinstance(rule, str) for rule in listed):
            raise Refused(f"the seat's {side} rules, in `{shown}`, are not a list of strings")
        rules[side] = list(listed)
    return {"permissions": rules}


def write_seat_settings(settings: dict[str, Any], folder: Path) -> Path:
    """Write the run's *settings* as a new file in its settings *folder*, through no
    link, and return the file. Raises `Refused` where it cannot be written so."""
    target = folder / SEAT_SETTINGS_FILE
    try:
        with os.fdopen(os.open(target, NEW_FILE_FLAGS, 0o600), "w", encoding="utf-8") as written:
            json.dump(settings, written)
    except OSError as exc:
        raise Refused(f"the run's settings cannot be written: {exc.strerror or exc}") from None
    return target


def run_unconfined(request: dict[str, Any], env: dict[str, str]) -> dict[str, Any]:
    """Run an unconfined request, and answer how it ended. The limit counts from
    here, so the pick and the check of the definition count against it. The
    person's local settings are carried in last before the harness starts, so
    a run refused before then writes nothing in its folder. A run in a
    reviewer's clone is passed the seat's rules (`seat_settings`), read before
    the pick and written in its settings folder after it."""
    deadline = time.monotonic() + request["limit_seconds"]
    harness = find_harness(env)
    folder = Path(request["folder"])
    permissions = request.get("seat_permissions")
    settings = None if permissions is None else seat_settings(Path(permissions["seat_clone"]))
    settings_file = (
        None if permissions is None else Path(permissions["settings_folder"]) / SEAT_SETTINGS_FILE
    )
    argv = unconfined_command(
        harness, request["agent"], folder, request.get("effort"), env, deadline, settings_file
    )
    if settings is not None and permissions is not None:
        write_seat_settings(settings, Path(permissions["settings_folder"]))
    if "local_settings_from" in request:
        carry_local_settings(Path(request["local_settings_from"]), folder)
    try:
        process = subprocess.Popen(
            argv,
            cwd=str(folder),
            env=harness_environment(env),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
    except OSError as exc:
        return answer(NOT_STARTED, reason=f"`{HARNESS}` could not be started: {exc}")
    _harness.append(process)
    limit = request["limit_seconds"]
    try:
        raw_out, raw_err = process.communicate(
            request["brief"].encode("utf-8", errors="replace"),
            timeout=max(deadline - time.monotonic(), 0.001),
        )
    except subprocess.TimeoutExpired:
        end_harness(process)
        process.wait()
        for stream in (process.stdout, process.stderr):
            if stream is not None:
                stream.close()
        return answer(
            TIMED_OUT,
            reason=(
                f"the agent did not finish within {limit} s, so the harness was ended "
                "with every process still descended from it"
            ),
        )
    return answer(
        FINISHED,
        exit_code=process.returncode,
        output=raw_out.decode("utf-8", errors="replace"),
        diagnostics=raw_err.decode("utf-8", errors="replace"),
    )


# --- the confined form ---------------------------------------------------------------------


def start_report_mismatch(
    report: dict[str, Any], allowed: Callable[[str], bool] = RUN_TOOLS.__contains__
) -> str | None:
    """Where the harness's start report does not match the run's settings
    (ADR-066 point 9): its mode, a tool the run is not *allowed*, any MCP server or
    plugin. None when it matches."""
    mode = report.get("permissionMode")
    if mode != RUN_MODE:
        return f"the harness started in the mode {mode!r}, not {RUN_MODE}"
    tools = report.get("tools")
    if not isinstance(tools, list):
        return "the start report names no tools"
    extra = sorted(str(tool) for tool in tools if not allowed(str(tool)))
    if extra:
        return "the harness offers tools outside the run's: " + ", ".join(extra)
    for key, what in (
        ("mcp_servers", "MCP servers"),
        ("mcp_server_errors", "MCP servers"),
        ("plugins", "plugins"),
        ("plugin_errors", "plugins"),
    ):
        listed = report.get(key, [] if key.endswith("errors") else None)
        if not isinstance(listed, list):
            return f"the start report does not list the harness's {what}"
        if listed:
            return f"the harness loaded {what}: {json.dumps(listed)}"
    return None


class Stream:
    """What the runner reads of a run's stream (ADR-066 point 9): the start report,
    the result, and what ends the run at once. A working run, which runs its
    own hook and its definition's tools, names what it *allowed*, the events of the
    *hooks* it registers, and what each line is given to (*keep*)."""

    def __init__(
        self,
        allowed: Callable[[str], bool] = RUN_TOOLS.__contains__,
        hooks: tuple[str, ...] = (),
        keep: Callable[[bytes], None] | None = None,
    ) -> None:
        self.allowed = allowed
        self.hooks = hooks
        self.keep = keep
        self.report: dict[str, Any] | None = None
        self.result: dict[str, Any] | None = None

    def take(self, line: bytes) -> str | None:
        """Read one line; the mismatch that ends the run, or None."""
        if self.keep is not None:
            self.keep(line)
        try:
            event = json.loads(line.decode("utf-8", errors="replace"))
        except ValueError:
            return None
        if not isinstance(event, dict):
            return None
        kind, subtype = event.get("type"), event.get("subtype")
        if kind == "system" and isinstance(subtype, str) and subtype.startswith("hook_"):
            if event.get("hook_event") in self.hooks:
                return None
            return (
                f"the harness ran a hook ({event.get('hook_event')!r}, "
                f"{event.get('hook_name')!r}), and the run registers none such"
            )
        if self.report is None:
            if kind == "system" and subtype == "init":
                self.report = event
                return start_report_mismatch(event, self.allowed)
            if kind != "system":
                return f"the harness reported {kind!r} before its start report"
            return None
        if kind == "result":
            self.result = event
        return None

    def output(self) -> str:
        """The agent's final message: the result's text, never a tool's."""
        text = (self.result or {}).get("result")
        return text if isinstance(text, str) else ""

    def refused_calls(self) -> list[dict[str, str]]:
        """The calls the harness refused, as it reports them."""
        denials = (self.result or {}).get("permission_denials")
        if not isinstance(denials, list):
            return []
        calls = []
        for denial in denials:
            if not isinstance(denial, dict):
                continue
            given = denial.get("tool_input")
            calls.append(
                {
                    "tool": str(denial.get("tool_name", "")),
                    "input": given if isinstance(given, str) else json.dumps(given),
                }
            )
        return calls


def _feed(stream: Any, data: bytes) -> None:
    with contextlib.suppress(OSError, ValueError):
        stream.write(data)
    with contextlib.suppress(OSError, ValueError):
        stream.close()


def _read_lines(stream: Any, lines: queue.Queue[bytes | None]) -> None:
    with contextlib.suppress(OSError, ValueError):
        for line in iter(stream.readline, b""):
            lines.put(line)
    lines.put(None)


def _collect(stream: Any, chunks: list[bytes]) -> None:
    with contextlib.suppress(OSError, ValueError):
        for chunk in iter(lambda: stream.read(65536), b""):
            chunks.append(chunk)


def start_held(
    argv: list[str], gate: process_gate.Gate, what: str, **how: Any
) -> subprocess.Popen[bytes]:
    """Start *argv* in a session of its own, known to `stop` from its first moment, and let
    it run once *gate* lets *what* go. Raises `OSError`, and `process_gate.CallerGone`
    where nobody names it, the process then ended."""
    with gate.held(argv) as held:
        process = subprocess.Popen(
            held.argv, start_new_session=True, pass_fds=held.descriptors, **how
        )
        _harness.append(process)
        try:
            held.let_go(what, process.pid)
        except process_gate.CallerGone:
            end_harness(process)
            process.wait()
            raise
    return process


def watch(
    argv: list[str],
    cwd: str,
    env: dict[str, str],
    brief: str,
    deadline: float,
    limit: int,
    *,
    stream: Stream | None = None,
    idle: float | None = None,
    gate: process_gate.Gate = process_gate.OPEN,
) -> dict[str, Any]:
    """Start the harness, read its stream, and answer how the run ended. A working run
    passes the *stream* its events are read by, the seconds it may send none (*idle*), and
    the *gate* that holds the harness until the run's caller named it."""
    try:
        process = start_held(
            argv,
            gate,
            "harness",
            cwd=cwd,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except OSError as exc:
        return answer(NOT_STARTED, reason=f"`{HARNESS}` could not be started: {exc}", confined=True)
    except process_gate.CallerGone as gone:
        return answer(NOT_STARTED, reason=f"the harness was not let go: {gone}", confined=True)
    lines: queue.Queue[bytes | None] = queue.Queue()
    errors: list[bytes] = []
    reader = threading.Thread(target=_read_lines, args=(process.stdout, lines), daemon=True)
    threads = [
        threading.Thread(
            target=_feed, args=(process.stdin, brief.encode("utf-8", errors="replace")), daemon=True
        ),
        reader,
        threading.Thread(target=_collect, args=(process.stderr, errors), daemon=True),
    ]
    for thread in threads:
        thread.start()
    stream = Stream() if stream is None else stream
    mismatch: str | None = None
    timed_out = False
    silent = False
    last = time.monotonic()
    while mismatch is None:
        remaining = deadline - time.monotonic()
        silent = idle is not None and time.monotonic() - last > idle
        if remaining <= 0 or silent:
            timed_out = True
            break
        try:
            line = lines.get(timeout=min(remaining, POLL_SECONDS))
        except queue.Empty:
            if process.poll() is None:
                continue
            # The harness has exited: read the stream's last lines, and stop
            # waiting for a pipe that a stray process may hold open.
            reader.join(timeout=STREAM_GRACE_SECONDS)
            while mismatch is None:
                try:
                    line = lines.get_nowait()
                except queue.Empty:
                    break
                if line is None:
                    break
                mismatch = stream.take(line)
            break
        if line is None:
            break
        last = time.monotonic()
        mismatch = stream.take(line)
    if mismatch is None and not timed_out:
        try:
            process.wait(timeout=max(deadline - time.monotonic(), 0.1))
        except subprocess.TimeoutExpired:
            timed_out = True
    if mismatch is not None or timed_out:
        end_harness(process)
    process.wait()
    for thread in threads:
        thread.join(timeout=STREAM_GRACE_SECONDS)
    diagnostics = b"".join(errors).decode("utf-8", errors="replace")
    past = f"the agent did not finish within {limit} s"
    if silent:
        past = f"the harness reported no event for {idle:g} s"
    if mismatch is not None:
        return answer(
            REFUSED,
            reason=f"the run was ended at once: {mismatch} (ADR-066 point 9)",
            diagnostics=diagnostics,
            confined=True,
            start_report=stream.report,
        )
    if timed_out:
        return answer(
            TIMED_OUT,
            reason=(f"{past}, so the harness was ended with every process still descended from it"),
            diagnostics=diagnostics,
            confined=True,
            start_report=stream.report,
        )
    if stream.report is None:
        return answer(
            REFUSED,
            reason=(
                "the harness gave no start report, so nothing shows the run was confined "
                f"(ADR-066 point 9); it exited with {process.returncode}"
            ),
            diagnostics=diagnostics,
            confined=True,
        )
    return answer(
        FINISHED,
        exit_code=process.returncode,
        output=stream.output(),
        diagnostics=diagnostics,
        confined=True,
        refused_calls=stream.refused_calls(),
        start_report=stream.report,
    )


def sign_in_means(env: dict[str, str]) -> sign_in.Means:
    """The means a confined run's settings carry to hide the harness's sign-in, read
    from the runner's environment *env* on this platform (ADR-120 point 2)."""
    return sign_in.means(env, sys.platform)


def check_sign_in(
    env: dict[str, str], lists: dict[tuple[str, ...], list[str]], version: tuple[int, int, int]
) -> None:
    """Refuse a confined run a route to the harness's sign-in stays open in, as the
    sign-in module reads it (ADR-120 point 3)."""
    release = ".".join(str(part) for part in version)
    problem = sign_in.confined_refusal(env, sys.platform, lists[SHELL_READS], release)
    if problem is not None:
        raise Refused(problem)


def short_temp(temp: str) -> str:
    """The link the harness is given the run's temp folder *temp* by (`_temp_link.py`).
    Refuses the run where none can be made, since the harness would then place the
    shell's temp files outside the workspace."""
    try:
        return temp_link.make(temp)
    except OSError as exc:
        raise Refused(
            f"the short link to the run's temp folder cannot be made in {temp_link.PARENT}: "
            f"{exc.strerror or exc}. Without it the shell's temp folder would lie outside the "
            "workspace (ADR-066 point 6)"
        ) from None


def watch_with_temp_link(
    command_with: Callable[[str], list[str]],
    cwd: str,
    env: dict[str, str],
    temp: str,
    brief: str,
    deadline: float,
    limit: int,
    **how: Any,
) -> dict[str, Any]:
    """Start the harness with the run's temp folder *temp* given by a short link
    (`short_temp`) in both temp variables, read its stream (`watch`), and answer how the
    run ended. The harness's command line is what *command_with* gives for the folder
    that holds the link. The link is removed once the run ends, an error, a refusal of
    *command_with*'s or an interrupt included, and by `stop` where the runner is asked to
    stop. *env* is left as it was, and *how* goes to `watch`.

    A confined run and a working run each start the harness this way, once every other
    check before the start has passed: the working run's shell, too, writes its temp
    files in a folder of the clone (ADR-073 point 1). Only a confined run's command line
    names the link's folder, among the shell's allowed reads (ADR-118 point 2)."""
    try:
        link = short_temp(temp)
        argv = command_with(os.path.dirname(link))
        linked = {**env, **dict.fromkeys(TEMP_VARIABLES, link)}
        return watch(argv, cwd, linked, brief, deadline, limit, **how)
    finally:
        temp_link.remove_all()


def run_confined(request: dict[str, Any], env: dict[str, str]) -> dict[str, Any]:
    """Run a confined request (ADR-066 points 2 to 6 and 9), and answer how it
    ended. The limit counts from here, so the checks before the start count
    against it."""
    deadline = time.monotonic() + request["limit_seconds"]
    confined = request["confined"]
    working_copy = Path(confined["working_copy"])
    workspace = confined["workspace"]
    harness = find_harness(env)
    git = find_git(env)
    run_env = confined_environment(env, confined, harness, git)
    gap = sandbox_gap(sys.platform, run_env["PATH"])
    if gap is not None:
        raise Refused(f"the harness cannot sandbox the run: {gap} (ADR-066 point 6)")
    check_tested_range()
    version = harness_version(
        harness, run_env, workspace, min(VERSION_SECONDS, deadline - time.monotonic())
    )
    check_version(version)
    check_sign_in(env, read_lists(confined, git), version)
    resolver = resolver_of(working_copy)
    effort = request.get("effort")
    definition = checked_definition(
        working_copy,
        request["agent"],
        effort,
        resolver,
        env,
        min(RESOLVE_SECONDS, deadline - time.monotonic()),
    )
    check_program_folders(confined, git, env)
    means = sign_in_means(env)
    run_name = RUN_AGENT_PREFIX + secrets.token_hex(8)
    carried = carried_rules.added_to(definition, request[carried_rules.KEY])
    agents = agents_argument(run_name, carried)

    def command_with(link_folder: str) -> list[str]:
        lists = read_lists(confined, git, link_folder)
        settings = run_settings(confined, env, version, lists, means)
        check_settings(settings, lists, means)
        return confined_command(harness, run_name, agents, settings, effort)

    return watch_with_temp_link(
        command_with,
        workspace,
        run_env,
        confined["temp"],
        request["brief"],
        deadline,
        request["limit_seconds"],
    )


def run(request: dict[str, Any], env: dict[str, str]) -> dict[str, Any]:
    """Run the request in its form, and answer how it ended."""
    if working_run.KEY in request:
        return working_run.run(sys.modules[__name__], request, env)
    if "confined" in request:
        return run_confined(request, env)
    return run_unconfined(request, env)


def end_started() -> None:
    """End each harness started here that has not been seen to exit (`end_harness`).
    The id of one that has may name another process by now."""
    for process in _harness:
        if process.returncode is None:
            end_harness(process)


def stop(signum: int, _frame: object) -> None:
    """Asked to stop: end the harness first, remove the link to its temp folder,
    then exit with no answer."""
    end_started()
    temp_link.remove_all()
    os._exit(128 + signum)


def main() -> int:
    for signum in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(signum, stop)
    env = dict(os.environ)
    text = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    confined = carries_confined(text)
    try:
        check_marker(env)
        request = working_run.read(text) or read_request(text)
        result = run(request, env)
    except working_run.Refused as refused:
        result = working_run.refused(refused.causes)
    except Refused as refused:
        result = answer(REFUSED, reason=str(refused), confined=confined)
    sys.stdout.write(json.dumps(result) + "\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
