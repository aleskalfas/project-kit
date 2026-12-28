#!/usr/bin/env bash
# product-development 0.2.0 — structural: the-page-of-real-life-moves-its-styles.
#
# The two styles of the page of a product's field places, `places.css` and
# `models.css` in `pictures/`, are now one, `pages/places.css`, which arrives
# with the capability's own files. This script removes the old ones, which a
# project that tried a candidate may still hold and no page takes any more. It
# knows each by a line every candidate's has.
#
# Idempotent: a file that is not there, or is not the capability's style, is
# left as it is.

set -euo pipefail

: "${ROOT:?ROOT must be set by the upgrade runtime}"

old=".pkit/capabilities/product-development/pictures"

remove() {
    if [ -f "$ROOT/$old/$1" ] && grep -qF "$2" "$ROOT/$old/$1"; then
        rm "$ROOT/$old/$1"
        echo "  removed  $old/$1 (part of pages/places.css)"
    fi
}

remove places.css ".steps>li::before{content:counter(step);"
remove models.css "/* The two views of a field's models: each control across them, and each with all its controls. */"
