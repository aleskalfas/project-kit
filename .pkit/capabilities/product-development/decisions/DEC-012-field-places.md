---
id: DEC-012
title: How a field worked is kept place by place, each statement with its source
status: accepted
date: 2026-12-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** between the research and the product stands how it really worked: one record for each place people worked at, saying how the work ran, and what each thing there was for, how it was worked and what went wrong. Each statement has its source, or says that none was found. The person builds these with the guide.

Say a person shapes a home espresso machine, and a photo of a 1950s café shows a long lever. The record of the barista's side says what it did: it pressed the water through the coffee. It says too, step by step, how a cup was made.

## Context

- **The gap.** A report's findings are prose, and a picture's description says what is visible ([product-development:DEC-005-field-exploration] point 2, [product-development:DEC-010-field-pictures] point 4). Neither says what a control was for.
- **No source is checked yet.** Every quote is taken from a fetching tool's output ([product-development:DEC-003-product-research] point 2). A tidy table hides that.

## Decision

**A product keeps a record of each *field place*: its account and the things used there, in statements that each cite a source, or marks. The guide drafts it from quoted passages, an agent holds it against them, the person sees what is open, and their yes writes it (refinement per [product-development:DEC-017-field-places-reviewed]).**

### 1. A field place

- **What it is.** A place or a role in the field where people worked, in the person's words, such as "the barista's side". One file in the product's folder, its id numbered and named as a shaping point's: `cafe--fp-001-baristas-side`. The slug never changes, though the place's name may.
- **Its account:** what the place was for; how the work ran, in a few ordered steps that name the things used, here or, by its full id, at another place (refinement per [product-development:DEC-014-models-of-a-field]); and what it received from other places and passed to them.
- **The things used there,** each a row with a name and a number that is never given again: `cafe--fp-001-baristas-side--ut-003`. A *used thing* is anything people worked with or went by: a control, a gauge, a tool, a paper, a spoken order; and, where it is named as a piece of another, something nobody touched, such as a pump (refinement per [product-development:DEC-014-models-of-a-field]). It may be a whole, such as the machine, and something done, such as pressing the water (refinement per [product-development:DEC-020-two-linked-models]).
- **Each row's parts, a closed list:** what it was for; how it was worked; what it acted on; what showed the effect; what went wrong; the used things it was made of; how those worked together, in a few steps in the guide's words, which cite no source and say only what the statements at it and its pieces say; other names for it, the trade's or a model's, each with its source (refinement per [product-development:DEC-014-models-of-a-field]); and the field pictures that show it, each with the one or more things the viewer named there that it is. Beside these parts, a row may hold statements that a model *had none*, each with its source. Where it holds none, nothing is missing (refinement per [product-development:DEC-021-levels-of-both-models]).
- **When two are one.** Things that stood at a place together are two, even where they served one purpose, as a button and the hand wheel for when its motor failed. The same thing in another make, period or shape is one, and so is what did the same job in the same control, a lever in one model and a switch in another (refinement per [product-development:DEC-014-models-of-a-field]). The difference limits a statement.

Say *the called order* is a row beside *the brewing lever*: it told the barista what to make, was called from the till and called back, and acted on the next cup.

### 2. Sourced, not found, or does not apply

- **A statement** is a sentence or two, with the sources it cites, all in the product's evidence file, and, where it holds only for some, for which period or kind; and, where the product has models, the models it is of, or *model not said* where its source names none (refinement per [product-development:DEC-014-models-of-a-field]). Of what a thing acted on, or what showed the effect, it may name the used things it says so of, wherever they stand (refinement per [product-development:DEC-020-two-linked-models]).
- **Every part of the account and of a row,** save a row's pieces, how they worked together and its other names (refinement per [product-development:DEC-014-models-of-a-field]), holds statements, or one of two marks: *not found*, where no passage kept for the product says it, or *does not apply*, as what a gauge acted on. A part with neither reads *not written yet*, which is no error. Where the product has models, a mark names its models, so one part may hold a statement of one model and a mark for another (refinement per [product-development:DEC-014-models-of-a-field]).
- **A name can say the purpose:** a "boiler pressure gauge" showed the boiler's pressure. Only a name a source uses can, never one the guide or the person made (refinement per [product-development:DEC-014-models-of-a-field]).
- **Where sources disagree,** both statements stand, each with its source.
- **Where a finding says more than its passage,** it is no source. The part stays *not found*, and a question at the place says what the finding claims, and where. The guide gathers such questions and proposes them as one more part of the exploration, on the person's yes, to bring back the passage.
- **A guess is never a statement.** It stands as a question at the place, with its reason: "Was the second lever for the steam? It sits by the boiler." Research is given the question without the guess, which would lead the search.
- **A question is kept, answered or dropped** on the person's word.

### 3. Drafted from passages, written on the person's yes

- **From the passage, not the finding.** The guide goes through a report's findings, and drafts each statement from the passage its evidence record quotes. Saved reports serve too, with no new search for what their passages say.
- **The person sees what the fact review left open,** and, where there was none, each statement with its passage (refinement per [product-development:DEC-017-field-places-reviewed]), before their yes, which may cover a whole place. A passage in another language comes with a translation, marked as the guide's.
- **The yes says** that each row is one thing, and that the rest is kept on the reviewer's word or, where it was not reviewed, unchecked (refinement per [product-development:DEC-017-field-places-reviewed]). It never says that a source is right.
- **Changed the same way,** with who and when. A place or a used thing, or a model or a tie of one (refinement per [product-development:DEC-014-models-of-a-field]), found wrong or double is set aside with why, naming the one that takes its place, where one does.
- **Committed no earlier than its reports.** A place that names a picture or a source of a report still waiting for the person's second yes waits with it (DEC-010 point 6). So does a place that names a model, or a used thing at another place, not yet committed (refinement per [product-development:DEC-014-models-of-a-field]).

### 4. It backs nothing

Nothing rests on a field place but what an element takes after, which flags no drawing (refinement per [product-development:DEC-016-elements-take-after]), and the words of a sketch of how it was, which is said to be older than they are but is not asked about (refinement per [product-development:DEC-020-two-linked-models]); and it moves no support. A fact the design must rest on becomes a factor, judged there. The product may differ from its field freely. A product split off takes none.

### 5. What the researcher is asked for

For each thing people used, its findings say what it was for, how it was worked, what it acted on, what showed the effect and what went wrong, as far as sources say, and each evidence record quotes the passage that says it. Each finding names the exact model it is about, as its source does, or says that the source names none. Where a thing was made of parts that each did something, its findings say so for each part, those nobody touched among them (refinement per [product-development:DEC-014-models-of-a-field]). The researcher gains no tool, its report no key, and it is given nothing more of the product.

### 6. Read on one page

- **A command builds one page of a product's field places,** each opening with its account, then its things, then its questions, and, where the product has models, the two views of [product-development:DEC-014-models-of-a-field] point 4 (refinement per [product-development:DEC-014-models-of-a-field]). On a narrow screen each thing is a card, its parts one under another. *Not found* and both sides of a disagreement stand in the open.
- **Said once, at the top:** that the passages are a fetching tool's, copied or summed up, and nobody checked them against their pages. Each statement shows how sure it is, and opens its passages. A part shows what was left out of it (refinement per [product-development:DEC-017-field-places-reviewed]).
- **Held to DEC-010 point 6's rules** for the page of pictures: no script, nothing loaded, all words shown as text, with whose they are. A picture stands with its owner, licence and any warning, or says that it is removed or not on this computer.
- **Where it lies:** in the agent workspace, never in the project. The guide may send it ([product-development:DEC-011-pages-sent]).
- **On the page of a report's pictures,** a thing the viewer named shows its purpose only where a row names it, with the place, and how sure the viewer was that the thing is there.

## Rationale

- **Why by place.** A list of things does not say how the work ran.
- **Why from passages.** A finding is an agent's reading, and may say more than its source.

### Alternatives considered

- **One file for each thing.** A thing used at two places would be written once, but the account would have no home.
- **The purpose written by the viewer, at each picture.** It sees and does not know, so it would guess.
- **A checked list of things in each report.** Saved reports would have none, and the person sees each passage anyway.

### Not decided here

- Links from the product's shaping points or choices to a used thing, and what flags them; an element's are decided (refinement per [product-development:DEC-016-elements-take-after]). A row keeps its id and all it says in itself, save what its pieces say, so a link needs no rewrite, and one of a shaping point or a choice that flags would rest on the row's fingerprint and its pieces' (refinement per [product-development:DEC-014-models-of-a-field]).
- Numbers that show where each thing is in a picture, and a second look at pictures already kept.

## Implications

It lands no earlier than DEC-011, which it cites.

### Edits to accepted records

1. **DEC-001 point 3,** "The person decides": "and an owner or a licence the person states (refinement per [product-development:DEC-010-field-pictures]). An agent explains" becomes "and an owner or a licence the person states (refinement per [product-development:DEC-010-field-pictures]), and each field place's statements and marks, and which of its things are one (refinement per [product-development:DEC-012-field-places]). An agent explains".
2. **DEC-001 point 4,** after "**a field picture:** …": a new line, "**a field place:** a place or a role in a field the product explored, with how the work there ran and the *used things* people worked with or went by, each statement citing its source; a used thing is not a thing the viewer named in a picture, which cites none (refinement per [product-development:DEC-012-field-places]);".
3. **DEC-001 point 8,** after "**A field's pictures** …": a new bullet, "**A field's places** are drafted from the passages reports cite, back nothing, and move no support (refinement per [product-development:DEC-012-field-places]).".
4. **DEC-002 point 3,** `products/<product>/`: "its explorations (refinement per [product-development:DEC-005-field-exploration])," becomes "its explorations (refinement per [product-development:DEC-005-field-exploration]), its field places (refinement per [product-development:DEC-012-field-places]),".
5. **DEC-002 point 6,** "A product's records": "So do a shaping point's and a variation's ids (refinement per [product-development:DEC-006-shaping-a-product])." becomes "So do a shaping point's and a variation's ids (refinement per [product-development:DEC-006-shaping-a-product]), and a field place's, whose used things are numbered within it (refinement per [product-development:DEC-012-field-places]).".
6. **DEC-002 point 6,** "References that must resolve": "the field pictures a sketch request names (refinement per [product-development:DEC-010-field-pictures])," becomes "the field pictures a sketch request names (refinement per [product-development:DEC-010-field-pictures]), the field pictures a field place names (refinement per [product-development:DEC-012-field-places]),".
7. **DEC-002 point 8,** "Evidence": after the sentence that begins "A research file, and a research note, cites a study by its slug" comes "A field place cites its sources by their slugs in its product's evidence file (refinement per [product-development:DEC-012-field-places])."
8. **DEC-002 point 10,** "A file stores what a person wrote or decided": "and an owner or a licence the person states (refinement per [product-development:DEC-010-field-pictures])." becomes "and an owner or a licence the person states (refinement per [product-development:DEC-010-field-pictures]), and a field place and its questions (refinement per [product-development:DEC-012-field-places]).".
9. **DEC-002 point 11,** "Errors": "a sketch request naming a field picture no record holds;" gains after it "a field place naming a field picture no record holds or a thing its description does not name, or citing a slug the product's evidence file does not hold; a step naming a used thing its place lacks; a field place or a used thing set aside for one the product does not hold (refinement per [product-development:DEC-012-field-places]);".
10. **DEC-002 point 11,** the status: "the field pictures not looked at (refinement per [product-development:DEC-010-field-pictures])," becomes "the field pictures not looked at (refinement per [product-development:DEC-010-field-pictures]), each field place with its open questions (refinement per [product-development:DEC-012-field-places]),".
11. **DEC-005, "In plain terms":** "a factor or a principle to write, or an idea to take on, is the person's." becomes "a factor or a principle to write, a field place to keep (refinement per [product-development:DEC-012-field-places]), or an idea to take on, is the person's.".
12. **DEC-005 point 3,** "Read together": "a factor or a principle to write, or an idea to take on. A report's sources" becomes "a factor or a principle to write, a field place to keep (refinement per [product-development:DEC-012-field-places]), or an idea to take on. A report's sources".
13. **DEC-006 point 6,** "What it does not take": "which stay with the original, where the record of where it came from leads a person to them;" gains after it "field places, which stay with it too (refinement per [product-development:DEC-012-field-places]);".
14. **DEC-010 point 6,** "One page for looking": "with their descriptions, owners and licences," becomes "with their descriptions, what the things in them were for where a field place says so (refinement per [product-development:DEC-012-field-places]), owners and licences,".

### What follows in the build

- A schema for a field place, and numbers for the used things within it.
- Commands to start a place, write its account and its rows, change or set aside a place or a row, keep, answer or drop a question, show a place with its passages, and build the page.
- The check, the status, `show`, the guide's and the researcher's definitions, the skill's research steps, and the README.
