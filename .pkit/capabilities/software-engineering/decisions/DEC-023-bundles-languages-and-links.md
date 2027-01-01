---
id: DEC-023
title: A bundle may cover several languages, and the floor's check links installed packages into its copies
status: accepted
date: 2026-12-29
author: Aleš Kalfas <kalfas.ales@gmail.com>
---

**In plain terms:** each language's checks on a change come as one bundle, and the check that runs them compares the change with a copy of the code before it. This record lets one bundle serve several languages that the same tools read, such as JavaScript, TypeScript and CSS. It also lets the check link the project's installed packages into such a copy, where a bundle asks for it.

Say a change gives a shared function a second parameter and forgets a caller. With no links, the old code is checked against the changed function, shows the same error, and the change passes. With them, the old code is checked against its own function, shows none, and the change fails.

## Context

[software-engineering:DEC-005-floor-of-checks] point 4 has a capability bring a bundle for one language, and its point 2 copies only the files a commit holds, so no installed package. On 29 December 2026 a TypeScript type check was run on such copies (project-kit#4281). In a frontend's subfolder, the copy found no package. In npm workspaces, where a project's packages use each other, it read the changed code. With links both answers were right.

## Decision

**A capability may bring one bundle for several languages that the same tools read, and where a bundle asks for it, the floor's check links the project's installed packages into each copy of a commit it writes.**

### 1. One bundle may cover several languages

The same tools read them all, so they share their settings and their lock. The capability is named for the main one.

### 2. The check links installed packages into its copies

Where a bundle's entry names a folder of installed packages, the check lays links to them in each copy it writes, at the same place as in the tree it runs in. *Each copy* is the head's, the base's, the base as formatted, and the base under its own settings.

- **Where it lays them:** only in a folder the copy holds, through no link the commit holds, and never over a file or folder of the commit's. A commit may hold `frontend` as a link that leads outside the copy, and a link laid through it would be written there.
- **A package of the project's own** leads to the same path in the copy. A package the change moved leads, in the copies of the base, to where the base holds it.
- **Not linked:** an installed folder that is itself a link, or a package that leads out of the tree to anything but the project's own files. The bundle reports it as a failing finding that names it.
- **Removing a copy** removes its links, never what they lead to.
- **A bundle's command** writes nothing through a link.

## Rationale

**Why the check lays them.** The copies are the check's, and a bundle's command changes nothing. The check needs only a folder's name, so it still knows no language.

**Why links.** The check installs nothing and reaches no network (DEC-005 point 7), and copying the packages for each copy would cost their size each time.

### Alternatives considered

- **A capability for each language.** Not taken: three would share one set of tools and one lock.
- **Each tool pointed at the packages by its settings.** Not taken: each tool does it in its own way, and the project's own packages would still lead to the changed code.

## Implications

- **Edits to [software-engineering:DEC-005-floor-of-checks],** made here once a person accepts this record ([pkit:COR-066] point 5). Each ends with *(refinement per [software-engineering:DEC-023-bundles-languages-and-links])*:
  - **Point 2, "What it writes",** at its end: *Where a bundle's entry names a folder of installed packages, the check lays links to them in each copy it writes, at the same place as in the tree it runs in, a package of the project's own leading to the same path in the copy. It writes through no link the commit holds, and removing a copy never removes what its links lead to.*
  - **Point 4, "The slot":** "what one capability brings for one language, or what the project brings as a check of its own" becomes *what one capability brings for one language, or for several that the same tools read, or what the project brings as a check of its own*.
  - **Point 4, "What a bundle's entry declares",** a new last item: *the name of the folder its language's packages are installed in, where a copy needs links to them (point 2). It is optional and additive, so it breaks no bundle and the point's version stands.*
  - **Point 4, "A capability of its own, with a mandatory mark":** "named for software-engineering and the language" becomes *named for software-engineering and the language, or for the main one of those its bundle covers*.
  - **Point 7, "The base's code resolves to the base's copy",** at its end: *Where a bundle's entry names a folder of installed packages, the check's links do this for the project's own packages (point 2).*
- **One Task** builds the links and the entry's field, tested with a stand-in bundle, and declares its changeset. This record ships nothing.
- **The README** lists this record.
- **No migration:** the field is optional, and a project whose bundles name no folder sees no change.
