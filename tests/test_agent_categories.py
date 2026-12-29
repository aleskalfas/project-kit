"""The one check of which agent a grant's category stands for, and the one test of whether
a deploy refuses a definition (COR-079 point 4, ADR-124 points 2, 3, 5 and 6).

The staged project is the record's: `product`'s guide names the category of sketchers in
its grant, and the project's overlay holds the one it chose. Each document the check is
handed is the one `pkit agents candidates` prints.

- the chosen agent is the answer where every part holds, and each part that fails or
  cannot be told is named, one test for each;
- an undefined category and an empty list are no failures;
- the deploy's refusal answers as the shipped resolver does, under every version-1
  declaration;
- what a copy's mark records, and whether a recorded line is out of date;
- whether a definition names an agent category at all;
- the module loads nothing at module level, and no neutral module loads it.
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from project_kit import agent_categories
from project_kit.agent_candidates import candidates_document
from tests import agent_point_world as world
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.agent_point_world import CATEGORY

REPO = Path(__file__).resolve().parents[1]
MODULE = REPO / agent_categories.MODULE

GUIDE = "product-guide"
RESEARCHER = "product-researcher"
CHOSEN = "quick-sketcher"
GRANT = f"[Read, Agent({RESEARCHER}), Agent(<{CATEGORY}>)]"

FUNCTIONS = (
    "check",
    "deploy_refusal",
    "misread_categories",
    "candidate_fault",
    "candidate_refusal",
    "out_of_date",
)


# --- staging ----------------------------------------------------------------------------


def _definition(name: str, front: str = "") -> str:
    return f"---\nname: {name}\ndescription: Works.\n{front}---\n\nWorks.\n"


@pytest.fixture
def repo(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    """`product` with its guide, `quick` with the sketcher the project chose, and an
    adapter measured to narrow `Agent` to one agent and to several."""
    repo = make_adopter_repo()
    world.definer(repo)
    world.quick(repo)
    world.write_guide(repo, GRANT)
    world.choose(repo, CHOSEN)
    world.measured(repo)
    return repo


def _load(repo: AdopterRepo) -> Any:
    return agent_categories.load(repo.root, FUNCTIONS)


def _check(
    repo: AdopterRepo,
    *,
    place: str = "capability:product",
    front: str = f"tools: {GRANT}\n",
    categories: tuple[str, ...] = (CATEGORY,),
    **documents: Any,
) -> dict[str, Any]:
    """The check's answers for the guide's definition, each by its category."""
    module = _load(repo)
    given = {name: candidates_document(repo.root, name) for name in categories}
    given.update(documents.get("documents", {}))
    definition = module.Definition(GUIDE, place, _definition(GUIDE, front))
    answers = module.check(repo.root, world.adapter(repo), definition, given)
    return {answer.category: answer for answer in answers}


def _failed(repo: AdopterRepo, **how: Any) -> tuple[str | None, str]:
    """The part of the check the sketcher's category fails, and why."""
    answer = _check(repo, **how)[CATEGORY]
    assert answer.agent is None and answer.why
    return answer.part, answer.why


# --- the answer ----------------------------------------------------------------------------


def test_the_agent_the_project_chose_is_the_answer(repo: AdopterRepo) -> None:
    """The Task's example: the guide's grant names the category of sketchers, and the
    check answers the one name the project picked."""
    answer = _check(repo)[CATEGORY]
    assert (answer.agent, answer.part, answer.value) == (CHOSEN, None, (CHOSEN,))
    world.choose(repo, "product-sketcher")
    assert _check(repo)[CATEGORY].agent == "product-sketcher"


def test_an_agents_own_override_decides_for_it(repo: AdopterRepo) -> None:
    world.write_overlay(
        repo, {CATEGORY: [CHOSEN], "overrides": {GUIDE: {CATEGORY: ["product-sketcher"]}}}
    )
    assert _check(repo)[CATEGORY].agent == "product-sketcher"


@pytest.mark.parametrize(
    ("overlay", "value", "why"),
    [({}, None, "names nothing"), ({CATEGORY: []}, (), "the project chose no agent")],
)
def test_no_choice_is_no_failure(
    repo: AdopterRepo, overlay: dict[str, Any], value: Any, why: str
) -> None:
    world.write_overlay(repo, overlay)
    answer = _check(repo)[CATEGORY]
    assert (answer.agent, answer.part, answer.value) == (None, None, value)
    assert why in answer.why


# --- one test for each part that fails -------------------------------------------------------


@pytest.mark.parametrize(
    "value",
    [[CHOSEN, "product-sketcher"], ["quick-sketcher, x"], ["../quick"], ["<other>"], ["*"]],
)
def test_a_value_that_is_not_one_agents_name(repo: AdopterRepo, value: list[str]) -> None:
    world.write_overlay(repo, {CATEGORY: value})
    part, why = _failed(repo)
    assert part == "not-one-name"
    assert value[0] in why


def test_a_definition_that_may_not_name_the_category(repo: AdopterRepo) -> None:
    """Only the declaring capability's agents and the project's own may."""
    for place in ("capability:quick", "core"):
        part, why = _failed(repo, place=place)
        assert part == "not-its-category"
        assert "an agent of capability product" in why
    assert _check(repo, place="project")[CATEGORY].agent == CHOSEN


def test_a_category_that_is_no_agent_category(repo: AdopterRepo) -> None:
    world.write_overlay(repo, {"work-paths": [CHOSEN], "product.painter": [CHOSEN]})
    front = "tools: [Agent(<work-paths>), Agent(<product.painter>)]\n"
    answers = _check(repo, front=front, categories=("product.painter",))
    assert {name: answer.part for name, answer in answers.items()} == {
        "work-paths": "no-agent-category",
        "product.painter": "no-agent-category",
    }
    assert "no installed capability declares" in answers["product.painter"].why


def test_a_category_that_follows_no_point(repo: AdopterRepo) -> None:
    other = {**world.agent_point(), "agent-category": "atelier.sketcher"}
    accepts = {"roles": [world.ROLE], "extension-points": {"accepts": {world.SKETCHER: other}}}
    world.capability(repo, "atelier", accepts)
    world.write_providers(repo, "atelier")
    part, why = _failed(repo)
    assert part == "no-agent-category"
    assert "'atelier' is the active provider" in why


def test_a_tool_the_adapter_does_not_declare(repo: AdopterRepo) -> None:
    """Its entry names no agent category, so a copy's mark records nothing of it."""
    world.measured(repo, tools=())
    assert _failed(repo)[0] == "tool-not-declared"
    assert not _check(repo)[CATEGORY].recorded
    world.version_1(repo)
    assert _failed(repo)[0] == "tool-not-declared"


@pytest.mark.parametrize(
    "document",
    [None, [], {}, {"schema_version": 2}, {"schema_version": 1, "follows_point": True, "why": ""}],
)
def test_a_document_the_check_cannot_read(repo: AdopterRepo, document: Any) -> None:
    assert _failed(repo, documents={CATEGORY: document})[0] == "point-unread"


def test_a_key_the_check_does_not_know_is_read_past(repo: AdopterRepo) -> None:
    document = {**candidates_document(repo.root, CATEGORY), "new": 1}
    assert _check(repo, documents={CATEGORY: document})[CATEGORY].agent == CHOSEN


def test_a_projects_file_that_cannot_be_read(repo: AdopterRepo) -> None:
    repo.write({world.FILLER: "value: [\n"})
    assert _failed(repo)[0] == "project-file-unread"


@pytest.mark.parametrize("how", ["unknown", "suppressed", "older version", "inert"])
def test_a_name_that_is_no_candidate(repo: AdopterRepo, how: str) -> None:
    says = {
        "unknown": "no filler gives it",
        "suppressed": "the project's file suppresses it",
        "older version": "targets version 1",
        "inert": "version 1",
    }[how]
    if how == "unknown":
        world.choose(repo, "ghost")
    elif how == "suppressed":
        world.project(repo, remove=(CHOSEN,))
    else:
        world.definer(repo, version=2)
        world.write_guide(repo, GRANT)
        if how == "older version":
            stale = world.entry(CHOSEN, "capability:quick", 1)
            world.offer(repo, "quick", stale, version=2, ships=(CHOSEN,))
    part, why = _failed(repo)
    assert part == "no-candidate"
    assert says in why


def test_a_name_two_capabilities_give(repo: AdopterRepo) -> None:
    """The collision leaves the point with no candidate at all, and the check still says
    that it is the two givers, until the project gives the name itself."""
    world.offer(repo, "atelier", world.entry(CHOSEN, "capability:atelier"), ships=(CHOSEN,))
    part, why = _failed(repo)
    assert part == "several-givers"
    assert "atelier and quick each give quick-sketcher" in why
    assert candidates_document(repo.root, CATEGORY)["candidates"] == []
    world.project(repo, world.entry(CHOSEN, "capability:atelier"))
    assert _check(repo)[CATEGORY].agent == CHOSEN


def test_a_name_a_capability_gives_beside_the_default(repo: AdopterRepo) -> None:
    """A candidate all the same, since the point merges the two, and still two givers."""
    world.choose(repo, "product-sketcher")
    name = "product-sketcher"
    world.offer(repo, "atelier", world.entry(name, "capability:atelier"), ships=(name,))
    assert _failed(repo)[0] == "several-givers"


def test_a_collision_over_another_name_is_not_this_names(repo: AdopterRepo) -> None:
    for name in ("atelier", "studio"):
        world.offer(repo, name, world.entry("twin", f"capability:{name}"), ships=("twin",))
    part, why = _failed(repo)
    assert part == "no-candidate"
    assert "does not resolve" in why


def test_a_definition_from_another_place_than_the_one_vouched_for(repo: AdopterRepo) -> None:
    world.ships(repo.pkit / "agents" / "project", CHOSEN)
    part, why = _failed(repo)
    assert part == "another-definition"
    assert "the project's definition" in why and "vouches for capability quick's" in why


def test_a_definition_the_picker_cannot_tell(repo: AdopterRepo) -> None:
    """The document was read before the records broke, so the picker is what cannot tell."""
    document = candidates_document(repo.root, CATEGORY)
    (repo.pkit / "manifest.yaml").write_text("components: [\n", encoding="utf-8")
    module = _load(repo)
    definition = module.Definition(GUIDE, "project", _definition(GUIDE, f"tools: {GRANT}\n"))
    [answer] = module.check(repo.root, world.adapter(repo), definition, {CATEGORY: document})
    assert answer.part == "another-definition"


@pytest.mark.parametrize(
    ("front", "says"),
    [
        ("tools: [Read]\nwithheld: [Write]\n", "its tool access is refused"),
        ("owns: [<quick.sheets>]\n", "category <quick.sheets> referenced but not defined"),
    ],
)
def test_a_definition_the_deploy_refuses(repo: AdopterRepo, front: str, says: str) -> None:
    """Its reason is the refusal's own, and the guide that names the category is not
    refused for it."""
    world.write_agent(repo, "quick", CHOSEN, front)
    part, why = _failed(repo)
    assert part == "definition-refused"
    assert says in why
    text = _definition(GUIDE, f"tools: {GRANT}\n")
    assert _load(repo).deploy_refusal(repo.root, world.adapter(repo), GUIDE, text) is None


def test_a_definition_in_both_layouts_is_refused(repo: AdopterRepo) -> None:
    agents = repo.pkit / "capabilities" / "quick" / "agents"
    world.ships(agents / CHOSEN, CHOSEN)
    part, why = _failed(repo)
    assert part == "definition-refused"
    assert "two texts" in why


def test_a_harness_measured_not_to_narrow_the_tool(repo: AdopterRepo) -> None:
    world.measured(repo, one=False, several=False)
    assert _failed(repo, front=f"tools: [Agent(<{CATEGORY}>)]\n")[0] == "not-narrowed"


def test_a_harness_measured_for_one_name_only(repo: AdopterRepo) -> None:
    """The category's entry is written where it is the tool's one name, and not beside
    another, which the grant names itself."""
    world.measured(repo, several=False)
    part, why = _failed(repo)
    assert part == "one-name-only"
    assert f"{RESEARCHER}, {CHOSEN}" in why
    alone = _check(repo, front=f"tools: [Agent(<{CATEGORY}>)]\n")
    assert alone[CATEGORY].agent == CHOSEN
    again = _check(repo, front=f"tools: [Agent({CHOSEN}), Agent(<{CATEGORY}>)]\n")
    assert again[CATEGORY].agent == CHOSEN


def test_two_categories_of_one_grant_stand_beside_each_other(repo: AdopterRepo) -> None:
    """Each by its own document; measured for one name only, neither is written."""
    painter = {
        **world.agent_point(),
        "agent-category": "product.painter",
        **world.default(world.entry("product-sketcher", "capability:product")),
    }
    sketcher = {**world.agent_point(), **world.default()}
    accepts = {world.SKETCHER: sketcher, f"{world.ROLE}:painter": painter}
    connections = {"roles": [world.ROLE], "extension-points": {"accepts": accepts}}
    world.capability(repo, "product", connections, ("product-sketcher",))
    world.write_overlay(repo, {CATEGORY: [CHOSEN], "product.painter": ["product-sketcher"]})
    front = f"tools: [Agent(<{CATEGORY}>), Agent(<product.painter>)]\n"
    categories = (CATEGORY, "product.painter")
    both = _check(repo, front=front, categories=categories)
    assert [answer.agent for answer in both.values()] == [CHOSEN, "product-sketcher"]
    world.measured(repo, several=False)
    neither = _check(repo, front=front, categories=categories)
    assert {answer.part for answer in neither.values()} == {"one-name-only"}


def test_the_parts_are_the_twelve_tested_above_in_their_order() -> None:
    """A closed set, which a copy's mark records: one added or renamed shows here."""
    assert agent_categories.load(REPO, FUNCTIONS).PARTS == (
        "not-one-name",
        "not-its-category",
        "no-agent-category",
        "tool-not-declared",
        "point-unread",
        "project-file-unread",
        "no-candidate",
        "several-givers",
        "another-definition",
        "definition-refused",
        "not-narrowed",
        "one-name-only",
    )


# --- the candidate's parts alone, for a writer ------------------------------------------------


def test_a_writer_asks_of_the_candidate_alone(repo: AdopterRepo) -> None:
    """Neither the overlay's value nor the harness takes part, and the deploy's refusal is
    answered apart."""
    world.write_overlay(repo, {})
    world.measured(repo, one=False, several=False)
    module, document = _load(repo), candidates_document(repo.root, CATEGORY)
    assert module.candidate_fault(repo.root, CHOSEN, document) is None
    ghost = module.candidate_fault(repo.root, "ghost", document)
    assert ghost is not None and ghost.part == "no-candidate"
    assert module.candidate_fault(repo.root, "a, b", document).part == "not-one-name"
    assert module.candidate_fault(repo.root, CHOSEN, None).part == "point-unread"
    follows_none = candidates_document(repo.root, "product.painter")
    assert module.candidate_fault(repo.root, CHOSEN, follows_none).part == "no-agent-category"
    assert module.candidate_refusal(repo.root, world.adapter(repo), CHOSEN) is None
    world.write_agent(repo, "quick", CHOSEN, "withheld: [Wrokflow]\n")
    assert module.candidate_fault(repo.root, CHOSEN, document) is None
    refusal = module.candidate_refusal(repo.root, world.adapter(repo), CHOSEN)
    assert refusal.cause == "tool-access"
    with pytest.raises(module.CannotTell):
        module.candidate_refusal(repo.root, world.adapter(repo), "ghost")


# --- the deploy's refusal ------------------------------------------------------------------------

#: A definition's front matter, the overlay beside it, and the cause for which the deploy
#: refuses it, None where it deploys.
DEFINITIONS: tuple[tuple[str, str, str | None], ...] = (
    ("name: a\n", "", None),
    ("name: a\ntools: [Read, Agent(worker), 'Task(b, c)']\n", "", None),
    ("name: a\nwithheld: [Workflow]\n", "", None),
    ("name: a\ntools: [Read]\nwithheld: [Write]\n", "", "tool-access"),
    ("name: a\nwithheld: [Wrokflow]\n", "", "tool-access"),
    ("name: a\nwithheld: ['Bash(rm:*)']\n", "", "tool-access"),
    ("name: a\ntools: [read-file]\n", "", "tool-access"),
    ("name: a\nwithheld: [Workflow]\ndisallowedTools: [Monitor]\n", "", "tool-access"),
    ("name: b\n", "", "agent-name"),
    ("name: a\nneeds: [\n", "", "front-matter"),
    ("name: a\nowns: [<docs>]\n", "docs: [docs/]\n", None),
    ("name: a\nowns: [<docs>]\n", "", "undefined-category"),
    ("name: a\nowns: [<docs>]\nneeds: [<more>]\n", "docs:\n", "undefined-category"),
    ("name: a\nreads:\n  patterns: [<docs>]\n", "", None),
    (
        "name: a\nowns: [<process-authoring-targets>]\n",
        "process-authoring-targets: [.pkit/agents/core/]\n",
        "write-grant",
    ),
    ("name: b\nwithheld: [Wrokflow]\n", "", "tool-access"),
)

#: A change to the shipped adapter's declaration, still at version 1.
VERSION_1: tuple[dict[str, Any], ...] = (
    {},
    {"withheld_admits": []},
    {"name_forms": []},
    {"known_tools": []},
    {"name_forms": [{"pattern": ".*", "argument": False, "description": "a name alone"}]},
    {"keys": {"tools": "allowed", "withheld": "denied"}},
)

#: The resolver's exit for each cause: its own for the tool access, one for any other.
EXITS = {None: 0, "tool-access": 3}


@pytest.fixture(scope="module")
def resolver_tree(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The shipped resolver and the neutral modules in a tree of their own."""
    root = tmp_path_factory.mktemp("resolver")
    for folder, names in (
        ("agents", ("tool_access", "definition_source", "overlay_values", "agent_categories")),
        ("lifecycle", ("ownership", "capability_records")),
        ("adapters/claude-code", ("_resolve_agent",)),
    ):
        (root / ".pkit" / folder).mkdir(parents=True)
        for name in names:
            source = REPO / ".pkit" / folder / f"{name}.py"
            (root / ".pkit" / folder / f"{name}.py").write_bytes(source.read_bytes())
    (root / ".pkit" / "agents" / "project").mkdir()
    return root


@pytest.mark.parametrize("change", VERSION_1, ids=lambda change: "-".join(change) or "shipped")
def test_under_every_version_1_declaration_it_answers_as_the_resolver_does(
    resolver_tree: Path, change: dict[str, Any], tmp_path: Path
) -> None:
    """The shipped resolver keeps its own refusals until it asks this test, so the two are
    held to one answer here: the same definitions refused, for the tool access or for
    another cause, and in the same words (ADR-124, "Safe at each cut")."""
    adapter = resolver_tree / ".pkit" / "adapters" / "claude-code"
    document = {**world.shipped_declaration(), **change}
    (adapter / "tool-access.json").write_text(json.dumps(document), encoding="utf-8")
    module = agent_categories.load(resolver_tree, FUNCTIONS)
    overlay = resolver_tree / ".pkit" / "agents" / "project" / "overlay.yaml"
    source = tmp_path / "a.md"
    causes = set()
    for front, given, cause in DEFINITIONS:
        text = f"---\n{front}---\n\nWorks.\n"
        source.write_text(text, encoding="utf-8")
        overlay.write_text(given, encoding="utf-8")
        run = subprocess.run(
            [sys.executable, "-B", str(adapter / "_resolve_agent.py"), str(source), "a", overlay],
            capture_output=True,
            text=True,
            check=False,
        )
        refusal = module.deploy_refusal(resolver_tree, adapter, "a", text)
        answered = None if refusal is None else refusal.cause
        assert run.returncode == EXITS.get(answered, 1), (front, change, run.stderr)
        if not change:
            assert answered == cause, front
        if refusal is not None and answered != "front-matter":
            said = run.stderr.splitlines()[0]
            assert refusal.why.replace(module.OVERLAY, str(overlay)) in said, (front, said)
        causes.add(answered)
    assert "tool-access" in causes and "agent-name" in causes


@pytest.mark.parametrize("front", ["", "name: b\n", f"owns: [<{CATEGORY}>]\n"])
def test_a_withheld_list_that_names_an_agent_category_is_refused_for_its_tool_access(
    repo: AdopterRepo, front: str
) -> None:
    text = f"---\n{front}withheld: [Agent(<{CATEGORY}>)]\n---\n\nWorks.\n"
    refusal = _load(repo).deploy_refusal(repo.root, world.adapter(repo), GUIDE, text)
    assert refusal is not None and refusal.cause == "tool-access"
    assert "a withheld list never names one" in refusal.sentence


def test_a_grant_of_names_the_harness_does_not_narrow_is_refused(repo: AdopterRepo) -> None:
    """COR-079 point 5, for a literal name; the category beside it is not what refuses."""
    world.measured(repo, one=False, several=False)
    refused = _load(repo).deploy_refusal
    text = _definition(GUIDE, f"tools: {GRANT}\n")
    refusal = refused(repo.root, world.adapter(repo), GUIDE, text)
    assert refusal is not None and refusal.cause == "tool-access"
    assert f"`Agent({RESEARCHER})`" in refusal.why
    assert refusal.access.names("Agent")
    alone = _definition(GUIDE, f"tools: [Agent(<{CATEGORY}>)]\n")
    assert refused(repo.root, world.adapter(repo), GUIDE, alone) is None


TWO_IN_ONE = f"Agent(<{CATEGORY}>, <product.painter>)"


def test_two_categories_in_one_entry_are_names_and_no_category(repo: AdopterRepo) -> None:
    """The entry is refused where one naming two agents is, though the overlay names an
    agent for each category, and what is wrong with it says how to write it."""
    module = _load(repo)
    world.write_overlay(repo, {CATEGORY: [CHOSEN], "product.painter": [CHOSEN]})
    adapter = world.adapter(repo)
    front = f"tools: [Read, '{TWO_IN_ONE}']\n"
    text = _definition(GUIDE, front)
    assert module.agent_categories(adapter, text) == ()
    world.write_guide(repo, f"[Read, '{TWO_IN_ONE}']")
    assert not module.names_agent_category(repo.root, adapter, GUIDE)
    assert _check(repo, front=front) == {}
    assert module.deploy_refusal(repo.root, adapter, GUIDE, text) is None
    [said] = module.misread_categories(adapter, text)
    assert f"`{TWO_IN_ONE}`" in said and "`Agent(<capability.category>)`" in said
    world.measured(repo, several=False)
    refusal = module.deploy_refusal(repo.root, adapter, GUIDE, text)
    assert refusal is not None and refusal.cause == "tool-access"
    assert f"`{TWO_IN_ONE}`" in refusal.why
    apart = _definition(GUIDE, f"tools: [Agent(<{CATEGORY}>), Agent(<product.painter>)]\n")
    assert module.agent_categories(adapter, apart) == (CATEGORY, "product.painter")
    assert module.misread_categories(adapter, apart) == ()


def test_two_categories_in_one_withheld_entry_are_told_to_go(repo: AdopterRepo) -> None:
    module, adapter = _load(repo), world.adapter(repo)
    text = _definition(GUIDE, f"withheld: ['{TWO_IN_ONE}']\n")
    refusal = module.deploy_refusal(repo.root, adapter, GUIDE, text)
    assert refusal is not None and refusal.cause == "tool-access"
    [said] = module.misread_categories(adapter, text)
    assert "take it out" in said


def test_only_what_hides_the_tool_access_leaves_it_untold(repo: AdopterRepo) -> None:
    """An overlay that does not read is met past the tool access, and a tree whose modules
    are not in step before it."""
    text = _definition(GUIDE, "owns: [<docs>]\n")
    module, adapter = _load(repo), world.adapter(repo)
    world.write_overlay_text(repo, "docs: [\n")
    with pytest.raises(module.CannotTell) as past:
        module.deploy_refusal(repo.root, adapter, GUIDE, text)
    assert not isinstance(past.value, module.AccessUntold)
    values = repo.pkit / "agents" / "overlay_values.py"
    older = values.read_text(encoding="utf-8").replace("def access_placeholders(", "def _older(")
    values.write_text(older, encoding="utf-8")
    module = _load(repo)
    with pytest.raises(module.AccessUntold, match="has no access_placeholders"):
        module.deploy_refusal(repo.root, adapter, GUIDE, text)


@pytest.mark.parametrize("how", ["overlay", "declaration", "no declaration", "module"])
def test_what_cannot_be_read_is_no_refusal(repo: AdopterRepo, how: str) -> None:
    text = _definition(GUIDE, "owns: [<docs>]\n")
    if how == "overlay":
        world.write_overlay_text(repo, "docs: [\n")
    elif how == "declaration":
        (world.adapter(repo) / "tool-access.json").write_text("{", encoding="utf-8")
    elif how == "no declaration":
        (world.adapter(repo) / "tool-access.json").unlink()
    else:
        (repo.pkit / "agents" / "overlay_values.py").unlink()
    module = _load(repo)
    with pytest.raises(module.CannotTell):
        module.deploy_refusal(repo.root, world.adapter(repo), GUIDE, text)


# --- what a copy's mark records ---------------------------------------------------------------


def test_the_mark_records_the_name_written_or_the_part_that_failed(repo: AdopterRepo) -> None:
    module = _load(repo)
    line = module.payload(_check(repo).values())
    assert line == '{"product.sketcher":{"agent":"quick-sketcher","part":null}}'
    assert not module.out_of_date(line, _check(repo).values())
    world.project(repo, remove=(CHOSEN,))
    now = _check(repo).values()
    assert module.out_of_date(line, now)
    assert module.recorded_outcomes(module.payload(now)) == {
        CATEGORY: {"agent": None, "part": "no-candidate"}
    }


def test_a_copy_with_no_line_is_out_of_date_only_where_a_category_is_named(
    repo: AdopterRepo,
) -> None:
    module = _load(repo)
    assert module.out_of_date(None, _check(repo).values())
    plain = _check(repo, front="tools: [Read]\n").values()
    assert module.payload(plain) == "{}"
    assert not module.out_of_date(None, plain)
    assert not module.out_of_date("{}", plain)
    assert module.out_of_date("not json", plain)
    world.version_1(repo)
    assert not module.out_of_date(None, _check(repo).values())


# --- the question before a deploy or a run ------------------------------------------------------


def test_whether_a_definition_names_an_agent_category(repo: AdopterRepo) -> None:
    ask: Callable[..., bool] = agent_categories.load(
        repo.root, ("names_agent_category",)
    ).names_agent_category
    adapter = world.adapter(repo)
    assert ask(repo.root, adapter)
    assert ask(repo.root, adapter, GUIDE)
    assert not ask(repo.root, adapter, CHOSEN)
    assert not ask(repo.root, adapter, "nobody")
    # One that cannot be read names none, and takes nothing from the others.
    world.write_agent(repo, "quick", CHOSEN, f"tools: [Agent(<{CATEGORY}>)]\ntools: []\n")
    assert not ask(repo.root, adapter, CHOSEN)
    assert ask(repo.root, adapter)
    world.write_guide(repo, "[Read]")
    assert not ask(repo.root, adapter)


@pytest.mark.parametrize("declared", ["version 1", "no tool", "none"])
def test_no_definition_is_read_where_the_adapter_names_no_starting_tool(
    repo: AdopterRepo, declared: str
) -> None:
    if declared == "version 1":
        world.version_1(repo)
    elif declared == "no tool":
        world.measured(repo, tools=())
    else:
        (world.adapter(repo) / "tool-access.json").unlink()
    (repo.pkit / "agents" / "definition_source.py").unlink()  # the picker, were it asked
    module = agent_categories.load(repo.root, ("names_agent_category",))
    assert not module.names_agent_category(repo.root, world.adapter(repo))


# --- the direction between the neutral modules ---------------------------------------------------


def test_it_loads_nothing_at_module_level() -> None:
    """Loaded, it has loaded no module beside it and no YAML library, and it imports
    nothing but the standard library."""
    script = (
        "import importlib.util, sys\n"
        "real = importlib.util.spec_from_file_location\n"
        "spec = real('m', sys.argv[1])\n"
        "module = importlib.util.module_from_spec(spec)\n"
        "loaded = []\n"
        "importlib.util.spec_from_file_location = lambda *a: loaded.append(a) or real(*a)\n"
        "spec.loader.exec_module(module)\n"
        "others = ('ruamel', 'pkit_', 'project_kit')\n"
        "print(loaded, [name for name in sys.modules if name.startswith(others)])\n"
    )
    done = subprocess.run(
        [sys.executable, "-I", "-B", "-c", script, str(MODULE)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert done.stdout.strip() == "[] []"
    level = ast.parse(MODULE.read_text(encoding="utf-8")).body
    imported = {a.name.split(".")[0] for n in level if isinstance(n, ast.Import) for a in n.names}
    imported |= {(n.module or "").split(".")[0] for n in level if isinstance(n, ast.ImportFrom)}
    assert imported <= set(sys.stdlib_module_names) | {"__future__"}


def test_no_neutral_module_loads_it() -> None:
    """So no module comes to load itself: the modules it loads name it at most in prose."""
    neutral = [
        path
        for area in ("agents", "lifecycle", "permissions")
        for path in (REPO / ".pkit" / area).glob("*.py")
        if path != MODULE
    ]
    assert len(neutral) > 4
    for path in neutral:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        prose = {
            id(node.value)
            for node in ast.walk(tree)
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
        }
        named = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant)
            and id(node) not in prose
            and "agent_categories" in str(node.value)
        ]
        assert named == [], path.name
