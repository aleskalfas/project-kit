#!/usr/bin/env bash
# visual-communication 0.5.0 — resource: libraries-by-owner-and-kind.
#
# The library folder keeps libraries by owner and kind (visual-communication DEC-084): each
# version of a library lies at its place, `<owner>/<kind word>/<version>/`, and no command of
# the capability reads a version of the earlier layout, `libraries/<name>/<version>/`. This
# migration moves each library folder of that layout to its place, as DEC-084 point 7
# decides, by the capability's own command, `pkit visual place-libraries`:
#
# - It acts only on a positive sign: a folder at the top of the library folder that the
#   location's list names as a library, and that holds version folders.
# - It moves each version folder whole, by a rename, a brand's base first: a shipped library
#   to the place its record of releases names, under `standard`; a project's library `<n>`
#   to `<n>/<kind word>`; a brand whose base is not shipped to `<base owner>/<n>/brand`.
# - It writes no byte of a library, piece, lock or list, and deletes nothing. A folder it
#   cannot place stays where it lies, and the command says why; every command of the
#   capability then names it, and the person moves it.
#
# Idempotent: a library at its place gives no sign, so a second run changes nothing, and a
# run cut short finishes on the next.
#
# Where no `pkit` answers, it warns and changes nothing, and the upgrade goes on: every
# command of the capability names each folder left in the earlier layout, and
# `pkit visual place-libraries` moves them once run. A move that fails stops the upgrade,
# naming the folder; every move before it stays made, and the upgrade run again finishes.

set -euo pipefail

# ROOT is the adopter's project root, provided by the runtime.
: "${ROOT:?ROOT must be set by the upgrade runtime}"

COMMAND="pkit visual place-libraries"

if ! command -v pkit >/dev/null 2>&1; then
    echo "  [warn] no library folder moved: no pkit on PATH"
    echo "         after the upgrade, run \`$COMMAND\`, which moves each to its place"
    exit 0
fi

cd "$ROOT"
pkit visual place-libraries | sed 's/^/  /'
