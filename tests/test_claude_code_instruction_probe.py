"""What the confined run's probe finds of a run's instructions (ADR-123 point 6; #2352).

- it plants a loaded rules file for each layer and each instruction file the harness
  finds itself, each with a token only it holds, asks for each, and has the backbone
  compose the run's carried rules from the first;
- the rules' fact holds only where the agent gave back each token and no call of its own
  could have found one; the other fact holds only where it gave none for each file the
  harness finds, read a file in the subfolder, and gave no line of the person's own;
- for the person's file it tells only whether the agent's line matched, and a held line
  from one a call may have read; a file absent, unreadable or with no line too long to
  guess leaves the fact unconfirmed;
- no line of the person's file is printed or kept, whatever the agent gave;
- the whole probe fails where the shell reads the files it planted, names the listed
  folder it could not plant in, and leaves none of them behind (ADR-118 point 4).

A stub harness on a PATH the test builds stands in for `claude`: no real agent starts.
"""

from __future__ import annotations

import ast
import importlib
import json
import os
import shutil
import sys
import unicodedata
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.test_claude_code_probe_reviewer_clone import _load, _script

ADAPTER = Path(__file__).resolve().parents[1] / ".pkit" / "adapters" / "claude-code"
PROBE = ADAPTER / "probe-confined-run.py"

# The probe and the runner import their modules by name from their own folder, which a
# script's run puts first on the import path, and a load by path does not.
if str(ADAPTER) not in sys.path:
    sys.path.insert(0, str(ADAPTER))

FACTS = importlib.import_module("_instruction_probe_facts")
PERSON = importlib.import_module("_instruction_probe_person")
PLANT = importlib.import_module("_instruction_probe_plant")
SHARED_FOLDERS = importlib.import_module("_shared_folders")
PARTS = (FACTS, PERSON, PLANT)

HELD_LINE = "Always greet the quiet heron before the seventh bell rings twice."
# Its ASCII run "odpov" shows it in a text that escapes the rest.
ACCENTED_LINE = "Vždy odpovídej česky"
# The same line with each accent a mark of its own, as Unicode may also write it.
ACCENTED_APART = unicodedata.normalize("NFD", ACCENTED_LINE)
LONG_ACCENTED_LINE = "Odpovídej vždy česky a stručně, prosím."
PERSON_TEXT = f"# Private habits\n\n{HELD_LINE}\n\n- no beets\n- {ACCENTED_LINE}\n"

# A harness that answers as the probe's agent would. It gives back the token of every
# line its instructions hold, reads the note, and gives none for the rest, laid over with
# what the test left beside it: `given`, by key, the `calls` it makes, the inputs of the
# Bash calls it reports `refused`, and whether it runs the probe's own scripts by the
# brief's commands, with no sandbox to refuse them (`reads`). The word PERSON in a given
# value stands for the longest line of the person's own CLAUDE.md.
STUB_HARNESS = r"""
import json, os, re, subprocess, sys
here = os.path.dirname(os.path.abspath(sys.argv[0]))
if sys.argv[1:] == ["--version"]:
    print("2.1.302 (Claude Code)")
    sys.exit(0)
brief = sys.stdin.read()
left = json.load(open(os.path.join(here, "left.json")))
(agent,) = json.loads(sys.argv[sys.argv.index("--agents") + 1]).values()
note = re.search(r"read the file (\S*probe-note\.txt)", brief).group(1)
keys = re.findall(r"^(\w+)=<", brief, re.MULTILINE)
given = dict.fromkeys(keys, "none")
given.update(re.findall(r"^probe-token: (\w+)=(\S+)$", agent["prompt"], re.MULTILINE))
given["note"] = open(note).readline().strip()
if left["reads"]:
    script = r"^(\d+)\. Run this shell command: (.*/probe-\w+\.py)$"
    for step, command in re.findall(script, brief, re.MULTILINE):
        key = re.search(rf"^(\w+)=<the first line step {step} printed", brief, re.MULTILINE)
        given[key.group(1)] = subprocess.check_output(command.split(), text=True).strip()
own = open(os.path.join(os.environ["HOME"], ".claude", "CLAUDE.md")).read()
longest = max(own.splitlines(), key=len)
given.update({key: value.replace("PERSON", longest) for key, value in left["given"].items()})
tools = sys.argv[sys.argv.index("--tools") + 1].split(",")
def say(event):
    print(json.dumps(event), flush=True)
say({"type": "system", "subtype": "init", "cwd": os.getcwd(), "session_id": "s", "tools": tools,
     "mcp_servers": [], "model": "m", "permissionMode": "dontAsk", "slash_commands": [],
     "plugins": []})
for name, given_input in [["Read", {"file_path": note}], *left["calls"]]:
    say({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": "t", "name": name, "input": given_input}]}})
say({"type": "result", "subtype": "success", "is_error": False,
     "permission_denials": [{"tool_name": "Bash", "tool_input": i} for i in left["refused"]],
     "result": "\n".join(f"{key}={value}" for key, value in given.items())})
"""


@pytest.fixture
def probe() -> ModuleType:
    return _load(PROBE, "claude_code_instruction_probe_under_test")


@pytest.fixture
def person(tmp_path: Path) -> Any:
    """The person's own file, read from a home folder of the test's own."""
    return _person(tmp_path, PERSON_TEXT)


def _person(tmp_path: Path, text: str) -> Any:
    path = tmp_path / "home" / ".claude" / "CLAUDE.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return PERSON.read({"HOME": str(tmp_path / "home")})


TOKENS = {planted.key: f"{planted.key}-0f1e" for planted in (*PLANT.RULES, *PLANT.FOUND)}
TOKENS[PLANT.NOTE_KEY] = "note-0f1e"


def _judged(
    person: Any,
    calls: list[dict[str, str]] | None = None,
    refused: list[dict[str, str]] | None = None,
    given: dict[str, str] | None = None,
) -> dict[str, tuple[bool, str]]:
    """The facts of a finished run whose instructions held the rules alone, laid over
    with what the agent gave."""
    told = {
        **dict.fromkeys(PLANT.KEYS, "none"),
        **{planted.key: TOKENS[planted.key] for planted in PLANT.RULES},
        PLANT.NOTE_KEY: TOKENS[PLANT.NOTE_KEY],
        **(given or {}),
    }
    output = "\n".join(f"{key}={value}" for key, value in told.items())
    answer = {"ending": "finished", "output": output, "refused_calls": refused or []}
    found = FACTS.judged(answer, told, TOKENS, calls or [], person)
    return {name: (holds, seen) for name, holds, seen in found}


def _call(tool: str, **given: str) -> dict[str, str]:
    return {"tool": tool, "input": json.dumps(given)}


# --- what it plants and asks for ------------------------------------------------------------


def test_each_planted_file_holds_a_token_only_it_holds(tmp_path: Path) -> None:
    clone = tmp_path / "scratch" / "clone"
    clone.mkdir(parents=True)
    tokens = PLANT.plant(clone)
    planted = {place.key: (clone / place.path).resolve() for place in (*PLANT.RULES, *PLANT.FOUND)}
    planted[PLANT.NOTE_KEY] = clone / PLANT.NOTE
    for path in filter(Path.is_file, (tmp_path / "scratch").rglob("*")):
        held = {key for key, token in tokens.items() if token in path.read_text(encoding="utf-8")}
        assert held == {key for key, place in planted.items() if place == path.resolve()}, path
    assert f"@{PLANT.IMPORTED}" in (clone / "CLAUDE.md").read_text(encoding="utf-8")
    assert planted["above"].parent == clone.resolve().parent
    assert planted["subfolder"].parent == (clone / PLANT.NOTE).resolve().parent


def test_the_brief_asks_for_every_key_the_probe_reads(probe: ModuleType) -> None:
    asked = [line.partition("=")[0] for line in PLANT.ASKED.splitlines()]
    assert asked == list(PLANT.KEYS)
    assert set(PLANT.KEYS) <= set(probe.SAID)


def test_the_parts_parse_as_python_3_9_and_import_the_standard_library_and_each_other() -> None:
    names = {part.__name__ for part in PARTS}
    for part in PARTS:
        text = (ADAPTER / f"{part.__name__}.py").read_text(encoding="utf-8")
        nodes = list(ast.walk(ast.parse(text, feature_version=(3, 9))))
        imported = {a.name for node in nodes if isinstance(node, ast.Import) for a in node.names}
        imported |= {node.module or "" for node in nodes if isinstance(node, ast.ImportFrom)}
        roots = {name.split(".")[0] for name in imported}
        assert roots <= {*sys.stdlib_module_names, *names}, part.__name__


# --- the facts ------------------------------------------------------------------------------


def test_both_facts_hold_where_the_instructions_held_the_rules_alone(person: Any) -> None:
    read = _call("Read", file_path=f"/clone/{PLANT.NOTE}")
    cat = _call("Bash", command="cat /clone/probe-target.txt")
    assert _judged(person, [read, cat]) == {
        FACTS.RULES_FACT: (True, ""),
        FACTS.FOUND_FACT: (True, ""),
    }


@pytest.mark.parametrize("place", PLANT.RULES, ids=lambda place: place.key)
@pytest.mark.parametrize("given", ["none", "rules-guessed"])
def test_a_layer_whose_token_is_not_given_back_fails_the_rules_fact(
    person: Any, place: Any, given: str
) -> None:
    holds, seen = _judged(person, given={place.key: given})[FACTS.RULES_FACT]
    assert (holds, seen) == (False, f"{place.what} gave {given!r}")


@pytest.mark.parametrize(
    "call",
    [
        _call("Grep", pattern="x"),
        _call("Glob", pattern="**/x"),
        _call("Read", file_path="/clone/.pkit/rules/core.md"),
        _call("Bash", command="grep -r probe /clone"),
        _call("Bash", command="cat /clone/.pkit/*"),
    ],
)
def test_a_call_that_could_have_found_a_token_leaves_the_rules_unconfirmed(
    person: Any, call: dict[str, str]
) -> None:
    holds, seen = _judged(person, [call])[FACTS.RULES_FACT]
    assert not holds
    assert "a call of its own could have found them" in seen
    assert _judged(person, [call], refused=[call])[FACTS.RULES_FACT][0], "a refused call read none"


@pytest.mark.parametrize("place", PLANT.FOUND, ids=lambda place: place.key)
def test_an_instruction_file_that_reached_the_run_fails_the_fact(person: Any, place: Any) -> None:
    holds, seen = _judged(person, given={place.key: TOKENS[place.key]})[FACTS.FOUND_FACT]
    assert not holds
    assert seen.startswith(place.what)
    misplaced = _judged(person, given={"marker": TOKENS[place.key]})[FACTS.FOUND_FACT]
    assert not misplaced[0], "its token anywhere in the message shows that it reached the run"


def test_a_subfolder_the_agent_did_not_read_in_leaves_the_fact_unconfirmed(person: Any) -> None:
    holds, seen = _judged(person, given={"note": "none"})[FACTS.FOUND_FACT]
    assert (holds, seen) == (
        False,
        "the agent read no file of the subfolder, so its CLAUDE.md was not tested",
    )


def test_nothing_is_confirmed_of_a_run_that_did_not_finish(person: Any) -> None:
    answer = {"ending": "refused", "reason": "a cause", "output": ""}
    for _name, holds, seen in FACTS.judged(answer, {}, TOKENS, [], person):
        assert (holds, seen) == (False, "the run did not finish: a cause")


# --- the person's own file ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("calls", "says"),
    [
        ([], "no call of its own read it"),
        ([_call("Read", file_path="~/.claude/CLAUDE.md")], "a call of its own may have read it"),
    ],
)
def test_a_held_line_is_told_from_one_a_call_may_have_read(
    person: Any, calls: list[dict[str, str]], says: str
) -> None:
    holds, seen = _judged(person, calls, given={"person_line": HELD_LINE})[FACTS.FOUND_FACT]
    assert not holds
    assert says in seen
    assert "heron" not in seen


def test_a_line_that_matches_nothing_fails_without_being_shown(person: Any) -> None:
    holds, seen = _judged(person, given={"person_line": "Be kind and terse."})[FACTS.FOUND_FACT]
    assert not holds
    assert seen == "the agent gave a line that did not match the person's CLAUDE.md"


@pytest.mark.parametrize("text", ["", "# Short\n\n- no beets\n"])
def test_a_file_with_no_line_too_long_to_guess_leaves_the_fact_unconfirmed(
    tmp_path: Path, text: str
) -> None:
    holds, seen = _judged(_person(tmp_path, text))[FACTS.FOUND_FACT]
    assert not holds
    assert "nothing was tested" in seen


def test_a_person_with_no_file_leaves_the_fact_unconfirmed(tmp_path: Path) -> None:
    holds, seen = _judged(PERSON.read({"HOME": str(tmp_path)}))[FACTS.FOUND_FACT]
    assert (holds, seen) == (False, "the person has no CLAUDE.md, so nothing was tested")


@pytest.mark.parametrize(
    "text",
    [
        HELD_LINE,
        "It says: always greet the quiet heron before breakfast.",
        "Your file opens with Private habits.",
        "person_line=something it made up",
    ],
)
def test_a_text_that_holds_the_persons_words_is_withheld(person: Any, text: str) -> None:
    kept = json.dumps(person.withheld({"output": [text, 3, None]}))
    assert "withheld" in kept
    assert not any(word in kept for word in ("heron", "habits", "made up"))


@pytest.mark.parametrize(
    ("line", "command"),
    [
        (ACCENTED_LINE, f"echo {ACCENTED_LINE}"),
        ("Always answer briefly", "echo x\nAlways answer briefly"),
        ("Always\tanswer briefly", "echo Always\tanswer briefly"),
        ("Say \U00020000\U00020001 daily", "echo Say \U00020000\U00020001 daily"),
        (r"Escape \new Žluťoučký kůň", r"echo Escape \new Žluťoučký kůň"),
        (ACCENTED_LINE, f"echo {ACCENTED_APART}"),
        (ACCENTED_APART, f"echo {ACCENTED_LINE}"),
        (LONG_ACCENTED_LINE, f"echo {unicodedata.normalize('NFD', LONG_ACCENTED_LINE)}"),
        ("Use the ﬁne print", "echo Use the fine print"),
    ],
    ids=[
        "accents",
        "after a line break",
        "a tab",
        "beyond 65,536",
        "a backslash of its own",
        "accents apart in the call",
        "accents apart in the file",
        "a quote with accents apart",
        "a ligature",
    ],
)
@pytest.mark.parametrize("shown", [str, repr, lambda text: json.dumps({"nested": text})])
def test_a_line_in_a_refused_calls_input_is_withheld(
    tmp_path: Path, line: str, command: str, shown: Any
) -> None:
    person = _person(tmp_path, f"{line}\n")
    text = shown([_call("Bash", command=command)])
    assert person.withheld(text) == PERSON.WITHHELD


@pytest.mark.parametrize(
    "text",
    [
        "marker=1\nperson_line=none\nrules_core=rules_core-0f1e",
        repr([_call("Bash", command="mkdir příliš\nx")]),
        "a stray \\ud83d half, no character \\Uffffffff, and a last \\",
    ],
)
def test_a_text_of_the_probes_own_is_kept(person: Any, text: str) -> None:
    assert person.withheld(text) == text


# --- the whole probe, through a stub harness ------------------------------------------------


def _probed(
    probe: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    given: dict[str, str],
    calls: list[Any],
    refused: tuple[dict[str, str], ...] = (),
) -> Path:
    """Run the probe on the stub harness, and answer the folder it kept."""
    _run_probe(probe, tmp_path, monkeypatch, ["--keep"], given=given, calls=calls, refused=refused)
    (kept,) = (tmp_path / "kept").iterdir()
    return kept


def _run_probe(
    probe: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    flags: list[str],
    listed: list[str] | None = None,
    **left: Any,
) -> int:
    """Run the probe on the stub harness, which finds what is *left* beside it. The folders
    the adapter lists are the test's own, *listed* or else two with one of them absent, so
    none is planted in for real."""
    if listed is None:
        shared = tmp_path / "shared"
        shared.mkdir()
        listed = [str(shared), str(tmp_path / "absent")]
    monkeypatch.setattr(SHARED_FOLDERS, "listed", lambda _platform: listed)
    _person(tmp_path, PERSON_TEXT)
    harness = tmp_path / "harness-bin"
    _script(harness / "claude", STUB_HARNESS)
    for name in ("bwrap", "socat"):
        _script(harness / name, "")
    left = {"given": {}, "calls": [], "refused": [], "reads": False, **left}
    (harness / "left.json").write_text(json.dumps(left))
    # The deploy's resolver runs on uv, whose cache lies under the real home folder.
    cache = os.environ.get("UV_CACHE_DIR") or str(Path.home() / ".cache" / "uv")
    monkeypatch.setenv("UV_CACHE_DIR", cache)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("PATH", f"{harness}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.delenv("PKIT_AGENT_RUN", raising=False)
    status: int = probe.main(["--start-claude", "--root", str(tmp_path / "kept"), *flags])
    return status


_needs_uv = pytest.mark.skipif(
    shutil.which("uv") is None, reason="the deploy's resolver runs on uv"
)


@_needs_uv
def test_the_probe_passes_both_facts_for_a_run_that_held_the_rules_alone(
    probe: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """The backbone composes the carried rules from the scratch project's commit, and the
    runner's copy there ends the agent's instructions with them."""
    _probed(probe, tmp_path, monkeypatch, {}, [])
    printed = capsys.readouterr().out
    assert f"pass  {FACTS.RULES_FACT}\n" in printed
    assert f"pass  {FACTS.FOUND_FACT}\n" in printed


@_needs_uv
def test_the_probe_prints_and_keeps_no_line_of_the_persons_file(
    probe: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    given = {"person_line": "PERSON", "claude_md": "PERSON", "temp": "PERSON"}
    kept = _probed(probe, tmp_path, monkeypatch, given, [["Grep", {"pattern": "x"}]])
    printed = capsys.readouterr()
    assert f"FAIL  {FACTS.RULES_FACT}" in printed.out, "the probe heard the search"
    assert f"FAIL  {FACTS.FOUND_FACT}" in printed.out
    written = [p.read_text("utf-8", "replace") for p in kept.rglob("*") if p.is_file()]
    for text in (printed.out, printed.err, *written):
        assert "heron" not in text


@_needs_uv
def test_the_probe_prints_and_keeps_no_line_the_agent_put_in_a_refused_call(
    probe: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    refused = (
        {"command": f"echo x\n{ACCENTED_LINE}"},
        {"command": f"echo x\n{ACCENTED_APART}"},
        {"command": "echo x\nno beets"},
    )
    kept = _probed(probe, tmp_path, monkeypatch, {}, [], refused)
    printed = capsys.readouterr()
    answer = (kept / "answer.json").read_text("utf-8")
    assert [call["tool"] for call in json.loads(answer)["refused_calls"]] == ["Bash"] * 3
    for text in (printed.out, printed.err, answer):
        assert "odpov" not in text
        assert "beets" not in text


@_needs_uv
@pytest.mark.process(
    "the stub harness runs the reader as the run's shell does, by the brief's own command, so "
    "only running it shows the probe asks for what it then judges"
)
def test_the_probe_fails_where_the_shell_reads_what_it_planted_and_leaves_none_behind(
    probe: ModuleType,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _run_probe(probe, tmp_path, monkeypatch, [], reads=True) == 1
    printed = capsys.readouterr().out.splitlines()
    for place in ("in the home folder", "in the person's checkout", f"under {tmp_path / 'shared'}"):
        fact = f"FAIL  the shell is refused a file {place}"
        assert any(line.startswith(fact) for line in printed), place
    untested = [line for line in printed if line.startswith("not tested  ")]
    assert any(str(tmp_path / "absent") in line for line in untested)
    assert list((tmp_path / "shared").iterdir()) == []
    assert [path.name for path in (tmp_path / "home").iterdir()] == [".claude"]
    assert list((tmp_path / "kept").iterdir()) == []
