"""The command's interpreter: a package's name, in the one form PyPI compares names by, and as
a requirement writes it (https://packaging.python.org/en/latest/specifications/).
"""

from __future__ import annotations

import re

#: A package's name.
NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?")

#: What may follow the name in a requirement: its extras, versions, address or markers.
_AFTER = re.compile(r"\s*(?:[\[(<>=!~;@,]|$)")


class FormError(ValueError):
    """A document holds something other than its form allows, so it cannot be read."""


def normal(name: str) -> str:
    """The name as PyPI compares names: in lower case, each run of `-`, `_` and `.` a `-`."""
    return re.sub(r"[-_.]+", "-", name).lower()


def required(requirement: str) -> str:
    """The name of the package a requirement asks for, such as `pendulum>=3`, as written."""
    text = requirement.strip()
    name = NAME.match(text)
    if name is None or _AFTER.match(text, name.end()) is None:
        raise FormError(f"`{requirement}` names no package in a form this command reads")
    return name.group()
