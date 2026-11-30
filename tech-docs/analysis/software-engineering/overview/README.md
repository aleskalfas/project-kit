# Overview of the analysis of software-engineering

<!-- pkit:overview reads=5 fingerprint=sha256:3069329f1da567ceb011e44b85eddfe30cc4734072fc828e0c1327960280f2a7 -->

[software-engineering exists so code that agents write follows a project's own conventions, and code is reviewed before it merges](../../../../.pkit/capabilities/software-engineering/decisions/DEC-003-purpose.md).

This analysis describes what software-engineering does: who uses it, what they do with it, and what it must meet. It builds on the analyses of core and project-management.

## Areas

### 010-build

Build each change with an AI agent that writes its code to the project's own conventions, each answer the change was not asked for decided by a person.

**Its requirements:** none.

**Its use cases:**

- [UC-001 — Build my change under my project's conventions](../use-case-model/use-cases/010-build/UC-001-build-under-conventions.md)
- [UC-081 — Decide each answer my change was not asked for](../use-case-model/use-cases/010-build/UC-081-decide-unasked-answers.md)
- [UC-113 — Hold every change to my code to checks that tools run](../use-case-model/use-cases/010-build/UC-113-hold-code-to-checks.md) ([not built yet](#not-built-yet): variant 3b, variant 3c, variant 3d, variant 3e, variant 3f, variant 3g, variant 3h)

**Its journeys:** none.

### 020-review

Review each change before it merges, so no merge rests on code or an answer that does not hold.

**Its requirements:** none.

**Its use cases:**

- [UC-080 — Have a change's answers checked by a reviewer other than their writer](../use-case-model/use-cases/020-review/UC-080-check-answers.md) ([not built yet](#not-built-yet): variant 1b)
- [UC-112 — Have a change's code reviewed for correctness and security](../use-case-model/use-cases/020-review/UC-112-review-code.md)

**Its journeys:** none.

## Reference

### Who takes part

| Actor | Who they are | Areas they act in |
| --- | --- | --- |
| core:ACT-ai-agent — AI agent | An actor of the analysis of core, which the head of the [glossary](../glossary.md) lists. | [010-build](#010-build), [020-review](#020-review) |
| core:ACT-developer — Developer | An actor of the analysis of core, which the head of the [glossary](../glossary.md) lists. | [010-build](#010-build), [020-review](#020-review) |
| core:ACT-merge-authoriser — Merge authoriser | An actor of the analysis of core, which the head of the [glossary](../glossary.md) lists. | [010-build](#010-build), [020-review](#020-review) |

### Concepts

The [glossary](../glossary.md) defines each term.

### Requirements in no area

- [REQ-060 · Quality · A secret never goes on a command line](../requirements/quality/REQ-060-secret-off-command-line.md)

### Not built yet

What the use cases describe and the system does not do yet, each with the record that decides it and the issue that tracks it (software-analysis DEC-001 point 1):

- [UC-080 — Have a change's answers checked by a reviewer other than their writer](../use-case-model/use-cases/020-review/UC-080-check-answers.md): variant 1b, decided by `COR-050#3`, tracked in `#1966`
- [UC-113 — Hold every change to my code to checks that tools run](../use-case-model/use-cases/010-build/UC-113-hold-code-to-checks.md): variant 3b, decided by `software-engineering:DEC-005#2`, tracked in `#3631`
- [UC-113 — Hold every change to my code to checks that tools run](../use-case-model/use-cases/010-build/UC-113-hold-code-to-checks.md): variant 3c, decided by `software-engineering:DEC-005#9`, tracked in `#3631`
- [UC-113 — Hold every change to my code to checks that tools run](../use-case-model/use-cases/010-build/UC-113-hold-code-to-checks.md): variant 3d, decided by `software-engineering:DEC-005#7`, tracked in `#3631`
- [UC-113 — Hold every change to my code to checks that tools run](../use-case-model/use-cases/010-build/UC-113-hold-code-to-checks.md): variant 3e, decided by `software-engineering:DEC-005#7`, tracked in `#3634`
- [UC-113 — Hold every change to my code to checks that tools run](../use-case-model/use-cases/010-build/UC-113-hold-code-to-checks.md): variant 3f, decided by `software-engineering:DEC-005#10`, tracked in `#3631`
- [UC-113 — Hold every change to my code to checks that tools run](../use-case-model/use-cases/010-build/UC-113-hold-code-to-checks.md): variant 3g, decided by `software-engineering:DEC-005#6`, tracked in `#3645`
- [UC-113 — Hold every change to my code to checks that tools run](../use-case-model/use-cases/010-build/UC-113-hold-code-to-checks.md): variant 3h, decided by `software-engineering:DEC-005#4`, tracked in `#3645`

### Diagrams

`pkit analysis diagram --analysis software-engineering` prints this analysis's diagrams from the working tree. Its subjects are `use-cases`, `journeys`, `requirements` and `chain`, or a journey's or a requirement's id.

---

The command `pkit analysis overview` writes this page from the analysis. Change the analysis, never this page (software-analysis DEC-003 point 8).
