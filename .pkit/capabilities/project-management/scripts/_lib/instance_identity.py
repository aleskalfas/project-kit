"""Clone-local instance identity — which clone am I (DEC-035 point 1).

The instance-ownership feature is opt-in per clone: ``set-instance <N>`` writes
this clone's numeric **instance id** to a git-ignored runtime file under the
capability's ``project/instance/`` directory (declared in ``runtime_ignore:`` per
[pkit:ADR-009] rule 7, so it is never committed). A clone with no id set
reads ``None``, and every ownership behaviour — marking, the clash guard, signed
listings — no-ops. The presence of the id is the **sole activation gate**
(DEC-035 point 1). The one exception: such a clone cannot release an owner, so a
move back from In Progress on an owned issue refuses (DEC-035 point 4).

This is deliberately NOT the ownership marker. The marker is *per issue*, lives on
GitHub, and is substrate-selectable (``_lib/instance_ownership`` / DEC-043). This
file is *per clone*, local, never shared, and substrate-independent — it answers
only "which of my clones is this," the first half of the ``(assignee, instance)``
owner pair (DEC-035 point 2).

The same file keeps the clone's **key**, which the clone generates the first
time it claims on a state issue (DEC-035 point 1, refined for
[project-management:DEC-058-state-issues]). Writing or clearing the instance id
keeps the key.

In a project with a topology of seats it also keeps the name of the seat the
clone took, as a **hint** of where to look ([project-management:
DEC-059-topology-of-seats] point 6). The hint never says that the clone holds
the seat: a command reads the seat's state issue, by the clone's key, before it
acts as the seat's instance. Writing or clearing the hint keeps the key and the
instance id.

A linked git worktree of the clone with no identity file of its own shares the
clone's whole identity: every reader and writer here acts on the main working
tree's file (:func:`identity_file`), found as git records it
(:func:`_lib.linked_worktree.main_work_tree`). So a session in a
worktree, such as a seat's loop or a subagent's, acts as its clone, and the
first claim it makes writes the clone's key into the clone's file. A worktree
that has a file of its own reads and writes that one alone. Where git names no
main working tree, as for a bare repository, a worktree reads its own file
alone. The clone's runtime folder (:func:`runtime_folder`) follows the same
resolution, so the clone's pace register and its builds' state files, which
lie beside its identity ([pkit:ADR-100] point 5), are one for the clone and
every worktree that shares its identity. A builder's clone is a clone of its
own, never a worktree, so it shares nothing.
"""

from __future__ import annotations

import json
import secrets
from pathlib import Path

from _lib import linked_worktree

#: The clone-local identity file, relative to the capability root. Git-ignored via
#: the capability's ``runtime_ignore:`` glob (package.yaml) so it never commits.
IDENTITY_RELATIVE = "project/instance/clone.json"


def identity_path(capability_root: Path) -> Path:
    """The identity file of the working tree whose capability root is
    ``capability_root``: its own, whether or not it exists."""
    return capability_root / IDENTITY_RELATIVE


def identity_file(capability_root: Path) -> Path:
    """The identity file every reader and writer here acts on.

    The working tree's own where it exists, whatever it holds. Otherwise the
    main working tree's, for a linked worktree of a clone git names one for,
    whether or not that file exists yet. Otherwise the working tree's own.
    """
    own = identity_path(capability_root)
    if own.is_file():
        return own
    clones = main_work_tree_identity_path(capability_root)
    return clones if clones is not None else own


def runtime_folder(capability_root: Path) -> Path:
    """The clone's runtime folder: the folder of :func:`identity_file`.

    The clone's pace register and its builds' state files lie here, beside its
    identity ([pkit:ADR-100] point 5), so the clone and every worktree that
    shares its identity count in one register."""
    return identity_file(capability_root).parent


def main_work_tree_identity_path(capability_root: Path) -> Path | None:
    """The main working tree's identity file, for a capability root in a linked
    worktree whose main working tree holds the capability's folder.

    None anywhere :func:`_lib.linked_worktree.main_work_tree` finds no main
    working tree, as in the main working tree itself or a worktree of a bare
    repository, and where the main working tree holds no capability folder:
    each reads its own file alone.
    """
    found = linked_worktree.main_work_tree(capability_root)
    if found is None:
        return None
    work_tree, main = found
    try:
        relative = capability_root.resolve().relative_to(work_tree)
    except (OSError, ValueError):
        return None
    if not (main / relative).is_dir():
        return None
    return identity_path(main / relative)


def unreadable_identity_file(capability_root: Path) -> Path | None:
    """The identity file read here, where it exists and cannot be read as one;
    otherwise None. Such a file holds no id, key or seat."""
    path = identity_file(capability_root)
    return path if path.is_file() and _read_data(path) is None else None


def read_instance_id(capability_root: Path) -> int | None:
    """This clone's instance id, or ``None`` when unset (the no-op default).

    Read from :func:`identity_file`. Tolerant: a missing file, unreadable file,
    malformed JSON, or a non-integer ``instance`` value all read as ``None`` —
    an unset clone, never an error. The activation gate must fail *closed* to
    the no-op default, so a corrupt runtime file degrades a clone to
    non-participating rather than crashing an ownership read on every command.
    """
    data = _read_data(identity_file(capability_root))
    n = data.get("instance") if data is not None else None
    return n if isinstance(n, int) and not isinstance(n, bool) else None


def write_instance_id(capability_root: Path, instance: int) -> Path:
    """Set this clone's instance id; return the file path written.

    ``ValueError`` on a non-positive id — an instance number is 1-based
    (DEC-035's per-assignee pool). Creates the ``project/instance/`` directory on
    first use.
    """
    if not isinstance(instance, int) or isinstance(instance, bool) or instance < 1:
        raise ValueError("instance id must be a positive integer")
    return _write_field(capability_root, "instance", instance)


def clear_instance_id(capability_root: Path) -> bool:
    """Unset this clone's identity (revert to the no-op default).

    Returns ``True`` if an id was removed, ``False`` if none was set. Idempotent —
    clearing an already-unset clone is a no-op, not an error. The clone's key
    stays: it names the clone, whatever its number.
    """
    path = identity_file(capability_root)
    data = _read_data(path)
    if data is None:
        if path.is_file():
            path.unlink()
            return True
        return False
    if "instance" not in data:
        return False
    del data["instance"]
    if data:
        path.write_text(json.dumps(data) + "\n", encoding="utf-8")
    else:
        path.unlink()
    return True


# ---- the clone's key (DEC-058 point 5) ---------------------------------------

#: The bytes of randomness in a clone's key.
_KEY_BYTES = 16


def read_clone_key(capability_root: Path) -> str | None:
    """This clone's key, or ``None`` when it has none yet.

    The key tells one clone's claim on a state issue from another's under one
    account, whether or not either has an instance number ([project-management:
    DEC-058-state-issues] point 5). It sits beside the instance id in the same
    git-ignored runtime file, and is never committed. A file that cannot be read
    holds no key.
    """
    data = _read_data(identity_file(capability_root))
    key = data.get("key") if data is not None else None
    return key if isinstance(key, str) and key else None


def ensure_clone_key(capability_root: Path) -> str:
    """This clone's key, generated and kept the first time it is asked for.

    The first claim on a state issue asks for it, so a clone that never claims
    one writes nothing. Whoever copies a clone clears its runtime file, since two
    clones that share a key cannot be told apart (DEC-058 point 5).
    """
    existing = read_clone_key(capability_root)
    if existing is not None:
        return existing
    key = secrets.token_hex(_KEY_BYTES)
    _write_field(capability_root, "key", key)
    return key


# ---- the seat's hint (DEC-059 point 6) ----------------------------------------


def read_seat_hint(capability_root: Path) -> str | None:
    """The name of the seat this clone took, or ``None`` when it took none.

    A hint of where to look, never proof that the clone holds the seat. A file
    that cannot be read holds no hint."""
    data = _read_data(identity_file(capability_root))
    seat = data.get("seat") if data is not None else None
    return seat if isinstance(seat, str) and seat else None


def write_seat_hint(capability_root: Path, seat: str) -> Path:
    """Keep ``seat`` as the seat this clone took; return the file path written."""
    if not seat:
        raise ValueError("a seat's name is not empty")
    return _write_field(capability_root, "seat", seat)


def clear_seat_hint(capability_root: Path) -> bool:
    """Forget the seat this clone took. ``True`` where a hint was removed. The
    key and the instance id stay."""
    path = identity_file(capability_root)
    data = _read_data(path)
    if data is None or "seat" not in data:
        return False
    del data["seat"]
    if data:
        path.write_text(json.dumps(data) + "\n", encoding="utf-8")
    else:
        path.unlink()
    return True


def _read_data(path: Path) -> dict | None:
    """The runtime file's fields, or None when it is absent or unreadable."""
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _write_field(capability_root: Path, name: str, value: object) -> Path:
    """Set one field of the runtime file, keeping the others."""
    path = identity_file(capability_root)
    data = _read_data(path) or {}
    data[name] = value
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data) + "\n", encoding="utf-8")
    return path
