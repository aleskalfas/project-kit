"""The DTCG code writer (visual-communication DEC-091, DEC-089 point 2, DEC-005 points 7 to 9):
`pkit visual write-code` writing a brand's layers as DTCG token files under one Resolver
document, every value in every mode, size and combination, the files valid DTCG, the
check of the layers against the brand's values, the folder the writer owns, and what the
check finds about it. Run in this process, in a project in the test's own folder, from the
shipped foundations and the test brands."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from tests.in_process import load, run_main
from tests.test_visual_communication_code import add_size_axis, give_sizes
from tests.visual_communication_project import (
    FIXTURES,
    RELEASED_FOUNDATIONS,
    SCHEMAS,
    TEST_BRAND,
    TEST_EDITION,
    bound,
    copy_library,
    importable,
    project,
    version_folder,
    write,
    yaml_text,
)

script, code, dtcg, layers, files, reading, keys = load(
    "visual-communication",
    "write-code.py",
    "code",
    "plugins.dtcg",
    "layers",
    "files",
    "reading",
    "keys",
)

NAME = "brand-tokens"
OUT = "design/brand.resolver.json"
FOLDER = "design/brand"
RECORD = f"{OUT}.record.yaml"
LOCK = {"foundations": "1.0.0", "test-brand": "1.0.0"}
EDITION_LOCK = {**LOCK, "test-edition": "1.0.0"}

#: The file the writer writes for the test brand, by the writer's version: the Resolver
#: document and its folder. A change of output is a new version of the writer (DEC-005
#: point 9): add its reference here.
REFERENCE = {"1.0.0": FIXTURES / "reference" / "dtcg-1.0.0"}

#: The schemas of DTCG 2025.10's token file and Resolver document the tests read.
DTCG_SCHEMAS = FIXTURES / "dtcg"

#: The font families of the test brand, whose files the writer leaves out (DEC-091 point 5).
FONT_LOSSES = [
    f"loss: dtcg left out `{path}`: form 1 of the dtcg writer gives a fontFamily value and "
    f"leaves out its files, which it has no form for"
    for path in ("font.body", "font.heading")
]


@pytest.fixture(autouse=True)
def _writer_importable(monkeypatch: pytest.MonkeyPatch) -> None:
    """The writer stands in for the import a run makes when it runs it."""
    importable(monkeypatch, dtcg)


def declare(root: Path, **fields: Any) -> Path:
    """The declaration of the dtcg writer for the test brand, unless `fields` say otherwise;
    a field given as None is left out."""
    data = {"writer": "dtcg", "form": 1, "brand": "test-brand", "lock": dict(LOCK), "out": OUT}
    data.update(fields)
    data = {key: value for key, value in data.items() if value is not None}
    return write(root / "visual" / "code" / f"{NAME}.yaml", yaml_text(bound("code", **data)))


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """A project holding the foundations, the test brand and its edition, and the
    declaration."""
    found = project(tmp_path)
    copy_library(found, RELEASED_FOUNDATIONS, "foundations", "1.0.0")
    copy_library(found, TEST_BRAND, "test-brand", "1.0.0")
    copy_library(found, TEST_EDITION, "test-edition", "1.0.0")
    declare(found)
    return found


def run(root: Path) -> Any:
    return run_main(script, NAME, cwd=root)


def planned(root: Path) -> Any:
    return code.plan(root, "visual", code.read(root, "visual", NAME))


def resolved_from_files(root: Path, out: str = OUT) -> dict[str, dict[str, Any]]:
    """Each token's value in each combination, read back from the written files alone, as a
    DTCG tool reads them: the Resolver document's sources merged in its resolution order,
    a modifier's context at the combination's mode, a later token winning, then the aliases
    followed, a typography's members each. By key, then path."""
    resolver = json.loads((root / out).read_text(encoding="utf-8"))
    base = (root / out).parent

    def tokens_of(sources: list[dict[str, str]]) -> dict[str, Any]:
        found: dict[str, Any] = {}
        for source in sources:
            found.update(flattened(json.loads((base / source["$ref"]).read_text("utf-8"))))
        return found

    modifiers = resolver["modifiers"]
    axes = {
        name: _Axis(tuple(spec["contexts"]), spec["default"]) for name, spec in modifiers.items()
    }
    every = keys.combinations({name: axis.modes for name, axis in axes.items()}, axes)
    out_values: dict[str, dict[str, Any]] = {}
    for combination in every:
        merged: dict[str, Any] = {}
        for entry in resolver["resolutionOrder"]:
            _, kind, name = entry["$ref"].split("/")
            if kind == "sets":
                merged.update(tokens_of(resolver["sets"][name]["sources"]))
            else:
                merged.update(tokens_of(modifiers[name]["contexts"][combination[name]]))
        key = keys.key_of(combination, axes)
        out_values[key] = {path: followed(path, merged) for path in merged}
    return out_values


class _Axis:
    def __init__(self, modes: tuple[str, ...], default: str) -> None:
        self.modes, self.default = modes, default


def flattened(node: Mapping[str, Any], prefix: str = "") -> dict[str, Any]:
    """The tokens of a DTCG token file, by path."""
    found: dict[str, Any] = {}
    for name, child in node.items():
        if name.startswith("$"):
            continue
        path = f"{prefix}.{name}" if prefix else name
        if "$value" in child:
            found[path] = child
        else:
            found.update(flattened(child, path))
    return found


def followed(path: str, merged: Mapping[str, Any]) -> Any:
    value = merged[path]["$value"]
    if isinstance(value, str) and value.startswith("{"):
        return followed(value[1:-1], merged)
    if isinstance(value, Mapping) and merged[path].get("$type") == "typography":
        return {
            member: followed(item[1:-1], merged)
            if isinstance(item, str) and item.startswith("{")
            else item
            for member, item in value.items()
        }
    return value


def assert_every_value_written(root: Path) -> dict[str, Any]:
    """The document of values the declaration's writer is handed, once each of its values in
    each of its combinations is checked to come out of the written files alone."""
    document = planned(root).document
    found = resolved_from_files(root)
    assert sorted(found) == sorted(document["keys"])
    for path, token in document["tokens"].items():
        for key, value in token["values"].items():
            assert found[key][path] == value, (path, key)
    return document


# --- a run through the command (criteria 2 and 3) -----------------------------------------------


def test_write_code_writes_the_brand_as_dtcg_in_every_mode_size_and_combination(
    root: Path,
) -> None:
    add_size_axis(root)
    give_sizes(root)
    shown = run(root)
    assert shown.returncode == 0, shown.stderr
    assert shown.stdout.splitlines() == [
        f"wrote {OUT} and its record {RECORD}",
        *FONT_LOSSES,
        f"accept a loss under `accept-losses` in visual/code/{NAME}.yaml to stop it being reported",
    ]
    document = assert_every_value_written(root)
    assert document["keys"] == [
        "default",
        "colour-scheme.dark",
        "contrast.high",
        "device.phone",
        "colour-scheme.dark+contrast.high",
        "colour-scheme.dark+device.phone",
        "contrast.high+device.phone",
        "colour-scheme.dark+contrast.high+device.phone",
    ]


def test_the_tokens_carry_the_brands_type_and_sizes_which_css_leaves_out(root: Path) -> None:
    add_size_axis(root)
    give_sizes(root)
    assert run(root).returncode == 0
    found = resolved_from_files(root)
    assert found["device.phone"]["space.3"] == {"value": 8, "unit": "px"}
    assert found["default"]["space.3"] != found["device.phone"]["space.3"]
    body = found["colour-scheme.dark+device.phone"]["type.body"]
    assert set(body) == {"fontFamily", "fontSize", "fontWeight", "letterSpacing", "lineHeight"}
    assert body == planned(root).document["tokens"]["type.body"]["values"]["default"]
    declare(root, writer="css", out="web/brand.css")
    lost = {(loss.what, loss.did) for loss in planned(root).losses}
    assert {("type.body", "left-out"), ("space.3", "approximated")} <= lost


# --- the files read as valid DTCG (criterion 4) -------------------------------------------------


def validator(name: str) -> Draft202012Validator:
    schema = json.loads((DTCG_SCHEMAS / name).read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def test_the_written_files_hold_dtcgs_schemas_and_every_reference_and_alias_resolves(
    root: Path,
) -> None:
    declare(root, brand="test-edition", lock=EDITION_LOCK)
    add_size_axis(root)
    give_sizes(root)
    assert run(root).returncode == 0
    resolver = json.loads((root / OUT).read_text(encoding="utf-8"))
    assert list(validator("resolver.schema.json").iter_errors(resolver)) == []
    sources = [
        source["$ref"] for spec in resolver["sets"].values() for source in spec["sources"]
    ] + [
        source["$ref"]
        for spec in resolver["modifiers"].values()
        for context in spec["contexts"].values()
        for source in context
    ]
    token_file = validator("format.schema.json")
    for source in sources:
        data = json.loads((root / "design" / source).read_text(encoding="utf-8"))
        assert list(token_file.iter_errors(data)) == [], source
    assert sorted(f"design/{source}" for source in sources) == sorted(
        f"{FOLDER}/{path}" for path in _listed(root / FOLDER)
    )
    named = {f"#/sets/{name}" for name in resolver["sets"]} | {
        f"#/modifiers/{name}" for name in resolver["modifiers"]
    }
    assert {entry["$ref"] for entry in resolver["resolutionOrder"]} == named
    assert_every_value_written(root)


def test_the_schema_refuses_a_file_that_is_not_dtcg() -> None:
    token_file = validator("format.schema.json")
    assert list(token_file.iter_errors({"a": {"$value": 1, "$type": "colour"}})) != []
    assert list(token_file.iter_errors({"a": {"$type": "color", "$value": "#fff"}})) != []
    assert list(token_file.iter_errors({"a.b": {"$value": 1, "$type": "number"}})) != []
    assert list(token_file.iter_errors({"a": {"$type": "number", "$value": "{b}"}})) == []


def _listed(folder: Path) -> list[str]:
    return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file())


# --- the layout (DEC-091 points 1 and 2) --------------------------------------------------------


def test_a_brand_built_on_another_is_written_whole_its_private_tokens_marked(root: Path) -> None:
    declare(root, brand="test-edition", lock=EDITION_LOCK)
    assert run(root).returncode == 0
    resolver = json.loads((root / OUT).read_text(encoding="utf-8"))
    assert list(resolver["sets"]) == [
        "defaults",
        "test-brand.palette",
        "test-brand.base",
        "test-edition.edition",
    ]
    assert [entry["$ref"] for entry in resolver["resolutionOrder"]] == [
        "#/sets/defaults",
        "#/sets/test-brand.palette",
        "#/sets/test-brand.base",
        "#/sets/test-edition.edition",
        "#/modifiers/colour-scheme",
        "#/modifiers/contrast",
    ]
    assert resolver["modifiers"]["colour-scheme"] == {
        "contexts": {"light": [], "dark": [{"$ref": "brand/colour-scheme.dark.tokens.json"}]},
        "default": "light",
    }
    assert _listed(root / FOLDER) == [
        "colour-scheme.dark.tokens.json",
        "contrast.high.tokens.json",
        "defaults.tokens.json",
        "test-brand/base.tokens.json",
        "test-brand/palette.tokens.json",
        "test-edition/edition.tokens.json",
    ]
    dark = flattened(json.loads((root / FOLDER / "colour-scheme.dark.tokens.json").read_bytes()))
    assert dark["accent"] == {
        "$type": "color",
        "$value": "{private.test-edition.palette.orange.300}",
    }
    edition = flattened(
        json.loads((root / FOLDER / "test-edition/edition.tokens.json").read_bytes())
    )
    assert edition["private.test-edition.palette.orange.300"]["$extensions"] == {
        "pkit.visual-communication": {"private": True}
    }
    assert "space.4" in edition
    base = flattened(json.loads((root / FOLDER / "test-brand/base.tokens.json").read_bytes()))
    assert base["accent"]["$value"] == "{private.test-brand.scheme.accent}"
    assert not any(path.startswith("scheme.") or path.startswith("palette.") for path in base)
    assert_every_value_written(root)


def test_a_token_keeps_its_description_and_no_other_extension_goes_out(root: Path) -> None:
    assert run(root).returncode == 0
    held: dict[str, Any] = {}
    for path in _listed(root / FOLDER):
        held.update(flattened(json.loads((root / FOLDER / path).read_bytes())))
    assert held["font.body"]["$value"] == ["Source Sans Pro"]
    assert "$extensions" not in held["font.body"]
    extensions = [token["$extensions"] for token in held.values() if "$extensions" in token]
    assert extensions and all(
        found == {"pkit.visual-communication": {"private": True}} for found in extensions
    )
    assert all(
        "$extensions" in token for path, token in held.items() if path.startswith("private.")
    )
    colours = [token["$value"] for token in held.values() if isinstance(token["$value"], dict)]
    assert not any("hex" in value for value in colours)


def test_the_layers_the_writer_is_handed_hold_their_schema(root: Path) -> None:
    declare(root, brand="test-edition", lock=EDITION_LOCK)
    handed = planned(root).layers
    schema = json.loads((SCHEMAS / "layers.schema.json").read_text(encoding="utf-8"))
    found = Draft202012Validator(schema, registry=_registry()).iter_errors(handed)
    assert list(found) == []
    assert handed["document"] == layers.DOCUMENT


def _registry() -> Any:
    from referencing import Registry, Resource

    defs = json.loads((SCHEMAS / "defs.schema.json").read_text(encoding="utf-8"))
    return Registry().with_resource("defs.schema.json", Resource.from_contents(defs))


def test_the_test_brand_gives_the_reference_files_of_the_writers_version(root: Path) -> None:
    assert dtcg.VERSION in REFERENCE, f"no reference output for the dtcg writer {dtcg.VERSION}"
    assert run(root).returncode == 0
    reference = REFERENCE[dtcg.VERSION]
    assert (root / OUT).read_text(encoding="utf-8") == (
        reference / "brand.resolver.json"
    ).read_text(encoding="utf-8")
    assert _listed(root / FOLDER) == _listed(reference / "brand")
    for path in _listed(reference / "brand"):
        assert (root / FOLDER / path).read_bytes() == (reference / "brand" / path).read_bytes()


# --- the check of the layers (DEC-091 point 3) --------------------------------------------------


def edition_file(root: Path, name: str) -> Path:
    """A token file of the test edition the location holds."""
    return (
        version_folder(root, "test-edition", "1.0.0", kind="brand") / f"tokens/{name}.tokens.json"
    )


def base_gives_accent_at_high_contrast_and_edition_only_in_dark(root: Path) -> None:
    """DEC-091 point 3's example: the base gives `accent` at high contrast, and the brand
    built on it only in dark."""
    high = (
        version_folder(root, "test-brand", "1.0.0", kind="brand")
        / "tokens/high-contrast.tokens.json"
    )
    data = json.loads(high.read_text(encoding="utf-8"))
    data["accent"] = {"$type": "color", "$value": "{scheme.strong-ink}"}
    high.write_text(json.dumps(data), encoding="utf-8")
    edition = edition_file(root, "high-contrast")
    edition.write_text(json.dumps({"$description": "Nothing at high contrast."}), encoding="utf-8")


def test_layers_that_resolve_otherwise_refuse_the_declaration_naming_token_and_combination(
    root: Path,
) -> None:
    declare(root, brand="test-edition", lock=EDITION_LOCK)
    base_gives_accent_at_high_contrast_and_edition_only_in_dark(root)
    shown = run(root)
    assert shown.returncode == 1
    assert "give `accent` otherwise than the brand resolves it at " in shown.stderr
    assert "`colour-scheme.dark+contrast.high`" in shown.stderr
    assert not (root / "design").exists()
    assert [f.code for f in code.findings(root, "visual")] == ["code-unchecked"]


def test_the_brand_giving_the_token_where_its_modes_meet_lets_it_be_written(root: Path) -> None:
    declare(root, brand="test-edition", lock=EDITION_LOCK)
    base_gives_accent_at_high_contrast_and_edition_only_in_dark(root)
    edition = edition_file(root, "high-contrast")
    edition.write_text(
        json.dumps({"accent": {"$type": "color", "$value": "{text-primary}"}}), encoding="utf-8"
    )
    assert run(root).returncode == 0
    assert_every_value_written(root)


# --- what the declaration may name (DEC-091 points 1 and 7) -------------------------------------


@pytest.mark.parametrize("out", ["design/brand.json", "design/brand.resolver.yaml"])
def test_an_out_that_does_not_end_in_resolver_json_after_a_name_is_refused(
    root: Path, out: str
) -> None:
    declare(root, out=out)
    shown = run(root)
    assert shown.returncode == 1
    assert "does not end in `.resolver.json` after a name" in shown.stderr
    assert ("code-out", "fails") in [(f.code, f.level) for f in code.findings(root, "visual")]


def test_a_folder_where_a_file_lies_is_refused(root: Path) -> None:
    write(root / FOLDER, "a file")
    shown = run(root)
    assert shown.returncode == 1
    assert f"has its folder {FOLDER} where a file lies" in shown.stderr


def test_a_prefix_is_refused_saying_why(root: Path) -> None:
    declare(root, prefix="brand")
    shown = run(root)
    assert shown.returncode == 1
    assert "takes no `prefix`, since a token path stays as the brand exports it" in shown.stderr


# --- the files the writer owns (DEC-091 point 6) ------------------------------------------------


def test_the_record_names_each_token_file_with_its_hash_and_the_layers(root: Path) -> None:
    assert run(root).returncode == 0
    record = reading.read_yaml(root / RECORD)
    assert files.shape_problems(record, "code-record") == []
    assert record["sha256"] == reading.sha256((root / OUT).read_bytes())
    assert record["files"] == {
        path: reading.sha256((root / FOLDER / path).read_bytes()) for path in _listed(root / FOLDER)
    }
    identities = [
        {k: v for k, v in entry.items() if k != "sha256"}
        for entry in record["fingerprint"]["inputs"]
    ]
    assert {"layers": "test-brand"} in identities
    assert {"plugin": "dtcg", "version": "1.0.0"} in identities


def test_run_again_it_writes_nothing(root: Path) -> None:
    run(root)
    shown = run(root)
    assert shown.stdout.splitlines()[0] == (
        f"{OUT} is up to date: its record verifies, so nothing was written"
    )


def test_a_file_the_record_does_not_name_refuses_the_run_naming_it(root: Path) -> None:
    run(root)
    write(root / FOLDER / "notes.txt", "mine")
    shown = run(root)
    assert shown.returncode == 1
    assert f"{FOLDER}/notes.txt lies in the writer's folder" in shown.stderr


#: A token file's text as a person edited it.
EDITED = '{"mine": {"$type": "number", "$value": 1}}\n'


def test_a_file_edited_since_it_was_written_refuses_the_run_naming_it(root: Path) -> None:
    run(root)
    edited = root / FOLDER / "defaults.tokens.json"
    edited.write_text(EDITED, encoding="utf-8")
    declare(root, **{"accept-losses": [{"plugin": "dtcg", "what": "font.body", "reason": "Ok."}]})
    shown = run(root)
    assert shown.returncode == 1
    assert f"{FOLDER}/defaults.tokens.json was edited since the writer wrote it" in shown.stderr
    assert edited.read_text(encoding="utf-8") == EDITED


def test_a_folder_holding_files_with_no_record_refuses_the_run(root: Path) -> None:
    write(root / FOLDER / "defaults.tokens.json", "{}\n")
    shown = run(root)
    assert shown.returncode == 1
    assert f"no record {RECORD} names what the writer wrote there" in shown.stderr


def test_a_file_the_brand_no_longer_gives_is_removed(root: Path) -> None:
    declare(root, brand="test-edition", lock=EDITION_LOCK)
    run(root)
    assert (root / FOLDER / "test-edition/edition.tokens.json").is_file()
    declare(root)
    assert run(root).returncode == 0
    assert not (root / FOLDER / "test-edition/edition.tokens.json").exists()
    assert reading.read_yaml(root / RECORD)["files"].keys() == set(_listed(root / FOLDER))


# --- what the check finds (DEC-006 point 8, DEC-091 point 6) ------------------------------------


def found(root: Path) -> list[tuple[str, str, str]]:
    return [
        (f.code, f.level, f.file) for f in code.findings(root, "visual") if f.code != "code-loss"
    ]


def test_written_and_fresh_the_code_has_no_finding_but_its_font_losses(root: Path) -> None:
    run(root)
    assert [(f.code, f.where) for f in code.findings(root, "visual")] == [
        ("code-loss", "font.body"),
        ("code-loss", "font.heading"),
    ]


def test_a_file_in_the_folder_the_record_does_not_name_fails(root: Path) -> None:
    run(root)
    write(root / FOLDER / "extra/notes.txt", "mine")
    assert found(root) == [("code-file-unrecorded", "fails", f"{FOLDER}/extra/notes.txt")]


def test_a_token_file_edited_or_missing_fails(root: Path) -> None:
    run(root)
    (root / FOLDER / "defaults.tokens.json").write_text(EDITED, encoding="utf-8")
    (root / FOLDER / "contrast.high.tokens.json").unlink()
    assert found(root) == [
        ("code-missing", "fails", RECORD),
        ("code-edited", "fails", f"{FOLDER}/defaults.tokens.json"),
    ]


def test_layers_that_change_while_the_values_hold_make_the_code_stale(root: Path) -> None:
    run(root)
    base = version_folder(root, "test-brand", "1.0.0", kind="brand") / "tokens/base.tokens.json"
    data = json.loads(base.read_text(encoding="utf-8"))
    data["accent"]["$description"] = "The brand's accent."
    base.write_text(json.dumps(data), encoding="utf-8")
    stale = [f for f in code.findings(root, "visual") if f.code == "code-stale"]
    assert len(stale) == 1
    assert "the layers of the brand `test-brand` changed" in stale[0].message
