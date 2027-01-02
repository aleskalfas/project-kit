"""The pictures of the 3D scenes a piece shows, as outputs of the piece: what a run of their
producer reads, and what is wrong in the files it reads (visual-communication DEC-099 points 1, 2
and 5, DEC-101 point 5).

- **What a run reads** (`plan`): the 3D scene's file, each model its image names, each role it
  names as the brand gives it, and, for each size, the frame, the overhang and the title's letters
  (`made_scenes.At`). Combinations alike in all of these share one picture. The pin is named by the
  file itself, so the producer's version never rises with one.
- **Its files judged** (`judge`): the 3D scene's as any file of the piece's `pictures/`, that it
  names a pin the capability ships, and each model as `models.judge` does. Each finding fails, and
  no run makes the picture until it is mended.

A model that changed breaks nothing here: its hash is an input, so its picture is stale.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import fingerprint, framing, keys, made_scenes, models, pictures, three_pins, values
from _lib import pipeline as pl
from _lib.findings import FAILS, Finding
from _lib.names import PIECE
from _lib.plugins import made_scene_declaration
from _lib.reading import canonical_json

#: The producer that makes them, and the word it knows the 3D scene's file by. It knows each model
#: by its name, which always holds a `/`.
PRODUCER: str = made_scene_declaration.DECLARATION["name"]
FILE = "scene"

#: The labels of the findings on a file that names no pin the capability ships, and on a role the
#: 3D scene cannot read: one the brand gives no value, one of another type than a colour, and one
#: whose colour is see-through in some combination, since a colour of three.js holds no alpha.
PIN = "scene-pin"
UNKNOWN_ROLE, ROLE_TYPE, SEE_THROUGH = "unknown-role", "role-type", "scene-see-through"
COLOUR = "color"


@dataclass(frozen=True)
class Judged:
    """The files a 3D scene's picture is made from: the 3D scene's own, each model, and what is
    wrong in them."""

    path: Path
    shown: tuple[models.Model, ...]
    findings: tuple[Finding, ...]

    @property
    def refusal(self) -> str | None:
        """Why no run can make the picture, or None."""
        said = [
            f"{each.message} — {each.fix}" if each.fix else each.message for each in self.findings
        ]
        return "; ".join(said) or None


def judge(project: pl.Project, needed: made_scenes.Needed) -> Judged:
    """The files the 3D scene `needed` is made from, as they lie now."""
    assets = project.assets
    use = "/".join(needed.output.split(".")[:2])
    named = f"the component `{use}`"
    found = [*_file_findings(project, needed.file, named), *_role_findings(project, needed, use)]
    shown: list[models.Model] = []
    for name in needed.models:
        held = models.judge(assets.root, assets.location, name, named=named, where="")
        found.extend(held.findings)
        if held.model is not None:
            shown.append(held.model)
    path = project.env.drawing_path(PIECE, needed.file)
    return Judged(path, tuple(shown), tuple(found))


def _file_findings(project: pl.Project, file: str, named: str) -> list[Finding]:
    data = project.env.code_file(file, named=named)
    if isinstance(data, Finding):
        return [data]
    held = three_pins.named_by(data.decode("utf-8", "replace"))
    if held in three_pins.names():
        return []
    why = "names no pin of three.js" if held is None else f"names the pin `{held}`, which is none"
    return [
        Finding(
            PIN,
            FAILS,
            f"the 3D scene `{file}` {why} the capability ships ({', '.join(three_pins.names())})",
            file=f"{project.piece.rel}/{pictures.FOLDER}/{file}",
            fix=f'write the line `export const pin = "{three_pins.NEWEST}";` in it',
        )
    ]


def _role_findings(project: pl.Project, needed: made_scenes.Needed, use: str) -> Iterator[Finding]:
    """Each role the image names that gives the 3D scene no colour it can read."""
    for role in needed.roles:
        code, why, fix = "", "", "name a role of a colour the brand gives"
        if role not in project.brand.valued:
            code, why = UNKNOWN_ROLE, "the brand gives no value"
        elif project.brand.type_of(role) != COLOUR:
            code, why = ROLE_TYPE, "is no colour"
        elif _see_through(project, role):
            code, why = SEE_THROUGH, "is see-through, and a colour of three.js is not"
            fix = "name a role of an opaque colour, and make what it paints see-through in the file"
        if code:
            yield Finding(
                code,
                FAILS,
                f"the component `{use}` hands the 3D scene `{needed.file}` the role `{role}`, "
                f"which {why}",
                file=f"{project.piece.rel}/{pl.COMPONENTS}/{use.partition('/')[2]}.yaml",
                fix=fix,
            )


def _see_through(project: pl.Project, role: str) -> bool:
    """Whether the brand's colour `role` is see-through in a combination the piece names."""
    return any(
        project.brand.resolve(role, combination).get("alpha", 1) < 1
        for combination in project.combinations
    )


def plan(project: pl.Project, needed: made_scenes.Needed) -> framing.Plan:
    """What a run that makes the picture of the 3D scene `needed` reads, from the files of the
    project as they are now. Raises framing.Refused where one cannot be read."""
    piece = project.piece
    judged = judge(project, needed)
    if judged.refusal is not None:
        raise framing.Refused(f"the picture `{needed.output}` cannot be made: {judged.refusal}")
    inputs = {role: role for role in needed.roles}
    document = values.document(
        project.brand, project.combinations, project.lock, tokens=sorted(inputs)
    )
    made_for = {key: _at(project, needed, key) for key in document["keys"]}
    variants = _variants(document, made_for)
    plugin = framing.producer(PRODUCER)
    sources: dict[str, Any] = {
        "output": needed.output,
        "scene": judged.path,
        "models": {model.name: model.sha256 for model in judged.shown},
        "values": {
            (token, key): held["values"][key]
            for token, held in document["tokens"].items()
            for key in document["keys"]
        },
        "pixels": {key: made_for[key].pixels for key in variants},
        "rooms": {key: (*made_for[key].frame, made_for[key].overhang) for key in variants},
        "titles": {
            key: letters for key in variants if (letters := made_for[key].letters) is not None
        },
        "producer": (plugin["name"], plugin["version"]),
    }
    try:
        read = fingerprint.scene_record_inputs(**sources)
    except fingerprint.FingerprintError as exc:
        raise framing.Refused(str(exc)) from exc
    first = next(iter(variants))
    return framing.Plan(
        piece=piece.name,
        folder=piece.folder,
        declaration=framing.Declaration(needed.output, PRODUCER, inputs, *made_for[first].pixels),
        plugin=plugin,
        axes=project.brand.axes,
        document=document,
        variants=variants,
        sources=sources,
        inputs=read,
        accepting=tuple(piece.accepted_losses),
        kind="scene-record",
        files={
            FILE: judged.path,
            **{model.name: project.assets.root / model.path for model in judged.shown},
        },
        made_for={key: _handed(made_for[key]) for key in variants},
    )


def _at(project: pl.Project, needed: made_scenes.Needed, key: str) -> made_scenes.At:
    """What the picture of the combination `key` is made for. A size that does not show the 3D
    scene takes the first's that does, so it asks for no picture of its own."""
    first = min(needed.sizes, key=keys.key_order)
    return needed.sizes.get(project.size_key(key), needed.sizes[first])


def _variants(
    document: Mapping[str, Any], made_for: Mapping[str, made_scenes.At]
) -> dict[str, list[str]]:
    """The combinations whose pictures are alike, in the values and in what each is made for, each
    group under its variant key."""
    groups: dict[tuple[str, made_scenes.At], list[str]] = {}
    for key in document["keys"]:
        held = {path: token["values"][key] for path, token in document["tokens"].items()}
        groups.setdefault((canonical_json(held), made_for[key]), []).append(key)
    return {keys.variant_key(group): sorted(group, key=keys.key_order) for group in groups.values()}


def _handed(at: made_scenes.At) -> dict[str, Any]:
    """What the producer is handed of `at`, beside the pixels."""
    width, height = at.frame
    title = {} if at.title is None else {"title": at.title.handed()}
    return {"frame": {"width": width, "height": height}, "overhang": at.overhang, **title}
