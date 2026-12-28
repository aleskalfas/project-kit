#!/usr/bin/env bash
# Backbone migration 3.0.0 — resource: move-delegate-name.
#
# The delegation setting names the delegate, no longer `friction.delegate`
# (COR-072 point 10; ADR-126 point 8). A project that named one before has its
# name moved into the setting, at the level that hands on what the old key did.
#
# What it reads, and what it writes:
#   - The plan is the backbone's: `pkit delegation move-plan --json`, a reading
#     command (the lifecycle README, "Script contract"). It gives the
#     configuration's new text, every other byte kept, and what to tell the
#     person. The script writes that text with python3's standard library and
#     imports no backbone.
#   - Where the file holds no `delegation` block, the text gains one with
#     `level: answer` and the delegate. Where it holds one, its level stays.
#   - Where the two places name two agents, or no exact edit fits the file, it
#     writes nothing, and says what a person does.
#
# Safe over any state (COR-010). Its one sign is a name in the old key, which a
# person wrote. It names no delegate of its own and adds no missing default. The
# file is written only while it still holds the bytes the plan read.
#
# Idempotent: once moved, the old key is gone, so a second run writes nothing.
#
# Never fails the upgrade: where pkit or python3 is missing, or the plan cannot
# be read, it moves nothing and warns. `pkit validate` then fails the old key.

set -euo pipefail

# ROOT is the adopter's project root, provided by the runtime.
: "${ROOT:?ROOT must be set by the upgrade runtime}"

warn_and_stop() {
    echo "  [warn] the delegate's name was not looked for: $1"
    echo "         \`pkit delegation move-plan\` shows the move; run this migration again to make it"
    exit 0
}

if ! command -v pkit >/dev/null 2>&1; then
    warn_and_stop "no pkit on PATH, so the backbone's plan cannot be read"
fi
if ! command -v python3 >/dev/null 2>&1; then
    warn_and_stop "no python3 on PATH to read the backbone's plan"
fi

plan="$(cd "$ROOT" && pkit delegation move-plan --json 2>/dev/null)" || plan=""

# `-I` keeps the project's root, the working folder, off the import path, so no
# file there shadows a standard module.
APPLY=$(cat <<'PYEOF'
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

CONFIG = ".pkit/project/config.yaml"

try:
    document = json.loads(sys.stdin.read())
except ValueError:
    document = None
if (
    not isinstance(document, dict)
    or document.get("schema_version") != 1
    or document.get("report") != "delegation-move-plan"
    or document.get("path") != CONFIG
    or not isinstance(document.get("says"), list)
):
    print("UNREADABLE")
    raise SystemExit(0)


def tell(mark, lines):
    """Each line of the report, a character that is not printable escaped: a name is the
    project's text, and must not start a line of its own."""
    for index, line in enumerate(lines):
        shown = "".join(ch if ch.isprintable() else ascii(ch)[1:-1] for ch in str(line))
        print(f"  {mark if index == 0 else ' ' * len(mark)} {shown}")


action = document.get("action")
if action == "nothing":
    tell("[skip]", document["says"])
    raise SystemExit(0)
text = document.get("text")
if action not in ("move", "remove") or not isinstance(text, str):
    tell("[warn]", document["says"])
    raise SystemExit(0)

target = Path(sys.argv[1]) / CONFIG
try:
    if target.is_symlink():
        tell("[warn]", [f"{CONFIG} is a link, so nothing was written; move the name by hand"])
        raise SystemExit(0)
    if hashlib.sha256(target.read_bytes()).hexdigest() != document.get("sha256"):
        tell("[warn]", [f"{CONFIG} changed since the plan read it; run the migration again"])
        raise SystemExit(0)
    mode = target.stat().st_mode & 0o7777
    descriptor, temporary = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.")
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(text.encode("utf-8"))
        os.chmod(temporary, mode)
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
except OSError as error:
    tell("[warn]", [f"{CONFIG} could not be written ({error}); run the migration again"])
    raise SystemExit(0)
tell("[ok]", document["says"])
PYEOF
)

result="$(printf '%s' "$plan" | python3 -I -c "$APPLY" "$ROOT")" || result="UNREADABLE"

if [ "$result" = "UNREADABLE" ]; then
    warn_and_stop "the plan did not read: the command failed, or this script runs by hand under another pkit"
fi

printf '%s\n' "$result"
