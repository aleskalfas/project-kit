"""How each form of each kind is spelled, and the rules it is parsed by.

Each kind keeps the rules its own reader grew with ([pkit:ADR-119] point 2): one
takes the first of two fields of one name, one the last, and one refuses the
note. So the rules stand side by side here, and none is made to fit another.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import unquote

from .notes import Fields

# A version is ASCII digits of bounded length, so no text a comment carries can
# make a reader fail on it.
_VERSION = re.compile(r"[0-9]{1,6}")
# A name starts only where no character of a name stands before it, so a long run
# of letters that a comment carries is read once, and not again from each letter.
_PAIR = re.compile(r"(?<![a-z0-9_])([a-z][a-z0-9_]*)=([^\s>]*)")


@dataclass(frozen=True)
class Reading:
    """What a form's rules made of a note's text. ``later`` says its version is
    later than the rules know."""

    fields: Fields = ()
    event: str | None = None
    version: int | None = None
    later: bool = False


#: A form's rules: the whole text of one note, or None where they refuse it.
Rules = Callable[[str], Reading | None]


@dataclass(frozen=True)
class Form:
    """One spelling of one kind. ``opens`` is the name that follows ``<!-- ``, or
    for a label's mark the name that follows ``(``."""

    kind: str
    name: str
    opens: str
    rules: Rules


# ---- the grammar of a versioned stamp ------------------------------------------

AUDIT = "pkit:audit"
AUDIT_VERSION = 1
#: The ownership stamp written before the audit-log facility.
INSTANCE_OWNER = "pkit:instance-owner"
POSTED_BY = "pkit:posted-by"
POSTED_BY_VERSION = 1
JUDGED_BLOCK = "pkit-judged-block"
JUDGED_BLOCK_VERSION = 1

_FIELDS = r"(?P<fields>(?:\s+[a-z][a-z0-9_]*=[^\s>]*)*)\s*-->"
_AUDIT = re.compile(
    rf"<!--\s*{AUDIT}\s+v=(?P<v>[0-9]{{1,6}})\s+event=(?P<event>[a-z][a-z0-9-]*){_FIELDS}"
)
_INSTANCE_OWNER = re.compile(
    rf"<!--\s*{INSTANCE_OWNER}\s+v=1\s+event=(?P<event>[a-z]+)"
    r"\s+instance=(?P<instance>[0-9]{1,9})(?:\s+to=(?P<to>[0-9]{1,9}))?"
    r"\s+ts=(?P<ts>\S+)\s*-->"
)


def _first_of_each(pairs: list[tuple[str, str]]) -> Fields:
    kept: dict[str, str] = {}
    for name, value in pairs:
        kept.setdefault(name, unquote(value))
    return tuple(kept.items())


def made_out(text: str) -> Reading:
    """What can be made out of a note its rules refused: its event type, its
    version and its fields, as the stamps' grammar would name them."""
    fields = dict(_first_of_each(_PAIR.findall(text)))
    event, said = fields.pop("event", None), fields.pop("v", "")
    version = int(said) if _VERSION.fullmatch(said) else None
    return Reading(tuple(fields.items()), event=event, version=version)


def _last_of_each(pairs: list[tuple[str, str]]) -> Fields:
    return tuple({name: unquote(value) for name, value in pairs}.items())


def _audit(text: str) -> Reading | None:
    match = _AUDIT.fullmatch(text)
    if match is None:
        return None
    version = int(match["v"])
    return Reading(
        _first_of_each(_PAIR.findall(match["fields"])),
        event=match["event"],
        version=version,
        later=version > AUDIT_VERSION,
    )


def _instance_owner(text: str) -> Reading | None:
    match = _INSTANCE_OWNER.fullmatch(text)
    if match is None:
        return None
    named = ((name, match[name]) for name in ("instance", "to", "ts"))
    return Reading(
        tuple((name, value) for name, value in named if value), event=match["event"], version=1
    )


def _stamp(opens: str, known: int, keep: Callable[[list[tuple[str, str]]], Fields]) -> Rules:
    """The rules of ``<!-- <opens> v=<n> <field>=<value> ... -->``."""
    pattern = re.compile(rf"<!--\s*{opens}\s+v=(?P<v>[0-9]{{1,6}}){_FIELDS}")

    def rules(text: str) -> Reading | None:
        match = pattern.fullmatch(text)
        if match is None:
            return None
        version = int(match["v"])
        return Reading(keep(_PAIR.findall(match["fields"])), version=version, later=version > known)

    return rules


# ---- a state issue -------------------------------------------------------------

STATE_ISSUE = "pkit:state-issue"
STATE_ISSUE_VERSION = 1
STATE_VIEW_BEGIN = "<!-- pkit:state-view:begin -->"
STATE_VIEW_END = "<!-- pkit:state-view:end -->"
STATE_HOLDER = "pkit:state-holder"
STATE_HOLDER_VERSION = 1

_STATE_ISSUE = re.compile(rf"<!--\s*{STATE_ISSUE}((?:\s+[^\s>]+)*)\s*-->")
_STATE_HOLDER = re.compile(rf"<!--\s*{STATE_HOLDER}((?:\s+[^\s>]+)*)\s*-->")


def _state_issue(text: str) -> Reading | None:
    """A marker counts as one whatever it names, in any order, so a token that is
    no field is passed over and a later version still gives its fields."""
    match = _STATE_ISSUE.fullmatch(text)
    if match is None:
        return None
    tokens = [token.partition("=") for token in match[1].split()]
    fields = dict(_first_of_each([(name, value) for name, sep, value in tokens if sep]))
    said = fields.pop("v", "")
    version = int(said) if _VERSION.fullmatch(said) else 0
    if version < STATE_ISSUE_VERSION:
        return None
    return Reading(tuple(fields.items()), version=version, later=version > STATE_ISSUE_VERSION)


def _state_holder(text: str) -> Reading | None:
    """A token that is no field, or a field given twice, leaves the holder untold."""
    match = _STATE_HOLDER.fullmatch(text)
    if match is None:
        return None
    fields: dict[str, str] = {}
    for token in match[1].split():
        name, sep, value = token.partition("=")
        if not sep or name in fields:
            return None
        fields[name] = unquote(value)
    said = fields.pop("v", "")
    if said != str(STATE_HOLDER_VERSION):
        later = bool(_VERSION.fullmatch(said)) and int(said) > STATE_HOLDER_VERSION
        return Reading(tuple(fields.items()), version=int(said), later=True) if later else None
    held = fields.get("state") == "held" and fields.get("account") and fields.get("clone")
    if not held and fields.get("state") != "free":
        return None
    return Reading(tuple(fields.items()), version=STATE_HOLDER_VERSION)


# ---- the owner summary -----------------------------------------------------------

OWNER_REGION_BEGIN = "<!-- pkit:instance-owner-mirror:begin -->"
OWNER_REGION_END = "<!-- pkit:instance-owner-mirror:end -->"
OWNER_SUMMARY = "pkit:owner-summary"
OWNER_SUMMARY_VERSION = 1
SEAT_MARK = "pkit:seat"

_OWNER_SUMMARY = re.compile(
    rf"<!--\s*{OWNER_SUMMARY}\s+v=(?P<v>[0-9]{{1,6}})(?:\s+seat=(?P<seat>[^\s>]*))?\s*-->"
)
_SEAT_MARK = re.compile(rf"\({SEAT_MARK}=(?P<seat>[^()\s]*)\)")


def _owner_summary(text: str) -> Reading | None:
    match = _OWNER_SUMMARY.fullmatch(text)
    if match is None or int(match["v"]) < OWNER_SUMMARY_VERSION:
        return None
    version = int(match["v"])
    fields = (("seat", match["seat"]),) if match["seat"] else ()
    return Reading(fields, version=version, later=version > OWNER_SUMMARY_VERSION)


def _seat_mark(text: str) -> Reading | None:
    match = _SEAT_MARK.fullmatch(text)
    return None if match is None else Reading((("seat", match["seat"]),))


# ---- a verdict -------------------------------------------------------------------

VERDICT = "<!-- pkit-verdict -->"
INCOMPLETE_VERDICT = "<!-- pkit-incomplete-verdict -->"
#: A recorded head is a full object name, never an abbreviation that could later
#: become ambiguous.
OBJECT_NAME = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
_VERDICT = re.compile(
    rf"<!-- pkit-verdict(?: sha=(?P<sha>{OBJECT_NAME.pattern})"
    rf"(?: base=(?P<base>{OBJECT_NAME.pattern}))?)? -->"
)


def _verdict(text: str) -> Reading | None:
    match = _VERDICT.fullmatch(text)
    if match is None:
        return None
    named = ((name, match[name]) for name in ("sha", "base"))
    return Reading(tuple((name, value) for name, value in named if value))


# ---- forms with no version -------------------------------------------------------

CLASH_AHEAD = "pkit-clash-ahead"
CLASH_GO_ON = "pkit-clash-go-on"
IDLE_BYPASS = "pkit-idle-bypass"
AUDIT_KEY = "pkit-audit-key"
HOOK = "pkit-hook"
AUDIT_MARKER = "<!-- pkit-audit -->"
FREEFORM = "<!-- pkit-freeform -->"
FILING = "<!-- pkit-provenance:filing -->"
PROVENANCE_START = "<!-- pkit-provenance:start -->"
PROVENANCE_END = "<!-- pkit-provenance:end -->"
CHILDREN_VIEW = "<!-- pkit:children-view do-not-edit -->"
FRICTION_ANSWERS_START = "pkit-friction-answers:start"
FRICTION_ANSWERS_END = "<!-- pkit-friction-answers:end -->"

_FRICTION_ANSWERS_START = re.compile(rf"<!-- {FRICTION_ANSWERS_START}(?:\s[^\n]*)?-->")
_FIRING = re.compile(r"(?P<name>.*?)(?::(?P<firing>[0-9a-f]{16}))?")
_COMMENT_MARKER = re.compile(r"<!-- pkit-(?P<comment>[a-z][a-z-]*) -->")


def _exactly(spelling: str) -> Rules:
    """The rules of a marker with no field, read only as it is written."""
    return lambda text: Reading() if text == spelling else None


def _raw_pairs(words: str) -> Fields:
    """Each ``name=value`` among ``words`` as it is written, the last of two kept."""
    return tuple(dict(item.split("=", 1) for item in words.split() if "=" in item).items())


def _marked(opens: str) -> Rules:
    """The rules of ``<!-- <opens> <field>=<value> ... -->``, its values not encoded."""
    prefix = f"<!-- {opens} "

    def rules(text: str) -> Reading | None:
        if not text.startswith(prefix) or not text.endswith("-->"):
            return None
        return Reading(_raw_pairs(text[len(prefix) : -3]))

    return rules


def _friction_answers_start(text: str) -> Reading | None:
    if _FRICTION_ANSWERS_START.fullmatch(text) is None:
        return None
    return Reading(_raw_pairs(text.removesuffix("-->")))


def _audit_key(text: str) -> Reading | None:
    """A key is told by its writer, whatever follows, as its reader tells it."""
    writer, sep, digest = text.removeprefix(f"<!-- {AUDIT_KEY}: ").partition(":")
    if not sep or not text.startswith(f"<!-- {AUDIT_KEY}: "):
        return None
    return Reading((("writer", writer), ("digest", digest.removesuffix("-->").rstrip())))


def _hook(text: str) -> Reading | None:
    """A stamp with no firing names the hook alone, as earlier versions wrote it."""
    prefix, suffix = f"<!-- {HOOK}: ", " -->"
    if not text.startswith(prefix) or not text.endswith(suffix):
        return None
    match = _FIRING.fullmatch(text[len(prefix) : -len(suffix)])
    if match is None or not match["name"]:
        return None
    firing = (("firing", match["firing"]),) if match["firing"] else ()
    return Reading((("name", match["name"]), *firing))


def comment_marker(text: str) -> Reading | None:
    """The rules of ``<!-- pkit-<kind> -->``, the marker that closes a comment of a
    kind with no form of its own here, such as an event's."""
    match = _COMMENT_MARKER.fullmatch(text)
    return None if match is None else Reading((("comment", match["comment"]),))


COMMENT_MARKER = "comment-marker"

#: Every form, in the order of the registry's kinds. A comment's own marker, whose
#: name differs with each kind of comment, is the parser's to fall back on.
FORMS: tuple[Form, ...] = (
    Form("audit", "stamp", AUDIT, _audit),
    Form("audit", "instance-owner", INSTANCE_OWNER, _instance_owner),
    Form("state-issue", "marker", STATE_ISSUE, _state_issue),
    Form("state-view", "begin", "pkit:state-view:begin", _exactly(STATE_VIEW_BEGIN)),
    Form("state-view", "end", "pkit:state-view:end", _exactly(STATE_VIEW_END)),
    Form("state-holder", "line", STATE_HOLDER, _state_holder),
    Form("owner-region", "begin", "pkit:instance-owner-mirror:begin", _exactly(OWNER_REGION_BEGIN)),
    Form("owner-region", "end", "pkit:instance-owner-mirror:end", _exactly(OWNER_REGION_END)),
    Form("owner-summary", "stamp", OWNER_SUMMARY, _owner_summary),
    Form("seat-label", "mark", SEAT_MARK, _seat_mark),
    Form("verdict", "marker", "pkit-verdict", _verdict),
    Form("incomplete-verdict", "marker", "pkit-incomplete-verdict", _exactly(INCOMPLETE_VERDICT)),
    Form(
        "judged-block",
        "stamp",
        JUDGED_BLOCK,
        _stamp(JUDGED_BLOCK, JUDGED_BLOCK_VERSION, _last_of_each),
    ),
    Form("clash-ahead", "marker", CLASH_AHEAD, _marked(CLASH_AHEAD)),
    Form("clash-go-on", "marker", CLASH_GO_ON, _marked(CLASH_GO_ON)),
    Form("idle-bypass", "marker", IDLE_BYPASS, _marked(IDLE_BYPASS)),
    Form("audit-marker", "marker", "pkit-audit", _exactly(AUDIT_MARKER)),
    Form("audit-key", "marker", AUDIT_KEY, _audit_key),
    Form("hook", "stamp", HOOK, _hook),
    Form("freeform", "marker", "pkit-freeform", _exactly(FREEFORM)),
    Form("posted-by", "stamp", POSTED_BY, _stamp(POSTED_BY, POSTED_BY_VERSION, _first_of_each)),
    Form("filing", "marker", "pkit-provenance:filing", _exactly(FILING)),
    Form("provenance", "start", "pkit-provenance:start", _exactly(PROVENANCE_START)),
    Form("provenance", "end", "pkit-provenance:end", _exactly(PROVENANCE_END)),
    Form("children-view", "marker", "pkit:children-view", _exactly(CHILDREN_VIEW)),
    Form("friction-answers", "start", FRICTION_ANSWERS_START, _friction_answers_start),
    Form("friction-answers", "end", "pkit-friction-answers:end", _exactly(FRICTION_ANSWERS_END)),
)
