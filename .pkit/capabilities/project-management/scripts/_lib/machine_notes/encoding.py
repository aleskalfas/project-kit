"""How a value is written inside a note, so that no value can end the note."""

from __future__ import annotations

import string

# Kept as they are in a value: letters, digits and a few marks that cannot
# end an HTML comment. A hyphen that follows a hyphen is encoded.
_SAFE = frozenset(string.ascii_letters + string.digits + "._~:/@+-")


def encode(value: str) -> str:
    """A value encoded for a stamp or a marker: no space, no ``>`` and no run
    of two hyphens survive, so no value can end the HTML comment it sits in.
    ``urllib.parse.unquote`` reads it back."""
    out: list[str] = []
    previous = ""
    for ch in value:
        if ch in _SAFE and not (ch == "-" and previous == "-"):
            out.append(ch)
        else:
            out.extend(f"%{b:02X}" for b in ch.encode("utf-8"))
        previous = ch
    return "".join(out)
