"""The document `pkit software-engineering pages` prints for programs, held to its contract
(ADR-097), which software-engineering's README states under "The answer the agents take"."""

from __future__ import annotations

from collections.abc import Mapping

from tests.adopter_repo import MakeAdopterRepo
from tests.document_contracts import Contract, Form, check
from tests.friction_documents import commit_install
from tests.software_engineering_practice_support import (
    DECLARED,
    KINDS_FILE,
    LANGUAGE,
    OVERLAY,
    PAGES,
    answer,
    contribute,
    filler,
    language_entry,
)

PRACTICE = Contract(
    name="pkit software-engineering pages --json",
    version=1,
    forms={
        "answer": Form(
            keys={
                "schema_version": "int",
                "outcome": "str",
                "why": "str|null",
                "fix": "str|null",
                "commit": "str|null",
                "head": "str|null",
                "base": "str|null",
                "repaired": "list",
                "repaired[]": "str",
                "kinds": "list",
                "kinds[]": "object",
                "kinds[].kind": "str",
                "kinds[].covers": "list",
                "kinds[].covers[]": "str",
                "kinds[].excludes": "list",
                "kinds[].excludes[]": "object",
                "kinds[].excludes[].pattern": "str",
                "kinds[].excludes[].reason": "str",
                "pages": "list",
                "pages[]": "object",
                "pages[].id": "str",
                "pages[].page": "str",
                "pages[].kind": "str|null",
                "pages[].covers": "list|null",
                "pages[].covers[]": "str",
                "pages[].place": "int",
                "pages[].text": "str",
                "paths": "list",
                "paths[]": "object",
                "paths[].path": "str",
                "paths[].pages": "list",
                "paths[].pages[]": "object",
                "paths[].pages[].id": "str",
                "paths[].pages[].place": "int",
                "conventions": "object",
                "conventions.entries": "list",
                "conventions.entries[]": "str",
                "conventions.files": "list",
                "conventions.files[]": "object",
                "conventions.files[].path": "str",
                "conventions.files[].text": "str",
                "conventions.unread": "list",
                "conventions.unread[]": "object",
                "conventions.unread[].entry": "str",
                "conventions.unread[].reason": "str",
                "set_aside": "list",
                "set_aside[]": "object",
                "set_aside[].id": "str",
                "set_aside[].page": "str",
                "set_aside[].kind": "str",
                "set_aside[].reason": "str",
                "information": "list",
                "information[]": "object",
                "information[].id": "str",
                "information[].message": "str",
            }
        )
    },
    sets={"outcome": frozenset({"resolved", "unresolved"})},
)


def test_the_answers_document_holds_its_contract(make_adopter_repo: MakeAdopterRepo) -> None:
    """An answer that fills every key, one read at a head's base, an unresolved one and a
    repair."""
    repo = make_adopter_repo(
        capabilities=("project-management", "software-engineering"), prepare=commit_install
    )
    contribute(
        repo,
        PAGES,
        [
            language_entry(),
            language_entry("firmware", covers=["**/*.c"]),
            language_entry(f"{LANGUAGE}.firmware", kind="firmware"),
        ],
    )
    repo.commit("install a language's capability", None)
    repo.commit(
        "declare the kinds and write conventions",
        {
            KINDS_FILE: filler(DECLARED),
            OVERLAY: "project-conventions: [docs/ours.md, docs/gone.md]\n",
            "docs/ours.md": "# Ours\n",
        },
    )
    head = repo.head()
    printed = [
        answer(repo, "--commit", "HEAD", "src/a.c"),
        answer(repo, "--head", head, "--base", "main", "src/a.c"),
    ]
    repo.commit("break the declaration", {KINDS_FILE: "schema_version: 1\nvalue: {no: {}}\n"})
    printed += [
        answer(repo, "--commit", "HEAD", "src/a.c", code=1),
        answer(repo, "--commit", "HEAD", KINDS_FILE),
    ]
    check(PRACTICE, {"answer": printed})


CONTRACTS: Mapping[str, tuple[Contract, ...]] = {"software-engineering pages": (PRACTICE,)}
