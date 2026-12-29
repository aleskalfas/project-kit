"""A picture taken from the page that shows it (DEC-010 point 3): the page fetched and read, the
picture that was asked for found there by its caption or its address, its file fetched in the
largest size the page gives, and its pixels alone kept. It writes nothing, and asks nobody.

- **One at a time.** Each request ends before the next begins, so no site is asked for two things at
  once, and a page that shows two of the pictures asked for is fetched once.
- **A smaller size** is tried where the larger is not to be had or breaks a limit. A site that
  refuses a file is not asked for that picture again.
- **Each on its own.** One that cannot be taken says why, by a code and in words, and the others go
  on. Those not reached by the deadline say so."""

from __future__ import annotations

import time
from collections.abc import Sequence
from dataclasses import dataclass

from _lib.pictures import picture_limits
from _lib.pictures.picture_limits import Limits
from _lib.pictures.taking import fetching, page_pictures, redrawing, web_address
from _lib.pictures.taking.fetching import NotFetched, Turn
from _lib.pictures.taking.in_time import OUT_OF_TIME, RAN_OUT, within
from _lib.pictures.taking.page_pictures import NoPage, PagePictures, Shown
from _lib.pictures.taking.redrawing import NoLibrary, NotRedrawn, Redrawing, Redrawn

# --- why a picture was not taken, beside the codes of `fetching` and `redrawing` --------------

#: What the page's address gave is not read as a page.
NO_PAGE = "no-page"
#: No picture the page shows fits what was asked.
NONE_FITS = "none-fits"
#: More than one does.
SEVERAL_FIT = "several-fit"


class NotTaken(Exception):
    """Why a picture was not taken: a code, one of those above, of `fetching` or of `redrawing`, and
    in words. `pictures` holds those that fit, where several do, and those the page shows, where
    none does."""

    def __init__(self, why: str, words: str, pictures: Sequence[Shown] = ()) -> None:
        super().__init__(words)
        self.why = why
        self.pictures = tuple(pictures)


@dataclass(frozen=True)
class Asked:
    """A picture asked for: the address of the page that shows it, and which one there, by its
    caption or by its address."""

    page: str
    caption: str | None = None
    address: str | None = None

    def __post_init__(self) -> None:
        if (self.caption is None) == (self.address is None):
            raise ValueError("a picture is asked for by its caption or by its address")


@dataclass(frozen=True)
class Taken:
    """A picture taken: the page that shows it, by the address that answered, and that page's title;
    the picture as the page shows it, with its words; the address its file came from; and its new
    file, with its size and what the file's fields named."""

    page: str
    page_title: str
    shown: Shown
    address: str
    redrawn: Redrawn


def shown(
    page: str, by: float, limits: Limits | None = None, turn: Turn = fetching.at_once
) -> PagePictures:
    """The pictures the page at the address `page` shows, by the moment `by` of the monotonic clock,
    its site asked in its `turn`. Raises NotTaken."""
    limits = limits or picture_limits.read()
    try:
        came = fetching.fetch(page, _bounds(limits, limits.page_bytes, by, turn))
        reading = max(0.0, min(limits.reading, by - time.monotonic()))
        return within(reading, lambda: page_pictures.read(came.body, came.media_type, came.address))
    except NotFetched as exc:
        raise NotTaken(exc.why, f"the page was not fetched: {exc}") from exc
    except NoPage as exc:
        raise NotTaken(NO_PAGE, f"what its address gave was not read as a page: {exc}") from exc
    except TimeoutError as exc:
        if time.monotonic() >= by:
            raise NotTaken(OUT_OF_TIME, RAN_OUT) from exc
        raise NotTaken(NO_PAGE, "its markup takes too long to read") from exc


def take(
    asked: Sequence[Asked],
    by: float,
    limits: Limits | None = None,
    turn: Turn = fetching.at_once,
) -> list[Taken | NotTaken]:
    """What became of each picture of `asked`, in their order, by the moment `by` of the monotonic
    clock, each site asked in its `turn`. Raises `redrawing.NoLibrary`, with nothing fetched, where
    the imaging library does not start."""
    limits = limits or picture_limits.read()
    try:
        with Redrawing(limits, by) as redraws:
            call = _Call(limits, by, redraws, turn)
            return [call.ended(each) for each in asked]
    except NotRedrawn as exc:  # the library was not ready by the deadline
        return [NotTaken(exc.why, str(exc)) for _ in asked]


class _Call:
    """The pictures of one call, taken one after another, and the pages fetched for them."""

    def __init__(self, limits: Limits, by: float, redraws: Redrawing, turn: Turn) -> None:
        self._limits = limits
        self._by = by
        self._redraws = redraws
        self._turn = turn
        self._pages: dict[str, PagePictures | NotTaken] = {}

    def ended(self, asked: Asked) -> Taken | NotTaken:
        try:
            page = self._page(asked.page)
            picture = _chosen(page, asked)
            address, redrawn = self._largest(picture)
        except NotTaken as exc:
            return exc
        return Taken(page.address, page.title, picture, address, redrawn)

    def _page(self, address: str) -> PagePictures:
        if address not in self._pages:
            try:
                self._pages[address] = shown(address, self._by, self._limits, self._turn)
            except NotTaken as exc:
                self._pages[address] = exc
        page = self._pages[address]
        if isinstance(page, NotTaken):
            raise page
        return page

    def _largest(self, picture: Shown) -> tuple[str, Redrawn]:
        """The largest size of `picture` that can be had, and where it came from."""
        bounds = _bounds(self._limits, self._limits.picture_bytes, self._by, self._turn)
        failure: NotFetched | NotRedrawn | None = None
        for address in picture.addresses[: self._limits.sizes_tried]:
            try:
                came = fetching.fetch(address, bounds)
                return came.address, self._redraws.redraw(came.body)
            except NotFetched as exc:
                failure = exc
                if exc.no_network or exc.why in _NO_OTHER_SIZE:
                    break
            except NotRedrawn as exc:
                failure = exc
            except NoLibrary as exc:
                raise NotTaken(redrawing.STOPPED, str(exc)) from exc
        assert failure is not None, "a picture has an address"
        raise NotTaken(failure.why, f"its file was not taken: {failure}") from failure


#: Why a file was not fetched where no smaller size is asked for: the site said no, or the time is
#: up.
_NO_OTHER_SIZE = frozenset((fetching.REFUSED, OUT_OF_TIME))


def _chosen(page: PagePictures, asked: Asked) -> Shown:
    """The one picture of `page` that fits what was asked."""
    try:
        if asked.address is not None:
            fitting = page.addressed(asked.address)
        else:
            fitting = page.captioned(asked.caption or "")
    except web_address.Unfit as exc:
        raise NotTaken(fetching.ADDRESS, f"the picture's address may not be asked: {exc}") from exc
    if not fitting:
        raise NotTaken(
            NONE_FITS,
            "no picture in the page's markup fits; one that a script builds is not found there",
            page.pictures,
        )
    if len(fitting) > 1:
        raise NotTaken(SEVERAL_FIT, f"{len(fitting)} pictures of the page fit", fitting)
    return fitting[0]


def _bounds(limits: Limits, most_bytes: int, by: float, turn: Turn) -> fetching.Bounds:
    return fetching.Bounds(most_bytes, limits.redirects, limits.silent, by, turn)
