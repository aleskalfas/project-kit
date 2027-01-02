# Comparing one control across models

A field a product draws on often holds many machines, or whatever its things are, and each did the same job in its own way. Say the barista pressed the water through the coffee with a lever on the Gaggia Classica, and with a pump, started by a switch, on the Faema E61. "Pressing the water" is then one *control*, and each machine is a *model* ([product-development:DEC-014-models-of-a-field] points 1 and 3). The person sees one control in every model side by side, or one model with all its controls and what is still missing to build it again.

This file adds to `field-places.md` what models ask for. Its steps, its rules on passages, its check by an agent and its one yes hold here too. You draft everything from what the reports quote, the person's yes writes it, and it backs nothing. Which model the product makes again, or whether it mixes them, they decide when they shape the product (`shaping.md`).

## When it fits

- **When the person asks,** as in "let us compare how they pressed the water", or "what would I need to know to build that one again?".
- **After a report is read** that tells of more than one model: offer it before the places are written (`research.md`, step 7).
- **Not where there is one model,** or where the person wants to compare nothing. `field-places.md` alone holds then, and you ask nothing of models.

## How to talk about it

As `field-places.md` says, and:

- **One thing asked at a time,** with a small example, and your recommendation. Do not ask in one breath which models there were, which to compare and what a picture shows.
- **In words anyone knows.** Say "machine", or whatever the field's things are. Say "how they pressed the water", "what it was made of" and "the one in the museum is one of these", never *tie*, *mark*, *slug* or *used thing*.
- **The field's own word once,** beside the plain one: "the holder the coffee sits in, which baristas call a portafilter". After that, the plain one.
- **No file names and no ids,** unless they ask. A picture goes by what it shows, with its code only where they have its page before them.
- **A picture never without its reason.** Say which model it shows, how you know, and what on it is the thing you talk about: "this is the Gaggia, by the page's caption; the long lever on the right is what the barista pulled". A picture that does not show the thing you talk about has no place in that talk.

## The order

Models first, then the places, then each control, then the pictures, then the page. A statement names its models, a piece needs its place, and a picture stands on the page where its piece and its model meet.

**Draft nothing between showing a draft and the person's answer,** neither the next step nor a small mend. One draft of the models waits, and one for each place, and a later one takes its place. The yes would then write what they never saw. A new name for a model does the same harm to a place's draft: the write is refused.

## 1. The models, and how they belong together

Go through the reports that bear on it, and list each model a source names, in the passage or in its page's title, and each that the caption or the page of a kept picture names, which `pkit product show <report>` gives. A name that only a finding gives is a question, not a model. One single machine a passage tells of without naming it, such as one its restorer writes about, is a model too, under plain words of yours, such as "the restorer's machine". Each is one of four:

| In the talk | `kind` |
|---|---|
| "a type of machine", such as the Faema E61 | `type` |
| "machines of one sort", such as lever machines | `group` |
| "one single machine", such as the E61 in a museum | `single` |
| "a part that was built into others", such as a brewing group | `device` |

**Two of them may belong together,** in one of two ways, each with a source whose passage says it: one *is one of* another, as the museum's machine is a Faema E61, or a part *was built into* one. What is known of the one is then shown at the other, always with whose it is. Where no passage says it, write no tie, however plain it seems. Keep it as a question at the place, once you write that.

**A sort may be one of a wider sort,** so a whole kind can stand at the top: this maker's lever machines are lever machines, and those are espresso machines. Write each sort for which a source says something, and no step between that none speaks of. What a book says of every lever machine is then written once, of those.

**Tell them what you found, and ask which to compare,** in one message: each model in a line, with how much the reports say of it, and which you recommend, such as "I would compare the Gaggia Classica and the Faema E61, since the reports say most of these two. Shall I?" Whether two names mean one machine is theirs to say, so ask that first, alone, where you cannot tell.

Then hand over the draft, on standard input, as `field-places.md` says in its step 3:

```
pkit product models draft cafe <<'DRAFT'
models:
  - name: Gaggia Classica
    slug: gaggia-classica
    kind: type
    compared: true
  - name: Faema E61
    slug: faema-e61
    kind: type
    compared: true
  - name: The E61 in the museum
    slug: museum-e61
    kind: single
    ties:
      - tie: is-one-of
        model: Faema E61
        sources: [museum-page]
DRAFT
```

Run `pkit product models write <product>` without the flag, and show what it prints: each model with what it is, and, for each tie, the passage beside it. Take the yes as "Asking a judgement" in `product-development.md` says, from its step 4, and run it again with `--person-decided`.

**Then have the ties checked, before any statement is read down them.** An agent that wrote none of them holds each *is one of* against its passages. It is a run of its own, which costs as much at the most as judging a place (`fact-review.md`, "What it costs"). Where the person said yes to such checks in this session, and the sum is within it, run it with the last word. Else ask:

```
pkit product models judge <product> --person-decided
```

- **Contested** is a tie its passages do not say. Tell it in their words: "The museum's page names the E61, but not that theirs is one." Cite a better passage, or set the tie aside, in a new draft of the models. What came down such a tie is shown with that doubt, and no new sketch takes it. No why of theirs keeps a contested tie, so offer none.
- **Not judged** is a tie nobody looked at. What comes down it says so. Nobody checks a *was built into* tie: say that where something rests on one.
- **Once a tie, a model's name or a passage changes,** have it judged again: only what changed is.
- **They want no check:** the ties stay, and read *not judged*.

**What waits is told in a line.** Where a command says that a file waits, or is to be committed only together with another, say so in one sentence, such as "this list goes into a commit only once you have looked through the report's pictures". Commit such files together.

## 2. The places, each statement with its model

A control is made of pieces, and each piece stands at a place. Any other thing with pieces, such as a whole machine, has its line in the table too. Where the place is not written yet, write it as `field-places.md` says in its steps 1 to 4. Where it was written before there were models, `pkit product status` says of how much nobody was asked. Go through that first, as a change to the place: each statement stays as it was, and gains its models.

- **A statement names the models its source names,** by their ids, under `models`. No more, and no fewer: what a page says of lever machines is of the group, and what a museum says of its own machine is of that one machine. Never lift what is said of one to all of its sort, nor bring what is said of a sort down to one of them. The check holds each against the level its source speaks of.
- **`models: not-said`** where the source names none, neither in the passage nor in its page's title. A title that says the page is about one, as "Tall lamp: the maker's manual", names it. A finding that names one is no ground, nor is your guess: keep a question. A statement with no `models` at all reads as if nobody had asked.
- **A mark names its models too,** as `mark: not-found` with the models you looked for, beside the statements of others. *Does not apply* is for a part that makes no sense there. That a model had no such thing at all goes under `had-none` (`field-places.md`, step 2), and its other parts need no mark then.
- **`holds-for`** is then for a period or a circumstance, never for a model.
- **The check looks at this too.** Say you wrote that the Gaggia switched itself off, and the page says so of the Faema. That is the slip a person cannot see, and the agent that read the passages can. Name the right model, and mend it with the rest (`fact-review.md`, step 6).

## 3. One control, by its pieces

**Choose one with the person,** from what the passages speak of, such as pressing the water, making steam or calling an order. Recommend the one the reports say most of.

**Cut it into what did each job.** Ask of the passages: what did somebody move, what did that set going, and what showed that it worked? For pressing the water that gives what the barista moved, what pushed the water, and what showed the pressure. A piece may be something nobody touched, such as a pump. It may stand at another place, and belong to several controls. A piece may have pieces of its own, at any depth, and nothing is a piece of itself.

- **One job, one piece.** A lever on one model and a switch on another are one piece, *what the barista moved*. Two things that did one job in the same model, as a button and the hand wheel for when its motor failed, are two.
- **Named for what it did,** in words anyone knows. The field's own word, and what a model's own page calls it, stand under `other-names`, each with its source. A name you made proves nothing: that the piece did what you called it still needs a passage.
- **A thing written already becomes a piece** by its `number`: give it the new `name`, and keep the old one under `other-names` where a source uses it.
- **Said at the piece, or at the control, never at both.** The control keeps what the whole was for, and what went wrong with the whole. Where the draft says "perhaps said twice", settle it before you show the draft.
- **Each compared model at each piece** has a statement or a mark, so that the person sees that you looked.
- **`worked-together`** says in a few short steps how the pieces worked as one. It is your explanation, so it holds only what the statements say: where nothing says what the switch started, it does not say so either. The check holds it against those statements, and it is only as sure as the least sure of them. Once one of them changes, it reads *not reviewed* until you have the place judged again.

Such a change, shortened to the parts that show its form:

```
pkit product place draft cafe--fp-001-baristas-side <<'DRAFT'
used-things:
  - name: Pressing the water
    purpose:
      - words: It pressed the water through the coffee.
        models: not-said
        sources: [lever-manual]
    went-wrong:
      - mark: not-found
        models: [cafe--mo-001-gaggia-classica, cafe--mo-002-faema-e61]
    pieces: [What the barista moved, What pushed the water]
    worked-together:
      - On the Gaggia the barista pulled a lever down. On the Faema they turned a switch, which started a pump.
      - The water was pressed through the coffee.
  - name: What the barista moved
    how-worked:
      - words: A long lever was pulled down by hand.
        models: [cafe--mo-001-gaggia-classica]
        sources: [gaggia-page]
      - words: A switch was turned, which started the pump.
        models: [cafe--mo-002-faema-e61]
        sources: [e61-manual]
    showed-effect:
      - mark: not-found
        models: [cafe--mo-001-gaggia-classica, cafe--mo-002-faema-e61]
  - name: What pushed the water
    purpose:
      - words: The pump pushed the water.
        models: [cafe--mo-002-faema-e61]
        sources: [e61-manual]
      - mark: not-found
        models: [cafe--mo-001-gaggia-classica]
questions:
  - question: What pushed the water on the Gaggia Classica once the lever was down?
DRAFT
```

Name beside a piece only the pictures that show that piece, as `field-places.md` says in its step 2. Then have the draft judged, show what is open and take the one yes, as its steps 3 and 4 say. Each line names its piece and its model: "What the barista moved, on the Gaggia: a long lever, pulled down by hand." Show how the pieces worked together too, once, as your own words.

## 4. Which model each picture shows

A picture reaches a control on the page through two things you ask the person: the piece it shows, which stands in the place, and the model, which stands with the picture. Without the second, it stands at no model.

1. **Read what is said of each picture:** `pkit product show <report>`. A second look, where they want one (`research.md`, step 8), comes before a place names the picture, since it is refused after.
2. **Propose the model from a ground the picture has:** its `caption`, the text of its `page`, a maker's `plate` that the agent which looked read on it, or the `person`, who knows it from elsewhere. That the agent recognised a model is a guess. So is what you see yourself.
3. **Run the command with all you propose, without the flag, before you ask anything.** It records nothing, and prints its question. Where nothing says which model a picture shows, propose that it stays *not said*:

   ```
   pkit product research state-models <report> --shows <code> <model> caption|page|plate|person --not-said <code>
   ```

   A picture that shows two models gets `--shows` once for each. A model the list lacks goes into the list first, as step 1 says, and need not be compared. This takes no picture into the project: that stays the second yes of `research.md`, step 9.
4. **Show what you propose with the command's question, and take one yes,** as "Asking a judgement" says, from its step 4. Go picture by picture, in words they can check: "The one with the long lever: its page's caption says Gaggia Classica. Is that what it shows?" Several on the same ground go together. On their yes, run it again with `--person-decided`. Where they say otherwise of one, run it without the flag again with their answer, and ask that.
5. **Say where each will stand:** at its piece, beside its model. One of a model they do not compare, or of none that is said, stands at the end of the control.

## 5. Send or open the page

Build and send it as `field-places.md` says in its step 5, once there is something to see, rather than a long text here. It opens with a table: a line for each control, and a column for each compared model. Say in a sentence or two what to tap: "Tap *Pressing the water* to see both machines side by side, or *Faema E61* to see all we know of it, with what is still missing at the end."

Then ask one thing: whether each picture shows what stands beside it. Where one does not, take it from that piece, or change its model, before you go on to the next control. The page holds what was written when it was built, so build it again.

## 6. What is still missing

What is known only of a wider sort reads so, as "known of lever machines in general", and counts apart: nobody can tell from it how this one was. Say it in those words.

`pkit product show <model>` names it, piece by piece, with why. Go by the why:

- **Not written yet** is your work: go through the passages again.
- **Not asked yet** is a question for the person, as in step 2 or 4.
- **Contested** is something they kept though the check went against it, so it does not count as known. Say what goes against it, and offer research.
- **Not found** may go to research. Say it in their words, for the one model they care for most: "To build the Faema again, we do not know what showed the pressure, nor what went wrong with the pump." Then propose it as one more part of the exploration, on their yes, as `field-places.md` says in its step 6. The question names the exact model, and holds no guess: "What showed the pressure on the Faema E61, and what went wrong with its pump?"

Once that report is read, begin again at step 1: it may name a model that is new.

## 7. Change what is written

- **Which are compared** is quick to change, on their word: `pkit product models compare <model>... --leave-out <model>...`. All that is known stays.
- **Two found to be one, or one found wrong:** a draft of the models that sets it aside, with why in the person's words and what takes its place. Where a tie joins the two, the same draft sets the tie aside. The draft lists all that still names it, and that is then read as of the other. Tell the person what now stands together. Where a part then holds *not found* and a statement of what is now one model, take the mark out in the next change to that place.
- **A better source for a tie:** the new tie and the end of the old one in one draft, as `pkit product models draft --help` shows.
- **A statement a control rests on was written anew:** `show` and the page then say that the explanation is older. Read `worked-together` again, and draft it anew where it no longer holds.

## Example

A person wants to build a small espresso machine like those they remember, and has read two reports with you. They say "let us compare how they pressed the water". You read the passages and answer: "The reports tell of three machines: the Gaggia Classica, the Faema E61, and one Faema that stands in a museum. I would compare the first two, since the reports say most of them. Shall I?" They say yes.

You draft the models, and show them: two types, and "the museum's machine is one of the Faema E61. The museum says: 'Our E61, a Faema of 1961, still leaks at its seal.'" They say yes, and you write it. They had said yes to such checks, so you have that tie judged, and it holds. You add: "The list goes into a commit once you have looked through the pictures."

The barista's side is written already, before there were models, so you go through its six statements: four name the Gaggia, two name no machine. They say yes to that. Then you draft pressing the water, with what the barista moved and what pushed the water, and have it judged. You had written that both machines had a pump, and the agent finds that the page says so of the Faema alone. You mend that, and show what is left machine by machine. They say "on the Gaggia it was a spring, surely". You look, and no passage says it. It stays a question, with their guess and why they think so.

Two pictures are left to ask about. One has a caption that says Gaggia Classica, and they say yes. The other shows a chrome lever, and its page names no machine. The agent that looked thought of a Faema, which is a guess, so it stays *not said*, and it stands at neither machine.

They are on a train, so you send the page: "Tap *Pressing the water* on top. The lever is the Gaggia's, by its page's caption." They look, and ask what it would take to build the Faema. Nothing says what showed the pressure there. You propose one more part of the research: "What showed the pressure on the Faema E61?" On their yes, one researcher starts on it.
