"""What a file of permissions allows more of, by what narrows (ADR-126 point 5).

Every difference counts, save a deny or an ask added, an allow without a scope removed,
and a description's text. An allow with a scope also denies outside it, so removing one
counts.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, cast

from project_kit.delegation.parts import ANY, located, without, written_as

DESCRIPTION = "description"
_VERSION = "schema_version"

_ALLOW = "allow"
#: The effects that narrow what an agent may do.
_NARROW = ("deny", "ask")


def _is_text_of(key: str, *values: Any) -> bool:
    """Whether `key` is a description, and each of its values text or not there."""
    return key == DESCRIPTION and all(v is None or isinstance(v, str) for v in values)


# --- the permission model's own files --------------------------------------------------


def model_changes(before: Mapping[str, Any] | None, after: Mapping[str, Any] | None) -> list[str]:
    """What one file of the permission model says otherwise that does not merely narrow,
    each as a phrase. `None` where a state holds no such file."""
    if before is None or after is None:
        # The version of a file's own form is no permission where the file comes or goes.
        before, after = (_left_out(held or {}, _VERSION) for held in (before, after))
    return _differences(before, after, "")


def _left_out(held: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    return {name: value for name, value in held.items() if name != key}


def _differences(before: Any, after: Any, at: str) -> list[str]:
    if isinstance(before, Mapping) and isinstance(after, Mapping):
        was, now = cast(Mapping[Any, Any], before), cast(Mapping[Any, Any], after)
        found: list[str] = []
        for key in [*now, *(key for key in was if key not in now)]:
            if not _is_text_of(str(key), was.get(key), now.get(key)):
                found += _key_differences(was, now, key, f"{at}.{key}" if at else str(key))
        return found
    if _are_grants(before) and _are_grants(after):
        return _grant_changes(cast(list[Any], before), cast(list[Any], after))
    return [] if written_as(before) == written_as(after) else [f"`{at}`"]


def _key_differences(
    was: Mapping[Any, Any], now: Mapping[Any, Any], key: Any, at: str
) -> list[str]:
    if key in was and key in now:
        return _differences(was[key], now[key], at)
    held = was[key] if key in was else now[key]
    if held and _are_grants(held):  # a list of grants that is not there grants nothing
        return _grant_changes(was.get(key) or [], now.get(key) or [])
    return [f"`{at}`"]


def _are_grants(value: Any) -> bool:
    """Whether a value is a list of grants, or of a run's rules, which are written alike."""
    return isinstance(value, list) and all(
        isinstance(item, Mapping) and "subject" in item and "privilege" in item
        for item in cast(list[Any], value)
    )


@dataclass(frozen=True)
class _Grant:
    """One privilege a grant gives or takes. `rest` is whatever else the grant holds."""

    subject: str
    privilege: str
    effect: str
    scope: str | None
    rest: str

    def said(self, how: str) -> str:
        where = "" if self.scope is None else f" in {self.scope}"
        return f"{self.effect} {self.privilege} for {self.subject}{where} ({how})"


def _grant_changes(before: Sequence[Any], after: Sequence[Any]) -> list[str]:
    was, now = _grants(before), _grants(after)
    added = [each for each in now if each not in was and each.effect not in _NARROW]
    removed = [
        each
        for each in was
        if each not in now and not (each.effect == _ALLOW and each.scope is None)
    ]
    return [each.said("added") for each in added] + [each.said("removed") for each in removed]


def _grants(held: Sequence[Any]) -> list[_Grant]:
    """Each privilege of each grant on its own, since one grant may list several."""
    found: list[_Grant] = []
    for item in held:
        grant = dict(cast(Mapping[str, Any], item))
        if _is_text_of(DESCRIPTION, grant.get(DESCRIPTION)):
            grant.pop(DESCRIPTION, None)
        subject, privileges = grant.pop("subject"), grant.pop("privilege")
        effect, scope = grant.pop("effect", _ALLOW), grant.pop("scope", None)
        for privilege in (
            cast(list[Any], privileges) if isinstance(privileges, list) else [privileges]
        ):
            found.append(
                _Grant(
                    str(subject),
                    str(privilege),
                    str(effect),
                    None if scope is None else written_as(scope),
                    written_as(grant),
                )
            )
    return found


# --- a file a harness takes permissions from -------------------------------------------


@dataclass(frozen=True)
class Described:
    """Which parts of a harness's file allow, ask, deny or otherwise count, as its adapter
    describes them. `unlisted_allowed` says that a file with no allowing part allows all,
    as an agent whose definition names no tool holds every one."""

    file: str
    allow: tuple[str, ...] = ()
    ask: tuple[str, ...] = ()
    deny: tuple[str, ...] = ()
    counts: tuple[str, ...] = ()
    unlisted_allowed: bool = False


#: What a state that holds no file is read as.
NO_FILE = object()


def harness_changes(described: Described, before: Any, after: Any) -> list[str]:
    """What a harness's file says otherwise that does not merely narrow, each as a phrase.
    `before` and `after` are what it holds at each state, or `NO_FILE`."""
    empty: dict[str, Any] = {}
    was: Any = empty if before is NO_FILE else before
    now: Any = empty if after is NO_FILE else after
    found = [f"allows {item}" for item in _items_gained(was, now, described.allow)]
    if described.unlisted_allowed and after is not NO_FILE:
        if _may_now_allow_all(was, now, described.allow, new=before is NO_FILE):
            found.append("no longer says what it allows, so it allows all")
    found += [f"no longer asks before {item}" for item in _items_gained(now, was, described.ask)]
    found += [f"no longer denies {item}" for item in _items_gained(now, was, described.deny)]
    return found + _counting_changes(described, was, now)


def _may_now_allow_all(before: Any, after: Any, names: Sequence[str], *, new: bool) -> bool:
    """Whether a file that allows all once it holds none of the parts may now do so. A
    harness may read a key with no value as an empty list or as no key, so it counts as
    whichever of the two loosens. An empty list or text is there, and allows nothing."""
    was, now = _values(before, names), _values(after, names)
    if any(value is not None for value in now):
        return False
    return new or any(value is not None for value in was) or bool(was and not now)


def _values(data: Any, names: Sequence[str]) -> list[Any]:
    return [value for name in names for value in located(data, name).values()]


def _items_gained(before: Any, after: Any, names: Sequence[str]) -> list[str]:
    """Each item the parts `names` hold in `after` and not in `before`, as text."""
    was = _items(before, names)
    return [text for key, text in _items(after, names).items() if key not in was]


def _items(data: Any, names: Sequence[str]) -> dict[tuple[str, str], str]:
    """Each item by its text, and by its place too where the part's name stands for more
    than one: what one server may run, another then may not."""
    found: dict[tuple[str, str], str] = {}
    for name in names:
        several = ANY in name.split(".")
        for at, value in located(data, name).items():
            for item in _listed(value):
                if item is not None:
                    said = f"{_said(item)} in `{at}`" if several else _said(item)
                    found[at if several else "", written_as(item)] = said
    return found


def _listed(value: Any) -> list[Any]:
    """The items of a part's value: a text alone is one, and a blank one lists none."""
    if isinstance(value, list):
        return cast(list[Any], value)
    return [] if isinstance(value, str) and not value.strip() else [value]


def _said(item: Any) -> str:
    """An item as a sentence names it, a blank text in its quotes."""
    return item if isinstance(item, str) and item.strip() else written_as(item)


def _counting_changes(described: Described, before: Any, after: Any) -> list[str]:
    """Each part that otherwise counts whose value differs, the parts read above aside."""
    others = (*described.allow, *described.ask, *described.deny)
    was, now = without(before, others), without(after, others)
    found: list[str] = []
    for name in described.counts:
        old, new = located(was, name), located(now, name)
        whole = located(before, name) | located(after, name)
        for at in [*new, *(at for at in old if at not in new)]:
            if _is_text_of(at.rpartition(".")[2], old.get(at), new.get(at)):
                continue
            if at in old and at in new:
                differs = bool(_differences(old[at], new[at], at))
            else:  # what the parts read above leave empty says nothing of its own
                left = written_as(old.get(at, new.get(at)))
                differs = left not in ("{}", "[]") or left == written_as(whole[at])
            if differs:
                found.append(f"says otherwise in `{at}`")
    return list(dict.fromkeys(found))
