"""The Claude Code adapter's sign-in module (ADR-120): the routes a confined run's
sign-in opens, the means that close each, and the declaration of where the probe of
the means confirmed one.

A run's refusal and its settings are tested through the runner, in
`test_claude_code_confined_run.py`; these hold what the module reads on each
platform, which a test machine's own platform does not reach, and the declaration as
it ships.
"""

from __future__ import annotations

from pathlib import Path
from types import ModuleType

import pytest

from tests.test_claude_code_probe_reviewer_clone import _load

REPO_ROOT = Path(__file__).resolve().parent.parent
ADAPTER = REPO_ROOT / ".pkit" / "adapters" / "claude-code"


@pytest.fixture(scope="module")
def sign_in() -> ModuleType:
    return _load(ADAPTER / "_sign_in.py", "claude_code_sign_in_under_test")


@pytest.fixture
def home(tmp_path: Path) -> Path:
    folder = tmp_path / "home"
    folder.mkdir()
    return folder


def _routes(sign_in: ModuleType, env: dict[str, str], platform: str) -> list[tuple[str, str]]:
    routes, problems = sign_in.confined_routes(env, platform, [])
    assert problems == []
    return [(route.route, route.what) for route in routes]


# --- the routes ------------------------------------------------------------------------------


def test_a_sign_in_variable_opens_the_shells_routes_and_on_linux_the_process_folders(
    sign_in: ModuleType, home: Path
) -> None:
    env = {"HOME": str(home), "ANTHROPIC_API_KEY": "k", "AWS_PROFILE": "", "PATH": "/bin"}
    assert _routes(sign_in, env, "linux") == [
        ("variable-to-shell", "ANTHROPIC_API_KEY"),
        ("environment-to-shell", "ANTHROPIC_API_KEY"),
        ("environment-to-file-tools", "ANTHROPIC_API_KEY"),
    ]
    assert _routes(sign_in, env, "darwin") == [
        ("variable-to-shell", "ANTHROPIC_API_KEY"),
        ("environment-to-shell", "ANTHROPIC_API_KEY"),
        ("store-to-shell", "the harness's entry there"),
    ]


def test_a_proxy_with_a_password_opens_its_route_and_one_without_opens_none(
    sign_in: ModuleType, home: Path
) -> None:
    plain = {"HOME": str(home), "HTTPS_PROXY": "http://proxy:3128"}
    assert _routes(sign_in, plain, "linux") == []
    signed = {"HOME": str(home), "HTTPS_PROXY": "http://user:secret@proxy:3128"}
    assert _routes(sign_in, signed, "linux") == [
        ("proxy-password-to-shell", "HTTPS_PROXY"),
        ("environment-to-shell", "HTTPS_PROXY"),
        ("environment-to-file-tools", "HTTPS_PROXY"),
    ]


def test_a_sign_in_file_whose_path_a_rule_reads_as_a_pattern_is_a_problem(
    sign_in: ModuleType, tmp_path: Path, home: Path
) -> None:
    planted = tmp_path / "key[1].json"
    planted.write_text("{}", encoding="utf-8")
    env = {"HOME": str(home), "GOOGLE_APPLICATION_CREDENTIALS": str(planted)}
    routes, problems = sign_in.confined_routes(env, "linux", [])
    assert "file-to-shell" not in [route.route for route in routes]
    assert problems == [
        f"the sign-in file {planted} holds a character a deny rule reads as a pattern"
    ]


def test_the_means_deny_the_configuration_folders_files_the_cloud_folders_and_on_linux_proc(
    sign_in: ModuleType, tmp_path: Path, home: Path
) -> None:
    config = tmp_path / "config"
    config.mkdir()
    (config / ".credentials.json").write_text("{}", encoding="utf-8")
    (home / ".config" / "gcloud").mkdir(parents=True)
    env = {"HOME": str(home), "CLAUDE_CONFIG_DIR": str(config)}
    on_linux = sign_in.means(env, "linux")
    files = [entry["path"] for entry in on_linux.credentials["files"]]
    assert files == [
        str((config / ".credentials.json").resolve()),
        str((home / ".config" / "gcloud").resolve()),
    ]
    assert on_linux.denies[-1] == "Read(//proc/**)"
    assert f"Read(/{(home / '.config' / 'gcloud').resolve()}/**)" in on_linux.denies
    on_macos = sign_in.means(env, "darwin")
    assert on_macos.credentials == on_linux.credentials
    assert "Read(//proc/**)" not in on_macos.denies


# --- the declaration -------------------------------------------------------------------------


def test_each_declared_entry_names_a_known_route_means_platform_and_kind(
    sign_in: ModuleType,
) -> None:
    pairs = [(declared.route, declared.means) for declared in sign_in.DECLARATION]
    assert len(pairs) == len(set(pairs))
    for declared in sign_in.DECLARATION:
        assert declared.route in sign_in.ROUTES
        assert declared.means in sign_in.MEANS
        for confirmation in declared.confirmations:
            assert confirmation.platform in sign_in.PLATFORMS
            assert set(confirmation.kinds) <= set(sign_in.KINDS)
    assert {route for route, _means in pairs} == set(sign_in.ROUTES)


def test_the_declaration_ships_no_scrub_and_no_root_confirmation(sign_in: ModuleType) -> None:
    """The scrub waits for a release ADR-105 point 1 declares, and no probe ran as root."""
    scrub = [declared for declared in sign_in.DECLARATION if declared.means == "scrub"]
    assert [declared.confirmations for declared in scrub] == [()]
    assert not any(
        confirmation.root
        for declared in sign_in.DECLARATION
        for confirmation in declared.confirmations
    )


@pytest.mark.parametrize(
    ("release", "platform", "refused"),
    [
        ("2.1.347", "linux", None),
        ("2.1.346", "linux", None),
        ("2.1.345", "linux", "on release 2.1.345 on linux"),
        ("2.1.358", "linux", None),
        ("2.1.358", "darwin", "confirmed for no confined run on release 2.1.358 on darwin"),
        ("2.1.345", "darwin", "the process table, to a command of the shell"),
    ],
)
def test_the_shipped_declaration_starts_a_confined_run_only_where_the_probe_confirmed_it(
    sign_in: ModuleType, home: Path, release: str, platform: str, refused: str | None
) -> None:
    """On macOS the probe confirmed no means for the harness's own environment, so a
    confined run that carries a sign-in variable stays refused there (ADR-120
    point 3)."""
    env = {"HOME": str(home), "ANTHROPIC_API_KEY": "k"}
    routes, problems = sign_in.confined_routes(env, platform, [])
    reason = sign_in.refusal(routes, problems, release, platform, sign_in.CONFINED, False)
    if refused is None:
        assert reason is None
    else:
        assert reason is not None and refused in reason
    assert sign_in.refusal(routes, problems, release, platform, sign_in.CONFINED, True)


@pytest.mark.parametrize("release", ["2.1.345", "2.1.346", "2.1.347", "2.1.358"])
@pytest.mark.parametrize("platform", ["linux", "darwin"])
def test_the_shipped_declaration_refuses_every_confined_run_as_root(
    sign_in: ModuleType,
    home: Path,
    monkeypatch: pytest.MonkeyPatch,
    release: str,
    platform: str,
) -> None:
    """Whatever the harness signs in through: here its credentials file alone, which the
    run's reads close (ADR-120 point 3, "So, as it ships")."""
    (home / ".claude").mkdir()
    (home / ".claude" / ".credentials.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(sign_in, "runs_as_root", lambda: True)
    reason = sign_in.confined_refusal({"HOME": str(home)}, platform, [], release)
    assert reason is not None
    assert f"no probe confirmed a confined run as root on release {release} on {platform}" in reason


def test_2_1_358_is_confirmed_for_each_kind_of_run_a_pair_s_route_is_open_in(
    sign_in: ModuleType,
) -> None:
    """The person's two runs of project-kit#4032, on Claude Code 2.1.358 and the sandbox
    runtime 0.0.84 on Linux: a route a confined run opens too was probed in both kinds, and a
    usual copy's, a transcript's and a check's in the working run (ADR-120 point 3,
    "Confirmed for each kind of run the route is open in"). No line tried a file beneath a
    sign-in folder, so its deny is confirmed for neither."""

    def on(release: str, kind: str) -> set[tuple[str, str]]:
        return {
            (declared.route, declared.means)
            for declared in sign_in.DECLARATION
            if sign_in.confirmed(*declared[:2], release, "linux", kind, False)
        }

    in_both = {
        ("variable-to-shell", "credential-setting"),
        ("file-to-shell", "credential-setting"),
        ("file-to-file-tools", "read-deny"),
        ("environment-to-shell", "process-namespace"),
        ("environment-to-file-tools", "read-deny"),
        ("proxy-password-to-shell", "sandbox-proxy"),
    }
    assert on("2.1.358", sign_in.CONFINED) == in_both
    assert on("2.1.358", sign_in.WORKING) == in_both | {
        ("usual-copy-to-shell", "credential-setting"),
        ("usual-copy-to-file-tools", "read-deny"),
        ("transcript-to-shell", "credential-setting-folder"),
        ("transcript-to-file-tools", "file-tool-reads-block"),
    }
    assert on("0.0.84", sign_in.CONFINED) == set()
    assert on("0.0.84", sign_in.WORKING) == {
        ("file-to-check", "checks-sandbox-deny"),
        ("usual-copy-to-check", "checks-sandbox-deny"),
        ("transcript-to-check", "checks-sandbox-deny"),
        ("proxy-password-to-check", "checks-sandbox-proxy"),
    }


@pytest.mark.parametrize("kind", ["confined", "working"])
def test_a_sign_in_folder_refuses_a_run_on_2_1_358(sign_in: ModuleType, kind: str) -> None:
    folder = sign_in.OpenRoute("file-to-shell", "credential-setting-folder", "~/.aws")
    reason = sign_in.refusal([folder], [], "2.1.358", "linux", kind, False)
    assert reason is not None
    assert f"{sign_in.ROUTES['file-to-shell']} (~/.aws)" in reason


# --- the probe's lists -----------------------------------------------------------------------


def test_what_the_probe_runs_inside_a_run_names_the_modules_proxies_and_file_variable(
    sign_in: ModuleType,
) -> None:
    """The file the probe copies into a run imports nothing beside it, so it keeps its own
    copy of these; they stay the module's (ADR-120 point 6)."""
    inside = _load(ADAPTER / "_sign_in_probe_inside.py", "claude_code_probe_inside_for_lists")
    assert inside.RUN_PROXY_VARIABLES == sign_in.PROXY_VARIABLES
    assert inside.FILE_VARIABLE in sign_in.PATH_VARIABLES
