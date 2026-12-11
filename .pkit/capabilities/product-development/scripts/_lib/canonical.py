"""The canonical text of a value, by the JSON Canonicalization Scheme (RFC 8785), which every
fingerprint the capability takes is the digest of (DEC-002 point 7): no white space, each object's
members in the order of their keys' UTF-16 code units, each string escaped as ECMAScript's
`JSON.stringify` escapes it, and each number written as ECMAScript's `Number.prototype.toString`
writes it. JCS reads numbers as doubles, so an integer beyond the range a double holds exactly is
refused, as are a number that is not finite, a key that is not text, and any value JSON cannot hold.
The capability's own normalisation of the content comes before this step, and is `fingerprint`'s."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from decimal import Decimal
from typing import Any

#: The largest integer every smaller one of which a double holds exactly.
LARGEST_EXACT = 2**53 - 1

#: The characters a string writes with a short escape (RFC 8785 section 3.2.2.2).
_SHORT_ESCAPES = {
    '"': '\\"',
    "\\": "\\\\",
    "\b": "\\b",
    "\f": "\\f",
    "\n": "\\n",
    "\r": "\\r",
    "\t": "\\t",
}

#: The first character a string writes as itself, every one below it escaped.
_FIRST_PLAIN = 0x20

#: Where ECMAScript stops writing a number's digits in full and turns to an exponent.
_FULL_UP_TO = 21
_SMALLEST_IN_FULL = -6


class CanonicalError(Exception):
    """A value that has no canonical text."""


def text(value: Any) -> str:
    """The canonical text of `value`. Raises CanonicalError for a value it has none for."""
    pieces: list[str] = []
    _emit(value, pieces)
    return "".join(pieces)


def utf8(value: Any) -> bytes:
    """The canonical text of `value` as UTF-8, the bytes a digest is taken of. Raises
    CanonicalError, a string holding a lone surrogate among its causes."""
    try:
        return text(value).encode("utf-8")
    except UnicodeEncodeError as exc:
        raise CanonicalError(
            f"a string holds a lone surrogate, which UTF-8 cannot hold: {exc}"
        ) from exc


def _emit(value: Any, pieces: list[str]) -> None:
    if value is None or isinstance(value, bool):
        pieces.append({None: "null", True: "true", False: "false"}[value])
    elif isinstance(value, str):
        pieces.append(string(value))
    elif isinstance(value, (int, float)):
        pieces.append(number(value))
    elif isinstance(value, Mapping):
        _emit_object(value, pieces)
    elif isinstance(value, Sequence) and not isinstance(value, (bytes, bytearray)):
        pieces.append("[")
        for index, item in enumerate(value):
            pieces.append("," if index else "")
            _emit(item, pieces)
        pieces.append("]")
    else:
        raise CanonicalError(f"a value of the kind {type(value).__name__} has no JSON text")


def _emit_object(members: Mapping[Any, Any], pieces: list[str]) -> None:
    keys = list(members)
    stray = [key for key in keys if not isinstance(key, str)]
    if stray:
        raise CanonicalError(f"an object has a key that is not text: {stray[0]!r}")
    pieces.append("{")
    for index, key in enumerate(sorted(keys, key=lambda each: each.encode("utf-16-be"))):
        pieces.append(f"{',' if index else ''}{string(key)}:")
        _emit(members[key], pieces)
    pieces.append("}")


def string(value: str) -> str:
    """`value` as a JSON string, escaped as ECMAScript escapes it."""
    escaped = (
        _SHORT_ESCAPES.get(char) or (f"\\u{ord(char):04x}" if ord(char) < _FIRST_PLAIN else char)
        for char in value
    )
    return f'"{"".join(escaped)}"'


def number(value: float) -> str:
    """`value` as ECMAScript writes a number (RFC 8785 section 3.2.2.3)."""
    if isinstance(value, int):
        if abs(value) > LARGEST_EXACT:
            raise CanonicalError(
                f"the integer {value} lies beyond the range a double holds exactly"
            )
        return str(value)
    if not math.isfinite(value):
        raise CanonicalError(f"the number {value!r} is not finite, so JSON cannot hold it")
    if value == 0:
        return "0"
    sign = "-" if value < 0 else ""
    digits, point = _shortest_digits(abs(value))
    return sign + _placed(digits, point)


def _shortest_digits(value: float) -> tuple[str, int]:
    """The fewest significant digits that read back as `value`, and the place of the decimal point,
    counted from the left of them: `value` is `0.<digits>` times ten to that place."""
    _, figures, exponent = Decimal(repr(value)).as_tuple()
    digits = "".join(str(figure) for figure in figures).lstrip("0")
    return digits.rstrip("0"), len(digits) + int(exponent)


def _placed(digits: str, point: int) -> str:
    """`digits` written with the decimal point at `point`, in full or with an exponent, as
    ECMAScript chooses."""
    count = len(digits)
    if count <= point <= _FULL_UP_TO:
        return digits + "0" * (point - count)
    if 0 < point <= _FULL_UP_TO:
        return f"{digits[:point]}.{digits[point:]}"
    if _SMALLEST_IN_FULL < point <= 0:
        return f"0.{'0' * -point}{digits}"
    mantissa = digits if count == 1 else f"{digits[0]}.{digits[1:]}"
    exponent = point - 1
    return f"{mantissa}e{'+' if exponent >= 0 else '-'}{abs(exponent)}"
