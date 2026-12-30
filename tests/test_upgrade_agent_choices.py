"""Who fills an agent category the project gave no agent, asked once an upgrade is done
(COR-079 point 8, ADR-124 point 7).

The staged project is `tests/test_agent_appoint.py`'s: `product` defines the point of its
sketcher, with one of its own as the default, and its guide names the category in its
grant. The project is at this pkit's version, so an upgrade finds nothing to do, unless a
test records an earlier one. No upgrade here looks up a release or updates the tool.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import click
import pytest
from click.testing import CliRunner, Result
from packaging.version import Version

from project_kit import (
    agent_overlay_values,
    agents_overlay,
    install,
    manifest,
    router,
    upgrade,
)
from project_kit.cli import main
from tests import agent_point_world as world
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.agent_point_world import CATEGORY

GUIDE = "product-guide"
DEFAULT = "product-sketcher"
OTHER = "quick-sketcher"
WRITTEN = f'{CATEGORY}: ["{DEFAULT}"]  # pkit-written: ["{DEFAULT}"]'
OPTION = "--agent-categories"

#: Earlier than every release, and one that opens no backbone migration window.
EARLIER = "1.148.0"


@pytest.fixture
def repo(make_adopter_repo: MakeAdopterRepo, monkeypatch: pytest.MonkeyPatch) -> AdopterRepo:
    repo = make_adopter_repo()
    world.definer(repo)
    world.quick(repo)
    world.write_guide(repo, f"[Read, Agent(<{CATEGORY}>)]")
    world.write_overlay_text(repo, install.AGENTS_OVERLAY_SEED)
    world.measured(repo)
    world.support_answers(repo)
    monkeypatch.setattr(upgrade, "latest_released_version", lambda: None)
    monkeypatch.setattr(upgrade, "at_a_terminal", lambda: False)
    return repo


def _run(*arguments: str) -> Result:
    return CliRunner().invoke(main, ["--color", "never", *arguments])


def _says(*arguments: str) -> str:
    result = _run(*arguments)
    assert result.exit_code == 0, result.output
    return result.output


def _overlay(repo: AdopterRepo) -> str:
    return (repo.root / agent_overlay_values.OVERLAY).read_text(encoding="utf-8")


def _chosen(repo: AdopterRepo) -> tuple[str, ...] | None:
    return agent_overlay_values.read(repo.root).top_level(CATEGORY).values


@pytest.fixture
def deploys(repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, ...] | None]:
    """The choice each deploy of the agents alone found, the transition's own not among
    them. Each runs."""
    found: list[tuple[str, ...] | None] = []
    deploy = agents_overlay.deploy_agents

    def spy(root: Path) -> None:
        found.append(_chosen(repo))
        deploy(root)

    monkeypatch.setattr(agents_overlay, "deploy_agents", spy)
    return found


def _states(repo: AdopterRepo) -> tuple[str, str | None]:
    recorded = manifest.read_backbone_manifest(repo.root)
    assert recorded is not None
    return recorded.backbone_version, recorded.completed_version


def _this_pkit() -> str:
    return manifest.read_kit_version(install.find_source_kit())


def _behind(repo: AdopterRepo) -> None:
    """The project as an earlier release left it, so the next upgrade is a transition."""
    recorded = manifest.read_backbone_manifest(repo.root)
    assert recorded is not None
    recorded.backbone_version = EARLIER
    manifest.write_backbone_manifest(repo.root, recorded)
    manifest.record_completed_version(repo.root, EARLIER)


def _person(monkeypatch: pytest.MonkeyPatch, answer: Any) -> list[str]:
    """A person at a terminal who gives *answer* to every question, or raises it; the
    questions."""
    asked: list[str] = []

    def confirm(question: str, **_how: Any) -> bool:
        asked.append(question)
        if isinstance(answer, BaseException):
            raise answer
        return answer

    monkeypatch.setattr(upgrade, "at_a_terminal", lambda: True)
    monkeypatch.setattr(upgrade, "_running_is_installed_tool", lambda: False)
    monkeypatch.setattr("click.confirm", confirm)
    return asked


# --- a run that moves the project ----------


def test_a_yes_writes_and_deploys_once_the_upgrade_is_complete(
    repo: AdopterRepo,
    deploys: list[tuple[str, ...] | None],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _behind(repo)
    seen: list[tuple[str, tuple[str, str | None], str | None]] = []

    def confirm(question: str, **_how: Any) -> bool:
        seen.append((question, _states(repo), router.read_version_pin(repo.root)))
        return True

    _person(monkeypatch, True)
    monkeypatch.setattr("click.confirm", confirm)
    said = _says("upgrade")
    [(question, states, pin)] = seen
    assert f"Let {GUIDE} start {DEFAULT}" in question and world.PROMISE.rstrip(".") in question
    assert states == (_this_pkit(), _this_pkit()) and pin == _this_pkit()
    assert _overlay(repo).splitlines()[-1] == WRITTEN and deploys == [(DEFAULT,)]
    assert f"already running {GUIDE}" in said


def test_a_no_writes_nothing_and_the_upgrade_succeeds(
    repo: AdopterRepo,
    deploys: list[tuple[str, ...] | None],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _behind(repo)
    asked = _person(monkeypatch, False)
    said = _says("upgrade")
    assert len(asked) == 1 and _chosen(repo) is None and deploys == []
    assert _states(repo) == (_this_pkit(), _this_pkit())
    assert f"`pkit agents appoint {CATEGORY} <agent>`" in said


def test_nobody_at_a_terminal_is_told_who_can_make_the_choice(repo: AdopterRepo) -> None:
    _behind(repo)
    before = _overlay(repo)
    said = _says("upgrade")
    assert _overlay(repo) == before and _states(repo) == (_this_pkit(), _this_pkit())
    assert f"which would name {DEFAULT}" in said
    assert "An agent allowed to run `pkit agents appoint` can make it with you" in said


def test_the_option_stands_in_for_the_question(
    repo: AdopterRepo, deploys: list[tuple[str, ...] | None]
) -> None:
    _behind(repo)
    _says("upgrade", OPTION)
    assert _overlay(repo).splitlines()[-1] == WRITTEN and deploys == [(DEFAULT,)]


def test_the_shipped_deploy_writes_the_agent_into_the_grant(repo: AdopterRepo) -> None:
    """The transition brings the shipped adapter. The suite runs none of its scripts inside
    a transition, so the copy found here is the work of the deploy after the choice."""
    _behind(repo)
    _says("upgrade", OPTION)
    guide = (repo.root / ".claude" / "agents" / f"{GUIDE}.md").read_text(encoding="utf-8")
    assert f"Agent({DEFAULT})" in guide


@pytest.mark.parametrize("held", ["[]", f"[{OTHER}]"])
def test_a_choice_already_written_is_neither_asked_about_nor_moved(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch, held: str
) -> None:
    _behind(repo)
    world.write_overlay_text(repo, f"{install.AGENTS_OVERLAY_SEED}{CATEGORY}: {held}\n")
    before = _overlay(repo)
    asked = _person(monkeypatch, True)
    said = _says("upgrade", OPTION)
    assert asked == [] and _overlay(repo) == before
    assert "Agents you can choose" not in said


def test_a_choice_the_deploy_cannot_write_yet_is_written_and_says_why(repo: AdopterRepo) -> None:
    """The adapter was measured not to hold an agent to the names its grant gives. The
    project is current, since a transition would bring the shipped adapter back."""
    world.measured(repo, one=False, several=False)
    said = _says("upgrade", OPTION)
    assert _chosen(repo) == (DEFAULT,)
    assert f"writes no agent into {GUIDE}'s grant yet" in said


def test_the_steps_of_the_transition_name_nobody(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Even with the person's word given, the category is undefined when the completion is
    recorded."""
    _behind(repo)
    at_completion: list[tuple[str, ...] | None] = []
    record = upgrade.record_completed_version

    def spy(root: Path, version: str) -> None:
        at_completion.append(_chosen(repo))
        record(root, version)

    monkeypatch.setattr(upgrade, "record_completed_version", spy)
    _says("upgrade", OPTION)
    assert at_completion == [None] and _chosen(repo) == (DEFAULT,)


def test_an_interrupt_at_the_question_leaves_the_upgrade_a_success(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    _behind(repo)
    asked = _person(monkeypatch, click.Abort())
    _says("upgrade")
    assert len(asked) == 1 and _chosen(repo) is None
    assert _states(repo) == (_this_pkit(), _this_pkit())


def _gone(script: Path) -> None:
    script.unlink()


def _not_executable(script: Path) -> None:
    script.chmod(0o644)


@pytest.mark.parametrize("break_it", [_gone, _not_executable])
def test_a_deploy_that_fails_after_the_yes_leaves_the_upgrade_a_success(
    repo: AdopterRepo, break_it: Callable[[Path], None]
) -> None:
    break_it(world.adapter(repo) / install.AGENT_DEPLOY_PRIMITIVE)
    said = _says("upgrade", OPTION)
    assert _chosen(repo) == (DEFAULT,)
    assert "the choice stands" in said and "`pkit sync` deploys the agents" in said


def test_an_overlay_that_cannot_be_written_leaves_the_upgrade_a_success(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    overlay = repo.root / agent_overlay_values.OVERLAY
    write_text = Path.write_text

    def refuse(path: Path, *arguments: Any, **how: Any) -> int:
        if path == overlay:
            raise PermissionError(13, "Permission denied")
        return write_text(path, *arguments, **how)

    monkeypatch.setattr(Path, "write_text", refuse)
    assert "could not be written: Permission denied" in _says("upgrade", OPTION)
    assert _chosen(repo) is None


@pytest.mark.parametrize("behind", [True, False])
def test_a_dry_run_names_whom_it_would_name_and_asks_nobody(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch, behind: bool
) -> None:
    if behind:
        _behind(repo)
    before = _overlay(repo)
    asked = _person(monkeypatch, True)
    said = _says("upgrade", "--dry-run", OPTION)
    assert f"{CATEGORY}: the upgrade names {DEFAULT}, on your yes" in said
    assert asked == [] and _overlay(repo) == before


# --- a run with nothing to upgrade, a resumed one, and one another version runs ----------


def test_a_run_with_nothing_to_upgrade_asks(
    repo: AdopterRepo,
    deploys: list[tuple[str, ...] | None],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    asked = _person(monkeypatch, True)
    assert "nothing to upgrade" in _says("upgrade")
    assert len(asked) == 1 and deploys == [(DEFAULT,)]


def test_the_run_that_finishes_a_stopped_upgrade_asks(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    _behind(repo)
    asked = _person(monkeypatch, True)

    def stop(_ctx: install.InstallContext) -> None:
        raise click.ClickException("the disk is full")

    with monkeypatch.context() as stopped:
        stopped.setattr(upgrade, "regenerate_derivable_state", stop)
        assert _run("upgrade").exit_code == 1
    assert asked == [] and _states(repo) == (_this_pkit(), EARLIER)
    _says("upgrade")
    assert len(asked) == 1 and _chosen(repo) == (DEFAULT,)


@pytest.mark.parametrize("given", [True, False])
def test_a_hand_over_passes_the_word_on_and_asks_nothing_itself(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch, given: bool
) -> None:
    """A pinned project's upgrade runs the newer release's own, which does the asking."""
    router.pin_file_path(repo.root).write_text("1.0.0\n", encoding="utf-8")
    monkeypatch.setenv("PKIT_ROUTED", "1")
    monkeypatch.setattr(upgrade, "latest_released_version", lambda: Version("99.0.0"))
    asked = _person(monkeypatch, True)
    handed: list[list[str]] = []

    def bypassed(_target: str, argv: list[str], _environ: object = None) -> int:
        handed.append(argv)
        return 0

    monkeypatch.setattr(upgrade, "run_bypassed", bypassed)
    option = [OPTION] if given else []
    upgrade.run_upgrade(repo.root, agents_agreed=given)
    assert handed == [["upgrade", *option]]
    assert asked == [] and _chosen(repo) is None


@pytest.mark.parametrize("terminal", [True, False])
def test_an_upgrade_an_earlier_pkit_started_asks_or_tells(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch, terminal: bool
) -> None:
    """An earlier pkit runs this release's `upgrade`, with routing bypassed, and passes no
    option it does not know. A later run may still take the person's word."""
    _behind(repo)
    asked = _person(monkeypatch, True) if terminal else []
    with monkeypatch.context() as started:
        started.setenv("PKIT_NO_ROUTE", "1")
        said = _says("upgrade")
    assert len(asked) == int(terminal)
    if not terminal:
        assert _chosen(repo) is None and "can make it with you" in said
        _says("upgrade", OPTION)
    assert _chosen(repo) == (DEFAULT,)


# --- `pkit capabilities upgrade` ----------


def test_a_capabilitys_own_upgrade_names_nobody_and_says_which_command_asks(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = _overlay(repo)
    asked = _person(monkeypatch, True)
    said = _says("capabilities", "upgrade", "product")
    assert asked == [] and _overlay(repo) == before
    assert f"`pkit agents reconcile --write` asks to name {DEFAULT}" in said
    assert CATEGORY not in _says("capabilities", "upgrade", "quick")
