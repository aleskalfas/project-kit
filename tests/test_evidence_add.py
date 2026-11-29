"""`pkit evidence add` writes evidence records whole or not at all
(`.pkit/capabilities/evidence/scripts/add.py`; evidence DEC-004).

The tests run the script's `main` in the test's own process (`tests/in_process.py`),
its standard input a byte stream of the test's. Two keep real processes: runs at once
on one file, and an excerpt piped through a real standard input.
"""

from __future__ import annotations

import contextlib
import datetime
import difflib
import fcntl
import io
import os
import subprocess
import sys
import threading
from pathlib import Path

import pytest
from ruamel.yaml import YAML

from tests.in_process import REPO, load, run_main

add, validate = load("evidence", "add.py", "validate.py")
ADD = REPO / ".pkit" / "capabilities" / "evidence" / "scripts" / "add.py"

FIELDS = ("--source-url", "https://example.com/page", "--fetched-at", "2026-11-29")


def _run(
    monkeypatch: pytest.MonkeyPatch, directory: Path, *args: str, stdin: str | bytes = "text"
) -> subprocess.CompletedProcess[str]:
    """Run `add` on `directory` with `args`, `stdin` arriving as its standard input."""
    data = stdin.encode("utf-8") if isinstance(stdin, str) else stdin
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(data), encoding="utf-8"))
    return run_main(add, str(directory), *args)


def _add_one(
    monkeypatch: pytest.MonkeyPatch, directory: Path, slug: str, excerpt: str = "text"
) -> subprocess.CompletedProcess[str]:
    return _run(monkeypatch, directory, "--id", slug, *FIELDS, stdin=excerpt)


def _records(evidence_file: Path) -> list[dict[str, object]]:
    return YAML(typ="safe").load(evidence_file.read_text(encoding="utf-8"))["records"]


def _only_inserted(old: str, new: str) -> bool:
    """Whether `new` is `old` with lines inserted and none changed or removed."""
    matcher = difflib.SequenceMatcher(a=old.splitlines(True), b=new.splitlines(True))
    return all(tag in ("equal", "insert") for tag, *_ in matcher.get_opcodes())


def _scope(tmp_path: Path, text: str) -> Path:
    scope = tmp_path / "scope"
    scope.mkdir()
    (scope / "evidence.yaml").write_text(text, encoding="utf-8")
    return scope


HELD = """\
# Facts about the vendor.
schema_version: 1
records:
  - id: held-fact
    source_url: https://example.com/held
    fetched_at: 2026-01-01
    excerpt: |
      Held text.
    # a note left by an author
"""


# --- what it writes ---------------------------------------------------------------------


def test_a_record_is_written_and_the_validator_accepts_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scope = _scope(tmp_path, HELD)
    (scope / "claim.md").write_text("A fact [ev:new-fact] and [ev:held-fact].\n", encoding="utf-8")

    result = _run(
        monkeypatch,
        scope,
        "--id",
        "new-fact",
        *FIELDS,
        "--title",
        "A title: with a colon",
        "--note",
        "why",
        "--snapshot",
        "snapshots/page.html",
        stdin="The excerpt.\n",
    )

    assert result.returncode == 0, result.stderr
    assert "added new-fact to" in result.stdout
    assert "evidence.yaml" in result.stdout
    assert _records(scope / "evidence.yaml")[-1] == {
        "id": "new-fact",
        "source_url": "https://example.com/page",
        "fetched_at": datetime.date(2026, 11, 29),
        "excerpt": "The excerpt.\n",
        "title": "A title: with a colon",
        "note": "why",
        "snapshot": "snapshots/page.html",
    }
    checked = run_main(validate, "--strict", str(scope))
    assert checked.returncode == 0, checked.stderr


def test_the_rest_of_the_file_stays_as_it_stood(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Comments, a key after the list and the held records keep their text; the new
    record goes after the list's last record, before what follows the list."""
    old = HELD + "\n# What follows the list.\npkit_schema: evidence:evidence-record\n"
    scope = _scope(tmp_path, old)

    assert _add_one(monkeypatch, scope, "new-fact").returncode == 0

    new = (scope / "evidence.yaml").read_text(encoding="utf-8")
    assert _only_inserted(old, new)
    assert new.index("id: new-fact") < new.index("# What follows the list.")
    assert [record["id"] for record in _records(scope / "evidence.yaml")] == [
        "held-fact",
        "new-fact",
    ]


@pytest.mark.parametrize(
    "listing",
    [
        "records:\n- id: held-fact\n  source_url: u\n  fetched_at: 2026-01-01\n  excerpt: x\n",
        "records:\n    -   id: held-fact\n        source_url: u\n        fetched_at: 2026-01-01\n"
        "        excerpt: x\n",
    ],
    ids=["items-at-the-key", "wide-indents"],
)
def test_a_record_follows_the_lists_own_layout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, listing: str
) -> None:
    old = "schema_version: 1\n" + listing
    scope = _scope(tmp_path, old)

    assert _add_one(monkeypatch, scope, "new-fact").returncode == 0

    new = (scope / "evidence.yaml").read_text(encoding="utf-8")
    assert _only_inserted(old, new)
    held_line = next(line for line in old.splitlines() if "id: held-fact" in line)
    new_line = next(line for line in new.splitlines() if "id: new-fact" in line)
    assert new_line == held_line.replace("held-fact", "new-fact")


def test_a_file_is_started_where_no_scope_holds_the_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    directory = tmp_path / "notes"
    directory.mkdir()

    result = _add_one(monkeypatch, directory, "first-fact")

    assert result.returncode == 0, result.stderr
    data = YAML(typ="safe").load((directory / "evidence.yaml").read_text(encoding="utf-8"))
    assert data["schema_version"] == 1
    assert [record["id"] for record in data["records"]] == ["first-fact"]


def test_a_record_goes_into_the_scope_the_directory_lies_in(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scope = _scope(tmp_path, HELD)
    below = scope / "chapter" / "section"
    below.mkdir(parents=True)

    result = _add_one(monkeypatch, below, "new-fact")

    assert result.returncode == 0, result.stderr
    assert not (below / "evidence.yaml").exists()
    assert [record["id"] for record in _records(scope / "evidence.yaml")] == [
        "held-fact",
        "new-fact",
    ]


@pytest.mark.parametrize(
    "excerpt",
    [
        "He said \"$HOME\" isn't `here`; it's 100% {real} [ev:x] # not a comment\n",
        "  leading and trailing spaces  ",
        "\ttabbed\tline\t\nand a second line\n",
        "several\nlines\n\nwith a blank one\nand no final newline",
        "ends with blank lines\n\n\n",
        "a carriage return\r\nand a lone one\r",
        "\nstarts with a line break\n",
        "- looks: like YAML\n  key: value\n---\n...\n",
    ],
)
def test_an_excerpt_reads_back_exactly_as_it_arrived(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, excerpt: str
) -> None:
    scope = _scope(tmp_path, HELD)

    result = _add_one(monkeypatch, scope, "new-fact", excerpt)

    assert result.returncode == 0, result.stderr
    assert _records(scope / "evidence.yaml")[-1]["excerpt"] == excerpt


def test_a_record_after_one_that_keeps_its_trailing_blank_lines(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A literal block that keeps its trailing blank lines (`|+`) would take in lines
    after it. Written after the blank line that ends the list, it stays a literal block,
    and the next record still reads back each excerpt as given."""
    scope = _scope(tmp_path, HELD + "\nafter: 1\n")

    assert _add_one(monkeypatch, scope, "kept", "blank lines kept\n\n").returncode == 0
    assert "excerpt: |+\n" in (scope / "evidence.yaml").read_text(encoding="utf-8")
    assert _add_one(monkeypatch, scope, "next", "next\n").returncode == 0

    records = _records(scope / "evidence.yaml")
    assert [(record["id"], record["excerpt"]) for record in records[1:]] == [
        ("kept", "blank lines kept\n\n"),
        ("next", "next\n"),
    ]


def test_an_empty_flow_list_becomes_a_block_list(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scope = _scope(tmp_path, "schema_version: 1\nrecords: []  # none yet\nafter: 1\n")

    assert _add_one(monkeypatch, scope, "first-fact").returncode == 0

    new = (scope / "evidence.yaml").read_text(encoding="utf-8")
    assert new.startswith("schema_version: 1\nrecords:  # none yet\n  - id: first-fact\n")
    assert new.endswith("after: 1\n")
    assert [record["id"] for record in _records(scope / "evidence.yaml")] == ["first-fact"]


def test_a_file_with_windows_line_breaks_keeps_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scope = tmp_path / "scope"
    scope.mkdir()
    old = HELD.replace("\n", "\r\n").encode("utf-8")
    (scope / "evidence.yaml").write_bytes(old)

    assert _add_one(monkeypatch, scope, "new-fact", "two\nlines\n").returncode == 0

    new = (scope / "evidence.yaml").read_bytes()
    assert new.startswith(old)
    assert b"\n" not in new.replace(b"\r\n", b"")
    assert _records(scope / "evidence.yaml")[-1]["excerpt"] == "two\nlines\n"


# --- several records, all or none -------------------------------------------------------

BATCH = """\
- id: one
  source_url: https://example.com/one
  fetched_at: 2026-11-29
  excerpt: |
    First.
- id: two
  source_url: https://example.com/two
  fetched_at: 2026-11-29
  excerpt: Second.
  title: Two
"""


def test_several_records_are_written_together(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scope = _scope(tmp_path, HELD)

    result = _run(monkeypatch, scope, "--records", stdin=BATCH)

    assert result.returncode == 0, result.stderr
    assert result.stdout.count("added ") == 2
    records = _records(scope / "evidence.yaml")
    assert [record["id"] for record in records] == ["held-fact", "one", "two"]
    assert records[1]["excerpt"] == "First.\n"


def test_one_record_refused_writes_none(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    scope = _scope(tmp_path, HELD)
    batch = BATCH + "- id: Not-A-Slug\n  source_url: u\n  fetched_at: 2026-11-29\n  excerpt: x\n"

    result = _run(monkeypatch, scope, "--records", stdin=batch)

    assert result.returncode == 1
    assert "Not-A-Slug" in result.stderr
    assert (scope / "evidence.yaml").read_text(encoding="utf-8") == HELD


def test_a_call_sent_again_writes_nothing_new(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scope = _scope(tmp_path, HELD)
    assert _run(monkeypatch, scope, "--records", stdin=BATCH).returncode == 0
    written = (scope / "evidence.yaml").read_text(encoding="utf-8")

    result = _run(monkeypatch, scope, "--records", stdin=BATCH)

    assert result.returncode == 0, result.stderr
    assert result.stdout.count("already held") == 2
    assert (scope / "evidence.yaml").read_text(encoding="utf-8") == written


def test_a_held_record_counts_as_written_beside_a_new_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scope = _scope(tmp_path, HELD)
    held = (
        "- id: held-fact\n  source_url: https://example.com/held\n"
        "  fetched_at: 2026-01-01\n  excerpt: |\n    Held text.\n"
    )
    batch = held + BATCH

    result = _run(monkeypatch, scope, "--records", stdin=batch)

    assert result.returncode == 0, result.stderr
    assert "held-fact already held" in result.stdout
    assert [record["id"] for record in _records(scope / "evidence.yaml")] == [
        "held-fact",
        "one",
        "two",
    ]


# --- what it refuses ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("args", "stdin", "reason"),
    [
        (("--id", "held-fact", *FIELDS), "a different excerpt", "slug 'held-fact'"),
        (("--id", "Bad_Slug", *FIELDS), "text", "does not match"),
        (("--id", "no-source", "--fetched-at", "2026-11-29"), "text", "'source_url' is a required"),
        (
            ("--id", "bad-date", "--source-url", "u", "--fetched-at", "29/11/2026"),
            "text",
            "fetched_at",
        ),
        (("--id", "empty", *FIELDS), "", "the excerpt is empty"),
    ],
    ids=["different-record-same-slug", "bad-slug", "missing-field", "bad-date", "empty-excerpt"],
)
def test_a_refused_record_leaves_the_file_as_it_was(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    args: tuple[str, ...],
    stdin: str,
    reason: str,
) -> None:
    scope = _scope(tmp_path, HELD)

    result = _run(monkeypatch, scope, *args, stdin=stdin)

    assert result.returncode == 1
    assert "refused, nothing written" in result.stderr
    assert reason in result.stderr
    assert (scope / "evidence.yaml").read_text(encoding="utf-8") == HELD
    assert sorted(path.name for path in scope.iterdir()) == ["evidence.yaml"]


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("schema_version: 1\nrecords: [\n", "YAML parse error"),
        ("schema_version: 2\nrecords: []\n", "unsupported schema_version"),
        ("schema_version: 1\nrecords:\n", "'records' must be a list"),
        (
            "schema_version: 1\nrecords: [{id: a, source_url: u, fetched_at: x, excerpt: y}]\n",
            "flow-style list",
        ),
        (
            "schema_version: 1\nrecords:\n  - id: a\n    fetched_at: 2026-02-30\n",
            "a date that does not exist",
        ),
    ],
    ids=["unparseable", "unknown-version", "no-list", "flow-list-with-records", "no-such-date"],
)
def test_a_file_it_cannot_add_to_is_left_as_it_was(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str, reason: str
) -> None:
    scope = _scope(tmp_path, text)

    result = _add_one(monkeypatch, scope, "new-fact")

    assert result.returncode == 1
    assert "refused, nothing written" in result.stderr
    assert reason in result.stderr
    assert "Traceback" not in result.stderr
    assert (scope / "evidence.yaml").read_text(encoding="utf-8") == text


def test_a_date_on_standard_input_that_does_not_exist_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scope = _scope(tmp_path, HELD)
    batch = "- id: no-such-day\n  source_url: u\n  fetched_at: 2026-02-30\n  excerpt: x\n"

    result = _run(monkeypatch, scope, "--records", stdin=batch)

    assert result.returncode == 1
    assert "refused, nothing written" in result.stderr
    assert "a date that does not exist" in result.stderr
    assert "Traceback" not in result.stderr
    assert (scope / "evidence.yaml").read_text(encoding="utf-8") == HELD


def _fails(*_: object) -> None:
    raise PermissionError(13, "Permission denied")


@pytest.mark.parametrize(
    "failing", [(fcntl, "flock"), (os, "replace")], ids=["the-lock", "the-rename"]
)
def test_a_system_error_is_refused_and_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failing: tuple[object, str]
) -> None:
    """An OSError taking the lock or replacing the file is reported as a refusal, and
    the temporary file the write began is gone."""
    scope = _scope(tmp_path, HELD)
    monkeypatch.setattr(*failing, _fails)

    result = _add_one(monkeypatch, scope, "new-fact")

    assert result.returncode == 1
    assert "refused, nothing written: [Errno 13] Permission denied" in result.stderr
    assert "Traceback" not in result.stderr
    assert (scope / "evidence.yaml").read_text(encoding="utf-8") == HELD
    assert sorted(path.name for path in scope.iterdir()) == ["evidence.yaml"]


def test_a_slug_given_twice_in_one_call_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scope = _scope(tmp_path, HELD)

    result = _run(monkeypatch, scope, "--records", stdin=BATCH + BATCH)

    assert result.returncode == 1
    assert "given more than once" in result.stderr
    assert (scope / "evidence.yaml").read_text(encoding="utf-8") == HELD


def test_field_options_with_records_are_a_usage_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scope = _scope(tmp_path, HELD)

    result = _run(monkeypatch, scope, "--records", "--id", "x", stdin=BATCH)

    assert result.returncode == 2
    assert (scope / "evidence.yaml").read_text(encoding="utf-8") == HELD


# --- the lock -------------------------------------------------------------------------------


def test_a_caller_holding_the_scopes_lock_runs_it_without_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The scope's lock is an exclusive flock on the directory holding its evidence.yaml;
    under `--lock-held` the command takes none, so a caller holding it is not kept
    waiting by its own lock."""
    scope = _scope(tmp_path, HELD)
    handle = os.open(scope, os.O_RDONLY)
    try:
        fcntl.flock(handle, fcntl.LOCK_EX)
        result = _run(monkeypatch, scope, "--lock-held", "--id", "new-fact", *FIELDS)
    finally:
        os.close(handle)

    assert result.returncode == 0, result.stderr
    assert _records(scope / "evidence.yaml")[-1]["id"] == "new-fact"


def test_two_runs_that_meet_each_keep_their_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each run waits after reading the file for the other to read it too. Without the
    lock both read the file before either writes, and the second write loses the first
    record. Under it the second run reads only once the first has written, so its wait
    ends at the timeout. The runs are threads, each taking the lock and adding as `main`
    does, since `main` swaps the process's standard streams."""
    scope = _scope(tmp_path, HELD)
    meeting = threading.Barrier(2, timeout=1)
    read = add._read_file

    def read_then_meet(evidence_file: Path) -> str | None:
        text = read(evidence_file)
        with contextlib.suppress(threading.BrokenBarrierError):
            meeting.wait()
        return text

    monkeypatch.setattr(add, "_read_file", read_then_meet)
    record = {"source_url": "https://example.com", "fetched_at": "2026-11-29", "excerpt": "x"}

    def run(slug: str) -> None:
        with add._scope_lock(scope, held=False) as evidence_file:
            add._add(evidence_file, [{"id": slug, **record}])

    runs = [threading.Thread(target=run, args=(slug,)) for slug in ("one", "two")]
    for thread in runs:
        thread.start()
    for thread in runs:
        thread.join()

    assert sorted(str(record["id"]) for record in _records(scope / "evidence.yaml")) == [
        "held-fact",
        "one",
        "two",
    ]


@pytest.mark.process("runs at once on one file are separate processes, each holding the lock")
def test_runs_at_once_each_keep_their_record(tmp_path: Path) -> None:
    scope = _scope(tmp_path, HELD)
    slugs = [f"fact-{number}" for number in range(8)]

    runs = [
        subprocess.Popen(
            [sys.executable, str(ADD), str(scope), "--id", slug, *FIELDS],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        for slug in slugs
    ]
    outcomes = [
        run.communicate(f"excerpt of {slug}\n".encode())
        for run, slug in zip(runs, slugs, strict=True)
    ]

    assert [run.returncode for run in runs] == [0] * len(slugs), outcomes
    records = _records(scope / "evidence.yaml")
    assert sorted(str(record["id"]) for record in records[1:]) == sorted(slugs)
    assert all(record["excerpt"] == f"excerpt of {record['id']}\n" for record in records[1:])


@pytest.mark.process("the excerpt reaches the script on a real standard input, as bytes")
def test_an_excerpt_piped_in_reads_back_unchanged(tmp_path: Path) -> None:
    scope = _scope(tmp_path, HELD)
    excerpt = '  $HOME "quoted"\r\n\ttab\n\n'

    result = subprocess.run(
        [str(ADD), str(scope), "--id", "piped", *FIELDS],
        input=excerpt.encode("utf-8"),
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert _records(scope / "evidence.yaml")[-1]["excerpt"] == excerpt
