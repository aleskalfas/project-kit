"""Agent points: a data point whose entries are candidate agents (COR-079 point 1),
and `pkit agents candidates`, which answers an agent category from one (ADR-124
point 1).

The staged project is the record's: `product` defines the point of its sketcher,
with a sketcher of its own as the default, and other capabilities and the
project's file offer others."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner
from ruamel.yaml import YAML

from project_kit import agent_points as ap
from project_kit import data_points as dp
from project_kit import install, manifest, package_validate, upgrade, validators
from project_kit.agent_candidates import candidates_document
from project_kit.cli import main
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.connection_capabilities import stage, write_config

ROLE = "product::sketching"
SKETCHER = f"{ROLE}:sketcher"
CATEGORY = "product.sketcher"
FILLER = "docs/pkit/fillers/product/sketching/sketcher.yaml"
PROMISE = "Uses no web tool; saves only through `pkit product sketch add`."

SCHEMA: dict[str, Any] = {
    "type": "array",
    "items": {
        "type": "object",
        "required": ["id", "place", "schema_version", "promise"],
        "additionalProperties": False,
        "properties": {
            "id": {"type": "string"},
            "place": {"type": "string"},
            "schema_version": {"type": "integer"},
            "promise": {"type": "string"},
            "draws": {"enum": ["sketches", "storyboards"]},
        },
    },
}

W = validators.Severity.WARNING
E = validators.Severity.ERROR


# --- staging ------------------------------------------------------------------------


@pytest.fixture
def repo(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    return make_adopter_repo()


def _entry(name: str, place: str, version: int = 1, **extra: Any) -> dict[str, Any]:
    return {"id": name, "place": place, "schema_version": version, "promise": PROMISE, **extra}


def _ships(folder: Path, *agents: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for agent in agents:
        (folder / f"{agent}.md").write_text(f"---\nname: {agent}\n---\nDraws.\n", encoding="utf-8")


def _capability(
    repo: AdopterRepo, name: str, connections: dict[str, Any], agents: tuple[str, ...] = ()
) -> None:
    folder = stage(repo, name, connections).parent
    (folder / "schemas" / "sketcher.schema.json").write_text(json.dumps(SCHEMA), encoding="utf-8")
    _ships(folder / "agents", *agents)


def _point(version: int = 1, **extra: Any) -> dict[str, Any]:
    return {
        "schema_version": version,
        "schema": "sketcher.schema.json",
        "description": f"Who draws the product's sketches. {PROMISE}",
        "combination": "union",
        "agent-category": CATEGORY,
        **extra,
    }


def _default(*entries: dict[str, Any]) -> dict[str, Any]:
    value = list(entries) or [_entry("product-sketcher", "capability:product")]
    return {"default": {"participation": "always", "value": value}}


def _definer(
    repo: AdopterRepo,
    version: int = 1,
    *,
    name: str = "product",
    extensions: Any = None,
    **point: Any,
) -> None:
    """`product`, with the point of its sketcher, and the sketcher it ships."""
    given = point or _default(_entry("product-sketcher", "capability:product", version))
    connections: dict[str, Any] = {
        "roles": [ROLE],
        "extension-points": {"accepts": {SKETCHER: _point(version, **given)}},
    }
    if extensions is not None:
        connections["extensions"] = extensions
    _capability(repo, name, connections, ("product-sketcher",))


def _offers(*entries: Any, version: int = 1, **extra: Any) -> dict[str, Any]:
    entry = {"point": SKETCHER, "schema_version": version, "value": list(entries), **extra}
    return {"contributes": [entry]}


def _offer(
    repo: AdopterRepo, name: str, *entries: Any, version: int = 1, ships: tuple[str, ...] = ()
) -> None:
    _capability(repo, name, {"extensions": _offers(*entries, version=version)}, ships)


def _quick(repo: AdopterRepo, version: int = 1) -> None:
    entry = _entry("quick-sketcher", "capability:quick", version)
    _offer(repo, "quick", entry, version=version, ships=("quick-sketcher",))


def _project(
    repo: AdopterRepo, *entries: Any, version: int = 1, remove: tuple[str, ...] = ()
) -> None:
    document: dict[str, Any] = {"schema_version": version, "value": list(entries)}
    if remove:
        document["remove"] = [{"id": name, "reason": "We do not trust it."} for name in remove]
    repo.write({FILLER: json.dumps(document)})


def stage_every_key(repo: AdopterRepo) -> None:
    """A point whose answer holds every key: a candidate, one suppressed and one in
    error, and an inert filler."""
    _definer(repo, version=2)
    _quick(repo, version=1)
    _project(repo, _entry("our-sketcher", "project", 2), version=2, remove=("quick-sketcher",))


def _answer(category: str = CATEGORY) -> dict[str, Any]:
    """What the command prints, run as a person runs it."""
    result = CliRunner().invoke(main, ["agents", "candidates", category, "--json"])
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout)


def _names(answer: dict[str, Any]) -> list[str]:
    return [candidate["name"] for candidate in answer["candidates"]]


def _refusals(answer: dict[str, Any]) -> list[tuple[str | None, str, str]]:
    return [(r["name"], r["filler"], r["reason"]) for r in answer["refused"]]


def _findings(repo: AdopterRepo) -> list[tuple[str, validators.Severity]]:
    return [(f.location, f.severity) for f in dp.resolve_data_points(repo.root).findings]


def _package_errors(repo: AdopterRepo, name: str = "product") -> dict[str, str]:
    report = next(
        r
        for r in package_validate.validate_installed_packages(repo.root).reports
        if r.file.parent.name == name
    )
    return {f.path: f.message for f in report.errors}


# --- the command: who can fill the point ---------------------------------------------


def test_the_command_lists_each_candidate_the_default_and_why_a_third_is_none(
    repo: AdopterRepo,
) -> None:
    """The Task's example: product's own sketcher and a second capability's are
    candidates, the first by default, and one that names an agent nobody ships
    is none."""
    _definer(repo)
    _quick(repo)
    _offer(repo, "ghosts", _entry("ghost-sketcher", "capability:ghosts"))
    answer = _answer()
    assert answer["declared"] and answer["follows_point"]
    assert (answer["capability"], answer["point"], answer["version"]) == ("product", SKETCHER, 1)
    assert answer["outcome"] == "resolved"
    assert answer["candidates"] == [
        {
            "name": "product-sketcher",
            "filler": "product",
            "place": "capability:product",
            "version": 1,
            "promise": PROMISE,
        },
        {
            "name": "quick-sketcher",
            "filler": "quick",
            "place": "capability:quick",
            "version": 1,
            "promise": PROMISE,
        },
    ]
    assert answer["default"] == "product-sketcher"
    assert answer["only_candidate"] is None
    assert _refusals(answer) == [("ghost-sketcher", "ghosts", "no-definition")]

    shown = CliRunner().invoke(main, ["agents", "candidates", CATEGORY])
    assert shown.exit_code == 0
    assert "product-sketcher (the default), given by product" in shown.stdout
    assert "quick-sketcher, given by quick" in shown.stdout
    assert "ghost-sketcher, given by ghosts: capability ghosts ships no agent" in shown.stdout


def test_a_category_no_capability_declares_is_answered_as_that(repo: AdopterRepo) -> None:
    answer = _answer("product.painter")
    assert not answer["declared"] and not answer["follows_point"]
    assert (answer["point"], answer["outcome"], answer["candidates"]) == (None, None, [])


@pytest.mark.parametrize("text", ["sketcher", "product.", "product.Sketcher", ".sketcher"])
def test_a_text_that_is_no_category_is_a_usage_error(repo: AdopterRepo, text: str) -> None:
    assert CliRunner().invoke(main, ["agents", "candidates", text]).exit_code == 2


def test_a_category_follows_no_point_once_another_capability_provides_the_role(
    repo: AdopterRepo,
) -> None:
    """COR-079 point 2: the choice is a grant of the declaring capability's agents,
    so another provider's point is not the one it holds the choice for."""
    _definer(repo)
    other = {**_point(), "agent-category": "atelier.sketcher"}
    accepts = {"roles": [ROLE], "extension-points": {"accepts": {SKETCHER: other}}}
    _capability(repo, "atelier", accepts)
    write_config(repo, f'connections:\n  providers:\n    "{ROLE}": atelier\n')
    answer = _answer()
    assert answer["declared"] and answer["point"] == SKETCHER
    assert not answer["follows_point"]
    assert "'atelier' is the active provider" in answer["why"]
    assert _answer("atelier.sketcher")["follows_point"]


# --- why a name is no candidate: one test for each reason ------------------------------


def test_a_suppressed_name_is_no_candidate_whatever_version_the_file_targets(
    repo: AdopterRepo,
) -> None:
    _definer(repo, version=2)
    _quick(repo, version=2)
    _project(repo, version=1, remove=("quick-sketcher",))
    answer = _answer()
    assert _names(answer) == ["product-sketcher"]
    assert _refusals(answer) == [("quick-sketcher", "quick", "suppressed")]
    assert answer["suppressed"] == [{"name": "quick-sketcher", "reason": "We do not trust it."}]
    assert answer["project_file"]["readable"] and answer["project_file"]["version"] == 1
    assert "targets version 1" in answer["project_file"]["why"]


def test_a_name_the_project_both_gives_and_suppresses_is_no_candidate(repo: AdopterRepo) -> None:
    _definer(repo)
    _ships(repo.pkit / "agents" / "project", "our-sketcher")
    _project(repo, _entry("our-sketcher", "project"), remove=("our-sketcher",))
    assert _refusals(_answer()) == [("our-sketcher", dp.PROJECT, "suppressed")]
    assert (f"{FILLER}:/value/0", E) in _findings(repo)


def test_an_entry_written_for_another_version_drops_out_alone(repo: AdopterRepo) -> None:
    """The version a candidate is checked by is its own, never its filler's: the
    filler declares the current version, and one of its entries does not."""
    _definer(repo, version=2)
    entries = (
        _entry("quick-sketcher", "capability:quick", 2),
        _entry("slow-sketcher", "capability:quick", 1, dropped_since="an older shape"),
    )
    _offer(repo, "quick", *entries, version=2, ships=("quick-sketcher", "slow-sketcher"))
    answer = _answer()
    assert _names(answer) == ["product-sketcher", "quick-sketcher"]
    assert _refusals(answer) == [("slow-sketcher", "quick", "version")]
    assert answer["inert"] == []
    [(location, severity)] = _findings(repo)
    assert location.endswith("quick/package.yaml:/connections/extensions/contributes/0/value/1")
    assert severity is W


def test_an_entry_in_error_drops_out_alone(repo: AdopterRepo) -> None:
    _definer(repo)
    entries = (
        _entry("quick-sketcher", "capability:quick"),
        "bare-sketcher",
        _entry("painter", "capability:quick", draws="oils"),
        {"place": "capability:quick", "schema_version": 1, "promise": PROMISE},
        _entry("twin", "capability:quick"),
        _entry("twin", "capability:quick"),
        {"id": "unversioned", "place": "capability:quick", "promise": PROMISE},
        {"id": "unplaced", "schema_version": 1, "promise": PROMISE},
    )
    agents = ("quick-sketcher", "bare-sketcher", "painter", "twin", "unversioned", "unplaced")
    _offer(repo, "quick", *entries, ships=agents)
    answer = _answer()
    assert _names(answer) == ["product-sketcher", "quick-sketcher"]
    named = ["bare-sketcher", "painter", None, "twin", "twin", "unversioned", "unplaced"]
    assert _refusals(answer) == [(name, "quick", "malformed") for name in named]
    assert "/draws" in answer["refused"][1]["why"]


@pytest.mark.parametrize("place", ["capability:product", "project", "quick"])
def test_a_capability_vouches_only_for_its_own_definition(repo: AdopterRepo, place: str) -> None:
    _definer(repo)
    _offer(repo, "quick", _entry("product-sketcher", place), ships=("product-sketcher",))
    assert _refusals(_answer()) == [("product-sketcher", "quick", "place")]


def test_a_project_vouches_for_its_own_place_or_one_capabilitys(repo: AdopterRepo) -> None:
    _definer(repo)
    _capability(repo, "studio", {}, ("studio-sketcher",))
    _ships(repo.pkit / "agents" / "project", "our-sketcher")
    _project(
        repo,
        _entry("our-sketcher", "project"),
        _entry("studio-sketcher", "capability:studio"),
        _entry("critic", "core"),
    )
    answer = _answer()
    assert _names(answer) == ["our-sketcher", "product-sketcher", "studio-sketcher"]
    assert _refusals(answer) == [("critic", dp.PROJECT, "place")]
    assert _findings(repo) == [(f"{FILLER}:/value/2", E)]


@pytest.mark.parametrize("promise", ["", None, False])
def test_an_entry_without_its_fillers_declaration_is_no_candidate(
    repo: AdopterRepo, promise: Any
) -> None:
    _definer(repo)
    entry = {**_entry("quick-sketcher", "capability:quick"), "promise": promise}
    _offer(repo, "quick", entry, ships=("quick-sketcher",))
    assert _refusals(_answer()) == [("quick-sketcher", "quick", "no-promise")]


def test_an_inert_fillers_names_are_read_and_are_no_candidates(repo: AdopterRepo) -> None:
    """A filler behind the point drops out alone, and its names still count, so a
    collision its lapse would hide is seen (COR-079 points 1 and 4)."""
    _definer(repo, version=2)
    entries = (_entry("product-sketcher", "capability:quick"), _entry("quick-sketcher", "x"))
    _offer(repo, "quick", *entries, version=1)
    answer = _answer()
    assert _names(answer) == ["product-sketcher"]
    assert _refusals(answer) == [
        ("product-sketcher", "quick", "inert-filler"),
        ("quick-sketcher", "quick", "inert-filler"),
    ]
    [inert] = answer["inert"]
    assert (inert["filler"], inert["names_read"]) == ("quick", True)
    assert answer["names"] == [
        {"name": "product-sketcher", "givers": ["product", "quick"], "by_project": False},
        {"name": "quick-sketcher", "givers": ["quick"], "by_project": False},
    ]


@pytest.mark.parametrize("value", [{"id": "quick-sketcher"}, "quick-sketcher"])
def test_a_capabilitys_value_that_is_no_list_makes_it_inert_with_its_names_unread(
    repo: AdopterRepo, value: Any
) -> None:
    _definer(repo)
    _capability(repo, "quick", {"extensions": _offers(value=value)})
    answer = _answer()
    assert _names(answer) == ["product-sketcher"]
    [inert] = answer["inert"]
    assert (inert["filler"], inert["names_read"]) == ("quick", False)
    [(location, severity)] = _findings(repo)
    assert location.endswith("quick/package.yaml:/connections/extensions/contributes/0")
    assert severity is W


def test_a_value_the_schema_refuses_as_a_whole_is_its_fillers_fault(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(SCHEMA, "maxItems", 1)
    _definer(repo)
    entries = [_entry(name, "capability:quick") for name in ("quick-sketcher", "slow-sketcher")]
    _offer(repo, "quick", *entries, ships=("quick-sketcher", "slow-sketcher"))
    answer = _answer()
    assert _names(answer) == ["product-sketcher"]
    assert [reason for _name, _filler, reason in _refusals(answer)] == ["malformed"] * 2
    assert [(i["filler"], i["names_read"]) for i in answer["inert"]] == [("quick", True)]


@pytest.mark.parametrize(
    "text",
    [
        "value: [",
        json.dumps({"schema_version": 1, "value": [], "removes": [{"id": "x", "reason": "r"}]}),
        json.dumps({"schema_version": 1, "value": "quick-sketcher"}),
    ],
    ids=["does not parse", "malformed envelope", "no list of entries"],
)
def test_a_project_file_that_cannot_be_read_blocks_every_candidate(
    repo: AdopterRepo, text: str
) -> None:
    _definer(repo)
    _quick(repo)
    repo.write({FILLER: text})
    answer = _answer()
    assert answer["outcome"] == "project-file-unreadable"
    assert not answer["project_file"]["readable"] and answer["project_file"]["why"]
    assert _names(answer) == []
    assert sorted(_refusals(answer)) == [
        ("product-sketcher", "product", "project-file"),
        ("quick-sketcher", "quick", "project-file"),
    ]
    assert E in {severity for _location, severity in _findings(repo)}


def test_a_name_two_capabilities_give_leaves_the_point_unresolved_until_the_project_gives_it(
    repo: AdopterRepo,
) -> None:
    _definer(repo)
    for name in ("quick", "swift"):
        _offer(repo, name, _entry("sketcher", f"capability:{name}"), ships=("sketcher",))
    answer = _answer()
    assert (answer["outcome"], _names(answer)) == ("collision", [])
    assert sorted(_refusals(answer)) == [
        ("product-sketcher", "product", "point-unresolved"),
        ("sketcher", "quick", "collision"),
        ("sketcher", "swift", "collision"),
    ]
    _project(repo, _entry("sketcher", "capability:swift"))
    settled = _answer()
    assert _names(settled) == ["product-sketcher", "sketcher"]
    [_product, sketcher] = settled["names"]
    assert sketcher == {"name": "sketcher", "givers": ["quick", "swift"], "by_project": True}


def test_every_reason_has_its_test_above() -> None:
    """The set a reader dispatches on, so a reason added comes with its test."""
    assert {reason.value for reason in ap.NoCandidate} == {
        "suppressed",
        "version",
        "malformed",
        "place",
        "no-promise",
        "no-definition",
        "inert-filler",
        "project-file",
        "collision",
        "point-unresolved",
    }


# --- the fillers: who gives a name, and what an entry in error still holds ---------------


def test_a_name_given_beside_the_default_has_two_givers(repo: AdopterRepo) -> None:
    """`union` lets a capability's entry replace the default's with no collision, so
    the givers say it (ADR-124 point 1)."""
    _definer(repo)
    entry = _entry("product-sketcher", "capability:quick")
    _offer(repo, "quick", entry, ships=("product-sketcher",))
    answer = _answer()
    assert [(c["name"], c["filler"]) for c in answer["candidates"]] == [
        ("product-sketcher", "quick")
    ]
    assert answer["names"] == [
        {"name": "product-sketcher", "givers": ["product", "quick"], "by_project": False}
    ]


def test_a_definer_that_fills_its_own_point_is_one_giver(repo: AdopterRepo) -> None:
    own = _offers(_entry("product-sketcher", "capability:product"))
    _definer(repo, extensions=own)
    assert _answer()["names"] == [
        {"name": "product-sketcher", "givers": ["product"], "by_project": False}
    ]


def test_a_project_entry_that_is_no_candidate_still_holds_its_name(repo: AdopterRepo) -> None:
    """The project overrides quick's entry with one in error: quick's never answers
    in its place, and the others stand."""
    _definer(repo)
    _quick(repo)
    _project(repo, _entry("quick-sketcher", "project"))
    answer = _answer()
    assert _names(answer) == ["product-sketcher"]
    assert _refusals(answer) == [("quick-sketcher", dp.PROJECT, "no-definition")]
    assert answer["names"][1]["by_project"]


def test_a_command_filler_is_refused_and_never_run(repo: AdopterRepo) -> None:
    _definer(repo)
    entry = {"point": SKETCHER, "schema_version": 1, "command": "publish"}
    _capability(repo, "quick", {"extensions": {"contributes": [entry]}})
    script = repo.pkit / "capabilities" / "quick" / "scripts" / "publish.py"
    script.write_text("import pathlib; pathlib.Path('ran').touch()\n", encoding="utf-8")
    answer = _answer()
    assert _names(answer) == ["product-sketcher"]
    [inert] = answer["inert"]
    assert (inert["filler"], inert["names_read"]) == ("quick", False)
    assert not (repo.root / "ran").exists()
    [(location, severity)] = _findings(repo)
    assert location.endswith("contributes/0/command") and severity is E


def test_a_suppression_nobody_gives_is_warned_and_an_inert_fillers_is_not(
    repo: AdopterRepo,
) -> None:
    _definer(repo, version=2)
    _quick(repo, version=1)
    _project(repo, version=2, remove=("quick-sketcher", "quick-skecher"))
    assert (f"{FILLER}:/remove/1", W) in _findings(repo)
    assert not [f for f in _findings(repo) if f[0] == f"{FILLER}:/remove/0"]


# --- what a writer reads: the default, and the only candidate ------------------------------


def test_the_only_candidate_is_named_only_where_nothing_is_unknown(repo: AdopterRepo) -> None:
    accepts = {"roles": [ROLE], "extension-points": {"accepts": {SKETCHER: _point(version=2)}}}
    _capability(repo, "product", accepts)
    assert (_answer()["outcome"], _answer()["only_candidate"]) == ("unfilled", None)
    _quick(repo, version=2)
    alone = _answer()
    assert (alone["default"], alone["only_candidate"]) == (None, "quick-sketcher")
    # What an inert filler would have offered is unknown, not absent (COR-079 point 8).
    _offer(repo, "slow", _entry("slow-sketcher", "capability:slow"), version=1)
    behind = _answer()
    assert (_names(behind), behind["only_candidate"]) == (["quick-sketcher"], None)


def test_the_default_is_named_whatever_became_of_it(repo: AdopterRepo) -> None:
    _definer(repo)
    _project(repo, remove=("product-sketcher",))
    answer = _answer()
    assert (_names(answer), answer["default"]) == ([], "product-sketcher")
    assert answer["outcome"] == "resolved"


# --- one builder, and the point's own document ----------------------------------------------


def test_the_command_prints_the_document_the_binarys_parts_build(repo: AdopterRepo) -> None:
    _definer(repo)
    _quick(repo)
    assert _answer() == candidates_document(repo.root, CATEGORY)


def test_the_points_document_carries_its_facts(repo: AdopterRepo) -> None:
    _definer(repo)
    _quick(repo)
    _project(repo, remove=("quick-sketcher",))
    result = CliRunner().invoke(main, ["connections", "resolve", SKETCHER, "--json"])
    assert result.exit_code == 0, result.output
    document = json.loads(result.stdout)
    assert document["value"] == [_entry("product-sketcher", "capability:product")]
    facts = document["agent_point"]
    answer = _answer()
    assert facts == {key: answer[key] for key in facts}
    assert dp.point_document(dp.point_from_document(document)) == document


# --- the answer rests on content alone ------------------------------------------------------


def test_the_answer_in_the_middle_of_a_transition_is_the_one_it_ends_with(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Asked where the agents deploy runs, at step 8: the target is recorded and the
    completion is not (ADR-065 point 14)."""
    _definer(repo, version=2)
    _quick(repo, version=2)
    _offer(repo, "slow", _entry("slow-sketcher", "capability:slow"), version=1)
    path = repo.pkit / "manifest.yaml"
    recorded = manifest.read_backbone_manifest(repo.root)
    assert recorded is not None
    target = recorded.backbone_version
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace(target, "0.1.0"), encoding="utf-8")
    asked: list[tuple[str | None, dict[str, Any]]] = []
    real = install.run_installed_adapter_primitives

    def asking(*args: Any, **kwargs: Any) -> Any:
        states = manifest.read_backbone_manifest(repo.root)
        assert states is not None and states.backbone_version == target
        asked.append((states.completed_version, _answer()))
        return real(*args, **kwargs)

    monkeypatch.setattr(install, "run_installed_adapter_primitives", asking)
    upgrade.run_upgrade(repo.root)

    ended = manifest.read_backbone_manifest(repo.root)
    assert ended is not None and ended.completed_version == target
    [(completed, answer)] = asked
    assert completed == "0.1.0"
    assert _names(answer) == ["product-sketcher", "quick-sketcher"]
    assert answer == _answer()


# --- the declaration -------------------------------------------------------------------------


def test_a_well_formed_agent_point_validates(repo: AdopterRepo) -> None:
    _definer(repo)
    assert _package_errors(repo) == {}


_AT = f"/connections/extension-points/accepts/{SKETCHER.replace('/', '~1')}"


@pytest.mark.parametrize(
    ("point", "at", "says"),
    [
        ({"combination": "additive"}, "/combination", "`combination` is `union`"),
        ({"inert": "fail"}, "/inert", "`inert` is `fallback`"),
        ({"agent-category": "quick.sketcher"}, "/agent-category", "is not named `product.<word>`"),
        (
            {"default": {"participation": "alone", "value": [_entry("product-sketcher", "x")]}},
            "/default/participation",
            "takes part `always`",
        ),
        (
            {"default": {"participation": "always", "value": []}},
            "/default/value",
            "a list of one candidate",
        ),
    ],
)
def test_a_declaration_that_is_no_agent_points_is_an_error_and_resolves_to_nothing(
    repo: AdopterRepo, point: dict[str, Any], at: str, says: str
) -> None:
    _definer(repo, **point)
    errors = _package_errors(repo)
    assert says in errors[f"{_AT}{at}"]
    resolved, _why = dp.resolve_point(repo.root, SKETCHER)
    assert resolved is not None and resolved.outcome is dp.Outcome.DEFINER_DEFECT
    assert resolved.agents is not None and resolved.agents.candidates == ()


@pytest.mark.parametrize(
    ("entry", "says"),
    [
        (_entry("nobody", "capability:product"), "ships no agent named 'nobody'"),
        (_entry("product-sketcher", "capability:product", 2), "targets version 2"),
        (_entry("product-sketcher", "project"), "vouches only for its own"),
    ],
)
def test_a_default_that_is_no_candidate_is_the_definers_error(
    repo: AdopterRepo, entry: dict[str, Any], says: str
) -> None:
    _definer(repo, **_default(entry))
    assert says in _package_errors(repo)[f"{_AT}/default/value/0"]


def test_one_category_holds_the_choice_for_one_point(repo: AdopterRepo) -> None:
    painter = f"{ROLE}:painter"
    accepts = {SKETCHER: _point(), painter: _point()}
    _capability(repo, "product", {"roles": [ROLE], "extension-points": {"accepts": accepts}})
    errors = _package_errors(repo)
    path = f"/connections/extension-points/accepts/{painter}/agent-category"
    assert "holds the choice for one point" in errors[path]
    assert not _answer()["follows_point"]


def test_a_category_is_no_write_category_too(repo: AdopterRepo) -> None:
    _definer(repo)
    path = repo.pkit / "capabilities" / "product" / "package.yaml"
    yaml = YAML()
    package = yaml.load(path.read_text(encoding="utf-8"))
    package["write_categories"] = {CATEGORY: {"owner": "product-sketcher"}}
    with path.open("w", encoding="utf-8") as handle:
        yaml.dump(package, handle)
    assert "is a write category too" in _package_errors(repo)[f"{_AT}/agent-category"]


def test_no_shipped_capability_declares_an_agent_point() -> None:
    """Every deploy, run and report is as it was until one does."""
    packages = Path(__file__).parents[1] / ".pkit" / "capabilities"
    files = sorted(packages.glob("*/package.yaml"))
    assert files
    for file in files:
        assert ap.CATEGORY_KEY not in file.read_text(encoding="utf-8"), file
