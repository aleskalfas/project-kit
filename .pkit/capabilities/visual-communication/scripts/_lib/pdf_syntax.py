"""How a PDF writes a number, a name, a string, a colour, a point and a stream
(visual-communication DEC-005 points 9 and 10): what the PDF renderer (`plugins/pdf.py`) and
what draws a gradient for it (`pdf_gradients.py`) write alike.

Standard library only.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

#: The regular characters a PDF name does not hold as themselves.
_DELIMITERS = frozenset(b"()<>[]{}/%#")


def number(value: Any, places: int = 2) -> str:
    """A number as the file holds it: to `places` decimals, with no trailing zero, no
    exponent and no negative zero."""
    rounded = round(float(value), places) + 0.0
    if rounded == int(rounded):
        return str(int(rounded))
    return f"{rounded:.{places}f}".rstrip("0")


def pdf_name(text: str) -> str:
    """`text` as a PDF name, `/` first: its UTF-8 bytes, each regular character but `#` as
    itself, and every other byte as `#` and its two hexadecimal digits. A name cannot hold
    the byte 0, so U+0000 is written as U+FFFD; a lone surrogate is written as the three
    bytes UTF-8 would give it. So any name reaches the file as one name, and ends no
    dictionary or array it lies in."""
    data = text.replace("\0", "�").encode("utf-8", "surrogatepass")
    return "/" + "".join(
        chr(byte) if 0x21 <= byte <= 0x7E and byte not in _DELIMITERS else f"#{byte:02X}"
        for byte in data
    )


def pdf_string(text: str) -> str:
    """`text` as a PDF literal string, as a text string holds it: its bytes in ASCII, or
    UTF-16BE after its byte order mark where it holds another character; `(`, `)` and `\\`
    with a `\\` before them, and each byte that is not printable ASCII as its octal
    escape."""
    data = (
        text.encode("ascii")
        if text.isascii()
        else b"\xfe\xff" + text.encode("utf-16-be", "surrogatepass")
    )
    out = []
    for byte in data:
        if byte in b"()\\":
            out.append("\\" + chr(byte))
        elif 0x20 <= byte <= 0x7E:
            out.append(chr(byte))
        else:
            out.append(f"\\{byte:03o}")
    return "(" + "".join(out) + ")"


def colour_text(value: Mapping[str, Any]) -> tuple[str, float]:
    """A colour in canonical form as DeviceRGB's three components, each to 1/10 000, and
    its alpha."""
    return " ".join(number(c, 4) for c in value["components"]), float(value.get("alpha", 1))


def xy(x: float, y: float) -> str:
    """A point, across and down, as an operator takes it."""
    return f"{number(x)} {number(y)}"


def stream(data: bytes, entries: str = "") -> bytes:
    """A stream that holds `data`, uncompressed, with `entries` in its dictionary."""
    return f"<< /Length {len(data)}{entries} >>\nstream\n".encode("latin-1") + data + b"\nendstream"
