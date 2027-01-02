"""What the commands that write a sketch request are given of what it brings of the real things its
elements take after (product-development DEC-016 point 2): the flags, and what they hold, by the
links as they are named now."""

from __future__ import annotations

import argparse
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import TypeVar

from _lib.common.plain_text import one_line
from _lib.common.writes import Refused
from _lib.real_use.takes_after.takes_after import Link

#: The flag that says what is brought of a link, the one that leaves a link out, and those that give
#: what the question says beside a statement.
FLAG = "--brings"
NOTHING_FLAG = "--brings-nothing-of"
AGAINST_FLAG = "--goes-against"
OTHERWISE_FLAG = "--otherwise"

#: How a question or a part of a thing is named, as the help and a refusal say it.
QUESTIONS = (
    "a question is named as `questions-of-a-thing.md` of the skill orders them, `worked-1` to "
    "`worked-6`, `runs-1` to `runs-6` or `neither-1` to `neither-4`, and a part of a thing "
    "`purpose`, `how-worked`, `acted-on`, `showed-effect` or `went-wrong`"
)


T = TypeVar("T")


@dataclass(frozen=True)
class Given:
    """What was given for each link, by the link's present name: the lines to bring, the links to
    leave out, the statements that go `against` what to take, and what is said `otherwise` than a
    statement, each with the statement's name."""

    lines: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    nothing: frozenset[str] = frozenset()
    against: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    otherwise: Mapping[str, tuple[tuple[str, str], ...]] = field(default_factory=dict)


def flags(parser: argparse.ArgumentParser, *, again: bool = False) -> None:
    """Add the flags; for a sketch drawn `again`, what is brought is most often what the request
    before it brought."""
    same = " Left out, the link brings what the request before this one did." if again else ""
    parser.add_argument(
        FLAG,
        action="append",
        nargs="+",
        default=[],
        metavar=("LINK", "LINE"),
        help="What the sketcher is given of a real thing an element takes after, beside your words "
        "on what to take: the link, `<element>:<used-thing>`, then each line that matters, few of "
        "them. A line is a statement by its name, such as `how-worked-3fa1c2`; one of another "
        "model after the question it answers, such as `worked-2=how-worked-3fa1c2`; or a question "
        "nothing answers, such as `worked-6`. Without this flag the command refuses and lists what "
        f"the field says, each by its name. Give it once for each link; {QUESTIONS}.{same}",
    )
    parser.add_argument(
        NOTHING_FLAG,
        action="extend",
        nargs="+",
        default=[],
        metavar="LINK",
        help="Each link of an element drawn here that you leave out: the sketcher is given nothing "
        "of it, your words on it neither.",
    )
    parser.add_argument(
        AGAINST_FLAG,
        action="append",
        nargs="+",
        default=[],
        metavar=("LINK", "STATEMENT"),
        help="Each statement of a link that goes against what to take or against the element's "
        "words, by its name. The question always shows it, and says so, whether it is brought or "
        "not.",
    )
    parser.add_argument(
        OTHERWISE_FLAG,
        action="append",
        nargs=3,
        default=[],
        metavar=("LINK", "STATEMENT", "TEXT"),
        help="What a reading or a fact review says otherwise than a statement shown, in a few "
        "words. The question says it beside the statement, and the sketcher is given none of it.",
    )


def by_link(args: argparse.Namespace, links: Sequence[Link]) -> Given:
    """What `args` gives, by the present names of `links`, those of the elements the request brings.
    Raises Refused for a link that is none of them, one given twice, and one given both to be
    brought and to be left out."""
    name = _naming(links)
    lines: dict[str, tuple[str, ...]] = {}
    for link, *each in args.brings:
        named = name(FLAG, link)
        if named in lines:
            raise Refused(f"`{link}` is given twice to `{FLAG}`: name all its lines in one")
        lines[named] = tuple(each)
    nothing = frozenset(name(NOTHING_FLAG, link) for link in args.brings_nothing_of)
    if both := nothing & lines.keys():
        raise Refused(f"`{min(both)}` is given to `{FLAG}` and to `{NOTHING_FLAG}`: do one")
    against = _gathered((name(AGAINST_FLAG, link), each) for link, *each in args.goes_against)
    otherwise = _gathered(
        (name(OTHERWISE_FLAG, link), [(statement, one_line(words))])
        for link, statement, words in args.otherwise
    )
    if beside := nothing & (against.keys() | otherwise.keys()):
        raise Refused(
            f"`{min(beside)}` is left out whole, by `{NOTHING_FLAG}`, so nothing is said beside it"
        )
    return Given(lines, nothing, against, otherwise)


def _naming(links: Sequence[Link]) -> Callable[[str, str], str]:
    def name(flag: str, link: str) -> str:
        """The present name of the link given to `flag` as `link`."""
        found = next((each.name for each in links if each.is_named(link)), None)
        if found is None:
            listed = ", ".join(f"`{each.name}`" for each in links) or "none"
            raise Refused(
                f"`{flag}` names `{link}`, and no element the request brings has such a link, "
                f"`<element>:<used-thing>`: those they have are {listed}"
            )
        return found

    return name


def _gathered(given: Iterable[tuple[str, Sequence[T]]]) -> dict[str, tuple[T, ...]]:
    """All that was given for each link, however often it was named."""
    found: dict[str, tuple[T, ...]] = {}
    for link, each in given:
        found[link] = (*found.get(link, ()), *each)
    return found
