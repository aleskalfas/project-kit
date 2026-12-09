---
id: DEC-030
title: A designer turns a piece's brief into a piece, and a reviewer judges the drawing against faults, rules and the brief
status: accepted
date: 2026-11-08
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

> **Partially superseded by [visual-communication:DEC-070-ship-call-and-one-round], [visual-communication:DEC-071-sketch-and-rebuild] and [visual-communication:DEC-083-variants-and-rounds].** Overturned by DEC-070: what this record decides or says of when the designer stops, what it mends alone and how much it decides alone, so far as DEC-070 decides otherwise. Among it: the summary's "It mends what it judges right by itself" and "or two rounds did not clear it"; the Decision line's "The designer mends what it judges right"; in point 2, "It stops when that reading reports nothing it would mend, and no question to the person stays open" in "When it stops", "Everything it judges right" and "It also mends what a note of taste asks, where it agrees" in "What it mends by itself", the count of three cases in "What it asks the person" and its third case, "two rounds of mending have not cleared a finding", and "How much it decides alone" whole; in point 6, "While its findings hold no merge, the designer weighs either kind itself" in "A binding rule finding, settled or for a person", and "The designer mends what it judges right before it stops" in "Advice"; in the Rationale, "Why the designer mends what it judges right, and asks only three things", so far as it gives the designer a finding for a person or a note of taste, or the person a finding two mends did not clear, and "Why two rounds, then the person" whole; and, in the Implications, the item Left open on how much the designer decides without asking. The designer mends what DEC-070 point 3 names, in each round (refinement per [visual-communication:DEC-083-variants-and-rounds] point 4), takes the reviewer's label, and leaves a finding for a person and a note to the person, save what a reader cannot make out. It asks of no finding its rounds did not clear, which reaches the person at the hand-over (refinement per [visual-communication:DEC-083-variants-and-rounds] point 5), and what it changes alone is DEC-070 point 4's, whatever the delegation setting says (DEC-070 points 2 to 5). Overturned by DEC-071, so far as a piece starts with a sketch: point 2's "It renders, checks and looks only through the capability's commands", so far as the sketch session draws the sketch outside them and the designer reads it there; point 3's choice of form, "The structure before the form", by which the method names the content's structure before it chooses a form, and chooses the form by its job; the summary's "It names what the content's structure is before it chooses a form"; the Decision line's "turns a piece's brief into a piece by a designer's method", so far as a sketched piece is turned into a piece from its sketch; the Rationale's "Why a designer with a method", so far as the method catches a loss before anything is drawn; point 4's "Stop", and its limit "Meanwhile the work goes on with a local component, or waits", in a rebuild, where a stand-in keeps the part's meaning; and the summary's "or stops and says what is missing" and the Decision line's "or stops, and never bends what the piece says", in a rebuild, so far as a stand-in that keeps the part's meaning takes the place of the stop. Never bending what the piece says stands. In a sketched piece, the form is the sketch's, which the rebuild keeps unless it bends the meaning: the method names each page's structure, weighs another form and says why it keeps the sketch's. Where no way draws a part as the sketch does, the rebuild draws the nearest that keeps the part's meaning, goes on, and sends the lack to its owner as a request or a need. The rebuilt piece is rendered, checked and looked at only through the commands (DEC-071 points 1 and 3 to 5). Overturned by DEC-083, where a choice is open: "It weighs at least one other form, and says why it chose this one" in point 3's "Another form weighed", so far as the designer chooses the form alone. Where a choice is open, the designer draws two or three variants, each another form or another hierarchy of the content's main structure, or, for a brand, another character, and the person chooses among them. Elsewhere the method weighs another form, and says why it chose this one (DEC-083 point 1). The rest stands, and those passages stay as they stood.

**In plain terms:** the capability has two design agents. `graphic-designer` turns a piece's brief into a piece. It names what the content's structure is before it chooses a form, and writes down why each choice was made. Where the libraries cannot draw the design, it improves a library its owner lets it, makes a component for that piece alone, or stops and says what is missing. It never changes what the piece says to fit what a library draws. It writes only the visual work its repository holds as its own, which installing the capability grants it. It mends what it judges right by itself and tells the person what it changed. It asks only where a fix changes the asker's words, needs a write it may not make, or two rounds did not clear it (refinement per [visual-communication:DEC-070-ship-call-and-one-round] point 4). `graphic-design-reviewer` judges what was drawn: whether a page shows what it should, keeps the capability's rules and does what its brief asks. Each of its findings says what it rests on: a fault, a rule by its id, a part of the brief, or a note, which never fails. It reports, and never redesigns. Both agents read one folder the capability ships, a short file for each topic of published design practice, each idea cited by its author. They hold no rule of their own. The agent that translates is decided apart.

## Context

The founding record has the capability carry its view of good visual communication as rules a reviewer judges, and as agents that make, review and translate pieces. Records of their own decide them ([visual-communication:DEC-001-visual-communication-discipline] point 1). The viewing step's record gave the reviewer its first form: read-only, advisory, and reporting what no check measures on the drawn result. It left the boundaries among the capability's agents to this record ([visual-communication:DEC-015-viewing-step-and-reviewer] point 7).

The showcase deck of the repository the capability is authored in shows what is missing ([project-kit#2883](https://github.com/aleskalfas/project-kit/issues/2883)). Builders fitted each slide into general-purpose parts to meet technical criteria, and nothing was designed. A stepped pyramid that showed an order became five equal bars in five unrelated hues. Elsewhere were grey boxes, small titles, weak hierarchy, crossing arrows and colour with no meaning. Every check passed, and no fault the reviewer looked for was there.

On 31 October the maintainer agreed to three agents, split by kind of work rather than by part of design, such as type or colour ([project-kit#2584](https://github.com/aleskalfas/project-kit/issues/2584)):
- **A designer,** `graphic-designer`, which makes pieces and builds the project's libraries.
- **A reviewer,** `graphic-design-reviewer`, which reads a whole piece as drawn, checks its facts against the repository, and takes its rules only from the rule sets.
- **A translator,** which writes nothing itself. It is no design agent, and [project-kit#2582](https://github.com/aleskalfas/project-kit/issues/2582) decides it.

Four facts shape the agents:
- **Who owns a library differs by repository.** In a project, a library the capability ships is a copy the project never edits by hand ([visual-communication:DEC-013-shipped-library-releases] point 5), and the capability's folder is a synced copy (COR-001). Where the capability is authored, its folder is the source, and each shipped library's *version being built* is that repository's own file (DEC-013 points 1 and 2).
- **A rule binds on a piece only where the backbone says so.** Rules bind on artefacts, and every reader takes the backbone's one answer (COR-051 point 7). A piece's content is no artefact yet ([visual-communication:DEC-001-visual-communication-discipline], Implications), so no rule binds on it.
- **A piece may keep a brief** that says what it must show and why it is designed so ([visual-communication:DEC-029-piece-brief]).
- **A core reviewer judges a change's text** against the accepted rules that bind on it, every part no check is declared to enforce. It reads the change, each artefact it judges, and what each rule names that it needs (COR-057 point 1). Nothing in that list renders a piece, so it sees a drawing only where a rule names one.

## Decision

**The capability has two design agents. `graphic-designer` turns a piece's brief into a piece by a designer's method. Where the libraries cannot draw the design, it extends a library through its owner's bar, makes a local component, or stops, and never bends what the piece says. It writes only what its repository holds as its own source, and installing the capability grants it the location. `graphic-design-reviewer` judges what was drawn. Its findings are faults, rule findings, brief findings and notes, kept apart by what they cite. The designer mends what it judges right, tells the person what it changed, and asks the person only what it cannot settle alone. The reviewer reports and never redesigns. Both read one shipped folder of design knowledge, a file for each topic, which cites the published practice of design by name. Neither holds a rule. The translator is decided apart.**

### 1. Two agents, by kind of work

- **Where they live.** Both are the capability's agents, since their work implies its discipline (COR-026).
- **One makes, one reads.** The designer produces pieces and libraries. The reviewer reads what was drawn, and changes nothing. Neither does the other's work.
- **The translator** is [project-kit#2582](https://github.com/aleskalfas/project-kit/issues/2582)'s. This record decides nothing of how a translation is made. The designer writes each content file of a piece, a translation included.
- **Neither is a fixer.** A *fixer* is an agent started on what drifted, to propose its mend. It may claim no path and change no file ([project-management:DEC-056-drift-fixers] point 1), and the designer does both. Whether pieces get a fixer waits until a piece's facts carry anchors.

### 2. The designer turns a brief into a piece

- **What it makes.** A piece, from its brief and the facts it is given: the brief's reasons, the piece's own file, its content in every language, and its local components. It renders, checks and looks only through the capability's commands.
- **What it builds.** The project's own libraries: a local component promoted once other pieces need it, a brand, a notation, or a component library of the project's ([visual-communication:DEC-001-visual-communication-discipline] point 5).
- **The brief's intent is the asker's.** It writes the brief's goals and relations from what whoever asked for the piece says ([visual-communication:DEC-029-piece-brief] point 4). It shows them to that person, or returns them to whoever dispatched it, before it designs against them. It writes the reasons as it designs.
- **Run either way.** It works as a session's own agent, or dispatched by another. Where it can start agents, it dispatches the reviewer. Where it cannot, it asks whoever dispatched it to, and says the piece is not reviewed.
- **When it stops.** While it builds, it looks at each page it changes. Before it stops, the reviewer reads every page in every language, mode and size the piece has, each band of a tall page included (DEC-015 point 7; [visual-communication:DEC-022-web-site-and-parts] point 7). It stops when that reading reports nothing it would mend, and no question to the person stays open. It judges its own pages against the same kinds first (point 6).
- **What it mends by itself.** Everything it judges right: each fault, each brief finding, and each break of an accepted rule, binding or not (point 6). It also mends what a note of taste asks, where it agrees. A note it does not agree with, it leaves, and says why. It changes alone every word that is not the asker's, within point 4 (refinement per [visual-communication:DEC-070-ship-call-and-one-round] point 4).
- **What it tells the person.** Afterwards it tells the person what it changed and why, as information, not as a question. It hands over the reviewer's report as the reviewer wrote it, not a summary of it.
- **What it asks the person.** In mending, it asks only in three cases, each time with what it recommends:
  - a fix would change the asker's words, or cut a fact a goal or a relation rests on (refinement per [visual-communication:DEC-070-ship-call-and-one-round] point 4);
  - a fix needs a change it may not make (point 5), such as to a shipped library in a project. It proposes a task, a request to the library's owner. Meanwhile it works around the need with a local component, or waits (point 4);
  - two rounds of mending have not cleared a finding.

  The person answers, and the designer makes the change. The person edits no file.
- **How much it decides alone** follows the project's own setting of how much agents decide without asking, once the core decides one ([project-kit#2801](https://github.com/aleskalfas/project-kit/issues/2801)).

### 3. The designer's method

The method makes its choices in the order of the brief's aspects ([visual-communication:DEC-029-piece-brief] point 2). The structure comes first, then the form and the visual variables that carry it, then the hierarchy, and last type, colour and space.
- **The structure before the form.** It names what the content's structure is before it chooses a form. It chooses the form by its job, as the starter's README lists its patterns by the question each answers ([visual-communication:DEC-007-starter-library] point 2).
- **Another form weighed.** It weighs at least one other form, and says why it chose this one.
- **The brand's roles for type, colour and space.** It takes them from the brand the piece names, and a concept's colour from its notation (DEC-001 point 6).
- **The reasons as it chooses.** It writes a reason for each choice into the brief, in the brief's order.
- **The steps are its body's.** How it reads a brief, names a structure, picks the visual variables and looks at its pages, its body says, with the design knowledge of point 8.

Two habits of the method guide its choices:
- **Fix at the root.** The whole piece's look belongs to the brand and the foundations. A reusable form belongs to a component library, and a concept's look to a notation. Only a true one-off stays in the piece (DEC-001 point 5, DEC-007 point 4).
- **Keep the accepted records' limits.** Where one stands in the design's way, it stops and names the record to the person, as a change it may not make (point 2). It never works around it.

### 4. Where the libraries cannot draw the design

It takes one of three ways, by where the need belongs:
- **Extend a library, through its owner's bar.** A form other pieces need goes to the library that holds such forms. In the project's own library, it goes into a version not yet released ([visual-communication:DEC-003-change-over-time] point 6). Where the capability is authored, it may go into a shipped library's version being built. The owner judges it by the bar that owner keeps, such as the starter's bar for entry (DEC-007 point 3). In the project's own library, that bar is the capability's: its checks and its reviewer hold a version to it before the designer releases it, and no person need judge the version. The designer marks each component's status there. Taking a new major stays the person's, so where the release refuses a break, the designer undoes it or asks the person (refinement per [visual-communication:DEC-079-designer-releases-own-library] point 3).
- **Make a local component** for a form this piece alone needs ([visual-communication:DEC-001-visual-communication-discipline] point 4), or have a helper write one (DEC-001 point 8).
- **Stop.** Where neither way draws the design, it reports what the design needs, why nothing draws it, and what would, as a question to the person (point 2). An example is a form that needs a tool the engine lacks (DEC-007 point 2).

Three limits hold on those ways:
- **A library it may not write** takes a request to its owner instead. That is a shipped library in a project, or a library of another repository. Meanwhile the work goes on with a local component, or waits.
- **A shipped library serves every project.** A change to one serves any project, not the piece at hand (COR-014). A shipped brand stays a brand to start from, and one project's identity goes into that project's own libraries (DEC-001 point 9). A choice other libraries build on, such as a new shared role, waits for its record (COR-065 point 3).
- **Never bend the meaning.** It never draws a relation the brief names as another, nor adds or drops a difference the content has, to fit what a library draws. An order drawn as equal bars in unrelated hues is such a bend.

### 5. What the designer may write

- **What people write.** It writes the files of the project's visual work that a person writes ([visual-communication:DEC-002-files-and-validation] points 1 and 5):
  - a piece's own file, but for what commands rewrite in it, and its content, its brief, its local components and its pictures;
  - a version not yet released of the project's own library. A font it writes there only as [visual-communication:DEC-088-designer-stages-fonts] decides: staged through the capability's command, from a source and under a licence that record names, unchanged with its licence, uncommitted, and listed in its hand-over for the person to commit (refinement per [visual-communication:DEC-088-designer-stages-fonts] points 1 to 4);
  - a declaration that a brand be written out as code.
- **Where its grant names them,** also a helper script and the shared content its pieces read. Either may belong to another: a helper is the project's code, and a shared model may be another capability's.
- **What commands write** stays theirs (COR-013 point 2): a lock, a findings record, an export, a produced output, a copy of a shipped library, a release. It runs those commands where its body says. It runs the release of a version of the project's own library itself, at the person's ship call on a piece whose lock names the version and when the person asks, and names each such version to the person when it hands the piece over for the ship call. It never runs the release of a library the capability ships or of another repository's (refinement per [visual-communication:DEC-079-designer-releases-own-library] points 1 and 2).
- **Never:**
  - a released version of any library (DEC-003 point 6);
  - a version not yet released that a final piece's lock names, or that an export kept in a piece's record of exports was made under, since no file says whether that export was handed out (refinement per [visual-communication:DEC-079-designer-releases-own-library] point 2);
  - a copy of a library the capability ships, which only the command that brings it in writes (DEC-013 point 5);
  - the capability's folder where sync keeps a copy of it (COR-001);
  - a sign-in's secrets, which the methodology's shared sign-in keeps (DEC-002 point 8);
  - a file of another repository, before the person confirms that write;
  - a font written other than through the capability's command for staging one; a staged font committed without the person's word naming it; a font in the location's folder of fonts a brand may not ship; a font in a library the capability ships; and the release of a version that holds a font not committed (refinement per [visual-communication:DEC-088-designer-stages-fonts] points 1, 3, 4 and 5).

  Several of these lie in the location, beside what it writes. Its body keeps them apart, since a grant cannot: a version's folder keeps its path once it is released.
- **The grant.** An overlay category of the capability's own names the designer's paths, in its `owns` (COR-013 point 2; the agents README, "Adopter overlay"). No other agent names it. It names the location, and any folder of helpers or shared content a project adds. It never names anything inside the methodology's own folder, where the location never lies (DEC-002 point 1). So no question of what sync manages arises for it, in any repository.
- **Granted by installing the capability.** Installing the capability writes the category into the project's overlay, set to the location. That is the recorded location, or `visual/` where none is recorded (DEC-002 point 1). Installing it is the person's consent to that write. So the designer works from the first sync, and no person adds a line by hand.
  - **An install from before the category** takes it from `pkit agents reconcile --write`, whose `--write` is that consent.
  - **A folder that cannot be the location,** such as a `visual/` that holds files of another kind, is never granted.
  - **The project's own value.** A project may change the category in its overlay, to name its helpers' folder or a location it moved, or switch the designer off. Neither the install nor the repair writes over a value the project set.
  - **What it waits on.** It needs a refinement of the core, by which a capability names a default folder for a write-carrying category of its own ([project-kit#2895](https://github.com/aleskalfas/project-kit/issues/2895)).
- **One location, one record.** The location is recorded in the capability's configuration (DEC-002 point 1). Where the category names a path, the capability's check fails a value that does not cover the recorded location, or that lies inside the methodology's folder. An empty value switches the designer off, and fails nothing. The project corrects either failure in its overlay (DEC-002 point 7). The check resolves the category as the deploy does, a per-agent override included. Moving the location names the overlay line to change, and writes nothing in the agents' area.
- **Where the capability is authored,** the capability's folder is the source, and a shipped library's version being built is that repository's own file (DEC-013 point 2). The designer may change it there, by point 4, as source work outside its grant, as other agents change the capability's code there. It does so only where the capability's folder is no synced copy, the condition the release of a shipped library keeps (DEC-013 point 1). Releasing it stays with whoever maintains the capability. What the change owes besides, such as its changeset (DEC-013 point 4), it names for whoever lands the change. The capability's code, schemas and records are not the designer's. Nor is a font in a shipped library's version being built, whose fonts reach every project and are its maintainers' to add, so the designer writes none there (refinement per [visual-communication:DEC-088-designer-stages-fonts] point 3).

### 6. The reviewer's four kinds of finding

- **What it judges.** What was drawn, read as the piece's declared audience, where it is shown, in each language and mode. It judges whether a page shows what it should and a reader can read it (DEC-015 point 7). It also judges whether the piece keeps the rules the rule sets hold for it, and shows what its brief asks.
- **Its findings stay apart by what they cite:**
  - **A fault** is one of the agent's list of faults (DEC-015 point 7). A fault is a drawing that does not show what the content, the brand or a passing check says it should (refinement per [visual-communication:DEC-063-where-a-check-measures] point 3). It is never a judgement of how well the page is designed.
  - **A rule finding** cites a rule by its id, read from the rule-set file that holds it, never from the reviewer's own body. It binds only where the backbone's answer says that rule binds on the file the finding names for its fix: a content file, the brief, a local component or the piece's own file. Elsewhere it informs, as a break of a rule that binds nothing does (COR-057 point 1). It carries no grade (refinement per [visual-communication:DEC-070-ship-call-and-one-round] point 1).
  - **A brief finding** cites the part of the brief it rests on, by page and part, and says what the drawing shows against it.
  - **A note** is anything else worth a look: a matter of taste, which names the practice it draws on (point 8), or a doubt it cannot settle, which says why. A note never fails.
- **A binding rule finding, settled or for a person.** It is *settled* where the rule's text settles the break with no reading left to choose. It is *for a person* where judging it needs a reading the rule does not settle, or a fact the rule does not name. The reviewer gives every rule finding one of these two labels, binding or not, and says which findings a reader cannot make out where the piece is shown (refinement per [visual-communication:DEC-070-ship-call-and-one-round] point 5). The rule-set reviewer tells its settled breaks from its passages for a person the same way, on the text a change owns (COR-057 point 3). This reviewer judges a piece whole, not a change, so it has no ownership to weigh. While its findings hold no merge, the designer weighs either kind itself (point 2).
- **One observation, one finding.** Where one rests on more than one ground, it cites each. It takes the first of these kinds that applies: a fault, then a rule finding, then a brief finding. A rule is a ground of a fault only where the rule's words name the defect, so a fault cites that rule and no other. So a fault that cites a rule takes no rule finding of its own, and one weakness of design that fails the words of several rules is one rule finding that cites each (refinement per [visual-communication:DEC-070-ship-call-and-one-round] point 1).
- **Which rules it reads while none binds.** A piece's files are no artefacts yet, so no rule binds on them, and every rule finding informs. Meanwhile it reads the rule sets the capability ships, and any set of the project's own that inherits one, each from its file. The set the capability loads into sessions binds a session's work, not a piece (COR-070), and is not among them.
- **Their reach from the backbone, never from a dispatcher.** Once a rule can bind on a piece's file, the reviewer reads which rules bind from the backbone's own answer, through a read-only query. No one who made the piece hands it that answer. The change that brings a piece's files under rules gives it that query, the one command the reviewer runs (point 7).
- **The reasons last.** It judges a page against the brief's relations, goals and takeaway first, and only then reads the brief's reasons. A reason that does not hold of the drawing is a brief finding. So a reason never stands in for what the page shows.
- **What it says it read.** Its report names the pages, bands, languages, modes and sizes it looked at (DEC-015 point 7; DEC-022 point 7). It also names the brief it read, or that the piece has none, and the rule sets it read. It names too what it read before writing its findings, and the full name of the model it ran on, with its effort where the harness has one (refinement per [visual-communication:DEC-070-ship-call-and-one-round] point 5).
- **Advice.** Its findings join no validation and hold no merge, until a record gives them a place there ([project-kit#2676](https://github.com/aleskalfas/project-kit/issues/2676)). The designer mends what it judges right before it stops (point 2). Its findings inform the person's ship call, which stays the person's (refinement per [visual-communication:DEC-070-ship-call-and-one-round] point 1).
- **What records leave to a reviewer's reading of a drawing,** it reads. Examples are a text over a picture ([visual-communication:DEC-004-brands-and-notations] point 8), and a picture with the piece's words drawn into it ([visual-communication:DEC-006-work-outside-the-engine-and-outputs] point 2). So are the review of a starter component's reference renders (DEC-007 point 3), and a role's default as a fair stand-in as they show it ([visual-communication:DEC-008-library-role-defaults] point 2). Its findings there inform the owner, who decides. A helper's read of a file it did not declare is code, which whoever reviews the project's code judges, not this reviewer.

### 7. The reviewer's boundaries

- **With the checks.** What a check measures stays the check's. A part of a rule its owner declares a check enforces is that check's (COR-051 point 2). A fault the check already reports is named in one line.
- **With the rule-set reviewer.** That reviewer judges a change against the accepted rules that bind on what it alters, by hand or where a gate asks (COR-057 points 1 and 5). It judges every part of such a rule that no check is declared to enforce, and sees a drawing only where a rule names one. While no rule binds on a piece, it judges nothing there. This reviewer judges a piece whole, as drawn. Its findings stand for no verdict of the rule-set reviewer's, and that reviewer's for none of this one's. A part judged by both would draw two findings that can disagree (COR-057, Rationale, "Why it never judges a check's part"). The question left open below settles it.
- **It reports, and never redesigns.** Each finding names what is wrong, where, what it rests on, and where the fix belongs: the piece, a local component, a library or the brand, and two more places, the asker's words and a tool the engine lacks (refinement per [visual-communication:DEC-070-ship-call-and-one-round] point 6). It draws, writes and proposes no new design.
- **Facts from the repository.** It checks each fact a piece shows against the source the piece names, reading the repository, such as a count or a file a command's output was kept in. It guesses none it cannot find, and says what it could not. A fact its source contradicts is a rule finding where a rule asks that facts hold, and otherwise a note that names the source.
- **Read-only.** It changes nothing it reviews. It runs no command but the read-only query of point 6, once a change gives it one.

### 8. Both read one folder of design knowledge, and hold no rule

The capability ships its *design knowledge* in one folder: what the established practice of visual communication teaches, each idea cited by its author and work. Both agents read it, and neither body copies it.
- **An index,** with one line for each topic, which says when to read it.
- **A file for each topic,** each short. There are at least six topics:
  - the message first, and a piece that explains told apart from one that only shows;
  - a form that says what the content says, and the visual variables that carry it;
  - hierarchy, grouping and alignment;
  - type, grid and space;
  - colour for meaning and for contrast, never the only cue;
  - diagrams, and consistency across a piece.
- **Read by need.** Each agent reads the index, then the topics its task needs. A full review, or a new design, reads every topic.
- **Its works.** Each topic chooses the works it cites, and says what each teaches.
- **The first of its kind.** One shape for a knowledge base a component ships for its agents is decided in [project-kit#2894](https://github.com/aleskalfas/project-kit/issues/2894). This folder is its first case.

What that knowledge is, and is not:
- **How to design and judge, never a number or a requirement.** A requirement that fails a piece is a rule in a rule set, with its id and origin (COR-051), or a part of its brief. A value, such as a type size or a colour, is a brand's (DEC-001 point 5). A threshold a check measures is the check's.
- **The canon, not one project's taste.** It is what the field teaches, so it serves every project (COR-014). A project's taste lives in its own brand and rule sets (DEC-001 point 9).
- **One folder for both.** So the designer designs to what the reviewer reads by. A rule that rests on one of its sources cites that source in its own origin, and no topic restates the rule.

## Rationale

**Why a designer with a method.** The deck failed because nobody designed it: each slide was fitted into the nearest part. A method that names the structure before it chooses a form catches the pyramid's loss before anything is drawn. That is what Mackinlay's expressiveness asks: a form shows all of the content's structure, and nothing it lacks. The reasons it writes let the next designer, or the reviewer, see what each choice was for.

**Why this record decides the method's order, and the body its steps.** The order of the choices, and the reasons they leave in the brief, are what a reviewer and a later designer rely on, so they hold for every design. How each choice is made is judgement, applied with the knowledge the role reads (COR-006). The skill that guides building a piece holds the tool's procedure: render, check, look and mend. A person follows it as the agent does.

**Why extend, make or stop, and never bend.** Bending is how the pyramid became bars. A stop brings a missing form into view, so it is built once, at its root. An extension through the owner's bar keeps a shared library's promise to every piece that uses it.

**Why the designer mends what it judges right, and asks only three things.** A rule binds only where the backbone says, so a project chooses its rules by its sets, statuses and pins (COR-051 point 7). Applying an accepted rule as the designer's own bar binds that rule on nothing. The reviewer's report says which findings bind, so the project's choice stays in sight. A proposed rule is no bar, since the designer applies accepted rules alone. A person asked about each finding would judge what the designer can, and the piece would wait on them. The asker's words are the asker's, and the designer never bends the meaning (point 4). The reason replaced gave the asker all a piece says, and this one gives the asker the asker's words (refinement per [visual-communication:DEC-070-ship-call-and-one-round] point 4). A write outside the designer's grant is another owner's. A finding two mends did not clear is one it cannot settle alone. So those three are the person's. Telling the person what it changed keeps each change in sight with no wait.

**Why two rounds, then the person.** A finding that one mend did not clear may have been mended at the wrong root, and a second mend can find the right one. A finding that two mends did not clear is one the designer cannot settle alone. Further rounds would spend the person's wait with no news.

**Why the grant names only the location.** The location lies outside the methodology's folder in every repository (DEC-002 point 1). So the grant never meets what sync manages, and needs no guard of its own over it, in a project or where the capability is authored. Where the capability is authored, a shipped library's version being built is source work, done there as the capability's code is, on the condition its release keeps (DEC-013 point 1). A synced copy would be overwritten by the next sync, and a shipped copy replaced by the command that brings it in (COR-001, DEC-013 point 5), so neither is written at all. The check holds the grant to the recorded location, so a moved location leaves no stale grant.

**Why installing the capability grants it.** Installing the capability is the person's consent to its work, and the designer makes that work. A line a person had to add by hand would leave the designer missing in each project until someone found the line. The refinement of the core it waits on keeps such a default outside what sync manages, and writes over no value a project set ([project-kit#2895](https://github.com/aleskalfas/project-kit/issues/2895)).

**Why one reviewer, and not a second.** One reading of the drawn pages, with one account of what was looked at, serves every kind of finding. A second agent would read the same images again, and the line between a fault and a rule finding would fall between agents rather than between citations. Kept apart by what they cite, each finding is weighed by what it rests on. A fault is weighed by what the page should show, and a rule finding by the rule's status and reach. A brief finding is weighed by the intent, and a note by the practice it names.

**Why rules only from the rule-set files, and their reach from the backbone.** A copy in an agent has no id, no status and no acceptance, and drifts from its set (COR-057, Context). A shipped agent that held one project's rules would carry that project's taste to every project (COR-014). Once a rule can bind on a piece, the reviewer asks the backbone itself which rules bind, as the rule-set reviewer does. So nobody who made the piece stands between it and the answer. Until then the answer is the same for every piece's file, so the query waits for the change that makes it differ (COR-007).

**Why the reasons are read last.** A reviewer that reads the designer's reasons first sees the page through them. A reviewer kept from them could check no reason against the drawing. So it reads them, but only after it has judged the page against its intent.

**Why notes never fail.** A reading of taste never fails (DEC-002 point 7), and a doubt is not yet a finding. A note that cites its source still teaches, and the person decides.

**Why it never redesigns.** A reviewer that redesigns becomes a second designer, and its review of its own design is no review. Naming where the fix belongs is enough for whoever mends it.

**Why one folder of design knowledge, a file for each topic, cited by name, and no numbers.** A cited idea can be checked and learned, and a reader can tell the field's practice from an agent's habit. One folder read by both agents cannot drift into two versions. An index that says when to read each topic lets an agent read what its task needs, and a short file reads whole. A full review or a new design weighs every aspect of the brief, so it reads every topic. Its topics are what every design asks about, so this record decides them. Which works it cites is each topic's to choose, so a better work can replace one with no change of record. Numbers such as a type size are values, and differ from brand to brand. In an agent they would ship one brand's values to every project.

### Alternatives considered

- **A second reviewer for the rules and the brief, beside the reviewer of faults.** Rejected: two readings of the same pages, and a boundary between agents where one between citations serves.
- **The rules written into the reviewer's body.** Rejected: a copy drifts, and would carry one project's taste to every project.
- **The answer of which rules bind, handed to the reviewer by whoever dispatches it.** Rejected: the designer would hand the answer that decides whether its own findings bind.
- **The reviewer kept from the reasons entirely.** Rejected: no reason would be checked against the drawing.
- **The design knowledge copied into each body.** Rejected: two copies drift.
- **One document of design knowledge, read whole.** Rejected: an agent would read every topic for a question of one, and a long document reads worse than a short file.
- **The works the topics cite, named in this record.** Rejected: each would bind as a floor with no reason of its own, and a better work could not replace one without a change of record.
- **The designer mending only the settled findings of binding rules, every other finding left to the person.** Rejected: while no rule binds on a piece, every rule finding and every note would wait on a person. Applying an accepted rule binds it on nothing.
- **The designer as the fixer of pieces.** Rejected: a fixer may claim no path and change no file ([project-management:DEC-056-drift-fixers] point 1).
- **A designer that writes only inside its piece.** Rejected: no library could be improved, and every form would be rebuilt in each piece.
- **A designer that may edit any library it uses, a shipped copy included.** Rejected: the next sync or the command that brings it in would undo the edit (COR-001).
- **A grant over each shipped library's version being built, where the capability is authored.** Rejected: the grant would reach into the methodology's folder, where a grant may name nothing sync manages (the agents README, "Write-carrying categories"). Allowing it needs a refinement of the core's rule for write grants first, and a capability's own category that carries writes. The version being built is source work there anyway.
- **A guard of the capability's own over a grant that reaches a synced copy.** Rejected: it would decide write authority a second way, beside the core's one rule.
- **A grant a person adds to the overlay by hand, the designer skipped by the deploy until then.** Rejected: installing the capability is already the person's consent, and the designer would be missing until someone found the line.
- **A reviewer that proposes the redesign.** Rejected: it would review its own proposal.
- **The method in the skill that guides building a piece.** Rejected: the skill is the tool's procedure for everyone, and the method needs the knowledge the role reads.

## Implications

- **Edits made in this change once this record is accepted,** each citing it. Accepting this record accepts them (COR-066 point 5).
  - **DEC-015 point 7, "It reads, and does not draw,"** comes to add that the reviewer also reads the piece's brief, the rule-set files, and the sources in the repository that the piece's facts name (points 6 and 7).
  - **DEC-015 point 7, "Its remit,"** comes to add whether the piece keeps the rules the rule sets hold for it, and whether it shows what its brief asks (point 6).
  - **DEC-015 point 7, "Its findings,"** comes to say that they are of four kinds, a fault, a rule finding, a brief finding and a note, kept apart by what they cite, and that a fault is no judgement of design (point 6).
  - **DEC-015 point 7, "Nothing unseen reads as clean,"** comes to add that the report names the sizes it looked at, the brief it read or that the piece has none, and the rule sets it read (point 6).
  - **DEC-015 point 7, "Left to others,"** comes to say that the reviewer judges a piece against the rule sets' rules, and that this record decides the agents and their boundaries. It names the translator as [project-kit#2582](https://github.com/aleskalfas/project-kit/issues/2582)'s.
  - **DEC-001's Implications, "Left to later records or refinements,"** comes to name the agent that translates in place of the agents.
  - **The reviewer's agent file** comes to say what points 6 and 7 decide:
    - its description names the four kinds;
    - its body reads its rules only from the rule-set files, and reads the brief, its reasons last;
    - its faults are defined as point 6 defines them, and a doubt is a note;
    - it states the boundaries of point 7;
    - it drops "Whether a piece keeps to the rules of visual communication is not your question";
    - its reads gain this record and [visual-communication:DEC-029-piece-brief].
- **Read against this record, and left as they stand:**
  - DEC-001 point 1, since the design knowledge of point 8 is the agents' reading, not a third carrier of the capability's view beside its rules and its agents.
  - DEC-015 point 7's "Whose" and "Advice, for now", which the reviewer keeps.
  - DEC-002 point 9, since the designer's writes are a person's, and the commands' stay theirs.
  - DEC-006 point 2, since its reviewer of a picture with words drawn into it is this one, and its reviewer of a helper's undeclared read is whoever reviews the project's code.
  - DEC-007 point 3, since its owner judges a component's entry.
  - DEC-022 point 7, since the reviewer names each size the piece names.
- **This record rests on [visual-communication:DEC-029-piece-brief],** so that record is accepted first.
- **[project-kit#2583](https://github.com/aleskalfas/project-kit/issues/2583)** asked who judges a piece against the rules of visual communication (DEC-015 point 7). This record answers it, so that Feature keeps only which rules ship.
- **What it waits on.** The grant by install needs a refinement of the core's rule for write grants ([project-kit#2895](https://github.com/aleskalfas/project-kit/issues/2895)). By it, a capability names a default folder for a write-carrying category of its own, never inside what sync manages. Install and `pkit agents reconcile --write` write it into the overlay as the person's consent, over no value the project set. It lands before the designer is built.
- **A core shape for shipped knowledge bases** is decided in [project-kit#2894](https://github.com/aleskalfas/project-kit/issues/2894). The folder of design knowledge is its first case, and this record is read against that shape once it is decided.
- **Tasks filed under [project-kit#2584](https://github.com/aleskalfas/project-kit/issues/2584) once this record is accepted:**
  - **The folder of design knowledge of point 8,** its index and its topic files, with the reviewer's reading of it. It starts from these works, and may replace any with a better: Michael Alley, Barbara Minto, Ben Shneiderman, Nancy Duarte and Richard Mayer on the message; Cole Nussbaumer Knaflic on explaining and showing; Jock Mackinlay, Jacques Bertin, Lohse and others, and Yuri Engelhardt on form; Adam Wathan and Steve Schoger, Gestalt and Robin Williams on hierarchy; Tim Brown, Robert Bringhurst and Josef Müller-Brockmann on type and grid; Josef Albers, Cynthia Brewer and WCAG 1.4.1, 1.4.3 and 1.4.11 on colour; Colin Ware, Edward Tufte and Jakob Nielsen on diagrams and consistency.
  - **The designer agent,** authored with the skill that authors agents, with its overlay category and that category's default folder. It is built once [project-kit#2895](https://github.com/aleskalfas/project-kit/issues/2895) has landed. Its body starts from the design notes written for the showcase deck's redesign ([project-kit#2883](https://github.com/aleskalfas/project-kit/issues/2883)). The Task strips from them what is no knowledge: the numbers, which are a brand's values; the pass bar, which is a project's; and one project's audience and paths (COR-014).
  - **The check of the designer's grant** against the recorded location (point 5).
  - **The capability's pages,** where they describe the reviewer, and the skill that guides building a piece, where it hands work to the reviewer.
- **Left open:**
  - **How a part of a rule that only a drawing shows is judged** once a piece's files are artefacts. The rule-set reviewer owns every part no check enforces, sees a drawing only where a rule names one, and approves nothing it cannot judge (COR-057 points 1 and 3). So before a rule set of a project's own selects a file of a piece, the core says how such a part is judged, or the capability's rules keep it out of rules that bind on text ([project-kit#2416](https://github.com/aleskalfas/project-kit/issues/2416), [project-kit#2676](https://github.com/aleskalfas/project-kit/issues/2676)). From then on, any component that contributes the rule-set reviewer to a gate covers those files (COR-057 point 6). This record is revisited then.
  - a fixer of pieces, once a piece's facts carry anchors;
  - a required review of a piece's change ([project-kit#2676](https://github.com/aleskalfas/project-kit/issues/2676));
  - the translator ([project-kit#2582](https://github.com/aleskalfas/project-kit/issues/2582));
  - drawing another capability's visuals, through a contract (DEC-001 point 10);
  - how much the designer decides without asking, once the core decides a project's setting for it ([project-kit#2801](https://github.com/aleskalfas/project-kit/issues/2801), point 2).
