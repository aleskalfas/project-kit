"""The one layout every command writes a file in, so running a command changes a file's bytes only
where its content changes (DEC-002 point 12): the binding first, then each key in the order `ORDER`
gives it, any other key after them in the order of its characters, a text that holds a line break as
a literal block, and nothing folded."""

from __future__ import annotations

import io
from collections.abc import Mapping
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap
from ruamel.yaml.scalarstring import LiteralScalarString

#: The order of every key the capability's files write, the binding first.
ORDER = (
    "pkit_schema",
    "schema_version",
    "location",
    "origin",
    "visibility",
    "id",
    "principle",
    "factor",
    "principle-use",
    "exploration",
    "element",
    "used-thing",
    "product",
    "variation",
    "came-from",
    "number",
    "code",
    "picture",
    "name",
    "tie",
    "model",
    "mark",
    "stands-for",
    "people",
    "container",
    "title",
    "short-name",
    "statement",
    "idea",
    "kind",
    "compared",
    "sketch-slug",
    "sketch",
    "redraws",
    "version",
    "request",
    "serves",
    "asks",
    "new-style",
    "shaping-point",
    "field",
    "cover",
    "depth",
    "bounds",
    "in-full",
    "mechanism",
    "outcome",
    "where-it-holds",
    "task",
    "purpose",
    "how-it-works",
    "how-worked",
    "acted-on",
    "showed-effect",
    "went-wrong",
    "pieces",
    "worked-together",
    "other-names",
    "fingerprints",
    "follows",
    "report",
    "lead",
    "of",
    "state",
    "answer",
    "stands",
    "question",
    "about",
    "says",
    "passage",
    "quote",
    "source",
    "misleads",
    "how",
    "guess",
    "claimed",
    "words",
    "holds-for",
    "models",
    "models-set-aside",
    "sources",
    "take",
    "said",
    "gaps",
    "place",
    "options",
    "within",
    "frame",
    "view",
    "marks-beside",
    "use",
    "shows",
    "changed-from",
    "undescribed",
    "line",
    "drawing",
    "from",
    "variations",
    "replaces",
    "replaced-by",
    "explorations",
    "reports",
    "elements",
    "elements-dropped",
    "changed",
    "afresh",
    "looks",
    "field-pictures",
    "account",
    "steps",
    "statements",
    "received",
    "passed-on",
    "used-things",
    "questions",
    "read",
    "addressing",
    "claims",
    "left-out",
    "answers",
    "annotations",
    "behaviour-notes",
    "ties",
    "states",
    "starts",
    "versions",
    "confirmations",
    "broken",
    "corrections",
    "notes-set-aside",
    "history",
    "section",
    "before",
    "fit",
    "shown",
    "why",
    "researcher",
    "sketcher",
    "intended",
    "interaction",
    "principle-uses",
    "qualities",
    "factors",
    "principles",
    "rests-on",
    "given",
    "highest",
    "studies",
    "set-aside",
    "experiments",
    "page",
    "address",
    "caption",
    "looked-for",
    "fetched-at",
    "file",
    "width",
    "height",
    "rights",
    "owner",
    "licence",
    "notice",
    "description",
    "visible",
    "lettering",
    "to-the-viewer",
    "any",
    "things",
    "known",
    "sure",
    "against-caption",
    "against-looked-for",
    "not-looked-at",
    "second-look",
    "in-project",
    "removed",
    "may-be-used",
    "study",
    "note",
    "rights-note",
    "verdict",
    "because",
    "keep",
    "by",
    "on",
    "at",
    "opened",
    "not-opened-because",
    "style",
    "parts",
    "views",
    "brought",
    "judged",
    "confirmed",
    "findings",
    "leads",
    "pictures",
    "not-found",
    "marks-answered",
    "fingerprint",
    "form",
    "sha256",
)

_RANK = {key: rank for rank, key in enumerate(ORDER)}

#: As wide as a line may run before the writer would fold it: never.
_UNFOLDED = 1 << 16


def text(data: Mapping[str, Any]) -> str:
    """The YAML text of `data` in the one layout."""
    writer = YAML(typ="rt", pure=True)
    writer.width = _UNFOLDED
    writer.indent(mapping=2, sequence=4, offset=2)
    out = io.StringIO()
    writer.dump(_laid_out(data), out)
    return out.getvalue()


def _laid_out(value: Any) -> Any:
    if isinstance(value, Mapping):
        laid = CommentedMap()
        for key in sorted(value, key=_place):
            laid[key] = _laid_out(value[key])
        return laid
    if isinstance(value, list):
        return [_laid_out(item) for item in value]
    if isinstance(value, str) and "\n" in value:
        return LiteralScalarString(value)
    return value


def _place(key: str) -> tuple[int, str]:
    return _RANK.get(key, len(ORDER)), key
