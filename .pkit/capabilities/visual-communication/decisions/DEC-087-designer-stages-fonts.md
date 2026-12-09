---
id: DEC-087
title: The designer stages an openly licensed font in a brand's version, and the person commits it
status: proposed
date: 2026-12-09
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the designer may download a font a brand needs and put it, unchanged and with its licence file, into a version of the project's own brand that is not yet released. It does so only where a check it can name shows that the licence allows a public repository: the font comes from its own publisher or from the Google Fonts repository, and the licence file beside it is one of three open-font licences. It never commits the font. It names each such file, with its licence and where it came from, when it hands its work over, and the person commits it, judging each licence as they do. A font that fails that check, or whose licence forbids a public repository, the designer never writes: it names the font and asks the person to add it, as before. So a round on a new brand can start before a person has added its fonts. A render reads the font in the designer's own checkout. Every other checkout refuses it as a missing font until the person commits it, so the brand cannot land without its fonts.

## Context

A brand with no base gives every font its pieces draw in. A missing font refuses the render, naming the font ([visual-communication:DEC-004-brands-and-notations] point 9). The designer writes the files a person writes in the location ([visual-communication:DEC-030-design-agents] point 5), yet that point says nothing of a font. Its definition leaves fonts to the person, since a font is committed with its licence only where that licence allows, and the person judges that (DEC-004 point 9). So a round on a new brand cannot start until a person adds its fonts. Drawing project-kit's own brand found this ([project-kit#3603](https://github.com/aleskalfas/project-kit/issues/3603); [project-kit#3611](https://github.com/aleskalfas/project-kit/issues/3611)).

A brand's variants each give another character ([visual-communication:DEC-083-variants-and-rounds] point 1), and type carries much of a brand's character. Each variant passes its checks before the person sees it, so each needs its fonts to render.

## Decision

**The designer may stage a font: write it, unchanged and beside its licence file, into a version not yet released of the project's own brand, uncommitted, where the font comes from a source this record names and its licence is one this record names. The hand-off names each staged file for the person to commit. Any other font it never writes, and asks the person for, as before. This refines what the designer may write ([visual-communication:DEC-030-design-agents] point 5).**

### 1. Where the designer may stage a font

- **In a brand's version not yet released, of the project's own library,** one the designer may write by DEC-030 point 5. It is not a version a final piece's lock names, nor one an export was made under, which that point keeps from it.
- **Unchanged, beside its licence file,** in the brand's version folder, where a brand's own fonts lie (DEC-004 point 9).
- **Never committed by the designer.** The staged files stay uncommitted until the person commits them (point 3).
- **Never in the location's folder of fonts a brand may not ship** ([visual-communication:DEC-002-files-and-validation] point 1). That folder holds the fonts whose licence keeps them out of a brand, which point 4 leaves to the person.
- **Never in a library the capability ships,** a version being built included. Its fonts reach every project, and they are whoever maintains the capability's to add.
- **A variant set aside takes its fonts with it.** A font only a variant the person set aside draws in, the designer takes out of the brand's version with the rest of that variant (DEC-083 point 1).

### 2. Only a font whose licence allows a public repository, by a check the designer can name

The designer stages a font only where all of these hold:
- **Its source.** It fetched the font over the network from one of two places: the font's own publisher, where that publisher releases it, such as its foundry's site or its own source repository; or the Google Fonts repository, which keeps each family's licence file beside its fonts. A mirror, a site that gathers fonts from others, or a copy found on the machine is no source.
- **Its licence file.** It fetched the licence file from the same place, beside the font.
- **Its licence.** That file is the SIL Open Font License 1.1, the Apache License 2.0 or the Ubuntu Font Licence 1.0, its terms as published, with only its notice of copyright and any reserved font name filled in. Each lets anyone pass the file on unchanged, in a repository anyone may read.

### 3. The hand-off names each file the person commits

Where the designer hands its work over, it names, for each font it staged:
- the font file and its licence file, by their paths;
- the licence, by name, and the address each was fetched from;
- that the files are uncommitted, and that the person commits them, judging each licence as they do.

The person may commit them, or not. A font the person does not commit leaves the brand unable to render anywhere else (point 5).

### 4. Any other font is never written, and goes to the person

A font whose licence forbids a public repository, or which the check of point 2 does not clear, the designer never writes, committed or not. That covers a font from another source, one with no licence file beside it, one under another licence, and one whose licence adds a term. The designer names the font, says why it did not stage it, and asks the person to add it, as it does without this record. Meanwhile the work that needs the font waits (DEC-030 point 4).

### 5. A render reads the staged font in the designer's checkout, and refuses elsewhere

- **The project's files, never the machine's.** DEC-004 point 9 holds fonts to the project's files, since a font found on the machine differs between machines and continuous integration. A staged font is a file of the brand's version, so the engine reads it in the checkout it lies in, as it reads any file there. The designer's renders, checks and looks, and the reviewer's reading of them, draw in it.
- **Refused elsewhere.** Every other checkout, continuous integration included, lacks the file until the person commits it. There a render refuses it as a missing font, and validation fails a font a brand names that nothing holds (DEC-004 point 11). So a change whose brand names a staged font cannot pass its checks until the person commits the font.

## Rationale

**Why stage, not draw in a stand-in.** A face the project already holds would let the round start too. Yet the person would choose among brand variants whose type looks alike, though type carries much of a brand's character (DEC-083 point 1). Once the real font landed, widths and line breaks would change, so the round's checks and its review would run again. A staged font draws what the person will ship, from the first variant.

**Why the person still commits.** A commit puts the file in the repository's history for good, and a public repository hands it to anyone. DEC-004 point 9 commits a font only where its licence allows, and that judgement stays the person's. Staging moves only the fetch and the placing to the designer, and leaves the commit, and the judgement with it, where it was.

**Why a named source and a named licence.** The designer cannot judge a licence as a person does. It can check where a file came from and which licence lies beside it. Three licences, each of which lets anyone pass the file on unchanged, cover the openly licensed fonts a brand most often needs; a publisher's own release, or the Google Fonts repository, keeps the licence beside the font. Anything the check does not clear goes to the person, as every font does without this record, so a narrow check costs a question, never a font written that may not be.

**Why the brand's version, not the location's folder of fonts.** A font a brand may ship lies in the brand's version beside its licence (DEC-004 point 9). The location's folder holds the fonts a brand may not ship, named by their hash, whose licences a person judged. A staged font passes the open-licence check, so it lies where such fonts lie, and the folder whose fonts need a person's judgement stays the person's.

**Why the hand-off names source and licence.** The person judges each licence at the commit. With the file's path, its licence and the address it came from, the person can check the designer's reading without searching for it.

**Why DEC-004 point 9 keeps its rule, with one sentence added.** The render already reads the brand's files in the checkout it runs in. What that point guards against is a font that differs between machines. A staged font is the project's file, the same in every checkout once committed, and refused as missing in each checkout that lacks it. The refusal and the failed validation keep the brand from landing without its fonts, so no new guard is needed. Its words "committed files" would read as forbidding a render from a staged font, so it gains a sentence saying where the render reads.

### Alternatives considered

- **Drawing in a stand-in face the project already holds, until the person adds the real font.** Rejected: the variants' type would look alike, though type carries much of a brand's character, and the round's checks and review would run again once the real font changed widths and line breaks.
- **The designer commits a font the check clears.** Rejected: the commit is what hands the file on for good, and judging a licence stays the person's (DEC-004 point 9).
- **Any source and any licence the designer reads as allowing a public repository.** Rejected: that is a judgement of a licence's text, which the designer cannot be held to. A named source and a named licence can be checked.
- **Staging in the location's folder of fonts a brand may not ship.** Rejected: that folder holds the fonts a person judged may not ship with a brand, and a staged font is one that may.
- **A guard that no commit names a staged font.** Rejected: the missing-font refusal and the failed validation already keep such a commit from passing.

## Implications

- **Edits made in this change once this record is accepted,** each citing it. Accepting this record accepts them (COR-066 point 5).
  - **DEC-030 point 5, "What people write,"** comes to add, under a version not yet released of the project's own library, that a font the designer writes there only as this record decides: staged, unchanged with its licence file, uncommitted, from a named source under a named licence, and named in its hand-off for the person to commit (refinement per this record, points 1 to 3).
  - **DEC-030 point 5, "Never,"** comes to add a font in the location's folder of fonts a brand may not ship, a font in a library the capability ships, and any font this record's check does not clear (refinement per this record, points 1 and 4).
  - **DEC-004 point 9, "Never a font found on the machine,"** comes to add that the render reads a brand's font in the checkout it runs in, so a font staged and not yet committed draws there alone, and refuses as missing in every other (refinement per this record, point 5).
- **The build,** under [project-kit#3611](https://github.com/aleskalfas/project-kit/issues/3611), once this record is accepted:
  - **The graphic designer's definition** comes to say what points 1 to 5 decide, in place of leaving every font to the person, and to say that its round on a brand with no base starts once it has staged the brand's fonts.
  - **The capability's reference of files,** where it says who writes a brand's fonts, comes to name the designer's staging.
- **Read against this record, and left as they stand:** DEC-002 point 1, whose folder of fonts stays the person's; DEC-083 point 1, whose variants this record lets render; and [visual-communication:DEC-086-brand-brief] point 3, whose variants answer the brand's brief in the fonts the designer stages.
