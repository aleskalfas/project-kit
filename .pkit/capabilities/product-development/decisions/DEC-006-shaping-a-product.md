---
id: DEC-006
title: A product is shaped one question at a time, over a skeleton its variations share, replace in part, fold into, or split off from
status: accepted
date: 2026-12-15
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** between the product's intended experience and its principle uses, the person works out what the product is: its *shaping*. They do it one question at a time. Each question is a *shaping point*, such as "how fast must the mechanic reach the rider?", with the options weighed and a state: *open*, *settled* with the answer and why, or *set aside* with why. The shaping points of no variation are the product's *skeleton*. A *variation* is one way of carrying the idea out, such as a repair van or a cargo-bike mechanic: it shares the skeleton, adds shaping points of its own, and may replace a skeleton point with one of its own. In the end the person folds one variation into the skeleton, or splits it off as a product of its own. Every answer is the person's. A question is written once and a state is never erased, so what was tried and set aside stays, with why.

## Context

The capability's chain runs from a product's context through its intended experience and qualities to principle uses and product choices ([product-development:DEC-001-product-development-discipline] point 1). A principle use argues how a principle works *in this product* (point 6), so it needs a product to point at.

The capability's trial on a real product found the gap. With principles, factors, an intended experience and qualities recorded, the product was still a first idea, so no principle use could be argued. What the person did next had no place in the capability, and was lost with the session: they drew from the principles and qualities a skeleton of what any version of the product must do, tried more than one way of carrying it out against that skeleton, settled the product's basic questions one at a time, each with why, and kept the ideas tried and set aside and the questions still open. The guide had to say that this work lay beyond the chain.

Research on a field a product draws on, which this work leans on, is decided by [product-development:DEC-005-field-exploration]. DEC-005 says checking one fact of such a field belongs with the step that gives a product its shape; this record defers it once more, as "Not decided here" says. Sketching the ideas is a record of its own.

The shapes the capability's records set are provisional until its first release that is not a candidate, and change between candidates with no migration (DEC-001 point 10, [product-development:DEC-002-product-data-model] point 13).

## Decision

**The chain gains a step, the product's shaping: shaping points, each one question with its options and a state the person sets, over a skeleton the variations share; and variations, each a way of carrying the idea out, which share the skeleton, add to it and replace parts of it, until the person folds one in or splits it off as a product of its own.**

### 1. The shaping, a step of the chain

- **What it is.** A product's *shaping* is what the product is and does in the large, its basic questions answered, before any product choice: for the repair van, that the mechanic reaches the rider within an hour, that the rider books from the roadside, and that most repairs are done on the spot.
- **Where it sits.** After the intended experience and the qualities, before the principle uses: a settled shaping point answers the experience and the qualities (point 7). The order may still start anywhere (DEC-001 point 3): a person who arrives with the product's shape in mind writes it as shaping points, and it is taken as a hypothesis and checked against the context once the context is built, as a stated experience is.
- **The seam with lean-business.** A variation may differ in how the business works, such as a van's costs against a bike's. That is the business model's ground: the person carries such a difference to lean-business as a variant of their own, and neither a variation nor a split creates one (DEC-001 point 9).

### 2. A shaping point, one question

- **What it holds:** the question, in a sentence; the options weighed, each in a sentence; the variations it belongs to, none for a skeleton point; for a replacing point, the skeleton point it replaces (point 4); the explorations and reports that inform it ([product-development:DEC-005-field-exploration]); the elements it concerns, each a reference that must resolve (refinement per [product-development:DEC-007-sketching-elements]); and its states, each with who set it and when:
  - **open:** not decided, with a note of where it stands, such as being tried in a variation;
  - **settled:** the answer, one of the options or another, why, and the qualities it answers (point 7);
  - **set aside:** why the question, or the idea it stood for, is dropped.
- **The person's word.** The guide may draft a shaping point, and the person's yes writes it. Settling it, setting it aside, opening it again with why, adding an option, an exploration that informs it or a variation it belongs to, naming an element a shaping point concerns, or no longer naming it, with why (refinement per [product-development:DEC-007-sketching-elements]), are each the person's, given only in their own conversation ([product-development:DEC-004-product-guide] point 5).
- **Nothing of the path is lost.** The question is written once, as an exploration's task is: a changed question is a new shaping point, the old one set aside with why. Options are added, never reworded or removed. Each state is kept, with who and when, and the latest is the shaping point's state. A shaping point set aside stays.
- **Where it belongs, fixed.** A skeleton point stays the skeleton's, and a variation's shaping point never leaves a variation it belongs to. A shaping point may be added to another variation, so a question two variations of three share has one home. One that proves to belong elsewhere is written anew there, the old one set aside with why.
- **Numbered and named.** Its id is the product's id, its kind's prefix, its number within the product and a slug naming its question, such as `bike-repair--sp-004-how-fast-we-arrive`, as an exploration's is (DEC-005 point 1).
- **What goes out.** A shaping point's words never reach a researcher: the explorations that inform it are named in the shaping point, never the reverse, and a researcher is given only an exploration's task (DEC-005 point 4).

### 3. The skeleton

- **The skeleton** is the shaping points of no variation, and those of a variation folded in (point 5). Its settled points are what any version of the product does; its open points are questions every version must answer; its points set aside are the path, kept.
- **A variation's whole skeleton** is each skeleton point not set aside, save where a replacing point of the variation, not set aside, takes its place, and each of the variation's own shaping points not set aside.
- **Worked out, never stored.** Which shaping points form the skeleton, and each variation's whole skeleton, are worked out each time they are read.

### 4. A variation, one way of carrying the idea out

- **What it holds:** its idea in a sentence or two, such as "a mechanic on a cargo bike, reaching riders where a van cannot park", and its states, each with who set it and when: *tried*; *set aside*, with why, which the person may undo by trying it again, with why; and *folded in* or *split off*, each final (points 5 and 6). Its states are the person's judgement, as a shaping point's are.
- **Numbered and named,** as a shaping point is: `bike-repair--va-002-cargo-bike-mechanic`.
- **It shares the skeleton.** Every skeleton point holds for the variation as it is, unless the variation replaces it.
- **It adds shaping points of its own,** such as "the bike carries parts for the three commonest motors only".
- **It may replace a skeleton point** by a shaping point of its own that names the skeleton point it replaces, such as "the mechanic reaches the rider within forty minutes in the city centre", replacing "within an hour". A replacing point names a skeleton point only, never another variation's and never itself. Only a replacing point not set aside replaces: setting it aside gives the skeleton point back to the variation, and the variation may replace it again. A replacing point may also answer that the question does not apply in this variation.
- **Its whole skeleton.** `show` on a variation lists its whole skeleton, each shaping point marked shared, replaced (with what replaced it) or its own.
- **One level.** A variation has no variations of its own. One that needs them is split off (point 6), and its variations become the new product's.
- **Writing to a variation ends with it.** A variation folded in or split off takes no new shaping point and no replacement: a new question is then the skeleton's, or the new product's.

### 5. Folding a variation in

- **The person's act,** in their own conversation, with why: "we go with the cargo bike".
- **Only the last one tried.** A variation is folded in only while no other variation is tried, so no other variation's skeleton changes without the person seeing it. The command names any other still tried, for the person to set aside or split off first; one set aside may still be split off later (point 6).
- **What it does:** the variation is marked *folded in*, so its shaping points not set aside count as skeleton points (point 3); each skeleton point one of its replacing points takes the place of is set aside, its why naming the shaping point that took its place. Nothing is copied or renumbered, and the variation's own path stays.
- **After it,** the product's shaping is its skeleton, and a later variation is tried over it as over any skeleton.

### 6. A variation may split off as a product of its own

- **The person's act,** in their own conversation, with the new product's id and why. A variation is split off while it is tried, or at any time after it was set aside, so a variation not picked stays parked rather than lost.
- **A variation set aside splits from its past.** Its whole skeleton is taken as it stood when it was set aside, each shaping point with its state at that time, worked out from the states kept with their when (point 2); nothing the product settled or set aside since reaches the new product through its skeleton (refinement per [product-development:DEC-007-sketching-elements]).
- **What the new product takes,** all or none:
  - **its skeleton:** the variation's whole skeleton (point 3), each shaping point with its latest state (for a variation set aside, as it stood then), settled or open, with the original's who and when, renumbered under the new product, as skeleton points. The states before, and the shaping points set aside, stay with the original;
  - **its experience and qualities:** copies of the original's intended experience and qualities as they stand at the split, keeping their who and when;
  - **its factors, without verdicts:** copies of the original's factors as they stand at the split, with no research file, so each one's support restarts as *assumed* and the person judges each study again for the new product, as a factor is judged for its own product at its own time (DEC-002 point 8);
  - **its elements:** copies of every element of the original as they stand at the split, retired ones staying retired, with their marks, what each scene element stands for, and histories, from which their former names are worked out, under the new product's id, each keeping its number and its name, every reference among the copies, and from the copied shaping points, rewritten. Every element is copied, those only the original's other variations use included, and the person may retire in the new product those it does not need. A scene element standing for a factor stands for that factor's copy, rewritten as every reference among the copies is; a group of people named in words is copied as written. A reference to a record the split does not copy, such as a principle, which is the repository's and shared already, is kept unchanged (refinement per [product-development:DEC-007-sketching-elements] and [product-development:DEC-008-element-views]);
  - **its kept views:** copies of every element's, each keeping its code and its drawing, and naming as text the original's sketch it came from, retired ones staying retired. The new product numbers its own elements and requests from above the original's, so within it no code comes to mean two views (refinement per [product-development:DEC-008-element-views]);
  - **its style file,** where the original has one: a copy, with its reference drawing, as they stand at the split (refinement per [product-development:DEC-007-sketching-elements]);
  - **where it came from:** the original product's id and the variation's, kept as text, never as a reference, since no file of one product refers to another's records (DEC-002 point 3). Each shaping point it took names, as text, the one it came from.
- **Ids and fingerprints.** Every copied record takes an id under the new product, and every reference among the copies is rewritten to the new ids. Each fingerprint that matched before the split is taken again over the copies, so the split makes nothing need a look, as renaming a product does (DEC-002 point 6).
- **What it does not take:** principle uses and product choices, which the new product argues anew; research notes, explorations and their reports, with the reports' pictures and their record (refinement per [product-development:DEC-010-field-pictures]), which stay with the original, where the record of where it came from leads a person to them; field places, with their fact reviews (refinement per [product-development:DEC-017-field-places-reviewed]), which stay with it too (refinement per [product-development:DEC-012-field-places]); the list of its field's models, which stays with them (refinement per [product-development:DEC-014-models-of-a-field]); what its elements take after, which names them (refinement per [product-development:DEC-016-elements-take-after]), and what was left out on purpose, while the new product keeps the real thing's name as text, and an invented element stays so (refinement per [product-development:DEC-020-two-linked-models]); sketch requests, with their fact reviews and the readings for them (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]), and sketches, which serve the original's shaping points and stay with it (refinement per [product-development:DEC-007-sketching-elements]). Principles are the repository's and shared already.
- **The original keeps its path.** The variation is marked *split off*, naming the new product as text, and its shaping points stay as they were.

### 7. What rests on a shaping point, and what flags

- **A settled shaping point rests on the intended experience and on the qualities it answers,** each kept as a fingerprint taken when it is settled, as a quality rests on the experience (DEC-002 point 7). Where either changes, the settled shaping point needs a look: the person settles it again, sets it aside, or confirms with a short reason that it still holds. An open or set-aside shaping point rests on nothing.
- **A replacing point rests on the skeleton point it replaces,** so it needs a look when that point is settled differently, opened again or set aside.
- **A shaping point's fingerprint covers its question, its latest state and that state's answer,** never the states before, the options, the who and when, nor the explorations that inform it.
- **Nothing else rests on a shaping point yet but a sketch that serves it, which rests on its question and whether it is set aside** ([product-development:DEC-007-sketching-elements] point 6). A principle use rests on its principle and the experience, as DEC-001 point 6 says. How settled shaping points lead into principle uses and product choices is a later record's ("Not decided here").

### 8. A copy for reading

Beside each product, the commands that write its shaping points and variations write a Markdown copy of its shaping: the skeleton, each variation tried with its whole skeleton marked, and the shaping points and variations set aside, each with its latest state and why. It is generated and never edited, as a report's copy is (DEC-005 point 2), and is no record: no command reads it.

## Rationale

**Why a step of its own.** The trial showed that a principle use cannot be argued on a first idea. Working out the shaping turns the idea into something a principle can act through, and it was the work the capability had no place for. It is still deciding what the product is, so it belongs here, not with the capabilities that build (DEC-001 point 1).

**Why shaping points, one question each.** The trial's work was a run of questions settled one at a time, some tried and dropped, some still open. One kind of record with a state keeps that whole path, each piece citable, so an exploration can inform one question and a later product choice can say which it came from. Writing the question once, and only adding options, is what keeps the path whole: an edited question would leave its slug and its answers describing another question.

**Why a variation, not a theme.** A theme reads as a skin over the same thing. The trial's ways of carrying out the idea were more than that: each could change what the product does, and one may grow into a product of its own. *Variant* stays lean-business's, for its business variants, and visual-communication's, for the designs a person chooses among (DEC-001 point 4).

**Why the shaping, not the form.** *Form* is visual-communication's word for how a piece looks, which this capability leaves to the capabilities that build, and DEC-001 already uses it in other senses, such as the form work is handed on in. *The shaping* is the person's own word for the work.

**Why a shaping point may belong to several variations.** Two variations of three often share a question the third does not, such as the van and the cargo bike both coming to the rider while a pop-up stand does not. Without a list, that question needs two copies that drift apart, or a skeleton point the third replaces with a denial.

**Why replace, not edit.** A variation that edited a skeleton point would change it for every other variation. A shaping point of its own that names the point it replaces keeps the shared point for the rest, and shows plainly where the variation departs. Counting only a replacing point not set aside lets the person try a replacement, drop it, and try another.

**Why fold in, not choose.** Going with one variation is the usual end of shaping. A mark that changed nothing would leave the product's shaping undefined once variations exist, and splitting the chosen one off would empty the original. Folding in makes the variation the skeleton without copying, and only while no other variation is tried, so no other variation's skeleton moves unseen.

**Why a variation set aside may still split off.** Setting a variation aside is how the person clears the way to fold another in, and it should not cost them the variation. Since every state is kept with its when, the variation's whole skeleton as it stood when it was set aside can be worked out exactly, so it splits off as it was, untouched by what the product settled after. Only the skeleton is taken from the past: the experience, qualities, factors, elements, kept views and style file are the product's as they stand (refinement per [product-development:DEC-007-sketching-elements]), and a settled point whose fingerprint no longer matches them needs a look in the new product, as it would have in the original.

**Why a split restarts the factors' support.** A factor is judged for one product at one time, and whether a study applies is the person's judgement (DEC-001 point 3, DEC-002 point 8). The experience and the qualities are statements the person wrote, true of both products at the split, so they are copied; a verdict judged for the original is not the new product's, so the person judges again. Sharing records across products instead would need a record of its own, as sharing principles across repositories does (DEC-001 point 9).

**Why fingerprints on a settled shaping point.** DEC-001 point 1 has a change go through the same chain for the product's whole life. Resting a settled point on the experience and the qualities it answers, as a quality rests on the experience, means a rewritten experience asks for the shaping to be looked at again, and a replacing point resting on the point it replaces flags a variation whose departure no longer departs from what the skeleton says.

**Why a copy for reading.** The person reads the shaping as a whole, often away from a session: on the repository's web page, or from a phone, where no command runs. The files hold it point by point. The cost is real: a writer, its rebuild in the check, its tests, and a rewrite on every write to a shaping point or a variation, both products' on a split. It reuses DEC-005's writer for reports.

### Alternatives considered

- **One working document per product,** free text in sections. Not taken: no single question can be named by an exploration or a later product choice.
- **A kind of record for each state** (skeleton, settled point, rejected idea, open question). Not taken: most to build, and a shaping point would move between kinds as its state changed.
- **Each variation a product from the start.** Not taken: it copies the context into each at once, and loses the shared skeleton the variations are compared over.
- **A variation as one product choice.** Not taken: a product choice rests on principle uses, which come after the shaping.
- **A variation editing skeleton points in place.** Not taken, as the rationale says.
- **A *chosen* state.** Not taken: it changes nothing a command reads, so the product's shaping would stay undefined.
- **Splitting only a variation still tried.** Not taken: the person would have to split every variation they might want before folding one in, and decide early about what they only meant to keep open.
- **A split copying the factors' verdicts.** Not taken: a verdict is the person's judgement for one product at one time.
- **A split taking only the skeleton.** Not taken: the new product would start with no experience for its principle uses to rest on, and the person would rewrite what is still true.
- **An exploration naming the shaping points it informs.** Not taken: an exploration is written once and usually comes before the points it informs, so it could never name a later one; and its words go out to a researcher.

### Not decided here

- **How settled shaping points lead into principle uses and product choices,** such as a choice naming the shaping point it came from, is decided once principle uses are argued on a shaped product.
- **Checking a fact a shaping point rests on.** DEC-005 placed it with this step; it is deferred again. A factor's research shows its support and flags nothing that rests on it, so checking such a fact needs a warning of its own, and the line between such a fact, a condition, a principle and lean-business's market ground needs drawing. Both are best drawn when a shaping point first rests on such a fact.
- **Sketching** is decided by a record of its own.

## Implications

- **Schemas:** a shaping point, with its question, options, variations, what it replaces, the explorations and reports that inform it, its states and, when settled, the qualities it answers and its fingerprints; a variation, with its idea and states; a split product's record of where it came from.
- **Commands,** under their own group so they read apart from research's: writing a shaping point and a variation on the person's yes; `point settle`, `point set-aside` and `point reopen`, with why; adding an option, an informing exploration or report, or a variation to a shaping point; a variation's `set-aside` and `try-again`; `fold-in` and `split-off`, each refusing what points 5 and 6 refuse; `status` and `show` covering the skeleton, each variation's whole skeleton and the shaping points that need a look; confirming a shaping point that needs a look; the Markdown copy written by each. *Set aside* means a dropped shaping point or variation here, and a report read in research ([product-development:DEC-003-product-research] point 3); the README says each where it uses it.
- **The check** finds, as errors: a shaping point naming a variation, a shaping point it replaces, or an exploration or report the product does not hold; a shaping point of no variation naming one it replaces; a replacing point naming itself, or a point that is not the skeleton's; two replacing points of one variation, not set aside, replacing the same point; a shaping point whose first state is later than its variation's fold-in or split. As warnings: a shaping point that needs a look, and a copy that differs (already a warning, DEC-002 point 11).
- **The skill** gains a sub-procedure for shaping: drafting shaping points with the person, trying variations, settling and setting aside, folding in and splitting off. **The guide** follows it, its grant unchanged.
- **The README** explains the shaping, shaping points, the skeleton, variations, folding in and splitting off, and the two meanings of setting aside.
- **Tests** hold each judgement written only on the person's word, a question never edited, a variation's whole skeleton worked out with replacements set aside and replaced points set aside, a fold-in refused while another variation is tried, a split taking what point 6 lists and nothing more, all or none, a variation set aside splitting from its whole skeleton as it stood then, with nothing needing a look after it, a settled shaping point needing a look when the experience or a quality it answers changes, and the check's findings.
- **No migration:** the shapes are provisional (DEC-001 point 10), and every file valid before stays valid.
- **No edit to DEC-001 point 6:** a principle use still rests on its principle and the experience alone, as point 7 says.
- **Edits to accepted records,** made once this record is accepted, each a refinement per [product-development:DEC-006-shaping-a-product]:
  - [product-development:DEC-001-product-development-discipline]:
    - point 1, the chain gains, after the qualities: "the product's *shaping*: its basic questions settled one at a time, over a skeleton its variations share;".
    - Point 3, its list of what the person decides gains "each shaping point's state, and each variation's state, fold-in and split"; its bullet "The order may start anywhere" gains "A shaping brought in before the context is taken as a hypothesis the same way."
    - Point 4's words gain "**the shaping:** what the product is and does in the large, its basic questions answered, before any product choice"; "**a shaping point:** one question about the shaping, with its options and a state"; "**the skeleton:** the shaping points of no variation, and of a variation folded in"; "**a variation:** one way of carrying the product's idea out, sharing its skeleton". Its words not used gain "*Form* stays visual-communication's, for how a piece looks. *Variant* stays lean-business's, for a variant of a business model, and visual-communication's, for the designs a person chooses among."
    - Point 9, "Back to lean-business" gains: "A variation that differs in how the business works is carried to lean-business by the person, as a variant of their own; neither a variation nor a split creates one."
  - [product-development:DEC-002-product-data-model]:
    - point 2, its bullet on how people read the files gains "and through the Markdown copy of each product's shaping".
    - Point 3, `products/<product>/` gains "its shaping points and variations", and "No file of one product refers to another product's records" gains "; a product split off from a variation records where it came from as text, never as a reference".
    - Point 4, "Each is a file" gains "each shaping point, each variation"; "A product's list of its choices, or of its qualities, is a command's view, never a file" gains "; a generated Markdown copy, which no command reads, is no such list".
    - Point 6, its bullet on a product's records gains "So do a shaping point's and a variation's ids"; its references that must resolve gain "a shaping point's variations, the shaping point it replaces, and the explorations and reports that inform it".
    - Point 7, "What rests on what" gains "a settled shaping point rests on the intended experience and the qualities it answers; a replacing shaping point rests on the shaping point it replaces"; its bullet "Over the content alone" gains "A shaping point's fingerprint covers its question, its latest state and that state's answer."
    - Point 10, its stored list gains "a shaping point and its states, a variation and its states, a split product's origin"; its worked-out list gains "the skeleton, and a variation's whole skeleton".
    - Point 11, its errors gain "a shaping point naming a variation, a shaping point it replaces, or an exploration or report the product does not hold; a shaping point of no variation naming one it replaces; a replacing shaping point naming itself or a point that is not the skeleton's; two replacing shaping points of one variation, not set aside, replacing the same point; a shaping point written to a variation after its fold-in or split"; the status's list gains "the open shaping points of the skeleton and of each variation tried".
  - [product-development:DEC-004-product-guide] point 3, its list of what waits gains "the open shaping points and those that need a look".
