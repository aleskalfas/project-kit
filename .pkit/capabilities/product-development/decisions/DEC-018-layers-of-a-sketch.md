---
id: DEC-018
title: A sketch is shown with layers, and one of them shows what it rests on
status: accepted
date: 2027-01-01
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a sketch is one drawing, shown with layers the person turns on and off. The first is the drawing alone. The second adds a box at each thing that says what it is for. The third adds a tiny sign beside each name. In a sketch of how a real thing was, it says how many websites back the words in the box. In a sketch of the person's product, it says whether the thing is based on research, partly so, or invented. An exclamation mark says that something else said of a real thing is less sure. A tap opens a card that says more, and the card leads to the quotes and their websites.

Say a sketch shows how a coat was mended. The box at the patch reads "Patch: covers the worn elbow", with two bars: two websites tell it. The box at the lining reads "Lining: keeps the wool off the skin", with one bar and an exclamation mark. Its card says why: "Sewn with small, slanting stitches: no source found."

Another sketch shows a coat the person designs. Its horn buttons have a full circle: they are the old coat's. The patch has a half circle: it covers the elbow as the old one did, and it is new that it comes off. The light in the collar has an empty circle: invented.

What this does not secure:

- That full bars mean true. Websites can share a mistake, and the reviewer can miss a doubt.
- That a thing is drawn as its words say. The bars are about the words.
- That a quote stands on its page. A tool read it, and nobody compared the two.
- That every made-up detail is named. Only the sketcher can tell what it made up.
- That a full circle means a faithful copy. It means that the person named nothing new.

## Context

- **The person's word,** on 2026-12-30: they need the truth about how things worked, and cannot check each fact. On 2027-01-01: how good the evidence is should not be written into the sketch. They want a signal, more on a tap, and the boxes that say what each thing does kept. And a sketch of their product mixes what comes from research, what they made up and what is partly both: each must be told apart, and traced.
- **What it replaces.** An earlier text of this record had the sketcher write each doubt on the drawing. It was accepted, built and tried, and never landed. This one stands in its place.
- **What exists.** Each request keeps the words its sketch was drawn from ([product-development:DEC-007-sketching-elements] point 2). The fact review keeps a verdict on each sentence, with its quotes and their sources ([product-development:DEC-015-facts-reviewed-for-sketches] point 7). The sketch's data file keeps what its maker said was made up.
The product keeps what each element takes after, what is new in it and what is invented ([product-development:DEC-020-two-linked-models] point 3).
- **The gap.** None of it reaches the drawing, which shows a guess as firmly as a fact, and an invention as if it had been.

## Decision

**A command builds the page a person looks at, from the saved sketch and what the product keeps about it. It has up to three layers: the drawing only, what it does, and what it rests on: the evidence for a real thing, the origin for a thing of the product. The saved sketch stays as it is.**

### 1. A page built to look at

- **Built each time a sketch is shown by itself or sent,** an older one too, with the latest review.
- **The saved file** stays as before, without evidence, so it hands no web text to a sketcher.
- **The drawing plays in a closed frame of its own,** as in the explorer. All else stands outside it. The frame tells only what placing the boxes needs, such as where each thing stands and whether it is shown, as numbers and known names.

### 2. Three layers

- **Drawing only:** what the sketcher drew.
- **What it does:** a box at each thing, with its name and what it is for, in the words its request kept. A tap opens a card with how it works, the person's notes and the states it can be shown in.
- **Evidence,** in a sketch of how it was: the same boxes, each with its signal.
- **Origin,** in a sketch of an idea: the same boxes, each with its circle (point 7).
- **The layers take the outline's place** on this page.
- **In a sketch of a real thing,** one that is not real has a box that says it is an idea, and no signal.
- **A sketch older than reviews** has the question mark at its title. The evidence says that nobody asked whether it shows a real thing.
- **The third layer opens first.**

### 3. What the signal says

- **Bars count the websites behind the words in the box:** two bars for two or more, one for one, empty bars for none. Counted are the answers the words' verdict names, as in [product-development:DEC-017-field-places-reviewed] point 5. Of several sentences, the one with the fewest counts.
- **Words that do not hold** have the exclamation mark too. Where sources disagree, the bars count those that say it. They are empty where no source says the words: none was found, or all that was found denies them, says less, or is about another model.
- **A question mark** in place of the bars: not checked. No review or verdict judged these words.
- **No bars** where the words claim nothing of the real thing.
- **An exclamation mark: look here.** The box's words, or something else said of the thing, do not hold or were not checked, or something was left out that would mislead. So do words known only of something more general, which the box names: "Coats in general: …". Their bars stay. One website alone is no reason.
- **Beside the title, in every layer,** stands an exclamation mark where the sketch has any, or a question mark where it had no review.

### 4. What belongs to what

- **A box carries** what is said of its thing in general, and in a frame what is said of it there. Each frame has one box for each thing, shown only while the thing is. A thing inside another has one only where something is said of it.
- **What is said of a frame** has its signal at the caption. A note, or what was left out, stands at each thing it is about, and anything else at the title.
- **The sketch's question, and what a redraw was asked to change,** claim nothing, and have no signal.

### 5. The card and the evidence

- **The card** opens on what is least sure. It gives each sentence, what the review found, the reviewer's reason, named as theirs, the person's why where they went on against it, and what the sketcher made up.
- **The evidence** is a section under the drawing. The card leads to it, and it leads back. It names every thing with its signal, whatever the frame says, and holds every sentence judged, what was left out and would mislead, and what was made up, in an earlier drawing too. Each sentence has its quotes, each quote its website, its model where known, and its address to tap.
- **It begins with** the day of the review, how many passages were not read or are newer, where the research model's words changed since the sketch was drawn (refinement per [product-development:DEC-020-two-linked-models]), and that a tool read the quotes and nobody compared them with their pages.
- **What the review of the pictures found** stands there too, by frame.
- **Quotes and reasons are data,** shown as plain text. Only an address that begins with `https://` or `http://` can be tapped, and opens in a new tab. Nothing is loaded before a tap. A passage that addresses an AI, and a reason resting on it, are held back, and the section says so.

### 6. On a phone, in print, and alone

- **On a phone each signal can be read and tapped,** and hides neither another nor its thing. One the page cannot place is listed under its picture.
- **Only boxes and signs take the tap.** The drawing still works.
- **Shape carries the meaning,** not colour. A key explains the signs: bars are about words, not the drawing.
- **Without scripts,** the whole section under the drawing still shows, and of the drawing what needs none.
- **Printed,** the page shows the layer that is on, of a storyboard the picture that is open, and the section under the drawing. A picture sent alone shows the third layer and its key. Those the guide judges a drawing by show no layers.

### 7. Where a thing of the product comes from

- **A circle beside its name:**
  - *full:* it takes after a real thing, and the person named nothing new
  - *half:* it takes after one, and something in it is new or different
  - *empty:* invented
  - *a question mark:* not said yet
- **What only sets the scene** has none.
- **The card says** what it takes, from which real thing and level, in that thing's words with their own bars and marks; what is new; what was left out on purpose; and what the sketcher made up.
- **It names what the thing acts on, and what acts on it.** Those drawn light up, and a tap leads to each.
- **The origin** is a section under the drawing, kept by the rules of the evidence (point 5). It gives every thing's circle, and the real thing's words with their quotes.
- **It is the product as it stands** when the page is built. Where a thing's words or origin, or the research it takes after, changed since the drawing, the card says so.
- **To differ from research is no fault,** and has no mark.

## Rationale

- **Why layers, and not a second sketch.** Two drawings of one thing grow apart once one is changed.
- **Why a page built to look at.** Written into the saved sketch, the evidence would be as old as the sketch, and a redraw would hand quotes from the web to an agent with a shell. The cost: documents link to the saved file, so people will meet a drawing there that says nothing of its evidence.
- **Why a closed frame.** In one shared page, a script of the sketch could change a signal or read the quotes. From its frame it can at worst misplace a box, say that its thing is hidden, or draw a false box inside its own picture, which whoever looks at the pictures has to catch.
- **Why bars for the box's own words.** Bars for the weakest thing said would stand beside words they are not about: "covers the worn elbow" with empty bars, for a doubt about its thread.
- **Why one sign for all the rest.** More signs need learning. The card says which it is.
- **Why bars, when DEC-017 refused a grade.** It refused one because it claims more than was counted. These show the count, and stop at two.
- **Why the third layer opens first.** Who sees only the drawing would not know that there is more to see.
- **Why circles, and not bars.** Bars count sources. That a thing is invented is a choice, and no weakness.

### Alternatives considered

- **Words on the drawing,** such as "no source found". Built and tried. The person did not want it.
- **One signal for the weakest of all that is said of a thing.**
- **A sign for what was made up.** Nearly every drawing has some, so it would say little.

### Not decided here

- The layers inside the explorer. Beside a sketch of a real thing it says that this is the drawing alone, and how to see its evidence.
- A sign of its own where the words hold, but only for another model, place or time. The card names each quote's model.

## Implications

It lands no earlier than DEC-017, on which it builds. Its point 7 is built once what [product-development:DEC-020-two-linked-models] keeps of origins is.

### Edits to accepted records

Each is a refinement per this record, made once it is accepted.

1. **DEC-001 point 4, "an annotation":** "such as an arrow or a stamp of time (refinement per [product-development:DEC-007-sketching-elements]);" becomes "such as an arrow or a stamp of time (refinement per [product-development:DEC-007-sketching-elements]);" and, on a line of its own, "- **a layer:** what the page a command builds shows over a sketch, apart from its drawing: what each thing does, the evidence, or where it comes from (refinement per [product-development:DEC-018-layers-of-a-sketch]);".
2. **DEC-002 point 10, "Worked out each time it is read":** "how sure each statement of a field place is (refinement per [product-development:DEC-017-field-places-reviewed])," becomes "how sure each statement of a field place is (refinement per [product-development:DEC-017-field-places-reviewed]), how well what a sketch says of each thing is backed, and how much of a thing of the product is based on research (refinement per [product-development:DEC-018-layers-of-a-sketch]),".
3. **DEC-007 point 2, "A switch shows the outline":** "The page can be opened with the outline shown." becomes "The page can be opened with the outline shown. On the page a command builds to show a sketch by itself, layers take the outline's place (refinement per [product-development:DEC-018-layers-of-a-sketch]).".
4. **DEC-008 point 8, "Pictures for the guide":** "opening the page as the check does." becomes "opening the page as the check does. Asked for with the evidence or the origin, to be sent to the person, they are taken of the page with its layers instead (refinement per [product-development:DEC-018-layers-of-a-sketch]).".
5. **DEC-009 point 3, "Nothing but itself":** "The page opened is a copy of what the save would write, the policy first." becomes "The page opened is a copy of what the save would write, the policy first, or, for a picture with the evidence or the origin, the page a command built, its own policy first (refinement per [product-development:DEC-018-layers-of-a-sketch]).".
6. **DEC-011 point 1, "A page a command made":** "such as a report's pictures, a sketch or the explorer;" becomes "such as a report's pictures, a sketch with its layers (refinement per [product-development:DEC-018-layers-of-a-sketch]) or the explorer;".
7. **DEC-011 point 1, the same item:** "and the pictures a command took of a sketch, beside its page or alone." becomes "and the pictures a command took of a sketch, beside its page or alone, with the layer that shows what it rests on (refinement per [product-development:DEC-018-layers-of-a-sketch]).".
8. **DEC-015 point 7, "Shown with the sketch":** "whether it was reviewed, and how many passages are newer." becomes "whether it was reviewed, and how many passages are newer. The page a person is shown has the evidence itself (refinement per [product-development:DEC-018-layers-of-a-sketch]).".
9. **DEC-015 "Not decided here":** the line "- marks on the drawing itself for what is not known" goes.
10. **DEC-017 "Not decided here":** the line "- Marks on a drawing for what is not known." goes.

### What follows in the build

- **A command** that builds the page and opens it. `pkit product pictures` stays as it is, and takes pictures with the evidence or the origin only where asked.
- **Data apart from drawing.** What the page shows, each signal, box, card and piece of evidence, is first worked out as plain data, which the page only draws.
- **No schema changes,** and no saved file moves.
- **The definition of the guide, the skill and the README.** The guide no longer proposes name labels as annotations, since the boxes name things.
- **Tried before it ships,** on a lamp, a coat and a storyboard of a dance, each with every kind of finding planted, and on a storyboard of a real product whose findings are known. On a phone, and printed in grey. Two people or agents who see only the page, and were told nothing, say of each thing what is certain and what is not, and in a sketch of a product made from each, what is based on research, what is partly and what is invented. It does not ship as it is where either of them:
  - takes a planted doubt for known, after the card
  - takes something well backed for doubtful, after the card
  - takes empty bars to mean "false"
  - does not find the source, or the way back
  - takes an invented thing, or what is new in one, for something that was
- **Nor where** a box covers its thing, or more than half the boxes of a picture have the exclamation mark, save where the findings are really about that many things.
- **Tests** hold:
  - the signal for each verdict, and for two sentences that differ
  - two passages of one website counted as one
  - words that hold, beside a detail that does not: bars and the exclamation mark
  - a question mark for a sketch without a review, and for words judged after they changed
  - each place of point 4, and nothing for a question or an order
  - every sentence judged, omission that misleads and made-up detail in the evidence, those of a kept drawing among them
  - a quote that holds markup shown as text, and a source that is no web address not to be tapped
  - nothing loaded before a tap, and the evidence there without scripts
  - a hostile style and script in the sketch that change no box's words or signal and read no quote, and a thing it hides still named in the evidence
  - bars that count the websites for a claim where sources disagree
  - a note's doubt at each thing it names, and an older sketch's question mark
  - an address of another kind than the web's not to be tapped
  - each signal, in a real browser as wide as a phone, seen, tapped and covering nothing, and one without room listed
  - the pictures the guide judges by, without layers
  - a drawing that still answers a click with the evidence on
  - a saved sketch left byte for byte as it was, and a redraw's sketcher given no word of the evidence
  - words known only in general: the level in the box, the bars and the exclamation mark
  - a sketch of an idea without the evidence layer, and each of the four circles in it, told apart in grey
  - a card with the real thing's words, level and bars, what is new and what was left out
  - a tap that lights up what a thing acts on, and a neighbour not drawn that is only named
  - an origin or words changed since the drawing, told on the card
