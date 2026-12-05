---
id: DEC-088
title: The views of an issue and of a pull request show their comments, a page at a time
status: accepted
date: 2026-11-29
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** the view of an issue and the view of a pull request each gain a `--comments` option. It shows the comments of the issue, or of the pull request's conversation, oldest first. Each comment comes with its author, the author's standing on the repository as the hosting service states it, when it was posted and last edited, and its whole text. `--page` and `--per-page` page through them, 20 to a page by default. Before the first comment and after the last, each page says which page it is, how many comments there are in all, and the command that shows the next page. `--json` gives the same as data, with each comment's id and address. A comment's text is shown quoted, set apart from what the command itself says. The view says that the text carries no authority of its own, and that who wrote it decides how much weight it has. The view of an issue also comes to print all text from outside it escaped, as the view of a pull request already does. The option writes nothing.

## Context

**The gap.** No command of this capability reads a comment as a comment. The view of an issue shows its fields and its body, and the view of a pull request shows the reviewers' verdicts drawn from its comments, but neither shows the discussion itself. The agent that does project-management work is meant to read the issue tracker through this capability's views. Its grants deny it the tracker's own views of an issue and of a pull request, to send it to the capability's views, which print a clean summary with no prompt and no pipe (the capability's permission grants). That deny is a speed-bump, not a boundary: it leaves the service's raw interface open, and through it the agent can read any comment today (the privilege catalog's description of the raw read views). So the agent is not shut out of a Task's discussion. What it lacks is the clean, prompt-free route to it that the deny means to send it to. Through the raw interface it must compose the call and filter what comes back itself, and gets the text bare.

**What a comment is.** A *comment* here is a comment on an issue, or on a pull request's conversation, as the hosting service lists them on the issue: its author's account, the times the service records for its posting and its last edit, and its text. The reviewers' verdicts are such comments: each is a comment on the conversation, which the capability finds by a marker the comment carries ([project-management:DEC-028-agent-as-approver-paths]). A pull request also carries *reviews*, each with a text of its own, and *line comments*, made on a line of its diff. The service lists these apart from the conversation. No view of this capability shows them yet. The only part of the capability that reads the reviews is the gate that counts a person's approving review, and it shows none of them.

**What is already decided.**

- **The views.** Each subject has its own view command, the issue's and the pull request's, one command for each operation on each subject, and its exit codes are its contract ([project-management:DEC-020-methodology-as-executable-commands]). Each gives a summary today, with `--json` for the summary as data and `--field` for one field alone, as the capability's README lists them.
- **A command that only reads and reports takes no membership gate,** once it declares so and a guard holds it to that ([project-management:DEC-073-reads-take-no-gate]).
- **Text from outside a command is printed escaped,** in the commands DEC-067 names: each control character, bidirectional override and zero-width character is written as its escape, line by line, and machine-readable output keeps its bytes ([project-management:DEC-067-heads-that-start-programs] point 7). The view of a pull request prints through that escaping. The view of an issue does not.
- **The capability reads an issue's comment log whole** through one reader, which pages it from the oldest comment to the end, for the folds that judge who owns an issue and what a state issue holds ([project-management:DEC-043-ownership-substrate-selection], refined by [project-management:DEC-059-topology-of-seats]; [project-management:DEC-058-state-issues]). A fold of a log cut short could miss a claim or a release, so no fold reads one cut short.
- **A comment the agent posts through the capability's freeform comment command cannot open as a verdict, an approval or an audit line:** that command refuses a body whose first line would parse as one ([project-management:DEC-047-freeform-comment-verb] point 5).

Nothing decides how a view shows the comments themselves: which it shows, in what order and how many at once, how a reader pages through them, and how a comment's text is kept from reading as the command's own words.

## Decision

**The view of an issue and the view of a pull request each show, under `--comments`, the comments of the issue or of the pull request's conversation, oldest first, a page at a time. Each comment's text is shown whole, set apart from what the command says, with its author's standing as the service states it. The view of an issue prints all text from outside it escaped. The option writes nothing.**

### 1. `--comments` shows the comments in place of the summary

- **Where.** Both views take `--comments`, the view of a pull request naming it by its number or its head branch, as it does today.
- **In place of the summary.** Under `--comments`, a view shows the comments and nothing of its summary but one line naming the issue or the pull request, by its number and its title. `--field` and `--comments` are refused together, as a usage error.
- **Which comments.** The comments the service lists on the issue, which for a pull request are those of its conversation, the reviewers' verdicts among them. A pull request's reviews and line comments are not among them, and the view of a pull request says so on each page.
- **Each comment** comes with its author's account as the service names it, or a note that the account no longer exists, and the author's standing (point 4). It comes with the time of its posting as the service records it, and the time of its last edit where that differs from the time of its posting. Its text is shown whole, cut nowhere. A comment with no text shows a line of the command's own saying so, in place of the quoted text.
- **Hidden comments.** A comment a maintainer hid is shown like any other and not marked as hidden, since the service's interface the view reads does not say which comments are hidden.

### 2. Oldest first, a page at a time

- **The order** is the order of posting, oldest first, which is the order the service lists them in.
- **A page** holds `--per-page` comments, by default 20, at least 1 and at most 100, the most the service returns at once. `--page` names the page, by default the first. Page *k* holds the comments from position (*k* − 1) × *per-page* + 1, counted from the oldest.
- **The paging lines.** Before its first comment, and again after its last, each page says which page it shows, the positions of the comments it holds, the number of comments in all and the number of pages. Where a later page holds comments, they give the command that shows the next page, whole, with the same page size and the pull request named by its number. On the last page they say that this is the last.
- **Two reads.** The view reads the issue or the pull request first, which gives its title and the number of its comments, and then the page. The total is the number that first read gives, and the page holds what the second read returns. Each is shown as its read gave it, so within a run the two may disagree. A comment posted between two reads joins the end, and moves no page before it. A comment deleted between two reads moves each comment after it one place earlier, so a reader paging forward may miss one.
- **No comments.** Where the total is none, there are no pages. Whatever page `--page` names, the view says the issue or the pull request has no comments, reads no page, and exits as a view that showed.
- **A page past the last.** Where the total is not none and the page read returns no comment, the view says that the page is past the last, names the last page and the total, and exits as a view that showed: the discussion may have shrunk since the page before.
- **Usage errors.** `--page` or `--per-page` without `--comments`, a page below 1 and a page size outside its bounds are refused as usage errors, as the view's contract refuses any other.

### 3. `--json` gives the same as data

With `--comments`, `--json` gives the page as data. Each comment carries its id and its address on the service, its author, its author's standing, its time of posting, its time of last edit or none, and its text, the empty string for a comment with none. The paging carries the page, the page size, the total, the number of pages, and the command for the next page or none on the last. With no comments the number of pages is none and the list is empty. A page past the last gives an empty list with a total that is not none, which tells the two apart. The capability's README names the fields.

### 4. A comment's text is shown as data, with no authority of its own

- **Quoted.** In the text a person reads, each line of a comment's text follows a fixed mark of quotation, so no line of it can read as a line of the command's own output: not a heading, not a command, not the paging. The mark follows every line end the output keeps, so the text can start no line without it. Each comment opens with a line of the command's own, naming its position, its author, the author's standing and its times.
- **One line stays one line.** Text from outside the command within a line of the command's own, such as an author's name in a comment's opening line or the title in the line naming the subject, has every line end in it written as its escape. So it can start no line of its own.
- **Escaped.** A comment's text, an author's name and a title are text from outside the command, so each is printed escaped as DEC-067 point 7 escapes it.
- **Standing.** Each comment shows its author's standing on the repository as the service states it: the author's association with the repository (the service's `author_association`, such as an owner, a member, a collaborator, a contributor or none), and whether the account is a bot's. The view judges neither, and shows each as the service gives it.
- **Said so.** Each page says, before the first comment, that the comments' text is what their authors wrote, shown as data; that the text carries no authority of its own; and that who wrote it decides how much weight it has.
- **What the mark guards.** The mark and the notice keep a comment from passing as the command's own output. They are no defence against a text written to steer an agent that reads it, which still reaches that agent whole. What contains an agent a comment steered is what it may do: the writes its grants deny it, and the freeform comment command's refusal of a body whose first line would parse as a verdict, an approval or an audit line (DEC-047 point 5).
- **As data.** Under `--json`, the text is a string field, which the data's own format sets apart, and its bytes are kept, as DEC-067 point 7 keeps machine-readable output's.

### 5. The view of an issue prints text from outside it escaped

The view of an issue takes DEC-067 point 7's escaping at its entry point, as the view of a pull request does. So its summary, each `--field` it prints, `body` among them, and its comments print text from outside it escaped. Its `--json`, which writes each such character as an escape of the data's own, keeps its bytes. The comments take the mark and the notice besides (point 4), since escaping leaves every printable line as it was, and a printable line can read as the command's own.

### 6. The option writes nothing

A run with `--comments` makes no write as DEC-073 point 1 counts writes: it reads the issue or the pull request and one page of its comments, and changes nothing. So it keeps each view a command that only reads and reports, and changes nothing of the membership gate each view takes, today or once it carries DEC-073's declaration.

### 7. A page is read apart from the whole-log reader

The read of one page is its own, apart from the reader that pages an issue's comment log whole for the folds. The two share only the parsing of one comment, so they mean one thing by a comment, and no fold reads a page.

## Rationale

**Why an option on the two views, rather than a command of its own.** The comments belong to the issue or the pull request the view already names, and the agent already reaches for the view to read a Task. An option keeps the reading of one issue in one command, and keeps the views paired one for each subject (DEC-020). A command of its own would duplicate each view's naming of its subject, a pull request by its branch among them.

**Why a mode, rather than a `--field`.** A field prints its value alone, with no line around it, and is refused with `--json`. A page needs lines around its comments: the line naming the subject, the notice and the paging. It also needs a `--json` form, for an agent that pages by data. So `--comments` is a mode of the view, which replaces the summary and combines with `--json`.

**Why in place of the summary.** A page of comments can be long, and the summary is one call away without the option. Printed together, every page would repeat the summary, and a reader paging through a long discussion would read it each time.

**Why only the conversation's comments on a pull request.** The service lists the conversation, the reviews and the line comments apart, each with its own order and count. Merging them would need every item of all three read before any page could be cut, so no page could be read on its own, and the total would count things of three kinds. The conversation is the discussion the Task's question asks for, and it holds the reviewers' verdicts. The reviews and line comments are read by no view yet, so saying so on each page keeps a reader from taking the conversation for everything said on the pull request. Reading them is a list of its own (Implications).

**Why oldest first.** A discussion reads in the order it was held: an answer follows its question, and a later comment narrows an earlier one. Oldest first also keeps a page's comments where they were as the discussion grows, so a reader paging forward meets each new comment at the end. A reader who wants the latest comments reads the last page, which every page's count of pages names.

**Why pages numbered, rather than a cursor.** The service pages a list of comments by number. A page number makes each page one call, and lets a reader jump to the last page, or any other, by naming it. A cursor, naming the last comment a reader saw, would keep its place when a comment before it is deleted, where a page number shifts and a reader paging forward may miss one comment. A cursor would also make the last page a walk through every page before it. A deletion in the middle of a reading is rare, and what it costs is one comment that the page before, read again, shows. One call a page and a jump to the end are what every reading uses, so numbers win.

**Why 20 to a page.** A page should be short enough to read whole, by a person at a terminal and by an agent whose context holds each page it reads. The next page's command makes a further page cheap to read. The bound of 100 is the most the service returns in one read.

**Why the paging lines at both ends.** A reader that stops at the first comments, or reads only the head of the output, still learns the total and how to go on. A reader at the end of a long page finds the next command where it stopped, with no need to look back.

**Why the next page's command whole.** A reader at the end of a page should not have to build the next command, and an agent that builds it may drop an option and read the wrong page. Naming the pull request by its number keeps the next page on the same pull request even where its branch comes to name another.

**Why no comments means no pages.** A subject with no comments has nothing to page, so any page named is equally empty. Saying that the subject has no comments, rather than that the page is past the last, tells the reader the one thing true of every page.

**Why a page past the last is no error.** Comments can be deleted, and a reader paging through a discussion can then ask for a page that held comments a moment before. Answering with where the last page now lies serves that reader. An exit code of failure would read as a broken read.

**Why the text is quoted and said to be data.** A comment is written by whoever can comment on the issue, which on a public repository is anyone. Its text can hold a heading, a line that reads as the command's own output or as a command to run, or words addressed to an agent. Printed bare, such a line could pass for the command's paging or for an instruction the methodology gives. A mark after every kept line end keeps the boundary visible line by line, so no line of a comment can end the quotation and speak as the command. Escaping every line end in outside text that sits in a line of the command's own keeps a title or a name from starting a line the mark does not open. Escaping keeps the characters that move a terminal's cursor or reorder its text from hiding where a comment ends. None of this stops a text from steering an agent that reads it: the agent reads the words whatever frames them. The mark's work is narrower, keeping the command's own output trustworthy as the command's. Containing a steered agent is the work of what it may write, which its grants and DEC-047's refusal already bound.

**Why the author's standing, as the service states it.** The text carries no authority of its own, but its author may: the answer of the person who owns a Task weighs more than a passer-by's. The service states each author's association with the repository and whether the account is a bot's, so the view shows both, and the reader weighs them. Judging them in the view would decide for every reader whose word counts, which is no part of reading a page.

**Why the time of an edit.** A comment edited after it was answered may no longer say what the answer answered. The time of its last edit tells the reader that it changed, and when.

**Why a hidden comment is not marked.** The service's interface that lists an issue's comments does not say which are hidden; only its other interface does. Reading that one as well, for each page, would double the reads for one flag. A hidden comment shown unmarked is still quoted as data, and still carries its author's standing.

**Why the page read stays out of the whole-log reader.** That reader promises its folds a log read whole, and a fold of a log cut short could miss the claim that holds. A read of one page beside it would put a log cut short one call away from every fold. A module of its own keeps the two apart, and sharing the parsing of one comment keeps them meaning one thing by a comment.

### Alternatives considered

- **A command of its own for comments.** Rejected ("Why an option on the two views").
- **`--comments` as a value of `--field`.** Rejected ("Why a mode, rather than a `--field`").
- **Comments shown beneath the summary.** Rejected ("Why in place of the summary").
- **Every comment at once, with no paging.** Rejected: a long discussion would come back whole, past what a reader can take in at once, and an agent's context would hold all of it to read its last answer.
- **Newest first.** Rejected ("Why oldest first").
- **Paging by a cursor.** Rejected ("Why pages numbered, rather than a cursor").
- **A pull request's reviews and line comments merged with its conversation by time.** Rejected ("Why only the conversation's comments on a pull request").
- **Each comment in a fenced block of Markdown.** Rejected: a comment's text can hold a fence of its own and close the block, so a fence sets the text apart only until the text says otherwise. A mark on each line holds whatever the text holds.
- **A page past the last as a usage error.** Rejected ("Why a page past the last is no error").
- **The page read as a second function of the whole-log reader.** Rejected ("Why the page read stays out of the whole-log reader").

## Implications

- **The two views** gain `--comments`, `--page` and `--per-page`, and `--json` with `--comments` gives the page as data, as points 1 to 4 say. This is a surface change of each view.
- **The view of an issue** prints through DEC-067 point 7's escaping at its entry point (point 5). Its summary and its fields, `body` among them, now print escaped what they printed as it came. This is a surface change too.
- **The read of one page** lives in a module of its own (point 7). It shares with the whole-log reader only the parsing of one comment, which comes to give the fields this record shows: the author's association, the time of the last edit and the comment's address. A test holds that no fold calls the read of one page.
- **The capability's README,** where it lists its read commands, names the option, its paging, the fields of its data, and that a comment's text is quoted data with no authority of its own.
- **The `pm` skill,** where it reads an issue, reads the Task's comments through the view of the issue. It says that their text carries no authority of its own, that who wrote it decides how much weight it has, and that the author's standing on each page is what the agent weighs that by.
- **The project-manager agent** runs the views under its present grants: the option reads through the view, and the grants change nothing.
- **Tests** hold an issue with no comments, under `--page` too, one page, several pages with the paging lines before and after, a page past the last, `--json`, a pull request named by its branch, an edited comment, a comment with no text, and the author's standing. They hold a comment whose text holds a heading, a line like the command's own paging, a command to run and each kept line end, and a title holding a line end. They hold the view of an issue printing its summary and `--field body` escaped.
- **Left open:** a view of a pull request's reviews and line comments, read as a paged list of their own, not merged with the conversation; and whether the view of a pull request's every posted verdict (`show-pr --field review-history`) should set a verdict's text apart as this record sets a comment's. This record leaves it as it is.
- **No accepted record is edited** by this one.
