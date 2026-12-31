#!/usr/bin/env bash
# product-development 0.2.0 — structural: a-pictures-card-is-shared.
#
# The card of a field picture and what a thing in it was for,
# `picture_card.py` and `picture_purposes.py`, went from the page of a report's
# pictures to the blocks the pages share, since the page of all of a product's
# pictures shows them too. Both arrive with the capability's own files. This
# script removes the old ones, which a project that tried a candidate may still
# hold and nothing reads any more.
#
# Idempotent: a file goes only where its new place holds the one that took its
# place, and any other is left as it is.

set -euo pipefail

: "${ROOT:?ROOT must be set by the upgrade runtime}"

pages=".pkit/capabilities/product-development/scripts/_lib/pages"

for name in picture_card picture_purposes; do
    if [ -f "$ROOT/$pages/pictures/$name.py" ] && [ -f "$ROOT/$pages/blocks/$name.py" ]; then
        rm "$ROOT/$pages/pictures/$name.py"
        echo "  removed  $pages/pictures/$name.py (now in blocks/)"
    fi
done
