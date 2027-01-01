---
id: DEC-018
title: A sketch of a real thing shows on the drawing what is in doubt
status: accepted
date: 2027-01-01
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a sketch of how a real thing was says, on the drawing itself, what research leaves in doubt. A short label at the thing names what about it is unsure. What answers the sketch's question gets one too where a single site tells it. A list under the drawing says more.

Say a sketch shows how a coat was mended. No source says how the lining was sewn, yet some stitch has to be drawn. So a label there reads "lining stitches: no source found". The sketcher had to make up two details, so another reads "collar, cuffs: made up here". The list gives the words nothing backs: "No source found for: The lining was sewn with small, slanting stitches." The sketch asks how the coat was mended, so the patch is part of the answer. One site alone tells of it, and a third label reads "patch: one site". The buttons are on one site too, and are background here. The list alone names them.

What this does not secure: that whatever has no label is true. A source can be wrong, and the check behind the labels, or the sketcher, can miss a doubt.

## Context

- **The person's word,** on 2026-12-30: they need the truth about how things worked, and cannot check each fact.
- **The gap.** A fact review tells them what is in doubt before the drawing is made ([product-development:DEC-015-facts-reviewed-for-sketches]). The drawing then shows a guess as firmly as a fact.

## Decision

**In a sketch of how a real thing was, each doubt about what is drawn gets a label on the drawing, a *doubt mark*. So does an answer to the sketch's question that one site alone tells. A command asks for the marks, as the person may ask for an arrow. The sketcher draws them, and the check refuses a page that lacks one.**

### 1. What gets a mark

- **A mark names what is in doubt** in a word or two, and then how. The worst comes first:
  - *a source says otherwise*
  - *sources disagree*
  - *not all shown:* what was left out would mislead, so it is always marked
  - *more than the source says*
  - *known of another one:* another model, place or time
  - *not checked:* the review gave no verdict
  - *no source found*
  - *made up here*
  - *one site:* it holds, answers the sketch's question, and one site alone tells it
- **It stands at a thing, a frame or the whole sketch.** Order and movement have their place at the last two.
- **Background on one site gets none.** The list names it. What is background for one question may be the answer to another: asked how the coat was closed, the buttons get the label, and the patch does not.
- **Any other doubt about something not drawn** stands in the list alone. The person sees which.
- **A sketch that was not reviewed** has one stamp, "not checked against any source", inside the drawing and in each frame.
- **A sketch of the person's own idea has none.** What is invented among real things is named in the list, and marked *made up here* where it could be taken for real.

### 2. Where the marks come from

- **A command works them out** from the review. The guide adds the word or two and, where the judged words do not tell it, the place. It proposes which of the sketch's real things answer the question.
- **The person sees the marks before their yes,** with what answers the question and what is background, and can change which is which. No request is written without them.
- **They are annotations,** the marks that explain a drawing ([product-development:DEC-007-sketching-elements] point 2), and follow the same rules, with two exceptions:
  - The review does not judge them, since they are made from it.
  - A redraw does not carry them along. It has them worked out anew.
- **Once words are judged again,** the next start of a sketcher puts the new marks in place of the old, on the person's yes. A request already drawn keeps its marks.
- **What the sketcher makes up** is asked for too: in each picture where something was made up, one label that names it. It covers what a kept drawing, or the version drawn again, already holds as made up. So no guess becomes a fact by being used again.

### 3. How they read

- **The words carry the meaning,** never colour or line alone. The product's style says how a mark looks.
- **They can be read on a phone,** and a frame sent alone still has its own.
- **One for each thing:** the worst, with "+2" for two more. It is drawn in each frame that shows the thing.
- **The list** stands whole under the drawing, the worst first. Beside *no source found* it says how many passages were not read. It quotes no source and none of the reviewer's words: what was left out stands in the guide's. Under an idea, it says only that this is one.

### 4. What the check holds

- **From the page's text:** each mark asked for is there, in its frames and in its exact words, however its lines are broken. What is held as made up has its label.
- **In the browser:** it is seen, and can be read on a phone. Whether it stands at its thing, the sketcher and the review of the pictures judge.
- **A sketcher from elsewhere stays usable,** since it already draws the annotations a request asks for.

## Rationale

- **Why on the drawing.** A drawing is looked at, printed and sent without its review.
- **Why one site is marked only where it answers the question.** In DEC-017's example, nine of fourteen lines stand on one site. Marks nearly everywhere would hide the one that matters. Yet what the sketch is asked to show is what the person takes from it.

### Alternatives considered

- **A mark for everything on one site,** or for none of it. The first crowds the drawing. The second lets the answer itself look surer than it is.
- **A kind of its own beside annotations.** It would repeat their rules, and change what every sketcher must keep.

### Not decided here

- Telling when a doubt is settled, dropping a mark, a list that opens on a tap, and marks on sketches already saved.
- A rule for a picture crowded with marks. The trial counts them.
- A mark where the words hold, and yet only another model, place or time backs them.

## Implications

It lands no earlier than DEC-017, on whose edits its own rest.

### Edits to accepted records

Each is a refinement per this record, made once it is accepted.

1. **DEC-001 point 4, "an annotation":** "such as an arrow or a stamp of time (refinement per [product-development:DEC-007-sketching-elements]);" becomes "such as an arrow or a stamp of time (refinement per [product-development:DEC-007-sketching-elements]), or a *doubt mark*, which says what is in doubt in a sketch of how a real thing was (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]);".
2. **DEC-002 point 11, "Errors":** "the policy, the shipped script and the elements' words the save puts in excepted;" becomes "the policy, the shipped script, the elements' words and the list of doubts (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]) the save puts in excepted; a missing label for what was made up is no error in a saved page (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]);".
3. **DEC-007 point 2, "Annotations":** "a note says how the product should work, an annotation helps the picture read." becomes "a note says how the product should work, an annotation helps the picture read. In a sketch of how a real thing was, a command asks for annotations too, the *doubt marks*, in words the person saw. One of them has the sketcher name what it made up, and is left out where it made up nothing (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch] points 1 and 2).".
4. **DEC-007 point 5, "A redraw starts from the last request":** "The guide proposes the carried annotations with the redraw, and the person's yes to the request takes them." becomes "The guide proposes the carried annotations with the redraw, and the person's yes to the request takes them. Doubt marks are not carried, but worked out anew (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".
5. **DEC-007 point 8, the check:** "It finds, too, what [product-development:DEC-008-element-views] point 8 lists." becomes "It finds, too, what [product-development:DEC-008-element-views] point 8 lists, and a doubt mark that is not as [product-development:DEC-018-doubts-marked-on-a-sketch] point 4 asks (refinement per that record).".
6. **DEC-007 point 8, "Saved all or none":** "the shipped script and the elements' words the outline shows (point 2)," becomes "the shipped script, the elements' words the outline shows (point 2) and, under the drawing, the list of what is in doubt, or that the sketch shows an idea (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]),".
7. **DEC-015 point 4, "One run":** "and what a redraw changes or brings along." becomes "and what a redraw changes or brings along. Only the doubt marks, made from the review, are no part of it (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".
8. **DEC-007 point 5, "Numbered and named":** "since what it asks is written once" becomes "since what it asks is written once, save its doubt marks, which a start replaces after a new review (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch])".
9. **DEC-015 point 5, "The person sees":** "What holds is a number." becomes "What holds is a number. They see, too, the doubt marks the drawing will have, without which no request is written (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".
10. **DEC-015 point 5, "The words drawn are the words judged":** "They are then judged again, and the new review joins the same request." becomes "They are then judged again, and the new review joins the same request; the next start takes its doubt marks (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".
11. **DEC-015 "Not decided here":** the line "- marks on the drawing itself for what is not known" goes.
12. **DEC-017 "Not decided here":** the line "- Marks on a drawing for what is not known." goes.
13. **DEC-015 point 6:** "and what the sketcher says nobody described." becomes "what the sketcher says nobody described, and the doubt marks. A mark is no fault, and a guess that has one is not drawn as known (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".

### What follows in the build

- **The sketcher point keeps its version.** Neither its promise nor its markup changes: a mark is an annotation the request asks for, under its number, and its words in the request say what to write and where. What a sketcher misses, the check names.
- **Schemas** only gain: what an annotation of a request marks, from which finding, and where; and which real things answer its question. No file has to move. A request still open from before gets its marks before its sketcher starts.
- **Commands:** the writing, the redrawing, the judging and the start of a request; the check and the save. Sites are counted as [product-development:DEC-017-field-places-reviewed] point 5 does, over the answers a claim's verdict names.
- **The number** for lettering on a phone stands with the check's other limits.
- **The definitions of the sketcher, the fact reviewer and the guide, the default style with its reference drawing, the skill and the README.**
- **Tried before it ships,** on a lamp, a coat and a dance, each with every kind of doubt planted, on a phone and printed in grey. Tried, too, are a drawing used again, a redraw, a sketch without a review, and a sketcher whose definition says nothing of marks. Somebody who sees only the drawing says what is in doubt. The marks in each picture are counted. It does not ship as it is where:
  - a planted doubt has no mark, or reads as known
  - a mark hides what it stands at, or cannot be read
  - something known is marked as in doubt
  - the sketcher that was told nothing cannot bring its page through the check
- **Tests** hold:
  - a request refused while a mark lacks its word or its place, and while an omission that misleads is said to be not drawn
  - a review still standing once its marks are added, the marks replaced at the next start once words are judged again, and those of a request already drawn left as they are
  - a claim without a verdict marked *not checked*
  - a page refused that lacks a mark its request asks for, or has it in another frame or in other words, and one taken whose label is broken into lines
  - a page taken without the label for what was made up where nothing was
  - a page refused whose new, kept or redrawn view holds a made-up detail of a real thing and that has no label for it
  - a mark too small for a phone found in the browser
  - a stamp in each frame of a sketch without a review
  - the worst mark at a thing, with the number of the others, in each frame that shows it
  - a list with every doubt and no word of a source's quote
  - a fact on one site marked where its thing answers the question, and only listed where it is background
  - a redraw that carries the person's annotations and no doubt mark
  - no mark asked for in a sketch of an idea, whose page is checked as before
  - a sketch saved before this record raising no error
