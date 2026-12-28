"""A harness's import token in the text of a rules file (ADR-076 points 1 and 5; ADR-123 point 5).

An import token is a word outside code that opens with the prefix an adapter's
`loaded_rules:` declares in its `entry:`. A harness that imports files may read one in
a rules file as an import of its own. This module finds them (`find`), for three readers:

- **A loaded set's body** (`loaded_set_findings`): an error of validation's `rule-sets`
  member, since the set's owner writes no import there.
- **The project's plain rules file** (`plain_file_findings`): a warning of the same
  member, since a session follows the import and a run whose agent's instructions carry
  the file cannot.
- **The carried rules** (`carried_rules`): what refuses such a run.

Where no adapter declares a prefix, nothing is found, so no harness's syntax is written
into the backbone.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

from project_kit import document_parts, loaded_rules
from project_kit import loaded_rule_sets as lrs
from project_kit import rule_sets as rs
from project_kit.line_breaks import universal_newlines


@dataclass(frozen=True)
class ImportToken:
    """One import token: the line of the text it stands on, from 1, and the token."""

    line: int
    text: str


def find(text: str, prefixes: Sequence[str]) -> Iterator[ImportToken]:
    """Each token of `text` outside code and comments that opens with one of `prefixes`.
    A path in backticks is code, and an address such as `name@example.com` opens with
    none."""
    if not prefixes:
        return
    opened = "|".join(re.escape(prefix) for prefix in prefixes)
    prose = document_parts.running_text(text)
    for match in re.finditer(rf"(?<!\S)(?:{opened})\S*", prose):
        yield ImportToken(prose.count("\n", 0, match.start()) + 1, match.group(0))


def loaded_set_findings(
    target_root: Path, discovery: rs.RuleSetDiscovery
) -> Iterable[rs.RuleSetFinding]:
    """Each import token of a registered adapter in any loaded set's body, core's included
    (ADR-076 point 1)."""
    prefixes = loaded_rules.delivery_forms(target_root).prefixes
    for rule_set in lrs.loaded_sets(discovery):
        for token in find(rule_set.body, prefixes):
            yield rs.RuleSetFinding(
                rule_set.path,
                "",
                rs.Severity.ERROR,
                rs.RuleSetFindingKind.LOADED_IMPORT_TOKEN,
                f"line {token.line} of the set's body holds {token.text!r} outside code. It "
                f"opens with an import token of the harness the registered adapters declare, "
                f"so a session that loads the file could read it as an import of its own "
                f"(ADR-076 point 1). Put it in backticks, or reword it.",
            )


def plain_file_findings(
    target_root: Path, discovery: rs.RuleSetDiscovery
) -> Iterable[rs.RuleSetFinding]:
    """Each import token of a registered adapter in the project's rules kept as a plain
    file (ADR-076 point 5). A file that cannot be read as text gives none."""
    own = loaded_rules.project_plain_file(loaded_rules.loaded_files(target_root, discovery))
    if own is None or not own.present:
        return
    try:
        text = universal_newlines((target_root / own.path).read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError):
        return
    for token in find(text, loaded_rules.delivery_forms(target_root).prefixes):
        yield rs.RuleSetFinding(
            own.path,
            "",
            rs.Severity.WARNING,
            rs.RuleSetFindingKind.PLAIN_FILE_IMPORT,
            f"line {token.line} holds {token.text!r} outside code, which a session follows as "
            f"an import. A run nobody can answer carries this file in its agent's "
            f"instructions, where no import is followed, so it is refused "
            f"(ADR-123 point 5). Put it in backticks, reword it, or write here what it imports.",
        )
