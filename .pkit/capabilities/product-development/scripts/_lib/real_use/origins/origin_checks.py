"""What the check finds broken in what a product's file of links keeps beside its links, as errors,
whether a command or a hand edit wrote it (product-development DEC-020 point 3; DEC-002 points 6
and 11): an element it says is invented, or takes after a thing by name, that the product does not
hold; an element of the product said to be invented, with nothing new named, that takes after
something; a used thing left out on purpose that it does not hold, or that is another product's; and
either said twice, with neither dropped. Each finding's label is listed in the README's "The
check"."""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

from _lib.common import ids
from _lib.common.findings import ERROR, Finding
from _lib.common.model import Holdings, Record
from _lib.real_use.origins import invented, kept_names, left_out, origins
from _lib.real_use.origins.origins import Kept
from _lib.real_use.takes_after import field_said, takes_after_checks
from _lib.real_use.takes_after.field_said import Field
from _lib.records.elements import elements


def findings(root: Path, held: Holdings) -> list[Finding]:
    """Every finding of the location's files of links but those of their links."""
    found: list[Finding] = []
    for file_id, record in held.of_kind(ids.TAKES_AFTER_NAMESPACE).items():
        named = ids.named(file_id)
        if named is None or named.product is None:
            continue
        field = field_said.of_product(root, held, named.product)
        keeps = origins.read(held, record.data, field)
        found += _Checking(
            record.rel, field, keeps, elements.by_number(held, named.product)
        ).findings()
    return found


@dataclass(frozen=True)
class _Checking:
    """A file of links under the check, with what its product keeps of its field, and the product's
    elements, by their numbers."""

    rel: str
    field: Field
    keeps: Kept
    elements: Mapping[int, Record]

    def findings(self) -> Iterator[Finding]:
        for each in (*self.keeps.names, *self.keeps.invented):
            if each.element_id is None:
                message = (
                    f"the file of links names the element {each.element}, and the product "
                    f"`{self.field.product}` holds no element of that number"
                )
                yield self._found(each.at, invented.ELEMENT, message, "refers")
        for each in invented.standing(self.keeps.invented):
            record, after = self.elements.get(each.element), self.keeps.origin(each.element).after
            if each.new is None and after and record and elements.in_the_product_model(record.data):
                message = (
                    f"the element `{each.element_id}` is said to be invented, with nothing new "
                    f"named, and takes after {after[0].name}: say what is new in it, `pkit product "
                    f"element invented change --new`, or drop one of the two"
                )
                yield self._found(each.at, invented.ELEMENT, message, "takes-after")
        for each in self.keeps.left_out:
            wrong = takes_after_checks.wrong_thing(self.field, each.thing.id)
            if wrong is not None:
                message = f"what the product leaves out on purpose names {wrong.said}"
                yield self._found(each.at, left_out.USED_THING, message, wrong.label)
        names = ((each.at, (each.element, each.name)) for each in self._names())
        yield from self._twice(names, kept_names.NAME, "an element takes after a name")
        said = ((each.at, each.element) for each in invented.standing(self.keeps.invented))
        yield from self._twice(said, invented.ELEMENT, "an element is said to be invented")
        out = ((each.at, each.thing.id) for each in left_out.standing(self.keeps.left_out))
        yield from self._twice(out, left_out.USED_THING, "a used thing is left out")

    def _names(self) -> Iterable[kept_names.KeptName]:
        return kept_names.standing(self.keeps.names)

    def _twice(
        self, said: Iterable[tuple[str, Hashable]], key: str, what: str
    ) -> Iterator[Finding]:
        """Each entry that says again what one before it says, neither dropped."""
        seen: set[Hashable] = set()
        for at, each in said:
            if each in seen:
                message = f"{what} a second time, and the file says it once: take one of them out"
                yield self._found(at, key, message, "takes-after")
            seen.add(each)

    def _found(self, at: str, key: str, message: str, label: str) -> Finding:
        return Finding(ERROR, f"{self.rel}#{at}/{key}", message, label)
