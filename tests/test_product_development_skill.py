"""product-development: the skill a session guides a person by (DEC-001 point 3), and most of all
its sub-procedures for making sketches with them, `sketching.md` (DEC-007 point 9), for having one
of a real thing reviewed, `fact-review.md` (DEC-015 points 5, 6 and 8), and for what an idea of
theirs takes after, `takes-after.md` (DEC-016 points 1, 2 and 4).

Held here:

- **its shape**: a composite skill (COR-020) whose `composes` is exactly the files beside its main
  one, each of which its table leads to, clean under `pkit refs validate`, and deployed whole;
- **it matches the commands it walks**: every `pkit product` command it names is one the capability
  registers. Every command those three run is declared in the skill's `wraps_commands`, takes
  each option it is given, and carries the person's word where it writes on that word. The table
  of what may be sent gives each command what it takes, and leads to each page of pictures;
- **what one part cites in another is there,** a step or a heading, and each part that asks how a
  thing was leads to the one that holds the questions;
- **the most a review may cost, as the guide says it,** is what the commands say, and the sum
  its example names follows from that;
- **the examples of `sketching.md` run as they stand,** those of a control that stops in between and
  of something that runs among them, the first with the draft of what it writes down first and the
  reading that its words are judged by. So do those of `two-models.md`, and so does the one of
  `takes-after.md`, whose proposal shows all that its command has the sketcher given, and stays as
  short as that part asks.

How the guide speaks, and what it recommends, are words an agent follows, and no test holds them.
"""

from __future__ import annotations

import json
import re
import shlex
from argparse import Namespace
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from project_kit import refs
from project_kit.cli import agents_appoint
from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_review import all_hold, reads, reviewed
from tests.product_development_viewer import Viewer
from tests.product_development_world import DECIDED, World, kept, ok, write

REPO = Path(__file__).resolve().parent.parent
SKILL = pd.CAPABILITY / "skills" / "product-development"
MAIN = SKILL / "product-development.md"
DEPLOYED = REPO / ".claude" / "skills" / "product-development"
SKETCHING = "sketching.md"
REVIEWING = "fact-review.md"
TAKING_AFTER = "takes-after.md"
TWO_MODELS = "two-models.md"
QUESTIONS = "questions-of-a-thing.md"
#: The examples of `sketching.md` that show how something was, by their headings.
STOPS_IN_BETWEEN = "Example: a control that stops in between"
RUNS = "Example: something that runs"
#: The one of `takes-after.md`, and what of its proposal comes before the lines a sketcher is given.
BOTH = "Example: from a mend to a sketch of both"
GIVEN = "The sketcher also gets this:"
PARTS = tuple(sorted(path.name for path in SKILL.glob("*.md") if path != MAIN))

#: How the skill has a command of the capability run, and the one of the backbone it has run.
PRODUCT = "pkit product"
APPOINT = "pkit agents appoint"

#: The parts whose commands are held to what each takes, and the section of `fact-review.md` that
#: says what a review costs.
WALKED = (SKETCHING, REVIEWING, TAKING_AFTER, TWO_MODELS)
COSTS = "What it costs"

#: The commands of these parts that take no word of the person's: the pictures, the explorer, the
#: page with layers and a draft, which write nothing of the product, and the end of a save, which
#: judges nothing (DEC-007 point 8).
WITHOUT_A_WORD = {
    ("pictures",),
    ("explore",),
    ("sketch", "show"),
    ("place", "draft"),
    ("sketch", "add"),
}

#: The section of the main file whose table says what may be sent, the command that builds a page of
#: field pictures, and what it builds one of, by its arguments (DEC-010 points 6 and 10).
SENDING = "Sending the person a page"
PICTURES_PAGE = ("research", "show-pictures")
PICTURES_OF = ("report", "product", "exploration")

#: A document a command of a fence is handed on its standard input.
DRAFT = re.compile(r"<<'DRAFT'\n(.*?)^DRAFT$", re.MULTILINE | re.DOTALL)
FENCE = re.compile(r"^ *```\n(?P<block>.*?)^ *```$", re.MULTILINE | re.DOTALL)
SPAN = re.compile(r"`([^`\n]+)`")
OPTION = re.compile(r"(?<![\w-])--[a-z][a-z-]*")
HEADING = re.compile(r"^#{1,6} (?:\d+\. )?(.+)$", re.MULTILINE)
#: A part's steps are its numbered headings, and the main file's the numbered items of its sections.
STEP = re.compile(r"^#{2,3} (\d+)\. ", re.MULTILINE)
ITEM = re.compile(r"^(\d+)\. ", re.MULTILINE)

#: A heading or a step of a part, as another part cites it: `"Draw a sketch again" in `x.md``,
#: `` `x.md` says under "Draw a sketch again"``, `` `x.md`, its step 10``, `` `x.md` says in its
#: step 4``.
HEADING_IN = re.compile(r'"([^"]+)" in `([a-z-]+\.md)`')
CITED_IN = re.compile(
    r"`([a-z-]+\.md)`(?: says)?,?(?: under| in| from)?(?: the end of)?(?: its)? "
    r'(?:"([^"]+)"|step (\d+))'
)


def _front() -> dict[str, Any]:
    _, front, _body = MAIN.read_text(encoding="utf-8").split("---\n", 2)
    return YAML(typ="safe").load(front)


def _text(name: str) -> str:
    """The text of the skill's file `name`, without its front matter."""
    text = (SKILL / name).read_text(encoding="utf-8")
    return text.split("---\n", 2)[2] if text.startswith("---\n") else text


def _section(text: str, heading: str) -> str:
    """The text under the second-level `heading`, up to the next."""
    _, found, rest = text.partition(f"## {heading}\n")
    assert found, heading
    return re.split(r"^## ", rest, maxsplit=1, flags=re.MULTILINE)[0]


# --- the commands -----------------------------------------------------------------------------


def _registered() -> dict[tuple[str, ...], str]:
    """Each command the capability registers, by its words, with the name of its script."""
    package = YAML(typ="safe").load((pd.CAPABILITY / "package.yaml").read_text(encoding="utf-8"))
    found: dict[tuple[str, ...], str] = {}

    def read(group: Mapping[str, Any], above: tuple[str, ...]) -> None:
        for name, entry in group.items():
            if isinstance(entry.get("script"), str):
                found[(*above, name)] = Path(entry["script"]).stem
            else:
                read(entry, (*above, name))

    read(package["commands"], ())
    return found


REGISTERED = _registered()
GROUPS = {words[:length] for words in REGISTERED for length in range(1, len(words))}


def _command(words: Sequence[str]) -> tuple[str, ...] | None:
    """The registered command `words` begin with, if any."""
    starts = (tuple(words[:length]) for length in range(1, len(words) + 1))
    return next((each for each in starts if each in REGISTERED), None)


def _names_a_command(words: Sequence[str]) -> bool:
    """Whether `words` begin with a command, or are one group of them whole, as in "the `pkit
    product element` commands"."""
    return _command(words) is not None or tuple(words) in GROUPS


def _fenced(text: str) -> Iterator[str]:
    """Each command line of the fences of `text`."""
    for found in FENCE.finditer(text):
        yield from (line.strip() for line in found["block"].splitlines() if "pkit " in line)


def _run(line: str) -> tuple[tuple[str, ...], str]:
    """The command of the capability a fenced `line` runs, and all that follows it."""
    words = line.removeprefix(f"{PRODUCT} ").split()
    command = _command(words)
    assert line.startswith(f"{PRODUCT} ") and command is not None, line
    return command, " ".join(words[len(command) :])


# --- its shape --------------------------------------------------------------------------------


def test_the_skill_composes_each_file_beside_its_main_one() -> None:
    composed = _front()["composes"]
    assert SKETCHING in composed
    assert sorted(composed) == list(PARTS)


@pytest.mark.parametrize("name", PARTS)
def test_the_table_leads_to_each_part_which_begins_with_its_title(name: str) -> None:
    assert f"`{name}`" in _section(_text(MAIN.name), "Pick the operation")
    assert (SKILL / name).read_text(encoding="utf-8").startswith("# ")


def test_refs_find_nothing_in_the_skill() -> None:
    folder = str(SKILL.relative_to(REPO))
    assert [i for i in refs.validate_corpus(REPO) if i.location.startswith(folder)] == []


def test_the_skill_is_deployed_with_each_part_beside_it() -> None:
    assert (DEPLOYED / "SKILL.md").resolve() == MAIN.resolve()
    assert sorted(path.name for path in DEPLOYED.iterdir()) == sorted([*PARTS, "SKILL.md"])
    for name in PARTS:
        assert (DEPLOYED / name).resolve() == (SKILL / name).resolve()


# --- it matches the commands it walks ---------------------------------------------------------


@pytest.mark.parametrize("name", [MAIN.name, *PARTS])
def test_every_product_command_a_file_names_is_registered(name: str) -> None:
    text = _text(name)
    spans = SPAN.findall(FENCE.sub("", text))
    named = [
        each.removeprefix(f"{PRODUCT} ").split()
        for each in (*_fenced(text), *spans)
        if each.startswith(f"{PRODUCT} ") and not each.startswith(f"{PRODUCT} <")
    ]
    assert [each for each in named if not _names_a_command(each)] == []


def test_every_command_of_the_table_is_registered() -> None:
    """A name is read with the group of the one before it, as `settle` after `shaping point
    new`."""
    rows = [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in _section(_text(MAIN.name), "Pick the operation").splitlines()
        if line.startswith("| ")
    ]
    unknown: list[str] = []
    for _, _, commands in rows[1:]:
        group: tuple[str, ...] = ()
        for named in SPAN.findall(commands):
            words = tuple(named.removeprefix(f"{PRODUCT} ").split())
            if words[0] == "pkit":
                continue
            within = [group[:length] for length in range(len(group), -1, -1)]
            command = next(filter(None, (_command((*each, *words)) for each in within)), None)
            if command is None:
                unknown.append(named)
            else:
                group = command[:-1]
    assert unknown == []


def test_every_command_the_skill_declares_is_registered() -> None:
    declared = [each.split() for each in _front()["metadata"]["wraps_commands"]]
    own = [each[2:] for each in declared if each[:2] == PRODUCT.split()]
    assert [each for each in own if tuple(each) not in REGISTERED] == []


def _walked() -> list[str]:
    """Each command line the walked parts run."""
    return [line for name in WALKED for line in _fenced(_text(name))]


def test_the_skill_declares_every_command_these_parts_run() -> None:
    declared = set(_front()["metadata"]["wraps_commands"])
    lines = _walked()
    run = {
        APPOINT if line.startswith(APPOINT) else f"{PRODUCT} {' '.join(_run(line)[0])}"
        for line in lines
    }
    assert {APPOINT, f"{PRODUCT} sketch request new", f"{PRODUCT} sketch judge"} <= run
    assert run <= declared


def _taken(line: str) -> set[str]:
    """Each option the command of the fenced `line` takes, from its own parser."""
    if line.startswith(APPOINT):
        return {option for each in agents_appoint.params for option in each.opts}
    command, _ = _run(line)
    return set(OPTION.findall(pd.SCRIPT[REGISTERED[command]].parser().format_help()))


def test_every_option_these_parts_give_is_one_its_command_takes() -> None:
    lines = _walked()
    assert lines
    for line in lines:
        assert set(OPTION.findall(line)) <= _taken(line), line


def test_each_write_or_review_these_parts_run_carries_the_persons_word() -> None:
    lines = _walked()
    assert lines
    for line in lines:
        if line.startswith(APPOINT):
            assert line.endswith(" --yes"), line
        elif _run(line)[0] not in WITHOUT_A_WORD:
            assert line.endswith(f" {DECIDED}"), line


def test_the_most_a_review_costs_is_what_the_commands_say() -> None:
    """The guide names it before the person's yes, and the commands ask with it again."""
    rows = [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in _section(_text(REVIEWING), COSTS).splitlines()
        if line.startswith("| ")
    ]
    limits = pd.LIB["fact_limits"].read()
    most = [[int(each) for each in re.findall(r"\d+", row[-1])] for row in rows[1:]]
    assert most == [
        [],
        [limits.judging.cents],
        [limits.pictures.cents, limits.pictures.cents_a_picture],
        [limits.place_judging.cents],
    ]


def test_the_most_the_example_of_the_question_names_is_the_sum_of_its_parts() -> None:
    """The reading it is given, the words judged twice and each picture of the one sketch."""
    [asked] = re.findall(
        r"(\d+) dollars and (\d+) cents at the most for the reading, and one sketch of (\d+) "
        r"pictures.*?It can cost (\d+) dollars and (\d+) cents at the most",
        _text(REVIEWING),
        re.DOTALL,
    )
    dollars, cents, pictures, most_dollars, most_cents = map(int, asked)
    limits = pd.LIB["fact_limits"].read()
    drawn = limits.pictures.cents + pictures * limits.pictures.cents_a_picture
    most = 100 * dollars + cents + 2 * limits.judging.cents + drawn
    assert 100 * most_dollars + most_cents == most


def test_the_most_the_question_for_a_place_names_is_the_sum_of_its_parts() -> None:
    """The reading it is given, and the one run that judges the place, twice."""
    [asked] = re.findall(
        r"With (\d+) cents at the most for the reading, and one run that judges, say:.*?It can "
        r"cost (\d+) dollar and (\d+) cents at the most",
        _text(REVIEWING),
        re.DOTALL,
    )
    reading, dollars, cents = map(int, asked)
    judging = pd.LIB["fact_limits"].read().place_judging
    assert 100 * dollars + cents == reading + 2 * judging.cents


def test_the_most_a_part_costs_is_that_of_its_runs_each_twice() -> None:
    """The one place the sum stands at that the guide names with an outline."""
    [asked] = re.findall(
        r"takes two or three runs, each twice.*?: (\d+) dollars and (\d+) cents at the most",
        _section(_text(REVIEWING), COSTS),
    )
    dollars, cents = map(int, asked)
    assert 100 * dollars + cents == 3 * 2 * pd.LIB["fact_limits"].read().place_judging.cents


# --- what is said of a field place ------------------------------------------------------------


def test_the_person_is_told_who_compared_the_rest_in_the_commands_words() -> None:
    """The message of the skill, its step and the guide's definition say it as `place write` does
    beside its question (DEC-017 point 4)."""
    words = pd.LIB["place_open_lines"].NOT_BY_THE_PERSON
    step = _text("field-places.md").partition("## 4. ")[2].partition("## 5. ")[0]
    [message] = [each for each in _said_to_them(step) if "Still open" in each]
    assert words in message
    assert step.count(words) == 2
    guide = (pd.CAPABILITY / "agents" / "product-guide.md").read_text(encoding="utf-8")
    assert words in guide


def test_each_part_an_answer_goes_into_is_one_a_field_place_has() -> None:
    """The table names them by the keys a draft takes, the thing's beside the account's (DEC-017
    point 6), and leaves no part of a thing out."""
    places = pd.LIB["field_places"]
    section = _section(_text(QUESTIONS), "Where each answer goes")
    rows = [line.strip("|").split("|") for line in section.splitlines() if line.startswith("| ")]
    of_thing, of_account = (
        set(SPAN.findall(" ".join(row[at] for row in rows[1:]))) - {places.HOLDS_FOR}
        for at in (1, 2)
    )
    others = set(SPAN.findall(section.rpartition("|")[2]))
    assert of_thing | others == set(places.THING_PARTS)
    assert of_account == {places.PURPOSE, places.STEPS, places.RECEIVED}


# --- the pages it sends -----------------------------------------------------------------------


def _sent() -> Iterator[tuple[tuple[str, ...], Namespace]]:
    """Each command the table of what may be sent runs, with what its own parser reads from it."""
    for line in _section(_text(MAIN.name), SENDING).splitlines():
        if line.startswith("   | "):
            for span in SPAN.findall(line):
                if span.startswith(f"{PRODUCT} "):
                    command, given = _run(span)
                    parser = pd.SCRIPT[REGISTERED[command]].parser()
                    yield command, parser.parse_args(given.split())


def test_what_is_sent_covers_each_page_of_pictures_a_command_builds() -> None:
    """A row that gives a command what it does not take ends the run in a usage error. A page to
    send is built without opening a browser on the computer the person is away from."""
    pages = [given for command, given in _sent() if command == PICTURES_PAGE]
    assert all(given.no_open for given in pages)
    of = {name for given in pages for name in PICTURES_OF if getattr(given, name) is not None}
    assert of == set(PICTURES_OF)


# --- what one part cites in another -----------------------------------------------------------


def _cited(text: str) -> Iterator[tuple[str, str]]:
    """Each part of the skill `text` cites a heading or a step of, with that heading or step."""
    yield from ((name, heading) for heading, name in HEADING_IN.findall(text))
    yield from ((name, heading or step) for name, heading, step in CITED_IN.findall(text))


def test_each_step_or_heading_a_part_cites_in_another_exists() -> None:
    cited = {(name, *each) for name in (MAIN.name, *PARTS) for each in _cited(_text(name))}
    assert (SKETCHING, "research.md", "10") in cited
    assert ("looking-again.md", SKETCHING, "Draw a sketch again") in cited
    holds = {
        name: {*HEADING.findall(_text(name)), *steps.findall(_text(name))}
        for name, steps in ((MAIN.name, ITEM), *((part, STEP) for part in PARTS))
    }
    assert [each for each in sorted(cited) if each[2] not in holds.get(each[1], set())] == []


@pytest.mark.parametrize("name", ["research.md", "field-places.md", SKETCHING])
def test_each_part_that_asks_how_a_thing_was_leads_to_the_questions(name: str) -> None:
    """Those three ask of a thing before it is researched, written down or sketched, and the part
    with the questions leads back to each."""
    assert f"`{QUESTIONS}`" in _text(name)
    assert name in {cited for cited, _ in _cited(_text(QUESTIONS))}


# --- the example ------------------------------------------------------------------------------


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The example's café, with no element yet."""
    world = pd.world(tmp_path, monkeypatch)
    pd.started(world, "cafe")
    return world


def test_the_example_of_sketching_runs_as_it_stands(here: World) -> None:
    lines = list(_fenced(_section(_text(SKETCHING), "Example")))
    assert len(lines) == 4
    said = ""
    for line in lines:
        command, _ = _run(line)
        given = shlex.split(line)[len(PRODUCT.split()) + len(command) :]
        said = ok(here, REGISTERED[command], *given)

    home = f"{pd.LOCATION}/products/cafe"
    elements = sorted(path.stem for path in (here.root / home).glob("cafe--el-*.yaml"))
    scene = {"cafe--el-004-guest-thumb", "cafe--el-005-table-guest", "cafe--el-006-cafe-table"}
    assert elements == [
        "cafe--el-001-order-buttons",
        "cafe--el-002-order-wheel",
        "cafe--el-003-ready-lamp",
        *sorted(scene),
    ]
    assert {e for e in elements if kept(here, f"{home}/{e}.yaml")["mark"] == "scene"} == scene
    [request] = (here.root / home).glob("cafe--rq-*.yaml")
    held = kept(here, f"{home}/{request.name}")
    assert held["states"][-1]["state"] == "open"
    assert [each["sketcher"] for each in held["starts"]] == ["product-sketcher"]
    assert [each["number"] for each in held["frames"]] == [1, 2, 3]
    assert {f"[element:{each}]" for each in scene} <= set(held["elements"])
    assert [each["number"] for each in held["annotations"]] == [1]
    assert held["shows"] == "an-idea"

    # The last command is the explorer's, whose path the guide sends (DEC-011 point 1).
    explorer = ".agent-workspace/product-development/explorer/cafe.html"
    assert f"`{explorer}`" in said
    assert request.stem in (here.root / explorer).read_text(encoding="utf-8")


def _quoted(**excerpts: str) -> dict[str, Any]:
    """An evidence file whose records quote these `excerpts`, each by its source's slug."""
    records = [
        {
            "id": slug.replace("_", "-"),
            "source_url": f"https://{slug.replace('_', '-')}.example/page",
            "fetched_at": "2026-12-01",
            "excerpt": words,
        }
        for slug, words in excerpts.items()
    ]
    return {"schema_version": 1, "records": records}


def _asked_in(heading: str) -> tuple[list[str], list[str]]:
    """What the last command under the example's `heading`, a request, is given, and the elements it
    names."""
    *_, line = _fenced(_section(_text(SKETCHING), heading))
    command, _ = _run(line)
    assert command == ("sketch", "request", "new")
    given = shlex.split(line)[len(PRODUCT.split()) + len(command) :]
    return given, given[given.index("--elements") + 1 : given.index("--shows")]


def _in_the_tree(here: World, named: Sequence[str]) -> None:
    """Write the elements `named`, in the order of their numbers."""
    names = [re.sub(r"^cafe--el-\d+-", "", each) for each in named]
    elements = [word for name in names for word in ("--element", name, "scene", "Makes coffee")]
    ok(here, "element_new_together", "cafe", *elements, DECIDED)


def _requested(here: World, given: Sequence[str]) -> dict[str, Any]:
    """The one request the café holds, once its words `given` were judged and it is written."""
    assert given[-1] == DECIDED
    reviewed(here, "sketch_request_new", *given[:-1])
    home = f"{pd.LOCATION}/products/cafe"
    slug = given[given.index("--slug") + 1]
    return kept(here, f"{home}/cafe--rq-001-{slug}.yaml")


@pytest.fixture
def quoted(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """The café, with the passages that research quoted for it, and a stand-in for the agent that
    reads it."""
    root = pd.project(tmp_path / "repo")
    world = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer(reads)))
    pd.started(world, "cafe")
    evidence = _quoted(
        makers_manual="The knob stays at any opening you give it, half open too. Left opens it.",
        restorers_page="The gauge shows the steam's strength. Stop at the red mark.",
    )
    write(root, f"{pd.LOCATION}/products/cafe/evidence.yaml", evidence)
    return world


def _written_first(here: World) -> str:
    """Write down what the example of a control writes first, and give that place's id."""
    example = _section(_text(SKETCHING), STOPS_IN_BETWEEN)
    line = next(_fenced(example))
    _, rest = _run(line)
    [document] = DRAFT.findall(example)
    ok(here, "place_draft", *shlex.split(rest.partition("<<")[0]), given=document)
    return "cafe--fp-001-at-the-steam-knob"


def test_the_example_of_a_control_that_stops_in_between_runs_as_it_stands(quoted: World) -> None:
    """Its real things are written down first, from the draft it shows, and what was read for that
    place is what its words are judged by. Its last frame is the moment the control is let go, at a
    value neither frame before it shows, and says how what shows that value then stands."""
    here = quoted
    place = _written_first(here)
    given, named = _asked_in(STOPS_IN_BETWEEN)
    _in_the_tree(here, named)
    _, reading, _ = _fenced(_section(_text(SKETCHING), STOPS_IN_BETWEEN))
    command, _ = _run(reading)
    words = shlex.split(reading)[len(PRODUCT.split()) + len(command) :]
    asked = here.run(REGISTERED[command], *words[:-1])
    assert (asked.code, words[-1]) == (3, DECIDED), "the yes answers the question that names a sum"
    ok(here, REGISTERED[command], *words)
    ok(here, "place_write", "--unreviewed", place, DECIDED)
    assert isinstance(here.pkit, Viewer)
    here.pkit.answer = all_hold
    ok(here, "sketch_request_new", *given, "--judge")
    ok(here, "sketch_request_new", *given)
    home = f"{pd.LOCATION}/products/cafe"
    held = kept(here, f"{home}/cafe--rq-001-steam-knob.yaml")
    assert held["elements"] == [f"[element:{each}]" for each in named]
    assert held["shows"] == "how-it-was"
    stands = [
        {each["element"]: each["words"] for each in frame["states"]} for frame in held["frames"]
    ]
    knob, gauge = (f"[element:cafe--el-{each}]" for each in ("002-steam-knob", "003-steam-gauge"))
    for shown in (knob, gauge):
        assert len({frame[shown] for frame in stands}) == len(stands) == 3

    _shown_all_that_is_given(here, held, STOPS_IN_BETWEEN)


def _shown_all_that_is_given(here: World, held: Mapping[str, Any], heading: str) -> None:
    """Each real thing of the request `held` brings a line, and the proposal under `heading` shows
    the person each (DEC-020 point 5)."""
    brought = kept(here, f"{pd.LOCATION}/products/cafe/{held['takes-after']}")["real"]
    proposal = _said_to_them(_section(_text(SKETCHING), heading))[0]
    given = [[_alike(line["words"]) for line in each["lines"]] for each in brought]
    assert len(given) == len(held["real"]) and all(given)
    assert [each for lines in given for each in lines if each not in _alike(proposal)] == []


def test_the_example_of_something_that_runs_runs_as_it_stands(quoted: World) -> None:
    """The place was written down first, so the till and the keys go by their ids there. What the
    example before it wrote stands already."""
    here = quoted
    ok(here, "place_write", "--unreviewed", _written_first(here), DECIDED)
    given, named = _asked_in(RUNS)
    _in_the_tree(here, [*_asked_in(STOPS_IN_BETWEEN)[1], *named])
    was_for = {"Till": "It held the money of the day.", "Keys": "They locked the café."}
    things = [
        {"name": name, "purpose": [{"words": words, "sources": ["makers-manual"]}]}
        for name, words in was_for.items()
    ]
    draft = json.dumps({"name": "The counter, at closing", "used-things": things})
    ok(here, "place_draft", "cafe", "--slug", "counter-at-closing", given=draft)
    place = "cafe--fp-002-counter-at-closing"
    ok(here, "place_write", "--unreviewed", place, DECIDED)

    held = _requested(here, given)
    assert held["shows"] == "how-it-was"
    till, keys, *_ = (f"[element:{each}]" for each in named)
    assert held["real"] == [
        {"element": till, "used-thing": f"{place}--ut-001"},
        {"element": keys, "used-thing": f"{place}--ut-002"},
    ]
    assert [each["number"] for each in held["frames"]] == [1, 2, 3]
    _shown_all_that_is_given(here, held, RUNS)


# --- the examples of both models --------------------------------------------------------------


def test_the_examples_of_both_models_run_as_they_stand(here: World) -> None:
    """From the outline of an old lamp, one part of it and the person's own, to a kind of that,
    with the models the part names written between, as the text says."""
    home = f"{pd.LOCATION}/products/lamp"
    pd.started(here, "lamp")
    evidence = _quoted(
        repair_book="Turning the knob raised the wick.", makers_list="The small lamp has no knob."
    )
    write(here.root, f"{home}/evidence.yaml", evidence)
    text = _text(TWO_MODELS)
    documents = iter(DRAFT.findall(text))
    for line in _fenced(text):
        command, rest = _run(line)
        if "<<" in rest:
            if "models: [" in (document := next(documents)):
                sorts = {"Lamps with a wick": "group", "Tall lamp": "type", "Small lamp": "type"}
                models = [
                    {"name": name, "slug": name.lower().replace(" ", "-"), "kind": kind}
                    for name, kind in sorts.items()
                ]
                ok(here, "models_draft", "lamp", given=json.dumps({"models": models}))
                ok(here, "models_write", "lamp", DECIDED)
            ok(here, REGISTERED[command], *rest.partition(" <<")[0].split(), given=document)
            if command == ("place", "draft") and "models: [" in document:
                place = "lamp--fp-001-on-the-table"
                ok(here, "place_write", "--unreviewed", place, DECIDED)
        else:
            ok(here, REGISTERED[command], *shlex.split(rest))

    lamp, knob, _, plug, clip, _ = sorted((here.root / home).glob("lamp--el-*.yaml"))
    assert kept(here, f"{home}/{knob.name}")["acts-on"]
    kind = kept(here, f"{home}/{clip.name}")
    assert kind["kind-of"] == f"[element:{lamp.stem}]"
    assert kind["leaves-out"] == [f"[element:{plug.stem}]"]
    came_from = kept(here, f"{home}/lamp--takes-after.yaml")
    assert [len(came_from[key]) for key in ("links", "invented", "left-out")] == [3, 4, 1]


# --- the example of what an idea takes after ------------------------------------------------------

MENDERS_TABLE = "bike-repair--fp-001-menders-table"

#: What is written of the mender's thread, by its parts, and the passages it was drafted from.
_WRITTEN = {
    "purpose": [("It showed where the coat had been mended.", "tailors-diary")],
    "how-worked": [
        ("It was sewn over the tear, on the outside.", "tailors-diary"),
        (
            "A fine coat got a thread of its own colour, so that nobody saw the mend.",
            "guild-rules",
        ),
    ],
    "went-wrong": [("It lost its colour in the wash.", "guild-rules")],
}
#: What is written of the coat, whose own lines its sketch is drawn from.
_COAT = (
    "She turned up the mended sleeve, and the owner felt the seam.",
    "The owner paid once the seam lay flat.",
)
_QUOTED = {
    "tailors_diary": "I sew red over the tear, outside, so that they see where it was mended.",
    "guild_rules": "A fine coat takes thread of its hue, that none see it. Red runs in a wash.",
}


@pytest.fixture
def mending(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A bicycle repair service whose person wrote down how a mender worked, with the passages
    research quoted, and a stand-in for the agent that reads them and judges by them."""
    root = pd.project(tmp_path / "repo")
    world = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer(reads)))
    pd.started(world, "bike-repair")
    write(root, f"{pd.LOCATION}/products/bike-repair/evidence.yaml", _quoted(**_QUOTED))
    parts = {
        part: [{"words": words, "sources": [source]} for words, source in said]
        for part, said in _WRITTEN.items()
    }
    shown = [{"words": words, "sources": ["tailors-diary"]} for words in _COAT]
    things = [{"name": "Red thread", **parts}, {"name": "Mended coat", "how-worked": shown}]
    draft = {"name": "The mender's table", "used-things": things}
    slug = ("--slug", "menders-table")
    ok(world, "place_draft", "bike-repair", *slug, given=json.dumps(draft))
    ok(world, "place_write", "--unreviewed", MENDERS_TABLE, DECIDED)
    return world


def _said_to_them(text: str) -> list[str]:
    """Each message to the person that `text` quotes."""
    quoted_there = re.findall(r"(?:^>.*\n)+", text, re.MULTILINE)
    return [re.sub(r"^> ?", "", each, flags=re.MULTILINE) for each in quoted_there]


def _proposed() -> str:
    """What the person is shown before their yes to the sketch of that example."""
    shown = _said_to_them(_section(_text(TAKING_AFTER), BOTH))
    [proposal] = [each for each in shown if GIVEN in each]
    return proposal


def _alike(words: str) -> str:
    return words.strip(" .").casefold()


def test_the_example_of_what_an_idea_takes_after_runs_as_it_stands(mending: World) -> None:
    """From the thread the tag takes after, to the sketch that shows a real coat as well, its words
    judged, to the person's answer once something that goes against theirs is written. The proposal
    shows each line the sketcher is given, no other, and what goes against the person's words."""
    here = mending
    takes_after, request, confirm = (
        shlex.split(line)[len(PRODUCT.split()) :]
        for line in _fenced(_section(_text(TAKING_AFTER), BOTH))
    )
    named = request[request.index("--elements") + 1 : request.index("--shows")]
    names = [re.sub(r"^bike-repair--el-\d+-", "", each) for each in named]
    elements = [word for name in names for word in ("--element", name, "scene", "Mends things")]
    ok(here, "element_new_together", "bike-repair", *elements, DECIDED)
    ok(here, "element_takes_after_new", *takes_after[3:])
    reviewed(here, "sketch_request_new", *request[3:-1])

    home = f"{pd.LOCATION}/products/bike-repair"
    held = kept(here, f"{home}/bike-repair--rq-001-handing-back.yaml")
    assert held["shows"] == "how-it-was" and len(held["real"]) == 1
    [brought] = kept(here, f"{home}/{held['takes-after']}")["takes-after"]
    proposal = _proposed()
    said, _, rest = proposal.partition(GIVEN)
    assert _alike(brought["take"]) in _alike(said)
    shown = re.findall(r"^- (.*)$", rest.partition("\n\n")[0], re.MULTILINE)
    given = [_alike(each["words"]) for each in brought["lines"] if "words" in each]
    assert [_alike(each) for each in shown[: len(given)]] == given
    [unanswered] = [each for each in brought["lines"] if "nothing" in each]
    assert len(shown) == len(given) + 1
    assert shown[-1].endswith(unanswered["nothing"].replace("-", " "))
    assert [each for each in _COAT if _alike(each) not in _alike(proposal)] == []
    against = _WRITTEN["how-worked"][1][0]
    assert _alike(against) in rest.casefold() and _alike(against) not in given

    sleeves = {"words": "It went on sleeves alone.", "sources": ["guild-rules"]}
    gap = {"used-things": [{"number": 1, "acted-on": [sleeves]}]}
    link = confirm[1]
    assert link in ok(here, "place_draft", MENDERS_TABLE, given=json.dumps(gap))
    ok(here, "place_write", "--unreviewed", MENDERS_TABLE, "--goes-against", link, DECIDED)
    assert link in ok(here, "status")
    ok(here, "confirm", *confirm[1:])
    assert "needs a look" not in ok(here, "status")


def test_each_proposal_of_the_examples_is_as_short_as_asked() -> None:
    """Where one message proposes several, each has its share of it. Each tells its first frame."""
    [most] = re.findall(r"under (\d+) characters", _text(SKETCHING))
    shown = [each for name in (SKETCHING, TAKING_AFTER) for each in _said_to_them(_text(name))]
    proposals = [(each, len(re.findall(r"^1\. ", each, re.MULTILINE))) for each in shown]
    assert sorted(many for _, many in proposals if many) == [1, 1, 1, 2]
    assert [each for each, many in proposals if many and len(each) >= many * int(most)] == []
