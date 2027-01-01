"""The floor's check links the project's installed packages into its copies of commits
(software-engineering DEC-023 point 2).

The bundle is a stand-in run by the backbone's means in place of software-engineering-python's:
one entry for two languages, TypeScript and style sheets, which names `node_modules`. Its
checker finds each package a file imports as Node does, in the nearest `node_modules` at or
above the file's folder, and finds a call whose number of arguments is not the package's. It
also logs what each tree it is given holds of installed packages, and the text of each
`web.toml` it holds.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import jsonschema
import pytest
from ruamel.yaml import YAML

from project_kit import default_branch as db
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.software_engineering_floor_support import SE_REL, run_check

PYTHON = Path(".pkit") / "capabilities" / "software-engineering-python"
PROCESS = "the floor's check starts the bundle's command as a process, and runs as one itself"

#: A file imports packages, `import shared`, and calls them, `shared 1`, with a number of
#: arguments; a package's `index.ts` says how many it takes, `takes 1`.
STAND_IN = """\
import json, os, sys
from pathlib import Path
request = json.load(sys.stdin)
tree, ask = Path(request["tree"]), request.get("ask")

def installed():
    held = {}
    for folder, folders, names in os.walk(tree):
        folders[:] = [f for f in folders if f not in (".git", ".agent-workspace", ".pkit")]
        here = Path(folder)
        if "node_modules" in here.relative_to(tree).parts:
            for path in (here / name for name in (*folders, *names)):
                if path.is_symlink():
                    held[path.relative_to(tree).as_posix()] = os.path.realpath(path)
    return held

def package(file, name):
    for folder in (tree / file).parents:
        index = folder / "node_modules" / name / "index.ts"
        if index.is_file():
            return index.read_text().strip()
    return "nothing"

def calls():
    for path in sorted(tree.glob("**/*.ts")):
        file = path.relative_to(tree)
        if "node_modules" in file.parts or file.parts[0] in (".agent-workspace", ".pkit"):
            continue
        for number, line in enumerate(path.read_text().splitlines(), 1):
            if line.startswith("call "):
                _, name, given = line.split()
                found = package(file, name)
                if found != f"takes {given}":
                    yield {"tool": "types", "rule": "call", "file": file.as_posix(),
                           "line": number, "message": f"{name}: {found}, given {given}"}

def settings():
    return {
        path.relative_to(tree).as_posix(): path.read_text()
        for path in tree.glob("**/web.toml")
        if not {".agent-workspace", ".pkit"} & set(path.relative_to(tree).parts)
    }

with open(LOG, "a") as log:
    log.write(json.dumps({**request, "installed": installed(), "settings": settings()}) + "\\n")
if ask == "formatted":
    print(json.dumps({"formatted": [
        {"file": f, "text": (tree / f).read_text().replace("; ", "\\n")} for f in request["files"]
    ]}))
else:
    copies = [
        {"tool": "copies", "rule": "duplicate-code", "file": f, "line": 1, "message": "alike",
         "copy": {"lines": [1], "alike": [{"file": f, "start": 1, "end": 1}]}}
        for f in request["files"] if (tree / f).read_text().startswith("alike")
    ]
    settings = [
        {"tool": "types", "rule": "settings", "file": "web.toml", "line": 1, "message": "odd"}
        for _ in tree.glob("web.toml")
    ]
    print(json.dumps({"findings": copies if ask else [*calls(), *copies, *settings]}))
"""


def _tool(name: str, reads: str, **rest: str) -> dict[str, Any]:
    return {"name": name, "reads": reads, "line": None, **rest}


ENTRY: dict[str, Any] = {
    "id": "web",
    "covers": ["**/*.ts", "**/*.css"],
    "tools": [
        _tool("types", "program"),
        _tool("copies", "program"),
        _tool("format", "file", **{"format-rule": "format"}),
    ],
    "environment": ["web.toml"],
    "packages-folder": "node_modules",
    "command": "check",
    "bound": 60,
}


class Project:
    """An adopter with the stand-in bundle, and what its command logged."""

    def __init__(self, repo: AdopterRepo, log: Path) -> None:
        self.repo = repo
        self.root = repo.root
        self.log = log

    def bundle(self, entry: dict[str, Any]) -> None:
        """The stand-in's entry, in the place of Python's."""
        yaml = YAML()
        path = self.root / PYTHON / "package.yaml"
        package = yaml.load(path.read_text(encoding="utf-8"))
        contributed = package["connections"]["extensions"]["contributes"]
        (point,) = [c for c in contributed if c["point"] == "pkit::code-checks:bundles"]
        point["value"] = [entry]
        with path.open("w", encoding="utf-8") as file:
            yaml.dump(package, file)

    def install(self, name: str, takes: int, folder: str = "node_modules") -> Path:
        """A package from elsewhere, installed in the tree."""
        package = self.root / folder / name
        package.mkdir(parents=True)
        (package / "index.ts").write_text(f"takes {takes}\n", encoding="utf-8")
        return package

    def link(self, place: str, target: str | Path) -> None:
        path = self.root / place
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(target)

    def check(self, *args: str) -> tuple[int, list[tuple[Any, ...]]]:
        """The exit code and the bundle's findings."""
        code, document, stderr = run_check(self.repo, *args)
        assert not [f for f in document["findings"] if f["rule"] == "no-answer"], (document, stderr)
        return code, [
            (f["rule"], f["file"], f["standing"])
            for f in document["findings"]
            if f["bundle"] == "web"
        ]

    def calls(self) -> list[dict[str, Any]]:
        return [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]

    def copies(self) -> dict[str, dict[str, str]]:
        """What each copy held of installed packages, by the copy's name: a path in the copy
        as `copy:<path>`, and one in the tree as `tree:<path>`."""
        root = os.path.realpath(self.root)
        held: dict[str, dict[str, str]] = {}
        for call in self.calls():
            tree = os.path.realpath(call["tree"])
            if tree != root:
                held[Path(tree).name] = {
                    place: target.replace(f"{tree}/", "copy:").replace(f"{root}/", "tree:")
                    for place, target in call["installed"].items()
                }
        return held


@pytest.fixture(autouse=True)
def no_check_base_or_head(monkeypatch: pytest.MonkeyPatch) -> None:
    """A base or head a pipeline names must not decide what these repositories answer."""
    monkeypatch.delenv(db.CHECK_BASE_ENV, raising=False)
    monkeypatch.delenv(db.CHECK_HEAD_ENV, raising=False)


@pytest.fixture
def outside(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A folder outside the repository that holds a package."""
    folder = tmp_path_factory.mktemp("outside")
    (folder / "index.ts").write_text("takes 1\n", encoding="utf-8")
    return folder


@pytest.fixture
def project(
    make_adopter_repo: MakeAdopterRepo, tmp_path_factory: pytest.TempPathFactory
) -> Project:
    """npm workspaces: `app` calls `shared`, a package of the project's own, and `react`, one
    from elsewhere."""
    repo = make_adopter_repo(
        capabilities=("project-management", "software-engineering", "software-engineering-python")
    )
    project = Project(repo, tmp_path_factory.mktemp("log") / "calls.jsonl")
    command = repo.root / PYTHON / "scripts" / "check.py"
    command.write_text(f"#!{sys.executable}\nLOG = {str(project.log)!r}\n{STAND_IN}", "utf-8")
    command.chmod(0o755)
    project.bundle(ENTRY)
    repo.commit(
        "base",
        {
            ".gitignore": "node_modules\n.agent-workspace/\n",
            "packages/app/main.ts": "call shared 1\ncall react 2\n",
            "packages/shared/index.ts": "takes 1\n",
        },
    )
    repo.git("add", "--all")
    repo.git("commit", "--quiet", "--allow-empty", "-m", "the bundle")
    project.install("react", 2)
    project.link("node_modules/shared", "../packages/shared")
    return project


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
@pytest.mark.parametrize("committed", [False, True], ids=["the working tree", "a commit"])
def test_a_change_that_breaks_a_caller_of_the_projects_own_package_fails(
    project: Project, committed: bool
) -> None:
    """The base's copy reads its own `shared`, so the call the change broke is new."""
    base = project.repo.head()
    change = {"packages/shared/index.ts": "takes 2\n"}
    args = ["--base", base]
    if committed:
        args += ["--head", project.repo.commit("the change", change)]
    else:
        project.repo.write(change)
    assert project.check(*args) == (1, [("call", "packages/app/main.ts", "new")])


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
@pytest.mark.parametrize("how", ["unstaged", "staged", "committed"])
def test_a_package_of_the_projects_own_the_change_moves_leads_where_the_base_has_it(
    project: Project, how: str
) -> None:
    """The installed link names the package's new folder, which the base's copy does not
    hold: there it leads to the folder the package was moved from, so the call the change
    broke is new, whether git sees the move as renames or, unstaged, does not. The package's
    settings, a file of the bundle's environment, follow it there too."""
    project.bundle({**ENTRY, "environment": ["**/web.toml"]})
    manifest = {"packages/shared/package.json": "shared\n", "packages/shared/web.toml": "a = 1\n"}
    base = project.repo.commit("its manifest", manifest)
    committed = how == "committed"
    if how == "unstaged":
        (project.root / "packages" / "shared").rename(project.root / "packages" / "common")
    else:
        project.repo.git("mv", "packages/shared", "packages/common")
    project.repo.write(
        {"packages/common/index.ts": "takes 2\n", "packages/common/web.toml": "a = 2\n"}
    )
    (project.root / "node_modules" / "shared").unlink()
    project.link("node_modules/shared", "../packages/common")
    args = ["--base", base]
    if committed:
        args += ["--head", project.repo.commit("moved", files=None)]
    elif how == "staged":
        project.repo.git("add", "--all")
    found = project.check(*args)
    copies = project.copies()
    assert copies["base"]["node_modules/shared"] == "copy:packages/shared", copies
    assert found == (1, [("call", "packages/app/main.ts", "new")])
    if committed:
        assert copies["head"]["node_modules/shared"] == "copy:packages/common"
    (at_base,) = [c["settings"] for c in project.calls() if Path(c["tree"]).name == "base"]
    assert at_base == {"packages/shared/web.toml": "a = 2\n"}


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
@pytest.mark.parametrize("how", ["unstaged", "staged", "committed"])
def test_a_package_taken_out_of_one_that_stays_is_not_read_as_a_move(
    project: Project, how: str
) -> None:
    """The change moves a module of `shared` into a new package, `extra`, and `shared` stays:
    in the base's copy `extra` leads to its own folder, and its settings take nothing of
    `shared`'s place."""
    project.bundle({**ENTRY, "environment": ["**/web.toml"]})
    base = project.repo.commit(
        "its manifest and a module",
        {
            "packages/shared/package.json": "shared\n",
            "packages/shared/web.toml": "a = 1\n",
            "packages/shared/other.ts": "takes 3\n",
        },
    )
    (project.root / "packages" / "extra").mkdir()
    if how == "unstaged":
        (project.root / "packages" / "shared" / "other.ts").rename(
            project.root / "packages" / "extra" / "other.ts"
        )
    else:
        project.repo.git("mv", "packages/shared/other.ts", "packages/extra/other.ts")
    project.repo.write(
        {"packages/extra/package.json": "extra\n", "packages/extra/web.toml": "b = 1\n"}
    )
    project.link("node_modules/extra", "../packages/extra")
    args = ["--base", base]
    if how == "committed":
        args += ["--head", project.repo.commit("extracted", files=None)]
    elif how == "staged":
        project.repo.git("add", "--all")
    project.check(*args)
    assert project.copies()["base"]["node_modules/extra"] == "copy:packages/extra"
    (at_base,) = [c["settings"] for c in project.calls() if Path(c["tree"]).name == "base"]
    assert at_base == {"packages/shared/web.toml": "a = 1\n", "packages/extra/web.toml": "b = 1\n"}


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_every_copy_holds_the_links_and_its_removal_leaves_what_they_lead_to(
    project: Project,
) -> None:
    """The change touches the bundle's environment, whose finding asks for the base under its
    own settings, and copied code its formatter rewrites, which asks for the base formatted."""
    base = project.repo.commit("base", {"a.ts": "alike; more\n", "web.toml": "a = 1\n"})
    head = project.repo.commit("head", {"a.ts": "alike\nmore\n", "web.toml": "a = 2\n"})
    project.check("--base", base, "--head", head)
    links = {
        "node_modules/react": "tree:node_modules/react",
        "node_modules/shared": "copy:packages/shared",
    }
    assert project.copies() == {
        "head": links,
        "base": links,
        "base-formatted-web": links,
        "base-own": links,
    }
    assert not (project.root / ".agent-workspace" / "software-engineering").exists()
    react = project.root / "node_modules" / "react" / "index.ts"
    assert react.read_text(encoding="utf-8") == "takes 2\n"
    assert (project.root / "packages" / "shared" / "index.ts").is_file()


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_scopes_packages_are_told_apart_and_a_scope_of_installed_ones_is_linked_whole(
    project: Project,
) -> None:
    project.install("@ours/icons", 1)
    project.link("node_modules/@ours/shared", "../../packages/shared")
    project.install("@theirs/icons", 1)
    project.repo.write({"packages/app/main.ts": "call shared 1\n"})
    project.check("--base", project.repo.head())
    assert project.copies()["base"] == {
        "node_modules/@ours/icons": "tree:node_modules/@ours/icons",
        "node_modules/@ours/shared": "copy:packages/shared",
        "node_modules/@theirs": "tree:node_modules/@theirs",
        "node_modules/react": "tree:node_modules/react",
        "node_modules/shared": "copy:packages/shared",
    }


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_nothing_is_written_through_a_folder_the_commit_holds_as_a_link(
    project: Project, outside: Path
) -> None:
    """The base holds `frontend` as a link out of the repository, and the head as a folder
    with packages of its own."""
    project.link("frontend", outside)
    base = project.repo.commit("a linked frontend", files=None)
    (project.root / "frontend").unlink()
    head = project.repo.commit("a frontend", {"frontend/main.ts": "call vue 1\n"})
    project.install("vue", 1, "frontend/node_modules")
    code, found = project.check("--base", base, "--head", head)
    assert [path.name for path in outside.iterdir()] == ["index.ts"]
    copies = project.copies()
    vue = "frontend/node_modules/vue"
    assert copies["head"].get(vue) == f"tree:{vue}"
    assert set(copies["base"]) == {"node_modules/react", "node_modules/shared"}
    assert (code, found) == (0, [])


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_what_the_commit_holds_of_the_packages_stays(project: Project) -> None:
    """The commit keeps a package of its own copy of `react` and none of `vue`."""
    project.repo.git("add", "--force", "node_modules/react/index.ts")
    base = project.repo.commit("keep react", files=None)
    project.install("vue", 1)
    (project.root / "node_modules" / "react" / "index.ts").write_text("takes 3\n", "utf-8")
    code, found = project.check("--base", base)
    assert (code, found) == (1, [("call", "packages/app/main.ts", "new")])
    assert project.copies()["base"] == {
        "node_modules/shared": "copy:packages/shared",
        "node_modules/vue": "tree:node_modules/vue",
    }


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_package_that_leads_out_of_the_tree_fails_and_is_named(
    project: Project, outside: Path
) -> None:
    project.link("node_modules/tool", outside)
    project.link("packages/app/node_modules", outside)
    project.repo.write({"packages/app/main.ts": "call shared 1\n"})
    code, found = project.check("--base", project.repo.head())
    assert code == 1
    assert sorted(found) == [
        ("unlinked", "node_modules/tool", "new"),
        ("unlinked", "packages/app/node_modules", "new"),
    ]
    assert set(project.copies()["base"]) == {"node_modules/react", "node_modules/shared"}


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_the_projects_own_package_in_another_checkout_leads_into_the_copy(
    project: Project, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """What another checkout has installed never stands in for the tree's own."""
    other = tmp_path_factory.mktemp("checkouts") / "other"
    project.repo.git("worktree", "add", "--quiet", "--detach", str(other))
    (other / "node_modules" / "vue").mkdir(parents=True)
    project.link("node_modules/@ours/shared", other / "packages" / "shared")
    project.link("node_modules/vue", other / "node_modules" / "vue")
    project.repo.write({"packages/app/main.ts": "call shared 1\n"})
    code, found = project.check("--base", project.repo.head())
    assert (code, found) == (1, [("unlinked", "node_modules/vue", "new")])
    assert project.copies()["base"]["node_modules/@ours/shared"] == "copy:packages/shared"


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_bundle_that_names_no_folder_gets_no_link_and_covers_several_languages(
    project: Project, outside: Path
) -> None:
    project.bundle({key: value for key, value in ENTRY.items() if key != "packages-folder"})
    project.link("node_modules/tool", outside)
    project.repo.write({"packages/app/main.ts": "call shared 1\n", "look.css": "a {}\n"})
    code, found = project.check("--base", project.repo.head())
    assert (code, found) == (0, [])
    assert project.copies() == {"base": {}}
    head, _ = project.calls()
    assert head["files"] == ["look.css", "packages/app/main.ts"]


@pytest.mark.parametrize("name", ["", ".", "..", ".git", "../outside", "a/b", "a\\b"])
def test_the_schema_refuses_a_packages_folder_that_is_no_folders_name(name: str) -> None:
    root = Path(__file__).resolve().parent.parent
    schema = json.loads(
        (root / SE_REL / "schemas" / "code-checks-bundles.schema.json").read_text("utf-8")
    )
    jsonschema.validate([ENTRY], schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate([{**ENTRY, "packages-folder": name}], schema)
