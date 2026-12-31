"""What the page of all of a product's pictures holds in place of each picture's file, so that it
can be sent (product-development DEC-010 point 10): two smaller copies, one for the picture among
many and one for the picture opened, made by the imaging library (`picture_copies`). One the library
cannot copy stays whole, and is named with why."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace

from _lib.application.all_pictures import Picture
from _lib.common.writes import Refused
from _lib.pictures import picture_copies, picture_limits
from _lib.pictures.picture_copies import NotCopied, PictureCopies
from _lib.pictures.picture_limits import CopySize, CopySizes
from _lib.pictures.taking.redrawing import NoLibrary
from _lib.real_use.kept_pictures import File, Kept

#: How many times longer than its other side a picture's longer one is where it is copied as a
#: drawing though nobody looked at it: so long a shape is a plan or a strip of instruments, whose
#: lettering is small, and seldom a photograph.
_DRAWN_LONG = 2


@dataclass(frozen=True)
class Copied:
    """A picture as the page holds it: `small` among many, and `opened`. Where its file is not here,
    both have none, as it has."""

    small: Kept
    opened: Kept


@dataclass(frozen=True)
class PageCopies:
    """Each picture of a page as it holds it, by its label, and why each that stayed whole did, by
    its label too."""

    by_label: Mapping[str, Copied]
    whole: Mapping[str, str]


def of(pictures: Iterable[Picture]) -> PageCopies:
    """The copies of `pictures`. Raises Refused where there is one to copy and the imaging library
    does not start here, naming what installs it."""
    pictures = list(pictures)
    held = {each.label: Copied(each.kept, each.kept) for each in pictures}
    whole: dict[str, str] = {}
    there = [(each, each.kept.file) for each in pictures if each.kept.file is not None]
    if not there:
        return PageCopies(held, whole)
    sizes = picture_limits.read_copies()
    try:
        with PictureCopies(picture_limits.read()) as copies:
            for each, file in there:
                try:
                    held[each.label] = Copied(
                        _copied(copies, each.kept, file, sizes.overview),
                        _copied(copies, each.kept, file, _opened(each.kept, file, sizes)),
                    )
                except NotCopied as exc:
                    whole[each.label] = str(exc)
    except NoLibrary as exc:
        raise Refused(str(exc)) from exc
    return PageCopies(held, whole)


def _copied(copies: PictureCopies, picture: Kept, file: File, size: CopySize) -> Kept:
    copy = copies.copy(file.image, size)
    smaller = File(file.rel, copy.image, copy.width, copy.height)
    return replace(picture, kind=picture_copies.KIND, file=smaller)


def _opened(picture: Kept, file: File, sizes: CopySizes) -> CopySize:
    """How large the opened copy is: by what the agent that looked takes the picture for or, where
    nobody looked, by its shape."""
    if picture.taken_for is None:
        longer, shorter = max(file.width, file.height), min(file.width, file.height)
        return sizes.drawing if longer >= _DRAWN_LONG * shorter else sizes.photograph
    return sizes.drawing if picture.taken_for == "drawing" else sizes.photograph
