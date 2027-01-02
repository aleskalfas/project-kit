---
reader: act-ai-agent
kind: reference
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/software-engineering-javascript/decisions/**
        - .pkit/capabilities/software-engineering-javascript/scripts/**
        - .pkit/capabilities/software-engineering-javascript/settings/**
        - .pkit/capabilities/software-engineering-javascript/package.yaml
        - tests/test_software_engineering_javascript*.py
      record:
        - "software-engineering-javascript:DEC-001"
        - "software-engineering:DEC-005"
        - "software-engineering:DEC-023#2"
      artefact:
        - .pkit/capabilities/software-engineering/README.md#the-floors-project-file
        - .pkit/capabilities/software-engineering/README.md#the-installed-packages-in-a-copy
        - .pkit/capabilities/software-engineering/README.md#pkit-software-engineering-check
        - .pkit/cli/README.md#capabilities--two-ways-in
---

# software-engineering-javascript capability

This capability brings the checks for JavaScript, TypeScript and style sheets to software-engineering's floor of checks, the checks that tools run on every change to a project's code ([software-engineering:DEC-005-floor-of-checks]). A project that writes any of the three and has software-engineering installed installs it.

Say a change writes `cell.innerHTML = run.name` and `color: crimson`. Both fail. The first message says to write `cell.textContent`, since a run's name could carry a script. The second says to use a named style value, as `var(--failed)`. An old function of 60 statements fails nothing. And where the change renames `score` to `result` in a run's type, the chart that still reads `score` fails, though the change did not touch it.

## What it checks

The floor's check runs it on the files a change touches, the type checker over every program the project holds, and fails only on what the change made worse than its base, save that each touched file must be formatted and save in the cases under [Types](#types). It covers `.js`, `.mjs`, `.cjs`, `.jsx`, `.ts`, `.mts`, `.cts`, `.tsx` and `.css` files. It does not read HTML, templates or the scripts in them, Sass, or formats such as `.vue`, which the check reports as covered by no bundle.

- **Biome's recommended rules,** less the one on the order of selectors, with `!important`, an unknown style property and an unknown element refused too.
- **Writes that could run a script in a page:**
  - `innerHTML`, `outerHTML` or `srcdoc` set to anything but a written string
  - `insertAdjacentHTML`, `setHTMLUnsafe`, `createContextualFragment`, `document.write` and `dangerouslySetInnerHTML`
  - `eval`, `new Function`, a timer given a string, and a written `javascript:` address
  - `srcdoc` or a handler such as `onclick` set as an attribute, and any of these set through `Object.assign`
- **A colour outside the files the project names for its colours:** any form in a style sheet, and a hex or `rgb()`-like one in an element's `style`. While the project names none, every colour is refused.
- **Wrong types,** by TypeScript's own checker over each whole program, in strict mode ([Types](#types), below). Beside them, an `any` written in TypeScript, `@ts-ignore`, and syntax that does not vanish with the types, such as an `enum`.
- **Sizes,** each on trial:

| Measure | Limit | How it is counted |
|---|---|---|
| `file-lines` | 300 | every line of the file as Biome formats it, comments and blank lines among them |
| `function-statements` | 50 | as Biome counts them, which leaves out those in a `switch` case |
| `complexity` | 15 | Biome's cognitive complexity |
| `parameters` | 5 | a function's, a type's or a signature's |

**Left to the reviewers:** an address or a property's name taken from data, a size written in place, any other colour a script sets, such as a chart's or a named one, a colour set by a class name, and a style value nobody declared.

> [!NOTE]
> **Copied code is not checked yet.** The record below lists the Task that builds it.

A function goes by a name that holds the names around it, as `Board.draw`. One with no name is `<anonymous>` under those names. Functions of one scope that share a name, or have none, count as one, at the largest.

### Types

The checker runs over every program the project holds, at the head and at the base, and reports what it finds in any file. So a change answers for a caller it broke in a file it left alone, and a type error the base already had fails nothing, save in the cases below.

- **A program** is each `tsconfig.json`, and each configuration one of them names among its `references`. A browser frontend and Node scripts each keep a program of their own, such as `frontend/tsconfig.json` with `"lib": ["ES2024", "DOM"]` and a `tsconfig.json` at the root with `"types": ["node"]`.
- **A program that references others fails the check,** with a message that its types across references are not checked yet. Checking them needs the declarations the referenced programs build, which the check never builds. A program that reads no file of its own, as one that only gathers others, is checked as it is, and so is each program it gathers.
- **An error outside a program's scripts fails the check,** such as an option of its configuration that TypeScript refuses. One that stops TypeScript's type check hides every type error, so the check cannot tell which types it checked, and never holds such an error as one the base already had. A program that reads no file hides nothing, so that error is a finding on its `tsconfig.json`.
- **Either fails as a check that could not run,** at the head or at the base: the bundle gives no answer there, so Biome's findings on that side wait too until it is mended.
- **A file the change adds fails nothing at the base.** The base's copy takes the head's `tsconfig.json` files, so where the change adds a file one of them names, among a program's `files` or as a configuration it extends, the base's copy lacks it. That error is then no failure at the base. But the program holds nothing there, since its copy lacks part of what the head checks: each type error only it reports at the head fails, as new, even one the base already had.
- **Strict mode,** with JavaScript's types checked too, from the comments that hold them. A parameter JavaScript leaves untyped is no finding.
- **A script in no program** fails as `no-program`, since nothing checks its types.
- **Each finding** takes TypeScript's code as its rule, as `TS2322`. One in an installed package is not the project's.
- **The base reads its own code.** The bundle names `node_modules` as its folder of installed packages, so the floor's check links them into its copy of the base, and a package of the project's own, as in npm workspaces, leads there to the base's own code ([The installed packages in a copy](../software-engineering/README.md#the-installed-packages-in-a-copy), [software-engineering:DEC-023-bundles-languages-and-links]).
- **It writes nothing:** no output, and no record of a run, even where a program builds incrementally or is composite.
- **Not tried:** a package of the project's own whose types are built rather than written, which the base's copy does not hold.

## Add it to a project

The project installs the capability first: `pkit capabilities install software-engineering-javascript`. The software-engineer then does these steps in the first change the check fails, and the project reviews them there:

1. **Add Biome and TypeScript,** in the folder that holds the `package.json`: `npm install --save-dev --save-exact --ignore-scripts @biomejs/biome@2.6.11 typescript@7.1.2`, with `@types/node` beside them where the project has Node scripts. Commit `package.json` and the lock. A project with no `package.json` gets one from `npm init --yes`.
2. **Extend the settings,** in a `biome.json` in that same folder. In a frontend one folder below the repository's root, the path starts with `../`:

   ```json
   {
     "extends": ["../.pkit/capabilities/software-engineering-javascript/settings/biome-floor.json"]
   }
   ```

3. **Extend the checker's settings,** in each `tsconfig.json`, by its path from that file's folder, in a list beside an `extends` it already has. Add a `tsconfig.json` where a script lies in no program:

   ```json
   {
     "extends": "./.pkit/capabilities/software-engineering-javascript/settings/tsconfig-floor.json"
   }
   ```

4. **Name the files that hold the colours,** in the same `package.json`, each by its own path from that folder:

   ```json
   "software-engineering-javascript": {
     "colours": ["src/tokens.css"]
   }
   ```

5. **Keep `node_modules/` out of git.**
6. **Run the check:** `pkit software-engineering check`. A change to any of these files touches every file the bundle covers, so format them all in this change: `npx biome format --write .`.

**In a new checkout or worktree,** install the packages first, with `npm ci --ignore-scripts`, or with `--offline` too where npm's cache holds them. Until then the check fails and gives that command. It never uses another checkout's packages.

**With another package manager,** the project keeps its lock, where the manager fills `node_modules`. The check gives the command for npm, pnpm, Yarn or Bun, by the lock it finds. Yarn without a `node_modules` folder is reported as a missing tool.

**Checking needs no Node.** Biome's own program and TypeScript 7's own checker run, from the project's installed packages, found from the folder of a file's settings, or of a program's `tsconfig.json`, upward. An earlier TypeScript has no such program, so the check reports it as missing. A program git tracks, or one that lies outside a `node_modules` folder, is never run, so no commit supplies its own checker.

**`node_modules` is a folder of its own in each checkout.** A `node_modules` that is itself a link, or a package in it that leads out of the repository, fails the check as `unlinked`.

## Which settings reach a file

Each file is checked under the nearest folder above it that holds a `biome.json`, with the Biome installed there or in a folder above. So `frontend/` keeps its own lock, settings, numbers and colours, and scripts at the root keep theirs. `biome.jsonc`, `.biome.json` and `.biome.jsonc` are read too.

- **A configuration with `"root": false`** stands under the one above it. Where it says `"extends": "//"`, it takes that one's settings, the bundle's among them.
- **A file no configuration reaches** is checked under the bundle's settings, and fails for the line it lacks.
- **A file the project's settings leave out of Biome** fails as `left-out`. Leave it out in [the floor's project file](../software-engineering/README.md#the-floors-project-file) instead, with a reason.
- **A project's own `files.includes`** is added after the bundle's, and replaces nothing in it. So a `"**"` in the project's list takes back in the two folders the bundle leaves out, unless `"!!**/.agent-workspace"` and `"!!**/.claude/worktrees"` follow it. With the two taken in, a run of Biome over the whole folder, such as `npx biome format --write .`, stops where it meets another `biome.json` there.
- **The bundle's patterns,** which find most writes into a page and most colours, run apart from the project's settings, so an editor that runs Biome does not show them. The check does.

## Loosening a rule or a number

Each loosening needs its reason in [the floor's project file](../software-engineering/README.md#the-floors-project-file), under the bundle `javascript`:

| What changes | Where | Its `tool` and `setting` |
|---|---|---|
| A rule of Biome's turned off, for every file or in `overrides` | `biome.json` | `biome`, as `suspicious/noDoubleEquals` |
| A call dropped from the list of `noJsRestrictedProperties` | `biome.json` | `biome`, as `nursery/noJsRestrictedProperties[insertAdjacentHTML]` |
| The formatter turned off | `biome.json` | `biome`, `format` |
| A function's limit raised, by the option of its rule | `biome.json` | `biome`, as `function-statements` |
| A file's lines raised, as `"file-lines": 400` | `package.json`, under `software-engineering-javascript` | `js-adapter`, `file-lines` |
| A check of strict mode turned off, or `strict` itself, or JavaScript's types or the refusal of an `enum` | `tsconfig.json`, or one it extends | `tsc`, as `noImplicitAny`, `checkJs` or `erasableSyntaxOnly` |

A lower number, or a rule the project adds, asks for nothing. **An option that weakens a rule in another way,** such as a list of names a rule is to ignore, is not seen by the check, so a reviewer judges it in the diff.

## Exceptions in the code

Each is reported with its reason on every run, and one without a reason fails:

| Form | What it excepts |
|---|---|
| `// biome-ignore lint/suspicious/noDoubleEquals: <reason>` | the next line, from one rule named whole |
| `// biome-ignore lint/plugin/page-writes: <reason>` | the next line, from a pattern of the bundle's: `page-writes`, `style-colours` or `element-colours` |
| `// floor: allow[complexity]: <reason>` | a function, on its first line or in the comments right above it, from a measure |
| `// floor: allow[file-lines]: <reason>` | a file, before its first code |
| `// @ts-expect-error: <reason>` | the next line, from TypeScript's checks |

- **Wider than a line, so reported as loosenings:** `biome-ignore-all`, `biome-ignore-start` with its `biome-ignore-end`, `biome-ignore format`, and `// @ts-nocheck`, whose reason is a comment of its own on the line above.
- **Refused:** `@ts-ignore`, the `jscpd:ignore` marks, a `biome-ignore` that names no one rule, and an exception that excepts nothing.
- **In a style sheet,** write each as `/* ... */`.

## How it is built

- **The command,** `scripts/check.py`, runs on the bare `python3`, from 3.9 on, standard library only. It installs nothing, reaches no network and writes no file. The checker runs with `--noEmit`, and with `--incremental` and `--composite` off. Where a program is composite, `--declaration` stays on, as `composite` keeps it, so an option that needs it, such as `declarationMap`, stays valid.
- **The settings a project extends,** `settings/biome-floor.json` and `settings/tsconfig-floor.json`, keep their paths for good. `settings/biome-patterns.json` and `settings/patterns/` hold the bundle's own patterns, and `settings/limits.json` the limit on a file's lines.
- **The checker's settings in force** are read from each program's `tsconfig.json` and those it extends, as TypeScript 7 reads them: a check of strict mode is on unless one turns it or `strict` off.
- **No parser of its own.** A function's name and its lines, and every comment, come from the syntax tree `biome inspect file` prints. The settings in force come from `biome inspect config` and `biome rage --linter`. Each is Biome's to change with its version, so output the command cannot read is no answer, which fails the check.
- **A pattern can fail on a file,** and its other findings there are then lost. The file fails as `pattern-failed`.
- **The versions it is written for:** Biome 2.6.11 and TypeScript 7.1.2, on macOS and Linux. Windows is not tried. Its tests run them from the lock in `tests/javascript_tools/`.

## Its decisions

- [software-engineering-javascript:DEC-001-javascript-typescript-floor]: what is checked in the three languages, with which tools, at which numbers, and how a project installs them.

## Dependencies

- **software-engineering,** whose slot for the floor's checks it fills. Its install is refused without it.
- **Biome and TypeScript 7,** from the project's own packages. npm, or another package manager, installs them.
- **git and `python3`,** which [the floor's check](../software-engineering/README.md#pkit-software-engineering-check) needs too.
