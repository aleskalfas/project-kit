"""A stand-in for a browser, for the tests of product-development's `browser` (DEC-009).

It is a real program, started as the module starts a browser, and it speaks the pipe: JSON
messages, each ended by a NUL, read on descriptor 3 and written on descriptor 4. So a test can have
it answer, hang, die, talk without end or tell of something a page did, on a machine with no
browser.

**The plan.** `stand_in` writes a program and its plan, a JSON file that says what it does:
`says` is what it writes as it starts, `{profile}` in it its profile's folder, and `exit` the code
it then ends with; `events` are told once
a page has loaded, each a method, its params and whether it is the page's own or the browser's;
`answers` holds what it answers a method with, by its name, in place of its own;
`ignores_close` keeps it running when it is asked to close. A `fault` names a method and what
happens at it: `hang`, `die`, `garbage`, `refuse`, `empty` or `flood`, with `says` where it dies, or
`move`, where the page moves away and the call is never answered.

**What it leaves.** Each line of its log is a JSON message: its process, its group, its flags and
the names of its environment first, then each call it was sent, and the helper it starts where it
hangs.

It runs alone, by path, so it reads only the standard library."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any

READS, WRITES = 3, 4

#: How long a hang lasts: past any limit a test sets, and short of leaving a process behind.
HANG_SECONDS = 60

VERSION = "Stand-in/1.2.3"

#: The ids it gives a page it opens, and the frame a tab's page is.
CONTEXT, TAB, SESSION = "context", "tab", "session"


def stand_in(folder: Path, **plan: Any) -> Path:
    """Write the program in `folder`, with `plan`, and give its path."""
    folder.mkdir(parents=True)
    plan_file = folder / "plan.json"
    plan_file.write_text(json.dumps({"log": str(folder / "log.jsonl"), **plan}), encoding="utf-8")
    program = folder / "browser"
    program.write_text(
        f'#!/bin/sh\nexec "{sys.executable}" -I "{__file__}" "{plan_file}" "$@"\n',
        encoding="utf-8",
    )
    program.chmod(0o755)
    return program


def logged(program: Path) -> list[dict[str, Any]]:
    """What the program logged, each line a message."""
    log = program.parent / "log.jsonl"
    if not log.exists():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


def called(program: Path, method: str) -> list[dict[str, Any]]:
    """The params of each call of `method` the program was sent."""
    return [each.get("params", {}) for each in logged(program) if each.get("method") == method]


class _Browser:
    def __init__(self, plan: Mapping[str, Any]) -> None:
        self.plan = plan
        self.fault = plan.get("fault", {})
        self.navigation: Mapping[str, Any] = {}

    def log(self, message: Mapping[str, Any]) -> None:
        with open(self.plan["log"], "a", encoding="utf-8") as log:
            log.write(json.dumps(message) + "\n")

    def send(self, message: Any) -> None:
        data = json.dumps(message).encode() + b"\0"
        while data:
            data = data[os.write(WRITES, data) :]

    def tell(self, method: str, params: Mapping[str, Any], *, by_page: bool = True) -> None:
        session = {"sessionId": SESSION} if by_page else {}
        self.send({"method": method, "params": params, **session})

    def serve(self) -> None:
        held = b""
        while data := os.read(READS, 1 << 16):
            held += data
            while b"\0" in held:
                raw, _, held = held.partition(b"\0")
                self.answer(json.loads(raw))

    def answer(self, message: Mapping[str, Any]) -> None:
        self.log(message)
        method, params = message["method"], message.get("params", {})
        if self.fault.get("method") == method:
            self.strike(message)
        elif method == "Browser.close":
            if not self.plan.get("ignores_close"):
                sys.exit(0)
        elif method == "Target.createTarget":
            target = {"targetId": TAB, "type": "page", "url": "", "browserContextId": CONTEXT}
            told = {"sessionId": SESSION, "targetInfo": target, "waitingForDebugger": True}
            self.tell("Target.attachedToTarget", told, by_page=False)
            self.reply(message, {"targetId": TAB})
        elif method == "Page.navigate":
            self.navigation = message
            self.tell(
                "Fetch.requestPaused",
                {
                    "requestId": "its own",
                    "request": {"url": params["url"]},
                    "resourceType": "Document",
                    "frameId": TAB,
                },
            )
        elif method == "Fetch.continueRequest" and params["requestId"] == "its own":
            self.reply(message, {})
            self.reply(self.navigation, {"frameId": TAB, "loaderId": "loader"})
            frame = {"id": TAB, "url": self.navigation["params"]["url"]}
            self.tell("Page.frameNavigated", {"frame": frame})
            self.tell("Page.frameStoppedLoading", {"frameId": TAB})
            for told, its_params, by_page in self.plan.get("events", []):
                self.tell(told, its_params, by_page=by_page)
        else:
            self.reply(message, self.result(method))

    def reply(self, message: Mapping[str, Any], result: Mapping[str, Any]) -> None:
        self.send({"id": message["id"], "result": result})

    def result(self, method: str) -> dict[str, Any]:
        """What it answers a call with nothing to do."""
        return {
            "Browser.getVersion": {"product": VERSION},
            "Target.createBrowserContext": {"browserContextId": CONTEXT},
            "Page.createIsolatedWorld": {"executionContextId": 7},
            "Runtime.callFunctionOn": {"result": {"type": "string", "value": "an answer"}},
            **self.plan.get("answers", {}),
        }.get(method, {})

    def strike(self, message: Mapping[str, Any]) -> None:
        kind = self.fault["kind"]
        if kind == "hang":
            # A helper of its own, which the end of its process group ends too.
            helper = subprocess.Popen(["/bin/sleep", str(HANG_SECONDS)])
            self.log({"helper": helper.pid})
            time.sleep(HANG_SECONDS)
        elif kind == "die":
            sys.stderr.write(self.fault.get("says", ""))
            sys.stderr.flush()
            os._exit(1)
        elif kind == "garbage":
            os.write(WRITES, b"this is no message\0")
        elif kind == "refuse":
            self.send({"id": message["id"], "error": {"code": 1, "message": "not today"}})
        elif kind == "empty":
            self.reply(message, {})
        elif kind == "move":
            self.tell("Page.frameNavigated", {"frame": {"id": TAB, "url": "about:blank"}})
        elif kind == "flood":
            until = time.monotonic() + HANG_SECONDS
            said = {"args": [{"type": "string", "value": "again"}]}
            while time.monotonic() < until:
                self.tell("Runtime.consoleAPICalled", said)


def main() -> None:
    plan = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    browser = _Browser(plan)
    here = {"process": os.getpid(), "group": os.getpgrp()}
    browser.log({**here, "flags": sys.argv[2:], "environment": sorted(os.environ)})
    profile = next(flag for flag in sys.argv if flag.startswith("--user-data-dir="))
    sys.stderr.write(plan.get("says", "").replace("{profile}", profile.partition("=")[2]))
    sys.stderr.flush()
    if "exit" in plan:
        sys.exit(plan["exit"])
    browser.serve()


if __name__ == "__main__":
    main()
