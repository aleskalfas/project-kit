"""A name or an option's word that YAML reads as true, false or null (visual-communication
DEC-002 point 4), in a component of a piece's own: `pkit visual check` refuses it, naming the
file, the key and what YAML reads the word as, and `pkit validate` refuses the same file.
Which names a component declares, the schema's tests hold beside the engine
(`test_visual_communication_component_schema.py`)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from project_kit.cli import main
from tests.adopter_repo import MakeAdopterRepo
from tests.in_process import load, run_main
from tests.test_visual_communication_pipeline import (
    PIECE_FOLDER,
    drawing_project,
    lay_out_drawing,
    write_content,
)
from tests.visual_communication_project import write

(check,) = load("visual-communication", "check.py")

FILE = f"{PIECE_FOLDER}/components/number.yaml"

#: A component of the piece's own that draws, with an option and a value to be renamed.
COMPONENT = """\
pkit_schema: visual-communication:component
schema_version: 1

status: experimental
about: A version's number.

options:
  current: [past, now]

values:
  pad: "=@space.1"

parts:
  number:
    text: {fact: version, style: type.body, fill: text-primary}
    width: "=:width"

preferred:
  height: "=@space.4 * 2"
"""


def with_component(root: Path, old: str = "", new: str = "") -> Path:
    """The piece at `root`, drawn by `COMPONENT` with `old` written as `new`."""
    assert old in COMPONENT
    write(root / FILE, COMPONENT.replace(old, new) if old else COMPONENT)
    write_content(root, body={"use": "piece/number"})
    return root


def failures(root: Path) -> list[tuple[str, str]]:
    """Where each finding of the check that fails lies, and its message."""
    done = run_main(check, "--json", cwd=root)
    assert done.returncode == 0, done.stderr
    findings = json.loads(done.stdout)["findings"]
    return [(f["location"], f["message"]) for f in findings if f["severity"] == "error"]


OFF = "`off` (YAML reads it as false)"
NO, YES = "`no` (YAML reads it as false)", "`yes` (YAML reads it as true)"


@pytest.mark.parametrize(
    ("old", "new", "key", "pointer", "said"),
    [
        pytest.param("  pad:", "  off:", "values.off", "/values", [OFF], id="value"),
        pytest.param("  current:", "  off:", "options.off", "/options", [OFF], id="option"),
        pytest.param(
            "[past, now]", "[no, yes]", "options.current", "/options/current", [NO, YES], id="words"
        ),
        pytest.param(
            "[past, now]",
            "[false, true]",
            "options.current",
            "/options/current",
            ["`false` (YAML reads it as false)", "`true` (YAML reads it as true)"],
            id="booleans",
        ),
        pytest.param(
            "[past, now]",
            "[null, now]",
            "options.current",
            "/options/current",
            ["`null` (YAML reads it as null)"],
            id="null",
        ),
    ],
)
def test_the_check_and_validate_both_refuse_a_word_yaml_reads_as_another_value(
    make_adopter_repo: MakeAdopterRepo,
    old: str,
    new: str,
    key: str,
    pointer: str,
    said: list[str],
) -> None:
    root = lay_out_drawing(
        make_adopter_repo(capabilities=("visual-communication",)).root, picture=False
    )
    validate = ["--color", "never", "validate", "--only", "data"]
    with_component(root)
    assert failures(root) == []
    assert CliRunner().invoke(main, validate).exit_code == 0

    with_component(root, old, new)

    found = failures(root)
    assert [where for where, _ in found] == [f"{FILE}#{key}"]
    assert all(each in found[0][1] for each in said), found
    refused = CliRunner().invoke(main, validate)
    assert refused.exit_code == 1, refused.output
    assert f"{FILE}{pointer}\n" in refused.output


def test_a_name_yaml_read_as_no_text_is_told_to_give_another(tmp_path: Path) -> None:
    root = with_component(drawing_project(tmp_path, picture=False), "  pad:", "  true:")

    [message] = [message for where, message in failures(root) if where == FILE]

    assert "/values has the key `true` (YAML reads it as true)" in message
    assert "where it is a name, give another" in message


def test_a_component_named_by_such_a_word_is_refused_saying_why(tmp_path: Path) -> None:
    root = drawing_project(tmp_path, picture=False)
    write(root / PIECE_FOLDER / "components" / "off.yaml", COMPONENT)
    write_content(root, body={"use": "piece/off"})

    found = dict(failures(root))

    message = found[f"{PIECE_FOLDER}/content.en.yaml#figure/body"]
    assert f"no component `piece/off`: {OFF} is no name" in message
