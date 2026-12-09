---
id: DEC-088
title: The designer stages an openly licensed font through one command, and only the person commits it
status: proposed
date: 2026-12-09
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the designer may put a font a brand needs into a version of the project's own brand that is not yet released, without committing it, so a round on a new brand can start before a person adds its fonts. It does so only through one command of the capability, which takes the font from one of two places: the Google Fonts repository at a pinned commit, or a font the project already commits with its licence. The command checks the licence by what a machine can read, writes the font unchanged with its licence, and prints where each file came from and its hash. The designer lists each staged font for the person at its hand-off, and only the person's word commits one. It releases no version that holds a staged font. Any other font goes to the person, as before. A render reads a staged font only in the checkout it lies in, and every other checkout refuses it as missing until the person commits it.

## Context

A brand with no base gives every font its pieces draw in, and a missing font refuses the render, naming the font ([visual-communication:DEC-004-brands-and-notations] point 9). The designer may write a version not yet released of the project's own library, and that permission excludes no file, fonts included ([visual-communication:DEC-030-design-agents] point 5). Its definition is narrower: it leaves every font to the person, since a font is committed with its licence only where that licence allows, and the person judges that (DEC-004 point 9). So a round on a new brand cannot start until a person adds its fonts. Drawing project-kit's own brand found this ([project-kit#3603](https://github.com/aleskalfas/project-kit/issues/3603); [project-kit#3611](https://github.com/aleskalfas/project-kit/issues/3611)).

A brand's variants each give another character ([visual-communication:DEC-083-variants-and-rounds] point 1), and type carries much of it. Each variant passes its checks before the person sees it, so each needs its fonts to render.

## Decision

**The designer may stage a font: through the capability's command for it, from one of two sources, under one of three open-font licences a machine check confirms, written unchanged with its licence into a version not yet released of the project's own brand, and left uncommitted. Only the person's word commits a staged font, and no version that holds one is released. Any other font the designer never writes, and asks the person for, as before. This narrows what DEC-030 point 5 lets the designer write, which excludes no font, and widens what the designer's definition allowed, which left every font to the person.**

### 1. Only through one command, from two sources

- **One command.** The designer stages a font only through the capability's command `pkit visual stage-font`, never by hand: it puts no font file into a brand's version by other means, save bringing back a chosen variant's copy, which holds only fonts the command staged (point 6).
- **The Google Fonts repository.** A family of Google's font repository on GitHub, fetched through GitHub's API at a commit the command pins. The API is one host, which a sandbox can allow alone.
- **A font the project already commits.** A font file and its licence file that a library copy or a released library version in the project's committed tree holds, such as a brand the capability ships, copied. Whoever committed it judged its licence then.
- **No other source.** The command refuses any other, such as a foundry's site, a mirror or a file on the machine, and the font goes to the person (point 7).

### 2. The command checks the licence by what a machine can read

It stages a font only where all of these hold:
- **Where the repository files it.** In the Google Fonts repository the family lies in its licence's folder: `ofl/` for the SIL Open Font License 1.1, `apache/` for the Apache License 2.0, `ufl/` for the Ubuntu Font Licence 1.0. The `license:` field of the family's `METADATA.pb` names the same licence.
- **What the font says of itself.** The font's name table gives a licence description and a licence address (name IDs 13 and 14) that name the same licence, the address one the command knows for it. A copied font meets this test too, and must be under one of the same three licences.
- **Its licence file, and its notice.** The licence file the family's folder holds comes with the font, unchanged, and an Apache family's `NOTICE` file too, where one lies there.
- **A static file for each face.** The family has a static font file for each face the designer names, and a family held only as variable fonts is refused. The engine measures a font at its default instance, and draws each run at its weight, which a browser applies to a variable font and the PDF renderer, which drops a font's variations, does not. So a variable font would draw at widths its measure never took.

It matches no licence text. It reads where the repository files the family, what the family's metadata says and what the font says of itself, and asks that they agree.

### 3. Where it writes, and under which names

- **A version not yet released of the project's own brand,** one DEC-030 point 5 lets the designer write, so neither one a final piece's lock names nor one an export was made under.
- **In the brand's version folder,** where a brand's own fonts lie (the capability's reference of files, "Fonts").
- **A folder for each family.** Each family goes into a folder of its own under the version's `fonts/`, named after the family's folder in the Google Fonts repository, or, for a copy, after the font file's name without its extension. Each file keeps its name from its source, so two families' licence files, often of one name, never meet. The command refuses where that folder holds a file of other bytes. A licence's terms do not rest on its file's name, so a renamed licence file would still be unchanged, yet the command renames none, so each file's name and hash match its source.
- **Uncommitted.** The command writes the files and commits nothing.
- **Never** in the location's folder of fonts a brand may not ship ([visual-communication:DEC-002-files-and-validation] point 1), whose fonts a person judged must stay out of a brand; and never in a library the capability ships, a version being built included, whose fonts reach every project and are its maintainers' to add.
- **Its provenance.** For each file it writes, the command prints a block: its path, its sha256, its licence, and the address it came from, the repository's address pinned to the commit or the committed path it was copied from.

### 4. Only the person's word commits a staged font

- **The hand-off lists each.** When the designer hands its work over, it lists every font staged in its checkout with the command's provenance block, names that checkout, and says that the fonts are uncommitted and that the person commits or declines each, judging its licence.
- **Word for word to the person.** Where another agent dispatched the designer, that agent passes the list to the person word for word, as it relays the designer's ship call (DEC-079 point 2).
- **No agent commits one without that word.** No agent, the designer or one that dispatched it among them, commits a staged font except on the person's word naming that font. A commit of a round's work leaves the staged fonts out.
- **No check guards it.** No check can tell a person's commit from an agent's, and a mark an agent writes in a commit proves nothing. An agent that commits a staged font without the person's word commits only a font the machine check cleared, unchanged beside its licence. And a commit hands nothing out: a push or merge does, which stays a person's where it publishes ([visual-communication:DEC-079-designer-releases-own-library] point 1), and a commit that removes the font before then undoes it.

### 5. No version that holds a staged font is released

- **The rule.** The designer releases no version of the project's own library that holds a staged font not yet committed. A release fixes the version's files by their hash (DEC-079 point 1), and once a version is released its findings stop failing (DEC-002 point 7, DEC-004 point 11), so a font only one checkout holds would be fixed into it and then missing everywhere else, failing nothing.
- **At the ship call.** Where the ship call would release a version that holds a staged font (DEC-079 point 2), the designer first asks the person to commit or decline each, and releases once none is left uncommitted. A font the person declines it takes out, and the brand's need of another font goes back to the person before any release.

### 6. Variants, and the checkout a font lies in

- **A variant's fonts go with its copy.** When the designer copies a brand's variant into the agent workspace before drawing the next (DEC-083 point 1), the fonts that variant staged go with the copy.
- **Removed on the person's choice.** Once the chosen variant's sources are back, the designer removes from the brand's version, as a step of its own, each staged font the chosen variant's tokens do not name in their `files` mapping. A set-aside variant's fonts stay only in its copy, and none is ever committed.
- **One checkout.** A staged font lies only in the checkout it was staged in. A round in another checkout, such as another worktree, stages it again with the command, and each hand-off names the checkout its fonts lie in.

### 7. Any other font goes to the person

A font the command refuses the designer never writes, committed or not. It names the font, says why the command refused it, and asks the person to add it, as without this record. Meanwhile the work that needs the font waits (DEC-030 point 4).

### 8. A render reads a staged font only in its checkout

- **The project's files, never the machine's.** A staged font is a file of the brand's version, so the engine reads it in the checkout it lies in, as any file there (DEC-004 point 9). The designer's renders, checks and looks, and the reviewer's reading of them, draw in it.
- **Missing elsewhere.** Every other checkout, continuous integration included, lacks the file until the person commits it. There a render refuses it as missing, and validation fails a font that a version not yet released names and nothing holds (DEC-004 point 11). So where the project runs validation in a gate on each change and before each release, a change whose brand names a staged font cannot pass that gate until the person commits the font. Where it runs none, the brand only fails to render in each other checkout.

## Rationale

**Why stage, not draw in a stand-in.** A face the project already holds would let the round start too. Yet the person would choose among brand variants whose type looks alike, though type carries much of a brand's character (DEC-083 point 1). Once the real font landed, widths and line breaks would change, so the round's checks and its review would run again. A staged font draws what the person will ship, from the first variant.

**Why the person still commits.** A commit publishes nothing: a push or merge does. The reason is the licence judgement. DEC-004 point 9 commits a font only where its licence allows, and a machine's reading of where a file is filed and what it says of itself is evidence for that judgement, not the judgement. Staging moves the fetch, the check and the placing to the designer, and leaves the judgement, and the commit that records it, with the person.

**Why one command and one network source.** A command does the same each time, so a reviewer can check what it did. A designer that fetched by hand, from wherever it found a font, could not be checked. The Google Fonts repository files each family by its licence, describes it in its metadata and keeps its licence beside it, so three things a machine reads must agree, and a pinned commit lets anyone fetch the same bytes again. A foundry's site has no shape a command can read, and each is a host of its own. A font the project already commits had its licence judged when it was committed.

**Why refuse a variable-only family.** Measuring and drawing must use one shape, or every box is the wrong size (DEC-004, Rationale). Many families in the repository are held only as variable fonts, so those go to the person until the engine measures at a weight.

**Why no release while a font is staged.** The checks that keep a brand from landing without its fonts fail only while its version is not yet released. Released with a staged font, the version would fix a file other checkouts lack, and the checks would no longer fail on it.

**Why the brand's version, not the location's folder of fonts.** A font a brand may ship lies in the brand's version beside its licence (DEC-004 point 9). The location's folder holds the fonts a brand may not ship, named by their hash, whose licences a person judged. A staged font passes the open-licence check, so it lies where such fonts lie.

**Why DEC-004 point 9 gains a sentence.** Its words "committed files" would read as forbidding a render from a staged font. What that point guards against is a font that differs between machines, and a staged font is the project's file, the same in every checkout once committed and missing in each that lacks it.

### Alternatives considered

- **Drawing in a stand-in face the project already holds, until the person adds the real font.** Rejected: the variants' type would look alike, and the round's checks and review would run again once the real font changed widths and line breaks.
- **The designer commits a font the check clears.** Rejected: the licence judgement stays the person's (DEC-004 point 9), and a machine check is evidence for it, not it.
- **Fetching from the font's own publisher too.** Rejected: a publisher's site has no shape a command can read, and each is another host to allow.
- **Matching the licence file's text against the published licences.** Rejected: a match of prose judges text, and a copyright line or a reserved name changes it. Where the repository files the family and what the font says of itself are fields a machine reads.
- **A check that no commit adds a staged font without the person's word.** Rejected: no check can tell who made a commit, so it would guard nothing. Point 4 says why its absence is safe.
- **Staging in the location's folder of fonts a brand may not ship.** Rejected: that folder holds fonts a person judged may not ship with a brand, and a staged font is one that may.

## Implications

- **Edits made in this change once this record is accepted,** each citing it. Accepting this record accepts them (COR-066 point 5).
  - **DEC-030 point 5, "What people write,"** comes to add, under a version not yet released of the project's own library, that a font the designer writes there only as this record decides: staged through the capability's command, from a source and under a licence it names, unchanged with its licence, uncommitted, and listed in its hand-off for the person to commit (refinement per this record, points 1 to 4).
  - **DEC-030 point 5, "Never,"** comes to add a font written other than through the command; a staged font committed without the person's word naming it; a font in the location's folder of fonts a brand may not ship; a font in a library the capability ships; and the release of a version that holds a staged font not yet committed (refinement per this record, points 1, 3, 4 and 5).
  - **DEC-004 point 9, "Never a font found on the machine,"** comes to add that the render reads a brand's font in the checkout it runs in, so a font staged and not yet committed draws there alone, and is missing in every other (refinement per this record, point 8).
- **The build,** under [project-kit#3611](https://github.com/aleskalfas/project-kit/issues/3611), once this record is accepted:
  - **The command `pkit visual stage-font`,** with its checks of points 1 to 3, the removal of point 6 and its tests.
  - **The graphic designer's definition** comes to say what points 1 to 8 decide, in place of leaving every font to the person, and that its round on a brand with no base starts once it has staged the brand's fonts.
  - **The capability's reference of files,** in "Fonts", comes to name the designer's staging and the folder for each family, and its command reference the new command.
- **Read against this record, and left as they stand:** DEC-002 point 1, whose folder of fonts stays the person's; DEC-079 points 1 and 2, whose release at the ship call this record holds until each staged font is committed or declined, a condition on the designer's step that leaves what the release does unchanged; DEC-083 point 1, whose variants this record lets render and whose copies carry their fonts; and [visual-communication:DEC-086-brand-brief] point 3, whose variants answer the brand's brief in the fonts the designer stages.
