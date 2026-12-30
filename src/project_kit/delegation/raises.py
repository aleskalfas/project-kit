"""Whether one setting lets agents decide more than another (ADR-126 point 6).

A raise is read by value, whatever files exist: an area that matches few files today may
match many tomorrow, and nobody would be asked.
"""

from __future__ import annotations

from collections.abc import Collection, Iterator
from dataclasses import dataclass

from project_kit.delegation.parts import written_as
from project_kit.delegation.reading import SettingAt
from project_kit.delegation.setting import Area, Declaration, Level, Setting


@dataclass(frozen=True)
class Raise:
    """One way a setting is raised. `level` is the level it lets some file take, `None`
    where it bears on whatever the setting hands on."""

    says: str
    level: Level | None = None


def raised(before: SettingAt, after: SettingAt) -> tuple[Raise, ...]:
    """Each raise from one state's setting to a later one's, neither at fault."""
    if after.agrees_with(before):
        return ()
    if before.has_block and not after.has_block:
        return tuple(_roles_dropped(before.setting.declaration))
    was, now = before.setting, after.setting
    return (*_levels(was, now), *_areas(was, now), *_the_rest(was, now))


def _roles_dropped(declared: Declaration) -> Iterator[Raise]:
    if declared.delegate is not None or declared.merge_reviewers:
        yield Raise("the whole setting goes, with the roles it names")


def _levels(was: Setting, now: Setting) -> Iterator[Raise]:
    if now.level > was.level:
        yield Raise(
            f"the project's level goes from {was.level.word} to {now.level.word}", now.level
        )
    if now.stops > was.stops:
        yield Raise(f"the stops go from {was.stops.word} to {now.stops.word}")


def _areas(was: Setting, now: Setting) -> Iterator[Raise]:
    """An area's raises. Paths it gains took the level the project had, and paths it loses
    take one the project or another area now has, so each side of the change is compared
    with the setting those paths come from or go to."""
    before = {area.name: area for area in was.areas}
    after = {area.name: area for area in now.areas}
    for name, area in after.items():
        old = before.get(name)
        if old is None:
            if area.level > was.level:
                yield Raise(f"the area {name} is added at {area.level.word}", area.level)
            continue
        if area.level > old.level:
            yield Raise(
                f"the area {name} goes from {old.level.word} to {area.level.word}", area.level
            )
        yield from _paths(old, area, was, now)
    for name, old in before.items():
        highest = _highest_beside(now, name)
        if name not in after and old.level < highest:
            yield Raise(f"the area {name}, at {old.level.word}, is removed", highest)


def _paths(old: Area, area: Area, was: Setting, now: Setting) -> Iterator[Raise]:
    gained, lost = set(area.paths) - set(old.paths), set(old.paths) - set(area.paths)
    if not (gained or lost):
        return
    highest = _highest_beside(now, area.name)
    raises_gained, raises_lost = area.level > was.level, old.level < highest
    if gained and lost:
        yield Raise(f"the area {area.name} changes its paths", max(area.level, highest))
    elif gained and raises_gained:
        yield Raise(f"the area {area.name}, at {area.level.word}, gains paths", area.level)
    elif lost and raises_lost:
        yield Raise(f"the area {area.name}, at {old.level.word}, loses paths", highest)


def _highest_beside(setting: Setting, name: str) -> Level:
    """The highest level the project or an area other than `name` has."""
    return max([setting.level, *(area.level for area in setting.areas if area.name != name)])


def _the_rest(was: Setting, now: Setting) -> Iterator[Raise]:
    old, new = was.declaration, now.declaration
    if old.delegate != new.delegate:
        yield Raise(f"the delegate goes from {_name(old.delegate)} to {_name(new.delegate)}")
    if old.merge_reviewers != new.merge_reviewers:
        names = [", ".join(each.merge_reviewers) or "nobody" for each in (old, new)]
        yield Raise(f"the merge reviewers go from {names[0]} to {names[1]}")
    if written_as(old.merge_publishes) != written_as(new.merge_publishes):
        yield Raise("what the setting says of publishing changes")
    if not _only_adds(was.tests, now.tests):
        yield Raise("where the project's tests lie is told otherwise")
    if not _only_adds(was.packages, now.packages):
        yield Raise("which files name the project's packages is told otherwise")


def _name(agent: str | None) -> str:
    return agent or "nobody"


def _only_adds(was: Collection[object] | None, now: Collection[object] | None) -> bool:
    """Whether a list is as it was, save for entries added to one the earlier state holds."""
    if was is None or now is None:
        return was is now
    return set(was) <= set(now)


def lacks(raises: Collection[Raise], setting: Setting) -> tuple[str, ...]:
    """What a raised setting must state and does not, for each level the raises let a file
    take: what a level below needs may come later (COR-072 point 8). A raise that bears on
    whatever is handed on needs what the highest level in the setting does."""
    highest = max([setting.level, *(area.level for area in setting.areas)])
    levels = {highest if each.level is None else each.level for each in raises}
    found: list[str] = []
    if Level.ANSWER in levels and setting.declaration.delegate is None:
        found.append("answer needs a delegate, in `declaration.delegate`")
    if Level.LAND in levels:
        found += _land_lacks(setting)
    return tuple(found)


def _land_lacks(setting: Setting) -> Iterator[str]:
    declared = setting.declaration
    if not set(declared.merge_reviewers) - {declared.delegate}:
        yield (
            "land needs a merge reviewer other than the delegate, in `declaration.reviewers.merge`"
        )
    if declared.merge_publishes is None or declared.merge_publishes is True:
        yield (
            "land needs `declaration.merge-publishes`, as `false` or the files a merge must "
            "alter to release or publish"
        )
    if setting.tests is None:
        yield "land needs `tests`, the project's test files, or an empty list"
    if setting.packages is None:
        yield "land needs `packages`, the files that name its packages, or an empty list"
