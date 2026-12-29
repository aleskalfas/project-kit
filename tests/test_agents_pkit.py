"""What the backbone hands an agents deploy and an agent run, so that either can ask which
agents may be chosen (ADR-124 point 1).

- where no definition names an agent category, as under the shipped adapter's version-1
  declaration, a deploy and a run start with the backbone's own environment, and no folder
  is made;
- where one does, a bare `pkit` in the deploy and in the run's runner is the running
  backbone's own and answers `pkit agents candidates`, in every form of a run, a looking
  one included; its folder goes once they end, and its parent stays;
- where it cannot be made, or the backbone cannot tell, a warning is given,
  `PKIT_NO_CANDIDATES` is set and nothing stops;
- a folder older than any run can last is removed, and a younger one stays.

The deploy and the runner are those of an adapter the project wrote, which record what they
were started with: what the shipped adapter's do with it is that adapter's."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from project_kit import (
    __version__,
    agent_confinement,
    agent_runs,
    agents_pkit,
    install,
)
from project_kit.agent_runs import Request, run_agent
from project_kit.cli import main
from project_kit.review_clones import ReviewerClone
from tests import agent_point_world as world
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.agent_point_world import CATEGORY
from tests.test_agent_runs import _drop_claude_code_runner, _register

# The real step, which `make_adopter_repo` stands in for while a project is installed.
_RUN_ADAPTER_PRIMITIVE = install._run_adapter_primitive

ADAPTER = "own-harness"
GUIDE = "product-guide"
GRANT = f"[Read, Agent(<{CATEGORY}>)]"

# Records the environment it was started with and, where it may, what a bare `pkit` is and
# answers, as the resolver asks it.
_RECORDS = f"""
import json, os, shutil, subprocess
seen = {{"env": dict(os.environ), "pkit": shutil.which("pkit")}}
if os.environ.get("PKIT_NO_CANDIDATES") is None and "/.agents-pkit/" in (seen["pkit"] or ""):
    ask = lambda *args: subprocess.run(["pkit", *args], capture_output=True, text=True).stdout
    seen["version"] = ask("--version")
    seen["candidates"] = ask("agents", "candidates", "{CATEGORY}", "--json")
with open(os.environ["SEEN"], "w") as handle:
    json.dump(seen, handle)
"""
_RUNNER = f"""
import json, sys
request = json.loads(sys.stdin.read())
{_RECORDS}
answer = {{"schema_version": 1, "ending": "finished", "exit_code": 0, "output": "done"}}
print(json.dumps({{**answer, "withheld": None}}))
"""


@pytest.fixture
def repo(
    make_adopter_repo: MakeAdopterRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> AdopterRepo:
    """A project whose guide names the category of sketchers, with an adapter of its own at
    the shipped one's version-1 declaration, whose deploy and runner record what they were
    started with. Of the lifecycle's steps, that adapter's agents deploy alone runs."""
    repo = make_adopter_repo(root=tmp_path / "project")
    world.definer(repo)
    world.quick(repo)
    world.write_guide(repo, GRANT)
    world.choose(repo, "quick-sketcher")
    _drop_claude_code_runner(repo.root)
    _register(repo.root, "adapter", ADAPTER, _RUNNER)
    world.version_1(repo, ADAPTER)
    _write_deploy(repo, ADAPTER)
    monkeypatch.setenv("SEEN", str(tmp_path / "seen.json"))
    monkeypatch.setattr(install, "_run_adapter_primitive", _only_the_agents_deploy)
    return repo


def _write_deploy(repo: AdopterRepo, adapter: str) -> None:
    deploy = world.adapter(repo, adapter) / install.AGENT_DEPLOY_PRIMITIVE
    deploy.write_text(f"#!{sys.executable}\n{_RECORDS}", encoding="utf-8")
    deploy.chmod(0o755)


def _only_the_agents_deploy(script: Path, ctx: install.InstallContext, *args: str) -> None:
    if (script.parent.name, script.name) == (ADAPTER, install.AGENT_DEPLOY_PRIMITIVE):
        _RUN_ADAPTER_PRIMITIVE(script, ctx, *args)


def _seen() -> dict[str, Any]:
    return json.loads(Path(os.environ["SEEN"]).read_text(encoding="utf-8"))


def _sync(repo: AdopterRepo) -> str:
    """What `pkit sync` prints, its deploy of agents run."""
    result = CliRunner().invoke(main, ["sync"])
    assert result.exit_code == 0, result.output
    return result.output


def _left(repo: AdopterRepo) -> list[str] | None:
    """What lies in the folder of these `pkit`s, or None where it was never made."""
    parent = repo.root / agents_pkit.PARENT
    return sorted(entry.name for entry in parent.iterdir()) if parent.is_dir() else None


def _assert_answered(seen: dict[str, Any], prefix: str) -> None:
    """The process reached this backbone by a bare `pkit`, and asked it."""
    assert Path(seen["pkit"]).parent.name.startswith(prefix)
    assert seen["env"]["PATH"].split(os.pathsep)[0] == str(Path(seen["pkit"]).parent)
    assert seen["version"].strip() == f"pkit, version {__version__}"
    names = [each["name"] for each in json.loads(seen["candidates"])["candidates"]]
    assert names == ["product-sketcher", "quick-sketcher"]
    assert not Path(seen["pkit"]).exists()


# --- a deploy ------------------------------------------------------------------------------


def test_a_deploy_under_version_1_starts_exactly_as_before(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The guide names the category all the same, and no tool is declared to start an
    agent, so nothing is made and an inherited variable is left as it was."""
    monkeypatch.setenv(agents_pkit.NO_CANDIDATES_ENV, "1")
    output = _sync(repo)
    assert "agent category" not in output
    ours = {key: value for key, value in _seen()["env"].items() if key in os.environ}
    assert ours == dict(os.environ)
    assert _left(repo) is None


def test_a_deploy_that_meets_an_agent_category_reaches_this_backbone(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.measured(repo, ADAPTER)
    monkeypatch.setenv(agents_pkit.NO_CANDIDATES_ENV, "1")
    output = _sync(repo)
    assert "agent category" not in output
    seen = _seen()
    _assert_answered(seen, "pkit-agents-deploy-")
    assert Path(seen["pkit"]).parents[1] == repo.root / agents_pkit.PARENT
    assert "ROOT" not in seen["env"] and "PKIT_MIGRATION" not in seen["env"]
    assert _left(repo) == []


def test_adopting_an_agent_hands_the_deploy_the_same(repo: AdopterRepo) -> None:
    """Adopting deploys through the shipped adapter, whichever agent it is asked for."""
    world.measured(repo)
    _write_deploy(repo, "claude-code")
    result = CliRunner().invoke(main, ["agents", "adopt", "architect", "--yes"])
    assert result.exit_code == 0, result.output
    _assert_answered(_seen(), "pkit-agents-deploy-")


def test_a_dry_run_makes_nothing(repo: AdopterRepo) -> None:
    world.measured(repo, ADAPTER)
    result = CliRunner().invoke(main, ["sync", "--dry-run"])
    assert result.exit_code == 0, result.output
    assert _left(repo) is None and not Path(os.environ["SEEN"]).exists()


def test_a_pkit_that_cannot_be_made_warns_and_the_deploy_goes_on(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    world.measured(repo, ADAPTER)
    monkeypatch.setattr(sys, "executable", str(repo.root / "no-such-interpreter"))
    output = _sync(repo)
    warned = "\n".join(line for line in output.splitlines() if "no `pkit` could be made" in line)
    assert warned.split()[:1] == ["warning"]
    for named in (agents_pkit.PARENT, tempfile.gettempdir(), "TMPDIR"):
        assert named in warned
    seen = _seen()
    assert seen["env"][agents_pkit.NO_CANDIDATES_ENV] == "1"
    assert seen["env"]["PATH"] == os.environ["PATH"]
    assert _left(repo) == []


@pytest.mark.parametrize(
    "how", ["no module", "older module", "module that cannot load", "declaration"]
)
def test_where_the_backbone_cannot_tell_it_warns_and_the_deploy_goes_on(
    repo: AdopterRepo, how: str, capfd: pytest.CaptureFixture[str]
) -> None:
    """Asked of the step every starter runs, since a sync would bring the module back."""
    world.measured(repo, ADAPTER)
    module = repo.pkit / "agents" / "agent_categories.py"
    if how == "no module":
        module.unlink()
    elif how == "older module":
        module.write_text("def check(): ...\n", encoding="utf-8")
    elif how == "module that cannot load":
        module.write_text("raise RuntimeError('broken')\n", encoding="utf-8")
    else:
        (world.adapter(repo, ADAPTER) / "tool-access.json").write_text("{", encoding="utf-8")
    ctx = install.InstallContext(repo.root, repo.source_kit, dry_run=False)
    install.run_installed_adapter_primitives(ctx)
    assert "cannot tell whether the agents deploy meets an agent category" in (
        capfd.readouterr().out
    )
    assert _seen()["env"][agents_pkit.NO_CANDIDATES_ENV] == "1"
    assert _left(repo) is None


def test_one_broken_definition_takes_the_entry_from_no_other(repo: AdopterRepo) -> None:
    world.measured(repo, ADAPTER)
    world.write_agent(repo, "quick", "broken", "tools: [Read]\ntools: [Write]\n")
    assert "agent category" not in _sync(repo)
    _assert_answered(_seen(), "pkit-agents-deploy-")


# --- a run -------------------------------------------------------------------------------------


@pytest.fixture
def running(repo: AdopterRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> AdopterRepo:
    """The project where runs may start, its adapter measured to narrow `Agent`."""
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv(agent_runs.MARKER_ENV, raising=False)
    # The test's state folder lies in the system's temp folder, where a run root never does.
    monkeypatch.setattr(agent_confinement, "temp_folders", list)
    world.measured(repo, ADAPTER)
    return repo


def _request(repo: AdopterRepo, form: str, tmp_path: Path, agent: str = GUIDE) -> Request:
    """A run of *agent* in one of the forms a run takes in the project itself."""
    if form == "looking":
        picture = tmp_path / "picture.png"
        picture.write_bytes(b"a gauge")
        return Request(agent, "Look.", None, 60, looks=(agent_runs.Handed("p.png", picture),))
    return Request(agent, "Work.", repo.root, 60)


@pytest.mark.parametrize("form", ["unconfined", "looking"])
def test_a_run_of_an_agent_that_names_a_category_reaches_this_backbone(
    running: AdopterRepo, tmp_path: Path, form: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(agents_pkit.NO_CANDIDATES_ENV, "1")
    run = run_agent(running.root, _request(running, form, tmp_path))
    assert (run.ending, run.diagnostics) == (agent_runs.FINISHED, "")
    seen = _seen()
    _assert_answered(seen, "pkit-agents-run-")
    assert Path(seen["pkit"]).parents[1] == running.root / agents_pkit.PARENT
    assert _left(running) == []


def test_a_run_in_a_reviewers_clone_asks_of_the_clones_definition(
    running: AdopterRepo, tmp_path: Path
) -> None:
    """The commit's guide names the category, and the seat's own no longer does. The
    `pkit` lies in the seat, never in the clone."""
    commit = running.commit("the project")
    branch, host = running.current_branch(), tmp_path / "host.git"
    running.git("clone", "-q", "--bare", str(running.root), str(host))
    world.write_guide(running, "[Read]")
    review = ReviewerClone(
        commit=commit,
        remote="origin",
        url=str(host),
        default_branch=branch,
        branches=(),
        head_ref=f"refs/heads/{branch}",
        head=commit,
    )
    run = run_agent(running.root, Request(GUIDE, "Review.", None, 60, review=review))
    assert run.ending == agent_runs.FINISHED, run.reason
    _assert_answered(_seen(), "pkit-agents-run-")
    assert Path(_seen()["pkit"]).parents[1] == running.root / agents_pkit.PARENT
    assert _left(running) == []


@pytest.mark.parametrize("named", ["another agent", "version 1"])
def test_any_other_run_starts_exactly_as_before(
    running: AdopterRepo, tmp_path: Path, named: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(agents_pkit.NO_CANDIDATES_ENV, "1")
    if named == "version 1":
        world.version_1(running, ADAPTER)
    agent = "quick-sketcher" if named == "another agent" else GUIDE
    run = run_agent(running.root, _request(running, "unconfined", tmp_path, agent))
    assert (run.ending, run.diagnostics) == (agent_runs.FINISHED, "")
    ours = {key: value for key, value in _seen()["env"].items() if key in os.environ}
    assert ours == dict(os.environ)
    assert _left(running) is None


@pytest.mark.parametrize("why", ["cannot be made", "cannot tell"])
def test_a_run_is_warned_of_and_never_refused(
    running: AdopterRepo, tmp_path: Path, why: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A tree older than the backbone, such as the default branch's head while an upgrade
    waits on its branch, holds no such module, and its runs go on."""
    if why == "cannot be made":
        monkeypatch.setattr(sys, "executable", str(tmp_path / "no-such-interpreter"))
    else:
        (running.pkit / "agents" / "agent_categories.py").unlink()
    run = run_agent(running.root, _request(running, "unconfined", tmp_path))
    assert (run.ending, run.output) == (agent_runs.FINISHED, "done")
    assert ("no `pkit` could be made" in run.diagnostics) == (why == "cannot be made")
    assert f"the run of {GUIDE}" in run.diagnostics
    assert _seen()["env"][agents_pkit.NO_CANDIDATES_ENV] == "1"


# --- the folders a killed deploy or run left -----------------------------------------------------


def test_a_folder_older_than_any_run_lasts_goes_and_a_younger_one_stays(
    repo: AdopterRepo,
) -> None:
    world.measured(repo, ADAPTER)
    parent = repo.root / agents_pkit.PARENT
    parent.mkdir(mode=0o700)
    bound = agent_runs.MAX_LIMIT_SECONDS + agent_runs.RUNNER_MARGIN_SECONDS
    for name, age in (
        ("pkit-agents-run-dead", bound + 60),
        ("pkit-agents-deploy-dead", bound + 60),
        ("pkit-agents-run-live", bound - 60),
        ("another-old-thing", bound + 60),
    ):
        folder = parent / name
        folder.mkdir()
        (folder / "pkit").write_text("#!/bin/sh\n", encoding="utf-8")
        made = time.time() - age
        os.utime(folder, (made, made))
    _sync(repo)
    assert _left(repo) == ["another-old-thing", "pkit-agents-run-live"]
