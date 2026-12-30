"""What a change does at a place a sign watches under another name than the place's, in
another letter case or through a link, leaves the sign unread (ADR-126 point 5)."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest

from project_kit.delegation.letter_case import in_any_case
from project_kit.delegation.other_names import may_lead_to
from project_kit.delegation.setting import Area, Level, Setting
from tests.adopter_repo import GitRepo
from tests.delegation_project import (
    CONFIG,
    DESCRIBED,
    DESCRIPTION,
    LAND,
    change_answered,
    copied,
    project,
    push,
    signs_found,
    signs_unread,
)

SETTINGS = ".acme/settings.json"
GRANTS = ".pkit/permissions/project/grants.yaml"
RECORD = ".pkit/decisions/project/PRJ-001-one.md"
FETCH = "grants: [{subject: all, privilege: fetch}]\n"
RUN = '{"permissions": {"allow": ["Run(*)"]}}'
VENDOR = "vendor/shared"


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> GitRepo:
    made = project(tmp_path_factory.mktemp("land"), LAND)
    made.write({SETTINGS: '{"permissions": {"deny": ["Run(rm)"]}}', ".acme/agents/a.md": _agent()})
    made.git("add", "-A")
    made.git("update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},{VENDOR}")
    made.git("commit", "-q", "-m", "what the harness reads, and a submodule")
    push(made)
    return made


@pytest.fixture
def repo(built: GitRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> GitRepo:
    made = copied(built, tmp_path)
    monkeypatch.chdir(made.root)
    return made


def _agent(tool: str = "Read") -> str:
    return f"---\nname: z\ntools: [{tool}]\n---\n"


def _committed(repo: GitRepo, files: dict[str, str], links: dict[str, str] | None = None) -> str:
    """A commit on `main`'s of `files`, and of links by where each leads, written from
    git's objects alone, so neither a file system nor git writes a name otherwise."""
    index = repo.root / ".git" / "index-beside"
    env = {**os.environ, "GIT_INDEX_FILE": str(index)}

    def git(*args: str, stdin: str = "") -> str:
        done = subprocess.run(
            ["git", "-c", "core.ignorecase=false", "-c", "core.precomposeunicode=false", *args],
            cwd=repo.root,
            env=env,
            input=stdin,
            check=True,
            capture_output=True,
            text=True,
        )
        return done.stdout.strip()

    git("read-tree", "main")
    written = {path: ("100644", text) for path, text in files.items()}
    written |= {path: ("120000", led) for path, led in (links or {}).items()}
    for path, (mode, text) in written.items():
        blob = git("hash-object", "-w", "--stdin", stdin=text)
        git("update-index", "--add", "--replace", "--cacheinfo", f"{mode},{blob},{path}")
    tree = git("write-tree")
    return git("commit-tree", tree, "-p", "main", "-m", "a change")


def _landed(repo: GitRepo, files: dict[str, str], links: dict[str, str]) -> None:
    """Have the default branch hold those files and links."""
    repo.git("merge", "-q", "--ff-only", _committed(repo, files, links))
    push(repo)


def _unread_only(change: dict[str, Any], sign: str) -> str:
    """What the answer says of the sign it could not read, which holds the merge."""
    assert not change["handed_on"]
    return signs_unread(change["holds"]).get(sign, "")


@pytest.mark.parametrize(
    ("link", "led", "says"),
    [
        (".acme/agents/shared.md", f"../../{VENDOR}/agents/shared.md", "there is no file"),
        (".acme/agents/z.md", "../../scratch/z.md", "there is no file"),
        (".acme/agents/more", "../../vendor", "a submodule"),
        (".acme/agents/z.md", "../../SRC/app.py", "there is no file"),
    ],
)
def test_a_new_link_whose_files_cannot_be_read_leaves_the_harness_unread(
    repo: GitRepo, link: str, led: str, says: str
) -> None:
    repo.commit("beside the submodule", {"vendor/own/a.md": _agent()})
    push(repo)
    change = change_answered(repo, _committed(repo, {}, {link: led}))
    assert says in _unread_only(change, "harness")


def test_a_link_that_goes_down_another_and_up_again_is_not_read_as_written(repo: GitRepo) -> None:
    """`x/up/../z.md` lies beside the folder `up` leads to, not in `x`."""
    _landed(repo, {"x/z.md": _agent(), "y/z.md": _agent("Net"), "y/up/a": ""}, {"x/up": "../y/up"})
    change = change_answered(
        repo, _committed(repo, {}, {".acme/agents/z.md": "../../x/up/../z.md"})
    )
    assert "out of the repository" in _unread_only(change, "harness")


#: What the default branch holds as a link, where it leads, and an edit there: the link,
#: its target, the target's text before and after, and the signs that watch the link.
THROUGH_A_LINK = [
    (GRANTS, "../../../src/g.yaml", "src/g.yaml", "grants: []\n", FETCH, ["permission"]),
    (
        ".pkit/agents/project/z.md",
        "../../../src/agents/z.md",
        "src/agents/z.md",
        _agent(),
        _agent("Net"),
        ["agent-tool", "agent-writes"],
    ),
    # Through a link to a folder, and one whose text is in another case.
    (
        ".pkit/permissions/project",
        "../../src/model",
        "src/model/grants.yaml",
        "grants: []\n",
        FETCH,
        ["permission"],
    ),
    (GRANTS, "../../../SRC/g.yaml", "src/g.yaml", "grants: []\n", FETCH, ["permission"]),
    (".acme/agents/z.md", "../../SRC/z.md", "src/z.md", _agent(), _agent("Net"), ["harness"]),
    ("VERSION", "src/version", "src/version", "1\n", "2\n", ["release"]),
    (".pkit/VERSION", "../src/version", "src/version", "1\n", "2\n", ["version-target"]),
    (
        "pyproject.toml",
        "src/py.toml",
        "src/py.toml",
        '[project]\ndependencies = ["a"]\n',
        '[project]\ndependencies = ["b"]\n',
        ["package"],
    ),
    (RECORD, "../../../src/one.md", "src/one.md", "One.\n", "Two.\n", ["decision"]),
]


@pytest.mark.parametrize(("link", "led", "target", "before", "after", "signs"), THROUGH_A_LINK)
def test_an_edit_through_a_link_the_default_branch_holds_is_unread(
    repo: GitRepo, link: str, led: str, target: str, before: str, after: str, signs: list[str]
) -> None:
    _landed(repo, {target: before}, {link: led})
    change = change_answered(repo, _committed(repo, {target: after}))
    for sign in signs:
        assert target in _unread_only(change, sign)


def test_an_edit_through_a_link_to_a_link_is_unread(repo: GitRepo) -> None:
    _landed(repo, {"src/g.yaml": "grants: []\n"}, {GRANTS: "../../../src/l", "src/l": "g.yaml"})
    change = change_answered(repo, _committed(repo, {"src/g.yaml": FETCH}))
    assert GRANTS in _unread_only(change, "permission")


def test_a_link_that_leads_nowhere_a_sign_watches_leaves_all_read(repo: GitRepo) -> None:
    _landed(repo, {"src/a.md": "one\n"}, {".pkit/notes/a.md": "../../src/a.md", "loop": "."})
    links = {"src/b.md": "a.md", "src/gone.md": "nothing.md"}
    assert change_answered(repo, _committed(repo, {"src/a.md": "two\n"}, links))["handed_on"]


@pytest.mark.parametrize(
    ("path", "text", "sign"),
    [
        (".acme/Settings.json", RUN, "harness"),
        (".ACME/agents/z.md", _agent("Net"), "harness"),
        (".acme/agents/A.md", _agent(), "harness"),  # it may take the place of a.md
        (".pkit/Permissions/project/profiles/x.yaml", FETCH, "permission"),
        (".pkit/Agents/project/z.md", _agent("Net"), "agent-tool"),
        (".pkit/agents/project/Overlay.yaml", "docs: [src/]\n", "consent"),
        (".pkit/project/Config.yaml", "delegation: {level: land}\n", "setting-raised"),
        (".pkit/adapters/acme/Harness-permissions.json", "{}", "place-lost"),
        (".pkit/Decisions/project/PRJ-001-one.md", "One.\n", "decision"),
        ("version", "2\n", "release"),
        (".pkit/Manifest.yaml", "components: []\n", "version-target"),
        ("Pyproject.toml", '[project]\ndependencies = ["evil"]\n', "package"),
        (".Gitmodules", "", "package"),
    ],
)
def test_a_path_in_another_letter_case_leaves_the_sign_that_watches_it_unread(
    repo: GitRepo, path: str, text: str, sign: str
) -> None:
    change = change_answered(repo, _committed(repo, {path: text}))
    assert path in _unread_only(change, sign)


def test_a_glob_with_an_accent_sees_a_path_that_writes_it_otherwise(repo: GitRepo) -> None:
    named = LAND.replace("src/payments/**", "src/Café/**").replace("VERSION", '"releasé/**"')
    entry = "    - file: vendor/Café/*.json\n"
    _landed(repo, {CONFIG: named.replace("  declaration:", f"{entry}  declaration:")}, {})
    for path in ("src/café/a.py", "src/Cafe\u0301/a.py"):
        change = change_answered(repo, _committed(repo, {path: "a = 1\n"}))
        assert [each["level"] for each in change["files"]] == ["ask"], path
    for path, sign in [
        ("vendor/Cafe\u0301/x.json", "package"),
        ("release\u0301/x", "release"),
        ("RELEASé/x", "release"),
    ]:
        change = change_answered(repo, _committed(repo, {path: "{}\n"}))
        assert path in _unread_only(change, sign)


def test_an_exact_path_beside_others_is_read_as_before(repo: GitRepo) -> None:
    change = change_answered(repo, _committed(repo, {SETTINGS: RUN}))
    assert "allows Run(*)" in signs_found(change["holds"]).get("harness", "")
    assert signs_unread(change["holds"]) == {}


def test_an_area_counts_for_a_path_in_another_letter_case_only_where_it_is_lower() -> None:
    held = Setting(
        level=Level.ANSWER,
        areas=(Area("low", ("src/pay/**",), Level.ASK), Area("high", ("docs/**",), Level.LAND)),
    )
    assert held.level_of("SRC/Pay/a.py") == (Level.ASK, "low")
    assert held.level_of("Docs/a.md") == (Level.ANSWER, None)
    assert held.level_of("docs/a.md") == (Level.LAND, "high")


@pytest.mark.parametrize(
    ("pattern", "path", "matches"),
    [
        (".acme/settings.json", ".ACME/Settings.JSON", True),
        (".acme/settings.json", ".acme/\u017fettings.json", True),  # the long s, which folds to s
        ("docs/é.md", "Docs/E\u0301.md", True),  # an accent written the two ways
        ("src/**/[Z-a]*.py", "SRC/x/A.py", True),  # a range that has no folded form
        ("src/*.py", "src/x/a.py", False),
        ("src/Café/**", "src/café/a.py", True),
        ("src/Café/**", "src/CAFE\u0301/a.py", True),
        ("src/Cafe\u0301/**", "src/CAFé/a.py", True),
        ("src/Café/**", "src/cafe/a.py", False),
        ("src/Straße/**", "src/STRASSE/a.py", True),  # a letter that folds to two
        ("src/caf?.py", "SRC/CAFé.py", True),  # one character, however it is written
        ("src/[à-ü]*.py", "src/E\u0301.py", True),  # a range that has no decomposed form
        ("src", "SRC/x", True),
        ("src", "srcs/x", False),
    ],
)
def test_a_pattern_in_any_case(pattern: str, path: str, matches: bool) -> None:
    assert in_any_case(pattern)(path) is matches


@pytest.mark.parametrize(
    ("link", "pattern", "may"),
    [
        (".acme/agents/z", ".acme/agents/**/*.md", True),
        (".ACME", ".acme/agents/**/*.md", True),
        ("src", ".acme/agents/**/*.md", False),
        ("vendor/x", "./vendor", True),
        ("packages/a", "packages/*/lock.json", True),
        ("packages/a/b", "packages/*/lock.json", False),
        # A pattern that opens with `**`: only what gets past it.
        ("src/.acme", "**/.acme/agents/**/*.md", True),
        ("src/.acme/agents/z", "**/.acme/agents/**/*.md", True),
        ("docs/latest", "**/.acme/agents/**/*.md", False),
        ("docs/lock.json", "**/*.json", True),
        ("docs/latest", "**/*.json", False),
        ("docs/latest", "docs/**", True),
        ("docs/latest", "**", True),
    ],
)
def test_where_a_link_may_put_a_file_at_a_pattern(link: str, pattern: str, may: bool) -> None:
    assert may_lead_to(link, pattern) is may


#: What a harness that reads its settings and agents from any folder takes permissions from.
IN_ANY_FOLDER = DESCRIBED | {
    "files": [each | {"file": f"**/{each['file']}"} for each in DESCRIBED["files"]]
}


@pytest.fixture
def in_any_folder(repo: GitRepo) -> GitRepo:
    """The project where its harness's files lie in any folder, holding links that lead
    through another and concern none of them."""
    links = {"docs/current": "v2", "docs/v2/more": "../v1", "apps/web": "../packages/web"}
    held = {
        DESCRIPTION: json.dumps(IN_ANY_FOLDER),
        "docs/v1/a.md": "One.\n",
        "packages/web/.acme/settings.json": '{"permissions": {"deny": ["Run(rm)"]}}',
    }
    _landed(repo, held, links)
    return repo


def test_a_link_that_gets_no_further_than_an_opening_wildcard_leaves_all_read(
    in_any_folder: GitRepo,
) -> None:
    links = {"docs/latest": "v3", "docs/newest": "current"}
    change = change_answered(in_any_folder, _committed(in_any_folder, {}, links))
    assert change["handed_on"], change["holds"]


@pytest.mark.parametrize(
    ("link", "led", "says"),
    [
        ("src/.acme", "../scratch", "there is no file"),
        ("src/.acme/agents/z.md", "../../../scratch/z.md", "there is no file"),
        ("tools", "../elsewhere", "out of the repository"),  # it may hold a folder of its own
    ],
)
def test_a_link_that_may_hold_a_harness_s_folder_leaves_it_unread(
    in_any_folder: GitRepo, link: str, led: str, says: str
) -> None:
    change = change_answered(in_any_folder, _committed(in_any_folder, {}, {link: led}))
    assert says in _unread_only(change, "harness")


def test_a_harness_s_folder_is_read_wherever_it_lies(in_any_folder: GitRepo) -> None:
    files = {"src/.acme/agents/z.md": _agent("Net"), "packages/web/.acme/settings.json": RUN}
    change = change_answered(in_any_folder, _committed(in_any_folder, files))
    found = signs_found(change["holds"]).get("harness", "")
    assert "src/.acme/agents/z.md allows Net" in found
    assert "packages/web/.acme/settings.json allows Run(*)" in found
    assert "apps/web/.acme/settings.json allows Run(*)" in found  # through a link to a folder
    assert signs_unread(change["holds"]) == {}
