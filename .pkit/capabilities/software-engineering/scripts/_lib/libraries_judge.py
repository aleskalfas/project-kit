"""What the check of libraries fails of a change: COR-081 point 4's conditions on each package
the change moves, and what [software-engineering:DEC-016-technology-choices] point 3 asks
beside them. It decides from what the callers read, and reads nothing itself."""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta

from _lib import libraries_report as rep
from _lib import licence_expression, near_spelling
from _lib.libraries_bounds import Bounds
from _lib.libraries_change import Moved
from _lib.libraries_packages import REGISTRY, Locked, Packages
from _lib.libraries_registry import Answer, Asked, Counts, Held, Reader, Release, Unavailable
from _lib.libraries_settings import Settings
from _lib.libraries_table import Table

#: What may name a user and a secret in an address, which no message repeats.
_CREDENTIALS = re.compile(r"//[^/\s]*@")


@dataclass(frozen=True)
class Measures:
    """What every package is held to: the person's bounds and the check's own numbers, `now`
    being the time of the run."""

    bounds: Bounds
    settings: Settings
    now: datetime


def asked_of(moved: Moved, reader: Reader) -> list[Asked]:
    """The packages of the change its registry's reader is asked about."""
    return [(p.package, p.version) for p in moved.locked if _is_read(p, reader)]


def _is_read(p: Locked, reader: Reader) -> bool:
    return p.kind == REGISTRY and p.address == reader.address and p.version is not None


def by_the_files(
    reader: Reader, moved: Moved, head: Packages, table: Table, bounds: Bounds
) -> Iterator[rep.Finding]:
    """What the project's own files show, before any registry is read."""
    language = reader.id
    for file, why in moved.unread:
        yield rep.Finding(rep.UNREAD, f"the change touches it, and {why}", language, file=file)
    for file, why in moved.stale:
        said = _CREDENTIALS.sub("//", why)
        what = f"it no longer fits what the project's files ask for, so make it again: {said}"
        yield rep.Finding(rep.STALE_LOCK, what, language, file=file)
    for p in moved.locked:
        if not _is_read(p, reader):
            taken = " ".join(filter(None, (p.kind, _CREDENTIALS.sub("//", p.address or ""))))
            what = (
                f"{p.lock} takes it from {taken}, not from {reader.address}"
                if (p.kind, p.address) != (REGISTRY, reader.address)
                else f"{p.lock} gives it no version"
            )
            yield rep.Finding(rep.SOURCE, what, language, p.package, p.version, p.lock)
        if p.checks:
            what = "the project's checks or tests run it, so its change stays the person's"
            yield rep.Finding(rep.CHECK_TOOL, what, language, p.package, p.version, p.lock)
    for d in moved.unpinned:
        lock = "no lock file pins it"
        if d.lock is not None:
            lock = f"the change leaves {d.lock}, which pins it, as it was"
        what = f"{d.file} asks for it anew or otherwise than before, and {lock}"
        yield rep.Finding(rep.UNPINNED, what, language, d.package, file=d.file)
    kept = {near_spelling.folded(name) for name in bounds.kept}
    for package in dict.fromkeys(m.package for m in (*moved.locked, *moved.unpinned)):
        if near_spelling.folded(package) in kept:
            yield rep.Finding(rep.KEPT, "the bounds keep it for the person", language, package)
    for d in moved.direct:
        if not table.holds(language, d.package, head.forms):
            absent = "" if table.exists else ", which does not exist"
            what = f"{d.file} names it, and it has no line for {language} in {table.path}{absent}"
            yield rep.Finding(rep.NO_LINE, what, language, d.package, file=d.file)


def by_the_plugins(reader: Reader, moved: Moved, head: Packages) -> Iterator[rep.Finding]:
    """What the environment installed from the head's lock shows."""
    for p in moved.locked:
        for plugin in head.plugins:
            if plugin.package == p.package:
                named = (
                    "" if plugin.named else ", which loads it though its settings do not name it"
                )
                what = f"it declares the plugin `{plugin.plugin}` into {plugin.tool}{named}"
                yield rep.Finding(rep.PLUGIN, what, reader.id, p.package, p.version)
        why = head.plugins_unknown.get((p.package, p.version))
        if why is not None:
            what = f"it may declare a plugin into a check tool: {why}"
            yield rep.Finding(rep.PLUGIN_UNKNOWN, what, reader.id, p.package, p.version)


def by_the_registry(
    reader: Reader, moved: Moved, answer: Answer, measures: Measures
) -> Iterator[rep.Finding]:
    """What the registry, the counts and the list of vulnerabilities show."""
    for p in moved.locked:
        if not _is_read(p, reader):
            continue
        held = answer.held[p.package, p.version]
        found: list[tuple[str, str]] = []
        if not held.exists or held.release is None:
            found.append((rep.MISSING, f"{reader.registry} holds no package of this name"))
        else:
            found += _files(p, held.release, reader)
            found += of_release(held.release, measures)
            if p.package in moved.added:
                found += of_name(held, answer.counts, measures)
        for condition, message in found:
            yield rep.Finding(condition, message, reader.id, p.package, p.version, p.lock)


def _files(p: Locked, release: Release, reader: Reader) -> Iterator[tuple[str, str]]:
    if not p.digests:
        yield rep.FILES, "the lock names no file of it, or gives one no digest, to compare"
    elif isinstance(release.digests, Unavailable):
        yield rep.FILES, f"its files cannot be compared: {release.digests.why}"
    else:
        others = [d for d in p.digests if d not in release.digests]
        if others:
            yield rep.FILES, f"the lock pins a file {reader.registry} does not hold: {others[0]}"


def of_release(release: Release, measures: Measures) -> Iterator[tuple[str, str]]:
    """What fails a version, each by its condition: its age, its vulnerabilities and its
    licence."""
    bounds, published = measures.bounds, release.published
    if isinstance(published, Unavailable):
        yield rep.AGE, f"its age is unknown: {published.why}"
    elif measures.now - published < timedelta(days=bounds.age_days):
        yield rep.AGE, f"public since {published:%Y-%m-%d}, less than {bounds.age_days:g} day(s)"
    known = release.vulnerabilities
    if isinstance(known, Unavailable):
        yield rep.VULNERABILITY, f"its vulnerabilities are unknown: {known.why}"
    elif known:
        yield rep.VULNERABILITY, f"known to be vulnerable: {', '.join(known)}"
    if isinstance(release.licences, Unavailable):
        yield rep.LICENCE, f"its licence is unknown: {release.licences.why}"
        return
    for licence in release.licences:
        try:
            allowed = licence_expression.is_allowed(licence, bounds.licences)
        except licence_expression.Unreadable as exc:
            yield rep.LICENCE, f"its licence `{licence[:200]}` cannot be read: {exc}"
            continue
        if not allowed:
            yield (
                rep.LICENCE,
                f"its licence may be `{licence[:200]}`, which the bounds do not allow",
            )


def of_name(held: Held, counts: Counts | None, measures: Measures) -> Iterator[tuple[str, str]]:
    """What fails a package's name: a use nobody counted, or a more used neighbour."""
    settings = measures.settings
    if counts is None:
        yield rep.UNCOUNTED, "its use was not counted"
        return
    if measures.now.date() - counts.counted > timedelta(days=settings.count_days):
        yield rep.UNCOUNTED, f"the download counts are old, made on {counts.counted}"
        return
    if held.package not in counts.by_package:
        yield rep.UNCOUNTED, "the source of download counts has none for it"
        return
    near = near_spelling.more_used_neighbours(held.package, counts.by_package, settings)
    if near:
        yield rep.NEAR_SPELLING, f"its name is near that of the more used {', '.join(near[:3])}"
