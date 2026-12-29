---
design-brief: true
---

<!--
The template of a design brief ([software-engineering:DEC-020-design-brief]). The record's
own front matter stays, and takes the field above. Everything below stands in place of the
stamped body.

A brief is at most three pages: 1,450 words from its first line to the end of its
Rationale, each picture counting as 200 of them. Its opening holds at most 250 words
beside its pictures. Comments, such as this one, do not count. Delete each as you write
what it asks for.
-->

<!--
The opening is the first page, and enough to decide from: what is built and for whom, in
two or three sentences.
-->

![](MAIN-PICTURE.svg)

<!--
The main picture shows the system: its main parts and what they talk to. In its brackets,
say in one sentence what it shows, for a reader who cannot see it.

Then one line for each main choice, with its reason. The line shortens the choice's point
below, which governs where the two differ. Such as:

- **Plain tables, released by number,** since a reviewer can read every changed row.
-->

Accepted by the person alone ([software-engineering:DEC-020] point 5).

## Context

<!-- The need: what is wrong or missing today, and for whom. -->

## Decision

<!-- The design in one bold sentence. -->

### How it works

<!--
The main case in numbered steps. Ask for a second picture where the steps are hard to
follow in words.
-->

### 1. The first main choice

<!--
What is used, why, and what it was chosen over. Each main choice is a point of its own, and
so is each other architectural choice the pieces share, where it fits under the cap. One
that does not fit takes a record of its own, cited here. A library that is a main choice is
a point too. Any other library a chooser may decide is left to the chooser.
-->

### 2. What is left out

<!-- What this work leaves out on purpose, and why. -->

## Rationale

<!--
Only what spans the choices, such as why they fit together, and the risks, each with what
guards against it. A choice's own reason stands in its point.
-->

## Implications

<!--
The edits this record makes to accepted records, each with what it makes that record say, or
that there are none. Where it changes a main choice of an older brief, it supersedes that
brief and restates what stands.
-->
