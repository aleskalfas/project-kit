"""TypeScript's checker in software-engineering-javascript's bundle (#4316;
software-engineering-javascript DEC-001 points 2, 4 and 5; software-engineering DEC-005
points 2 and 7, DEC-023 point 2).

The bundle's command is run in this process on a folder of the test's own, and the floor's
check as a process over an adopter, with the TypeScript and the Biome the lock in
`tests/javascript_tools` pins: strict types in TypeScript and in JavaScript, what fails
beside them, a script in no program, a run that writes nothing, browser and Node programs
with settings of their own, the settings in force, programs the check cannot answer for, a
type a change breaks in a file it left alone, npm workspaces, a frontend in a subfolder, and a
package of the project's own that a change moves, staged or not.
"""

from __future__ import annotations

import json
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
    JS,
    TSC,
    Tree,
    checker_configuration,
    configuration,
    install,
    need_biome,
    need_typescript,
    only,
)

#: The bundle's settings for the checker, as a folder of the test's own extends them.
CHECKER_SETTINGS = str(JS / "settings" / "tsconfig-floor.json")

CAPABILITIES = ("project-management", "software-engineering", CAPABILITY)
PROCESS = (
    "the floor's check runs its bundles through `pkit connections run`, which starts the "
    "bundle's command with the input on its standard input, which the in-process start "
    "does not model"
)
FLOOR_FILE = ".pkit/capabilities/software-engineering/project/floor.yaml"

#: A run's type, and a chart that reads its score.
DATA = "export interface Run {\n\tname: string;\n\tscore: number;\n}\n"
CHART = (
    'import type { Run } from "./data.ts";\n\n'
    "export const bar = (run: Run): number => run.score * 2;\n"
)


@pytest.fixture
def tree(tmp_path: Path) -> Tree:
    need_biome()
    need_typescript()
    return Tree(tmp_path)


def _program(**more: Any) -> str:
    """A `tsconfig.json` of a folder of the test's own that extends the bundle's settings."""
    return json.dumps({"extends": CHECKER_SETTINGS, **more}, indent=2) + "\n"


def _checked(tree: Tree, files: dict[str, str]) -> list[tuple[str, str, int | None]]:
    """What the checker finds, `files` written first and given to check: each finding's rule,
    file and line."""
    tree.write(files)
    return sorted(
        (f["rule"], f["file"], f["line"])
        for f in tree.answer(*files)["findings"]
        if f["tool"] == TSC
    )


# --- in the bundle's command ---------------------------------------------------------------


def test_typescript_and_javascript_are_held_to_strict_types(tree: Tree) -> None:
    """A parameter JavaScript leaves untyped is no finding; a wrong type in it is."""
    found = _checked(
        tree,
        {
            "tsconfig.json": _program(),
            "src/a.ts": "export const keep = (value) => value;\n",
            "src/b.js": (
                "/** @param {number} n */\n"
                "export const twice = (n) => n * 2;\n"
                "export const loose = (value) => value;\n"
                'twice("2");\n'
            ),
        },
    )
    assert found == [("TS2345", "src/b.js", 4), ("TS7006", "src/a.ts", 1)]


@pytest.mark.parametrize(
    ("text", "rule"),
    [
        ("export const keep = (value: any) => value;\n", "suspicious/noExplicitAny"),
        ("export enum Colour {\n\tRed,\n}\n", "TS1294"),
        ("// @ts-ignore\nexport const n: number = 1;\n", "suspicious/noTsIgnore"),
    ],
    ids=["an any written", "an enum", "@ts-ignore"],
)
def test_what_does_not_vanish_with_the_types_or_hides_them_fails(
    tree: Tree, text: str, rule: str
) -> None:
    tree.write({"tsconfig.json": _program(), "src/a.ts": text})
    rules = {f["rule"] for f in tree.answer("src/a.ts")["findings"]}
    assert rule in rules


def test_a_script_in_no_program_fails(tree: Tree) -> None:
    found = _checked(
        tree,
        {
            "tsconfig.json": _program(include=["src"]),
            "src/a.ts": "export const a = 1;\n",
            "scripts/build.js": "export const b = 1;\n",
        },
    )
    assert found == [("no-program", "scripts/build.js", None)]


def test_with_no_program_every_script_fails_and_names_the_line(tree: Tree) -> None:
    tree.write({"src/a.ts": "export const a = 1;\n", "src/a.css": ".a {\n\tmargin: 0;\n}\n"})
    findings = [f for f in tree.answer("src/a.ts", "src/a.css")["findings"] if f["tool"] == TSC]
    unread = only(findings)
    assert (unread["rule"], unread["file"]) == ("no-program", "src/a.ts")
    assert "settings/tsconfig-floor.json" in unread["message"]


def test_the_checker_writes_no_output_and_no_record_of_a_run(tree: Tree) -> None:
    """A program that builds incrementally, into a folder of its own, keeps nothing."""
    options = {"composite": True, "incremental": True, "outDir": "built"}
    tree.write({"tsconfig.json": _program(compilerOptions=options)})
    found = _checked(tree, {"src/a.ts": "export const a: number = 1;\n"})
    held = sorted(
        p.relative_to(tree.root).as_posix()
        for p in tree.root.rglob("*")
        if "node_modules" not in p.parts
    )
    assert found == []
    assert held == ["biome.json", "src", "src/a.ts", "tsconfig.json"]


def test_browser_and_node_programs_keep_their_own_settings(tree: Tree) -> None:
    """The frontend knows the page and not Node; the scripts know Node and not the page."""
    tree.write(
        {
            "tsconfig.json": _program(
                include=["scripts"], compilerOptions={"lib": ["ES2024"], "types": ["node"]}
            ),
            "frontend/tsconfig.json": _program(compilerOptions={"lib": ["ES2024", "DOM"]}),
        }
    )
    files = {
        "scripts/build.ts": (
            'import { readFileSync } from "node:fs";\n\n'
            'export const text = readFileSync("a", "utf8");\n'
            'document.title = "built";\n'
        ),
        "frontend/src/page.ts": (
            'document.title = "runs";\nexport const text = readFileSync("a", "utf8");\n'
        ),
    }
    found = _checked(tree, files)
    assert found == [("TS2304", "frontend/src/page.ts", 2), ("TS2584", "scripts/build.ts", 4)]
    settings = {
        s["configuration"]: s["files"] for s in tree.answer(*files)["settings"] if s["tool"] == TSC
    }
    assert settings == {
        "frontend/tsconfig.json": ["frontend/src/page.ts"],
        "tsconfig.json": ["scripts/build.ts"],
    }


def test_a_program_that_references_others_gives_no_answer(tree: Tree) -> None:
    """The check does not check types across references yet, so it says so, whatever the
    program holds, and never answers as if its types were checked."""
    composite = {"composite": True, "allowImportingTsExtensions": True}
    tree.write(
        {
            "data/tsconfig.json": _program(compilerOptions=composite),
            "data/index.ts": DATA,
            "chart/tsconfig.json": _program(
                compilerOptions=composite, references=[{"path": "../data"}]
            ),
            "chart/chart.ts": CHART.replace("./data.ts", "../data/index.ts"),
        }
    )
    code, document, stderr = tree.ask("chart/chart.ts")
    assert (code, document) == (1, {})
    assert "chart/tsconfig.json" in stderr
    assert "types across references" in stderr


def test_a_program_that_only_gathers_others_is_checked_as_it_is(tree: Tree) -> None:
    """A program that reads no file of its own checks nothing across its references; the
    programs it gathers are each checked alone."""
    tree.write(
        {
            "tsconfig.json": json.dumps({"files": [], "references": [{"path": "./data"}]}),
            "data/tsconfig.json": _program(compilerOptions={"composite": True}),
        }
    )
    found = _checked(tree, {"data/index.ts": 'export const n: number = "1";\n'})
    assert found == [("TS2322", "data/index.ts", 1)]


@pytest.mark.parametrize(
    "options",
    [{"declarationMap": True}, {"emitDeclarationOnly": True, "declarationDir": "types"}],
    ids=["declarationMap", "emitDeclarationOnly"],
)
def test_a_composite_program_keeps_the_options_its_declarations_allow(
    tree: Tree, options: dict[str, Any]
) -> None:
    """With `--composite` off, declarations stay on, so what needs them stays valid and the
    types are checked."""
    tree.write({"tsconfig.json": _program(compilerOptions={"composite": True, **options})})
    found = _checked(tree, {"src/a.ts": 'export const n: number = "1";\n'})
    assert found == [("TS2322", "src/a.ts", 1)]


def test_an_error_in_a_programs_configuration_gives_no_answer(tree: Tree) -> None:
    """An option error stops TypeScript's type check, and would hide every type error."""
    tree.write(
        {
            "tsconfig.json": _program(compilerOptions={"declarationMap": True}),
            "src/a.ts": 'export const n: number = "1";\n',
        }
    )
    code, document, stderr = tree.ask("src/a.ts")
    assert (code, document) == (1, {})
    assert "TS5069" in stderr


#: A program whose configuration names a file the tree lacks, and the code TypeScript gives.
LACKING = {
    "one of its files": (_program(files=["src/a.ts", "src/b.ts"]), "TS6053"),
    "a configuration it extends": (
        json.dumps({"extends": [CHECKER_SETTINGS, "./configs/shared.json"]}) + "\n",
        "TS5083",
    ),
}


@pytest.mark.parametrize("case", sorted(LACKING))
def test_a_file_the_configuration_names_and_the_tree_lacks(tree: Tree, case: str) -> None:
    """At the head it gives no answer; at the base, where the change adds the file, the
    program holds nothing, not even the type error the copy shows."""
    program, code = LACKING[case]
    tree.write({"tsconfig.json": program, "src/a.ts": 'export const n: number = "1";\n'})
    exit_code, document, stderr = tree.ask("src/a.ts")
    assert (exit_code, document) == (1, {})
    assert code in stderr
    exit_code, document, stderr = tree.ask("src/a.ts", side="base")
    assert exit_code == 0, stderr
    assert [f for f in document["findings"] if f["tool"] == TSC] == []


def test_the_settings_in_force_are_read_beside_the_bundles(tree: Tree) -> None:
    files = {"src/a.ts": "export const a = 1;\n", "scripts/b.ts": "export const b = 1;\n"}
    tree.write(
        {
            "tsconfig.json": json.dumps({"include": ["scripts"]}),
            "src/tsconfig.json": _program(compilerOptions={"noImplicitAny": False}),
            **files,
        }
    )
    answer = tree.answer(*files)
    own = set(only([s for s in answer["bundle_settings"] if s["tool"] == TSC])["rules"])
    short = {
        s["configuration"]: (s["extends"], own - set(s["rules"]))
        for s in answer["settings"]
        if s["tool"] == TSC
    }
    assert short == {
        "src/tsconfig.json": (True, {"noImplicitAny"}),
        "tsconfig.json": (False, {"allowJs", "checkJs", "erasableSyntaxOnly"}),
    }


def test_typescript_not_installed_is_a_missing_tool(tmp_path: Path) -> None:
    need_biome()
    tree = Tree.__new__(Tree)
    tree.root = tmp_path
    tree.write({"biome.json": configuration(), "tsconfig.json": _program()})
    tree.install()
    (tmp_path / "node_modules").unlink()
    (tmp_path / "node_modules" / "@biomejs").mkdir(parents=True)
    biome = Path(__file__).resolve().parent / "javascript_tools" / "node_modules" / "@biomejs"
    for package in biome.iterdir():
        (tmp_path / "node_modules" / "@biomejs" / package.name).symlink_to(package)
    tree.write({"src/a.ts": "export const a = 1;\n"})
    answer = tree.answer("src/a.ts")
    missing = only([m for m in answer["missing"] if m["tool"] == TSC])
    assert "typescript@7.1.2" in missing["install"]
    assert [f for f in answer["findings"] if f["tool"] == TSC] == []


# --- through the floor's check ---------------------------------------------------------------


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


def _judged(document: dict[str, Any], *standings: str) -> list[tuple[Any, ...]]:
    """The checker's findings of `standings`, each by its rule, its file and its line, and
    any other finding that fails the check."""
    return sorted(
        (f["rule"], f["file"], f["line"])
        for f in document["findings"]
        if f["standing"] in standings and (f["tool"] == TSC or f["standing"] == "new")
    )


def _settings(folder: str) -> dict[str, str]:
    """Biome's and the checker's settings in `folder`, each extending the bundle's."""
    depth = "../" * len(Path(folder).parts)
    return {
        f"{folder}/biome.json".lstrip("/"): configuration(depth + FLOOR),
        f"{folder}/tsconfig.json".lstrip("/"): checker_configuration(
            depth, compilerOptions={"allowImportingTsExtensions": True}
        ),
    }


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
@pytest.mark.parametrize("folder", ["", "frontend"], ids=["at the root", "in a subfolder"])
def test_a_type_broken_in_an_untouched_file_fails_and_one_the_base_has_fails_nothing(
    adopter: AdopterRepo, folder: str
) -> None:
    """A change renames the score of a run; the chart that reads it is left as it was."""
    at = f"{folder}/src/".lstrip("/")
    adopter.write(
        {
            ".gitignore": "node_modules\n",
            **_settings(folder),
            f"{at}data.ts": DATA,
            f"{at}chart.ts": CHART,
            f"{at}old.ts": 'export const old: number = "1";\n',
        }
    )
    base = adopter.commit("base", files=None)
    install(adopter.root, folder)
    renamed = {f"{at}data.ts": DATA.replace("score", "result")}

    adopter.write(renamed)
    code, document, _ = run_check(adopter)
    assert code == 1
    assert _judged(document, "new") == [("TS2339", f"{at}chart.ts", 3)]
    assert _judged(document, "held") == [("TS2322", f"{at}old.ts", 1)]

    adopter.write({f"{at}data.ts": DATA})
    head = adopter.commit("head", renamed)
    code, document, _ = run_check(adopter, "--base", base, "--head", head)
    assert (code, _judged(document, "new")) == (1, [("TS2339", f"{at}chart.ts", 3)])


#: Programs the check cannot answer for, at the base and at the head alike: one that
#: references another, and one whose configuration holds an option error.
UNANSWERED = {
    "a reference": (
        {
            "data/tsconfig.json": checker_configuration(
                "../", compilerOptions={"composite": True, "allowImportingTsExtensions": True}
            ),
            "chart/tsconfig.json": checker_configuration(
                "../",
                compilerOptions={"composite": True, "allowImportingTsExtensions": True},
                references=[{"path": "../data"}],
            ),
        },
        "types across references",
    ),
    "an option error": (
        {
            "data/tsconfig.json": checker_configuration(
                "../", compilerOptions={"allowImportingTsExtensions": True}
            ),
            "chart/tsconfig.json": checker_configuration(
                "../",
                include=[".", "../data"],
                compilerOptions={"allowImportingTsExtensions": True, "declarationMap": True},
            ),
        },
        "TS5069",
    ),
}


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
@pytest.mark.parametrize("case", sorted(UNANSWERED))
def test_a_program_the_check_cannot_answer_for_fails_and_holds_nothing(
    adopter: AdopterRepo, case: str
) -> None:
    """The base has the same program, so a finding on it would be held; the check fails
    instead, and the caller the rename broke is not passed in silence."""
    programs, said = UNANSWERED[case]
    adopter.write(
        {
            ".gitignore": "node_modules\n",
            "biome.json": configuration(FLOOR),
            **programs,
            "data/index.ts": DATA,
            "chart/chart.ts": CHART.replace("./data.ts", "../data/index.ts"),
        }
    )
    adopter.commit("base", files=None)
    install(adopter.root)
    adopter.write({"data/index.ts": DATA.replace("score", "result")})
    code, document, _ = run_check(adopter)
    assert code == 1, document
    unanswered = [f for f in document["findings"] if f["rule"] == "no-answer"]
    assert unanswered, document
    assert all(said in f["message"] for f in unanswered)
    assert _judged(document, "held") == []


#: Changes whose head's configurations name a file the base lacks: each adds it, and
#: `broken` the file of it that breaks the chart's type.
ADDED = {
    "a file added to a program's files": {
        "tsconfig.json": checker_configuration(
            compilerOptions={"allowImportingTsExtensions": True},
            files=["src/data.ts", "src/chart.ts", "src/extra.ts"],
        ),
        "src/extra.ts": 'import { bar } from "./chart.ts";\n\nexport const twice = bar;\n',
    },
    "a new program that lists its files": {
        "tools/tsconfig.json": checker_configuration("../", files=["build.ts"]),
        "tools/build.ts": "export const build = (): number => 1;\n",
    },
    "an extends of a new shared configuration": {
        "tsconfig.json": json.dumps(
            {"extends": ["./" + CHECKER_FLOOR, "./configs/shared.json"]}, indent=2
        )
        + "\n",
        "configs/shared.json": json.dumps(
            {"compilerOptions": {"allowImportingTsExtensions": True}}, indent=2
        )
        + "\n",
    },
}


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
@pytest.mark.parametrize("case", sorted(ADDED))
def test_a_change_that_adds_a_file_its_configurations_name_passes(
    adopter: AdopterRepo, case: str
) -> None:
    """The base's copy takes the head's configurations, which name a file the base lacks:
    a change with no type error passes, and one that breaks a type fails on it."""
    adopter.write(
        {
            ".gitignore": "node_modules\n",
            **_settings(""),
            "tsconfig.json": checker_configuration(
                compilerOptions={"allowImportingTsExtensions": True},
                files=["src/data.ts", "src/chart.ts"],
            ),
            "src/data.ts": DATA,
            "src/chart.ts": CHART,
        }
    )
    adopter.commit("base", files=None)
    install(adopter.root)
    adopter.write(ADDED[case])
    code, document, _ = run_check(adopter)
    assert code == 0, document
    adopter.write({"src/data.ts": DATA.replace("score", "result")})
    code, document, _ = run_check(adopter)
    assert code == 1, document
    assert _judged(document, "new") == [("TS2339", "src/chart.ts", 3)]


def _workspaces(adopter: AdopterRepo) -> None:
    """npm workspaces: `chart` reads the run's type from `@ours/data`, a package of the
    project's own, each package a program of its own."""
    package = {"name": "@ours/data", "type": "module", "exports": "./src/index.ts"}
    program = checker_configuration("../../", include=["src"])
    adopter.write(
        {
            ".gitignore": "node_modules\n",
            "biome.json": configuration(FLOOR),
            "package.json": json.dumps({"private": True, "workspaces": ["packages/*"]}) + "\n",
            "packages/data/package.json": json.dumps(package) + "\n",
            "packages/data/tsconfig.json": program,
            "packages/data/src/index.ts": DATA,
            "packages/chart/tsconfig.json": program,
            "packages/chart/src/chart.ts": CHART.replace("./data.ts", "@ours/data"),
        }
    )
    adopter.commit("base", files=None)
    install(adopter.root)
    _link_data(adopter, "data")


def _link_data(adopter: AdopterRepo, folder: str) -> None:
    """`@ours/data` installed as npm installs a workspace's package, a link to its folder."""
    link = adopter.root / "node_modules" / "@ours" / "data"
    link.parent.mkdir(exist_ok=True)
    if link.is_symlink():
        link.unlink()
    link.symlink_to(f"../../packages/{folder}")


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_in_npm_workspaces_a_package_answers_for_the_packages_that_read_it(
    adopter: AdopterRepo,
) -> None:
    _workspaces(adopter)
    adopter.write({"packages/data/src/index.ts": DATA.replace("score", "result")})
    code, document, _ = run_check(adopter)
    assert code == 1
    assert _judged(document, "new") == [("TS2339", "packages/chart/src/chart.ts", 3)]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
@pytest.mark.parametrize("how", ["unstaged", "staged", "committed"])
def test_a_package_the_change_moves_is_read_at_the_base_as_the_base_has_it(
    adopter: AdopterRepo, how: str
) -> None:
    """The installed link names the package's new folder, which the base does not hold."""
    _workspaces(adopter)
    base = adopter.head()
    if how == "unstaged":
        (adopter.root / "packages" / "data").rename(adopter.root / "packages" / "model")
    else:
        adopter.git("mv", "packages/data", "packages/model")
    adopter.write({"packages/model/src/index.ts": DATA.replace("score", "result")})
    _link_data(adopter, "model")
    args = ["--base", base]
    if how == "committed":
        args += ["--head", adopter.commit("moved", files=None)]
    elif how == "staged":
        adopter.git("add", "--all")
    code, document, _ = run_check(adopter, *args)
    assert code == 1, document
    assert _judged(document, "new") == [("TS2339", "packages/chart/src/chart.ts", 3)]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_check_of_strict_mode_turned_off_needs_its_reason(adopter: AdopterRepo) -> None:
    adopter.write({".gitignore": "node_modules\n", **_settings(""), "src/a.ts": DATA})
    adopter.commit("base", files=None)
    install(adopter.root)
    adopter.write(
        {"tsconfig.json": checker_configuration(compilerOptions={"noImplicitAny": False})}
    )
    code, document, _ = run_check(adopter)
    assert code == 1
    new = [(f["tool"], f["rule"]) for f in document["findings"] if f["standing"] == "new"]
    assert new == [(TSC, "no-reason")]
    adopter.write(
        {
            FLOOR_FILE: "schema_version: 1\nloosenings:\n"
            "  - bundle: javascript\n    tool: tsc\n    setting: noImplicitAny\n"
            "    reason: the old charts are typed as they are touched\n"
        }
    )
    code, document, _ = run_check(adopter)
    assert code == 0, document
