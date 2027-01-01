"""The denies a command's working runs take, and the mark they give a refused call
(ADR-073 point 2, ADR-134 point 3).

A working run is allowed what the project's own permission rules allow. Above those, the
capability whose command starts it declares denies for its runs, beside the rules of its
confined runs (`run_rules`): lists of what they refuse, with no exception, so a native
rule of the harness holds each, and the mark names exactly the calls they stop.

Both the rules and the code that judges by them are read from the tree the caller names,
the default branch's head the run's record names, never from the run's clone.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from project_kit import run_rules

#: How a run calls the methodology's command in a project that serves it through its own
#: toolchain. A native rule matches a command's leading words alone, so each deny of the
#: command is written in this form too.
METHODOLOGY_RUNNERS = (("uv", "run"),)

#: The three marks (ADR-134 point 3), as the permission core gives them.
REFUSED = "refused"
NOT_REFUSED = "not-refused"
CANNOT_TELL = "cannot-tell"
MARKS = frozenset({REFUSED, NOT_REFUSED, CANNOT_TELL})


@dataclass(frozen=True)
class BuildDenies:
    """A command's own denies: each privilege with its recognizer, in the order the run's
    rules name them."""

    recognizers: tuple[tuple[str, Mapping[str, Any]], ...]

    def native(self) -> tuple[dict[str, Any], ...]:
        """The denies in a runner's rule forms: a whole tool, or a command's words."""
        rules: list[dict[str, Any]] = []
        for _, recognizer in self.recognizers:
            rules += [{"tool": tool} for tool in _strings(recognizer.get("tool"))]
            for matcher in _mappings(recognizer.get("bash")):
                words = [str(matcher["cmd"]), *_strings(matcher.get("args"))]
                rules.append({"command": words})
                if words[0] == "pkit":
                    rules += [{"command": [*runner, *words]} for runner in METHODOLOGY_RUNNERS]
        return tuple(rules)

    def held(self) -> tuple[dict[str, str], ...]:
        """How each privilege is held, as `pkit agents rules` shows it."""
        return tuple({"privilege": name, "how": "native deny"} for name, _ in self.recognizers)


def read(root: Path, rules_of: str) -> BuildDenies | str:
    """The denies the run `rules_of` names declares, read at `root`, or why no working run
    starts under them: a rule that names no privilege of the capability's own, or one with
    an exception or in a form no native rule names."""
    rules = run_rules.read(root, rules_of)
    if isinstance(rules, str):
        return rules
    found: list[tuple[str, Mapping[str, Any]]] = []
    for rule in rules.rules:
        name = str(rule.get("privilege") or "").removeprefix("[privilege-catalog:")[:-1]
        entry = rules.privileges.get(name)
        if not isinstance(entry, Mapping):
            return f"the deny of {name or 'nothing'} names no privilege {rules.capability} declares"
        recognizer = _mapping(cast("Mapping[str, Any]", entry).get("recognize"))
        outside = sorted(set(recognizer) - {"tool", "bash"})
        if outside:
            return (
                f"the deny of {name} holds {', '.join(outside)}: a working run's own denies are "
                "lists of whole tools and commands, with no exception (ADR-134 point 3)"
            )
        found.append((name, recognizer))
    return BuildDenies(tuple(found))


def view(root: Path, rules_of: str, agent: str) -> run_rules.RunProjection | None:
    """What a working run under `rules_of` is denied, as `pkit agents rules` shows it, or
    None where the command's runs are not working runs, or declare no run."""
    denies = read(root, rules_of)
    if isinstance(denies, str):
        return None
    return run_rules.RunProjection(
        allow=(),
        deny=(*denies.native(), *model_denies(root, agent)),
        excluded_candidates=(),
        forms=(),
        held=denies.held(),
    )


def model_denies(root: Path, agent: str) -> tuple[dict[str, Any], ...]:
    """The denies the permission model at `root` holds for `agent` or for every agent, in
    a runner's rule forms, where such a form names them whole. The permission hook holds
    the rest, by the same model."""
    catalog, grants = run_rules.model_denies(root, agent)
    rules: list[dict[str, Any]] = []
    for grant in grants:
        if grant.get("scope"):
            continue  # a scope confines, which the sandbox holds and no rule names
        named: Any = grant.get("privilege")
        for token in [named] if isinstance(named, str) else _strings(named):
            name = token.removeprefix("[privilege-catalog:").removesuffix("]")
            recognizer = _mapping(_mapping(catalog.get(name)).get("recognize"))
            rules += [{"tool": tool} for tool in _strings(recognizer.get("tool"))]
            rules += [
                {"command": [str(matcher["cmd"])]}
                for matcher in _mappings(recognizer.get("bash"))
                if set(matcher) == {"cmd"}
            ]
    return tuple(rules)


def mark(root: Path, denies: BuildDenies, tool: str, given: str) -> str:
    """Whether `denies` refuse the call of `tool` with the input `given`, a JSON document
    as the harness reported it, judged by the permission core at `root`. What cannot be
    judged, as where `root` holds a core without this reading, cannot be told."""
    from project_kit import permissions

    try:
        reading = permissions.refused_calls_core(root)
        answer = reading.mark(
            permissions.decision_core(root),
            [recognizer for _, recognizer in denies.recognizers],
            tool,
            _input(given),
        )
    except Exception:  # judging failed, whatever its cause: the call may be one they refuse
        return CANNOT_TELL
    return answer if answer in MARKS else CANNOT_TELL


def _input(given: str) -> object:
    """A call's input as the harness reported it, or None where it is no JSON document."""
    try:
        return json.loads(given)
    except ValueError:
        return None


def _mapping(value: object) -> Mapping[str, Any]:
    return cast("Mapping[str, Any]", value) if isinstance(value, Mapping) else {}


def _mappings(value: object) -> Sequence[Mapping[str, Any]]:
    items = cast("list[object]", value) if isinstance(value, list) else []
    return [cast("Mapping[str, Any]", item) for item in items if isinstance(item, Mapping)]


def _strings(value: object) -> Sequence[str]:
    items = cast("list[object]", value) if isinstance(value, list) else []
    return [item for item in items if isinstance(item, str)]
