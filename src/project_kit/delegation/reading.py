"""The setting a run acts on (ADR-126 points 2 and 3): the default branch's, as its tip
holds it, with what a checkout or the person's word lowers, and who fills each role."""

from __future__ import annotations

import tempfile
from collections.abc import Collection, Generator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from project_kit import agent_definitions, workspace_usage
from project_kit import default_branch as db
from project_kit import friction_discovery as fd
from project_kit.decisions_landing import NoAnswer
from project_kit.delegation.setting import (
    BLOCK,
    NOTHING_SET,
    Fault,
    Level,
    Setting,
    Stops,
    friction_delegate,
    is_near_miss,
    read_block,
)
from project_kit.friction_git import SHORT, CommitTree, FrictionCheckError, commit_of, run_git
from project_kit.project_config import PROJECT_CONFIG_RELPATH

_CONFIG = PROJECT_CONFIG_RELPATH.as_posix()

#: Where a lowering came from.
CHECKOUT = "checkout"
WORD = "word"


@dataclass(frozen=True)
class Role:
    """An agent the setting names for a role, and why it fills none, where it does not."""

    name: str
    unfilled: str | None = None


@dataclass(frozen=True)
class Lowering:
    """A setting that counts beside the tip's only where it is lower."""

    source: str  # `CHECKOUT` or `WORD`
    setting: Setting
    place: str | None = None  # the checkout's folder
    faults: tuple[Fault, ...] = ()  # why the checkout's reads ask


@dataclass(frozen=True)
class Reading:
    branch: db.DefaultBranch
    setting: Setting = NOTHING_SET
    faults: tuple[Fault, ...] = ()  # why everything reads ask, where it does
    lowerings: tuple[Lowering, ...] = ()
    delegate: Role | None = None
    merge_reviewers: tuple[Role, ...] = ()
    friction_delegate: Any = None  # what the delegate's old place still holds

    @property
    def tip(self) -> str | None:
        return self.branch.commit

    @property
    def shared(self) -> bool:
        """Whether the tip is a remote's, which a merge needs (ADR-126 point 2)."""
        return self.branch.resolved == db.RESOLVED_REMOTE

    @property
    def level(self) -> Level:
        """The project's level, which a path no area matches takes."""
        return min([self.setting.level, *(low.setting.level for low in self.lowerings)])

    @property
    def stops(self) -> Stops:
        return min([self.setting.stops, *(low.setting.stops for low in self.lowerings)])

    def level_of(self, path: str) -> tuple[Level, str | None]:
        """The level `path` takes in this run, and the area that gives it, if one does."""
        found = [self.setting.level_of(path)]
        found += [low.setting.level_of(path) for low in self.lowerings]
        return min(found, key=lambda each: each[0])

    @property
    def deciding_delegate(self) -> str | None:
        role = self.delegate
        return role.name if role is not None and role.unfilled is None else None

    @property
    def no_delegate(self) -> str:
        """Why nobody decides as the delegate, where nobody does."""
        if self.delegate is not None:
            return f"the delegate {self.delegate.name!r} decides nothing: {self.delegate.unfilled}"
        if self.friction_delegate is not None:
            return (
                "the setting names no delegate, and `friction.delegate`, which still names "
                "one, no longer counts (COR-072 point 10)"
            )
        return "the setting names no delegate"

    @property
    def deciding_reviewers(self) -> tuple[str, ...]:
        return tuple(role.name for role in self.merge_reviewers if role.unfilled is None)


def read(root: Path, *, started_in: Path | None = None, lower: Sequence[str] = ()) -> Reading:
    """The setting for a run in the project at `root`. `started_in` is the checkout the
    run was started in, where that is another than `root`'s, and `lower` the person's word,
    each a level's or a step's. Raises `NoAnswer` where git fails or `started_in` is no checkout."""
    try:
        return _read(root, started_in or root, lower)
    except FrictionCheckError as exc:
        raise NoAnswer(exc.message) from exc


def _read(root: Path, started_in: Path, lower: Sequence[str]) -> Reading:
    branch = db.resolve_reviewed(root)
    if branch.commit is None:
        why = branch.problem or f"the default branch {branch.name!r} resolves to no commit."
        return Reading(branch, faults=(Fault("", why),))
    with CommitTree(root, branch.commit) as tree:
        tip = setting_at(root, tree)
        found = reading_of(root, tree, branch, tip)
    lowerings = [
        lowering
        for checkout in _checkouts(started_in)
        if (lowering := _lowered_in(checkout, branch.commit, tip)) is not None
    ]
    return replace(found, lowerings=(*lowerings, *(_by_word(word) for word in lower)))


def reading_of(
    root: Path, tree: fd.RepositoryTree, branch: db.DefaultBranch, state: SettingAt
) -> Reading:
    """The setting `state` that the files `tree` hold, with who fills each role there."""
    delegate, reviewers = _roles(root, tree, state)
    return Reading(
        branch,
        state.setting,
        state.faults,
        delegate=delegate,
        merge_reviewers=reviewers,
        friction_delegate=state.friction_delegate,
    )


# --- the configuration at a state ------------------------------------------------------


@dataclass(frozen=True)
class SettingAt:
    """What one state's configuration says of the delegation. `written` is the block and
    each key that may be it misspelt, so two states that agree there hold one setting."""

    text: bytes | None
    written: Mapping[str, Any] | None  # `None` where the file does not read
    setting: Setting = NOTHING_SET
    faults: tuple[Fault, ...] = ()
    friction_delegate: Any = None
    held: bool = True  # False where a file is there and gives no bytes, so nothing agrees

    @property
    def has_block(self) -> bool:
        return self.written is not None and BLOCK in self.written

    def agrees_with(self, other: SettingAt) -> bool:
        if not (self.held and other.held):
            return False
        if self.text == other.text:
            return True
        return self.written is not None and self.written == other.written


@dataclass(frozen=True)
class _OneFile:
    """A state that holds the configuration's bytes and nothing else, so a checkout's file
    is read by the one reading of a file at a state."""

    raw: bytes

    def files(self) -> Sequence[str]:
        return (_CONFIG,)

    def read_bytes(self, paths: Sequence[str]) -> Mapping[str, bytes | None]:
        return {path: self.raw if path == _CONFIG else None for path in paths}


def setting_at(root: Path, tree: fd.RepositoryTree) -> SettingAt:
    raw = tree.read_bytes([_CONFIG]).get(_CONFIG)
    try:
        config, unread = fd.read_mapping_at(root, tree, _CONFIG)
    except (TypeError, ValueError, KeyError) as exc:
        # The YAML library lets these through for a value it cannot build, as `!!int x`.
        config, unread = {}, f"does not parse as YAML ({type(exc).__name__})"
    if unread is not None:
        fault = Fault("", f"{_CONFIG} {unread}.")
        return SettingAt(raw, None, faults=(fault,), held=raw is not None)
    setting, faults = read_block(config)
    written = {key: value for key, value in config.items() if key == BLOCK or is_near_miss(key)}
    return SettingAt(raw, written, setting, faults, friction_delegate(config))


# --- the roles (point 3) ---------------------------------------------------------------

_MANIFEST = "manifest.yaml"


def _roles(
    root: Path, tree: fd.RepositoryTree, tip: SettingAt
) -> tuple[Role | None, tuple[Role, ...]]:
    """Who the tip's setting names, each with why it fills no role, where it fills none."""
    declared = tip.setting.declaration
    names = [name for name in (declared.delegate, *declared.merge_reviewers) if name is not None]
    if not names:
        return None, ()
    why = _unfilled_at(root, tree, names)
    delegate = None
    if declared.delegate is not None:
        said = why[declared.delegate]
        if tip.friction_delegate not in (None, declared.delegate):
            said = (
                f"`friction.delegate` still names {tip.friction_delegate!r}, so nobody decides "
                "as the delegate until a person removes one"
            )
        delegate = Role(declared.delegate, said)
    reviewers = tuple(
        Role(name, "it is the delegate" if name == declared.delegate else why[name])
        for name in declared.merge_reviewers
    )
    return delegate, reviewers


def _unfilled_at(
    root: Path, tree: fd.RepositoryTree, names: Collection[str]
) -> dict[str, str | None]:
    """Why each of `names` is no agent of the state `tree`, or `None` where it is one: the
    picker's answer in a stand-in root (ADR-087 point 2), by this project's own picker."""
    with stand_in_root(tree) as stand_in:
        return unfilled_in(stand_in, names, modules=root / ".pkit")


@contextmanager
def stand_in_root(tree: fd.RepositoryTree) -> Generator[Path]:
    """A temporary folder that holds what the picker reads of the state `tree`. Raises
    `NoAnswer` where none can be made."""
    wanted = [path for path in tree.files() if _in_stand_in(path)]
    try:
        with tempfile.TemporaryDirectory(prefix="pkit-delegation-") as folder:
            stand_in = Path(folder)
            for path, raw in tree.read_bytes(wanted).items():
                if raw is not None:
                    (stand_in / path).parent.mkdir(parents=True, exist_ok=True)
                    (stand_in / path).write_bytes(raw)
            yield stand_in
    except OSError as exc:
        raise NoAnswer(f"no stand-in root can be made: {exc}.") from exc


#: Where the files the picker reads lie, as patterns. `_in_stand_in` picks among them.
STAND_IN_FILES = (
    ".pkit/manifest.yaml",
    ".pkit/agents/**",
    ".pkit/capabilities/*/manifest.yaml",
    ".pkit/capabilities/*/project/manifest.yaml",
    ".pkit/capabilities/*/agents/**",
)


def _in_stand_in(path: str) -> bool:
    """Whether the picker reads `path`: the registry, a component's manifest or an agent's
    definition."""
    parts = path.split("/")
    if parts[0] != ".pkit" or len(parts) < 2:
        return False
    if parts[1:] == [_MANIFEST] or parts[1] == "agents":
        return parts[-1].endswith((".md", _MANIFEST))
    in_capability = parts[1] == "capabilities" and len(parts) > 3
    return in_capability and (
        parts[3:] in ([_MANIFEST], ["project", _MANIFEST])
        or (parts[3] == "agents" and parts[-1].endswith(".md"))
    )


def unfilled_in(
    tree: Path, names: Collection[str], *, modules: Path | None = None
) -> dict[str, str | None]:
    """Why each of `names` is no agent of the project at `tree`, or `None` where it is."""
    try:
        picks = agent_definitions.answer(tree, release=modules).picks
    except agent_definitions.Unreachable as exc:
        return dict.fromkeys(names, f"which agent it is cannot be told: {exc.message}")
    found: dict[str, str | None] = {}
    for name in names:
        pick = picks.get(name)
        if pick is None:
            found[name] = "it names no agent of the project"
        elif pick.file is None:
            found[name] = str(pick.refused or pick.untold or pick.none)
        else:
            found[name] = None
    return found


# --- what lowers it (point 2) ----------------------------------------------------------


def _by_word(word: str) -> Lowering:
    """The person's word, as a setting that is lower only in what the word names."""
    for level in Level:
        if word == level.word:
            return Lowering(WORD, Setting(level=level, stops=Stops.OFF))
    stops = next(stops for stops in Stops if word == stops.word)
    return Lowering(WORD, Setting(level=Level.LAND, stops=stops))


def _checkouts(started_in: Path) -> list[Path]:
    """The checkout the run was started in, and its clone's main one, if it has one."""
    started = workspace_usage.checkout_of(started_in)
    if started is None:
        raise NoAnswer(f"{started_in} is in no git checkout, so what it lowers cannot be read.")
    listed = run_git(started, "worktree", "list", "--porcelain", "-z").stdout
    main = listed.decode("utf-8", "surrogateescape").split("\0\0", 1)[0].split("\0")
    if "bare" in main:
        return [started]
    folder = Path(main[0].removeprefix("worktree ")).resolve()
    return list(dict.fromkeys([started, folder]))


def _lowered_in(checkout: Path, tip: str, held: SettingAt) -> Lowering | None:
    """What the configuration in `checkout`'s working tree lowers, where it was changed
    there since the checkout's branch left the tip. Where that commit cannot be told, the
    block counts as changed unless it is the one the tip holds."""
    now = _in_working_tree(checkout)
    if now.agrees_with(held):
        return None
    left = _left_at(checkout, tip)
    if left is not None:
        with CommitTree(checkout, left) as tree:
            if now.agrees_with(setting_at(checkout, tree)):
                return None
    return Lowering(CHECKOUT, now.setting, checkout.as_posix(), now.faults)


def _in_working_tree(checkout: Path) -> SettingAt:
    try:
        raw = (checkout / PROJECT_CONFIG_RELPATH).read_bytes()
    except (FileNotFoundError, NotADirectoryError):
        # A checkout that is gone holds nothing that can be read; one without the file
        # holds no block.
        if checkout.is_dir():
            return SettingAt(None, {})
        return SettingAt(None, None, faults=(Fault("", f"{checkout} is not there."),), held=False)
    except OSError as exc:
        why = f"{_CONFIG} cannot be read ({exc.strerror or exc})."
        return SettingAt(None, None, faults=(Fault("", why),), held=False)
    return setting_at(checkout, _OneFile(raw))


def _left_at(checkout: Path, tip: str) -> str | None:
    """The commit where `checkout`'s HEAD left the tip, or `None` where git cannot tell."""
    if not checkout.is_dir() or commit_of(checkout, tip) is None:
        return None
    if commit_of(checkout, "HEAD") is None:
        return None
    done = run_git(checkout, "merge-base", tip, "HEAD", accept=(0, 1))
    return done.stdout.decode().strip() or None


def said(fault: Fault) -> str:
    """A fault as one sentence naming where it lies."""
    return f"{fault.pointer.lstrip('/')}: {fault.message}" if fault.pointer else fault.message


def tip_named(reading: Reading) -> str:
    """The tip in words, for the human views."""
    return f"{reading.branch.ref} at {(reading.tip or '')[:SHORT]}"
