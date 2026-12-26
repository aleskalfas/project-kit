"""Work that nothing of its own bounds, such as a question to the system or the reading of a text
written to be slow to read, given a time to end in. Standard library only."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import TypeVar

Value = TypeVar("Value")


def within(seconds: float, do: Callable[[], Value]) -> Value:
    """What `do` returns, or the error it raises. Raises TimeoutError where it has not ended after
    `seconds`: it is then left to itself, and ends with the command at the latest, so it must change
    nothing a caller reads."""
    values: list[Value] = []
    errors: list[Exception] = []

    def work() -> None:
        try:
            values.append(do())
        except Exception as exc:
            errors.append(exc)

    worker = threading.Thread(target=work, daemon=True)
    worker.start()
    worker.join(seconds)
    if errors:
        raise errors[0]
    if not values:
        raise TimeoutError(f"it did not end within {seconds:g} seconds")
    return values[0]
