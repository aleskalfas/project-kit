---
id: DEC-087
title: A render draws a PDF preview when asked, and records no export
status: accepted
date: 2026-12-09
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a person can ask a render for a PDF, `pkit visual render <piece> --pdf`, to review a piece as a PDF before anything is handed out. The render then draws one PDF for each language and combination of modes, beside the SVG previews. It is a preview: it takes no number, writes nothing to the record of exports and is never committed, so no library version counts as handed out. It shows the next export's number and date, as every preview does, so it is marked as a preview twice: `preview` in its file name, and an entry in the file's own data. Neither changes what is drawn. Any piece may draw one. The render prints what the PDF renderer lost. Every render replaces the previews whole, so a later render without the flag removes the PDF, and says so.

## Context

The only way to get a PDF of a piece is an export, which takes a number and keeps the version in the piece's record of exports ([visual-communication:DEC-006-work-outside-the-engine-and-outputs] point 7). The designer counts every version an export in that record was made under as handed out, and never changes it again ([visual-communication:DEC-079-designer-releases-own-library] point 2). So a PDF made only to review a piece freezes each library version not yet released that the piece's lock names. Drawing a project's first brand met this: no PDF could be reviewed without freezing a brand still being made ([project-kit#3612](https://github.com/aleskalfas/project-kit/issues/3612), from [project-kit#3603](https://github.com/aleskalfas/project-kit/issues/3603)).

What holds already:
- **A preview** is a render for a person to look at. It takes no number and is never committed (DEC-006 point 7). It lies in a folder local to each clone ([visual-communication:DEC-002-files-and-validation] point 1).
- **A preview shows the facts of the next export.** Where a component shows a version's number or its date, a preview fills them as this clone's next export would. Where it cannot read the next number, it takes the stand-ins, and a final piece's preview takes them always ([visual-communication:DEC-016-what-an-export-reads] point 5, [visual-communication:DEC-017-final-and-published-states] point 3).
- **Previews are drawn by the SVG renderer,** and the outputs page says, in "The PDF renderer", that previews stay SVG.
- **An exported PDF's name** carries its version's number, such as `deck.v1.en.default.pdf`. A published piece's current copy takes that name without the number, `deck.en.default.pdf`. The PDF renderer writes no date, so the same scene gives the same bytes (the outputs page, "Exports", "The current copy" and "The PDF renderer").
- **What a renderer leaves out of a reader's side** is reported by format. A format read whole, such as SVG, reports none of it, and the PDF format is not read whole ([visual-communication:DEC-033-structure-for-readers] point 9).
- **The check's losses** come from the SVG renderer and from the renderer of each format the piece exports, read from their declarations. So the same files give the same answer on every machine (the checks page, its Losses row). A piece that exports PDF has the PDF renderer's losses there already.

## Decision

**A render asked for a PDF draws one PDF preview for each language and combination of modes, beside its SVG previews. A PDF preview takes no number, writes nothing to the record of exports and is never committed. It is marked as a preview in its name and in its own data. Any piece may draw one. The render prints its losses, and the flag adds nothing to what is kept. Every render replaces the piece's previews whole, and a render the PDF renderer fails writes nothing.**

### 1. A render draws a PDF preview when asked

- **On request.** A render asked for a PDF, by the render command's `--pdf`, draws a PDF preview for each language and each combination of modes the piece names, beside the SVG previews, from the same scenes. Each holds every page in order, as a PDF export does.
- **Where.** In the piece's previews folder, with the extension `pdf` (point 2 gives its name).
- **A render not asked for one** draws the SVG previews alone, and removes any PDF preview in the folder, saying so (point 5).

### 2. A PDF preview is a preview, never an export

- **No number and no record.** It takes no number, writes nothing to the record of exports and makes no current copy. So no library version its lock names counts as handed out (DEC-079 point 2).
- **Never committed.** It lies in the clone's local folder, as every preview does (DEC-002 point 1).
- **The facts of the next export.** It fills a version's number and date as the SVG previews of the same render do: as this clone's next export would, or with the stand-ins where it cannot read the next number, and always on a final piece (DEC-016 point 5, DEC-017 point 3).
- **Marked in its name.** Its name holds the word `preview` where an export's name holds its version's number: `<piece>.preview.<language>.<key>.pdf`, such as `deck.preview.en.default.pdf`. So it never takes an export's name or a current copy's.
- **Marked in its own data.** The file's own data, where it names its language and its renderer, also says that it is a preview of the piece. This changes nothing drawn, and it keeps the preview's bytes apart from any export's.

### 3. Any piece may draw one

A piece need not export PDF to draw a PDF preview. Which formats a piece exports says what it is handed out as, and a preview is not handed out.

### 4. The render prints the PDF renderer's losses, and the flag adds nothing to what is kept

- **Printed.** The render prints each loss the PDF renderer reports, found before it draws or while it draws, as it prints the SVG renderer's.
- **Accepted only where the piece exports PDF.** A known loss is accepted only where its output is declared ([visual-communication:DEC-005-engine-and-plugins] point 9). So a piece that exports PDF accepts the PDF renderer's losses in its accepted losses, and the render leaves those out. For a piece that does not export PDF, the render prints every loss of the PDF renderer, unfiltered. So the committed `piece.yaml` says nothing for a renderer that only the flag uses.
- **The reader's side by format.** The PDF format is not read whole, so what the PDF renderer reports lost of a reader's side it reports in a preview as in an export (DEC-033 point 9).
- **Nothing added to what is kept.** The findings record and the check stay as they are without the flag. Their losses come from the SVG renderer and the formats the piece exports (the checks page, its Losses row), so a preview's losses are never counted. A piece that exports PDF has its PDF losses there already. So the same files still give the same answer, whoever asked for a PDF.

### 5. Every render replaces the piece's previews whole

A render that succeeds replaces every file in the piece's previews folder from before, a PDF among them, whether or not it was asked for one. So a PDF preview in the previews folder was drawn by the latest render that succeeded, and a render not asked for one leaves none. A render that removes a PDF preview prints that it did. A render asked for a PDF prints the path of each PDF preview it drew.

### 6. A PDF renderer that fails refuses the whole render

Where the PDF renderer fails, that is, it stops without drawing a preview, the render refuses whole and writes nothing. A loss the renderer reports, an element it refused among them, is no failure: it is printed (point 4), and the preview is drawn. Like any render that refuses or whose write fails, it leaves the lock, the findings record and every preview as they were before the run. It names the failure. So the previews folder never holds SVG previews of one render beside a PDF of another.

## Rationale

**Why a preview, and not an export.** What freezes a library version is a version kept in the record of exports (DEC-079 point 2). A preview writes no record and takes no number, so it freezes nothing. A person reviewing the PDF still sees what the export would show, since the PDF renderer draws it from the same scenes with the same facts filled.

**Why it is marked.** An SVG preview stays in the clone, but a PDF is a file people send. It shows the next export's number and date, and without a mark its name could be a current copy's and its bytes the next export's. So sent on, it would pass for a version handed out, while the library under it may still change. That is what DEC-079 point 2 guards against by counting only recorded exports as handed out. A word in the name tells whoever holds the file, and an entry in its data tells a tool that reads it. Neither changes what the person reviews.

**Why on request.** A PDF costs a second renderer's run over every language and combination. A render runs at every turn of the build loop, and most turns need only the SVG previews.

**Why any piece.** A person may review a piece in print before deciding that it exports PDF. Holding the preview to the declared formats would ask them to declare a format first, for a file nobody hands out.

**Why its losses are printed, and accepted only where the piece exports PDF.** The person asked for this file to review it, so they need to know what it dropped, such as a font it could not embed or a page drawn smaller. DEC-033 already reports by format, not by preview and export, so the PDF's losses follow from its format. Accepting a loss is a commitment kept in the piece's committed file, so it belongs to a format the piece commits to. Nothing is kept, since a shared answer cannot depend on a flag one person passed.

**Why every render replaces them, and why a failure writes nothing.** A PDF left beside fresh SVG previews would show an older piece under the same name, with nothing to say so. For the same reason a render whose PDF fails leaves its SVG previews unwritten too.

### Alternatives considered

- **A render that always draws a PDF where the piece exports PDF.** Rejected. Every render would pay for it, though most turns of the loop need only the SVG previews.
- **An export that skips the record.** Rejected. Its numbered file would say "handed-out version N" to whoever holds it, while nothing counts its library versions as handed out, and the next export would take the same number.
- **A mark drawn on the pages.** Rejected. The person reviews what the export would draw, and a drawn mark changes it.
- **The viewing step drawing through the PDF renderer.** Rejected. The viewing step writes images to read, not a file to review.
- **A new command for a proof.** Rejected. It adds a command for what one flag of the render does.
- **A PDF preview only for a piece that exports PDF.** Rejected, for the reason above.
- **A PDF preview that reports none of the reader's side,** as the SVG format reports none. Rejected. That rests on the SVG format being read whole, which the PDF format is not, and a person reviewing a PDF would not learn what it dropped.
- **A plain render that leaves a PDF preview from before.** Rejected, for the reason above.

## Implications

- **Edit to an accepted record,** made in place once this record is accepted, and citing it. Accepting this record accepts it (COR-066 point 5).
  - **The record of work outside the engine and outputs, point 7, "Previews are not exports".** It reads: a render made for a person to look at takes no number, writes nothing to the record of exports and is never committed, whether it draws SVG or, when asked, PDF (refinement per [visual-communication:DEC-087-pdf-preview-on-request]).
- **These need no edit:**
  - The record of what an export reads, point 5. Its rule on what a preview fills reads every preview, a PDF one among them.
  - The record of a piece's structure for readers, point 9 and its Rationale. It reports by format, and its Rationale's "the SVG renderer draws the previews of every piece" stays true, since every render still draws them.
  - The record of the designer's release, point 2. It counts a version as handed out by the record of exports, which a preview never writes.
  - The record of files and validation, point 1, and the record of final and published states, point 3. Each says where a preview lies and what it fills, and holds for a PDF one.
- **The change that builds the flag** carries out every point. The capability's reference and its designer change with it:
  - the render command in the README: the flag, what it prints and the whole render a PDF failure refuses;
  - in the outputs page, the Previews section, the PDF renderer's "previews stay SVG", and its file's data, which marks a preview;
  - the clone's local folder in the files page;
  - in the checks page, the Losses row, which says that a PDF preview's losses are not counted;
  - the graphic designer's definition (`agents/graphic-designer.md`), at its hand-over: where the person asks to review the piece as a PDF, it renders with `--pdf` and hands them the PDF preview's path, named as a preview, never an export.
