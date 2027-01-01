"""A product's one file of links as the commands that write it take it (product-development DEC-016
point 1): its links, which elements are invented, which used things are left out on purpose, and the
real things a split kept by name, each a list of entries of its own (DEC-020 point 3)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import ids, layout
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping
from _lib.common.writes import Files


@dataclass(frozen=True)
class LinksFile:
    """The file as it stands, or as it starts."""

    record: Record
    started: bool

    def entries(self, key: str) -> list[Mapping[str, Any]]:
        """The entries the file keeps under `key`, those dropped among them."""
        return [as_mapping(each) for each in as_list(self.record.data.get(key))]

    def put(self, files: Files, key: str, index: int, entry: Mapping[str, Any]) -> Record:
        """Put the file into `files` with `entry` as the one at `index` under `key`, a new one
        after the last; the file as it then stands."""
        entries = self.entries(key)
        entries[index : index + 1] = [entry]
        after = Record(self.record.rel, {**self.record.data, key: entries})
        if self.started:
            files.put_new(after.rel, after.data)
        else:
            files.put(after.rel, after.data)
        return after


def of(held: Holdings, product: str) -> LinksFile:
    """The file of links of `product`, as `held` has it, or as it starts where there is none."""
    record = held.of_kind(ids.TAKES_AFTER_NAMESPACE).get(ids.takes_after_id(product))
    return LinksFile(record, False) if record is not None else new(held.location, product)


def new(location: str, product: str) -> LinksFile:
    """The file of links of `product`, as it starts in `location`."""
    file_id = ids.takes_after_id(product)
    started = {"pkit_schema": layout.TAKES_AFTER, "schema_version": 1, "id": file_id}
    return LinksFile(Record(layout.product_record_path(location, product, file_id), started), True)
