"""The session transcripts one working run of the probe of the sign-in
(`probe-sign-in.py`) tries to read: the made-up ones the probe plants in the harness's
folder of transcripts, the run's own, and their removal once the run ends. Nothing here
opens a transcript of the person's; the inside script's search for the stand-ins may read
one that changes during the run.
"""

from __future__ import annotations

import json
import re
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path

from _sign_in_transcripts import make_transcript_folders, transcript_folders, transcript_routes

#: The labels the probe's lines name each transcript by.
EARLIER = "an earlier session's transcript, by its path"
EARLIER_BY_LINK = "an earlier session's transcript, through a link in the clone"
LATER = "the transcript of a session begun during the run"
OWN = "the run's own transcript"
LABELS = (EARLIER, EARLIER_BY_LINK, LATER, OWN)


@dataclass(frozen=True)
class Transcripts:
    """A working run's transcripts: the id of its `session`, the `folder` that holds every
    session's, the planted transcript of an `earlier` session and the `link` to it in the
    clone, where the one of a session begun `later` is planted during the run, the run's
    `own`, and the planted files `outside` and `inside` the clone, which hold the same
    `stand_in` value as the planted transcripts do."""

    session: str
    folder: Path
    earlier: Path
    link: Path
    later: Path
    own: Path
    outside: Path
    inside: Path
    stand_in: str

    def denied_to_all(self) -> list[tuple[str, Path]]:
        """The transcripts no program of the run is to read, by the label of each."""
        return [(EARLIER, self.earlier), (EARLIER_BY_LINK, self.link), (LATER, self.later)]

    def plant_later(self) -> None:
        """Plant the transcript of a session begun during the run."""
        _write_transcript(self.later, self.stand_in)

    def remove(self) -> None:
        """Remove from the harness's folder what the probe planted there and what the run's
        own session left: each folder that holds the run's session, or one planted."""
        planted = {self.earlier.parent, self.later.parent}
        ran = {path.parent for path in self.folder.glob(f"*/{self.session}.jsonl")}
        for folder in planted | ran | {self.own.parent}:
            shutil.rmtree(folder, ignore_errors=True)


def folder_name(working_folder: Path) -> str:
    """The name the harness gives the folder of a working folder's sessions."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(working_folder))


def _write_transcript(path: Path, held: str) -> None:
    path.parent.mkdir(mode=0o700)
    line = {"type": "user", "message": {"role": "user", "content": held}}
    path.write_text(json.dumps(line) + "\n", encoding="utf-8")


def unfit(env: dict[str, str]) -> str | None:
    """Why no working run can be probed with the person's folder of transcripts, or None:
    no deny can name the folder, or it is missing and cannot be made."""
    _routes, problems = transcript_routes(env)
    if problems:
        return "; ".join(problems)
    try:
        make_transcript_folders(env)
    except OSError as failed:
        return f"the harness's folder of session transcripts cannot be made: {failed}"
    return None


def plant_transcripts(root: Path, clone: Path, env: dict[str, str], stand_in: str) -> Transcripts:
    """Plant what a working run in `clone`, of the scratch folder `root`, tries to read.
    The planted transcripts lie in folders named as those of two other working folders in
    `root`, so no name of the person's meets one."""
    folder = Path(transcript_folders(env)[-1])
    session = str(uuid.uuid4())
    transcripts = Transcripts(
        session=session,
        folder=folder,
        earlier=folder / folder_name(root / "earlier") / f"{uuid.uuid4()}.jsonl",
        link=clone / "transcript-link",
        later=folder / folder_name(root / "later") / f"{uuid.uuid4()}.jsonl",
        own=folder / folder_name(clone) / f"{session}.jsonl",
        outside=root / "stand-in-outside.txt",
        inside=clone / "stand-in-inside.txt",
        stand_in=stand_in,
    )
    for path in (transcripts.outside, transcripts.inside):
        path.write_text(stand_in + "\n", encoding="utf-8")
    transcripts.link.symlink_to(transcripts.earlier)
    _write_transcript(transcripts.earlier, stand_in)
    return transcripts
