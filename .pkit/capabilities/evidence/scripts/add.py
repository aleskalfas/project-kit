#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml>=0.18",
#   "jsonschema>=4.18",
# ]
# ///
"""Add evidence records to a scope's `evidence.yaml`, whole or not at all.

The contract is the capability's DEC-004-records-added-by-command. Named a
directory, the command writes into the `evidence.yaml` of the scope that
directory lies in (DEC-002's placement rule), or starts one there where no
scope holds it. It adds each record at the end of the `records` list and
leaves the rest of the file as it stood. Before it replaces the file it reads
back the text it is about to write, and writes nothing unless each new record
reads back as given and every earlier record reads back unchanged.

One record: its excerpt arrives on standard input, exactly as it is, and its
other fields are options. Several records: `--records`, and standard input
holds them as one YAML (or JSON) list of whole records, written all or none.
A record the scope already holds unchanged counts as written; a slug it holds
for a different record is refused.

Runs at once on one file each keep their record: the command holds the
scope's lock, an exclusive `flock` on the directory holding its
`evidence.yaml`, while it reads, checks and replaces the file. A caller that
holds that lock already passes `--lock-held`.

Usage:
  printf '%s' "$EXCERPT" | add.py <directory> --id <slug> --source-url <url> \\
      --fetched-at <date> [--title <t>] [--note <n>] [--snapshot <s>] [--lock-held]
  add.py <directory> --records [--lock-held] < records.yaml

Exit codes:
  0  every record written, or already held unchanged
  1  refused; nothing written
  2  usage error (bad arguments, no such directory)
"""

from __future__ import annotations

import argparse
import contextlib
import datetime
import fcntl
import io
import json
import os
import re
import stat
import sys
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap
from ruamel.yaml.error import YAMLError
from ruamel.yaml.scalarstring import DoubleQuotedScalarString, LiteralScalarString

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))
from _lib.records import (
    EVIDENCE_FILE_NAME,
    SCHEMA_VERSION,
    EvidenceParseError,
    parse_document,
    scope_evidence_file,
)

SCHEMA_FILE = _HERE.parent / "schemas" / "evidence-record.schema.json"
# The order a record's fields are written in: DEC-002's example's.
FIELD_ORDER = ("id", "source_url", "fetched_at", "excerpt", "title", "note", "snapshot")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# Wide enough that no value is folded across lines.
NO_FOLDING = 1 << 30
# A new list under `records:` is indented this far past the key, and a record's
# fields this far past its dash, as DEC-002's example has them.
NEW_LIST_INDENT = 2
NEW_ITEM_OFFSET = 2


class Refused(Exception):
    """Raised for a refusal: the message says why, and nothing was written."""


@dataclass(frozen=True)
class _Layout:
    """Where a block list's items stand: the column of each dash, and of each
    item's first field."""

    dash_col: int
    content_col: int


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    fields = {name: getattr(args, name) for name in FIELD_ORDER if name != "excerpt"}
    if args.records and any(value is not None for value in fields.values()):
        parser.error("--records takes the records from standard input; give no field options")

    directory = args.directory.resolve()
    if not directory.is_dir():
        print(f"evidence: not a directory: {args.directory}", file=sys.stderr)
        return 2

    try:
        given = _read_records() if args.records else [_read_record(fields)]
        _check_given(given)
        with _scope_lock(directory, held=args.lock_held) as evidence_file:
            outcome = _add(evidence_file, given)
    # An OSError, such as one taking the lock or writing the file, writes nothing too:
    # `_replace` renames a whole file into place or leaves the old one as it stood.
    except (Refused, OSError) as exc:
        print(f"evidence: refused, nothing written: {exc}", file=sys.stderr)
        return 1

    shown = _shown(evidence_file)
    for slug in outcome.added:
        print(f"evidence: added {slug} to {shown}")
    for slug in outcome.held:
        print(f"evidence: {slug} already held in {shown}, unchanged")
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Add evidence records to the evidence.yaml of the scope a directory "
        "lies in, whole or not at all. One record's excerpt is read from standard input.",
    )
    parser.add_argument(
        "directory",
        type=Path,
        help="A directory: the record goes into the scope it lies in, or a new "
        "evidence.yaml there where no scope holds it.",
    )
    parser.add_argument("--id", help="The record's slug, cited as [ev:<slug>].")
    parser.add_argument("--source-url", dest="source_url", help="Where the excerpt came from.")
    parser.add_argument(
        "--fetched-at", dest="fetched_at", help="The day it was fetched: YYYY-MM-DD."
    )
    parser.add_argument("--title", help="Optional human-readable label.")
    parser.add_argument("--note", help="Optional note on what the fact is about.")
    parser.add_argument("--snapshot", help="Optional path or URL of a copy of the source.")
    parser.add_argument(
        "--records",
        action="store_true",
        help="Read several whole records from standard input, as one YAML or JSON list, "
        "and write all of them or none.",
    )
    parser.add_argument(
        "--lock-held",
        action="store_true",
        help="The caller holds the scope's lock (an exclusive flock on the directory "
        "holding its evidence.yaml), so the command takes none of its own.",
    )
    return parser


# --- what the caller gives ---------------------------------------------------------------


def _stdin_text() -> str:
    """Standard input, as it arrived: read as bytes, so no line break is translated."""
    if sys.stdin is None or sys.stdin.isatty():
        raise Refused("nothing on standard input; pipe the excerpt, or the records, into it.")
    try:
        return sys.stdin.buffer.read().decode("utf-8")
    except UnicodeDecodeError as exc:
        raise Refused(f"standard input is not UTF-8 text: {exc}") from exc


def _read_record(fields: dict[str, str | None]) -> dict[str, Any]:
    """One record: the fields given as options, the excerpt from standard input."""
    record: dict[str, Any] = {name: value for name, value in fields.items() if value is not None}
    record["excerpt"] = _stdin_text()
    return record


def _read_records() -> list[dict[str, Any]]:
    """Several records: standard input holds them as one YAML or JSON list."""
    text = _stdin_text()
    try:
        data = YAML(typ="safe").load(text)
    except YAMLError as exc:
        raise Refused(f"the records on standard input are not YAML: {exc}") from exc
    except ValueError as exc:  # a value the loader cannot build, such as 2026-02-30
        raise Refused(
            "a value in the records on standard input cannot be read, such as a date "
            f"that does not exist: {exc}"
        ) from exc
    if not isinstance(data, list) or not data:
        raise Refused("standard input must hold a list of one or more records.")
    records: list[dict[str, Any]] = []
    for number, item in enumerate(data, 1):
        if not isinstance(item, dict):
            raise Refused(f"record {number} on standard input is not a mapping.")
        records.append(_as_text(item))
    return records


def _as_text(record: dict[Any, Any]) -> dict[Any, Any]:
    """`record` with each date YAML read as a date given back as its ISO text, as a
    record's fields are text (DEC-002)."""
    return {
        key: value.isoformat() if isinstance(value, datetime.date) else value
        for key, value in record.items()
    }


def _check_given(records: list[dict[str, Any]]) -> None:
    """Refuse an empty excerpt, a record the schema rejects, and a slug given twice."""
    validator = Draft202012Validator(_entry_schema())
    seen: set[str] = set()
    for number, record in enumerate(records, 1):
        label = _label(number, record, len(records))
        if record.get("excerpt") == "":
            raise Refused(f"{label}: the excerpt is empty.")
        errors = list(validator.iter_errors(record))
        if errors:
            reasons = "; ".join(_schema_reason(error) for error in errors)
            raise Refused(f"{label}: the record schema rejects it: {reasons}")
        slug = record["id"]
        if slug in seen:
            raise Refused(f"slug {slug!r} is given more than once.")
        seen.add(slug)


def _entry_schema() -> dict[str, Any]:
    """The schema of one record, from the capability's companion schema."""
    return json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))["$defs"]["entry"]


def _schema_reason(error: Any) -> str:
    field = ".".join(str(part) for part in error.path)
    return f"{field}: {error.message}" if field else error.message


def _label(number: int, record: dict[str, Any], count: int) -> str:
    slug = record.get("id")
    named = f"record {slug!r}" if isinstance(slug, str) else "the record"
    return f"{named} (record {number} of {count})" if count > 1 else named


# --- the lock -----------------------------------------------------------------------------


@contextlib.contextmanager
def _scope_lock(directory: Path, *, held: bool) -> Iterator[Path]:
    """Hold the scope's lock and yield the evidence.yaml to write.

    The lock is an exclusive `flock` on the directory holding the scope's file,
    or the one that will. A run that waited finds the scope again under the lock,
    since another run may have started a file nearer `directory` meanwhile."""
    if held:
        yield _target(directory)
        return
    while True:
        target = _target(directory)
        handle = os.open(target.parent, os.O_RDONLY)
        try:
            fcntl.flock(handle, fcntl.LOCK_EX)
            if _target(directory) == target:
                yield target
                return
        finally:
            os.close(handle)


def _target(directory: Path) -> Path:
    """The evidence.yaml of the scope `directory` lies in, or a new one in it."""
    return scope_evidence_file(directory) or directory / EVIDENCE_FILE_NAME


# --- the write ----------------------------------------------------------------------------


@dataclass(frozen=True)
class _Outcome:
    added: list[str]
    held: list[str]


def _add(evidence_file: Path, given: list[dict[str, Any]]) -> _Outcome:
    """Add the records `given` that the scope does not hold, or refuse and write nothing."""
    old = _read_file(evidence_file)
    held_records = parse_document(old)["records"] if old is not None else []
    held_by_slug: dict[Any, list[dict[str, Any]]] = {}
    for record in held_records:
        held_by_slug.setdefault(record.get("id"), []).append(_as_text(record))

    new: list[dict[str, Any]] = []
    held: list[str] = []
    for record in given:
        same_slug = held_by_slug.get(record["id"], [])
        if not same_slug:
            new.append(record)
        elif all(existing == record for existing in same_slug):
            held.append(record["id"])
        else:
            raise Refused(f"the scope already holds slug {record['id']!r} for a different record.")

    if new:
        _replace(evidence_file, _text_with(old, new), existed=old is not None)
    return _Outcome(added=[record["id"] for record in new], held=held)


def _read_file(evidence_file: Path) -> str | None:
    """The file's text as it stands, line breaks untranslated, or None where there is none."""
    try:
        raw = evidence_file.read_bytes()
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise Refused(f"could not read {evidence_file}: {exc}") from exc
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise Refused(f"{evidence_file} is not UTF-8 text: {exc}") from exc
    try:
        parse_document(text)
    except EvidenceParseError as exc:
        raise Refused(f"{evidence_file}: {exc}") from exc
    return text


def _text_with(old: str | None, new: list[dict[str, Any]]) -> str:
    """The file's text with the records `new` added at the end of its list, the rest as it
    stood, which reads back as the old records followed by `new`; or refuse."""
    candidates = _candidates(old)
    newline = _newline(old or "")
    for style in (_PREFERRED, _DOUBLE_QUOTED):
        for head, layout, tail in candidates:
            inserted = "".join(_record_text(record, layout, style, newline) for record in new)
            text = head + inserted + tail
            if _reads_back(text, old, new):
                return text
    raise Refused(
        "the records could not be added at the end of the list without changing what the "
        "file holds; add them by hand."
    )


def _candidates(old: str | None) -> list[tuple[str, _Layout, str]]:
    """The places a record may go, each as the text before it, the layout of its list,
    and the text after it; the nearest the list's last record first."""
    if old is None:
        start = f"schema_version: {SCHEMA_VERSION}\nrecords:\n"
        return [(start, _Layout(NEW_LIST_INDENT, NEW_LIST_INDENT + NEW_ITEM_OFFSET), "")]
    try:
        data = YAML().load(old)
    except (YAMLError, ValueError) as exc:
        raise Refused(f"the file cannot be parsed: {exc}") from exc
    try:
        return _places(old, data)
    except (IndexError, ValueError) as exc:
        raise Refused("could not find where the file's list of records ends.") from exc


def _places(old: str, data: Any) -> list[tuple[str, _Layout, str]]:
    """`_candidates` for a file that exists, its round-trip reading `data`."""
    key_line, key_col = data.lc.key("records")
    value_line, value_col = data.lc.value("records")
    lines = old.split("\n")
    if lines[value_line][value_col:].startswith("["):
        return [_after_flow_list(old, lines, key_col, value_line, value_col, data["records"])]
    records = data["records"]
    _, last_col = records.lc.item(len(records) - 1)
    layout = _Layout(dash_col=records.lc.col, content_col=last_col)
    end = _list_end(lines, key_line, key_col, layout.dash_col)
    last = max(
        index
        for index in range(key_line + 1, end)
        if lines[index].strip() and not _comment_at_or_left_of(lines[index], key_col)
    )
    offsets = sorted({min(_offset(lines, index), len(old)) for index in (last + 1, end)})
    return [_split_at(old, offset, layout) for offset in offsets]


def _after_flow_list(
    old: str, lines: list[str], key_col: int, line: int, col: int, records: list[Any]
) -> tuple[str, _Layout, str]:
    """An empty flow list, `records: []`, turned into a block list: the brackets go and
    the records follow the key's line, whatever comment it carries."""
    if records:
        raise Refused(
            "'records' is a flow-style list that holds records; adding to it would "
            "rewrite them. Write it as a block list, or add the record by hand."
        )
    start = _offset(lines, line) + col
    close = old.index("]", start)
    line_end = old.find("\n", close)
    line_end = len(old) if line_end == -1 else line_end
    head = old[:start].rstrip(" \t") + old[close + 1 : line_end].rstrip("\r")
    newline = _newline(old)
    tail = old[line_end + 1 :] if line_end < len(old) else ""
    dash_col = key_col + NEW_LIST_INDENT
    return head + newline, _Layout(dash_col, dash_col + NEW_ITEM_OFFSET), tail


def _list_end(lines: list[str], key_line: int, key_col: int, dash_col: int) -> int:
    """The index of the first line after the list under the key on `key_line`, or the
    number of lines: the first line of content at or left of the key's column that is
    not an item of the list."""
    for index in range(key_line + 1, len(lines)):
        line = lines[index].rstrip("\r")
        if not line.strip() or _comment_at_or_left_of(line, key_col):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if indent > key_col:
            continue
        if (
            indent == dash_col
            and line[dash_col] == "-"
            and line[dash_col + 1 : dash_col + 2] in ("", " ", "\t")
        ):
            continue
        return index
    return len(lines)


def _comment_at_or_left_of(line: str, col: int) -> bool:
    """Whether `line` is a comment starting at or left of `col`: no block scalar's line,
    which stands right of its key."""
    stripped = line.lstrip(" ")
    return stripped.startswith("#") and len(line) - len(stripped) <= col


def _offset(lines: list[str], index: int) -> int:
    """Where line `index` starts in the text `lines` were split from, by line feeds: past
    its end where there is no such line."""
    return sum(len(text) + 1 for text in lines[:index])


def _split_at(old: str, offset: int, layout: _Layout) -> tuple[str, _Layout, str]:
    """The text before and after `offset`, the text before ending in a line break."""
    if offset >= len(old):
        head = old if old.endswith("\n") else old + _newline(old)
        return head, layout, ""
    return old[:offset], layout, old[offset:]


def _newline(text: str) -> str:
    """The line break a text uses: CR LF where it holds one, else LF."""
    return "\r\n" if "\r\n" in text else "\n"


# How a record's excerpt is written: as a literal block where it holds a line break, as
# YAML likes best otherwise; or always double-quoted, which every text survives.
_PREFERRED = "preferred"
_DOUBLE_QUOTED = "double-quoted"


def _record_text(record: dict[str, Any], layout: _Layout, style: str, newline: str) -> str:
    """One record as an item of a block list laid out as `layout`, each line ended by
    `newline`."""
    mapping = CommentedMap()
    for name in FIELD_ORDER:
        if name in record:
            mapping[name] = _written(name, record[name], style)
    yaml = YAML()
    yaml.width = NO_FOLDING
    yaml.indent(mapping=2, sequence=4, offset=2)
    buffer = io.StringIO()
    yaml.dump(mapping, buffer)
    lines = buffer.getvalue().split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if lines and lines[-1] == "...":  # the end of a document the dump alone needs
        lines.pop()
    gap = " " * (layout.content_col - layout.dash_col - 1)
    out = [" " * layout.dash_col + "-" + gap + lines[0]]
    out.extend(" " * layout.content_col + line if line else "" for line in lines[1:])
    return "".join(line + newline for line in out)


def _written(name: str, value: str, style: str) -> Any:
    """The value as the dump should write it."""
    if name == "fetched_at" and DATE_RE.match(value):
        with contextlib.suppress(ValueError):
            return datetime.date.fromisoformat(value)  # unquoted, as an author writes it
    if name != "excerpt":
        return value
    if style == _DOUBLE_QUOTED:
        return DoubleQuotedScalarString(value)
    return LiteralScalarString(value) if "\n" in value else value


def _reads_back(text: str, old: str | None, new: list[dict[str, Any]]) -> bool:
    """Whether `text` reads as the old file's records unchanged, then `new` as given, and
    the rest of the old file's mapping unchanged."""
    try:
        data = parse_document(text)
    except EvidenceParseError:
        return False
    before = parse_document(old) if old is not None else {"records": []}
    held = before["records"]
    records = data["records"]
    rest = {key: value for key, value in data.items() if key != "records"}
    rest_before = {key: value for key, value in before.items() if key != "records"}
    if old is None:
        rest_before = {"schema_version": SCHEMA_VERSION}
    return (
        rest == rest_before
        and len(records) == len(held) + len(new)
        and records[: len(held)] == held
        and [_as_text(record) for record in records[len(held) :]] == new
    )


def _replace(evidence_file: Path, text: str, *, existed: bool) -> None:
    """Write `text` to a temporary file beside the real one and rename it into place, so a
    reader sees the old file or the new one, never half of either."""
    real = Path(os.path.realpath(evidence_file))
    if existed:
        mode = stat.S_IMODE(real.stat().st_mode)
    else:
        umask = os.umask(0)
        os.umask(umask)
        mode = 0o666 & ~umask
    handle, temporary = tempfile.mkstemp(dir=real.parent, prefix=f".{real.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(text.encode("utf-8"))
            out.flush()
            os.fsync(out.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, real)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temporary)
        raise


def _shown(path: Path) -> str:
    """`path` as the caller can read it: from the current directory where it lies below it."""
    try:
        return str(path.relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(path)


if __name__ == "__main__":
    sys.exit(main())
