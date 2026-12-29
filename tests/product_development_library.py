"""Where the modules of product-development's shared code lie (ADR-129). A test asks for a module by
its bare name, and never says which folder of `_lib/` it lies in."""

from __future__ import annotations

from types import ModuleType

from tests.in_process import CAPABILITIES, load

LIB = CAPABILITIES / "product-development/scripts/_lib"

#: Each module by its name, with its name inside `_lib`, as `common.ids` for `ids`. No two modules
#: share a name, which the test of the folders' order holds.
_INSIDE = {
    path.stem: ".".join(path.relative_to(LIB).with_suffix("").parts)
    for path in LIB.rglob("*.py")
    if path.stem != "__init__"
}


def load_named(*names: str) -> tuple[ModuleType, ...]:
    """The capability's modules and commands, loaded together as `load` does: a name ending `.py`
    is a command's, any other a module's."""
    inside = [name if name.endswith(".py") else _INSIDE[name] for name in names]
    return load("product-development", *inside)
