"""What software-engineering-javascript refuses (#4314; its DEC-001 point 2): one planted
fault of each kind, in each language the kind applies to, and a harmless twin beside it that
passes. Each is checked by the bundle's command, in this process, with the Biome the lock in
`tests/javascript_tools` pins.

The dangerous writes are the 14 the tools were tried on, less an address taken from data,
which the record leaves to reviewers. Each form a pattern of the bundle names is planted too,
since a faulty pattern hides a file's other findings.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.software_engineering_javascript_support import Tree, need_biome, only

SCRIPTS = ("js", "ts", "tsx")

#: The head of a snippet's function, by language.
_HEADS = {
    "js": "export const act = (cell, run, state) => {",
    "ts": "export const act = (cell: HTMLIFrameElement, run: Run, state: Run) => {",
    "tsx": "export const act = (cell: HTMLIFrameElement, run: Run, state: Run) => {",
}


@pytest.fixture
def tree(tmp_path: Path) -> Tree:
    need_biome()
    return Tree(tmp_path)


def _script(language: str, code: str) -> str:
    return f"{_HEADS[language]}\n  {code}\n}};\n"


WRITES = "plugin/page-writes"
READS = "nursery/noJsRestrictedProperties"
HEX = "style/noHexColors"
IN_STYLES = "plugin/style-colours"
IN_ELEMENTS = "plugin/element-colours"

#: Each fault in a script: the rule that finds it, the fault, and its harmless twin.
_IN_SCRIPTS = {
    # Dangerous writes into a page.
    "inner-html": (WRITES, "cell.innerHTML = run.name;", 'cell.innerHTML = "<b>none</b>";'),
    "inner-html-text": (WRITES, "cell.innerHTML = run.name;", "cell.textContent = run.name;"),
    "inner-html-read": (WRITES, "cell.innerHTML += run.name;", "return cell.innerHTML.length;"),
    "inner-html-named": (WRITES, 'cell["innerHTML"] = run.name;', 'cell["data-name"] = run.name;'),
    "inner-html-template": (
        WRITES,
        "cell.innerHTML = `<b>${run.name}</b>`;",
        "cell.innerHTML = `<b>$1</b>`;",
    ),
    "outer-html": (WRITES, "cell.outerHTML = run.name;", 'cell.outerHTML = "<hr>";'),
    "srcdoc": (WRITES, "cell.srcdoc = run.name;", 'cell.srcdoc = "<p>none</p>";'),
    "insert-adjacent": (
        READS,
        'cell.insertAdjacentHTML("beforeend", run.name);',
        'cell.insertAdjacentText("beforeend", run.name);',
    ),
    "set-unsafe": (READS, "cell.setHTMLUnsafe(run.name);", "cell.replaceChildren(run.name);"),
    "fragment": (
        READS,
        "new Range().createContextualFragment(run.name);",
        "new Range().selectNode(cell);",
    ),
    "document-write": (READS, "document.write(run.name);", "run.write(run.name);"),
    "eval": ("security/noGlobalEval", "eval(run.name);", "run.eval(run.name);"),
    "new-function": (
        "nursery/noImpliedEval",
        "new Function(run.name)();",
        "new Map(run.name);",
    ),
    "timer": (
        "nursery/noImpliedEval",
        'setTimeout("run()", 100);',
        "setTimeout(() => run.go(), 100);",
    ),
    "handler-attribute": (
        WRITES,
        'cell.setAttribute("onclick", run.name);',
        'cell.setAttribute("one", run.name);',
    ),
    "srcdoc-attribute": (
        WRITES,
        'cell.setAttribute("srcdoc", run.name);',
        'cell.setAttribute("title", run.name);',
    ),
    "namespaced-attribute": (
        WRITES,
        'cell.setAttributeNS(null, "onload", run.name);',
        'cell.setAttributeNS(null, "href", run.name);',
    ),
    "assigned": (
        WRITES,
        "Object.assign(cell, { innerHTML: run.name });",
        "Object.assign(state, { once: true, title: run.name });",
    ),
    "assigned-short": (
        WRITES,
        "const srcdoc = run.name;\n  Object.assign(cell, { srcdoc });",
        "const title = run.name;\n  Object.assign(cell, { title });",
    ),
    "script-address": (
        WRITES,
        'cell.src = "javascript:run()";',
        'if (run.name.startsWith("javascript:")) run.go();',
    ),
    "script-address-template": (
        WRITES,
        "cell.src = `javascript:${run.name}`;",
        "cell.src = `/runs/${run.name}`;",
    ),
    # Likely mistakes.
    "loose-equality": (
        "suspicious/noDoubleEquals",
        "return run == state;",
        "return run === state;",
    ),
    # Colours in an element's style.
    "style-hex": (IN_ELEMENTS, 'cell.style.color = "#c00";', 'cell.style.color = "var(--bad)";'),
    "style-function": (
        IN_ELEMENTS,
        'cell.style.setProperty("color", "rgb(200 0 0)");',
        'cell.style.setProperty("color", run.name);',
    ),
    "style-text": (
        IN_ELEMENTS,
        'cell.style.cssText = "color: #cc0000";',
        'cell.style.cssText = "fill: url(#fade)";',
    ),
    "style-attribute": (
        IN_ELEMENTS,
        'cell.setAttribute("style", "color: hsl(0 100% 40%)");',
        'cell.setAttribute("title", "issue #400");',
    ),
    "style-assigned": (
        IN_ELEMENTS,
        'Object.assign(cell.style, { color: "#c00" });',
        'Object.assign(cell.style, { color: "var(--bad)" });',
    ),
}


@pytest.mark.parametrize("language", SCRIPTS)
@pytest.mark.parametrize("kind", _IN_SCRIPTS)
def test_a_fault_in_a_script_is_found_and_its_harmless_twin_passes(
    tree: Tree, kind: str, language: str
) -> None:
    rule, fault, twin = _IN_SCRIPTS[kind]
    assert rule in tree.rules(f"src/fault.{language}", _script(language, fault))
    assert tree.rules(f"src/twin.{language}", _script(language, twin)) == []


#: Each fault in the elements a `.tsx` file writes.
_IN_ELEMENTS = {
    "inner-html": (
        "security/noDangerouslySetInnerHtml",
        "<p dangerouslySetInnerHTML={{ __html: name }} />",
        "<p>{name}</p>",
    ),
    "srcdoc": (
        WRITES,
        '<iframe title="run" srcDoc={name} />',
        '<iframe title="run" srcDoc="<p>none</p>" />',
    ),
    "script-address": (
        "security/noScriptUrl",
        '<a href="javascript:run()">{name}</a>',
        '<a href="/runs">{name}</a>',
    ),
    "colour": (
        IN_ELEMENTS,
        '<p style={{ color: "#c00" }}>{name}</p>',
        '<p style={{ color: "var(--bad)" }}>{name}</p>',
    ),
}


@pytest.mark.parametrize("kind", _IN_ELEMENTS)
def test_a_fault_in_an_element_is_found_and_its_harmless_twin_passes(tree: Tree, kind: str) -> None:
    rule, fault, twin = _IN_ELEMENTS[kind]
    head = "export const Row = ({ name }: { name: string }) => "
    assert rule in tree.rules("src/fault.tsx", f"{head}{fault};\n")
    assert tree.rules("src/twin.tsx", f"{head}{twin};\n") == []


#: Each fault in a style sheet.
_IN_STYLE_SHEETS = {
    "hex": (HEX, "color: #c00;", "color: var(--bad);"),
    "rgb": (IN_STYLES, "color: rgb(200 0 0);", "color: currentcolor;"),
    "hsl": (IN_STYLES, "color: hsl(0 100% 40%);", "color: transparent;"),
    "oklch": (IN_STYLES, "color: oklch(0.5 0.2 30);", "rotate: atan(1);"),
    "mix": (IN_STYLES, "color: color-mix(in srgb, var(--a), var(--b));", "color: var(--a);"),
    "named": (IN_STYLES, "color: crimson;", "animation: red 1s;"),
    "named-in-a-gradient": (
        IN_STYLES,
        "background: linear-gradient(red, var(--a));",
        "background: linear-gradient(var(--b), var(--a));",
    ),
    "named-as-a-function": (IN_STYLES, "color: tan;", "rotate: tan(45deg);"),
    "named-in-a-value": (IN_STYLES, "--bad: crimson;", "grid-area: red;"),
    "important": ("complexity/noImportantStyles", "margin: 0 !important;", "margin: 0;"),
    "unknown-property": ("correctness/noUnknownProperty", "colr: inherit;", "color: inherit;"),
}


@pytest.mark.parametrize("kind", _IN_STYLE_SHEETS)
def test_a_fault_in_a_style_sheet_is_found_and_its_harmless_twin_passes(
    tree: Tree, kind: str
) -> None:
    rule, fault, twin = _IN_STYLE_SHEETS[kind]
    assert tree.rules("src/fault.css", f".cell {{\n  {fault}\n}}\n") == [rule]
    assert tree.rules("src/twin.css", f".cell {{\n  {twin}\n}}\n") == []


def test_an_unknown_element_is_found_and_the_order_of_selectors_is_not(tree: Tree) -> None:
    assert tree.rules("src/fault.css", "buton {\n  margin: 0;\n}\n") == [
        "correctness/noUnknownTypeSelector"
    ]
    later = "a:hover {\n  margin: 0;\n}\na {\n  margin: 0;\n}\n"
    assert tree.rules("src/twin.css", later) == []


def test_a_message_says_what_to_write_instead(tree: Tree) -> None:
    script = _script("js", "cell.innerHTML = run.name;")
    _, line, message = only(tree.found({"src/run.js": script}))
    assert line == 2
    assert "write `cell.textContent`" in message
    styles = ".failed {\n  color: crimson;\n}\n"
    _, _, message = only(tree.found({"src/run.css": styles}))
    assert "var(--failed)" in message
    assert "package.json" in message


def test_the_files_the_project_names_hold_its_colours(tree: Tree) -> None:
    named = '{ "software-engineering-javascript": { "colours": ["src/tokens.css"] } }\n'
    colours = ":root {\n  --failed: crimson;\n  --passed: #0a0;\n}\n"
    tree.write({"package.json": named})
    assert tree.rules("src/tokens.css", colours) == []
    found = tree.found({"src/other.css": colours})
    assert sorted(rule for rule, _, _ in found) == [IN_STYLES, HEX]
    assert all("src/tokens.css" in message for _, _, message in found)


@pytest.mark.parametrize(
    ("value", "why"),
    [
        ('{ "colours": ["src/*.css"] }', "never by a pattern"),
        ('{ "colours": ["src/none.css"] }', "there is no file"),
        ('{ "file-lines": 0 }', "whole number"),
        ('{ "file-line": 400 }', "is nothing"),
    ],
)
def test_a_setting_of_the_projects_that_sets_nothing_is_found(
    tree: Tree, value: str, why: str
) -> None:
    tree.write({"package.json": f'{{\n  "software-engineering-javascript": {value}\n}}\n'})
    rule, line, message = only(tree.found({"src/a.js": "export const a = 1;\n"}))
    assert (rule, line) == ("unknown-setting", 2)
    assert why in message
