"""The colours of a drawing's file, read from its style rules, its `style` attributes and its
attributes that are properties (visual-communication DEC-097 points 2 and 3).

- **Names.** One style rule, of the file's root, gives each colour a name and a value, as CSS
  variables: `:root{--sea:#14788a;--night:#1c2150}`. A name has the shape of a token's last
  segment, and a value is a plain colour, `#rgb`, `#rrggbb` or `#rrggbbaa`.
- **Paints.** Every colour a property takes is a name, `var(--sea)`, or a mix of two,
  `color-mix(in oklab, var(--sea) 55%, var(--night))`, or is black, white or a grey, which may
  stand unnamed, in a mix too. Any other is refused.
- **What a rule may not hold:** an at-rule, such as a media query, a font or an animation; an
  address outside the file; a property no drawing takes; and an escape, which could hide any
  of these from this reader.

What it cannot read it refuses, since a browser could read it otherwise. It knows nothing of
XML (`svg_drawings`), and stands on the standard library alone.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field

from _lib.names import is_name

#: The properties whose value is a colour.
PAINTS = ("fill", "stroke", "color", "stop-color", "flood-color", "lighting-color")

#: Every property a drawing's file may give, as an attribute or in a style.
PROPERTIES = frozenset(
    {
        *PAINTS,
        *("fill-opacity", "fill-rule", "opacity", "stop-opacity", "flood-opacity"),
        *("stroke-width", "stroke-opacity", "stroke-linecap", "stroke-linejoin"),
        *("stroke-miterlimit", "stroke-dasharray", "stroke-dashoffset", "paint-order"),
        *("marker", "marker-start", "marker-mid", "marker-end"),
        *("filter", "mask", "mask-type", "clip-path", "clip-rule"),
        *("mix-blend-mode", "isolation", "display", "visibility", "overflow"),
        *("transform", "transform-origin", "transform-box", "vector-effect"),
        *("color-interpolation", "color-interpolation-filters"),
        *("shape-rendering", "image-rendering", "color-rendering"),
        *("d", "x", "y", "width", "height", "cx", "cy", "r", "rx", "ry"),
    }
)

#: The words of black, white and the greys, which may stand unnamed.
_GREYS = frozenset(
    {
        *("black", "white", "gray", "grey", "silver", "gainsboro", "whitesmoke"),
        *("dimgray", "dimgrey", "darkgray", "darkgrey", "lightgray", "lightgrey"),
    }
)

#: The words a paint may be that name no colour of their own.
_NO_COLOUR = frozenset({"none", "transparent", "currentcolor", "inherit"})

#: What each at-rule a file may not hold is, in words.
_AT_RULES = {
    "media": "a media query",
    "import": "an outside address",
    "font-face": "a font",
    "keyframes": "an animation",
}

_NAMED = r"var\(\s*--([A-Za-z0-9_-]+)\s*\)"
_HEX = r"#(?:[0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3,4})\b"
_RGB = r"rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)(?:[\s,/]+[\d.]+%?)?\s*\)"
_PART = rf"(?:{_NAMED}|{_HEX}|[a-z]+)(?:\s+[\d.]+%)?"
_MIX = re.compile(
    rf"color-mix\(\s*in\s+[a-z0-9-]+(?:\s+[a-z]+\s+hue)?\s*,\s*{_PART}\s*,\s*{_PART}\s*\)",
    re.IGNORECASE,
)
_VAR = re.compile(_NAMED, re.IGNORECASE)
_LOCAL = re.compile(r"url\(\s*(['\"]?)#[^'\")\s]+\1\s*\)", re.IGNORECASE)
_WRITTEN = re.compile(
    rf"{_HEX}|{_RGB}|(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color|color-mix|light-dark|var)"
    r"\([^()]*\)?",
    re.IGNORECASE,
)
_WORD = re.compile(r"(?<![\w.#-])[a-z][a-z-]*(?![\w(-])", re.IGNORECASE)
_PLAIN = re.compile(r"^#(?:[0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})$", re.IGNORECASE)
_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
_ROOT = (":root", ":where(:root)", "svg")


@dataclass
class Colours:
    """What a file's styles give and use, gathered as it is read: each name with its value,
    `#rrggbb` or `#rrggbbaa`; each name a paint uses; and what is wrong, in words, each once."""

    named: dict[str, str] = field(default_factory=dict)
    used: dict[str, None] = field(default_factory=dict)
    faults: dict[str, None] = field(default_factory=dict)
    held: dict[str, None] = field(default_factory=dict)
    _refused: set[str] = field(default_factory=set)
    _naming: int = 0

    def fault(self, what: str) -> None:
        """A colour that breaks DEC-097 point 2."""
        self.faults[what] = None

    def holds(self, what: str) -> None:
        """What DEC-097 point 3 refuses, in words."""
        self.held[what] = None

    # -- reading

    def rules(self, text: str) -> None:
        """Reads the text of a style element."""
        for prelude, body in self._statements(_COMMENT.sub(" ", text)):
            if prelude.startswith("@"):
                word = re.split(r"[^a-z-]", prelude[1:].lower(), maxsplit=1)[0]
                self.holds(_AT_RULES.get(word, f"the rule `@{word}`"))
            elif body is None or "{" in body:
                self.fault(f"a style rule cannot be read: `{_short(prelude)}`")
            else:
                self._rule(prelude, body)

    def _statements(self, text: str) -> Iterator[tuple[str, str | None]]:
        """Each statement of a style: what comes before its block, and the block, None where it
        opens or closes none."""
        if "\\" in text:
            self.fault("a style holds an escape, `\\`, which is not read here")
            return
        at = 0
        while text[at:].strip():
            opening, end = text.find("{", at), text.find(";", at)
            if opening < 0 or 0 <= end < opening:
                stop = end if end >= 0 else len(text)
                yield text[at:stop].strip(), None
                at = stop + 1
                continue
            depth, close = 1, opening + 1
            while close < len(text) and depth:
                depth += {"{": 1, "}": -1}.get(text[close], 0)
                close += 1
            yield text[at:opening].strip(), text[opening + 1 : close - 1] if not depth else None
            at = close

    def _rule(self, selector: str, body: str) -> None:
        declared = list(self._declarations(body))
        names = [(prop[2:], value) for prop, value in declared if prop.startswith("--")]
        if names:
            self._naming += 1
            if self._naming > 1:
                self.fault("more than one style rule names colours: give every name in one rule")
            elif selector.strip().lower() not in _ROOT:
                self.fault(
                    f"the rule that names the colours is `{_short(selector)}`'s: write it on "
                    "`:root`, so every part reads it"
                )
            for name, value in names:
                self._name(name, value)
        for prop, value in declared:
            if not prop.startswith("--"):
                self.property(prop, value)

    def style(self, text: str) -> None:
        """Reads the value of a `style` attribute."""
        if "\\" in text:
            self.fault("a style holds an escape, `\\`, which is not read here")
            return
        for prop, value in self._declarations(_COMMENT.sub(" ", text)):
            if prop.startswith("--"):
                self.fault(f"`{prop}` is named in a `style` attribute: name it in the style rule")
            else:
                self.property(prop, value)

    def _declarations(self, body: str) -> Iterator[tuple[str, str]]:
        for each in body.split(";"):
            if not each.strip():
                continue
            prop, colon, value = each.partition(":")
            if not colon:
                self.fault(f"a style cannot be read: `{_short(each)}`")
                continue
            held = re.sub(r"!\s*important\s*$", "", value.strip(), flags=re.IGNORECASE)
            prop = prop.strip()
            yield prop if prop.startswith("--") else prop.lower(), held.strip()

    def _name(self, name: str, value: str) -> None:
        self._refused.add(name)
        if not is_name(name):
            self.fault(
                f"the colour name `--{name}` is not of lower-case words joined by hyphens, as a "
                "token's name is"
            )
        elif name in self.named:
            self.fault(f"the colour `--{name}` is named twice")
        elif not _PLAIN.match(value):
            self.fault(
                f"the colour `--{name}` is `{_short(value)}`, which is no plain colour, such as "
                "`#14788a`: write a mix in the paint that uses it"
            )
        else:
            self.named[name] = _full(value.lower())

    def property(self, prop: str, value: str) -> None:
        """Reads one property, an attribute's or a style's."""
        if prop.startswith("font") or prop in ("letter-spacing", "word-spacing", "text-anchor"):
            self.holds("a font")
            return
        if prop.startswith(("animation", "transition")):
            self.holds("an animation")
            return
        if prop not in PROPERTIES:
            self.holds(f"the property `{prop}`, which no drawing takes")
            return
        if "\\" in value:
            self.fault(f"the `{prop}` `{_short(value)}` holds an escape, which is not read here")
            return
        for name in _VAR.findall(value):
            self.used[name] = None
        if self.addresses(value):
            return
        left = _VAR.sub(" ", _MIX.sub(self._mixed, _LOCAL.sub(" ", value)))
        for found in _WRITTEN.finditer(left):
            if not _grey(found.group()):
                self._unnamed(prop, found.group())
        if prop in PAINTS or prop == "filter":
            for word in _WORD.findall(_WRITTEN.sub(" ", left)):
                if word.lower() not in _GREYS | _NO_COLOUR:
                    self._unnamed(prop, word)

    def _mixed(self, found: re.Match[str]) -> str:
        """What a mix of two leaves to read: each colour in it written with no name."""
        inner = re.sub(r"^color-mix\([^,]*,", "", found.group(), flags=re.IGNORECASE)[:-1]
        return " ".join(re.sub(r"\s[\d.]+%", " ", part) for part in inner.split(","))

    def _unnamed(self, prop: str, colour: str) -> None:
        self.fault(
            f"the `{prop}` `{_short(colour)}` is a colour with no name: name it in the style rule, "
            "and paint with the name or a mix of two"
        )

    def addresses(self, value: str) -> bool:
        """Whether `value` holds an address outside the file, which is then kept as such."""
        outside = "url(" in _LOCAL.sub("", value).lower().replace(" ", "")
        if outside:
            self.holds("an outside address")
        return outside

    def close(self) -> None:
        """Judges, once the whole file is read, that each name a paint uses is given."""
        for name in self.used:
            if name not in self.named and name not in self._refused:
                self.fault(f"a paint uses `var(--{name})`, a name the style rule does not give")


def bound(colours: Mapping[str, str]) -> str:
    """A style rule that gives each name of `colours` its value, over the file's own."""
    given = ";".join(f"--{name}:{value} !important" for name, value in sorted(colours.items()))
    return f":root{{{given}}}"


def _grey(colour: str) -> bool:
    """Whether a colour written out is black, white or a grey."""
    if colour.startswith("#"):
        digits = _full(colour.lower())[1:7]
        return digits[:2] == digits[2:4] == digits[4:]
    found = re.fullmatch(_RGB, colour, re.IGNORECASE)
    return found is not None and found.group(1) == found.group(2) == found.group(3)


def _full(colour: str) -> str:
    """A colour written with one digit for each channel, with two."""
    digits = colour[1:]
    return "#" + ("".join(digit * 2 for digit in digits) if len(digits) < 6 else digits)


def _short(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= 40 else f"{text[:39]}…"
