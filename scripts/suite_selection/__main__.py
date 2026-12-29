"""`python -m scripts.suite_selection <command>`: `select`, `misses` or `proof` (ADR-114)."""

from __future__ import annotations

import sys
from collections.abc import Sequence

from scripts.suite_selection import misses, proof, select

COMMANDS = {"select": select.main, "misses": misses.main, "proof": proof.main}


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] not in COMMANDS:
        print(
            f"usage: python -m scripts.suite_selection {{{','.join(COMMANDS)}}} ...",
            file=sys.stderr,
        )
        return 2
    return COMMANDS[args[0]](args[1:])


if __name__ == "__main__":
    sys.exit(main())
