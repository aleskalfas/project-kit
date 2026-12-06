"""The traced run and the map it makes (`tests/reach/`, ADR-114 point 2).

- **A traced run of a small suite** records, for each test, the files it read, the
  code it ran, the paths it looked for, the folders it listed, what a Python process
  it started did, the folder a program the trace does not follow was started in, and
  what a fixture of a wider scope did once, charged to every test that asks for it.
  A Python process started without the recorder makes its test reach everything.
- **The map** is built only from a whole run: every part passed, and every process of
  the test runner wrote its final records. What runs the whole suite is left out of
  it, a compiled module stands for its source, and a capability's script handed to a
  program the trace does not follow reaches its capability's whole folder.
- **The plugin** records only in a traced run.

The small suite runs in a pytest of its own, as the traced workflow runs it.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from scripts.suite_selection.reach_map import ReachMap

from tests.adopter_repo import sign_nothing
from tests.reach import __main__ as reach_command
from tests.reach import build

REPO = Path(__file__).resolve().parents[1]

SUITE = """
import os
import subprocess
import sys
from pathlib import Path

import pytest

import helper

ROOT = Path(__file__).parent


@pytest.fixture(scope="module")
def shared():
    return (ROOT / "data" / "shared.txt").read_text()


def test_reads():
    (ROOT / "data" / "a.txt").read_text()


def test_runs():
    helper.work()


def test_lists():
    os.listdir(ROOT / "pages")


def test_looks():
    assert not (ROOT / "data" / "missing.txt").exists()


def test_child():
    code = "open('data/b.txt').read()"
    subprocess.run([sys.executable, "-c", code], cwd=ROOT, check=True)


def test_shell():
    subprocess.run(["sh", "-c", "true"], cwd=ROOT / "tool", check=True)


def test_shared(shared):
    pass


def test_lost():
    env = {"PATH": os.environ["PATH"]}
    subprocess.run([sys.executable, "-c", "pass"], env=env, check=True)
"""

HELPER = """
def work():
    return 1
"""

FILES = {
    "test_tiny.py": SUITE,
    "helper.py": HELPER,
    "pytest.ini": "[pytest]\n",
    "data/a.txt": "a",
    "data/b.txt": "b",
    "data/shared.txt": "shared",
    "pages/one.md": "one",
    "tool/run.sh": "true",
}


def _t(name: str) -> str:
    return f"test_tiny.py::test_{name}"


@pytest.fixture(scope="module")
def traced(tmp_path_factory: pytest.TempPathFactory) -> ReachMap:
    """The map of the small suite, from a traced run of it."""
    root = tmp_path_factory.mktemp("traced") / "repo"
    for path, text in FILES.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    sign_nothing(root)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    records = root.parent / "records"
    records.mkdir()
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("PYTEST_", "PKIT_REACH_")) and k != "PYTHONPATH"
    }
    env["PYTHONPATH"] = str(REPO)
    done = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "tests.reach.plugin",
            "-p",
            "no:cacheprovider",
        ],
        cwd=root,
        env=reach_command.traced_environment(env, records, root),
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert done.returncode == 0, done.stdout + done.stderr
    return build.build(build.read_records([records]), build.Tree.of(root), "0" * 40)


def test_every_test_of_the_suite_is_in_the_map(traced: ReachMap) -> None:
    names = ("reads", "runs", "lists", "looks", "child", "shell", "shared", "lost")
    assert sorted(traced.tests) == sorted(_t(n) for n in names)


def test_a_file_a_test_read_is_reached_by_it_alone(traced: ReachMap) -> None:
    assert _t("reads") in traced.reaching("data/a.txt")
    assert traced.reaching("data/a.txt") - traced.everything() == {_t("reads")}


def test_code_a_test_ran_is_reached_by_it_and_its_module_s_imports_by_every_test(
    traced: ReachMap,
) -> None:
    assert _t("runs") in traced.reaching("helper.py")
    # The module imports the helper as it is collected, so every test of it reaches it.
    assert set(traced.tests) <= traced.reaching("helper.py")


def test_a_folder_a_test_listed_places_a_file_added_in_it(traced: ReachMap) -> None:
    assert _t("lists") in traced.placing("pages/two.md")
    assert _t("reads") not in traced.placing("pages/two.md")


def test_a_path_a_test_looked_for_places_a_file_added_there(traced: ReachMap) -> None:
    assert _t("looks") in traced.placing("data/missing.txt")


def test_what_a_python_process_a_test_started_did_is_the_test_s(traced: ReachMap) -> None:
    assert _t("child") in traced.reaching("data/b.txt")


def test_the_folder_a_program_the_trace_does_not_follow_ran_in_is_reached_whole(
    traced: ReachMap,
) -> None:
    assert _t("shell") in traced.reaching("tool/run.sh")
    assert _t("shell") in traced.placing("tool/new.sh")


def test_what_a_fixture_of_a_wider_scope_did_once_is_each_test_s_that_asks_for_it(
    traced: ReachMap,
) -> None:
    reached = traced.reaching("data/shared.txt") - traced.everything()
    assert reached == {_t("shared")}


def test_a_python_process_started_without_the_recorder_makes_its_test_reach_everything(
    traced: ReachMap,
) -> None:
    assert traced.everything() == {_t("lost")}


# --- building the map ---------------------------------------------------------------


def _write(folder: Path, name: str, document: dict[str, object]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(json.dumps(document), encoding="utf-8")


def test_a_process_of_the_test_runner_that_wrote_no_final_records_leaves_no_map(
    tmp_path: Path,
) -> None:
    _write(tmp_path, "start-1.json", {"key": "1", "context": "", "spawn": ""})
    _write(tmp_path, "rec-1-1.json", {"key": "1", "final": False, "contexts": {}})

    with pytest.raises(build.Incomplete):
        build.read_records([tmp_path])


def test_a_process_started_in_a_test_that_did_not_finish_loses_the_test(tmp_path: Path) -> None:
    _write(tmp_path, "start-1.json", {"key": "1", "context": "", "spawn": ""})
    _write(tmp_path, "rec-1-1.json", {"key": "1", "final": True, "contexts": {"t": ["test"]}})
    _write(tmp_path, "start-2.json", {"key": "2", "context": "t", "spawn": "s"})

    assert build.read_records([tmp_path]).lost == {"t"}


def test_a_spawn_that_never_said_it_started_loses_its_context(tmp_path: Path) -> None:
    _write(tmp_path, "start-1.json", {"key": "1", "context": "", "spawn": ""})
    items = {"t": ["test", "spawn:never"], "u": ["test", "spawn:s"]}
    _write(tmp_path, "rec-1-1.json", {"key": "1", "final": True, "contexts": items})
    _write(tmp_path, "start-2.json", {"key": "2", "context": "u", "spawn": "s"})
    _write(tmp_path, "rec-2-1.json", {"key": "2", "final": True, "contexts": {}})

    assert build.read_records([tmp_path]).lost == {"t"}


def test_a_group_keeps_sources_leaves_out_what_runs_everything_and_widens_a_handed_script() -> None:
    tree = build.Tree(
        frozenset(
            {
                "scripts/tool.py",
                "pyproject.toml",
                ".pkit/capabilities/cap/scripts/run.sh",
                "docs/page.md",
            }
        ),
        frozenset({"", "scripts", ".pkit", ".pkit/capabilities", ".pkit/capabilities/cap", "docs"}),
    )
    items = [
        "run:scripts/__pycache__/tool.cpython-313.pyc",
        "read:pyproject.toml",
        "hand:.pkit/capabilities/cap/scripts/run.sh",
        "read:docs/missing.md",
        "list:docs",
        "list:not-tracked",
    ]

    found = build.group(items, tree, lost=False)

    # The shell script and the manifest run everything, so the map need not hold them.
    assert found.files == {"scripts/tool.py"}
    assert found.trees == {".pkit/capabilities/cap"}
    assert found.looked == {"docs/missing.md"}
    assert found.folders == {"docs"}
    assert not found.everything


def test_a_map_is_written_only_from_every_part_of_a_run_that_passed(tmp_path: Path) -> None:
    passed, failed = tmp_path / "passed", tmp_path / "failed"
    _write(passed, reach_command.PART, {"exit": 0, "passed": True})
    _write(failed, reach_command.PART, {"exit": 1, "passed": False})
    out = tmp_path / "map.json.gz"

    with pytest.raises(build.Incomplete):
        reach_command.write_map([passed, failed], 2, out)
    with pytest.raises(build.Incomplete):
        reach_command.write_map([passed], 2, out)
    assert not out.exists()


def test_the_plugin_records_only_in_a_traced_run(tmp_path: Path) -> None:
    (tmp_path / "test_one.py").write_text("def test_one():\n    pass\n")
    (tmp_path / "pytest.ini").write_text("[pytest]\n")
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("PYTEST_", "PKIT_REACH_")) and k != "PYTHONPATH"
    }

    done = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-p",
            "tests.reach.plugin",
            "-p",
            "no:cacheprovider",
        ],
        cwd=tmp_path,
        env={**env, "PYTHONPATH": str(REPO)},
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )

    assert done.returncode == 4
    assert "python -m tests.reach run" in done.stderr
