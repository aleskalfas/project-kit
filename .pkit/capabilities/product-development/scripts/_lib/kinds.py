"""The fields of each kind of record the person writes in words, in their files' order (DEC-002
points 5 and 8; DEC-001 point 4): a principle; a product's intended experience, which also names the
factors and principles it answers; a quality the product must have for that interaction; and a
factor of the product's context other than a principle, of one of three kinds. Which factors bear on
the product, and the intended experience, are the person's judgements (DEC-001 point 3): a factor's
statement is marked as such, and the intended experience is one whole, which its command takes the
person's word for on each change."""

from __future__ import annotations

from _lib import ids, layout
from _lib.words import Field, Words

PRINCIPLE = Words(
    layout.PRINCIPLE,
    {
        "title": Field("title", "A short name for the principle."),
        "statement": Field("in one sentence", "The principle in one sentence."),
        "field": Field("field", "The field it belongs to, such as the psychology of habits."),
        "in-full": Field("in full", "The principle stated in full.", optional=True),
        "mechanism": Field(
            "why it works", "Why it works: the mechanism through which it acts on people."
        ),
        "where-it-holds": Field(
            "where it holds",
            "The people, settings and times it is known to hold for, and where it does not.",
            optional=True,
        ),
    },
)

EXPERIENCE = Words(
    layout.EXPERIENCE,
    {
        "intended": Field(
            "intended",
            "What the product means its people to feel, understand or be able to do.",
        ),
        "interaction": Field(
            "the interaction", "The interaction between them and the product that brings it about."
        ),
    },
)

#: The keys under which an intended experience keeps the factors and principles it answers, each
#: with the namespace its references name.
ANSWERS = {"factors": ids.FACTOR_NAMESPACE, "principles": ids.PRINCIPLE_NAMESPACE}

QUALITY = Words(
    layout.QUALITY,
    {
        "title": Field("title", "The quality in a word or a few, such as forgiving."),
        "statement": Field(
            "in one sentence", "What it asks of the product in that interaction, in one sentence."
        ),
    },
)

#: The kinds of a factor other than a principle (DEC-001 point 4), with what each is.
FACTOR_KINDS = {
    "change": "a change under way in technology, the economy or society",
    "shift": "a shift in what people do",
    "condition": "a condition true today that may not last",
}

FACTOR = Words(
    layout.FACTOR,
    {
        "title": Field("title", "A short name for the factor."),
        "statement": Field(
            "in one sentence", "The factor in one sentence, for this product now.", judged=True
        ),
        "kind": Field(
            "kind",
            "What kind of factor it is: "
            + "; ".join(f"`{name}`, {said}" for name, said in FACTOR_KINDS.items())
            + ".",
            choices=tuple(FACTOR_KINDS),
        ),
    },
)
