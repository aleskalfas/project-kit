"""The floor's comparison with the base, and Python's counter of sizes and complexity (#3634;
software-engineering DEC-005 points 7, 8 and 10, software-engineering-python DEC-001 points 4,
5, 7 and 9).

Three layers:

- **The counter** in this process: each measure counted as the ruff rule that ships its
  default counts it, compared with ruff itself; how it names a function; what it takes for
  a test; and the forms of suppression it reads.
- **The comparison** in this process: each line's origin at the base, the findings counted
  per bundle, tool, rule and file, the sizes matched item to item, and the floor's project
  file.
- **The check as a process** over an adopter with the Python capability installed: an old
  finding held, a new file over a limit, a file over its limit that grows and one that
  shrinks, a moved file, a split file, code copied, an exclusion, an exception, a
  loosened number and a ban the project's own table leaves out, each with and without its
  reason; a number misspelt or not whole,
  new where the change writes it and held where the base had it; and the check started as `pkit`
  starts it, keeping the active environment while it reads the floor's project file
  through `read-floor`, which a `uv` that stands for uv runs.
"""

from __future__ import annotations

import ast
import io
import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from project_kit import default_branch as db
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.in_process import load

SE_REL = Path(".pkit") / "capabilities" / "software-engineering"
RUFF_SETTINGS = ".pkit/capabilities/software-engineering-python/settings/ruff.toml"
FLOOR = ".pkit/capabilities/software-engineering/project/floor.yaml"
CAPABILITIES = ("project-management", "software-engineering", "software-engineering-python")
PROCESS = (
    "the floor's check runs its bundles through `pkit connections run`, which starts the "
    "bundle's command with the input on its standard input, which the in-process start "
    "does not model"
)


@pytest.fixture(autouse=True)
def no_check_base_or_head(monkeypatch: pytest.MonkeyPatch) -> None:
    """A base or head a pipeline names must not decide what these repositories answer."""
    monkeypatch.delenv(db.CHECK_BASE_ENV, raising=False)
    monkeypatch.delenv(db.CHECK_HEAD_ENV, raising=False)


def _yaml(document: dict[str, Any]) -> str:
    """`document` as the text of the floor's project file."""
    out = io.StringIO()
    YAML(typ="safe").dump(document, out)
    return out.getvalue()


def _counter() -> Any:
    (counter,) = load("software-engineering-python", "counter.py")
    return counter


# --- the counter ------------------------------------------------------------------------------

#: Functions whose measures the counter must count as ruff's rules count them.
CALIBRATION = textwrap.dedent(
    '''
    def docstring_and_return(a, b):
        """A docstring counts as a statement; a return does not."""
        x = a + b
        return x


    def branches(a, b, c, d, e, f):
        if a:
            x = 1
        elif b:
            x = 2
        else:
            if c:
                x = 3
            else:
                x = 4
        for i in range(3):
            x += i
        else:
            x = 0
        while d:
            d -= 1
        with open("f") as h:
            h.read()
        try:
            x = 1
        except ValueError:
            x = 2
        except KeyError:
            x = 3
        else:
            x = 4
        finally:
            x = 5
        return x and e or f


    def matching(value):
        match value:
            case 1:
                return "one"
            case [x, y]:
                return "pair"
            case _:
                return "other"


    class Holder:
        def method(self, a, b, c, d, e, f):
            return a

        @classmethod
        def build(cls, a, *args, b, **kwargs):
            return cls()

        @staticmethod
        def static(a, b, _unused):
            return a


    async def awaited(a, /, b, *, c):
        async for x in a:
            await x
        async with b as y:
            pass
    '''
)


def _ruff_measures(tmp_path: Path, source: str) -> dict[tuple[int, str], int]:
    """ruff's own count of each measure, at a limit of 0, by the function's `def` line."""
    (tmp_path / "sample.py").write_text(source, encoding="utf-8")
    (tmp_path / "ruff.toml").write_text(
        "[lint]\nselect = ['PLR0915', 'C901', 'PLR0913']\n"
        "[lint.pylint]\nmax-statements = 0\nmax-args = 0\n[lint.mccabe]\nmax-complexity = 0\n",
        encoding="utf-8",
    )
    ruff = Path(sys.executable).parent / "ruff"
    proc = subprocess.run(
        [str(ruff), "check", "--no-cache", "--output-format", "json", "--exit-zero", "sample.py"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )
    names = {"PLR0915": "function-statements", "C901": "complexity", "PLR0913": "parameters"}
    counted: dict[tuple[int, str], int] = {}
    for item in json.loads(proc.stdout):
        found = re.search(r"\((\d+) > 0\)", item["message"])
        assert found, item
        counted[(item["location"]["row"], names[item["code"]])] = int(found.group(1))
    return counted


def _def_lines(source: str) -> dict[str, int]:
    """Each function's qualified name, with the line of its `def`, where ruff reports it."""
    found: dict[str, int] = {}

    def walk(body: list[ast.stmt], prefix: list[str]) -> None:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                found[".".join([*prefix, node.name])] = node.lineno
                walk(node.body, [*prefix, node.name])
            elif isinstance(node, ast.ClassDef):
                walk(node.body, [*prefix, node.name])

    walk(ast.parse(source).body, [])
    return found


def test_the_counter_counts_each_measure_as_its_ruff_rule_counts_it(tmp_path: Path) -> None:
    """DEC-001 point 4: statements as PLR0915, complexity as C901 and parameters as PLR0913,
    on every kind of statement each counts, held to ruff itself."""
    counted = _counter().count_file("sample.py", CALIBRATION, [], [])
    lines = _def_lines(CALIBRATION)
    ours = {
        (lines[m["item"]], m["measure"]): m["value"]
        for m in counted["measures"]
        if m["item"] is not None and m["value"]
    }
    assert ours == _ruff_measures(tmp_path, CALIBRATION)


def _items(source: str, path: str = "m.py", **tests: list[str]) -> dict[str, dict[str, int]]:
    counted = _counter().count_file(
        path,
        textwrap.dedent(source),
        tests.get("files", ["test_*.py"]),
        tests.get("functions", ["test"]),
    )
    found: dict[str, dict[str, int]] = {}
    for measure in counted["measures"]:
        found.setdefault(measure["item"] or "<file>", {})[measure["measure"]] = measure["value"]
    return found


def test_a_nested_function_is_an_item_of_its_own_whose_complexity_counts_in_it_alone() -> None:
    items = _items(
        """
        def outer(a):
            def inner(b):
                if b:
                    return 1
                return 2
            if a:
                return inner(a)
            return 0
        """
    )
    assert items["outer"]["complexity"] == 2
    assert items["outer.inner"]["complexity"] == 2


def test_a_functions_name_is_qualified_and_its_accessors_follow_its_property() -> None:
    """DEC-001 point 5: a setter after its property, an overload not measured, and other
    definitions of one name in one scope one item at the largest of their values."""
    items = _items(
        """
        import typing

        class Account:
            @property
            def balance(self):
                return 1

            @balance.setter
            def balance(self, value):
                self.value = value

            @typing.overload
            def get(self, a: int) -> int: ...

            def get(self, a, b, c):
                return a

        if True:
            def twice(a):
                return a
        else:
            def twice(a, b, c):
                return a
        """
    )
    assert set(items) == {
        "<file>",
        "Account.balance",
        "Account.balance.setter",
        "Account.get",
        "twice",
    }
    assert items["Account.get"]["parameters"] == 3
    assert items["twice"]["parameters"] == 3


def test_a_tests_and_a_fixtures_parameters_are_not_counted() -> None:
    """DEC-001 point 4: in a file pytest collects, a test function's parameters are not
    counted, nor a fixture's anywhere, whatever name its decorator is imported under."""
    source = """
        import pytest
        from pytest_asyncio import fixture as async_fixture

        @pytest.fixture
        def one(a, b, c, d, e, f):
            return a

        @async_fixture(scope="module")
        async def two(a, b, c, d, e, f):
            return a

        def test_it(a, b, c, d, e, f):
            assert a

        def helper(a, b, c, d, e, f):
            return a
        """
    items = _items(source, "test_things.py")
    assert {name: values["parameters"] for name, values in items.items() if name != "<file>"} == {
        "one": 0,
        "two": 0,
        "test_it": 0,
        "helper": 6,
    }
    # Out of a test file, a function named like a test is counted; a fixture is not.
    assert _items(source, "things.py")["test_it"]["parameters"] == 6
    assert _items(source, "test_things.py", functions=["check_"])["test_it"]["parameters"] == 6


def test_a_stub_is_not_measured() -> None:
    assert (
        _counter().count_file("m.pyi", "def f(a, b, c, d, e, f): ...\n", [], [])["measures"] == []
    )


def test_the_forms_of_suppression_are_read_with_their_reasons() -> None:
    """DEC-001 point 7: each form reported, one without a reason a finding of its own, and
    the counter's `floor: allow` excepting its item from the measures it names."""
    source = textwrap.dedent(
        """\
        # floor: allow[file-lines]  # generated tables, split by a later change
        # ruff: noqa: E501  # long tables
        import os  # noqa: F401  # kept for the plugin loader
        import sys  # noqa: F401
        import json  # noqa


        def wide(a, b, c, d, e, f):  # floor: allow[parameters]  # the protocol's signature
            return a


        def bare():  # floor: allow[]
            return 1


        # the table keeps its columns
        # fmt: off
        TABLE = [1,2,
                 3,4]
        # fmt: on
        x = [1,2]  # fmt: skip
        """
    )
    counted = _counter().count_file("m.py", source, [], [])
    forms = [
        (f["kind"], f["form"], f["line"], f["names"], f["reason"]) for f in counted["exceptions"]
    ]
    assert forms == [
        (
            "exception",
            "floor: allow",
            1,
            ["file-lines"],
            "generated tables, split by a later change",
        ),
        ("loosening", "ruff: noqa", 2, ["E501"], "long tables"),
        ("exception", "noqa", 3, ["F401"], "kept for the plugin loader"),
        ("exception", "noqa", 4, ["F401"], None),
        ("exception", "noqa", 5, [], None),
        ("exception", "floor: allow", 8, ["parameters"], "the protocol's signature"),
        ("exception", "floor: allow", 12, [], None),
        ("loosening", "fmt: off", 17, [], "the table keeps its columns"),
        ("loosening", "fmt: skip", 21, [], None),
    ]
    findings = [(f["tool"], f["rule"], f["line"]) for f in counted["findings"]]
    # A bare `noqa` is ruff's PGH004, so it gives no finding here.
    assert findings == [
        ("ruff", "reason-missing", 4),
        ("counter", "reason-missing", 12),
        ("counter", "exception-names-nothing", 12),
        ("ruff", "reason-missing", 21),
    ]
    measured = {(m["item"], m["measure"]) for m in counted["measures"]}
    assert (None, "file-lines") not in measured
    assert ("wide", "parameters") not in measured
    assert ("wide", "complexity") in measured


def test_a_noqa_is_read_as_ruff_reads_it_and_its_reason_only_after_a_second_hash() -> None:
    """DEC-001 point 7: ruff obeys a `noqa` in any case and with text after its rules, so
    each such one is reported, and text not after a second `#` is no reason."""
    source = textwrap.dedent(
        """\
        # flake8: noqa: E501 kept for re-export
        import os  # noqa: F401 kept for re-export
        import sys  # NOQA: F401
        import json  # NoQa:F401,E501 kept  # the plugin loader imports it
        import re  # noqa: F401  #
        """
    )
    counted = _counter().count_file("m.py", source, [], [])
    forms = [
        (f["kind"], f["form"], f["line"], f["names"], f["reason"]) for f in counted["exceptions"]
    ]
    assert forms == [
        ("loosening", "flake8: noqa", 1, ["E501"], None),
        ("exception", "noqa", 2, ["F401"], None),
        ("exception", "noqa", 3, ["F401"], None),
        ("exception", "noqa", 4, ["F401", "E501"], "the plugin loader imports it"),
        ("exception", "noqa", 5, ["F401"], None),
    ]
    findings = [(f["tool"], f["rule"], f["line"]) for f in counted["findings"]]
    assert findings == [("ruff", "reason-missing", line) for line in (1, 2, 3, 5)]


def test_the_command_reads_the_projects_numbers_and_pytests_settings(tmp_path: Path) -> None:
    """DEC-001 point 9: the project's own numbers over the bundle's, a key that names no
    measure a finding; and pytest's settings from the first file that holds its table."""
    (check,) = load("software-engineering-python", "check.py")
    (tmp_path / "pyproject.toml").write_text(
        "[tool.ruff]\nline-length = 100\n\n[tool.software-engineering-python]\n"
        '"file-lines" = 1200  # generated parsers\ncomplexity = 8\nfile-line = 3\n\n'
        "[tool.pytest.ini_options]\npython_files = ['check_*.py']\n",
        encoding="utf-8",
    )
    numbers, findings = check.read_numbers(tmp_path)
    assert numbers["file-lines"] == (1200, 1000, "pyproject.toml")
    assert numbers["complexity"] == (8, 10, "pyproject.toml")
    assert numbers["parameters"] == (5, 5, None)
    assert [(f["rule"], f["line"]) for f in findings] == [("unknown-number", 7)]
    assert check.read_tests(tmp_path) == {"files": ["check_*.py"], "functions": []}
    (tmp_path / "pytest.ini").write_text("[pytest]\npython_functions = should_\n", "utf-8")
    assert check.read_tests(tmp_path) == {"files": [], "functions": ["should_"]}


# --- the comparison -----------------------------------------------------------------------------


def test_origins_follow_a_rename_and_moved_lines_but_not_a_copy() -> None:
    (origins,) = load("software-engineering", "origins")
    block = ["def moved():", "    return 1", ""]
    base = {
        "a.py": ["import os", "", *block, "x = 1"],
        "old.py": ["y = 2", "z = 3"],
        "kept.py": ["def kept():", "    return 2"],
    }
    head = {
        "a.py": ["import os", "", "x = 1"],
        "b.py": ["class C:", *("    " + line for line in block)],
        "new.py": ["y = 2", "z = 3"],
        "copy.py": ["def kept():", "    return 2"],
        "kept.py": ["def kept():", "    return 2"],
    }
    traced = origins.trace(head, base, {"new.py": "old.py"})
    assert traced.of_line("a.py", 3) == ("a.py", 6)
    # Moved into a class, its indentation set aside.
    assert [traced.of_line("b.py", n) for n in (2, 3)] == [("a.py", 3), ("a.py", 4)]
    assert traced.of_line("b.py", 1) is None
    assert traced.of_file("new.py") == "old.py"
    assert traced.key_file("new.py", 2) == "old.py"
    # The original stayed, so the copy's lines are the change's.
    assert traced.of_line("copy.py", 1) is None
    assert traced.of_file("copy.py") is None
    assert traced.key_file("copy.py", 1) == "copy.py"


def test_a_file_moved_without_git_takes_the_file_most_of_its_lines_came_from() -> None:
    (origins,) = load("software-engineering", "origins")
    lines = [f"line_{n} = {n}" for n in range(10)]
    traced = origins.trace({"new/place.py": [*lines, "added = 1"]}, {"old.py": lines}, {})
    assert traced.of_file("new/place.py") == "old.py"


def _finding(report: Any, rule: str, file: str, line: int, tool: str = "ruff") -> Any:
    return report.Finding(report.NEW, rule, "m", bundle="python", tool=tool, file=file, line=line)


def test_findings_are_counted_per_file_and_rule_under_their_origins() -> None:
    """DEC-005 point 7: an old finding held, a moved one held under the file it came from,
    a copied one new, and a formatter's always new."""
    compare, origins, report = load("software-engineering", "compare", "origins", "report")
    base_lines = {"a.py": ["import os", "def f():", "    import sys", "    return 1"]}
    head_lines = {
        "a.py": ["import os", "import re"],
        "b.py": ["def f():", "    import sys", "    return 1"],
        "c.py": ["import os", "x = 1"],
    }
    traced = origins.trace(head_lines, base_lines, {})
    base = [_finding(report, "F401", "a.py", 1), _finding(report, "F401", "a.py", 3)]
    head = [
        _finding(report, "F401", "a.py", 1),
        _finding(report, "F401", "a.py", 2),
        _finding(report, "F401", "b.py", 2),
        _finding(report, "F401", "c.py", 1),
        _finding(report, "format", "a.py", 0),
    ]
    judged = compare.findings(head, base, traced, {("ruff", "format")})
    assert [(f.file, f.line, f.standing) for f in judged] == [
        ("a.py", 1, "held"),
        ("a.py", 2, "new"),
        ("b.py", 2, "held"),
        ("c.py", 1, "new"),
        ("a.py", 0, "new"),
    ]


def _measure(file: str, item: str | None, value: int, start: int, end: int) -> dict[str, Any]:
    return {
        "tool": "counter",
        "measure": "file-lines",
        "file": file,
        "item": item,
        "value": value,
        "limit": 10,
        "start": start,
        "end": end,
    }


def _sizes(
    head: list[dict[str, Any]], base: list[dict[str, Any]], lines: Any
) -> list[tuple[Any, ...]]:
    compare, origins = load("software-engineering", "compare", "origins")
    traced = origins.trace(*lines)
    judged = compare.sizes(
        compare.measured("python", head), compare.measured("python", base), traced
    )
    return [(f.file, f.standing) for f in judged]


def _numbered(prefix: str, count: int) -> list[str]:
    return [f"{prefix}_{n} = {n}" for n in range(count)]


def test_a_new_file_over_its_limit_is_new() -> None:
    lines = ({"a.py": _numbered("a", 12)}, {}, {})
    assert _sizes([_measure("a.py", None, 12, 1, 12)], [], lines) == [("a.py", "new")]


def test_a_file_over_its_limit_may_not_grow_and_may_shrink() -> None:
    old = _numbered("a", 15)
    grown = ({"a.py": [*old, "more = 1"]}, {"a.py": old}, {})
    base = [_measure("a.py", None, 15, 1, 15)]
    assert _sizes([_measure("a.py", None, 16, 1, 16)], base, grown) == [("a.py", "new")]
    shrunk = ({"a.py": old[:-2]}, {"a.py": old}, {})
    assert _sizes([_measure("a.py", None, 13, 1, 13)], base, shrunk) == [("a.py", "held")]


def test_a_file_split_passes_while_its_parts_exceed_no_more_than_it_did() -> None:
    """DEC-005 point 11: each part matched to the file most of its lines came from."""
    old = _numbered("a", 30)
    base = [_measure("big.py", None, 30, 1, 30)]
    split = ({"big.py": old[:16], "part.py": old[16:]}, {"big.py": old}, {})
    head = [_measure("big.py", None, 16, 1, 16), _measure("part.py", None, 14, 1, 14)]
    assert _sizes(head, base, split) == [("big.py", "held"), ("part.py", "held")]
    grew = ({"big.py": old[:16], "part.py": [*old[16:], *_numbered("b", 15)]}, {"big.py": old}, {})
    head = [_measure("big.py", None, 16, 1, 16), _measure("part.py", None, 29, 1, 29)]
    # part.py is now mostly new lines: an item of its own, and new.
    assert _sizes(head, base, grew) == [("big.py", "held"), ("part.py", "new")]


def test_a_renamed_function_is_matched_to_the_one_it_was() -> None:
    compare, origins = load("software-engineering", "compare", "origins")
    body = [f"    x_{n} = {n}" for n in range(12)]
    traced = origins.trace(
        {"a.py": ["def renamed():", *body]}, {"a.py": ["def original():", *body]}, {}
    )

    def item(name: str, value: int) -> dict[str, Any]:
        return {**_measure("a.py", name, value, 1, 13), "measure": "function-statements"}

    judged = compare.sizes(
        compare.measured("python", [item("renamed", 12)]),
        compare.measured("python", [item("original", 12)]),
        traced,
    )
    assert [f.standing for f in judged] == ["held"]


def test_the_floors_project_file_is_read_with_its_reasons() -> None:
    floor_file, floor_yaml = load("software-engineering", "floor_file", "floor_yaml")

    def read(text: str) -> Any:
        return floor_file.from_answer(floor_yaml.answer(text))

    floor = read(
        textwrap.dedent(
            """\
            schema_version: 1
            exclusions:
              - {bundle: python, paths: ["gen/**"], reason: generated}
            loosenings:
              - {bundle: python, tool: counter, setting: file-lines, reason: " "}
            bounds:
              - {bundle: python, seconds: 900}
            """
        )
    )
    assert floor.problem is None
    assert floor.exclusions[0].key == ("python", None, ("gen/**",))
    assert floor.reason_for(("python", "counter", "file-lines")).reason is None
    assert floor.bound_of("python") == 900
    assert floor_file.parse(None) == floor_file.Floor()
    assert "schema_version 2" in str(read("schema_version: 2\n").problem)
    assert "it is not a mapping" in str(read("").problem)
    assert "is not YAML" in str(read("exclusions: [\n").problem)
    dated = "schema_version: 1\nbounds:\n  - {bundle: python, seconds: 9, reason: 2026-12-02}\n"
    assert "`bounds[0].reason` is a date" in str(read(dated).problem)


def test_the_check_reads_the_floors_project_file_through_read_floor() -> None:
    """The check runs under the bare `python3`, so it hands the file's text to `pkit
    software-engineering read-floor` and reads its answer; a command that gives none leaves
    the file unreadable, with why."""
    (floor_file,) = load("software-engineering", "floor_file")
    given: list[tuple[list[str], str]] = []

    def answered(argv: list[str], **options: Any) -> subprocess.CompletedProcess[str]:
        given.append((argv, options["input"]))
        answer = json.dumps(
            {"floor": {"schema_version": 1, "bounds": [{"bundle": "python", "seconds": 9}]}}
        )
        return subprocess.CompletedProcess(argv, 0, answer, "")

    assert floor_file.parse("the file's text\n", run=answered).bound_of("python") == 9
    assert given == [
        (["pkit", "software-engineering", "read-floor", "--json"], "the file's text\n")
    ]

    def no_uv(argv: list[str], **_options: Any) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(argv, 127, "", "env: uv: No such file or directory\n")

    problem = str(floor_file.parse("schema_version: 1\n", run=no_uv).problem)
    assert problem.startswith(f"{FLOOR} cannot be read")
    assert problem.endswith("exited 127 without its answer: env: uv: No such file or directory")


# --- the check as a process -------------------------------------------------------------------


@pytest.fixture
def environment(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """An environment whose `bin/ruff` and `bin/python` are this interpreter's."""
    folder = tmp_path_factory.mktemp("environment")
    (folder / "bin").mkdir()
    (folder / "bin" / "ruff").symlink_to(Path(sys.executable).parent / "ruff")
    (folder / "bin" / "python").symlink_to(sys.executable)
    return folder


def _pyproject(**numbers: int) -> str:
    table = "".join(f"{name.replace('_', '-')} = {value}\n" for name, value in numbers.items())
    head = f'[tool.ruff]\nextend = "{RUFF_SETTINGS}"\n'
    return head + (f"\n[tool.software-engineering-python]\n{table}" if table else "")


def _project(
    make_adopter_repo: MakeAdopterRepo, files: dict[str, str], **numbers: int
) -> AdopterRepo:
    """An adopter with the Python capability, its base committed with `files` and a
    `pyproject.toml` that extends the bundle's settings and sets `numbers`."""
    repo = make_adopter_repo(capabilities=CAPABILITIES)
    repo.write({"pyproject.toml": _pyproject(**numbers), **files})
    repo.commit("base", files=None)
    return repo


def _check(repo: AdopterRepo, environment: Path) -> tuple[int, dict[str, Any]]:
    env = {**os.environ, "VIRTUAL_ENV": str(environment)}
    env.pop("PKIT_OFFLINE", None)
    proc = subprocess.run(
        [sys.executable, str(repo.root / SE_REL / "scripts" / "check.py"), "--json"],
        cwd=repo.root,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    try:
        return proc.returncode, json.loads(proc.stdout)
    except ValueError:
        pytest.fail(f"no document: {proc.stdout}\n{proc.stderr}")


def _judged(document: dict[str, Any], *rules: str) -> list[tuple[Any, ...]]:
    """Each of the bundles' findings and the check's facts on them, but those on a touched
    file no bundle covers."""
    return [
        (f["rule"], f["file"], f["standing"])
        for f in document["findings"]
        if f["rule"] != "uncovered" and (not rules or f["rule"] in rules)
    ]


def _lines(prefix: str, count: int) -> str:
    return "".join(f"{prefix}_{n} = {n}\n" for n in range(count))


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_finding_the_base_had_is_held_and_one_the_change_adds_is_new(
    make_adopter_repo: MakeAdopterRepo, environment: Path
) -> None:
    repo = _project(make_adopter_repo, {"src/a.py": "import os\n\nx = 1\n"})
    repo.write({"src/a.py": "import os\n\nx = 1\ny = 2\n"})
    code, document = _check(repo, environment)
    assert code == 0, [f for f in document["findings"] if f["standing"] == "new"]
    assert _judged(document, "F401") == [("F401", "src/a.py", "held")]
    assert document["bundles"][0]["base_files"] == ["src/a.py"]
    repo.write({"src/a.py": "import os\nimport sys\n\nx = 1\n"})
    code, document = _check(repo, environment)
    assert code == 1
    assert sorted(_judged(document, "F401")) == [
        ("F401", "src/a.py", "held"),
        ("F401", "src/a.py", "new"),
    ]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_file_over_its_limit_fails_where_it_is_new_or_grows_and_passes_where_it_shrinks(
    make_adopter_repo: MakeAdopterRepo, environment: Path
) -> None:
    repo = _project(make_adopter_repo, {"src/big.py": _lines("a", 6)}, file_lines=4)
    repo.write({"src/new.py": _lines("b", 5)})
    code, document = _check(repo, environment)
    assert code == 1
    assert _judged(document, "file-lines") == [("file-lines", "src/new.py", "new")]
    (finding,) = [f for f in document["findings"] if f["rule"] == "file-lines"]
    assert (finding["measure"], finding["limit"], finding["value"], finding["item"]) == (
        "file-lines",
        4,
        5,
        "src/new.py",
    )
    (repo.root / "src" / "new.py").unlink()
    repo.write({"src/big.py": _lines("a", 7)})
    code, document = _check(repo, environment)
    assert code == 1
    assert _judged(document, "file-lines") == [("file-lines", "src/big.py", "new")]
    repo.write({"src/big.py": _lines("a", 5)})
    code, document = _check(repo, environment)
    assert code == 0, [f for f in document["findings"] if f["standing"] == "new"]
    assert _judged(document, "file-lines") == [("file-lines", "src/big.py", "held")]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_moved_or_split_file_passes_and_code_copied_does_not(
    make_adopter_repo: MakeAdopterRepo, environment: Path
) -> None:
    old = "import os\n\n" + _lines("a", 8)
    repo = _project(make_adopter_repo, {"src/big.py": old}, file_lines=4)
    repo.git("mv", "src/big.py", "src/moved.py")
    code, document = _check(repo, environment)
    assert code == 0, [f for f in document["findings"] if f["standing"] == "new"]
    assert sorted(_judged(document, "F401", "file-lines")) == [
        ("F401", "src/moved.py", "held"),
        ("file-lines", "src/moved.py", "held"),
    ]
    # Split in two, each part over its limit by less than the whole was.
    repo.git("mv", "src/moved.py", "src/big.py")
    rest = "".join(_lines("a", 8).splitlines(keepends=True)[3:])
    repo.write({"src/big.py": "import os\n\n" + _lines("a", 3), "src/part.py": rest})
    code, document = _check(repo, environment)
    assert code == 0, [f for f in document["findings"] if f["standing"] == "new"]
    assert sorted(_judged(document, "file-lines")) == [
        ("file-lines", "src/big.py", "held"),
        ("file-lines", "src/part.py", "held"),
    ]
    # A copy leaves the original where it was, so its lines and findings are the change's.
    repo.git("checkout", "--", "src/big.py")
    (repo.root / "src" / "part.py").unlink()
    repo.write({"src/copy.py": old})
    code, document = _check(repo, environment)
    assert code == 1
    assert sorted(_judged(document, "F401", "file-lines")) == [
        ("F401", "src/copy.py", "new"),
        ("file-lines", "src/copy.py", "new"),
    ]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path", "uv_on_path")
def test_an_exclusion_and_an_exception_are_reported_with_their_reasons(
    make_adopter_repo: MakeAdopterRepo, environment: Path
) -> None:
    repo = _project(make_adopter_repo, {"src/a.py": "x = 1\n"})
    exclusion = {"bundle": "python", "paths": ["gen/**"], "reason": "generated by the parser"}
    repo.write(
        {
            FLOOR: _yaml({"schema_version": 1, "exclusions": [exclusion]}),
            "gen/parser.py": "import os\n",
            "src/a.py": "import os  # noqa: F401  # the plugin loader imports it\n\nx = 1\n",
        }
    )
    code, document = _check(repo, environment)
    assert code == 0, [f for f in document["findings"] if f["standing"] == "new"]
    assert sorted(_judged(document)) == [
        ("exception", "src/a.py", "reported"),
        ("excluded", "gen/parser.py", "reported"),
        ("exclusion", None, "reported"),
    ]
    # Without their reasons, both fail: the base had neither.
    repo.write(
        {
            FLOOR: _yaml({"schema_version": 1, "exclusions": [{**exclusion, "reason": ""}]}),
            "src/a.py": "import os  # noqa: F401\n\nx = 1\n",
        }
    )
    code, document = _check(repo, environment)
    assert code == 1
    assert ("no-reason", None, "new") in _judged(document)
    assert ("reason-missing", "src/a.py", "new") in _judged(document)


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path", "uv_on_path")
def test_a_loosened_number_needs_its_reason_and_is_reported_with_it(
    make_adopter_repo: MakeAdopterRepo, environment: Path
) -> None:
    repo = _project(make_adopter_repo, {"src/a.py": "x = 1\n"})
    repo.write({"pyproject.toml": _pyproject(file_lines=1200)})
    code, document = _check(repo, environment)
    assert code == 1
    assert _judged(document, "no-reason", "loosening") == [("no-reason", None, "new")]
    reason = {"bundle": "python", "tool": "counter", "setting": "file-lines", "reason": "parsers"}
    repo.write({FLOOR: _yaml({"schema_version": 1, "loosenings": [reason]})})
    code, document = _check(repo, environment)
    assert code == 0, [f for f in document["findings"] if f["standing"] == "new"]
    (reported,) = [f for f in document["findings"] if f["rule"] == "loosening"]
    assert reported["message"].endswith(": parsers")
    # A tightening asks for nothing.
    repo.write({"pyproject.toml": _pyproject(file_lines=800), FLOOR: "schema_version: 1\n"})
    code, document = _check(repo, environment)
    assert code == 0, [f for f in document["findings"] if f["standing"] == "new"]


def _bundles_bans() -> list[str]:
    """The entries of the bundle's own banned-api table, each as its line."""
    text = (Path(__file__).resolve().parent.parent / RUFF_SETTINGS).read_text(encoding="utf-8")
    table = text.split("[lint.flake8-tidy-imports.banned-api]\n", 1)[1]
    return [line for line in table.splitlines() if line.startswith('"')]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path", "uv_on_path")
def test_a_ban_the_projects_own_table_leaves_out_is_a_loosening_that_needs_its_reason(
    make_adopter_repo: MakeAdopterRepo, environment: Path
) -> None:
    """DEC-005 point 10: a project's banned-api table replaces the bundle's, so the check
    compares the bans in force with the bundle's, and a ban left out needs its reason."""
    repo = _project(make_adopter_repo, {"src/a.py": "x = 1\n"})
    own = '"os.system".msg = "run a process with subprocess."'
    kept = [ban for ban in _bundles_bans() if not ban.startswith('"runpy.run_path"')]
    table = "\n[tool.ruff.lint.flake8-tidy-imports.banned-api]\n" + "\n".join([own, *kept]) + "\n"
    repo.write({"pyproject.toml": _pyproject() + table})
    code, document = _check(repo, environment)
    assert code == 1
    (finding,) = [f for f in document["findings"] if f["standing"] == "new"]
    assert finding["rule"] == "no-reason"
    assert finding["message"].startswith("TID251[runpy.run_path] loosened")
    reason = {
        "bundle": "python",
        "tool": "ruff",
        "setting": "TID251[runpy.run_path]",
        "reason": "the task runner runs its recipes by path",
    }
    repo.write({FLOOR: _yaml({"schema_version": 1, "loosenings": [reason]})})
    code, document = _check(repo, environment)
    assert code == 0, [f for f in document["findings"] if f["standing"] == "new"]
    (reported,) = [f for f in document["findings"] if f["rule"] == "loosening"]
    assert reported["message"].endswith(": the task runner runs its recipes by path")
    # Restating every ban beside its own asks nothing.
    table = "\n[tool.ruff.lint.flake8-tidy-imports.banned-api]\n" + "\n".join(
        [own, *_bundles_bans()]
    )
    repo.write({"pyproject.toml": _pyproject() + table + "\n", FLOOR: "schema_version: 1\n"})
    code, document = _check(repo, environment)
    assert code == 0, [f for f in document["findings"] if f["standing"] == "new"]
    assert not [f for f in document["findings"] if f["rule"] == "loosening"]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path", "uv_on_path")
def test_a_per_file_loosening_the_base_had_is_held_when_the_environment_changes(
    make_adopter_repo: MakeAdopterRepo, environment: Path
) -> None:
    """DEC-005 point 8: the run on the base as it was reads the files the loosening reaches,
    not only the first of the base's, since ruff gives its settings for the files it reads."""
    ignores = '\n[tool.ruff.lint.per-file-ignores]\n"tests/*" = ["F401"]\n'
    files = {"src/a.py": "x = 1\n", "tests/test_a.py": "x = 1\n"}
    repo = make_adopter_repo(capabilities=CAPABILITIES)
    repo.write({"pyproject.toml": _pyproject() + ignores, **files})
    repo.commit("base", files=None)
    repo.write({"uv.lock": "version = 1\n"})
    code, document = _check(repo, environment)
    assert code == 0, [f for f in document["findings"] if f["standing"] == "new"]
    (loosening,) = [f for f in document["findings"] if f["rule"] == "loosening"]
    assert "F401" in loosening["message"] and "as at the base" in loosening["message"]
    # Turned off for a folder the base did not turn it off for, it fails.
    repo.write({"pyproject.toml": _pyproject() + ignores.replace("tests/*", "src/*")})
    code, document = _check(repo, environment)
    assert code == 1
    assert _judged(document, "no-reason", "loosening") == [("no-reason", None, "new")]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_number_the_change_misspells_or_gives_not_whole_fails(
    make_adopter_repo: MakeAdopterRepo, environment: Path
) -> None:
    """The base's copy holds the head's `pyproject.toml`, so a finding on it is read from
    the base as it was (DEC-001 point 9)."""
    repo = _project(make_adopter_repo, {"src/a.py": "x = 1\n"})
    repo.write({"pyproject.toml": _pyproject(file_line=3)})
    code, document = _check(repo, environment)
    assert code == 1
    assert _judged(document, "unknown-number") == [("unknown-number", "pyproject.toml", "new")]
    repo.write(
        {
            "pyproject.toml": _pyproject()
            + '\n[tool.software-engineering-python]\nfile-lines = "3"\n'
        }
    )
    code, document = _check(repo, environment)
    assert code == 1
    assert _judged(document, "unknown-number") == [("unknown-number", "pyproject.toml", "new")]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_number_the_base_already_misspelt_is_held(
    make_adopter_repo: MakeAdopterRepo, environment: Path
) -> None:
    """Held whether the change touches the `pyproject.toml` or not."""
    repo = _project(make_adopter_repo, {"src/a.py": "x = 1\n"}, file_line=3)
    repo.write({"src/a.py": "x = 2\n"})
    code, document = _check(repo, environment)
    assert code == 0, [f for f in document["findings"] if f["standing"] == "new"]
    assert _judged(document, "unknown-number") == [("unknown-number", "pyproject.toml", "held")]
    repo.write({"pyproject.toml": _pyproject(file_line=3, parameters=4)})
    code, document = _check(repo, environment)
    assert code == 0, [f for f in document["findings"] if f["standing"] == "new"]
    assert _judged(document, "unknown-number") == [("unknown-number", "pyproject.toml", "held")]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_the_check_started_as_pkit_starts_it_keeps_the_active_environment(
    make_adopter_repo: MakeAdopterRepo, environment: Path, uv_on_path: Path
) -> None:
    """`pkit software-engineering check` starts `check.py` by its path, through its shebang,
    and the check reads the floor's project file through `read-floor`, which uv runs. The
    check passes each bundle the environment the caller has active; one started through uv
    would pass uv's own (software-engineering-python DEC-001, "One environment, the
    project's")."""
    repo = _project(make_adopter_repo, {"src/a.py": "x = 1\n"})
    exclusion = {"bundle": "python", "paths": ["gen/**"], "reason": "generated by the parser"}
    repo.write(
        {
            FLOOR: _yaml({"schema_version": 1, "exclusions": [exclusion]}),
            "src/a.py": "import os\n\nx = 1\n",
        }
    )
    env = {**os.environ, "VIRTUAL_ENV": str(environment)}
    env.pop("PKIT_OFFLINE", None)
    proc = subprocess.run(
        ["pkit", "software-engineering", "check", "--json"],
        cwd=repo.root,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    try:
        document = json.loads(proc.stdout)
    except ValueError:
        pytest.fail(f"no document: {proc.stdout}\n{proc.stderr}")
    (run,) = document["bundles"]
    assert run["environment"] == str(environment) != str(uv_on_path)
    assert proc.returncode == 1
    assert sorted(_judged(document)) == [
        ("F401", "src/a.py", "new"),
        ("exclusion", None, "reported"),
    ]


def test_the_validator_warns_of_an_entry_of_the_floors_file_with_no_reason(tmp_path: Path) -> None:
    """DEC-005 point 9: a warning, never a failure, for each entry with no reason."""
    (validator,) = load("software-engineering", "check-settings.py")
    floor = tmp_path / FLOOR
    floor.parent.mkdir(parents=True)
    floor.write_text(
        _yaml(
            {
                "schema_version": 1,
                "exclusions": [{"bundle": "python", "paths": ["gen/**"], "reason": ""}],
                "loosenings": [
                    {"bundle": "python", "tool": "ruff", "setting": "B904", "reason": "why"}
                ],
            }
        ),
        encoding="utf-8",
    )
    (warning,) = validator.reason_findings(tmp_path)
    assert warning["severity"] == "warning"
    assert "gen/**" in warning["message"] and "no reason" in warning["message"]
    floor.write_text("{", encoding="utf-8")
    (unreadable,) = validator.reason_findings(tmp_path)
    assert "is not YAML" in unreadable["message"]


def test_a_loosening_the_base_had_with_no_reason_is_reported_and_a_new_one_fails() -> None:
    """DEC-005 point 8: a missing reason fails only where the change made it so."""
    judge, floor_file, report = load("software-engineering", "judge", "floor_file", "report")
    key = ("python", "ruff", "B904")
    empty = judge.Floors(floor_file.Floor(), floor_file.Floor())
    carried, new = report.Report(), report.Report()
    judge._report_loosenings(carried, {key: ["a.py"]}, empty, {key})
    judge._report_loosenings(new, {key: ["a.py"]}, empty, set())
    assert [(f.rule, f.standing) for f in carried.findings] == [("loosening", "reported")]
    assert [(f.rule, f.standing) for f in new.findings] == [("no-reason", "new")]
    # A reason the change removed fails, though the base had the loosening.
    reasoned = floor_file.Floor(loosenings=[floor_file.Loosening(*key, "why")])
    removed = report.Report()
    judge._report_loosenings(removed, {key: []}, judge.Floors(floor_file.Floor(), reasoned), {key})
    assert [(f.rule, f.standing) for f in removed.findings] == [("no-reason", "new")]
