"""product-development's migrations, each run as an upgrade runs it."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from tests.in_process import CAPABILITIES

MIGRATIONS = CAPABILITIES / "product-development/migrations"


def test_the_renamed_modules_are_removed_and_nothing_else(tmp_path: Path) -> None:
    lib = tmp_path / ".pkit/capabilities/product-development/scripts/_lib"
    lib.mkdir(parents=True)
    ours = '"""What the read-only commands share, `show` and `status`."""\n'
    for name in ("views.py", "element_views.py", "record_lines.py"):
        (lib / name).write_text(ours, encoding="utf-8")
    (lib / "shaping_views.py").write_text("# another's\n", encoding="utf-8")

    for _ in range(2):
        subprocess.run(
            ["bash", str(MIGRATIONS / "0.2.0/001-lines-not-views.sh")],
            env={**os.environ, "ROOT": str(tmp_path)},
            check=True,
        )

        assert sorted(each.name for each in lib.iterdir()) == [
            "record_lines.py",
            "shaping_views.py",
        ]
