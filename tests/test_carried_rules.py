"""The operational rules a run nobody can answer carries in its agent's instructions
(ADR-123 points 1, 2 and 5; #2352).

- the text opens with the fixed words, as the record states them, then holds each loaded
  file that binds, whole and unchanged, in a session's order, under a line naming its
  file and its layer;
- it is read at the commit asked for, never from the working tree, and a capability no
  longer registered there is left out;
- a project with no rules file of its own lacks nothing;
- each refusal names its file and its cause: the manifest, a loaded file missing, linked
  or not text, a rule-set file unreadable or linked, and an import token outside code in
  the project's plain rules file, by the prefix of the adapter whose runner starts.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from project_kit import carried_rules
from project_kit import loaded_rules as lr
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.test_loaded_rules import generate_and_render, incubated, loaded_set

REPO = Path(__file__).resolve().parents[1]
RECORD = REPO / "tech-docs/architecture/decisions/ADR-123-unattended-run-carries-rules.md"
CORE = ".pkit/rules/core.md"
CORE_SET = ".pkit/rule-sets/ops.md"
ALPHA = ".pkit/capabilities/alpha/rules.md"
ALPHA_SET = ".pkit/capabilities/alpha/rule-sets/set.md"
PROJECT = ".pkit/rules/project.md"
MANIFEST = ".pkit/manifest.yaml"
OWN_RULES = "*The project's own.*\r\n\r\n1. Žluťoučký kůň.   \n"


@pytest.fixture
def adopter(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    """A project with one capability's loaded rules and a plain rules file of its own."""
    repo = make_adopter_repo()
    incubated(repo, "alpha", loaded_set("alpha", "ALPHA"))
    generate_and_render(repo)
    (repo.root / PROJECT).write_bytes(OWN_RULES.encode())
    return repo


def compose(repo: AdopterRepo) -> str:
    """The carried rules at a commit of the project as it stands."""
    return carried_rules.compose(repo.root, repo.commit("the state", None), "claude-code")


def refusal(repo: AdopterRepo) -> str:
    with pytest.raises(carried_rules.CannotCarry) as refused:
        compose(repo)
    return str(refused.value)


def link(repo: AdopterRepo, rel: str) -> None:
    """Put a link in the place of the file or folder at `rel`, to what was there."""
    path = repo.root / rel
    path.rename(repo.root / "elsewhere")
    path.symlink_to(repo.root / "elsewhere")


# --- what the text holds --------------------------------------------------------------------


def test_the_text_holds_the_fixed_words_and_each_file_unchanged_in_a_session_s_order(
    adopter: AdopterRepo,
) -> None:
    core = (adopter.root / CORE).read_bytes().decode()
    alpha = (adopter.root / ALPHA).read_bytes().decode()
    assert "The statement." in alpha
    assert compose(adopter) == "\n".join(
        [
            carried_rules.OPENING,
            f"**Core's rules, from `{CORE}`:**\n\n{core}",
            f"**The alpha capability's rules, from `{ALPHA}`:**\n\n{alpha}",
            f"**The project's rules, from `{PROJECT}`:**\n\n{OWN_RULES}",
        ]
    )


def test_the_opening_is_the_record_s_words() -> None:
    record = RECORD.read_text(encoding="utf-8")
    quoted = "\n".join(
        line.removeprefix(">").removeprefix(" ")
        for line in record.splitlines()
        if line.startswith(">")
    )
    assert carried_rules.OPENING.strip() in quoted


def test_the_rules_are_read_at_the_commit_and_never_from_the_working_tree(
    adopter: AdopterRepo,
) -> None:
    commit = adopter.commit("the state", None)
    before = carried_rules.compose(adopter.root, commit, "claude-code")
    adopter.write({PROJECT: "Changed since.\n", CORE: None, MANIFEST: "components: []\n"})
    assert carried_rules.compose(adopter.root, commit, "claude-code") == before


def test_the_files_are_those_pkit_rule_sets_loaded_lists(adopter: AdopterRepo) -> None:
    text = compose(adopter)
    places = [text.index(f"from `{file.path}`:**") for file in lr.loaded_files(adopter.root)]
    assert len(places) == 3
    assert places == sorted(places)


def test_an_unregistered_capability_s_rules_are_not_carried(adopter: AdopterRepo) -> None:
    manifest = adopter.root / MANIFEST
    kept = manifest.read_text(encoding="utf-8").replace("kind: capability", "kind: retired")
    manifest.write_text(kept, encoding="utf-8")
    assert ALPHA not in compose(adopter)


def test_a_project_with_no_rules_file_of_its_own_lacks_nothing(adopter: AdopterRepo) -> None:
    (adopter.root / PROJECT).unlink()
    text = compose(adopter)
    assert ALPHA in text
    assert f"from `{PROJECT}`" not in text


# --- what refuses the run (point 5) ---------------------------------------------------------


@pytest.mark.parametrize(
    ("written", "says"),
    [
        (None, "is missing"),
        ("components: [", "is not"),
        ("schema_version: 1\n", "does not list its components"),
        ("components:\n  - alpha\n", "does not list its components"),
        ("components:\n  - kind: capability\n", "does not list its components"),
    ],
)
def test_a_manifest_that_cannot_be_read_refuses(
    adopter: AdopterRepo, written: str | None, says: str
) -> None:
    adopter.write({MANIFEST: written})
    said = refusal(adopter)
    assert said.startswith(MANIFEST)
    assert says in said
    assert "which capabilities' rules bind is not known" in said


@pytest.mark.parametrize("path", [CORE, ALPHA])
def test_a_loaded_file_that_is_missing_refuses(adopter: AdopterRepo, path: str) -> None:
    (adopter.root / path).unlink()
    said = refusal(adopter)
    assert said.startswith(path)
    assert "is missing, though its rules bind" in said


@pytest.mark.parametrize("path", [CORE, ALPHA, PROJECT, CORE_SET, ALPHA_SET, MANIFEST])
def test_a_link_where_a_file_the_rules_come_from_stands_refuses(
    adopter: AdopterRepo, path: str
) -> None:
    link(adopter, path)
    said = refusal(adopter)
    assert said.startswith(path)
    assert "link" in said


@pytest.mark.parametrize("folder", [".pkit/rule-sets", ".pkit/capabilities/alpha"])
def test_a_link_where_a_folder_of_rule_sets_stands_refuses(
    adopter: AdopterRepo, folder: str
) -> None:
    """The commit holds no file below it, so its owner's rules would drop out unseen."""
    link(adopter, folder)
    said = refusal(adopter)
    assert said.startswith(folder)
    assert "link" in said


@pytest.mark.parametrize("path", [CORE, ALPHA, PROJECT, CORE_SET, ALPHA_SET])
def test_a_file_that_is_not_utf_8_refuses(adopter: AdopterRepo, path: str) -> None:
    (adopter.root / path).write_bytes(b"\xff\xfe rules\n")
    said = refusal(adopter)
    assert said.startswith(path)
    assert "utf-8" in said.lower()


def test_a_rule_set_file_with_broken_front_matter_refuses(adopter: AdopterRepo) -> None:
    broken = ".pkit/rule-sets/project/broken.md"
    adopter.write({broken: "---\nrule-set: [\n---\n"})
    said = refusal(adopter)
    assert said.startswith(broken)
    assert "may hold rules that bind" in said


def test_an_import_in_the_project_s_plain_file_refuses(adopter: AdopterRepo) -> None:
    adopter.write({PROJECT: "Rules.\n\n@.pkit/rules/more.md\n"})
    said = refusal(adopter)
    assert said.startswith(PROJECT)
    assert "'@.pkit/rules/more.md' outside code on line 3" in said


def test_an_import_token_in_code_does_not_refuse(adopter: AdopterRepo) -> None:
    adopter.write({PROJECT: "Read `@.pkit/rules/more.md`, and ask name@example.com.\n"})
    assert "`@.pkit/rules/more.md`" in compose(adopter)


def test_the_prefix_is_the_one_the_runner_s_adapter_declares(adopter: AdopterRepo) -> None:
    """A runner whose adapter declares no import token refuses none (point 5)."""
    adopter.write(
        {
            PROJECT: "@.pkit/rules/more.md\n",
            ".pkit/adapters/other/package.yaml": "schema_version: 1\n",
        }
    )
    commit = adopter.commit("the state", None)
    assert "@.pkit/rules/more.md" in carried_rules.compose(adopter.root, commit, "other")


def test_an_adapter_whose_metadata_cannot_be_read_refuses(adopter: AdopterRepo) -> None:
    adopter.write({".pkit/adapters/claude-code/package.yaml": "loaded_rules: [\n"})
    assert refusal(adopter).startswith(".pkit/adapters/claude-code/package.yaml")


def test_a_commit_git_does_not_hold_refuses(adopter: AdopterRepo) -> None:
    with pytest.raises(carried_rules.CannotCarry, match="cannot be read at 0000000"):
        carried_rules.compose(adopter.root, "0" * 40, "claude-code")
