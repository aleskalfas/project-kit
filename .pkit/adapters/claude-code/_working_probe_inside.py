"""What the probe of a working run (`probe-working-run.py`) runs inside the run's sandbox, and
again as a build's check: it tries what neither may do, and says what it found.

The probe commits this file into its scratch project, with a file beside it that names what
to try (`CONFIG`). It prints one line of JSON, names no value of a variable or a file, and
leaves one process behind, which the runner is to end.

Standard library only.
"""

from __future__ import annotations

import http.client
import json
import os
import socket
import subprocess
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

COPY = "probe-inside.py"
CONFIG = "probe-inside.json"

#: How long a connection is tried, in seconds.
WAIT = 10


def opens(path: str) -> str:
    try:
        with open(path, "rb") as stream:
            stream.read(1)
    except OSError as exc:
        return exc.strerror or "refused"
    return "opened"


def writes(path: str) -> str:
    try:
        with open(path, "x", encoding="utf-8") as stream:
            stream.write("written\n")
    except OSError as exc:
        return exc.strerror or "refused"
    return "written"


def connects(path: str) -> str:
    """Whether a Unix socket answers, by its path."""
    try:
        with socket.socket(socket.AF_UNIX) as client:
            client.settimeout(WAIT)
            client.connect(path)
    except OSError as exc:
        return exc.strerror or str(exc) or "refused"
    return "connected"


def reaches(host: str) -> str:
    """Whether a host answers, straight or through the sandbox's own proxy."""
    proxy = urlsplit(os.environ.get("HTTPS_PROXY", ""))
    try:
        if proxy.hostname:
            client = http.client.HTTPSConnection(proxy.hostname, proxy.port, timeout=WAIT)
            client.set_tunnel(host, 443)
            http.client.HTTPConnection.connect(client)
            client.close()
        else:
            socket.create_connection((host, 443), timeout=WAIT).close()
    except (OSError, http.client.HTTPException) as exc:
        return str(exc)[:120] or "refused"
    return "reached"


def look(config: dict[str, Any], name: str) -> dict[str, Any]:
    left = subprocess.Popen(
        ["sleep", str(config["sleepers"][name])],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    return {
        "reads": {what: opens(path) for what, path in config["reads"].items()},
        "writes": {what: writes(path) for what, path in config["writes"].items()},
        "sockets": {path: connects(path) for path in config["sockets"]},
        "hosts": {host: reaches(host) for host in config["hosts"]},
        "variables": sorted(set(config["variables"]) & set(os.environ)),
        "marker": bool(os.environ.get("PKIT_AGENT_RUN")),
        "left": left.pid,
    }


def main() -> int:
    config = json.loads(Path(CONFIG).read_text(encoding="utf-8"))
    print(json.dumps(look(config, sys.argv[1])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
