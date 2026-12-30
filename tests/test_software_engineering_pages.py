"""The list of pages (#3737; ADR-113, software-engineering DEC-007 point 6).

software-engineering provides the `pkit::good-practice` role and defines the point of
pages, `pkit::good-practice:pages`: additive, inert `fail`, its own pages the default,
which always takes part: the general page, and one for each kind of software it names
(DEC-013). A capability for a language adds its page. The software-engineer and the three
reviewers take what it resolves to from `pkit software-engineering pages` (ADR-116), whose
tests are `test_software_engineering_practice.py`, and read no page that answer omits.

Four layers:

- the pieces: the declaration and the companion schema;
- the point through the real backbone, in an adopter with software-engineering
  installed: the default's pages alone, a language's page beside them, a page a removal
  override drops, and the two ways the point fails whole, a contribution out of step
  and a project file that does not validate; and Python's page, where
  software-engineering-python is installed (#3738);
- uninstall: a language's capability takes its page out of the point, and
  software-engineering's own uninstall leaves no file naming a page;
- the four definitions: each reads the pages through the one answer, and names no page.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner
from jsonschema import Draft202012Validator
from ruamel.yaml import YAML

from project_kit import capabilities as caps
from project_kit.cli import main
from project_kit.manifest import (
    ComponentRegistryEntry,
    read_backbone_manifest,
    write_backbone_manifest,
)
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo

REPO_ROOT = Path(__file__).resolve().parent.parent
SE = REPO_ROOT / ".pkit" / "capabilities" / "software-engineering"
ROLE = "pkit::good-practice"
POINT = "pkit::good-practice:pages"
FILLER = "docs/pkit/fillers/pkit/good-practice/pages.yaml"
GENERAL_PAGE = ".pkit/capabilities/software-engineering/good-practice.md"
GENERAL = {"id": "software-engineering", "page": GENERAL_PAGE}
TOOL_PAGE = ".pkit/capabilities/software-engineering/good-practice/command-line-tool.md"
TOOL = {
    "id": "software-engineering.command-line-tool",
    "page": TOOL_PAGE,
    "kind": "command-line-tool",
}
LIBRARY_PAGE = ".pkit/capabilities/software-engineering/good-practice/library.md"
LIBRARY = {"id": "software-engineering.library", "page": LIBRARY_PAGE, "kind": "library"}
FRONTEND_PAGE = ".pkit/capabilities/software-engineering/good-practice/web-frontend.md"
FRONTEND = {
    "id": "software-engineering.web-frontend",
    "page": FRONTEND_PAGE,
    "kind": "web-frontend",
}
SERVICE_PAGE = ".pkit/capabilities/software-engineering/good-practice/web-service.md"
SERVICE = {
    "id": "software-engineering.web-service",
    "page": SERVICE_PAGE,
    "kind": "web-service",
}
DEFAULT_PAGES = [
    ("software-engineering", "the default", GENERAL_PAGE),
    ("software-engineering.command-line-tool", "the default", TOOL_PAGE),
    ("software-engineering.library", "the default", LIBRARY_PAGE),
    ("software-engineering.web-frontend", "the default", FRONTEND_PAGE),
    ("software-engineering.web-service", "the default", SERVICE_PAGE),
]
LANGUAGE = "language-test"
LANGUAGE_PAGE = f".pkit/capabilities/{LANGUAGE}/good-practice.md"
LANGUAGE_ENTRY = {"id": LANGUAGE, "page": LANGUAGE_PAGE}
PYTHON_PAGE = ".pkit/capabilities/software-engineering-python/good-practice.md"
PYTHON_ENTRY = {"id": "software-engineering-python", "page": PYTHON_PAGE}
#: What a file that names a page would hold: the general page's file, or a kind's folder.
PAGE_PATHS = ("/good-practice.md", "/good-practice/")
AGENTS = ("software-engineer", "code-reviewer", "security-reviewer", "docs-reviewer")
COMMAND = "pkit software-engineering pages"

_yaml = YAML(typ="safe")


def _package() -> dict[str, Any]:
    return _yaml.load((SE / "package.yaml").read_text(encoding="utf-8"))


def _schema() -> Draft202012Validator:
    schema = json.loads(
        (SE / "schemas" / "good-practice-pages.schema.json").read_text(encoding="utf-8")
    )
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


# --- the pieces -------------------------------------------------------------------------


def test_software_engineering_provides_the_role_and_defines_the_point_of_pages() -> None:
    connections = _package()["connections"]
    assert ROLE in connections["roles"]
    point = connections["extension-points"]["accepts"][POINT]
    assert {k: point[k] for k in ("schema_version", "schema", "combination", "inert")} == {
        "schema_version": 1,
        "schema": "good-practice-pages.schema.json",
        "combination": "additive",
        "inert": "fail",
    }
    assert point["default"] == {
        "participation": "always",
        "value": [GENERAL, TOOL, LIBRARY, FRONTEND, SERVICE],
    }
    for entry in point["default"]["value"]:
        assert (REPO_ROOT / entry["page"]).is_file()


@pytest.mark.parametrize(
    "entry",
    [
        GENERAL,
        TOOL,
        LIBRARY,
        FRONTEND,
        SERVICE,
        LANGUAGE_ENTRY,
        {**LANGUAGE_ENTRY, "covers": ["**/*.lang", "tools/*"]},
        {**LANGUAGE_ENTRY, "id": f"{LANGUAGE}.library", "kind": "library", "covers": ["**/*.lang"]},
        {**LANGUAGE_ENTRY, "kind": "a-kind-no-list-names-yet"},
    ],
)
def test_the_schema_admits_a_page_for_a_kind_for_a_language_for_both_and_for_neither(
    entry: dict[str, Any],
) -> None:
    """A kind is checked for its form alone, so an entry naming one a later release adds
    still validates (ADR-116 point 2)."""
    assert list(_schema().iter_errors([entry])) == []


@pytest.mark.parametrize(
    "entry",
    [
        {"id": LANGUAGE},
        {"page": LANGUAGE_PAGE},
        {**LANGUAGE_ENTRY, "reason": "an extra key"},
        {**LANGUAGE_ENTRY, "id": "Language"},
        {**LANGUAGE_ENTRY, "page": "/etc/good-practice.md"},
        {**LANGUAGE_ENTRY, "page": "../good-practice.md"},
        {**LANGUAGE_ENTRY, "page": "docs/**/good-practice.md"},
        {**LANGUAGE_ENTRY, "page": "docs/good-practice.md#names"},
        {**LANGUAGE_ENTRY, "page": "docs/good-practice.txt"},
        {**LANGUAGE_ENTRY, "id": f"{LANGUAGE}.library.async"},
        {**LANGUAGE_ENTRY, "id": f"{LANGUAGE}."},
        {**LANGUAGE_ENTRY, "kind": "Command line tool"},
        {**LANGUAGE_ENTRY, "covers": []},
        {**LANGUAGE_ENTRY, "covers": "**/*.lang"},
        {**LANGUAGE_ENTRY, "covers": ["/etc/**"]},
    ],
)
def test_the_schema_refuses_an_entry_out_of_its_form(entry: dict[str, Any]) -> None:
    assert list(_schema().iter_errors([entry]))


# --- the point through the real backbone -------------------------------------------------


@pytest.fixture
def adopter(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    return make_adopter_repo(capabilities=("project-management", "software-engineering"))


def _contribute_page(repo: AdopterRepo, *, version: int = 1) -> None:
    """A capability for a language, registered in the repository as it stands,
    contributing its page to the point at `version`."""
    cap = repo.pkit / "capabilities" / LANGUAGE
    cap.mkdir(parents=True, exist_ok=True)
    (cap / "good-practice.md").write_text("# Good practice in the language\n", encoding="utf-8")
    package = {
        "schema_version": 2,
        "component": {"kind": "capability", "name": LANGUAGE, "version": "0.1.0"},
        "description": "A language's capability, for the test.",
        "requires_backbone": ">=0.0.0",
        "connections": {
            "extensions": {
                "contributes": [
                    {"point": POINT, "schema_version": version, "value": [LANGUAGE_ENTRY]}
                ]
            }
        },
    }
    with (cap / "package.yaml").open("w", encoding="utf-8") as handle:
        YAML().dump(package, handle)
    backbone = read_backbone_manifest(repo.root)
    assert backbone is not None
    backbone.components.append(
        ComponentRegistryEntry(
            kind="capability",
            name=LANGUAGE,
            manifest=f".pkit/capabilities/{LANGUAGE}/project/manifest.yaml",
            origin="incubated-in-repo",
        )
    )
    write_backbone_manifest(repo.root, backbone)


def _project_file(dropped: str, reason: str, *, value: str = "[]") -> dict[str, str]:
    """The project's file for the point, dropping the page `dropped` with `reason`."""
    return {
        FILLER: (
            f"schema_version: 1\nvalue: {value}\nremove:\n  - {{id: {dropped}, reason: {reason}}}\n"
        )
    }


def _resolve() -> tuple[int, dict[str, Any]]:
    """The point as the backbone resolves it."""
    result = CliRunner().invoke(main, ["connections", "resolve", POINT, "--json"])
    return result.exit_code, json.loads(result.output)


def _pages(document: dict[str, Any]) -> list[tuple[str, str, str]]:
    return [(e["id"], e["origin"], e["value"]["page"]) for e in document["entries"]]


def test_the_point_lists_the_default_s_pages_with_nothing_written(adopter: AdopterRepo) -> None:
    code, document = _resolve()
    assert code == 0, document
    assert (document["outcome"], document["provider"]) == ("resolved", "software-engineering")
    assert _pages(document) == DEFAULT_PAGES
    for _, _, page in DEFAULT_PAGES:
        assert (adopter.root / page).is_file()


def test_a_language_s_page_is_listed_beside_the_default_s_pages(adopter: AdopterRepo) -> None:
    _contribute_page(adopter)
    code, document = _resolve()
    assert code == 0, document
    assert _pages(document) == [
        (LANGUAGE, LANGUAGE, LANGUAGE_PAGE),
        *DEFAULT_PAGES,
    ]


@pytest.mark.parametrize("dropped", ["software-engineering", LANGUAGE])
def test_a_removal_override_with_its_reason_drops_the_page(
    adopter: AdopterRepo, dropped: str
) -> None:
    """A removal names the page's id alone, so no file of the project names its path,
    and the point's answer, the agents' one source of pages, lists it no more
    (ADR-113 point 4)."""
    _contribute_page(adopter)
    reason = "Our own conventions say what this page says."
    adopter.write(_project_file(dropped, reason))
    code, document = _resolve()
    assert code == 0, document
    assert document["outcome"] == "resolved"
    assert dropped not in [page_id for page_id, _, _ in _pages(document)]
    assert len(document["entries"]) == len(DEFAULT_PAGES)
    ((removal),) = document["removals"]
    assert (removal["id"], removal["reason"]) == (dropped, reason)


def test_a_removal_that_matches_no_page_stays_and_drops_the_page_once_it_comes(
    adopter: AdopterRepo,
) -> None:
    """A removal for a capability not installed is the project's, and keeps the page
    out once the capability is installed (ADR-113 point 4)."""
    adopter.write(_project_file(LANGUAGE, "We write no code in it."))
    code, document = _resolve()
    assert code == 0, document
    assert _pages(document) == DEFAULT_PAGES
    _contribute_page(adopter)
    code, document = _resolve()
    assert code == 0, document
    assert _pages(document) == DEFAULT_PAGES


def test_a_contribution_out_of_step_leaves_the_whole_point_unresolved(
    adopter: AdopterRepo,
) -> None:
    """Under `fail`, no page reaches an agent while one filler cannot answer, the
    general page included (ADR-113 point 1)."""
    _contribute_page(adopter, version=2)
    code, document = _resolve()
    assert code == 1
    assert (document["resolved"], document["outcome"], document["value"]) == (
        False,
        "inert-fail",
        None,
    )


def test_a_project_file_that_does_not_validate_leaves_the_whole_point_unresolved(
    adopter: AdopterRepo,
) -> None:
    """Its removals would otherwise be lost, and the dropped page read again."""
    adopter.write(_project_file("software-engineering", "Ours instead."))
    code, document = _resolve()
    assert (code, document["outcome"]) == (0, "resolved")
    assert _pages(document) == DEFAULT_PAGES[1:]
    adopter.write(_project_file("software-engineering", "Ours instead.", value="[{id: ours}]"))
    code, document = _resolve()
    assert code == 1
    assert (document["defined"], document["resolved"], document["value"]) == (True, False, None)


def test_python_s_page_is_listed_wherever_its_capability_is_installed(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    """software-engineering-python adds its page under its own name, with neither a kind
    nor the files it covers, so the installed schema reads it and the point resolves
    (#3738; software-engineering DEC-007 point 5)."""
    repo = make_adopter_repo(
        capabilities=("project-management", "software-engineering", "software-engineering-python")
    )
    code, document = _resolve()
    assert code == 0, document
    assert document["outcome"] == "resolved"
    assert [(e["origin"], e["value"]) for e in document["entries"]] == [
        ("software-engineering-python", PYTHON_ENTRY),
        ("the default", GENERAL),
        ("the default", TOOL),
        ("the default", LIBRARY),
        ("the default", FRONTEND),
        ("the default", SERVICE),
    ]
    assert (repo.root / PYTHON_PAGE).is_file()


# --- uninstall ---------------------------------------------------------------------------


def test_uninstalling_a_language_s_capability_takes_its_page_out(adopter: AdopterRepo) -> None:
    _contribute_page(adopter)
    result = CliRunner().invoke(main, ["capabilities", "uninstall", LANGUAGE])
    assert result.exit_code == 0, result.output
    code, document = _resolve()
    assert code == 0, document
    assert _pages(document) == DEFAULT_PAGES


def test_uninstalling_software_engineering_leaves_no_file_naming_a_page(
    adopter: AdopterRepo,
) -> None:
    """The project's file for the point stays, naming only the ids it drops (ADR-113
    point 5)."""
    adopter.write(_project_file("software-engineering", "Ours instead."))
    code, document = _resolve()
    assert (code, [r["id"] for r in document["removals"]]) == (0, ["software-engineering"])
    result = CliRunner().invoke(main, ["capabilities", "uninstall", "software-engineering"])
    assert result.exit_code == 0, result.output
    assert not caps.is_installed(adopter.root, "software-engineering")
    code, document = _resolve()
    assert (code, document["outcome"]) == (1, "undefined")
    naming = [
        path.relative_to(adopter.root).as_posix()
        for path in adopter.root.rglob("*")
        if ".git" not in path.relative_to(adopter.root).parts
        and path.is_file()
        and any(page in path.read_text(encoding="utf-8", errors="replace") for page in PAGE_PATHS)
    ]
    assert naming == []
    assert (adopter.root / FILLER).is_file()


# --- the four definitions ----------------------------------------------------------------


@pytest.mark.parametrize("agent", AGENTS)
@pytest.mark.parametrize(
    "definition",
    [SE / "agents", REPO_ROOT / ".claude" / "agents"],
    ids=["canonical", "deployed"],
)
def test_each_agent_reads_the_pages_through_the_one_answer_alone(
    agent: str, definition: Path
) -> None:
    """Each definition names the query, for its own conventions, and names neither a page nor
    the reading of the point it replaces, so the answer is the only way a page's text reaches
    the agent: a page the project drops reaches none of the four (ADR-113 point 4, ADR-116
    point 6)."""
    text = (definition / f"{agent}.md").read_text(encoding="utf-8")
    assert f"{COMMAND} --agent {agent} " in text
    assert "connections resolve" not in text
    assert not any(page in text for page in PAGE_PATHS)


def _reading_of_the_pages(agent: str) -> str:
    """A reviewer's section on the pages, up to the lines that are its own."""
    text = (SE / "agents" / f"{agent}.md").read_text(encoding="utf-8")
    start = text.index("## The pages of good practice")
    own = text[start : text.index("**Which lines are yours.**", start)]
    return own.replace(f"--agent {agent} ", "--agent <its own name> ")


def test_the_three_reviewers_read_the_pages_alike() -> None:
    """One reading for the panel, so no reviewer judges by pages another did not read,
    nor approves where another withholds (ADR-113 point 2)."""
    code, security, docs = (_reading_of_the_pages(agent) for agent in AGENTS[1:])
    assert code == security == docs
