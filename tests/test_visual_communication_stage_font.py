"""`pkit visual stage-font <brand>` and the release's refusal of a font not committed
(visual-communication DEC-088 points 1 to 5). Run in this process (`tests/in_process.py`).

- **The Google Fonts repository,** read through GitHub's API, which the tests fake at its
  seam, `google_fonts.get`, so no test reaches the network: every request still goes through
  the code that pins the default branch's head, lists the family's folder at it and checks each
  blob's hash. A family is staged where the folder it is filed in, its metadata file and each
  face's name table name one licence, with its licence file, and an Apache family's notice. Each
  disagreement, a variable face and a face the folder lacks refuse the run, writing nothing.
- **A font the project already commits,** copied with its licence from the neutral brand's copy
  in the location, in a repository the tests build. A font not committed as it lies, a licence
  not beside it, and a font of a version not yet released refuse the run.
- **Where it writes:** `fonts/<family>/` of the newest version of a brand of the project's own,
  never a released version, a brand the capability ships, or a version a final piece's lock
  names; a file of other bytes there refuses the run, one of the same bytes is left.
- **The release** refuses a version of the project's own library that holds a font file no
  commit holds, naming each, and releases it once the font is committed.

The fonts are built by the tests, each a glyph or two with the name table a licence asks.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import shutil
import subprocess
from collections.abc import Mapping
from pathlib import Path

import pytest
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

from tests.in_process import load, run_main
from tests.test_visual_communication_start import located, released, started
from tests.visual_communication_project import write, write_piece

script, release, google_fonts = load(
    "visual-communication", "stage-font.py", "release.py", "google_fonts"
)

#: The head of the Google Fonts repository's default branch, as the fake API gives it.
HEAD = "0123456789abcdef0123456789abcdef01234567"

BRAND = "acme/brand"
VERSION = "visual/libraries/acme/brand/1.0.0"

#: What each licence's fonts say of themselves: a licence description and a licence address.
SAYS = {
    "ofl": (
        "This Font Software is licensed under the SIL Open Font License, Version 1.1.",
        "https://openfontlicense.org",
    ),
    "apache": (
        "Licensed under the Apache License, Version 2.0",
        "http://www.apache.org/licenses/LICENSE-2.0",
    ),
    "ufl": ("Licensed under the Ubuntu Font Licence 1.0.", "http://font.ubuntu.com/ufl/"),
}

#: The metadata word and the licence file of each licence folder.
METADATA = {
    "ofl": ("OFL", "OFL.txt"),
    "apache": ("APACHE2", "LICENSE.txt"),
    "ufl": ("UFL", "UFL.txt"),
}


def font(says: tuple[str, str] | None = SAYS["ofl"], *, variable: bool = False) -> bytes:
    """A TrueType font of one glyph, whose name table gives `says`, its licence description
    and address, where given; variable where `variable` asks, with a weight axis."""
    builder = FontBuilder(1000, isTTF=True)
    builder.setupGlyphOrder([".notdef", "A"])
    builder.setupCharacterMap({0x41: "A"})
    pen = TTGlyphPen(None)
    pen.moveTo((0, 0))
    pen.lineTo((0, 700))
    pen.lineTo((500, 0))
    pen.closePath()
    glyph = pen.glyph()
    builder.setupGlyf({".notdef": glyph, "A": glyph})
    builder.setupHorizontalMetrics({".notdef": (500, 0), "A": (500, 0)})
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    names: dict[str, str] = {"familyName": "Test Sans", "styleName": "Regular"}
    if says is not None:
        names["licenseDescription"], names["licenseInfoURL"] = says
    builder.setupNameTable(names)
    builder.setupOS2()
    builder.setupPost()
    if variable:
        builder.setupFvar([("wght", 100, 400, 900, "Weight")], [])
    out = io.BytesIO()
    builder.save(out)
    return out.getvalue()


def metadata(word: str) -> bytes:
    return f'name: "Test Sans"\nlicense: "{word}"\ncategory: "SANS_SERIF"\n'.encode()


def family(folder: str, **files: bytes) -> dict[str, bytes]:
    """A family of `folder`'s licence: its metadata file, its licence file and one static
    face, `TestSans-Regular.ttf`, each replaced or joined by `files`, by name; a name given
    `b""` is left out."""
    word, licence = METADATA[folder]
    held = {
        "METADATA.pb": metadata(word),
        licence: f"The licence of {folder}.\n".encode(),
        "TestSans-Regular.ttf": font(SAYS[folder]),
    }
    held.update(files)
    return {name: data for name, data in held.items() if data}


def blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


class FakeGitHub:
    """GitHub's API for the Google Fonts repository, at its seam: `families` maps a family's
    folder, such as `ofl/testsans`, to its files at the default branch's head, `main`. It
    keeps each path it was asked."""

    def __init__(self, families: Mapping[str, Mapping[str, bytes]]) -> None:
        self.families = families
        self.asked: list[str] = []
        self.blobs = {
            blob_sha(data): data for files in families.values() for data in files.values()
        }

    def get(self, path: str) -> bytes:
        self.asked.append(path)
        repository = "/repos/google/fonts"
        if path == repository:
            return json.dumps({"default_branch": "main"}).encode()
        if path == f"{repository}/branches/main":
            return json.dumps({"commit": {"sha": HEAD}}).encode()
        if path.startswith(f"{repository}/git/blobs/"):
            data = self.blobs[path.rpartition("/")[2]]
            return json.dumps(
                {"content": base64.b64encode(data).decode(), "encoding": "base64"}
            ).encode()
        prefix = f"{repository}/contents/"
        folder, _, ref = path.removeprefix(prefix).partition("?ref=")
        if path.startswith(prefix) and ref == HEAD and folder in self.families:
            return json.dumps(
                [
                    {
                        "type": "file",
                        "name": name,
                        "path": f"{folder}/{name}",
                        "sha": blob_sha(data),
                    }
                    for name, data in self.families[folder].items()
                ]
            ).encode()
        raise google_fonts.Unreachable(f"GitHub's API answered 404 to {path}: Not Found", 404)


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> FakeGitHub:
    """The fake API, holding an OFL family `ofl/testsans`; a test adds families to it."""
    fake = FakeGitHub({"ofl/testsans": family("ofl")})
    monkeypatch.setattr(google_fonts, "get", fake.get)
    return fake


def brand_project(tmp_path: Path) -> Path:
    """A project whose location holds the foundations, the neutral brand and its own brand
    `acme/brand`, not released."""
    root = located(tmp_path)
    started(root, BRAND)
    return root


def stage(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return run_main(script, BRAND, *args, cwd=root)


def files_under(folder: Path) -> dict[str, bytes]:
    return {
        path.relative_to(folder).as_posix(): path.read_bytes()
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }


def git(root: Path, *args: str) -> str:
    done = subprocess.run(
        [
            "git",
            "-c",
            "commit.gpgsign=false",
            "-c",
            "user.name=Tests",
            "-c",
            "user.email=tests@example.com",
            *args,
        ],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return done.stdout


def committed(root: Path) -> Path:
    """`root` made a repository, everything in it committed."""
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "--no-verify", "-m", "the project")
    return root


# --- the Google Fonts repository ----------------------------------------------------------------


def test_a_google_family_is_staged_unchanged_with_its_licence_and_its_provenance(
    tmp_path: Path, github: FakeGitHub
) -> None:
    root = brand_project(tmp_path)
    source = github.families["ofl/testsans"]

    done = stage(root, "--google", "ofl/testsans", "--face", "TestSans-Regular.ttf")

    assert done.returncode == 0, done.stderr
    staged = files_under(root / VERSION / "fonts")
    assert staged == {
        "testsans/TestSans-Regular.ttf": source["TestSans-Regular.ttf"],
        "testsans/OFL.txt": source["OFL.txt"],
    }
    face = f"{VERSION}/fonts/testsans/TestSans-Regular.ttf"
    lines = done.stdout.splitlines()
    assert lines[:4] == [
        f"staged: {face}",
        f"  sha256: {hashlib.sha256(source['TestSans-Regular.ttf']).hexdigest()}",
        "  licence: SIL Open Font License 1.1",
        f"  from: https://github.com/google/fonts/blob/{HEAD}/ofl/testsans/TestSans-Regular.ttf",
    ]
    assert lines[4] == f"staged: {VERSION}/fonts/testsans/OFL.txt"
    assert lines[-1].startswith("Not committed: the person commits or declines each file above")
    listed = [path for path in github.asked if "/contents/" in path]
    assert listed == [f"/repos/google/fonts/contents/ofl/testsans?ref={HEAD}"]


def test_an_apache_family_brings_its_notice(tmp_path: Path, github: FakeGitHub) -> None:
    root = brand_project(tmp_path)
    github.families = {"apache/testsans": family("apache", NOTICE=b"A notice.\n")}
    github.blobs.update({blob_sha(d): d for d in github.families["apache/testsans"].values()})

    done = stage(root, "--google", "apache/testsans", "--face", "TestSans-Regular.ttf")

    assert done.returncode == 0, done.stderr
    assert sorted(files_under(root / VERSION / "fonts")) == [
        "testsans/LICENSE.txt",
        "testsans/NOTICE",
        "testsans/TestSans-Regular.ttf",
    ]
    assert "  licence: Apache License 2.0" in done.stdout.splitlines()


REFUSED = {
    "a-folder-of-no-open-licence": (
        "other/testsans",
        {},
        "names no family of the Google Fonts repository by its folder",
    ),
    "metadata-disagrees-with-the-folder": (
        "ofl/testsans",
        {"METADATA.pb": metadata("APACHE2")},
        "the metadata file of `ofl/testsans` gives `APACHE2`, but the repository files it under "
        "`ofl/`",
    ),
    "the-font-names-another-licence": (
        "ofl/testsans",
        {"TestSans-Regular.ttf": font(SAYS["apache"])},
        "says of itself that it is under the Apache License 2.0, but the repository files it "
        "under the SIL Open Font License 1.1",
    ),
    "an-address-known-for-no-licence": (
        "ofl/testsans",
        {"TestSans-Regular.ttf": font((SAYS["ofl"][0], "https://example.com/licence"))},
        "its licence address, `https://example.com/licence`, is none known",
    ),
    "a-font-that-names-no-licence": (
        "ofl/testsans",
        {"TestSans-Regular.ttf": font(None)},
        "its name table gives no licence description and licence address",
    ),
    "a-variable-face": (
        "ofl/testsans",
        {"TestSans-Regular.ttf": font(variable=True)},
        "is a variable font",
    ),
    "no-licence-file": ("ofl/testsans", {"OFL.txt": b""}, "holds no `OFL.txt`"),
    "a-family-the-repository-lacks": ("ofl/nosuch", {}, "holds no family `ofl/nosuch`"),
    "a-face-the-folder-lacks": (
        "ofl/testsans",
        {"TestSans-Regular.ttf": b"", "TestSans-Bold.ttf": font()},
        "holds no face `TestSans-Regular.ttf`: it holds `TestSans-Bold.ttf`",
    ),
}


@pytest.mark.parametrize(("named", "files", "said"), list(REFUSED.values()), ids=list(REFUSED))
def test_a_family_whose_licence_a_machine_cannot_confirm_is_refused_and_nothing_written(
    tmp_path: Path, github: FakeGitHub, named: str, files: dict[str, bytes], said: str
) -> None:
    root = brand_project(tmp_path)
    github.families = {"ofl/testsans": family("ofl", **files)}
    github.blobs.update({blob_sha(d): d for d in github.families["ofl/testsans"].values()})
    before = files_under(root / "visual")

    done = stage(root, "--google", named, "--face", "TestSans-Regular.ttf")

    assert done.returncode == 1
    assert said in done.stderr
    assert files_under(root / "visual") == before


def test_with_no_face_named_the_family_held_only_as_variable_fonts_is_said(
    tmp_path: Path, github: FakeGitHub
) -> None:
    root = brand_project(tmp_path)
    github.families = {
        "ofl/testsans": family("ofl", **{"TestSans-Regular.ttf": b"", "TestSans[wght].ttf": font()})
    }

    done = stage(root, "--google", "ofl/testsans")

    assert done.returncode == 1
    assert "name each face of `ofl/testsans` to stage, by its file, with `--face`" in done.stderr
    assert "only variable fonts, `TestSans[wght].ttf`" in done.stderr


def test_a_blob_that_does_not_match_its_hash_is_refused(tmp_path: Path, github: FakeGitHub) -> None:
    root = brand_project(tmp_path)
    face = github.families["ofl/testsans"]["TestSans-Regular.ttf"]
    github.blobs[blob_sha(face)] = face + b"\0"

    done = stage(root, "--google", "ofl/testsans", "--face", "TestSans-Regular.ttf")

    assert done.returncode == 1
    assert "do not match its hash" in done.stderr
    assert not (root / VERSION / "fonts").exists()


def test_the_listing_is_read_at_the_default_branch_head_never_another_commit(
    tmp_path: Path, github: FakeGitHub
) -> None:
    """The fake lists a family only at the head: a run that read it at another commit would
    find none."""
    root = brand_project(tmp_path)

    done = stage(root, "--google", "ofl/testsans", "--face", "TestSans-Regular.ttf")

    assert done.returncode == 0, done.stderr
    assert all("?ref=" not in path or path.endswith(f"?ref={HEAD}") for path in github.asked)
    assert github.asked[:2] == ["/repos/google/fonts", "/repos/google/fonts/branches/main"]


# --- where it writes ----------------------------------------------------------------------------


def test_a_file_of_other_bytes_refuses_and_one_of_the_same_bytes_is_left(
    tmp_path: Path, github: FakeGitHub
) -> None:
    root = brand_project(tmp_path)
    args = ("--google", "ofl/testsans", "--face", "TestSans-Regular.ttf")
    assert stage(root, *args).returncode == 0

    again = stage(root, *args)

    assert again.returncode == 0, again.stderr
    assert again.stdout.startswith(
        f"already staged, unchanged: {VERSION}/fonts/testsans/TestSans-Regular.ttf"
    )
    licence = root / VERSION / "fonts" / "testsans" / "OFL.txt"
    licence.write_bytes(b"Another licence.\n")

    other = stage(root, *args)

    assert other.returncode == 1
    assert f"{VERSION}/fonts/testsans/OFL.txt holds a file of other bytes" in other.stderr
    assert licence.read_bytes() == b"Another licence.\n"


def test_a_released_version_is_never_written(tmp_path: Path, github: FakeGitHub) -> None:
    root = brand_project(tmp_path)
    released(root, "acme-brand", BRAND)
    before = files_under(root / "visual")

    done = stage(root, "--google", "ofl/testsans", "--face", "TestSans-Regular.ttf")

    assert done.returncode == 1
    assert "is released, and a released version never changes" in done.stderr
    assert files_under(root / "visual") == before


def test_a_brand_the_capability_ships_is_never_written(tmp_path: Path, github: FakeGitHub) -> None:
    root = brand_project(tmp_path)

    done = run_main(
        script,
        "standard/brand",
        "--google",
        "ofl/testsans",
        "--face",
        "TestSans-Regular.ttf",
        cwd=root,
    )

    assert done.returncode == 1
    assert "is a library the capability ships, whose fonts reach every project" in done.stderr
    assert not list((root / "visual" / "libraries" / "standard").rglob("testsans"))


def test_a_version_a_final_pieces_lock_names_is_never_written(
    tmp_path: Path, github: FakeGitHub
) -> None:
    root = brand_project(tmp_path)
    write_piece(
        root,
        "poster",
        brand="acme-brand",
        state="final",
        lock={"foundations": "1.0.0", "neutral": "1.0.0", "acme-brand": "1.0.0"},
    )

    done = stage(root, "--google", "ofl/testsans", "--face", "TestSans-Regular.ttf")

    assert done.returncode == 1
    assert "may have gone out" in done.stderr
    assert "the lock of `poster`, a final piece, names it" in done.stderr
    assert not (root / VERSION / "fonts").exists()


# --- a font the project already commits ---------------------------------------------------------

NEUTRAL = "visual/libraries/standard/brand/1.0.0/fonts"


def test_a_committed_font_is_copied_with_its_licence(tmp_path: Path) -> None:
    root = committed(brand_project(tmp_path))
    font_file = f"{NEUTRAL}/SourceSansPro-Regular.otf"
    licence = f"{NEUTRAL}/LICENSE-Source-Sans-Pro.txt"

    done = stage(root, "--copy", font_file, "--licence", licence)

    assert done.returncode == 0, done.stderr
    assert files_under(root / VERSION / "fonts") == {
        "SourceSansPro-Regular/SourceSansPro-Regular.otf": (root / font_file).read_bytes(),
        "SourceSansPro-Regular/LICENSE-Source-Sans-Pro.txt": (root / licence).read_bytes(),
    }
    assert f"  from: {font_file}" in done.stdout.splitlines()
    assert git(root, "status", "--porcelain", "--", VERSION).startswith("??")


def test_a_font_not_committed_as_it_lies_is_not_copied(tmp_path: Path) -> None:
    root = committed(brand_project(tmp_path))
    licence = root / NEUTRAL / "LICENSE-Source-Sans-Pro.txt"
    licence.write_text(licence.read_text(encoding="utf-8") + "Changed.\n", encoding="utf-8")

    done = stage(
        root,
        "--copy",
        f"{NEUTRAL}/SourceSansPro-Regular.otf",
        "--licence",
        f"{NEUTRAL}/LICENSE-Source-Sans-Pro.txt",
    )

    assert done.returncode == 1
    assert "is not committed as it lies" in done.stderr
    assert not (root / VERSION / "fonts").exists()


def test_a_licence_not_beside_its_font_and_a_version_not_released_are_refused(
    tmp_path: Path,
) -> None:
    root = brand_project(tmp_path)
    own = root / VERSION / "fonts" / "SourceSansPro-Regular.otf"
    own.parent.mkdir(parents=True)
    shutil.copyfile(root / NEUTRAL / "SourceSansPro-Regular.otf", own)
    write(root / VERSION / "fonts" / "OFL.txt", "A licence.\n")
    committed(root)

    apart = stage(
        root,
        "--copy",
        f"{NEUTRAL}/SourceSansPro-Regular.otf",
        "--licence",
        f"{VERSION}/fonts/OFL.txt",
    )
    unreleased = stage(
        root,
        "--copy",
        f"{VERSION}/fonts/SourceSansPro-Regular.otf",
        "--licence",
        f"{VERSION}/fonts/OFL.txt",
    )

    assert apart.returncode == 1
    assert "does not lie in the folder of" in apart.stderr
    assert unreleased.returncode == 1
    assert "a version not yet released, whose fonts no one has judged yet" in unreleased.stderr


# --- the release --------------------------------------------------------------------------------


def staged_brand(tmp_path: Path, github: FakeGitHub) -> Path:
    """The project, a repository with everything but a staged font committed."""
    root = committed(brand_project(tmp_path))
    done = stage(root, "--google", "ofl/testsans", "--face", "TestSans-Regular.ttf")
    assert done.returncode == 0, done.stderr
    return root


def test_the_release_refuses_a_version_that_holds_a_font_not_committed(
    tmp_path: Path, github: FakeGitHub
) -> None:
    root = staged_brand(tmp_path, github)
    listed = (root / "visual" / "libraries" / "libraries.yaml").read_bytes()

    done = run_main(release, "acme-brand", cwd=root)

    assert done.returncode == 1
    assert done.stderr.splitlines() == [
        "error: `acme-brand@1.0.0` (at `acme/brand`) is not released: it holds 1 font file not "
        "committed, and a released version never changes. The person commits or declines each, "
        "judging its licence, before the release:",
        f"  {VERSION}/fonts/testsans/TestSans-Regular.ttf",
    ]
    assert (root / "visual" / "libraries" / "libraries.yaml").read_bytes() == listed


def test_the_release_takes_the_version_once_the_person_commits_the_font(
    tmp_path: Path, github: FakeGitHub
) -> None:
    root = staged_brand(tmp_path, github)
    git(root, "add", "--", f"{VERSION}/fonts")
    git(root, "commit", "-q", "--no-verify", "-m", "the person commits the font")

    done = run_main(release, "acme-brand", cwd=root)

    assert done.returncode == 0, done.stderr
    assert "listed `acme-brand@1.0.0` (at `acme/brand`) released" in done.stdout


def test_a_font_only_added_to_the_index_is_not_committed(
    tmp_path: Path, github: FakeGitHub
) -> None:
    root = staged_brand(tmp_path, github)
    git(root, "add", "--", f"{VERSION}/fonts")

    done = run_main(release, "acme-brand", cwd=root)

    assert done.returncode == 1
    assert f"  {VERSION}/fonts/testsans/TestSans-Regular.ttf" in done.stderr.splitlines()


def test_outside_a_repository_no_font_is_committed_so_the_release_refuses(
    tmp_path: Path, github: FakeGitHub
) -> None:
    root = brand_project(tmp_path)
    assert stage(root, "--google", "ofl/testsans", "--face", "TestSans-Regular.ttf").returncode == 0

    done = run_main(release, "acme-brand", cwd=root)

    assert done.returncode == 1
    assert f"  {VERSION}/fonts/testsans/TestSans-Regular.ttf" in done.stderr.splitlines()
