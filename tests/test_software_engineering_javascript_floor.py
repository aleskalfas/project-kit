"""The floor's check over JavaScript, TypeScript and styles, end to end (#4314;
software-engineering-javascript DEC-001; software-engineering DEC-005 points 6 to 10).

The check runs as a process over an adopter with the capability installed, its bundle's
command run by the backbone's means, with the Biome and the TypeScript the lock in
`tests/javascript_tools` pins, installed in the adopter's own `node_modules`: a small
TypeScript app a change brings to the floor, what the base already has, what a change moves
and what it makes worse, a frontend in a subfolder, a missing tool, settings that do not
extend the bundle's, a loosening, and an exception.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from project_kit import default_branch as db
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.software_engineering_floor_support import run_check
from tests.software_engineering_javascript_support import (
    CAPABILITY,
    CHECKER_FLOOR,
    FLOOR,
    checker_configuration,
    configuration,
    install,
    need_biome,
    need_typescript,
    only,
)

CAPABILITIES = ("project-management", "software-engineering", CAPABILITY)
PROCESS = (
    "the floor's check runs its bundles through `pkit connections run`, which starts the "
    "bundle's command with the input on its standard input, which the in-process start "
    "does not model"
)
pytestmark = [pytest.mark.process(PROCESS), pytest.mark.usefixtures("pkit_on_path")]

FLOOR_FILE = ".pkit/capabilities/software-engineering/project/floor.yaml"

LONG = "export function draw(go: (n: number) => void) {\n" + "\tgo(1);\n" * 60 + "}\n"


@pytest.fixture(autouse=True)
def no_check_base_or_head(monkeypatch: pytest.MonkeyPatch) -> None:
    """A base or head a pipeline names must not decide what these repositories answer."""
    monkeypatch.delenv(db.CHECK_BASE_ENV, raising=False)
    monkeypatch.delenv(db.CHECK_HEAD_ENV, raising=False)


@pytest.fixture
def adopter(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    need_biome()
    need_typescript()
    return make_adopter_repo(capabilities=CAPABILITIES)


def _base(repo: AdopterRepo, files: dict[str, str], *, folder: str = "") -> None:
    """`files` committed as the base, Biome and TypeScript installed in `folder`, and the
    settings of both there extending the bundle's, where `files` gives none."""
    depth = "../" * len(Path(folder).parts)
    settings = {
        f"{folder}/biome.json".lstrip("/"): configuration(depth + FLOOR),
        f"{folder}/tsconfig.json".lstrip("/"): checker_configuration(depth),
    }
    repo.write({".gitignore": "node_modules\n", **settings, **files})
    repo.commit("base", files=None)
    _install(repo, folder)


def _install(repo: AdopterRepo, folder: str = "") -> None:
    install(repo.root, folder)


def _judged(document: dict[str, Any], *standings: str) -> list[tuple[Any, ...]]:
    """The check's findings of `standings`, each by its rule, its file and its line."""
    return [
        (f["rule"], f["file"], f["line"])
        for f in document["findings"]
        if f["standing"] in standings
    ]


def test_a_small_typescript_app_comes_under_the_floor(adopter: AdopterRepo) -> None:
    """The road a project takes: the check names what is missing, the change adds it, and
    then the check holds what the change writes."""
    app = {
        "src/runs.ts": (
            "export interface Run {\n\tname: string;\n\tfailed: boolean;\n}\n\n"
            "export const failed = (runs: Run[]) => runs.filter((run) => run.failed);\n"
        ),
        "src/view.tsx": (
            'import { failed, type Run } from "./runs";\n\n'
            "export const Runs = ({ runs }: { runs: Run[] }) => (\n"
            "\t<ul>\n\t\t{failed(runs).map((run) => (\n"
            "\t\t\t<li key={run.name}>{run.name}</li>\n\t\t))}\n\t</ul>\n);\n"
        ),
        "src/app.css": '@import "./tokens.css";\n\n.failed {\n\tcolor: var(--failed);\n}\n',
        "src/tokens.css": ":root {\n\t--failed: crimson;\n}\n",
        "package.json": json.dumps({CAPABILITY: {"colours": ["src/tokens.css"]}}, indent=2) + "\n",
    }
    adopter.write({".gitignore": "node_modules\n"})
    adopter.commit("base", files=None)
    adopter.write(app)

    code, document, stderr = run_check(adopter)
    assert code == 1, stderr
    missing = only([f for f in document["findings"] if f["rule"] == "missing-tool"])
    assert "npm install --save-dev" in missing["message"]

    _install(adopter)
    code, document, _ = run_check(adopter)
    assert code == 1
    new = {f["rule"] for f in document["findings"] if f["standing"] == "new"}
    assert new == {"settings", "no-program"}
    line = only(document["lines"])
    assert FLOOR in line["text"]

    adopter.write({"biome.json": f"{{\n\t{line['text']}\n}}\n"})
    code, document, _ = run_check(adopter)
    assert code == 1
    assert sorted(_judged(document, "new")) == [
        ("no-program", "src/runs.ts", None),
        ("no-program", "src/view.tsx", None),
    ]
    unread = [f for f in document["findings"] if f["rule"] == "no-program"]
    assert CHECKER_FLOOR in unread[0]["message"]

    jsx = (
        "declare namespace JSX {\n"
        "\tinterface IntrinsicElements {\n\t\t[name: string]: unknown;\n\t}\n}\n"
    )
    adopter.write(
        {
            "tsconfig.json": checker_configuration(compilerOptions={"jsx": "preserve"}),
            "src/jsx.d.ts": jsx,
        }
    )
    code, document, _ = run_check(adopter)
    assert (code, _judged(document, "new")) == (0, []), document

    adopter.write(
        {
            "src/runs.ts": app["src/runs.ts"]
            + "\nexport const show = (cell: HTMLElement, run: Run) => {\n"
            + "\tcell.innerHTML = run.name;\n};\n",
            "src/app.css": app["src/app.css"].replace("var(--failed)", "crimson"),
        }
    )
    code, document, _ = run_check(adopter)
    assert code == 1
    assert sorted(_judged(document, "new")) == [
        ("plugin/page-writes", "src/runs.ts", 9),
        ("plugin/style-colours", "src/app.css", 4),
    ]


def test_what_the_base_has_fails_nothing_and_made_worse_it_fails(adopter: AdopterRepo) -> None:
    show = "export const show = (cell: HTMLElement) => {\n\tcell.innerHTML = cell.id;\n};\n"
    _base(adopter, {"src/a.ts": LONG + show, "src/b.ts": "export const b = 1;\n"})

    adopter.write({"src/a.ts": LONG + show + "export const more = 1;\n"})
    code, document, _ = run_check(adopter)
    assert (code, _judged(document, "new")) == (0, [])
    assert _judged(document, "held") == [
        ("plugin/page-writes", "src/a.ts", 64),
        ("function-statements", "src/a.ts", 1),
    ]

    # Moved whole into another file, the function and the finding are still the base's.
    adopter.write({"src/a.ts": "export const more = 1;\n", "src/b.ts": LONG + show})
    code, document, _ = run_check(adopter)
    assert (code, _judged(document, "new")) == (0, []), document

    worse = LONG.replace("\tgo(1);\n", "\tgo(1);\n\tgo(2);\n", 1)
    twice = show.replace("\n};", "\n\tcell.outerHTML = cell.id;\n};")
    adopter.write({"src/a.ts": worse + twice, "src/b.ts": "export const b = 1;\n"})
    code, document, _ = run_check(adopter)
    assert code == 1
    assert _judged(document, "new") == [
        ("plugin/page-writes", "src/a.ts", 66),
        ("function-statements", "src/a.ts", 1),
    ]


def test_a_frontend_in_a_subfolder_is_checked_by_its_own_settings(adopter: AdopterRepo) -> None:
    own = {CAPABILITY: {"file-lines": 4}}
    lines = "export const a = 1;\n"
    _base(
        adopter,
        {"frontend/package.json": json.dumps(own) + "\n", "frontend/src/a.ts": lines},
        folder="frontend",
    )
    adopter.write({"frontend/src/a.ts": "export const a = 1;\n" + "a.toFixed();\n" * 4})
    code, document, _ = run_check(adopter)
    assert code == 1
    assert _judged(document, "new") == [("file-lines", "frontend/src/a.ts", 1)]
    head = adopter.commit("head", {"frontend/src/a.ts": "export const a = 2;\n"})
    code, document, _ = run_check(adopter, "--base", "HEAD~1", "--head", head)
    assert (code, _judged(document, "new")) == (0, []), document


def test_packages_not_installed_fail_the_check(adopter: AdopterRepo) -> None:
    packages = '"node_modules/@biomejs/biome": {}, "node_modules/typescript": {}'
    lock = f'{{\n\t"packages": {{ {packages} }}\n}}\n'
    _base(adopter, {"package-lock.json": lock, "src/a.ts": "export const a = 1;\n"})
    shutil.rmtree(adopter.root / "node_modules")
    adopter.write({"src/a.ts": "export const a = 2;\n"})
    code, document, _ = run_check(adopter)
    assert code == 1
    new = [f for f in document["findings"] if f["standing"] == "new"]
    assert sorted((f["rule"], f["tool"]) for f in new) == [
        ("missing-tool", "biome"),
        ("missing-tool", "tsc"),
    ]
    assert all("npm ci --ignore-scripts" in f["message"] for f in new)


def test_a_loosening_needs_its_reason(adopter: AdopterRepo) -> None:
    source = "export const a = 1;\n"
    _base(adopter, {"src/a.ts": source})
    off = {"rules": {"suspicious": {"noDoubleEquals": "off"}}}
    adopter.write(
        {
            "biome.json": configuration(FLOOR, linter=off),
            "package.json": json.dumps({CAPABILITY: {"file-lines": 400}}) + "\n",
        }
    )
    code, document, _ = run_check(adopter)
    assert code == 1
    new = [(f["tool"], f["rule"]) for f in document["findings"] if f["standing"] == "new"]
    assert new == [("biome", "no-reason"), ("js-adapter", "no-reason")]
    reasons = [
        ("biome", "suspicious/noDoubleEquals"),
        ("js-adapter", "file-lines"),
    ]
    text = "schema_version: 1\nloosenings:\n" + "".join(
        f"  - bundle: javascript\n    tool: {tool}\n    setting: {setting}\n    reason: on trial\n"
        for tool, setting in reasons
    )
    adopter.write({FLOOR_FILE: text})
    code, document, _ = run_check(adopter)
    assert code == 0, document


def test_an_exception_without_a_reason_fails_and_one_with_a_reason_is_shown(
    adopter: AdopterRepo,
) -> None:
    _base(adopter, {"src/a.ts": "export const a = 1;\n"})
    held = (
        "export const show = (cell: HTMLElement) => {\n\t// {}\n\tcell.innerHTML = cell.id;\n};\n"
    )
    form = "biome-ignore lint/plugin/page-writes"
    adopter.write({"src/a.ts": held.replace("{}", form)})
    code, document, _ = run_check(adopter)
    assert code == 1
    assert ("reason-missing", "src/a.ts", 2) in _judged(document, "new")
    adopter.write({"src/a.ts": held.replace("{}", f"{form}: our own markup")})
    code, document, _ = run_check(adopter)
    assert code == 0, document
    shown = only([f for f in document["findings"] if f["rule"] == "exception"])
    assert "our own markup" in shown["message"]
