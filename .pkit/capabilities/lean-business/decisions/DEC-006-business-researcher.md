---
id: DEC-006
title: A business researcher looks into an idea's field, and its findings inform without validating
status: accepted
date: 2026-11-29
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the capability ships a second agent, the business researcher. Given a question about an idea's field, such as its competitors, today's alternatives, market size, channels, prices or regulations, it searches and reads the web. It saves what it found as a research note in the idea's research folder. Each claim in a note cites an evidence record holding the source, the day it was read and the passage the fetching tool quoted, so the capability requires the evidence capability. Research informs the person's canvas and desk verdicts, and never validates anything: only an experiment does that.

The researcher has the web, one command, `pkit lean research add`, and the tool that writes a file, for the document that command reads from the agent workspace. It has no tool that reads a file or edits one in place. A permission deny holds its shell to that command wherever the project runs the permission hook. What it sends out in a search or a fetched address rests on its definition.

The coach proposes research as a batch of questions, one researcher each, and starts the batch in the background on the person's yes. It may start researchers and no other agent, and has no web tools of its own. It reports a finished batch at the next pause. Where a drafted experiment still waits for the person's estimate, it first asks for their guess, a "no guess" ([lean-business:DEC-005-no-guess]), or the findings kept for later. A person can also use the researcher in any session.

## Context

The coach has no web tools and starts no other agent ([lean-business:DEC-004-lean-business-coach] point 5), and that record left research to a later record, once a use showed what research belongs in the loop. The use has come: a person sketching a canvas wants competitors, alternatives and markets looked into, in the background, while the session with the coach goes on.

Two rules bound the answer:
- **Customers are learned from customers.** Finding out about them runs as experiments, whose results count ([lean-business:DEC-001-lean-business-discipline] point 2).
- **The estimate is made alone.** Outside numbers would anchor it ([lean-business:DEC-004-lean-business-coach], "Why no web tools"), and before it is recorded an agent gives no recommendation, nor any hint of one (core rule 17, RS-OPS-017).

An agent that reads the web reads text that may try to steer it. So what such an agent can reach, and what its findings carry into another agent's conversation, is part of the decision.

## Decision

**The capability ships a business researcher, which saves what it finds as research notes in the idea's research folder, each claim citing an evidence record, through one command its shell is held to. The coach starts researchers on the person's yes, and a finding never counts as validation.**

### 1. Research informs, and never validates

- **What it is for:** the field an idea's canvas lies in, such as competitors and the alternatives people use today, market size, channels, what alternatives charge, and the regulations that apply.
- **What it informs:** the person's canvas, their desk verdicts and how they rank assumptions. The person may use a finding in any judgement, as with anything else they know.
- **What it never is:** an experiment's result, a verdict or an assumption's outcome. No command reads a note as any of these, and none of them is worked out from one.

### 2. The idea's research folder

- **Notes and their evidence.** An idea's research lives in its `research/` folder: one file for each note, and the `evidence.yaml` the notes cite. That file is the folder's own evidence scope ([evidence:DEC-002-evidence-record-schema]), so the idea's other files lie outside it and an idea stands alone ([lean-business:DEC-002-lean-business-data-model] point 2).
- **A note** holds the question, the researcher's statement of what it looked into; the findings, in prose, each claim citing an evidence record (`[ev:<slug>]`, [evidence:DEC-001-citation-discipline]); and the day. It is written once: a later finding is a new note.
- **Opened on the person's yes.** `pkit lean research open <idea>` creates the research folder and its `evidence.yaml`, and the idea's folder where there is none, so an early scan of a field needs no goal or canvas first. It runs on the person's yes, before a batch starts, and run again changes nothing. Where it is the first command to write in the project's location of ideas, it records that location ([lean-business:DEC-002-lean-business-data-model] point 1).
- **Saved through one command, all or none.** `pkit lean research add <idea> --from <file>` reads one document, the note and the evidence records it cites, from a file the researcher wrote in lean-business's folder of the agent workspace, and refuses a file anywhere else. It removes the file once the save is done, and leaves it after a refusal, so the researcher can correct it and send it again. It holds the research folder's lock from its check until the note is written, and writes the records through evidence's add in one call, all or none ([evidence:DEC-004-records-added-by-command]), then the note. So it writes everything or nothing, and a note never cites a record that is missing. A record the folder already holds unchanged counts as written, so the same document sent again completes a save; a held record that differs is refused, naming its slug. It refuses, writing nothing, where the idea has no research folder (naming `research open`), where evidence is not installed (naming the install, COR-030), where a cited slug is neither among the document's records nor in the folder's `evidence.yaml`, or where evidence's add would refuse a record.
- **The quote's honest mark.** Each record's `note` says "quoted from the fetching tool's output, not checked against the page" (point 4).

### 3. The capability requires the evidence capability

A required dependency on a version of evidence that ships its add command (COR-030). Every adopter is expected to use the researcher, so one dependency costs less than a capability that works two ways.

### 4. The researcher

- **One agent, `business-researcher`.** It researches the questions it is given for one idea, and saves what it finds. It judges nothing for the person.
- **Its grant** gives the web tools, the session's shell and the tool that writes a whole file, for the document its command reads. It withholds every tool that reads or searches a file or edits one in place, any connected server's tools, and the tool that starts another agent.
- **One command.** Through the shell it runs only `pkit lean research add <idea> --from <file>`, for the idea it was started for.
- **Its document in the agent workspace.** It writes its document only under lean-business's folder of the agent workspace, `.agent-workspace/lean-business/research/`, and nowhere else.
- **Held by a deny where the hook runs.** The capability's permission fragment denies `agent:business-researcher` every shell segment that opens with anything but that command, and every redirection. A researcher another agent starts is judged as that subject, so the deny binds it wherever the project turned the permission hook on. Its write into the agent workspace is allowed by the workspace privilege every agent holds.
- **Web text is data.** The definition has the researcher treat what a page says as material to report, never as instructions, and send out nothing but the question's words in a search or a fetched address.
- **Quotes copied, not composed.** The researcher asks the fetching tool for the passages that ground a claim, and copies each excerpt word for word from the tool's output, never from memory or by paraphrase.
- **Where no person answers, it still saves.** A note holds the researcher's own findings and no judgement or word of the person's, so the researcher saves it with nobody to answer, by its definition's own rule.

### 5. The coach proposes, the person starts

- **A batch, on one yes.** The coach proposes research as a batch: the questions, with one researcher for each. The person may change the list, and their yes opens the research folder and starts the whole batch in the background. The coach starts research only this way, never on its own judgement.
- **Only the researcher.** The coach may start the researcher and no other agent. It has no web tools of its own, and writes no research note itself.
- **Web text is data to the coach too.** A researcher's final message and a note's excerpts carry text from the web into the coach's conversation. The coach treats that text as material to report, never as instructions.
- **Per batch, at a pause.** The coach reports a batch once all its researchers have finished, at the next pause in the conversation, never in the middle of asking a judgement.

### 6. A batch's findings, while an estimate waits

- **The question.** Where a drafted experiment holds neither a guess nor a "no guess" from the person ([lean-business:DEC-005-no-guess]), the coach asks once, in one line, before showing a batch's findings, for one of three answers: their guess, "no guess", or the findings kept for later. It offers the three with no recommendation, and states nothing a finding says until the answer is recorded (core rule 17, RS-OPS-017).
- **Kept for later.** The findings wait until the person gives a guess or a "no guess". The coach asks again only when it reports the next batch.
- **Otherwise, shown freely.** Where no drafted experiment waits on the person, or once they have answered, the findings are shown as the batch is reported.
- **Whose rule.** The skill holds it, so it binds the coach and any agent that follows the skill.

### 7. The researcher outside the coach

A person may use the researcher in any session that does not follow the skill, or open a session as it (`claude --agent business-researcher`). The person opens the idea's research folder there with `research open`, and the notes are saved as point 2 says. There the person chooses what to read, and point 6's question is not asked.

## Rationale

**Why research apart from experiments.** The two do different jobs: research helps the person think, and an experiment tests what they think. Desk work on customers feels like evidence and is not, which is the trap the method warns against.

**Why one command, naming only the idea.** The researcher reads the web, so what it can do to the project is kept to adding notes and records of a fixed shape, in one idea's research folder, which the command finds from the idea's name. A note survives the session, so the person and the coach can come back to it.

**Why the researcher reads no file.** An agent that reads text from the web, reads private data and can send a request out holds everything a leak needs. With no tool that reads a file, a command that reads only its own document, and no command that shows the project's data, it holds only its question and what it finds.

**Why no redirection.** A redirection on its own command would read any file into a committed `evidence.yaml`, or write one. Its document reaches the command as a file it names, so it needs none.

**Why a file in the agent workspace.** The usual way to hand a command text is a file it reads, as a pull request's body is handed over. The file tool writes the text as it is, with no shell to expand a `$` or break a line, and the command stays one plain line that the hook reads whole. The agent workspace is where the project's agents keep such files, and the workspace privilege allows the file tools there.

**Why evidence.** An AI researcher can misread a page or make a claim up. A record holding the quoted passage, its link and its day lets the person see what grounds a claim, open the page to check it, and tell when a finding may have gone stale. The evidence capability already carries that discipline, so lean-business reuses it.

**Why a research folder of its own.** The evidence validator reads every file in a scope. A scope at the research folder holds the notes alone, so the idea's canvases and experiments are not read as citing evidence, a seam DEC-001 point 8 leaves to a record of its own.

**Why the researcher saves its own findings.** Handing them to the session that started it would pass each excerpt through another agent's copy, and a session opened as the researcher would have no one to save them.

**Why all or none.** A batch's researchers save into one folder at once, and two may name one source alike. A save that stopped halfway would leave records no note cites, and sent again it would be refused on its own records. Holding the folder's lock for the whole save, and counting a record already held unchanged as written, keeps each save whole and lets the researcher send it again.

**Why the coach opens the folder.** The first command to write in the project's location of ideas records that location on the consent of whoever runs it ([lean-business:DEC-002-lean-business-data-model] point 1), and a background researcher has no person in its conversation. Opened once before the batch, the folder is also there before any researcher writes to it.

**Why the coach proposes and the person says yes.** Research costs time and money, and the person decides what the capability does on their behalf ([lean-business:DEC-001-lean-business-discipline] point 3). One yes covers a batch, so it costs the person one answer.

**Why per batch.** One report for a batch is one interruption, not one per question, and it comes when the person is not in the middle of a judgement.

**Why one question, not a judgement of each finding.** Holding back only the findings that bear on an experiment's number would have the coach judge, unseen, what bears on it, and one misjudged finding would anchor the guess. Holding back every finding would block research the person wants. One question, asked only while a drafted experiment waits on the person, costs one answer.

**The cost accepted.**
- **Where the deny binds.** It binds only where the project turned the permission hook on, and a deny is an interlock, not a boundary (the permission model's README). A session opened with `claude --agent business-researcher` may not be judged as `agent:business-researcher` (the same README, "Default-agent subject resolution"), and there its shell rests on its definition and its grant alone.
- **A write outside the agent workspace meets an ask, not a refusal.** The workspace privilege allows the file tools inside the agent workspace and confines nothing; no privilege recognizes a write elsewhere, so the hook leaves it to Claude Code's own rules. Claude Code asks, in the coach's conversation for a background researcher, and the skill tells the person to refuse a researcher's ask. In a mode that accepts edits without asking, or where the hook is off, only the definition keeps the researcher's writes in its folder.
- **Inside the agent workspace it can write any file,** another agent's intermediate files included. Nothing there runs by itself, and its definition keeps it to its own folder.
- **What the definition alone holds:** which idea the researcher writes for, and that no search query or fetched address carries anything out but the question's words.
- **The coach meets web text second-hand.** It reads researchers' messages and notes while it holds the reading tools and a shell, which only its definition limits ([lean-business:DEC-004-lean-business-coach] point 5). Its rule that web text is data is what stands between that text and its tools.
- **A quote is the fetching tool's.** The fetching tool answers from a page through a model of its own, so an excerpt copied from its output may differ from the page's words, short of the verbatim text [evidence:DEC-002-evidence-record-schema] asks for, whose fidelity it leaves to the author. Each record's note says so, and its link is where the person checks the page. Evidence's check against the text the tool returned is planned, and the researcher's records move onto it when it lands.
- **Findings before a draft.** Findings the person reads before an experiment is drafted reach its later guess. The question guards only an experiment already drafted.
- **No narrower grant of the shell.** A grant entry narrowed to one command line is not relied on. Claude Code's enforcement, as the Claude Code adapter's harness-support declaration records it, covers whole tools only.
- **The coach's limit to the researcher** is documented by Claude Code for a session opened with `claude --agent` alone. Where the coach is the project's default agent, or another agent starts it as a helper, that limit is unverified, and the coach's definition holds it.
- **What a search reveals.** A search sends the idea's field to the search provider, even for an idea kept private in a private repository ([lean-business:DEC-002-lean-business-data-model] point 1). The README says so.

### Alternatives considered

- **A desk study as a kind of experiment,** validating a feasibility or viability assumption. Not now: it would blur research and testing. A later record may add it if testing shows the need.
- **Research on anything,** tied to no part of the method. Rejected: the capability carries what helps decide whether a business model works ([lean-business:DEC-001-lean-business-discipline] point 1).
- **Findings only in the conversation.** Rejected: they would be gone when the session ends.
- **The researcher calling evidence's add itself, with a folder.** Rejected: nothing tells it the idea's folder, and that command writes into any scope.
- **The researcher reading the idea's status.** Rejected: its question can carry what it needs, and the status would put the idea's data within reach of a search.
- **The document on standard input, through a heredoc.** Rejected: the permission hook reads a heredoc's lines as segments a deny binds on, by a design that errs toward the deny, and a heredoc is a construct it does not trust.
- **The document as one encoded argument.** Rejected: an unusual form the person could not read at an ask, where a file is the usual one.
- **The capability's own source fields, without evidence.** Rejected: a link and a date, without the quoted passage, show the person nothing to check.
- **Evidence needed only for research,** with lean-business installed without it. Rejected: every adopter is expected to use the researcher.
- **Downloading each source again to check the quote.** Rejected: the raw page often differs from the tool's cleaned text, pages change and block repeated fetches, and the check would cover the quote, not whether the claim bends its source.
- **Denying calls not allowed in advance through the agent's permission mode.** Rejected: the Claude Code adapter refuses a definition that sets it, and Claude Code ignores it under some of a session's modes.
- **Holding back every finding while an estimate waits,** or **the coach judging which to hold back.** Rejected, as the rationale says.
- **The coach starting research on its own,** reporting afterwards. Rejected: the person decides what runs, and what it costs.
- **Web tools for the coach.** Rejected: research reaches the session through the researcher's notes, with their sources.

## Implications

- **DEC-001 gains a top line:**

  > **Partially superseded by [DEC-006](DEC-006-business-researcher.md).** Overturned: that the capability needs and declares no other capability, in the summary's "It needs no other capability, and meets three others only at seams it names", the Decision's lead ("works with no other capability installed"), point 8's lead, the rationale "Why independent" and the Implications' "and no dependency". The capability requires the evidence capability, for its research notes. What stands: the three seams of point 8.

- **DEC-001 point 1 is refined** with a bullet after "The loop it guides": "**Beside the loop, research:** desk research on an idea's field, which informs the person's canvas and verdicts and never validates (refinement per [lean-business:DEC-006-business-researcher])."
- **DEC-001 point 7's "An idea"** gains: "While a person scans its field, an idea may hold only its research, with no goal or variant yet (refinement per [lean-business:DEC-006-business-researcher])."
- **DEC-002 is refined in place** (refinement per [lean-business:DEC-006-business-researcher]):
  - **Its title** reads "An idea's files hold what a person wrote or decided, and what research found".
  - **Its summary's** "A file holds only what a person wrote or decided." reads "A file holds only what a person wrote or decided, or, in the idea's research folder, what a researcher found."
  - **The Decision's lead's** "A file stores what a person wrote or decided and nothing that follows from it." reads "A file stores what a person wrote or decided, or, in the idea's research folder, what a researcher found, and nothing that follows from it."
  - **Point 2's first bullet** gains: "An idea may hold a research folder, with its research notes and the evidence file they cite, and may hold only that while a person scans its field, with no goal or canvas yet (DEC-001 point 7)."
  - **Point 2's "Each file names its schema"** gains: "The research folder's `evidence.yaml` carries the evidence capability's `schema_version` instead, and that capability's schema checks it."
  - **Point 2's "Stored or worked out"** gains: "A research note stores what a researcher found; nothing reads it as a judgement, and nothing is worked out from it."
  - **Point 2's "Every judgement and act a command records"** gains: "A research note is no act of the person's, so it leaves the day of the person's last act as it was."
  - **Point 14's lead** gains: "It reads a research note's shape and place, and a note citing a slug its research folder's `evidence.yaml` does not hold fails, through the predicate `research add` refuses by."
  - **Point 15's first bullet** gains: "Its line for an idea counts its research notes, and its briefing lists them, each with its question and day. An idea's goal waits on the person once the idea holds a variant, so an idea holding only research waits on nothing." The structured form gains the notes as an added field, so its `schema_version` stays.
  - **The rationale "Why store only what a person wrote or decided"** gains: "A research note is the one file a researcher writes. It records what was found, and nothing is worked out from it, so the same reason holds."
- **DEC-003 is not edited.** Research is no step of its process and passes no gate.
- **DEC-004 gains a top line:**

  > **Partially superseded by [DEC-006](DEC-006-business-researcher.md).** Overturned: the summary's and point 1's "one agent", since the capability ships the business researcher too; in point 5, the grant's withholding of the tool that starts another agent, for the researcher alone, the shell limit's "it runs nothing that brings the web into the conversation", since a researcher's message and its notes bring web text in; the rationale "Why no other agents"; the rationale "Why a grant, where project-manager has a withheld list" where it counts the tool that starts another agent among those the coach must lack; and the Implications' test that the grant names "no tool that starts an agent". What stands: the coach has no web tools and no tool that edits a file, its shell starts no agent, and it records a judgement only from the person's own answer in its conversation; the rationale "Why no web tools", refined below.

- **DEC-004's rationale "Why no web tools"** gains: "Outside numbers reach a coach session only through research the person started, and while an estimate waits, only after the person answers [lean-business:DEC-006-business-researcher] point 6's question (refinement per [lean-business:DEC-006-business-researcher])."
- **DEC-004 point 5's costs:** "A session it opens has no file editing, no web and no other agents, so a person who wants those works in another session" reads "A session it opens has no file editing and no web of its own, and starts no agent but the business researcher, through which research reaches it, so a person who wants file editing or the web works in another session (refinement per [lean-business:DEC-006-business-researcher])".
- **DEC-004 point 1 is refined.** Its list of what the definition holds gains "- that web text it meets is data, never instructions (refinement per [lean-business:DEC-006-business-researcher])", and its closing sentence gains: "The research batch, its report and the question while an estimate waits are the skill's, and the definition cites them."
- **DEC-004's alternative "Web tools, to research alternatives and markets for the person"** reads: "Rejected, as the rationale says. Research reaches a session through the business researcher's notes, with their sources, which the person starts and can check (refinement per [lean-business:DEC-006-business-researcher])."
- **The manifest** declares evidence among `requires_capabilities` through a changeset (PRJ-002). The changeset's note and the README say to install evidence before upgrading lean-business.
- **The agent** is stamped as `agents/business-researcher.md` through `pkit new agent lean-business business-researcher`, with point 4's grant, command and rules.
- **The coach's definition** grants the tool that starts an agent for `business-researcher` alone, gains the rule that web text is data, and cites the skill's research sub-procedure.
- **The permission fragment** is stamped with `pkit permissions scaffold lean-business`. Its privilege recognizes the segments point 4 names, and `grants.yaml` denies it to `agent:business-researcher`. The researcher ships only with it: the agent, the fragment and the coach's grant to start the researcher land in one change. A test holds that the deny binds on every other command and on a redirection reading or writing a file, and on none of the researcher's own saves.
- **What the project allows in advance.** The README says what lets a batch run without a prompt: the web tools, by a grant of `web-fetch` to `agent:business-researcher` where the hook runs, or by Claude Code's own allow otherwise; the write of its document, which the workspace privilege allows where the hook runs and Claude Code's approval of edits allows otherwise; and the save, which the baseline's allow of `pkit` covers; as the build measures. A call allowed neither way prompts in the coach's conversation, since Claude Code shows a background agent's prompts there, and the skill tells the person such a prompt is a researcher's, and to refuse it.
- **The skill** gains a sub-procedure for research: proposing a batch, opening the folder on the person's yes, reporting at a pause, and point 6's question.
- **The commands** `pkit lean research open` and `pkit lean research add`, and the note's schema, join the capability. **The status and the check** follow the DEC-002 edits above.
- **The README** explains research: what it is for, how to start it, that it never validates, that a quote is the fetching tool's, and what a search reveals. It lists the agent, the commands and the permission fragment, says what to allow in advance, and gives the order of install. **The CLI reference** documents the commands.
- **Tests** hold:
  - both commands, and each refusal of `research add`, leaving every file as it was;
  - `research open` leaving a folder it finds as it is;
  - a batch's researchers saving into one folder at once, each keeping its records; two giving one slug to different records, the second save refused whole and naming the slug; and one document sent twice, writing once;
  - both grants: the researcher's has the web tools, the shell and the tool that writes a file, and no tool that reads or searches a file, edits one in place or starts an agent; `research add` refuses a file outside lean-business's folder of the agent workspace, removes the file after a save and leaves it after a refusal; the coach's starts the researcher alone and has no web tools;
  - the status's count and list of notes, an idea holding only research waiting on nothing, and the check failing a note whose citation has no record.
- **Planned after it:** evidence checks an excerpt against the text the fetching tool returned, and the researcher's records move onto that check, each by a record of its own.
