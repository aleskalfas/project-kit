---
id: DEC-001
title: JavaScript, TypeScript and styles meet the floor through Biome, TypeScript's checker and jscpd
status: accepted
date: 2026-12-29
author: Aleš Kalfas <kalfas.ales@gmail.com>
deferred-builds:
  "7": "once reviews block on a TODO with no issue, or a comment that restates the code, in two changes of JavaScript or TypeScript"
---

**In plain terms:** every change to JavaScript, TypeScript and style sheets is checked for likely mistakes, dangerous writes into a page, wrong types, copied code, colours outside their one place, and files and functions grown too big.

Say a change writes `cell.innerHTML = run.name` and `color: crimson`, and copies a four-line helper. All three fail: a run's name could carry a script, the colour escapes a restyling, and the helper has a home. The builder writes `cell.textContent = run.name` and `color: var(--failed)`, and imports the helper. An old function of 60 statements fails nothing.

## Context

A capability fills [software-engineering:DEC-005-floor-of-checks]'s floor for a language. The tools were tried on 14 planted dangerous writes, 22 files of page code and 405 scripts, mostly ESLint's own (project-kit#4281).

## Decision

**JavaScript, TypeScript and CSS meet the floor through Biome, `tsc` and jscpd, pinned by the project's lock, and an adapter with no parser.**

### 1. What it covers

- **`*.js`, `*.mjs`, `*.cjs`, `*.jsx`, `*.ts`, `*.mts`, `*.cts`, `*.tsx` and `*.css`,** in one bundle ([software-engineering:DEC-023-bundles-languages-and-links] point 1). A file the browser loads as written is JavaScript, its types in comments; any other may be TypeScript.
- **Reported as not covered:** HTML and templates, their scripts included, Sass, and formats such as `.vue`.

### 2. What it refuses

- **Likely mistakes:** Biome's recommended rules, less the noisy one on the order of selectors; `!important`; an unknown style property or element.
- **Dangerous writes into a page:**
  - `innerHTML`, `outerHTML` or `srcdoc` set to anything but a written string
  - `insertAdjacentHTML`, `setHTMLUnsafe`, `createContextualFragment`, `document.write`, `dangerouslySetInnerHTML`
  - `eval`, `new Function`, a timer given a string, a written `javascript:` address
  - `srcdoc` or a handler such as `onclick` set as an attribute, and these properties set through `Object.assign`
- **Colours** outside the files the project names, each by its path, never by a pattern: any form in a style sheet, a hex or `rgb()`-like one in an element's `style`. With none named, every colour is refused, and the message says how to name one.
- **Wrong types,** over the whole program in strict mode, save an untyped parameter in JavaScript; an `any` written in TypeScript; a script in no program; and syntax that does not vanish with the types, such as an `enum`.
- **Left to reviewers:** an address or a property's name taken from data, a size written in place, any other colour set in a script, such as a chart's, or by a class name, and an undeclared style value.

### 3. What it counts

- **A file:** 300 lines, once formatted.
- **A function:** 50 statements, less those in a `switch` case; a cognitive complexity of 15; and 5 parameters.
- **A copy:** a run of 50 tokens over 4 lines, or a whole function of 4 lines or more, its local names changed or not.
- **Each number is on trial.** Of the 22 files 6 were too long, with 1 function over on statements and 6 on complexity. They held no copy; the 405 scripts held 170.
- **A function's name** holds the names around it, as `Board.draw`. Those of one scope with the same name, or none, count as one, at the largest.
- **Copies left to the reviewer:** a function under four lines; and in a test file, one shorter than a copied run or with its local names changed.

### 4. The tools, their settings and their exceptions

- **Biome** (tried at 2.6.11) lints, formats and measures functions, with patterns of ours for some writes and colours. **`tsc`** (7.1.2) checks types, **jscpd** (5.4.4) finds copies, and **the adapter** counts lines and finds missing reasons. It reads a function's name and last line, and a copy's lines of code, from the syntax tree Biome prints.
- **A project adds** `extends` to `biome.json` and each `tsconfig.json`, a program of its own. Numbers for lines and copies, and the files for colours, go in `package.json`, under the capability's name.
- **The bundle's settings leave out** the agent workspace and the folders of worktrees, since Biome stops on a second `biome.json`.
- **An exception:** `biome-ignore <rule>: <reason>`, `@ts-expect-error: <reason>` or `floor: allow[<measure>]: <reason>`, a copy's measure being `duplicate-code`.
- **A loosening:** Biome's forms for a file, a range or the formatter, and `@ts-nocheck`, its reason on the line above.
- **Refused:** `@ts-ignore`, jscpd's own marks, and any form with no reason.
- **The environment's files:** `package.json`, the package manager's lock, `biome.json`, each `tsconfig` and the bundle's settings.
- **Time for one call:** five minutes.

### 5. Subfolders, workspaces and the base's code

- **A frontend in a subfolder** keeps its lock and settings there, and each tool runs from the folder of a file's settings. Browser and Node code have separate type settings.
- **Each copy of a commit** reaches the installed packages through the check's links ([software-engineering:DEC-023-bundles-languages-and-links] point 2).
- **A tool's program comes from the tree the check runs in,** never from a copy or a file of the project's own, so no commit supplies its own checker.
- **The type checker writes nothing:** no output, and no record of a run, which head and base would share.

### 6. Installing, with or without Node

- **The builder adds the tools** at the versions the README names, each public for seven days or more. Where the registry or the harness's sandbox stops the install, it changes no package and reports it.
- **Type packages,** such as `@types/node`, are decided here, for Node and each library the project already uses.
- **Every install runs with `--ignore-scripts`,** the online one that fills the cache and each checkout's `npm ci --offline`. A package that needs its script is named by the project and run by itself.
- **Another package manager** stays, with its lock, where it fills `node_modules`. Yarn without that folder is reported as missing tools.
- **Packages not installed,** as in a new worktree, fail the check, which says how to install them. Another checkout's never stand in.
- **Checking needs no Node,** and any Node with npm may install, even the one pyright's `nodejs` extra brings, on which nothing here relies.
- **A Python project with three scripts** adds a `package.json`, a lock and about 160 MB a checkout, or leaves the capability out, its scripts reported as not covered.

### 7. Caps on comments and a TODO rule come later

Built once reviews block on a TODO with no issue, or a comment that restates the code, in two changes of JavaScript or TypeScript. Until then no evidence shows a tool is needed, and the general page holds both.

## Rationale

**Why Biome, not ESLint.** With our patterns it found the same 13 of the 14 writes. It installs 2 packages, not 98, and works beside TypeScript 7, where ESLint's TypeScript package would not start.

**What it costs.**
- A Biome release may change its printed tree, or three rules still in its trial group. The lock pins it, and the bundle's tests plant the writes.
- Small functions that differ only in strings or numbers count as copies.
- A project that upgrades this capability before software-engineering loses every language's checks, Python's too, until it upgrades both.

**Not tried:** a whole TypeScript app; Linux and Windows; another package manager; and a package of the project's own whose types are built, not written: the base's copy has no built files, so they go unread there.

**Not taken:** ESLint with Prettier; Oxlint with Oxfmt, unfinished; Stylelint, 30 packages for what a pattern finds.

## Implications

- **It rests on [software-engineering:DEC-023-bundles-languages-and-links],** accepted in the same change.
- **Tasks,** each after the first alone unless it says otherwise:
  1. **Biome and the adapter:** points 1 to 4 and 6 for all they hold, in all three languages, and a frontend in a subfolder (L). The bundle's entry says which files are modules once the slot's schema holds that field ([software-engineering:DEC-010-design-before-code]), in whichever change lands second. The capability declares `node_modules` as a folder its tool rebuilds. This Task makes the `security-reviewer`'s edit below. After it a TypeScript app can start: its code is formatted, linted and measured, and the app runs `tsc` itself until the types Task.
  2. **The links and the entry's field,** in software-engineering, tested with a stand-in bundle (S). It waits on no Task.
  3. **Types** (M). It waits on the links too.
  4. **Copies** (M), with the general page's line and, on JavaScript's page, the copies left to the reviewer (point 3).
  5. **The reading of npm packages** that [software-engineering:DEC-016-technology-choices] point 3 asks: the packages a project names and locks, and what the npm registry holds about them (M). Until it lands, no agent may approve an npm library in the person's place.
  6. **JavaScript's page of good practice,** and its page for a web frontend ([software-engineering:DEC-013-pages-by-kind-of-software] point 7) (S).
  7. **A trial** on the first frontend and on one TypeScript app: each number is kept or changed on what it finds (M). It waits on Tasks 3 and 4.
- **One edit to an accepted record,** made here once a person accepts this one ([pkit:COR-066] point 5). In [software-engineering:DEC-009-structure-lines-block] point 2, "One home for a helper", the last sentence gains, after "the line leaves this case to the floor": *, save the copies that language's page of good practice names as left to the reviewer*. It takes no pointer to this record, which a project without JavaScript does not have. Python's page names none, so nothing changes there.
- **The general page's line** on a copied function gains the same words, in the copies Task.
- **The `security-reviewer`'s definition** gains, in its class on cross-site attacks, a property or an attribute whose name is taken from outside. It holds for every project.
- **Not decided here:** what a new web app starts with, which a record of its own is to decide: its language, how its logic is tested, its browser tests, the file of its look's values, and the agreement between its pages and its backend. Nor which module may import which, nor exports nobody uses.
- **Surface change:** each Task declares its own. This record ships nothing. **No migration.**
