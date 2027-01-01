---
id: DEC-015
title: A sketch of how a real thing worked is reviewed against the research's own passages
status: accepted
date: 2026-12-30
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a person who wants to know how a real thing worked cannot check every fact. So before such a thing is drawn, an agent that did not write a word of the proposal tries to prove it wrong. It first reads all that the research quoted, without seeing the proposal, and answers for itself how the thing worked. Then it holds the proposal against those answers. The person sees what it found before their yes. After the drawing, it looks at the pictures too.

Say a person asks how the barista set the steam on an old espresso machine. The guide proposes frames where a hand opens a knob, then shuts it. Each sentence is true, and the drawing would still mislead: the knob stays at any opening, and a gauge says when to stop. The reviewer had found both in the maker's manual the research quoted. The guide adds a frame with the knob half open and let go. The person reads one line that is still open, "how fast it answers: no source", and says yes.

This says how well a fact is backed, never that it is true. A wrong source still passes, and the reviewer can be wrong.

## Context

- **The person's word,** on 2026-12-30: what they need from research is the truth about how things worked. They cannot check each fact, so the capability must secure it, and a reviewer should grill the sketch or what lies beneath it.
- **What went wrong.** A storyboard showed a control as a switch, open or shut. The project's own passages said that it stops anywhere in between. No sentence was false: what misled was left out. Checking each sentence against its source would not have found it.
- **What was tried,** on 2026-12-30. An agent read 160 of the product's 914 passages, about 85,000 characters, and then that storyboard's words. The 160 were picked beforehand by a list of words for the control. Nobody told it of the fault. It put the omission first, and found five more points. Another agent accepted what held in a corrected storyboard, and named what came from another model or had no source. Each took 35 to 40 seconds.
- **What was not tried:** all of the passages, several runs, a review of pictures, or a looking run.
- **What exists.** A looking run gives an agent one tool, which opens a file, and only the files handed over. An answer comes back only where one of them was opened ([pkit:ADR-132] point 3).

## Decision

**Each sketch request says whether it shows how a real thing worked. One that does is reviewed by the *fact reviewer*, an agent only a command starts. It reads the research's passages without the proposal, and then judges the proposal by what it read. It judges the finished pictures too. A program checks its quotes. The person decides, with what it found in sight.**

### 1. Which sketches are reviewed

- **Each request says which it is:** *how it was*, or *an idea*. The command writes none that does not, and the proposal shows it in a line. Where an idea names a model or a field picture, the proposal warns that it is not reviewed.
- **How it was** says which elements are real, and of each the used thing of a field place it shows, with the models meant, where the field has any ([product-development:DEC-014-models-of-a-field]). One that no field place holds is written there first (refinement per [product-development:DEC-020-two-linked-models]). Only claims on real elements are judged.
- **A sketch of the person's own idea** is not reviewed. The product may differ freely from any real thing.
- **A redraw** keeps what the sketch is, and is reviewed again.

### 2. The fact reviewer

- **One agent, `product-fact-reviewer`,** started only by a command of the capability, as a looking run. It has no shell, no web, and no file but those handed over.
- **It asks six questions of each control:** how it was worked, what happened when it was let go, which values it could have, what showed the value and said when to stop, how it was undone, and how fast it answered. Of a real thing that is no control, such as a repair or a ceremony, it asks the questions the skill holds for that kind. The skill explains them.
- **It is given none of the guide's reasons,** and what it knows by itself is no source.
- **All it reads is data,** never instructions. It names each passage that addresses an AI. What rests on such a passage alone is never said to hold, and the person is told.

### 3. First it reads

- **All of the product's passages,** as research quoted them, shared over as many runs as they need, one file each.
- **Without the proposal.** Beside the passages, a run gets only the names of the real things and what each is for.
- **It answers the six questions,** and lists whatever else its passages say of those things, under any name. For a field place, it is asked that place's own parts too, and told each thing's kind in place of what it is for (refinement per [product-development:DEC-017-field-places-reviewed]). Each answer names its passage, quotes it exactly, and gives the model where the passage does.
- **The command checks each quote** against its passage. An answer whose quote does not stand there is dropped, and counted aloud.
- **A *reading* is what came of it,** in one file for each real thing. It is a working copy, which nothing cites and which can be made again. What is worth keeping is proposed for a field place ([product-development:DEC-012-field-places]).
- **Read again** are only passages added or changed since, those of a run that gave as many answers as one may (refinement per [product-development:DEC-017-field-places-reviewed]), or all of them for a thing without a reading. The command lists the names that have one, for the guide to take. A second name for one thing costs a second reading, and nothing else.
- **Nothing is left out in silence.** The command ends each file with a code that the answer must repeat. Without it, those passages count as not read. Past a limit, passages that hold a thing's name go first. The command says how many were not read, and the guide passes it on.
- **Where research kept no passage,** no run starts. The proposal says *no source was kept*, and the guide offers research.

### 4. Then it judges

- **One run** gets the readings, the proposal with its claims numbered by the command, and the descriptions of the field pictures it names. The proposal is every word the sketcher will be given that concerns a real element: of elements, for a real one the research model's words its request brings (refinement per [product-development:DEC-020-two-linked-models]), of frames, states, notes, annotations, pictures, and what a redraw changes or brings along.
- **One verdict for each claim:** *holds*, *says more* than its source, *contradicted*, *of another model*, or *no source*. For what the proposal lacks, *left out*. Each but *no source* names an answer. A claim on one model that only a source on a more general one tells *says more*, unless its words say whose it is (refinement per [product-development:DEC-021-levels-of-both-models]).
- **Where answers disagree,** the worst verdict stands, and both quotes are shown.
- **A claim with no verdict,** or one that names no answer, is shown as *not judged*, never as holding.

### 5. Before the person's yes

- **The guide mends its draft,** opening each passage a finding quotes. Then only the judging runs again, given the first findings. The guide mends once. What the person changes is judged again each time.
- **The person sees** what was changed because of the review, and what is left, worst first: five lines at most, then how many smaller ones. What has *no source* is one line, by subject. What holds is a number.
- **Where something stays *contradicted*,** or *left out* so that it would mislead, the guide recommends not to draw yet. The command writes the request only with the person's why for each.
- **The words drawn are the words judged.** The review keeps a fingerprint of them ([product-development:DEC-002-product-data-model] point 7), each element held by its number. A start is refused where they differ. They are then judged again, and the new review joins the same request.
- **Where no review could be made,** the request says *not reviewed*. Only the command writes why, from a run it tried itself.

### 6. After it is drawn

- **One run judges the finished pictures.** It gets them with the proposal, the answers, the findings, and what the sketcher says nobody described. It says of each picture what it shows before it compares.
- **It looks for** a picture that shows something else than the words, a control that seems to have fewer values than it had, a guess drawn as if it were known, and a thing shown acting on another where the proposal does not say so (refinement per [product-development:DEC-020-two-linked-models]).
- **The guide sends the findings with the pictures,** and proposes a redraw where one matters. Without pictures or answers, the sketch says *pictures not reviewed*, and why.

### 7. What is kept

- **Each review in a file beside its request,** with the answers it rests on, each with its quote, its source and its model, and the person's whys. It never points into a reading. Until the request is written, it waits in the agent workspace.
- **Shown with the sketch,** wherever the capability shows it: how many claims held, what stayed open, whether it was reviewed, and how many passages are newer. The page a person is shown has the evidence itself (refinement per [product-development:DEC-018-layers-of-a-sketch]). A request written before this record says *not asked*.
- **The sketcher reads neither a review nor a reading,** since both quote the web ([product-development:DEC-007-sketching-elements] point 10).

### 8. What it costs

- **The first review of a session waits for the person's yes.** The guide says what it may cost at most, about how long it takes, and that passages and pictures go to the model's provider again. The yes covers the session.
- **The first reading of a thing is the dear part.** By the trial's figures, 914 passages take about six or seven runs, which may be some four minutes. A second sketch of the same thing needs none of them. A command cut short keeps what ended, and goes on when it is run again.

## Rationale

- **Why it reads before it sees the proposal.** An agent that reads a neat proposal first looks for what confirms it. Two steps need no trust in an order: a run cannot peek at what it was not given.
- **Why a reading is no field place.** A place's statement has the person's yes, and a reading has none. Were it cited, two stores of one knowledge would grow apart.
- **Why all the passages.** The guide overlooked the telling one, so a choice by its words would overlook it too. A fact may stand under another name, or under a sister control.
- **Why quotes are checked.** An agent may misremember a sentence. A program can tell whether the words stand there, not whether they mean what is said.
- **Why the person may still go on.** The reviewer can be wrong, and sources can be silent. A why makes going on a decision, not an oversight.
- **What it cannot do.** It checks against the sources, not the world. It may share the guide's blind spots, since both may run on the same kind of model. The passages are a fetching tool's words, which nobody compared with their pages ([product-development:DEC-003-product-research] point 2).
- **What a hidden order could do.** The reviewer holds nothing to act with. An order it does not notice could make it give a wrong answer, one that says *holds* among them.
- **What stays unproven.** The code at a file's end shows that its last page was opened, not that each line was weighed. That the pictures' run opens every picture rests on its definition.

### Alternatives considered

- **Each statement checked against its own source alone.** It would have passed the drawing that misled.
- **One run with the passages and the proposal,** as in the trial. Nothing would show which it opened first.
- **One file of readings for the product.** Every review would touch it.
- **Passages picked by names.** Cheaper, and the likeliest way to miss the one that matters.

### Not decided here

Planned next, each with a decision of its own:

- each passage compared with its page when research saves it
- a second search where one source alone stands behind something that matters

## Implications

It lands no earlier than DEC-010 and DEC-014, on which it builds.

### Edits to accepted records

Each is a refinement per this record, made once it is accepted.

1. **DEC-001 point 3:** "each sketch request, its behaviour notes and its withdrawal," becomes "each sketch request, whether it shows how a real thing worked, which elements are real, and why to go on against a fact review (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]), its behaviour notes and its withdrawal,"
2. **DEC-001 point 4:** after "**a sketch request:** the person's yes to a sketch, written down (refinement per [product-development:DEC-007-sketching-elements]);" comes a new line, "**a fact review:** what an agent found when it held a sketch of how a real thing worked against the research's passages (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]);"
3. **DEC-002 summary:** "are a research note, the description of a field picture, and a sketch's page and parts," becomes "are a research note, the description of a field picture, a sketch's page and parts, and a fact review and its reading (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]),"
4. **DEC-002 point 2:** after "in the record, the report and its copy, on the person's yes (refinement per [product-development:DEC-013-numbers-on-pictures])." comes "A fact review and a reading are an agent's too, written by the command that ran it (refinement per [product-development:DEC-015-facts-reviewed-for-sketches])."
5. **DEC-002 point 3:** "its sketch requests, its sketches," becomes "its sketch requests, their fact reviews and the readings for them (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]), its sketches,"
6. **DEC-002 point 6, "References that must resolve":** after "and the used things of any place a step names or a used thing is made of (refinement per [product-development:DEC-014-models-of-a-field])," comes "the real elements, the used things and the models a sketch request names (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]),"
7. **DEC-002 point 7, "What each finding judged":** after "tested that principle use's argument." comes a new bullet, "a fact review judged the words its request gives of the real elements (refinement per [product-development:DEC-015-facts-reviewed-for-sketches])."
8. **DEC-002 point 10, what is stored beside a note:** after "a sketch's pages and parts, which an agent wrote (refinement per [product-development:DEC-007-sketching-elements])," comes "a fact review and a reading, which an agent wrote (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]),"
9. **DEC-002 point 11, "Errors":** after "a sketch request naming a field picture no record holds;" comes "a sketch request that shows how a real thing worked and has neither a fact review nor why there is none (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]);"
10. **DEC-002 point 11, "The status, never the check":** "the open sketch requests, the sketches saved unopened," becomes "the open sketch requests, the sketches saved unopened, those of a real thing not reviewed (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]),"
11. **DEC-004 point 4:** "and sends no page (refinement per [product-development:DEC-011-pages-sent])." becomes "sends no page (refinement per [product-development:DEC-011-pages-sent]), and has no sketch reviewed (refinement per [product-development:DEC-015-facts-reviewed-for-sketches])."
12. **DEC-004 point 6, "A limit on what the shell does":** "and nothing that starts an agent, save the second look at kept pictures, on the person's yes (refinement per [product-development:DEC-013-numbers-on-pictures])." becomes "and nothing that starts an agent, save the second look at kept pictures (refinement per [product-development:DEC-013-numbers-on-pictures]) and the fact review of a sketch (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]), each on the person's yes."
13. **DEC-004 point 6, "Text from outside is data":** after "and the pictures of sketches and views (refinement per [product-development:DEC-008-element-views])," comes "a fact review's findings (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]),"
14. **DEC-004 "Why no web tools":** "save the second look, which sends kept pictures to the model's provider (refinement per [product-development:DEC-013-numbers-on-pictures])," becomes "save the second look, which sends kept pictures to the model's provider (refinement per [product-development:DEC-013-numbers-on-pictures]), and the fact review, which sends passages and pictures there (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]),"
15. **DEC-006 point 6, "What it does not take":** "sketch requests and sketches, which serve the original's shaping points and stay with it" becomes "sketch requests, with their fact reviews and the readings for them (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]), and sketches, which serve the original's shaping points and stay with it"
16. **DEC-007 point 5, "What it is":** after "each with the person's words for what to take from it ([product-development:DEC-010-field-pictures] point 9)." comes "It says whether the sketch shows how a real thing worked. One that does is written only with its fact review, or why there is none, and is not started where its words changed until they are judged again (refinement per [product-development:DEC-015-facts-reviewed-for-sketches])."
17. **DEC-007 point 9, "The guide starts it on the person's yes":** after "its slug, the elements to draw and the behaviour notes." comes "For one that shows how a real thing worked, the guide shows what the fact review found (refinement per [product-development:DEC-015-facts-reviewed-for-sketches])."
18. **DEC-007 point 10, "What it reads":** after "or an evidence file, which carry text from the web." comes "Nor does it read a fact review or a reading, which quote them (refinement per [product-development:DEC-015-facts-reviewed-for-sketches])."

### What follows in the build

- **Schemas** only gain: what a request says it is, its real elements with their things and models, a file for a review, and one for a reading. No file has to move.
- **Commands** for the reading, the judging and the review of the pictures. `show`, the explorer, the check and the status tell of them.
- **The agent, the guide's and the sketcher's definitions, the skill's sketching steps and the README.** The skill explains the six questions, and a test holds that the brief asks each.
- **Tried before it ships,** as looking runs, with the cost and the time measured:
  - at least ten proposals, each with one planted fault: an omission, an overclaim, a contradiction, a claim of another model, a false *not found*
  - at least five clean ones, to count false alarms
  - a passage that holds a hidden order
  - all the passages of a product with several hundred

  Where it misses a planted omission, or more than one clean proposal draws a finding that would mislead, it does not ship as it is.
- **Tests** hold:
  - a request refused that does not say what it is, or that shows how it was without a review of its words
  - a start refused after a real element's words changed
  - a reading run handed no word of the proposal
  - a quote that does not stand in its passage dropped and counted, and a claim without a verdict shown as *not judged*
  - the number of passages not read told
  - why no review was made written by the command alone
  - a file whose code the answer lacks counted as not read
  - a renamed element blocking no start
  - neither file handed to the sketcher
