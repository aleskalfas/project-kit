"""Who wrote a comment, and whether it counts as the person's decision
([project-management:DEC-101-machine-notes-one-mechanism] point 4).

Facts, never a verdict: what a comment that passes counts as is its reader's to decide.
Each comparison of two accounts is the backbone's, through ``_lib/accounts``
([pkit:ADR-094] point 3), and a comparison or a read that gives no answer is told as
that, never as a no.

With :mod:`.write_check`, the part of the library that reads GitHub, so the package
names neither beside what it exports.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from typing import Any

# Both forms, since a test may put `_lib` itself on the import path.
try:
    from _lib import account_kind, accounts
    from _lib import document_keys as keys
except ImportError:  # pragma: no cover
    import account_kind  # type: ignore[no-redef]
    import accounts  # type: ignore[no-redef]
    import document_keys as keys  # type: ignore[no-redef]

from .write_check import WriteCheck


def is_own_unedited(comment: object) -> bool:
    """True when `comment` (a `gh … view --json comments` entry) was posted by
    the account `gh` posts as and has never been edited.

    Both fields come from GitHub itself: `viewerDidAuthor` is GitHub's answer to
    "did the viewer write this?" for whoever `gh` is logged in as, so no login is
    resolved or compared here; `includesCreatedEdit` is true once anyone has
    edited the comment. Anything else — a missing field, a non-boolean — counts
    as not-own, which makes the caller post again.

    "Own" is broader than "pkit wrote it": it is every comment that account
    wrote. See `_lib.audit.own_audit_posted` for why that is acceptable.
    """
    return (
        isinstance(comment, dict)
        and comment.get("viewerDidAuthor") is True
        and comment.get("includesCreatedEdit") is False
    )


@dataclass(frozen=True)
class Author:
    """The account a comment names as its author, with the type GitHub records for it,
    or None where the surface it was read from gives none."""

    login: str
    type: str | None = None

    @property
    def kind(self) -> str | None:
        """A user's account or a bot's, as ``_lib/account_kind`` names them, or None for
        a kind unknown."""
        return account_kind.of_record(self.login, self.type)

    def _given(self) -> dict[str, Any]:
        return accounts.typed(self.login, self.type)


def is_author(author: Author, login: str, *, run: accounts.Runner | None = None) -> str:
    """Whether ``author`` is the account ``login``, an entry or a value pkit holds, as
    the backbone's comparison answers: ``accounts.ONE``, ``TWO`` or ``CANNOT_TELL``."""
    return accounts.compare(author._given(), accounts.entry(login), run=run)


# ---- the decision-author check -------------------------------------------------------


class Standing(Enum):
    """What the decision-author check makes of an author."""

    #: The account that reads, or one that may write.
    TRUSTED = "trusted"
    #: Neither.
    STRANGER = "stranger"
    #: A read or a comparison that would tell gave no answer.
    CANNOT_TELL = "cannot-tell"


#: What a GraphQL query asks of each comment for :meth:`Comment.of`. gh's own JSON gives
#: an author no type, so no comparison could tell whose comment it is.
COMMENT_FIELDS = "author { __typename login } includesCreatedEdit isMinimized"


@dataclass(frozen=True)
class Comment:
    """What the check reads of a comment. ``author`` is None for an account GitHub no
    longer has."""

    author: Author | None
    edited: bool
    hidden: bool

    @classmethod
    def of(cls, node: Mapping[str, Any]) -> Comment:
        """The comment a query that asks :data:`COMMENT_FIELDS` answers as ``node``.
        Raises ``document_keys.Untold`` where a field is missing, never reading it as a
        comment nobody edited or hid."""
        author = keys.mapping_or_null(node, "author", "")
        return cls(
            None
            if author is None
            else Author(
                keys.text(author, "login", "author"), keys.text(author, "__typename", "author")
            ),
            edited=keys.flag(node, "includesCreatedEdit", ""),
            hidden=keys.flag(node, "isMinimized", ""),
        )


@dataclass(frozen=True)
class Facts:
    """What the decision-author check reports of one comment. ``cause`` says why the
    standing cannot be told, and is None where it can."""

    standing: Standing
    edited: bool
    hidden: bool
    cause: str | None = None


class DecisionAuthorCheck:
    """The one check of whose comment counts as the person's decision, for one run, with
    no switch. It judges each author once."""

    def __init__(
        self,
        access: WriteCheck,
        config: Mapping[str, Any] | None = None,
        *,
        run: accounts.Runner | None = None,
    ) -> None:
        """``access`` says who may write, ``config`` is the capability's configuration,
        which may pin the host, and ``run`` starts the backbone's commands."""
        self._access = access
        self._config = config
        self._run = run
        self._judged: dict[Author, tuple[Standing, str | None]] = {}

    def facts(self, comment: Comment) -> Facts:
        standing, cause = self._standing(comment.author)
        return Facts(standing, comment.edited, comment.hidden, cause)

    def _standing(self, author: Author | None) -> tuple[Standing, str | None]:
        if author is None:
            return Standing.STRANGER, None
        if author not in self._judged:
            self._judged[author] = self._judge(author)
        return self._judged[author]

    def _judge(self, author: Author) -> tuple[Standing, str | None]:
        """Every way to be trusted is asked before a doubt counts, so a reading account
        that cannot be read leaves a writer's comment trusted."""
        reader = accounts.read(self._config, run=self._run)
        writers = self._access.writers
        named = [reader.account] if reader.account is not None else []
        folded = accounts.fold(
            author._given(),
            [accounts.entry(login) for login in (*named, *sorted(writers.logins))],
            run=self._run,
        )
        if folded.answer == accounts.ONE:
            return Standing.TRUSTED, None
        doubts: list[str] = []
        if folded.answer != accounts.TWO:
            doubts.append(
                folded.cause or f"whose account {author.login} is cannot be told from its kind"
            )
        # GitHub's answer that the credential is no user's tells it from a user's account.
        if not named and not (reader.unnamed and author.kind == account_kind.USER):
            doubts.append(f"the account that reads could not be read: {reader.because()}")
        if writers.gate_open:
            may, cause = self._may_write(author)
            if may:
                return Standing.TRUSTED, None
            if cause is not None:
                doubts.append(cause)
        return (Standing.CANNOT_TELL, "; ".join(doubts)) if doubts else (Standing.STRANGER, None)

    def _may_write(self, author: Author) -> tuple[bool | None, str | None]:
        """The write check's answer, asked only of an author whose kind is known: the
        request names the account by its login, which could be another's otherwise."""
        if author.kind is None:
            return None, f"GitHub gives no kind this code knows for the account {author.login}"
        return self._access.may_write(author.login)
