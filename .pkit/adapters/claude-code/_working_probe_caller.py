"""The caller of each run the probe of a working run starts (`probe-working-run.py`), a
process of its own, as a build's is (ADR-073 point 5): it starts one `pkit` command, answers
each thing the exchange tells it of, and keeps what the command answered.

`_working_probe_caller.py <plan.json>`, where the plan names the command's words, its folder,
its standard input, and the files to keep the events and the answer in. Where the plan names a
file to wait for, it lets the run go on only once the probe has written that file.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

#: What stands in the command's words for the exchange's descriptor.
EXCHANGE = "{exchange}"

WAIT_SECONDS = 60


def answer(end: socket.socket, plan: dict[str, Any]) -> None:
    with end, end.makefile("rb") as lines, open(plan["told"], "ab") as told:
        for line in lines:
            told.write(line)
            told.flush()
            if json.loads(line)["event"] == "run" and plan.get("until"):
                ends = time.monotonic() + WAIT_SECONDS
                while not os.path.exists(plan["until"]) and time.monotonic() < ends:
                    time.sleep(0.1)
            end.sendall(b'{"go": true}\n')


def main() -> int:
    plan = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    ours, theirs = socket.socketpair()
    threading.Thread(target=answer, args=(ours, plan), daemon=True).start()
    done = subprocess.run(
        [word.replace(EXCHANGE, str(theirs.fileno())) for word in plan["command"]],
        cwd=plan["folder"],
        input=plan["given"].encode("utf-8"),
        capture_output=True,
        pass_fds=(theirs.fileno(),),
        check=False,
    )
    theirs.close()
    kept = Path(plan["answer"])
    part = kept.with_name(kept.name + ".part")
    part.write_text(
        json.dumps(
            {
                "exit": done.returncode,
                "output": done.stdout.decode("utf-8", errors="replace"),
                "errors": done.stderr.decode("utf-8", errors="replace")[-4000:],
            }
        ),
        encoding="utf-8",
    )
    os.replace(part, kept)
    return 0


if __name__ == "__main__":
    sys.exit(main())
