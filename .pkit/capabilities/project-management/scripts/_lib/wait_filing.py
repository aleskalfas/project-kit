"""What filing an issue and editing its body report of its waits
([pkit:ADR-109] point 8, [project-management:DEC-085-issue-waits] points 4, 6, 7
and 11).

``create-issue`` and ``edit-issue`` file or write a body a person gives as given. A
typed ``Blocked by: #N`` line in it is a line typed into a body, not a wait the
writer writes (DEC-085 point 4), so neither the writer's refusals nor the bar on a
typed line where links are selected refuse it (ADR-109 point 8). :func:`check`
compares the issues the body's typed lines await before and after, and reports
each issue the body adds that the writer would refuse, or that lies in the form the
project did not select, with how to record it in the selected form. A line
reworded, awaiting the issues it awaited, reports nothing anew.

On a Task it also reports:

- **a Task that declares neither** a wait nor that it waits for nothing (DEC-085
  point 6). With the key on, a hard reject: the filing, or the edit that would leave
  the Task so, is refused. With the key off, a warning. Where the key could not be
  read, the filing or edit goes on as with the key off, and says it would be
  refused with the key on (ADR-109 point 10).
- **each hint of a wait** no wait of the Task names (DEC-085 point 7), a warning:
  text that names an open issue as something the Task comes after, as in "after #N
  lands", "once #N" or "needs #N", and a record the branch the Task's change merges
  into does not hold as accepted, a superseded one among them. A record the Task's
  own change carries is no hint: one whose file the Task's own branch,
  ``<type>/<N>-<slug>`` here or at a remote this clone knows, changes since it left
  that branch. Which issue proposes any other record cannot be told from the body,
  so each such record is flagged.

``validate-issue`` reports the hints of a Task's body too (:func:`hints`), since
DEC-085 point 7 flags them wherever the capability validates a Task's body.

Each finding is ``(severity, label, detail)``, as the body rules give them
(``_lib/body_rules``). Nothing here writes.
"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from _lib import (
    backbone,
    body_rules,
    body_sections,
    containment,
    decision_ids,
    default_branch,
    provenance,
    sync_switch,
    wait_lines,
    wait_writes,
    waits,
    waits_key,
)
from _lib.lifecycle_inference import integration_slug

#: The labels of what this module reports.
REFUSED_LINE = "body.waits.refused-line"
OTHER_FORM = "body.waits.other-form"
UNDECLARED = "body.waits.undeclared"
UNTOLD = "body.waits.untold"
KEY_UNREAD = "body.waits.key-unread"
HINT = "body.waits.hint"

HARD_REJECT = "hard-reject"
WARNING = "warning"

Finding = body_rules.Finding

#: A hint of a wait on an issue: words that place the Task after it, then the issue.
_HINT = re.compile(
    r"\b(?:after|once|until|needs?|requires?|depends\s+on|waits?\s+(?:on|for)|"
    r"comes\s+after|follows?|following)\s+#(\d{1,9})\b",
    re.IGNORECASE,
)
_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
_CODE_SPAN = re.compile(r"(`+)(?:(?!\1).)+?\1")
_STATUS = re.compile(r"^status:\s*(\S+)\s*$")

#: The status of each record a body cites, as the branch a Task's change merges into
#: holds it: its status, or None where the branch does not hold it; or why the
#: statuses could not be read. Asked with the ids and the integration branch's slug
#: the body names, None for the default branch.
RecordStates = Callable[[Sequence[str], str | None], Mapping[str, str | None] | str]


@dataclass(frozen=True)
class Body:
    """A body a command files or writes, with what the checks need of it.

    ``before`` is the body an edit replaces, None at filing. ``issue`` is the issue's
    number, None at filing, where ``parents`` names the parents it is filed under.
    ``waits_on`` are the waits the command writes with it through the writer,
    ``removes`` those it removes, and ``declares`` whether it writes the declaration
    that the Task waits for nothing."""

    body: str
    before: str | None
    issue: int | None
    task: bool
    parents: tuple[int, ...] = ()
    waits_on: tuple[int, ...] = ()
    removes: tuple[int, ...] = ()
    declares: bool = False


def check(
    given: Body,
    *,
    writer: wait_writes.Writer,
    reader: waits.Reader,
    key: waits_key.Key,
    records: RecordStates | None = None,
) -> list[Finding]:
    """What the waits of ``given`` report, as the module docstring says."""
    findings = _typed_lines(given, writer)
    if given.task:
        findings += _declared(given, reader, key)
        findings += _hints(given, writer, reader, records)
    return findings


# ---- the typed lines a body adds --------------------------------------------------


def _typed_lines(given: Body, writer: wait_writes.Writer) -> list[Finding]:
    before = waits.section(given.before or "", own=given.issue).typed if given.before else ()
    had = {_key(line) for line in before}
    findings: list[Finding] = []
    seen: set[str] = set()
    for line in waits.section(given.body, own=given.issue).typed:
        key = _key(line)
        if key in had or key in seen:
            continue
        seen.add(key)
        shown = line.line.strip()
        if line.issue is None:
            why = f"{line.reference} names no issue of this repository"
        else:
            why = writer.check(given.issue, line.issue, parents=given.parents)
        if why is not None:
            findings.append(
                (
                    WARNING,
                    REFUSED_LINE,
                    f"the line `{shown}` records a wait the writer would refuse: {why}. "
                    "Fix or remove the line.",
                )
            )
        if not writer.textual and line.issue is not None:
            findings.append((WARNING, OTHER_FORM, _other_form(given, shown, line.issue)))
    return findings


def _key(line: body_sections.TypedLine) -> str:
    return f"#{line.issue}" if line.issue is not None else line.reference


def _other_form(given: Body, shown: str, awaited: int) -> str:
    how = (
        f"`pkit pm edit-issue {given.issue} --add-wait {awaited}`"
        if given.issue is not None
        else f"`--waits-on {awaited}` when filing"
    )
    return (
        f"the line `{shown}` records a wait as a typed line, the form the project did not "
        f"select: record it as a blocked-by link, with {how}, and remove the line"
    )


# ---- the declaration ---------------------------------------------------------------


def _declared(given: Body, reader: waits.Reader, key: waits_key.Key) -> list[Finding]:
    section = waits.section(given.body, own=given.issue)
    if section.declarations or given.declares:
        return []
    removed = set(given.removes)
    if any(line.issue not in removed for line in section.typed):
        return []
    if any(number not in removed for number in given.waits_on):
        return []
    if given.issue is not None:
        links = reader.links(given.issue)
        if links.status == waits.FAILED:
            return [
                (
                    WARNING,
                    UNTOLD,
                    f"whether #{given.issue} declares its waits could not be told: its body "
                    f"records none, and its blocked-by links could not be read ({links.why})",
                )
            ]
        if any(item.number not in removed for item in links.items):
            return []
    who = f"#{given.issue}" if given.issue is not None else "the Task"
    detail = (
        f"{who} declares neither a wait nor that it waits for nothing: record its waits "
        f"(`--waits-on <N>` when filing, `--add-wait <N>` when editing), or declare "
        f"`{wait_lines.declaration_text()}` in its `## {wait_lines.SECTION}` section "
        "(`--waits-on-nothing`) (DEC-085 point 6)"
    )
    if key.on:
        return [(HARD_REJECT, UNDECLARED, detail)]
    if key.unread:
        return [
            (WARNING, KEY_UNREAD, key.said),
            (WARNING, UNDECLARED, f"{detail}; the checks, once on, refuse it"),
        ]
    return [
        (WARNING, UNDECLARED, f"{detail}; once the project turns its checks on, they refuse it")
    ]


# ---- hints of a wait ---------------------------------------------------------------


def hints(
    given: Body,
    *,
    writer: wait_writes.Writer,
    reader: waits.Reader,
    records: RecordStates | None = None,
) -> list[Finding]:
    """The hints of a wait in a Task's body ``given`` that no wait of the Task names,
    each a warning (DEC-085 point 7): what ``validate-issue`` reports of the waits."""
    return _hints(given, writer, reader, records) if given.task else []


def _hints(
    given: Body,
    writer: wait_writes.Writer,
    reader: waits.Reader,
    records: RecordStates | None,
) -> list[Finding]:
    text = _readable(given.body)
    hinted = list(dict.fromkeys(int(m.group(1)) for m in _HINT.finditer(text)))
    findings: list[Finding] = []
    if hinted:
        waited = waited_on(given, reader)
        chain = set(given.parents)
        if given.issue is not None:
            chain.add(given.issue)
            ancestors = writer.ancestors(given.issue)
            if not isinstance(ancestors, str):
                chain.update(ancestors)
        for number in hinted:
            if number in chain or number in waited:
                continue
            record = reader.record(number)
            if isinstance(record, containment.UnreadIssue):
                if record.not_issue:
                    continue
                state = f"its state could not be read ({record.detail})"
            elif record.issue.get("state") != "OPEN":
                continue
            else:
                state = "it is open"
            findings.append(
                (
                    WARNING,
                    HINT,
                    f"the body places the Task after #{number}, and {state}, yet no wait of "
                    f"the Task names it: record the wait, or reword the text (DEC-085 point 7)",
                )
            )
    if records is not None:
        findings += _record_hints(given, records)
    return findings


def waited_on(given: Body, reader: waits.Reader) -> set[int]:
    """The issues a wait of the issue names, as the body and the command record them:
    its typed lines, the waits the command writes and, for an issue already filed,
    its links, less the waits the command removes. The claims on deferred builds read
    them too (``_lib/claim_filing``)."""
    section = waits.section(given.body, own=given.issue)
    waited = {line.issue for line in section.typed if line.issue is not None}
    waited.update(given.waits_on)
    if given.issue is not None:
        links = reader.links(given.issue)
        waited.update(item.number for item in links.items)
    return waited - set(given.removes)


def _record_hints(given: Body, records: RecordStates) -> list[Finding]:
    cited = decision_ids.cited(given.body)
    if not cited:
        return []
    slug = integration_slug(given.body)
    states = records(cited, slug)
    branch = f"`integration/{slug}`" if slug else "the default branch"
    if isinstance(states, str):
        return [
            (
                WARNING,
                HINT,
                f"whether the records the body cites are accepted on {branch} could not be "
                f"told: {states}",
            )
        ]
    findings: list[Finding] = []
    for record in cited:
        if record not in states:
            continue
        state = states[record]
        if state == "accepted":
            continue
        held = "does not hold it" if state is None else f"holds it as {state}"
        remedy = (
            "cite the record that supersedes it, or reword the text"
            if state == "superseded"
            else "record a wait on the issue whose change proposes it, or reword the text"
        )
        findings.append(
            (
                WARNING,
                HINT,
                f"the body cites {record}, and {branch} {held}, so the Task's work may rest on "
                f"a record not accepted: {remedy} (DEC-085 point 7)",
            )
        )
    return findings


def _readable(body: str) -> str:
    """The body as its hints are read: no footer, HTML comments, fenced code blocks
    or code spans."""
    text = _COMMENT.sub(" ", provenance.strip_footer(body))
    return "\n".join(_CODE_SPAN.sub(" ", line) for line in body_rules.lines_outside_fences(text))


# ---- the records' statuses ---------------------------------------------------------


def record_states(
    root: Path,
    *,
    issue: int | None = None,
    lookup: decision_ids.Reader | None = None,
    run: Callable[..., subprocess.CompletedProcess[str]] = backbone.run,
    git: sync_switch.Git | None = None,
) -> RecordStates:
    """The reader of record statuses for :func:`check`, at the repository ``root``:
    each cited record's path from the backbone (``pkit refs lookup``, through
    ``lookup``, which a command shares with its check of the ids a body cites), and
    its status as the branch holds it, from git objects. Where the records could not
    be looked up, it gives no status, since the check of the cited ids says so. Nor
    does it give one for a record whose file the branch of ``issue``'s own work
    changes, which that work carries (DEC-085 point 7)."""

    def states(ids: Sequence[str], slug: str | None) -> Mapping[str, str | None] | str:
        reading = (lookup or decision_ids.lookup)(ids)
        if isinstance(reading, decision_ids.NotChecked) or not reading.paths:
            return {}
        at, why = _commit(root, slug, run, git)
        if at is None:
            return why
        runner = git or _git(root)
        own = _own_paths(runner, at, issue) if issue is not None else set()
        return {
            record: status_at_commit(runner, at, path)
            for record, path in reading.paths.items()
            if path not in own
        }

    return states


#: A branch of an issue's work, ``<type>/<N>-<slug>``, as the issue branch names it.
_ISSUE_BRANCH = re.compile(r"^[a-z][a-z0-9-]*/(\d+)-[A-Za-z0-9._-]+$")


def _own_paths(runner: sync_switch.Git, at: str, issue: int) -> set[str]:
    """The files the branch of ``issue``'s own work changes since it left the commit
    ``at``: a branch of this clone, or a remote's branch this clone knows, named
    ``<type>/<issue>-<slug>``."""
    listed = _call(runner, ["for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes"])
    if listed is None or listed.returncode != 0:
        return set()
    paths: set[str] = set()
    for ref in listed.stdout.split():
        if ref.startswith("refs/heads/"):
            name = ref.removeprefix("refs/heads/")
        elif ref.startswith("refs/remotes/"):
            name = ref.removeprefix("refs/remotes/").partition("/")[2]
        else:
            continue
        m = _ISSUE_BRANCH.match(name)
        if m is None or int(m.group(1)) != issue:
            continue
        diff = _call(runner, ["diff", "--name-only", "--no-renames", f"{at}...{ref}"])
        if diff is not None and diff.returncode == 0:
            paths.update(line for line in diff.stdout.splitlines() if line)
    return paths


def _commit(
    root: Path,
    slug: str | None,
    run: Callable[..., subprocess.CompletedProcess[str]],
    git: sync_switch.Git | None,
) -> tuple[str | None, str]:
    """The commit of the branch a Task's change merges into, or None and why not."""
    try:
        branch = default_branch.read(cwd=root, run=run).default_branch
    except default_branch.Unanswered as exc:
        return None, f"the default branch could not be read: {exc}"
    if slug is None:
        if branch.commit is None:
            return None, f"the default branch `{branch.name}` resolves to no commit"
        return branch.commit, ""
    names = [f"integration/{slug}"]
    if branch.resolved == "remote" and branch.ref and "/" in branch.ref:
        names.insert(0, f"{branch.ref.split('/', 1)[0]}/integration/{slug}")
    runner = git or _git(root)
    for name in names:
        proc = _call(runner, ["rev-parse", "--verify", "--quiet", f"{name}^{{commit}}"])
        if proc is not None and proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip(), ""
    return None, f"`integration/{slug}` resolves to no commit here; fetch it"


def status_at_commit(runner: sync_switch.Git, commit: str, path: str) -> str | None:
    """The ``status`` the front matter of the record at ``path`` gives at ``commit``,
    read through the git call ``runner``, its quotes left off; or None where the
    commit holds no such file or gives no status."""
    listed = _call(runner, ["ls-tree", "-z", "--full-tree", "--name-only", commit, "--", path])
    if listed is None or listed.returncode != 0 or path not in listed.stdout.split("\0"):
        return None
    shown = _call(runner, ["cat-file", "blob", f"{commit}:{path}"])
    if shown is None or shown.returncode != 0:
        return None
    lines = shown.stdout.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if match := _STATUS.match(line):
            return match.group(1).strip("\"'") or None
    return None


def _git(root: Path) -> sync_switch.Git:
    def run(args: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True, text=True, check=False
        )

    return run


def _call(runner: sync_switch.Git, args: list[str]) -> subprocess.CompletedProcess[str] | None:
    try:
        return runner(args)
    except (OSError, subprocess.SubprocessError):
        return None
