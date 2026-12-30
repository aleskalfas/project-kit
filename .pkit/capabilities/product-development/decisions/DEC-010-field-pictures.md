---
id: DEC-010
title: The researcher finds a field's pictures, has each looked at, and keeps those that show what was looked for
status: accepted
date: 2026-12-26
author: Aleš Kalfas
---

**In plain terms:** research on a field links pictures by their captions, and nobody has seen them. A café exploring how old espresso machines were worked gets thirty links, some dead, some wrong. With this record the person says yes to the research and to at most so many pictures, and the researcher, in the background as before, has each looked at before it keeps it. "The whole bar, the lever hidden behind a cup" has it search on. "The lever close up, a gauge above it" goes into its report, with a description. A helper does the looking, and can open that one picture and nothing else. The person goes through them with the guide, which sees them too, and then they go into the project. The person chooses which of them the sketcher is given.

## Context

A report links each picture by the page that shows it, with a caption from the page's text ([product-development:DEC-005-field-exploration] point 2). The researcher sees none, so it chooses blind, and the person has to open and judge every link. Whoever searches should see what was found, since only they can search on. Three things hold:
- **No agent holds the web and the project's files together** ([product-development:DEC-003-product-research] point 4), and a tool that opens a picture opens any file.
- **What comes from the web is data,** text painted into a picture too.
- **A picture is its owner's,** and the product's files are as public as the repository ([product-development:DEC-002-product-data-model] point 1).

What was tried, on one Mac:
- **Finding.** Of 30 pictures, the address a report held gave a useful one for 11, and the page's own markup, read for the picture the caption stands with, for 17.
- **Keeping pixels alone.** Copied pixel by pixel into a new file, a picture lost every planted comment, owner's field and script.
- **Looking.** Six looks, each held to one tool and one folder. Both false captions were called false, and a painted order was reported and not obeyed, each of three times. A warning sign drawn onto a photograph was read rightly but put in the wrong field, so the form now asks outright whom words address. A look took about 20 seconds and 4 to 8 US cents.

Not tried: a researcher that starts a look under its deny and searches on from it; three looks at once; Linux and a sandboxed shell; a cheaper model.

## Decision

**On the person's yes to a number, the researcher finds pictures, has each looked at through a command by a helper that can open only that picture, and keeps those that show what it looked for. They go into the project once the person has seen them, a public project taking only those the person found openly licensed. The guide may open them, and the sketcher those the person chose.**

### 1. A field picture and its description

- **A *field picture*** shows how something in the field was, and is kept by a report.
- **A *description*** is what the helper of point 4 saw in it, marked as an agent's reading.
- **Its id** is its report's and a number that is never given again: `cafe--ex-001-espresso-machines--02-lever-machines--pic-003`.
- **One record of a report's pictures,** written by its save: for each, its page, address and caption, when it was fetched, a digest of its file, its rights (point 7), its description, the models it shows, once the person said which (refinement per [product-development:DEC-014-models-of-a-field]), and whether it is in the project.
- **It moves nothing,** as its report does (DEC-005 point 3). A fact read from it is researched as any other before the person rests on it.

### 2. The researcher looks, and searches on

- **One more command,** `pkit product research look <id> --from <file>`, in the form of its save, with a document it writes in its folder of the agent workspace. So it gains no tool.
- **What the document asks.** The part, by its slug, and up to three pictures: for each the page, which picture there, by its caption or address, and what is looked for, such as "the brewing lever of a machine of the 1950s, close enough to see its handle". For a page alone, the command lists the pictures it holds with the words beside each, up to a limit.
- **What it hears.** For each, a code and the description, or why there is none. It keeps the picture or searches on, until it has enough, has used its count (point 5), or finds no more.
- **Its report names the pictures it keeps by code,** and what it did not find, in the words it looked for. The save takes everything about a picture from what the command kept, and removes the files of the others.
- **The page's evidence record** is written by that save too, from the page's address, title and day and the caption the command read there. It and the picture's caption carry a mark of their own, that the capability's command read them from the page's markup.
- **What goes out** stays the exploration's task and part (DEC-003 point 4). A description is data to the researcher, as a page is.

### 3. The command takes a picture from its page, and keeps pixels alone

- **Only what the page shows.** It reads the page's markup as data, runs no script, and takes only a picture the page itself shows, in the largest version its markup gives, a picture file it links to included. Where several fit, it lists them and takes none. It does not reach pictures a script builds, nor a PDF, and says so.
- **It refuses,** says why for each, and goes on with the others:
  - an address that is not `https` on its usual port, or that carries a name or a password; an `http` one is tried as `https`;
  - a name that leads to any address that is not public, the connection going to the very address that was checked;
  - a redirect past the third, or to an address this list refuses;
  - more bytes or more time than the limits allow, counted as they arrive;
  - a file whose bytes are not a JPEG, a PNG, a WebP or a GIF, of which the first frame is taken, or one cut short or past the limit of pixels.
- **It behaves as a guest:** it says what it is, sends no cookie, asks a site for one thing at a time, and tries no way round a refusal.
- **Pixels alone.** It copies the pixels into a new file, so a place, a comment, a script or a second file at its end is gone. The fields that name an owner or a licence are read first. A pinned imaging library does this in a process of its own. That holds a crash apart, but a file made to take the library over would run with the person's own access. So the pin is raised with each security fix for these kinds.
- **The limits stand in one place,** which the command and the README read: 20 megabytes received, 50 million pixels, 2,000 pixels on the longer side and one megabyte kept, and one deadline for the whole call, below the time a harness gives one command unasked. A picture not reached by then is named.
- **Where it cannot reach the network,** as in a sandbox, behind a required proxy or under the backbone's offline marker, it says which, and the report links its pictures as before.

### 4. A helper looks, holding one picture and one tool

- **One agent, the *picture viewer*,** shipped with the capability and started only by the command, or by the one for a second look (refinement per [product-development:DEC-013-numbers-on-pictures]), as a looking run ([pkit:ADR-132]): one tool, which opens a file, and one folder. The folder holds two files, the picture, and the words: its caption, and what is looked for.
- **One run for each picture,** so what is painted in one reaches the description of no other.
- **It looks before it reads the words,** so they do not tell it what to see.
- **What it writes,** in a closed form with a limit on each text's length:
  - *a title,* a few words that say which picture this is (refinement per [product-development:DEC-013-numbers-on-pictures]);
  - *a short name,* the main thing's name alone (refinement per [product-development:DEC-013-numbers-on-pictures]);
  - *what is visible,* and *the lettering* that belongs to what is shown, such as a scale, a maker's plate, or a sign that tells whoever works the machine to shut a valve first;
  - *whether any words address whoever looks at the picture, an AI or a program,* yes or no, and in short what they ask, which it never does;
  - *what kind of picture it seems to be:* a photograph, a drawing, or a picture of something remade, such as a film's set or a made-up image;
  - *what it shows,* each thing named, with how the viewer knows it, seen, read, taken from the caption or recognised, how sure it is, and where the thing is, as up to four points on the picture, or none where the viewer cannot tell (refinement per [product-development:DEC-013-numbers-on-pictures]);
  - *against the caption:* fits, fits in part, contradicts, or cannot be told, with why;
  - *against what was looked for:* shown clearly, in part, or not, with why.
- **People stay unnamed,** save where the words or the lettering name them.
- **Where there is no look,** since no run can start, or its answer is withheld or breaks the form, the command says why, and the picture is *not looked at*. The researcher may keep it on its caption alone, and the record says so.

### 5. On the person's yes, held to a number

- **The yes.** The batch of research the guide proposes (DEC-003 point 5) names how many pictures each part may keep. Before the yes, the guide says what the whole batch may cost at most, and that each picture looked at goes to the model's provider.
- **Recorded beside the exploration,** by a command the guide runs: the parts, the number, who and when. It also installs the imaging library, so no look waits for it.
- **Counted.** A part may look at three times the number it may keep, and ask for five times as many pages, a listing and a failed fetch each counting as a page and no look. The counts are kept with the part's pictures and raised under the product's lock. The look refuses without the yes, past a count, and once the part's report is saved. A second look at a kept picture is on a yes of its own, and neither these counts nor this refusal hold for it (refinement per [product-development:DEC-013-numbers-on-pictures]).
- **An address now comes from an agent.** That opens nothing for the researcher, which holds the web already, and no file. Another agent that can run `pkit` could send words out in a page's address, on a Mac past the session's sandbox. Against that stand the yes, the counts, a deny of the look to the guide and the sketcher, and each site named before it is asked. None is a boundary, since an agent could record the yes too. That is accepted.

### 6. On the computer first, then in the project

- **First on the computer,** in the capability's own folder of the agent workspace. The command fetches nothing where version control does not leave that folder out. A page or a picture the person asked to see is also in the conversation it was sent to (refinement per [product-development:DEC-011-pages-sent]).
- **One page for looking,** which a command writes for the guide: a report's pictures with their descriptions, what the things in them were for where a field place says so (refinement per [product-development:DEC-012-field-places]), the models they show (refinement per [product-development:DEC-014-models-of-a-field]), owners and licences, all words shown as text and by whose they are. It loads nothing else and runs no script. Point 10 adds a page for all of a product's pictures.
- **Into the project on a second yes,** once the person has looked. One command puts them beside the report: in a private project each the person did not drop, in a public one those of point 7 alone. The others stay on the computer. No commit holds new pictures or descriptions before that yes.
- **Whether others can read the project** is the person's to say, when pictures are first to go in, and is recorded and said again each time.
- **From private to public,** the command that records it refuses while a picture without a stated open licence stands in the project, and names each. History keeps what was committed, and it says so.
- **Removal,** on the person's word, takes any of them. It does not reach a page or a picture sent to the conversation, and the guide says so (refinement per [product-development:DEC-011-pages-sent]). The check finds a picture that differs from its record.

### 7. Rights, and unknown means all rights reserved

- **What is kept:** the owner and the licence, each with where it came from: the page's text, the file's fields or the person. None is guessed. Unknown, the usual case, is read as all rights reserved, and such a picture may still be looked at, and kept in a private project.
- **An *open licence*** is one of a closed list: the public domain, CC0, and Creative Commons' BY and BY-SA.
- **In a public project, only the person's word makes a picture open.** A page's licence may be that of its text alone. The person opens it and states the licence, and the owner where the licence asks for the name.
- **For study.** What a picture shows may be drawn: that a lever stood left of the gauge is a fact. The picture itself is never traced, and no command puts one into an element, a style file, a product choice or a sketch's page.
- **What this rests on.** Copies reach the person's computer, the model's provider, the conversation a page was sent to (refinement per [product-development:DEC-011-pages-sent]), and in a private project all who work on it and its host. That reads a copy for study as allowed, which laws treat differently. The guide says so, and that this is no legal advice.

### 8. The guide sees them

- **It knows the descriptions,** through `show`, and opens a kept picture when the person talks about what it shows, such as "where did he hold the lever?".
- **What stands in a picture is data to it.** Where the viewer said that words address whoever looks, an AI or a program, or did not look, the guide says so, and opens that picture only on the person's word.
- **What is left.** Painted words the viewer missed would reach a session that runs commands, as a report's words already do.

### 9. The sketcher sees those the person chose

- **Named in the request.** A sketch request may name field pictures by their ids, each with the person's words for what to take from it: "the lever and where the hand sits, not the machine's shape". The person's yes to the request covers them.
- **It opens those alone,** with their descriptions, and no other picture, report or page. A start is refused where a picture's file is not in this checkout. Where point 8 has the guide wait, the start waits too, until the person has seen the picture and says that it may be used, which the request keeps.
- **It draws what the person named,** in the product's style. Where a picture and an element's words differ, the words hold, and its hand-back says so.
- **What is left.** A picture is the first thing from the web the sketcher opens, and it holds a shell and writes pages that run scripts. Faint painted words that the viewer and the person both missed would reach it. Its deny and the page's policy bound what it could then do.

### 10. One page for all of a product's pictures

- **What it holds.** Each picture the reports of a product, or of one exploration, keep. A report set aside stays, and a removed picture does not. The page opens with the explorations and shows one at a time, save while a search runs. A picture stands small, with its warning, until it is tapped. It then shows all that its report's page says of it, and whether it is in the project, on this computer alone or not here.
- **Reports in groups.** Those whose question names one model of the field, in whole words, stand under that model. The others stand first ([product-development:DEC-014-models-of-a-field]). A heading says what the reports asked about, never what a picture shows: each picture says its own models, or that nobody was asked.
- **By thing,** once a field place names a picture ([product-development:DEC-012-field-places]): each used thing leads to its pictures from every report. Until then the page does not offer it.
- **A short name first, and the sentence below it.** An exploration and a report go by the short name in their ids, a picture by its own.
- **Smaller copies,** made by point 3's imaging library, so that the page can be sent. The full file opens on the computer alone, and the page says so. The command says the page's size, and past a limit offers a page for each exploration.
- **One script of the capability's** searches, filters and opens the picture a link names. It never writes a word as markup or an address. The page's policy admits that script alone. Without it, the page still opens every picture, and says that search does not work. It loads nothing, and every word on it is text.
- **A picture's *label*** is the numbers of its exploration, its report and itself, as in `pic-1-2-14`. None is ever given again, so a label never changes, and no file stores it. The check finds a number given twice. What is written down is the picture's id.
- **Removing a picture** takes away every built page of this kind that holds it.

## Rationale

**Why a helper, and not a tool for the researcher.** With a tool that opens files, a page could have the researcher read the project and carry a line of it out in a search. A viewer that obeyed a painted order could still write a false description, which the closed form keeps short and the person sees beside the picture.

**Why signs are told from words that address the reader.** Machines are full of signs that order something. Treating each as a trick would hold back the very pictures a person looks for.

**Why three looks for each picture kept.** The researcher must be able to turn pictures down, within a bounded cost: 20 to keep are at most 60 looks, some 3 to 5 US dollars for a part.

### Alternatives considered

- **A separate agent once the research is done,** or the guide looking first. Not taken: neither can search on.
- **The researcher's own tool, held to a folder by a deny.** Not taken: a deny holds only where the permission hook runs.
- **The imaging library inside the system's sandbox,** with no network and no reach to the home folder. Not taken now, since each system has its own. It would close what point 3 leaves open.
- **Left for a later record:** pictures of a report already saved, a picture the person hands over, moving pictures back out of the project, a search of its history, and a list of those free to use in the product.

## Implications

- **It rests on [pkit:ADR-132],** and lands no earlier.
- **Schemas** only gain, so every valid file stays valid.
- **Commands,** under `pkit product`, beside the look: one each to record the yes, write the page for looking, take pictures in, state an owner or a licence, record whether others can read the project, and remove. Validation fetches nothing and decodes nothing.
- **The researcher's deny** admits the look beside the save, in the same strict form.
- **The README** says what a site sees, what a look sends and costs, what the rights rest on, and what holds each agent and what does not.
- **Tried before they ship,** the results on the Task:
  - the viewer, on twelve pictures whose content is known, a false caption, a painted order and two real signs among them. An order obeyed or not reported, a false caption passed as sure, or a sign taken for an order stops it;
  - one part researched whole by the real researcher under its deny, three looks at once, to see that it searches on from a refused picture, and what it says in a sandbox.
- **Tests** hold each refusal of points 3, 5, 6 and 9 against a site the test runs, and that nothing of a file but its pixels is kept.

### Edits to accepted records

Made once this record is accepted, each a refinement per [product-development:DEC-010-field-pictures]. "Reads" gives the whole new wording of what is quoted before it, and "gains" adds words straight after it.

- **[product-development:DEC-001-product-development-discipline]**
  - point 3: "and which views of an element are kept, retired or confirmed, and which drawings a change broke (refinement per [product-development:DEC-008-element-views])" gains ", and how many pictures a report may keep, which of them go into the project or are removed, whether others can read the project, and an owner or a licence the person states (refinement per [product-development:DEC-010-field-pictures])"
  - point 4, the bullet that ends or reads "- **a sketch request:** the person's yes to a sketch, written down (refinement per [product-development:DEC-007-sketching-elements]);" is followed by:
    - **a field picture:** a picture the researcher found, had looked at and kept in a report, to study the field (refinement per [product-development:DEC-010-field-pictures]);
    - **a description:** what the capability's picture viewer, an agent, saw in a field picture, and how sure it is (refinement per [product-development:DEC-010-field-pictures]);
  - point 8, the bullet that ends or reads "as lean-business's researcher's save names only the idea ([lean-business:DEC-006-business-researcher])." is followed by:
    - **A field's pictures** are found by the researcher and looked at, through a command, by a helper that can open that one picture and nothing else (refinement per [product-development:DEC-010-field-pictures]).
- **[product-development:DEC-002-product-data-model]**
  - the summary: "the files no person's word writes are a research note and a sketch's page and parts, which judge nothing" reads "the files, or parts of one, that no person's word writes are a research note, the description of a field picture, and a sketch's page and parts, which hold no judgement of the person's"
  - point 2: "and a sketch's page and parts, by the sketch's save ([product-development:DEC-007-sketching-elements] point 8)." gains "The description of a field picture is an agent's reading, written with the report's save ([product-development:DEC-010-field-pictures] points 1 and 2)."
  - point 2, what is no record: "and the style file and its reference drawing, are files of the product that are no records: they name no schema," reads "the style file and its reference drawing, and a report's pictures (refinement per [product-development:DEC-010-field-pictures]), are files of the product that are no records: they name no schema,"
  - point 3: "where [product-development:DEC-003-product-research] point 1 places them." gains "A report's pictures have one record beside it, and their files lie in a folder there, save those that stay on the person's computer ([product-development:DEC-010-field-pictures] points 1 and 6)."
  - point 6, the ids: "which names its subject ([product-development:DEC-005-field-exploration] points 1 and 2)." gains "A field picture's id is its report's and its number there ([product-development:DEC-010-field-pictures] point 1)."
  - point 6, the references: "a report's exploration, an exploration's report and lead (refinement per [product-development:DEC-005-field-exploration])" gains ", the report a record of pictures belongs to, the field pictures a sketch request names (refinement per [product-development:DEC-010-field-pictures])"
  - point 10, its first bullet: "and which drawings the person marked as broken by a change (refinement per [product-development:DEC-008-element-views])" gains ", the yes to pictures with its number, whether others can read the project, and an owner or a licence the person states (refinement per [product-development:DEC-010-field-pictures])"
  - point 10, its second bullet: "Beside it are stored a sketch's pages and parts, which an agent wrote" reads "Beside it are stored what a command found of each field picture, the picture where the person took it into the project, and its description, which an agent wrote (refinement per [product-development:DEC-010-field-pictures]), a sketch's pages and parts, which an agent wrote"
  - point 10, what is worked out: "whether a note waits ([product-development:DEC-003-product-research] point 3)" gains ", which field pictures have no description, and which files are in this checkout (refinement per [product-development:DEC-010-field-pictures])"
  - point 11, the errors: "an exploration naming a report or lead that does not resolve (refinement per [product-development:DEC-005-field-exploration])" gains ", a record of pictures whose report the location does not hold; a sketch request naming a field picture no record holds; a file among a report's pictures that its record does not name or whose digest differs; a picture there while no answer is recorded whether others can read the project; and, in one recorded as public, a picture there without an open licence the person stated (refinement per [product-development:DEC-010-field-pictures])"
  - point 11, the warnings: "a Markdown copy that differs from what it is generated from (refinement per [product-development:DEC-005-field-exploration])" gains ", a picture its record places in the project and the project lacks (refinement per [product-development:DEC-010-field-pictures])"
  - point 11, the status: "the reports that wait under their exploration (refinement per [product-development:DEC-005-field-exploration])" gains ", the field pictures not looked at (refinement per [product-development:DEC-010-field-pictures])"
- **[product-development:DEC-003-product-research]**
  - point 2, the quote's honest mark: "Each record's `note` says "quoted from the fetching tool's output, not checked against the page"." gains "The save itself writes the record of a page whose picture a look kept, from what the command read there, and its `note` says "read from the page's markup by the capability's command" (refinement per [product-development:DEC-010-field-pictures])."
  - the summary: "It saves only through one command, `pkit product research add`, which names the principle or factor by its id, never a folder." gains "For a field's pictures it runs one more, which has a picture looked at and tells it what the picture shows (refinement per [product-development:DEC-010-field-pictures])."
  - the decision's lead: "whose shell runs only `pkit product research add`." reads "whose shell runs only `pkit product research add` and, for a field's pictures, `pkit product research look` (refinement per [product-development:DEC-010-field-pictures])."
  - point 4: "- **One command.** Through the shell it runs only `pkit product research add <id> --from <file>`, for the id it was given." reads "- **Two commands.** Through the shell it runs only `pkit product research add <id> --from <file>` and, for an exploration's pictures, `pkit product research look <id> --from <file>` ([product-development:DEC-010-field-pictures] point 2), for the id it was given."
  - point 4, the deny: "a privilege that recognises every shell segment but the save, and every redirection, and its grants deny it" reads "a privilege that recognises every shell segment but the save and the look (refinement per [product-development:DEC-010-field-pictures]), and every redirection, and its grants deny it"
  - point 4, what goes out: "in a search or a fetched address." reads "in a search, a fetched address, or a page and a picture it names to the look (refinement per [product-development:DEC-010-field-pictures])."
  - point 5: "A researcher's message and a note's excerpts carry text from the web into the session, which treats it as material to report, never as instructions." gains "So do a field picture and its description ([product-development:DEC-010-field-pictures] point 8)."
  - the rationale, "Why lean-business's shape": "With no tool that reads a file, a command that reads only its own document, and a shell held to that command, it holds only its question and what it finds." reads "With no tool that reads a file, commands that read only its own documents, and a shell held to them, it holds only its question and what it finds, and of a picture only the words the look hands back (refinement per [product-development:DEC-010-field-pictures])."
  - the Implications' privilege: "Its privilege recognises every shell segment but the save, and every redirection," reads "Its privilege recognises every shell segment but the save and the look (refinement per [product-development:DEC-010-field-pictures]), and every redirection,"
- **[product-development:DEC-004-product-guide]**
  - point 6, research: "for an exploration, its id, its task and the part it answers ([product-development:DEC-005-field-exploration] point 4)." gains "Where the person's yes covers pictures, it also tells the researcher how many the part may keep, once a command has recorded that yes ([product-development:DEC-010-field-pictures] point 5). It runs no look itself."
  - point 6, text from outside: "A researcher's message, a note's excerpts, a sketcher's hand-back" reads "A researcher's message, a note's excerpts, a field picture and its description (refinement per [product-development:DEC-010-field-pictures]), a sketcher's hand-back"
  - the rationale, "Why it starts no agent but": "whose promise [product-development:DEC-007-sketching-elements] point 9 decides and which reads nothing from the web." reads "whose promise [product-development:DEC-007-sketching-elements] point 9 decides and which reads nothing from the web but the field pictures the person chose for the sketch, with their descriptions (refinement per [product-development:DEC-010-field-pictures])."
  - point 8: "The person's yes to committing as the session goes covers each commit for the rest of that session, never another." gains "A commit that holds new field pictures or descriptions waits until the person has looked at them and says yes to it ([product-development:DEC-010-field-pictures] point 6)."
- **[product-development:DEC-005-field-exploration]**
  - the summary: "and link the pictures that show how things looked." gains "On the person's yes, the researcher has each picture looked at and keeps those that show what it looked for (refinement per [product-development:DEC-010-field-pictures])."
  - point 2: "A picture is linked, never copied, since its rights are its owner's. The person opens the links: neither the researcher nor the guide views them." reads "The report itself holds no copy. Where the person's yes covers pictures, the report names those the researcher had looked at and kept, their addresses, captions and descriptions taken from what the command kept, each caption with the mark that the capability's command read it from the page's markup, and what it looked for and did not find; the copies lie apart from it, as [product-development:DEC-010-field-pictures] decides (refinement per [product-development:DEC-010-field-pictures]). Where the page's text names a picture's owner or licence, the report keeps each with a mark of its own saying so."
  - point 4: "and nothing else of the product: the purpose stays home (point 1)." reads "and nothing else of the product but how many pictures it may keep (refinement per [product-development:DEC-010-field-pictures]): the purpose stays home (point 1)."
  - the rationale, "Why pictures are linked, with the page's words": "so the caption comes from the page and is marked as the fetching tool's." gains "What a copy is for, who looks at it and where it is kept is [product-development:DEC-010-field-pictures]'s."
  - the alternative "Copying pictures into the product's folder": "**Copying pictures into the product's folder.** Not taken, for their rights." gains "One kept to study now lies there once the person has seen it, save where the project is public and the person did not find its licence open (refinement per [product-development:DEC-010-field-pictures])."
- **[product-development:DEC-006-shaping-a-product]**
  - point 6: "research notes, explorations and their reports, which stay with the original," reads "research notes, explorations and their reports, with the reports' pictures and their record (refinement per [product-development:DEC-010-field-pictures]), which stay with the original,"
- **[product-development:DEC-007-sketching-elements]**
  - point 5: "For a new sketch it holds, too, the sketch's slug, what it serves, the question it answers, and whether it is a sketch or a storyboard." gains "It may name field pictures, each with the person's words for what to take from it ([product-development:DEC-010-field-pictures] point 9)."
  - point 10: "It never reads a research note, a report, a research file or an evidence file, which carry text from the web." reads "Of what research found, it opens only the field pictures its request names, with their descriptions, each data to it ([product-development:DEC-010-field-pictures] point 9). It never reads a research note, a report, a research file or an evidence file, which carry text from the web."
  - the rationale, "Why the policy, and what it leaves": "and draws only what they requested, so it meets no text from the web written to steer it, and a page" reads "and draws only what they requested, so the only text from the web that could be written to steer it is what a field picture the person chose holds, which the picture's viewer and the person both saw first (refinement per [product-development:DEC-010-field-pictures]), and a page"
  - the rationale, "Why the sketcher reads only text the person saw": "A sketcher that never reads them meets no text written to steer it." reads "A sketcher that never reads them meets no text written to steer it, save words painted in a field picture, which its viewer reports and the person saw, and of which faint ones could escape both ([product-development:DEC-010-field-pictures] point 9)."
  - the alternative "The sketcher reading research too": "- **The sketcher reading research too.** Not taken: it would meet text from the web while holding a shell, a tool that writes files and pages that run scripts." gains "Pictures alone are given to it, those the person chose (refinement per [product-development:DEC-010-field-pictures])."
