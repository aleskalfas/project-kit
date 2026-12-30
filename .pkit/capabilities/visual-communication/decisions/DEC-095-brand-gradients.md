---
id: DEC-095
title: A brand may give a colour a gradient, for the fills or the lines painted in it
status: proposed
date: 2026-12-30
author: Aleš Kalfas <kalfas.ales@gmail.com>
nothing-to-carry-out:
  "8": "It says what does not break, so no migration and no major release is owed."
---

**In plain terms:** a brand may give any of its colours a gradient beside the plain colour: a soft change from one colour to the next. Say its accent, a red, takes one from deep red to orange. Every box painted in the accent then runs from one to the other, with no component edited. A title or an arrow in the accent stays the plain red. An arrow with a colour of its own may take a gradient made for lines, which fades it from its tail. The check of contrast reads a text against the gradient under its letters, so white words over the pale orange end are reported, even where they read well on the plain red. Without a gradient, a brand draws as before.

## Context

A component paints a part by naming a role of the type `color`, and a brand gives the role its value, one flat colour ([visual-communication:DEC-004-brands-and-notations] point 1). [project-kit#4340](https://github.com/aleskalfas/project-kit/issues/4340) asks that it can give a gradient there, with no component edited.

A throwaway trial drew two pages and the starter's `layers` with gradients inside a colour's value. The starter's stack took them by two changed values. But one gradient did not suit a box and an arrow in the same colour. "Decisions" passed the check on the plain colour, at 5.73 to 1, while the gradient's light end would give 3.15. And see-through shapes kept the brand's colours under *forced colours*, where a reader's system replaces a page's colours with its own.

DTCG, the format of a brand's files, has a type `gradient`: a list of *stops*, each a colour with its position from 0 to 1. It holds no direction and no shape ([format](https://www.designtokens.org/tr/2025.10/format/)).

## Decision

**A brand may write a gradient beside the plain colour, in the colour's own value, with its direction, for fills or for lines. All else draws the plain colour. The check of contrast measures the gradient under a text's letters.**

### 1. A gradient lies beside the plain colour, in the colour's own token

- **Its form.** A `color` token keeps its plain colour as its value, and may hold `gradient` in the capability's extension point:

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
- **An alias carries it.** A token that aliases this one takes the plain colour and the gradient, unless it holds a gradient of its own. So every role, family, component token and order's end takes one with no library edited.
- **The plain colour stands for the gradient** wherever none is drawn. No check compares the two.

### 2. The brand gives the direction, by one of three keys

- **`angle`, a straight gradient for fills,** in degrees clockwise from straight up. Its line runs through the middle of the part's frame, as long as CSS's `linear-gradient` makes it. So a wide box and a square one share a direction.
- **`center`, a round gradient for fills:** a point in shares of the part's width and height, which may lie outside the part. It is a circle, whose position 1 falls on the farthest corner.
- **`along: true`, a gradient for lines,** straight from the line's start to its end.
- **Between two stops** the colour runs as an order's steps do, evenly in Oklab ([visual-communication:DEC-032-ordered-colour-steps] point 4). Before the first stop and after the last, the colour stays theirs.

### 3. A fill takes a gradient made for fills, a line one made for lines, and all else the plain colour

- **The fill of a box or an ellipse** takes `angle` or `center`, across the part's own frame.
- **Its edge takes the fill's gradient,** over the same frame, where the edge's colour is the fill's own, gradient included. A step's always is (DEC-032 point 4), so a level of `layers` shows no outline. Any other edge is plain.
- **A line or a connector** takes `along`, and an arrowhead the colour at its end of the line. A connector that bends takes the same straight gradient, which SVG, HTML and PDF each draw as one paint. Where a stretch of it runs back against that way, or its two ends meet, it is drawn plain, and the renderer reports it as approximated.
- **The plain colour paints** a text, a sign, the ground behind a run, a picture's tint, and a fill or a line whose gradient is made for the other.

### 4. An order's steps mix the two ends' gradients

- **At each position a stop of either end holds,** a step's gradient takes the mix of the two ends' colours there, by the step's share. The step's plain colour is mixed as before.
- **An end with no gradient** counts as its plain colour throughout.
- **The direction** is the first end's, or the last's where the first has no gradient.

### 5. A mode treats a gradient as part of the colour, and forced colours drop see-through boxes

- **Dark, high contrast and any other mode.** A mode that gives the token a value replaces it whole, so a plain colour there draws flat. Any other keeps its gradient, whose stops follow the mode where they alias colours it changes.
- **Forced colours, in the HTML page.** A fill with a gradient is opaque where all its stops are, and then takes the reader's background colour and an edge, as a flat one does ([visual-communication:DEC-023-html-page-modes] point 7). The fill of a box or an ellipse that is see-through in any mode the file holds, flat or gradient, draws nothing. A stroke of its own still takes the reader's text colour.
- **A see-through sign** takes there what an opaque one does, since its outline is what still tells concepts apart ([visual-communication:DEC-036-concept-signs]).

### 6. Contrast is measured on the gradient, under the letters

- **As drawn.** Where a gradient or a see-through fill lies under a span of a run on a line, the check measures the span on its letters' outlines, read as the check of letters across lines reads them ([visual-communication:DEC-053-letters-across-lines] point 1). Its points lie no further apart than half the run's size, with one wherever a gradient's stop falls between two. At each it lays every fill there over each other, down to the first opaque one. The worst point decides. A sign is measured so on its own outline.
- **Every fill that meets the span counts, however many,** save one thinner than an eighth of the run's size, or of a sign's square, such as a rule under a title, which hides no letter.
- **Never passed over in silence.** Where nothing opaque lies under a see-through fill, or a letter has no outline to read, the check states at the text, as a fact, that it could not measure it ([visual-communication:DEC-063-where-a-check-measures] point 2).
- **Elsewhere,** over flat opaque fills alone, a span is measured at its middle, as before. A text over a picture stays a reviewer's to judge.
- **A brand's declared pairs.** The upper colour is read plain. The lower is read plain and at every colour its gradient for fills runs through, and the worst decides. A see-through one is left to the check as drawn, as before.
- **An order's ends.** The text lies on one side of both ends, plain and at every colour of their gradients. Which end stands out most is read from the average colour, in Oklab, of each end's gradient and of the ground's, from position 0 to 1. So no order drawn reversed passes by its plain colours.

### 7. Each renderer draws a gradient, and code gets the plain colour

- **The SVG, HTML and PDF renderers draw it alike,** see-through stops included, as vectors. The engine hands them plain sRGB stops, cut finely enough that none mixes colours of its own. A file that switches modes holds each mode's gradient. A renderer whose medium has no gradient draws the plain colour, and reports the loss.
- **A gradient comes with the scene's values,** as an order's step does, so the seam's version rises once. The document of a brand's resolved values holds the plain colour alone, and its version stays ([visual-communication:DEC-005-engine-and-plugins] points 7 and 8).
- **Every code writer writes the plain colour,** and reports each role whose gradient is left out as approximated. A program that makes a picture gets the plain colour too.
- **An export goes stale when a gradient it draws changes.**

### 8. No released brand, library or file breaks

A changed gradient is a changed value, which breaks no released brand (DEC-004 point 5), and the key is an addition, so the format number stays ([visual-communication:DEC-003-change-over-time] points 1 and 3). A piece whose brand gives no gradient draws as before, but for see-through fills under forced colours (point 5), and a text over one may meet a new finding (point 6). No shipped library or committed brand holds a see-through colour today.

## Rationale

**Why inside the colour.** All that leads to a colour today leads to its gradient with nothing added. The cost: another DTCG tool reads the plain colour alone.

**Why the brand gives the direction, as an angle.** The light is part of a brand's look, and no component is edited. The trial's two points in the frame gave a wide box and a square one different angles.

**Why a gradient is made for fills or for lines.** One role paints boxes, lines and letters, and one gradient does not suit all three. So an accent with an angle leaves every connector alone, and the trial's fading arrow takes a token of its own. No check measures a line, so its brand answers for a tail too faint to see.

**Why a bent connector's gradient is straight.** Neither SVG nor PDF has a paint that follows a bend, so it would be cut into pieces, whose joins may show.

**Why see-through boxes vanish under forced colours.** In one of the reader's colours, such a box would hide or tint what lies under it. The cost: one that carries meaning is lost unless it has a stroke.

**Why the letters' outlines.** A line's box has corners outside an ellipse or a tight tag that holds every letter, and would fail falsely. Counting only the fill under its middle would miss a word that runs off its box. The cost: many thin fills side by side can make a ground the check leaves out.

**Why a pair is judged at its worst colour.** The pair promises the text anywhere on that ground. The price: a fill must hold its text even where none lies. The trial's "Decisions" reads at 5.08 where it stands, yet its brand would fail for the 3.15 at its light end.

### Alternatives considered

- **DTCG's `gradient` type for the token.** Rejected: no role typed `color` could take one, so every component would need an edit.
- **Roles of their own for gradients.** Rejected: every component would have to name them.
- **The component gives the direction,** or the page one light. Rejected for now: the first edits every component, and a brand does the second by using one angle.

## Implications

- **Edits to accepted records,** made once this record is accepted, and accepted with it. Each but DEC-023's top line ends "(refinement per [visual-communication:DEC-095-brand-gradients])", with the point named here.
  - **DEC-023's top line** comes to read: "**Partially superseded by [visual-communication:DEC-095-brand-gradients].** Overturned: point 7's "A translucent fill stays", and that a line over such a fill may fade. Under forced colours, a box or an ellipse whose fill is translucent in some key the file holds draws no fill, and a sign takes what an opaque one does. The rest stands."
  - **DEC-023 point 3, "One custom property for each colour role the file paints",** adds: "A paint that draws a gradient in some mode reads a property of its own, which holds each mode's gradient or plain colour" (point 7).
  - **DEC-027 point 6, "What it is evidence of", and its Rationale, "Why both forced palettes for every file",** each drop the translucent fill, and keep the picture (point 5).
  - **DEC-036 point 4** adds: "A translucent sign takes what an opaque one does" (point 5).
  - **DEC-037 point 5, "Its rule under forced colours is the renderer's",** ends: "and the translucent fill draws nothing" (point 5).
  - **DEC-039 point 4's** first sentence adds: "and for each sign, whatever its alpha" (point 5).
  - **DEC-004 point 1, "What the format cannot say",** adds: "A colour's gradient, beside its plain colour, is another" (point 1).
  - **DEC-004 point 8** adds three sentences (point 6):
    - "Declared pairs": "A fill's gradient under a pair is read at every colour it runs through."
    - "Checked as drawn": "Over a gradient or a see-through fill, a text or a sign is measured on its outlines, and the worst point decides."
    - "An order's ends": "Where an end has a gradient, the text lies on that side of every colour it runs through, and the ends' contrast with the ground is read from average colours."
  - **DEC-005 point 6, "One scene for each language",** adds: "So does the gradient of each colour that has one" (point 7).
  - **DEC-005 point 7, "What it holds",** adds: "Of a colour with a gradient it holds the plain colour alone" (point 7).
  - **DEC-032 point 2** gains a bullet: "**Ends with gradients.** The text's rules hold on every colour of both, and the first end's on average colours" (point 6).
  - **DEC-032 point 4** gains a bullet: "**Ends with gradients.** A step mixes them position by position, in the first end's direction, and its line takes its fill's" (points 3 and 4).
  - **DEC-089 point 2, "In the DTCG format",** adds: "A colour's gradient is left out, and reported" (point 7).
  - **DEC-091 point 5** gains a bullet: "**A colour's gradient** is left out, and reported the same way" (point 7).
- **Left as they stand:** [visual-communication:DEC-008-library-role-defaults] point 3 and [visual-communication:DEC-035-component-tokens] point 4. A default holds no value, so only a brand writes a gradient.
- **#4340 builds this record,** with a `minor` changeset, the capability's pages and the check's reach. Before it closes, a person looks at a bent connector with a gradient, and at a PDF with see-through stops in Chrome's reader and in macOS's, where the trial's first form lost them.
- **Left to later records:** free shapes, repetition, shadow, blur, grain, and ornament, whose record may replace the rule for see-through fills under forced colours.
- **Revisit this record** if a component must turn the light on a part, a design with gradients is handed to code, or thin fills side by side lie under a text.
