"""What a look asks of a page in the browser, and what the answers mean
([software-engineering:DEC-022-page-looked-at-in-browser] point 2).

Each question is a script the page evaluates, and each answer is read here into a plain value:

- **What may be pressed** (`candidates`): each button, as a screen reader calls one or as a
  part that folds open, and each link whose address differs from the page's own only after
  the `#`, in the page's order. It also counts the other links and the fields, all untried.
- **The faults of the page as it loads** (`layout`): text that runs off its left or right
  side, save in a box that scrolls sideways, and whether a phone shrinks it to fit.
- **Where to press** (`bring_into_view`, `place`): the candidate scrolled into the window's
  middle, and the middle of what shows of it, or where it lies outside the window, or what
  covers it.
- **What the page holds** (`state`): its content and its scroll, so a press that changed
  nothing, or only scrolled, is told from one that changed the page.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

#: The most spans of text running off a side that a look names at one size.
OFF_SIDE_NAMED = 8

#: The script that finds what may be pressed, in the page's order. Every question that names
#: a candidate by its place finds it again through it.
_FIND = """() => {
  const here = location.href.split("#")[0];
  const named = "button, input[type=button], input[type=submit], input[type=reset],"
    + " input[type=image], [role=button], summary, [aria-expanded], a[href]";
  return [...document.querySelectorAll(named)].filter((element) => {
    if (!element.matches("a[href]:not([role=button])")) return true;
    const [address, ...after] = element.href.split("#");
    return address === here && after.length > 0;
  });
}"""

#: The name a person hears for an element, in short.
_NAME = """(element) => {
  const by = (element.getAttribute("aria-labelledby") || "").split(/\\s+/).filter(Boolean)
    .map((id) => (document.getElementById(id) || {}).textContent || "").join(" ");
  const image = element.querySelector("img[alt]");
  const text = element.getAttribute("aria-label") || by || element.innerText
    || element.value || element.title || (image && image.alt) || "";
  return text.replace(/\\s+/g, " ").trim().slice(0, 80)
    || `<${element.tagName.toLowerCase()}>`;
}"""

#: A short description of an element that covers another.
_DESCRIBE = """(element) => {
  if (!element) return "nothing the page draws";
  const id = element.id ? `#${element.id}` : "";
  const kind = element.classList.length ? `.${element.classList[0]}` : "";
  const text = (element.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 40);
  return `<${element.tagName.toLowerCase()}${id}${kind}>` + (text ? ` "${text}"` : "");
}"""

CANDIDATES = f"""(() => {{
  const find = {_FIND};
  const name = {_NAME};
  const found = find();
  const shown = (element) => element.checkVisibility({{ visibilityProperty: true }})
    && [...element.getClientRects()].some((box) => box.width > 0 && box.height > 0);
  const fields = "input:not([type=button]):not([type=submit]):not([type=reset])"
    + ":not([type=image]):not([type=hidden]), select, textarea, [contenteditable=true]";
  return {{
    candidates: found.map((element, index) => ({{
      index,
      name: name(element),
      link: element.matches("a[href]:not([role=button])") ? element.href : null,
      shown: shown(element),
      disabled: element.matches(":disabled") || element.getAttribute("aria-disabled") === "true",
    }})),
    links: [...document.querySelectorAll("a[href]")].filter((a) => !found.includes(a)).length,
    fields: document.querySelectorAll(fields).length,
  }};
}})()"""


def layout(screen_width: int, phone: bool) -> str:
    """The script that reads the page's faults as it loads, at a window `screen_width` wide."""
    return f"""(() => {{
  const root = document.documentElement;
  const width = root.clientWidth;
  const off = [];
  let count = 0;
  const walker = document.createTreeWalker(document.body || root, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {{
    const parent = node.parentElement;
    if (!node.data.trim() || !parent) continue;
    if (parent.closest("script, style, noscript, template")) continue;
    if (!parent.checkVisibility({{ visibilityProperty: true }})) continue;
    const range = document.createRange();
    range.selectNodeContents(node);
    let left = Infinity, right = -Infinity;
    for (const box of range.getClientRects()) {{
      if (box.width <= 0) continue;
      left = Math.min(left, box.left + scrollX);
      right = Math.max(right, box.right + scrollX);
    }}
    if (left === Infinity) continue;
    let scrolls = false, placed = false;
    for (let element = parent; element && element !== document.body && element !== root;
         element = element.parentElement) {{
      const style = getComputedStyle(element);
      if (style.overflowX === "auto" || style.overflowX === "scroll") {{ scrolls = true; break; }}
      if (style.overflowX === "hidden" || style.overflowX === "clip") {{
        const box = element.getBoundingClientRect();
        left = Math.max(left, box.left + scrollX);
        right = Math.min(right, box.right + scrollX);
      }}
      if (style.position === "absolute" || style.position === "fixed") placed = true;
    }}
    if (scrolls || right - left < 1) continue;
    if (placed && (right <= 0 || left >= width)) continue;
    const past = Math.max(-left, right - width);
    if (past < 1) continue;
    count += 1;
    if (off.length < {OFF_SIDE_NAMED}) off.push({{
      text: node.data.replace(/\\s+/g, " ").trim().slice(0, 60),
      side: right - width >= -left ? "right" : "left",
      by: Math.round(past),
    }});
  }}
  const icons = [...document.querySelectorAll('link[rel~="icon" i]')].map((link) => link.href);
  return {{ width, scale: visualViewport.scale, phone: {json.dumps(phone)},
    screen: {screen_width}, off, count, icons, address: location.href }};
}})()"""


def bring_into_view(index: int) -> str:
    """The script that scrolls the candidate at `index` into the window's middle."""
    return f"""(() => {{
  const element = ({_FIND})()[{index}];
  if (!element) return false;
  element.scrollIntoView({{ block: "center", inline: "center", behavior: "instant" }});
  return true;
}})()"""


def place(index: int) -> str:
    """The script that finds where the candidate at `index` is pressed, in the window."""
    return f"""(() => {{
  const element = ({_FIND})()[{index}];
  if (!element) return {{ found: false }};
  const view = visualViewport;
  for (const box of element.getClientRects()) {{
    const left = Math.max(box.left, view.offsetLeft);
    const right = Math.min(box.right, view.offsetLeft + view.width);
    const top = Math.max(box.top, view.offsetTop);
    const bottom = Math.min(box.bottom, view.offsetTop + view.height);
    if (right - left < 1 || bottom - top < 1) continue;
    const x = (left + right) / 2, y = (top + bottom) / 2;
    const hit = document.elementFromPoint(x, y);
    const reached = hit !== null && (hit === element || element.contains(hit));
    return {{ found: true, inside: true, x: x - view.offsetLeft, y: y - view.offsetTop,
      covered: reached ? null : ({_DESCRIBE})(hit) }};
  }}
  return {{ found: true, inside: false }};
}})()"""


STATE = """(() => {
  const fields = [...document.querySelectorAll("input, select, textarea")]
    .map((field) => [field.value, field.checked, field.selectedIndex]);
  const text = document.documentElement.outerHTML + JSON.stringify(fields) + document.title;
  let hash = 2166136261;
  for (let at = 0; at < text.length; at += 1) {
    hash ^= text.charCodeAt(at);
    hash = Math.imul(hash, 16777619);
  }
  const scroll = [scrollX, scrollY, visualViewport.offsetLeft, visualViewport.offsetTop];
  for (const element of document.querySelectorAll("*")) {
    if (element.scrollTop || element.scrollLeft) scroll.push(element.scrollTop, element.scrollLeft);
  }
  return { content: `${hash >>> 0}:${text.length}`, scroll: scroll.join(",") };
})()"""

#: The page's height and the window's, in the page's pixels, for the whole page's bands.
HEIGHTS = """(() => ({
  page: (document.scrollingElement || document.documentElement).scrollHeight,
  window: visualViewport.height,
}))()"""


def scroll_to(top: float) -> str:
    return f"window.scrollTo({{ top: {top}, left: 0, behavior: 'instant' }})"


@dataclass(frozen=True)
class Candidate:
    """A button or a link on the page, by its place in the page's order."""

    index: int
    name: str
    link: str | None
    shown: bool
    disabled: bool


@dataclass(frozen=True)
class Candidates:
    found: tuple[Candidate, ...]
    other_links: int
    fields: int


@dataclass(frozen=True)
class OffSide:
    text: str
    side: str
    by: int


@dataclass(frozen=True)
class Layout:
    """The page as it loaded at one size."""

    width: int
    scale: float
    phone: bool
    screen: int
    off: tuple[OffSide, ...]
    off_count: int
    icons: frozenset[str]
    address: str

    @property
    def shrunk(self) -> bool:
        """Whether a phone shrinks the page to fit: its layout is wider than the screen, or
        what runs off its side makes the phone show it smaller."""
        return self.phone and (self.width > self.screen + 1 or self.scale < 0.99)


@dataclass(frozen=True)
class Place:
    """Where a candidate is pressed: `found` on the page, `inside` the window, at `x`, `y`,
    and what covers it, if anything."""

    found: bool
    inside: bool = False
    x: float = 0.0
    y: float = 0.0
    covered: str | None = None


@dataclass(frozen=True)
class State:
    content: str
    scroll: str


def read_candidates(answer: Mapping[str, Any]) -> Candidates:
    found = tuple(
        Candidate(
            int(item["index"]),
            str(item["name"]),
            item.get("link"),
            bool(item["shown"]),
            bool(item["disabled"]),
        )
        for item in answer["candidates"]
    )
    return Candidates(found, int(answer["links"]), int(answer["fields"]))


def read_layout(answer: Mapping[str, Any]) -> Layout:
    off = tuple(OffSide(str(o["text"]), str(o["side"]), int(o["by"])) for o in answer["off"])
    return Layout(
        width=int(answer["width"]),
        scale=float(answer["scale"]),
        phone=bool(answer["phone"]),
        screen=int(answer["screen"]),
        off=off,
        off_count=int(answer["count"]),
        icons=frozenset(str(icon) for icon in answer["icons"]),
        address=str(answer["address"]),
    )


def read_place(answer: Mapping[str, Any]) -> Place:
    if not answer.get("found"):
        return Place(found=False)
    if not answer.get("inside"):
        return Place(found=True, inside=False)
    return Place(True, True, float(answer["x"]), float(answer["y"]), answer.get("covered"))


def read_state(answer: Mapping[str, Any]) -> State:
    return State(str(answer["content"]), str(answer["scroll"]))
