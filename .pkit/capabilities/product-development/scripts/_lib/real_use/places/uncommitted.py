"""What a file names that no commit holds yet (product-development DEC-014 point 5; DEC-012 point
3). Were the file committed first, that commit would name what it does not hold, so the commands
that write it say that it waits. Where version control leaves the file out, or there is none,
nothing waits."""

from __future__ import annotations

import subprocess
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

from _lib.common import ids, listing
from _lib.common.reading import ReadError, as_list, as_mapping, load_yaml
from _lib.common.writes import Refused
from _lib.real_use.models import field_models
from _lib.real_use.places import field_places


def lines(root: Path, rel: str, named: Mapping[str, Mapping[str, str]]) -> list[str]:
    """What to say of each other file that the file `rel` waits with. `named` holds what `rel`
    names, by the file that holds it, each id with its name. Raises Refused where git does not say
    what is committed."""
    try:
        if listing.left_out(root, rel):
            return []
    except listing.ListingFailed as exc:
        raise Refused(f"git does not say what is committed: {exc}") from exc
    told: list[str] = []
    for other, names in named.items():
        committed = _committed(root, other)
        waits = [name for each, name in names.items() if each not in committed]
        if waits:
            told.append(
                f"Not to commit yet, or only together with `{other}`: `{rel}`, which names what "
                f"no commit holds yet: {'; '.join(waits)}."
            )
    return told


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
