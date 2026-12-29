"""The signs in what a merge brings the project: a release, a version's target, a decision,
and code from outside (ADR-126 point 5)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from project_kit import decisions_check_diff as numbering
from project_kit import decisions_landing
from project_kit import friction_discovery as fd
from project_kit import loaded_rule_sets as lr
from project_kit.commit_contributions import ABSENT
from project_kit.delegation.compared import MANIFEST, Compared, Look, State, listed
from project_kit.delegation.config_signs import setting_of
from project_kit.delegation.other_names import altered_at, unread_at
from project_kit.delegation.parts import located, only, written_as
from project_kit.delegation.setting import PackageFile

#: Where a project records the version it pins, and the tree the version it holds.
_VERSION_FILES = {
    ".pkit/version-pin": "the project's own version pin",
    ".pkit/VERSION": "the version of the methodology's files",
}
#: What the registry's file records beside its own form.
_REGISTRY = {
    "backbone_version": "the backbone's version",
    "completed_version": "the backbone's completed version",
    "components": "the registry of components",
}
_MODULES = ".gitmodules"
_SUBMODULE = "160000"


def releases(change: Compared, look: Look) -> None:
    """Each altered file whose change releases or publishes, as either state names them."""
    with look.part():
        patterns: set[str] = set()
        for state in change.states:
            named = state.once(setting_of).setting.declaration.merge_publishes
            patterns |= set(named) if isinstance(named, tuple) else set()
        look.found += altered_at(change, look, *sorted(patterns))


# --- a version's target ----------------------------------------------------------------


def versions_moved(change: Compared, look: Look) -> None:
    look.found += [said for path, said in _VERSION_FILES.items() if altered_at(change, look, path)]
    unread_at(change, look, MANIFEST)
    with look.part():
        before, after = (state.mapping(MANIFEST) for state in change.states)
        for key, said in _REGISTRY.items():
            if written_as(before.get(key)) != written_as(after.get(key)):
                look.found.append(said)
        manifests = {
            str(component["manifest"]): str(component.get("name"))
            for state in change.states
            for component in state.components
            if "manifest" in component
        }
        for path in sorted(manifests):
            if not altered_at(change, look, path):
                continue
            with look.part():
                look.found += _recorded_moves(change, path, manifests[path])


def _recorded_moves(change: Compared, path: str, name: str) -> Iterator[str]:
    before, after = (state.mapping(path) for state in change.states)
    for key, said in (("component.version", "the version"), ("pin", "the pin")):
        if written_as(located(before, key)) != written_as(located(after, key)):
            yield f"{said} recorded for {name}"


# --- a decision ------------------------------------------------------------------------


#: Where every project keeps its records and rule sets, and its components theirs.
_DECISION_FILES = (
    ".pkit/decisions/**",
    ".pkit/rule-sets/**",
    ".pkit/capabilities/*/decisions/**",
    ".pkit/capabilities/*/rule-sets/**",
)


def decisions(change: Compared, look: Look, head: str) -> None:
    """What the landing check finds, with each change to an accepted record, a rule-set
    file and a budget. A budget taken away bounds nothing any more, so it counts as raised."""
    unread_at(change, look, *_DECISION_FILES)
    for state in change.states:
        unread_at(change, look, *_decision_folders(state))
    try:
        landing = decisions_landing.check(change.root, change.tip.tree.commit, head)
    except decisions_landing.NoAnswer as exc:
        look.unread.append(exc.problem)
        return
    # The check skips what either state counts as received, so it says nothing of these.
    look.unread += [
        f"{path} is the project's own at one state, and a copy it receives at the other"
        for path in landing.disagreements
    ]
    look.found += [f"{_cited(each.name, each.path)} is accepted" for each in landing.accepted]
    look.found += [f"{_cited(each.name, each.path)} lands proposed" for each in landing.proposals]
    look.found += [
        f"the accepted {_cited(each.name, each.rel)} is {'removed' if each.removed else 'edited'}"
        for each in landing.edited
    ]
    look.found += [f"the rules of {path} are changed" for path in landing.rule_set_files]
    for budget in landing.budgets:
        if budget.change == lr.RAISED:
            look.found.append(
                f"the budget {budget.set_by} is raised from {budget.base} to {budget.head} words"
            )
        elif budget.change == lr.REMOVED:
            look.found.append(f"the budget {budget.set_by} is taken away")


def _decision_folders(state: State) -> Iterator[str]:
    """Where the project itself says its decisions and its rule sets lie."""
    folder, _unread = numbering.adr_folder_at(state.root, state.tree)
    if folder is not None:
        yield folder
    settings = fd.read_friction_settings(state.root, state.tree)
    yield f"{settings.internal_root}/{fd.RULE_SETS_SEGMENT}"
    for each in fd.rule_set_places(state.root, settings, state.tree):
        yield each.pattern


def _cited(name: str, path: str) -> str:
    """A capability's record with its capability's name, since each numbers its own."""
    parts = path.split("/")
    in_capability = parts[:2] == [".pkit", "capabilities"] and name.startswith("DEC-")
    return f"{parts[2]}:{name}" if in_capability else name


# --- code from outside -----------------------------------------------------------------


def packages(change: Compared, look: Look) -> None:
    """The parts the setting says name packages, by any difference, and each submodule."""
    for path, (before, after) in change.altered.items():
        if after[0] == _SUBMODULE:
            how = "added" if before[0] != _SUBMODULE else "moved"
            look.found.append(f"the submodule {path} is {how}")
        elif path == _MODULES and after[0] != ABSENT:
            look.found.append(f"where submodules come from, in {_MODULES}")
    unread_at(change, look, _MODULES)
    with look.part():
        entries: set[PackageFile] = set()
        for state in change.states:
            entries |= set(state.once(setting_of).setting.packages or ())
        if change.tip.once(setting_of).setting.packages is None:
            look.unread.append("the setting does not say which files name the project's packages")
        for entry in sorted(entries, key=lambda one: (one.file, one.keys or ())):
            for path in altered_at(change, look, entry.file):
                with look.part():
                    found = [path] if entry.keys is None else _parts_moved(change, path, entry.keys)
                    look.found += [each for each in found if each not in look.found]


def _parts_moved(change: Compared, path: str, keys: tuple[str, ...]) -> list[str]:
    before, after = (_held(state, path) for state in change.states)
    moved = [key for key in keys if written_as(only(before, key)) != written_as(only(after, key))]
    return [f"{listed([f'`{key}`' for key in moved])} in {path}"] if moved else []


def _held(state: State, path: str) -> Any:
    return state.data(path) if path in state.files else {}
