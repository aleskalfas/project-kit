"""The three files of a variant's specification, each written from the same content model
(lean-business DEC-007 point 2, "Three files of one content").

- **The file for commands** (`Handed.document`, `.json`), the specification's only contract
  with a machine reader: its own `schema_version`, raised by a change that would break a
  reader and left by an added field; the capability and the kind of file it is; the idea,
  the variant, the version, who handed it over and when; the fingerprint of the hand-off it
  holds; what changed; and the specification's content. It names no schema of the
  capability's, so no validation reads it as an idea's file. The README lists its fields.
- **The readable document** (`.md`) and **the page that prints** (`.html`), both laid out
  from one list of sections (`sections`), so every form of one version says the same. Each
  opens with the version, the day and the person, the hand-off's purpose, and a line saying
  the command wrote it and that a change belongs in the idea. Each open assumption says what
  the first build needs, or that it is not yet said (DEC-008 point 5). Their layout is for
  reading and is promised to no one.
- **The page loads nothing.** Its style is inline, a content security policy that allows
  no source keeps any resource from loading, every text in it is escaped, and a source is
  a link, never a resource the page loads, and a link only where its address is the web's.

Each file is named by the idea, the variant and the version (`layout.hand_off_stem`), so a
copy taken out of the folder still says what it specifies and which version it holds.
"""

from __future__ import annotations

import html
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from _lib import first_build, grid, handoff_purpose, layout
from _lib.fingerprint import Fingerprint
from _lib.handoff_changes import Changes
from _lib.reading import as_list, as_mapping
from _lib.root import CAPABILITY

#: The version of the `.json` file's fields, the contract with a reader.
SCHEMA_VERSION = 1

#: The kind of file the `.json` file says it is.
KIND = "hand-off-specification"

#: The specification's files, by their suffix.
MARKDOWN = ".md"
JSON = ".json"
PAGE = ".html"
SUFFIXES = (MARKDOWN, JSON, PAGE)

#: The schemes of an address the page links to.
LINKED = ("https://", "http://")

#: The line the readable files open with, after their heading.
WRITTEN_BY = (
    "Written by `pkit lean hand-off` from the idea's files. A change belongs in the idea, "
    "through `pkit lean`, never in this file: the next hand-off writes it anew."
)

#: The page's style, inline: nothing is loaded, and it prints on a page of its own.
STYLE = """
body { font-family: Georgia, serif; line-height: 1.45; max-width: 46rem; margin: 2rem auto;
  padding: 0 1rem; color: #111; }
h1 { font-size: 1.6rem; margin-bottom: 0.2rem; }
h2 { font-size: 1.15rem; margin-top: 1.6rem; border-bottom: 1px solid #999; }
p.heading { font-weight: bold; margin-top: 0; }
p.note { font-style: italic; color: #444; }
ul { padding-left: 1.2rem; }
li.depth-1 { margin-left: 1.2rem; }
li.depth-2 { margin-left: 2.4rem; }
blockquote { margin: 0.2rem 0 0.4rem 1.2rem; color: #333; }
code { font-family: Menlo, monospace; font-size: 0.9em; }
@media print {
  body { margin: 0; max-width: none; font-size: 10.5pt; }
  h2 { page-break-after: avoid; }
  li, blockquote { page-break-inside: avoid; }
  a { color: inherit; }
  a::after { content: " (" attr(href) ")"; font-size: 0.85em; }
}
""".strip()


# --- the file for commands ------------------------------------------------------------------


@dataclass(frozen=True)
class Handed:
    """One version of a variant's specification, as its files write it: the idea, the
    variant, the version, the day and who handed it over, the fingerprint, what changed, and
    the content."""

    idea: str
    variant: str
    version: int
    day: str
    by: str
    taken: Fingerprint
    changes: Changes
    content: Mapping[str, Any]

    @property
    def stem(self) -> str:
        return layout.hand_off_stem(self.variant, self.version)

    @property
    def heading(self) -> str:
        return f"version {self.version}, handed over {self.day} by {self.by}"

    @property
    def purpose(self) -> str:
        """The hand-off's purpose, in words."""
        return handoff_purpose.words(self.content.get("purpose"))

    def document(self) -> dict[str, Any]:
        """The `.json` file's fields."""
        return {
            "schema_version": SCHEMA_VERSION,
            "capability": CAPABILITY,
            "kind": KIND,
            "idea": self.idea,
            "variant": self.variant,
            "version": self.version,
            "handed_over": {"day": self.day, "by": self.by},
            "fingerprint": self.taken.as_data(),
            "changes": self.changes.as_data(),
            "specification": dict(self.content),
        }

    def texts(self) -> dict[str, str]:
        """Each file's name, with its text."""
        laid = sections(self)
        return {
            f"{self.stem}{MARKDOWN}": markdown(self, laid),
            f"{self.stem}{JSON}": json.dumps(self.document(), indent=2, ensure_ascii=False) + "\n",
            f"{self.stem}{PAGE}": page(self, laid),
        }


def whose(data: object) -> str | None:
    """The variant a specification's `.json` file names, where `data` is one; `""` where it
    is one that names none; None where it is no specification's file."""
    held = as_mapping(data)
    if held.get("capability") != CAPABILITY or held.get("kind") != KIND:
        return None
    named = held.get("variant")
    return named if isinstance(named, str) else ""


def version_of(data: object) -> int | None:
    """The version a specification's `.json` file holds, or None where it gives none."""
    held = as_mapping(data).get("version")
    return held if isinstance(held, int) and not isinstance(held, bool) and held >= 1 else None


# --- the sections both readable files lay out -----------------------------------------------


@dataclass(frozen=True)
class Item:
    """A line of a section: its words, how deep it lies, a web address it links to, and
    whether it quotes a source."""

    text: str
    depth: int = 0
    link: str | None = None
    quote: bool = False


@dataclass
class Section:
    title: str
    items: list[Item] = field(default_factory=list)

    def add(self, text: str, depth: int = 0, *, link: str | None = None) -> None:
        self.items.append(Item(text, depth, link))

    def quote(self, text: str, depth: int) -> None:
        self.items.append(Item(text, depth, quote=True))


def _said(value: object) -> str:
    """A stored value in words: a mapping's keys with their values, a list's items, a missing
    value as none."""
    if value is None:
        return "none"
    if isinstance(value, Mapping):
        return "; ".join(f"{key}: {_said(item)}" for key, item in value.items() if item is not None)
    if isinstance(value, list):
        return ", ".join(_said(item) for item in value) if value else "none"
    return str(value)


def _code(value: object) -> str:
    return f"`{value}`" if value is not None else "one that cannot be read"


def sections(handed: Handed) -> list[Section]:
    """The sections of the readable files, in order."""
    content = handed.content
    changed = Section(handed.changes.heading())
    for line in handed.changes.lines():
        changed.add(line)
    return [
        changed,
        _standing(content),
        _goal(content),
        _for_whom(content),
        _canvas(content),
        _verdicts(content),
        _assumptions(content),
        _experiments(content),
        _cycles(content),
        _research(content),
        _findings(content),
        _unproven(content),
    ]


def _standing(content: Mapping[str, Any]) -> Section:
    variant = as_mapping(content.get("variant"))
    out = Section("Where it stands")
    state = variant.get("state") or f"cannot be told: {variant.get('why')}"
    out.add(f"At the desk: {state}")
    if variant.get("stale"):
        out.add(f"Gone stale since judged: {_said(variant.get('stale'))}")
    out.add(f"Archetype: {_said(variant.get('archetype'))}")
    if variant.get("sides"):
        out.add(f"Sides: {_said(variant.get('sides'))}")
    if variant.get("comes_from"):
        out.add(f"Comes from: {_code(variant.get('comes_from'))}")
    out.add(f"Authors: {_said(variant.get('authors'))}")
    if variant.get("outcome") is not None:
        out.add(f"Outcome: {_said(variant.get('outcome'))}")
    return out


def _goal(content: Mapping[str, Any]) -> Section:
    goal = content.get("goal")
    out = Section("The goal")
    if not isinstance(goal, Mapping):
        out.add("The idea has no goal yet.")
        return out
    out.add(
        f"{_said(goal.get('revenue'))} {_said(goal.get('currency'))} a {_said(goal.get('per'))}, "
        f"within {_said(goal.get('years'))} years"
    )
    return out


def _entry(entry: Mapping[str, Any]) -> str:
    links = {key: value for key, value in entry.items() if key not in ("id", "text")}
    linked = f" ({_said(links)})" if links else ""
    return f"{entry.get('text')} {_code(entry.get('id'))}{linked}"


def _boxes(content: Mapping[str, Any]) -> Mapping[str, Any]:
    return as_mapping(as_mapping(content.get("canvas")).get("boxes"))


def _for_whom(content: Mapping[str, Any]) -> Section:
    out = Section("Who it is for")
    boxes = _boxes(content)
    for box in ("customer-segments", "early-adopters"):
        out.add(grid.HEADINGS[box])
        entries = [as_mapping(entry) for entry in as_list(boxes.get(box))]
        for entry in entries:
            out.add(_entry(entry), 1)
        if not entries:
            out.add("none yet", 1)
    return out


def _canvas(content: Mapping[str, Any]) -> Section:
    out = Section("The canvas")
    canvas = as_mapping(content.get("canvas"))
    for box, entries in _boxes(content).items():
        out.add(grid.HEADINGS.get(box, box))
        for entry in as_list(entries):
            out.add(_entry(as_mapping(entry)), 1)
    out.add(f"The estimate's inputs: {_said(canvas.get('viability'))}")
    out.add(f"The traction target: {_said(canvas.get('traction'))}")
    return out


def _verdicts(content: Mapping[str, Any]) -> Section:
    out = Section("The desk verdicts")
    for verdict in as_list(content.get("verdicts")):
        held = as_mapping(verdict)
        note = f": {held.get('note')}" if held.get("note") else ""
        stale = " (stale: what it judged changed since)" if held.get("stale") else ""
        out.add(
            f"{held.get('step')}: {held.get('answer')}{note}, by {held.get('by')} on "
            f"{held.get('when')}{stale}"
        )
    if not out.items:
        out.add("No step is judged yet.")
    return out


def _assumptions(content: Mapping[str, Any]) -> Section:
    out = Section("The assumptions, the riskiest first")
    for assumption in as_list(content.get("assumptions")):
        held = as_mapping(assumption)
        rank = held.get("rank") if held.get("rank") is not None else "unranked"
        out.add(
            f"{rank}. {held.get('statement')} {_code(held.get('id'))}: {_said(held.get('outcome'))}"
        )
        out.add(f"kind: {_said(held.get('kind'))}; from {_said(held.get('source'))}", 1)
        tested = held.get("tested_by")
        out.add(f"tested by: {_said(tested)}" if tested else "tested by no experiment yet", 1)
        if "first_build" in held:
            needs = first_build.words(held.get("first_build"))
            out.add(f"what the first build needs: {needs}", 1)
    if not out.items:
        out.add("No assumption is listed yet.")
    return out


def _experiments(content: Mapping[str, Any]) -> Section:
    out = Section("The experiments and their decisions")
    for experiment in as_list(content.get("experiments")):
        held = as_mapping(experiment)
        out.add(
            f"{_code(held.get('id'))}, {_said(held.get('kind'))}, tests "
            f"{_code(held.get('assumption'))} in {_code(held.get('cycle'))}"
        )
        for key, value in as_mapping(held.get("fields")).items():
            out.add(f"{key}: {_said(value)}", 1)
        if held.get("withheld"):
            out.add(
                "its bar and its estimates are withheld while an estimate waits, so no one "
                "estimates after reading another's guess",
                1,
            )
        elif held.get("expected") is not None:
            out.add(f"what it expects, in words: {held.get('expected')}", 1)
        declared = held.get("declared")
        out.add(f"declared: {_said(declared)}" if declared else "a draft, not declared", 1)
        for key in ("stopped", "result", "decision"):
            if held.get(key) is not None:
                out.add(f"{key}: {_said(held.get(key))}", 1)
        if held.get("outcome") is not None:
            out.add(f"its result works out to: {held.get('outcome')}", 1)
    if not out.items:
        out.add("No experiment tests the variant yet.")
    return out


def _cycles(content: Mapping[str, Any]) -> Section:
    out = Section("The cycles that explore it")
    for cycle in as_list(content.get("cycles")):
        held = as_mapping(cycle)
        window = as_mapping(held.get("window"))
        out.add(
            f"{_code(held.get('id'))}: {_said(held.get('objective'))}; planned from "
            f"{_said(window.get('start'))} for {_said(window.get('days'))} days"
        )
        for result in as_list(held.get("key_results")):
            out.add(f"key result: {_said(result)}", 1)
        if held.get("constraint") is not None:
            out.add(f"constraint: {_said(held.get('constraint'))}", 1)
        for suspension in as_list(held.get("suspensions")):
            out.add(f"suspended: {_said(suspension)}", 1)
        review = held.get("review")
        out.add(f"review: {_said(review)}" if review is not None else "not reviewed yet", 1)
    if not out.items:
        out.add("No cycle explores the variant yet.")
    return out


def _research(content: Mapping[str, Any]) -> Section:
    out = Section("Research, which informs and never validates")
    for note in as_list(content.get("research")):
        held = as_mapping(note)
        out.add(f"{held.get('question')} {_code(held.get('id'))}, saved on {held.get('when')}")
        if held.get("withheld"):
            out.add(
                "its findings and sources are withheld while an estimate waits, so no one "
                "estimates after reading them",
                1,
            )
            continue
        if held.get("findings") is not None:
            out.quote(str(held.get("findings")).strip(), 1)
        for source in as_list(held.get("sources")):
            record = as_mapping(source)
            address = record.get("source_url")
            link = address if isinstance(address, str) and address.startswith(LINKED) else None
            out.add(
                f"[ev:{record.get('id')}] {_said(address)}, read on "
                f"{_said(record.get('fetched_at'))}",
                1,
                link=link,
            )
            if record.get("excerpt") is not None:
                out.quote(str(record.get("excerpt")).strip(), 2)
            if record.get("note") is not None:
                out.add(f"note: {record.get('note')}", 2)
    if not out.items:
        out.add("No research note is saved on the idea.")
    return out


def _findings(content: Mapping[str, Any]) -> Section:
    out = Section("The check's findings")
    for finding in as_list(content.get("findings")):
        held = as_mapping(finding)
        out.add(
            f"{held.get('severity')} [{held.get('label')}] {held.get('location')}: "
            f"{held.get('message')}"
        )
    if not out.items:
        out.add("The check finds nothing on the variant.")
    return out


def _unproven(content: Mapping[str, Any]) -> Section:
    out = Section("What is still unproven, the riskiest first")
    for assumption in as_list(content.get("unproven")):
        out.add(_code(assumption))
    if not out.items:
        out.add("Every assumption is supported or refuted.")
    else:
        out.add("The first build is built to test these, the riskiest first, as each says above.")
    return out


# --- the readable document ------------------------------------------------------------------


def _md(text: str) -> str:
    """Text for the readable document, with what would start a tag written as an entity, so
    no text from the web becomes markup where the document is shown."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def markdown(handed: Handed, laid: Sequence[Section]) -> str:
    """The readable document."""
    out = [
        f"# `{handed.variant}`: {_md(handed.heading)}",
        "",
        f"The specification of `{handed.variant}`, of the idea `{handed.idea}`.",
        "",
        f"**{_md(handed.purpose)}**",
        "",
        f"_{WRITTEN_BY}_",
    ]
    for section in laid:
        out.extend(["", f"## {section.title}", ""])
        for item in section.items:
            indent = "  " * item.depth
            if item.quote:
                out.extend(f"{indent}  > {_md(line)}" for line in item.text.splitlines())
                continue
            words = _md(item.text)
            if item.link is not None:
                words = f"{words} ([source]({item.link.replace(')', '%29').replace(' ', '%20')}))"
            out.append(f"{indent}- {words}")
    out.extend(["", "---", "", _md(str(handed.content.get("credit") or grid.CREDIT)), ""])
    return "\n".join(out)


# --- the page that prints -------------------------------------------------------------------


def _e(text: str) -> str:
    return html.escape(text, quote=True)


def page(handed: Handed, laid: Sequence[Section]) -> str:
    """The page that prints, self-contained."""
    title = f"{handed.variant}: {handed.heading}"
    out = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; '
        "style-src 'unsafe-inline'\">",
        '<meta name="referrer" content="no-referrer">',
        f"<title>{_e(title)}</title>",
        f"<style>\n{STYLE}\n</style>",
        "</head>",
        "<body>",
        "<main>",
        f"<h1>{_e(title)}</h1>",
        f'<p class="heading">The specification of {_e(handed.variant)}, of the idea '
        f"{_e(handed.idea)}.</p>",
        f'<p class="heading">{_e(handed.purpose)}</p>',
        f'<p class="note">{_e(WRITTEN_BY)}</p>',
    ]
    for section in laid:
        out.append(f"<h2>{_e(section.title)}</h2>")
        out.append("<ul>")
        for item in section.items:
            if item.quote:
                quoted = "<br>".join(_e(line) for line in item.text.splitlines())
                out.append(f'<li class="depth-{item.depth}"><blockquote>{quoted}</blockquote></li>')
                continue
            words = _e(item.text)
            if item.link is not None:
                words = f'{words} <a href="{_e(item.link)}" rel="noopener noreferrer">source</a>'
            out.append(f'<li class="depth-{item.depth}">{words}</li>')
        out.append("</ul>")
    credit = str(handed.content.get("credit") or grid.CREDIT)
    out.extend([f"<footer><p>{_e(credit)}</p></footer>", "</main>", "</body>", "</html>", ""])
    return "\n".join(out)
