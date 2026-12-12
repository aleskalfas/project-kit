# Recording a principle and its research

A principle is a stable pattern in how people behave, kept across products ([product-development:DEC-001-product-development-discipline] point 4). It names its field and the mechanism through which it acts on people. Its support is worked out from the person's verdicts on the studies cited for it: *assumed* until a study the person accepts applies, then *researched* ([product-development:DEC-002-product-data-model] point 5).

## 1. Before the first principle

The first principle creates the location's folder, `product-development/` at the repository's top unless another is recorded, and its `principles/` folder (DEC-002 point 1). So settle two things with the person first.

- **Where the principles live.** Ask whether `product-development/` at the repository's root suits them. For another folder, run `pkit product set-location <path>` on their answer: running it is the consent to recording it. For the default, do nothing, since the first command that writes records it and says so. Where the folder already holds files of another kind, that first write is refused, and the person names another folder.
- **Who may read them.** The files are as public as the repository that holds them. Ask whether that suits the person. Principles they want private belong in a private repository, chosen now, since version control keeps whatever was once written.

## 2. Start a principle

Ask the person for the principle, field by field. Each is in their words:

- **The title:** a short name for it.
- **The statement:** the principle in one sentence.
- **The field:** where it belongs, such as the psychology of habits.
- **The mechanism:** why it works, through what it acts on people.
- **In full,** where one sentence leaves something out. They may leave it out.
- **Where it holds:** the people, settings and times it is known to hold for, and where it does not. They may leave it out.

Where you would phrase a field otherwise, propose the words, and use them only once the person agrees.

The first principle also needs the **origin**, a short name for this repository's principles, such as `habits-lab`: lower-case words of letters and digits, the first beginning with a letter, joined by single hyphens. Every principle's id begins with it, and it never changes, so agree one that will last. The command records it.

```
pkit product new-principle --title "<title>" --statement "<statement>" --field "<field>" --mechanism "<mechanism>" [--in-full "<text>"] [--where-it-holds "<text>"] [--origin <origin>]
```

It prints the id it gave. Show the person the principle through `pkit product show <id>`.

## 3. Change its words

```
pkit product edit-principle <id> [--title "<title>"] [--statement ...] [--field ...] [--mechanism ...] [--in-full ...] [--where-it-holds ...] [--clear in-full|where-it-holds]
```

Each field given replaces its words whole, and its id stays. A verdict given on the principle as it stood counts for nothing once its words change, until the person gives it again or confirms that it still holds (DEC-002 point 7). The command names each such verdict. Tell the person, and offer to take each again, as step 4 says, or to confirm it, as `looking-again.md` says. A change to a principle's words also makes each principle use of it, and each intended experience that answers it, need a look: the command names them as warnings, and `looking-again.md` takes them.

## 4. A verdict on each study

A study counts for a principle only once the person gives their verdict that it applies ([product-development:DEC-001-product-development-discipline] point 5). Research that is not judged moves nothing.

1. **The study is a record of the evidence file beside the principle,** `principles/evidence.yaml`, which the first principle starts. Where the person brings a study it does not hold, add it with the evidence capability, the excerpt read from standard input:

   ```
   pkit evidence add <location>/principles --id <slug> --source-url <url> --fetched-at <YYYY-MM-DD> [--title "<title>"]
   ```

   The excerpt is the study's own words the verdict rests on. Take it only from the person or from the source they named, never from memory.
2. **Ask the verdict,** as the dispatcher's "Asking a judgement" says. Set out the principle as it stands and what the study found, then offer the three verdicts with your recommendation:
   - **applies:** the study supports the principle for the people and settings it names;
   - **does not apply:** it bears on something else, or on people the principle is not about;
   - **goes against:** it finds the opposite.
3. **Confirm and record it.** Run the command without the flag, show the person the question it prints, and on their confirmation run it again with the flag:

   ```
   pkit product judge-study <principle> <study> applies|does-not-apply|goes-against --person-decided
   ```

   It keeps the verdict with who gave it, the day, and a fingerprint of the principle as it stood, in the principle's research file. A verdict given again replaces the study's earlier one.

Where a principle cites no study, say plainly that its support is *assumed*, and that the person may go on with it so (DEC-001 point 3). On their yes, the capability's researcher looks into it on the web, as `research.md` says, and each study its note cites comes to this step for a verdict.

## 5. See where they stand

```
pkit product show <id>
pkit product status
```

`show` gives a principle's words, its support, and each study with the verdict, who gave it and when; a verdict on an earlier version is shown apart. `status` lists every principle with its support, the studies found to go against it and the verdicts that no longer count. Read them to the person as they print.

## Example

The person keeps `product-development/` and a public repository. They describe their principle, and you propose a statement from their words: "People keep a habit going if one missed day does not wipe out their progress." They agree, give the field, the psychology of habits, and the mechanism in their own words: a lapse that costs nothing keeps the person's sense that the habit is theirs. They choose the origin `habits-lab`. You run:

```
pkit product new-principle --origin habits-lab --title "A missed day keeps progress" --statement "People keep a habit going if one missed day does not wipe out their progress." --field "psychology of habits" --mechanism "A lapse that costs nothing keeps the person's sense that the habit is theirs."
```

It prints `habits-lab--pri-001`, and records the location and the origin. The person brings a study of streaks in a language app, and pastes the passage it rests on. You add it with `pkit evidence add product-development/principles --id streak-lapse-study ...`, the passage on standard input. You set the principle beside the study, and offer the three verdicts. You recommend *applies*, since the study's people kept going after a forgiven lapse. The person takes it. You run `pkit product judge-study habits-lab--pri-001 streak-lapse-study applies`, show them the question it prints, and on their yes run it again with `--person-decided`. `pkit product show habits-lab--pri-001` now shows its support as *researched*.
