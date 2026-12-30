"""What `pkit delegation check-diff` finds: whether a change raises the setting, and what
the raised setting lacks (ADR-126 point 6)."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from project_kit import default_branch as db
from project_kit import friction_discovery as fd
from project_kit.commit_contributions import commit_named
from project_kit.decisions_landing import NoAnswer, landing_tree
from project_kit.delegation import raises, words
from project_kit.delegation.reading import reading_of, said, setting_at
from project_kit.friction_check import printable
from project_kit.friction_git import CommitTree, FrictionCheckError
from project_kit.working_tree import working_tree


@dataclass(frozen=True)
class Checked:
    """`fault` says why the change's setting cannot be read, so nobody can tell whether it
    is raised. `words` are the raised setting's, and empty where nothing is raised."""

    warnings: tuple[str, ...]
    raises: tuple[str, ...] = ()
    lacks: tuple[str, ...] = ()
    words: tuple[str, ...] = ()
    fault: str | None = None

    @property
    def fails(self) -> bool:
        return bool(self.fault or self.lacks)


def check(root: Path, base_ref: str | None, head_rev: str | None) -> Checked:
    """Compare the setting the working tree holds with the one where its branch left the
    base, or, for a commit named, what its merge into the base would leave with the base.
    Raises `NoAnswer` where there is nothing to compare."""
    try:
        head = None if head_rev is None else commit_named(root, head_rev, "--head")
        settled = db.settled(root, base_ref, head_rev=head or "HEAD")
        base = settled.base
        if base.problem is not None or base.tip is None or base.fork is None:
            raise NoAnswer(base.problem or f"the base {base.ref!r} cannot be compared.")
        before = base.fork if head is None else base.tip
        with CommitTree(root, before) as was, _changed(root, base.tip, head) as now:
            return _checked(root, settled, was, now)
    except FrictionCheckError as exc:
        raise NoAnswer(exc.message) from exc


@contextmanager
def _changed(root: Path, tip: str, head: str | None) -> Generator[fd.RepositoryTree]:
    if head is None:
        yield working_tree(root)
    else:
        with CommitTree(root, landing_tree(root, tip, head)) as tree:
            yield tree


def _checked(
    root: Path, settled: db.Settled, was: fd.RepositoryTree, now: fd.RepositoryTree
) -> Checked:
    warnings = tuple(settled.warnings)
    before, after = setting_at(root, was), setting_at(root, now)
    if after.agrees_with(before):
        return Checked(warnings)
    if after.faults:
        return Checked(warnings, fault=" ".join(said(fault) for fault in after.faults))
    found = raises.raised(before, after)
    if not found:
        return Checked(warnings)
    return Checked(
        warnings,
        tuple(each.says for each in found),
        raises.lacks(found, after.setting),
        words.of(reading_of(root, now, settled.default_branch, after)),
    )


def render(checked: Checked) -> str:
    if checked.fault is not None:
        lines = [
            "The change's delegation setting cannot be read, so nobody can tell whether it "
            f"lets agents decide more: {checked.fault}"
        ]
    elif not checked.raises:
        lines = ["The change does not raise the delegation setting."]
    else:
        lines = ["The change RAISES the delegation setting, so a person authorises its merge:"]
        lines += [f"  - {each}" for each in checked.raises]
        if checked.lacks:
            lines += ["", "It lacks what the raised level needs:"]
            lines += [f"  - {each}" for each in checked.lacks]
        lines += ["", "What the person who authorises it is shown:"]
        lines += [f"  - {each}" for each in checked.words]
    return "\n".join(printable(line.replace("\n", " ")) for line in lines) + "\n"
