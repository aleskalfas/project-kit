"""The names a design proposes, before any code: whether each may be chosen
([software-engineering:DEC-016-technology-choices] point 2). A name passes where its registry
holds it, its use is counted, no more used package's name is near it, and it has a version old
enough, free of known vulnerabilities and under an allowed licence. Nothing else is asked:
the chooser weighs the rest, and the check of the change reads what only a change shows."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import timedelta

from _lib import backbone
from _lib import libraries_judge as judge
from _lib import libraries_registry as registry
from _lib import libraries_report as rep
from _lib.connections import Runner


def run(
    report: rep.Report,
    reader: registry.Reader,
    names: Sequence[str],
    measures: judge.Measures,
    run: Runner = backbone.run,
) -> None:
    """Judge `names`, packages of the reader's language, into `report`."""
    found = registry.ask(reader, [(name, None) for name in names], counts=True, run=run)
    if isinstance(found, str):
        report.fail(rep.NO_ANSWER, f"{reader.registry}: {found}", reader.id)
        return
    candidates = {name: _candidates(found.held[name, None], measures) for name in names}
    asked = [(name, version) for name, versions in candidates.items() for version in versions]
    facts = registry.ask(reader, asked, counts=False, run=run) if asked else None
    if isinstance(facts, str):
        report.fail(rep.NO_ANSWER, f"{reader.registry}: {facts}", reader.id)
        return
    chosen: list[tuple[str, str | None]] = []
    for name in dict.fromkeys(names):
        held = found.held[name, None]
        if not held.exists:
            what = f"{reader.registry} holds no package of this name"
            report.findings.append(rep.Finding(rep.MISSING, what, reader.id, name))
            continue
        for condition, message in judge.of_name(held, found.counts, measures):
            report.findings.append(rep.Finding(condition, message, reader.id, name))
        version, failing = _version(name, candidates[name], facts, measures)
        report.findings += [rep.Finding(c, m, reader.id, name, v) for c, m, v in failing]
        chosen.append((name, version))
    report.read.append(rep.Read(reader.id, reader.registry, packages=tuple(chosen)))


def _candidates(held: registry.Held, measures: judge.Measures) -> list[str]:
    """The versions old enough, the last published first, as many as are asked about."""
    latest = measures.now - timedelta(days=measures.bounds.age_days)
    old = [version for version, published in held.versions if published <= latest]
    return old[: measures.settings.versions]


def _version(
    name: str, versions: list[str], facts: registry.Answer | None, measures: judge.Measures
) -> tuple[str | None, list[tuple[str, str, str | None]]]:
    """The first of `versions` nothing fails, or None with what fails the first of them."""
    if not versions or facts is None:
        days = f"{measures.bounds.age_days:g}"
        return None, [(rep.AGE, f"it has no final version public for {days} day(s)", None)]
    tried = f"; none of the {len(versions)} version(s) last published and old enough passes"
    failing: list[tuple[str, str, str | None]] = []
    for version in versions:
        release = facts.held[name, version].release
        found = [(rep.MISSING, "the registry no longer holds it")]
        if release is not None:
            found = list(judge.of_release(release, measures))
        if not found:
            return version, []
        failing = failing or [(c, f"{m}{tried}", version) for c, m in found]
    return None, failing
