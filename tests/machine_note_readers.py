"""Each reader of a machine-read note, frozen as it was before its move onto the
library ([pkit:ADR-119] point 6).

A reader takes a text and gives its answer on it, in three forms:

- ``frozen``: the reader's own pattern and rules, copied as they stood. ADR-119
  keeps the copy here as the oracle of the reader's move, so it is never brought
  up to date with the reader.
- ``library``: the same answer, told from what the library parses.
- ``live``: the capability's reader as it stands, which shows that the copy is a
  faithful one, and later that the reader's move kept its answers.

``covers`` names the registry's readers that read by the pattern.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import unquote

SCRIPTS = Path(__file__).resolve().parents[1] / ".pkit/capabilities/project-management/scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from _lib import (  # noqa: E402
    agent_verdicts,
    audit_log,
    clashes,
    comment,
    containment,
    friction_answers,
    hooks,
    idle_gate,
    instance_ownership,
    judged_blocks,
    provenance,
    state_issues,
)
from _lib.body_rules import lines_outside_fences  # noqa: E402
from _lib.machine_notes import Cause, Note, Stamp, Unreadable, parse, writers  # noqa: E402

Read = Callable[[str], Any]


@dataclass(frozen=True)
class Reader:
    """One reader in its three forms, and the registry's readers it stands for."""

    name: str
    frozen: Read
    library: Read
    live: Read
    covers: tuple[str, ...]


def _alone(text: str, *kinds: str, fenced: bool = True) -> Iterator[Note]:
    """The notes of ``kinds`` alone on their lines, those in a fence among them
    unless ``fenced`` is False."""
    for note in parse(text):
        if note.kind in kinds and note.place.alone and (fenced or not note.place.fenced):
            yield note


def _holds(kind: str) -> Read:
    return lambda text: any(isinstance(n, Stamp) and n.kind == kind for n in parse(text))


_PAIR = re.compile(r"([a-z][a-z0-9_]*)=([^\s>]*)")

# ---- the audit stamp ---------------------------------------------------------------

_STAMP = re.compile(
    r"<!--\s*pkit:audit\s+v=(?P<v>[0-9]{1,6})\s+event=(?P<event>[a-z][a-z0-9-]*)"
    r"(?P<fields>(?:\s+[a-z][a-z0-9_]*=[^\s>]*)*)\s*-->"
)
_LEGACY = re.compile(
    r"<!--\s*pkit:instance-owner\s+v=1\s+event=(?P<event>[a-z]+)"
    r"\s+instance=(?P<instance>[0-9]{1,9})(?:\s+to=(?P<to>[0-9]{1,9}))?"
    r"\s+ts=(?P<ts>\S+)\s*-->"
)


def _frozen_event(body: str) -> Any:
    for line in lines_outside_fences(body):
        text = line.strip()
        match = _STAMP.fullmatch(text)
        if match:
            if int(match.group("v")) > 1:
                return None
            pairs: list[tuple[str, str]] = []
            seen: set[str] = set()
            for name, value in _PAIR.findall(match.group("fields")):
                if name not in seen:
                    seen.add(name)
                    pairs.append((name, unquote(value)))
            return match.group("event"), tuple(pairs), int(match.group("v")), False
        legacy = _LEGACY.fullmatch(text)
        if legacy:
            pairs = [("instance", legacy.group("instance"))]
            if legacy.group("to"):
                pairs.append(("to", legacy.group("to")))
            pairs.append(("ts", legacy.group("ts")))
            return legacy.group("event"), tuple(pairs), 1, True
    return None


def _library_event(body: str) -> Any:
    for note in _alone(body, "audit", fenced=False):
        if isinstance(note, Stamp):
            return note.event, note.fields, note.version, note.form == "instance-owner"
        if note.cause is Cause.LATER_VERSION:
            return None
    return None


def _live_event(body: str) -> Any:
    ev = audit_log.parse(body)
    return None if ev is None else (ev.type, ev.payload, ev.version, ev.legacy)


# ---- a state issue -----------------------------------------------------------------

_MARKER = re.compile(r"<!--\s*pkit:state-issue((?:\s+[^\s>]+)*)\s*-->")
_VIEW_BEGIN = "<!-- pkit:state-view:begin -->"
_VIEW_END = "<!-- pkit:state-view:end -->"
_HOLDER_LINE = re.compile(r"<!--\s*pkit:state-holder((?:\s+[^\s>]+)*)\s*-->")
_UNKNOWN = ("unknown", None, None, None)


def _frozen_marker(text: str) -> Any:
    for line in lines_outside_fences(text):
        match = _MARKER.fullmatch(line.strip())
        if not match:
            continue
        attrs: dict[str, str] = {}
        for token in match.group(1).split():
            name, sep, value = token.partition("=")
            if sep and name not in attrs:
                attrs[name] = unquote(value)
        version = attrs.get("v", "")
        return (
            attrs.get("kind", ""),
            attrs.get("key", ""),
            int(version) if re.fullmatch(r"[0-9]{1,6}", version) else 0,
        )
    return None


def _library_marker(text: str) -> Any:
    for note in _alone(text, "state-issue", fenced=False):
        return note.get("kind") or "", note.get("key") or "", note.version or 0
    return None


def _live_marker(text: str) -> Any:
    found = state_issues.read_marker(text)
    return None if found is None else (found.kind, found.key, found.version)


def _frozen_holder(text: str) -> Any:
    begin, end = text.find(_VIEW_BEGIN), text.find(_VIEW_END)
    if begin < 0 or end < begin:
        return _UNKNOWN
    found: Any = None
    for line in text[begin + len(_VIEW_BEGIN) : end].split("\n"):
        match = _HOLDER_LINE.fullmatch(line.strip())
        if match is None:
            continue
        if found is not None:
            return _UNKNOWN
        found = _frozen_region_holder(match.group(1))
    return found if found is not None else _UNKNOWN


def _frozen_region_holder(raw: str) -> Any:
    attrs: dict[str, str] = {}
    for token in raw.split():
        name, sep, value = token.partition("=")
        if not sep or name in attrs:
            return _UNKNOWN
        attrs[name] = unquote(value)
    if attrs.get("v") != "1":
        return _UNKNOWN
    if attrs.get("state") == "free":
        return "free", None, None, None
    take = attrs.get("take", "")
    if attrs.get("state") != "held" or not attrs.get("account") or not attrs.get("clone"):
        return _UNKNOWN
    number = int(take) if re.fullmatch(r"[0-9]{1,15}", take) else None
    return "held", attrs["account"], attrs["clone"], number


def _library_holder(text: str) -> Any:
    edges = {n.form: n.place.line for n in reversed(parse(text)) if n.kind == "state-view"}
    begin, end = edges.get("begin"), edges.get("end")
    if begin is None or end is None or end < begin:
        return _UNKNOWN
    inside = [n for n in _alone(text, "state-holder") if begin < n.place.line < end]
    if len(inside) != 1 or isinstance(inside[0], Unreadable):
        return _UNKNOWN
    (note,) = inside
    if note.get("state") == "free":
        return "free", None, None, None
    take = note.get("take") or ""
    number = int(take) if re.fullmatch(r"[0-9]{1,15}", take) else None
    return "held", note.get("account"), note.get("clone"), number


def _live_holder(text: str) -> Any:
    found = state_issues.read_region(text)
    return found.state, found.account, found.clone, found.take


# ---- the owner summary -------------------------------------------------------------

_MIRROR_BEGIN = "<!-- pkit:instance-owner-mirror:begin -->"
_MIRROR_END = "<!-- pkit:instance-owner-mirror:end -->"
_MIRROR_RE = re.compile(re.escape(_MIRROR_BEGIN) + r".*?" + re.escape(_MIRROR_END), re.DOTALL)
_SUMMARY_LINE = re.compile(r"<!--\s*pkit:owner-summary\b(?P<rest>.*?)-->")
_SUMMARY_STAMP = re.compile(r"\s+v=(?P<v>[0-9]{1,6})(?:\s+seat=(?P<seat>[^\s>]*))?\s*")


def _frozen_regions(body: str) -> Any:
    """The body with each region put out of it, or None where it holds none."""
    return _MIRROR_RE.sub("[region]", body) if _MIRROR_RE.search(body) else None


def _library_regions(body: str) -> Any:
    lines = body.splitlines(keepends=True)
    left, done, begin = "", 0, -1
    for note in parse(body):
        if note.kind != "owner-region":
            continue
        start = sum(map(len, lines[: note.place.line]))
        if note.form == "begin" and begin < 0:
            begin = body.index(_MIRROR_BEGIN, start)
        elif note.form == "end" and begin >= 0:
            left += body[done:begin] + "[region]"
            done, begin = body.index(_MIRROR_END, start) + len(_MIRROR_END), -1
    return left + body[done:] if done else None


def _live_regions(body: str) -> Any:
    written = instance_ownership.render_mirror_body(body, "[region]")
    return None if written.startswith(body) else written


def _summary(blocks: list[str | None]) -> Any:
    """What the blocks say, as the seam's reader says it of a topology whose one
    seat is `worker-1`."""
    named = tuple(seat for seat in blocks if seat)
    if None in blocks:
        return "unreadable", ()
    if len(blocks) > 1:
        return "doubled", named
    if not named:
        return "none", ()
    return ("named" if named[0] == "worker-1" else "unreadable"), named


def _frozen_summary(body: str) -> Any:
    out: list[str | None] = []
    for line in lines_outside_fences(body):
        match = _SUMMARY_LINE.fullmatch(line.strip())
        if match is None:
            continue
        stamp = _SUMMARY_STAMP.fullmatch(match.group("rest"))
        if stamp is None or int(stamp.group("v")) != 1:
            out.append(None)
        else:
            out.append(stamp.group("seat") or "")
    return _summary(out)


def _library_summary(body: str) -> Any:
    return _summary(
        [
            (note.get("seat") or "") if isinstance(note, Stamp) else None
            for note in _alone(body, "owner-summary", fenced=False)
        ]
    )


def _live_summary(body: str) -> Any:
    found = instance_ownership.read_summary(
        labels=(), body=body, place=instance_ownership.SUMMARY_DESCRIPTION, seats=("worker-1",)
    )
    return found.reading, found.seats


def _frozen_seat(description: str) -> Any:
    return "worker-1" if "(pkit:seat={seat})".format(seat="worker-1") in description else None


def _library_seat(description: str) -> Any:
    seats = [n.get("seat") for n in parse(description) if n.kind == "seat-label"]
    return "worker-1" if "worker-1" in seats else None


def _live_seat(description: str) -> Any:
    return instance_ownership.seat_of_label({"name": "seat:worker-1", "description": description})


# ---- verdicts and rulings ----------------------------------------------------------

_OBJECT_NAME = r"[0-9a-f]{40}|[0-9a-f]{64}"
_VERDICT_MARKER_RE = re.compile(
    rf"<!-- pkit-verdict(?: sha=(?P<sha>{_OBJECT_NAME})(?: base=(?P<base>{_OBJECT_NAME}))?)? -->"
)
_JUDGED = re.compile(
    r"<!--\s*pkit-judged-block\s+v=(?P<v>[0-9]{1,6})"
    r"(?P<fields>(?:\s+[a-z][a-z0-9_]*=[^\s>]*)*)\s*-->"
)


def _frozen_verdict(body: str) -> Any:
    matches = list(_VERDICT_MARKER_RE.finditer(body))
    if not matches:
        return False, "", ""
    return True, matches[-1].group("sha") or "", matches[-1].group("base") or ""


def _library_verdict(body: str) -> Any:
    found = [n for n in parse(body) if n.kind == "verdict" and isinstance(n, Stamp)]
    if not found:
        return False, "", ""
    return True, found[-1].get("sha") or "", found[-1].get("base") or ""


def _frozen_incomplete(body: str) -> Any:
    lines = _VERDICT_MARKER_RE.sub("", body).rstrip().splitlines()
    return bool(lines) and lines[-1].strip() == "<!-- pkit-incomplete-verdict -->"


def _library_incomplete(body: str) -> Any:
    lines = body.splitlines()
    for note in parse(body):
        if note.kind == "verdict" and isinstance(note, Stamp):
            marker = writers.verdict(note.get("sha") or "", note.get("base") or "")
            lines[note.place.line] = lines[note.place.line].replace(marker, "", 1)
    left = [at for at, line in enumerate(lines) if line.strip()]
    marked = {n.place.line for n in _alone(body, "incomplete-verdict") if isinstance(n, Stamp)}
    return bool(left) and left[-1] in marked


def _frozen_judged(body: str) -> Any:
    if body.split("\n", 1)[0].strip() != "<!-- pkit-audit -->":
        return None
    values: dict[str, str] | None = None
    for line in lines_outside_fences(body):
        match = _JUDGED.fullmatch(line.strip())
        if match is None:
            continue
        values = None
        if int(match["v"]) <= 1:
            values = {name: unquote(value) for name, value in _PAIR.findall(match["fields"])}
    return _said(values)


def _said(values: dict[str, str] | None) -> Any:
    """What a marker line's values say, where they make a contest or a ruling."""
    if values is None:
        return None
    kind, ruling = values.get("kind", ""), values.get("ruling", "")
    block = tuple(values.get(name, "") for name in ("reviewer", "head", "line", "finding"))
    if kind not in ("contest", "ruling") or not all(block):
        return None
    if (kind == "ruling") != (ruling in ("builder", "upheld")):
        return None
    return kind, ruling if kind == "ruling" else "", block, values.get("reason", "")


def _library_judged(body: str) -> Any:
    if not any(note.place.line == 0 for note in _alone(body, "audit-marker")):
        return None
    values: dict[str, str] | None = None
    for note in _alone(body, "judged-block", fenced=False):
        if isinstance(note, Stamp):
            values = dict(note.fields)
        elif note.cause is Cause.LATER_VERSION:
            values = None
    return _said(values)


def _live_judged(body: str) -> Any:
    said = judged_blocks.read([{"body": body, "viewerDidAuthor": True}])
    if not said:
        return None
    (one,) = said
    block = (one.block.reviewer, one.block.head, one.block.line, one.block.finding)
    return one.kind, one.ruling, block, one.reason


# ---- a person's word ---------------------------------------------------------------


def _frozen_fields(line: str, prefix: str) -> dict[str, str] | None:
    text = line.strip()
    if not text.startswith(prefix) or not text.endswith("-->"):
        return None
    fields = text[len(prefix) : -3].split()
    return dict(item.split("=", 1) for item in fields if "=" in item)


def _frozen_clash(body: str) -> Any:
    """Whether a go-ahead past PR #30 counts, and the head of each go-on."""
    aheads: list[int] = []
    heads: list[str] = []
    if "<!-- pkit-clash-" not in body:
        return False, ()
    for line in body.splitlines():
        ahead = _frozen_fields(line, "<!-- pkit-clash-ahead ")
        if ahead is not None and ahead.get("of", "").isdigit():
            aheads.append(int(ahead["of"]))
        went_on = _frozen_fields(line, "<!-- pkit-clash-go-on ")
        if went_on is not None and went_on.get("head"):
            heads.append(went_on["head"])
    return 30 in aheads, tuple(heads)


def _library_clash(body: str) -> Any:
    words = [n for n in _alone(body, "clash-ahead", "clash-go-on") if isinstance(n, Stamp)]
    aheads = [n.get("of") or "" for n in words if n.kind == "clash-ahead"]
    heads = [n.get("head") or "" for n in words if n.kind == "clash-go-on"]
    return 30 in [int(of) for of in aheads if of.isdigit()], tuple(head for head in heads if head)


def _live_clash(body: str) -> Any:
    def change(number: int, opened: str, said: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "number": number,
            "isDraft": False,
            "baseRefName": "main",
            "headRefOid": "a" * 40,
            "createdAt": opened,
            "comments": {"nodes": said},
        }

    said = {"body": body, "createdAt": "2026-11-02T10:00:00Z", "viewerDidAuthor": True}
    ahead = change(30, "2026-11-01T10:00:00Z", [])
    behind = change(34, "2026-11-01T11:00:00Z", [said])
    line = clashes.line_of([ahead, behind], "main")
    return [c.number for c in line.changes] == [34, 30], line.go_ons.get(34, ())


def _frozen_idle(body: str) -> Any:
    prefix = "<!-- pkit-idle-bypass "
    lines = [line.strip() for line in body.splitlines()]
    marks = [line for line in lines if line.startswith(prefix) and line.endswith("-->")]
    keyed = any(line.startswith("<!-- pkit-audit-key: idle-gate-bypass:") for line in lines)
    if not marks or not keyed:
        return None
    return _passed(_frozen_fields(marks[-1], prefix) or {})


def _passed(fields: dict[str, str]) -> Any:
    numbers = frozenset(int(n) for n in fields.get("prs", "").split(",") if n.isdigit())
    until = fields.get("until", "")
    moment = re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", until)
    return (until, numbers) if numbers and moment else None


def _library_idle(body: str) -> Any:
    marks = [n for n in _alone(body, "idle-bypass") if isinstance(n, Stamp)]
    keys = [n.get("writer") for n in _alone(body, "audit-key")]
    return _passed(dict(marks[-1].fields)) if marks and "idle-gate-bypass" in keys else None


def _live_idle(body: str) -> Any:
    said = {
        "body": body,
        "createdAt": "2026-11-01T10:00:00Z",
        "viewerDidAuthor": True,
        "includesCreatedEdit": False,
    }
    found = idle_gate.bypasses_in([said], datetime(2026, 11, 2, tzinfo=UTC))
    return (f"{found[0].until:%Y-%m-%dT%H:%M:%SZ}", found[0].numbers) if found else None


# ---- markers -----------------------------------------------------------------------

#: The stamps of a hook's firing and of a hook with none, as released.
_HOOK_STAMPS = (
    "<!-- pkit-hook: welcome-note -->",
    "<!-- pkit-hook: welcome-note:0123456789abcdef -->",
    "<!-- pkit-hook: done-work-bypass -->",
)


def _frozen_hook(body: str) -> Any:
    text = body.replace("\r\n", "\n").replace("\r", "\n")
    first = "\n".join(line.rstrip() for line in text.split("\n")).rstrip("\n").split("\n", 1)[0]
    return tuple(stamp for stamp in _HOOK_STAMPS if first == stamp)


def _library_hook(body: str) -> Any:
    if body[:1].isspace():
        return ()
    found = [n for n in _alone(body, "hook") if n.place.line == 0]
    spelled = [writers.hook(n.get("name") or "", n.get("firing") or "") for n in found]
    return tuple(stamp for stamp in _HOOK_STAMPS if stamp in spelled)


def _live_hook(body: str) -> Any:
    comments = [{"body": body, "viewerDidAuthor": True, "includesCreatedEdit": False}]
    return tuple(s for s in _HOOK_STAMPS if hooks.hook_comment_posted(comments, s))


_POSTER_STAMP = re.compile(
    r"<!--\s*pkit:posted-by\s+v=(?P<v>[0-9]{1,6})"
    r"(?P<fields>(?:\s+[a-z][a-z0-9_]*=[^\s>]*)*)\s*-->"
)


def _poster(values: dict[str, str]) -> Any:
    def number(value: str | None) -> int | None:
        known = value is not None and re.fullmatch(r"[0-9]{1,9}", value)
        return int(value) if known and value else None

    return (
        number(values.get("instance")),
        values.get("seat"),
        number(values.get("seat_number")),
        values.get("clone"),
    )


def _frozen_poster(body: str) -> Any:
    found: Any = None
    for line in lines_outside_fences(body):
        match = _POSTER_STAMP.fullmatch(line.strip())
        if match is None:
            continue
        if int(match.group("v")) > 1:
            found = None
            continue
        values: dict[str, str] = {}
        for name, value in _PAIR.findall(match.group("fields")):
            values.setdefault(name, unquote(value))
        found = _poster(values)
    return found


def _library_poster(body: str) -> Any:
    found: Any = None
    for note in _alone(body, "posted-by", fenced=False):
        if isinstance(note, Stamp):
            found = _poster(dict(note.fields))
        elif note.cause is Cause.LATER_VERSION:
            found = None
    return found


def _live_poster(body: str) -> Any:
    found = comment.read_poster(body)
    return found and (found.instance, found.seat, found.seat_number, found.clone)


# ---- regions of a body -------------------------------------------------------------


def _frozen_footer(body: str) -> Any:
    sentinels = ("<!-- pkit-provenance:start -->", "<!-- pkit-provenance:end -->")
    lines = body.splitlines()
    for i, line in enumerate(lines):
        if line.strip() in sentinels:
            return "\n".join(lines[:i]).rstrip()
    return body.rstrip()


def _library_footer(body: str) -> Any:
    for note in _alone(body, "provenance"):
        return "\n".join(body.splitlines()[: note.place.line]).rstrip()
    return body.rstrip()


_START_LINE = re.compile(r"^<!-- pkit-friction-answers:start(?:\s[^\n]*)?-->$")


def _frozen_answers(body: str) -> Any:
    """Whether a region stands in the body, and whether a start has no end."""
    regions = 0
    starts = 0
    start = False
    for line in body.replace("\r\n", "\n").split("\n"):
        if _START_LINE.match(line.strip()):
            start = True
            starts += 1
        elif line.strip() == "<!-- pkit-friction-answers:end -->" and start:
            regions += 1
            start = False
    return bool(regions), starts > regions


def _library_answers(body: str) -> Any:
    regions = 0
    starts = 0
    start = False
    for note in _alone(body, "friction-answers"):
        if isinstance(note, Unreadable):
            continue
        if note.form == "start":
            start = True
            starts += 1
        elif start:
            regions += 1
            start = False
    return bool(regions), starts > regions


def _live_answers(body: str) -> Any:
    return friction_answers.has_list(body), friction_answers.orphaned(body)


READERS = (
    Reader(
        "an audit event",
        _frozen_event,
        _library_event,
        _live_event,
        (
            "audit _lib/instance_ownership.py::parse_events",
            "audit _lib/state_issues.py::read",
            "audit _lib/audit_log.py::posted",
            "audit _lib/head_programs.py::build_commits",
        ),
    ),
    Reader(
        "a state issue's marker",
        _frozen_marker,
        _library_marker,
        _live_marker,
        (
            "state-issue _lib/state_issues.py::is_state_issue",
            "state-issue _lib/state_issues.py::read",
            "state-issue _lib/state_issues.py::find",
            "state-issue _lib/state_issues.py::finish",
            "state-issue _lib/state_issues.py::region_holders",
            "state-issue seats.py::stray_state_issues",
        ),
    ),
    Reader(
        "a state's holder",
        _frozen_holder,
        _library_holder,
        _live_holder,
        (
            "state-view _lib/state_issues.py::read_region",
            "state-holder _lib/state_issues.py::read_region",
        ),
    ),
    Reader(
        "an owner region",
        _frozen_regions,
        _library_regions,
        _live_regions,
        (
            "owner-region _lib/instance_ownership.py::render_mirror_body",
            "owner-region _lib/instance_ownership.py::summary_body",
            "owner-region _lib/instance_ownership.py::summary_body_cleared",
        ),
    ),
    Reader(
        "an owner summary",
        _frozen_summary,
        _library_summary,
        _live_summary,
        (
            "owner-summary _lib/instance_ownership.py::read_summary",
            "owner-summary _lib/instance_ownership.py::summary_body",
            "owner-summary _lib/instance_ownership.py::summary_body_cleared",
        ),
    ),
    Reader(
        "a seat's label",
        _frozen_seat,
        _library_seat,
        _live_seat,
        ("seat-label _lib/instance_ownership.py::seat_of_label",),
    ),
    Reader(
        "a verdict's marker",
        _frozen_verdict,
        _library_verdict,
        agent_verdicts.read_marker,
        (
            "verdict _lib/agent_verdicts.py::all_verdicts",
            "verdict _lib/judged_block_landing.py::standings",
            "verdict _lib/idle_changes.py::signs_of",
            "verdict _lib/approvals.py::judge_review",
            "verdict _lib/agent_verdicts.py::findings",
            "verdict _lib/two_answers.py::read",
            "verdict _lib/agent_verdicts.py::stamp_verdict",
        ),
    ),
    Reader(
        "an incomplete verdict",
        _frozen_incomplete,
        _library_incomplete,
        agent_verdicts.is_incomplete,
        (
            "incomplete-verdict _lib/agent_verdicts.py::is_incomplete",
            "verdict _lib/agent_verdicts.py::is_incomplete",
        ),
    ),
    Reader(
        "a contest or a ruling",
        _frozen_judged,
        _library_judged,
        _live_judged,
        (
            "judged-block _lib/judged_blocks.py::read",
            "audit-marker _lib/judged_blocks.py::read",
        ),
    ),
    Reader(
        "a word on a clash",
        _frozen_clash,
        _library_clash,
        _live_clash,
        (
            "clash-ahead _lib/clashes.py::line_of",
            "clash-go-on _lib/clashes.py::line_of",
        ),
    ),
    Reader(
        "an idle bypass",
        _frozen_idle,
        _library_idle,
        _live_idle,
        (
            "idle-bypass _lib/idle_gate.py::bypasses_in",
            "audit-key _lib/idle_gate.py::bypasses_in",
        ),
    ),
    Reader(
        "a hook's stamp",
        _frozen_hook,
        _library_hook,
        _live_hook,
        ("hook _lib/hooks.py::hook_comment_posted",),
    ),
    Reader(
        "a free-form comment's marker",
        lambda body: "<!-- pkit-freeform -->" in body,
        _holds("freeform"),
        lambda body: comment.stamp_freeform(body) == body,
        ("freeform _lib/comment.py::stamp_freeform",),
    ),
    Reader(
        "the clone that posted",
        _frozen_poster,
        _library_poster,
        _live_poster,
        ("posted-by _lib/comment.py::read_poster",),
    ),
    Reader(
        "a filing comment's marker",
        lambda body: "<!-- pkit-provenance:filing -->" in body,
        _holds("filing"),
        lambda body: provenance.FILING_MARKER in body,
        (
            "filing _lib/provenance.py::post_filing_comment",
            "filing _lib/state_issues.py::finish",
        ),
    ),
    Reader(
        "a body above its footer",
        _frozen_footer,
        _library_footer,
        provenance.strip_footer,
        (
            "provenance _lib/provenance.py::strip_footer",
            "provenance _lib/wait_lines.py::write",
        ),
    ),
    Reader(
        "a children view's marker",
        lambda body: "<!-- pkit:children-view do-not-edit -->" in body,
        _holds("children-view"),
        lambda body: containment.CHILDREN_VIEW_MARKER in body,
        ("children-view _lib/containment.py::find_children_comment",),
    ),
    Reader(
        "a list of answers",
        _frozen_answers,
        _library_answers,
        _live_answers,
        (
            "friction-answers _lib/friction_answers.py::strip",
            "friction-answers _lib/friction_answers.py::has_list",
            "friction-answers _lib/friction_answers.py::orphaned",
        ),
    ),
)
