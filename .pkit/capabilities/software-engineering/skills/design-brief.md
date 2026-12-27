---
name: design-brief
description: Have a design brief written, the architecture record of one to three pages that holds a work's shared main choices with a picture, and bring it to the person to accept. Stamp the record, fill it from the template, copy an example for each picture, start the architect, run `pkit software-engineering check-briefs`, start the two readers and look at each picture. Use when a plan says the work takes a design brief, when the pieces of new work would share an open main choice, such as storage or a framework, or when work changes a main choice of a standing brief.
metadata:
  wraps_command: pkit software-engineering check-briefs
gates:
  - COR-024
  - COR-066
reads:
  paths:
    - .pkit/capabilities/software-engineering/decisions/DEC-020-design-brief.md
    - .pkit/capabilities/software-engineering/design-brief/template.md
    - .pkit/capabilities/software-engineering/design-brief/drawing-guide.md
    - .pkit/capabilities/software-engineering/design-brief/examples/system.svg
    - .pkit/capabilities/software-engineering/design-brief/examples/steps.svg
    - .pkit/decisions/README.md
---

# Having a design brief written

You are the *dispatcher*: the session that starts the architect on a design brief and brings it to the person. [software-engineering:DEC-020-design-brief] decides what a brief is, which work takes one and who accepts it. Read it first.

The architect writes the text and the pictures, and can create no file. So you make the files, start each agent, run the check and look at the pictures. You decide none of the design.

## Acceptance gate

Verify each record in `gates:`, and [software-engineering:DEC-020-design-brief], is `accepted`. Halt if any is not.

- **COR-024**: the architect and the critic, what each may write, and that both only advise.
- **COR-066**: a record is accepted by a person in the change that proposes it.

## 1. Stamp the record and fill it

1. Stamp an architecture record, with the skill `decision-author`:

   ```
   pkit new decision adr <slug>
   ```

2. Fill it from the template, `.pkit/capabilities/software-engineering/design-brief/template.md`. Add its field, `design-brief: true`, to the stamped front matter, and put everything below its front matter in place of the stamped body. Keep the line that says the person alone accepts it, word for word.
3. Copy `.pkit/capabilities/software-engineering/design-brief/examples/system.svg` into the record's folder, for the main picture. Name it after the record, such as `ADR-NNN-loans-system.svg`, and put that name in the template's picture in place of `MAIN-PICTURE.svg`.

Where the brief replaces an older one, set `supersedes` to the older one's id too (`.pkit/decisions/README.md`, "Schema").

## 2. Start the writer

Start `architect` where the project deploys it, and otherwise the builder of the Task. Say in its prompt:

- **The need,** the plan or the Task, and any older brief this one changes.
- **The record's path,** and the picture's.
- **What to read:** [software-engineering:DEC-020-design-brief] and `.pkit/capabilities/software-engineering/design-brief/drawing-guide.md`.
- **What to write:** the whole record in the template's sections, its title among them, and the main picture, redrawn in the copy.
- **What to hand back:** the choices it is unsure of, and, for each further picture the problem needs, what it shows and which example to start from. A picture is asked for only where words explain the thing poorly.

For each further picture it asks for, copy the example it names, such as `.pkit/capabilities/software-engineering/design-brief/examples/steps.svg`, beside the record under a name of its own. Then start the writer again to draw it and to place it in the text.

## 3. Run the check

```
pkit software-engineering check-briefs
```

It prints each brief with its size, and an error for each way one breaks its form. An error is mended before anyone else reads the brief: send it back to the writer with the error's words.

- **Your brief is not in the list:** its front matter lacks `design-brief: true`, unless a finding says why the check did not read it. Mend that, and run the check again.
- **Over three pages:** the writer shortens it, or moves a choice that is no main choice to a record of its own, which the brief cites.

## 4. Look at each picture

Render each picture to an image in `.agent-workspace/`, such as with a browser's screenshot, and open the image. Reading the SVG's text is not looking. Look only for a fault that needs no taste to see:

- text that is cut, or that overlaps a box, a line or other text
- a box or an arrow with no label
- an arrow that starts or ends at nothing
- anything left of the example's own story

Send the pictures back to the writer at most once, with each fault, and look again. Never send one back for how it looks otherwise. Keep each fault still there for step 6. Where you cannot render a picture, keep that you could not look.

## 5. Start the two readers

One after the other, each where the project deploys it:

1. **`critic`,** on the brief.
2. **Another run of `architect`,** a new one, to judge how the brief fits the system. Never give it the writer's notes or hand-back, so that it judges only what the person will read.

Both only advise. Give what they found to the writer, who mends the brief or says why not. Run the check again after each edit, and look again at a picture an edit changed. That look sends nothing back a second time.

## 6. Bring it to the person

Show the person the brief as its page shows it, with its pictures, and tell them:

- each point of the readers the writer left unresolved, with the writer's reason
- each fault left in a picture, or that you could not look at one
- where a picture and the text differ, that the text governs

Answer their questions on it, or have the writer answer them. The person accepts the brief themselves, at every level of delegation: never ask the delegate, and take no agent's relayed word for theirs. Write `accepted` only on their word, and ask again after an edit that alters what the brief decides. Plan no slice, and build nothing on it, before then.

Then make the edits its Implications name. Where it replaces an older brief, those edits mark that brief superseded, and the new brief carries over its refinement pointers.
