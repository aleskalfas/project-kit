---
id: DEC-095
title: A brand may give a colour a gradient, which fills take and all else leaves
status: proposed
date: 2026-12-30
author: Aleš Kalfas <kalfas.ales@gmail.com>
nothing-to-carry-out:
  "8": "It says what does not break, so no migration and no major release is owed."
---

**In plain terms:** a brand may give any of its colours a gradient beside the plain colour: a soft change from one colour to the next, straight or round. Say a brand gives its accent, a red, a gradient from deep red to orange. Every box painted in the accent then runs from deep red to orange, in every library's components, with no component edited. A title, an arrow or a thin line in the accent stays the plain red. The check of contrast reads a text against the gradient where the text lies, so white words over the pale orange end are reported, even where they would read well on the plain red. A brand that gives no gradient draws as before.

## Context

A component paints a part by naming a role of the type `color`, and a brand gives the role its value, one flat colour ([visual-communication:DEC-004-brands-and-notations] point 1). [project-kit#4340](https://github.com/aleskalfas/project-kit/issues/4340) asks that a brand can give a gradient there, with no edit to a library's component.

A throwaway trial drew two pages and the starter's `layers` with gradients held inside a colour's value. The starter's stack took them by two changed values. The trial also showed what goes wrong. One gradient did not suit a box and an arrow in the same colour. "Decisions" passed the check on the plain colour, at 5.73 to 1, while the gradient's light end would give 3.15. And see-through shapes kept the brand's colours under *forced colours*, where a reader's system replaces a page's colours with its own.

DTCG, the format of a brand's files, has a type `gradient`: a list of *stops*, each a colour with its position from 0 to 1. It holds no direction and no shape ([format](https://www.designtokens.org/tr/2025.10/format/)).

## Decision

**A brand may write a gradient beside the plain colour, in the colour's own value, with its direction. The fill of a box or an ellipse draws the gradient, and everything else draws the plain colour. The check of contrast measures the gradient where a text lies on it.**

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

- **Its stops** take the form of DTCG's `gradient`: two or more, each position greater than the one before. A stop's colour may be see-through. It may alias a colour, and takes that colour's plain colour.
- **An alias carries it.** A token that aliases this one takes the plain colour and the gradient, unless it holds a gradient of its own. So roles, colour families, component tokens and an order's ends take one with no edit to a library.
- **The plain colour stands for the gradient** wherever none is drawn. The brand's owner chooses it, and no check compares the two.

### 2. The brand gives the direction, as CSS does

- **A straight gradient gives `angle`,** in degrees clockwise from straight up. Its line runs through the middle of the part's frame, as long as CSS's `linear-gradient` makes it. The angle is the one seen on the page, so a wide box and a square one are lit alike.
- **A round gradient gives `center`** in place of `angle`: a point in shares of the part's width and height, which may lie outside the part. It is a circle, and its position 1 falls on the part's farthest corner.
- **Between two stops** the colour runs as an order's steps do, evenly in Oklab ([visual-communication:DEC-032-ordered-colour-steps] point 4). Before the first stop and after the last, the colour stays theirs.

### 3. The fill of a box or an ellipse takes the gradient, and all else the plain colour

- **Each part is filled across its own frame.**
- **The plain colour paints** a text, a sign, the ground behind a run, a line, an arrowhead, an edge and a picture's tint. A thin rule that must fade is drawn as a thin box.

### 4. An order's steps mix the two ends' gradients

- **At each position a stop of either end holds,** a step's gradient takes the mix of the two ends' colours there, by the step's share. So the ends may have different numbers of stops. The step's plain colour is mixed as before.
- **An end with no gradient** counts as one of its plain colour throughout.
- **Two ends that both have one give the same `angle` or the same `center`,** in every combination of modes. Otherwise the brand fails validation, and its steps are drawn plain.

### 5. A mode treats a gradient as part of the colour, and forced colours drop every see-through fill

- **Dark, high contrast and any other mode.** A mode that gives the token a value replaces it whole, so a plain colour there draws flat. A mode that does not name the token keeps its gradient, whose stops follow the mode where they alias colours the mode changes. No mode flattens a gradient by itself.
- **Forced colours, in the HTML page.** A fill with a gradient is opaque where all its stops are, and then takes the reader's background colour and an edge, as a flat one does ([visual-communication:DEC-023-html-page-modes] point 7). A fill that is see-through in any mode the file holds, flat or gradient, draws nothing. A stroke of its own still takes the reader's text colour.

### 6. Contrast is measured on the gradient, where the text lies

- **As drawn.** Where a gradient or a see-through fill lies under any of a run's span on a line, the check measures the span at points spread over its whole box, its corners among them, no further apart than half the run's size. At each point it takes the colour of every fill there, down to the first opaque one, laid over each other as drawn. The worst point decides. A sign is measured the same way over its square.
- **Elsewhere,** over flat opaque fills alone, a span is measured at its middle, as before. A text over a picture stays a reviewer's to judge.
- **A brand's declared pairs.** The upper colour of a pair is read as its plain colour. The lower is read at every colour its gradient runs through, and the worst decides, since the pair promises the text anywhere on that ground. A see-through one is left to the check as drawn, as before.
- **An order's text** lies on one side of every colour of both ends' gradients. Which end stands out most is read from the plain colours.

### 7. Each renderer draws a gradient, and code gets the plain colour

- **The SVG, HTML and PDF renderers draw it alike,** see-through stops included, as vectors. The engine hands them plain sRGB stops, cut finely enough that none mixes colours of its own. The SVG file and the HTML page that switch modes hold each mode's gradient. A renderer whose medium has no gradient draws the plain colour, and reports the loss.
- **A gradient comes with the scene's values,** as an order's step does. The document of a brand's resolved values holds the plain colour alone, so its version stays, and the seam's rises once ([visual-communication:DEC-005-engine-and-plugins] points 7 and 8).
- **Every code writer writes the plain colour,** the CSS, JSON and DTCG writers alike, and each role whose gradient is left out is reported as approximated. A program that makes a picture gets the plain colour too.
- **An export goes stale when a gradient it draws changes.** A colour with no gradient counts as it did.

### 8. No released brand, library or file breaks

A gradient given, changed or dropped is a changed value, which breaks no released brand (DEC-004 point 5). The key is an addition, so the format number stays ([visual-communication:DEC-003-change-over-time] points 1 and 3). A piece whose brand gives no gradient draws as before, but for its see-through fills under forced colours (point 5). A text over a see-through fill may meet a finding it did not meet at its middle alone (point 6).

## Rationale

**Why inside the colour.** Every role, alias, family and default that leads to a colour today leads to its gradient with nothing added, which is what the trial showed. A mode may change only colours and pictures, and this is a colour. The cost is a form of our own: another DTCG tool reads the plain colour and passes the gradient by.

**Why the brand gives the direction, as an angle.** A library's component stays unedited, and the light is part of a brand's look. The trial gave two points in shares of the frame, which lights a wide box and a square one at different angles. An angle is one number and does not. CSS's meaning is documented, known to designers, and could be written out as code one day.

**Why only fills.** One role paints boxes, lines and letters, and one gradient does not suit all three. The plain colour is the safe reading for a thin mark, which must be seen along its whole length. The cost: an arrow that fades from its tail, as on one of the trial's pages, is not drawn yet.

**Why see-through fills vanish under forced colours.** The reader asked for their own colours, and a see-through shape painted in one of those would either hide what lies under it or tint it. The cost: a see-through shape that carries meaning, a sign included, is lost there unless it has a stroke.

**Why flat opaque fills are measured as before.** Points spread everywhere would judge every flat piece anew, for a fault this record does not concern.

### Alternatives considered

- **DTCG's `gradient` type for the token.** Rejected: a default and an alias keep their role's type, so no role typed `color` could take one, and each library's component would need an edit. It also holds no direction. Its stops are used as they are.
- **Roles of their own for gradients,** beside the colour roles. Rejected: every component would have to name them, and a new top group of shared roles breaks the foundations (DEC-004 point 5).
- **The component gives the direction,** or the page one light. Rejected for now: the first edits every component, and the second adds a setting to do what a brand does by using one angle.
- **A line takes the gradient along itself,** as in the trial. Rejected for now: the trial's arrow then needed a role of its own, and every library's connector would change with a brand's accent.
- **The nearer end's gradient, where two ends differ in stops.** Rejected: the steps would jump halfway down the stack.
- **A pair judged on the plain colour alone.** Rejected: it would pass a ground whose light end fails.
- **Gradients written out to code now.** Rejected for now: no design with one has been handed to code.

## Implications

- **Edits to accepted records,** made once this record is accepted, and accepted with it. Each but DEC-023's top line ends "(refinement per [visual-communication:DEC-095-brand-gradients])", with the point named here.
  - **DEC-023's top line** comes to read: "**Partially superseded by [visual-communication:DEC-095-brand-gradients].** Overturned: point 7's "A translucent fill stays", and that a line over such a fill may fade. Under forced colours a fill that is translucent in some key the file holds draws nothing. The rest stands."
  - **DEC-023 point 3, "One custom property for each colour role the file paints",** adds: "A fill whose role has a gradient in some mode reads a property of its own, which holds each mode's gradient, or the plain colour where that mode has none" (point 7).
  - **DEC-004 point 1, "What the format cannot say",** adds: "A colour's gradient, beside its plain colour, is another" (point 1).
  - **DEC-004 point 8, "Declared pairs",** adds: "A gradient under a pair is read at every colour it runs through" (point 6).
  - **DEC-004 point 8, "Checked as drawn",** adds: "Where a gradient or a see-through fill lies under a text or a sign, it is measured at points spread over its whole box, and the worst decides" (point 6).
  - **DEC-004 point 8, "An order's ends",** adds: "Where an end has a gradient, the text lies on that side of every colour the gradient runs through, the ends' contrast with the ground is read from their plain colours, and two ends that both have one give it the same direction" (points 4 and 6).
  - **DEC-005 point 6, "One scene for each language",** after "which the engine spreads at the scene's size", adds: ", and the gradient of each colour that has one" (point 7).
  - **DEC-005 point 7, "What it holds",** adds: "Of a colour with a gradient it holds the plain colour alone. The gradient comes with the scene, and a code writer reports it as a loss" (point 7).
  - **DEC-032 point 2** gains a bullet: "**Ends with gradients.** The text's rules hold on every colour of both ends' gradients, and the first end's on the plain colours" (point 6).
  - **DEC-032 point 4** gains a bullet: "**Ends with gradients.** A step mixes the two ends' gradients position by position, and its plain colour as any step's" (point 4).
  - **DEC-089 point 2, "In the DTCG format",** adds: "A colour's gradient is left out and reported, and code reads its plain colour" (point 7).
  - **DEC-091 point 5** gains a bullet: "**A colour's gradient** is left out, the token keeping its plain colour, and is reported the same way" (point 7).
- **Read against this record, and left as they stand:**
  - DEC-003 point 3, since every file written before still reads as it did.
  - [visual-communication:DEC-008-library-role-defaults] point 3 and [visual-communication:DEC-035-component-tokens] point 4: a default aliases a role of its own type and never holds a value, so a library but a brand writes no gradient.
  - [visual-communication:DEC-025-picture-files] and [visual-communication:DEC-057-own-axis-prefix]: a picture takes none, and an axis of a brand's own changes one as it changes a colour.
  - [visual-communication:DEC-039-forced-colours-grounds-and-edges] points 1 to 4: an opaque gradient takes the edge they give an opaque fill.
- **#4340 builds this record,** with a `minor` changeset, the capability's pages and the reach the check of contrast states. Before it closes, a person looks at a PDF with see-through stops in macOS's reader, where the trial's first form lost them, and in Chrome's.
- **Left to later records:** free shapes, repetition, shadow, blur and grain. The record that adds a free shape says whether its fill takes a gradient.
- **Revisit this record** if a brand needs a line or an edge that fades, a component must turn the light on one of its parts, a design with gradients is handed to code, or a see-through shape lost under forced colours turns out to carry meaning.
