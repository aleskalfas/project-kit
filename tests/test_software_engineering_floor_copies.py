"""The floor's check tells a copy from the code it copied (#3789; software-engineering
DEC-012).

A bundle reports each block of code alike other code as a copy finding, the same way at the
head and at the base, and the check gives each block its standing from where its lines came
at the base: a change fails on each copy it wrote or wrote into, and never on the code it
copied. For a capability's bundle that names a formatter, the base is read as the head's
formatter writes it, so a reflow the floor demands does not make an old copy new.

software-engineering-python's finder is a Task of its own, so the bundles here are stand-ins
on the real path, run by the backbone's means:

- **a project's bundle**, `project.copies`, which prints the copy findings its tree's
  `.copies/blocks.json` holds;
- **a capability's bundle with a formatter**: the adopter's copy of software-engineering-
  python's command, replaced by a script whose formatter splits `a = 1; b = 2` in two lines.
  Asked for the base formatted it prints the files so; asked for its copy findings alone it
  prints `.copies/blocks-formatted.json`'s; at a full run, `.copies/blocks.json`'s, with the
  forms of exception it lists. It logs each call's request.

The case table runs the check's `main` in this process; one test of each stand-in runs the
whole command as a process.
"""

from __future__ import annotations

import io
import json
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from ruamel.yaml import YAML

from project_kit import default_branch as db
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.in_process import InProcessPkit, load, route_pkit, run_main
from tests.software_engineering_floor_support import SE_REL, run_check

SE = Path(__file__).resolve().parent.parent / ".pkit" / "capabilities" / "software-engineering"
FILLER = "docs/pkit/fillers/pkit/code-checks/bundles.yaml"
FLOOR = ".pkit/capabilities/software-engineering/project/floor.yaml"
PYTHON_COMMAND = ".pkit/capabilities/software-engineering-python/scripts/check.py"
BLOCKS = ".copies/blocks.json"
FORMATTED_BLOCKS = ".copies/blocks-formatted.json"
BASIC = ("project-management", "software-engineering")
WITH_PYTHON = (*BASIC, "software-engineering-python")
PROCESS = (
    "the floor's check runs its bundles through `pkit connections run`, which starts the "
    "bundle's command as a process"
)

#: The project's stand-in: the copy findings its tree's blocks file holds.
PROJECT_STAND_IN = """\
import json, sys
from pathlib import Path
request = json.load(sys.stdin)
blocks = Path(request["tree"]) / ".copies" / "blocks.json"
found = json.loads(blocks.read_text()) if blocks.is_file() else {}
print(json.dumps({"findings": found.get("findings", [])}))
"""

#: A project's bundle that finds nothing.
QUIET = "import json, sys\nsys.stdin.read()\nprint(json.dumps({'findings': []}))\n"

#: The capability's stand-in; `{log}` is where it logs each request.
CAPABILITY_STAND_IN = """\
import json, re, sys
from pathlib import Path
request = json.load(sys.stdin)
tree, ask = Path(request["tree"]), request.get("ask")
with open({log!r}, "a") as log:
    logged = {{"ask": ask, "side": request["side"], "files": request["files"]}}
    log.write(json.dumps(logged) + "\\n")

def formatted(text):
    return re.sub(r"^(\\w+ = \\S+); (\\w+ = \\S+)$", r"\\1\\n\\2", text, flags=re.M)

def blocks(name):
    path = tree / ".copies" / name
    return json.loads(path.read_text()) if path.is_file() else {{}}

if ask == "formatted":
    texts = [(f, (tree / f).read_text()) for f in request["files"]]
    print(json.dumps({{"formatted": [
        {{"file": f, "text": formatted(t) if f.endswith(".py") else t}} for f, t in texts
    ]}}))
elif ask == "copies":
    print(json.dumps({{"findings": blocks("blocks-formatted.json").get("findings", [])}}))
else:
    settings = tree / "pyproject.toml"
    text = settings.read_text() if settings.is_file() else ""
    named = re.search(r'^copies = "(.+)"$', text, re.M)
    found = blocks(f"{{named.group(1)}}.json" if named else "blocks.json")
    answer = {{"findings": found.get("findings", []), "exceptions": found.get("exceptions", [])}}
    print(json.dumps(answer))
"""


@pytest.fixture(autouse=True)
def no_check_base_or_head(monkeypatch: pytest.MonkeyPatch) -> None:
    """A base or head a pipeline names must not decide what these repositories answer."""
    monkeypatch.delenv(db.CHECK_BASE_ENV, raising=False)
    monkeypatch.delenv(db.CHECK_HEAD_ENV, raising=False)


# --- the blocks and the stand-ins --------------------------------------------------------------


def _block(
    file: str, start: int, end: int, *alike: tuple[str, int, int], excepted: bool = False
) -> dict[str, Any]:
    """A copy finding on `file`'s lines `start` to `end`, each a line of code, alike the
    stretches `alike`, each a file and its first and last lines."""
    copy: dict[str, Any] = {
        "lines": list(range(start, end + 1)),
        "alike": [{"file": f, "start": s, "end": e} for f, s, e in alike],
    }
    if excepted:
        copy["excepted"] = True
    return {
        "tool": "copies",
        "rule": "duplicate-code",
        "file": file,
        "line": start,
        "message": "alike other code",
        "copy": copy,
    }


def _pair(one: tuple[str, int, int], other: tuple[str, int, int]) -> list[dict[str, Any]]:
    """Two blocks alike each other."""
    return [_block(*one, other), _block(*other, one)]


def _form(file: str, reason: str = "the parsers stay apart") -> dict[str, Any]:
    return {
        "tool": "copies",
        "file": file,
        "line": 1,
        "kind": "exception",
        "form": "copies: allow",
        "names": [],
        "reason": reason,
    }


def _blocks(findings: list[dict[str, Any]], exceptions: list[dict[str, Any]] | None = None) -> str:
    return json.dumps({"findings": findings, "exceptions": exceptions or []})


def _lines(prefix: str, count: int) -> str:
    return "".join(f"{prefix}_{n} = compute({n})\n" for n in range(count))


def _script(repo: AdopterRepo, path: str, body: str) -> None:
    script = repo.root / path
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text(f"#!{sys.executable}\n{body}", encoding="utf-8")
    script.chmod(0o755)


def _entry(bundle: str, covers: str, file: str) -> dict[str, Any]:
    return {
        "id": bundle,
        "covers": [covers],
        "tools": [{"name": bundle.split(".")[1], "reads": "program", "line": None}],
        "file": file,
        "query-contract": True,
        "bound": 60,
    }


def _project_bundles(repo: AdopterRepo, *more: dict[str, Any]) -> None:
    """The project's stand-in, `project.copies` over `**/*.py`, and the entries `more`."""
    _script(repo, "checks/copies.py", PROJECT_STAND_IN)
    _script(repo, "checks/quiet.py", QUIET)
    value = [_entry("project.copies", "**/*.py", "checks/copies.py"), *more]
    repo.write({FILLER: json.dumps({"schema_version": 1, "value": value})})


def _capability_stand_in(repo: AdopterRepo, log: Path) -> None:
    """software-engineering-python's command, in the adopter's copy, replaced by the
    capability's stand-in, which logs each request to `log`."""
    command = repo.root / PYTHON_COMMAND
    assert command.is_file() and not command.is_symlink(), "the install copies the command"
    _script(repo, PYTHON_COMMAND, CAPABILITY_STAND_IN.format(log=str(log)))


def _based(repo: AdopterRepo, files: Mapping[str, str]) -> AdopterRepo:
    """The install, the stand-ins and `files`, committed as the base."""
    repo.write(files)
    repo.commit("base", files=None)
    return repo


def _project(make_adopter_repo: MakeAdopterRepo, files: Mapping[str, str]) -> AdopterRepo:
    repo = make_adopter_repo(capabilities=BASIC)
    _project_bundles(repo)
    return _based(repo, files)


def _capability(
    make_adopter_repo: MakeAdopterRepo, log: Path, files: Mapping[str, str], *more: dict[str, Any]
) -> AdopterRepo:
    repo = make_adopter_repo(capabilities=WITH_PYTHON)
    _capability_stand_in(repo, log)
    if more:
        _project_bundles(repo, *more)
    return _based(repo, {"pyproject.toml": "[tool.ruff]\n", **files})


def _in_process(repo: AdopterRepo) -> dict[str, Any]:
    """The check's document, its `main` run in this process. The backbone's means runs in
    this process too, its standard input given as a file, and starts each bundle's command
    as a process."""
    script, backbone = load(repo.root / SE_REL / "scripts", "check.py", "backbone")
    pkit = InProcessPkit()

    def given(argv: Any, *, input: str | None = None, **options: Any) -> Any:
        return pkit(argv, stdin=None if input is None else io.StringIO(input), **options)

    with pytest.MonkeyPatch.context() as patched:
        route_pkit(patched, backbone, given)
        result = run_main(script, "--json", cwd=repo.root, env={"PKIT_OFFLINE": None})
    try:
        return json.loads(result.stdout)
    except ValueError:
        pytest.fail(f"no document: {result.stdout}\n{result.stderr}")


def _copies(document: dict[str, Any]) -> dict[tuple[str, int], str]:
    """Each copy finding reported, by its file and line, with its standing."""
    return {
        (f["file"], f["line"]): f["standing"]
        for f in document["findings"]
        if f["rule"] == "duplicate-code"
    }


def _no_answers(document: dict[str, Any]) -> list[str]:
    return [f["message"] for f in document["findings"] if f["rule"] == "no-answer"]


def _asks(log: Path) -> list[tuple[str, list[str]]]:
    """Each request beside the full run the capability's stand-in was given, in order."""
    entries = [json.loads(line) for line in log.read_text().splitlines()] if log.is_file() else []
    return [(e["ask"], e["files"]) for e in entries if e["ask"] is not None]


# --- 1. the schema carries the copy finding and the two requests -------------------------------


def test_the_schema_admits_a_copy_finding_and_the_two_requests() -> None:
    schema = json.loads((SE / "schemas" / "code-checks-bundles.schema.json").read_text())

    def errors(name: str, value: Any) -> list[Any]:
        form = {"$ref": f"#/$defs/{name}", "$defs": schema["$defs"]}
        return list(Draft202012Validator(form).iter_errors(value))

    copy = _block("a.py", 3, 5, ("b.py", 1, 3))
    answer = {"findings": [copy], "exceptions": []}
    excepted = {"findings": [_block("a.py", 3, 5, ("b.py", 1, 3), excepted=True)]}
    request = {"side": "base", "tree": "/t", "checkouts": [], "files": ["a.py"]}
    formatted = {"formatted": [{"file": "a.py", "text": "a = 1\n"}]}
    assert errors("answer", answer) == []
    assert errors("answer", excepted) == []
    assert errors("input", {**request, "ask": "formatted"}) == []
    assert errors("input", {**request, "ask": "copies"}) == []
    assert errors("input", {**request, "ask": "other"})
    assert errors("formatted-answer", formatted) == []
    no_lines = {**copy, "copy": {"alike": copy["copy"]["alike"]}}
    assert errors("answer", {"findings": [no_lines]})
    (contract,) = load("software-engineering", "contract")

    def envelope(document: Any) -> dict[str, Any]:
        return {"ending": "answered", "output": json.dumps(document)}

    read = contract.read_answer(envelope(answer), project=False)
    assert not isinstance(read, str), read
    assert (read.findings, [c.lines for c in read.copies]) == ([], [(3, 4, 5)])
    alone = contract.read_answer(envelope(excepted), project=False, ask="copies")
    assert not isinstance(alone, str) and alone.copies[0].excepted, alone
    assert isinstance(contract.read_answer(envelope({"findings": [no_lines]}), project=False), str)
    assert contract.read_formatted(envelope(formatted), ["a.py"]) == {"a.py": ["a = 1"]}
    assert isinstance(contract.read_formatted(envelope(formatted), ["a.py", "b.py"]), str)


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_projects_copy_finding_that_names_an_exception_is_no_answer(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    repo = _project(make_adopter_repo, {"a.py": _lines("a", 6), BLOCKS: _blocks([])})
    repo.write(
        {
            "b.py": _lines("a", 6),
            BLOCKS: _blocks([_block("b.py", 1, 6, ("a.py", 1, 6), excepted=True)]),
        }
    )
    code, document, _ = run_check(repo)
    assert code == 1
    (why,) = _no_answers(document)
    assert "at the head" in why and "excepted a copy" in why


# --- 2. each block's standing, from its lines' origins -----------------------------------------

S12 = _lines("s", 12)
HEADER = "import common\n"

#: DEC-012 point 5's cases, through the project's stand-in: the base's files and blocks, the
#: head's files and blocks, and each block's standing, by its file and line, none where it
#: carries no finding.
CASES: dict[
    str, tuple[dict[str, str], list[Any], dict[str, str | None], list[Any], dict[Any, str]]
] = {
    "a block copied into another file": (
        {"a.py": HEADER + S12},
        [],
        {"c.py": S12},
        _pair(("a.py", 2, 13), ("c.py", 1, 12)),
        {("c.py", 1): "new"},
    ),
    "a whole copy of code already copied": (
        {"a.py": HEADER + S12, "b.py": HEADER + S12},
        _pair(("a.py", 2, 13), ("b.py", 2, 13)),
        {"c.py": S12},
        [
            _block("a.py", 2, 13, ("b.py", 2, 13), ("c.py", 1, 12)),
            _block("b.py", 2, 13, ("a.py", 2, 13), ("c.py", 1, 12)),
            _block("c.py", 1, 12, ("a.py", 2, 13), ("b.py", 2, 13)),
        ],
        {("a.py", 2): "held", ("b.py", 2): "held", ("c.py", 1): "new"},
    ),
    "a part of code already copied": (
        {"a.py": HEADER + S12, "b.py": HEADER + S12},
        _pair(("a.py", 2, 13), ("b.py", 2, 13)),
        {"c.py": _lines("s", 9)},
        [
            _block("a.py", 2, 13, ("b.py", 2, 13), ("c.py", 1, 9)),
            _block("b.py", 2, 13, ("a.py", 2, 13), ("c.py", 1, 9)),
            _block("c.py", 1, 9, ("a.py", 2, 10), ("b.py", 2, 10)),
        ],
        {("a.py", 2): "held", ("b.py", 2): "held", ("c.py", 1): "new"},
    ),
    "a copy longer than the code already copied": (
        {"a.py": HEADER + S12 + _lines("t", 4), "b.py": HEADER + S12},
        _pair(("a.py", 2, 13), ("b.py", 2, 13)),
        {"c.py": S12 + _lines("t", 4)},
        [
            _block("a.py", 2, 17, ("b.py", 2, 13), ("c.py", 1, 16)),
            _block("b.py", 2, 13, ("a.py", 2, 13), ("c.py", 1, 12)),
            _block("c.py", 1, 16, ("a.py", 2, 17), ("b.py", 2, 13)),
        ],
        {("a.py", 2): "held", ("b.py", 2): "held", ("c.py", 1): "new"},
    ),
    "a copy longer than a shorter copy already there": (
        {"a.py": HEADER + _lines("s", 8) + _lines("t", 10), "b.py": HEADER + _lines("s", 8)},
        _pair(("a.py", 2, 9), ("b.py", 2, 9)),
        {"c.py": _lines("s", 8) + _lines("t", 10)},
        [
            _block("a.py", 2, 19, ("b.py", 2, 9), ("c.py", 1, 18)),
            _block("b.py", 2, 9, ("a.py", 2, 9), ("c.py", 1, 8)),
            _block("c.py", 1, 18, ("a.py", 2, 19), ("b.py", 2, 9)),
        ],
        {("b.py", 2): "held", ("c.py", 1): "new"},
    ),
    "code written into code already copied": (
        {"a.py": HEADER + S12 + "rest = 0\n", "b.py": HEADER + S12 + _lines("e", 8)},
        _pair(("a.py", 2, 13), ("b.py", 2, 13)),
        {"a.py": HEADER + S12 + _lines("e", 8) + "rest = 0\n"},
        _pair(("a.py", 2, 21), ("b.py", 2, 21)),
        {("a.py", 2): "new", ("b.py", 2): "held"},
    ),
    "the same lines added to both copies": (
        {"a.py": HEADER + S12, "b.py": HEADER + S12},
        _pair(("a.py", 2, 13), ("b.py", 2, 13)),
        {"a.py": HEADER + S12 + "guard()\n", "b.py": HEADER + S12 + "guard()\n"},
        _pair(("a.py", 2, 14), ("b.py", 2, 14)),
        {("a.py", 2): "new", ("b.py", 2): "new"},
    ),
    "a whole function whose body is also a stretch": (
        {"a.py": HEADER + "def f():\n" + _lines("    s", 10)},
        [],
        {"c.py": "def g():\n" + _lines("    s", 10)},
        [
            _block("a.py", 2, 12, ("c.py", 1, 11), ("c.py", 2, 11)),
            _block("c.py", 1, 11, ("a.py", 2, 12), ("a.py", 3, 12)),
        ],
        {("c.py", 1): "new"},
    ),
    "two blocks written alike": (
        {"a.py": HEADER},
        [],
        {"c.py": _lines("n", 10), "d.py": _lines("n", 10)},
        _pair(("c.py", 1, 10), ("d.py", 1, 10)),
        {("c.py", 1): "new", ("d.py", 1): "new"},
    ),
    "code already copied, moved and lightly edited": (
        {"a.py": HEADER + S12, "b.py": HEADER + S12},
        _pair(("a.py", 2, 13), ("b.py", 2, 13)),
        {"a.py": None, "e.py": HEADER + S12.replace("s_5 = compute(5)", "s_5 = compute(50)")},
        _pair(("e.py", 2, 13), ("b.py", 2, 13)),
        {("e.py", 2): "held", ("b.py", 2): "held"},
    ),
    "code already copied, rewritten in most of its lines": (
        {"a.py": HEADER + S12, "b.py": HEADER + S12},
        _pair(("a.py", 2, 13), ("b.py", 2, 13)),
        {"a.py": HEADER + _lines("r", 10) + "s_10 = compute(10)\ns_11 = compute(11)\n"},
        _pair(("a.py", 2, 13), ("b.py", 2, 13)),
        {("a.py", 2): "new", ("b.py", 2): "held"},
    ),
    "a near copy made exact": (
        {"a.py": HEADER + _lines("s", 10), "b.py": HEADER + _lines("s", 9) + "s_9 = other(9)\n"},
        [],
        {"b.py": HEADER + _lines("s", 10)},
        _pair(("a.py", 2, 11), ("b.py", 2, 11)),
        {("b.py", 2): "new"},
    ),
    "a near copy made exact by lengthening a copy already there": (
        {"a.py": HEADER + _lines("s", 10), "b.py": HEADER + _lines("s", 8) + "s_8 = other(8)\n"},
        _pair(("a.py", 2, 9), ("b.py", 2, 9)),
        {"b.py": HEADER + _lines("s", 9)},
        _pair(("a.py", 2, 10), ("b.py", 2, 10)),
        {("a.py", 2): "held", ("b.py", 2): "new"},
    ),
}


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
@pytest.mark.parametrize("case", sorted(CASES))
def test_each_copy_takes_its_standing_from_its_lines_origins(
    make_adopter_repo: MakeAdopterRepo, case: str
) -> None:
    base, at_base, head, at_head, standings = CASES[case]
    repo = _project(make_adopter_repo, {**base, BLOCKS: _blocks(at_base)})
    repo.write({**head, BLOCKS: _blocks(at_head)})
    document = _in_process(repo)
    assert _no_answers(document) == []
    assert _copies(document) == standings


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_copy_the_change_excepts_carries_no_finding_and_its_exception_is_reported(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path
) -> None:
    log = tmp_path / "asks.log"
    repo = _capability(make_adopter_repo, log, {"a.py": HEADER + S12, BLOCKS: _blocks([])})
    copies = [
        _block("a.py", 2, 13, ("c.py", 1, 12)),
        _block("c.py", 1, 12, ("a.py", 2, 13), excepted=True),
    ]
    repo.write({"c.py": S12, BLOCKS: _blocks(copies, [_form("c.py")])})
    document = _in_process(repo)
    assert _no_answers(document) == []
    assert _copies(document) == {}
    exceptions = [
        (f["file"], f["message"]) for f in document["findings"] if f["rule"] == "exception"
    ]
    assert exceptions == [("c.py", "`# copies: allow`: the parsers stay apart")]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_change_to_the_environment_holds_what_it_newly_finds_in_old_code(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path
) -> None:
    log = tmp_path / "asks.log"
    smaller = _blocks(_pair(("a.py", 2, 7), ("b.py", 2, 7)))
    files = {"a.py": HEADER + S12, "b.py": HEADER + _lines("s", 6), BLOCKS: _blocks([])}
    repo = _capability(make_adopter_repo, log, {**files, ".copies/smaller.json": smaller})
    repo.write({"pyproject.toml": '[tool.ruff]\ncopies = "smaller"\n'})
    document = _in_process(repo)
    assert _no_answers(document) == []
    assert _copies(document) == {("a.py", 2): "held", ("b.py", 2): "held"}
    assert [ask for ask, _ in _asks(log)] == ["formatted"]


# --- 3. the base as the head's formatter writes it ---------------------------------------------

#: Six lines the stand-in's formatter splits in two each, and the twelve it writes.
UNFORMATTED = "".join(f"u_{n} = {n}; w_{n} = {n}\n" for n in range(6))
FORMATTED = "".join(f"u_{n} = {n}\nw_{n} = {n}\n" for n in range(6))


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_an_old_copy_the_formatter_reflows_stays_held(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path
) -> None:
    log = tmp_path / "asks.log"
    base = {
        "a.py": "z = 0\n" + UNFORMATTED,
        "b.py": UNFORMATTED,
        BLOCKS: _blocks(_pair(("a.py", 2, 7), ("b.py", 1, 6))),
        FORMATTED_BLOCKS: _blocks(_pair(("a.py", 2, 13), ("b.py", 1, 6))),
    }
    repo = _capability(make_adopter_repo, log, base)
    repo.write(
        {"a.py": "z = 1\n" + FORMATTED, BLOCKS: _blocks(_pair(("a.py", 2, 13), ("b.py", 1, 6)))}
    )
    document = _in_process(repo)
    assert _no_answers(document) == []
    assert _copies(document) == {("a.py", 2): "held", ("b.py", 1): "held"}
    assert _asks(log) == [("formatted", ["a.py"]), ("copies", ["a.py"])]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_the_formatter_is_asked_for_every_touched_base_file_and_moved_lines_keep_their_origins(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path
) -> None:
    log = tmp_path / "asks.log"
    moved = _lines("m", 6)
    notes = _entry("project.notes", "**/*.txt", "checks/quiet.py")
    base = {
        "a.py": "p = 1; q = 2\n",
        "c.py": moved,
        "notes.txt": "intro\n" + moved + "outro\n",
        BLOCKS: _blocks([]),
        FORMATTED_BLOCKS: _blocks([]),
    }
    repo = _capability(make_adopter_repo, log, base, notes)
    repo.write(
        {
            "a.py": "p = 1\nq = 2\n" + moved,
            "notes.txt": "intro\noutro\n",
            BLOCKS: _blocks(_pair(("a.py", 3, 8), ("c.py", 1, 6))),
        }
    )
    document = _in_process(repo)
    assert _no_answers(document) == []
    assert _asks(log)[0] == ("formatted", ["a.py", "notes.txt"])
    assert [ask for ask, _ in _asks(log)] == ["formatted", "copies"]
    assert _copies(document) == {}


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_file_the_overlay_replaced_keeps_its_base_text_in_the_re_trace(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path
) -> None:
    log = tmp_path / "asks.log"
    settings = _entry("project.settings", "**/*.toml", "checks/quiet.py")
    base = {
        "a.py": UNFORMATTED,
        "b.py": UNFORMATTED,
        BLOCKS: _blocks(_pair(("a.py", 1, 6), ("b.py", 1, 6))),
        FORMATTED_BLOCKS: _blocks(_pair(("a.py", 1, 12), ("b.py", 1, 12))),
    }
    repo = _capability(make_adopter_repo, log, base, settings)
    repo.write(
        {
            "pyproject.toml": "[tool.ruff]\nline-length = 88\n",
            "a.py": FORMATTED,
            "b.py": FORMATTED,
            BLOCKS: _blocks(_pair(("a.py", 1, 12), ("b.py", 1, 12))),
        }
    )
    document = _in_process(repo)
    assert _no_answers(document) == []
    (formatted, _copies_alone) = _asks(log)
    assert formatted[0] == "formatted" and "pyproject.toml" not in formatted[1]
    assert {"a.py", "b.py"} <= set(formatted[1])
    assert _copies(document) == {("a.py", 1): "held", ("b.py", 1): "held"}


# --- 4. the issue's further cases -------------------------------------------------------------


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_copy_placed_above_its_original_in_the_same_file_fails_on_the_copy(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    body = _lines("    s", 10)
    tail = "\nvalue = f()\nprint(value)\n"
    repo = _project(
        make_adopter_repo, {"a.py": HEADER + "def f():\n" + body + tail, BLOCKS: _blocks([])}
    )
    repo.write(
        {
            "a.py": HEADER + "def g():\n" + body + "def f():\n" + body + tail,
            BLOCKS: _blocks(_pair(("a.py", 3, 12), ("a.py", 14, 23))),
        }
    )
    document = _in_process(repo)
    assert _copies(document) == {("a.py", 3): "new"}


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_lines_moved_and_copied_fail_once(make_adopter_repo: MakeAdopterRepo) -> None:
    moved = _lines("m", 10)
    repo = _project(make_adopter_repo, {"a.py": HEADER + moved + "rest = 0\n", BLOCKS: _blocks([])})
    repo.write(
        {
            "a.py": HEADER + "rest = 0\n",
            "b.py": moved,
            "c.py": moved,
            BLOCKS: _blocks(_pair(("b.py", 1, 10), ("c.py", 1, 10))),
        }
    )
    document = _in_process(repo)
    assert list(_copies(document).values()) == ["new"]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path", "uv_on_path")
def test_a_block_in_an_excluded_or_unreached_file_carries_no_finding_and_gives_its_twin_standing(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    """The change copies code into a file left out of the bundle, one left out of the tool,
    and one a capability owns, and edits a line of each original. Each copy carries no
    finding, and still makes its original the code copied: without it, the original's
    edited line would make it new. It runs as a process, since the check reads the floor's
    project file through `read-floor`, a command whose standard input the in-process start
    does not give."""
    owned = ".pkit/capabilities/software-engineering/README.md"
    exclusions = [
        {"bundle": "project.copies", "paths": ["gen/**"], "reason": "generated"},
        {"bundle": "project.copies", "tool": "copies", "paths": ["vendor/**"], "reason": "theirs"},
    ]
    text = io.StringIO()
    YAML(typ="safe", pure=True).dump({"schema_version": 1, "exclusions": exclusions}, text)
    originals = {"b.py": HEADER + S12, "c.py": HEADER + S12, "d.py": HEADER + S12}
    repo = _project(make_adopter_repo, {**originals, FLOOR: text.getvalue(), BLOCKS: _blocks([])})
    readme = (repo.root / owned).read_text(encoding="utf-8")
    start = len(readme.splitlines()) + 1
    copies = {"gen/a.py": (1, "b.py"), "vendor/a.py": (1, "c.py"), owned: (start, "d.py")}
    at_head = [
        block
        for path, (first, original) in copies.items()
        for block in _pair((path, first, first + 11), (original, 2, 13))
    ]
    edited = HEADER + S12.replace("s_5 = compute(5)", "s_5 = compute(50)")
    repo.write(
        {
            "gen/a.py": S12,
            "vendor/a.py": S12,
            owned: readme + S12,
            **{original: edited for original in originals},
            BLOCKS: _blocks(at_head),
        }
    )
    code, document, _ = run_check(repo)
    assert code == 0, [f for f in document["findings"] if f["standing"] == "new"]
    assert _copies(document) == {}
    excluded = {(f["file"], f["rule"]) for f in document["findings"] if f["rule"] == "excluded"}
    assert excluded == {("gen/a.py", "excluded"), ("vendor/a.py", "excluded")}


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_a_formatter_that_leaves_the_base_as_it_stands_runs_nothing_more(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path
) -> None:
    log = tmp_path / "asks.log"
    repo = _capability(make_adopter_repo, log, {"a.py": HEADER + S12, BLOCKS: _blocks([])})
    copied = _pair(("a.py", 2, 13), ("c.py", 1, 12))
    repo.write({"a.py": HEADER + S12 + "tail = 0\n", "c.py": S12, BLOCKS: _blocks(copied)})
    document = _in_process(repo)
    assert _copies(document) == {("c.py", 1): "new"}
    assert _asks(log) == [("formatted", ["a.py"])]


# --- 5. an excepted copy, in each answer the record gives it ----------------------------------


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_an_excepted_copy_in_a_file_the_change_did_not_touch_is_reported_with_its_reason(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path
) -> None:
    log = tmp_path / "asks.log"
    x10 = _lines("x", 10)
    at_base = [
        _block("a.py", 1, 10, ("b.py", 1, 10), excepted=True),
        _block("b.py", 1, 10, ("a.py", 1, 10)),
    ]
    files = {"a.py": x10, "b.py": x10, BLOCKS: _blocks(at_base, [_form("a.py")])}
    repo = _capability(make_adopter_repo, log, files)
    at_head = [
        _block("a.py", 1, 10, ("b.py", 1, 10), ("c.py", 1, 10), excepted=True),
        _block("b.py", 1, 10, ("a.py", 1, 10), ("c.py", 1, 10)),
        _block("c.py", 1, 10, ("a.py", 1, 10), ("b.py", 1, 10)),
    ]
    repo.write({"c.py": x10, BLOCKS: _blocks(at_head, [_form("a.py")])})
    document = _in_process(repo)
    assert _no_answers(document) == []
    assert _copies(document) == {("b.py", 1): "held", ("c.py", 1): "new"}
    exceptions = [
        (f["file"], f["standing"]) for f in document["findings"] if f["rule"] == "exception"
    ]
    assert exceptions == [("a.py", "reported")]


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_an_excepted_copy_at_the_base_where_the_formatter_reflows_its_twin_keeps_it_held(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path
) -> None:
    log = tmp_path / "asks.log"
    base = {
        "a.py": "z = 0\n" + UNFORMATTED,
        "e.py": UNFORMATTED,
        BLOCKS: _blocks(
            [
                _block("a.py", 2, 7, ("e.py", 1, 6)),
                _block("e.py", 1, 6, ("a.py", 2, 7), excepted=True),
            ],
            [_form("e.py")],
        ),
        FORMATTED_BLOCKS: _blocks(
            [
                _block("a.py", 2, 13, ("e.py", 1, 6)),
                _block("e.py", 1, 6, ("a.py", 2, 13), excepted=True),
            ]
        ),
    }
    repo = _capability(make_adopter_repo, log, base)
    at_head = [
        _block("a.py", 2, 13, ("e.py", 1, 6)),
        _block("e.py", 1, 6, ("a.py", 2, 13), excepted=True),
    ]
    repo.write({"a.py": "z = 1\n" + FORMATTED, BLOCKS: _blocks(at_head, [_form("e.py")])})
    document = _in_process(repo)
    assert [ask for ask, _ in _asks(log)] == ["formatted", "copies"]
    assert _no_answers(document) == []
    assert _copies(document) == {("a.py", 2): "held"}


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_an_excepted_copy_the_heads_answer_lists_no_form_for_is_no_answer(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path
) -> None:
    log = tmp_path / "asks.log"
    repo = _capability(make_adopter_repo, log, {"a.py": S12, BLOCKS: _blocks([])})
    copies = [
        _block("a.py", 1, 12, ("c.py", 1, 12)),
        _block("c.py", 1, 12, ("a.py", 1, 12), excepted=True),
    ]
    repo.write({"c.py": S12, BLOCKS: _blocks(copies)})
    code, document, _ = run_check(repo)
    assert code == 1
    (why,) = _no_answers(document)
    assert why.startswith("its command gave no answer at the head: it excepted the copy at c.py:1")


@pytest.mark.process(PROCESS)
@pytest.mark.usefixtures("pkit_on_path")
def test_an_excepted_copys_form_is_reported_wherever_its_file_lies(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path
) -> None:
    """Judgement call 18: the form excepting a copy in a file the floor's reach leaves out is
    reported all the same, while that copy's own finding is dropped."""
    log = tmp_path / "asks.log"
    owned = ".pkit/capabilities/software-engineering/scripts/check.py"
    repo = _capability(make_adopter_repo, log, {"a.py": S12, BLOCKS: _blocks([])})
    copies = [
        _block(owned, 1, 12, ("a.py", 1, 12), excepted=True),
        _block("a.py", 1, 12, (owned, 1, 12)),
    ]
    repo.write({"a.py": S12 + "tail = 0\n", BLOCKS: _blocks(copies, [_form(owned)])})
    document = _in_process(repo)
    assert _no_answers(document) == []
    exceptions = [f["file"] for f in document["findings"] if f["rule"] == "exception"]
    assert exceptions == [owned]
    assert _copies(document) == {}
