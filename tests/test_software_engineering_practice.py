"""The one answer that gives the agents their pages of good practice, `pkit
software-engineering pages` (#3971; ADR-116, software-engineering DEC-013).

The query resolves the list of pages and the kinds a project declares as one commit holds
them, joins the two, and gives the project's conventions from the same commit. Most tests
commit a state of an adopter and ask the query of it, run in this process. They follow the
points of ADR-116:

- the kinds: none, declared, or unresolved (point 3);
- the files each page binds on (point 4), and its place and the reading order (point 5);
- the answer at the change's base: what a head's own edits do not reach, a commit with no
  provider, a repair, the conventions, what is set aside, and what the run leaves (point 6).

The declarations and the schemas (points 1 and 2) are `test_software_engineering_kinds.py`'s,
and the document's contract `test_software_engineering_practice_documents.py`'s.
"""

from __future__ import annotations

import errno
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.friction_documents import commit_install
from tests.software_engineering_practice_support import (
    DECLARED,
    GENERAL,
    KIND,
    KIND_PAGE,
    KINDS,
    KINDS_FILE,
    LANGUAGE,
    LANGUAGE_KIND_PAGE,
    OVERLAY,
    PAGES,
    PAGES_FILE,
    SE_REL,
    answer,
    ask,
    binding,
    contribute,
    filler,
    ids,
    language_entry,
    page_of,
    register,
)

PACKAGE = (SE_REL / "package.yaml").as_posix()
PYTHON = ["**/*.py"]
LIBRARY = "library"
LIBRARY_PAGE = f"{GENERAL}.{LIBRARY}"
FRONTEND = "web-frontend"
FRONTEND_PAGE = f"{GENERAL}.{FRONTEND}"
SERVICE = "web-service"
SERVICE_PAGE = f"{GENERAL}.{SERVICE}"


@pytest.fixture
def adopter(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    return make_adopter_repo(
        capabilities=("project-management", "software-engineering"), prepare=commit_install
    )


def _declare(repo: AdopterRepo, value: Any = DECLARED) -> str:
    return repo.commit("declare the kinds", {KINDS_FILE: filler(value)})


def _contribute(repo: AdopterRepo, *entries: dict[str, Any]) -> str:
    contribute(repo, PAGES, list(entries))
    return repo.commit("install the language's capability", None)


# --- no kind, a declaration, or unresolved (ADR-116 point 3) ------------------------------


def test_with_no_declaration_only_the_pages_written_for_no_kind_are_given(
    adopter: AdopterRepo,
) -> None:
    document = answer(adopter, "--commit", "HEAD", "src/tool.py")
    assert document["outcome"] == "resolved"
    assert (document["kinds"], ids(document)) == ([], [GENERAL])
    assert binding(document) == {"src/tool.py": [(GENERAL, 3)]}


def test_a_declared_kind_brings_its_page_on_its_files_alone(adopter: AdopterRepo) -> None:
    _declare(adopter)
    document = answer(
        adopter, "--commit", "HEAD", "src/tool.py", "src/vendor/dep.py", "scripts/release.py"
    )
    assert ids(document) == [GENERAL, KIND_PAGE]
    assert binding(document) == {
        "src/tool.py": [(KIND_PAGE, 2), (GENERAL, 3)],
        "src/vendor/dep.py": [(GENERAL, 3)],
        "scripts/release.py": [(GENERAL, 3)],
    }
    assert document["kinds"] == [{"kind": KIND, **DECLARED[KIND]}]


def _name_no_kinds(repo: AdopterRepo) -> None:
    """software-engineering's package as a release that predates the declaration of kinds
    has it: no such point, and the general page alone in the list's default."""
    yaml = YAML()
    path = repo.root / PACKAGE
    package = yaml.load(path.read_text(encoding="utf-8"))
    points = package["connections"]["extension-points"]["accepts"]
    del points[KINDS]
    points[PAGES]["default"]["value"] = points[PAGES]["default"]["value"][:1]
    with path.open("w", encoding="utf-8") as handle:
        yaml.dump(package, handle)


def test_a_provider_that_predates_the_declaration_has_no_kind(adopter: AdopterRepo) -> None:
    """The base of the change that upgrades software-engineering, and of every branch begun
    ahead of it."""
    _name_no_kinds(adopter)
    adopter.commit("the release before the declaration of kinds", None)
    _declare(adopter)
    document = answer(adopter, "--commit", "HEAD")
    assert (document["outcome"], document["kinds"]) == ("resolved", [])
    assert ids(document) == [GENERAL]


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(filler({"cli-tool": {"covers": ["src/**"]}}), id="a misspelt kind"),
        pytest.param(
            filler({KIND: {"covers": ["src/**"], "excludes": [{"pattern": "src/a.py"}]}}),
            id="an exclusion with no reason",
        ),
        pytest.param("schema_version: 1\nvalue: [\n", id="no YAML"),
        pytest.param(json.dumps({"schema_version": 9, "value": DECLARED}), id="another version"),
    ],
)
def test_a_declaration_that_cannot_be_read_is_never_taken_for_none(
    adopter: AdopterRepo, text: str
) -> None:
    adopter.commit("break the declaration", {KINDS_FILE: text})
    document = answer(adopter, "--commit", "HEAD", "src/tool.py", code=1)
    assert document["outcome"] == "unresolved"
    assert (document["pages"], document["paths"][0]["pages"]) == ([], [])
    assert KINDS in document["why"]
    assert KINDS_FILE in document["fix"] and "pkit validate" in document["fix"]


def test_a_capability_s_contribution_is_no_declaration(adopter: AdopterRepo) -> None:
    contribute(adopter, KINDS, dict(DECLARED))
    adopter.commit("a capability declares a kind", None)
    document = answer(adopter, "--commit", "HEAD", code=1)
    assert LANGUAGE in document["why"]
    # The project's own file for the point does not make it a repair.
    assert answer(adopter, "--commit", "HEAD", KINDS_FILE, code=1)["outcome"] == "unresolved"


def test_a_declaration_saved_where_nothing_reads_it_is_no_kind(adopter: AdopterRepo) -> None:
    misplaced = KINDS_FILE.replace("kinds.yaml", "kind.yaml")
    adopter.commit("misplace the declaration", {misplaced: filler(DECLARED)})
    document = answer(adopter, "--commit", "HEAD")
    assert (document["kinds"], ids(document)) == ([], [GENERAL])


# --- the files each page binds on, and its place (ADR-116 points 4 and 5) -----------------


def test_each_page_binds_by_what_it_is_written_for_and_takes_its_place_from_it(
    adopter: AdopterRepo,
) -> None:
    """The four pages of a tool in one language: the general page, the kind's, the
    language's and the language's page for the kind. The reading order runs from the third
    place to the first."""
    _contribute(
        adopter,
        language_entry(covers=PYTHON),
        language_entry(LANGUAGE_KIND_PAGE, kind=KIND, covers=PYTHON),
    )
    _declare(adopter)
    document = answer(
        adopter, "--commit", "HEAD", "src/export.py", "src/notes.txt", "scripts/release.py"
    )
    assert [(page["id"], page["place"]) for page in document["pages"]] == [
        (GENERAL, 3),
        (LANGUAGE, 2),
        (KIND_PAGE, 2),
        (LANGUAGE_KIND_PAGE, 1),
    ]
    assert binding(document) == {
        "src/export.py": [
            (LANGUAGE_KIND_PAGE, 1),
            (LANGUAGE, 2),
            (KIND_PAGE, 2),
            (GENERAL, 3),
        ],
        "src/notes.txt": [(KIND_PAGE, 2), (GENERAL, 3)],
        "scripts/release.py": [(LANGUAGE, 2), (GENERAL, 3)],
    }
    assert document["information"] == []


def test_a_file_two_kinds_cover_is_bound_by_both_kinds_pages(adopter: AdopterRepo) -> None:
    """A tool whose library lies inside its tree: the library's page, which
    software-engineering ships beside the tool's, binds on the library's files alone, and
    the two are peers there."""
    _declare(adopter, {KIND: {"covers": ["src/**"]}, LIBRARY: {"covers": ["src/lib/**"]}})
    document = answer(adopter, "--commit", "HEAD", "src/lib/parse.py", "src/main.py")
    assert ids(document) == [GENERAL, KIND_PAGE, LIBRARY_PAGE]
    assert binding(document) == {
        "src/lib/parse.py": [(KIND_PAGE, 2), (LIBRARY_PAGE, 2), (GENERAL, 3)],
        "src/main.py": [(KIND_PAGE, 2), (GENERAL, 3)],
    }
    shipped = {page["id"]: page["page"] for page in document["pages"]}
    assert shipped[LIBRARY_PAGE] == (SE_REL / "good-practice" / "library.md").as_posix()


def test_a_web_frontend_s_page_binds_on_the_frontend_s_files_alone(adopter: AdopterRepo) -> None:
    """A repository that keeps a frontend beside its service's code, which is of no declared
    kind: the page software-engineering ships reaches the frontend's files, whatever their
    format, and no other."""
    _declare(adopter, {FRONTEND: {"covers": ["web/**"]}})
    document = answer(adopter, "--commit", "HEAD", "web/index.html", "web/app/x.ts", "api/x.py")
    assert ids(document) == [GENERAL, FRONTEND_PAGE]
    assert binding(document) == {
        "web/index.html": [(FRONTEND_PAGE, 2), (GENERAL, 3)],
        "web/app/x.ts": [(FRONTEND_PAGE, 2), (GENERAL, 3)],
        "api/x.py": [(GENERAL, 3)],
    }
    shipped = {page["id"]: page["page"] for page in document["pages"]}
    assert shipped[FRONTEND_PAGE] == (SE_REL / "good-practice" / "web-frontend.md").as_posix()


def test_a_web_app_s_backend_and_pages_are_each_bound_by_their_own_kind_s_page(
    adopter: AdopterRepo,
) -> None:
    """A web app that keeps its service beside its pages, and declares both kinds: the
    service's page reaches the service's files, whatever their format, and none of the
    frontend's, nor a script of no declared kind."""
    _declare(adopter, {FRONTEND: {"covers": ["web/**"]}, SERVICE: {"covers": ["api/**"]}})
    document = answer(
        adopter, "--commit", "HEAD", "api/orders.py", "api/openapi.yaml", "web/x.ts", "tools/x.py"
    )
    assert ids(document) == [GENERAL, FRONTEND_PAGE, SERVICE_PAGE]
    assert binding(document) == {
        "api/orders.py": [(SERVICE_PAGE, 2), (GENERAL, 3)],
        "api/openapi.yaml": [(SERVICE_PAGE, 2), (GENERAL, 3)],
        "web/x.ts": [(FRONTEND_PAGE, 2), (GENERAL, 3)],
        "tools/x.py": [(GENERAL, 3)],
    }
    shipped = {page["id"]: page["page"] for page in document["pages"]}
    assert shipped[SERVICE_PAGE] == (SE_REL / "good-practice" / "web-service.md").as_posix()


def test_a_language_s_page_written_ahead_of_covers_binds_on_every_file_and_is_reported(
    adopter: AdopterRepo,
) -> None:
    _contribute(adopter, language_entry())
    document = answer(adopter, "--commit", "HEAD", "README.md")
    assert binding(document) == {"README.md": [(LANGUAGE, 3), (GENERAL, 3)]}
    ((told),) = document["information"]
    assert told["id"] == LANGUAGE
    assert "upgrade" in told["message"] and LANGUAGE in told["message"]


def test_a_page_the_project_lists_binds_as_its_fields_say_and_is_not_reported(
    adopter: AdopterRepo,
) -> None:
    ours = {"id": "ours", "page": "docs/ours.md"}
    firmware = {"id": "firmware", "page": "docs/firmware.md", "covers": ["firmware/**"]}
    adopter.commit(
        "list pages of our own",
        {
            PAGES_FILE: filler([ours, firmware]),
            "docs/ours.md": "# Ours\n",
            "docs/firmware.md": "# Firmware\n",
        },
    )
    document = answer(adopter, "--commit", "HEAD", "firmware/boot.c", "src/a.py")
    assert binding(document) == {
        "firmware/boot.c": [("firmware", 2), ("ours", 3), (GENERAL, 3)],
        "src/a.py": [("ours", 3), (GENERAL, 3)],
    }
    assert document["information"] == []


def test_a_page_dropped_with_its_reason_reaches_no_agent(adopter: AdopterRepo) -> None:
    _declare(adopter)
    dropped = [{"id": KIND_PAGE, "reason": "Our conventions hold our tool's practice."}]
    adopter.commit("drop the kind's page", {PAGES_FILE: filler([], remove=dropped)})
    document = answer(adopter, "--commit", "HEAD", "src/tool.py")
    assert ids(document) == [GENERAL]


# --- the answer at the change's base (ADR-116 point 6) ------------------------------------


def test_a_change_s_own_edits_bind_nothing_on_it(adopter: AdopterRepo) -> None:
    """The head narrows the kind, edits its page and adds a convention: asked for the head
    and its base branch, the answer is the merge base's, though the branch moved on."""
    base = _declare(adopter)
    page = (SE_REL / "good-practice" / f"{KIND}.md").as_posix()
    adopter.checkout("change", create=True)
    head = adopter.commit(
        "narrow the kind and rewrite its page",
        {
            KINDS_FILE: filler({KIND: {"covers": ["other/**"]}}),
            page: "# Rewritten\n",
            OVERLAY: "project-conventions:\n  - docs/ours.md\n",
            "docs/ours.md": "# Ours\n",
        },
    )
    adopter.checkout("main")
    adopter.commit("the base branch moves on", {"src/other.py": "x = 1\n"})
    document = answer(adopter, "--head", head, "--base", "main", "src/tool.py")
    assert document["commit"] == base
    assert (document["head"], document["base"]) == (head, "main")
    assert binding(document) == {"src/tool.py": [(KIND_PAGE, 2), (GENERAL, 3)]}
    text = next(p["text"] for p in document["pages"] if p["id"] == KIND_PAGE)
    assert text == adopter.git("show", f"{base}:{page}").stdout
    assert document["conventions"]["files"] == []
    # Once the change has landed, the next one meets its edits.
    after = answer(adopter, "--commit", head, "src/tool.py")
    assert binding(after) == {"src/tool.py": [(GENERAL, 3)]}
    assert [f["path"] for f in after["conventions"]["files"]] == ["docs/ours.md"]


def test_a_commit_with_no_provider_gives_the_conventions_and_no_page(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    """The base of the change that installs software-engineering."""
    repo = make_adopter_repo(
        capabilities=("project-management", "software-engineering"), prepare=commit_install
    )
    manifest = repo.root / ".pkit" / "manifest.yaml"
    installed = manifest.read_text(encoding="utf-8")
    yaml = YAML()
    registry = yaml.load(installed)
    registry["components"] = [c for c in registry["components"] if c["name"] != GENERAL]
    with manifest.open("w", encoding="utf-8") as handle:
        yaml.dump(registry, handle)
    before = repo.commit(
        "before the install",
        {
            ".pkit/manifest.yaml": manifest.read_text(encoding="utf-8"),
            OVERLAY: "project-conventions: [docs/ours.md]\n",
            "docs/ours.md": "# Ours\n",
        },
    )
    document = answer(repo, "--commit", before, "src/tool.py")
    assert (document["outcome"], document["pages"], document["kinds"]) == ("resolved", [], [])
    assert document["conventions"]["files"] == [{"path": "docs/ours.md", "text": "# Ours\n"}]


def test_a_commit_with_no_methodology_installed_gives_nothing(adopter: AdopterRepo) -> None:
    """The backbone would otherwise look above the copy, and answer for the repository."""
    adopter.git("checkout", "-q", "--orphan", "bare")
    adopter.git("rm", "-rq", "--cached", ".")
    adopter.git("commit", "-q", "--allow-empty", "-m", "nothing")
    document = answer(adopter, "--commit", "HEAD", "src/tool.py")
    assert (document["outcome"], document["pages"]) == ("resolved", [])
    assert document["conventions"] == {"entries": [], "files": [], "unread": []}


def test_two_providers_and_none_selected_leave_the_answer_unresolved(adopter: AdopterRepo) -> None:
    register(adopter, "practice-test", {"roles": ["pkit::good-practice"]}, {})
    adopter.commit("a second provider", None)
    document = answer(adopter, "--commit", "HEAD", code=1)
    assert document["outcome"] == "unresolved"
    assert "undefined" in document["why"] and "provider" in document["fix"]


BROKEN_KINDS = filler({"cli-tool": {"covers": ["src/**"]}})
BROKEN_PAGES = filler([{"id": "ours"}])


@pytest.mark.parametrize(
    ("broken", "paths", "given"),
    [
        pytest.param({KINDS_FILE: BROKEN_KINDS}, [KINDS_FILE], [GENERAL], id="the declaration"),
        pytest.param({PAGES_FILE: BROKEN_PAGES}, [PAGES_FILE], [], id="the list of pages"),
        pytest.param(
            {KINDS_FILE: BROKEN_KINDS, PAGES_FILE: BROKEN_PAGES},
            [KINDS_FILE, PAGES_FILE],
            [],
            id="both",
        ),
        pytest.param({KINDS_FILE: BROKEN_KINDS}, [KINDS_FILE, "src/a.py"], None, id="and code"),
        pytest.param({KINDS_FILE: BROKEN_KINDS}, [], None, id="no path"),
    ],
)
def test_a_repair_alone_is_answered_as_though_the_broken_file_were_empty(
    adopter: AdopterRepo, broken: dict[str, str], paths: list[str], given: list[str] | None
) -> None:
    adopter.commit("break it", broken)
    document = answer(adopter, "--commit", "HEAD", *paths, code=0 if given is not None else 1)
    if given is None:
        assert (document["outcome"], document["repaired"]) == ("unresolved", [])
        return
    assert (ids(document), document["kinds"]) == (given, [])
    assert set(document["repaired"]) == {
        {KINDS_FILE: KINDS, PAGES_FILE: PAGES}[path] for path in broken
    }


def test_a_fault_of_a_capability_s_is_no_repair_of_the_project_s_file(adopter: AdopterRepo) -> None:
    """Two causes: the project's file and a contribution, each inert."""
    contribute(adopter, PAGES, [{**language_entry(), "extra": "a key the schema refuses"}])
    adopter.commit("two faults", {PAGES_FILE: BROKEN_PAGES, **_tree(adopter)})
    document = answer(adopter, "--commit", "HEAD", PAGES_FILE, code=1)
    assert LANGUAGE in document["why"]


def _tree(repo: AdopterRepo) -> dict[str, str | None]:
    """The files `contribute` wrote, for a commit that names its paths."""
    folder = repo.pkit / "capabilities" / LANGUAGE
    written = [repo.pkit / "manifest.yaml", *(p for p in folder.rglob("*") if p.is_file())]
    return {p.relative_to(repo.root).as_posix(): p.read_text(encoding="utf-8") for p in written}


def test_the_conventions_are_the_files_the_overlay_names_at_the_commit(
    adopter: AdopterRepo,
) -> None:
    adopter.commit(
        "write our conventions",
        {
            OVERLAY: "project-conventions:\n  - docs/ours.md\n  - ./docs/rules/\n"
            "  - docs/adr/*.md\n  - docs/gone.md\n",
            "docs/ours.md": "# Ours, at the commit\n",
            "docs/rules/a.md": "A\n",
            "docs/rules/deep/b.md": "B\n",
            "docs/adr/one.md": "One\n",
            "docs/adr/one.txt": "no Markdown\n",
        },
    )
    adopter.write({"docs/ours.md": "# Ours, edited since\n"})
    conventions = answer(adopter, "--commit", "HEAD")["conventions"]
    assert {f["path"]: f["text"] for f in conventions["files"]} == {
        "docs/ours.md": "# Ours, at the commit\n",
        "docs/rules/a.md": "A\n",
        "docs/rules/deep/b.md": "B\n",
        "docs/adr/one.md": "One\n",
    }
    assert [u["entry"] for u in conventions["unread"]] == ["docs/gone.md"]


@pytest.mark.parametrize(
    ("entry", "found"),
    [
        ("{root}/docs/ours.md", ["docs/ours.md"]),
        (" docs/ours.md ", ["docs/ours.md"]),
        ("{root}", None),
        ("/docs/ours.md", []),
        ("../docs/ours.md", []),
    ],
    ids=["absolute", "spaced", "the root", "absolute elsewhere", "above the root"],
)
def test_an_overlay_s_path_is_read_by_the_one_rule_for_comparing_paths(
    adopter: AdopterRepo, entry: str, found: list[str] | None
) -> None:
    """ADR-110 point 1. `found` is None where the entry names every file the commit holds."""
    written = entry.format(root=adopter.root)
    adopter.commit(
        "write our conventions",
        {OVERLAY: json.dumps({"project-conventions": [written]}), "docs/ours.md": "# Ours\n"},
    )
    conventions = answer(adopter, "--commit", "HEAD")["conventions"]
    files = [f["path"] for f in conventions["files"]]
    if found is None:
        assert {"docs/ours.md", OVERLAY} <= set(files)
    else:
        assert files == found
        assert [u["entry"] for u in conventions["unread"]] == ([] if found else [written])


def test_the_conventions_are_the_agent_s_own_where_the_overlay_gives_it_others(
    adopter: AdopterRepo,
) -> None:
    adopter.commit(
        "conventions apart",
        {
            OVERLAY: "project-conventions: [docs/all.md]\noverrides:\n  code-reviewer:\n"
            "    project-conventions: [docs/review.md]\n",
            "docs/all.md": "All\n",
            "docs/review.md": "Review\n",
        },
    )
    for args, path in (
        ([], "docs/all.md"),
        (["--agent", "software-engineer"], "docs/all.md"),
        (["--agent", "code-reviewer"], "docs/review.md"),
    ):
        document = answer(adopter, "--commit", "HEAD", *args)
        assert [f["path"] for f in document["conventions"]["files"]] == [path]


def test_an_overlay_that_does_not_read_leaves_the_answer_unresolved(adopter: AdopterRepo) -> None:
    adopter.commit("break the overlay", {OVERLAY: "project-conventions: [\n"})
    document = answer(adopter, "--commit", "HEAD", code=1)
    assert OVERLAY in document["why"] and OVERLAY in document["fix"]


def test_a_page_of_a_kind_nobody_names_is_set_aside_and_the_others_still_given(
    adopter: AdopterRepo,
) -> None:
    unnamed = f"{LANGUAGE}.firmware"
    _contribute(
        adopter,
        language_entry(covers=PYTHON),
        language_entry(unnamed, kind="firmware", covers=PYTHON),
    )
    document = answer(adopter, "--commit", "HEAD", "src/a.py")
    assert ids(document) == [GENERAL, LANGUAGE]
    assert [(s["id"], s["kind"]) for s in document["set_aside"]] == [(unnamed, "firmware")]
    assert "firmware" in document["set_aside"][0]["reason"]


def test_a_listed_page_the_commit_does_not_hold_leaves_the_answer_unresolved(
    adopter: AdopterRepo,
) -> None:
    """Its own repair included, since the file is a capability's."""
    page = page_of(LANGUAGE)
    _contribute(adopter, language_entry(covers=PYTHON))
    adopter.commit("lose the page", {page: None})
    adopter.write({page: "# Back in the working tree alone\n"})
    document = answer(adopter, "--commit", "HEAD", page, code=1)
    assert page in document["why"] and page in document["fix"]
    assert document["pages"] == []


def test_a_page_only_the_project_s_list_names_and_the_commit_lacks_is_its_to_repair(
    adopter: AdopterRepo,
) -> None:
    missing = {"id": "ours", "page": "docs/ours.md"}
    adopter.commit("list a page we never wrote", {PAGES_FILE: filler([missing])})
    unresolved = answer(adopter, "--commit", "HEAD", "src/a.py", code=1)
    assert "docs/ours.md" in unresolved["why"] and PAGES_FILE in unresolved["fix"]
    repair = answer(adopter, "--commit", "HEAD", PAGES_FILE)
    assert (repair["pages"], repair["repaired"]) == ([], [PAGES])


def test_a_file_the_project_leaves_out_of_its_archives_is_still_read(adopter: AdopterRepo) -> None:
    """`export-ignore` on `docs/` would hide the declaration, and read as no kind."""
    adopter.commit("ignore docs", {".gitattributes": "docs export-ignore\n.pkit export-ignore\n"})
    _declare(adopter)
    document = answer(adopter, "--commit", "HEAD", "src/tool.py")
    assert ids(document) == [GENERAL, KIND_PAGE]


def _state(repo: AdopterRepo) -> tuple[str, str, bytes]:
    index = (repo.root / ".git" / "index").read_bytes()
    return repo.git("status", "--porcelain", "--ignored").stdout, repo.head(), index


def test_the_query_changes_nothing_and_leaves_no_copy(adopter: AdopterRepo) -> None:
    """The working tree, the index and HEAD stay as they were, and a copy a killed run left
    goes with the next run. No empty folder stays either: `pkit workspace clean` keeps a
    worktree for a folder named after a capability."""
    _declare(adopter)
    runs = adopter.root / ".agent-workspace" / "software-engineering" / "pages-runs"
    stale = runs / "999999999"
    adopter.write({"src/uncommitted.py": "x = 1\n"})
    answer(adopter, "--commit", "HEAD")
    before = _state(adopter)
    stale.mkdir(parents=True)
    answer(adopter, "--commit", "HEAD", "src/uncommitted.py")
    assert not runs.parent.exists()
    assert runs.parent.parent.is_dir()
    assert _state(adopter) == before


def test_the_query_leaves_what_others_keep_beside_its_folder(adopter: AdopterRepo) -> None:
    beside = ".agent-workspace/software-engineering/kept.txt"
    adopter.write({beside: "another's\n"})
    answer(adopter, "--commit", "HEAD")
    folder = (adopter.root / beside).parent
    assert [path.name for path in folder.iterdir()] == ["kept.txt"]


@pytest.mark.parametrize(
    ("made", "code"),
    [
        pytest.param(f"pages-runs/{os.getpid()}", errno.ENOENT, id="the parent is gone"),
        pytest.param(f"pages-runs/{os.getpid()}", errno.EINVAL, id="the parent is going, on macOS"),
        pytest.param("pages-runs", errno.EEXIST, id="another run made the parent, now gone"),
    ],
)
def test_a_run_that_ends_as_another_starts_does_not_stop_it(
    adopter: AdopterRepo, monkeypatch: pytest.MonkeyPatch, made: str, code: int
) -> None:
    """The run that ends removes the shared folders just as the other makes `made`, which the
    system then refuses with `code`."""
    shared = adopter.root / ".agent-workspace" / "software-engineering"
    make = os.mkdir
    refused: list[Path] = []

    def mkdir(path: Any, *args: Any, **kwargs: Any) -> None:
        folder = Path(path)
        if not refused and folder == shared / made and folder.parent.is_dir():
            shutil.rmtree(shared)
            refused.append(folder)
            raise OSError(code, os.strerror(code), str(folder))
        make(path, *args, **kwargs)

    monkeypatch.setattr(os, "mkdir", mkdir)
    assert answer(adopter, "--commit", "HEAD")["outcome"] == "resolved"
    assert refused == [shared / made]


@pytest.mark.parametrize(
    "args",
    [["--commit", "f" * 40], ["--head", "HEAD", "--base", "no-such-branch"]],
    ids=["the commit", "the base branch"],
)
def test_a_commit_the_clone_does_not_hold_leaves_the_answer_unresolved(
    adopter: AdopterRepo, args: list[str]
) -> None:
    document = answer(adopter, *args, "src/a.py", code=1)
    assert (document["outcome"], document["commit"]) == ("unresolved", None)
    assert "fetch" in document["fix"]


@pytest.mark.parametrize(
    "args",
    [
        [],
        ["--head", "HEAD"],
        ["--base", "main"],
        ["--commit", "HEAD", "--base", "main"],
        ["--commit", "HEAD", "../outside.py"],
        ["--commit", "HEAD", "/etc/passwd"],
    ],
)
def test_a_wrong_call_is_a_usage_error(adopter: AdopterRepo, args: list[str]) -> None:
    result = ask(adopter, *args)
    assert (result.returncode, result.stdout) == (2, "")


# --- the answer as text, and the command as its caller starts it --------------------------


def test_the_text_gives_what_the_document_gives(adopter: AdopterRepo) -> None:
    """An agent reads the text, so it holds each page and the conventions in full, in the
    order to read them, and what binds on each path."""
    _contribute(adopter, language_entry())
    adopter.commit(
        "conventions",
        {OVERLAY: "project-conventions: [docs/ours.md]\n", "docs/ours.md": "# Ours, last\n"},
    )
    _declare(adopter)
    document = answer(adopter, "--commit", "HEAD", "src/tool.py")
    text = ask(adopter, "--commit", "HEAD", "src/tool.py").stdout
    assert text.startswith(f"resolved at commit {adopter.head()}\n")
    texts = [page["text"] for page in document["pages"]] + ["# Ours, last\n"]
    at = [text.index(whole.rstrip("\n")) for whole in texts]
    assert at == sorted(at)
    assert f"src/tool.py: {KIND_PAGE} (place 2), {LANGUAGE} (place 3), {GENERAL} (place 3)" in text
    assert document["information"][0]["message"] in text


def test_an_unresolved_text_says_why_and_the_fix_and_gives_no_page(adopter: AdopterRepo) -> None:
    adopter.commit("break the declaration", {KINDS_FILE: BROKEN_KINDS})
    document = answer(adopter, "--commit", "HEAD", code=1)
    result = ask(adopter, "--commit", "HEAD")
    assert result.returncode == 1
    first, why, fix = result.stdout.splitlines()
    assert first.startswith("unresolved")
    assert (why, fix) == (f"why: {document['why']}", f"fix: {document['fix']}")


@pytest.mark.process(
    "the command an agent types: `pkit` finds it by its registration, runs it with its "
    "packages, and it starts `pkit` in the copy, which must take the copy for its root"
)
@pytest.mark.usefixtures("pkit_on_path", "uv_on_path")
def test_the_registered_command_answers_for_the_commit_and_not_the_working_tree(
    adopter: AdopterRepo,
) -> None:
    _declare(adopter)
    adopter.write({KINDS_FILE: BROKEN_KINDS})
    pkit = shutil.which("pkit")
    assert pkit is not None
    result = subprocess.run(
        [pkit, "software-engineering", "pages", "--commit", "HEAD", "--json", "src/tool.py"],
        cwd=adopter.root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert binding(json.loads(result.stdout)) == {"src/tool.py": [(KIND_PAGE, 2), (GENERAL, 3)]}
    assert Path(adopter.root / KINDS_FILE).read_text(encoding="utf-8") == BROKEN_KINDS
