"""The plan of the upgrade's move of the delegate's name, out of `friction.delegate` and
into the setting (ADR-126 point 8; COR-072 point 10).

It writes nothing: the backbone migration writes the plan's text, importing no backbone
(the lifecycle's migrations page, "Script contract").
"""

from __future__ import annotations

import copy
import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

from project_kit.delegation.reading import said, unfilled_in
from project_kit.delegation.setting import (
    BLOCK,
    DELEGATE_KEY,
    FRICTION_KEY,
    Level,
    friction_delegate,
    read_block,
)
from project_kit.delegation.validation import DELEGATE_RECORD, takes_the_role
from project_kit.friction_check import printable
from project_kit.friction_discovery import read_mapping_at
from project_kit.friction_write import without_key
from project_kit.project_config import PROJECT_CONFIG_RELPATH
from project_kit.working_tree import working_tree
from project_kit.yaml_splice import SpliceRefused, plain, splice

#: The version of the plan's document (ADR-097 point 4).
SCHEMA_VERSION = 1

#: What the move does, each a value of the document's `action`.
MOVE = "move"  # the name goes into the setting, and the old key goes
REMOVE = "remove"  # the old key goes, since the setting names the same agent
NOTHING = "nothing"  # the old key holds no name
BY_HAND = "by-hand"  # a person makes the change, since the file cannot be edited exactly
TWO_NAMES = "two-names"  # the two places differ, so nobody decides until a person chooses

_CONFIG = PROJECT_CONFIG_RELPATH.as_posix()
_OLD = f"{FRICTION_KEY}.{DELEGATE_KEY}"
_NEW = f"{BLOCK}.declaration.{DELEGATE_KEY}"


@dataclass(frozen=True)
class Plan:
    action: str
    says: tuple[str, ...]
    text: str | None = None  # the file's new text, where the move writes it
    sha256: str | None = None  # of the file's bytes as read, where it does


def plan(root: Path) -> Plan:
    raw = working_tree(root).read_file(_CONFIG)
    if raw is None:
        return Plan(NOTHING, (f"{_CONFIG} is not there, so `{_OLD}` names nobody.",))
    try:
        config, unread = read_mapping_at(root, working_tree(root), _CONFIG)
    except (TypeError, ValueError, KeyError) as exc:
        config, unread = {}, f"does not parse ({type(exc).__name__})"
    if unread is not None:
        return Plan(
            BY_HAND,
            (f"{_CONFIG} {unread}: mend it, then move `{_OLD}`, if it is there, to `{_NEW}`.",),
        )
    old = friction_delegate(config)
    if old is None:
        return Plan(NOTHING, (f"`{_OLD}` names nobody, so there is nothing to move.",))
    return _of(root, raw, config, old)


def _of(root: Path, raw: bytes, config: Mapping[str, Any], old: Any) -> Plan:
    moved = copy.deepcopy(dict(config))
    holds_block = BLOCK in config
    if not holds_block:
        moved[BLOCK] = {"level": Level.ANSWER.word}
    setting, faults = read_block(moved)
    if faults:
        return _by_hand(old, "the setting is at fault: " + " ".join(map(said, faults)))
    named = setting.declaration.delegate
    if named is not None and named != old:
        return Plan(
            TWO_NAMES,
            (
                f"`{_OLD}` names {old!r} and `{_NEW}` names {named!r}, so nobody decides as the "
                "delegate until a person removes one.",
            ),
        )
    if named is None:
        block = cast(dict[str, Any], moved[BLOCK])
        cast(dict[str, Any], block.setdefault("declaration", {}))[DELEGATE_KEY] = old
        setting, faults = read_block(moved)
        if faults:
            return _by_hand(old, f"{old!r} is not an agent's name")
    written = raw.decode("utf-8")
    try:
        edited = _without_old_key(splice(written, moved) if named is None else written, moved)
    except SpliceRefused as exc:
        return _by_hand(old, str(exc))
    if edited is None:
        why = "the file is laid out in a way no exact edit fits"
        return _by_hand(old, why) if named is None else _removed_by_hand(old, why)
    digest = hashlib.sha256(raw).hexdigest()
    if named is not None:
        says = (f"`{_OLD}` is removed: the setting names {old!r} already.",)
        return Plan(REMOVE, says, edited, digest)
    level = setting.level.word
    done = f"The delegate {old!r} moved from `{_OLD}` to `{_NEW}`, at the project's level {level}"
    done += ", which the file already held." if holds_block else ", which hands on what it did."
    return Plan(MOVE, (done, *_report(root, str(old))), edited, digest)


def _by_hand(old: Any, why: str) -> Plan:
    return Plan(
        BY_HAND,
        (
            f"{_CONFIG} was left as it is: {why}.",
            f"Move {old!r} by hand from `{_OLD}` to `{_NEW}`, with `{BLOCK}.level: answer` where "
            f"the file holds no `{BLOCK}` block, and keep what else `{FRICTION_KEY}` holds. "
            "Until then nobody decides as the delegate.",
        ),
    )


def _removed_by_hand(old: Any, why: str) -> Plan:
    return Plan(
        BY_HAND,
        (
            f"{_CONFIG} was left as it is: {why}.",
            f"Remove `{_OLD}` by hand, and keep what else `{FRICTION_KEY}` holds: the setting "
            f"names {old!r} already.",
        ),
    )


def _without_old_key(text: str, held: Mapping[str, Any]) -> str | None:
    """`text`, which holds `held`, without `friction.delegate`, and without `friction` where
    that was all it held, every other byte kept; `None` where the line holds more, such as a
    comment, or where the edit would change another setting, such as one an alias shares."""
    if "\r" in text:
        return None
    wanted = dict(held)
    friction = {key: value for key, value in held[FRICTION_KEY].items() if key != DELEGATE_KEY}
    if friction:
        wanted[FRICTION_KEY] = friction
        after = without_key(text, (FRICTION_KEY,), DELEGATE_KEY)
    else:
        del wanted[FRICTION_KEY]
        after = without_key(text, (), FRICTION_KEY)
    if after is None or "#" in _cut(text, after) or not _holds(after, wanted):
        return None
    return after


def _holds(text: str, wanted: Mapping[str, Any]) -> bool:
    """Whether `text` reads back as exactly `wanted`."""
    loader: Any = YAML(typ="safe", pure=True)  # ruamel's loader is untyped
    try:
        return plain(loader.load(text)) == plain(wanted)
    except YAMLError:
        return False


def _cut(text: str, after: str) -> str:
    """What was cut from `text`, in one piece, to give `after`."""
    start = next(
        (i for i, (a, b) in enumerate(zip(text, after, strict=False)) if a != b), len(after)
    )
    return text[start : start + len(text) - len(after)]


def _report(root: Path, delegate: str) -> tuple[str, ...]:
    """What the person is told of a move (COR-072 point 10)."""
    lines = [
        "Its answers rest on the reviewer the project chose for them, which validation does "
        "not check.",
        "It shows the setting's words once in each clone before it decides there, by `pkit "
        "delegation words`, and decides nothing where no mark of that can be kept.",
    ]
    unfilled = unfilled_in(root, [delegate])[delegate]
    if unfilled is not None:
        lines.append(f"It decides nothing for now: {unfilled}.")
    elif takes_the_role(root, delegate):
        lines.append(f"Its definition declares that it reads {DELEGATE_RECORD}.")
    else:
        lines.append(
            f"Its definition does not declare that it reads {DELEGATE_RECORD}: it may stop "
            "deciding, or decide without showing the words and without regard to the level."
        )
    return (
        *lines,
        "This raises the setting, so the change that carries it waits for a person, who sees it.",
        "The level land, once a person raises it, lets a change merge without asking. It must "
        "declare a merge reviewer, `merge-publishes`, `tests` and `packages`, and may leave the "
        "delegate for later. No merge is handed on yet. The level accept is not built yet.",
        f"To lower the level, set `{BLOCK}.level: ask` in {_CONFIG}, which counts at once in "
        "that checkout, and for everyone once merged.",
        f"To withdraw the delegate, remove `{_NEW}` in a change a person authorises.",
    )


def render_json(found: Plan) -> str:
    document = {
        "schema_version": SCHEMA_VERSION,
        "report": "delegation-move-plan",
        "path": _CONFIG,
        "action": found.action,
        "says": list(found.says),
        "sha256": found.sha256,
        "text": found.text,
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def render_human(found: Plan) -> str:
    return "\n".join(printable(line) for line in found.says) + "\n"
