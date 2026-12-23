# Arguing a principle use and recording product choices

A *principle use* is a principle in one product, with the person's argument that it works there ([product-development:DEC-001-product-development-discipline] point 6). A *product choice* is one thing the product is or does, such as the home screen showing progress first, and names the principle uses, qualities and factors it rests on (DEC-001 point 1). A product choice names a principle use, never the bare principle, so a principle reaches a product's choices through the argument that it works there ([product-development:DEC-002-product-data-model] point 9).

Both rest on what comes before them in the chain: the principles, as `principles.md` records them, the product with its intended experience, qualities and factors, as `context-and-experience.md` sets them up, and what the product is, its shaping, as `shaping.md` works it out. A principle use is argued on a shaped product, not on a first idea. How a settled shaping point leads into a principle use or a product choice is not decided yet ([product-development:DEC-006-shaping-a-product], "Not decided here"), so neither names one: say so where the person asks.

## 1. Argue a principle use

A principle use's argument rests on its principle and on the product's intended experience, so the command refuses one until the experience is stated.

Ask the person which principle they mean to use in the product, and show it to them through `pkit product show <principle>`. Then ask, in their words:

- **Why it works here:** in this product's setting, the mechanism through which its product choices work on people (`--mechanism`). The principle's own mechanism says why it works in general; this one says how it works in this product.
- **The outcome expected:** what the person expects to see in this product's people if it works (`--outcome`).

The argument is the person's judgement (DEC-001 point 3). So it is asked as the dispatcher's "Asking a judgement" says: run the command without `--person-decided`, show the person the question it prints, and on their yes run it again with the flag. It records who gave the argument and the day.

```
pkit product new-principle-use <product> --principle <principle> --mechanism "<words>" --outcome "<words>" --person-decided
```

It prints the id it gave, such as `habit-app--pu-001`, and starts the principle use's findings file beside it, empty: what is found about the principle use goes there, kept apart from the argument (DEC-002 point 4). This release links nothing to it yet: say so where the person asks.

Its support starts from its principle's, *assumed* or *researched*, and adds what is tested with the product's own people. Nothing is tested in this release, so it is its principle's. Where the person has found a study that goes against the principle, the commands show it beside each of the principle's uses, for the person to judge.

## 2. Change the argument

```
pkit product edit-principle-use <id> [--mechanism ...] [--outcome ...] [--person-decided]
```

Each field given replaces its words whole, and each change is the person's judgement, asked as step 1 says. Its principle never changes: for another principle, argue another principle use. A change to the argument makes each product choice resting on it need a look, which `looking-again.md` takes. Where the principle use itself needs a look, because its principle or the intended experience changed, editing it is one way to take the look; confirming it is the other.

## 3. Record a product choice

Ask the person for each product choice, in their words:

- **A title:** a short name for it, such as progress first.
- **The statement:** one thing the product is or does, in one sentence.
- **What it rests on:** the principle uses it rests on, the qualities it serves and the factors it answers, by their ids, one at least (`--rests-on`). Show the person what the product holds through `pkit product show <product>`, and propose what you see it resting on, with your recommendation. Use only what they agree to.

What a product choice rests on is the person's judgement (DEC-001 point 3), so it is asked as step 1 says, and records who gave it and the day. The command refuses an id the location does not hold, and a record of another product: a product's records name only its own and the shared principles.

```
pkit product new-choice <product> --title "<title>" --statement "<statement>" --rests-on <id> ... [--elements <id> ...] --person-decided
pkit product edit-choice <id> [--title ...] [--statement ...] [--rests-on <id> ...] [--elements <id> ...] [--person-decided]
```

`--elements` names the elements of the product the choice concerns, where its element tree holds them; the choice does not rest on them. `--rests-on` given to `edit-choice` replaces what the choice rested on, and `--elements` the elements it named, and each is asked as a judgement. A new title or statement alone is content, and asks nothing.

Which product choices act through a principle use is worked out from the choices that name it, never written in its argument. So recording a choice leaves the argument as it was.

## 4. See where they stand

```
pkit product show <id>
pkit product status
```

`show` on a principle use gives its argument, its support and the product choices that act through it. `show` on a product choice gives each record it rests on. `show` on a product lists its principle uses and product choices with the rest. `status` lists, under each product, each principle use with its support and how many product choices act through it, and each product choice with what it rests on and whether it is at risk, which `looking-again.md` explains. Read them to the person as they print.

## Example

The habit app states its intended experience, and the person means to use the principle `habits-lab--pri-001`: people keep a habit going when one missed day does not wipe out their progress. In the app, they say, opening it on the progress kept through a missed day keeps the effort in view, so a lapse reads as a pause, and they expect people who miss a day to open the app again the next day. You run:

```
pkit product new-principle-use habit-app --principle habits-lab--pri-001 --mechanism "Opening on the progress kept through a missed day keeps the effort in view, so a lapse reads as a pause." --outcome "People who miss a day open the app again the next day."
```

It prints its question, whether the principle works in the product as the principle use `habit-app--pu-001` argues, and does nothing. You show it to them, they say yes, and you run the same command again with `--person-decided`.

They name a product choice: the home screen shows the days a habit was kept before the days it was missed. You propose that it rests on `habit-app--pu-001` and serves the quality `habit-app--qu-001`, forgiving, and they agree. You run:

```
pkit product new-choice habit-app --title "Progress first" --statement "The home screen shows the days a habit was kept before the days it was missed." --rests-on habit-app--pu-001 habit-app--qu-001
```

It prints its question, with what the choice rests on. You show it to them, and on their yes run it again with `--person-decided`. Then you show them the principle use through `pkit product show habit-app--pu-001`, with the choice now acting through it.
