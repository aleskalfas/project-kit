# From a real thing to the person's own

A person shapes a table lamp after an old oil lamp. Two things are then worth writing down, and they stay apart ([product-development:DEC-020-two-linked-models]):

- **The *research model*:** how the old lamp was. What it was made of, what each part was for, and what acted on what. It is the product's field places, and each line has its source.
- **The *product model*:** what the person wants to build, simpler. It is their own elements marked *product*. Each says which real thing it comes from, or that it was invented.

The two may differ in anything. A sketch is made from one of them: of how it was, or of the idea (`sketching.md`).

This file says in which order you take a person through both, and what you ask. How a statement is drafted and checked is in `field-places.md`, how models and their levels are written in `field-models.md`, and what an idea takes after in `takes-after.md`.

## When it fits

- **The person wants to build something like a real thing,** or to know a real thing well before they shape theirs.
- **A report is read** that tells what a thing was made of, and how its parts worked.
- **Not for a small idea** that took one thing from one old lever. `takes-after.md` alone holds then.
- **Where no person answers here,** draft, write and ask none of it.

## How to talk about it

The person may be reading on a phone. They run no command, and hear of none.

- **One question a turn,** in plain words, with your recommendation. One question may go over a short list, such as "what is new in each of these?".
- **The short name first, and the sentence under it.** Lists are lists, one thing an item, never a paragraph:

  > - **Knob**
  >   Sets how bright the lamp is. From the old knob.
  > - **Charging plug**
  >   Fills the battery. Invented.

- **Their words for both models:** "how the old lamp was" and "your lamp". None of ours, such as research model, element, used thing, level or origin.
- **One yes for each step,** to exactly what you showed. Draft nothing more until they have answered.
- **At most three turns for a part** where nothing is open. Where you need more, the part is too large, or you ask what you could have looked up.

## 1. First an outline

Go through the reports, and draft what the thing was made of as a tree, by name alone. Something done, such as setting the light, is a thing of the tree too, and holds what it was done with. So is a dance, or a repair. A piece may have pieces of its own, and may belong to several things.

Show the tree, and ask one thing:

> This is what my sources tell of in the old lamp:
>
> - **The oil lamp**
>   - **Setting the light:** the knob, the wick, the flame
>   - **The foot**
>
> Which of these matter for your lamp? I would begin with setting the light, since your idea is about that. The rest keeps its name, and we come back to it when you want. Having what I write checked costs about as much for each part as I told you, 65 cents for a run at the most.

Say of the cost what `fact-review.md` says in its step 1, once in a session. Agree the place, as `field-places.md` says in its step 1. On their yes, write names and pieces, and nothing else. That claims nothing, so nobody has to check it, and a thing with no line yet reads *not written yet*:

```
pkit product place draft lamp --slug on-the-table <<'DRAFT'
name: On the table
used-things:
  - name: The oil lamp
    pieces: [Setting the light, The foot]
  - name: Setting the light
    pieces: [The knob, The wick, The flame]
  - name: The knob
  - name: The wick
  - name: The flame
  - name: The foot
DRAFT
pkit product place write lamp--fp-001-on-the-table --person-decided
```

**Where the sources speak of more than one sort,** such as all lamps with a wick and one maker's tall lamp, write the list of them next, as `field-models.md` says in its step 1, and have its ties judged. Each line of the next step then says which of them it is of.

## 2. Then one part at a time

Take the part they care for most, about twelve things at most. Draft it from the passages, as `field-places.md` says in its step 2, and:

- **What acted on what** stands on a line, never alone. Where a passage says that turning the knob raised the wick, write that under `acted-on` at the knob, and name the wick under `used-things`. Name what the passage says it of, and no other: "it moved the wick, never the flame" names the wick.
- **At the level its source speaks of.** What a book says of all lamps with a wick is written once, of those. The tall lamp then shows it under its own lines, by that name. Write it at the tall lamp only where a source speaks of the tall lamp.
- **That one had none** is a line with a source, under `had-none`, as "the small lamp had no knob". A source that says nothing of a knob tells nothing.
- **A thing already in the tree** goes by its `number`.

```
pkit product place draft lamp--fp-001-on-the-table <<'DRAFT'
used-things:
  - number: 3
    purpose:
      - words: It set how bright the lamp burned.
        models: [lamp--mo-001-lamps-with-a-wick]
        sources: [repair-book]
    had-none:
      - words: The small lamp had no knob.
        models: [lamp--mo-003-small-lamp]
        sources: [makers-list]
    acted-on:
      - words: Turning it raised the wick.
        models: [lamp--mo-002-tall-lamp]
        sources: [repair-book]
        used-things: [The wick]
DRAFT
```

Have it judged, mend it once, show what is open and take the one yes, as `field-places.md` says in its steps 3 and 4. Ask only about what stays open. Then send or open the page of the field places, where one tap leads from the knob to the wick it raised.

**What is still empty stays empty.** Say once how much of the tree has no line yet, and fill in no more than the person wants.

## 3. Then the person's own

Go through the part you wrote with them, and propose their own version of it. Three turns are enough.

**First, what to take over.** For each thing of the part, recommend one: keep it, make one of two, leave it out. Beside them, what has to be invented:

> Your lamp, from setting the light:
>
> - **Knob:** keep it.
> - **Flame:** becomes the light.
> - **Wick:** leave it out, since nothing burns.
> - **Charging plug:** new, nothing old does that.
>
> What would you change?

**Then, what is new,** asked of each thing they kept, in one list: "Is anything in your knob different from the old one? And in your light?" Where they say nothing is, nothing is: it is as the old one.

- **Never guess where a thing comes from.** Where they did not say, it stays *not said yet*. Ask, or leave it so.
- **Left out on purpose** is their word, with why where they give one. What they never spoke of is not left out: say that it is still open.
- **Invented** is a thing that takes after none. One that takes after an old one and has something new is both, so say what is new.

**Then all of it in one list,** each thing with what it is for, what it acts on in a word or two, such as "brightens", and where it comes from. One yes writes the whole part, or nothing. Run the command without its last word first, as "Asking a judgement" in `product-development.md` says:

```
pkit product element new-together lamp --element table-lamp product "Lights the table" --element light-knob product "Sets how bright the lamp is" --element lamp-light product "Shines on the page" --element charging-plug product "Fills the battery" --container light-knob table-lamp --container lamp-light table-lamp --container charging-plug table-lamp --acts-on light-knob lamp-light "brightens" --takes-after light-knob lamp--fp-001-on-the-table--ut-003 "A slow turn sets it" --takes-after lamp-light lamp--fp-001-on-the-table--ut-005 "It gives a warm light" --invented light-knob "It dims to nothing" --invented lamp-light "Nothing burns" --invented charging-plug --left-out lamp--fp-001-on-the-table--ut-004 "Nothing burns in ours" --person-decided
```

- **How one acts on another** is a word or two. How it does so belongs to how the thing works, `--how-it-works`.
- **What of the old thing is meant** may be one sort of it: `--models <name> <thing> <model>`.
- **What is there only to set a scene,** or to see how the old thing was, is marked `scene`, and is no part of their product.

`pkit product status` then counts what comes from a real thing, what is partly new, what is invented, and what is *not said yet*. Ask of the last, at a pause, one list at a time.

## Two alike: kinds, or variations

Say the person wants a lamp for the table and one that clips to a shelf. Ask one thing:

> Will both exist in the finished product?

- **Yes: they are kinds.** One is *a kind of* the general one, and holds only what differs ([product-development:DEC-021-levels-of-both-models] point 3). Go on here.
- **No, only one will:** they are two ways of carrying out the idea, so *variations*. Go by `shaping.md`, its step 3.

**Propose what differs, in three short lists:** what stands in place of a part of the general one, what is left out, and what is added. All else is taken over, and read at the general one. Its purpose may be taken over too, which `''` says. One yes writes it:

```
pkit product element new-together lamp --element clip-lamp product '' --element shelf-clip product "Holds it to the shelf" --container shelf-clip clip-lamp --kind-of clip-lamp lamp--el-001-table-lamp --leaves-out clip-lamp lamp--el-004-charging-plug --person-decided
```

- **In place of:** `--in-place-of <its part> <the general part>`. A part with no such word is added, though it may do the same job.
- **Two that stand in the tree already** become kinds by `pkit product element kind-of new`.
- **A general one nobody builds,** there only for its kinds, is said to be so: `--not-built-by-itself <element>`.
- **Say what follows.** Once the general one changes, each sketch of a kind that took those words over needs a look.
- **Where a kind comes from** is asked as of any other. Where it says nothing of its own and nobody said, it shows what the general one takes after, by its name.

## Change any of it

Each on the person's word, with why, after you showed what stands now and what would:

| They say | Command |
|---|---|
| It acts on that after all, otherwise, or no longer | `element acts-on new`, `change`, `drop` |
| This is invented, this is new in it, or it is not | `element invented new`, `change`, `drop` |
| It comes from that old thing, or no longer | `element takes-after new`, `change`, `drop` |
| We leave that out, for another reason, or not any more | `left-out new`, `change`, `drop` |
| It is a kind of this one, of another, or of none | `element kind-of new`, `change`, `drop` |

- **An invented thing that turns out to come from an old one:** say what is new in it first, then write what it takes after.
- **A thing left out that they want after all:** take it off that list, `left-out drop`, before anything takes after it. The other way round, drop what takes after it first.
- **Gone back to the general one's words:** `element change <kind> --clear purpose`.

## A product from before

A product that was written before there were two models goes on as it was. Nothing in it is wrong, and nothing has to be moved. `pkit product status` reads *not said yet* where nobody said where a thing comes from, and *not judged* where no agent looked at which sort a line is of.

- **Say once what it would add,** in two sentences: "I could write down what each part of your lamp comes from, and what acts on what. A sketch then shows what is old, what is new and what you made up."
- **Offer one part, the one they next want drawn,** never all of it. Do that part as steps 2 and 3 say. A no holds for the session.
- **A whole that stands nowhere,** such as the old lamp itself, is added above its parts as in step 1. Its parts keep their numbers.
- **What an agent should look at again:** `place judge` with `--as-it-stands` judges only what nobody judged yet (`fact-review.md`, step 6), and `models judge` only such ties.
- **An open request for a sketch of how something was,** whose real thing has a plain name, can be drawn no longer: `sketching.md` says what to do, under "An open request, when a session starts".
