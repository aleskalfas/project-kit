#!/usr/bin/env bash
# product-development 0.2.0 — structural: the-page-of-pictures-moves-its-style.
#
# The style of the page of a report's pictures went from `pictures/page.css` to
# `pages/pictures.css`, which arrives with the capability's own files. This
# script removes the old one, which a project that tried a candidate may still
# hold and no page takes any more. It knows it by how it opens, in the
# candidates and since the pages share one base.
#
# Idempotent: a file that is not there, or is not the capability's style, is
# left as it is.

set -euo pipefail

: "${ROOT:?ROOT must be set by the upgrade runtime}"

old=".pkit/capabilities/product-development/pictures/page.css"
opens="^(:root\{color-scheme:light;--ink:|/\* What the page of a report's pictures has of its own)"

if [ -f "$ROOT/$old" ] && head -n 1 "$ROOT/$old" | grep -qE "$opens"; then
    rm "$ROOT/$old"
    echo "  removed  $old (now pages/pictures.css)"
fi
