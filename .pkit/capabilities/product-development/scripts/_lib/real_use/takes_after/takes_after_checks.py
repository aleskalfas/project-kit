"""What the check finds broken in what a product's elements take after, as errors, whether a command
or a hand edit wrote it (product-development DEC-016 point 1; DEC-002 point 11): a link that names
an element, a used thing or a model the product does not hold, or one of another product; and two
links of one element to one thing, neither dropped, since the two tell a link. A thing or a model
that was set aside is held, so a link to it stands. What a link keeps of the field is as it stood
once, and is held to nothing. Each finding's label is listed in the README's "The check"."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from _lib.common import ids
from _lib.common.findings import ERROR, Finding
from _lib.common.model import Holdings
from _lib.real_use.models import field_model_checks
from _lib.real_use.models.field_model_checks import Wrong
from _lib.real_use.takes_after import field_said, takes_after
from _lib.real_use.takes_after.field_said import Field
from _lib.real_use.takes_after.takes_after import Link


def findings(root: Path, held: Holdings) -> list[Finding]:
    """Every finding of the location's files of links."""
    found: list[Finding] = []
    for file_id, record in held.of_kind(ids.TAKES_AFTER_NAMESPACE).items():
        named = ids.named(file_id)
        if named is None or named.product is None:
            continue
        field = field_said.of_product(root, held, named.product)
        links = takes_after.read(held, record.data, field)
        found += _Checking(record.rel, field, links).findings()
    return found


def wrong_thing(field: Field, thing_id: str) -> Wrong | None:
    """What is wrong with naming the used thing `thing_id` in what belongs to the product of
    `field`; None where nothing is, and for an id of another form, which its schema refuses."""
    used = ids.read_used_thing(thing_id)
    if used is None or thing_id in field.things:
        return None
    if used.product != field.product:
        said = f"the used thing `{thing_id}`, of the product `{used.product}`: name one of its own"
        return Wrong(said, "product")
    return Wrong(f"the used thing `{thing_id}`, which the product lacks", "refers")


@dataclass(frozen=True)
class _Checking:
    """A file of links under the check, with what its product keeps of its field."""

    rel: str
    field: Field
    links: tuple[Link, ...]

    def findings(self) -> Iterator[Finding]:
        for link in self.links:
            yield from self._element(link)
            yield from self._thing(link)
            yield from self._models(link)
        yield from self._twice()

    def _found(self, link: Link, key: str, message: str, label: str) -> Finding:
        return Finding(ERROR, f"{self.rel}#{link.at}/{key}", message, label)

    def _element(self, link: Link) -> Iterator[Finding]:
        if link.element_id is None:
            message = (
                f"a link names the element {link.element}, and the product `{self.field.product}` "
                f"holds no element of that number"
            )
            yield self._found(link, takes_after.ELEMENT, message, "refers")

    def _thing(self, link: Link) -> Iterator[Finding]:
        wrong = wrong_thing(self.field, link.thing.id)
        if wrong is not None:
            message = f"{self._of(link)} names {wrong.said}"
            yield self._found(link, takes_after.USED_THING, message, wrong.label)

    def _models(self, link: Link) -> Iterator[Finding]:
        for index, named in enumerate(link.models):
            wrong = field_model_checks.wrong(self.field.models, self.field.product, named.id)
            if wrong is not None:
                message = f"{self._of(link)} names {wrong.said}"
                yield self._found(link, f"{takes_after.MODELS}/{index}", message, wrong.label)

    def _twice(self) -> Iterator[Finding]:
        """Each link after the first, of those not dropped, of one element to one thing."""
        seen: set[tuple[int, str]] = set()
        for link in takes_after.standing(self.links):
            pair = (link.element, link.thing.id)
            if pair in seen:
                message = (
                    f"{self._of(link)} to `{link.thing.id}` is a second one, and an element has "
                    f"one link to a thing: `pkit product element takes-after drop` drops the "
                    f"earlier"
                )
                yield self._found(link, takes_after.USED_THING, message, "takes-after")
            seen.add(pair)

    def _of(self, link: Link) -> str:
        return f"the link of `{link.element_id or link.element}`"
