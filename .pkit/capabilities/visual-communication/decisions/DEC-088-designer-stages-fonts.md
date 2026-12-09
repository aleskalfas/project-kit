---
id: DEC-088
title: The designer stages an openly licensed font through one command, and only the person commits it
status: proposed
date: 2026-12-09
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the designer may put a font a brand needs into a version of the project's own brand that is not yet released, without committing it, so a round on a new brand can start before a person adds its fonts. It does so only through one command of the capability, which takes the font from one of two places: the Google Fonts repository, at a commit of its default branch, or a font the project already commits with its licence. The command checks the licence by what a machine can read, writes the font unchanged with its licence, and prints where each file came from and its hash. The designer lists each staged font for the person at its hand-over, and only the person's word commits one. The release refuses a version that holds a font not committed, so no staged font is released. Any other font goes to the person, as before. A render reads a staged font only in the checkout it lies in, and every other checkout refuses it as missing until the person commits it.

## Context

A brand with no base gives every font its pieces draw in, and a missing font refuses the render, naming the font ([visual-communication:DEC-004-brands-and-notations] point 9). The designer may write a version not yet released of the project's own library, and that permission excludes no file, fonts included ([visual-communication:DEC-030-design-agents] point 5). Its definition is narrower: it leaves every font to the person, since a font is committed with its licence only where that licence allows, and the person judges that (DEC-004 point 9). So a round on a new brand cannot start until a person adds its fonts. Drawing project-kit's own brand found this ([project-kit#3603](https://github.com/aleskalfas/project-kit/issues/3603); [project-kit#3611](https://github.com/aleskalfas/project-kit/issues/3611)).

A brand's variants each give another character ([visual-communication:DEC-083-variants-and-rounds] point 1), and type carries much of it. Each variant passes its checks before the person sees it, so each needs its fonts to render.

## Decision

**The designer may stage a font: through the capability's command for it, from one of two sources, under one of three open-font licences a machine check confirms, written unchanged with its licence into a version not yet released of the project's own brand, and left uncommitted. Only the person's word commits a staged font, and the release refuses a version that holds a font not committed. Any other font the designer never writes, and asks the person for, as before. This narrows what DEC-030 point 5 lets the designer write, which excludes no font, and widens what the designer's definition allowed, which left every font to the person.**

### 1. Only through one command, from two sources

- **One command.** The designer stages a font only through the capability's command `pkit visual stage-font`, never by hand: it puts no font file into a brand's version by other means, save bringing back a chosen variant's copy, which holds only fonts the command staged (point 6).
- **The Google Fonts repository.** A family of Google's font repository on GitHub, fetched through GitHub's API at a commit of that repository's default branch, which the command pins: the branch's head when it fetches. It takes no commit the designer names, since GitHub serves a fork's commit under the parent repository's address. The API is one host, which a sandbox can allow alone.
- **A font the project already commits.** A font file and its licence file that a library copy or a released library version in the project's committed tree holds, such as a brand the capability ships, copied. Whoever committed it judged its licence then.
- **No other source.** The command refuses any other, such as a foundry's site, a mirror or a file on the machine, and the font goes to the person (point 7).

### 2. The command checks the licence by what a machine can read

It stages a font only where all of these hold:
- **Where the repository files it.** In the Google Fonts repository the family lies in its licence's folder: `ofl/` for the SIL Open Font License 1.1, `apache/` for the Apache License 2.0, `ufl/` for the Ubuntu Font Licence 1.0. The `license:` field of the family's metadata file names the same licence.
- **What the font says of itself.** The font's name table gives a licence description and a licence address (name IDs 13 and 14) that name the same licence, the address one the command knows for it. A copied font meets this test too, and must be under one of the same three licences.
- **Its licence file, and its notice.** The licence file the family's folder holds comes with the font, unchanged, and an Apache family's `NOTICE` file too, where one lies there.
- **A static file for each face.** The family has a static font file for each face the designer names, and a family held only as variable fonts is refused. The engine measures each font at its default weight. A browser draws a variable font at the weight each run asks for, so the text would take widths the measure never took. The PDF renderer draws it only at its default weight, so each run would lose its weight.

It matches no licence text. It reads where the repository files the family, what the family's metadata says and what the font says of itself, and asks that they agree.

### 3. Where it writes, and under which names

- **A version not yet released of the project's own brand,** one DEC-030 point 5 lets the designer write, so neither one a final piece's lock names nor one an export was made under.
- **In the brand's version folder,** where a brand's own fonts lie (DEC-004 point 9).
- **A folder for each family.** Each family goes into a folder of its own, inside one folder that holds the version's fonts. The family's folder is named after the family's folder in the Google Fonts repository, or, for a copy, after the font file's name without its extension. The command refuses where that folder holds a file of other bytes.
- **Names kept.** The command renames no file. Each keeps its source's name, so its name and hash match its source, and two families' licence files, often of one name, never meet.
- **Uncommitted.** The command writes the files and commits nothing.
- **Never** in the location's folder of fonts a brand may not ship ([visual-communication:DEC-002-files-and-validation] point 1), whose fonts a person judged must stay out of a brand; and never in a library the capability ships, a version being built included, whose fonts reach every project and are its maintainers' to add.
- **Its provenance.** For each file it writes, the command prints a block: its path, its sha256, its licence, and the address it came from, the repository's address pinned to the commit or the committed path it was copied from.

### 4. Only the person's word commits a staged font

- **The hand-over lists each.** When the designer hands its work over, it lists every font staged in its checkout with the command's provenance block, names that checkout, and says that the fonts are uncommitted and that the person commits or declines each, judging its licence.
- **Word for word to the person.** Where another agent dispatched the designer, that agent passes the list to the person word for word. The person judges each font from its block, and a summary could drop a file or its source.
- **No agent commits one without that word.** No agent, the designer or one that dispatched it among them, commits a staged font except on the person's word naming that font. A commit of a round's work leaves the staged fonts out.
- **What is guarded, and what is not.** No check can tell a person's commit from an agent's, and a mark an agent writes in a commit proves nothing. So nothing stops an agent that commits a staged font without the person's word. Once made, that commit stays in the branch's history: a push of the branch carries it to the remote, and a merge, squashed or not, lands the font wherever the branch's tip holds it. What holds even then: the font is one the machine check cleared, unchanged beside its licence; whatever carries the branch out of the repository stays a person's where it publishes ([visual-communication:DEC-079-designer-releases-own-library] point 1, COR-072 points 7 and 8); and the release refuses only a font not committed (point 5), so a font committed without the word is released like any other.

### 5. No version that holds a staged font is released

- **The rule.** No version of the project's own library that holds a font not committed is released. A released version never changes ([visual-communication:DEC-003-change-over-time] point 6), and its release fixes the version's folder by a hash ([visual-communication:DEC-014-own-library-needed-release] point 1). Released with a font only one checkout holds, the version fails in every other checkout, since its folder no longer matches that hash (DEC-003 points 4 and 9, DEC-014 point 5). It cannot drop the font, and a final piece that locks it never moves its lock (DEC-003 point 8). So, while a final piece locks that version, committing the font is the only mend, and the person can no longer decline it.
- **The release refuses it.** The release refuses a version that holds a font file not committed, naming each, and saying that the person commits or declines it. Whether a file is committed is a fact a machine reads, so the rule does not rest on the designer alone.
- **At the ship call.** Where the ship call would release a version that holds a staged font (DEC-079 point 2), the designer first asks the person to commit or decline each, and releases once none is left uncommitted. A font the person declines it takes out, and the brand's need of another font goes back to the person before any release.

### 6. Variants, and the checkout a font lies in

- **A variant's fonts go with its copy.** When the designer copies a brand's variant into the agent workspace before drawing the next (DEC-083 point 1), the fonts that variant staged go with the copy.
- **Removed on the person's choice.** Once the chosen variant's sources are back, the designer removes from the brand's version, as a step of its own, each staged font that no font family of the chosen variant's tokens names. A set-aside variant's fonts stay only in its copy, and none is ever committed.
- **One checkout.** A staged font lies only in the checkout it was staged in. A round in another checkout, such as another worktree, stages it again with the command, and each hand-over names the checkout its fonts lie in.

### 7. Any other font goes to the person

A font the command refuses the designer never writes, committed or not. It names the font, says why the command refused it, and asks the person to add it, as without this record. Meanwhile the work that needs the font waits (DEC-030 point 4).

### 8. A render reads a staged font only in its checkout

- **The project's files, never the machine's.** A staged font is a file of the brand's version, so the engine reads it in the checkout it lies in, as any file there (DEC-004 point 9). The designer's renders, checks and looks, and the reviewer's reading of them, draw in it.
- **Missing elsewhere.** Every other checkout, continuous integration included, lacks the file until the person commits it. There a render refuses it as missing, and validation fails a font that a version not yet released names and nothing holds (DEC-004 point 11). So where the project runs validation in a gate on each change and before each release, a change whose brand names a staged font cannot pass that gate until the person commits the font. Where it runs none, the brand only fails to render in each other checkout.

## Rationale

**Why stage, not draw in a stand-in.** A face the project already holds would let the round start too. Yet the person would choose among brand variants whose type looks alike, though type carries much of a brand's character (DEC-083 point 1). Once the real font landed, widths and line breaks would change, so the round's checks and its review would run again. A staged font draws what the person will ship, from the first variant.

**Why the person still commits.** The reason is the licence judgement. DEC-004 point 9 commits a font only where its licence allows, and a machine's reading of where a file is filed and what it says of itself is evidence for that judgement, not the judgement. Staging moves the fetch, the check and the placing to the designer, and leaves the judgement, and the commit that records it, with the person.

**Why one command and one network source.** A command does the same each time, so a reviewer can check what it did. A designer that fetched by hand, from wherever it found a font, could not be checked. The Google Fonts repository files each family by its licence, describes it in its metadata and keeps its licence beside it, so three things a machine reads must agree. A commit of its default branch, which the command picks, lets anyone fetch the same bytes again and is the repository's own. A foundry's site has no shape a command can read, and each is a host of its own. A font the project already commits had its licence judged when it was committed.

**Why refuse a variable-only family.** Measuring and drawing must use one shape, or every box is the wrong size (DEC-004, Rationale). Many families in the repository are held only as variable fonts, so those go to the person until the engine measures at a weight.

**Why the release refuses a font not committed.** A released version cannot drop a file, so a font released before the person judged it could no longer be declined while a final piece locks that version, and every checkout without it would fail. The designer's care alone would leave that to the one actor point 4 cannot check, while the release can read whether each font file is committed. Only fonts are refused: the version's other new files, such as its tokens and pictures, are committed with the round's work, and only a font waits on the person's licence judgement.

**Why the brand's version, not the location's folder of fonts.** A font a brand may ship lies in the brand's version beside its licence (DEC-004 point 9). The location's folder holds the fonts a brand may not ship, named by their hash, whose licences a person judged. A staged font passes the open-licence check, so it lies where such fonts lie.

**Why DEC-004 point 9 changes its words.** Its title, its bullet "Never a font found on the machine" and its reason speak of committed files, which would read as forbidding a render from a staged font. What that point guards against is a font that differs between machines, and a staged font is the project's file, the same in every checkout once committed and missing in each that lacks it.

### Alternatives considered

- **Drawing in a stand-in face the project already holds, until the person adds the real font.** Rejected: the variants' type would look alike, and the round's checks and review would run again once the real font changed widths and line breaks.
- **The designer commits a font the check clears.** Rejected: the licence judgement stays the person's (DEC-004 point 9), and a machine check is evidence for it, not it.
- **Fetching from the font's own publisher too.** Rejected: a publisher's site has no shape a command can read, and each is another host to allow.
- **Matching the licence file's text against the published licences.** Rejected: a match of prose judges text, and a copyright line or a reserved name changes it. Where the repository files the family and what the font says of itself are fields a machine reads.
- **A commit the designer names in the Google Fonts repository.** Rejected: GitHub serves a fork's commit under the parent repository's address, so a named commit could hold anyone's files.
- **A check that no commit adds a staged font without the person's word.** Rejected: no check can tell who made a commit, so it would guard nothing. Point 4 says what is and is not guarded.
- **Leaving the rule against releasing a staged font to the designer alone.** Rejected: whether a font is committed is a fact the release reads, and a release that slipped would leave every other checkout failing, mended only by the font or by a new version.
- **The release refusing every file not committed.** Rejected: the release writes in the working tree, and a version's other new files are committed with the round's work. Only a font waits on the person's judgement.
- **Staging in the location's folder of fonts a brand may not ship.** Rejected: that folder holds fonts a person judged may not ship with a brand, and a staged font is one that may.

## Implications

- **Edits made in this change once this record is accepted,** each citing it. Accepting this record accepts them (COR-066 point 5).
  - **DEC-030 point 5, "What people write,"** comes to add, under a version not yet released of the project's own library, that a font the designer writes there only as this record decides: staged through the capability's command, from a source and under a licence it names, unchanged with its licence, uncommitted, and listed in its hand-over for the person to commit (refinement per this record, points 1 to 4).
  - **DEC-030 point 5, "Never,"** comes to add a font written other than through the command; a staged font committed without the person's word naming it; a font in the location's folder of fonts a brand may not ship; a font in a library the capability ships; and the release of a version that holds a font not committed (refinement per this record, points 1, 3, 4 and 5).
  - **DEC-030 point 5, "Where the capability is authored,"** comes to add that the designer writes no font into a shipped library's version being built, whose fonts reach every project and are its maintainers' to add (refinement per this record, point 3).
  - **DEC-004 point 9's title** comes to read "Fonts come from the project's files, and a missing font refuses the render" (refinement per this record, point 8).
  - **DEC-004 point 9, "Never a font found on the machine,"** comes to add that the render reads a brand's font in the checkout it runs in, so a font staged and not yet committed draws there, and is missing in each checkout that does not hold it (refinement per this record, point 8).
  - **DEC-004's Rationale, "Why fonts come only from committed files,"** comes to read "Why fonts come only from the project's files. A font found on the machine differs between machines and continuous integration, so the same files would give different scenes. A font the project commits is the same in every checkout, and a font a checkout lacks is missing there, so refused. Measuring in one font and drawing in another makes every box the wrong size, so a missing font refuses." (refinement per this record, point 8).
  - **DEC-003 point 6, "A project's own library,"** where it says what that library's release checks, comes to add that the release refuses a version that holds a font file not committed, naming each and saying that the person commits or declines it (refinement per this record, point 5).
  - **DEC-079 point 2, "When,"** comes to add that at the ship call the designer releases a version that holds a staged font only once the person has committed or declined each (refinement per this record, point 5).
- **The build,** under [project-kit#3611](https://github.com/aleskalfas/project-kit/issues/3611), once this record is accepted:
  - **The command `pkit visual stage-font`,** with its checks of points 1 to 3 and its tests.
  - **The release's refusal** of a version that holds a font file not committed (point 5), with its tests.
  - **The graphic designer's definition** comes to say what points 1 to 8 decide, in place of leaving every font to the person, and that its round on a brand with no base starts once it has staged the brand's fonts.
  - **The capability's reference of files** comes to name, in "Fonts", the designer's staging and the folder for each family; in "What the location holds", the new command among the commands that change the library folder, which become seven, and in its table; and, of the release, its new refusal. Its command reference names the new command.
- **Read against this record, and left as they stand:** DEC-002 point 1, whose folder of fonts stays the person's; DEC-003 points 4 and 9, whose hash and its failure point 5 rests on; DEC-079 point 1, whose release stays the designer's; DEC-083 point 1, whose variants this record lets render and whose copies carry their fonts; and [visual-communication:DEC-086-brand-brief] point 3, whose variants answer the brand's brief in the fonts the designer stages.
