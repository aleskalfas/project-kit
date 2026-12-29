"""A staged project with an agent point (COR-079 point 1), shared by the tests of the
point, of the check of an agent category and of what the backbone hands a deploy or a run.

It is the record's: `product` defines the point of its sketcher, with a sketcher of its
own as the default, and other capabilities and the project's file offer others. Its guide
may name the category of sketchers in its grant, and the overlay holds the one chosen.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tests.adopter_repo import AdopterRepo
from tests.connection_capabilities import stage, write_config

SHIPPED_ADAPTER = Path(__file__).resolve().parents[1] / ".pkit" / "adapters" / "claude-code"

ROLE = "product::sketching"
SKETCHER = f"{ROLE}:sketcher"
CATEGORY = "product.sketcher"
FILLER = "docs/pkit/fillers/product/sketching/sketcher.yaml"
PROMISE = "Uses no web tool; saves only through `pkit product sketch add`."

SCHEMA: dict[str, Any] = {
    "type": "array",
    "items": {
        "type": "object",
        "required": ["id", "place", "schema_version", "promise"],
        "additionalProperties": False,
        "properties": {
            "id": {"type": "string"},
            "place": {"type": "string"},
            "schema_version": {"type": "integer"},
            "promise": {"type": "string"},
            "draws": {"enum": ["sketches", "storyboards"]},
        },
    },
}


def entry(name: str, place: str, version: int = 1, **extra: Any) -> dict[str, Any]:
    return {"id": name, "place": place, "schema_version": version, "promise": PROMISE, **extra}


def ships(folder: Path, *agents: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for agent in agents:
        (folder / f"{agent}.md").write_text(f"---\nname: {agent}\n---\nDraws.\n", encoding="utf-8")


def capability(
    repo: AdopterRepo, name: str, connections: dict[str, Any], agents: tuple[str, ...] = ()
) -> None:
    folder = stage(repo, name, connections).parent
    (folder / "schemas" / "sketcher.schema.json").write_text(json.dumps(SCHEMA), encoding="utf-8")
    ships(folder / "agents", *agents)


def agent_point(version: int = 1, **extra: Any) -> dict[str, Any]:
    return {
        "schema_version": version,
        "schema": "sketcher.schema.json",
        "description": f"Who draws the product's sketches. {PROMISE}",
        "combination": "union",
        "agent-category": CATEGORY,
        **extra,
    }


def default(*entries: dict[str, Any]) -> dict[str, Any]:
    value = list(entries) or [entry("product-sketcher", "capability:product")]
    return {"default": {"participation": "always", "value": value}}


def definer(
    repo: AdopterRepo,
    version: int = 1,
    *,
    name: str = "product",
    extensions: Any = None,
    **point: Any,
) -> None:
    """`product`, with the point of its sketcher, and the sketcher it ships."""
    given = point or default(entry("product-sketcher", "capability:product", version))
    connections: dict[str, Any] = {
        "roles": [ROLE],
        "extension-points": {"accepts": {SKETCHER: agent_point(version, **given)}},
    }
    if extensions is not None:
        connections["extensions"] = extensions
    capability(repo, name, connections, ("product-sketcher",))


def offers(*entries: Any, version: int = 1, **extra: Any) -> dict[str, Any]:
    filler = {"point": SKETCHER, "schema_version": version, "value": list(entries), **extra}
    return {"contributes": [filler]}


def offer(
    repo: AdopterRepo, name: str, *entries: Any, version: int = 1, ships: tuple[str, ...] = ()
) -> None:
    capability(repo, name, {"extensions": offers(*entries, version=version)}, ships)


def quick(repo: AdopterRepo, version: int = 1) -> None:
    sketcher = entry("quick-sketcher", "capability:quick", version)
    offer(repo, "quick", sketcher, version=version, ships=("quick-sketcher",))


def project(
    repo: AdopterRepo, *entries: Any, version: int = 1, remove: tuple[str, ...] = ()
) -> None:
    document: dict[str, Any] = {"schema_version": version, "value": list(entries)}
    if remove:
        document["remove"] = [{"id": name, "reason": "We do not trust it."} for name in remove]
    repo.write({FILLER: json.dumps(document)})


def stage_every_key(repo: AdopterRepo) -> None:
    """A point whose answer holds every key: a candidate, one suppressed and one in
    error, and an inert filler."""
    definer(repo, version=2)
    quick(repo, version=1)
    project(repo, entry("our-sketcher", "project", 2), version=2, remove=("quick-sketcher",))


# --- a grant that names the category, the choice and the adapter ----------------------------


def write_agent(repo: AdopterRepo, capability_name: str, name: str, front: str) -> None:
    """A definition the capability *capability_name* ships, with *front* after its name."""
    folder = repo.pkit / "capabilities" / capability_name / "agents"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.md").write_text(
        f"---\nname: {name}\ndescription: Works.\n{front}---\n\nWorks.\n", encoding="utf-8"
    )


def write_guide(repo: AdopterRepo, grant: str) -> None:
    """`product`'s guide, with the grant *grant*."""
    write_agent(repo, "product", "product-guide", f"tools: {grant}\n")


def write_overlay_text(repo: AdopterRepo, text: str) -> None:
    (repo.pkit / "agents" / "project" / "overlay.yaml").write_text(text, encoding="utf-8")


def write_overlay(repo: AdopterRepo, values: dict[str, Any]) -> None:
    """The project's overlay, holding *values* alone."""
    write_overlay_text(repo, json.dumps(values))


def choose(repo: AdopterRepo, agent: str) -> None:
    """The project's choice of sketcher."""
    write_overlay(repo, {CATEGORY: [agent]})


def write_providers(repo: AdopterRepo, provider: str) -> None:
    write_config(repo, f'connections:\n  providers:\n    "{ROLE}": {provider}\n')


def adapter(repo: AdopterRepo, name: str = "claude-code") -> Path:
    return repo.pkit / "adapters" / name


def shipped_declaration() -> dict[str, Any]:
    """The shipped adapter's declaration of tool access, as version 1 has it."""
    text = (SHIPPED_ADAPTER / "tool-access.json").read_text(encoding="utf-8")
    document: dict[str, Any] = json.loads(text)
    document.pop("agent_starting_tools", None)
    return {**document, "schema_version": 1}


def version_1(repo: AdopterRepo, name: str = "claude-code") -> None:
    """The adapter *name*'s declaration at version 1."""
    (adapter(repo, name) / "tool-access.json").write_text(
        json.dumps(shipped_declaration()), encoding="utf-8"
    )


def measured(
    repo: AdopterRepo,
    name: str = "claude-code",
    *,
    one: bool = True,
    several: bool = True,
    tools: tuple[str, ...] = ("Agent",),
) -> None:
    """The adapter *name*'s declaration at version 2, each of *tools* measured alike."""
    named = [
        {
            "tool": tool,
            "one_name_narrows": one,
            "several_names_narrow": several,
            "several_names_separators": [", "] if several else [],
        }
        for tool in tools
    ]
    document = {**shipped_declaration(), "schema_version": 2, "agent_starting_tools": named}
    (adapter(repo, name) / "tool-access.json").write_text(json.dumps(document), encoding="utf-8")


def support_answers(
    repo: AdopterRepo,
    name: str = "claude-code",
    *,
    agents_named: str | None = "several",
    grade: str = "supported",
    versions: Any = ("2.1.358", "2.1.358"),
) -> None:
    """The adapter *name*'s support declaration, answering that a session's agent is held
    to the agents its grant names, and a started helper is not."""
    evidence = "One run of the probe."
    narrowed: dict[str, Any] = {
        "grade": grade,
        "harness_versions": versions if isinstance(versions, str) else list(versions),
        "evidence": evidence,
    }
    if agents_named is not None:
        narrowed["agents_named"] = agents_named
    helper = {**narrowed, "grade": "not-achievable"}
    helper.pop("agents_named", None)
    document = {
        "schema_version": 1,
        "requirements": {
            "session-agent-start-narrowed": narrowed,
            "helper-start-narrowed": helper,
        },
    }
    (adapter(repo, name) / "harness-support.yaml").write_text(
        json.dumps(document), encoding="utf-8"
    )
