# Looking again at what needs a look, and at what is at risk

Each of the person's judgements that rests on another record keeps a fingerprint of that record as it stood: an intended experience of the factors and principles it answers, a quality of the intended experience, a principle use's argument of its principle and of the intended experience, and a product choice of the principle uses, qualities and factors it rests on ([product-development:DEC-002-product-data-model] point 7). A sketch keeps those of what it was drawn from, the words and the place of each element it shows and the question it serves ([product-development:DEC-007-sketching-elements] point 6), and a kept view those of the element it draws and the views it rests on ([product-development:DEC-008-element-views] point 7). When one of those records changes, the judgement *needs a look*: the person edits it, or confirms, with a reason, that it still holds. Only what rests on the changed record needs a look, so a change to a principle flags its principle uses and the intended experience that answers it, and not the product choices that rest on those principle uses.

A verdict on a study is kept the same way. Once a principle's or a factor's words change, each verdict given on it as it stood counts for nothing until the person gives it again or confirms it.

A product choice is *at risk* while a principle use it rests on is *assumed* ([product-development:DEC-001-product-development-discipline] point 5). That is no fault to mend: every new product starts so.

## 1. Find what needs a look

```
pkit product status
```

Under each product, `needs a look` lists each record that does, with why: the record it rests on that changed. `pkit product check` warns of each too, and `pkit product show <id>` says it on the record itself. Each product choice at risk shows `at risk`, with the principle uses that put it there.

Take the records nearest the change first: an intended experience before the qualities and principle uses that rest on it, and those before the product choices. An edit to one of them makes what rests on it need a look in turn, and a confirmation does not.

## 2. Show what changed

A fingerprint shows that something changed, and version control shows what. Show the person both sides:

- **The record that needs a look,** through `pkit product show <id>`.
- **What changed in the record it rests on,** from the history of that record's file, which `pkit product show` names under `file:`, such as `git log -p -- <file>`.

## 3. The person edits it, or confirms it

Offer both, with your recommendation, as the dispatcher's "Asking a judgement" says:

- **Edit it,** where the change makes it untrue. Use the record's own command, as its sub-procedure says: `state-experience` for the intended experience, `edit-quality`, `edit-principle-use` or `edit-choice`. The edit takes its fingerprints again, so it no longer needs a look.
- **Confirm it,** where it still holds. Ask the person why, in their words, a short sentence. A confirmation is their judgement, so run the command without `--person-decided`, show them the question it prints, and on their yes run it again with the flag:

  ```
  pkit product confirm <id> --because "<reason>" --person-decided
  ```

  It takes the record's fingerprints again and keeps the reason, who confirmed it and the day. An edit made later drops the confirmation.

**A sketch and a kept view** are not edited. `show` on one names each reason it needs a look, such as `el-007:words`. Look at the pictures of all of them before you ask about any, as `keeping-drawings.md` says from its step 2. For a sketch, then offer to confirm it, as above, to have it drawn again, or to set it aside with why, through `pkit product sketch set-aside`. Propose a redraw as `sketching.md` says under "Draw a sketch again". It takes the person's answer to each reason.

**A sketch of a kind** needs a look too once the general one it takes words or parts from changes: say so as you propose the change. Where what is written of a real thing it shows changed since, a sketch needs no look for that: go by `sketching.md`, "Draw a sketch again".

**What one of their things takes after** is listed too, by the two it joins, once something else is written of the real one. Go by `takes-after.md`, its step 3.

## 4. A verdict given on an earlier version

`status` shows beside a principle or a factor how many verdicts were given on an earlier version, and `show` lists each. Each counts for nothing toward its support until the person does one of two things, each their judgement:

- **Give it again,** through `judge-study`, as `principles.md` step 4 says, which replaces it.
- **Confirm it,** where the study bears on the principle or factor as it now reads as it did before:

  ```
  pkit product confirm <principle-or-factor> --study <study> --because "<reason>" --person-decided
  ```

  It takes the verdict's fingerprint again, so it counts once more, and keeps the reason, who and the day beside it.

## 5. Product choices at risk

Say plainly which choices are at risk, and why: a principle use they rest on is *assumed*, since nothing the person found applies to its principle, and nothing is tested in the product yet. Nothing is recorded to clear it. Research for the principle, judged as `principles.md` step 4 says, makes its principle uses *researched*, and the choice is no longer at risk. Experience tests with the product's own people come in a later release: explain them where asked, and record nothing of them.

## Example

The person rewrites the mechanism of the principle `habits-lab--pri-001`, "A record that survives a lapse keeps the effort made in view", as "A kept record keeps the effort seen". The command prints two warnings: the intended experience `habit-app--experience` and the principle use `habit-app--pu-001` need a look. The product choice `habit-app--ch-001`, progress first, needs none, since the argument it rests on did not change. It also says the verdict on `streak-study` now counts for nothing.

You show the person the principle use, and the principle's change from its file's history. They say the argument still holds, because the new words say the same thing more plainly. You run:

```
pkit product confirm habit-app--pu-001 --because "The new mechanism says the same thing in plainer words."
```

It prints its question and does nothing. You show it to them, and on their yes run it again with `--person-decided`. `status` now lists only the intended experience under `needs a look`, which you take next, the same way. Then you ask about the verdict on `streak-study`: they say the study bears out the principle as it now reads, and you confirm it with `--study streak-study`, asked the same way. The principle is *researched* again, and so is its principle use, so progress first is no longer at risk.
