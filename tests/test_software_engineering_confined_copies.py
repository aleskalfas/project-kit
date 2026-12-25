"""`pkit software-engineering check` and `pages` in a confined session, whose sandbox refuses
every write to some paths, a copy's of a commit included (#4110).

The refusal here is git's own: a filter that fails on each such path as git writes it, so a
copy that holds one cannot be made. Claude Code's sandbox stops the same write on a Mac,
which the project's checks do not run on. The bundle is a script of the project's own that
finds each line holding `bad`.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Sequence

import pytest

from project_kit import default_branch as db
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.friction_documents import commit_install
from tests.software_engineering_floor_support import run_check
from tests.software_engineering_practice_support import OVERLAY, answer

FILLER = "docs/pkit/fillers/pkit/code-checks/bundles.yaml"
SCRIPT = "checks/own.py"
PROCESS = "the floor's check starts the bundle's command as a process, and runs as one itself"

FIND_BAD = f"""\
#!{sys.executable}
import json, sys
from pathlib import Path
request = json.load(sys.stdin)
print(json.dumps({{"findings": [
    {{"tool": "own", "rule": "bad", "file": file, "line": number, "message": "bad"}}
    for file in request["files"]
    for number, line in enumerate((Path(request["tree"]) / file).read_text().splitlines(), 1)
    if "bad" in line
]}}))
"""

#: A file at each kind of path the sandbox refuses: a folder of the harness's, one of an
#: editor's, and a file, each at the root and below it.
REFUSED = (
    ".claude/agents/builder.md",
    ".claude/commands/style.md",
    ".mcp.json",
    ".vscode/settings.json",
    "packages/one/.claude/agents/builder.md",
    "packages/one/.vscode/settings.json",
    ".idea/pyproject.toml",
)


@pytest.fixture(autouse=True)
def no_check_base_or_head(monkeypatch: pytest.MonkeyPatch) -> None:
    """A base or head a pipeline names must not decide what these repositories answer."""
    monkeypatch.delenv(db.CHECK_BASE_ENV, raising=False)
    monkeypatch.delenv(db.CHECK_HEAD_ENV, raising=False)


@pytest.fixture
def repo(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    repo = make_adopter_repo(
        capabilities=("project-management", "software-engineering"), prepare=commit_install
    )
    repo.commit("the harness's and the editor's files", dict.fromkeys(REFUSED, "bad\n"))
    return repo


def _confine(repo: AdopterRepo) -> None:
    """From here on, git fails to write each of `REFUSED` in this repository."""
    repo.git("config", "filter.refused.smudge", "false")
    repo.git("config", "filter.refused.clean", "cat")
    repo.git("config", "filter.refused.required", "true")
    attributes = repo.root / ".git" / "info" / "attributes"
    attributes.parent.mkdir(exist_ok=True)
    attributes.write_text("".join(f"/{path} filter=refused\n" for path in REFUSED), "utf-8")


def _bundle(repo: AdopterRepo, covers: Sequence[str]) -> None:
    """The project's bundle on the files `covers` names, committed with code to check."""
    entry = {
        "id": "project.own",
        "covers": list(covers),
        "tools": [{"name": "own", "reads": "file", "line": None}],
        "file": SCRIPT,
        "query-contract": True,
        "bound": 60,
    }
    repo.write(
        {
            SCRIPT: FIND_BAD,
            FILLER: json.dumps({"schema_version": 1, "value": [entry]}),
            "src/a.py": "bad = 1\n",
        }
    )
    (repo.root / SCRIPT).chmod(0o755)
    repo.commit("a check of the project's own", None)


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
@pytest.mark.parametrize("committed", [False, True], ids=["the working tree", "a commit"])
def test_the_check_judges_a_changed_file_as_it_does_outside_the_sandbox(
    repo: AdopterRepo, committed: bool
) -> None:
    _bundle(repo, ["**/*.py"])
    base = repo.head()
    change = {"src/a.py": "bad = 1\nworse = 'bad'\n"}
    if committed:
        args = ["--base", base, "--head", repo.commit("the change", change)]
    else:
        repo.write(change)
        args = ["--base", base]
    outside = run_check(repo, *args)
    _confine(repo)
    code, document, stderr = run_check(repo, *args)
    found = [(f["rule"], f["file"], f["line"], f["standing"]) for f in document["findings"]]
    assert found == [("bad", "src/a.py", 1, "held"), ("bad", "src/a.py", 2, "new")], stderr
    assert (code, document) == outside[:2]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_file_a_bundle_reads_is_in_the_copy_wherever_it_lies(repo: AdopterRepo) -> None:
    """Outside the sandbox it is checked as before. Inside, where it cannot be copied, the
    check fails and names it, and never passes as though the base had not held it."""
    _bundle(repo, ["**/*.json"])
    base = repo.head()
    repo.write({".mcp.json": "bad\nmore\n"})
    code, document, _ = run_check(repo, "--base", base)
    assert [(f["file"], f["standing"]) for f in document["findings"]] == [(".mcp.json", "held")]
    assert code == 0
    _confine(repo)
    code, document, _ = run_check(repo, "--base", base)
    (finding,) = document["findings"]
    assert (code, finding["rule"]) == (1, "unreadable")
    assert ".mcp.json" in finding["message"]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_bundle_with_no_file_to_check_asks_nothing_of_the_copies(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    """The Python bundle has no file here, and a file of its environment lies where the
    copies leave it out. The project's own bundle is judged as though it were alone."""
    repo = make_adopter_repo(
        capabilities=("project-management", "software-engineering", "software-engineering-python"),
        prepare=commit_install,
    )
    repo.commit("the harness's and the editor's files", dict.fromkeys(REFUSED, "bad\n"))
    _bundle(repo, ["**/*.txt"])
    base = repo.commit("a text", {"a.txt": "bad\n"})
    head = repo.commit("the change", {"a.txt": "bad\nworse, bad\n"})
    outside = run_check(repo, "--base", base, "--head", head)
    _confine(repo)
    code, document, stderr = run_check(repo, "--base", base, "--head", head)
    found = [(f["rule"], f["file"], f["line"], f["standing"]) for f in document["findings"]]
    assert found == [("bad", "a.txt", 1, "held"), ("bad", "a.txt", 2, "new")], stderr
    assert (code, document) == outside[:2]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
@pytest.mark.parametrize(
    "links",
    [
        {"docs/style.md": "../.claude/commands/style.md"},
        {"docs/style.md": "../ours/style.md", "ours": ".claude/commands"},
        {
            "docs/style.md": "../.vscode/style.md",
            ".vscode/style.md": "../.claude/commands/style.md",
        },
    ],
    ids=["to a file left out", "through a linked folder", "through a link left out"],
)
def test_a_covered_file_that_links_to_one_left_out_is_read_at_the_base(
    repo: AdopterRepo, links: dict[str, str]
) -> None:
    """The change writes a file of its own in the link's place and keeps the line the link
    led to, so the base had that line."""
    _bundle(repo, ["docs/*.md"])
    for path, target in links.items():
        (repo.root / path).parent.mkdir(exist_ok=True)
        (repo.root / path).symlink_to(target)
    base = repo.commit("link our style", None)
    (repo.root / "docs/style.md").unlink()
    repo.write({"docs/style.md": "bad\nmore\n"})
    code, document, stderr = run_check(repo, "--base", base)
    found = [(f["rule"], f["file"], f["line"], f["standing"]) for f in document["findings"]]
    assert found == [("bad", "docs/style.md", 1, "held")], stderr
    assert code == 0


def test_the_pages_answer_with_the_conventions_wherever_they_lie(repo: AdopterRepo) -> None:
    """A page of the conventions the copy leaves out, or one that links to it, keeps its
    text."""
    repo.write(
        {
            OVERLAY: "project-conventions:\n  - docs/style.md\n  - .claude/commands/style.md\n",
            ".claude/commands/style.md": "Name things plainly.\n",
        }
    )
    (repo.root / "docs").mkdir(exist_ok=True)
    (repo.root / "docs" / "style.md").symlink_to("../.claude/commands/style.md")
    repo.commit("write our conventions", None)
    outside = answer(repo, "--commit", "HEAD", "src/a.py")
    _confine(repo)
    document = answer(repo, "--commit", "HEAD", "src/a.py")
    assert document["outcome"] == "resolved"
    assert document["conventions"]["unread"] == []
    assert {f["path"]: f["text"] for f in document["conventions"]["files"]} == {
        "docs/style.md": "Name things plainly.\n",
        ".claude/commands/style.md": "Name things plainly.\n",
    }
    assert document == outside
