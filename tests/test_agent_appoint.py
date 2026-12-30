"""Who writes an agent category (COR-079 point 8, ADR-124 point 7): a capability's install
and `pkit agents reconcile`, only where the project has chosen nobody, and `pkit agents
appoint`, whatever it chose. Each writes only on a person's yes to that write.

The staged project is the record's: `product` defines the point of its sketcher with one of
its own as the default, `quick` offers another, and `product`'s guide names the category in
its grant. The adapter is measured to hold the guide to the agents it names, unless a test
says otherwise. The deploy is a stand-in that keeps the overlay as it found it, save in the
one test that runs the shipped deploy.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner, Result

from project_kit import agent_overlay_values, agent_policy, install, project_config, upgrade
from project_kit.cli import main
from project_kit.manifest import read_backbone_manifest, write_backbone_manifest
from tests import agent_point_world as world
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.agent_point_world import CATEGORY, FILLER, entry

# The real step, which `make_adopter_repo` stands in for.
_RUN_ADAPTER_PRIMITIVE = install._run_adapter_primitive

GUIDE = "product-guide"
DEFAULT = "product-sketcher"
OTHER = "quick-sketcher"
#: An overlay that gives every category core's agents name, so a report is on the choice alone.
OURS = install.AGENTS_OVERLAY_SEED
WRITTEN = f'{CATEGORY}: ["{DEFAULT}"]  # pkit-written: ["{DEFAULT}"]'


@pytest.fixture
def repo(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    repo = make_adopter_repo()
    world.definer(repo)
    world.quick(repo)
    world.write_guide(repo, f"[Read, Agent(<{CATEGORY}>)]")
    world.write_overlay_text(repo, OURS)
    world.measured(repo)
    world.support_answers(repo)
    deploy = world.adapter(repo) / install.AGENT_DEPLOY_PRIMITIVE
    deploy.write_text(
        f"#!{sys.executable}\nimport shutil\n"
        "shutil.copy('.pkit/agents/project/overlay.yaml', 'deployed-overlay.yaml')\n",
        encoding="utf-8",
    )
    deploy.chmod(0o755)
    return repo


def _pkit(*arguments: str) -> Result:
    return CliRunner().invoke(main, ["--color", "never", *arguments])


def _says(*arguments: str) -> str:
    result = _pkit(*arguments)
    assert result.exit_code == 0, result.output
    return result.output


def _overlay(repo: AdopterRepo) -> str:
    return (repo.root / agent_overlay_values.OVERLAY).read_text(encoding="utf-8")


def _chosen(repo: AdopterRepo) -> tuple[str, ...] | None:
    return agent_overlay_values.read(repo.root).top_level(CATEGORY).values


def _deployed(repo: AdopterRepo) -> bool:
    """Whether the deploy ran, and over the overlay as it stands."""
    kept = repo.root / "deployed-overlay.yaml"
    return kept.is_file() and kept.read_text(encoding="utf-8") == _overlay(repo)


def _at_a_terminal(monkeypatch: pytest.MonkeyPatch, answer: bool) -> list[str]:
    """A person at a terminal who answers every question with *answer*; the questions."""
    asked: list[str] = []

    def confirm(question: str, **_how: Any) -> bool:
        asked.append(question)
        return answer

    monkeypatch.setattr(upgrade, "at_a_terminal", lambda: True)
    monkeypatch.setattr(project_config, "stdin_is_tty", lambda: True)
    monkeypatch.setattr("click.confirm", confirm)
    return asked


# --- the fill command: a category with no agent chosen ----------


def test_the_dry_run_names_the_default_and_writes_nothing(repo: AdopterRepo) -> None:
    before = _overlay(repo)
    said = _says("agents", "reconcile")
    assert f"{CATEGORY} = {DEFAULT}" in said and GUIDE in said and "--agent-categories" in said
    assert _overlay(repo) == before


def test_write_alone_never_carries_the_consent(repo: AdopterRepo) -> None:
    said = _says("agents", "reconcile", "--write")
    assert f"`pkit agents appoint {CATEGORY} <agent>`" in said
    assert _chosen(repo) is None


def test_the_option_writes_the_default_with_its_mark(repo: AdopterRepo) -> None:
    said = _says("agents", "reconcile", "--write", "--agent-categories")
    assert f"wrote {CATEGORY} = {DEFAULT}" in said
    assert _overlay(repo).splitlines()[-1] == WRITTEN
    assert _overlay(repo).startswith(OURS)
    assert "overlay is complete" in _says("agents", "reconcile")


def test_a_key_with_no_value_is_filled_on_its_line(repo: AdopterRepo) -> None:
    world.write_overlay_text(repo, f"{CATEGORY}:\n{OURS}")
    _says("agents", "reconcile", "--write", "--agent-categories")
    assert _overlay(repo).splitlines()[1] == WRITTEN and _overlay(repo).endswith(OURS)


@pytest.mark.parametrize("agrees", [True, False])
def test_a_terminal_is_asked_once_naming_who_starts_whom(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch, agrees: bool
) -> None:
    asked = _at_a_terminal(monkeypatch, agrees)
    _says("agents", "reconcile", "--write")
    [question] = asked
    assert f"Let {GUIDE} start {DEFAULT}" in question and world.PROMISE in question
    assert _chosen(repo) == ((DEFAULT,) if agrees else None)


def test_the_option_goes_with_write(repo: AdopterRepo) -> None:
    assert _pkit("agents", "reconcile", "--agent-categories").exit_code == 2


@pytest.mark.parametrize("value", ["[]", f"[{OTHER}]"])
def test_no_writer_moves_a_choice(repo: AdopterRepo, value: str) -> None:
    held = f"{OURS}{CATEGORY}: {value}\n"
    world.write_overlay_text(repo, held)
    _says("agents", "reconcile", "--write", "--agent-categories")
    assert _overlay(repo) == held


def test_an_agents_own_override_is_the_projects_choice(repo: AdopterRepo) -> None:
    held = f"{OURS}overrides:\n  {GUIDE}:\n    {CATEGORY}: [{OTHER}]\n"
    world.write_overlay_text(repo, held)
    _says("agents", "reconcile", "--write", "--agent-categories")
    assert _overlay(repo) == held


def test_the_only_candidate_is_named_where_there_is_no_default(repo: AdopterRepo) -> None:
    world.definer(repo, description="No default.")
    _says("agents", "reconcile", "--write", "--agent-categories")
    assert _chosen(repo) == (OTHER,)


def _several(repo: AdopterRepo) -> None:
    world.definer(repo, description="No default.")
    world.offer(repo, "slow", entry("slow-sketcher", "capability:slow"), ships=("slow-sketcher",))


def _inert(repo: AdopterRepo) -> None:
    _several(repo)
    world.offer(repo, "slow", entry("slow-sketcher", "capability:slow", 3), version=3, ships=())


def _unread_file(repo: AdopterRepo) -> None:
    repo.write({FILLER: "schema_version: [\n"})


def _suppressed(repo: AdopterRepo) -> None:
    world.project(repo, remove=(DEFAULT,))


def _unresolved(repo: AdopterRepo) -> None:
    for name in ("slow", "slower"):
        world.offer(
            repo, name, entry("same-sketcher", f"capability:{name}"), ships=("same-sketcher",)
        )


def _refused(repo: AdopterRepo) -> None:
    world.write_agent(repo, "product", DEFAULT, "tools: [read-file]\n")


@pytest.mark.parametrize(
    ("how", "says"),
    [
        (_several, "several candidates and no default: quick-sketcher, slow-sketcher"),
        (_inert, "what slow would offer is unknown"),
        (_unread_file, "the project's file for the point cannot be read"),
        (_suppressed, f"{DEFAULT} is no candidate: the project's file suppresses it"),
        (_unresolved, "the point does not resolve"),
        (_refused, f"the claude-code adapter's deploy refuses {DEFAULT}"),
    ],
)
def test_a_writer_names_nobody_where_the_choice_is_not_plain(
    repo: AdopterRepo, how: Any, says: str
) -> None:
    how(repo)
    said = _says("agents", "reconcile", "--write", "--agent-categories")
    assert says in said and f"`pkit agents appoint {CATEGORY} <agent>`" in said
    assert _chosen(repo) is None


def test_an_inert_filler_does_not_hold_back_the_default(repo: AdopterRepo) -> None:
    world.quick(repo, version=3)
    _says("agents", "reconcile", "--write", "--agent-categories")
    assert _chosen(repo) == (DEFAULT,)


def test_a_missing_overlay_is_created_and_names_nobody(repo: AdopterRepo) -> None:
    (repo.root / agent_overlay_values.OVERLAY).unlink()
    said = _says("agents", "reconcile", "--write", "--agent-categories")
    assert "created" in said and _chosen(repo) is None


# --- a capability's install ----------


def _unregister(repo: AdopterRepo, name: str) -> None:
    """The capability *name* authored in the project and not yet registered."""
    manifest = read_backbone_manifest(repo.root)
    assert manifest is not None
    manifest.components[:] = [c for c in manifest.components if c.name != name]
    write_backbone_manifest(repo.root, manifest)
    readme = repo.pkit / "capabilities" / name / "README.md"
    readme.write_text(f"# {name}\n", encoding="utf-8")


def _only_the_agents_deploy(script: Path, ctx: install.InstallContext, *args: str) -> None:
    if script.name == install.AGENT_DEPLOY_PRIMITIVE:
        _RUN_ADAPTER_PRIMITIVE(script, ctx, *args)


@pytest.fixture
def before_install(repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch) -> AdopterRepo:
    _unregister(repo, "product")
    monkeypatch.setattr(install, "_run_adapter_primitive", _only_the_agents_deploy)
    return repo


@pytest.mark.parametrize("consented", [True, False])
def test_an_install_names_the_default_only_on_the_word_given_for_it(
    before_install: AdopterRepo, consented: bool
) -> None:
    option = ["--agent-categories"] if consented else []
    said = _says("capabilities", "register", "product", *option)
    assert _chosen(before_install) == ((DEFAULT,) if consented else None)
    if consented:
        assert _overlay(before_install).splitlines()[-1] == WRITTEN
        assert _deployed(before_install)
    else:
        assert f"`pkit agents appoint {CATEGORY} <agent>`" in said


def test_an_install_asks_at_a_terminal(
    before_install: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked = _at_a_terminal(monkeypatch, True)
    _says("capabilities", "register", "product")
    assert [f"start {DEFAULT}" in question for question in asked] == [True]
    assert _chosen(before_install) == (DEFAULT,)


def test_an_installs_dry_run_says_whom_it_would_name(before_install: AdopterRepo) -> None:
    before = _overlay(before_install)
    said = _says("capabilities", "register", "product", "--dry-run")
    assert f"{CATEGORY}: the install names {DEFAULT}, on your yes" in said
    assert _overlay(before_install) == before


def test_an_install_leaves_the_projects_choice(before_install: AdopterRepo) -> None:
    world.choose(before_install, OTHER)
    held = _overlay(before_install)
    _says("capabilities", "register", "product", "--agent-categories")
    assert _overlay(before_install) == held


def test_a_supplier_of_a_candidate_names_nobody(repo: AdopterRepo) -> None:
    """Installing another candidate changes nothing a grant reaches (COR-079 point 1)."""
    _unregister(repo, "quick")
    _says("capabilities", "register", "quick", "--agent-categories")
    assert _chosen(repo) is None


# --- `pkit agents appoint` ----------


def test_a_choice_shows_what_it_changes_writes_it_and_deploys(repo: AdopterRepo) -> None:
    _says("agents", "reconcile", "--write", "--agent-categories")
    said = _says("agents", "appoint", CATEGORY, OTHER, "--yes")
    now, after = (line for line in said.splitlines() if line.split()[:1] in (["now"], ["after"]))
    assert now.split()[1] == DEFAULT and after.split()[1] == OTHER
    for shown in (GUIDE, "by quick", "capability:quick", world.PROMISE, "restart it"):
        assert shown in said
    assert _overlay(repo) == f'{OURS}\n{CATEGORY}: ["{OTHER}"]\n'
    assert _deployed(repo)


def test_the_shipped_deploy_runs_after_the_choice(make_adopter_repo: MakeAdopterRepo) -> None:
    """Under the shipped adapter as it stands, whose deploy writes no agent for a category:
    the command says so and writes the choice all the same."""
    repo = make_adopter_repo()
    world.definer(repo)
    world.write_guide(repo, "[Read]")
    world.version_1(repo)
    _says("agents", "appoint", CATEGORY, DEFAULT, "--yes")
    assert _chosen(repo) == (DEFAULT,)
    assert (repo.root / ".claude" / "agents" / f"{GUIDE}.md").is_file()


def test_off_a_terminal_nothing_is_written_without_the_option(repo: AdopterRepo) -> None:
    before = _overlay(repo)
    result = _pkit("agents", "appoint", CATEGORY, OTHER)
    assert result.exit_code == 1 and "--yes" in result.output
    assert f"after   {OTHER}" in result.output
    assert _overlay(repo) == before and not _deployed(repo)


@pytest.mark.parametrize("agrees", [True, False])
def test_a_terminal_decides(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch, agrees: bool
) -> None:
    asked = _at_a_terminal(monkeypatch, agrees)
    result = _pkit("agents", "appoint", CATEGORY, OTHER)
    assert len(asked) == 1 and result.exit_code == (0 if agrees else 1)
    assert _chosen(repo) == ((OTHER,) if agrees else None)
    assert _deployed(repo) is agrees


def test_none_turns_the_reach_off(repo: AdopterRepo) -> None:
    world.choose(repo, OTHER)
    _says("agents", "appoint", CATEGORY, "--none", "--yes")
    assert _chosen(repo) == () and _deployed(repo)


def test_the_choice_that_stands_is_not_asked_again(repo: AdopterRepo) -> None:
    world.choose(repo, OTHER)
    before = _overlay(repo)
    said = _says("agents", "appoint", CATEGORY, OTHER)
    assert "nothing to write" in said
    assert _overlay(repo) == before and _deployed(repo)


def test_choosing_what_a_command_wrote_makes_it_the_projects(repo: AdopterRepo) -> None:
    _says("agents", "reconcile", "--write", "--agent-categories")
    _says("agents", "appoint", CATEGORY, DEFAULT, "--yes")
    assert _overlay(repo).splitlines()[-1] == f'{CATEGORY}: ["{DEFAULT}"]'


@pytest.mark.parametrize(
    "held",
    [
        f"{CATEGORY}:\n  # Ours since May.\n  - {DEFAULT}\n",
        f"{CATEGORY}: {DEFAULT}\n",
        f"{CATEGORY}: [{DEFAULT}, {OTHER}]\n",
        f"{CATEGORY}:\n",
        "",
    ],
)
def test_a_value_in_any_form_is_replaced_and_the_rest_kept(repo: AdopterRepo, held: str) -> None:
    rest = f"overrides:\n  critic:\n    {agent_policy.POLICY_KEYS[0]}: sonnet  # Cheaper.\n"
    world.write_overlay_text(repo, f"# Ours.\n{held}{rest}")
    _says("agents", "appoint", CATEGORY, OTHER, "--yes")
    assert _chosen(repo) == (OTHER,)
    assert _overlay(repo).startswith("# Ours.\n") and rest in _overlay(repo)


def test_an_agents_own_choice_is_named_and_left(repo: AdopterRepo) -> None:
    held = f"overrides:\n  {GUIDE}:\n    {CATEGORY}: [{DEFAULT}]\n"
    world.write_overlay_text(repo, held)
    said = _says("agents", "appoint", CATEGORY, OTHER, "--yes")
    assert f"{GUIDE} keeps `overrides.{GUIDE}.{CATEGORY}`" in said
    assert held in _overlay(repo) and _chosen(repo) == (OTHER,)


def _nobody_gives(repo: AdopterRepo) -> str:
    return "our-sketcher"


def _another_version(repo: AdopterRepo) -> str:
    world.quick(repo, version=3)
    return OTHER


def _dropped(repo: AdopterRepo) -> str:
    world.project(repo, remove=(OTHER,))
    return OTHER


def _two_give(repo: AdopterRepo) -> str:
    world.offer(repo, "slow", entry(OTHER, "capability:slow"), ships=(OTHER,))
    return OTHER


def _another_wins(repo: AdopterRepo) -> str:
    world.ships(repo.pkit / "agents" / "project", OTHER)
    return OTHER


def _file_unread(repo: AdopterRepo) -> str:
    _unread_file(repo)
    return OTHER


def _no_name(repo: AdopterRepo) -> str:
    return "quick-sketcher, product-sketcher"


@pytest.mark.parametrize(
    ("how", "part"),
    [
        (_nobody_gives, "no-candidate"),
        (_another_version, "no-candidate"),
        (_dropped, "no-candidate"),
        (_two_give, "several-givers"),
        (_another_wins, "another-definition"),
        (_file_unread, "project-file-unread"),
        (_no_name, "not-one-name"),
    ],
)
def test_a_name_that_is_no_candidate_is_refused_naming_the_part(
    repo: AdopterRepo, how: Any, part: str
) -> None:
    agent = how(repo)
    before = _overlay(repo)
    result = _pkit("agents", "appoint", CATEGORY, agent, "--yes")
    assert result.exit_code == 1 and f"({part})" in result.output
    assert _overlay(repo) == before and not _deployed(repo)


def test_a_category_nobody_declares_is_refused(repo: AdopterRepo) -> None:
    for choice in (OTHER, "--none"):
        result = _pkit("agents", "appoint", "product.painter", choice, "--yes")
        assert result.exit_code == 1 and "no installed capability declares" in result.output
    assert _chosen(repo) is None


def _unmeasured(repo: AdopterRepo) -> None:
    world.version_1(repo)


def _not_narrowed(repo: AdopterRepo) -> None:
    world.measured(repo, one=False, several=False)


def _definition_refused(repo: AdopterRepo) -> None:
    world.write_agent(repo, "quick", OTHER, "tools: [read-file]\n")


@pytest.mark.parametrize(
    ("how", "says"),
    [
        (_unmeasured, "does not declare the entry's tool as one that starts an agent"),
        (_not_narrowed, "was measured not to narrow `Agent`"),
        (_definition_refused, f"the deploy refuses {OTHER}"),
    ],
)
def test_a_choice_the_deploy_cannot_write_yet_stands_and_says_why(
    repo: AdopterRepo, how: Any, says: str
) -> None:
    how(repo)
    said = _says("agents", "appoint", CATEGORY, OTHER, "--yes")
    assert "writes no agent into product-guide's grant yet" in said and says in said
    assert _chosen(repo) == (OTHER,)


def test_a_failed_deploy_says_that_the_choice_stands(repo: AdopterRepo) -> None:
    (world.adapter(repo) / install.AGENT_DEPLOY_PRIMITIVE).unlink()
    result = _pkit("agents", "appoint", CATEGORY, OTHER, "--yes")
    assert result.exit_code == 1 and "the choice stands" in result.output
    assert "pkit sync" in result.output and _chosen(repo) == (OTHER,)


def test_an_overlay_changed_while_the_question_was_open_is_not_written_over(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    def confirm(_question: str, **_how: Any) -> bool:
        world.write_overlay_text(repo, "house-style: [docs/ours.md]\n")
        return True

    _at_a_terminal(monkeypatch, True)
    monkeypatch.setattr("click.confirm", confirm)
    result = _pkit("agents", "appoint", CATEGORY, OTHER)
    assert result.exit_code == 1 and "changed while" in result.output
    assert _overlay(repo) == "house-style: [docs/ours.md]\n"


@pytest.mark.parametrize("arguments", [[], [OTHER, "--none"]])
def test_an_agent_or_none_is_named(repo: AdopterRepo, arguments: list[str]) -> None:
    assert _pkit("agents", "appoint", CATEGORY, *arguments).exit_code == 2


def test_it_is_refused_inside_a_migration(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PKIT_MIGRATION", "1")
    assert _pkit("agents", "appoint", CATEGORY, OTHER, "--yes").exit_code != 0
    assert _chosen(repo) is None


# --- the install plan (COR-053 point 8) ----------


def test_an_install_plan_names_the_point_and_whom_the_install_would_name(
    repo: AdopterRepo,
) -> None:
    from project_kit import capability_plans as plans

    candidate = plans.find_candidate(repo.root, repo.source_kit, "product")
    assert candidate is not None
    document = json.loads(plans.to_json(plans.plan_install(repo.root, candidate)))
    assert document.get("agent_points") == [
        {"point": world.SKETCHER, "category": CATEGORY, "agent": DEFAULT, "held": None}
    ]
    said = plans.render_install_plan(plans.plan_install(repo.root, candidate))
    assert f"{world.SKETCHER}, by <{CATEGORY}>: the install names {DEFAULT}" in said
