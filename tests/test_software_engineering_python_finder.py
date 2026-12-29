"""software-engineering-python's finder of copies, in this process (#3790;
software-engineering-python DEC-002 points 1 to 3 and 5).

Each test writes a small program under `tmp_path` and calls `finder.answer` with the
document the bundle's command sends it: the tree, the whole program and the two numbers.
That is the function the finder's `main` wraps, so these tests start no process.

- **What it reads:** `.py` files that parse, never a stub, and an unparsable file is no
  original (point 1).
- **What is alike** (point 2): layout, comments, docstrings and local names set aside;
  every other name, attribute and constant kept; an import in no stretch.
- **What it counts and reports** (point 3): runs of eight statements taken as far as they
  stay alike, functions copied whole from two statements, joined into blocks with their
  lines of code.
- **The exception** `# floor: allow[duplicate-code]` (point 5).
- **The two interpreters' sides** stay apart: what the project's interpreter runs imports
  nothing of the command's side.
"""

from __future__ import annotations

import ast
import textwrap
import time
from pathlib import Path
from typing import Any

from tests.in_process import CAPABILITIES, load

SCRIPTS = CAPABILITIES / "software-engineering-python" / "scripts"


def _found(
    tmp_path: Path, files: dict[str, str], *, run: int = 8, function: int = 2
) -> dict[str, Any]:
    """The finder's answer over `files`, each dedented and written under `tmp_path`."""
    for path, text in files.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(textwrap.dedent(text), encoding="utf-8")
    (finder,) = load("software-engineering-python", "finder.py")
    document = {
        "tree": str(tmp_path),
        "files": sorted(files),
        "numbers": {"duplicate-run": run, "duplicate-function": function},
    }
    return finder.answer(document)


def _blocks(found: dict[str, Any]) -> dict[tuple[str, int], list[tuple[str, int, int]]]:
    """Each copy finding by its file and first line, with the places alike it."""
    return {
        (c["file"], c["line"]): [(p["file"], p["start"], p["end"]) for p in c["copy"]["alike"]]
        for c in found["copies"]
    }


def _statements(prefix: str, count: int, indent: str = "") -> str:
    """`count` assignments, each a statement, each binding a name of its own."""
    return "".join(f"{indent}{prefix}_{n} = compute({n})\n" for n in range(count))


# --- 1. what it reads --------------------------------------------------------------------------


def test_a_stub_is_not_read_and_a_file_that_does_not_parse_is_no_original(
    tmp_path: Path,
) -> None:
    found = _found(
        tmp_path,
        {
            "a.py": _statements("a", 8),
            "a.pyi": _statements("a", 8),
            "broken.py": _statements("a", 8) + "def f(:\n",
        },
    )
    assert found == {"copies": [], "exceptions": [], "findings": []}


# --- 2. what is alike --------------------------------------------------------------------------

BODY = """\
    def total(items, rate):
        \"\"\"The total.\"\"\"
        subtotal = 0
        for item in items:
            subtotal += item.price
        tax = subtotal * rate
        fee = round(tax, 2)
        net = subtotal + fee
        report(net)
        log.info(net)
        return net
"""

#: BODY with its layout, comments and docstring changed, and its locals renamed.
RENAMED = """\
    def summed(things, r):
        # adds the prices up
        s = 0
        for thing in things:
            s += thing.price
        t = s * r
        f = round(t,
                  2)
        n = s + f  # the net
        report(n)
        log.info(n)
        return n
"""


def test_code_alike_once_layout_comments_docstrings_and_local_names_are_set_aside(
    tmp_path: Path,
) -> None:
    found = _found(tmp_path, {"a.py": BODY, "b.py": RENAMED})
    assert _blocks(found) == {("a.py", 1): [("b.py", 1, 12)], ("b.py", 1): [("a.py", 1, 11)]}


def test_another_global_called_attribute_read_or_constant_is_not_alike(tmp_path: Path) -> None:
    for changed in (
        RENAMED.replace("report(n)", "publish(n)"),
        RENAMED.replace("thing.price", "thing.cost"),
        RENAMED.replace("round(t,", "round(t + 1,"),
    ):
        assert _found(tmp_path, {"a.py": BODY, "b.py": changed})["copies"] == []


def test_names_a_module_level_run_binds_are_renamed_and_names_bound_elsewhere_kept(
    tmp_path: Path,
) -> None:
    alike = _found(tmp_path, {"a.py": _statements("a", 8), "b.py": _statements("b", 8)})
    assert _blocks(alike) == {("a.py", 1): [("b.py", 1, 8)], ("b.py", 1): [("a.py", 1, 8)]}
    calls_other = _statements("b", 8).replace("compute(", "other(")
    assert _found(tmp_path, {"a.py": _statements("a", 8), "b.py": calls_other})["copies"] == []


def test_a_module_level_run_grows_past_windows_that_are_not_alike_alone(tmp_path: Path) -> None:
    """Each window after the first reads the name the first statement binds, so it is not
    alike alone. `a.py` holds the coarse form of the window that starts at the ninth
    statement, so that window is tried as a seed before the run's first window is."""
    copy = "x = load()\n" + "".join(f"a_{n} = compute(x, {n})\n" for n in range(1, 17))
    unrelated = "".join(f"p_{n} = other(q, {n})\n" for n in range(8, 16))
    renamed = copy.replace("x", "y").replace("a_", "b_")
    found = _found(tmp_path, {"a.py": unrelated, "b.py": copy, "c.py": renamed})
    assert _blocks(found) == {("b.py", 1): [("c.py", 1, 17)], ("c.py", 1): [("b.py", 1, 17)]}


def test_shared_imports_give_no_stretch_and_an_import_splits_a_run(tmp_path: Path) -> None:
    imports = "".join(f"import module_{n}\n" for n in range(10))
    assert _found(tmp_path, {"a.py": imports, "b.py": imports})["copies"] == []
    split = _statements("a", 5) + "import json\n" + _statements("b", 5)
    assert _found(tmp_path, {"a.py": split, "b.py": split})["copies"] == []


# --- 3. what it counts, and the blocks it reports ----------------------------------------------


def test_eight_statements_count_and_seven_do_not(tmp_path: Path) -> None:
    eight = {"a.py": _statements("a", 8), "b.py": "x = 0\n" + _statements("a", 8)}
    assert _blocks(_found(tmp_path, eight)) == {
        ("a.py", 1): [("b.py", 2, 9)],
        ("b.py", 2): [("a.py", 1, 8)],
    }
    seven = {"a.py": _statements("a", 7), "b.py": "x = 0\n" + _statements("a", 7)}
    assert _found(tmp_path, seven)["copies"] == []


def test_a_run_of_twelve_is_one_stretch_not_windows(tmp_path: Path) -> None:
    found = _found(tmp_path, {"a.py": _statements("a", 12), "b.py": _statements("a", 12)})
    assert _blocks(found) == {("a.py", 1): [("b.py", 1, 12)], ("b.py", 1): [("a.py", 1, 12)]}
    assert [c["copy"]["lines"] for c in found["copies"]] == [list(range(1, 13))] * 2


FUNCTION = textwrap.dedent(
    """\
    def scaled(value, factor):
        result = value * factor
        clipped = min(result, 10)
        return clipped
    """
)


def test_a_function_copied_whole_and_renamed_is_a_copy_from_two_statements(
    tmp_path: Path,
) -> None:
    renamed = FUNCTION.replace("scaled", "grown").replace("result", "r").replace("value", "v")
    found = _found(tmp_path, {"a.py": FUNCTION, "b.py": "x = 1\n\n\n" + renamed})
    assert _blocks(found) == {("a.py", 1): [("b.py", 4, 7)], ("b.py", 4): [("a.py", 1, 4)]}
    assert _found(tmp_path, {"a.py": FUNCTION, "b.py": FUNCTION}, function=3)["copies"] == []


def test_a_function_that_only_returns_a_call_and_an_overload_are_not_copies(
    tmp_path: Path,
) -> None:
    wrapper = "def f(x):\n    y = x\n    return g(y)\n"
    overload = (
        "from typing import overload\n\n\n"
        "@overload\ndef f(x: int) -> int:\n    a = 1\n    b = 2\n\n\n"
        "@overload\ndef f(x: str) -> str:\n    a = 1\n    b = 2\n"
    )
    assert _found(tmp_path, {"a.py": wrapper, "b.py": wrapper})["copies"] == []
    assert _found(tmp_path, {"c.py": overload})["copies"] == []


def test_a_whole_function_whose_body_is_also_a_run_is_one_block_in_each_file(
    tmp_path: Path,
) -> None:
    function = "def f():\n" + _statements("s", 10, "    ")
    found = _found(tmp_path, {"a.py": function, "c.py": function.replace("def f", "def g")})
    assert _blocks(found) == {
        ("a.py", 1): [("c.py", 1, 11), ("c.py", 2, 11)],
        ("c.py", 1): [("a.py", 1, 11), ("a.py", 2, 11)],
    }


def test_a_run_inside_an_except_handler_and_a_match_case_is_found(tmp_path: Path) -> None:
    handler = "try:\n    pass\nexcept ValueError:\n" + _statements("h", 8, "    ")
    case = "match value:\n    case 1:\n" + _statements("h", 8, "        ")
    found = _found(tmp_path, {"a.py": handler, "b.py": case})
    assert _blocks(found) == {("a.py", 4): [("b.py", 3, 10)], ("b.py", 3): [("a.py", 4, 11)]}


def test_a_run_inside_a_branch_within_a_longer_run_is_one_block(tmp_path: Path) -> None:
    branch = "if ready:\n" + _statements("b", 8, "    ")
    longer = _statements("a", 4) + branch + _statements("c", 4)
    found = _found(tmp_path, {"a.py": longer, "b.py": longer, "c.py": branch})
    assert sorted(_blocks(found)) == [("a.py", 1), ("b.py", 1), ("c.py", 1)]
    (in_a,) = [c for c in found["copies"] if c["file"] == "a.py"]
    assert in_a["copy"]["lines"] == list(range(1, 18))


def test_code_alike_at_two_lengths_is_one_block_in_each_file(tmp_path: Path) -> None:
    files = {
        "a.py": _statements("s", 12),
        "b.py": _statements("s", 12),
        "c.py": _statements("s", 9),
    }
    blocks = _blocks(_found(tmp_path, files))
    assert sorted(blocks) == [("a.py", 1), ("b.py", 1), ("c.py", 1)]
    assert sorted(blocks["a.py", 1]) == [("b.py", 1, 12), ("c.py", 1, 9)]


def test_a_body_that_repeats_one_statement_ends_within_its_bound(tmp_path: Path) -> None:
    started = time.monotonic()
    found = _found(tmp_path, {"a.py": "def f():\n" + "    x = compute(1)\n" * 400})
    assert time.monotonic() - started < 10
    (block,) = found["copies"]
    assert (block["line"], block["copy"]["lines"][-1]) == (2, 401)


def test_lines_of_code_leave_out_blank_comment_and_docstring_lines(tmp_path: Path) -> None:
    function = """\
        def f():
            \"\"\"A docstring
            of two lines.\"\"\"
            a = 1

            # a comment
            b = '''a string
            # inside it'''
            c = 3
            d = 4
            e = 5
            g = 6
            h = 7
            i = 8
    """
    found = _found(tmp_path, {"a.py": function, "b.py": function})
    lines = {c["copy"]["lines"][0]: c["copy"]["lines"] for c in found["copies"]}
    assert lines == {1: [1, 4, 7, 8, 9, 10, 11, 12, 13, 14]}


def test_the_message_names_each_stretch_alike_by_file_and_lines(tmp_path: Path) -> None:
    found = _found(tmp_path, {"a.py": _statements("a", 8), "b.py": "x = 0\n" + _statements("a", 8)})
    message = next(c["message"] for c in found["copies"] if c["file"] == "a.py")
    assert "lines 1 to 8" in message and "b.py lines 2 to 9" in message


# --- 4. the exception ----------------------------------------------------------------------------


def _excepted(found: dict[str, Any]) -> dict[tuple[str, int], bool]:
    return {(c["file"], c["line"]): c["copy"]["excepted"] for c in found["copies"]}


ALLOW = "# floor: allow[duplicate-code]  # the parsers stay apart"


def test_an_exception_on_any_line_of_a_block_excepts_it(tmp_path: Path) -> None:
    lines = _statements("a", 8).splitlines()
    for at in (0, 4, 7):
        tagged = [*lines]
        tagged[at] += f"  {ALLOW}"
        found = _found(tmp_path, {"a.py": "\n".join(tagged) + "\n", "b.py": _statements("a", 8)})
        assert _excepted(found) == {("a.py", 1): True, ("b.py", 1): False}
    inside = [*lines[:4], ALLOW, *lines[4:]]
    found = _found(tmp_path, {"a.py": "\n".join(inside) + "\n", "b.py": _statements("a", 8)})
    assert _excepted(found) == {("a.py", 1): True, ("b.py", 1): False}
    above = "x = 0\n" + ALLOW + "\n" + _statements("a", 8)
    found = _found(tmp_path, {"a.py": above, "b.py": _statements("a", 8)})
    assert _excepted(found) == {("a.py", 3): False, ("b.py", 1): False}


def test_a_whole_file_exception_excepts_every_block_in_it(tmp_path: Path) -> None:
    whole = ALLOW + "\n" + _statements("a", 8) + "\n\n" + FUNCTION
    other = {"b.py": _statements("a", 8), "c.py": FUNCTION}
    found = _found(tmp_path, {"a.py": whole, **other})
    assert {k: v for k, v in _excepted(found).items() if k[0] == "a.py"} == {
        ("a.py", 2): True,
        ("a.py", 12): True,
    }
    late = "y = 0\n" + ALLOW + "\n" + _statements("a", 8)
    found = _found(tmp_path, {"a.py": late, "b.py": _statements("a", 8)})
    assert _excepted(found)["a.py", 3] is False


def test_the_form_excepting_a_copy_is_reported_with_its_reason_and_a_bare_one_is_a_finding(
    tmp_path: Path,
) -> None:
    tagged = _statements("a", 8).replace("a_0 = compute(0)", f"a_0 = compute(0)  {ALLOW}")
    found = _found(tmp_path, {"a.py": tagged, "b.py": _statements("a", 8)})
    assert [
        (e["tool"], e["kind"], e["form"], e["names"], e["reason"]) for e in found["exceptions"]
    ] == [("finder", "exception", "floor: allow", ["duplicate-code"], "the parsers stay apart")]
    assert found["findings"] == []
    alone = _statements("a", 8).replace(
        "a_0 = compute(0)", "a_0 = compute(0)  # floor: allow[duplicate-code]"
    )
    found = _found(tmp_path, {"a.py": alone, "b.py": _statements("a", 8)})
    assert [(f["tool"], f["rule"], f["line"]) for f in found["findings"]] == [
        ("finder", "reason-missing", 1)
    ]
    bare = _statements("a", 8).replace(
        "a_0 = compute(0)", "a_0 = compute(0)  # floor: allow[function-statements, duplicate-code]"
    )
    found = _found(tmp_path, {"a.py": bare, "b.py": _statements("a", 8)})
    assert [(e["tool"], e["names"]) for e in found["exceptions"]] == [
        ("finder", ["duplicate-code"])
    ]
    assert [(f["tool"], f["rule"], f["line"]) for f in found["findings"]] == [
        ("counter", "reason-missing", 1)
    ]
    (forms,) = load("software-engineering-python", "forms")
    read = forms.read("a.py", bare, 1)
    assert [(e["tool"], e["names"]) for e in read.reported] == [
        ("counter", ["function-statements"]),
        ("finder", ["duplicate-code"]),
    ]
    assert len(read.findings) == 1


def test_an_exception_holds_where_an_overlapping_stretch_moves_the_first_line(
    tmp_path: Path,
) -> None:
    """The form sits on the first line of the excepted block; lines alike other code are
    added before it, join its block, and move the block's first line above the form."""
    excepted = _statements("a", 8).replace("a_0 = compute(0)", f"a_0 = compute(0)  {ALLOW}")
    before = "\n".join(f"w_{n} = other({n})" for n in range(8)) + "\n"
    found = _found(
        tmp_path,
        {
            "a.py": before + excepted,
            "b.py": _statements("a", 8),
            "c.py": before + _statements("a", 2),
        },
    )
    assert _excepted(found)[("a.py", 1)] is True
    assert [(e["file"], e["line"]) for e in found["exceptions"]] == [("a.py", 9)]


# --- the two interpreters' sides ---------------------------------------------------------------

#: The modules the project's interpreter runs, and those both sides import.
PROJECTS_SIDE = (
    "__main__.py",
    "counter.py",
    "finder.py",
    *(
        f"_lib/{m}.py"
        for m in (
            "__init__",
            "answer",
            "pyright_rules",
            "syntax",
            "comments",
            "forms",
            "alike",
            "stretches",
            "installed",
            "toml_texts",
        )
    ),
)


def test_the_modules_the_projects_interpreter_runs_import_nothing_of_the_commands_side() -> None:
    shared = {Path(module).stem for module in PROJECTS_SIDE if module.startswith("_lib/")}
    for module in PROJECTS_SIDE:
        tree = ast.parse((SCRIPTS / module).read_text(encoding="utf-8"))
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.add(node.module or "")
                if node.module == "_lib":
                    imported.update(f"_lib.{alias.name}" for alias in node.names)
        ours = {name.split(".")[1] for name in imported if name.startswith("_lib.")}
        assert ours <= shared, (module, ours - shared)
        assert "subprocess" not in imported, module
