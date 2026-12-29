"""The program that moves product-development's shared code into its folders (ADR-129 point 7), as a
branch still open at the move runs it on itself. On a small capability as it lay before, it lays
each module and file in its folder, and changes only the lines that name one. On the capability as
it is, it finds nothing to do. This file goes with the program and its list."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import pytest
from ruamel.yaml import YAML
from scripts import product_development_move as pdm

from tests.in_process import REPO, load
from tests.product_development_library import LIB

pytestmark = pytest.mark.process("the move has ruff lay the imports of the commands out")

FOLDERS = pdm.read(pdm.LIST)

#: Where a small capability's modules and files go.
SMALL = {
    "folders": {
        "common": {"holds": "What all share.", "modules": ["words"]},
        "sketches": {
            "holds": "Sketches.",
            "modules": ["sketches"],
            "files": ["sketching/limits.yaml"],
        },
        "pages": {"holds": "Each page.", "modules": []},
        "pages/base": {
            "holds": "What every page stands on.",
            "modules": ["page_base"],
            "files": ["pages/base.css"],
        },
        "pages/blocks": {
            "holds": "The parts pages share.",
            "modules": [],
            "files": ["pages/blocks/frame.css"],
        },
    },
    "stay": ["backbone"],
    "name-files": ["docs/names.md"],
}

#: The small capability before the move, by each file's place in the capability.
BEFORE = {
    "scripts/_lib/__init__.py": '"""What the commands share."""\n\nHELD = 1\n',
    "scripts/_lib/backbone.py": "",
    "scripts/_lib/words.py": 'SAID = "a sketch"\n',
    "scripts/_lib/sketches.py": (
        "from pathlib import Path\n\nfrom _lib import backbone, words\n\n"
        'LIMITS = Path(__file__).resolve().parents[2] / "sketching" / "limits.yaml"\n'
        "SAID = (backbone.__name__, words.SAID, LIMITS.read_text())\n"
    ),
    "scripts/_lib/page_base.py": (
        "from pathlib import Path\n\n"
        'STYLE = Path(__file__).resolve().parents[2] / "pages" / "base.css"\n'
        'BLOCKS = Path(__file__).resolve().parents[2] / "pages" / "blocks"\n'
        "LOOKS = STYLE.read_text() + ''.join(each.read_text() for each in BLOCKS.glob('*.css'))\n"
    ),
    "scripts/draw.py": (
        "from _lib import page_base, sketches\nfrom _lib.words import SAID\n\n"
        "DRAWN = (sketches.SAID, page_base.LOOKS, SAID)\n"
    ),
    "sketching/limits.yaml": "least: 9\n",
    "pages/base.css": "p{color:#000}\n",
    "pages/blocks/frame.css": ".frame{color:#000}\n",
    "pictures/redraw.py": "",
}

NAMES = f"The limits: `sketching/limits.yaml`, and the words: `{pdm.LIB}/words.py`.\n"


@pytest.fixture
def small(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository that holds the small capability, and its list in place of the real one."""
    listed = tmp_path / "list.yaml"
    with listed.open("w", encoding="utf-8") as out:
        YAML().dump(SMALL, out)
    monkeypatch.setattr(pdm, "LIST", listed)
    root = tmp_path / "repo"
    for rel, text in BEFORE.items():
        lay(root, rel, text)
    (root / "docs").mkdir()
    (root / "docs/names.md").write_text(NAMES, encoding="utf-8")
    return root


def lay(root: Path, rel: str, text: str) -> None:
    path = root / pdm.CAPABILITY / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def files_of(root: Path) -> dict[str, str]:
    """Every file under `root` but what Python keeps, with its digest."""
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in root.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    }


def test_each_module_and_file_goes_to_its_folder_and_the_code_does_as_before(small: Path) -> None:
    scripts = small / pdm.CAPABILITY / "scripts"
    (before,) = load(scripts, "draw.py")

    assert pdm.main(["--root", str(small)]) == 0

    assert files_of(small / pdm.CAPABILITY).keys() == {
        "scripts/draw.py",
        "scripts/_lib/__init__.py",
        "scripts/_lib/backbone.py",
        "scripts/_lib/common/__init__.py",
        "scripts/_lib/common/words.py",
        "scripts/_lib/sketches/__init__.py",
        "scripts/_lib/sketches/limits.yaml",
        "scripts/_lib/sketches/sketches.py",
        "scripts/_lib/pages/__init__.py",
        "scripts/_lib/pages/base/__init__.py",
        "scripts/_lib/pages/base/base.css",
        "scripts/_lib/pages/base/page_base.py",
        "scripts/_lib/pages/blocks/__init__.py",
        "scripts/_lib/pages/blocks/frame.css",
        "pictures/redraw.py",
    }
    folders = {path.name for path in (small / pdm.CAPABILITY).iterdir() if path.is_dir()}
    assert folders == {"scripts", "pictures"}
    (after,) = load(scripts, "draw.py")
    assert after.DRAWN == before.DRAWN


def test_a_document_names_each_file_by_its_new_place(small: Path) -> None:
    assert pdm.main(["--root", str(small)]) == 0
    said = (small / "docs/names.md").read_text(encoding="utf-8")
    assert "`scripts/_lib/sketches/limits.yaml`" in said
    assert f"`{pdm.LIB}/common/words.py`" in said


def test_a_module_that_comes_after_the_move_is_moved_too(small: Path) -> None:
    """As on a branch that took in the move first, and holds a module of its own."""
    assert pdm.main(["--root", str(small)]) == 0
    was = files_of(small)
    listed = YAML(typ="safe").load(pdm.LIST.read_text(encoding="utf-8"))
    listed["folders"]["sketches"]["modules"].append("sketch_new")
    with pdm.LIST.open("w", encoding="utf-8") as out:
        YAML().dump(listed, out)
    lay(small, "scripts/_lib/sketch_new.py", "from _lib import words\n\nSAID = words.SAID\n")

    assert pdm.main(["--root", str(small)]) == 0

    new = f"{pdm.LIB}/sketches/sketch_new.py"
    now = files_of(small)
    assert now.pop(new) and now == was
    assert "from _lib.common import words\n" in (small / new).read_text(encoding="utf-8")


@pytest.mark.parametrize("new", ["scripts/_lib/new_part.py", "pages/new_part.css"])
def test_what_is_on_no_list_is_refused_and_nothing_changes(
    small: Path, capsys: pytest.CaptureFixture[str], new: str
) -> None:
    lay(small, new, "")
    before = files_of(small)
    assert pdm.main(["--root", str(small)]) == 1
    assert new in capsys.readouterr().err
    assert files_of(small) == before


def test_on_the_capability_as_it_is_the_program_finds_nothing_to_do(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """So each module and each file on the list lies in the folder the list gives it."""
    shutil.copytree(
        LIB.parents[1],
        tmp_path / pdm.CAPABILITY,
        ignore=shutil.ignore_patterns("__pycache__", "project"),
    )
    for rel in FOLDERS.documents:
        if not (tmp_path / rel).is_file():
            (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / rel, tmp_path / rel)
    before = files_of(tmp_path)

    assert pdm.main(["--root", str(tmp_path)]) == 0

    assert "Nothing to move" in capsys.readouterr().out
    assert files_of(tmp_path) == before
