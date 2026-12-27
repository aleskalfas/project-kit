"""The command's interpreter: the vulnerabilities OSV knows at a version of a package on PyPI,
those of malicious packages among them (https://google.github.io/osv.dev/post-v1-query/).
"""

from __future__ import annotations

from typing import Any

from _lib import web

QUERY = "https://api.osv.dev/v1/query"


def known(package: str, version: str) -> list[dict[str, Any]]:
    """Each vulnerability by its ids, less those withdrawn, from every page of the answer."""
    question: dict[str, Any] = {
        "package": {"name": package, "ecosystem": "PyPI"},
        "version": version,
    }
    found: list[dict[str, Any]] = []
    while True:
        page = web.read(QUERY, question)
        with web.form_of("OSV"):
            # OSV answers an empty object where it knows none, and never with nothing.
            for entry in page.get("vulns", []):
                if not entry.get("withdrawn"):
                    found.append({"id": entry["id"], "aliases": sorted(entry.get("aliases", []))})
            token = page.get("next_page_token")
        if not token:
            return sorted(found, key=lambda v: str(v["id"]))
        question["page_token"] = token
