"""The test selection of a pull request's run (#3845, ADR-114).

- **The map** keeps a group for each context and the groups each test reaches. A
  changed file selects each test that reaches it; an added file each that looked for
  its path, listed its folder or the nearest folder some test listed, or handed a
  folder it lies in to a program the trace does not follow; a removed file both.
- **The change** is read from `git diff --raw`, a rename a removal and an addition,
  each file with its mode.
- **The cases that run everything** (point 4): each role the record names, by path,
  and a `conftest.py`'s imports, an added file at such a role's path, and an
  executable the trace does not follow.
- **The decision** runs the whole suite on a case of point 4 or a file the map cannot
  place, never leaves out a test the map does not know, keeps every test a lost
  process made reach everything, and, while selection is off or a miss stands, hands
  on the would-be selection.
- **The switch** is on only with the digest of what the proof proved, as the commit
  holds it; a change to any of it turns selection off.
- **The selector** selects only on a pull request, runs the whole suite while `main`
  is red, and on every doubt, its own faults included, and says why. It reads only
  maps a passing traced run on a push to this repository's `main` kept, of a commit
  the merge holds, and a miss only on a commit that holds the switch as last set.
- **A miss** is a test that failed twice after a landing whose last full run selected
  and left it out; a failure that cannot be judged counts as one.
- **The proof** passes only where every fault was caught, by three changes, covering
  the three kinds of file.

GitHub is a fake that answers by the path asked. The git histories are real.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest
from scripts import short_check
from scripts.short_check import Full, PullRequest
from scripts.suite_selection import (
    change,
    decision,
    document,
    github,
    misses,
    proof,
    reach_map,
    run_all,
    select,
    switch,
)
from scripts.suite_selection.change import ADDED, CHANGED, REMOVED, Changed
from scripts.suite_selection.document import Selection
from scripts.suite_selection.reach_map import Group, ReachMap

from tests.adopter_repo import sign_nothing

REPOSITORY = "owner/project"
COMMIT = "c" * 40
SCRIPT = ".pkit/capabilities/tool/scripts/run.py"
PAGE = "docs/page.md"


# --- the map ------------------------------------------------------------------------


def _map(**tests: Sequence[Group]) -> ReachMap:
    groups: list[Group] = []
    reached: dict[str, list[int]] = {}
    for test, held in tests.items():
        reached[f"tests/test_x.py::{test}"] = []
        for group in held:
            reached[f"tests/test_x.py::{test}"].append(len(groups))
            groups.append(group)
    return ReachMap(COMMIT, groups, reached)


def _t(name: str) -> str:
    return f"tests/test_x.py::{name}"


def test_a_file_is_reached_by_each_test_that_ran_read_or_copied_it() -> None:
    reach = _map(
        runs=[Group(files=frozenset({SCRIPT}))],
        reads=[Group(files=frozenset({PAGE}))],
        none=[Group()],
    )

    assert reach.reaching(SCRIPT) == {_t("runs")}
    assert reach.reaching(PAGE) == {_t("reads")}
    assert reach.reaching("docs/other.md") == set()


def test_a_file_under_a_folder_handed_to_an_untraced_program_is_reached_and_placed() -> None:
    reach = _map(hands=[Group(trees=frozenset({".pkit/capabilities/tool"}))])

    assert reach.reaching(SCRIPT) == {_t("hands")}
    assert reach.placing(".pkit/capabilities/tool/new.md") == {_t("hands")}
    assert reach.reaching(".pkit/capabilities/toolbox/x.py") == set()


def test_an_added_file_is_placed_by_its_path_looked_for_or_its_nearest_listed_folder() -> None:
    reach = _map(
        looks=[Group(looked=frozenset({"docs/new.md"}))],
        lists=[Group(folders=frozenset({"docs"}))],
        root=[Group(folders=frozenset({""}))],
    )

    assert reach.placing("docs/new.md") == {_t("looks"), _t("lists")}
    assert reach.placing("docs/deep/er/new.md") == {_t("lists")}
    # The root is no folder a file is placed by: a file nothing nearer places is unplaced.
    assert reach.placing("elsewhere/new.md") == set()


def test_a_lost_process_makes_its_tests_reach_everything() -> None:
    reach = _map(lost=[Group(everything=True)], kept=[Group()])

    assert reach.everything() == {_t("lost")}


def test_the_map_reads_back_as_it_was_written(tmp_path: Path) -> None:
    reach = _map(
        a=[Group(files=frozenset({SCRIPT}), folders=frozenset({"docs"}))],
        b=[Group(looked=frozenset({"x"}), trees=frozenset({"y"}), everything=True)],
    )
    path = tmp_path / reach_map.MAP_FILE

    reach_map.write(path, reach)
    again = reach_map.read(path)

    assert (again.commit, list(again.groups), dict(again.tests)) == (
        reach.commit,
        list(reach.groups),
        {k: list(v) for k, v in reach.tests.items()},
    )


@pytest.mark.parametrize(
    "document",
    [
        [],
        {"format": "other"},
        {"format": reach_map.FORMAT, "commit": "short", "paths": [], "groups": [], "tests": {}},
        {
            "format": reach_map.FORMAT,
            "commit": COMMIT,
            "paths": ["a"],
            "groups": [{"files": [1], "folders": [], "looked": [], "trees": []}],
            "tests": {},
        },
        {
            "format": reach_map.FORMAT,
            "commit": COMMIT,
            "paths": [],
            "groups": [],
            "tests": {"t": [0]},
        },
    ],
    ids=["no-object", "another-format", "no-commit", "a-path-out-of-range", "a-group-out-of-range"],
)
def test_a_map_that_does_not_hold_together_cannot_be_read(document: object) -> None:
    with pytest.raises(reach_map.Unreadable):
        reach_map.parse(document)


def test_a_file_that_is_no_map_cannot_be_read(tmp_path: Path) -> None:
    (tmp_path / "map").write_text("not gzip")

    with pytest.raises(reach_map.Unreadable):
        reach_map.read(tmp_path / "map")


# --- the change ---------------------------------------------------------------------


def test_the_change_reads_each_file_s_kind_of_change_and_its_modes() -> None:
    raw = (
        ":000000 100644 0000000 1111111 A\0new.py\0"
        ":100644 100755 1111111 2222222 M\0tool\0"
        ":100644 120000 1111111 3333333 T\0link\0"
        ":100644 000000 1111111 0000000 D\0gone.md\0"
    )

    assert change.parse_raw(raw) == [
        Changed("new.py", ADDED, "", "100644"),
        Changed("tool", CHANGED, "100644", "100755"),
        Changed("link", CHANGED, "100644", "120000"),
        Changed("gone.md", REMOVED, "100644", ""),
    ]
    assert change.parse_raw(raw)[1].executable


def test_a_change_the_reader_does_not_know_cannot_be_told() -> None:
    with pytest.raises(change.Unknown):
        change.parse_raw(":100644 100644 1111111 2222222 X\0odd\0")


class Repo:
    """A git repository whose commits a test makes."""

    def __init__(self, root: Path) -> None:
        self.root = root
        root.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
        sign_nothing(root)
        # No hook a developer's configuration names runs on these commits.
        self.git("config", "core.hooksPath", os.devnull)

    def commit(self, files: Mapping[str, str | None], message: str = "c") -> str:
        for path, text in files.items():
            target = self.root / path
            if text is None:
                target.unlink()
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD").strip()

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout


def test_a_rename_is_a_removal_and_an_addition(tmp_path: Path) -> None:
    repo = Repo(tmp_path / "repo")
    first = repo.commit({"docs/a.md": "same text\n" * 20})
    repo.git("mv", "docs/a.md", "docs/b.md")
    second = repo.commit({})

    found = change.between(repo.root, first, second)

    assert sorted((c.path, c.how) for c in found) == [("docs/a.md", REMOVED), ("docs/b.md", ADDED)]


def test_a_commit_git_does_not_know_leaves_the_change_unknown(tmp_path: Path) -> None:
    repo = Repo(tmp_path / "repo")
    repo.commit({"a": "a"})

    with pytest.raises(change.Unknown):
        change.between(repo.root, "f" * 40, "HEAD")


# --- the cases that run everything --------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "pyproject.toml",
        "uv.lock",
        "tests/test_times.json",
        "scripts/check.sh",
        "scripts/ci_parts.py",
        "scripts/short_check.py",
        ".github/workflows/checks.yml",
        ".github/workflows/test-reach.yml",
        "scripts/suite_selection/decision.py",
        "scripts/suite_selection/switch.json",
        "tests/conftest.py",
        "tests/sub/conftest.py",
        "tests/adopter_repo.py",
        "tests/reach/hook/pkit_reach.py",
        "tests/__init__.py",
        "pytest.ini",
        "conftest.py",
        "anywhere/sitecustomize.py",
        "lib/site.pth",
        ".python-version",
        "src/project_kit/cli.py",
        ".pkit/lifecycle/ownership.py",
        ".pkit/capabilities/tool/scripts/run.sh",
        "web/app.js",
        ".gitattributes",
        "data/store.sqlite",
    ],
)
def test_a_file_of_a_role_the_record_names_runs_everything(path: str) -> None:
    assert run_all.runs_all(path) is not None


@pytest.mark.parametrize(
    "path",
    [
        "tests/test_thing.py",
        "tests/fixtures/data.json",
        SCRIPT,
        ".pkit/capabilities/tool/scripts/_lib/util.py",
        ".pkit/project/notes.py",
        ".pkit/decisions/core/COR-001-x.md",
        PAGE,
        "scripts/other.py",
    ],
)
def test_any_other_file_is_left_to_the_map(path: str) -> None:
    assert run_all.runs_all(path) is None


def test_a_module_a_conftest_imports_runs_everything(tmp_path: Path) -> None:
    (tmp_path / "tests").mkdir()
    (tmp_path / "scripts").mkdir()
    (tmp_path / "tests" / "conftest.py").write_text("from scripts import helper\n")
    (tmp_path / "scripts" / "helper.py").write_text("import scripts.deeper\n")
    (tmp_path / "scripts" / "deeper.py").write_text("")
    (tmp_path / "scripts" / "apart.py").write_text("")

    found = run_all.reasons(
        [Changed("scripts/deeper.py", CHANGED), Changed("scripts/apart.py", CHANGED)], tmp_path
    )

    assert found == ["`scripts/deeper.py`: a `conftest.py` imports it"]


@pytest.mark.parametrize(
    ("entry", "runs"),
    [
        (Changed("setup.cfg", ADDED), True),
        (Changed("uv.toml", ADDED), True),
        (Changed("docs/sitecustomize.py", ADDED), True),
        (Changed("docs/conftest.py", ADDED), True),
        (Changed(".pkit/capabilities/tool/scripts/run", CHANGED, "100644", "100755"), True),
        (Changed(".pkit/capabilities/tool/scripts/run.py", CHANGED, "100755", "100755"), False),
        (Changed("docs/new.md", ADDED), False),
    ],
)
def test_an_added_file_of_a_role_and_an_untraced_executable_run_everything(
    tmp_path: Path, entry: Changed, runs: bool
) -> None:
    assert bool(run_all.reasons([entry], tmp_path)) == runs


# --- the decision -------------------------------------------------------------------


REACH = _map(
    script=[Group(files=frozenset({SCRIPT}))],
    page=[Group(files=frozenset({PAGE}), folders=frozenset({"docs"}))],
    lost=[Group(everything=True)],
)


def test_a_changed_file_keeps_each_test_that_reaches_it_and_every_lost_one() -> None:
    found = decision.select(REACH, [Changed(SCRIPT, CHANGED)], [], off=None)

    assert found.selected
    assert list(found.left_out) == [_t("page")]
    assert found.map_commit == COMMIT


def test_a_test_the_map_does_not_know_is_never_left_out() -> None:
    found = decision.select(REACH, [Changed(SCRIPT, CHANGED)], [], off=None)

    assert "tests/test_new.py::test_new" not in found.left_out
    assert set(found.left_out) <= set(REACH.tests)


def test_an_added_file_keeps_each_test_that_places_it() -> None:
    found = decision.select(REACH, [Changed("docs/new.md", ADDED)], [], off=None)

    assert found.selected
    assert list(found.left_out) == [_t("script")]


def test_a_removed_file_keeps_each_test_that_reached_or_placed_it() -> None:
    found = decision.select(REACH, [Changed(PAGE, REMOVED)], [], off=None)

    assert list(found.left_out) == [_t("script")]


@pytest.mark.parametrize(
    "entry",
    [Changed("other/x.md", CHANGED), Changed("other/new.md", ADDED), Changed("x.md", REMOVED)],
    ids=["changed", "added", "removed"],
)
def test_a_file_the_map_cannot_place_runs_everything(entry: Changed) -> None:
    found = decision.select(REACH, [Changed(SCRIPT, CHANGED), entry], [], off=None)

    assert not found.selected
    assert not found.left_out
    assert entry.path in found.why


def test_a_case_of_point_4_runs_everything_and_names_its_files() -> None:
    reasons = [f"`f{n}`: why" for n in range(7)]

    found = decision.select(REACH, [Changed(SCRIPT, CHANGED)], reasons, off=None)

    assert (found.selected, list(found.left_out)) == (False, [])
    assert "`f4`" in found.why
    assert "and 2 more" in found.why


def test_while_selection_is_off_everything_runs_and_the_would_be_selection_is_handed_on() -> None:
    found = decision.select(REACH, [Changed(SCRIPT, CHANGED)], [], off="selection is off")

    assert not found.selected
    assert found.would_be
    assert list(found.left_out) == [_t("page")]
    assert found.why == "selection is off"


def test_the_selection_reads_back_as_it_was_written(tmp_path: Path) -> None:
    written = Selection(True, "why", ("b", "a"), COMMIT, "https://run")

    document.write(tmp_path / document.FILE, written)

    assert document.read(tmp_path / document.FILE) == Selection(
        True, "why", ("a", "b"), COMMIT, "https://run"
    )


@pytest.mark.parametrize(
    "text",
    ["not json", "{}", json.dumps({"format": document.FORMAT, "selected": "yes"})],
)
def test_a_selection_that_does_not_hold_together_cannot_be_read(tmp_path: Path, text: str) -> None:
    (tmp_path / document.FILE).write_text(text)

    with pytest.raises(document.Unreadable):
        document.read(tmp_path / document.FILE)


# --- the switch ---------------------------------------------------------------------


def _switch_on(repo: Repo) -> str:
    """Commit the switch set on, with the digest of what the repository holds."""
    repo.commit({"scripts/suite_selection/decision.py": "# the selector\n"})
    digest = switch.proven_digest(repo.root)
    return repo.commit(
        {switch.SWITCH: json.dumps({"selection": switch.ON, "proven": digest})}, "switch on"
    )


def test_the_switch_is_on_only_with_the_digest_of_what_the_proof_proved(tmp_path: Path) -> None:
    repo = Repo(tmp_path / "repo")
    _switch_on(repo)

    assert switch.read(repo.root).on

    repo.commit({"tests/reach/build.py": "# changed\n"})
    stale = switch.read(repo.root)
    assert not stale.on
    assert "changed since planted faults proved them" in stale.why


def test_a_change_outside_what_the_proof_proved_keeps_the_switch_on(tmp_path: Path) -> None:
    repo = Repo(tmp_path / "repo")
    _switch_on(repo)

    repo.commit({PAGE: "text\n"})

    assert switch.read(repo.root).on


def test_the_committed_switch_can_be_read() -> None:
    """A switch that cannot be read runs every pull request whole, as a doubt, so the suite
    fails on it rather than leave selection off unseen (ADR-114 point 4)."""
    switch.read()


@pytest.mark.parametrize("text", ["not json", json.dumps({"selection": "maybe"})])
def test_a_switch_that_says_neither_on_nor_off_cannot_be_read(tmp_path: Path, text: str) -> None:
    repo = Repo(tmp_path / "repo")
    repo.commit({switch.SWITCH: text})

    with pytest.raises(switch.Unreadable):
        switch.read(repo.root)


def test_the_switch_was_set_by_the_newest_commit_that_wrote_it(tmp_path: Path) -> None:
    repo = Repo(tmp_path / "repo")
    set_on = _switch_on(repo)
    repo.commit({PAGE: "later\n"})

    assert switch.set_at(repo.root) == set_on


# --- GitHub, faked ------------------------------------------------------------------


def _run(
    run_id: int,
    head: str,
    *,
    workflow: str = short_check.WORKFLOW_PATH,
    conclusion: str = "success",
    repository: str = REPOSITORY,
    event: str = "push",
    branch: str = "main",
) -> dict[str, Any]:
    return {
        "id": run_id,
        "path": workflow,
        "event": event,
        "head_branch": branch,
        "head_sha": head,
        "conclusion": conclusion,
        "html_url": f"https://github.com/{REPOSITORY}/actions/runs/{run_id}",
        "repository": {"full_name": REPOSITORY},
        "head_repository": {"full_name": repository},
    }


class GitHub:
    """Answers the paths the selector asks, from the runs and artifacts it holds."""

    def __init__(self) -> None:
        self.main: list[dict[str, Any]] = []
        self.runs: dict[int, dict[str, Any]] = {}
        self.artifacts: list[dict[str, Any]] = []
        self.asked: list[str] = []

    def keep(self, name: str, run: dict[str, Any], *, created: str, expired: bool = False) -> None:
        self.runs[run["id"]] = run
        self.artifacts.append(
            {
                "name": name,
                "created_at": created,
                "expired": expired,
                "workflow_run": {"id": run["id"]},
            }
        )

    def __call__(self, path: str) -> Any:
        self.asked.append(path)
        base, _, query = path.partition("?")
        if base == f"repos/{REPOSITORY}/actions/workflows/{short_check.WORKFLOW_FILE}/runs":
            return {"workflow_runs": self.main[:1]}
        if base == f"repos/{REPOSITORY}/actions/artifacts":
            name = query.split("name=")[1].split("&")[0]
            return {"artifacts": [a for a in self.artifacts if a["name"] == name]}
        if base.startswith(f"repos/{REPOSITORY}/actions/runs/"):
            return self.runs[int(base.rsplit("/", 1)[1])]
        raise Full(f"the fake does not answer {path}")


def test_main_is_red_only_where_its_newest_finished_run_on_a_push_failed() -> None:
    api = GitHub()
    api.main = [_run(1, COMMIT, conclusion="failure")]
    assert github.main_state(api, REPOSITORY) == github.RED
    api.main = [_run(1, COMMIT)]
    assert github.main_state(api, REPOSITORY) == github.GREEN


@pytest.mark.parametrize(
    "run",
    [None, _run(1, COMMIT, event="pull_request"), _run(1, COMMIT, repository="fork/project")],
    ids=["no-run", "another-event", "another-repository"],
)
def test_main_s_state_that_cannot_be_read_is_a_doubt(run: dict[str, Any] | None) -> None:
    api = GitHub()
    api.main = [run] if run else []

    with pytest.raises(Full):
        github.main_state(api, REPOSITORY)


def test_the_newest_map_is_a_passing_traced_run_s_on_a_push_to_this_main() -> None:
    api = GitHub()
    traced = github.TRACED_WORKFLOW
    name = github.MAP_ARTIFACT
    api.keep(name, _run(1, "1" * 40, workflow=traced), created="2026-01-01")
    api.keep(name, _run(2, "2" * 40, workflow=traced, conclusion="failure"), created="2026-01-02")
    api.keep(name, _run(3, "3" * 40, workflow=traced, branch="topic"), created="2026-01-03")
    api.keep(name, _run(4, "4" * 40, workflow=traced, repository="fork/p"), created="2026-01-04")
    api.keep(name, _run(5, "5" * 40), created="2026-01-05")
    api.keep(name, _run(6, "6" * 40, workflow=traced), created="2026-01-06", expired=True)
    api.keep(name, _run(7, "7" * 40, workflow=traced), created="2026-01-07")

    assert github.newest_map(api, REPOSITORY, lambda c: c != "7" * 40).id == 1
    assert github.newest_map(api, REPOSITORY).commit == "7" * 40
    with pytest.raises(Full):
        github.newest_map(api, REPOSITORY, lambda _c: False)


def test_a_miss_stands_only_on_a_commit_that_holds_the_switch_as_last_set() -> None:
    api = GitHub()
    api.keep(github.MISS_ARTIFACT, _run(1, "1" * 40), created="2026-01-01", expired=True)

    assert github.miss_standing(api, REPOSITORY, lambda c: c == "1" * 40) is not None
    assert github.miss_standing(api, REPOSITORY, lambda _c: False) is None


def test_a_miss_kept_by_another_workflow_or_repository_does_not_stand() -> None:
    api = GitHub()
    api.keep(github.MISS_ARTIFACT, _run(1, "1" * 40, repository="fork/p"), created="2026-01-01")
    api.keep(
        github.MISS_ARTIFACT,
        _run(2, "2" * 40, workflow=github.TRACED_WORKFLOW),
        created="2026-01-02",
    )

    assert github.miss_standing(api, REPOSITORY, lambda _c: True) is None


# --- the selector -------------------------------------------------------------------


class Landing:
    """A history and a GitHub that answers for it: the switch as `switch` sets it, a
    map of the commit before the change, the change to the capability's script."""

    def __init__(self, root: Path, *, on: bool) -> None:
        self.repo = Repo(root / "repo")
        self.before_switch = self.repo.commit({PAGE: "page\n", SCRIPT: "# script\n"})
        if on:
            _switch_on(self.repo)
        else:
            self.repo.commit({switch.SWITCH: json.dumps({"selection": switch.OFF})})
        self.mapped = self.repo.commit({"docs/other.md": "other\n"})
        self.repo.commit({SCRIPT: "# changed\n"})
        self.api = GitHub()
        self.api.main = [_run(1, self.mapped)]
        self.api.keep(
            github.MAP_ARTIFACT,
            _run(2, self.mapped, workflow=github.TRACED_WORKFLOW),
            created="2026-01-01",
        )
        self.reach = ReachMap(
            self.mapped,
            [Group(files=frozenset({SCRIPT})), Group(files=frozenset({PAGE}))],
            {_t("script"): [0], _t("page"): [1]},
        )
        self.fetched: list[tuple[int, str]] = []
        self.scratch = root / "scratch"
        self.scratch.mkdir()

    def download(self, run_id: int, name: str, into: Path) -> None:
        self.fetched.append((run_id, name))
        into.mkdir(parents=True, exist_ok=True)
        reach_map.write(into / reach_map.MAP_FILE, self.reach)

    def decide(self, event: str = "pull_request") -> select.Outcome:
        env = {"GITHUB_EVENT_NAME": event, "GITHUB_REPOSITORY": REPOSITORY}
        return select.decide(
            env, self.repo.root, self.scratch, self.api, self.download, self.repo.root
        )


def test_a_pull_request_runs_the_tests_its_change_can_reach_where_selection_is_on(
    tmp_path: Path,
) -> None:
    landing = Landing(tmp_path, on=True)

    found = landing.decide()

    assert found.main == github.GREEN
    assert found.selection.selected, found.selection.why
    assert list(found.selection.left_out) == [_t("page")]
    assert found.selection.map_run.endswith("/runs/2")
    assert landing.fetched == [(2, github.MAP_ARTIFACT)]


def test_while_selection_is_off_the_selector_hands_on_the_would_be_selection(
    tmp_path: Path,
) -> None:
    landing = Landing(tmp_path, on=False)

    found = landing.decide()

    assert not found.selection.selected
    assert list(found.selection.left_out) == [_t("page")]
    assert "selection is off" in found.selection.why


def test_a_miss_after_the_switch_was_set_turns_selection_off(tmp_path: Path) -> None:
    landing = Landing(tmp_path, on=True)
    landing.api.keep(github.MISS_ARTIFACT, _run(3, landing.mapped), created="2026-01-02")

    found = landing.decide()

    assert found.selection.would_be
    assert "a miss found on `main`" in found.selection.why


def test_a_miss_before_the_switch_was_set_anew_stands_no_more(tmp_path: Path) -> None:
    landing = Landing(tmp_path, on=True)
    landing.api.keep(github.MISS_ARTIFACT, _run(3, landing.before_switch), created="2026-01-02")

    assert landing.decide().selection.selected


@pytest.mark.parametrize("event", ["push", "merge_group"])
def test_only_a_pull_request_selects(tmp_path: Path, event: str) -> None:
    landing = Landing(tmp_path, on=True)

    found = landing.decide(event)

    assert (found.selection.selected, found.main) == (False, select.UNKNOWN)
    assert landing.api.asked == []


def test_a_red_main_runs_the_whole_suite(tmp_path: Path) -> None:
    landing = Landing(tmp_path, on=True)
    landing.api.main = [_run(1, landing.mapped, conclusion="failure")]

    found = landing.decide()

    assert (found.selection.selected, found.selection.left_out, found.main) == (
        False,
        (),
        github.RED,
    )
    assert "failed" in found.selection.why


def test_a_map_of_a_commit_the_merge_does_not_hold_is_not_used(tmp_path: Path) -> None:
    landing = Landing(tmp_path, on=True)
    landing.api.artifacts.clear()
    landing.api.keep(
        github.MAP_ARTIFACT,
        _run(4, "e" * 40, workflow=github.TRACED_WORKFLOW),
        created="2026-01-03",
    )

    found = landing.decide()

    assert not found.selection.selected
    assert "on a doubt" in found.selection.why
    assert found.main == github.GREEN


def test_a_map_that_names_another_commit_than_its_run_is_a_doubt(tmp_path: Path) -> None:
    landing = Landing(tmp_path, on=True)
    landing.reach = ReachMap(landing.before_switch, [], {})

    found = landing.decide()

    assert not found.selection.selected
    assert "another commit" in found.selection.why


def test_the_command_writes_the_selection_and_its_outputs_and_runs_whole_on_its_own_fault(
    tmp_path: Path,
) -> None:
    out, output, summary = tmp_path / "out", tmp_path / "output", tmp_path / "summary"
    env = {
        "GITHUB_EVENT_NAME": "pull_request",
        "GITHUB_REPOSITORY": REPOSITORY,
        "GITHUB_OUTPUT": str(output),
        "GITHUB_STEP_SUMMARY": str(summary),
    }

    def broken(_path: str) -> Any:
        raise RuntimeError("the fake broke")

    def no_download(_repository: str) -> github.Download:
        def download(_run_id: int, _name: str, _into: Path) -> None:
            raise AssertionError("nothing is fetched")

        return download

    code = select.main(["--checkout", str(tmp_path), "--out", str(out)], env, broken, no_download)

    assert code == 0
    assert output.read_text() == "main=unknown\nselection=whole\n"
    written = document.read(out / document.FILE)
    assert (written.selected, written.left_out) == (False, ())
    assert "the fake broke" in written.why
    assert "### The test selection: the whole suite" in summary.read_text()


def test_the_summary_says_what_share_of_the_tests_and_their_time_the_selection_holds() -> None:
    found = select.Outcome(
        Selection(True, "why", (_t("page"),), COMMIT, "https://run"),
        github.GREEN,
        [_t("script"), _t("page")],
    )

    said = select.summary(found, {_t("script"): 1000, _t("page"): 3000})

    assert "### The test selection: the tests the change can reach" in said
    assert "holds 1 of the 2 tests the map knows, 25% of their time" in said
    assert "`main`'s newest run of `checks` on a push: green" in said


# --- a miss -------------------------------------------------------------------------


def test_the_tests_that_failed_are_read_from_every_part_s_report(tmp_path: Path) -> None:
    for part, failed in (("a/parallel", ["t1", "t2"]), ("b/serial", ["t2", "t3"])):
        (tmp_path / part).mkdir(parents=True)
        (tmp_path / part / "ran.json").write_text(json.dumps({"tests": {}, "failed": failed}))
    (tmp_path / "c").mkdir()
    (tmp_path / "c" / "ran.json").write_text("not json")

    assert misses.failed_in([tmp_path / "a", tmp_path / "b", tmp_path / "c"]) == [
        "t1",
        "t2",
        "t3",
    ]


def test_a_part_that_failed_and_named_no_test_cannot_be_judged() -> None:
    needs = {
        "slice-1": {"result": "success"},
        "slice-2": {"result": "cancelled"},
        "rest": {"result": "failure"},
    }

    assert misses.unjudged_parts(needs, {}) == ["slice-2", "rest"]
    assert misses.unjudged_parts(needs, {"slice-2": ["t1"], "rest": ["t2"]}) == []


def test_a_part_that_named_no_test_is_unjudged_while_another_part_names_one() -> None:
    needs = {
        "slice-1": {"result": "success"},
        "slice-2": {"result": "cancelled"},
        "rest": {"result": "failure"},
    }

    assert misses.unjudged_parts(needs, {"slice-2": [], "rest": ["t1"]}) == ["slice-2"]


def test_every_slice_is_judged_however_many_a_run_has_and_no_other_job() -> None:
    needs = {
        "decide": {"result": "failure"},
        "slice-3": {"result": "cancelled"},
        "slice-5": {"result": "failure"},
    }

    assert misses.unjudged_parts(needs, {}) == ["slice-3", "slice-5"]


def test_the_rerun_step_judges_each_part_by_its_own_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Slice 3 timed out and wrote no report, while a test the remainder kept failed."""
    rest = tmp_path / "reports" / "rest"
    (rest / "serial").mkdir(parents=True)
    (rest / "serial" / "ran.json").write_text(json.dumps({"tests": {}, "failed": ["t1"]}))
    monkeypatch.setattr(misses, "rerun", lambda failed, _scratch: list(failed))
    needs = {
        "slice-1": {"result": "success"},
        "slice-3": {"result": "failure"},
        "rest": {"result": "failure"},
    }
    out = tmp_path / "out"

    code = misses.main(
        [
            "rerun",
            "--report",
            f"slice-3={tmp_path / 'reports' / 'none'}",
            "--report",
            f"rest={rest}",
            "--out",
            str(out),
        ],
        {"PKIT_NEEDS": json.dumps(needs)},
    )

    assert code == 0
    assert json.loads((out / misses.AGAIN).read_text()) == {
        "failed": ["t1"],
        "unjudged": ["slice-3"],
    }


PR = PullRequest(12, "h" * 40, "topic", "main")


@pytest.fixture
def landed(monkeypatch: pytest.MonkeyPatch) -> Callable[..., None]:
    """Set what GitHub says of the landing: its pull request and the selection its last
    full run kept, or that it cannot say."""

    def land(
        pr: PullRequest | None = PR, selection: Selection | None = None, doubt: bool = False
    ) -> None:
        def landing(_api: Any, _repository: str, _commit: str) -> PullRequest | None:
            if doubt:
                raise Full("GitHub cannot say")
            return pr

        def last(*_args: Any) -> Selection | None:
            return selection

        monkeypatch.setattr(github, "landing_pull_request", landing)
        monkeypatch.setattr(github, "last_full_selection", last)

    return land


def _judge(again: misses.Again, tmp_path: Path) -> misses.Judged:
    def download(_run_id: int, _name: str, _into: Path) -> None:
        raise AssertionError("nothing is fetched")

    return misses.judge(again, GitHub(), REPOSITORY, COMMIT, download, tmp_path)


def test_a_test_that_failed_twice_and_that_the_landing_left_out_is_a_miss(
    landed: Callable[..., None], tmp_path: Path
) -> None:
    landed(selection=Selection(True, "why", ("t1",)))

    found = _judge(misses.Again(["t1", "t2"], []), tmp_path)

    assert (found.miss, list(found.tests)) == (True, ["t1"])


def test_a_test_that_failed_twice_and_that_the_landing_kept_is_no_miss(
    landed: Callable[..., None], tmp_path: Path
) -> None:
    landed(selection=Selection(True, "why", ("t9",)))

    assert not _judge(misses.Again(["t1"], []), tmp_path).miss


@pytest.mark.parametrize(
    ("pr", "selection"),
    [(None, None), (PR, None), (PR, Selection(False, "off", ("t1",)))],
    ids=["no-pull-request", "no-selector", "would-be-only"],
)
def test_a_landing_that_did_not_select_has_no_miss(
    landed: Callable[..., None], tmp_path: Path, pr: PullRequest | None, selection: Any
) -> None:
    landed(pr=pr, selection=selection)

    assert not _judge(misses.Again(["t1"], []), tmp_path).miss


def test_a_failure_that_cannot_be_judged_counts_as_a_miss(
    landed: Callable[..., None], tmp_path: Path
) -> None:
    landed(doubt=True)
    assert _judge(misses.Again(["t1"], []), tmp_path).miss

    landed(selection=Selection(True, "why", ("t1",)))
    found = _judge(misses.Again([], ["slice-2"]), tmp_path)
    assert found.miss
    assert "slice-2" in found.why


def test_nothing_that_failed_twice_is_no_miss_and_asks_github_nothing(tmp_path: Path) -> None:
    assert not _judge(misses.Again([], []), tmp_path).miss


def test_the_judging_step_keeps_a_miss_and_fails_nothing(
    landed: Callable[..., None], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    landed(selection=Selection(True, "why", ("t1",)))
    out = tmp_path / "out"
    out.mkdir()
    (out / misses.AGAIN).write_text(json.dumps({"failed": ["t1"], "unjudged": []}))
    summary = tmp_path / "summary"
    env = {"GITHUB_SHA": COMMIT, "GITHUB_REPOSITORY": REPOSITORY}

    code = misses.main(
        ["judge", "--out", str(out)], {**env, "GITHUB_STEP_SUMMARY": str(summary)}, GitHub()
    )

    assert code == 0
    assert json.loads((out / misses.MISS).read_text())["tests"] == ["t1"]
    assert "### The test selection on `main`: a miss" in summary.read_text()


def test_a_landing_s_pull_request_is_the_one_whose_merge_made_the_commit() -> None:
    def api(path: str) -> Any:
        assert path == f"repos/{REPOSITORY}/commits/{COMMIT}/pulls"
        return [
            {"number": 3, "merge_commit_sha": "d" * 40, "merged_at": "x"},
            {"number": 4, "merge_commit_sha": COMMIT, "merged_at": None},
            {
                "number": 5,
                "merge_commit_sha": COMMIT,
                "merged_at": "x",
                "head": {"sha": "h" * 40, "ref": "topic"},
                "base": {"ref": "main"},
            },
        ]

    assert github.landing_pull_request(api, REPOSITORY, COMMIT) == PullRequest(
        5, "h" * 40, "topic", "main"
    )


# --- the proof ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("path", "kind"),
    [
        (".pkit/capabilities/tool/scripts/run.py", proof.CAPABILITY_SCRIPT),
        (".pkit/capabilities/tool/scripts/_lib/util.py", proof.CAPABILITY_LIBRARY),
        (".pkit/templates/page.md", proof.CORE_FILE),
        (".pkit/lifecycle/ownership.py", None),
        (".pkit/project/notes.md", None),
        ("docs/page.md", None),
    ],
)
def test_the_proof_tells_the_kinds_of_file_it_must_cover(path: str, kind: str | None) -> None:
    assert proof.kind_of(path) == kind


def _planted(change_id: str, file: str, outcome: str = proof.CAUGHT) -> proof.Planted:
    return proof.Planted(proof.Fault(f"f-{change_id}", change_id, file, "a", "b"), outcome)


COVERING = [
    _planted("1", ".pkit/capabilities/tool/scripts/run.py"),
    _planted("2", ".pkit/capabilities/tool/scripts/_lib/util.py"),
    _planted("3", ".pkit/templates/page.md"),
]


def test_the_proof_passes_where_three_changes_caught_every_fault_and_covered_each_kind() -> None:
    assert proof.verdict(COVERING) == (0, [])


def test_a_fault_the_selection_missed_fails_the_proof() -> None:
    code, _ = proof.verdict([*COVERING, _planted("4", PAGE, proof.MISSED)])

    assert code == 1


@pytest.mark.parametrize(
    "planted",
    [
        [*COVERING, _planted("4", PAGE, proof.NOT_CAUGHT)],
        [*COVERING, _planted("4", PAGE, proof.WHOLE)],
        COVERING[:2],
        [_planted("1", c.fault.file) for c in COVERING],
    ],
    ids=["caught-by-no-test", "runs-whole", "a-kind-uncovered", "one-change"],
)
def test_a_proof_that_lacks_a_fault_a_kind_or_a_change_is_incomplete(
    planted: list[proof.Planted],
) -> None:
    code, lacks = proof.verdict(planted)

    assert code == 2
    assert lacks
