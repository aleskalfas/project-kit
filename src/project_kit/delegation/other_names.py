"""What a change may do at a place a sign watches under another name than the place's: in
another letter case, or through a link. No reading of the place itself shows it, so there
the sign is unread, and a person decides (ADR-126 point 5)."""

from __future__ import annotations

import posixpath
from collections import Counter
from collections.abc import Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import NamedTuple

from project_kit.delegation.compared import Compared, Look, State, leads_out
from project_kit.delegation.letter_case import fold, in_any_case, is_glob
from project_kit.friction_discovery import pattern_matcher


def altered_at(change: Compared, look: Look, *patterns: str) -> list[str]:
    """Each altered path a pattern matches, sorted. What the change may do there under
    another name goes to `look` as unread."""
    unread_at(change, look, *patterns)
    matchers = [pattern_matcher(pattern) for pattern in patterns]
    return [path for path in sorted(change.altered) if any(matches(path) for matches in matchers)]


def unread_at(change: Compared, look: Look, *patterns: str, followed: Collection[str] = ()) -> None:
    """Say of each path a pattern matches why the change may alter it unseen. `followed`
    are the names whose links the sign's own reading follows."""
    for pattern in patterns:
        look.unread += _unseen(change, pattern, followed)


def _unseen(change: Compared, pattern: str, followed: Collection[str]) -> Iterator[str]:
    exact, any_case = pattern_matcher(pattern), in_any_case(pattern)
    reach = change.once(_reach)
    for name in {**change.altered, **reach.names}:
        if any_case(name) and (not exact(name) or fold(name) in reach.in_two_cases):
            yield f"{name} differs only in letter case from another name of a file watched here"
        elif name in reach.names and exact(name) and name not in followed:
            yield f"{name} is, by a link this reading does not follow, {reach.names[name]}"
    for link, unfollowed in reach.not_followed.items():
        if may_lead_to(link, pattern, out=unfollowed.out):
            yield unfollowed.why


class _Unfollowed(NamedTuple):
    """Why no file can be read where a link leads, and whether that is out of the
    repository."""

    why: str
    out: bool


@dataclass(frozen=True)
class _Reach:
    """What a change reaches under other names."""

    names: Mapping[str, str]  # each name a link gives a file the change bears on, and the file
    not_followed: Mapping[str, _Unfollowed]  # each link that leads where no file can be read
    in_two_cases: frozenset[str]  # each name, folded, that files bear in more than one case


def _reach(change: Compared) -> _Reach:
    names: dict[str, str] = {}
    not_followed: dict[str, _Unfollowed] = {}
    for state in change.states:
        names |= _names_by_links(change, state)
        for link in state.links.keys() & change.altered.keys():
            why = _why_not_followed(state, link)
            if why is not None:
                said = f"{link} is a link {why}, at {state.name}"
                not_followed[link] = _Unfollowed(said, leads_out(state.links[link]))
    not_followed |= {name: not_followed[to] for name, to in names.items() if to in not_followed}
    held = Counter(map(fold, change.tip.files | change.landing.files))
    in_two_cases = frozenset(folded for folded, count in held.items() if count > 1)
    return _Reach(names, not_followed, in_two_cases)


def _why_not_followed(state: State, link: str) -> str | None:
    led = state.links[link]
    if leads_out(led):
        return "out of the repository"
    reached = beneath(state.files, led)
    if not reached:
        return f"to {led}, where there is no file"
    if any(path in state.links for path in reached):
        return "that leads through another link"
    if beneath(state.tree.submodules(), led):
        return "that leads to a submodule"
    return None


def _names_by_links(change: Compared, state: State) -> dict[str, str]:
    """Each name the state's links give an altered file, and each a link the change alters
    gives any file, with that file."""
    leading: dict[str, list[str]] = {}
    for link, led in state.links.items():
        if not leads_out(led):
            leading.setdefault(fold(led), []).append(link)
    found: dict[str, str] = {}
    # Each name still to look for beneath what a link leads to, with the file it is and
    # the links that gave the name, each followed once so a circle of them ends.
    pending = [(path, path, frozenset[str]()) for path in change.altered]
    for link in state.links.keys() & change.altered.keys():
        led = state.links[link]
        for path in beneath(state.files, led):
            found[link + path.removeprefix(led)] = path
            pending.append((link + path.removeprefix(led), path, frozenset({link})))
    while pending:
        name, file, used = pending.pop()
        parts = name.split("/")
        for depth in range(1, len(parts) + 1):
            for link in leading.get(fold("/".join(parts[:depth])), ()):
                other = "/".join((link, *parts[depth:]))
                if link not in used and other not in found:
                    found[other] = file
                    pending.append((other, file, used | {link}))
    return found


def beneath(paths: Collection[str], led: str) -> list[str]:
    """Each of `paths` that is `led`, or lies in the folder it names."""
    return [path for path in paths if path == led or path.startswith(f"{led}/")]


def may_lead_to(link: str, pattern: str, *, out: bool = False) -> bool:
    """Whether the link may put a file at the pattern, there or beneath it, in any case.

    A pattern that opens with `**` matches in every folder. So a file beneath a link that
    gets no further than the `**` matches at its own place too, and only a link that gets
    past it counts. One that leads `out` of the repository always does, since what lies
    there has no place of its own here."""
    parts = posixpath.normpath(pattern).split("/")
    steps = link.split("/")
    if parts[0] != _ANY_FOLDERS:
        return parts == ["."] or _may_start(steps, parts)
    while parts and parts[0] == _ANY_FOLDERS:
        parts = parts[1:]
    return out or not parts or any(_may_start(steps[at:], parts) for at in range(len(steps)))


#: The part of a pattern that matches any number of folders.
_ANY_FOLDERS = "**"


def _may_start(steps: Sequence[str], parts: Sequence[str]) -> bool:
    """Whether a path the pattern of `parts` matches may be `steps`, or start with them."""
    fixed = parts.index(_ANY_FOLDERS) if _ANY_FOLDERS in parts else len(parts)
    if len(steps) > fixed == len(parts) and any(map(is_glob, parts)):
        return False  # only a pattern with no wildcard names a folder, and all beneath it
    return all(in_any_case(part)(step) for step, part in zip(steps, parts[:fixed], strict=False))
