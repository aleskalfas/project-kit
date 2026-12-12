"""Reading files at a commit starts no git process per file, and the friction readings look
up each record and parse each settings text once (#3582).

- **A commit's tree** (`friction_git.CommitTree`) reads its files through one
  `git cat-file --batch` process: one its caller passes, which stays the caller's
  to close, or one of its own, opened at its first read and closed with the tree.
- **A commit's file list** is read once for the run, however many trees are
  built from it; a name such as a branch is listed each time.
- **The readings at a commit** start as many git processes for one artefact as
  for many: `friction artefacts --at`, `rule-sets reach --at`, `rule-sets
  altered` and the repository check.
- **A record's file** is looked up once for each reading of the artefacts,
  however many anchors name it.
- **The agents overlay** is parsed once for each text it holds, and each caller
  gets a copy of its own.

What each reading prints is the same as before: the modules of each reading
hold it.
"""

from __future__ import annotations

import subprocess
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import click
import pytest
from click.testing import CliRunner

from project_kit import agent_overlay_values, decisions, friction_check, friction_git
from project_kit import friction_discovery as fd
from project_kit.cli import main
from project_kit.friction_git import BlobReader, CommitTree
from tests.adopter_repo import AdopterRepo, GitRepo, MakeAdopterRepo
from tests.friction_documents import POINTED, commit_install, pointed_record

CONFIG = ".pkit/project/config.yaml"
OVERLAY = ".pkit/agents/project/overlay.yaml"
ADR_FOLDER = "docs/architecture/decisions"
REPO = Path(__file__).resolve().parents[1]
#: The reader of overlay values and the ownership module, as sync copies them.
READER = ".pkit/agents/overlay_values.py"
OWNERSHIP = ".pkit/lifecycle/ownership.py"


@pytest.fixture
def started(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    """Each git process this process starts, by its arguments after `git`."""
    found: list[list[str]] = []
    real = subprocess.Popen.__init__

    def counted(self: subprocess.Popen[Any], args: Any, *rest: Any, **kwargs: Any) -> None:
        if isinstance(args, (list, tuple)) and args and str(args[0]) == "git":
            found.append([str(arg) for arg in args[1:]])
        real(self, args, *rest, **kwargs)

    monkeypatch.setattr(subprocess.Popen, "__init__", counted)
    return found


# --- a commit's tree --------------------------------------------------------------------


@pytest.fixture
def repo(tmp_path: Path) -> GitRepo:
    made = GitRepo.init(tmp_path / "work")
    made.commit("files", {f"docs/{n}.md": f"# {n}\n" for n in range(5)})
    return made


PATHS = [f"docs/{n}.md" for n in range(5)]


def _cat_files(started: list[list[str]]) -> int:
    return sum(1 for args in started if args[:1] == ["cat-file"])


def test_a_tree_reads_its_files_through_one_process_of_its_own_and_closes_it(
    repo: GitRepo, started: list[list[str]]
) -> None:
    """Read one file at a time, a tree's files start one `git cat-file` between them, opened
    at the first read, and the tree closes it as it is left."""
    with CommitTree(repo.root, repo.head()) as tree:
        assert _cat_files(started) == 0  # nothing read yet
        read = {rel: tree.read_bytes([rel])[rel] for rel in PATHS}
        reader = tree._owned
        assert reader is not None
    assert read == {rel: f"# {n}\n".encode() for n, rel in enumerate(PATHS)}
    assert _cat_files(started) == 1
    assert reader._process.poll() is not None


def test_a_tree_read_again_once_closed_opens_another_process(
    repo: GitRepo, started: list[list[str]]
) -> None:
    tree = CommitTree(repo.root, repo.head())
    assert tree.read_bytes(PATHS[:1]) == {PATHS[0]: b"# 0\n"}
    tree.close()
    tree.close()  # closing twice closes nothing more
    assert tree.read_bytes(PATHS[1:2]) == {PATHS[1]: b"# 1\n"}
    tree.close()
    assert _cat_files(started) == 2


def test_a_reader_the_caller_passes_stays_open_once_the_tree_is_closed(
    repo: GitRepo, started: list[list[str]]
) -> None:
    reader = BlobReader(repo.root)
    try:
        with CommitTree(repo.root, repo.head(), reader) as tree:
            tree.read_bytes(PATHS)
        with CommitTree(repo.root, repo.head(), reader) as again:
            assert again.read_bytes(PATHS[:1]) == {PATHS[0]: b"# 0\n"}
        assert reader._process.poll() is None
        assert _cat_files(started) == 1
    finally:
        reader.close()


def test_a_tree_dropped_unclosed_closes_its_process(
    repo: GitRepo, started: list[list[str]]
) -> None:
    tree = CommitTree(repo.root, repo.head())
    tree.read_bytes(PATHS)
    reader = tree._owned
    assert reader is not None
    del tree
    assert reader._process.poll() is not None


def test_a_commit_s_files_are_listed_once_however_many_trees_are_built_from_it(
    repo: GitRepo, started: list[list[str]]
) -> None:
    """By its object id, a commit is listed once for the run; by a name, which may come to
    name another commit, each time."""
    commit = repo.head()
    trees = [CommitTree(repo.root, commit) for _ in range(3)]
    assert [args[0] for args in started].count("ls-tree") == 1
    assert all(tree.files() == trees[0].files() for tree in trees)
    assert all(tree.entry(PATHS[0]) == trees[0].entry(PATHS[0]) for tree in trees)
    CommitTree(repo.root, "main")
    CommitTree(repo.root, "main")
    assert [args[0] for args in started].count("ls-tree") == 3


def test_a_tree_reads_what_one_batch_read_gives(repo: GitRepo) -> None:
    """The bytes of each path, through the tree's own reader, are those one `git cat-file
    --batch` gives for its object; a path the commit does not hold reads as none."""
    commit = repo.head()
    paths = [*PATHS, "missing.md", PATHS[0]]
    objects = [repo.git("rev-parse", f"{commit}:{rel}").stdout.strip() for rel in PATHS]
    batch = friction_git.run_git(
        repo.root, "cat-file", "--batch", stdin="".join(f"{o}\n" for o in objects).encode()
    ).stdout
    expected: dict[str, bytes | None] = {"missing.md": None}
    offset = 0
    for rel in PATHS:
        header_end = batch.index(b"\n", offset)
        size = int(batch[offset:header_end].split(b" ")[2])
        expected[rel] = batch[header_end + 1 : header_end + 1 + size]
        offset = header_end + 1 + size + 1
    with CommitTree(repo.root, commit) as tree:
        assert tree.read_bytes(paths) == expected


# --- the readings at a commit -----------------------------------------------------------


def _record(number: int) -> str:
    """A pointed project record, `PRJ-9NN`."""
    return pointed_record().replace("PRJ-900", f"PRJ-{900 + number}")


def _page(number: int) -> str:
    """A page anchoring a point of its own record, a path and a point of `PRJ-900`."""
    return (
        f"---\nid: page-{number}\npkit:\n  friction:\n    anchors:\n"
        f"      path: [src/**]\n      record: [PRJ-{900 + number}#1, PRJ-900#2]\n---\n\n"
        f"# Page {number}\n"
    )


def _project(make: MakeAdopterRepo, root: Path, pages: int) -> tuple[AdopterRepo, str]:
    """An adopter whose base holds the install, and whose head adds `pages` pages, each
    anchoring a record of its own: so many files to read at the head. With the base."""
    adopter = make(prepare=commit_install, root=root)
    base = adopter.head()
    files = {
        CONFIG: "friction:\n  places: [notes]\n",
        "src/a.py": "a\n",
        POINTED: pointed_record(),
        **{
            f".pkit/decisions/project/PRJ-{900 + n}-own.md": _record(n) for n in range(1, pages + 1)
        },
        **{f"notes/page-{n}.md": _page(n) for n in range(1, pages + 1)},
    }
    adopter.commit("pages", files)
    return adopter, base


READINGS: dict[str, list[str]] = {
    "friction artefacts --at": ["friction", "artefacts", "--at", "HEAD", "--json"],
    "rule-sets reach --at": ["rule-sets", "reach", "--at", "HEAD", "--json"],
    "rule-sets altered": ["rule-sets", "altered", "--base", "{base}", "--head", "HEAD", "--json"],
    "the repository check": ["friction", "check", "--all", "--json"],
}


@pytest.mark.parametrize("reading", list(READINGS))
def test_a_reading_at_a_commit_starts_as_many_git_processes_for_one_file_as_for_many(
    make_adopter_repo: MakeAdopterRepo,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    started: list[list[str]],
    reading: str,
) -> None:
    counts: dict[int, list[str]] = {}
    for pages in (6, 1):
        adopter, base = _project(make_adopter_repo, tmp_path / f"pages-{pages}", pages)
        monkeypatch.chdir(adopter.root)
        args = [arg.replace("{base}", base) for arg in READINGS[reading]]
        started.clear()
        result = CliRunner().invoke(main, args)
        assert result.exception is None or isinstance(result.exception, SystemExit), result.output
        assert result.exit_code in (0, 1), result.output
        counts[pages] = sorted(args[0] for args in started)
    assert counts[1] == counts[6]


# --- a record's file, once for each reading ---------------------------------------------


def test_a_record_s_file_is_looked_up_once_however_many_anchors_name_it(
    make_adopter_repo: MakeAdopterRepo,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    adopter, _base = _project(make_adopter_repo, tmp_path / "pages", 4)
    looked_up: list[str] = []
    real = friction_check.record_file

    def counted(root: Path, files: Any, record: str, **kwargs: Any) -> str | None:
        looked_up.append(record)
        return real(root, files, record, **kwargs)

    monkeypatch.setattr(friction_check, "record_file", counted)
    with CommitTree(adopter.root, adopter.head()) as tree:
        document = fd.artefacts_document(adopter.root, tree)
    named = {
        anchor["value"]
        for artefact in document["artefacts"]
        for anchor in artefact["part_anchors"]
        if anchor["kind"] == "record"
    }
    assert {"PRJ-900#2", "PRJ-901#1", "PRJ-904#1"} <= named
    assert sorted(looked_up) == sorted(set(looked_up))
    assert {"PRJ-900", "PRJ-901", "PRJ-904"} <= set(looked_up)


# --- the agents overlay, once for each text ---------------------------------------------


@pytest.fixture
def overlaid(tmp_path: Path) -> Iterator[Path]:
    (tmp_path / ADR_FOLDER).mkdir(parents=True)
    for module in (READER, OWNERSHIP):
        (tmp_path / module).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / module).write_bytes((REPO / module).read_bytes())
    overlay = tmp_path / OVERLAY
    overlay.parent.mkdir(parents=True)
    overlay.write_text(f"adr-records:\n  - {ADR_FOLDER}/\nother: [1, 2]\n", encoding="utf-8")
    agent_overlay_values.load(tmp_path)._read.cache_clear()
    yield tmp_path


def test_the_overlay_is_parsed_once_for_each_text(overlaid: Path) -> None:
    """The reader of overlay values parses each text of the overlay once in a process, and
    gives each value as a tuple, which no caller can change (ADR-110 point 1)."""
    cache: Any = agent_overlay_values.load(overlaid)._read
    first = decisions._load_overlay(overlaid)
    second = decisions._load_overlay(overlaid)
    assert first.top_level("other").values == ("1", "2")
    assert second.top_level("adr-records").values == (f"{ADR_FOLDER}/",)
    assert decisions.resolve_adr_records_dir(overlaid) == (overlaid / ADR_FOLDER).resolve()
    info = cache.cache_info()
    assert (info.misses, info.hits) == (1, 2)
    (overlaid / OVERLAY).write_text("adr-records: [elsewhere/]\n", encoding="utf-8")
    assert decisions._load_overlay(overlaid).top_level("adr-records").values == ("elsewhere/",)
    assert cache.cache_info().misses == 2


def test_an_overlay_that_does_not_parse_is_refused_naming_its_file(overlaid: Path) -> None:
    """The refusal names the overlay, and the position in it; a refusal is never kept, so
    each reading says it."""
    (overlaid / OVERLAY).write_text("adr-records:\n  - [a\nfoo: : bar\n", encoding="utf-8")
    for _ in range(2):
        with pytest.raises(click.ClickException) as refused:
            decisions._load_overlay(overlaid)
        said = refused.value.message
        assert said.startswith(f"the agents overlay, {OVERLAY}, does not read")
        assert "while parsing a flow sequence" in said
        assert "line 2, column 5" in said
