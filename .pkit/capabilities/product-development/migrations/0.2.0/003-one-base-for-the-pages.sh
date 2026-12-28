#!/usr/bin/env bash
# product-development 0.2.0 — structural: one-base-for-the-pages.
#
# Two modules of the capability's scripts went into others, which arrive with
# the capability's own files: `still_page.py`, the frame of the pages that only
# show, into `page_base.py`, and `picture_thing_lines.py`, the list of the
# things in a picture, into `picture_numbers.py`. This script removes the old
# ones, which a project that tried a candidate may still hold and nothing
# imports any more.
#
# Idempotent: a file that is not there, or is not the capability's module of
# that name, is left as it is.

set -euo pipefail

: "${ROOT:?ROOT must be set by the upgrade runtime}"

lib=".pkit/capabilities/product-development/scripts/_lib"

remove() {
    if [ -f "$ROOT/$lib/$1" ] && grep -q "$2" "$ROOT/$lib/$1"; then
        rm "$ROOT/$lib/$1"
        echo "  removed  $lib/$1 (part of $3)"
    fi
}

remove still_page.py "A page built for the person that only shows" page_base.py
remove picture_thing_lines.py "The things an agent named in a field picture" picture_numbers.py
