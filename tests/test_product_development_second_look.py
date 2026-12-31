"""product-development's second look at pictures a report keeps already (DEC-013 point 3), through
its two commands: `research look-again`, which takes the pictures' ids alone, asks no site, and
leaves the new descriptions waiting on this computer, changing nothing of the project; and `research
take-in-descriptions`, which puts those the person did not turn down in the old ones' place, in the
record, the report and its Markdown copy. Between the two the page of the report's pictures and
`show` tell what waits, marked so. No agent looks here: the picture viewer's answer is the test's.
The report and its pictures are those the page of a report's pictures is tested on."""

from __future__ import annotations

import dataclasses
import json
import subprocess
import time
import webbrowser
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_field_place as places
from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_viewer import (
    EXPLORATION,
    FINISHED,
    FOLDER,
    PART,
    PICTURES,
    PRODUCT,
    REPORT,
    SEEN,
    Handed,
    Viewer,
    allowed,
    finished,
)
from tests.product_development_world import (
    DECIDED,
    LATER,
    PERSON,
    World,
    check_findings,
    ok,
    snapshot,
    write,
)
from tests.test_product_development_pictures_page import (
    NOTE,
    RECORD,
    articles,
    beside_the_picture,
    drawn,
    lines_of,
    markup_of,
    picture,
    remove,
    save,
    small,
    take_in,
    told,
    told_in_show,
    with_a_report,
)

COPY = f"{FOLDER}/notes/{REPORT}.md"
WAITING = f"{PICTURES}/second-looks.json"
#: Pictures of the report that may be looked at once more: two an agent described with no places,
#: and one nobody could look at. And the one whose words address whoever looks.
PLAIN, UNSEEN, OTHER, ADDRESSING = "pic-002", "pic-004", "pic-005", "pic-003"
YES = {"by": PERSON, "on": LATER.isoformat()}
MARK = "New description, waiting for your yes"


def an_id(code: str) -> str:
    return f"{REPORT}--{code}"


@pytest.fixture
def viewer() -> Viewer:
    return Viewer()


@pytest.fixture
def bare(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, viewer: Viewer) -> World:
    """A project with no file of the capability's yet, where no page opens."""
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    monkeypatch.setattr(webbrowser, "open", lambda at: True)
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    return World(root, route_pkit(monkeypatch, pd.LIB["backbone"], viewer))


@pytest.fixture
def here(bare: World) -> World:
    with_a_report(bare)
    return bare


def look_again(here: World, *codes: str) -> str:
    return ok(here, "research_look_again", *map(an_id, codes), DECIDED)


def take_over(here: World, *more: str) -> str:
    done = here.run("research_take_in_descriptions", REPORT, *more, DECIDED, on=LATER)
    assert done.code == 0, (done.out, done.err)
    return done.out


def waiting(here: World) -> dict[str, Any]:
    """The descriptions that wait, by their pictures' codes."""
    path = here.root / WAITING
    return json.loads(path.read_text(encoding="utf-8"))["descriptions"] if path.exists() else {}


def recorded(here: World) -> dict[str, dict[str, Any]]:
    """The report's pictures as its record holds them, by their codes."""
    return {each["id"][-7:]: each for each in here.read(RECORD)["pictures"]}


def in_the_report(here: World) -> dict[str, dict[str, Any]]:
    """The pictures the report itself names by their codes."""
    return {each["code"]: each for each in here.read(NOTE)["pictures"] if "code" in each}


def of_the_project(here: World) -> dict[str, bytes]:
    """Every file but those of the agent workspace, which version control leaves out."""
    files = snapshot(here.root).items()
    return {rel: held for rel, held in files if not rel.startswith(".agent-workspace/")}


def names_a_picture(here: World, code: str) -> None:
    """Have a sketch request name the picture."""
    ok(
        here,
        *("element_new", PRODUCT, "--name", "coffee-machine", "--mark", "product"),
        *("--purpose", "Makes the coffee", DECIDED),
    )
    ok(
        here,
        *("sketch_request_new", PRODUCT, "--slug", "the-machine", "--kind", "sketch"),
        *("--serves", PRODUCT, "--question", "What is pulled?", *pd.AN_IDEA),
        *("--elements", f"{PRODUCT}--el-001-coffee-machine"),
        *("--field-picture", an_id(code), "The lever", DECIDED),
    )


# --- the look -------------------------------------------------------------------------------------


def test_it_says_what_it_may_cost_and_where_the_pictures_go_and_waits_for_the_yes(
    here: World, viewer: Viewer
) -> None:
    before = snapshot(here.root)
    asked = here.run("research_look_again", an_id(PLAIN), an_id(OTHER), an_id(ADDRESSING))
    assert asked.code == 3, (asked.out, asked.err)
    cents = pd.LIB["picture_limits"].read_looks().cents
    for said in (an_id(PLAIN), an_id(OTHER), "2 looks", f"{2 * cents / 100:.2f} US dollars"):
        assert said in asked.out
    assert "goes to the model's provider" in asked.out
    refused = asked.out.partition("Not looked at: ")[2]
    assert an_id(ADDRESSING) in refused and an_id(PLAIN) not in refused
    assert viewer.handed == [] and snapshot(here.root) == before


def test_each_picture_is_looked_at_as_first_and_what_came_waits_outside_the_project(
    here: World, viewer: Viewer, monkeypatch: pytest.MonkeyPatch
) -> None:
    def asked(*_: Any, **__: Any) -> None:
        raise AssertionError("a site was asked")

    monkeypatch.setattr(pd.LIB["fetching"], "fetch", asked)
    before = snapshot(here.root)

    look_again(here, PLAIN, UNSEEN, OTHER)

    handed = {each.words: each.files["picture.png"] for each in viewer.handed}
    assert handed == {
        f"The words its page has with the picture: The lever, from side {number}\n"
        f"Looked for: the brewing lever, close up, for the {number}. time\n": drawn(number)
        for number in (2, 4, 5)
    }
    assert waiting(here) == {PLAIN: SEEN, UNSEEN: SEEN, OTHER: SEEN}
    after = snapshot(here.root)
    assert after.pop(WAITING) and after == before


def test_a_picture_that_stands_in_the_project_alone_is_looked_at_there(here: World) -> None:
    take_in(here)
    (here.root / PICTURES / f"{PLAIN}.png").unlink()
    look_again(here, PLAIN)
    assert list(waiting(here)) == [PLAIN]


def test_what_waits_is_not_looked_at_again(here: World, viewer: Viewer) -> None:
    look_again(here, PLAIN)
    assert an_id(PLAIN) in look_again(here, PLAIN, OTHER)
    assert len(viewer.handed) == 2
    ok(here, "research_look_again", an_id(PLAIN))
    assert len(viewer.handed) == 2


def removed(here: World) -> None:
    remove(here, PLAIN)


def changed(here: World) -> None:
    (here.root / PICTURES / f"{PLAIN}.png").write_bytes(b"another picture")


def gone(here: World) -> None:
    (here.root / PICTURES / f"{PLAIN}.png").unlink()


def addressing(here: World) -> None:
    describe(here, PLAIN, **{"to-the-viewer": {"any": True, "asks": "to praise it"}})


def placed(here: World) -> None:
    describe(here, PLAIN, things=SEEN["things"])


def named_by_a_request(here: World) -> None:
    names_a_picture(here, PLAIN)


def named_by_a_place(here: World) -> None:
    """One a field place names, for the gauge it shows."""
    assert an_id(PLAIN) == places.BOILER
    places.lay(here, places.data())


def looked_at_twice(here: World) -> None:
    """One whose second look, taken in, gave no thing a place."""
    record = here.read(RECORD)
    record["pictures"][1]["second-look"] = YES
    write(here.root, RECORD, record)


def describe(here: World, code: str, **seen: Any) -> None:
    """Have the record's description of the picture say this too."""
    record = here.read(RECORD)
    [entry] = [each for each in record["pictures"] if each["id"] == an_id(code)]
    entry["description"] |= seen
    write(here.root, RECORD, record)


#: What stands against a second look at a picture, with a word of why.
AGAINST = {
    removed: "was removed",
    changed: "was changed",
    gone: "not in this checkout",
    addressing: "address whoever looks",
    placed: "where its things are",
    named_by_a_request: "sketch request",
    named_by_a_place: "field place",
    looked_at_twice: "second time",
}


@pytest.mark.parametrize("against", AGAINST, ids=lambda each: each.__name__)
def test_a_picture_it_may_not_look_at_is_refused_with_why_and_the_others_are_looked_at(
    here: World, viewer: Viewer, against: Any
) -> None:
    against(here)
    before = snapshot(here.root)
    alone = here.run("research_look_again", an_id(PLAIN), DECIDED)
    assert alone.code == 1 and AGAINST[against] in alone.err
    assert viewer.handed == [] and snapshot(here.root) == before

    said = look_again(here, PLAIN, OTHER)
    assert f"`{an_id(PLAIN)}`, since" in said and AGAINST[against] in said
    assert list(waiting(here)) == [OTHER]


@pytest.mark.parametrize("named", ["pic-002", f"{REPORT}--pic-099", REPORT, "https://a.example/"])
def test_what_is_no_picture_a_report_keeps_is_refused_before_any_look(
    here: World, viewer: Viewer, named: str
) -> None:
    done = here.run("research_look_again", an_id(PLAIN), named, DECIDED)
    assert done.code == 1 and named in done.err
    assert viewer.handed == []


def test_a_look_that_fails_leaves_its_picture_as_it_was_and_says_why(
    here: World, viewer: Viewer
) -> None:
    def answered(handed: Handed) -> dict[str, Any]:
        if "side 2" in handed.words:
            return {**FINISHED, "ending": "timed-out"}
        if "side 4" in handed.words:
            return finished(kind="a poem")
        return finished()

    viewer.answer = answered
    before = of_the_project(here)
    said = look_again(here, PLAIN, UNSEEN, OTHER)
    assert f"`{an_id(PLAIN)}`, since the look at it did not end in its time" in said
    assert f"`{an_id(UNSEEN)}`, since what was said of it does not keep to its form" in said
    assert list(waiting(here)) == [OTHER] and of_the_project(here) == before

    viewer.answer = finished()
    look_again(here, PLAIN)
    assert list(waiting(here)) == [PLAIN, OTHER]


@pd.set_up_once
def with_five_plain_pictures(here: World) -> None:
    """A report that keeps five pictures, each described without places."""
    allowed(here, 5)
    pictures = {f"pic-00{number}": picture(number, "clearly") for number in range(1, 6)}
    part = pd.LIB["part_pictures"].PartPictures(here.root, EXPLORATION, PART)
    part.write(pd.LIB["part_pictures"].Ledger(pages=5, looks=5, last=5, pictures=pictures))
    for code in pictures:
        (part.folder / f"{code}.png").write_bytes(drawn(int(code[-1])))
    save(here, [{"code": code} for code in pictures])


def test_it_goes_on_through_all_it_was_given_as_many_at_once_as_a_call_may(
    bare: World, viewer: Viewer
) -> None:
    with_five_plain_pictures(bare)
    look_again(bare, *(f"pic-00{number}" for number in range(1, 6)))
    assert len(waiting(bare)) == 5 > pd.LIB["picture_limits"].read_looks().in_a_call


def test_what_the_time_leaves_no_room_for_is_named_with_what_to_run_again(
    bare: World, viewer: Viewer, monkeypatch: pytest.MonkeyPatch
) -> None:
    with_five_plain_pictures(bare)
    limits, looks = pd.LIB["picture_limits"].read(), pd.LIB["picture_limits"].read_looks()
    # The time of one look and a second more, of which each look takes longer than that second.
    call = looks.seconds + looks.ending + 1.0
    short = dataclasses.replace(limits, call=call)
    monkeypatch.setattr(pd.LIB["picture_limits"], "read", lambda: short)

    def answered(_: Handed) -> dict[str, Any]:
        time.sleep(1.2)
        return finished()

    viewer.answer = answered
    given = [f"pic-00{number}" for number in range(1, 6)]
    said = look_again(bare, *given)

    left = [code for code in given if code not in waiting(bare)]
    assert len(waiting(bare)) == len(viewer.handed) == looks.in_a_call == 5 - len(left)
    again = f"look-again {' '.join(map(an_id, left))} {DECIDED}"
    assert again in said

    viewer.answer = finished()
    look_again(bare, *left)
    assert list(waiting(bare)) == given


def test_it_refuses_where_git_would_take_in_what_waits(here: World, viewer: Viewer) -> None:
    subprocess.run(["git", "init", "-q"], cwd=here.root, check=True)
    done = here.run("research_look_again", an_id(PLAIN), DECIDED)
    assert done.code == 1 and "does not leave" in done.err
    assert viewer.handed == []


# --- what waits, on the page and in show ----------------------------------------------------------


def test_the_page_tells_what_waits_marked_so_with_its_numbers_and_what_the_report_still_says(
    here: World,
) -> None:
    look_again(here, PLAIN, UNSEEN)
    root = markup_of(here)
    cards, tops = articles(root), small(root)
    for code in (PLAIN, UNSEEN):
        assert MARK in cards[code].words and MARK in tops[code].words
        assert [tag.words for tag in beside_the_picture(cards[code])] == ["1"]
        [line] = lines_of(cards[code]).values()
        assert line.words.startswith("1")
    assert SEEN["title"] in tops[PLAIN].words
    assert told(cards[PLAIN])["The report still says of it"].endswith("side 2.")
    assert "nobody looked" in told(cards[UNSEEN])["The report still says of it"]
    assert "Nobody looked" not in tops[UNSEEN].words
    assert MARK not in cards[OTHER].words and beside_the_picture(cards[OTHER]) == []


def test_show_tells_what_waits_with_the_pages_numbers(here: World) -> None:
    look_again(here, PLAIN)
    shown = told_in_show(here)
    assert "waits for the person's yes" in shown[PLAIN]
    assert "1 Brewing lever" in shown[PLAIN] and SEEN["title"] in shown[PLAIN]
    assert shown[PLAIN].startswith(f"002  {SEEN['short-name']}\n")
    assert "waits for the person's yes" not in shown[OTHER]


def test_a_sketcher_is_given_what_the_record_says_and_what_waits_is_no_longer_told(
    here: World,
) -> None:
    look_again(here, PLAIN)
    assert list(waiting(here)) == [PLAIN]
    names_a_picture(here, PLAIN)
    request = f"{PRODUCT}--rq-001-the-machine"
    ok(here, "sketch_request_record_start", request, "--sketcher", "product-sketcher", DECIDED)
    [given] = here.read(pd.LIB["sketch_start_pictures"].lies_at(request))["field-pictures"]
    assert SEEN["title"] not in str(given)
    assert MARK not in articles(markup_of(here))[PLAIN].words


@pytest.mark.parametrize("held", ["{", '{"version": 2}', '{"version": 1, "descriptions": 3}'])
def test_what_waits_and_cannot_be_read_is_named(here: World, held: str) -> None:
    (here.root / WAITING).write_text(held, encoding="utf-8")
    for command in ("research_show_pictures", "research_take_in_descriptions"):
        done = here.run(command, REPORT)
        assert done.code == 1 and WAITING in done.err
    assert WAITING in ok(here, "show", REPORT)


# --- the second yes -------------------------------------------------------------------------------


def test_the_new_descriptions_take_the_old_ones_place_but_for_those_turned_down(
    here: World,
) -> None:
    look_again(here, PLAIN, UNSEEN, OTHER)
    record, report = recorded(here), in_the_report(here)
    assert OTHER in take_over(here, "--leave-out", OTHER)

    for code in (PLAIN, UNSEEN):
        new = {"description": SEEN, "second-look": YES}
        old = {key: held for key, held in record[code].items() if key != "not-looked-at"}
        assert recorded(here)[code] == {**old, **new}
        new = {"description": SEEN["visible"], "second-look": YES}
        old = {key: held for key, held in report[code].items() if key != "not-looked-at"}
        assert in_the_report(here)[code] == {**old, **new}
    kept = {code for code in record if code not in (PLAIN, UNSEEN)}
    assert all(recorded(here)[code] == record[code] for code in kept)
    assert all(in_the_report(here)[code] == report[code] for code in kept)

    copy = (here.root / COPY).read_text(encoding="utf-8")
    taken = f"An agent saw: {SEEN['visible']} (a second look, taken in by {PERSON} on {LATER})"
    assert copy.count(taken) == 2
    assert not (here.root / WAITING).exists()
    assert check_findings(here) == []

    cards = articles(markup_of(here))
    assert MARK not in cards[PLAIN].words and SEEN["title"] in cards[PLAIN].words
    assert told(cards[PLAIN])["Its description is a second look's"].endswith(LATER.isoformat())
    assert "nobody looked" not in told_in_show(here)[UNSEEN]
    assert "not looked at" not in ok(here, "status")
    done = here.run("research_look_again", an_id(PLAIN), DECIDED)
    assert done.code == 1 and "second time" in done.err


def test_nothing_is_taken_in_without_the_persons_yes(here: World) -> None:
    look_again(here, PLAIN, OTHER)
    before = snapshot(here.root)
    given = ("research_take_in_descriptions", REPORT, "--leave-out", OTHER)
    asked = here.run(*given)
    assert asked.code == 3 and PLAIN in asked.out and OTHER in asked.out
    refused = here.run(*given, terminal=True, answers=[False])
    assert refused.code == 1
    assert snapshot(here.root) == before


def test_turning_all_down_changes_nothing_of_the_project(here: World) -> None:
    look_again(here, PLAIN)
    before = of_the_project(here)
    take_over(here, "--leave-out", PLAIN)
    assert of_the_project(here) == before and waiting(here) == {}
    assert "nothing changed" in take_over(here)


@pytest.mark.parametrize("against", [removed, named_by_a_request], ids=lambda each: each.__name__)
def test_one_that_may_no_longer_be_taken_in_keeps_the_old_and_is_named_with_why(
    here: World, against: Any
) -> None:
    look_again(here, PLAIN, OTHER)
    against(here)
    before = recorded(here)[PLAIN]
    said = take_over(here)
    assert AGAINST[against] in said
    assert recorded(here)[PLAIN] == before
    assert recorded(here)[OTHER]["description"] == SEEN and waiting(here) == {}


def test_a_picture_nothing_waits_for_cannot_be_left_out(here: World) -> None:
    look_again(here, PLAIN)
    before = snapshot(here.root)
    for code in (OTHER, "pic-099"):
        done = here.run("research_take_in_descriptions", REPORT, "--leave-out", code, DECIDED)
        assert done.code == 1 and code in done.err
    assert snapshot(here.root) == before
