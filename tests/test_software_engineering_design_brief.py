"""The check of a design brief's form (software-engineering DEC-020): `pkit validate` fails a
marked brief that breaks it, through the capability's `briefs` member, and the template and
the example pictures the capability ships hold up under it.

Each test runs `pkit validate --only software-engineering:briefs`, or the command a session
runs by hand, over an adopter whose architecture records hold a brief. The commands the
backbone starts run in this process (`tests.in_process.start_in_process`).
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

import pytest
from click.testing import CliRunner

from project_kit import cli
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.in_process import load, run_main, start_in_process

SE = Path(".pkit/capabilities/software-engineering")
SHIPPED = Path(__file__).resolve().parent.parent / SE / "design-brief"
EXAMPLES = sorted((SHIPPED / "examples").glob("*.svg"))

OVERLAY = ".pkit/agents/project/overlay.yaml"
RECORDS = "docs/architecture/decisions"
BRIEF = f"{RECORDS}/ADR-001-loans.md"
PICTURE = "ADR-001-loans-system.svg"
MEMBER = "software-engineering:briefs"

FIXED_LINE = "Accepted by the person alone ([software-engineering:DEC-020] point 5)."
OWN_PICTURE = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><title>Own</title></svg>\n'

#: What the fixed line and the three counted headings of a brief take of its words.
FIXED_LINE_WORDS = 8
HEADING_WORDS = 3


def words(count: int) -> str:
    return " ".join(["word"] * count)


def record(body: str, *, marker: str = "design-brief: true\n", status: str = "accepted") -> str:
    return (
        "---\nid: ADR-001\ntitle: Loans are kept as plain tables\n"
        f"status: {status}\ndate: 2026-12-01\nauthor: A Person <person@example.com>\n"
        f"{marker}---\n\n{body}"
    )


def brief(
    *,
    opening: str = "A loan service for the readers of one library.",
    picture: str = f"![The service and its records]({PICTURE})",
    fixed_line: str = FIXED_LINE,
    context: str = "Loans are kept on paper.",
    decision: str = "**Loans are rows of a plain table.**",
    rationale: str = "One table is easy to read.",
    implications: str = "None.",
) -> str:
    return (
        f"{opening}\n\n{picture}\n\n{fixed_line}\n\n## Context\n\n{context}\n\n"
        f"## Decision\n\n{decision}\n\n## Rationale\n\n{rationale}\n\n"
        f"## Implications\n\n{implications}\n"
    )


@dataclass(frozen=True)
class Project:
    """An adopter whose overlay names a folder of architecture records."""

    repo: AdopterRepo

    def holds(self, body: str, files: Mapping[str, str] | None = None, /, **front: str) -> None:
        """The brief `body`, its own picture beside it, and any other file."""
        own = {BRIEF: record(body, **front), f"{RECORDS}/{PICTURE}": OWN_PICTURE}
        self.repo.write({**own, **(files or {})})

    def validate(self) -> tuple[int, str]:
        """The exit code of the briefs' member of `pkit validate`, and what it printed on one
        line, since its renderer wraps."""
        result = CliRunner().invoke(cli.main, ["validate", "--only", MEMBER])
        assert result.exception is None or isinstance(result.exception, SystemExit), result.output
        return result.exit_code, " ".join(result.output.split())

    def fails(self, *reasons: str) -> None:
        code, output = self.validate()
        assert code == 1, output
        for reason in reasons:
            assert reason in output

    def passes(self, *said: str) -> None:
        code, output = self.validate()
        assert code == 0, output
        for text in said:
            assert text in output


@pytest.fixture
def project(make_adopter_repo: MakeAdopterRepo, monkeypatch: pytest.MonkeyPatch) -> Project:
    repo = make_adopter_repo(capabilities=("project-management", "software-engineering"))
    repo.write({OVERLAY: f"adr-records:\n  - {RECORDS}/\n"})
    start_in_process(monkeypatch)
    return Project(repo)


# --- what the capability ships ----------------------------------------------------------


def test_a_brief_filled_from_the_template_passes(project: Project) -> None:
    template = (SHIPPED / "template.md").read_text(encoding="utf-8")
    marker = "design-brief: true\n"
    assert template.startswith(f"---\n{marker}---\n")
    _, _, body = template.partition("---\n\n")
    body = re.sub(r"<!--.*?-->", "Some words of the brief's own.", body, flags=re.DOTALL)

    project.holds(body.replace("![](MAIN-PICTURE.svg)", f"![The system]({PICTURE})"))

    project.passes("1 design brief(s) checked")


def test_a_template_nobody_filled_fails_for_each_part_it_still_asks_for(project: Project) -> None:
    template = (SHIPPED / "template.md").read_text(encoding="utf-8")
    _, _, body = template.partition("---\n\n")

    project.holds(body)

    project.fails(
        "the opening says nothing",
        "it lacks the main picture: `MAIN-PICTURE.svg` names a file that is not there",
        *(
            f"its section `## {title}` is empty"
            for title in ("Context", "Decision", "Rationale", "Implications")
        ),
    )


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda path: path.stem)
def test_an_example_picture_stands_on_its_own(example: Path) -> None:
    """A page that shows it loads nothing else for it, and a reader who cannot see it is
    told what it shows."""
    svg = "{http://www.w3.org/2000/svg}"
    root = ET.fromstring(example.read_text(encoding="utf-8"))
    assert root.tag == f"{svg}svg"
    assert len(root.attrib["viewBox"].split()) == 4
    assert (root.findtext(f"{svg}title") or "").strip()
    assert {element.tag for element in root.iter()}.isdisjoint({f"{svg}image", f"{svg}script"})
    assert "@import" not in (root.findtext(f"{svg}style") or "")


def test_two_example_pictures_ship() -> None:
    assert len(EXAMPLES) == 2


# --- each reason it fails for -----------------------------------------------------------


def test_a_brief_over_three_pages_fails_by_the_words_it_is_over(project: Project) -> None:
    """1,900 words: a picture's 200, the fixed line, the headings and the text."""
    text = 1900 - 200 - FIXED_LINE_WORDS - HEADING_WORDS
    project.holds(
        brief(
            opening=words(100), context=words(100), decision=words(text - 300), rationale=words(100)
        )
    )
    project.fails("it is over three pages by 450 word(s): it counts 1,900")


def test_each_picture_counts_as_two_hundred_words(project: Project) -> None:
    text = 1450 - 200 - FIXED_LINE_WORDS - HEADING_WORDS
    parts = {"opening": words(100), "context": words(100), "rationale": words(100)}
    project.holds(brief(decision=words(text - 300), **parts))
    project.passes("1,450 of 1,450 words")

    project.holds(brief(decision=f"{words(text - 300)}\n\n![Steps]({PICTURE})", **parts))
    project.fails("it is over three pages by 200 word(s)")


def test_an_opening_that_fills_more_than_the_first_page_fails(project: Project) -> None:
    project.holds(brief(opening=words(250 - FIXED_LINE_WORDS)))
    project.passes("its opening 250 of 250")

    project.holds(brief(opening=words(251 - FIXED_LINE_WORDS)))
    project.fails("its opening is over the first page by 1 word(s)")


@pytest.mark.parametrize("title", ["Context", "Decision", "Rationale", "Implications"])
def test_a_brief_that_lacks_a_section_fails(project: Project, title: str) -> None:
    project.holds(brief().replace(f"## {title}\n", ""))
    project.fails(f"it lacks the section `## {title}`")


@pytest.mark.parametrize(
    ("body", "reason"),
    [
        (brief(picture=""), "it lacks the main picture, which stands in the opening"),
        (
            brief(picture="", context=f"![The service]({PICTURE})"),
            "it lacks the main picture, which stands in the opening",
        ),
        (
            brief(picture=f"`![The service]({PICTURE})`"),
            "it lacks the main picture, which stands in the opening",
        ),
        (
            brief(picture="![The service](missing.svg)"),
            "it lacks the main picture: `missing.svg` names a file that is not there",
        ),
        (
            brief(picture="![The service](../../../../outside.svg)"),
            "it lacks the main picture: `../../../../outside.svg` names no file in the repository",
        ),
    ],
    ids=["none", "below-the-opening", "quoted", "no-file", "outside-the-repository"],
)
def test_a_brief_that_lacks_the_main_picture_fails(
    project: Project, body: str, reason: str
) -> None:
    project.holds(body)
    project.fails(reason)


@pytest.mark.parametrize("line", ["", f"<!-- {FIXED_LINE} -->", "Accepted by the person."])
def test_a_brief_that_lacks_the_line_keeping_it_for_the_person_fails(
    project: Project, line: str
) -> None:
    project.holds(brief(fixed_line=line))
    project.fails("it lacks the line that keeps its acceptance for the person")


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda path: path.stem)
@pytest.mark.parametrize("line_end", ["\n", "\r\n"], ids=["as-shipped", "other-line-ends"])
def test_a_brief_that_holds_an_example_unchanged_fails(
    project: Project, example: Path, line_end: str
) -> None:
    project.holds(brief(rationale="![Steps](copied.svg)"))
    copied = example.read_text(encoding="utf-8").replace("\n", line_end)
    (project.repo.root / RECORDS / "copied.svg").write_bytes(copied.encode("utf-8"))
    project.fails(f"its picture `copied.svg` is the shipped example `{example.name}`, unchanged")


def test_an_example_redrawn_for_the_brief_passes(project: Project) -> None:
    drawn = EXAMPLES[0].read_text(encoding="utf-8").replace("Loan", "Order")
    project.holds(brief(), {f"{RECORDS}/{PICTURE}": drawn})
    project.passes("1 design brief(s) checked")


# --- what does not count, and which records it reads --------------------------------------


@pytest.mark.parametrize(
    "uncounted",
    [
        f"*Partially superseded by [software-engineering:DEC-001].* {words(300)}",
        f"Loans are short (refinement per [ADR-002] point 1, {words(300)}).",
        f"<!-- {words(300)} -->",
        f'[The library\'s rules](https://example.com/{"a/" * 300} "{words(300)}").',
        f"![{words(300)}]({PICTURE})",
    ],
    ids=["superseded-by", "refinement", "comment", "link-address", "picture-text"],
)
def test_what_a_reader_does_not_read_as_text_takes_none_of_the_words(
    project: Project, uncounted: str
) -> None:
    project.holds(brief(opening=f"A loan service.\n\n{uncounted}"))
    project.passes("1 design brief(s) checked")


def test_the_implications_take_none_of_the_three_pages(project: Project) -> None:
    project.holds(brief(implications=words(3000)))
    project.passes("1 design brief(s) checked")


def test_a_diagram_drawn_from_text_is_a_picture_and_its_source_no_words(project: Project) -> None:
    diagram = f"```mermaid\nflowchart LR\n  {words(300)}\n```"
    project.holds(brief(picture=diagram))
    project.passes("1 picture(s) among them")


@pytest.mark.parametrize(
    "front",
    [{"status": "superseded"}, {"marker": ""}, {"marker": "design-brief: false\n"}],
    ids=["superseded", "unmarked", "marked-as-none"],
)
def test_a_record_that_is_no_brief_in_force_is_not_checked(
    project: Project, front: Mapping[str, str]
) -> None:
    project.holds("Nothing of a brief's form.\n", **front)
    project.passes("0 design brief(s) checked")


def test_a_mark_that_is_not_true_is_told_and_fails_nothing(project: Project) -> None:
    project.holds("Nothing of a brief's form.\n", marker="design-brief: yes\n")
    project.passes("marks no design brief, so it is not checked", BRIEF)


def test_a_picture_it_cannot_compare_is_told_and_fails_nothing(project: Project) -> None:
    project.holds(brief(picture="![The service](https://example.com/loans.svg)"))
    project.passes("`https://example.com/loans.svg` lies on the network")


def test_a_brief_among_the_projects_other_records_is_checked(project: Project) -> None:
    project.repo.write({".pkit/decisions/project/PRJ-001-loans.md": record("No form.\n")})
    project.fails(".pkit/decisions/project/PRJ-001-loans.md")


def test_a_brief_that_arrives_as_a_synced_copy_is_not_checked(project: Project) -> None:
    project.repo.write({(SE / "decisions/DEC-900-loans.md").as_posix(): record("No form.\n")})
    project.passes("0 design brief(s) checked")


def test_an_overlay_that_does_not_read_fails_rather_than_checks_none(project: Project) -> None:
    project.holds(brief())
    project.repo.write({OVERLAY: "adr-records: [\n"})
    project.fails("no architecture record is checked")


# --- the command run by hand ------------------------------------------------------------


@pytest.fixture
def by_hand(project: Project) -> Callable[..., tuple[int, str]]:
    (script,) = load(project.repo.root / SE / "scripts", "check-briefs.py")

    def run(*args: str) -> tuple[int, str]:
        done = run_main(script, *args, cwd=project.repo.root)
        assert not done.stderr
        return done.returncode, done.stdout

    return run


def test_by_hand_it_names_each_brief_with_its_size_and_exits_by_what_it_found(
    project: Project, by_hand: Callable[..., tuple[int, str]]
) -> None:
    project.holds(brief())
    code, output = by_hand()
    assert code == 0
    assert f"{BRIEF}: " in output and "of 1,450 words" in output

    project.holds(brief(fixed_line=""))
    code, output = by_hand()
    assert code == 1
    assert f"error  {BRIEF}  " in output

    code, output = by_hand("--json")
    assert code == 0
    (finding,) = json.loads(output)["findings"]
    assert (finding["severity"], finding["location"]) == ("error", BRIEF)
