"""product-development's commands as `package.yaml` names them: the backbone starts each one's script
as a program of its own, so each must be one."""

from __future__ import annotations

import os
from collections.abc import Iterator, Mapping
from typing import Any

import pytest

from tests.product_development_world import CAPABILITY, read


def scripts(commands: Mapping[str, Any], *above: str) -> Iterator[tuple[str, str]]:
    """Each command under `commands`, in its words, with the script that runs it."""
    for word, held in commands.items():
        if isinstance(held.get("script"), str):
            yield " ".join((*above, word)), held["script"]
        else:
            yield from scripts(held, *above, word)


COMMANDS = dict(scripts(read(CAPABILITY, "package.yaml")["commands"]))


@pytest.mark.parametrize("command", COMMANDS)
def test_the_script_of_each_command_can_be_run(command: str) -> None:
    script = CAPABILITY / COMMANDS[command]
    assert script.is_file()
    assert os.access(script, os.X_OK), f"`{COMMANDS[command]}` is not executable"
