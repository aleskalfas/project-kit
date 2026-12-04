---
id: DEC-010
title: The floor's comparison, not a bundle, tells a copy from the code it copied
status: proposed
date: 2026-12-04
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** a check for duplicated code finds code that is alike other code, but cannot tell which piece a change wrote. So each language's bundle reports every block of code alike another, the same way at the change and at its base, and the floor's check decides which block is a new copy from where each block's lines came at the base. Say a change copies twelve statements from `orders.py` into `report.py`. The bundle reports both blocks. The lines in `report.py` came from nowhere at the base, so that block is new, and the change fails on it. The block in `orders.py` was alike nothing at the base, so it is the code the change copied, and carries no finding. Two blocks already alike at the base stay held, also where a change copies part of one of them into a third file, or the formatter reflows them: only the third file fails. A change that makes an old copy longer by writing into it fails on it, also where it writes a fix into both copies, as a file over its limit may not grow.

## Context

[software-engineering:DEC-009-structure-lines-block] point 1 adds a duplicate-code check to the floor ([software-engineering:DEC-005-floor-of-checks] point 1). It wants the finding on the copy the change added, so the change that wrote the copy fails on it, and relies on the floor's comparison with the base to set it there.

That comparison counts findings by bundle, tool, rule and file, each under the file its line came from at the base, and a finding is new where its file's count rises (DEC-005 point 7). A copy is two blocks alike, and a bundle checking one side sees both, so it cannot tell the copy from the code it copied. A finding on each block raises the count of the copied code's file too, and the change fails on a file it did not write. Where the copied code was already alike other code, the count fails worse. Say `a.py` and `b.py` hold twelve statements alike at the base, and a change copies nine of them into `c.py`. The nine statements are alike in three files, and the twelve in two, so a bundle that reports each set of alike code reports the code in `a.py` and `b.py` twice at the head and once at the base, and the change fails on both files it did not touch.

Only the floor's comparison knows where each line came from. A bundle that was given the lines the change added could pick the copy itself, but its findings would then depend on the change and not on the code alone, which DEC-005 point 1 asks of every tool on the floor. And each language's bundle would carry the same rule again.

## Decision

**A bundle reports each block of code alike other code as a copy finding that names the block's lines, from the code alone, at the change and at its base; the floor's check gives each copy finding its standing block by block, from where the block's lines came at the base as the head's formatter writes it, so a change fails on each copy it wrote or wrote into, and never on the code it copied.**

### 1. A copy finding names its block

A bundle's duplicate-code check finds *stretches*: pieces of code alike other code elsewhere, in another file or in the same one. What makes two pieces alike, and the smallest stretch counted, are the bundle's record's to decide.

- **Blocks share no line.** In one file, the stretches that share a line form one *block*, from the first line of the first to the last line of the last. So a stretch nested in a longer one, such as a function's body inside the whole function, or one overlapping another, is part of one block, and the code is reported once.
- **One copy finding for each block,** in the form of DEC-005 point 3, on the block's first line. Beside that form, it gives:
  - the block's *lines of code*: the lines that hold code the comparison reads, so a blank line, or a comment the comparison sets aside, is none of them;
  - each stretch alike a part of the block, by its file and its lines, which its message names;
  - whether an exception the bundle's record allows excepts the block.
- **Every block, from the code alone.** The bundle reports every block at the head and at the base, an excepted one among them, and takes nothing from the change. So its findings depend on the code and the environment alone (DEC-005 point 1).

### 2. The floor's check gives each block its standing

A copy finding takes no count under DEC-005 point 7. The check gives each block at the head a standing from the origins of its lines of code, traced as point 3 says. A block's *base blocks* are the blocks the bundle reported at the base that hold the origin of one of its lines of code.

- **New,** where more than half its lines of code have no origin: the change wrote it, so its finding is new and fails the check.
- **Grown,** where more than half its lines of code have their origin among the lines of code of its base blocks, it holds more lines of code than its base blocks held together, and one of its lines of code has no origin: the change wrote code into a copy, so its finding is new, as an item over its limit may not grow (DEC-005 point 7).
- **Held,** where more than half its lines of code have their origin among the lines of code of its base blocks, and it is not grown: the code was already a copy, so its finding is held. A block that grew only by lines already there is held, since the copy the change wrote of those lines lies elsewhere, and is new or grown there.
- **The code copied,** where it is none of those, and a stretch alike a part of it lies in a new or grown block: the change copied it, so it carries no finding, and the other block's finding names it.
- **Made alike by an edit,** where it is none of those: the change made code already there alike other code by editing it. Its finding is new where one of its lines of code has no origin, and it carries none otherwise.

An excepted block takes its standing as any other, so the blocks alike it keep theirs, and carries no finding. The check reports its exception with its reason (DEC-005 point 8).

A block that carries no finding, the code copied, a block made alike only by deleting the lines between its parts, or an excepted one, has its copy finding set aside: the finding takes none of DEC-005 point 3's standings, and the check neither fails nor holds it. Where the block is the code copied, the message of each new or grown block's finding alike it names it, by its file and its lines (point 1).

### 3. Origins are traced against the base as the head's formatter writes it

- **The base formatted.** For copy findings, the check traces each head line's origin as DEC-005 point 7 does, but against the base's touched files as the bundle's formatter writes them under the head's environment, and takes the base's copy findings from that base. So a line the formatter reflows keeps its origin, whether the change formats a file it first touches or every file after a change to the environment, such as a tightened line length or an upgraded formatter (DEC-005 points 7 and 11). The base's other findings, and the origins they count under, stay as DEC-005 point 7 decides.
- **Asked only of a bundle that formats.** Where the answer at the head of a capability's bundle whose entry names a formatter, a tool with the rule of a file not formatted (DEC-005 point 7), holds a copy finding, the check asks the bundle for each touched file of the base's copy as its formatter writes it. The request takes the form the point's companion schema gives, and the bundle answers it as a query, changing nothing. A file its formatter cannot read it gives as it stands.
- **The base's own run where formatting changes nothing.** Where the formatter writes every touched file of the base as it stands, the base formatted is the base the check already measured under the head's environment, so the check takes the base's copy findings from that run and runs nothing more. That is the common case: a project whose files are already formatted under an environment the change leaves as it was.
- **Otherwise one more run, for copy findings alone.** The check writes the files the formatter changed into a second copy of the base in the agent workspace (DEC-005 point 2), and runs the bundle there, asking it, in the form the companion schema gives, for its copy findings alone. So the bundle runs its duplicate-code check there and none of its other tools, a type checker among them.
- **A bundle with no formatter, and a project's bundle,** are traced against the base as it stands, with their copy findings at the base taken from the base's run, and the check asks them nothing more. So a project's bundle may report copy findings, in its answer of findings alone (DEC-005 point 4), and that puts no new obligation on it.
- **The head as it stands.** A touched file the formatter would change fails on that alone (DEC-005 point 7), and its lines are traced as they stand.
- **A file the change did not touch is its own origin.** Each of its lines has its origin at the same line of the same file at the base, which neither copy of the base formats. So a block in such a file takes its standing by the same rules as any other, held where the base reported it and the code copied where it did not.

### 4. A floor that predates the copy finding never counts one

The copy finding is part of the point's contract, which its companion schema versions (DEC-005 point 4). Its fields are ones the earlier form of a finding does not admit. So a floor that predates it reads a bundle's answer that holds one as no answer, a failing finding that names the bundle (DEC-005 point 6), and never counts a copy under the file of the code it copied. Adding the form breaks no bundle that reports none, and the check asks for the base formatted, or for copy findings alone, only of a capability's bundle that names a formatter and reported a copy finding, so it leaves the point's version as it is (COR-053 point 5).

### 5. The cases it serves

- **A block copied into another file.** The copy's lines have no origin, so it is new and fails. The code it copied was alike nothing at the base, so it carries no finding.
- **A whole copy of code already copied.** Where `a.py` and `b.py` held twelve statements alike at the base, and a change copies them from `a.py` into `c.py`, the block in `c.py` is new, and those in `a.py` and `b.py` are held. Only `c.py` fails.
- **A part of code already copied.** The change copies nine of the twelve statements into `c.py`. The nine-statement stretch in `a.py` lies inside the twelve, so `a.py` holds one block, and `b.py` one. Both have their lines' origins in the blocks the base reported, and neither grew, so both are held, and only `c.py` fails.
- **A copy longer than the code already copied.** The change copies the twelve statements of `a.py` with the four after them into `c.py`. The block in `a.py` is the sixteen statements, twelve of which lay in a block at the base, and it grew only by lines already there, so it is held. Had `a.py` and `b.py` shared only eight statements, and the change copied them with the ten after them, the block in `a.py` would hold eight statements of eighteen from a block at the base, too few to be held, so it would carry no finding as the code copied. Either way, only `c.py` fails.
- **Code written into code already copied.** Where `a.py` lines 10 to 21 and `b.py` lines 50 to 61 were alike at the base, and the change copies the eight statements after the block in `b.py` to the end of the block in `a.py`, the run joins the old pair: twenty statements on each side. The block in `a.py` holds twenty lines of code where its base block held twelve, eight of them with no origin, so it is grown, and fails. The block in `b.py` grew only by lines already there, so it stays held. Copied anywhere else, the same eight statements would fail too.
- **The same lines added to both copies of an old pair.** Each block grew by lines with no origin, so both are grown, and the change fails on each.
- **A whole function whose body is also a stretch.** The function and its body share lines, so each side holds one block. The copy is new, and the function it copied carries no finding.
- **Two blocks written alike in one change.** Both are new, and the change fails on each, since it wrote each.
- **Code already copied, moved, renamed or edited in a few lines, and no longer than it was.** Most of its lines keep their origins in a block the base reported, and it did not grow, so it stays held.
- **Code already copied, rewritten in most of its lines,** such as by renaming its local names or by a sweep that rewrites its text. Most of its lines have no origin, so it is new and fails.
- **A file first formatted, or a formatter upgraded.** The change formats the file, or every file under a changed environment, and reflows an old copy in it. Its lines are traced against the base formatted the same way, so they keep their origins, and it stays held.
- **A near copy made exact by an edit.** The block the change edited holds a line with no origin, so its finding is new. The block left as it was carries none. Where the edit lengthens a copy already there, as by editing its twin's near-alike tail until it matches, the block edited is grown and the one left is held.
- **A copy the change excepts.** The copy carries no finding and its exception is reported with its reason. The code it copied carries none.
- **A change to the environment,** such as a smaller block counted. The base is measured under the head's environment, so what the change newly finds in old code is found at the base too, and held (DEC-005 point 7).

## Rationale

**Why the floor decides, and not a bundle.** Only the comparison knows where each line came from, and the floor already traces every line's origin for every bundle (DEC-005 point 7). Deciding the copy there keeps each bundle's findings a function of the code, as DEC-005 point 1 admits a tool to the floor, and decides it once for every language. A bundle answers only what is alike, which is the language's question.

**Why blocks share no line.** Stretches nest and overlap: a function copied whole is also a run of its body's statements, a run inside a branch may lie within a longer run around it, and part of an old copy copied again is alike at two lengths. Reported as stretches, the same code would carry two findings, one of them new where nothing new was written to it. Joined into one block for each file, each line of code is in one finding, and its standing is decided once.

**Why most of a block's lines decide.** DEC-005 point 7 matches an item to the base by the lines it holds, more than half of them, so a function lightly edited is the one it was. A block is judged the same way: a copy with a few lines edited is still the change's, and code already copied with a few lines edited is still the base's. Lines the comparison sets aside, such as comments, decide nothing, so a comment added to old code does not make it new.

**Why code already copied stays held.** The floor fails a change on what it added, and holds what the base had (DEC-005 point 3). A block whose code mostly lay in a copy at the base is that debt, whatever else the change copied from it.

**Why a copy may not grow.** A copy the change lengthens by writing into it holds a copy the change wrote, joined to an old one. Judged only by the share of its lines the base held, an old copy could gain nearly as many lines as it had in each change and pass, and a copy written beside an old one would pass where the same copy written elsewhere fails. So a copy is judged as a size is: an item over its limit may not grow (DEC-005 point 7), and a held block may not hold more lines of code than its base blocks did. Growth by lines already there is the code copied, and the copy written of it is judged where it lies, so the change fails on what it wrote and not on what it copied.

**Why origins are traced against the base as the formatter writes it.** The floor itself makes a change format each file it touches, and every covered file after a change to the environment (DEC-005 point 7). Origins match lines by their text, so a reflowed line has none, and an old copy reflowed would fail on a format the floor demanded. Other findings survive a reflow, since each falls back to its file's origin and counts under that file. A copy finding takes no count, so for it the origins alone decide. The base is already measured under the head's environment (DEC-005 point 7), and the formatter is part of it, so tracing against the base as that formatter writes it holds what the change did not write, and a project can take a tighter line length or a formatter's upgrade without its old copies failing, as DEC-005's "Why one environment for both sides" asks.

**Why a file the change did not touch is its own origin.** A copy finder reads the whole program, so it reports blocks in files the change never touched, while origins are traced for the files it touched. A line the change left as it was has its origin (DEC-005 point 7), and each line of an untouched file is such a line.

**Why the code copied carries no finding.** Code alike nothing at the base, which the change left mostly as it was, gained a copy elsewhere, and the copy is what the change wrote. Its finding names the code copied, so the change can import it or move both into a place they share.

**Why code made alike by an edit is new.** A change can make a copy without writing one, by editing near copies until they match. The block it edited is the change's; the one it left is not.

**Why no raised version.** A version of the point rises only on a change that breaks the bundles that fill it (COR-053 point 5). A bundle that reports no copy finding reads and answers as before, and is never asked for the base formatted. An older floor still never judges a copy wrongly: it admits no copy finding, so it fails the bundle that prints one, which shows the project that the floor is older than the bundle.

**The costs.**

- **Old copies rewritten fail.** A change that rewrites most lines of code already copied, such as a rename of its local names or a sweep that rewrites its text, fails on it, since most of its lines are the change's. It shares the code, or excepts it with its reason. A reflow alone does not fail, since origins are traced against the base formatted.
- **A line added to both copies of an old pair fails, a fix among them.** Each copy grew by a line the change wrote, so the change fails on both, also where the line is a fix, such as a guard added to both copies of a bug. So a change that fixes an old copy by lengthening it must share the code first, or except it with its reason, as a change that grows a file already over its limit must split the file first ([software-engineering:DEC-005-floor-of-checks] point 7, and point 11's case "A change that grows a file already over its limit"). An edit that replaces lines in both copies, and makes neither longer, passes.
- **A copy made by deletion passes.** Two blocks made alike only by deleting the lines between their parts hold no line without an origin, so neither carries a new finding.
- **The base read once more, where formatting changes it.** Where the formatter changes a touched file of the base, the bundle runs its duplicate-code check again on the base formatted, the whole program among it where that check reads the whole program. It runs none of its other tools there, and where formatting changes nothing, as in a project already formatted, it does not run again at all.
- **A bundle newer than the floor fails whole.** Where a project upgrades a bundle that reports copy findings and not software-engineering, every run fails the bundle until it does.
- **Every copy in the program is reported.** A bundle reads the whole program for copies, so each run lists every copy the code already holds, held.

### Alternatives considered

- **The bundle told the lines the change added, picking the copy itself.** Rejected: its findings would depend on the change, which DEC-005 point 1 does not admit, every language's bundle would carry the same rule, and a floor that gave no lines would leave a finding on the code copied.
- **Copy findings counted by file, as every other finding.** Rejected: a copy raises the count of the copied code's file, and code already copied, copied again in part, raises it in files the change did not touch.
- **A finding for each set of alike code, rather than each block.** Rejected: a set spans files, so it has no one file to count under and no one standing, and sets of one code at two lengths report it twice.
- **A held block judged by the share of its lines the base held alone.** Rejected: an old copy could grow by nearly its own size in each change, as "Why a copy may not grow" says.
- **A held block new only where its lines with no origin would form a stretch on their own.** Not taken: it lets a copy grow in each change by up to one statement fewer than the smallest stretch counted, and lets the same lines added to both copies pass below that size. It is kinder to a fix written into both copies of an old pair, a cost this record names.
- **Blocks matched to the base by a fingerprint of the code they compare.** Not taken, as the main test or as a fallback where a reflow took the origins: part of an old copy copied again has a fingerprint the base never held, so the fingerprint cannot tell the copy from the code copied, and the origins are needed still. Tracing against the base formatted keeps a reflowed line's origin, so no second rule is needed beside them.
- **Every finding at the base measured on the base formatted.** Not taken: it would change what DEC-005 point 7 decides for findings and sizes, which fall back to their file's origin and are no copy's question.
- **The code copied picked by path and line.** Rejected: it picks the copy wherever the copy's path sorts first, and a rename that reorders two files makes a held copy new.
- **A raised version of the point, so a bundle's mandatory mark refuses it on an older floor at install.** Not taken, as "Why no raised version" says.

## Implications

- **This record rests on [software-engineering:DEC-005-floor-of-checks] and [software-engineering:DEC-009-structure-lines-block],** and refines both.
- **Edits to accepted records,** made in this change once a person accepts this record, their words shown first (COR-066 point 5), each with *(refinement per [software-engineering:DEC-010-copy-findings-by-origin])*:
  - **DEC-005 point 2, its bullet "What it writes",** says that, for copy findings, the check may also write a second copy of the base, holding the base's touched files as a bundle's formatter writes them, and removes it as it removes the first, as this record's point 3 says.
  - **DEC-005 point 3** says that a copy finding also gives its block's lines of code, each stretch alike a part of it, and whether an exception excepts it, as this record's point 1 lists. It also says that the check sets aside a copy finding whose block ends with no standing, and that the message of each new or grown block's finding alike it names its block, as this record's point 2 says.
  - **DEC-005 point 4, its bullet on the point's version,** says that the contract covers the request for the base's touched files as a bundle's formatter writes them, and the request for copy findings alone, which the check makes only of a capability's bundle that names a formatter and reported a copy finding, as this record's point 3 says. Its bullet on a project's bundle says that its findings may hold copy findings, with nothing more asked of it.
  - **DEC-005 point 7, its bullet on counting findings,** says that a copy finding takes no count, and that the check gives it its standing block by block from its lines' origins, traced against the base as the head's formatter writes it, as this record's points 2 and 3 decide.
  - **DEC-005 point 11, its case "Code copied",** says that the code a copy was copied from carries no finding, and that code already copied at the base stays held while the change writes nothing into it, a reflow among what it writes nothing by.
  - **DEC-009 point 1's last sentence** says that the check reports every block of code alike other code at the head and at the base, and that the floor's comparison gives each block its standing from where its lines came, so a change fails on each copy it wrote or wrote into and never on the code it copied. Its Rationale, "Why the copy's lines carry the finding", says the same, citing this record in place of DEC-005 point 7.
- **The software-engineering README** lists this record under its decisions once it is accepted. It describes copy findings in the Task that builds them.
- **A Task the coordinator files under project-kit#3628,** citing this record: the copy finding, the request for the base formatted and the request for copy findings alone in the point's companion schema, and the floor's check giving each block its standing, with tests on point 5's cases, and on these besides: a copy placed above its original in the same file; a change that moves lines and copies the same lines; whether a block in a file the project excludes, or one the run does not reach, gives the blocks alike it their standing; and a bundle whose formatter leaves the base as it stands, which runs nothing more. Its trace of origins gives each line of a file the change did not touch its own line at the base as its origin, which the trace built so far leaves without one. It adds to the use case "Hold every change to my code to checks that tools run" (UC-113) the variant where the change copies code and the floor fails on the copy and not on the code it copied. It is built before or with the first bundle's duplicate-code check.
- **Surface change:** declared by the Task that builds it. This record ships nothing.
- **No migration:** the point's version stays as it is, and no file a project owns changes.
