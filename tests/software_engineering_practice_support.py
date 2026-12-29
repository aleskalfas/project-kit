"""What the tests of `pkit software-engineering pages` share: an adopter whose install is
committed, a language's capability that brings pages of its own, the project's file that
declares its kinds, and the query run in this process (ADR-116)."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest
from ruamel.yaml import YAML

from project_kit.manifest import (
    ComponentRegistryEntry,
    read_backbone_manifest,
    write_backbone_manifest,
)
from tests.adopter_repo import AdopterRepo
from tests.in_process import load, route_pkit, run_main

SE_REL = Path(".pkit") / "capabilities" / "software-engineering"
PAGES = "pkit::good-practice:pages"
KINDS = "pkit::good-practice:kinds"
PAGES_FILE = "docs/pkit/fillers/pkit/good-practice/pages.yaml"
KINDS_FILE = "docs/pkit/fillers/pkit/good-practice/kinds.yaml"
OVERLAY = ".pkit/agents/project/overlay.yaml"

KIND = "command-line-tool"
GENERAL = "software-engineering"
KIND_PAGE = f"{GENERAL}.{KIND}"
LANGUAGE = "language-test"
LANGUAGE_KIND_PAGE = f"{LANGUAGE}.{KIND}"

#: The declaration most tests commit: a tool under `src/`, but for its vendored code.
DECLARED: Mapping[str, Any] = {
    KIND: {
        "covers": ["src/**"],
        "excludes": [{"pattern": "src/vendor/**", "reason": "It is vendored as released."}],
    }
}


def filler(value: Any, **more: Any) -> str:
    """A project's file for a data point, as YAML, which holds JSON."""
    return json.dumps({"schema_version": 1, "value": value, **more})


def page_of(name: str) -> str:
    return f".pkit/capabilities/{LANGUAGE}/{name}.md"


def language_entry(page_id: str = LANGUAGE, **fields: Any) -> dict[str, Any]:
    """An entry of the language's capability, whose page's file is named for its id."""
    return {"id": page_id, "page": page_of(page_id), **fields}


def register(
    repo: AdopterRepo, name: str, connections: Mapping[str, Any], files: Mapping[str, str]
) -> None:
    """A capability `name`, registered in the repository as it stands."""
    folder = repo.pkit / "capabilities" / name
    folder.mkdir(parents=True, exist_ok=True)
    package = {
        "schema_version": 2,
        "component": {"kind": "capability", "name": name, "version": "0.1.0"},
        "description": "A capability for the test.",
        "requires_backbone": ">=0.0.0",
        "connections": connections,
    }
    with (folder / "package.yaml").open("w", encoding="utf-8") as handle:
        YAML().dump(package, handle)
    repo.write(files)
    manifest = read_backbone_manifest(repo.root)
    assert manifest is not None
    manifest.components.append(
        ComponentRegistryEntry(
            kind="capability",
            name=name,
            manifest=f".pkit/capabilities/{name}/project/manifest.yaml",
            origin="incubated-in-repo",
        )
    )
    write_backbone_manifest(repo.root, manifest)


def contribute(repo: AdopterRepo, point: str, value: Any, *, name: str = LANGUAGE) -> None:
    """The capability `name`, contributing `value` to `point`, with a file for each page the
    value lists."""
    entries: Sequence[Any] = value if isinstance(value, list) else []
    register(
        repo,
        name,
        {"extensions": {"contributes": [{"point": point, "schema_version": 1, "value": value}]}},
        {entry["page"]: f"# The page {entry['id']}\n" for entry in entries},
    )


def ask(repo: AdopterRepo, *args: str) -> subprocess.CompletedProcess[str]:
    """`pkit software-engineering pages` with `args`, its `pkit` calls answered in this
    process."""
    script, backbone = load(repo.root / SE_REL / "scripts", "pages.py", "backbone")
    with pytest.MonkeyPatch.context() as patched:
        route_pkit(patched, backbone)
        return run_main(script, *args, cwd=repo.root)


def answer(repo: AdopterRepo, *args: str, code: int = 0) -> dict[str, Any]:
    """The query's document for `args`, its exit code held to `code`."""
    result = ask(repo, *args, "--json")
    assert result.returncode == code, result.stdout + result.stderr
    return json.loads(result.stdout)


def ids(document: Mapping[str, Any]) -> list[str]:
    """The pages the answer lists, in the order to read them."""
    return [page["id"] for page in document["pages"]]


def binding(document: Mapping[str, Any]) -> dict[str, list[tuple[str, int]]]:
    """For each path asked about, the pages that bind on it, with their places."""
    return {
        asked["path"]: [(page["id"], page["place"]) for page in asked["pages"]]
        for asked in document["paths"]
    }
