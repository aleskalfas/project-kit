# Handing a variant over

A *hand-off* gives what the method learned about a variant to the work that builds it: a designer, an agent, a colleague or another capability (DEC-007). `pkit lean hand-off <variant>` writes a *specification* of the variant into a folder, as a numbered version: a readable `.md` file, a `.json` file for commands and a page that prints, `.html`. Each version is the person's act, recorded beside the variant's canvas, so the status says when the variant has moved on since.

## When it fits

- **Any variant, at any point.** A person may hand a variant over to build an experiment's mock-up, or once a cycle's review perseveres on it. A shelved or split variant draws a warning, never a refusal (DEC-007 point 1).
- **What the method advises.** Until a cycle's review perseveres on a variant, build only what an experiment needs to test an assumption, such as a mock-up or a landing page. Say so when the person hands over a variant no review has persevered on, and leave the choice to them. The command refuses nothing for it.
- **Again, as the variant moves on.** Where the status says a hand-off differs from what would be handed over now, running the command again hands over the next version. Nothing waits on the person for it.

## 1. Say what it writes, and where

Before you ask, tell the person:

- **The folder:** `handoff/<idea>--<variant>/` at the repository's root, the same for every version, so a reader always finds the latest there. Another folder inside the repository takes `--to <folder>`. The command refuses one outside the repository, in the ideas' location, under `.pkit/`, hidden, in a documentation root or another capability's working folder, or through a link.
- **The files:** `<idea>--<variant>--v<NNN>.md`, `.json` and `.html`. The folder keeps the latest version only, and each specification lists what changed since the version before.
- **What it holds:** the goal and who the variant is for, the canvas, the desk verdicts, the assumptions in rank order with what tested them, the experiments and decisions, the research with its sources, the check's findings, and what is still unproven. A draft waiting on an estimate shows no bar and no estimate, and the research is held back while it waits, so no one estimates after reading another's guess or a finding.
- **How public it is:** as public as the repository, since it carries the idea's content. Where the person said yes to committing as the session goes, you commit its files with the idea's, unless they want them left out.

## 2. On their yes, hand it over

The hand-off is the person's act. Take it as the dispatcher's "Asking a judgement" says: run the command without the flag, show them its question, and on their confirmation run:

```
pkit lean hand-off <variant> [--to <folder>] --person-decided
```

Where the latest version is current, the command writes nothing and says so. Where only the folder's files differ, edited by hand or removed, it writes them again under the same version, records nothing and asks nothing.

## 3. After it

- **Commit:** the record of the hand-off lies in the idea's folder. Commit it in one commit with the files the hand-off wrote and those of the version before that it removed, as `git status` shows them in the folder, on the session's yes ("Committing and pushing as you go" in the dispatcher; DEC-007 point 3). Commit no other file of the folder. Where the person wants the specification out of version control, or to commit the folder themselves, commit the idea's files alone. Where the commit owes answers on artefacts, commit none of it.
- **Elsewhere:** to have the specification in another repository, the person copies the folder there, as their own act. You never write outside this repository.
