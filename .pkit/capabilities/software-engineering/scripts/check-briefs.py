#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
# ]
# ///
"""software-engineering capability — check-briefs: the validator that holds each design brief
to its form ([software-engineering:DEC-020-design-brief] point 2).

A design brief is a decision record whose front matter carries `design-brief: true`. The
check reads each one of the project's own in the working tree, committed or not, and fails
one that:

- is over three pages, counted as 1,450 words from its opening to the end of its Rationale,
  each picture counting as 200, or whose opening holds more than 250 words;
- lacks a section, the main picture or the line that keeps its acceptance for the person;
- holds a picture identical to an example the capability ships.

It skips a superseded brief. A record without the field is no brief to it, so the summary
names each brief it read: one it leaves out lacks the field.

Run as the `software-engineering:briefs` member of `pkit validate` with `--json`, which
prints the findings document, and by whoever starts the architect on a brief. A query:
read-only, offline. Its environment is uv's, which `pkit sync` prepares.

Usage:
  pkit software-engineering check-briefs          each brief, its size and the findings
  pkit software-engineering check-briefs --json   the findings document {summary, findings}

Exit codes:
  0  answered; without --json, also: no error found
  1  without --json: an error found
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

from _lib import brief_form, brief_text, own_records
from _lib.conventions import OVERLAY

FIELD = "design-brief"
EXAMPLES = _HERE.parent / "design-brief" / "examples"

ERROR, WARNING = "error", "warning"

_RECORD = re.compile(r"\A---[ \t]*\n(?P<matter>.*?\n)---[ \t]*(?:\n|\Z)(?P<body>.*)", re.DOTALL)
_NAMES_FIELD = re.compile(rf"^['\"]?{FIELD}['\"]?\s*:", re.MULTILINE)


@dataclass(frozen=True)
class Finding:
    severity: str
    location: str
    message: str

    def as_json(self) -> dict[str, str]:
        return {"severity": self.severity, "location": self.location, "message": self.message}


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit software-engineering check-briefs",
        description=(
            "Check each design brief against its form: three pages, its sections, its main "
            "picture, the line that keeps its acceptance for the person, and no picture left "
            "as the shipped example (software-engineering DEC-020 point 2). Exits 1 where a "
            "brief breaks it, and 0 with --json, whose document says so."
        ),
        epilog="Example: pkit software-engineering check-briefs",
    )
    parser.add_argument("--json", action="store_true", help="Print the findings document.")
    args = parser.parse_args()
    summary, findings = check(Path.cwd())
    if args.json:
        document = {"summary": summary, "findings": [f.as_json() for f in findings]}
        print(json.dumps(document, indent=2, ensure_ascii=False))
        return 0
    for line in summary:
        print(line)
    for finding in findings:
        print(f"{finding.severity}  {finding.location}  {finding.message}")
    return 1 if any(finding.severity == ERROR for finding in findings) else 0


def check(root: Path) -> tuple[list[str], list[Finding]]:
    """The summary, a line for each brief read, and the findings for the project at `root`."""
    findings: list[Finding] = []
    records = own_records.paths(root)
    try:
        records.extend(own_records.architecture_paths(root))
    except own_records.FolderUntold as exc:
        findings.append(Finding(ERROR, OVERLAY, f"no architecture record is checked: {exc}"))
    examples = {path.name: path.read_bytes() for path in sorted(EXAMPLES.glob("*.svg"))}
    sizes: list[str] = []
    for record in dict.fromkeys(records):
        body, problems = marked_body(root, record)
        findings.extend(problems)
        if body is None:
            continue
        brief = brief_text.read(body)
        files = picture_files(root, record, brief)
        findings.extend(
            Finding(ERROR, record, f"this design brief breaks its form: {fault}")
            for fault in brief_form.faults(brief, files, examples)
        )
        findings.extend(
            Finding(WARNING, record, doubt) for doubt in brief_form.unread_pictures(files)
        )
        sizes.append(f"  {record}: {_size_line(brief_form.size(brief))}")
    return [f"{len(sizes)} design brief(s) checked", *sizes], findings


def _size_line(size: brief_form.Size) -> str:
    return (
        f"{size.counted:,} of {brief_form.MOST_WORDS:,} words, {size.pictures} picture(s) "
        f"among them at {brief_form.PICTURE_WORDS} each; its opening "
        f"{size.opening:,} of {brief_form.MOST_OPENING_WORDS}"
    )


def marked_body(root: Path, record: str) -> tuple[str | None, list[Finding]]:
    """The Markdown of the record where it is a design brief in force, else None, with what
    kept the check from telling."""
    try:
        text = (root / record).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        return None, [Finding(WARNING, record, f"it cannot be read, so not checked: {exc}")]
    parts = _RECORD.match(text)
    if parts is None or not _NAMES_FIELD.search(parts["matter"]):
        return None, []
    try:
        matter: Any = YAML(typ="safe").load(parts["matter"])
    except YAMLError as exc:
        why = " ".join(str(exc).split())
        return None, [Finding(ERROR, record, f"its front matter does not read: {why}")]
    marked = matter.get(FIELD) if isinstance(matter, Mapping) else None
    if marked is not True:
        if marked in (False, None):
            return None, []
        why = f"`{FIELD}: {marked}` marks no design brief, so it is not checked: write `true`"
        return None, [Finding(WARNING, record, why)]
    return (None if matter.get("status") == "superseded" else parts["body"]), []


def picture_files(
    root: Path, record: str, brief: brief_text.BriefText
) -> dict[str, brief_form.PictureFile]:
    """What the file of each picture the brief names holds, by the target it names."""
    targets = [p.target for section in brief.sections for p in section.pictures]
    return {
        target: _picture_file(root, record, target)
        for target in dict.fromkeys(targets)
        if target is not None
    }


def _picture_file(root: Path, record: str, target: str) -> brief_form.PictureFile:
    parts = urlsplit(target)
    if parts.scheme or parts.netloc:
        return brief_form.PictureFile(None, "lies on the network or in the text", elsewhere=True)
    named = unquote(parts.path)
    folder = root if named.startswith("/") else (root / record).parent
    path = (folder / named.lstrip("/")).resolve()
    if not named or not path.is_relative_to(root.resolve()):
        return brief_form.PictureFile(None, "names no file in the repository")
    try:
        return brief_form.PictureFile(path.read_bytes())
    except OSError:
        return brief_form.PictureFile(None, "names a file that is not there")


if __name__ == "__main__":
    sys.exit(main())
