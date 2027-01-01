"""The command line of the working form of an agent run, and of the calls about one
(`working_runs`, `kept_runs`; `.pkit/cli/README.md`, "Agent runs").

`pkit agents run` takes the working form's options through `working_options`, and hands
them to `run`. The calls that start no agent are commands of their own in the same group,
which `cli` attaches: `can-start`, `check-build` and `kept-run`.

`cli` imports this module on every start, so it imports what runs only where a command of
its own does, as `cli` does (#2310).
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any, TypeVar, cast

import click

from project_kit.install import find_target_root

if TYPE_CHECKING:
    from project_kit import build_checks, working_runs
    from project_kit.process_exchange import Exchange

_Command = TypeVar("_Command", bound=Callable[..., Any])

#: The words `kept_runs` takes of a run's caller, spelled here so no start imports it.
_WORDS = ("built", "cleared", "brought-back", "last-word")

_SHAPING = (
    click.option(
        "--default-head",
        "default_head",
        metavar="SHA",
        help="Working: the full id of the default branch's head, which the run's runner, "
        "settings, hook, permission model, definition and rules are read from.",
    ),
    click.option(
        "--host",
        "hosts",
        multiple=True,
        metavar="HOST",
        help="Working: a host the run's commands may reach, a wildcard allowed. Repeatable; "
        "none by default. One that reaches the remote's or the tracker's hosts refuses the run.",
    ),
    click.option(
        "--tracker-host",
        "tracker_host",
        metavar="HOST",
        help="Working: the host of the project's work tracker, which no listed host may reach.",
    ),
    click.option(
        "--allow-once",
        "allow_once",
        metavar="RULE",
        help="Working: one permission rule in the harness's own form, given to this run alone. "
        "No allow lifts a deny.",
    ),
    click.option(
        "--resume",
        "resume",
        is_flag=True,
        default=False,
        help="Working: resume the session of the Task's latest run, in the clone kept for it.",
    ),
)

_RUNNING = (
    click.option(
        "--task",
        default=None,
        metavar="TASK",
        help="Working: the Task the run builds, which names the run's record in this clone. "
        "With it, the run edits and commits in a clone the backbone keeps for the caller.",
    ),
    click.option(
        "--branch",
        default=None,
        metavar="BRANCH",
        help="Working: the branch the run's clone is on, started at --commit.",
    ),
    click.option(
        "--progress",
        default=None,
        metavar="NAME",
        help="Working: the name of the file, in the run's record, that each event of the "
        "harness is written to with its time.",
    ),
    click.option(
        "--idle",
        "idle_seconds",
        type=click.IntRange(min=1),
        default=None,
        metavar="SECONDS",
        help="Working: end the harness where it reports no event for this long.",
    ),
)

_EXCHANGE = click.option(
    "--exchange",
    type=click.IntRange(min=3),
    default=None,
    metavar="DESCRIPTOR",
    help="Working: the number of an open stream socket this command inherits. It tells the "
    "caller there of the run and of each process, which runs nothing until the caller answers.",
)


def _all_of(*options: Callable[[Any], Any]) -> Callable[[_Command], _Command]:
    def decorate(command: _Command) -> _Command:
        for option in reversed(options):
            command = cast("_Command", option(command))
        return command

    return decorate


#: The options the working form adds to `pkit agents run`.
working_options = _all_of(*_RUNNING, *_SHAPING, _EXCHANGE)


def asked_for(options: Mapping[str, Any]) -> bool:
    """Whether the options of `pkit agents run` ask for a working run."""
    return any(value not in (None, False, ()) for value in options.values())


def run(
    agent: str,
    brief: str,
    options: Mapping[str, Any],
    *,
    commit: str | None,
    rules_of: str | None,
    limit_seconds: int,
    effort: str | None,
) -> working_runs.WorkingRun:
    """Run `agent` in the working form the options ask for. Raises `click.UsageError` where
    one the form needs is missing."""
    needed = {
        "--task": options["task"],
        "--rules-of": rules_of,
        "--default-head": options["default_head"],
        "--tracker-host": options["tracker_host"],
        "--progress": options["progress"],
        "--idle": options["idle_seconds"],
        "--exchange": options["exchange"],
    }
    from project_kit import working_runs

    if missing := [name for name, value in needed.items() if value is None]:
        raise click.UsageError(f"a working run needs {', '.join(missing)} too.")
    shape = _shape(agent, rules_of, effort, options, options["task"])
    request = working_runs.Request(
        shape=shape,
        brief=brief,
        task=options["task"],
        progress=options["progress"],
        limit_seconds=limit_seconds,
        idle_seconds=options["idle_seconds"],
        branch=options["branch"],
        commit=commit,
    )
    if problems := request.problems():
        raise click.UsageError("; ".join(problems))
    return working_runs.run(_project(), request, _exchange(options["exchange"]))


def _shape(
    agent: str,
    rules_of: str | None,
    effort: str | None,
    options: Mapping[str, Any],
    task: str | None,
) -> working_runs.Shape:
    from project_kit import working_runs

    return working_runs.Shape(
        agent=agent,
        rules_of=rules_of or "",
        default_head=options["default_head"] or "",
        tracker_host=options["tracker_host"] or "",
        hosts=tuple(options["hosts"]),
        effort=effort,
        allow_once=options["allow_once"],
        resumes=task if options["resume"] else None,
    )


def _project() -> Path:
    root = find_target_root()
    if root is None:
        raise click.ClickException("not in a project tree.")
    return root


def _exchange(descriptor: int) -> Exchange:
    from project_kit.process_exchange import Exchange

    try:
        return Exchange(descriptor)
    except OSError as exc:
        raise click.UsageError(
            f"--exchange {descriptor} names no open stream socket: {exc}"
        ) from exc


def render(ran: working_runs.WorkingRun) -> str:
    """The run's document as one line of JSON, keys sorted."""
    return json.dumps(ran.as_json(), sort_keys=True, ensure_ascii=False) + "\n"


def _write(document: Mapping[str, Any]) -> None:
    click.echo(json.dumps(document, sort_keys=True, ensure_ascii=False))


@click.command("can-start")
@click.argument("agent", metavar="AGENT")
@click.option(
    "--rules-of",
    "rules_of",
    required=True,
    metavar="CAPABILITY:COMMAND",
    help="The command whose rules hold the run.",
)
@click.option(
    "--effort", default=None, metavar="LEVEL", help="The effort level the run would have."
)
@click.option("--task", default=None, metavar="TASK", help="With --resume: the Task it resumes.")
@_all_of(*_SHAPING)
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def can_start(
    agent: str, rules_of: str, effort: str | None, task: str | None, as_json: bool, **options: Any
) -> None:
    """Say whether a working run of AGENT could start here, and start nothing (ADR-134
    point 1).

    Tests what the run itself would be refused for before its harness starts, and what a
    build's check would be, with the same code, and starts the sandbox of the checks once on
    a command that does nothing. Names every cause it finds, never only the first. It makes
    no clone and no record, and promises nothing: the run tests again.

    With --json: `schema_version` (1), `can_start` and `causes`.

    Exit 0 where the run can start; 1 where it cannot; 2 on a usage error.
    """
    from project_kit import working_runs

    if options["default_head"] is None or options["tracker_host"] is None:
        raise click.UsageError("give --default-head and --tracker-host.")
    if options["resume"] != (task is not None):
        raise click.UsageError("--resume and --task go together.")
    shape = _shape(agent, rules_of, effort, options, task)
    causes = working_runs.can_start(_project(), shape)
    if as_json:
        _write(
            {
                "schema_version": working_runs.DOCUMENT_VERSION,
                "can_start": not causes,
                "causes": causes,
            }
        )
    else:
        click.echo("A working run can start." if not causes else "No working run can start:")
        for cause in causes:
            click.echo(f"  {cause}")
    sys.exit(1 if causes else 0)


@click.command("check-build")
@click.argument("task", metavar="TASK")
@click.option(
    "--run",
    "run_id",
    default=None,
    metavar="ID",
    help="The run whose checks these are, which must be the Task's latest.",
)
@_EXCHANGE
@click.option(
    "--json", "as_json", is_flag=True, default=False, help="Emit the stable JSON document."
)
def check_build(task: str, run_id: str | None, exchange: int | None, as_json: bool) -> None:
    """Run a build's checks in the clone kept for TASK, with no agent, and check the clone
    again (ADR-134 point 2).

    Standard input holds the checks, a JSON list of objects, each `name`, `command` (a list
    of words, run with no shell) and `limit_seconds`. An empty list only checks the clone.
    Each runs in the sandbox the run had, with no sign-in, one after another; one that fails
    stops no other. With checks, --run and --exchange are needed.

    With --json: `schema_version` (1), `ending` (`finished`, `refused` or `cannot-run`),
    `reason`, `causes`, `checks` (each `name`, `ending`: `passed`, `failed`, `timed-out` or
    `did-not-run`, `exit_code`, `output` and `reason`) and `check`, the clone's.

    Exit 0 where every check passed and the clone is clean; 1 otherwise; 2 on a usage error.
    """
    from project_kit import agent_runs, build_checks

    checks = _checks(click.get_binary_stream("stdin").read())
    if checks and (run_id is None or exchange is None):
        raise click.UsageError("with checks, give --run and --exchange.")
    held = None if exchange is None else _exchange(exchange)
    done = build_checks.run_checks(_project(), task, run_id, checks, held)
    if as_json:
        _write(done.as_json())
    else:
        click.echo(f"{done.ending}{': ' + done.reason if done.reason else ''}")
        for cause in done.causes:
            click.echo(f"  {cause}")
        for one in done.checks:
            click.echo(f"  {one['name']}: {one['ending']}")
        click.echo(f"the clone: {done.check.verdict}")
        for change in done.check.changes:
            click.echo(f"  {change}")
    passed = all(one["ending"] == "passed" for one in done.checks)
    clean = done.check.verdict == "clean"
    sys.exit(0 if done.ending == agent_runs.FINISHED and passed and clean else 1)


def _checks(given: bytes) -> list[build_checks.CheckAsked]:
    """The checks standard input names. Raises `click.UsageError`."""
    from project_kit import build_checks

    try:
        document: Any = json.loads(given or b"[]")
    except ValueError as exc:
        raise click.UsageError(f"standard input holds no JSON: {exc}") from exc
    asked: list[build_checks.CheckAsked] = []
    for one in cast("list[object]", document if isinstance(document, list) else [document]):
        empty: Mapping[str, Any] = {}
        fields = cast("Mapping[str, Any]", one) if isinstance(one, Mapping) else empty
        name, words = fields.get("name"), fields.get("command")
        limit = fields.get("limit_seconds")
        command = cast("list[object]", words) if isinstance(words, list) else []
        whole = [word for word in command if isinstance(word, str)]
        if not isinstance(name, str) or type(limit) is not int or len(whole) != len(command):
            raise click.UsageError(
                "standard input is a list of checks, each a name, a list of words and a limit."
            )
        asked.append(build_checks.CheckAsked(name, tuple(whole), limit))
    return asked


@click.command("kept-run")
@click.argument("task", metavar="TASK")
@click.option(
    "--word", type=click.Choice(_WORDS), default=None, help="The word the run's caller gives of it."
)
@click.option(
    "--run",
    "run_id",
    default=None,
    metavar="ID",
    help="With --word: the run it is of. The latest by default.",
)
def kept_run(task: str, word: str | None, run_id: str | None) -> None:
    """Say what the backbone keeps of TASK's working runs in this clone, and start no agent
    (ADR-100 point 2).

    Without --word, it first ends what is left of those runs and of their checks, unless
    the latest run's caller lives or cannot be told ended. `built` and `cleared` keep or
    clear the commit the latest run ended built at. `brought-back` removes its clone and the
    records that name it. `last-word` says that the run's caller writes nothing more.

    One line of JSON: `schema_version` (1), `ending` (`done`, `none-found`, `unreadable`,
    `caller-lives` or `not-taken`), `reason`, `nothing_left` (null where it did not look)
    and `run`, what the record names.

    Exit 0 where the ending is `done`; 1 otherwise; 2 on a usage error.
    """
    from project_kit import agent_runs, kept_runs

    if run_id is not None and word is None:
        raise click.UsageError("--run goes only with --word.")
    if agent_runs.inside_a_run("", confined=False) is not None:
        raise click.ClickException(agent_runs.INSIDE_A_RUN)
    root = _project()
    document = (
        kept_runs.look(root, task) if word is None else kept_runs.tell(root, task, word, run_id)
    )
    _write(document)
    sys.exit(0 if document["ending"] == kept_runs.DONE else 1)


#: The calls about a working run that start no agent, for the `agents` group.
COMMANDS: tuple[click.Command, ...] = (can_start, check_build, kept_run)
