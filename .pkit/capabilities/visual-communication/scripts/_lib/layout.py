"""Components as data, and the values of one scene computed in reference order
(visual-communication DEC-001 points 4 and 6, DEC-005 points 1 to 3, DEC-010, DEC-011,
DEC-012).

**A component** is a mapping. Beside its binding (`pkit_schema`, `schema_version`) it holds:

- `status` and `about`;
- `fields`: the JSON Schema of the content it takes. The engine reads its `properties`. A
  field whose `type` is `array`, or a list of types holding it, is a list field. A field
  whose `type` is `string` alone, with no `enum`, `const` or `$ref`, may be marked
  `x-pkit-runs: [<word>, ...]`, the words of its run styles, the first the default: a
  field of runs, whose content is text, read as one run of the first word, or a list of
  runs, each text or `{text, style?, concept?}` (DEC-012 points 1 and 2). The mark lies on
  no schema below a field, and no `$ref` leads to it. A field of text alone, or a list of
  such texts, may be marked `x-pkit-paths: true`, on the same terms: it holds a path, or a
  list of paths, each naming a file of the repository from its root, which the check of
  the content finds, a list of paths holding texts and no items, so no part repeats over it
  or passes it on, and a text part shows it as one text, a path to a paragraph (DEC-056
  points 1 and 2). A field or a slot whose schema admits a list of entries that are not
  mappings, and carries neither mark, holds no items, runs or paths, which asks the
  component's releaser for attention (`list-unmarked`, point 5);
- `options`: each a list of words, the first the default; or `{item: <list field>}`,
  which names an item of that list by its id; or `{item: <list field>, point: true}`,
  which names an item and one of its exposed points, `{item: <id>, point: <name>}`. Such
  an option needs exactly one part that repeats over its list;
- `states`: each `{colour: <family>}`, or `{}` to keep the family;
- `colour`: the component's default colour family;
- `values`: named formulas, read by their name alone;
- `preferred`: `width` and `height`, the size it asks for;
- `physical-size`, on a page alone or a top whose layouts are its pages' forms alone:
  `{width: <mm>, height: <mm>}`, the trim size its pages print at, each a positive number
  (DEC-034 point 3). No formula reads it. The top asks for its height through it, never
  under `preferred`: the engine sets the height from the width it asks for and the size's
  proportion, wherever the top lies, and names itself as the height's source;
- `smallest-text`, on a top alone: the smallest text size of each medium its pages are made
  for, by the medium's word, one of `MEDIA` (DEC-055 points 2 and 3). Each is a fixed
  length, a positive number of px, or a share of the page, a formula that gives a length
  and reads only numbers and the size of the page a run lies on, `:page-width` and
  `:page-height`, which no other formula reads. It never switches, no brand gives it, and
  a fixed length for `paper` is refused on a top that declares a physical size, whose
  brand's width sets its print's scale. The check of a text's size reads it of the piece's
  top alone (`text_size`);
- `copy-carries-position`, on a top alone: `true` where the current copy of a piece it
  starts carries the piece's position in its series, `false` where it does not (DEC-085
  point 3). A top that declares nothing, or a value of another shape, which is a finding,
  leaves the position out (`carries_position`). No brand's drawing declares it, and no
  scene reads it: an export and the check read it of the piece's top;
- `parts`: drawn in order (below);
- `lists`: for each list field a `repeat` part of its own repeats over, the fields DEC-010
  gives that list, `{component: <field>, arrangement: {<field>: {words: [<word>, ...],
  shares: {<word>: <number>, ...}}}, ends: [<field>, <field>]}`. `component` names the
  list's component field, a field of its own that no part places or passes on and that
  takes no runs, in which content names the component that draws each item that names
  none, as it places a component. Each arrangement field is a key an item of the list
  may carry, taking one of its `words`, the first the default; one with `shares`, a
  number above zero for each word, is the list's weight, of which a list holds one at
  most (DEC-010 points 1 to 4). `ends` makes the list a list of ties: its two end fields,
  where each tie starts and where it ends, keys every tie gives as `{item: <key path>}`
  or `{item: <key path>, point: <name>}`. Each is a name, no reserved key's and no
  arrangement field's of its list (DEC-011 points 1 and 2);
- `ends: true`: the component takes ends. Drawn as a tie, it is given two, `start` and
  `end`: each the element drawn for the item its end names, or that item's point, its
  frame mapped into the component's own frame (DEC-011 point 1). A formula reads an end
  as `{start}` or `{end}`, then a measure, and a line part draws a connector between them
  with `connect`. It declares no option `start` or `end`;
- `exposes`: the parts a component that places it may read. An exposed image part
  exposes its picture's points too, as parts of zero size of the component itself;
- `tokens`: its component tokens, each by its name, `{type, default}`, at
  `component.<library>.<component>.<name>` (DEC-035 points 1 and 2). The scope reads and
  judges each declaration (`tokens.read_component_tokens`). Here, only the component that
  declares a token reads it, by its full path, wherever it reads a role: a role a part,
  a formula or a top's drawing of a layout reads under `component` that the component does
  not declare is `component-token-undeclared`. A piece's own component declares none
  (`component-token-local`, DEC-035 point 5). What it reads is kept (`token_reads`), so a
  token its file reads nowhere is found (`unread_tokens`);
- `layouts`, on a top component. Format 1's form is one layout, `{<layout>: {slots:
  {<field>: {pages: true}?}}}`, whose slots name fields of the top and whose drawing is
  the top's parts. What a slot of pages places is a page. A top component with no slot of
  pages is a page alone, and part of the page that holds it (DEC-005 point 5). A top whose
  layouts are its pages' forms (DEC-010 point 5) marks one list field of its own
  `x-pkit-pages: true`, holds no parts, and declares each layout as `{slots: {<slot>:
  <field schema>}, required: [<slot>, ...], preferred: {height: <formula>}, parts: {...},
  lists: {...}}`: the fields a page in it fills, a slot marked as a field of runs as a
  field is, the height of its page, by a formula on its parts, the layout's own drawing,
  its default (DEC-009 point 1), and the fields of each list among its slots that the
  drawing repeats over, as a pattern's `lists` (DEC-011 point 5). A layout says no width,
  and says its page's height where the top asks for none, by a formula or through its
  physical size (DEC-022 point 3). Each page
  names its layout with `layout`, or its component with `use`, and is drawn as a page of
  its own. It gets the top's width, and the top's height where the top asks for one, else
  the height it asks for: its layout's, or its component's. A top that asks for no height
  is as tall as its tallest page.
- `draws: {top: <library>/<component>, layout: <layout>}`, on a brand's component: it is a
  *drawing* of that layout of that top (DEC-009 point 2, DEC-034 point 1). It carries no
  `status`, since nothing names it (DEC-034 point 8). It declares nothing the content
  gives, none of `GIVEN_BY_TOP`, and takes the top's: its fields, options, states and
  colour, and the layout's slots and lists. It holds its parts, its values, its exposed
  parts, its component tokens and the size its instance asks for: of a layout that is a
  page's form, its page's height alone, which it says where the top asks for none, by a
  formula or through its physical size; of a top whose one layout is the whole top, its
  `preferred` whole, but for a height the top's physical size sets (DEC-034 points 2 and
  3). It reads none of its top's component tokens. A brand's drawings reach the
  engine as a `Choice`: where one is chosen, it draws each instance of its layout in place
  of the top's own drawing, and keeps the instance's trace. One that does not fit an
  instance in every language and at every key over the size axes leaves that instance to
  the top's own drawing in all of them (DEC-034 point 6), which the caller works out from
  each scene's `Context.misfits`. Content, or a component, that places a drawing by `use`
  is `drawing-placed` (DEC-009 point 5). A drawing of a top a brand holds is
  `drawing-held-top`, which the brand's check alone finds (DEC-034 point 4).

**A part** is one of:

- a primitive, `box`, `ellipse`, `text`, `line`, `image` or `sign`, whose own mapping
  holds its properties under SVG's names: `fill`, `stroke`, `stroke-width`, `rx`,
  `text-anchor`; a box's `shadow`, the role of the shadow it casts (DEC-098 point 3);
  a text's `content` (a field), or `fact` (one of `FACT_WORDS`: a fact of its export, one
  of `FACTS`, or `page`, the number of the page it lies on; it takes no switch), and
  `style` (a typography role); an image's source, exactly one of
  `produced` (a field naming a produced output), `content` (a field whose text is the bare
  name of a picture file of the piece), `file` (the bare name of a picture file of the
  component's own library version, or of the piece for a local component) and `role` (a
  picture role, whose file the brand gives; DEC-025 points 1 to 4). Only a text part shows
  a field of runs: its `style`
  and `fill` may switch on the run styles of the field it shows, `{by: <field>, <word>:
  <value>, ...}`, naming every word, and give each run the role and the paint its word
  chooses. Such a part alone may take `sign`, `true` or `false`, whether a run that names a
  concept with a sign draws it before its text, and `ground`, a paint or none, drawn behind
  the run, and either may switch on the run styles too (DEC-036 point 3). Their lengths
  come from the foundations' roles `SIGN_GAP`, `GROUND_ROOM` and `GROUND_CORNER`;
- `use: <library>/<component>`, a component the part places, with `fields` (its field ->
  a field of this component) and `options` (its option -> a word, or a switch);
- `slot: <field>`, the component the content places in that field, which gets the part's
  `fallback-width`, where it gives one, only where it asks for no width (`slot_width`,
  DEC-094);
- `repeat: <list field>`, each item drawn by the item's own `use`, else by the one its
  list's component field names, else by `draw` (a use). An item that names none takes
  each key the field gives that it does not give itself, and names the field as its
  source. A key that both an item's component and its list declare is read by neither.
  Items are arranged by `row` or `column` with `gap`, `align-items` (`stretch start
  center end`), `justify-content` (`start center end space-between`) and `sizes` (`own`,
  each item its preferred size along the line, `equal`, the line shared equally, or
  `shares`, the line shared in proportion to the shares its list's weight gives its
  items, equally where they are all the same). A row may say `flex-wrap: wrap` (`nowrap`
  the default): it then lays its items on as many lines as they need, against the width its
  part gives it, `gap` between lines too, and takes `own` or a length under `sizes`, the
  width of each item that asks for none (DEC-093, `wrapped_rows`).
  `cross-size`, a formula that may switch and
  whose branch may give none, gives each item its size across the line by its place, which
  it alone reads as `:place` and `:places` (DEC-038 points 1 and 2). Such a *sized item* is
  placed as one of set size, a `stretch` drawn as `start`, and the part asks across its line
  for the greatest size the formula gives, or zero (points 3 and 4). An item that `stretch`
  or `cross-size` makes larger across than it asks for passes the rest on to the last part
  it draws, where that part places a component and gives no size across (`passed_on`).
  `colour` gives the items' default family, the family of each place (DEC-010 point 6): a
  family's name, which every place takes; a list of families' names, of which place k takes
  the k-th, and a place past the last takes none from the pattern; or a switch on an option
  of words, naming each word, whose each branch is either of those, null, no family from
  the pattern, or `:steps` (`STEPS`), an order's steps. Under a word that gives the steps,
  place k of the n places the list draws takes the step (k - 1) / (n - 1) of the way from
  the order's first end to its last, the first end where it draws one (`colour_steps`,
  DEC-032 points 3 and 4), which paints as a family: its fill and line are its colour, and
  its text the order's text. Under
  foundations that declare no ends a place takes no step, which is stated at the piece's
  lock. The steps count a list's places as `:place` and `:places` do, so one list may take
  both. A part whose items are pages takes no `cross-size`. A part over a list of ties
  takes neither `row` nor
  `column`: each tie is drawn in the part's whole frame, by default the component's, and
  given its ends (`find_ends`). A tie whose component takes no ends is left out.

**A sign** draws the sign of the concept whose colour family its instance takes: the
concept the instance names, or, where it takes its family from the instance it sits in,
that instance's (DEC-036 point 2). It is painted as a box is, with `fill`, `stroke` and
`stroke-width`, and an `override` reaches its fill. Where the instance takes its family
from no concept, or the concept has no sign, it is not drawn, at zero size. A state that
changes the family changes the paint alone, never the sign.

**An image** shows a produced output, its variants by key and its exposed points; or a
picture file, found by its bare name and read through the environment, which judges it
(`Env.picture_file`); or the file the brand gives a picture role at the scene's key over
the size axes, read through the environment too (`Env.picture_role`). A picture file and a
picture role have no points. A finding on a file's name lies in what named it, the content
or the component; one on the file, at the file. A `role` that names no role is
`unknown-role`, and one that names a role of another type `role-type`, each in the
component. A field the content leaves empty, a picture file that cannot be read, and a
picture role the brand gives no file, draw no image, at zero size, and only the file that
cannot be read is a finding: no brand owes a picture role (DEC-025 point 4).

A part may carry `when`: a field the content fills, a field of runs where one of its
runs holds text, `{<option>: [<word>, ...]}`, or a switch on a size (below) whose each
branch is `true`, `false`, or one of those. A missing part has zero size at its
place.

**`lies-over`,** on any part, names the parts written before it in the same `parts`, so
drawn before it, that it lies over on purpose (DEC-066 point 1). It takes no switch. Each
name that is no part of the same `parts`, the part's own, one of a part written after it,
and a name's second writing are refused when the component is read, each a finding of its
own, `lies-over-refused`, that names the part and the name alone, and say nothing: a name's
first writing names its part (`Component.lies_over`). The scene carries what it names
(`scene`), and nothing else of the engine reads it.

A part's place is `x` and `y` (zero if absent), its
size `width` and `height`, each a formula. A line has `x1 y1 x2 y2`; or, in a component
that takes ends, `connect: straight` or `connect: corners`, the connector tool, which
runs from its start to its end, straight or with corners, never around anything, and
spreads the ends that meet one side of an item evenly (DEC-005 point 2). A part that
repeats over a list of ties may name one of its end fields under `trunk`: the ties that
meet one side of an item there and draw alike then meet it at one point, branching off
one trunk where they can be drawn clear, else spread (DEC-043, `Instance._anchors`, with
the geometry in `trunks`). A connector's `rx`, a length, is the radius its turns are
drawn round at, and a line of its own ends, which turns nowhere, takes none. A line's
`marker-start` and `marker-end` are `none`, the default, or `arrow`. A text's height is
its measured text's, and its width, where none is given, its widest paragraph's. An
image's height, where none is given, keeps its picture's proportions, a produced output's
first variant's, a picture file's, or a picture role's file's at the scene's key. Any
property
value may be a switch, `{by: <option>, <word>: <value>, ...}`, naming every word. A
switch on a field's run styles serves only a text part's `style`, `fill`, `sign` and
`ground`, and no part
passes a field of runs on, or reads one but in `when`. A colour is a role's token path,
or `:colour.<member>`: the role the foundations map that member of the instance's colour
family to (DEC-004 point 10). The instance's family is the one a notation maps the
content's `concept: <notation>/<concept>` to, else the `colour` of the `repeat` part
that draws it, else its component's, else its container's; a state may change it. A run
that names a concept takes that concept's family before its instance's, and a state
that changes the instance's family replaces it too. A place's step stands in for its
family, so a concept and a state still come before it (DEC-032 point 3). Only a place takes
a step: a component's own family, a state's and a place's never name an order, nor one of
its roles, and no part of a library's component paints with an order's role by its name
(`ORDER_NAMED`, point 6). Content's `override: {<part>:
<role>}` points a part's paint at another role, each run's included. `:index` and
`:count` are an item's place among the items its list draws, from 1, and how many it
draws. `:place` and `:places`, in a `cross-size` alone, are the same of the item that
formula sizes.

**What a `cross-size` may not read** (DEC-038 point 7) is found when the component is read,
for each set of the options, the size axes and `:as` that its switches, its `align-items`
and the named values it reads choose by (`_read_cross_size`): its part's size across the
line where the part gives none, itself or through a named value, a loop; and a `stretch`
written beside a `cross-size` that gives a size, a value with two owners. Any other loop
through it is found when the scene is computed. A sized item that gets less across its line
than it asks for, or zero, is short of it (`shortfalls`, point 5).

**A size** reaches a component by a marked name, `:<axis>`: a switch or a `when` by it
reads the mode of that size axis the scene's key holds, else the axis's default (DEC-021
point 3). Such a switch names the axis's default, which takes each mode it leaves out, so
a new mode draws as the default does. The axis is one of the size axes a piece can name,
which the context holds (`Sizes`), and a mode it names is one of the axis's. A part a
size hides is a missing part. Two parts that repeat over one list, whose `when`s by a
size each say yes or no, say yes exactly once at each mode, so each item is drawn once
at every size (point 4). A value a size chose names the axis as its source, `size:<axis>`.

**Ties.** Once every instance is built, and before any value is computed, `find_ends`
finds each tie's two ends (DEC-011 points 3 and 4). An end's key path starts in the
content mapping that holds the tie's list, in the keys the content file writes, and
names each item on the way by its id. The end is found where the item is drawn exactly
once below the pattern, on the tie's page. A tie whose end is not found, or that does
not lie on one page with both its ends, is left out and reported in the content. One
whose end the check of the content refuses, by its shape or its path, is left out
unreported, as the check reports it.

**Computed value by value.** Every value is a cell computed on first use, in the order
the references give, as a spreadsheet computes its cells: a loop is refused naming every
element in it. A value has one owner: a part's formula, its measured text, or its
parent's layout. The frames of a tie's ends are cells too. Each problem is a finding; a
value that cannot be computed is zero.

**No room.** No frame has a size below zero: the size an instance gets, the size a list
gives each item and the size a part's formula gives its part are each held at zero where
they come out below it, and a held item's place advances by its held size and the gap
(DEC-073 point 3). An instance placed below the top needs more than zero along each axis,
unless it asks for zero there (`shortfalls`, point 1). One that asks for no size there
takes what it is given, and is short where it gets none, but a tie, and one that lies in
an instance with no size there (point 2). One that asks for less than zero is short where
it gets none. The finding lies at the content where the size rests on what the content
placed, as the formulas that gave it read it, and else in the component that gave it, or,
for one that asks for less than zero, in its own (`rests_on_placing`, point 4).

**Where a finding lies** is the file a person edits to mend it. A finding in a component,
or in what a component's part gave the component it places, names that component as
`component`, and its library's version as `library`, empty for the piece's own. The
finding on a component whose file cannot be read names it so too, and what names that
component takes none. A finding in what the content gave names neither. A top that names
no component lies in the piece, which names it: the finding says so as `piece`. So does
a part that reads a library's own role the brand leaves with no value, where neither the
brand nor a brand it builds on names the library: neither alone is at fault, so it lies
at the piece's lock, which combines them (DEC-008 point 9). Where one names the library,
that brand's own finding says what it owes, and the part takes none.
"""

from __future__ import annotations

import contextlib
import itertools
import math
import re
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, TypeVar

from _lib import (
    catalogue,
    colour_steps,
    component_drawings,
    component_names,
    drawing_files,
    made_scenes,
    names,
    places,
    slot_width,
    trunks,
    wrapped_rows,
    wrapping_checks,
)
from _lib import formula as fm
from _lib.arrangement import Arrangement, held_at_zero
from _lib.env import (
    Env,
    OrderRoles,
    PictureInfo,
    UnknownConcept,
    UnreadableComponent,
    UnvaluedRole,
)
from _lib.findings import ATTENTION, FAILS, Finding
from _lib.findings import FACT as STATED
from _lib.keys import AxisLike, key_order
from _lib.made_scenes import DRAWN_BY
from _lib.outlines import Outline
from _lib.pictures import Judged, Picture
from _lib.svg_drawings import Drawing
from _lib.text import Broken, Faces, Marks, Run, Style, break_runs
from _lib.wrapping import FLEX_WRAP, WRAP

PRIMITIVES = ("box", "ellipse", "text", "line", "image", "sign")
PLACING = ("use", "slot", "repeat")
KINDS = PRIMITIVES + PLACING

#: The key any part may take, beside `when`, that names the parts written before it that it
#: lies over on purpose (DEC-066 point 1); and the finding on each name it gives that names
#: none of them.
LIES_OVER = "lies-over"
LIES_OVER_REFUSED = "lies-over-refused"

#: The keys each kind of part takes beside its kind, `when` and `lies-over`.
PART_KEYS: Mapping[str, tuple[str, ...]] = {
    "box": ("x", "y", "width", "height"),
    "ellipse": ("x", "y", "width", "height"),
    "text": ("x", "y", "width"),
    "line": ("x1", "y1", "x2", "y2", "connect"),
    "image": ("x", "y", "width", "height"),
    "sign": ("x", "y", "width", "height"),
    "use": ("x", "y", "width", "height", "fields", "options"),
    "slot": ("x", "y", "width", "height", slot_width.FALLBACK_WIDTH),
    "repeat": ("x", "y", "width", "height", "draw", "colour", "row", "column", "trunk"),
}

#: The keys of a part that hold a formula: a place, a size or a line's end.
GEOMETRY = ("x", "y", "width", "height", "x1", "y1", "x2", "y2")

#: The keys each kind of part needs beside its kind. A line that connects its component's
#: ends needs none of its ends (`ENDS_OF_LINE`).
REQUIRED: Mapping[str, tuple[str, ...]] = {
    "box": ("width", "height"),
    "ellipse": ("width", "height"),
    "line": ("x1", "y1", "x2", "y2"),
    "image": ("width",),
    "sign": ("width", "height"),
    "repeat": ("draw",),
}

#: A line's ends, which a line that connects gives none of.
ENDS_OF_LINE = ("x1", "y1", "x2", "y2")

#: Each primitive's properties, in its own mapping, under SVG's names.
PROPERTIES: Mapping[str, tuple[str, ...]] = {
    "box": ("fill", "stroke", "stroke-width", "rx", "shadow"),
    "ellipse": ("fill", "stroke", "stroke-width"),
    "text": ("content", "fact", "style", "fill", "text-anchor", "sign", "ground", DRAWN_BY),
    "line": ("stroke", "stroke-width", "rx", "marker-start", "marker-end"),
    "image": ("produced", "content", "file", "role", *made_scenes.KEYS),
    "sign": ("fill", "stroke", "stroke-width"),
}
REQUIRED_PROPERTIES: Mapping[str, tuple[str, ...]] = {
    "text": ("style",),
    "line": ("stroke",),
}

#: What an image shows, of which it names exactly one (DEC-025 point 1): a produced output,
#: by a field; a picture file of the piece, by a field; a picture file of the component's own
#: library, by its bare name; the file a brand gives a picture role, by the role.
IMAGE_SOURCES = ("produced", "content", "file", "role")

#: The paint content's `override` points at another role, by kind of part.
OVERRIDDEN = {"box": "fill", "ellipse": "fill", "text": "fill", "line": "stroke", "sign": "fill"}

PAINTS = ("fill", "stroke")
LENGTHS = ("stroke-width", "rx")

#: What a text part that shows a field of runs may choose for each run beside its role and
#: its paint (DEC-036 point 3): whether it draws its concept's sign, and its ground, a paint.
RUN_MARKS = ("sign", "ground")

#: The roles the foundations declare for a run's sign and ground (DEC-036 point 3): the gap
#: between a sign and the character after it, the room at each end of a ground, and the
#: radius of a ground's corners where it starts and ends.
SIGN_GAP = "space.sign-gap"
GROUND_ROOM = "space.ground-room"
GROUND_CORNER = "space.ground-corner"

#: The roles each choice of a run's sign or ground reads.
MARK_ROLES: Mapping[str, tuple[str, ...]] = {
    "sign": (SIGN_GAP,),
    "ground": (GROUND_ROOM, GROUND_CORNER),
}
OPERATORS = ("row", "column")

#: The words a property takes, the first its default.
WORDS: Mapping[str, tuple[str, ...]] = {
    "text-anchor": ("start", "middle", "end"),
    "align-items": ("stretch", "start", "center", "end"),
    "justify-content": ("start", "center", "end", "space-between"),
    "sizes": ("own", "equal", "shares"),
    "flex-wrap": ("nowrap", "wrap"),
    "marker-start": ("none", "arrow"),
    "marker-end": ("none", "arrow"),
    "connect": ("straight", "corners"),
}
OPERATOR_WORDS = ("align-items", "justify-content", "sizes", "flex-wrap")

#: The operator's setting that gives each item its size across the line, by a formula on
#: the item's place (DEC-038 point 1).
CROSS_SIZE = "cross-size"

#: The measures of a frame that read its size across a line, by that size: a column's items
#: lie across its width, a row's across its height.
ACROSS: Mapping[str, tuple[str, ...]] = {
    "width": ("width", "right", "center"),
    "height": ("height", "bottom", "middle"),
}

#: The places and sizes of a part that each measure a path ends in reads: `right`,
#: `center` and `own-center` read its `x` and its `width`, and so down.
_MEASURED: Mapping[str, tuple[str, ...]] = {
    "x": ("x",),
    "y": ("y",),
    "width": ("width",),
    "height": ("height",),
    **{measure: ("x", "width") for measure in ("right", "center", "own-center")},
    **{measure: ("y", "height") for measure in ("bottom", "middle", "own-middle")},
}

#: The facts of its export a text part may show (DEC-006 point 7). They are no entry of
#: `WORDS`, since a fact takes no switch.
FACTS = ("version", "date", "language", "state")

#: The fact by which a text part shows the number of the page it lies on: the page's place
#: among the pages the scene lists, from 1, its first page included (DEC-006 point 7). The
#: engine fills it from the order of the pages in the files, so it takes no stand-in, and
#: the check, a preview and an export show the same text.
PAGE = "page"

#: Every word a text part's `fact` takes.
FACT_WORDS = (*FACTS, PAGE)

#: The text a scene takes for each fact no file holds (DEC-016 point 5). One form serves
#: every language: a number as an exported file's name writes it, and a date as
#: `YYYY-MM-DD`. Each digit is one that sets wide, so a usual real value fits.
STAND_INS: Mapping[str, str] = {"version": "v88", "date": "2088-08-28"}

COMPONENT_KEYS = (
    "pkit_schema", "schema_version", "status", "about", "fields", "options", "states",
    "colour", "values", "preferred", "parts", "lists", "exposes", "ends", "tokens",
    "physical-size", "smallest-text", "copy-carries-position", "layouts", "draws",
)  # fmt: skip

#: The key under which a top whose pages print at one size declares it, its trim width and
#: height in millimetres (DEC-034 point 3), and the code of every finding on it.
PHYSICAL_SIZE = "physical-size"

#: The key under which a top declares the smallest text size of each medium its pages are
#: made for (DEC-055 point 2).
SMALLEST_TEXT = "smallest-text"

#: The key under which a top declares whether the current copy of a piece it starts carries
#: the piece's position in its series (DEC-085 point 3).
CARRIES_POSITION = "copy-carries-position"

#: The media a page reaches a reader's eye in, by the capability's words, which a piece
#: names and a top declares a smallest text size for (DEC-055 point 1): a screen at hand,
#: read at arm's length or nearer; a screen read from across a room, projected or not; and a
#: printed page. The piece's format names them, so a medium means the same under every top.
MEDIA = ("screen", "room", "paper")

#: The medium of a printed page, on which a fixed smallest size names a printed size only
#: where the top declares no physical size (DEC-055 point 3).
PAPER = "paper"

#: The key under which a component declares its component tokens (DEC-035 point 1).
TOKENS = "tokens"

#: The key under which a top component declares its layouts (DEC-001 point 4).
LAYOUTS = "layouts"

#: The key by which a brand's component names the top and the layout it draws, which makes
#: it a drawing (DEC-034 point 1); the key of a component's status, which a drawing never
#: carries (DEC-034 point 8); the keys of what the content gives, which a drawing takes
#: from its top and never declares; and the keys a drawing holds of its own.
DRAWS = "draws"
STATUS = "status"
GIVEN_BY_TOP = ("fields", "options", "states", "colour", "lists", "layouts", "ends")
DRAWING_KEYS = ("parts", "values", "preferred", "exposes", TOKENS)

#: The findings on a drawing (DEC-034 points 1, 2, 4, 5 and 8, DEC-009 point 5): one that
#: is no brand's component, carries a status, holds what the content gives, or draws no
#: layout a top declares; one that writes a size its top writes, or none its page needs; a
#: field it shows by no part named after it, or a part named after a field that shows
#: another thing; content or a component that places one by `use`; and one whose top a
#: brand holds.
DRAWING_SHAPE = "drawing-shape"
DRAWING_SIZE = "drawing-size"
FIELD_PART = "drawing-field-part"
DRAWING_PLACED = "drawing-placed"
DRAWING_HELD_TOP = "drawing-held-top"

#: The fact a piece states for each instance its top's own drawing draws, since the brand's
#: drawing does not fit it (DEC-034 point 6, DEC-009 point 9).
DRAWING_MISFIT = "drawing-misfit"

#: What a brand's version checked alone shows of the forms it draws (DEC-009 points 2, 3, 4
#: and 9, DEC-034 point 8): a drawing of a top whose library the brand does not name; two
#: drawings of one layout; a drawing of a top a brand nearer the root of its chain serves,
#: which a piece under the brand also states; what a drawing does not take of what its top
#: declares; and each top the brand serves, with the layouts it leaves to the top's own
#: drawing.
DRAWING_UNNAMED = "drawing-unnamed"
DRAWING_TWICE = "drawing-twice"
DRAWING_BASE_SERVES = "drawing-base-serves"
DRAWING_LACKS = "drawing-lacks"
BRAND_SERVES = "brand-serves"

#: The findings on a component's reading of component tokens (DEC-035 points 3, 5 and 9): a
#: token it reads and does not declare, a token in a piece's own component, and a token
#: its file reads nowhere.
TOKEN_UNDECLARED = "component-token-undeclared"
TOKEN_LOCAL = "component-token-local"
TOKEN_UNREAD = "component-token-unread"

#: The statuses whose components a library promises, so that a token it reads nowhere is
#: kept until a major (DEC-003 point 7, DEC-035 point 6).
PROMISED = ("stable", "deprecated")

#: The keys of a list's entry under `lists`, and of an arrangement field's (DEC-010,
#: DEC-011).
LIST_KEYS = ("component", "arrangement", "ends")
ARRANGEMENT_KEYS = ("words", "shares")

#: The names by which a component that takes ends reads them: where its tie starts, and
#: where it ends, in the order of its list's end fields (DEC-011 point 1).
ENDS = ("start", "end")

#: The keys of an end's value: the item, by its key path, and perhaps its point (DEC-011
#: point 2).
END_KEYS = ("item", "point")

#: The key by which a part over a list of ties names the end field at which the ties that
#: meet one side of an item share a trunk (DEC-043 point 1).
TRUNK = "trunk"

#: The findings on ties that share a trunk (DEC-043 point 7), each stated as a fact but the
#: last: a group drawn spread, since it cannot be drawn clear; ties that meet one side of
#: an item at their trunk end and form no group; and a part a tie's component places
#: otherwise than by its line's own stretch that stands on a stretch its tie shares, or
#: centred on another tie's line.
TRUNK_SPREAD = "trunk-spread"
TRUNK_UNGROUPED = "trunk-ungrouped"
TRUNK_PART = "trunk-part"

#: The sides of a frame an end of a connector meets.
SIDES = ("left", "right", "top", "bottom")

#: The keys a list's component field gives each item that names no component of its own:
#: its component's options, and these (DEC-010 point 1).
GIVEN_BY_FIELD = ("concept", "state", "override")

#: The key of a switch, which no option takes as a word.
SWITCH = "by"

#: The mark of a name the engine hands a component, such as `:width`. A switch or a `when`
#: by `:<axis>` reads the mode of that size axis (DEC-021 point 3), and one by `:as`
#: whether the instance is a page (`AS`).
MARKED = ":"

#: The start of the source of a value a switch by a size axis chose (DEC-021 point 7).
SIZE = "size:"

#: The finding on a switch or a `when` by a marked name that reads no size axis a piece
#: can name, names a mode the axis lacks, or leaves out its default; and on two parts over
#: one list that do not draw each item once at every size (DEC-021 point 7).
SIZE_SWITCH = "size-switch"
SIZE_REPEAT = "size-repeat"

#: The marked name by which a drawing of a layout reads whether its instance is a page, or
#: part of a page, and its values, the default first. The engine sets it from where the
#: instance lies in its piece, never from content, and a value a switch by it chose names
#: it as its source, a kind of its own (DEC-034 point 7).
AS = ":as"
PLACED_AS = ("page", "part")

#: The finding on a switch or a `when` by `:as` in a component that is no drawing of a
#: layout, or that names a value `:as` does not take, or no branch for its default
#: (DEC-034 points 7 and 10).
AS_SWITCH = "as-switch"

#: The key by which a page of a top whose layouts are its pages' forms names its layout,
#: which the format fixes on such a page alone (DEC-010 point 5).
LAYOUT = "layout"

#: The mark of the field that holds such a top's pages.
PAGES = "x-pkit-pages"

#: The mark of a field of runs, which holds the words of its run styles (DEC-012 point 1).
RUNS = "x-pkit-runs"

#: The mark of a field that holds a path, or a list of paths, each naming a file of the
#: repository from its root (DEC-056 point 1).
PATHS = "x-pkit-paths"

#: The call for attention on a field or a slot whose schema admits a list of entries that
#: are not mappings, and that carries neither the mark of runs nor that of paths (DEC-056
#: point 5).
LIST_UNMARKED = "list-unmarked"

#: The keys the format fixes on a run, and no other (DEC-012 point 1).
RUN_KEYS = ("text", "style", "concept")

#: The engine's mark for a member of the instance's colour family.
FAMILY = ":colour."

#: The engine's mark by which a branch of a `repeat` part's switch of its places' families
#: gives each place an order's step instead (DEC-032 point 3).
STEPS = ":steps"

#: The findings on an order's roles (DEC-032 points 6 and 7): an order, or one of its roles,
#: named where a family is named, or painted by its name in a library's component; a list
#: given the steps by a word that also names a family for some place of it; and, stated at a
#: piece's lock, a list that takes the steps under foundations that declare no ends.
ORDER_NAMED = "order-named"
ORDER_STEPS_FAMILY = "order-steps-family"
ORDER_NO_ENDS = "order-no-ends"

#: The start of the source of a value the content gave.
CONTENT = "content:"

#: The start of the source of a text that shows a fact: of its export, or its page's number.
FACT = "fact:"

#: A size this much less than the size asked for is not short of it: half the scene's
#: rounding step.
TOLERANCE = 0.005

_ONLY_ROLE = re.compile(r"^=@([a-z0-9.-]+)$")

T = TypeVar("T")

#: An item a list draws, known before it is built: the item, the step of its trace, its
#: trace, the component that draws it, what it is given and the source of each key a field
#: gave it.
_Drawn = tuple[Mapping[str, Any], str, str, "Component", Mapping[str, Any], dict[str, str]]


class Fault(Exception):
    """A value that cannot be computed, with the finding that says why, or none where
    that was reported already."""

    def __init__(self, finding: Finding | None = None) -> None:
        super().__init__(finding.message if finding else "reported already")
        self.finding = finding


class _Missing(Exception):
    """A path that reaches no exposed part, point or item; the formula reading it turns
    it into a finding."""


_FAILED = object()


def _is_use(value: Any) -> bool:
    if not isinstance(value, str) or value.count("/") != 1:
        return False
    library, component = value.split("/")
    return names.is_name(library) and names.is_name(component)


def _is_field(value: Any, fields: Mapping[str, Any] | set[str]) -> bool:
    return isinstance(value, str) and value in fields


def is_list(schema: Any) -> bool:
    """Whether a field's schema makes it a list field: its `type` is `array`, or a list of
    types that holds `array`, such as `[array, null]`."""
    kind = schema.get("type") if isinstance(schema, Mapping) else None
    return kind == "array" or (isinstance(kind, list) and "array" in kind)


def _positive(value: Any) -> bool:
    """Whether a value is a finite number above zero, and no boolean."""
    is_number = isinstance(value, int | float) and not isinstance(value, bool)
    return is_number and math.isfinite(value) and value > 0


def run_problem(name: str, schema: Any) -> str | None:
    """Why a field's schema marked `x-pkit-runs` is no field of runs (DEC-012 points 1, 2
    and 8): it takes more than text, or holds `enum`, `const` or `$ref`; or its mark
    declares no word, a word that is no name, or one twice. None where it is one."""
    if not isinstance(schema, Mapping):
        return f"the field `{name}` is no schema"
    kind = schema.get("type")
    if (kind if isinstance(kind, list) else [kind]) != ["string"]:
        return f"the field of runs `{name}` takes more than text: its `type` is `string` alone"
    held = [key for key in ("enum", "const", "$ref") if key in schema]
    if held:
        return f"the field of runs `{name}` holds `{held[0]}`, and takes any text"
    words = schema.get(RUNS)
    if not isinstance(words, list) or not words:
        return (
            f"the field of runs `{name}` declares no word of its run styles: `{RUNS}` takes a "
            "list of words, the first the default"
        )
    for word in words:
        if not names.is_name(word) or word == SWITCH:
            said = names.quoted(word)
            return f"the field of runs `{name}` declares {said}, which is no word of a run style"
    if len(set(words)) != len(words):
        return f"the field of runs `{name}` declares a word twice"
    return None


def runs_of(fields: Mapping[str, Any]) -> dict[str, tuple[str, ...]]:
    """The fields of runs among a component's fields, each with the words of its run
    styles, the first the default (DEC-012 points 1 and 2). A mark of another shape marks
    no field of runs, and the component's reading reports it."""
    return {
        name: tuple(schema[RUNS])
        for name, schema in fields.items()
        if isinstance(schema, Mapping) and RUNS in schema and run_problem(name, schema) is None
    }


def _only_text(schema: Any) -> bool:
    """Whether a schema takes text alone, any text: its `type` is `string` and no other, and
    it holds no `enum`, `const` or `$ref`."""
    if not isinstance(schema, Mapping):
        return False
    kind = schema.get("type")
    if (kind if isinstance(kind, list) else [kind]) != ["string"]:
        return False
    return not any(key in schema for key in ("enum", "const", "$ref"))


def paths_problem(name: str, schema: Any) -> str | None:
    """Why a field's schema marked `x-pkit-paths` is no field of paths (DEC-056 point 1):
    its mark is not `true`; it also takes runs; or it is neither text alone, with no `enum`,
    `const` or `$ref`, nor a list of such texts. None where it is one."""
    if not isinstance(schema, Mapping):
        return f"the field `{name}` is no schema"
    if schema.get(PATHS) is not True:
        return f"`{PATHS}` takes `true`, where the field `{name}` holds a path or a list of paths"
    if RUNS in schema:
        return (
            f"the field `{name}` is marked as holding paths and as taking runs: a path is one "
            "name in one look, so a field of paths takes no runs"
        )
    if _only_text(schema):
        return None
    kind = schema.get("type")
    listed = (kind if isinstance(kind, list) else [kind]) == ["array"]
    held = [key for key in ("enum", "const", "$ref") if key in schema]
    if listed and not held and _only_text(schema.get("items")):
        return None
    return (
        f"the field of paths `{name}` takes more than a path, or a list of paths: its `type` "
        "is `string` alone, or `array` alone with `items` of `type: string` alone, and neither "
        "holds `enum`, `const` or `$ref`"
    )


def paths_of(fields: Mapping[str, Any]) -> frozenset[str]:
    """The fields of paths among a component's fields, each holding a path or a list of
    paths (DEC-056 point 1). A mark of another shape marks no field of paths, and the
    component's reading reports it."""
    return frozenset(
        name
        for name, schema in fields.items()
        if isinstance(schema, Mapping) and PATHS in schema and paths_problem(name, schema) is None
    )


def _admits_texts(schema: Any, root: Any) -> bool:
    """Whether a list field's schema admits entries that are not mappings: it names no
    `items`, or its `items`, a local `$ref` followed within `root`, takes another type than
    `object` alone, or any type (DEC-056 point 5)."""
    items = schema.get("items") if isinstance(schema, Mapping) else None
    if isinstance(items, Mapping) and isinstance(items.get("$ref"), str):
        items = _target(items["$ref"], root)
    if not isinstance(items, Mapping):
        return True
    kind = items.get("type")
    return (kind if isinstance(kind, list) else [kind]) != ["object"]


def _marks_below(schema: Any, path: str, mark: str = RUNS) -> list[str]:
    """The key path of each `mark`, of a field of runs or of paths, below a schema: in a
    list's items or an object's properties, at any depth."""
    found: list[str] = []
    if not isinstance(schema, Mapping):
        return found
    below: list[tuple[str, Any]] = [(f"{path}.items", schema.get("items"))]
    properties = schema.get("properties")
    if isinstance(properties, Mapping):
        below.extend((f"{path}.properties.{key}", each) for key, each in properties.items())
    for at, each in below:
        if isinstance(each, Mapping):
            if mark in each:
                found.append(f"{at}.{mark}")
            found.extend(_marks_below(each, at, mark))
    return found


def _refs(schema: Any, path: str) -> list[tuple[str, str]]:
    """Each local `$ref` within a schema, at any depth, with its key path."""
    found: list[tuple[str, str]] = []
    if not isinstance(schema, Mapping):
        return found
    if isinstance(schema.get("$ref"), str):
        found.append((f"{path}.$ref", schema["$ref"]))
    found.extend(_refs(schema.get("items"), f"{path}.items"))
    properties = schema.get("properties")
    if isinstance(properties, Mapping):
        for key, each in properties.items():
            found.extend(_refs(each, f"{path}.properties.{key}"))
    return found


def _target(ref: str, root: Any) -> Any:
    """What a local `$ref` (`#/...`) leads to within `root`; None where it leads nowhere."""
    if not ref.startswith("#"):
        return None
    target = root
    for step in [step for step in ref[1:].split("/") if step]:
        step = step.replace("~1", "/").replace("~0", "~")
        target = target.get(step) if isinstance(target, Mapping) else None
    return target


@dataclass(frozen=True)
class PageForms:
    """What a top whose layouts are its pages' forms declares of its pages (DEC-010 point
    5): the fields it marks as holding them, one where it is well formed, and each
    layout's slots, by name with the schema of what a page fills each with, and the slots
    a page in it must fill."""

    fields: tuple[str, ...]
    layouts: Mapping[str, tuple[Mapping[str, Any], tuple[str, ...]]]


def page_forms(data: Any) -> PageForms | None:
    """What a component's data declares of its pages, where its layouts are its pages'
    forms: it marks a field `x-pkit-pages: true`, or a layout of it holds a drawing of its
    own, its `parts`. None where neither holds, as of every component format 1 accepted.
    The engine and the check of the content both read a page so."""
    if not isinstance(data, Mapping):
        return None
    fields = data.get("fields")
    properties = fields.get("properties") if isinstance(fields, Mapping) else None
    properties = properties if isinstance(properties, Mapping) else {}
    marked = tuple(
        name
        for name, schema in properties.items()
        if isinstance(schema, Mapping) and schema.get(PAGES) is True
    )
    layouts = data.get("layouts")
    layouts = layouts if isinstance(layouts, Mapping) else {}
    if not marked and not any(isinstance(d, Mapping) and "parts" in d for d in layouts.values()):
        return None
    declared = {}
    for name, decl in layouts.items():
        slots = decl.get("slots") if isinstance(decl, Mapping) else None
        required = decl.get("required") if isinstance(decl, Mapping) else None
        declared[name] = (
            slots if isinstance(slots, Mapping) else {},
            tuple(str(slot) for slot in required) if isinstance(required, list) else (),
        )
    return PageForms(marked, declared)


@dataclass(frozen=True)
class ArrangementField:
    """An arrangement field a pattern declares for a list (DEC-010 points 2 to 4): the
    words an item of the list may give it, the first the default, and, where it is the
    list's weight, the share each word stands for, a number with no unit."""

    words: tuple[str, ...]
    shares: Mapping[str, float] | None = None

    @property
    def default(self) -> str:
        return self.words[0]


@dataclass(frozen=True)
class ListFields:
    """What a component declares for a list it repeats (DEC-010 points 1 to 4, DEC-011
    point 1): its component field, in which content may name the component that draws
    each item that names none, its arrangement fields, by name, and, for a list of ties,
    its two end fields, where each tie starts and where it ends."""

    component: str | None
    arrangement: Mapping[str, ArrangementField]
    ends: tuple[str, str] | None = None

    @property
    def weight(self) -> tuple[str, ArrangementField] | None:
        """The list's weight, by its name: its first arrangement field that gives shares."""
        return next(
            ((name, each) for name, each in self.arrangement.items() if each.shares is not None),
            None,
        )

    @property
    def keys(self) -> tuple[str, ...]:
        """The keys an item of the list carries for its pattern: its arrangement fields and
        its end fields, which the item's component never reads."""
        return (*self.arrangement, *(self.ends or ()))


def list_fields(data: Any) -> dict[str, ListFields]:
    """What a component's data declares under `lists`, by list, as far as it is of its
    shape: a component field that is a name, each arrangement field whose `words` are
    names, each once, with its shares where each word has a number above zero, and two end
    fields (`ends_problem`). What is of another shape is left out here, and the
    component's reading reports it. The engine and the check of the content both read a
    list's fields so."""
    lists = data.get("lists") if isinstance(data, Mapping) else None
    found: dict[str, ListFields] = {}
    for name, decl in (lists if isinstance(lists, Mapping) else {}).items():
        if not isinstance(decl, Mapping):
            continue
        component = decl.get("component")
        raw = decl.get("arrangement")
        arranged = {}
        for field_name, each in (raw if isinstance(raw, Mapping) else {}).items():
            words = each.get("words") if isinstance(each, Mapping) else None
            if (
                _words_problem(words) is not None
                or not names.is_name(field_name)
                or field_name in names.RESERVED_PLACING_KEYS
            ):
                continue
            arranged[str(field_name)] = ArrangementField(tuple(words), _shares(words, each))
        ends = decl.get("ends")
        found[str(name)] = ListFields(
            str(component) if names.is_name(component) else None,
            arranged,
            (str(ends[0]), str(ends[1])) if ends_problem(ends, arranged) is None else None,
        )
    return found


def ends_problem(ends: Any, arrangement: Collection[str] = ()) -> str | None:
    """Why a list's `ends` are no two end fields (DEC-011 points 1 and 8): not two, a name
    that is no name or a reserved key's, the same name twice, or the name of an
    arrangement field of the list. None where they are two end fields."""
    if not isinstance(ends, list) or len(ends) != 2:
        return "takes two end fields, where each tie starts and where it ends"
    for name in ends:
        if not names.is_name(name) or name in names.RESERVED_PLACING_KEYS:
            return f"names {names.quoted(name)}, which is no name, or a reserved key's"
        if name in arrangement:
            return f"names `{name}`, an arrangement field of the list too"
    if ends[0] == ends[1]:
        return f"names `{ends[0]}` twice: a tie starts and ends at two fields"
    return None


#: A step of a key path: a key, and the id of an item of the list it holds (DEC-011 point 3).
_KEY_STEP = re.compile(r"^(?P<key>[^.\[\]]+)(?:\[(?P<id>[^.\[\]]+)\])?$")


def key_path(text: Any) -> list[tuple[str, str | None]] | None:
    """The steps of an end's key path (DEC-011 point 3): each a key of the content file and,
    where it steps into a list, the id of the item, as `<key>[<id>]`, joined by `.`. None
    where it is no key path: no text, a key that is no name, or an id that is no id. The
    engine and the check of the content both read an end's path so."""
    if not isinstance(text, str) or not text:
        return None
    steps: list[tuple[str, str | None]] = []
    for each in text.split("."):
        match = _KEY_STEP.match(each)
        if match is None or not names.is_name(match["key"]):
            return None
        if match["id"] is not None and not names.is_id(match["id"]):
            return None
        steps.append((match["key"], match["id"]))
    return steps


def through(first: str, second: str) -> bool:
    """Whether two key paths name one item, or one leads through the other's item."""
    return first == second or second.startswith(f"{first}.") or first.startswith(f"{second}.")


def _words_problem(words: Any) -> str | None:
    """Why an arrangement field's `words` are no list of words it may take, or None."""
    if not isinstance(words, list) or not words:
        return "declares no word"
    for word in words:
        if not names.is_name(word) or word == SWITCH:
            return f"declares the word {names.quoted(word)}, which is no name, or `{SWITCH}`"
    if len(set(words)) != len(words):
        return "declares a word twice"
    return None


def _is_share(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0


def _shares(words: list[str], decl: Mapping[str, Any]) -> dict[str, float] | None:
    """A weight's share for each of its words, where `shares` gives each a number above
    zero and names no other word; None otherwise."""
    shares = decl.get("shares")
    if not isinstance(shares, Mapping) or set(shares) != set(words):
        return None
    if not all(_is_share(share) for share in shares.values()):
        return None
    return {word: float(shares[word]) for word in words}


def _leaves(value: Any) -> list[Any]:
    """The values a value may take: itself, or each branch of its switch, at any depth."""
    if isinstance(value, Mapping) and SWITCH in value:
        return [leaf for key, each in value.items() if key != SWITCH for leaf in _leaves(each)]
    return [value]


def _by_marked(value: Any) -> bool:
    """Whether `value` is a switch by a marked name: by a size (DEC-021 point 3), or by
    `:as` (DEC-034 point 7)."""
    by = value.get(SWITCH) if isinstance(value, Mapping) else None
    return isinstance(by, str) and by.startswith(MARKED)


def _by_size(value: Any) -> bool:
    """Whether `value` is a switch by a size, whose `by` is a marked name other than `:as`
    (DEC-021 point 3)."""
    return _by_marked(value) and value[SWITCH] != AS


def _as_branch(switch: Mapping[str, Any], placed_as: str) -> str:
    """The branch a switch by `:as` takes where its instance lies as `placed_as`, one of
    `PLACED_AS`: that value, where the switch names it, else the default (DEC-034 point
    7)."""
    return placed_as if placed_as in switch else PLACED_AS[0]


def _may_draw(when: Any, modes: Mapping[str, str], axes: Mapping[str, AxisLike]) -> bool:
    """Whether a part whose `when` is `when` may be drawn where each size axis takes the mode
    `modes` gives it, as `Instance._when` draws it: with no `when`, always; by a field or an
    option's words, on some content, so it may; by a size, by the branch of that mode, else
    of the axis's default (DEC-021 points 3 and 5); by `:as`, by the branch of either of
    its values, since its instance may lie as either (DEC-034 point 7). A branch draws it
    where it is `true` or a `when` of those forms. A `false`, and a `when` of no form,
    never draws it."""
    if when is None:
        return True
    if not _by_marked(when):
        return _may_hold(when)
    if when[SWITCH] == AS:
        taken = [when.get(_as_branch(when, placed_as)) for placed_as in PLACED_AS]
    else:
        axis = str(when[SWITCH])[len(MARKED) :]
        taken = [when.get(modes[axis], when.get(axes[axis].default))]
    return any(branch if isinstance(branch, bool) else _may_hold(branch) for branch in taken)


def _may_hold(when: Any) -> bool:
    """Whether a `when` by a field or an option's words may hold, on some content: one of
    either form."""
    return isinstance(when, str) or (isinstance(when, Mapping) and len(when) == 1)


def _values_read(value: Any) -> list[str]:
    """The names of the named values the formula `value` reads; none where it is no formula
    that can be read."""
    try:
        references = fm.parse(value).references()
    except (fm.FormulaError, TypeError, AttributeError):
        return []
    return [ref.name for ref in references if isinstance(ref, fm.Value)]


def _described(chosen: Mapping[str, str]) -> str:
    """A set of chosen branches in words, for a finding: where each option, size axis or
    `:as` takes its branch; empty where none is chosen."""
    if not chosen:
        return ""
    return " where " + ", ".join(f"`{by}` is `{word}`" for by, word in chosen.items())


def _steps_words(colour: Any) -> list[tuple[str, str]]:
    """The option and the word of each branch of a `repeat` part's switch of its places'
    families that gives them an order's steps (DEC-032 point 3)."""
    if not (isinstance(colour, Mapping) and isinstance(colour.get(SWITCH), str)):
        return []
    by = colour[SWITCH]
    return [(by, str(word)) for word, each in colour.items() if word != SWITCH and each == STEPS]


def _names_family(colour: Any, option: str, word: str) -> bool:
    """Whether a `repeat` part's `colour` may name a family for its places where `option`
    takes `word`: a family's name or a list of them does, and a switch on that option does
    where its branch for the word names one; a switch on another option may, where any
    branch names one."""
    if not (isinstance(colour, Mapping) and SWITCH in colour):
        return _family_given(colour)
    if colour[SWITCH] == option:
        branches = [colour.get(word)]
    else:
        branches = [branch for key, branch in colour.items() if key != SWITCH]
    return any(_family_given(branch) for branch in branches)


def _family_given(value: Any) -> bool:
    """Whether a `repeat` part's `colour`, or a branch of its switch, names a family for some
    place: a family's name, or a list that holds one (DEC-010 point 6)."""
    named = value if isinstance(value, list) else [value]
    return any(isinstance(each, str) and each != STEPS for each in named)


def _drawn_under(part: Part, option: str, word: str) -> bool:
    """Whether a part may be drawn where `option` takes `word`: its `when` on that option
    holds there, and any other `when` may hold on some content or at some size."""
    when = part.spec.get("when")
    if isinstance(when, Mapping) and len(when) == 1 and SWITCH not in when:
        ((name, words),) = when.items()
        if name == option:
            return word in (words if isinstance(words, list) else [words])
    return True


def source_of_choice(chosen: Any) -> str:
    """The source of a value a switch chose: `:as`, which is a kind of its own (DEC-034
    point 7), the size axis it reads, `size:<axis>`, or the option it names,
    `option:<name>` (DEC-005 point 5, DEC-021 point 7)."""
    if chosen == AS:
        return AS
    if isinstance(chosen, str) and chosen.startswith(MARKED):
        return f"{SIZE}{chosen[len(MARKED) :]}"
    return f"option:{chosen}"


@dataclass(frozen=True)
class Sizes:
    """The size axes a piece can name, as one scene reads them (DEC-021 point 3): each by
    its name, with its modes and its default, as the foundations declare it, and the mode
    of each that the scene's key holds, an axis the key leaves out at its default. A
    context that knows no size axis reads none, and a switch by a size is refused there."""

    axes: Mapping[str, AxisLike] = field(default_factory=dict)
    modes: Mapping[str, str] = field(default_factory=dict)

    def mode(self, axis: str) -> str:
        """The mode the scene reads on `axis`, one of `axes`."""
        return self.modes.get(axis, self.axes[axis].default)


@dataclass(frozen=True)
class Choice:
    """Which drawing draws each instance of a layout in one piece (DEC-009 points 2 and 6,
    DEC-034 point 6): the brand's drawings, each by its use under the top and the layout it
    draws, and each instance left to its top's own drawing, by its trace, with why. One
    choice serves every scene of the piece, so an instance is drawn by one drawing in every
    language and at every key. A context given none draws every layout by its top's own
    drawing, as before."""

    drawings: Mapping[tuple[str, str], str] = field(default_factory=dict)
    refused: Mapping[str, str] = field(default_factory=dict)


# --- components ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Option:
    """An option a component declares: words, or an item (and its point) of a list."""

    name: str
    words: tuple[str, ...] = ()
    items: str | None = None
    point: bool = False


@dataclass(frozen=True)
class Part:
    name: str
    kind: str
    spec: Mapping[str, Any]
    # The list field its component marks as its catalogue's, which a part over `:cases`
    # shows (DEC-092 point 5).
    catalogue: str | None = None

    @property
    def props(self) -> Mapping[str, Any]:
        value = self.spec.get(self.kind) if self.kind in PRIMITIVES else None
        return value if isinstance(value, Mapping) else {}

    @property
    def operator(self) -> str:
        return next((name for name in OPERATORS if name in self.spec), OPERATORS[0])

    @property
    def settings(self) -> Mapping[str, Any]:
        value = self.spec.get(self.operator)
        return value if isinstance(value, Mapping) else {}

    @property
    def shows(self) -> str | None:
        """The field the part shows (DEC-034 point 5): the one a slot places, a repeat
        repeats over, the list its component marks as its catalogue's for a repeat over
        `:cases` (DEC-092 point 5), a text draws, or an image names the picture of; None
        where it shows none."""
        spec, props = self.spec, self.props
        listed = spec.get("repeat")
        shown = {
            "slot": spec.get("slot"),
            "repeat": self.catalogue if listed == catalogue.CASES else listed,
            "text": props.get("content"),
            "image": props.get("produced", props.get("content")),
        }.get(self.kind)
        return shown if isinstance(shown, str) else None

    @property
    def passes(self) -> set[str]:
        """The fields a `use` part passes on to the component it places, which it shows one
        level down (DEC-034 point 5)."""
        fields = self.spec.get("fields") if self.kind == "use" else None
        if not isinstance(fields, Mapping):
            return set()
        return {ours for ours in fields.values() if isinstance(ours, str)}

    @property
    def main(self) -> str:
        """The size along the line a list's items lie on."""
        return "width" if self.operator == "row" else "height"

    @property
    def cross(self) -> str:
        """The size across the line a list's items lie on."""
        return "height" if self.operator == "row" else "width"


def drawn_by(parts: Mapping[str, Part], image: str) -> str | None:
    """The text part of `parts` that the 3D scene the image part `image` shows draws, the first
    that names it; None where none does (DEC-099 point 3)."""
    return next(
        (
            part.name
            for part in parts.values()
            if part.kind == "text" and part.props.get(DRAWN_BY) == image
        ),
        None,
    )


class Component:
    """A component as data, read once per scene and checked as it is read: its names, its
    switches, and every formula's references and dimensions. `issues` lists what is
    wrong, as `(code, key path, message)`."""

    def __init__(
        self,
        use: str,
        data: Mapping[str, Any],
        ctx: Context,
        *,
        layout: str | None = None,
        draws: tuple[str, str] | None = None,
    ) -> None:
        self.use = use
        self.data = data
        # The top and the layout it draws, where it is a brand's drawing, and the parts its
        # top exposes, which it exposes by the same names (DEC-034 point 1).
        self.draws = draws
        self.top_exposes: tuple[str, ...] = ()
        # Each option a switch or a `when` of it reads, with the words it reads.
        self.option_reads: dict[str, set[str]] = {}
        # In a brand's drawing, each option or field of runs a switch of it reads, with each
        # word a switch on it leaves out, by the key path of the first such switch; and each
        # field of runs a part passes on, by the key path where it does (DEC-009 point 9,
        # DEC-012 point 8). Each asks the brand's releaser for attention, never failing.
        self.switch_gaps: dict[str, dict[str, str]] = {}
        self.runs_passed: dict[str, str] = {}
        # The one layout of a top whose one layout is the whole top.
        self._whole: str | None = None
        self.issues: list[tuple[str, str, str]] = []
        self.options: dict[str, Option] = {}
        self.states: dict[str, str | None] = {}
        self.parts: dict[str, Part] = {}
        self.formulas: dict[str, fm.Formula | None] = {}
        self.repeats_over: dict[str, str] = {}
        # Format 1's slots of pages.
        self.pages: frozenset[str] = frozenset()
        self.top = "layouts" in data
        # A top whose layouts are its pages' forms: the field it marks as holding its
        # pages, and each layout's own drawing, a component that draws one page.
        self.forms = False
        self.pages_field: str | None = None
        self.drawings: dict[str, Component] = {}
        # The layout this component draws, where it is a top's own drawing of one.
        self.layout = layout
        # Whether it is a drawing of a layout, the top's own or a brand's, which alone reads
        # `:as` (DEC-034 point 7): a brand's drawing, a layout's drawing of a page, or a top
        # whose one layout is the whole top, whose parts are that layout's drawing (DEC-009
        # point 1).
        self.draws_layout = (
            draws is not None or layout is not None or (self.top and page_forms(data) is None)
        )
        self._ctx = ctx
        self._value_dims: dict[str, int | None] = {}
        self._roles_reported: set[str] = set()
        fields = data.get("fields")
        properties = fields.get("properties") if isinstance(fields, Mapping) else None
        self.fields: Mapping[str, Any] = properties if isinstance(properties, Mapping) else {}
        self.lists = {name for name, schema in self.fields.items() if is_list(schema)}
        # Each field of runs, with its words; and those some text part chooses by.
        self.runs = runs_of(self.fields)
        self.chosen_by: set[str] = set()
        # Each field of paths, and those among them that hold a list of paths (DEC-056
        # point 1).
        self.paths = paths_of(self.fields)
        self.path_lists = frozenset(name for name in self.paths if name in self.lists)
        # The list field it marks as its catalogue's, which a part over `:cases` reads: on a
        # top, or a drawing of one of its layouts, that marks one list field and no other
        # (DEC-092 point 1).
        drawing = layout is not None or draws is not None
        self.catalogue = (
            catalogue.marked_list(self.fields, self.lists) if self.top or drawing else None
        )
        # What asks the component's releaser for attention, never failing, as `(code, key
        # path, message)`: a list that holds no items, runs or paths (DEC-056 point 5).
        self.attention: list[tuple[str, str, str]] = []
        # The parts each part names under `lies-over` that it lies over, by its name, each
        # name it gives that names none refused (DEC-066 point 1).
        self.lies_over: dict[str, tuple[str, ...]] = {}
        # The end at which the ties each part over a list of ties draws share a trunk, by the
        # part's name, as `start` or `end`, where its `trunk` names one of its list's end
        # fields (DEC-043 point 1).
        self.trunks: dict[str, str] = {}
        self.colour: str | None = data.get("colour")
        self.values = self._mapping(data, "values")
        self.preferred = self._mapping(data, "preferred")
        # The trim width and height its pages print at, in millimetres, as declared, read
        # before its layouts, whose pages' heights may follow it (DEC-034 point 3).
        self.physical_size = self._physical_size(data)
        # The smallest text size it declares for each medium, as a top: a fixed length in
        # px, or a share of the page, its formula (DEC-055 points 2 and 3).
        self.smallest_text: dict[str, float | fm.Formula] = {}
        exposes = data.get("exposes") or []
        self.exposes: tuple[str, ...] = tuple(exposes) if isinstance(exposes, list) else ()
        # Whether it takes ends: drawn as a tie, it is given two (DEC-011 point 1). One that
        # declares `ends` of another shape is refused for that alone.
        self.takes_ends = data.get("ends") is True
        self._declares_ends = "ends" in data
        self.status = data.get("status")
        # The path of each component token it declares, and each it reads (DEC-035 points 1
        # to 3).
        self.tokens = self._declared_tokens(data)
        self.token_reads: set[str] = set()
        self._read_names(data)
        self._read(data)
        self._read_runs(data)
        self._read_paths(data)
        self._read_catalogue(data)

    @property
    def drawn(self) -> tuple[str, str] | None:
        """The top and the layout this component draws as that top's own drawing (DEC-009
        point 1): a drawing of a layout that is a page's form, or a top whose one layout is
        the whole top. None for a brand's drawing, and for a component that draws no
        layout, a top whose layouts are its pages' forms among them."""
        if self.draws is not None:
            return None
        if self.layout is not None:
            return (self.use, self.layout)
        return (self.use, self._whole) if self._whole is not None else None

    @property
    def shown(self) -> set[str]:
        """The fields a part of it shows, or passes on to a component it places: the fields
        it takes (DEC-009 point 6)."""
        found: set[str] = set()
        for part in self.parts.values():
            found |= part.passes | ({part.shows} if part.shows else set())
        return found

    def field_breaks(self) -> list[tuple[str, str]]:
        """Where this drawing of a layout breaks the rule that names what shows a field
        after the field (DEC-034 point 5), each as a key path and why: a part named after a
        field that does not show it, and a field it shows, or passes on, that no part named
        after it shows. A field is a slot of the layout, or another field of the top."""
        found = []
        for name, part in self.parts.items():
            if name in self.fields and part.shows != name:
                found.append(
                    (
                        f"parts.{name}",
                        f"the part `{name}` is named after the field `{name}`, and does not "
                        "show it: a part named after a field shows that field",
                    )
                )
        directly = {part.shows for part in self.parts.values() if part.shows}
        for name in sorted((self.shown & set(self.fields)) - set(self.parts)):
            how = (
                "shows `{0}` by no part named after it"
                if name in directly
                else "passes `{0}` on to a component it places, and shows it no other way"
            ).format(name)
            found.append(
                (
                    "parts",
                    f"{how}: a part at its top level named `{name}` shows it, so it keeps one "
                    "trace id under every drawing",
                )
            )
        return found

    def takes_word(self, option: str, word: str) -> bool:
        """Whether this brand's drawing takes the word `word` of the option `option`: a
        switch or a `when` of it reads the word, and no switch on the option leaves it out
        (DEC-009 point 6)."""
        return word in self.option_reads.get(option, ()) and word not in self.switch_gaps.get(
            option, {}
        )

    def run_words(self, name: str) -> tuple[str, ...]:
        """The words of the field of runs `name` this brand's drawing takes (DEC-012 point
        2): those a text part that shows the field chooses by, each a switch on it leaves
        out but; the first alone where none chooses by them; and none where a part passes
        the field on, so it then takes only text."""
        words = self.runs.get(name, ())
        if name in self.runs_passed:
            return ()
        if name not in self.chosen_by:
            return words[:1]
        gaps = self.switch_gaps.get(name, {})
        return tuple(word for word in words if word not in gaps)

    def untaken(self) -> list[tuple[str, str]]:
        """What this brand's drawing does not take of what its top declares, each as the
        key path in its file that it lies at and what it is, in words (DEC-009 points 5 and
        9, DEC-012 points 2 and 8): a field no part shows or passes on, at `parts`; a word of
        an option it does not take (`takes_word`), at the first switch that leaves it out,
        else at `parts`; a field of runs it passes on, at the part that does; a word of a
        field of runs it does not take (`run_words`), at the first switch that leaves it
        out, else at `parts`; and a part its top exposes that it does not, at `exposes`. It
        takes every state, since a state gives its colour by the top's states. An instance
        that gives what it does not take is drawn by the top's own drawing
        (`Instance.misfit`). Nothing, for any other component."""
        if self.draws is None:
            return []
        found: list[tuple[str, str]] = []
        shown = self.shown
        for name in self.fields:
            if name not in shown:
                found.append(("parts", f"the field `{name}`"))
        for name, option in self.options.items():
            gaps = self.switch_gaps.get(name, {})
            for word in option.words:
                if not self.takes_word(name, word):
                    what = f"the word `{word}` of the option `{name}`"
                    found.append((gaps.get(word, "parts"), what))
        for name, words in self.runs.items():
            if name not in shown:
                continue
            if name in self.runs_passed:
                found.append(
                    (self.runs_passed[name], f"the runs of `{name}`, since it passes them on")
                )
                continue
            gaps, taken = self.switch_gaps.get(name, {}), self.run_words(name)
            for word in words:
                if word not in taken:
                    where = gaps.get(word, "parts")
                    found.append((where, f"the word `{word}` of the runs of `{name}`"))
        for name in self.top_exposes:
            if name not in self.exposes:
                found.append(("exposes", f"the exposed part `{name}`"))
        return found

    def drawn_data(
        self, layout: str, own: Mapping[str, Any]
    ) -> tuple[dict[str, Any], list[tuple[str, str, str]]] | None:
        """What a brand's drawing of this top's layout `layout` is read as, given what its
        file holds of its own, `own` (`DRAWING_KEYS`), with each finding on a size it writes
        (DEC-034 points 1 and 2); None where this top declares no such layout.

        It takes the top's fields, options, states and colour, and the layout's slots and
        lists, as the top's own drawing does, and holds its own parts, values, exposed
        parts and tokens. Of a layout that is a page's form, it says its page's height
        alone, and says it where the top asks for none, by a formula or through its physical
        size. Of a top whose one layout is the whole top, its `preferred` is its own, whole,
        but for a height the top's physical size sets (DEC-034 point 3): such a height is a
        finding, and is not read."""
        if self.forms:
            page = self._page_data(layout)
            if page is None:
                return None
            sizes: list[tuple[str, str, str]] = []
            preferred = own.get("preferred")
            if isinstance(preferred, Mapping) and "width" in preferred:
                sizes.append(
                    (
                        DRAWING_SIZE,
                        "preferred.width",
                        f"draws `{layout}`, a page's form, and writes a width: a page gets its "
                        "top's width, so a drawing writes its page's height alone",
                    )
                )
            says = isinstance(preferred, Mapping) and "height" in preferred
            if not self.asks_for("height") and not says:
                sizes.append(
                    (
                        DRAWING_SIZE,
                        "preferred",
                        f"the top asks for no height, so a drawing of `{layout}` writes its "
                        "page's height under `preferred`, by a formula on its parts",
                    )
                )
            data = {
                **{
                    key: self.data[key]
                    for key in ("options", "states", "colour")
                    if key in self.data
                },
                **page,
                **{key: value for key, value in own.items() if key != "preferred"},
            }
            if isinstance(preferred, Mapping):
                data["preferred"] = {s: f for s, f in preferred.items() if s != "width"}
            return data, sizes
        if layout != self._whole:
            return None
        kept = {key: value for key, value in self.data.items() if key not in DRAWING_KEYS}
        preferred = own.get("preferred")
        writes_height = isinstance(preferred, Mapping) and "height" in preferred
        if self.physical_size is None or not writes_height:
            return {**kept, **own}, []
        height = (
            DRAWING_SIZE,
            "preferred.height",
            f"draws `{layout}`, and writes a height, which its top's physical size sets: the "
            "engine sets it from the width the drawing asks for, in the size's proportion",
        )
        unread = {s: f for s, f in preferred.items() if s != "height"}
        return {**kept, **own, "preferred": unread}, [height]

    def _page_data(self, layout: str) -> dict[str, Any] | None:
        """What a drawing of the layout `layout`, a page's form, takes of what its top
        declares: as its fields, the layout's slots and the top's other fields; and the
        fields of each list among its slots that it repeats over (DEC-009 point 5, DEC-011
        point 5). None where the top declares no such layout."""
        forms = page_forms(self.data)
        if forms is None or layout not in forms.layouts:
            return None
        slots, _ = forms.layouts[layout]
        others = {name: s for name, s in self.fields.items() if name not in forms.fields}
        fields = {
            **others,
            **{
                slot: {k: v for k, v in s.items() if k != PAGES} if isinstance(s, Mapping) else s
                for slot, s in slots.items()
            },
        }
        decl = self.data["layouts"][layout]
        lists = {"lists": decl["lists"]} if isinstance(decl, Mapping) and "lists" in decl else {}
        return {"fields": {"type": "object", "properties": fields}, **lists}

    def _declared_tokens(self, data: Mapping[str, Any]) -> frozenset[str]:
        """The path of each component token the component declares, by the names `tokens`
        maps, whatever their declarations, which the scope judges (DEC-035 points 1 and
        2). A piece's own component declares none, so its `tokens` is a finding and
        declares nothing (DEC-035 point 5)."""
        declared = data.get(TOKENS)
        if declared is None:
            return frozenset()
        library, _, name = self.use.partition("/")
        if library == names.PIECE:
            self._issue(
                TOKEN_LOCAL,
                TOKENS,
                "declares component tokens, and a piece's own component declares none: no "
                "brand reaches it, so its part reads the role the token would alias",
            )
            return frozenset()
        if not isinstance(declared, Mapping):
            return frozenset()
        return frozenset(f"{names.COMPONENT}.{library}.{name}.{token}" for token in declared)

    def _physical_size(self, data: Mapping[str, Any]) -> tuple[float, float] | None:
        """The trim width and height, in millimetres, at which the component's pages print,
        as it declares them under `physical-size` (DEC-034 point 3). None where it declares
        none, or a value that is not two positive numbers, which is a finding. Whether the
        component may declare one is judged once its layouts are read
        (`_read_physical_size`)."""
        declared = data.get(PHYSICAL_SIZE)
        if declared is None:
            return None
        if isinstance(declared, Mapping) and set(declared) == {"width", "height"}:
            width, height = declared["width"], declared["height"]
            if _positive(width) and _positive(height):
                return width, height
        self._issue(
            PHYSICAL_SIZE,
            PHYSICAL_SIZE,
            f"`{PHYSICAL_SIZE}` takes `{{width: <mm>, height: <mm>}}`, each a positive number",
        )
        return None

    def asks_for(self, size: str) -> bool:
        """Whether the component asks for `size`: by a formula under `preferred`, or its
        height through its physical size, whose proportion the engine sets it by (DEC-034
        point 3)."""
        return size in self.preferred or (size == "height" and self.physical_size is not None)

    @property
    def unread_tokens(self) -> list[str]:
        """The path of each component token the component declares that its file reads
        nowhere, a top's drawings of its layouts included (DEC-035 point 9)."""
        reads = set(self.token_reads)
        for drawing in self.drawings.values():
            reads |= drawing.token_reads
        return sorted(self.tokens - reads)

    def _read_role(self, where: str, path: Any) -> None:
        """Notes a role the component reads at the key path `where`. A component token is
        read only by the component that declares it (DEC-035 point 3)."""
        if not isinstance(path, str) or path.split(".")[0] != names.COMPONENT:
            return
        self.token_reads.add(path)
        top = self.draws[0].replace("/", ".") if self.draws is not None else None
        if (
            path not in self.tokens
            and top is not None
            and path.startswith(f"{names.COMPONENT}.{top}.")
        ):
            self._issue(
                TOKEN_UNDECLARED,
                where,
                f"reads `{path}`, a component token of the top it draws: a drawing reads none "
                "of its top's tokens, and gives what it draws its own",
            )
        elif path not in self.tokens:
            self._issue(
                TOKEN_UNDECLARED,
                where,
                f"reads `{path}`, a component token it does not declare: only the component "
                "that declares a token reads it",
            )

    def ties(self, part: Part) -> ListFields | None:
        """What the component declares for the list of ties `part` repeats over; None where
        the part repeats over no list of ties."""
        listed = part.spec.get("repeat") if part.kind == "repeat" else None
        declared = self.list_fields.get(listed) if isinstance(listed, str) else None
        return declared if declared is not None and declared.ends is not None else None

    def _issue(self, code: str, where: str, message: str) -> None:
        self.issues.append((code, where, f"{self.use}: {message}"))

    def _shape(self, where: str, message: str) -> None:
        self._issue("component-shape", where, message)

    def _mapping(self, data: Mapping[str, Any], key: str) -> Mapping[str, Any]:
        value = data.get(key)
        if value is None:
            return {}
        if not isinstance(value, Mapping):
            self._shape(key, f"`{key}` is not a mapping")
            return {}
        return value

    def _read(self, data: Mapping[str, Any]) -> None:
        for key in data:
            if key not in COMPONENT_KEYS:
                self._shape(str(key), f"takes no key `{key}`")
        if "ends" in data and data["ends"] is not True:
            self._shape("ends", "`ends` takes `true`, where the component takes ends")
        self._read_options(self._mapping(data, "options"))
        for name in ENDS:
            if self.takes_ends and name in self.options:
                self._shape(
                    f"options.{name}",
                    f"takes ends, and declares an option `{name}`, the name a formula reads "
                    "one of its ends by",
                )
        for state, decl in self._mapping(data, "states").items():
            self.states[state] = decl.get("colour") if isinstance(decl, Mapping) else None
            self._family_named(
                f"states.{state}.colour",
                self.states[state],
                f"the state `{state}` gives the family",
                "a state says how a thing stands",
            )
        self._family_named(
            "colour", self.colour, "its own family is", "a component's own family says what it is"
        )
        for name, spec in self._mapping(data, "parts").items():
            self._read_kind(name, spec)
        # What it declares for each list it repeats, known before any `repeat` part is
        # read, which may share its line by the list's weight (DEC-010).
        self.list_fields: dict[str, ListFields] = list_fields(data)
        # The lists it declares end fields for, of whatever shape: a part over one lays
        # nothing along a line, though its `ends` are refused.
        lists = data.get("lists")
        self._tie_lists = {
            name
            for name, decl in (lists if isinstance(lists, Mapping) else {}).items()
            if isinstance(decl, Mapping) and "ends" in decl
        }
        self._read_lists(data)
        for name, value in self.values.items():
            if name in self.parts:
                self._shape(f"values.{name}", f"names `{name}` both a value and a part")
            self._number(f"values.{name}", value, None)
        for size, value in self.preferred.items():
            if size in ("width", "height"):
                self._number(f"preferred.{size}", value, fm.LENGTH)
            else:
                self._shape(f"preferred.{size}", f"asks for no size `{size}`")
        for part in self.parts.values():
            self._read_part(part)
        self._read_lies_over()
        for name in self.exposes:
            if name not in self.parts:
                self._shape("exposes", f"exposes `{name}`, which is no part of it")
        for option in self.options.values():
            if option.items is not None and not self.repeats_over.get(option.items):
                self._shape(
                    f"options.{option.name}",
                    f"the option `{option.name}` names an item of `{option.items}`, "
                    "over which not exactly one part repeats",
                )
        self._read_size_repeats()
        self._read_steps()
        if self.top:
            self._read_layouts(data)
        elif any(isinstance(s, Mapping) and PAGES in s for s in self.fields.values()):
            self._shape("fields", f"marks a field `{PAGES}`, and declares no layouts")
        self._read_paged_sizes()
        self._read_physical_size(data)
        self._read_smallest_text(data)
        self._read_carries_position(data)

    def _read_lies_over(self) -> None:
        """The parts each part names under `lies-over`, which it lies over on purpose
        (DEC-066 point 1): names of parts written before it in the same `parts`, and so drawn
        before it. A name that is no part of them, the part's own, one of a part written
        after it, and a name's second writing are each refused, naming the part and the name
        alone, and say nothing; a name's first writing names its part. A value that is no
        list is `component-shape`, and names none."""
        order = list(self.parts)
        for place, (name, part) in enumerate(self.parts.items()):
            if LIES_OVER not in part.spec:
                continue
            where = f"parts.{name}.{LIES_OVER}"
            given = part.spec[LIES_OVER]
            if not isinstance(given, list):
                self._shape(where, f"the part `{name}` takes a list of names under `{LIES_OVER}`")
                continue
            named: list[str] = []
            written: set[str] = set()
            for each in given:
                said = f"the part `{name}` names `{each}` under `{LIES_OVER}`"
                if isinstance(each, str) and each in written:
                    why = f"{said} a second time"
                elif each == name:
                    why = f"the part `{name}` names itself under `{LIES_OVER}`"
                elif not isinstance(each, str) or each not in self.parts:
                    why = f"{said}, which is no part of the same `parts`"
                elif order.index(each) > place:
                    why = f"{said}, a part written after it, so drawn over it"
                else:
                    written.add(each)
                    named.append(each)
                    continue
                if isinstance(each, str):
                    written.add(each)
                self._issue(LIES_OVER_REFUSED, where, f"{why}: the name says nothing")
            self.lies_over[name] = tuple(named)

    def _read_paged_sizes(self) -> None:
        """A list whose items are pages takes no `cross-size` (DEC-038 point 1), and no
        `flex-wrap` (DEC-093 point 1): it repeats over a slot of pages, known once the
        layouts are read."""
        for part in self.parts.values():
            listed = part.spec.get("repeat")
            if part.kind != "repeat" or not (isinstance(listed, str) and listed in self.pages):
                continue
            for key in (CROSS_SIZE, FLEX_WRAP):
                if key in part.settings:
                    self._shape(
                        f"parts.{part.name}.{part.operator}.{key}",
                        f"the list `{part.name}` repeats over pages, and takes no `{key}`: a "
                        "page gets its size from the top that holds it",
                    )

    def _read_physical_size(self, data: Mapping[str, Any]) -> None:
        """Whether the component may declare its physical size (DEC-034 point 3): a page
        alone, or a top whose layouts are its pages' forms, may. A top whose slot holds pages
        gives each page its size by the parts that place it, and no other component prints
        at one, so their physical size is a finding, and the engine reads none. A brand's
        drawing declares none either (`Context._drawing`): one of a page alone is read with
        its top's, and prints at it. A top that declares one asks for its height through it,
        so a height under its `preferred` is a finding too."""
        if PHYSICAL_SIZE not in data:
            return
        if not self.top or self.pages:
            what = "a top whose slot holds pages" if self.top else "no top component"
            self._issue(
                PHYSICAL_SIZE,
                PHYSICAL_SIZE,
                f"declares a physical size, and is {what}: only a page alone, or a top whose "
                "layouts are its pages' forms, prints at one",
            )
            self.physical_size = None
        elif "height" in self.preferred:
            self._issue(
                PHYSICAL_SIZE,
                "preferred.height",
                "declares a physical size, and asks for a height by a formula: the engine sets "
                "its height from the width it asks for, in the physical size's proportion",
            )

    def _read_smallest_text(self, data: Mapping[str, Any]) -> None:
        """The smallest text size the top declares for each medium its pages are made for
        (DEC-055 points 2, 3 and 7): a fixed length, a positive number of px, or a share of
        the page (`_share`). Each fault is a finding, and its value is not read: the key on
        a component that is no top, a key that names no medium, a value that is no positive
        number and no formula, a switch, which a smallest size never takes, and a fixed
        length for `paper` on a top that declares a physical size, whose brand's width sets
        the scale it prints at. A brand's drawing that declares one is refused where the
        drawing is read (`Context._drawing`)."""
        declared = data.get(SMALLEST_TEXT)
        if declared is None:
            return
        if not self.top:
            self._shape(
                SMALLEST_TEXT,
                "declares a smallest text size, and is no top component: only the piece's "
                "top declares the smallest size of each medium its pages are made for",
            )
            return
        if not isinstance(declared, Mapping):
            self._shape(
                SMALLEST_TEXT, f"`{SMALLEST_TEXT}` takes a value for each medium, by its word"
            )
            return
        for medium, value in declared.items():
            where = f"{SMALLEST_TEXT}.{medium}"
            if medium not in MEDIA:
                self._shape(where, f"names no medium `{medium}`: the media are {', '.join(MEDIA)}")
            elif isinstance(value, Mapping):
                self._shape(
                    where,
                    f"the smallest size of `{medium}` switches: it is a value, never a switch, "
                    "so no option and no size chooses it",
                )
            elif fm.is_formula(value):
                share = self._share(where, value)
                if share is not None:
                    self.smallest_text[medium] = share
            elif not _positive(value):
                self._shape(
                    where,
                    f"the smallest size of `{medium}` is `{value}`: it takes a positive number "
                    "of px, or a formula of the page's size",
                )
            elif medium == PAPER and self.physical_size is not None:
                self._shape(
                    where,
                    f"gives `{PAPER}` a fixed smallest size, and declares a physical size: its "
                    "brand's width sets the scale it prints at, so a fixed length names no "
                    "printed size; give a share of the page, such as `=:page-height / 100`",
                )
            else:
                self.smallest_text[medium] = float(value)

    def _read_carries_position(self, data: Mapping[str, Any]) -> None:
        """Whether the top may declare, as it does, whether the current copy of a piece it
        starts carries the piece's position (DEC-085 point 3): a top alone declares it, as
        `true` or `false`. The key on a component that is no top, and a value of another
        shape, are each a finding, and leave the position out (`carries_position`). A brand's
        drawing that declares it is refused where the drawing is read (`Context._drawing`)."""
        if CARRIES_POSITION not in data:
            return
        if not self.top:
            self._shape(
                CARRIES_POSITION,
                "declares whether its current copy carries the position, and is no top "
                "component: only a piece's top declares it",
            )
        elif not isinstance(data[CARRIES_POSITION], bool):
            self._shape(
                CARRIES_POSITION,
                f"`{CARRIES_POSITION}` takes `true` or `false`: whether the current copy of a "
                "piece the top starts carries its position in its series",
            )

    def _share(self, where: str, text: str) -> fm.Formula | None:
        """A smallest text size given as a share of the page, read at `where`: a formula that
        gives a length, and reads only numbers and the size of the page a run lies on,
        `:page-width` and `:page-height` (DEC-055 points 3 and 7). Else None, with the
        formula's own finding."""
        try:
            formula = fm.parse(text)
        except fm.FormulaError as error:
            self._issue("formula-unreadable", where, str(error))
            return None
        for ref in formula.references():
            if not (isinstance(ref, fm.Engine) and ref.name in fm.PAGE_NAMES):
                self._issue(
                    "formula-reach",
                    where,
                    f"the formula `{text}` reads `{ref}`: a smallest text size reads only "
                    "numbers and the size of the page a run lies on, `:page-width` and "
                    "`:page-height`",
                )
                return None
        try:
            result = fm.dimension(formula, lambda _: fm.LENGTH)
        except fm.FormulaError as error:
            self._issue("formula-dimension", where, str(error))
            return None
        if result != fm.LENGTH:
            self._issue(
                "formula-dimension",
                where,
                f"the formula `{text}` gives {fm.dimension_name(result or 0)} where a length "
                "belongs",
            )
            return None
        return formula

    def _read_names(self, data: Mapping[str, Any]) -> None:
        """The names the component declares that YAML reads as another value than text. A
        top's own drawing of a layout declares none that the top does not."""
        if self.layout is not None and self.draws is None:
            return
        for where, message in component_names.problems(data):
            self._shape(where, message)

    def _read_options(self, options: Mapping[str, Any]) -> None:
        for name, decl in options.items():
            where = f"options.{name}"
            if name in self.fields or name in names.RESERVED_PLACING_KEYS:
                self._shape(where, f"`{name}` is an option and a field or a reserved key")
            if isinstance(decl, list) and decl and all(names.is_name(word) for word in decl):
                if SWITCH in decl or len(set(decl)) != len(decl):
                    self._shape(where, f"the option `{name}` repeats a word or takes `{SWITCH}`")
                self.options[name] = Option(name, words=tuple(decl))
            elif isinstance(decl, Mapping) and "item" in decl and set(decl) <= {"item", "point"}:
                if not _is_field(decl["item"], self.lists):
                    self._shape(where, f"the option `{name}` names no list field `{decl['item']}`")
                if decl.get("point", True) is not True:
                    self._shape(where, f"the option `{name}` takes `point: true` or no point")
                self.options[name] = Option(name, items=decl["item"], point="point" in decl)
            else:
                neither = f"the option `{name}` is neither words nor an item of a list"
                self._shape(where, component_names.words_problem(name, decl) or neither)

    def _read_kind(self, name: str, spec: Any) -> None:
        where = f"parts.{name}"
        if not names.is_name(name):
            self._shape(where, f"{names.quoted(name)} is not a name")
            return
        kinds = [kind for kind in KINDS if isinstance(spec, Mapping) and kind in spec]
        if len(kinds) != 1:
            self._shape(where, f"the part `{name}` is not exactly one of {', '.join(KINDS)}")
            return
        self.parts[name] = Part(name, kinds[0], spec, self.catalogue)
        # Every list's repeat is known before any formula is read, so a formula may read an
        # item option whose list a later part repeats over.
        listed = spec.get("repeat")
        if kinds[0] == "repeat" and _is_field(listed, self.lists):
            # Where two parts repeat over a list, no option names its items.
            self.repeats_over[listed] = "" if listed in self.repeats_over else name

    def _read_part(self, part: Part) -> None:
        where = f"parts.{part.name}"
        kind, spec = part.kind, part.spec
        for key in spec:
            if key == "height" and kind == "text":
                self._issue(
                    "two-owners",
                    f"{where}.height",
                    f"the height of the text `{part.name}` has two owners: the part gives "
                    "it, and its measured text sets it",
                )
            elif key not in (kind, "when", LIES_OVER, *PART_KEYS[kind]):
                self._shape(f"{where}.{key}", f"the {kind} `{part.name}` takes no `{key}`")
            elif key == slot_width.FALLBACK_WIDTH and "width" in spec:
                self._shape(f"{where}.{key}", slot_width.two_widths(part.name))
        connects = kind == "line" and "connect" in spec
        for key in REQUIRED.get(kind, ()):
            if key not in spec and not connects:
                self._shape(where, f"the {kind} `{part.name}` needs `{key}`")
        if connects:
            self._read_connect(part)
        if "when" in spec:
            self._read_when(f"{where}.when", spec["when"])
        for key in (*GEOMETRY, slot_width.FALLBACK_WIDTH):
            if key in spec and key in PART_KEYS[kind]:
                self._number(f"{where}.{key}", spec[key], fm.LENGTH)
        if kind in PRIMITIVES:
            self._read_properties(part)
        elif kind == "use":
            self._read_use(part)
        elif kind == "slot" and not _is_field(spec["slot"], self.fields):
            self._shape(f"{where}.slot", f"the slot `{part.name}` names no field `{spec['slot']}`")
        elif kind == "slot" and spec["slot"] in self.runs:
            self._shape(
                f"{where}.slot",
                f"the slot `{part.name}` places the field of runs `{spec['slot']}`, which only a "
                "text part shows",
            )
        elif kind == "repeat":
            self._read_repeat(part)

    def _read_connect(self, part: Part) -> None:
        """A line that connects the component's two ends, straight or with corners, the
        connector tool (DEC-005 point 2, DEC-011 point 1): only in a component that takes
        ends, and with none of a line's own ends, which the connector sets."""
        where = f"parts.{part.name}"
        if not self._declares_ends:
            self._shape(
                f"{where}.connect",
                f"the line `{part.name}` connects the component's ends, and it takes none: "
                "declare `ends: true`",
            )
        given = [key for key in ENDS_OF_LINE if key in part.spec]
        if given:
            self._shape(
                f"{where}.{given[0]}",
                f"the line `{part.name}` connects its component's ends, so it gives no "
                f"`{given[0]}`: the connector sets its ends",
            )
        self._switched(f"{where}.connect", part.spec["connect"], self._words(WORDS["connect"]))

    def _read_properties(self, part: Part) -> None:
        where = f"parts.{part.name}.{part.kind}"
        raw = part.spec[part.kind]
        if raw is not None and not isinstance(raw, Mapping):
            self._shape(where, f"the {part.kind} `{part.name}` holds no mapping of properties")
            return
        for key in REQUIRED_PROPERTIES.get(part.kind, ()):
            if key not in part.props:
                self._shape(where, f"the {part.kind} `{part.name}` needs `{key}`")
        if part.kind == "text" and ("content" in part.props) == ("fact" in part.props):
            self._shape(where, f"the text `{part.name}` names one of `content` and `fact`")
        if part.kind == "image" and sum(key in part.props for key in IMAGE_SOURCES) != 1:
            sources = ", ".join(f"`{source}`" for source in IMAGE_SOURCES)
            self._shape(where, f"the image `{part.name}` names exactly one of {sources}")
        if part.kind == "image":
            self._read_made_scene(part)
        # A text part that shows a field of runs may choose its role and paint by the
        # field's run styles (DEC-012 point 2), and each run's sign and ground (DEC-036
        # point 3).
        shown = part.props.get("content") if part.kind == "text" else None
        runs = shown if isinstance(shown, str) and shown in self.runs else None
        for key, value in part.props.items():
            at = f"{where}.{key}"
            if key not in PROPERTIES[part.kind]:
                self._shape(at, f"the {part.kind} `{part.name}` takes no property `{key}`")
            elif key in RUN_MARKS:
                self._read_run_mark(part, key, value, runs)
            elif key in PAINTS:
                self._switched(at, value, self._paint, nothing=True, runs=runs)
            elif key == "rx" and part.kind == "line" and "connect" not in part.spec:
                self._shape(
                    at,
                    f"the line `{part.name}` gives `rx`, the radius of a connector's turns, "
                    "and connects no ends: a line of its own ends turns nowhere",
                )
            elif key in LENGTHS:
                self._number(at, value, fm.LENGTH)
            elif key in WORDS:
                self._switched(at, value, self._words(WORDS[key]))
            elif key == "style":
                self._switched(at, value, self._role, runs=runs)
            elif key == "fact":
                if value not in FACT_WORDS:
                    self._shape(at, f"`fact` takes {', '.join(FACT_WORDS)}, and no `{value}`")
            elif key == "file":
                continue  # a picture file's bare name, judged where it is drawn
            elif key in made_scenes.KEYS:
                continue  # a 3D scene's, read with the image that shows it
            elif key == DRAWN_BY:
                self._read_drawn_by(part, value)
            elif key in ("role", "shadow"):
                self._role(at, value)  # a picture role or a shadow role, judged where it is drawn
            elif not _is_field(value, self.fields):  # content, produced
                self._shape(at, f"`{key}` names no field `{value}`")
            elif part.kind == "image" and value in self.runs:
                self._shape(
                    at,
                    f"the image `{part.name}` names the field of runs `{value}`, which only a "
                    "text part shows",
                )

    def _read_made_scene(self, part: Part) -> None:
        """What an image that shows a 3D scene gives beside its file (DEC-099 points 1 and 4):
        the brand's colour roles and the models the 3D scene reads, and its overhang. Only such an
        image gives them, and only a piece's own component shows one. It gives its height, since a
        3D scene has no proportions of its own."""
        where, props = f"parts.{part.name}.image", part.props
        given = [key for key in made_scenes.KEYS if key in props]
        if not made_scenes.names_scene(props.get("file")):
            for key in given:
                self._shape(
                    f"{where}.{key}",
                    f"the image `{part.name}` gives `{key}` and shows no 3D scene, whose file "
                    f"ends in `.{made_scenes.EXTENSION}`",
                )
            return
        file = props["file"]
        if self.use.partition("/")[0] != names.PIECE:
            self._shape(
                f"{where}.file",
                f"the image `{part.name}` shows the 3D scene `{file}`, which only a component of "
                "the piece's own may: it is made for one page",
            )
        if not made_scenes.is_bare_name(file):
            self._shape(
                f"{where}.file",
                f"`{file}` is no 3D scene's bare name: lower-case letters, digits and hyphens, "
                f"from a letter, then `.{made_scenes.EXTENSION}`",
            )
        if "height" not in part.spec:
            self._shape(
                f"parts.{part.name}",
                f"the image `{part.name}` needs `height`: a 3D scene has no proportions of its own",
            )
        for key in (made_scenes.ROLES, made_scenes.MODELS):
            held = props.get(key, [])
            if not isinstance(held, list) or not all(isinstance(each, str) for each in held):
                self._shape(f"{where}.{key}", f"`{key}` is a list of names")
            elif key == made_scenes.ROLES:
                for place, role in enumerate(held):
                    self._role(f"{where}.{key}.{place}", role)
        if made_scenes.OVERHANG in props:
            self._number(f"{where}.{made_scenes.OVERHANG}", props[made_scenes.OVERHANG], fm.LENGTH)

    def _read_drawn_by(self, part: Part, value: Any) -> None:
        """A title that names the picture that draws it (DEC-099 point 3): an image part of the
        same component that shows a 3D scene, which draws one title, a text of the content."""
        at = f"parts.{part.name}.text.{DRAWN_BY}"
        image = self.parts.get(value) if isinstance(value, str) else None
        if image is None or not made_scenes.names_scene(image.props.get("file")):
            self._shape(at, f"the text `{part.name}` names `{value}`, no image of a 3D scene")
        elif "content" not in part.props:
            self._shape(at, f"the text `{part.name}` shows a fact, which no 3D scene draws")
        elif {"sign", "ground"} & set(part.props):
            self._shape(
                at,
                f"the text `{part.name}` gives a run a sign or a ground, and a 3D scene draws "
                "letters alone",
            )
        elif drawn_by(self.parts, value) != part.name:
            self._shape(at, f"the 3D scene `{value}` draws another text already, and draws one")

    def _read_run_mark(self, part: Part, key: str, value: Any, runs: str | None) -> None:
        """A text part's choice of each run's sign, `true` or `false`, or of its ground, a
        paint or none (DEC-036 point 3). Only a text part that shows a field of runs makes
        either, and each reads its lengths from roles the foundations declare."""
        at = f"parts.{part.name}.text.{key}"
        if runs is None:
            self._shape(
                at,
                f"the text `{part.name}` chooses a run's {key}, and shows no field of runs",
            )
            return
        if key == "sign":
            self._switched(at, value, self._yes_or_no, runs=runs)
        else:
            self._switched(at, value, self._paint, nothing=True, runs=runs)
        for role in MARK_ROLES[key]:
            dimension, problem = self._ctx.role_dimension(role)
            if problem is None and dimension != fm.LENGTH:
                problem = "takes a number, not a length"
            if problem is not None and role not in self._roles_reported:
                self._roles_reported.add(role)
                code = "unknown-role" if "no value" in problem else "role-type"
                self._issue(code, at, f"a run's {key}, reading `@{role}`, {problem}")

    def _yes_or_no(self, where: str, value: Any) -> None:
        if not isinstance(value, bool):
            self._shape(where, f"`{value}` is neither `true` nor `false`")

    def _read_use(self, part: Part) -> None:
        where = f"parts.{part.name}"
        if not _is_use(part.spec["use"]):
            self._shape(f"{where}.use", component_names.no_use(part.spec["use"]))
        bound = part.spec.get("fields") or {}
        if not isinstance(bound, Mapping):
            self._shape(f"{where}.fields", "`fields` is not a mapping")
        else:
            for theirs, ours in bound.items():
                if not _is_field(ours, self.fields):
                    self._shape(f"{where}.fields.{theirs}", f"passes no field `{ours}` of its own")
                elif ours in self.path_lists:
                    self._shape(
                        f"{where}.fields.{theirs}",
                        f"passes the list of paths `{ours}` on to a component it places, which "
                        "no part does for now: only a text part of its own shows it",
                    )
                elif ours in self.runs and self.draws is not None:
                    # A brand's drawing that passes it on takes none of its runs, which asks
                    # the brand's releaser for attention (DEC-012 points 2 and 8).
                    self.runs_passed.setdefault(ours, f"{where}.fields.{theirs}")
                elif ours in self.runs:
                    self._shape(
                        f"{where}.fields.{theirs}",
                        f"passes the field of runs `{ours}` on to a component it places, which "
                        "no part does for now: only a text part of its own shows it",
                    )
        chosen = part.spec.get("options") or {}
        if not isinstance(chosen, Mapping):
            self._shape(f"{where}.options", "`options` is not a mapping")
        else:
            for theirs, word in chosen.items():
                self._switched(f"{where}.options.{theirs}", word, self._words(None))

    def _read_repeat(self, part: Part) -> None:
        where = f"parts.{part.name}"
        listed = part.spec["repeat"]
        issue = catalogue.repeat_issue(part.name, listed, self.catalogue)
        if issue is not None:
            self._issue(issue[0], f"{where}.repeat", issue[1])
        elif listed != catalogue.CASES and not _is_field(listed, self.lists):
            self._shape(f"{where}.repeat", f"repeats over `{listed}`, which is no list field")
        elif listed in self.path_lists:
            self._shape(
                f"{where}.repeat",
                f"the list `{part.name}` repeats over `{listed}`, a list of paths, which holds "
                "texts, not items: only a text part shows it, a path to a paragraph",
            )
        if "draw" in part.spec and not _is_use(part.spec["draw"]):
            self._shape(f"{where}.draw", component_names.no_use(part.spec["draw"]))
        if "colour" in part.spec:
            self._read_place_colour(part)
        operators = [name for name in OPERATORS if name in part.spec]
        if TRUNK in part.spec:
            self._read_trunk(part)
        if isinstance(listed, str) and listed in self._tie_lists:
            for name in operators:
                self._shape(
                    f"{where}.{name}",
                    f"the list `{part.name}` repeats over the ties of `{listed}`, each drawn "
                    "between its ends, so it lays nothing along a row or a column",
                )
            return
        if len(operators) != 1:
            self._shape(where, f"the list `{part.name}` takes one of `row` and `column`")
            return
        settings = part.spec[operators[0]] or {}
        if not isinstance(settings, Mapping):
            self._shape(f"{where}.{operators[0]}", "the operator holds no mapping")
            return
        for key, value in settings.items():
            at = f"{where}.{operators[0]}.{key}"
            if key == "gap":
                self._number(at, value, fm.LENGTH)
            elif key == CROSS_SIZE:
                # A branch of its switch may give none (DEC-038 point 1).
                self._switched(
                    at,
                    value,
                    lambda w, text: self._formula(w, text, fm.LENGTH, by_place=True),
                    nothing=True,
                )
            elif key == "sizes":
                self._switched(at, value, self._sizes)
            elif key == FLEX_WRAP and operators[0] != "row":
                self._shape(at, wrapping_checks.on_a_column(part.name))
            elif key in OPERATOR_WORDS:
                self._switched(at, value, self._words(WORDS[key]))
            else:
                self._shape(at, f"`{operators[0]}` takes no `{key}`")
        declared = self.list_fields.get(listed) if isinstance(listed, str) else None
        if "shares" in _leaves(settings.get("sizes")) and (declared is None or not declared.weight):
            self._shape(
                f"{where}.{operators[0]}.sizes",
                f"shares the line by the weight of `{listed}`, and declares no weight for it "
                "under `lists`",
            )
        if CROSS_SIZE in settings:
            self._read_cross_size(part)
        if FLEX_WRAP in settings or "sizes" in settings:
            for issue in wrapping_checks.problems(
                part.name,
                part.operator,
                settings,
                cross_size=CROSS_SIZE,
                sets=self._choices,
                taken=self._chosen,
                described=_described,
                reads_height=lambda text, chosen: self.reads_across(part, text, chosen),
            ):
                self._issue(*issue)

    def _sizes(self, where: str, value: Any) -> None:
        """`sizes`: one of its words, or a formula that gives a length, the width a row that
        wraps gives each item that asks for none (DEC-093 point 2)."""
        if fm.is_formula(value):
            self._formula(where, value, fm.LENGTH)
        else:
            self._words(WORDS["sizes"])(where, value)

    def _read_trunk(self, part: Part) -> None:
        """The end field of its list at which the ties a part draws share a trunk (DEC-043
        point 1): a name, never a switch, of one of the two end fields of the list of ties it
        repeats over, as the versions it is read with declare them. A drawing's list takes its
        top's end fields, so it is judged with the top it is read with. Where it names none,
        or the part repeats over no list of ties, it is refused, and the ties spread."""
        where, given = f"parts.{part.name}.{TRUNK}", part.spec[TRUNK]
        declared, listed = self.ties(part), part.spec.get("repeat")
        if declared is None or declared.ends is None:
            if listed not in self._tie_lists:  # a list's malformed ends are refused already
                self._shape(
                    where,
                    f"the part `{part.name}` declares `{TRUNK}`, and repeats over no list of "
                    "ties: only ties share a trunk",
                )
        elif not isinstance(given, str):
            self._shape(
                where,
                f"the part `{part.name}` takes the name of one of its list's end fields under "
                f"`{TRUNK}`, never a switch",
            )
        elif given not in declared.ends:
            fields = " and ".join(f"`{name}`" for name in declared.ends)
            self._shape(
                where,
                f"the part `{part.name}` shares a trunk at `{given}`, which is neither of its "
                f"list's end fields, {fields}: name one of them",
            )
        else:
            self.trunks[part.name] = ENDS[declared.ends.index(given)]

    def _read_cross_size(self, part: Part) -> None:
        """What a `cross-size` may not do, judged for each set of the options, the size axes
        and `:as` that hold together (DEC-038 point 7): read its part's size across the line
        where the part gives none, itself or through a named value, a loop of references;
        and give a size beside a `stretch` written in `align-items`, a value with two owners.
        Each is reported once, at the branch that breaks it, for the first set that does."""
        settings = part.settings
        base = f"parts.{part.name}.{part.operator}"
        raws = [settings[CROSS_SIZE], settings.get("align-items")]
        reported: set[tuple[str, str]] = set()
        for chosen in self._choices(raws):
            at = _described(chosen)
            where, value = self._chosen(f"{base}.{CROSS_SIZE}", settings[CROSS_SIZE], chosen)
            if value is None:
                continue  # it gives no size here
            if part.cross not in part.spec and self.reads_across(part, value, chosen):
                if ("loop", where) not in reported:
                    reported.add(("loop", where))
                    self._issue(
                        "loop",
                        where,
                        f"a loop of references{at}: the `{CROSS_SIZE}` of the list "
                        f"`{part.name}` reads the list's {part.cross}, which the part gives none "
                        f"of, so it is the greatest size `{CROSS_SIZE}` gives",
                    )
            if "align-items" not in settings:
                continue  # an alignment left unnamed places each item at the start
            aligned, word = self._chosen(f"{base}.align-items", settings["align-items"], chosen)
            if word == "stretch" and ("two-owners", aligned) not in reported:
                reported.add(("two-owners", aligned))
                self._issue(
                    "two-owners",
                    aligned,
                    f"the {part.cross} of each item of the list `{part.name}` has two owners"
                    f"{at}: `{CROSS_SIZE}` gives it, and `align-items: stretch` stretches it "
                    "to the line",
                )

    def _choices(self, raws: Sequence[Any]) -> Iterator[dict[str, str]]:
        """Each set of the branches the switches of `raws` take that hold together, and of
        those of the named values their formulas read, at any depth: one word of each option
        of words, one mode of each size axis a piece can name, and one value of `:as` in a
        drawing of a layout, each by what a switch names in `by`. A switch by anything else
        takes no branch, as it is reported apart."""
        found: dict[str, tuple[str, ...]] = {}
        seen: set[str] = set()
        pending = list(raws)
        while pending:
            value = pending.pop()
            if isinstance(value, Mapping) and SWITCH in value:
                by = str(value[SWITCH])
                found.setdefault(by, self._branches_of(by))
                pending.extend(branch for key, branch in value.items() if key != SWITCH)
                continue
            for name in _values_read(value):
                if name not in seen and name in self.values:
                    seen.add(name)
                    pending.append(self.values[name])
        named = sorted(by for by, branches in found.items() if branches)
        for branches in itertools.product(*(found[by] for by in named)):
            yield dict(zip(named, branches, strict=True))

    def _chosen(self, where: str, value: Any, chosen: Mapping[str, str]) -> tuple[str, Any]:
        """A value through its switches, each taking the branch `chosen` gives what it
        chooses by, with the key path of the branch taken. A switch by a size or by `:as`
        that leaves the chosen branch out takes its default's, as `Instance.pick` does."""
        while isinstance(value, Mapping) and SWITCH in value:
            by = str(value[SWITCH])
            word = chosen.get(by)
            if by.startswith(MARKED) and word not in value:
                axis = self._ctx.sizes.axes.get(by[len(MARKED) :])
                word = PLACED_AS[0] if by == AS else axis.default if axis is not None else None
            where, value = f"{where}.{word}", value.get(word)
        return where, value

    def _branches_of(self, by: str) -> tuple[str, ...]:
        """The branches a switch by `by` may take: an option's words, a size axis's modes, or
        the values of `:as` in a drawing of a layout; none for anything else."""
        if by == AS:
            return PLACED_AS if self.draws_layout else ()
        if by.startswith(MARKED):
            axis = self._ctx.sizes.axes.get(by[len(MARKED) :])
            return tuple(axis.modes) if axis is not None else ()
        option = self.options.get(by)
        return option.words if option is not None else ()

    def reads_across(
        self, part: Part, value: Any, chosen: Mapping[str, str], seen: set[str] | None = None
    ) -> bool:
        """Whether the formula `value`, under the branches `chosen`, reads `part`'s own size
        across its line, itself or through a named value, at any depth."""
        seen = set() if seen is None else seen
        try:
            references = fm.parse(value).references()
        except (fm.FormulaError, TypeError, AttributeError):
            return False  # reported where it is read
        for ref in references:
            if (
                isinstance(ref, fm.Path)
                and ref.option is None
                and len(ref.steps) == 1
                and ref.steps[0] == fm.Step(part.name)
                and ref.measure in ACROSS[part.cross]
            ):
                return True
            if isinstance(ref, fm.Value) and ref.name in self.values and ref.name not in seen:
                seen.add(ref.name)
                _, named = self._chosen(f"values.{ref.name}", self.values[ref.name], chosen)
                if self.reads_across(part, named, chosen, seen):
                    return True
        return False

    def _read_place_colour(self, part: Part) -> None:
        """The family a `repeat` part gives each place of its list (DEC-010 point 6): a
        family's name, a list of them, one for each place in turn, or a switch on an option
        of words that names each word, whose each branch is one of those, `STEPS`, an
        order's steps, which only a word gives and which lies in its branch alone (DEC-032
        point 3), or null, no family from the pattern. None names an order, nor one of its
        roles (point 6). The shape of a family's name, and of a list, is the schema's to
        judge."""
        where, value = f"parts.{part.name}.colour", part.spec["colour"]
        if not (isinstance(value, Mapping) and SWITCH in value):
            self._place_family(part, where, value, switched=False)
            return
        by = value[SWITCH]
        option = self.options.get(by) if isinstance(by, str) else None
        if option is None or not option.words:
            self._shape(
                where,
                f"the families of the places of `{part.name}` switch on `{by}`, which is no "
                "option of words: they switch on an option alone",
            )
            return
        branches = dict(value)
        for word, branch in value.items():
            if word != SWITCH and isinstance(branch, Mapping):
                self._shape(
                    f"{where}.{word}",
                    f"the branch `{word}` of the families of the places of `{part.name}` holds "
                    f"a mapping: it names a family, a list of them, `{STEPS}` or nothing",
                )
                branches[word] = None
        self._switched(
            where,
            branches,
            lambda at, family: self._place_family(part, at, family, switched=True),
            nothing=True,
        )

    def _place_family(self, part: Part, where: str, value: Any, *, switched: bool) -> None:
        """What a `repeat` part gives its places, through its switch: `STEPS` in a branch of
        a switch alone, or a family, or a list of them, none of which is an order (DEC-010
        point 6, DEC-032 points 3 and 6)."""
        if isinstance(value, list):
            for place, family in enumerate(value, start=1):
                self._place_listed(part, f"{where}#{place}", family)
        elif value != STEPS:
            self._family_named(
                where,
                value,
                f"the list `{part.name}` gives its places the family",
                f"a pattern gives a list's places an order's steps by `{STEPS}`, under a word",
            )
        elif not switched:
            self._shape(
                where,
                f"the list `{part.name}` gives its places `{STEPS}` under no word: an order's "
                "steps are a person's choice, by a word of an option, so `:steps` lies in a "
                "branch of a switch on one",
            )

    def _place_listed(self, part: Part, where: str, value: Any) -> None:
        """One place's family in a list of them: a family, which is no order, and never
        `STEPS`, which gives every place of a list a step, so it lies in a branch alone
        (DEC-010 point 6, DEC-032 points 3 and 6)."""
        if value == STEPS:
            self._shape(
                where,
                f"the list `{part.name}` names `{STEPS}` among the families of its places: an "
                "order's steps go to every place of a list, so `:steps` lies in a branch of a "
                "switch alone",
            )
            return
        self._family_named(
            where,
            value,
            f"the list `{part.name}` gives a place the family",
            f"a pattern gives a list's places an order's steps by `{STEPS}`, under a word",
        )

    def _read_steps(self) -> None:
        """Each word that gives a list's places an order's steps names no family for any
        place of that list (DEC-032 points 3 and 7): no other part over the list that may be
        drawn under the word names a family under it. The finding lies at the branch that
        gives the steps."""
        over: dict[str, list[Part]] = {}
        for part in self.parts.values():
            listed = part.spec.get("repeat")
            if part.kind == "repeat" and isinstance(listed, str):
                over.setdefault(listed, []).append(part)
        for listed, parts in over.items():
            for part in parts:
                for option, word in _steps_words(part.spec.get("colour")):
                    if not _drawn_under(part, option, word):
                        continue
                    named = [
                        other.name
                        for other in parts
                        if other is not part
                        and _drawn_under(other, option, word)
                        and _names_family(other.spec.get("colour"), option, word)
                    ]
                    if named:
                        self._issue(
                            ORDER_STEPS_FAMILY,
                            f"parts.{part.name}.colour.{word}",
                            f"gives the places of `{listed}` an order's steps under `{option}: "
                            f"{word}`, and the part `{named[0]}` may name a family for them "
                            "under it too: a word that gives a list the steps names no family "
                            "for any place of it",
                        )

    def _read_lists(self, data: Mapping[str, Any]) -> None:
        """What the component declares under `lists` (DEC-010 points 1 to 4, and 9, DEC-011
        points 1 and 8). Each entry is for a list field that a `repeat` part of its own
        repeats over, never the field that holds a top's pages. Its component field is a
        field of its own that holds no list and takes no runs, and that no part places or
        passes on. Each arrangement field is a name and no reserved key's, with its words,
        each once, and, for a weight, a share above zero for each word. A list takes one
        weight at most. A list of ties declares two end fields (`ends_problem`)."""
        for listed, decl in self._mapping(data, "lists").items():
            where = f"lists.{listed}"
            schema = self.fields.get(listed)
            if isinstance(schema, Mapping) and schema.get(PAGES) is True:
                self._shape(
                    where,
                    f"declares fields for `{listed}`, the list of its pages: a page's content is "
                    "its layout's or its component's, so the list takes no component field, "
                    "no arrangement field and no end field",
                )
                continue
            repeats = (p.spec.get("repeat") for p in self.parts.values() if p.kind == "repeat")
            if listed not in self.repeats_over and not catalogue.drawn_through_cases(
                listed, self.catalogue, repeats
            ):
                self._shape(
                    where, f"declares fields for `{listed}`, over which no part of it repeats"
                )
            if not isinstance(decl, Mapping):
                self._shape(
                    where,
                    f"`{listed}` holds no mapping of `component`, `arrangement` and `ends`",
                )
                continue
            for key in decl:
                if key not in LIST_KEYS:
                    self._shape(f"{where}.{key}", f"the entry of `{listed}` takes no `{key}`")
            if "component" in decl:
                self._read_component_field(f"{where}.component", listed, decl["component"])
            arrangement = decl.get("arrangement", {})
            if "ends" in decl:
                words = arrangement if isinstance(arrangement, Mapping) else {}
                problem = ends_problem(decl["ends"], [str(name) for name in words])
                if problem is not None:
                    self._shape(f"{where}.ends", f"the end fields of `{listed}`: `ends` {problem}")
            if not isinstance(arrangement, Mapping):
                self._shape(f"{where}.arrangement", "`arrangement` is not a mapping")
                continue
            weights = [
                name
                for name, each in arrangement.items()
                if self._read_arrangement(f"{where}.arrangement.{name}", name, each)
                and "shares" in each
            ]
            for name in weights[1:]:
                self._shape(
                    f"{where}.arrangement.{name}",
                    f"`{listed}` has the weight `{weights[0]}` already: an item takes one share "
                    "of its line",
                )

    def _read_component_field(self, where: str, listed: str, name: Any) -> None:
        """A list's component field: a field of the component's own that holds no list,
        which no part places or passes on, since it places nothing (DEC-010 point 1)."""
        if not _is_field(name, self.fields):
            self._shape(where, f"the component field of `{listed}` names no field `{name}`")
            return
        if name in self.lists:
            self._shape(
                where,
                f"the component field `{name}` is a list field: it holds one mapping, which "
                "names a component",
            )
        if name in self.runs:
            self._shape(
                where,
                f"the component field `{name}` is a field of runs: it holds one mapping, which "
                "names a component, never runs",
            )
        for part in self.parts.values():
            bound = part.spec.get("fields") if part.kind == "use" else None
            if part.kind == "slot" and part.spec.get("slot") == name:
                done = "places"
            elif isinstance(bound, Mapping) and name in bound.values():
                done = "passes on"
            else:
                continue
            self._shape(
                where,
                f"the part `{part.name}` {done} the component field `{name}`, which places "
                f"nothing: it names the component of each item of `{listed}`",
            )

    def _read_arrangement(self, where: str, name: Any, decl: Any) -> bool:
        """An arrangement field of a list (DEC-010 points 2 to 4): a name and no reserved
        key's, which takes one of its `words`, the first the default; a weight also gives
        `shares`, a number above zero for each word and no other. True where its words
        may be read."""
        if not names.is_name(name) or name in names.RESERVED_PLACING_KEYS:
            self._shape(
                where, f"the arrangement field {names.quoted(name)} is no name, or a reserved key's"
            )
            return False
        if not isinstance(decl, Mapping):
            self._shape(where, f"the arrangement field `{name}` holds no mapping of `words`")
            return False
        for key in decl:
            if key not in ARRANGEMENT_KEYS:
                self._shape(f"{where}.{key}", f"an arrangement field takes no `{key}`")
        problem = _words_problem(decl.get("words"))
        if problem is not None:
            self._shape(f"{where}.words", f"the arrangement field `{name}` {problem}")
            return False
        if "shares" in decl and _shares(decl["words"], decl) is None:
            self._shape(
                f"{where}.shares",
                f"the weight `{name}` gives each of its words a share above zero, and names no "
                "other word",
            )
        return True

    def _read_when(self, where: str, when: Any, *, by: str = "") -> None:
        """A part's `when`: a field, an option's words, or a switch by a size, or by `:as`,
        whose each branch is `true`, `false` or one of those, never a switch again (DEC-021
        point 3, DEC-034 point 7). Given `by`, the marked name of such a switch, it reads
        one of its branches."""
        if _by_marked(when) and not by:
            for value in self._marked_branches(where, when, "`when` switches"):
                if not isinstance(when[value], bool):
                    self._read_when(f"{where}.{value}", when[value], by=str(when[SWITCH]))
            return
        if isinstance(when, str):
            if when not in self.fields:
                self._shape(where, f"`when` names no field `{when}`")
            return
        if isinstance(when, Mapping) and len(when) == 1:
            ((name, words),) = when.items()
            option = self.options.get(name)
            listed = words if isinstance(words, list) else [words]
            if option is None or not option.words:
                self._shape(where, f"`when` names no option of words `{name}`")
            elif not all(word in option.words for word in listed):
                self._shape(where, f"`when` names a word the option `{name}` lacks")
            else:
                self.option_reads.setdefault(name, set()).update(listed)
            return
        if by:
            self._shape(
                where,
                f"a branch of a `when` by {'`:as`' if by == AS else 'a size'} takes `true`, "
                "`false`, a field, or `{<option>: [<word>, ...]}`",
            )
            return
        self._shape(
            where,
            "`when` takes a field, `{<option>: [<word>, ...]}`, or a switch on a size, "
            "`{by: :<axis>, <mode>: ...}`",
        )

    def _read_size_repeats(self) -> None:
        """Two parts or more that repeat over one list, a `when` by a size among theirs: at
        each combination of the modes of the axes those read, exactly one of them may be
        drawn, so each item is drawn once at every size (DEC-021 points 4, 5 and 7). Every
        part over the list counts, whatever its `when` (`_may_draw`). The finding lies at the
        first `when` by a size. One that reads no size axis is reported already."""
        over: dict[str, list[Part]] = {}
        for part in self.parts.values():
            listed = part.spec.get("repeat")
            if part.kind == "repeat" and isinstance(listed, str):
                over.setdefault(listed, []).append(part)
        known = self._ctx.sizes.axes
        for listed, parts in over.items():
            sized = [part for part in parts if _by_size(part.spec.get("when"))]
            read = sorted({str(part.spec["when"][SWITCH])[len(MARKED) :] for part in sized})
            if len(parts) < 2 or not sized or any(axis not in known for axis in read):
                continue
            for modes in itertools.product(*(known[axis].modes for axis in read)):
                at = dict(zip(read, modes, strict=True))
                drawn = [part for part in parts if _may_draw(part.spec.get("when"), at, known)]
                if len(drawn) == 1:
                    continue
                shown = " and ".join(f"`{mode}` of `{axis}`" for axis, mode in at.items())
                self._issue(
                    SIZE_REPEAT,
                    f"parts.{sized[0].name}.when",
                    f"the parts {', '.join(f'`{p.name}`' for p in parts)} repeat over "
                    f"`{listed}`, and at {shown} {len(drawn)} of them may be drawn: exactly "
                    "one may be drawn at each mode, so each item is drawn once",
                )
                break

    def _read_layouts(self, data: Mapping[str, Any]) -> None:
        layouts = data.get("layouts")
        forms = page_forms(data)
        if forms is not None:
            self._read_forms(data, forms)
            return
        if not isinstance(layouts, Mapping) or len(layouts) != 1:
            self._shape(
                "layouts",
                "a top component declares one layout, unless its layouts are its pages' "
                "forms, each with its own drawing",
            )
            return
        self._whole = str(next(iter(layouts)))
        pages = set()
        for layout, decl in layouts.items():
            slots = decl.get("slots") if isinstance(decl, Mapping) else None
            if isinstance(decl, Mapping) and "preferred" in decl:
                self._shape(
                    f"layouts.{layout}.preferred",
                    f"the layout `{layout}` says its page's height, as only a layout that is "
                    "a page's form does: this top's own `preferred` says the size it asks for",
                )
            if not isinstance(slots, Mapping):
                self._shape(f"layouts.{layout}", f"the layout `{layout}` declares no slots")
                continue
            for slot, slot_decl in slots.items():
                if slot not in self.fields:
                    self._shape(f"layouts.{layout}.slots.{slot}", f"the slot `{slot}` is no field")
                if isinstance(slot_decl, Mapping) and slot_decl.get("pages") is True:
                    pages.add(slot)
                for mark, what in ((RUNS, "as taking runs"), (PATHS, "as holding paths")):
                    if isinstance(slot_decl, Mapping) and mark in slot_decl:
                        self._shape(
                            f"layouts.{layout}.slots.{slot}.{mark}",
                            f"marks the slot `{slot}` {what}: the slot names a field of the "
                            "top, and the field takes the mark",
                        )
        self.pages = frozenset(pages)

    def _read_forms(self, data: Mapping[str, Any], forms: PageForms) -> None:
        """A top whose layouts are its pages' forms (DEC-010 point 5): one list field of its
        own marked as holding its pages, no parts of its own, and for each layout its slots
        and its own drawing (DEC-009 point 1). Each drawing is read as a component of its
        own that draws one page: its fields are the layout's slots and the top's other
        fields, and it shares the top's options, states, colour, values and size (DEC-009
        point 5). What it finds lies in the top's file, its parts' under
        `layouts.<layout>`."""
        self.forms = True
        if len(forms.fields) != 1:
            marked = ", ".join(f"`{name}`" for name in forms.fields) or "none"
            self._shape(
                "fields",
                f"a top whose layouts are its pages' forms marks one field `{PAGES}: true`, "
                f"the list of its pages; it marks {marked}",
            )
        elif forms.fields[0] not in self.lists:
            self._shape(
                f"fields.properties.{forms.fields[0]}",
                f"the field `{forms.fields[0]}` holds pages, and is no list field",
            )
        else:
            self.pages_field = forms.fields[0]
        if self.parts:
            self._shape(
                "parts",
                "a top whose layouts are its pages' forms draws nothing around its pages: "
                "each layout's `parts` draw a whole page",
            )
        # A layout's drawing lies in the top's file, so it reads the top's tokens (DEC-035
        # point 3).
        shared = ("options", "states", "colour", "values", TOKENS)
        others = {name: s for name, s in self.fields.items() if name not in forms.fields}
        layouts = data.get("layouts")
        if not isinstance(layouts, Mapping) or not layouts:
            self._shape("layouts", "a top whose layouts are its pages' forms declares no layouts")
            return
        for layout, decl in layouts.items():
            where = f"layouts.{layout}"
            slots, required = forms.layouts[layout]
            if not isinstance(decl, Mapping) or not isinstance(decl.get("slots"), Mapping):
                self._shape(where, f"the layout `{layout}` declares no slots")
            for slot, schema in slots.items():
                self._read_slot(f"{where}.slots.{slot}", layout, slot, schema)
                if slot in others:
                    self._shape(
                        f"{where}.slots.{slot}",
                        f"the slot `{slot}` is also a field of the top, which the layout's "
                        "drawing takes too",
                    )
            for slot in required:
                if slot not in slots:
                    self._shape(f"{where}.required", f"requires `{slot}`, which is no slot of it")
            parts = decl.get("parts") if isinstance(decl, Mapping) else None
            if not isinstance(parts, Mapping):
                self._shape(
                    where,
                    f"the layout `{layout}` has no drawing of its own: each layout of a top "
                    "whose layouts are its pages' forms draws a page with its `parts`",
                )
                continue
            preferred = self._page_height(where, layout, decl)
            drawing = Component(
                self.use,
                {
                    **{key: data[key] for key in shared if key in data},
                    **(self._page_data(layout) or {}),
                    "parts": parts,
                    **preferred,
                },
                self._ctx,
                layout=layout,
            )
            for code, at, message in drawing.issues:
                own = at.partition(".")[0] in ("parts", "lists", "preferred")
                at = f"{where}.{at}" if own else at
                if (code, at, message) not in self.issues:
                    self.issues.append((code, at, message))
            self.drawings[layout] = drawing

    def _page_height(self, where: str, layout: str, decl: Mapping[str, Any]) -> dict[str, Any]:
        """What a layout that is a page's form asks for its page, as its drawing's
        `preferred` (DEC-022 point 3): its height alone, by a formula on its parts. A width
        is refused, since a page gets the top's width. Where the top asks for no height, by
        a formula or through its physical size (DEC-034 point 3), a layout that says none is
        refused, since its page would get no height."""
        preferred = decl.get("preferred")
        if isinstance(preferred, Mapping) and "width" in preferred:
            self._shape(
                f"{where}.preferred.width",
                f"the layout `{layout}` says a width, and a page gets the top's width: a "
                "layout says its page's height alone",
            )
        says = isinstance(preferred, Mapping) and "height" in preferred
        if not self.asks_for("height") and not says:
            self._shape(
                f"{where}.preferred",
                f"the top asks for no height, so the layout `{layout}` says its page's "
                "height under `preferred`, by a formula on its parts",
            )
        if not isinstance(preferred, Mapping):
            return {} if preferred is None else {"preferred": preferred}
        return {"preferred": {size: f for size, f in preferred.items() if size != "width"}}

    def _read_slot(self, where: str, layout: str, slot: str, schema: Any) -> None:
        """A slot of a layout that is a page's form: a page's field, so no reserved key's
        name nor `layout`, and never a list of pages, which would be a page inside a
        page."""
        if slot == LAYOUT:
            self._shape(
                where,
                f"the layout `{layout}` declares a slot `{LAYOUT}`, the key by which a page "
                "names its layout",
            )
        elif slot in names.RESERVED_PLACING_KEYS:
            self._shape(where, f"the slot `{slot}` takes a reserved key's name")
        if isinstance(schema, Mapping) and (schema.get("pages") is True or PAGES in schema):
            self._shape(
                where,
                f"the slot `{slot}` holds pages in a layout that is a page's form: a page "
                "inside a page",
            )

    # -- fields of runs

    def _read_runs(self, data: Mapping[str, Any]) -> None:
        """The component's fields of runs (DEC-012 points 1, 2 and 8), judged once every
        part and layout is read. Each mark lies directly on one of its fields, or on a slot
        of a layout that is a page's form, never below one, and no `$ref` leads to a
        marked schema. A marked field takes text alone, and declares its words, each a
        name, once. A field of more than one word is one that some text part of the
        component, a top's own drawing included, chooses its role or paint by. A top's own
        drawing of a layout, and a brand's, leave all of this to the top that declares it."""
        if self.layout is not None or self.draws is not None:
            return
        fields = data.get("fields")
        if isinstance(fields, Mapping) and RUNS in fields:
            self._shape(f"fields.{RUNS}", "marks the schema of all its fields as taking runs")
        drawn = set(self.chosen_by)
        for drawing in self.drawings.values():
            drawn |= drawing.chosen_by
        self._read_marks("fields", self.fields, fields, drawn)
        layouts = data.get("layouts") if self.forms else None
        for layout, decl in (layouts if isinstance(layouts, Mapping) else {}).items():
            slots = decl.get("slots") if isinstance(decl, Mapping) else None
            if isinstance(slots, Mapping):
                drawing = self.drawings.get(layout)
                chosen = drawing.chosen_by if drawing is not None else set()
                root = {"type": "object", "properties": slots}
                self._read_marks(f"layouts.{layout}.slots", slots, root, chosen, slots=True)

    def _read_marks(
        self,
        where: str,
        properties: Mapping[str, Any],
        root: Any,
        chosen: set[str],
        *,
        slots: bool = False,
    ) -> None:
        """The marks of fields of runs among `properties`, the fields or a layout's slots
        at `where`, whose `$ref`s lead within `root`; `chosen`, the fields of runs some
        text part chooses by."""
        for name, schema in properties.items():
            at = f"{where}.{name}" if slots else f"{where}.properties.{name}"
            for below in _marks_below(schema, at):
                self._shape(
                    below,
                    f"marks a schema below the field `{name}` as taking runs: only a field "
                    "itself, or a layout's slot, takes runs",
                )
            for path, ref in _refs(schema, at):
                target = _target(ref, root)
                if isinstance(target, Mapping) and RUNS in target:
                    self._shape(
                        path,
                        f"`$ref: {ref}` leads to a field of runs, so another field would take "
                        "runs through it",
                    )
            if not isinstance(schema, Mapping) or RUNS not in schema:
                continue
            problem = run_problem(str(name), schema)
            if problem is not None:
                self._shape(f"{at}.{RUNS}", problem)
            elif len(schema[RUNS]) > 1 and name not in chosen:
                self._shape(
                    f"{at}.{RUNS}",
                    f"the field of runs `{name}` declares {len(schema[RUNS])} words, and no "
                    "text part chooses its role, its paint, a run's sign or its ground by them",
                )

    # -- fields of paths, and lists that hold no items

    def _read_paths(self, data: Mapping[str, Any]) -> None:
        """The component's fields of paths (DEC-056 points 1 and 5), judged once every part
        and layout is read, as its fields of runs are: each mark lies directly on one of its
        fields, or on a slot of a layout that is a page's form, never below one, and no
        `$ref` leads to a marked schema; a marked field holds a path or a list of paths
        (`paths_problem`). Each field or such slot whose schema admits a list of entries that
        are not mappings, and that carries neither the mark of runs nor that of paths, asks
        the component's releaser for attention (`LIST_UNMARKED`): such a list holds no items,
        runs or paths. A field that holds a top's pages holds pages, which the check reads
        as mappings, so it takes none. A top's own drawing of a layout, and a brand's, leave
        all of this to the top that declares it."""
        if self.layout is not None or self.draws is not None:
            return
        fields = data.get("fields")
        if isinstance(fields, Mapping) and PATHS in fields:
            self._shape(f"fields.{PATHS}", "marks the schema of all its fields as holding paths")
        self._read_path_marks("fields", self.fields, fields)
        layouts = data.get("layouts") if self.forms else None
        for layout, decl in (layouts if isinstance(layouts, Mapping) else {}).items():
            slots = decl.get("slots") if isinstance(decl, Mapping) else None
            if isinstance(slots, Mapping):
                root = {"type": "object", "properties": slots}
                self._read_path_marks(f"layouts.{layout}.slots", slots, root, slots=True)

    def _read_path_marks(
        self, where: str, properties: Mapping[str, Any], root: Any, *, slots: bool = False
    ) -> None:
        """The marks of fields of paths among `properties`, the fields or a layout's slots at
        `where`, whose `$ref`s lead within `root`; and each list among them that holds no
        items, runs or paths."""
        for name, schema in properties.items():
            at = f"{where}.{name}" if slots else f"{where}.properties.{name}"
            for below in _marks_below(schema, at, PATHS):
                self._shape(
                    below,
                    f"marks a schema below the field `{name}` as holding paths: only a field "
                    "itself, or a layout's slot, holds paths",
                )
            for path, ref in _refs(schema, at):
                target = _target(ref, root)
                if isinstance(target, Mapping) and PATHS in target:
                    self._shape(
                        path,
                        f"`$ref: {ref}` leads to a field of paths, so another field would hold "
                        "paths through it",
                    )
            if not isinstance(schema, Mapping):
                continue
            if PATHS in schema:
                problem = paths_problem(str(name), schema)
                if problem is not None:
                    self._shape(f"{at}.{PATHS}", problem)
            elif (
                is_list(schema)
                and RUNS not in schema
                and schema.get(PAGES) is not True
                and _admits_texts(schema, root)
            ):
                self.attention.append(
                    (
                        LIST_UNMARKED,
                        at,
                        f"the field `{name}` takes a list whose entries may be no "
                        f"mappings, and carries neither `{RUNS}` nor `{PATHS}`: such a list "
                        "holds no items, runs or paths, so nothing the format gives a list, such "
                        "as an item's id or a path's check, reaches what it holds",
                    )
                )

    # -- the catalogue's list

    def _read_catalogue(self, data: Mapping[str, Any]) -> None:
        """The list field the component marks as its catalogue's (DEC-092 point 1): a top's
        own list field, one at most, that holds no pages, the mark directly on it, never below
        a field (`catalogue.mark_problems`). A top's own drawing of a layout, and a brand's,
        leave this to the top that declares it."""
        if self.layout is not None or self.draws is not None:
            return
        pages = {name for name in self.lists if self.fields[name].get(PAGES) is True}
        for where, message in catalogue.mark_problems(
            self.fields,
            data.get("fields"),
            self.lists,
            pages,
            top=self.top,
            marks_below=lambda schema, at: _marks_below(schema, at, catalogue.MARK),
        ):
            self._shape(where, message)

    # -- values, which may switch on an option

    def _switched(
        self,
        where: str,
        value: Any,
        check: Callable[[str, Any], None],
        *,
        nothing: bool = False,
        runs: str | None = None,
    ) -> None:
        """Checks a value, or each branch of its switch; `nothing` lets a branch be null.
        A switch names an option of words, or, where `runs` names the field of runs a text
        part shows, that field's run styles: a text part's role and paint alone choose by
        them (DEC-012 point 2), and its runs' signs and grounds (DEC-036 point 3). It names
        each of their words and no other. In a brand's
        drawing, a word it leaves out is one the drawing does not take, which asks the
        brand's releaser for attention and never fails (`switch_gaps`, DEC-009 point 9, DEC-012
        point 8); a word the top does not declare still fails."""
        if not (isinstance(value, Mapping) and SWITCH in value):
            check(where, value)
            return
        by = value[SWITCH]
        if _by_marked(value):
            for branch in self._marked_branches(where, value, "switches"):
                if not (nothing and value[branch] is None):
                    self._switched(
                        f"{where}.{branch}", value[branch], check, nothing=nothing, runs=runs
                    )
            return
        if isinstance(by, str) and by in self.runs:
            if by != runs:
                self._shape(
                    where,
                    f"chooses by the run styles of `{by}`, which only the role, the paint, "
                    f"the sign and the ground of a text part that shows `{by}` choose by",
                )
                return
            self.chosen_by.add(by)
            words, named = self.runs[by], f"the run styles of `{by}`"
        else:
            option = self.options.get(by) if isinstance(by, str) else None
            if option is None or not option.words:
                self._shape(where, f"switches on `{by}`, which is no option of words")
                return
            words, named = option.words, f"`{option.name}`"
            self.option_reads.setdefault(option.name, set()).update(w for w in words if w in value)
        branches = {key for key in value if key != SWITCH}
        if self.draws is not None:
            for word in words:
                if word not in branches:
                    self.switch_gaps.setdefault(str(by), {}).setdefault(word, where)
            others = sorted(map(str, branches - set(words)))
            if others:
                self._shape(
                    where,
                    f"the switch on {named} names {', '.join(others)}, which the top does not "
                    f"declare for it: its words are {', '.join(words)}",
                )
        elif branches != set(words):
            self._shape(
                where,
                f"the switch on {named} names {', '.join(sorted(map(str, branches)))}, not each "
                f"word of it: {', '.join(words)}",
            )
        for word in words:
            if word in value and not (nothing and value[word] is None):
                self._switched(f"{where}.{word}", value[word], check, nothing=nothing, runs=runs)

    def _marked_branches(self, where: str, value: Mapping[str, Any], what: str) -> list[str]:
        """The branches of a switch or a `when` by a marked name that are read in turn: by
        `:as`, those that name its values (`_as_branches`); by a size, those that name its
        axis's modes (`_size_axis`, `_size_branches`). `what` says which it is, in a
        finding."""
        if value[SWITCH] == AS:
            return self._as_branches(where, value, what)
        axis = self._size_axis(where, value[SWITCH], what)
        return self._size_branches(where, value, axis)

    def _as_branches(self, where: str, value: Mapping[str, Any], what: str) -> list[str]:
        """The branches of a switch or a `when` by `:as` that name its values, each read in
        turn (DEC-034 point 7). Only a drawing of a layout reads `:as`, so elsewhere none is
        read. The switch names the default, `page`, which takes `part` where it leaves it
        out, and names no other value. Each break is reported."""
        if not self.draws_layout:
            self._issue(
                AS_SWITCH,
                where,
                f"{what} on `{AS}`, which only a drawing of a layout reads, the top's own or a "
                "brand's: whether its instance is a page or part of one",
            )
            return []
        default = PLACED_AS[0]
        branches = [str(key) for key in value if key != SWITCH]
        if default not in branches:
            self._issue(
                AS_SWITCH,
                where,
                f"the switch on `{AS}` names no branch for `{default}`, its default, which "
                "takes each value it leaves out",
            )
        for branch in branches:
            if branch not in PLACED_AS:
                self._issue(
                    AS_SWITCH,
                    f"{where}.{branch}",
                    f"the switch on `{AS}` names `{branch}`, which is no value of it (its "
                    f"values: {', '.join(PLACED_AS)})",
                )
        return [branch for branch in branches if branch in PLACED_AS]

    def _size_axis(self, where: str, by: str, what: str) -> AxisLike | None:
        """The size axis that the marked name `by`, `:<axis>`, of a switch or a `when` reads
        (DEC-021 point 3); None where it reads none a piece can name, a value axis or a name
        the engine holds included, which is reported."""
        axis = self._ctx.sizes.axes.get(by[len(MARKED) :])
        if axis is None:
            known = ", ".join(f"`{MARKED}{name}`" for name in sorted(self._ctx.sizes.axes))
            self._issue(
                SIZE_SWITCH,
                where,
                f"{what} on `{by}`, which reads no size axis a piece can name (the size axes: "
                f"{known or 'none'})",
            )
        return axis

    def _size_branches(
        self, where: str, value: Mapping[str, Any], axis: AxisLike | None
    ) -> list[str]:
        """The branches of a switch by a size that name a mode of its axis, each read in
        turn. The switch names the axis's default, which takes each mode it leaves out, and
        names no other word (DEC-021 point 3); none where it reads no size axis."""
        if axis is None:
            return []
        by = value[SWITCH]
        branches = [str(key) for key in value if key != SWITCH]
        if axis.default not in branches:
            self._issue(
                SIZE_SWITCH,
                where,
                f"the switch on `{by}` names no branch for `{axis.default}`, the axis's "
                "default, which takes each mode it leaves out",
            )
        for branch in branches:
            if branch not in axis.modes:
                self._issue(
                    SIZE_SWITCH,
                    f"{where}.{branch}",
                    f"the switch on `{by}` names `{branch}`, which is no mode of the axis "
                    f"(its modes: {', '.join(axis.modes)})",
                )
        return [branch for branch in branches if branch in axis.modes]

    def _number(self, where: str, value: Any, expected: int | None) -> None:
        self._switched(where, value, lambda at, text: self._formula(at, text, expected))

    def _paint(self, where: str, value: Any) -> None:
        if isinstance(value, str) and value.startswith(FAMILY):
            if names.is_segment(value[len(FAMILY) :]):
                return
        if not names.is_token_path(value):
            self._shape(where, f"`{value}` is not a role's token path, nor `{FAMILY}<member>`")
            return
        self._read_role(where, value)
        order = self._ctx.order()
        own = self.use.partition("/")[0] == names.PIECE
        if order is not None and value in order.roles and not own:
            self._issue(
                ORDER_NAMED,
                where,
                f"paints with `{value}`, a role of an order, by its name: a brand tunes an "
                "order's colours for its steps alone, which only a list's places take, so no "
                "part of a library's component paints with one; content may point a part at "
                "it by `override`",
            )

    def _family_named(self, where: str, value: Any, what: str, why: str) -> None:
        """A family named where `what` names one, which is never an order, by the name of
        its roles, nor one of its roles (DEC-032 point 6); `why` says what that family says
        instead, in the finding."""
        if not isinstance(value, str):
            return
        order = self._ctx.order()
        if value == names.ORDER or (order is not None and value in order.roles):
            self._issue(
                ORDER_NAMED,
                where,
                f"{what} `{value}`, an order's, where a colour family is named: {why}, and only "
                "a list's places take an order's steps, under a word of an option",
            )

    def _role(self, where: str, value: Any) -> None:
        if not names.is_token_path(value):
            self._shape(where, f"`{value}` is not a role's token path")
            return
        self._read_role(where, value)

    def _words(self, words: tuple[str, ...] | None) -> Callable[[str, Any], None]:
        def check(where: str, value: Any) -> None:
            if not names.is_name(value) or (words is not None and value not in words):
                self._shape(
                    where, f"`{value}` is not {'one of ' + ', '.join(words) if words else 'a word'}"
                )

        return check

    # -- formulas

    def _formula(
        self, where: str, text: Any, expected: int | None, *, by_place: bool = False
    ) -> None:
        """Reads a formula at its key path and checks it; `formulas` holds it, or `None`.
        Only a `cross-size`, `by_place`, reads `:place` and `:places` (DEC-038 point 2)."""
        self.formulas[where] = None
        if not fm.is_formula(text):
            self._issue(
                "formula-unreadable", where, f"`{text}` is not a formula, which starts with `=`"
            )
            return
        try:
            formula = fm.parse(text)
        except fm.FormulaError as error:
            self._issue("formula-unreadable", where, str(error))
            return
        for ref in formula.references():
            if isinstance(ref, fm.Role):
                self._read_role(where, ref.path)
        for ref in formula.references():
            problem = self._unreachable(ref)
            if isinstance(ref, fm.Engine) and ref.name in fm.PLACE_NAMES and not by_place:
                problem = (
                    f"reads `{ref}`, which only the `{CROSS_SIZE}` of a row or a column reads: "
                    "the place of the item it sizes, or how many its list draws"
                )
            if isinstance(ref, fm.Engine) and ref.name in fm.PAGE_NAMES:
                problem = (
                    f"reads `{ref}`, which only a top's `{SMALLEST_TEXT}` reads: the size of "
                    "the page a run lies on"
                )
            if problem:
                self._issue("formula-reach", where, f"the formula `{text}` {problem}")
                return
        try:
            result = fm.dimension(formula, lambda ref: self._dimension(ref, where))
        except fm.FormulaError as error:
            self._issue("formula-dimension", where, str(error))
            return
        if expected is not None and result is not None and result != expected:
            self._issue(
                "formula-dimension",
                where,
                f"the formula `{text}` gives {fm.dimension_name(result)} where "
                f"{fm.dimension_name(expected)} belongs",
            )
            return
        self.formulas[where] = formula

    def _unreachable(self, ref: fm.Reference) -> str | None:
        """Why a formula of this component may not read `ref`, as far as reading the
        component alone tells; the rest is found when the scene is computed. A measure of a
        line's own stretch reads only a line (DEC-043 point 7)."""
        problem = self._out_of_reach(ref)
        if problem is None and isinstance(ref, fm.Path) and ref.measure in fm.OWN_MEASURES:
            return self._no_line(ref)
        return problem

    def _no_line(self, ref: fm.Path) -> str | None:
        """Why `ref`, which reads a measure of a line's own stretch, reads no line, as far as
        reading the component alone tells: it reads an end, or the item or the point an
        option gives, or names a part of its own that is no line, or an item of a list. What
        a step below an item or a placed component reaches is found when the scene is
        computed."""
        said = f"reads `{ref}`: `{ref.measure}` is a measure of a line, and"
        if ref.option is not None:
            return None if ref.steps else f"{said} `{{{ref.option}}}` gives no line"
        first = ref.steps[0]
        part = self.parts.get(first.name)
        if part is None or len(ref.steps) > 1:
            return None
        if first.item is not None:
            return f"{said} `{first}` is an item of a list"
        return f"{said} `{first.name}` is a {part.kind}" if part.kind != "line" else None

    def _out_of_reach(self, ref: fm.Reference) -> str | None:
        if isinstance(ref, fm.Value):
            return None if ref.name in self.values else f"names no value `{ref.name}`"
        if not isinstance(ref, fm.Path):
            return None
        if ref.option in ENDS and self.takes_ends:
            # An end is the element drawn for its item, which names no part (DEC-011 point 4).
            return f"reads below the end `{{{ref.option}}}`" if ref.steps else None
        if ref.option is not None:
            option = self.options.get(ref.option)
            if option is None or option.items is None:
                return f"reads `{{{ref.option}}}`, which is no option naming an item"
            if not self.repeats_over.get(option.items):
                return (
                    f"reads `{{{ref.option}}}`, an item of `{option.items}`, over which not "
                    "exactly one part repeats"
                )
            return (
                f"reads below the point `{{{ref.option}}}` gives"
                if option.point and ref.steps
                else None
            )
        first = ref.steps[0]
        part = self.parts.get(first.name)
        if part is None:
            return f"reads `{ref}`: there is no part `{first.name}`"
        if first.item is not None and part.kind != "repeat":
            return f"reads `{ref}`: `{first.name}` is no list"
        if part.kind == "repeat" and first.item is None and len(ref.steps) > 1:
            return (
                f"reads `{ref}` with no item of `{first.name}`: name `:first`, `:last` or `[<id>]`"
            )
        if part.kind in ("box", "ellipse", "text", "line", "sign") and len(ref.steps) > 1:
            return f"reads `{ref}`: the {part.kind} `{first.name}` exposes nothing"
        if part.kind == "image" and len(ref.steps) > 2:
            return f"reads `{ref}`: a point has no parts"
        return None

    def _dimension(self, ref: fm.Reference, where: str) -> int | None:
        """The dimension of what `ref`, in the formula at the key path `where`, reads. A
        role it cannot read is reported once, in the component; a library's own role the
        brand leaves with no value is reported where `Context.unvalued_at_lock` places it."""
        if isinstance(ref, fm.Engine):
            return fm.LENGTH if ref.name in ("width", "height", *fm.PAGE_NAMES) else fm.NUMBER
        if isinstance(ref, fm.Path):
            return fm.LENGTH
        if isinstance(ref, fm.Value):
            return self._value_dimension(ref.name)
        dimension, problem = self._ctx.role_dimension(ref.path)
        if problem and ref.path not in self._roles_reported:
            self._roles_reported.add(ref.path)
            unvalued = self._ctx.unvalued(ref.path)
            if unvalued is not None:
                self._ctx.unvalued_at_lock(unvalued, f"`{self.use}`, at `{where}`,")
                return dimension
            code = (
                "unknown-role"
                if dimension is None and "no value" in problem
                else "formula-dimension"
            )
            self._issue(code, f"@{ref.path}", f"a formula reading `@{ref.path}` {problem}")
        return dimension

    def _value_dimension(self, name: str) -> int | None:
        if name in self._value_dims:
            return self._value_dims[name]
        self._value_dims[name] = None  # a loop of values is reported when one is computed
        found: set[int | None] = set()

        def read(ref: fm.Reference) -> int | None:
            return self._dimension(ref, f"values.{name}")

        def collect(value: Any) -> None:
            if isinstance(value, Mapping) and SWITCH in value:
                for key, branch in value.items():
                    if key != SWITCH:
                        collect(branch)
                return
            try:
                found.add(fm.dimension(fm.parse(value), read))
            except (fm.FormulaError, TypeError, AttributeError):
                found.add(None)

        collect(self.values.get(name))
        if len(found) > 1 and None not in found:
            self._issue(
                "formula-dimension",
                f"values.{name}",
                f"the value `{name}` switches between dimensions",
            )
        self._value_dims[name] = found.pop() if len(found) == 1 else None
        return self._value_dims[name]


def unread_token_findings(
    component: Component, *, file: str, library: str, kept: Collection[str] = (), said: str = ""
) -> list[Finding]:
    """A finding for each component token `component` declares that its file reads nowhere
    (DEC-035 point 9), in its file `file` of the library version `library`. A brand's value
    for it is only wasted, so none fails. In an experimental component it asks the
    library's releaser for attention, since the component may drop the token at once; in a
    stable or deprecated one it states a fact, since the token stays until the library's
    next major (DEC-035 point 6). A brand's drawing carries no status, so one of its tokens
    is kept only where it is among `kept`, the tokens its brand gives a value or opens,
    which it states as a fact, and asks the brand's releaser for attention otherwise (DEC-034
    point 8, DEC-044 point 4). The releaser is named by `said`, the library as a message names
    it, by its name and its place (DEC-084 point 4), else by its name."""
    name = component.use.partition("/")[0]
    said = said or f"`{name}`"
    drawing = component.draws is not None
    found = []
    for path in component.unread_tokens:
        promised = path in kept if drawing else component.status in PROMISED
        message = (
            f"`{component.use}` declares the component token `{path}`, and its file reads it "
            "nowhere, so a brand's value for it changes nothing"
        )
        if promised and drawing:
            message += (
                ": its brand gives it a value or opens it, so the drawing keeps it until the "
                "brand's next major"
            )
        elif promised:
            message += f": a {component.status} component keeps it until the library's next major"
        found.append(
            Finding(
                TOKEN_UNREAD,
                STATED if promised else ATTENTION,
                message,
                file=file,
                where=f"{TOKENS}.{path.rpartition('.')[2]}",
                fix="" if promised else "read it where a part draws, or take it out of `tokens`",
                library=library,
                who="" if promised else f"the releaser of {said}",
            )
        )
    return found


def held_drawing_finding(use: str, *, file: str, library: str) -> Finding:
    """The finding on a component of a library that is no brand that declares `draws`, in
    its file `file` of the version `library` (DEC-034 point 1): only a brand's component
    draws a layout."""
    return Finding(
        DRAWING_SHAPE,
        FAILS,
        f"{use}: declares `draws`, and only a brand's component draws a layout",
        file=file,
        where=DRAWS,
        fix="take `draws` out, or move the drawing into a brand, in a version of its own",
        library=library,
    )


def held_top_drawing_finding(
    use: str, draws: tuple[str, str], holder: str, *, file: str, library: str
) -> Finding:
    """The finding on the brand's drawing `use` whose `draws` names a top that the brand
    `holder`, as a message names it, holds, in its file `file` of the version `library`
    (DEC-034 points 4 and 10): that brand draws each of the top's layouts by the top's own
    drawing, and no brand declares a drawing of it."""
    top, drawn = draws
    return Finding(
        DRAWING_HELD_TOP,
        FAILS,
        f"{use}: draws `{drawn}` of `{top}`, a top the brand {holder} holds: that brand draws "
        "each of its layouts by the top's own drawing, and no brand declares a drawing of it",
        file=file,
        where=DRAWS,
        fix="take the drawing out, in a version of its own",
        library=library,
    )


def own_drawing_findings(component: Component, *, file: str, library: str) -> list[Finding]:
    """A call for attention for each break, in a top's own drawing of a layout, of the rule
    that names what shows a field after the field (`Component.field_breaks`, DEC-034 point
    5), in its file `file` of the version `library`: what the field shows would take
    another trace id under a brand's drawing. It names the top's releaser, and never fails,
    since the drawing was accepted before the rule."""
    drawings = [("", component)] if component.drawn is not None else []
    drawings += [(f"layouts.{name}.", each) for name, each in sorted(component.drawings.items())]
    return [
        Finding(
            FIELD_PART,
            ATTENTION,
            f"{component.use}: {why}",
            file=file,
            where=f"{at}{where}",
            fix="name the part that shows each field after the field, in a version of its own",
            who="the top's releaser",
            library=library,
        )
        for at, drawing in drawings
        for where, why in drawing.field_breaks()
    ]


# --- one scene's context ------------------------------------------------------------------


@dataclass(frozen=True)
class Facts:
    """What fills the facts of an export in a scene, as the scene shows them: the version's
    number, its date and the piece's state. The fourth fact, the language, is the scene's
    own (DEC-006 point 7, DEC-016 point 5)."""

    version: str
    date: str
    state: str


def stand_ins(state: str) -> Facts:
    """The facts of a scene no export fills: the piece's state as its file holds it, and the
    stand-in for each fact no file holds (DEC-016 point 5)."""
    return Facts(STAND_INS["version"], STAND_INS["date"], state)


class Context:
    """What computing one scene shares: the environment, its language, what fills the facts
    of its export, the size axes a piece can name with the mode of each at the scene's key
    (`Sizes`), the faces, the components read, the findings, and the cells being computed.
    A context that computes no scene takes the stand-ins and no state: what it judges reads
    no text. One given no sizes knows no size axis. Its `choice` says which drawing draws
    each instance of a layout, and `misfits` keeps, by its trace, what each instance a
    brand's drawing drew gives that the drawing does not take (`Instance.misfit`). Its
    `cases` are the piece's settings of the cases its catalogue draws (DEC-092 point 2)."""

    def __init__(
        self,
        env: Env,
        language: str,
        facts: Facts | None = None,
        sizes: Sizes | None = None,
        choice: Choice | None = None,
        cases: catalogue.Settings | None = None,
    ) -> None:
        self.env = env
        self.language = language
        self.facts = facts if facts is not None else stand_ins("")
        self.sizes = sizes if sizes is not None else Sizes()
        self.choice = choice if choice is not None else Choice()
        # The piece's settings of its catalogue's cases, each listed component's normal
        # case alone where it names none (DEC-092 point 2).
        self.cases = cases if cases is not None else catalogue.Settings()
        self.misfits: dict[str, str] = {}
        # How many pages are placed so far, which numbers the next (`next_page`).
        self.placed_pages = 0
        self.faces = Faces(env.font_file)
        self.findings: list[Finding] = []
        self.stack: list[tuple[Instance, tuple[str, ...]]] = []
        self.active: set[tuple[int, tuple[str, ...]]] = set()
        # The cells begun while cells are computed aside, in any instance, each forgotten
        # after (`Instance._aside`); None outside.
        self.aside: list[tuple[Instance, tuple[str, ...]]] | None = None
        self._seen: set[tuple[str, str, str, str, str]] = set()
        self._components: dict[str, Component | None] = {}
        self._unreadable: set[str] = set()
        self._roles: dict[str, Any] = {}
        self._pictured: dict[str, Picture | None | Exception] = {}
        self._families: dict[str, Mapping[str, str] | None] = {}
        self._order: OrderRoles | None = None
        self._order_read = False
        self._concepts: dict[str, str | UnknownConcept | None] = {}
        self._signs: dict[str, Outline | None] = {}
        # Each part a tie's component places on a stretch its tie shares, reported once, by
        # the component, its library's version and the part (DEC-043 point 7).
        self.trunk_parts: set[tuple[str, str, str]] = set()

    def fact(self, word: str) -> str:
        """The text of the fact `word`, one of `FACTS`."""
        return self.language if word == "language" else getattr(self.facts, word)

    def next_page(self) -> int:
        """The number of a page placed now: one more than the pages placed before it. An
        instance is placed before what lies below it, its parts in their order, and a top's
        pages after its parts, in the order the scene lists its pages, so each page's
        number is its place in that list, from 1 (`PAGE`)."""
        self.placed_pages += 1
        return self.placed_pages

    def size_branch(self, switch: Mapping[str, Any]) -> str | None:
        """The branch a switch by a size takes in this scene (DEC-021 point 3): the mode the
        scene's key holds on its axis, where the switch names it, else the axis's default.
        None where it reads no size axis, which was reported when its component was read."""
        axis = str(switch[SWITCH])[len(MARKED) :]
        if axis not in self.sizes.axes:
            return None
        mode = self.sizes.mode(axis)
        return mode if mode in switch else self.sizes.axes[axis].default

    def finding(self, code: str, message: str, *, where: str, use: str = "") -> Finding:
        """A finding that fails, at `where`: in the file of the component `use`, which it
        names with its library's version; with none, in the content."""
        if not use:
            return Finding(code, FAILS, message, where=where)
        library = self.library(use)
        return Finding(code, FAILS, message, where=where, library=library, extra={"component": use})

    def report(self, code: str, message: str, *, where: str, use: str = "") -> None:
        """Records a finding that fails, once: in the component `use`, or in the content."""
        self.add(self.finding(code, message, where=where, use=use))

    def add(self, finding: Finding) -> None:
        key = (finding.code, finding.file, finding.where, finding.message, finding.library)
        if key not in self._seen:
            self._seen.add(key)
            self.findings.append(finding)

    def take_back(self, code: str, where: str, use: str) -> None:
        """Takes back each finding of `code` at `where` in the component `use`, where a
        finding that names the fault's cause takes its place, so one fault has one
        finding."""
        self.findings = [
            finding
            for finding in self.findings
            if (finding.code, finding.where, finding.extra.get("component")) != (code, where, use)
        ]

    def attempt(self, compute: Callable[[], T], default: T) -> T:
        """A value, or `default` where it cannot be computed, its finding recorded."""
        try:
            return compute()
        except Fault as fault:
            if fault.finding is not None:
                self.add(fault.finding)
            return default

    def picture_file(
        self, holder: str, name: object, *, named: str, where: str, use: str
    ) -> Judged:
        """The picture file `name` names, of the piece where `holder` is `piece`, else of the
        version the lock names of the library `holder`, judged through the environment
        (`Env.picture_file`), its findings recorded. One on the file lies at the file. One on
        the name lies at `where` in the component `use`, which names the file, or, with no
        `use`, in the content, as every finding on what the content gave."""
        judged = self.env.picture_file(holder, name, named=named, where=where)
        self._lay(judged.findings, use)
        return judged

    def drawing_file(
        self, holder: str, name: object, *, named: str, where: str, use: str
    ) -> drawing_files.Judged:
        """The drawing `name` names, judged through the environment (`Env.drawing`), its
        findings recorded as `picture_file` records those on a picture file."""
        judged = self.env.drawing(holder, name, named=named, where=where)
        self._lay(judged.findings, use)
        return judged

    def _lay(self, found: Iterable[Finding], use: str) -> None:
        """Records what judging a file found: one that names no file of its own lies in the
        component `use`, where one names the file."""
        for finding in found:
            if not finding.file and use:
                finding = replace(finding, extra={**finding.extra, "component": use})
            self.add(finding)

    def library(self, use: str) -> str:
        """`<library>@<version>` of the library a component lies in; empty for the piece's
        own, which lies in the piece. A finding in a component names it beside this, as
        `component`, so the check finds the component's file in either."""
        library = use.split("/")[0]
        if library == names.PIECE:
            return ""
        try:
            return f"{library}@{self.env.library_version(library)}"
        except KeyError:
            return library

    def said(self, library: str, *, version: bool = True) -> str:
        """The library `library`, or the version of it the lock names, as a message names
        it: by its name and its place, where it lies at one (`places.said`, DEC-084 point 4)."""
        try:
            place = self.env.library_place(library)
            label = f"{library}@{self.env.library_version(library)}" if version else library
        except KeyError:
            return places.said(library, None)
        return places.said(label, place)

    def component(self, use: str) -> Component | None:
        """A component, read and checked once, its issues recorded; `None` where there is none,
        or where its file cannot be read, which is a finding in that file (`unreadable`)."""
        if use not in self._components:
            try:
                data = self.env.component(use)
            except UnreadableComponent as unreadable:
                self._unreadable.add(use)
                self.report("component-unreadable", str(unreadable), where="", use=use)
                data = None
            except KeyError:
                data = None
            # Not found while it is read, so a drawing whose top names it reads no loop.
            self._components[use] = None
            component = None
            if isinstance(data, Mapping):
                component = (
                    self._drawing(use, data) if DRAWS in data else Component(use, data, self)
                )
            self._components[use] = component
            for code, where, message in component.issues if component else ():
                self.report(code, message, where=where, use=use)
            for code, where, message in component.attention if component else ():
                self.add(
                    Finding(
                        code,
                        ATTENTION,
                        message,
                        where=where,
                        fix=f"mark the field `{PATHS}: true` where its entries are paths, or "
                        "give its `items` the type `object`, where they are items",
                        library=self.library(use),
                        who="the component's releaser",
                        extra={"component": use},
                    )
                )
        return self._components[use]

    def _drawing(self, use: str, data: Mapping[str, Any]) -> Component:
        """A component that declares `draws`, read as a drawing of the layout of the top it
        names (DEC-034 point 1): what it holds of its own read with what it takes of the top
        (`Component.drawn_data`). Its findings lie in its own file: a piece's own component
        that declares `draws`, a status, a key of what the content gives, a physical size,
        which its top alone declares (DEC-034 point 3), a top or a layout there is none of, a
        size it may not write, and a field it shows by no part named after it.
        What the top declares is the top's to answer for, so no finding on it is repeated
        here. One that draws no layout a top declares draws nothing."""
        issues: list[tuple[str, str, str]] = []
        if use.partition("/")[0] == names.PIECE:
            issues.append(
                (DRAWING_SHAPE, DRAWS, "declares `draws`: a piece's own component draws no layout, "
                 "only a brand's does")
            )  # fmt: skip
        if STATUS in data:
            issues.append(
                (DRAWING_SHAPE, STATUS, "is a drawing, and carries a status: nothing names a "
                 "drawing, so its library promises nothing of it")
            )  # fmt: skip
        held = [key for key in GIVEN_BY_TOP if key in data]
        if held:
            listed = ", ".join(f"`{key}`" for key in held)
            issues.append(
                (DRAWING_SHAPE, held[0], f"is a drawing, and holds {listed}: a drawing declares "
                 "nothing the content gives, and takes its top's")
            )  # fmt: skip
        if PHYSICAL_SIZE in data:
            issues.append(
                (PHYSICAL_SIZE, PHYSICAL_SIZE, "declares a physical size, and is a drawing: its "
                 "top alone declares the size its pages print at")
            )  # fmt: skip
        if SMALLEST_TEXT in data:
            issues.append(
                ("component-shape", SMALLEST_TEXT, "declares a smallest text size, and is a "
                 "drawing: the piece's top alone declares it, and no brand gives it")
            )  # fmt: skip
        if CARRIES_POSITION in data:
            issues.append(
                ("component-shape", CARRIES_POSITION, "declares whether its current copy "
                 "carries the position, and is a drawing: the piece's top alone declares it")
            )  # fmt: skip
        draws = data.get(DRAWS)
        top_use = draws.get("top") if isinstance(draws, Mapping) else None
        layout = draws.get("layout") if isinstance(draws, Mapping) else None
        key = (str(top_use), str(layout))
        top = self.component(top_use) if isinstance(top_use, str) and top_use != use else None
        own = {name: data[name] for name in DRAWING_KEYS if name in data}
        drawn = None
        if top is not None and top.draws is None and isinstance(layout, str):
            drawn = top.drawn_data(layout, own)
        if top is None or drawn is None:
            issues.append(
                (DRAWING_SHAPE, DRAWS, f"draws `{layout}` of `{top_use}`, which is no layout of "
                 "a top: it draws nothing")
            )  # fmt: skip
            component = Component(use, {}, self, draws=key)
        else:
            combined, sizes = drawn
            component = Component(
                use, combined, self, layout=layout if top.forms else None, draws=key
            )
            component.top_exposes = top.exposes
            component.issues = [
                *(i for i in component.issues if i[1].partition(".")[0] in DRAWING_KEYS),
                *sizes,
                *((FIELD_PART, where, why) for where, why in component.field_breaks()),
            ]
        component.issues = [
            (code, where, message if message.startswith(f"{use}: ") else f"{use}: {message}")
            for code, where, message in [*issues, *component.issues]
        ]
        return component

    def drawn_by(self, component: Component, trace: str) -> Component:
        """What draws the instance at `trace` that `component` would draw as its top's own
        drawing of a layout: the brand's drawing of that layout the choice holds, unless the
        choice leaves the instance to the top's own; else `component` (DEC-009 points 2 and
        6). A drawing whose top or layout is another draws nothing."""
        key = component.drawn
        use = self.choice.drawings.get(key) if key is not None else None
        if use is None or trace in self.choice.refused:
            return component
        drawing = self.component(use)
        return drawing if drawing is not None and drawing.draws == key else component

    def unreadable(self, use: Any) -> bool:
        """Whether `use` names a component whose file is present and cannot be read. What
        names it is not at fault, so it takes no finding."""
        return use in self._unreadable

    def asked(self) -> set[str]:
        """The library of each component read or looked for, found or not, the piece's own
        left out. No other library's version can change how the piece is placed."""
        return {use.split("/")[0] for use in self._components} - {names.PIECE}

    def role(self, path: str) -> Any:
        """A role's resolved value. Raises `UnvaluedRole` for a library's own role the brand
        leaves with none, and `KeyError` for a path that holds no role."""
        if path not in self._roles:
            try:
                self._roles[path] = self.env.role(path)
            except KeyError as missing:
                self._roles[path] = missing
        found = self._roles[path]
        if isinstance(found, UnvaluedRole):
            raise UnvaluedRole(
                found.role, found.library, reached=found.reached, of_brand=found.of_brand
            )
        if isinstance(found, KeyError):
            raise KeyError(path)
        return found

    def picture_role(self, path: str) -> Picture | None:
        """The picture the brand gives the picture role at `path` at the scene's key over the
        size axes, read once (`Env.picture_role`); None where it gives none. Raises
        `KeyError` for a path that holds no role, and `ValueError` for a role of another
        type."""
        if path not in self._pictured:
            try:
                self._pictured[path] = self.env.picture_role(path)
            except (KeyError, ValueError) as error:
                self._pictured[path] = error
        found = self._pictured[path]
        if isinstance(found, KeyError):
            raise KeyError(path)
        if isinstance(found, Exception):
            raise ValueError(str(found))
        return found

    def unvalued(self, path: str) -> UnvaluedRole | None:
        """Why the role at `path` has no value, where it is a library's own role the brand
        leaves with none; None for a role with a value, or a path that holds no role."""
        try:
            self.role(path)
        except UnvaluedRole as unvalued:
            return unvalued
        except KeyError:
            return None
        return None

    def unvalued_at_lock(self, unvalued: UnvaluedRole, part: str) -> None:
        """Records that `part` reads a library's own role the brand leaves with no value
        (DEC-008 points 8 and 9). Where the brand, or a brand it builds on, reaches the
        library's roles, what leaves the role with no value is that brand's finding, or the
        library's, so the part takes none. Where none does, neither the brand nor the library
        alone is at fault: the finding lies at the lock that combines them, which the piece
        names, so it says so as `piece`. It names no version, so it fails. A token of a
        brand's own component reaches no value under a brand outside that brand's chain, and
        naming the holding brand reaches none of its roles (DEC-044 points 3 and 4)."""
        if unvalued.reached:
            return
        library, role = unvalued.library, unvalued.role
        locked, named = self.said(library), self.said(library, version=False)
        if unvalued.of_brand:
            message = (
                f"under this lock, {part} reads `@{role}`, a component token of the brand "
                f"{locked} that has no value: its chain of defaults reaches none, and the "
                f"piece's brand is neither {named} nor built on it"
            )
            fix = (
                f"draw the piece under {named} or a brand built on it, or lock a version "
                f"of {named} whose `@{role}` has a default that reaches a shared role"
            )
        else:
            message = (
                f"under this lock, {part} reads `@{role}`, a role of {locked} that has no "
                f"value: its chain of defaults reaches none, and the brand does not name "
                f"{named} to give it one"
            )
            fix = (
                f"lock a brand that names {named} and gives `@{role}` a value, or a version "
                f"of {named} whose `@{role}` has a default that reaches a shared role"
            )
        self.add(
            Finding("unknown-role", FAILS, message, where="lock", fix=fix, extra={"piece": True})
        )

    def family(self, name: str) -> Mapping[str, str] | None:
        """The members of a colour family the foundations declare, each mapped to a colour
        role (DEC-004 point 10), or of a step of an order, which paints as a family: its
        fill and line are the step, and its text the order's text (DEC-032 point 4). `None`
        where the foundations declare no such family, or no order a step is spread over."""
        if name not in self._families:
            step = colour_steps.read(name)
            order = self.order() if step is not None else None
            if step is None:
                try:
                    self._families[name] = self.env.family(name)
                except KeyError:
                    self._families[name] = None
            elif order is not None and (step.first, step.last) == (order.first, order.last):
                self._families[name] = colour_steps.members(name, order.text)
            else:
                self._families[name] = None
        return self._families[name]

    def order(self) -> OrderRoles | None:
        """An order's roles, read once (`Env.order`); None where the foundations declare
        none, so a place takes no step (DEC-032 point 3)."""
        if not self._order_read:
            self._order, self._order_read = self.env.order(), True
        return self._order

    def concept(self, name: str) -> str | None:
        """The colour family a concept maps to, `<notation>/<concept>` (DEC-004 point 10);
        `None` where its notation, or the concept in it, cannot be read, which is a finding
        in the notation. Raises `UnknownConcept` where the piece's notations do not hold
        it."""
        if name not in self._concepts:
            try:
                self._concepts[name] = self.env.concept(name)
            except UnknownConcept as unknown:
                self._concepts[name] = unknown
        found = self._concepts[name]
        if isinstance(found, UnknownConcept):
            raise UnknownConcept(found.concept, found.why)
        return found

    def sign(self, name: str) -> Outline | None:
        """The sign of a concept `concept` has read, `<notation>/<concept>` (DEC-036 point
        1); `None` where it has none."""
        if name not in self._signs:
            self._signs[name] = self.env.sign(name)
        return self._signs[name]

    def role_dimension(self, path: str) -> tuple[int | None, str | None]:
        """A role's dimension in a formula, or why it has none."""
        try:
            value = self.role(path)
        except KeyError:
            return None, "names a role the brand gives no value"
        if isinstance(value, Mapping) and "value" in value and "unit" in value:
            if value["unit"] != "px":
                return None, f"reads a length in {value['unit']}; format 1 measures in px"
            return fm.LENGTH, None
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return fm.NUMBER, None
        return None, "reads a role that is not a length or a number"

    def role_number(self, path: str) -> float:
        dimension, problem = self.role_dimension(path)
        if problem:
            raise Fault()  # recorded when the formula's component was read
        value = self.role(path)
        return float(value["value"] if dimension == fm.LENGTH else value)


# --- instances ----------------------------------------------------------------------------


@dataclass(frozen=True)
class Shortfall:
    """A size an instance gets that is less than it asks for: the size, what it gets, and
    what it asks for, None where it asks for more than zero, for the reason `why` gives
    (DEC-038 point 5, DEC-073 point 1). `by` says what gave the size, or the formula by
    which it asks for less than zero, and `use` names the component whose file the
    finding lies in, empty where it lies at the content (DEC-073 point 4)."""

    size: str
    gets: float
    asks: float | None
    why: str = ""
    by: str = ""
    use: str = ""


@dataclass(frozen=True)
class TextRun:
    """A run of a text as its text part draws it (DEC-012): its text, the word of its
    style, which a field that takes no runs has none of, the typography role that word
    chooses, the concept it names, its colour family, and where each comes from: its
    text, its word and its family. `place` is its key path in the content file, where it
    has one, else its text's trace. `outline` is the sign of the concept it names, where
    the piece's notations hold the concept and give it one (DEC-036 point 3).
    `own_family` says it takes its family from that concept, where no state replaces it
    (DEC-012 point 3)."""

    text: str
    word: str | None
    style: Style
    concept: Any
    family: str | None
    family_source: str
    source: str
    word_source: str
    place: str
    outline: Outline | None = None
    own_family: bool = False


@dataclass
class Node:
    """A part as one instance draws it: a text holds its text and its runs."""

    part: Part
    present: bool = True
    child: Instance | None = None
    items: list[Instance] = field(default_factory=list)
    text: str = ""
    runs: list[TextRun] = field(default_factory=list)
    # A text: the place in `text` of each line feed the engine added, which no file writes,
    # one after each path of a list of paths but the last (DEC-056 point 1, DEC-075 point 1).
    added: tuple[int, ...] = ()
    # An image of a produced output: the output, as its record keeps it, and its name.
    picture: PictureInfo | None = None
    output: str = ""
    # An image of a picture file: its bare name, where it lies, `piece` or a library's
    # name, and the file as the reader read it (DEC-025 points 2 and 3). An image of a
    # picture role: the role, and the file the brand gives it at the scene's key, as read
    # (point 4).
    file: str = ""
    holder: str = ""
    role: str = ""
    read: Picture | None = None
    # An image of a drawing: the drawing, beside its file and its holder. `output` names the
    # output its picture is kept as, and `picture` holds that picture where the piece has it
    # (DEC-097 points 1 and 4).
    drawing: Drawing | None = None
    # Whether an image shows a 3D scene, whose file `file` names and whose picture `output` and
    # `picture` hold, as a drawing's (DEC-099 point 1).
    made_scene: bool = False
    # An image of a picture role the brand gives no file at the scene's key, which is not
    # drawn: the role, so a move onto that brand can name it (DEC-025 point 8).
    unvalued: str = ""
    # A sign: the outline of its instance's concept's sign (DEC-036 point 2).
    outline: Outline | None = None

    def gives(self, size: str) -> tuple[str, Any] | None:
        """The key path and the formula by which the part gives its place or its `size`; None
        where it gives none (`slot_width.given`)."""
        return slot_width.given(self.part.name, self.part.kind, self.part.spec, size, self.child)

    @property
    def line_height(self) -> float:
        """A text's line height: the greatest among the roles its runs take (DEC-012 point
        4)."""
        return max((run.style.line_height for run in self.runs), default=0.0)


def _join(path: str, key: str) -> str:
    return f"{path}.{key}" if path else key


def _filled(value: Any, *, runs: bool = False, paths: bool = False) -> bool:
    """Whether a field holds something: not missing, empty text, an empty list or an empty
    mapping. A list of runs, where `runs`, is filled where one of its runs holds text
    (DEC-012 point 1); a list of paths, where `paths`, where it holds a path (DEC-056 point
    1)."""
    if runs and isinstance(value, list):
        return any(_run_text(run) for run in value)
    if paths and isinstance(value, list):
        return any(isinstance(path, str) and path for path in value)
    return value not in (None, "", [], {})


def _shown_paths(value: list[Any]) -> tuple[str, tuple[int, ...]]:
    """The text a list of paths is shown as: its paths in the content's order, a path to a
    paragraph, each parted from the next by a line feed (DEC-056 point 1); and the place in
    that text of each line feed the engine so adds, which no file writes (DEC-075 point 1).
    An entry that is no text is left out, as the check of the content reports."""
    paths = [path for path in value if isinstance(path, str)]
    added, at = [], 0
    for path in paths[:-1]:
        at += len(path)
        added.append(at)
        at += 1
    return "\n".join(paths), tuple(added)


def _run_text(run: Any) -> str:
    """The text a run holds: the run itself, or its `text`; empty where it holds none."""
    text = run.get("text") if isinstance(run, Mapping) else run
    return text if isinstance(text, str) else ""


def _run_style(run: Any, words: Sequence[str]) -> str:
    """The word of its field's `words` a run is set in, as it is drawn: its `style` where
    the field declares it, else the first word (DEC-012 point 2)."""
    style = run.get("style") if isinstance(run, Mapping) else None
    return style if isinstance(style, str) and style in words else words[0]


@dataclass(frozen=True)
class TieEnd:
    """An end of a tie as its pattern finds it (DEC-011 points 2 to 4): the instance drawn
    for the item its key path names, the exposed image part and the point where it names
    one, and its source, the end field of the tie."""

    item: Instance
    point: tuple[str, str] | None
    source: str


@dataclass(frozen=True)
class Anchor:
    """Where a connector meets one end, in its pattern's frame: the point, and the side of
    the end's frame it lies on, none for a point the end names."""

    x: float
    y: float
    side: str | None


def first_variant(picture: PictureInfo) -> str:
    """The variant whose pixels and points a scene reads: the first key in key order, the
    default first. Every variant one scene holds shares them (DEC-005 point 5)."""
    return min(picture.variants, key=key_order)


class Instance:
    """A component placed once: its fields and options, its colour family, its parts as
    built from the content, and its values, each computed on first use."""

    def __init__(
        self,
        ctx: Context,
        component: Component,
        given: Mapping[str, Any],
        *,
        trace: str,
        content_path: str | None,
        paths: Mapping[str, str] | None = None,
        sources: Mapping[str, str] | None = None,
        parent: Instance | None = None,
        part: str = "",
        is_item: bool = False,
        place_colour: tuple[str, str] | None = None,
        chain: tuple[str, ...] = (),
        through_pages: bool = False,
        by_content: bool = True,
        tie: ListFields | None = None,
        one_item: bool = False,
    ) -> None:
        self.ctx = ctx
        # A brand's drawing draws it in place of its top's own, where the choice says so.
        component = ctx.drawn_by(component, trace)
        self.component = component
        self.given = given
        self.trace = trace
        # Where it is a tie, what its list declares, the value each of its end fields
        # gives, by `start` and `end`, and its two ends once found.
        self.tie = tie
        self.end_values: dict[str, Any] = {}
        self.ends: dict[str, TieEnd] = {}
        # The ties it draws that `find_ends` left out, each with the ends it found.
        self.left_out: list[Instance] = []
        # Where it is an item, each key it carries that both its component and its list
        # declare, which neither reads (DEC-010 point 2).
        self.clashed: tuple[str, ...] = ()
        # The key path of the mapping in the content file that holds what it was given; None
        # where no mapping does, as where a `use` part placed it: `paths` then holds the key
        # path of each field the part passes on.
        self.content_path = content_path
        self._paths = dict(paths or {})
        self.parent = parent
        self.part_name = part
        self.is_item = is_item  # an item its parent's list draws
        # Drawn as a list's one item, as a catalogue's case is, so its place reads 1
        # (DEC-092 point 1).
        self.one_item = one_item
        self.position = 0  # its place among the items its list draws, from 0
        # The word each arrangement field of its list takes on it, where it is an item.
        self.arranged: dict[str, str] = {}
        self.chain = chain or (component.use,)
        self.cells: dict[tuple[str, ...], Any] = {}
        # Whether the groups of the ties it draws are being judged, and, where it is a tie
        # of one, the round's routes its parts are computed from (DEC-043 point 5).
        self._judging = False
        self._round: _Round | None = None
        self.nodes: dict[str, Node] = {}
        self.options: dict[str, Any] = {}
        self.option_sources: dict[str, str] = {}
        self.overrides: dict[str, tuple[str, str]] = {}
        self.library = ctx.library(component.use)
        # The instance whose part placed it with what it was given, where no content did.
        self._placer = None if by_content else parent
        self._sources = dict(sources or {})
        # What a slot of pages places is a page, and so is each page a top whose layouts
        # are its pages' forms holds. A top component with no slot of pages is a page
        # alone, and part of the page that holds it (DEC-005 point 5); a top whose layouts
        # are its pages' forms is none.
        inside = any(above.is_page for above in self._ancestors())
        alone = component.top and not component.pages and not component.forms
        self.is_page = through_pages or (alone and not inside)
        if self.is_page and inside:
            self._note("page-in-page", f"{trace}: {component.use} is a page inside a page")
        # Its place among the scene's pages, from 1, where it is a page.
        self.page_number = ctx.next_page() if self.is_page else None
        # What `:as` reads for it, from where it lies in its piece: `part` inside a page,
        # else `page`, the default (DEC-034 point 7).
        self.placed_as = PLACED_AS[1] if inside else PLACED_AS[0]
        if component.layout is not None and parent is not None:
            # A page in a layout gives no option: its drawing takes the top's (DEC-009
            # point 5).
            self.options, self.option_sources = dict(parent.options), dict(parent.option_sources)
        else:
            self._read_options()
        # The concept whose colour family it takes, by its name, and where it comes from: its
        # own, or the one of the instance it sits in where it takes its family from that.
        # `named_by` is the instance that names that concept, and `coloured_by` the one
        # whose concept gives it its family where no state replaces it (DEC-036 point 8).
        self.concept: str | None = None
        self.concept_source = ""
        self.named_by: Instance | None = None
        self.coloured_by: Instance | None = None
        self.family, self.family_source = self._colour(place_colour)
        self._read_overrides()
        for name, each in component.parts.items():
            self.nodes[name] = self._build(each)
        self.pages: list[Instance] = self._build_pages() if component.forms else []

    # -- findings

    def _note(self, code: str, message: str, where: str = "", given: str = "") -> None:
        """Records a finding on what this instance was given, at the trace of the element
        it concerns: `where`, else the instance's own. It lies where `given`, the key of
        what it concerns, came from: in the content, where the content placed this
        instance, or gave that value for a part to pass on; else in the component whose
        part placed it, and gave the value or left it out."""
        passed_on = self._sources.get(given, "").startswith(CONTENT)
        placer = None if passed_on else self._placer
        use = placer.component.use if placer is not None else ""
        self.ctx.report(code, message, where=where or self.trace, use=use)

    def _fail(self, code: str, message: str, where: str = "") -> Fault:
        """A fault, with its finding, in this instance's component."""
        where = where or self.trace
        return Fault(self.ctx.finding(code, message, where=where, use=self.component.use))

    # -- what it was given

    def _ancestors(self) -> list[Instance]:
        found, above = [], self.parent
        while above is not None:
            found.append(above)
            above = above.parent
        return found

    def field_path(self, name: str) -> str | None:
        """The key path of the field `name` in the content file, by the keys the file
        writes: the path of a field handed on under that name, by a `use` part that placed
        this instance or by the top that holds this page, else below the mapping that holds
        what this instance was given. None where no key of the content file gives the
        field."""
        if name in self._paths:
            return self._paths[name]
        if self.content_path is not None:
            return _join(self.content_path, name)
        return None

    def source_of_text(self, part: Part) -> str:
        """Where what a text part shows comes from: the fact it names, else its field."""
        if "fact" in part.props:
            return f"{FACT}{part.props['fact']}"
        return self.source_of_field(part.props["content"])

    def source_of_field(self, name: str) -> str:
        """Where the field or option `name` comes from: the source the part that placed
        this instance gave it, else the field's key path in the content file. A field no key
        of the content file gives, such as one a `use` part does not pass on, is the
        component whose part placed the instance's to give, and it gives none."""
        if name in self._sources:
            return self._sources[name]
        path = self.field_path(name)
        if path is not None:
            return f"{CONTENT}{path}"
        placer = self.parent if self.parent is not None else self
        return f"default:{placer.component.use}"

    def _read_options(self) -> None:
        use = self.component.use
        for name, option in self.component.options.items():
            raw = self.given.get(name)
            if not option.words:
                self.options[name] = self._item_option(name, option, raw)
                self.option_sources[name] = self.source_of_field(name)
            elif raw in option.words:
                self.options[name], self.option_sources[name] = raw, self.source_of_field(name)
            else:
                if raw is not None:
                    words = ", ".join(option.words)
                    self._note(
                        "option-word",
                        f"{self.trace}: `{name}` of {use} takes {words}, not `{raw}`",
                        given=name,
                    )
                self.options[name], self.option_sources[name] = option.words[0], f"default:{use}"

    def _item_option(self, name: str, option: Option, raw: Any) -> Mapping[str, str] | None:
        use = self.component.use
        if raw is None:
            self._note(
                "option-missing", f"{self.trace}: {use} needs the option `{name}`", given=name
            )
            return None
        if not isinstance(raw, Mapping) or set(raw) != (
            {"item", "point"} if option.point else {"item"}
        ):
            shape = "{item: <id>, point: <name>}" if option.point else "{item: <id>}"
            self._note(
                "option-word",
                f"{self.trace}: the option `{name}` of {use} takes {shape}",
                given=name,
            )
            return None
        listed = self.given.get(option.items or "")
        ids = (
            [each.get("id") for each in listed if isinstance(each, Mapping)]
            if isinstance(listed, list)
            else []
        )
        if raw["item"] not in ids:
            self._note(
                "unknown-item",
                f"{self.trace}: `{name}` names `{raw['item']}`, no item of `{option.items}`",
                given=name,
            )
            return None
        return raw

    def _colour(self, place: tuple[str, str] | None) -> tuple[str | None, str]:
        """The instance's colour family (DEC-001 point 6): its concept's, else its place's
        default in a list, else its component's, else its container's; then its state's.
        Sets the concept it takes its family from, which its state leaves (DEC-036 point
        2), and the instances that name that concept and colour it."""
        concept = self._concept()
        if concept is not None:
            family, source = concept, self.source_of_field("concept")
            self.concept, self.concept_source = self.given["concept"], source
            self.named_by = self.coloured_by = self
        elif place is not None:
            family, source = place
        elif self.component.colour:
            family, source = self.component.colour, f"default:{self.component.use}"
        elif self.parent is not None:
            family, source = self.parent.family, self.parent.family_source
            self.concept, self.concept_source = self.parent.concept, self.parent.concept_source
            self.named_by, self.coloured_by = self.parent.named_by, self.parent.coloured_by
        else:
            family, source = None, ""
        state = self.given.get("state")
        if state is not None:
            if state not in self.component.states:
                self._note(
                    "unknown-state",
                    f"{self.trace}: {self.component.use} declares no state `{state}`",
                    given="state",
                )
            elif self.component.states[state]:
                family, source = self.component.states[state], self.source_of_field("state")
                self.coloured_by = None
        return family, source

    def _concept(self) -> str | None:
        """The colour family of the concept the instance names, `<notation>/<concept>`
        (DEC-004 point 10); None where it names none, or none gives it a family. A concept
        of another shape, or one the piece's notations do not hold, is reported; one its
        notation cannot read is a finding in that notation alone."""
        raw = self.given.get("concept")
        if raw is None:
            return None
        # A concept is read with its notation's name, as a use is with its library's.
        if not _is_use(raw):
            self._note(
                "unknown-concept",
                f"{self.trace}: `concept` takes `<notation>/<concept>`, not `{raw}`",
                given="concept",
            )
            return None
        try:
            return self.ctx.concept(raw)
        except UnknownConcept as unknown:
            self._note("unknown-concept", f"{self.trace}: {unknown}", given="concept")
            return None

    def _read_overrides(self) -> None:
        raw = self.given.get("override")
        if raw is None:
            return
        if not isinstance(raw, Mapping):
            self._note(
                "override", f"{self.trace}: `override` takes {{<part>: <role>}}", given="override"
            )
            return
        for name, role in raw.items():
            part = self.component.parts.get(name)
            if part is None or part.kind not in OVERRIDDEN:
                self._note(
                    "override",
                    f"{self.trace}: `override` names `{name}`, no painted part of it",
                    given="override",
                )
            elif not names.is_token_path(role):
                self._note(
                    "override",
                    f"{self.trace}: `override` points `{name}` at `{role}`, not a role",
                    given="override",
                )
            elif role.split(".")[0] == names.COMPONENT:
                self._note(
                    "override",
                    f"{self.trace}: `override` points `{name}` at `{role}`, a component token, "
                    "which only its component reads: point it at a role",
                    given="override",
                )
            else:
                self.overrides[name] = (role, f"{self.source_of_field('override')}.{name}")

    def pick(self, where: str, value: Any, run: str | None = None) -> tuple[str, Any, str | None]:
        """A value through its switches: the key path of the branch taken, the value, and
        the option, the field of runs, or the marked name, that chose it. A switch on a
        field's run styles takes `run`, the word of the run drawn, else the field's first
        word. A switch by a marked name takes its branch for this instance
        (`_marked_branch`)."""
        chosen = None
        while isinstance(value, Mapping) and SWITCH in value:
            chosen = value[SWITCH]
            words = self.component.runs.get(chosen) if isinstance(chosen, str) else None
            if _by_marked(value):
                word = self._marked_branch(value)
            elif words is not None:
                word = run if run in words else words[0]
            else:
                word = self.options.get(chosen)
            where, value = f"{where}.{word}", value.get(word)
        return where, value, chosen

    def _marked_branch(self, switch: Mapping[str, Any]) -> str | None:
        """The branch a switch by a marked name takes for this instance: by `:as`, where its
        component is a drawing of a layout, the branch of where the instance lies (DEC-034
        point 7); by a size, the scene's (`Context.size_branch`). None where the marked name
        reads nothing, which was reported when its component was read."""
        if switch[SWITCH] != AS:
            return self.ctx.size_branch(switch)
        return _as_branch(switch, self.placed_as) if self.component.draws_layout else None

    def _when(self, part: Part) -> bool:
        """Whether the part is drawn: no `when`, or a `when` that holds. A `when` by a
        marked name holds by its branch for this instance (`_marked_branch`): `true`,
        `false`, or the `when` it gives."""
        when = part.spec.get("when")
        if when is None:
            return True
        if _by_marked(when):
            when = when.get(self._marked_branch(when))
            if isinstance(when, bool):
                return when
        if isinstance(when, str):
            return _filled(
                self.given.get(when),
                runs=when in self.component.runs,
                paths=when in self.component.paths,
            )
        if isinstance(when, Mapping) and len(when) == 1:
            ((name, words),) = when.items()
            return self.options.get(name) in (words if isinstance(words, list) else [words])
        return False

    # -- its parts, built from the content

    def _build(self, part: Part) -> Node:
        # A connector is drawn only where the instance is a tie, which is given ends.
        connects = part.kind == "line" and "connect" in part.spec
        node = Node(part, present=self._when(part) and not (connects and self.tie is None))
        if node.present:
            trace = f"{self.trace}/{part.name}"
            build = {
                "text": self._build_text,
                "image": self._build_image,
                "sign": self._build_sign,
                "use": self._build_use,
                "slot": self._build_slot,
                "repeat": self._build_items,
            }.get(part.kind)
            if build is not None:
                build(node, trace)
        return node

    def _build_text(self, node: Node, trace: str) -> None:
        """The text a text part shows: a fact of its export (`_build_fact`), or its field's
        text, one run, or, in a field of runs, its runs (DEC-012 point 1). Each run takes the
        typography role its word chooses. A field given as text is one run of the field's
        first word. A list of paths is one run too, a path to a paragraph, and the node keeps
        where the engine added each line feed (`_shown_paths`, DEC-056 point 1). A part that
        names neither is recorded when the component was read."""
        props = node.part.props
        if "fact" in props:
            self._build_fact(node, trace)
            return
        if "content" not in props:
            node.present = False
            return
        content = props["content"]
        words = self.component.runs.get(content)
        value = self.given.get(content)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            value = str(value)
        if isinstance(value, list) and content in self.component.path_lists:
            value, node.added = _shown_paths(value)
        given = self._given_runs(content, words, value) if isinstance(value, list) else []
        if not isinstance(value, list) or words is None:
            if value is not None and not isinstance(value, str):
                self._note(
                    "content-shape",
                    f"{trace}: the field `{content}` holds no text",
                    where=trace,
                    given=content,
                )
                value = None
            given = [(value or "", words[0] if words else None, False, None, None)]
        styles: dict[str, Style] = {}
        for text, word, named, concept, place in given:
            style = self._style_of(node, word, styles, trace)
            if style is None:
                return
            node.runs.append(
                self._text_run(content, text, word, named, concept, place, style, trace)
            )
        node.text = "".join(run.text for run in node.runs)

    def _build_fact(self, node: Node, trace: str) -> None:
        """The text of a fact, as what fills it gives it: one run, in the role `style`
        names, which takes no run styles (DEC-006 point 7). A fact of the export takes its
        text from the context, and `page` the number of the page this instance lies on. A
        text that lies on no page, as a part of a top whose slot holds its pages, shows no
        page's number, and is not drawn. A word no fact takes is recorded when the
        component was read."""
        word = node.part.props["fact"]
        page = self.page() if word == PAGE else None
        if word not in FACT_WORDS or (word == PAGE and page is None):
            node.present = False
            return
        style = self._style_of(node, None, {}, trace)
        if style is None:
            return
        node.text = str(page.page_number) if page is not None else self.ctx.fact(word)
        node.runs.append(
            TextRun(
                node.text,
                None,
                style,
                None,
                self.family,
                self.family_source,
                self.source_of_text(node.part),
                f"default:{self.component.use}",
                trace,
            )
        )

    def _style_of(
        self, node: Node, word: str | None, styles: dict[str, Style], trace: str
    ) -> Style | None:
        """The style of a run of `word` in a text part, each role read once into `styles`.
        None where the role cannot be read, and the part is then not drawn."""
        name, props = node.part.name, node.part.props
        _, role, _ = self.pick(f"parts.{name}.text.style", props.get("style"), word)
        if not isinstance(role, str):
            node.present = False  # recorded when the component was read
            return None
        if role not in styles:
            try:
                styles[role] = Style.of_role(role, self.ctx.role(role), self.ctx.faces)
            except UnvaluedRole as unvalued:
                use = self.component.use
                self.ctx.unvalued_at_lock(unvalued, f"the text `{trace}` of `{use}`")
                node.present = False
                return None
            except KeyError:
                message = f"{trace}: the brand gives the role @{role} no value"
                self._lose(node, "unknown-role", message, trace)
                return None
            except ValueError as error:
                self._lose(node, "role-type", f"{trace}: {error}", trace)
                return None
        return styles[role]

    def _given_runs(
        self, content: str, words: tuple[str, ...] | None, value: list[Any]
    ) -> list[tuple[str, str | None, bool, Any, int | None]]:
        """The runs a field of runs holds, each its text, its word, whether it names it, its
        concept and its place among the field's runs, from 1. A run that is neither text
        nor a mapping with text is left out, and a word its field does not declare is the
        first, as the check of the content reports. A list that gives no run is one empty
        run."""
        if words is None:
            return []
        found: list[tuple[str, str | None, bool, Any, int | None]] = []
        for place, run in enumerate(value, start=1):
            if isinstance(run, str):
                found.append((run, words[0], False, None, place))
            elif isinstance(run, Mapping) and isinstance(run.get("text"), str):
                named = run.get("style") in words
                word = run["style"] if named else words[0]
                found.append((run["text"], word, named, run.get("concept"), place))
        return found or [("", words[0], False, None, None)]

    def _text_run(
        self,
        content: str,
        text: str,
        word: str | None,
        named: bool,
        concept: Any,
        place: int | None,
        style: Style,
        trace: str,
    ) -> TextRun:
        """A run as its text part draws it. Its source names its field and, in a list, its
        place among the field's runs, as a source names an item with no id (DEC-012,
        Implications). A run that names a concept takes its concept's family before the
        instance's own, and a state that gives the instance a family replaces it (point 3).
        It keeps its concept's sign under any state (DEC-036 point 3)."""
        source = self.source_of_field(content)
        path = self.field_path(content)
        at = trace
        if place is not None:
            source = f"{source}#{place}" if source.startswith(CONTENT) else source
            at = f"{path}#{place}" if path is not None else trace
        word_source = f"{source}.style" if named else f"default:{self.component.use}"
        family, family_source = self.family, self.family_source
        outline, own = None, False
        if concept is not None:
            found = self._run_concept(content, concept, at, trace)
            state = self.given.get("state")
            stated = isinstance(state, str) and bool(self.component.states.get(state))
            if found is not None and not stated:
                family, family_source, own = found, f"{source}.concept", True
            if found is not None:
                outline = self.ctx.sign(concept)  # a state changes the paint, never the sign
        return TextRun(
            text, word, style, concept, family, family_source, source, word_source, at, outline, own
        )

    def _run_concept(self, content: str, raw: Any, at: str, trace: str) -> str | None:
        """The colour family of the concept a run names, read with its notation's name as an
        item's is (DEC-012 point 3); None where it names none the piece's notations hold,
        which is reported at the run."""
        if not _is_use(raw):
            self._note(
                "unknown-concept",
                f"{trace}: a run of `{content}` names the concept `{raw}`, not "
                "`<notation>/<concept>`",
                where=at,
                given=content,
            )
            return None
        try:
            return self.ctx.concept(raw)
        except UnknownConcept as unknown:
            self._note(
                "unknown-concept",
                f"{trace}: a run of `{content}`: {unknown}",
                where=at,
                given=content,
            )
            return None

    def _lose(self, node: Node, code: str, message: str, where: str) -> None:
        """Records why the component cannot draw the part at `where`, which then has zero
        size."""
        self.ctx.report(code, message, where=where, use=self.component.use)
        node.present = False

    def _build_image(self, node: Node, trace: str) -> None:
        """The picture an image shows (DEC-025 points 1 to 4): a produced output, by the field
        `produced` names; a picture file of the piece, by the bare name the field `content`
        names holds, whichever component draws it; a picture file of the component's own
        library version, or of the piece for a local component, by `file`; or the file the
        brand gives the picture role `role` names (`_show_role`). A field the content leaves
        empty draws nothing, at zero size, with no finding; so does a picture file that
        cannot be read, which is its finding. An image that names none of them is recorded
        when its component was read."""
        props = node.part.props
        if "produced" in props:
            self._build_produced(node, trace)
        elif "content" in props:
            shown = props["content"]
            name = self.given.get(shown)
            if not isinstance(name, str) or not name:
                node.present = False
                return
            source = self.source_of_field(shown)
            where = source[len(CONTENT) :] if source.startswith(CONTENT) else trace
            named = f"the content's `{where}`"
            self._show_file(node, names.PIECE, name, named=named, where=where, use="")
        elif "file" in props:
            use = self.component.use
            where = f"parts.{node.part.name}.image.file"
            named = f"{use}: the image `{node.part.name}`"
            library = use.partition("/")[0]
            if made_scenes.names_scene(props["file"]):
                self._show_made_scene(node, library, props["file"])
                return
            shown = self._show_file
            if component_drawings.names_drawing(props["file"]):
                shown = self._show_drawing
            shown(node, library, props["file"], named=named, where=where, use=use)
        elif "role" in props:
            self._show_role(node, trace)
        else:
            node.present = False

    def _build_sign(self, node: Node, trace: str) -> None:
        """The outline a sign part draws: the sign of the concept whose colour family the
        instance takes (DEC-036 point 2). Where it takes its family from no concept, or the
        concept has no sign, the part is not drawn, at zero size, with no finding."""
        if self.concept is not None:
            node.outline = self.ctx.sign(self.concept)
        node.present = node.outline is not None

    def _show_role(self, node: Node, trace: str) -> None:
        """The file the brand gives the picture role the image's `role` names, at the scene's
        key over the size axes (DEC-025 point 4). Where the brand gives it none the image is
        not drawn, at zero size, with no finding, since no brand owes a picture role; the
        node keeps the role, so a move onto that brand can name it (DEC-025 point 8). A
        `role` that names no role, or a role of another type, is the component's finding,
        and the image is not drawn either."""
        role = node.part.props["role"]
        if not isinstance(role, str):
            node.present = False  # recorded when the component was read
            return
        where = f"parts.{node.part.name}.image.role"
        try:
            read = self.ctx.picture_role(role)
        except KeyError:
            message = f"{trace}: no library locked with the brand declares the role @{role}"
            self._lose(node, "unknown-role", message, where)
            return
        except ValueError as error:
            self._lose(node, "role-type", f"{trace}: {error}", where)
            return
        if read is None:
            node.present, node.unvalued = False, role
            return
        node.role, node.read = role, read

    def _show_file(
        self, node: Node, holder: str, name: object, *, named: str, where: str, use: str
    ) -> None:
        """The picture file `name` of `holder` an image shows, judged (`Context.picture_file`);
        the image is not drawn where it cannot be read."""
        judged = self.ctx.picture_file(holder, name, named=named, where=where, use=use)
        if judged.picture is None or not isinstance(name, str):
            node.present = False
            return
        node.file, node.holder, node.read = name, holder, judged.picture

    def _show_drawing(
        self, node: Node, holder: str, name: object, *, named: str, where: str, use: str
    ) -> None:
        """The drawing `name` of `holder` an image shows, by the picture the piece holds of it
        (DEC-097 points 1 and 4). A picture not yet made leaves the image its place, whose size
        follows from the drawing's proportions, so a render measures the frame the picture is
        made for. The image is not drawn where the drawing cannot be read."""
        judged = self.ctx.drawing_file(holder, name, named=named, where=where, use=use)
        if judged.drawing is None or not isinstance(name, str):
            node.present = False
            return
        node.file, node.holder, node.drawing = name, holder, judged.drawing
        node.output = component_drawings.output_of(use, node.part.name, self._one_of_layouts())
        with contextlib.suppress(KeyError):
            node.picture = self.ctx.env.picture(node.output)

    def _show_made_scene(self, node: Node, holder: str, file: str) -> None:
        """The 3D scene of the piece an image shows, by the picture the piece holds of it, one
        for each language where it draws a title (DEC-099 points 1 and 3). A picture not yet made
        leaves the image its place, so a render measures the frame it is made for. Whether the
        file can be drawn is judged where its picture is."""
        if holder != names.PIECE or not made_scenes.is_bare_name(file):
            node.present = False  # recorded when the component was read
            return
        name = node.part.name
        titled = drawn_by(self.component.parts, name) is not None
        node.file, node.holder, node.made_scene = file, holder, True
        node.output = made_scenes.output_of(
            self.component.use, name, self._one_of_layouts(), self.ctx.language if titled else None
        )
        with contextlib.suppress(KeyError):
            node.picture = self.ctx.env.picture(node.output)

    def _one_of_layouts(self) -> str | None:
        """The layout this instance draws, where its component draws several."""
        top = self.ctx.component(self.component.use)
        several = top is not None and len(top.drawings) > 1
        return self.component.layout if several else None

    def _build_produced(self, node: Node, trace: str) -> None:
        """A produced output's picture, from its record: missing where the piece has no such
        output; its variants of one pixel size and one set of points, as one scene holds
        them (DEC-005 point 5)."""
        produced = node.part.props.get("produced", "")
        output = self.given.get(produced)
        if not isinstance(output, str):
            node.present = False
            return
        try:
            picture = self.ctx.env.picture(output)
        except KeyError:
            picture = None
        if picture is None or not picture.variants:
            self._note(
                "missing-picture",
                f"{trace}: the piece has no produced output `{output}`",
                where=trace,
                given=produced,
            )
            node.present = False
            return
        first = first_variant(picture)
        for key, variant in picture.variants.items():
            moved = any(places.get(key) != places.get(first) for places in picture.points.values())
            if moved or variant.get("pixels") != picture.variants[first].get("pixels"):
                self._note(
                    "picture-variants",
                    f"{trace}: the variants of `{output}` differ in pixels or points, and one "
                    "scene holds them all",
                    where=trace,
                    given=produced,
                )
                break
        node.picture, node.output = picture, output

    def _component(self, node: Node, use: Any, trace: str, *, by_content: bool) -> Component | None:
        """The component `use` names, to draw a part or an item; `None` where there is none,
        with a finding in what named it: the content where `by_content`, else this
        instance's component. A component whose file cannot be read is a finding in that
        file alone (`Context.component`)."""
        component = self.ctx.component(use) if isinstance(use, str) else None
        named_in = "" if by_content else self.component.use
        if component is None:
            if not self.ctx.unreadable(use):
                message = f"{trace}: {component_names.no_component(use)}"
                self.ctx.report("unknown-component", message, where=trace, use=named_in)
            node.present = False
        elif component.draws is not None:
            placed(self.ctx, component, where=trace, use=named_in)
            node.present = False
            return None
        return component

    def _build_use(self, node: Node, trace: str) -> None:
        spec = node.part.spec
        use = spec["use"]
        if use in self.chain:
            loop = " → ".join([*self.chain, use])
            self.ctx.report(
                "places-itself",
                f"{trace}: {use} places itself: {loop}",
                where=trace,
                use=self.component.use,
            )
            node.present = False
            return
        component = self._component(node, use, trace, by_content=False)
        if component is None:
            return
        given: dict[str, Any] = {}
        sources: dict[str, str] = {}
        # Each field it passes on keeps the key path the content file writes for it.
        paths: dict[str, str] = {}
        ties = {name for name, each in component.list_fields.items() if each.ends is not None}
        for theirs, ours in (spec.get("fields") or {}).items():
            if theirs in ties:
                # A list of ties is drawn where its end fields are declared (DEC-011 point 1).
                self.ctx.report(
                    "component-shape",
                    f"{self.component.use}: the part `{node.part.name}` passes `{ours}` on to "
                    f"`{theirs}`, a list of ties of {use}, which only the component that "
                    "declares its end fields draws",
                    where=f"parts.{node.part.name}.fields.{theirs}",
                    use=self.component.use,
                )
                continue
            path = self.field_path(ours)
            if path is not None:
                paths[theirs] = path
            if ours in self.given:
                given[theirs], sources[theirs] = self.given[ours], self.source_of_field(ours)
        for theirs, raw in (spec.get("options") or {}).items():
            _, word, chosen = self.pick(f"parts.{node.part.name}.options.{theirs}", raw)
            given[theirs] = word
            sources[theirs] = (
                source_of_choice(chosen) if chosen else f"default:{self.component.use}"
            )
        node.child = Instance(
            self.ctx, component, given, trace=trace, content_path=None, paths=paths,
            sources=sources, parent=self, part=node.part.name, chain=(*self.chain, use),
            by_content=False,
        )  # fmt: skip

    def _build_slot(self, node: Node, trace: str) -> None:
        name = node.part.spec["slot"]
        placed = self.given.get(name)
        if not _filled(placed):
            node.present = False
            return
        if not isinstance(placed, Mapping) or "use" not in placed:
            self._note(
                "content-shape",
                f"{trace}: the slot `{name}` takes a component, `{{use: ...}}`",
                where=trace,
                given=name,
            )
            node.present = False
            return
        component = self._component(node, placed["use"], trace, by_content=True)
        # What a catalogue's case places carries the source of each key the case sets, and
        # is drawn as a list's one item (DEC-092 points 1 and 5).
        case = placed if isinstance(placed, catalogue.Given) else None
        if component is not None:
            node.child = Instance(
                self.ctx, component, placed, trace=trace, content_path=self.field_path(name),
                sources=case.sources if case is not None else None, parent=self,
                part=node.part.name, through_pages=name in self.component.pages,
                one_item=case is not None and case.one_item,
            )  # fmt: skip

    def _build_items(self, node: Node, trace: str) -> None:
        """Each item of the list the part repeats over, drawn in the content's order. What
        draws an item is the component its own `use` names, else the one its list's
        component field names, else the part's `draw` (DEC-010 point 1). An item that names
        none takes each key the field gives that it does not give itself, which names the
        field as its source. The item's component never reads an arrangement field of its
        list: the item keeps the word each takes in `arranged`. A key that both the item's
        component and its list declare is read by neither, so the component's field stays
        unfilled and the arrangement field takes its default (point 2). An item that is no
        mapping, repeats an id, or names no component is left out: it takes no place among
        the items drawn, so `:index` and `:count` never count it, nor does an order's step
        (`_places`). Its trace keeps its place in the content's list, and so does its key
        path, which names the list as the content file writes it.

        In a list of ties, the tie keeps the value of each end field in `end_values`, and an
        end field that its component also declares gives no end (DEC-011 point 1). A tie
        whose component takes no ends is left out, as the check reports: in the content,
        where the content names it; checking alone the library of the pattern, where the
        part's `draw` does. A piece's own pattern is judged where it is drawn."""
        spec = node.part.spec
        name = spec["repeat"]
        cases = name == catalogue.CASES
        listed = self._cases(node, trace) if cases else self.given.get(name)
        listed = listed if isinstance(listed, list) else []
        path = None if cases else self.field_path(name)
        declared = self.component.list_fields.get(name, ListFields(None, {}))
        ties = declared if declared.ends is not None else None
        chosen = self._list_component(node, declared, trace)
        seen: set[str] = set()
        # Each item drawn, known before any is built, since an order's step depends on how
        # many places the list draws (DEC-032 point 4).
        drawn: list[_Drawn] = []
        for index, item in enumerate(listed, start=1):
            key = item.get("id") if isinstance(item, Mapping) else None
            step = f"[{key}]" if key is not None else f"#{index}"
            # An entry of `:cases` takes its item's step in the marked list (DEC-092 point 5).
            step = item.step or step if isinstance(item, catalogue.Given) else step
            at = f"{trace}{step}"
            if not isinstance(item, Mapping) or key in seen:
                self._note(
                    "content-shape",
                    f"{at}: an item of `{name}` is no mapping, or repeats its id",
                    where=at,
                    given=name,
                )
                continue
            if key is not None:
                seen.add(key)
            given: Mapping[str, Any] = item
            sources: dict[str, str] = {}
            if isinstance(item, catalogue.Given):
                sources = dict(item.sources)
            if "use" in item:
                component = self._component(node, item["use"], at, by_content=True)
            elif chosen is not None:
                component, by_field, field_source = chosen
                taken = {k: v for k, v in by_field.items() if k not in item}
                given = {**taken, **item}
                sources = {k: f"{field_source}.{k}" for k in taken}
            else:
                component = self._component(node, spec.get("draw"), at, by_content=False)
            if component is None:
                node.present = True  # the list stays; the item is left out
                continue
            if ties is not None and not component.takes_ends:
                self._no_ends(node, component, by_default="use" not in item and chosen is None)
                continue
            drawn.append((item, step, at, component, given, sources))
        places = self._places(node, len(drawn))
        for (item, step, at, component, given, sources), place in zip(drawn, places, strict=True):
            claimed = {*component.fields, *component.options}
            instance = Instance(
                self.ctx, component,
                {k: v for k, v in given.items() if k not in declared.keys},
                trace=at, content_path=None if path is None else f"{path}{step}",
                paths=item.paths if isinstance(item, catalogue.Given) else None,
                sources=sources, parent=self, part=node.part.name, is_item=True,
                place_colour=place, through_pages=name in self.component.pages, tie=ties,
            )  # fmt: skip
            instance.position = len(node.items)
            instance.clashed = tuple(sorted(k for k in claimed & {*declared.keys} if k in item))
            for field_name, each in declared.arrangement.items():
                word = item.get(field_name)
                read = field_name not in claimed and word in each.words
                instance.arranged[field_name] = word if read else each.default
            for which, field_name in zip(ENDS, declared.ends or (), strict=False):
                if field_name not in claimed:
                    instance.end_values[which] = item.get(field_name)
            node.items.append(instance)

    def _cases(self, node: Node, trace: str) -> list[catalogue.Given]:
        """What `:cases` holds for this instance (`catalogue.entries`, DEC-092 point 5), from
        the list its component marks as its catalogue's, as its content gives it, and the
        component its list's component field names; empty where it marks none."""
        name = self.component.catalogue
        listed = self.given.get(name) if name is not None else None
        if name is None or not isinstance(listed, list):
            return []
        declared = self.component.list_fields.get(name, ListFields(None, {}))
        return catalogue.entries(
            listed,
            name=name,
            trace=trace,
            path=self.field_path(name),
            by_field=self._list_component(node, declared, trace),
            drawing_of=lambda use, at: self._component(node, use, at, by_content=True),
            note=lambda at, message: self._note("content-shape", message, where=at, given=name),
            settings=self.ctx.cases,
            content=CONTENT,
        )

    def _places(self, node: Node, count: int) -> list[tuple[str, str] | None]:
        """The family the part gives each of the `count` places its list draws, in turn, and
        where it comes from (DEC-010 point 6): the one its `colour` names, through its
        switch; where it names a list of families, the k-th for place k, and none for a
        place past the last, whose item then takes its family as at a place the pattern
        names none for, the list never starting again; or, where the word its switch takes
        gives an order's steps, each place's step, spread between the order's ends over the
        places drawn (DEC-032 points 3 and 4). Places count every item drawn, one that names
        its own component included. None for each where it names none, and where the
        foundations declare no ends, which is stated at the piece's lock (point 7).

        The switch is read once for the whole list, from this instance's options, and its
        branch serves every place. That holds since the switch takes an option of words
        alone, which is the same at every place; a switch on what may differ from place to
        place, such as a run's marks, would have to be read at each place."""
        part = node.part
        _, value, chosen = self.pick(f"parts.{part.name}.colour", part.spec.get("colour"))
        source = source_of_choice(chosen) if chosen else f"default:{self.component.use}"
        if isinstance(value, list):
            named = [
                (family, source) if isinstance(family, str) and family and family != STEPS else None
                for family in value[:count]
            ]
            return named + [None] * (count - len(named))
        if value != STEPS:
            return [(value, source) if isinstance(value, str) and value else None] * count
        order = self.ctx.order()
        if chosen is None or order is None:
            if chosen is not None:
                self._no_steps(part, str(chosen))
            return [None] * count
        return [
            (colour_steps.placed(order.first, order.last, place, count).name, source)
            for place in range(1, count + 1)
        ]

    def _no_steps(self, part: Part, option: str) -> None:
        """The fact that a list takes an order's steps by its word under foundations that
        declare no ends, so its places take none (DEC-032 points 3 and 7). Neither the
        pattern nor the foundations alone is at fault, so it lies at the piece's lock, which
        combines them, and the piece says so."""
        word = self.options.get(option)
        message = (
            f"under this lock, the list `{part.spec['repeat']}` of {self.component.use} takes an "
            f"order's steps by `{option}: {word}`, and the foundations declare no ends: its "
            "places take no step, and each item takes its family as at a place the pattern "
            "names none for"
        )
        self.ctx.add(Finding(ORDER_NO_ENDS, STATED, message, where="lock", extra={"piece": True}))

    def _no_ends(self, node: Node, component: Component, *, by_default: bool) -> None:
        """A tie whose component takes no ends, which is left out (DEC-011 points 1 and 8).
        Where the part's `draw` names that component, and the pattern is the piece's own,
        the pattern is reported here; a library's pattern is judged when its version is
        checked alone, and a component content names, in the check of the content."""
        node.present = True  # the list stays; the tie is left out
        if not by_default or self.library:
            return
        listed = node.part.spec["repeat"]
        self.ctx.report(
            "tie-default",
            f"{self.component.use}: `{component.use}` draws the ties of `{listed}` by default, "
            "and takes no ends: every item of a list of ties is a tie",
            where=f"parts.{node.part.name}.draw",
            use=self.component.use,
        )

    def _list_component(
        self, node: Node, declared: ListFields, trace: str
    ) -> tuple[Component | None, dict[str, Any], str] | None:
        """The component a list's component field names (DEC-010 point 1), with the keys
        the field gives each item that names none, its component's options, `concept`,
        `state` and `override`, and the field's source. None where the component declares
        no component field for the list, or the content names no component in it, so the
        part's `draw` draws such an item; the check of the content reports a field of
        another shape. A component the field names that there is none of is reported once,
        at the part's trace, and draws no item."""
        raw = self.given.get(declared.component) if declared.component is not None else None
        if not isinstance(raw, Mapping) or not isinstance(raw.get("use"), str):
            return None
        component = self._component(node, raw["use"], trace, by_content=True)
        node.present = True  # the list stays
        if component is None or declared.component is None:
            return None, {}, ""
        given = {k: v for k, v in raw.items() if k in component.options or k in GIVEN_BY_FIELD}
        return component, given, self.source_of_field(declared.component)

    def _build_pages(self) -> list[Instance]:
        """The pages of a top whose layouts are its pages' forms, in the content's order
        (DEC-010 point 5), each placed by the top and as large as it. A page that names its
        layout is drawn by that layout's drawing (DEC-009 point 1); one that names its
        component by `use`, by that component, as a page. A page that is no mapping, or
        repeats an id, or names a component there is none of, is left out, and reported.
        One that names neither, or a layout the top does not declare, is left out, and the
        check of the content reports it. Its trace is the top's, the field and its id, or
        its place where it has no id, as an item's; so is its key path."""
        name = self.component.pages_field
        listed = self.given.get(name) if name is not None else None
        path = self.field_path(name) if name is not None else None
        pages: list[Instance] = []
        seen: set[str] = set()
        for index, page in enumerate(listed if isinstance(listed, list) else [], start=1):
            key = page.get("id") if isinstance(page, Mapping) else None
            step = f"[{key}]" if key is not None else f"#{index}"
            at = f"{self.trace}/{name}{step}"
            if not isinstance(page, Mapping) or key in seen:
                self._note(
                    "content-shape",
                    f"{at}: a page of `{name}` is no mapping, or repeats its id",
                    where=at,
                    given=str(name),
                )
                continue
            if key is not None:
                seen.add(key)
            if "use" in page:
                use = page["use"]
                component = self.ctx.component(use) if isinstance(use, str) else None
                if component is None and not self.ctx.unreadable(use):
                    message = f"{at}: {component_names.no_component(use)}"
                    self.ctx.report("unknown-component", message, where=at)
                elif component is not None and component.draws is not None:
                    placed(self.ctx, component, where=at, use="")
                    component = None
            else:
                component = self.component.drawings.get(page.get(LAYOUT))
            if component is None:
                continue
            given, sources, paths = dict(page), {}, {}
            if component.layout is not None:
                # Its drawing takes the top's other fields, as the top was given them, each
                # at its own key path in the content file.
                for other in self.component.fields:
                    if other != name and other in self.given and other not in page:
                        given[other], sources[other] = (
                            self.given[other],
                            self.source_of_field(other),
                        )
                        handed = self.field_path(other)
                        if handed is not None:
                            paths[other] = handed
            pages.append(
                Instance(
                    self.ctx,
                    component,
                    given,
                    trace=at,
                    content_path=None if path is None else f"{path}{step}",
                    paths=paths,
                    sources=sources,
                    parent=self,
                    part=str(name),
                    through_pages=True,
                )
            )
        return pages

    def from_the_top(self) -> list[str]:
        """The trace of each part of this page that draws a field its top handed it: a part
        that places it, repeats over it, shows it, or passes it on (DEC-010 point 5). Every
        page drawn in a layout draws such a field alike, so what is found there is read once
        (DEC-022 point 8). None for a page drawn by its own component, which takes no field
        of the top."""
        handed = set(self._sources) if self._is_forms_page and self.component.layout else set()
        found = []
        for name, node in self.nodes.items():
            spec, props = node.part.spec, node.part.props
            read = {spec.get("slot"), spec.get("repeat"), props.get("content")}
            read.add(props.get("produced"))
            fields = spec.get("fields") if node.part.kind == "use" else None
            read.update(fields.values() if isinstance(fields, Mapping) else ())
            if node.present and handed & {each for each in read if isinstance(each, str)}:
                found.append(f"{self.trace}/{name}")
        return found

    def misfit(self) -> str | None:
        """What this instance gives that the brand's drawing that draws it does not take,
        in words; None where it takes all of it, or no brand's drawing draws it (DEC-009
        point 6). The drawing takes:

        - a field that a part of it shows, or passes on to a component it places;
        - the word the content chose of an option, where a switch or a `when` of it reads
          that word, and no switch on the option leaves it out; and any word of the option,
          the default included, where a switch on it leaves that word out
          (`Component.takes_word`);
        - a part the content's `override` points at another role, where it paints that part;
        - each part its top exposes, where another component places the top, and so may
          read it;
        - a run's word of a field of runs, where a text part that shows the field chooses
          by its words and no switch on them leaves it out, and the first word alone where
          none chooses; and the runs of none, where it passes the field on
          (`Component.run_words`, DEC-012 point 2);
        - each end of the ties it draws, found under it (DEC-011 point 5).

        A state gives the instance its colour by the top's own states, so every drawing
        takes every state."""
        component = self.component
        if component.draws is None:
            return None
        # A part a `when` leaves out here, such as one a size hides, takes nothing here.
        shown: set[str] = set()
        for part in component.parts.values():
            if self._when(part):
                shown |= part.passes | ({part.shows} if part.shows else set())
        for name in component.fields:
            given = self.given.get(name)
            filled = _filled(given, runs=name in component.runs, paths=name in component.paths)
            if filled and name not in shown:
                return f"the field `{name}`"
        for name, source in sorted(self.option_sources.items()):
            word = self.options.get(name)
            if not isinstance(word, str):
                continue
            left_out = word in component.switch_gaps.get(name, {})
            chosen = source.startswith(CONTENT)
            if left_out or (chosen and not component.takes_word(name, word)):
                return f"the word `{word}` of the option `{name}`"
        override = self.given.get("override")
        for name in override if isinstance(override, Mapping) else {}:
            part = component.parts.get(str(name))
            if part is None or part.kind not in OVERRIDDEN:
                return f"the part `{name}`, which `override` points at another role"
        if self.parent is not None and not self._is_forms_page:
            for name in component.top_exposes:
                if name not in component.exposes:
                    return f"the exposed part `{name}`"
        texts = {part.shows for part in component.parts.values() if part.kind == "text"}
        for name, words in component.runs.items():
            runs = self.given.get(name)
            if isinstance(runs, list) and runs:
                if name not in texts or name in component.runs_passed:
                    return f"the runs of `{name}`, which it passes on and shows as text alone"
                styles = [_run_style(run, words) for run in runs]
            elif isinstance(runs, str) and runs and name not in component.runs_passed:
                # Text is one run in the first style.
                styles = list(words[:1])
            else:
                continue
            taken = component.run_words(name)
            for word in styles:
                if word in words and word not in taken:
                    return f"the word `{word}` of the runs of `{name}`"
        if self.left_out:
            return f"an end of the tie `{self.left_out[0].trace}`"
        return None

    def texts(self) -> list[tuple[str, Node]]:
        """Every text this instance and those below it draw, its pages' included, with its
        trace id."""
        found = []
        for name, node in self.nodes.items():
            if not node.present:
                continue
            if node.part.kind == "text":
                found.append((f"{self.trace}/{name}", node))
            for child in ([node.child] if node.child else []) + node.items:
                found.extend(child.texts())
        for page in self.pages:
            found.extend(page.texts())
        return found

    # -- cells

    def label(self, cell: tuple[str, ...]) -> str:
        """A cell, named for a message."""
        kind = cell[0]
        if kind == "size":
            return f"{self.trace} :{cell[1]}"
        if kind == "stretch":
            return f"{self.trace} stretch of :{cell[1]}"
        if kind in ("preferred", "value"):
            return f"{self.trace} {kind} {cell[1]}"
        if kind == "part":
            return f"{self.trace}/{cell[1]}.{cell[2]}"
        if kind == "end":
            return f"{self.trace} {{{cell[1]}}}"
        if kind == "anchors":
            return f"{self.trace} ties"
        return f"{self.trace}/{cell[1]} {kind}"

    def get(self, *cell: str) -> Any:
        """A cell's value, computed on first use. Raises `Fault`."""
        if cell in self.cells:
            if self.cells[cell] is _FAILED:
                raise Fault()
            return self.cells[cell]
        key = (id(self), cell)
        if key in self.ctx.active:
            start = next(i for i, (at, c) in enumerate(self.ctx.stack) if at is self and c == cell)
            loop = [at.label(c) for at, c in self.ctx.stack[start:]] + [self.label(cell)]
            raise self._fail("loop", f"a loop of references: {' → '.join(loop)}")
        self.ctx.stack.append((self, cell))
        self.ctx.active.add(key)
        if self.ctx.aside is not None:
            self.ctx.aside.append((self, cell))
        try:
            value = self._compute(cell)
        except Fault:
            self.cells[cell] = _FAILED
            raise
        finally:
            self.ctx.stack.pop()
            self.ctx.active.discard(key)
        self.cells[cell] = value
        return value

    def _compute(self, cell: tuple[str, ...]) -> Any:
        kind, name = cell[0], cell[1]
        if kind == "size":
            return held_at_zero(self._size(name))  # no frame below zero (DEC-073 point 3)
        if kind == "stretch":
            return self._stretch(name)
        if kind == "preferred":
            physical = self.component.physical_size
            if name == "height" and physical is not None:
                # Wherever it lies, its height follows the width it asks for in the physical
                # size's proportion (DEC-034 point 3).
                return self.get("preferred", "width") * physical[1] / physical[0]
            if name not in self.component.preferred:
                use = self.component.use
                raise self._fail(
                    "no-size", f"{self.trace}: {use} asks for no {name}, and is given none"
                )
            return self.number(f"preferred.{name}", self.component.preferred[name])
        if kind == "value":
            return self.number(f"values.{name}", self.component.values[name])
        if kind == "part":
            value = self._geometry(name, cell[2])
            return held_at_zero(value) if cell[2] in ("width", "height") else value
        if kind == "lines":
            return self._lines(name)
        if kind == "points":
            return self._mapped_points(name)
        if kind == "end":
            return self._end_frame(name)
        if kind == "anchors":
            if self._judging:
                raise Fault()  # its groups are being judged (`_aside`)
            return self._anchors()
        if kind == "route":
            return self._route(name)
        return self._arrange(name, kind)

    def number(self, where: str, raw: Any, at: tuple[int, int] | None = None) -> float:
        """The value of the component's formula at a key path; of a `cross-size`, `at` the
        place of the item it sizes, from 1, and how many items its list draws, which it reads
        as `:place` and `:places` (DEC-038 point 2). Raises `Fault`."""
        where, _, _ = self.pick(where, raw)
        formula = self.component.formulas.get(where)
        if formula is None:
            raise Fault()  # recorded when the component was read
        try:
            return fm.evaluate(formula, lambda ref: self._read(ref, at))
        except fm.DivisionByZero as error:
            message = f"{self.trace}: {where} of {self.component.use}: {error}"
            raise self._fail("division-by-zero", message) from error

    def source(self, where: str, raw: Any) -> str:
        """Where a formula's value comes from: the option that chose it, the one role it
        reads, or the component's own default."""
        _, value, chosen = self.pick(where, raw)
        if chosen:
            return source_of_choice(chosen)
        only = _ONLY_ROLE.match(value) if isinstance(value, str) else None
        return f"role:{only.group(1)}" if only else f"default:{self.component.use}"

    def _read(self, ref: fm.Reference, at: tuple[int, int] | None = None) -> float:
        if isinstance(ref, fm.Engine):
            if ref.name in ("width", "height"):
                return self.get("size", ref.name)
            if ref.name in fm.PAGE_NAMES:
                raise Fault()  # refused when the component was read
            if ref.name in fm.PLACE_NAMES:
                if at is None:
                    raise Fault()  # refused when the component was read
                return float(at[0] if ref.name == "place" else at[1])
            if self.one_item:
                return 1.0
            if not self.is_item or self.parent is None:
                message = f"{self.trace}: {self.component.use} reads :{ref.name} but is no item"
                raise self._fail("formula-reach", message)
            drawn = self.parent.nodes[self.part_name].items
            return float(self.position + 1 if ref.name == "index" else len(drawn))
        if isinstance(ref, fm.Role):
            return self.ctx.role_number(ref.path)
        if isinstance(ref, fm.Value):
            return self.get("value", ref.name)
        try:
            return self.measure(ref)
        except _Missing as missing:
            message = f"{self.trace}: {self.component.use} reads `{ref}`: {missing}"
            raise self._fail("missing-exposed", message) from missing

    # -- sizes and places

    def _size(self, size: str) -> float:
        """The size this instance gets: from its parent's part or list, or, at the top,
        the size it asks for. A page of a top whose layouts are its pages' forms gets the
        top's width, and the top's height where the top asks for one, by a formula or
        through its physical size, else the height it asks for (`takes_own`). Such a top
        that asks for no height is as tall as its tallest page (DEC-022 point 3, DEC-034
        point 3). A component its parent's last part places gets, beside its part's size,
        the stretch its parent passes on (`passed_on`)."""
        if self.parent is None:
            if self.component.forms and size == "height" and not self.component.asks_for(size):
                heights = [
                    self.ctx.attempt(lambda p=p: p.get("size", size), 0.0) for p in self.pages
                ]
                return max(heights, default=0.0)
            return self.get("preferred", size)
        if self.takes_own(size):
            return self.get("preferred", size)
        if self._is_forms_page:
            return self.parent.get("size", size)
        if self.tie is not None:
            # A tie is drawn in its part's whole frame (DEC-011 point 1).
            return self.parent.get("part", self.part_name, size)
        if self.is_item:
            part = self.parent.nodes[self.part_name].part
            row = self.parent.wrapped_row(self.part_name)
            if row is not None and size == part.cross and row.keeps_heights():
                return self.get("preferred", size)
            axis = "main" if size == part.main else "cross"
            return self.parent.get(axis, self.part_name).sizes[self.position]
        placed = self.parent.get("part", self.part_name, size)
        return placed + self.parent.passed_on(self.part_name, size)

    def takes_own(self, size: str) -> bool:
        """Whether this instance is a page of a top whose layouts are its pages' forms that
        takes the `size` it asks for: its height, where the top asks for none, by a formula
        or through its physical size (DEC-022 point 3, DEC-034 point 3). A page always gets
        the top's width."""
        return (
            self._is_forms_page
            and size == "height"
            and self.parent is not None
            and not self.parent.component.asks_for(size)
        )

    @property
    def _is_forms_page(self) -> bool:
        """Whether this instance is a page of a top whose layouts are its pages' forms."""
        parent = self.parent
        return (
            parent is not None
            and bool(parent.component.forms)
            and self.part_name == parent.component.pages_field
        )

    def _stretch(self, size: str) -> float:
        """How much more of `size` its list gives this instance than it asks for. An item
        that its list's `align-items: stretch`, or its `cross-size`, makes larger across its
        line than it asks for is given the difference (DEC-038 point 3). A component its
        parent's last part places takes what its parent passes on (`passed_on`). Nothing
        else is given more: a size a part's formula gives passes nothing on, nor does a
        page's or a tie's frame."""
        parent = self.parent
        if parent is None or self.tie is not None or self._is_forms_page:
            return 0.0
        if not self.is_item:
            return parent.passed_on(self.part_name, size)
        part = parent.nodes[self.part_name].part
        if size == part.main:
            return 0.0
        sized = parent.sized_by_place(self.part_name) is not None
        if not sized and parent.setting(self.part_name, "align-items") != "stretch":
            return 0.0
        if not self.component.asks_for(size):
            return 0.0  # it asks for no such size, so none is more than it asks
        return max(self.get("size", size) - self.get("preferred", size), 0.0)

    def sized_by_place(self, name: str) -> str | None:
        """The key path of the formula by which the list `name` gives each of its items its
        size across the line at this instance, through its switches (DEC-038 point 1); None
        where it gives none."""
        part = self.nodes[name].part
        raw = part.settings.get(CROSS_SIZE)
        if raw is None or self.component.ties(part) is not None:
            return None
        if self.wrapped_row(name) is not None:
            return None  # a row that wraps gives none, which was refused (DEC-093 point 2)
        where, value, _ = self.pick(f"parts.{name}.{part.operator}.{CROSS_SIZE}", raw)
        return where if value is not None else None

    def wrapped_row(self, name: str) -> wrapped_rows.Row | None:
        """The list `name` where it is a row that lays its items on as many lines as they need
        at this instance, by `flex-wrap: wrap` (DEC-093 point 1); else None. A column and a
        list of pages or of ties, on which `flex-wrap` was refused, never wrap."""
        node = self.nodes[name]
        part, listed = node.part, node.part.spec.get("repeat")
        if (
            part.operator != "row"
            or FLEX_WRAP not in part.settings
            or self.component.ties(part) is not None
            or (isinstance(listed, str) and listed in self.component.pages)
            or self.setting(name, FLEX_WRAP) != WRAP
        ):
            return None
        return wrapped_rows.Row(name, part.spec, part.settings, node.items, self, self._fail)

    def _is_sized(self, size: str) -> bool:
        """Whether this instance is an item its list sizes across its line by place, and
        `size` is that size (DEC-038 point 5)."""
        if not self.is_item or self.parent is None or self.tie is not None:
            return False
        part = self.parent.nodes[self.part_name].part
        return size == part.cross and self.parent.sized_by_place(self.part_name) is not None

    def chosen(self) -> dict[str, str]:
        """The branch this instance takes of a switch by each option of words, each size axis
        a piece can name and `:as`, by what the switch names in `by`."""
        found = {
            name: str(self.options[name])
            for name, option in self.component.options.items()
            if option.words and name in self.options
        }
        for axis in self.ctx.sizes.axes:
            found[f"{MARKED}{axis}"] = self.ctx.sizes.mode(axis)
        if self.component.draws_layout:
            found[AS] = self.placed_as
        return found

    def passed_on(self, name: str, size: str) -> float:
        """The stretch this instance passes on along `size` to its part `name`: the whole
        of its own (`_stretch`) where that part is the last it draws, places a component
        by `use` or `slot`, and gives no `size`; else none. The component that part places
        then ends where this instance ends, as a panel that holds panels of its own ends
        with the row's other panels. The part's own frame, which this instance's formulas
        read, stays the size it asks for, so what this instance asks for is unchanged."""
        node = self.nodes[name]
        drawn = [each for each, other in self.nodes.items() if other.present]
        if drawn[-1:] != [name] or node.child is None or node.gives(size) is not None:
            return 0.0  # only a `use` or a `slot` part places a component, its `child`
        return self.get("stretch", size)

    def _geometry(self, name: str, key: str) -> float:
        node = self.nodes[name]
        part, spec = node.part, node.part.spec
        where = f"parts.{name}.{key}"
        if part.kind == "line" and "connect" in spec:
            # A connector's ends are its route's first and last points, and its frame bounds
            # every point of the route (DEC-005 points 2 and 5).
            route = self.get("route", name)
            if key in ENDS_OF_LINE:
                x, y = route[0] if key in ("x1", "y1") else route[-1]
                return x if key in ("x1", "x2") else y
            along = [point[0 if key in ("x", "width") else 1] for point in route]
            return min(along) if key in ("x", "y") else max(along) - min(along)
        if part.kind == "line":
            if key in ("x1", "y1", "x2", "y2"):
                return self.number(where, spec[key])
            ends = ("x1", "x2") if key in ("x", "width") else ("y1", "y2")
            first, second = (self.get("part", name, end) for end in ends)
            return min(first, second) if key in ("x", "y") else abs(second - first)
        if key in ("x", "y"):
            return self.number(where, spec[key]) if key in spec else 0.0
        if not node.present:
            return 0.0
        if part.kind == "text" and not (key == "width" and "width" in spec):
            lines = self.get("lines", name)
            return lines.natural if key == "width" else len(lines.lines) * node.line_height
        given = node.gives(key)
        if given is not None:
            return self.number(*given)
        if part.kind == "image" and key == "height" and node.drawing is not None:
            return self.get("part", name, "width") * node.drawing.height / node.drawing.width
        if part.kind == "image" and key == "height" and node.picture is not None:
            pixels = node.picture.variants[first_variant(node.picture)]["pixels"]
            return self.get("part", name, "width") * pixels["height"] / pixels["width"]
        if part.kind == "image" and key == "height" and node.read is not None:
            return self.get("part", name, "width") * node.read.height / node.read.width
        if node.child is not None:
            return node.child.get("preferred", key)
        if part.kind == "repeat" and self.component.ties(part) is not None:
            return self.get("size", key)  # a part of ties takes the component's whole frame
        if part.kind == "repeat":
            return self.get("main" if key == part.main else "cross", name).asked
        raise Fault()  # a size the part needs, recorded when the component was read

    def _lines(self, name: str) -> Broken:
        """A text's lines, broken across its runs (DEC-012 point 4), each run with the sign
        and the ground its part chooses for it, measured with the lengths the foundations'
        roles give them (DEC-036 point 3)."""
        node = self.nodes[name]
        width = self.get("part", name, "width") if "width" in node.part.spec else None
        runs = [
            Run(run.text, run.style, self.run_sign(name, run), self.run_ground(name, run)[0])
            for run in node.runs
        ]
        marks = None
        if any(run.sign is not None or run.ground is not None for run in runs):
            gap, room = (
                self.ctx.attempt(lambda path=path: self.ctx.role_number(path), 0.0)
                for path in (SIGN_GAP, GROUND_ROOM)
            )
            marks = Marks(gap, room)
        return break_runs(runs, width, self.ctx.language, marks)

    def run_sign(self, name: str, run: TextRun) -> str | None:
        """The concept whose sign the text `name` draws before `run`, where it chooses one for
        the run's word, and the run names a concept with a sign (DEC-036 point 3)."""
        part = self.nodes[name].part
        _, value, _ = self.pick(f"parts.{name}.text.sign", part.props.get("sign"), run.word)
        return str(run.concept) if value is True and run.outline is not None else None

    def run_ground(self, name: str, run: TextRun) -> tuple[str | None, str]:
        """The paint the text `name` draws behind `run`, as a role, and where it comes from;
        none where it chooses none for the run's word (DEC-036 point 3)."""
        if "ground" not in self.nodes[name].part.props:
            return None, ""
        return self.ctx.attempt(lambda: self.paint(name, "ground", run), (None, ""))

    def word(self, where: str, raw: Any, default: str) -> str:
        _, value, _ = self.pick(where, raw)
        return value if isinstance(value, str) else default

    def setting(self, name: str, key: str) -> str:
        """A list's operator setting, or its default where it gives none of the setting's
        words, such as a length under `sizes`, which a row that wraps alone reads
        (`wrapped_rows.Row.length_of`)."""
        part = self.nodes[name].part
        where = f"parts.{name}.{part.operator}.{key}"
        word = self.word(where, part.settings.get(key), WORDS[key][0])
        return word if word in WORDS[key] else WORDS[key][0]

    def _arrange(self, name: str, axis: str) -> Arrangement:
        """A list's items laid out along its line (`main`) or across it (`cross`). Along
        it, with `sizes: shares`, the items share the part's size, less the gaps, in
        proportion to the share its list's weight gives each, and equally where every
        share is the same (DEC-010 point 4). Each item's size is held at zero where it comes
        out below, and each item's place advances from the one before by that one's held
        size and the gap. A list asks for what its items' held sizes come to, and one that
        shares its line for the line it is given, so its items carry the finding (DEC-073
        point 3)."""
        row = self.wrapped_row(name)
        if row is not None:
            return row.along() if axis == "main" else row.across()
        node = self.nodes[name]
        part, items = node.part, node.items
        count = len(items)
        cross = "height" if part.main == "width" else "width"
        size = part.main if axis == "main" else cross
        given = self.get("part", name, size) if size in part.spec else None
        if axis == "cross" and self.sized_by_place(name) is not None:
            return self._sized_across(name, given)
        if axis == "cross":
            align = self.setting(name, "align-items")
            stretched = align == "stretch" and given is not None
            asked = None
            if not stretched:
                asked = [held_at_zero(item.get("preferred", size)) for item in items]
            line = given if given is not None else max(asked or [0.0])
            sizes = [line] * count if align == "stretch" else list(asked or [])
            shift = {"center": 0.5, "end": 1.0}.get(align, 0.0)
            offsets = tuple((line - each) * shift for each in sizes)
            return Arrangement(offsets, tuple(sizes), max(asked) if asked else line)
        gap = self.gap(name)
        gaps = gap * max(count - 1, 0)
        sharing = self.setting(name, "sizes")
        shares = self._item_shares(name, items) if sharing == "shares" else []
        if sharing == "own":
            sizes = [held_at_zero(item.get("preferred", size)) for item in items]
        elif given is None:
            how = "equally" if sharing == "equal" else "by its items' weights"
            message = f"{self.trace}/{name}: the list shares its {size} {how}, and is given none"
            raise self._fail("no-size", message, where=f"{self.trace}/{name}")
        elif len(set(shares)) > 1:
            total = sum(shares)
            sizes = [(given - gaps) * share / total for share in shares]
        else:
            sizes = [(given - gaps) / count] * count if count else []
        asked = sum(sizes) + gaps
        sizes = [held_at_zero(each) for each in sizes]
        free = given - asked if given is not None else 0.0
        justify = self.setting(name, "justify-content")
        if justify == "space-between" and count > 1 and free > 0:
            gap, free = gap + free / (count - 1), 0.0
        at = {"center": free / 2, "end": free}.get(justify, 0.0)
        offsets = []
        for each in sizes:
            offsets.append(at)
            at += each + gap
        return Arrangement(tuple(offsets), tuple(sizes), asked, gaps)

    def gap(self, name: str) -> float:
        """The space between two items of the list `name` along its line, and between two
        lines of a row that wraps (DEC-093 point 3); zero where it gives none."""
        part = self.nodes[name].part
        raw = part.settings.get("gap")
        return self.number(f"parts.{name}.{part.operator}.gap", raw) if raw is not None else 0.0

    def _sized_across(self, name: str, given: float | None) -> Arrangement:
        """A list's items across its line, each the size its `cross-size` gives at the
        item's place, held at zero where it gives zero or less (DEC-038 points 1 and 5). Each
        is placed as one of set size: `align-items` left unnamed, or a `stretch` drawn,
        places it at the line's start (point 3). The list asks for the greatest size the
        formula gives, or zero, and for zero where it draws no item; where the part gives no
        size across, its line is that size (point 4). A formula that reads that size where
        the part gives none was refused when the component was read, so it gives none here
        (point 7)."""
        part = self.nodes[name].part
        raw = part.settings[CROSS_SIZE]
        where = f"parts.{name}.{part.operator}.{CROSS_SIZE}"
        if given is None:
            _, value, _ = self.pick(where, raw)
            if self.component.reads_across(part, value, self.chosen()):
                raise Fault()  # refused when the component was read
        count = len(self.nodes[name].items)
        given_each = [self.number(where, raw, at=(place, count)) for place in range(1, count + 1)]
        sizes = [max(each, 0.0) for each in given_each]
        asked = max([0.0, *given_each])
        line = given if given is not None else asked
        shift = {"center": 0.5, "end": 1.0}.get(self.setting(name, "align-items"), 0.0)
        return Arrangement(tuple((line - each) * shift for each in sizes), tuple(sizes), asked)

    def _item_shares(self, name: str, items: list[Instance]) -> list[float]:
        """The share each item of a list takes of its line: the one its list's weight gives
        the word it carries. A list with no weight, reported when the component was read,
        gives each item the same."""
        listed = self.nodes[name].part.spec["repeat"]
        declared = self.component.list_fields.get(listed)
        weight = declared.weight if declared is not None else None
        if weight is None or weight[1].shares is None:
            return [1.0] * len(items)
        field_name, each = weight
        return [each.shares[item.arranged.get(field_name, each.default)] for item in items]

    def item_frame(self, name: str, position: int) -> tuple[float, float, float, float]:
        """An item's frame within its list's part: x, y, width, height. A tie lies in its
        part's whole frame."""
        if self.component.ties(self.nodes[name].part) is not None:
            return 0.0, 0.0, self.get("part", name, "width"), self.get("part", name, "height")
        main, cross = self.get("main", name), self.get("cross", name)
        along = (main.offsets[position], main.sizes[position])
        across = (cross.offsets[position], cross.sizes[position])
        (x, width), (y, height) = (
            (along, across) if self.nodes[name].part.main == "width" else (across, along)
        )
        return x, y, width, height

    # -- ties (DEC-011)

    def children(self) -> list[Instance]:
        """The instances placed directly below this one: by its drawn parts, its items and
        its pages."""
        found: list[Instance] = []
        for node in self.nodes.values():
            if node.present:
                found.extend([node.child] if node.child else [])
                found.extend(node.items)
        return [*found, *self.pages]

    def below(self) -> Iterator[Instance]:
        """Every instance below this one, at any depth."""
        for child in self.children():
            yield child
            yield from child.below()

    def page(self) -> Instance | None:
        """The page this instance lies on: itself where it is one, else the nearest above;
        None where it lies on none."""
        at: Instance | None = self
        while at is not None and not at.is_page:
            at = at.parent
        return at

    def origin(self, above: Instance) -> tuple[float, float]:
        """This instance's origin in the frame of `above`, an instance above it. Raises
        `Fault`."""
        x = y = 0.0
        at = self
        while at is not above and at.parent is not None:
            parent, part = at.parent, at.part_name
            if parent.component.forms and part == parent.component.pages_field:
                dx = dy = 0.0  # a page lies at its top's origin
            else:
                dx, dy = parent.get("part", part, "x"), parent.get("part", part, "y")
                if at.is_item:
                    frame = parent.item_frame(part, at.position)
                    dx, dy = dx + frame[0], dy + frame[1]
            x, y, at = x + dx, y + dy, parent
        return x, y

    def find_ends(self) -> None:
        """Finds the two ends of each tie drawn at or below this instance, once every part
        is built: first those of the ties each instance below it draws, but its own ties,
        so that what a tie left out there holds counts toward no end here; then those of
        its own ties; then those of the ties below each tie it keeps. Each end is found
        among the instances below this one by the key path of what content gave it
        (`_tie_found`). A tie whose end is not found is left out, and takes no place among
        the ties drawn; `left_out` keeps it, with the ends it found. What lies below this
        instance's own ties still counts while their ends are found, since which of them
        are left out is what that finding decides."""
        for child in self.children():
            if child.tie is None:
                child.find_ends()
        drawn = [
            node
            for node in self.nodes.values()
            if node.present and self.component.ties(node.part) is not None
        ]
        if not drawn:
            return
        index = self.by_path()
        for node in drawn:
            kept = []
            for tie in node.items:
                (kept if self._tie_found(tie, index) else self.left_out).append(tie)
            for position, tie in enumerate(kept):
                tie.position = position
            node.items = kept
        for node in drawn:
            for tie in node.items:
                tie.find_ends()

    def by_path(self) -> dict[str, list[Instance]]:
        """The instances below this one by the key path in the content file of what content
        gave each; an instance no key of the content file gives is in none."""
        index: dict[str, list[Instance]] = {}
        for each in self.below():
            if each.content_path is not None:
                index.setdefault(each.content_path, []).append(each)
        return index

    def _tie_found(self, tie: Instance, index: Mapping[str, list[Instance]]) -> bool:
        """Whether both ends of `tie` are found, each kept in `tie.ends`, and the tie lies on
        one page with them (DEC-011 points 3 and 4). An end the check of the content
        refuses is left out unreported: one of another shape, whose path does not lead to
        an item the content holds, that names a tie, or two ends of which one names the
        other's item or leads through it. An end drawn other than once, a point its item
        does not expose, and a tie off its ends' page are reported in the content, at the
        tie."""
        fields = tie.tie.ends if tie.tie is not None else None
        if fields is None or tie.content_path is None:
            # A tie has no key path only where its list reached the pattern through a `use`
            # part, and such a part passes no list of ties on: `_build_use` reports it, as
            # `component-shape`, and builds no tie of it.
            return False
        named: dict[str, tuple[str, str | None]] = {}
        held: dict[str, str] = {}
        for which in ENDS:
            raw = tie.end_values.get(which)
            if not isinstance(raw, Mapping) or "item" not in raw or set(raw) - set(END_KEYS):
                return False
            point = raw.get("point")
            if point is not None and not names.is_name(point):
                return False
            reached = self._held(raw["item"], index)
            if reached is None:
                return False  # the content holds no such item, or it is a tie
            named[which], held[which] = (raw["item"], point), reached
        if through(named["start"][0], named["end"][0]):
            return False
        for which, field_name in zip(ENDS, fields, strict=True):
            (text, point), at = named[which], _join(tie.content_path, field_name)
            drawn = index.get(held[which], [])
            if len(drawn) != 1:
                self._end_lost(tie, at, text, len(drawn))
                continue
            item = drawn[0]
            part = _point_part(item, point) if point is not None else None
            if point is not None and part is None:
                if _pictured(item):
                    self._end_lost(tie, f"{at}.point", text, 1, point=point, item=item)
                continue  # a picture not found is reported where it is drawn
            place = (part, point) if part is not None and point is not None else None
            tie.ends[which] = TieEnd(item, place, f"{CONTENT}{at}")
        if len(tie.ends) != 2:
            return False
        page = tie.page()
        off = [end.item for end in tie.ends.values() if page is None or end.item.page() is not page]
        if off:
            on = f"on the page `{page.trace}`" if page is not None else "on no page"
            self.ctx.add(
                Finding(
                    "tie-page",
                    FAILS,
                    f"{tie.trace}: the tie lies {on}, and its end `{off[0].trace}` does not: a "
                    "tie is drawn only on one page with both its ends",
                    where=tie.content_path,
                    fix="tie items that lie on the tie's own page, or change the content's "
                    "options; or move the lock to versions that draw them there",
                )
            )
            return False
        return True

    def _held(self, text: Any, index: Mapping[str, list[Instance]]) -> str | None:
        """The key path in the content file of the item an end's key path `text` leads to,
        from this instance's own mapping, `index` holding the instances below it by their
        key paths (`by_path`). None where `text` is no key path or ends at no list's item,
        the content holds no such item, it is a tie, or a step names a key that no
        component on the way declares as a field. A mapping that no instance below draws
        is read by its keys alone. The check of the content walks a path by its own code
        (`checks._Fields._end_path`), and a test runs both on the same paths."""
        steps = key_path(text)
        if not steps or steps[-1][1] is None:
            return None
        mapping: Any = self.given
        path = self.content_path or ""
        reader: Instance | None = self
        tie = False
        for key, item_id in steps:
            if not isinstance(mapping, Mapping):
                return None
            if reader is not None and key not in reader.component.fields:
                return None
            value, path = mapping.get(key), _join(path, key)
            if item_id is None:
                mapping, tie = value, False
            elif not isinstance(value, list):
                return None
            else:
                entry = next(
                    (e for e in value if isinstance(e, Mapping) and e.get("id") == item_id), None
                )
                if entry is None:
                    return None
                listed = reader.component.list_fields.get(key) if reader is not None else None
                tie = listed is not None and listed.ends is not None
                mapping, path = entry, f"{path}[{item_id}]"
            drawn = index.get(path, [])
            reader = drawn[0] if drawn else None
        return None if tie else path

    def _end_lost(
        self,
        tie: Instance,
        where: str,
        text: str,
        count: int,
        *,
        point: str | None = None,
        item: Instance | None = None,
    ) -> None:
        """Reports an end that is not found: its item drawn other than once below this
        instance, or a point its item does not expose (DEC-011 points 4 and 8). It lies in
        the content, at the tie, and names both mends: the content and the lock."""
        if point is not None and item is not None:
            code = "end-point"
            what = f"names the point `{point}`, which `{item.component.use}` does not expose"
        else:
            code = "end-not-found"
            drawn = "nowhere" if count == 0 else f"{count} times"
            what = f"is drawn {drawn} below `{self.trace}`, and an end is found only once"
        self.ctx.add(
            Finding(
                code,
                FAILS,
                f"{tie.trace}: the end `{text}` {what}",
                where=where,
                fix="name an item drawn once on the tie's page, or change the content's "
                "options; or move the lock to versions under which the end is found",
            )
        )

    def _end_frame(self, which: str) -> tuple[float, float, float, float]:
        """The frame of one of this tie's ends in its own frame: the element drawn for the
        end's item, or the point the end names, of no size. Computed from the cells it
        reads, so a loop through it is refused (DEC-011 point 4). Raises `Fault`."""
        end, pattern = self.ends.get(which), self.parent
        if end is None or pattern is None:
            raise Fault()
        x, y = end.item.origin(pattern)
        if end.point is not None:
            part, point = end.point
            try:
                px, py = end.item._point(part, point)
            except _Missing as missing:
                raise self._fail("missing-exposed", f"{self.trace}: {missing}") from missing
            x += end.item.get("part", part, "x") + px
            y += end.item.get("part", part, "y") + py
            width = height = 0.0
        else:
            width, height = end.item.get("size", "width"), end.item.get("size", "height")
        dx, dy = (pattern.get("part", self.part_name, axis) for axis in ("x", "y"))
        return x - dx, y - dy, width, height

    def _anchors(self) -> Meetings:
        """Where each tie this instance draws meets each of its ends, in this instance's
        frame, by the tie and the end, and how each tie of a group drawn as declared runs
        along its trunk: the connector tool's (DEC-005 point 2, DEC-043). A tie leaves an
        end's frame on the side that faces its other end: across, where the two frames lie
        further apart across than down, else down. The ends that meet one side of one item
        spread evenly along it (`_meet`), and a tie ends at a point an end names. A tie whose
        ends cannot be computed has no anchors, and its finding is recorded. Where a part
        declares a trunk end, its ties that meet one side of an item there form a group
        where they may (`_groups`), and the groups are judged together, in rounds
        (`_judged`)."""
        frames: dict[Instance, dict[str, Frame]] = {}
        for node in self.nodes.values():
            if node.present and self.component.ties(node.part) is not None:
                for tie in node.items:
                    ends = self.ctx.attempt(lambda t=tie: _shifted(self, t), None)
                    if ends is not None:
                        frames[tie] = ends
        groups = self._groups(frames)
        if not groups:
            return Meetings(self._meet(frames, []))
        self._judging = True
        try:
            return self._judged(frames, groups)
        finally:
            self._judging = False

    def _meet(
        self, frames: Mapping[Instance, Mapping[str, Frame]], groups: Sequence[_Group]
    ) -> dict[tuple[int, str], Anchor]:
        """Where each tie of `frames` meets each of its ends, with `groups` drawn as declared.
        The ends that meet one side of one item spread evenly along it, ordered by where
        their other ends' centres lie along it, then by the ties' order (DEC-005 point 2). A
        group counts as one end among them, placed by the middle of the range its ties'
        other ends' centres cover, then by its first tie, and each of its ties meets the side
        at that one point (DEC-043 point 2)."""
        grouped = {(id(tie), group.which): group for group in groups for tie in group.ties}
        order: dict[int, int] = {}
        reached: dict[int, list[float]] = {}
        anchors: dict[tuple[int, str], Anchor] = {}
        sides: dict[tuple[int, str], list[tuple[float, int, list[tuple[Instance, str]]]]] = {}
        for place, (tie, ends) in enumerate(frames.items()):
            order[id(tie)] = place
            across = _across(ends["start"], ends["end"])
            for which, other in zip(ENDS, reversed(ENDS), strict=True):
                if tie.ends[which].point is not None:
                    anchors[(id(tie), which)] = Anchor(*ends[which][:2], None)
                    continue
                side = _side(ends[which], ends[other], across)
                ox, oy, ow, oh = ends[other]
                along = oy + oh / 2 if side in ("left", "right") else ox + ow / 2
                group = grouped.get((id(tie), which))
                if group is not None:
                    reached.setdefault(id(group), []).append(along)
                    continue
                key = (id(tie.ends[which].item), side)
                sides.setdefault(key, []).append((along, place, [(tie, which)]))
        for group in groups:
            alongs = reached[id(group)]
            middle = (min(alongs) + max(alongs)) / 2
            meeting = [(tie, group.which) for tie in group.ties]
            sides.setdefault(group.key, []).append((middle, order[id(group.ties[0])], meeting))
        for (_, side), members in sides.items():
            members.sort(key=lambda member: (member[0], member[1]))
            for place, (_, _, meeting) in enumerate(members, start=1):
                tie, which = meeting[0]
                x, y, width, height = frames[tie][which]
                share = place / (len(members) + 1)
                if side in ("left", "right"):
                    at = (x if side == "left" else x + width, y + height * share)
                else:
                    at = (x + width * share, y if side == "top" else y + height)
                for each, end in meeting:
                    anchors[(id(each), end)] = Anchor(at[0], at[1], side)
        return anchors

    def _groups(self, frames: Mapping[Instance, Mapping[str, Frame]]) -> list[_Group]:
        """The groups of ties that may share a trunk (DEC-043 point 2): for each part that
        declares a trunk end, the ties of its list that meet one side of one item there, two
        or more, where none reads a line's frame or own stretch, all draw alike and each
        draws with corners. A tie whose trunk end names a point meets no side. Where the ties
        of one side form no group, each meets the side at a point of its own, and the fact
        is stated, unless all of them are straight and alike (`_ungrouped`)."""
        found: list[_Group] = []
        for name, node in self.nodes.items():
            which = self.component.trunks.get(name)
            if which is None or not node.present:
                continue
            other = ENDS[1 - ENDS.index(which)]
            sides: dict[tuple[int, str], list[Instance]] = {}
            for tie in node.items:
                ends = frames.get(tie)
                if ends is None or tie.ends[which].point is not None:
                    continue
                side = _side(ends[which], ends[other], _across(ends["start"], ends["end"]))
                sides.setdefault((id(tie.ends[which].item), side), []).append(tie)
            for key, ties in sides.items():
                if len(ties) < 2:
                    continue
                forms, why = _ungrouped(ties)
                if forms:
                    found.append(_Group(name, which, key, ties))
                elif why is not None:
                    self._state(TRUNK_UNGROUPED, ties, which, key[1], why)
        return found

    def _judged(
        self, frames: Mapping[Instance, Mapping[str, Frame]], groups: list[_Group]
    ) -> Meetings:
        """The meetings with each group drawn as declared that can be drawn clear, and every
        other group spread, judged together, in rounds (DEC-043 point 5). Each round meets
        the ends with the groups still standing and lays each group's trunk and branches
        (`_lay`). Where a group has no room or a branch's middle leg is too short, its routes
        cannot be drawn, so each such group is drawn spread and the next round begins.
        Otherwise the round finds each group two of whose ties cross or that adds a crossing
        (`_crossed`), and each a part of whose ties placed by the measures does not fit
        (`_unfit`). Each group found is drawn spread, its fact stated, and judged no more,
        and the next round judges the rest anew, until a round finds none. The spread
        routes, every group spread, are the same in every round."""
        lines = {id(tie): tie._line() for tie in frames}
        spread = self._meet(frames, [])
        spread_routes = {id(tie): self._held_routes(tie, spread, None) for tie in frames}
        standing = list(groups)
        while True:
            anchors = self._meet(frames, standing)
            branchings: dict[int, Branching] = {}
            failed: dict[int, _Unclear] = {}
            for group in standing:
                laid = self._lay(group, anchors, lines)
                if isinstance(laid, _Unclear):
                    failed[id(group)] = laid
                else:
                    branchings.update(laid)
            if not failed:
                routes = {
                    id(tie): self._held_routes(tie, anchors, branchings.get(id(tie)))
                    for tie in frames
                }
                declared = _Declared(anchors, branchings, routes, spread_routes, lines)
                self._crossed(declared, standing, failed)
                for group in standing:
                    unfit = None if id(group) in failed else self._unfit(group, anchors, branchings)
                    if unfit is not None:
                        failed[id(group)] = unfit
            if not failed:
                break
            for group in standing:
                if id(group) in failed:
                    side = group.key[1]
                    self._state(TRUNK_SPREAD, group.ties, group.which, side, failed[id(group)])
            standing = [group for group in standing if id(group) not in failed]
        mates = {
            id(tie): tuple(other for other in group.ties if other is not tie)
            for group in standing
            for tie in group.ties
        }
        return Meetings(anchors, branchings, mates)

    def _lay(
        self,
        group: _Group,
        anchors: Mapping[tuple[int, str], Anchor],
        lines: Mapping[int, _Line | None],
    ) -> dict[int, Branching] | _Unclear:
        """How the ties of a group run from its point (DEC-043 points 2 and 3), by the tie:
        the one that reaches least far, the first in the ties' order where two reach as far,
        is the trunk, and runs as any connector with corners does; each other is a branch,
        which leaves the trunk's first leg at its junction (`trunks.junctions`), the
        farthest-reaching nearest the item. Why the group cannot be drawn clear instead,
        where it has no room or a branch's middle leg is shorter than the least leg."""
        which = group.which
        other = ENDS[1 - ENDS.index(which)]
        point = anchors[(id(group.ties[0]), which)]
        way = WAYS[group.key[1]]
        across = group.key[1] in ("left", "right")
        order = {id(tie): place for place, tie in enumerate(group.ties)}

        def reach(tie: Instance) -> float:
            far = anchors[(id(tie), other)]
            return abs(far.y - point.y) if across else abs(far.x - point.x)

        trunk = min(group.ties, key=lambda tie: (reach(tie), order[id(tie)]))
        branches = sorted(
            (tie for tie in group.ties if tie is not trunk),
            key=lambda tie: (-reach(tie), order[id(tie)]),
        )
        drawn = [line for line in (lines[id(tie)] for tie in group.ties) if line is not None]
        radius = max(line.radius for line in drawn)
        stroke = max(line.width for line in drawn)
        least_leg, least_gap = max(2 * radius, 2 * stroke), max(radius, 2 * stroke)
        head = max(line.heads[which] for line in drawn)
        ends = anchors[(id(trunk), "start")], anchors[(id(trunk), "end")]
        course = _connector(*ends, (0.0, 0.0), True, None)
        first = (course if which == "start" else course[::-1])[1]
        leg = (first[0] - point.x) * way[0] + (first[1] - point.y) * way[1]
        limits = []
        for tie in branches:
            far, line = anchors[(id(tie), other)], lines[id(tie)]
            reaches = (far.x - point.x) * way[0] + (far.y - point.y) * way[1]
            limits.append(reaches - least_leg - (line.heads[other] if line is not None else 0.0))
        places = trunks.junctions(head + least_leg, leg - least_gap, least_gap, limits, leg)
        mend = "move the items the ties join, in the content, so the branches have room"
        if places is None:
            count = f"{len(branches)} branch{'es' if len(branches) > 1 else ''}"
            return _Unclear(
                f"its trunk's first leg, {_said(leg)} px long, has no room for {count} to "
                f"leave it, each with legs of at least {_said(least_leg)} px beside its turns "
                f"and {_said(least_gap)} px from the next",
                mend,
            )
        for tie in branches:
            if reach(tie) < least_leg - trunks.EXACT:
                return _Unclear(
                    f"the branch `{tie.trace}` would run a middle leg {_said(reach(tie))} px "
                    f"long, shorter than its least leg, {_said(least_leg)} px",
                    mend,
                )
        found: dict[int, Branching] = {}
        start = (point.x, point.y)
        for tie, place in zip(branches, places, strict=True):
            junction = (point.x + way[0] * place, point.y + way[1] * place)
            found[id(tie)] = Branching(which, start, junction, branch=True)
        last = (point.x + way[0] * places[-1], point.y + way[1] * places[-1])
        found[id(trunk)] = Branching(which, start, last, branch=False)
        return found

    def _held_routes(
        self,
        tie: Instance,
        anchors: Mapping[tuple[int, str], Anchor],
        branching: Branching | None,
    ) -> list[list[Point]]:
        """The routes a tie's connector parts draw, each route once, as the scene would hold
        them, in the tie's frame, then moved into this instance's frame; none where its ends
        have no anchors."""
        start, end = anchors.get((id(tie), "start")), anchors.get((id(tie), "end"))
        if start is None or end is None:
            return []
        dx, dy = (self.get("part", tie.part_name, axis) for axis in ("x", "y"))
        routes: list[list[Point]] = []
        for name in tie.connectors():
            route = trunks.held_route(tie.course(name, start, end, (dx, dy), branching))
            moved = [(x + dx, y + dy) for x, y in route]
            if moved not in routes:
                routes.append(moved)
        return routes

    def _crossed(
        self, declared: _Declared, standing: Sequence[_Group], failed: dict[int, _Unclear]
    ) -> None:
        """Adds to `failed` each standing group two of whose ties cross, and each that adds a
        crossing (DEC-043 point 5), judged between every two ties of every list this
        instance draws. Two ties of one group cross where they meet past the stretch they
        share, but at the junction where one leaves the other (`_shared_meetings`). Any other
        two that meet in the declared routes add their crossing where the spread routes have
        them meet nowhere, meet fewer times, or only pass across where the declared routes
        have them run side by side. It is added by each group on a side either of the two
        meets."""
        group_of = {id(tie): group for group in standing for tie in group.ties}
        on_side: dict[tuple[int, str], list[_Group]] = {}
        for group in standing:
            on_side.setdefault(group.key, []).append(group)
        mend = "move the items the ties join, in the content, so no tie crosses another"
        ties = [tie for tie in self._drawn_ties() if declared.routes.get(id(tie))]
        for first, second in itertools.combinations(ties, 2):
            ours, theirs = declared.routes[id(first)], declared.routes[id(second)]
            gap = max(
                _least_gap(declared.lines[id(first)], ours),
                _least_gap(declared.lines[id(second)], theirs),
            )
            named = f"`{first.trace}` and `{second.trace}`"
            group = group_of.get(id(first))
            if group is not None and group is group_of.get(id(second)):
                if sum(self._shared_meetings(first, second, declared, gap)):
                    failed.setdefault(id(group), _Unclear(f"its ties {named} would cross", mend))
                continue
            meet = trunks.meetings(ours, theirs, gap, trunks.common_ends(ours, theirs))
            if not sum(meet):
                continue
            before = declared.spread[id(first)], declared.spread[id(second)]
            was = trunks.meetings(*before, gap, trunks.common_ends(*before))
            if sum(was) >= sum(meet) and (was[1] or not meet[1]):
                continue
            unclear = _Unclear(f"it would add a crossing of the ties {named}", mend)
            for tie in (first, second):
                for which in ENDS:
                    anchor = declared.anchors.get((id(tie), which))
                    if anchor is not None and anchor.side is not None:
                        key = (id(tie.ends[which].item), anchor.side)
                        for each in on_side.get(key, []):
                            failed.setdefault(id(each), unclear)

    def _drawn_ties(self) -> list[Instance]:
        """Every tie this instance draws, in the ties' order."""
        return [
            tie
            for node in self.nodes.values()
            if node.present and self.component.ties(node.part) is not None
            for tie in node.items
        ]

    def _shared_meetings(
        self, first: Instance, second: Instance, declared: _Declared, gap: float
    ) -> tuple[int, int]:
        """How often two ties of one group meet past the stretch they share, from the group's
        point to where the first of them leaves the trunk's first leg: that stretch, and the
        junction where one leaves the other, are no crossing (DEC-043 point 5)."""
        one, other = declared.branchings[id(first)], declared.branchings[id(second)]
        dx, dy = (self.get("part", first.part_name, axis) for axis in ("x", "y"))

        def held(point: Point) -> Point:
            return trunks.held(point[0] - dx) + dx, trunks.held(point[1] - dy) + dy

        start = held(one.point)
        leaves = min(
            held(one.leaves),
            held(other.leaves),
            key=lambda at: math.hypot(at[0] - start[0], at[1] - start[1]),
        )
        by = math.hypot(leaves[0] - start[0], leaves[1] - start[1])
        from_start = one.which == "start"
        ours = [trunks.trimmed(route, by, from_start) for route in declared.routes[id(first)]]
        theirs = [trunks.trimmed(route, by, from_start) for route in declared.routes[id(second)]]
        return trunks.meetings(ours, theirs, gap, (leaves, *trunks.common_ends(ours, theirs)))

    def _unfit(
        self,
        group: _Group,
        anchors: Mapping[tuple[int, str], Anchor],
        branchings: Mapping[int, Branching],
    ) -> _Unclear | None:
        """Why a part that a tie of the group places by the measures, centred halfway along
        its line's own stretch, does not fit there in this round (DEC-043 point 6): any part
        of its frame lies on the stretch its tie shares, or its centre on the line of another
        tie of the group. The parts' frames are computed aside, from the round's routes
        (`Instance.parts_in`), and move nothing. None where every such part fits."""
        dx, dy = (self.get("part", group.ties[0].part_name, axis) for axis in ("x", "y"))
        rounds: dict[int, _Round] = {}
        for tie in group.ties:
            start, end = anchors[(id(tie), "start")], anchors[(id(tie), "end")]
            branching = branchings[id(tie)]
            courses = {
                name: tie.course(name, start, end, (dx, dy), branching) for name in tie.connectors()
            }
            rounds[id(tie)] = _Round(courses, branching)
        with self._aside():
            drawn = {id(tie): tie.parts_in(rounds[id(tie)]) for tie in group.ties}
        for tie in group.ties:
            mates = [mate for mate in group.ties if mate is not tie]
            others = [
                _Other(mate.trace, rounds[id(mate)].held((dx, dy)).every(), _width(mate._line()))
                for mate in mates
            ]
            held = rounds[id(tie)].held((dx, dy))
            for name, frame in drawn[id(tie)].items():
                if not held.by_measures(frame):
                    continue
                same = [drawn[id(mate)].get(name) for mate in mates]
                why = _misplaced(frame, held, others, same)
                if why is not None:
                    use = tie.component.use
                    return _Unclear(
                        f"the part `{name}` of `{tie.trace}`, which `{use}` places halfway along "
                        f"its line's own stretch, does not fit there: it {why}",
                        f"give the part `{name}` of `{use}` room on the stretch its tie alone "
                        "runs, or move the items the ties join, in the content",
                    )
        return None

    @contextlib.contextmanager
    def _aside(self) -> Iterator[None]:
        """Computes cells aside, while a group is judged: every cell computed meanwhile, in
        this instance, below it or above it, is forgotten after, with every finding and loop
        it met, so a round moves nothing (DEC-043 point 6). A cell is computed again where it
        is next read, and records its finding then. A request for this instance's ties'
        meetings meanwhile fails (`_judging`)."""
        ctx = self.ctx
        begun: list[tuple[Instance, tuple[str, ...]]] = []
        state = ctx.active, ctx.stack, ctx.findings, ctx._seen, ctx.aside
        ctx.active, ctx.stack, ctx.findings, ctx._seen = set(), [], [], set(ctx._seen)
        ctx.aside = begun
        try:
            yield
        finally:
            for each, cell in begun:
                each.cells.pop(cell, None)
            ctx.active, ctx.stack, ctx.findings, ctx._seen, ctx.aside = state

    def _state(
        self, code: str, ties: Sequence[Instance], which: str, side: str, why: _Unclear
    ) -> None:
        """States, as a fact, a group drawn spread, or ties that meet one side of an item at
        their trunk end and form no group, and why (DEC-043 point 7). It lies in the content,
        at the first of the ties in the ties' order, and names what would let them share a
        trunk."""
        first = ties[0]
        declared = first.tie
        field_name = declared.ends[ENDS.index(which)] if declared and declared.ends else which
        named = ", ".join(f"`{tie.trace}`" for tie in ties)
        what = (
            "are drawn spread along it, sharing no trunk"
            if code == TRUNK_SPREAD
            else "form no group, so share no trunk"
        )
        message = (
            f"{first.trace}: the ties {named} meet the {side} side of "
            f"`{first.ends[which].item.trace}` at their end `{field_name}`, and {what}: "
            f"{why.said}"
        )
        where = first.content_path if first.content_path is not None else first.trace
        self.ctx.add(Finding(code, STATED, message, where=where, fix=f"to share one, {why.mend}"))

    def _route(self, name: str) -> list[tuple[float, float]]:
        """The points of the connector the line part `name` draws, in this tie's frame, from
        its start to its end: straight, or with corners, leaving and meeting each end
        square to its side, never around anything (DEC-005 point 2), a branch's off its
        trunk (DEC-043 point 2). While its group is judged, the round's (`parts_in`).
        Raises `Fault`."""
        if self._round is not None:
            return list(self._round.routes[name])
        pattern = self.parent
        if pattern is None or self.tie is None:
            raise Fault()
        found = pattern.get("anchors", "")
        start, end = (found.anchors.get((id(self), which)) for which in ENDS)
        if start is None or end is None:
            raise Fault()  # recorded where its ends were computed
        shift = (pattern.get("part", self.part_name, "x"), pattern.get("part", self.part_name, "y"))
        return self.course(name, start, end, shift, found.branchings.get(id(self)))

    def course(
        self,
        name: str,
        start: Anchor,
        end: Anchor,
        shift: tuple[float, float],
        branching: Branching | None,
    ) -> list[Point]:
        """The route of this tie's connector part `name` between two anchors, in its
        pattern's frame less `shift`: straight, or with corners, as its `connect` says, a
        branch's off its trunk where `branching` makes it one (`_connector`)."""
        spec = self.nodes[name].part.spec
        corners = self.word(f"parts.{name}.connect", spec["connect"], "straight") != "straight"
        return _connector(start, end, shift, corners, branching if corners else None)

    def connectors(self) -> list[str]:
        """The connector parts this tie draws, in its component's order."""
        return [name for name, node in self.nodes.items() if node.present and _connects(node)]

    def straight(self) -> list[str]:
        """The connector parts this tie draws straight."""
        return [
            name
            for name in self.connectors()
            if self.word(f"parts.{name}.connect", self.nodes[name].part.spec["connect"], "straight")
            == "straight"
        ]

    def _line(self) -> _Line | None:
        """What this tie's connector parts draw, as the junctions read it (DEC-043 points 2
        and 3): the greatest radius and stroke width among them, and at each end the longest
        arrowhead, `trunks.HEAD` stroke widths long. None where a radius or a stroke width
        reads a line's frame or own stretch (`line_read`), which no group reads."""
        if self.line_read() is not None:
            return None
        radius, width, heads = 0.0, 0.0, dict.fromkeys(ENDS, 0.0)
        for name in self.connectors():
            props = self.nodes[name].part.props
            stroke = self._length(name, "stroke-width", 1.0)
            radius, width = max(radius, self._length(name, "rx", 0.0)), max(width, stroke)
            for which, marker in zip(ENDS, MARKERS, strict=True):
                where = f"parts.{name}.line.{marker}"
                if marker in props and self.word(where, props[marker], "none") == "arrow":
                    heads[which] = max(heads[which], trunks.HEAD * stroke)
        return _Line(radius, width, heads)

    def _length(self, name: str, prop: str, default: float) -> float:
        """A length a connector part gives, as the scene holds it; `default`, as a renderer
        draws it, where it gives none."""
        props = self.nodes[name].part.props
        if prop not in props:
            return default
        where = f"parts.{name}.line.{prop}"
        return trunks.held(self.ctx.attempt(lambda: self.number(where, props[prop]), 0.0))

    def line_read(self) -> tuple[str, str] | None:
        """The key path and the text of a formula that reads the frame or the own stretch of
        a line the connector tool draws, which a connector part of this tie reads in its
        radius or its stroke width, directly, through a named value, or through another
        part's place or size, as its formulas show (DEC-043 point 2); None where none does.
        An arrowhead is a word, which reads no line."""
        for name in self.connectors():
            props = self.nodes[name].part.props
            for prop in LENGTHS:
                if prop in props:
                    found = self._reads_line(f"parts.{name}.line.{prop}", props[prop], set())
                    if found is not None:
                        return found
        return None

    def _reads_line(self, where: str, raw: Any, seen: set[str]) -> tuple[str, str] | None:
        chosen, value, _ = self.pick(where, raw)
        formula = self.component.formulas.get(chosen)
        if chosen in seen or formula is None:
            return None
        seen.add(chosen)
        for ref in formula.references():
            found = None
            if isinstance(ref, fm.Value) and ref.name in self.component.values:
                found = self._reads_line(
                    f"values.{ref.name}", self.component.values[ref.name], seen
                )
            elif isinstance(ref, fm.Path) and ref.option is None and ref.steps:
                node = self.nodes.get(ref.steps[0].name)
                if node is not None and _connects(node):
                    return chosen, str(value)
                if node is not None and len(ref.steps) == 1:
                    for key in GEOMETRY:
                        given = node.gives(key) if key in PART_KEYS[node.part.kind] else None
                        if found is None and given is not None:
                            found = self._reads_line(*given, seen)
            if found is not None:
                return found
        return None

    def look(self) -> dict[str, Any]:
        """How this tie draws, as ties that draw alike share it (DEC-043 point 2), by what
        it is: its component, its options and its state; its connector parts' stroke widths
        and arrowheads; and each part's paints, as the scene holds them, a role or a step of
        an order. Read only where no radius or stroke width reads a line's frame."""
        paints: dict[str, str | None] = {}
        for name, node in self.nodes.items():
            if node.present and node.part.kind in PAINTED:
                for prop in ("fill", "stroke"):
                    paint = self.ctx.attempt(lambda n=name, p=prop: self.paint(n, p), (None, ""))
                    paints[f"{name}.{prop}"] = paint[0]
        connectors = self.connectors()
        arrowheads = [
            [
                self.word(
                    f"parts.{name}.line.{marker}", self.nodes[name].part.props.get(marker), "none"
                )
                for marker in MARKERS
            ]
            for name in connectors
        ]
        return {
            "component": self.component.use,
            "options": sorted(self.options.items()),
            "state": self.given.get("state"),
            "stroke width": [self._length(name, "stroke-width", 1.0) for name in connectors],
            "arrowheads": arrowheads,
            "paints": paints,
        }

    def parts_in(self, overlay: _Round) -> dict[str, Frame]:
        """The frame of each part but its connectors that this tie draws, in its own frame,
        with its routes and its line's own stretch the round's, `overlay` (DEC-043 point 6).
        Its pattern computes them aside (`_aside`). A part whose frame cannot be computed,
        or has no area, is left out."""
        self._round = overlay
        try:
            found = {
                name: self._frame(name) for name, node in self.nodes.items() if not _connects(node)
            }
        finally:
            self._round = None
        return {name: frame for name, frame in found.items() if frame is not None}

    def _frame(self, name: str) -> Frame | None:
        """A drawn part's frame, in this instance's frame; None where it is not drawn, cannot
        be computed or has no area."""
        node = self.nodes[name]
        if not node.present:
            return None
        try:
            x, y, width, height = (self.get("part", name, key) for key in FRAME)
        except Fault:
            return None
        return (x, y, width, height) if width > TOLERANCE and height > TOLERANCE else None

    def _own_shift(self, name: str) -> tuple[float, float]:
        """How far the point halfway along the own stretch of the line `name` lies from the
        centre of its frame, across and down (DEC-043 point 6): none where the line shares no
        stretch, as a line that is no tie's connector, or a tie's in no group drawn as
        declared, so `own-center` and `own-middle` read what `center` and `middle` read.
        Raises `Fault`."""
        node, pattern = self.nodes[name], self.parent
        if not _connects(node) or self.tie is None or pattern is None:
            return 0.0, 0.0
        if self._round is not None:
            branching: Branching | None = self._round.branching
        else:
            branching = pattern.get("anchors", "").branchings.get(id(self))
        if branching is None:
            return 0.0, 0.0
        shift = (pattern.get("part", self.part_name, "x"), pattern.get("part", self.part_name, "y"))
        x, y = _Round({name: self.get("route", name)}, branching).held(shift).own(name)
        width, height = (self.get("part", name, size) for size in ("width", "height"))
        centre = (
            self.get("part", name, "x") + 0.5 * width,
            self.get("part", name, "y") + 0.5 * height,
        )
        return x - centre[0], y - centre[1]

    def shares_trunk(self) -> bool:
        """Whether this is a tie of a group drawn on a shared trunk (DEC-043 point 5). Raises
        `Fault`."""
        pattern = self.parent
        meetings = pattern.cells.get(("anchors", "")) if pattern is not None else None
        return isinstance(meetings, Meetings) and id(self) in meetings.branchings

    def shared_parts(self) -> list[tuple[str, str]]:
        """Each part but its connectors that this tie's component places otherwise than by
        the measures, and that stands where DEC-043 point 6 bars it, its group drawn as
        declared: on the stretch its tie shares, or centred on another tie's line, by its
        name, with why. None where the tie shares no trunk, or its ties' meetings were never
        computed. Raises `Fault`."""
        pattern = self.parent
        meetings = pattern.cells.get(("anchors", "")) if pattern is not None else None
        if pattern is None or not isinstance(meetings, Meetings):
            return []
        branching = meetings.branchings.get(id(self))
        if branching is None:
            return []
        shift = (pattern.get("part", self.part_name, "x"), pattern.get("part", self.part_name, "y"))
        routes = {name: self.get("route", name) for name in self.connectors()}
        held = _Round(routes, branching).held(shift)
        mates = meetings.mates.get(id(self), ())
        others = [
            _Other(
                mate.trace,
                [trunks.held_route(mate.get("route", name)) for name in mate.connectors()],
                _width(mate._line()),
            )
            for mate in mates
        ]
        found = []
        for name, node in self.nodes.items():
            frame = None if _connects(node) else self._frame(name)
            if frame is None or held.by_measures(frame):
                continue
            same = [mate._frame(name) if name in mate.nodes else None for mate in mates]
            why = _misplaced(frame, held, others, same)
            if why is not None:
                found.append((name, why))
        return found

    def report_shared_parts(self) -> None:
        """Reports each part `shared_parts` finds, in this tie's component, once in each
        scene for each version of it, naming the first tie that shows it (DEC-043 point
        7)."""
        for name, why in self.ctx.attempt(self.shared_parts, []):
            key = (self.component.use, self.library, name)
            if key in self.ctx.trunk_parts:
                continue
            self.ctx.trunk_parts.add(key)
            self.ctx.report(
                TRUNK_PART,
                f"{self.trace}/{name}: `{self.component.use}` places its part `{name}` otherwise "
                f"than halfway along its line's own stretch, and where its tie shares a trunk, "
                f"it {why}: place it by its line's `own-center` and `own-middle`, which the "
                "engine keeps clear, or off the stretch its tie shares",
                where=f"parts.{name}",
                use=self.component.use,
            )

    def attached(self, name: str) -> dict[str, dict[str, str]]:
        """Which element each end of this tie's connector meets, and where: the trace id of
        the element drawn for its item, with the side it meets, or the point it ends at.
        A hint for a medium with connectors of its own (DEC-005 point 5). Raises
        `Fault`."""
        pattern = self.parent
        if pattern is None:
            raise Fault()
        found = pattern.get("anchors", "").anchors
        out = {}
        for which in ENDS:
            end, anchor = self.ends[which], found.get((id(self), which))
            if end.point is not None:
                out[which] = {"id": f"{end.item.trace}/{end.point[0]}", "point": end.point[1]}
            elif anchor is not None and anchor.side is not None:
                out[which] = {"id": end.item.trace, "side": anchor.side}
        return out

    # -- reading the frames below

    def measure(self, path: fm.Path) -> float:
        """A path's measure in this instance's frame. Raises `_Missing` and `Fault`."""
        if path.measure in fm.OWN_MEASURES:
            return self._own_measure(path)
        if path.option in ENDS and self.component.takes_ends:
            if self.tie is None:
                raise _Missing(f"it is given no `{{{path.option}}}`, since it is drawn as no tie")
            x, y, width, height = self.get("end", path.option)
            frame = {"x": x, "y": y, "width": width, "height": height}
            if path.measure in frame:
                return frame[path.measure]
            if path.measure in ("right", "bottom"):
                return x + width if path.measure == "right" else y + height
            return x + width / 2 if path.measure == "center" else y + height / 2
        steps = list(path.steps)
        if path.option:
            steps = self._option_steps(path.option) + steps
        axis = "x" if path.measure in ("x", "width", "right", "center") else "y"
        if path.measure in ("width", "height"):
            return self._extent(steps, axis)
        place = self._position(steps, axis)
        if path.measure in ("x", "y"):
            return place
        share = 1.0 if path.measure in ("right", "bottom") else 0.5
        return place + share * self._extent(steps, axis)

    def _own_measure(self, path: fm.Path) -> float:
        """`own-center` or `own-middle` of a line: the point halfway along the stretch of its
        route that it alone runs (DEC-043 point 6). Of a line that shares no stretch, which
        is every line but a tie's connector in a group drawn as declared, what `center` and
        `middle` read. Of what is no line, refused, as a reference it may not reach: one the
        component alone shows was refused when it was read (`Component._no_line`). Raises
        `_Missing` and `Fault`."""
        measure = fm.OWN_MEASURES[path.measure]
        base = self.measure(fm.Path(path.option, path.steps, measure))
        steps = (self._option_steps(path.option) if path.option else []) + list(path.steps)
        kind = self._kind_of(steps)
        if kind is not None and kind != "line":
            message = (
                f"{self.trace}: {self.component.use} reads `{path}`: `{path.measure}` is a "
                f"measure of a line, and it reaches a {kind}"
            )
            raise self._fail("formula-reach", message)
        if len(steps) != 1:
            return base
        across, down = self._own_shift(steps[0].name)
        return base + (across if measure == "center" else down)

    def _kind_of(self, steps: Sequence[fm.Step]) -> str | None:
        """The kind of what a path's steps reach: a part's, `item` for an item of a list,
        `point` for a picture's exposed point; None where nothing is drawn there. Raises
        `_Missing`."""
        first, rest = steps[0], list(steps[1:])
        node = self.nodes[first.name]
        if node.part.kind == "repeat" and first.item is not None:
            if not rest:
                return "item"
            return node.items[self._item(node, first)]._exposed_kind(rest)
        if not rest:
            return node.part.kind
        if not node.present:
            return None
        if node.child is not None:
            return node.child._exposed_kind(rest)
        return "point"

    def _exposed_kind(self, steps: Sequence[fm.Step]) -> str | None:
        _, point = self._exposer(list(steps))
        return "point" if point is not None else self._kind_of(steps)

    def _option_steps(self, name: str) -> list[fm.Step]:
        chosen = self.options.get(name)
        if chosen is None:
            raise Fault()  # recorded when the content was read
        option = self.component.options[name]
        steps = [fm.Step(self.component.repeats_over[option.items or ""], chosen["item"], True)]
        return [*steps, fm.Step(chosen["point"])] if option.point else steps

    def _item(self, node: Node, step: fm.Step) -> int:
        items = node.items
        if items and not step.by_id and step.item in ("first", "last"):
            return 0 if step.item == "first" else len(items) - 1
        for position, item in enumerate(items):
            if step.by_id and item.given.get("id") == step.item:
                return position
        raise _Missing(f"the list `{step.name}` draws no item {step}")

    def _position(self, steps: list[fm.Step], axis: str) -> float:
        first, rest = steps[0], steps[1:]
        node = self.nodes[first.name]
        base = self.get("part", first.name, axis)
        if node.part.kind == "repeat" and first.item is not None:
            position = self._item(node, first)
            x, y, _, _ = self.item_frame(first.name, position)
            inner = node.items[position]._exposed_position(rest, axis) if rest else 0.0
            return base + (x if axis == "x" else y) + inner
        if not rest or not node.present:
            return base
        if node.child is not None:
            return base + node.child._exposed_position(rest, axis)
        return base + self._point(first.name, rest[0].name)[0 if axis == "x" else 1]

    def _extent(self, steps: list[fm.Step], axis: str) -> float:
        first, rest = steps[0], steps[1:]
        node = self.nodes[first.name]
        size = "width" if axis == "x" else "height"
        if node.part.kind == "repeat" and first.item is not None:
            item = node.items[self._item(node, first)]
            return item._exposed_extent(rest, axis) if rest else item.get("size", size)
        if not rest:
            return self.get("part", first.name, size)
        if not node.present:
            return 0.0
        if node.child is not None:
            return node.child._exposed_extent(rest, axis)
        self._point(first.name, rest[0].name)
        return 0.0

    def _exposer(self, steps: list[fm.Step]) -> tuple[str, str | None]:
        """What an exposed name reaches: a part, or an exposed image part and its point."""
        step = steps[0]
        if step.name in self.component.exposes:
            return step.name, None
        for name in self.component.exposes:
            node = self.nodes.get(name)
            picture = node.picture if node and node.part.kind == "image" else None
            if picture and step.name in picture.points and step.item is None and len(steps) == 1:
                return name, step.name
        raise _Missing(f"{self.component.use} exposes no part or point `{step}`")

    def _exposed_position(self, steps: list[fm.Step], axis: str) -> float:
        name, point = self._exposer(steps)
        if point is None:
            return self._position(steps, axis)
        return self.get("part", name, axis) + self._point(name, point)[0 if axis == "x" else 1]

    def _exposed_extent(self, steps: list[fm.Step], axis: str) -> float:
        _, point = self._exposer(steps)
        return self._extent(steps, axis) if point is None else 0.0

    def _point(self, name: str, point: str) -> tuple[float, float]:
        points = self.get("points", name)
        if point not in points:
            raise _Missing(f"the picture of `{name}` exposes no point `{point}`")
        return points[point]

    def _mapped_points(self, name: str) -> dict[str, tuple[float, float]]:
        """The picture's exposed points mapped into its part's frame: the picture drawn
        whole, centred, as large as the frame allows."""
        picture = self.nodes[name].picture
        if picture is None:
            return {}
        first = first_variant(picture)
        pixels = picture.variants[first]["pixels"]
        width, height = self.get("part", name, "width"), self.get("part", name, "height")
        scale = min(width / pixels["width"], height / pixels["height"])
        left = (width - pixels["width"] * scale) / 2
        top = (height - pixels["height"] * scale) / 2
        return {
            point: (left + places[first]["x"] * scale, top + places[first]["y"] * scale)
            for point, places in sorted(picture.points.items())
            if first in places
        }

    # -- what is drawn

    def paint(self, name: str, prop: str, run: TextRun | None = None) -> tuple[str | None, str]:
        """A part's paint, as a role, and where it comes from; a text's, for its `run`, by
        the run's word, from the run's family (DEC-012 point 3). `:colour.<member>` paints
        with the role the foundations map that member of the instance's colour family to
        (DEC-004 point 10); an instance with no family, a family the foundations do not
        declare, or one that lacks the member paints nothing. Raises `Fault`."""
        part = self.nodes[name].part
        if name in self.overrides and OVERRIDDEN.get(part.kind) == prop:
            return self.overrides[name]
        word = run.word if run is not None else None
        raw = part.props.get(prop)
        _, value, chosen = self.pick(f"parts.{name}.{part.kind}.{prop}", raw, word)
        if not isinstance(value, str):
            return None, ""
        if chosen and chosen in self.component.runs and run is not None:
            source = run.word_source
        else:
            source = source_of_choice(chosen) if chosen else f"default:{self.component.use}"
        if not value.startswith(FAMILY):
            return value, source
        family = run.family if run is not None else self.family
        family_source = run.family_source if run is not None else self.family_source
        where = f"{self.trace}/{name}"
        if family is None:
            message = f"{where}: paints `{value}`, and has no colour family"
            raise self._fail("no-colour", message, where)
        members = self.ctx.family(family)
        if members is None:
            message = (
                f"{where}: paints `{value}` of the colour family `{family}`, which the "
                "foundations do not declare"
            )
            raise self._fail("no-colour", message, where)
        member = value[len(FAMILY) :]
        if member not in members:
            message = (
                f"{where}: paints `{value}`, and the colour family `{family}` has no "
                f"member `{member}`"
            )
            raise self._fail("no-colour", message, where)
        return members[member], family_source or source

    def from_family(self, name: str, prop: str, run: TextRun | None = None) -> bool:
        """Whether the part `name` paints `prop` from a colour family, a text's for `run`
        by the run's word: by `:colour.<member>`, where no `override` points the part at a
        role (DEC-001 point 6, DEC-012 point 3)."""
        part = self.nodes[name].part
        if name in self.overrides and OVERRIDDEN.get(part.kind) == prop:
            return False
        word = run.word if run is not None else None
        _, value, _ = self.pick(f"parts.{name}.{part.kind}.{prop}", part.props.get(prop), word)
        return isinstance(value, str) and value.startswith(FAMILY)

    def unpainted(self, name: str, run: TextRun) -> str | None:
        """Why a run that names a concept shows it in no colour, where it does: the
        `override` its part is pointed by, or its style, which its part paints with a role
        (DEC-012 point 3). None where the run names no concept, or its paint reads its
        family."""
        if run.concept is None:
            return None
        if name in self.overrides:
            return f"the `override` of its part `{name}`"
        if self.from_family(name, "fill", run):
            return None
        return f"its style `{run.word}`" if run.word is not None else "its part's paint"

    def shortfalls(self) -> list[Shortfall]:
        """Each size this instance gets that is less than it asks for, or that is zero where
        it needs more (DEC-073 point 1). An item its list sizes across its line by place
        asks across it for more than zero besides, wherever it lies (DEC-038 point 5). One
        that asks for less than zero, but a tie, is short where it gets none. One that asks
        for no size along an axis takes what it is given there, and is short where it gets
        none, but a tie, and one that lies in an instance with no size there, which has none
        to give (points 1 and 2). The top is not judged. Raises `Fault`."""
        if self.parent is None:
            return []
        short: list[Shortfall] = []
        for size in ("width", "height"):
            asks = self.get("preferred", size) if self.component.asks_for(size) else None
            sized = self._is_sized(size)
            taken = asks is None and self.tie is None and self.parent.get("size", size) > 0.0
            if asks is None and not sized and not taken:
                continue
            gets = self.get("size", size)
            if asks is not None and asks - gets > TOLERANCE:
                short.append(Shortfall(size, gets, asks))
            elif gets <= 0.0 and sized:
                short.append(Shortfall(size, gets, None, "as its list sizes it by place"))
            elif gets <= 0.0 and asks is not None and asks < 0.0 and self.tie is None:
                short.append(self._below_zero(size, gets, asks))
            elif gets <= 0.0 and taken:
                short.append(self._no_room(size, gets))
        return short

    def _below_zero(self, size: str, gets: float, asks: float) -> Shortfall:
        """The shortfall of this instance, which asks for less than zero along `size`, by
        its own formula: it lies in its own component, or at the content where that formula
        rests on what the content placed (`asks_rest`, DEC-073 point 4)."""
        physical = self.component.physical_size is not None
        axis = "width" if size == "height" and physical else size
        where, value, _ = self.pick(f"preferred.{axis}", self.component.preferred.get(axis))
        by = f"by `{where}` of `{self.component.use}`, `{value}`"
        use = "" if self.asks_rest(size) else self.component.use
        return Shortfall(size, gets, asks, "less than 0", by, use)

    def _no_room(self, size: str, gets: float) -> Shortfall:
        """The shortfall of this instance, which asks for no `size` and is given none: what
        gave it the size, its list's share of its line, its list's stretch or its part's
        formula. The finding lies at the content where that size rests on what the content
        placed: a share of a line that more items than its gaps leave room for, or a formula
        that rests on it (`rests_on_placing`). Otherwise it lies in the component that gave
        the size (DEC-073 point 4)."""
        parent = self.parent
        assert parent is not None  # the top is not judged
        name = self.part_name
        node = parent.nodes[name]
        part = node.part
        where, raw = node.gives(size) or (f"parts.{name}.{size}", None)
        rests = raw is not None and parent.rests_on_placing(where, raw)
        row = parent.wrapped_row(name) if self.is_item else None
        length = row.length_of(self) if row is not None and size == part.main else None
        if length is not None:
            _, value, _ = parent.pick(*length)
            by = f"by the length of its row `{name}`, `{value}`"
            rests = parent.rests_on_placing(*length)
        elif self.is_item and size == part.main:
            line = parent.get("part", name, size)
            gaps = parent.get("main", name).gaps
            by = (
                f"by its list `{name}`, which shares {_said(line)} px less {_said(gaps)} px "
                f"of gaps among {len(node.items)} items"
            )
            rests = rests or line > 0.0  # more items than its gaps leave room for
        elif self.is_item:
            line = row.stretched_to(self) if row is not None else parent.get("part", name, size)
            by = f"by its list `{name}`, which stretches it across its line of {_said(line)} px"
        else:
            _, value, _ = parent.pick(where, raw)
            by = f"by the part `{name}` of `{parent.component.use}`, `{value}`"
        use = "" if rests else parent.component.use
        return Shortfall(size, gets, None, f"as it takes the {size} it is given", by, use)

    # -- what a size rests on

    def takes_placed(self, size: str) -> bool:
        """Whether this instance takes its `size` from where it is placed, rather than
        getting what it asks for (DEC-073 point 4): by its part's formula, its list's share
        of its line or its stretch, or a `cross-size`; a page by its top, and a tie by its
        part's whole frame. A top that asks for no height, of pages that are its layouts'
        forms, takes its tallest page's."""
        parent = self.parent
        if parent is None:
            return (
                size == "height"
                and bool(self.component.forms)
                and not self.component.asks_for(size)
            )
        if self.takes_own(size):
            return False
        if self._is_forms_page or self.tie is not None:
            return True
        node = parent.nodes[self.part_name]
        part = node.part
        if not self.is_item:
            return node.gives(size) is not None
        row = parent.wrapped_row(self.part_name)
        if row is not None and size == part.main:
            return row.length_of(self) is not None
        if size == part.main:
            return parent.setting(self.part_name, "sizes") != "own"
        sized = parent.sized_by_place(self.part_name) is not None
        return sized or parent.setting(self.part_name, "align-items") == "stretch"

    def asks_rest(self, size: str, seen: set[tuple[int, str]] | None = None) -> bool:
        """Whether what this instance asks for along `size` rests on what the content placed:
        its formula under `preferred` does, or, for a height its physical size sets, the
        formula of its width (DEC-034 point 3, `rests_on_placing`)."""
        if size == "height" and self.component.physical_size is not None:
            size = "width"
        raw = self.component.preferred.get(size)
        return raw is not None and self.rests_on_placing(f"preferred.{size}", raw, seen)

    def rests_on_placing(
        self, where: str, raw: Any, seen: set[tuple[int, str]] | None = None
    ) -> bool:
        """Whether the formula at the key path `where`, through its switches, rests on what
        the content placed (DEC-073 point 4). It does where it reads, itself, through a
        named value or through a part of this component: a size this instance takes from
        where it is placed (`takes_placed`), or one it asks for by a formula that rests on
        it; its place in its list, `:index` or `:count`, or an item's in the list a
        `cross-size` sizes; an item of a list, or an end of a tie; the size of a list, which
        follows from how many items the content gives it; or the size of what the content
        places in a slot. A role, an option's word and a text's measured size are none of
        it. It reads the formulas alone, and computes no value."""
        seen = set() if seen is None else seen
        if (id(self), where) in seen:
            return False
        seen.add((id(self), where))
        where, _, _ = self.pick(where, raw)
        formula = self.component.formulas.get(where)
        if formula is None:
            return False
        return any(self._reads_placing(ref, seen) for ref in formula.references())

    def _reads_placing(self, ref: fm.Reference, seen: set[tuple[int, str]]) -> bool:
        """Whether a formula's reference rests on what the content placed
        (`rests_on_placing`)."""
        if isinstance(ref, fm.Engine):
            if ref.name in ("width", "height"):
                return self.takes_placed(ref.name) or self.asks_rest(ref.name, seen)
            return ref.name in ("index", "count", *fm.PLACE_NAMES)
        if isinstance(ref, fm.Value):
            raw = self.component.values.get(ref.name)
            return raw is not None and self.rests_on_placing(f"values.{ref.name}", raw, seen)
        if not isinstance(ref, fm.Path):
            return False  # a role
        if ref.option is not None or not ref.steps:
            return True  # an end of a tie, or an item an option names
        first, rest = ref.steps[0], ref.steps[1:]
        node = self.nodes.get(first.name)
        if node is None or first.item is not None:
            return node is not None  # an item of a list
        if rest:
            child = node.child
            below = fm.Path(None, rest, ref.measure)
            return child is not None and child._reads_placing(below, seen)
        return any(self._part_rests(first.name, key, seen) for key in _MEASURED[ref.measure])

    def _part_rests(self, name: str, key: str, seen: set[tuple[int, str]]) -> bool:
        """Whether the place or the size `key` of the part `name` rests on what the content
        placed: its formula does, or, where it gives none, what fills it (`rests_on_placing`).
        A connector runs between the ends the content names, a list asks for what its items
        come to, and a slot holds what the content places in it."""
        node = self.nodes[name]
        part, spec = node.part, node.part.spec
        if part.kind == "line":
            if "connect" in spec:
                return True
            ends = ("x1", "x2") if key in ("x", "width") else ("y1", "y2")
            return any(
                self.rests_on_placing(f"parts.{name}.{end}", spec[end], seen)
                for end in ends
                if end in spec
            )
        given = node.gives(key)
        if given is not None:
            return self.rests_on_placing(*given, seen)
        if key in ("x", "y") or not node.present:
            return False
        if part.kind in ("text", "image"):
            # A text's height follows its lines, and an image's its picture's proportion,
            # each at the width the part gives.
            width = spec.get("width")
            return (
                key == "height"
                and width is not None
                and self.rests_on_placing(f"parts.{name}.width", width, seen)
            )
        if part.kind == "slot":
            return True
        if node.child is not None:
            return node.child.asks_rest(key, seen)
        if part.kind == "repeat":
            return self.component.ties(part) is None or self.takes_placed(key)
        return False


def _point_part(item: Instance, point: str) -> str | None:
    """The image part `item` exposes whose picture holds the point `point`, as format 1
    reads an exposed point; None where none does."""
    for name in item.component.exposes:
        node = item.nodes.get(name)
        picture = node.picture if node is not None and node.part.kind == "image" else None
        if node is not None and node.present and picture is not None and point in picture.points:
            return name
    return None


def _pictured(item: Instance) -> bool:
    """Whether every image part of a produced output `item` exposes and draws has its
    picture: where one has none, the missing picture is the finding. A picture file has no
    points, so an end at one is its own finding (DEC-025 point 7)."""
    nodes = [item.nodes.get(name) for name in item.component.exposes]
    return all(
        node.picture is not None
        for node in nodes
        if node is not None
        and node.present
        and node.part.kind == "image"
        and "produced" in node.part.props
    )


#: A frame, `x y width height`, and a point, across and down.
Frame = tuple[float, float, float, float]
Point = trunks.Point

#: The measures of a frame, in order.
FRAME = ("x", "y", "width", "height")

#: A line's arrowheads, at its start and at its end.
MARKERS = ("marker-start", "marker-end")

#: The way each side of an item faces, across and down: the way a tie leaves it there.
WAYS = {"left": (-1.0, 0.0), "right": (1.0, 0.0), "top": (0.0, -1.0), "bottom": (0.0, 1.0)}

#: The kinds of part that take paints, which ties that draw alike share (DEC-043 point 2).
PAINTED = ("box", "ellipse", "line", "sign", "text")


@dataclass(frozen=True)
class Branching:
    """How a tie of a group drawn as declared runs along its trunk (DEC-043 points 2 and 3),
    in its pattern's frame: its trunk end, `start` or `end`; the group's point; where the
    stretch it shares ends, a branch's junction, where it leaves the trunk's first leg, or
    the trunk's group's last junction; and whether it is a branch."""

    which: str
    point: Point
    leaves: Point
    branch: bool


@dataclass(frozen=True)
class Meetings:
    """Where the ties an instance draws meet their ends, by the tie and the end (`Anchor`),
    and, by the tie, how each tie of a group drawn as declared runs along its trunk, and the
    group's other ties (DEC-043 point 2)."""

    anchors: Mapping[tuple[int, str], Anchor]
    branchings: Mapping[int, Branching] = field(default_factory=dict)
    mates: Mapping[int, tuple[Instance, ...]] = field(default_factory=dict)


@dataclass(eq=False)
class _Group:
    """The ties of one list that meet one side of one item at their trunk end, as the part
    `part` draws them: the end, the item and the side, and the ties, in the ties' order."""

    part: str
    which: str
    key: tuple[int, str]
    ties: list[Instance]


@dataclass(frozen=True)
class _Unclear:
    """Why ties share no trunk, as a fact states it, and what would let them."""

    said: str
    mend: str


@dataclass(frozen=True)
class _Line:
    """What a tie's connector parts draw, as the junctions read it (`Instance._line`)."""

    radius: float
    width: float
    heads: Mapping[str, float]


@dataclass(frozen=True)
class _Declared:
    """One round's declared routes, as the scene would hold them, in the pattern's frame, by
    the tie, with the meetings and the branchings they come from, beside the spread routes
    and what each tie draws (DEC-043 point 5)."""

    anchors: Mapping[tuple[int, str], Anchor]
    branchings: Mapping[int, Branching]
    routes: Mapping[int, list[list[Point]]]
    spread: Mapping[int, list[list[Point]]]
    lines: Mapping[int, _Line | None]


@dataclass(frozen=True)
class _Other:
    """Another tie of a group, as a part's centre keeps off it: its trace, its routes as the
    scene holds them, and its stroke width."""

    trace: str
    routes: list[list[Point]]
    width: float


@dataclass(frozen=True)
class _Round:
    """A tie's routes in its own frame, by its connector part, and how it runs along its
    trunk, in a round or as drawn."""

    routes: Mapping[str, Sequence[Point]]
    branching: Branching

    def held(self, shift: tuple[float, float]) -> _Held:
        """The routes as the scene holds them, with where the stretch they share ends, its
        pattern's frame less `shift`."""
        leaves = self.branching.leaves
        since = (trunks.held(leaves[0] - shift[0]), trunks.held(leaves[1] - shift[1]))
        routes = {name: trunks.held_route(route) for name, route in self.routes.items()}
        return _Held(routes, since, self.branching.which == "start")


@dataclass(frozen=True)
class _Held:
    """A tie's routes as the scene holds them, by its connector part, and the point where the
    stretch they share ends, which they share from their first point where `from_start`,
    else up to their last (DEC-043 point 6)."""

    routes: Mapping[str, list[Point]]
    since: Point
    from_start: bool

    def every(self) -> list[list[Point]]:
        """Its routes, each once."""
        found: list[list[Point]] = []
        for route in self.routes.values():
            if route not in found:
                found.append(route)
        return found

    def own(self, name: str) -> Point:
        """The point halfway along the own stretch of the line `name`."""
        return trunks.own_point(self.routes[name], self.since, self.from_start)

    def by_measures(self, frame: Frame) -> bool:
        """Whether a frame's centre lies at the point halfway along a line's own stretch."""
        centre = (frame[0] + frame[2] / 2, frame[1] + frame[3] / 2)
        return any(
            math.hypot(centre[0] - x, centre[1] - y) <= trunks.NEAR
            for x, y in (self.own(name) for name in self.routes)
        )


def _connects(node: Node) -> bool:
    """Whether a part is a connector, a line the connector tool draws."""
    return node.part.kind == "line" and "connect" in node.part.spec


def _connector(
    start: Anchor,
    end: Anchor,
    shift: tuple[float, float],
    corners: bool,
    branching: Branching | None,
) -> list[Point]:
    """The points of a connector between two anchors, in their frame less `shift`: straight,
    or with corners, leaving and meeting each end square to its side, turning halfway
    between its ends (DEC-005 point 2). A branch runs along its trunk's first leg to its
    junction, turns there, runs its middle leg to the level of its other end, and turns once
    more into its last leg (DEC-043 point 2)."""
    dx, dy = shift
    (sx, sy), (ex, ey) = (start.x - dx, start.y - dy), (end.x - dx, end.y - dy)
    if not corners:
        return [(sx, sy), (ex, ey)]
    if branching is not None and branching.branch:
        jx, jy = branching.leaves[0] - dx, branching.leaves[1] - dy
        across = (start if branching.which == "start" else end).side in ("left", "right")
        if branching.which == "start":
            return [(sx, sy), (jx, jy), (jx, ey) if across else (ex, jy), (ex, ey)]
        return [(sx, sy), (jx, sy) if across else (sx, jy), (jx, jy), (ex, ey)]
    sides = {start.side, end.side} - {None}
    across = bool(sides & {"left", "right"}) if sides else abs(ex - sx) >= abs(ey - sy)
    if across and abs(ey - sy) > TOLERANCE:
        middle = (sx + ex) / 2
        return [(sx, sy), (middle, sy), (middle, ey), (ex, ey)]
    if not across and abs(ex - sx) > TOLERANCE:
        middle = (sy + ey) / 2
        return [(sx, sy), (sx, middle), (ex, middle), (ex, ey)]
    return [(sx, sy), (ex, ey)]


def _said(value: float) -> str:
    """A length in a message, as the scene holds it."""
    return f"{trunks.held(value):g}"


def _width(line: _Line | None) -> float:
    return line.width if line is not None else 0.0


def _least_gap(line: _Line | None, routes: Sequence[Sequence[Point]]) -> float:
    """A tie's least gap (DEC-043 point 3): its radius, none where it turns nowhere, and
    never less than twice its stroke width. None is known of a tie whose radius or stroke
    width reads a line's frame (`Instance._line`), so its least gap is none."""
    if line is None:
        return 0.0
    turns = any(len(route) > 2 for route in routes)
    return max(line.radius if turns else 0.0, 2 * line.width)


def _ungrouped(ties: Sequence[Instance]) -> tuple[bool, _Unclear | None]:
    """Whether ties that meet one side of an item at their trunk end form a group (DEC-043
    point 2), and, where they do not, why, as the fact states it: one reads a line's frame
    or own stretch in its radius or its stroke width, two draw otherwise, or a connector part
    is straight beside one with corners. Where all of them are straight and alike, they
    form none, and nothing is said."""
    for tie in ties:
        found = tie.line_read()
        if found is not None:
            where, text = found
            use = tie.component.use
            return False, _Unclear(
                f"`{use}` draws the line of `{tie.trace}` by the formula `{text}`, at `{where}`, "
                "which reads a line's frame or own stretch, as the junctions would read it",
                f"change that formula of `{use}`, or move the lock to versions whose formula "
                "reads no line",
            )
    first, looks = ties[0], [tie.look() for tie in ties]
    for tie, look in zip(ties[1:], looks[1:], strict=True):
        differs = _differs(looks[0], look)
        if differs is not None:
            return False, _Unclear(
                f"`{tie.trace}` draws otherwise than `{first.trace}`, by its {differs}",
                "draw them alike, giving them one component, options, state and concept in the "
                "content",
            )
    straight, connectors = first.straight(), first.connectors()
    if len(straight) == len(connectors):
        return False, None
    if straight:
        use = first.component.use
        return False, _Unclear(
            f"`{use}` draws its part `{straight[0]}` straight, beside one with corners",
            f"draw every connector part of `{use}` with corners, or move the lock to versions "
            "that do",
        )
    return True, None


def _differs(first: Mapping[str, Any], second: Mapping[str, Any]) -> str | None:
    """What two ties' looks (`Instance.look`) differ by, in words; None where they are one.
    A look holds paints only for the parts its tie draws, so a part one tie draws and the
    other does not, as by a `when` on a field of the tie, differs by its paints, even where
    it paints nothing."""
    for what, value in first.items():
        other = second[what]
        if other == value:
            continue
        if what == "paints":
            named = next(
                key
                for key in {**value, **other}
                if key not in value or key not in other or value[key] != other[key]
            )
            return f"paint `{named}`"
        return what
    return None


def _misplaced(
    frame: Frame, held: _Held, others: Sequence[_Other], same: Sequence[Frame | None]
) -> str | None:
    """Why a part of a tie, at `frame` in the tie's frame, stands where DEC-043 point 6 bars
    it, with the tie's routes as the scene holds them, `held`, and the group's other ties:
    any part of the frame lies on the stretch its tie shares, or its centre within half a
    stroke width of another tie's leg. A part whose frame holds its tie's meeting point with
    an end is left out where each other tie of the group draws the same part there, its
    frame in `same`. None where it stands where the rule allows."""
    frame = (
        trunks.held(frame[0]),
        trunks.held(frame[1]),
        trunks.held(frame[2]),
        trunks.held(frame[3]),
    )
    ends = [route[at] for route in held.every() for at in (0, -1)]
    if any(trunks.holds(frame, point) for point in ends) and all(
        other is not None
        and all(abs(trunks.held(a) - b) <= trunks.NEAR for a, b in zip(other, frame, strict=True))
        for other in same
    ):
        return None
    for route in held.every():
        if trunks.frame_meets(frame, trunks.shared_stretch(route, held.since, held.from_start)):
            return "stands on the stretch its tie shares"
    centre = (frame[0] + frame[2] / 2, frame[1] + frame[3] / 2)
    for other in others:
        for route in other.routes:
            if any(trunks.distance(centre, leg) <= other.width / 2 for leg in trunks.legs(route)):
                return f"is centred on the line of `{other.trace}`"
    return None


def _shifted(pattern: Instance, tie: Instance) -> dict[str, Frame]:
    """The frames of both ends of `tie` in its pattern's frame. Raises `Fault`."""
    dx, dy = (pattern.get("part", tie.part_name, axis) for axis in ("x", "y"))
    frames = {}
    for which in ENDS:
        x, y, width, height = tie.get("end", which)
        frames[which] = (x + dx, y + dy, width, height)
    return frames


def _across(
    first: tuple[float, float, float, float], second: tuple[float, float, float, float]
) -> bool:
    """Whether two frames lie further apart across than down, so a tie between them leaves
    each by its left or right side."""
    (ax, ay, aw, ah), (bx, by, bw, bh) = first, second
    across = max(bx - (ax + aw), ax - (bx + bw))
    down = max(by - (ay + ah), ay - (by + bh))
    return across >= down


def _side(
    frame: tuple[float, float, float, float],
    other: tuple[float, float, float, float],
    across: bool,
) -> str:
    """The side of `frame` that faces `other`: left or right where a tie leaves it across,
    else top or bottom."""
    (x, y, width, height), (ox, oy, ow, oh) = frame, other
    if across:
        return "right" if ox + ow / 2 >= x + width / 2 else "left"
    return "bottom" if oy + oh / 2 >= y + height / 2 else "top"


def place_top(ctx: Context, top: str, content: Mapping[str, Any]) -> Instance | None:
    """The piece's top component placed with its content, every part below it built;
    `None`, with a finding, where the top names no component, or one whose file cannot be
    read (`Context.component`), or a drawing. The piece itself names its top, so the finding
    on a top that names no component, or a drawing, lies there, at `top`, and says so as
    `piece`. Once every tie's ends are found, what each instance a brand's drawing drew
    gives that the drawing does not take is kept in the context (`Instance.misfit`)."""
    trace = top.split("/")[-1]
    component = ctx.component(top)
    if component is None:
        if not ctx.unreadable(top):
            message = f"the piece's top names no component `{top}`"
            ctx.add(
                Finding("unknown-component", FAILS, message, where="top", extra={"piece": True})
            )
        return None
    if component.draws is not None:
        placed(ctx, component, where="top", use="", piece=True)
        return None
    if not component.top:
        ctx.report("not-top", f"the piece's top `{top}` declares no layouts", where=trace, use=top)
    instance = Instance(ctx, component, content, trace=trace, content_path="")
    instance.find_ends()
    for each in (instance, *instance.below()):
        what = each.misfit()
        if what is not None:
            ctx.misfits.setdefault(each.trace, f"`{each.component.use}` does not take {what}")
    return instance


def placed(ctx: Context, drawing: Component, *, where: str, use: str, piece: bool = False) -> None:
    """Reports content, or the component `use`, that places a brand's drawing by `use`
    (DEC-009 points 5 and 9): a drawing draws only in place of its top's own drawing. It
    lies where the drawing is named: in the component `use`, else in the content, or, as
    the piece's top, in the piece."""
    top, layout = drawing.draws or ("", "")
    message = (
        f"{where}: places `{drawing.use}`, a drawing of the layout `{layout}` of `{top}`, which "
        f"draws only in place of the top's own drawing: place `{top}`, or name the layout"
    )
    if piece:
        ctx.add(Finding(DRAWING_PLACED, FAILS, message, where=where, extra={"piece": True}))
    else:
        ctx.report(DRAWING_PLACED, message, where=where, use=use)


# --- what a share of a page reads (DEC-055) -----------------------------------------------------


@dataclass(frozen=True)
class SmallestText:
    """What the piece's top declares of the smallest text size of each medium its pages are
    made for (DEC-055 point 2): the top, by its use, the library version that holds it,
    `<library>@<version>`, empty for the piece's own, and the value of each medium, a fixed
    length in px or a share of the page, its formula."""

    top: str
    library: str
    sizes: Mapping[str, float | fm.Formula]


@dataclass(frozen=True)
class PageHeight:
    """Whether a share of a page's height may be read at one page (DEC-055 points 3 and 7):
    whether the page asks for a height that what it draws does not set (`asks`), and whether
    the top's own drawing draws it, so the top's file alone shows a share's fault there
    (`own`)."""

    asks: bool
    own: bool


def smallest_text(ctx: Context, top: str) -> SmallestText | None:
    """What the piece's top `top` declares of the smallest text size of each medium, read of
    its own component, whichever drawing draws it (DEC-055 point 2); None where `top` names
    no component, or one whose file cannot be read, or a drawing, each its own finding."""
    component = ctx.component(top)
    if component is None or component.draws is not None:
        return None
    return SmallestText(top, ctx.library(top), dict(component.smallest_text))


def carries_position(top: Mapping[str, Any] | None) -> bool:
    """Whether the current copy of a piece the top `top` starts carries the piece's position,
    from the top's data as its file holds it, None where it cannot be read: only where it
    declares `true` (DEC-085 point 3). A top that declares nothing, or a value of another
    shape, which is the component's own finding (`Component._read_carries_position`), leaves
    the position out, so a copy keeps the name a page links."""
    return top is not None and top.get(CARRIES_POSITION) is True


def page_heights(top: Instance) -> dict[str, PageHeight]:
    """For each page placed below the piece's top `top`, itself among them where it is a
    page alone, by its trace: whether it asks for a height, and whether the top's own
    drawing draws it (DEC-055 points 3 and 7).

    A page asks for a height where what it draws does not set it. It does where it gets the
    height its top asks for, a fixed page (DEC-022 point 3), or where the component that draws
    it declares a physical size, whose proportion sets its height (DEC-034 point 3), or asks
    for a height by a formula that reads none of its parts, through a value of its own or
    directly. A page whose height reads its parts, as a site's pages and the figure do, is as
    tall as its content, and asks for none."""
    fixed = top.component.forms and top.component.asks_for("height")
    found = {}
    for page in (top, *top.below()):
        if not page.is_page:
            continue
        component = page.component
        if (fixed and page in top.pages) or component.physical_size is not None:
            asks = True
        elif "height" in component.preferred:
            asks = not _reads_parts(component, component.preferred["height"], frozenset())
        else:
            asks = False
        drawn = component.drawn
        found[page.trace] = PageHeight(asks, drawn is not None and drawn[0] == top.component.use)
    return found


def _reads_parts(component: Component, value: Any, seen: frozenset[str]) -> bool:
    """Whether a formula of `component`, or any branch of a switch of formulas, reads one of
    its parts, directly or through a value of its own; `seen` holds the values already
    followed, so a loop of values, refused elsewhere, ends."""
    if isinstance(value, Mapping):
        return any(
            _reads_parts(component, each, seen) for key, each in value.items() if key != SWITCH
        )
    if not fm.is_formula(value):
        return False
    try:
        formula = fm.parse(value)
    except fm.FormulaError:
        return False
    for ref in formula.references():
        if isinstance(ref, fm.Path):
            return True
        if isinstance(ref, fm.Value) and ref.name not in seen:
            if _reads_parts(component, component.values.get(ref.name), seen | {ref.name}):
                return True
    return False
