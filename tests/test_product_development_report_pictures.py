"""product-development's save of a report's pictures (`pkit product research add`, DEC-010 points 1,
2 and 7): a picture named by its code alone, everything else about it taken from what the look kept;
the record beside the report, the evidence record of its page, the files of the others gone, what
was not found kept; each refusal, writing nothing; and `show`, the Markdown copy and the check
reading them. What the look kept is laid down as the look leaves it, so no page is asked here."""

from __future__ import annotations

import hashlib
import json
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
    REPORT,
    SEEN,
    Viewer,
    allowed,
    document,
    kept_files,
    ledger,
)
from tests.product_development_world import World, check_findings, ok, write

REPORT_FILE = f"{FOLDER}/notes/{REPORT}.yaml"
REPORT_COPY = f"{FOLDER}/notes/{REPORT}.md"
RECORD = f"{FOLDER}/notes/{REPORT}.pictures.yaml"
EVIDENCE = f"{FOLDER}/evidence.yaml"
READ = "read from the page's markup by the capability's command"
PAGE = "https://cafe.example/machines/old.html"
NOT_FOUND = "a close picture of the steam tap"

UNSEEN = {"why": "no-run", "words": "no run could start to look at it"}


def picture(number: int, page: str = PAGE, **changed: Any) -> dict[str, Any]:
    """A picture as the look keeps it."""
    image = f"picture {number}".encode()
    return {
        "page": {"address": page, "title": "Old machines"},
        "address": f"https://files.example/{number}.png",
        "caption": f"The lever, from side {number}",
        "looked-for": "the brewing lever",
        "fetched-at": "2026-12-11T09:00:00+01:00",
        "file": {
            "kind": "png",
            "width": 60,
            "height": 40,
            "sha256": hashlib.sha256(image).hexdigest(),
        },
        "rights": {"owner": [{"name": "A. Baker", "from": "file"}], "licence": []},
        "description": SEEN,
        **changed,
    }


@pd.set_up_once
def looked(here: World) -> None:
    """The part may keep two pictures, and its looks kept three."""
    allowed(here)
    part = pd.LIB["part_pictures"].PartPictures(here.root, EXPLORATION, PART)
    unseen = picture(3, "https://cafe.example/taps.html")
    del unseen["description"]
    held = {
        "pic-001": picture(1),
        "pic-002": picture(2),
        "pic-004": {**unseen, "not-looked-at": {**UNSEEN, "told": "no harness in /home/someone"}},
    }
    part.write(pd.LIB["part_pictures"].Ledger(pages=3, looks=4, last=4, pictures=held))
    for code, number in (("pic-001", 1), ("pic-002", 2), ("pic-004", 3), ("pic-003", 9)):
        (part.folder / f"{code}.png").write_bytes(f"picture {number}".encode())


@pytest.fixture
def here(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> World:
    monkeypatch.setattr(pd.LIB["redrawing"], "INSTALL", ("true",))
    root = pd.project(tmp_path / "repo")
    monkeypatch.chdir(root)
    made = World(root, route_pkit(monkeypatch, pd.LIB["backbone"], Viewer()))
    looked(made)
    return made


def report(here: World, *pictures: dict[str, Any], **changed: Any) -> pd.Run:
    """Save a report that keeps `pictures`."""
    keys: dict[str, Any] = {
        "question": "How was the lever worked?",
        "researcher": "product-researcher",
        "part": PART,
        "findings": "The lever was pulled down and let rise.\n",
        "pictures": list(pictures),
        **changed,
    }
    return here.run("research_add", EXPLORATION, "--from", document(here, "report.yaml", **keys))


def saved(here: World, *pictures: dict[str, Any], **changed: Any) -> str:
    done = report(here, *pictures, **changed)
    assert done.code == 0, done.err
    return done.out


# --- saved ------------------------------------------------------------------------------------


def test_a_picture_named_by_its_code_is_recorded_from_what_the_look_kept(here: World) -> None:
    saved(here, {"code": "pic-002"})
    [entry] = here.read(REPORT_FILE)["pictures"]
    [page] = here.read(EVIDENCE)["records"]
    assert entry == {
        "code": "pic-002",
        "page": page["id"],
        "address": "https://files.example/2.png",
        "caption": "The lever, from side 2",
        "note": READ,
        "description": SEEN["visible"],
    }
    record = here.read(RECORD)
    assert record["report"] == f"[research-note:{REPORT}]"
    [held] = record["pictures"]
    kept = json.loads(json.dumps(held, default=str))
    assert (kept.pop("id"), kept.pop("in-project")) == (f"{REPORT}--pic-002", False)
    del kept["fetched-at"]
    expected = picture(2)
    del expected["fetched-at"]
    assert kept == expected


def test_each_page_has_one_evidence_record_marked_as_read_from_its_markup(here: World) -> None:
    saved(here, {"code": "pic-001"}, {"code": "pic-002"})
    [page] = here.read(EVIDENCE)["records"]
    assert (page["source_url"], page["title"], str(page["fetched_at"])) == (
        PAGE,
        "Old machines",
        "2026-12-11",
    )
    assert page["excerpt"].split("\n") == ["The lever, from side 1", "The lever, from side 2"]
    assert page["note"] == READ


def test_the_files_of_the_others_are_removed(here: World) -> None:
    assert "it does not keep: 3." in saved(here, {"code": "pic-002"})
    assert kept_files(here) == ["pic-002.png"]
    assert list(ledger(here)["pictures"]) == ["pic-002"]


def test_a_report_that_keeps_none_removes_them_all_and_says_what_was_not_found(
    here: World,
) -> None:
    saved(here, not_found=[NOT_FOUND])
    assert kept_files(here) == []
    assert not (here.root / RECORD).exists()
    assert here.read(REPORT_FILE)["not-found"] == [NOT_FOUND]
    assert f"  {NOT_FOUND}\n" in ok(here, "show", REPORT)
    assert f"- {NOT_FOUND}\n" in (here.root / REPORT_COPY).read_text(encoding="utf-8")


def test_a_picture_nobody_looked_at_may_be_kept_and_says_so(here: World) -> None:
    saved(here, {"code": "pic-004"})
    [entry] = here.read(REPORT_FILE)["pictures"]
    assert (entry["not-looked-at"], "description" in entry) == (UNSEEN["words"], False)
    assert here.read(RECORD)["pictures"][0]["not-looked-at"] == UNSEEN
    assert f"nobody looked at it: {UNSEEN['words']}" in ok(here, "show", REPORT)


def test_rights_the_pages_text_names_stand_before_the_files_with_where_they_came_from(
    here: World,
) -> None:
    saved(here, {"code": "pic-001", "owner": "The City Museum", "licence": "CC BY 4.0"})
    assert here.read(RECORD)["pictures"][0]["rights"] == {
        "owner": [
            {"name": "The City Museum", "from": "page"},
            {"name": "A. Baker", "from": "file"},
        ],
        "licence": [{"name": "CC BY 4.0", "from": "page"}],
    }
    [entry] = here.read(REPORT_FILE)["pictures"]
    assert entry["rights-note"] == "named by the page's text, as the fetching tool gave it"


def test_a_document_sent_again_writes_nothing_twice(here: World) -> None:
    saved(here, {"code": "pic-002"})
    before = {rel: here.root.joinpath(rel).read_bytes() for rel in (REPORT_FILE, RECORD, EVIDENCE)}
    assert "is saved already" in saved(here, {"code": "pic-002"})
    assert before == {rel: here.root.joinpath(rel).read_bytes() for rel in before}
    assert kept_files(here) == ["pic-002.png"]


def test_a_picture_may_still_be_linked_beside_those_the_look_kept(here: World) -> None:
    linked = {"page": "museum-page", "caption": "A lever machine on a counter"}
    source = {
        "id": "museum-page",
        "source_url": "https://museum.example/levers",
        "fetched_at": "2026-12-10",
        "excerpt": "A lever machine on a counter.\n",
    }
    saved(here, linked, {"code": "pic-001"}, records=[source])
    first, second = here.read(REPORT_FILE)["pictures"]
    assert "code" not in first and "fetching tool" in first["note"]
    assert (second["code"], second["note"]) == ("pic-001", READ)
    assert len(here.read(RECORD)["pictures"]) == 1
    told = ok(here, "show", REPORT)
    assert told.index("linked by its page") < told.index("pictures the report keeps")
    copy = (here.root / REPORT_COPY).read_text(encoding="utf-8")
    assert "`pic-001`" in copy and f"An agent saw: {SEEN['visible']}" in copy


@pytest.mark.parametrize("cut_short", [False, True], ids=["saved whole", "cut short"])
def test_a_second_report_on_the_part_takes_nothing_from_the_first(
    here: World, cut_short: bool
) -> None:
    saved(here, {"code": "pic-001"}, {"code": "pic-002"})
    if cut_short:  # after the report was written, and before its pictures were marked as its
        part = pd.LIB["part_pictures"].PartPictures(here.root, EXPLORATION, PART)
        held = part.read()
        held.report = None
        part.write(held)
    before, files = ledger(here), kept_files(here)
    second = {"findings": "It was let rise slowly.\n"}
    done = report(here, {"code": "pic-001"}, **second)
    assert (done.code, done.err.count(f"`{REPORT}`")) == (1, 1)
    assert "02-lever-machines" not in str(pd.snapshot(here.root / FOLDER))
    assert "Removed each picture's file" not in saved(here, **second)
    assert (ledger(here), kept_files(here)) == (before, files)
    assert check_findings(here) == []


# --- refused ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("pictures", "said"),
    [
        ([{"code": "pic-003"}], "kept a picture `pic-003`"),
        ([{"code": "pic-009"}], "kept a picture `pic-009`"),
        ([{"code": "../pic-001"}], "names no picture the look kept"),
        ([{"code": "pic-001"}, {"code": "pic-001"}], "one picture twice"),
        ([{"code": "pic-001"}, {"code": "pic-002"}, {"code": "pic-004"}], "lets this part keep 2"),
        ([{"code": "pic-001", "caption": "The finest lever"}], "holds `caption`"),
        ([{"code": "pic-001", "description": "The finest lever"}], "holds `description`"),
    ],
)
def test_a_picture_the_look_did_not_keep_so_is_refused(
    here: World, pictures: list[dict[str, Any]], said: str
) -> None:
    before = pd.snapshot(here.root)
    done = report(here, *pictures)
    assert done.code == 1
    assert said in done.err
    after = pd.snapshot(here.root)
    after.pop(".agent-workspace/product-development/research/report.yaml")
    assert after == before


def test_a_file_changed_since_the_look_is_refused(here: World) -> None:
    (here.root / PICTURES / "pic-001.png").write_bytes(b"another picture")
    done = report(here, {"code": "pic-001"})
    assert (done.code, (here.root / REPORT_FILE).exists()) == (1, False)
    assert "gone or was changed" in done.err


def test_a_ledger_that_cannot_be_read_is_never_taken_for_an_empty_one(here: World) -> None:
    (here.root / PICTURES / "ledger.json").write_text("{}")
    done = report(here, {"code": "pic-001"})
    assert done.code == 1
    assert "cannot be read" in done.err


# --- the check --------------------------------------------------------------------------------


def test_a_saved_report_with_pictures_is_clean(here: World) -> None:
    saved(here, {"code": "pic-001"}, {"code": "pic-004"}, not_found=[NOT_FOUND])
    assert check_findings(here) == []


def test_pictures_and_a_yes_that_belong_to_nothing_are_errors(here: World) -> None:
    saved(here, {"code": "pic-001"})
    (here.root / REPORT_FILE).unlink()
    (here.root / FOLDER / f"{EXPLORATION}.yaml").unlink()
    found = check_findings(here)
    assert ("serves", f"{RECORD}#/report") in found
    assert ("serves", f"{FOLDER}/{EXPLORATION}.pictures-yes.yaml#/exploration") in found


def test_a_record_of_pictures_named_for_another_report_is_an_error(here: World) -> None:
    saved(here, {"code": "pic-001"})
    moved = f"{FOLDER}/notes/{EXPLORATION}--02-sold.pictures.yaml"
    (here.root / RECORD).rename(here.root / moved)
    assert ("name", moved) in check_findings(here)


def test_a_yes_in_another_products_folder_is_an_error(here: World) -> None:
    yes = f"{FOLDER}/{EXPLORATION}.pictures-yes.yaml"
    moved = yes.replace("products/cafe/", "products/tea-house/")
    write(here.root, moved, here.read(yes))
    (here.root / yes).unlink()
    assert ("product", moved) in check_findings(here)
