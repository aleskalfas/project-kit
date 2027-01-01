"""The floor's check says which files of a web page a change adds that no declared kind of
software covers (#4242; software-engineering DEC-013, DEC-015).

A web frontend's page of good practice binds only on the files a declared kind covers, so a
page nobody declared is built without it in silence. The check runs here in this process
over an adopter with no language's checks installed, as a project has it on the day it gains
its first page. It warns and never fails, since the person may have said no to the kind. One
test runs it as a process, through the `pkit` that starts the command it asks for the kinds.
"""

from __future__ import annotations

import json
import subprocess
import time
from collections.abc import Mapping, Sequence
from typing import Any

import pytest

from project_kit import default_branch as db
from tests.adopter_repo import AdopterRepo, MakeAdopterRepo
from tests.friction_documents import commit_install
from tests.in_process import InProcessPkit, load, route_pkit, run_main
from tests.software_engineering_floor_support import run_check
from tests.software_engineering_practice_support import KINDS_FILE, SE_REL, ask, filler

FRONTEND = "web-frontend"
UNDECLARED, UNREAD = "undeclared-kind", "kinds-unread"

#: A web page as a change adds it, with a script that runs beside no page.
SHOP: Mapping[str, str] = {
    "shop/index.html": "<!doctype html>\n<title>Repairs</title>\n",
    "shop/style.css": "body { margin: 0 }\n",
    "shop/page.js": "document.querySelector('h1').focus();\n",
    "tools/build.js": "const fs = require('fs');\n",
    "README.md": "# Repairs\n",
}
WEB_FILES = ["shop/index.html", "shop/page.js", "shop/style.css"]


@pytest.fixture(autouse=True)
def no_check_base_or_head(monkeypatch: pytest.MonkeyPatch) -> None:
    """A base or head a pipeline names must not decide what these repositories answer."""
    monkeypatch.delenv(db.CHECK_BASE_ENV, raising=False)
    monkeypatch.delenv(db.CHECK_HEAD_ENV, raising=False)


@pytest.fixture
def adopter(make_adopter_repo: MakeAdopterRepo) -> AdopterRepo:
    return make_adopter_repo(
        capabilities=("project-management", "software-engineering"), prepare=commit_install
    )


def _check(repo: AdopterRepo, *args: str) -> subprocess.CompletedProcess[str]:
    """The check in this process, its question of the kinds answered by the capability's
    own query, run in this process too."""
    script, backbone = load(repo.root / SE_REL / "scripts", "check.py", "backbone")
    in_process = InProcessPkit()

    def pkit(argv: Sequence[str], **options: Any) -> subprocess.CompletedProcess[Any]:
        if list(argv[1:3]) == ["software-engineering", "pages"]:
            return ask(repo, *argv[3:])
        return in_process(argv, **options)

    with pytest.MonkeyPatch.context() as patched:
        route_pkit(patched, backbone, pkit)
        return run_main(script, *args, cwd=repo.root, env={"PKIT_OFFLINE": None})


def _findings(repo: AdopterRepo, rule: str, *args: str) -> list[dict[str, Any]]:
    """The check's findings of `rule`, on a check that passed."""
    result = _check(repo, *args, "--json")
    assert result.returncode == 0, result.stdout + result.stderr
    return [found for found in json.loads(result.stdout)["findings"] if found["rule"] == rule]


def _warned(repo: AdopterRepo, *args: str) -> list[str]:
    found = _findings(repo, UNDECLARED, *args)
    assert {entry["standing"] for entry in found} <= {"reported"}
    return [entry["file"] for entry in found]


def _declare(repo: AdopterRepo, *covers: str, kind: str = FRONTEND, **more: Any) -> None:
    declared = {kind: {"covers": list(covers), **more}}
    repo.commit("declare the kinds", {KINDS_FILE: filler(declared)})


def test_a_page_a_style_and_a_browser_script_no_kind_covers_are_warned_of(
    adopter: AdopterRepo,
) -> None:
    adopter.write(SHOP)
    assert _warned(adopter) == WEB_FILES


def test_a_script_that_only_hands_the_browser_on_is_warned_of(adopter: AdopterRepo) -> None:
    adopter.write(
        {
            "shop/ready.js": "$(document).ready(function () { $('#status').hide(); });\n",
            "shop/scroll.js": "$(window).on('scroll', function () { $('nav').hide(); });\n",
            "server/orders.js": "// Save the document. Then answer.\nawait orders.save();\n",
        }
    )
    assert _warned(adopter) == ["shop/ready.js", "shop/scroll.js"]


def test_no_comment_or_quote_inside_other_code_hides_a_browser_script(
    adopter: AdopterRepo,
) -> None:
    """A regular expression or a template string may hold what elsewhere opens a comment or
    a string."""
    scripts = {
        "shop/list.js": (
            "const base = $('#list').data('url').replace(/\\/*$/, '');\n"
            "$(document).ready(function () { load(base); });\n\n"
            "/* Load the repairs. */\n"
            "function load(url) { $('#list').load(url + '/repairs'); }\n"
        ),
        "shop/fetch.js": (
            "$.getJSON(`https://api.shop.example/repairs`, "
            "(all) => $(document).trigger('repairs', all));\n"
        ),
        "shop/quote.js": (
            "const plain = (s) => s.replace(/'/g, ''); "
            "$(window).on('scroll', () => $('h1').text(plain('a')));\n"
        ),
    }
    adopter.write(scripts)
    assert _warned(adopter) == sorted(scripts)


@pytest.mark.process(
    "the check asks for the kinds through `pkit`, which starts the capability's own query"
)
@pytest.mark.usefixtures("pkit_on_path")
def test_the_kinds_are_read_through_the_pkit_on_the_path(adopter: AdopterRepo) -> None:
    _declare(adopter, "shop/**")
    adopter.write({**SHOP, "desk/index.html": "<p>\n"})
    code, document, stderr = run_check(adopter)
    assert code == 0, (document, stderr)
    found = [(f["rule"], f["file"]) for f in document["findings"] if f["rule"] != "uncovered"]
    assert found == [(UNDECLARED, "desk/index.html")]


def test_the_warning_names_the_files_and_passes_for_a_person(adopter: AdopterRepo) -> None:
    adopter.write(SHOP)
    result = _check(adopter)
    assert result.returncode == 0, result.stdout + result.stderr
    _before, found, warning = result.stdout.partition("  Warning: ")
    assert found
    assert [path for path in SHOP if f"    {path}\n" in warning] == [
        path for path in SHOP if path in WEB_FILES
    ]
    assert FRONTEND in warning


def test_a_declared_kind_ends_the_warning_on_its_files_alone(adopter: AdopterRepo) -> None:
    _declare(adopter, "shop/**", excludes=[{"pattern": "shop/old/**", "reason": "It goes soon."}])
    adopter.write({**SHOP, "shop/old/index.html": "<p>\n", "desk/index.html": "<p>\n"})
    assert _warned(adopter) == ["desk/index.html", "shop/old/index.html"]


def test_a_declaration_the_change_itself_makes_covers_nothing_in_it(adopter: AdopterRepo) -> None:
    """It binds from the next change on (DEC-013 point 4)."""
    adopter.write({**SHOP, KINDS_FILE: filler({FRONTEND: {"covers": ["shop/**"]}})})
    assert _warned(adopter) == WEB_FILES


def test_a_page_the_base_held_is_no_added_one(adopter: AdopterRepo) -> None:
    adopter.commit("the shop's page", SHOP)
    adopter.write({"shop/index.html": "<p>\n", "shop/style.css": None})
    assert _warned(adopter) == []


def test_a_page_moved_out_of_its_kind_is_warned_of(adopter: AdopterRepo) -> None:
    _declare(adopter, "shop/**")
    adopter.commit("the shop's page", SHOP)
    adopter.git("mv", "shop/index.html", "index.html")
    assert _warned(adopter) == ["index.html"]


def test_a_head_that_is_a_commit_is_read_from_the_commit(adopter: AdopterRepo) -> None:
    adopter.git("checkout", "-q", "-b", "shop")
    head = adopter.commit("the shop's page", SHOP)
    adopter.git("checkout", "-q", "main")
    assert _warned(adopter, "--head", head) == WEB_FILES


def test_kinds_that_cannot_be_read_are_said_so_and_never_taken_for_none(
    adopter: AdopterRepo,
) -> None:
    adopter.commit("break the declaration", {KINDS_FILE: filler({"web-page": {"covers": ["**"]}})})
    adopter.write(SHOP)
    assert _warned(adopter) == []
    unread = _findings(adopter, UNREAD)
    assert [(found["standing"], found["file"]) for found in unread] == [("reported", None)]
    assert KINDS_FILE in unread[0]["message"]


def test_a_change_that_adds_no_web_file_asks_for_no_kinds(adopter: AdopterRepo) -> None:
    adopter.commit("break the declaration", {KINDS_FILE: filler({"web-page": {"covers": ["**"]}})})
    adopter.write({"src/tool.py": "x = 1\n", "tools/build.js": SHOP["tools/build.js"]})
    assert _findings(adopter, UNREAD) == []


@pytest.mark.parametrize(
    ("path", "text", "told"),
    [
        ("a/Page.HTML", "", "page"),
        ("a/show.html.j2", "", "page"),
        ("a/Repairs.tsx", "", "page"),
        ("a/theme.scss", "", "style"),
        ("a/menu.ts", "window.addEventListener('load', open)", "browser script"),
        ("a/menu.min.mjs", "x=document.body", "browser script"),
        ("a/both.js", "(function (w, d) { d.title = 'x'; })(window, document);", "browser script"),
        ("a/shop.js", "window['shop'] = {};", "browser script"),
        ("a/shop.js", "window?.['shop']", "browser script"),
        ("a/place.js", "const { location } = window;", "browser script"),
        ("a/is.js", "if (typeof window !== 'undefined') start()", "browser script"),
        ("a/has.js", "if ('serviceWorker' in window) start()", "browser script"),
        ("a/cast.ts", "(window as any).shop = {}", "browser script"),
        ("a/root.js", "module.exports = inBrowser ? window : global", "browser script"),
        ("a/global.js", "const page = globalThis.document", "browser script"),
        ("a/lines.js", "document\n  .querySelector('h1')", "browser script"),
        ("a/quote.js", "x.replace(/'/g, y); document.title = 'x'", "browser script"),
        ("a/url.js", "send(`https://shop/${document.title}`)", "browser script"),
        ("a/pair.js", "start(\n  window,\n  document\n)", "browser script"),
        ("a/spread.js", "frames(...document)", "browser script"),
        ("a/after.js", "/* the shop */ window['shop'] = {}", "browser script"),
        ("a/dot.js", "document.\n  querySelector('h1')", "browser script"),
        # A comment that sets the word as code does is told: the text is searched as it stands.
        ("a/note.js", "// uses document, window\nrun()", "browser script"),
        ("a/server.ts", "import http from 'node:http'", None),
        ("a/note.js", "// Hand on the document, or the window\nrun()", None),
        ("a/note.js", "/* the document\n * and the window */ run()", None),
        ("a/store.js", "const store = require('./document'); log(\"no window\")", None),
        ("a/key.js", "save({ document: order, window: 60 })", None),
        ("a/key.js", "save({\n  document: order,\n  window: 60,\n})", None),
        ("a/todo.js", "// TODO: document the answer\nrun()", None),
        ("a/part.js", "reply(order.document, documents, window_size)", None),
        ("a/index.html.md", "", None),
        ("a/config.yaml.j2", "", None),
        ("html", "", None),
    ],
)
def test_a_file_is_told_by_its_name_and_a_script_by_its_text(
    path: str, text: str, told: str | None
) -> None:
    (web_files,) = load("software-engineering", "web_files")
    assert web_files.told(path, lambda: text) == told


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(piece * (300_000 // len(piece)), id=name)
        for name, piece in {
            "double-quotes": '\\"',
            "single-quotes": "\\'",
            "open-comments": "/* ",
            "prose": "the window ",
            "spaces": " ",
            "lines": "\n",
        }.items()
    ]
    + [
        pytest.param("the document" + " " * 300_000, id="spaces-after-the-word"),
        pytest.param("the document." + "\n" * 300_000, id="lines-after-the-dot"),
    ],
)
def test_a_long_script_is_judged_in_time_that_grows_with_its_length_alone(text: str) -> None:
    """Anyone who opens a pull request chooses this text. Judged in milliseconds; a pattern
    that starts over at each piece needs minutes. The bound is on this process's own time,
    which a busy machine does not stretch, and lies far from both."""
    (web_files,) = load("software-engineering", "web_files")
    began = time.process_time()
    assert web_files.told("a/long.js", lambda: text) is None
    assert time.process_time() - began < 5
