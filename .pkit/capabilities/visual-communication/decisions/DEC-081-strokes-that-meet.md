---
id: DEC-081
title: A stroke drawn to join the next line's is no cover where it meets one
status: proposed
date: 2026-11-29
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** some characters are drawn to meet a character on the line above or below them. A tree of folders or a table drawn in text is built of such strokes: a vertical stroke on one line runs into the vertical stroke on the next, so the two read as one line. Where the lines lie close enough for the strokes to meet, the later line's stroke lies over the foot of the earlier line's. Read as any other cover, that overlap counts as covered ink, and the line is named as covered, though the reader sees the drawing exactly as it was meant. This record has the read, through either renderer, take a pixel where two such strokes meet as one the page shows. So a line whose strokes only meet the next line's is not named. Every other loss counts as before. If the next line hides a letter, if a box hides a stroke, or if strokes cross a line's body rather than meet at the gap between the lines, the line is still named. For example, where a tree's line ends in a vertical stroke that runs into the stroke of the line below it, that line is not named as covered. If the next line's stroke also hid the foot of a letter, the line would still be named.

## Context

[project-kit#3264](https://github.com/aleskalfas/project-kit/issues/3264) asks that the look name no line of a tree drawn in text as covered. In the looks that [visual-communication:DEC-045-svg-reads-cover-and-cut]'s and [visual-communication:DEC-054-html-reads-islands]'s probes ran on a piece of the repository the capability is authored in, the read named lines of such a tree as covered, through both renderers. The tree was set in Source Code Pro. The lines lost 1 to 4% of their strong ink, each where the next line's box-drawing strokes lie over its foot, and the read took no island of any of them (DEC-045, Rationale; DEC-054, Context). A person chose to change the read rather than the piece's layout.

The read names them because a later line of a text counts as a part drawn after the line above it. Where the later line's ink lies over the earlier line's, it hides that ink ([visual-communication:DEC-037-text-the-page-hides] point 1, and DEC-054's Implications). [visual-communication:DEC-053-letters-across-lines] point 1 already sets apart the characters a font draws to join the next line's. The check for letters that touch across lines does not count them, since a font draws them to meet. Its Context found that Source Code Pro's box drawing reaches 1.4 em, so a tree's lines meet at their own step. DEC-037 point 1 accepts no covered or cut text, and DEC-045 point 3 takes that rule by name. So a meet the read takes as no loss needs a record.

Terms:
- A *span*, its *ink* and *strong ink*, the *page drawn whole* and the *sliver* are DEC-037's. *Counted ink*, an *island*, a cause that *takes* an island, and a pixel that *shows at a level* are DEC-045's, and a browser reads them as DEC-054 point 2 says.
- A *character drawn to join* is one of the set DEC-053 point 1 gives. Those are Unicode's Box Drawing and Block Elements, and the pieces of a tall bracket or integral. The capability's page of checks lists their code points. A *stroke* is the ink such a character draws.
- A *line next to* a span's line is the line before it or after it in the same text, across its paragraphs. Those are the lines DEC-053 point 1 compares.
- A *meet* is a pixel where a span's stroke and a stroke of a line next to it lie together, as point 2 finds it.

### What the face's outlines show

These figures were read from the outlines of Source Code Pro Regular, as the capability's neutral library ships it, in em above the baseline. Pixels were not read.

- **The strokes that reach the next line.** The vertical stroke and the vertical with a branch to the right, │ and ├, run from 1.0 em above the baseline to 0.4 below it, so they reach 1.4 em. So do the cross ┼ and the full block █. The branch down ┬, the half stroke down ╷ and the lower half block ▄ run from the middle of the line to 0.4 below the baseline.
- **The strokes that stop.** The corner up and to the right └ and the half stroke up ╵ stop at 0.261 em above the baseline, so they reach no line below. The horizontal stroke ─ lies from 0.261 to 0.339 em above the baseline. It reaches 0.039 em past its advance on each side, so as to join the stroke beside it on its own line.
- **Letters.** A letter's foot falls no lower than 0.25 em below the baseline. That holds for g, j, y, the slash and the vertical bar. Their tops lie no higher than 0.75 em.
- **At a line step of 1.2727 em.** The next line's strokes rise to 0.273 em below the upper line's baseline. The upper line's strokes fall to 0.4 below it. So two strokes in one column overlap for 0.127 em, and the overlap lies between the two lines' baselines. No letter of the upper line falls to 0.273 em. No letter of the lower line rises to 0.4. So the box drawing alone reaches the next line's ink.
- **No tall bracket.** The face draws no piece of a tall bracket.

**Not reached:** which pixels each named line lost was not measured. The figures above show which ink can meet at that step. The build's look shows what is named once the read is built. Also not reached: the two lines a browser names beyond the two resvg names; the box drawing of other faces; a Block Element or a bracket piece drawn across lines; a tree or a table whose lines are separate texts; a stroke whose foot reaches into a line that draws no stroke in its column.

## Decision

**Through either renderer, a pixel where a span's stroke meets a stroke of a line next to it in its text, between the two lines' baselines and in sight, is one the page shows. So such a meet is no cover and names no entry. Any other ink a line loses to the next line, or to any other part, is judged as before.**

### 1. A meet is no loss

- **Not covered.** A span is not covered where its counted ink is hidden only at meets. Its strokes meet as they are drawn to, and the drawing shows whole.
- **Counted as shown.** The read counts each meet as a pixel the page shows whole, though the other line's stroke lies over it. So a meet is no loss of strong ink, and it shows at its level, so no cause takes an island through it. The span's `share` and the sliver or the threshold judge only what remains hidden.
- **Any other loss stays.** Hidden ink that is not a meet counts as DEC-037, DEC-045 and DEC-054 have it. That includes a letter's foot under the next line's stroke, and a stroke under the next line's letter. It includes a stroke under a part that is no line of its text, such as a box laid over a tree. It also includes a stroke that crosses a line's body, rather than meeting another at the gap between two lines. A stroke whose foot reaches into a line that draws no stroke there, and which a part hides, such as that line's ground under a forced palette, is still covered.
- **The cut is unchanged.** A stroke past the page's edge is cut, as DEC-037 point 1 and DEC-045 point 1 have it. No line lies there for it to meet.
- **No such loss is accepted.** DEC-037 point 1 and DEC-045 point 3 stand. A meet is no loss, so it asks for no mend.

### 2. How the read finds a meet

- **By the character.** The read finds a stroke by its character's code point, among the set DEC-053 point 1 gives, in whatever face draws it. The check for letters that touch across lines and the look's read take one set. A change to the set changes both.
- **A meet's four tests.** A pixel of a span's counted ink is a meet where each of these holds:
  - **Its own stroke.** One of the span's characters drawn to join draws ink there.
  - **The other line's stroke.** A character drawn to join, in a line next to the span's line, draws ink there.
  - **Between the baselines.** The pixel lies between the baselines of the two lines, each as its renderer lays the line out. That is the edge the two lines share, where strokes drawn to join meet.
  - **In sight.** The page drawn whole shows the other line's ink there: the page changes at that pixel as that line's letters change between the read's two colours. So what lies over the span's stroke there is the other line's stroke, and no part over both.
- **In draws of their own.** For each of the two lines, the read draws its characters drawn to join alone. Each character keeps its place on the line, and every other character of the line draws no ink. A character's box along its line does not stand for its ink. The horizontal stroke reaches past its advance, and a letter can reach into its neighbour's box.
- **Only where it is needed.** Only a span needs these draws if all three hold: the cover read finds some of its counted ink hidden, the span holds a character drawn to join, and a line next to it in its text holds one too. Elsewhere the read is as it was.

### 3. What stays as it was

- **The report.** `dropped` gains no cause, and no key. A span that loses ink at meets alone has no entry. A span that loses other ink too has an entry, whose `share` and `island` count that other ink alone.
- **The first read's plants.** Each start's first read plants what it planted before, as DEC-037 point 5 and DEC-054 point 4 have it, and no meet (Rationale, "Why no plant").
- **What the reviewer reads.** The reviewer reads the images as DEC-037 point 4 has it. A tree whose strokes meet is drawn as it was meant, so it is no fault to name.

## Rationale

**Why a meet is no loss.** DEC-037 accepts no covered text because a reader's tools still meet words the page does not show (DEC-037, Rationale). A meet hides no word, no mark and no letter. It hides only the overlap of two strokes that the face draws to overlap, so that they read as one unbroken line. The page shows the drawing exactly as the characters mean it. So nothing a reader needs is missing, and the read takes the meet as shown rather than as a loss accepted.

**Why by the character, and why DEC-053's set.** Strokes are drawn to meet because of their characters, not their face: any face that draws Box Drawing draws its strokes to meet across lines. A character's code point names the same characters in every face, and in the page file and the draw alike. DEC-053 point 1 already sets apart, for the check for letters that touch across lines, the characters a font draws to join the next line's. So one set keeps one meaning of "drawn to join" across the capability. A tree that the check passes because its strokes are drawn to join is not then named by the look for the same strokes. The set leaves out Symbols for Legacy Computing, for DEC-053's reason. Its mosaics sit among characters drawn within their own line, so a line of them is judged as letters are.

**Why the other line's stroke must draw the pixel.** The exemption is for two strokes that meet. A letter of the next line over a stroke hides the stroke, and the next line's stroke over a letter hides a letter. Neither is a drawing that shows as meant, so a meet needs a stroke on both sides.

**Why between the baselines.** Strokes drawn to join meet at the gap between their lines: the foot of one line's stroke reaches the top of the next. At a line step of 1.2727 em in Source Code Pro, that overlap lies 0.273 to 0.4 em below the upper baseline (Context). At a step tight enough for a stroke to reach past the other line's baseline, a vertical stroke crosses that line's horizontal stroke. That draws a cross where the text has none, which no character means. So the read names it, and the layout mends it with a wider step.

**Why in sight.** If a part lies over both strokes at a meet, it hides both, and the drawing does not show whole. Asking that the page show the other line's ink at the pixel keeps the exemption to the case where only the other stroke lies over the span's. The cover read of each span already finds what the page shows of that span's ink, so this costs no draw of its own.

**Why draws of their own.** A character's ink is found where it is drawn, as DEC-037 and DEC-045 find a span's: never from boxes. Source Code Pro's horizontal stroke reaches 0.039 em past its advance, and a letter may reach into its neighbour's box. So a box along the line would either leave part of a stroke out or take a letter's ink in. The draws are needed only for a span the cover read already found covered and whose text holds strokes in two neighbouring lines. So a page without such text costs nothing more.

**Why the lines of one text alone.** A text's lines lie its own line step apart, and the strokes are drawn to meet at that step. The distance between two texts is the layout's, as DEC-053 point 1 has it for letters, so a stroke of one text over another's is a cover the layout set. It stays named, and the layout mends it. That is the cautious side: a loss named that a person finds meant costs a look, but a loss left unnamed costs a reader.

**Why no plant.** Each start's first read plants a fault where a browser's own drawing could make the read miss it (DEC-037 point 5). A meet rests on two things only: the characters' code points, and pixels that both lines' own strokes draw. Neither is a judgement of how a browser smooths an edge. A browser that drew strokes otherwise would at worst leave a meet as covered, which names the line, the safe side. It cannot turn a letter's ink into a stroke's. So the build's tests hold the rule, and no start needs a plant for it.

**Why a pixel shared by a letter and its own line's stroke goes with the stroke.** Where a span's own stroke draws a pixel, the span's letter adds nothing a reader could see there, since the stroke already fills it in the same paint. So a meet that also hides such a pixel hides nothing of the letter that the span's own stroke did not.

**The cost.** The read draws two more images, each of one line's strokes alone, for each span that has a meet. It does so only where the cover read already found that span covered. In the looks DEC-045's and DEC-054's probes ran, that meant two to four spans of a look. Neither cost was measured. They stand under DEC-037's Revisit, for a look past its minute.

### Alternatives considered

- **Setting the text's line step wide enough that the strokes part.** At a step past the strokes' reach, 1.4 em in Source Code Pro, the read names nothing. But the tree breaks into dashes: its strokes are drawn to meet, and parted they no longer read as one line. Every tree or table drawn in text would need that step, in every brand and face, against the very drawing its characters make.
- **Accepting a covered share below some threshold.** DEC-037 point 1 accepts no covered text. A share cannot tell a meet from a real loss either: these lines lost 1 to 4%, as much as a graze that hides a letter's foot. And a dot hidden whole is named whatever its share (DEC-054 point 1). A threshold would pass real losses to spare a drawing that loses nothing.
- **Exempting by face, such as a monospaced face.** The meeting belongs to the character, not to the face, and every face that draws Box Drawing draws it to meet. A list of faces is a list of state, which misses the next face a brand takes. An exempt face would also hide its letters' real losses.
- **Exempting a stroke's ink wherever it is hidden.** A box laid over a tree hides strokes, and the page then does not show the drawing. That is a real cover, which the read names.
- **Exempting any cover by a line next to it in the text.** A later line can hide a letter of the line above, as DEC-054's Implications found. A letter lost is a loss, whatever lies over it.
- **Each character's box from the layout, in place of its ink.** The horizontal stroke reaches past its advance, and a letter can reach into its neighbour's box (Rationale).
- **The lines of two texts too.** Their distance is the layout's, as DEC-053 point 1 has it, so where the strokes of one text meet another's, the layout set them. Naming that is the cautious side (Rationale).
- **A word by which a piece marks a text's covers as meant,** as a part names the parts it lies over ([visual-communication:DEC-066-meant-overlaps]). The characters already say the strokes are meant to meet, so every such text would carry the word. A word on a text would also pass its letters' real losses.
- **Box Drawing alone, not DEC-053's set.** Block Elements and the pieces of a tall bracket are drawn to stack across lines too. Two sets of "drawn to join" in one capability would let the check pass a text that the look names.
- **A plant of a meet in each start's first read:** Rationale, "Why no plant".

## Implications

- **Edits to accepted records,** made in this record's change once it is accepted, each citing it, and accepted with it (COR-066 point 5). Each refines its record in place. Each is quoted as it is to read.
  - **DEC-037 point 1** gains a bullet after "What is named": "**Strokes that meet are no cover.** A span is not covered where its counted ink is hidden only where its stroke, drawn to join the next line's, meets such a stroke of a line next to it in its text. Any other ink a line of its text hides stays covered (refinement per [visual-communication:DEC-081-strokes-that-meet] points 1 and 2)."
  - **DEC-037 point 3** gains a bullet after "What the page shows of it": "**Where strokes meet, the page shows them.** A pixel of a span's ink is shown where one of its characters drawn to join draws it, where such a character of a line next to it in its text draws it too, where it lies between the two lines' baselines, and where the page drawn whole shows that other line's ink there. The read finds each line's strokes in a draw of their own (refinement per [visual-communication:DEC-081-strokes-that-meet] point 2)."
  - **DEC-045 point 1, its bullet "Cut and covered,"** gains a last sentence: "Counted ink where a stroke drawn to join the next line's meets such a stroke of a line next to it in its text is shown, as [visual-communication:DEC-081-strokes-that-meet] point 2 finds it, so it is never covered (refinement per [visual-communication:DEC-081-strokes-that-meet] points 1 and 2)."
  - **DEC-045 point 3, its bullet "No such loss is accepted,"** gains a last sentence: "A stroke drawn to join the next line's, where it meets such a stroke of a line next to it in its text, is no such loss, and names no entry (refinement per [visual-communication:DEC-081-strokes-that-meet] point 1)."
  - **DEC-054 point 1, its bullet "Cut and covered, on counted ink,"** gains a last sentence: "Counted ink where strokes drawn to join meet is shown, as through resvg (refinement per [visual-communication:DEC-081-strokes-that-meet] points 1 and 2)."
  - **DEC-045's Rationale, under "What the measure adds", its bullet on runs that meet on one line.** Its last sentence comes to read: "Whether they are a loss is [visual-communication:DEC-081-strokes-that-meet]'s to decide, not this record's (refinement per [visual-communication:DEC-081-strokes-that-meet] point 1)."
  - **DEC-054's Implications, its item "Facts corrected, deciding nothing,"** in its sentence on a tree panel's box-drawing strokes. The clause "which the report names as covered through both renderers" comes to read "which the reads named as covered through both renderers in those probes' looks". After that sentence it gains: "[visual-communication:DEC-081-strokes-that-meet] has the read take as no loss a stroke drawn to join that meets one of the next line (refinement per [visual-communication:DEC-081-strokes-that-meet] point 1)."
- **What the refinements change.** The edits to DEC-037 points 1 and 3, DEC-045 points 1 and 3, and DEC-054 point 1 narrow what those points name as covered. Accepting this record accepts that change. Through either renderer, a span is no longer named for ink hidden only at meets. The edits to the two Rationale and Implications passages correct what those records say decides such lines, and what the report names, and decide nothing of their own.
- **[project-kit#3264](https://github.com/aleskalfas/project-kit/issues/3264)** builds points 1 and 2 in both renderers' reads. The reads take the set of characters drawn to join from the place where the check for letters that touch across lines takes it, so the two cannot part. Its tests, in the repository the capability is authored in, draw a text through each renderer and check each of these cases:
  - a tree whose strokes meet at their own step: no line named;
  - a letter's foot under the next line's stroke, and a stroke under the next line's letter: each line named as covered;
  - a box laid over the meet of two strokes: named;
  - a step tight enough for a vertical stroke to cross the other line's horizontal stroke: named;
  - two texts whose strokes meet: named;
  - a stroke past the page's edge: named as cut.
- **In that repository, the build** also has a look of its pieces name no line of a tree drawn in text as covered where only strokes meet. Its changeset is `minor` for visual-communication.
- **The capability's page on outputs** comes to say, in `dropped`'s entry, that through either renderer a meet is shown, and so names no entry. It says what a meet is, by point 2's four tests, and points to the page of checks for the set of characters drawn to join. It says too what still counts. All of this lands in #3264's change.
- **Read against this record, and left as they stand:**
  - DEC-053 point 1 and its reach on the page of checks. Their set of characters drawn to join is the one this record takes. A change to it is a change to both, by a record.
  - [visual-communication:DEC-039-forced-colours-grounds-and-edges] point 3, its bullet "A known gap: letters that touch across lines", and DEC-053's lines on the look report. They speak of letters, which this record leaves as they were.
  - DEC-045's Rationale bullet on runs that meet on one line, all but its last sentence. Those sentences say what the looks of DEC-045's probes named. DEC-054's Context, which says what its probe's look named, stands for the same reason.
  - [visual-communication:DEC-015-viewing-step-and-reviewer]'s summary, its Decision's sentence and point 3. A meet is no text the page does not show.
  - [visual-communication:DEC-020-html-page-drawing] points 6 and 7, DEC-037 point 5 and DEC-054 point 4. The draws alone and the first read's plants are unchanged (point 3).
  - The graphic-design reviewer's agent file, faults 1 and 3, and the `visual-author` skill's build loop, its row on `dropped`. They read the entries the report gives, and point 3 gives no new kind.
  - [ADR-097](../../../../tech-docs/architecture/decisions/ADR-097-machine-output-contract.md). The report is a file the look writes, which ADR-097 point 1 leaves to its own format. That format keeps every key and value, and `covered` is narrowed as DEC-054 widened it.
- **Revisit this record** if any of these comes to pass:
  - a meet is found to hide a mark or a letter a reader needs;
  - a face draws a character of the set that is not drawn to meet the next line;
  - a piece sets the strokes of two texts to meet on purpose, so that naming them costs its look;
  - the draws this record adds bring a look past DEC-037's minute.
