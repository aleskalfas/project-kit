"""What a change of an element's words, by `element change`, means for what the element takes after
(product-development DEC-016 point 4): each link that change answers, put into its write, and each
it leaves listed as needing a look, with how to answer it. An unrelated change must not quiet a link
unseen, so one the person does not name stays listed, and is told."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from _lib.real_use.takes_after import (
    takes_after,
    takes_after_answers,
    takes_after_commits,
    takes_after_look_lines,
)
from _lib.real_use.takes_after.takes_after_answers import Answered
from _lib.records.acting import Context
from _lib.records.recording import Acted


@dataclass(frozen=True)
class Reworded:
    """What the change of an element's words does to its links: those it `answered`, None where the
    person named none; the names of those `left` listed; and what the file of links `waits` with."""

    answered: Answered | None
    left: tuple[str, ...]
    waits: tuple[str, ...]

    def asked(self) -> list[str]:
        """What the question adds: each link the change answers, with why it needs a look, and
        those left listed, with how to have the change answer them."""
        lines = [
            f"This answers the {takes_after.SPOKEN} `{each.link.name}`, which needs a look: "
            f"{'; '.join(look.said() for look in each.looks)}."
            for each in (self.answered.asked if self.answered is not None else ())
        ]
        if self.left:
            lines.append(f"{self._still()} Where this change answers one, add `--answers <link>`.")
        return lines

    def told(self) -> list[str]:
        """What the command says once the change is written: which links it answered and where that
        is kept, and those left listed, with how to answer them now."""
        lines: list[str] = []
        if self.answered is not None:
            names = _named(each.link.name for each in self.answered.asked)
            lines.append(
                f"This answered, of what the element takes after, {names}: "
                f"`{self.answered.record.rel}`."
            )
        if self.left:
            lines.append(
                f"{self._still()} Where it still holds, `pkit product confirm "
                f"{' '.join(self.left)} --because <reason>`."
            )
        return [*lines, *self.waits]

    def _still(self) -> str:
        return (
            f"Still listed as needing a look, of what the element takes after: {_named(self.left)}."
        )


#: What a change that leaves the element's words as they were means for its links.
NOTHING = Reworded(None, (), ())


def of(ctx: Context, acted: Acted, names: Sequence[str], why: str) -> Reworded:
    """What a change of the words of the element `acted`, made because of `why`, means for its
    links, those `names` names put into the write as answered. Raises Refused as
    `takes_after_answers.by_element_words` does."""
    listed = [
        name
        for name in takes_after_look_lines.of_product(ctx.root, acted.held, acted.product)
        if takes_after.named(name)[0] == acted.id
    ]
    if not names:
        return Reworded(None, tuple(listed), ())
    answered = takes_after_answers.by_element_words(ctx, acted, names, why)
    done = {each.link.name for each in answered.asked}
    waits = takes_after_commits.lines(
        ctx.root, acted.held, acted.product, answered.record.rel, answered.links
    )
    return Reworded(answered, tuple(each for each in listed if each not in done), tuple(waits))


def _named(names: Iterable[str]) -> str:
    return ", ".join(f"`{each}`" for each in names)
