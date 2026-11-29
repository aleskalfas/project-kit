"""The waits seam's writer: the checks each wait passes before it is written, and
the order of its writes ([pkit:ADR-109] points 5, 8 and 9).

Every command of the capability that writes or removes a wait does so through
:class:`Writer` ([project-management:DEC-085-issue-waits] point 4). It writes the
wait in the form the project selects, and never in the other (DEC-085 point 2):
the body through the section writer (``_lib/wait_lines``), and a link through the
link writer (``_lib/wait_links``).

The checks, cheapest first
--------------------------
:meth:`Writer.check` refuses a wait that

1. names the waiting issue itself
2. names no issue of this repository: the awaited number's record shows a pull
   request, or an issue moved elsewhere
3. names one of the waiting issue's ancestors, each found through the containment
   seam (``containment.resolve_parent``), following every parent in this repository
   it gives. A parent in another repository ends the walk there, and the check
   passes (DEC-085 point 4, as ADR-109 refines it).

A read a check needs that fails refuses the wait, and the refusal says which read
failed and why, naming no cause the read did not establish (ADR-109 point 5). The
check for a loop of waits reads every issue, and comes with the graph.

A removal reads too: the awaited issue's record, which tells whether the wait
crosses an integration branch's edge, and, in the native form, the waiting issue's
links. Where a read it needs fails, it refuses and writes nothing, so it never
reports a wait gone that it could not see. Where only the list of the Task's other
waits is not whole, the declaration its caller passes says that the wait is the last.

The order of the writes
-----------------------
In the native form the body is written before the link, so a write cut short
leaves the Task held, never offered (ADR-109 point 9):

- **adding:** the body, in one write: the declaration removed where the Task holds
  it, and, while the key is off, a line of prose naming each awaited issue; then the
  link to the awaited issue, and across an integration branch's edge the link to
  the branch's owner (DEC-085 point 1).
- **removing:** where the wait is the Task's last own wait, the declaration its
  caller passes, which it must pass while the key is on; then the links, the owner's
  before the awaited issue's; then the lines that name the issue.

The typed form writes the body once for each change. A step whose result is there
already is skipped, so writing a wait again completes one cut short.

What it says
------------
Each call returns :class:`Written`: the wait written, already there, refused with
why, failed, or cut short, naming what was written and what was not. Its caller
decides what that means for its command, and reports each wait not written
(ADR-109 point 6).
"""

from __future__ import annotations

import contextlib
import subprocess
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import axis_labels, containment, provenance, wait_lines, wait_links, waits
from _lib.gh import gh_run
from _lib.lifecycle_inference import integration_slug

GhCall = Callable[..., "subprocess.CompletedProcess[str]"]

#: What a write of a wait did.
WRITTEN = "written"
REMOVED = "removed"
ALREADY = "already"
REFUSED = "refused"
FAILED = "failed"
CUT_SHORT = "cut-short"


@dataclass(frozen=True)
class Written:
    """What one write or removal of a wait did, in a sentence, with each step
    written and each left unwritten, and whether a link failed on a tracker that
    has no blocked-by links."""

    outcome: str
    waiting: int
    awaited: int
    detail: str
    done: tuple[str, ...] = ()
    left: tuple[str, ...] = ()
    no_links: bool = False

    @property
    def ok(self) -> bool:
        return self.outcome in (WRITTEN, REMOVED, ALREADY)


def _gh_call(argv: list[str], config: dict[str, Any]) -> subprocess.CompletedProcess[str]:
    return gh_run(argv, config, check=False)


class Writer:
    """One run's writer of waits. Its reads go through ``reader``, so each record and
    each issue's links are read once a run, and what a write changed is read again.

    ``key_on`` is what the caller read of the key that turns the checks on
    (``_lib/waits_key``): the writer never reads it (ADR-109 point 10)."""

    def __init__(
        self,
        config: dict[str, Any],
        *,
        reader: waits.Reader,
        selection: axis_labels.WaitsSelection,
        key_on: bool,
        issue_types: dict[str, Any],
        capability_root: Path,
        gh_call: GhCall | None = None,
    ) -> None:
        self._config = config
        self._reader = reader
        self._selection = selection
        self._key_on = key_on
        self._issue_types = issue_types
        self._capability_root = capability_root
        self._gh_call = gh_call

    @property
    def textual(self) -> bool:
        """Whether the project records its waits as typed lines."""
        return self._selection.form == axis_labels.WAITS_TEXTUAL

    # ---- the checks ------------------------------------------------------------

    def check(
        self, waiting: int | None, awaited: int, *, parents: Sequence[int] = ()
    ) -> str | None:
        """Why a wait of issue ``waiting`` on issue ``awaited`` is refused, or None
        where it passes. A Task not yet filed has no number: ``waiting`` is None,
        and ``parents`` names the parents it is filed under."""
        if waiting is not None and awaited == waiting:
            return f"#{waiting} cannot wait on itself"
        record = self._reader.record(awaited)
        if isinstance(record, containment.UnreadIssue):
            if record.not_issue:
                return f"#{awaited} names no issue of this repository: {record.detail}"
            return (
                f"whether #{awaited} is an issue of this repository could not be told: its "
                f"record could not be read ({record.detail})"
            )
        who = f"#{waiting}" if waiting is not None else "the issue"
        ancestors = self.ancestors(waiting) if waiting is not None else self._above(tuple(parents))
        if isinstance(ancestors, str):
            return f"whether #{awaited} is an ancestor of {who} could not be told: {ancestors}"
        if awaited in ancestors:
            return (
                f"#{awaited} is an ancestor of {who}, which a wait on it would hold back for good"
            )
        return None

    def ancestors(self, number: int) -> tuple[int, ...] | str:
        """Every ancestor in this repository of issue ``number``, or why the walk
        could not finish. A parent in another repository ends the walk there."""
        return self._above((number,), start_included=False)

    def _above(
        self, starts: tuple[int, ...], *, start_included: bool = True
    ) -> tuple[int, ...] | str:
        found: list[int] = list(starts) if start_included else []
        queue = list(starts)
        seen = set(starts)
        while queue:
            child = queue.pop(0)
            record = self._reader.record(child)
            if isinstance(record, containment.UnreadIssue):
                return f"#{child}'s record could not be read ({record.detail})"
            resolution = containment.resolve_parent(
                self._config,
                issue_number=child,
                structural_type=self._reader.kind(record.issue),
                issue_types=self._issue_types,
                record=record,
            )
            for parent in resolution.local_parents:
                if parent not in seen:
                    seen.add(parent)
                    found.append(parent)
                    queue.append(parent)
        return tuple(found)

    # ---- adding ------------------------------------------------------------------

    def add(self, waiting: int, awaited: int) -> Written:
        """Write issue ``waiting``'s wait on issue ``awaited``, after its checks."""
        why = self.check(waiting, awaited)
        if why is not None:
            return self._said(REFUSED, waiting, awaited, f"the wait is refused: {why}")
        record = self._reader.record(waiting)
        if isinstance(record, containment.UnreadIssue):
            return self._said(
                FAILED, waiting, awaited, f"#{waiting}'s record could not be read ({record.detail})"
            )
        targets = self._targets(record, awaited)
        if isinstance(targets, str):
            return self._said(REFUSED, waiting, awaited, f"the wait is refused: {targets}")
        for target in targets[1:]:
            why = self.check(waiting, target)
            if why is not None:
                return self._said(
                    REFUSED,
                    waiting,
                    awaited,
                    f"the wait is refused: across an integration branch's edge it is a wait "
                    f"on the branch's owner #{target} too, and {why}",
                )
        body = str(record.issue.get("body") or "")
        if self.textual:
            change = wait_lines.Change(add_typed=targets, undeclare=True)
        else:
            prose = () if self._key_on else targets
            change = wait_lines.Change(add_prose=prose, undeclare=True)
        steps = [f"#{waiting}'s body"] + (
            [] if self.textual else [f"the link to #{target}" for target in targets]
        )
        done: list[str] = []
        new_body = wait_lines.write(body, change)
        if new_body != body:
            failed = self._write_body(waiting, new_body)
            if failed is not None:
                return self._stopped(waiting, awaited, done, steps, failed)
            done.append(steps[0])
        if not self.textual:
            linked = self._linked(waiting, record)
            for target, step in zip(targets, steps[1:], strict=True):
                if target in linked:
                    continue
                result = self._link(waiting, target, add=True)
                if not result.ok:
                    return self._stopped(
                        waiting, awaited, done, steps, result.detail, no_links=result.no_links
                    )
                done.append(step)
        self._reader.forget(waiting)
        across = (
            f", and on the owner of its integration branch, #{targets[1]}"
            if len(targets) > 1
            else ""
        )
        if not done:
            return self._said(
                ALREADY, waiting, awaited, f"#{waiting} already waits on #{awaited}{across}"
            )
        return self._said(
            WRITTEN,
            waiting,
            awaited,
            f"#{waiting} waits on #{awaited}{across}, written as {self._form()}",
            done,
        )

    # ---- removing ----------------------------------------------------------------

    def remove(self, waiting: int, awaited: int, *, declaration: bool = False) -> Written:
        """Remove issue ``waiting``'s wait on issue ``awaited``. Where it is the
        issue's last own wait, ``declaration`` writes the declaration that it waits
        for nothing, which a removal must carry while the key is on."""
        record = self._reader.record(waiting)
        if isinstance(record, containment.UnreadIssue):
            return self._said(
                FAILED, waiting, awaited, f"#{waiting}'s record could not be read ({record.detail})"
            )
        targets = self._removal_targets(record, awaited)
        if isinstance(targets, str):
            return self._said(
                REFUSED,
                waiting,
                awaited,
                f"the removal is refused: which links #{waiting}'s wait on #{awaited} has could "
                f"not be told, since {targets}; nothing was written, so retry",
            )
        unlisted = self._unlisted(waiting)
        if unlisted is not None and not self.textual:
            return self._said(
                REFUSED,
                waiting,
                awaited,
                f"the removal is refused: whether #{waiting} waits on #{awaited} could not be "
                f"told, since {unlisted}; nothing was written, so retry",
            )
        answer = self._reader.read(waiting, own_only=True)
        body = str(record.issue.get("body") or "")
        recorded = [wait for wait in answer.own_waits if wait.awaited in targets]
        prose = {wait_lines.prose_line(target) for target in targets}
        has_prose = any(line.strip() in prose for line in body.splitlines())
        if not recorded and not has_prose:
            return self._said(ALREADY, waiting, awaited, f"#{waiting} does not wait on #{awaited}")
        remaining = [wait for wait in answer.own_waits if wait.awaited not in targets]
        if self._key_on and not declaration and not remaining:
            if unlisted is not None:
                return self._said(
                    REFUSED,
                    waiting,
                    awaited,
                    f"whether #{awaited} is #{waiting}'s last own wait could not be told "
                    f"({unlisted}); with the checks on, pass the declaration that #{waiting} "
                    "waits for nothing with the removal, or retry",
                )
            return self._said(
                REFUSED,
                waiting,
                awaited,
                f"#{awaited} is #{waiting}'s last own wait, and with the checks on a Task "
                "declares its waits or that it waits for nothing: pass the declaration "
                f"(`{wait_lines.declaration_text()}`) with the removal",
            )
        # Where the list of its waits is not whole, the declaration the caller passes
        # says that the wait is the last, as the refusal above asks of it.
        declare = declaration and not remaining
        steps: list[str] = []
        done: list[str] = []
        if self.textual:
            change = wait_lines.Change(remove_typed=targets, remove_prose=targets, declare=declare)
            new_body = wait_lines.write(body, change)
            if new_body != body:
                failed = self._write_body(waiting, new_body)
                if failed is not None:
                    return self._stopped(waiting, awaited, done, [f"#{waiting}'s body"], failed)
                done.append(f"#{waiting}'s body")
        else:
            linked = self._linked(waiting, record)
            gone = [target for target in reversed(targets) if target in linked]
            steps = (
                ([f"the declaration in #{waiting}'s body"] if declare else [])
                + [f"the link to #{target}" for target in gone]
                + [f"the lines of #{waiting}'s body that name it"]
            )
            current = body
            if declare:
                declared = wait_lines.write(current, wait_lines.Change(declare=True))
                if declared != current:
                    failed = self._write_body(waiting, declared)
                    if failed is not None:
                        return self._stopped(waiting, awaited, done, steps, failed)
                    current = declared
                    done.append(steps[0])
            for target in gone:
                result = self._link(waiting, target, add=False)
                if not result.ok:
                    return self._stopped(
                        waiting, awaited, done, steps, result.detail, no_links=result.no_links
                    )
                done.append(f"the link to #{target}")
            cleared = wait_lines.write(
                current, wait_lines.Change(remove_typed=targets, remove_prose=targets)
            )
            if cleared != current:
                failed = self._write_body(waiting, cleared)
                if failed is not None:
                    return self._stopped(waiting, awaited, done, steps, failed)
                done.append(steps[-1])
        self._reader.forget(waiting)
        if not done:
            return self._said(ALREADY, waiting, awaited, f"#{waiting} does not wait on #{awaited}")
        tail = ", and declares that it waits for nothing" if declare else ""
        return self._said(
            REMOVED, waiting, awaited, f"#{waiting} no longer waits on #{awaited}{tail}", done
        )

    # ---- declaring -------------------------------------------------------------

    def declare(self, waiting: int) -> Written:
        """Write the declaration that issue ``waiting`` waits for nothing, which a
        Task with a wait of its own does not carry (DEC-085 point 6)."""
        record = self._reader.record(waiting)
        if isinstance(record, containment.UnreadIssue):
            return self._said(
                FAILED, waiting, waiting, f"#{waiting}'s record could not be read ({record.detail})"
            )
        answer = self._reader.read(waiting, own_only=True)
        if answer.own_waits:
            named = ", ".join(wait.reference for wait in answer.own_waits)
            return self._said(
                REFUSED,
                waiting,
                waiting,
                f"#{waiting} waits on {named}, and a wait and the declaration do not stand "
                "together: remove its waits with the declaration",
            )
        if not answer.own.whole:
            cause = "; ".join(answer.own.reasons)
            return self._said(
                REFUSED,
                waiting,
                waiting,
                f"whether #{waiting} records a wait could not be told ({cause})",
            )
        body = str(record.issue.get("body") or "")
        declared = wait_lines.write(body, wait_lines.Change(declare=True))
        if declared == body:
            return self._said(
                ALREADY, waiting, waiting, f"#{waiting} already declares that it waits for nothing"
            )
        failed = self._write_body(waiting, declared)
        if failed is not None:
            return self._said(FAILED, waiting, waiting, f"nothing was written: {failed}")
        self._reader.forget(waiting)
        return self._said(
            WRITTEN,
            waiting,
            waiting,
            f"#{waiting} declares that it waits for nothing",
            (f"#{waiting}'s body",),
        )

    # ---- helpers -----------------------------------------------------------------

    def targets_for(self, body: str, awaited: int) -> tuple[int, ...] | str:
        """The issues a wait on issue ``awaited`` from an issue whose body is ``body``
        is written on: the awaited issue, and across an integration branch's edge the
        branch's owner too (DEC-085 point 1), or why the owner cannot be told."""
        known = self._reader.record(awaited)
        if isinstance(known, containment.UnreadIssue):
            return (awaited,)
        slug = integration_slug(str(known.issue.get("body") or ""))
        if slug is None or slug == integration_slug(body):
            return (awaited,)
        owner = self._reader.owner_of(awaited, slug)
        if isinstance(owner, str):
            return f"#{awaited} is on `integration/{slug}`, and {owner}"
        return (awaited,) if owner == awaited else (awaited, owner)

    def _targets(self, record: containment.IssueRecord, awaited: int) -> tuple[int, ...] | str:
        return self.targets_for(str(record.issue.get("body") or ""), awaited)

    def _removal_targets(
        self, record: containment.IssueRecord, awaited: int
    ) -> tuple[int, ...] | str:
        """The issues a removal of a wait on issue ``awaited`` takes the wait off, or
        why they cannot be told. An awaited record that could not be read cannot
        tell whether the wait crosses an integration branch's edge, so it leaves
        them untold, where the checks of an added wait refuse it first."""
        known = self._reader.record(awaited)
        if isinstance(known, containment.UnreadIssue) and not known.not_issue:
            return f"#{awaited}'s record could not be read ({known.detail})"
        return self._targets(record, awaited)

    def _unlisted(self, waiting: int) -> str | None:
        """Why issue ``waiting``'s own waits cannot be listed whole, or None where they
        can: its blocked-by links could not be read, and the tracker was not
        established to have none."""
        links = self._reader.links(waiting)
        if links.status == waits.FAILED:
            return f"#{waiting}'s blocked-by links could not be read: {links.why}"
        return None

    def _linked(self, waiting: int, record: containment.IssueRecord) -> set[int]:
        """The issues of this repository issue ``waiting`` is linked as blocked by,
        as this run read them; none where the read failed, so a write is tried."""
        links = self._reader.links(waiting)
        if links.status != waits.READ:
            return set()
        here = record.issue.get("repository")
        return {
            item.number
            for item in links.items
            if not item.pull_request
            and (item.repository is None or here is None or item.repository.lower() == here.lower())
        }

    def _link(self, waiting: int, target: int, *, add: bool) -> wait_links.LinkWrite:
        known = self._reader.record(target)
        database_id = (
            known.issue.get("database_id") if isinstance(known, containment.IssueRecord) else None
        )
        if not isinstance(database_id, int):
            return wait_links.LinkWrite(
                wait_links.FAILED,
                f"the link to #{target} could not be written: its id could not be read",
            )
        write = wait_links.add if add else wait_links.remove
        return write(
            self._config,
            waiting=waiting,
            awaited=target,
            awaited_id=database_id,
            gh_call=self._gh_call,
        )

    def _write_body(self, number: int, body: str) -> str | None:
        """Write issue ``number``'s body, stamped with one provenance footer (ADR-037),
        or say why it could not be written."""
        stamped = provenance.stamp(body, provenance.read_versions(self._capability_root))
        with tempfile.NamedTemporaryFile("w", suffix=".md", encoding="utf-8", delete=False) as f:
            f.write(stamped)
            path = f.name
        try:
            argv = ["gh", "issue", "edit", str(number), "--body-file", path]
            try:
                proc = (self._gh_call or _gh_call)(argv, self._config)
            except FileNotFoundError:
                return f"#{number}'s body could not be written: `gh` is not on PATH"
        finally:
            with contextlib.suppress(OSError):
                Path(path).unlink(missing_ok=True)
        if proc.returncode != 0:
            said = (proc.stderr or "").strip().splitlines()
            words = f" ({said[-1]})" if said else ""
            return f"#{number}'s body could not be written: gh exited {proc.returncode}{words}"
        return None

    def _form(self) -> str:
        if self.textual:
            return "typed lines"
        return "links" if self._key_on else "links, named in its Dependencies section too"

    def _stopped(
        self,
        waiting: int,
        awaited: int,
        done: list[str],
        steps: list[str],
        why: str,
        *,
        no_links: bool = False,
    ) -> Written:
        left = tuple(step for step in steps if step not in done)
        if not done:
            return Written(
                FAILED, waiting, awaited, f"nothing was written: {why}", (), left, no_links
            )
        detail = (
            f"cut short: written {', '.join(done)}; not written {', '.join(left)}: {why}. "
            "Writing the same change again completes it"
        )
        return Written(CUT_SHORT, waiting, awaited, detail, tuple(done), left, no_links)

    @staticmethod
    def _said(
        outcome: str, waiting: int, awaited: int, detail: str, done: Sequence[str] = ()
    ) -> Written:
        return Written(outcome, waiting, awaited, detail, tuple(done))
