"""The distribution carries no adopter-owned content (#813).

`pyproject.toml` bundles the methodology tree with `force-include`, and
hatchling's `exclude` cannot filter force-included paths. So the trees were
included wholesale, carrying each capability's adopter-owned `project/` subtree —
which seeded one project's state into every adopter (#811 / #812) and, because
some of that content is git-ignored, made the artifact depend on whatever
untracked state sat on the build machine.

`hatch_build.py` now rebuilds those force-includes file by file, asking
`.pkit/lifecycle/ownership.py`. These tests assert the *result* against the same
predicate, so the packaging manifest cannot drift from the rule again — which it
had already done once, since `ownership.py` knew a capability's `project/` tree
was adopter-owned while the packaging manifest did not.

Content, not shape: the bundle does carry an empty `.gitkeep` at each declared
adopter-tier directory, because `install.py` reads the bundle's shape to decide
whether to stub an adopter's `project/` tier and a per-file force-include ships
no directory whose every file was withheld. `test_adopter_tier_directories_are_represented`
and its neighbours pin that set and assert each marker byte-empty; ADR-033 D1
records the carve-out.
"""

from __future__ import annotations

import importlib.util
import re
import tarfile
import zipfile
from pathlib import Path

import pytest

from project_kit import agents_pkit, migrations

REPO_ROOT = Path(__file__).resolve().parents[1]
KIT = REPO_ROOT / ".pkit"
BUILD_CACHE_PARTS = {"__pycache__", ".pytest_cache"}


def _ownership():
    """Load the ownership module by path — it is methodology content, not a
    package, and the build hook loads it the same way."""
    spec = importlib.util.spec_from_file_location(
        "_ownership_under_test", KIT / "lifecycle" / "ownership.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def ownership():
    return _ownership()


# --- the predicate the hook and these tests share ---------------------------


@pytest.mark.parametrize(
    "rel,expected",
    [
        ("capabilities/project-management/project/config.yaml", True),
        ("capabilities/project-management/project/process/1.journal.jsonl", True),
        ("capabilities/project-management/project/adapter-overlays/claude-code.json", True),
        # A capability's manifest, the project's record of it (ADR-065 point 2).
        ("capabilities/project-management/project/manifest.yaml", True),
        # Kit-owned content inside the same capability still ships.
        ("capabilities/project-management/schemas/issue-types.yaml", False),
        ("capabilities/project-management/scripts/create-issue.py", False),
        # The template an adopter opts in with is kit-owned; the live copy is not.
        ("capabilities/project-management/adapters/claude-code/overlay.template.json", False),
        ("agents/project/overlay.yaml", True),
        ("agents/core/critic.md", False),
        ("rules/project.md", True),
        # The capabilities' rules index is rendered for each project (ADR-076 point 2).
        ("rules/capabilities.md", True),
        ("rules/core.md", False),
        ("decisions/project/PRJ-001-x.md", True),
        ("decisions/core/COR-001-x.md", False),
        ("scratchpad/active/note.md", True),
        ("scratchpad/README.md", False),
        ("manifest.yaml", True),
        ("VERSION", False),
    ],
)
def test_tier_predicate(ownership, rel: str, expected: bool) -> None:
    assert ownership.is_adopter_owned_by_tier(rel) is expected


def test_ownership_has_no_third_party_module_level_import() -> None:
    """The build hook loads this module in an isolated build environment with no
    third-party dependency installed, so a module-level third-party import fails
    the build outright — as `ruamel.yaml` did.

    Checked structurally rather than by grepping for `ruamel`: a textual search
    for one library name would pass while a future `import click` broke the
    build in precisely the way this test exists to prevent. Every module-level
    import must resolve to the standard library.
    """
    import ast
    import sys

    source = (KIT / "lifecycle" / "ownership.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    roots: list[str] = []
    for node in tree.body:  # module level only — nested imports are the point
        if isinstance(node, ast.Import):
            roots += [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots.append(node.module.split(".")[0])
    third_party = sorted(
        r for r in set(roots) if r not in sys.stdlib_module_names and r != "__future__"
    )
    assert not third_party, (
        f"module-level third-party import(s) would break the build hook: {third_party}"
    )


# --- the built artifact ------------------------------------------------------


@pytest.fixture(scope="module")
def built_wheel(tmp_path_factory) -> Path:
    """Build a real wheel. Skipped when no builder is available, rather than
    silently asserting nothing."""
    import shutil
    import subprocess

    uv = shutil.which("uv")
    if uv is None:
        pytest.skip("uv not available to build a wheel")
    out = tmp_path_factory.mktemp("wheel")
    proc = subprocess.run(
        [uv, "build", "--wheel", "--out-dir", str(out)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    if proc.returncode != 0:
        pytest.fail(f"wheel build failed:\n{proc.stdout}\n{proc.stderr}")
    wheels = list(out.glob("*.whl"))
    assert len(wheels) == 1, wheels
    return wheels[0]


def _kit_entries(wheel: Path) -> list[str]:
    names = zipfile.ZipFile(wheel).namelist()
    return [n.split("/_kit/", 1)[1] for n in names if "/_kit/" in n and not n.endswith("/")]


def test_no_adopter_owned_content_ships(ownership, built_wheel: Path) -> None:
    """The load-bearing assertion: the manifest cannot drift from the rule.

    The exception is narrow and deliberate, not a loophole: an **empty**
    `.gitkeep` may sit at an adopter-owned path, because the bundle has to carry
    the *existence* of those directories for `install.py` to stub them (see
    `test_adopter_tier_directories_are_represented`). It is layout, not adopter
    data — and `test_directory_markers_carry_no_content` asserts each such
    marker is byte-empty, so the carve-out cannot be used to smuggle anything.
    Any adopter-owned path with content, or any non-`.gitkeep` name, still
    fails here.
    """
    archive = zipfile.ZipFile(built_wheel)
    by_rel = {
        n.split("/_kit/", 1)[1]: n
        for n in archive.namelist()
        if "/_kit/" in n and not n.endswith("/")
    }
    offenders = sorted(
        rel
        for rel, name in by_rel.items()
        if ownership.is_adopter_owned_by_tier(rel)
        and not (Path(rel).name == ".gitkeep" and archive.read(name) == b"")
    )
    assert not offenders, (
        f"{len(offenders)} adopter-owned path(s) in the distribution: {offenders[:10]}"
    )


_CAPABILITY_RECORD = re.compile(r"capabilities/[^/]+/(project/)?manifest\.yaml")


def test_no_capability_carries_a_record_at_its_root_in_the_source() -> None:
    """A capability's record sits under its `project/`, which the bundle withholds
    (ADR-065 point 2). One at a capability's root would ship, and a refresh would copy
    it over an adopter's record."""
    at_root = sorted(
        str(path.relative_to(KIT)) for path in (KIT / "capabilities").glob("*/manifest.yaml")
    )
    assert not at_root, f"capability record(s) at a capability's root: {at_root}"


def test_no_capability_record_ships(built_wheel: Path) -> None:
    """The bundle ships no capability's record, project-management's included."""
    records = sorted(rel for rel in _kit_entries(built_wheel) if _CAPABILITY_RECORD.fullmatch(rel))
    assert not records, f"capability record(s) in the distribution: {records}"


def test_no_build_cache_ships(built_wheel: Path) -> None:
    """A per-file force-include bypasses `pyproject.toml`'s `exclude`, so the
    hook applies the patterns itself. Missing this shipped 87 `.pyc` files."""
    names = zipfile.ZipFile(built_wheel).namelist()
    cached = [
        n for n in names if BUILD_CACHE_PARTS & set(Path(n).parts) or n.endswith((".pyc", ".pyo"))
    ]
    assert not cached, f"build cache in the distribution: {cached[:10]}"


def test_kit_owned_content_still_ships(built_wheel: Path) -> None:
    """Guards the inverse failure: filtering that removes too much.

    A representative path from each filtered tree, so an over-broad predicate or
    a tree dropped from the hook's list fails loudly instead of shipping a
    hollow wheel.
    """
    entries = set(_kit_entries(built_wheel))
    # One representative per filtered tree, so a tree dropped from the hook's
    # list — or an over-broad predicate — fails loudly rather than shipping a
    # hollow wheel. Previously this covered 5 of the 11 trees.
    required = {
        "capabilities": "capabilities/project-management/schemas/issue-types.yaml",
        "agents": "agents/core/critic.md",
        "permissions": "permissions/decide.py",
        "adapters": "adapters/claude-code/deploy-skills.sh",
        "skills": "skills/core/decision-author.md",
        "rules": "rules/core.md",
        "schemas": "schemas/README.md",
        "cli": "cli/README.md",
        "process": "process/README.md",
        "lifecycle": "lifecycle/ownership.py",
        "migrations": "migrations/backbone/README.md",
        "rule-sets": "rule-sets/ops.md",
        # `decisions/core` is hook-filtered since #909 (a static directory
        # entry shipped untracked files); `VERSION` is a static single-file
        # entry — covered so a change to the static list is caught here too.
        "decisions": "decisions/core/COR-001-content-mechanisms.md",
        "VERSION": "VERSION",
    }
    missing = {tree: rel for tree, rel in required.items() if rel not in entries}
    assert not missing, f"kit-owned content missing from the distribution: {missing}"


def test_every_kit_tree_is_accounted_for() -> None:
    """Closes the gap the split enumeration opens.

    The packaging surface now lives in two places — `pyproject.toml`'s static
    force-include list and `hatch_build.py`'s `FILTERED_TREES`. A newly added
    top-level `.pkit/` entry that lands in neither silently never ships. This
    asserts every one is deliberately handled: hook-filtered, statically
    included, or adopter-owned.
    """
    import tomllib

    hook_trees = set(
        re.findall(
            r'^\s*"(\w[\w-]*)",',
            (REPO_ROOT / "hatch_build.py").read_text(),
            re.MULTILINE,  # without this the pattern matches nothing at all
        )
    )
    pyproject = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text())
    static = pyproject["tool"]["hatch"]["build"]["targets"]["wheel"]["force-include"]
    static_tops = {Path(k).relative_to(".pkit").parts[0] for k in static if k.startswith(".pkit/")}

    # Deliberately not shipped, recorded here so they are decisions rather than
    # silent omissions — and so that anything NEW failing this test is a real
    # finding. Both predate this change (neither was in the old static list).
    #   release/   — maintainer release tooling; an adopter never runs it.
    #   README.md  — the tree's own index. Arguably SHOULD ship, since an
    #                adopter's `.pkit/` is otherwise unexplained; left as-is
    #                because adding it is a packaging change of its own.
    not_shipped = {"release", "README.md"}

    # Made while a command runs and ignored by git, so never content: another test, or a
    # deploy of this repository's own agents, may have left the folder standing.
    at_run_time = {Path(migrations.RUNNER_PARENT).name, Path(agents_pkit.PARENT).name}

    ownership = _ownership()
    unaccounted = []
    for entry in sorted(KIT.iterdir()):
        name = entry.name
        if name in at_run_time:
            continue
        if name in {"__pycache__", ".gitignore"} or name in not_shipped:
            continue
        if name in hook_trees or name in static_tops:
            continue
        if ownership.is_adopter_owned_by_tier(name):
            continue
        unaccounted.append(name)
    assert not unaccounted, (
        "top-level .pkit/ entries in neither the hook's FILTERED_TREES nor "
        f"pyproject's force-include, and not adopter-owned: {unaccounted}"
    )


# --- the two artifacts must agree ------------------------------------------


@pytest.fixture(scope="module")
def built_sdist(tmp_path_factory) -> Path:
    import shutil
    import subprocess

    uv = shutil.which("uv")
    if uv is None:
        pytest.skip("uv not available to build an sdist")
    out = tmp_path_factory.mktemp("sdist")
    proc = subprocess.run(
        [uv, "build", "--sdist", "--out-dir", str(out)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=600,
    )
    if proc.returncode != 0:
        pytest.fail(f"sdist build failed:\n{proc.stdout}\n{proc.stderr}")
    archives = list(out.glob("*.tar.gz"))
    assert len(archives) == 1, archives
    return archives[0]


def _declared_markers() -> list[str]:
    """`ADOPTER_TIER_MARKERS` from `hatch_build.py`.

    Handles the ANNOTATED assignment form (`x: tuple[...] = (...)`), which is
    `ast.AnnAssign` rather than `ast.Assign` — an earlier version of this helper
    walked only `Assign` and found nothing, reporting the tuple as missing.
    """
    import ast

    tree = ast.parse((REPO_ROOT / "hatch_build.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            target_names = [getattr(t, "id", "") for t in node.targets]
        elif isinstance(node, ast.AnnAssign):
            target_names = [getattr(node.target, "id", "")]
        else:
            continue
        if "ADOPTER_TIER_MARKERS" in target_names and isinstance(node.value, ast.Tuple):
            return [
                e.value
                for e in node.value.elts
                if isinstance(e, ast.Constant) and isinstance(e.value, str)
            ]
    return []


def _sdist_kit_entries(sdist: Path) -> set[str]:
    with tarfile.open(sdist) as archive:
        return {
            name.split("/.pkit/", 1)[1]
            for name in archive.getnames()
            if "/.pkit/" in name and archive.getmember(name).isfile()
        }


def test_no_adopter_owned_path_ships_in_the_sdist(ownership, built_sdist: Path) -> None:
    """The wheel and the sdist filter by different mechanisms — the ownership
    predicate and the `withhold` globs — kept apart by choice so each checks
    the other. Both must reach the same answer, and only the wheel had artifact
    coverage before."""
    offenders = sorted(
        rel for rel in _sdist_kit_entries(built_sdist) if ownership.is_adopter_owned_by_tier(rel)
    )
    assert not offenders, f"adopter-owned path(s) in the sdist: {offenders[:10]}"


def test_wheel_and_sdist_agree_on_kit_content(built_wheel: Path, built_sdist: Path) -> None:
    """The assertion a predicate-based test cannot make.

    `test_no_adopter_owned_content_ships` checks each artifact against the same
    predicate, so a HOLE in that predicate is invisible to it — both artifacts
    would agree with the rule and with each other's error. Comparing the two
    artifacts uses each FILTER as an independent oracle for the other.

    Independent in filter, shared in enumeration. Since #909 both targets list
    `.pkit/` through the same hook code (`_tracked_paths` / `_shippable_files`),
    so an enumeration defect — a file wrongly included or dropped before any
    filter runs — lands in both artifacts identically and this comparison
    cannot see it. `test_untracked_file_ships_in_no_artifact` is the external
    check on enumeration.

    That is not hypothetical: the predicate originally matched `project/` only
    at depths 1 and 2, missing `adapters/<harness>/settings/project/`, so the
    wheel shipped this project's own permission allow-list while the sdist's
    `**/project` glob excluded it. The per-artifact tests both passed.
    """
    wheel_only = _kit_entries(built_wheel)
    sdist_only = _sdist_kit_entries(built_sdist)
    # Deliberate asymmetry: the sdist is the source tree and carries entries the
    # wheel never bundles (see the non-shipper set in the completeness test).
    known_sdist_only = {"README.md", "release/README.md"}
    # The wheel carries empty directory markers; the sdist does not, because
    # its `**/project` glob prunes those paths outright. A wheel built FROM the
    # sdist still gets them: the marker set is DECLARED in `hatch_build.py`
    # (`ADOPTER_TIER_MARKERS`) rather than discovered from the filesystem, and
    # the code travels in both artifacts.
    #
    # An earlier revision of this comment claimed the sdist "regenerates the
    # markers through the same hook" because the hook walked withheld files.
    # That was false — the sdist has no adopter-owned files to withhold, so a
    # wheel built from it emitted NO markers and the scaffolding regression
    # returned. The false claim was licensing this very subtraction, hiding the
    # difference that would have exposed it.
    wheel_markers = {e for e in wheel_only if Path(e).name == ".gitkeep"}
    in_wheel_not_sdist = sorted(set(wheel_only) - sdist_only - wheel_markers)
    in_sdist_not_wheel = sorted(sdist_only - set(wheel_only) - known_sdist_only)
    assert not in_wheel_not_sdist, f"in the wheel but not the sdist: {in_wheel_not_sdist[:10]}"
    assert not in_sdist_not_wheel, f"in the sdist but not the wheel: {in_sdist_not_wheel[:10]}"


def test_adopter_tier_directories_are_represented(ownership, built_wheel: Path) -> None:
    """`install.py` reads the bundle's SHAPE, so withheld content must not take
    the directory with it.

    The area install path stubs an adopter's `project/` tier only when the
    source bundle has that directory — `if (src / "project").is_dir()` — using
    the bundle's shape as a proxy for "does this area have a project tier?".

    A per-file force-include ships only files, so a directory whose every file
    was withheld vanished from the bundle and the official install silently
    stopped creating that scaffolding. The file-level assertions could not see
    it: every *file* was correctly present or correctly absent. The hook now
    ships an empty structural marker per fully-withheld directory.

    Scoped to the trees the hook filters. `decisions/project` and `.pkit/project`
    are absent from the bundle and always were (`decisions` is statically
    included as `core` + `README.md` only), so they are not asserted here.
    """
    entries = _kit_entries(built_wheel)
    # Derived from the declaration rather than hardcoded, so removing an entry
    # from `ADOPTER_TIER_MARKERS` fails HERE too. Previously this listed the
    # three depth-1 tiers by hand, so deleting the depth-3 adapter-settings
    # entry — which `install.py` also gates on — would have passed both this
    # test and the completeness test, silently restoring the regression.
    expected = _declared_markers()
    assert expected, "ADOPTER_TIER_MARKERS not found"
    missing = [d for d in expected if not any(e.startswith(d + "/") for e in entries)]
    assert not missing, (
        "adopter-tier directories absent from the bundle, so install.py will "
        f"not stub them: {missing}"
    )


def test_directory_markers_carry_no_content(ownership, built_wheel: Path) -> None:
    """The markers exist to preserve layout, not to smuggle adopter data."""
    archive = zipfile.ZipFile(built_wheel)
    for name in archive.namelist():
        if "/_kit/" not in name or not name.endswith(".gitkeep"):
            continue
        rel = name.split("/_kit/", 1)[1]
        if ownership.is_adopter_owned_by_tier(rel):
            assert archive.read(name) == b"", f"marker is not empty: {rel}"


def test_marker_set_is_a_function_of_tracked_state(ownership, built_wheel: Path) -> None:
    """Directory markers must not materialise from build-machine state.

    The first version of the marker logic collected the parent of every
    *withheld* file, and withheld files include git-ignored ones — so a marker
    appeared for `project/process/issue-lifecycle/` purely because untracked
    journals sat there. Two builds of one commit then differed (419 vs 418
    entries from a clean clone), breaking the reproducibility obligation
    ADR-033 records.

    Asserted structurally rather than by cloning: every shipped marker must sit
    at a `<tree>/project` path that carries **tracked** content, so the set
    cannot depend on what is lying around untracked. `git ls-files` is the
    oracle — the same question a clean clone answers, without the clone.
    """
    import subprocess

    # Only the markers this hook GENERATES — identified by sitting at an
    # adopter-owned path. The source tree also carries legitimate kit-owned
    # `.gitkeep` files (`agents/core/`, each capability's `agents/`, …) which
    # ship as ordinary content and are not this test's subject.
    declared = _declared_markers()
    markers = [
        rel
        for rel in _kit_entries(built_wheel)
        if Path(rel).name == ".gitkeep" and ownership.is_adopter_owned_by_tier(rel)
    ]
    assert markers, "expected directory markers; the scaffolding gate needs them"

    offenders = []
    for rel in markers:
        rel_dir = str(Path(rel).parent)
        # Must be one the code DECLARES. Stronger than a depth heuristic, which
        # wrongly rejected the legitimate depth-3 adapter-settings tier: a
        # marker outside the declared tuple means the logic went back to
        # discovering directories from the filesystem, which is what made the
        # artifact depend on untracked state.
        if rel_dir not in declared:
            offenders.append(f"{rel_dir} (not in ADOPTER_TIER_MARKERS)")
            continue
        tracked = subprocess.run(
            ["git", "ls-files", "--", f".pkit/{rel_dir}"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
        ).stdout.strip()
        if not tracked:
            offenders.append(f"{rel_dir} (no tracked content — marker is state-dependent)")
    assert not offenders, f"marker set is not a function of tracked state: {offenders}"


def test_declared_marker_set_matches_the_source_tree() -> None:
    """`ADOPTER_TIER_MARKERS` is declared in code so both build paths agree; this
    keeps the declaration honest against the tree it describes.

    Declared rather than discovered because the sdist prunes `**/project`, so a
    wheel built FROM an sdist — what `pip install` does with a source
    distribution — would discover nothing and silently drop the scaffolding
    markers. Verified: before this, the source-built wheel carried three markers
    and the sdist-built wheel carried none.
    """
    declared = _declared_markers()
    assert declared, "ADOPTER_TIER_MARKERS not found in hatch_build.py"

    fictional = [d for d in declared if not (KIT / d).is_dir()]
    assert not fictional, f"declared marker dirs that do not exist: {fictional}"

    # Every depth-1 `<tree>/project` under a filtered tree must be declared, so
    # a newly added adopter tier cannot be silently omitted.
    hook_trees = re.findall(
        r'^\s*"(\w[\w-]*)",',
        (REPO_ROOT / "hatch_build.py").read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    # Independent oracle: walk the SOURCE TREE for `project/` directories under
    # a filtered tree, at ANY depth. Deriving the expectation from `declared`
    # would be circular — deleting an entry would remove it from both sides and
    # the test would pass, which is exactly what an earlier version did.
    found = set()
    for tree in set(hook_trees):
        base = KIT / tree
        if not base.is_dir():
            continue
        for d in base.rglob("project"):
            if not d.is_dir() or "__pycache__" in d.parts:
                continue
            rel = d.relative_to(KIT).as_posix()
            # A CAPABILITY's project/ needs no marker: `_copy_capability_tree`
            # stubs it unconditionally (`project_dir.mkdir(parents=True,
            # exist_ok=True)`) rather than gating on the source bundle having
            # it. Only the paths an installer READS the bundle's shape for need
            # to be declared, and conflating the two would demand a marker that
            # serves nothing.
            if rel.startswith("capabilities/"):
                continue
            found.add(rel)
    undeclared = sorted(found - set(declared))
    assert not undeclared, (
        "adopter tiers present in the source tree but not declared, so the "
        f"bundle will not carry them and install.py will not stub them: {undeclared}"
    )


# --- tracked state, not the filesystem (#909) --------------------------------
#
# A tier filter says nothing about files git does not know. The walk took every
# file it found, so an untracked, non-ignored file in a local checkout — an
# editor backup, a `.DS_Store` — shipped in both artifacts, and the default
# `uv build` path (wheel built FROM the sdist) carried it through. These pin the
# two enumeration paths the hook now has: `git ls-files` in a work tree, and
# the tree as found when there is no `.git` (an unpacked sdist).


def _load_hook_module():
    """Import `hatch_build.py` by path, stubbing hatchling when it is absent.

    Hatchling lives only in the isolated build environment, not the dev venv.
    The functions under test do not touch it; only the hook class's base does,
    so a stand-in base class is enough to import the module.
    """
    import sys
    import types

    try:
        importlib.import_module("hatchling.builders.hooks.plugin.interface")
    except ImportError:
        stub = types.ModuleType("hatchling.builders.hooks.plugin.interface")

        class BuildHookInterface:  # pragma: no cover - never instantiated here
            pass

        stub.__dict__["BuildHookInterface"] = BuildHookInterface
        names = [
            "hatchling",
            "hatchling.builders",
            "hatchling.builders.hooks",
            "hatchling.builders.hooks.plugin",
        ]
        for name in names:
            sys.modules.setdefault(name, types.ModuleType(name))
        sys.modules[stub.__name__] = stub
    spec = importlib.util.spec_from_file_location(
        "_hatch_build_under_test", REPO_ROOT / "hatch_build.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def hook():
    return _load_hook_module()


def _git(cwd: Path, *args: str) -> None:
    import subprocess

    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def _seed_kit(root: Path) -> None:
    """A tracked file, an untracked stray, an ignored file and a build cache."""
    rules = root / ".pkit" / "rules"
    (rules / "__pycache__").mkdir(parents=True)
    (rules / "core.md").write_text("tracked\n")
    (rules / "core.md~").write_text("editor backup\n")
    (rules / "scratch.log").write_text("ignored\n")
    (rules / "__pycache__" / "x.cpython-311.pyc").write_bytes(b"")
    (root / ".gitignore").write_text("*.log\n")


def test_work_tree_enumerates_tracked_files_only(hook, tmp_path: Path) -> None:
    _seed_kit(tmp_path)
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", ".gitignore", ".pkit/rules/core.md")

    tracked = hook._tracked_paths(tmp_path)
    # Every tracked path, not only `.pkit/`'s: the package and the whole sdist
    # are enumerated from this set too (#930).
    assert tracked == {".gitignore", ".pkit/rules/core.md"}
    shipped = [
        p.relative_to(tmp_path).as_posix()
        for p in hook._shippable_files(tmp_path / ".pkit", root=tmp_path, tracked=tracked)
    ]
    # Neither the untracked backup nor the ignored log nor the cache.
    assert shipped == [".pkit/rules/core.md"]


def test_no_git_dir_walks_the_tree_as_found(hook, tmp_path: Path) -> None:
    """The unpacked-sdist path: no `.git`, so the tree IS the snapshot.

    Sound only because the sdist was assembled from tracked files — which
    `test_untracked_file_ships_in_no_artifact` asserts end to end.
    """
    _seed_kit(tmp_path)
    assert hook._tracked_paths(tmp_path) is None
    shipped = sorted(
        p.relative_to(tmp_path).as_posix()
        for p in hook._shippable_files(tmp_path / ".pkit", root=tmp_path, tracked=None)
    )
    assert shipped == [".pkit/rules/core.md", ".pkit/rules/core.md~", ".pkit/rules/scratch.log"]


def test_walk_skips_what_hatchlings_own_walk_never_shipped(hook, tmp_path: Path) -> None:
    """The hook now enumerates the whole sdist, not only `.pkit/` (#930), so in
    a `.git`-less tree its walk meets what hatchling's walk used to discard: a
    virtual environment, tool caches, a `.DS_Store`."""
    (tmp_path / "src" / "pkg").mkdir(parents=True)
    (tmp_path / "src" / "pkg" / "mod.py").write_text("")
    (tmp_path / "src" / "pkg" / ".DS_Store").write_bytes(b"")
    for cache in (".venv/lib", ".ruff_cache", ".mypy_cache", ".tox"):
        (tmp_path / cache).mkdir(parents=True)
        (tmp_path / cache / "junk.txt").write_text("")
    shipped = [
        p.relative_to(tmp_path).as_posix()
        for p in hook._shippable_files(tmp_path, root=tmp_path, tracked=None)
    ]
    assert shipped == ["src/pkg/mod.py"]


def test_an_ancestor_repository_is_not_consulted(hook, tmp_path: Path) -> None:
    """An sdist unpacked inside some other repository must not be filtered
    against that repository's index — which tracks none of its files, so the
    build would ship an empty bundle."""
    _git(tmp_path, "init", "-q")
    unpacked = tmp_path / "project_kit-0.0.0"
    _seed_kit(unpacked)
    assert hook._tracked_paths(unpacked) is None


def test_git_dir_without_git_fails_loudly(hook, tmp_path: Path, monkeypatch) -> None:
    """Falling back to the walk would silently restore the defect in exactly
    the place — a local checkout — where untracked files are likely."""
    _seed_kit(tmp_path)
    _git(tmp_path, "init", "-q")
    empty = tmp_path / "empty-path"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))
    with pytest.raises(RuntimeError, match="not on PATH"):
        hook._tracked_paths(tmp_path)


def test_git_failure_fails_loudly(hook, tmp_path: Path) -> None:
    _seed_kit(tmp_path)
    (tmp_path / ".git").write_text("gitdir: /nonexistent\n")
    with pytest.raises(RuntimeError, match="git ls-files"):
        hook._tracked_paths(tmp_path)


def test_dubious_ownership_names_the_remedy(hook, tmp_path: Path, monkeypatch) -> None:
    """A checkout owned by another uid (CI container, Docker volume mount,
    `sudo pip install`) makes git refuse with exit 128. Still fatal, but the
    message must say why and give the `safe.directory` remedy."""
    import subprocess

    (tmp_path / ".git").mkdir()
    stderr = (
        f"fatal: detected dubious ownership in repository at '{tmp_path}'\n"
        "To add an exception for this directory, call:\n"
    ).encode()

    def refuse(args, **_kwargs):
        return subprocess.CompletedProcess(args, 128, stdout=b"", stderr=stderr)

    monkeypatch.setattr(hook.subprocess, "run", refuse)
    with pytest.raises(RuntimeError) as excinfo:
        hook._tracked_paths(tmp_path)
    message = str(excinfo.value)
    assert "different user" in message
    assert f"git config --global --add safe.directory {tmp_path}" in message


def test_tree_without_git_or_sdist_metadata_warns(hook, tmp_path: Path) -> None:
    """A Docker context that dropped `.git`, a vendored copy, a `cp -r`: the walk
    may ship untracked files, so the build says so — but builds, since a
    `git archive` tarball looks the same and is legitimate."""
    _seed_kit(tmp_path)
    warning = hook._untracked_source_warning(tmp_path)
    assert warning is not None
    assert "Untracked files" in warning
    assert "git work tree or an sdist" in warning


def test_unpacked_sdist_and_work_tree_build_quietly(hook, tmp_path: Path) -> None:
    sdist = tmp_path / "sdist"
    _seed_kit(sdist)
    (sdist / "PKG-INFO").write_text("Metadata-Version: 2.4\n")
    assert hook._untracked_source_warning(sdist) is None

    work_tree = tmp_path / "work-tree"
    _seed_kit(work_tree)
    _git(work_tree, "init", "-q")
    assert hook._untracked_source_warning(work_tree) is None


def test_unknown_wheel_version_fails_loudly(hook) -> None:
    """Only `standard` gets the package's files and `editable` a `.pth`; a third
    wheel mode would get neither and build with no package, reporting success.
    Called unbound with a bare `self`: the refusal comes before anything that
    touches the hook instance or the tree."""
    with pytest.raises(RuntimeError, match="unknown wheel build version 'frozen'"):
        hook.CapabilityBoundaryHook._initialize_wheel(object(), "frozen", None, {})
    for version in ("standard", "editable"):
        hook._check_wheel_version(version)


@pytest.fixture(scope="module")
def stray_builds(tmp_path_factory) -> dict[str, Path]:
    """Build every artifact from a copy of this tree carrying an untracked file.

    Hermetic: the tracked files (with their working-tree content, so the code
    under test is what builds) are copied into a fresh repository and staged,
    and the strays are added there — never in the real checkout. Two builds:
    `uv build`, which makes the sdist and then the wheel FROM it (the default
    path, and the one with no `.git`), and `uv build --wheel` straight from the
    work tree.
    """
    import shutil
    import subprocess

    uv = shutil.which("uv")
    if uv is None:
        pytest.skip("uv not available to build")
    listing = subprocess.run(
        ["git", "ls-files", "-z"], cwd=REPO_ROOT, capture_output=True, check=True
    ).stdout.decode()
    copy = tmp_path_factory.mktemp("stray-src") / "project-kit"
    for rel in filter(None, listing.split("\0")):
        src = REPO_ROOT / rel
        if not src.is_file():  # deleted in the work tree but still indexed
            continue
        dest = copy / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest, follow_symlinks=False)
    _git(copy, "init", "-q")
    _git(copy, "add", "-A")
    for stray in STRAYS:
        (copy / stray).parent.mkdir(parents=True, exist_ok=True)
        (copy / stray).write_text("an untracked file the index never saw\n")

    out: dict[str, Path] = {"source": copy}
    for label, args in (("via-sdist", []), ("direct", ["--wheel"])):
        dest = tmp_path_factory.mktemp(label)
        proc = subprocess.run(
            [uv, "build", *args, "--out-dir", str(dest)],
            cwd=copy,
            capture_output=True,
            text=True,
            timeout=600,
        )
        if proc.returncode != 0:
            pytest.fail(f"{label} build failed:\n{proc.stdout}\n{proc.stderr}")
        out[f"{label}-wheel"] = next(dest.glob("*.whl"))
        if label == "via-sdist":
            out["sdist"] = next(dest.glob("*.tar.gz"))
    return out


# Untracked files the hermetic copy carries. Not only under `.pkit/` (#909): an
# untracked module in the package shipped as importable code, and anything else
# untracked shipped in the sdist, until both left hatchling's walk (#930). Each
# is non-ignored, so only the tracked-state enumeration keeps it out — except
# `LICENSE.orig`, which hatchling's default licence globs would pick up for the
# sdist and the wheel's `.dist-info` unless `license-files` is declared.
STRAYS: tuple[str, ...] = (
    ".pkit/rules/core.md.orig",
    "src/project_kit/stray_930.py",
    "docs/stray_930.md",
    "LICENSE.orig",
)
WHEEL_PACKAGE_ROOT = "src/"
WHEEL_METADATA_SUFFIX = ".dist-info"


def _sdist_entries(sdist: Path) -> set[str]:
    """Every file (or symlink) the sdist carries, relative to its top directory."""
    with tarfile.open(sdist) as archive:
        return {
            member.name.split("/", 1)[1]
            for member in archive.getmembers()
            if member.isfile() or member.issym()
        }


def _package_entries(wheel: Path) -> set[str]:
    """Every wheel entry outside its `.dist-info` metadata directory."""
    with zipfile.ZipFile(wheel) as archive:
        return {
            name
            for name in archive.namelist()
            if not name.endswith("/") and not name.split("/", 1)[0].endswith(WHEEL_METADATA_SUFFIX)
        }


def _metadata_entries(wheel: Path) -> set[str]:
    """Every wheel entry inside its `.dist-info` metadata directory."""
    with zipfile.ZipFile(wheel) as archive:
        return {
            name
            for name in archive.namelist()
            if not name.endswith("/") and name.split("/", 1)[0].endswith(WHEEL_METADATA_SUFFIX)
        }


def _tracked(root: Path) -> set[str]:
    import subprocess

    listing = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True
    ).stdout.decode()
    return set(filter(None, listing.split("\0")))


def test_untracked_file_ships_in_no_artifact(stray_builds: dict[str, Path]) -> None:
    sdist = _sdist_entries(stray_builds["sdist"])
    for stray in STRAYS:
        assert stray not in sdist, f"{stray} in the sdist"
    wheel_paths = {
        stray.removeprefix(WHEEL_PACKAGE_ROOT).replace(".pkit/", "project_kit/_kit/", 1)
        for stray in STRAYS
    }
    for label in ("via-sdist-wheel", "direct-wheel"):
        shipped = _package_entries(stray_builds[label])
        assert not wheel_paths & shipped, f"stray in {label}: {wheel_paths & shipped}"
        # Licence files land under `.dist-info/licenses/<path>`, outside the
        # package entries above.
        metadata = _metadata_entries(stray_builds[label])
        leaked = {m for m in metadata for stray in STRAYS if m.endswith(f"/{stray}")}
        assert not leaked, f"stray in {label}'s metadata: {leaked}"


def test_the_declared_licence_ships_and_says_mit(stray_builds: dict[str, Path]) -> None:
    """Declaring `license-files` must not drop the tracked `LICENSE` itself, nor
    the MIT licence from the metadata."""
    wheel = stray_builds["direct-wheel"]
    metadata = _metadata_entries(wheel)
    licences = {m.split("/licenses/", 1)[1] for m in metadata if "/licenses/" in m}
    assert licences == {"LICENSE"}
    with zipfile.ZipFile(wheel) as archive:
        (meta,) = (m for m in metadata if m.endswith("/METADATA"))
        text = archive.read(meta).decode()
    assert "License-Expression: MIT" in text
    assert "LICENSE" in _sdist_entries(stray_builds["sdist"])


def test_sdist_is_the_tracked_tree(stray_builds: dict[str, Path]) -> None:
    """Outside `.pkit/`, whose withholding the tests above cover, the sdist is
    exactly the tracked files plus the `PKG-INFO` the backend writes — nothing
    untracked added, and nothing tracked lost to the walk being switched off."""
    tracked = {p for p in _tracked(stray_builds["source"]) if not p.startswith(".pkit/")}
    shipped = {p for p in _sdist_entries(stray_builds["sdist"]) if not p.startswith(".pkit/")}
    assert shipped == tracked | {"PKG-INFO"}


def test_wheel_package_is_the_tracked_package(stray_builds: dict[str, Path]) -> None:
    """The package half of the wheel is the tracked `src/project_kit`, file for
    file. The hook force-includes it, so a hole in that enumeration would ship
    a wheel missing a module rather than one carrying a stray."""
    tracked = {
        p.removeprefix(WHEEL_PACKAGE_ROOT)
        for p in _tracked(stray_builds["source"])
        if p.startswith(f"{WHEEL_PACKAGE_ROOT}project_kit/")
    }
    shipped = {
        p
        for p in _package_entries(stray_builds["direct-wheel"])
        if not p.startswith("project_kit/_kit/")
    }
    assert shipped == tracked


def test_both_wheel_build_paths_ship_the_same_package(
    stray_builds: dict[str, Path], built_wheel: Path
) -> None:
    """Direct from the work tree, via the sdist, and from this checkout (which
    may itself carry untracked files) — one tracked tree, one package, the
    methodology bundle included."""
    direct = _package_entries(stray_builds["direct-wheel"])
    assert direct == _package_entries(stray_builds["via-sdist-wheel"])
    assert direct == _package_entries(built_wheel)
