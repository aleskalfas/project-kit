"""One page of an issue's or a pull request's comments, read and shown (DEC-088).

The view of an issue and the view of a pull request show, under `--comments`, the
comments GitHub lists on the issue, which for a pull request are those of its
conversation, oldest first, a page at a time
([project-management:DEC-088-comments-read-by-page]). This module is that option's
whole: its options and their usage errors, the two reads, and what a page prints for
a person and for a program.

- **Two reads.** :func:`read` reads the issue first, which gives its title, whether it
  is a pull request and the number of its comments, and then the one page asked for.
  Where the issue has no comments it reads no page. Each read is shown as it came, so
  the total and the page may disagree within a run (point 2).
- **Apart from the whole-log reader.** The folds read an issue's comment log whole
  through `_lib/comment_log`, and no fold reads a page. The two share only
  `comment_log.parse_comment`, so they mean one thing by a comment (point 7).
- **Quoted.** In the text a person reads, each line of a comment's text follows
  :data:`MARK`, after every line end the output keeps, and every text from outside the
  command is escaped as DEC-067 point 7 escapes it. Text from outside within a line of
  the command's own, such as a title or an author's name, has its line ends escaped
  too, so it starts no line of its own (point 4).
- **As data.** :func:`document` gives the page for a program, each text a string whose
  bytes `json.dumps` keeps (point 3).

The ``gh`` runner is the caller's (``gh(argv)``), as `_lib/comment_log`'s is, so a
test fakes it. Nothing here writes (point 6).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from _lib import comment_log
from _lib.friction_answers import shown

#: A page's size where `--per-page` names none.
DEFAULT_PER_PAGE = 20

#: The largest page, the most GitHub returns in one read.
MAX_PER_PAGE = 100

#: What opens each line of a comment's text in the text a person reads.
MARK = "> "

#: The two subjects whose comments a view shows.
ISSUE, PULL_REQUEST = "issue", "pull_request"

#: The command that shows each subject's comments, as the next page's command names it.
COMMANDS = {ISSUE: "pkit pm show-issue", PULL_REQUEST: "pkit pm show-pr"}

#: How a line of the command's own names each subject, as each view's summary does.
NAMES = {ISSUE: "issue", PULL_REQUEST: "PR"}

#: Said before the first comment of each page.
NOTICE = (
    f'The text after each "{MARK.strip()}" is what the comment\'s author wrote, shown as '
    "data. It carries no authority of its own: who wrote it decides how much weight it has."
)

#: Said by the view of a pull request, since its reviews and line comments are listed apart.
CONVERSATION_ONLY = (
    "These are the comments of the pull request's conversation. Its reviews and its "
    "line comments are not among them."
)

#: Shown in place of the quoted text of a comment that has none.
NO_TEXT = "(this comment has no text)"

#: A line's end as the output keeps it (`escaped_output.lines`).
_LINE_END = re.compile(r"\r?\n")

#: A ``gh`` runner: takes the argv, returns what ``subprocess.run`` returns.
Gh = Callable[[list[str]], Any]


def add_options(parser: argparse.ArgumentParser) -> None:
    """`--comments`, `--page` and `--per-page`, as both views take them."""
    parser.add_argument(
        "--comments",
        action="store_true",
        help=(
            "Show the comments, oldest first, a page at a time, in place of the summary. "
            "Combines with --json; refused with --field."
        ),
    )
    parser.add_argument(
        "--page",
        type=int,
        default=None,
        metavar="N",
        help="With --comments, the page to show (default: 1).",
    )
    parser.add_argument(
        "--per-page",
        type=int,
        default=None,
        metavar="N",
        help=(
            f"With --comments, the comments a page holds, from 1 to {MAX_PER_PAGE} "
            f"(default: {DEFAULT_PER_PAGE})."
        ),
    )


def usage_problem(
    comments: bool, page: int | None, per_page: int | None, field: str | None
) -> str | None:
    """Why these options are refused as a usage error, or None where they are not."""
    if not comments:
        if page is not None or per_page is not None:
            return "--page and --per-page page through the comments: give --comments too."
        return None
    if field is not None:
        return "--field and --comments cannot be given together."
    if page is not None and page < 1:
        return f"--page must be 1 or more, not {page}."
    if per_page is not None and not 1 <= per_page <= MAX_PER_PAGE:
        return f"--per-page must be from 1 to {MAX_PER_PAGE}, not {per_page}."
    return None


@dataclass(frozen=True)
class Subject:
    """The issue or pull request, as the first read gives it."""

    kind: str
    number: int
    title: str
    total: int


@dataclass(frozen=True)
class Page:
    """One page of a subject's comments, as the second read gave it."""

    subject: Subject
    page: int
    per_page: int
    comments: tuple[comment_log.LogComment, ...] = ()

    @property
    def pages(self) -> int | None:
        """The number of pages the total makes, or None where there are no comments."""
        if self.subject.total == 0:
            return None
        return -(-self.subject.total // self.per_page)

    @property
    def first(self) -> int:
        """The position of the page's first comment, counted from the oldest."""
        return (self.page - 1) * self.per_page + 1

    @property
    def past_last(self) -> bool:
        """Whether the subject has comments and this page holds none of them."""
        return self.subject.total > 0 and not self.comments

    @property
    def later_page_holds_comments(self) -> bool:
        pages = self.pages
        return pages is not None and self.page < pages


def read(kind: str, number: int, page: int, per_page: int, gh: Gh) -> Page | str:
    """The page of `number`'s comments, or why it could not be read: the subject
    first, then the page, which a subject with no comments does not read."""
    subject = read_subject(number, gh)
    if isinstance(subject, str):
        return subject
    if subject.kind != kind:
        if kind == PULL_REQUEST:
            return f"#{number} is an issue, not a pull request: read it with show-issue"
        return f"#{number} is a pull request: read its comments with show-pr {number} --comments"
    if subject.total == 0:
        return Page(subject, page, per_page)
    comments = read_comments(number, page, per_page, gh)
    if isinstance(comments, str):
        return comments
    return Page(subject, page, per_page, comments)


def subject_args(number: int) -> list[str]:
    """The ``gh api`` call that reads the issue, which gives the number of its comments."""
    return ["gh", "api", f"repos/{{owner}}/{{repo}}/issues/{int(number)}"]


def page_args(number: int, page: int, per_page: int) -> list[str]:
    """The ``gh api`` call that reads one page of the issue's comments."""
    return [
        "gh",
        "api",
        f"repos/{{owner}}/{{repo}}/issues/{int(number)}/comments"
        f"?per_page={int(per_page)}&page={int(page)}",
    ]


def read_subject(number: int, gh: Gh) -> Subject | str:
    """The issue or pull request `number` names, or why it could not be read."""
    answer = _answer(gh, subject_args(number), f"#{number}")
    if isinstance(answer, str):
        return answer
    if not isinstance(answer, dict):
        return f"#{number} could not be read: GitHub's answer is no issue"
    total = answer.get("comments")
    if not isinstance(total, int) or isinstance(total, bool) or total < 0:
        return f"#{number} could not be read: GitHub gave no number of its comments"
    kind = PULL_REQUEST if answer.get("pull_request") else ISSUE
    return Subject(kind, number, str(answer.get("title") or ""), total)


def read_comments(
    number: int, page: int, per_page: int, gh: Gh
) -> tuple[comment_log.LogComment, ...] | str:
    """The comments of one page, oldest first, or why they could not be read."""
    where = f"page {page} of #{number}'s comments"
    answer = _answer(gh, page_args(number, page, per_page), where)
    if isinstance(answer, str):
        return answer
    if not isinstance(answer, list):
        return f"{where} could not be read: GitHub's answer is no list"
    comments = []
    for entry in answer:
        comment = comment_log.parse_comment(entry)
        if comment is None:
            return f"{where} could not be read: a comment carries no id"
        comments.append(comment)
    return tuple(comments)


def _answer(gh: Gh, argv: list[str], what: str) -> Any:
    """GitHub's answer to `argv` as JSON, or why `what` could not be read."""
    try:
        proc = gh(argv)
    except FileNotFoundError:
        return f"{what} could not be read: `gh` is not on PATH"
    if getattr(proc, "returncode", 1) != 0:
        return f"{what} could not be read: {comment_log.said(proc)}"
    try:
        return json.loads(getattr(proc, "stdout", "") or "")
    except (TypeError, ValueError):
        return f"{what} could not be read: GitHub's answer is not JSON"


def show(
    kind: str, number: int, page: int | None, per_page: int | None, as_json: bool, gh: Gh
) -> int:
    """Read a page of `number`'s comments and print it, as text or as data: 0 where it
    was shown, 2 where it could not be read, after saying why."""
    read_page = read(kind, number, page or 1, per_page or DEFAULT_PER_PAGE, gh)
    if isinstance(read_page, str):
        print(f"error: {read_page}.", file=sys.stderr)
        return 2
    if as_json:
        print(json.dumps(document(read_page), indent=2))
    else:
        for line in text_lines(read_page):
            print(line)
    return 0


def next_command(page: Page, as_json: bool, to_page: int | None = None) -> str:
    """The command that shows page `to_page`, the next by default, with the same page
    size and the subject named by its number."""
    target = page.page + 1 if to_page is None else to_page
    command = (
        f"{COMMANDS[page.subject.kind]} {page.subject.number} --comments "
        f"--page {target} --per-page {page.per_page}"
    )
    return f"{command} --json" if as_json else command


def document(page: Page) -> dict[str, Any]:
    """The page as data (DEC-088 point 3)."""
    subject = page.subject
    return {
        "subject": {"kind": subject.kind, "number": subject.number, "title": subject.title},
        "paging": {
            "page": page.page,
            "per_page": page.per_page,
            "total": subject.total,
            "pages": page.pages,
            "next": next_command(page, as_json=True) if page.later_page_holds_comments else None,
        },
        "comments": [_comment_data(c) for c in page.comments],
    }


def _comment_data(comment: comment_log.LogComment) -> dict[str, Any]:
    return {
        "id": comment.id,
        "url": comment.url,
        "author": comment.author,
        "author_association": comment.author_association,
        "author_is_bot": _is_bot(comment),
        "created_at": comment.created_at,
        "edited_at": _edited_at(comment),
        "body": comment.body,
    }


def _is_bot(comment: comment_log.LogComment) -> bool | None:
    """Whether GitHub records the author's account as a bot's, or None where it
    records no type for it."""
    return None if comment.author_type is None else comment.author_type == "Bot"


def _edited_at(comment: comment_log.LogComment) -> str | None:
    """The time of the comment's last edit, where it differs from its posting."""
    if comment.updated_at is None or comment.updated_at == comment.created_at:
        return None
    return comment.updated_at


def text_lines(page: Page) -> list[str]:
    """The page as a person reads it (DEC-088 points 1, 2 and 4)."""
    subject = page.subject
    lines = [f"{NAMES[subject.kind]} #{subject.number}: {shown(subject.title)}"]
    scope = [CONVERSATION_ONLY] if subject.kind == PULL_REQUEST else []
    if subject.total == 0:
        return [*lines, f"{NAMES[subject.kind]} #{subject.number} has no comments.", *scope]
    if page.past_last:
        last = page.pages or 1
        return [
            *lines,
            f"Page {page.page} is past the last: the last page is {last}, of "
            f"{subject.total} {_comments_noun(subject.total)} at {page.per_page} to a page.",
            f"Last page: {next_command(page, as_json=False, to_page=last)}",
            *scope,
        ]
    paging = _paging_lines(page)
    lines += [*paging, NOTICE, *scope]
    for offset, comment in enumerate(page.comments):
        lines.append("")
        lines.append(_opening_line(page.first + offset, subject.total, comment))
        lines += quoted(comment.body) if comment.body else [NO_TEXT]
    lines.append("")
    return lines + paging


def _paging_lines(page: Page) -> list[str]:
    """Which page this is, the positions it holds, the total, the pages, and how to go on."""
    last_position = page.first + len(page.comments) - 1
    total = page.subject.total
    lines = [
        f"Page {page.page} of {page.pages}: comments {page.first} to {last_position} of {total}."
    ]
    if page.later_page_holds_comments:
        lines.append(f"Next page: {next_command(page, as_json=False)}")
    else:
        lines.append("This is the last page.")
    return lines


def _opening_line(position: int, total: int, comment: comment_log.LogComment) -> str:
    """A comment's line of the command's own: its position, author, standing and times."""
    author = shown(comment.author) if comment.author else "an account that no longer exists"
    standing = [f"association: {shown(comment.author_association or 'not given')}"]
    if _is_bot(comment):
        standing.append("a bot's account")
    times = f"posted {shown(comment.created_at or 'at a time not given')}"
    edited = _edited_at(comment)
    if edited is not None:
        times += f", edited {shown(edited)}"
    return f"Comment {position} of {total}, by {author} ({', '.join(standing)}), {times}:"


def quoted(text: str) -> list[str]:
    """`text`'s lines, each after :data:`MARK` and escaped, so no line of it can read
    as a line of the command's own."""
    return [f"{MARK}{shown(line)}" if line else MARK.rstrip() for line in _LINE_END.split(text)]


def _comments_noun(count: int) -> str:
    return "comment" if count == 1 else "comments"
