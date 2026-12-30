"""product-development: the point a sketcher fills, and the guide's reach through it
([product-development:DEC-007-sketching-elements] point 9; COR-079).

The capability is the shipped one, installed in a project of the test's own, and the choice and
the deploy are the real ones. So what is held here is what the guide's deployed copy lets it start
in a project that chose nobody, that chose the capability's own sketcher or another's, and that
dropped one.
"""

from __future__ import annotations

import json
import re
from typing import Any

import pytest
from click.testing import CliRunner
from jsonschema import Draft202012Validator
from ruamel.yaml import YAML

from project_kit import agents_overlay, install
from project_kit.cli import main
from tests import product_development_world as pd
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.connection_capabilities import stage

POINT = "product-development::sketching:sketcher"
CATEGORY = "product-development.sketcher"
RESEARCHER = "product-researcher"
OWN = "product-sketcher"
OTHER = "quick-sketcher"
FILLER = "docs/pkit/fillers/product-development/sketching/sketcher.yaml"

#: Where the capability has an agent run the command that chooses a sketcher.
CHOOSERS = ("agents/product-guide.md", "skills/product-development/sketching.md")
CHOICE = re.compile(r"pkit agents appoint (\S+) <agent>")

# The real step, which `make_adopter_repo` stands in for.
_RUN_ADAPTER_PRIMITIVE = install._run_adapter_primitive


def _point() -> dict[str, Any]:
    package = YAML(typ="safe").load((pd.CAPABILITY / "package.yaml").read_text(encoding="utf-8"))
    return package["connections"]["extension-points"]["accepts"][POINT]


def _own_entry() -> dict[str, Any]:
    [own] = _point()["default"]["value"]
    return own


def _offer_another(repo: AdopterRepo) -> None:
    """The capability `quick`, which ships a sketcher and offers it."""
    entry = {**_own_entry(), "id": OTHER, "place": "capability:quick"}
    filler = {"point": POINT, "schema_version": 1, "value": [entry]}
    agents = stage(repo, "quick", {"extensions": {"contributes": [filler]}}).parent / "agents"
    agents.mkdir()
    (agents / f"{OTHER}.md").write_text(
        f"---\nname: {OTHER}\ndescription: Draws.\ntools: [Read, Write, Bash]\n---\n\nDraws.\n",
        encoding="utf-8",
    )


@pytest.fixture
def cafe(make_adopter_repo: MakeAdopterRepo, monkeypatch: pytest.MonkeyPatch) -> AdopterRepo:
    repo = make_adopter_repo(capabilities=("evidence", "product-development"))
    monkeypatch.setattr(install, "_run_adapter_primitive", _RUN_ADAPTER_PRIMITIVE)
    return repo


def _choose(agent: str) -> str:
    result = CliRunner().invoke(main, ["agents", "appoint", CATEGORY, agent, "--yes"])
    assert result.exit_code == 0, result.output
    return result.output


def _guide(repo: AdopterRepo) -> tuple[str, dict[str, Any]]:
    """The deployed guide's tools, and what its opening statement says of the sketcher."""
    text = (repo.root / ".claude" / "agents" / "product-guide.md").read_text(encoding="utf-8")
    [tools] = [line for line in text.splitlines() if line.startswith("tools: ")]
    block = text.partition("**Agents your grant reaches")[2].partition("```json\n")[2]
    return tools, json.loads(block.partition("```")[0])[CATEGORY]


# --- the point --------------------------------------------------------------------------------


def test_the_point_is_the_one_its_record_decides() -> None:
    point = _point()
    assert (point["combination"], point["inert"]) == ("union", "fallback")
    assert point["agent-category"] == CATEGORY
    assert point["default"]["participation"] == "always"
    assert _own_entry()["id"] == OWN


def test_a_candidate_declares_the_promise_word_for_word() -> None:
    schema = json.loads((pd.CAPABILITY / "schemas" / _point()["schema"]).read_text("utf-8"))
    entries, own = Draft202012Validator(schema), _own_entry()
    assert entries.is_valid([own])
    assert not entries.is_valid([{**own, "promise": "Draws nicely"}])
    assert not entries.is_valid([{key: own[key] for key in own if key != "promise"}])


@pytest.mark.parametrize("file", CHOOSERS)
def test_the_command_that_chooses_is_given_for_the_points_category(file: str) -> None:
    named = CHOICE.findall((pd.CAPABILITY / file).read_text(encoding="utf-8"))
    assert named and set(named) == {CATEGORY}


# --- what the guide's deployed copy reaches ---------------------------------------------------


def test_with_nobody_chosen_the_guide_reaches_the_researcher_alone(cafe: AdopterRepo) -> None:
    agents_overlay.deploy_agents(cafe.root)
    tools, said = _guide(cafe)
    assert f"Agent({RESEARCHER})" in tools
    assert said["agent"] is None and said["reason"]


def test_the_projects_choice_reaches_the_guides_grant(cafe: AdopterRepo) -> None:
    _choose(OWN)
    tools, said = _guide(cafe)
    assert f"Agent({RESEARCHER}, {OWN})" in tools
    assert said == {"agent": OWN}


def test_another_capabilitys_sketcher_fills_the_point(cafe: AdopterRepo) -> None:
    _offer_another(cafe)
    assert "by quick" in _choose(OTHER)
    tools, said = _guide(cafe)
    assert f"Agent({RESEARCHER}, {OTHER})" in tools
    assert said == {"agent": OTHER}


def test_a_candidate_the_project_drops_reaches_no_grant(cafe: AdopterRepo) -> None:
    _offer_another(cafe)
    _choose(OTHER)
    drops = {"schema_version": 1, "value": [], "remove": [{"id": OTHER, "reason": "Not trusted."}]}
    cafe.write({FILLER: json.dumps(drops)})
    agents_overlay.deploy_agents(cafe.root)
    tools, said = _guide(cafe)
    assert f"Agent({RESEARCHER})" in tools
    assert said["agent"] is None and said["reason"]
