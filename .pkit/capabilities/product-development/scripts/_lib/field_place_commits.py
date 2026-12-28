"""What a field place names that no commit holds yet: a model of its product's list, or a used thing
or a place in another file (product-development DEC-014 point 5; DEC-012 point 3). Were the place
committed first, that commit would name what it does not hold, so the commands that write a place
say that it waits. Where version control leaves the place out, or there is none, nothing waits."""

from __future__ import annotations

import subprocess
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

from _lib import field_models, field_places, ids, listing
from _lib.field_places import FieldPlace
from _lib.model import Holdings
from _lib.plain_text import one_line
from _lib.reading import ReadError, as_list, as_mapping, load_yaml
from _lib.writes import Refused


def lines(root: Path, held: Holdings, product: str, place: FieldPlace) -> list[str]:
    """What to say of each other file that `place`, a field place of `product`, waits with. Raises
    Refused where git does not say what is committed."""
    try:
        if listing.left_out(root, place.rel):
            return []
    except listing.ListingFailed as exc:
        raise Refused(f"git does not say what is committed: {exc}") from exc
    told: list[str] = []
    for rel, named in _named(root, held, product, place).items():
        committed = _committed(root, rel)
        waits = [name for each, name in named.items() if each not in committed]
        if waits:
            told.append(
                f"Not to commit yet, or only together with `{rel}`: `{place.rel}`, which names "
                f"what no commit holds yet: {'; '.join(waits)}."
            )
    return told


def _named(
    root: Path, held: Holdings, product: str, place: FieldPlace
) -> dict[str, dict[str, str]]:
    """What `place` names that another file holds: by that file, each id with its name."""
    named: dict[str, dict[str, str]] = {}
    around = field_places.around(root, held, product)
    models = around.models
    if models.rel is not None:
        found = named.setdefault(models.rel, {})
        for each in place.models_named(place.used_things):
            own = models.by_id.get(each.id)
            found[each.id] = one_line(own.name) if own is not None else each.id
    places = held.of_kind(ids.FIELD_PLACE_NAMESPACE)
    for each in _used_things(place):
        used = ids.read_used_thing(each)
        if used is not None and used.place != place.id and used.place in places:
            found = named.setdefault(places[used.place].rel, {})
            found[each] = one_line(around.things.get(each) or each)
    instead = place.set_aside.replaced_by if place.set_aside is not None else None
    if instead in places:
        name = places[instead].data.get(field_places.NAME)
        named.setdefault(places[instead].rel, {})[instead] = one_line(str(name or instead))
    return named


def _used_things(place: FieldPlace) -> Iterator[str]:
    """The id of each used thing a step names, one is made of, or takes the place of another."""
    for step in place.account.steps.holds:
        yield from (each.id for each in step.used_things)
    for thing in place.used_things:
        yield from (each.id for each in thing.pieces)
        if thing.set_aside is not None and thing.set_aside.replaced_by is not None:
            yield thing.set_aside.replaced_by


def _committed(root: Path, rel: str) -> frozenset[str]:
    """The ids of what the file `rel` holds in the latest commit: a list's models, or a place and
    its used things; none where that commit holds no such file, or one that does not parse."""
    # `./` has git read the path from `root`, which may lie below the repository's top.
    argv = ["git", "show", f"HEAD:./{rel}"]
    try:
        done = subprocess.run(argv, cwd=root, capture_output=True, check=False)
    except OSError as exc:
        raise Refused(f"git does not say what is committed: it could not be run ({exc})") from exc
    if done.returncode != 0:
        return frozenset()
    try:
        data = as_mapping(load_yaml(done.stdout.decode("utf-8"), rel))
    except (ReadError, UnicodeDecodeError):
        return frozenset()
    return frozenset(_ids(data))


def _ids(data: Mapping[str, Any]) -> Iterator[str]:
    own = str(data.get(field_models.ID))
    yield own
    for each in as_list(data.get(field_models.MODELS)):
        yield str(as_mapping(each).get(field_models.ID))
    for each in as_list(data.get(field_places.USED_THINGS)):
        number = as_mapping(each).get(field_places.NUMBER)
        if isinstance(number, int):
            yield ids.used_thing_id(own, number)
