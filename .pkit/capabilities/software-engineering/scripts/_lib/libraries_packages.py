"""What a language's bundle answers of a tree's packages, read into values: the companion
schema's `dependencies-answer` ([software-engineering:DEC-016-technology-choices] point 3).
Anything else is no answer, which fails the check of libraries."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib import entry_runs
from _lib.answer_values import flag, optional_text, text

#: The request that asks a bundle's command for the packages.
DEPENDENCIES = "dependencies"

#: How the means ends a run whose command exited non-zero, and the exit code by which a
#: bundle's command says that it does not answer the request.
EXITED = "exited"
REFUSED = 2

#: An address in a reason, all but the scheme before it and what closes a quotation after it.
#: It ends past the last `@`, since a secret in a malformed one may hold any character.
_ADDRESS = re.compile(r"//(?:.*@)?\S*?(?=[`'\")\]}]*(?:\s|$))", re.DOTALL)

#: The kind of source that is a registry.
REGISTRY = "registry"


@dataclass(frozen=True)
class Direct:
    """One package a file of the project declares; `lock` is None where no lock pins it."""

    package: str
    name: str
    file: str
    purpose: str
    requirement: str
    lock: str | None


@dataclass(frozen=True)
class Locked:
    """One package a lock file pins, `checks` where the check tools or the tests run it."""

    package: str
    version: str | None
    kind: str
    address: str | None
    digests: tuple[str, ...] | None
    lock: str
    checks: bool


@dataclass(frozen=True)
class Plugin:
    tool: str
    plugin: str
    package: str
    named: bool


@dataclass(frozen=True)
class Packages:
    """One tree's packages. `unread` gives each file that names packages these lists do not
    hold, `stale` each lock that no longer fits what the files ask for, and `plugins_unknown`
    each package at its version whose plugins nobody read, with why. `forms` gives each name
    asked about in the language's one form."""

    files: tuple[str, ...]
    unread: tuple[tuple[str, str], ...]
    stale: tuple[tuple[str, str], ...]
    direct: tuple[Direct, ...]
    locked: tuple[Locked, ...]
    plugins: tuple[Plugin, ...]
    plugins_unknown: Mapping[tuple[str, str | None], str]
    forms: Mapping[str, str]


def does_not_answer(envelope: Mapping[str, Any]) -> bool:
    """Whether the bundle says that it answers for no packages: its command refused the
    request, or printed a document that holds none."""
    if envelope.get("ending") == EXITED:
        return envelope.get("exit_code") == REFUSED
    document = entry_runs.printed(envelope)
    return not isinstance(document, str) and DEPENDENCIES not in document


def read(envelope: Mapping[str, Any], names: Sequence[str] = ()) -> Packages | str:
    """The packages the envelope's answer holds, with the form of each of `names`, or why
    there is none."""
    document = entry_runs.printed(envelope)
    if isinstance(document, str):
        return _without_addresses(document)
    try:
        return _packages(document[DEPENDENCIES], names)
    except (KeyError, TypeError, AttributeError) as exc:
        return f"it answered for the packages in another form than its schema's: {exc!r}"


def _packages(found: Mapping[str, Any], names: Sequence[str]) -> Packages:
    forms = {text(n["name"]): text(n["package"]) for n in found["names"]}
    return Packages(
        files=tuple(text(f) for f in found["files"]),
        unread=tuple((file, _without_addresses(why)) for file, why in _with_why(found["unread"])),
        stale=_with_why(found["stale"]),
        direct=tuple(_direct(d) for d in found["direct"]),
        locked=tuple(_locked(p) for p in found["locked"]),
        plugins=tuple(
            Plugin(text(p["tool"]), text(p["plugin"]), text(p["package"]), flag(p["named"]))
            for p in found["plugins"]
        ),
        plugins_unknown={
            (text(p["package"]), optional_text(p["version"])): text(p["why"])
            for p in found["plugins_unknown"]
        },
        forms={name: forms[name] for name in names},
    )


def _with_why(files: Sequence[Mapping[str, Any]]) -> tuple[tuple[str, str], ...]:
    return tuple((text(f["file"]), text(f["why"])) for f in files)


def _without_addresses(why: str) -> str:
    """Why something was not read, with no address in it, which may name a user and a secret in
    any of its parts."""
    return _ADDRESS.sub("//...", why)


def _direct(entry: Mapping[str, Any]) -> Direct:
    given = [text(entry[k]) for k in ("package", "name", "file", "purpose", "requirement")]
    return Direct(*given, lock=optional_text(entry["lock"]))


def _locked(entry: Mapping[str, Any]) -> Locked:
    source, digests = entry["source"], entry["digests"]
    return Locked(
        text(entry["package"]),
        optional_text(entry["version"]),
        text(source["kind"]),
        optional_text(source["address"]),
        None if digests is None else tuple(sorted(text(d) for d in digests)),
        text(entry["lock"]),
        flag(entry["checks"]),
    )
