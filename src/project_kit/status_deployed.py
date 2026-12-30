"""What `.claude/` holds of pkit's, as `pkit status` reads it: the settings, the skills,
the agents and the capabilities' rules index, each skill and agent by who it belongs to.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

import click

from project_kit.status_backbone import Registry
from project_kit.status_part import Part, read_part, unread_text, why

if TYPE_CHECKING:
    from project_kit.agents_overlay import AgentFindings, StaleCopy

_SETTINGS = ".claude/settings.json"


@dataclass(frozen=True)
class Settings:
    """Whether the project has its merged settings, and the backup its merge left."""

    present: bool
    backup: bool


@dataclass(frozen=True)
class RulesIndex:
    """The capabilities' rules index: whether it is there, and the capabilities whose
    loaded files it includes."""

    present: bool
    capabilities: tuple[str, ...] = ()


@dataclass
class Deployed:
    """What `.claude/` holds of one kind, skills or agents, by who it belongs to.

    `by_owner` holds what pkit deployed, by where it was deployed from: `core`,
    `project` (the project namespace) or a capability's name — `core` and
    `project` are reserved capability names, so the three never meet. `names`
    holds the name of each of those, in the order they were found. `own` is
    what the project added itself, which pkit does not deploy. `stale` is a
    deployed copy nothing ships any longer, which the next deploy removes.
    `untold` is a deployed agent whose name the picker cannot tell, which the
    deploy leaves as it is until the record is mended (ADR-087 point 4).
    `out_of_date` is a deployed agent whose copy states what the overlay no
    longer gives, which the next deploy writes again (COR-075 point 7).
    `ships` is whether anything ships one to deploy.
    """

    by_owner: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    names: list[str] = field(default_factory=list[str])
    own: list[str] = field(default_factory=list[str])
    stale: list[str] = field(default_factory=list[str])
    untold: list[str] = field(default_factory=list[str])
    out_of_date: list[str] = field(default_factory=list[str])
    ships: bool = True

    def add(self, owner: str, name: str, shown: str | None = None) -> None:
        """`name` deployed from `owner`, listed as `shown`, or as its name."""
        self.by_owner.setdefault(owner, []).append(name if shown is None else shown)
        self.names.append(name)

    @property
    def lacking(self) -> bool:
        """Whether nothing is deployed though something ships one."""
        return self.ships and not self.by_owner


def read_settings(target_root: Path) -> Part[Settings]:
    path = target_root / ".claude" / "settings.json"

    def read() -> Settings:
        if not path.is_file():
            return Settings(present=False, backup=False)
        json.loads(path.read_text(encoding="utf-8"))
        backup = path.with_name("settings.json.pre-pkit").is_file()
        return Settings(present=True, backup=backup)

    part = read_part(read)
    if part.value is None:
        return Part(None, tuple(f"{_SETTINGS} does not read: {said}" for said in part.untold))
    return part


def read_skills(target_root: Path) -> Part[Deployed]:
    """The skills `.claude/skills/` holds, each under where its link leads."""
    return read_part(lambda: _deployed_skills(target_root))


def _deployed_skills(target_root: Path) -> Deployed:
    found = Deployed()
    skills_dir = target_root / ".claude" / "skills"
    if not skills_dir.is_dir():
        return found
    for entry in sorted(skills_dir.iterdir()):
        link = _skill_link(entry)
        owner = skill_owner(link) if link is not None else None
        if owner is None:
            found.own.append(entry.name)
        else:
            found.add(owner, entry.name, f"{entry.name} -> {link}")
    return found


def read_agents(
    target_root: Path, registry: Registry, findings: Part[AgentFindings]
) -> Part[Deployed]:
    """The agents `.claude/agents/` holds, each under the place of the definition
    that is the agent of its name, with those *findings* say are out of date.

    Agents deploy as resolved copies, not symlinks, so the deploy-time marker
    the adapter writes into the front matter (`# managed-by: project-kit`)
    tells pkit's copy from the project's own — the guard the deploy primitive
    itself uses. A marked copy belongs to the place of its name's agent, as the
    picker answers it (ADR-087), and a name with no agent is one the next deploy
    removes. A name the picker cannot tell is listed apart, since the deploy
    changes nothing for it. Where *registry* does not read, that nothing ships a
    name cannot be told either.
    """
    from project_kit import agent_definitions

    try:
        picked = agent_definitions.answer(target_root)
    except Exception as exc:  # the picker, or the records it reads, cannot be reached
        return Part(None, (f"which definition is each agent: {why(exc)}",))
    gaps: list[str] = []

    def read() -> Deployed:
        from project_kit.agents import carries_deploy_mark

        found = Deployed(ships=any(pick.agent is not None for pick in picked.picks.values()))
        agents_dir = target_root / ".claude" / "agents"
        if not agents_dir.is_dir():
            return found
        for entry in sorted(agents_dir.iterdir()):
            if not (entry.is_file() and entry.suffix == ".md"):
                continue
            name = entry.stem
            unread = unread_text(entry, f".claude/agents/{entry.name}")
            if unread is not None:
                gaps.append(unread)
                continue
            if not carries_deploy_mark(entry):
                found.own.append(name)
                continue
            pick = picked.picks.get(name)
            if pick is not None and pick.untold is not None:
                found.untold.append(name)
                told = pick.untold.removeprefix("cannot tell which is the agent: ")
                gaps.append(f"which definition is each agent: {told}")
            elif (pick is None or pick.agent is None) and registry.gap is not None:
                found.untold.append(name)
                gaps.append(f"which definition is each agent: {registry.gap}")
            elif pick is None or pick.agent is None:
                found.stale.append(name)
            else:
                found.add(agent_definitions.place_owner(pick.agent.place), name)
        return found

    part = read_part(read)
    if part.value is None:
        return part
    if findings.value is not None:
        part.value.out_of_date = [_stale_entry(stale) for stale in findings.value.stale]
    elif part.value.by_owner:
        gaps += [
            f"whether each is out of date with the overlay: {said}" for said in findings.untold
        ]
    return Part(part.value, tuple(dict.fromkeys(gaps)))


def _stale_entry(stale: StaleCopy) -> str:
    """An out-of-date copy as the report lists it: its name, and why where the copy
    records no mapping to hold against the overlay."""
    return f"{stale.agent} ({stale.why})" if stale.why else stale.agent


def read_rules_index(target_root: Path, registry: Registry) -> Part[RulesIndex]:
    """The capabilities' rules index: where it is, and the capabilities whose loaded files
    it includes (ADR-076 point 2). Whether it is in step is `pkit validate`'s; this reads
    the file as it is, by the form of entry the registered adapter declares."""
    from project_kit import loaded_rules

    shown = str(loaded_rules.INDEX_FILE)
    path = target_root / loaded_rules.INDEX_FILE
    unread = unread_text(path, shown)
    if unread is not None:
        return Part(None, (unread,))

    def read() -> RulesIndex:
        if not path.is_file():
            return RulesIndex(present=False)
        entries = [e.strip() for e in path.read_text(encoding="utf-8").splitlines()[1:]]
        if not any(entries):
            return RulesIndex(present=True)
        if registry.gap is not None:
            raise click.ClickException(registry.gap)
        deliveries = loaded_rules.delivery_forms(target_root)
        if deliveries.differing:
            raise click.ClickException(loaded_rules.differing_message(deliveries))
        if not deliveries.forms:
            raise click.ClickException("no registered adapter's package says how an entry reads")
        named = (deliveries.forms[0].file_of(entry) for entry in entries)
        return RulesIndex(
            present=True, capabilities=tuple(n.split("/")[-2] for n in named if n is not None)
        )

    part = read_part(read)
    if part.value is None:
        return Part(None, tuple(f"what {shown} includes: {said}" for said in part.untold))
    return part


def skill_owner(link: str) -> str | None:
    """Where a deployed skill's link leads: `core` or `project` for
    `.pkit/skills/<namespace>/`, the capability's name for
    `.pkit/capabilities/<name>/skills/`; None for anywhere else."""
    parts = PurePosixPath(link).parts
    for i, part in enumerate(parts[:-2]):
        if part != ".pkit":
            continue
        area, owner = parts[i + 1], parts[i + 2]
        if area == "skills" and owner in ("core", "project"):
            return owner
        if area == "capabilities" and parts[i + 3 : i + 4] == ("skills",):
            return owner
        return None
    return None


def _skill_link(entry: Path) -> str | None:
    """The link a deployed skill `entry` under `.claude/skills/` carries, or None.

    Pre-COR-015: `.claude/skills/<name>` is a directory-symlink to
    `.pkit/skills/<ns>/<name>/`. Post-COR-015: `.claude/skills/<name>/`
    is a real directory containing a `SKILL.md` symlink to the skill's file in
    `.pkit/skills/<ns>/` or in a capability's `skills/` folder, flat
    (`<name>.md`) or folder (`<name>/<name>.md`). Both shapes return the link
    as written; an entry with neither returns None. Where the link leads is
    `skill_owner`'s question.
    """
    if entry.is_symlink():
        return os.readlink(entry)
    inner = entry / "SKILL.md"
    if entry.is_dir() and inner.is_symlink():
        return os.readlink(inner)
    return None


def personal_skills_folder() -> Path | None:
    """Claude Code's personal skills folder, `~/.claude/skills/`, whose skill runs
    in place of the project's of the same name; None where no home folder is found."""
    try:
        return Path.home() / ".claude" / "skills"
    except RuntimeError:
        return None


def read_hidden_skills(target_root: Path, deployed: Iterable[str]) -> Part[tuple[Path, ...]]:
    """Each deployed skill that a personal skill of the same name hides: a folder of that
    name in the personal skills folder, which Claude Code runs instead.

    Reads names only, asking whether each deployed name is a folder there, and follows
    a link in place of that folder or of the personal folder itself. A folder that is the
    deployed skill's own, as where the project's root is the home folder, hides nothing.
    """
    personal = personal_skills_folder()
    if personal is None:
        return Part(())
    project = target_root / ".claude" / "skills"
    hidden: list[Path] = []
    unread: dict[str, list[str]] = {}
    for name in deployed:
        entry = personal / name
        try:
            entry.stat()  # tells a folder that is not there from one that cannot be read
            if entry.is_dir() and entry.resolve() != (project / name).resolve():
                hidden.append(entry)
        except (FileNotFoundError, NotADirectoryError):
            continue
        except OSError as exc:
            unread.setdefault(exc.strerror or str(exc), []).append(name)
        except RuntimeError as exc:  # a link loop, before Python 3.13
            unread.setdefault(why(exc), []).append(name)
    return Part(
        tuple(hidden),
        tuple(
            f"whether a personal skill in {personal} hides {', '.join(names)}: {said}"
            for said, names in unread.items()
        ),
    )
