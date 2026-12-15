# Setting up a product: its context and its intended experience

A product is what a person offers people, of any kind ([product-development:DEC-001-product-development-discipline] point 4). Setting one up records what in the world bears on it, its *context*, then what it means its people to feel, understand or be able to do, its *intended experience*, and the *qualities* it must have for that ([product-development:DEC-002-product-data-model] point 8). The person may start anywhere (DEC-001 point 3). Where they start from the experience they want, say that the capability takes it as a hypothesis, to hold against the context once the context is built. Once the experience and the qualities stand, the next step is working out what the product is, its shaping, as `shaping.md` says.

## 1. Start the product

The location must be settled first, as "Before the first principle" in `principles.md` says: starting a product writes there too.

Agree the product's **id** with the person: a short name of lower-case words of letters and digits, the first beginning with a letter, joined by single hyphens, such as `habit-app`. Its folder and every id of its records carry it, and it never changes, so agree one that will last.

```
pkit product new-product <id>
```

It starts the product's folder with its own evidence file, where the studies of its factors go.

## 2. Its context: the factors

A *factor* is a part of the context. The principles are factors kept across products, recorded as `principles.md` says. Every other factor is judged for this product at this time, and is of one kind:

- **`change`:** a change under way in technology, the economy or society;
- **`shift`:** a shift in what people do;
- **`condition`:** a condition true today that may not last.

Ask the person for each factor, field by field, in their words: a **title**, the **statement**, the factor in one sentence for this product now, and its **kind**. Propose the kind where they leave it open, and use it only once they agree. Where a factor would hold across products as a stable pattern in how people behave, say that it is a principle, and record it as one.

That a factor bears on the product is the person's judgement (DEC-001 point 3). So adding a factor, and changing its statement, is asked as the dispatcher's "Asking a judgement" says: run the command without `--person-decided`, show the person the question it prints, and on their yes run it again with the flag. It records who gave the statement and the day. A change to the title or the kind alone is content, and asks nothing.

```
pkit product new-factor <product> --title "<title>" --statement "<statement>" --kind change|shift|condition --person-decided
pkit product edit-factor <id> [--title ...] [--statement ...] [--kind ...] [--person-decided]
```

A factor's support is worked out as a principle's: *assumed* until a study the person accepts applies, then *researched*. Its studies are records of the product's own evidence file, `products/<product>/evidence.yaml`. Add a study there, and take the person's verdict on it, as step 4 of `principles.md` says, with the factor's id in place of the principle's:

```
pkit evidence add <location>/products/<product> --id <slug> --source-url <url> --fetched-at <YYYY-MM-DD> [--title "<title>"]
pkit product judge-study <factor> <study> applies|does-not-apply|goes-against --person-decided
```

A change to a factor's words leaves each verdict on it counting for nothing until given again or confirmed. The command names each one: tell the person, and offer to take each again, or to confirm it, as `looking-again.md` says. It also makes each intended experience and product choice resting on the factor need a look, which `looking-again.md` takes.

## 3. The intended experience

Ask the person, in their words:

- **What it means its people to feel, understand or be able to do** (`--intended`).
- **The interaction** between them and the product that brings it about (`--interaction`).
- **What it answers:** the factors of this product, and the principles, it responds to (`--answers`, by their ids). They may name none yet, where they start from the experience.

The intended experience, and what it answers, are the person's judgement (DEC-001 point 3). So each statement, and each change to it, is asked as the dispatcher's "Asking a judgement" says, and records who stated it and the day:

```
pkit product state-experience <product> --intended "<words>" --interaction "<words>" [--answers <id> ...] --person-decided
```

Run again, it changes only what it is given: each text given replaces its words, and `--answers` replaces the whole list, with no id for none. It refuses a factor of another product: each product answers its own factors and the shared principles. It keeps a fingerprint of each factor and principle it answers, taken again each time its content changes. A change to it makes each quality and principle use of the product need a look, which `looking-again.md` takes.

Show the person the result through `pkit product show <product>--experience`.

## 4. The qualities

A *quality* is one character or way of acting the product must have for that interaction, such as calm, or forgiving. A quality is for the interaction the intended experience states, so the command refuses one until the experience is stated.

Ask the person for each quality: a **title**, a word or a few, and the **statement**, in one sentence what it asks of the product in that interaction.

```
pkit product new-quality <product> --title "<title>" --statement "<statement>"
pkit product edit-quality <id> [--title ...] [--statement ...]
```

Each keeps a fingerprint of the intended experience as it stood when the quality was last written. A change to a quality makes each product choice resting on it need a look.

## 5. See where it stands

```
pkit product show <product>
pkit product status
```

`show` on a product gives its intended experience with what it answers, its qualities, and each factor with its support. `show` on a factor, a quality or the experience gives that record. `status` lists the principles, then each product, whether it states its experience, its qualities and factors, and each factor's support. Read them to the person as they print.

## Example

The person builds the habit app, and agrees the id `habit-app`. You run `pkit product new-product habit-app`. They say people silence more of their phones' notifications than they did, so a reminder reaches fewer of them. You propose the kind `shift`, a shift in what people do, and they agree. You run:

```
pkit product new-factor habit-app --title "Phones nudge less" --statement "People silence more of their phones' notifications than they did." --kind shift
```

It prints its question, whether the factor `habit-app--fa-001` bears on the product as it says, and does nothing. You show it to them, they say yes, and you run the same command again with `--person-decided`. It prints `habit-app--fa-001`. They state what the app means people to feel: that a habit they chose is theirs, and keeps going on a bad day. The interaction: opening the app shows what they built before anything they missed. It answers the factor and the principle `habits-lab--pri-001`. You run:

```
pkit product state-experience habit-app --intended "People feel a habit they chose is theirs, and keep it going on a bad day." --interaction "Opening the app shows what they built before anything they missed." --answers habit-app--fa-001 habits-lab--pri-001
```

It prints its question, with the experience's words and what it answers. You show it to them, and on their yes run it again with `--person-decided`.

They name one quality, forgiving: a missed day costs nothing they built. You run `pkit product new-quality habit-app --title forgiving --statement "A missed day costs nothing the person built."`, and show them the product through `pkit product show habit-app`.
