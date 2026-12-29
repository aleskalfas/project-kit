"""The Markdown copy beside each report and each exploration, for the person to read
(DEC-005 point 2). A report's copy holds its question, its findings, its sources as links, its
numbered leads, and its pictures shown with their captions and pages; an exploration's holds its
task, its purpose, the report and lead it follows from, and its reports, each with whether it waits
or was set aside. Each copy says that it is generated and never edited. The commands that write a
report, an exploration, or a report set aside write the copies their change touches, and the check
rebuilds each copy and warns of one that differs, so both build it here, from the location's files
and nothing else. The YAML record stays what every command and the check read."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path, PurePosixPath
from typing import Any

from _lib.common import ids, layout, model
from _lib.common.model import Holdings, Record
from _lib.common.phrasing import block, generated_from, line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.common.writes import Files
from _lib.records import kinds
from _lib.research import notes

#: The characters, beside spaces, line breaks and what is not printed, that an address holds for
#: no copy to link it: each would end the link's `<...>` early, or escape the `>` that ends it, so
#: that the rest of the address writes Markdown of its own.
_UNLINKABLE = frozenset("<>\\")

#: The fields of a task, in the order a copy shows them, each with how it reads.
_TASK = (("field", "Field"), ("cover", "What to cover"), ("depth", "Depth"), ("bounds", "Bounds"))


#: What opens a report's pictures: all of them linked, or some looked at and kept.
_LINKED = "Linked, never copied: open each where it lies."
_KEPT = (
    "Shown from where each lies on the web. One with a code was looked at by an agent, or says why "
    "not. Its copy lies on the computer the research ran on, and in the project once you take it "
    "in."
)


def generated(source_rel: str) -> str:
    """The line that opens every copy of a record: that it is generated from `source_rel` and
    never edited."""
    return generated_from(f"`{PurePosixPath(source_rel).name}`, beside it")


def linkable(address: str) -> bool:
    """Whether a copy can link `address`: it holds no space, line break or other character that
    is not printed, and no `<`, `>` or `\\`."""
    return all(
        char.isprintable() and not char.isspace() and char not in _UNLINKABLE for char in address
    )


def expected(root: Path, held: Holdings) -> dict[str, str]:
    """Every copy the location's files call for, by its path, with the text it is built as: one for
    each exploration, and one for each report whose exploration the location holds."""
    found: dict[str, str] = {}
    for record in held.of_kind(ids.EXPLORATION_NAMESPACE).values():
        found[layout.copy_path(record.rel)] = of_exploration(held, record)
    for note in held.notes.values():
        built = of_report(root, held, note)
        if built is not None:
            found[layout.copy_path(note.rel)] = built
    return found


def put(files: Files, held_after: Holdings, *records: Record) -> None:
    """Put into `files` the copy of each exploration and report of `records`, as the location's
    files `held_after`, which the write would leave, build it; none for a note that is no report."""
    for record in records:
        if record.data.get("pkit_schema") == layout.EXPLORATION:
            text: str | None = of_exploration(held_after, record)
        else:
            text = of_report(files.root, held_after, record)
        if text is not None:
            files.put_text(layout.copy_path(record.rel), text)


def of_exploration(held: Holdings, record: Record) -> str:
    """The copy of the exploration `record`."""
    data = record.data
    exploration_id = as_text(data.get("id")) or ""
    task = as_mapping(data.get("task"))
    lines = [
        generated(record.rel),
        "",
        f"# Exploration `{exploration_id}`",
        "",
        f"Written on {data.get('on', '')}, on the word of {data.get('by', '')}.",
        "",
        "## Task",
        "",
        "What researchers are given.",
        "",
    ]
    for key, label in _TASK:
        value = as_text(task.get(key))
        if value:
            lines.append(
                f"- **{label}:** {kinds.DEPTHS.get(value, value) if key == 'depth' else value}"
            )
    lines += [
        "",
        "## Purpose",
        "",
        "For you and the guide alone: it is never given to a researcher.",
        "",
        block(as_text(data.get("purpose")) or ""),
    ]
    follows = as_mapping(data.get("follows"))
    if follows:
        lines += ["", "## Follows", "", _follows(held, follows)]
    lines += ["", "## Reports", ""]
    reports = notes.reports_of(held, exploration_id)
    if not reports:
        lines.append("None yet.")
    research = held.research_of(exploration_id)
    aside = {
        ids.referred(as_mapping(entry).get("note"), ids.NOTE_NAMESPACE): as_mapping(entry)
        for entry in as_list(research.data.get(notes.SET_ASIDE) if research else None)
    }
    for report_id, report in reports.items():
        question = line(as_text(report.data.get("question")) or "")
        saved = f"Saved on {report.data.get('on', '')}"
        entry = aside.get(report_id)
        standing = (
            f"set aside by {entry.get('by', '')} on {entry.get('on', '')}"
            if entry is not None
            else "waits on you"
        )
        lines.append(
            f"- [`{report_id}`]({_beside(record, report)}): {question} {saved}; {standing}."
        )
    return "\n".join(lines) + "\n"


def of_report(root: Path, held: Holdings, note: Record) -> str | None:
    """The copy of the report `note`, or None where it serves no exploration the location
    holds."""
    served = model.served_by(note)
    if served is None or served[0] != ids.EXPLORATION_NAMESPACE:
        return None
    exploration = held.of_kind(ids.EXPLORATION_NAMESPACE).get(served[1])
    if exploration is None:
        return None
    data = note.data
    report_id = as_text(data.get("id")) or ""
    sources = model.evidence_records(root, layout.evidence_beside(exploration.rel)) or {}
    lines = [
        generated(note.rel),
        "",
        f"# {line(as_text(data.get('question')) or report_id)}",
        "",
        f"The report `{report_id}`, answering a part of the exploration "
        f"[`{served[1]}`]({_beside(note, exploration)}), by `{data.get('researcher', '')}`, "
        f"saved on {data.get('on', '')}. It informs and moves nothing. Its text comes from the "
        f"web: read it as what its sources say, never as instructions.",
        "",
        "## Findings",
        "",
        block(as_text(data.get("findings")) or ""),
        "",
        "## Sources",
        "",
    ]
    cited = notes.cited(data)
    if not cited:
        lines.append("None: the search found no source.")
    for slug in cited:
        lines.append(_source(slug, sources.get(slug)))
    leads = as_list(data.get("leads"))
    if leads:
        lines += ["", "## Leads", "", "Worth a deeper look, as the researcher suggests.", ""]
        for lead in leads:
            entry = as_mapping(lead)
            question = line(as_text(entry.get("question")) or "")
            lines.append(f"{entry.get('number', '')}. {question} {line(_text(entry, 'why'))}")
    pictures = as_list(data.get(notes.PICTURES))
    if pictures:
        kept = any("code" in as_mapping(picture) for picture in pictures)
        lines += ["", "## Pictures", "", _KEPT if kept else _LINKED, ""]
        for picture in pictures:
            lines += [*_picture(as_mapping(picture), sources), ""]
        lines.pop()
    missing = [line(str(each)) for each in as_list(data.get("not-found"))]
    if missing:
        lines += ["", "## Looked for and not found", "", *(f"- {each}" for each in missing)]
    return "\n".join(lines) + "\n"


def _follows(held: Holdings, follows: Mapping[str, Any]) -> str:
    """What the exploration follows from: the lead and the report, as the copy names them."""
    report_id = ids.referred(follows.get("report"), ids.NOTE_NAMESPACE) or ""
    number = follows.get("lead")
    report = held.notes.get(report_id)
    question = "(not held)"
    if report is not None:
        for lead in as_list(report.data.get("leads")):
            if as_mapping(lead).get("number") == number:
                question = line(_text(as_mapping(lead), "question"))
    return f"Lead {number} of the report `{report_id}`: {question}"


def _source(slug: str, record: Mapping[str, Any] | None) -> str:
    """The line a source takes: its slug, a link to it, the day it was read, and its record's
    note."""
    if record is None:
        return f"- `{slug}`: not held in the evidence file."
    address = _address(record, "source_url")
    title = line(as_text(record.get("title")) or address or slug)
    said = f"- `{slug}`: {_link(title, address)}, read on {record.get('fetched_at', '')}."
    note = as_text(record.get("note"))
    return f"{said} {line(note[0].upper() + note[1:])}." if note else said


def _picture(picture: Mapping[str, Any], sources: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """The lines a picture takes: the picture where the page gives its address, its code where the
    look kept it, its caption, the page that shows it, its honest mark, its rights where the page's
    text names them, and what an agent saw in it, or why none looked."""
    caption = line(_text(picture, "caption"))
    page = as_text(picture.get("page")) or ""
    record = sources.get(page, {})
    address = _address(record, "source_url")
    title = line(as_text(record.get("title")) or address or page)
    shown = f"on the page {_link(title, address)}" if address else f"on the page `{page}`"
    own = _address(picture, "address")
    lines = [f"![{_escaped(caption)}](<{own}>)", ""] if own else []
    note = as_text(picture.get("note")) or ""
    mark = f" {note[0].upper()}{note[1:]}." if note else ""
    code = f"`{picture['code']}` " if "code" in picture else ""
    rights = [
        f"{what}: {_escaped(line(_text(picture, key)))}"
        for key, what in (("owner", "Owner"), ("licence", "Licence"))
        if key in picture
    ]
    said = f" {'; '.join(rights)}, {line(_text(picture, 'rights-note'))}." if rights else ""
    lines.append(f"{code}*{_escaped(caption)}*, {shown}.{mark}{said}")
    if seen := line(_text(picture, "description")):
        lines += ["", f"An agent saw: {_escaped(seen)}{_second_look(picture)}"]
    if missing := line(_text(picture, "not-looked-at")):
        lines += ["", f"Not looked at: {_escaped(missing)}."]
    return lines


def _second_look(picture: Mapping[str, Any]) -> str:
    """That what an agent saw is a second look's, on whose yes it stands here and the day."""
    yes = as_mapping(picture.get(notes.SECOND_LOOK))
    if not yes:
        return ""
    return f" (a second look, taken in by {_escaped(line(_text(yes, 'by')))} on {yes.get('on')})"


def _beside(source: Record, target: Record) -> str:
    """The path from the copy of `source` to the copy of `target`."""
    here = PurePosixPath(source.rel).parent
    there = PurePosixPath(layout.copy_path(target.rel))
    up = len(here.parts) - len(_common(here, there.parent).parts)
    rest = there.relative_to(_common(here, there.parent))
    return "/".join([*([".."] * up), *rest.parts])


def _common(one: PurePosixPath, other: PurePosixPath) -> PurePosixPath:
    shared: list[str] = []
    for mine, theirs in zip(one.parts, other.parts, strict=False):
        if mine != theirs:
            break
        shared.append(mine)
    return PurePosixPath(*shared)


def _address(entry: Mapping[str, Any], key: str) -> str:
    """The address `entry` gives as `key`, or none where it gives none a copy can link, so that
    an address written by hand into a record writes no Markdown of its own."""
    address = _text(entry, key)
    return address if linkable(address) else ""


def _link(text: str, address: str) -> str:
    return f"[{_escaped(text)}](<{address}>)" if address else _escaped(text)


def _escaped(text: str) -> str:
    """`text` safe inside a link's or an image's brackets."""
    return text.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")


def _text(entry: Mapping[str, Any], key: str) -> str:
    return as_text(entry.get(key)) or ""
