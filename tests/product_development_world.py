"""The world product-development's command tests run in: a project where the capability and the
evidence capability's schemas are installed, the commands run through their parsers on a day the
test names, with a person at a terminal or not, and every `pkit` call of the capability's answered
by the in-process `pkit`, so each write is held to the backbone's data validation as a real run
holds it; and a product as the tests set one up, with its factor, intended experience and quality,
its principle use and its product choice, each as a person gives it. What the tests set up alike is
set up once in a process, by the commands themselves, and laid from what they left for each test
after (`set_up_once`)."""

from __future__ import annotations

import contextlib
import copy
import functools
import hashlib
import io
import json
import shutil
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import ModuleType
from typing import Any, Concatenate, ParamSpec, TypeVar

import pytest
from ruamel.yaml import YAML

from tests import adopter_repo
from tests.in_process import CAPABILITIES, route_pkit
from tests.product_development_library import load_named

CAPABILITY = CAPABILITIES / "product-development"

#: The folder the files go in until another is recorded, and the capability's configuration.
LOCATION = "product-development"
CONFIG = ".pkit/capabilities/product-development/project/config.yaml"
PRINCIPLES = f"{LOCATION}/principles"
EVIDENCE = f"{PRINCIPLES}/evidence.yaml"
NUMBERING = f"{LOCATION}/numbering.yaml"

#: The person git names, and the day the commands act on.
PERSON = "A. Person"
DAY = date(2026, 12, 11)

#: The moment a world's first command acts at; each command after acts a second later, so the
#: states a product's shaping keeps stand in the order they were set.
MORNING = datetime(2026, 12, 11, 9, 0, tzinfo=timezone(timedelta(hours=1)))

#: The `_lib` modules the tests read, loaded with the commands so they share them.
LIB_NAMES = (
    *("acting", "all_pictures", "backbone", "browser", "checks", "emitting", "explorer_document"),
    *("explorer_frames", "fetching", "field_open"),
    *("field_comparison", "field_models", "field_pictures", "field_places", "findings"),
    *("fact_answers", "fact_limits", "fact_passages", "fact_questions", "fact_readings"),
    *("fact_judging", "fact_no_review", "fact_run", "fact_sites", "fact_things"),
    *("field_place_keys", "field_place_reviews", "field_place_sureness"),
    *("acts", "field_level_words", "field_said", "levels", "thing_at_level", "walks"),
    *("field_place_pieces", "thing_levels", "thing_relations"),
    *("fact_verdicts", "sketch_judging", "sketch_names"),
    *("sketch_reviews", "sketch_review_files"),
    *("fact_picture_faults", "fact_picture_judging", "sketch_finished_pictures"),
    *("sketch_picture_judging", "sketch_picture_reviews"),
    *("sketch_review_lines", "sketch_proposal", "sketch_readings"),
    *("fact_reviewer", "fingerprint", "holding", "ids", "looking_run", "markup", "model"),
    *("layer_acts", "layer_captions", "layer_document", "layer_frame", "layer_origins"),
    "layer_passages",
    *("layer_real_words", "layer_statements", "sketch_looks"),
    "listing",
    "numbering",
    "origins",
    *("place_beside", "place_file", "place_judging", "place_open_lines", "place_verdicts"),
    *("tie_case", "tie_reviews"),
    *("page_copies", "part_pictures", "picture_description", "picture_limits", "picture_viewer"),
    "redrawing",
    *("research_names", "running", "sentences", "short_names"),
    "site_turns",
    "taken_over",
    *("sketch_alone", "sketch_element_words", "sketch_faults", "sketch_limits", "sketch_marks"),
    "sketch_opening",
    *("sketch_layer_pictures", "sketch_layered", "sketch_layers_page"),
    *("sketch_framed", "sketch_page", "sketch_pictures", "sketch_planted"),
    *("sketch_reading", "sketch_start_pictures", "sketch_states", "sketch_whole_check"),
    *("waiting_descriptions", "writes"),
)

#: The commands, by their scripts' names.
COMMANDS = (
    "confirm",
    "edit_choice",
    "edit_factor",
    "edit_principle",
    "edit_principle_use",
    "edit_quality",
    "element_acts_on_change",
    "element_acts_on_drop",
    "element_acts_on_new",
    "element_change",
    "element_invented_change",
    "element_invented_drop",
    "element_invented_new",
    "element_kind_of_change",
    "element_kind_of_drop",
    "element_kind_of_new",
    "element_mark",
    "element_move",
    "element_new",
    "element_new_scene",
    "element_new_together",
    "element_rename",
    "element_retire",
    "element_takes_after_change",
    "element_takes_after_drop",
    "element_takes_after_new",
    "explore",
    "judge_study",
    "left_out_change",
    "left_out_drop",
    "left_out_new",
    "mark_broken",
    "models_compare",
    "models_draft",
    "models_judge",
    "models_write",
    "new_exploration",
    "new_choice",
    "new_factor",
    "new_principle",
    "new_principle_use",
    "new_product",
    "new_quality",
    "pictures",
    "place_draft",
    "place_judge",
    "place_set_aside",
    "place_show",
    "place_write",
    "record_visibility",
    "research_add",
    "research_allow_pictures",
    "research_look",
    "research_look_again",
    "research_read_passages",
    "research_remove_pictures",
    "research_second_sources",
    "research_set_aside",
    "research_show_pictures",
    "research_state_models",
    "research_state_rights",
    "research_take_in_descriptions",
    "research_take_in_pictures",
    "set_location",
    "shaping_point_add",
    "shaping_point_drop_element",
    "shaping_point_new",
    "shaping_point_reopen",
    "shaping_point_set_aside",
    "shaping_point_settle",
    "shaping_variation_fold_in",
    "shaping_variation_new",
    "shaping_variation_set_aside",
    "shaping_variation_split_off",
    "shaping_variation_try_again",
    "show",
    "sketch_add",
    "sketch_check",
    "sketch_judge",
    "sketch_note_set_aside",
    "sketch_request_judge",
    "sketch_request_new",
    "sketch_request_record_start",
    "sketch_request_redraw",
    "sketch_request_withdraw",
    "sketch_set_aside",
    "sketch_show",
    "sketch_style_change",
    "sketch_take_up",
    "state_experience",
    "status",
    "view_correct",
    "view_keep",
    "view_retire",
    "view_take_up",
)

_LOADED = load_named(*LIB_NAMES, *(f"{name}.py" for name in COMMANDS))
LIB: dict[str, ModuleType] = dict(zip(LIB_NAMES, _LOADED[: len(LIB_NAMES)], strict=True))
SCRIPT: dict[str, ModuleType] = dict(zip(COMMANDS, _LOADED[len(LIB_NAMES) :], strict=True))

#: What a request for a new sketch says it shows, where the test is of something else.
AN_IDEA = ("--shows", "an-idea")

#: A principle's words, as the tests give them.
WORDS = (
    "--title",
    "A missed day keeps progress",
    "--statement",
    "People keep a habit going when one missed day does not wipe out what they built.",
    "--field",
    "psychology of habits",
    "--mechanism",
    "A record that survives a lapse keeps the effort made in view.",
)


def project(root: Path) -> Path:
    """A project at `root` where the capability and the evidence capability are installed, as far as
    their schemas and the manifest's entries, which the data validation binds an evidence file
    through."""
    entries = []
    for name in ("evidence", "product-development"):
        installed = root / ".pkit/capabilities" / name
        installed.mkdir(parents=True)
        shutil.copytree(
            CAPABILITIES / name / "schemas",
            installed / "schemas",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        entries.append(
            {
                "kind": "capability",
                "name": name,
                "manifest": f".pkit/capabilities/{name}/project/manifest.yaml",
            }
        )
    write(root, ".pkit/manifest.yaml", {"schema_version": 1, "components": entries})
    (root / ".pkit/decisions").mkdir()
    return root


def read(root: Path, rel: str) -> Any:
    """The file `rel`'s YAML, read safely."""
    return YAML(typ="safe").load((root / rel).read_text(encoding="utf-8"))


def write(root: Path, rel: str, data: Any) -> None:
    """Write `data` as the YAML file `rel`, as a person editing by hand might."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as out:
        YAML().dump(data, out)


def study(root: Path, slug: str) -> None:
    """Add a study to the principles' evidence file, as `pkit evidence add` would."""
    held = read(root, EVIDENCE)
    held["records"].append(
        {
            "id": slug,
            "source_url": f"https://example.org/{slug}",
            "fetched_at": "2026-12-01",
            "excerpt": "People who missed a day kept going when their streak was kept.",
        }
    )
    write(root, EVIDENCE, held)


@dataclass
class Run:
    """A command's run: its exit code, what it printed, and each question it asked."""

    code: int
    out: str
    err: str
    asked: list[str] = field(default_factory=list)


@dataclass
class World:
    """A project, and the in-process `pkit` every call of the capability's goes to."""

    root: Path
    pkit: Any
    ticks: int = 0

    def run(
        self,
        command: str,
        *argv: str,
        terminal: bool = False,
        answers: Sequence[bool] = (),
        who: str | None = PERSON,
        on: date = DAY,
        given: str = "",
    ) -> Run:
        """Run the command `command` with `argv`, `given` on its standard input, a person at the
        terminal answering `answers` in turn where `terminal`, a second after the run before it."""
        at = MORNING + timedelta(seconds=self.ticks)
        self.ticks += 1
        left = list(answers)
        asked: list[str] = []

        def ask(question: str) -> bool:
            asked.append(question)
            return left.pop(0)

        ctx = LIB["acting"].Context(
            root=self.root,
            on=on,
            terminal=terminal,
            ask=ask,
            out=io.StringIO(),
            err=io.StringIO(),
            whom=lambda: who,
            check=LIB["running"].whole_check,
            at=at,
            given=lambda: given,
        )
        script = SCRIPT[command]
        code = LIB["acting"].invoke(script.parser(), script.run, argv, ctx)
        return Run(code, ctx.out.getvalue(), ctx.err.getvalue(), asked)

    def read(self, rel: str) -> Any:
        return read(self.root, rel)

    def first_principle(self, origin: str = "habits-lab") -> str:
        """Start the first principle, and return its id."""
        return _first_principle(self, origin)


def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    """A fresh project, with no location recorded and no file of the capability's yet."""
    root = project(tmp_path / "repo")
    return World(root, route_pkit(monkeypatch, LIB["backbone"]))


# --- what the tests set up alike, set up once ------------------------------------------------


def snapshot(root: Path) -> dict[str, bytes]:
    """Every file of the project but the installed capabilities', with its bytes."""
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file() and "schemas" not in path.parts
    }


@dataclass(frozen=True)
class _SetUp:
    """What setting a world up left: its files, the seconds its commands took it on, and what the
    setting-up gave."""

    files: dict[str, bytes]
    ticks: int
    gave: Any


#: What each setting-up left, by its name, what it was given and the world it started from.
_SET_UP: dict[str, _SetUp] = {}


P = ParamSpec("P")
T = TypeVar("T")


def set_up_once(
    build: Callable[Concatenate[World, P], T],
) -> Callable[Concatenate[World, P], T]:
    """`build`, a module-level function that sets a world up through the commands, run for real the
    first time in this process that a world of the same files and moment is given to it with the
    same words. Each world after takes the files that run left, so a test pays for the commands it
    is about and not for those before them. A test that patches the code does so after it."""
    name = f"{build.__module__}.{build.__qualname__}"
    if "<" in name:
        raise ValueError(f"{name} is no module-level function, and shares its name with others")

    @functools.wraps(build)
    def set_up(here: World, *args: P.args, **kwargs: P.kwargs) -> T:
        before = snapshot(here.root)
        start = {rel: hashlib.sha256(data).hexdigest() for rel, data in before.items()}
        words = json.dumps([name, args, kwargs, here.ticks, start], sort_keys=True)
        key = hashlib.sha256(words.encode("utf-8")).hexdigest()
        watch = adopter_repo.template_watch
        if watch is not None:
            watch.used(key)
        left = _SET_UP.get(key)
        if left is None:
            with watch.building(key) if watch is not None else contextlib.nullcontext():
                gave = build(here, *args, **kwargs)
            _SET_UP[key] = _SetUp(snapshot(here.root), here.ticks, copy.deepcopy(gave))
            return gave
        for rel in before.keys() - left.files.keys():
            (here.root / rel).unlink()
        for rel, data in left.files.items():
            if before.get(rel) != data:
                (here.root / rel).parent.mkdir(parents=True, exist_ok=True)
                (here.root / rel).write_bytes(data)
        here.ticks = left.ticks
        return copy.deepcopy(left.gave)

    return set_up


def ok(here: World, command: str, *argv: str, given: str = "") -> str:
    """Run a command that must succeed, with `given` on its standard input, and return what it
    printed."""
    done = here.run(command, *argv, given=given)
    assert done.code == 0, done.err
    return done.out


@set_up_once
def _first_principle(here: World, origin: str) -> str:
    ok(here, "new_principle", *WORDS, "--origin", origin)
    return f"{origin}--pri-001"


# --- a product, as the tests set one up ------------------------------------------------------

PRODUCT = "habit-app"
FOLDER = f"{LOCATION}/products/{PRODUCT}"
EVIDENCE_OF_PRODUCT = f"{FOLDER}/evidence.yaml"
EXPERIENCE = f"{PRODUCT}--experience"
EXPERIENCE_FILE = f"{FOLDER}/{EXPERIENCE}.yaml"
FACTOR = f"{PRODUCT}--fa-001"
FACTOR_FILE = f"{FOLDER}/{FACTOR}.yaml"
FACTOR_RESEARCH = f"{FOLDER}/{FACTOR}.research.yaml"
QUALITY = f"{PRODUCT}--qu-001"
QUALITY_FILE = f"{FOLDER}/{QUALITY}.yaml"
PRINCIPLE = "habits-lab--pri-001"

#: The flag by which an agent says the person decided.
DECIDED = "--person-decided"

#: Another person, and a later day, for a judgement given again.
OTHER = "B. Other"
LATER = date(2026, 12, 14)

#: A factor's words, as the tests give them.
FACTOR_WORDS = (
    "--title",
    "Phones nudge less",
    "--statement",
    "People silence more of their phones' notifications than they did.",
    "--kind",
    "shift",
)

#: An intended experience's words, as the tests give them.
EXPERIENCE_WORDS = (
    "--intended",
    "People feel a habit they chose is theirs.",
    "--interaction",
    "Opening the app shows what they built before anything they missed.",
)

#: A quality's words, as the tests give them.
QUALITY_WORDS = ("--title", "forgiving", "--statement", "A missed day costs nothing built.")


def kept(here: World, rel: str) -> Any:
    """The file `rel`'s YAML, which the commands must have written."""
    assert (here.root / rel).is_file(), f"`{rel}` was not written"
    return read(here.root, rel)


@set_up_once
def started(here: World, product: str = PRODUCT) -> None:
    ok(here, "new_product", product)


@set_up_once
def with_factor(here: World) -> None:
    started(here)
    ok(here, "new_factor", PRODUCT, *FACTOR_WORDS, DECIDED)


@set_up_once
def with_experience(here: World) -> None:
    started(here)
    with_experience_on(here)


@set_up_once
def with_experience_on(here: World) -> None:
    """Add a factor and a principle to the product already started, and state its experience."""
    ok(here, "new_factor", PRODUCT, *FACTOR_WORDS, DECIDED)
    here.first_principle()
    ok(
        here,
        "state_experience",
        PRODUCT,
        *EXPERIENCE_WORDS,
        "--answers",
        FACTOR,
        PRINCIPLE,
        DECIDED,
    )


def factor_study(here: World, slug: str) -> None:
    """Add a study to the product's evidence file, as `pkit evidence add` would."""
    held = kept(here, EVIDENCE_OF_PRODUCT)
    held["records"].append(
        {
            "id": slug,
            "source_url": f"https://example.org/{slug}",
            "fetched_at": "2026-12-01",
            "excerpt": "Most people silenced the notifications of at least half their apps.",
        }
    )
    write(here.root, EVIDENCE_OF_PRODUCT, held)


def judged_by(data: Any) -> tuple[str, str]:
    """Who a record keeps as having judged it, and the day."""
    return data["by"], str(data["on"])


def check_findings(here: World) -> list[tuple[str, str]]:
    """The check's findings on the project, as each one's label and place."""
    return [(f.label, f.location) for f in LIB["checks"].check(here.root).findings]


# --- a principle use and a product choice, as the tests set them up ---------------------------

USE = f"{PRODUCT}--pu-001"
USE_FILE = f"{FOLDER}/{USE}.yaml"
USE_FINDINGS = f"{FOLDER}/{USE}.findings.yaml"
CHOICE = f"{PRODUCT}--ch-001"
CHOICE_FILE = f"{FOLDER}/{CHOICE}.yaml"

#: The principle's title, as the tests give it.
PRINCIPLE_TITLE = "A missed day keeps progress"

#: A principle use's argument, as the tests give it.
MECHANISM = "Opening on progress kept through a missed day keeps the effort in view."
OUTCOME = "People who miss a day open the app the next day."
USE_WORDS = ("--principle", PRINCIPLE, "--mechanism", MECHANISM, "--outcome", OUTCOME)

#: A product choice's words, as the tests give them.
CHOICE_WORDS = (
    "--title",
    "Progress first",
    "--statement",
    "The home screen shows the days kept before the days missed.",
)


@set_up_once
def argued(here: World) -> None:
    """A product with its factor, a principle, its intended experience and a principle use."""
    with_experience(here)
    ok(here, "new_principle_use", PRODUCT, *USE_WORDS, DECIDED)


@set_up_once
def chosen(here: World) -> None:
    """`argued`, with a quality and a product choice resting on the principle use and quality."""
    argued(here)
    ok(here, "new_quality", PRODUCT, *QUALITY_WORDS)
    ok(here, "new_choice", PRODUCT, *CHOICE_WORDS, "--rests-on", USE, QUALITY, DECIDED)


def principle_study(here: World, verdict: str) -> None:
    """A study of the principle, with the person's `verdict` on it."""
    study(here.root, "streak-study")
    ok(here, "judge_study", PRINCIPLE, "streak-study", verdict, DECIDED)
