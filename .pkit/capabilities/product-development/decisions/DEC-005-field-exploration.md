---
id: DEC-005
title: A person explores a field a product draws on through an exploration, and its reports move nothing
status: accepted
date: 2026-12-14
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a product often draws on a field that no principle or fact of its setting covers, and the person needs to learn that field before they can state anything about it. A bicycle repair van that comes to the rider draws on how e-bike batteries and motors fail. To explore such a field, the person writes an *exploration* with the guide: the field, what to cover, how deep, and the bounds, such as periods, generations or kinds, with what it is for kept apart and never sent out. Researchers answer it with *reports* that cite their sources, number the leads worth a deeper look, and link the pictures that show how things looked. On the person's yes, the researcher has each picture looked at and keeps those that show what it looked for (refinement per [product-development:DEC-010-field-pictures]). The person reads each report with the guide and puts it aside once read. A report moves nothing: what follows from it, a narrower exploration from a lead, a factor or a principle to write, a field place to keep (refinement per [product-development:DEC-012-field-places]), or an idea to take on, is the person's.

## Context

The capability's research serves a principle or a factor of a product's context, one question at a time, and moves support only through the person's verdict on each study ([product-development:DEC-003-product-research] points 1 and 3). It leaves a scan of a field that serves nothing stated yet to a later record (point 1, and its last alternative).

The capability's trial on a real product found that gap blocking. With principles, factors, an intended experience and qualities recorded, the person began to work out what the product would be, and that rested on a field the product draws on: how things in it worked, with what tools and machines, how and why, varying by period and kind, and how they looked. Nothing in that field was known yet to state, so no principle or factor could carry the question, and what an agent said of it would rest on its unchecked memory. The person asked for a broad survey written as an exploration with the guide, read together, and followed by narrower ones from what it turned up.

Checking one fact of such a field, once a part of the product comes to rest on it, is a later need, and it belongs with the step that gives a product its form, which is filed apart and not decided here.

The records this one builds on: the discipline ([product-development:DEC-001-product-development-discipline]), its data model ([product-development:DEC-002-product-data-model]), research (DEC-003) and the guide ([product-development:DEC-004-product-guide]). Their shapes are provisional until the capability's first release that is not a candidate, and change between candidates with no migration (DEC-001 point 10, DEC-002 point 13).

## Decision

**A person explores a field a product draws on through an exploration they write. Researchers answer it with reports that cite their sources, number their leads and link their pictures. A report waits until the person puts it aside, and moves nothing.**

### 1. An exploration, the person's

- **What it is.** An *exploration* is a record of one product that sets research a broad task in a field the product draws on. It holds two parts:
  - **the task,** which researchers are given: the field, what to cover, how deep, an *overview* or a *deep dive*, and the bounds, such as periods, generations or kinds. For the repair van: "how e-bike batteries and motors fail, across the makes sold in the last ten years: what fails, how often, and what can be mended without a workshop; an overview";
  - **its purpose,** for the person and the guide alone: what the research is for, such as "to decide what the van carries". It is never given to a researcher.
- **The products like it.** The field may be the products already like this one, explored for how they work and what they offer their people. Their market, their prices and who buys them stay lean-business's research ([lean-business:DEC-006-business-researcher]).
- **What it follows from.** An exploration may name the report and the lead it follows from (point 2), so a deep dive keeps the path that led to it.
- **The person's words.** The guide may draft it, and the person's yes to its words writes it, recorded with who and when, only from the person's answer in their own conversation ([product-development:DEC-004-product-guide] point 5). A lead is text from the web, so a task drafted from one goes out again only on that yes.
- **Written once.** A changed task is a new exploration.
- **Its place and id.** A file of its own in the product's folder; the file name is the README's. A product is started before any exploration.
- **Numbered and named.** An exploration's id is the product's id, its kind's prefix, its number within the product, and a slug that names its subject, such as `bike-repair--ex-002-battery-failures`, so a reader citing it later knows what it is and in what order it came. The number is given as every number of a product's records is, and never given again (DEC-002 point 6), so it alone keeps the id unique. The guide proposes the slug from the task, and the person's yes to the exploration's words takes it too. The slug is lower-case words joined by single hyphens (DEC-002 point 6).

### 2. A report answers an exploration

- **A report is a research note serving an exploration.** It is saved as any note is, through `pkit product research add` naming the exploration's id, all or none, in the product's notes, its sources in the product's evidence file (DEC-003 points 1 and 2).
- **Parts.** The guide may split an exploration's task into parts, such as one on what fails and one on what is mended where. A part is a question within the task, named by a slug given with the person's yes to the batch, and numbered within its exploration in the order its reports are saved; each researcher answers one, and its report's question is that part. A report's id is its exploration's id and its part's number and slug, such as `bike-repair--ex-002-battery-failures--01-roadside-repairs`, so it names the exploration it answers. A part's number is never given again within its exploration. A part whose researcher saved nothing leaves no trace but what the guide reports.
- **What a report holds,** beyond a note's question, researcher, day and findings, each claim citing an evidence record:
  - **leads:** the questions the researcher found worth a deeper look, each numbered within the report, with a sentence on why. They are the researcher's suggestions and decide nothing;
  - **pictures:** each the page that shows it, cited by an evidence record of that page, the picture's own address where the page gives one, and a caption taken only from the page's text, such as its alternative text or the words around it. The researcher's tools read a page's text and see no picture, so a picture's address and caption carry the honest mark a quote carries (DEC-003 point 2). The report itself holds no copy. Where the person's yes covers pictures, the report names those the researcher had looked at and kept, their addresses, captions and descriptions taken from what the command kept, each caption with the mark that the capability's command read it from the page's markup, and what it looked for and did not find; the copies lie apart from it, as [product-development:DEC-010-field-pictures] decides (refinement per [product-development:DEC-010-field-pictures]). Where the page's text names a picture's owner or licence, the report keeps each with a mark of its own saying so.
- **Findings in Markdown.** A report's findings are Markdown text, with headings, lists and tables, kept whole in the report's YAML file, which stays the record every command and the check read ([product-development:DEC-002-product-data-model] point 2).
- **A copy for reading.** Beside each report and each exploration, the command that writes it writes a Markdown copy for the person to read: a report's question, findings, its sources as links, its numbered leads, and its pictures shown with their captions and pages; an exploration's task, purpose and its reports. The copy says that it is generated and never edited, and the command writes it again each time its record or an exploration's list of reports changes. The check rebuilds each copy and warns of one that differs from what it is generated from.
- **Its findings are what its sources say,** never what the product should do. A picture informs the person and decides nothing of how the product looks, which stays with the capabilities that build (DEC-001 point 1).

### 3. The person reads a report, and it moves nothing

- **It moves nothing.** A report backs no factor or principle, and nothing rests on it. It informs, as research does (DEC-001 point 8).
- **It waits until put aside.** A report waits until the person sets it aside, once read, through `research set-aside`, which records who and when. The record of that lies in a file beside the exploration, apart from the exploration, which is written once ([product-development:DEC-002-product-data-model] point 4). Whether a report waits is worked out each time, and `status` lists the reports that wait under their exploration.
- **Read together, decided by the person.** The guide reads a report with the person, explains it and its leads in its own words, and treats its text as data from the web (DEC-003 point 5). What follows is the person's: a narrower exploration from a lead, a factor or a principle to write, a field place to keep (refinement per [product-development:DEC-012-field-places]), or an idea to take on. A report's sources lie in the product's evidence file, so the person may give a verdict on one for a factor of the product without a new search. A principle's studies lie in the principles' own evidence file, so a source a principle rests on is added there.

### 4. The researcher and the guide

- **The same general researcher** answers a part of an exploration under the limits that hold it ([product-development:DEC-003-product-research] point 4), its grant unchanged. Its save admits an exploration's id beside a principle's and a factor's, and its deny admits that save and nothing more.
- **What goes out.** For an exploration, the researcher is given the exploration's id, its task and the part it answers, and nothing else of the product but how many pictures it may keep (refinement per [product-development:DEC-010-field-pictures]): the purpose stays home (point 1).
- **On the person's yes, as a batch.** The guide proposes an exploration's parts as a batch, and the person's yes starts one researcher for each (DEC-003 point 5), its grant unchanged.

## Rationale

**Why exploration is apart from checking.** A question on a principle or a factor checks something stated. Exploring a field comes before anything is known to state: casting it as a statement would have the agent guess the facts the research is meant to find. So exploration informs and moves nothing, as research never validates (DEC-001 point 8), and what the person comes to rest on is written as a record of its own and researched there.

**Why an exploration is a record.** A note already keeps its question, but an exploration does three things a note cannot: it groups the parts that several researchers answer at once, it keeps the person's word on the task's scope and depth, and it stays when a part's research fails and saves nothing. Kept beside the product, it lets a report be read against what was asked, a deep dive name the lead it follows, and a later session find the path the trial's conversation lost.

**Why the purpose stays home.** What a researcher holds is what a search can carry out (DEC-003 point 5). A field and its bounds are what a search needs; what the product means to do with them is the product's and needs no search.

**Why pictures are linked, with the page's words.** A product is understood from how things looked as much as how they worked, but a picture is its owner's, so it is linked with the page that shows it. The researcher sees only text, so the caption comes from the page and is marked as the fetching tool's. What a copy is for, who looks at it and where it is kept is [product-development:DEC-010-field-pictures]'s.

**Why one act to put a report aside.** Once read, a report waits on nothing; what it led to lives in the next exploration or record. One act, the one a note already has, says that.

**The cost accepted.** "Written once" is held by the command that writes an exploration, not by a fingerprint, so an edit by hand after its reports exist goes unseen, as an edit by hand to a note does.

### Alternatives considered

- **A note serving the product as a whole.** Not taken: it cannot group parts, keep the person's word on scope, or survive a part that saved nothing.
- **Checking a fact of the field as a new kind of factor, in this record.** Not taken now. A factor's research shows its support beside the choices resting on it and flags none of them, so checking such a fact needs a signal of its own, and where a fact ends and a condition, a principle or lean-business's market ground begins needs drawing. Both belong with the step that gives a product its form, where a part of the product first rests on such a fact.
- **A verdict on each source of a report.** Not taken: a verdict judges whether a study supports something stated, and a report states nothing for the product.
- **Copying pictures into the product's folder.** Not taken, for their rights. One kept to study now lies there once the person has seen it, save where the project is public and the person did not find its licence open (refinement per [product-development:DEC-010-field-pictures]).
- **The word *brief*.** Not taken: it is visual-communication's word (DEC-001 point 4), and visual work is where this research may lead.

## Implications

- **Schemas:** an exploration, with its task, purpose and what it follows from; the file beside it that records the reports set aside; a report's numbered leads and its pictures in the research note's schema.
- **Commands:** one that writes an exploration on the person's yes; `research add` taking an exploration's id; `research set-aside` taking a report; `status` and `show` covering explorations and their reports; the Markdown copies written by the commands that write a report or an exploration, and by `research set-aside`.
- **The researcher's definition** takes an exploration's id, task and part, and writes leads and pictures with their marks. **The deny's pattern** admits an exploration's id, and its test holds that it still refuses every other command it is tested with.
- **The skill's research sub-procedure** drafts an exploration with the person, proposes its parts as a batch, and reads a report with the person. **The guide's definition** cites it, its grant unchanged.
- **The README** explains exploring a field: explorations, their reports, leads, linked pictures, and what goes out.
- **Tests** hold an exploration written only on the person's word, its purpose never in what a researcher is given, a report saved all or none naming an exploration with leads and pictures, a report waiting until set aside, each Markdown copy written with its record and the check warning of one edited, and the deny.
- **No migration:** the shapes are provisional (DEC-001 point 10), and every file valid before stays valid.
- **Edits to accepted records,** made once this record is accepted, each a refinement per [product-development:DEC-005-field-exploration]:
  - [product-development:DEC-001-product-development-discipline] point 8, its first bullet gains: "Research also explores a field a product draws on, from an exploration the person writes, and informs without backing anything." Its third bullet's "which names the principle or the factor it serves" becomes "which names the principle, the factor or the exploration it serves".
  - [product-development:DEC-002-product-data-model] point 2, its bullet on how people read the files gains "and through the Markdown copy written beside each research report and exploration"; point 3, `products/<product>/` gains "its explorations"; point 6, its bullet on a product's records gains "An exploration's id, and its reports', add a slug after the number, which names its subject ([product-development:DEC-005-field-exploration] points 1 and 2)"; point 6's references that must resolve gain "a report's exploration, and an exploration's report and lead"; point 10's stored list gains "an exploration"; point 11's errors gain "an exploration naming a report or lead that does not resolve", and its warnings gain "a Markdown copy that differs from what it is generated from", and the status's list gains "the reports that wait under their exploration".
  - [product-development:DEC-003-product-research] point 1: its heading becomes "A note serves one principle, one factor or one exploration", and its last bullet's "A scan of a whole field, serving no principle yet, is not decided here" becomes "Exploring a field before anything is stated serves an exploration ([product-development:DEC-005-field-exploration])". Point 2: "The id names a principle or a factor the location holds" and "where the id names no principle or factor" each gain "or exploration". Point 3 gains: "A report serving an exploration waits until the person sets it aside, and moves nothing ([product-development:DEC-005-field-exploration] point 3)." Point 4: "one question about one principle or factor" gains "or one part of an exploration", and "nothing but the question's words" gains "or the exploration's task". Point 5: "each naming the principle or factor it serves" gains "or the exploration and its part", and "the id it serves and the question" gains "or, for an exploration, its task and part, never its purpose".
  - [product-development:DEC-004-product-guide] point 6's research bullet gains "or, for an exploration, its id, its task and the part it answers ([product-development:DEC-005-field-exploration] point 4)".
