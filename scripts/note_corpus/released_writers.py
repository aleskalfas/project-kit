"""Run the writers of machine-read notes of one checkout of project-management, and
print what each writes, as JSON.

`scripts/note_corpus/gather.py` runs it once for each release tag, in a process
of its own, over that tag's code:

    python scripts/note_corpus/released_writers.py <the tag's scripts folder>

It writes into that folder's parent, so the folder is a copy made for it.

Each recipe below calls one writer with the same made-up values at every tag, so
a note differs between two tags only where the writer does. A recipe passes a
writer's parameters by name and fails on one it has no value for. A writer a tag
does not hold writes nothing there. What a writer would post is caught where it
reaches `gh`, and nothing is posted.
"""

from __future__ import annotations

import contextlib
import importlib
import importlib.util
import inspect
import json
import re
import sys
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

HEAD = "1a2b3c4d5e6f708192a3b4c5d6e7f8091a2b3c4d"
BASE = "0f1e2d3c4b5a69788796a5b4c3d2e1f00f1e2d3c"
MOMENT = datetime(2026, 11, 2, 9, 30, tzinfo=UTC)
ACT = "0123456789abcdef"
REASON = "the gate's reviewer is away -- agreed in the planning call"
VERDICT = "Reviewer agent (local, code-reviewer): APPROVED\n\nNo findings."

Recipe = Callable[["Tag"], Iterator[str]]
RECIPES: list[tuple[str, str, Recipe]] = []


class Tag:
    """The code of one tag: its modules, and the bodies its writers would post."""

    def __init__(self, scripts: Path) -> None:
        self.scripts = scripts
        self.root = scripts.parent
        self.posted: list[str] = []

    def module(self, file: str) -> Any:
        """The module ``file`` is: a library module by its name, a command, whose
        name holds hyphens, from its path."""
        if file.startswith("_lib/"):
            return importlib.import_module(file.removesuffix(".py").replace("/", "."))
        name = "released_" + file.removesuffix(".py").replace("-", "_")
        if name not in sys.modules:
            spec = importlib.util.spec_from_file_location(  # noqa: TID251  a command's hyphenated name cannot be imported
                name, self.scripts / file
            )
            assert spec is not None and spec.loader is not None
            sys.modules[name] = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(sys.modules[name])
        return sys.modules[name]

    def values(self) -> dict[str, Any]:
        """The value each parameter takes, by its name, where a recipe gives none."""
        return {
            "capability_root": self.root,
            "root": self.root,
            "config": {},
            "head": HEAD,
            "invoker": SimpleNamespace(github_login="octocat", email="octocat@example.com"),
            "issue_number": 12,
            "pr_number": 34,
            "number": 34,
            "reason": REASON,
            "why": REASON,
            "key": "",
            "today": "2026-11-02",
            "day": "2026-11-02",
            "versions": self.versions(),
        }

    def versions(self) -> Any:
        if not (self.scripts / "_lib/provenance.py").is_file():
            return None
        provenance = self.module("_lib/provenance.py")
        return provenance.Versions(tree="2.0.0", capability="0.55.0", cli="2.0.0")

    def call(self, function: Callable[..., Any], *args: Any, **given: Any) -> Any:
        """``function`` called with ``args``, then each other parameter it needs by its
        name, from ``given`` or else :meth:`values`."""
        values = {**self.values(), **given}
        parameters = list(inspect.signature(function).parameters.values())[len(args) :]
        named: dict[str, Any] = {}
        for parameter in parameters:
            if parameter.kind in (parameter.VAR_KEYWORD, parameter.VAR_POSITIONAL):
                continue
            known = parameter.name in given or (
                parameter.default is parameter.empty or parameter.name in ("head", "versions")
            )
            if known:
                named[parameter.name] = values[parameter.name]
        extra = {k: v for k, v in given.items() if k not in named}
        takes_any = any(p.kind is p.VAR_KEYWORD for p in parameters)
        return function(*args, **named, **(extra if takes_any else {}))

    def caught(self, file: str, function: str, *args: Any, **given: Any) -> Iterator[str]:
        """Each body ``function`` of ``file`` would post."""
        module = self.module(file)
        self.posted.clear()

        def gh(argv: list[str], *_args: Any, **_kwargs: Any) -> Any:
            if "--body" in argv:
                self.posted.append(argv[argv.index("--body") + 1])
            return SimpleNamespace(returncode=0, stdout='{"comments": []}', stderr="")

        def post(_subject: str, _number: int, _key: str, body: str, *_a: Any, **_k: Any) -> bool:
            self.posted.append(body)
            return True

        holders = [module]
        if (self.scripts / "_lib/comment.py").is_file():
            holders.append(self.module("_lib/comment.py"))
        for holder in holders:
            for name, stand_in in (("gh_run", gh), ("_gh_call", gh), ("post_audit_once", post)):
                if hasattr(holder, name):
                    setattr(holder, name, stand_in)
        self.call(getattr(module, function), *args, **given)
        assert self.posted, f"{file} {function} posted nothing"
        yield from self.posted


def recipe(file: str, writer: str) -> Callable[[Recipe], Recipe]:
    """Names the writer a recipe runs, which a tag that lacks it skips."""

    def named(run: Recipe) -> Recipe:
        RECIPES.append((file, writer, run))
        return run

    return named


def held(scripts: Path, file: str, writer: str) -> bool:
    """Whether the checkout's ``file`` defines ``writer``, a function or a constant."""
    path = scripts / file
    defined = re.compile(rf"^(?:def {writer}\(|{writer}\b.* = )", re.MULTILINE)
    return path.is_file() and defined.search(path.read_text(encoding="utf-8")) is not None


# ---- bodies ----------------------------------------------------------------------


@recipe("_lib/provenance.py", "stamp")
def provenance_footer(tag: Tag) -> Iterator[str]:
    yield tag.call(tag.module("_lib/provenance.py").stamp, "## What\n\nFlight prices are cached.")


@recipe("_lib/instance_ownership.py", "render_mirror_region")
def owner_mirror(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/instance_ownership.py")
    for owners in (frozenset({1}), frozenset[int]()):
        resolution = module.OwnershipResolution("octocat", owners, "comment")
        region = module.render_mirror_region(resolution)
        yield module.render_mirror_body("## What\n\nFlight prices are cached.\n", region)


@recipe("_lib/instance_ownership.py", "summary_block")
def owner_summary(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/instance_ownership.py")
    for seat in ("worker-1", None):
        yield f"## What\n\nFlight prices are cached.\n\n{module.summary_block(seat)}\n"


@recipe("_lib/instance_ownership.py", "seat_label_description")
def seat_label(tag: Tag) -> Iterator[str]:
    yield tag.module("_lib/instance_ownership.py").seat_label_description("worker-1")


@recipe("_lib/friction_answers.py", "render")
def friction_answers(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/friction_answers.py")
    document = {
        "base": {"commit": BASE},
        "answers": [
            {
                "kind": "revalidation",
                "answer": "unchanged",
                "location": "README.md",
                "justification": "the prices it names still hold",
                "outcome": "unchanged",
            }
        ],
    }
    settings = [module.Setting("friction.mode", "advisory", "enforcing")]
    yield f"## What\n\nFlight prices are cached.\n\n{module.render(document, HEAD, settings)}"


# ---- ownership and state ---------------------------------------------------------


@recipe("_lib/instance_ownership.py", "format_event_comment")
def ownership_event(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/instance_ownership.py")
    dated = "ts" in inspect.signature(module.format_event_comment).parameters
    seat = {"seat": "worker-1", "seat_number": 2, "clone": "k3y"}
    shapes: list[dict[str, Any]] = [{}] if dated else [{}, seat]
    for event in module.EVENTS:
        for shape in shapes:
            fields: dict[str, Any] = {"event": event, "instance": 1, **shape}
            if event == "handoff":
                fields["to"] = 2
            if dated:
                fields["ts"] = MOMENT
            else:
                fields |= {"act": ACT, "versions": tag.versions()}
                takes = inspect.signature(module.ownership_event).parameters
                if event == "handoff" and "reason" in takes:
                    fields["reason"] = REASON
            yield module.format_event_comment(**fields)


@recipe("_lib/audit_log.py", "build")
def state_event(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/audit_log.py")
    values = {
        "key": "planner",
        "clone": "k3y",
        "place": "laptop:/work/trip planner",
        "reason": REASON,
        "name": "trip-planner",
        "machine": "laptop",
        "address": "trip-planner@laptop",
        "process": "harness",
        "value": "2",
        "setter": "person",
        "whose": "person",
        "id": ACT,
    }
    for event in module.STATE_EVENTS:
        fields = module.EVENT_TYPES[event].fields
        built = module.event(event, **{f: values[f] for f in fields if f in values})
        yield module.build(built, versions=tag.versions())


@recipe("_lib/state_issues.py", "marker_comment")
def state_marker(tag: Tag) -> Iterator[str]:
    yield tag.call(tag.module("_lib/state_issues.py").marker_comment, "seat", "planner")


@recipe("_lib/state_issues.py", "description")
def state_description(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/state_issues.py")
    for holder, take in ((None, None), (module.Holder("octocat", "k3y", "laptop:/work"), 77)):
        yield tag.call(module.description, "seat", "planner", module.Fold(holder=holder, take=take))


# ---- comments with a marker of their own -------------------------------------------


@recipe("_lib/provenance.py", "render_filing_comment")
def filing(tag: Tag) -> Iterator[str]:
    yield tag.call(tag.module("_lib/provenance.py").render_filing_comment, today="2026-11-02")


@recipe("_lib/containment.py", "render_children_comment_body")
def children_view(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/containment.py")
    child = module.ResolvedChild(13, module.ChildSubstrate.TEXTUAL)
    for children in ((child,), ()):
        yield module.render_children_comment_body(
            parent_number=12, resolution=module.ChildResolution(children, True)
        )


@recipe("_lib/comment.py", "stamp_freeform")
def freeform(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/comment.py")
    said = "The prices came back within a second on ten runs."
    if not hasattr(module, "sign"):
        yield module.stamp_freeform(said)
        return
    for poster in (
        module.Poster(),
        module.Poster(instance=2),
        module.Poster(1, "worker-1", 2, "k3y"),
    ):
        yield module.stamp_freeform(module.sign(said, poster))


@recipe("_lib/agent_verdicts.py", "stamp_verdict")
def verdict(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/agent_verdicts.py")
    yield module.stamp_verdict(VERDICT)
    if "sha" in inspect.signature(module.stamp_verdict).parameters:
        yield module.stamp_verdict(VERDICT, HEAD)
        yield module.stamp_verdict(VERDICT, HEAD, BASE)


@recipe("_lib/joined_verdict.py", "join")
def incomplete_verdict(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/joined_verdict.py")
    finding = "- [block] `prices.py` a stale price is shown as fresh."
    joined = module.join([module.Given("CHANGES_REQUESTED", finding), module.Given(None)])
    said = f"Reviewer agent (local, code-reviewer): {joined.token}\n\n{joined.text}"
    yield tag.module("_lib/agent_verdicts.py").stamp_verdict(said, HEAD, BASE)


@recipe("_lib/hooks.py", "_hook_post_comment")
def hook_comment(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/hooks.py")
    template = tag.root / "released-hook.md"
    template.write_text("Welcome to #{{ issue.number }}.\n", encoding="utf-8")
    entry = {"template_path": template.name, "stamp_id": "welcome-note"}
    reads = SimpleNamespace(occurrence=lambda: "", comments=lambda *_a: [], posted=lambda *_a: None)
    yield from tag.caught(
        "_lib/hooks.py",
        module._hook_post_comment.__name__,
        event="after_create_issue",
        index=0,
        entry=entry,
        context={"issue": {"number": 12, "title": "Cache flight prices"}, "repo": "o/r"},
        dry_run=False,
        reads=reads,
    )


# ---- audits ----------------------------------------------------------------------


@recipe("promote-issue.py", "AUDIT_STAMP")
def promotion(tag: Tag) -> Iterator[str]:
    """Its command composed the words around the stamp inline."""
    yield f"{tag.module('promote-issue.py').AUDIT_STAMP}\n\nPromoted Todo → Backlog: {REASON}"


@recipe("handoff-issue.py", "AUDIT_STAMP_PREFIX")
def first_handoff(tag: Tag) -> Iterator[str]:
    """Its command composed the stamp from the prefix, and the words, inline."""
    prefix = tag.module("handoff-issue.py").AUDIT_STAMP_PREFIX
    yield f"{prefix}octocat->hubot -->\n\nHandoff: @octocat → @hubot (2026-11-02)"


@recipe("handoff-issue.py", "_handoff_audit_body")
def handoff(tag: Tag) -> Iterator[str]:
    module = tag.module("handoff-issue.py")
    named = {"from_assignee": "octocat", "to_assignee": "hubot"}
    key = tag.call(module._handoff_audit_key, assignment_events=1, **named)
    yield tag.call(module._handoff_audit_body, key=key, **named)


@recipe("done-work.py", "_post_bypass_audit_idempotent")
def gate_bypass(tag: Tag) -> Iterator[str]:
    yield from tag.caught("done-work.py", "_post_bypass_audit_idempotent")


@recipe("done-work.py", "_post_ci_bypass_audit")
def ci_bypass(tag: Tag) -> Iterator[str]:
    yield from tag.caught("done-work.py", "_post_ci_bypass_audit", failing_checks=("tests",))


@recipe("merge-pr.py", "_post_ci_bypass_audit")
def merge_ci_bypass(tag: Tag) -> Iterator[str]:
    yield from tag.caught("merge-pr.py", "_post_ci_bypass_audit", failing_checks=("tests",))


@recipe("done-work.py", "_reviewer_override_audit_body")
def reviewer_override(tag: Tag) -> Iterator[str]:
    module = tag.module("done-work.py")
    fields: dict[str, Any] = {"head": HEAD} if "head" in _fields(module._OverrideAudit) else {}
    audit = module._OverrideAudit("code-reviewer", None, "no verdict", None, **fields)
    yield tag.call(module._reviewer_override_audit_body, audit=audit, capability_root=tag.root)


@recipe("move-issue.py", "_render_provenance_comment")
def governed_move(tag: Tag) -> Iterator[str]:
    module = tag.module("move-issue.py")
    module._pkit_version = lambda: "2.0.0"
    states = ("backlog", "in-progress")
    invoker = (tag.values()["invoker"],)
    takes_invoker = "invoker" in inspect.signature(module._render_provenance_comment).parameters
    yield module._render_provenance_comment(*(invoker if takes_invoker else ()), *states)


@recipe("move-issue.py", "_render_audit_comment")
def move_bypass(tag: Tag) -> Iterator[str]:
    module = tag.module("move-issue.py")
    body = tag.call(module._render_audit_comment)
    if hasattr(module, "_transition_audit_key"):
        body += "\n\n" + module._transition_audit_key("backlog", "in-progress", REASON, "1")
    yield body


@recipe("edit-issue.py", "_milestone_audit_body")
def milestone(tag: Tag) -> Iterator[str]:
    module = tag.module("edit-issue.py")
    edit = module.MilestoneEdit(None, tag.module("_lib/milestone.py").Milestone(3, "Spring"))
    yield tag.call(
        module._milestone_audit_body, edit=edit, key=module._milestone_audit_key(edit, REASON)
    )


@recipe("_lib/pools.py", "consent_comment")
def pool_consent(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/pools.py")
    yield module.consent_comment("promote-issue", module.Move(True, None, "spring"), 3)


@recipe("close-issue.py", "_pr_merge_close_comment")
def merge_close(tag: Tag) -> Iterator[str]:
    yield tag.module("close-issue.py")._pr_merge_close_comment(34, "which closes it")[1]


@recipe("close-issue.py", "_completed_close_comment")
def completed_close(tag: Tag) -> Iterator[str]:
    yield tag.module("close-issue.py")._completed_close_comment("docs/prices.md")[1]


@recipe("_lib/instance_claims.py", "guard")
def ownership_guard(tag: Tag) -> Iterator[str]:
    """The guard is run on an issue it cannot read, the shortest way to its bypass."""
    module = tag.module("_lib/instance_claims.py")
    clone = module.Clone(1, "comment", "octocat", tag.root)
    unread = SimpleNamespace(returncode=1, stdout="", stderr="no answer")
    yield from tag.caught(
        "_lib/instance_claims.py",
        "guard",
        clone=clone,
        verb="edit-issue",
        flag="--bypass-ownership",
        bypass=REASON,
        run=lambda *_a, **_k: unread,
    )


@recipe("_lib/instance_claims.py", "merge_comment")
def landed_elsewhere(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/instance_claims.py")
    clone = module.Clone(1, "comment", "octocat", tag.root)
    yield tag.call(module.merge_comment, owner="instance 2", clone=clone)[1]


@recipe("_lib/head_programs.py", "_word_left")
def head_named(tag: Tag) -> Iterator[str]:
    tag.module("_lib/audit_log.py").new_act_id = lambda: ACT
    yield from tag.caught("_lib/head_programs.py", "_word_left", command="land-work")


@recipe("_lib/wait_gates.py", "_post_start_bypass")
def start_bypass(tag: Tag) -> Iterator[str]:
    yield from tag.caught("_lib/wait_gates.py", "_post_start_bypass")


@recipe("_lib/instance_handoff.py", "label_audit_body")
def label_handoff(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/instance_handoff.py")
    key = tag.module("_lib/audit.py").audit_key(module.LABEL_AUDIT_WRITER, "12", "1", "2", REASON)
    yield tag.call(module.label_audit_body, source=1, to=module.Target(2), key=key)


@recipe("_lib/bypass_audit.py", "comment")
def checks_bypass(tag: Tag) -> Iterator[str]:
    """One comment for each command that names itself as the writer."""
    named = {
        "create-issue.py": "BYPASS_AUDIT_WRITER",
        "edit-issue.py": "CHECKS_BYPASS_WRITER",
        "_lib/integration_base.py": "AUDIT_WRITER",
    }
    writers = [getattr(tag.module(f), n) for f, n in named.items() if held(tag.scripts, f, n)]
    if held(tag.scripts, "edit-issue.py", "MARKER_BYPASS_WRITER"):
        writers.append(tag.module("edit-issue.py").MARKER_BYPASS_WRITER)
    for writer in writers:
        yield tag.call(
            tag.module("_lib/bypass_audit.py").comment,
            writer=writer,
            act="The check was passed.",
            findings=[("bypassable-with-audit", "body.h1", "a heading")],
        )[1]


@recipe("_lib/git_bypass.py", "render_bypass")
def git_bypass(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/git_bypass.py")
    rule = module.GitRule("no-force-push", "Force-push no shared branch.", "")
    yield tag.call(module.render_bypass, rule=rule)[1]


@recipe("review-work.py", "_force_audit_body")
def review_forced(tag: Tag) -> Iterator[str]:
    module = tag.module("review-work.py")
    key = tag.module("_lib/audit.py").audit_key(module.FORCE_AUDIT_WRITER, HEAD, "a refusal")
    yield tag.call(module._force_audit_body, quoted=["a refusal"], key=key)


@recipe("_lib/judged_blocks.py", "render")
def judged_block(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/judged_blocks.py")
    line = "a function does one job"
    finding = f"[block] (judged: {line}) `orders.py` prints -- and exports."
    block = module.JudgedBlock("code-reviewer", HEAD, line, finding)
    yield module.render(module.CONTEST, block, REASON)[1]
    for ruling in (module.FOR_BUILDER, module.UPHELD):
        yield module.render(module.RULING, block, REASON, ruling)[1]


@recipe("_lib/clashes.py", "_go_ahead")
def clash_ahead(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/clashes.py")
    asked = module.Asked({}, module.MERGE, "land-work 34", REASON)
    ahead = module.Change(30, BASE, MOMENT)
    yield from tag.caught("_lib/clashes.py", "_go_ahead", asked=asked, ahead=ahead)


@recipe("_lib/clashes.py", "_go_on")
def clash_go_on(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/clashes.py")
    asked = module.Asked({}, module.MERGE, "land-work 34", REASON)
    yield from tag.caught("_lib/clashes.py", "_go_on", asked=asked)


@recipe("_lib/idle_gate.py", "bypass_body")
def idle_bypass(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/idle_gate.py")
    idle = tuple(module.Idle(n, "", False, MOMENT) for n in (34, 31))
    gate = module.Gate(MOMENT, idle)
    yield tag.call(module.bypass_body, gate=gate, until=MOMENT, number=12)[0]


@recipe("_lib/idle_changes.py", "_MARKER")
def idle_return(tag: Tag) -> Iterator[str]:
    module = tag.module("_lib/idle_changes.py")
    yield module.Notice(34, HEAD, module.Signs(MOMENT), 36, ("prices.py",)).body


def _fields(of: Any) -> set[str]:
    return set(getattr(of, "__dataclass_fields__", {}))


def main() -> int:
    scripts = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(scripts))  # noqa: TID251  the tag's own `_lib` is the code to run
    tag = Tag(scripts)
    with contextlib.redirect_stdout(sys.stderr):  # what a writer says as it posts
        written = [
            {"writer": f"{file}::{writer}", "body": body}
            for file, writer, run in RECIPES
            if held(scripts, file, writer)
            for body in run(tag)
        ]
    json.dump(written, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
