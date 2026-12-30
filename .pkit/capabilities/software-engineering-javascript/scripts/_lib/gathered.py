"""What one project's files give the full answer: its own numbers, its settings in force,
Biome's lint and formatter, the forms of suppression, and the sizes, each module's part added
to the answer under the rules they share.

- **A colour** is no finding in a file the project names for its colours.
- **A form** the bundle's own finding answers for, as one with no reason, keeps that finding
  and drops Biome's on the same line.
- **A file Biome cannot read** gives its one finding, and no other part reads it.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from _lib import advice, answer, formatting, forms, in_force, lint, sizes, table, tools
from _lib.projects import Biome
from _lib.source import Source


def add(found: answer.Answer, biome: Biome) -> None:
    """Add to `found` what the files of `biome`'s project give."""
    files = biome.project.files
    own = table.read(biome.tree, biome.project.folder)
    found.findings.extend(own.findings)
    found.numbers.append(own.number())
    _settings(found, biome)
    linted = lint.part(biome, files)
    sources = {file: Source(biome, file) for file in files}
    read = [file for file in files if file not in linted.unparsed]
    held = dict(tools.for_each(lambda file: (file, forms.read(sources[file])), read))
    for form in held.values():
        found.exceptions.extend(form.reported)
        found.findings.extend(form.findings)
    _sizes(found, biome, [sources[file] for file in read], own, linted, held)
    _lint(found, linted.findings, sources, own, held)


def _settings(found: answer.Answer, biome: Biome) -> None:
    """The settings in force, and the numbers they set, beside the bundle's."""
    reader = in_force.Reader(biome)
    held = reader.read(biome.project.files)
    found.settings.extend(held.settings)
    if not found.bundle_settings:
        rules = sorted(reader.bundle_rules())
        found.bundle_settings.append({"tool": answer.BIOME, "rules": rules})
    bundle = in_force.bundle_limits()
    for measure, value, configuration in sorted(held.limits, key=str):
        found.numbers.append(
            {
                "tool": answer.BIOME,
                "measure": measure,
                "value": value,
                "bundle": bundle[measure],
                "configuration": configuration,
            }
        )


def _sizes(
    found: answer.Answer,
    biome: Biome,
    sources: Sequence[Source],
    own: table.Table,
    linted: lint.Linted,
    held: Mapping[str, forms.Forms],
) -> None:
    """Each file the formatter would change, and the measures of each as it writes it."""
    if not sources:
        return
    unformatted, texts = formatting.part(biome, [source.file for source in sources])
    found.findings.extend(unformatted)
    over: dict[str, list[lint.Size]] = {}
    for size in linted.sizes:
        over.setdefault(size.at.file, []).append(size)
    for source in sources:
        file = source.file
        allows = held[file].allows
        measures, unused = sizes.of_file(
            source, texts[file], own.file_lines, over.get(file, []), allows
        )
        found.measures.extend(measures)
        found.findings.extend(unused)


def _lint(
    found: answer.Answer,
    findings: Sequence[lint.Diagnostic],
    sources: Mapping[str, Source],
    own: table.Table,
    held: Mapping[str, forms.Forms],
) -> None:
    """Biome's findings, in the project's own words where it has them."""
    for one in findings:
        if one.category in answer.COLOURS and one.file in own.colours:
            continue
        form = held.get(one.file)
        if one.category.startswith(lint.SUPPRESSIONS) and form and one.line in form.answered:
            continue
        source = sources.get(one.file)
        said = advice.message(one, source, own) if source is not None else one.message
        found.findings.append(answer.finding(answer.BIOME, one.category, one.file, one.line, said))
