"""The command's interpreter: the vulnerabilities OSV knows at a version of a package on PyPI,
those of malicious packages among them (https://google.github.io/osv.dev/post-v1-query/).
"""

from __future__ import annotations

from typing import Any

from _lib import web

QUERY = "https://api.osv.dev/v1/query"

#: The most pages read of one answer. A page holds up to a thousand vulnerabilities.
PAGES = 10


def known(package: str, version: str) -> list[dict[str, Any]]:
    """Each vulnerability by its ids, less those withdrawn, from every page of the answer."""
    question: dict[str, Any] = {
        "package": {"name": package, "ecosystem": "PyPI"},
        "version": version,
    }
    found: list[dict[str, Any]] = []
    for _ in range(PAGES):
        page = web.read(QUERY, question)
        with web.form_of("OSV"):
            # OSV answers an empty object where it knows none, and never with nothing.
            for entry in page.get("vulns", []):
                if not entry.get("withdrawn"):
                    aliases = sorted(web.words(a) for a in entry.get("aliases", []))
                    found.append({"id": web.words(entry["id"]), "aliases": aliases})
            token = page.get("next_page_token")
        if not token:
            return sorted(found, key=lambda v: str(v["id"]))
        question["page_token"] = token
    raise web.SourceFailed(f"OSV answered for {package} with more than {PAGES} pages")
