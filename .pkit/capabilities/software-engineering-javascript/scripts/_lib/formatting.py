"""Biome's formatter: the files it would change, and each as it writes it
([software-engineering-javascript:DEC-001-javascript-typescript-floor] points 3 and 4;
[software-engineering:DEC-012-copy-findings-by-origin] point 3)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from _lib import answer, lint, tools
from _lib.projects import Biome
from _lib.source import Source


def part(biome: Biome, files: Sequence[str]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """A finding for each of `files` the formatter would change and for each the project's
    settings leave out of it, and the text of every file as it writes it or, where it does
    not, as it stands."""
    reported = lint.diagnose(biome, "format", files)
    broken = {found.file for found in reported if found.category == lint.PARSE}
    findings = [_finding(biome, found) for found in reported if found.file not in broken]
    changed = [f["file"] for f in findings if f["rule"] == answer.FORMAT]
    texts = {file: Source(biome, file).text for file in files}
    texts.update(tools.for_each(lambda file: (file, _formatted(biome, file, texts[file])), changed))
    return findings, texts


def _finding(biome: Biome, found: lint.Diagnostic) -> dict[str, Any]:
    if found.category != answer.FORMAT:
        return answer.finding(answer.BIOME, found.category, found.file, found.line, found.message)
    where = f" in {biome.project.folder}/" if biome.project.folder else ""
    command = f"npx biome format --write {biome.inside(found.file)}"
    message = f"Biome's formatter would change this file: run `{command}`{where}"
    return answer.finding(answer.BIOME, answer.FORMAT, found.file, None, message)


def _formatted(biome: Biome, file: str, text: str) -> str:
    proc = biome.run("format", f"--stdin-file-path={biome.inside(file)}", stdin=text)
    if proc.returncode != 0:
        raise biome.failed(f"format --stdin-file-path={biome.inside(file)}", proc)
    return proc.stdout
