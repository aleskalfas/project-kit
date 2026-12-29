"""The traced run's two commands (ADR-114 point 2).

    python -m tests.reach run --out <records> [--allow-empty] -- <pytest arguments>

runs pytest with the recorder in every Python process and the plugin that names whose
work each is, writing the records into `<records>`, with `part.json`, which says
whether the part passed. pytest's exit 5, no tests collected, passes only with
`--allow-empty`, as the tests marked `serial` may be none. It exits as pytest did.

    python -m tests.reach map --records <records>... --parts <n> --out <map>

writes the map of the commit checked out from the records of its `<n>` parts, where
each of them passed (`build.py`). It exits 1, and writes nothing, where one did not,
or a part is missing, or the records are not whole.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from scripts.suite_selection import reach_map

from tests.reach import build
from tests.reach.plugin import SESSION

ROOT = Path(__file__).resolve().parents[2]
HOOK = Path(__file__).resolve().with_name("hook")
PART = "part.json"

#: pytest's exit codes the commands read.
PASSED, NO_TESTS = 0, 5


def traced_environment(env: Mapping[str, str], out: Path, root: Path = ROOT) -> dict[str, str]:
    """`env`, with the recorder in every Python process, writing into `out`."""
    path = [str(HOOK), *([env["PYTHONPATH"]] if env.get("PYTHONPATH") else [])]
    return {
        **env,
        "PYTHONPATH": os.pathsep.join(path),
        "PKIT_REACH_OUT": str(out.resolve()),
        "PKIT_REACH_ROOT": str(root),
        "PKIT_REACH_CONTEXT": SESSION,
    }


def run(out: Path, arguments: Sequence[str], allow_empty: bool, env: Mapping[str, str]) -> int:
    out.mkdir(parents=True, exist_ok=True)
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "tests.reach.plugin", *arguments],
        cwd=ROOT,
        env=traced_environment(env, out),
        check=False,
    )
    passed = done.returncode == PASSED or (allow_empty and done.returncode == NO_TESTS)
    (out / PART).write_text(
        json.dumps({"exit": done.returncode, "passed": passed}) + "\n", encoding="utf-8"
    )
    return done.returncode


def write_map(records: Sequence[Path], parts: int, out: Path, root: Path = ROOT) -> str:
    """Write the map from the records of `parts` parts that passed. Raises
    build.Incomplete where they are not a whole, passing run's."""
    passed = 0
    for folder in records:
        said = (
            json.loads((folder / PART).read_text(encoding="utf-8"))
            if (folder / PART).is_file()
            else {}
        )
        if not said.get("passed"):
            raise build.Incomplete(f"the part in {folder} did not pass, or did not say")
        passed += 1
    if passed != parts:
        raise build.Incomplete(f"{passed} parts passed, not the {parts} of the run")
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=True
    ).stdout.strip()
    reach = build.build(build.read_records(records), build.Tree.of(root), commit)
    reach_map.write(out, reach)
    return f"wrote the map of {commit[:12]}: {len(reach.tests)} tests, {len(reach.groups)} groups"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tests.reach", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    traced = commands.add_parser("run", help="run pytest traced")
    traced.add_argument("--out", type=Path, required=True)
    traced.add_argument("--allow-empty", action="store_true")
    traced.add_argument("arguments", nargs="*")
    mapped = commands.add_parser("map", help="write the map from the records")
    mapped.add_argument("--records", type=Path, nargs="+", required=True)
    mapped.add_argument("--parts", type=int, required=True)
    mapped.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "run":
        return run(args.out, args.arguments, args.allow_empty, os.environ)
    try:
        print(write_map(args.records, args.parts, args.out))
    except (build.Incomplete, OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"tests.reach map: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
