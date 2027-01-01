"""Who wrote a comment: the trust primitives of the library of machine-read notes
([pkit:ADR-119] point 2) and its decision-author check (project-management DEC-101
point 4).

The accounts are compared by the backbone's own command, answered in this process, and
GitHub's answers on an author's access are `FakeRepo`'s.
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / ".pkit/capabilities/project-management/scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from _lib import account_kind, accounts, audit, document_keys, state_issues  # noqa: E402
from _lib.machine_notes import trust, write_check  # noqa: E402
from _lib.machine_notes.trust import Author, Comment, Standing  # noqa: E402

from tests.pm_state_issue_fakes import FakeRepo  # noqa: E402

Answers = Callable[..., None]
ANN = Author("ann", "User")
REPO = {"ann": "write", "bob": "read", "cleo": "admin"}


def _check(
    *, members: list[str] | None = None, repo: FakeRepo | None = None, run: Any = None
) -> trust.DecisionAuthorCheck:
    """The check where the gate is closed to ``members``, or open where none are given."""
    writers = write_check.Writers.open()
    if members is not None:
        writers = write_check.Writers.closed(members)
    access = write_check.WriteCheck(repo or FakeRepo(access=REPO), writers)
    return trust.DecisionAuthorCheck(access, run=run)


def _node(
    login: str | None, kind: str = "User", *, edited: bool = False, hidden: bool = False
) -> dict[str, Any]:
    author = None if login is None else {"__typename": kind, "login": login}
    return {"author": author, "includesCreatedEdit": edited, "isMinimized": hidden}


def _standing(check: trust.DecisionAuthorCheck, login: str | None, kind: str = "User") -> Standing:
    return check.facts(Comment.of(_node(login, kind))).standing


# ---- the decision-author check -------------------------------------------------------


def test_the_account_that_reads_is_trusted_without_write_access(service_answers: Answers) -> None:
    service_answers("bob")
    repo = FakeRepo(access=REPO)
    assert _standing(_check(repo=repo), "Bob") is Standing.TRUSTED
    assert repo.calls == []


@pytest.mark.parametrize(
    ("login", "standing"),
    [
        ("ann", Standing.TRUSTED),
        ("cleo", Standing.TRUSTED),
        ("bob", Standing.STRANGER),
        ("mallory", Standing.STRANGER),
        (None, Standing.STRANGER),
    ],
)
def test_with_the_gate_open_write_access_is_what_trusts(
    service_answers: Answers, login: str | None, standing: Standing
) -> None:
    service_answers("reader")
    assert _standing(_check(), login) is standing


@pytest.mark.parametrize(
    ("login", "standing"),
    [("Ann", Standing.TRUSTED), ("cleo", Standing.STRANGER), ("bob", Standing.STRANGER)],
)
def test_with_the_gate_closed_a_member_is_what_trusts(
    service_answers: Answers, login: str, standing: Standing
) -> None:
    """A member's entry and the author are one account whatever the case, as the
    backbone compares them, and GitHub's access is not asked."""
    service_answers("reader")
    repo = FakeRepo(access=REPO)
    assert _standing(_check(members=["ann"], repo=repo), login) is standing
    assert repo.calls == []


@pytest.mark.parametrize("members", [None, ["claude"]])
def test_a_bot_github_gives_by_its_bare_name_is_never_a_users_account(
    service_answers: Answers, members: list[str] | None
) -> None:
    """GraphQL gives an app's account the login a user's could hold."""
    service_answers("reader")
    repo = FakeRepo(access={"claude": "admin"})
    found = _check(members=members, repo=repo).facts(Comment.of(_node("claude", "Bot")))
    assert found.standing is Standing.CANNOT_TELL and "claude" in (found.cause or "")
    assert repo.calls == []


def test_a_failed_read_of_an_authors_access_cannot_tell(service_answers: Answers) -> None:
    service_answers("reader")
    repo = FakeRepo(access=REPO, failing={"access"})
    found = _check(repo=repo).facts(Comment.of(_node("bob")))
    assert found.standing is Standing.CANNOT_TELL
    assert "bob" in (found.cause or "") and "403" in (found.cause or "")


def test_a_failed_read_of_the_account_that_reads_cannot_tell() -> None:
    """Unless the author may write, which needs no reading account."""
    check = _check()
    assert _standing(check, "ann") is Standing.TRUSTED
    found = check.facts(Comment.of(_node("bob")))
    assert found.standing is Standing.CANNOT_TELL and "could not be read" in (found.cause or "")


def test_a_comparison_that_gives_no_answer_cannot_tell() -> None:
    def no_pkit(*_args: Any, **_options: Any) -> subprocess.CompletedProcess[str]:
        raise FileNotFoundError

    found = _check(members=["ann"], run=no_pkit).facts(Comment.of(_node("ann")))
    assert found.standing is Standing.CANNOT_TELL and "PATH" in (found.cause or "")


def test_an_integrations_credential_is_told_from_a_users_account() -> None:
    """GitHub's refusal says that the account that reads is no user's (ADR-094 point 2)."""

    def run(argv: list[str], **options: Any) -> subprocess.CompletedProcess[str]:
        if argv == list(accounts.COMPARE_ARGV):
            return accounts.backbone.run(argv, **options)
        nothing = dict.fromkeys(("account", "kind", "id", "login", "reason"))
        document = {"schema_version": 1, "cause": accounts.CAUSE_INTEGRATION_REFUSED, **nothing}
        return subprocess.CompletedProcess(argv, 0, json.dumps(document), "")

    assert _standing(_check(run=run), "bob") is Standing.STRANGER


@pytest.mark.parametrize("edited", [True, False])
@pytest.mark.parametrize("hidden", [True, False])
def test_the_check_reports_an_edit_and_a_hide_apart_from_the_standing(
    service_answers: Answers, edited: bool, hidden: bool
) -> None:
    service_answers("reader")
    node = _node("ann", edited=edited, hidden=hidden)
    found = _check().facts(Comment.of(node))
    assert found == trust.Facts(Standing.TRUSTED, edited=edited, hidden=hidden)


@pytest.mark.parametrize("missing", ["author", "includesCreatedEdit", "isMinimized"])
def test_a_comment_read_without_a_field_is_refused(missing: str) -> None:
    node = _node("ann")
    del node[missing]
    assert missing in trust.COMMENT_FIELDS
    with pytest.raises(document_keys.Untold, match=missing):
        Comment.of(node)


def test_each_author_is_judged_once_in_a_run(service_answers: Answers) -> None:
    service_answers("reader")
    repo = FakeRepo(access=REPO)
    asked: list[list[str]] = []

    def run(argv: list[str], **options: Any) -> Any:
        asked.append(argv)
        return accounts.backbone.run(argv, **options)

    check = _check(repo=repo, run=run)
    for _ in range(3):
        _standing(check, "ann")
        _standing(check, "bob")
    assert asked.count(list(accounts.COMPARE_ARGV)) == 2
    assert len(repo.calls) == 2


# ---- the other primitives ----------------------------------------------------------------


def test_an_author_is_compared_with_a_login_by_the_backbone() -> None:
    assert trust.is_author(ANN, "ANN") == accounts.ONE
    assert trust.is_author(ANN, "bob") == accounts.TWO
    assert trust.is_author(Author("ann"), "ann") == accounts.CANNOT_TELL
    assert trust.is_author(Author("claude[bot]", "Bot"), "claude") == accounts.TWO


def test_an_authors_kind_is_what_github_records() -> None:
    assert ANN.kind == account_kind.USER
    assert Author("claude[bot]", "Bot").kind == account_kind.BOT
    assert Author("ann").kind is None


@pytest.mark.parametrize(
    ("entry", "own"),
    [
        ({"viewerDidAuthor": True, "includesCreatedEdit": False}, True),
        ({"viewerDidAuthor": True, "includesCreatedEdit": True}, False),
        ({"viewerDidAuthor": False, "includesCreatedEdit": False}, False),
        ({"viewerDidAuthor": True}, False),
        ("no entry", False),
    ],
)
def test_the_accounts_own_and_unedited_is_githubs_word(entry: object, own: bool) -> None:
    assert trust.is_own_unedited(entry) is own
    assert audit.is_own_unedited_comment(entry) is own


def test_the_state_issue_seam_asks_the_librarys_write_check(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = state_issues.StateRun(FakeRepo(access=REPO), state_issues.Writers.open(), None)
    assert [run.may_write(login) for login in ("ann", "bob", "gone", None)] == [
        (True, None),
        (False, None),
        (False, None),
        (False, None),
    ]
    monkeypatch.setattr(
        write_check.WriteCheck, "may_write", lambda _self, login: (None, f"asked of {login}")
    )
    assert run.may_write("ann") == (None, "asked of ann")
