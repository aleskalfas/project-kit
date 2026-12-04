---
id: DEC-010
title: The floor's comparison, not a bundle, tells a copy from the code it copied
status: proposed
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a check for duplicated code finds code that is alike other code, but cannot tell which piece a change wrote. So each language's bundle reports every block of code alike another, the same way at the change and at its base, and the floor's check decides which block is a new copy from where each block's lines came at the base. Say a change copies twelve statements from `orders.py` into `report.py`. The bundle reports both blocks. The lines in `report.py` came from nowhere at the base, so that block is new, and the change fails on it. The block in `orders.py` was alike nothing at the base, so it is the code the change copied, and carries no finding. Two blocks already alike at the base stay held, also where a change copies part of one of them into a third file: only the third file fails.

## Context

[software-engineering:DEC-009-structure-lines-block] point 1 adds a duplicate-code check to the floor ([software-engineering:DEC-005-floor-of-checks] point 1). It wants the finding on the copy the change added, so the change that wrote the copy fails on it, and relies on the floor's comparison with the base to set it there.

That comparison counts findings by bundle, tool, rule and file, each under the file its line came from at the base, and a finding is new where its file's count rises (DEC-005 point 7). A copy is two blocks alike, and a bundle checking one side sees both, so it cannot tell the copy from the code it copied. A finding on each block raises the count of the copied code's file too, and the change fails on a file it did not write. Where the copied code was already alike other code, the count fails worse. Say `a.py` and `b.py` hold twelve statements alike at the base, and a change copies nine of them into `c.py`. The nine statements are alike in three files, and the twelve in two, so a bundle that reports each set of alike code reports the code in `a.py` and `b.py` twice at the head and once at the base, and the change fails on both files it did not touch.

Only the floor's comparison knows where each line came from. A bundle that was given the lines the change added could pick the copy itself, but its findings would then depend on the change and not on the code alone, which DEC-005 point 1 asks of every tool on the floor. And each language's bundle would carry the same rule again.

## Decision

**A bundle reports each block of code alike other code as a copy finding that names the block's lines, from the code alone, at the change and at its base; the floor's check gives each copy finding its standing block by block, from where the block's lines came at the base, so a change fails on each copy it wrote and never on the code it copied.**

### 1. A copy finding names its block

A bundle's duplicate-code check finds *stretches*: pieces of code alike other code elsewhere, in another file or in the same one. What makes two pieces alike, and the smallest stretch counted, are the bundle's record's to decide.

- **Blocks share no line.** In one file, the stretches that share a line form one *block*, from the first line of the first to the last line of the last. So a stretch nested in a longer one, such as a function's body inside the whole function, or one overlapping another, is part of one block, and the code is reported once.
- **One copy finding for each block,** in the form of DEC-005 point 3, on the block's first line. Beside that form, it gives:
  - the block's *lines of code*: the lines that hold code the comparison reads, so a blank line, or a comment the comparison sets aside, is none of them;
  - each stretch alike a part of the block, by its file and its lines, which its message names;
  - whether an exception the bundle's record allows excepts the block.
- **Every block, from the code alone.** The bundle reports every block at the head and at the base, an excepted one among them, and takes nothing from the change. So its findings depend on the code and the environment alone (DEC-005 point 1).

### 2. The floor's check gives each block its standing

A copy finding takes no count under DEC-005 point 7. The check gives each block at the head a standing from the origins of its lines of code, as DEC-005 point 7 traces them:

- **New,** where more than half its lines of code have no origin: the change wrote it, so its finding is new and fails the check.
- **Held,** where it is not new and more than half its lines of code have their origin among the lines of code of a block the bundle reported at the base: the code was already a copy, so its finding is held.
- **The code copied,** where it is neither, and a stretch alike a part of it lies in a new block: the change copied it, so it carries no finding, and the new block's finding names it.
- **Made alike by an edit,** where it is none of those: the change made code already there alike other code by editing it. Its finding is new where one of its lines of code has no origin, and it carries none otherwise.

An excepted block takes its standing as any other, so the blocks alike it keep theirs, and carries no finding. The check reports its exception with its reason (DEC-005 point 8).

### 3. A floor that predates the copy finding never counts one

The copy finding is part of the point's contract, which its companion schema versions (DEC-005 point 4). Its fields are ones the earlier form of a finding does not admit. So a floor that predates it reads a bundle's answer that holds one as no answer, a failing finding that names the bundle (DEC-005 point 6), and never counts a copy under the file of the code it copied. Adding the form breaks no bundle that reports none, so it leaves the point's version as it is (COR-053 point 5).

### 4. The cases it serves

- **A block copied into another file.** The copy's lines have no origin, so it is new and fails. The code it copied was alike nothing at the base, so it carries no finding.
- **A whole copy of code already copied.** Where `a.py` and `b.py` held twelve statements alike at the base, and a change copies them from `a.py` into `c.py`, the block in `c.py` is new, and those in `a.py` and `b.py` are held. Only `c.py` fails.
- **A part of code already copied.** The change copies nine of the twelve statements into `c.py`. The nine-statement stretch in `a.py` lies inside the twelve, so `a.py` holds one block, and `b.py` one. Both have their lines' origins in the blocks the base reported, so both are held, and only `c.py` fails.
- **A copy longer than the code already copied.** The change copies the twelve statements of `a.py` with the four after them into `c.py`. The block in `a.py` is the sixteen statements, twelve of which lay in a block at the base, so it is held. Had `a.py` and `b.py` shared only eight statements, and the change copied them with the ten after them, the block in `a.py` would hold eight statements of eighteen from a block at the base, too few to be held, so it would carry no finding as the code copied. Either way, only `c.py` fails.
- **A whole function whose body is also a stretch.** The function and its body share lines, so each side holds one block. The copy is new, and the function it copied carries no finding.
- **Two blocks written alike in one change.** Both are new, and the change fails on each, since it wrote each.
- **Code already copied, moved, renamed or edited in a few lines.** Most of its lines keep their origins in a block the base reported, so it stays held.
- **Code already copied, rewritten in most of its lines,** such as by renaming its local names or reflowing it. Most of its lines have no origin, so it is new and fails.
- **A near copy made exact by an edit.** The block the change edited holds a line with no origin, so its finding is new. The block left as it was carries none.
- **A copy the change excepts.** The copy carries no finding and its exception is reported with its reason. The code it copied carries none.
- **A change to the environment,** such as a smaller block counted. The base is measured under the head's environment, so what the change newly finds in old code is found at the base too, and held (DEC-005 point 7).

## Rationale

**Why the floor decides, and not a bundle.** Only the comparison knows where each line came from, and the floor already traces every line's origin for every bundle (DEC-005 point 7). Deciding the copy there keeps each bundle's findings a function of the code, as DEC-005 point 1 admits a tool to the floor, and decides it once for every language. A bundle answers only what is alike, which is the language's question.

**Why blocks share no line.** Stretches nest and overlap: a function copied whole is also a run of its body's statements, a run inside a branch may lie within a longer run around it, and part of an old copy copied again is alike at two lengths. Reported as stretches, the same code would carry two findings, one of them new where nothing new was written to it. Joined into one block for each file, each line of code is in one finding, and its standing is decided once.

**Why most of a block's lines decide.** DEC-005 point 7 matches an item to the base by the lines it holds, more than half of them, so a function lightly edited is the one it was. A block is judged the same way: a copy with a few lines edited is still the change's, and code already copied with a few lines edited is still the base's. Lines the comparison sets aside, such as comments, decide nothing, so a comment added to old code does not make it new.

**Why code already copied stays held.** The floor fails a change on what it added, and holds what the base had (DEC-005 point 3). A block whose code mostly lay in a copy at the base is that debt, whatever else the change copied from it.

**Why the code copied carries no finding.** Code alike nothing at the base, which the change left mostly as it was, gained a copy elsewhere, and the copy is what the change wrote. Its finding names the code copied, so the change can import it or move both into a place they share.

**Why code made alike by an edit is new.** A change can make a copy without writing one, by editing near copies until they match. The block it edited is the change's; the one it left is not.

**Why no raised version.** A version of the point rises only on a change that breaks the bundles that fill it (COR-053 point 5), and a bundle that reports no copy finding reads and answers as before. An older floor still never judges a copy wrongly: it admits no copy finding, so it fails the bundle that prints one, which shows the project that the floor is older than the bundle.

**The costs.**

- **Old copies rewritten fail.** A change that rewrites most lines of code already copied, a rename of its local names or a reflow among them, fails on it, since most of its lines are the change's. It shares the code, or excepts it with its reason.
- **A copy made by deletion passes.** Two blocks made alike only by deleting the lines between their parts hold no line without an origin, so neither carries a new finding.
- **A bundle newer than the floor fails whole.** Where a project upgrades a bundle that reports copy findings and not software-engineering, every run fails the bundle until it does.
- **Every copy in the program is reported.** A bundle reads the whole program for copies, so each run lists every copy the code already holds, held.

### Alternatives considered

- **The bundle told the lines the change added, picking the copy itself.** Rejected: its findings would depend on the change, which DEC-005 point 1 does not admit, every language's bundle would carry the same rule, and a floor that gave no lines would leave a finding on the code copied.
- **Copy findings counted by file, as every other finding.** Rejected: a copy raises the count of the copied code's file, and code already copied, copied again in part, raises it in files the change did not touch.
- **A finding for each set of alike code, rather than each block.** Rejected: a set spans files, so it has no one file to count under and no one standing, and sets of one code at two lengths report it twice.
- **Blocks matched to the base by a fingerprint of the code they compare.** Not taken: part of an old copy copied again has a fingerprint the base never held, so the fingerprint cannot tell the copy from the code copied, and the origins are needed still.
- **The code copied picked by path and line.** Rejected: it picks the copy wherever the copy's path sorts first, and a rename that reorders two files makes a held copy new.
- **A raised version of the point, so a bundle's mandatory mark refuses it on an older floor at install.** Not taken, as "Why no raised version" says.

## Implications

- **This record rests on [software-engineering:DEC-005-floor-of-checks] and [software-engineering:DEC-009-structure-lines-block],** and refines both.
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown first (COR-066 point 5), each with *(refinement per [software-engineering:DEC-010-copy-findings-by-origin])*:
  - **DEC-005 point 3** says that a copy finding also gives its block's lines of code, each stretch alike a part of it, and whether an exception excepts it, as this record's point 1 lists.
  - **DEC-005 point 7, its bullet on counting findings,** says that a copy finding takes no count, and that the check gives it its standing block by block from its lines' origins, as this record's point 2 decides.
  - **DEC-005 point 11, its case "Code copied",** says that the code a copy was copied from carries no finding, and that code already copied at the base stays held.
  - **DEC-009 point 1's last sentence** says that the check reports every block of code alike other code at the head and at the base, and that the floor's comparison gives each block its standing from where its lines came, so a change fails on each copy it wrote and never on the code it copied. Its Rationale, "Why the copy's lines carry the finding", says the same, citing this record in place of DEC-005 point 7.
- **The software-engineering README** lists this record under its decisions once it is accepted. It describes copy findings in the Task that builds them.
- **A Task the coordinator files under project-kit#3628,** citing this record: the copy finding in the point's companion schema, and the floor's check giving each its standing, with tests on point 4's cases. It is built before or with the first bundle's duplicate-code check.
- **Surface change:** declared by the Task that builds it. This record ships nothing.
- **No migration:** the point's version stays as it is, and no file a project owns changes.
