"""product-development's pictures in the project (DEC-010 points 6 and 7): the person's word whether
others can read it (`record-visibility`); their second yes, which takes a report's pictures in, all
or none (`research take-in-pictures`); an owner or a licence they state (`research state-rights`);
a picture removed (`research remove-pictures`); what the check finds of those that stand there; and
what `show` and `status` say of them. The pictures' files hold words and no picture, so a command
that opened one as a picture would fail here."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests import product_development_world as pd
from tests.in_process import route_pkit
from tests.product_development_viewer import (
    EXPLORATION,
    FOLDER,
    PART,
    PICTURES,
    PRODUCT,
    REPORT,
    Viewer,
    allowed,
    document,
    kept_files,
)
from tests.product_development_world import (
    CONFIG,
    DECIDED,
    OTHER,
    PERSON,
    World,
    check_findings,
    ok,
    snapshot,
    write,
)
from tests.test_product_development_report_pictures import picture

RECORD = f"{FOLDER}/notes/{REPORT}.pictures.yaml"
IN_PROJECT = f"{FOLDER}/notes/{REPORT}.pictures"
COPY = f"{FOLDER}/notes/{REPORT}.md"
ALL = ["pic-001", "pic-002", "pic-003", "pic-004"]
DAY = pd.DAY.isoformat()
LATER = pd.LATER.isoformat()
WAITS = f"the pictures of {REPORT} wait for your yes"


@pd.set_up_once
def with_a_report(here: World) -> None:
    """A report that keeps four pictures. No licence is known of any but the first, whose page's
    text names one."""
    allowed(here, 4)
    part = pd.LIB["part_pictures"].PartPictures(here.root, EXPLORATION, PART)
    pictures = {code: picture(int(code[-1])) for code in ALL}
    part.write(pd.LIB["part_pictures"].Ledger(pages=4, looks=4, last=4, pictures=pictures))
    for code in ALL:
        (part.folder / f"{code}.png").write_bytes(image(code))
    named: list[dict[str, Any]] = [{"code": code} for code in ALL]
    named[0]["licence"] = "CC BY 4.0"
    given = document(
        here,
        "report.yaml",
        question="How was the lever worked?",
        researcher="product-researcher",
        part=PART,
        findings="The lever was pulled down and let rise.\n",
        pictures=named,
    )
    ok(here, "research_add", EXPLORATION, "--from", given)


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    made = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    with_a_report(made)
    return made


@pytest.fixture
def private(here: World) -> World:
    ok(here, "record_visibility", "private", DECIDED)
    return here


@pytest.fixture
def public(here: World) -> World:
    ok(here, "record_visibility", "public", DECIDED)
    return here


def image(code: str) -> bytes:
    return f"picture {int(code[-1])}".encode()


def take_in(here: World, *more: str) -> str:
    return ok(here, "research_take_in_pictures", REPORT, *more, DECIDED)


def state(here: World, code: str, *said: str) -> str:
    return ok(here, "research_state_rights", REPORT, "--picture", code, *said, DECIDED)


def remove(here: World, *codes: str) -> str:
    named = [word for code in codes for word in ("--picture", code)]
    return ok(here, "research_remove_pictures", REPORT, *named, DECIDED)


def in_project(here: World) -> dict[str, bytes]:
    """The files of the report's pictures in the project, by their names."""
    return {path.name: path.read_bytes() for path in (here.root / IN_PROJECT).glob("*")}


def recorded(here: World) -> dict[str, dict[str, Any]]:
    """What the record holds of each picture, by its code."""
    return {each["id"].rpartition("--")[2]: each for each in here.read(RECORD)["pictures"]}


def refused(here: World, command: str, *argv: str) -> str:
    """Run a command that must be refused with nothing written, and return why."""
    before = snapshot(here.root)
    done = here.run(command, *argv, DECIDED)
    assert done.code == 1, done.out
    assert snapshot(here.root) == before
    return done.err


def errors(here: World) -> list[tuple[str, str]]:
    return [
        (each.label, each.location)
        for each in pd.LIB["checks"].check(here.root).findings
        if each.severity == "error"
    ]


# --- whether others can read the project ------------------------------------------------------


def test_nothing_goes_in_before_the_person_said_whether_others_can_read_the_project(
    here: World,
) -> None:
    said = refused(here, "research_take_in_pictures", REPORT)
    assert "pkit product record-visibility" in said


@pytest.mark.parametrize("answer", ["public", "private"])
def test_who_can_read_the_project_is_recorded_with_who_said_so_and_when(
    here: World, answer: str
) -> None:
    location = here.read(CONFIG)["location"]
    ok(here, "record_visibility", answer, DECIDED)
    held = here.read(CONFIG)
    assert held["visibility"] == {"state": answer, "by": PERSON, "on": DAY}
    assert held["location"] == location
    assert "nothing changed" in ok(here, "record_visibility", answer, DECIDED)


@pytest.mark.parametrize(
    ("command", "argv"),
    [
        ("record_visibility", ["public"]),
        ("research_take_in_pictures", [REPORT]),
        ("research_state_rights", [REPORT, "--picture", "pic-001", "--licence", "CC0"]),
        ("research_remove_pictures", [REPORT, "--picture", "pic-001"]),
    ],
)
def test_each_is_the_persons_word_and_without_it_nothing_is_written(
    private: World, command: str, argv: list[str]
) -> None:
    before = snapshot(private.root)
    assert private.run(command, *argv).code == 3
    asked = private.run(command, *argv, terminal=True, answers=[False])
    assert (asked.code, len(asked.asked)) == (1, 1)
    assert snapshot(private.root) == before


def test_to_public_is_refused_while_a_picture_not_stated_open_stands_and_names_each(
    private: World,
) -> None:
    take_in(private, "--leave-out", "pic-002")
    state(private, "pic-003", "--licence", "CC0")
    said = refused(private, "record_visibility", "public")
    assert [code for code in ALL if f"{IN_PROJECT}/{code}.png" in said] == ["pic-001", "pic-004"]
    assert "History keeps what was committed" in said
    state(private, "pic-001", "--licence", "public domain")
    remove(private, "pic-004")
    assert "History keeps what was committed" in ok(private, "record_visibility", "public", DECIDED)
    assert check_findings(private) == []


def test_to_public_is_refused_while_a_file_no_record_places_lies_among_the_pictures(
    private: World,
) -> None:
    take_in(private)
    remove(private, *ALL)
    (private.root / IN_PROJECT / "other.jpg").write_bytes(b"a picture")
    assert f"{IN_PROJECT}/other.jpg" in refused(private, "record_visibility", "public")


# --- taken into the project -------------------------------------------------------------------


def test_in_a_private_project_each_picture_not_left_out_goes_in_with_its_licence_known_or_not(
    private: World,
) -> None:
    told = take_in(private, "--leave-out", "pic-002")
    going = [code for code in ALL if code != "pic-002"]
    assert in_project(private) == {f"{code}.png": image(code) for code in going}
    held = recorded(private)
    assert [code for code in ALL if held[code]["in-project"]] == going
    [given] = private.read(RECORD)["given"]
    assert given == {"by": PERSON, "on": DAY, "pictures": going}
    assert "nobody but those who work on this project can read it" in told
    assert "`pic-002`, since you leave it out" in told
    assert kept_files(private) == [f"{code}.png" for code in ALL]
    assert check_findings(private) == []


def test_a_commit_of_the_project_would_hold_those_that_went_in_and_no_other(
    private: World,
) -> None:
    def git(*words: str) -> str:
        done = subprocess.run(
            ["git", *words], cwd=private.root, capture_output=True, text=True, check=True
        )
        return done.stdout

    git("init", "--quiet")
    (private.root / ".gitignore").write_text(".agent-workspace/\n")
    assert "pic-" not in git("status", "--short", "--untracked-files=all")
    take_in(private, "--leave-out", "pic-002")
    held = git("status", "--short", "--untracked-files=all")
    assert [code for code in ALL if f"{code}.png" in held] == ["pic-001", "pic-003", "pic-004"]
    assert check_findings(private) == []


def test_the_question_names_what_goes_in_and_of_which_no_licence_is_known(private: World) -> None:
    [asked] = private.run("research_take_in_pictures", REPORT, terminal=True, answers=[True]).asked
    assert "Take `pic-001`, `pic-002`, `pic-003`, `pic-004`" in asked
    assert "No licence is known of `pic-002`, `pic-003`, `pic-004`" in asked
    assert "no legal advice" in asked
    assert sorted(in_project(private)) == [f"{code}.png" for code in ALL]


@pytest.mark.parametrize(
    ("said", "goes", "why"),
    [
        ([], False, "you stated no licence"),
        (["--owner", "A. Baker"], False, "you stated no licence"),
        (["--licence", "CC0"], True, ""),
        (["--licence", "Public  Domain"], True, ""),
        (["--licence", "cc-by-sa-4.0", "--owner", "A. Baker"], True, ""),
        (["--licence", "CC BY", "--owner", "A. Baker"], True, ""),
        (["--licence", "CC BY 4.0"], False, "asks for the owner's name"),
        (["--licence", "CC BY-SA"], False, "asks for the owner's name"),
        (["--licence", "CC BY-NC 4.0", "--owner", "A. Baker"], False, "none of the open ones"),
        (["--licence", "not CC0", "--owner", "A. Baker"], False, "none of the open ones"),
    ],
)
def test_in_a_public_project_only_what_the_person_stated_open_goes_in(
    public: World, said: list[str], goes: bool, why: str
) -> None:
    """The first picture's page names a licence and its file an owner: neither is the person's
    word."""
    if said:
        stated = state(public, "pic-001", *said)
        assert ("may not stand" in stated) is not goes
    told = take_in(public)
    assert list(in_project(public)) == (["pic-001.png"] if goes else [])
    assert "others can read this project" in told
    assert why in told
    assert check_findings(public) == []


def test_a_yes_that_takes_none_in_is_recorded_and_the_pictures_wait_no_longer(
    public: World,
) -> None:
    assert WAITS in ok(public, "status")
    take_in(public)
    assert public.read(RECORD)["given"] == [{"by": PERSON, "on": DAY, "pictures": []}]
    assert WAITS not in ok(public, "status")


def test_a_later_yes_takes_in_what_became_open_and_keeps_the_first(public: World) -> None:
    take_in(public)
    state(public, "pic-003", "--licence", "CC0")
    done = public.run("research_take_in_pictures", REPORT, DECIDED, who=OTHER, on=pd.LATER)
    assert done.code == 0, done.err
    assert public.read(RECORD)["given"] == [
        {"by": PERSON, "on": DAY, "pictures": []},
        {"by": OTHER, "on": LATER, "pictures": ["pic-003"]},
    ]
    before = snapshot(public.root)
    assert "nothing changed" in take_in(public)
    assert snapshot(public.root) == before


@pytest.mark.parametrize("change", ["gone", "changed"])
def test_one_whose_file_is_not_as_the_look_kept_it_stops_them_all(
    private: World, change: str
) -> None:
    file = private.root / PICTURES / "pic-003.png"
    if change == "gone":
        file.unlink()
    else:
        file.write_bytes(b"another picture")
    assert "`pic-003`" in refused(private, "research_take_in_pictures", REPORT)
    take_in(private, "--leave-out", "pic-003")
    assert "pic-003.png" not in in_project(private)


def test_a_write_that_fails_part_way_leaves_nothing_of_it(
    private: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    writes = pd.LIB["writes"]
    whole = writes.write_whole

    def failing(path: Path, data: bytes) -> None:
        if path.name.startswith("pic-004"):
            raise OSError("the disk is full")
        whole(path, data)

    monkeypatch.setattr(writes, "write_whole", failing)
    assert "the disk is full" in refused(private, "research_take_in_pictures", REPORT)
    assert not (private.root / IN_PROJECT).exists()


@pytest.mark.parametrize(
    ("command", "argv", "said"),
    [
        ("research_take_in_pictures", [REPORT, "--leave-out", "pic-009"], "keeps no picture"),
        ("research_take_in_pictures", [REPORT, "--leave-out", "pic-001"], "in the project already"),
        ("research_take_in_pictures", [f"{EXPLORATION}--02-sold"], "holds no report"),
        ("research_state_rights", [REPORT, "--picture", "pic-001"], "--licence"),
        ("research_state_rights", [REPORT, "--picture", "pic-001", "--owner", " "], "--owner"),
        ("research_remove_pictures", [REPORT, "--picture", "../pic-001"], "keeps no picture"),
    ],
)
def test_what_names_nothing_to_act_on_is_refused(
    private: World, command: str, argv: list[str], said: str
) -> None:
    take_in(private)
    assert said in refused(private, command, *argv)


def of_kind(here: World, code: str, kind: object) -> None:
    """Have the record say that the file of the picture `code` is of the kind `kind`."""
    record = here.read(RECORD)
    record["pictures"][ALL.index(code)]["file"]["kind"] = kind
    write(here.root, RECORD, record)


@pytest.mark.parametrize("kind", ["gif", ["png"], {"png": "png"}])
@pytest.mark.parametrize(
    ("command", "argv"),
    [
        ("research_take_in_pictures", [REPORT]),
        ("research_state_rights", [REPORT, "--picture", "pic-001", "--licence", "CC0"]),
        ("research_remove_pictures", [REPORT, "--picture", "pic-001"]),
    ],
)
def test_a_file_of_a_kind_the_look_never_keeps_is_refused(
    private: World, command: str, argv: list[str], kind: object
) -> None:
    of_kind(private, "pic-002", kind)
    assert f"`{RECORD}` is not of its schema's shape" in refused(private, command, *argv)


# --- an owner or a licence the person states --------------------------------------------------


def test_what_the_person_states_stands_first_and_replaces_what_they_said_before(
    here: World,
) -> None:
    state(here, "pic-001", "--licence", "All rights reserved", "--owner", "The City Museum")
    state(here, "pic-001", "--licence", "cc by-sa 4.0")
    word = {"from": "person", "by": PERSON, "on": DAY}
    assert recorded(here)["pic-001"]["rights"] == {
        "owner": [{"name": "The City Museum", **word}, {"name": "A. Baker", "from": "file"}],
        "licence": [{"name": "CC BY-SA 4.0", **word}, {"name": "CC BY 4.0", "from": "page"}],
    }
    assert check_findings(here) == []


def test_a_statement_that_closes_a_picture_in_a_public_project_is_refused(public: World) -> None:
    state(public, "pic-001", "--licence", "CC0")
    take_in(public)
    argv = (REPORT, "--picture", "pic-001", "--licence", "all rights reserved")
    assert f"{IN_PROJECT}/pic-001.png" in refused(public, "research_state_rights", *argv)


# --- removed ----------------------------------------------------------------------------------


def test_a_picture_is_removed_from_the_project_and_from_this_computer(private: World) -> None:
    take_in(private)
    page = private.root / PICTURES / f"{REPORT}.html"
    page.write_text("a page that holds the pictures")
    before = recorded(private)["pic-002"]
    told = remove(private, "pic-002")
    assert "History keeps what was committed" in told
    left = [f"{code}.png" for code in ALL if code != "pic-002"]
    assert (sorted(in_project(private)), kept_files(private)) == (left, left)
    assert not page.exists()
    after = recorded(private)["pic-002"]
    assert after.pop("removed") == {"by": PERSON, "on": DAY}
    assert after == {**before, "in-project": False}
    assert check_findings(private) == []


def test_a_removed_picture_never_goes_in_again_and_a_file_of_it_that_came_back_is_taken_away(
    private: World,
) -> None:
    remove(private, "pic-002")
    take_in(private)
    assert "pic-002.png" not in in_project(private)
    assert "was removed" in refused(
        private, "research_state_rights", REPORT, "--picture", "pic-002", "--licence", "CC0"
    )
    assert "nothing changed" in remove(private, "pic-002")
    back = private.root / IN_PROJECT / "pic-002.png"
    back.write_bytes(image("pic-002"))
    assert errors(private) == [("picture", f"{IN_PROJECT}/pic-002.png")]
    remove(private, "pic-002")
    assert not back.exists()


# --- the report's Markdown copy ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("command", "more"),
    [
        ("research_take_in_pictures", []),
        ("research_state_rights", ["--picture", "pic-001", "--licence", "CC0"]),
        ("research_remove_pictures", ["--picture", "pic-001"]),
    ],
)
def test_each_writes_the_reports_copy_again_where_an_earlier_version_wrote_it(
    private: World, command: str, more: list[str]
) -> None:
    copy = private.root / COPY
    current = copy.read_text(encoding="utf-8")
    copy.write_text(f"{current}As an earlier version of the capability said it.\n")
    assert check_findings(private) == [("copy", COPY)]
    assert COPY in ok(private, command, REPORT, *more, DECIDED)
    assert copy.read_text(encoding="utf-8") == current
    assert check_findings(private) == []


# --- the check --------------------------------------------------------------------------------


def test_a_file_its_record_does_not_place_or_that_differs_is_an_error(private: World) -> None:
    take_in(private, "--leave-out", "pic-002")
    folder = private.root / IN_PROJECT
    (folder / "pic-001.png").write_bytes(b"another picture")
    (folder / "pic-002.png").write_bytes(image("pic-002"))
    (folder / "notes.txt").write_text("a file of another kind")
    assert errors(private) == [
        ("picture", f"{IN_PROJECT}/notes.txt"),
        ("picture", f"{IN_PROJECT}/pic-001.png"),
        ("picture", f"{IN_PROJECT}/pic-002.png"),
    ]


def test_pictures_whose_record_is_gone_are_errors(private: World) -> None:
    take_in(private, "--leave-out", "pic-002", "--leave-out", "pic-003", "--leave-out", "pic-004")
    (private.root / RECORD).unlink()
    assert ("picture", f"{IN_PROJECT}/pic-001.png") in errors(private)


@pytest.mark.parametrize("visibility", [None, "public"])
def test_a_picture_that_stands_against_the_rule_is_an_error(
    private: World, visibility: str | None
) -> None:
    take_in(private, "--leave-out", "pic-003", "--leave-out", "pic-004")
    state(private, "pic-002", "--licence", "CC0")
    held = private.read(CONFIG)
    if visibility is None:
        del held["visibility"]
    else:
        held["visibility"]["state"] = visibility
    write(private.root, CONFIG, held)
    at = IN_PROJECT if visibility is None else f"{IN_PROJECT}/pic-001.png"
    assert errors(private) == [("rights", at)]


@pytest.mark.parametrize("kind", ["gif", ["png"], {"png": "png"}])
def test_a_picture_whose_files_kind_cannot_be_read_stands_nowhere(
    private: World, kind: object
) -> None:
    take_in(private)
    of_kind(private, "pic-002", kind)
    assert ("picture", f"{IN_PROJECT}/pic-002.png") in errors(private)
    said = refused(private, "record_visibility", "public")
    assert f"{IN_PROJECT}/pic-002.png: no record places it there" in said


def test_a_picture_the_project_lacks_is_a_warning(private: World) -> None:
    take_in(private)
    (private.root / IN_PROJECT / "pic-002.png").unlink()
    assert errors(private) == []
    assert check_findings(private) == [("picture", f"{RECORD}#/pictures/1")]


def test_a_visibility_that_is_no_answer_is_an_error_and_never_read_as_one(private: World) -> None:
    write(private.root, CONFIG, {**private.read(CONFIG), "visibility": "private"})
    assert errors(private) == [("config", CONFIG)]
    assert "record-visibility" in refused(private, "research_take_in_pictures", REPORT)


# --- told --------------------------------------------------------------------------------------


def test_until_the_yes_the_project_holds_no_picture_and_status_says_what_waits(
    private: World,
) -> None:
    assert not (private.root / IN_PROJECT).exists()
    assert not any(each["in-project"] for each in recorded(private).values())
    assert WAITS in ok(private, "status")
    assert "none yet on your yes" in ok(private, "show", REPORT)
    take_in(private, "--leave-out", "pic-002")
    remove(private, "pic-003")
    assert WAITS not in ok(private, "status")
    told = ok(private, "show", REPORT)
    assert f"pic-001  in the project, on the yes of {PERSON}, {DAY}" in told
    assert "pic-002  not in the project, on the computer its research ran on" in told
    assert f"pic-003  removed by {PERSON}, {DAY}" in told


def test_a_location_not_recorded_yet_that_holds_pictures_takes_a_write(private: World) -> None:
    take_in(private)
    held = private.read(CONFIG)
    del held["location"]
    write(private.root, CONFIG, held)
    ok(private, "new_product", f"{PRODUCT}-two")
    assert private.read(CONFIG)["location"] == pd.LOCATION
