"""visual-communication: an agent reads each part of the components guide in one read (#4020).

`components.md` is longer than an agent's read tool gives at once, so its index names the
sections to read to write a component. Held here, on the guide and the skill as they ship:
each section the index names exists and is short enough for one read, and the skill's build
loop links straight to the parts a component of the piece's own needs.
"""

from __future__ import annotations

import re

from project_kit.document_parts import Body, split_front_matter
from tests.visual_communication_project import CAPABILITY

GUIDE = CAPABILITY / "components.md"
LOOP = CAPABILITY / "skills" / "visual-author" / "build-loop.md"

#: What an agent writing a component needs, by the section that opens each part.
NEEDED = {"the-file-and-its-keys", "formulas", "primitives", "ties-and-connectors", "text"}

#: The most bytes a section the index names may take. An agent's read tool refuses more than
#: 25,000 tokens, and refused the guide's second half, some 65 KB, as 28,213 (#4020). So its
#: limit lies near 58 KB here, and half of that leaves room for denser text.
MOST_BYTES = 29_000

_LINK = re.compile(r"\]\((?P<page>[^)#\s]*)#(?P<anchor>[^)\s]+)\)")


def _links(body: Body, slug: str, page: str) -> list[str]:
    """The anchors on `page` that the section `slug` links to."""
    return [
        found["anchor"]
        for section in body.sections_by_slug(slug)
        for found in _LINK.finditer(body.text_of(section))
        if found["page"] == page
    ]


def test_each_section_the_index_names_is_one_read() -> None:
    _, text = split_front_matter(GUIDE.read_text(encoding="utf-8"))
    guide = Body.read(text)
    named = _links(guide, "what-to-read-to-write-a-component", "")
    assert set(named) >= NEEDED
    for anchor in named:
        sections = guide.sections_by_slug(anchor)
        assert len(sections) == 1, anchor
        size = len(guide.text_of(sections[0]).encode("utf-8"))
        assert size <= MOST_BYTES, f"{anchor} takes {size} bytes: name its subsections instead"


def test_the_build_loop_links_to_each_part_a_local_component_needs() -> None:
    loop = Body.read(LOOP.read_text(encoding="utf-8"))
    assert set(_links(loop, "a-local-component", "../../components.md")) >= NEEDED
