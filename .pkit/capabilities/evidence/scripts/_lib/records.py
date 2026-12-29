"""Where a scope's records live, and how its `evidence.yaml` is read.

One rule for both commands: the validator reads a scope's records by it, and
`add` writes into the scope it finds by it ([evidence:DEC-002-evidence-record-schema],
[evidence:DEC-004-records-added-by-command]).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

EVIDENCE_FILE_NAME = "evidence.yaml"
SCHEMA_VERSION = 1


class EvidenceParseError(Exception):
    """Raised when evidence.yaml fails to parse or fails the wrapped-shape check."""


def scope_evidence_file(directory: Path) -> Path | None:
    """The evidence.yaml of the scope `directory` lies in, or None.

    That is the nearest one from `directory` upwards (DEC-002).
    """
    for candidate in (directory, *directory.parents):
        evidence_file = candidate / EVIDENCE_FILE_NAME
        if evidence_file.is_file():
            return evidence_file
    return None


def parse_document(text: str) -> dict[str, Any]:
    """The top-level mapping of an evidence.yaml text, its `records` a list of mappings.

    Tolerates an empty `records: []` (zero records is valid, just unusual).
    A missing `records`, or one with no value, is no list, so it is malformed
    (DEC-002's wrapped shape). Raises EvidenceParseError on malformed input,
    a value the loader cannot build among it.
    """
    try:
        data = YAML(typ="safe").load(text)
    except YAMLError as exc:
        raise EvidenceParseError(f"YAML parse error: {exc}") from exc
    except ValueError as exc:  # a value the loader cannot build, such as 2026-02-30
        raise EvidenceParseError(
            f"YAML parse error: a value cannot be read, such as a date that does not exist: {exc}"
        ) from exc

    if not isinstance(data, dict):
        raise EvidenceParseError("top-level must be a mapping with 'schema_version' and 'records'.")
    if data.get("schema_version") != SCHEMA_VERSION:
        raise EvidenceParseError(
            f"unsupported schema_version: {data.get('schema_version')!r} "
            f"(expected {SCHEMA_VERSION})."
        )
    if "records" not in data:
        raise EvidenceParseError("no top-level 'records' list.")
    records = data["records"]
    if not isinstance(records, list):
        raise EvidenceParseError("'records' must be a list.")
    for idx, rec in enumerate(records, 1):
        if not isinstance(rec, dict):
            raise EvidenceParseError(f"records[{idx}] must be a mapping.")
    return data
