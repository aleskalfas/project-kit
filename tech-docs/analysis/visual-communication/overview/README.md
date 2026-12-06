# Overview of the analysis of visual-communication

<!-- pkit:overview reads=5 fingerprint=sha256:d6ca733c6c44ae96cb097c0622bf239744000cb7ff7e3191654d81384532079c -->

[Visual work keeps its content and its look as data, and renderers only project it](../../../../.pkit/capabilities/visual-communication/decisions/DEC-001-visual-communication-discipline.md).

This analysis describes what visual-communication does: who uses it, what they do with it, and what it must meet. It builds on the analysis of core.

## Areas

### 010-make

Make each piece, such as a deck or a figure in a documentation page, from library components and content of its own, so nothing made once is made again.

**Builds on:** no other area.

**Its requirements:** none.

**Its use cases:**

- [UC-093 — Build a presentation from library components](../use-case-model/use-cases/010-make/UC-093-build-presentation.md)
- [UC-094 — Put a figure in a documentation page](../use-case-model/use-cases/010-make/UC-094-put-figure-in-page.md)
- [UC-095 — Draw several views of one system from one model](../use-case-model/use-cases/010-make/UC-095-draw-views-of-system.md)
- [UC-096 — Add a new kind of visual to a piece as data](../use-case-model/use-cases/010-make/UC-096-add-visual-as-data.md)
- [UC-097 — Put a picture that a program makes in a piece](../use-case-model/use-cases/010-make/UC-097-put-produced-picture.md)
- [UC-111 — Have a piece designed and judged by the principles of visual communication](../use-case-model/use-cases/010-make/UC-111-have-piece-designed-and-judged.md)

**Its journeys:**

- [JRN-010 — Give a talk in two languages and hand out its slides](../use-case-model/journeys/JRN-010-give-talk.md)
- [JRN-011 — Move a local component into a library](../use-case-model/journeys/JRN-011-move-component-into-library.md)

### 020-build-libraries

Build the libraries pieces are made from, and carry their look into code, so all share one look and take each improvement only on purpose.

**Builds on:** [010-make](#010-make).

**Its requirements:** none.

**Its use cases:**

- [UC-103 — Improve a library component without breaking a piece](../use-case-model/use-cases/020-build-libraries/UC-103-improve-library-component.md)
- [UC-104 — Add a kind of piece the capability does not ship](../use-case-model/use-cases/020-build-libraries/UC-104-add-kind-of-piece.md)
- [UC-105 — Make a brand with modes on the axes it needs](../use-case-model/use-cases/020-build-libraries/UC-105-make-brand.md)
- [UC-106 — Build a brand on another brand](../use-case-model/use-cases/020-build-libraries/UC-106-build-brand-on-brand.md)
- [UC-107 — Use a brand's values in code](../use-case-model/use-cases/020-build-libraries/UC-107-use-brand-in-code.md)
- [UC-109 — Take in a library another project shares](../use-case-model/use-cases/020-build-libraries/UC-109-take-in-shared-library.md)
- [UC-110 — Add a library component and mark it stable](../use-case-model/use-cases/020-build-libraries/UC-110-add-library-component.md)

**Its journeys:**

- [JRN-011 — Move a local component into a library](../use-case-model/journeys/JRN-011-move-component-into-library.md)

### 030-draw-and-hand-out

Draw a piece in each brand, mode, language and renderer it needs, hand it out as files, and take back what people change where it is drawn.

**Builds on:** [010-make](#010-make) and [020-build-libraries](#020-build-libraries).

**Its requirements:** none.

**Its use cases:**

- [UC-098 — Give a piece another brand or another mode](../use-case-model/use-cases/030-draw-and-hand-out/UC-098-switch-brand-or-mode.md)
- [UC-099 — Draw a piece through another renderer](../use-case-model/use-cases/030-draw-and-hand-out/UC-099-draw-through-renderer.md)
- [UC-100 — Take back what people changed where a piece is drawn](../use-case-model/use-cases/030-draw-and-hand-out/UC-100-take-back-edits.md)
- [UC-101 — Give a piece in a second language](../use-case-model/use-cases/030-draw-and-hand-out/UC-101-give-second-language.md)
- [UC-102 — Hand out a piece as a PDF for each language](../use-case-model/use-cases/030-draw-and-hand-out/UC-102-hand-out-pdf.md)
- [UC-115 — Hand out several pieces as a series read in order](../use-case-model/use-cases/030-draw-and-hand-out/UC-115-hand-out-series.md) ([not built yet](#not-built-yet): step 1, step 2, step 4, variant 1a, variant 4a, variant 5a, variant 5b, variant 5c)

**Its journeys:**

- [JRN-010 — Give a talk in two languages and hand out its slides](../use-case-model/journeys/JRN-010-give-talk.md)

### 040-draw-for-capabilities

Draw what another capability shows in the look of the project's libraries, with what they do not cover drawn the capability's own way.

**Its requirements:** none.

**Its use cases:**

- [UC-108 — Have another capability's diagrams drawn in my libraries' look](../use-case-model/use-cases/040-draw-for-capabilities/UC-108-draw-capability-visuals.md)

**Its journeys:** none.

## Reference

### Who takes part

| Actor | Who they are | Areas they act in |
| --- | --- | --- |
| core:ACT-adopter — Adopter | An actor of the analysis of core, which the head of the [glossary](../glossary.md) lists. | [040-draw-for-capabilities](#040-draw-for-capabilities) |
| core:ACT-ai-agent — AI agent | An actor of the analysis of core, which the head of the [glossary](../glossary.md) lists. | [010-make](#010-make), [020-build-libraries](#020-build-libraries), [030-draw-and-hand-out](#030-draw-and-hand-out) |
| core:ACT-developer — Developer | An actor of the analysis of core, which the head of the [glossary](../glossary.md) lists. | [010-make](#010-make), [020-build-libraries](#020-build-libraries), [030-draw-and-hand-out](#030-draw-and-hand-out), [040-draw-for-capabilities](#040-draw-for-capabilities) |
| core:ACT-operator — Operator | An actor of the analysis of core, which the head of the [glossary](../glossary.md) lists. | [030-draw-and-hand-out](#030-draw-and-hand-out) |

### Concepts

The [glossary](../glossary.md) defines each term.

### Journeys

#### [JRN-010 — Give a talk in two languages and hand out its slides](../use-case-model/journeys/JRN-010-give-talk.md)

```mermaid
flowchart LR
  accTitle: JRN-010 — Give a talk in two languages and hand out its slides
  accDescr: The flow of JRN-010: core:ACT-developer takes 5 steps in order, UC-093, UC-101, UC-099, UC-100, UC-102.
  core_ACT_developer["core:ACT-developer"]
  step_1(["1. UC-093 — Build a presentation from library components"])
  step_2(["2. UC-101 — Give a piece in a second language"])
  step_3(["3. UC-099 — Draw a piece through another renderer"])
  step_4(["4. UC-100 — Take back what people changed where a piece is drawn"])
  step_5(["5. UC-102 — Hand out a piece as a PDF for each language"])
  core_ACT_developer --> step_1
  step_1 --> step_2
  step_2 --> step_3
  step_3 --> step_4
  step_4 --> step_5
```

#### [JRN-011 — Move a local component into a library](../use-case-model/journeys/JRN-011-move-component-into-library.md)

```mermaid
flowchart LR
  accTitle: JRN-011 — Move a local component into a library
  accDescr: The flow of JRN-011: core:ACT-developer takes 3 steps in order, UC-096, UC-110, UC-093.
  core_ACT_developer["core:ACT-developer"]
  step_1(["1. UC-096 — Add a new kind of visual to a piece as data"])
  step_2(["2. UC-110 — Add a library component and mark it stable"])
  step_3(["3. UC-093 — Build a presentation from library components"])
  core_ACT_developer --> step_1
  step_1 --> step_2
  step_2 --> step_3
```

### Not built yet

What the use cases describe and the system does not do yet, each with the record that decides it and the issue that tracks it (software-analysis DEC-001 point 1):

- [UC-115 — Hand out several pieces as a series read in order](../use-case-model/use-cases/030-draw-and-hand-out/UC-115-hand-out-series.md): step 1, decided by `visual-communication:DEC-085#1`, tracked in `#3857`
- [UC-115 — Hand out several pieces as a series read in order](../use-case-model/use-cases/030-draw-and-hand-out/UC-115-hand-out-series.md): step 2, decided by `visual-communication:DEC-085#2`, tracked in `#3856`
- [UC-115 — Hand out several pieces as a series read in order](../use-case-model/use-cases/030-draw-and-hand-out/UC-115-hand-out-series.md): step 4, decided by `visual-communication:DEC-085#3`, tracked in `#3858`
- [UC-115 — Hand out several pieces as a series read in order](../use-case-model/use-cases/030-draw-and-hand-out/UC-115-hand-out-series.md): variant 1a, decided by `visual-communication:DEC-085#5`, tracked in `#3856`
- [UC-115 — Hand out several pieces as a series read in order](../use-case-model/use-cases/030-draw-and-hand-out/UC-115-hand-out-series.md): variant 4a, decided by `visual-communication:DEC-085#3`, tracked in `#3859`
- [UC-115 — Hand out several pieces as a series read in order](../use-case-model/use-cases/030-draw-and-hand-out/UC-115-hand-out-series.md): variant 5a, decided by `visual-communication:DEC-085#1`, tracked in `#3857`
- [UC-115 — Hand out several pieces as a series read in order](../use-case-model/use-cases/030-draw-and-hand-out/UC-115-hand-out-series.md): variant 5b, decided by `visual-communication:DEC-085#4`, tracked in `#3861`
- [UC-115 — Hand out several pieces as a series read in order](../use-case-model/use-cases/030-draw-and-hand-out/UC-115-hand-out-series.md): variant 5c, decided by `visual-communication:DEC-085#4`, tracked in `#3857`

### Diagrams

`pkit analysis diagram --analysis visual-communication` prints this analysis's diagrams from the working tree. Its subjects are `use-cases`, `journeys`, `requirements` and `chain`, or a journey's or a requirement's id.

---

The command `pkit analysis overview` writes this page from the analysis. Change the analysis, never this page (software-analysis DEC-003 point 8).
