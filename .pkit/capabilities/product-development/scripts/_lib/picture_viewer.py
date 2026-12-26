"""The look at one picture (DEC-010 point 4): the capability's picture viewer, an agent that can
open two files and nothing else, started once for each picture through the backbone's looking run
([pkit:ADR-126]). It is handed the picture and the words, its caption and what is looked for, and
its answer comes back as a description, held to its form (`picture_description`), or as why there is
none. No word of the viewer's stands in that why."""

from __future__ import annotations

import json
import subprocess
import tempfile
import time
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import backbone, picture_description
from _lib.picture_limits import LookLimits
from _lib.reading import as_mapping, as_text

AGENT = "product-picture-viewer"

#: The name the picture takes in the run's folder, by its file's kind, and the words' name.
PICTURE = {"jpeg": "picture.jpg", "png": "picture.png"}
WORDS = "words.txt"

#: The version of the backbone's answer read here (the CLI reference, "Agent runs").
_VERSION = 1

# --- why a picture was not looked at ------------------------------------------------------------

#: No run started: there is no harness, or none that runs an agent here.
NO_RUN = "no-run"
#: Too little of the call's time was left to start one, or the look took longer than it had.
NO_TIME = "no-time"
TIMED_OUT = "timed-out"
#: The run ended with no answer to hand on, or the backbone held the answer back.
FAILED = "failed"
WITHHELD = "withheld"
#: The answer is none of the form's.
BROKEN_FORM = "broken-form"

#: Those that cost nothing, since no agent ran.
UNSTARTED = frozenset((NO_RUN, NO_TIME))


class NotLooked(Exception):
    """Why a picture was not looked at: one of the names above, and in words."""

    def __init__(self, why: str, words: str) -> None:
        super().__init__(words)
        self.why = why


@dataclass(frozen=True)
class ToLookAt:
    """A picture to look at: its file and that file's kind, `jpeg` or `png`, its caption, which may
    be empty, and what is looked for."""

    file: Path
    kind: str
    caption: str
    looked_for: str


def look(root: Path, picture: ToLookAt, by: float, limits: LookLimits) -> dict[str, Any]:
    """The description of `picture`, by the moment `by` of the monotonic clock, in the project at
    `root`. Raises NotLooked."""
    seconds = min(limits.seconds, int(by - time.monotonic()) - limits.ending)
    if seconds < limits.least_seconds:
        raise NotLooked(NO_TIME, "too little of the call's time was left to look at it")
    answer = _answer(root, picture, seconds, limits)
    try:
        return picture_description.read(answer, limits)
    except picture_description.BrokenForm as exc:
        raise NotLooked(BROKEN_FORM, f"what was said of it breaks its form: {exc}") from exc


def _answer(root: Path, picture: ToLookAt, seconds: int, limits: LookLimits) -> str:
    """The viewer's answer on `picture`, within `seconds`. Raises NotLooked where none is handed
    on."""
    name = PICTURE[picture.kind]
    with tempfile.TemporaryDirectory(prefix="product-picture-") as folder:
        words = Path(folder) / WORDS
        words.write_text(_words(picture), encoding="utf-8")
        argv = ["pkit", "agents", "run", "--look", f"{name}={picture.file}"]
        argv += ["--look", f"{WORDS}={words}", "--limit", str(seconds), "--json", "--", AGENT]
        try:
            done = backbone.run(
                argv,
                cwd=root,
                input=_brief(name, limits),
                capture_output=True,
                text=True,
                check=False,
                timeout=seconds + limits.ending,
            )
        except subprocess.TimeoutExpired as exc:
            raise NotLooked(TIMED_OUT, f"the look did not end within {seconds} seconds") from exc
        except OSError as exc:
            raise NotLooked(NO_RUN, f"`pkit` could not be started: {exc}") from exc
    return _handed_on(_document(str(done.stdout or "")), seconds)


def _document(text: str) -> Mapping[str, Any]:
    """The backbone's answer `text`. Raises NotLooked where it is none this module reads."""
    try:
        document = as_mapping(json.loads(text))
    except ValueError:
        document = {}
    if document.get("schema_version") != _VERSION:
        raise NotLooked(NO_RUN, "`pkit agents run` gave no answer this command reads")
    return document


def _handed_on(document: Mapping[str, Any], seconds: int) -> str:
    """The viewer's answer in the backbone's `document`. Raises NotLooked where the document does
    not say that the run finished with nothing held against it."""
    ending, reason = document.get("ending"), as_text(document.get("reason")) or "it does not say"
    if ending == "timed-out":
        raise NotLooked(TIMED_OUT, f"the look did not end within {seconds} seconds")
    if ending in ("not-started", "refused"):
        raise NotLooked(NO_RUN, f"no run started: {reason}")
    if ending != "finished" or "withheld" not in document:
        raise NotLooked(FAILED, f"the run gave no answer: {reason}")
    withheld = document["withheld"]
    if withheld is not None:
        raise NotLooked(WITHHELD, f"its answer was withheld: {withheld}")
    output = as_text(document.get("output"))
    if document.get("exit_code") != 0 or not output:
        raise NotLooked(FAILED, "the run ended without an answer")
    return output


def _words(picture: ToLookAt) -> str:
    beside = picture.caption or "(none)"
    return f"The words its page has with the picture: {beside}\nLooked for: {picture.looked_for}\n"


def _brief(name: str, limits: LookLimits) -> str:
    most = ", ".join(f"`{key}` {each}" for key, each in limits.texts.items())
    return (
        f"The picture is `{name}`, and the words are `{WORDS}`. Open the picture first, by itself, "
        f"settle what is visible, and only then open the words. Answer with the one JSON object "
        f"your definition gives. The most characters of each text: {most}. The most things: "
        f"{limits.things}."
    )
