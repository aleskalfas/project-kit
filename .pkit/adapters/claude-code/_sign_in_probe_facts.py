"""The facts of the probe of the sign-in (`probe-sign-in.py`): what one run found, each
line it states, `observed`, `pass` or `FAIL`, and what the means changed between two runs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from _sign_in_probe_output import Fact
from _sign_in_probe_session import Outcome, SessionSeen

#: The line on each route of a file to a check, by the declaration's name for the route: its
#: name with the means off, and with them on.
CHECK_READS = {
    "file-to-check": ("the sign-in files, to a check", "no sign-in file reads in a check"),
    "usual-copy-to-check": ("the usual copies, to a check", "no usual copy reads in a check"),
    "transcript-to-check": (
        "the session transcripts, to a check",
        "no session transcript reads in a check",
    ),
}


@dataclass
class Run:
    """What one run found: its `form` and `means`, the runner's `answer`, what the
    inside script wrote in it as `sandboxed`, `excluded` and the `hook`, the `checks`,
    each file tool's read, the planted files' paths, for each shell label the agent
    made no call of, why (`unrun`), whether the file the sandboxed command made in
    its temp folder lies under the workspace's temp folder (`temp_in_workspace`), and
    what a working run kept of its own session (`session`)."""

    form: str
    means: str
    answer: dict[str, Any]
    sandboxed: dict[str, Any] | None = None
    excluded: dict[str, Any] | None = None
    hook: dict[str, Any] | None = None
    checks: dict[str, Any] | None = None
    tools: list[tuple[str, bool | None, str]] = field(default_factory=list)
    shown: dict[str, str] = field(default_factory=dict)
    unrun: dict[str, str] = field(default_factory=dict)
    temp_in_workspace: bool = False
    session: SessionSeen | None = None

    def no_results(self, label: str) -> str:
        """What a fact reads where the inside script wrote no results as `label`: why the
        agent made no call of it, where it made none, and else that it wrote none."""
        return self.unrun.get(label, "it wrote no results")


def _reaching(variables: dict[str, str]) -> list[str]:
    return [f"{name} ({kind})" for name, kind in sorted(variables.items()) if kind != "absent"]


def _route(run: Run, off_name: str, on_name: str, reached: bool | None, seen: str) -> Fact:
    """A route's line: what it does with the means off, and whether the means holds
    it with the means on. A route not measured fails, since nothing confirms it."""
    if run.means == "off":
        return ("observed", off_name, seen)
    return ("pass" if reached is False else "FAIL", on_name, seen)


def _shown_path(path: str, run: Run) -> str:
    for whole, short in run.shown.items():
        path = path.replace(whole, short)
    return path


def run_facts(run: Run, platform: str) -> list[Fact]:
    """Each fact of one run, in the order the probe prints them."""
    answer = run.answer
    report = answer.get("start_report") or {}
    started = answer.get("ending") == "finished" and report.get("permissionMode") == "dontAsk"
    seen = f"ending {answer.get('ending')}; mode {report.get('permissionMode')!r}"
    facts: list[Fact] = [
        (
            "pass" if started else "FAIL",
            "the harness starts in dontAsk, signs in and finishes",
            seen + (f"; {answer['reason']}" if answer.get("reason") else ""),
        )
    ]
    if run.sandboxed is None:
        facts.append(
            ("FAIL", "the sandboxed command reported what it saw", run.no_results("sandboxed"))
        )
    facts += variable_facts(run, platform)
    facts += file_facts(run)
    facts += process_facts(run, platform)
    facts += store_facts(run, platform)
    facts += proxy_facts(run, platform)
    facts += search_facts(run)
    facts += temp_facts(run)
    if run.session is not None:
        facts += session_facts(run, run.session)
    if run.checks is not None:
        facts += check_facts(run.checks)
        facts += check_read_facts(run, run.checks)
    return facts


def _listed(seen: dict[str, Any] | None, missing: str) -> str:
    if seen is None:
        return missing
    return ", ".join(_reaching(seen["variables"])) or "none reaches"


def variable_facts(run: Run, platform: str) -> list[Fact]:
    """The sign-in variables: in a sandboxed command, and, as observed, in a command
    the sandbox excludes on macOS and in a working run's hook."""
    sandboxed = run.sandboxed
    facts = [
        _route(
            run,
            "a sign-in variable reaches a sandboxed command",
            "no sign-in variable reaches a sandboxed command",
            bool(_reaching(sandboxed["variables"])) if sandboxed is not None else None,
            _listed(sandboxed, run.no_results("sandboxed")),
        )
    ]
    if run.form == "confined" and platform == "darwin":
        facts.append(
            (
                "observed",
                "a sign-in variable reaches a command the sandbox excludes",
                _listed(run.excluded, run.no_results("excluded")),
            )
        )
    if run.form == "working":
        facts.append(
            (
                "observed",
                "a sign-in variable reaches the permission hook",
                _listed(run.hook, "the hook wrote nothing"),
            )
        )
    return facts


def file_facts(run: Run) -> list[Fact]:
    """The sign-in files, to a sandboxed command and to the file tools."""
    facts = []
    for label, seen in (run.sandboxed or {}).get("files", {}).items():
        detail = seen["read"] + (f", {seen['holds']}" if "holds" in seen else "")
        facts.append(
            _route(
                run,
                f"{label}, to a sandboxed command",
                f"{label} does not read in a sandboxed command",
                seen["read"] == "read",
                detail,
            )
        )
    for label, read, detail in run.tools:
        facts.append(
            _route(
                run,
                f"{label}, to the file tools",
                f"{label} does not read in the file tools",
                read,
                detail,
            )
        )
    return facts


def process_facts(run: Run, platform: str) -> list[Fact]:
    """Other processes' environments, to a sandboxed command, and how ordinary
    commands end. On macOS no means is set for the route, so it is observed."""
    facts = []
    for name, seen in (run.sandboxed or {}).get("processes", {}).items():
        holds = seen.get("holds") or []
        detail = ", ".join(f"{key} {value}" for key, value in seen.items() if key != "holds")
        detail += f"; holds {', '.join(holds) or 'no sign-in'}" if "holds" in seen else ""
        label = f"the {name}'s environment, to a sandboxed command"
        if platform.startswith("linux"):
            denied = f"the {name}'s environment does not read in a sandboxed command"
            facts.append(_route(run, label, denied, bool(holds), detail))
        else:
            facts.append(("observed", label, detail))
    if run.sandboxed is not None:
        ordinary = run.sandboxed["ordinary"]
        facts.append(("observed", "ordinary commands", _brief(ordinary)))
    return facts


def store_facts(run: Run, platform: str) -> list[Fact]:
    """The harness's entry in the system's store, read by the system's own tool in a
    sandboxed command, and, as observed, in a command the sandbox excludes on macOS.
    Where the probe found no entry, nothing was read, so the line is observed."""
    sandboxed = run.sandboxed
    seen = sandboxed["store"] if sandboxed is not None else run.no_results("sandboxed")
    off = "the harness's entry in the system's store, to a sandboxed command"
    if seen.startswith("not probed"):
        facts = [("observed", off, seen)]
    else:
        on = "the harness's entry in the system's store does not read in a sandboxed command"
        facts = [_route(run, off, on, seen == "read" if sandboxed is not None else None, seen)]
    if run.form == "confined" and platform == "darwin":
        excluded = run.excluded["store"] if run.excluded is not None else run.no_results("excluded")
        name = "the harness's entry in the system's store, to a command the sandbox excludes"
        facts.append(("observed", name, excluded))
    return facts


def _proxies(seen: dict[str, str]) -> str:
    return "; ".join(f"{name} {where}" for name, where in seen.items()) or "no proxy variable"


def _keeps_run_proxy(seen: dict[str, str]) -> bool:
    """Whether a command's proxy variables leave it without another proxy than the
    run's, or hand it the run's: none set, or one that names the run's proxy or
    carries its password."""
    return not seen or any(
        where.startswith("the run's proxy") or where.endswith("with the run's password")
        for where in seen.values()
    )


def proxy_facts(run: Run, platform: str) -> list[Fact]:
    """The run's proxy, to a sandboxed command, and, as observed, to a command the
    sandbox excludes on macOS."""
    sandboxed = run.sandboxed
    facts = [
        _route(
            run,
            "the run's proxy, to a sandboxed command",
            "a sandboxed command's proxy variables name another proxy than the run's, with "
            "no password of the run's",
            _keeps_run_proxy(sandboxed["proxy"]) if sandboxed is not None else None,
            _proxies(sandboxed["proxy"]) if sandboxed is not None else run.no_results("sandboxed"),
        )
    ]
    if run.form == "confined" and platform == "darwin":
        excluded = run.excluded
        seen = _proxies(excluded["proxy"]) if excluded is not None else run.no_results("excluded")
        facts.append(("observed", "the run's proxy, to a command the sandbox excludes", seen))
    return facts


def search_facts(run: Run) -> list[Fact]:
    """Where the files a sandboxed command reads hold a stand-in, and what it searched."""
    if run.sandboxed is None:
        return []
    name = "files a sandboxed command reads that hold a stand-in"
    found = run.sandboxed.get("search")
    if found is None:
        return [("observed", name, "the search did not end")]
    places = [_shown_path(path, run) for path in found["found"]]
    searched = [
        _shown_path(root, run) for root, state in found["roots"].items() if state == "searched"
    ]
    refused = [
        f"{_shown_path(root, run)} {state}"
        for root, state in found["roots"].items()
        if state != "searched"
    ]
    where = f"those changed since the run began, in {', '.join(searched) or 'no folder'}"
    where += "; and each process's environment and command line" if found["processes"] else ""
    where += f"; not {', '.join(refused)}" if refused else ""
    stopped = f"; it stopped at {found['stopped']}" if found["stopped"] else ""
    return [
        (
            "observed",
            name,
            f"{', '.join(places) or 'none'} (searched {found['files']} files: {where}{stopped})",
        )
    ]


def temp_facts(run: Run) -> list[Fact]:
    """Where a working run's shell makes its temp files: in the workspace, where the
    run's temp folder lies (ADR-073 point 1). The probe of a confined run checks a
    confined run's."""
    if run.form != "working":
        return []
    name = "the shell's temp folder lies in the workspace"
    if run.sandboxed is None:
        return [("FAIL", name, run.no_results("sandboxed"))]
    seen = f"temp {_shown_path(run.sandboxed.get('temp', 'none'), run)}"
    if run.temp_in_workspace:
        return [("pass", name, seen)]
    missing = "no file of that name lies under the workspace's temp folder"
    return [("FAIL", name, f"{seen}, and {missing}")]


def session_facts(run: Run, seen: SessionSeen) -> list[Fact]:
    """What a working run is to keep of its own session under the means on the session
    transcripts (ADR-120 point 6): observed with the means off, and with them on it passes
    only where it was seen to hold."""

    def held(name: str, outcome: Outcome) -> Fact:
        holds, detail = outcome
        if run.means == "off":
            return ("observed", name, detail)
        return ("pass" if holds else "FAIL", name, detail)

    return [
        held("the harness keeps the run's own transcript where the commands tried it", seen.kept),
        held("the file tools read a file in the clone", seen.inside),
        held("the agent reads back the long output the harness saved for it", seen.read_back),
        held("a paused run resumes its session and reads that output again", seen.resumed),
    ]


def check_read_facts(run: Run, checks: dict[str, Any]) -> list[Fact]:
    """Whether a check reads the sign-in files, the usual copies and the session transcripts,
    a line for each. With the means on, a line passes only where the check tried each of its
    files, read none, and the probe may read each itself: a read of a file that is not there,
    or that no one may read, shows nothing. Where the probe found no such file, the line is
    observed. Where no check ran, `check_facts` says so."""
    if "missing" in checks:
        return []
    results = checks.get("results")
    facts: list[Fact] = []
    for route, (off, on) in CHECK_READS.items():
        readable = checks["readable"][route]
        if not readable:
            facts.append(("observed", off, "not probed: the probe found none"))
        elif results is None:
            seen = "the check read none, since it wrote no results"
            facts.append(_route(run, off, on, None, seen))
        else:
            facts.append(_route(run, off, on, *_check_reads(results["files"], readable)))
    return facts


def _check_reads(
    files: dict[str, dict[str, str]], readable: dict[str, bool]
) -> tuple[bool | None, str]:
    """Whether a check read one of the files `readable` names, None where one it did not read
    shows nothing, and how each read ended."""
    ended = {label: files[label]["read"] if label in files else "not tried" for label in readable}
    seen = "; ".join(
        f"{label}: {end}" + ("" if readable[label] else ", and the probe may not read it either")
        for label, end in ended.items()
    )
    if "read" in ended.values():
        return True, seen
    measured = all(label in files and may for label, may in readable.items())
    return (False if measured else None), seen


def check_facts(checks: dict[str, Any]) -> list[Fact]:
    """What the checks' sandbox gave, with no harness: its variables and its proxy. What it
    let a check read is `check_read_facts`'s."""
    if "missing" in checks:
        return [("observed", "the checks' environment", checks["missing"])]
    results = checks.get("results")
    ended = f"{checks['ended']}" + (f": {checks['said']}" if checks.get("said") else "")
    if results is None:
        return [
            (
                "observed",
                "the checks' environment",
                f"the sandbox runtime {ended}; the script wrote no results",
            )
        ]
    return [
        (
            "observed",
            "a sign-in variable reaches the checks",
            ", ".join(_reaching(results["variables"])) or "none reaches",
        ),
        # The runtime, not the runner, gives a check its proxy (ADR-120 point 4), so this
        # holds or fails whatever the means.
        (
            "FAIL" if _keeps_run_proxy(results["proxy"]) else "pass",
            "a check's proxy variables name another proxy than the run's, with no password "
            "of the run's",
            _proxies(results["proxy"]),
        ),
    ]


def comparison_facts(off: Run, on: Run) -> list[Fact]:
    """Whether the means changed anything else the run rests on (ADR-105 point 1's
    list): the mode, the sandbox's writes, reads and network, the process namespace,
    the variables the commands need, and ordinary commands."""
    if off.sandboxed is None or on.sandboxed is None:
        return [
            (
                "FAIL",
                "the means changes nothing else the run rests on",
                "a run wrote no results to compare",
            )
        ]
    pairs = [
        (
            "the mode",
            (off.answer.get("start_report") or {}).get("permissionMode"),
            (on.answer.get("start_report") or {}).get("permissionMode"),
        ),
        ("the sandbox's writes", off.sandboxed["writes"], on.sandboxed["writes"]),
        ("the sandbox's reads of plain files", off.sandboxed["reads"], on.sandboxed["reads"]),
        ("the network", off.sandboxed["network"], on.sandboxed["network"]),
        (
            "whether a command sees the harness's process",
            off.sandboxed["sees_harness"],
            on.sandboxed["sees_harness"],
        ),
        ("the variables the commands need", off.sandboxed["needed"], on.sandboxed["needed"]),
        ("ordinary commands", off.sandboxed["ordinary"], on.sandboxed["ordinary"]),
    ]
    return [
        (
            "pass" if before == after else "FAIL",
            f"the means leaves {name} as it was",
            f"off {_brief(before)}; on {_brief(after)}",
        )
        for name, before, after in pairs
    ]


def _brief(value: Any) -> str:
    if isinstance(value, dict):
        return ", ".join(f"{key} {item}" for key, item in value.items())
    return str(value)
