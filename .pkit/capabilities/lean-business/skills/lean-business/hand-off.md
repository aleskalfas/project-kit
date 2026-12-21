# Handing a variant over

A *hand-off* gives what the method learned about a variant to the work that builds it: a designer, an agent, a colleague or another capability (DEC-007). It may name what it is for: one experiment, or the product itself (DEC-008). `pkit lean hand-off <variant>` writes a *specification* of the variant into a folder, as a numbered version: a readable `.md` file, a `.json` file for commands and a page that prints, `.html`. Each version is the person's act, recorded beside the variant's canvas, so the status says when the variant has moved on since.

## When it fits

- **Any variant, at any point.** A person may hand a variant over to build an experiment's mock-up, or once a cycle's review perseveres on it. A shelved or split variant draws a warning, never a refusal (DEC-007 point 1).
- **What the method advises.** Until a cycle's review perseveres on a variant, build only what an experiment needs to test an assumption, such as a mock-up or a landing page. Say so when the person hands over a variant no review has persevered on, and leave the choice to them. The command refuses nothing for it.
- **What it is for.** Ask the person what the hand-off serves, and name it: `--for experiment <experiment>` where it is built for one experiment, such as a mock-up, and `--for product` where someone starts building the product. A hand-off made only to brief someone may name none. The purpose is the person's to say, and the command refuses nothing for leaving it out (DEC-008 point 3).
- **Again, as the variant moves on.** Where the status says a hand-off differs from what would be handed over now, running the command again hands over the next version. Nothing waits on the person for it.

## 1. Before a product hand-off: what the first build needs

A hand-off for the product refuses while an open assumption, one neither supported nor refuted, says nothing of what the product's first build needs to test it (DEC-008 point 3). So before one, and whenever the person asks, go through the open assumptions that say nothing yet, the riskiest first. `pkit lean status <idea>` counts them on the variant's line, and a hand-off with no purpose or for an experiment lists them.

For each, take the person's answer as the dispatcher's "Asking a judgement" takes one, through step 3. It is content, so no confirmation follows (DEC-008 point 4):

1. **Set out what bears on it:** the assumption's words, its rank, what tested it so far, and what the variant's canvas and its experiments show of it.
2. **Suggest an answer of each kind that fits, and recommend one, saying why:**
   - **to build:** the least the first build can hold and still test it;
   - **tested without building:** how it is tested instead, such as interviews or a page;
   - **accepted risk:** that it is left untested in the first build, and why.

   Suggest no bar to judge by: a bar is an experiment's, estimated alone (DEC-002 point 9). Say what the first build must let the person test, never what the product is, which is for whoever takes the hand-off.
3. **Record only what the person accepts, rewrites or gives instead,** in their words:

```
pkit lean set-first-build <assumption> --to-build "<what the first build holds>"
pkit lean set-first-build <assumption> --tested-without-building "<how it is tested instead>"
pkit lean set-first-build <assumption> --accepted-risk "<why it is left untested>"
```

`--clear` takes an answer back. An answer stays when the assumption is settled, and the specification shows it only while the assumption is open. Where the person changes an assumption's words, `edit-assumption` says that its answer may no longer fit: ask them whether it still does.

**Example.** For `cafe--evening-bookings`, the assumption "regulars book a table for the evening online" is open and says nothing. You suggest: to build, "a booking page for this one café, with the evening's tables it fills counted each week"; tested without building, "ask ten regulars where they book today"; or an accepted risk, "the café opens bookings by phone first, and moves them online only if its tables fill". You recommend the booking page, since only a page in use shows whether regulars book online at all. The person rewrites it as "a booking page for the café, with the tables it fills each Friday counted", and you run:

```
pkit lean set-first-build cafe--evening-bookings--book-online --to-build "a booking page for the café, with the tables it fills each Friday counted"
```

## 2. Say what it writes, and where

Before you ask, tell the person:

- **The folder:** `handoff/<idea>--<variant>/` at the repository's root, the same for every version, so a reader always finds the latest there. Another folder inside the repository takes `--to <folder>`. The command refuses one outside the repository, in the ideas' location, under `.pkit/`, hidden, in a documentation root or another capability's working folder, or through a link.
- **The files:** `<idea>--<variant>--v<NNN>.md`, `.json` and `.html`. The folder keeps the latest version only, and each specification lists what changed since the version before.
- **What it holds:** the goal and who the variant is for, the purpose, the canvas, the desk verdicts, the assumptions in rank order with what tested them and, for each open one, what the first build needs or that it is not yet said, the experiments and decisions, the research with its sources, the check's findings, and what is still unproven. A draft waiting on an estimate shows no bar and no estimate, and the research is held back while it waits, so no one estimates after reading another's guess or a finding.
- **How public it is:** as public as the repository, since it carries the idea's content. Where the person said yes to committing as the session goes, you commit its files with the idea's, unless they want them left out.

## 3. On their yes, hand it over

The hand-off is the person's act. Take it as the dispatcher's "Asking a judgement" says: run the command without the flag, show them its question, and on their confirmation run:

```
pkit lean hand-off <variant> [--for product | --for experiment <experiment>] [--to <folder>] --person-decided
```

A product hand-off that refuses names each open assumption that says nothing yet: go back to step 1 with the person. Any other hand-off lists them, and its files show each as not yet said. Where the latest version is current, the command writes nothing and says so. Where only the folder's files differ, edited by hand or removed, it writes them again under the same version, records nothing and asks nothing.

## 4. After it

- **Commit:** the record of the hand-off lies in the idea's folder. Commit it in one commit with the files the hand-off wrote and those of the version before that it removed, as `git status` shows them in the folder, on the session's yes ("Committing and pushing as you go" in the dispatcher; DEC-007 point 3). Commit no other file of the folder. Where the person wants the specification out of version control, or to commit the folder themselves, commit the idea's files alone. Where the commit owes answers on artefacts, commit none of it.
- **Elsewhere:** to have the specification in another repository, the person copies the folder there, as their own act. You never write outside this repository.
