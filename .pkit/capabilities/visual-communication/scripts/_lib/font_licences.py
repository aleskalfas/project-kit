"""The three open-font licences a staged font may be under, and what a machine reads of each
(visual-communication DEC-088 point 2).

- **The licences:** the SIL Open Font License 1.1, the Apache License 2.0 and the Ubuntu Font
  Licence 1.0 (`LICENCES`), each with the folder the Google Fonts repository files its
  families in, the word its metadata file's `license:` field gives it, and the name of the
  licence file its families' folders hold.
- **What the font says of itself** (`said_by_font`): its name table's licence description
  and licence address, name IDs 13 and 14. The description names the licence, and the
  address is one known for it (`Licence.addresses`), both to one licence. No licence text is
  matched.
- **A static face** (`is_variable`): a font with no `fvar` table. The engine measures a font
  at its default weight, so a variable font is never staged.
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass

from fontTools.ttLib import TTFont, TTLibError

#: The name IDs of a font's licence description and licence address.
DESCRIPTION_ID = 13
ADDRESS_ID = 14


@dataclass(frozen=True)
class Licence:
    """An open-font licence a staged font may be under.

    `folder` is the Google Fonts repository's folder of its families, `metadata` the word its
    families' metadata files give it, `file` the name of its licence file in a family's
    folder, `named` the words a font's licence description names it by, and `addresses` its
    known addresses, each with no scheme, no `www.`, no trailing `/`, in lower case."""

    name: str
    folder: str
    metadata: str
    file: str
    named: re.Pattern[str]
    addresses: tuple[str, ...]

    def knows(self, address: str) -> bool:
        """Whether `address` is one known for the licence, its scheme, a `www.` and a
        trailing `/` aside."""
        return _bare(address) in self.addresses


OFL = Licence(
    name="SIL Open Font License 1.1",
    folder="ofl",
    metadata="OFL",
    file="OFL.txt",
    named=re.compile(r"open font licen[cs]e", re.IGNORECASE),
    addresses=(
        "openfontlicense.org",
        "scripts.sil.org/ofl",
        "scripts.sil.org/ofl_web",
        "scripts.sil.org/cms/scripts/page.php?site_id=nrsi&id=ofl",
    ),
)
APACHE = Licence(
    name="Apache License 2.0",
    folder="apache",
    metadata="APACHE2",
    file="LICENSE.txt",
    named=re.compile(r"apache licen[cs]e", re.IGNORECASE),
    addresses=("apache.org/licenses/license-2.0", "apache.org/licenses/license-2.0.html"),
)
UFL = Licence(
    name="Ubuntu Font Licence 1.0",
    folder="ufl",
    metadata="UFL",
    file="UFL.txt",
    named=re.compile(r"ubuntu font licen[cs]e", re.IGNORECASE),
    addresses=("font.ubuntu.com/ufl", "font.ubuntu.com/licence", "font.ubuntu.com/license"),
)

#: The licences a font may be staged under, in the order a message names them.
LICENCES = (OFL, APACHE, UFL)

#: The file beside an Apache family's licence that comes with its fonts where it lies there.
NOTICE = "NOTICE"

#: The `license:` field at the top level of a family's metadata file, `METADATA.pb`.
_METADATA_LICENCE = re.compile(r'^license:\s*"([^"]*)"\s*$', re.MULTILINE)


class FontUnreadable(Exception):
    """A file a font's checks cannot read as a font: the message says why."""


def by_folder(folder: str) -> Licence | None:
    """The licence whose families the Google Fonts repository files in `folder`, or None."""
    return next((each for each in LICENCES if each.folder == folder), None)


def by_metadata(text: str) -> str | None:
    """The word the `license:` field at the top level of a family's metadata file gives, or
    None where it gives none."""
    found = _METADATA_LICENCE.search(text)
    return found.group(1) if found else None


def said_by_font(data: bytes) -> tuple[Licence | None, str]:
    """The licence a font's name table names, by its licence description and its licence
    address together, or None and why it names none. Raises FontUnreadable."""
    font = _font(data)
    names = font.get("name")
    description = names.getDebugName(DESCRIPTION_ID) if names is not None else None
    address = names.getDebugName(ADDRESS_ID) if names is not None else None
    if not description or not address:
        return None, "its name table gives no licence description and licence address"
    by_words = [each for each in LICENCES if each.named.search(description)]
    by_address = [each for each in LICENCES if each.knows(address)]
    if len(by_words) == 1 and by_words == by_address:
        return by_words[0], ""
    if not by_address:
        return None, f"its licence address, `{address}`, is none known for an open-font licence"
    if not by_words:
        return None, "its licence description names none of the open-font licences"
    return None, (
        f"its licence description and its licence address, `{address}`, name different licences"
    )


def is_variable(data: bytes) -> bool:
    """Whether a font is variable: it holds an `fvar` table. Raises FontUnreadable."""
    return "fvar" in _font(data)


def _font(data: bytes) -> TTFont:
    try:
        return TTFont(io.BytesIO(data), lazy=True, fontNumber=0)
    except (TTLibError, OSError, ValueError, AssertionError) as exc:
        raise FontUnreadable(f"it cannot be read as a font ({exc})") from exc


def _bare(address: str) -> str:
    """`address` with no scheme, no `www.` and no trailing `/`, in lower case."""
    bare = re.sub(r"^[a-z][a-z0-9+.-]*://", "", address.strip().lower())
    return bare.removeprefix("www.").rstrip("/")
