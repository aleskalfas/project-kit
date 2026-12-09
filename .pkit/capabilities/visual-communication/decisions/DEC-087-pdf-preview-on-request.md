---
id: DEC-087
title: A render draws a PDF preview when asked, and records no export
status: proposed
date: 2026-12-09
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a person can ask a render for a PDF, `pkit visual render <piece> --pdf`, to review a piece as a PDF before anything is handed out. Beside the SVG previews, the render then draws one PDF for each language and combination of modes, in the same previews folder. It is a preview: it takes no number, writes nothing to the record of exports, and is never committed, so no library version counts as handed out. It fills a version's number and date as the next export would, as every preview does. Any piece may draw one, whether or not it exports PDF. The render prints what the PDF renderer lost, and every render replaces the piece's previews whole, a PDF among them. A render not asked for a PDF stays as it is.

## Context

The only way to get a PDF of a piece is an export, which takes a number and keeps the version in the piece's record of exports ([visual-communication:DEC-006-work-outside-the-engine-and-outputs] point 7). The designer counts every version an export in that record was made under as handed out, and never changes it again ([visual-communication:DEC-079-designer-releases-own-library] point 2). So a PDF made only to review a piece freezes each library version not yet released that the piece's lock names. Drawing the project's first brand met this: no PDF could be reviewed without freezing a brand still being made ([project-kit#3612](https://github.com/aleskalfas/project-kit/issues/3612), from [project-kit#3603](https://github.com/aleskalfas/project-kit/issues/3603)).

What holds already:
- **A preview** is a render for a person to look at. It takes no number and is never committed (DEC-006 point 7). It lies in a folder local to each clone ([visual-communication:DEC-002-files-and-validation] point 1).
- **A preview shows the facts of the next export.** Where a component shows a version's number or its date, a preview fills them as this clone's next export would, or takes the stand-ins where it cannot read the next number, and a final piece's preview takes them always ([visual-communication:DEC-016-what-an-export-reads] point 5, [visual-communication:DEC-017-final-and-published-states]).
- **Previews are drawn by the SVG renderer,** and the capability's reference says that previews stay SVG.
- **What a renderer leaves out of a reader's side** is reported by format: a format read whole, such as SVG, reports none of it, and the PDF format is not read whole ([visual-communication:DEC-033-structure-for-readers] point 9).
- **The check's losses** come from the SVG renderer and the renderer of each format the piece exports, read from their declarations, so the same files give the same answer on every machine.

## Decision

**A render asked for a PDF draws one PDF preview for each language and combination of modes, beside its SVG previews, with the PDF renderer. A PDF preview is a preview: it takes no number, writes nothing to the record of exports and is never committed. Any piece may draw one. The render prints its losses, and keeps none. Every render replaces the piece's previews whole.**

### 1. A render draws a PDF preview when asked

- **On request.** A render asked for a PDF, by the render command's `--pdf`, draws a PDF preview for each language and each combination of modes the piece names, beside the SVG previews, from the same scenes. Each holds every page in order, as a PDF export does.
- **Where.** In the piece's previews folder, named as an SVG preview is with no page's number and `pdf` for its extension, such as `deck.en.default.pdf`. The name carries no version's number.
- **A render not asked for one** draws, writes and prints what it did before.

### 2. A PDF preview is a preview, never an export

- **No number and no record.** It takes no number, writes nothing to the record of exports and makes no current copy. So no library version its lock names counts as handed out (DEC-079 point 2).
- **Never committed.** It lies in the clone's local folder, as every preview does (DEC-002 point 1).
- **The facts of the next export.** It fills a version's number and date as the SVG previews of the same render do: as this clone's next export would, or with the stand-ins where it cannot read the next number, and always on a final piece (DEC-016 point 5, DEC-017).

### 3. Any piece may draw one

A piece need not export PDF to draw a PDF preview. Which formats a piece exports says what it is handed out as, and a preview is not handed out.

### 4. The render prints the PDF renderer's losses, and keeps none

- **Printed.** The render prints each loss the PDF renderer reports, found before it draws or while it draws, that the piece does not accept, as it prints the SVG renderer's. A loss is accepted for the PDF renderer as for any renderer, in the piece's accepted losses.
- **The reader's side by format.** The PDF format is not read whole, so what the PDF renderer reports lost of a reader's side it reports in a preview as in an export (DEC-033 point 9).
- **Kept nowhere.** The findings record and the check stay as they are without the flag: their losses come from the SVG renderer and the formats the piece exports. So the same files still give the same answer, whoever asked for a PDF.

### 5. Every render replaces the piece's previews whole

A render replaces every preview of the piece from before, a PDF among them, whether or not it was asked for one. So a PDF in the previews folder was always drawn by the latest render, and a render not asked for one leaves none.

## Rationale

**Why a preview, and not an export.** What freezes a library version is a version kept in the record of exports (DEC-079 point 2). A preview writes no record, takes no number and reaches nobody else, so it freezes nothing. A person reviewing the PDF still sees what the export would show, since the PDF renderer draws it from the same scenes with the same facts filled.

**Why on request.** A PDF costs a second renderer's run over every language and combination. A render runs at every turn of the build loop, and most turns need only the SVG previews.

**Why any piece.** A person may review a piece in print before deciding that it exports PDF. Holding the preview to the declared formats would ask them to declare a format first, for a file nobody hands out.

**Why its losses are printed.** The person asked for this file to review it, so they need to know what it dropped, such as a font it could not embed or a page drawn smaller. DEC-033 already reports by format, not by preview and export, so the PDF's losses follow from its format. They are printed and not kept, since a shared answer cannot depend on a flag one person passed.

**Why every render replaces them.** A PDF left beside fresh SVG previews would show an older piece under the same name, with nothing to say so.

### Alternatives considered

- **A render that always draws a PDF where the piece exports PDF.** Rejected. Every render would pay for it, though most turns of the loop need only the SVG previews.
- **An export that skips the record.** Rejected. An export is by definition numbered and recorded, and one that is not would make "export" mean two things.
- **The viewing step drawing through the PDF renderer.** Rejected. The viewing step writes images to read, not a file to review.
- **A new command for a proof.** Rejected. It adds a command for what one flag of the render does.
- **A PDF preview only for a piece that exports PDF.** Rejected, for the reason above.
- **A PDF preview that reports no losses,** as the SVG renderer's format reports none of a reader's side. Rejected. That rests on the SVG format being read whole, which the PDF format is not, and a person reviewing a PDF would not learn what it dropped.
- **A plain render that leaves a PDF preview from before.** Rejected, for the reason above.

## Implications

- **Edit to an accepted record,** made in place once this record is accepted, and citing it. Accepting this record accepts it (COR-066 point 5).
  - **The record of work outside the engine and outputs, point 7, "Previews are not exports".** It reads: a render made for a person to look at takes no number, writes nothing to the record of exports and is never committed, whether it draws SVG or, when asked, PDF (refinement per [visual-communication:DEC-087-pdf-preview-on-request]).
- **These need no edit:**
  - The record of what an export reads, point 5. Its rule on what a preview fills reads every preview, a PDF one among them.
  - The record of a piece's structure for readers, point 9 and its Rationale. It reports by format, and its Rationale's "the SVG renderer draws the previews of every piece" stays true, since every render still draws them.
  - The record of the designer's release, point 2. It counts a version as handed out by the record of exports, which a preview never writes.
  - The record of files and validation, point 1, and the record of final and published states. Each says where a preview lies and what it fills, and holds for a PDF one.
- **The change that builds the flag** carries out every point. The capability's reference changes with it: the render command in the README, the Previews section and the PDF renderer's "previews stay SVG" in the outputs page, and the clone's local folder in the files page.
