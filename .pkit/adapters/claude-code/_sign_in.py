"""The harness's sign-in: the routes a run's programs could reach it by, the means that
close each, and the one declaration of where the probe confirmed a means (ADR-120).

The runner, `run-agent.py`, imports this module by its name, from its own folder. Of a
confined run, before the harness starts, it asks:

- **the means** the run's settings carry (`means`): the credential setting's deny of
  every sign-in variable on the list and of each sign-in file and folder that exists,
  in each spelling, and a native `Read` deny of each such file and folder and of the
  folder the platform shows its processes in (ADR-120 point 2);
- **the routes** the run's sign-in opens (`confined_routes`), each with the means that
  closes it, and what no deny can close, such as a sign-in file in a folder the run's
  shell reads (ADR-120 point 3, "Read before the start");
- **the refusal** (`confined_refusal`): each open route that no confirmation in
  `DECLARATION` names for the run's release, platform and kind, and for a run as root,
  root; and every run as root where no confirmation there was made as root;
- **the credential setting's shape** (`CREDENTIALS_SCHEMA`, `denied_problems`), which the
  runner's check of the run's settings holds it to.

A route a confined run's reads close is not open: a sign-in file under the home folder,
by its path and by its real path, and outside the folders the run's shell reads, which
the shell and the file tools never read (ADR-118 point 2). The probe of a confined run
confirms those reads on each release of the tested range (ADR-066 point 12), which the
runner checks first, so that means needs no confirmation here.

It imports the standard library, Python 3.9's, as the runner, and beside it
`_sign_in_links.py`, which finds the links that lead out of a sign-in folder.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, NamedTuple

from _sign_in_links import links_out_of

#: The kinds of run a confirmation names (ADR-120 point 3).
CONFINED = "confined"
WORKING = "working"
KINDS = (CONFINED, WORKING)

#: The platforms the adapter declares means for, as a confirmation names them.
PLATFORMS = ("darwin", "linux")

#: The harness's sign-in variables, as its documentation names them: its own, then
#: those of Amazon Bedrock, Google Vertex AI and Microsoft Foundry. The runner passes
#: them to a run, and the credential setting denies each, set or not, so one that
#: enters after the start is denied too (ADR-120 point 2).
SIGN_IN_VARIABLES = (
    "ANTHROPIC_API_KEY",
    "ANTHROPIC_AUTH_TOKEN",
    "CLAUDE_CODE_OAUTH_TOKEN",
    "CLAUDE_CODE_USE_BEDROCK",
    "AWS_REGION",
    "AWS_PROFILE",
    "AWS_ACCESS_KEY_ID",
    "AWS_SECRET_ACCESS_KEY",
    "AWS_SESSION_TOKEN",
    "AWS_BEARER_TOKEN_BEDROCK",
    "CLAUDE_CODE_USE_VERTEX",
    "CLOUD_ML_REGION",
    "ANTHROPIC_VERTEX_PROJECT_ID",
    "GOOGLE_APPLICATION_CREDENTIALS",
    "CLAUDE_CODE_USE_FOUNDRY",
    "ANTHROPIC_FOUNDRY_API_KEY",
    "ANTHROPIC_FOUNDRY_RESOURCE",
)

#: The sign-in variables that name a file by its path, which the runner denies too.
PATH_VARIABLES = ("GOOGLE_APPLICATION_CREDENTIALS",)

#: The proxy variables the runner passes to a run. A username or a password in a
#: proxy's address is a sign-in too (ADR-120 point 1).
PROXY_VARIABLES = ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy")

#: The files the harness keeps its sign-in in, in its configuration folder: on Linux
#: its credentials file. On macOS it keeps the sign-in in the system's credential store,
#: and a credentials file there, where one exists, is denied all the same.
HARNESS_FILES = (".credentials.json",)

#: The platforms on which the harness keeps its sign-in in the system's credential
#: store, where a command could ask the system's own tool for it.
STORE_PLATFORMS = ("darwin",)

#: The default folders, under the home, of the cloud tools whose sign-in the harness
#: takes: Amazon's, Google Cloud's and Azure's command lines. The same on each platform.
CLOUD_FOLDERS = (".aws", ".config/gcloud", ".azure")

#: The usual copies of a sign-in variable's value (ADR-120 point 1), on each platform:
#: the shells' startup and history files under the home, and the harness's history of
#: what was typed into its sessions, in its configuration folder. Its folder of session
#: transcripts is not among them, since the run's agent reads back the output the harness
#: saves there: it has routes and means of its own, in `_sign_in_transcripts.py` (ADR-120
#: points 1 and 2). Only a working run reads them, so the working form denies
#: them (`_sign_in_working.py`).
USUAL_COPIES = (
    ".zshrc",
    ".zprofile",
    ".zshenv",
    ".zsh_history",
    ".bashrc",
    ".bash_profile",
    ".bash_history",
    ".profile",
)
HARNESS_COPIES = ("history.jsonl",)

#: The folder the platform shows its processes in, where it has one.
PROCESS_FOLDERS = {"linux": "/proc", "darwin": None}

#: A character a path rule reads as a pattern: no path holding one is written into a
#: rule, so none widens the rule it is written into.
PATTERN = re.compile(r"[*?\[\]{}()\\\x00-\x1f\x7f]")

#: The mode the credential setting denies in. Its `mask` mode is not taken (ADR-120,
#: Alternatives considered).
DENY = "deny"

#: The credential setting as the runner writes it, in the form of its schema of the
#: harness's settings: a list of variables denied and a list of files denied, each by
#: the key its entries name the thing by.
DENIED_NAMES = "variables denied"
DENIED_PATHS = "files denied"
DENIED_KEYS = {DENIED_NAMES: "name", DENIED_PATHS: "path"}
CREDENTIALS_SCHEMA = {"envVars": DENIED_NAMES, "files": DENIED_PATHS}

#: The routes by which a run's program could reach the sign-in (ADR-120 point 2), each
#: in the words a refusal names it by.
ROUTES = {
    "variable-to-shell": "a sign-in variable, to a command of the shell",
    "file-to-shell": "a sign-in file or folder, to a command of the shell",
    "file-to-file-tools": "a sign-in file or folder, to a file tool",
    "environment-to-shell": (
        "the harness's own environment, through the process table, to a command of the shell"
    ),
    "environment-to-file-tools": (
        "the harness's own environment, through the folder the platform shows its "
        "processes in, to a file tool"
    ),
    "store-to-shell": (
        "the harness's entry in the system's credential store, to a command of the shell"
    ),
    "proxy-password-to-shell": "a proxy's password, to a command of the shell",
    "usual-copy-to-shell": "a usual copy of the sign-in, to a command of the shell",
    "usual-copy-to-file-tools": "a usual copy of the sign-in, to a file tool",
    "transcript-to-shell": "the harness's session transcripts, to a command of the shell",
    "transcript-to-file-tools": "the harness's session transcripts, to a file tool",
    "file-to-check": "a sign-in file or folder, to a check",
    "usual-copy-to-check": "a usual copy of the sign-in, to a check",
    "transcript-to-check": "the harness's session transcripts, to a check",
    "proxy-password-to-check": "a proxy's password, to a check",
}

#: The means that close a route, each in the words a refusal names it by. A folder's
#: deny by the credential setting is a means of its own, since the sandbox denies a
#: folder otherwise than a file: on Linux it mounts an empty folder over it.
MEANS = {
    "credential-setting": "the sandbox's credential setting, denying it",
    "credential-setting-folder": "the sandbox's credential setting, denying a folder",
    "scrub": "the harness's credential scrub",
    "read-deny": "a native Read deny",
    "file-tool-reads-block": (
        "the harness's setting that keeps its file tools' reads to the working folder"
    ),
    "process-namespace": "the sandbox's process namespace",
    "sandbox-keeps-store": "the sandbox, keeping its commands from the store's own tool",
    "sandbox-proxy": "the sandbox's own proxy",
    "checks-sandbox-deny": "the checks' sandbox, denying it",
    "checks-sandbox-proxy": "the checks' sandbox's own proxy",
}

#: The routes to a check, whose confirmations name the sandbox runtime's release, not
#: the harness's, since no setting of the harness's reaches a check (ADR-120 point 3).
CHECK_ROUTES = (
    "file-to-check",
    "usual-copy-to-check",
    "transcript-to-check",
    "proxy-password-to-check",
)


class Confirmation(NamedTuple):
    """Where the probe of the means confirmed a means: the release, the harness's or,
    for a route to a check, the sandbox runtime's; the platform; the kinds of run; and
    whether the probe ran as root."""

    release: str
    platform: str
    kinds: tuple[str, ...]
    root: bool


class Declared(NamedTuple):
    """A route, the means that closes it, and each confirmation of that means."""

    route: str
    means: str
    confirmations: tuple[Confirmation, ...]


class OpenRoute(NamedTuple):
    """A route a run's sign-in opens, the means that closes it, and what opens it: the
    variables' names, or a file's path."""

    route: str
    means: str
    what: str


class Means(NamedTuple):
    """What a run's settings carry to hide the sign-in: the credential setting's
    entries, `sandbox.credentials`, or None for none, and the native `Read` denies."""

    credentials: dict[str, list[dict[str, str]]] | None
    denies: tuple[str, ...]


#: No means: the settings carry no credential setting and no deny of the sign-in. Only
#: the probe of the means starts a run with none, to measure the routes it closes.
NO_MEANS = Means(None, ())

_BOTH = (CONFINED, WORKING)
_ON_LINUX = (
    Confirmation("2.1.346", "linux", _BOTH, False),
    Confirmation("2.1.347", "linux", _BOTH, False),
    Confirmation("2.1.358", "linux", _BOTH, False),
)
_USUAL_COPIES_ON_LINUX = (
    Confirmation("2.1.347", "linux", (WORKING,), False),
    Confirmation("2.1.358", "linux", (WORKING,), False),
)
_FILES_IN_A_CHECK_ON_LINUX = (
    Confirmation("0.0.83", "linux", (WORKING,), False),
    Confirmation("0.0.84", "linux", (WORKING,), False),
)

#: The one declaration of confirmed means (ADR-120 point 3): each route with the means
#: that closes it, and where the probe of the means confirmed it. It lists only what the
#: probe, run by hand, confirmed (project-kit#3548, project-kit#4032): Claude Code 2.1.346,
#: 2.1.347 and 2.1.358 on Linux in a confined and a working run; 2.1.345 on macOS in a
#: confined run; and the sandbox runtime 0.0.83 and 0.0.84 on Linux for a working run's
#: checks. No probe ran as root. The scrub holds no confirmation until a release is declared
#: for it (ADR-105 point 1).
#:
#: ADR-120 point 3 has a pair name a release only where the probe confirmed it in each kind
#: of run its route is open in: a usual copy's and a transcript's are open in a working run
#: alone. The pair of a sign-in folder is the exception, as the adapter's README says under
#: "The harness's sign-in". No line of the probe tries a file beneath a sign-in folder, in a
#: check either, where a folder has no pair of its own. Only the adapter's author widens the
#: declaration, after the probe passes, as the tested range is widened.
DECLARATION: tuple[Declared, ...] = (
    Declared(
        "variable-to-shell",
        "credential-setting",
        (*_ON_LINUX, Confirmation("2.1.345", "darwin", (CONFINED,), False)),
    ),
    Declared("variable-to-shell", "scrub", ()),
    Declared(
        "file-to-shell",
        "credential-setting",
        (*_ON_LINUX, Confirmation("2.1.345", "darwin", (CONFINED,), False)),
    ),
    Declared(
        "file-to-shell",
        "credential-setting-folder",
        (Confirmation("2.1.347", "linux", (WORKING,), False),),
    ),
    Declared("file-to-file-tools", "read-deny", _ON_LINUX),
    Declared("environment-to-shell", "process-namespace", _ON_LINUX),
    Declared("environment-to-file-tools", "read-deny", _ON_LINUX),
    Declared(
        "store-to-shell",
        "sandbox-keeps-store",
        (Confirmation("2.1.345", "darwin", (CONFINED,), False),),
    ),
    Declared("proxy-password-to-shell", "sandbox-proxy", _ON_LINUX),
    Declared("usual-copy-to-shell", "credential-setting", _USUAL_COPIES_ON_LINUX),
    Declared("usual-copy-to-file-tools", "read-deny", _USUAL_COPIES_ON_LINUX),
    Declared(
        "transcript-to-shell",
        "credential-setting-folder",
        (Confirmation("2.1.358", "linux", (WORKING,), False),),
    ),
    Declared(
        "transcript-to-file-tools",
        "file-tool-reads-block",
        (Confirmation("2.1.358", "linux", (WORKING,), False),),
    ),
    Declared("file-to-check", "checks-sandbox-deny", _FILES_IN_A_CHECK_ON_LINUX),
    Declared("usual-copy-to-check", "checks-sandbox-deny", _FILES_IN_A_CHECK_ON_LINUX),
    Declared(
        "transcript-to-check",
        "checks-sandbox-deny",
        (Confirmation("0.0.84", "linux", (WORKING,), False),),
    ),
    Declared(
        "proxy-password-to-check",
        "checks-sandbox-proxy",
        (Confirmation("0.0.84", "linux", (WORKING,), False),),
    ),
)


def platform_of(platform: str) -> str:
    """The platform as a confirmation names it: `sys.platform`, with Linux's suffixes
    dropped."""
    return "linux" if platform.startswith("linux") else platform


def runs_as_root() -> bool:
    """Whether this process runs as root, the user a deny by file permissions does not
    bind (ADR-120 point 3)."""
    return os.geteuid() == 0


def spellings(path: str) -> list[str]:
    """A path as it was named and, where it differs, as its real path: the harness
    follows no link in a listed path or a denied one, so a read may arrive by either
    (ADR-118 point 1, ADR-120 point 2)."""
    named = os.path.normpath(path)
    return list(dict.fromkeys((named, os.path.realpath(named))))


def within(path: str, folder: str) -> bool:
    """Whether `path` is `folder` or lies inside it, read as written."""
    folder = folder.rstrip("/")
    return path.rstrip("/") == folder or path.startswith(folder + "/")


def _home(env: dict[str, str]) -> str:
    return env.get("HOME") or os.path.expanduser("~")


def configuration_folders(env: dict[str, str]) -> list[str]:
    """The harness's configuration folders: the one `CLAUDE_CONFIG_DIR` names, where
    set, and its default under the home, which a confined run's harness reads, since
    the runner does not pass that variable to it."""
    folders = [env["CLAUDE_CONFIG_DIR"]] if env.get("CLAUDE_CONFIG_DIR") else []
    folders.append(os.path.join(_home(env), ".claude"))
    return list(dict.fromkeys(folders))


def sign_in_paths(env: dict[str, str]) -> list[str]:
    """Each sign-in file and folder that exists, as declared or named (ADR-120 point
    2): the harness's own in each of its configuration folders, the cloud tools'
    default folders under the home, and each file a sign-in variable names by its
    absolute path; and each link in one of those folders that leads out of it, since the
    file a tool reads its sign-in from there lies elsewhere. A relative path is
    `_relative_path_problems`' to refuse."""
    candidates = [
        os.path.join(folder, name)
        for folder in configuration_folders(env)
        for name in HARNESS_FILES
    ]
    candidates += [os.path.join(_home(env), folder) for folder in CLOUD_FOLDERS]
    candidates += [env[name] for name in PATH_VARIABLES if os.path.isabs(env.get(name, ""))]
    paths = [path for path in dict.fromkeys(candidates) if os.path.exists(path)]
    links = [link for path in paths if os.path.isdir(path) for link in links_out_of(path)]
    return list(dict.fromkeys(paths + links))


def read_deny(path: str) -> str:
    """The native `Read` deny of a file, or of a folder and everything beneath it."""
    inner = path.strip("/")
    return f"Read(//{inner}/**)" if os.path.isdir(path) else f"Read(//{inner})"


def means(env: dict[str, str], platform: str) -> Means:
    """The means a confined run's settings carry (ADR-120 point 2): the credential
    setting's deny of every sign-in variable on the list and of each sign-in file and
    folder in each spelling, and a native `Read` deny of each, and of the folder the
    platform shows its processes in, where it has one."""
    paths = [spelling for path in sign_in_paths(env) for spelling in spellings(path)]
    paths = list(dict.fromkeys(paths))
    credentials = {
        "envVars": [{"name": name, "mode": DENY} for name in SIGN_IN_VARIABLES],
        "files": [{"path": path, "mode": DENY} for path in paths],
    }
    denies = [read_deny(path) for path in paths]
    processes = PROCESS_FOLDERS.get(platform_of(platform))
    if processes is not None:
        denies.append(f"Read(//{processes.strip('/')}/**)")
    return Means(credentials, tuple(dict.fromkeys(denies)))


def denied_problems(value: Any, where: str, key: str) -> list[str]:
    """What makes *value* other than a list of the credential setting's entries,
    each an object of *key*, a name or an absolute path, and the mode `deny`: a
    confined run's settings hide the sign-in, and show no stand-in of it."""
    if not isinstance(value, list):
        return [f"{where} is not a list"]
    problems = []
    for entry in value:
        named = entry.get(key) if isinstance(entry, dict) else None
        if (
            not isinstance(entry, dict)
            or set(entry) != {key, "mode"}
            or not isinstance(named, str)
            or not named
            or (key == "path" and not named.startswith("/"))
        ):
            problems.append(f"{where} entry {json.dumps(entry)} is not an object of {key} and mode")
        elif entry["mode"] != DENY:
            problems.append(
                f"{where} entry {json.dumps(entry)} is in the mode {entry['mode']!r}; a confined "
                f"run only denies"
            )
    return problems


def carried(env: dict[str, str]) -> tuple[list[str], list[str]]:
    """The sign-in variables a run's environment carries with a value, and the proxy
    variables whose address carries a username or a password."""
    variables = [name for name in SIGN_IN_VARIABLES if env.get(name)]
    proxies = [name for name in PROXY_VARIABLES if "@" in env.get(name, "")]
    return variables, proxies


def _relative_path_problems(env: dict[str, str]) -> list[str]:
    """Why no deny closes the file a sign-in variable names by a relative path: which
    file that is depends on the folder each program starts in. The value is left out,
    since a person may have set the variable to the key itself."""
    return [
        f"the sign-in variable {name} holds a relative path, so no deny can name its file"
        for name in PATH_VARIABLES
        if env.get(name) and not os.path.isabs(env[name])
    ]


def _file_route(path: str, shell_reads: list[str], home: str) -> tuple[OpenRoute | None, str]:
    """The route a sign-in file or folder opens in a confined run, or None where the
    run's reads close it; and, where no deny can close it, why."""
    spelled = spellings(path)
    if any(PATTERN.search(spelling) for spelling in spelled):
        return None, f"the sign-in file {path} holds a character a deny rule reads as a pattern"
    for spelling in spelled:
        folder = next((folder for folder in shell_reads if within(spelling, folder)), None)
        if folder is not None:
            return None, (
                f"the sign-in file {path} lies in {folder}, a folder the run's shell reads, "
                "where no deny binds the shell (ADR-118 point 3)"
            )
    homes = spellings(home)
    if all(any(within(spelling, place) for place in homes) for spelling in spelled):
        return None, ""
    kind = "credential-setting-folder" if os.path.isdir(path) else "credential-setting"
    return OpenRoute("file-to-shell", kind, path), ""


def environment_routes(env: dict[str, str], platform: str) -> tuple[list[OpenRoute], list[str]]:
    """The routes a sign-in opens in any run by the variables the environment carries and
    by the system's store, and why no deny closes one a variable names by a relative path
    (ADR-120 point 3, "Read before the start")."""
    found = platform_of(platform)
    variables, proxies = carried(env)
    routes: list[OpenRoute] = []
    if variables:
        routes.append(OpenRoute("variable-to-shell", "credential-setting", ", ".join(variables)))
    if proxies:
        routes.append(OpenRoute("proxy-password-to-shell", "sandbox-proxy", ", ".join(proxies)))
    if variables or proxies:
        held = ", ".join(variables + proxies)
        routes.append(OpenRoute("environment-to-shell", "process-namespace", held))
        if PROCESS_FOLDERS.get(found) is not None:
            routes.append(OpenRoute("environment-to-file-tools", "read-deny", held))
    if found in STORE_PLATFORMS:
        routes.append(
            OpenRoute("store-to-shell", "sandbox-keeps-store", "the harness's entry there")
        )
    return routes, _relative_path_problems(env)


def confined_routes(
    env: dict[str, str], platform: str, shell_reads: list[str]
) -> tuple[list[OpenRoute], list[str]]:
    """The routes a confined run's sign-in opens, read from the runner's environment
    before the harness starts (ADR-120 point 3), and the sign-in files no deny closes:
    one inside a folder the run's shell reads (*shell_reads*, each spelling), where the
    shell's reads take precedence over the denies, one whose path a rule would read
    as a pattern, and one a variable names by a relative path. A sign-in file elsewhere
    under the home folder, in each spelling, opens none, since the run's reads close it
    (ADR-118 point 2), and none reaches the file tools, which read the clone alone
    (ADR-118 point 1), itself among the shell's folders."""
    routes, problems = environment_routes(env, platform)
    for path in sign_in_paths(env):
        route, problem = _file_route(path, shell_reads, _home(env))
        if route is not None:
            routes.append(route)
        if problem:
            problems.append(problem)
    return routes, problems


def confirmed(
    route: str,
    means_key: str,
    release: str,
    platform: str,
    kind: str,
    root: bool,
) -> bool:
    """Whether the declaration names a confirmation of *means_key* closing *route* on
    *release* and *platform*, for a run of *kind*, and as root where the run is."""
    found = platform_of(platform)
    for declared in DECLARATION:
        if (declared.route, declared.means) != (route, means_key):
            continue
        for confirmation in declared.confirmations:
            if (
                confirmation.release == release
                and confirmation.platform == found
                and kind in confirmation.kinds
                and confirmation.root == root
            ):
                return True
    return False


def probed_as_root(release: str, platform: str, kind: str) -> bool:
    """Whether the declaration names any confirmation made as root for a run of *kind* on
    *release* and *platform*. Without one, nothing shows that what hides the sign-in, the
    run's own reads among it, binds a run as root (ADR-120 point 3)."""
    found = platform_of(platform)
    return any(
        confirmation.root
        and (confirmation.release, confirmation.platform) == (release, found)
        and kind in confirmation.kinds
        for declared in DECLARATION
        for confirmation in declared.confirmations
    )


def refusal(
    routes: list[OpenRoute],
    problems: list[str],
    release: str,
    platform: str,
    kind: str,
    root: bool,
) -> str | None:
    """Why the run is refused, naming each route the sign-in opens that no declared
    means closes, with the harness's release, the platform, the kind of run and, for a
    run as root, root, each sign-in file no deny closes, and a run as root itself, whatever
    routes it opens, where no probe ran as root; None where every route is closed (ADR-120
    point 3)."""
    as_root = ", as root" if root else ""
    reasons = list(problems)
    if root and not probed_as_root(release, platform, kind):
        reasons.append(
            f"no probe confirmed a {kind} run as root on release {release} "
            f"on {platform_of(platform)}"
        )
    for route in routes:
        if not confirmed(route.route, route.means, release, platform, kind, root):
            reasons.append(
                f"{ROUTES[route.route]} ({route.what}), since the adapter declares "
                f"{MEANS[route.means]} confirmed for no {kind} run on release {release} "
                f"on {platform_of(platform)}{as_root}"
            )
    if not reasons:
        return None
    return (
        "a route to the harness's sign-in stays open, which no means the adapter declares "
        "for the release and the platform closes (ADR-120 point 3): " + "; ".join(reasons)
    )


def confined_refusal(
    env: dict[str, str], platform: str, shell_reads: list[str], release: str
) -> str | None:
    """Why a confined run is refused, or None: its sign-in, read from the runner's
    environment *env*, opens a route no means the adapter declares closes for the
    harness's *release*, the *platform* and the user this process runs as, or lies in a
    file no deny closes, such as one inside a folder of *shell_reads*, which the run's
    shell reads, or one named by a relative path (ADR-120 point 3)."""
    routes, problems = confined_routes(env, platform, shell_reads)
    return refusal(routes, problems, release, platform, CONFINED, runs_as_root())
