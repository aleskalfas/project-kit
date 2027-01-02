"""The routes the harness's sign-in opens in a working run, and the means that close them
(`_sign_in_working.py`, ADR-120 points 2 to 4). Every home and file is made up."""

from __future__ import annotations

from pathlib import Path
from types import ModuleType

import pytest

from tests.adapter_modules import adapter_module

working = adapter_module("_sign_in_working")
sign_in: ModuleType = working.sign_in


@pytest.fixture(name="env")
def _env(tmp_path: Path) -> dict[str, str]:
    folder = tmp_path / ".claude"
    folder.mkdir()
    (folder / ".credentials.json").write_text("{}", encoding="utf-8")
    return {"HOME": str(tmp_path)}


def _opened(env: dict[str, str], platform: str = "linux") -> set[str]:
    return {route.route for route in working.routes(env, platform)[0]}


def test_a_sign_in_file_and_the_transcripts_open_routes_to_each_reader(
    env: dict[str, str],
) -> None:
    assert {
        "file-to-shell",
        "file-to-file-tools",
        "file-to-check",
        "transcript-to-shell",
        "transcript-to-file-tools",
        "transcript-to-check",
    } <= _opened(env)


def test_a_proxys_password_is_a_route_to_a_check_too(env: dict[str, str]) -> None:
    assert "proxy-password-to-check" not in _opened(env)
    env["HTTPS_PROXY"] = "http://a:made-up@proxy:3128"
    assert {"proxy-password-to-shell", "proxy-password-to-check"} <= _opened(env)


def test_a_usual_copy_is_a_route_only_where_it_exists_and_is_then_denied(
    env: dict[str, str],
) -> None:
    assert "usual-copy-to-shell" not in _opened(env)
    name = sign_in.USUAL_COPIES[0]
    copy = Path(env["HOME"], name)
    copy.parent.mkdir(parents=True, exist_ok=True)
    copy.write_text("{}", encoding="utf-8")
    assert {"usual-copy-to-shell", "usual-copy-to-file-tools", "usual-copy-to-check"} <= (
        _opened(env)
    )
    means = working.means(env, "linux")
    assert str(copy) in [entry["path"] for entry in means.credentials["files"]]
    assert str(copy) in means.check_denies
    assert sign_in.read_deny(str(copy)) in means.denies


def test_the_checks_are_denied_every_path_the_run_is(env: dict[str, str]) -> None:
    means = working.means(env, "linux")
    hidden = {entry["path"] for entry in means.credentials["files"]}
    assert hidden <= set(means.check_denies)
    assert str(Path(env["HOME"], ".claude", "projects")) in hidden


def test_each_route_is_held_to_the_release_of_what_opens_it(
    env: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A route to a check is confirmed by the sandbox runtime's release, and every other by
    the harness's (ADR-120 point 3)."""
    monkeypatch.setattr(sign_in, "runs_as_root", lambda: False)
    confirmed = tuple(
        sign_in.Declared(
            one.route,
            one.means,
            (
                sign_in.Confirmation(
                    "0.0.9" if one.route in sign_in.CHECK_ROUTES else "2.1.9",
                    "linux",
                    sign_in.KINDS,
                    False,
                ),
            ),
        )
        for one in sign_in.DECLARATION
    )
    monkeypatch.setattr(sign_in, "DECLARATION", confirmed)
    assert working.refusals(env, "linux", "2.1.9", "0.0.9") == []
    [by_checks] = working.refusals(env, "linux", "2.1.9", "0.0.8")
    assert "0.0.8" in by_checks
    [by_run] = working.refusals(env, "linux", "2.1.8", "0.0.9")
    assert "2.1.8" in by_run
    monkeypatch.setattr(sign_in, "runs_as_root", lambda: True)
    assert len(working.refusals(env, "linux", "2.1.9", "0.0.9")) == 2


def test_a_release_not_known_is_another_causes(env: dict[str, str]) -> None:
    assert working.refusals(env, "linux", None, None) == []
