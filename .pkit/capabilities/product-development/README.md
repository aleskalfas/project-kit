# product-development capability

<one-paragraph summary: what discipline this capability formalises, who it's for,
when an adopter would install it (per COR-017)>

## What this capability ships

<list the kit-shipped artifacts an adopter receives when they
`pkit capabilities install product-development`: decisions, skills, agents, scripts, schemas>

- `decisions/DEC-NNN-*.md` — <the principles this capability fixes>
- `skills/<name>.md` — <the operational tasks this capability requires>
- `scripts/<name>.{py,sh}` — <runtime tools, if any>

## Adopter setup

Install:

```
pkit capabilities install product-development
```

After install:

<describe any per-project configuration the adopter must fill in, or
files/conventions they need to author themselves>

## Citing this capability's decisions

Inside this capability's own content, cite decisions by their filename
stem: `[product-development:DEC-001-<slug>]`. Other capabilities and adopter content
use the same form.

## Dependencies

<what the adopter needs in place for this capability to work — external
tooling, accounts, conventions, other capabilities>
