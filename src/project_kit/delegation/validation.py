"""What `pkit validate` finds in a tree's delegation setting (ADR-126 point 6)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from project_kit import agent_definitions
from project_kit.delegation.parts import PartsUnread, named_parts
from project_kit.delegation.reading import unfilled_in
from project_kit.delegation.setting import (
    BLOCK,
    DELEGATE_KEY,
    FRICTION_KEY,
    PackageFile,
    Setting,
    friction_delegate,
    read_block,
)
from project_kit.document_parts import parse_front_matter
from project_kit.friction_discovery import pattern_matcher, pattern_matches_any
from project_kit.working_tree import working_tree

#: The record an agent that takes the delegate's role declares it reads (COR-072 point 9).
DELEGATE_RECORD = "COR-072"

_DECLARATION = f"/{BLOCK}/declaration"
_OLD_KEY = f"/{FRICTION_KEY}/{DELEGATE_KEY}"


@dataclass(frozen=True)
class Finding:
    pointer: str  # a JSON Pointer into the configuration
    fails: bool  # else it warns
    message: str


def tree_findings(target_root: Path, config: Mapping[Any, Any]) -> list[Finding]:
    """Each finding on the setting the parsed configuration `config` holds. A setting at
    fault is judged no further, since everything in it reads ask."""
    setting, faults = read_block(config)
    found = [Finding(fault.pointer, True, fault.message) for fault in faults]
    if not faults:
        files = working_tree(target_root).files()
        found += _area_findings(setting, files)
        found += _role_findings(target_root, setting)
        found += _file_findings(target_root, setting, files)
    if friction_delegate(config) is not None:
        found.append(_old_place(setting, friction_delegate(config)))
    return found


def _area_findings(setting: Setting, files: Sequence[str]) -> list[Finding]:
    return [
        Finding(
            f"/{BLOCK}/areas/{area.name.replace('~', '~0').replace('/', '~1')}",
            True,
            f"the area {area.name!r} matches no file of the repository: mend its `paths`, or "
            "remove it.",
        )
        for area in setting.areas
        if not any(area.holds(path) for path in files)
    ]


def _old_place(setting: Setting, old: Any) -> Finding:
    named = setting.declaration.delegate
    if named is None:
        fix = (
            f"move it to `{BLOCK}.declaration.delegate`, with `{BLOCK}.level: answer` where the "
            f"file holds no `{BLOCK}` block"
        )
    elif named == old:
        fix = "remove it, since the setting names the same agent"
    else:
        fix = f"remove one, since the setting names {named!r}, and until then nobody decides"
    return Finding(
        _OLD_KEY,
        True,
        f"`{FRICTION_KEY}.{DELEGATE_KEY}` names the delegate no more, the `{BLOCK}` setting "
        f"does: {fix} (COR-072 point 10).",
    )


# --- the roles -------------------------------------------------------------------------


def _role_findings(target_root: Path, setting: Setting) -> list[Finding]:
    declared = setting.declaration
    roles = [
        (f"{_DECLARATION}/reviewers/merge/{index}", name)
        for index, name in enumerate(declared.merge_reviewers)
    ]
    if declared.delegate is not None:
        roles.insert(0, (f"{_DECLARATION}/delegate", declared.delegate))
    if not roles:
        return []
    why = unfilled_in(target_root, {name for _pointer, name in roles})
    found = [
        Finding(
            pointer,
            True,
            f"{name!r} fills no role: {why[name]}. Name another agent, or remove it "
            "(COR-072 point 8).",
        )
        for pointer, name in roles
        if why[name] is not None
    ]
    found += [
        Finding(pointer, False, f"{name!r} is the delegate, so it counts as no merge reviewer.")
        for pointer, name in roles
        if name == declared.delegate and pointer != f"{_DECLARATION}/delegate"
    ]
    if declared.delegate is not None and why[declared.delegate] is None:
        if not takes_the_role(target_root, declared.delegate):
            found.append(
                Finding(
                    f"{_DECLARATION}/delegate",
                    False,
                    f"the definition of {declared.delegate!r} does not declare that it reads "
                    f"{DELEGATE_RECORD} (`reads.records`), so it may decide nothing, or decide "
                    "without showing the setting's words first. Name an agent whose definition "
                    "takes the role (COR-072 point 9).",
                )
            )
    return found


def takes_the_role(target_root: Path, delegate: str) -> bool:
    """Whether the definition of the agent `delegate` declares that it reads COR-072."""
    pick = agent_definitions.answer(target_root).picks.get(delegate)
    if pick is None or pick.file is None:
        return False
    try:
        front_matter, _body, _unread = parse_front_matter(pick.file.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return False
    reads: Any = (front_matter or {}).get("reads")
    records: Any = (
        cast(Mapping[str, Any], reads).get("records") if isinstance(reads, Mapping) else None
    )
    return isinstance(records, list) and DELEGATE_RECORD in cast(list[Any], records)


# --- the files the setting names -------------------------------------------------------


def _file_findings(target_root: Path, setting: Setting, files: Sequence[str]) -> list[Finding]:
    found: list[Finding] = []
    for index, pattern in enumerate(setting.tests or ()):
        if not pattern_matches_any(pattern, files):
            found.append(_finds_nothing(f"/{BLOCK}/tests/{index}", pattern))
    for index, entry in enumerate(setting.packages or ()):
        found += _package_findings(target_root, f"/{BLOCK}/packages/{index}", entry, files)
    publishes = setting.declaration.merge_publishes
    for index, pattern in enumerate(publishes if isinstance(publishes, tuple) else ()):
        if not pattern_matches_any(pattern, files):
            found.append(
                Finding(
                    f"{_DECLARATION}/merge-publishes/{index}",
                    True,
                    f"{pattern!r} matches no file, so a merge that releases or publishes may "
                    "pass unseen: name the files such a merge alters.",
                )
            )
    return found


def _finds_nothing(pointer: str, pattern: str) -> Finding:
    return Finding(pointer, False, f"{pattern!r} matches no file of the repository.")


def _package_findings(
    target_root: Path, at: str, entry: PackageFile, files: Sequence[str]
) -> list[Finding]:
    matched = [path for path in files if pattern_matcher(entry.file)(path)]
    if not matched:
        return [_finds_nothing(f"{at}/file", entry.file)]
    found: list[Finding] = []
    for index, key in enumerate(entry.keys or ()):
        unread = _key_unfound(target_root, matched, key)
        if unread is not None:
            found.append(Finding(f"{at}/keys/{index}", False, unread))
    return found


def _key_unfound(target_root: Path, paths: Sequence[str], key: str) -> str | None:
    """Why `key` finds nothing in any of `paths`, or `None` where it finds a part."""
    whys: list[str] = []
    for path in paths:
        try:
            if named_parts(path, (target_root / path).read_text(encoding="utf-8"), key):
                return None
        except PartsUnread as exc:
            whys.append(str(exc))
        except (OSError, UnicodeDecodeError):
            whys.append(f"{path} cannot be read as text")
    return (
        f"{key!r} finds nothing in {', '.join(paths)}" + "".join(f"; {why}" for why in whys) + "."
    )
