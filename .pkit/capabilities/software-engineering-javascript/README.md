---
reader: act-ai-agent
kind: reference
pkit:
  friction:
    anchors:
      path:
        - .pkit/capabilities/software-engineering-javascript/decisions/**
      record:
        - "software-engineering-javascript:DEC-001"
        - "software-engineering:DEC-005"
---

# software-engineering-javascript capability

This capability is to bring the checks for JavaScript, TypeScript and style sheets to software-engineering's floor of checks, the checks that tools run on every change to a project's code ([software-engineering:DEC-005-floor-of-checks]). It is for a project that writes any of the three and has software-engineering installed.

> [!WARNING]
> **Nothing is built yet.** This capability holds its first record and this page, and nothing that runs or installs. Until its first checks are built, a changed script or style sheet is reported as covered by no checks, and fails nothing. project-kit#3841 holds the work that builds them.

## Its decisions

- [software-engineering-javascript:DEC-001-javascript-typescript-floor]: what is checked in the three languages, with which tools, at which numbers, and how a project installs them.

A project cites a decision of this capability in the form above: the capability's name, a colon, and the record's file name without its ending, in square brackets.
