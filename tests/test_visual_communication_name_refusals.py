"""Every command that refuses a piece's or a series' name words the rule alike
(visual-communication DEC-002 point 4, DEC-085 points 1 and 3): the part of the one name
shape the name breaks, as `names.name_problem` gives it, whether the name begins with no
letter, such as `01-deck`, or is a word YAML reads as another value, such as `no`. Run in
this process, in a project in the test's own folder."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.in_process import load, run_main
from tests.visual_communication_project import bound, project, write, write_piece, yaml_text

(names,) = load("visual-communication", "names")

PIECE = "a piece's"
SERIES = "a series'"

#: What `new` asks beyond a piece's top, its brand and its language.
CHOSEN = ("--audience", "Tests.", "--shown", "Nowhere.")

#: Each command that takes a name, the arguments it runs with, `{name}` standing for the
#: name refused, and whose name that is.
COMMANDS = [
    pytest.param("render.py", ("{name}",), PIECE, id="render"),
    pytest.param("draft.py", ("{name}", "--kind", "lead", "--language", "en"), PIECE, id="draft"),
    pytest.param("look.py", ("{name}",), PIECE, id="look"),
    pytest.param("pages.py", ("{name}",), PIECE, id="pages"),
    pytest.param("intent.py", ("{name}",), PIECE, id="intent"),
    pytest.param("before-after.py", ("{name}", "--ahead"), PIECE, id="before-after"),
    pytest.param("export.py", ("{name}",), PIECE, id="export"),
    pytest.param("mark-final.py", ("{name}", "1"), PIECE, id="mark-final"),
    pytest.param("upgrade.py", ("{name}",), PIECE, id="upgrade"),
    pytest.param("produce.py", ("{name}", "picture"), PIECE, id="produce"),
    pytest.param("take-up.py", ("{name}", "copy"), PIECE, id="take-up-the-final-piece"),
    pytest.param("take-up.py", ("deck", "{name}"), PIECE, id="take-up-the-new-piece"),
    pytest.param(
        "new.py",
        ("{name}", "--top", "foundations/deck", "--brand", "neutral", "--language", "en", *CHOSEN),
        PIECE,
        id="new",
    ),
    pytest.param("series.py", ("make", "{name}", "deck"), SERIES, id="series-make"),
    pytest.param("series.py", ("add", "story", "{name}"), PIECE, id="series-add"),
]


@pytest.mark.parametrize("name", ["01-deck", "no", "Deck"], ids=["digit", "yaml-word", "case"])
@pytest.mark.parametrize(("script_name", "args", "of"), COMMANDS)
def test_a_command_refusing_a_name_words_the_part_of_the_rule_it_breaks(
    tmp_path: Path, script_name: str, args: tuple[str, ...], of: str, name: str
) -> None:
    root = project(tmp_path)
    write_piece(root, "deck")
    write(root / "visual" / "series" / "story.yaml", yaml_text(bound("series", pieces=["deck"])))
    (script,) = load("visual-communication", script_name)
    done = run_main(script, *(arg.format(name=name) for arg in args), cwd=root)
    assert done.returncode == 1, done.stdout
    problem = names.name_problem(name, of)
    assert problem is not None
    assert f"`{name}` is not {of} name: {problem}" in done.stderr
