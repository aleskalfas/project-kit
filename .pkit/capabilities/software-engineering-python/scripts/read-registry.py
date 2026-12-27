#!/usr/bin/env python3
"""software-engineering-python capability — read-registry, on the command's interpreter: what
PyPI holds about the packages asked about, how often they are downloaded and which
vulnerabilities are known ([software-engineering:DEC-016-technology-choices] point 3).

The command the `python` entry of `pkit::code-checks:registries` names. The check of libraries
runs it through the backbone's means, with the input document of the point's companion schema
on standard input, and reads one JSON document from its standard output. It reads over the
network and changes nothing; standard library only, on Python 3.9.

Exit codes:
  0  answered; a fact a source does not hold is given as unavailable, with why
  1  a source could not be reached, or answered in a form it cannot read: no answer
  2  the input is not the document the schema gives
"""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping
from typing import Any

from _lib import downloads, pypi, web


def main() -> int:
    try:
        data = json.loads(sys.stdin.read())
    except ValueError as exc:
        print(f"error: the input is not one JSON document: {exc}", file=sys.stderr)
        return 2
    problem = _input_problem(data)
    if problem is not None:
        print(f"error: the input {problem}", file=sys.stderr)
        return 2
    try:
        printed: dict[str, Any] = {
            "packages": [pypi.package(p["name"], p["version"]) for p in data["packages"]]
        }
        if data["downloads"]:
            printed["downloads"] = downloads.last_month()
    except web.SourceFailed as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(printed, indent=2))
    return 0


def _input_problem(data: Any) -> str | None:
    if not isinstance(data, Mapping):
        return "is not an object"
    packages = data.get("packages")
    if not isinstance(packages, list) or not all(_asked(p) for p in packages):
        return "names no list of packages, each with its name and its version or null"
    if not isinstance(data.get("downloads"), bool):
        return "does not say whether to give the download counts"
    return None


def _asked(package: object) -> bool:
    if not isinstance(package, Mapping) or "version" not in package:
        return False
    name, version = package.get("name"), package["version"]
    return isinstance(name, str) and bool(name) and (version is None or _text(version))


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value)


if __name__ == "__main__":
    sys.exit(main())
