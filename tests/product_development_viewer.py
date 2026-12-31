"""A field's pictures as product-development's tests find them (DEC-010): a product with an
exploration of old espresso machines and the person's yes to pictures, the researcher's documents,
and a stand-in for the picture viewer. The stand-in answers `pkit agents run` for the looking run,
which starts no agent: it keeps what it was handed and gives the answer a test set for what was
looked for. Every other `pkit` call goes on to the evidence capability's in-process one."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tests import product_development_world as pd
from tests.evidence_in_process import EvidencePkit
from tests.product_development_world import DECIDED, World, ok, started

PRODUCT = "cafe"
EXPLORATION = f"{PRODUCT}--ex-001-espresso-machines"
FOLDER = f"{pd.LOCATION}/products/{PRODUCT}"
YES = f"{FOLDER}/{EXPLORATION}.pictures-yes.yaml"
PART = "lever-machines"
REPORT = f"{EXPLORATION}--01-{PART}"
DOCUMENTS = ".agent-workspace/product-development/research"
PICTURES = f".agent-workspace/product-development/pictures/{EXPLORATION}/{PART}"

WORDS = (
    *("--slug", "espresso-machines", "--field", "How old espresso machines were worked"),
    *("--cover", "Their controls, and where the barista stood", "--depth", "overview"),
    *("--purpose", "To decide how the counter looks"),
)

#: What a look keeps of a picture that shows what was looked for.
SEEN: dict[str, Any] = {
    "title": "Chrome lever with a wooden handle",
    "short-name": "Lever",
    "visible": "A chrome lever with a wooden handle, close up.",
    "lettering": "SHUT THE STEAM FIRST",
    "to-the-viewer": {"any": False, "asks": None},
    "kind": "photograph",
    "things": [{"name": "Brewing lever", "known": "seen", "sure": "sure", "at": [[420, 380]]}],
    "against-caption": {"fit": "fits", "why": "The lever is the main thing."},
    "against-looked-for": {"shown": "clearly", "why": "The whole handle is in view."},
}

#: The width and the height, in pixels, of each picture the site gives.
SIZE = (60, 40)

#: What the viewer answers for that of a picture of this size, its point in pixels.
SAID: dict[str, Any] = {**SEEN, "things": [{**SEEN["things"][0], "at": [[25.2, 15.2]]}]}

#: How the backbone says that a looking run finished with nothing held against it.
FINISHED: dict[str, Any] = {
    "schema_version": 1,
    "ending": "finished",
    "exit_code": 0,
    "reason": "",
    "withheld": None,
}


@dataclass
class Handed:
    """What one looking run was handed: its command, its brief, and each file by its name."""

    argv: list[str]
    brief: str
    files: dict[str, bytes]

    @property
    def words(self) -> str:
        return self.files["words.txt"].decode("utf-8")


@dataclass
class Viewer:
    """The in-process `pkit`, with the looking run answered as a test says: the document, or what
    makes it from what was handed over."""

    answer: dict[str, Any] | Callable[[Handed], dict[str, Any]] = field(
        default_factory=lambda: finished()
    )
    handed: list[Handed] = field(default_factory=list)
    inner: EvidencePkit = field(default_factory=EvidencePkit)

    def __call__(self, args: Sequence[str], **options: Any) -> subprocess.CompletedProcess[Any]:
        argv = [str(word) for word in args]
        if argv[1:3] != ["agents", "run"]:
            return self.inner(argv, **options)
        named = [argv[at + 1].partition("=") for at, word in enumerate(argv) if word == "--look"]
        files = {name: Path(path).read_bytes() for name, _, path in named}
        handed = Handed(argv, options["input"], files)
        self.handed.append(handed)
        document = self.answer(handed) if callable(self.answer) else self.answer
        return subprocess.CompletedProcess(argv, 0, json.dumps(document), "")


def finished(**changed: Any) -> dict[str, Any]:
    """A run that finished with the viewer's answer `SAID`, some of it `changed`."""
    return {**FINISHED, "output": json.dumps({**SAID, **changed})}


@pd.set_up_once
def explored(here: World) -> None:
    """A product with an exploration."""
    started(here, PRODUCT)
    ok(here, "new_exploration", PRODUCT, *WORDS, DECIDED)


@pd.set_up_once
def allowed(here: World, keep: int = 2) -> None:
    """`explored`, and the person's yes that the part may keep `keep` pictures, given with an
    installer that does nothing."""
    explored(here)
    allow(here, keep)


def allow(here: World, keep: int, *more: str) -> str:
    return ok(
        here,
        *("research_allow_pictures", EXPLORATION, "--part", PART),
        *more,
        "--keep",
        str(keep),
        DECIDED,
    )


def document(here: World, name: str, **keys: Any) -> str:
    """A document of the researcher's, holding `keys`; its path relative to the project root."""
    folder = here.root / DOCUMENTS
    folder.mkdir(parents=True, exist_ok=True)
    given = {key.replace("_", "-"): value for key, value in keys.items()}
    (folder / name).write_text(json.dumps(given), encoding="utf-8")
    return f"{DOCUMENTS}/{name}"


def look(here: World, name: str = "look.yaml", part: str = PART, **keys: Any) -> pd.Run:
    """Run the look on a document that holds `keys` for `part`."""
    return here.run("research_look", EXPLORATION, "--from", document(here, name, part=part, **keys))


def ledger(here: World) -> dict[str, Any]:
    """What the part's ledger holds."""
    return json.loads((here.root / PICTURES / "ledger.json").read_text(encoding="utf-8"))


def kept_files(here: World) -> list[str]:
    """The files of the part's pictures, by their names."""
    return sorted(path.name for path in (here.root / PICTURES).glob("pic-*"))
