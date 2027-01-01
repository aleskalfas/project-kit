"""On how many sites something stands that passages say (product-development DEC-017 point 5), for
whoever holds the passages, whatever they back. Nothing kept with a passage names the work it comes
from, so passages of one site count as one, and so do those that largely share their words. Too few
misleads less than too many.

A site is a domain without its subdomains, and a page kept by a web archive is of the site it was
archived from. Two passages largely share their words where most of the shorter one's runs of a few
words stand in the other. What is one with a third passage is one with whatever that one is one
with."""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from urllib.parse import urlsplit

from _lib.research.facts import fact_passages

#: How many words make a run, and how large a part of the shorter passage's runs stands in the other
#: where the two largely share their words.
_RUN = 5
_LARGELY = 0.6

#: Names under a country's own that are no site, as in `example.co.uk`, where the third name tells
#: whose it is. There is no end to such names, and one that is missing here only has the sites under
#: it count as one.
_UNDER_A_COUNTRY = frozenset(
    {
        *("ac", "co", "com", "edu", "go", "gob", "gouv", "gov", "govt"),
        *("mil", "ne", "net", "nhs", "nom", "or", "org", "sch"),
    }
)

#: Where a web archive's address holds that of the page it archived.
_ARCHIVES = re.compile(r"(?:web\.archive\.org|archive\.(?:today|ph|is|li|vn|md|fo))")
_ARCHIVED = re.compile(r"/(?:web/)?[0-9][0-9.*-]{3,}(?:[a-z]{2}_)?/(.+)")


@dataclass(frozen=True)
class Backing:
    """A passage that says something: the address it was read at, its words, and the models it says
    it of, by their ids, none where nobody asks of which."""

    address: str
    words: str
    models: frozenset[str] = frozenset()


def counted(said_by: Iterable[Backing], models: Iterable[str] = ()) -> int:
    """On how many sites something stands that the passages `said_by` say. Where it is said of
    `models`, by their ids, each is counted by the passages that say it of that one, and the fewest
    is given."""
    held = tuple(said_by)
    groups = _groups(held)
    asked = frozenset(models)
    if not asked:
        return len(set(groups))
    return min(
        len({group for group, each in zip(groups, held, strict=True) if model in each.models})
        for model in asked
    )


def site_of(address: str) -> str:
    """The site the page at `address` is of: its domain without subdomains, or that of the page it
    archives. What is no address of a page is a site of its own."""
    parts = _parts(address)
    host = parts[0]
    if _ARCHIVES.fullmatch(host) and (archived := _ARCHIVED.fullmatch(parts[1])):
        inside = _parts(archived[1])[0]
        host = inside or host
    if not host:
        return address.strip().casefold()
    names = host.removeprefix("www.").split(".")
    if names[-1].isdigit() or ":" in host:
        return host
    under_a_country = len(names) > 2 and len(names[-1]) == 2 and names[-2] in _UNDER_A_COUNTRY
    return ".".join(names[-3 if under_a_country else -2 :])


def is_website(address: str) -> bool:
    """Whether `address` is that of a page on a website, so that `site_of` names one."""
    return bool(_parts(address)[0])


def _parts(address: str) -> tuple[str, str]:
    """The host an address names, in small letters, and what follows it; no host where it names
    none."""
    address = address.strip()
    try:
        found = urlsplit(address if "//" in address[:9] else f"//{address}")
        host = (found.hostname or "").rstrip(".")
    except ValueError:
        return "", ""
    # An archive's address may hold a query of the page's, and never one of its own.
    return (host, found.path) if "." in host and " " not in host else ("", "")


def _groups(held: Sequence[Backing]) -> list[int]:
    """For each passage of `held`, the group of those that count as one with it."""
    sites = [site_of(each.address) for each in held]
    terms = [fact_passages.terms(each.words) for each in held]
    groups = list(range(len(held)))
    for one in range(len(held)):
        for other in range(one):
            if groups[one] == groups[other]:
                continue
            if sites[one] == sites[other] or _alike(terms[one], terms[other]):
                joined, gone = groups[other], groups[one]
                groups = [joined if each == gone else each for each in groups]
    return groups


def _alike(one: Sequence[str], other: Sequence[str]) -> bool:
    """Whether two passages, by their words in order, largely share them."""
    shorter, longer = sorted((one, other), key=len)
    length = min(_RUN, len(shorter))
    if not length:
        return False
    runs = _runs(shorter, length)
    return len(runs & _runs(longer, length)) >= _LARGELY * len(runs)


def _runs(words: Sequence[str], length: int) -> set[tuple[str, ...]]:
    return {tuple(words[at : at + length]) for at in range(len(words) - length + 1)}
