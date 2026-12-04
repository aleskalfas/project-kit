"""How far apart a run's runners were (`tests/runner_speeds.py`).

Each slice's pace is the time its tests took over the same tests' median time in
other runs, so the reading holds however unevenly the run's table cut it. The
runners are as far apart as the slowest pace passes the fastest. It cannot be told
without another run, or where a slice shares no test with the other runs.
"""

from __future__ import annotations

import pytest

from tests.runner_speeds import runners_apart

EVEN = {"a": 1.0, "b": 1.0, "c": 1.0, "d": 1.0}


@pytest.mark.parametrize(
    ("slices", "others", "apart"),
    [
        ([{"a": 1.0, "b": 1.0, "c": 1.0}, {"d": 1.0}], [EVEN], 0.0),
        ([{"a": 1.5}, {"b": 1.0, "c": 1.0, "d": 1.0}], [EVEN], 0.5),
        ([{"a": 2.0}, {"b": 3.0}], [{"a": 2.0, "b": 2.0}], 0.5),
        ([{"a": 4.0}, {"b": 1.0}, {"c": 3.0}], [{"a": 2.0, "b": 1.0, "c": 2.0}], 1.0),
        ([{"a": 2.0}], [{"a": 1.0}], 0.0),
        ([{"a": 0.0}, {"b": 1.0}], [{"a": 1.0, "b": 1.0}], float("inf")),
    ],
    ids=[
        "an-uneven-cut-on-equal-runners",
        "an-uneven-cut-on-runners-apart",
        "the-second-slower",
        "three-slices",
        "one-slice",
        "no-time",
    ],
)
def test_the_runners_are_as_far_apart_as_the_slowest_pace_passes_the_fastest(
    slices: list[dict[str, float]], others: list[dict[str, float]], apart: float
) -> None:
    assert runners_apart(slices, others) == pytest.approx(apart)


def test_a_test_s_typical_time_is_its_median_across_the_other_runs() -> None:
    others = [{"a": 1.0, "b": 1.0}, {"a": 2.0, "b": 1.0}, {"a": 9.0}]

    assert runners_apart([{"a": 2.0}, {"b": 1.0}], others) == pytest.approx(0.0)


def test_a_test_no_other_run_ran_is_left_out() -> None:
    slices = [{"a": 1.0, "new": 50.0}, {"b": 1.0}]

    assert runners_apart(slices, [{"a": 1.0, "b": 1.0}]) == pytest.approx(0.0)


@pytest.mark.parametrize(
    ("slices", "others"),
    [
        ([{"a": 1.0}, {"b": 1.0}], []),
        ([{"a": 1.0}, {"b": 1.0}], [{"a": 1.0}]),
        ([{"a": 1.0}, {"b": 1.0}], [{"a": 1.0, "b": 0.0}]),
        ([], [{"a": 1.0}]),
    ],
    ids=["no-other-run", "a-slice-shares-no-test", "its-shared-tests-took-no-time", "no-slice"],
)
def test_it_cannot_be_told_without_a_test_each_slice_shares_with_other_runs(
    slices: list[dict[str, float]], others: list[dict[str, float]]
) -> None:
    assert runners_apart(slices, others) is None
