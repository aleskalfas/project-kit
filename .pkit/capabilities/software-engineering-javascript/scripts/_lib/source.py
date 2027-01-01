"""One file of the tree under check: its text, its lines, and the syntax tree Biome prints of
it, read once and only where something asks."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property

from _lib import syntax
from _lib.projects import Biome


@dataclass(frozen=True)
class Source:
    """The file `file` of the tree `biome` runs in."""

    biome: Biome
    file: str

    @cached_property
    def data(self) -> bytes:
        return (self.biome.tree / self.file).read_bytes()

    @cached_property
    def text(self) -> str:
        return self.data.decode("utf-8", errors="replace")

    @cached_property
    def lines(self) -> list[str]:
        return self.text.split("\n")

    @cached_property
    def tree(self) -> syntax.Tree:
        proc = self.biome.run("inspect", "file", files=[self.file])
        if proc.returncode != 0:
            raise self.biome.failed("inspect file", proc)
        return syntax.read(self.file, self.data, proc.stdout)

    def offset(self, line: int, column: int) -> int:
        """The byte a line and a column lead to, both from 1, the column in characters."""
        before = self.data.split(b"\n", line - 1)
        start = len(self.data) - len(before[-1]) if len(before) == line else len(self.data)
        return start + len(self.lines[line - 1][: column - 1].encode("utf-8"))

    def code(self, start: tuple[int, int], end: tuple[int, int]) -> str:
        """The text between two points, each a line and a column."""
        return self.data[self.offset(*start) : self.offset(*end)].decode("utf-8", errors="replace")
