"""Where each file lies in the location (DEC-002 point 3; the README's "Your files"): the principles
in `principles/`, each as `<id>.yaml` with its research file beside it, `<id>.research.yaml`; each
product in a folder of its own, `products/<product>/`, its intended experience, qualities and
factors each as `<id>.yaml`, a factor's research file beside it; each of those folders' evidence
file, `evidence.yaml`, the evidence capability's; and the ids given, `numbering.yaml`, at the
location's top. A file is known by the schema it names, and a record by the id written in it, never
by its path."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path, PurePosixPath

from _lib.reading import ReadError, load_yaml
from _lib.root import CAPABILITY

#: The folder of the principles, shared by every product.
PRINCIPLES = "principles"

#: The folder that holds a folder for each product.
PRODUCTS = "products"

#: A folder's evidence file, the evidence capability's (DEC-002 point 8).
EVIDENCE = "evidence.yaml"

#: The file of the ids given, at the location's top (DEC-002 point 6).
NUMBERING = "numbering.yaml"

#: The suffix of every file the capability writes, and of a research file.
SUFFIX = ".yaml"
RESEARCH_SUFFIX = ".research.yaml"

#: The schemas of the location's files, by their kind.
PRINCIPLE = f"{CAPABILITY}:principle"
RESEARCH = f"{CAPABILITY}:research"
NUMBERED = f"{CAPABILITY}:numbering"
EXPERIENCE = f"{CAPABILITY}:experience"
QUALITY = f"{CAPABILITY}:quality"
FACTOR = f"{CAPABILITY}:factor"

#: The schemas of a product's own records, each in the product's folder.
PRODUCT_SCHEMAS = (EXPERIENCE, QUALITY, FACTOR)

#: The schemas whose files belong in the location, and nowhere else (DEC-002 point 1).
LOCATION_SCHEMAS = (PRINCIPLE, RESEARCH, NUMBERED, *PRODUCT_SCHEMAS)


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


def evidence_beside(rel: str) -> str:
    """The evidence file of the folder that holds the file `rel`."""
    return (PurePosixPath(rel).parent / EVIDENCE).as_posix()


def numbering_path(location: str) -> str:
    """The location's file of the ids given."""
    return f"{location}/{NUMBERING}"


def name_of(rel: str) -> str:
    """The name a file of the location gives its record: its name without its suffix, a research
    file's without `.research.yaml`."""
    name = PurePosixPath(rel).name
    if name.endswith(RESEARCH_SUFFIX):
        return name.removesuffix(RESEARCH_SUFFIX)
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
