"""lean-business's schemas (DEC-002): each reference instance and each fixture file is
valid, a shape the records refuse is refused, and the ids the check reads are the ids the
schemas allow."""

from __future__ import annotations

import copy
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from project_kit import data_validate as dv
from tests.in_process import load

(ids, reading, schemas) = load("lean-business", "ids", "reading", "schemas")

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = REPO_ROOT / ".pkit/capabilities/lean-business/schemas"
FIXTURES = Path(__file__).resolve().parent / "fixtures/lean-business"
IDEA = FIXTURES / ".repo/lean-business/meal-plan"

DOCUMENTS = (
    "config",
    "goal",
    "canvas",
    "assumptions",
    "experiment",
    "cycle",
    "research-note",
    "hand-off",
)


def _registry() -> Registry[Any]:
    resources = []
    for path in sorted(SCHEMAS.glob("*.schema.json")):
        schema = json.loads(path.read_text(encoding="utf-8"))
        resources.append((schema["$id"], Resource.from_contents(schema)))
    return Registry().with_resources(resources)


REGISTRY = _registry()


def validator(name: str) -> Draft202012Validator:
    schema = json.loads((SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, registry=REGISTRY)


def errors(name: str, data: Any) -> list[str]:
    return [error.message for error in validator(name).iter_errors(data)]


def fixture(rel: str) -> dict[str, Any]:
    return reading.read_yaml(IDEA / rel)


# --- what is valid ------------------------------------------------------------------------------


@pytest.mark.parametrize("name", DOCUMENTS)
def test_each_reference_instance_is_valid(name: str) -> None:
    assert errors(name, reading.read_yaml(SCHEMAS / f"{name}.yaml")) == []


def test_every_fixture_file_is_valid_under_data_validation() -> None:
    report = dv.validate_path(FIXTURES, REPO_ROOT)
    assert [(i.location, i.message) for i in report.issues] == []
    assert len(dv.discover_data_files(FIXTURES)) == 7


def whole(pattern: str) -> str:
    """`pattern` as the shared shapes write it to match a whole value: the lookahead after
    `$` refuses the final line feed Python's `$` matches before."""
    return f"^{pattern}$(?!\\n)"


def test_the_shared_shapes_allow_the_ids_and_references_the_check_reads() -> None:
    shapes = json.loads((SCHEMAS / "shapes.schema.json").read_text(encoding="utf-8"))["$defs"]
    assert shapes["segment"]["pattern"] == whole(ids.SEGMENT)
    assert shapes["idea-qualified-id"]["pattern"] == whole(ids.IDEA_QUALIFIED)
    assert shapes["variant-qualified-id"]["pattern"] == whole(ids.VARIANT_QUALIFIED)
    for name, namespace in REFERENCES:
        assert shapes[name]["pattern"] == whole(ids.REF_PATTERN[namespace])


REFERENCES = (
    ("canvas-ref", ids.CANVAS),
    ("assumption-ref", ids.ASSUMPTIONS),
    ("experiment-ref", ids.EXPERIMENT),
    ("cycle-ref", ids.CYCLE),
)


def test_each_reference_is_marked_and_each_namespace_owned_for_the_cores_pass() -> None:
    """The core's data validation resolves each reference, and finds an id given twice, only
    where the references are marked and each namespace's file says where its ids lie
    (COR-029 points 3 and 6; DEC-002 point 7)."""
    shapes = json.loads((SCHEMAS / "shapes.schema.json").read_text(encoding="utf-8"))["$defs"]
    for name, namespace in REFERENCES:
        assert shapes[name]["x-pkit-reference-namespace"] == namespace
    for document in (ids.CANVAS, ids.EXPERIMENT, ids.CYCLE):
        schema = json.loads((SCHEMAS / f"{document}.schema.json").read_text(encoding="utf-8"))
        assert schema["x-pkit-entry-id"] == "/id"
    listed = json.loads((SCHEMAS / "assumptions.schema.json").read_text(encoding="utf-8"))
    assert listed["x-pkit-id-collection"] == "/assumptions"


def places(kind: str) -> set[str]:
    """Where a file of `kind` writes a day, each path of keys joined by slashes."""
    return {"/".join(place) for place in schemas.day_places(kind)}


def test_the_days_the_check_reads_are_each_day_the_schemas_hold() -> None:
    assert places("goal") == {"when"}
    assert places("experiment") >= {
        "start",
        "end",
        "declared/when",
        "declared/rested-on/when",
        "stopped/when",
        "result/when",
        "decision/when",
        "estimates/*/skipped",
    }
    assert places("cycle") >= {
        "window/start",
        "planned/when",
        "planned/first/when",
        "suspensions/*/first-day",
        "suspensions/*/resumed/day",
        "review/when",
    }
    assert "outcome/when" in places("canvas")
    assert places("assumptions") == set()
    assert places("research-note") == {"when"}
    assert places("hand-off") == {"when"}


def test_a_day_the_calendar_does_not_hold_is_found_where_the_shapes_put_a_day() -> None:
    cycle = {
        "window": {"start": "2026-12-01"},
        "suspensions": [{"first-day": "2026-12-05"}, {"first-day": "2026-12-32"}],
        "review": {"when": "not a day"},
        "constraint": {"evidence": "2026-02-30"},
    }
    assert schemas.unreadable_days("cycle", cycle) == [("/suspensions/1/first-day", "2026-12-32")]


def test_an_id_is_read_as_the_schemas_allow_it() -> None:
    assert ids.is_idea_qualified("meal-plan--direct")
    assert ids.is_variant_qualified("meal-plan--direct--planning-takes-long")
    assert not ids.is_idea_qualified("Meal-plan--direct")
    assert not ids.is_segment("meal--plan")
    direct = ("canvas", "meal-plan--direct")
    assert ids.parse_ref("[canvas:meal-plan--direct]", ids.CANVAS) == direct
    assert ids.qualify("meal-plan", "direct", "x") == "meal-plan--direct--x"
    assert ids.parse_ref("[cycle:meal-plan--direct]", ids.CANVAS) is None
    assert ids.parse_ref("canvas:meal-plan--direct", ids.CANVAS) is None
    assert ids.idea_of("meal-plan--direct--x") == "meal-plan"
    assert ids.qualifier("meal-plan--direct--x") == "meal-plan--direct"
    assert ids.own("meal-plan--direct--x") == "x"
    assert ids.ref(ids.CYCLE, "meal-plan--first") == "[cycle:meal-plan--first]"


def test_an_id_or_a_reference_with_a_line_feed_after_it_is_none() -> None:
    assert not ids.is_segment("meal-plan\n")
    assert not ids.is_idea_qualified("meal-plan--direct\n")
    assert not ids.is_variant_qualified("meal-plan--direct--x\n")
    assert ids.parse_ref("[cycle:meal-plan--first]\n", ids.CYCLE) is None


def test_a_day_with_a_line_feed_after_it_is_not_written_as_a_day() -> None:
    assert reading.written_as_day("2026-10-01")
    assert not reading.written_as_day("2026-10-01\n")


def test_each_read_of_a_text_is_a_value_of_its_own() -> None:
    # A text is parsed once in a process, so a reader that changes what it read must leave
    # the next read of the same text as the text writes it.
    text = "pkit_schema: goal\nsides: [players]\nset-on: 2026-10-01\n"
    first = reading.load_yaml(text)
    first["sides"].append("publishers")
    first["set-on"] = "2027-01-01"
    assert reading.load_yaml(text) == {
        "pkit_schema": "goal",
        "sides": ["players"],
        "set-on": "2026-10-01",
    }


def test_a_text_that_does_not_parse_is_refused_on_each_read() -> None:
    for _ in range(2):
        with pytest.raises(reading.ReadError, match=r"goal\.yaml: does not parse as YAML"):
            reading.load_yaml("sides: [players\n", "goal.yaml")


# --- what is refused ----------------------------------------------------------------------------


def _set(path: tuple[Any, ...], value: Any) -> Callable[[Any], None]:
    def change(data: Any) -> None:
        node = data
        for key in path[:-1]:
            node = node[key]
        if value is _DROP:
            del node[path[-1]]
        else:
            node[path[-1]] = value

    return change


_DROP = object()

REFUSED: list[tuple[str, str, str, Callable[[Any], None]]] = [
    (
        "an-upper-case-id",
        "canvas",
        "variants/direct/canvas.yaml",
        _set(("id",), "Meal-plan--direct"),
    ),
    (
        "an-id-joined-by-a-full-stop",
        "canvas",
        "variants/direct/canvas.yaml",
        _set(("id",), "meal-plan.direct"),
    ),
    (
        "a-reference-joined-by-a-full-stop",
        "experiment",
        "experiments/first-interviews.yaml",
        _set(("cycle",), "[cycle:meal-plan.first]"),
    ),
    (
        "an-id-with-a-line-feed-after-it",
        "canvas",
        "variants/direct/canvas.yaml",
        _set(("id",), "meal-plan--direct\n"),
    ),
    (
        "a-reference-with-a-line-feed-after-it",
        "experiment",
        "experiments/first-interviews.yaml",
        _set(("cycle",), "[cycle:meal-plan--first]\n"),
    ),
    ("a-goal-without-its-currency", "goal", "goal.yaml", _set(("currency",), _DROP)),
    ("a-currency-not-in-capitals", "goal", "goal.yaml", _set(("currency",), "eur")),
    (
        "a-currency-with-a-line-feed-after-it",
        "goal",
        "goal.yaml",
        _set(("currency",), "EUR\n"),
    ),
    ("a-day-with-a-line-feed-after-it", "goal", "goal.yaml", _set(("when",), "2026-10-01\n")),
    (
        "a-digest-with-a-line-feed-after-it",
        "cycle",
        "cycles/first.yaml",
        _set(("planned", "fingerprint", "sha256"), "a" * 64 + "\n"),
    ),
    (
        "a-bare-reference",
        "experiment",
        "experiments/first-interviews.yaml",
        _set(("cycle",), "meal-plan--first"),
    ),
    (
        "a-reference-into-another-namespace",
        "experiment",
        "experiments/first-interviews.yaml",
        _set(("assumption",), "[canvas:meal-plan--direct]"),
    ),
    (
        "a-shortlisting-without-its-fingerprint",
        "canvas",
        "variants/direct/canvas.yaml",
        _set(("outcome", "fingerprint"), _DROP),
    ),
    (
        "a-shelving-without-its-reason",
        "canvas",
        "variants/two-sided/canvas.yaml",
        _set(("outcome", "reason"), _DROP),
    ),
    (
        "an-answer-written-as-a-flag",
        "canvas",
        "variants/direct/canvas.yaml",
        _set(("verdicts", "desirability", "answer"), True),
    ),
    (
        "a-short-digest",
        "cycle",
        "cycles/first.yaml",
        _set(("planned", "fingerprint", "sha256"), "abc"),
    ),
    (
        "a-generative-experiment-with-an-action",
        "experiment",
        "experiments/first-interviews.yaml",
        _set(("action",), "Show a page"),
    ),
    (
        "an-evaluative-experiment-with-a-stopping-rule-reached",
        "experiment",
        "experiments/landing-page.yaml",
        _set(("stopped",), {"by": "A. Founder", "when": "2026-12-20"}),
    ),
    (
        "a-threshold-beside-a-range",
        "experiment",
        "experiments/landing-page.yaml",
        _set(("expected", "threshold"), 0.05),
    ),
    (
        "a-day-with-a-time",
        "goal",
        "goal.yaml",
        _set(("when",), "2026-10-01T10:00:00"),
    ),
    (
        "an-assumption-from-an-entry-and-an-input",
        "assumptions",
        "variants/direct/assumptions.yaml",
        _set(("assumptions", 0, "source", "input"), "price"),
    ),
    (
        "a-suspension-without-its-reason",
        "cycle",
        "cycles/first.yaml",
        _set(("suspensions", 0, "reason"), _DROP),
    ),
    (
        "a-cycle-exploring-nothing",
        "cycle",
        "cycles/first.yaml",
        _set(("variants",), []),
    ),
    (
        "a-field-the-schema-does-not-name",
        "goal",
        "goal.yaml",
        _set(("margin",), 0.2),
    ),
    (
        "a-rested-on-without-its-day",
        "experiment",
        "experiments/first-interviews.yaml",
        _set(("declared", "rested-on", "when"), _DROP),
    ),
    (
        "a-rested-on-that-is-a-bare-fingerprint",
        "experiment",
        "experiments/first-interviews.yaml",
        _set(("declared", "rested-on"), {"form": 1, "sha256": "a" * 64}),
    ),
    (
        "an-estimate-both-a-guess-and-a-skip",
        "experiment",
        "experiments/first-interviews.yaml",
        _set(("estimates", 0, "skipped"), "2026-11-28"),
    ),
    (
        "an-estimate-neither-a-guess-nor-a-skip",
        "experiment",
        "experiments/first-interviews.yaml",
        _set(("estimates", 0, "value"), _DROP),
    ),
    (
        "a-skip-on-no-day",
        "experiment",
        "experiments/first-interviews.yaml",
        _set(("estimates", 0), {"by": "A. Founder", "skipped": "no guess"}),
    ),
    (
        "a-plan-without-its-first-planning",
        "cycle",
        "cycles/first.yaml",
        _set(("planned", "first"), _DROP),
    ),
]


@pytest.mark.parametrize(
    ("name", "rel", "change"), [r[1:] for r in REFUSED], ids=[r[0] for r in REFUSED]
)
def test_a_shape_the_records_refuse_is_refused(
    name: str, rel: str, change: Callable[[Any], None]
) -> None:
    data = copy.deepcopy(fixture(rel))
    assert errors(name, data) == []
    change(data)
    assert errors(name, data)


def test_an_estimate_may_be_a_deliberate_skip_with_its_day() -> None:
    """An estimate is a guess, or a deliberate skip with its day (DEC-005 point 1)."""
    data = copy.deepcopy(fixture("experiments/first-interviews.yaml"))
    data["estimates"] = [{"by": "A. Founder", "skipped": "2026-11-28"}]
    assert errors("experiment", data) == []


@pytest.mark.parametrize(
    "location", ["/ideas", "\\ideas", ""], ids=["absolute", "backslash", "empty"]
)
def test_the_configuration_refuses_a_location_that_is_no_relative_path(location: str) -> None:
    config = {"pkit_schema": "lean-business:config", "schema_version": 1, "location": location}
    assert errors("config", config)


def test_a_split_names_the_variants_it_went_into() -> None:
    data = copy.deepcopy(fixture("variants/two-sided/canvas.yaml"))
    outcome: dict[str, Any] = {"kind": "split", "by": "A. Founder", "when": "2026-10-05"}
    data["outcome"] = outcome
    assert errors("canvas", data)
    outcome["into"] = ["[canvas:meal-plan--cooks]"]
    assert errors("canvas", data) == []


def test_a_split_control_names_the_share_exposed() -> None:
    data = copy.deepcopy(fixture("experiments/landing-page.yaml"))
    control: dict[str, Any] = {"kind": "split"}
    data["control"] = control
    assert errors("experiment", data)
    control["exposed"] = 0.5
    assert errors("experiment", data) == []
