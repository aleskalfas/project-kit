---
id: DEC-095
title: A brand may give a colour a gradient, for the fills or the lines painted in it
status: accepted
date: 2026-12-30
author: Aleš Kalfas <kalfas.ales@gmail.com>
nothing-to-carry-out:
  "8": "It says why nothing released breaks, which no artefact carries."
---

**In plain terms:** a brand may give any of its colours a gradient beside the plain colour: a soft change from one colour to the next. Say its accent, a red, takes one from deep red to orange. Every box painted in the accent then runs from one to the other, with no component edited. A title in the accent stays the plain red. So does an arrow, unless the brand also gives the accent a gradient for lines, which can fade the arrow from its tail. The check of contrast reads a text against the gradient under its letters, so white words over the pale orange end are reported, even where they read well on the plain red. Without a gradient, a brand draws as before, save for one thing: where a reader's system replaces a page's colours with its own, a see-through box loses its fill.

## Context

A component paints a part by naming a colour role, and a brand gives the role one flat colour ([visual-communication:DEC-004-brands-and-notations] point 1). [project-kit#4340](https://github.com/aleskalfas/project-kit/issues/4340) asks that it can give a gradient there, with no component edited.

A throwaway trial drew two pages and the starter's `layers` with gradients inside a colour's value. One gradient did not suit a box and an arrow in the same colour, and "Decisions", a word on a box, passed the check on the plain colour, at 5.73 to 1, while the gradient's light end would give 3.15. See-through shapes kept the brand's colours under *forced colours*, where a reader's system replaces a page's colours with its own.

DTCG, the format of a brand's files, has a type `gradient`: a list of *stops*, each a colour with its position from 0 to 1. It holds no direction and no shape ([format](https://www.designtokens.org/tr/2025.10/format/)).

## Decision

**A brand may write a gradient beside the plain colour, in the colour's own token, for fills, for lines or for both. All else draws the plain colour. The check of contrast measures the gradient under a text's letters. Under forced colours, a box or an ellipse whose fill is see-through draws no fill.**

### 1. A gradient lies beside the plain colour, in the colour's own token

- **Its form.** A `color` token keeps its plain colour as its value, and may hold `gradient`, for fills, and `line-gradient`, for lines, in the capability's extension point:

  ```json
  "accent": {
    "$type": "color",
    "$value": "{palette.red.600}",
    "$extensions": {"pkit.visual-communication": {"gradient": {
      "angle": 80,
      "stops": [
        {"color": "{palette.red.800}", "position": 0},
        {"color": "{palette.orange.500}", "position": 1}
      ]
    }}}
  }
  ```

- **Its stops** take the form of DTCG's `gradient`: two or more, each position greater than the one before. A stop's colour may be see-through, and may alias a colour, whose plain colour it takes.
- **An alias carries it.** A token that aliases this one takes the plain colour and each of the two keys it does not hold itself. So every role, family, component token and order's end takes a gradient with no library edited.
- **No check compares** the plain colour with the gradient it stands for.

### 2. The brand gives a fill's direction, and a line gives its own

- **`gradient` holds `angle` or `center`** beside its stops.
- **`angle`** makes it straight, in degrees clockwise from straight up. Its line runs through the middle of the part's frame, as long as in CSS's `linear-gradient`.
- **`center`** makes it round, about a point in shares of the part's width and height, inside it or outside. It is a circle, whose position 1 falls on the farthest corner.
- **`line-gradient` holds `stops` alone,** and runs straight from the line's start to its end.
- **Between two stops** the colour runs as an order's steps do, evenly in Oklab ([visual-communication:DEC-032-ordered-colour-steps] point 4). Before the first stop and after the last, the colour stays theirs.

### 3. A fill takes `gradient`, a line `line-gradient`, and all else the plain colour

- **The fill of a box or an ellipse** takes `gradient`, across the part's own frame.
- **Its edge takes the fill's gradient,** over the same frame, where the two share one colour and one `gradient`. A step's always do (DEC-032 point 4), so a list painted by an order's steps shows no outline. Any other edge is plain.
- **A line or a connector** takes `line-gradient`, and an arrowhead the colour at its end of the line. A connector that bends takes the same straight gradient.
- **Some lines cannot carry one:** a line of a group drawn on a shared trunk ([visual-communication:DEC-043-shared-tie-trunks] point 5), one with a stretch that runs back against the gradient, and one whose two ends meet. Each draws plain, reported as approximated. The engine marks it in the scene by its geometry alone, so one mark serves every mode, no renderer repeats the test, and the loss is known before one runs.
- **The plain colour paints** a text, a sign, the ground behind a run, a picture's tint, and a fill or a line whose colour lacks the key for it.

### 4. An order's steps mix the two ends' `gradient`

- **At each position a stop of either end holds,** a step's gradient takes the mix of the two ends' colours there, by the step's share.
- **An end with no gradient** counts as its plain colour throughout.
- **The direction** is the first end's, or the last's where the first has no gradient.
- **A step has no `line-gradient`,** so a line or a connector in its colour draws plain.

### 5. A mode treats a gradient as part of the colour, and forced colours drop see-through boxes

- **Dark, high contrast and any other mode.** A mode that gives the token a value replaces it whole, so a plain colour there draws flat. Any other keeps its gradient, whose stops follow the mode where they alias colours it changes.
- **Forced colours, in the HTML page.** A fill with a gradient is opaque where all its stops are, and then takes the reader's background colour and an edge, as a flat one does ([visual-communication:DEC-023-html-page-modes] point 7). The fill of a box or an ellipse that is see-through in any mode the file holds, flat or gradient, draws nothing. A stroke of its own still takes the reader's text colour.
- **A see-through sign** takes there what an opaque one does, since its outline still tells concepts apart ([visual-communication:DEC-036-concept-signs]).

### 6. Contrast is measured on the gradient, under the letters

- **As drawn.** Where a gradient or a see-through fill lies under a span of a run on a line, the check measures the span on its letters' outlines, read as [visual-communication:DEC-053-letters-across-lines] point 1 reads them. Its points lie no further apart than half the run's size, with one wherever a gradient's stop falls between two, and one inside each fill that meets the letters. At each it lays every fill there over each other, down to the first opaque one. The worst point decides. A sign is measured so on its own outline.
- **Every fill that meets the span counts,** save one thinner than an eighth of the run's size, or of a sign's square, such as a rule under a title.
- **Never passed over in silence.** Where nothing opaque lies under a see-through fill, or a letter has no outline, the check states as a fact that it could not measure the text ([visual-communication:DEC-063-where-a-check-measures] point 2).
- **Elsewhere,** over flat opaque fills alone, a span is measured at its middle, as before. A text over a picture stays a reviewer's to judge.
- **A brand's declared pairs.** The upper colour is read plain. Over a gradient, a pair fails where the plain colour fails, or where no colour the gradient runs through passes. Where only some fall short, the check states the weakest ratio as a fact, and the check as drawn decides. One with a see-through colour is left to that check, as before.
- **An order's ends.** The text lies on one side of both ends, plain and at every colour of their gradients, or the brand fails. Which end stands out most is read from the average colour, in Oklab, of each end's gradient and of the ground's, from position 0 to 1. So no order drawn reversed passes.

### 7. Each renderer draws a gradient, and code gets the plain colour

- **The SVG, HTML and PDF renderers draw it alike,** as vectors, see-through stops included. The engine hands them plain sRGB stops, cut finely enough that none mixes colours of its own. A file that switches modes holds each mode's gradient. A renderer whose medium has no gradient draws the plain colour, reported as approximated.
- **A gradient comes with the scene's values,** as an order's step does, so the seam's version rises once. The document of a brand's resolved values holds the plain colour alone, and its version stays ([visual-communication:DEC-005-engine-and-plugins] points 7 and 8).
- **Every code writer writes the plain colour,** and each role with a gradient is reported as approximated. The engine finds this loss in the brand, since the document holds no gradient. A program that makes a picture gets the plain colour too.

### 8. No released brand, library or file breaks

A changed gradient is a changed value, which breaks no released brand (DEC-004 point 5), and the keys are additions, so the format number stays ([visual-communication:DEC-003-change-over-time] points 1 and 3). Where a brand gives none, two things change, and neither is a break. See-through fills under forced colours (point 5) change a look (DEC-003 points 2 and 6). A text over one may meet a new finding (point 6), which refuses no value a file holds.

## Rationale

**Why inside the colour.** All that leads to a colour today leads to its gradient with nothing added. The cost: another DTCG tool reads the plain colour alone.

**Why the brand gives the direction, as an angle.** The light is part of a brand's look. The trial's two points in the frame gave a wide box and a square one different angles.

**Why two keys.** One role paints boxes, lines and letters, and one gradient does not suit all three. No check measures a line, so its brand answers for a tail too faint to see.

**Why a bent connector's gradient is straight, and a shared trunk plain.** SVG, HTML and PDF each draw a straight one as one paint. None follows a bend, and pieces may show their joins. Lines on a trunk show as one, but each gradient would run to its own line's end, so their colours would part there.

**Why see-through boxes vanish under forced colours.** In one of the reader's colours, such a box would hide or tint what lies under it. The cost: one that carries meaning is lost unless it has a stroke. No library shipped, and no brand committed beside it, held a see-through colour when this was written.

**Why the letters' outlines.** A line's box has corners outside an ellipse that holds every letter, and would fail falsely. Its middle alone would miss a word that runs off its box. The cost: thin fills side by side can make a ground the check leaves out.

**Why a pair may fall short on part of a gradient.** What lies under a text depends on where it stands, as over a see-through fill. Judged at the worst colour, the trial's brand would fail, though "Decisions" reads at 5.08 where it stands. The cost: a brand no longer promises its text anywhere on that fill. The check as drawn catches a text on the weak end.

### Alternatives considered

- **DTCG's `gradient` type for the token.** Rejected: no role typed `color` could take one, so every component would need an edit.
- **Roles of their own for gradients.** Rejected: every component would have to name them.
- **The component gives the direction,** or the page one light. Rejected for now: the first edits every component, and a brand does the second by using one angle.

## Implications

- **Edits to accepted records,** accepted with this record. Each but DEC-023's top line ends "(refinement per [visual-communication:DEC-095-brand-gradients])", with the point named here.
  - **DEC-023's top line** takes: "**Partially superseded by [visual-communication:DEC-095-brand-gradients].** Overturned: point 7's "A translucent fill stays", and that a line over such a fill may fade. Under forced colours, a box or an ellipse whose fill is translucent in some key draws no fill, and a sign takes what an opaque one does. The rest stands."
  - **DEC-023 point 3, "One custom property for each colour role the file paints",** adds: "A paint with a gradient in some mode takes a property of its own" (point 7).
  - **DEC-027 point 6, "What it is evidence of", and its Rationale, "Why both forced palettes for every file",** drop the translucent fill (point 5).
  - **DEC-036 point 4** (point 5) takes the title "Under forced colours, a sign takes what an opaque mark takes". Its lead becomes "**As an opaque mark.**", and "any drawn line and fill" becomes "any drawn line and opaque fill, whatever the sign's alpha".
  - **DEC-037 point 5, "Its rule under forced colours is the renderer's",** ends: "and the translucent fill draws nothing" (point 5).
  - **DEC-039 point 4** adds, after its first sentence: "A sign's fill counts as opaque, translucent or not" (point 5).
  - **DEC-043 point 4, "Drawn once for each tie",** adds: "The scene marks each as carrying no gradient, so it draws plain." "Nothing new in the scene" becomes "Nothing else new in the scene" (point 3).
  - **DEC-004 point 1, "What the format cannot say",** adds: "A colour's gradients, beside its plain colour, are another" (point 1).
  - **DEC-004 point 8** adds (point 6):
    - "Declared pairs": "Over a gradient, a pair fails where the plain colour fails or no colour of the gradient passes."
    - "Checked as drawn": "Over a gradient or a fill with alpha, the worst point under a text's or a sign's outlines decides."
    - "An order's ends": "With gradients, the text lies on one side of every colour of both, and the ends' contrast with the ground is read from average colours."
  - **DEC-004 point 11, "Stated as a fact",** adds: "a declared pair that only some colours of a gradient fail, with the weakest ratio" (point 6).
  - **DEC-005's plain terms,** after the sentence on a colour step, its point 5, "Values stay roles", its point 6, "One scene for each language", and its point 7, "Who reads it", each add: "A colour's gradient comes with the scene too" (point 7).
  - **DEC-005 point 5, "A line carries its whole shape",** adds: "It is marked where it can carry no gradient" (point 3).
  - **DEC-005 point 7, "What it holds",** adds: "Of a colour with a gradient it holds the plain colour alone" (point 7).
  - **DEC-005 point 9, "Losses are known before a plugin runs",** adds: "A gradient no code writer is handed is found in the brand" (point 7).
  - **DEC-032 point 2** gains a bullet: "**Ends with gradients.** The text lies on one side of every colour of both, and which end stands out most is read from average colours" (point 6).
  - **DEC-032 point 4** gains a bullet: "**Ends with gradients.** A step's fill mixes them position by position, and its box's edge takes the fill's. Any other line takes the step's plain colour" (point 4).
  - **DEC-089 point 2, "In the DTCG format",** adds: "A colour's gradient is approximated by its plain colour, and reported" (point 7).
  - **DEC-091 point 5** gains a bullet: "**A colour's gradient** is left out, reported as approximated by its plain colour" (point 7).
- **Left as they stand:**
  - [visual-communication:DEC-008-library-role-defaults] point 3 and [visual-communication:DEC-035-component-tokens] point 4: a default holds no value, or a drawing's plain colour (refinement per [visual-communication:DEC-097-svg-drawings] point 2), so only a brand writes a gradient.
  - DEC-005 point 7, "No plugin reads another plugin's output", and DEC-091 point 3: code still reads the values a picture was made from, the plain colours.
  - [visual-communication:DEC-012-text-runs] point 3, "Guarded as drawn", and DEC-036 point 8, which measure as DEC-004 point 8 does.
  - DEC-027's Implications: a translucent fill, lost there, is still worth a forced look.
- **#4340 builds this record,** with a `minor` changeset, the capability's pages, the check's reach, and the reviewer's body (`agents/graphic-design-reviewer.md`, step 6), which names a fade over a translucent fill. Before it closes, a person looks at a bent connector with a gradient, and at a PDF with see-through stops in Chrome's reader and macOS's, where the trial's first form lost them.
- **Left to later records:** free shapes and repetition. A box's shadow, its blur included, is the engine's to draw (refinement per [visual-communication:DEC-098-box-shadow] point 5). So is the blur of glass (refinement per [visual-communication:DEC-100-glass-role] point 1). Any other blur, grain and ornament lie in a drawing (refinement per [visual-communication:DEC-097-svg-drawings] point 1).
- **Revisit this record** if a component must turn the light on a part, a design with gradients is handed to code, or thin fills side by side lie under a text.
