"""How prose tells what a fact review says of a field place (product-development DEC-017 points 3, 5
and 7): beside each statement, other name, explanation and mark how sure it is, with the person's
why where they kept it against the review; beside a part what they left out of it though that would
mislead, in the guide's words; and, for the status, what of a place is open, in one line.
`field_place_lines` puts each where it belongs."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass

from _lib.common.plain_text import one_line
from _lib.real_use.places import field_place_covered, field_place_of_models, field_place_sureness
from _lib.real_use.places.field_place_kept import NOTHING, Kept, KeptAgainst, LeftOut
from _lib.real_use.places.field_place_of_models import OfModels
from _lib.real_use.places.field_place_sureness import Counts, Meant, Sure
from _lib.real_use.places.field_places import Marked, OtherName, Statement
from _lib.research.facts import fact_passages, fact_verdicts

#: What the person may keep against a review. A step of how pieces worked together, and a mark that
#: stands for a whole part, are each their words alone.
Said = Statement | OtherName | Marked | str


@dataclass(frozen=True)
class Beside:
    """What stands beside what an account or a used thing says: how `sure` what lies at a JSON
    Pointer is, None where nobody asks, as in a draft, and the person's whys; what its review says
    of the `level` of a statement; whether the passages `meant` a used thing it names, by where the
    statement lies and the thing's id; `of_models`, of which of its models they say it; and what
    was `quoted` of each passage that says it, by its slug."""

    sure: Callable[[str], Sure] | None = None
    kept: Kept = NOTHING
    level: Callable[[str], str | None] | None = None
    meant: Callable[[str, str], Meant] | None = None
    of_models: Callable[[str], OfModels] | None = None
    quoted: Callable[[str], Mapping[str, str]] | None = None

    def told(self, at: str) -> str:
        """How sure what lies `at` is, and what is wrong with its level, after two spaces and in
        brackets; empty where nobody asks."""
        if self.sure is None:
            return ""
        level = self.level_said(at)
        return f"  ({self.sure(at).told}{f'; {level}' if level else ''})"

    def contested_last(self, statements: Iterable[Statement]) -> tuple[Statement, ...]:
        """`statements`, none that is contested above one that is not (DEC-021 point 2), and as they
        stand where nobody asks."""
        sure = self.sure
        if sure is None:
            return tuple(statements)
        contested = field_place_sureness.CONTESTED
        return tuple(sorted(statements, key=lambda each: sure(each.at).state == contested))

    def level_said(self, at: str) -> str | None:
        """That the statement `at` is said of the wrong level, or that nobody judged that; None
        where neither is so."""
        level = self.level(at) if self.level is not None else None
        if level == fact_verdicts.NOT_JUDGED:
            return field_place_covered.LEVEL_NOT_JUDGED
        return field_place_covered.WRONG_LEVELS.get(level or "")

    def by_title(self, said: Statement | OtherName, slug: str) -> str:
        """The models that only the title of its page has the passage `slug` say `said` of, such as
        `of the tall lamp, by its page's title`; empty where there is none."""
        of = self.of_models(said.at) if self.of_models else field_place_of_models.UNKNOWN
        models = of.by_title.get(slug, ())
        mentions = said.of.models if said.of is not None else ()
        named = [one_line(each.name or each.id) for each in mentions if each.id in models]
        return f"of {', '.join(named)}, {fact_passages.BY_TITLE}" if named else ""

    def quote(self, said: Statement | OtherName, slug: str) -> str:
        """What its review quoted of the passage `slug`, which says what is `said`; empty where
        there is none."""
        return self.quoted(said.at).get(slug, "") if self.quoted is not None else ""

    def named(self, at: str, thing_id: str) -> Meant | None:
        """What its review says of the used thing `thing_id`, which the statement `at` names; None
        where nobody asks."""
        return self.meant(at, thing_id) if self.meant is not None else None

    def against(self, part: str, said: Said) -> tuple[KeptAgainst, ...]:
        """What the person kept in the `part` against its review that is `said`, as it stands."""
        return tuple(each for each in self.kept.against if each.part == part and _is(each, said))

    def why(self, part: str, said: Said, indent: str) -> list[str]:
        """The line that says why `said` stands in the `part` against its review, where the person
        kept it so."""
        return [
            f"{indent}kept against its review, because {one_line(each.why)} "
            f"({each.by}, {each.moment})"
            for each in self.against(part, said)
        ]

    def left_out(self, part: str, indent: str) -> list[str]:
        """The line of each thing the person left out of the `part` though that would mislead."""
        return [_left_out(each, indent) for each in self.kept.left_out if each.part == part]


#: What stands beside a place nobody asks that of.
ALONE = Beside()


def open_lines(counts: Counts) -> list[str]:
    """The one line that says what of a place's review is open, none where nothing is."""
    if not counts.reviewed:
        return ["not reviewed"] if counts.not_reviewed else []
    wrong = f", {counts.wrong_level} at the wrong level" if counts.wrong_level else ""
    named = "thing named" if counts.not_meant == 1 else "things named"
    of_level = "statement" if counts.level_not_judged == 1 else "statements"
    of_things = "thing" if counts.named_not_judged == 1 else "things"
    told = [
        f"{number} {said}"
        for number, said in (
            (counts.contested, f"contested{wrong}"),
            (counts.not_meant, f"{named} that no passage means"),
            (counts.left_out, "left out"),
            (counts.not_reviewed, "not reviewed"),
            (counts.level_not_judged, f"{of_level} whose level is not judged"),
            (counts.named_not_judged, f"{of_things} named and not judged"),
        )
        if number
    ]
    return ["; ".join(told)] if told else []


def _is(kept: KeptAgainst, said: Said) -> bool:
    """Whether what the person kept against the review is `said`, as it stands now."""
    if isinstance(said, str):
        return said in (kept.words, kept.mark) and not kept.models
    models = {each.id for each in said.of.models} if said.of is not None else set()
    if set(kept.models) != models:
        return False
    if isinstance(said, Marked):
        return kept.mark == said.mark
    words, holds_for = (
        (said.name, None) if isinstance(said, OtherName) else (said.words, said.holds_for)
    )
    named = said.used_things if isinstance(said, Statement) else ()
    return (kept.words, kept.holds_for) == (words, holds_for) and (
        (set(kept.sources), set(kept.used_things))
        == ({each.slug for each in said.sources}, {each.id for each in named})
    )


def _left_out(left: LeftOut, indent: str) -> str:
    return (
        f"{indent}left out, though it would mislead: {one_line(left.words)} Left out because "
        f"{one_line(left.why)} ({left.by}, {left.moment})"
    )
