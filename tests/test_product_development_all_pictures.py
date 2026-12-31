"""All the field pictures of a product, as `all_pictures` collects them for the page and the sketch
explorer (product-development DEC-010 point 10): each kept picture once and no removed one, with
what the page of its report is given of it; the reports in groups by the one model a question names;
short names; labels, which `pkit product show` leads from to one picture, and the check's errors
where a number was given twice. The café's report is laid down again under other ids and questions,
so no page is asked here and no agent looks."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_field_place import BAR, LEVER
from tests.product_development_models import FAEMA, MOVED, with_models
from tests.product_development_viewer import EXPLORATION, FOLDER, PICTURES, PRODUCT, REPORT, Viewer
from tests.product_development_world import DECIDED, World, check_findings, ok, read, write

SECOND = f"{PRODUCT}--ex-002-milan-cafes"
SECOND_WORDS = (
    *("--slug", "milan-cafes", "--field", "How the cafés of Milan set up their bars"),
    *("--cover", "Where things stood", "--depth", "overview", "--purpose", "To place the lights"),
)

PUMP = f"{EXPLORATION}--02-faema-e61-pump"
SHARED = f"{EXPLORATION}--03-shared-parts"
SEALS = f"{EXPLORATION}--04-e61-seals"
LONG_LEVER = f"{EXPLORATION}--05-lever-length"
LIGHTS = f"{SECOND}--01-bar-lights"

#: What each report asked. The E61 is a model set aside for the Faema E61.
ASKED = {
    PUMP: "How did the pump of the Faema E61 work?",
    SHARED: "Which parts did the Gaggia Classica and the Faema E61 share?",
    SEALS: "Why did the E61's seals leak?",
    LONG_LEVER: "How long was the lever of the Gaggia Classica?",
    LIGHTS: "Where did the lights of the bar hang?",
}
CODES = ("pic-001", "pic-002", "pic-003")

#: The page of all the product's pictures.
PAGE = f"{pd.LIB['all_pictures'].WORKSPACE}/{PRODUCT}.html"


def report_like(here: World, report_id: str, question: str) -> None:
    """Lay down the café's report, its record and its pictures' files once more, as `report_id`,
    which asks `question`."""
    exploration, _, _ = report_id.rpartition("--")
    notes = f"{pd.LOCATION}/products/{report_id.split('--', 1)[0]}/notes"
    for suffix in (".yaml", ".pictures.yaml"):
        text = (here.root / f"{FOLDER}/notes/{REPORT}{suffix}").read_text(encoding="utf-8")
        laid = here.root / f"{notes}/{report_id}{suffix}"
        laid.parent.mkdir(parents=True, exist_ok=True)
        laid.write_text(
            text.replace(REPORT, report_id).replace(EXPLORATION, exploration), encoding="utf-8"
        )
    note = f"{notes}/{report_id}.yaml"
    write(here.root, note, {**read(here.root, note), "question": question})
    folder = here.root / folder_of(report_id)
    folder.mkdir(parents=True)
    for file in (here.root / PICTURES).glob("*.png"):
        (folder / file.name).write_bytes(file.read_bytes())


def folder_of(report_id: str) -> str:
    """The folder of the report's pictures on this computer."""
    exploration, _, part = report_id.rpartition("--")
    return f"{Path(PICTURES).parents[1]}/{exploration}/{part.partition('-')[2]}"


def record_of(report_id: str) -> str:
    return f"{FOLDER}/notes/{report_id}.pictures.yaml"


@pd.set_up_once
def with_many_reports(here: World) -> None:
    """The café with its models and places, five more reports and a second exploration."""
    with_models(here)
    ok(here, "new_exploration", PRODUCT, *SECOND_WORDS, DECIDED)
    for report_id, question in ASKED.items():
        report_like(here, report_id, question)


@pytest.fixture
def bare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    return World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))


@pytest.fixture
def here(bare: World) -> World:
    with_many_reports(bare)
    return bare


def held(here: World) -> Any:
    return pd.LIB["model"].read(here.root, pd.LOCATION)


def collected(here: World) -> Any:
    return pd.LIB["all_pictures"].of_product(here.root, held(here), PRODUCT)


def how_many(here: World) -> int:
    return pd.LIB["all_pictures"].how_many(held(here), PRODUCT)


def reports(here: World) -> dict[str, Any]:
    """Each report collected, by its id."""
    return {
        report.id: report
        for exploration in collected(here).explorations
        for group in exploration.groups
        for report in group.reports
    }


def pictures(here: World) -> dict[str, Any]:
    """Each picture collected, by its id, none of them twice."""
    found = [picture for report in reports(here).values() for picture in report.pictures]
    by_id = {picture.id: picture for picture in found}
    assert len(by_id) == len(found)
    return by_id


def picture(here: World, picture_id: str) -> Any:
    """The picture `picture_id`, which must be collected."""
    found = pictures(here)
    assert picture_id in found
    return found[picture_id]


def under(here: World, report_id: str) -> list[str | None]:
    """The model of each group the report stands in."""
    return [model for each in groups(here) for model, found in each if report_id in found]


def groups(here: World) -> list[list[tuple[str | None, list[str]]]]:
    """The groups of each exploration, each with the model it is about and its reports."""
    return [
        [(group.model, [each.id for each in group.reports]) for group in exploration.groups]
        for exploration in collected(here).explorations
    ]


def remove(here: World, report_id: str, code: str) -> None:
    ok(here, "research_remove_pictures", report_id, "--picture", code, DECIDED)


# --- which pictures ---------------------------------------------------------------------------


def test_every_kept_picture_of_the_product_comes_once_and_no_removed_one(here: World) -> None:
    every = {f"{report_id}--{code}" for report_id in (REPORT, *ASKED) for code in CODES}
    assert pictures(here).keys() == every
    remove(here, PUMP, "pic-002")
    assert pictures(here).keys() == every - {f"{PUMP}--pic-002"}


def test_the_count_is_that_of_the_pictures_collected_and_opens_no_file(here: World) -> None:
    remove(here, PUMP, "pic-002")
    assert how_many(here) == len(pictures(here)) == 17
    for file in (here.root / PICTURES).parents[1].rglob("*.png"):
        file.unlink()
    assert how_many(here) == 17


def test_a_report_set_aside_stays(here: World) -> None:
    before = groups(here)
    ok(here, "research_set_aside", PUMP, DECIDED)
    assert groups(here) == before and PUMP in str(before)


def test_a_report_and_an_exploration_left_with_no_picture_are_left_out(here: World) -> None:
    for code in CODES:
        remove(here, LIGHTS, code)
    assert [each.id for each in collected(here).explorations] == [EXPLORATION]


def test_a_picture_comes_with_all_the_page_of_its_report_is_given_of_it(here: World) -> None:
    kept = pd.LIB["waiting_descriptions"].shown(here.root, held(here), REPORT)
    found = pictures(here).values()
    assert [each.kept for each in found if each.id.startswith(REPORT)] == list(kept)
    bar = picture(here, BAR)
    assert [each.thing.id for each in bar.at_places] == [LEVER, MOVED]
    assert bar.unnumbered.startswith("No numbers")
    assert picture(here, f"{PUMP}--pic-001").at_places == ()


def test_a_picture_comes_with_the_sentences_of_its_report_that_cite_its_page(here: World) -> None:
    note = f"{FOLDER}/notes/{REPORT}.yaml"
    data = here.read(note)
    page = data["pictures"][0]["page"]
    write(here.root, note, data | {"findings": f"The lever was long [ev:{page}]. It rained."})
    assert picture(here, BAR).cited == ("The lever was long.",)


def test_a_picture_says_whether_it_is_in_the_project_on_this_computer_or_not_here(
    here: World,
) -> None:
    ok(here, "record_visibility", "private", DECIDED)
    ok(here, "research_take_in_pictures", REPORT, DECIDED)
    (here.root / Path(PICTURES).parents[1] / EXPLORATION / "faema-e61-pump/pic-001.png").unlink()
    taken_in, here_alone = picture(here, BAR), picture(here, f"{PUMP}--pic-002")
    assert (taken_in.lies, taken_in.in_project) == ("in-project", True)
    assert (here_alone.lies, here_alone.in_project) == ("on-this-computer", False)
    assert picture(here, f"{PUMP}--pic-001").lies == "not-here"


def test_a_picture_goes_by_the_short_name_of_its_look_and_one_without_by_its_title(
    here: World,
) -> None:
    record = here.read(record_of(PUMP))
    named, older = (each["description"] for each in record["pictures"][:2])
    named |= {"title": "Pump below the bar, seen from the left", "short-name": "Pump"}
    older["title"] = "Lever machine, seen from the left"
    del older["short-name"]
    write(here.root, record_of(PUMP), record)
    assert picture(here, f"{PUMP}--pic-001").short_name == "Pump"
    assert picture(here, f"{PUMP}--pic-002").short_name == "Lever machine"


# --- in groups --------------------------------------------------------------------------------


def test_a_report_stands_under_the_one_model_its_question_names_and_the_others_first(
    here: World,
) -> None:
    assert groups(here) == [
        [
            (None, [REPORT, SHARED]),
            ("Gaggia Classica", [LONG_LEVER]),
            ("Faema E61", [PUMP, SEALS]),
        ],
        [(None, [LIGHTS])],
    ]


@pytest.mark.parametrize(
    ("question", "model"),
    [
        ("How was the FAEMA E61, once fitted, worked?", "Faema E61"),
        ("How were lever machines worked?", "Lever machines"),
        ("How was the Faema E61/B worked?", None),
        ("How was the Faema worked?", None),
        ("How was the machine of the old bar worked beside the Faema E61?", None),
        ("How did the E61 become the Faema E61?", "Faema E61"),
    ],
    ids=[
        "whatever-its-case-and-signs",
        "a-group-of-types",
        "another-word",
        "a-part-of-the-name",
        "beside-one-set-aside-for-nothing",
        "by-both-its-names",
    ],
)
def test_a_model_is_named_in_whole_words_alone(
    here: World, question: str, model: str | None
) -> None:
    file = f"{FOLDER}/notes/{LONG_LEVER}.yaml"
    write(here.root, file, {**here.read(file), "question": question})
    assert under(here, LONG_LEVER) == [model]


def test_a_longer_name_is_not_read_as_the_shorter_one_within_it(here: World) -> None:
    file = f"{FOLDER}/{PRODUCT}--field-models.yaml"
    listed = here.read(file)
    [faema] = [each for each in listed["models"] if each["id"] == FAEMA]
    later = {**faema, "id": f"{PRODUCT}--mo-008-faema-e61-legend", "name": "Faema E61 Legend"}
    listed["models"].append({key: value for key, value in later.items() if key != "ties"})
    write(here.root, file, listed)
    note = f"{FOLDER}/notes/{LONG_LEVER}.yaml"
    asked = "How was the Faema E61 Legend worked?"
    write(here.root, note, {**here.read(note), "question": asked})
    assert under(here, LONG_LEVER) == ["Faema E61 Legend"]


def test_where_all_reports_are_about_one_model_there_is_no_group_to_show(here: World) -> None:
    file = f"{FOLDER}/notes/{LIGHTS}.yaml"
    write(here.root, file, {**here.read(file), "question": "Where did the Faema E61 stand?"})
    assert groups(here)[1:] == [[(None, [LIGHTS])]]


# --- short names ------------------------------------------------------------------------------


def test_explorations_and_reports_go_by_their_numbers_short_names_and_sentences(
    here: World,
) -> None:
    explorations = [
        (each.number, each.id, each.short_name, each.sentence)
        for each in collected(here).explorations
    ]
    assert explorations == [
        (1, EXPLORATION, "Espresso machines", "How old espresso machines were worked"),
        (2, SECOND, "Milan cafés", "How the cafés of Milan set up their bars"),
    ]
    named = [
        (each.number, each.id, each.short_name, each.question) for each in reports(here).values()
    ]
    assert (2, PUMP, "Faema E61 pump", ASKED[PUMP]) in named


@pytest.mark.parametrize(
    ("slug", "sentence", "name"),
    [
        ("e-bike-batteries", "How do e-bike batteries fail?", "E-bike batteries"),
        ("baristas-side", "What stood on the barista's side?", "Barista's side"),
        ("old-levers", "Levers of old: were the levers long?", "Old levers"),
        ("faema-levers", "Faema's levers: how long were they?", "Faema levers"),
        ("steam-taps", "What let the steam out?", "Steam taps"),
        ("steam-taps", "", "Steam taps"),
    ],
    ids=[
        "one-word-of-several-parts",
        "an-apostrophe",
        "a-capital-by-its-place-alone",
        "a-possessive",
        "a-word-the-sentence-lacks",
        "no-sentence",
    ],
)
def test_a_short_name_is_the_ids_last_part_in_the_words_of_its_sentence(
    slug: str, sentence: str, name: str
) -> None:
    of = pd.LIB["research_names"].of
    assert of(f"cafe--ex-001-{slug}", sentence) == name
    assert of(f"{EXPLORATION}--01-{slug}", sentence) == name


# --- labels -----------------------------------------------------------------------------------


def test_a_label_holds_the_three_numbers_and_stays_when_reports_come_and_pictures_go(
    here: World,
) -> None:
    before = {picture_id: each.label for picture_id, each in pictures(here).items()}
    assert before.get(BAR) == "pic-1-1-1" and before.get(f"{LIGHTS}--pic-003") == "pic-2-1-3"
    assert len(set(before.values())) == len(before)
    report_like(here, f"{EXPLORATION}--06-cups", "Where did the cups stand?")
    remove(here, REPORT, "pic-001")
    after = {picture_id: each.label for picture_id, each in pictures(here).items()}
    del before[BAR]
    assert before.items() <= after.items()


def test_show_leads_from_a_label_to_the_picture_and_its_report(here: World) -> None:
    said = ok(here, "show", "pic-1-2-3")
    assert f"id: {PUMP}--pic-003\n" in said
    assert f"report: {PUMP}  {ASKED[PUMP]}\n" in said


def test_a_label_still_leads_to_a_picture_that_was_removed_and_says_so(here: World) -> None:
    remove(here, PUMP, "pic-003")
    said = ok(here, "show", "pic-1-2-3")
    assert f"id: {PUMP}--pic-003\n" in said and f"removed by {pd.PERSON}" in said


@pytest.mark.parametrize("label", ["pic-1-2-9", "pic-1-02-3", "pic-003"])
def test_what_is_no_pictures_label_is_refused(here: World, label: str) -> None:
    done = here.run("show", label)
    assert (done.code, done.out) == (1, "") and f"`{label}`" in done.err


def test_a_label_two_products_hold_is_refused_with_the_picture_of_each(here: World) -> None:
    ok(here, "new_product", "tea-house")
    other = "tea-house--ex-001-kettles--02-spouts"
    report_like(here, other, "How did the spout pour?")
    done = here.run("show", "pic-1-2-3")
    assert (done.code, done.out) == (1, "")
    assert f"`{PUMP}--pic-003`" in done.err and f"`{other}--pic-003`" in done.err
    assert f"id: {LIGHTS}--pic-003\n" in ok(here, "show", "pic-2-1-3")


# --- numbers given twice, and records that disagree -------------------------------------------


def numbers_twice(here: World) -> list[str]:
    """Each file the check finds to hold a number given twice."""
    return [place for label, place in check_findings(here) if label == "number"]


def test_two_explorations_or_two_reports_of_one_with_one_number_are_errors(here: World) -> None:
    assert numbers_twice(here) == []
    twin = f"{PRODUCT}--ex-002-steam-taps"
    exploration = here.read(f"{FOLDER}/{SECOND}.yaml")
    write(here.root, f"{FOLDER}/{twin}.yaml", exploration | {"id": twin})
    report = f"{EXPLORATION}--02-pump-switch"
    report_like(here, report, "Where was the switch?")
    assert numbers_twice(here) == [f"{FOLDER}/{twin}.yaml", f"{FOLDER}/notes/{report}.yaml"]


def refused(here: World) -> str:
    with pytest.raises(pd.LIB["writes"].Refused) as caught:
        collected(here)
    return str(caught.value)


def test_pictures_one_label_names_are_refused_with_both(here: World) -> None:
    twin = f"{EXPLORATION}--02-pump-switch"
    report_like(here, twin, "Where was the switch?")
    said = refused(here)
    assert f"`{PUMP}--pic-" in said and f"`{twin}--pic-" in said


def test_a_record_with_no_report_is_refused_and_never_left_out_unsaid(here: World) -> None:
    (here.root / f"{FOLDER}/notes/{PUMP}.yaml").unlink()
    assert record_of(PUMP) in refused(here)


def test_a_report_whose_record_lacks_a_picture_it_keeps_is_refused(here: World) -> None:
    record = here.read(record_of(PUMP))
    del record["pictures"][1]
    write(here.root, record_of(PUMP), record)
    said = refused(here)
    assert "pic-002" in said and PUMP in said


def test_a_product_with_no_picture_has_no_exploration_to_show(bare: World) -> None:
    ok(bare, "new_product", PRODUCT)
    assert collected(bare).explorations == () and how_many(bare) == 0
