"""The world product-development's command tests run in sets up once what they set up alike
(`product_development_world.set_up_once`): each world after the first stands as the commands left
it, a world that starts otherwise has them run, and no test's change reaches another."""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests import adopter_repo
from tests.product_development_world import (
    DECIDED,
    FACTOR,
    FACTOR_FILE,
    FACTOR_WORDS,
    PRODUCT,
    World,
    ok,
    set_up_once,
    snapshot,
    started,
    with_factor,
    world,
)


@set_up_once
def noted(here: World, words: str, ran: str) -> list[str]:
    """Write `words`, take a note away, and tell the file at `ran`, outside the world, that it
    ran."""
    (here.root / "note.txt").write_text(words, encoding="utf-8")
    (here.root / "earlier.txt").unlink(missing_ok=True)
    here.ticks += 1
    with Path(ran).open("a", encoding="utf-8") as told:
        told.write(f"{words}\n")
    return [words]


@pytest.fixture
def worlds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[World]:
    """Fresh worlds, as many as asked for."""

    def made() -> Iterator[World]:
        for number in range(9):
            yield world(tmp_path / str(number), monkeypatch)

    return made()


def test_a_world_set_up_after_another_stands_as_the_commands_leave_it(
    worlds: Iterator[World],
) -> None:
    here, by_hand = next(worlds), next(worlds)
    with_factor(here)
    with_factor(next(worlds))
    with_factor(again := next(worlds))
    ok(by_hand, "new_product", PRODUCT)
    ok(by_hand, "new_factor", PRODUCT, *FACTOR_WORDS, DECIDED)
    assert snapshot(here.root) == snapshot(again.root) == snapshot(by_hand.root)
    assert here.ticks == again.ticks == by_hand.ticks == 2

    ok(again, "edit_factor", FACTOR, "--title", "Phones nudge more", DECIDED)
    with_factor(after := next(worlds))
    assert snapshot(after.root) == snapshot(here.root) != snapshot(again.root)
    assert FACTOR_FILE in snapshot(after.root)


def test_only_the_same_words_on_the_same_files_and_moment_are_set_up_once(
    worlds: Iterator[World], tmp_path: Path
) -> None:
    ran = tmp_path / "ran.txt"
    for words in ("one", "one", "two", "one"):
        assert noted(here := next(worlds), words, str(ran)) == [words]
        assert (here.root / "note.txt").read_text(encoding="utf-8") == words
    assert ran.read_text(encoding="utf-8").split() == ["one", "two"]

    for _ in range(2):
        (otherwise := next(worlds)).root.joinpath("earlier.txt").write_text("a", encoding="utf-8")
        noted(otherwise, "one", str(ran))
        assert not (otherwise.root / "earlier.txt").exists()
    (later := next(worlds)).ticks = 5
    noted(later, "one", str(ran))
    assert later.ticks == 6
    assert ran.read_text(encoding="utf-8").split() == ["one", "two", "one", "one"]


def test_what_a_setting_up_gave_is_each_tests_own(worlds: Iterator[World], tmp_path: Path) -> None:
    ran = str(tmp_path / "ran.txt")
    noted(next(worlds), "one", ran).append("changed")
    noted(next(worlds), "one", ran).append("changed")
    assert noted(next(worlds), "one", ran) == ["one"]


def test_a_function_that_shares_its_name_with_others_is_refused() -> None:
    with pytest.raises(ValueError, match="no module-level function"):
        set_up_once(lambda here: None)


def test_each_test_is_charged_what_a_setting_up_reached_for_it(
    worlds: Iterator[World], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A traced run runs a test again for a change to a command another test ran in its place."""
    told: list[tuple[str, str]] = []

    class Watch:
        def used(self, name: str) -> None:
            told.append(("used", name))

        @contextlib.contextmanager
        def building(self, name: str) -> Iterator[None]:
            told.append(("building", name))
            yield

    monkeypatch.setattr(adopter_repo, "template_watch", Watch())
    for _ in range(2):
        started(next(worlds), "charged-here")
    [(_, name), *_] = told
    assert told == [("used", name), ("building", name), ("used", name)]
