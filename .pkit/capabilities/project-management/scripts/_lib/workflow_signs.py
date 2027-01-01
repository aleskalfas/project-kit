"""Each check a change takes from the host's workflows: a workflow, its pull-request
trigger, a job or a step, removed or altered
([project-management:DEC-109-merges-on-the-setting] point 5).

What a change adds is no loss: a workflow, a trigger, a job, or a step among those that
stay in their order. A comment and the order of keys are no change.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from pathlib import PurePosixPath
from typing import Any

from _lib.tree_state import TreeState, Unread, written

FOLDER = PurePosixPath(".github/workflows")
_SUFFIXES = (".yml", ".yaml")
#: The events that run a workflow on a pull request.
_PULL_REQUEST = ("pull_request", "pull_request_target")


def checks_gone(tip: TreeState, landing: TreeState, moved: Mapping[str, str]) -> Iterator[str]:
    """What the change does to each workflow the tip holds, as words that finish "This
    change ...". `moved` is where git finds each file moved to."""
    for path in sorted(filter(_is_workflow, tip.files)):
        now = path if path in landing.files else moved.get(path, "")
        if not _is_workflow(now):
            yield f"removes the workflow {path}"
        elif tip.files[path] != landing.files.get(now):
            yield from _altered(path, _workflow(tip, path), _workflow(landing, now))


def _is_workflow(path: str) -> bool:
    pure = PurePosixPath(path)
    return pure.parent == FOLDER and pure.suffix in _SUFFIXES


def _workflow(state: TreeState, path: str) -> Mapping[Any, Any]:
    found = state.mapping(path)
    jobs = found.get("jobs")
    if not isinstance(jobs, Mapping) or not all(isinstance(job, Mapping) for job in jobs.values()):
        raise Unread(f"{path} holds no jobs that can be read, at {state.name}")
    return found


def _altered(path: str, was: Mapping[Any, Any], now: Mapping[Any, Any]) -> Iterator[str]:
    before, after = _triggers(was.get("on")), _triggers(now.get("on"))
    for event in _PULL_REQUEST:
        if event in before and event not in after:
            yield f"removes the trigger `{event}` of {path}"
        elif event in before and written(before[event] or None) != written(after[event] or None):
            yield f"alters the trigger `{event}` of {path}"
    for key in sorted({*was, *now} - {"on", "jobs"}, key=str):
        if written(was.get(key)) != written(now.get(key)):
            yield f"alters `{key}` for the whole of {path}"
    for name, job in was["jobs"].items():
        if name not in now["jobs"]:
            yield f"removes the job `{name}` of {path}"
        else:
            yield from _job_altered(f"the job `{name}` of {path}", job, now["jobs"][name])


def _triggers(on: Any) -> Mapping[Any, Any]:
    """Each event of a workflow with its settings, from any form the host takes."""
    if isinstance(on, Mapping):
        return on
    return dict.fromkeys(on if isinstance(on, list) else [on])


def _job_altered(said: str, was: Mapping[Any, Any], now: Mapping[Any, Any]) -> Iterator[str]:
    keys = {*was, *now} - {"steps"}
    if any(written(was.get(key)) != written(now.get(key)) for key in keys):
        yield f"alters {said}"
    before, after = _steps(was), _steps(now)
    kept = {_label(step) for step in after}
    left = [written(step) for step in after]
    for number, step in enumerate(before, 1):
        if written(step) in left:
            left = left[left.index(written(step)) + 1 :]
            continue
        label = _label(step)
        how = "alters or moves" if label in kept else "removes"
        yield f"{how} the step `{label or number}` in {said}"


def _steps(job: Mapping[Any, Any]) -> Sequence[Any]:
    steps = job.get("steps") or []
    if not isinstance(steps, list):
        raise Unread("a job's steps are no list")
    return steps


def _label(step: Any) -> str:
    """What a person knows a step by: its name, the action it uses or its command's first
    line."""
    if not isinstance(step, Mapping):
        return ""
    said = next((str(step[key]) for key in ("name", "uses", "run") if step.get(key)), "")
    return said.strip().partition("\n")[0]
