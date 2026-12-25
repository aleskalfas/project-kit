"""How far an SVG transform stretches what it moves, from its text (DEC-009 point 5): a transform
read as a matrix, without the part of it that only moves; two joined; and, of one, the smallest and
the largest it stretches a length over all directions, and whether it mirrors. It names nothing of a
sketch."""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass

_NUMBER = r"[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?"
_CALL = re.compile(r"(?P<name>[A-Za-z]+)\s*\((?P<given>[^()]*)\)\s*,?\s*")
_EACH = re.compile(_NUMBER, re.IGNORECASE)


@dataclass(frozen=True)
class Matrix:
    """How a point (x, y) is turned and stretched: to (a x + c y, b x + d y)."""

    a: float = 1.0
    b: float = 0.0
    c: float = 0.0
    d: float = 1.0

    def __matmul__(self, inner: Matrix) -> Matrix:
        """What `inner` does and then this, as where a tag moved by `inner` stands in one moved by
        this."""
        return Matrix(
            self.a * inner.a + self.c * inner.b,
            self.b * inner.a + self.d * inner.b,
            self.a * inner.c + self.c * inner.d,
            self.b * inner.c + self.d * inner.d,
        )

    @property
    def factors(self) -> tuple[float, float]:
        """The smallest and the largest it stretches a length, over all directions."""
        half = (self.a**2 + self.b**2 + self.c**2 + self.d**2) / 2
        apart = math.sqrt(max(0.0, half**2 - self._area**2))
        return math.sqrt(max(0.0, half - apart)), math.sqrt(half + apart)

    @property
    def mirrors(self) -> bool:
        return self._area < 0

    @property
    def _area(self) -> float:
        return self.a * self.d - self.b * self.c


def read(text: str) -> Matrix | None:
    """The matrix of the transform `text`, or None where a browser would make nothing of it."""
    matrix, at = Matrix(), 0
    text = text.strip()
    if text == "none":
        return matrix
    while at < len(text):
        call = _CALL.match(text, at)
        if call is None or _EACH.sub("", call["given"]).strip(" ,\t\r\n"):
            return None
        given = [float(each) for each in _EACH.findall(call["given"])]
        if len(given) not in _KINDS.get(call["name"], ()):
            return None
        matrix = matrix @ _made(call["name"], given)
        at = call.end()
    return matrix


#: How many numbers each kind of transform takes.
_KINDS: Mapping[str, tuple[int, ...]] = {
    "matrix": (6,),
    "translate": (1, 2),
    "scale": (1, 2),
    "rotate": (1, 3),
    "skewX": (1,),
    "skewY": (1,),
}


def _made(kind: str, given: list[float]) -> Matrix:
    if kind == "matrix":
        return Matrix(*given[:4])
    if kind == "scale":
        return Matrix(a=given[0], d=given[-1])
    turned = math.radians(given[0])
    if kind == "rotate":
        return Matrix(math.cos(turned), math.sin(turned), -math.sin(turned), math.cos(turned))
    if kind == "skewX":
        return Matrix(c=math.tan(turned))
    if kind == "skewY":
        return Matrix(b=math.tan(turned))
    return Matrix()
