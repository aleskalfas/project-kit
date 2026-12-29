---
reader: user
kind: reference
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/product-development/package.yaml
      record:
        - product-development:DEC-001
        - product-development:DEC-001#1
        - product-development:DEC-001#2
        - product-development:DEC-001#3
        - product-development:DEC-001#4
        - product-development:DEC-001#5
        - product-development:DEC-001#6
        - product-development:DEC-001#7
        - product-development:DEC-001#8
        - product-development:DEC-001#9
        - product-development:DEC-001#10
        - product-development:DEC-001#11
        - product-development:DEC-002
        - product-development:DEC-002#1
        - product-development:DEC-002#2
        - product-development:DEC-002#3
        - product-development:DEC-002#4
        - product-development:DEC-002#6
        - product-development:DEC-002#7
        - product-development:DEC-003
        - product-development:DEC-003#1
        - product-development:DEC-003#3
        - product-development:DEC-003#5
        - product-development:DEC-003#6
        - product-development:DEC-004
        - product-development:DEC-004#6
        - product-development:DEC-004#8
---

# product-development capability

product-development decides what a product is and why it works for the people it is for, and keeps that true for as long as the product lives. You state the experience the product means to give its people. The capability helps you ground it in principles of how people behave, each backed by research, and has each choice about the product name how those principles are used in it. Each principle used in your product is tested with your product's own people, the expectation written down before the test runs. How sure your product can be of a principle is worked out from that research and those tests, never written by hand. It suits any kind of product: an app, a service, a place or a physical thing ([product-development:DEC-001-product-development-discipline] point 1).

The capability decides what is built and why. It builds nothing: the drawing, the code and the making stay with the capabilities that build, such as visual-communication and software-engineering.

## What this capability ships

- `decisions/` — the principles the capability fixes:
  - [product-development:DEC-001-product-development-discipline]: what it carries and leaves for later, who decides in it, its name and words, how support is worked out, a principle use, an experience test, research, its seams, and how it credits its sources.
  - [product-development:DEC-002-product-data-model]: its data: where a project's files live, how they are laid out, ids, and what rests on what.
  - [product-development:DEC-003-product-research]: research: where a researcher's note is saved, and how it waits on your verdicts.
  - [product-development:DEC-004-product-guide]: the guide, the agent you start a session as to work on a product.

This is a provisional release. Its data shapes may change between release candidates until its first release that is not a candidate, and a change between candidates ships no migration: a project trying a candidate moves its files by the change's notes (point 10).

## What its first release does not do yet

- **It holds its records, and no commands, skill or agent yet.** Its records decide them, and later releases build them.
- **A researcher of your own field** joins only once the general researcher comes back thin for a field a product in a real trial leans on ([product-development:DEC-003-product-research] point 6).
- **It hands no work on in a fixed form.** Until a later record decides that form, you carry your product choices to the capabilities that build.
- **It guides no route of stages,** from a first mock-up to a version people use, and does not put a product live or run it. A project runs its route by its own means meanwhile, and this capability holds the chain each stage rests on (point 2).

## The chain

For each product, in this order, though you may start anywhere (point 3):

1. **The context:** what in the world bears on the product. Each part is a *factor*: a principle, a change under way in technology, the economy or society, a shift in what people do, or a condition true today that may not last.
2. **The intended experience:** what the product means its people to feel, understand or be able to do, and the interaction that brings it about. Where you start from the experience you want, the capability takes it as a hypothesis, and checks it against the context once the context is built.
3. **The qualities** the product must have for that interaction, such as calm, or forgiving.
4. **The product choices:** each thing the product is or does, such as a habit app's home screen showing progress first, or a café's tables standing far apart. Each names the qualities it serves, the principle uses it rests on and the factors it answers.
5. **Experience tests** with the product's own people, each testing whether a principle use holds for them.

Beside the chain sits research, which informs and never validates. A change to the product later goes through the same chain (point 1).

## Its words

- **A principle** is a stable pattern in how people behave, such as "people keep a habit going if one missed day does not wipe out their progress". It names its field and is kept across products.
- **A principle use** is a principle in one product, with the argument that it works there: in this setting, the mechanism through which its product choices work on people, and the outcome expected. Which choices act through it is worked out from the choices that name it. It is a record of its own, and a product choice names it, never the bare principle (point 6).
- **An experience test** is declared before it runs: the bar it must reach, the reason, naming the principle use it tests, and when the result is read. You say what the test measured, an agent records it on your word, and whether it met the bar is worked out (point 7).
- **Support** says how sure the product can be. A principle is *assumed* or *researched*, and research counts only once you accept that a study applies. A principle use adds *borne out here* or *contradicted here*, from experience tests or from lean-business experiments you link to it, the latest decided one counting. A product choice resting on a principle use that is *assumed* or *contradicted here* shows as at risk. A verdict, test or experiment taken against an earlier version of what it judged counts for nothing until you confirm it still holds (point 5).

## Your files, research and the guide

- **Your files.** A project keeps its principles in a shared `principles/` folder and each product in a folder of its own under `products/`, both inside one folder at the repository's root, `product-development/` unless you record another before the first ([product-development:DEC-002-product-data-model] points 1 and 3). Every file is YAML, bound to a schema the capability ships, and written by its commands, each judgement on your word (point 2).
- **One file for each thing something else rests on,** so a change flags only what rests on it, and an argument is kept apart from what was found about it (point 4).
- **A principle's id carries its origin,** a short name you give the repository's principles with the first one, such as `habits-lab--pri-007`, so a copy keeps its id (point 6).
- **Needs a look.** Each judgement keeps a fingerprint of what it rests on. Where that changes, the record shows as needing a look, and you edit it or confirm, with a reason, that it still holds (point 7).
- **Research.** On your yes, a researcher searches the web for one question about one principle or factor, and saves a note beside it ([product-development:DEC-003-product-research] point 1). A note moves nothing until you give a verdict on each study it cites (point 3), and a researcher is given the id it serves and the question you said yes to, and nothing else of your product (point 5).
- **The guide.** You start a session as the guide to work on a product. It has no web tools and starts only the general researcher ([product-development:DEC-004-product-guide] point 6). It commits on your word and never pushes (point 8).

The capability does not use *design*, *experiment*, *check*, *decision*, *use case* or *feature* for its own things, since the methodology and the capabilities beside it use them for their own (point 4).

## Adopter setup

Install the evidence capability first, then this one:

```
pkit capabilities install evidence
pkit capabilities install product-development
```

Its commands answer to `pkit product`, once a later release ships them (point 4).

## Seams with other capabilities

- **lean-business:** it reads a variant handed over as lean-business's specification, the specification's structured file, by that file's own version, and runs none of lean-business's commands. lean-business need not be installed where the file is read (point 9).
- **visual-communication:** how a visual brief refers to one of this capability's principles is visual-communication's to decide (points 4 and 9).
- **A work tracker:** met only through the work-tracking role, never by a capability's name (point 9).
- **One repository, by your choice:** a product keeps the principles it uses in its own repository (point 9).

## Credits and sources

The method comes from *Vision in Design* (Paul Hekkert and Matthijs van Dijk, BIS Publishers, 2011). Testing with people draws on *Lean UX* (Jeff Gothelf and Josh Seiden), and interviewing on *Lean Customer Development* (Cindy Alvarez). The form of a principle use's argument comes from design propositions (David Denyer, David Tranfield and Joan Ernst van Aken, 2008) and realist evaluation (Ray Pawson and Nick Tilley, 1997).

The capability tells the method in its own words and with its own examples, and ships no passage of any source (point 11).

## Citing this capability's decisions

Its decisions are cited as [the decisions README, "Citing"](../../decisions/README.md#citing) sets out for a capability's records.

## Dependencies

- **The evidence capability,** whose records a principle and any other factor cite as their research (point 8).
