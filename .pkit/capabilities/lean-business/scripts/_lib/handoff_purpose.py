"""The purpose a hand-off may name: the product, or one experiment of the variant
(lean-business DEC-008 point 3).

- **Named on the command** (`given`): `--for product`, or `--for experiment <id>`, an
  experiment of the idea, drafted or declared, that tests an assumption of the variant
  handed over. With none named, the hand-off has no purpose, and hands over as before.
- **Content** (`Purpose.as_data`): the specification holds it, so its fingerprint covers
  it, and a change of purpose is a change of what is handed over. It is no subject, so the
  list of what changed never names it.
- **Recorded** (`Purpose.as_record`, `of_record`): the record of a hand-off holds it, the
  experiment as a reference, so the status works out whether the latest hand-off differs
  under the purpose it was made with.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib import ids
from _lib.editing import Refused
from _lib.model import IdeaModel
from _lib.reading import as_mapping

#: The purposes' kinds.
PRODUCT = "product"
EXPERIMENT = "experiment"
KINDS = (PRODUCT, EXPERIMENT)


@dataclass(frozen=True)
class Purpose:
    """What a hand-off serves: the product, or the experiment whose id it holds."""

    kind: str
    experiment: str | None = None

    @property
    def product(self) -> bool:
        return self.kind == PRODUCT

    def as_data(self) -> dict[str, Any]:
        """The purpose as the specification holds it."""
        if self.experiment is None:
            return {"kind": self.kind}
        return {"kind": self.kind, "experiment": self.experiment}

    def as_record(self) -> dict[str, Any]:
        """The purpose as a hand-off's record holds it, the experiment as a reference."""
        if self.experiment is None:
            return {"kind": self.kind}
        return {"kind": self.kind, "experiment": ids.ref(ids.EXPERIMENT, self.experiment)}


def words(data: object) -> str:
    """The purpose a specification holds, `{kind, experiment}` or None, in words."""
    held = as_mapping(data)
    if held.get("kind") == PRODUCT:
        return "Handed over to build the product."
    if held.get("kind") == EXPERIMENT:
        return f"Handed over to build what the experiment `{held.get('experiment')}` needs."
    return "Handed over with no purpose named."


def given(values: Sequence[str] | None, idea: IdeaModel, variant: str) -> Purpose | None:
    """The purpose `--for` names, `values` as the command read them, for the variant
    `variant` of `idea`; None where none is named. Raises Refused where `values` name no
    purpose, or an experiment that is no experiment of `idea` testing an assumption of
    `variant`."""
    if values is None:
        return None
    kind, *rest = values
    if kind == PRODUCT and not rest:
        return Purpose(PRODUCT)
    if kind != EXPERIMENT or len(rest) != 1:
        raise Refused(
            f"--for names the product, `--for {PRODUCT}`, or one experiment, "
            f"`--for {EXPERIMENT} <experiment>`, not `{' '.join(values)}`"
        )
    named = rest[0]
    if not ids.is_idea_qualified(named):
        raise Refused(
            f"`{named}` is no experiment's id: an experiment is named `<idea>--<experiment>`"
        )
    if ids.idea_of(named) != idea.name:
        raise Refused(f"`{named}` is an experiment of another idea: an idea stands alone")
    experiment = next((e for e in idea.experiments if idea.qualified(e.own) == named), None)
    if experiment is None:
        raise Refused(f"there is no experiment `{named}` whose file reads in the idea")
    if idea.variant_tested(experiment) != variant:
        raise Refused(f"`{named}` tests no assumption of `{variant}`")
    return Purpose(EXPERIMENT, named)


@dataclass(frozen=True)
class Read:
    """The purpose a hand-off's record holds: None where it names none, and whether what it
    holds reads as a purpose."""

    purpose: Purpose | None
    reads: bool = True


#: A record that names no purpose.
NONE_NAMED = Read(None)


def of_record(data: Mapping[str, Any]) -> Read:
    """The purpose the hand-off's record `data` holds."""
    if "purpose" not in data:
        return NONE_NAMED
    held = as_mapping(data.get("purpose"))
    if held.get("kind") == PRODUCT and "experiment" not in held:
        return Read(Purpose(PRODUCT))
    named = ids.parse_ref(held.get("experiment"), ids.EXPERIMENT)
    if held.get("kind") == EXPERIMENT and named is not None:
        return Read(Purpose(EXPERIMENT, named.id))
    return Read(None, reads=False)
