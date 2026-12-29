"""What a sketch's page loads from outside itself, or names there, and what its scripts plainly use
to load, connect, send or move the page away (DEC-007 points 1 and 8). It reads every tag, style and
script of the page, and claims only what stands there plainly: what holds a page is the policy the
save puts first in it."""

from __future__ import annotations

import re
from collections.abc import Iterator

from _lib.common import markup
from _lib.common.markup import Tag
from _lib.sketches.checks import script_uses, stylesheet
from _lib.sketches.checks.sketch_faults import OUTSIDE, SCRIPT, Fault

#: The names of the SVG and HTML namespaces, and of those their markup uses for its `xlink:`, `xml:`
#: and `xmlns:` attributes, which are written as addresses and are none.
NAMESPACES = (
    "http://www.w3.org/2000/svg",
    "http://www.w3.org/1999/xhtml",
    "http://www.w3.org/1999/xlink",
    "http://www.w3.org/XML/1998/namespace",
    "http://www.w3.org/2000/xmlns/",
)

#: The attributes whose value is an address, on whatever tag they stand.
_ADDRESSES = frozenset(
    ("src", "srcset", "href", "xlink:href", "poster", "action", "formaction", "background")
) | {"ping", "manifest", "codebase", "archive", "longdesc", "imagesrcset"}

#: What a page's own `http-equiv` must not say, with what it is.
_ORDERS = {
    "content-security-policy": "a policy",
    "content-security-policy-report-only": "a policy",
    "refresh": "a refresh",
}

#: How deep pages held in an `srcdoc` are read, one in another. No sketch needs one.
_DEEPEST_PAGE = 4

_URL = re.compile(r"url\(\s*(?P<quote>['\"]?)(?P<address>.*?)(?P=quote)\s*\)", re.IGNORECASE)
_IMPORT = re.compile(r"@import\b[^;]*", re.IGNORECASE)


def faults(page: markup.Page) -> Iterator[Fault]:
    """Each thing the page loads from outside, or names there, and each plain use in a script."""
    for tag in page.root.all():
        yield from _tag(tag)


def inside(address: str) -> bool:
    """Whether `address` lies in the page itself: a place in it, data, or a namespace's name."""
    given = address.strip()
    return (
        not given
        or given.startswith("#")
        or given.lower().startswith("data:")
        or (given in NAMESPACES)
    )


def _tag(tag: Tag, depth: int = 0) -> Iterator[Fault]:
    """Each fault of `tag`, which stands in a page held `depth` deep in others."""
    if tag.name == "form":
        yield Fault(tag, "a sketch submits no form, and the page holds a `form`", OUTSIDE)
    if tag.name == "base":
        yield Fault(tag, "the page sets a base address, a `base`", OUTSIDE)
    order = _ORDERS.get((tag.get("http-equiv") or "").strip().lower())
    if tag.name == "meta" and order is not None:
        yield Fault(
            tag, f"the page carries {order} of its own: the save puts the policy in", OUTSIDE
        )
    for name, value in tag.attributes.items():
        yield from _attribute(tag, name, value, depth)
    if tag.name == "style":
        yield from _style(tag, tag.code, "a style")
    if tag.name == "script":
        yield from _script(tag, tag.code, "a script")


def _attribute(tag: Tag, name: str, value: str, depth: int) -> Iterator[Fault]:
    where = f"the `{name}` of a `{tag.name}`"
    if name in _ADDRESSES or (tag.name == "object" and name == "data"):
        if not inside(value):
            yield _named(tag, where, value.strip())
    elif name.startswith("on"):
        yield from _script(tag, value, where)
    elif name == "srcdoc" and depth == _DEEPEST_PAGE:
        why = f"{where} holds pages in pages, more than {_DEEPEST_PAGE} deep, too deep to be read"
        yield Fault(tag, why, OUTSIDE)
    elif name == "srcdoc":
        for each in markup.read(value).root.all():
            for fault in _tag(each, depth + 1):
                yield Fault(tag, fault.message, fault.label)
    else:
        yield from _style(tag, value, where)


def _style(tag: Tag, text: str, where: str) -> Iterator[Fault]:
    """What the style `text`, or an attribute that may hold a piece of one, loads or names."""
    plain = stylesheet.without_comments(text)
    found = [match["address"] for match in _URL.finditer(plain)]
    found += [match[0].strip() for match in _IMPORT.finditer(plain)]
    known = " ".join(found)
    found += [
        address
        for match in script_uses.ADDRESS.finditer(plain)
        if (address := match[0]) not in known
    ]
    for address in dict.fromkeys(found):
        if not inside(address):
            yield _named(tag, where, address)


def _script(tag: Tag, text: str, where: str) -> Iterator[Fault]:
    for use in script_uses.uses(text):
        yield Fault(
            tag,
            f"{where} uses `{use}`, and a sketch loads, connects to and sends nothing, and stays "
            f"where it is",
            SCRIPT,
        )
    for address in script_uses.addresses(text, inside):
        yield _named(tag, where, address)


def _named(tag: Tag, where: str, address: str) -> Fault:
    said = address if len(address) <= 80 else f"{address[:77]}..."
    return Fault(tag, f"{where} names `{said}`, outside the page", OUTSIDE)
