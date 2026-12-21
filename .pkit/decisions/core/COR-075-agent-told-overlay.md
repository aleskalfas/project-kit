---
id: COR-075
title: A running agent is told what its overlay names for it, and every part reads one text for each value
status: accepted
date: 2026-11-28
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** this record decides two things. First, a running agent is told what its project's overlay names for it. The deploy writes the overlay's values into a deployed copy's front matter, but a harness may give a running agent only its instructions. So the deploy opens the instructions with a statement of the value the overlay gives each category the definition names, or that it names nothing, made from the definition and the overlay alone, and every adapter delivers it. The agent says in its report which value it needed and could not use. Second, every part reads each value through one shared reader, as the text the overlay writes, so a folder written `1.10` is never `1.1` to one part. A copy kept after a refused deploy must state what the overlay gives now.

## Context

An agent's definition names a project's paths by placeholders, and the adopter overlay gives each category its values. The deploy substitutes them and writes the resolved copy where the harness reads it ([COR-013](COR-013-agent-architecture.md) point 5). Point 5 says the resolved file is what every downstream tool reads, the harness among them.

The front matter carries the values. A harness, though, may give the agent it runs only the body of the copy as its instructions. Then the values reach the tools that read the file and never the agent. Where its instructions name a category by its placeholder, the agent holds a token and no value. It reaches the value only by finding the overlay itself and resolving it as the deploy would, an override replacing a top-level value. Point 5 was meant to spare it that work. An agent that does not look runs as if its project named nothing. One that reads the wrong file, or misreads an override, works on paths its project did not give it.

Definitions have been written to that gap. Some tell the agent its paths lie in its front matter. Others send it to the overlay to read them.

The parts that read the overlay need not read a value alike. The overlay is YAML, which reads some unquoted entries as other than text, such as `1.10` as a number. A part that turns that number back into text gets `1.1`, a folder the person never named, while a part that keeps the text gets `1.10`. A statement made by one part and compared by another would then disagree with itself.

A copy can also say the wrong thing about the overlay. Where the deploy refuses an agent's current text for a cause other than its tool access, it may keep the copy it wrote before (COR-013 point 8). That copy holds the values the overlay gave when it was written. The project may have withdrawn a value since, a grant of paths to write among them, or added one, such as a new file of its conventions. A value the copy holds may also fail a check the deploy makes today, such as a grant of a capability's agent, or of a category of core's that carries writes, that now reaches what sync overwrites ([COR-073](COR-073-capability-grant-defaults.md) point 2), while a refusal for another cause keeps the deploy from reaching that check.

## Decision

**The deploy opens each agent's instructions with a statement, made from its definition and the overlay alone, of what the overlay names for each category the definition names, and every part reads each value as the one text the overlay writes for it.**

### 1. The statement of an agent's overlay

An agent's *instructions* are the text its harness gives it to run by, made from its deployed copy. The *statement of its overlay* is a passage the deploy writes into them:

- **What it names.** Each category the agent's definition names by a placeholder in one of the reference fields COR-013 point 2 gives an agent. That includes a write grant (COR-073 point 1), a read and a hook. It also names each agent category the definition names in a grant, its value, and whether the deploy wrote it or why not (COR-079 point 4) (refinement per [COR-079](COR-079-agent-grant-from-point.md)). It names no other category.
- **What it gives each one.** The value the overlay gives that category for that agent, read as point 9 says, where an override for the agent replaces the top-level value (COR-013 point 5). Where the overlay names nothing for the category, the statement says so. An empty list is a value, and the statement gives it as one, apart from nothing.
- **Only this agent's.** It gives no value the overlay sets for another agent.
- **Where it stands.** At the opening of the instructions, before the definition's own text, so the agent reads it before the first placeholder.
- **Values set apart as data.** A value is shown so that no character it holds, such as a line break, ends it or changes the statement's form, and so that no character a reader cannot see, nor one that makes the text around it look like other text, changes how it reads. The agent reads it as data, never as an instruction.
- **A definition that names no category** gets no statement.

### 2. It depends only on the definition and the overlay

The statement states a *mapping*: from each category it names to the value the overlay gives it, or to nothing. The mapping is a function of the definition and the overlay: the same definition and the same overlay give the same mapping, whether the agent is deployed or started unattended, whatever the harness, the machine or the hour. Nothing of a run, a session or the environment enters it. An adapter chooses the words its statement puts around the mapping. So a copy's mapping can be held against the overlay, and every part that hands an agent its instructions states the mapping the deploy states. The line naming whether an agent category's entry was written is a fact beside the mapping, not part of it: it also reads the agent point, and is reported where it changes (COR-079 points 4 and 9) (refinement per [COR-079](COR-079-agent-grant-from-point.md)).

### 3. Every adapter delivers it

Each adapter that deploys agents, or starts one, delivers the statement in the instructions its harness gives the running agent. It chooses the means its harness carries whole. Delivery rests on that adapter, never on the agent finding the overlay itself. The front matter keeps its resolved values, for the tools that read it.

That delivery depends on a property of the harness. So this record admits a *harness requirement* ([COR-047](COR-047-harness-requirement-declaration.md) point 9), as a design dependency of its own: **a running agent holds the whole of its deployed instructions,** from its start, in every way its harness starts an agent from a deployed definition. Its observation point is outside the session: its truth is read, after a run, from what the harness records of the instructions it gave that run (COR-047 point 4). An adapter answers it in its support declaration where it can (COR-047 point 2). One that gives no answer leaves it `indeterminate`, as COR-047 point 3 reads silence, never satisfied.

### 4. The agent reports what it could not use

The statement asks the agent to say, in its report, which of the values it needed it found missing or could not use, and to say nothing of the rest. A value not needed for the task may stay unread, and a value that served the agent goes unnamed.

- **It gives way to its caller's form.** Where whoever started the agent asks its report in a form, such as a verdict that comes first, a list of findings, or closing lines a command reads, the report keeps that form whole. The line goes where the form leaves room for text of the agent's own: after everything the form asks for, or, where the form says nothing may follow its closing lines, just before them.
- **It is left out where there is no room for it.** Where the form leaves no room for a line of the agent's own, such as an answer that is data alone, or where the agent gives no single report, such as one that speaks with a person over many turns, it writes no such line.
- **It is never a finding.** A caller that reads findings from the report reads that line as none.

### 5. No definition sends its agent to its front matter for its values

A definition names a category by its placeholder, and the statement gives the value. So no definition says its paths lie in its front matter, which its agent may never see. Nor does it send its agent to the overlay for a value the statement gives.

It may send its agent to the overlay only for what the statement does not carry. One such read is whether a value is the project's own, or one a writer wrote and marked, which decides what the agent tells the person (COR-073 point 5).

### 6. A copy kept on a refusal states what the overlay gives now

An adapter can tell, for each copy it deploys, the mapping the copy states.

Where the deploy refuses an agent's current text for a cause other than its tool access, COR-013 point 8 lets it keep the earlier copy. Beside point 8's test of its tools, it keeps that copy only where both of these hold, whatever caused the refusal:

- **The overlay gives what the copy states.** For each category the copy states, the overlay now gives the very value the copy states.
- **Those values pass the deploy's checks.** Each value the copy states passes every check that deploy makes of a value the overlay gives, such as that no grant of a capability's agent, nor of a category of core's that carries writes, reaches what sync overwrites (COR-073 point 2).

A copy whose mapping its adapter cannot tell, such as one deployed before the statement, is not kept.

The first test is equality, not point 8's test that the copy gives nothing the current text does not. A tool a copy lacks only narrows what its agent can do, so a copy with fewer tools is safe to keep. A value fails both ways. A copy that states a value the overlay withdrew sends its agent to read or write where the project no longer points it. A copy that states fewer values than the overlay now gives keeps from its agent what the project added, such as a new file of its conventions, which the agent then does not follow.

### 7. Each part that reports the deployed copies to a person says where one is out of date

A copy is *out of date with the overlay* where, for a category the copy states, the overlay now gives a value other than the one the copy states. A copy whose mapping its adapter cannot tell is out of date too, where its definition names a category.

Each part that reports to a person the state of the deployed copies, such as which copies there are or whether each is of its definition's current text, says which copies are out of date, and names the deploy as the way to bring them up to date. A copy runs as deployed until the deploy runs again, so the report is how a person learns that an agent works from values the project changed.

A part that reads a deployed copy for what its agent holds, such as the paths it may write or the tools it has, reports no such state. It reads what runs, which is what its agent works with whatever the overlay now gives.

### 8. What the statement does not reach

- **Skills.** The overlay resolves an agent's placeholders, not a skill's (COR-013 point 5), so a skill gets no statement. A skill that comes to need a project's values needs a record of its own.
- **An agent written straight into a harness's own folder.** It is no place's definition, and no adapter deploys it (COR-013 point 8). Its author writes its paths into it.
- **A placeholder outside the reference fields,** such as one in the description a session reads to choose which agent to start, save an agent category's placeholder in a grant, which the deploy resolves and the statement names (COR-079 point 4) (refinement per [COR-079](COR-079-agent-grant-from-point.md)). The statement gives no value for it, so a session that reads that description to dispatch the agent reads the category's token, not its value.

### 9. Every part reads one text for each value

Core ships one *reader of overlay values*: the part that reads what the overlay gives a category, for an agent or for a command's own use. Every part that reads such a value reads it through that reader: the deploy, in what it writes into the copy and in its checks, the statement, every report and every check. So each starts from the same text for each value, none keeps a reading of its own, and none turns a value into another value. The agents area's reference states the reader's form. A part that compares values may normalise the text it starts from, such as by removing a path's trailing slash, only by the one rule core ships for comparing a repository path.

- **An entry is the text written.** An entry YAML would read as a number, a boolean or a date, such as `1.10`, `0x1F` or `2026-01-01`, is the text written, its quoting and escapes undone.
- **An entry with no value gives nothing.** An entry written with no value, or as YAML's null, names nothing. A key so written names nothing for its category, as an absent key does. A category is *required* where the deploy refuses an agent whose overlay leaves it undefined, as it does for a category in `owns` (COR-073). A required category written so still keeps the agent from deploying. In an agent's override, such a key still replaces the top-level value, so the agent's category names nothing whatever the top level gives. Within a list, such an entry is no entry, and the list stays a value, empty where no entry remains. Of every way an entry can be written, this is the one that changes what it gives.
- **No entry is refused for its form,** save an agent category's value, which gives an agent only where it is one agent's name (COR-079 point 4); the agent still deploys (refinement per [COR-079](COR-079-agent-grant-from-point.md)). An entry written as a list or a mapping names no path, record or hook, yet it gives one text for what it holds, the same text in every part. No entry stops an agent deploying for how it is written.
- **An overlay that does not read tells nothing.** An overlay does not read where its text cannot be read, or where it lacks the form COR-013 point 5 gives an overlay: a mapping of keys at its top level, and under its reserved `overrides:` key a mapping from each agent to a mapping of that agent's keys. An `overrides:` or an agent's key under it left with no value is in that form, and names no override, as any key with no value names nothing. Whether an overlay reads is a property of its text, not of the agent asked. Where a part cannot read the overlay, it cannot tell what the overlay gives, and says so, naming why. No part reads such an overlay as naming nothing, nor an override not in that form as naming no override. The deploy then writes, keeps and removes no copy it needed the overlay to resolve, as COR-013 point 8 has a part change nothing where it cannot tell which definition is the agent.

## Rationale

**Why in the instructions, not only in the front matter.** The front matter is the tools' channel: the validator, the matrix and the deploy's own checks read it. A harness decides what it hands a running agent, and it may hand over the instructions alone. The instructions are the one part of a definition every harness must give an agent, since without them the agent has no role. A value stated there reaches the agent whatever the harness does with front matter.

**Why only placeholders get a statement.** A reference written as itself already reaches the agent: COR-013 point 3 has every reference the front matter declares cited in the body too, so a literal path or record id stands in the instructions. A placeholder is cited there only as its token, so its value is the one thing the instructions lack.

**Why the deploy states it, rather than the agent reading the overlay.** Resolving the overlay is the deploy's work. An override replaces a top-level value. A required category the overlay leaves undefined keeps the agent from deploying at all (point 9). A grant that COR-073 point 2 binds is refused where it reaches what sync overwrites. An agent that reads the overlay itself repeats that work by its own lights. It may read an override wrongly, take a refused value as granted, or not look at all. A statement made by the deploy gives it the values the deploy checked.

**Why from the definition and the overlay alone.** A mapping that took in a run's state, its machine or its harness would differ between two deploys of one agent. Then it could not be held against the overlay, and an agent started unattended could be told other values than a deploy from the same definition and overlay states. Made from the two files alone, it is the same wherever it is made. The words around it may differ by harness, since they carry no value of their own.

**Why saying "nothing" is part of it.** An agent told nothing about a category cannot tell an empty overlay from a statement it never received, so it searches. Told that the overlay names nothing for the category, it knows the overlay holds no value to look for, and works as its definition says it works without one. The statement says only what the overlay holds: a project may name the same thing elsewhere, such as in its instructions to every session, and the statement does not say the project has none.

**Why values are set apart as data.** A value is the project's text, and the deploy does not judge what it says. Written into prose, a value that holds a line break or a quoting character would break the passage, and one that reads as a sentence could be taken as an instruction. Set apart, it stays one value.

**Why one text for each value.** A number turned back into text is not what the person wrote: `1.10` becomes `1.1`, a folder the overlay never named. Two parts that turn it back each by their own rules may disagree, so one check passes a value that the statement states otherwise, or a report calls a copy out of date for good. The text is the one reading every part can share, and it is what the person meant. A comparison may still need to treat two texts as one path, such as with and without a trailing slash, and it stays one answer only where every part that compares shares the rule. One reader, which every part reads through, and one rule for comparing paths, which every part compares by, give one answer by construction. Parts that each keep a reading of their own, held alike by tests, drift wherever a test does not reach. Refusing an entry YAML reads otherwise until it is quoted would also make the parts agree, but it would stop an agent that deploys today, for an entry that served it. A list or a mapping as an entry names no path, record or hook, but some project may have written one, so it is given alike everywhere rather than refused.

**Why an entry with no value gives nothing, even in an override.** A key left with no value has always named nothing, and reading it as the text `null` would turn a half-done edit into a path. An override replaces the top-level value and never merges with it (COR-013 point 5). Were a key with no value in an override to fall through to the top level, a person who cleared an agent's override would hand that agent the very value the override set aside.

**Why an overlay that does not read changes nothing.** Read as naming nothing, such an overlay would refuse every agent that requires a category and remove its copy, for an edit left half done, so no agent would run until the overlay is mended. Read as cannot tell, it leaves each copy as it was, and the deploy names what keeps it from reading. A copy left so runs with the values it was written with, as one does between deploys. An override not in the overlay's form is such an edit too. It sets aside no category, so read as naming no override it would hand the agent the very top-level values the person wrote it to replace. Whether the overlay reads is answered once for its text, so that every part, each reading one agent's values or every agent's, gives the same answer for one overlay.

**Why no definition keeps a way to its values for when no statement came.** A definition could tell its agent to read the overlay where it finds no statement. None needs to: every adapter delivers the statement in the instructions, the one part of a definition every harness must give an agent, and an agent without its instructions has no role to fall back on. Such a fallback would keep alive the search this record removes, and the agent would again resolve the overlay by its own lights.

**Why the agent reports only what it could not use, and gives way.** A person needs to learn of a value that failed the agent: a path that is not there, or one it could not read. A list of every value would cost words in every report and say little, since not every category holds paths to read: some hold record ids or hook names, a write grant is not read, and a folder the agent is to write may not be made yet. A caller that reads the report by its form, such as a gate that takes a verdict from it or a command that reads its closing lines, must still read it. So the line goes where the form leaves room, is left out where the form leaves none, and is never a finding that could change what the caller decides.

**Why a kept copy must state the overlay as it stands, and pass the deploy's checks.** A kept copy runs. If it stated a path the project had withdrawn, the agent would read or write there on the strength of a grant that no longer exists, which is what point 8's test of tools refuses for a tool. If it stated fewer values than the project now gives, the agent would miss what the project added. Point 6 says why that asks equality where tools ask less. Equality alone is not enough. A value the overlay still gives can fail a check it once passed, such as a path that sync has come to write. A refusal may come before the deploy reaches that check, such as one for the agent's name, so the copy's values are checked whatever caused the refusal. COR-073 point 2 binds every deploy primitive, and a copy the deploy keeps is what that primitive leaves running.

**Why a copy deployed before the statement is not kept.** Its agent is told nothing by it, and works as it did before, searching for the overlay. That alone would not remove it. Its front matter is the risk. The tools that read a deployed copy read their values there, such as a check of the paths a copy claims, and the copy may hold values the overlay no longer gives. With no mapping it can be held against, nothing tells whether those values are still the overlay's. The cost is a working agent: point 8 keeps a copy so that a gap in the project's configuration, such as a category a release adds, does not remove one. At the first deploy after the upgrade that refuses an agent's text, its copy is removed instead. The cost is paid once, since every copy that deploy writes can be held against the overlay.

**Why the report narrows to a person's view of the copies.** The part that tells a person which copies there are is where a person looks to learn what runs, so it is where a stale copy must show. A part that reads a copy for what its agent holds already reads what the agent works with, so marking that copy out of date there would change nothing it decides.

**Why a harness requirement.** Whether a harness gives an agent the whole of its instructions is the harness's to decide, and may change between its releases. Admitting it as a requirement makes the dependency stated and answered, as COR-047 asks, rather than assumed. Its truth is in what the harness gave a run, which a record of the run shows afterwards, so it is read outside the session.

### Alternatives considered

- **Tell the agent to read the overlay.** Rejected: the agent repeats the deploy's resolution and checks by its own lights, may skip it, and costs a search on every run.
- **Write each value in place of its placeholder in the body.** Rejected: a value in the middle of a sentence is not set apart as data, and a list of paths, or a category that names nothing, does not fit the sentence the author wrote.
- **Name the paths in the project's own instructions to every session.** Rejected: they are one text for every agent, so they cannot carry an override for one agent, and an agent started without them would hold none.
- **Leave delivery to each adapter's choice, with no statement fixed in core.** Rejected: agents of one project would be told different things under different harnesses, and nothing could hold a copy against the overlay.
- **Have the agent report every value it read and every one it found missing.** Rejected: it costs every report a line on values that served, and "read" fits neither a write grant nor a hook.
- **Keep a copy on a refusal whatever it states.** Rejected: it would keep an agent working on a grant the project withdrew.
- **Keep a copy whose values the overlay's now cover, as point 8 keeps a copy whose tools the current text's cover.** Rejected: a copy that states fewer values keeps from its agent what the project added.
- **Check a kept copy's values only where the refusal was itself a check of values.** Rejected: a refusal for another cause can come first, and the copy would keep a value the check now refuses.
- **Refuse an entry the overlay does not write as text, until it is quoted.** Rejected: an agent that deploys today would stop deploying, for an entry that served it.
- **Let each part read a value by its own parser's rules.** Rejected: two parts would state and compare different values for one entry.
- **Let each part keep its own reader, held to one reading by tests.** Rejected: the readings drift wherever a test does not reach, and a comparison's normalising drifts with them.
- **Let a key with no value in an override fall through to the top-level value.** Rejected: clearing an override would hand the agent the value the override set aside.
- **Read an overlay that does not read as naming nothing.** Rejected: one edit left half done would remove every copy whose agent requires a category.
- **Read an override not in the overlay's form as naming no override.** Rejected: the agent would be told, and work from, the top-level values its override was written to replace.
- **Have every part that reads a deployed copy report it out of date.** Rejected: a part that reads what an agent holds already reads what runs, and the report belongs where a person looks to learn what runs.

## Implications

- **COR-013 point 5,** in "Resolution", says the deploy primitive also opens the agent's instructions with the statement of its overlay, made from the definition and the overlay alone (refinement per COR-075). The resolved file's front matter is what the tools read, and the running agent learns its values from the statement, since a harness may give it its instructions alone. It says too that core ships one reader of overlay values, through which every part reads one text for each value, the text the overlay writes, and compares such a value as a path only by the one rule core ships for comparing a repository path; that an entry with no value names nothing, an override's such key still replacing the top-level value; that no entry is refused for its form; and that where a part cannot read the overlay, its text unreadable or out of the form point 5 gives an overlay, it cannot tell what it gives, and the deploy changes no copy it needed the overlay to resolve (refinement per COR-075).
- **COR-013's Rationale,** in its paragraph on placeholders with deploy-time resolution, says a harness may hand a running agent only its instructions, so deploy-time resolution states the values there too. Stated from the definition and the overlay alone, the mapping is the same whichever adapter delivers it.
- **COR-013 point 8,** in "What is deployed is the agent's", says a copy kept on a refusal for another cause must also state, for each category it states, the value the overlay gives now, and that each such value must pass every check the deploy now makes of a value, whatever caused the refusal. A copy whose mapping its adapter cannot tell is not kept. It says too that each part that reports the state of the deployed copies to a person says where one is out of date with the overlay (refinement per COR-075).
- **The harness requirements** gain one, that a running agent holds the whole of its deployed instructions, observed outside the session and admitted as this record's design dependency. Each adapter that deploys agents answers it where it can.
- **Definitions are reworded** where they say their paths lie in their front matter, rest on their agent seeing its front matter, or send their agent to the overlay for a value the statement gives. A read of the overlay for what the statement does not carry stays.
- **Each adapter that deploys agents** realises this record in its own reference: the statement's words, how values are shown, the words of the report it asks for, and how it tells the mapping each copy states.
- **The agents area's reference** states the statement, the reader of overlay values and the form in which it reads an entry, and how a copy's mapping is told. The lifecycle area's reference states the one rule for comparing a repository path. The adapters area's reference states the requirement.
- **No migration.** Nothing a project wrote is rewritten, and the next deploy writes every copy again with its statement.
  - **The kept copy.** A copy kept on an earlier refusal is removed at the next deploy that refuses its text, which names it, where the overlay no longer gives the values it states, where one of them fails a check the deploy now makes, or where its adapter cannot tell its mapping. A copy deployed before the statement is among the last, for the reason above, and that deploy may be the very upgrade that adds a category its agent requires. The adapter's release notes say so plainly, with the remedy: give the category its value, by the commands that fill missing categories or by hand, then deploy again.
  - **The text of a value.** Point 9 refuses no entry for its form, so no agent stops deploying for how an entry is written. Yet a check that reads values may now answer otherwise, where a part turned a value into other text before, such as two entries that name one path, one quoted and one not, which now read as one text. The release notes name each check whose answer changes, for a project that wrote such an entry.
  - **An overlay that does not read.** A deploy that removed copies for it before now leaves them, naming why, and a part that read an override not in the overlay's form as naming no override now says it cannot tell. The release notes say so.
