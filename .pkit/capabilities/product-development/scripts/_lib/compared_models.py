"""The compared models as the page of a product's field places shows them (DEC-014 point 4): each
with a colour of its own, and with its name in words wherever it stands; and the choice of one model
alone, made by a tap and with no script. What belongs to one model carries its look and stands in
what `alone` holds, so that the choice of another leaves it out. The colours are the style's,
`models.css`; after its last one they start again."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from _lib.field_models import FieldModels, Model
from _lib.page_text import line, text

#: How many colours the style holds.
_TINTS = 8

_EVERY = "only-every"

#: What stands between the names of several models in one line, left out where one is shown alone.
BETWEEN = '<span class="of">, </span>'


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
        return f"of {_one(self)} tint-{(self.number - 1) % _TINTS + 1}"


def of(models: FieldModels) -> tuple[Compared, ...]:
    return tuple(Compared(each, number) for number, each in enumerate(models.compared, 1))


def shared(several: Iterable[Compared]) -> str:
    """The names in the style of what `several` models share, which stays as long as one of them is
    shown."""
    return " ".join(("of", *(_one(each) for each in several)))


def named(each: Compared) -> str:
    """The name of the model, in its colour, leading to all that is known of it."""
    name = line(each.model.name)
    return f'<p class="name"><a href="#{text(each.id)}" dir="auto">{name}</a></p>'


def alone(compared: Sequence[Compared], held: Sequence[str]) -> list[str]:
    """What the page has `held` of the `compared` models, after the choice of one of them alone,
    where there are several."""
    if len(compared) < 2:
        return ['<div class="held">', *held, "</div>"]
    ways = [(_EVERY, "All models"), *((_only(each), line(each.model.name)) for each in compared)]
    chosen = "".join(
        f'<input class="only-one" type="radio" name="only-one" id="{way}"'
        f"{' checked' if way == _EVERY else ''}>"
        for way, _ in ways
    )
    labels = "".join(f'<label for="{way}" dir="auto">{name}</label>' for way, name in ways)
    return [
        chosen,
        f'<div class="choose"><p>One model alone, or all of them:</p>{labels}</div>',
        *(
            f'<label class="chosen {_one(each)}" for="{_EVERY}">Only '
            f"<bdi>{line(each.model.name)}</bdi>. <u>Show all models</u></label>"
            for each in compared
        ),
        '<div class="held">',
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
            f"{chosen}~.held .of:not(.{_one(each)}){{display:none}}",
            f"{chosen}~.held .apart{{display:none}}",
            f"{chosen}~.chosen.{_one(each)}{{display:block}}",
        ]
    return "\n".join(rules) + "\n"


def _on(way: str) -> str:
    """How the way that is chosen looks, and the one the keyboard is at."""
    return (
        f"#{way}:checked~.choose label[for={way}]{{background:var(--accent);color:#fff}}\n"
        f"#{way}:focus-visible~.choose label[for={way}]"
        "{outline:2px solid var(--accent);outline-offset:2px}"
    )


def _only(each: Compared) -> str:
    return f"only-{each.number}"


def _one(each: Compared) -> str:
    return f"one-{each.number}"
