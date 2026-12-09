---
reader: user
kind: reference
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/evidence/scripts/**
        - .pkit/capabilities/evidence/schemas/**
        - .pkit/capabilities/evidence/skills/**
        - .pkit/capabilities/evidence/decisions/**
        - .pkit/capabilities/evidence/package.yaml
      record:
        - COR-007
        - COR-017
        - COR-020
        - COR-021
      artefact: [.pkit/cli/README.md#validate]
---

# evidence capability

A lightweight citation discipline for projects that make factual claims grounded in external sources. Every factual claim in adopter-authored text carries an inline `[ev:slug]` token; every slug resolves to a record in a per-directory `evidence.yaml` carrying the verbatim excerpt and source pointer. A validator script enforces the chain.

Install this capability when:

- The project makes claims about external facts (dates, prices, locations, regulations, vendor terms).
- You want a lightweight grounding discipline rather than a heavyweight evidence-management system (confidence tiers, anchored ratings, second-agent verification).
- You'd benefit from a CI-friendly validator that fails on cited-but-missing slugs.

Skip it for projects whose claims are about their own internals — `pkit refs validate` already covers those.

## What this capability ships

`pkit capabilities install evidence` copies the following into the adopter's `.pkit/capabilities/evidence/`:

- `decisions/DEC-001-citation-discipline.md` — the `[ev:slug]` token convention and slug grammar.
- `decisions/DEC-002-evidence-record-schema.md` — the per-directory `evidence.yaml` shape with `schema_version: 1`.
- `decisions/DEC-003-validation-model.md` — the validator's contract (what's checked, what fails, exit codes).
- `decisions/DEC-004-records-added-by-command.md` — the contract of `pkit evidence add`: what it writes, what it refuses, and that it writes nothing on a refusal.
- `skills/evidence/` — the `evidence` skill, a composite (COR-020) dispatching to two operations: `add.md` walks an author through capturing a new record, adding it with `pkit evidence add` or by hand, and citing it in prose; `validate.md` through running the validator and resolving findings.
- `scripts/validate.py` — the validator. A Python script that declares its own dependencies (PEP 723) and reads the scope through `scripts/_lib/records.py`. Surfaces as `pkit evidence validate` per the capability-command-dispatch convention (per COR-021).
- `scripts/add.py` — adds evidence records to a scope's `evidence.yaml`, whole or not at all. A Python script that declares its own dependencies (PEP 723) and shares `scripts/_lib/records.py` with the validator. Surfaces as `pkit evidence add`; see [`pkit evidence add`](#pkit-evidence-add).
- `scripts/_lib/records.py` — what both scripts share: where a scope's `evidence.yaml` lies, and how it is read.

## Adopter setup

Install:

```
pkit capabilities install evidence
```

After install, create an `evidence.yaml` at each scope where you'll make external-fact claims, or let `pkit evidence add` start one with the scope's first record:

```yaml
schema_version: 1
records: []
```

Add the first record with [`pkit evidence add`](#pkit-evidence-add), or by hand through the `evidence` skill's add operation, cite it in prose with `[ev:<slug>]`, and run the validator:

```
pkit evidence validate <scope-dir>
```

The validator also remains invocable by direct path (`.pkit/capabilities/evidence/scripts/validate.py <scope-dir>`) for adopters whose kit predates COR-021's dispatcher; the `pkit evidence validate` form is the canonical invocation from v0.3.0 onward.

Each run checks one scope. A sub-directory with an `evidence.yaml` of its own is a scope of its own: the run leaves it out, and its citations never resolve against the outer scope's records. Named a directory that holds no `evidence.yaml`, the validator checks the scope that directory lies in. The missing file is an error only where no directory above holds one either, and a citation stands under the directory named.

Wire the validator into a pre-commit hook or CI job once the discipline lands. With several scopes, run it once per `evidence.yaml`.

## `pkit evidence add`

`pkit evidence add` adds evidence records to a scope's `evidence.yaml`, so an author, or an agent that may write only through commands, records evidence without editing the file ([evidence:DEC-004-records-added-by-command]). One record takes its excerpt from standard input and its other fields as options; several take whole records from standard input:

```
printf '%s\n' "$EXCERPT" | pkit evidence add <directory> --id <slug> --source-url <url> --fetched-at <YYYY-MM-DD> [--title <text>] [--note <text>] [--snapshot <path-or-url>]
pkit evidence add <directory> --records < records.yaml
```

- **Where it writes.** Into the `evidence.yaml` of the scope the directory lies in, the nearest one from the directory upwards, by the rule the validator reads by. Where no scope holds the directory, it starts `evidence.yaml` there, with `schema_version: 1` and the records.
- **The excerpt comes from standard input,** exactly as it arrives, its line breaks, spaces, tabs and final newline included. Given as an argument, an excerpt would have a `$` expanded by the shell and break on a quote. The other fields are options, named as the record's fields are.
- **Several records, all or none.** With `--records`, standard input holds one YAML or JSON list of whole records, each with its `excerpt` among its fields. The command writes all of them or none.
- **At the end of the list, and nothing else.** It adds each record after the list's last record, laid out as that record is, and leaves the rest of the file as it stood, its comments and formatting included. An empty `records: []` becomes a block list holding the records.
- **Read back before it writes.** It writes nothing unless the text it would write reads back with each new record as given and every earlier record unchanged. It then replaces the file whole, so a reader never sees half of one.
- **What it refuses,** writing nothing and saying why: a slug the scope already holds for a different record, naming the slug; a slug given twice in one call; a record the schema rejects, such as a slug outside the citation form or a required field missing; an empty excerpt; an `evidence.yaml` it cannot parse, or whose `schema_version` it does not know; a flow-style list that holds records, which it could add to only by rewriting them; and a text that does not read back as given.
- **A record already held unchanged counts as written,** so a call sent again writes nothing new and refuses nothing.
- **Runs at once.** Each run holds the scope's lock while it reads, checks and replaces the file, so runs at once on one file each keep their record. The lock is an exclusive `flock` on the directory that holds the scope's `evidence.yaml`. A caller that holds that lock itself, across a larger save, passes `--lock-held`, and the command takes no lock of its own.
- **What it prints.** For each record, on standard output, `evidence: added <slug> to <file>` or `evidence: <slug> already held in <file>, unchanged`. It exits 0 when every record is written or already held, 1 on a refusal, and 2 on a usage error, such as a directory that does not exist.
- **What it leaves alone.** It fetches nothing, and checks no excerpt against its source: the excerpt's fidelity stays the author's. It changes and removes no record, and editing the file by hand stays open.

## Citing this capability's decisions

Inside this capability's own content (and from any other kit-shipped or adopter content referencing the discipline), cite decisions by their filename stem:

```
[evidence:DEC-001-citation-discipline]
[evidence:DEC-002-evidence-record-schema]
[evidence:DEC-003-validation-model]
[evidence:DEC-004-records-added-by-command]
```

This is the COR-017 citation form. `pkit refs validate` walks the capability's subtree and resolves each citation.

## Dependencies

- **Backbone:** a version in the range the capability's [`package.yaml`](package.yaml) declares under `requires_backbone` (COR-017). The capability install/sync/upgrade mechanics depend on COR-017's runtime; the `pkit evidence validate` invocation depends on COR-021's capability-command dispatch landing in backbone v1.26.0.
- **uv** on the adopter's PATH to run the capability's scripts, each of which declares its own dependencies (PEP 723). The first invocation of each installs its dependencies transparently.
- No external accounts or services. The discipline is entirely local-file-based in this reference implementation.

## Variants

This capability ships a single reference implementation (`yaml-python` style: per-directory `evidence.yaml` + Python validator). Plausible future variants — covered by COR-017's variants note — include:

- A `sqlite` variant: SQLite-backed store, single file per project.
- A `zotero` variant: integrates with a Zotero library.
- A `bibtex` variant: BibTeX-style records.

These will land when an adopter case forces the second flavour, per COR-007's recurrence rule.
