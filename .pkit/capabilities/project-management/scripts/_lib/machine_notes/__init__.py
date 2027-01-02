"""The library of machine-read notes ([pkit:ADR-119], DEC-101).

A *machine-read note* is text the capability writes into the tracker and one of
its commands reads back: a hidden line in a comment or a review, a region of a
body, a mark in a label's description. This package is the one home of how each
kind is spelled:

- :func:`parse` gives every note in a text, each kind by its own rules, and one
  it cannot read as an :class:`Unreadable` that still names its kind
- :func:`read_lines` gives a text's lines, and which of them a code fence holds
- :mod:`.writers` holds a writer for each form still written, which gives the
  note's hidden bytes

It offers primitives and no verdict. Which note counts, whose comment is trusted
and what a note means stay with the seam that owns the kind (ADR-119 point 2).
The registry, `schemas/machine-notes.yaml`, lists every kind with its readers.

Pure: it reads no GitHub and no file, and imports nothing that does.
"""

from .encoding import encode
from .lines import Line, read_lines
from .notes import Cause, Note, Place, Stamp, Unreadable
from .parser import parse

__all__ = [
    "Cause",
    "Line",
    "Note",
    "Place",
    "Stamp",
    "Unreadable",
    "encode",
    "parse",
    "read_lines",
]
