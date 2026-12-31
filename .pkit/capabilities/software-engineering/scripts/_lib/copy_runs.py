"""The base a bundle's copy findings are judged against, and the origins of the head's lines
traced against it ([software-engineering:DEC-012-copy-findings-by-origin] point 3).

1. **As it stands,** for a project's bundle and a bundle that names no formatter: the
   trace the run already has, and the base run's copy findings. Nothing more is asked.
2. **Else the formatter is asked once** (`contract.FORMATTED`), on the base's copy, which
   holds the head's environment, for each touched base file every bundle reads, less those
   whose base text the copy took from the head. A file it cannot read it gives as it
   stands.
3. **Where it changes none,** the base as it stands is the base formatted, and nothing more
   runs.
4. **Else one more run:** the base's copy is copied, the files the formatter changed written
   in, and the bundle asked there for its copy findings alone (`contract.COPIES`). The
   head's lines are traced again against the same texts, the changed files in place.

A request that gives no answer is a problem the caller reports, and the base as it stands
stands in.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path

from _lib import bundles, contract, links
from _lib.origins import Origins, Scope, Texts, trace

#: The second copy of the base, under the run's folder, one for each bundle (DEC-005 point 2).
FORMATTED_TREE = "base-formatted"

#: What a problem says of the call that gave no answer.
ASKED_FORMATTED = "at the base, asked for its files formatted"
ASKED_COPIES = "at the base, asked for its copy findings alone"


@dataclass(frozen=True)
class CopyBase:
    """The origins to read, the base's copy findings on the files its tree holds, and each
    request that gave no answer, as the words for its call and why."""

    origins: Origins
    copies: list[contract.Copy]
    problems: list[tuple[str, str]] = field(default_factory=list)


@dataclass(frozen=True)
class CopyRun:
    """What finding the base for one bundle reads: the bundle and its bound, where each side
    is read, the scope and texts the run traced and its trace, the run's folder, and the
    bundle's files at the base."""

    bundle: bundles.Bundle
    bound: float | None
    sides: contract.Sides
    scope: Scope
    texts: Texts
    traced: Origins
    folder: Path
    base_files: list[str]

    def base(self, base_copies: list[contract.Copy]) -> CopyBase:
        """The base for the bundle's copy findings, `base_copies` its run's at the base as
        it stands (module docstring)."""
        as_it_stands = CopyBase(self.traced, base_copies)
        if self.bundle.is_project or not self.bundle.whole_file_rules:
            return as_it_stands
        asked = [path for path in self.scope.base if path not in self.texts.replaced]
        if not asked:
            return as_it_stands
        formatted = bundles.call_formatted(
            self.bundle,
            self.sides.request("base", self.sides.base_tree, asked, ask=contract.FORMATTED),
            self.bound,
        )
        if isinstance(formatted, str):
            return CopyBase(self.traced, base_copies, [(ASKED_FORMATTED, formatted)])
        changed = {
            path: lines for path, lines in formatted.items() if lines != self.texts.base[path]
        }
        if not changed:
            return as_it_stands
        tree = self._formatted_tree(changed)
        answer = bundles.call(
            self.bundle,
            self.sides.request("base", tree, self.base_files, ask=contract.COPIES),
            self.bound,
        )
        if isinstance(answer, str):
            return CopyBase(self.traced, base_copies, [(ASKED_COPIES, answer)])
        retraced = trace(self.texts.head, {**self.texts.base, **changed}, self.scope.renamed)
        return CopyBase(retraced, [c for c in answer.copies if (tree / c.file).is_file()])

    def _formatted_tree(self, changed: dict[str, list[str]]) -> Path:
        """A copy of the base's copy, its links to installed packages among it, with the
        files formatting changed written in."""
        tree = self.folder / f"{FORMATTED_TREE}-{self.bundle.id}"
        shutil.copytree(self.sides.base_tree, tree, symlinks=True)
        for path, lines in changed.items():
            text = "".join(f"{line}\n" for line in lines)
            links.place_for(tree, path).write_text(text, encoding="utf-8")
        return tree
