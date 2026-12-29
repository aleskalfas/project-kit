"""The working tree's answers as the writers read them (COR-062 points 5 and 10)."""

from __future__ import annotations

from project_kit import answer_files as af
from project_kit.friction_discovery import discover_artefacts
from project_kit.working_answers import working_answers
from tests.adopter_repo import AdopterRepo
from tests.conftest import MakeAdopterRepo
from tests.friction_documents import CONFIG, SOURCE, T1, friction_config
from tests.test_answer_files import GUIDE, answer_path, answers, bare_guide, collection, entry


def _answering(repo: AdopterRepo, location: str) -> list[str]:
    """The answer files that answer the artefact at `location` in the working tree."""
    (found,) = [a for a in discover_artefacts(repo.root).artefacts if a.location == location]
    with working_answers(repo.root, af.working_tree_files(repo.root)) as state:
        return sorted(e.file for e in state.entries(found))


def test_the_working_tree_follows_a_move_committed_or_not(committed_adopter: AdopterRepo) -> None:
    """An answer in the working tree may name an artefact under every path its file had: the
    renames HEAD's history holds, and one the working tree makes and has not committed, as
    the change check reads a working tree (COR-062 point 10; #2108)."""
    repo = committed_adopter
    named = {"old": "docs/old.md", "mid": "docs/mid.md", "now": GUIDE, "note": "docs/a.md#n1"}
    repo.write({CONFIG: friction_config(), **SOURCE})
    repo.commit("base", {"docs/old.md": bare_guide(), "docs/a.md": collection("n1")})
    repo.git("mv", "docs/old.md", "docs/mid.md")
    repo.commit("rename the guide", files=None)
    (repo.root / "docs" / "area").mkdir()
    repo.git("mv", "docs/mid.md", GUIDE)
    repo.git("mv", "docs/a.md", "docs/area/a.md")
    assert af.working_renames(repo.root) == {GUIDE: "docs/mid.md", "docs/area/a.md": "docs/a.md"}
    repo.write({answer_path(n): answers(entry(where, at=T1)) for n, where in named.items()})
    assert _answering(repo, GUIDE) == ["mid.yaml", "now.yaml", "old.yaml"]
    assert _answering(repo, "docs/area/a.md#n1") == ["note.yaml"]


def test_before_the_first_commit_an_artefact_has_its_own_location_alone(
    make_adopter_repo: MakeAdopterRepo,
) -> None:
    repo = make_adopter_repo()
    repo.write(
        {
            CONFIG: friction_config(),
            GUIDE: bare_guide(),
            answer_path("now"): answers(entry(at=T1)),
            answer_path("old"): answers(entry("docs/old.md", at=T1)),
        }
    )
    assert af.working_renames(repo.root) == {}
    assert _answering(repo, GUIDE) == ["now.yaml"]
