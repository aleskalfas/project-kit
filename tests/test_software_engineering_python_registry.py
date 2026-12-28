"""What software-engineering-python's `read-registry` answers of PyPI's packages (#4137;
software-engineering DEC-016 point 3): when a version was published, its files' digests, its
licences, its known vulnerabilities and the download counts, and what it says where a source
does not hold one, cannot be reached or answers in another form.

The command runs in this process, and its sources are a server on this machine that answers
as PyPI, OSV and the dataset of download counts do, in the parts the command reads.
"""

from __future__ import annotations

import io
import json
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from tests.in_process import load, run_main
from tests.software_engineering_registry_support import (
    MODULES,
    Sources,
    pypi_file,
    pypi_version,
    read_from,
    serving,
)

SCHEMA = (
    Path(__file__).resolve().parent.parent
    / ".pkit/capabilities/software-engineering/schemas/code-checks-registries.schema.json"
)

#: A file of a version, and a package's count, as PyPI and the dataset give them.
FILE = pypi_file("2024-01-01", "a")
COUNT = {"project": "a", "download_count": 1}

#: Asks the command, and gives its exit code, its document or None, and its standard error.
Ask = Callable[..., tuple[int, Any, str]]


@pytest.fixture
def sources() -> Iterator[tuple[Sources, str]]:
    with serving() as served:
        yield served


@pytest.fixture
def reader(sources: tuple[Sources, str], monkeypatch: pytest.MonkeyPatch) -> dict[str, ModuleType]:
    """The command's script and its modules, by name, pointed at the sources."""
    script, *modules = load("software-engineering-python", "read-registry.py", *MODULES)
    read_from(sources[1], tuple(modules), monkeypatch)
    return {"script": script, **dict(zip(MODULES, modules, strict=True))}


@pytest.fixture
def ask(reader: dict[str, ModuleType], monkeypatch: pytest.MonkeyPatch) -> Ask:
    script = reader["script"]

    def asked(*packages: tuple[str, str | None], counts: bool = False) -> tuple[int, Any, str]:
        document = {
            "packages": [{"name": n, "version": v} for n, v in packages],
            "downloads": counts,
        }
        with monkeypatch.context() as patched:
            patched.setattr(sys, "stdin", io.StringIO(json.dumps(document)))
            ended = run_main(script)
        if ended.returncode != 0:
            assert ended.stdout == ""
            return ended.returncode, None, ended.stderr
        printed = json.loads(ended.stdout)
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        form = {"$schema": schema["$schema"], "$defs": schema["$defs"], "$ref": "#/$defs/answer"}
        Draft202012Validator(form).validate(printed)
        return 0, printed, ended.stderr

    return asked


def test_a_version_is_answered_with_its_date_digests_licence_and_vulnerabilities(
    sources: tuple[Sources, str], ask: Ask
) -> None:
    held, _ = sources
    # A file added later, as to an old version, makes the version as young as that file.
    files = [pypi_file("2023-12-16", "b"), pypi_file("2026-12-20", "a")]
    held.held["/pypi/ruamel-yaml/0.18.6/json"] = pypi_version(
        "ruamel.yaml", *files, license_expression="MIT"
    )
    first = {"id": "GHSA-1", "aliases": ["PYSEC-1", "CVE-1"]}
    held.held["/osv"] = [
        {"vulns": [first], "next_page_token": "more"},
        {"vulns": [{"id": "MAL-2"}, {"id": "GHSA-3", "withdrawn": "2026-01-01T00:00:00Z"}]},
    ]
    code, printed, _ = ask(("ruamel.yaml", "0.18.6"))
    assert code == 0
    assert printed == {
        "packages": [
            {
                "name": "ruamel.yaml",
                "package": "ruamel-yaml",
                "version": "0.18.6",
                "exists": True,
                "published": {"value": "2026-12-20T10:00:00.000001Z"},
                "digests": {"value": ["sha256:a", "sha256:b"]},
                "licences": {"value": ["MIT"]},
                "vulnerabilities": {
                    "value": [
                        {"id": "GHSA-1", "aliases": ["CVE-1", "PYSEC-1"]},
                        {"id": "MAL-2", "aliases": []},
                    ]
                },
            }
        ]
    }
    _, question = held.asked[1]
    assert question["package"] == {"name": "ruamel-yaml", "ecosystem": "PyPI"}
    assert question["version"] == "0.18.6"


def test_a_name_alone_is_answered_with_its_versions(sources: tuple[Sources, str], ask: Ask) -> None:
    held, _ = sources
    held.held["/pypi/pendulum/json"] = {
        **pypi_version("pendulum"),
        "releases": {
            "2.0": [pypi_file("2020-01-01", "a")],
            "3.0.post1": [pypi_file("2024-01-01", "b"), pypi_file("2024-02-01", "c", yanked=True)],
            "3.1": [pypi_file("2025-01-01", "d", yanked=True)],
            "3.2rc1": [pypi_file("2026-01-01", "e")],
            "3.3": [],
        },
    }
    _, printed, _ = ask(("pendulum", None), ("nothing-here", None))
    pendulum, nothing = printed["packages"]
    assert pendulum["versions"] == [
        {"version": "3.0.post1", "published": "2024-01-01T10:00:00.000001Z"},
        {"version": "2.0", "published": "2020-01-01T10:00:00.000001Z"},
    ]
    assert (nothing["exists"], nothing["versions"]) == (False, [])


def test_what_pypi_does_not_hold_is_unavailable_never_clean(
    sources: tuple[Sources, str], ask: Ask
) -> None:
    held, _ = sources
    held.held["/pypi/pendulum/json"] = {**pypi_version("pendulum"), "releases": {}}
    _, printed, _ = ask(
        ("pendulum", "9"), ("penduluum", "1"), ("../simple", "1"), ("pendulum", "..")
    )
    assert [p["exists"] for p in printed["packages"]] == [True, False, False, True]
    for package in printed["packages"]:
        for fact in ("published", "digests", "licences", "vulnerabilities"):
            assert set(package[fact]) == {"unavailable"}
    # OSV answers a package nobody published as one with no vulnerability, so it is not asked.
    assert "/osv" not in [path for path, _ in held.asked]


BSD = "License :: OSI Approved :: BSD License"
MIT = "License :: OSI Approved :: MIT License"


@pytest.mark.parametrize(
    ("info", "licences"),
    [
        ({"license_expression": "MIT OR Apache-2.0", "license": "x"}, ["MIT OR Apache-2.0"]),
        ({"classifiers": [MIT, "Programming Language :: Python"]}, ["MIT"]),
        ({"license": "Apache License 2.0"}, ["Apache-2.0"]),
        # The words leave the licence open, and the answer gives each it may be.
        ({"classifiers": [BSD]}, ["BSD-2-Clause", "BSD-3-Clause"]),
        ({"classifiers": [BSD], "license": "BSD-3-Clause"}, ["BSD-3-Clause"]),
        ({}, None),
        ({"license": "UNKNOWN"}, None),
        ({"license": "See the LICENSE file", "classifiers": [MIT]}, None),
        ({"classifiers": ["License :: Other/Proprietary License", MIT]}, None),
        ({"classifiers": [BSD, MIT]}, None),
    ],
)
def test_a_licence_is_given_only_where_its_words_are_read(
    sources: tuple[Sources, str], ask: Ask, info: dict[str, Any], licences: list[str] | None
) -> None:
    held, _ = sources
    held.held["/pypi/a/1/json"] = pypi_version("a", pypi_file("2024-01-01", "a"), **info)
    held.held["/osv"] = {}
    _, printed, _ = ask(("a", "1"))
    (package,) = printed["packages"]
    assert package["licences"].get("value") == licences
    assert package["vulnerabilities"] == {"value": []}


def test_the_download_counts_are_given_only_where_asked(
    sources: tuple[Sources, str], ask: Ask
) -> None:
    held, _ = sources
    held.held["/downloads"] = {
        "last_update": "2026-12-01 06:58:41",
        "rows": [
            {"project": "boto3", "download_count": 9},
            {"project": "ruamel.yaml", "download_count": 5},
        ],
    }
    assert "downloads" not in ask()[1]
    assert ask(counts=True)[1]["downloads"] == {
        "counted": "2026-12-01",
        "counts": {"boto3": 9, "ruamel-yaml": 5},
    }


def test_a_source_that_answers_on_a_repeat_is_read(sources: tuple[Sources, str], ask: Ask) -> None:
    held, _ = sources
    held.held["/downloads"] = [
        503,
        429,
        {"last_update": "2026-12-01 06", "rows": [{"project": "a", "download_count": 1}]},
    ]
    assert ask(counts=True)[1]["downloads"]["counts"] == {"a": 1}


@pytest.mark.parametrize(
    ("path", "answer"),
    [
        ("/pypi/a/1/json", 503),
        ("/pypi/a/1/json", 403),
        ("/pypi/a/1/json", b"<html>"),
        ("/pypi/a/1/json", {"info": {"name": "a"}}),
        ("/pypi/a/1/json", pypi_version("another", pypi_file("2024-01-01", "a"))),
        # A redirect to another host is not followed.
        ("/pypi/a/1/json", "http://localhost.example/pypi/a/1/json"),
        ("/osv", 404),
        ("/osv", 500),
        ("/downloads", 404),
        ("/downloads", {"last_update": "2026-12-01", "rows": []}),
        # Each of these is of a form nobody knows, in a part the command reads.
        pytest.param("/pypi/a/1/json", b"[" * 200_000, id="nested-without-end"),
        ("/pypi/a/1/json", b"[]"),
        ("/pypi/a/1/json", pypi_version("a", pypi_file("2024", "a"))),
        ("/pypi/a/1/json", pypi_version("a", {**FILE, "upload_time_iso_8601": None})),
        ("/pypi/a/1/json", pypi_version("a", {**FILE, "digests": {"sha256": None}})),
        ("/osv", {"vulns": None}),
        ("/osv", {"vulns": [{"id": None}]}),
        ("/downloads", {"last_update": None, "rows": [COUNT]}),
        ("/downloads", {"last_update": "yesterday", "rows": [COUNT]}),
        ("/downloads", {"last_update": "2026-12-01", "rows": [{**COUNT, "download_count": "x"}]}),
    ],
)
def test_a_source_that_fails_is_no_answer(
    sources: tuple[Sources, str], ask: Ask, path: str, answer: Any
) -> None:
    held, _ = sources
    held.held.update(
        {
            "/pypi/a/1/json": pypi_version("a", pypi_file("2024-01-01", "a")),
            "/osv": {},
            "/downloads": {
                "last_update": "2026-12-01",
                "rows": [{"project": "a", "download_count": 1}],
            },
        }
    )
    assert ask(("a", "1"), counts=True)[0] == 0
    held.held[path] = answer
    code, printed, said = ask(("a", "1"), counts=True)
    assert (code, printed) == (1, None)
    assert said.startswith("error: ")
    assert len(said.splitlines()) == 1


def test_an_answer_past_its_limit_is_no_answer(
    sources: tuple[Sources, str],
    reader: dict[str, ModuleType],
    ask: Ask,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    held, address = sources
    held.held["/downloads"] = {"last_update": "2026-12-01", "rows": [COUNT]}
    size = len(json.dumps(held.held["/downloads"]))
    monkeypatch.setattr(reader["web"], "LIMIT", size, raising=False)
    assert ask(counts=True)[0] == 0
    monkeypatch.setattr(reader["web"], "LIMIT", size - 1, raising=False)
    ended = ask(counts=True)
    said = f"error: {address}/downloads answered with more than {size - 1} bytes\n"
    assert ended == (1, None, said)


def test_an_answer_of_more_pages_than_its_limit_is_no_answer(
    sources: tuple[Sources, str],
    reader: dict[str, ModuleType],
    ask: Ask,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    held, _ = sources
    held.held["/pypi/a/1/json"] = pypi_version("a", FILE)
    # Pages with no end, but for one a reader with no limit would stop at.
    held.held["/osv"] = [*[{"vulns": [], "next_page_token": "more"}] * 5, {}]
    monkeypatch.setattr(reader["osv"], "PAGES", 3, raising=False)
    ended = ask(("a", "1"))
    assert ended == (1, None, "error: OSV answered for a with more than 3 pages\n")


@pytest.mark.parametrize(
    "document",
    ["", "[]", '{"packages": []}', '{"packages": [{"name": "a"}], "downloads": true}'],
)
def test_input_of_another_form_is_refused(
    ask: Ask, monkeypatch: pytest.MonkeyPatch, document: str
) -> None:
    (script,) = load("software-engineering-python", "read-registry.py")
    monkeypatch.setattr(sys, "stdin", io.StringIO(document))
    ended = run_main(script)
    assert (ended.returncode, ended.stdout) == (2, "")
