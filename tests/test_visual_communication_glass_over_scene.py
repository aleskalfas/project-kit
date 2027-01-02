"""A box of glass over a 3D scene's picture (visual-communication DEC-099 point 4, DEC-100 point 3),
where the two meet: the starter's button, filled with glass, over the picture the page opens on.

- **The project** is the one `visual_communication_made_scenes` makes, its component showing the
  button over the 3D scene, in a brand that gives a glass.
- **The picture** is a stand-in's: stripes, drawn by Chrome, where a test looks at pixels, so what
  lies behind the glass is known, and no graphics card is needed.
- **The glass blurs the picture,** which only a browser shows. So one test looks at the exported
  page in a real Chrome, in a window wider than the page. The PDF's plain colour is read from its
  file.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import run_main
from tests.test_visual_communication_export import read_pdf
from tests.test_visual_communication_glass import (
    GLASS,
    TINT,
    VIOLET,
    edited,
    given,
    pane,
    px,
    token,
)
from tests.test_visual_communication_made_scenes import (
    StandIn,
    check,
    chromium,
    done,
    export,
    exported,
    html,
    made_scene,
    pdf,
    ready,
    standing_in,
    svg,
)
from tests.test_visual_communication_viewing_browser import found_browser, real_browser
from tests.visual_communication_made_scenes import FOLDER, PIECE, TITLE, made_project, view
from tests.visual_communication_project import (
    bound,
    hold_shipped,
    importable,
    taken,
    version_folder,
    write,
    yaml_text,
)

#: The trace id of the button's box, and its place on the page, in px: in the picture, clear of the
#: title. A line `INSIDE` its edges crosses neither its edge nor its label.
BOX = "view/action/box"
LEFT, TOP = 40, 120
INSIDE = 6

#: How wide each stripe of the picture is, in px of the page, and the blur of the glass over it, far
#: wider than a stripe; and how much of its white tint covers what lies behind it.
STRIPE, BLUR = 4, 12
TINT_SHARE = TINT["alpha"]


@pytest.fixture(autouse=True)
def plugins(monkeypatch: pytest.MonkeyPatch) -> None:
    importable(monkeypatch, svg, html, pdf, made_scene)


def glazed_project(tmp_path: Path) -> Path:
    """The project whose page shows the starter's button of glass over the 3D scene."""
    component = view()
    component["fields"]["properties"]["action"] = {"type": "object"}
    component["layouts"]["page"]["slots"] = {"action": {}}
    component["parts"]["action"] = {
        "slot": "action",
        "x": f"={LEFT // 4} * @space.1",
        "y": f"={TOP // 4} * @space.1",
        "lies-over": ["scene"],
    }
    lock = {name: taken(name, being_built=True).version for name in ("foundations", "starter")}
    root = made_project(
        tmp_path, component, exports=["html", "pdf"], lock={**lock, "test-brand": "1.1.0"}
    )
    hold_shipped(root, "starter")
    button = {"use": "starter/button", "label": "Join a table", "fill": "glass"}
    content = bound("content", title=TITLE, action=button)
    write(root / FOLDER / "content.en.yaml", yaml_text(content))
    brand = version_folder(root, "test-brand", "1.1.0") / "tokens" / "base.tokens.json"
    edited(brand, given(GLASS, token(VIOLET, glass=pane(px(BLUR)))))
    return root


class Striped(StandIn):
    """A stand-in whose picture is black and white stripes, drawn by Chrome in the size asked."""

    def __init__(self, browser: Path, folder: Path) -> None:
        super().__init__()
        self._browser, self._folder = browser, folder

    def ask(self, code: str, handed: Mapping[str, Any] | None = None, **more: Any) -> Any:
        if handed is None:
            return super().ask(code, handed, **more)
        stripe = STRIPE * handed["width"] // (handed["frame"]["width"] + 2 * handed["overhang"])
        with chromium.running(self._browser, self._folder, 800, 1) as started:
            started.open_tab()
            return started.ask(STRIPES, handed["width"], handed["height"], stripe)


#: A JPEG of stripes, each of a width in pixels, in base64.
STRIPES = """(width, height, stripe) => {
  const canvas = Object.assign(document.createElement("canvas"), {width, height});
  const held = canvas.getContext("2d");
  held.fillStyle = "#fff";
  held.fillRect(0, 0, width, height);
  held.fillStyle = "#000";
  for (let x = 0; x < width; x += 2 * stripe) held.fillRect(x, 0, stripe, height);
  return canvas.toDataURL("image/jpeg", 0.95).split(",")[1];
}"""

#: The colour of each pixel of a picture's one row, as red, green and blue.
ROW = """async (data) => {
  const picture = new Image();
  picture.src = `data:image/png;base64,${data}`;
  await picture.decode();
  const canvas = Object.assign(document.createElement("canvas"),
    {width: picture.width, height: 1});
  const held = canvas.getContext("2d");
  held.drawImage(picture, 0, 0);
  const row = [...held.getImageData(0, 0, picture.width, 1).data];
  return Array.from({length: picture.width}, (_, x) => row.slice(4 * x, 4 * x + 3));
}"""

#: Where the page lies in the document, and how wide it is.
PAGE = """() => {
  const {left, top, width} = document.querySelector("[data-page]").getBoundingClientRect();
  return {left, top, width};
}"""


def row_of(started: Any, page: Mapping[str, float], x: float, y: float, width: float) -> Any:
    """The colours along a line of the page `width` px long, from (`x`, `y`) on it."""
    clip = {"x": page["left"] + x, "y": page["top"] + y, "width": width, "height": 1}
    return started.ask(ROW, base64.b64encode(started.picture(clip)).decode("ascii"))


@real_browser
def test_in_a_real_browser_the_glass_blurs_the_3d_scenes_picture_and_prints_plain_over_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Under the glass the stripes are one grey, half black and half white, with the tint over it.
    Glass that blurred the page's own ground alone would show white, and glass that only tinted,
    stripes."""
    browser = found_browser()
    assert browser is not None
    try:
        standing_in(monkeypatch, Striped(browser, tmp_path / "drawn"))
        root = ready(glazed_project(tmp_path))
        done(export, root, PIECE)
        with chromium.running(browser, tmp_path / "local", 800, 1) as started:
            started.open_tab()
            started.open(exported(root, "html").as_uri())
            started.ask(chromium.SETTLE)
            page = started.ask(PAGE)
            bare = row_of(started, page, LEFT + INSIDE, TOP - 20, 80)
            glazed = row_of(started, page, LEFT + INSIDE, TOP + INSIDE, 80)
            started.call("Emulation.setEmulatedMedia", media="print")
            started.ask(chromium.SETTLE)
            page = started.ask(PAGE)
            printed = row_of(started, page, LEFT + INSIDE, TOP + INSIDE, 80)
    except chromium.Stopped as stop:
        if stop.sandbox:
            pytest.skip(f"a sandbox stopped the browser: {stop}")
        raise

    reds = [red for red, _, _ in bare]
    assert min(reds) < 30 and max(reds) > 225, "beside the button the stripes are sharp"
    under = 255 * (0.5 * (1 - TINT_SHARE) + TINT_SHARE)
    assert all(abs(each - under) < 12 for pixel in glazed for each in pixel), glazed
    plain = [round(255 * each) for each in VIOLET["components"]]
    assert all(abs(a - b) <= 2 for pixel in printed for a, b in zip(pixel, plain, strict=True))


def test_the_pdf_draws_the_button_plain_over_the_still_picture_and_reports_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    standing_in(monkeypatch, StandIn())
    root = ready(glazed_project(tmp_path))
    done(export, root, PIECE)

    file = read_pdf(exported(root, "pdf").read_bytes())
    [page] = file.pages()
    picture, _, after = file.content(page).partition("/I0 Do")
    violet = " ".join(f"{each:g}" for each in VIOLET["components"])

    assert after and f"{violet} rg" in after and f"{violet} rg" not in picture
    assert "Join a table" in " ".join(file.lines(page))
    found = json.loads(run_main(check, "--json", cwd=root).stdout)["findings"]
    lost = [each["message"] for each in found if each["label"] == "loss"]
    assert any(message.startswith(f"the pdf renderer approximates `{BOX}`") for message in lost)
    assert not [each for each in found if each["severity"] == "error"]
