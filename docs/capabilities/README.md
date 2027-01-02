---
reader: user
kind: signpost
pkit:
  friction:
    anchors:
      record: [COR-017]
      artefact:
        - docs/capabilities/living-docs/README.md#
        - docs/capabilities/project-management/README.md#
        - docs/capabilities/software-engineering/README.md#
        - .pkit/capabilities/software-engineering-javascript/README.md#
        - .pkit/capabilities/software-engineering-javascript/README.md#what-it-checks
        - .pkit/capabilities/software-engineering-python/README.md#
        - .pkit/capabilities/software-engineering-python/README.md#what-it-holds
---

# Capabilities

The guides to project-kit's capabilities, the disciplines a project installs only where it needs them, one folder for each:

- [living-docs](living-docs/README.md) — keeps your documentation true for its readers, even when agents write most of it.
- [project-management](project-management/README.md) — keeps your project's work as GitHub issues, which agents file, take, build and land by one rulebook.
- [software-engineering](software-engineering/README.md) — has agents write your code to your own conventions, and reviews each pull request's code and documentation before it merges.
- [software-engineering-javascript](../../.pkit/capabilities/software-engineering-javascript/README.md) — runs the checks for JavaScript, TypeScript and style sheets on each change software-engineering's floor of checks sees. They are Biome's lint and format, limits on size and complexity, and a check of types. They also refuse a write that could run a script in a page, and a colour written in place.
- [software-engineering-python](../../.pkit/capabilities/software-engineering-python/README.md) — runs Python's checks on each change software-engineering's floor of checks sees. They are ruff's lint and format, pyright's type check, limits on size and complexity, and a finder of copies.
