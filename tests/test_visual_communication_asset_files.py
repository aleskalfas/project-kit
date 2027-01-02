"""The pictures and the drawings a piece shows from an asset folder (visual-communication DEC-101
points 2, 4 and 5), through the commands a person runs.

One piece, a page of a game (`visual_communication_games`), shows three files of the folder
`src/assets`, which the configuration names `product`: a photo its content names, and a badge and
an emblem its own component names, the emblem a drawing. The photo's and the emblem's names are
their owner's, with letters no picture of a piece may have in its name. A stand-in takes the
browser's place where the emblem's picture is made, as `test_visual_communication_drawing_outputs`
sets out."""

from __future__ import annotations

import base64
import json
import re
import shutil
import struct
import subprocess
import zlib
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load
from tests.test_visual_communication_drawing_outputs import (
    done,
    plugins,  # noqa: F401  # a fixture, for every test here
    record_of,
    run,
    stand_in,  # noqa: F401  # a fixture
)
from tests.test_visual_communication_export import drawn_pictures
from tests.test_visual_communication_page_sizes import drawings, tree
from tests.test_visual_communication_pipeline import PHONE, add_device
from tests.visual_communication_games import (
    FOLDER,
    GLOW,
    LANTERN,
    PIECE,
    component,
    games_project,
    image,
    list_games,
    top,
)
from tests.visual_communication_project import (
    CONFIG,
    TEST_PICTURES,
    bound,
    version_folder,
    write,
    yaml_text,
)

(
    render,
    produce,
    check,
    export,
    upgrade,
    before_after,
    mark_final,
    take_up,
    rebranding,
    reading,
) = load(
    "visual-communication",
    "render.py",
    "produce.py",
    "check.py",
    "export.py",
    "upgrade.py",
    "before-after.py",
    "mark-final.py",
    "take-up.py",
    "rebranding",
    "reading",
)

PHOTO = "product/screens/Photo@2x.PNG"
BADGE = "product/badge.jpg"
EMBLEM = "product/Emblem, large.svg"
OUTPUT = "piece.home.emblem"

#: Where the folder named `product` lies.
ASSETS = "src/assets"
LOCAL = ".pkit/capabilities/visual-communication/project/local"
EXPORTS = f"{LOCAL}/exports/{PIECE}"

pytestmark = pytest.mark.usefixtures("plugins", "stand_in")


def at(root: Path, name: str) -> Path:
    """Where the file the piece names `name` lies."""
    return root / ASSETS / name.partition("/")[2]


def place(root: Path, name: str, picture: str) -> None:
    """The test picture `picture` as the asset `name`."""
    target = at(root, name)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(TEST_PICTURES / picture, target)


def home(**files: Any) -> dict[str, Any]:
    """The piece's own component: the photo, the badge and the emblem, one under another."""
    shown = {"badge": BADGE, "emblem": EMBLEM, **files}
    return top(
        {
            "photo": {"image": {"content": "photo"}, "width": "=:width"},
            "badge": image(shown["badge"], width="=@space.4", y="=photo.bottom"),
            "emblem": image(shown["emblem"], width="=:width", y="=badge.bottom"),
        },
        fields={"photo": {"type": "string"}},
        size={"height": "=1 * emblem.bottom"},
    )


def says(root: Path, photo: Any) -> None:
    """The content of the piece, which names the photo `photo`."""
    write(root / FOLDER / "content.en.yaml", yaml_text(bound("content", photo=photo)))


def assets_project(tmp_path: Path, **piece: Any) -> Path:
    """The project, with no render yet."""
    root = games_project(tmp_path, **{"top": "piece/home", "exports": ["svg"], **piece})
    write(root / CONFIG, yaml_text(bound("config", location="visual", assets={"product": ASSETS})))
    write(root / FOLDER / "components" / "home.yaml", yaml_text(home()))
    says(root, PHOTO)
    place(root, PHOTO, "alpha.png")
    place(root, BADGE, "colour.jpg")
    write(at(root, EMBLEM), LANTERN)
    return root


def ready(root: Path) -> Path:
    """The piece rendered, the emblem's picture made, and rendered again."""
    for script in (render, produce, render):
        done(script, root, PIECE)
    return root


def published(tmp_path: Path, **piece: Any) -> Path:
    """The piece published and exported once, under a lock of released versions."""
    return publish(ready(assets_project(tmp_path, **piece)))


def publish(root: Path) -> Path:
    """The rendered piece, published and exported once, under a lock of released versions."""
    list_games(root, released=True)
    path = root / FOLDER / "piece.yaml"
    text = path.read_text(encoding="utf-8").replace("state: draft", "state: published")
    path.write_text(text, encoding="utf-8")
    done(export, root, PIECE)
    return root


#: What a phone's page takes of the brand: half the unit its width is counted in.
HALF = {"space": {"$type": "dimension", "1": {"$value": {"value": 2, "unit": "px"}}}}


def on_two_devices(tmp_path: Path) -> Path:
    """The piece as a web page at a desktop's size and at a phone's, half as wide, published."""
    devices = {"device": ["desktop", "phone"]}
    root = assets_project(tmp_path, brand="test-brand", modes=devices, exports=["html"])
    add_device(root, HALF)
    return publish(ready(root))


def pictures_by_size(page: Path) -> dict[str, set[str]]:
    """The pictures each size of a page file shows, as the file embeds them."""
    file = page.read_bytes()
    held = {
        f"#{symbol.get('id')}": {image.get("href") or "" for image in symbol.iter("image")}
        for symbol in tree(file).iter("symbol")
    }
    shown: dict[str, set[str]] = {}
    for size, drawing in drawings(file).items():
        uses = [held[use.get("href") or ""] for use in drawing.iter("use")]
        alone = {image.get("href") or "" for image in drawing.iter("image")}
        shown[size] = alone.union(*uses)
    return shown


def findings(root: Path) -> list[dict[str, str]]:
    """What the check says of the project, but for what it states as a fact, and that the
    foundations the tests copy are not the ones the capability ships today."""
    said = json.loads(done(check, root, "--json"))["findings"]
    return [
        each
        for each in said
        if each["severity"] != "info"
        and each["label"] not in ("copy-not-shipped", "copy-hash-differs")
    ]


def embedded(data: bytes, kind: str) -> str:
    return f"data:image/{kind};base64,{base64.b64encode(data).decode('ascii')}"


# --- shown in every output ----------------------------------------------------------------------


def test_every_output_shows_a_photo_a_badge_and_a_drawing_of_an_asset_folder(
    tmp_path: Path,
) -> None:
    root = ready(assets_project(tmp_path))
    photo, badge = at(root, PHOTO).read_bytes(), at(root, BADGE).read_bytes()
    made = (root / FOLDER / "produced" / OUTPUT / "default.png").read_bytes()
    shown = [embedded(photo, "png"), embedded(badge, "jpeg"), embedded(made, "png")]

    preview = (root / LOCAL / "preview").rglob("*.svg")
    for page in preview:
        assert all(each in page.read_text(encoding="utf-8") for each in shown)

    for formats in (["svg"], ["svg-modes"], ["html"], ["pdf"]):
        path = root / FOLDER / "piece.yaml"
        data = reading.read_yaml(path)
        write(path, yaml_text({**data, "exports": formats}))
        done(export, root, PIECE)
    files = sorted((root / EXPORTS).iterdir())
    for file in files:
        if file.suffix == ".pdf":
            assert len(drawn_pictures(file)) == 3
        else:
            text = file.read_text(encoding="utf-8")
            assert all(each in text for each in shown), file.name
    assert {file.suffix for file in files} == {".svg", ".html", ".pdf"}


def test_one_page_file_of_two_sizes_shows_each_asset_in_both_and_holds_it_once(
    tmp_path: Path,
) -> None:
    root = on_two_devices(tmp_path)
    [page] = (root / EXPORTS).glob("*.html")
    photo = embedded(at(root, PHOTO).read_bytes(), "png")
    badge = embedded(at(root, BADGE).read_bytes(), "jpeg")
    made = root / FOLDER / "produced" / OUTPUT
    emblem = {embedded(each.read_bytes(), "png") for each in made.glob("*.png")}

    shown = pictures_by_size(page)

    assert set(shown) == {"default", PHONE}
    for pictures in shown.values():
        assert {photo, badge} < pictures
        assert pictures & emblem
    text = page.read_text(encoding="utf-8")
    assert (text.count(photo), text.count(badge)) == (1, 1)


def test_a_piece_that_shows_assets_has_no_finding_and_its_record_is_read(tmp_path: Path) -> None:
    root = ready(assets_project(tmp_path))
    assert findings(root) == []
    summary = json.loads(done(check, root, "--json"))["summary"][0]
    assert "the scenes of 1 read from their findings record" in summary


def test_moving_an_asset_folder_makes_nothing_stale(tmp_path: Path) -> None:
    root = published(tmp_path)
    (root / ASSETS).rename(root / "media")
    write(root / CONFIG, yaml_text(bound("config", location="visual", assets={"product": "media"})))
    assert findings(root) == []


def test_one_file_shows_by_each_name_of_its_folder(tmp_path: Path) -> None:
    root = assets_project(tmp_path)
    folders = {"product": ASSETS, "app": ASSETS}
    write(root / CONFIG, yaml_text(bound("config", location="visual", assets=folders)))
    says(root, PHOTO.replace("product/", "app/"))
    assert findings(ready(root)) == []


# --- what a name or a file may not be -----------------------------------------------------------


@pytest.mark.parametrize(
    ("photo", "label", "said"),
    [
        ("product/gone.png", "asset-missing", "there is no `src/assets/gone.png`"),
        ("product/screens/photo@2x.PNG", "asset-missing", "exact case"),
        ("ours/photo.png", "asset-name", "names no asset folder `ours`"),
        ("product/../badge.jpg", "asset-name", "`..`"),
        ("product/screens", "asset-name", "no picture's name"),
        ("product/ship.glb", "asset-name", "no picture's name"),
        (EMBLEM, "asset-name", "a drawing's name"),
        (["product/badge.jpg"], "runs-unmarked", "holds a list, and takes text"),
        (None, "content-type", "string"),
    ],
)
def test_a_photo_the_content_names_wrongly_fails_in_the_content(
    tmp_path: Path, photo: Any, label: str, said: str
) -> None:
    root = ready(assets_project(tmp_path))
    says(root, photo)
    [found] = [each for each in findings(root) if each["severity"] == "error"]
    assert found["label"] == label
    assert said in found["message"]
    assert found["location"].startswith(f"{FOLDER}/content.en.yaml")


@pytest.mark.parametrize(
    ("picture", "label", "said"),
    [
        ("deep.png", "picture-encoding", "16 bits"),
        ("interlaced.png", "picture-encoding", "interlaced"),
        ("cmyk.jpg", "picture-extension", "JPEG by its bytes"),
        ("misnamed.png", "picture-extension", "extension says"),
    ],
)
def test_a_photo_no_output_draws_alike_fails_where_the_piece_names_it(
    tmp_path: Path, picture: str, label: str, said: str
) -> None:
    root = ready(assets_project(tmp_path))
    place(root, PHOTO, picture)
    [found] = [each for each in findings(root) if each["severity"] == "error"]
    assert found["label"] == label
    assert said in found["message"] and PHOTO in found["message"]
    assert found["location"].startswith(f"{FOLDER}/content.en.yaml")


@pytest.mark.parametrize(
    ("emblem", "label"),
    [
        ("<svg", "svg-drawing-unreadable"),
        (LANTERN.replace("</svg>", "<script>1</script></svg>"), "svg-drawing-holds"),
        (LANTERN.replace("#333", "#a30"), "svg-drawing-colour"),
    ],
)
def test_a_drawing_that_breaks_a_rule_fails_in_the_component(
    tmp_path: Path, emblem: str, label: str
) -> None:
    root = ready(assets_project(tmp_path))
    write(at(root, EMBLEM), emblem)
    [found] = [each for each in findings(root) if each["severity"] == "error"]
    assert found["label"] == label and EMBLEM in found["message"]
    assert found["location"].startswith(f"{FOLDER}/components/home.yaml")


def test_a_file_in_a_large_file_store_fails_by_its_pointer_and_by_its_attribute(
    tmp_path: Path,
) -> None:
    root = ready(assets_project(tmp_path))
    pointer = f"version https://git-lfs.github.com/spec/v1\noid sha256:{'0' * 64}\nsize 9\n"
    kept = at(root, BADGE).read_bytes()
    at(root, BADGE).write_text(pointer, encoding="utf-8")
    assert [each["label"] for each in findings(root)] == ["picture-stored"]

    at(root, BADGE).write_bytes(kept)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    write(root / ".gitattributes", "*.svg filter=lfs\n")
    done(render, root, PIECE)
    assert "picture-stored" in [each["label"] for each in findings(root)]


@pytest.mark.parametrize("file", ["product/badge.jpg", "product/emblem.svg"])
def test_a_librarys_component_names_no_asset(tmp_path: Path, file: str) -> None:
    root = assets_project(tmp_path, top="games/cover")
    write(root / FOLDER / "content.en.yaml", yaml_text(bound("content")))
    component = "components/cover.yaml"
    write(
        version_folder(root, "games", "1.0.0") / component,
        yaml_text(top({"scene": image(file, width="=:width")})),
    )
    done(render, root, PIECE)
    found = [each for each in findings(root) if each["label"] == "picture-name"]
    assert found and all(component in each["location"] for each in found)
    assert {each["severity"] for each in found} == {"error"}


def test_an_export_refuses_a_missing_asset_and_writes_nothing(tmp_path: Path) -> None:
    root = ready(assets_project(tmp_path))
    at(root, PHOTO).unlink()
    refused = run(export, root, PIECE)
    assert refused.returncode == 1
    assert "there is no `src/assets/screens/Photo@2x.PNG`" in refused.stderr
    assert not (root / EXPORTS).exists()


# --- an asset that changed ----------------------------------------------------------------------


def test_an_export_counts_each_file_it_reads_by_the_name_the_piece_gives(tmp_path: Path) -> None:
    root = published(tmp_path)
    [version] = reading.read_yaml(root / FOLDER / "exports.yaml")["versions"]
    held = {
        each["asset"]: each["sha256"]
        for each in version["fingerprint"]["inputs"]
        if "asset" in each
    }
    assert held == {
        name: reading.sha256(at(root, name).read_bytes()) for name in (PHOTO, BADGE, EMBLEM)
    }


def test_a_piece_that_names_no_asset_keeps_the_inputs_it_had(tmp_path: Path) -> None:
    root = games_project(tmp_path, exports=["svg"])
    ready(root)
    done(export, root, PIECE)
    [version] = reading.read_yaml(root / FOLDER / "exports.yaml")["versions"]
    record = reading.read_yaml(root / FOLDER / "findings.yaml")
    for kept in (version["fingerprint"], record["key"]):
        assert kept["inputs"] and not [each for each in kept["inputs"] if "asset" in each]


def test_a_published_page_stale_by_an_asset_alone_is_named_and_fails_nothing(
    tmp_path: Path,
) -> None:
    root = published(tmp_path)
    assert findings(root) == []

    place(root, BADGE, "progressive.jpg")

    [found] = findings(root)
    assert (found["label"], found["severity"]) == ("current-copy-stale-by-asset", "warning")
    assert PIECE in found["message"] and f"the asset `{BADGE}` changed" in found["message"]


def test_a_page_file_of_two_sizes_stale_by_an_asset_alone_asks_for_attention(
    tmp_path: Path,
) -> None:
    root = on_two_devices(tmp_path)
    assert findings(root) == []

    place(root, BADGE, "progressive.jpg")

    [found] = findings(root)
    assert (found["label"], found["severity"]) == ("current-copy-stale-by-asset", "warning")
    assert f"the asset `{BADGE}` changed" in found["message"]

    done(export, root, PIECE)
    assert findings(root) == []
    [page] = (root / EXPORTS).glob("*.v2.*.html")
    changed = embedded(at(root, BADGE).read_bytes(), "jpeg")
    assert all(changed in pictures for pictures in pictures_by_size(page).values())


def test_a_page_stale_by_a_drawing_names_its_picture_too_and_fails_nothing(tmp_path: Path) -> None:
    root = published(tmp_path)
    write(at(root, EMBLEM), LANTERN.replace(GLOW, "#ffffff"))
    assert {(each["label"], each["severity"]) for each in findings(root)} == {
        ("current-copy-stale-by-asset", "warning"),
        ("produced-stale", "warning"),
    }


def test_a_page_stale_by_an_asset_and_by_its_own_words_fails(tmp_path: Path) -> None:
    root = published(tmp_path)
    place(root, BADGE, "progressive.jpg")
    place(root, "product/other.png", "grey.png")
    says(root, "product/other.png")
    found = findings(root)
    assert ("current-copy-stale", "error") in {(e["label"], e["severity"]) for e in found}


def test_a_published_page_whose_asset_is_gone_fails(tmp_path: Path) -> None:
    root = published(tmp_path)
    at(root, BADGE).unlink()
    found = {(each["label"], each["severity"]) for each in findings(root)}
    assert found == {("asset-missing", "error"), ("current-copy-stale-by-asset", "warning")}


def test_an_asset_that_appears_ends_the_finding_a_render_kept(tmp_path: Path) -> None:
    root = assets_project(tmp_path)
    at(root, BADGE).unlink()
    ready(root)
    assert "asset-missing" in {each["label"] for each in findings(root)}
    place(root, BADGE, "colour.jpg")
    assert "asset-missing" not in {each["label"] for each in findings(root)}


def png(width: int, height: int) -> bytes:
    """A grey PNG of the size given."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        check = zlib.crc32(kind + data)
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", check)

    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    rows = zlib.compress((b"\0" + b"\x80" * width) * height)
    return (
        b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", rows) + chunk(b"IEND", b"")
    )


def test_a_photo_of_other_proportions_that_pushes_a_text_out_of_its_box_fails(
    tmp_path: Path,
) -> None:
    """A caption as wide as the photo is tall: a flat photo leaves it no room."""
    root = assets_project(tmp_path)
    shown = home()
    shown["parts"]["caption"] = {
        "text": {"content": "caption", "style": "type.body", "fill": "text-primary"},
        "width": "=photo.height",
        "y": "=emblem.bottom",
    }
    shown["fields"]["properties"]["caption"] = {"type": "string"}
    write(root / FOLDER / "components" / "home.yaml", yaml_text(shown))
    content = bound("content", photo=PHOTO, caption="Harbour")
    write(root / FOLDER / "content.en.yaml", yaml_text(content))
    at(root, PHOTO).write_bytes(png(100, 100))
    ready(root)
    assert findings(root) == []

    at(root, PHOTO).write_bytes(png(100, 2))

    assert ("text-overflow", "error") in {
        (each["label"], each["severity"]) for each in findings(root)
    }


def test_a_published_page_whose_asset_no_output_draws_any_more_fails(tmp_path: Path) -> None:
    root = published(tmp_path)
    place(root, BADGE, "cmyk.jpg")
    assert ("picture-encoding", "error") in {
        (each["label"], each["severity"]) for each in findings(root)
    }


# --- a lock's move, a look and a copy -----------------------------------------------------------


def newer(root: Path) -> None:
    """The games library at 1.1.0 too, released, with a component more."""
    first = version_folder(root, "games", "1.0.0")
    second = first.parent / "1.1.0"
    shutil.copytree(first, second, ignore=shutil.ignore_patterns("__pycache__"))
    library = second / "library.yaml"
    text = library.read_text(encoding="utf-8").replace("version: 1.0.0", "version: 1.1.0")
    library.write_text(text, encoding="utf-8")
    write(second / "components" / "more.yaml", yaml_text(component({})))
    list_games(root, released=True)


def with_games(tmp_path: Path) -> Path:
    """The published piece, whose lock names the games library, since its brand does, with a newer
    version of that library."""
    root = published(tmp_path)
    newer(root)
    return root


def test_a_lock_moves_on_a_piece_that_shows_assets(tmp_path: Path) -> None:
    root = with_games(tmp_path)
    done(upgrade, root, PIECE, "games@1.1.0")
    assert reading.read_yaml(root / FOLDER / "piece.yaml")["lock"]["games"] == "1.1.0"
    assert findings(root) == []


def test_a_changed_asset_stops_a_locks_move_until_it_is_named(tmp_path: Path) -> None:
    root = with_games(tmp_path)
    place(root, BADGE, "progressive.jpg")
    refused = run(upgrade, root, PIECE, "games@1.1.0")
    assert refused.returncode == 1
    assert f"the asset `{BADGE}` changed" in refused.stderr
    assert f"--edited asset:{BADGE}" in refused.stderr

    done(upgrade, root, PIECE, "games@1.1.0", "--edited", f"asset:{BADGE}")
    assert findings(root) == []


def words_a_shell_reads(refusal: str) -> list[str]:
    """What follows `pkit visual upgrade` in the line a refusal prints, read by a shell."""
    printed = re.search("`(pkit visual upgrade .*)`", refusal)
    assert printed is not None, refusal
    read = subprocess.run(
        ["sh", "-c", f"pkit() {{ printf '%s\\0' \"$@\"; }}\n{printed[1]}"],
        capture_output=True,
        text=True,
        check=True,
    )
    words = read.stdout.split("\0")[:-1]
    assert words[:2] == ["visual", "upgrade"]
    return words[2:]


def test_the_line_a_stopped_move_prints_runs_for_a_drawing_whose_name_holds_a_space(
    tmp_path: Path,
) -> None:
    root = with_games(tmp_path)
    write(at(root, EMBLEM), LANTERN.replace(GLOW, "#aa3311"))
    done(produce, root, PIECE)
    refused = run(upgrade, root, PIECE, "games@1.1.0")
    assert refused.returncode == 1

    words = words_a_shell_reads(refused.stderr)
    assert f"asset:{EMBLEM}" in words
    done(upgrade, root, *words)
    assert reading.read_yaml(root / FOLDER / "piece.yaml")["lock"]["games"] == "1.1.0"


def test_the_line_a_stopped_move_prints_runs_for_a_picture_whose_name_holds_a_bracket(
    tmp_path: Path,
) -> None:
    name = "product/Tom's logo (1).jpg"
    root = with_games(tmp_path)
    place(root, name, "colour.jpg")
    write(root / FOLDER / "components" / "home.yaml", yaml_text(home(badge=name)))
    for script in (render, export):
        done(script, root, PIECE)
    place(root, name, "progressive.jpg")
    refused = run(upgrade, root, PIECE, "games@1.1.0")
    assert refused.returncode == 1

    words = words_a_shell_reads(refused.stderr)
    assert words == [PIECE, "games@1.1.0", "--edited", f"asset:{name}"]
    done(upgrade, root, *words)
    assert findings(root) == []


def test_a_look_draws_the_assets_on_both_sides(tmp_path: Path) -> None:
    root = with_games(tmp_path)
    said = done(before_after, root, "--ahead", PIECE, "games@1.1.0")
    assert "stale" not in said
    for side in ("before", "after"):
        pages = sorted((root / LOCAL / "before-after" / PIECE / side).glob("*.svg"))
        assert pages
        for page in pages:
            text = page.read_text(encoding="utf-8")
            for name, kind in ((PHOTO, "png"), (BADGE, "jpeg")):
                assert embedded(at(root, name).read_bytes(), kind) in text


def test_a_final_piece_keeps_its_version_and_a_copy_of_it_names_the_changed_asset(
    tmp_path: Path,
) -> None:
    root = published(tmp_path)
    place(root, BADGE, "progressive.jpg")
    marked = done(mark_final, root, PIECE, "1")
    assert f"the asset `{BADGE}` changed" in marked
    at(root, PHOTO).unlink()
    assert [each for each in findings(root) if each["severity"] == "error"] == []

    place(root, PHOTO, "alpha.png")
    taken = done(take_up, root, PIECE, "summer")
    assert f"changed since version 1: the asset `{BADGE}` changed" in taken


def test_a_move_onto_another_brand_names_the_assets_shown(tmp_path: Path) -> None:
    root = ready(assets_project(tmp_path))
    path = root / FOLDER / "piece.yaml"
    text = path.read_text(encoding="utf-8").replace("brand: harbour", "brand: test-brand")
    path.write_text(text, encoding="utf-8")
    said = done(render, root, PIECE)
    for name in (PHOTO, BADGE):
        assert f"the picture file `{name}` of an asset folder, which stays as it was" in said


def test_the_picture_of_an_assets_drawing_is_kept_by_the_part_that_shows_it(tmp_path: Path) -> None:
    root = ready(assets_project(tmp_path))
    inputs = record_of(root, OUTPUT)["fingerprint"]["inputs"]
    assert {"drawing": OUTPUT, "sha256": reading.sha256(LANTERN.encode())} in inputs
