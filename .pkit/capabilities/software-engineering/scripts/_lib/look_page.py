"""What a look asks of a page in the browser, and what the answers mean
([software-engineering:DEC-022-page-looked-at-in-browser] point 2).

Each question is a script the page evaluates, and each answer is read here into a plain value.
Each looks inside the open shadow roots of the page's web components as in the page itself:

- **What may be pressed** (`CANDIDATES`): each button, as a screen reader calls one or as a
  part that folds open, and each link whose address differs from the page's own only after
  the `#`, in the page's order, with how it stands. It is hidden where it does not show, or
  is transparent and takes no press, and clipped where what the boxes around it leave of it
  is at most a pixel across, or nothing. It also counts the other links, the fields and the
  frames, all untried.
- **The faults of the page's layout** (`layout`): text that runs off its left or right side,
  save in a box that scrolls sideways, or in a box placed `absolute` or `fixed`, or inside one,
  that lies wholly off the left, or wholly off the right where no scroll reaches it, as a
  closed side menu's; and whether a phone shrinks it to fit. Text moved off otherwise, as by a
  `transform` or a `text-indent`, runs off, save what a box inside the body cuts away by its
  `overflow`.
- **Where to press** (`bring_into_view`, `place`): a candidate, found again by its name, its
  link and its place among those that share both, and that element kept while it stays on the
  page, so words the mouse changes on it do not lose it. It is scrolled into the window's
  middle, with how it stands there, outside where it shows but lies wholly outside the window;
  then the middle of what the boxes around it leave of it, where that lies inside the window.
  Where something else is hit there, the candidate is hidden where it is transparent, takes no
  press or is cut away by a clip-path. It is covered only where something lies over it there
  and paints, itself or by its `::before` or `::after`, a box around what is hit among them; a
  box that holds the candidate, the page's `<html>` and `<body>` among them, counts only by
  its `::before` and `::after`, and a part a web component or a slot draws inside the
  candidate counts as its own. Otherwise the look cannot tell whether it shows.
- **When a part comes to rest** (`came_to_rest`, `recentre`, `ANIMATIONS_DONE`): a candidate
  found again, once the page's animations that end have ended and its box stays put over two
  readings, at most `ANIMATIONS_WAIT_MS` for each, then scrolled into the window's middle
  again, as a card that slides up by its own height needs; and a part a press moved, once
  they end.
- **Whether a press still lands** (`lands`): the point `place` gave still hits the candidate.
- **What the page holds** (`STATE`): its content, inside its open shadow roots too, and its
  scroll, so a press that changed the page is told from one that only scrolled, with
  `KEEP_SCROLL` and `RESTORE_SCROLL` to put the scroll back.
- **What scrolls the page** (`REACH`, `scroll_to`, `SCROLLER`): the largest box that scrolls,
  by how much of the window it fills, the document included and winning a tie, among those
  that lie in no other that does. `REACH` chooses again, and says whether the choice changed,
  so content that arrives after loading, or a box shown or hidden, is reached.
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

#: How a candidate stands on the page: it shows; it does not show, or takes no press while
#: transparent; or what the boxes around it leave of it is at most a pixel across.
SHOWN = "shown"
HIDDEN = "hidden"
CLIPPED = "clipped"

#: How a candidate stands once scrolled into the window's middle, where it shows but what the
#: boxes around it leave of it lies wholly outside the window, as a bar moved off it does.
OUTSIDE = "outside"

#: The longest a look waits for the page's animations to end, in milliseconds.
ANIMATIONS_WAIT_MS = 2000

#: How long a candidate's box must stay put to be at rest, in milliseconds.
STILL_MS = 100

#: How a candidate stands, and how long a look waits for motion to end, as every question may
#: name them.
_STANDINGS = "".join(
    f"const {name} = {json.dumps(value)};"
    for name, value in (
        ("SHOWN", SHOWN),
        ("HIDDEN", HIDDEN),
        ("CLIPPED", CLIPPED),
        ("OUTSIDE", OUTSIDE),
        ("ANIMATIONS_WAIT_MS", ANIMATIONS_WAIT_MS),
        ("STILL_MS", STILL_MS),
    )
)

#: What every question may call: each element matching a selector, inside open shadow roots
#: too; the address a link leads to, an SVG link's among them; the name a person hears for an
#: element, its text read whole where it shows none, as a button a scroll hides; what may be
#: pressed, in the page's order; a candidate found again, the element first found kept while
#: it stays on the page; the element a point lands on, and each element there, inside shadow
#: roots, the topmost first; whether one node is drawn as part of an element, up through slots
#: and shadow roots; what the boxes around an element leave of it, a box that scrolls counting
#: only once the element is scrolled into view, and what of that lies inside the window; how an
#: element stands; whether an element paints anything, by its `::before` and `::after` alone
#: where it holds what it lies over, as the page's `<html>` and `<body>` always do; a short
#: description of an element; the part that scrolls the page, chosen again on asking; and a
#: wait, at most `ANIMATIONS_WAIT_MS`, for each animation of the page that ends.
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
    || (element.innerText || "").trim() || (element.textContent || "").trim() || element.value
    || element.title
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
const CANDIDATE = Symbol.for("software-engineering.look.candidate");
const sameCandidate = (wanted, link, nth) => {
  const key = JSON.stringify([wanted, link, nth]);
  const held = globalThis[CANDIDATE];
  if (held && held.key === key && held.element.isConnected) return held.element;
  const element = locate(wanted, link, nth);
  globalThis[CANDIDATE] = element ? { key, element } : undefined;
  return element;
};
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
const clip = (span, overflow, from, to, scrolled) => {
  if (!scrolled && (overflow === "auto" || overflow === "scroll")) return [from, to];
  if (overflow === "visible") return span;
  return [Math.max(span[0], from), Math.min(span[1], to)];
};
const clipRect = (value, box) => {
  const rect = /^rect\\((.*)\\)$/.exec(value);
  if (!rect) return null;
  const [top, right, bottom, left] = rect[1].split(/[\\s,]+/)
    .map((side) => (side === "auto" ? null : parseFloat(side)));
  return {
    x: [box.left + (left ?? 0), right === null ? box.right : box.left + right],
    y: [box.top + (top ?? 0), bottom === null ? box.bottom : box.top + bottom],
  };
};
const within = (span, from, to) => [Math.max(span[0], from), Math.min(span[1], to)];
const leftShowing = (element, scrolled) => {
  let parts = [...element.getClientRects()].filter((box) => box.width > 0 && box.height > 0)
    .map((box) => ({ x: [box.left, box.right], y: [box.top, box.bottom] }));
  let placed = false;
  for (let at = element; at && parts.length; at = drawnIn(at)) {
    if (!(at instanceof Element) || at === document.body || at === document.documentElement) {
      continue;
    }
    const style = getComputedStyle(at);
    const holds = style.position !== "static" || style.transform !== "none";
    const box = at.getBoundingClientRect();
    if (at === element || !placed || holds) {
      if (at !== element) {
        parts = parts.map((part) => ({
          x: clip(part.x, style.overflowX, box.left, box.right, scrolled),
          y: clip(part.y, style.overflowY, box.top, box.bottom, scrolled),
        }));
      }
      const kept = ["absolute", "fixed"].includes(style.position) && clipRect(style.clip, box);
      if (kept) {
        parts = parts.map((part) => ({
          x: within(part.x, ...kept.x), y: within(part.y, ...kept.y),
        }));
      }
      parts = parts.filter((part) => part.x[1] > part.x[0] && part.y[1] > part.y[0]);
    }
    if (style.position === "fixed") break;
    if (holds) placed = false;
    if (style.position === "absolute") placed = true;
  }
  return parts;
};
const inWindow = (element) => {
  const view = visualViewport;
  return leftShowing(element, true).map((part) => ({
    left: Math.max(part.x[0], view.offsetLeft),
    right: Math.min(part.x[1], view.offsetLeft + view.width),
    top: Math.max(part.y[0], view.offsetTop),
    bottom: Math.min(part.y[1], view.offsetTop + view.height),
  })).filter((part) => part.right - part.left >= 1 && part.bottom - part.top >= 1);
};
const transparent = (element) => !element.checkVisibility({ opacityProperty: true });
const takesNoPress = (element) => getComputedStyle(element).pointerEvents === "none";
const standing = (element) => {
  if (!element.checkVisibility({ visibilityProperty: true })) return HIDDEN;
  if (![...element.getClientRects()].some((box) => box.width > 0 && box.height > 0)) {
    return HIDDEN;
  }
  if (transparent(element) && takesNoPress(element)) return HIDDEN;
  const across = (part) => part.x[1] - part.x[0] > 1 && part.y[1] - part.y[0] > 1;
  return leftShowing(element, false).some(across) ? SHOWN : CLIPPED;
};
const allAt = (x, y) => {
  const found = [];
  const walked = new Set();
  const walk = (root) => {
    walked.add(root);
    for (const element of root.elementsFromPoint(x, y)) {
      if (element.shadowRoot && !walked.has(element.shadowRoot)) walk(element.shadowRoot);
      if (!found.includes(element)) found.push(element);
    }
  };
  walk(document);
  return found;
};
const cutByClipPath = (element) => {
  for (let at = element; at; at = drawnIn(at)) {
    if (at instanceof Element && getComputedStyle(at).clipPath !== "none") return true;
  }
  return false;
};
const clear = (colour) => colour === "transparent"
  || /^rgba\\([^)]*,\\s*0(\\.0+)?\\)$/.test(colour) || /\\/\\s*0(\\.0+)?%?\\)$/.test(colour);
const GRAPHIC = "img, svg, canvas, video, iframe, object, embed, picture, input, select,"
  + " textarea, button";
const boxPaints = (style) => !clear(style.backgroundColor) || style.backgroundImage !== "none"
  || style.boxShadow !== "none"
  || ["Top", "Right", "Bottom", "Left"].some((side) =>
    parseFloat(style[`border${side}Width`]) > 0
    && !["none", "hidden"].includes(style[`border${side}Style`])
    && !clear(style[`border${side}Color`]));
const pseudoPaints = (element) => ["::before", "::after"].some((which) => {
  const style = getComputedStyle(element, which);
  if (["none", "normal"].includes(style.content) || style.display === "none") return false;
  if (style.visibility === "hidden" || parseFloat(style.opacity) === 0) return false;
  return boxPaints(style) || !/^"\\s*"$/.test(style.content);
});
const painted = (element, holds) => {
  if (transparent(element)) return false;
  if (pseudoPaints(element)) return true;
  if (holds) return false;
  if (element.closest(GRAPHIC)) return true;
  return boxPaints(getComputedStyle(element))
    || [...element.childNodes].some((node) => node.nodeType === Node.TEXT_NODE && node.data.trim());
};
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
const shownArea = (element) => {
  if (element === page) return innerWidth * innerHeight;
  const box = element.getBoundingClientRect();
  const width = Math.min(box.right, innerWidth) - Math.max(box.left, 0);
  const height = Math.min(box.bottom, innerHeight) - Math.max(box.top, 0);
  return width > 0 && height > 0 ? width * height : 0;
};
const scrollers = () => deep("*").filter((element) => element !== page && scrolls(element))
  .sort((a, b) => shownArea(b) - shownArea(a));
const choose = () => {
  const inner = scrollers().filter((element) => shownArea(element) > 0);
  const outermost = inner.filter((element) =>
    !inner.some((other) => other !== element && other.contains(element)));
  const boxes = page.scrollHeight > visualViewport.height + 1 ? [page, ...outermost] : outermost;
  if (!boxes.length) return page;
  return boxes.reduce((best, box) => (shownArea(box) > shownArea(best) ? box : best));
};
const SCROLLER = Symbol.for("software-engineering.look.scroller");
const scroller = () => {
  const kept = globalThis[SCROLLER];
  if (!kept || !kept.isConnected) globalThis[SCROLLER] = choose();
  return globalThis[SCROLLER];
};
const chooseAgain = () => {
  const before = globalThis[SCROLLER];
  globalThis[SCROLLER] = choose();
  return before !== undefined && before !== globalThis[SCROLLER];
};
const pause = (ms) => new Promise((done) => setTimeout(done, ms));
const animationsEnded = () => {
  const ending = document.getAnimations().filter((animation) => animation.effect
    && animation.effect.getComputedTiming().endTime !== Infinity);
  const ended = Promise.all(ending.map((animation) => animation.finished.catch(() => null)));
  return Promise.race([ended, pause(ANIMATIONS_WAIT_MS)]);
};
"""


def _question(body: str) -> str:
    """A script the page evaluates: `body`, with the helpers it may call."""
    return f"(() => {{\n{_STANDINGS}\n{_HELPERS}\n{body}\n}})()"


def _js(value: object) -> str:
    return json.dumps(value)


def _same_candidate(candidate: Candidate) -> str:
    """The expression that finds `candidate` again: the element first found by its name, kept
    while it stays on the page, so words the mouse changes on it do not lose it."""
    return f"sameCandidate({_js(candidate.name)}, {_js(candidate.link)}, {candidate.nth})"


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
        standing: standing(element),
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
    answers how it stands, `SHOWN`, `HIDDEN` or `CLIPPED`, or `OUTSIDE` where it shows but lies
    wholly outside the window; or null where it is not found."""
    return _question(f"""
  const element = {_same_candidate(candidate)};
  if (!element) return null;
  element.scrollIntoView({{ block: "center", inline: "center", behavior: "instant" }});
  const stands = standing(element);
  return stands === SHOWN && !inWindow(element).length ? OUTSIDE : stands;
""")


def place(candidate: Candidate) -> str:
    """The script that finds where `candidate` is pressed, in the window: the middle of what
    the boxes around it leave of it, where that lies inside the window. Where something else is
    hit there, the candidate is hidden where it is transparent, takes no press or is cut away
    by a clip-path; covered only where something over it there paints; and otherwise, the look
    cannot tell whether it shows."""
    return _question(f"""
  const element = {_same_candidate(candidate)};
  if (!element) return {{ found: false }};
  const stands = standing(element);
  if (stands === HIDDEN) return {{ found: true, hidden: true }};
  if (stands === CLIPPED) return {{ found: true, clipped: true }};
  const view = visualViewport;
  for (const {{ left, right, top, bottom }} of inWindow(element)) {{
    const x = (left + right) / 2, y = (top + bottom) / 2;
    const at = {{ found: true, inside: true, x: x - view.offsetLeft, y: y - view.offsetTop }};
    const hit = hitAt(x, y);
    if (hit !== null && partOf(hit, element)) return at;
    if (transparent(element) || takesNoPress(element)) return {{ found: true, hidden: true }};
    const all = allAt(x, y);
    const under = all.findIndex((node) => partOf(node, element));
    if (under < 0) {{
      if (cutByClipPath(element)) return {{ found: true, hidden: true }};
      return {{ found: true, unsure: `the page gives no press to it there, and ${{describe(hit)}}`
        + " lies there" }};
    }}
    const over = all.slice(0, under).find((node) => painted(node, partOf(element, node)));
    if (over === undefined) {{
      return {{ found: true, unsure: `${{describe(hit)}} lies over it and paints nothing there` }};
    }}
    return {{ ...at, covered: describe(over) }};
  }}
  return {{ found: true, inside: false }};
""")


def came_to_rest(candidate: Candidate) -> str:
    """The script that waits for `candidate` to come to rest: for each animation of the page
    that ends, then until its box stays put over two readings `STILL_MS` apart, at most
    `ANIMATIONS_WAIT_MS` for each. It answers whether it came to rest, or null where it is not
    found."""
    return _question(f"""
  const element = {_same_candidate(candidate)};
  if (!element) return null;
  const box = () => {{
    const {{ left, top, width, height }} = element.getBoundingClientRect();
    return [left, top, width, height].join(",");
  }};
  return animationsEnded().then(async () => {{
    const until = Date.now() + ANIMATIONS_WAIT_MS;
    let last = box();
    do {{
      await pause(STILL_MS);
      const now = box();
      if (now === last) return true;
      last = now;
    }} while (Date.now() < until);
    return false;
  }});
""")


def recentre(candidate: Candidate) -> str:
    """The script that scrolls `candidate` into the window's middle again, once it has come to
    rest, and answers whether that scroll moved it, or false where it is not found."""
    return _question(f"""
  const element = {_same_candidate(candidate)};
  if (!element) return false;
  const before = element.getBoundingClientRect();
  element.scrollIntoView({{ block: "center", inline: "center", behavior: "instant" }});
  const after = element.getBoundingClientRect();
  return before.left !== after.left || before.top !== after.top;
""")


def lands(candidate: Candidate, x: float, y: float) -> str:
    """The script that answers whether a press at `x`, `y` in the window, as `place` gives
    them, lands on `candidate`."""
    return _question(f"""
  const element = {_same_candidate(candidate)};
  if (!element) return false;
  const hit = hitAt({x} + visualViewport.offsetLeft, {y} + visualViewport.offsetTop);
  return hit !== null && partOf(hit, element);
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

#: Waits for each animation that ends, at most `ANIMATIONS_WAIT_MS`, so a part a press slides
#: in is read where it comes to rest.
ANIMATIONS_DONE = _question("""
  return animationsEnded().then(() => true);
""")

#: What scrolls the page, as last chosen, and each other box that scrolls and fills at least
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

#: Chooses again what scrolls the page, and answers whether the choice changed, how far what
#: scrolls it now reaches, and how much of it shows at once.
REACH = _question("""
  const changed = chooseAgain();
  const chosen = scroller();
  return {
    changed,
    page: chosen.scrollHeight,
    window: chosen === page ? visualViewport.height : chosen.clientHeight,
  };
""")


def scroll_to(top: float) -> str:
    """The script that scrolls what scrolls the page, as last chosen, to `top`."""
    return _question(f"""
  const chosen = scroller();
  if (chosen === page) window.scrollTo({{ top: {top}, left: 0, behavior: "instant" }});
  else chosen.scrollTo({{ top: {top}, left: 0, behavior: "instant" }});
  return true;
""")


@dataclass(frozen=True)
class Candidate:
    """A button or a link on the page, found again by its `name`, its `link` and `nth`, its
    place among those that share both, with how it stands: `SHOWN`, `HIDDEN` or `CLIPPED`."""

    name: str
    link: str | None
    nth: int
    standing: str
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
    """Where a candidate is pressed: `found` on the page, left no more than a pixel across by
    the boxes around it where `clipped`, not showing where `hidden`, `inside` the window, at
    `x`, `y`, and what covers it, if anything. Where the look cannot tell whether it shows,
    `unsure` says why."""

    found: bool
    clipped: bool = False
    hidden: bool = False
    inside: bool = False
    x: float = 0.0
    y: float = 0.0
    covered: str | None = None
    unsure: str | None = None


@dataclass(frozen=True)
class Reach:
    """Whether what scrolls the page `changed` when chosen again, how far it reaches, `page`,
    and how much of it shows at once, `window`, in pixels."""

    changed: bool
    page: float
    window: float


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
            str(item["standing"]),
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
    if answer.get("unsure"):
        return Place(found=True, unsure=str(answer["unsure"]))
    if not answer.get("inside"):
        return Place(found=True, inside=False)
    return Place(
        True, inside=True, x=float(answer["x"]), y=float(answer["y"]), covered=answer.get("covered")
    )


def read_reach(answer: Mapping[str, Any]) -> Reach:
    return Reach(bool(answer["changed"]), float(answer["page"]), float(answer["window"]))


def read_state(answer: Mapping[str, Any]) -> State:
    return State(str(answer["content"]), str(answer["scroll"]))


def read_scroller(answer: Mapping[str, Any]) -> Scroller:
    return Scroller(answer.get("inner"), tuple(str(other) for other in answer["others"]))
