"""`pkit status` reads the project once: the text and the document say the same of it, and a
part that could not be read says "could not tell" in both, with the reason."""

from __future__ import annotations

import os
import re
import shutil
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from packaging.version import Version

from project_kit import install, router, status_backbone, status_deployed, status_reading
from project_kit.acting_account import OFFLINE_VARIABLE
from project_kit.manifest import read_backbone_manifest
from project_kit.status_part import PartName
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.backbone_documents import JSON_OPTION, document_of, invoke

MANIFEST = ".pkit/manifest.yaml"
CONFIGURATION = ".pkit/project/config.yaml"
OVERLAY = ".pkit/agents/project/overlay.yaml"
CAPABILITY = "software-analysis"
PACKAGE = f".pkit/capabilities/{CAPABILITY}/package.yaml"
TELL = "could not tell"
BROKEN = "broken: [\n"


@pytest.fixture(autouse=True)
def own_machine(
    monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory
) -> list[int]:
    """No personal skills, no offline marker, and a release source that says no release:
    the list holds one entry for each look a test made."""
    looks: list[int] = []
    home = tmp_path_factory.mktemp("home")
    monkeypatch.setattr(status_deployed, "personal_skills_folder", lambda: home / "skills")
    monkeypatch.setattr(status_backbone, "latest_release", lambda: looks.append(1))
    monkeypatch.delenv(OFFLINE_VARIABLE, raising=False)
    monkeypatch.setenv("PKIT_SOURCE_BIN", "/fake/pkit")
    return looks


@pytest.fixture
def repo(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    return make_adopter_repo(capabilities=(CAPABILITY,))


@pytest.fixture
def unreadable() -> Iterator[Callable[[Path], None]]:
    """Take every permission from a path, given back when the test ends."""
    if os.geteuid() == 0:
        pytest.skip("root reads what has no permission")
    taken: list[tuple[Path, int]] = []

    def take(path: Path) -> None:
        taken.append((path, path.stat().st_mode))
        path.chmod(0)

    yield take
    for path, mode in taken:
        path.chmod(mode)


def _text(*options: str) -> str:
    result = invoke("status", *options)
    assert result.exit_code == 0, result.output
    return result.output


def _document(*options: str) -> dict[str, Any]:
    result = invoke("status", JSON_OPTION, *options)
    assert result.exit_code == 0, result.output
    return document_of(result)


def _write(root: Path, rel: str, text: str) -> None:
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text, encoding="utf-8")


def _section(text: str, heading: str) -> str:
    return text.split(f"\n  {heading}\n", 1)[1].split("\n\n", 1)[0]


def _told_of(document: dict[str, Any], part: PartName) -> list[str]:
    return [u["reason"] for u in document["could_not_tell"] if u["part"] == part.value]


def _source_without(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A copy of the parts of the running pkit's tree that status reads."""
    source = tmp_path_factory.mktemp("source")
    shipped = install.find_source_kit()
    shutil.copy(shipped / "VERSION", source / "VERSION")
    shutil.copytree(
        shipped / "capabilities" / CAPABILITY,
        source / "capabilities" / CAPABILITY,
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    return source


# --- each part that could not be read ----------------------------------------------------


@pytest.mark.parametrize(
    ("broken", "heading", "part", "reason"),
    [
        (MANIFEST, "Capabilities", PartName.INSTALLED, f"{MANIFEST} does not read"),
        (MANIFEST, "Adapter: claude-code", PartName.AGENTS, "which definition is each agent"),
        (MANIFEST, "Adapter: claude-code", PartName.RULES_INDEX, f"{MANIFEST} does not read"),
        (MANIFEST, "Friction", PartName.FRICTION, f"{MANIFEST} does not read"),
        (MANIFEST, "Connections", PartName.CONNECTIONS, f"{MANIFEST} does not read"),
        (PACKAGE, "Capabilities", PartName.INSTALLED, f"the package.yaml of {CAPABILITY}"),
        (PACKAGE, "Connections", PartName.CONNECTIONS, f"the package.yaml of {CAPABILITY}"),
        (".claude/settings.json", "Adapter: claude-code", PartName.SETTINGS, "does not read"),
        (CONFIGURATION, "Capabilities", PartName.SUGGESTIONS, f"{CONFIGURATION} does not read"),
        (CONFIGURATION, "Documentation", PartName.DOCUMENTATION, f"{CONFIGURATION} does not read"),
        (CONFIGURATION, "Friction", PartName.FRICTION, f"{CONFIGURATION} does not read"),
        (CONFIGURATION, "Rule sets", PartName.RULE_SETS, f"{CONFIGURATION} does not read"),
        (CONFIGURATION, "Connections", PartName.CONNECTIONS, f"{CONFIGURATION} does not read"),
        (CONFIGURATION, "Data points", PartName.DATA_POINTS, f"{CONFIGURATION} does not read"),
        (OVERLAY, "Documentation", PartName.DOCUMENTATION, "the recorded locations"),
        (OVERLAY, "Decisions", PartName.DECISIONS, "which folder holds the ADR records"),
        (OVERLAY, "Agents", PartName.AGENT_DEFINITIONS, "what the agents read of the overlay"),
    ],
)
def test_a_part_whose_file_does_not_parse_says_so_in_both_forms(
    repo: AdopterRepo, broken: str, heading: str, part: PartName, reason: str
) -> None:
    if part is PartName.AGENTS:
        _write(repo.root, ".claude/agents/mine.md", "---\n# managed-by: project-kit\n---\n")
    if part is PartName.RULES_INDEX:
        _write(repo.root, ".pkit/rules/capabilities.md", "marker\n@../capabilities/x/rules.md\n")
    _write(repo.root, broken, BROKEN)

    lines = [line for line in _section(_text(), heading).splitlines() if TELL in line]
    assert any(reason in line for line in lines), lines

    assert any(reason in told for told in _told_of(_document(), part))


@pytest.mark.parametrize(
    ("folder", "heading", "part"),
    [
        (".claude/skills", "Adapter: claude-code", PartName.SKILLS),
        (".pkit/decisions/core", "Decisions", PartName.DECISIONS),
        (".pkit/skills/core", "Skills", PartName.SKILL_DEFINITIONS),
    ],
)
def test_a_folder_that_cannot_be_read_is_never_counted_as_empty(
    repo: AdopterRepo,
    unreadable: Callable[[Path], None],
    folder: str,
    heading: str,
    part: PartName,
) -> None:
    (repo.root / folder).mkdir(parents=True, exist_ok=True)
    unreadable(repo.root / folder)

    lines = [line for line in _section(_text(), heading).splitlines() if TELL in line]
    assert ["Permission denied" in line for line in lines] == [True]

    assert ["Permission denied" in told for told in _told_of(_document(), part)] == [True]


def test_a_broken_manifest_leaves_the_version_and_the_capabilities_untold(
    repo: AdopterRepo,
) -> None:
    _write(repo.root, MANIFEST, BROKEN)

    text = _text()
    assert re.search(rf"Backbone version: +{TELL}: {re.escape(MANIFEST)} does not read", text)
    assert re.search(rf"\n    installed +{TELL}: ", text)
    assert "(none)" not in text

    document = _document()
    unread = ("version", "pin", "upgrade_unfinished", "installed_capabilities")
    assert [document[key] for key in (*unread, "available_capabilities")] == [None] * 5
    assert _told_of(document, PartName.VERSION)


def test_a_project_with_no_manifest_does_not_say_that_nothing_is_installed(
    repo: AdopterRepo,
) -> None:
    (repo.root / MANIFEST).unlink()

    assert re.search(rf"\n    installed +{TELL}: no {re.escape(MANIFEST)}", _text())

    document = _document()
    assert document["installed_capabilities"] is None
    (finding,) = [f for f in document["findings"] if f["part"] == "version"]
    assert finding["commands"] == ["pkit upgrade"]


def test_one_capability_that_does_not_read_leaves_the_others_told(repo: AdopterRepo) -> None:
    _write(repo.root, PACKAGE, BROKEN)

    assert re.search(rf"\n    installed +{CAPABILITY}\n", _text())

    (capability,) = _document()["installed_capabilities"]
    assert capability["name"] == CAPABILITY
    assert capability["version"] is not None  # its manifest records it
    assert capability["purpose"] is None


def test_a_running_pkit_whose_own_files_do_not_read_never_reads_as_up_to_date(
    repo: AdopterRepo,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    source = _source_without(tmp_path_factory)
    (source / "VERSION").unlink()
    _write(source, f"capabilities/{CAPABILITY}/package.yaml", BROKEN)
    monkeypatch.setattr(status_reading, "find_source_kit", lambda: source)

    text = _text()
    (line,) = [line for line in text.splitlines() if "Backbone version:" in line]
    assert f"({TELL} whether it is up to date: the running pkit's version" in line
    assert f"the package.yaml of {CAPABILITY} does not read" in _section(text, "Capabilities")

    document = _document()
    assert document["version"] is not None
    for part in (PartName.VERSION, PartName.UPGRADE, PartName.AVAILABLE):
        assert _told_of(document, part), part


def test_a_pin_that_does_not_read_is_no_pin_left_out(
    repo: AdopterRepo, unreadable: Callable[[Path], None]
) -> None:
    router.write_version_pin(repo.root, "0.0.1")
    unreadable(router.pin_file_path(repo.root))

    (line,) = [line for line in _text().splitlines() if "Backbone version:" in line]
    assert f"({TELL} whether it is up to date: .pkit/version-pin does not read" in line

    (told,) = _told_of(_document(), PartName.VERSION)
    assert ".pkit/version-pin" in told


@pytest.fixture(params=["no manifest", "an empty version"])
def unrecorded(repo: AdopterRepo, request: pytest.FixtureRequest) -> AdopterRepo:
    """A project that records no version."""
    manifest = repo.root / MANIFEST
    if request.param == "no manifest":
        manifest.unlink()
    else:
        text = re.sub(r"backbone_version:.*", 'backbone_version: ""', manifest.read_text())
        manifest.write_text(text, encoding="utf-8")
    return repo


def test_a_project_that_records_no_version_still_tells_its_pin(unrecorded: AdopterRepo) -> None:
    router.write_version_pin(unrecorded.root, "9.9.9")

    document = _document()

    assert (document["version"], document["pin"]) == (None, "9.9.9")
    assert _told_of(document, PartName.VERSION) == []


def test_a_pin_that_does_not_read_is_said_where_no_version_is_recorded(
    unrecorded: AdopterRepo, unreadable: Callable[[Path], None]
) -> None:
    router.write_version_pin(unrecorded.root, "9.9.9")
    unreadable(router.pin_file_path(unrecorded.root))

    head = _text().split("Agent workspace:", 1)[0]
    assert "Backbone version:      unknown (" in head
    assert f"{TELL}: .pkit/version-pin does not read" in head

    document = _document()
    assert document["pin"] is None
    (told,) = _told_of(document, PartName.VERSION)
    assert ".pkit/version-pin" in told


def test_a_repository_git_does_not_read_is_not_said_to_be_none(repo: AdopterRepo) -> None:
    (repo.root / ".git" / "HEAD").write_text("nothing git reads\n", encoding="utf-8")

    (line,) = [line for line in _text().splitlines() if "Agent workspace:" in line]
    assert f"{TELL} whether git ignores .agent-workspace/" in line
    assert "not a git repository, nothing" not in line

    assert _told_of(_document(), PartName.WORKSPACE)


# --- a healthy project's text ------------------------------------------------------------

HEALTHY = """
project-kit status — how the methodology is wired in this project

  Project root:          <root>
  Source pkit:           /fake/pkit
  Source kit:            <source>
  Kit installed at:      .pkit/
  Backbone version:      <version>   (up to date)
  Agent workspace:       .agent-workspace/   (present, excluded from git)

  Adapter: claude-code
    settings.json      merged
    skills             1 deployed from core:
                         decision-author -> ../../../.pkit/skills/core/decision-author.md
    agents             1 deployed from core:
                         critic
    rules index        .pkit/rules/capabilities.md, including no capability's rules

  Capabilities
    available          <names>
    installed          (none)

  Documentation
    user root          docs/   (default)
    internal root      docs/   (default)
    inside root        1 recorded location(s) inside the internal root:
                         adr-records -> docs/architecture/decisions
    outside root       1 recorded location(s) outside the internal root:
                         architecture-docs -> README.md

  Friction
    mode               warning   (default)
    places             none declared

  Rule sets
    found              1 rule set(s), <count> rule(s)
    pins               none

  Connections
    roles              none named
    points             none defined

  Data points
    fillers            docs/pkit/fillers/   (0 file(s))
    points             none defined

  Decisions
    core               <count> records
    project            0 records

  Skills
    core               <count>
    project            0

  Agents
    core               <count>
    project            0

"""


def _healthy(make_adopter_repo: MakeAdopterRepo) -> tuple[Path, str]:
    """A project with one skill and one agent deployed, and the version it records."""
    root = make_adopter_repo().root
    deployed = root / ".claude" / "skills" / "decision-author"
    deployed.mkdir(parents=True, exist_ok=True)
    (deployed / "SKILL.md").symlink_to("../../../.pkit/skills/core/decision-author.md")
    shipped = (root / ".pkit" / "agents" / "core" / "critic.md").read_text(encoding="utf-8")
    marked = shipped.replace("---\n", "---\n# managed-by: project-kit\n# overlay-values: {}\n", 1)
    _write(root, ".claude/agents/critic.md", marked)
    _write(root, ".claude/settings.json", "{}\n")
    _write(root, ".pkit/rules/capabilities.md", "<!-- generated -->\n")
    manifest = read_backbone_manifest(root)
    assert manifest is not None
    return root, manifest.backbone_version


def test_a_healthy_projects_text_is_as_it_was(make_adopter_repo: MakeAdopterRepo) -> None:
    """Every line of the text, but what pkit ships of it: its names and its counts."""
    root, version = _healthy(make_adopter_repo)

    text = _text()

    text = text.replace(str(root), "<root>").replace(str(install.find_source_kit()), "<source>")
    text = text.replace(f" {version} ", " <version> ")
    text = re.sub(r"(\n    available +)\S.*", r"\1<names>", text)
    text = re.sub(r"(\n    core +)\d+", r"\1<count>", text)
    text = re.sub(r"\d+ rule\(s\)", "<count> rule(s)", text)
    assert text == HEALTHY


def test_a_healthy_projects_document_holds_the_same_and_finds_nothing(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    root, version = _healthy(make_adopter_repo)

    document = _document()

    assert document["project_root"] == str(root)
    assert (document["version"], document["pin"]) == (version, None)
    assert document["installed_capabilities"] == []
    assert (document["findings"], document["could_not_tell"]) == ([], [])


# --- what the document holds --------------------------------------------------------------


def test_the_document_tells_the_installed_capabilities_from_those_to_install(
    repo: AdopterRepo,
) -> None:
    document = _document()

    (held,) = document["installed_capabilities"]
    assert (held["name"], held["origin"], held["source"]) == (CAPABILITY, "kit-shipped", None)
    assert held["version"] and held["purpose"]
    names = [capability["name"] for capability in document["available_capabilities"]]
    assert names and CAPABILITY not in names


def test_each_finding_is_a_sentence_with_the_command_that_mends_it(repo: AdopterRepo) -> None:
    manifest = repo.root / MANIFEST
    text = re.sub(r"backbone_version:.*", "backbone_version: 0.1.0", manifest.read_text())
    manifest.write_text(text, encoding="utf-8")
    shutil.rmtree(repo.root / ".agent-workspace")
    (repo.root / ".claude" / "settings.json").unlink(missing_ok=True)

    found = {(f["part"], *f["commands"]) for f in _document()["findings"]}

    assert {
        ("version", "pkit upgrade"),
        ("upgrade", "pkit upgrade"),
        ("workspace", "pkit sync"),
        ("settings", "pkit sync"),
    } <= found


# --- the look for a newer release ---------------------------------------------------------


def _pin(root: Path) -> None:
    manifest = read_backbone_manifest(root)
    assert manifest is not None
    router.write_version_pin(root, manifest.backbone_version)


def test_a_newer_release_is_looked_up_only_where_the_option_asks(
    repo: AdopterRepo, own_machine: list[int], monkeypatch: pytest.MonkeyPatch
) -> None:
    _text()
    _pin(repo.root)
    assert "latest_release" not in _document()  # nor at a pin, whose text makes the look
    assert own_machine == []

    monkeypatch.setattr(status_backbone, "latest_release", lambda: Version("999.0.0"))
    assert "v999.0.0   (newer than this project's" in _text("--check-release")
    latest = _document("--check-release")["latest_release"]
    assert latest == {"checked": True, "version": "999.0.0", "newer": True, "reason": None}


def test_a_look_that_failed_says_not_checked(repo: AdopterRepo, own_machine: list[int]) -> None:
    _pin(repo.root)

    text = _text("--check-release")
    (line,) = [line for line in text.splitlines() if "Latest release:" in line]
    assert line.split(":", 1)[1].strip().startswith("not checked: ")
    assert "up to date" not in text
    assert own_machine == [1]  # one look, for the backbone line and this one

    latest = _document("--check-release")["latest_release"]
    assert (latest["checked"], latest["version"], latest["newer"]) == (False, None, None)
    assert latest["reason"]


def test_a_broken_manifest_still_says_which_release_is_the_latest(
    repo: AdopterRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write(repo.root, MANIFEST, BROKEN)
    monkeypatch.setattr(status_backbone, "latest_release", lambda: Version("999.0.0"))

    latest = _document("--check-release")["latest_release"]
    assert (latest["version"], latest["newer"]) == ("999.0.0", None)
