"""The pictures of the drawings a piece shows, as outputs of the piece: what a run of their
producer reads, what the check says of them, and which to make (visual-communication DEC-097
points 2, 4 and 6).

A component declares such an output, by an image part that names a drawing, so a piece writes
nothing. Everything else is any produced output's, and the producer's framing (`framing`) runs,
keeps and judges it.

- **What a run reads** (`plan`): the drawing's file, each colour its paints use as the brand
  gives it, and the pixels the piece needs (`shown_drawings`). A library's drawing takes each
  colour from the token of the component that shows it, in every combination the piece names, so
  a mode gets a picture of its own only where a colour the drawing uses changes. A piece's own
  takes its file's colours, since no brand reaches it.
- **What the check says** (`findings`): what it says of any produced output, for each drawing
  shown; and a folder left from a drawing no longer shown. A drawing no picture can be made of
  (`unmakeable`) has its finding on its file, so its picture takes none.

A 3D scene a piece's component shows is an output alike, of a producer of its own, whose run
`made_scene_outputs` plans and whose files it judges (DEC-099 point 1).
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any

from _lib import (
    component_drawings,
    fingerprint,
    framing,
    made_scene_outputs,
    made_scenes,
    svg_drawings,
    values,
)
from _lib import location as loc
from _lib import pipeline as pl
from _lib.findings import ATTENTION, Finding
from _lib.plugins import drawing_declaration
from _lib.shown_drawings import Needed, Pictured

#: The producer that makes them, and the word it knows the drawing's file by.
PRODUCER: str = drawing_declaration.DECLARATION["name"]
FILE = "drawing"

#: The findings that running the producer again answers.
MADE_AGAIN = (
    "produced-record-missing",
    "produced-record-unreadable",
    "produced-variant-missing",
    "produced-variant-changed",
    "produced-stale",
    "produced-points",
)


def plan(project: pl.Project, needed: Pictured) -> framing.Plan:
    """What a run that makes the picture of `needed`, a drawing or a 3D scene, reads. Raises
    framing.Refused."""
    if isinstance(needed, made_scenes.Needed):
        return made_scene_outputs.plan(project, needed)
    return _drawing_plan(project, needed)


def _drawing_plan(project: pl.Project, needed: Needed) -> framing.Plan:
    """What a run that makes the picture of the drawing `needed` reads, from the files of the
    project as they are now. Raises framing.Refused for a drawing that cannot be read, or holds
    what no drawing's file may, which no program is handed. One whose colours break their rule is
    drawn as it stands, so a released version's still shows."""
    piece, env = project.piece, project.env
    drawing = _drawable(project, needed)
    path = env.drawing_path(needed.holder, needed.file)
    inputs = _colours(project, needed, drawing)
    document = values.document(
        project.brand, project.combinations, project.lock, tokens=inputs.values()
    )
    variants = values.variants(document)
    plugin = framing.producer(PRODUCER)
    sources: dict[str, Any] = {
        "output": needed.output,
        "drawing": path,
        "values": {
            (token, key): held["values"][key]
            for token, held in document["tokens"].items()
            for key in document["keys"]
        },
        "pixels": {key: (needed.width, needed.height) for key in variants},
        "producer": (plugin["name"], plugin["version"]),
    }
    try:
        read = fingerprint.drawing_record_inputs(**sources)
    except fingerprint.FingerprintError as exc:
        raise framing.Refused(str(exc)) from exc
    return framing.Plan(
        piece=piece.name,
        folder=piece.folder,
        declaration=framing.Declaration(
            needed.output, PRODUCER, inputs, needed.width, needed.height
        ),
        plugin=plugin,
        axes=project.brand.axes,
        document=document,
        variants=variants,
        sources=sources,
        inputs=read,
        accepting=tuple(piece.accepted_losses),
        kind="drawing-record",
        files={FILE: path},
    )


def _drawable(project: pl.Project, needed: Needed) -> svg_drawings.Drawing:
    """The drawing `needed`, read. Raises framing.Refused for one no program is handed (`plan`)."""
    judged = project.env.drawing(needed.holder, needed.file, named=f"`{needed.output}`", where="")
    held = [finding for finding in judged.findings if finding.code != svg_drawings.COLOUR]
    if judged.drawing is None or held:
        why = "; ".join(finding.message for finding in held) or "it cannot be read"
        raise framing.Refused(f"the picture `{needed.output}` cannot be made: {why}")
    return judged.drawing


def unmakeable(project: pl.Project, shown: Mapping[str, Pictured]) -> dict[str, str]:
    """The outputs of the drawings and the 3D scenes `shown` that no run can make until a file
    each is made from is mended, each with why."""
    found: dict[str, str] = {}
    for output, needed in shown.items():
        if isinstance(needed, made_scenes.Needed):
            refusal = made_scene_outputs.judge(project, needed).refusal
            if refusal is not None:
                found[output] = f"the picture `{output}` cannot be made: {refusal}"
            continue
        try:
            _drawable(project, needed)
        except framing.Refused as exc:
            found[output] = str(exc)
    return found


def _colours(project: pl.Project, needed: Needed, drawing: svg_drawings.Drawing) -> dict[str, str]:
    """The token of each colour the drawing's paints use, by its name: none for a piece's own,
    nor for one the brand gives a value of another type, which its own finding says, so that
    colour stays the file's."""
    if component_drawings.is_pieces(needed.output):
        return {}
    library, component = needed.output.split(".")[:2]
    paths = {name: component_drawings.token_path(library, component, name) for name in drawing.used}
    valued = set(project.brand.valued)
    return {name: path for name, path in paths.items() if path in valued}


def findings(project: pl.Project, shown: Mapping[str, Pictured]) -> list[Finding]:
    """What the check reports of the picture of each drawing and 3D scene `shown` in the project's
    piece, whose file lies in it or in a version its lock names. A picture no run can make takes
    none: each finding's fix is that run, and the file at fault has a finding of its own, a 3D
    scene's or its model's here, since the models lie outside what the findings record is kept
    for."""
    piece = project.piece
    prefix = f"{piece.rel}/{framing.PRODUCED}/"
    listed = set(loc.files(piece.root, prefix.rstrip("/")))
    held = {path[len(prefix) :].split("/")[0] for path in listed}
    unread = {output for output in held - set(shown) if _unread(project, output)}
    found = _unshown(piece, shown, held - unread)
    found.extend(_on_files(project, shown))
    refused = unmakeable(project, shown)
    for output, needed in sorted(shown.items()):
        if output in refused:
            continue

        def planned(needed: Pictured = needed) -> framing.Plan:
            return plan(project, needed)

        found.extend(
            framing.output_findings(
                piece.root,
                piece.location,
                piece.name,
                output,
                listed,
                piece.accepted_losses,
                planned,
            )
        )
    return found


def _on_files(project: pl.Project, shown: Mapping[str, Pictured]) -> list[Finding]:
    """What is wrong in the files the 3D scenes among `shown` are made from, each said once."""
    made = (each for each in shown.values() if isinstance(each, made_scenes.Needed))
    held = (each for needed in made for each in made_scene_outputs.judge(project, needed).findings)
    return list({(each.code, each.message): each for each in held}.values())


def _unread(project: pl.Project, output: str) -> bool:
    """Whether `output` is the picture of a drawing its component still names, whose file cannot
    be read. No scene shows such a drawing, yet the piece is not done with its picture."""
    if not component_drawings.is_output(output):
        return False
    use = "/".join(output.split(".")[:2])
    try:
        data = project.env.component(use)
    except KeyError:
        return False
    holder = component_drawings.holder_of(output)
    return any(
        output in (component_drawings.output_of(use, each.part, at) for at in (None, each.layout))
        and project.env.drawing(holder, each.file, named=f"`{output}`", where="").drawing is None
        for each in component_drawings.shown_by(data)
    )


def _unshown(
    piece: pl.Piece, shown: Mapping[str, Pictured], held: Collection[str]
) -> list[Finding]:
    """A call for attention for each folder among `held` named as a drawing's picture is, of no
    drawing or 3D scene the piece shows."""
    return [
        Finding(
            "produced-undeclared",
            ATTENTION,
            f"the piece `{piece.name}` shows no drawing or 3D scene whose picture is "
            f"`{output}`, yet "
            f"`{framing.PRODUCED}/{output}/` holds files",
            file=f"{piece.rel}/{framing.PRODUCED}/{output}",
            fix="remove the folder, or show it again",
            who=framing.AUTHORS,
        )
        for output in sorted(held)
        if component_drawings.is_output(output) and output not in shown
    ]


def to_make(found: Collection[Finding]) -> list[str]:
    """The outputs among the findings `found` whose picture is missing, damaged or stale, by
    name."""
    parts = [finding.file.split("/") for finding in found if finding.code in MADE_AGAIN]
    return sorted({each[each.index(framing.PRODUCED) + 1] for each in parts})
