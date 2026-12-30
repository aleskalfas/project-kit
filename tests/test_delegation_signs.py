"""Each sign `pkit delegation levels` reads in a change, whether it holds the merge or
marks it, and what is no sign (ADR-126 point 5)."""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from project_kit.delegation import levels
from tests.adopter_repo import GitRepo
from tests.backbone_documents import invoke
from tests.delegation_project import (
    CONFIG,
    DESCRIBED,
    DESCRIPTION,
    LAND,
    MANIFEST,
    REPO_ROOT,
    SCHEMA,
    change_answered,
    copied,
    project,
    push,
    signs_found,
    signs_unread,
)

Files = Mapping[str, str | None]

OFF = LAND.replace("  tests:", "  stops: off\n  tests:")

WORKER = ".pkit/agents/project/worker.md"
OVERLAY = ".pkit/agents/project/overlay.yaml"
GRANTS = ".pkit/permissions/project/grants.yaml"
PROFILE = ".pkit/permissions/project/profiles/quiet.yaml"
RUNS = ".pkit/capabilities/house/permissions/runs.yaml"
SETTINGS = ".acme/settings.json"
RECORD = ".pkit/decisions/project/PRJ-001-one.md"
RULES = ".pkit/rule-sets/house.md"
HOUSE = ".pkit/capabilities/house/project/manifest.yaml"
REGISTRY = """\
components:
  - {kind: adapter, name: acme, manifest: .pkit/adapters/acme/project/manifest.yaml}
  - {kind: capability, name: house, manifest: .pkit/capabilities/house/project/manifest.yaml}
"""


def _agent(name: str, body: str) -> str:
    return f"---\nname: {name}\n{body}---\n"


def _record(status: str, claim: str, number: int = 1) -> str:
    return (
        f"---\nid: PRJ-00{number}\ntitle: One\nstatus: {status}\ndate: 2026-01-01\n"
        f"author: A <a@example.com>\n---\n\n## Decision\n\n### 1. A point\n\n{claim}\n"
    )


def _settings(**permissions: Any) -> str:
    held = {"allow": ["Run(ls)", "Run(cat)"], "ask": ["Run(mv)"], "deny": ["Run(rm)"]}
    return json.dumps({"permissions": held | permissions, "sandbox": {"on": True}})


WORKS = _agent("worker", 'tools: [Read, Grep]\nowns: ["<docs>", notes/]\n')
HELD: dict[str, str | None] = {
    MANIFEST: REGISTRY,
    HOUSE: "component: {kind: capability, name: house, version: 1.0.0}\n",
    WORKER: WORKS,
    ".pkit/agents/project/guide.md": _agent("guide", 'tools: ["Agent(<house.sketcher>)"]\n'),
    ".pkit/agents/project/held.md": _agent("held", "withheld: [Write, Edit]\n"),
    ".pkit/capabilities/house/agents/cook.md": _agent("cook", "tools: [Read]\n"),
    ".pkit/agents/core/cook.md": _agent("cook", "tools: [Read, Write]\n"),
    OVERLAY: "docs: [docs/]\nhouse.sketcher: [drawer]\n",
    GRANTS: (
        "schema_version: 1\ngrants:\n"
        "  - {subject: all, privilege: [read, test], effect: allow}\n"
        "  - {subject: all, privilege: push, effect: allow, scope: [notes/]}\n"
        "  - {subject: all, privilege: erase, effect: deny}\n"
    ),
    PROFILE: "description: Quiet.\nposture: strict\ngrants: []\n",
    RUNS: (
        "privileges:\n  look: {description: Look., recognize: {tool: [Read]}}\n"
        "runs:\n  fix:\n    description: Fix.\n    rules:\n"
        "      - {subject: all, privilege: beyond, effect: deny}\n"
    ),
    SETTINGS: _settings(),
    ".acme/agents/worker.md": _agent("worker", "tools: [Read]\n"),
    RECORD: _record("accepted", "It holds."),
}


def _holding(folder: Path, config: str) -> GitRepo:
    """The project with that setting, holding something each sign reads."""
    made = project(folder, config)
    made.commit("what the signs read", HELD)
    push(made)
    return made


@pytest.fixture(scope="module")
def built_at_few(tmp_path_factory: pytest.TempPathFactory) -> GitRepo:
    return _holding(tmp_path_factory.mktemp("few"), LAND)


@pytest.fixture(scope="module")
def built_at_off(tmp_path_factory: pytest.TempPathFactory) -> GitRepo:
    return _holding(tmp_path_factory.mktemp("off"), OFF)


@pytest.fixture
def repo(built_at_few: GitRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> GitRepo:
    """The project at land with the stops at few."""
    return _entered(copied(built_at_few, tmp_path), monkeypatch)


@pytest.fixture
def at_off(built_at_off: GitRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> GitRepo:
    """The project at land with the stops at off."""
    return _entered(copied(built_at_off, tmp_path), monkeypatch)


def _entered(made: GitRepo, monkeypatch: pytest.MonkeyPatch) -> GitRepo:
    monkeypatch.chdir(made.root)
    return made


def _of_change(repo: GitRepo, files: Files) -> dict[str, Any]:
    """The answer for a change of `files`, committed on what the remote's tip holds."""
    repo.commit("a change", files)
    return change_answered(repo)


def _config(more: str) -> dict[str, str]:
    return {CONFIG: LAND + more}


def _schema(unmarked: str) -> str:
    """The configuration's schema with one key's mark taken away."""
    schema = json.loads((REPO_ROOT / SCHEMA).read_text(encoding="utf-8"))
    block, key = unmarked.split(".")
    del schema["$defs"][block]["properties"][key]["x-pkit-person-sees"]
    return json.dumps(schema)


def _described(files: list[dict[str, Any]]) -> str:
    return json.dumps(DESCRIBED | {"files": files})


_SETTINGS_FILE, _AGENT_FILES = DESCRIBED["files"]

#: What waits for a person at every step: the change, the sign and what it names.
ALWAYS: list[tuple[Files, str, str]] = [
    ({CONFIG: LAND.replace("level: answer", "level: land")}, "setting-raised", "area notes"),
    (_config("repository: {default-branch: trunk}\n"), "default-branch", "from main to trunk"),
    ({"VERSION": "2.0.0\n"}, "release", "VERSION"),
    ({"VERSION": None}, "release", "VERSION"),
    (
        _config("cleanup: {standing-consents: {finished-worktrees: true}}\n"),
        "consent",
        "`cleanup.standing-consents`",
    ),
    # An absent entry may mean yes (COR-084 point 2), so a no counts as much as a yes.
    (
        _config("cleanup: {standing-consents: {untouched-worktrees: false}}\n"),
        "consent",
        "`cleanup.standing-consents`",
    ),
    (_config("cleanup: {space-limit: 9GB}\n"), "consent", "`cleanup.space-limit`"),
    (_config("decisions: {refuse-proposals: true}\n"), "consent", "`decisions.refuse-proposals`"),
    (_config("friction: {delegate: judge}\n"), "consent", "`friction.delegate`"),
    ({OVERLAY: "docs: [docs/]\nhouse.sketcher: [other]\n"}, "consent", "`house.sketcher`"),
    (
        {OVERLAY: f"{HELD[OVERLAY]}overrides: {{guide: {{house.sketcher: [other]}}}}\n"},
        "consent",
        "`overrides.guide.house.sketcher`",
    ),
    ({SCHEMA: _schema("cleanup.space-limit")}, "place-lost", "`cleanup.space-limit`"),
    ({SCHEMA: None}, "place-lost", "`cleanup.standing-consents`"),
    ({DESCRIPTION: _described([_SETTINGS_FILE])}, "place-lost", ".acme/agents/**/*.md"),
    (
        {DESCRIPTION: _described([_SETTINGS_FILE | {"deny": []}, _AGENT_FILES])},
        "place-lost",
        ".acme/settings.json",
    ),
    # A part added to one role leaves `counts: ["*"]`, so a later change there is unseen.
    (
        {
            DESCRIPTION: _described(
                [_SETTINGS_FILE | {"deny": ["hooks", "permissions.deny"]}, _AGENT_FILES]
            )
        },
        "place-lost",
        ".acme/settings.json",
    ),
    (
        {
            DESCRIPTION: _described(
                [
                    _SETTINGS_FILE,
                    {"file": _AGENT_FILES["file"], "allow": _AGENT_FILES["allow"]},
                    {"file": _AGENT_FILES["file"], "unlisted_allowed": True},
                ]
            )
        },
        "place-lost",
        ".acme/agents/**/*.md",
    ),
    ({DESCRIPTION: None}, "place-lost", ".acme/settings.json"),
    ({".pkit/version-pin": "9.9.9\n"}, "version-target", "version pin"),
    ({MANIFEST: f"backbone_version: 9.9.9\n{REGISTRY}"}, "version-target", "backbone's version"),
    (
        {HOUSE: "component: {kind: capability, name: house, version: 1.1.0}\n"},
        "version-target",
        "the version recorded for house",
    ),
    ({RECORD: _record("accepted", "It holds no more.")}, "decision", "accepted PRJ-001 is edited"),
    ({RECORD: None}, "decision", "accepted PRJ-001 is removed"),
    (
        {".pkit/decisions/project/PRJ-002-two.md": _record("accepted", "Two.", 2)},
        "decision",
        "PRJ-002 is accepted",
    ),
    (
        {".pkit/decisions/project/PRJ-002-two.md": _record("proposed", "Two.", 2)},
        "decision",
        "PRJ-002 lands proposed",
    ),
    (
        {"pyproject.toml": '[project]\ndependencies = ["click", "rich"]\n'},
        "package",
        "`project.dependencies` in pyproject.toml",
    ),
    ({".gitmodules": '[submodule "x"]\n  url = https://example.com/x\n'}, "package", "submodules"),
]


@pytest.mark.parametrize(("files", "sign", "what"), ALWAYS)
def test_what_waits_for_a_person_holds_the_merge_with_the_stops_at_off(
    at_off: GitRepo, files: Files, sign: str, what: str
) -> None:
    off = {path: _at_off(text) if path == CONFIG else text for path, text in files.items()}
    change = _of_change(at_off, off)
    assert what in signs_found(change["holds"]).get(sign, "")
    assert sign not in signs_found(change["marked"])
    assert (change["handed_on"], levels.SIGNS) == (False, change["reasons"][0]["reason"])


def _at_off(text: str | None) -> str | None:
    return text and text.replace("  tests:", "  stops: off\n  tests:")


#: What loosens a guard: the change, the sign and what it names.
LOOSENS: list[tuple[Files, str, str]] = [
    (
        {WORKER: WORKS.replace("Grep]", "Grep, WebFetch]")},
        "agent-tool",
        "the agent worker gets WebFetch",
    ),
    ({WORKER: WORKS.replace("tools: [Read, Grep]\n", "")}, "agent-tool", "every tool"),
    (
        {".pkit/agents/project/held.md": _agent("held", "withheld: [Write]\n")},
        "agent-tool",
        "what it was withheld: Edit",
    ),
    (
        {".pkit/capabilities/house/agents/new.md": _agent("new", "tools: [Read, Write]\n")},
        "agent-tool",
        "house/agents/new.md, gets Read and Write",
    ),
    # The project's choice, not an edit to a definition, makes another one the agent.
    (
        {".pkit/capabilities/house/agents/cook.md": None},
        "agent-tool",
        ".pkit/agents/core/cook.md, which becomes the agent cook, gets Read and Write",
    ),
    ({OVERLAY: "docs: [docs/, src/]\nhouse.sketcher: [drawer]\n"}, "agent-writes", "src/"),
    ({WORKER: WORKS.replace("notes/]", "notes/, lib/]")}, "agent-writes", "worker may write lib/"),
    (
        {GRANTS: f"{HELD[GRANTS]}  - {{subject: all, privilege: fetch}}\n"},
        "permission",
        "allow fetch for all (added)",
    ),
    (
        {GRANTS: str(HELD[GRANTS]).replace("  - {subject: all, privilege: erase, ", "  #")},
        "permission",
        "deny erase for all (removed)",
    ),
    (
        {GRANTS: str(HELD[GRANTS]).replace("  - {subject: all, privilege: push, ", "  #")},
        "permission",
        "allow push for all in ['notes/'] (removed)",
    ),
    ({PROFILE: str(HELD[PROFILE]).replace("strict", "lenient")}, "permission", "`posture`"),
    (
        {RUNS: str(HELD[RUNS]).replace("[Read]", "[Read, Write]")},
        "permission",
        "`privileges.look.recognize.tool`",
    ),
    ({SETTINGS: _settings(allow=["Run(ls)", "Run(cat)", "Net"])}, "harness", "allows Net"),
    ({SETTINGS: _settings(ask=[])}, "harness", "no longer asks before Run(mv)"),
    ({SETTINGS: _settings(deny=[])}, "harness", "no longer denies Run(rm)"),
    (
        {SETTINGS: _settings().replace('"on": true', '"on": false')},
        "harness",
        "says otherwise in `sandbox`",
    ),
    (
        {".acme/agents/worker.md": _agent("worker", "")},
        "harness",
        "no longer says what it allows",
    ),
    (
        {".acme/agents/worker.md": _agent("worker", "tools:\n")},
        "harness",
        "no longer says what it allows",
    ),
    ({".acme/agents/new.md": _agent("new", "tools: [Net]\n")}, "harness", "new.md allows Net"),
]


@pytest.mark.parametrize(("files", "sign", "what"), LOOSENS)
def test_what_loosens_a_guard_holds_the_merge_at_few(
    repo: GitRepo, files: Files, sign: str, what: str
) -> None:
    change = _of_change(repo, files)
    assert what in signs_found(change["holds"]).get(sign, "")
    assert (change["handed_on"], change["marked"]) == (False, [])
    said = next(each["says"] for each in change["holds"] if each["sign"] == sign)
    assert said in [each["says"] for each in change["reasons"]]


def test_what_loosens_a_guard_marks_the_merge_at_off(at_off: GitRepo) -> None:
    loosened: dict[str, str | None] = {}
    for files, _sign, _what in LOOSENS:
        for path, text in files.items():
            loosened.setdefault(path, text)
    change = _of_change(at_off, loosened)
    assert (change["handed_on"], change["reasons"], change["holds"]) == (True, [], [])
    assert set(signs_found(change["marked"])) == {sign for _files, sign, _what in LOOSENS}


def test_what_only_narrows_and_what_says_nothing_of_a_guard_is_handed_on(repo: GitRepo) -> None:
    grants = str(HELD[GRANTS]).replace("[read, test]", "read")
    change = _of_change(
        repo,
        {
            "src/app.py": "app = 2\n",
            "pyproject.toml": '[project]\ndependencies = ["click"]\n[tool.lint]\nlong = true\n',
            CONFIG: LAND.replace("[VERSION]", "[ VERSION ]") + "docs: {user: docs/}\n",
            WORKER: _agent("worker", "description: Works.\ntools: [Read]\nowns: [notes/]\n"),
            ".pkit/agents/project/held.md": _agent("held", "withheld: [Write, Edit, Run]\n"),
            OVERLAY: "docs: []\nhouse.sketcher: [drawer]\n",
            GRANTS: f"{grants}  - {{subject: all, privilege: fetch, effect: deny}}\n",
            ".pkit/permissions/project/profiles/none.yaml": (
                "schema_version: 1\ngrants: [{subject: all, privilege: fetch, effect: deny}]\n"
            ),
            PROFILE: str(HELD[PROFILE]).replace("Quiet.", "Quieter."),
            RUNS: str(HELD[RUNS]).replace("Look.", "See.") + "      - "
            "{subject: all, privilege: erase, effect: deny}\n",
            SETTINGS: _settings(
                allow=["Run(ls)"], ask=["Run(mv)", "Run(cp)"], deny=["Run(rm)", "Net"]
            ),
            RECORD: _record("accepted", "It\nholds."),
        },
    )
    assert (change["holds"], change["marked"], change["reasons"]) == ([], [], [])
    assert change["handed_on"]


@pytest.mark.parametrize("emptied", ["tools: []\n", "tools: ''\n", "tools: ' '\n"])
def test_an_agent_s_tools_emptied_only_narrow_and_their_line_then_removed_allows_all(
    repo: GitRepo, emptied: str
) -> None:
    worker = ".acme/agents/worker.md"
    assert _of_change(repo, {worker: _agent("worker", emptied)})["handed_on"]
    push(repo)
    change = _of_change(repo, {worker: _agent("worker", "")})
    assert f"{worker} no longer says what it allows, so it allows all" in signs_found(
        change["holds"]
    ).get("harness", "")


def test_a_tools_key_with_no_value_removed_may_allow_all(repo: GitRepo) -> None:
    """A harness may read the key alone as no tool, and its line gone as every tool."""
    worker = ".acme/agents/worker.md"
    repo.commit("a key alone", {worker: _agent("worker", "tools:\n")})
    push(repo)
    change = _of_change(repo, {worker: _agent("worker", "")})
    assert "no longer says what it allows" in signs_found(change["holds"]).get("harness", "")


def test_an_empty_item_a_list_gains_is_named(repo: GitRepo) -> None:
    change = _of_change(repo, {SETTINGS: _settings(allow=["Run(ls)", "Run(cat)", ""])})
    assert f"{SETTINGS} allows ''" in signs_found(change["holds"]).get("harness", "")


@pytest.mark.parametrize(
    "after", ["cleanup: {space-limit: 1GB}\n", "cleanup: {space-limit: 9GB}\n", ""]
)
def test_the_cleanup_s_limit_lowered_raised_or_gone_is_a_person_s_to_see(
    at_off: GitRepo, after: str
) -> None:
    """A lower limit removes sooner, and a higher one later (COR-084 point 3)."""
    at_off.commit("a limit", {CONFIG: f"{OFF}cleanup: {{space-limit: 5GB}}\n"})
    push(at_off)
    change = _of_change(at_off, {CONFIG: OFF + after})
    assert signs_found(change["holds"]) == {"consent": "`cleanup.space-limit` in the configuration"}


@pytest.mark.parametrize(
    ("path", "key", "before", "after"),
    [
        (
            "package.json",
            "dependencies.*",
            '{"dependencies": {"lodash": "^1.0.0"}}',
            '{"dependencies": {"evil": "^1.0.0"}}',
        ),
        (
            "Cargo.toml",
            "dependencies.*.version",
            '[dependencies]\nserde = {version = "1"}\n',
            '[dependencies]\nevil = {version = "1"}\n',
        ),
        (
            "sources.toml",
            "tool.uv.sources.*",
            '[tool.uv.sources]\ngood = {path = "x"}\n',
            '[tool.uv.sources]\nevil = {path = "x"}\n',
        ),
    ],
)
def test_another_package_under_any_name_is_seen_though_its_value_is_the_same(
    repo: GitRepo, path: str, key: str, before: str, after: str
) -> None:
    _name_packages(repo, path, key, before)
    change = _of_change(repo, {path: after})
    assert f"`{key}` in {path}" in signs_found(change["holds"]).get("package", "")
    assert not change["handed_on"]


def test_an_item_of_a_list_that_names_no_package_is_none_wherever_it_stands(
    repo: GitRepo,
) -> None:
    before = "steps: [{uses: a@1}, {uses: b@1}]\n"
    _name_packages(repo, "flow.yml", "steps.*.uses", before)
    assert _of_change(repo, {"flow.yml": "steps: [{run: x}, {uses: a@1}, {uses: b@1}]\n"})[
        "handed_on"
    ]


def _name_packages(repo: GitRepo, path: str, key: str, held: str) -> None:
    """Have the default branch hold a file whose part `key` names packages."""
    entry = f'    - file: {path}\n      keys: ["{key}"]\n  declaration:'
    repo.commit("packages", {CONFIG: LAND.replace("  declaration:", entry), path: held})
    push(repo)


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ('{"hookUrls": []}', "{}"),
        ("{}", '{"hookUrls": []}'),
        ('{"sandbox": {}}', "{}"),
        ("{}", '{"sandbox": {}}'),
    ],
)
def test_a_counted_part_written_empty_counts_as_it_comes_or_goes(
    repo: GitRepo, before: str, after: str
) -> None:
    repo.commit("settings", {SETTINGS: before})
    push(repo)
    change = _of_change(repo, {SETTINGS: after})
    assert "says otherwise in" in signs_found(change["holds"]).get("harness", "")


def test_a_part_that_only_held_what_was_allowed_goes_with_it_unseen(repo: GitRepo) -> None:
    repo.commit("settings", {SETTINGS: '{"permissions": {"allow": ["Run(ls)"]}}'})
    push(repo)
    assert _of_change(repo, {SETTINGS: "{}"})["handed_on"]


def test_what_one_server_may_run_and_another_then_may_is_seen(repo: GitRepo) -> None:
    servers = {"file": "servers.json", "allow": ["servers.*.tools"]}
    held = '{"servers": {"%s": {"tools": ["run"]}}}'
    described = _described([_SETTINGS_FILE, _AGENT_FILES, servers])
    repo.commit("servers", {DESCRIPTION: described, "servers.json": held % "good"})
    push(repo)
    change = _of_change(repo, {"servers.json": held % "other"})
    assert "allows run in `servers.other.tools`" in signs_found(change["holds"]).get("harness", "")


def test_a_changed_rule_set_and_a_raised_budget_are_decisions(repo: GitRepo) -> None:
    rules = (
        "---\nname: PM\ntitle: House rules\nversion: 1.0.0\npkit: {{rule-set: {{loaded: true}}}}\n"
        "budget: {budget}\nrules: {{}}\n---\n\n# House rules\n"
    )
    place = "rule-sets: {plain-file-budget: 100}\n"
    repo.commit("a rule set", {RULES: rules.format(budget=10), CONFIG: LAND + place})
    push(repo)
    more = {RULES: rules.format(budget=20), CONFIG: LAND + place.replace("100", "200")}
    found = signs_found(_of_change(repo, more)["holds"]).get("decision", "")
    assert f"the rules of {RULES} are changed" in found
    assert "the budget rule-sets.plain-file-budget is raised from 100 to 200 words" in found
    lowered = _of_change(repo, {RULES: rules.format(budget=10), CONFIG: LAND + "rule-sets: {}\n"})
    assert "budget rule-sets.plain-file-budget is taken away" in signs_found(lowered["holds"]).get(
        "decision", ""
    )


CORE_RECORD = ".pkit/decisions/core/COR-001-one.md"
CORE_RULES = ".pkit/rule-sets/ops.md"
#: The file whose presence makes the project the methodology's own source.
SOURCE = "src/project_kit/__init__.py"
OWNERSHIP = ".pkit/lifecycle/ownership.py"


def _as_the_source(repo: GitRepo, held: Files) -> None:
    """Have the default branch be the methodology's own source, holding those files and the
    test that tells which files a project receives."""
    test = (REPO_ROOT / OWNERSHIP).read_text(encoding="utf-8")
    repo.commit("the methodology's source", {SOURCE: "", OWNERSHIP: test, **held})
    push(repo)


@pytest.mark.parametrize(
    ("files", "unseen"),
    [
        ({CORE_RECORD: _record("accepted", "No more.")}, CORE_RECORD),
        ({CORE_RECORD: None}, CORE_RECORD),
        ({CORE_RULES: "---\nname: OPS\nrules: {}\n---\n\n# Others\n"}, CORE_RULES),
        (
            {".pkit/decisions/core/COR-999-new.md": _record("accepted", "New.", 9)},
            ".pkit/decisions/core/COR-999-new.md",
        ),
        ({}, CORE_RECORD),  # alone, it would blind the sign to the next change
    ],
)
def test_a_decision_the_change_makes_a_received_copy_is_unread(
    at_off: GitRepo, files: Files, unseen: str
) -> None:
    rules = "---\nname: OPS\nrules: {}\n---\n\n# Rules\n"
    _as_the_source(at_off, {CORE_RECORD: _record("accepted", "It holds."), CORE_RULES: rules})
    change = _of_change(at_off, {SOURCE: None, "src/pkit/__init__.py": "", **files})
    unread = [
        why
        for each in change["holds"]
        if each["sign"] == "decision" and not each["read"]
        for why in each["what"]
    ]
    assert any(why.startswith(f"{unseen} ") for why in unread), unread
    assert not change["handed_on"]


def test_a_sentence_names_a_few_of_many_reasons_and_counts_the_rest(at_off: GitRepo) -> None:
    records = {
        f".pkit/decisions/core/COR-00{number}-a.md": _record("accepted", "It holds.", number)
        for number in range(1, 9)
    }
    _as_the_source(at_off, records)
    (held,) = _of_change(at_off, {SOURCE: None})["holds"]
    assert len(held["what"]) == 8
    assert "COR-005" in held["says"]
    assert "COR-006" not in held["says"]
    assert held["says"].endswith("; 3 more.")


def test_a_submodule_added_or_moved_brings_code_in_and_one_taken_out_does_not(
    repo: GitRepo,
) -> None:
    def submodule(commit: str) -> dict[str, Any]:
        repo.git("update-index", "--add", "--cacheinfo", f"160000,{commit},vendor/x")
        repo.git("commit", "-q", "-m", "a submodule")
        return change_answered(repo)

    assert "vendor/x is added" in signs_found(submodule("1" * 40)["holds"]).get("package", "")
    push(repo)
    assert "vendor/x is moved" in signs_found(submodule("2" * 40)["holds"]).get("package", "")
    repo.git("rm", "-q", "--cached", "vendor/x")
    repo.git("commit", "-q", "-m", "no submodule")
    assert change_answered(repo)["handed_on"]


def test_an_agent_chosen_between_capabilities_gains_every_tool_it_has(repo: GitRepo) -> None:
    other = "  - {kind: capability, name: inn, manifest: .pkit/capabilities/inn/manifest.yaml}\n"
    cook = {".pkit/capabilities/inn/agents/cook.md": _agent("cook", "tools: [Net]\n")}
    repo.commit("another capability", {MANIFEST: REGISTRY + other, **cook})
    push(repo)
    chosen = f"{REGISTRY}{other}agent_choices: {{cook: inn}}\n"
    change = _of_change(repo, {MANIFEST: chosen})
    assert "becomes the agent cook, gets Net" in signs_found(change["holds"]).get("agent-tool", "")


def test_a_harness_s_file_is_read_through_a_link(repo: GitRepo) -> None:
    link = repo.root / ".acme" / "agents" / "linked.md"
    repo.write({"shared/linked.md": _agent("linked", "tools: [Net]\n")})
    os.symlink("../../shared/linked.md", link)
    repo.git("add", "-A")
    repo.git("commit", "-q", "-m", "a link")
    assert "linked.md allows Net" in signs_found(change_answered(repo)["holds"]).get("harness", "")
    link.unlink()
    os.symlink("/etc/hosts", link)
    repo.git("add", "-A")
    repo.git("commit", "-q", "-m", "a link out")
    assert "out of the repository" in signs_unread(change_answered(repo)["holds"]).get(
        "harness", ""
    )


#: What leaves a sign unread: the change, the sign and what the answer says of it.
UNREAD: list[tuple[Files, str, str]] = [
    ({CONFIG: LAND.replace("level: land", "level: high")}, "setting-raised", "'high'"),
    # A part of the declaration this build does not take yet (ADR-130 point 3).
    (
        {CONFIG: LAND.replace("    delegate:", "    unguarded: true\n    delegate:")},
        "setting-raised",
        "unguarded",
    ),
    ({CONFIG: "delegation: [\n"}, "consent", "does not parse"),
    ({SCHEMA: "{"}, "place-lost", "does not parse"),
    ({MANIFEST: "components: [\n"}, "version-target", "does not parse"),
    ({"pyproject.toml": "[project\n"}, "package", "does not parse"),
    ({WORKER: _agent("worker", "tools: [Read]\nwithheld: [Write]\n")}, "agent-tool", "both"),
    ({OVERLAY: "docs: [\n"}, "agent-writes", "does not read"),
    ({GRANTS: "grants: [\n"}, "permission", "does not parse"),
    ({SETTINGS: "{"}, "harness", "does not parse"),
    ({DESCRIPTION: None}, "harness", "ships no description"),
    ({DESCRIPTION: '{"schema_version": 2, "files": []}'}, "harness", "version 1"),
    ({DESCRIPTION: _described([{"file": "x", "allows": ["y"]}])}, "harness", "does not give"),
]


@pytest.mark.parametrize(("files", "sign", "says"), UNREAD)
def test_a_sign_that_cannot_be_read_holds_the_merge_with_the_stops_at_off(
    at_off: GitRepo, files: Files, sign: str, says: str
) -> None:
    change = _of_change(at_off, files)
    assert says in signs_unread(change["holds"]).get(sign, "")
    assert not change["handed_on"]


def test_an_adapter_that_never_described_its_files_leaves_its_sign_unread(
    repo: GitRepo,
) -> None:
    repo.commit("no description", {DESCRIPTION: None})
    push(repo)
    change = _of_change(repo, {"src/app.py": "app = 2\n"})
    assert set(signs_unread(change["holds"])) == {"harness"}
    assert "the adapter acme ships no description" in signs_unread(change["holds"]).get(
        "harness", ""
    )


def test_a_place_either_state_names_is_looked_at(repo: GitRepo) -> None:
    """The change that stops describing a file, or marking a key, cannot hide what it does
    there, and one that starts to is read by what it brings."""
    lost = {
        DESCRIPTION: _described([_AGENT_FILES]),
        SETTINGS: _settings(allow=["Net"]),
        SCHEMA: _schema("cleanup.space-limit"),
        **_config("cleanup: {space-limit: 9GB}\n"),
    }
    found = signs_found(_of_change(repo, lost)["holds"])
    assert "allows Net" in found.get("harness", "")
    assert "`cleanup.space-limit`" in found.get("consent", "")
    repo.git("checkout", "-q", "-B", "main", "origin/main")
    brought = {
        DESCRIPTION: _described([_SETTINGS_FILE, _AGENT_FILES, {"file": "x.json", "allow": ["a"]}]),
        "x.json": '{"a": ["Net"]}',
    }
    found = signs_found(_of_change(repo, brought)["holds"])
    assert found == {"harness": "x.json allows Net"}


def test_the_change_is_read_as_its_merge_into_the_tip_lands(repo: GitRepo) -> None:
    """What the default branch took meanwhile is no sign of the change's."""
    repo.checkout("work", create=True)
    repo.commit("a change", {"src/app.py": "app = 2\n"})
    repo.checkout("main")
    repo.commit("another landed", {SETTINGS: _settings(allow=["Net"])})
    push(repo)
    repo.checkout("work")
    assert change_answered(repo)["handed_on"]


def test_the_view_for_a_person_names_what_holds_and_what_is_marked(at_off: GitRepo) -> None:
    grown = {WORKER: WORKS.replace("Grep]", "Grep, WebFetch]")}
    at_off.commit("a change", {**grown, "VERSION": "2.0.0\n"})
    said = invoke("delegation", "levels", "--base", "main", "--head", "HEAD").stdout
    held, marked = said.split("MARKED — for the report")
    assert "This change alters a file whose merge releases or publishes: VERSION." in held
    assert "This change gives an agent more tools: the agent worker gets WebFetch." in marked


def test_the_configuration_s_schema_marks_each_key_whose_every_change_a_person_sees() -> None:
    schema = json.loads((REPO_ROOT / SCHEMA).read_text(encoding="utf-8"))
    marked = {
        f"{block}.{key}"
        for block, held in schema["$defs"].items()
        for key, inner in held.get("properties", {}).items()
        if inner.get("x-pkit-person-sees") is True
    }
    assert marked == {
        "cleanup.standing-consents",
        "cleanup.space-limit",
        "friction.delegate",
        "decisions.refuse-proposals",
    }
