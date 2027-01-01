"""How software-engineering-javascript's command measures, names and excepts, and which
settings it checks a file under (#4314; its DEC-001 points 3 to 6).

Each test asks the bundle's command, in this process, about files a folder of the test's own
holds, with the Biome the lock in `tests/javascript_tools` pins. What the floor's check then
makes of the answers is `test_software_engineering_javascript_floor.py`'s.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from tests.in_process import load
from tests.software_engineering_javascript_support import (
    CAPABILITY,
    MODULES,
    REPO_ROOT,
    TSC,
    Tree,
    configuration,
    need_biome,
    only,
)


@pytest.fixture
def tree(tmp_path: Path) -> Tree:
    need_biome()
    return Tree(tmp_path)


def _statements(count: int, indent: str = "  ") -> str:
    return "".join(f"{indent}go({n});\n" for n in range(count))


def _measures(tree: Tree, files: dict[str, str]) -> dict[tuple[str, str | None], tuple[int, int]]:
    """Each measure of `files`, by its name and its item, with its value and its limit."""
    tree.write(files)
    return {
        (m["measure"], m["item"]): (m["value"], m["limit"]) for m in tree.answer(*files)["measures"]
    }


# --- what it counts ------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["src/a.js", "src/a.css"])
def test_a_files_lines_are_counted_as_formatted(tree: Tree, name: str) -> None:
    line = "go(1);\n" if name.endswith(".js") else ".a { margin: 0 }\n"
    lines = _measures(tree, {name: line * 100}).get(("file-lines", None))
    # A script's line stays one; a rule of a style sheet is written on three.
    assert lines == ((100, 300) if name.endswith(".js") else (300, 300))


def test_a_block_comment_and_a_template_count_every_line(tree: Tree) -> None:
    text = "/*\n * one\n * two\n */\nexport const a = `x\ny\nz`;\n"
    assert _measures(tree, {"src/a.js": text}).get(("file-lines", None)) == (7, 300)


@pytest.mark.parametrize(
    ("measure", "limit", "at", "over"),
    [
        (
            "function-statements",
            50,
            f"function draw(go) {{\n{_statements(50)}}}\n",
            f"function draw(go) {{\n{_statements(51)}}}\n",
        ),
        (
            "parameters",
            5,
            "function draw(a, b, c, d, e) {}\n",
            "function draw(a, b, c, d, e, f) {}\n",
        ),
        (
            "complexity",
            15,
            "function draw(a) {\n" + "  if (a) a();\n" * 15 + "}\n",
            "function draw(a) {\n" + "  if (a) a();\n" * 16 + "}\n",
        ),
    ],
)
def test_a_function_is_measured_once_over_its_limit(
    tree: Tree, measure: str, limit: int, at: str, over: str
) -> None:
    assert (measure, "draw") not in _measures(tree, {"src/a.js": at})
    assert _measures(tree, {"src/a.js": over}).get((measure, "draw")) == (limit + 1, limit)


def test_a_functions_name_holds_the_names_around_it(tree: Tree) -> None:
    many = "(a, b, c, d, e, f)"
    text = f"""\
export class Board {{
  constructor{many} {{}}
  draw{many} {{
    const inner = {many} => 1;
    return [].map({many} => inner);
  }}
  static #secret{many} {{}}
  handler = {many} => 1;
  [Symbol.iterator]{many} {{}}
}}
export const board = {{
  open{many} {{}},
  "close-it": {many} => 1,
}};
export const Memoed = memo({many} => 1);
Board.prototype.move = function {many} {{}};
export default {many} => 1;
"""
    items = {item for measure, item in _measures(tree, {"src/a.js": text}) if item}
    assert items == {
        "Board.constructor",
        "Board.draw",
        "Board.draw.inner",
        "Board.draw.<anonymous>",
        "Board.#secret",
        "Board.handler",
        "Board.[Symbol.iterator]",
        "board.open",
        "board.close-it",
        "Memoed.<anonymous>",
        "Board.prototype.move",
        "<anonymous>",
    }


def test_types_and_signatures_are_named_too(tree: Tree) -> None:
    many = "(a: 1, b: 1, c: 1, d: 1, e: 1, f: 1)"
    text = f"""\
export type Draw = {many} => void;
export declare function drawn{many}: void;
export namespace Inner {{
  export function draw{many} {{}}
}}
"""
    items = {item for measure, item in _measures(tree, {"src/a.ts": text}) if item}
    assert items == {"Draw", "drawn", "Inner.draw"}


def test_functions_of_one_name_in_one_scope_are_one_item_at_the_largest(tree: Tree) -> None:
    text = "go((a, b, c, d, e, f) => 1);\ngo((a, b, c, d, e, f, g) => 1);\n"
    tree.write({"src/a.js": text})
    item = only([m for m in tree.answer("src/a.js")["measures"] if m["item"]])
    assert (item["item"], item["value"], item["start"], item["end"]) == ("<anonymous>", 7, 2, 2)


def test_a_function_is_found_past_text_that_is_not_ascii_and_windows_line_ends(
    tree: Tree,
) -> None:
    text = 'const naïve = "é😀", draw = (a, b, c, d, e, f) => {\r\n  return a;\r\n};\r\n'
    (tree.root / "src").mkdir()
    (tree.root / "src" / "a.js").write_bytes(b"\xef\xbb\xbf" + text.encode())
    item = only([m for m in tree.answer("src/a.js")["measures"] if m["item"]])
    assert (item["item"], item["start"], item["end"]) == ("draw", 1, 3)


def test_the_project_sets_its_own_numbers(tree: Tree) -> None:
    rules = {"complexity": {"useMaxParams": {"level": "error", "options": {"max": 6}}}}
    tree.write(
        {
            "biome.json": configuration(linter={"rules": rules}),
            "package.json": '{ "software-engineering-javascript": { "file-lines": 2 } }\n',
            "src/a.js": "function draw(a, b, c, d, e, f, g) {\n  go();\n}\n",
        }
    )
    answer = tree.answer("src/a.js")
    limits = {(m["measure"], m["item"]): m["limit"] for m in answer["measures"]}
    assert limits == {("file-lines", None): 2, ("parameters", "draw"): 6}
    numbers = {
        n["measure"]: (n["value"], n["bundle"], n["configuration"]) for n in answer["numbers"]
    }
    assert numbers == {
        "file-lines": (2, 300, "package.json"),
        "parameters": (6, 5, "biome.json"),
        "function-statements": (50, 50, "biome.json"),
        "complexity": (15, 15, "biome.json"),
    }


# --- exceptions and loosenings ---------------------------------------------------------------


def _forms(tree: Tree, name: str, text: str) -> tuple[list[tuple[Any, ...]], list[tuple[Any, ...]]]:
    """The forms the command reports in one file, and what it finds there."""
    found = [(rule, line) for rule, line, _ in tree.found({name: text})]
    reported = [
        (e["kind"], e["form"], e["names"], e["line"], e["reason"])
        for e in tree.answer(name)["exceptions"]
    ]
    return reported, found


def test_an_exception_with_a_reason_is_shown_and_holds(tree: Tree) -> None:
    text = """\
export const act = (cell, run) => {
  // biome-ignore lint/plugin/page-writes: the server wrote this markup
  cell.innerHTML = run.name;
  // biome-ignore lint/suspicious/noDoubleEquals: a number or its text
  if (run == 1) run.go();
};
"""
    reported, found = _forms(tree, "src/a.js", text)
    assert found == []
    assert reported == [
        (
            "exception",
            "biome-ignore",
            ["plugin/page-writes"],
            2,
            "the server wrote this markup",
        ),
        (
            "exception",
            "biome-ignore",
            ["suspicious/noDoubleEquals"],
            4,
            "a number or its text",
        ),
    ]


@pytest.mark.parametrize(
    ("form", "code", "rule"),
    [
        ("biome-ignore lint/plugin/page-writes", "cell.innerHTML = cell.id;", "reason-missing"),
        ("biome-ignore lint/suspicious/noDoubleEquals", "go(cell == 1);", "reason-missing"),
        ("biome-ignore lint/suspicious/noDoubleEquals: ", "go(cell == 1);", "reason-missing"),
        (
            "biome-ignore lint/suspicious/noDoubleEquals: <explanation>",
            "go(cell == 1);",
            "reason-missing",
        ),
        ("biome-ignore lint: because", "go(cell == 1);", "exception-names-nothing"),
        ("biome-ignore lint/suspicious: because", "go(cell == 1);", "exception-names-nothing"),
        ("@ts-expect-error", "go(1);", "reason-missing"),
        ("@ts-ignore", "go(1);", "suspicious/noTsIgnore"),
        ("@ts-nocheck", "go(1);", "reason-missing"),
        ("jscpd:ignore-start", "go(1);", "form-refused"),
        ("floor: allow[parameters]", "go((a, b, c, d, e, f) => 1);", "reason-missing"),
        ("floor: allow[size]: because", "go(1);", "exception-names-nothing"),
        ("floor: allow[parameters]: because", "go(1);", "exception-unused"),
        ("biome-ignore lint/style/useConst: because", "go(1);", "suppressions/unused"),
    ],
)
def test_an_exception_without_a_reason_or_one_that_holds_nothing_is_found(
    tree: Tree, form: str, code: str, rule: str
) -> None:
    text = f"export const act = (cell) => {{\n  cell.go();\n  // {form}\n  {code}\n}};\n"
    _, found = _forms(tree, "src/a.ts", text)
    on_the_form = [r for r, line in found if line == 3]
    assert on_the_form == [rule]


def test_a_loosening_wider_than_a_line_is_shown_as_one(tree: Tree) -> None:
    text = """\
// biome-ignore-all lint/suspicious/noDoubleEquals: a table of loose comparisons
// The generator writes types TypeScript cannot follow.
// @ts-nocheck
// biome-ignore-start lint/style/useConst: written so by the generator
let a = 1;
// biome-ignore-end lint/style/useConst: written so by the generator
// biome-ignore format: a table
go( a == 2 );
"""
    reported, found = _forms(tree, "src/a.ts", text)
    assert found == []
    assert [(kind, form, names) for kind, form, names, _, _ in reported] == [
        ("loosening", "biome-ignore-all", ["suspicious/noDoubleEquals"]),
        ("loosening", "@ts-nocheck", []),
        ("loosening", "biome-ignore-start", ["style/useConst"]),
        ("loosening", "biome-ignore", ["format"]),
    ]
    assert all(reason for *_, reason in reported)


def test_the_same_words_outside_a_comment_are_no_form(tree: Tree) -> None:
    text = 'export const a = "// biome-ignore lint/a/b";\nexport const b = `\n// @ts-nocheck\n`;\n'
    assert _forms(tree, "src/a.js", text) == ([], [])


def test_an_allowed_size_is_not_measured(tree: Tree) -> None:
    tree.write({"package.json": '{ "software-engineering-javascript": { "file-lines": 3 } }\n'})
    text = """\
#!/usr/bin/env node
/* floor: allow[file-lines]: one table, read as a whole */

/** Draws a run. */
// floor: allow[parameters]: the caller's own order
export const draw = (a, b, c, d, e, f) => 1;

export const other = (a, b, c, d, e, f) => 1;
"""
    measures = _measures(tree, {"src/a.js": text})
    assert set(measures) == {("parameters", "other")}


def test_an_exception_is_read_in_a_style_sheet(tree: Tree) -> None:
    text = """\
.a {
  /* biome-ignore lint/plugin/style-colours: print has one ink */
  color: black;
}
"""
    reported, found = _forms(tree, "src/a.css", text)
    assert (len(reported), found) == (1, [])


# --- which settings, and which tool -----------------------------------------------------------


def _in_force(tree: Tree, *files: str) -> dict[str, tuple[str | None, bool, set[str]]]:
    """For each file: its configuration, whether it extends the bundle's settings, and the
    bundle's rules it falls short of."""
    answer = tree.answer(*files)
    own = only(answer["bundle_settings"])
    return {
        file: (s["configuration"], s["extends"], set(own["rules"]) - set(s["rules"]))
        for s in answer["settings"]
        for file in s["files"]
    }


def test_settings_that_extend_the_bundles_fall_short_of_nothing(tree: Tree) -> None:
    files = {"src/a.js": "export const a = 1;\n", "src/a.css": ".a {\n  margin: 0;\n}\n"}
    tree.write(files)
    assert _in_force(tree, *files) == {f: ("biome.json", True, set()) for f in files}


def test_each_rule_the_project_turns_off_is_seen_and_one_it_adds_is_not(tree: Tree) -> None:
    rules = {
        "suspicious": {"noDoubleEquals": "off", "noConsole": "error"},
        "nursery": {
            "noJsRestrictedProperties": {
                "level": "error",
                "options": {"entries": [{"property": "setHTMLUnsafe"}]},
            }
        },
    }
    tree.write(
        {
            "biome.json": configuration(
                linter={"rules": rules},
                overrides=[
                    {
                        "includes": ["test/**"],
                        "formatter": {"enabled": False},
                        "linter": {"rules": {"a11y": "off", "style": {"noHexColors": "off"}}},
                    }
                ],
            ),
            "src/a.js": "export const a = 1;\n",
            "test/a.js": "export const a = 1;\n",
        }
    )
    in_force = _in_force(tree, "src/a.js", "test/a.js")
    entries = (
        "insertAdjacentHTML",
        "createContextualFragment",
        "document.write",
        "document.writeln",
    )
    everywhere = {"suspicious/noDoubleEquals"} | {
        f"nursery/noJsRestrictedProperties[{name}]" for name in entries
    }
    assert in_force["src/a.js"] == ("biome.json", True, everywhere)
    short = in_force["test/a.js"][2]
    assert {"format", "style/noHexColors", "a11y/useAltText"} <= short
    assert {rule.split("/")[0] for rule in short - everywhere} == {"format", "style", "a11y"}


def test_a_configuration_that_does_not_extend_the_bundles_is_told(tree: Tree) -> None:
    tree.write({"biome.json": "{}\n", "src/a.js": "export const a = 1;\n"})
    configuration_of, extends, _ = _in_force(tree, "src/a.js")["src/a.js"]
    assert (configuration_of, extends) == ("biome.json", False)


def test_with_no_configuration_a_file_is_checked_under_the_bundles(tree: Tree) -> None:
    (tree.root / "biome.json").unlink()
    tree.write({"src/a.js": "go(a == 1);\n"})
    assert _in_force(tree, "src/a.js")["src/a.js"] == (None, False, set())
    assert "suspicious/noDoubleEquals" in tree.rules("src/a.js", "go(a == 1);\n")


def test_a_configuration_under_another_is_read_with_the_one_above(tree: Tree) -> None:
    under = {"root": False, "extends": "//", "linter": {"rules": {"a11y": {"useAltText": "off"}}}}
    tree.write(
        {
            "packages/one/biome.json": json.dumps(under),
            "packages/one/a.js": "export const a = 1;\n",
            "src/a.js": "export const a = 1;\n",
        }
    )
    assert _in_force(tree, "packages/one/a.js", "src/a.js") == {
        "packages/one/a.js": ("packages/one/biome.json", True, {"a11y/useAltText"}),
        "src/a.js": ("biome.json", True, set()),
    }


def test_a_frontend_in_a_subfolder_is_checked_by_its_own_settings(tmp_path: Path) -> None:
    need_biome()
    tree = Tree(tmp_path)
    tree.install("frontend")
    many = {"complexity": {"useMaxParams": {"level": "error", "options": {"max": 1}}}}
    tree.write(
        {
            "frontend/biome.json": configuration(linter={"rules": many}),
            "frontend/package.json": json.dumps(
                {CAPABILITY: {"file-lines": 20, "colours": ["src/tokens.css"]}}
            ),
            "frontend/src/a.js": "export const draw = (a, b) => 1;\n",
            "frontend/src/tokens.css": ".a {\n  color: #c00;\n}\n",
            "scripts/a.js": "export const draw = (a, b) => 1;\n",
        }
    )
    files = ("frontend/src/a.js", "frontend/src/tokens.css", "scripts/a.js")
    answer = tree.answer(*files)
    limits = {(m["file"], m["measure"]): m["limit"] for m in answer["measures"]}
    assert limits == {
        ("frontend/src/a.js", "file-lines"): 20,
        ("frontend/src/a.js", "parameters"): 1,
        ("frontend/src/tokens.css", "file-lines"): 20,
        ("scripts/a.js", "file-lines"): 300,
    }
    found = {(f["file"], f["rule"]) for f in answer["findings"]}
    assert ("frontend/src/tokens.css", "style/noHexColors") not in found


def test_a_file_the_settings_leave_out_of_biome_is_found(tree: Tree) -> None:
    tree.write({"biome.json": configuration(files={"includes": ["**", "!src/made.js"]})})
    text = "export const a = 1;\n"
    found = tree.found({"src/made.js": text, "src/a.js": text})
    assert [rule for rule, _, _ in found] == ["left-out", "left-out"]
    assert all("floor's project file" in message for _, _, message in found)


#: The folders the bundle's settings leave out, as a project's own list leaves them out again.
LEAVES_OUT_AGAIN = ["!!**/.agent-workspace", "!!**/.claude/worktrees"]


def _format_all(tree: Tree, includes: list[str], files: dict[str, str]) -> tuple[int, set[str]]:
    """The exit code of `biome format --write .`, with `includes` as the project's own list,
    and which of the `files` it wrote anew."""
    tree.write({"biome.json": configuration(files={"includes": includes}), **files})
    (installed,) = load(CAPABILITY, "installed")
    ran = subprocess.run(
        [str(installed.program(tree.root, "")), "format", "--write", "."],
        cwd=tree.root,
        capture_output=True,
        check=False,
    )
    wrote = {f for f, text in files.items() if (tree.root / f).read_text("utf-8") != text}
    return ran.returncode, wrote


@pytest.mark.parametrize(
    ("includes", "wrote"),
    [
        (["!src/made.js"], {"src/a.js"}),
        (
            ["**"],
            {"src/a.js", "src/made.js", ".agent-workspace/a.js", ".claude/worktrees/one/a.js"},
        ),
        (["**", *LEAVES_OUT_AGAIN], {"src/a.js", "src/made.js"}),
    ],
)
def test_a_projects_own_includes_are_added_after_the_bundles(
    tree: Tree, includes: list[str], wrote: set[str]
) -> None:
    names = ("src/a.js", "src/made.js", ".agent-workspace/a.js", ".claude/worktrees/one/a.js")
    assert _format_all(tree, includes, dict.fromkeys(names, "go( 1 )\n")) == (0, wrote)


@pytest.mark.parametrize("folder", [".agent-workspace/one", ".claude/worktrees/one"])
def test_biome_stops_at_another_configuration_in_a_folder_taken_back_in(
    tree: Tree, folder: str
) -> None:
    files = {f"{folder}/biome.json": configuration(), "src/a.js": "go( 1 )\n"}
    assert _format_all(tree, ["!made.js"], files) == (0, {"src/a.js"})
    assert _format_all(tree, ["**"], files) == (1, set())
    assert _format_all(tree, ["**", *LEAVES_OUT_AGAIN], files) == (0, {"src/a.js"})


def test_a_file_that_does_not_parse_gives_one_finding(tree: Tree) -> None:
    broken = "export const a = ;\n// floor: allow[size]\nlet b = = 1;\n"
    assert tree.rules("src/a.ts", broken) == ["parse"]
    assert tree.rules("src/a.css", "}}\n.a {\n  color: red") == ["parse"]


def test_a_file_that_cannot_be_read_gives_one_finding(tree: Tree) -> None:
    tree.write({"src/a.js": "export const a = 1;\n"})
    (tree.root / "src" / "latin.js").write_bytes(b'export const a = "\xe9";\n')
    (tree.root / "src" / "nowhere.js").symlink_to("gone.js")
    findings = tree.answer("src/a.js", "src/latin.js", "src/nowhere.js")["findings"]
    assert sorted(f["file"] for f in findings if f["tool"] != TSC) == [
        "src/latin.js",
        "src/nowhere.js",
    ]


def test_a_configuration_biome_cannot_read_is_no_answer(tree: Tree) -> None:
    tree.write({"biome.json": configuration(linter={"rulez": {}}), "src/a.js": "go();\n"})
    code, _, stderr = tree.ask("src/a.js")
    assert code == 1
    assert "biome" in stderr


# --- a missing tool -----------------------------------------------------------------------------


def _missing(root: Path, files: dict[str, str]) -> str:
    """How the command says to install Biome, in a tree that holds none."""
    tree = Tree.__new__(Tree)
    tree.root = root
    tree.write({"frontend/biome.json": configuration(), "frontend/a.js": "go();\n", **files})
    answer = tree.answer("frontend/a.js")
    assert [f for f in answer["findings"] if f["tool"] != TSC] == []
    tool, install = only([(m["tool"], m["install"]) for m in answer["missing"]])
    assert tool == "biome"
    return install


@pytest.mark.parametrize(
    ("files", "said"),
    [
        (
            {},
            "npm install --save-dev --save-exact --ignore-scripts @biomejs/biome@2.6.11` in",
        ),
        (
            {"frontend/package-lock.json": '{"packages": {"node_modules/@biomejs/biome": {}}}'},
            "npm ci --ignore-scripts` in frontend/",
        ),
        (
            {"package-lock.json": '{"packages": {"node_modules/@biomejs/biome": {}}}'},
            "npm ci --ignore-scripts` at the repository's root",
        ),
        (
            {"frontend/pnpm-lock.yaml": "packages:\n"},
            "pnpm add --save-dev --save-exact --ignore-scripts @biomejs/biome@2.6.11` in frontend/",
        ),
    ],
)
def test_a_missing_tool_says_how_to_install_it(
    tmp_path: Path, files: dict[str, str], said: str
) -> None:
    assert said in _missing(tmp_path, files)


def test_a_program_the_commit_holds_is_not_run(tmp_path: Path) -> None:
    need_biome()
    (installed,) = load(CAPABILITY, "installed")
    program = installed.program(MODULES.parent, "")
    package = tmp_path / "node_modules" / "@biomejs"
    (package / "biome").mkdir(parents=True)
    (package / program.parent.name).mkdir()
    own = package / program.parent.name / program.name
    own.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    own.chmod(0o755)
    subprocess.run(["git", "init", "--quiet", str(tmp_path)], check=True)
    assert installed.program(tmp_path, "") == own.resolve()
    subprocess.run(["git", "-C", str(tmp_path), "add", "--", str(own)], check=True)
    assert installed.program(tmp_path, "") is None


# --- the answer's form ----------------------------------------------------------------------------


def test_the_answers_keep_the_points_forms(tree: Tree) -> None:
    schema = json.loads(
        (
            REPO_ROOT
            / ".pkit/capabilities/software-engineering/schemas/code-checks-bundles.schema.json"
        ).read_text(encoding="utf-8")
    )
    files = {
        "src/a.js": "// floor: allow[parameters]\nexport const f = (a, b, c, d, e, g) => a == 1\n",
        "src/b.css": ".a { color: red }\n",
    }
    tree.write(files)

    def valid(form: str, document: dict[str, Any]) -> None:
        validator = Draft202012Validator({"$ref": f"#/$defs/{form}", "$defs": schema["$defs"]})
        assert [e.message for e in validator.iter_errors(document)] == []

    valid("answer", tree.answer(*files))
    code, formatted, _ = tree.ask(*files, ask="formatted")
    assert code == 0
    valid("formatted-answer", formatted)
    assert formatted["formatted"][1] == {"file": "src/b.css", "text": ".a {\n\tcolor: red;\n}\n"}


@pytest.mark.parametrize("ask", ["copies", "dependencies"])
def test_a_request_the_command_does_not_answer_ends_as_the_schema_says(
    tree: Tree, ask: str
) -> None:
    tree.write({"src/a.js": "go();\n"})
    assert tree.ask("src/a.js", ask=ask)[0] == 2


def test_the_command_installs_the_versions_the_tests_run() -> None:
    (installed,) = load(CAPABILITY, "installed")
    lock = json.loads((MODULES.parent / "package-lock.json").read_text(encoding="utf-8"))
    for tool in (installed.BIOME, installed.TYPESCRIPT):
        assert lock["packages"][f"node_modules/{tool.package}"]["version"] == tool.version
