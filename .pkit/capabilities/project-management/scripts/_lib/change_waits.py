"""What a change rests on that has not landed ([project-management:DEC-085-issue-waits]
point 9).

A change *rests on unfinished work* where it rests on work of another issue that has
not landed. Once a project turns the checks of waits on, the capability checks it
where it puts a Task's change up for review, and again before it merges it, and
refuses the change, as a hard reject, where it rests on another issue's work that has
not landed, the change does not close that issue, and no wait of its Task's own is
on that issue, or, across an integration branch's edge, on the branch's owner. The
change rests on an issue's work where it:

- **cites** a record that the branch it merges into does not hold as accepted, which
  that issue's change proposes. A change cites a record where a line it adds to its
  files names it in a form no other record answers to (``_lib/decision_ids.cited``):
  a core, project or architecture record by its id, a capability's decision with its
  capability's name. The issue whose change proposes a record is the one an open pull
  request closes whose files hold the record. A record the change carries itself is
  its own work, and needs no wait. Where no open pull request holds it, which issue
  proposes it cannot be told, and that is warned of, never refused: work the check
  cannot see is held only by the wait whoever finds it records.

  A line that only shows an example cites nothing: a line of a file whose path one
  of the project's example paths matches, and, in a Markdown file, a line inside a
  fenced code block, one nested in a list item as CommonMark nests it among them,
  or the text of a code span. The example paths are the gitignore-style patterns
  :data:`EXAMPLES_KEY` lists in the capability's project configuration, read as the
  default branch holds it, so no change widens them to let itself pass. A Markdown
  file is read whole at the change's head, so a line the change adds inside a fence
  opened above it is known to be in one. Example paths that cannot be read leave out
  no file, and are warned of.
- **holds** commits of that issue's branch, ``<type>/<N>-<slug>``, the issue being a
  Task, which the default branch does not hold: a branch of this clone, or a remote's
  branch it knows, whose tip the default branch does not hold, and with which the
  change's head shares a commit that neither the default branch nor the branch the
  change merges into holds. A commit the branch it merges into holds is no commit the
  change carries, such as a sibling's under the same integration branch, whose work
  a Task under that branch rests on with no wait (DEC-085 point 8).

  Shared commits that are the change's own are left out: where the other branch holds
  the change's head, it was cut from the change, and holds no work the change rests
  on. Where each branch holds commits the other lacks, the commits alone cannot tell
  which was cut from which. The issue's branch is then left out where that issue waits
  on an issue the change closes, since it rests on the change; otherwise the refusal
  names both ways to record the wait.

**Whatever issues and their closes say,** a change that merges into the default
branch is refused, as a hard reject, where it cites a record of the project's own
that the default branch does not hold, unless the change carries that record
accepted. A record of the project's own is one the backbone does not mark as a copy
the project receives (``pkit refs lookup``); a record the default branch holds, at
whatever status, is left out. This check reads the default branch and the change
alone.

A record's file is found by the name every record takes, ``<id>-<slug>.md``, in the
folder of its kind: ``decisions/core`` for a core record, ``decisions/project`` for a
project record, a capability's ``decisions`` folder for its decisions, and any folder
for an architecture record, whose folder is the project's setting. Its status is its
front matter's, as each commit holds it.

Nothing here sets a severity of its own or reads the key: :func:`check` gives each
refusal and each warning, and the gates that call it refuse.
"""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pathspec

from _lib import body_rules, containment, decision_ids, sync_switch, wait_filing, waits
from _lib.gh import gh_run
from _lib.lifecycle_inference import integration_slug

#: A git call in the repository: its arguments after ``git``.
Git = Callable[[list[str]], "subprocess.CompletedProcess[str]"]
#: The open pull requests, each with its number, the issues it closes and its files,
#: as ``gh pr list --json number,closingIssuesReferences,files`` gives them; or why
#: they could not be read.
OpenPrs = Callable[[], "list[dict[str, Any]] | str"]
#: Whether each record a change cites is a copy the project receives, by its id.
Received = Callable[[Sequence[str]], Mapping[str, bool]]
#: The project's example paths as the configuration at a commit holds them, by the
#: commit; or why they could not be read.
Examples = Callable[[str], "tuple[str, ...] | str"]

#: The key of the capability's project configuration that lists the paths holding
#: tests or examples, whose lines cite no record (DEC-085 point 9).
EXAMPLES_KEY = "example_paths"

#: A branch of an issue's work, ``<type>/<N>-<slug>``, and its number.
_ISSUE_BRANCH = re.compile(r"^[a-z][a-z0-9-]*/(\d+)-[A-Za-z0-9._-]+$")
#: The folder of each kind of record, as a pattern of the path before its file.
_FOLDERS = {
    "COR": r"(?:^|/)decisions/core/",
    "PRJ": r"(?:^|/)decisions/project/",
    "ADR": r"(?:^|/)",
}
_RECORD = re.compile(r"(COR|PRJ|ADR)-(\d+)")
_DECISION = re.compile(r"([a-z][a-z0-9-]*[a-z0-9]):DEC-(\d+)")
#: A code span: a run of backticks, its text, and a run of as many.
_CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)")
#: Each character other than a newline that ``str.splitlines`` ends a line at, so
#: that a Markdown file's lines are numbered as git numbers them.
_OTHER_BREAKS = str.maketrans(dict.fromkeys("\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029", " "))
_MARKDOWN = (".md", ".markdown")
#: A hunk's header in a diff: where its lines start in each file, and how many.
_HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
#: How many open pull requests are read for the records they carry.
PR_LIMIT = 200


@dataclass(frozen=True)
class Change:
    """A change the gates check: its pull request's number, None before one is open;
    the branch it merges into and that branch's commit; its head; the default branch
    and its commit; the issues it closes; and the open Tasks among them."""

    pr: int | None
    base: str
    base_commit: str
    head: str
    default: str
    default_commit: str
    closes: tuple[int, ...]
    tasks: tuple[int, ...]


@dataclass(frozen=True)
class Found:
    """What :func:`check` found: each refusal, and each warning."""

    refusals: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


@dataclass
class _Rest:
    """An issue whose work the change rests on, and how, each a clause; and each
    branch of it that may have been cut from the change instead, which only the
    issue's wait can tell."""

    issue: int
    how: list[str] = field(default_factory=list)
    diverged: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class _Held:
    """An issue's branch with which the change's head shares commits that are not
    the change's own as far as the commits tell: the issue's number and the branch.
    ``diverged`` where each holds commits the other lacks, so that the branch may as
    well have been cut from the change."""

    issue: int
    name: str
    diverged: bool


def pattern(record: str) -> re.Pattern[str] | None:
    """The pattern of the path of record ``record``'s file, or None for an id that
    names no record this check can find."""
    if m := _RECORD.fullmatch(record):
        kind, number = m.groups()
        return re.compile(rf"{_FOLDERS[kind]}{kind}-{number}-[^/]*\.md$")
    if m := _DECISION.fullmatch(record):
        capability, number = m.groups()
        return re.compile(
            rf"(?:^|/)capabilities/{re.escape(capability)}/decisions/DEC-{number}-[^/]*\.md$"
        )
    return None


def check(
    change: Change,
    *,
    reader: waits.Reader,
    git: Git,
    open_prs: OpenPrs,
    received: Received,
    examples: Examples | None = None,
) -> Found:
    """What ``change`` rests on that has not landed, and what it cites that the
    default branch does not hold, as the module docstring says. ``examples`` reads
    the project's example paths; without it, the project names none."""
    reading = _Reading(change, git)
    refusals: list[str] = []
    warnings: list[str] = []
    diff = reading.diff()
    if isinstance(diff, str):
        return Found(refusals=(f"what the change adds could not be read: {diff}",))
    files, added = diff
    named = examples(change.default_commit) if examples is not None else ()
    if isinstance(named, str):
        warnings.append(
            f"the paths that hold tests or examples could not be read, so the lines of every "
            f"file are read for the records they cite: {named}"
        )
        named = ()
    citing = _citing(added, named, reading)
    if isinstance(citing, str):
        return Found(refusals=(f"what the change adds could not be read: {citing}",))
    cited: list[str] = []
    for lines in citing.values():
        cited.extend(decision_ids.cited("\n".join(lines)))
    cited = list(dict.fromkeys(cited))
    marked = received(cited) if cited else {}
    rests: dict[int, _Rest] = {}
    carriers: dict[str, list[int]] | str | None = None
    for record in cited:
        found = pattern(record)
        if found is None or marked.get(record):
            continue
        carried = [path for path, status in files.items() if status != "D" and found.search(path)]
        if change.base == change.default:
            refused = _default_refusal(change, record, found, carried, reading)
            if refused is not None:
                refusals.append(refused)
        status = reading.status(change.base_commit, found)
        if status == "accepted" or carried:
            continue
        if carriers is None:
            carriers = _carriers(open_prs, change.pr)
        if isinstance(carriers, str):
            warnings.append(
                f"the change cites {record}, which `{change.base}` {_holds(status)}, and which "
                f"issue's change proposes it could not be told: {carriers}"
            )
            continue
        issues = [n for path, numbers in carriers.items() if found.search(path) for n in numbers]
        if not issues:
            warnings.append(
                f"the change cites {record}, which `{change.base}` {_holds(status)}, and no open "
                "pull request carries it, so which issue's change proposes it cannot be told: "
                "where the change rests on it, record a wait on that issue (DEC-085 point 9)"
            )
            continue
        for issue in dict.fromkeys(issues):
            rest = rests.setdefault(issue, _Rest(issue))
            rest.how.append(f"cites {record}, which #{issue}'s change proposes")
    held = reading.branches()
    if isinstance(held, str):
        warnings.append(
            f"which issues' branches the change holds commits of could not be read: {held}"
        )
    else:
        for branch in held:
            if branch.issue in change.closes:
                continue
            if branch.diverged and _rests_on_change(reader, branch.issue, change.closes):
                continue
            rest = rests.setdefault(branch.issue, _Rest(branch.issue))
            rest.how.append(f"holds commits of #{branch.issue}'s branch `{branch.name}`")
            if branch.diverged:
                rest.diverged.append(branch.name)
    refusals += _unwaited(change, rests.values(), reader)
    return Found(tuple(refusals), tuple(warnings))


def _citing(
    added: Mapping[str, Sequence[tuple[int, str]]],
    patterns: Sequence[str],
    reading: _Reading,
) -> dict[str, list[str]] | str:
    """The lines the change adds that may cite a record, by each file, the lines that
    only show an example left out (DEC-085 point 9): each file one of the example
    paths' ``patterns`` matches, and the code of a Markdown file. Or why a Markdown
    file could not be read."""
    spec = pathspec.PathSpec.from_lines("gitignore", patterns) if patterns else None
    out: dict[str, list[str]] = {}
    for path, lines in added.items():
        if spec is not None and spec.match_file(path):
            continue
        if not path.lower().endswith(_MARKDOWN):
            out[path] = [text for _number, text in lines]
            continue
        text = reading.blob(path)
        if text is None:
            return f"`{path}` could not be read at `{reading.change.head}`"
        prose = _prose(text)
        out[path] = [prose.get(number, "") for number, _text in lines]
    return out


def _prose(text: str) -> dict[int, str]:
    """Each line of the Markdown ``text`` outside its fenced code blocks, a block
    nested in a list item among them, by its number from 1, the text of its code
    spans left out."""
    lines = "\n".join(line.translate(_OTHER_BREAKS) for line in text.split("\n"))
    return {
        index + 1: _CODE_SPAN.sub(" ", line)
        for index, line in body_rules.numbered_lines_outside_fences(lines, in_list_items=True)
    }


def _default_refusal(
    change: Change,
    record: str,
    found: re.Pattern[str],
    carried: Sequence[str],
    reading: _Reading,
) -> str | None:
    """Why a change into the default branch that cites ``record`` is refused: the
    default branch does not hold it, and the change does not carry it accepted."""
    if reading.status(change.default_commit, found, held_only=True) is not None:
        return None
    if carried and wait_filing.status_at_commit(reading.git, change.head, carried[0]) == "accepted":
        return None
    how = "carries it, not accepted" if carried else "does not carry it"
    return (
        f"the change cites {record}, a record of the project's own that the default branch "
        f"`{change.default}` does not hold, and the change {how}: a change into the default "
        "branch lands only on records it holds or the change carries accepted (DEC-085 point 9, "
        "COR-066 point 1)"
    )


def _unwaited(change: Change, rests: Collection[_Rest], reader: waits.Reader) -> list[str]:
    """The refusal of each issue the change rests on whose work has not landed, which
    the change does not close and no wait of its Tasks' own is on."""
    if not rests:
        return []
    waited: set[int] = set()
    slugs: list[str | None] = []
    for task in change.tasks:
        answer = reader.read(task, own_only=True)
        waited.update(wait.awaited for wait in answer.own_waits if wait.awaited is not None)
        record = reader.record(task)
        body = (
            ""
            if isinstance(record, containment.UnreadIssue)
            else str(record.issue.get("body") or "")
        )
        slugs.append(integration_slug(body))
    given = slugs[0] if slugs else None
    tasks = " or ".join(f"#{task}" for task in change.tasks) or "its Task"
    out: list[str] = []
    for rest in rests:
        if rest.issue in change.closes or rest.issue in waited:
            continue
        if _owner_waited(reader, rest.issue, given, waited):
            continue
        end, _why = reader.end(rest.issue, given)
        if end == waits.ENDED:
            continue
        first = change.tasks[0] if change.tasks else None
        how = f"`pkit pm edit-issue {first} --add-wait {rest.issue}`" if first else "a wait on it"
        reverse = ""
        if rest.diverged and first:
            cut = " or ".join(f"`{name}`" for name in rest.diverged)
            reverse = (
                f", or, where {cut} was cut from this change, record #{rest.issue}'s wait on "
                f"#{first} (`pkit pm edit-issue {rest.issue} --add-wait {first}`)"
            )
        out.append(
            f"the change {' and '.join(rest.how)}, whose work has not landed, and {tasks} does not "
            f"wait on #{rest.issue}: record the wait ({how}){reverse}, or close #{rest.issue} "
            "with this change (DEC-085 point 9)"
        )
    return out


def _rests_on_change(reader: waits.Reader, issue: int, closes: Collection[int]) -> bool:
    """Whether issue ``issue`` waits on an issue the change closes, its own wait or
    an ancestor's, so that its branch rests on the change."""
    return any(wait.awaited in closes for wait in reader.read(issue).waits)


def _owner_waited(reader: waits.Reader, issue: int, given: str | None, waited: set[int]) -> bool:
    """Whether a wait is on the owner of the integration branch issue ``issue`` is
    on, across that branch's edge (DEC-085 point 1)."""
    known = reader.issue(issue)
    if not isinstance(known, dict):
        return False
    slug = integration_slug(str(known.get("body") or ""))
    if slug is None or slug == given:
        return False
    owner = reader.owner_of(issue, slug)
    return isinstance(owner, int) and owner in waited


def _holds(status: str | None) -> str:
    return "does not hold" if status is None else f"holds as {status}"


def _carriers(open_prs: OpenPrs, own: int | None) -> dict[str, list[int]] | str:
    """The issues the open pull requests close, by each file they hold, this change's
    own left out; or why they could not be read."""
    listed = open_prs()
    if isinstance(listed, str):
        return listed
    out: dict[str, list[int]] = {}
    for pr in listed:
        if pr.get("number") == own:
            continue
        closing = [
            ref.get("number")
            for ref in pr.get("closingIssuesReferences") or ()
            if isinstance(ref, dict) and isinstance(ref.get("number"), int)
        ]
        for entry in pr.get("files") or ():
            path = entry.get("path") if isinstance(entry, dict) else None
            if isinstance(path, str):
                out.setdefault(path, []).extend(closing)
    return out


class _Reading:
    """The git reads of one check, each made once."""

    def __init__(self, change: Change, git: Git) -> None:
        self.change = change
        self.git = git
        self._trees: dict[str, list[str] | None] = {}

    def diff(self) -> tuple[dict[str, str], dict[str, list[tuple[int, str]]]] | str:
        """Each file the change touches with its status letter, and the lines it adds
        to each, each with its number in the file at the head, from the branch it
        merges into to its head."""
        span = f"{self.change.base_commit}...{self.change.head}"
        named = self.git(
            ["diff", "--no-color", "--no-ext-diff", "--no-renames", "--name-status", span]
        )
        if named.returncode != 0:
            return _said("git diff --name-status", named)
        files: dict[str, str] = {}
        for line in named.stdout.splitlines():
            status, _tab, path = line.partition("\t")
            if path:
                files[path] = status[:1]
        patch = self.git(
            ["diff", "--no-color", "--no-ext-diff", "--no-renames", "--unified=0", span]
        )
        if patch.returncode != 0:
            return _said("git diff", patch)
        added: dict[str, list[tuple[int, str]]] = {}
        current: str | None = None
        # How many lines of the hunk being read are still to come from each side, and
        # the number in the file at the head that the next added line takes.
        removed = adding = number = 0
        for line in patch.stdout.split("\n"):
            if removed or adding:
                if line.startswith("+"):
                    if current is not None:
                        added.setdefault(current, []).append((number, line[1:]))
                    adding -= 1
                    number += 1
                elif line.startswith("-"):
                    removed -= 1
                continue
            if hunk := _HUNK.match(line):
                old, start, new = hunk.groups()
                removed = int(old) if old is not None else 1
                adding = int(new) if new is not None else 1
                number = int(start)
            elif line.startswith("+++ "):
                target = line[4:]
                current = target[2:] if target.startswith("b/") else None
        return files, added

    def blob(self, path: str) -> str | None:
        """The text of the file at ``path`` at the change's head, or None where git
        cannot give it."""
        shown = self.git(["cat-file", "blob", f"{self.change.head}:{path}"])
        return shown.stdout if shown.returncode == 0 else None

    def tree(self, commit: str) -> list[str] | None:
        if commit not in self._trees:
            proc = self.git(["ls-tree", "-r", "-z", "--name-only", commit])
            self._trees[commit] = proc.stdout.split("\0") if proc.returncode == 0 else None
        return self._trees[commit]

    def status(self, commit: str, found: re.Pattern[str], *, held_only: bool = False) -> str | None:
        """The status of the record whose file ``found`` matches at ``commit``, or
        None where the commit holds no such file. With ``held_only``, any status of a
        file held, ``held`` where it gives none."""
        paths = [path for path in self.tree(commit) or () if path and found.search(path)]
        if not paths:
            return None
        status = wait_filing.status_at_commit(self.git, commit, paths[0])
        if status is None and held_only:
            return "held"
        return status

    def branches(self) -> list[_Held] | str:
        """Each issue's branch whose commits the change's head holds, and neither the
        default branch nor the branch the change merges into does, that are not the
        change's own, as the module docstring says."""
        default = self.change.default_commit
        listed = self.git(
            [
                "for-each-ref", "--format=%(refname) %(objectname)", "--no-merged", default,
                "refs/heads", "refs/remotes",
            ]
        )  # fmt: skip
        if listed.returncode != 0:
            return _said("git for-each-ref", listed)
        resolved = self.git(["rev-parse", "--verify", "--quiet", f"{self.change.head}^{{commit}}"])
        if resolved.returncode != 0:
            return _said("git rev-parse", resolved)
        head = resolved.stdout.strip()
        own = self._unlanded(head)
        if isinstance(own, str):
            return own
        found: dict[int, _Held] = {}
        for line in listed.stdout.splitlines():
            ref, _space, tip = line.strip().partition(" ")
            name = _branch_name(ref)
            m = _ISSUE_BRANCH.match(name or "")
            if name is None or m is None:
                continue
            issue = int(m.group(1))
            if issue in found or issue in self.change.closes:
                continue
            theirs = self._unlanded(tip)
            if isinstance(theirs, str):
                return theirs
            # The head and the branch share commits that have not landed. A branch
            # that holds the head was cut from the change, and shares only the
            # change's own. ``diverged`` where the head does not hold its tip either.
            if head in theirs or own.isdisjoint(theirs):
                continue
            found[issue] = _Held(issue, name, diverged=tip not in own)
        return [found[issue] for issue in sorted(found)]

    def _unlanded(self, commit: str) -> set[str] | str:
        """The commits ``commit``'s history holds that neither the default branch nor
        the branch the change merges into holds; or why git could not list them.
        Which commits two histories share is read from these lists, never from a
        merge-base, which a capability's script does not compute (COR-054 point 5)."""
        landed = (self.change.default_commit, self.change.base_commit)
        listed = self.git(["rev-list", commit, *(f"^{tip}" for tip in dict.fromkeys(landed))])
        if listed.returncode != 0:
            return _said("git rev-list", listed)
        return set(listed.stdout.split())


def _branch_name(ref: str) -> str | None:
    """The branch a ref names, its remote left out: ``feat/12-x`` for
    ``refs/heads/feat/12-x`` and ``refs/remotes/origin/feat/12-x``."""
    if ref.startswith("refs/heads/"):
        return ref.removeprefix("refs/heads/")
    if ref.startswith("refs/remotes/"):
        _remote, _slash, name = ref.removeprefix("refs/remotes/").partition("/")
        return name or None
    return None


def _said(what: str, proc: subprocess.CompletedProcess[str]) -> str:
    lines = [line for line in (proc.stderr or "").strip().splitlines() if line]
    return f"{what} exited {proc.returncode}" + (f" ({lines[-1]})" if lines else "")


# ---- the reads a gate hands the check ------------------------------------------


def git_in(root: Path) -> Git:
    """A git call in the repository ``root``."""

    def run(args: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True, text=True, check=False
        )

    return run


def open_prs_of(config: dict[str, Any]) -> OpenPrs:
    """The open pull requests, read once when first asked, with the issues each closes
    and its files."""
    asked: list[list[dict[str, Any]] | str] = []

    def read() -> list[dict[str, Any]] | str:
        if not asked:
            asked.append(_read_open_prs(config))
        return asked[0]

    return read


def _read_open_prs(config: dict[str, Any]) -> list[dict[str, Any]] | str:
    argv = [
        "gh", "pr", "list", "--state", "open", "--limit", str(PR_LIMIT),
        "--json", "number,closingIssuesReferences,files",
    ]  # fmt: skip
    try:
        proc = gh_run(argv, config, check=False)
    except FileNotFoundError:
        return "`gh` is not on PATH"
    if proc.returncode != 0:
        lines = [line for line in (proc.stderr or "").strip().splitlines() if line]
        return f"gh exited {proc.returncode}" + (f" ({lines[0]})" if lines else "")
    try:
        rows = json.loads(proc.stdout or "")
    except ValueError:
        return "gh's answer was not JSON"
    if not isinstance(rows, list):
        return "gh's answer was not a list of pull requests"
    if len(rows) >= PR_LIMIT:
        return f"there are {PR_LIMIT} open pull requests or more, past what is read"
    return [row for row in rows if isinstance(row, dict)]


def examples_of(capability_root: Path) -> Examples:
    """The project's example paths as the capability's project configuration at a
    commit holds them."""

    def read(commit: str) -> tuple[str, ...] | str:
        try:
            held = sync_switch.config_of(sync_switch.text_at(capability_root, commit))
        except sync_switch.Unread as exc:
            return str(exc)
        return examples_in(held)

    return read


def examples_in(config: Mapping[str, Any]) -> tuple[str, ...] | str:
    """The example paths the configuration ``config`` lists, none where it lists
    none; or why they are not a list of path patterns. No I/O."""
    value = config.get(EXAMPLES_KEY)
    if value is None:
        return ()
    if not isinstance(value, list) or not all(
        isinstance(item, str) and item.strip() for item in value
    ):
        return f"`{EXAMPLES_KEY}` must be a list of path patterns, got {value!r}"
    return tuple(item.strip() for item in value)


def received_of(lookup: decision_ids.Reader | None = None) -> Received:
    """Whether each record is a copy the project receives, as the backbone's lookup
    marks it; a record it does not answer is the project's own."""

    def read(ids: Sequence[str]) -> Mapping[str, bool]:
        reading = (lookup or decision_ids.lookup)(ids)
        if isinstance(reading, decision_ids.NotChecked):
            return {}
        return reading.received

    return read
