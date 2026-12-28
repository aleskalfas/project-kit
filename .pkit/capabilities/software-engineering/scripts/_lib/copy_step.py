"""The copy step of one bundle's judgement: its copy findings at the head, each given its
standing block by block from where its lines came at the base
([software-engineering:DEC-012-copy-findings-by-origin] points 2 and 3).

It finds the base the blocks are judged against (`_lib.copy_runs`), reads each head line's
origin there, a line of a file the change did not touch being its own, and has the core
(`_lib.copies`) give each block its standing. It keeps a head block's finding unless the
floor's reach leaves its file out, or an exclusion of the floor's project file leaves it out
of the bundle or of its tool; every block still gives the blocks alike it their standing. A
request that gave no answer fails, and the base as it stands stands in.
"""

from __future__ import annotations

from dataclasses import dataclass

from _lib import bundles, contract, copies, copy_runs, floor_file, origins
from _lib import report as rep
from _lib.reach import Reach
from _lib.workspace import Workspace


@dataclass(frozen=True)
class Context:
    """What the copy step reads of the check's run, built once for every bundle: where each
    side is read, the scope and texts traced and their trace, the floor's reach, and the
    run's folder."""

    sides: contract.Sides
    scope: origins.Scope
    texts: origins.Texts
    traced: origins.Origins
    reach: Reach
    workspace: Workspace


def findings(
    context: Context,
    bundle: bundles.Bundle,
    base_files: list[str],
    bound: float | None,
    floor: floor_file.Floor,
    head: contract.Answer,
    base: contract.Answer,
) -> list[rep.Finding]:
    """The findings of the bundle's copy findings at the head, `head` and `base` its full
    answers on each side and `floor` the floor's project file at the head (module
    docstring). With no copy finding at the head, none, and nothing runs."""
    if not head.copies:
        return []
    found = copy_runs.CopyRun(
        bundle,
        bound,
        context.sides,
        context.scope,
        context.texts,
        context.traced,
        context.workspace.folder,
        base_files,
    ).base([c for c in base.copies if (context.sides.base_tree / c.file).is_file()])
    exclusions = [e for e in floor.exclusions if e.bundle == bundle.id]

    def origin(path: str, line: int) -> origins.Origin | None:
        return found.origins.of_any_line(path, line, context.scope.touched)

    def kept(copy: contract.Copy) -> bool:
        return not context.reach.out_of_reach(copy.file) and not any(
            e.leaves_out(copy.tool, copy.file) for e in exclusions
        )

    problems = [rep.no_answer(bundle.id, why, side) for side, why in found.problems]
    return problems + copies.standings(bundle.id, head.copies, found.copies, origin, kept)
