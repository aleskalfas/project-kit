"""What a change rests on that has not landed — `_lib/change_waits`
([project-management:DEC-085-issue-waits] point 9).

A change rests on another issue's work where it cites a record the branch it merges
into does not hold as accepted, which that issue's change proposes, or holds commits
of that issue's branch the default branch does not hold. It is refused unless it
closes that issue or its Task waits on it. A change into the default branch is
refused too where it cites a record of the project's own that branch does not hold,
unless it carries the record accepted.

The repository is a real one in a temporary folder; GitHub is faked by `World`
(`tests/pm_waits_world`), and the open pull requests by a list.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
from ruamel.yaml import YAML

from tests.in_process import CAPABILITIES, load
from tests.pm_waits_world import Issue, World

(change_waits, waits, containment, axis_labels, wait_filing) = load(
    "project-management", "change_waits", "waits", "containment", "axis_labels", "wait_filing"
)

ROOT = CAPABILITIES / "project-management"
ISSUE_TYPES = YAML(typ="safe").load((ROOT / "schemas" / "issue-types.yaml").read_text("utf-8"))
ADR = "docs/adr/ADR-901-a-choice.md"
DEC = ".pkit/capabilities/project-management/decisions/DEC-901-a-choice.md"


def _record(status: str) -> str:
    return f"---\nid: ADR-901\nstatus: {status}\n---\n\n# A choice\n"


class Repo:
    """A repository with a default branch, `main`, and the commits a test makes."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "T")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "core.hooksPath", os.devnull)
        self.commit("README.md", "a\n")

    def git(self, *args: str) -> str:
        done = subprocess.run(
            ["git", "-C", str(self.root), *args], capture_output=True, text=True, check=True
        )
        return done.stdout.strip()

    def commit(self, path: str, text: str) -> str:
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, "utf-8")
        self.git("add", path)
        self.git("commit", "-q", "-m", f"change {path}")
        return self.git("rev-parse", "HEAD")

    def branch(self, name: str, start: str = "main") -> None:
        self.git("checkout", "-q", "-b", name, start)

    def tip(self, name: str) -> str:
        return self.git("rev-parse", name)


@pytest.fixture
def repo(tmp_path: Path) -> Repo:
    return Repo(tmp_path)


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch) -> World:
    fake = World()
    for module in (waits, containment):
        monkeypatch.setattr(module, "_gh_call", fake)
    monkeypatch.setattr(waits, "_default_branch", lambda config: "main")
    waits.forget_service_answers()
    return fake.add(
        Issue(1, title="[EPIC] An epic", body="Milestone: [#3](../milestone/3)\n"),
        Issue(5, title="[Feature] A feature", body="EPIC: #1\n", parent=1),
        Issue(10, parent=5),
        Issue(30, parent=5),
        Issue(31, state="closed", reason="completed", parent=5),
    )


def _check(
    repo: Repo, head: str, *, prs=(), received=None, closes=(10,), base="main", examples=None
):
    reader = waits.Reader({}, selection=axis_labels.WaitsSelection(), issue_types=ISSUE_TYPES)
    change = change_waits.Change(
        pr=99,
        base=base,
        base_commit=repo.tip(base),
        head=head,
        default="main",
        default_commit=repo.tip("main"),
        closes=tuple(closes),
        tasks=(10,),
    )
    return change_waits.check(
        change,
        reader=reader,
        git=change_waits.git_in(repo.root),
        open_prs=lambda: list(prs),
        received=received or (lambda ids: {}),
        examples=examples,
    )


def _carrier(number: int, *paths: str, closes: int = 30) -> dict:
    return {
        "number": number,
        "closingIssuesReferences": [{"number": closes}],
        "files": [{"path": path} for path in paths],
    }


# ---- a record another issue's change proposes ---------------------------------------


def test_a_change_citing_a_record_another_open_issue_proposes_is_refused(repo, world) -> None:
    repo.branch("feat/10-mine")
    head = repo.commit("src/a.py", "# per ADR-901\n")
    found = _check(repo, head, prs=[_carrier(7, ADR)])
    [refusal] = [line for line in found.refusals if "#30" in line]
    assert "cites ADR-901, which #30's change proposes" in refusal
    assert "`pkit pm edit-issue 10 --add-wait 30`" in refusal


def test_a_wait_on_the_issue_that_proposes_the_record_lets_the_change_through(repo, world) -> None:
    world.issues[10].blocked_by = [30]
    repo.branch("feat/10-mine")
    head = repo.commit("src/a.py", "# per ADR-901\n")
    found = _check(repo, head, prs=[_carrier(7, ADR)], base="main")
    assert [line for line in found.refusals if "#30" in line] == []


def test_a_change_that_closes_the_proposing_issue_rests_on_nothing_of_another(repo, world) -> None:
    repo.branch("feat/10-mine")
    head = repo.commit("src/a.py", "# per ADR-901\n")
    found = _check(repo, head, prs=[_carrier(7, ADR)], closes=(10, 30))
    assert [line for line in found.refusals if "which #30's change" in line] == []


def test_a_record_the_change_carries_is_its_own_work(repo, world) -> None:
    repo.branch("feat/10-mine")
    repo.commit(ADR, _record("accepted"))
    head = repo.commit("src/a.py", "# per ADR-901\n")
    assert _check(repo, head, prs=[_carrier(7, ADR)]) == change_waits.Found()


def test_a_record_the_base_holds_accepted_is_rested_on_by_no_one(repo, world) -> None:
    repo.commit(ADR, _record('"accepted"'))
    repo.branch("feat/10-mine")
    head = repo.commit("src/a.py", "# per ADR-901\n")
    assert _check(repo, head, prs=[_carrier(7, ADR)]) == change_waits.Found()


def test_a_record_no_open_pull_request_carries_is_warned_of(repo, world) -> None:
    repo.commit(ADR, _record("proposed"))
    repo.branch("feat/10-mine")
    head = repo.commit("src/a.py", "# per ADR-901\n")
    found = _check(repo, head)
    assert found.refusals == ()
    [warning] = found.warnings
    assert "ADR-901, which `main` holds as proposed, and no open pull request carries it" in (
        warning
    )


def test_open_pull_requests_that_cannot_be_read_are_warned_of(repo, world) -> None:
    repo.commit(ADR, _record("proposed"))
    repo.branch("feat/10-mine")
    head = repo.commit("src/a.py", "# per ADR-901\n")
    reader = waits.Reader({}, selection=axis_labels.WaitsSelection(), issue_types=ISSUE_TYPES)
    change = change_waits.Change(
        99, "main", repo.tip("main"), head, "main", repo.tip("main"), (10,), (10,)
    )
    found = change_waits.check(
        change,
        reader=reader,
        git=change_waits.git_in(repo.root),
        open_prs=lambda: "gh exited 1",
        received=lambda ids: {},
    )
    assert found.warnings == (
        "the change cites ADR-901, which `main` holds as proposed, and which issue's change "
        "proposes it could not be told: gh exited 1",
    )


def test_only_the_lines_the_change_adds_are_read(repo, world) -> None:
    repo.commit("src/a.py", "# per ADR-901\n")
    repo.branch("feat/10-mine")
    head = repo.commit("src/b.py", "# nothing cited\n")
    assert _check(repo, head, prs=[_carrier(7, ADR)]) == change_waits.Found()


def test_a_capabilitys_decision_is_found_in_its_folder(repo, world) -> None:
    repo.branch("feat/10-mine")
    head = repo.commit("src/a.py", "# per project-management:DEC-901\n")
    found = _check(repo, head, prs=[_carrier(7, DEC)])
    assert any("cites project-management:DEC-901, which #30's" in r for r in found.refusals)


# ---- a record of the project's own, into the default branch --------------------------


def test_a_change_into_the_default_branch_citing_a_record_it_lacks_is_refused(repo, world) -> None:
    world.issues[10].blocked_by = [30]
    repo.branch("feat/10-mine")
    head = repo.commit("src/a.py", "# per ADR-901\n")
    found = _check(repo, head, prs=[_carrier(7, ADR)])
    [refusal] = found.refusals
    assert "a record of the project's own that the default branch `main` does not hold" in refusal
    assert "the change does not carry it" in refusal


def test_a_record_the_change_carries_not_accepted_is_refused_into_the_default_branch(
    repo, world
) -> None:
    repo.branch("feat/10-mine")
    repo.commit(ADR, _record("proposed"))
    head = repo.commit("src/a.py", "# per ADR-901\n")
    [refusal] = _check(repo, head).refusals
    assert "the change carries it, not accepted" in refusal


def test_a_record_the_project_receives_is_left_out(repo, world) -> None:
    repo.branch("feat/10-mine")
    head = repo.commit("src/a.py", "# per ADR-901\n")
    found = _check(repo, head, received=lambda ids: {"ADR-901": True})
    assert found == change_waits.Found()


def test_into_an_integration_branch_the_default_branchs_records_are_not_asked(repo, world) -> None:
    repo.branch("integration/big")
    repo.branch("feat/10-mine", "integration/big")
    head = repo.commit("src/a.py", "# per ADR-901\n")
    found = _check(repo, head, base="integration/big")
    assert found.refusals == ()


# ---- a line that only shows an example -----------------------------------------------

CITED = "ADR-109"
UNHELD = f"the change cites {CITED}, a record of the project's own that the default branch"
CONFIG = ".pkit/capabilities/project-management/project/config.yaml"


def _examples(repo: Repo):
    return change_waits.examples_of(repo.root / ".pkit" / "capabilities" / "project-management")


def _cites(found) -> bool:
    return any(UNHELD in refusal for refusal in found.refusals)


def test_a_line_in_an_example_path_cites_nothing(repo, world) -> None:
    repo.commit(CONFIG, "example_paths:\n  - /tests/\n")
    repo.branch("feat/10-mine")
    head = repo.commit("tests/test_a.py", f"STATUS_OF = '{CITED}'\n")
    assert _check(repo, head, examples=_examples(repo)) == change_waits.Found()


def test_a_line_outside_the_example_paths_still_cites(repo, world) -> None:
    repo.commit(CONFIG, "example_paths:\n  - /tests/\n")
    repo.branch("feat/10-mine")
    head = repo.commit("src/tests.py", f"# per {CITED}\n")
    assert _cites(_check(repo, head, examples=_examples(repo)))


def test_example_paths_count_as_the_default_branch_holds_them(repo, world) -> None:
    repo.branch("feat/10-mine")
    repo.commit(CONFIG, "example_paths:\n  - /tests/\n")
    head = repo.commit("tests/test_a.py", f"STATUS_OF = '{CITED}'\n")
    assert _cites(_check(repo, head, examples=_examples(repo)))


def test_example_paths_that_cannot_be_read_leave_out_no_file(repo, world) -> None:
    repo.commit(CONFIG, "example_paths: /tests/\n")
    repo.branch("feat/10-mine")
    head = repo.commit("tests/test_a.py", f"STATUS_OF = '{CITED}'\n")
    found = _check(repo, head, examples=_examples(repo))
    assert _cites(found)
    assert found.warnings[0] == (
        "the paths that hold tests or examples could not be read, so the lines of every file "
        "are read for the records they cite: `example_paths` must be a list of path patterns, "
        "got '/tests/'"
    )


@pytest.mark.parametrize(
    ("config", "paths"),
    [
        pytest.param({}, (), id="absent"),
        pytest.param({"example_paths": None}, (), id="no-value"),
        pytest.param(
            {"example_paths": [" /tests/ ", "docs/**/*.py"]},
            ("/tests/", "docs/**/*.py"),
            id="listed",
        ),
        pytest.param({"example_paths": ["/tests/", ""]}, None, id="an-empty-pattern"),
        pytest.param({"example_paths": "/tests/"}, None, id="no-list"),
    ],
)
def test_the_example_paths_are_a_list_of_path_patterns(config, paths) -> None:
    read = change_waits.examples_in(config)
    if paths is None:
        assert isinstance(read, str) and "must be a list of path patterns" in read
    else:
        assert read == paths


def test_a_markdown_line_inside_a_fenced_code_block_cites_nothing(repo, world) -> None:
    repo.branch("feat/10-mine")
    head = repo.commit("docs/a.md", f"# A page\n\n```text\n{CITED}\n```\n")
    assert _check(repo, head) == change_waits.Found()


def test_a_markdown_line_added_inside_a_fence_opened_above_it_cites_nothing(repo, world) -> None:
    repo.commit("docs/a.md", "# A page\n\n~~~~\nbefore\n~~~~\n\nAfter.\n")
    repo.branch("feat/10-mine")
    head = repo.commit("docs/a.md", f"# A page\n\n~~~~\nbefore\n{CITED}\n~~~~\n\nAfter.\n")
    assert _check(repo, head) == change_waits.Found()


def test_a_markdown_line_inside_a_fence_nested_in_a_list_item_cites_nothing(repo, world) -> None:
    repo.branch("feat/10-mine")
    page = f"1. A step:\n\n     ```markdown\n     Builds: {CITED}#2\n     ```\n\n2. The next.\n"
    head = repo.commit("docs/a.md", page)
    assert _check(repo, head) == change_waits.Found()


def test_markdown_prose_after_a_fence_nested_in_a_list_item_still_cites(repo, world) -> None:
    repo.branch("feat/10-mine")
    page = f"- A step:\n\n     ```\n     an example\n     ```\n\nThis rests on {CITED}.\n"
    head = repo.commit("docs/a.md", page)
    assert _cites(_check(repo, head))


def test_the_text_of_a_code_span_cites_nothing(repo, world) -> None:
    repo.branch("feat/10-mine")
    head = repo.commit("docs/a.md", f"Say a test names `{CITED}` or ``a `{CITED}` here``.\n")
    assert _check(repo, head) == change_waits.Found()


def test_markdown_prose_still_cites(repo, world) -> None:
    repo.branch("feat/10-mine")
    head = repo.commit("docs/a.md", f"```\nan example\n```\n\nThis rests on {CITED}, not `x`.\n")
    assert _cites(_check(repo, head))


def test_a_fence_in_a_file_that_is_not_markdown_is_read_as_before(repo, world) -> None:
    repo.commit("src/a.py", '"""\n```\n"""\n')
    repo.branch("feat/10-mine")
    head = repo.commit("src/a.py", f'"""\n```\n"""\n# per {CITED}\n')
    assert _cites(_check(repo, head))


def test_an_added_line_that_looks_like_a_diffs_header_is_read_as_a_line(repo, world) -> None:
    repo.branch("feat/10-mine")
    head = repo.commit("docs/a.md", f"++ b/elsewhere.py\nSay `{CITED}`.\n")
    assert _check(repo, head) == change_waits.Found()


# ---- commits of another Task's branch ------------------------------------------------


def test_a_change_holding_commits_of_another_tasks_branch_is_refused(repo, world) -> None:
    repo.branch("feat/30-theirs")
    repo.commit("src/theirs.py", "x\n")
    repo.branch("feat/10-mine", "feat/30-theirs")
    head = repo.commit("src/mine.py", "y\n")
    [refusal] = _check(repo, head).refusals
    assert "holds commits of #30's branch `feat/30-theirs`" in refusal


def test_a_branch_whose_work_landed_is_rested_on_by_no_one(repo, world) -> None:
    repo.branch("feat/31-landed")
    repo.commit("src/theirs.py", "x\n")
    repo.git("checkout", "-q", "main")
    repo.git("merge", "-q", "--no-ff", "-m", "merge", "feat/31-landed")
    repo.branch("feat/10-mine")
    head = repo.commit("src/mine.py", "y\n")
    assert _check(repo, head) == change_waits.Found()


def test_a_wait_on_the_branchs_issue_lets_the_change_through(repo, world) -> None:
    world.issues[10].blocked_by = [30]
    repo.branch("feat/30-theirs")
    repo.commit("src/theirs.py", "x\n")
    repo.branch("feat/10-mine", "feat/30-theirs")
    head = repo.commit("src/mine.py", "y\n")
    assert _check(repo, head).refusals == ()


def test_the_changes_own_branch_is_not_another_tasks(repo, world) -> None:
    repo.branch("feat/10-mine")
    head = repo.commit("src/mine.py", "y\n")
    assert _check(repo, head) == change_waits.Found()


def test_a_branch_cut_from_the_changes_head_holds_nothing_the_change_rests_on(repo, world) -> None:
    repo.branch("feat/10-mine")
    head = repo.commit("src/mine.py", "y\n")
    repo.branch("feat/30-after-mine", "feat/10-mine")
    repo.commit("src/theirs.py", "x\n")
    assert _check(repo, head) == change_waits.Found()


def _cut_then_both_moved_on(repo: Repo) -> str:
    """#30's branch cut from #10's, after which each takes a commit of its own: the
    head of #10's change."""
    repo.branch("feat/10-mine")
    repo.commit("src/mine.py", "y\n")
    repo.branch("feat/30-after-mine", "feat/10-mine")
    repo.commit("src/theirs.py", "x\n")
    repo.git("checkout", "-q", "feat/10-mine")
    return repo.commit("src/mine.py", "y2\n")


def test_a_branch_cut_from_the_change_that_waits_on_it_holds_nothing_it_rests_on(
    repo, world
) -> None:
    world.issues[30].blocked_by = [10]
    head = _cut_then_both_moved_on(repo)
    assert _check(repo, head) == change_waits.Found()


def test_branches_each_ahead_of_the_other_name_both_ways_to_record_the_wait(repo, world) -> None:
    head = _cut_then_both_moved_on(repo)
    [refusal] = _check(repo, head).refusals
    assert "holds commits of #30's branch `feat/30-after-mine`" in refusal
    assert "`pkit pm edit-issue 10 --add-wait 30`" in refusal
    assert (
        "where `feat/30-after-mine` was cut from this change, record #30's wait on #10 "
        "(`pkit pm edit-issue 30 --add-wait 10`)"
    ) in refusal


def test_a_sibling_under_the_same_integration_branch_is_rested_on_with_no_wait(repo, world) -> None:
    under = (
        "Integration: integration/big\n\nFeature: #5\n\n## Dependencies\n\n- Blocked by: nothing\n"
    )
    world.issues[10].body = under
    world.add(Issue(20, body=under, parent=5))
    repo.branch("integration/big")
    repo.commit("src/landed.py", "a sibling's merged work\n")
    repo.branch("feat/20-sibling", "integration/big")
    repo.commit("src/sibling.py", "x\n")
    repo.branch("feat/10-mine", "integration/big")
    head = repo.commit("src/mine.py", "y\n")
    assert _check(repo, head, base="integration/big") == change_waits.Found()


def test_a_change_built_on_a_siblings_branch_still_waits_on_it(repo, world) -> None:
    repo.branch("integration/big")
    repo.commit("src/landed.py", "a sibling's merged work\n")
    world.add(Issue(20, parent=5))
    repo.branch("feat/20-sibling", "integration/big")
    repo.commit("src/sibling.py", "x\n")
    repo.branch("feat/10-mine", "feat/20-sibling")
    head = repo.commit("src/mine.py", "y\n")
    [refusal] = _check(repo, head, base="integration/big").refusals
    assert "holds commits of #20's branch `feat/20-sibling`" in refusal
    assert "was cut from this change" not in refusal


# ---- the record's file -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("record", "path", "found"),
    [
        pytest.param("COR-007", ".pkit/decisions/core/COR-007-x.md", True, id="core"),
        pytest.param("COR-007", "docs/COR-007-x.md", False, id="core-elsewhere"),
        pytest.param("PRJ-002", ".pkit/decisions/project/PRJ-002-x.md", True, id="project"),
        pytest.param("ADR-109", "tech-docs/adr/ADR-109-x.md", True, id="architecture"),
        pytest.param("project-management:DEC-085", DEC.replace("901", "085"), True, id="dec"),
        pytest.param("living-docs:DEC-085", DEC.replace("901", "085"), False, id="other-dec"),
    ],
)
def test_a_records_file_is_found_by_its_kind_and_id(record, path, found) -> None:
    pattern = change_waits.pattern(record)
    assert pattern is not None and bool(pattern.search(path)) == found


def test_a_quoted_status_reads_as_the_status(repo) -> None:
    commit = repo.commit(ADR, _record("'accepted'"))
    git = change_waits.git_in(repo.root)
    assert wait_filing.status_at_commit(git, commit, ADR) == "accepted"
