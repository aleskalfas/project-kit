"""What a look asks of a page in the browser, and what the answers mean
([software-engineering:DEC-022-page-looked-at-in-browser] point 2).

Each question is a script the page evaluates, and each answer is read here into a plain value.
Each looks inside the open shadow roots of the page's web components as in the page itself:

- **What may be pressed** (`CANDIDATES`): each button, as a screen reader calls one or as a
  part that folds open, and each link whose address differs from the page's own only after
  the `#`, in the page's order, with whether it shows. One that is hidden, transparent and
  taking no press, or clipped away entirely by a box around it does not. It also counts the
  other links, the fields and the frames, all untried.
- **The faults of the page's layout** (`layout`): text that runs off its left or right side,
  save in a box that scrolls sideways or where no scroll reaches it, as a closed side menu's,
  and whether a phone shrinks it to fit.
- **Where to press** (`bring_into_view`, `place`): a candidate, found again by its name, its
  link and its place among those that share both, scrolled into the window's middle, with
  whether it shows there; then the middle of what shows of it, or where it lies outside the
  window, is drawn a pixel across, does not show, or is covered by something that is no part
  of it, a part a web component or a slot draws inside it counting as its own.
- **When a part a press moved comes to rest** (`ANIMATIONS_DONE`).
- **What the page holds** (`STATE`): its content, inside its open shadow roots too, and its
  scroll, so a press that changed the page is told from one that only scrolled, with
  `KEEP_SCROLL` and `RESTORE_SCROLL` to put the scroll back.
- **What scrolls the page** (`SCROLLER`, `HEIGHTS`, `scroll_to`): the document, or where it
  does not scroll, the largest box inside it that does and lies in no other that does, as an
  app's main part often is. Each question chooses again while the choice is the document or
  a box no longer on the page, so content that arrives after loading is reached.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

#: The most spans of text running off a side that a look names at one size.
OFF_SIDE_NAMED = 8

#: The share of the window a box that scrolls must fill for a look to note it was not taken.
NOTED_SCROLLER = 1 / 4

#: What `bring_into_view` answers of a candidate it finds: that it shows, or that it does not.
SHOWN = "shown"
HIDDEN = "hidden"

#: What every question may call: each element matching a selector, inside open shadow roots
#: too; the address a link leads to, an SVG link's among them; the name a person hears for an
#: element; what may be pressed, in the page's order; a candidate found again; the element a
#: point lands on, inside shadow roots; whether one node is drawn as part of an element, up
#: through slots and shadow roots; whether an element shows, which it does not where a box
#: around it that does not scroll clips it away entirely; a short description of an element;
#: and the part that scrolls the page.
_HELPERS = """
const deep = (selector) => {
  const found = [];
  const walk = (root) => {
    for (const element of root.querySelectorAll("*")) {
      if (element.matches(selector)) found.push(element);
      if (element.shadowRoot) walk(element.shadowRoot);
    }
  };
  walk(document);
  return found;
};
const address = (element) => {
  try { return new URL(element.getAttribute("href"), element.baseURI).href; }
  catch { return null; }
};
const isLink = (element) => element.matches("a[href]:not([role=button])");
const linkOf = (element) => (isLink(element) ? address(element) : null);
const name = (element) => {
  const root = element.getRootNode();
  const byId = (id) => (root.getElementById ? root : document).getElementById(id);
  const by = (element.getAttribute("aria-labelledby") || "").split(/\\s+/).filter(Boolean)
    .map((id) => (byId(id) || {}).textContent || "").join(" ");
  const image = element.querySelector("img[alt]");
  const text = element.getAttribute("aria-label") || by
    || (element.innerText ?? element.textContent) || element.value || element.title
    || (image && image.alt) || "";
  return String(text).replace(/\\s+/g, " ").trim().slice(0, 80)
    || `<${element.tagName.toLowerCase()}>`;
};
const find = () => {
  const here = location.href.split("#")[0];
  const named = "button, input[type=button], input[type=submit], input[type=reset],"
    + " input[type=image], [role=button], summary, [aria-expanded], a[href]";
  return deep(named).filter((element) => {
    if (!isLink(element)) return true;
    const link = address(element);
    if (link === null) return false;
    const [page, ...after] = link.split("#");
    return page === here && after.length > 0;
  });
};
const locate = (wanted, link, nth) =>
  find().filter((element) => name(element) === wanted && linkOf(element) === link)[nth] || null;
const hitAt = (x, y) => {
  let hit = document.elementFromPoint(x, y);
  while (hit && hit.shadowRoot) {
    const inner = hit.shadowRoot.elementFromPoint(x, y);
    if (!inner || inner === hit) break;
    hit = inner;
  }
  return hit;
};
const drawnIn = (node) => node.assignedSlot || node.parentNode
  || (node instanceof ShadowRoot ? node.host : null);
const partOf = (node, element) => {
  for (let at = node; at; at = drawnIn(at)) if (at === element) return true;
  return false;
};
const clip = (span, overflow, from, to) => {
  if (overflow === "auto" || overflow === "scroll") return [from, to];
  if (overflow === "hidden" || overflow === "clip") {
    return [Math.max(span[0], from), Math.min(span[1], to)];
  }
  return span;
};
const clippedAway = (element) => {
  const spans = [...element.getClientRects()].filter((box) => box.width > 0 && box.height > 0);
  if (!spans.length) return false;
  let x = [Math.min(...spans.map((box) => box.left)), Math.max(...spans.map((box) => box.right))];
  let y = [Math.min(...spans.map((box) => box.top)), Math.max(...spans.map((box) => box.bottom))];
  let placed = false;
  for (let at = element; at; at = drawnIn(at)) {
    if (!(at instanceof Element) || at === document.body || at === document.documentElement) {
      continue;
    }
    const style = getComputedStyle(at);
    const holds = style.position !== "static" || style.transform !== "none";
    if (at !== element && (!placed || holds)) {
      const box = at.getBoundingClientRect();
      x = clip(x, style.overflowX, box.left, box.right);
      y = clip(y, style.overflowY, box.top, box.bottom);
      if (x[1] - x[0] < 1 || y[1] - y[0] < 1) return true;
    }
    if (style.position === "fixed") return false;
    if (holds) placed = false;
    if (style.position === "absolute") placed = true;
  }
  return false;
};
const shown = (element) => element.checkVisibility({ visibilityProperty: true })
  && [...element.getClientRects()].some((box) => box.width > 0 && box.height > 0)
  && (element.checkVisibility({ opacityProperty: true })
    || getComputedStyle(element).pointerEvents !== "none")
  && !clippedAway(element);
const describe = (element) => {
  if (!element) return "nothing the page draws";
  const id = element.id ? `#${element.id}` : "";
  const kind = element.classList.length ? `.${element.classList[0]}` : "";
  const text = (element.innerText || "").replace(/\\s+/g, " ").trim().slice(0, 40);
  return `<${element.tagName.toLowerCase()}${id}${kind}>` + (text ? ` "${text}"` : "");
};
const page = document.scrollingElement || document.documentElement;
const scrolls = (element) => ["auto", "scroll"].includes(getComputedStyle(element).overflowY)
  && element.scrollHeight > element.clientHeight + 1 && element.checkVisibility();
const scrollers = () => deep("*").filter((element) => element !== page && scrolls(element))
  .sort((a, b) => b.clientWidth * b.clientHeight - a.clientWidth * a.clientHeight);
const SCROLLER = Symbol.for("software-engineering.look.scroller");
const scroller = () => {
  const kept = globalThis[SCROLLER];
  if (kept && kept !== page && kept.isConnected) return kept;
  const inner = page.scrollHeight > visualViewport.height + 1 ? [] : scrollers();
  const outermost = inner.filter((element) =>
    !inner.some((other) => other !== element && other.contains(element)));
  globalThis[SCROLLER] = outermost.length ? outermost[0] : page;
  return globalThis[SCROLLER];
};
"""


def _question(body: str) -> str:
    """A script the page evaluates: `body`, with the helpers it may call."""
    return f"(() => {{\n{_HELPERS}\n{body}\n}})()"


def _js(value: object) -> str:
    return json.dumps(value)


CANDIDATES = _question("""
  const found = find();
  const fields = "input:not([type=button]):not([type=submit]):not([type=reset])"
    + ":not([type=image]):not([type=hidden]), select, textarea, [contenteditable=true]";
  const seen = new Map();
  return {
    candidates: found.map((element) => {
      const key = JSON.stringify([name(element), linkOf(element)]);
      const nth = seen.get(key) || 0;
      seen.set(key, nth + 1);
      return {
        name: name(element),
        link: linkOf(element),
        nth,
        shown: shown(element),
        disabled: element.matches(":disabled")
          || element.getAttribute("aria-disabled") === "true",
      };
    }),
    links: deep("a[href]").filter((a) => !found.includes(a)).length,
    fields: deep(fields).length,
    frames: deep("iframe, frame").length,
  };
""")


def layout(screen_width: int, phone: bool) -> str:
    """The script that reads the page's layout faults, at a window `screen_width` wide."""
    return _question(f"""
  const width = page.clientWidth;
  const off = [];
  let count = 0;
  const overflow = getComputedStyle(document.documentElement).overflowX !== "visible"
    ? getComputedStyle(document.documentElement).overflowX
    : getComputedStyle(document.body || document.documentElement).overflowX;
  const scrollsSideways = page.scrollWidth > width + 1 && !["hidden", "clip"].includes(overflow);
  const up = (element) => element.parentElement
    || (element.getRootNode() instanceof ShadowRoot ? element.getRootNode().host : null);
  const roots = [document.body || document.documentElement,
    ...deep("*").filter((element) => element.shadowRoot).map((element) => element.shadowRoot)];
  for (const root of roots) {{
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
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
      let sideways = false, placed = false, fixed = false;
      for (let element = parent;
           element && element !== document.body && element !== document.documentElement;
           element = up(element)) {{
        const style = getComputedStyle(element);
        if (style.overflowX === "auto" || style.overflowX === "scroll") {{
          sideways = true;
          break;
        }}
        if (style.overflowX === "hidden" || style.overflowX === "clip") {{
          const box = element.getBoundingClientRect();
          left = Math.max(left, box.left + scrollX);
          right = Math.min(right, box.right + scrollX);
        }}
        if (style.position === "absolute" || style.position === "fixed") placed = true;
        if (style.position === "fixed") fixed = true;
      }}
      if (sideways || right - left < 1) continue;
      if (placed && right <= 0) continue;
      if (placed && left >= width && (fixed || !scrollsSideways)) continue;
      const past = Math.max(-left, right - width);
      if (past < 1) continue;
      count += 1;
      if (off.length < {OFF_SIDE_NAMED}) off.push({{
        text: node.data.replace(/\\s+/g, " ").trim().slice(0, 60),
        side: right - width >= -left ? "right" : "left",
        by: Math.round(past),
      }});
    }}
  }}
  const icons = [...document.querySelectorAll('link[rel~="icon" i]')].map((link) => link.href);
  return {{ width, scale: visualViewport.scale, phone: {_js(phone)},
    screen: {screen_width}, off, count, icons, address: location.href }};
""")


def bring_into_view(candidate: Candidate) -> str:
    """The script that scrolls `candidate` into the window's middle, where it is found, and
    answers `SHOWN` or `HIDDEN`, or null where it is not found."""
    return _question(f"""
  const element = locate({_js(candidate.name)}, {_js(candidate.link)}, {candidate.nth});
  if (!element) return null;
  element.scrollIntoView({{ block: "center", inline: "center", behavior: "instant" }});
  return shown(element) ? {_js(SHOWN)} : {_js(HIDDEN)};
""")


def place(candidate: Candidate) -> str:
    """The script that finds where `candidate` is pressed, in the window."""
    return _question(f"""
  const element = locate({_js(candidate.name)}, {_js(candidate.link)}, {candidate.nth});
  if (!element) return {{ found: false }};
  const boxes = [...element.getClientRects()];
  if (boxes.length && boxes.every((box) => box.width <= 1 || box.height <= 1)) {{
    return {{ found: true, clipped: true }};
  }}
  if (!shown(element)) return {{ found: true, hidden: true }};
  const view = visualViewport;
  for (const box of boxes) {{
    const left = Math.max(box.left, view.offsetLeft);
    const right = Math.min(box.right, view.offsetLeft + view.width);
    const top = Math.max(box.top, view.offsetTop);
    const bottom = Math.min(box.bottom, view.offsetTop + view.height);
    if (right - left < 1 || bottom - top < 1) continue;
    const x = (left + right) / 2, y = (top + bottom) / 2;
    const hit = hitAt(x, y);
    const reached = hit !== null && partOf(hit, element);
    return {{ found: true, inside: true, x: x - view.offsetLeft, y: y - view.offsetTop,
      covered: reached ? null : describe(hit) }};
  }}
  return {{ found: true, inside: false }};
""")


STATE = _question("""
  const fields = deep("input, select, textarea")
    .map((field) => [field.value, field.checked, field.selectedIndex]);
  const inside = deep("*").filter((element) => element.shadowRoot)
    .map((element) => element.shadowRoot.innerHTML);
  const text = document.documentElement.outerHTML + JSON.stringify(inside)
    + JSON.stringify(fields) + document.title;
  let hash = 2166136261;
  for (let at = 0; at < text.length; at += 1) {
    hash ^= text.charCodeAt(at);
    hash = Math.imul(hash, 16777619);
  }
  const scroll = [scrollX, scrollY, visualViewport.offsetLeft, visualViewport.offsetTop];
  for (const element of deep("*")) {
    if (element.scrollTop || element.scrollLeft) scroll.push(element.scrollTop, element.scrollLeft);
  }
  return { content: `${hash >>> 0}:${text.length}`, scroll: scroll.join(",") };
""")

#: Keeps where the window and each box that scrolls stand, for `RESTORE_SCROLL`.
KEEP_SCROLL = _question("""
  globalThis[Symbol.for("software-engineering.look.kept")] = [
    [page, page.scrollLeft, page.scrollTop],
    ...deep("*").filter((element) => element.scrollTop || element.scrollLeft)
      .map((element) => [element, element.scrollLeft, element.scrollTop]),
  ];
  return true;
""")

#: Puts the window and each box that scrolls back where `KEEP_SCROLL` found them, and every
#: other box back at its start.
RESTORE_SCROLL = _question("""
  const kept = globalThis[Symbol.for("software-engineering.look.kept")] || [];
  for (const element of deep("*")) {
    if (element.scrollTop || element.scrollLeft) element.scrollTo(0, 0);
  }
  for (const [element, left, top] of kept) {
    element.scrollTo({ left, top, behavior: "instant" });
  }
  return true;
""")

#: The longest a look waits for the page's animations to end, in milliseconds.
ANIMATIONS_WAIT_MS = 2000

#: Waits for each animation that ends, at most `ANIMATIONS_WAIT_MS`, so a part a press slides
#: in is read where it comes to rest.
ANIMATIONS_DONE = _question(f"""
  const ending = document.getAnimations().filter((animation) => animation.effect
    && animation.effect.getComputedTiming().endTime !== Infinity);
  const ended = Promise.all(ending.map((animation) => animation.finished.catch(() => null)));
  const waited = new Promise((done) => setTimeout(done, {ANIMATIONS_WAIT_MS}));
  return Promise.race([ended, waited]).then(() => true);
""")

#: What scrolls the page, and each other box that scrolls and fills at least
#: `NOTED_SCROLLER` of the window, which no band takes.
SCROLLER = _question(f"""
  const chosen = scroller();
  const area = visualViewport.width * visualViewport.height;
  return {{
    inner: chosen === page ? null : describe(chosen),
    others: scrollers().filter((element) => element !== chosen
      && element.clientWidth * element.clientHeight >= area * {NOTED_SCROLLER})
      .map(describe),
  }};
""")

#: How far what scrolls the page reaches, and how much of it shows at once.
HEIGHTS = _question("""
  const chosen = scroller();
  return {
    page: chosen.scrollHeight,
    window: chosen === page ? visualViewport.height : chosen.clientHeight,
  };
""")


def scroll_to(top: float) -> str:
    """The script that scrolls what scrolls the page to `top`."""
    return _question(f"""
  const chosen = scroller();
  if (chosen === page) window.scrollTo({{ top: {top}, left: 0, behavior: "instant" }});
  else chosen.scrollTo({{ top: {top}, left: 0, behavior: "instant" }});
  return true;
""")


@dataclass(frozen=True)
class Candidate:
    """A button or a link on the page, found again by its `name`, its `link` and `nth`, its
    place among those that share both."""

    name: str
    link: str | None
    nth: int
    shown: bool
    disabled: bool


@dataclass(frozen=True)
class Candidates:
    found: tuple[Candidate, ...]
    other_links: int
    fields: int
    frames: int


@dataclass(frozen=True)
class OffSide:
    text: str
    side: str
    by: int


@dataclass(frozen=True)
class Layout:
    """The page's layout at one size."""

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
    """Where a candidate is pressed: `found` on the page, drawn no more than a pixel across
    where `clipped`, not showing where `hidden`, `inside` the window, at `x`, `y`, and what
    covers it, if anything."""

    found: bool
    clipped: bool = False
    hidden: bool = False
    inside: bool = False
    x: float = 0.0
    y: float = 0.0
    covered: str | None = None


@dataclass(frozen=True)
class State:
    content: str
    scroll: str


@dataclass(frozen=True)
class Scroller:
    """What scrolls the page, where it is a box inside it, and each other box that scrolls
    and fills much of the window."""

    inner: str | None
    others: tuple[str, ...]


def read_candidates(answer: Mapping[str, Any]) -> Candidates:
    found = tuple(
        Candidate(
            str(item["name"]),
            item.get("link"),
            int(item["nth"]),
            bool(item["shown"]),
            bool(item["disabled"]),
        )
        for item in answer["candidates"]
    )
    return Candidates(found, int(answer["links"]), int(answer["fields"]), int(answer["frames"]))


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
    if answer.get("clipped"):
        return Place(found=True, clipped=True)
    if answer.get("hidden"):
        return Place(found=True, hidden=True)
    if not answer.get("inside"):
        return Place(found=True, inside=False)
    return Place(
        True, inside=True, x=float(answer["x"]), y=float(answer["y"]), covered=answer.get("covered")
    )


def read_state(answer: Mapping[str, Any]) -> State:
    return State(str(answer["content"]), str(answer["scroll"]))


def read_scroller(answer: Mapping[str, Any]) -> Scroller:
    return Scroller(answer.get("inner"), tuple(str(other) for other in answer["others"]))
