"""One run of the command a point's entry names, through the backbone's means (COR-052 point 8;
ADR-111): the call, the envelope it answers, and the one document the command printed. What
that document means is its point's: `_lib.contract` for the floor's bundles, and
`_lib.libraries_packages` and `_lib.libraries_registry` for the check of libraries."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Mapping
from typing import Any, Callable

from _lib import backbone

#: The version of the envelope of the backbone's means this reading understands.
ENVELOPE_VERSION = 1

Runner = Callable[..., "subprocess.CompletedProcess[Any]"]


def run_entry(
    point: str,
    entry_id: str,
    data: Mapping[str, Any],
    *,
    bound: float | None = None,
    run: Runner = backbone.run,
) -> Mapping[str, Any]:
    """The envelope the means answers for one call of the entry's command, with `data`
    on its standard input. No envelope it can read is returned as one that gave no
    answer, with why, so the caller reads every call alike."""
    argv = ["pkit", "connections", "run", point, entry_id]
    if bound is not None:
        argv.extend(["--bound", f"{bound:g}"])
    try:
        proc = run(argv, input=json.dumps(data), capture_output=True, text=True, check=False)
    except FileNotFoundError:
        return {"ending": "not-started", "why": "`pkit` is not on PATH"}
    try:
        envelope = json.loads(proc.stdout or "")
    except ValueError:
        envelope = None
    if not isinstance(envelope, Mapping):
        detail = (proc.stderr or "").strip().splitlines()
        return {
            "ending": "no-envelope",
            "why": f"`{' '.join(argv)}` exited {proc.returncode} without its envelope"
            + (f": {detail[-1]}" if detail else ""),
        }
    if envelope.get("schema_version") != ENVELOPE_VERSION:
        return {
            "ending": "no-envelope",
            "why": f"the means answered envelope version {envelope.get('schema_version')!r}; "
            f"this check reads {ENVELOPE_VERSION}",
        }
    return envelope


def printed(envelope: Mapping[str, Any]) -> Mapping[str, Any] | str:
    """The one JSON document the command printed, or why there is none: the run ended any
    other way than `answered`, or it printed something else."""
    if envelope.get("ending") != "answered":
        why = envelope.get("why") or f"the run ended {envelope.get('ending')!r}"
        tail = str(envelope.get("stderr_tail") or "").strip()
        return f"{why}" + (f" (it said: {tail.splitlines()[-1]})" if tail else "")
    output = envelope.get("output")
    try:
        document = json.loads(output) if isinstance(output, str) else None
    except ValueError:
        document = None
    if not isinstance(document, Mapping):
        return "it printed something other than one JSON document"
    return document
