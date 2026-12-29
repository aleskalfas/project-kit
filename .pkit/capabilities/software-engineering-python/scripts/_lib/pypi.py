"""The command's interpreter: what PyPI holds about one package, and what OSV knows of it, in the
form of software-engineering's point of registries
([software-engineering:DEC-016-technology-choices] point 3). It reads PyPI's JSON API
(https://docs.pypi.org/api/json/).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from _lib import licences, osv, web
from _lib.names import NAME, normal

ADDRESS = "https://pypi.org/pypi"

#: What a version may hold, so one never leads to another address.
_VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9.!+_-]*")

#: A time as PyPI gives it, in UTC.
_TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z")

#: A final version's form, less a pre-release's or a development release's (PEP 440).
_FINAL = re.compile(r"v?(?:\d+!)?\d+(?:\.\d+)*(?:[-_.]?(?:post|rev|r)[-_.]?\d*|-\d+)?", re.I)


def package(name: str, version: str | None) -> dict[str, Any]:
    """What the sources hold about the package at `version`, or its versions for none."""
    found = {"name": name, "package": normal(name), "version": version}
    if version is None:
        releases = _releases(name)
        return {**found, "exists": releases is not None, "versions": _final(releases or {})}
    document = _version(name, version)
    if document is None:
        exists = _releases(name) is not None
        why = f"PyPI holds no version {version} of it" if exists else "PyPI holds no such package"
        return {**found, "exists": exists, **_without(why)}
    with web.form_of("PyPI"):
        facts = {**_files(document["urls"]), "licences": licences.read(document["info"])}
    facts["vulnerabilities"] = {"value": osv.known(normal(name), version)}
    return {**found, "exists": True, **facts}


def _files(files: list[Mapping[str, Any]]) -> dict[str, Any]:
    """When the last of a version's files was published, and each file's digest."""
    if not files:
        why = "PyPI holds no file of the version"
        return {"published": _unavailable(why), "digests": _unavailable(why)}
    return {
        "published": {"value": _last_added(files)},
        "digests": {"value": sorted(f"sha256:{web.words(f['digests']['sha256'])}" for f in files)},
    }


def _last_added(files: list[Mapping[str, Any]]) -> str:
    return max(web.words(f["upload_time_iso_8601"], _TIME) for f in files)


def _unavailable(why: str) -> dict[str, Any]:
    return {"unavailable": why}


def _without(why: str) -> dict[str, Any]:
    facts = ("published", "digests", "licences", "vulnerabilities")
    return {fact: _unavailable(why) for fact in facts}


def _read(name: str, *rest: str) -> Any:
    """PyPI's document on the package, or None where it holds none. A name PyPI could not hold
    is asked for nowhere."""
    if NAME.fullmatch(name) is None:
        return None
    document = web.read("/".join([ADDRESS, normal(name), *rest, "json"]))
    if document is None:
        return None
    with web.form_of("PyPI"):
        held = web.words(document["info"]["name"])
    if normal(held) != normal(name):
        raise web.SourceFailed(f"PyPI answered for {held}, asked for {name}")
    return document


def _version(name: str, version: str) -> Any:
    return _read(name, version) if _VERSION.fullmatch(version) else None


def _releases(name: str) -> Mapping[str, Any] | None:
    document = _read(name)
    if document is None:
        return None
    with web.form_of("PyPI"):
        releases: Mapping[str, Any] = dict(document["releases"])
    return releases


def _final(releases: Mapping[str, Any]) -> list[dict[str, str]]:
    """The final versions with a file not withdrawn, the last published first."""
    found: list[dict[str, str]] = []
    with web.form_of("PyPI"):
        for version, files in releases.items():
            held = [f for f in files if not f["yanked"]]
            if held and _FINAL.fullmatch(version):
                found.append({"version": version, "published": _last_added(held)})
    return sorted(found, key=lambda v: v["published"], reverse=True)
