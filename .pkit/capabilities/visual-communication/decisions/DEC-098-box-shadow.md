---
id: DEC-098
title: A box casts a soft shadow, which the brand gives as a role of its own
status: accepted
date: 2026-12-31
author: Aleš Kalfas <kalfas.ales@gmail.com>
nothing-to-carry-out:
  "7": "It says why nothing released breaks, which no artefact carries."
---

**In plain terms:** a brand may lift its cards a little off the page, by one soft shadow. Say a studio's brand gives a faint one in deep blue, and a stronger one in dark mode. Every card and note then casts it, in a PDF too, with no piece or component edited. A brand that gives none stays flat.

**Given up:**
- **One shadow for each brand.** No dialog floats higher than a card, and no brand turns it off for one component.
- **On a black page** a shadow cannot show.
- **Code gets no shadow yet,** and each code writer reports that.
- **No check measures a text on a shadow.** The reviewer judges a caption close under a card.

## Context

[project-kit#4344](https://github.com/aleskalfas/project-kit/issues/4344) asks for this shadow. Any other blur, a glow or a grain belongs to a drawing ([visual-communication:DEC-097-svg-drawings], Alternatives considered).

DTCG, the format of a brand's files, has a type `shadow`, with the parts of CSS's `box-shadow` ([format](https://www.designtokens.org/tr/2025.10/format/#shadow)). SVG can blur by a filter, and PDF cannot blur.

## Decision

**A brand may give the shared role `stroke.shadow` a shadow, which a box casts where its component says so. Every renderer draws it from gradients, outside the box alone. No brand owes one, and forced colours show none.**

### 1. A brand gives its shadow as one role

- **The role.** The foundations declare `stroke.shadow`, of the type `shadow`.
- **Its value** is DTCG's, one layer or a list, the first on top:

  ```json
  "stroke": {"shadow": {"$type": "shadow", "$value": {
    "color": {"colorSpace": "srgb", "components": [0.07, 0.08, 0.11], "alpha": 0.12},
    "offsetX": {"value": 0, "unit": "px"}, "offsetY": {"value": 4, "unit": "px"},
    "blur": {"value": 10, "unit": "px"}, "spread": {"value": -2, "unit": "px"}
  }}}
  ```

- **An inner shadow,** DTCG's `inset`, is refused. A colour or a length may alias another token, and a colour with a gradient gives its plain colour.
- **Only the foundations declare a role of this type,** for now. One that another library declares fails, as does a component token of this type.

### 2. No brand owes a shadow, and a mode may change its colours

- **No default, and none owed.** Without a value no shadow is drawn, and nothing is at fault.
- **Within one size,** a brand gives it in every value mode or in none, as it does a picture role.
- **A value mode,** such as dark, changes only its colours. One that changes a length or the number of layers fails. One that wants no shadow gives see-through colours. A size may change all of it.
- **The trap:** one given once also stands in high contrast, and in dark, which usually wants a stronger one.

### 3. A box casts it where its component says so

- **`shadow`,** a key of a `box` part, names the role. Nothing else casts one.
- **A box with neither fill nor stroke** may cast, so a card with a bar down its side casts one shadow, of its whole outline.
- **In the starter,** the card and the aside cast it. Every other part stays flat, such as a tag in a card, so none falls inside another.

### 4. It lies just before its box, and shows outside it alone

- **In the drawing order** it comes just before its box, so it may fall on a card drawn earlier.
- **Cut to the outside of the box,** so none shows through a see-through fill.
- **It takes no room.** No frame, formula or layout reads it, so a brand keeps it within its gaps.

### 5. Every renderer draws it from the same gradients

- **The look is `box-shadow`'s,** as near as nine pieces come: a gradient along each edge, one about each corner, and the plain middle. No filter or picture is used.
- **The engine hands a renderer the layers,** resolved in each combination, with the scene, so the seam's version rises once. One shared module lays out the pieces.
- **Each shape carries its own cut,** and no group is added, since the viewing step reads a group's move alone ([visual-communication:DEC-045-svg-reads-cover-and-cut] point 1).
- **A mode swaps its colours** as any paint's. Under forced colours no shadow is drawn.
- **The document of a brand's resolved values** leaves it out, and its version stays. The engine finds that loss in the brand, for each code writer to report.

### 6. The checks read no shadow

- **Contrast** is measured as if there were none, and the check's reach names a text on a shadow as left out ([visual-communication:DEC-063-where-a-check-measures] point 1).
- **Overlaps and near alignment** pass over a box that holds only a shadow.

### 7. No released brand, library or file breaks

No brand owes the role, its group exists, and the key is an addition, so the format number stays ([visual-communication:DEC-003-change-over-time] points 1 and 3). A brand that comes to give a shadow changes a look. One that stops giving it makes a breaking change, since it takes back an exported name, and may make it see-through instead.

## Rationale

**Why gradients.** A PDF needs these pieces anyway, and one geometry keeps every output alike. In a throwaway trial, each output lay within 7 of a colour's 255 steps of Chrome's own `box-shadow`. SVG's filter came as near, but `resvg`, which draws the review's images, took two to four times as long.

**Why a role, when a gradient lies inside its colour.** Held in the colour, a shadow would fall from every box so painted, a tag inside a card among them.

**Why under `stroke`.** A new top group would take a new major of the foundations ([visual-communication:DEC-025-picture-files] point 10). `stroke` already holds what is drawn round a box.

**Why a value mode changes colours alone.** A page draws the pieces once, and a mode swaps only their paints ([visual-communication:DEC-023-html-page-modes] points 3 and 4).

**Why contrast leaves it to the eye.** A card's own text never lies on its shadow. The neutral brand's grey text, at 6.6 to 1 on white, still reads at 5.1 set 8 px below a card with a strong shadow. It falls short of 4.5 only nearer than 4 px, and on light grey at 4 px.

### Alternatives considered

- **Several levels,** such as a card's and a dialog's, by more shared roles, a library's own or component tokens. Rejected for now: no shipped component floats above a card.
- **Shadows for code now.** Rejected for now: it takes a new version of the values document, and no code asks for it.

## Implications

- **Edits to accepted records,** made and accepted with this one, each citing a point here:
  - **[visual-communication:DEC-004-brands-and-notations] points 5 and 7, and [visual-communication:DEC-008-library-role-defaults] points 2, 4 and 5:** no brand owes a shadow role, a new one breaks none, and a brand exports only one it gives.
  - **DEC-004 point 11:** a shadow role with no value is no finding. One given in some value modes alone fails, as does a value axis that changes its lengths or number of layers.
  - **[visual-communication:DEC-005-engine-and-plugins]'s plain terms and points 5, 6 and 7:** a box may name its shadow, which comes with the scene. **Points 7 and 9:** the values document leaves it out, a loss found in the brand.
  - **DEC-023 points 3 and 7:** each colour of a shadow takes its own property, and forced colours draw none.
  - **DEC-025's Rationale, a heading and its text:** a shadow, too, goes without a value.
  - **[visual-communication:DEC-035-component-tokens] points 4 and 9:** no component token is a shadow.
  - **[visual-communication:DEC-046-faults-lower-grades] point 3 and [visual-communication:DEC-067-near-alignment-between-groups] point 6:** the checks of boxes leave out a box that holds only a shadow.
  - **[visual-communication:DEC-089-hand-off-to-code] point 2 and [visual-communication:DEC-091-written-token-files] point 5, its heading too:** tokens for code leave a shadow out, and say so.
  - **[visual-communication:DEC-095-brand-gradients]'s Implications:** a box's shadow is the engine's to draw.
- **Read, and left as they stand:** DEC-004 points 2 and 8, [visual-communication:DEC-018-copy-follows-reader-mode] point 1, DEC-045 and DEC-095 point 6. A mode changes colours alone, contrast counts no shadow, and no group is added.
- **#4344 builds this record,** with a `minor` changeset, the reference, which says how far a shadow reaches, and the reach of the checks of contrast and of boxes. The designer's "Never fake a finish" (`agents/graphic-designer.md`) stops naming a soft shadow. Before it closes, a person looks at one page on the web, as a PDF in Chrome's and macOS's readers, and printed.
- **The neutral brand gets its shadow** in [project-kit#4345](https://github.com/aleskalfas/project-kit/issues/4345), such as with white cards on a light grey page.
- **Revisit this record** if a part must float above a card, a brand must turn the shadow off for one component, a design with one is handed to code, or a text on one is hard to read.
