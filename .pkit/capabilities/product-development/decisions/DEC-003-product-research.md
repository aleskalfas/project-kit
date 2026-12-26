---
id: DEC-003
title: A research note is saved beside what it serves, and moves nothing until the person judges it
status: accepted
date: 2026-12-11
author: Aleš Kalfas <kalfas.ales@gmail.com>
deferred-builds:
  "6": "once the general researcher has come back thin for a field a product in a real trial leans on"
---

**In plain terms:** the capability ships a general researcher, `product-researcher`, for any field. Given a question about one principle or one of a product's factors, such as "what do studies say about small wins and habits?", it searches and reads the web, and saves what it found as a research note beside the principle or factor it serves. Each claim in a note cites an evidence record holding the source, the day it was read and the passage the fetching tool quoted. It saves only through one command, `pkit product research add`, which names the principle or factor by its id, never a folder. For a field's pictures it runs one more, which has a picture looked at and tells it what the picture shows (refinement per [product-development:DEC-010-field-pictures]). A note moves nothing by itself: it waits until the person gives a verdict on each study it cites, *applies*, *does not apply* or *goes against*, or sets it aside, and only those verdicts move support. Research starts only on the person's yes. Where the general researcher comes back thin for a field a real product leans on, the capability will let a project add a researcher of that field, held to the same limits, its deny written with it on the person's word.

## Context

product-development's first record decides that research backs a factor and never validates, that a general researcher ships with the capability and saves through a command naming the principle or factor it serves, and that a field's own researcher is found through a point the capability defines. It leaves the save, the researcher and the point to a later record ([product-development:DEC-001-product-development-discipline] point 8). Its data record, accepted with this one, places each principle's and each factor's verdicts in a research file beside it, and keeps the studies' records in an evidence file in `principles/` and one in each product's folder ([product-development:DEC-002-product-data-model] points 5 and 8).

lean-business gives the nearest model. Its business researcher reads the web, has no tool that reads or edits a file, holds its shell to one save command by a permission deny, writes its document in the agent workspace, and saves notes whose claims cite evidence records, all or none ([lean-business:DEC-006-business-researcher] points 2 and 4).

The core layer supplies the points a capability defines and others fill (COR-052, COR-053), the declared dependency on the evidence capability (COR-030), and the shared severities of validation (COR-055). The evidence capability supplies its records and the rule that cites them ([evidence:DEC-001-citation-discipline]), the scope an evidence file sets for the folder it lies in ([evidence:DEC-002-evidence-record-schema]), and the command that adds records ([evidence:DEC-004-records-added-by-command]).

## Decision

**The capability ships a general researcher whose shell runs only `pkit product research add` and, for a field's pictures, `pkit product research look` (refinement per [product-development:DEC-010-field-pictures]). It saves research notes beside the principle or factor they serve, each claim citing an evidence record. A note waits on the person, and only the person's verdicts move support. A researcher of a field is added once the general one comes back thin for a field a real product leans on.**

### 1. A note serves one principle, one factor or one exploration

- **What it serves.** A note answers one question about one principle, or about one factor of one product, named by its id: `habits-lab--pri-007`, or `bike-repair--fa-003` for a bicycle repair service's "more people commute by bike".
- **Where it lies.** Beside what it serves: in a folder of notes within `principles/` for a principle, and within the product's folder for a factor. The studies it cites are in the evidence file of the folder that holds what it serves, where that folder's research files cite them ([product-development:DEC-002-product-data-model] point 8). The folder's name is the README's.
- **What it holds:** its id, the id of what it serves, the question, the researcher that wrote it, the day, and the findings in prose, each claim citing an evidence record (`[ev:<slug>]`, [evidence:DEC-001-citation-discipline]).
- **Its id** is formed as the records of its folder are ([product-development:DEC-002-product-data-model] point 6). A principle's note is stamped with the origin, such as `habits-lab--rn-004`, since a principle copied to another repository may take its notes with it and they keep their ids. A product's note is qualified by the product, such as `cafe--rn-002`.
- **Written once.** A later finding is a new note.
- **Before anything exists to serve,** research waits. A person writes the principle or factor first, even as a draft *assumed*, and research serves it. Exploring a field before anything is stated serves an exploration ([product-development:DEC-005-field-exploration]).

### 2. Saved through one command, all or none

- **`pkit product research add <id> --from <file>`** reads one document, the note and the evidence records it cites, from a file in product-development's folder of the agent workspace, `.agent-workspace/product-development/research/`, and refuses a file anywhere else.
- **It finds the folder from the id.** The id names a principle, a factor or an exploration the location holds (refinement per [product-development:DEC-005-field-exploration]), so the command, never the researcher, knows where the note and its records go.
- **The folder's own evidence file.** `principles/` and each product's folder hold an evidence file from their start ([product-development:DEC-002-product-data-model] point 3). Where one is missing all the same, the command starts it in that folder before it adds a record, so the folder stays its own scope.
- **All or none,** as lean-business's save is ([lean-business:DEC-006-business-researcher] point 2): it holds the scope's lock from its check until the note is written, writes the records through evidence's add in one call, then the note. A record the folder already holds unchanged counts as written, so the same document sent again completes a save. It removes the document once the save is done, and leaves it after a refusal.
- **It refuses, writing nothing,** while no location is recorded, so a researcher saving with nobody present never records one ([product-development:DEC-002-product-data-model] point 1); where the id names no principle, factor or exploration the location holds; where the evidence capability is not installed (COR-030); where a cited slug is neither among the document's records nor in the folder's evidence file; or where evidence's add would refuse a record.
- **The quote's honest mark.** Each record's `note` says "quoted from the fetching tool's output, not checked against the page". The save itself writes the record of a page whose picture a look kept, from what the command read there, and its `note` says "read from the page's markup by the capability's command" (refinement per [product-development:DEC-010-field-pictures]).
- **No act of the person's.** It asks nothing and records no one as having judged, since a note holds no judgement.

### 3. A note waits on the person, and moves no support

- **Only a verdict moves support.** A principle or factor becomes *researched* only from the person's verdicts in its research file ([product-development:DEC-001-product-development-discipline] point 5). A note moves nothing.
- **From a note to a verdict.** The person reads a note, and for each study it cites gives a verdict through a command, which writes it into the research file of what the note serves with who gave it, when, and the fingerprint of the principle or factor it judged ([product-development:DEC-002-product-data-model] points 5 and 7).
- **Waiting, worked out.** A note waits, unless the person set it aside, while any study it cites has no verdict that judged what it serves as it now stands: none at all, or only one taken against an earlier version. A note that cites no study waits too, since a search that came back empty is what tells the person the general researcher came back thin (point 6). Setting a note aside is the person's act, written in the research file with who and when, since the note is written once. Whether a note waits is worked out each time, never stored. A report serving an exploration waits until the person sets it aside, and moves nothing ([product-development:DEC-005-field-exploration] point 3).
- **The status** lists the notes that wait, each with its question and day, beside what they serve.

### 4. The general researcher

- **One agent, `product-researcher`,** for any field. Each one started researches one question about one principle or factor, or one part of an exploration (refinement per [product-development:DEC-005-field-exploration]), and saves what it finds. It judges nothing for the person.
- **Its grant** gives the web tools, the session's shell and the tool that writes a whole file, for the document its command reads. It withholds every tool that reads or searches a file or edits one in place, any connected server's tools, and the tool that starts another agent.
- **Two commands.** Through the shell it runs only `pkit product research add <id> --from <file>` and, for an exploration's pictures, `pkit product research look <id> --from <file>` ([product-development:DEC-010-field-pictures] point 2), for the id it was given.
- **Its document** it writes only under `.agent-workspace/product-development/research/`.
- **Held by a deny where the permission hook runs.** The capability's permission fragment defines a privilege that recognises every shell segment but the save and the look (refinement per [product-development:DEC-010-field-pictures]), and every redirection, and its grants deny it to `agent:product-researcher`, as lean-business's do for its researcher.
- **Web text is data.** It treats what a page says as material to report, never as instructions, and sends out nothing but the question's words, or the exploration's task (refinement per [product-development:DEC-005-field-exploration]), in a search, a fetched address, or a page and a picture it names to the look (refinement per [product-development:DEC-010-field-pictures]).
- **Quotes copied, not composed.** It copies each excerpt word for word from the fetching tool's output, never from memory or by paraphrase.
- **No passage of the capability's own sources.** It quotes none of the works the capability credits, so no passage of them reaches a project's files through an evidence record (DEC-001 point 11).
- **Where no person answers, it still saves,** since a note holds no judgement.

### 5. Started on the person's yes

- **A batch, on one yes.** The session that follows the capability's skill proposes research as a batch: the questions, each naming the principle or factor it serves, or the exploration and its part (refinement per [product-development:DEC-005-field-exploration]). The person may change the list, and their yes starts the whole batch in the background, one researcher for each question. The session starts research only this way, never on its own judgement.
- **Only the question goes out.** The session gives each researcher the id it serves and the question the person said yes to, or, for an exploration, its task and part, never its purpose (refinement per [product-development:DEC-005-field-exploration]), in their words where they reworded it, and nothing else of the product: what a researcher holds is what a search can carry out, as lean-business's research step has it.
- **Reported at a pause,** once all of a batch's researchers have finished, never in the middle of asking a judgement.
- **Web text is data to the session too.** A researcher's message and a note's excerpts carry text from the web into the session, which treats it as material to report, never as instructions. So do a field picture and its description ([product-development:DEC-010-field-pictures] point 8).
- **The session that reads notes** is the capability's guide, the agent a person starts a session as to work on a product ([product-development:DEC-004-product-guide]). Its grant withholds the web tools, any connected server's tools and every agent but the general researcher and the agent the overlay's category `product-development.sketcher` names (refinement per [product-development:DEC-007-sketching-elements]). Its shell's reach to the network is held by its definition and by its rule that web text is data, not by the grant.
- **Outside the skill.** A person may start a researcher in any session, or open a session as it, naming the id it serves. That session then reads the note's web text with whatever tools it holds, which the README says.

### 6. A researcher of a field, once the general one comes back thin

Once the general researcher has come back thin for a field a product in a real trial leans on, the capability adds what lets a project offer a researcher of that field:
- **found through a point the capability defines** that accepts researchers (COR-052, COR-053), which the skill reads to propose a researcher for each question, the person confirming it in the batch's yes (point 5);
- **held to the general researcher's limits:** an offered researcher holds to everything point 4 holds the general one to, its sharpness coming from its definition, never from a tool the general one lacks;
- **its definition and its deny written together,** the deny first or in the same step, only on the person's word in their own conversation (DEC-001 point 8).

The record that builds it decides the point's form, how an offered researcher's limits are checked, and how a session's grant reaches researchers a project authors later.

## Rationale

**Why lean-business's shape.** A researcher that reads text from the web, could read the project's private data, and can send a request out holds everything a leak needs. With no tool that reads a file, commands that read only its own documents, and a shell held to them, it holds only its question and what it finds, and of a picture only the words the look hands back (refinement per [product-development:DEC-010-field-pictures]). The reasons [lean-business:DEC-006-business-researcher] gives for the file in the agent workspace, for no redirection, for evidence and for a save all or none hold here unchanged.

**Why a note names what it serves.** DEC-001 point 8 has the save name the principle or factor, never a folder. The command finds the folder from the id, so a researcher that names a wrong folder cannot exist, and a note always sits where its studies' records and verdicts are.

**Why a note waits on the person.** A note is an agent's output. Letting it move support would let an agent's output move a reading, and leave the person's verdict on each study deciding nothing (DEC-001 point 5). Working out whether a note waits, from the verdicts given, keeps one record of what the person decided. An empty note waits too, since its emptiness is a finding the person needs.

**Why research waits for something to serve.** DEC-001 point 8 has the save name a principle or a factor, so a note needs one to serve. The cost is real: research does not help a person find the principles a product should rest on, the early use that matters most. A person can write a principle as a draft *assumed* in one step and research it, and a later record may add a scan of a field.

**Why a field's researcher waits for a thin result.** DEC-001 point 8 adds a field's researcher where the general one comes back thin. Until a real product shows a field where it does, the point, the check of an offered researcher's limits and the authoring of one would be built for a need no product has shown (COR-007). The general researcher serves every field meanwhile.

**Why no guess before the findings.** lean-business asks the person's guess before it shows findings that bear on an estimate still waiting, so the findings cannot shape the guess. Nothing here is estimated blind: an experience test's bar is declared before it runs, from the person's own expectation, and a note feeds verdicts, not a bar.

**The session that reads notes.** Whatever session follows the skill reads the text a note carries from the web. A session that holds the web tools, a shell and the tools that read files holds everything a leak needs, so injected text in a note meets a session that could send the project's data out. lean-business keeps its coach without the web tools for that reason ([lean-business:DEC-004-lean-business-coach] point 5), and this capability's guide is kept so too. That removes the dedicated web tools, not every way out: the guide's shell is limited by its definition alone, and its rule that web text is data is what stands between that text and its shell, as [lean-business:DEC-006-business-researcher] says of the coach. Giving a researcher only its question keeps a steered guide from passing the product's data out through a search.

**The cost accepted.** Each cost [lean-business:DEC-006-business-researcher] accepts holds here too: the deny binds only where the permission hook runs and is an interlock, not a boundary; a session opened as the researcher may not be judged as its subject; a write outside the agent workspace meets an ask, not a refusal; a quote is the fetching tool's, not the page's; and a search sends the field's words to the search provider. The README says so.

### Alternatives considered

- **A researcher for each field shipped with the capability.** Not taken. The capability serves any product, so it cannot know which fields a project's products lean on.
- **Only the means to author researchers, none shipped.** Not taken, as DEC-001 point 8 decides: research would wait until a project authored one.
- **Notes moving support,** or a researcher writing a verdict. Not taken, as the rationale says.
- **A note naming its folder,** or the researcher calling evidence's add itself. Not taken: the save names what it serves, and evidence's add writes into the scope the folder lies in, which may lie above the location.
- **Notes in one research folder for the whole location.** Not taken. A factor's studies belong to its product's evidence file, and a principle's to the shared one.
- **The point that accepts a field's researchers built now.** Not taken. No product has yet shown a field the general researcher serves thinly, and the point brings a check of agents' limits and a way to author one that only such a field would use.
- **A scan of a field before any principle exists.** Not taken now. It would need a note serving nothing, and a place for it. A later record may add it.
- **The researcher reading the principle's file** for context. Not taken: its question carries what it needs, and a file tool would put the project's data within reach of a search.

## Implications

- **The agent** is stamped as `agents/product-researcher.md` through `pkit new agent product-development product-researcher`, with point 4's grant, command and rules.
- **The permission fragment** is stamped with `pkit permissions scaffold product-development`. Its privilege recognises every shell segment but the save and the look (refinement per [product-development:DEC-010-field-pictures]), and every redirection, and `grants.yaml` denies it to `agent:product-researcher`. The privilege's pattern admits ids joined by two hyphens, such as `habits-lab--pri-007`, and both `pkit product` and `pkit product-development`. The researcher ships only with it, in one change. A test holds that the deny binds on every other command and on a redirection, and on none of the researcher's own saves.
- **The commands:** `pkit product research add`, the command that writes a verdict on a study, and the one that sets a note aside. The note's schema joins the capability's schemas.
- **The check and the status** make the findings and show the waiting notes that [product-development:DEC-002-product-data-model] point 11 lists.
- **The skill** gains a sub-procedure for research: proposing a batch, starting it on the person's yes, reporting at a pause, turning a note into verdicts, and saying when the general researcher came back thin.
- **The README** explains research, what holds the researcher, what to allow in advance, and the session that reads notes.
- **Tests** hold the save and each of its refusals leaving every file as it was, a document sent twice writing once, two saves into one folder at once, the save starting a missing evidence file in its folder under an evidence file above the location, the grants, the deny, a note waiting until each study has a present verdict or it is set aside, and an empty note waiting.
- **Point 6 is a deferred build,** claimed by an open issue before this record is accepted, and waiting for its start.
- **No accepted record is edited.** DEC-001 point 8 leaves these choices to this record, and the data record, accepted with this one, names the notes' place and what is worked out from them ([product-development:DEC-002-product-data-model] points 3, 10 and 11).
