#!/usr/bin/env bash
# product-development 0.2.0 — structural: lines-not-views.
#
# Three modules of the capability's scripts called a command's output a view,
# a word that now means one drawing of an element (DEC-008). Each was renamed:
# `views.py`, `element_views.py` and `shaping_views.py` became
# `record_lines.py`, `element_lines.py` and `shaping_lines.py`, which arrive
# with the capability's own files. This script removes the old ones, which a
# project that tried a candidate may still hold and nothing imports any more.
#
# Idempotent: a file that is not there, or is not the capability's module of
# that name, is left as it is.

set -euo pipefail

: "${ROOT:?ROOT must be set by the upgrade runtime}"

lib=".pkit/capabilities/product-development/scripts/_lib"

for name in views element_views shaping_views; do
    old="$ROOT/$lib/$name.py"
    if [ -f "$old" ] && grep -q "the read-only commands" "$old"; then
        rm "$old"
        echo "  removed  $lib/$name.py (renamed)"
    fi
done
