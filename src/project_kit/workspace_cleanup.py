"""The clone's cleanup: `pkit workspace clean`, `pause` and `resume` (ADR-120 points 5
to 9 and 12; COR-077).

Three kinds of removal, each consented to apart in the project's configuration
(`cleanup.standing-consents`, point 8): finished worktrees, worktrees untouched for 14
days, and workspace entries untouched for 14 days. The cleanup removes by two routes:

- **unattended** (`run_unattended`), on the person's standing consent to each kind, read
  as the default branch on the shared remote holds it (the strict reading, COR-054 point
  5), and only once the clone has shown the consent's words and a landing has followed
  (point 8). It takes no list, bound or confirmation from its call, judges no new item
  past 60 seconds, and never fails its caller (point 9);
- **on the person's word** (`run_named`), for the items a call names one by one, each
  shown by a listing recorded within 24 hours, every keep holding save those the call
  names for the item it names them for (point 5).

Either way a worktree is parked in git first (`worktree_parking`), its workspace
emptied through the workspace removal's tests (`workspace_remove`), checked against
its parked copy, and only then removed by git.

What the cleanup keeps lies in the clone's common git directory, its alone (point 6):
the mark of the words shown and the refusals (`pkit-consents.json`), the log
(`pkit-cleanup.log`), the lock, the run's place, the record of a removal not finished,
the latest listing and the last measurement (`pkit-usage.json`), which a new session's
start reads.
"""

from __future__ import annotations

import contextlib
import json
import os
import shutil
import socket
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from project_kit import default_branch as db
from project_kit import merged_heads, session_guard, workspace_remove
from project_kit import workspace_usage as usage
from project_kit import worktree_parking as parking
from project_kit.project_config import PROJECT_CONFIG_RELPATH, read_config

#: The kinds of removal a standing consent may cover, as their entries are named.
FINISHED = "finished-worktrees"
UNTOUCHED = "untouched-worktrees"
OLD = "old-workspace-entries"
KINDS = (FINISHED, UNTOUCHED, OLD)

#: The version of the words each clone shows; a change to them shows them again.
WORDS_VERSION = 1

#: The bounds of a run and of a lander's wait (point 9), a listing's life (point 5)
#: and a lock's (point 9).
RUN_SECONDS = 60
LANDER_SECONDS = 5 * 60
LISTING_SECONDS = 24 * 3600
LOCK_SECONDS = 3600

#: The size limit where the project sets none (COR-077 point 10).
DEFAULT_LIMIT = "5GB"

#: The files the cleanup keeps in the common git directory (point 6).
MARK = "pkit-consents.json"
LOG = "pkit-cleanup.log"
LOCK = "pkit-cleanup.lock"
PLACE = "pkit-cleanup-place.json"
REMOVING = "pkit-cleanup-removing.json"
LISTING = "pkit-listing.json"
USAGE = "pkit-usage.json"

#: The version of the files above that carry one.
MARK_VERSION = 1
USAGE_VERSION = 1

#: How many items the warning shows (point 12).
SAFE_SHOWN = 10
HELD_SHOWN = 5


# ---- the words (point 8) -----------------------------------------------------------------

_PARKED = (
    "Before a worktree goes, its uncommitted and staged work, and the runtime files its "
    "components declare to park, are parked in git for 90 days; `pkit workspace restore "
    "<name>` brings it back, and its commits stay on its branch."
)
_LOST_WORKTREE = (
    "Lost for good: the worktree's agent workspace, its caches and rebuildable folders, "
    "the runtime files its components declare to go, its empty folders, its own "
    "references, its HEAD's history and its file times, and a parked copy's changes once "
    "its 90 days end."
)
_STOP = (
    "Keep a worktree with git's lock (`git worktree lock`). Stop this kind in this clone "
    "at once with `pkit workspace pause {kind}`; withdraw it for the project by setting "
    "`cleanup.standing-consents.{kind}` to false in a change the person authorises."
)

WORDS: dict[str, str] = {
    FINISHED: (
        "Finished worktrees: after each landing, each linked worktree whose work merged, "
        "as the backbone recorded or git shows, is removed once nothing in it changed for "
        "two hours and nothing keeps it: another checkout inside it, a running program, "
        "uncommitted work past 100 MB, ignored files no tool rebuilds, lasting state, a "
        "lock, an operation in progress, or commits nothing else reaches. Its branch is "
        f"kept. {_PARKED} {_LOST_WORKTREE} " + _STOP
    ),
    UNTOUCHED: (
        "Untouched worktrees: after each landing, each linked worktree nothing in which "
        "changed for 14 days is removed, finished or not, unless the same keeps hold. Its "
        f"branch is kept. {_PARKED} {_LOST_WORKTREE} " + _STOP
    ),
    OLD: (
        "Old workspace entries: after each landing, each entry of an agent workspace "
        "nothing in which changed for 14 days is deleted for good, an agent's proposal "
        "awaiting a person among them, unless it is a capability's lasting state or a "
        "folder holding a `.pkit-keep` file at its top. Keep an entry by putting it in a "
        "folder that holds `.pkit-keep`. Stop this kind in this clone at once with `pkit "
        "workspace pause old-workspace-entries`; withdraw it for the project by setting "
        "`cleanup.standing-consents.old-workspace-entries` to false in a change the person "
        "authorises."
    ),
}


def words(kind: str) -> str:
    return WORDS[kind].replace("{kind}", kind)


# ---- small helpers -----------------------------------------------------------------------


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, document: Mapping[str, Any]) -> None:
    """Write `document` whole, by a rename, so no reader sees half of it."""
    scratch = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    scratch.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(scratch, path)


def writable(folder: Path) -> str | None:
    """Why the run cannot write `folder`, tested by writing there, or None (point 6)."""
    probe = folder / f".pkit-cleanup-probe-{os.getpid()}"
    try:
        probe.write_text("", encoding="utf-8")
        probe.unlink()
    except OSError as exc:
        return f"{folder} cannot be written from here: {exc.strerror or exc}"
    return None


def space_limit(root: Path) -> tuple[int, str]:
    """The size limit, read from the working tree's configuration as any key is; a
    fault reads as the default (COR-077 point 10)."""
    block = read_config(root).get("cleanup")
    raw = cast(Mapping[str, Any], block).get("space-limit") if isinstance(block, Mapping) else None
    parsed = usage.parse_size(raw)
    if parsed is None:
        return cast(int, usage.parse_size(DEFAULT_LIMIT)), DEFAULT_LIMIT
    return parsed, str(raw)


# ---- the consents (point 8) ----------------------------------------------------------------


@dataclass(frozen=True)
class Consents:
    """The standing consents as the default branch on the shared remote holds them: the
    kinds consented to, the commit read, and why none is read where none is."""

    kinds: frozenset[str]
    commit: str | None
    problem: str | None


def read_consents(root: Path) -> Consents:
    """The consents at the tip of the default branch's remote-tracking reference, by the
    strict reading; any fault reads as no consent to any kind (COR-077 point 3)."""
    from project_kit import friction_discovery as fd
    from project_kit.friction_git import CommitTree

    branch = db.resolve_strict(root)
    if branch.commit is None:
        return Consents(frozenset(), None, branch.problem or "the default branch does not resolve")
    with CommitTree(root, branch.commit) as tree:
        config, unread = fd.read_mapping_at(root, tree, PROJECT_CONFIG_RELPATH.as_posix())
    if unread is not None:
        return Consents(frozenset(), branch.commit, f"the configuration at the tip {unread}")
    block = config.get("cleanup")
    if block is None:
        return Consents(frozenset(), branch.commit, None)
    if not isinstance(block, Mapping):
        return Consents(frozenset(), branch.commit, "`cleanup` at the tip is not a mapping")
    entries = cast(Mapping[str, Any], block).get("standing-consents")
    if entries is None:
        return Consents(frozenset(), branch.commit, None)
    if not isinstance(entries, Mapping):
        return Consents(frozenset(), branch.commit, "`cleanup.standing-consents` is not a mapping")
    given: set[str] = set()
    for kind, value in cast(Mapping[str, Any], entries).items():
        if kind not in KINDS:
            return Consents(
                frozenset(), branch.commit, f"{kind!r} names no kind the backbone defines"
            )
        if not isinstance(value, bool):
            return Consents(frozenset(), branch.commit, f"{kind} is {value!r}, not true or false")
        if value:
            given.add(kind)
    return Consents(frozenset(given), branch.commit, None)


# ---- the mark and the refusals (point 8) ---------------------------------------------------


@dataclass
class Mark:
    """The clone's mark: for each kind, the words shown, the default branch's commit
    the run read when it showed them, and whether a refusal stops it."""

    kinds: dict[str, dict[str, Any]] = field(default_factory=lambda: {})

    def entry(self, kind: str) -> dict[str, Any]:
        return self.kinds.setdefault(kind, {})


def read_mark(common: Path) -> Mark | str:
    """The mark, or why it cannot be read. A version it does not know is never read."""
    path = common / MARK
    if not path.exists():
        return Mark()
    try:
        document = _read_json(path)
    except (OSError, ValueError) as exc:
        return f"the mark {path} cannot be read: {exc}"
    if not isinstance(document, dict):
        return f"the mark {path} is not a mapping"
    found = cast(dict[str, Any], document)
    if found.get("schema_version") != MARK_VERSION:
        return (
            f"the mark {path} carries schema_version {found.get('schema_version')!r}, which "
            "this backbone does not know; it is left as it is"
        )
    kinds = found.get("kinds")
    if not isinstance(kinds, dict):
        return f"the mark {path} holds no kinds"
    return Mark(
        {
            k: dict(cast(dict[str, Any], v))
            for k, v in cast(dict[str, Any], kinds).items()
            if isinstance(v, dict)
        }
    )


def write_mark(common: Path, mark: Mark) -> None:
    _write_json(common / MARK, {"schema_version": MARK_VERSION, "kinds": mark.kinds})


def pause(start: Path, kinds: Sequence[str]) -> list[str]:
    """Write a refusal for each of `kinds`, or all, into the mark (point 8). Raises
    `CleanupRefused` where the mark cannot be read or written, so no stop is taken as
    made that was not."""
    common = _common(start)
    mark = read_mark(common)
    if isinstance(mark, str):
        raise CleanupRefused(mark)
    named = list(kinds) or list(KINDS)
    for kind in named:
        mark.entry(kind)["refused"] = True
    try:
        write_mark(common, mark)
    except OSError as exc:
        raise CleanupRefused(
            f"the stop could not be written to {common / MARK}: {exc.strerror or exc}. Run "
            "`pkit workspace pause` from the main checkout, or where the common git directory "
            "is writable."
        ) from None
    return [f"stopped {kind} in this clone" for kind in named]


def resume(start: Path, kinds: Sequence[str]) -> list[str]:
    """Take back the refusal of each of `kinds`, or all, on the person's word, and log
    the resumption (point 8)."""
    common = _common(start)
    mark = read_mark(common)
    if isinstance(mark, str):
        raise CleanupRefused(mark)
    named = list(kinds) or list(KINDS)
    resumed = [kind for kind in named if mark.kinds.get(kind, {}).get("refused")]
    for kind in resumed:
        mark.entry(kind)["refused"] = False
    try:
        write_mark(common, mark)
    except OSError as exc:
        raise CleanupRefused(f"the mark could not be written: {exc.strerror or exc}") from None
    if resumed:
        log(common, {"route": "resume", "resumed": resumed})
    return [f"resumed {kind} in this clone" for kind in resumed] or ["nothing was stopped"]


class CleanupRefused(Exception):
    """The command did nothing; the message says why."""


def _common(start: Path) -> Path:
    common = usage.common_dir(start)
    if common is None:
        raise CleanupRefused(f"{start} lies in no git repository")
    return common


# ---- the log, the lock, the place ----------------------------------------------------------


def log(common: Path, line: Mapping[str, Any], *, now: float | None = None) -> None:
    """Append one line to the clone's log, dropping lines older than 90 days."""
    moment = time.time() if now is None else now
    path = common / LOG
    kept: list[str] = []
    with contextlib.suppress(OSError, UnicodeDecodeError):
        for row in path.read_text(encoding="utf-8").splitlines():
            try:
                when = float(json.loads(row).get("at", 0))
            except (ValueError, AttributeError):
                continue
            if moment - when < usage.KEPT_SECONDS:
                kept.append(row)
    kept.append(json.dumps({"at": moment, **line}, sort_keys=True))
    path.write_text("\n".join(kept) + "\n", encoding="utf-8")


def last_unattended(common: Path) -> float | None:
    """When the last unattended run in the clone was, from its log."""
    found: float | None = None
    with contextlib.suppress(OSError, UnicodeDecodeError):
        for row in (common / LOG).read_text(encoding="utf-8").splitlines():
            with contextlib.suppress(ValueError, AttributeError):
                line = json.loads(row)
                if line.get("route") == "unattended":
                    found = float(line["at"])
    return found


class Lock:
    """One run at a time in a clone (point 9)."""

    def __init__(self, common: Path) -> None:
        self.path = common / LOCK
        self.held = False
        self.said: str | None = None

    def take(self, now: float) -> str | None:
        """Take the lock, or say why not. A stale lock is taken over and said."""
        body = {"pid": os.getpid(), "host": socket.gethostname(), "started": now}
        try:
            handle = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        except FileExistsError:
            stale = self._stale(now)
            if stale is None:
                return "another cleanup holds the clone's lock"
            self.said = f"took over a stale lock: {stale}"
            _write_json(self.path, body)
            self.held = True
            return None
        except OSError as exc:
            return f"the lock cannot be written: {exc.strerror or exc}"
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            out.write(json.dumps(body))
        self.held = True
        return None

    def _stale(self, now: float) -> str | None:
        try:
            held = cast(dict[str, Any], _read_json(self.path))
        except (OSError, ValueError):
            return "it cannot be read"
        started = float(held.get("started", 0) or 0)
        if now - started > LOCK_SECONDS:
            return "it is older than one hour"
        if held.get("host") == socket.gethostname():
            pid = int(held.get("pid", 0) or 0)
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                return f"no process {pid} runs on this machine"
            except (PermissionError, OSError):
                return None
        return None

    def release(self) -> None:
        if self.held:
            with contextlib.suppress(OSError):
                self.path.unlink()
            self.held = False


def _place(common: Path) -> str | None:
    with contextlib.suppress(OSError, ValueError, AttributeError):
        return cast(str | None, _read_json(common / PLACE).get("last"))
    return None


def _set_place(common: Path, name: str) -> None:
    with contextlib.suppress(OSError):
        _write_json(common / PLACE, {"last": name})


def _removing(common: Path) -> str | None:
    with contextlib.suppress(OSError, ValueError, AttributeError):
        return cast(str | None, _read_json(common / REMOVING).get("worktree"))
    return None


# ---- removing ------------------------------------------------------------------------------


@dataclass
class Removed:
    """What one item's removal came to: removed, with its size and parked reference,
    or kept, with why."""

    item: str
    removed: bool
    size: int = 0
    parked: str | None = None
    why: str = ""
    kind: str = ""


def remove_worktree(
    reading: usage.Reading,
    tree: usage.Worktree,
    clearance: session_guard.Clearance,
    *,
    set_aside: frozenset[str] = frozenset(),
) -> Removed:
    """Park the worktree, empty its workspace, check the copy, and have git remove it
    (point 5's order). Anything that fails keeps it, its parked copy kept too."""
    common = reading.common
    runtime = [rel for rel, _ in tree.disposed.park_runtime]
    _write_json(common / REMOVING, {"worktree": tree.name, "at": reading.now})
    try:
        copy = parking.park(tree, runtime, reading.now)
    except parking.ParkingFailed as exc:
        _clear_removing(common)
        return Removed(tree.name, False, why=f"its parking failed: {exc}")
    emptied = _empty_workspace(reading, tree, clearance, set_aside)
    if emptied is not None:
        _clear_removing(common)
        return Removed(tree.name, False, parked=copy.ref, why=emptied)
    if not parking.matches(tree, runtime, copy):
        _clear_removing(common)
        return Removed(
            tree.name, False, parked=copy.ref, why="it changed after it was parked; kept"
        )
    if usage.LOCKED in set_aside:
        usage.git(reading.main, "worktree", "unlock", str(tree.path))
    done = usage.git(reading.main, "worktree", "remove", "--force", str(tree.path))
    if done.returncode != 0:
        _clear_removing(common)
        return Removed(tree.name, False, parked=copy.ref, why=f"git refused: {done.stderr.strip()}")
    _clear_removing(common)
    if tree.branch is not None and tree.branch in reading.records:
        merged_heads.delete(reading.main, tree.branch, reading.records[tree.branch].head)
    return Removed(tree.name, True, size=tree.size, parked=copy.ref)


def _clear_removing(common: Path) -> None:
    with contextlib.suppress(OSError):
        (common / REMOVING).unlink()


def _empty_workspace(
    reading: usage.Reading,
    tree: usage.Worktree,
    clearance: session_guard.Clearance,
    set_aside: frozenset[str],
) -> str | None:
    """Delete each entry of the worktree's workspace through the removal command's
    tests, save what a keep set aside by name lets go with the worktree; why not."""
    lets_go = (usage.LASTING in set_aside, usage.MARKED in set_aside)
    paths: list[str] = []
    for entry in tree.entries:
        if (entry.lasting is not None and lets_go[0]) or (entry.marked and lets_go[1]):
            continue
        paths.append(str(entry.path))
    if not paths:
        return None
    plan = workspace_remove.plan(paths, cwd=reading.main, root=clearance.directory)
    if plan.refused:
        held = plan.refused[0]
        return f"its workspace's {held.given} was refused: {held.why}"
    outcome = workspace_remove.remove(plan, clearance)
    if outcome.stopped:
        return f"emptying its workspace stopped: {outcome.stopped[0].why}"
    return None


def remove_entry(
    reading: usage.Reading, entry: usage.Entry, clearance: session_guard.Clearance
) -> Removed:
    """Delete one workspace entry through the removal command's tests."""
    plan = workspace_remove.plan([str(entry.path)], cwd=reading.main, root=clearance.directory)
    if plan.refused:
        return Removed(entry.item, False, why=plan.refused[0].why)
    outcome = workspace_remove.remove(plan, clearance)
    if outcome.stopped:
        return Removed(entry.item, False, why=outcome.stopped[0].why)
    return Removed(entry.item, True, size=entry.size)


# ---- the unattended run (point 9) ----------------------------------------------------------


@dataclass
class Run:
    """What an unattended run did and says."""

    removed_worktrees: list[Removed] = field(default_factory=lambda: [])
    removed_entries: list[Removed] = field(default_factory=lambda: [])
    removed_parked: list[str] = field(default_factory=lambda: [])
    kept: list[Removed] = field(default_factory=lambda: [])
    said: list[str] = field(default_factory=lambda: [])
    words: list[str] = field(default_factory=lambda: [])
    warning: list[str] = field(default_factory=lambda: [])
    consents: list[str] = field(default_factory=lambda: [])
    armed: list[str] = field(default_factory=lambda: [])
    half_removed: list[str] = field(default_factory=lambda: [])
    nothing_because: str | None = None

    def line(self) -> str:
        """The run's one line (point 9)."""
        if self.nothing_because is not None:
            return f"cleanup: removed nothing — {self.nothing_because}"
        worktrees = len(self.removed_worktrees)
        entries = len(self.removed_entries)
        parts = [
            f"removed {worktrees} worktree{'s' if worktrees != 1 else ''} "
            f"({usage.human(sum(r.size for r in self.removed_worktrees))}, parked)",
            f"{entries} workspace entr{'ies' if entries != 1 else 'y'} untouched for 14 days "
            f"({usage.human(sum(r.size for r in self.removed_entries))})",
        ]
        line = f"cleanup: {parts[0]} and {parts[1]}"
        if self.kept:
            shown = ", ".join(f"{k.why}: {k.item}" for k in self.kept[:3])
            more = f" and {len(self.kept) - 3} more" if len(self.kept) > 3 else ""
            plural = "s" if len(self.kept) != 1 else ""
            line += f"; kept {len(self.kept)} worktree{plural} ({shown}{more})"
        if self.half_removed:
            line += f"; half-removed: {', '.join(self.half_removed)}"
        return line

    def as_json(self) -> dict[str, Any]:
        return {
            "schema_version": USAGE_VERSION,
            "line": self.line(),
            "nothing_because": self.nothing_because,
            "consents": self.consents,
            "armed": self.armed,
            "removed": [r.__dict__ for r in self.removed_worktrees + self.removed_entries],
            "removed_parked": self.removed_parked,
            "kept": [r.__dict__ for r in self.kept],
            "half_removed": self.half_removed,
            "said": self.said,
            "words": self.words,
            "warning": self.warning,
        }


def _cheap_latest(tree: usage.Worktree) -> float:
    """A worktree's order in a bounded run before it is walked: the latest of its
    folder's and its git index's and HEAD's times."""
    latest = 0.0
    for path in (tree.path, tree.gitdir / "index", tree.gitdir / "HEAD"):
        with contextlib.suppress(OSError):
            info = os.lstat(path)
            latest = max(latest, info.st_mtime, info.st_ctime)
    return latest


def run_unattended(
    start: Path, *, now: float | None = None, clock: Callable[[], float] = time.monotonic
) -> Run:
    """Remove what the consents cover, with no question; measure and warn (point 9)."""
    run = Run()
    moment = time.time() if now is None else now
    began = clock()
    root = usage.checkout_of(start) or start
    common = usage.common_dir(root)
    if common is None:
        run.nothing_because = f"{root} lies in no git repository"
        return run
    passage = session_guard.clear(root, confirmed=False, interactive=False)
    if isinstance(passage, session_guard.Refusal):
        run.nothing_because = (
            f"the cross-repository guard would ask ({passage.comparison.reason}), and nobody "
            "is there to answer"
        )
        return run
    blocked = writable(common)
    if blocked is not None:
        run.nothing_because = blocked
        return run
    lock = Lock(common)
    refused = lock.take(moment)
    if refused is not None:
        run.nothing_because = refused
        return run
    try:
        _unattended(run, root, common, passage, moment, began, clock)
        log(
            common,
            {
                "route": "unattended",
                "removed": [
                    {"item": r.item, "size": r.size, "parked": r.parked}
                    for r in run.removed_worktrees + run.removed_entries
                ],
                "removed_parked": run.removed_parked,
                "listing": LISTING,
            },
            now=moment,
        )
    finally:
        lock.release()
    if lock.said:
        run.said.append(lock.said)
    return run


def _arm(run: Run, common: Path, consents: Consents) -> frozenset[str]:
    """The kinds this run may remove: consented, shown in this clone at its words,
    and the default branch read at another commit since (point 8)."""
    run.consents = sorted(consents.kinds)
    if consents.problem is not None:
        run.said.append(f"no standing consent is read: {consents.problem}")
    if not consents.kinds:
        return frozenset()
    mark = read_mark(common)
    if isinstance(mark, str):
        run.said.append(f"no consent is acted on: {mark}")
        return frozenset()
    armed: set[str] = set()
    changed = False
    for kind in sorted(consents.kinds):
        entry = mark.entry(kind)
        if entry.get("refused"):
            run.said.append(f"{kind} is stopped in this clone (`pkit workspace resume {kind}`)")
            continue
        if entry.get("words") != WORDS_VERSION:
            entry["words"] = WORDS_VERSION
            entry["commit"] = consents.commit
            run.words.append(words(kind))
            changed = True
            continue
        if entry.get("commit") == consents.commit:
            run.said.append(f"{kind} waits for the next landing after its words were shown")
            continue
        armed.add(kind)
    if changed:
        try:
            write_mark(common, mark)
        except OSError as exc:
            run.said.append(f"the mark could not be written ({exc}), so nothing is removed")
            run.words.clear()
            return frozenset()
    run.armed = sorted(armed)
    return frozenset(armed)


def _unattended(
    run: Run,
    root: Path,
    common: Path,
    passage: session_guard.Clearance,
    moment: float,
    began: float,
    clock: Callable[[], float],
) -> None:
    consents = read_consents(root)
    armed = _arm(run, common, consents)
    branch = db.resolve(root, standing=True)
    reading = usage.prepare(
        root,
        default_branch=branch.name if branch.commit else None,
        default_commit=branch.commit,
        default_problem=branch.problem,
        now=moment,
    )
    judge = usage.Judge(reading, protected(root))

    def late() -> bool:
        return clock() - began >= RUN_SECONDS

    worktree_kinds = armed & {FINISHED, UNTOUCHED}
    if worktree_kinds:
        _expire(run, reading, moment)
    half = _removing(common)
    if half is not None:
        run.half_removed.append(half)
    order = sorted(reading.worktrees, key=_cheap_latest)
    after = _place(common)
    if after is not None and any(t.name == after for t in order):
        index = next(i for i, t in enumerate(order) if t.name == after) + 1
        order = order[index:] + order[:index]
    for tree in order:
        if late():
            break
        judge.worktree(tree)
        _set_place(common, tree.name)
        if tree.name == half or not tree.exists:
            continue
        kind = _covered(tree, worktree_kinds, moment)
        if kind is None:
            continue
        if tree.keeps:
            run.kept.append(Removed(tree.name, False, why=tree.keeps[0].kind, kind=kind))
            continue
        # Judging a large worktree may itself outlast the bound (point 9).
        if late():
            break
        removed = remove_worktree(reading, tree, passage)
        removed.kind = kind
        (run.removed_worktrees if removed.removed else run.kept).append(removed)
    judge.main()
    if OLD in armed:
        for entry in _candidate_entries(reading, run):
            if late():
                break
            if entry.old(moment) and not entry.keeps(moment):
                removed = remove_entry(reading, entry, passage)
                if removed.removed:
                    run.removed_entries.append(removed)
    measure(reading, run.removed_worktrees, run.removed_entries)
    run.warning = warning(root, common)
    if run.warning:
        # The warning is a listing the person may name items from (point 5).
        record_listing(reading)


def _covered(tree: usage.Worktree, kinds: frozenset[str], now: float) -> str | None:
    """The consented kind that covers removing `tree`, or None."""
    if FINISHED in kinds and tree.finished is not None:
        return FINISHED
    if UNTOUCHED in kinds and tree.untouched(now):
        return UNTOUCHED
    return None


def _candidate_entries(reading: usage.Reading, run: Run) -> list[usage.Entry]:
    """The entries of the main checkout's workspace and of every worktree not removed,
    oldest first."""
    gone = {r.item for r in run.removed_worktrees}
    entries = list(reading.entries)
    for tree in reading.worktrees:
        if tree.name not in gone and tree.name in reading.measured:
            entries.extend(tree.entries)
    return sorted(entries, key=lambda e: e.latest or 0.0)


def _expire(run: Run, reading: usage.Reading, now: float) -> None:
    """Delete parked copies past 90 days whose commit a branch or a remote-tracking
    reference reaches, and merged heads' records past 90 days (points 2 and 11)."""
    for copy in reading.parked:
        if copy.expired(now) and copy.reached and parking.drop(reading.main, copy.ref):
            run.removed_parked.append(copy.item)
    for record in reading.records.values():
        if record.recorded_at is not None and now - record.recorded_at >= usage.KEPT_SECONDS:
            merged_heads.delete(reading.main, record.branch, record.head)


def protected(root: Path) -> list[Path]:
    """The checkout the command runs in and the session's, which no route removes."""
    found = [root]
    anchor = session_guard.session_anchor()
    if anchor:
        checkout = usage.checkout_of(Path(anchor))
        if checkout is not None:
            found.append(checkout)
    return found


# ---- measuring and warning (point 12) ------------------------------------------------------


def measure(
    reading: usage.Reading,
    removed_worktrees: Iterable[Removed] = (),
    removed_entries: Iterable[Removed] = (),
) -> None:
    """Record each checkout this run measured, keeping the earlier measure of those it
    did not, and the listing's lines, in `pkit-usage.json`."""
    path = reading.common / USAGE
    previous: dict[str, Any] = {}
    with contextlib.suppress(OSError, ValueError):
        found = _read_json(path)
        if (
            isinstance(found, dict)
            and cast(dict[str, Any], found).get("schema_version") == USAGE_VERSION
        ):
            previous = cast(dict[str, Any], found)
    checkouts: dict[str, Any] = dict(previous.get("checkouts") or {})
    gone = {r.item for r in removed_worktrees if r.removed}
    gone_entries = {r.item for r in removed_entries if r.removed}
    registered = {t.name for t in reading.worktrees if t.exists}
    for name in list(checkouts):
        if name != "." and (name in gone or name not in registered):
            del checkouts[name]
    lines: dict[str, Any] = dict(previous.get("lines") or {})
    for name in list(lines):
        if name not in checkouts or name in gone:
            del lines[name]
    for tree in reading.worktrees:
        if tree.name in reading.measured and tree.exists and tree.name not in gone:
            checkouts[tree.name] = {
                "size": tree.size,
                "rebuildable": tree.rebuildable,
                "measured_at": reading.now,
            }
            lines[tree.name] = _line_document(tree, reading.now)
    if "." in reading.measured:
        checkouts["."] = {
            "size": sum(e.size for e in reading.entries if e.item not in gone_entries),
            "rebuildable": 0,
            "measured_at": reading.now,
        }
    unmeasured = registered - {name for name in checkouts if name != "."}
    entries = {
        e.item: _entry_document(e, reading.now)
        for e in reading.entries
        if e.item not in gone_entries
    }
    document = {
        "schema_version": USAGE_VERSION,
        "measured_at": reading.now,
        "checkouts": checkouts,
        "lines": lines,
        "entries": entries,
        "at_least": bool(unmeasured) or "." not in checkouts,
    }
    with contextlib.suppress(OSError):
        _write_json(path, document)


def _line_document(tree: usage.Worktree, now: float) -> dict[str, Any]:
    return {
        "name": tree.name,
        "branch": tree.branch,
        "size": tree.size,
        "age_days": tree.age_days(now),
        "state": _state_token(tree.state),
        "safe": not tree.keeps,
        "keeps": sorted(tree.keep_kinds()),
    }


def _entry_document(entry: usage.Entry, now: float) -> dict[str, Any]:
    return {
        "name": entry.name,
        "checkout": entry.checkout,
        "size": entry.size,
        "age_days": entry.age_days(now),
        "safe": not entry.keeps(now),
        "keeps": sorted(k.kind for k in entry.keeps(now)),
    }


#: The branch states a line names, as tokens the start hook renders by itself.
STATE_TOKENS = (
    "merged",
    "never pushed",
    "pushed, up to date",
    "pushed",
    "deleted on the remote",
    "no branch",
)


def _state_token(state: str) -> str:
    for token in STATE_TOKENS:
        if state.startswith(token):
            return token
    return "unknown"


def read_usage(common: Path) -> dict[str, Any] | None:
    with contextlib.suppress(OSError, ValueError):
        found = _read_json(common / USAGE)
        if (
            isinstance(found, dict)
            and cast(dict[str, Any], found).get("schema_version") == USAGE_VERSION
        ):
            return cast(dict[str, Any], found)
    return None


def total_of(document: Mapping[str, Any]) -> tuple[int, int]:
    """The recorded total and the part in rebuildable folders."""
    checkouts = cast(Mapping[str, Any], document.get("checkouts") or {})
    sizes = [cast(Mapping[str, Any], c) for c in checkouts.values() if isinstance(c, Mapping)]
    total = sum(int(c.get("size", 0)) for c in sizes)
    rebuilt = sum(int(c.get("rebuildable", 0)) for c in sizes)
    return total, rebuilt


def warning(root: Path, common: Path) -> list[str]:
    """The warning where the recorded total passes the limit, else nothing (point 12)."""
    document = read_usage(common)
    if document is None:
        return []
    limit, written = space_limit(root)
    return warning_lines(document, limit, written)


def warning_lines(document: Mapping[str, Any], limit: int, written: str) -> list[str]:
    """The warning's lines from a measurement: the total against the limit, the part in
    rebuildable folders, the ten largest items that look safe to remove sooner and how
    many more, then the five largest held, with their keeps."""
    total, rebuilt = total_of(document)
    if total <= limit:
        return []
    at_least = "at least " if document.get("at_least") else ""
    out = [
        f"The clone's worktrees and agent workspace take {at_least}{usage.human(total)}, past "
        f"the limit of {written} (cleanup.space-limit); {usage.human(rebuilt)} of it lies in "
        "folders a tool rebuilds, and where the platform shares blocks, removing those frees "
        "less than they show."
    ]
    items: list[dict[str, Any]] = []
    for line in cast(Mapping[str, Any], document.get("lines") or {}).values():
        if isinstance(line, Mapping):
            items.append({"kind": "worktree", **cast(Mapping[str, Any], line)})
    for entry in cast(Mapping[str, Any], document.get("entries") or {}).values():
        if isinstance(entry, Mapping):
            items.append({"kind": "entry", **cast(Mapping[str, Any], entry)})
    safe = sorted((i for i in items if i.get("safe")), key=lambda i: -int(i.get("size", 0)))
    held = sorted((i for i in items if not i.get("safe")), key=lambda i: -int(i.get("size", 0)))
    if safe:
        out.append("Looks safe to remove sooner, largest first:")
        out += [f"  {_item_line(i)}" for i in safe[:SAFE_SHOWN]]
        rest = safe[SAFE_SHOWN:]
        if rest:
            out.append(
                f"  and {len(rest)} more ({usage.human(sum(int(i.get('size', 0)) for i in rest))})"
            )
    if held:
        out.append("The largest items held, with what holds them:")
        out += [f"  {_item_line(i)} — held by {_keeps_of(i)}" for i in held[:HELD_SHOWN]]
    out.append(
        "List again with `pkit workspace clean` before removing anything, and remove only the "
        "items the person names, a branch or a keep only where the person names it."
    )
    return out


def _keeps_of(item: Mapping[str, Any]) -> str:
    keeps = item.get("keeps")
    if not isinstance(keeps, list):
        return "a keep not recorded"
    return ", ".join(str(k) for k in cast(list[object], keeps))


def _item_line(item: Mapping[str, Any]) -> str:
    size = usage.human(int(item.get("size", 0)))
    age = item.get("age_days")
    days = f"{age} days" if isinstance(age, int) else "age unknown"
    if item.get("kind") == "entry":
        return f"entry {item.get('checkout')}/{item.get('name')!r}: {size}, {days}"
    branch = item.get("branch")
    on = f"branch {branch!r}" if isinstance(branch, str) else "no branch"
    return f"worktree {item.get('name')!r} ({on}, {item.get('state')}): {size}, {days}"


# ---- the listing and the route on the person's word (point 5) -----------------------------


def listing_items(reading: usage.Reading) -> dict[str, list[str]]:
    """Every item a call may name, with the keeps the listing showed for it."""
    items: dict[str, list[str]] = {}
    for tree in reading.worktrees:
        if not tree.exists:
            items[f"record:{tree.name}"] = []
        elif tree.name in reading.measured:
            items[tree.item] = sorted(tree.keep_kinds())
            for entry in tree.entries:
                items[entry.item] = sorted(k.kind for k in entry.keeps(reading.now))
    for entry in reading.entries:
        items[entry.item] = sorted(k.kind for k in entry.keeps(reading.now))
    for copy in reading.parked:
        items[copy.item] = []
    return items


def record_listing(reading: usage.Reading) -> None:
    """Record the listing the backbone printed, which a named call is held to."""
    with contextlib.suppress(OSError):
        _write_json(
            reading.common / LISTING,
            {"schema_version": 1, "written_at": reading.now, "items": listing_items(reading)},
        )


def read_listing(common: Path, now: float) -> dict[str, list[str]] | str:
    """The latest listing's items, or why a call may name nothing from it."""
    try:
        document = cast(dict[str, Any], _read_json(common / LISTING))
    except (OSError, ValueError) as exc:
        return f"no listing can be read ({exc}); list first with `pkit workspace clean`"
    written = document.get("written_at")
    if not isinstance(written, (int, float)) or now - float(written) > LISTING_SECONDS:
        return (
            "the latest listing is more than 24 hours old; list again with `pkit workspace clean`"
        )
    items = document.get("items")
    if not isinstance(items, dict):
        return "the latest listing holds no items; list again with `pkit workspace clean`"
    return {
        str(k): [str(x) for x in cast(list[Any], v)] for k, v in cast(dict[str, Any], items).items()
    }


@dataclass
class Named:
    """What a call on the person's word did."""

    removed: list[Removed] = field(default_factory=lambda: [])
    kept: list[Removed] = field(default_factory=lambda: [])
    branches: list[str] = field(default_factory=lambda: [])
    refused: list[str] = field(default_factory=lambda: [])


def run_named(
    start: Path,
    items: Sequence[str],
    *,
    set_aside: Mapping[str, Sequence[str]],
    delete_branches: Sequence[str],
    clearance: session_guard.Clearance,
    now: float | None = None,
) -> Named:
    """Remove the items named, each shown by a listing within 24 hours, every keep
    holding save those named for it, a worktree parked first (point 5)."""
    named = Named()
    moment = time.time() if now is None else now
    root = clearance.directory
    common = _common(root)
    listing = read_listing(common, moment)
    if isinstance(listing, str):
        named.refused.append(listing)
        return named
    for item in items:
        if item not in listing:
            named.refused.append(f"{item}: the latest listing did not show it")
    for item, keeps in set_aside.items():
        for keep in keeps:
            if keep not in usage.SETTABLE:
                named.refused.append(f"{item}: the keep {keep!r} is never set aside")
            elif keep not in listing.get(item, []):
                named.refused.append(f"{item}: the listing did not show {keep!r} for it")
    if named.refused:
        return named
    blocked = writable(common)
    if blocked is not None:
        named.refused.append(blocked)
        return named
    branch = db.resolve(root, standing=True)
    reading = usage.prepare(
        root,
        default_branch=branch.name if branch.commit else None,
        default_commit=branch.commit,
        default_problem=branch.problem,
        now=moment,
    )
    judge = usage.Judge(reading, protected(root))
    wanted_trees = {i for i in items if ":" not in i}
    wanted_trees |= {i.split(":", 1)[1].split("/", 1)[0] for i in items if i.startswith("entry:")}
    for tree in reading.worktrees:
        if tree.name in wanted_trees:
            judge.worktree(tree)
    judge.main()
    removed_branches: dict[str, str] = {}
    for item in items:
        aside = frozenset(set_aside.get(item, ()))
        outcome = _named_item(reading, item, aside, clearance, moment)
        (named.removed if outcome.removed else named.kept).append(outcome)
        tree = reading.worktree(item)
        if outcome.removed and tree is not None and tree.branch:
            removed_branches[tree.branch] = tree.name
    for branch_name in delete_branches:
        if branch_name not in removed_branches:
            named.kept.append(
                Removed(
                    f"branch:{branch_name}", False, why="its worktree was not removed in this call"
                )
            )
            continue
        done = usage.git(reading.main, "branch", "-D", "--", branch_name)
        if done.returncode == 0:
            named.branches.append(branch_name)
        else:
            named.kept.append(Removed(f"branch:{branch_name}", False, why=done.stderr.strip()))
    log(
        common,
        {
            "route": "named",
            "removed": [
                {"item": r.item, "size": r.size, "parked": r.parked} for r in named.removed
            ],
            "set_aside": {k: list(v) for k, v in set_aside.items()},
            "branches": named.branches,
            "listing": LISTING,
        },
        now=moment,
    )
    return named


def _named_item(
    reading: usage.Reading,
    item: str,
    aside: frozenset[str],
    clearance: session_guard.Clearance,
    now: float,
) -> Removed:
    """Test one named item again and remove it, or say why it is kept."""
    if item.startswith("parked:"):
        copy = next((p for p in reading.parked if p.item == item), None)
        if copy is None or not parking.drop(reading.main, copy.ref):
            return Removed(item, False, why="it is gone, or git refused")
        return Removed(item, True, size=copy.size)
    if item.startswith("record:"):
        return _drop_record(reading, item.removeprefix("record:"))
    if item.startswith("entry:"):
        entry = _find_entry(reading, item)
        if entry is None:
            return Removed(item, False, why="it is gone")
        # Of an entry, the word sets aside its age and a keep-marker named for it, and
        # never a capability's lasting state, which the removal's tests refuse too.
        holding = [
            k for k in entry.keeps(now) if not (k.kind == usage.MARKED and usage.MARKED in aside)
        ]
        if holding:
            return Removed(item, False, why=f"{holding[0].kind}: {holding[0].why}")
        return remove_entry(reading, entry, clearance)
    tree = reading.worktree(item)
    if tree is None or not tree.exists:
        return Removed(
            item,
            False,
            why=(
                "no worktree of that name stands; name `record:<name>` for a record whose "
                "folder is gone"
            ),
        )
    holding = [k for k in tree.keeps if k.kind not in aside or not k.settable]
    if holding:
        return Removed(item, False, why=f"{holding[0].kind}: {holding[0].why}")
    return remove_worktree(reading, tree, clearance, set_aside=aside)


def _find_entry(reading: usage.Reading, item: str) -> usage.Entry | None:
    for entry in reading.entries:
        if entry.item == item:
            return entry
    for tree in reading.worktrees:
        for entry in tree.entries:
            if entry.item == item:
                return entry
    return None


def _drop_record(reading: usage.Reading, name: str) -> Removed:
    """Remove git's record of a worktree whose folder is gone, alone: never a bare
    `git worktree prune` (point 5)."""
    item = f"record:{name}"
    tree = reading.worktree(name)
    if tree is None or tree.exists or os.path.lexists(tree.path):
        return Removed(item, False, why="its folder is there")
    if (tree.gitdir / "locked").exists():
        return Removed(item, False, why="git's lock is on it")
    head = tree.head
    if tree.branch is not None:
        head = (
            usage.git(
                reading.main, "rev-parse", "--verify", "--quiet", f"refs/heads/{tree.branch}"
            ).stdout.strip()
            or None
        )
    if tree.branch is None and head is not None:
        reached = usage.git(
            reading.main,
            "for-each-ref",
            "--count=1",
            "--contains",
            head,
            "refs/heads",
            "refs/tags",
            "refs/remotes",
        ).stdout.strip()
        if not reached:
            return Removed(item, False, why="its HEAD is reached by no other reference")
    try:
        shutil.rmtree(tree.gitdir)
    except OSError as exc:
        return Removed(item, False, why=f"its record could not be removed: {exc.strerror or exc}")
    return Removed(item, True)


# ---- a lander's run ------------------------------------------------------------------------


def run_for_lander(start: Path, *, seconds: float = LANDER_SECONDS) -> list[str]:
    """Run the unattended cleanup at a landing's end, in this process, and say what it
    said: its words where it showed them, its line and its warning. The lander waits up
    to `seconds`, then stops waiting and leaves the run to finish, never stopping it.
    Any outcome is lines, never an exception: it never fails the landing (point 9)."""
    import threading

    result: list[Run] = []
    failure: list[BaseException] = []

    def work() -> None:
        try:
            result.append(run_unattended(start))
        except BaseException as exc:  # reported as a warning line, never raised
            failure.append(exc)

    worker = threading.Thread(target=work, name="pkit-cleanup", daemon=False)
    worker.start()
    worker.join(seconds)
    if worker.is_alive():
        return [
            f"[warn] the clone's cleanup did not end within {seconds:g} s; it goes on "
            "and finishes by itself."
        ]
    if failure:
        return [f"[warn] the clone's cleanup failed: {failure[0]}"]
    run = result[0]
    return [*run.words, run.line(), *run.said, *run.warning]


# ---- the statistics ------------------------------------------------------------------------


def usage_lines(reading: usage.Reading, root: Path) -> list[str]:
    """The statistics, largest first (point 1)."""
    now = reading.now
    limit, written = space_limit(root)
    total = reading.total()
    out = [
        f"Total: {usage.human(total)} of {written} (cleanup.space-limit), "
        f"{usage.human(reading.rebuildable())} in folders a tool rebuilds"
    ]
    if total > limit:
        out.append("  past the limit")
    for tree in sorted(reading.worktrees, key=lambda t: -t.size):
        out.append(_tree_line(tree, now))
        for keep in tree.keeps:
            files = ", ".join(f"{p} ({usage.human(s)})" if s else p for p, s in keep.files[:5])
            set_aside = " — may be set aside by name" if keep.settable else ""
            out.append(
                f"    kept: {keep.kind}: {keep.why}{': ' + files if files else ''}{set_aside}"
            )
    entries = list(reading.entries)
    for tree in reading.worktrees:
        if tree.keeps:
            entries += tree.entries
    for entry in sorted(entries, key=lambda e: -e.size):
        keeps = entry.keeps(now)
        age = entry.age_days(now)
        status = ", ".join(k.kind for k in keeps) or (
            "untouched for 14 days" if entry.old(now) else "in use"
        )
        out.append(f"  {entry.item}: {usage.human(entry.size)}, {age} days, {status}")
    for copy in sorted(reading.parked, key=lambda p: p.time):
        past = " (past its 90 days)" if copy.expired(now) else ""
        out.append(f"  {copy.item}: {usage.human(copy.size)} parked{past}")
    return out


def _tree_line(tree: usage.Worktree, now: float) -> str:
    if not tree.exists:
        return (
            f"  {tree.name}: its folder is gone; name `record:{tree.name}` to remove git's record"
        )
    finished = (
        f"finished ({tree.finished})" if tree.finished else f"not finished: {tree.unfinished}"
    )
    branch = f"branch {tree.branch!r}" if tree.branch else "no branch"
    safe = "" if tree.keeps else " — looks safe to remove"
    return (
        f"  {tree.name} ({branch}, {tree.state}): {usage.human(tree.size)}, "
        f"{tree.age_days(now)} days, {finished}{safe}"
    )


def consent_lines(root: Path, common: Path) -> list[str]:
    """For each kind, whether the project consents, and whether this clone has shown
    the words, armed or stopped it, and when the last unattended run was."""
    consents = read_consents(root)
    mark = read_mark(common)
    out: list[str] = []
    if consents.problem is not None:
        out.append(f"No standing consent is read: {consents.problem}")
    for kind in KINDS:
        given = kind in consents.kinds
        state = "not consented"
        if given and isinstance(mark, Mark):
            entry = mark.kinds.get(kind, {})
            if entry.get("refused"):
                state = "consented, stopped in this clone"
            elif entry.get("words") != WORDS_VERSION:
                state = "consented, its words not yet shown in this clone"
            elif entry.get("commit") == consents.commit:
                state = "consented, waiting for the next landing"
            else:
                state = "consented, armed"
        elif given:
            state = f"consented, but {mark}"
        out.append(f"{kind}: {state}")
    last = last_unattended(common)
    if last is None:
        out.append(
            "No unattended run has run in this clone; run `pkit workspace clean --unattended`."
        )
    else:
        days = int((time.time() - last) // 86400)
        out.append(f"Last unattended run: {days} days ago.")
        if days >= 14:
            out.append("None ran in the last 14 days; run `pkit workspace clean --unattended`.")
    half = _removing(common)
    if half is not None:
        out.append(f"Half-removed: {half}; name it to finish its removal.")
    out.append(
        "A new session's start does not warn of the size limit here: its hook runs only "
        "from the installed release's copy (ADR-095), which this clone does not have; the "
        "landing's warning stands alone."
    )
    return out


def usage_document(reading: usage.Reading, root: Path) -> dict[str, Any]:
    """The statistics as a document (ADR-097): each item's name, size, age, keeps and
    branch, and the total against the limit."""
    now = reading.now
    limit, written = space_limit(root)
    entries = list(reading.entries)
    for tree in reading.worktrees:
        if tree.keeps:
            entries += tree.entries
    return {
        "schema_version": USAGE_VERSION,
        "total": reading.total(),
        "rebuildable": reading.rebuildable(),
        "limit": limit,
        "limit_written": written,
        "past_limit": reading.total() > limit,
        "worktrees": [
            {
                "item": tree.item,
                "path": str(tree.path),
                "exists": tree.exists,
                "branch": tree.branch,
                "state": tree.state,
                "size": tree.size,
                "rebuildable": tree.rebuildable,
                "age_days": tree.age_days(now),
                "finished": tree.finished,
                "unfinished": tree.unfinished,
                "untouched": tree.untouched(now),
                "keeps": [keep.as_json() for keep in tree.keeps],
            }
            for tree in reading.worktrees
        ],
        "entries": [
            {
                "item": entry.item,
                "size": entry.size,
                "age_days": entry.age_days(now),
                "old": entry.old(now),
                "keeps": [keep.as_json() for keep in entry.keeps(now)],
            }
            for entry in entries
        ],
        "parked": [
            {
                "item": copy.item,
                "ref": copy.ref,
                "size": copy.size,
                "stood_on": copy.stood_on,
                "expired": copy.expired(now),
            }
            for copy in reading.parked
        ],
    }


def named_document(named: Named) -> dict[str, Any]:
    return {
        "schema_version": USAGE_VERSION,
        "refused": named.refused,
        "removed": [r.__dict__ for r in named.removed],
        "kept": [r.__dict__ for r in named.kept],
        "branches_deleted": named.branches,
    }


def parse_items(tokens: Sequence[str]) -> tuple[list[str], dict[str, list[str]]]:
    """The items a call names and the keeps set aside for each: `<item> --set-aside
    <keep>`, each option binding to the item before it (point 5)."""
    items: list[str] = []
    aside: dict[str, list[str]] = {}
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token == "--set-aside":
            if not items or index + 1 >= len(tokens):
                raise CleanupRefused("--set-aside takes a keep and follows the item it is for")
            aside.setdefault(items[-1], []).append(tokens[index + 1])
            index += 2
            continue
        if token.startswith("--set-aside="):
            if not items:
                raise CleanupRefused("--set-aside follows the item it is for")
            aside.setdefault(items[-1], []).append(token.split("=", 1)[1])
        elif token.startswith("-"):
            raise CleanupRefused(f"no such option: {token}")
        else:
            items.append(token)
        index += 1
    return items, aside
