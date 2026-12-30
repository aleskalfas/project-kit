"""What the Claude Code adapter does with a grant that names an agent category (COR-079
point 4, ADR-124 points 1, 5 and 6): the copy its deploy writes, and what its runner
starts a session with.

The staged project is the record's: `product` defines the point of its sketcher with one of
its own as the default, and `quick` offers another. `product`'s guide may start its
researcher and the sketcher the project chose. The adapter is the shipped one, with its
declaration of tool access as shipped unless a test says otherwise. Most tests run its
resolver beside a stand-in for `pkit` that prints the answer the real one builds; the
deploys and the trees of a run reach the real one.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from collections.abc import Callable, Generator
from contextlib import contextmanager
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from click.testing import CliRunner

from project_kit import (
    agent_candidates,
    agent_confinement,
    agent_grants,
    agent_runs,
    agents,
    agents_pkit,
    install,
    review_clones,
)
from project_kit.cli import main
from project_kit.review_clones import ReviewerClone
from tests import agent_point_world as world
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.agent_point_world import CATEGORY, SHIPPED_ADAPTER

# The real step, which `make_adopter_repo` stands in for.
_RUN_ADAPTER_PRIMITIVE = install._run_adapter_primitive

GUIDE = "product-guide"
RESEARCHER = "product-researcher"
DEFAULT = "product-sketcher"
OTHER = "quick-sketcher"
GRANT = f"[Read, Agent({RESEARCHER}), Agent(<{CATEGORY}>), Skill]"

KEEP_EARLIER = 4


@pytest.fixture
def repo(make_adopter_repo: MakeAdopterRepo, tmp_path: Path) -> AdopterRepo:
    repo = make_adopter_repo(root=tmp_path / "project")
    world.definer(repo)
    world.quick(repo)
    world.write_agent(repo, "product", RESEARCHER, "tools: [Read]\n")
    world.write_guide(repo, GRANT)
    world.write_overlay_text(repo, install.AGENTS_OVERLAY_SEED)
    return repo


def _choose(repo: AdopterRepo, value: str) -> None:
    """The project's choice, written as *value* beside what core's agents name."""
    world.write_overlay_text(repo, f"{install.AGENTS_OVERLAY_SEED}\n{CATEGORY}: {value}\n")


def _guide_file(repo: AdopterRepo) -> Path:
    return repo.pkit / "capabilities" / "product" / "agents" / f"{GUIDE}.md"


def _copy(repo: AdopterRepo, name: str = GUIDE) -> Path:
    return repo.root / ".claude" / "agents" / f"{name}.md"


@pytest.fixture
def asking(repo: AdopterRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A `pkit` first on the path that prints the project's answer as it stands, and notes
    each question it was asked in the file this gives."""
    asked = tmp_path / "asked.txt"
    asked.write_text("", encoding="utf-8")
    _stand_in(repo, tmp_path, monkeypatch, f"echo \"$@\" >> '{asked}'\ncat '{tmp_path}/answer'\n")
    return asked


def _stand_in(
    repo: AdopterRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, body: str
) -> None:
    folder = tmp_path / "stand-in"
    folder.mkdir(exist_ok=True)
    (folder / "pkit").write_text(f"#!/bin/sh\n{body}", encoding="utf-8")
    (folder / "pkit").chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.delenv(agents_pkit.NO_CANDIDATES_ENV, raising=False)


def _resolve(
    repo: AdopterRepo, tmp_path: Path, *extra: str, mark: bool = True
) -> subprocess.CompletedProcess[str]:
    """The shipped resolver run on the guide, as the deploy runs it, over the project's
    answer on the category as it stands."""
    document = agent_candidates.candidates_document(repo.root, CATEGORY)
    (tmp_path / "answer").write_text(json.dumps(document), encoding="utf-8")
    return subprocess.run(
        [
            sys.executable,
            str(world.adapter(repo) / "_resolve_agent.py"),
            str(_guide_file(repo)),
            GUIDE,
            str(repo.pkit / "agents" / "project" / "overlay.yaml"),
            *(("--mark", "capability:product") if mark else ("--methodology-keys",)),
            *extra,
        ],
        cwd=repo.root,
        capture_output=True,
        text=True,
        check=False,
    )


def _resolved(repo: AdopterRepo, tmp_path: Path) -> tuple[str, str]:
    """The guide's copy as text, and what the resolver warned of."""
    run = _resolve(repo, tmp_path)
    assert run.returncode == 0, run.stderr
    return run.stdout, run.stderr


def _tools(copy: str) -> str:
    """The line of the copy that grants its tools, whole."""
    [line] = [line for line in copy.splitlines() if line.startswith("tools: ")]
    assert line.endswith("]"), "a reader of the copy takes the list on one line alone"
    return line


def _recorded(copy: str) -> dict[str, Any]:
    """What the mark's fifth line, the copy's seventh, records."""
    line = copy.splitlines()[agents.MARK_LINES - 1]
    assert line.startswith(agents.MARK_AGENT_CATEGORIES)
    return json.loads(line.removeprefix(agents.MARK_AGENT_CATEGORIES))


def _reach_shown(copy: str) -> dict[str, Any]:
    """What the statement says of each agent category: the second of its two blocks."""
    blocks = re.findall(r"\n(`{3,})json\n(.*?)\n\1\n", copy, re.DOTALL)
    assert len(blocks) == 2
    mapping, reach = (json.loads(shown) for _fence, shown in blocks)
    assert set(reach) <= set(mapping)
    return reach


# --- the copy -----------------------------------------------------------------------------


def test_the_chosen_agent_is_granted_beside_the_named_one(
    repo: AdopterRepo, tmp_path: Path, asking: Path
) -> None:
    _choose(repo, f"[{OTHER}]")
    copy, warned = _resolved(repo, tmp_path)
    assert _tools(copy) == f"tools: [Read, 'Agent({RESEARCHER}, {OTHER})', Skill]"
    assert _recorded(copy) == {CATEGORY: {"agent": OTHER, "part": None}}
    assert _reach_shown(copy) == {CATEGORY: {"agent": OTHER}}
    assert "pkit agents appoint <category> <agent>" in copy
    assert warned == ""
    assert len(asking.read_text(encoding="utf-8").splitlines()) == 1


@pytest.mark.parametrize("value", [None, "[]"], ids=["undefined", "nobody"])
def test_with_nobody_chosen_the_named_agent_alone_is_granted(
    repo: AdopterRepo, tmp_path: Path, asking: Path, value: str | None
) -> None:
    """No failure, so no warning; and the point is not asked of, since nothing is chosen."""
    if value is not None:
        _choose(repo, value)
    copy, warned = _resolved(repo, tmp_path)
    assert _tools(copy) == f"tools: [Read, Agent({RESEARCHER}), Skill]"
    assert _recorded(copy) == {CATEGORY: {"agent": None, "part": None}}
    shown = _reach_shown(copy)[CATEGORY]
    assert shown["agent"] is None and "the overlay names" in shown["reason"]
    assert warned == "" and asking.read_text(encoding="utf-8") == ""


def test_a_choice_that_fails_is_left_out_and_every_part_says_why(
    repo: AdopterRepo, tmp_path: Path, asking: Path
) -> None:
    _choose(repo, f"[{OTHER}]")
    world.project(repo, remove=(OTHER,))
    copy, warned = _resolved(repo, tmp_path)
    assert _tools(copy) == f"tools: [Read, Agent({RESEARCHER}), Skill]"
    assert _recorded(copy) == {CATEGORY: {"agent": None, "part": "no-candidate"}}
    reason = _reach_shown(copy)[CATEGORY]["reason"]
    assert f"{OTHER} is no candidate" in reason
    assert warned == f"warning: agent category <{CATEGORY}> gets no entry in the grant: {reason}\n"


def test_a_candidate_the_deploy_refuses_is_left_out(
    repo: AdopterRepo, tmp_path: Path, asking: Path
) -> None:
    _choose(repo, f"[{OTHER}]")
    world.write_agent(repo, "quick", OTHER, "withheld: [Wrokflow]\n")
    copy, _warned = _resolved(repo, tmp_path)
    assert _recorded(copy)[CATEGORY] == {"agent": None, "part": "definition-refused"}
    assert "Wrokflow" in _reach_shown(copy)[CATEGORY]["reason"]


@pytest.mark.parametrize(
    ("grant", "written"),
    [
        (f"[Agent(<{CATEGORY}>), Read]", f"[Agent({OTHER}), Read]"),
        (f"[Agent(<{CATEGORY}>), Agent({OTHER})]", f"[Agent({OTHER})]"),
        ("[Agent(a), Read, Agent(b)]", "['Agent(a, b)', Read]"),
        ("['Agent(a,b)', Agent(c)]", "['Agent(a, b, c)']"),
        (f"[Agent(a), Task(<{CATEGORY}>)]", f"[Agent(a), Task({OTHER})]"),
        (f"[Read, Bash(<{CATEGORY}>)]", "[Read]"),
        (f"[Read, Agent, Agent(<{CATEGORY}>)]", f"[Read, Agent({OTHER})]"),
        ("[Agent, Agent(a)]", "[Agent, Agent(a)]"),
        ("[Agent, Read]", "[Agent, Read]"),
    ],
)
def test_a_tool_that_starts_an_agent_gets_one_entry(
    repo: AdopterRepo, tmp_path: Path, asking: Path, grant: str, written: str
) -> None:
    _choose(repo, f"[{OTHER}]")
    world.write_guide(repo, grant)
    copy, _warned = _resolved(repo, tmp_path)
    assert _tools(copy) == f"tools: {written}"


def test_a_tool_given_whole_beside_a_category_is_never_written_whole(
    repo: AdopterRepo, tmp_path: Path, asking: Path
) -> None:
    """Whole, it would start any agent, whether or not the category reaches one."""
    world.write_guide(repo, f"[Read, Agent, Agent(<{CATEGORY}>)]")
    copy, warned = _resolved(repo, tmp_path)
    assert _tools(copy) == "tools: [Read]"
    assert f"agent category <{CATEGORY}> narrows `Agent`, which the grant also gives whole" in (
        warned
    )


def test_where_one_name_alone_was_measured_the_named_agent_stands(
    repo: AdopterRepo, tmp_path: Path, asking: Path
) -> None:
    world.measured(repo, several=False)
    _choose(repo, f"[{OTHER}]")
    copy, _warned = _resolved(repo, tmp_path)
    assert _tools(copy) == f"tools: [Read, Agent({RESEARCHER}), Skill]"
    assert _recorded(copy)[CATEGORY]["part"] == "one-name-only"


def test_a_list_too_long_for_a_line_stays_on_one(
    repo: AdopterRepo, tmp_path: Path, asking: Path
) -> None:
    """The runner's reader, and the checks that read a copy, refuse a list on several lines."""
    _choose(repo, f"[{OTHER}]")
    tools = ["Read", "Bash", "Skill", "Glob", "Grep", "SendUserFile", "WebFetch", "WebSearch"]
    world.write_guide(repo, f"[{', '.join(tools)}, Agent({RESEARCHER}), Agent(<{CATEGORY}>)]")
    copy, _warned = _resolved(repo, tmp_path)
    assert len(_tools(copy)) > 80


def test_an_agent_that_names_no_category_records_none(
    repo: AdopterRepo, tmp_path: Path, asking: Path
) -> None:
    world.write_guide(repo, f"[Read, Agent({RESEARCHER})]")
    copy, warned = _resolved(repo, tmp_path)
    assert _recorded(copy) == {}
    assert "Agents your grant reaches" not in copy
    assert warned == "" and asking.read_text(encoding="utf-8") == ""


# --- asking `pkit` -------------------------------------------------------------------------


@pytest.mark.parametrize("value", ["1", ""])
def test_no_pkit_is_asked_where_the_backbone_says_so(
    repo: AdopterRepo, tmp_path: Path, asking: Path, monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    _choose(repo, f"[{OTHER}]")
    monkeypatch.setenv(agents_pkit.NO_CANDIDATES_ENV, value)
    copy, warned = _resolved(repo, tmp_path)
    assert asking.read_text(encoding="utf-8") == ""
    assert _tools(copy) == f"tools: [Read, Agent({RESEARCHER}), Skill]"
    assert _recorded(copy)[CATEGORY]["part"] == "point-unread"
    assert "could not be read" in warned


@pytest.mark.parametrize(
    "body", ["exit 2\n", "echo no JSON\n", "echo '{\"schema_version\": 99}'\n"]
)
def test_a_pkit_with_no_answer_leaves_the_agent_out(
    repo: AdopterRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, body: str
) -> None:
    _choose(repo, f"[{OTHER}]")
    _stand_in(repo, tmp_path, monkeypatch, body)
    copy, _warned = _resolved(repo, tmp_path)
    assert _recorded(copy)[CATEGORY]["part"] == "point-unread"


def _loaded(name: str, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    """The adapter's module *name*, as its scripts import it from their own folder."""
    monkeypatch.syspath_prepend(str(SHIPPED_ADAPTER))
    spec = importlib.util.spec_from_file_location(
        f"claude_code_{name.strip('_').replace('-', '_')}_under_test",
        SHIPPED_ADAPTER / f"{name}.py",
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.process("the read of a stand-in for `pkit`, which a time limit ends")
def test_the_reads_share_one_budget_and_a_slow_one_is_ended_with_what_it_started(
    repo: AdopterRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The first question outlives the budget in a program of its own, as where a `pkit`
    hands over to another release, and the second is never asked."""
    asked = tmp_path / "asked.txt"
    _stand_in(repo, tmp_path, monkeypatch, f"echo \"$@\" >> '{asked}'\nsleep 60\necho late\n")
    module = _loaded("_agent_candidates", monkeypatch)
    monkeypatch.setattr(module, "READ_SECONDS", 1)
    candidates = module.Candidates(repo.root, os.environ)
    started = time.monotonic()
    assert candidates.get("product.first") is None and candidates.get("product.second") is None
    assert time.monotonic() - started < 20
    assert len(asked.read_text(encoding="utf-8").splitlines()) == 1


def test_the_budget_lies_below_the_runners_limit_on_the_resolver(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    budget = _loaded("_agent_candidates", monkeypatch).READ_SECONDS
    assert budget <= _loaded("run-agent", monkeypatch).RESOLVE_SECONDS / 2


# --- the copy kept on a refusal --------------------------------------------------------------


@pytest.mark.parametrize(
    ("change", "kept"),
    [
        (lambda _repo, _copy: None, True),
        (lambda repo, _copy: world.project(repo, remove=(OTHER,)), False),
        (
            lambda _repo, copy: copy.write_text(
                re.sub(r"(?m)^# pkit-agent-categories: .*\n", "", copy.read_text(encoding="utf-8")),
                encoding="utf-8",
            ),
            False,
        ),
    ],
    ids=["as the check gives", "no longer a candidate", "no record"],
)
def test_an_earlier_copy_stays_only_with_the_agent_the_check_gives_now(
    repo: AdopterRepo,
    tmp_path: Path,
    asking: Path,
    change: Callable[[AdopterRepo, Path], None],
    kept: bool,
) -> None:
    _choose(repo, f"[{OTHER}]")
    earlier = tmp_path / "earlier.md"
    earlier.write_text(_resolved(repo, tmp_path)[0], encoding="utf-8")
    world.write_agent(repo, "product", GUIDE, f"tools: {GRANT}\nneeds: [<undefined-category>]\n")
    change(repo, earlier)
    run = _resolve(repo, tmp_path, "--earlier", str(earlier))
    assert (run.returncode == KEEP_EARLIER) is kept, run.stderr
    assert ("not kept: " in run.stderr) is not kept


# --- a deploy the backbone starts -------------------------------------------------------------


@pytest.fixture
def deploying(repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch) -> AdopterRepo:
    """The project whose shipped deploy of agents runs, of all the lifecycle's steps."""

    def run(script: Path, ctx: install.InstallContext, *args: str) -> None:
        if (script.parent.name, script.name) == ("claude-code", install.AGENT_DEPLOY_PRIMITIVE):
            _RUN_ADAPTER_PRIMITIVE(script, ctx, *args)

    monkeypatch.setattr(install, "_run_adapter_primitive", run)
    monkeypatch.setenv(agents_pkit.NO_CANDIDATES_ENV, "1")
    return repo


def _pkit(*arguments: str) -> str:
    result = CliRunner().invoke(main, ["--color", "never", *arguments])
    assert result.exit_code == 0, result.output
    return result.output


def test_a_choice_is_written_into_the_deployed_grant(deploying: AdopterRepo) -> None:
    """The deploy reaches this backbone's own `pkit`, whatever variable it inherits. The
    copy is current right after, and the reports find the choice in reach (ADR-124 point
    6)."""
    _pkit("agents", "appoint", CATEGORY, OTHER, "--yes")
    copy = _copy(deploying).read_text(encoding="utf-8")
    assert f"'Agent({RESEARCHER}, {OTHER})'" in _tools(copy)
    grants = agent_grants.read(deploying.root)
    assert grants.stale == ()
    assert [reach.writes for reach in grants.reaches] == [OTHER]


def test_the_shipped_guides_deploy_without_a_warning_where_nobody_is_chosen(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    """`lean-coach` and `product-guide` each name one agent (ADR-124 point 9). The second
    names the category of its sketcher too, and that entry alone is left out."""
    repo = make_adopter_repo(capabilities=("evidence", "lean-business", "product-development"))
    grants = agent_grants.read(repo.root)
    assert grants.named_starts == () and grants.stale == ()
    sketcher = "Agent(<product-development.sketcher>), "
    for capability, guide, starts, unreached in (
        ("lean-business", "lean-coach", "business-researcher", ""),
        ("product-development", "product-guide", "product-researcher", sketcher),
    ):
        source = repo.pkit / "capabilities" / capability / "agents" / f"{guide}.md"
        run = subprocess.run(
            [
                sys.executable,
                str(world.adapter(repo) / "_resolve_agent.py"),
                str(source),
                guide,
                str(repo.pkit / "agents" / "project" / "overlay.yaml"),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert (run.returncode, run.stderr) == (0, "")
        [granted] = [ln for ln in source.read_text("utf-8").splitlines() if "tools: [" in ln]
        assert f"Agent({starts})" in granted and unreached in granted
        assert _tools(run.stdout) == granted.replace(unreached, "")


# --- a run ----------------------------------------------------------------------------------------


@contextmanager
def _project(repo: AdopterRepo, _commit: str, _tmp: Path) -> Generator[Path]:
    yield repo.root


@contextmanager
def _confined(repo: AdopterRepo, commit: str, _tmp: Path) -> Generator[Path]:
    with agent_confinement.confinement(repo.root, commit) as made:
        yield made.clone


@contextmanager
def _reviewers(repo: AdopterRepo, commit: str, tmp: Path) -> Generator[Path]:
    branch, host = repo.current_branch(), tmp / "host.git"
    repo.git("clone", "-q", "--bare", str(repo.root), str(host))
    review = ReviewerClone(
        commit=commit,
        remote="origin",
        url=str(host),
        default_branch=branch,
        branches=(),
        head_ref=f"refs/heads/{branch}",
        head=commit,
    )
    with review_clones.reviewer_clone(repo.root, review) as made:
        yield made.clone


@contextmanager
def _drift_commands(repo: AdopterRepo, commit: str, tmp: Path) -> Generator[Path]:
    """A clone as `clone_at` of project-management's drift command makes it: detached, with
    no remote."""
    clone = tmp / "copy"
    repo.git("clone", "-q", "--shared", "--no-checkout", str(repo.root), str(clone))
    repo.git("-C", str(clone), "remote", "remove", "origin")
    repo.git("-C", str(clone), "checkout", "-q", "--detach", commit)
    yield clone


@contextmanager
def _default_branchs_head(repo: AdopterRepo, _commit: str, tmp: Path) -> Generator[Path]:
    """The default branch's head checked out apart, which a working run reads."""
    tree = tmp / "head"
    repo.git("worktree", "add", "-q", "--detach", str(tree), repo.current_branch())
    yield tree


@pytest.mark.parametrize(
    "tree_of", [_project, _confined, _reviewers, _drift_commands, _default_branchs_head]
)
def test_the_runners_resolver_gets_its_answer_in_each_tree_a_run_reads(
    repo: AdopterRepo,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    tree_of: Callable[..., Any],
) -> None:
    """As `pkit agents run` hands the runner its environment, and with the real `pkit`. The
    project moves on after the commit, so an answer from another tree would show."""
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    # The test's state folder lies in the system's temp folder, where a run root never does.
    monkeypatch.setattr(agent_confinement, "temp_folders", list)
    monkeypatch.delenv(agent_runs.MARKER_ENV, raising=False)
    _choose(repo, f"[{OTHER}]")
    commit = repo.commit("the project")
    if tree_of is not _project:
        world.project(repo, remove=(OTHER,))
        _choose(repo, f"[{DEFAULT}]")
    runner = _loaded("run-agent", monkeypatch)
    with (
        tree_of(repo, commit, tmp_path) as tree,
        agents_pkit.for_run(repo.root, tree, "claude-code", GUIDE) as handed,
    ):
        assert handed.warning is None and "PATH" in handed.set
        definition = runner.checked_definition(
            tree,
            GUIDE,
            None,
            tree / ".pkit" / "adapters" / "claude-code" / "_resolve_agent.py",
            {**os.environ, **handed.set},
        )
    assert definition["tools"] == ["Read", f"Agent({RESEARCHER}, {OTHER})", "Skill"]


def test_a_category_that_reaches_nobody_never_stops_a_run(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The resolver warns, of the category and of the tool given whole, and the run goes on
    with less (ADR-124 point 1)."""
    world.write_guide(repo, f"[Read, Agent, Agent(<{CATEGORY}>)]")
    _choose(repo, f"[{OTHER}]")
    monkeypatch.setenv(agents_pkit.NO_CANDIDATES_ENV, "1")
    definition = _loaded("run-agent", monkeypatch).checked_definition(
        repo.root,
        GUIDE,
        None,
        world.adapter(repo) / "_resolve_agent.py",
        dict(os.environ),
    )
    assert definition["tools"] == ["Read"]


def test_the_harnesss_session_never_sees_what_the_backbone_handed_the_resolver(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runner = _loaded("run-agent", monkeypatch)
    handed = f"/project/{agents_pkit.PARENT}/{agents_pkit.RUN.prefix}x1"
    env = {
        "PATH": os.pathsep.join([handed, "/usr/bin", "", f"/tmp/{agents_pkit.RUN.prefix}y2/"]),
        agents_pkit.NO_CANDIDATES_ENV: "1",
        "HOME": "/home/x",
    }
    assert runner.harness_environment(env) == {
        "PATH": f"/usr/bin{os.pathsep}",
        "HOME": "/home/x",
        "PKIT_AGENT_RUN": "1",
    }
    confined = {"pkit_folder": "/run/pkit", "temp": "/run/temp"}
    looking = _loaded("_looking_run", monkeypatch)
    for built in (
        runner.confined_environment(env, confined, "/opt/claude", None),
        looking.environment(env, "/opt/claude"),
    ):
        assert agents_pkit.RUN.prefix not in built["PATH"]
        assert agents_pkit.NO_CANDIDATES_ENV not in built


# --- the words two parts hold ---------------------------------------------------------------------


def test_the_resolver_and_the_runner_hold_one_warning(monkeypatch: pytest.MonkeyPatch) -> None:
    runner = _loaded("run-agent", monkeypatch)
    reach = _loaded("_agent_reach", monkeypatch)
    assert f"{runner.WARNING_PREFIX}{reach.WARNING}" == runner.AGENT_CATEGORY
    assert runner.AGENT_CATEGORY in runner.PASSING_WARNINGS


def test_the_adapter_and_the_backbone_hold_one_variable_and_one_folder(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runner = _loaded("run-agent", monkeypatch)
    asked = _loaded("_agent_candidates", monkeypatch)
    assert runner.NO_CANDIDATES == asked.NO_CANDIDATES_ENV == agents_pkit.NO_CANDIDATES_ENV
    assert agents_pkit.RUN.prefix == runner.RESOLVER_PKIT
