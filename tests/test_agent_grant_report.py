"""What validation and the status say of the agents each grant reaches (COR-079 points 5, 6,
8 and 9; ADR-124 points 4, 6 and 8), one test for each line.

The staged project is the record's: `product`'s guide names the category of sketchers in
its grant, the overlay chose `quick-sketcher`, which `quick` offers, and the adapter is
measured to hold the guide to the agents it names. `pkit agents` and `pkit status` show one
text, so a test asks the one and one test holds the two equal.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from project_kit import agent_categories, agents, install, refs
from project_kit.agent_candidates import candidates_document
from project_kit.cli import main
from project_kit.manifest import read_backbone_manifest, write_backbone_manifest
from tests import agent_point_world as world
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.agent_point_world import CATEGORY, FILLER, PROMISE, ROLE, entry

GUIDE = "product-guide"
DEFAULT = "product-sketcher"
CHOSEN = "quick-sketcher"
OVERLAY = ".pkit/agents/project/overlay.yaml"
GUIDE_FILE = f".pkit/capabilities/product/agents/{GUIDE}.md"
COPY = f".claude/agents/{GUIDE}.md"
MARK = "# managed-by: project-kit (deploy-agents.sh)"


@pytest.fixture
def repo(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    repo = make_adopter_repo()
    world.definer(repo)
    world.quick(repo)
    world.write_guide(repo, f"[Read, Agent(<{CATEGORY}>)]")
    _chooses(repo, f"[{CHOSEN}]")
    world.measured(repo)
    world.support_answers(repo)
    return repo


def _chooses(repo: AdopterRepo, value: str) -> None:
    world.write_overlay_text(repo, f"{install.AGENTS_OVERLAY_SEED}{CATEGORY}: {value}\n")


def _uninstalled(repo: AdopterRepo, name: str) -> None:
    manifest = read_backbone_manifest(repo.root)
    assert manifest is not None
    manifest.components[:] = [c for c in manifest.components if c.name != name]
    write_backbone_manifest(repo.root, manifest)


def _copies(repo: AdopterRepo, recorded: object | None, name: str = GUIDE) -> None:
    """A deployed copy of *name* whose mark records *recorded* of its agent categories, or
    no such line where None. A text stands as it is written."""
    lines = ["---", MARK, "# pkit-definition: capability:product", "# pkit-digest: sha256:0"]
    lines += ["# pkit-tool-access: none", "# pkit-overlay: {}"]
    if recorded is not None:
        text = recorded if isinstance(recorded, str) else json.dumps(recorded)
        lines.append(f"{agents.MARK_AGENT_CATEGORIES}{text}")
    lines += [f"name: {name}", "---", "body", ""]
    copy = repo.root / ".claude" / "agents" / f"{name}.md"
    copy.parent.mkdir(parents=True, exist_ok=True)
    copy.write_text("\n".join(lines), encoding="utf-8")


def _says(*arguments: str) -> str:
    result = CliRunner().invoke(main, ["--color", "never", *arguments])
    assert result.exit_code == 0, result.output
    return result.output


def _found(repo: AdopterRepo) -> list[tuple[str, str, str]]:
    """Validation's findings on the agents a grant may start, as (kind, location, words)."""
    kinds = (refs.AGENT_CATEGORY, refs.AGENT_REACH)
    return [
        (issue.kind, issue.location, issue.diagnosis)
        for issue in refs.validate_corpus(repo.root)
        if issue.kind in kinds
    ]


def _one(repo: AdopterRepo) -> tuple[str, str, str]:
    [found] = _found(repo)
    return found


# --- the example: the chosen agent's capability goes ----------


def test_a_choice_that_holds_is_no_finding(repo: AdopterRepo) -> None:
    assert _found(repo) == []
    said = _says("agents")
    assert f"the overlay names {CHOSEN}, and the grant reaches it" in said


def test_an_agent_nobody_offers_any_longer_is_an_error_naming_the_command(
    repo: AdopterRepo,
) -> None:
    _uninstalled(repo, "quick")
    kind, location, words = _one(repo)
    assert (kind, location) == (refs.AGENT_CATEGORY, OVERLAY)
    assert f"the grant of {GUIDE} reaches no agent: {CHOSEN} is no candidate" in words
    said = _says("status")
    assert f"the overlay names {CHOSEN}, and the grant reaches none" in said
    for text in (words, said):
        assert f"`pkit agents appoint {CATEGORY} <agent>`, where the agent may be {DEFAULT}" in text


def test_both_reports_show_one_text(repo: AdopterRepo) -> None:
    _uninstalled(repo, "quick")
    _copies(repo, {CATEGORY: {"agent": CHOSEN, "part": None}})
    shown = {line.strip() for line in _says("agents").splitlines()}
    status = [line for line in _says("status").splitlines() if CATEGORY in line or CHOSEN in line]
    assert status and all(line.strip() in shown for line in status if "Agents a" not in line)


def _document() -> dict[str, Any]:
    document: dict[str, Any] = json.loads(_says("status", "--json"))
    return document


def test_the_status_document_tells_what_each_grant_reaches(repo: AdopterRepo) -> None:
    document = _document()
    assert document["agent_grants"] == [
        {
            "agent": GUIDE,
            "category": CATEGORY,
            "adapter": "claude-code",
            "chosen": [CHOSEN],
            "reaches": CHOSEN,
            "reason": None,
        }
    ]
    support = {rest["requirement"]: rest["answer"] for rest in document["agent_start_support"]}
    assert support == {
        "session-agent-start-narrowed": "supported on version 2.1.358, for several agents named",
        "helper-start-narrowed": "not-achievable on version 2.1.358",
        "started-agent-is-deployed": "unanswered",
    }


def test_the_status_document_finds_a_choice_nobody_offers_with_the_commands_that_mend_it(
    repo: AdopterRepo,
) -> None:
    _uninstalled(repo, "quick")
    _copies(repo, {CATEGORY: {"agent": CHOSEN, "part": None}})
    document = _document()
    (grant,) = document["agent_grants"]
    assert grant["reaches"] is None and f"{CHOSEN} is no candidate" in grant["reason"]
    found = {f["sentence"].split(",")[0]: f for f in document["findings"]}
    assert found[f"In {OVERLAY}"]["commands"] == [f"pkit agents appoint {CATEGORY} {DEFAULT}"]
    assert found[f"In {COPY}"]["commands"] == ["pkit sync"]


def test_a_choice_left_open_is_mended_by_the_command_that_fills_it(repo: AdopterRepo) -> None:
    world.write_overlay_text(repo, install.AGENTS_OVERLAY_SEED)
    found = {f["sentence"].split(",")[0]: f for f in _document()["findings"]}
    assert found[f"In {OVERLAY}"]["commands"] == ["pkit agents reconcile --write"]


def test_an_overlay_that_does_not_read_leaves_the_grants_untold(repo: AdopterRepo) -> None:
    world.write_overlay_text(repo, "broken: [\n")
    document = _document()
    assert document["agent_grants"] is None and document["agent_start_support"] is None
    assert any(told["part"] == "agent-definitions" for told in document["could_not_tell"])


# --- the overlay's choice ----------


@pytest.mark.parametrize("value", [f"[{DEFAULT}, {CHOSEN}]", "['*']", "['../quick']"])
def test_a_value_that_is_not_one_agents_name_is_an_error(repo: AdopterRepo, value: str) -> None:
    _chooses(repo, value)
    kind, location, words = _one(repo)
    assert (kind, location) == (refs.AGENT_CATEGORY, OVERLAY)
    assert "is not one agent's name" in words and "`pkit agents appoint" in words


def test_an_empty_list_is_no_finding(repo: AdopterRepo) -> None:
    _chooses(repo, "[]")
    assert _found(repo) == []
    assert "the overlay names no agent, so the grant reaches none" in _says("agents")


def test_no_choice_names_the_fill_command_where_it_would_write(repo: AdopterRepo) -> None:
    world.write_overlay_text(repo, install.AGENTS_OVERLAY_SEED)
    kind, location, words = _one(repo)
    assert (kind, location) == (refs.AGENT_REACH, OVERLAY)
    assert f"`pkit agents reconcile --write` names {DEFAULT}, on your yes" in words


def test_no_choice_names_the_appoint_command_where_no_command_would_write(
    repo: AdopterRepo,
) -> None:
    world.write_overlay_text(repo, install.AGENTS_OVERLAY_SEED)
    world.project(repo, remove=(DEFAULT,))
    kind, _location, words = _one(repo)
    assert kind == refs.AGENT_REACH
    assert f"`pkit agents appoint {CATEGORY} <agent>`" in words and "suppresses it" in words


def test_an_override_with_no_value_is_named_by_its_key(repo: AdopterRepo) -> None:
    _chooses(repo, f"[{CHOSEN}]\noverrides:\n  {GUIDE}:\n    {CATEGORY}:")
    _kind, _location, words = _one(repo)
    assert f"`overrides.{GUIDE}.{CATEGORY}` in the overlay is a key with no value" in words


def _inert(repo: AdopterRepo) -> str:
    world.quick(repo, version=3)
    return "its filler is inert"


def _suppressed(repo: AdopterRepo) -> str:
    world.project(repo, remove=(CHOSEN,))
    return "the project's file suppresses it"


def _file_unread(repo: AdopterRepo) -> str:
    repo.write({FILLER: "schema_version: [\n"})
    return f"Correct {FILLER}"


def _two_give(repo: AdopterRepo) -> str:
    world.offer(repo, "slow", entry(CHOSEN, "capability:slow"), ships=(CHOSEN,))
    return f"Give {CHOSEN} in {FILLER} yourself"


def _another_wins(repo: AdopterRepo) -> str:
    world.ships(repo.pkit / "agents" / "project", CHOSEN)
    return "is the project's definition"


def _refused(repo: AdopterRepo) -> str:
    world.write_agent(repo, "quick", CHOSEN, "tools: [Read]\nowns: [<undefined>]\n")
    return "Mend its definition or the overlay"


def _not_narrowed(repo: AdopterRepo) -> str:
    world.measured(repo, one=False, several=False)
    world.support_answers(repo, grade="not-achievable", agents_named=None)
    return "reaches no agent on claude-code"


def _one_name_only(repo: AdopterRepo) -> str:
    world.write_agent(repo, "product", "product-researcher", "tools: [Read]\n")
    world.write_guide(repo, f"[Agent(product-researcher), Agent(<{CATEGORY}>)]")
    world.measured(repo, several=False)
    world.support_answers(repo, agents_named="one")
    return "to one agent only"


@pytest.mark.parametrize(
    "how",
    [
        _inert,
        _suppressed,
        _file_unread,
        _two_give,
        _another_wins,
        _refused,
        _not_narrowed,
        _one_name_only,
    ],
)
def test_a_choice_that_dropped_out_is_a_warning_with_why_and_the_mend(
    repo: AdopterRepo, how: Any
) -> None:
    says = how(repo)
    kind, location, words = _one(repo)
    assert (kind, location) == (refs.AGENT_REACH, OVERLAY)
    assert says in words
    assert "and the grant reaches none" in _says("agents")


def test_a_filler_whose_names_cannot_be_read_makes_no_error(repo: AdopterRepo) -> None:
    """It may give the chosen agent, so nobody can say that no filler does."""
    world.offer(repo, "quick", {"place": "capability:quick"}, version=3, ships=(CHOSEN,))
    assert _one(repo)[0] == refs.AGENT_REACH


# --- a definition that names a category ----------


@pytest.mark.parametrize("chosen", [f"[{CHOSEN}]", "[]"])
def test_a_definition_that_may_not_name_the_category_is_an_error_whatever_is_chosen(
    repo: AdopterRepo, chosen: str
) -> None:
    _chooses(repo, chosen)
    world.write_agent(repo, "quick", "quick-guide", f"tools: [Agent(<{CATEGORY}>)]\n")
    kind, location, words = _one(repo)
    assert kind == refs.AGENT_CATEGORY and location.endswith("quick-guide.md")
    assert "only an agent of capability product, or one of the project's own" in words


def test_a_placeholder_that_is_no_agent_category_is_an_error(repo: AdopterRepo) -> None:
    world.write_guide(repo, "[Agent(<product.painter>)]")
    kind, location, words = _one(repo)
    assert (kind, location) == (refs.AGENT_CATEGORY, GUIDE_FILE)
    assert "<product.painter>, which is no agent category" in words


def test_a_category_that_follows_no_point_is_a_warning(repo: AdopterRepo) -> None:
    world.definer(repo, name="other", extensions=None)
    world.write_providers(repo, "other")
    kind, location, words = _one(repo)
    assert (kind, location) == (refs.AGENT_REACH, OVERLAY)
    assert f"is the active provider of role '{ROLE}'" in words


@pytest.mark.parametrize(
    "access",
    [
        f"tools: [Read(<{CATEGORY}>)]",
        f"withheld: [Read(<{CATEGORY}>)]",
        f"tools: ['Bash(<{CATEGORY}>, git)']",
    ],
)
def test_a_placeholder_in_a_tool_that_starts_no_agent_is_a_warning(
    repo: AdopterRepo, access: str
) -> None:
    world.write_agent(repo, "product", GUIDE, f"{access}\n")
    found = [each for each in _found(repo) if each[1] == GUIDE_FILE]
    assert [kind for kind, _location, _words in found] == [refs.AGENT_REACH]
    assert "does not declare as one that starts an agent" in found[0][2]


def test_a_withheld_list_that_names_the_category_is_an_error(repo: AdopterRepo) -> None:
    world.write_agent(repo, "product", GUIDE, f"withheld: [Agent(<{CATEGORY}>)]\n")
    said = [i.diagnosis for i in refs.validate_corpus(repo.root) if i.location == GUIDE_FILE]
    assert any("a withheld list never names one" in each for each in said)


# --- a narrowing nobody measured ----------


@pytest.mark.parametrize("answered", [False, True])
def test_a_grant_of_named_agents_on_an_undeclared_tool_is_a_warning(
    repo: AdopterRepo, answered: bool
) -> None:
    world.write_guide(repo, f"[Bash(git status), Agent({DEFAULT})]")
    if not answered:
        (world.adapter(repo) / "harness-support.yaml").unlink()
    world.version_1(repo)
    kind, location, words = _one(repo)
    assert (kind, location) == (refs.AGENT_REACH, GUIDE_FILE)
    first = "supported on version 2.1.358, for several agents named" if answered else "unanswered"
    assert f"`session-agent-start-narrowed` ({first})" in words
    assert "the claude-code adapter" in words and "`helper-start-narrowed`" in words
    assert f"`Agent({DEFAULT})`" in _says("status")


def test_the_two_guides_that_ship_are_warned_of_until_the_adapter_declares_the_tool() -> None:
    """This repository's own two, by the shipped declaration, whichever version it is at."""
    root = Path(__file__).resolve().parents[1]
    declared = json.loads(
        (root / ".pkit" / "adapters" / "claude-code" / "tool-access.json").read_text("utf-8")
    ).get("agent_starting_tools")
    from project_kit import agent_grants

    found = {start.agent for start in agent_grants.read(root).named_starts}
    assert found == (set() if declared else {"lean-coach", GUIDE})


# --- the adapter's two declarations ----------


def _contradictions(repo: AdopterRepo) -> list[str]:
    return [
        issue.diagnosis
        for issue in refs.validate_corpus(repo.root)
        if issue.kind == refs.TOOL_ACCESS and issue.location.endswith("/agent_starting_tools")
    ]


@pytest.mark.parametrize(
    ("measured", "answered", "says"),
    [
        ({}, {}, None),
        ({}, {"versions": "unbounded"}, None),
        ({"several": False}, {"agents_named": "one"}, None),
        ({"several": False}, {"agents_named": None}, None),
        ({"one": False, "several": False}, {"grade": "not-achievable", "agents_named": None}, None),
        ({}, {"versions": ()}, "is narrowed to one agent, while"),
        ({}, {"grade": "not-achievable"}, "is narrowed to one agent, while"),
        ({}, {"agents_named": "one"}, "is narrowed to several agents, while"),
        ({}, {"agents_named": None}, "is narrowed to several agents, while"),
        ({"one": False, "several": False}, {"agents_named": "one"}, "is not narrowed to one agent"),
        ({"several": False}, {}, "is not narrowed to several agents"),
    ],
)
def test_the_two_declarations_say_the_same(
    repo: AdopterRepo, measured: dict[str, Any], answered: dict[str, Any], says: str | None
) -> None:
    world.measured(repo, **measured)
    world.support_answers(repo, **answered)
    found = _contradictions(repo)
    assert len(found) == (0 if says is None else 1)
    assert says is None or says in found[0]


def test_a_support_declaration_that_cannot_be_read_is_an_error(repo: AdopterRepo) -> None:
    (world.adapter(repo) / "harness-support.yaml").write_text("requirements: [\n", "utf-8")
    assert "cannot be read" in _contradictions(repo)[0]


# --- a copy out of date ----------


REACHED = {CATEGORY: {"agent": CHOSEN, "part": None}}


@pytest.mark.parametrize("recorded", [REACHED])
def test_a_copy_that_records_what_the_check_gives_is_current(
    repo: AdopterRepo, recorded: object
) -> None:
    _copies(repo, recorded)
    assert _found(repo) == []
    assert "OUT OF DATE" not in _says("agents")


@pytest.mark.parametrize(
    ("recorded", "says"),
    [
        (None, f"it records nothing of <{CATEGORY}>, and its grant now reaches {CHOSEN}"),
        ({}, f"it records nothing of <{CATEGORY}>, and its grant now reaches {CHOSEN}"),
        (
            {CATEGORY: {"agent": DEFAULT, "part": None}},
            f"it was deployed reaching {DEFAULT} through <{CATEGORY}>, and its grant now "
            f"reaches {CHOSEN}",
        ),
        ("not json", "its record of the agents its grant reaches does not read"),
    ],
)
def test_a_copy_that_records_otherwise_is_out_of_date(
    repo: AdopterRepo, recorded: object, says: str
) -> None:
    _copies(repo, recorded)
    kind, location, words = _one(repo)
    assert (kind, location) == (refs.AGENT_REACH, COPY)
    assert says in words and "`pkit sync` writes it again" in words
    assert f"⚠ {GUIDE}: {says}" in _says("agents")


def test_the_copy_is_out_of_date_at_once_when_a_stricter_promise_drops_the_chosen_agent(
    repo: AdopterRepo,
) -> None:
    """The point rises to version 2, and `quick` still offers its agent for version 1."""
    _copies(repo, REACHED)
    world.definer(repo, version=2)
    stale = [words for _kind, location, words in _found(repo) if location == COPY]
    assert len(stale) == 1 and "its grant now reaches no agent" in stale[0]
    said = _says("status")
    assert f"it was deployed reaching {CHOSEN} through <{CATEGORY}>" in said


def test_a_copy_whose_reason_alone_changed_is_out_of_date(repo: AdopterRepo) -> None:
    _copies(repo, {CATEGORY: {"agent": None, "part": "point-unread"}})
    _chooses(repo, "[a, b]")
    assert any("for another reason" in words for _k, location, words in _found(repo))


def test_the_marks_line_is_read_where_the_check_puts_it(repo: AdopterRepo) -> None:
    """The payload the tree's check writes, on a copy's seventh line, reads as current."""
    check = agent_categories.load(repo.root, ("check", "payload", "Definition"))
    text = (repo.root / GUIDE_FILE).read_text(encoding="utf-8")
    definition = check.Definition(GUIDE, "capability:product", text)
    documents = {CATEGORY: candidates_document(repo.root, CATEGORY)}
    answers = check.check(repo.root, world.adapter(repo), definition, documents)
    _copies(repo, check.payload(answers))
    copy = (repo.root / COPY).read_text(encoding="utf-8").splitlines()
    assert copy[agents.MARK_LINES - 1].startswith(agents.MARK_AGENT_CATEGORIES)
    assert _found(repo) == []


# --- what the status shows besides ----------


def test_the_status_shows_who_can_be_chosen_and_what_the_reach_rests_on(repo: AdopterRepo) -> None:
    said = _says("status")
    for shown in (
        f"{CATEGORY} holds the project's choice for {world.SKETCHER}, at version 1",
        f"{DEFAULT} (the default), given by product",
        f"{CHOSEN}, given by quick",
        "its definition: capability:quick",
        PROMISE,
        "`session-agent-start-narrowed` is supported on version 2.1.358, for several agents named",
        "`helper-start-narrowed` is not-achievable on version 2.1.358",
        "`started-agent-is-deployed` is unanswered",
    ):
        assert shown in said


def test_a_candidate_not_deployed_and_one_refused_are_told_apart(repo: AdopterRepo) -> None:
    _copies(repo, None, DEFAULT)
    said = _says("agents")
    assert f"⚠ {CHOSEN}: not deployed yet: `pkit sync` deploys it" in said
    assert f"⚠ {DEFAULT}:" not in said
    world.write_agent(repo, "product", DEFAULT, "tools: [read-file]\n")
    assert f"⚠ {DEFAULT}: the claude-code adapter's deploy refuses it: its tool access" in _says(
        "agents"
    )


@pytest.mark.parametrize("by_a_command", [True, False])
def test_a_first_choice_that_moved_is_told_only_of_a_line_still_as_written(
    repo: AdopterRepo, by_a_command: bool
) -> None:
    mark = f'  # pkit-written: ["{CHOSEN}"]' if by_a_command else ""
    _chooses(repo, f'["{CHOSEN}"]{mark}')
    said = _says("agents")
    assert (f"the point's default is now {DEFAULT}" in said) is by_a_command


def test_a_project_whose_grants_name_no_agent_is_told_nothing(repo: AdopterRepo) -> None:
    world.write_guide(repo, "[Read]")
    world.write_overlay_text(repo, install.AGENTS_OVERLAY_SEED)
    assert _found(repo) == []
    said = _says("agents")
    assert "A GRANT" not in said and "WHO CAN BE CHOSEN" not in said


# --- the overlay's other findings ----------


def test_the_category_is_no_unknown_override_and_no_undeclared_category(repo: AdopterRepo) -> None:
    _chooses(repo, f"[{CHOSEN}]\noverrides:\n  {GUIDE}:\n    {CATEGORY}: [{DEFAULT}]")
    kinds = {issue.kind for issue in refs.validate_corpus(repo.root)}
    assert not kinds & {refs.UNKNOWN_OVERRIDE, refs.UNDECLARED_CATEGORY}
    _uninstalled(repo, "product")
    kinds = {issue.kind for issue in refs.validate_corpus(repo.root)}
    assert refs.UNDECLARED_CATEGORY in kinds


def test_a_reader_behind_is_told_once(repo: AdopterRepo) -> None:
    module = repo.root / agent_categories.MODULE
    module.write_text("def deploy_refusal(): ...\n", encoding="utf-8")
    at_the_module = [
        issue
        for issue in refs.validate_corpus(repo.root)
        if issue.location == agent_categories.MODULE.as_posix()
    ]
    assert len(at_the_module) == 1
    assert "could not tell: which agents each grant reaches" in _says("status")


@pytest.mark.parametrize(
    "module", ["decisions", "agents_overlay", "agent_grants", "agent_appointments", "refs"]
)
def test_each_module_is_imported_on_its_own(module: str) -> None:
    """In a process of its own, since the wiring's modules and the overlay's read each
    other, and only the first import of one shows a circle."""
    ran = subprocess.run(
        [sys.executable, "-c", f"import project_kit.{module}"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert ran.returncode == 0, ran.stderr
