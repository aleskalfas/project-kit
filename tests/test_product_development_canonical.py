"""product-development's canonical form and its fingerprints (DEC-002 point 7): the JSON
Canonicalization Scheme, RFC 8785, held to the RFC's own examples and to ECMAScript's numbers, as
visual-communication's serializer is; the capability's normalisation, a step apart before it; a
fingerprint that a change of layout, key order or comments leaves as it was; and the reading of a
file's values it is taken from."""

from __future__ import annotations

import json
import math

import pytest

from tests.product_development_library import load_named

(canonical, fingerprint, reading) = load_named("canonical", "fingerprint", "reading")


def test_the_rfc_8785_example_gives_its_canonical_text() -> None:
    """RFC 8785 section 3.2.2's example: numbers, a string and literals together."""
    value = json.loads(
        '{"numbers": [333333333.33333329, 1E30, 4.50, 2e-3, 0.000000000000000000000000001],'
        ' "string": "\\u20ac$\\u000F\\u000aA\'\\u0042\\u0022\\u005c\\\\\\"\\/",'
        ' "literals": [null, true, false]}'
    )
    assert canonical.text(value) == (
        '{"literals":[null,true,false],'
        '"numbers":[333333333.3333333,1e+30,4.5,0.002,1e-27],'
        '"string":"€$\\u000f\\nA\'B\\"\\\\\\\\\\"/"}'
    )


def test_keys_sort_by_their_utf16_code_units() -> None:
    """RFC 8785 section 3.2.3's example: an astral character sorts by its surrogates."""
    value = {
        "€": "Euro Sign",
        "\r": "Carriage Return",
        "דּ": "Hebrew Letter Dalet With Dagesh",
        "1": "One",
        "\U0001f600": "Emoji: Grinning Face",
        "\u0080": "Control",
        "ö": "Latin Small Letter O With Diaeresis",
    }
    text = canonical.text(value)
    order = [
        "Carriage Return",
        "One",
        "Control",
        "Latin Small Letter O With Diaeresis",
        "Euro Sign",
        "Emoji: Grinning Face",
        "Hebrew Letter Dalet With Dagesh",
    ]
    places = [text.find(name) for name in order]
    assert -1 not in places
    assert places == sorted(places)


@pytest.mark.parametrize(
    ("number", "text"),
    [
        (0, "0"),
        (-0.0, "0"),
        (1.0, "1"),
        (-1.5, "-1.5"),
        (123.456, "123.456"),
        (1e20, "100000000000000000000"),
        (1e21, "1e+21"),
        (1e-6, "0.000001"),
        (1e-7, "1e-7"),
        (5e-324, "5e-324"),
        (1.7976931348623157e308, "1.7976931348623157e+308"),
        (0.1 + 0.2, "0.30000000000000004"),
        (9007199254740991, "9007199254740991"),
        (2.0**53, "9007199254740992"),
    ],
)
def test_numbers_are_written_as_ecmascript_writes_them(number: float, text: str) -> None:
    assert canonical.text(number) == text


@pytest.mark.parametrize("value", [2**53, math.nan, math.inf, b"x", {1: "a"}, {"a": {1, 2}}])
def test_what_json_cannot_hold_exactly_has_no_canonical_text(value: object) -> None:
    with pytest.raises(canonical.CanonicalError):
        canonical.text(value)


def test_a_lone_surrogate_has_no_canonical_bytes() -> None:
    with pytest.raises(canonical.CanonicalError, match="surrogate"):
        canonical.utf8("\ud800")


def test_a_control_character_is_escaped_and_the_rest_written_as_itself() -> None:
    assert canonical.text("\b\f\n\r\t\x01\x1f\x7f é") == '"\\b\\f\\n\\r\\t\\u0001\\u001f\x7f é"'


# --- the normalisation, and the fingerprint ------------------------------------------------------


def test_the_normalisation_drops_empty_values_at_every_depth() -> None:
    value = {"a": None, "b": [], "c": {}, "d": {"e": None, "f": 1}, "g": [{"h": []}], "i": ""}
    assert fingerprint.normalised(value) == {"d": {"f": 1}, "g": [{}], "i": ""}


PRINCIPLE = """\
# A comment the fingerprint never reads.
pkit_schema: product-development:principle
schema_version: 1
id: habits-lab--pri-001
title: A missed day keeps progress
statement: People keep a habit going.
field: psychology of habits
mechanism: |
  A record that survives a lapse.
"""

SAME_CONTENT = """\
mechanism: "A record that survives a lapse.\\n"
field: 'psychology of habits'
statement: People keep a habit going.
title: A missed day keeps progress
id: habits-lab--pri-001
in-full:
schema_version: 1
pkit_schema: product-development:principle
"""


def test_a_change_of_layout_order_quoting_or_comments_keeps_the_fingerprint() -> None:
    one = fingerprint.of_record("principle", reading.load_yaml(PRINCIPLE))
    two = fingerprint.of_record("principle", reading.load_yaml(SAME_CONTENT))
    assert one == two
    assert one.form == 1


def test_a_change_of_meaning_changes_the_fingerprint() -> None:
    before = reading.load_yaml(PRINCIPLE)
    after = {**before, "statement": "People keep a habit going when a lapse is forgiven."}
    assert fingerprint.of_record("principle", before) != fingerprint.of_record("principle", after)


def test_the_fingerprint_covers_no_binding() -> None:
    data = reading.load_yaml(PRINCIPLE)
    rebound = {**data, "schema_version": 2}
    assert fingerprint.of_record("principle", data) == fingerprint.of_record("principle", rebound)


def test_the_fingerprint_covers_no_who_or_when_of_the_judgement() -> None:
    factor = {
        "id": "habit-app--fa-001",
        "title": "Phones nudge less",
        "statement": "People silence more of their phones' notifications.",
        "kind": "shift",
    }
    judged = {**factor, "by": "A. Person", "on": "2026-12-11"}
    again = {**factor, "by": "B. Other", "on": "2026-12-14"}
    taken = fingerprint.of_record("factor", factor)
    assert fingerprint.of_record("factor", judged) == taken
    assert fingerprint.of_record("factor", again) == taken


def test_a_kept_fingerprint_is_compared_under_the_form_it_names() -> None:
    data = reading.load_yaml(PRINCIPLE)
    kept = fingerprint.of_record("principle", data).as_data()

    def again(form: int) -> object:
        return fingerprint.of_record("principle", data, form)

    assert fingerprint.compare(kept, again) == fingerprint.MATCHES
    assert fingerprint.compare({**kept, "form": 9}, again) == fingerprint.UNKNOWN_FORM
    assert fingerprint.compare({"form": 1}, again) == fingerprint.UNREADABLE
    changed = {**data, "title": "Other"}
    assert fingerprint.compare(
        kept, lambda form: fingerprint.of_record("principle", changed, form)
    ) == (fingerprint.DIFFERS)


# --- the reading of a file's values -----------------------------------------------------------


def test_a_text_is_parsed_once_and_each_reader_has_a_value_of_its_own(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    text = "title: Read twice\nstudies: [{study: one}]\n"
    loaders: list[object] = []
    yaml = reading.YAML

    def counted(**options: object) -> object:
        loaders.append(options)
        return yaml(**options)

    monkeypatch.setattr(reading, "YAML", counted)
    first = reading.load_yaml(text)
    first["studies"][0]["study"] = "changed"
    assert reading.load_yaml(text) == {"title": "Read twice", "studies": [{"study": "one"}]}
    assert len(loaders) == 1


def test_a_text_that_does_not_parse_is_refused_each_time_under_the_name_it_is_read_by() -> None:
    for source in ("one.yaml", "two.yaml"):
        with pytest.raises(reading.ReadError, match=rf"^{source}: does not parse"):
            reading.load_yaml("views: [", source)
