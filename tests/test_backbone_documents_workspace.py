"""The documents `pkit workspace add`, `usage`, `clean`, `restore`, `pause` and `resume`
print hold their contracts (ADR-097 point 7; ADR-121; ADR-127).

Each command runs in the test's own process, in a clone of a bare remote with linked
worktrees beside it, as `tests/test_workspace_cleanup.py` builds one. The forms and keys
a short state does not reach, such as what an unattended run removed, are built through
the function the command prints them with. `tests/test_backbone_documents.py` gathers the
contracts here into its ratchet.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest

from project_kit import merged_heads, workspace_add
from project_kit import workspace_cleanup as cleanup
from project_kit import workspace_usage as usage
from project_kit import worktree_parking as parking
from project_kit.rebuilt_folders import Cleared
from tests.adopter_repo import GitRepo
from tests.backbone_documents import JSON_OPTION, document_of, invoke
from tests.document_contracts import Contract, Form, check
from tests.test_workspace_cleanup import _clone, _later, _read, _worktree

#: Every kind of keep the code gives (ADR-121 points 3 and 4).
_KEEP_KINDS = frozenset(
    {
        usage.LARGE,
        usage.OPERATION,
        usage.IGNORED,
        usage.LASTING,
        usage.MARKED,
        usage.LOCKED,
        usage.UNREACHED,
        usage.SPARSE,
        usage.FILTERED,
        usage.NESTED,
        usage.RUNNING,
        usage.RECENT,
        usage.UNREADABLE,
        usage.UNWRITABLE,
        usage.OWN,
        usage.DECLARATIONS,
        usage.UNREGISTERED,
        usage.HALF_REMOVED,
    }
)
_FINISHED = frozenset({usage.RECORDED, usage.OWN_COMMITS})
_KINDS = frozenset(cleanup.KINDS)

#: A reason an item is kept, as a worktree and a workspace entry each hold it.
KEEP = Form(
    keys={
        "kind": "str",
        "why": "str",
        "settable": "bool",
        "files": "list",
        "files[]": "object",
        "files[].path": "str",
        "files[].size": "int",
    }
)

#: What one item's removal came to, removed or kept, as a named call and an unattended
#: run each print it.
OUTCOME = Form(
    keys={
        "item": "str",
        "removed": "bool",
        "size": "int",
        "parked": "str|null",
        "why": "str",
        "kind": "str",
    }
)

#: The statistics, as `workspace usage` prints them and `workspace clean` with no item.
_STATISTICS = {
    "schema_version": "int",
    "total": "int",
    "rebuildable": "int",
    "limit": "int",
    "limit_written": "str",
    "past_limit": "bool",
    "worktrees": "list",
    "worktrees[]": "object",
    "worktrees[].item": "str",
    "worktrees[].path": "str",
    "worktrees[].exists": "bool",
    "worktrees[].branch": "str|null",
    "worktrees[].state": "str",
    "worktrees[].size": "int",
    "worktrees[].rebuildable": "int",
    "worktrees[].age_days": "int|null",
    "worktrees[].finished": "str|null",
    "worktrees[].unfinished": "str|null",
    "worktrees[].untouched": "bool",
    "worktrees[].keeps": "list",
    "worktrees[].keeps[]": "object",
    "worktrees[].takes": "list",
    "worktrees[].takes[]": "str",
    "worktrees[].repositories": "list",
    "worktrees[].repositories[]": "str",
    "entries": "list",
    "entries[]": "object",
    "entries[].item": "str",
    "entries[].size": "int",
    "entries[].age_days": "int|null",
    "entries[].old": "bool",
    "entries[].keeps": "list",
    "entries[].keeps[]": "object",
    "parked": "list",
    "parked[]": "object",
    "parked[].item": "str",
    "parked[].ref": "str",
    "parked[].size": "int",
    "parked[].stood_on": "str|null",
    "parked[].expired": "bool",
}
_STATISTICS_REFS = {"worktrees[].keeps[]": "keep", "entries[].keeps[]": "keep"}
_STATISTICS_SETS = {"keep:kind": _KEEP_KINDS, "worktrees[].finished": _FINISHED}

USAGE = Contract(
    name="pkit workspace usage --json",
    version=1,
    forms={"answer": Form(keys={**_STATISTICS, "consents": "list", "consents[]": "str"})},
    shapes={"keep": KEEP},
    refs=_STATISTICS_REFS,
    sets=_STATISTICS_SETS,
)

CLEAN = Contract(
    name="pkit workspace clean --json",
    version=1,
    forms={
        "listing": Form(keys=_STATISTICS),
        "named": Form(
            keys={
                "schema_version": "int",
                "refused": "list",
                "refused[]": "str",
                "removed": "list",
                "removed[]": "object",
                "kept": "list",
                "kept[]": "object",
                "branches_deleted": "list",
                "branches_deleted[]": "str",
            }
        ),
        "unattended": Form(
            keys={
                "schema_version": "int",
                "line": "str",
                "nothing_because": "str|null",
                "consents": "list",
                "consents[]": "str",
                "armed": "list",
                "armed[]": "str",
                "removed": "list",
                "removed[]": "object",
                "cleared": "list",
                "cleared[]": "object",
                "cleared[].item": "str",
                "cleared[].size": "int",
                "cleared[].why": "str",
                "removed_parked": "list",
                "removed_parked[]": "str",
                "kept": "list",
                "kept[]": "object",
                "half_removed": "list",
                "half_removed[]": "str",
                "said": "list",
                "said[]": "str",
                "words": "list",
                "words[]": "str",
                "warning": "list",
                "warning[]": "str",
            }
        ),
    },
    shapes={"keep": KEEP, "outcome": OUTCOME},
    refs={**_STATISTICS_REFS, "removed[]": "outcome", "kept[]": "outcome"},
    sets={**_STATISTICS_SETS, "consents[]": _KINDS, "armed[]": _KINDS},
)

ADD = Contract(
    name="pkit workspace add --json",
    version=1,
    forms={
        "added": Form(
            keys={
                "schema_version": "int",
                "added": "str",
                "commit": "str",
                "tip_of": "str",
                "registered": "str",
            }
        ),
        "refused": Form(keys={"schema_version": "int", "added": "null", "refused": "str"}),
    },
)

RESTORE = Contract(
    name="pkit workspace restore --json",
    version=1,
    forms={
        "restored": Form(
            keys={"schema_version": "int", "restored": "str", "said": "list", "said[]": "str"}
        ),
        "refused": Form(keys={"schema_version": "int", "restored": "null", "refused": "str"}),
    },
)

#: What `pause` and `resume` each said they did.
_SAID = Form(keys={"schema_version": "int", "said": "list", "said[]": "str"})

PAUSE = Contract(name="pkit workspace pause --json", version=1, forms={"answer": _SAID})
RESUME = Contract(name="pkit workspace resume --json", version=1, forms={"answer": _SAID})


@pytest.fixture(autouse=True)
def no_running_programs(monkeypatch: pytest.MonkeyPatch) -> None:
    """No running program works in any test worktree; the machine's own are not read."""
    monkeypatch.setattr(usage, "running_folders", lambda: frozenset())


def _parked(clone: GitRepo, name: str) -> GitRepo:
    """A worktree `name` with work of its own, parked in git."""
    tree = _worktree(clone, name, f"feat/{name}")
    tree.write({"draft.txt": "draft\n"})
    reading = _read(clone, now=_later())
    found = reading.worktree(name)
    assert found is not None
    parking.park(found, [], reading.now)
    return tree


def _busy_clone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> GitRepo:
    """A clone whose listing shows a worktree kept with the files that keep it, a
    finished one with a repository and a worktree in its workspace that go with it, a
    workspace entry kept and one not, and a parked copy; the test runs in it."""
    clone = _clone(tmp_path)
    tree = _worktree(clone, "wt-kept", "feat/kept")
    tree.commit("ignore", {".gitignore": "secret.env\n"})
    tree.write({"secret.env": "TOKEN=1\n", ".agent-workspace/notes.txt": "n\n"})
    clone.write({".agent-workspace/old.txt": "x\n", ".agent-workspace/kept/.pkit-keep": ""})
    _parked(clone, "wt-parked")
    done = _worktree(clone, "wt-done", "feat/done")
    GitRepo.init(done.root / ".agent-workspace" / "scratch")
    review = done.root / ".agent-workspace" / "wt-review"
    clone.git("worktree", "add", "-q", "--detach", str(review))
    assert merged_heads.record(clone.root, "feat/done", done.head()) is None
    monkeypatch.setattr(usage, "ACTIVE_SECONDS", 0)
    monkeypatch.chdir(clone.root)
    return clone


def test_the_workspace_usage_document_holds_its_contract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _busy_clone(tmp_path, monkeypatch)
    printed = document_of(invoke("workspace", "usage", JSON_OPTION))
    check(
        USAGE,
        {"answer": [printed]},
        enumerations={"keep:kind": _KEEP_KINDS, "worktrees[].finished": _FINISHED},
    )


def _run() -> dict[str, Any]:
    """An unattended run's document holding each of its lists."""
    gone = cleanup.Removed("wt-done", True, size=10, parked="refs/pkit/parked/wt-done/1")
    kept = cleanup.Removed("wt-held", False, why="locked: git's lock is on it")
    return cleanup.Run(
        removed_worktrees=[gone],
        removed_entries=[cleanup.Removed("entry:./old.txt", True, size=2)],
        cleared=[Cleared("wt-full", 5, "cache could not be deleted: permission denied")],
        removed_parked=["parked:wt-old@1"],
        kept=[kept],
        said=["stopped finished-worktrees in this clone"],
        words=["Finished worktrees are removed at the next landing."],
        warning=["[warn] the clone takes 6GB, past the limit of 5GB"],
        consents=[cleanup.FINISHED],
        armed=[cleanup.FINISHED],
        half_removed=["wt-half"],
    ).as_json()


def _named() -> dict[str, Any]:
    """A named call's document holding each of its lists."""
    return cleanup.named_document(
        cleanup.Named(
            removed=[cleanup.Removed("wt-word", True, size=10, parked="refs/pkit/parked/x/1")],
            kept=[cleanup.Removed("branch:feat/x", False, why="its worktree was not removed")],
            branches=["feat/word"],
            refused=["wt-other: the latest listing did not show it"],
        )
    )


def test_the_workspace_clean_document_holds_its_contract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _busy_clone(tmp_path, monkeypatch)
    listing = document_of(invoke("workspace", "clean", JSON_OPTION))
    refused = invoke("workspace", "clean", "wt-unlisted", JSON_OPTION)
    unattended = document_of(invoke("workspace", "clean", "--unattended", JSON_OPTION))
    check(
        CLEAN,
        {
            "listing": [listing],
            "named": [document_of(refused), _named()],
            "unattended": [unattended, _run()],
        },
        enumerations={
            "keep:kind": _KEEP_KINDS,
            "worktrees[].finished": _FINISHED,
            "consents[]": _KINDS,
            "armed[]": _KINDS,
        },
    )


def test_the_workspace_add_document_holds_its_contract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(workspace_add.SANDBOX_VARIABLE, raising=False)
    monkeypatch.setattr(workspace_add, "FIRST_PROCESS", tmp_path / "no-such-process")
    monkeypatch.chdir(_clone(tmp_path).root)
    added = document_of(invoke("workspace", "add", "412", JSON_OPTION))
    refused = invoke("workspace", "add", "412", JSON_OPTION)
    assert refused.exit_code == 1
    check(ADD, {"added": [added], "refused": [document_of(refused)]})


def test_the_workspace_restore_document_holds_its_contract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _clone(tmp_path)
    tree = _parked(clone, "wt-back")
    clone.git("worktree", "remove", "--force", str(tree.root))
    monkeypatch.chdir(clone.root)
    restored = document_of(invoke("workspace", "restore", "wt-back", JSON_OPTION))
    refused = invoke("workspace", "restore", "wt-never", JSON_OPTION)
    assert refused.exit_code == 1
    check(RESTORE, {"restored": [restored], "refused": [document_of(refused)]})


def test_the_workspace_pause_and_resume_documents_hold_their_contracts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clone = _clone(tmp_path)
    monkeypatch.chdir(clone.root)
    paused = document_of(invoke("workspace", "pause", cleanup.FINISHED, JSON_OPTION))
    resumed = document_of(invoke("workspace", "resume", JSON_OPTION))
    nothing = document_of(invoke("workspace", "resume", JSON_OPTION))
    check(PAUSE, {"answer": [paused]})
    check(RESUME, {"answer": [resumed, nothing]})


CONTRACTS: Mapping[str, tuple[Contract, ...]] = {
    "workspace add": (ADD,),
    "workspace usage": (USAGE,),
    "workspace clean": (CLEAN,),
    "workspace restore": (RESTORE,),
    "workspace pause": (PAUSE,),
    "workspace resume": (RESUME,),
}
