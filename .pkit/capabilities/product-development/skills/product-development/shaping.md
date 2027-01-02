# Shaping the product, one question at a time

Between the intended experience and the qualities on one side and the principle uses on the other, the person works out what the product is and does in the large: its *shaping* ([product-development:DEC-006-shaping-a-product] point 1). A principle use cannot be argued on a first idea, so this is the step that turns the idea into something a principle can act through. The person settles the product's basic questions one at a time, over a *skeleton* that every version of the product shares, and may try more than one *variation*, one way of carrying the idea out, before folding one in or splitting it off as a product of its own.

It comes after `context-and-experience.md` and before `principle-uses-and-choices.md`, though the person may start anywhere ([product-development:DEC-001-product-development-discipline] point 3). Where they arrive with the product's shape in mind, write it as shaping points, and say that it is a hypothesis, checked against the context once the context is built: a shaping point settled before the intended experience is stated needs a look once it is.

## 1. Draft a shaping point with the person

A *shaping point* is one question about the shaping, such as how often the app asks the person to check in, with the options weighed (DEC-006 point 2).

- **Draw the questions from what is there.** Read the product's intended experience, its qualities and the principles it answers, through `pkit product show <product>`, and the reports of its explorations where they bear on the question. Propose the questions that any version of the product must answer, each with the options you see.
- **One question at a time.** Put one shaping point to the person, with your recommendation of its words and options (core rule 17), and wait.
- **Its words are the person's.** Its question, its options and the slug that names it in its id are written as the person gives or agrees them ("The person's words" in the dispatcher). The question is written once: where the person changes it later, write a new shaping point, and set the old one aside with why.
- **The skeleton, or a variation.** A shaping point of no variation is a skeleton point. Give `--variation` only for a question that belongs to the variations it names (step 4).
- **What informs it.** Name the explorations and the reports of the product that inform it through `--informed-by`. A shaping point names them, never the reverse, and its words never go to a researcher (point 2).
- **The elements it concerns.** Where the product's element tree holds what the question is about, name it through `--elements`, by its id, on the person's yes ([product-development:DEC-007-sketching-elements] point 3). `pkit product show <product>` lists the tree.
- **What words do not settle.** Where the question is how something looks, or how a control works, offer to have it drawn (`sketching.md`).
- **An idea that came from a real thing.** Where the person says so of something in the tree, such as an opening taken from an old dance, offer to write that down with what to take from it (`takes-after.md`).

Writing it is the person's yes to its words, asked as the dispatcher's "Asking a judgement" says: run the command without `--person-decided`, show the person the question it prints, and on their yes run it again with the flag.

```
pkit product shaping point new <product> --slug <slug> --question "<question>" --option "<option>" --option "<option>" [--note "<where it stands>"] --person-decided
```

It prints the id it gives, such as `habit-app--sp-001-how-often`, and writes the product's shaping copy, `<product>--shaping.md`, again.

## 2. Settle it, set it aside, or open it again

Each is the person's judgement, asked one at a time, with your recommendation, and each adds a state after the states before, with who set it and the moment. No state is ever erased.

- **Settle** with the answer, one of the options or another, why, and the qualities of the product it answers. A settled shaping point rests on the intended experience and on those qualities, so it needs a look where either changes (point 7).

  ```
  pkit product shaping point settle <id> --answer "<answer>" --why "<why>" [--qualities <quality>...] --person-decided
  ```

- **Set aside** with why the question, or the idea it stood for, is dropped. It stays, with its path.

  ```
  pkit product shaping point set-aside <id> --why "<why>" --person-decided
  ```

- **Open again** with why, and a note of where it stands. A shaping point set aside is opened again before it is settled.

  ```
  pkit product shaping point reopen <id> --why "<why>" [--note "<where it stands>"] --person-decided
  ```

- **Add** an option the person weighs, an exploration or a report that informs it, a variation it belongs to, or an element it concerns. Options are only added, never reworded or removed. A skeleton point stays the skeleton's: a question that proves to belong to a variation is written anew there, and the old one set aside with why.

  ```
  pkit product shaping point add <id> [--option "<option>"] [--informed-by <id>...] [--variation <id>...] [--elements <id>...] --person-decided
  ```

- **No longer name an element,** with why, which the shaping point keeps.

  ```
  pkit product shaping point drop-element <id> <element> --why "<why>" --person-decided
  ```

## 3. Try a variation

A *variation* is one way of carrying the product's idea out, in a sentence or two (point 4). It shares every skeleton point, adds shaping points of its own, and may replace a skeleton point by one of its own. Propose a variation where the person weighs two ways of doing the product that differ in more than one answer; one differing answer is a shaping point's options.

**Ask first: "Will both exist in the finished product?"** Where they say yes, such as a lamp for the table and one for the shelf, the two are kinds of one thing, and no variations (`two-models.md`, "Two alike: kinds, or variations").

```
pkit product shaping variation new <product> --slug <slug> --idea "<idea>" --person-decided
```

It prints the id it gives, such as `habit-app--va-001-paper-card`.

## 4. A variation's own shaping points, and its replacements

- **Its own question:** write a shaping point with `--variation <variation>`. A question two variations share has one home: write it once, naming both, or add the second through `add --variation`.
- **Replacing a skeleton point:** where the variation departs from a skeleton point, write a shaping point of its own with `--variation <variation> --replaces <skeleton point>`. A replacing point names a skeleton point only, and only one not set aside replaces: setting it aside gives the skeleton point back to the variation. It may also answer that the question does not apply in this variation.
- **Its whole skeleton:** `pkit product show <variation>` lists each skeleton point not set aside, marked *shared*, or *replaced* with what replaced it, and each of its own shaping points not set aside, marked *own*. Read it to the person when they compare variations.

A variation has no variations of its own. One that needs them is split off (step 7), and its variations become the new product's.

## 5. Set a variation aside, or try it again

Each is the person's judgement, with why. A variation set aside keeps its shaping points, and may be tried again, or split off later.

```
pkit product shaping variation set-aside <id> --why "<why>" --person-decided
pkit product shaping variation try-again <id> --why "<why>" --person-decided
```

## 6. Fold one in

When the person goes with one variation, fold it into the skeleton, on their word, with why (point 5). Its shaping points not set aside then count as skeleton points, and each skeleton point one of its replacing points takes the place of is set aside, its why naming the point that took its place. Nothing is copied or renumbered.

```
pkit product shaping variation fold-in <id> --why "<why>" --person-decided
```

The command refuses while another variation is tried, and names it, so no other variation's skeleton changes without the person seeing it. Ask the person about each, one at a time: set it aside, which keeps it for a later split, or split it off first. A variation folded in takes no new shaping point: a new question is then the skeleton's.

## 7. Split one off

A variation, tried or set aside, may become a product of its own, on the person's word, with the new product's id and why (point 6). Agree the id as `context-and-experience.md` agrees a product's.

```
pkit product shaping variation split-off <id> --product <new product> --why "<why>" --person-decided
```

Before you ask, tell the person what the new product takes and what it leaves:

- **It takes** the variation's whole skeleton, renumbered as its own skeleton points, each naming the one it came from; copies of the intended experience, the qualities and the factors as they stand; copies of every element as it stands, those only the original's other variations use included, which the person may retire in the new product; what was said to be invented, or new in something; the name of each real thing its elements take after, as text; and a record of where it came from.
- **It leaves** the principle uses, the product choices, the research notes, the explorations and their reports, the field places with their reviews, the list of its field's models, and what was left out on purpose, with the original.
- **Its factors start again as assumed:** the person judges each study again for the new product, as `context-and-experience.md` says.
- **A variation set aside splits as it stood when it was set aside,** so nothing the product settled or set aside since reaches the new product.

## 8. What needs a look

A settled shaping point needs a look where the intended experience or a quality it answers changes, and a replacing point where the point it replaces is settled differently, opened again or set aside (point 7). `status` lists each under `needs a look`. Take it to the person as `looking-again.md` says: they settle it again, set it aside, open it again, or confirm with a reason that it still holds.

```
pkit product confirm <id> --because "<reason>" --person-decided
```

## 9. Where the business differs

A variation may differ in how the business works, such as what it costs to run. That is the business model's ground (point 1): say so, and that the person carries the difference to lean-business as a variant of their own. Neither a variation nor a split creates one.

## 10. Show it

```
pkit product status
pkit product show <product>
pkit product show <shaping point or variation>
```

`status` gives each product's skeleton points and variations, and the open shaping points of the skeleton and of each variation tried. `show` on a product lists its skeleton and its variations; on a shaping point, its question, options, states and what informs it; on a variation, its whole skeleton. The copy beside the product's records, `<product>--shaping.md`, reads the same for the person away from a session: on the repository's web page, or a phone. Never edit it.

## Two meanings of setting aside

Here, setting aside drops a shaping point or a variation, with why, and keeps it. In research, setting a report aside says the person has read it (`research.md`). Say which you mean each time.

## Example

The habit app's experience and its quality, forgiving, are set up. You read them and propose the first question: how often the app asks the person to check in, weighing once a day or only when they choose. The person agrees the words, with the slug `how-often`. You run:

```
pkit product shaping point new habit-app --slug how-often --question "How often does the app ask the person to check in?" --option "Once a day" --option "Only when they choose"
```

It prints its question and does nothing. You show it to them, and on their yes run it again with `--person-decided`. It prints `habit-app--sp-001-how-often`.

They weigh two ways of carrying the idea out: the app on the phone alone, or a paper card on the fridge with the phone as its companion. You propose two variations, and they agree the paper card's words first: "A paper card the person ticks each day, the phone only keeping the count". You write it, and its own question, whether the card is posted or printed at home, with `--variation habit-app--va-001-paper-card`.

Later they settle the first question: only when they choose, because a reminder they did not ask for reads as a missed day, which answers the quality forgiving. You run:

```
pkit product shaping point settle habit-app--sp-001-how-often --answer "Only when they choose" --why "A reminder they did not ask for reads as a missed day." --qualities habit-app--qu-001
```

and, on their yes, again with `--person-decided`. When they go with the phone alone, you set the paper card aside with their why, which keeps it for a later split, and show them the shaping through `pkit product show habit-app`.
