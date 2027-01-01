"""The settings in force of TypeScript's checker for each program, beside the bundle's
([software-engineering-javascript:DEC-001-javascript-typescript-floor] points 2 and 4;
[software-engineering:DEC-005-floor-of-checks] point 10).

TypeScript reads a program's configuration and those it extends (`_lib.programs.chain`), the
extended first, each `compilerOptions` laid over the one before. The rules in force are the
options the bundle's settings turn on, read as TypeScript 7 reads them:

- **Strict mode's checks,** each on where the configurations set it on, and where they set
  nothing, as `strict` is, which is on unless a configuration turns it off.
- **`checkJs`,** which checks the types of JavaScript, off unless set; **`allowJs`,** which
  takes JavaScript into the program, as `checkJs` is unless set; and
  **`erasableSyntaxOnly`,** which refuses syntax that does not vanish with the types, such
  as an `enum`, off unless set.

A program's entry says whether its configuration, or one it extends, is the bundle's
`settings/tsconfig-floor.json`, as the tree under check holds it.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from _lib import answer, programs, projects

#: The bundle's settings for TypeScript's checker, which each program's configuration extends.
FLOOR = projects.SETTINGS / "tsconfig-floor.json"

#: The checks strict mode turns on, each as its own option names it.
STRICT = (
    "alwaysStrict",
    "noImplicitAny",
    "noImplicitThis",
    "strictBindCallApply",
    "strictBuiltinIteratorReturn",
    "strictFunctionTypes",
    "strictNullChecks",
    "strictPropertyInitialization",
    "useUnknownInCatchVariables",
)


def rules(options: Mapping[str, Any]) -> frozenset[str]:
    """The options among the bundle's that `options` leaves on (module docstring)."""
    strict = options.get("strict", True) is not False
    on = {name for name in STRICT if options.get(name, strict) is True}
    check_js = options.get("checkJs") is True
    on.update(
        name
        for name, value in (
            ("checkJs", check_js),
            ("allowJs", options.get("allowJs", check_js) is True),
            ("erasableSyntaxOnly", options.get("erasableSyntaxOnly") is True),
        )
        if value
    )
    return frozenset(on)


def options(chain: list[Path]) -> dict[str, Any]:
    """The compiler's options the configurations of `chain` set, the last laid over the
    others."""
    merged: dict[str, Any] = {}
    for configuration in chain:
        own = programs.read(configuration).get("compilerOptions")
        if isinstance(own, Mapping):
            merged.update(own)
    return merged


def entry(tree: Path, configuration: str, files: list[str]) -> dict[str, Any]:
    """The settings in force for `files`, of the program `configuration` in `tree`."""
    chain = programs.chain(tree / configuration)
    floor = projects.in_tree(FLOOR, tree).resolve()
    return {
        "tool": answer.TSC,
        "files": files,
        "configuration": configuration,
        "extends": floor in chain,
        "rules": sorted(rules(options(chain))),
    }


def bundle_rules(tree: Path) -> list[str]:
    """The rules the bundle's own settings hold alone, as the tree under check holds them."""
    return sorted(rules(options(programs.chain(projects.in_tree(FLOOR, tree)))))
