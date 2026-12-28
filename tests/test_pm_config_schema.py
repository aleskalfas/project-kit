"""Adopter `config.yaml` schema — accept/reject shape + the COR-023 binding (#691).

The project-management capability's `project/config.yaml` is the one file
every adopter hand-edits at install time, and it was the only adopter-facing
file in the capability shipping no companion JSON Schema (#689). Every reader
gets at it through defensive `.get()`, so a misspelled key was silently
ignored: `has_projects_v2_boards` (trailing `s`) left the adopter in
label-fallback mode with no signal until classification landed in the wrong
substrate.

Two concerns here:

  1. **Schema shape** — the companion accepts a well-formed config (minimal,
     full-surface, and the two shipped real ones) and rejects the malformed
     shapes, with `additionalProperties: false` naming the offending key.

  2. **Binding** — the `binds_to:` glob resolves the *installed* adopter
     config to this schema (the `no schema binding found` symptom from #689),
     and, because `config.yaml` is a generic name, does NOT claim the other
     `config.yaml` files that live in an installed tree.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest
from jsonschema import Draft202012Validator
from ruamel.yaml import YAML

from project_kit import data_validate as dv

REPO_ROOT = Path(__file__).resolve().parent.parent
CAPABILITY = REPO_ROOT / ".pkit" / "capabilities" / "project-management"
CONFIG_COMPANION = CAPABILITY / "schemas" / "config.schema.json"
CONFIG_CARRIER = CAPABILITY / "schemas" / "config.yaml"
ADOPTER_CONFIG = CAPABILITY / "project" / "config.yaml"
WORKSTREAMS_COMPANION = CAPABILITY / "schemas" / "workstreams.schema.json"
SUBSTRATE_MAP_COMPANION = CAPABILITY / "schemas" / "substrate-map.schema.json"
README = CAPABILITY / "README.md"
PACKAGE = CAPABILITY / "package.yaml"
SCRIPTS_DIR = CAPABILITY / "scripts"


@pytest.fixture(scope="module")
def validator() -> Draft202012Validator:
    schema = json.loads(CONFIG_COMPANION.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


@pytest.fixture(scope="module")
def pre_check():
    sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location(
        "pm_pre_check_config_schema", SCRIPTS_DIR / "pre-check.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["pm_pre_check_config_schema"] = module
    spec.loader.exec_module(module)
    yield module
    sys.path.remove(str(SCRIPTS_DIR))


def _errors(validator: Draft202012Validator, doc: Any) -> list[str]:
    return [e.message for e in validator.iter_errors(doc)]


def _minimal() -> dict[str, Any]:
    """The smallest config the capability accepts — pre-check's required set."""
    return {"schema_version": 2, "workstreams": []}


# --- the version (DEC-062 point 6) -----------------------------------------


def test_version_1_is_refused_until_the_migration_writes_2(
    validator: Draft202012Validator,
) -> None:
    """The configuration's schema version marks the migration that ends the board
    flag's carriage as run: a version 1 config is one it has not carried over."""
    assert _errors(validator, {"schema_version": 1, "workstreams": []})
    assert _errors(validator, _minimal()) == []


# --- accept ---------------------------------------------------------------


def test_reference_instance_validates(validator: Draft202012Validator) -> None:
    """The shipped binding carrier is a valid config — it is both the schema's
    self-test instance and the template an adopter copies."""
    data = YAML(typ="safe").load(CONFIG_CARRIER.read_text(encoding="utf-8"))
    assert _errors(validator, data) == []


def test_shipped_adopter_config_validates(validator: Draft202012Validator) -> None:
    """project-kit self-hosts, so its own `project/config.yaml` is a real
    adopter config. A key the loader accepts but the schema misses would
    surface here."""
    data = YAML(typ="safe").load(ADOPTER_CONFIG.read_text(encoding="utf-8"))
    assert _errors(validator, data) == []


def test_minimal_config_validates(validator: Draft202012Validator) -> None:
    assert _errors(validator, _minimal()) == []


# --- the README's setup example and the reference's versions (#2087) -------


def _setup_examples() -> dict[str, str]:
    """The README setup's YAML examples, keyed by the file each names.

    Each example opens with a comment naming its file, as `# project/config.yaml`.
    """
    text = README.read_text(encoding="utf-8")
    start = text.index("### 2. Author the project-side config")
    end = text.index("### 3. Bootstrap", start)
    examples: dict[str, str] = {}
    for block in re.findall(r"```yaml\n(.*?)```", text[start:end], re.S):
        named = re.match(r"#\s*(project/[\w.-]+\.yaml)\s*$", block.splitlines()[0])
        if named:
            examples[named.group(1)] = block
    return examples


def test_readme_setup_example_is_one_pre_check_takes_as_current(
    tmp_path: Path, validator: Draft202012Validator, pre_check
) -> None:
    """The trial of 25 October copied the README's config, and pre-check called
    its `workstreams:` a legacy fallback. The example now declares the
    workstreams in their own file, and pre-check passes both without that word."""
    examples = _setup_examples()
    assert set(examples) == {
        "project/config.yaml",
        "project/workstreams.yaml",
        "project/substrate-map.yaml",
    }
    cap = tmp_path / "project-management"
    (cap / "project").mkdir(parents=True)
    for name, body in examples.items():
        (cap / name).write_text(body, encoding="utf-8")

    config = YAML(typ="safe").load(examples["project/config.yaml"])
    assert _errors(validator, config) == []
    workstreams = YAML(typ="safe").load(examples["project/workstreams.yaml"])
    schema = json.loads(WORKSTREAMS_COMPANION.read_text(encoding="utf-8"))
    assert list(Draft202012Validator(schema).iter_errors(workstreams)) == []
    substrate_map = YAML(typ="safe").load(examples["project/substrate-map.yaml"])
    schema = json.loads(SUBSTRATE_MAP_COMPANION.read_text(encoding="utf-8"))
    assert list(Draft202012Validator(schema).iter_errors(substrate_map)) == []

    _, config_result = pre_check._check_adopter_config(cap / "project" / "config.yaml")
    workstreams_result = pre_check._check_workstreams_file(cap)
    for result in (config_result, workstreams_result):
        assert result.status == "ok", result
        assert "legacy" not in result.detail, result


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split("."))


@pytest.mark.parametrize("reference", [CONFIG_CARRIER, CONFIG_COMPANION], ids=lambda p: p.name)
def test_the_config_reference_names_no_version_not_yet_shipped(reference: Path) -> None:
    """A version the reference names is one an adopter can have installed. The
    trial read "the 0.55.0 upgrade" under an installed 0.54.0."""
    package = YAML(typ="safe").load(PACKAGE.read_text(encoding="utf-8"))
    shipped = _version(str(package["component"]["version"]))
    for named in re.findall(r"\b(\d+\.\d+\.\d+)\b", reference.read_text(encoding="utf-8")):
        assert _version(named) <= shipped, f"{reference.name} names {named}, after {shipped}"


def test_full_surface_config_validates(validator: Draft202012Validator) -> None:
    """Every documented key at once — the schema must cover the whole surface
    the capability's scripts read, not just the common ones."""
    doc = _minimal() | {
        "gh": {"host": "github.example.com", "default_owner": "some-org"},
        "has_projects_v2_board": True,
        "projects_v2_board_id": 12,
        "projects_v2_node_id": "PVT_kwDOABCD",
        "pre_close_triage_lead_days": 3,
        "code_path_to_doc_mapping": {
            "enforce": True,
            "rules": [{"code": "src/**", "docs": ["README.md"]}],
        },
        "milestone_categories": {
            "milestone": {
                "title_format": "Milestone {n}: {name}",
                "close_trigger_default": "content-based",
                "description": "Outcome bundle of related EPICs.",
            }
        },
        "review": {
            "mode": "agent",
            "human_review": {"reviewer_role": "PM"},
            "agents": {
                "remote_registered": [{"github_login": "claude-bot"}],
                "local_registered": [{"name": "reviewer"}, {"name": "code-review"}],
                "contributed_opt_out": [
                    {
                        "capability": "software-engineering",
                        "reviewer": "docs-reviewer",
                        "reason": "Docs are reviewed by the tech-writing team.",
                    }
                ],
            },
            "floors": {"not_code": [".changes/**", "docs/examples/**"]},
        },
        "mesh_peers": ["github://owner/repo"],
        "mesh_source": "github://governance-owner/repo/path/to/mesh.yaml",
        "repo_owner": "aleskalfas",
        "repo_name": "project-kit",
    }
    assert _errors(validator, doc) == []


def test_legacy_workstreams_shapes_accepted(validator: Draft202012Validator) -> None:
    """Both historical shapes of the `workstreams:` shim stay valid — the bare
    v0.2.0 list and the v0.5.0 mapping form `create-issue` still reads."""
    as_list = _minimal() | {"workstreams": ["capabilities", "cli"]}
    as_mapping = _minimal() | {"workstreams": {"capabilities": {"status": "active"}}}
    assert _errors(validator, as_list) == []
    assert _errors(validator, as_mapping) == []


# --- reject: the reported typo ------------------------------------------


def test_trailing_s_typo_refused_and_names_the_key(
    validator: Draft202012Validator,
) -> None:
    """The #689 case: `has_projects_v2_boards` used to be silently ignored and
    degrade the adopter to label mode. It must now fail, and the message must
    name the offending key so the adopter can find it."""
    doc = _minimal() | {"has_projects_v2_boards": True}
    messages = _errors(validator, doc)
    assert messages, "a misspelled key must not validate"
    assert any("has_projects_v2_boards" in m for m in messages), messages


def test_unknown_top_level_key_refused(validator: Draft202012Validator) -> None:
    doc = _minimal() | {"defualt_branch": "main"}
    assert any("defualt_branch" in m for m in _errors(validator, doc))


def test_unknown_nested_key_refused(validator: Draft202012Validator) -> None:
    """Nested blocks are closed too — a typo inside `gh:` is as silent as one
    at the top level."""
    doc = _minimal() | {"gh": {"hosts": "github.com"}}
    assert any("hosts" in m for m in _errors(validator, doc))


# --- reject: missing required keys ---------------------------------------


@pytest.mark.parametrize("missing", ["schema_version", "workstreams"])
def test_missing_required_key_refused(validator: Draft202012Validator, missing: str) -> None:
    """The required set mirrors `pre-check.py`'s REQUIRED_ADOPTER_CONFIG_FIELDS,
    so shape validation and the pre-check gate agree on what a config must
    carry."""
    doc = _minimal()
    del doc[missing]
    assert any(missing in m for m in _errors(validator, doc))


def test_the_default_branch_is_an_optional_deprecated_alias(
    validator: Draft202012Validator,
) -> None:
    """`default_branch` is a deprecated alias of the backbone's
    `repository.default-branch` (COR-054): no longer required, still accepted."""
    assert _errors(validator, _minimal()) == []
    assert _errors(validator, _minimal() | {"default_branch": "develop"}) == []


def test_required_set_matches_pre_check() -> None:
    """Guard against the two drifting: pre-check names the required fields in
    Python, the schema names them in JSON.

    Parses the tuple rather than substring-matching the file: every one of
    these names also appears elsewhere in `pre-check.py` (the
    `workstreams.yaml` checks, the schema_version reads), so a containment
    check over the whole source is vacuous — it would stay green when the
    shim `workstreams` entry is dropped from the tuple, silently leaving the
    schema requiring a retired field. Set *equality* also catches the
    converse drift (a field added to pre-check, not to the schema).
    """
    pre_check = (CAPABILITY / "scripts" / "pre-check.py").read_text(encoding="utf-8")
    schema = json.loads(CONFIG_COMPANION.read_text(encoding="utf-8"))
    match = re.search(r"REQUIRED_ADOPTER_CONFIG_FIELDS\s*=\s*\(([^)]*)\)", pre_check)
    assert match is not None, "REQUIRED_ADOPTER_CONFIG_FIELDS not found in pre-check.py"
    gate_fields = set(re.findall(r'"([^"]+)"', match.group(1)))
    assert set(schema["required"]) == gate_fields, (
        f"schema required={sorted(schema['required'])} vs pre-check "
        f"REQUIRED_ADOPTER_CONFIG_FIELDS={sorted(gate_fields)} — the shape "
        f"companion and the gate must agree, or `pkit data validate` reports "
        f"green on a config pre-check refuses"
    )


# --- reject: value-level shapes the scripts enforce ----------------------


def test_board_id_must_be_a_number(validator: Draft202012Validator) -> None:
    """`projects_v2_board_id` is the board NUMBER from `gh project list`, not
    its node id — a `PVT_…` value here is the common confusion."""
    doc = _minimal() | {"projects_v2_board_id": "PVT_kwDOABCD"}
    assert _errors(validator, doc)


def test_review_mode_is_a_closed_set(validator: Draft202012Validator) -> None:
    doc = _minimal() | {"review": {"mode": "human-ish"}}
    assert _errors(validator, doc)


@pytest.mark.parametrize(
    "entry",
    [
        {"capability": "software-engineering", "reviewer": "docs-reviewer"},
        {"capability": "software-engineering", "reviewer": "docs-reviewer", "reason": ""},
        {"capability": "software-engineering", "reviewer": "docs-reviewer", "reason": "  "},
        {"capability": "software-engineering", "reason": "No docs gate."},
        {
            "capability": "software-engineering",
            "reviewer": "docs-reviewer",
            "reason": "No docs gate.",
            "workstream": "design",
        },
    ],
)
def test_contributed_opt_out_entry_shape(
    validator: Draft202012Validator,
    entry: dict[str, Any],
) -> None:
    """An opt-out withdraws a merge gate (#148): it names the capability and
    the reviewer, states a reason, and carries nothing else."""
    doc = _minimal() | {"review": {"agents": {"contributed_opt_out": [entry]}}}
    assert _errors(validator, doc)


def test_the_checks_that_start_the_reviewers_are_a_list_of_names(
    validator: Draft202012Validator,
) -> None:
    def named(value: object) -> dict[str, Any]:
        return _minimal() | {"review": {"agents": {"start_after_checks": value}}}

    assert not _errors(validator, named(["the remainder", "lint"]))
    assert not _errors(validator, named([]))
    for wrong in ("the remainder", [7], [""], ["  "]):
        assert _errors(validator, named(wrong)), wrong


def test_the_readings_map_a_reviewer_to_a_whole_number(
    validator: Draft202012Validator,
) -> None:
    def named(value: object) -> dict[str, Any]:
        return _minimal() | {"review": {"agents": {"readings": value}}}

    assert not _errors(validator, named({"code-reviewer": 1, "pm-reviewer": 3}))
    for wrong in ([], 2, {"code-reviewer": 0}, {"code-reviewer": "2"}, {"code-reviewer": None}):
        assert _errors(validator, named(wrong)), wrong


_FOCUS = {"name": "wrong numbers", "text": "Check units."}


@pytest.mark.parametrize(
    ("listed", "accepted"),
    [
        (["what the task says", _FOCUS], True),
        ([{"name": " folded\n", "text": "Check units.\nThen rounding."}], True),
        (["two\u2028lines"], False),
        (["two\nlines"], False),
        (["  "], False),
        ([True], False),
        ([{"name": "wrong numbers"}], False),
        ([{"text": "Check units."}], False),
        ([_FOCUS | {"txt": "Check units."}], False),
        ([], False),
        (None, False),
        ("wrong numbers", False),
    ],
)
def test_the_schema_reads_a_projects_list_as_the_review_does(
    validator: Draft202012Validator, pre_check: ModuleType, listed: object, accepted: bool
) -> None:
    """Each plain name here is one a capability ships, which the schema cannot see."""
    project_readings = pre_check.project_readings
    shipped = (
        [project_readings.Focus(one.strip(), "Look.") for one in listed if isinstance(one, str)]
        if isinstance(listed, list)
        else []
    )
    agents = {"focuses": {"code-reviewer": listed}}
    rule = SimpleNamespace(reviewer="code-reviewer", focuses=shipped)
    read = project_readings.read(agents, [rule], {"code-reviewer"})
    assert (read.problems == ()) is accepted
    assert (not _errors(validator, _minimal() | {"review": {"agents": agents}})) is accepted


@pytest.mark.parametrize(
    ("focuses", "accepted"),
    [(None, True), ({}, True), (5, False), ([], False), ("what breaks it", False)],
)
def test_the_schema_reads_the_lists_as_a_whole_as_the_review_does(
    validator: Draft202012Validator, pre_check: ModuleType, focuses: object, accepted: bool
) -> None:
    agents = {"focuses": focuses}
    read = pre_check.project_readings.read(agents, [], {"code-reviewer"})
    assert (read.problems == ()) is accepted
    assert (not _errors(validator, _minimal() | {"review": {"agents": agents}})) is accepted


@pytest.mark.parametrize("setting", ["focuses", "readings"])
@pytest.mark.parametrize("name", ["code-reviewer", "", "  ", 7, None])
def test_the_schema_reads_a_reviewers_name_as_the_review_does(
    validator: Draft202012Validator, pre_check: ModuleType, setting: str, name: object
) -> None:
    agents = {setting: {name: [_FOCUS] if setting == "focuses" else 2}}
    read = pre_check.project_readings.read(agents, [], {"code-reviewer"})
    refused = bool(_errors(validator, _minimal() | {"review": {"agents": agents}}))
    assert refused is bool(read.problems) is (name != "code-reviewer")


@pytest.mark.parametrize(
    "floors",
    [
        {"not_code": ".changes/**"},
        {"not_code": [".changes/**", 7]},
        {"not_code": [""]},
        {"not_code": ["  "]},
        {"not-code": [".changes/**"]},
    ],
)
def test_not_code_shape(validator: Draft202012Validator, floors: dict[str, Any]) -> None:
    """`review.floors.not_code` is a list of non-empty path patterns (#1178),
    and the `floors` block is closed like every other."""
    doc = _minimal() | {"review": {"floors": floors}}
    assert _errors(validator, doc)


def test_an_empty_not_code_is_valid(validator: Draft202012Validator) -> None:
    doc = _minimal() | {"review": {"floors": {"not_code": []}}}
    assert _errors(validator, doc) == []


def test_doc_mapping_rule_needs_both_halves(validator: Draft202012Validator) -> None:
    """`check-doc-mapping` skips a rule missing `code` or `docs`, so a
    half-written rule is a rule that never fires — refuse it up front."""
    doc = _minimal() | {"code_path_to_doc_mapping": {"rules": [{"code": "src/**"}]}}
    assert _errors(validator, doc)


def test_milestone_category_needs_title_and_trigger(
    validator: Draft202012Validator,
) -> None:
    doc = _minimal() | {"milestone_categories": {"milestone": {"title_format": "M{n}: {name}"}}}
    assert _errors(validator, doc)


def test_milestone_close_trigger_is_a_closed_set(
    validator: Draft202012Validator,
) -> None:
    doc = _minimal() | {
        "milestone_categories": {
            "milestone": {"title_format": "M{n}: {name}", "close_trigger_default": "whenever"}
        }
    }
    assert _errors(validator, doc)


@pytest.mark.parametrize(
    ("value", "valid"),
    [
        pytest.param("off", True, id="off"),
        pytest.param(1, True, id="one"),
        pytest.param(12, True, id="twelve"),
        pytest.param("max", True, id="max"),
        pytest.param(0, False, id="zero"),
        pytest.param(-1, False, id="negative"),
        pytest.param(1.5, False, id="a-fraction"),
        pytest.param("4", False, id="a-number-as-text"),
        pytest.param("many", False, id="an-unknown-word"),
        pytest.param(True, False, id="true"),
        pytest.param(None, False, id="nothing"),
    ],
)
def test_the_ceiling_is_off_a_whole_number_of_at_least_one_or_max(
    validator: Draft202012Validator, value: Any, valid: bool
) -> None:
    """DEC-082 point 1."""
    assert (_errors(validator, {**_minimal(), "subagents": value}) == []) is valid


def test_mesh_peer_must_be_a_github_uri(validator: Draft202012Validator) -> None:
    """`check-mesh` exits with a usage error on any other form."""
    doc = _minimal() | {"mesh_peers": ["https://github.com/owner/repo"]}
    assert _errors(validator, doc)


# --- the COR-023 binding -------------------------------------------------


def test_installed_adopter_config_resolves_its_binding() -> None:
    """The #689 secondary symptom: `pkit data validate` on the adopter's config
    reported `no schema binding found`, making a correct config look
    mis-authored."""
    result = dv.resolve_binding(ADOPTER_CONFIG, REPO_ROOT)
    assert isinstance(result, dv.ResolvedBinding), getattr(result, "message", "")
    assert result.capability == "project-management"
    assert result.schema_name == "config"


def test_installed_adopter_config_validates_through_the_binding() -> None:
    issues = dv.validate_data_file(ADOPTER_CONFIG, REPO_ROOT)
    assert issues == [], [i.message for i in issues]


@pytest.mark.parametrize(
    "other_config",
    [
        Path(".pkit") / "project" / "config.yaml",
        Path(".pkit") / "permissions" / "project" / "config.yaml",
    ],
)
def test_glob_does_not_claim_unrelated_config_files(other_config: Path) -> None:
    """`config.yaml` is a generic name, so the glob is anchored at the installed
    path rather than the `**/config.yaml` form the sibling schemas use. A bare
    glob would claim these files (and any application config an adopter keeps)
    and turn correct files into loud validation failures."""
    path = REPO_ROOT / other_config
    assert path.is_file(), f"fixture drifted: {other_config} no longer exists"
    result = dv.resolve_binding(path, REPO_ROOT)
    assert isinstance(result, dv.BindingError)
