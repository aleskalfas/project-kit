"""The product's own sketcher ([product-development:DEC-007-sketching-elements] point 10): its tool
access, the permission fragment that holds its shell to the check and the save, and what its
definition sends it to.

**Its tool access.** The grant is the tools that read and search files, the tool that writes a whole
file and the shell, each whole. It lacks every tool that edits a file in place, the web tools, any
connected server's tools, the tool that starts another agent, and every other tool Claude Code's
adapter knows (`tests/product_development_agents.py`, as all below).

**The deny.** The capability's privilege-catalog fragment defines
`product-development:beyond-sketch-check-and-save`, and its grants fragment denies it to
`agent:product-sketcher`:

- the deny binds on every other command, on the check and the save with any other word, and on
  either with a redirection reading or writing a file;
- it binds on neither the check nor the save of any request, under either of the capability's names,
  written as the definition writes them;
- it binds on no other subject.
"""

from __future__ import annotations

import json
import re

import pytest

from tests import product_development_agents as agents
from tests import product_development_world as pd

SKETCHER = "product-sketcher"
PRIVILEGE = "product-development:beyond-sketch-check-and-save"
FOLDER = ".agent-workspace/product-development/sketches"
REQUEST = "cafe--rq-001-evening-queue"
SKETCH = "cafe--sk-001-evening-queue"

#: The grant DEC-007 point 10 decides, by Claude Code's names.
GRANTED = frozenset({"Read", "Glob", "Grep", "Write", "Bash"})

#: The tools the grant withholds, in DEC-007 point 10's words, by Claude Code's names.
WITHHELD = {
    "every tool that edits a file in place": ("Edit", "MultiEdit", "NotebookEdit"),
    "the web tools": ("WebFetch", "WebSearch"),
    "the tool that starts an agent": ("Agent", "Task"),
}

CHECK = f"pkit product sketch check {REQUEST} --from {FOLDER}/{REQUEST}"
SAVE = f"pkit product sketch add {REQUEST} --from {FOLDER}/{REQUEST}"

#: The two commands, in each form a sketcher writes them.
OWN = tuple(
    form
    for own in (CHECK, SAVE)
    for form in (
        own,
        f"{own}/",
        f"{own}-2",
        f"{own} 2>&1",
        own.replace("pkit product ", "pkit product-development "),
        own.replace("--from ", "--from ./"),
        own.replace(f"{FOLDER}/{REQUEST}", f'"{FOLDER}/{REQUEST}"'),
        own.replace(REQUEST, "bike-repair--rq-1000-van-2"),
        own.replace(f"{FOLDER}/{REQUEST}", f"{FOLDER}/queue_1.a"),
    )
)

#: Every other command.
OTHERS = (
    "ls",
    "cat product-development/products/cafe/evidence.yaml",
    "curl https://example.com",
    "git log",
    "rm page.html",
    "python3 -c 'print(1)'",
    "pkit product status",
    f"pkit product show {REQUEST}",
    "pkit product check",
    f"pkit product sketch request record-start {REQUEST} --sketcher product-sketcher "
    "--person-decided",
    f"pkit product sketch request withdraw {REQUEST} --why x --person-decided",
    "pkit product sketch request new cafe --slug x --kind sketch --serves cafe --question x "
    "--elements cafe--el-001-counter --person-decided",
    "pkit product sketch style change cafe --section Lines --words Thicker --person-decided",
    "pkit product element rename cafe--el-001-counter bar --why x --person-decided",
    f"pkit product research add cafe--fa-001 --from {FOLDER}/a.yaml",
    "pkit agents run product-sketcher",
    "pkit product research look cafe--ex-001-machines --from "
    ".agent-workspace/product-development/research/a.yaml",
    "pkit product research look-again cafe--ex-001-machines--01-levers--pic-003 --person-decided",
    "pkit product research take-in-descriptions cafe--ex-001-machines--01-levers --person-decided",
    "pkit product research read-passages cafe --thing knob steam worked --person-decided",
    ".pkit/capabilities/product-development/scripts/research_look_again.py x --person-decided",
    "pkit product sketch check --help",
    f"pkit product sketch request redraw {SKETCH} --version 1 --slug x --asks x --person-decided",
    f"pkit product sketch set-aside {SKETCH} --why x --person-decided",
    f"pkit product sketch take-up {SKETCH} --why x --person-decided",
    f"pkit product sketch note set-aside {SKETCH}--n1 --why x --person-decided",
    f"pkit product confirm {SKETCH} --because x --person-decided",
)

#: The two commands with another word, for another thing, or joined to or run by another command.
WAYS_ROUND = tuple(
    form
    for own in (CHECK, SAVE)
    for form in (
        own.replace(f"{FOLDER}/{REQUEST}", "/etc"),
        own.replace(f"{FOLDER}/{REQUEST}", "product-development/products/cafe"),
        own.replace(f"{FOLDER}/{REQUEST}", ".agent-workspace/product-development/research/a"),
        own.replace(f"{FOLDER}/{REQUEST}", FOLDER),
        own.replace(f"{FOLDER}/{REQUEST}", f"{FOLDER}/.."),
        own.replace(f"{FOLDER}/{REQUEST}", f"{FOLDER}/../research"),
        own.replace(f"{FOLDER}/{REQUEST}", f"{FOLDER}/{REQUEST}/pictures"),
        f"{own} --x",
        f"{own} {FOLDER}/another",
        own.replace("--from ", "--from="),
        own.replace(REQUEST, "cafe", 1),
        own.replace(REQUEST, "cafe--sk-001-evening-queue", 1),
        own.replace(REQUEST, "cafe--rq-001", 1),
        own.replace(REQUEST, "cafe--rq-01-evening-queue", 1),
        own.replace(REQUEST, "cafe-rq-001-evening-queue", 1),
        own.replace(REQUEST, "cafe--rq-001-Evening", 1),
        own.replace("pkit product ", "pkit lean "),
        f"/usr/local/bin/{own}",
        f"env {own}",
        f"command {own}",
        f"bash -c '{own}'",
        f"{own} && ls",
        f"ls; {own}",
        f"{own}\nls",
        f"{own} & ls",
        f"{own} | tee out.txt",
        f"({own})",
        f"$({own})",
    )
)

#: The two commands with a redirection reading or writing a file, and a redirection alone.
REDIRECTIONS = (
    *(
        f"{own} {redirection}"
        for own in (CHECK, SAVE)
        for redirection in (
            "> out.txt",
            f">> product-development/products/cafe/{REQUEST}.yaml",
            "< .pkit/manifest.yaml",
            "2> errors.txt",
        )
    ),
    "cat < .pkit/manifest.yaml",
    f"echo text > {FOLDER}/{REQUEST}/page.html",
)

#: A command the definition has the sketcher run, as a line of its own in a fence.
FENCED = re.compile(r"^```\n(pkit .+)\n```$", re.MULTILINE)

#: The minutes a definition may give a command, in words, and the most seconds Claude Code gives
#: one.
MINUTES = {"two": 2, "five": 5, "ten": 10, "twenty": 20}
MOST_SECONDS = 600

#: A word of a file's the definition names, such as a key of a request's.
NAMED = re.compile(r"`([a-z]+(?:-[a-z]+)*)`")

#: A section of the README the definition names, in double quotes.
QUOTED = re.compile(r"\"([A-Z][^\"]+)\", |\"([A-Z][^\"]+)\":")


# --- its tool access ------------------------------------------------------------------------


def test_the_grant_is_the_one_its_record_decides() -> None:
    assert agents.granted_whole(SKETCHER) == GRANTED


@pytest.mark.parametrize("tool", [tool for tools in WITHHELD.values() for tool in tools])
def test_the_sketcher_lacks_each_tool_it_is_withheld(tool: str) -> None:
    assert agents.lacks(SKETCHER, tool)


def test_the_sketcher_lacks_every_other_tool_the_adapter_knows() -> None:
    known = agents.known_tools()
    assert sorted(GRANTED - known) == []
    assert sorted(t for t in known - GRANTED if not agents.lacks(SKETCHER, t)) == []
    assert sorted(t for tools in WITHHELD.values() for t in tools if t not in known) == []


# --- the deny -------------------------------------------------------------------------------


def test_the_fragment_defines_the_privilege_and_denies_it_to_the_sketcher() -> None:
    assert PRIVILEGE in agents.defined_privileges()
    assert agents.grants_of(SKETCHER) == [
        {
            "subject": "agent:product-sketcher",
            "privilege": f"[privilege-catalog:{PRIVILEGE}]",
            "effect": "deny",
        }
    ]


@pytest.mark.parametrize("command", [*OTHERS, *WAYS_ROUND, *REDIRECTIONS])
def test_the_deny_binds_on_all_but_the_check_and_the_save(command: str) -> None:
    decision, reason = agents.answered(SKETCHER, command)
    assert decision == "deny", reason
    assert PRIVILEGE in reason


@pytest.mark.parametrize("command", OWN)
def test_the_deny_binds_on_neither_the_check_nor_the_save(command: str) -> None:
    decision, reason = agents.answered(SKETCHER, command)
    assert decision != "deny", reason


@pytest.mark.parametrize("command", [OTHERS[0], OTHERS[6], REDIRECTIONS[0]])
def test_the_deny_binds_on_no_other_subject(command: str) -> None:
    decision, reason = agents.answered("product-guide", command)
    # An allow's reason lists every privilege the command matches, this one
    # included, so only a deny that names it would show it binding here.
    assert not (decision == "deny" and PRIVILEGE in reason), (decision, reason)


# --- its definition -------------------------------------------------------------------------


def test_each_command_the_definition_gives_is_one_the_deny_lets_run() -> None:
    fenced = FENCED.findall(agents.definition(SKETCHER))
    own = [each.replace("<request>", REQUEST).replace("<folder>", REQUEST) for each in fenced]
    assert own == [CHECK, SAVE]
    assert all(agents.answered(SKETCHER, each)[0] != "deny" for each in own)


def test_the_definition_keeps_nothing_of_the_stub_it_was_stamped_from() -> None:
    headings = [line for line in agents.definition(SKETCHER).splitlines() if line.startswith("## ")]
    assert len(headings) == len(set(headings)), "a section stands twice"
    assert not re.search(r"^<[A-Z]", agents.definition(SKETCHER), re.M)


def test_each_word_of_a_file_the_definition_names_is_one_the_files_use() -> None:
    drawing = agents.definition(SKETCHER).partition("### 3. ")[2].partition("### 7. ")[0]
    named = set(NAMED.findall(drawing))
    asked, handed_back = (words_of(each) for each in ("sketch-request", "sketch-hand-back"))
    brought = words_of("takes-after-brought")
    assert {"take", "lines", "question", "nothing"} <= named & brought
    assert {"takes-after-suggests", "differs-from-takes-after"} <= named & handed_back
    assert {"redraws", "changed", "afresh", "looks", "holds", "new-style"} <= named & asked
    assert {"views", "use", "place", "draw-from"} <= named & asked
    assert {"follows", "changed-from"} <= named & handed_back
    given = pd.LIB["sketch_start_pictures"]
    of_the_start = {given.FILE, given.DESCRIPTION, given.BEWARE}
    assert {"field-pictures", "words"} <= named & asked and of_the_start <= named
    assert "differs-from-pictures" in named & handed_back
    assert {"frames", "states"} <= named & asked
    marks = {pd.LIB["sketch_marks"].ELEMENT, pd.LIB["explorer_frames"].STATE}
    of_an_element = words_of("element")
    assert {"kind-of", "leaves-out"} <= named & of_an_element
    assert {"said", "whose", "taken-over", "taken-over-by", "from"} <= named & asked
    of_the_page = {*marks, pd.LIB["sketch_faults"].REDRAWN}
    of_files = asked | handed_back | brought | of_an_element
    assert named - of_files - of_the_start - of_the_page == {"location"}


def test_the_time_the_definition_gives_a_save_covers_a_wait_for_another() -> None:
    saving = agents.definition(SKETCHER).partition("### 7. ")[2].partition("### 8. ")[0]
    given = re.findall(r"\b(\w+) minutes\b", saving)
    assert given, "step 7 gives the save no time"
    for each in given:
        seconds = 60 * MINUTES[each]
        assert 2 * pd.LIB["browser"].WHOLE_SECONDS <= seconds <= MOST_SECONDS


def test_the_definition_sends_the_sketcher_to_the_file_a_start_writes() -> None:
    lies_at = pd.LIB["sketch_start_pictures"].lies_at("<request>")
    assert f"`{lies_at}`" in agents.definition(SKETCHER)


def words_of(schema: str) -> set[str]:
    """Each key the schema `schema` of the capability gives a file, and each word it lets one
    hold."""
    path = agents.CAPABILITY / "schemas" / f"{schema}.schema.json"
    found: set[str] = set()

    def read(node: object) -> None:
        if isinstance(node, dict):
            found.update(node.get("properties", {}), node.get("enum", []), [node.get("const", "")])
            for each in node.values():
                read(each)
        elif isinstance(node, list):
            for each in node:
                read(each)

    read(json.loads(path.read_text(encoding="utf-8")))
    return found


def test_the_readme_holds_each_section_the_definition_sends_the_sketcher_to() -> None:
    readme = (agents.CAPABILITY / "README.md").read_text(encoding="utf-8")
    headings = set(re.findall(r"^#+ (.+)$", readme, re.MULTILINE))
    documents = agents.definition(SKETCHER).partition("## Key documents to read")[2]
    named = {a or b for a, b in QUOTED.findall(documents.partition("\n## ")[0])}
    assert named == {"A sketch's page", "The page, opened"}
    assert named <= headings
