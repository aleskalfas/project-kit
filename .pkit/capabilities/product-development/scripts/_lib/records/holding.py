"""Holding a write before anything is written (DEC-002 points 2 and 11): the location copied twice,
as it stands and as the write would leave it, the configuration the write leaves under both, and
each copy held to the capability's check, which whoever writes hands in, and to the backbone's data
validation, `pkit data validate`, which holds each file to its schema and resolves the references
and ids between them (COR-023, COR-029). A write that adds an error is refused; an error already in
the files is named and refuses nothing, so a file broken by hand never freezes the commands on it; a
warning the write adds is named."""

from __future__ import annotations

import shutil
import tempfile
from collections import Counter
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

from _lib import backbone
from _lib.common import layout, listing
from _lib.common.findings import ERROR, WARNING, Finding, ordered
from _lib.common.root import CONFIG
from _lib.common.writes import Files, Refused

#: The label the findings of the backbone's data validation carry.
DATA = "data"

#: The capability's check: every finding of the project at a root.
Check = Callable[[Path], Sequence[Finding]]


# --- held -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Held:
    """What holding a write found: the errors it adds, which refuse it; the errors already in the
    files, which it leaves; and the warnings it adds."""

    added: tuple[Finding, ...]
    standing: tuple[Finding, ...]
    warnings: tuple[Finding, ...]


def hold(files: Files, check: Check) -> Held:
    """Hold the write `files` to the `check` and to the backbone's data validation, as the files
    stand and as the write would leave them. Raises Refused where the validation cannot be run."""
    written = files.written()
    renamed = {layout.name_of(rel): layout.name_of(to) for rel, to in files.moved.items()}
    under_both = {CONFIG: written[CONFIG]} if CONFIG in written else {}
    staging = Path(tempfile.mkdtemp(prefix="product-development-"))
    try:
        found = _found(files, _staged(files, staging / "before", under_both), check)
        before = [_as_renamed(finding, renamed) for finding in found]
        laid = {**files.images, **written}
        after = _found(files, _staged(files, staging / "after", laid, files.gone), check)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    errors_after = [f for f in after if f.severity == ERROR]
    added = _beyond(errors_after, [f for f in before if f.severity == ERROR])
    standing = [f for f in errors_after if f not in added]
    warned = _beyond(
        [f for f in after if f.severity == WARNING], [f for f in before if f.severity == WARNING]
    )
    return Held(tuple(ordered(added)), tuple(ordered(standing)), tuple(ordered(warned)))


def _as_renamed(finding: Finding, renamed: Mapping[str, str]) -> Finding:
    """The finding `finding` as it reads once each record `renamed` names, by its file's name, has
    its new one, so an error already in a renamed record's file is not taken for one added."""
    location, message = finding.location, finding.message
    for old, new in renamed.items():
        location, message = location.replace(old, new), message.replace(old, new)
    return replace(finding, location=location, message=message)


def _staged(
    files: Files, into: Path, laid: Mapping[str, str | bytes], gone: Collection[str] = ()
) -> Path:
    """A copy, at `into`, of the location's YAML files, its Markdown copies, the pages of its
    sketches and kept views, its reports' pictures and the configuration, those `gone` names left
    out, with `laid` laid over it. A hidden file, such as one a write cut short left, is left out,
    as every command leaves it."""
    try:
        held = (
            listing.files(files.root, files.location)
            if (files.root / files.location).is_dir()
            else []
        )
    except listing.ListingFailed as exc:
        raise Refused(f"the files of `{files.location}` cannot be listed: {exc}") from exc
    copied = [
        rel
        for rel in held
        if (
            rel.endswith((layout.SUFFIX, layout.COPY_SUFFIX))
            or layout.is_page(rel)
            or layout.pictures_report(rel) is not None
        )
        and not listing.hidden(rel)
        and rel not in gone
    ]
    copied += [CONFIG] if (files.root / CONFIG).is_file() else []
    for rel in copied:
        _place(into / rel, (files.root / rel).read_bytes())
    for rel, held_there in laid.items():
        data = held_there if isinstance(held_there, bytes) else held_there.encode("utf-8")
        _place(into / rel, data)
    return into


def _place(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _found(files: Files, staged: Path, check: Check) -> list[Finding]:
    """What the `check` and the backbone's data validation find in the copy `staged`."""
    return [*check(staged), *data_validation(files.root, staged, files.location)]


def data_validation(root: Path, staged: Path, location: str) -> list[Finding]:
    """What `pkit data validate` finds in the location of the copy `staged`, run from the project
    `root`, whose installed capability gives the schemas; its places and messages name the files as
    the project does. Raises Refused where it cannot be run or gives no answer."""
    folder = staged / location
    if not folder.is_dir() or not any(folder.rglob(f"*{layout.SUFFIX}")):
        return []
    try:
        done = backbone.run(
            ["pkit", "data", "validate", str(folder)],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        raise Refused(f"the files cannot be held to `pkit data validate`: {exc}") from exc
    found = _report(str(done.stdout or ""), f"{staged}/")
    failed_silently = done.returncode == 1 and not any(f.severity == ERROR for f in found)
    if done.returncode not in (0, 1) or failed_silently:
        said = (str(done.stderr or "") or str(done.stdout or "")).strip()
        raise Refused(f"`pkit data validate` could not hold the files: {said}")
    return found


def _report(text: str, prefix: str) -> list[Finding]:
    """The findings `pkit data validate` prints, `[<severity>] <file><pointer>` with its message on
    the next line, the copy's folder `prefix` taken out of each."""
    lines = text.splitlines()
    found: list[Finding] = []
    for index, line in enumerate(lines):
        head = line.strip()
        severity, _, place = head.removeprefix("[").partition("] ")
        if not head.startswith("[") or severity not in (ERROR, WARNING):
            continue
        following = (
            lines[index + 1].strip().removeprefix("→").strip() if index + 1 < len(lines) else ""
        )
        found.append(
            Finding(
                severity, _pointed(place.replace(prefix, "")), following.replace(prefix, ""), DATA
            )
        )
    return found


def _pointed(place: str) -> str:
    """A place the data validation names, a file with a JSON Pointer run on after it, as the check
    writes one, `<file>#<pointer>`."""
    cut = place.find(layout.SUFFIX)
    if cut < 0:
        return place
    cut += len(layout.SUFFIX)
    return f"{place[:cut]}#{place[cut:]}" if place[cut:] else place


def _beyond(after: Sequence[Finding], before: Sequence[Finding]) -> list[Finding]:
    """The findings of `after` that `before` does not hold, counted, each told by its severity,
    file, label and message, never its place in the file, which an entry added before it shifts."""

    def key(finding: Finding) -> tuple[str, str, str, str]:
        return finding.severity, finding.location.split("#", 1)[0], finding.label, finding.message

    left = Counter(key(f) for f in before)
    out: list[Finding] = []
    for finding in after:
        if left[key(finding)] > 0:
            left[key(finding)] -= 1
        else:
            out.append(finding)
    return out
