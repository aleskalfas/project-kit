"""Agent stamping (per COR-013 + COR-015).

The deterministic part of `pkit new agent`: file stamping with the
unified frontmatter shape and canonical body sections. The conversational
layer (slug judgement, role-vs-procedure framing, reads/owns/needs
discipline) is the `agent-author` skill's job per COR-005's "Skill /
command pairing".

Layout per COR-015: a new agent stamps flat as `<name>.md`. If helpers
materialise later, the author migrates to folder form (`<name>/<name>.md`
+ siblings) as a separate gesture.

Namespaces: `core` and `project` stamp under `.pkit/agents/<namespace>/`; any
other namespace names a capability (COR-017, COR-026) and stamps under
`.pkit/capabilities/<capability>/agents/` — the capability must exist, the
`agents/` folder is created on first use, the same shape as
`pkit new decision <capability>`. A `core` folder, or a capability's, that
arrives in the project as a synced copy is refused before anything is written
(`refuse_synced_copy`): the next sync would overwrite the agent (core rule 1).
"""

from __future__ import annotations

import re
from pathlib import Path

import click

from project_kit import agent_definitions, lifecycle_ownership
from project_kit.capability_namespace import resolve_capability_dir

# The namespaces under `.pkit/agents/`. Any other namespace is a capability name.
AREA_NAMESPACES: tuple[str, ...] = ("core", "project")
# `Namespace` widens to `str` because a capability name is also accepted.
Namespace = str

_AGENTS_DIR = Path(".pkit") / "agents"

_NAME_RE = re.compile(r"^[a-z][a-z0-9]*(-[a-z0-9]+)*$")


# The storyboard `--with-storyboard` stamps beside the agent (COR-016). The
# agent declares it by this bare sibling filename — the portable form the
# agents README prescribes — and its body cites the same name, so the fresh
# pair is mutually declared and passes `pkit refs validate` as stamped.
STORYBOARD_FILE = "storyboard.md"
_STORYBOARDS_KEY = f"storyboards:\n  - {STORYBOARD_FILE}\n"
_STORYBOARD_LOAD = (
    f"Load your storyboard from `{STORYBOARD_FILE}` with the Read tool at session "
    "start and follow it for the scripted scenarios.\n\n"
)

# Per COR-013's frontmatter schema + agents/README's body conventions.
# Lists are empty placeholders the author fills in; description is a
# single-line placeholder the author rewrites. Tools default to a
# read-oriented set; the author narrows or widens per the agent's role.
# `{storyboards}` and `{storyboard_load}` are empty for a flat stamp.
AGENT_TEMPLATE = """\
---
name: {name}
description: One-line summary of what this agent does and when to invoke it.
tools: [Read, Glob, Grep, Bash]
{storyboards}reads:
  paths: []
  records: []
  patterns: []
owns: []
needs: []
---

# {title}

You are the **{name}** for this project. <one paragraph: role, scope, what makes you distinct from other agents>.

## When to invoke this agent

- <trigger 1>
- <trigger 2>

## Files you own

<List the paths this agent has write authority over. Use `<category-name>` placeholders — the categories of the project's agent overlay — for adopter-specific paths; declare them in frontmatter `reads.patterns` and `owns` as well. A reviewer owns none; if it can execute, add the `## What read-only covers` section every such reviewer carries, word for word, before `## Intermediate files` (the agents README's "Reviewers" paragraph).>

## Key documents to read

<List the paths, records (COR-NNN / PRJ-NNN), and hook contracts this agent consults at task time. Each must also appear in frontmatter `reads`.>

## How you work

{storyboard_load}<Procedural body: numbered steps if the agent follows a fixed sequence; principles if the role is more judgement-bearing. Cite records by ID where authority is invoked.>

## Intermediate files

Keep intermediate files — drafts, scripts, captured output, notes — in the agent workspace, `.agent-workspace/` at the repository root (a worktree's own root in a worktree), and nowhere else outside the repository; it is excluded from version control and granted to every agent, so write intermediate files there with the file tools — a shell redirect into it is judged like any other shell write (the workspace rule in the core rules).
"""  # noqa: E501 — each paragraph of the generated agent is one line


def stamp_new_agent(
    target_root: Path,
    name: str,
    namespace: Namespace,
    *,
    with_storyboard: bool = False,
    dry_run: bool = False,
) -> Path:
    """Stamp a new agent file in `namespace`'s agents folder.

    `core` / `project` stamp under `.pkit/agents/<namespace>/`; a capability
    name stamps under `.pkit/capabilities/<capability>/agents/` (see
    `agents_dir_for`).

    Default: flat layout (`<name>.md`). When `with_storyboard=True`,
    stamps folder layout per COR-015 (`<name>/<name>.md`) plus a sibling
    `storyboard.md` scaffold per COR-016 — for agents that drive
    scripted interaction scenarios. Both sides are declared as stamped: the
    agent's `storyboards:` names the sibling and its body cites it, and the
    storyboard's `consumers:` names the agent.

    Refuses if any place already ships a definition of the name — the project,
    core or a capability's folder, as the picker lists them (ADR-087) — since
    at most one definition of a name is the agent and a second would mask the
    other or be masked. Surface the collision instead of silently shadowing.
    Refuses, in a dry run too, a folder that arrives in the project as a synced
    copy (`refuse_synced_copy`).

    Returns the agent file path (not the storyboard). When stamping
    folder-form, that's `<agents folder>/<name>/<name>.md`.
    """
    _validate_name(name)
    ns_dir = agents_dir_for(target_root, namespace)
    refuse_synced_copy(
        target_root,
        namespace,
        ns_dir,
        f"Stamp the project's own agent with `pkit new agent project {name}`.",
    )

    taken = agent_definitions.answer(target_root).picks.get(name)
    if taken is not None:
        existing = taken.definitions[0].files[0]
        raise click.ClickException(
            f"agent {name!r} already exists at {existing.relative_to(target_root)}."
        )

    title = _name_to_title(name)
    content = AGENT_TEMPLATE.format(
        name=name,
        title=title,
        storyboards=_STORYBOARDS_KEY if with_storyboard else "",
        storyboard_load=_STORYBOARD_LOAD if with_storyboard else "",
    )

    if with_storyboard:
        # Folder layout per COR-015 + sibling storyboard per COR-016.
        folder_dir = ns_dir / name
        agent_target = folder_dir / f"{name}.md"
        storyboard_target = folder_dir / STORYBOARD_FILE
        if not dry_run:
            folder_dir.mkdir(parents=True, exist_ok=True)
            agent_target.write_text(content, encoding="utf-8")
            # Stamp the storyboard scaffold via the storyboards module so
            # the template stays in one place.
            from project_kit.storyboards import STORYBOARD_TEMPLATE

            storyboard_target.write_text(
                STORYBOARD_TEMPLATE.format(
                    title=title, kind="agent", name=name, namespace=namespace
                ),
                encoding="utf-8",
            )
        return agent_target

    # Default: flat layout.
    target = ns_dir / f"{name}.md"
    if not dry_run:
        ns_dir.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return target


def agents_dir_for(target_root: Path, namespace: Namespace) -> Path:
    """The folder `namespace`'s agents live in, refusing an unknown namespace.

    `core` and `project` resolve to `.pkit/agents/<namespace>/`, which must
    exist (`pkit init` creates both). Any other namespace names a capability,
    which must exist — the shared capability-namespace refusal otherwise; its
    `agents/` folder is returned whether or not it exists yet, so the first
    stamp creates it.
    """
    if namespace in AREA_NAMESPACES:
        ns_dir = target_root / _AGENTS_DIR / namespace
        if not ns_dir.is_dir():
            raise click.ClickException(
                f"{ns_dir.relative_to(target_root)} does not exist. "
                f"Run 'pkit init' from this project's root first."
            )
        return ns_dir
    return resolve_capability_dir(target_root, namespace, AREA_NAMESPACES) / "agents"


def refuse_synced_copy(target_root: Path, namespace: Namespace, folder: Path, instead: str) -> None:
    """Refuse to write into *folder*, an agents folder of *namespace*, where it is a synced copy.

    The question is the tree's own predicate, asked through
    `lifecycle_ownership.synced_copy_refusal`: `.pkit/agents/core/` in a project
    that is not the methodology's source, a kit-shipped capability's `agents/`
    there too, and an externally-sourced capability's in any project. The
    `project` namespace is the project's own, so it is never asked. *instead*
    says where the project's own artefact goes.
    """
    if namespace == "project":
        return
    if namespace == "core":
        subject = "the core namespace"
        authored = (
            "Core agents, and their storyboards, are authored in the methodology's source "
            "repository."
        )
    else:
        subject = f"capability {namespace!r}"
        authored = (
            "A capability's own agents, and their storyboards, are authored where the "
            "capability is authored."
        )
    refusal = lifecycle_ownership.synced_copy_refusal(
        target_root, folder, subject, f"{instead} {authored}"
    )
    if refusal is not None:
        raise click.ClickException(refusal)


def find_agent_file(agents_dir: Path, name: str) -> Path | None:
    """The agent's canonical file in `agents_dir`: `<name>.md` or `<name>/<name>.md` (COR-015)."""
    for candidate in (agents_dir / f"{name}.md", agents_dir / name / f"{name}.md"):
        if candidate.is_file():
            return candidate
    return None


# The deploy mark: the part of the comment line an adapter's agents deploy writes
# into the front matter of each copy (the agents README, "Deploy mechanics"). It
# tells the deploy's copy from a file of the project's of the same name.
DEPLOY_MARK = "managed-by: project-kit"


def carries_deploy_mark(path: Path) -> bool:
    """True if the file's first five lines carry the deploy mark.

    The deploy writes the mark as the second line of each copy, and looks for it
    in the first five lines before it writes over a file, as this does. A long
    body is not read.
    """
    try:
        with path.open("r", encoding="utf-8") as f:
            head = "".join(line for _, line in zip(range(5), f, strict=False))
    except (OSError, UnicodeDecodeError):
        return False
    return DEPLOY_MARK in head


# The line beside the mark that records the mapping a copy's statement states
# (ADR-110 point 4). The Claude Code resolver writes it with the same prefix, and a
# test holds the two equal.
MARK_OVERLAY = "# pkit-overlay: "

# The line after it, which records what the check of an agent category gave for each one
# the copy's grant names (ADR-124 point 5).
MARK_AGENT_CATEGORIES = "# pkit-agent-categories: "

# How many lines of a copy the mark and the lines beside it lie within: the front
# matter's opening line, the mark, and its five lines (ADR-124 point 5).
MARK_LINES = 7

#: Where the Claude Code adapter deploys each agent's copy, relative to the root: the one
#: adapter whose copies the backbone reads.
COPIES_ADAPTER = "claude-code"
DEPLOYED_AGENTS = Path(".claude") / "agents"


def deploy_mark_head(path: Path) -> list[str] | None:
    """The first lines of the copy at *path* within which its mark and the lines
    beside it lie, or None where it cannot be read or carries no mark."""
    try:
        with path.open("r", encoding="utf-8") as f:
            head = [line.rstrip("\n") for _, line in zip(range(MARK_LINES), f, strict=False)]
    except (OSError, UnicodeDecodeError):
        return None
    return head if any(DEPLOY_MARK in line for line in head) else None


def recorded_overlay_payload(head: list[str]) -> str | None:
    """The payload of the mark's overlay line among *head*, or None where the copy
    records none, as a copy deployed before the statement."""
    return _payload(head, MARK_OVERLAY)


def recorded_categories_payload(head: list[str]) -> str | None:
    """The payload of the mark's line on agent categories among *head*, or None where the
    copy records none, as a copy deployed before that line."""
    return _payload(head, MARK_AGENT_CATEGORIES)


def _payload(head: list[str], prefix: str) -> str | None:
    for line in head:
        if line.startswith(prefix):
            return line[len(prefix) :].strip()
    return None


def _validate_name(name: str) -> None:
    if not _NAME_RE.match(name):
        raise click.ClickException(
            "agent name must be kebab-case (lowercase letters, digits, "
            "single hyphens; starts with a letter, doesn't end with a hyphen)."
        )


def _name_to_title(name: str) -> str:
    """Convert kebab-case name to Title Case for the H1 seed."""
    return " ".join(word.capitalize() for word in name.split("-"))
