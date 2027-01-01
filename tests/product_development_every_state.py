"""The café's two field places with a fact review beside each, as product-development's tests of the
pages find them (DEC-017 point 5): every state a statement, a mark, another name or a step of how
pieces worked together can have, with passages nobody read, the person's whys, and what they left
out of a part of the account, of a used thing and of how its pieces worked together."""

from __future__ import annotations

from typing import Any

from tests import product_development_world as pd
from tests.product_development_field_place import EVIDENCE, PLACE, lay
from tests.product_development_models import GAGGIA, TILL, side, till, with_models
from tests.product_development_place_review import judgeable, reviewed
from tests.product_development_world import World, write

#: Where each state stands in the barista's side.
PRESSED = "/used-things/0/purpose/0"  # on 2 sites
SPRING, BY_HAND = "/used-things/0/how-worked/0", "/used-things/0/how-worked/1"  # which disagree
CHAMBER = "/used-things/0/acted-on/0"  # no source that counts
FLEW_UP = "/used-things/0/went-wrong/0"  # not reviewed
NO_EFFECT = "/used-things/0/showed-effect"  # a mark that holds
NO_FAULT = "/used-things/1/went-wrong"  # a mark its review goes against
LONG_LEVER = "/used-things/5/how-worked/0"  # contested, the one thing said of the Gaggia

#: The person's words: why they kept the two, and what they left out, with why.
KEPT_LEVER = "The manual's drawing shows it, though its words do not."
KEPT_MARK = "The gauge that stuck was another bar's."
LEFT_OUT_STEP = "The barista wiped the steam tap after each cup."
LEFT_OUT_LEVER = "A worn seal let the water out at the lever's side."
LEFT_OUT_TOGETHER = "The chamber filled before the lever rose."
WHY_LEFT_OUT = "It has a place of its own, where it will be told."

#: How many passages nobody read for the barista moved.
UNREAD = 3


def _word(**entry: Any) -> dict[str, Any]:
    return {**entry, "by": pd.PERSON, "at": "2027-01-02T11:00:00+01:00"}


def left_out(part: str, words: str) -> list[dict[str, Any]]:
    """One thing the person left out of the `part`, as the file keeps it."""
    return [_word(part=part, words=words, why=WHY_LEFT_OUT)]


def every_state() -> dict[str, Any]:
    """The barista's side with the person's whys."""
    place = side()
    place["account"]["left-out"] = left_out("steps", LEFT_OUT_STEP)
    lever, gauge, _, _, pressing, moved, _ = place["used-things"]
    lever["purpose"][0]["sources"].append("repair-notes")
    lever["left-out"] = left_out("went-wrong", LEFT_OUT_LEVER)
    gauge["kept-against"] = [_word(part="went-wrong", mark="not-found", why=KEPT_MARK)]
    pressing["left-out"] = left_out("worked-together", LEFT_OUT_TOGETHER)
    worked = moved["how-worked"][0]
    kept = {"part": "how-worked", "words": worked["words"], "why": KEPT_LEVER}
    moved["kept-against"] = [_word(**kept, models=[GAGGIA], sources=worked["sources"])]
    return place


@pd.set_up_once
def with_every_state(here: World) -> None:
    """The café with its models, each passage read on a site of its own, and its places reviewed."""
    with_models(here)
    evidence = here.read(EVIDENCE)
    for record in evidence["records"]:
        record["source_url"] = f"https://{record['id']}.example/page"
    write(here.root, EVIDENCE, evidence)
    lay(here, every_state())
    lay(here, till())
    passages = len(evidence["records"])
    by_hand = judgeable(here, PLACE)[BY_HAND].key.sha256
    reviewed(
        here,
        PLACE,
        {
            SPRING: {"disagrees_with": (by_hand,)},
            CHAMBER: {"verdict": "no-source", "said_by": ()},
            FLEW_UP: {"verdict": "not-judged", "said_by": ()},
            NO_FAULT: {"verdict": "contradicted"},
            LONG_LEVER: {"verdict": "says-more"},
        },
        {6: {"read": passages - UNREAD}},
    )
    reviewed(here, TILL)
