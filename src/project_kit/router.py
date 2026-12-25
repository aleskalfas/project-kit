"""The `pkit` entry-point router (ADR-039).

The installed `pkit` binary is CWD- and pin-aware: on every invocation it
picks one of three routes, **cheap-first** — the routing decision is made here,
in stdlib-only code, *before* the heavy CLI (`click` / `ruamel` / the command
tree) is imported. Only the fall-through route pays that import.

Three routes, in order:

1. **Source checkout → exec the in-tree dispatcher.** When the current directory
   resolves inside a project-kit *source checkout*, exec that checkout's
   `.pkit/cli/pkit`, so the working tree runs and the deploy-primitive bypass
   survives. This folds in the one capability the retired `scripts/pkit-router`
   shim delivered.

2. **Project pins a version ≠ me → re-exec the pinned wheel.** When the enclosing
   *adopter* project pins a version (its `.pkit/version-pin` directive, per
   ADR-049) different from this binary's, run the command under `uvx …@<pin>`
   instead. Sound only because ADR-033 version-locks bundled content to the
   binary: the pinned wheel brings code *and* content from the same tag, so they
   cannot diverge.

3. **Match, or no pin, or not in a project → run self.** Import the CLI and run
   in-process.

Two escape hatches keep this safe: `PKIT_NO_ROUTE=1` bypasses routing entirely
(run self), and `PKIT_ROUTED=1` is the loop guard the re-exec'd process inherits
so it cannot route again. An unresolvable pin degrades **loudly to running
self** — it never hard-fails a routine command (ADR-039 D2).

This module deliberately imports only the standard library at module scope; the
heavy CLI import lives inside `_run_self()`, reached only on route 3.
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Mapping, MutableMapping
from pathlib import Path

# Bypass: set by an operator to force in-process execution and skip all routing.
_BYPASS_ENV = "PKIT_NO_ROUTE"
# Loop guard: set on the environment of every re-exec so the child process does
# not route again (belt-and-suspenders against an infinite re-route, and it also
# stops a routine `pkit` subprocess spawned inside an already-pinned run from
# re-resolving the pin). Only route 2 sets it — route 1's dispatcher runs
# `python -m project_kit`, which never enters this router.
_LOOP_GUARD_ENV = "PKIT_ROUTED"
# Notice guard: set to the pin when route 2 degrades to running self, so a `pkit`
# subprocess the degraded command spawns (a capability script calling `pkit …`)
# does not repeat the notice: it is said once per command the operator runs.
# Routing itself is untouched — the subprocess still probes the pin.
_PIN_UNRESOLVED_ENV = "PKIT_PIN_UNRESOLVED"

# The distribution URL compiled into the tool: the repository's public HTTPS URL,
# the canonical install (PRJ-015 point 1). It is the one value every fetch the tool
# makes of its own releases reads, and every line it prints that names where pkit
# comes from (ADR-090 point 1). This is uv's spelling, with its `git+` prefix;
# git's derives from it (`DISTRIBUTION_REMOTE_URL`). Route 2 pins by git tag
# `v<version>` appended after `@` (PRJ-004's tag-pinning form); tag⟺`.pkit/VERSION`
# correspondence is a release-discipline property owned by #464 (ADR-039 D3). The
# install script, `.pkit/cli/install-pkit.sh`, keeps its own copy, since it runs
# before any pkit exists to ask, and a test holds the two equal (ADR-090 point 7).
DISTRIBUTION_GIT_URL = "git+https://github.com/aleskalfas/project-kit.git"
# git's spelling of the same URL, as `git ls-remote` takes it.
DISTRIBUTION_REMOTE_URL = DISTRIBUTION_GIT_URL.removeprefix("git+")

# The console script the package declares (`pyproject.toml`, `[project.scripts]`).
# uv runs from a package only an executable it provides, so a release is run as
# `uvx --from <source> pkit`. The package's name, `project-kit`, names no
# executable, and uv refuses it as the command (#3408).
EXECUTABLE = "pkit"

# git's switch for its terminal prompt. Off, a fetch the server asks a credential
# of fails at once rather than wait at a terminal for an answer (ADR-090 point 2).
_TERMINAL_PROMPT_ENV = "GIT_TERMINAL_PROMPT"

# The project-owned pin directive (ADR-049). Its *presence* opts a project into
# per-project version pinning: the router reads it as the pin source and re-execs
# `uvx --from …@v<pin> pkit` (route 2) so the pinned version serves every command. A
# plain one-line text file — a version, or a PRJ-004 tag/branch/sha token —
# project-owned and never kit-synced. Deliberately NOT `.pkit/VERSION`: that file
# records the *source tree's* own identity (route 1's CLI-version stamp), a
# different concern from the forward-looking run directive this file carries.
_PIN_FILE = "version-pin"

# Provenance override the CLI honours first (see the pm capability's
# provenance.py `_read_cli_version`). Route 1 sets it to the checkout's
# `.pkit/VERSION` so provenance reports `cli == tree`: in a source checkout the
# running *code* is the tree, but package metadata can lag a `.pkit/VERSION`-only
# bump (uv's build cache is keyed on `.py` changes, not the VERSION file), which
# otherwise surfaces as a spurious `cli ≠ tree` drift. Only route 1 sets it —
# on the pinned (route 2) and self (route 3) paths metadata is already accurate,
# so a genuine installed-CLI-vs-tree drift must still show.
_CLI_VERSION_ENV = "PKIT_CLI_VERSION"


def main(argv: list[str] | None = None) -> None:
    """Console-script entry point: route, then run whichever process should serve.

    `argv` defaults to the real process arguments; it is a parameter only so the
    routing decision is unit-testable without spawning a process.
    """
    resolved_argv = list(sys.argv[1:]) if argv is None else list(argv)
    if not _routing_suppressed(os.environ):
        # `_route` execs or `sys.exit`s when it takes route 1 or 2; it returns
        # only when the right answer is "run self" (route 3, or a loud degrade).
        _route(resolved_argv, os.environ)
    _run_self()


def _route(argv: list[str], environ) -> None:
    """Select and take a route. Returns iff the caller should run self."""
    root = _enclosing_project(Path.cwd())
    if root is None:
        return  # not inside any project → run self (a global pkit works anywhere)

    if is_source_checkout(root):
        # Route 1. Execs the dispatcher and never returns; on a broken checkout
        # (dispatcher missing / not executable) it warns and returns so we run
        # self rather than silently misrouting — we do NOT fall on to a pin.
        _exec_source_dispatcher(root, argv, environ)
        return

    # Route 2 candidate: an adopter project. It pins a version via its
    # `.pkit/version-pin` directive (ADR-049); a mismatch against this binary
    # means run the pin.
    pin = _resolve_pin(root)
    if pin is None:
        return  # no pin → run self
    running = running_version()
    if pin == running:
        return  # route 3 (match) → run self
    _run_pinned(pin, running, argv, environ)  # sys.exit on run; returns on degrade


# --- Routing predicates (all stdlib, all cheap) --------------------------------


def _routing_suppressed(environ) -> bool:
    """True when routing must be skipped: operator bypass or the loop guard."""
    return _env_true(environ, _BYPASS_ENV) or _env_true(environ, _LOOP_GUARD_ENV)


def _env_true(environ, name: str) -> bool:
    """True when an env var is set to a truthy value (`1` / `true` / `yes`)."""
    return environ.get(name, "").strip().lower() in {"1", "true", "yes"}


def _enclosing_project(start: Path) -> Path | None:
    """Walk up from `start` to the first dir that looks like a project root.

    A project boundary is an install-marked `.pkit/` directory (per
    `looks_like_pkit_install` — a bare/foreign `.pkit` is skipped, #656) or a
    `.git` entry (dir or the worktree-marker file) — the same boundary
    `find_target_root` uses. Pure filesystem walk, no `git` subprocess: cheaper
    on the hot path than spawning a process, and it needs no external tool.
    """
    cur = start.resolve()
    while True:
        if looks_like_pkit_install(cur / ".pkit") or (cur / ".git").exists():
            return cur
        if cur == cur.parent:
            return None
        cur = cur.parent


def looks_like_pkit_install(pkit_dir: Path) -> bool:
    """True iff `pkit_dir` is a real kit install's (or the source tree's own)
    `.pkit/`, as opposed to a stray/foreign `.pkit` directory.

    The root walks (`find_target_root`, `_enclosing_project`, and the bash
    dispatcher's mirror) must not accept a bare `.pkit/` ancestor as a project
    boundary: a leftover junk `~/.pkit/` would resolve `$HOME` as the project
    root and invite scaffolding kit content into it (#656). Markers, either
    sufficing:

    - `manifest.yaml` — stamped by every init since the manifest layer
      (COR-010);
    - `decisions/` — propagated by every generation of installs, including
      those pre-dating the manifest layer; the same discriminator the
      source-kit checks use (`_looks_like_source_checkout`).

    Lives here rather than in `install.py` because this module is the
    stdlib-only pre-click hot path and cannot import the heavier install
    module; `find_target_root` imports it from here so the two walks share one
    definition. Cheap (at most two stats), so it is safe on the hot path.
    """
    if not pkit_dir.is_dir():
        return False
    return (pkit_dir / "manifest.yaml").is_file() or (pkit_dir / "decisions").is_dir()


def is_source_checkout(root: Path) -> bool:
    """True iff `root` is a project-kit *source checkout* (not an adopter).

    The discriminator is the Python package source beside the methodology's
    `.pkit/` tree. An adopter has `.pkit/`, its dispatcher included, but never
    `src/project_kit/` — so this fires only inside a real checkout, never in an
    adopter repo where execing the dispatcher (which `uv run`s a project-kit
    package that isn't there) would fail.

    The in-tree dispatcher is not a marker: it is what route 1 execs, not what
    tells a checkout from an adopter. A checkout whose dispatcher has been
    deleted is therefore still the source — route 1 falls back with a warning
    naming the restore, and sync run by the fallback refuses to copy over it
    rather than treating it as an adopter (ADR-059 point 3; #1090).

    This is the marker test for the methodology's source repository, the one
    whose `.pkit/` is the methodology's own tree (ADR-059 point 3); the tool's
    other test is sync's (`install.is_self_host`). Route 1 is what keeps the two
    equal: execing the checkout's dispatcher runs the checkout's own package,
    which makes the checkout the source it resolves.
    The markers are this distribution's literals, listed in the lifecycle
    README's "The methodology's literals"; the ownership predicate
    `is_methodology_source` carries the same test, and a test holds them equal.
    """
    return (root / "src" / "project_kit" / "__init__.py").is_file() and (root / ".pkit").is_dir()


def source_dispatcher(root: Path) -> Path:
    """The in-tree dispatcher route 1 execs in the source checkout at `root`."""
    return root / ".pkit" / "cli" / "pkit"


def can_exec_source_dispatcher(root: Path) -> bool:
    """True when route 1 can exec `root`'s dispatcher and so run that checkout's
    own code; false sends route 1 to its fallback, running this binary instead.

    Route 1's own condition, shared with the refusal that names the fallback as
    the way a run reached the methodology's source with foreign code (ADR-059).
    """
    return os.access(source_dispatcher(root), os.X_OK)


def source_dispatcher_missing(root: Path) -> bool:
    """True when the source checkout at `root` has no dispatcher at all — deleted,
    not merely left without its executable bit. Both send route 1 to its
    fallback; the repair differs, so the warning and the refusal tell them apart."""
    return not source_dispatcher(root).is_file()


def dispatcher_repair(root: Path) -> str:
    """The repair for a dispatcher route 1 cannot exec in the checkout at `root`,
    as the router's warning and the refusal in the gap both name it: restore a
    deleted one from git, or give a present one back its executable bit."""
    dispatcher = source_dispatcher(root)
    if source_dispatcher_missing(root):
        return f"restore it with `git checkout -- {dispatcher}`"
    return f"`chmod +x {dispatcher}`, or restore it with `git checkout -- {dispatcher}`"


def _resolve_pin(root: Path) -> str | None:
    """The version a project pins via its `.pkit/version-pin` directive (ADR-049).

    ADR-039 left the pin source to the implementation; ADR-049 fills that slot
    with a dedicated, project-owned directive file (`.pkit/version-pin`) rather
    than `.pkit/VERSION` — the pin is a forward-looking *directive* the operator
    sets, distinct from `.pkit/VERSION`'s role as the *source tree's* identity.
    Returns None when there is no readable, non-empty pin file (→ no pin → run
    self), which is every un-pinned project's state.
    """
    return read_version_pin(root)


def pin_file_path(root: Path) -> Path:
    """The path to a project's `.pkit/version-pin` directive under `root` (ADR-049)."""
    return root / ".pkit" / _PIN_FILE


def read_version_pin(root: Path) -> str | None:
    """Read `root/.pkit/version-pin`, stripped; None when missing/unreadable/empty.

    Cheap and stdlib-only — a plain file read on the pre-click hot path
    (ADR-039), mirroring `_read_pkit_version`. This is the pin *source* the
    router honours (ADR-049); it is the sole reader of the pin directive shared
    by the router (route 2) and the `pin` / `upgrade` gestures, as
    `write_version_pin` is its sole writer.
    """
    try:
        text = pin_file_path(root).read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return text or None


def write_version_pin(root: Path, version: str | None) -> None:
    """Set `root/.pkit/version-pin` to `version`, or remove it when `version` is None.

    The one writer of the pin directive (ADR-049): the default pin after an
    upgrade (ADR-064), the pinned raise, `pkit pin` and `pkit unpin` all come
    here, and None means unpinned here as it does from `read_version_pin`. The
    router runs whatever version this file names, so a write cut short must never
    leave a torn pin for it to route to (#1211). The new pin is written to a temporary
    file beside the pin, flushed to disk, and only then renamed over it: the
    file holds the previous pin, byte for byte, or the new one, never part of
    it, and a write that fails leaves no temporary file. Removing is a single
    unlink, already whole or not at all, and removing an absent pin does nothing.
    """
    path = pin_file_path(root)
    if version is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    try:
        with temporary.open("w", encoding="utf-8") as stream:
            stream.write(version + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def is_routed_child(environ) -> bool:
    """True when this process was re-exec'd by the router into a pinned version.

    The router sets the loop-guard env on the child it re-execs (route 2). A
    routed child that runs `pkit upgrade` cannot mutate the global tool from
    inside the pinned version, so it auto-advances its own pin to the latest
    release through the router bypass instead (ADR-049)."""
    return _env_true(environ, _LOOP_GUARD_ENV)


def is_route_bypassed(environ) -> bool:
    """True when routing was explicitly bypassed via PKIT_NO_ROUTE.

    Set by `run_bypassed` on the child it bootstraps (ADR-049). A `pkit upgrade`
    reached this way is the target version's own reconcile run *under* a pin
    raise, not a top-level upgrade — so it skips the redundant ADR-063 tool
    staleness probe (which would issue a second `git ls-remote` and print a
    nonsensical "tool is current" line mid-raise)."""
    return _env_true(environ, _BYPASS_ENV)


def fell_back_from_pin(environ: Mapping[str, str]) -> bool:
    """True when the router could not fetch the project's pin and runs this binary
    instead, and the run is no deliberate bypass (ADR-065 points 8 and 9).

    The router sets its fallback mark, the pin's version, on the environment of
    the command it degrades (`_notice_pin_unresolved`). `PKIT_NO_ROUTE` marks a
    run an operator or a raise asked for, so that run is not a fallback. Sync's
    guard reads it only to choose its message, and `pkit upgrade` refuses under
    it."""
    return unresolved_pin(environ) is not None


def unresolved_pin(environ: Mapping[str, str]) -> str | None:
    """The pin the router could not fetch, as its fallback mark names it, or None
    when the run is no fallback (`fell_back_from_pin`)."""
    pin = environ.get(_PIN_UNRESOLVED_ENV, "").strip()
    if not pin or is_route_bypassed(environ):
        return None
    return pin


def _read_pkit_version(root: Path) -> str | None:
    """Read `root/.pkit/VERSION`, stripped; None when missing/unreadable/empty.

    Defensive and stdlib-only — a plain file read, cheap enough for the hot path
    (ADR-039). Reads the *source tree's* identity for the route-1 CLI-version
    stamp; the route-2 pin source is `read_version_pin` (ADR-049), a separate
    file — the two are deliberately distinct concerns.
    """
    try:
        text = (root / ".pkit" / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return text or None


def running_version() -> str:
    """This binary's version. `project_kit.__init__` is import-light (it only
    reads a VERSION file), so this stays off the heavy-import path."""
    from project_kit import __version__

    return __version__


# --- Route executors -----------------------------------------------------------


def _exec_source_dispatcher(root: Path, argv: list[str], environ) -> None:
    """Route 1: exec the checkout's `.pkit/cli/pkit`. Returns only on degrade.

    Sets no loop guard: the dispatcher runs `python -m project_kit`, which does
    not re-enter this router, and leaving the guard unset preserves the retired
    shim's behaviour where a `pkit` subprocess spawned inside the checkout still
    runs the working tree.

    The fallback runs code that is not the checkout's own, so its warning points
    at repairing the dispatcher, never at `pkit sync`: run by this binary in the
    checkout, sync would copy this binary's tree over the source, and it refuses
    to (ADR-059; #1070). A deleted dispatcher is named as such: the checkout
    still carries the package source, so it is still the source (#1090).
    """
    dispatcher = source_dispatcher(root)
    if can_exec_source_dispatcher(root):
        _stamp_cli_version(root, environ)
        os.execv(str(dispatcher), [str(dispatcher), *argv])  # replaces this process
    if source_dispatcher_missing(root):
        problem = (
            f"this checkout ({root}) carries the methodology's package source but no "
            f"dispatcher: {dispatcher} is missing"
        )
    else:
        problem = f"source checkout at {root} but {dispatcher} is not executable"
    _warn(
        f"{problem} — running this binary ({running_version()}) instead, which is "
        f"not this checkout's code. Repair the dispatcher: {dispatcher_repair(root)}. "
        f"`pkit sync` does not repair it: run by this binary here, it refuses to "
        f"copy this binary's tree over the checkout."
    )


def _stamp_cli_version(root: Path, environ) -> None:
    """Inject `PKIT_CLI_VERSION = <checkout .pkit/VERSION>` for the dispatched
    process, so provenance reports `cli == tree` in a source checkout.

    Respects an explicit override: leaves an already-set value untouched. Reads
    the VERSION file defensively — a missing/unreadable/empty file leaves the
    var unset rather than guessing, so provenance falls back to package metadata
    exactly as before. `environ` is this process's `os.environ`, which the
    subsequent `os.execv` hands to the dispatched child.
    """
    if environ.get(_CLI_VERSION_ENV):
        return
    version = _read_pkit_version(root)
    if version is not None:
        environ[_CLI_VERSION_ENV] = version


def fetch_environment(environ: Mapping[str, str]) -> dict[str, str]:
    """A copy of *environ* with git's terminal prompt off, for a process pkit
    starts only to fetch a release of itself or to probe one (ADR-090 point 2).

    A fetch the server asks a credential of then fails at once, onto its own
    failure path, rather than wait at a terminal nobody may be at. A process that
    runs a release's code for the operator's command gets no such copy: the
    switch would reach every git command that command runs for the project. What
    the machine's own git configures, a credential helper, an askpass program or
    a URL rewrite, is left as it is.
    """
    return {**environ, _TERMINAL_PROMPT_ENV: "0"}


class ReleaseNotFetched(Exception):
    """The probe of a release failed, so the command that was to run under it did
    not start (ADR-090 point 2)."""

    def __init__(self, pin: str) -> None:
        super().__init__(f"pkit {pin} could not be fetched from {DISTRIBUTION_GIT_URL}")
        self.pin = pin


def _run_pinned(pin: str, running: str, argv: list[str], environ: MutableMapping[str, str]) -> None:
    """Route 2: run the command under the pinned wheel, or degrade loudly to self.

    Two phases keep degradation clean (ADR-039 D2). First a resolution *probe*
    (`… pkit --version`) proves the pin can be fetched/built at all; only
    if it can do we run the real command. So an unresolvable pin (offline,
    untagged, missing auth, no `uvx`) is caught *before* the command runs — we
    warn and return so the caller runs self, never double-executing a partially
    applied command. The probe pays a per-version fetch/build the first time,
    cached thereafter (the bounded, eyes-open cost ADR-039 records).

    The probe runs with git's terminal prompt off, so a URL that asks for a
    credential fails it at once; the run, the operator's command, gets an
    environment of its own, without the switch (ADR-090 point 2).
    """
    env = dict(environ)
    env[_LOOP_GUARD_ENV] = "1"  # the pinned wheel's router must not route again

    if not _pin_is_resolvable(pin, env):
        _notice_pin_unresolved(pin, running, environ)
        return

    # `close_fds=False` hands on each descriptor the caller passed this command, as
    # route 1's exec does, such as the lock `pkit agents run` holds (ADR-125 point 1).
    # This process's own descriptors stay behind (PEP 446).
    completed = subprocess.run([*_pinned_base(pin), *argv], env=env, close_fds=False)
    sys.exit(completed.returncode)


def _notice_pin_unresolved(pin: str, running: str, environ: MutableMapping[str, str]) -> None:
    """Say, once per command, that route 2 runs this binary instead of the pin.

    A binary older than the pin is a normal state — a pin raise leaves the
    installed tool where it was — so the notice says when this one is older:
    read-only commands still run, and `sync` and `upgrade` refuse rather than
    write its older content over the project's (#1212). The notice guard keeps
    a `pkit` subprocess of this command from repeating it.
    """
    if environ.get(_PIN_UNRESOLVED_ENV) == pin:
        return
    environ[_PIN_UNRESOLVED_ENV] = pin
    unresolved = (
        f"this project pins project-kit {pin}, which could not be resolved (offline, "
        "missing tag, auth, or uvx unavailable)"
    )
    rerun = f"re-run where `{pinned_command(pin)}` resolves"
    if _is_older_release(running, pin):
        _warn(
            f"{unresolved}, so this command runs pkit {running} instead, an OLDER pkit than "
            f"the pin names. Read-only commands run, though their output may not match the "
            f"pinned methodology; `pkit sync` and `pkit upgrade` refuse rather than write "
            f"{running}'s older content over the project's. To run {pin}, {rerun}."
        )
        return
    _warn(
        f"{unresolved}, and the running binary is {running}. Running {running} instead — "
        f"output may not match the pinned methodology. Align the pin, or {rerun}."
    )


def _is_older_release(version: str, than: str) -> bool:
    """True iff release *version* is strictly older than release *than*.

    Stdlib-only, for the pre-click hot path: each must be a bare
    `MAJOR.MINOR.PATCH` release (ADR-049) or a release candidate's
    `MAJOR.MINOR.PATCHrcN`, the two forms a pin takes (ADR-089 point 6).
    Anything else is not ordered, so the caller claims no order it cannot show.
    """
    parsed, parsed_than = _release_tuple(version), _release_tuple(than)
    if parsed is None or parsed_than is None:
        return False
    return parsed < parsed_than


def _release_tuple(version: str) -> tuple[int, int, int, int, int] | None:
    """*version*'s order key, or None when it is neither form a pin takes.

    A candidate sorts below its final release, as PEP 440 orders them: the key
    is the three parts, then 1 for a release or 0 and N for a candidate `rcN`.
    """
    release, rc, candidate = version.partition("rc")
    parts = release.split(".")
    if len(parts) != 3 or not all(_is_number(part) for part in parts):
        return None
    major, minor, patch = (int(part) for part in parts)
    if not rc:
        return major, minor, patch, 1, 0
    if not _is_number(candidate):
        return None
    return major, minor, patch, 0, int(candidate)


def _is_number(part: str) -> bool:
    """True iff *part* is a run of ASCII digits."""
    return part.isascii() and part.isdigit()


def _pinned_base(pin: str) -> list[str]:
    """The `uvx` prefix that runs pkit at `pin`'s git tag (`v<pin>`): the release
    as the source, then the console script it provides as the command."""
    return ["uvx", "--from", f"{DISTRIBUTION_GIT_URL}@v{pin}", EXECUTABLE]


def pinned_command(pin: str) -> str:
    """`_pinned_base` as a person types it, for a message that names how to run
    pkit at `pin`. The package's messages build on it, so the command they name
    is the one the router runs."""
    return " ".join(_pinned_base(pin))


def run_bypassed(pin: str, argv: list[str], environ=None) -> int:
    """Run `pkit <argv>` at the wheel for `pin`, with routing bypassed; return the exit code.

    Uses the same `uvx --from …@v<pin>` base route 2 pins against, but sets
    PKIT_NO_ROUTE on the child so the bootstrapped process runs self rather than
    re-routing through a pin (which would loop or mis-resolve). The shared
    bootstrap the `pin` gesture's forward-reconcile builds on (ADR-049): pinning a
    project to a *newer* version needs that version's own code to sync content and
    run the forward migrations, so the reconcile runs under the target's wheel
    here rather than the currently-installed tool. Blocks until the child exits.

    The child must run **truly non-routed**: PKIT_NO_ROUTE alone is not enough
    when the caller is itself an already-routed child (the pinned-project case,
    the common one). The loop guard PKIT_ROUTED would otherwise leak into the
    bootstrapped grandchild — and its `pkit upgrade` would then re-detect itself
    as the routed pinned child and take the print/escape branch, syncing NOTHING,
    while the outer reconcile still flipped the pin forward (pin-ahead-of-content
    corruption, ADR-049). So drop PKIT_ROUTED from the child env; only
    PKIT_NO_ROUTE is set, and the grandchild reconciles content for real.

    Like route 2, it probes the release first, with git's terminal prompt off,
    and runs the command only where the probe succeeds; the run gets no switch
    (ADR-090 point 2). A failed probe raises `ReleaseNotFetched`, and nothing ran.
    """
    env = dict(os.environ if environ is None else environ)
    env[_BYPASS_ENV] = "1"
    env.pop(_LOOP_GUARD_ENV, None)  # never leak the loop guard into the bootstrapped child
    if not _pin_is_resolvable(pin, env):
        raise ReleaseNotFetched(pin)
    completed = subprocess.run([*_pinned_base(pin), *argv], env=env)
    return completed.returncode


def _pin_is_resolvable(pin: str, env: Mapping[str, str]) -> bool:
    """True iff the pinned wheel can be resolved and run (a `--version` probe).

    Any launch failure (`uvx` absent) or non-zero exit (fetch/build/tag error)
    means the pin is unresolvable — the caller then degrades to self, or, in a
    raise, stops before the run. The probe runs in a copy of *env* with git's
    terminal prompt off (`fetch_environment`).
    """
    try:
        probe = subprocess.run(
            [*_pinned_base(pin), "--version"],
            env=fetch_environment(env),
            capture_output=True,
            text=True,
        )
    except OSError:
        return False  # uvx not on PATH / not executable
    return probe.returncode == 0


def _run_self() -> None:
    """Route 3: import and run the in-process CLI. The heavy import lives here —
    reached only when no re-exec was taken — so routes 1 and 2 never pay it."""
    from project_kit.cli import main as cli_main

    cli_main(prog_name="pkit")


def _warn(message: str) -> None:
    """Emit a router diagnostic to stderr (never stdout — it is not command data)."""
    print(f"pkit: {message}", file=sys.stderr)
