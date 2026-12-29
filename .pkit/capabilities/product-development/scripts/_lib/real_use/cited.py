"""The evidence records what is known of a field cites by their slugs, a statement of a field place
or a tie of a model among it (product-development DEC-002 point 8): each with the passage it quotes,
read from the product's evidence file."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common.reading import as_list, as_text

#: The key what cites keeps its sources under, each by its slug.
SOURCES = "sources"

#: The records of an evidence file, by their slugs.
Evidence = Mapping[str, Mapping[str, Any]]


@dataclass(frozen=True)
class Cited:
    """An evidence record cited: its slug, the passage it quotes, the page it was read on, by
    address and title, the day, and the record's own note. The passage is None where the product's
    evidence file holds no such record."""

    slug: str
    passage: str | None
    address: str = ""
    title: str = ""
    on: str = ""
    note: str = ""


def of(entry: Mapping[str, Any], evidence: Evidence) -> tuple[Cited, ...]:
    """The sources `entry` cites, by the records of `evidence`."""
    return tuple(_cited(str(slug), evidence) for slug in as_list(entry.get(SOURCES)))


def _cited(slug: str, evidence: Evidence) -> Cited:
    record = evidence.get(slug)
    if record is None:
        return Cited(slug, None)
    return Cited(
        slug=slug,
        passage=as_text(record.get("excerpt")) or "",
        address=as_text(record.get("source_url")) or "",
        title=as_text(record.get("title")) or "",
        on=as_text(record.get("fetched_at")) or "",
        note=as_text(record.get("note")) or "",
    )
