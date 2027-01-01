---
id: DEC-100
title: A brand may give one colour as glass, which blurs what lies behind a box
status: proposed
date: 2027-01-01
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a brand may have one glass. Say Tide and Tower's brand gives it as a violet you can see through, and blurs what lies behind. The button "Join a table" then lies on the sea like a pane, with the waves soft beneath it. A PDF cannot blur, so there the button is plain violet. A brand that gives no glass draws the button as any surface.

**Given up:** a second glass in one brand, and a check that measures a text on the glass itself.

## Context

[project-kit#4453](https://github.com/aleskalfas/project-kit/issues/4453) asks for pages at the level of three trial pages, whose buttons, cards and bar are of glass. Nothing the engine draws blurs what lies behind it, and DTCG, the format of a brand's files, has no form for it.

The starter's button paints its box with its colour family's fill, `:colour.fill`, and `roles.yaml` gives a family only a fill, a line and a text. So a new role alone would reach no button.

## Decision

**The foundations declare one colour role, `family.glass`, which a brand may give a blur and a see-through tint beside its plain colour. A box filled with it is glass in the HTML page, and plain everywhere else. The neutral brand has none.**

### 1. Glass is one colour role, plain by default

- **The role.** `family.glass`, a colour. Its path lies in the group of the colour families, as an order's roles do, and it belongs to none of them, so no concept maps to it.
- **Its default** aliases `surface`, so the neutral brand has no glass, and no released brand breaks.
- **Its value** is an opaque plain colour, with a `glass` key beside it in the capability's extension point, as a gradient lies ([visual-communication:DEC-095-brand-gradients] point 1). The key holds a `blur`, a length, and a `tint`, a see-through colour. A token that holds it holds no gradient.
- **No other token may hold the key.**
- **A mode that gives the role a value** replaces it whole. So high contrast may take a plain colour.

### 2. A component names the role, and an alias carries it

- **A component** names it as a box's fill. Any other use, such as an edge or a text, takes the plain colour.
- **An alias carries the glass,** as it carries a gradient. So where a brand gives a library's role, a component token or a family's fill as an alias of this role, what that paints is glass too.
- **The starter's button** gains an option, `fill: [family, glass]`. With `glass`, its box takes the role, and its sign and its label take `text-primary`. Without it the button stays as it is.
- **A disabled button** keeps its family's fill, its sign and label in the family's text, since the neutral fill is what shows it cannot be pressed. For that, a state may also set the word of an option, which holds over the word the content gives.
- **The starter's card** gains the word `glass` in its option `fill`. Its box takes the role, and the rest is as on a plain card.

### 3. Only the HTML page draws it

- **On a screen** the page blurs all that lies behind the box, and lays the tint over it. So the box is a layer of its own.
- **The plain colour** stands in print, in a browser that cannot blur, and under forced colours, where it is treated as any opaque fill.
- **The SVG and PDF renderers and code** take the plain colour too, and report glass as approximated.

### 4. Contrast is measured on the plain colour

The check's reach says so ([visual-communication:DEC-063-where-a-check-measures] point 1), and the reviewer judges a text on the glass itself.

## Rationale

**Why a colour, and not a type of its own, as a shadow is.** An output that cannot blur still needs something to paint.

**Why not a key any colour may hold.** Every box in that colour would turn to glass, a tag inside a card among them.

**Why a path among the families.** A new top group would break the foundations, which are released ([visual-communication:DEC-025-picture-files] point 10).

**Why contrast is measured on the plain colour.** What lies behind glass is often a picture, over which no check measures a text, and no check computes a blur. The plain colour is what print and a browser that cannot blur show, so a text must read on it in any case. The cost: a text that reads there and fades on the glass passes the check, and is left to the reviewer.

**Why an option of the button.** A component token cannot stand for a part painted from its colour family ([visual-communication:DEC-035-component-tokens] point 3), and a family of glass would join those that tell concepts apart.

## Implications

- **Edits to accepted records,** made once this record is accepted. Each ends "(refinement per [visual-communication:DEC-100-glass-role])", with the point named here.
  - **[visual-communication:DEC-004-brands-and-notations] point 1,** "What the format cannot say", adds: "The blur and the tint of glass, beside its plain colour, are another" (point 1).
  - **DEC-004 point 8,** "Checked as drawn", adds: "A text or a sign on glass is measured on its plain colour" (point 4).
  - **[visual-communication:DEC-005-engine-and-plugins]'s plain terms, its point 5,** "Values stay roles", **its point 6,** "One scene for each language", **and its point 7,** "Who reads it", each add after the sentence on a box's shadow: "So do the blur and the tint of glass" (point 3).
  - **DEC-005 point 7,** "What it holds", adds: "Of glass it holds the plain colour alone" (point 3).
  - **DEC-005 point 9,** "Losses are known before a plugin runs", adds: "So is glass" (point 3).
  - **[visual-communication:DEC-020-html-page-drawing] point 1,** "Boxes, ellipses, lines and pictures lie in layers", adds: "A box of glass is a layer of its own" (point 3).
  - **DEC-020 point 3,** "The renderer walks the page's tree in order": "Each run of shapes between two texts is one layer" gains "split where a box of glass lies in it, which is a layer of its own" (point 3).
  - **[visual-communication:DEC-022-web-site-and-parts] point 6,** "States as colours", adds: "A state may also set the word of one of its component's options" (point 2). Its Rationale, "Why colours that say what a part is": "nothing a component chooses with reads a state" gains "though a state may set an option's word" (point 2).
  - **[visual-communication:DEC-023-html-page-modes] point 3,** "One custom property for each colour role the file paints", adds: "So do the blur and the tint of glass" (point 3).
  - **DEC-023 point 7,** "Under forced colours", adds: "Glass counts as its plain colour" (point 3).
  - **[visual-communication:DEC-026-html-page-print] point 5,** "The rest is as on screen", adds: "Glass is not, and prints as its plain colour" (point 3).
  - **[visual-communication:DEC-089-hand-off-to-code] point 2,** "In the DTCG format", adds: "Glass is approximated by its plain colour, and reported" (point 3).
  - **[visual-communication:DEC-091-written-token-files] point 5** gains a bullet: "**The blur and the tint of glass** are left out, reported as approximated by the plain colour" (point 3).
  - **DEC-095's Implications,** "Left to later records", adds after the sentence on a box's shadow: "So is the blur of glass" (point 1).
  - **[visual-communication:DEC-097-svg-drawings]'s Alternatives considered,** "The engine learns masks, noise, blur and blending", adds: "So does glass" (point 3).
- **Read, and left as they stand:** DEC-020 points 4 and 6, and [visual-communication:DEC-037-text-the-page-hides], since they read a box of glass as they read any layer. So is DEC-001 point 6, which already gives a state its look through roles of any kind.
- **The seam's version rises once** (DEC-005 point 8), together with [visual-communication:DEC-099-made-scenes] where both ship in one release.
- **The Task that builds the first 3D scene's page builds it,** with the two options, the capability's pages and a `minor` changeset.
- **Revisit this record** if a brand needs a second glass, or a design with glass is handed to code.
