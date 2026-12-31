---
name: scratchpad-author
description: Start a new scratchpad note for an exploratory architectural question too large to crystallise into an immediate record. Use when the design space needs mapping before a decision can be made.
metadata:
  wraps_command: pkit new scratchpad
gates:
  - COR-005
  - COR-006
  - COR-007
  - COR-012
  - COR-086
reads:
  records:
    - COR-013
  paths:
    - .pkit/scratchpad/README.md
    - .pkit/decisions/README.md
    - .pkit/agents/README.md
---

# Starting a scratchpad note

A scratchpad note (per COR-012) is the carrier for exploratory work that precedes a decision: mapping the design space, listing forces, sketching alternatives, abandoning unworkable lines, and progressively narrowing toward the artifacts (records, docs, skills, agents) that will eventually crystallise from the work. While the note is open, nothing of it is tried or built before a person has read its ideas and says go (COR-086).

This skill walks through stamping a new active-state note and the disciplines that make it useful. The area's layout, states and front matter are in `.pkit/scratchpad/README.md`.

## When to invoke this skill

Use a scratchpad note when:

- The design space for an architectural question is too large to crystallise into a record on first pass.
- Multiple alternatives need enumerating and weighing before one becomes the decision.
- The work is genuinely *exploratory* — you are mapping territory, not implementing a known plan.

If the answer is already clear and you are just writing it down, skip this skill and author the artifact directly (e.g. `decision-author` for a COR/PRJ).

## Acceptance gate

Per `.pkit/decisions/README.md`'s acceptance gate, every record in `gates:` must be `accepted` before the skill can run:

- **COR-005** — skill / command pairing. Establishes the rule that authoring commands ship paired with their skill; this skill is the pairing for `pkit new scratchpad`.
- **COR-006** — artifact roles. The discriminator that places scratchpads as a fifth content shape orthogonal to decisions, docs, skills, and agents.
- **COR-007** — pattern extraction. Used in step 6 below to decide when an evolving exploration is ready to retire.
- **COR-012** — scratchpad notes. The convention itself.
- **COR-086** — the go. What may be tried or built of an open note, what the note says at its top, and the folder beside it.

If any is `proposed` or `superseded`, halt and report.

## Procedure

### 1. Pick a slug

Kebab-case, 2–4 words, naming the *question* the note explores. Examples: `agent-architecture`, `versioning-policy`, `bundle-overrides`.

The slug is the file's identity — it survives across state transitions and is referenced from records that crystallise. Pick one that will still read sensibly six months from now.

### 2. Confirm topic boundary

A scratchpad note explores **one question**. If you find yourself wanting to explore two related-but-distinct questions, start two notes. Cross-reference them from each other's body.

The test: would the eventual retirement (`done/` or `dropped/`) produce **one** crystallisation event, or two? If two, split.

### 3. Stamp the note

```
pkit new scratchpad <slug>
```

The command creates `.pkit/scratchpad/active/<YYYY-MM-DD>-<slug>.md` with seeded frontmatter (`authors` from git config, `started` today), an H1 derived from the slug, and six headings, each with a comment that says what belongs there — edit the H1 on first pass to whatever reads best as the note's title.

### 4. Draft the opening

Write under the stamped headings, in their order:

- **What is settled** — each answer reached, with its date. Empty at the start.
- **What we want, and why now** — the question in one sentence, plainly stated, and what makes it worth answering now.
- **What we know** — how things stand today, each fact with where it comes from, and what pulls the answer in different directions. Cite COR/PRJ records by ID rather than restating their content.
- **The possibilities** — every way you can see, side by side. Where you know of one only, say so.
- **What we believe, and what would show it wrong** — what you expect of each way, and the result that would make you give it up.
- **What may be tried or built** — each go of the person. Leave it empty: `pkit scratchpad go` writes there.

The headings are the usual order of thinking, and no check. Leave one empty until there is something to say.

### 5. Evolve the note

Add content as the exploration progresses. Other authors may contribute — append entries to `authors:` when they do.

**Think first, and try nothing before the person's go** (COR-086 points 1 and 2). Trying an idea is anything whose result would speak for or against it: a prototype, an experiment, a comparison, or a count over old data. Reading, asking and describing how things stand today are open at any time.

1. Write the possibilities side by side, and ask the person to read them and say whether one is missing.
2. Where they say which may be tried or built, enter their words as they said them, with the ideas those words name:

   ```
   pkit scratchpad go <slug> --covers "<ideas>" --said "<their words>"
   ```

3. Try only what the go names. A yes said before the possibilities were written is no go, however wide it was. A trial's result opens nothing further.

Never enter a go nobody gave, and never take another agent's word for the person's.

**At the end of each turn on the note** (COR-086 point 3), write each new answer with its date under *What is settled*, and set the one question that comes next, or remove it where nothing more is asked:

```
pkit scratchpad next <slug> "<question>" --for person
pkit scratchpad next <slug> --none
```

`--for agent` says that you or another agent answer it.

**Whoever carries an answer out of the note names the place in it, in the same turn** (COR-086 point 4). That is a record drafted from it, an issue filed from it or a document written from it:

```
pkit scratchpad produced <slug> <ref> [<ref> ...]
```

**Keep the note short enough to read in one sitting** (COR-086 point 5). Put evidence, trials, pictures and plans in a folder beside it, `.pkit/scratchpad/active/<YYYY-MM-DD>-<slug>/`, and say in the note what each shows. The folder moves with the note.

The note is *non-normative*: it can restate, paraphrase, contradict, and explore freely. The single-source-of-truth discipline (COR-006) applies to the four persisting shapes, not to scratchpads.

### 6. Retire the note when the question resolves

Retiring is the person's decision. `pkit scratchpad list` shows a note as ready once it names what it produced and asks nothing more. Tell the person, and run the command once they agree.

When the note's content has produced records / docs / skills / agents:

```
pkit scratchpad done <slug> --produced <ref> [--produced <ref> ...]
```

`--produced` takes record IDs (`COR-013`), file paths (`.pkit/agents/README.md`), or URLs. The command moves the file, and its folder, to `done/`. In the frontmatter it writes `retired` (today), adds your refs to the `produced` the note holds, and removes the next question.

When the line of thought did not pan out:

```
pkit scratchpad drop <slug>
```

Before dropping, append a closing paragraph to the body explaining *why* the line was abandoned — what was tried, what did not work, what the alternative was. Future readers benefit from knowing the path so they do not re-tread it. The command moves the file, and its folder, to `dropped/`, writes `retired` (today) in the frontmatter and removes the next question.

Per COR-007, the retirement event is itself the trigger for noticing whether a *pattern* across notes has emerged that should earn its own tooling (a recurring shape across multiple scratchpads is the kind of recurrence COR-007 names).

## Variations

- **Resuming an abandoned line.** If the dropped reason no longer applies, hand-`git mv` the note, and its folder, from `dropped/` back to `active/` and edit out the closing "abandoned" paragraph. The reopen command is deferred (per COR-007's recurrence trigger) until this becomes a common operation.
- **Listing notes by state.** `pkit scratchpad list` lists them by folder. For each open note it shows the length, the next question and how long it has stood, and it names each note that is ready to retire.
- **A note sent upstream.** A reported note is frozen, so `go`, `next` and `produced` refuse it. Start a new note that links it, and write there.
- **A note from before the headings.** Nothing refuses it. The first go adds its heading at the end.
- **Multiple notes for one umbrella question.** If a question is large enough to span several notes (e.g. agent architecture has both "role taxonomy" and "deployment pipeline" sub-questions), use sibling notes with related slugs (`agent-architecture-roles`, `agent-architecture-deployment`) and cross-reference each other's bodies.
