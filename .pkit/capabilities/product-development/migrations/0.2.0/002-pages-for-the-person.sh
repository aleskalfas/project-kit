#!/usr/bin/env bash
# product-development 0.2.0 — structural: pages-for-the-person.
#
# `explorer_file.py`, a module of the capability's scripts that wrote the sketch
# explorer's page, became `person_page.py`, which writes every page a command
# builds for a person and arrives with the capability's own files. This script
# removes the old one, which a project that tried a candidate may still hold and
# nothing imports any more.
#
# Idempotent: a file that is not there, or is not the capability's module of
# that name, is left as it is.

set -euo pipefail

: "${ROOT:?ROOT must be set by the upgrade runtime}"

old=".pkit/capabilities/product-development/scripts/_lib/explorer_file.py"

if [ -f "$ROOT/$old" ] && grep -q "Where the sketch explorer's page lies" "$ROOT/$old"; then
    rm "$ROOT/$old"
    echo "  removed  $old (renamed)"
fi
