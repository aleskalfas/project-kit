---
id: DEC-018
title: A sketch of a real thing shows on the drawing what is in doubt
status: proposed
date: 2027-01-01
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a sketch of how a real thing was shows, on the drawing itself, what research leaves in doubt. A short label stands right at it, such as "not known" or "sources disagree". A list under the drawing says more.

Say a sketch shows how a coat was mended. No source says how the lining was sewn, yet the drawing has to show some stitch. So a label at the lining reads "not known". The list says: "1. Not known: The lining was sewn with small, slanting stitches." Its last line adds that three more facts stand on one site alone. Months later, research finds a passage on the lining. The saved drawing stays as it is. The guide says that label 1 may have its answer, and offers to draw the coat again.

What this does not secure: that whatever has no label is true. Sources can be wrong, and the check behind the labels can miss a doubt.

## Context

- **The person's word,** on 2026-12-30: they need the truth about how things worked, and cannot check each fact themselves.
- **The gap.** A fact review tells them what is in doubt before the drawing is made ([product-development:DEC-015-facts-reviewed-for-sketches]). The drawing then shows a guess as firmly as a fact.

## Decision

**What a sketch shows of a real thing, and its fact review leaves in doubt, carries a *doubt mark* on the drawing. A command works the marks out, the sketcher draws them, and the check finds one that is missing.**

### 1. What gets a mark

- **Five kinds, the worst first.** Something drawn of a real element gets one where it is:
  - *contested:* a source goes against it, or it says more than its source
  - *not all shown:* what was left out would mislead
  - *sources disagree*
  - *another model:* only another model backs it, also where the words say so
  - *not known:* nothing that was read says it
- **What stands on one site alone gets none.** The list says how many such facts there are.
- **In the list alone** stands a doubt about something the sketch does not draw. The guide says which, and the person sees it. So does what the review gave no verdict on.
- **The person may drop a mark,** with why. The list still names the doubt.
- **An idea has none,** and its page says "an idea". Nor has an element that is not real.
- **Where no review was made,** the page says "held against no source".

### 2. Where the marks come from

- **A command works them out** from the review, and the request holds them. Each names its finding, its element and its frame. Where the words judged do not tell these, the guide does.
- **The person sees them before their yes,** and no request is written without them.
- **No new claim.** In the list, a mark repeats the words that were judged. Only for what was left out are the words the guide's, which the person reads when they give their why.
- **Apart from what was judged.** The review does not cover the marks, so adding them leaves it standing. Once the words are judged again, the marks are worked out anew.
- **The sketcher draws them,** since only it knows where there is room.
- **It may add *not known* itself,** and no other kind, at a detail it had to make up that bears on the sketch's question. The list names its other made-up details.

### 3. How they read

- **At the thing itself:** a dashed outline, a number, and the kind as the label. It is no part of the element's own drawing, so a kept drawing carries no doubt into another sketch.
- **The label carries the meaning,** never colour or dashes alone. A frame sent alone still has it.
- **One for each element in a frame,** the worst. The list holds the rest.
- **The list** is written by the save: five lines, the worst first, then how many more, which a tap opens. It quotes no source.

### 4. What the check holds

- **From the page's text:** each mark stands at its element, in its frame, in the exact words.
- **In the browser:** it is seen, it touches its element, and its lettering can be read ([product-development:DEC-008-element-views] point 4).
- **Whether it reads well** stays with the sketcher and the review of the pictures.
- **Every sketcher has to draw them.** One from elsewhere cannot be used until its makers update it ([product-development:DEC-007-sketching-elements] point 9).

### 5. When a doubt is settled later

- **A saved page never changes.** `show`, the status and the explorer say which mark may have its answer, and what came into doubt since. Where the request names no used thing of a field place, they say only how many passages are newer.
- **The guide offers to draw it again.** The sketch is not listed as needing a look ([product-development:DEC-012-field-places] point 4).

## Rationale

- **Why on the drawing.** A drawing is looked at, printed and sent without its review.
- **Why only what is in doubt.** In the example of [product-development:DEC-017-field-places-reviewed], nine of fourteen lines stand on one site. Marks nearly everywhere would hide the one that matters.
- **Why the sketcher may add this mark, and no annotation.** An annotation could state a behaviour nobody gave. Two fixed words cannot.

### Alternatives considered

- **A mark for one site alone too.** In the coat's sketch, four marks in place of one.
- **Doubt marks as annotations.** The review covers an annotation's words, so each mark made from it would ask for another.
- **A fainter line for what is in doubt.** Nobody reads it without a key.

### Not decided here

- Marks on sketches already saved.
- A switch that hides the marks.

## Implications

It lands no earlier than DEC-017, on whose edits its own rest.

### Edits to accepted records

Each is a refinement per this record, made once it is accepted.

1. **DEC-001 point 3, "The person decides":** "and why to go on against a fact review (refinement per [product-development:DEC-015-facts-reviewed-for-sketches])," becomes "why to go on against a fact review (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]), and which doubt marks are dropped (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]),".
2. **DEC-001 point 4, "a sketch":** "and annotations, which show none, with the person's behaviour notes" becomes "and annotations and doubt marks (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]), which show none, with the person's behaviour notes".
3. **DEC-001 point 4, its words:** after "such as an arrow or a stamp of time (refinement per [product-development:DEC-007-sketching-elements]);" comes a new line, "**a doubt mark:** a mark on a sketch of how a real thing was, which says that something drawn there is in doubt, and how (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]);".
4. **DEC-001 point 4, "Words it does not use for its own":** "a mark that helps a sketch read is an *annotation*." becomes "a mark that helps a sketch read is an *annotation*. One that says what is in doubt is a *doubt mark*, named in full, since an element and a part of a field place have marks of their own (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".
5. **DEC-002 point 10, "A file stores what a person wrote or decided":** "a sketch request and its annotations and notes," becomes "a sketch request and its annotations, its notes and its doubt marks (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]),".
6. **DEC-002 point 10, "Worked out each time it is read":** "which sketches need a look (refinement per [product-development:DEC-007-sketching-elements])," becomes "which sketches need a look (refinement per [product-development:DEC-007-sketching-elements]), which doubt marks may have their answer and what came into doubt since (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]),".
7. **DEC-002 point 11, "Errors":** "the policy, the shipped script and the elements' words the save puts in excepted;" becomes "the policy, the shipped script, the elements' words and the list of doubts (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]) the save puts in excepted;".
8. **DEC-002 point 11, the status:** "those of a real thing not reviewed (refinement per [product-development:DEC-015-facts-reviewed-for-sketches])," becomes "those of a real thing not reviewed (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]), the doubt marks that may have their answer and what came into doubt since (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]),".
9. **DEC-007, "In plain terms":** "which show no element, and a scene's plain ground." becomes "which show no element, its doubt marks, which say what is in doubt (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]), and a scene's plain ground.".
10. **DEC-007, its decision in one paragraph:** "with annotations that show none," becomes "with annotations and doubt marks (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]) that show none,".
11. **DEC-007 point 2, "Every drawn thing is in a part":** "Only an annotation (below) and a scene's plain ground are not." becomes "Only an annotation (below), a doubt mark (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]) and a scene's plain ground are not.".
12. **DEC-007 point 2, "The scene too":** "the annotations (below), the behaviour notes (point 4)," becomes "the annotations (below), the doubt marks (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]), the behaviour notes (point 4),".
13. **DEC-007 point 2, "Annotations":** after "a note says how the product should work, an annotation helps the picture read." comes a new bullet, "**Doubt marks.** In a sketch of how a real thing was, a *doubt mark* stands at a part and says that what is drawn there is in doubt, and how. The request holds them, and a sketcher adds none of its own but *not known* (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch] points 1 and 2).".
14. **DEC-007 point 2, "Marked in the page, never made by a script":** "Parts, labels, annotations, notes and frames are written in the page's markup." becomes "Parts, labels, annotations, doubt marks (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]), notes and frames are written in the page's markup.".
15. **DEC-007 point 2, the same bullet:** "it creates no part, label, annotation, note or frame." becomes "it creates no part, label, annotation, doubt mark, note or frame.".
16. **DEC-007 point 5, "What it is":** "and is not started where its words changed until they are judged again (refinement per [product-development:DEC-015-facts-reviewed-for-sketches])." becomes "and is not started where its words changed until they are judged again (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]). It holds the doubt marks its latest review asks for, or the person's why for each one dropped, and is neither written nor started without them (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".
17. **DEC-007 point 5, "A redraw starts from the last request":** "The guide proposes the carried annotations with the redraw, and the person's yes to the request takes them." becomes "The guide proposes the carried annotations with the redraw, and the person's yes to the request takes them. Doubt marks are not carried, but worked out anew (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".
18. **DEC-007 point 6, "Its data file":** "its annotations, each with the request's number;" becomes "its annotations, each with the request's number; its doubt marks (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]);".
19. **DEC-007 point 8, "Drawn in the agent workspace":** "and what it shows that nobody described; any annotation it judges would help," becomes "and what it shows that nobody described, and at which of that it drew a doubt mark (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]); any annotation it judges would help,".
20. **DEC-007 point 8, "Always, from the page's text":** "a drawn thing outside a part, an annotation or the marked ground," becomes "a drawn thing outside a part, an annotation, a doubt mark or the marked ground,".
21. **DEC-007 point 8, the same bullet:** "an annotation the request asks for that the page does not draw;" becomes "an annotation the request asks for that the page does not draw; a doubt mark the request holds that the page lacks, or draws at another element, in another frame or in other words, and one the request does not hold, save *not known* at a detail nobody described (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]);".
22. **DEC-007 point 8, "Where a browser the command can drive is installed":** "so a part hidden at load and shown later passes." becomes "so a part hidden at load and shown later passes. It finds, too, a doubt mark that is seen in no state, that does not touch its element, or whose lettering is smaller than [product-development:DEC-008-element-views] point 4 allows (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".
23. **DEC-007 point 8, "Saved all or none":** "the shipped script and the elements' words the outline shows (point 2)," becomes "the shipped script, the elements' words the outline shows (point 2) and, for a sketch of how a real thing was, the list of what is in doubt (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]),".
24. **DEC-007 point 9, "Out":** "each annotation with the request's number, each storyboard frame with its number and caption," becomes "each annotation with the request's number, each doubt mark with its number, its kind and the part it stands at (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]), each storyboard frame with its number and caption,".
25. **DEC-007 point 9, "The promise":** "it draws only the elements and annotations requested and writes no element;" becomes "it draws only the elements, annotations and doubt marks requested, adds no doubt mark but *not known* at a detail nobody described (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]), and writes no element;".
26. **DEC-007 rationale, "Why annotations, apart from parts and elements":** "an added arrow could state a behaviour the person never gave, and no check would see it." becomes "an added arrow could state a behaviour the person never gave, and no check would see it. The one doubt mark it may add says *not known*, in fixed words, and can state none (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".
27. **DEC-008 point 1, "What lies in it":** "It holds no label, annotation, behaviour note or frame," becomes "It holds no label, annotation, doubt mark (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]), behaviour note or frame,".
28. **DEC-008 point 8, "inside a new view":** "a label, annotation, note, frame or `id`;" becomes "a label, annotation, doubt mark (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]), note, frame or `id`;".
29. **DEC-009 point 5, "Only what is seen counts":** "A part, or an annotation the request asks for, that is seen in no state is a finding." becomes "A part, an annotation the request asks for, or a doubt mark (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]), that is seen in no state is a finding.".
30. **DEC-015 point 1, "A sketch of the person's own idea":** "The product may differ freely from any real thing." becomes "The product may differ freely from any real thing. Its page says that it is an idea, and holds no doubt mark (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".
31. **DEC-015 point 4, "One run":** "and what a redraw changes or brings along." becomes "and what a redraw changes or brings along. The doubt marks, made from the review, are no part of it (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".
32. **DEC-015 point 4, "One verdict for each claim":** "Each but *no source* names an answer." becomes "Each but *no source* names an answer. Of a claim that *holds*, the reviewer says where only another model backs it (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".
33. **DEC-015 point 5, "The person sees":** "What holds is a number." becomes "What holds is a number. They see, too, the doubt marks the drawing will have (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".
34. **DEC-015 point 5, "The words drawn are the words judged":** "They are then judged again, and the new review joins the same request." becomes "They are then judged again, the new review joins the same request, and its doubt marks are worked out anew (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".
35. **DEC-015 point 6, "One run judges the finished pictures":** "It gets them with the proposal, the answers, the findings," becomes "It gets them with the proposal, the doubt marks (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]), the answers, the findings,".
36. **DEC-015 point 6, "It looks for":** "and a guess drawn as if it were known." becomes "and a guess drawn as if it were known, with no doubt mark (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".
37. **DEC-015 point 7, "Shown with the sketch":** "whether it was reviewed, and how many passages are newer." becomes "whether it was reviewed, and how many passages are newer. The page itself lists what is in doubt, and how many facts stand on one site alone (refinement per [product-development:DEC-018-doubts-marked-on-a-sketch]).".
38. **DEC-015 "Not decided here":** the line "- marks on the drawing itself for what is not known" goes.
39. **DEC-017 "Not decided here":** the line "- Marks on a drawing for what is not known." goes.

### What follows in the build

- **The sketcher point's version rises,** since the promise changes. Until it is updated, a sketcher another capability supplies drops out, and an entry in a project's own file is an error (COR-052 points 3 and 6). The release notes say so.
- **Schemas** only gain: the doubt marks of a request and of a saved sketch, the person's why for one dropped, which made-up detail a sketcher marked, and that only another model backs a claim. No file has to move. A request still open from before gets its marks before its sketcher starts.
- **Commands:** the writing, the redrawing and the start of a request; the check and the save; `show`, the status and the explorer. The count of facts on one site follows [product-development:DEC-017-field-places-reviewed] point 5, by the sites of the answers that back a claim.
- **The definitions of the sketcher, the fact reviewer and the guide, the default style with its reference drawing, the skill and the README.**
- **Tried before it ships,** on a lamp, a coat and a dance, each with every kind of doubt planted, on a phone and printed in grey. Somebody who sees only the drawing says what is in doubt. The marks in each frame are counted. It does not ship as it is where:
  - a planted doubt has no mark, or reads as known
  - a mark hides what it stands at
  - something known is marked as in doubt
- **Tests** hold:
  - a request refused that lacks a mark its review asks for, and taken with the person's why for a dropped one, which the list still names
  - a review still standing once its marks are added, and the marks worked out anew once words are judged again
  - a claim that only another model backs marked, though the claim says so and holds
  - what the words judged do not place refused until the guide says its element and frame, or that it is not drawn
  - a page refused that lacks a mark, or has it at another element, in another frame or in other words
  - a sketcher's own *not known* taken at a detail it handed back as made up, and refused anywhere else, as is any other kind
  - a mark a script makes, or one inside a view, refused
  - one mark for each element in a frame, the worst, and the rest in the list
  - a list of five lines and a count, with no word of a source's quote
  - a fact on one site counted and not marked
  - no mark on an idea, nor on an element that is not real, and the line on a sketch held against no source
  - a saved page unchanged, and its sketch not listed as needing a look, once a mark may have its answer
  - a sketch saved before this record raising no error
