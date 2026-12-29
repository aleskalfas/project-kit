"""The working tree's answers, judged as the checks judge them, for the commands that write one.

A writer keeps every live deferral it is not told is settled (COR-085 point 1). So it must
read which are live as the change check does. The names in `read` are held to history
(COR-062 point 5): one that history voids replaces nothing, and what it named is still to
keep. And an answer older than the artefact it names, one removed and added back, says
nothing to keep (COR-050 point 3).
"""

from __future__ import annotations

import contextlib
from collections.abc import Generator, Mapping
from pathlib import Path

from project_kit import answer_files as af
from project_kit.friction_discovery import Artefact
from project_kit.friction_git import BlobReader, commit_of
from project_kit.friction_history import Walker, read_history


@contextlib.contextmanager
def working_answers(
    target_root: Path, present: Mapping[str, af.AnswerFile]
) -> Generator[af.StateAnswers]:
    """The state of the working tree whose answer files are `present`, with HEAD's history
    read once. Before the first commit, and where no answer file is present, no history is
    read: an artefact has its own location alone. Ask the state inside the block."""
    head = commit_of(target_root, "HEAD") if present else None
    if head is None:
        yield af.StateAnswers(present, lambda _reader, _names: frozenset(), _own_location)
        return
    history = read_history(target_root, head)
    moved_from = af.working_renames(target_root)

    def locations(artefact: Artefact) -> tuple[str, ...]:
        """The artefact's location under every name its file had in HEAD's history, its own
        first, and, where the working tree renamed the file, under every name the path it
        was renamed from had (COR-062 point 10). An entry moved between collection files
        is not followed: its old location is none of these."""
        names = dict.fromkeys(history.names(artefact.path))
        earlier = moved_from.get(artefact.path)
        if earlier is not None:
            names.update(dict.fromkeys(history.names(earlier)))
        return tuple(af.location_of(artefact, name) for name in names)

    at_head = af.head_names(target_root)
    with contextlib.closing(BlobReader(target_root)) as blobs:
        names = af.HistoryNames(history, blobs)
        yield af.StateAnswers(
            present,
            af.WorkingNames({n: f for n, f in present.items() if n in at_head}, names).honoured,
            locations,
            predates=af.Starts(names, Walker(history, blobs)).predates,
        )


def _own_location(artefact: Artefact) -> tuple[str, ...]:
    return (af.location_of(artefact),)
