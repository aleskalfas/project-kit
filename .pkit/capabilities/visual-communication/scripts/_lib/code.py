"""Written code: a brand written out by a code writer, as the project's declaration asks
(visual-communication DEC-002 point 1, DEC-005 points 7 to 9, DEC-006 points 4, 5 and 8).

- **The declaration** is `code/<name>.yaml` in the location (format `code`): the code
  writer, the form of its spelling, the brand, a lock of the brand and what it builds on,
  where the code goes (`out`), and optionally a `prefix` and the losses a person
  accepted. Its name is the file's name. A writer whose declaration says `prefix: False`
  keeps each token path as the brand exports it, and a declaration naming one is refused.
- **Where the code goes.** `out` is a file of the project's tree. It is refused outside
  the repository, under `.pkit/`, under a hidden folder, reached through a link, as a
  folder, in the location's library folder, whose copies only the command that brings a
  shipped library in writes (DEC-002 point 9, DEC-013 point 5), in its folder of
  declarations, where the record would read as one, in its folder of pieces, and in its
  folder of series, which holds what a person or a series' command writes (DEC-085
  point 1). Its record lies beside it, `<out>.record.yaml` (format `code-record`). The
  CRLF line endings a checkout may give the code are read as the LF it was written with,
  by the check and by a run alike (`as_written`), so a run leaves such code as it is.
- **The lock is the declaration's,** which a person moves on purpose (DEC-005 point 7).
  The command reads the brand at the versions it names, and never moves it.
- **A run** resolves every token the brand exports, and every other role of the
  component libraries the lock names at the brand's value or its default (DEC-008 point
  5), the tokens of the brand's own components and of its chain's among them (DEC-044
  point 1), in every combination of the brand's axes whose kind the writer's declaration spells,
  each other axis at its default (the values document, version 2), and each picture role
  the brand gives a file. It knows its losses before the writer runs: each token of a type
  the writer's declaration has no form for in the declaration's form is left out, such as
  a picture role in CSS or in form 1 of JSON (DEC-025 point 4), and each other token an axis
  of another kind changes, such as a size, is written at that axis's default (DEC-021 point
  8), and so is each colour with a gradient in its plain colour, a loss found in the brand,
  since the document holds no gradient (DEC-095 point 7), and the brand's glass alike
  (DEC-100 point 3). A box's shadow is left out by every writer, a loss found in the brand
  too (DEC-098 point 5). Each is reported unless the declaration accepts it. The writer gets
  the rest. The command writes the code, then its record: the fingerprint, form 1, over the
  declaration file, each value written in each combination, and the writer's version
  (`fingerprint.code_record_inputs`); the hash of the code; and what is only recorded. It
  writes the two as one change: where a write fails, both are as they were before the run,
  or each file the run could not put back is named, so the check never reads new code beside
  its old record as code edited by hand. Where the record verifies and the code is what it
  would write, nothing is written.
- **A writer of a brand's layers** (DEC-091), whose declaration says it reads them, is
  handed them beside the document of values (`layers`), once the engine has checked that,
  merged, they resolve to exactly that document in every combination; where one token does
  not, the declaration is refused, naming it and the combination (`layer_resolution`). The
  record's fingerprint then compares the layers too. Such a writer's declaration names the
  ending of its file's name, `folder`: `out` must end in it, and the writer's other files
  lie in a folder beside `out`, which the record names with their hashes, and which the
  writer owns alone (`written_files`). A token of a type whose files the writer leaves out
  (`files-left-out`), such as a font family's, is reported as a loss known before it runs.
- **The findings** (DEC-006 points 4 and 8): a record missing beside the code, or naming
  code that is missing, fails; code stale by a value or by its declaration fails, and so
  does code that differs from what was written; code stale only by its writer's version
  asks for attention, since its values still hold; neither the code nor its record
  present is a fact naming the command. A loss nobody accepted asks for attention (DEC-005
  point 9). A declaration the capability cannot read as one, by its binding or its shape,
  gets no finding here: the check's binding rule and the core's data validation report it.

Reads the location's files; imports a code writer only when it runs.
"""

from __future__ import annotations

import platform
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from _lib import (
    fingerprint,
    keys,
    layer_resolution,
    layers,
    libraries,
    records,
    series,
    shadows,
    tokens,
    values,
    written_files,
)
from _lib import location as loc
from _lib.files import (
    FORMAT,
    Change,
    FileError,
    binding_problem,
    read_bound,
    schema_of,
    shape_problems,
)
from _lib.findings import ATTENTION, DID, FACT, FAILS, Finding
from _lib.libraries import FOUNDATIONS
from _lib.names import is_name
from _lib.plugins import seam
from _lib.reading import ReadError, load_yaml, read_yaml, sha256
from _lib.written_files import as_written

#: The folder of the location that holds the declarations, one file each.
FOLDER = "code"

#: What follows `out` in the name of the record beside the code.
RECORD_SUFFIX = ".record.yaml"

#: Who acts on a finding that asks for attention.
WHO = "the project, which keeps the declaration"


class CodeRefused(Exception):
    """Written code that cannot be written or checked; the message says why and what to do."""


@dataclass(frozen=True)
class Declaration:
    """A declaration of written code, as `code/<name>.yaml` gives it.

    - `file`: its path, relative to the project root.
    - `accepted`: each loss a person accepted, as `(plugin, what)`.
    """

    name: str
    file: str
    writer: str
    form: int
    brand: str
    lock: dict[str, str]
    out: str
    prefix: str | None
    accepted: frozenset[tuple[str, str]]

    @property
    def record(self) -> str:
        """The record's path, relative to the project root."""
        return f"{self.out}{RECORD_SUFFIX}"

    @property
    def command(self) -> str:
        return f"pkit visual write-code {self.name}"


@dataclass(frozen=True)
class Plan:
    """What a run of the writer is handed, and what its record compares.

    - `writer`: the code writer's declaration (`seam`).
    - `axes`: each axis of the brand of a kind the writer spells, `{kind, modes, default}`,
      its modes in declared order. Every other axis is taken at its default.
    - `document`: the values document the writer gets: the tokens it has a form for, in
      each combination of those axes.
    - `losses`: each token left out, or written at the default of an axis the writer does
      not spell, or whose files it leaves out, whether a person accepted it or not.
    - `sources`: what the record's input set is worked out from, but the writer.
    - `layers`: the brand's layers, for a writer that reads them, checked to resolve to
      exactly `document`; else None (DEC-091 point 4).
    """

    declaration: Declaration
    writer: Mapping[str, Any]
    axes: dict[str, dict[str, Any]]
    document: dict[str, Any]
    losses: tuple[seam.Loss, ...]
    sources: dict[str, Any]
    layers: dict[str, Any] | None = None

    @property
    def folder(self) -> str | None:
        """The folder beside the code that holds the writer's other files, relative to the
        project root, for a writer that writes one; else None."""
        ending = self.writer.get("folder")
        return None if ending is None else written_files.folder_of(self.declaration.out, ending)

    @property
    def unaccepted(self) -> list[seam.Loss]:
        """The losses the declaration does not accept."""
        return [
            loss
            for loss in self.losses
            if (loss.plugin, loss.what) not in self.declaration.accepted
        ]

    @property
    def inputs(self) -> list[fingerprint.Input]:
        """The record's inputs, form 1, with the writer's version now."""
        return fingerprint.code_record_inputs(
            **self.sources, writer=(self.writer["name"], self.writer["version"])
        )


@dataclass(frozen=True)
class Written:
    """What a run wrote: the code's and its record's paths, relative to the project root,
    whether it wrote them or found them up to date, and the losses nobody accepted."""

    code: str
    record: str
    changed: bool
    losses: tuple[seam.Loss, ...]


# --- the declarations ---------------------------------------------------------------------------


def file_of(location: str, name: str) -> str:
    """The declaration `name`'s path, relative to the project root."""
    return f"{location}/{FOLDER}/{name}.yaml"


def names(root: Path, location: str) -> list[str]:
    """The names of the location's declarations, as git sees its files, in name order: each
    YAML file directly in its `code/` folder."""
    prefix = f"{location}/{FOLDER}/"
    found = []
    for rel in loc.files(root, f"{location}/{FOLDER}"):
        rest = rel[len(prefix) :]
        if "/" not in rest and rest.endswith(".yaml"):
            found.append(rest[: -len(".yaml")])
    return sorted(found)


def read(root: Path, location: str, name: str) -> Declaration:
    """The declaration `name`, read and checked as the command needs it: bound to `code`,
    of its schema's shape, and with an `out` the rules allow. Raises CodeRefused."""
    if not is_name(name):
        raise CodeRefused(
            f"`{name}` is not the name of a declaration, which takes lower-case words of "
            f"letters and digits joined by hyphens"
        )
    rel = file_of(location, name)
    path = root / rel
    if not path.is_file():
        raise CodeRefused(
            f"there is no declaration {rel}: write one, naming the writer, the form, the "
            f"brand, its lock and `out`"
        )
    try:
        data = read_bound(path, "code")
    except (ReadError, FileError) as exc:
        raise CodeRefused(str(exc)) from exc
    problems = shape_problems(data, "code")
    if problems:
        raise CodeRefused(
            f"{rel} does not hold the schema `{schema_of('code')}`: " + "; ".join(problems)
        )
    declaration = _parsed(name, rel, data)
    if declaration is None:  # the schema holds every field `_parsed` reads
        raise CodeRefused(f"{rel} cannot be read as a declaration of written code")
    problem = out_problem(root, location, declaration.out)
    if problem is not None:
        raise CodeRefused(f"{rel}: `out: {declaration.out}` {problem}")
    return declaration


def out_problem(root: Path, location: str, out: str) -> str | None:
    """Why the code cannot go to `out`, a path relative to the project root, or None."""
    if out in ("", "."):
        return "names no file"
    found = loc.shape_problem(out)
    if found is not None:
        return found
    for folder, why in (
        (libraries.FOLDER, "lies in the library folder, whose copies `pkit visual add` writes"),
        (FOLDER, "lies in the folder of declarations, where its record would read as one"),
        # The location's folder of pieces (`pipeline.PIECES`, not imported: a command that
        # writes code measures no text).
        ("pieces", "lies in the folder of pieces, whose files the piece's commands write"),
        (
            series.FOLDER,
            "lies in the folder of series, whose files a person and the series' commands write",
        ),
    ):
        inside = f"{location}/{folder}"
        if out == inside or out.startswith(f"{inside}/"):
            return why
    for rel in (out, f"{out}{RECORD_SUFFIX}"):
        target = root / rel
        for path in (target, *target.parents):
            if path == root:
                break
            if path.is_symlink():
                return f"is reached through the link {path.relative_to(root).as_posix()}"
        if target.is_dir():
            return f"is a folder where a file belongs: `{rel}`"
    return None


def _parsed(name: str, rel: str, data: Mapping[str, Any]) -> Declaration | None:
    """The declaration in `data`, or None where a field it needs is not of its shape."""
    writer, form, brand = data.get("writer"), data.get("form"), data.get("brand")
    lock, out, prefix = data.get("lock"), data.get("out"), data.get("prefix")
    if not (
        isinstance(writer, str)
        and isinstance(form, int)
        and not isinstance(form, bool)
        and is_name(brand)
        and isinstance(lock, Mapping)
        and all(isinstance(k, str) and isinstance(v, str) for k, v in lock.items())
        and isinstance(out, str)
        and (prefix is None or is_name(prefix))
    ):
        return None
    accepted = data.get("accept-losses") or []
    if not isinstance(accepted, list):
        return None
    return Declaration(
        name=name,
        file=rel,
        writer=writer,
        form=form,
        brand=str(brand),
        lock=dict(lock),
        out=out,
        prefix=prefix,
        accepted=frozenset(
            (entry["plugin"], entry["what"])
            for entry in accepted
            if isinstance(entry, Mapping) and "plugin" in entry and "what" in entry
        ),
    )


# --- a run --------------------------------------------------------------------------------------


def plan(
    root: Path, location: str, declaration: Declaration, held: libraries.Held | None = None
) -> Plan:
    """What the declaration's writer would be handed now, its losses and its record's
    sources: the brand read at the versions the lock names, of what the location holds, or
    of `held` where given. Raises CodeRefused."""
    try:
        writer = seam.declaration(declaration.writer, seam.CODE_WRITER)
    except seam.PluginError as exc:
        raise CodeRefused(f"{declaration.file}: {exc}") from exc
    if declaration.form not in writer.get("forms", ()):
        forms = ", ".join(str(form) for form in writer.get("forms", ()))
        raise CodeRefused(
            f"{declaration.file}: the {writer['name']} writer {writer['version']} writes "
            f"form {forms}, not form {declaration.form}"
        )
    if declaration.prefix is not None and not writer.get("prefix", True):
        raise CodeRefused(
            f"{declaration.file}: the {writer['name']} writer takes no `prefix`, since a token "
            f"path stays as the brand exports it: remove `prefix: {declaration.prefix}`"
        )
    problem = folder_problem(root, declaration.out, writer)
    if problem is not None:
        raise CodeRefused(f"{declaration.file}: `out: {declaration.out}` {problem}")
    brand = _brand(root, location, declaration, held)
    spells = writer.get("axis-kinds", ())
    ordered = sorted(brand.axes.values(), key=lambda axis: axis.name)
    axes = {
        axis.name: {"kind": axis.kind, "modes": list(axis.modes), "default": axis.default}
        for axis in ordered
        if axis.kind in spells
    }
    at_default = [axis for axis in ordered if axis.kind not in spells]
    combinations = keys.combinations(
        {name: axis["modes"] for name, axis in axes.items()}, brand.axes
    )
    document = values.document(brand, combinations, declaration.lock)
    kinds = kinds_of(writer, declaration.form)
    written = {path: token for path, token in document["tokens"].items() if token["type"] in kinds}
    form = f"form {declaration.form} of the {writer['name']} writer"
    losses = (
        tuple(
            seam.Loss(
                writer["name"],
                path,
                seam.LEFT_OUT,
                f"{form} has no form for a {token['type']} value",
            )
            for path, token in document["tokens"].items()
            if path not in written
        )
        + tuple(
            seam.Loss(
                writer["name"],
                path,
                seam.APPROXIMATED,
                f"{form} spells no {' or '.join(sorted({axis.kind for axis in by}))} axis, so it "
                f"writes the value at "
                + " and ".join(f"`{axis.name}`'s default, `{axis.default}`" for axis in by),
            )
            for path, by in _changed_by(brand, written, at_default).items()
        )
        + _files_left_out(writer, form, written)
        + _gradients_left_out(writer, form, brand, combinations, written)
        + _glass_left_out(writer, form, brand, combinations, written)
        + _shadows_left_out(writer, form, brand)
    )
    handed = {**document, "tokens": written}
    layered = _layers(declaration, brand, handed) if writer.get("layers") else None
    sources = {
        "name": declaration.name,
        "declaration": root / declaration.file,
        "values": {
            (path, key): value
            for path, token in written.items()
            for key, value in token["values"].items()
        },
        "layers": None if layered is None else (declaration.brand, layered),
    }
    return Plan(
        declaration=declaration,
        writer=writer,
        axes=axes,
        document=handed,
        losses=losses,
        sources=sources,
        layers=layered,
    )


def folder_problem(root: Path, out: str, writer: Mapping[str, Any]) -> str | None:
    """Why the writer `writer`, which writes a folder beside its file, cannot write `out`
    and that folder; None for a writer that writes none, or where it can (DEC-091 point
    1)."""
    ending = writer.get("folder")
    return None if ending is None else written_files.out_problem(root, out, ending)


def _files_left_out(
    writer: Mapping[str, Any], form: str, written: Mapping[str, Mapping[str, Any]]
) -> tuple[seam.Loss, ...]:
    """A loss for each token of a type whose files the writer leaves out while it writes
    its value, such as a font family's, which DTCG has no type for (DEC-091 point 5)."""
    left_out = writer.get("files-left-out", ())
    return tuple(
        seam.Loss(
            writer["name"],
            path,
            seam.LEFT_OUT,
            f"{form} gives a {token['type']} value and leaves out its files, which it has no "
            f"form for",
        )
        for path, token in written.items()
        if token["type"] in left_out
    )


def _gradients_left_out(
    writer: Mapping[str, Any],
    form: str,
    brand: tokens.Brand,
    combinations: Iterable[Mapping[str, str]],
    written: Mapping[str, Mapping[str, Any]],
) -> tuple[seam.Loss, ...]:
    """A loss for each colour written whose role the brand gives a gradient in one of
    `combinations`: every code writer writes the plain colour, since the document of values it
    is handed holds no gradient, so the brand says which it loses (DEC-095 point 7)."""
    every = list(combinations)
    return tuple(
        seam.Loss(
            writer["name"],
            path,
            seam.APPROXIMATED,
            f"{form} writes a colour's plain value, and the brand gives this one a gradient "
            f"beside it",
        )
        for path in written
        if any(brand.gradients_of(path, combination) for combination in every)
    )


def _glass_left_out(
    writer: Mapping[str, Any],
    form: str,
    brand: tokens.Brand,
    combinations: Iterable[Mapping[str, str]],
    written: Mapping[str, Mapping[str, Any]],
) -> tuple[seam.Loss, ...]:
    """A loss for each colour written that is glass in one of `combinations`: every code writer
    writes the plain colour, which the document of values holds alone (DEC-100 point 3)."""
    every = list(combinations)
    return tuple(
        seam.Loss(
            writer["name"],
            path,
            seam.APPROXIMATED,
            f"{form} writes a colour's plain value, and the brand gives this one as glass, whose "
            f"blur and tint it leaves out",
        )
        for path in written
        if any(brand.glass_of(path, combination) is not None for combination in every)
    )


def _shadows_left_out(
    writer: Mapping[str, Any], form: str, brand: tokens.Brand
) -> tuple[seam.Loss, ...]:
    """A loss for each shadow the brand gives: the document of values holds none, so the brand
    says which every code writer leaves out (DEC-098 point 5)."""
    return tuple(
        seam.Loss(writer["name"], path, seam.LEFT_OUT, f"{form} writes no box's shadow")
        for path in brand.roles
        if brand.type_of(path) == shadows.SHADOW
    )


def _layers(
    declaration: Declaration, brand: tokens.Brand, document: Mapping[str, Any]
) -> dict[str, Any]:
    """The brand's layers, flattened along its chain, holding each token of `document`,
    once checked to resolve to exactly it in every combination it holds (DEC-091 points 3
    and 4). Raises CodeRefused, naming the first token and combination that does not, as a
    loss known before the writer runs."""
    layered = layers.of(brand, document["tokens"])
    found = layer_resolution.first_difference(layered, document)
    if found is not None:
        raise CodeRefused(
            f"{declaration.file}: the brand's layers, merged in the order its sets and modes "
            f"take, give `{found.path}` otherwise than the brand resolves it at `{found.key}`: "
            f"{found.why}. Give `{found.path}` its value in the brand's own files where its "
            f"sets and modes meet, so the two agree"
        )
    return layered


def kinds_of(writer: Mapping[str, Any], form: int) -> tuple[str, ...]:
    """The value types the code writer's declaration `writer` has a form for in its form
    `form`: its `kinds`, or, where they differ by form, those it names for `form`. A token
    of another type is a loss known before the writer runs, such as a picture role in a
    form whose spelling has no form for a file (DEC-025 point 4)."""
    kinds = writer.get("kinds", ())
    if isinstance(kinds, Mapping):
        kinds = kinds.get(str(form), ())
    return tuple(kinds)


def _changed_by(
    brand: tokens.Brand, paths: Collection[str], axes: Iterable[tokens.Axis]
) -> dict[str, list[tokens.Axis]]:
    """Each of `paths` that one of `axes` changes, in path order, with the axes that change
    it: in some combination of the brand's axes, its value differs from its value with that
    axis at its default."""
    found: dict[str, list[tokens.Axis]] = {}
    for axis in axes:
        changed = {
            path
            for combination in brand.combinations()
            if combination[axis.name] != axis.default
            for path in paths
            if brand.resolve(path, combination)
            != brand.resolve(path, {**combination, axis.name: axis.default})
        }
        for path in changed:
            found.setdefault(path, []).append(axis)
    return dict(sorted(found.items()))


def text_of(planned: Plan) -> str:
    """The code the declaration's writer writes of `planned` to `out`. Raises CodeRefused."""
    return files_of(planned)[planned.declaration.out]


def files_of(planned: Plan) -> dict[str, str]:
    """Each file the declaration's writer writes of `planned`, by its path relative to the
    project root: `out`, and, for a writer of a brand's layers, each file of its folder
    beside it. Raises CodeRefused."""
    declaration = planned.declaration
    implementation = seam.implementation(declaration.writer)
    folder = planned.folder
    try:
        if planned.layers is None or folder is None:
            text = implementation.write(
                planned.document, planned.axes, form=declaration.form, prefix=declaration.prefix
            )
            return {declaration.out: text}
        resolver, files = implementation.write_layers(
            planned.layers, form=declaration.form, folder=folder.rpartition("/")[2]
        )
    except ValueError as exc:
        raise CodeRefused(f"the {declaration.writer} writer refused: {exc}") from exc
    return {declaration.out: resolver, **{f"{folder}/{path}": files[path] for path in files}}


def write(root: Path, location: str, name: str, *, now: datetime | None = None) -> Written:
    """Write the code the declaration `name` asks for, and its record, as one change; or
    nothing, where the record verifies and the code is what the writer writes now. Raises
    CodeRefused; WriteFailed where a write fails, the code and its record then as they
    were before the run, or named."""
    declaration = read(root, location, name)
    planned = plan(root, location, declaration)
    every = {path: text.encode("utf-8") for path, text in files_of(planned).items()}
    data = every[declaration.out]
    folder = planned.folder
    inside = (
        {}
        if folder is None
        else {path[len(folder) + 1 :]: every[path] for path in every if path != declaration.out}
    )
    taken = fingerprint.fingerprint(planned.inputs)
    code, record = root / declaration.out, root / declaration.record
    unaccepted = tuple(planned.unaccepted)
    before = _kept_files(record) if folder is not None else None
    if _up_to_date(code, record, taken, data) and (
        folder is None or written_files.up_to_date(root, folder, before, inside)
    ):
        return Written(declaration.out, declaration.record, changed=False, losses=unaccepted)
    if folder is not None:
        problem = written_files.refusal(root, folder, before, declaration.record)
        if problem is not None:
            raise CodeRefused(problem)
    kept = {
        "pkit_schema": schema_of("code-record"),
        "schema_version": FORMAT,
        "fingerprint": taken,
        "sha256": sha256(data),
        **({} if folder is None else {written_files.FILES: written_files.hashes(inside)}),
        "recorded": {
            "plugins": {planned.writer["name"]: planned.writer["version"]},
            "programs": {},
            "machine": _machine(),
            "time": _time(now),
            "capability": ".".join(map(str, libraries.installed_release())),
        },
    }
    record_text = _record_text(declaration, kept)
    change = Change(root)
    change.write(code, data)
    for path in sorted(inside):
        change.write(root / f"{folder}/{path}", inside[path])
    for path in sorted(set(before or ()) - set(inside)):
        if (root / f"{folder}/{path}").is_file():
            change.remove(root / f"{folder}/{path}")
    change.write(record, record_text.encode("utf-8"))
    change.commit()
    return Written(declaration.out, declaration.record, changed=True, losses=unaccepted)


def _brand(
    root: Path, location: str, declaration: Declaration, held: libraries.Held | None
) -> tokens.Brand:
    """The declaration's brand, read at the versions its lock names, over its base when it
    builds on one, against the roles of the libraries the lock names: the shared roles of
    the foundations it locks, the own roles of each component library it locks, and the
    component tokens of each library and brand it locks, which the code then holds at the
    brand's values or their defaults (DEC-008 point 5, DEC-044 point 1). Raises
    CodeRefused."""
    held = libraries.Held(root, location) if held is None else held
    reached = _check_lock(held, declaration)
    brand_version = libraries.Version.parse(declaration.lock[declaration.brand])
    if held.library(declaration.brand, brand_version).kind != "brand":
        raise CodeRefused(
            f"{declaration.file}: `brand: {declaration.brand}` names a library that is not a brand"
        )
    if FOUNDATIONS not in reached:
        raise CodeRefused(
            f"{declaration.file}: the brand {held.said(declaration.brand)} builds on no "
            f"`{FOUNDATIONS}`, "
            f"which declares the roles it gives values"
        )
    folders = {
        name: held.folders[name][libraries.Version.parse(version)]
        for name, version in declaration.lock.items()
    }
    try:
        scope = tokens.read_scope(folders, root=root, placed=held.places)
        return tokens.read_brand(
            folders[declaration.brand],
            scope,
            fonts=root / location / "fonts",
            root=root,
            locked=folders,
            name=declaration.brand,
        )
    except tokens.TokenError as exc:
        raise CodeRefused(
            f"the brand {held.said(declaration.brand, brand_version)} cannot be resolved: {exc}"
        ) from exc


def _check_lock(held: libraries.Held, declaration: Declaration) -> set[str]:
    """The libraries the code needs, the brand and every library it builds on, once the
    lock is checked to name each, and every other library it names, at a version the
    project holds and the capability reads, fitting together: the code holds the roles of
    each library the lock names (DEC-008 point 5). Raises CodeRefused, naming the first
    fault."""
    lock, file = declaration.lock, declaration.file
    pending, seen = [declaration.brand, *sorted(lock)], set()
    found: dict[str, libraries.Library] = {}
    needs: list[tuple[libraries.Library, libraries.BuildsOn]] = []
    while pending:
        name = pending.pop(0)
        if name in seen:
            continue
        seen.add(name)
        if name not in lock:
            raise CodeRefused(
                f"{file}: the lock names no version of {held.said(name)}, which the code needs: "
                f"add "
                f"it, at the version the code should hold"
            )
        try:
            version = libraries.Version.parse(lock[name])
        except ValueError as exc:
            raise CodeRefused(
                f"{file}: the lock names `{name}: {lock[name]}` of {held.said(name)}: {exc}"
            ) from exc
        if version not in held.folders.get(name, {}):
            raise CodeRefused(
                f"{file}: the lock names {held.said(name, version)}, which the project does not "
                f"hold: "
                f"bring it in, or move the lock"
            )
        why = held.unreadable(name, version)
        if why is not None:
            raise CodeRefused(
                f"{file}: the lock names {held.said(name, version)}, which cannot be read: {why}"
            )
        library = found[name] = held.library(name, version)
        for need in library.builds_on:
            needs.append((library, need))
            pending.append(need.name)
    for library, need in needs:
        locked = libraries.Version.parse(lock[need.name])
        if locked.major != need.major:
            raise CodeRefused(
                f"{file}: the lock does not fit: {held.said(library.name, library.version)} builds "
                f"on {held.said(need.name)} {need.major}, but the lock names "
                f"{held.said(need.name, locked)}"
            )
    reached, todo = set(), [declaration.brand]
    while todo:
        name = todo.pop()
        if name not in reached:
            reached.add(name)
            todo.extend(need.name for need in found[name].builds_on)
    return reached


def _kept_files(record: Path) -> dict[str, str] | None:
    """The files the record at `record` names in the writer's folder, with their hashes, or
    None where it is missing, cannot be read or names none."""
    if not record.is_file():
        return None
    try:
        return written_files.recorded(records.read(record, "code-record"))
    except records.RecordError:
        return None


def _up_to_date(code: Path, record: Path, taken: Mapping[str, Any], data: bytes) -> bool:
    """Whether the record beside the code holds the fingerprint just taken and the hash of
    `data`, and the code, read as written (`as_written`), is `data`."""
    if not (code.is_file() and record.is_file()):
        return False
    try:
        kept = records.read(record, "code-record")
    except records.RecordError:
        return False
    return (
        kept.get("fingerprint") == taken
        and kept.get("sha256") == sha256(data)
        and as_written(code) == data
    )


def _record_text(declaration: Declaration, record: Mapping[str, Any]) -> str:
    """The record as YAML, its time quoted, read back to be sure it holds what was meant.
    Raises CodeRefused otherwise."""
    comment = (
        f"The record of the code `{declaration.command}` writes to {declaration.out}: "
        f"write it again, never edit it."
    )
    text = records.text(records.quoted_time(record), [comment], apart=False)
    if load_yaml(text, declaration.record) != record:
        raise CodeRefused(f"the record {declaration.record} does not read back as it was meant")
    return text


def _machine() -> str:
    found = " ".join(part for part in (platform.system().lower(), platform.machine()) if part)
    return found or "unknown"


def _time(now: datetime | None) -> str:
    moment = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


# --- the findings -------------------------------------------------------------------------------


def findings(root: Path, location: str) -> list[Finding]:
    """What the check finds about the written code the location's declarations ask for
    (DEC-006 points 4 and 8, DEC-005 point 9), declaration by declaration."""
    found: list[Finding] = []
    for name in names(root, location):
        found.extend(_findings_of(root, location, name))
    return found


def _findings_of(root: Path, location: str, name: str) -> list[Finding]:
    rel = file_of(location, name)
    if not is_name(name):
        return [
            Finding(
                "code-name",
                FAILS,
                f"`{name}` is not the name of a declaration, which takes lower-case words of "
                f"letters and digits joined by hyphens",
                file=rel,
                fix="rename the file",
            )
        ]
    try:
        data = read_yaml(root / rel)
    except ReadError:
        return []
    if binding_problem(data, "code") is not None:
        return []
    declaration = _parsed(name, rel, data)
    if declaration is None:
        return []
    problem = out_problem(root, location, declaration.out) or _writer_folder_problem(
        root, declaration
    )
    if problem is not None:
        return [
            Finding(
                "code-out",
                FAILS,
                f"`out: {declaration.out}` {problem}",
                file=rel,
                where="out",
                fix="name a file of the project's tree in `out`",
            )
        ]
    try:
        planned = plan(root, location, declaration)
    except CodeRefused as exc:
        return [
            Finding(
                "code-unchecked",
                FAILS,
                f"the code `{name}` declares cannot be checked: {exc}",
                file=rel,
                fix=f"mend the declaration, then run `{declaration.command}`",
            )
        ]
    return [*_losses(planned), *_written(root, planned)]


def _losses(planned: Plan) -> list[Finding]:
    declaration = planned.declaration
    return [
        Finding(
            "code-loss",
            ATTENTION,
            f"the code `{declaration.name}` {DID[loss.did]} `{loss.what}`: {loss.why}",
            file=declaration.file,
            where=loss.what,
            fix=(
                f"accept the loss under `accept-losses` (plugin `{loss.plugin}`, what "
                f"`{loss.what}`, and why), or have the code read the value another way"
            ),
            who=WHO,
        )
        for loss in planned.unaccepted
    ]


def _written(root: Path, planned: Plan) -> list[Finding]:
    """The findings on the code and its record."""
    declaration = planned.declaration
    fix = f"run `{declaration.command}`"
    code, record = root / declaration.out, root / declaration.record
    if not code.is_file() and not record.is_file():
        return [
            Finding(
                "code-not-written",
                FACT,
                f"the code `{declaration.name}` declares is not written here: neither "
                f"{declaration.out} nor its record is present",
                file=declaration.file,
                fix=fix,
            )
        ]
    if not record.is_file():
        return [
            Finding(
                "code-record-missing",
                FAILS,
                f"{declaration.out} has no record beside it, so nothing says what it was "
                f"written from",
                file=declaration.out,
                fix=fix,
            )
        ]
    if not code.is_file():
        return [
            Finding(
                "code-missing",
                FAILS,
                f"the record {declaration.record} names {declaration.out}, which is missing",
                file=declaration.record,
                fix=fix,
            )
        ]
    kept, problem = _record(record)
    if kept is None:
        return [
            Finding(
                "code-record-unreadable",
                FAILS,
                f"the record {declaration.record} {problem}",
                file=declaration.record,
                fix=fix,
            )
        ]
    found = []
    folder = planned.folder
    if folder is not None:
        listed = written_files.recorded(kept)
        if listed is None:
            return [
                Finding(
                    "code-record-unreadable",
                    FAILS,
                    f"the record {declaration.record} names no file of the folder {folder}, "
                    f"which its writer writes beside the code",
                    file=declaration.record,
                    fix=fix,
                )
            ]
        found.extend(written_files.findings(root, folder, listed, declaration.record, fix))
    if sha256(as_written(code)) != kept["sha256"]:
        found.append(
            Finding(
                "code-edited",
                FAILS,
                f"{declaration.out} is not the code its record says was written: it was "
                f"edited, or written by something else",
                file=declaration.out,
                fix=f"{fix}, which writes it again; change the brand or the declaration instead",
            )
        )
    return found + _staleness(planned, kept["fingerprint"])


def _writer_folder_problem(root: Path, declaration: Declaration) -> str | None:
    """Why the declaration's writer, where it writes a folder beside its file, cannot write
    `out` (`folder_problem`); None for a writer the capability does not know, which the run's
    refusal names instead."""
    try:
        writer = seam.declaration(declaration.writer, seam.CODE_WRITER)
    except seam.PluginError:
        return None
    return folder_problem(root, declaration.out, writer)


def _record(path: Path) -> tuple[dict[str, Any] | None, str]:
    """The record at `path` with a fingerprint and a hash, or None and why not."""
    try:
        data = read_yaml(path)
    except ReadError as exc:
        return None, f"cannot be read: {exc}"
    problem = binding_problem(data, "code-record")
    if problem is not None:
        return None, problem
    if not isinstance(data.get("fingerprint"), Mapping) or not isinstance(data.get("sha256"), str):
        return None, "keeps no fingerprint and hash of the code"
    return dict(data), ""


def _staleness(planned: Plan, recorded: Mapping[str, Any]) -> list[Finding]:
    """Stale by a value or the declaration fails; stale by the writer's version alone asks
    for attention. The record is verified under the form it names."""
    declaration = planned.declaration
    writer = planned.writer["name"]
    sources = planned.sources
    changes = fingerprint.verify(
        recorded, "code-record", **sources, writer=(writer, planned.writer["version"])
    )
    if not changes:
        return []
    fix = f"run `{declaration.command}`"
    then = _recorded_version(recorded, writer)
    if then is not None and not fingerprint.verify(
        recorded, "code-record", **sources, writer=(writer, then)
    ):
        return [
            Finding(
                "code-stale-writer",
                ATTENTION,
                f"{declaration.out} was written by the {writer} writer {then}, and "
                f"{planned.writer['version']} is installed; its values still hold",
                file=declaration.record,
                fix=fix,
                who=WHO,
            )
        ]
    return [
        Finding(
            "code-stale",
            FAILS,
            f"{declaration.out} is stale: " + "; ".join(changes),
            file=declaration.record,
            fix=fix,
        )
    ]


def _recorded_version(recorded: Mapping[str, Any], writer: str) -> str | None:
    """The writer's version the fingerprint names, or None."""
    entries = recorded.get("inputs")
    if not isinstance(entries, list):
        return None
    for entry in entries:
        if isinstance(entry, Mapping) and entry.get("plugin") == writer:
            version = entry.get("version")
            return version if isinstance(version, str) else None
    return None
