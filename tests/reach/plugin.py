"""The pytest plugin of a traced run: it tells the recorder whose work is being done.

The traced run loads it, `-p tests.reach.plugin`, in a process the recorder already
records (`tests/reach/hook/pkit_reach.py`). It switches the recorder's context:

- **to each test,** while it runs, its setting-up and tearing-down included, and
  records that the test uses the collection of its module and each fixture of a wider
  scope it asks for, so what those did once is charged to every test that needs it;
- **to a fixture of a wider scope,** while it is set up;
- **to a module,** while it is collected, as its imports run;
- **to an adopter template,** while it is built, and records that the test, or the
  template being built, uses it (`tests.adopter_repo.template_watch`).

A process each of these starts takes the context it was started in. Between tests it
records under `between`, which no test is charged. It flushes the records every
`FLUSH_EVERY` tests, and last at the session's end.
"""

from __future__ import annotations

import contextlib
import sys
from collections.abc import Generator, Iterator
from typing import Any

import pytest

from tests import adopter_repo

#: The recorder, as `sitecustomize` loaded it.
RECORDER = "pkit_reach"

#: The contexts no test is charged: before the first test, and between tests.
SESSION, BETWEEN = "session", "between"

FLUSH_EVERY = 200

#: The kind of node each scope of a fixture is held by.
_SCOPE_NODES: dict[str, type[pytest.Collector]] = {
    "package": pytest.Package,
    "module": pytest.Module,
    "class": pytest.Class,
}


def collection(module: str) -> str:
    return f"collect:{module}"


def fixture(scope: str, node: str, name: str) -> str:
    return f"fix:{scope}:{node}:{name}"


def template(name: str) -> str:
    return f"template:{name}"


def uses(context: str) -> str:
    return f"uses:{context}"


#: What the recorder marks a test's own context with, so the map knows each test.
TEST = "test"


def pytest_configure(config: pytest.Config) -> None:
    recorder = sys.modules.get(RECORDER)
    if recorder is None or not recorder.active():
        raise pytest.UsageError(
            "tests.reach.plugin records only in a traced run: run it through "
            "`python -m tests.reach run`"
        )
    reach = Reach(recorder)
    config.pluginmanager.register(reach, "pkit-reach")
    adopter_repo.template_watch = reach


class Reach:
    """Switches the recorder's context as pytest collects, sets up and runs."""

    def __init__(self, recorder: Any) -> None:
        self.recorder = recorder
        self.ran = 0

    @pytest.hookimpl(hookwrapper=True)
    def pytest_make_collect_report(self, collector: pytest.Collector) -> Generator[None]:
        if not isinstance(collector, pytest.Module):
            yield
            return
        with self.within(collection(collector.nodeid)):
            yield

    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_protocol(self, item: pytest.Item) -> Generator[None]:
        self.recorder.switch(item.nodeid)
        self.recorder.add(TEST)
        module = item.getparent(pytest.Module)
        if module is not None:
            self.recorder.add(uses(collection(module.nodeid)))
        for context in wider_fixtures(item):
            self.recorder.add(uses(context))
        yield
        self.recorder.switch(BETWEEN)
        self.ran += 1
        if self.ran % FLUSH_EVERY == 0:
            self.recorder.flush()

    @pytest.hookimpl(hookwrapper=True)
    def pytest_fixture_setup(
        self, fixturedef: pytest.FixtureDef[Any], request: pytest.FixtureRequest
    ) -> Generator[None]:
        if fixturedef.scope == "function":
            yield
            return
        node = request.node.nodeid
        with self.within(fixture(fixturedef.scope, node, fixturedef.argname)):
            yield

    @pytest.hookimpl(trylast=True)
    def pytest_sessionfinish(self) -> None:
        self.recorder.flush(final=True)

    # --- the templates' watch (tests.adopter_repo.TemplateWatch) -----------------------

    def used(self, name: str) -> None:
        self.recorder.add(uses(template(name)))

    @contextlib.contextmanager
    def building(self, name: str) -> Iterator[None]:
        with self.within(template(name)):
            yield

    @contextlib.contextmanager
    def within(self, context: str) -> Iterator[None]:
        before = self.recorder.current()
        self.recorder.switch(context)
        try:
            yield
        finally:
            self.recorder.switch(before)


def wider_fixtures(item: pytest.Item) -> list[str]:
    """The context of each fixture of a wider scope than the test's that `item` asks
    for, itself or through the fixtures it asks for."""
    info = getattr(item, "_fixtureinfo", None)
    if info is None:
        return []
    found: list[str] = []
    for name in getattr(item, "fixturenames", ()):
        definitions = info.name2fixturedefs.get(name)
        if not definitions:
            continue
        used = definitions[-1]
        if used.scope == "function":
            continue
        if used.scope == "session":
            node = item.session.nodeid
        else:
            held = item.getparent(_SCOPE_NODES[used.scope])
            if held is None:
                continue
            node = held.nodeid
        found.append(fixture(used.scope, node, name))
    return found
