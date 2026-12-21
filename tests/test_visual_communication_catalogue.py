"""The catalogue of cases (visual-communication DEC-092): a top that marks one list field as
its catalogue's, the cases a piece's `cases` spreads of each component the list names, as
`:cases` gives them to the top's own drawing, their ids, labels, traces and sources, the
word `all` on a piece's `modes`, and what the check finds of a catalogue.

The engine's tests draw through `FakeEnv`, the foundations' catalogue read from the version
being built. The tests of a piece build a project in the test's own folder, with the
foundations being built and the test brand.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests import test_visual_communication_pipeline as pipeline_tests
from tests.in_process import load
from tests.visual_communication_project import (
    FOUNDATIONS,
    TEST_BRAND,
    bound,
    copy_library,
    project,
    write,
    write_list,
    write_piece,
    yaml_text,
)
from tests.visual_engine import (
    ROLES,
    VERSIONS,
    FakeEnv,
    block,
    codes,
    draw,
    layout,
    scene,
    seam,
    top,
)

catalogue, catalogue_checks, checks, pl, resolver_modes = load(
    "visual-communication", "catalogue", "catalogue_checks", "checks", "pipeline", "resolver_modes"
)

#: The roles the foundations' catalogue reads beside the test brand's.
CATALOGUE_ROLES = {
    "type.code": ROLES["type.body"],
    "type.strong": {**ROLES["type.body"], "fontWeight": 600},
    "size.site": ROLES["size.slide"],
}

#: The colour families the button paints with, by `:colour`: its own, and its disabled state's.
FAMILIES = {
    "blue": {"fill": "background", "line": "background", "text": "text-primary"},
    "neutral": {"fill": "text-secondary", "line": "background", "text": "text-primary"},
}

#: A button of the lab: its label, two options and a state.
BUTTON = block(
    {
        "box": {"box": {"fill": ":colour.fill"}, "width": "=:width", "height": "=:height"},
        "label": {"text": {"content": "label", "style": "type.body", "fill": ":colour.text"}},
    },
    fields={"label": {"type": "string"}},
    options={"size": ["small", "large"], "tone": ["plain", "strong"]},
    states={"disabled": {"colour": "neutral"}},
    colour="blue",
    preferred={"width": "=label.width", "height": "=label.height"},
)

#: A block whose width is its place in the list it is drawn in, in large spaces.
PLACED = block(
    {"box": {"box": {"fill": "background"}, "width": "=@space.4 * :index", "height": "=@space.2"}},
    preferred={"height": "=@space.2"},
)


def drawn(content: dict[str, Any], cases: Any = None) -> Any:
    """The scene of the foundations' catalogue of `content`, its cases as `cases` set them,
    with the lab's button and its block that reads its place."""
    return scene.compute_scene(
        piece="test-piece",
        top="foundations/catalogue",
        content=content,
        language="en",
        lock=dict(VERSIONS),
        size_key="default",
        seam_version=seam.SEAM_VERSION,
        env=FakeEnv(
            components={"lab/button": BUTTON, "lab/placed": PLACED},
            roles=CATALOGUE_ROLES,
            families=FAMILIES,
        ),
        facts=layout.stand_ins("draft"),
        cases=catalogue.settings_of(cases),
    )


def case_ids(result: Any, entry: str) -> list[str]:
    """The ids of the cases an entry of the catalogue draws, in order."""
    found = result.scene.find(f"catalogue/components{entry}")
    assert found is not None
    [cases] = [child for child in found.children if child.id.endswith("/cases")] or [found]
    return [
        child.id.rsplit("[", 1)[1].rstrip("]")
        for child in cases.children
        if child.id.rsplit("/", 1)[-1].startswith("cases[")
    ]


def labels(result: Any, entry: str) -> list[str]:
    """The label of each case an entry of the catalogue draws, in order."""
    return [
        result.scene.find(f"catalogue/components{entry}/cases[{case}]/label").properties["text"]
        for case in case_ids(result, entry)
    ]


BUTTON_ITEM = {"id": "go", "use": "lab/button", "label": "Go"}

# -- the cases a piece's settings spread (DEC-092 point 2)


def test_a_catalogue_draws_each_component_in_its_normal_case_where_the_piece_sets_no_cases() -> (
    None
):
    result = drawn({"components": [BUTTON_ITEM, {"use": "lab/button", "label": "Two"}]})

    assert codes(result) == []
    assert case_ids(result, "[go]") == ["normal"]
    assert labels(result, "[go]") == ["normal"]
    assert case_ids(result, "#2") == ["normal"]
    case = result.scene.find("catalogue/components[go]/cases[normal]/case")
    assert case.properties["component"] == "lab/button"


def test_cases_alone_draw_the_normal_case_then_each_state_and_each_other_word_alone() -> None:
    result = drawn(
        {"components": [{**BUTTON_ITEM, "tone": "strong"}]},
        {"states": True, "options": True},
    )

    assert codes(result) == []
    assert case_ids(result, "[go]") == ["normal", "state_disabled", "size_large", "tone_plain"]
    assert labels(result, "[go]") == [
        "size: small, tone: strong",
        "disabled, size: small, tone: strong",
        "size: large, tone: strong",
        "size: small, tone: plain",
    ]


def test_cases_together_draw_every_combination_and_full_sets_both_together() -> None:
    together = drawn(
        {"components": [BUTTON_ITEM]}, {"states": True, "options": True, "cross": "together"}
    )
    full = drawn({"components": [BUTTON_ITEM]}, "full")

    expected = [
        "normal",
        "tone_strong",
        "size_large",
        "size_large_tone_strong",
        "state_disabled",
        "state_disabled_tone_strong",
        "state_disabled_size_large",
        "state_disabled_size_large_tone_strong",
    ]
    assert case_ids(together, "[go]") == expected
    assert case_ids(full, "[go]") == expected
    assert codes(together) == codes(full) == []


def test_a_case_draws_the_component_in_its_state_and_its_words() -> None:
    result = drawn({"components": [BUTTON_ITEM]}, "full")

    entry = "catalogue/components[go]/cases"
    case = result.scene.find(f"{entry}[state_disabled_size_large]/case")
    box = result.scene.find(f"{entry}[state_disabled_size_large]/case/box")
    normal = result.scene.find(f"{entry}[normal]/case/box")
    assert case.properties["options"] == {"size": "large", "tone": "plain"}
    assert case.sources["options.size"] == "case:state_disabled_size_large"
    assert (normal.properties["fill"], box.properties["fill"]) == ("background", "text-secondary")
    assert box.sources["fill"] == "case:state_disabled_size_large"


# -- traces and sources (DEC-092 point 4)


def test_a_case_s_fields_are_sourced_from_the_item_and_its_label_from_the_case() -> None:
    result = drawn({"components": [BUTTON_ITEM]}, {"options": True})

    entry = "catalogue/components[go]"
    named = result.scene.find(f"{entry}/component").properties["paragraphs"][0][0]
    label = result.scene.find(f"{entry}/cases[size_large]/label").properties["paragraphs"][0][0]
    text = result.scene.find(f"{entry}/cases[size_large]/case/label").properties["paragraphs"]
    assert named["sources"]["text"] == "content:components[go].use"
    assert label["sources"]["text"] == "case:size_large"
    assert text[0][0]["sources"]["text"] == "content:components[go].label"


def test_a_component_reading_its_place_reads_one_in_a_case() -> None:
    result = drawn({"components": [BUTTON_ITEM, {"use": "lab/placed"}]})

    box = result.scene.find("catalogue/components#2/cases[normal]/case/box")
    assert codes(result) == []
    assert box.properties["width"] == ROLES["space.4"]["value"]


# -- what a component may and may not declare (DEC-092 points 1 and 5)


def test_a_part_reading_cases_in_a_top_that_marks_no_list_is_a_fault_of_its_shape() -> None:
    lab = top({"entries": {"repeat": ":cases", "draw": "lab/placed", "width": "=:width"}})

    result = draw({}, components={"lab/top": lab, "lab/placed": PLACED})

    assert "cases-read" in codes(result)


def test_a_part_repeating_over_the_marked_list_itself_is_a_fault_of_its_shape() -> None:
    lab = top(
        {"items": {"repeat": "items", "draw": "lab/placed", "width": "=:width"}},
        fields={"items": {"type": "array", "items": {"type": "object"}, "x-pkit-catalogue": True}},
    )

    result = draw({"items": [{}]}, components={"lab/top": lab, "lab/placed": PLACED})

    assert "cases-list" in codes(result)


@pytest.mark.parametrize(
    ("fields", "said"),
    [
        (
            {
                "a": {"type": "array", "items": {"type": "object"}, "x-pkit-catalogue": True},
                "b": {"type": "array", "items": {"type": "object"}, "x-pkit-catalogue": True},
            },
            "a top marks one list as its catalogue's",
        ),
        ({"a": {"type": "string", "x-pkit-catalogue": True}}, "and no list field"),
        (
            {
                "a": {
                    "type": "object",
                    "properties": {"b": {"type": "array", "items": {}, "x-pkit-catalogue": True}},
                }
            },
            "only a top's own list field takes the mark",
        ),
    ],
)
def test_a_mark_a_top_cannot_hold_is_a_fault_of_its_shape(
    fields: dict[str, Any], said: str
) -> None:
    lab = top({}, fields=fields)

    result = draw({}, components={"lab/top": lab})

    assert any(f.code == "component-shape" and said in f.message for f in result.findings)


def test_a_mark_on_a_component_that_is_no_top_is_a_fault_of_its_shape() -> None:
    marked = block(
        {}, fields={"a": {"type": "array", "items": {"type": "object"}, "x-pkit-catalogue": True}}
    )
    lab = top({"one": {"use": "lab/marked", "width": "=:width"}})

    result = draw({}, components={"lab/top": lab, "lab/marked": marked})

    assert any("is no top component" in f.message for f in result.findings)


# -- the settings a piece gives (DEC-092 point 2)


@pytest.mark.parametrize(
    "value",
    ["some", {"states": "yes"}, {"cross": "across"}, {"colours": True}, ["full"]],
)
def test_settings_of_no_shape_are_refused(value: Any) -> None:
    assert catalogue.settings_problem(value) is not None


def test_full_sets_states_and_options_together() -> None:
    assert catalogue.settings_of("full") == catalogue.Settings(True, True, "together")
    assert catalogue.settings_of(None) == catalogue.Settings()


# -- a piece's catalogue, checked (DEC-092 points 1, 2 and 5)

PIECE = "catalogue"
BUILT = "1.2.0"

#: The piece's own components: a badge with an option, a mark beside it and a tie.
BADGE = bound(
    "component",
    status="experimental",
    about="A word in a box.",
    fields={"type": "object", "properties": {"word": {"type": "string", "x-pkit-prose": True}}},
    options={"tone": ["plain", "strong"]},
    parts={
        "word": {
            "text": {"content": "word", "style": "type.body", "fill": "text-primary"},
            "width": "=:width",
        }
    },
    preferred={"height": "=word.bottom"},
)
MARK = bound(
    "component",
    status="experimental",
    about="A small box.",
    parts={"box": {"box": {"fill": "background"}, "width": "=@space.2", "height": "=@space.2"}},
    preferred={"width": "=@space.2", "height": "=@space.2"},
)
LINK = bound(
    "component",
    status="experimental",
    about="A line between two parts.",
    ends=True,
    parts={"line": {"line": {"stroke": "text-primary"}}},
)


def catalogue_project(
    tmp_path: Path, items: list[Any], *, top_use: str = "foundations/catalogue", **fields: Any
) -> Path:
    """A piece of the foundations being built and the test brand, its top `top_use`, its
    own components the badge, the mark and the link, and its content listing `items`."""
    root = project(tmp_path)
    copy_library(root, FOUNDATIONS, "foundations", BUILT)
    copy_library(root, TEST_BRAND, "test-brand", "1.0.0")
    write_list(
        root,
        {
            "foundations": {
                "source": {"kind": "shipped"},
                "versions": {BUILT: {"released": False}},
            },
            "test-brand": {
                "source": {"kind": "project"},
                "versions": {"1.0.0": {"released": False}},
            },
        },
    )
    write_piece(
        root,
        PIECE,
        top=top_use,
        lock={"foundations": BUILT, "test-brand": "1.0.0"},
        **fields,
    )
    folder = root / "visual" / "pieces" / PIECE
    for name, data in (("badge", BADGE), ("mark", MARK), ("link", LINK)):
        write(folder / "components" / f"{name}.yaml", yaml_text(data))
    write(folder / "content.en.yaml", yaml_text(bound("content", components=items)))
    return root


def project_of(root: Path) -> Any:
    piece = pl.read_piece(root, "visual", PIECE)
    return pl.Project(piece, piece.lock, pl.Held(root, "visual"))


def found(root: Path) -> list[tuple[str, str, str]]:
    return [
        (finding.code, finding.level, finding.where)
        for finding in catalogue_checks.findings(project_of(root))
    ]


def test_a_catalogue_piece_draws_its_cases_with_the_test_brand_and_finds_nothing(
    tmp_path: Path,
) -> None:
    root = catalogue_project(
        tmp_path,
        [{"id": "badge", "use": "piece/badge", "word": "New"}, {"use": "piece/mark"}],
        cases={"options": True},
    )
    project_ = project_of(root)

    [(_, result)] = project_.scenes(facts=project_.piece.stand_ins)

    assert [f.code for f in result.findings if f.level == "fails"] == []
    assert result.scene.find("catalogue/components[badge]/cases[tone_strong]/case") is not None
    assert found(root) == []


def test_cases_on_a_piece_whose_top_marks_no_list_fail(tmp_path: Path) -> None:
    root = catalogue_project(tmp_path, [], top_use="foundations/figure", cases="full")

    assert found(root) == [(catalogue_checks.CASES_UNMARKED, "fails", "cases")]


def test_a_state_an_item_gives_fails_and_the_item_is_drawn_in_its_cases_alone(
    tmp_path: Path,
) -> None:
    root = catalogue_project(
        tmp_path,
        [
            {"id": "badge", "use": "piece/badge", "word": "New", "state": "disabled"},
            {"use": "piece/mark"},
        ],
    )

    assert found(root) == [(catalogue_checks.CASES_STATE, "fails", "components[badge].state")]


def test_an_item_that_names_a_tie_fails(tmp_path: Path) -> None:
    root = catalogue_project(
        tmp_path,
        [
            {"use": "piece/badge", "word": "New"},
            {"use": "piece/mark"},
            {"use": "piece/link"},
        ],
    )

    assert found(root) == [(catalogue_checks.CASES_TIE, "fails", "components#3")]


def test_each_component_of_a_listed_library_no_item_names_is_stated(tmp_path: Path) -> None:
    root = catalogue_project(tmp_path, [{"use": "piece/badge", "word": "New"}])

    [unlisted] = catalogue_checks.findings(project_of(root))

    assert (unlisted.code, unlisted.level, unlisted.where) == (
        catalogue_checks.CASES_UNLISTED,
        "fact",
        "components",
    )
    assert "`piece/mark`" in unlisted.message


def test_the_check_of_the_location_runs_the_checks_of_a_catalogue(tmp_path: Path) -> None:
    root = catalogue_project(tmp_path, [{"use": "piece/badge", "word": "New", "state": "x"}])

    report = checks.check(root, only=PIECE)

    assert {f.code for f, _ in report.judged} >= {
        catalogue_checks.CASES_STATE,
        catalogue_checks.CASES_UNLISTED,
    }


def test_settings_of_no_shape_refuse_the_piece(tmp_path: Path) -> None:
    root = catalogue_project(tmp_path, [{"use": "piece/badge"}], cases={"cross": "across"})

    with pytest.raises(pl.Refused, match="`cases`"):
        pl.read_piece(root, "visual", PIECE)


# -- `all` on a piece's modes (DEC-092 point 2)


def without_contrast(root: Path) -> None:
    """The test brand gives no mode of `contrast` but its default."""
    resolver = root / "visual/libraries/test-brand/brand/1.0.0/test-brand.resolver.json"
    data = json.loads(resolver.read_text(encoding="utf-8"))
    del data["modifiers"]["contrast"]
    data["resolutionOrder"] = [
        each for each in data["resolutionOrder"] if each.get("$ref") != "#/modifiers/contrast"
    ]
    resolver.write_text(json.dumps(data, indent=2), encoding="utf-8")


def test_all_names_each_mode_the_brand_gives_and_no_other_mode_of_its_axis(
    tmp_path: Path,
) -> None:
    root = catalogue_project(
        tmp_path,
        [{"use": "piece/badge"}, {"use": "piece/mark"}],
        modes={"colour-scheme": "all", "contrast": "all", "device": "all"},
    )
    without_contrast(root)

    combinations = project_of(root).combinations

    assert [dict(each) for each in combinations] == [
        {"colour-scheme": "light", "contrast": "standard"},
        {"colour-scheme": "dark", "contrast": "standard"},
    ]


def test_the_modes_a_brand_s_resolver_gives_are_read_without_its_tokens(tmp_path: Path) -> None:
    assert resolver_modes.modifier_modes(TEST_BRAND) == {
        "colour-scheme": ("light", "dark"),
        "contrast": ("standard", "high"),
    }
    assert resolver_modes.modifier_modes(tmp_path) == {}


def test_the_lock_search_judges_each_size_the_candidate_brand_gives_under_all(
    tmp_path: Path,
) -> None:
    root = pipeline_tests.lab_project(
        tmp_path,
        pipeline_tests.NET,
        pipeline_tests.lab_lock("1.0.0", "1.0.0"),
        {"1.0.0": False, "1.1.0": True},
        {"1.0.0": {"frame": True}},
        modes={"device": "all"},
    )
    pipeline_tests.add_device(root)
    pipeline_tests.frame_on_a_phone(root, "1.1.0")

    found_ = pipeline_tests.judged(root, "1.1.0", "1.0.0")

    at = f"would not be found at `{pipeline_tests.PHONE}`"
    assert [misfit.said for misfit in found_] == [
        f"the end `from` of the tie `body.links[ab]` {at}",
        f"the end `to` of the tie `body.links[ab]` {at}",
    ]
