"""The command's interpreter: how often PyPI's packages were downloaded in the last month, by the
top-pypi-packages dataset, which holds the 15,000 most downloaded and is made on the first of
each month from PyPI's public download records (https://github.com/hugovk/top-pypi-packages).
"""

from __future__ import annotations

import re
from typing import Any

from _lib import web
from _lib.names import normal

#: The day the counts were made, which a time may follow.
_DAY = re.compile(r"(\d{4}-\d{2}-\d{2})(?:[T ].*)?")

DATASET = "https://hugovk.dev/top-pypi-packages/top-pypi-packages.min.json"


def last_month() -> dict[str, Any]:
    """The day the counts were made, and each package's count."""
    document = web.read(DATASET)
    with web.form_of("top-pypi-packages"):
        counts = {normal(row["project"]): int(row["download_count"]) for row in document["rows"]}
        counted = web.words(document["last_update"], _DAY)[:10]
    if not counts:
        raise web.SourceFailed("top-pypi-packages counts no package")
    return {"counted": counted, "counts": counts}
