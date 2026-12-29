"""The fields of each kind of record the person writes in words, in their files' order, and what
each kind names among the location's records (DEC-002 points 5, 8 and 9; DEC-001 point 4): a
principle; a product's intended experience, which also names the factors and principles it answers;
a quality the product must have for that interaction; a factor of the product's context other than a
principle, of one of three kinds; a principle use, the argument that its principle works in the
product; a product choice, which names the principle uses, qualities and factors it rests on; an
exploration, its task and its purpose (DEC-005 point 1); and a shaping point, its question and what
settles it, and a variation, its idea, with what a shaping point names (DEC-006 points 2 and 4);
an element, its purpose and how it works, with its container, what a scene element stands for, and
the elements a shaping point or a product choice concerns (DEC-007 point 3); and a sketch request,
the question its sketch answers, what it serves, the elements to draw and those a behaviour note
names (DEC-007 point 5).
Which factors bear on the product, the intended experience, a principle use's argument and what a
product choice rests on are the person's judgements (DEC-001 point 3): a field that holds one is
marked as such, and the intended experience and an exploration are each one whole, which its command
takes the person's word for."""

from __future__ import annotations

from _lib.common import ids, layout
from _lib.records.references import Refs
from _lib.records.words import Field, Words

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

#: The elements a shaping point or a product choice concerns, which it does not rest on (DEC-007
#: point 3).
CONCERNS = Refs(
    "elements",
    {"elements": ids.ELEMENT_NAMESPACE},
    "The elements of this product it concerns, by their ids, which it does not rest on.",
    empty=True,
    reads="concerning",
)

#: What each kind of record names among the location's records, by its kind.
NAMES = {
    ids.EXPERIENCE_NAMESPACE: (ANSWERS,),
    ids.PRINCIPLE_USE_NAMESPACE: (USES,),
    ids.CHOICE_NAMESPACE: (RESTS, CONCERNS),
}

#: How deep an exploration's task goes (DEC-005 point 1), with what each is.
DEPTHS = {"overview": "an overview", "deep-dive": "a deep dive"}

#: An exploration's words: its task, which researchers are given, and its purpose, which
#: is never given to one (DEC-005 point 1). The person's yes to them all writes it, once.
EXPLORATION = Words(
    layout.EXPLORATION,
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

#: The fields of an exploration's task, which researchers are given.
TASK = ("field", "cover", "depth", "bounds")

#: A shaping point's words: its question, written once, and, while it is open, a note of where it
#: stands (DEC-006 point 2).
SHAPING_POINT = Words(
    layout.SHAPING_POINT,
    {
        "question": Field(
            "question",
            "The question, in a sentence, such as how fast the mechanic must reach the rider. It "
            "is written once: a changed question is a new shaping point.",
        ),
        "note": Field(
            "note",
            "Where the open question stands, such as being tried in a variation.",
            optional=True,
        ),
    },
)

#: What settling a shaping point takes: the answer, one of its options or another, and why
#: (DEC-006 point 2).
SETTLING = Words(
    layout.SHAPING_POINT,
    {
        "answer": Field("answer", "The answer, one of its options or another, in a sentence."),
        "why": Field("why", "Why it is the answer, in your words."),
    },
)

#: Why a state is set, or an element is changed: setting aside a shaping point or a variation,
#: opening a shaping point again, or trying a variation again, folding it in or splitting it off
#: (DEC-006 points 2 to 6); each change to an element, and its retirement (DEC-007 point 3);
#: withdrawing a sketch request (DEC-007 point 5); and setting a sketch or one of its behaviour
#: notes aside, or taking a sketch up again (DEC-007 points 1 and 4).
WHY = Words(layout.SHAPING_POINT, {"why": Field("why", "Why, in your words.")})

#: A variation's words: its idea, one way of carrying the product's idea out (DEC-006 point 4).
VARIATION = Words(
    layout.VARIATION,
    {
        "idea": Field(
            "idea",
            "Its idea in a sentence or two, such as a mechanic on a cargo bike, reaching riders "
            "where a van cannot park.",
        ),
    },
)

#: The variations a shaping point belongs to, none for a skeleton point.
BELONGS = Refs(
    "variation",
    {"variations": ids.VARIATION_NAMESPACE},
    "The variations of the product it belongs to, by their ids; left out, it is the skeleton's.",
)

#: The skeleton point a variation's shaping point replaces.
REPLACES = Refs(
    "replaces",
    {"replaces": ids.SHAPING_POINT_NAMESPACE},
    "The skeleton point it replaces in its variations, by its id; given only with --variation.",
    single=True,
)

#: The qualities a settled shaping point answers (DEC-006 point 7).
ANSWERED = Refs(
    "qualities",
    {"qualities": ids.QUALITY_NAMESPACE},
    "The qualities of the product its answer answers, by their ids; it rests on each.",
    empty=True,
)

#: An element's words: its purpose, and how it works, written once it is known (DEC-007 point 3).
ELEMENT = Words(
    layout.ELEMENT,
    {
        "purpose": Field(
            "purpose",
            "What it is for, for the product's people or for the product, such as to tell the "
            "rider that the mechanic has arrived.",
        ),
        "how-it-works": Field(
            "how it works",
            "How it works, once that is known, such as sounding once when the van stops at the "
            "meeting spot.",
            optional=True,
        ),
    },
)

#: The element that contains an element; one that names none is a root of the tree.
CONTAINER = Refs(
    "container",
    {"container": ids.ELEMENT_NAMESPACE},
    "The element of this product that contains it, by its id.",
    single=True,
)

#: The factor of the product's context a scene element stands for, a principle being one of them
#: (DEC-001 point 4; DEC-007 point 3).
STANDS_FOR = Refs(
    "stands-for",
    {"factor": ids.FACTOR_NAMESPACE, "principle": ids.PRINCIPLE_NAMESPACE},
    "For a scene element, the factor of the product's context it stands for, a principle among "
    "them, by its id.",
    single=True,
)

#: What a sketch request says in words of its own: the question its sketch answers (DEC-007 point
#: 1).
SKETCH_REQUEST = Words(
    layout.SKETCH_REQUEST,
    {
        "question": Field(
            "question",
            "The one question the sketch answers, in your words, such as how the rider sees the "
            "mechanic coming.",
        ),
    },
)

#: What a request that draws a sketch again says in words of its own (DEC-007 point 5).
REDRAW = Words(
    layout.SKETCH_REQUEST,
    {
        "asks": Field(
            "asks",
            "What you ask to change, in your words, such as showing the soonest slot first.",
        ),
    },
)

#: The shaping point or the variation a sketch request serves; one that serves neither serves the
#: product as a whole (DEC-007 point 1).
SERVES = Refs(
    "serves",
    {"shaping-point": ids.SHAPING_POINT_NAMESPACE, "variation": ids.VARIATION_NAMESPACE},
    "What the sketch serves, by its id: one shaping point or one variation of the product, or the "
    "product itself, for the product as a whole.",
    single=True,
)

#: The elements a sketch request asks to draw, each bringing all it contains (DEC-007 point 5).
DRAWS = Refs(
    "elements",
    {"elements": ids.ELEMENT_NAMESPACE},
    "The elements of the product to draw, by their ids, one at least. Each brings every element "
    "it contains, at any depth.",
    reads="drawing",
)

#: The elements a request that draws a sketch again asks to be drawn without looking at their views
#: (DEC-008 point 4).
AFRESH = Refs(
    "afresh",
    {"afresh": ids.ELEMENT_NAMESPACE},
    "The elements to draw afresh, by their ids, without looking at how they were drawn.",
    reads="drawing afresh",
)

#: The elements a behaviour note of a sketch request names (DEC-007 point 4).
INVOLVES = Refs(
    "note",
    {"elements": ids.ELEMENT_NAMESPACE},
    "A behaviour note: how something in the sketch should work, in your words, then the ids of the "
    "elements it involves, one at least, each among those the request brings. Give it once for "
    "each note.",
    reads="naming",
)
