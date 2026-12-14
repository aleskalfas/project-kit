"""The fields of each kind of record the person writes in words, in their files' order, and what
each kind names among the location's records (DEC-002 points 5, 8 and 9; DEC-001 point 4): a
principle; a product's intended experience, which also names the factors and principles it answers;
a quality the product must have for that interaction; a factor of the product's context other than a
principle, of one of three kinds; a principle use, the argument that its principle works in the
product; a product choice, which names the principle uses, qualities and factors it rests on; and a
research assignment, its task and its purpose (DEC-005 point 1). Which factors bear on the product,
the intended experience, a principle use's argument and what a product choice rests on are the
person's judgements (DEC-001 point 3): a field that holds one is marked as such, and the intended
experience and a research assignment are each one whole, which its command takes the person's word
for."""

from __future__ import annotations

from _lib import ids, layout
from _lib.references import Refs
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

#: The factors and principles an intended experience answers.
ANSWERS = Refs(
    "answers",
    {"factors": ids.FACTOR_NAMESPACE, "principles": ids.PRINCIPLE_NAMESPACE},
    "The factors of this product and the principles it answers, by their ids, replacing those it "
    "answered; given with no id, it answers none.",
    empty=True,
)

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

PRINCIPLE_USE = Words(
    layout.PRINCIPLE_USE,
    {
        "mechanism": Field(
            "why it works here",
            "In this product's setting, the mechanism through which its product choices work on "
            "people.",
            judged=True,
        ),
        "outcome": Field(
            "the outcome expected", "The outcome expected in this product's setting.", judged=True
        ),
    },
)

#: The principle a principle use uses, fixed once it is started.
USES = Refs(
    "principle",
    {"principle": ids.PRINCIPLE_NAMESPACE},
    "The principle it uses, by its id, such as `habits-lab--pri-007`.",
    single=True,
)

CHOICE = Words(
    layout.CHOICE,
    {
        "title": Field("title", "A short name for the product choice."),
        "statement": Field(
            "in one sentence",
            "One thing the product is or does, in one sentence, such as the home screen showing "
            "progress first.",
        ),
    },
)

#: The principle uses, qualities and factors a product choice rests on.
RESTS = Refs(
    "rests-on",
    {
        "principle-uses": ids.PRINCIPLE_USE_NAMESPACE,
        "qualities": ids.QUALITY_NAMESPACE,
        "factors": ids.FACTOR_NAMESPACE,
    },
    "The principle uses, qualities and factors of this product it rests on, by their ids, one at "
    "least; given on a change, they replace those it rested on.",
)

#: What each kind of record names among the location's records, by its kind.
NAMES = {
    ids.EXPERIENCE_NAMESPACE: ANSWERS,
    ids.PRINCIPLE_USE_NAMESPACE: USES,
    ids.CHOICE_NAMESPACE: RESTS,
}

#: How deep a research assignment's task goes (DEC-005 point 1), with what each is.
DEPTHS = {"overview": "an overview", "deep-dive": "a deep dive"}

#: A research assignment's words: its task, which researchers are given, and its purpose, which
#: is never given to one (DEC-005 point 1). The person's yes to them all writes it, once.
ASSIGNMENT = Words(
    layout.ASSIGNMENT,
    {
        "field": Field(
            "field", "The field the product draws on, such as how e-bike batteries and motors fail."
        ),
        "cover": Field(
            "what to cover",
            "What to cover in it, such as what fails, how often, and what can be mended without a "
            "workshop.",
        ),
        "depth": Field(
            "depth",
            "How deep: " + "; ".join(f"`{name}`, {said}" for name, said in DEPTHS.items()) + ".",
            choices=tuple(DEPTHS),
        ),
        "bounds": Field(
            "bounds",
            "The bounds, such as periods, generations or kinds: the makes sold in the last ten "
            "years.",
            optional=True,
        ),
        "purpose": Field(
            "purpose",
            "What the research is for, such as to decide what the van carries: for you and the "
            "guide alone, never given to a researcher.",
        ),
    },
)

#: The fields of a research assignment's task, which researchers are given.
TASK = ("field", "cover", "depth", "bounds")
