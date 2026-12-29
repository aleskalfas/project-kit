"""Which pictures a page shows, read from its markup as data (DEC-010 point 3): each with the
addresses its markup gives it, the largest first, and the words that stand with it. It asks nothing
of the network, runs nothing, and judges no address.

- **Only what the markup shows.** A picture a script would build is not there to read. One that a
  page loads late keeps its address in an attribute of its own, and what stands in its place until
  then is left out.
- **The largest first.** A file the picture links to, then the attributes that name the whole
  picture, then the sizes the page offers a browser, then the address it shows. A kind of file no
  picture is taken from comes last.
- **The words.** Its alternative text, its title, its caption, and the words beside it: those of
  the largest part of the page that holds this picture alone and few words, or else those that
  follow it.
- **One picture shown twice is one.** The same largest address makes it the same picture."""

from __future__ import annotations

import codecs
import re
import unicodedata
from bisect import bisect_right
from collections.abc import Iterator
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlsplit

from _lib.common import markup
from _lib.common.markup import Tag
from _lib.common.plain_text import plain
from _lib.pictures.taking import web_address

#: The most characters of a picture's words that are kept, each kind of them.
LONGEST = 400

#: The most pictures read from one page, and the most tags a text may open and be read at all.
MOST = 1000
MOST_TAGS = 250_000

#: How many words of a picture's own must stand in the words asked for to make the two fit: fewer,
#: such as "Lever", stand in many captions.
_ENOUGH_WORDS = 3

#: What a site calls a page.
_PAGES = ("text/html", "application/xhtml+xml")

# --- where a page gives a picture's address ---------------------------------------------------

#: The attributes that name the whole picture, of which the page shows a smaller copy.
_WHOLE = ("data-orig-file", "data-full-url", "data-large_image", "data-zoom-image")

#: Those that hold the address of a picture loaded late.
_LATE = ("data-src", "data-lazy-src", "data-original", "data-lazy")

#: Those that hold a picture's sizes, each with how large it is.
_SIZES = ("srcset", "data-srcset", "data-lazy-srcset")

_PICTURE_FILE = re.compile(r"\.(?:jpe?g|png|webp|gif)$", re.IGNORECASE)
_OTHER_KIND = re.compile(r"\.(?:avif|bmp|heic|ico|jxl|svg|tiff?)$", re.IGNORECASE)

#: How much is read of a list of sizes.
_LONGEST_LIST = 20_000

_SIZE = re.compile(r"(\d+(?:\.\d+)?)([wx])")


class NoPage(Exception):
    """Why what a site gave is not read as a page."""


@dataclass(frozen=True)
class Shown:
    """A picture a page shows: its addresses, the largest first, and its words, each empty where the
    page has none."""

    addresses: tuple[str, ...]
    alternative: str = ""
    title: str = ""
    caption: str = ""
    beside: str = ""

    @property
    def words(self) -> str:
        """The words that say best what it shows, as the page has them."""
        return self.caption or self.beside or self.alternative or self.title


@dataclass(frozen=True)
class PagePictures:
    """A page's address, its title and the pictures it shows, in its order, and whether it shows
    more than were read."""

    address: str
    title: str
    pictures: tuple[Shown, ...]
    more: bool = False

    def captioned(self, caption: str) -> tuple[Shown, ...]:
        """The pictures `caption` fits: whose words hold it, or stand in it."""
        asked = _spaced(caption)
        return tuple(each for each in self.pictures if _fits(asked, each))

    def addressed(self, address: str) -> tuple[Shown, ...]:
        """The pictures that have `address` among theirs. Raises Unfit for one that may not be
        asked."""
        asked = web_address.read(address, self.address)
        return tuple(
            each for each in self.pictures if any(_same(asked, given) for given in each.addresses)
        )


def read(body: bytes, media_type: str, address: str) -> PagePictures:
    """The pictures of the page at `address`, whose file is `body` and which its site calls
    `media_type`. Raises NoPage where that is no page, or is one too large to read. A text of broken
    markup may take minutes, so who reads one from the web bounds the time."""
    kind, _, rest = media_type.partition(";")
    kind = kind.strip().lower()
    if kind and kind not in _PAGES:
        raise NoPage(f"it is no page but a file of the kind `{plain(kind)[:40]}`")
    text = _text(body, rest)
    if text.count("<") > MOST_TAGS:
        raise NoPage("it holds more tags than a page is read with")
    layout = _Layout(markup.read(text).root)
    pictures = _Pictures(_joined(address, layout.base) or address)
    for tag in layout.pictures[:MOST]:
        pictures.add(tag, layout)
    return PagePictures(address, _kept(layout.title), pictures.all(), len(layout.pictures) > MOST)


# --- the text of a page -----------------------------------------------------------------------

_MARKS = (
    (codecs.BOM_UTF8, "utf-8"),
    (codecs.BOM_UTF16_LE, "utf-16-le"),
    (codecs.BOM_UTF16_BE, "utf-16-be"),
)
_CHARSET = re.compile(r"charset\s*=\s*[\"']?\s*([\w.:-]+)", re.IGNORECASE)

#: How far into a page a browser looks for the page's own word on how it is written.
_DECLARED_WITHIN = 1024

#: The families of encodings pages are written in.
_WRITTEN = ("ascii", "big5", "cp", "euc_", "gb", "iso", "koi8", "mac", "shift_jis", "utf-8")


def _text(body: bytes, parameters: str) -> str:
    """The text of `body`: by its first bytes, else by what the site or the page says of it, else as
    UTF-8. A byte that fits none reads as a sign for one that could not be read."""
    for mark, name in _MARKS:
        if body.startswith(mark):
            return body[len(mark) :].decode(name, "replace")
    head = body[:_DECLARED_WITHIN].decode("latin-1")
    for said in (parameters, head):
        if (match := _CHARSET.search(said)) and (name := _encoding(match[1])):
            return body.decode(name, "replace")
    return body.decode("utf-8", "replace")


def _encoding(said: str) -> str | None:
    """The encoding a page calls `said`, None for one no page is written in. A page that says
    Latin-1 or ASCII is read as Windows' form of it, as a browser reads it."""
    try:
        name = codecs.lookup(said).name
    except LookupError:
        return None
    if name in ("iso8859-1", "ascii"):
        return "cp1252"
    return name if name.startswith(_WRITTEN) else None


# --- what stands where ------------------------------------------------------------------------


class _Layout:
    """The words and the pictures of a page in one row, in its order, and which stretch of the row
    each tag holds. So how much a tag holds is read at once, however large the page; and the page's
    title, and the address it has others completed from. A picture given again right after itself,
    as for a browser that runs no script, counts once."""

    def __init__(self, root: Tag) -> None:
        self.pictures: list[Tag] = []
        self.title = ""
        self.base = ""
        self._row: list[str] = []
        self._pictures_before = [0]
        self._length_before = [0]
        #: Of each tag, where in the row what it holds begins and ends.
        self._stretch: dict[int, tuple[int, int]] = {}
        #: Of each tag, its place among all tags and that of the last it holds.
        self._places: dict[int, tuple[int, int]] = {}
        #: The tags that hold a caption, and their places.
        self._captions: list[Tag] = []
        self._caption_places: list[int] = []
        self._walk(root)

    def _walk(self, root: Tag) -> None:
        begun: dict[int, tuple[int, int]] = {}
        waiting: list[tuple[Tag | str, bool]] = [(root, True)]
        while waiting:
            each, shown = waiting.pop()
            if isinstance(each, str):
                if shown and (words := " ".join(each.split())):
                    self._put(words, 0)
                continue
            if id(each) in begun:
                first, place = begun[id(each)]
                self._stretch[id(each)] = (first, len(self._row))
                self._places[id(each)] = (place, len(begun))
                continue
            begun[id(each)] = (len(self._row), len(begun))
            self._note(each, len(begun) - 1)
            waiting.append((each, shown))
            if each.name != "template":
                inside = shown and each.name not in markup.UNSHOWN and each.name != "noscript"
                waiting.extend((held, inside) for held in reversed(each.held))

    def _note(self, tag: Tag, place: int) -> None:
        if tag.name == "img" and not tag.foreign:
            again = bool(self.pictures) and _largest(self.pictures[-1]) == _largest(tag)
            self.pictures.append(tag)
            self._put("", 0 if again else 1)
        elif tag.name == "title" and not tag.foreign:
            self.title = self.title or "".join(each for each in tag.held if isinstance(each, str))
        elif tag.name == "base":
            self.base = self.base or tag.get("href") or ""
        elif tag.name == "figcaption" or _names_a_caption(tag):
            self._captions.append(tag)
            self._caption_places.append(place)

    def _put(self, words: str, pictures: int) -> None:
        self._row.append(words)
        self._pictures_before.append(self._pictures_before[-1] + pictures)
        self._length_before.append(self._length_before[-1] + len(words))

    def caption(self, picture: Tag) -> str:
        """The caption of the figure that holds `picture`, or of what a page without one calls a
        caption and holds this picture alone."""
        for holder in picture.holders():
            if holder.name != "figure" and self._pictures_in(holder) > 1:
                continue
            if holder.name == "figure" or _names_a_caption(holder):
                first, last = self._places[id(holder)]
                at = bisect_right(self._caption_places, first)
                if at < len(self._captions) and self._caption_places[at] < last:
                    return self._words_in(self._captions[at])
        return ""

    def beside(self, picture: Tag) -> str:
        """The words that stand beside `picture`."""
        alone, found = picture, ""
        for holder in picture.holders():
            if self._pictures_in(holder) > 1:
                return found or self._next(alone, holder)
            if self._length_in(holder) > LONGEST:
                return found or self._after(picture)
            alone, found = holder, self._words_in(holder)
        return found

    def _next(self, alone: Tag, holder: Tag) -> str:
        """The words of what follows `alone`, a part of `holder` that holds one picture and no
        word. None where another such part stands right before it, since they may be either's."""
        beside = holder.tags
        at = next(at for at, each in enumerate(beside) if each is alone)
        if at + 1 == len(beside):
            return ""
        before, after = beside[at - 1] if at else None, beside[at + 1]
        if before is not None and self._pictures_in(before) and not self._length_in(before):
            return ""
        if self._pictures_in(after) or self._length_in(after) > LONGEST:
            return ""
        return self._words_in(after)

    def _pictures_in(self, tag: Tag) -> int:
        first, last = self._stretch[id(tag)]
        return self._pictures_before[last] - self._pictures_before[first]

    def _length_in(self, tag: Tag) -> int:
        first, last = self._stretch[id(tag)]
        return self._length_before[last] - self._length_before[first]

    def _words_in(self, tag: Tag) -> str:
        return self._between(*self._stretch[id(tag)])

    def _after(self, picture: Tag) -> str:
        """The words between `picture` and the next, as many as are kept."""
        first = last = self._stretch[id(picture)][1]
        while (
            last < len(self._row)
            and self._pictures_before[last + 1] == self._pictures_before[first]
            and self._length_before[last] - self._length_before[first] < LONGEST
        ):
            last += 1
        return self._between(first, last)

    def _between(self, first: int, last: int) -> str:
        return " ".join(each for each in self._row[first:last] if each)


def _names_a_caption(tag: Tag) -> bool:
    return "caption" in (tag.get("class") or "").lower()


# --- a picture --------------------------------------------------------------------------------


@dataclass
class _Found:
    addresses: list[str]
    words: dict[str, str] = field(default_factory=dict)


class _Pictures:
    """The pictures of a page whose addresses are written from `base`, each once."""

    def __init__(self, base: str) -> None:
        self._base = base
        self._found: dict[str, _Found] = {}

    def add(self, picture: Tag, layout: _Layout) -> None:
        addresses = list(
            dict.fromkeys(
                joined for each in _given(picture) if (joined := _joined(self._base, each))
            )
        )
        addresses.sort(key=lambda each: _OTHER_KIND.search(urlsplit(each).path) is not None)
        if not addresses:
            return
        found = self._found.setdefault(addresses[0], _Found([]))
        found.addresses += [each for each in addresses if each not in found.addresses]
        for kind, words in (
            ("alternative", picture.get("alt")),
            ("title", picture.get("title")),
            ("caption", layout.caption(picture)),
            ("beside", layout.beside(picture)),
        ):
            if not found.words.get(kind):
                found.words[kind] = _kept(words or "")

    def all(self) -> tuple[Shown, ...]:
        return tuple(Shown(tuple(each.addresses), **each.words) for each in self._found.values())


def _given(picture: Tag) -> Iterator[str]:
    """The addresses the markup gives `picture`, the largest first."""
    link = next((each for each in picture.holders() if each.name == "a"), None)
    linked = (link.get("href") if link is not None else None) or ""
    if _PICTURE_FILE.search(linked.partition("#")[0].partition("?")[0]):
        yield linked
    yield from filter(None, map(picture.get, _WHOLE))
    offered = list(_offered(picture))
    late = [each for each in map(picture.get, _LATE) if each]
    yield from offered
    yield from late
    if not late and not picture.has("data-srcset") and not picture.has("data-lazy-srcset"):
        yield picture.get("src") or ""


def _largest(picture: Tag) -> str | None:
    return next(filter(None, _given(picture)), None)


def _offered(picture: Tag) -> Iterator[str]:
    """The sizes a page offers a browser of `picture`, the largest first."""
    holder = picture.holder
    offering = [picture]
    if holder is not None and holder.name == "picture":
        offering += [each for each in holder.tags if each.name == "source"]
    width = _number(picture.get("width"))
    sizes = [
        (size if unit == "w" else size * width, address)
        for tag in offering
        for name in _SIZES
        for address, size, unit in _listed(tag.get(name) or "")
    ]
    sizes.sort(key=lambda each: -each[0])
    return (address for _, address in sizes)


def _listed(sizes: str) -> Iterator[tuple[str, float, str]]:
    """Each address of a list of sizes, with its number and what that counts: `w`, the picture's
    width, or `x`, how many times the size the page shows it at. An address may hold a comma, and
    ends at a space or at a comma that closes it."""
    rest = " ".join(sizes[:_LONGEST_LIST].split()).lstrip(" ,")
    while rest:
        address, _, rest = rest.partition(" ")
        described = ""
        if address.endswith(","):
            address = address.rstrip(",")
        else:
            described, _, rest = rest.partition(",")
        size = _SIZE.search(described)
        yield address, float(size[1]) if size else 1.0, size[2] if size else "x"
        rest = rest.lstrip(" ,")


def _number(text: str | None) -> float:
    match = re.match(r"\s*(\d{1,6})", text or "")
    return float(match[1]) if match else 1.0


def _joined(base: str, address: str) -> str:
    """`address` as a browser would complete it from `base`, or nothing where it is none of a file
    on the web."""
    if not address.strip():
        return ""
    try:
        whole = urljoin(base, address.strip())
        return whole if urlsplit(whole).scheme in ("http", "https") else ""
    except ValueError:
        return ""


def _kept(words: str) -> str:
    """`words` as they are kept: on one line, and no longer than is kept, cut between two words."""
    words = " ".join(plain(words).split())
    if len(words) <= LONGEST:
        return words
    return words[: LONGEST + 1].rpartition(" ")[0] or words[:LONGEST]


# --- which one is asked for -------------------------------------------------------------------


def _spaced(text: str) -> str:
    """The words of `text` alone, in one case, each between two spaces."""
    words = re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold())
    return f" {' '.join(words)} " if words else ""


def _fits(asked: str, picture: Shown) -> bool:
    if not asked:
        return False
    for text in map(_spaced, (picture.caption, picture.alternative, picture.title, picture.beside)):
        if asked in text or (text in asked and len(text.split()) >= _ENOUGH_WORDS):
            return True
    return False


def _same(asked: web_address.WebAddress, given: str) -> bool:
    try:
        return web_address.read(given) == asked
    except web_address.Unfit:
        return False
