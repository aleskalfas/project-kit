"""Where each file lies in the location (DEC-002 point 3; the README's "Your files"): the principles
in `principles/`, each as `<id>.yaml` with its research file beside it, `<id>.research.yaml`; each
product in a folder of its own, `products/<product>/`, its intended experience, qualities, factors,
principle uses and product choices each as `<id>.yaml`, a factor's research file beside it, and a
principle use's findings file beside its argument, `<id>.findings.yaml`; each of those folders'
evidence file, `evidence.yaml`, the evidence capability's, and its folder of research notes,
`notes/`, each note as `<id>.yaml` (DEC-003 point 1); each exploration in its product's folder as
`<id>.yaml`, the reports it set aside in a research file beside it, and each report in the product's
`notes/`, each exploration and report with its Markdown copy beside it, `<id>.md`, for the person to
read (DEC-005 points 1 to 3), the person's yes to pictures beside the exploration,
`<id>.pictures-yes.yaml`, the record of a report's pictures beside the report,
`<id>.pictures.yaml`, and the pictures the person took in, which are no records, in a folder beside
that, `<id>.pictures/` (DEC-010 points 1, 5 and 6); each shaping point and variation in its
product's folder as `<id>.yaml`, the record of where a product split off from a variation came from
as `<product>--split-from.yaml`, and the Markdown copy of the product's shaping beside them,
`<product>--shaping.md` (DEC-006 points 2, 4, 6 and 8); each element in its product's folder as
`<id>.yaml`, renamed with it, and each sketch request as `<id>.yaml` (DEC-007 points 3 and 5), its
fact reviews beside it in `<id>.fact-review.yaml` (DEC-015 point 7), and what it brings of the
real things its elements take after in `<id>.takes-after.yaml` (DEC-016 point 2); each
sketch in a folder of its own there, `<id>/`, with its data file, `<id>.yaml`, its latest page,
`<id>.html`, and each earlier version's, `<id>--v<number>.html`, none of the pages a record (DEC-007
point 6); each kept view as `<id>.yaml` with its page beside it, `<id>.html`, both renamed with it,
the page no record (DEC-008 point 3); each field place in its product's folder as `<id>.yaml`
(DEC-012 point 1), its fact review beside it in `<id>.fact-review.yaml` (DEC-017 point 7), and the
list of its field's models beside them, `<product>--field-models.yaml` (DEC-014 point 1), with the
fact review of its ties beside that, `<product>--field-models.fact-review.yaml` (DEC-021 point 2);
its file of links, which says what its elements take after, apart from them,
`<product>--takes-after.yaml` (DEC-016 point 1); what the fact reviewer read of each real thing, a
working copy, in the product's folder `readings/`, each file named after its thing (DEC-015 point
3); how the product's sketches look, in words, `<product>--sketch-style.md`, with a reference
drawing beside it, `<product>--sketch-style.html`, neither of them a record (DEC-007 point 6); and
the ids given, `numbering.yaml`, at the location's top. A file is known by the schema it names, and
a record by the id written in it, never by its path."""

from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path, PurePosixPath

from _lib.common import ids
from _lib.common.reading import ReadError, load_yaml
from _lib.common.root import CAPABILITY

#: The folder of the principles, shared by every product.
PRINCIPLES = "principles"

#: The folder that holds a folder for each product.
PRODUCTS = "products"

#: A folder's evidence file, the evidence capability's (DEC-002 point 8).
EVIDENCE = "evidence.yaml"

#: The folder of research notes within the folder that holds what they serve (DEC-003 point 1).
NOTES = "notes"

#: The folder of what the fact reviewer read of each real thing, within a product's (DEC-015 point
#: 3).
READINGS = "readings"

#: The file of the ids given, at the location's top (DEC-002 point 6).
NUMBERING = "numbering.yaml"

#: The suffix of every file the capability writes, and of a research file.
SUFFIX = ".yaml"

#: The suffix of a Markdown copy, written beside the record it is generated from (DEC-005 point 2).
COPY_SUFFIX = ".md"

#: The suffix of a sketch's page, and of a kept view's.
PAGE_SUFFIX = ".html"
RESEARCH_SUFFIX = ".research.yaml"
FINDINGS_SUFFIX = ".findings.yaml"

#: The suffix of the record of a report's pictures, beside the report, and of the person's yes to
#: pictures, beside the exploration (DEC-010 points 1 and 5).
PICTURES_SUFFIX = ".pictures.yaml"
PICTURES_YES_SUFFIX = ".pictures-yes.yaml"

#: The suffix of the fact reviews of a sketch request, of a field place's, and of that of a list of
#: field models, beside it (DEC-015 point 7; DEC-017 point 7; DEC-021 point 2).
FACT_REVIEW_SUFFIX = ".fact-review.yaml"

#: The suffix of what a sketch request brings of the real things its elements take after, beside
#: it (DEC-016 point 2).
BROUGHT_SUFFIX = ".takes-after.yaml"

#: What the name of the folder of a report's pictures ends in, after the report's (DEC-010 point 6).
PICTURES_FOLDER = ".pictures"

#: The suffixes of the files that lie beside a record and share its name.
_BESIDE = (
    RESEARCH_SUFFIX,
    FINDINGS_SUFFIX,
    PICTURES_SUFFIX,
    PICTURES_YES_SUFFIX,
    FACT_REVIEW_SUFFIX,
    BROUGHT_SUFFIX,
)

#: The schemas of the location's files, by their kind.
PRINCIPLE = f"{CAPABILITY}:principle"
RESEARCH = f"{CAPABILITY}:research"
NUMBERED = f"{CAPABILITY}:numbering"
EXPERIENCE = f"{CAPABILITY}:experience"
QUALITY = f"{CAPABILITY}:quality"
FACTOR = f"{CAPABILITY}:factor"
PRINCIPLE_USE = f"{CAPABILITY}:principle-use"
CHOICE = f"{CAPABILITY}:choice"
FINDINGS = f"{CAPABILITY}:findings"
NOTE = f"{CAPABILITY}:research-note"
EXPLORATION = f"{CAPABILITY}:exploration"
SHAPING_POINT = f"{CAPABILITY}:shaping-point"
VARIATION = f"{CAPABILITY}:variation"
SPLIT_FROM = f"{CAPABILITY}:split-from"
REPORT_PICTURES = f"{CAPABILITY}:report-pictures"
PICTURES_YES = f"{CAPABILITY}:pictures-yes"
ELEMENT = f"{CAPABILITY}:element"
SKETCH_REQUEST = f"{CAPABILITY}:sketch-request"
SKETCH = f"{CAPABILITY}:sketch"
VIEW = f"{CAPABILITY}:view"
FIELD_PLACE = f"{CAPABILITY}:field-place"
FIELD_MODELS = f"{CAPABILITY}:field-models"
TAKES_AFTER = f"{CAPABILITY}:takes-after"
FACT_READING = f"{CAPABILITY}:fact-reading"
FACT_REVIEW = f"{CAPABILITY}:fact-review"
FIELD_PLACE_REVIEW = f"{CAPABILITY}:field-place-review"
FIELD_MODELS_REVIEW = f"{CAPABILITY}:field-models-review"
TAKES_AFTER_BROUGHT = f"{CAPABILITY}:takes-after-brought"

#: The schemas of a product's own records, each in the product's folder.
PRODUCT_SCHEMAS = (
    EXPERIENCE,
    QUALITY,
    FACTOR,
    PRINCIPLE_USE,
    CHOICE,
    EXPLORATION,
    SHAPING_POINT,
    VARIATION,
    SPLIT_FROM,
    ELEMENT,
    SKETCH_REQUEST,
    SKETCH,
    VIEW,
    FIELD_PLACE,
    FIELD_MODELS,
    TAKES_AFTER,
    FACT_READING,
)

#: The name of a product's shaping copy, after the product's id (DEC-006 point 8).
SHAPING_COPY = "--shaping.md"

#: The names of how a product's sketches look and of its reference drawing, after the product's id
#: (DEC-007 point 6).
STYLE = "--sketch-style.md"
STYLE_DRAWING = "--sketch-style.html"

#: The schemas whose files belong in the location, and nowhere else (DEC-002 point 1).
LOCATION_SCHEMAS = (
    PRINCIPLE,
    RESEARCH,
    NUMBERED,
    FINDINGS,
    NOTE,
    REPORT_PICTURES,
    PICTURES_YES,
    FACT_REVIEW,
    FIELD_PLACE_REVIEW,
    FIELD_MODELS_REVIEW,
    TAKES_AFTER_BROUGHT,
    *PRODUCT_SCHEMAS,
)


def principle_path(location: str, principle_id: str) -> str:
    """Where a new principle's file goes."""
    return f"{location}/{PRINCIPLES}/{principle_id}{SUFFIX}"


def product_folder(location: str, product: str) -> str:
    """The folder of the product `product`."""
    return f"{location}/{PRODUCTS}/{product}"


def product_record_path(location: str, product: str, record_id: str) -> str:
    """Where a new record of the product `product` goes: in its folder, named by its id."""
    return f"{product_folder(location, product)}/{record_id}{SUFFIX}"


def product_of(location: str, rel: str) -> str | None:
    """The product whose folder holds the file `rel`, or None where it lies in none."""
    if not rel.startswith(f"{location}/"):
        return None
    parts = PurePosixPath(rel).relative_to(location).parts
    if len(parts) >= 3 and parts[0] == PRODUCTS:
        return parts[1]
    return None


def research_path(record_rel: str) -> str:
    """Where the research file of the principle or factor whose file is `record_rel` lies: beside
    it, sharing its name."""
    return f"{record_rel.removesuffix(SUFFIX)}{RESEARCH_SUFFIX}"


def findings_path(argument_rel: str) -> str:
    """Where the findings file of the principle use whose argument's file is `argument_rel` lies:
    beside it, sharing its name."""
    return f"{argument_rel.removesuffix(SUFFIX)}{FINDINGS_SUFFIX}"


def pictures_path(report_rel: str) -> str:
    """Where the record of the pictures of the report whose file is `report_rel` lies: beside it,
    sharing its name."""
    return f"{report_rel.removesuffix(SUFFIX)}{PICTURES_SUFFIX}"


def pictures_folder(record_rel: str) -> str:
    """The folder of the pictures the person took in, of the report whose record of pictures is
    `record_rel`: beside it, sharing its name."""
    return record_rel.removesuffix(SUFFIX)


def pictures_report(rel: str) -> str | None:
    """The report in whose folder of pictures the file `rel` lies, or None where it lies in none,
    whatever kind of file it is."""
    path = PurePosixPath(rel)
    for folder in path.parents:
        if folder.name.endswith(PICTURES_FOLDER) and folder.parent.name == NOTES:
            return folder.name.removesuffix(PICTURES_FOLDER)
    return None


def pictures_yes_path(exploration_rel: str) -> str:
    """Where the person's yes to pictures for the exploration whose file is `exploration_rel` lies:
    beside it, sharing its name."""
    return f"{exploration_rel.removesuffix(SUFFIX)}{PICTURES_YES_SUFFIX}"


def fact_review_path(record_rel: str) -> str:
    """Where the fact reviews of the sketch request, or the one of the field place or of the list of
    field models, whose file is `record_rel` lie: beside it, sharing its name."""
    return f"{record_rel.removesuffix(SUFFIX)}{FACT_REVIEW_SUFFIX}"


def brought_path(request_rel: str) -> str:
    """Where what the sketch request whose file is `request_rel` brings of the real things its
    elements take after lies: beside it, sharing its name."""
    return f"{request_rel.removesuffix(SUFFIX)}{BROUGHT_SUFFIX}"


def evidence_of(location: str, product: str) -> str:
    """The evidence file of the product `product`."""
    return f"{product_folder(location, product)}/{EVIDENCE}"


def evidence_beside(rel: str) -> str:
    """The evidence file of the folder that holds the file `rel`."""
    return (PurePosixPath(rel).parent / EVIDENCE).as_posix()


def note_path(folder: str, note_id: str) -> str:
    """Where a research note goes, given the folder that holds what it serves: in that folder's
    folder of notes, named by its id."""
    return f"{folder}/{NOTES}/{note_id}{SUFFIX}"


def copy_path(record_rel: str) -> str:
    """Where the Markdown copy of the record whose file is `record_rel` lies: beside it, sharing
    its name."""
    return f"{record_rel.removesuffix(SUFFIX)}{COPY_SUFFIX}"


def shaping_copy_path(location: str, product: str) -> str:
    """Where the Markdown copy of the shaping of `product` lies: in its folder, named by its id."""
    return f"{product_folder(location, product)}/{product}{SHAPING_COPY}"


def readings_folder(location: str, product: str) -> str:
    """The folder of what the fact reviewer read for `product`."""
    return f"{product_folder(location, product)}/{READINGS}"


def style_path(location: str, product: str) -> str:
    """Where the words on how the sketches of `product` look lie: in its folder, named by its id."""
    return f"{product_folder(location, product)}/{product}{STYLE}"


def style_drawing_path(location: str, product: str) -> str:
    """Where the reference drawing of the sketches of `product` lies: beside the words."""
    return f"{product_folder(location, product)}/{product}{STYLE_DRAWING}"


def sketch_path(location: str, product: str, sketch_id: str) -> str:
    """Where the data file of the sketch `sketch_id` of `product` goes: in a folder of the sketch's
    own, both named by its id."""
    return f"{product_folder(location, product)}/{sketch_id}/{sketch_id}{SUFFIX}"


def sketch_page_path(data_rel: str, earlier: int | None = None) -> str:
    """Where the latest page of the sketch whose data file is `data_rel` lies, or that of its
    version `earlier`: beside it, sharing its name."""
    version = f"--v{earlier}" if earlier is not None else ""
    return f"{data_rel.removesuffix(SUFFIX)}{version}{PAGE_SUFFIX}"


def is_sketch_page(rel: str) -> bool:
    """Whether `rel` lies where a sketch's folder keeps a page of it."""
    path = PurePosixPath(rel)
    folder = path.parent
    named = re.fullmatch(
        rf"{re.escape(folder.name)}(?:--v[0-9]+)?{re.escape(PAGE_SUFFIX)}", path.name
    )
    return named is not None and folder.parent.parent.name == PRODUCTS


def view_page_path(data_rel: str) -> str:
    """Where the page of the kept view whose data file is `data_rel` lies: beside it, sharing its
    name."""
    return f"{data_rel.removesuffix(SUFFIX)}{PAGE_SUFFIX}"


def is_view_page(rel: str) -> bool:
    """Whether `rel` lies where a product's folder keeps the page of a kept view."""
    path = PurePosixPath(rel)
    kept = ids.read_kept(path.name.removesuffix(PAGE_SUFFIX))
    named = path.name.endswith(PAGE_SUFFIX) and kept is not None
    return named and path.parent.parent.name == PRODUCTS


def is_page(rel: str) -> bool:
    """Whether `rel` lies where a product's folder keeps a page a sketcher drew, a sketch's or a
    kept view's."""
    return is_sketch_page(rel) or is_view_page(rel)


def is_no_record(rel: str) -> bool:
    """Whether `rel` lies where a product's folder keeps a file that is no record: the Markdown copy
    of its shaping, how its sketches look, the reference drawing beside that, the page of a sketch
    or of a kept view, or a picture of a report's."""
    if is_page(rel) or pictures_report(rel) is not None:
        return True
    path = PurePosixPath(rel)
    names = {f"{path.parent.name}{suffix}" for suffix in (SHAPING_COPY, STYLE, STYLE_DRAWING)}
    return path.name in names and path.parent.parent.name == PRODUCTS


def numbering_path(location: str) -> str:
    """The location's file of the ids given."""
    return f"{location}/{NUMBERING}"


def name_of(rel: str) -> str:
    """The name a file of the location gives its record, or the record it lies beside: its name
    without its suffix, such as `.yaml`, or `.research.yaml` for a research file."""
    name = PurePosixPath(rel).name
    for suffix in _BESIDE:
        if name.endswith(suffix):
            return name.removesuffix(suffix)
    return name.removesuffix(SUFFIX)


def schema_named(root: Path, rel: str) -> str | None:
    """The schema of the capability's the YAML file `rel` names, or None, a file that cannot be read
    among them."""
    try:
        raw = (root / rel).read_bytes()
    except OSError:
        return None
    if f"{CAPABILITY}:".encode() not in raw:
        return None
    try:
        data = load_yaml(raw.decode("utf-8"), rel)
    except (ReadError, UnicodeDecodeError):
        return None
    named = data.get("pkit_schema") if isinstance(data, Mapping) else None
    if isinstance(named, str) and named.startswith(f"{CAPABILITY}:"):
        return named
    return None
