"""Suite-wide fixtures. The adopter-repository fixtures wrap
`tests/adopter_repo.py`; see `tests/README.md` for the guide."""

from __future__ import annotations

import os
import shlex
import shutil
import sys
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from types import ModuleType

import pytest

from project_kit import (
    command_runner,
    default_branch,
    migrations,
    project_config,
    run_cache,
    session_guard,
)
from tests import in_process, leftovers, slices
from tests.adopter_repo import (
    AdopterRepo,
    AdopterTemplates,
    MakeAdopterRepo,
    Prepare,
    build_adopter_repo,
    building_template,
    prepared,
    refusing_global_config,
    stub_adapter_primitives,
)
from tests.friction_documents import commit_install, settled_commit, settled_write

#: What a run of the command runner sets in the environment of what it runs.
RUN_VARIABLES = (command_runner.DEADLINE_ENV, command_runner.STRAYS_ENV, run_cache.CACHE_ENV)


def pytest_addoption(parser: pytest.Parser) -> None:
    """`--shard`, `--shard-table` and `--test-report`: the suite's slices, as a full run
    in CI cuts them (`tests/slices.py`, ADR-078)."""
    slices.addoption(parser)


def pytest_configure(config: pytest.Config) -> None:
    slices.configure(config)
    leftovers.configure(config)
    # A capability reads the acting account through the backbone's account commands
    # (ADR-094 point 1), which each test answers in its own process.
    in_process.answer_accounts_everywhere()


@pytest.fixture(autouse=True)
def outside_any_run(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test starts outside any run of the command runner, whatever started
    the suite — a `pkit validate` whose validator runs it, say: no inherited
    deadline, strays directory or run cache (the lifecycle README, "A run
    inside a run")."""
    for name in RUN_VARIABLES:
        monkeypatch.delenv(name, raising=False)


@pytest.fixture(autouse=True)
def outside_any_route(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test starts outside any route of the entry-point router: no loop
    guard, no bypass and no fallback mark, whatever started the suite. A
    pinned project's upgrade reads all three (ADR-065 point 9). The router
    sets its fallback mark on this process's environment when it degrades,
    and monkeypatch restores a variable only once it has recorded it, so each
    is set before it is removed."""
    for name in ("PKIT_ROUTED", "PKIT_NO_ROUTE", "PKIT_PIN_UNRESOLVED"):
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)


@pytest.fixture(autouse=True)
def outside_any_pipeline_head(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test starts with no change's own head named, whatever started the suite: a
    pipeline that runs it sets `$PKIT_CHECK_HEAD` to its pull request's head, which no
    repository a test builds holds, and the change check refuses a head it cannot read
    (ADR-068 point 6). A test that needs one sets it itself."""
    monkeypatch.delenv(default_branch.CHECK_HEAD_ENV, raising=False)


@pytest.fixture(autouse=True)
def outside_any_migration(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test starts outside any migration, whatever started the suite: no
    migration marker, under which every command that changes the installation
    refuses (ADR-065 point 14). A test that needs the marker sets it itself."""
    monkeypatch.delenv(migrations.MIGRATION_ENV, raising=False)


@pytest.fixture(autouse=True)
def outside_any_session(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test starts outside any harness session, whatever started the
    suite: no session's anchor, so the cross-repository guard a backbone
    command runs (`session_guard`) answers the same in a session and in CI. A
    test that needs a session sets the anchor itself."""
    monkeypatch.delenv(session_guard.CLAUDE_CODE_ANCHOR, raising=False)


#: What a test's gate reads of the key of waits, unless the test says otherwise.
WAITS_OFF = "`waits_checks` is off in a test"


@pytest.fixture(autouse=True)
def outside_any_waits_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test runs as a project that never turned the checks of waits on, whatever
    this checkout's default branch holds. A gate of project-management reads the key at
    the default branch once it has fetched it ([pkit:ADR-109] point 3), which no test
    may reach. Each copy of `_lib/wait_gates` loaded answers the key off; a test that
    needs it on, or the reading itself, stands in for it in the copy it loaded."""
    held = {id(module): module for module in [*sys.modules.values(), *in_process.loaded_libs()]}
    for module in held.values():
        file = getattr(module, "__file__", None) or ""
        if not file.endswith(os.path.join("_lib", "wait_gates.py")):
            continue
        off = module.waits_key.Key(module.waits_key.OFF, WAITS_OFF)
        monkeypatch.setattr(module, "gate_key", lambda *_a, _off=off, **_k: _off)


#: The words a test's lander prints in place of the clone's cleanup.
CLONE_CLEANUP_OFF = "  cleanup: not run in a test"


@pytest.fixture(autouse=True)
def outside_any_clone_cleanup(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """No lander of project-management runs the clone's cleanup in a test: it would
    start `pkit workspace clean --unattended` on whatever clone the test runs in
    (project-management DEC-104 point 2). Each copy of `_lib/pr_merge` loaded prints a
    line in its place; the calls are listed. A test of the cleanup's own run calls the
    copy's function it kept before this fixture, or reads the list."""
    calls: list[str] = []
    held = {id(module): module for module in [*sys.modules.values(), *in_process.loaded_libs()]}
    for module in held.values():
        file = getattr(module, "__file__", None) or ""
        if not file.endswith(os.path.join("_lib", "pr_merge.py")):
            continue

        def off(*_a: object, **_k: object) -> None:
            calls.append("clone_cleanup")
            print(CLONE_CLEANUP_OFF)

        monkeypatch.setattr(module, "clone_cleanup", off)
    return calls


#: What a test's check of clashes reads of its key, unless the test says otherwise.
CLASHES_OFF = "`clash_checks` is off in a test"


@pytest.fixture(autouse=True)
def outside_any_clash_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test runs as a project that turned the checks of clashes between changes
    off, whatever this checkout's default branch holds. The commands that start the
    reviewers or merge read the key at the default branch, then the open pull requests
    and the base ([project-management:DEC-090-clashes-caught-before-review]), which no
    test may reach. Each copy of `_lib/clashes` loaded answers the key off; a test that
    needs the checks stands in for the key in the copy it loaded."""
    held = {id(module): module for module in [*sys.modules.values(), *in_process.loaded_libs()]}
    for module in held.values():
        file = getattr(module, "__file__", None) or ""
        if not file.endswith(os.path.join("_lib", "clashes.py")):
            continue
        off = module.waits_key.Key(module.waits_key.OFF, CLASHES_OFF)
        monkeypatch.setattr(module, "read_key", lambda *_a, _off=off, **_k: _off)


#: What a test's gate on new work reads of its days, unless the test says otherwise.
IDLE_OFF = "`idle_change_days` is 0 in a test"


@pytest.fixture(autouse=True)
def outside_any_idle_gate(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test runs as a project that turned the gate on new work off, whatever this
    checkout's default branch holds. The commands that start a Task read the days at
    the default branch, then the open pull requests
    ([project-management:DEC-094-idle-changes-gate-new-work]), which no test may reach.
    Each copy of `_lib/idle_gate` loaded answers the days `0`; a test that needs the
    gate stands in for the days in the copy it loaded."""
    held = {id(module): module for module in [*sys.modules.values(), *in_process.loaded_libs()]}
    for module in held.values():
        file = getattr(module, "__file__", None) or ""
        if not file.endswith(os.path.join("_lib", "idle_gate.py")):
            continue
        off = module.idle_changes.Days(0, IDLE_OFF)
        monkeypatch.setattr(module, "read_days", lambda *_a, _off=off, **_k: _off)


@pytest.fixture(autouse=True)
def no_claims_to_check(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every test runs as a project whose changes make no deferred build owed. The
    gate of project-management that checks a change's claims (`_lib/change_claims`)
    needs no key, and asks the backbone and the tracker of each change into the
    default branch, which no test may reach. Each copy of the module loaded passes
    every change; a test that needs the gate keeps it before the suite answers, or
    stands in for it in the copy it loaded."""
    held = {id(module): module for module in [*sys.modules.values(), *in_process.loaded_libs()]}
    for module in held.values():
        file = getattr(module, "__file__", None) or ""
        if not file.endswith(os.path.join("_lib", "change_claims.py")):
            continue
        passed = module.wait_gates.Gate()
        monkeypatch.setattr(module, "gate", lambda *_a, _passed=passed, **_k: _passed)


@pytest.fixture(scope="session")
def unguarded_modules() -> frozenset[str]:
    """The test modules the process guard does not hold yet (`in_process.BASELINE`)."""
    return in_process.baseline()


@pytest.fixture(autouse=True)
def process_starts(
    request: pytest.FixtureRequest,
    monkeypatch: pytest.MonkeyPatch,
    unguarded_modules: frozenset[str],
) -> Iterator[in_process.ProcessStarts]:
    """The guard (#2314, choice 4): every process of `pkit` or a capability script the
    test starts, its setting-up and its tearing-down included, counted. A test that
    starts one without `@pytest.mark.process(<reason>)` fails, unless its module is in
    the guard's baseline (`in_process.BASELINE`). A test may ask for this fixture to read what
    it started (`started`)."""
    starts = in_process.ProcessStarts(building_template).watch(monkeypatch)
    yield starts
    why = in_process.judge(request.node, starts, unguarded_modules)
    if why is not None:
        pytest.fail(why, pytrace=False)


#: Where a clone of a project-management adopter keeps its instance id (DEC-035
#: point 1), below the capability's folder.
CLONE_ID_PARTS = ("project", "instance", "clone.json")


@pytest.fixture(autouse=True)
def outside_any_clone(
    monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory
) -> None:
    """Every test runs as a clone with no instance id, whatever this checkout set
    with `set-instance`. With an id set, a project-management script run against
    this repository's own capability claims and releases issues on GitHub, which
    no test may reach. A clone id file outside this session's temporary
    directories reads as absent. A test that needs an id writes one in a
    capability of its own, or stands in for the reading."""
    base = tmp_path_factory.getbasetemp().resolve()
    session = base.parent if os.environ.get("PYTEST_XDIST_WORKER") else base
    is_file = Path.is_file

    def outside_the_session(path: Path, **kwargs: object) -> bool:
        if path.parts[-3:] == CLONE_ID_PARTS and not path.resolve().is_relative_to(session):
            return False
        return is_file(path, **kwargs)

    monkeypatch.setattr(Path, "is_file", outside_the_session)


#: The variable that names the person the agent works for, where GitHub names no
#: user's account (project-management DEC-076 point 3).
INVOKER_VARIABLE = "PM_INVOKER_LOGIN"


def write_gh(folder: Path, account: tuple[str, str] | None, after: str | None) -> Path:
    """A `gh` in `folder`, a shell script, which answers a read of an account,
    `gh api user` or `gh api users/<login>`, with `account`, a login and its type,
    or, given None, with no account. It hands every other call to `after`, the path
    of the `gh` it stands before, or exits 127 where there is none. Given an
    account, it answers `gh api user` alone and hands a lookup on. A shell script
    starts faster than a Python one, and every resolution of the invoker starts it."""
    if account is None:
        reads = "user|users/*"
        answer = "echo 'gh: no account in a test (HTTP 401)' >&2; exit 1"
    else:
        reads = "user"
        login, kind = (shlex.quote(field) for field in account)
        answer = f"printf '%s\\t%s\\n' {login} {kind}; exit 0"
    rest = f'exec {shlex.quote(after)} "$@"' if after is not None else "exit 127"
    gh = folder / "gh"
    gh.write_text(
        f'#!/bin/sh\nif [ "$1" = api ]; then\n  case "$2" in\n    {reads}) {answer} ;;\n'
        f"  esac\nfi\n{rest}\n",
        encoding="utf-8",
    )
    gh.chmod(0o755)
    return gh


@pytest.fixture(scope="session")
def no_account_gh(tmp_path_factory: pytest.TempPathFactory) -> Path | None:
    """The folder of a `gh` through which GitHub names no account (`write_gh`), before
    the real `gh` this session found on PATH, or None where it found none."""
    real = shutil.which("gh")
    if real is None:
        return None
    folder = tmp_path_factory.mktemp("no-account-gh")
    write_gh(folder, None, real)
    return folder


@pytest.fixture(autouse=True)
def no_account_from_github(monkeypatch: pytest.MonkeyPatch, no_account_gh: Path | None) -> None:
    """Every test runs where GitHub names no account for the credential, whatever the
    developer's `gh` is signed in as: project-management reads the account acting from
    the backbone's reading, which asks `gh api user`, and `PM_INVOKER_LOGIN` names only
    the person the agent works for (ADR-094, DEC-076). The `gh` first on PATH answers
    every read of an account with none, and hands every other call to the real `gh`.
    Where there is no real `gh`, none is put there, and the read finds no `gh`, which
    is no answer too. No test reads the variable of the session that runs the suite,
    and no copy of the membership library keeps an answer from an earlier test. A test
    that needs GitHub to answer asks `service_answers`."""
    if no_account_gh is not None:
        monkeypatch.setenv("PATH", f"{no_account_gh}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.delenv(INVOKER_VARIABLE, raising=False)
    forget_every_answer()


def forget_every_answer() -> None:
    """Every module's answers from GitHub forgotten, as a new process holds none, and
    every capability's `_lib.backbone` loaded so far made to answer the backbone's
    account commands in this process (`in_process.answer_accounts_of`): a capability
    reads the acting account through `pkit account read` (ADR-094 point 1), and that
    reading asks the `gh` first on PATH."""
    for module in [*list(sys.modules.values()), *in_process.loaded_libs()]:
        if isinstance(module, ModuleType):
            forget = vars(module).get("forget_service_answers")
            if callable(forget):
                forget()
            if module.__name__ == "_lib.backbone":
                in_process.answer_accounts_of(module)


@pytest.fixture
def service_answers(
    tmp_path_factory: pytest.TempPathFactory,
    monkeypatch: pytest.MonkeyPatch,
    no_account_from_github: None,
) -> Callable[..., None]:
    """`service_answers(login, account_type="User")`: from then on in the test, `gh api
    user` answers that the credential acts as `login`, an account of `account_type`.
    Every other call goes to the `gh` that stood first on PATH, which names no account
    (`no_account_from_github`)."""

    def answer(login: str, account_type: str = "User") -> None:
        folder = tmp_path_factory.mktemp("service-answers")
        write_gh(folder, (login, account_type), shutil.which("gh"))
        monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ.get('PATH', '')}")
        forget_every_answer()

    return answer


@pytest.fixture
def at_a_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    """The test's stdin counts as a terminal, so a confirmation that guards a
    person's decision asks and reads the answer the test feeds it. Without
    this, the runner's stdin is a pipe, and such a confirmation refuses
    without reading it (#2003)."""
    monkeypatch.setattr(project_config, "stdin_is_tty", lambda: True)


@pytest.fixture
def seal(tmp_path: Path) -> Iterator[Callable[[Path, int], None]]:
    """`seal(folder, mode)` sets a folder of the test's own to a mode that keeps its owner
    from emptying or opening it, and gives the owner full use back as the test ends,
    whatever its outcome, before `tmp_path` is removed: a folder left sealed cannot be
    (`tests/README.md`, "What a run leaves on the disk")."""
    sealed: list[Path] = []

    def set_mode(folder: Path, mode: int) -> None:
        sealed.append(folder)
        folder.chmod(mode)

    yield set_mode
    for folder in reversed(sealed):
        if folder.exists():
            folder.chmod(0o700)


@pytest.fixture
def answers_in_files(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each write and commit of an adopter repository takes the answers out of the blocks
    of the artefacts it writes into answer files, as a change writes them (COR-062 point 1;
    `friction_documents.settle_answers`), and each commit stages them. For a module whose
    documents say an artefact's answers beside its anchors (`friction_documents.document`)."""
    monkeypatch.setattr(AdopterRepo, "write", settled_write)
    monkeypatch.setattr(AdopterRepo, "commit", settled_commit)


@pytest.fixture(scope="session", autouse=True)
def signing_refused(tmp_path_factory: pytest.TempPathFactory) -> Iterator[None]:
    """Every git process of the session reads a global configuration that signs
    every commit with a program that refuses (`refusing_global_config`, #1484): a
    commit in a repository that has not turned signing off fails at once, on every
    machine, and no test reaches the developer's signing agent. A test that sets
    `GIT_CONFIG_GLOBAL` itself, or runs git with an environment of its own, steps
    outside it."""
    config = refusing_global_config(tmp_path_factory.mktemp("signing-refused"), os.environ)
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
        yield


@pytest.fixture(scope="session")
def adopter_templates(
    tmp_path_factory: pytest.TempPathFactory, signing_refused: None
) -> AdopterTemplates:
    """The adopter repositories this session has built, each copied for the tests
    that ask for its shape. Its pytest-xdist workers share them: a worker's base
    temporary directory lies in the session's, where the templates are. Set up
    before any function-scoped fixture of the first test that needs it, so the
    environment it keeps for the install is the one the session began with —
    outside any run, as every test starts, and signing refused."""
    base = tmp_path_factory.getbasetemp()
    session = base.parent if os.environ.get("PYTEST_XDIST_WORKER") else base
    environment = {k: v for k, v in os.environ.items() if k not in RUN_VARIABLES}
    return AdopterTemplates(session / leftovers.TEMPLATES, environment)


@pytest.fixture
def make_adopter_repo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, adopter_templates: AdopterTemplates
) -> MakeAdopterRepo:
    """Factory: `make_adopter_repo(capabilities=(...), history=False, chdir=True,
    root=tmp_path, prepare=None, fresh=False)` → an `AdopterRepo`. Call it with no
    arguments for the bare "git repo with the backbone installed, no commits"
    shape most CLI tests want; pass `root` to stand up a second adopter in the
    same test.

    The adopter is a copy of a template the session built once for its shape
    (`AdopterTemplates`); `prepare`, a module-level function, is a module's own
    setting-up, kept in the template too. `fresh=True` builds it in this test
    instead, as does a `root` that already holds anything: a test of the install
    itself — one that patches it, reads what it prints or puts something in the
    way of it — needs its own run of it (`tests/README.md`)."""

    def _make(
        *,
        capabilities: Sequence[str] = (),
        history: bool = False,
        chdir: bool = True,
        root: Path | None = None,
        prepare: Prepare | None = None,
        fresh: bool = False,
    ) -> AdopterRepo:
        target = root if root is not None else tmp_path
        if fresh or (target.exists() and any(target.iterdir())):
            adopter = build_adopter_repo(
                target,
                monkeypatch=monkeypatch,
                capabilities=capabilities,
                history=history,
                chdir=chdir,
            )
            return adopter if prepare is None else prepared(adopter, prepare)
        stub_adapter_primitives(monkeypatch)
        adopter = adopter_templates.copy(
            target, capabilities=capabilities, history=history, prepare=prepare
        )
        if chdir:
            monkeypatch.chdir(target)
        return adopter

    return _make


@pytest.fixture
def adopter_repo(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    """An adopter repository at `tmp_path` with the backbone installed and the
    scripted history laid down (`adopter_repo.history` holds the SHAs)."""
    return make_adopter_repo(history=True)


@pytest.fixture
def committed_adopter(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    """An adopter repository at `tmp_path` with the backbone installed and the install
    committed on `main`, one commit dated `INSTALLED_AT` (`friction_documents.commit_install`).
    Its template is built once per session and copied for each test, so a test that
    commits a base commits only its own files, not the whole installed `.pkit/` (#2320)."""
    return make_adopter_repo(prepare=commit_install)


@pytest.fixture
def pkit_on_path(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A `pkit` that is the real CLI under this interpreter, first on PATH, for the
    capability scripts a test runs that read through the backbone — `pkit
    connections resolve`, `pkit friction check`, `pkit friction artefacts`. It
    bypasses the entry-point
    router, so no test reaches `uv` or the network. Returns its directory, which
    lies outside the adopter repository."""
    bin_dir = tmp_path_factory.mktemp("pkit-bin")
    pkit = bin_dir / "pkit"
    pkit.write_text(
        f'#!/bin/sh\nexec "{sys.executable}" -P -m project_kit "$@"\n', encoding="utf-8"
    )
    pkit.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}")
    return bin_dir


@pytest.fixture
def uv_on_path(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A `uv` first on PATH that runs a script's `uv run --script` shebang under this
    interpreter, whose packages stand for those the script declares, so a capability's
    command started through its shebang reaches neither uv nor the network. As uv does, it
    names an environment of its own as the active one (`VIRTUAL_ENV`), so a test can tell a
    script started through it from one that keeps the caller's. Returns that environment's
    path, which does not exist. It refuses any other use of uv."""
    bin_dir = tmp_path_factory.mktemp("uv-bin")
    environment = bin_dir / "script-environment"
    uv = bin_dir / "uv"
    uv.write_text(
        "#!/bin/sh\n"
        'if [ "$1" != run ] || [ "$2" != --script ]; then\n'
        "  echo \"this uv runs only 'uv run --script': $*\" >&2\n"
        "  exit 2\n"
        "fi\n"
        "shift 2\n"
        f'VIRTUAL_ENV="{environment}" exec "{sys.executable}" "$@"\n',
        encoding="utf-8",
    )
    uv.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}")
    return environment
