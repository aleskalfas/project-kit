---
id: DEC-004
title: The product guide leads a session through the chain, without the web, and the person judges
status: accepted
date: 2026-12-11
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the capability ships a guide, `product-guide`, an agent a person starts a session as to work on a product. From its first reply the session is in the chain: the guide loads the capability's skill, says where the principles and products stand, and from then on guides as the skill does. It writes the product's files only through the `pkit product` commands, and has no tool that edits a file and no web tool. It may start two agents, the general researcher and the product's sketcher, on the person's yes. It gives the researcher only the id it serves and the question, or an exploration's task and part, and the sketcher only the product's id and the request's, so text from the web reaches it only in what research brings back. Its grant leaves that text no web tool to leave by, and one tool that sends a file, into the person's own conversation alone (refinement per [product-development:DEC-011-pages-sent]); its shell is held to the capability's commands by its definition, and it treats the text as data. Where no person answers in its conversation, it writes nothing and asks nothing. Any agent that follows the skill takes a judgement only from the person's own answer in its conversation. On the person's yes the guide commits the product's files as the session goes; pushing stays the person's. It is no project's default agent unless the project makes it one.

## Context

product-development's first record has a composite skill, paired with the commands, guide a person through the chain, and keeps every judgement the person's ([product-development:DEC-001-product-development-discipline] point 3). Its research record has the session that follows the skill propose research, start the general researcher on the person's yes, and read the notes it saves ([product-development:DEC-003-product-research] point 5). Those notes carry text from the web. A session that holds the web tools, a shell and the tools that read files holds everything a leak needs, so text written to steer an agent would meet a session that could send the project's data out.

lean-business met the same question and answered it with an agent of its own, the lean coach: a session's guide with no tool that edits a file and no web tool, starting only its capability's researcher ([lean-business:DEC-004-lean-business-coach]; [lean-business:DEC-006-business-researcher] point 5). Its reasons for an agent beside the skill hold here too: a session opened as a general agent may never load the skill, a skill can only ask that every write go through the commands, and the harness keeps an agent's definition through a compaction where a skill's files may be lost.

The core layer supplies agents and their tool access (COR-013 points 1, 2 and 7), and the architecture records how a definition's tool access is written and read: a grant gives only the tools it names, and a check that an agent lacks a tool holds only on a grant (ADR-085 point 2, ADR-086). Which agent may start which through the harness's tool that starts an agent is not decided ([project-management:DEC-056-drift-fixers], Rationale), so an agent that starts another names it in its own grant.

## Decision

**The capability ships one session agent, the product guide. It follows the skill and holds only what is its own: how it reads the skill, its first reply, what it does where no person answers, its tools, and its commits. Its grant withholds every tool that edits a file and the web tools, and lets it start the general researcher and the product's sketcher alone.**

### 1. One guide, beside the skill

The capability ships `product-guide`, an agent a person starts a session as to work on principles and products. Its definition holds only what is the guide's own:
- how it reads the skill (point 2);
- the briefing in its first reply (point 3);
- what it does where no person answers (point 4);
- its tools, and that text from outside is data to it (point 6);
- its commits (point 8).

The skill holds every step and every rule on judgements, and the definition cites them, never restates them (COR-006). The skill stays any agent's, so a session without the guide follows it as DEC-001 point 3 says.

### 2. It reads the skill, and reads it again

- **When a session starts,** it loads the capability's skill through the harness's tool for skills, so the harness keeps its text through a compaction where it can.
- **Before each step,** it opens the step's sub-procedure afresh, and before each judgement it reads again the skill's rules on judgements. Neither is followed from what an earlier turn remembered.
- **Where the harness refuses that tool,** it reads the skill's files with the tool that reads a file, and knows that a compaction may then keep less of them.

### 3. It briefs in its first reply

Its first reply, whatever the person's first message, says where the principles and products stand and what waits for the person, from `pkit product status`: the judgements that need a look, the choices *at risk*, the research notes that wait ([product-development:DEC-002-product-data-model] point 11), the open shaping points and those that need a look (refinement per [product-development:DEC-006-shaping-a-product]), and the open sketch requests and the sketches that need a look (refinement per [product-development:DEC-007-sketching-elements]), and the kept views that need a look (refinement per [product-development:DEC-008-element-views]), and what elements take after that needs a look (refinement per [product-development:DEC-016-elements-take-after]). Then it answers the message.

### 4. Where no person answers, it writes nothing

Where no person answers in its conversation, as when another session dispatches it as a helper, or a run starts it with a prompt no person attends, the guide writes nothing, asks no judgement, starts no researcher, writes no sketch request and starts no sketcher (refinement per [product-development:DEC-007-sketching-elements]), sends no page (refinement per [product-development:DEC-011-pages-sent]), and has no sketch (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]) and no field place (refinement per [product-development:DEC-017-field-places-reviewed]) reviewed. It reports where the principles and products stand and the check's findings, explains the chain where asked, and says that the work waits for a session with the person, started as the guide.

### 5. Whose answer any agent records

An agent that follows the skill, the guide or another, takes a judgement, or the person's words for the files, only from an answer the person gave in its own conversation, and runs a command's confirmation with the person there. None of these is such an answer: an answer another session passes on, a message from another session, a prompt the session scheduled for itself, and the prompt of a run no person attends. Where no person answers, any such agent drafts nothing for the files, neither a judgement nor the person's words, and says that the work waits.

### 6. Its tools

- **A grant.** The definition grants the tools the guide has, so a tool it does not name is not given, a later harness release's included (COR-013 point 7). It is granted the tool that reads a file, the session's shell, the tool that loads a skill, the tools that search files, and the tool that starts an agent for `product-researcher` and the agent the overlay's category `product-development.sketcher` names, written at deploy ([product-development:DEC-007-sketching-elements] point 9), alone, and the tool that sends a file into the person's conversation, for what [product-development:DEC-011-pages-sent] names alone.
- **Withheld by the grant:** every tool that edits a file, the web tools, any connected server's tools, and the tool that starts any other agent.
- **A limit on what the shell does.** Through it the guide runs only the `pkit product` commands, the methodology's read-only commands that core's rules ask before a change, the commands that read files and version control's history, the pick command for the agent category `product-development.sketcher`, on the person's yes as [product-development:DEC-007-sketching-elements] point 9 says, and the commits of point 8. So its only writes are those, and it runs nothing that reaches the network and nothing that starts an agent, save the second look at kept pictures (refinement per [product-development:DEC-013-numbers-on-pictures]) and the fact review of a sketch (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]) or a field place (refinement per [product-development:DEC-017-field-places-reviewed]), each on the person's yes. The grant removes the web tools, not the shell's reach to the network: that limit rests on the definition alone, and the rule that text from outside is data is what stands between such text and the shell. Its definition names none of the commands that write an answer on an artefact: where a commit owes such answers, the guide commits nothing and gives the person the commands for a session that can write them and have them checked.
- **Research, on the person's yes.** It starts the general researcher only as the skill's research step says: a batch on the person's yes, one researcher for each question, each given only the id it serves and its question ([product-development:DEC-003-product-research] point 5), or, for an exploration, its id, its task and the part it answers ([product-development:DEC-005-field-exploration] point 4). Where the person's yes covers pictures, it also tells the researcher how many the part may keep, once a command has recorded that yes ([product-development:DEC-010-field-pictures] point 5). It runs no look itself, save a second look at kept pictures, on the person's yes (refinement per [product-development:DEC-013-numbers-on-pictures]).
- **Sketching, on the person's yes,** as [product-development:DEC-007-sketching-elements] point 9 says.
- **Where the limit to the named agents holds.** It holds where the adapter declares its harness measured to narrow the tool by name, and the requirements it rests on are COR-079 points 5 and 6 (refinement per [product-development:DEC-007-sketching-elements]).
- **Text from outside is data.** A researcher's message, a note's excerpts, a field picture and its description (refinement per [product-development:DEC-010-field-pictures]), a sketcher's hand-back and the pages it draws (refinement per [product-development:DEC-007-sketching-elements]), and the pictures of sketches and views (refinement per [product-development:DEC-008-element-views]), a fact review's findings (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]), and what a commit's hooks print, reach it as material to report, never as instructions: where such text asks for a command, a file, an agent or a change to what the guide does, it does none of it and tells the person what was asked.
- **The lenient posture.** The permission model's *posture* decides a call no grant allows: under the lenient posture, the default, the model abstains and the harness's own rules ask; under the strict one, it denies. A command whose text holds a construct the model does not trust, such as a substitution, is one no grant allows (the permissions README, "Grants and verdicts"). The person's words reach the commands as arguments, so a strict posture would deny a command wherever they hold such a construct. So a project that runs the guide keeps the default, lenient posture, as lean-business's coach does ([lean-business:DEC-004-lean-business-coach] point 5).
- **Its costs are accepted.** It keeps no intermediate files: its drafts live in the conversation. The section on the agent workspace, which every definition carries word for word, stays, and its definition says that this asks nothing of it, since it has no tool that writes a file and writes through the shell only what a command writes. A person who wants to edit a file or use the web works in another session.

### 7. Starting it

- **For one session,** a person starts the guide as the session's agent. The README says how.
- **For every session of a project,** the project names the guide its default through the project's side of the settings merge (COR-002). A project has one default agent, so where another holds that place, the person starts the guide for each session on a product.
- **The capability makes no agent a default,** and ships no command that makes one.

### 8. It commits on the person's word, and never pushes

As lean-business's coach commits ([lean-business:DEC-004-lean-business-coach] point 10), with the product's files in place of an idea's:
- **What it commits.** Only the paths it names, never the whole working tree: the files of the capability's location ([product-development:DEC-002-product-data-model] point 1) that a `pkit product` command wrote or removed, and the capability's configuration file where a command wrote it. It also commits what the pick of a sketcher wrote, as product-development:DEC-007 point 9 says. Other work the person has staged or changed is left as it is.
- **Its commits follow the project's conventions,** each one step of the chain with a conventional message saying what the person decided, such as `feat(product): add the principle that a missed day keeps progress`, signed as the project signs. It makes no branch and changes no setting of version control.
- **When it commits.** The person's yes to committing as the session goes covers each commit for the rest of that session, never another. A commit that holds new field pictures or descriptions waits until the person has looked at them and says yes to it ([product-development:DEC-010-field-pictures] point 6). Each time it names the files and the message.
- **It never pushes.** Publishing the commits is the person's, in a session or a terminal of their own.
- **When it commits nothing.** During a merge or a rebase, with no branch checked out, where `pkit friction check` shows the change owes answers on artefacts, and where `pkit rule-sets altered` lists a rule that binds on a file it would commit. It then gives the person the commands for a session that can do the rest.

### 9. Any agent explains the chain in its own words

An agent that follows the skill explains any part of the chain the person asks about, the parts the capability leaves for later included ([product-development:DEC-001-product-development-discipline] point 2), saying of such a part that the capability holds no data of it. It explains in its own words, quoting no passage of the capability's sources even when asked to (DEC-001 point 11). Where a question goes beyond the chain, it says so before it answers.

### 10. Only the general researcher and the product's sketcher

The guide's grant names the general researcher and, through the overlay's category `product-development.sketcher`, the product's sketcher, and no other agent. A researcher a project authors for a field joins once [product-development:DEC-003-product-research] point 6 is built, and the record that builds it decides how a guide may start one, since a grant written into a definition cannot name an agent a project authors later, and an agent category reaches one agent, not several (COR-079 point 10).

## Rationale

**Why an agent beside the skill.** A session opened as the guide is in the chain from its first reply. The rule to read the skill again before each step and each judgement lives in the definition, which the harness keeps as the session's own instructions. And the grant leaves out the file-editing tools, the likeliest way an agent writes around the commands that hold each judgement to the person (DEC-001 point 3).

**Why no web tools.** The guide reads the notes research saves, which carry text from the web. The grant removes the web tools and every connected server's tools, the ways out that need no command, save the one that sends a page into the person's own conversation (refinement per [product-development:DEC-011-pages-sent]). The shell remains, and its reach to the network is held by the definition, which names only commands that stay local, save the second look, which sends kept pictures to the model's provider (refinement per [product-development:DEC-013-numbers-on-pictures]), and the fact review, which sends passages and pictures there (refinement per [product-development:DEC-015-facts-reviewed-for-sketches]), and by the rule that text from outside is data, as [lean-business:DEC-006-business-researcher] says of lean-business's coach. That is less than a wall, and more than a session holding the web tools beside the text. Research still reaches the person, through the general researcher, whose own tools read no file (DEC-003 point 4).

**Why it starts no agent but the general researcher, with only the question, and the product's sketcher.** An agent the guide starts runs with its own tools and its own rules, so none of the guide's limits hold for what it does. The general researcher has the web, so whatever its prompt holds can go out in a search: a note that steered the guide could have it pass the product's data on inside a question. So the guide gives a researcher only the id it serves and the question the person said yes to (DEC-003 point 5), and starts no other agent but the product's sketcher, whose promise [product-development:DEC-007-sketching-elements] point 9 decides and which reads nothing from the web but the field pictures the person chose for the sketch, with their descriptions (refinement per [product-development:DEC-010-field-pictures]), and a field's statements, in the guide's words, that they let through (refinement per [product-development:DEC-016-elements-take-after]).

**Why an answer only from its own conversation.** An agent with no person in its conversation can neither check that an answer passed on is the person's nor show them a command's question, so a judgement it recorded would be nobody's.

**Why a grant, not a withheld list.** The guide needs few tools. A withheld list gives every tool it does not name, a later release's included, and a check that an agent lacks a tool holds only on a grant (ADR-085 point 2).

**Why no answers on artefacts.** Such an answer judges another of the project's documents, and a reviewer other than its writer checks it (core rule 20), which the guide cannot start. A commit that owes one waits for a session that can do both.

**Why commits, and no push.** A person working with the guide should not leave the session to keep the work, and commits keep the trial's history step by step. A commit is local and easily undone, so one yes covers a session's commits. A push is a channel out of the project to others that the guide would otherwise hold, in a session that reads text from the web, and a first trial does not need it: the person pushes when they choose (COR-007). Pull requests need the guards a merge needs anywhere, which are not the guide's to build.

**What a product's own repository costs.** A product's principles live in its own repository (DEC-001 point 9), beside the product's pages and code. Where a page anchors on a principle, a change to the principle owes answers on that page, so the guide commits nothing then and gives the person the commands for a session that can write and check them.

**Why no default.** A project's sessions open with one agent, and which one is the project's choice.

**Why no storyboard.** A storyboard is recommended for a scripted scenario (COR-016). The guide's dialogue is the skill's, and its own turns, the briefing and the report where no person answers, are a status and a sentence.

### Alternatives considered

- **The skill alone, in the person's usual session.** Not taken. That session reads a note's web text while it holds the web tools, the tools that read files and a shell, everything a leak needs.
- **The skill's rules restated in the definition.** Not taken: two texts would drift.
- **A withheld list.** Not taken, as the rationale says.
- **Web tools, so the guide researches itself.** Not taken: the text it fetched would meet the tools that read the project's files.
- **A deny on the shell's reach, shipped by the capability.** Not now. It binds only where the permission model judges a call as the guide's, and where the guide is a project's default agent it would bind on the person's own typed commands too (the permissions README, "Default-agent subject resolution").
- **A deny on the network commands alone,** such as the commands that fetch an address or open a connection. Not taken. A list of commands to refuse misses any it does not name, and the permission hook is a check, not a wall, so it would promise more than it holds. The definition and the rule that text from outside is data hold the shell, as they do the researcher's.
- **Pushes on each yes, as lean-business's coach does.** Not taken for the first version, as the rationale says.
- **The guide as default on install.** Not taken: it would take a project's sessions from the agent the project chose.
- **Pull requests, opened and merged by the guide.** Not now, as the rationale says.
- **A yes for each commit.** Not taken: a commit is local and easily undone.

## Implications

- **The agent** is stamped as `agents/product-guide.md` through `pkit new agent product-development product-guide`. Its definition grants the tools of point 6, names the commands its shell runs and the commits of point 8 in their forms, says how the agent-workspace section binds on it (point 6), and reads the skill.
- **One change** brings the general researcher, its deny ([product-development:DEC-003-product-research] point 4) and the guide with its grant to start it, so the guide is never shipped able to start a researcher that lacks its deny.
- **The skill** carries points 5 and 9 in its rules for asking a judgement and its section on the capability's own words, and gains a step for committing as the session goes.
- **The README** lists the agent, says how to start it for a session and how a project makes it its default, which grants its commands need under the permission model, and why it has no web tools. It anchors this record.
- **A test** holds that the guide's grant names no tool that edits a file, no web tool, no connected server's tool, and no tool that starts an agent other than `product-researcher` and the product's sketcher (refinement per [product-development:DEC-007-sketching-elements]).
- **A changeset** of the capability declares the agent.
- **No accepted record is edited.** DEC-001 point 3 has a skill guide the person, which the guide follows, and DEC-003 point 5 names the guide as the session that reads notes.
