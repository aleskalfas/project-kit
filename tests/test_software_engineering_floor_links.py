"""The floor's check writes to nothing outside its copies of commits (#3971).

A copy holds each link as the commit does, and a link may lead out of the copy. The check
writes the head's environment into the base's copy, and the base's files as the formatter
gives them into a second one, so in each case here the base holds a link, to a file or a
folder outside the repository, where the check writes. What the link leads to stays as it
was, and the check still answers. The bundle is a stand-in run by the backbone's means, in
place of software-engineering-python's command.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from project_kit import default_branch as db
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.software_engineering_floor_support import run_check

PYTHON_COMMAND = ".pkit/capabilities/software-engineering-python/scripts/check.py"
PROCESS = "the floor's check starts the bundle's command as a process, and runs as one itself"

#: The stand-in: it finds the text of the `ruff.toml` its tree holds, at any depth, and one
#: copy in `a.py`. Its formatter splits `a = 1; b = 2` in two lines.
STAND_IN = """\
import json, sys
from pathlib import Path
request = json.load(sys.stdin)
tree, ask = Path(request["tree"]), request.get("ask")
if ask == "formatted":
    texts = [(f, (tree / f).read_text()) for f in request["files"]]
    print(json.dumps({"formatted": [
        {"file": f, "text": t.replace("; ", "\\n")} for f, t in texts
    ]}))
else:
    copy = {"tool": "copies", "rule": "duplicate-code", "file": "a.py", "line": 1,
            "message": "alike other code",
            "copy": {"lines": [1], "alike": [{"file": "b.py", "start": 1, "end": 1}]}}
    settings = [
        {"tool": "ruff", "rule": "settings", "file": "a.py", "line": 1, "message": p.read_text()}
        for p in sorted(tree.glob("**/ruff.toml")) if ".pkit" not in p.parts
    ]
    full = {"findings": [copy, *settings], "exceptions": []}
    print(json.dumps({"findings": [copy]} if ask else full))
"""


@pytest.fixture(autouse=True)
def no_check_base_or_head(monkeypatch: pytest.MonkeyPatch) -> None:
    """A base or head a pipeline names must not decide what these repositories answer."""
    monkeypatch.delenv(db.CHECK_BASE_ENV, raising=False)
    monkeypatch.delenv(db.CHECK_HEAD_ENV, raising=False)


@pytest.fixture
def outside(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A folder outside the repository, with the files the base links to."""
    folder = tmp_path_factory.mktemp("outside")
    (folder / "ruff.toml").write_text("outside = true\n", encoding="utf-8")
    (folder / "a.py").write_text("p = 1; q = 2\n", encoding="utf-8")
    return folder


@pytest.fixture
def repo(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    repo = make_adopter_repo(
        capabilities=("project-management", "software-engineering", "software-engineering-python")
    )
    command = repo.root / PYTHON_COMMAND
    command.write_text(f"#!{sys.executable}\n{STAND_IN}", encoding="utf-8")
    command.chmod(0o755)
    repo.write({"a.py": "p = 1\n", "b.py": "p = 1\n"})
    return repo


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
@pytest.mark.parametrize(
    ("link", "target"),
    [("ruff.toml", "ruff.toml"), ("settings", ".")],
    ids=["the file is a link", "its folder is a link"],
)
def test_the_heads_environment_is_written_over_a_link_and_never_through_it(
    repo: AdopterRepo, outside: Path, link: str, target: str
) -> None:
    (repo.root / link).symlink_to(outside / target)
    repo.commit("base", files=None)
    (repo.root / link).unlink()
    settings = "ruff.toml" if link == "ruff.toml" else "settings/ruff.toml"
    head = repo.commit("head", {settings: "inside = true\n", "a.py": "p = 2\n"})
    code, document, stderr = run_check(repo, "--base", "HEAD~1", "--head", head)
    assert (outside / "ruff.toml").read_text(encoding="utf-8") == "outside = true\n"
    # The base is measured under the head's settings, so what they find there is held.
    found = [(f["message"], f["standing"]) for f in document["findings"] if f["rule"] == "settings"]
    assert found == [("inside = true\n", "held")], (code, document, stderr)


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_the_bases_formatted_text_is_written_over_a_link_and_never_through_it(
    repo: AdopterRepo, outside: Path
) -> None:
    (repo.root / "a.py").unlink()
    (repo.root / "a.py").symlink_to(outside / "a.py")
    repo.commit("base", files=None)
    (repo.root / "a.py").unlink()
    head = repo.commit("head", {"a.py": "p = 1\nq = 2\n"})
    code, document, stderr = run_check(repo, "--base", "HEAD~1", "--head", head)
    assert (outside / "a.py").read_text(encoding="utf-8") == "p = 1; q = 2\n"
    assert [f for f in document["findings"] if f["rule"] == "no-answer"] == [], (code, stderr)
    held = [f["standing"] for f in document["findings"] if f["rule"] == "duplicate-code"]
    assert held == ["held"], json.dumps(document)
