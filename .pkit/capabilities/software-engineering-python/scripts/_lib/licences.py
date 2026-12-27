"""The command's interpreter: the licences a version's words on PyPI may mean, as SPDX
expressions, and nothing where they cannot be read, never a guess.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

_APACHE = ("Apache-1.1", "Apache-2.0")
_BSD = ("BSD-2-Clause", "BSD-3-Clause")
_PYTHON = ("PSF-2.0", "Python-2.0")

#: Each licence classifier of PyPI's this reads, less its `License :: `, and the licences it may
#: mean: more than one where the Open Source Initiative approved several it may name.
CLASSIFIERS: dict[str, tuple[str, ...]] = {
    "CC0 1.0 Universal (CC0 1.0) Public Domain Dedication": ("CC0-1.0",),
    "OSI Approved :: Apache Software License": _APACHE,
    "OSI Approved :: BSD License": _BSD,
    "OSI Approved :: Boost Software License 1.0 (BSL-1.0)": ("BSL-1.0",),
    "OSI Approved :: Eclipse Public License 2.0 (EPL-2.0)": ("EPL-2.0",),
    "OSI Approved :: GNU Affero General Public License v3": ("AGPL-3.0-only",),
    "OSI Approved :: GNU Affero General Public License v3 or later (AGPLv3+)": (
        "AGPL-3.0-or-later",
    ),
    "OSI Approved :: GNU General Public License v2 (GPLv2)": ("GPL-2.0-only",),
    "OSI Approved :: GNU General Public License v2 or later (GPLv2+)": ("GPL-2.0-or-later",),
    "OSI Approved :: GNU General Public License v3 (GPLv3)": ("GPL-3.0-only",),
    "OSI Approved :: GNU General Public License v3 or later (GPLv3+)": ("GPL-3.0-or-later",),
    "OSI Approved :: GNU Lesser General Public License v2 (LGPLv2)": ("LGPL-2.0-only",),
    "OSI Approved :: GNU Lesser General Public License v2 or later (LGPLv2+)": (
        "LGPL-2.0-or-later",
    ),
    "OSI Approved :: GNU Lesser General Public License v3 (LGPLv3)": ("LGPL-3.0-only",),
    "OSI Approved :: GNU Lesser General Public License v3 or later (LGPLv3+)": (
        "LGPL-3.0-or-later",
    ),
    "OSI Approved :: ISC License (ISCL)": ("ISC",),
    "OSI Approved :: MIT License": ("MIT",),
    "OSI Approved :: MIT No Attribution License (MIT-0)": ("MIT-0",),
    "OSI Approved :: Mozilla Public License 2.0 (MPL 2.0)": ("MPL-2.0",),
    "OSI Approved :: Python Software Foundation License": _PYTHON,
    "OSI Approved :: The Unlicense (Unlicense)": ("Unlicense",),
    "OSI Approved :: Zero-Clause BSD (0BSD)": ("0BSD",),
}

#: The classifier that says only that some licence was approved, so nothing of which.
_APPROVED = "OSI Approved"

_PREFIX = "License :: "

#: The common spellings of a licence in PyPI's free text, beside its SPDX name.
SPELLINGS: dict[str, tuple[str, ...]] = {
    "3-clause bsd license": ("BSD-3-Clause",),
    "apache": _APACHE,
    "apache 2": ("Apache-2.0",),
    "apache 2.0": ("Apache-2.0",),
    "apache license 2.0": ("Apache-2.0",),
    "apache license, version 2.0": ("Apache-2.0",),
    "apache software license": _APACHE,
    "apache software license 2.0": ("Apache-2.0",),
    "bsd": _BSD,
    "bsd 2-clause": ("BSD-2-Clause",),
    "bsd 3-clause": ("BSD-3-Clause",),
    "bsd license": _BSD,
    "isc license": ("ISC",),
    "mit license": ("MIT",),
    "mpl 2.0": ("MPL-2.0",),
    "the mit license": ("MIT",),
    "the mit license (mit)": ("MIT",),
}
SPELLINGS.update({name.lower(): (name,) for names in CLASSIFIERS.values() for name in names})


def read(info: Mapping[str, Any]) -> dict[str, Any]:
    """The licences a version's `info` may mean, or why they cannot be had."""
    expression = info["license_expression"]
    if expression:
        return {"value": [str(expression)]}
    meanings: list[tuple[str, ...]] = []
    classifiers = [str(c) for c in info["classifiers"]]
    for classifier in (c[len(_PREFIX) :] for c in classifiers if c.startswith(_PREFIX)):
        if classifier == _APPROVED:
            continue
        if classifier not in CLASSIFIERS:
            return _unavailable(f"it states a licence this command cannot name: {classifier}")
        meanings.append(CLASSIFIERS[classifier])
    words = str(info["license"] or "").strip()
    if words and words.upper() != "UNKNOWN":
        meaning = SPELLINGS.get(words.lower())
        if meaning is None:
            stated = words.splitlines()[0][:80]
            return _unavailable(f"it states a licence this command cannot name: {stated}")
        meanings.append(meaning)
    if not meanings:
        return _unavailable("it states no licence")
    common = set(meanings[0]).intersection(*meanings[1:])
    if not common:
        return _unavailable("it states several licences, and not whether all of them hold")
    return {"value": sorted(common)}


def _unavailable(why: str) -> dict[str, str]:
    return {"unavailable": why}
