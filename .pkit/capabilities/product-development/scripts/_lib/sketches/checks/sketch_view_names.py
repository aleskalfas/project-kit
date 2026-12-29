"""Whether a view's names are its own (DEC-008 point 6): each class and each animation of a view
begins with its code, and each rule of its style ends on one of its own classes, so two views, or
two copies of one, stand on one page and neither restyles the other. It reads the view's markup and
style, and of its script the classes it names plainly, `classList.add('open')`."""

from __future__ import annotations

import re
from collections.abc import Iterator

from _lib.common.markup import Tag
from _lib.sketches import sketch_marks as marks
from _lib.sketches.checks import stylesheet
from _lib.sketches.checks.sketch_faults import OWN_NAMES, Fault
from _lib.sketches.sketch_marks import Marks, view_called

_CLASS = re.compile(r"\.(-?[A-Za-z_][\w-]*)")

#: What a selector holds whose words are no class: a string, and what stands in square brackets.
_NO_CLASS = re.compile(r"\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|\[[^\]]*\]")

#: A pseudo-class that takes selectors, with those it takes.
_TAKING = re.compile(r":(?P<name>[\w-]+)\((?P<given>[^()]*(?:\([^()]*\)[^()]*)*)\)")

#: What ends one step of a selector.
_STEP = re.compile(r"\s*[>+~]\s*|\s+")

#: A class a script names plainly: whole, in quotes, with nothing joined to it.
_SCRIPTED = re.compile(
    r"\.\s*classList\s*\.\s*(?:add|remove|toggle|contains|replace)\s*\(\s*(['\"])(?P<listed>[^'\"]*)\1"
    r"\s*[,)]"
    r"|\.\s*className\s*=\s*(['\"])(?P<set>[^'\"]*)\3\s*(?=[;,}\n)]|\Z)"
)

#: The properties that name an animation, and the words of `animation` that name none.
_ANIMATION = re.compile(r"(?:-webkit-)?animation(?P<name>-name)?\Z")
_NO_ANIMATION = frozenset(
    ("none", "infinite", "normal", "reverse", "alternate", "alternate-reverse", "forwards")
) | {
    *("backwards", "both", "running", "paused", "linear", "ease", "ease-in", "ease-out"),
    *("ease-in-out", "step-start", "step-end", "initial", "inherit", "unset", "revert", "auto"),
    "revert-layer",
}
_IDENTIFIER = re.compile(r"-?[A-Za-z_][\w-]*\Z")


def faults(marked: Marks) -> Iterator[Fault]:
    """Each name of a view that is not its own, and each rule that does not end on its own."""
    for view in marked.views:
        code = view.get(marks.VIEW) or ""
        where = f"the view in `{view_called(view)}`"
        for tag, said in _wrong(view, code):
            yield Fault(tag, f"{where} {said}", OWN_NAMES)


def _wrong(view: Tag, code: str) -> Iterator[tuple[Tag, str]]:
    begins = _begins(code)
    for tag in marks.drawn_by(view):
        for name in tag.classes:
            if not _own(name, code):
                yield tag, f"has the class `{name}`, {begins}"
        for name in _animations(stylesheet.declared(tag.get("style") or "")):
            if not _own(name, code):
                yield tag, f"uses the animation `{name}`, {begins}"
        if tag.name == "style":
            for said in in_style(stylesheet.read(tag.code), code):
                yield tag, said
        if tag.name == "script":
            named = [
                match["listed"] or match["set"] or "" for match in _SCRIPTED.finditer(tag.code)
            ]
            for name in dict.fromkeys(each for given in named for each in given.split()):
                if not _own(name, code):
                    yield tag, f"names the class `{name}` in its script, {begins}"


def in_style(sheet: stylesheet.Sheet, code: str) -> Iterator[str]:
    """What of the style `sheet`, whose code is `code`, names or styles something not its own."""
    begins = _begins(code)
    names = [name for rule in sheet.rules for each in rule.selectors for name in _classes(each)]
    for name in dict.fromkeys(names):
        if not _own(name, code):
            yield f"names the class `{name}` in its style, {begins}"
    used = [name for rule in sheet.rules for name in _animations(rule.declarations)]
    for name in dict.fromkeys((*sheet.animations, *used)):
        if not _own(name, code):
            yield f"has the animation `{name}`, {begins}"
    for rule in sheet.rules:
        for selector in rule.selectors:
            if not _ends_on_own(selector, code):
                yield f"has the rule `{selector}`, which does not end on one of its own classes"


def _begins(code: str) -> str:
    return f"which does not begin with its code, `{code}`"


def _own(name: str, code: str) -> bool:
    """Whether `name` is the code of a view, or begins with it, as a whole word does."""
    return bool(code) and (name == code or name.startswith((f"{code}-", f"{code}_")))


def _classes(selector: str) -> list[str]:
    return _CLASS.findall(_NO_CLASS.sub("", selector))


def _ends_on_own(selector: str, code: str) -> bool:
    """Whether what `selector` styles must be of a class of the view whose code is `code`. One of
    the selectors `:is()` takes counts where each does, and one `:not()` takes never. `&` stands for
    the rule around it, which is held by itself."""
    plain = _NO_CLASS.sub("", selector)
    taken = [
        stylesheet.apart(match["given"], ",")
        for match in _TAKING.finditer(_last_step(plain))
        if match["name"] in ("is", "where")
    ]
    if any(all(_ends_on_own(each.strip(), code) for each in given) for given in taken):
        return True
    last = _TAKING.sub("", _last_step(plain))
    return "&" in last or any(_own(name, code) for name in _CLASS.findall(last))


def _last_step(selector: str) -> str:
    """What `selector` says of the thing it styles itself, past every thing that holds or precedes
    it."""
    held: list[str] = []

    def keep(match: re.Match[str]) -> str:
        held.append(match[0])
        return f"\x00{len(held) - 1}\x00"

    last = _STEP.split(_TAKING.sub(keep, selector).strip())[-1]
    return re.sub(r"\x00(\d+)\x00", lambda match: held[int(match[1])], last)


def _animations(declarations: tuple[tuple[str, str], ...]) -> Iterator[str]:
    """The names of the animations `declarations` use."""
    for name, value in declarations:
        kind = _ANIMATION.match(name)
        if kind is None:
            continue
        for word in re.sub(r"[\w-]+\([^()]*\)", " ", value).replace(",", " ").split():
            if _IDENTIFIER.match(word) and word.lower() not in _NO_ANIMATION:
                yield word
