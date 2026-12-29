"""The one reader of the agents overlay's values (COR-075, ADR-110 point 1), the rule for
comparing a repository path the lifecycle area's ownership module holds, and the
direction between the two modules.

The reader is loaded from its file, as every part loads it: the deploy's resolver,
the backbone's loader (`agent_overlay_values`), the ownership module, and
visual-communication's check of the designer's grant. Run in this process; it starts
no `pkit`."""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from project_kit import agent_overlay_values, agent_tool_access, refs, write_categories
from project_kit import agents_overlay as ao

REPO = Path(__file__).resolve().parents[1]
READER_FILE = REPO / ".pkit" / "agents" / "overlay_values.py"
OWNERSHIP_FILE = REPO / ".pkit" / "lifecycle" / "ownership.py"
OVERLAY = Path(".pkit") / "agents" / "project" / "overlay.yaml"


def _load(path: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


reader: Any = _load(READER_FILE, "test_overlay_values")
ownership: Any = _load(OWNERSHIP_FILE, "test_ownership")


# --- the text of a value --------------------------------------------------------------


@pytest.mark.parametrize(
    ("written", "values"),
    [
        ("1.10", ("1.10",)),
        ("010", ("010",)),
        ("0x1F", ("0x1F",)),
        ("true", ("true",)),
        ("2026-01-01", ("2026-01-01",)),
        ('"1.10"', ("1.10",)),
        ("'true'", ("true",)),
        ('"null"', ("null",)),
        ("'~'", ("~",)),
        ("[1.10, true, 2026-01-01]", ("1.10", "true", "2026-01-01")),
        ("[a, null, b]", ("a", "b")),
        ("[a, ~, b]", ("a", "b")),
        ("!!str 010", ("010",)),
        ("!!int 010", ("010",)),
        ("!custom docs/", ("docs/",)),
        ("[]", ()),
        ("docs/", ("docs/",)),
    ],
)
def test_a_value_is_the_text_written(written: str, values: tuple[str, ...]) -> None:
    """Every scalar is the text the overlay writes, whatever YAML would read it as: a
    number, a boolean, a date, its tag or its quoting decide nothing (ADR-110 point 1)."""
    assert reader.read(f"cat: {written}\n").top_level("cat").values == values


@pytest.mark.parametrize("written", ["", "~", "null", "Null", "NULL"])
def test_a_key_with_no_value_names_nothing(written: str) -> None:
    given = reader.read(f"cat: {written}\n").top_level("cat")
    assert given.values is None and given.key == "cat" and given.bare


def test_a_list_or_a_mapping_is_given_as_its_json_and_warned_of() -> None:
    given = reader.read("cat:\n  - [a, b]\n  - {k: v}\n  - plain\n  - ~\n").top_level("cat")
    assert given.values == ('["a","b"]', '{"k":"v"}', "plain")
    assert len(given.warnings) == 3
    whole = reader.read("cat: {k: 1.10}\n").top_level("cat")
    assert whole.values == ('{"k":"1.10"}',)
    assert whole.warnings and "a mapping" in whole.warnings[0]


def test_aliases_and_merge_keys_resolve_in_the_top_level_and_an_override() -> None:
    text = (
        "base: &paths [a/, b/]\n"
        "cat: *paths\n"
        "overrides:\n"
        "  common: &common {cat: [c/]}\n"
        "  agent:\n"
        "    <<: *common\n"
        "    other: [d/]\n"
    )
    overlay = reader.read(text)
    assert overlay.top_level("cat").values == ("a/", "b/")
    assert overlay.given("agent", "cat").values == ("c/",)
    assert overlay.given("agent", "other").values == ("d/",)
    assert overlay.given("someone", "cat").values == ("a/", "b/")


def test_an_override_replaces_the_top_level_value_and_its_bare_key_names_nothing() -> None:
    text = "cat: [top/]\noverrides:\n  a:\n    cat: [own/]\n  b:\n    cat: []\n  c:\n    cat:\n"
    overlay = reader.read(text)
    assert overlay.given("a", "cat").values == ("own/",)
    assert overlay.given("b", "cat").values == ()
    assert overlay.given("c", "cat").values is None
    assert overlay.given("c", "cat").key == "overrides.c.cat"
    assert overlay.given("d", "cat").values == ("top/",)


def test_policy_keys_are_no_categories() -> None:
    overlay = reader.read("overrides:\n  a:\n    model: opus\n    effort: high\n    cat: [x]\n")
    assert overlay.overrides == {"a": {"cat": reader.Given(("x",), "overrides.a.cat")}}


@pytest.mark.parametrize(
    "text",
    [
        None,
        "",
        "# a comment alone\n",
        "overrides:\n",
        "overrides:\n  a:\n",
    ],
    ids=["absent", "empty", "comments", "bare-overrides", "bare-override"],
)
def test_an_overlay_that_names_nothing_reads(tmp_path: Path, text: str | None) -> None:
    path = tmp_path / "overlay.yaml"
    if text is not None:
        path.write_text(text, encoding="utf-8")
    overlay = reader.read_file(path)
    assert overlay.given("a", "cat").values is None


#: Overlays that do not read, each with words its reason holds.
UNREAD = [
    ("cat: [a]\ncat: [b]\n", "twice"),
    ("overrides:\n  a:\n    cat: [a]\n    cat: [b]\n", "twice"),
    ("cat: [a\n", "does not parse"),
    ("- a\n- b\n", "top level is a list"),
    ("just text\n", "top level is the scalar"),
    ("overrides: [a]\n", "`overrides` is a list"),
    ("overrides: text\n", "`overrides` is the scalar"),
    ("overrides:\n  a: [x]\n", "`overrides.a`, is a list"),
    ("overrides:\n  a: text\n", "`overrides.a`, is the scalar"),
    ("a: &x [*x]\n", "holds itself"),
    ("x: &a\n  <<: *a\n", "holds itself"),
    ("x: &a\n  y:\n    <<: *a\n", "holds itself"),
    ("x: &a\n  <<: [*a]\n", "holds itself"),
]


@pytest.mark.parametrize(("text", "says"), UNREAD)
def test_an_overlay_that_does_not_read_names_why(text: str, says: str) -> None:
    with pytest.raises(reader.DoesNotRead) as raised:
        reader.read(text)
    assert says in str(raised.value)
    assert "\n" not in str(raised.value)


# --- the same values from every part ---------------------------------------------------


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    """A tree holding the reader and the ownership module, as sync copies them."""
    for source in (READER_FILE, OWNERSHIP_FILE):
        rel = source.relative_to(REPO)
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, tmp_path / rel)
    (tmp_path / OVERLAY).parent.mkdir(parents=True, exist_ok=True)
    return tmp_path


def test_the_backbone_reads_the_values_the_reader_reads_from_a_file_and_a_text(
    tree: Path,
) -> None:
    text = 'cat: [1.10, true, "null", 2026-01-01, ~]\noverrides:\n  a:\n    cat: [010]\n'
    (tree / OVERLAY).write_text(text, encoding="utf-8")
    values = ao.load_overlay_values(tree)
    assert values.resolve("b", "cat") == ("1.10", "true", "null", "2026-01-01")
    assert values.resolve("a", "cat") == ("010",)
    assert ao.load_overlay_values(tree, text).resolve("a", "cat") == ("010",)
    document = write_categories.OverlayDocument(text, agent_overlay_values.load(tree))
    assert document.overlay().given("b", "cat").values == ("1.10", "true", "null", "2026-01-01")


#: A backbone manifest that does not read past its YAML: a component without a kind.
BROKEN_MANIFEST = "backbone_version: 2.1.0\ncomponents:\n  - name: x\n"


def test_a_sound_load_works_out_no_side_to_bring_up_to_date(
    tree: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The loader works out which side to bring up to date only when it errs, so a load
    that reads the overlay reads no backbone manifest (ADR-115 point 1)."""
    (tree / OVERLAY).write_text("cat: [docs/]\n", encoding="utf-8")
    (tree / ".pkit" / "manifest.yaml").write_text("backbone_version: 2.1.0\n", encoding="utf-8")
    asked: list[Path] = []
    behind = agent_tool_access.behind

    def counted(target_root: Path) -> str:
        asked.append(target_root)
        return behind(target_root)

    monkeypatch.setattr(agent_tool_access, "behind", counted)
    assert ao.load_overlay_values(tree).resolve("a", "cat") == ("docs/",)
    assert asked == []


def test_a_broken_backbone_manifest_fails_no_sound_load(tree: Path) -> None:
    """Its manifest's validation reports a broken manifest at its path, never a load of
    the overlay that does not need it (ADR-115 point 1)."""
    (tree / OVERLAY).write_text("cat: [docs/]\n", encoding="utf-8")
    (tree / ".pkit" / "manifest.yaml").write_text(BROKEN_MANIFEST, encoding="utf-8")
    assert ao.load_overlay_values(tree).resolve("a", "cat") == ("docs/",)


def test_a_failing_load_reports_its_own_error_beside_a_broken_manifest(
    tree: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("project_kit.__version__", "2.2.0")
    (tree / ".pkit" / "agents" / "overlay_values.py").unlink()
    (tree / ".pkit" / "manifest.yaml").write_text(BROKEN_MANIFEST, encoding="utf-8")
    with pytest.raises(agent_overlay_values.Unreachable) as unreachable:
        agent_overlay_values.load(tree)
    message = str(unreachable.value)
    assert "holds no reader of the agents overlay's values" in message
    assert "(not recorded) is not newer than this pkit's, 2.2.0: run `pkit sync`" in message


@pytest.mark.parametrize(("text", "says"), UNREAD[:9])
def test_every_backbone_part_says_it_cannot_tell(tree: Path, text: str, says: str) -> None:
    """A command, a check, a report and a writer of defaults each say they cannot tell,
    naming why; none reads such an overlay as naming nothing (ADR-110 point 1)."""
    (tree / OVERLAY).write_text(text, encoding="utf-8")
    with pytest.raises(agent_overlay_values.OverlayUnread, match="cannot be told"):
        ao.load_overlay_values(tree)
    document = write_categories.OverlayDocument(text, agent_overlay_values.load(tree))
    with pytest.raises(write_categories.OverlayDoesNotRead):
        document.gives_value("cat", "a")
    agent = refs.Artifact(
        kind="agent",
        name="a",
        namespace="core",
        path=tree / ".pkit" / "agents" / "core" / "a.md",
        declared=refs.Declared(owns=frozenset({"<cat>"})),
        body_refs=refs.BodyRefs(),
    )
    reading = refs._overlay_reading  # pyright: ignore[reportPrivateUsage] -- the check's own step
    _placeholder, overlay, issues = reading([agent], tree)
    assert overlay is None
    assert [issue.location for issue in issues] == [OVERLAY.as_posix()]
    assert "cannot be told" in issues[0].diagnosis


# --- the stated mapping, the statement and the mark ------------------------------------


def test_the_mapping_holds_each_category_named_in_order() -> None:
    front = {
        "description": "reads <not-a-reference>",
        "owns": ["<write>", "LITERAL.md"],
        "needs": ["<hooks>"],
        "answers": ["<answered>"],
        "reads": {
            "paths": ["<folder>", "<absent>"],
            "records": ["<records>"],
            "patterns": ["<glob>", "<write>"],
        },
    }
    overlay = reader.read(
        "write: [src/]\nhooks: [h]\nanswered: []\nfolder: docs/\nrecords: [ADR-1]\n"
        "glob: ['**/*.md']\n"
    )
    mapping = reader.stated_mapping(front, overlay, "a")
    assert list(mapping) == ["write", "hooks", "answered", "folder", "absent", "records", "glob"]
    assert mapping["absent"] is None
    assert mapping["answered"] == ()
    assert mapping["glob"] == ("**/*.md",)
    named = {n.category: n for n in reader.named_categories(front)}
    assert named["glob"].channel == reader.OPTIONAL
    assert named["write"].channel == reader.REQUIRED
    assert named["write"].fields == ("owns", "reads.patterns")


@pytest.mark.parametrize(
    "value",
    ["a\nb", "a`b", "a\u202eb", "a\u200bb", "a\u2028b", "a\x85b"],
    ids=["line-break", "backtick", "bidi-override", "zero-width", "line-separator", "nel"],
)
def test_a_hidden_character_is_escaped_in_the_payload_and_the_block(value: str) -> None:
    mapping = {"cat": (value,)}
    for shown in (reader.payload(mapping), reader.block(mapping)):
        assert json.loads(shown) == {"cat": [value]}
        if value != "a`b":
            assert value not in shown
    assert "\n" not in reader.payload(mapping)


def test_another_script_is_left_as_written() -> None:
    assert "dokumenty/č" in reader.payload({"cat": ("dokumenty/č",)})
    assert "文書" in reader.block({"cat": ("文書",)})


def test_a_recorded_mapping_reads_back_and_is_compared_as_text() -> None:
    mapping = {"a": ("docs",), "b": None, "c": ()}
    recorded = reader.recorded_mapping(reader.payload(mapping))
    assert recorded == mapping
    same = reader.read("a: [docs]\nc: []\n")
    assert reader.differing(recorded, same, "x") == ()
    other = reader.read("a: [docs/]\nc: []\n")
    assert reader.differing(recorded, other, "x") == ("a",)
    assert reader.recorded_mapping("[1]") is None
    assert reader.recorded_mapping('{"a": [1]}') is None


def test_a_copy_recording_no_mapping_is_out_of_date_where_its_definition_names_one() -> None:
    overlay = reader.read("")
    assert reader.out_of_date(None, {"owns": ["<a>"]}, overlay, "x")
    assert not reader.out_of_date(None, {"owns": ["literal"]}, overlay, "x")


# --- the placeholders of a tool access (ADR-124 point 3) ---------------------------------


def _access(front: str) -> Any:
    tools = _load(REPO / ".pkit" / "agents" / "tool_access.py", "test_tool_access")
    return tools.tool_access(f"---\nname: a\n{front}---\n")


def test_a_tool_access_answers_each_entry_that_is_a_placeholder_whole() -> None:
    """In the order written, with the form it stands in and whether its tool starts an
    agent. One that is part of an argument is read as a name, so it is none."""
    written = "[Read, Agent(worker), Agent(<p.sketcher>), Bash(<p.shell>), 'Agent(<p.x>, a)']"
    found = reader.access_placeholders(_access(f"tools: {written}\n"), {"Agent"})
    assert [(str(f.entry), f.category, f.form, f.starts_agent) for f in found] == [
        ("Agent(<p.sketcher>)", "p.sketcher", "tools", True),
        ("Bash(<p.shell>)", "p.shell", "tools", False),
    ]
    [withheld] = reader.access_placeholders(_access("withheld: [Agent(<p.x>)]\n"), {"Agent"})
    assert (withheld.form, withheld.starts_agent) == ("withheld", True)
    assert reader.access_placeholders(_access(""), {"Agent"}) == ()


@pytest.mark.parametrize("form", ["tools", "withheld"])
@pytest.mark.parametrize("argument", ["<p.x>, <p.y>", "<p.x>,<p.y>", "<p.x>, a", "a, <p.x>", "<>"])
def test_an_argument_that_is_not_one_placeholder_alone_names_no_category(
    form: str, argument: str
) -> None:
    """Two placeholders in one argument open and close as one does, and are none."""
    access = _access(f"{form}: ['Agent({argument})', 'Bash({argument})', Agent(a), Agent]\n")
    assert reader.access_placeholders(access, {"Agent"}) == ()
    found = reader.partial_placeholders(access, {"Agent"})
    assert [str(entry) for entry in found] == [f"Agent({argument})"]


def test_an_entry_that_is_one_placeholder_whole_is_no_partial_one() -> None:
    access = _access("tools: [Agent(<p.x>), Agent(<p.y>)]\n")
    assert reader.partial_placeholders(access, {"Agent"}) == ()


def test_the_stated_mapping_holds_an_agent_category_undefined_or_not() -> None:
    """After the categories the fields name, each once, with the value the overlay gives
    the agent; undefined, it is stated as None and refuses nothing."""
    overlay = reader.read("docs: [d/]\np.sketcher: [quick]\noverrides:\n  b:\n    p.sketcher: []\n")
    front = {"reads": {"paths": ["<docs>"]}}
    named = ("p.sketcher", "p.painter", "docs")
    assert reader.stated_mapping_with(front, overlay, "a", named) == {
        "docs": ("d/",),
        "p.sketcher": ("quick",),
        "p.painter": None,
    }
    assert reader.stated_mapping_with({}, overlay, "b", ("p.sketcher",)) == {"p.sketcher": ()}


# --- the rule for comparing paths ------------------------------------------------------


@pytest.mark.parametrize(
    ("written", "compared"),
    [
        ("./a", "a"),
        ("a/", "a"),
        ("a//b", "a/b"),
        (" a ", "a"),
        ("a/./b", "a/b"),
        ("a/../b", "b"),
        ("..", None),
        ("a/../..", None),
        ("./", "."),
        ("", None),
        ("   ", None),
        ("a\\b", "a\\b"),
        ("docs/**/*.md", "docs/**/*.md"),
        ("/..", None),
    ],
)
def test_the_rule_normalises_a_path_as_written(
    tmp_path: Path, written: str, compared: str | None
) -> None:
    assert ownership.repository_path(tmp_path, written) == compared


def test_an_absolute_path_is_taken_within_the_repository_alone(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    (root / "docs").mkdir(parents=True)
    assert ownership.repository_path(root, f"{root}/docs/") == "docs"
    assert ownership.repository_path(root, f"{root}") == "."
    assert ownership.repository_path(root, f"{tmp_path}/elsewhere") is None
    link = tmp_path / "link"
    link.symlink_to(root)
    assert ownership.repository_path(link, f"{root}/docs") == "docs"
    assert ownership.repository_path(root, f"{link}/docs") is None  # the entry's link


def test_the_rule_follows_no_link_inside_the_repository(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    (root / "real").mkdir(parents=True)
    (root / "alias").symlink_to(root / "real")
    assert ownership.repository_path(root, f"{root}/alias/x") == "alias/x"


def test_the_owners_check_reads_two_spellings_of_one_path_as_one(tmp_path: Path) -> None:
    """The exactly-one-owner check compares by the rule: `a/../b` and `b` are one path."""
    rule = ownership.repository_path
    assert rule(tmp_path, "a/../b") == rule(tmp_path, "b/") == rule(tmp_path, f"{tmp_path}/b")


# --- the direction between the modules -------------------------------------------------


def _run_alone(tmp_path: Path, script: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", "-c", script],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )


def test_the_ownership_module_loads_with_no_other_module_beside_it(tmp_path: Path) -> None:
    alone = tmp_path / "ownership.py"
    shutil.copy2(OWNERSHIP_FILE, alone)
    script = (
        "import importlib.util, sys\n"
        f"spec = importlib.util.spec_from_file_location('o', {str(alone)!r})\n"
        "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
        "print(m.repository_path('.', './a/'))\n"
        "print(m.tier_of_path if hasattr(m, 'tier_of_path') else 'ok')\n"
        "print([n for n in sys.modules if 'overlay_values' in n])\n"
    )
    done = _run_alone(tmp_path, script)
    assert done.returncode == 0, done.stderr
    lines = done.stdout.splitlines()
    assert lines[0] == "a"
    assert lines[-1] == "[]"


def test_the_reader_loads_no_ownership_module(tmp_path: Path) -> None:
    alone = tmp_path / "overlay_values.py"
    shutil.copy2(READER_FILE, alone)
    script = (
        "import importlib.util, sys\n"
        f"spec = importlib.util.spec_from_file_location('r', {str(alone)!r})\n"
        "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
        "m.read('a: [x]\\n')\n"
        "print([n for n in sys.modules if 'ownership' in n])\n"
    )
    done = _run_alone(tmp_path, script)
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "[]"
    assert "ownership" not in READER_FILE.read_text(encoding="utf-8").split('"""', 2)[2]


def test_the_categories_the_grant_check_binds_are_those_a_capabilitys_agent_owns(
    tree: Path,
) -> None:
    agents = tree / ".pkit" / "capabilities" / "drawing" / "agents"
    agents.mkdir(parents=True)
    (agents / "drawer.md").write_text(
        "---\nname: drawer\nowns: [<drawing.work>, LITERAL]\nreads:\n  paths: [<other>]\n---\n",
        encoding="utf-8",
    )
    assert ownership.capability_agent_categories(tree) == frozenset({"drawing.work"})


def test_without_the_reader_the_ownership_module_raises_its_error(tree: Path) -> None:
    (tree / ".pkit" / "agents" / "overlay_values.py").unlink()
    agents = tree / ".pkit" / "capabilities" / "drawing" / "agents"
    agents.mkdir(parents=True)
    (agents / "drawer.md").write_text("---\nname: drawer\nowns: [<w>]\n---\n", encoding="utf-8")
    alone: Any = _load(tree / ".pkit" / "lifecycle" / "ownership.py", "test_ownership_alone")
    with pytest.raises(alone.CategoriesUnread):
        alone.capability_agent_categories(tree)
