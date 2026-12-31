"""The ids, and the references between the files (DEC-002 point 6): every id lower-case words joined
by single hyphens, its parts by two, so each fits the core's reference token form (COR-019). A
principle's id is its origin and its number, `<origin>--pri-<number>`; a product's id is one part, a
slug the person gives, and each of its records carries it: a factor, a quality, a principle use and
a product choice as `<product>--<kind>-<number>`, and the one intended experience as
`<product>--experience`. A research note is numbered within the folder that holds it: a principle's
note within the repository's origin, `<origin>--rn-<number>`, and a factor's within its product,
`<product>--rn-<number>` (DEC-003 point 1). An exploration is numbered within its product and named
by a slug after its number, `<product>--ex-<number>-<slug>`, and each report answering it is its
exploration's id, its part's number within the exploration and its part's slug,
`<exploration>--<part>-<slug>`, such as `bike-repair--ex-002-battery-failures--01-roadside-repairs`
(DEC-005 points 1 and 2). A shaping point and a variation are numbered within their product and
named by a slug after their number, as an exploration is, `<product>--sp-<number>-<slug>` and
`<product>--va-<number>-<slug>`, and a product split off from a variation records where it came from
as `<product>--split-from` (DEC-006 points 2, 4 and 6). An element is numbered within its product
and its id adds its name, `<product>--el-<number>-<name>`: the name changes with the element, so its
number alone says which element is meant (DEC-007 point 3). A sketch request is numbered within its
product and named by a slug, as an exploration is, `<product>--rq-<number>-<slug>` (DEC-007 point
5). A sketch is numbered and named so too, a storyboard under a kind of its own,
`<product>--sk-<number>-<slug>` and `<product>--sb-<number>-<slug>`, and what lies in one is cited
after its id (DEC-007 points 2, 4 and 6). A sketch's page names an element without its product,
`el-<number>-<name>`, and a view by its code, `vw-<request>-el-<element>-<letter>` (DEC-007 point 9;
DEC-008 point 1). A view the person kept has an id made of its element's, its code's request number
and letter, and a short name, `<product>--el-<number>-<name>--vw-<request>-<letter>-<short name>`:
both names may change, so its numbers and its letter alone say which view is meant. A field
picture's id is its report's and its number there, `<report>--pic-<number>` (DEC-010 point 1), and
its label the three numbers alone, `pic-<exploration>-<report>-<number>` (DEC-010 point 10). A field
place is numbered and named as a shaping point is, `<product>--fp-<number>-<slug>`, and a used
thing of it by the place's id and its number there, `<place>--ut-<number>` (DEC-012 point 1). A
product's list of its field's models is `<product>--field-models`, and each model in it is numbered
and named as a field place is, `<product>--mo-<number>-<slug>` (DEC-014 point 1). What a product's
elements take after stands in one file of links, `<product>--takes-after` (DEC-016 point 1). Each
number of a record has three digits or more, a part's two or more, and the part of an id before its
number names its numbering. The kinds' names are also the namespaces a reference names. The schemas'
shared shapes hold the same patterns, and a test holds the two equal."""

from __future__ import annotations

import re
from dataclasses import dataclass

#: One part of an id, such as an origin or a product's id.
SEGMENT = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"

#: An element's name: a segment that never ends in a hyphen and digits alone (DEC-007 point 3).
NAME = r"[a-z][a-z0-9]*(?:(?:-[a-z0-9]+)*-[0-9]*[a-z][a-z0-9]*)?"

#: The kinds of record, each the namespace a reference to one names (COR-029).
PRINCIPLE_NAMESPACE = "principle"
FACTOR_NAMESPACE = "factor"
QUALITY_NAMESPACE = "quality"
EXPERIENCE_NAMESPACE = "experience"
PRINCIPLE_USE_NAMESPACE = "principle-use"
CHOICE_NAMESPACE = "choice"
NOTE_NAMESPACE = "research-note"
EXPLORATION_NAMESPACE = "exploration"
SHAPING_POINT_NAMESPACE = "shaping-point"
VARIATION_NAMESPACE = "variation"
SPLIT_FROM_NAMESPACE = "split-from"
ELEMENT_NAMESPACE = "element"
SKETCH_REQUEST_NAMESPACE = "sketch-request"
SKETCH_NAMESPACE = "sketch"
VIEW_NAMESPACE = "view"
FIELD_PLACE_NAMESPACE = "field-place"
FIELD_MODELS_NAMESPACE = "field-models"
TAKES_AFTER_NAMESPACE = "takes-after"

#: How prose names a kind whose namespace is not its name in the capability's words.
_SPOKEN = {
    CHOICE_NAMESPACE: "product choice",
    EXPERIENCE_NAMESPACE: "intended experience",
    FIELD_MODELS_NAMESPACE: "list of field models",
    SPLIT_FROM_NAMESPACE: "record of where a product was split from",
    TAKES_AFTER_NAMESPACE: "file of links",
    VIEW_NAMESPACE: "kept view",
}

#: Each numbered kind, as its ids write it.
PRINCIPLE_KIND = "pri"
FACTOR_KIND = "fa"
QUALITY_KIND = "qu"
PRINCIPLE_USE_KIND = "pu"
CHOICE_KIND = "ch"
NOTE_KIND = "rn"
EXPLORATION_KIND = "ex"
SHAPING_POINT_KIND = "sp"
VARIATION_KIND = "va"
ELEMENT_KIND = "el"
SKETCH_REQUEST_KIND = "rq"
SKETCH_KIND = "sk"
STORYBOARD_KIND = "sb"
FIELD_PLACE_KIND = "fp"

#: What numbers a used thing within its field place (DEC-012 point 1).
USED_THING_KIND = "ut"

#: What numbers a model within its product's list (DEC-014 point 1).
MODEL_KIND = "mo"

#: What opens a view's code (DEC-008 point 1).
VIEW_KIND = "vw"

#: The namespace of each kind of a product's records numbered and named by a slug after their
#: number (DEC-005 point 1; DEC-006 points 2 and 4; DEC-007 points 5 to 7; DEC-012 point 1).
SLUGGED_KINDS = {
    EXPLORATION_KIND: EXPLORATION_NAMESPACE,
    SHAPING_POINT_KIND: SHAPING_POINT_NAMESPACE,
    VARIATION_KIND: VARIATION_NAMESPACE,
    SKETCH_REQUEST_KIND: SKETCH_REQUEST_NAMESPACE,
    SKETCH_KIND: SKETCH_NAMESPACE,
    STORYBOARD_KIND: SKETCH_NAMESPACE,
    FIELD_PLACE_KIND: FIELD_PLACE_NAMESPACE,
}

#: The numbered kinds of a product's records, by the namespace each is.
PRODUCT_KINDS = {
    FACTOR_NAMESPACE: FACTOR_KIND,
    QUALITY_NAMESPACE: QUALITY_KIND,
    PRINCIPLE_USE_NAMESPACE: PRINCIPLE_USE_KIND,
    CHOICE_NAMESPACE: CHOICE_KIND,
}

#: The fewest digits a number is written with.
DIGITS = 3

#: The fewest digits a part's number is written with, within its exploration (DEC-005 point 2).
PART_DIGITS = 2

#: A study's slug, the form the evidence capability gives a record's id.
SLUG = r"[a-z0-9][a-z0-9-]*"

#: A field picture's code: its number within its report (DEC-010 point 1).
PICTURE_KIND = "pic"
PICTURE_CODE = rf"{PICTURE_KIND}-[0-9]{{{DIGITS},}}"

#: An element as a sketch's page names it, and a view's code (DEC-007 point 9; DEC-008 point 1).
DRAWN = rf"{ELEMENT_KIND}-(?P<number>[0-9]{{{DIGITS},}})-(?P<name>{NAME})"
VIEW = (
    rf"{VIEW_KIND}-(?P<request>[0-9]{{{DIGITS},}})"
    rf"-{ELEMENT_KIND}-(?P<element>[0-9]{{{DIGITS},}})-(?P<letter>[a-z])"
)

_SEGMENT = re.compile(rf"{SEGMENT}\Z")
_PRINCIPLE = re.compile(
    rf"(?P<origin>{SEGMENT})--{PRINCIPLE_KIND}-(?P<number>[0-9]{{{DIGITS},}})\Z"
)
_RECORD = re.compile(
    rf"(?P<product>{SEGMENT})--(?P<kind>{'|'.join(PRODUCT_KINDS.values())})"
    rf"-(?P<number>[0-9]{{{DIGITS},}})\Z"
)
_NOTE = re.compile(rf"(?P<owner>{SEGMENT})--{NOTE_KIND}-(?P<number>[0-9]{{{DIGITS},}})\Z")
_SLUGGED = re.compile(
    rf"(?P<product>{SEGMENT})--(?P<kind>{'|'.join(SLUGGED_KINDS)})"
    rf"-(?P<number>[0-9]{{{DIGITS},}})-(?P<slug>{SEGMENT})\Z"
)
_REPORT = re.compile(
    rf"(?P<exploration>{SEGMENT}--{EXPLORATION_KIND}-[0-9]{{{DIGITS},}}-{SEGMENT})"
    rf"--(?P<part>[0-9]{{{PART_DIGITS},}})-(?P<slug>{SEGMENT})\Z"
)
_ELEMENT = re.compile(
    rf"(?P<product>{SEGMENT})--{ELEMENT_KIND}-(?P<number>[0-9]{{{DIGITS},}})-(?P<name>{NAME})\Z"
)
_NAME = re.compile(rf"{NAME}\Z")
_KEPT = re.compile(
    rf"(?P<of>(?P<product>{SEGMENT})--{ELEMENT_KIND}-(?P<element>[0-9]{{{DIGITS},}})-{NAME})"
    rf"--{VIEW_KIND}-(?P<request>[0-9]{{{DIGITS},}})-(?P<letter>[a-z])-(?P<short>{SEGMENT})\Z"
)
_DRAWN = re.compile(rf"{DRAWN}\Z")
_VIEW = re.compile(rf"{VIEW}\Z")
_PICTURE_CODE = re.compile(rf"{PICTURE_CODE}\Z")
_LABEL = re.compile(
    rf"{PICTURE_KIND}-(?P<exploration>[0-9]{{1,9}})-(?P<report>[0-9]{{1,9}})"
    r"-(?P<picture>[0-9]{1,9})\Z"
)
_USED_THING = re.compile(
    rf"(?P<place>(?P<product>{SEGMENT})--{FIELD_PLACE_KIND}-[0-9]{{{DIGITS},}}-{SEGMENT})"
    rf"--{USED_THING_KIND}-(?P<number>[0-9]{{{DIGITS},}})\Z"
)
_MODEL = re.compile(
    rf"(?P<product>{SEGMENT})--{MODEL_KIND}-(?P<number>[0-9]{{{DIGITS},}})-{SEGMENT}\Z"
)
_FIELD_MODELS = re.compile(rf"(?P<product>{SEGMENT})--{FIELD_MODELS_NAMESPACE}\Z")
_TAKES_AFTER = re.compile(rf"(?P<product>{SEGMENT})--{TAKES_AFTER_NAMESPACE}\Z")
_EXPERIENCE = re.compile(rf"(?P<product>{SEGMENT})--{EXPERIENCE_NAMESPACE}\Z")
_SPLIT_FROM = re.compile(rf"(?P<product>{SEGMENT})--{SPLIT_FROM_NAMESPACE}\Z")
_REFERENCE = re.compile(rf"\[(?P<namespace>{SEGMENT}):(?P<id>[a-z0-9-]+)\]\Z")
_SLUG = re.compile(rf"{SLUG}\Z")


@dataclass(frozen=True)
class Numbered:
    """An id read as its numbering, such as `habits-lab--pri`, and its number."""

    numbering: str
    number: int


@dataclass(frozen=True)
class Report:
    """A report's id read as the exploration it answers, and its part's number and slug."""

    exploration: str
    part: int
    slug: str


@dataclass(frozen=True)
class FieldPicture:
    """A field picture's id read as the product it belongs to, its report's id and its code
    there."""

    product: str
    report: str
    code: str


@dataclass(frozen=True)
class UsedThing:
    """A used thing's id read as the product it belongs to, its field place's id and its number
    there."""

    product: str
    place: str
    number: int


@dataclass(frozen=True)
class Model:
    """A model's id read as the product whose list holds it, and its number there."""

    product: str
    number: int


@dataclass(frozen=True)
class Named:
    """An id read as what it names: its kind, as a namespace, and the product it belongs to, None
    for a principle."""

    kind: str
    product: str | None


def spoken(kind: str) -> str:
    """How prose names the kind `kind`, a namespace, in the capability's words: its words apart, as
    `principle use`, a choice as a product choice and an experience as an intended experience
    (DEC-001 point 4)."""
    return _SPOKEN.get(kind, kind.replace("-", " "))


def is_segment(text: str) -> bool:
    """Whether `text` is one part of an id, as an origin and a product's id are."""
    return _SEGMENT.match(text) is not None


def is_slug(text: str) -> bool:
    """Whether `text` is a study's slug."""
    return _SLUG.match(text) is not None


def numbering_of(owner: str, kind: str) -> str:
    """The numbering of the records of `kind` that `owner`, an origin or a product, gives."""
    return f"{owner}--{kind}"


def numbered_id(owner: str, kind: str, number: int) -> str:
    """The id of the record of `kind` numbered `number` within `owner`."""
    return f"{numbering_of(owner, kind)}-{number:0{DIGITS}d}"


def principle_numbering(origin: str) -> str:
    """The numbering of the principles of `origin`."""
    return numbering_of(origin, PRINCIPLE_KIND)


def principle_id(origin: str, number: int) -> str:
    """The id of the principle numbered `number` in `origin`."""
    return numbered_id(origin, PRINCIPLE_KIND, number)


def is_note(text: object) -> bool:
    """Whether `text` is a research note's id, a report's among them."""
    return isinstance(text, str) and (
        _NOTE.match(text) is not None or _REPORT.match(text) is not None
    )


def exploration_id(product: str, number: int, slug: str) -> str:
    """The id of `product`'s exploration numbered `number` and named by `slug`."""
    return slugged_id(product, EXPLORATION_KIND, number, slug)


def slugged_id(product: str, kind: str, number: int, slug: str) -> str:
    """The id of `product`'s record of `kind`, numbered `number` and named by `slug`: an
    exploration's, a shaping point's, a variation's, a sketch request's, a sketch's, a field
    place's or an element's."""
    return f"{numbered_id(product, kind, number)}-{slug}"


def slug_of(text: object) -> str | None:
    """The slug that names the record whose id is `text`, an exploration, a shaping point, a
    variation, a sketch request, a sketch or a field place, or None where it is none of them."""
    if not isinstance(text, str):
        return None
    found = _SLUGGED.match(text)
    return found["slug"] if found is not None else None


def is_name(text: str) -> bool:
    """Whether `text` is a name an element may have."""
    return _NAME.match(text) is not None


def element_id(product: str, number: int, name: str) -> str:
    """The id of `product`'s element numbered `number` and named `name`."""
    return slugged_id(product, ELEMENT_KIND, number, name)


def element_name(text: object) -> str | None:
    """The name the element's id `text` carries, or None where it is no element's id."""
    found = _ELEMENT.match(text) if isinstance(text, str) else None
    return found["name"] if found is not None else None


def drawn_number(number: int) -> str:
    """How a sketch's page writes an element's number alone, such as `el-004` (DEC-007 point 9)."""
    return f"{ELEMENT_KIND}-{number:0{DIGITS}d}"


def drawn_id(number: int, name: str) -> str:
    """How a sketch's page names the element numbered `number` and named `name`, without its
    product, such as `el-004-spares-drawer` (DEC-007 point 9)."""
    return f"{drawn_number(number)}-{name}"


def read_drawn(text: str) -> tuple[int, str] | None:
    """The number and the name of the element `text` names as a sketch's page does, or None where
    it names none, a number written with more digits than it takes among them."""
    found = _DRAWN.match(text)
    if found is None:
        return None
    number, name = int(found["number"]), found["name"]
    return (number, name) if drawn_id(number, name) == text else None


@dataclass(frozen=True)
class ViewCode:
    """A view's code: the number of the request it was drawn for, its element's number, and its
    letter among the views of that element drawn for that request (DEC-008 point 1)."""

    request: int
    element: int
    letter: str

    def __str__(self) -> str:
        return f"{VIEW_KIND}-{self.request:0{DIGITS}d}-{drawn_number(self.element)}-{self.letter}"


def read_view_code(text: str) -> ViewCode | None:
    """`text` read as a view's code, or None where it is none, a number written with more digits
    than it takes among them."""
    found = _VIEW.match(text)
    if found is None:
        return None
    code = ViewCode(int(found["request"]), int(found["element"]), found["letter"])
    return code if str(code) == text else None


@dataclass(frozen=True)
class KeptId:
    """A kept view's id read as the `product` it belongs to, the id of its `element`, its `code` and
    its `short` name (DEC-008 point 1)."""

    product: str
    element: str
    code: ViewCode
    short: str

    def __str__(self) -> str:
        """The id. The element's number stands in its own id, and is not said again."""
        request = f"{self.code.request:0{DIGITS}d}"
        return f"{self.element}--{VIEW_KIND}-{request}-{self.code.letter}-{self.short}"


def read_kept(text: object) -> KeptId | None:
    """`text` read as a kept view's id, or None where it is none."""
    found = _KEPT.match(text) if isinstance(text, str) else None
    if found is None:
        return None
    code = ViewCode(int(found["request"]), int(found["element"]), found["letter"])
    return KeptId(found["product"], found["of"], code, found["short"])


def version_cited(sketch: str, number: object) -> str:
    """How the version `number` of the sketch whose id is `sketch` is cited (DEC-007 point 6)."""
    return f"{sketch}--v{number}"


def sketch_note_cited(sketch: str, number: object) -> str:
    """How the behaviour note `number` of the sketch whose id is `sketch` is cited (DEC-007 point
    4)."""
    return f"{sketch}--n{number}"


def read_sketch_note(text: str) -> tuple[str, int] | None:
    """The sketch's id and the number of the behaviour note `text` cites, or None where it cites
    none."""
    sketch, _, number = text.rpartition("--n")
    found = named(sketch)
    if found is None or found.kind != SKETCH_NAMESPACE or not number.isdecimal():
        return None
    return (sketch, int(number)) if sketch_note_cited(sketch, int(number)) == text else None


def split_from_id(product: str) -> str:
    """The id of the record of where `product` was split from."""
    return f"{product}--{SPLIT_FROM_NAMESPACE}"


def report_id(exploration: str, part: int, slug: str) -> str:
    """The id of the report answering the part numbered `part` of `exploration`, named by `slug`."""
    return f"{exploration}--{part:0{PART_DIGITS}d}-{slug}"


def read_report(text: object) -> Report | None:
    """`text` read as a report's id: the exploration it answers, and its part's number and
    slug; or None where it is no report's id."""
    if not isinstance(text, str):
        return None
    found = _REPORT.match(text)
    if found is None:
        return None
    return Report(found["exploration"], int(found["part"]), found["slug"])


def picture_code(number: int) -> str:
    """The code of a report's field picture numbered `number`, such as `pic-003`."""
    return f"{PICTURE_KIND}-{number:0{DIGITS}d}"


def is_picture_code(text: object) -> bool:
    """Whether `text` is a field picture's code."""
    return isinstance(text, str) and _PICTURE_CODE.match(text) is not None


def picture_id(report: str, code: str) -> str:
    """The id of the field picture whose code is `code` in `report`."""
    return f"{report}--{code}"


def read_picture(text: object) -> FieldPicture | None:
    """`text` read as a field picture's id, or None where it is none."""
    report_id, _, code = text.rpartition("--") if isinstance(text, str) else ("", "", "")
    report = read_report(report_id)
    owner = named(report.exploration) if report is not None else None
    if owner is None or owner.product is None or not is_picture_code(code):
        return None
    return FieldPicture(owner.product, report_id, code)


@dataclass(frozen=True)
class PictureLabel:
    """A field picture's label within its product: the numbers of its exploration, its report and
    itself, such as `pic-1-2-14` (DEC-010 point 10). No file stores one."""

    exploration: int
    report: int
    picture: int

    def __str__(self) -> str:
        return f"{PICTURE_KIND}-{self.exploration}-{self.report}-{self.picture}"


def label_of(text: object) -> PictureLabel | None:
    """The label of the field picture whose id is `text`, or None where it is no picture's id."""
    picture = read_picture(text)
    report = read_report(picture.report) if picture is not None else None
    exploration = read_numbered(report.exploration) if report is not None else None
    if picture is None or report is None or exploration is None:
        return None
    number = int(picture.code.removeprefix(f"{PICTURE_KIND}-"))
    return PictureLabel(exploration.number, report.part, number)


def read_label(text: str) -> PictureLabel | None:
    """`text` read as a field picture's label, or None where it is none, a number written with more
    digits than it takes among them."""
    found = _LABEL.match(text)
    if found is None:
        return None
    label = PictureLabel(int(found["exploration"]), int(found["report"]), int(found["picture"]))
    return label if str(label) == text else None


def used_thing_id(place: str, number: int) -> str:
    """The id of the used thing numbered `number` in the field place whose id is `place`."""
    return numbered_id(place, USED_THING_KIND, number)


def read_used_thing(text: object) -> UsedThing | None:
    """`text` read as a used thing's id, or None where it is none."""
    found = _USED_THING.match(text) if isinstance(text, str) else None
    if found is None:
        return None
    return UsedThing(found["product"], found["place"], int(found["number"]))


def field_models_id(product: str) -> str:
    """The id of `product`'s list of its field's models."""
    return f"{product}--{FIELD_MODELS_NAMESPACE}"


def takes_after_id(product: str) -> str:
    """The id of `product`'s file of links, which says what its elements take after."""
    return f"{product}--{TAKES_AFTER_NAMESPACE}"


def read_model(text: object) -> Model | None:
    """`text` read as a model's id, or None where it is none."""
    found = _MODEL.match(text) if isinstance(text, str) else None
    return Model(found["product"], int(found["number"])) if found is not None else None


def experience_id(product: str) -> str:
    """The id of `product`'s intended experience."""
    return f"{product}--{EXPERIENCE_NAMESPACE}"


def read_numbered(text: object) -> Numbered | None:
    """`text` read as the id of a numbered record, a principle, one of a product's numbered records,
    a research note, an exploration, a shaping point, a variation, a sketch request, a sketch, a
    field place, a used thing, a model, an element or a report, or None. A report's numbering is its
    exploration's id, and its number its part's."""
    if not isinstance(text, str):
        return None
    found = _PRINCIPLE.match(text)
    if found is not None:
        return Numbered(principle_numbering(found["origin"]), int(found["number"]))
    found = _RECORD.match(text)
    if found is not None:
        return Numbered(numbering_of(found["product"], found["kind"]), int(found["number"]))
    found = _NOTE.match(text)
    if found is not None:
        return Numbered(numbering_of(found["owner"], NOTE_KIND), int(found["number"]))
    found = _SLUGGED.match(text)
    if found is not None:
        return Numbered(numbering_of(found["product"], found["kind"]), int(found["number"]))
    found = _ELEMENT.match(text)
    if found is not None:
        return Numbered(numbering_of(found["product"], ELEMENT_KIND), int(found["number"]))
    found = _REPORT.match(text)
    if found is not None:
        return Numbered(found["exploration"], int(found["part"]))
    used = read_used_thing(text)
    if used is not None:
        return Numbered(numbering_of(used.place, USED_THING_KIND), used.number)
    model = read_model(text)
    if model is not None:
        return Numbered(numbering_of(model.product, MODEL_KIND), model.number)
    return None


def named(text: object) -> Named | None:
    """What the id `text` names, or None where it is no id of the capability's records."""
    if not isinstance(text, str):
        return None
    if _PRINCIPLE.match(text) is not None:
        return Named(PRINCIPLE_NAMESPACE, None)
    found = _RECORD.match(text)
    if found is not None:
        kind = next(name for name, short in PRODUCT_KINDS.items() if short == found["kind"])
        return Named(kind, found["product"])
    found = _EXPERIENCE.match(text)
    if found is not None:
        return Named(EXPERIENCE_NAMESPACE, found["product"])
    found = _SLUGGED.match(text)
    if found is not None:
        return Named(SLUGGED_KINDS[found["kind"]], found["product"])
    found = _ELEMENT.match(text)
    if found is not None:
        return Named(ELEMENT_NAMESPACE, found["product"])
    kept = read_kept(text)
    if kept is not None:
        return Named(VIEW_NAMESPACE, kept.product)
    found = _FIELD_MODELS.match(text)
    if found is not None:
        return Named(FIELD_MODELS_NAMESPACE, found["product"])
    found = _TAKES_AFTER.match(text)
    if found is not None:
        return Named(TAKES_AFTER_NAMESPACE, found["product"])
    found = _SPLIT_FROM.match(text)
    if found is not None:
        return Named(SPLIT_FROM_NAMESPACE, found["product"])
    return None


def reference(namespace: str, id_: str) -> str:
    """The reference token that names `id_` in `namespace`."""
    return f"[{namespace}:{id_}]"


def read_reference(text: object) -> tuple[str, str] | None:
    """The namespace and the id the token `text` names, or None where it is no reference token."""
    found = _REFERENCE.match(text) if isinstance(text, str) else None
    return (found["namespace"], found["id"]) if found is not None else None


def referred(text: object, namespace: str) -> str | None:
    """The id the token `text` names in `namespace`, or None where it is no such token."""
    found = read_reference(text)
    return found[1] if found is not None and found[0] == namespace else None
