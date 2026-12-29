"""The compared models as the page of a product's field places shows them (DEC-014 point 4): each
with a colour of its own, and with its name in words wherever it stands; and the choice of one model
alone, made by a tap and with no script. What belongs to one model carries its look and stands in
what `alone` holds, so that the choice of another leaves it out. The style that follows the choice
is made here, and each name in it begins with the page's, `places` (ADR-128 point 5). The colours
are those of `places.css`; after its last one they start again."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from _lib.pages.base import page_base
from _lib.pages.base.page_text import line
from _lib.real_use.models.field_models import FieldModels, Model

#: How many colours the style holds.
_TINTS = 8

_EVERY = "places-only-every"

#: What stands between the names of several models in one line, left out where one is shown alone.
BETWEEN = '<span class="places-of">, </span>'


@dataclass(frozen=True)
class Compared:
    """A compared model, and its place among them."""

    model: Model
    number: int

    @property
    def id(self) -> str:
        return self.model.id

    @property
    def look(self) -> str:
        """The names what belongs to it has in the style."""
        return f"places-of {_one(self)} places-tint-{(self.number - 1) % _TINTS + 1}"


def of(models: FieldModels) -> tuple[Compared, ...]:
    return tuple(Compared(each, number) for number, each in enumerate(models.compared, 1))


def shared(several: Iterable[Compared]) -> str:
    """The names in the style of what `several` models share, which stays as long as one of them is
    shown."""
    return " ".join(("places-of", *(_one(each) for each in several)))


def named(each: Compared) -> str:
    """The name of the model, in its colour, leading to all that is known of it."""
    way = page_base.way(f"#{each.id}", line(each.model.name), as_held=True)
    return f'<p class="places-name">{way}</p>'


def alone(compared: Sequence[Compared], held: Sequence[str]) -> list[str]:
    """What the page has `held` of the `compared` models, after the choice of one of them alone,
    where there are several."""
    if len(compared) < 2:
        return ['<div class="places-held">', *held, "</div>"]
    ways = [(_EVERY, "All models"), *((_only(each), line(each.model.name)) for each in compared)]
    chosen = "".join(
        f'<input class="places-only" type="radio" name="places-only" id="{way}"'
        f"{' checked' if way == _EVERY else ''}>"
        for way, _ in ways
    )
    labels = "".join(
        f'<label class="places-way" for="{way}" dir="auto">{name}</label>' for way, name in ways
    )
    return [
        chosen,
        '<div class="places-choose"><p class="places-choose-says">One model alone, or all of them:'
        f"</p>{labels}</div>",
        *(
            f'<label class="places-chosen {_one(each)}" for="{_EVERY}">Only '
            f"<bdi>{line(each.model.name)}</bdi>. <u>Show all models</u></label>"
            for each in compared
        ),
        '<div class="places-held">',
        *held,
        "</div>",
    ]


def style(compared: Sequence[Compared]) -> str:
    """The style that follows the choice, for as many models as there are."""
    if len(compared) < 2:
        return ""
    rules = [_on(_EVERY)]
    for each in compared:
        chosen = f"#{_only(each)}:checked"
        rules += [
            _on(_only(each)),
            f"{chosen}~.places-held .places-of:not(.{_one(each)}){{display:none}}",
            f"{chosen}~.places-held .places-apart{{display:none}}",
            f"{chosen}~.places-chosen.{_one(each)}{{display:block}}",
        ]
    return "\n".join(rules) + "\n"


def _on(way: str) -> str:
    """How the way that is chosen looks, and the one the keyboard is at."""
    return (
        f"#{way}:checked~.places-choose .places-way[for={way}]"
        "{background:var(--base-accent);color:#fff}\n"
        f"#{way}:focus-visible~.places-choose .places-way[for={way}]"
        "{outline:2px solid var(--base-accent);outline-offset:2px}"
    )


def _only(each: Compared) -> str:
    return f"places-only-{each.number}"


def _one(each: Compared) -> str:
    return f"places-one-{each.number}"
