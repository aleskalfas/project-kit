---
id: DEC-014
title: What is known of a field says which model it is of, and one control is compared across models
status: accepted
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a product that draws on real things, such as old espresso machines, learns from many models of them. Each statement and each picture says which model it is about, or that its source names none. A control is described once, by what it was for and by what each of its pieces did. So a person sees one control in every model side by side, or one model with all its controls and what is still missing to build it.

Say the barista pressed water through the coffee with a lever on the Gaggia Classica, and with a pump, started by a switch, on the Faema E61. "Pressing the water" is one control. The page says what it was for, then what the barista moved on each of the two. Seen from the Faema, it shows all the Faema's controls, and that nothing was found on what went wrong with its pump.

## Context

- **The gap.** A statement may say for which kind it holds, in free words ([product-development:DEC-012-field-places] point 2), and a picture says nothing of it. So a fact of one model can slip into another.
- **What was tried,** on 2026-12-28: an example page made by hand from two real reports, with three controls and four models. Twice the person found that the pictures did not match the control, until each stood at its model and at the piece it shows.
- **What the reports showed.** Several sources name no model, one device may be built into several, and some tell of one single machine in a museum.

## Decision

**A product keeps a list of its field's models and how they belong together. Each statement and each field picture names the models it is of. A used thing may name the pieces it was made of. The page of field places compares a control across models, and shows a model with all its controls and gaps.**

### 1. Models

- **A *model*** is an entry in the product's list, with a name, an id that is never given again, as `cafe--mo-002-faema-e61`, and which of four it is:
  - a type, such as the Faema E61;
  - a group of types, such as lever machines;
  - one single thing, such as the E61 in a museum;
  - a device built into others, such as a brewing group.
- **Two ties join them, each with its source:** *is one of*, as the museum's machine is one of the Faema E61, and *was built into*, as the brewing group was built into a machine.
- **A fact goes down *is one of*, through any number of ties,** and is shown under the model's own, by the name of the model it is of (refinement per [product-development:DEC-021-levels-of-both-models]). Up, it is shown across one tie, as an example. So it is from a device to what it was built into, never back. What came up, or from a device, goes no further. It always says whose it is, and is not counted as the model's own.
- **The person chooses which are compared.** The list is one file. Of the list, an element's link rests on the entries of the models it names, and only on whether each is set aside (refinement per [product-development:DEC-016-elements-take-after]), and, through *is one of*, on what comes down to it (refinement per [product-development:DEC-021-levels-of-both-models]). A later link of a shaping point or a choice that flags would rest on that model's entry alone.
- **One set aside** is read as the one that takes its place. Where none does, what names it stands with *of models not compared*.

### 2. Which model it is of

- **A statement names its models,** or reads *model not said* where its source names none. It never reads as true of all. That a model had no such thing takes a statement too, kept at the thing itself, as *had none* (refinement per [product-development:DEC-021-levels-of-both-models]).
- **A mark names its models.** *Does not apply* that names none holds for every model, those added later too.
- **A field picture names the models it shows,** on the person's word. The guide proposes them from the caption, the page, or a maker's plate the picture viewer read, never from what it only recognised.
- ***Not asked yet*** is what a picture, a statement or a *not found* reads until the person was asked, as one from before the first model. A compared model a part says nothing of reads *not written yet*.
- **A picture's models are kept beside its rights,** with where they came from. A second look leaves them as they are, and they hold no second look back.

### 3. A control, by its pieces and what each did

- **A used thing may name the used things it was made of,** its *pieces*, in the order they worked. A piece may have pieces of its own (refinement per [product-development:DEC-020-two-linked-models]). Pressing the water is made of what the barista moved, what pushed the water and what showed the pressure. A piece may be something nobody touched, such as a pump, may belong to several controls, and may stand at another place.
- **What did the same job in the same control is one,** a lever in one model and a switch in another. Where one model had two for one purpose, as a button and the hand wheel for when its motor failed, they stay two.
- **Named for what it did,** in words anyone knows. The trade's word, and what each model called it, stand beside the name, each with its source.
- **What is said at a piece is not said again at the control.** A picture stands at the piece it shows. Where none shows what people worked, the page says so.
- **How the pieces worked together** is explained in a few steps, marked as the guide's words, which say only what the statements at the control and its pieces say. Where one of those was written anew since, the page says so.
- **A piece set aside stays named** until the control is written anew. The command that sets it or its place aside says which controls and steps still name it.
- **A place is a role, the same in every model.** Where a control stood in one model is a statement. One that two roles used is kept once, and the other place's steps name it.

### 4. Seen from the control, and from the model

The page of field places gains two views once the product's list holds a model, and each leads to the other. Any used thing can be compared, a called order too.

- **A table on top:** a line for each used thing that has pieces or is no piece of another (refinement per [product-development:DEC-020-two-linked-models]), against each compared model.
  - It counts one row for each piece directly its own (refinement per [product-development:DEC-020-two-linked-models]) and one for what went wrong with the whole or, for a thing of no pieces, one for each of its parts but what it was for.
  - A row is known once it holds a statement of the model's own that is not contested (refinement per [product-development:DEC-017-field-places-reviewed]). One that holds only what comes down, or only what comes from a device, is counted apart, each by its name: "3 of 5, 1 in general, 1 from a device built in". What came up is not counted (refinement per [product-development:DEC-021-levels-of-both-models]).
  - A row that does not apply to the model is left out, and pictures do not count.
- **By control:** its purpose, how its pieces worked together, then piece by piece the compared models beside one another, with their pictures. It ends with *said of no named model* and *of models not compared*.
- **By model:** all that is known of it, control by control, and at the end what is still missing to build it, down to each part of each piece.
- **One model alone,** by a tap, and all of them again by another.

### 5. Written as a place is

- **The guide drafts, the person's yes writes** (DEC-012 point 3), from what the reports already say first. So it is with models and ties, each shown beside its passage, since no fact review judges them (refinement per [product-development:DEC-017-field-places-reviewed]), save *is one of*, which the fact reviewer judges (refinement per [product-development:DEC-021-levels-of-both-models]).
- **The researcher names the exact model** of each finding, as its source does, and what each piece of a thing did.
- **What waits, waits together.** A list of models with a tie from a report that waits, waits with it, and so does a place that names a model or a used thing not yet committed.
- **Without a model in the list,** nothing here is asked.
- **It backs nothing** (DEC-012 point 4). Which model a product recreates, or whether it mixes them, the person decides when they shape the product.

## Rationale

- **Why ties.** Without them, a fact of one museum's machine is either lost to its type or passed off as the whole type's.
- **Why one, never two.** A brewing group fitted later into the museum's machine would otherwise become a fact of every E61. So what came up goes no further (refinement per [product-development:DEC-021-levels-of-both-models]).

### Alternatives considered

- **One record for each model, with all its controls.** It shows a model well, says the same thing many times, and compares nothing.
- **A fixed list of pieces.** Pressing water and calling an order have none in common.
- **A file of the product's controls, apart from its places.** Each place would be written in two files on two yeses, and every place's write would touch the same one.

## Implications

It lands no earlier than DEC-012 and DEC-013, whose words it changes.

### Edits to accepted records

1. **DEC-012 point 1, "The things used there":** "a control, a gauge, a tool, a paper, a spoken order." becomes "a control, a gauge, a tool, a paper, a spoken order; and, where it is named as a piece of another, something nobody touched, such as a pump (refinement per [product-development:DEC-014-models-of-a-field])."
2. **DEC-012 point 1, "Its account":** "in a few ordered steps that name the things used;" becomes "in a few ordered steps that name the things used, here or, by its full id, at another place (refinement per [product-development:DEC-014-models-of-a-field]);"
3. **DEC-012 point 1, "Each row's parts":** "what went wrong; and the field pictures that show it, each with the one or more things the viewer named there that it is." becomes "what went wrong; the used things it was made of; how those worked together, in a few steps in the guide's words, which cite no source and say only what the statements at it and its pieces say; other names for it, the trade's or a model's, each with its source (refinement per [product-development:DEC-014-models-of-a-field]); and the field pictures that show it, each with the one or more things the viewer named there that it is."
4. **DEC-012 point 1, "When two are one":** "The same thing in another make, period or shape is one, and the difference limits a statement." becomes "The same thing in another make, period or shape is one, and so is what did the same job in the same control, a lever in one model and a switch in another (refinement per [product-development:DEC-014-models-of-a-field]). The difference limits a statement."
5. **DEC-012 point 2, "A statement":** "and, where it holds only for some, for which period or kind." becomes "and, where it holds only for some, for which period or kind; and, where the product has models, the models it is of, or *model not said* where its source names none (refinement per [product-development:DEC-014-models-of-a-field])."
6. **DEC-012 point 2, "Every part of the account and of a row", its start:** "**Every part of the account and of a row** holds statements," becomes "**Every part of the account and of a row,** save a row's pieces, how they worked together and its other names (refinement per [product-development:DEC-014-models-of-a-field]), holds statements,"
7. **DEC-012 point 2, "Every part of the account and of a row":** after "A part with neither reads *not written yet*, which is no error." comes "Where the product has models, a mark names its models, so one part may hold a statement of one model and a mark for another (refinement per [product-development:DEC-014-models-of-a-field])."
8. **DEC-012 point 2, "A name can say the purpose":** after "a "boiler pressure gauge" showed the boiler's pressure." comes "Only a name a source uses can, never one the guide or the person made (refinement per [product-development:DEC-014-models-of-a-field])."
9. **DEC-012 point 3, "The yes says":** "that each statement follows from its passage, and each row is one thing, never that a source is right." becomes "that each statement follows from its passage and is of the models it names (refinement per [product-development:DEC-014-models-of-a-field]), and each row is one thing, never that a source is right."
10. **DEC-012 point 3, "Changed the same way":** "A place or a used thing found wrong or double is set aside with why," becomes "A place or a used thing, or a model or a tie of one (refinement per [product-development:DEC-014-models-of-a-field]), found wrong or double is set aside with why,"
11. **DEC-012 point 3, "Committed no earlier than its reports":** after "waits with it (DEC-010 point 6)." comes "So does a place that names a model, or a used thing at another place, not yet committed (refinement per [product-development:DEC-014-models-of-a-field])."
12. **DEC-012 point 5:** after "and each evidence record quotes the passage that says it." comes "Each finding names the exact model it is about, as its source does, or says that the source names none. Where a thing was made of parts that each did something, its findings say so for each part, those nobody touched among them (refinement per [product-development:DEC-014-models-of-a-field])."
13. **DEC-012 point 6, "A command builds one page":** "each opening with its account, then its things, then its questions." becomes "each opening with its account, then its things, then its questions, and, where the product has models, the two views of [product-development:DEC-014-models-of-a-field] point 4 (refinement per [product-development:DEC-014-models-of-a-field])."
14. **DEC-012 "Not decided here":** "A row keeps its id and all it says in itself, so a link needs no rewrite, and one that flags would rest on the row's fingerprint alone." becomes "A row keeps its id and all it says in itself, save what its pieces say, so a link needs no rewrite, and one that flags would rest on the row's fingerprint and its pieces' (refinement per [product-development:DEC-014-models-of-a-field])."
15. **DEC-013 point 3, "The new description waits":** after "Then it takes the old one's place, whole, in the record, the report and its copy, with who said yes and the day." comes "Which models the picture shows stays as it was (refinement per [product-development:DEC-014-models-of-a-field])."
16. **DEC-010 point 1, "One record of a report's pictures":** "its rights (point 7), its description, and whether it is in the project." becomes "its rights (point 7), its description, the models it shows, once the person said which (refinement per [product-development:DEC-014-models-of-a-field]), and whether it is in the project."
17. **DEC-010 point 6, "One page for looking":** "what the things in them were for where a field place says so (refinement per [product-development:DEC-012-field-places]), owners and licences," becomes "what the things in them were for where a field place says so (refinement per [product-development:DEC-012-field-places]), the models they show (refinement per [product-development:DEC-014-models-of-a-field]), owners and licences,"
18. **DEC-001 point 3, "The person decides":** "and each field place's statements and marks, and which of its things are one (refinement per [product-development:DEC-012-field-places]). An agent explains" becomes "and each field place's statements and marks, and which of its things are one (refinement per [product-development:DEC-012-field-places]), and a field's models, their ties, which of them are compared, and which a picture shows (refinement per [product-development:DEC-014-models-of-a-field]). An agent explains"
19. **DEC-001 point 4, "a field place":** "people worked with or went by, each statement" becomes "people worked with or went by, or, as a piece of one, that nobody touched (refinement per [product-development:DEC-014-models-of-a-field]), each statement"
20. **DEC-001 point 4, after "**a field place:** …", a new line:** "**a model:** a type of thing from a field the product explored, a group of types, one single thing, or a device built into others, which statements and field pictures are said to be of (refinement per [product-development:DEC-014-models-of-a-field]);"
21. **DEC-001 point 4, "Words it does not use for its own":** after "*Form* stays visual-communication's, for how a piece looks." comes "A field's *model* is neither lean-business's *business model* nor software-analysis's *domain model*, which keep their full names, nor the AI model an agent runs on (refinement per [product-development:DEC-014-models-of-a-field])."
22. **DEC-001 point 8, "A field's places":** after "are drafted from the passages reports cite, back nothing, and move no support (refinement per [product-development:DEC-012-field-places])." comes "The same holds for a field's models and their ties (refinement per [product-development:DEC-014-models-of-a-field])."
23. **DEC-002 point 3, `products/<product>/`:** after "its field places (refinement per [product-development:DEC-012-field-places])," comes "the list of its field's models (refinement per [product-development:DEC-014-models-of-a-field]),"
24. **DEC-002 point 6, "A product's records":** "and a field place's, whose used things are numbered within it (refinement per [product-development:DEC-012-field-places])." becomes "and a field place's, whose used things are numbered within it (refinement per [product-development:DEC-012-field-places]), and a model's, though the models stand in one file (refinement per [product-development:DEC-014-models-of-a-field])."
25. **DEC-002 point 6, "References that must resolve":** after "the field pictures a field place names (refinement per [product-development:DEC-012-field-places])," comes "the models a statement, a mark, a picture or a tie names, and the used things of any place a step names or a used thing is made of (refinement per [product-development:DEC-014-models-of-a-field]),"
26. **DEC-002 point 8, "Evidence":** after "A field place cites its sources by their slugs in its product's evidence file (refinement per [product-development:DEC-012-field-places])." comes "So does a tie of a model (refinement per [product-development:DEC-014-models-of-a-field])."
27. **DEC-002 point 10, "A file stores what a person wrote or decided":** "and a field place and its questions (refinement per [product-development:DEC-012-field-places])." becomes "and a field place and its questions (refinement per [product-development:DEC-012-field-places]), and a field's models, their ties, which are compared, and the models a field picture shows (refinement per [product-development:DEC-014-models-of-a-field])."
28. **DEC-002 point 10, "Worked out each time it is read":** after "which field pictures have no description, and which files are in this checkout (refinement per [product-development:DEC-010-field-pictures])," comes "how much of each control is known of each compared model, and what is missing (refinement per [product-development:DEC-014-models-of-a-field]),"
29. **DEC-002 point 11, "Errors":** "a step naming a used thing its place lacks; a field place or a used thing set aside for one the product does not hold (refinement per [product-development:DEC-012-field-places]);" becomes "a step naming a used thing its place lacks, or, at another place, one the product lacks (refinement per [product-development:DEC-014-models-of-a-field]); a field place or a used thing set aside for one the product does not hold (refinement per [product-development:DEC-012-field-places]); a model's tie with no source, or citing a slug the product's evidence file does not hold; a part marked for a model it also holds a statement of; a used thing made of itself, or of one that is itself made of others (refinement per [product-development:DEC-014-models-of-a-field]);"
30. **DEC-002 point 11, the status:** after "each field place with its open questions (refinement per [product-development:DEC-012-field-places])," comes "the field pictures, statements and marks whose models nobody was asked about, once the product has models (refinement per [product-development:DEC-014-models-of-a-field]),"
31. **DEC-006 point 6, "What it does not take":** after "field places, which stay with it too (refinement per [product-development:DEC-012-field-places]);" comes "the list of its field's models, which stays with them (refinement per [product-development:DEC-014-models-of-a-field]);"

### Not decided here

- Links from a product's shaping points or choices to a model or a used thing; an element's are decided (refinement per [product-development:DEC-016-elements-take-after]).
- Which model each thing is of in a picture that shows several: such a picture stands under each model it names.
- From which year, or in which machines, a device was built in.

### What follows in the build

- A schema for the list of models, and what a field place and a report's pictures gain. The record of pictures only gains, and no field place has been written, so no file has to move.
- Commands to write models and ties, and to say which models a picture shows; the drafting of a place with models, marks and pieces.
- The page, `show`, the status, the check, the guide's and the researcher's definitions, the skill and the README.
