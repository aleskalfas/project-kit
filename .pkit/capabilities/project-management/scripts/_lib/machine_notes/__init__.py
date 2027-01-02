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
- :func:`frame_faults` says whether a record stands in its comment as its writer wrote
  it, :func:`unquarantined` leaves out the events of a free-form comment, and
  :func:`counted_from` finds the first comment that carries a record
- :func:`escape` keeps typed words from opening a hidden line
- :func:`find_region`, :func:`replace_region` and :func:`strip_region` work on a region
  of a body, and :func:`read_mark` reads a label's mark
- :mod:`.trust` says who wrote a comment, and :mod:`.write_check` who may write

It offers primitives and no verdict. Which note counts, whose comment is trusted
and what a note means stay with the seam that owns the kind (ADR-119 point 2).
The registry, `schemas/machine-notes.yaml`, lists every kind with its readers.

What this package exports reads no GitHub and imports nothing that does, and only
:func:`frame_faults` reads a file, the registry. :mod:`.trust` and :mod:`.write_check`
read GitHub, so a caller imports them by name.
"""

from .copies import counted_from, first_carrier
from .encoding import encode
from .escaping import escape
from .frame import AMONG_OTHERS, Fault, frame_faults, is_freeform, unquarantined
from .lines import Line, read_lines
from .marks import read_mark
from .notes import Cause, Note, Place, Stamp, Unreadable
from .parser import parse
from .regions import find_region, replace_region, strip_region

__all__ = [
    "AMONG_OTHERS",
    "Cause",
    "Fault",
    "Line",
    "Note",
    "Place",
    "Stamp",
    "Unreadable",
    "counted_from",
    "encode",
    "escape",
    "find_region",
    "first_carrier",
    "frame_faults",
    "is_freeform",
    "parse",
    "read_lines",
    "read_mark",
    "replace_region",
    "strip_region",
    "unquarantined",
]
