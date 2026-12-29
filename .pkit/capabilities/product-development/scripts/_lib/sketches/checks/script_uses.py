"""What a script plainly uses, read from its text and never run (DEC-007 point 8): each use of what
loads, connects, sends or moves the page away, and each address it names. It reads the plain forms
alone, `fetch(...)` and `window.open(...)`, never one a script hides, such as
`window['fe' + 'tch']`: what holds a page is the policy the save puts first in it (DEC-007 point
1).

Words in a comment are no use, nor are those in a string, so a sign that reads "open (till 8)" is
none. A name the script gives a thing of its own, such as `const open = ...`, is its own thing."""

from __future__ import annotations

import re
from collections.abc import Callable

#: How long an expression between two `/`, and a function's own name, are read to be.
_LONGEST = 200

#: The parts of a script whose words are no code: a comment, a string, and an expression that
#: stands where a value may start.
_APART = re.compile(
    r"(?P<comment>/\*.*?(?:\*/|\Z)|//[^\n]*)"
    r"|(?P<string>'(?:\\.|[^'\\\n])*'|\"(?:\\.|[^\"\\\n])*\")"
    r"|(?P<template>`(?:\\.|[^`\\])*`)"
    rf"|(?<=[(,=:\[!&|?{{}};])(?P<space>\s*)/(?![/*])"
    rf"(?:\\.|\[(?:\\.|[^\]\\\n]){{0,{_LONGEST}}}\]|[^/\\\[\n]){{1,{_LONGEST}}}/",
    re.DOTALL,
)

#: What a statement declares, whole.
_DECLARED = re.compile(r"\b(?:const|let|var)\s(?P<all>[^;]*)")

_FILLED = re.compile(r"\$\{([^}]*)\}")

#: What stands before a name of the browser's own: nothing it is a part of, or the window.
_WINDOW = ("window", "self", "globalThis", "top", "parent", "document")
_ITS = rf"(?<![\w$.])(?:(?:{'|'.join(_WINDOW)})\s*\.\s*)*"

#: A call, not the head of a method a script writes for a thing of its own, `open() { ... }`.
_CALL = r"\s*\((?![^()]*\)\s*\{)"

#: The uses that go by one name, called or made, by the name a script may have taken for its own.
_CALLED = {
    "fetch": rf"{_ITS}fetch{_CALL}",
    "open": rf"{_ITS}open{_CALL}",
    "importScripts": rf"{_ITS}importScripts\s*\(",
    "XMLHttpRequest": rf"{_ITS}XMLHttpRequest\b",
    "WebSocket": rf"{_ITS}WebSocket(?:Stream)?\b",
    "WebTransport": rf"{_ITS}WebTransport\b",
    "EventSource": rf"{_ITS}EventSource\b",
    "RTCPeerConnection": rf"{_ITS}(?:webkit)?RTCPeerConnection\b",
    "Worker": rf"{_ITS}(?:Shared)?Worker\s*\(",
    "location": rf"{_ITS}location\s*(?:\.\s*(?:href|hash|search|pathname|host|hostname|port|"
    r"protocol)\s*)?=(?![=>])|"
    rf"{_ITS}location\s*\.\s*(?:assign|replace|reload)\s*\(",
    "history": rf"{_ITS}history\s*\.\s*(?:back|forward|go)\s*\(",
    "navigation": rf"{_ITS}navigation\s*\.\s*(?:navigate|reload|back|forward|traverseTo)\s*\(",
}

#: The uses that no name of a script's own could be.
_ALWAYS = (
    r"\bsendBeacon\s*\(",
    r"\bserviceWorker\s*\.\s*register\s*\(",
    r"(?<![\w$.])import(?:\s*[({*]|\s+[\w$]|\s*(?=''))",
    r"\.\s*(?:requestSubmit|submit)\s*\(",
)

#: A thing given an address of a file, in a string the page would load.
_GIVEN = re.compile(
    r"\.\s*(?:src|srcset|href(?:\s*\.\s*baseVal)?)\s*=\s*(['\"`])(?P<plain>(?:(?!\1).)*)\1"
    r"|\bsetAttribute(?:NS)?\s*\([^()]*?(['\"`])(?:xlink:)?(?:src|srcset|href)\3\s*,"
    r"\s*(['\"`])(?P<set>(?:(?!\4).)*)\4"
)

ADDRESS = re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s'\"`<>)\\]+", re.IGNORECASE)


def uses(script: str) -> list[str]:
    """Each plain use in `script` of what loads, connects, sends or moves the page away, as it
    stands there, each once."""
    code = _APART.sub(_as_code, script)
    found = [
        (match.start(), match[0])
        for name, pattern in _CALLED.items()
        for taken in [_takes(code, name)]
        for match in re.finditer(pattern, code)
        if not taken or match[0].startswith(_WINDOW)
    ]
    found += [(match.start(), match[0]) for each in _ALWAYS for match in re.finditer(each, code)]
    return list(dict.fromkeys(" ".join(said.split()).rstrip("('") for _, said in sorted(found)))


def addresses(script: str, inside: Callable[[str], bool]) -> list[str]:
    """Each address `script` names that is not `inside` the page, each once: one written whole, and
    one it gives a thing that loads what it names."""
    script = _APART.sub(lambda apart: " " if apart["comment"] is not None else apart[0], script)
    found = [match[0] for match in ADDRESS.finditer(script)]
    for match in _GIVEN.finditer(script):
        given = match["plain"] if match["plain"] is not None else match["set"]
        if "${" not in given and not ADDRESS.search(given):
            found.append(given)
    return [each for each in dict.fromkeys(found) if not inside(each)]


def _as_code(apart: re.Match[str]) -> str:
    """What stands for a part of a script whose words are no code: a space for a comment, an empty
    string for any other, with the code a template fills in."""
    if apart["comment"] is not None:
        return " "
    if apart["template"] is not None:
        return "''" + "".join(f"({each})" for each in _FILLED.findall(apart["template"]))
    return (apart["space"] or "") + "''"


def _takes(code: str, name: str) -> bool:
    """Whether `code` gives a thing of its own the name `name`: declared, or taken as an
    argument."""
    declares = rf"(?:^|[,{{\[])\s*{name}\s*(?:=(?!=)|[,}}\]\n]|\Z)"
    if any(re.search(declares, each["all"]) for each in _DECLARED.finditer(code)):
        return True
    return any(
        re.search(pattern, code)
        for pattern in (
            rf"\b(?:function|class)\s+{name}\b",
            rf"\bfunction\b[^(){{}}]{{0,{_LONGEST}}}\([^()]*\b{name}\b[^()]*\)",
            rf"\([^()]*(?<![.\w$]){name}\b[^()]*\)\s*=>",
            rf"(?<![.\w$]){name}\s*=>",
        )
    )
