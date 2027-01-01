"""A writer for each form still written: the note's hidden bytes, and no more.

A writer gives one line, which its kind's seam places in the text it posts. It
writes every byte as the released writer of the form does, since an older copy
of pkit reads a note by its bytes ([project-management:DEC-101-machine-notes-one-mechanism]
point 3).
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from . import spellings
from .encoding import encode

_STATE_KIND = re.compile(r"[a-z][a-z0-9-]*")
_MARKED = re.compile(r"[^()\s]+")


def _encoded(fields: Iterable[tuple[str, str]]) -> str:
    return "".join(f" {name}={encode(value)}" for name, value in fields)


def _stamp(opens: str, version: int, fields: Iterable[tuple[str, str]]) -> str:
    return f"<!-- {opens} v={version}{_encoded(fields)} -->"


def _mark(opens: str, value: str) -> str:
    """A label's mark. Its value is written as it is, so one that would end the mark
    early, or leave it with nothing to say, is refused."""
    if not _MARKED.fullmatch(value):
        raise ValueError(f"a label's mark holds no space and no bracket: {value!r}")
    return f"({opens}={value})"


def audit(event: str, payload: Iterable[tuple[str, str]]) -> str:
    """The audit stamp of an event of type ``event``, its fields in the order given."""
    return (
        f"<!-- {spellings.AUDIT} v={spellings.AUDIT_VERSION} event={event}{_encoded(payload)} -->"
    )


def posted_by(fields: Iterable[tuple[str, str]]) -> str:
    """The stamp that names the clone that posted a free-form comment."""
    return _stamp(spellings.POSTED_BY, spellings.POSTED_BY_VERSION, fields)


def judged_block(fields: Iterable[tuple[str, str]]) -> str:
    """The marker line of a contest of a judged block, or of a ruling on one."""
    return _stamp(spellings.JUDGED_BLOCK, spellings.JUDGED_BLOCK_VERSION, fields)


def state_issue(kind: str, key: str) -> str:
    """The marker of the state issue that holds the ``kind`` of state ``key``."""
    if not _STATE_KIND.fullmatch(kind):
        raise ValueError(f"a kind of state is lowercase words joined by hyphens: {kind!r}")
    if not key:
        raise ValueError("a state issue's key is not empty")
    return _stamp(
        spellings.STATE_ISSUE, spellings.STATE_ISSUE_VERSION, (("kind", kind), ("key", key))
    )


def state_view_begin() -> str:
    return spellings.STATE_VIEW_BEGIN


def state_view_end() -> str:
    return spellings.STATE_VIEW_END


def state_holder(
    account: str | None = None, clone: str | None = None, take: int | None = None
) -> str:
    """The line that names the holder of a state and its take, or that the state
    is free where no holder is given."""
    fields: list[tuple[str, str]] = [("state", "free")]
    if account is not None and clone is not None:
        fields = [("state", "held"), ("account", account), ("clone", clone)]
        if take is not None:
            fields.append(("take", str(take)))
    elif account is not None or clone is not None:
        raise ValueError("a holder is named by its account and its clone's key")
    return _stamp(spellings.STATE_HOLDER, spellings.STATE_HOLDER_VERSION, fields)


def owner_region_begin() -> str:
    return spellings.OWNER_REGION_BEGIN


def owner_region_end() -> str:
    return spellings.OWNER_REGION_END


def owner_summary(seat: str | None = None) -> str:
    """The stamp that names ``seat`` as the owner, or none. The name is written as
    it is, since its reader decodes nothing."""
    named = f" seat={seat}" if seat else ""
    return f"<!-- {spellings.OWNER_SUMMARY} v={spellings.OWNER_SUMMARY_VERSION}{named} -->"


def seat_label(seat: str) -> str:
    """The mark a seat's label carries in its description."""
    return _mark(spellings.SEAT_MARK, seat)


def verdict(sha: str = "", base: str = "") -> str:
    """The verdict marker, naming the reviewed head where ``sha`` is a full object
    name, and the reviewed base too where ``base`` is one: a marker naming a
    malformed object would not be read, and the verdict would not gate."""
    if not spellings.OBJECT_NAME.fullmatch(sha):
        return spellings.VERDICT
    named = f" base={base}" if spellings.OBJECT_NAME.fullmatch(base) else ""
    return f"<!-- pkit-verdict sha={sha}{named} -->"


def incomplete_verdict() -> str:
    return spellings.INCOMPLETE_VERDICT


def clash_ahead(of: int, head: str) -> str:
    """The marker that lets a change go ahead of pull request ``of``, at ``head``."""
    return f"<!-- {spellings.CLASH_AHEAD} of={of} head={head} -->"


def clash_go_on(head: str) -> str:
    """The marker that lets a change go on past its third clash, at ``head``."""
    return f"<!-- {spellings.CLASH_GO_ON} head={head} -->"


def idle_bypass(until: str, prs: Iterable[int]) -> str:
    """The marker that passes the idle pull requests ``prs`` over until ``until``."""
    numbers = ",".join(str(number) for number in prs)
    return f"<!-- {spellings.IDLE_BYPASS} until={until} prs={numbers} -->"


def audit_marker() -> str:
    return spellings.AUDIT_MARKER


def audit_key(writer: str, digest: str) -> str:
    """The key a retry of ``writer``'s act finds its own comment by."""
    return f"<!-- {spellings.AUDIT_KEY}: {writer}:{digest} -->"


def hook(name: str, firing: str = "") -> str:
    """The stamp that opens the comment of one firing of a hook, or of an audit
    that names itself as a hook does and has no firing."""
    return f"<!-- {spellings.HOOK}: {name}{':' if firing else ''}{firing} -->"


def freeform() -> str:
    return spellings.FREEFORM


def filing() -> str:
    return spellings.FILING


def provenance_start() -> str:
    return spellings.PROVENANCE_START


def provenance_end() -> str:
    return spellings.PROVENANCE_END


def children_view() -> str:
    return spellings.CHILDREN_VIEW


def comment_marker(comment: str) -> str:
    """The marker that closes a comment of the kind ``comment``."""
    return f"<!-- pkit-{comment} -->"
