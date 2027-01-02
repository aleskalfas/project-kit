"""The hosts where the credentials of a project's remote or work tracker reach, which no
host a working run may reach covers (`_code_hosts.py`, ADR-073 point 3)."""

from __future__ import annotations

import pytest

from tests.adapter_modules import adapter_module

code_hosts = adapter_module("_code_hosts")


@pytest.mark.parametrize(
    ("remote", "host"),
    [
        ("https://github.com/owner/repo.git", "github.com"),
        ("ssh://git@GitHub.com:22/owner/repo", "github.com"),
        ("git@github.com:owner/repo.git", "github.com"),
        ("host.example:repo", "host.example"),
        ("/a/folder", None),
        ("file:///a/folder", None),
    ],
)
def test_the_host_a_remote_reaches(remote: str, host: str | None) -> None:
    assert code_hosts.host_of(remote) == host


def test_hosts_apart_from_the_credentials_are_let_through() -> None:
    listed = ["pypi.org", "*.pythonhosted.org", "registry.npmjs.org"]
    assert code_hosts.problems(listed, ["github.com"], "github.com") == []


@pytest.mark.parametrize(
    "entry",
    [
        "github.com",
        "API.github.com",
        "uploads.github.com.",
        "*.github.com",
        "*.com",
        "raw.githubusercontent.com",
        "ghcr.io",
    ],
)
def test_a_host_the_credentials_reach_is_refused_a_wildcard_both_ways(entry: str) -> None:
    [problem, *_] = code_hosts.problems([entry], [], "github.com")
    assert "where the credentials of github.com reach" in problem


def test_an_enterprises_hosts_are_its_own() -> None:
    assert code_hosts.problems(["api.acme.ghe.com"], ["acme.ghe.com"], "acme.ghe.com")
    assert code_hosts.problems(["other.ghe.com"], ["acme.ghe.com"], "acme.ghe.com") == []


def test_a_code_host_the_adapter_does_not_know_lets_no_host_through() -> None:
    [problem] = code_hosts.problems(["pypi.org"], ["git.example.org"], "github.com")
    assert "does not know where the credentials of git.example.org reach" in problem
    assert code_hosts.problems([], ["git.example.org"], "git.example.org") == []


@pytest.mark.parametrize(
    "entry", ["140.82.121.4", "[::1]", "0x8c527904", "*", "a*.com", "https://a.com", "2354215172"]
)
def test_an_entry_that_is_no_plain_name_is_refused(entry: str) -> None:
    problems = code_hosts.problems([entry], [], "github.com")
    assert any("is not a host's name" in problem for problem in problems)
