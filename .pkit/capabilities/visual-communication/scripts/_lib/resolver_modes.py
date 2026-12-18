"""The modes a brand version's Resolver document gives a context for, read with no token
read: what the search for a lock reads of a candidate brand's sizes where a piece names
`all` on an axis (visual-communication DEC-021 point 7, DEC-092 point 2).

A brand's full read, its tokens and its findings, is `tokens.read_brand`'s. This reads only
the modifiers' contexts, and says nothing of what it cannot read, which the brand's own
check reports.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path, PurePosixPath

from _lib.reading import ReadError, read_json, read_yaml


def modifier_modes(folder: Path) -> dict[str, tuple[str, ...]]:
    """The modes each modifier of the brand version in `folder` gives a context for, by its
    axis, read from its Resolver document alone. Empty where its `library.yaml` or its
    Resolver document cannot be read, or the document names no modifier of that shape."""
    try:
        library = read_yaml(folder / "library.yaml")
        resolver = library.get("resolver") if isinstance(library, Mapping) else None
        inside = isinstance(resolver, str) and _within(resolver)
        doc = read_json(folder / resolver) if inside else None
    except (ReadError, OSError):
        return {}
    modifiers = doc.get("modifiers") if isinstance(doc, Mapping) else None
    return {
        str(axis): tuple(map(str, spec["contexts"]))
        for axis, spec in (modifiers if isinstance(modifiers, Mapping) else {}).items()
        if isinstance(spec, Mapping) and isinstance(spec.get("contexts"), Mapping)
    }


def _within(rel: str) -> bool:
    """Whether the path `rel` names a file inside the folder it is read from, as a brand's
    reader takes one (`tokens._BrandReader._inside`)."""
    path = PurePosixPath(rel)
    return (
        bool(rel)
        and not path.is_absolute()
        and ".." not in path.parts
        and not {"\\", "#"} & set(rel)
    )
