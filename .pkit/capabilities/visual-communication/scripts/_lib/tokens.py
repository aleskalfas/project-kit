"""Brands: their design tokens and Resolver document in the DTCG format 2025.10, the
foundations' declarations of the shared roles, axes, colour families, shapes, an order's
roles and pairs (DEC-004, DEC-032 point 1, DEC-036 point 1),
the own roles of the component libraries resolved with a brand (DEC-008), and the
component tokens of their components and of each brand's own (DEC-035, DEC-044).

**The foundations' declarations** (`roles.yaml`, format `roles`) name each shared role with
its type, and a default that aliases an older role where it has one; each shared axis with
its kind, its modes and its default; the colour families, each a mapping of its members to
colour roles; the shapes a notation maps a concept to, each an outline by its name
(`outlines`); an order's roles, where they declare them (`Order`): which colour role is the
first end, which the last, which the text on every step and which the page's ground, the
first three in no family, and no family named `order`; and the pairs of colour roles that
must contrast, at WCAG's levels. A shared role carries no value, so it is no DTCG token. A
role of the type `picture` takes a picture file of the brand as its value; it carries no
default, and no brand owes it a value (DEC-025 point 4).

**A component library's own roles** (`roles.yaml` of a library of kind `components` other
than the foundations, `read_own_roles`) lie under a group of its name, none under the group
of component tokens (DEC-004 point 7). Each has a type, and may carry a default: an alias
to another of its own roles, or to a role of a library it builds on, the shared roles
included, of the same type, never to a value or a component token (DEC-008 point 3). Its
pairs each name one of its own roles. It declares no axes, no colour families, no shapes,
no order's roles and no picture role, which the foundations' alone are. What is wrong in it
never refuses it: it is kept as its findings, each naming its version, and a role or a pair
that cannot be read is left out.

**A component token** (`read_component_tokens`) is declared in its component's own file,
under `tokens`, by its name alone, as `{type, default}`: its path is
`component.<library>.<component>.<name>`. Its type is any a role takes but a picture and a
shadow, and its default, always given, aliases what a library's own role's default may
alias, never a component token (DEC-035 points 1, 2 and 4). It is resolved as a
library's own role is, so the scope holds it among its library's roles, and tells it
apart (`Scope.tokens`). A token that cannot be read is left out, its finding in its
component's file. No pair names one (DEC-035 point 8). Only its component reads it,
which the engine judges where it reads the component (`layout`). The foundations ship
components too, so theirs declare tokens at `component.foundations`, as any library's
do, though the foundations have no own roles. So does each brand's own component, a
drawing among them, at `component.<brand>`, the brand standing as the component's
library: format 1 reads no brand's own roles, so its components' tokens are all the
scope holds of a brand (DEC-035 point 1, DEC-044 point 1). A colour a drawing of the
component names is a token too, of the type `color`, whose default is the value the
drawing's file gives (`component_drawings.colours`, DEC-097 point 2).

**A scope** (`Scope`) is the roles one resolution reads: the foundations' and the own roles
of each component library resolved with them, and the component tokens of each such
library's components and of each brand's, one version of each, under a lock or as a
version is checked alone (DEC-008 point 1, DEC-044 point 1). It judges each library's
defaults and pairs, and a brand's defaults as a library's, against the libraries it builds
on there: a default that aliases a component token, a role of an order (DEC-032 point 6),
a role of another type or of a library it does not build on, a default that leads nowhere
or a loop of defaults, each fails; a pair that, its own roles replaced by their defaults,
falls on no pair the foundations, the library or a library it builds on declares at a level
as strict fails; a role whose chain of defaults does not end at a shared role is stated as
a fact. A default of a brand's own component reaches the roles of each library the brand
names, the shared roles where it names the foundations. A brand it names, along its chain
or outside it, holds no role a default may alias, since format 1 reads no brand's own
roles and no default aliases a component token (DEC-044 point 1). A role's type reads from
the scope with no brand. It holds each component library, one that declares neither an own
role nor a component token among them, since a brand that names a library draws its tops
too (DEC-009 point 3).

**A brand** is one library version of kind `brand`. Its `library.yaml` names the DTCG
version, its Resolver document, its open roles, and the brand it builds on as its base, if
any. Format 1 reads this subset of DTCG 2025.10, and refuses the rest, which a later
format may add:

- *Token files* hold groups and tokens. A token has `$value`, and may have `$type`,
  `$description`, `$extensions` and `$deprecated`; a group may have the same but `$value`,
  and its `$type` passes to the tokens below it in the same file. Every name is a segment
  of a token path. The types are `color` (sRGB: `colorSpace`, three `components` in 0..1,
  `alpha` and `hex` optional), `dimension` (`value` in `px`), `fontFamily` (a name or a
  list), `fontWeight` (1..1000), `number` and `typography` (its five members). A value, or
  a typography member, may alias another token as `{a.b}`.
- *The Resolver document* has `version`, `sets` and `modifiers`, and `resolutionOrder`
  naming each set and modifier once as `{"$ref": "#/sets/<n>"}` or
  `{"$ref": "#/modifiers/<n>"}`; later wins. A source is `{"$ref": "<token file>"}`, a
  file of the brand's version folder. A modifier is a shared axis the brand varies:
  its contexts are the modes it gives, the axis's default among them, and its default the
  axis's (DEC-004 point 1). A brand may leave out an axis it does not vary. A modifier may
  hold `$extensions`. One that names its kind in the capability's extension key,
  `{"kind": "value"}` or `{"kind": "size"}`, is an axis of the brand's own (DEC-004 point
  2): its contexts are its modes, two or more, its default one of them. Only a brand that
  builds on no other declares one, and its name takes the prefix `own-`, which no shared
  axis's name takes (`own-axis-name`), so a new shared axis meets none (DEC-057).
- *Fonts* lie in the capability's extension key, `pkit.visual-communication`, on a
  `fontFamily` token: `files` maps each family to its file in the brand's version folder,
  or to `{"hash": "sha256:<hex>"}` for a file in the location's `fonts/`; `measure` says
  how it is measured, `file` alone in format 1.
- *A typography role set tight on purpose* (DEC-053 point 4): its token holds
  `tight-lines: true` alone in the capability's extension key, and any other key or value
  there, or `tight-lines` on a token of another type, is refused as `tokens-shape`. In a
  group's `$extensions` it says nothing, and asks the brand's releaser for attention,
  `tight-lines-refused`. `Brand.step_of` reads where a role's line height comes from, and
  whether its token carries the word, for the check of letters across lines.
- *A colour's gradients* (DEC-095 point 1): a `color` token holds its plain colour as its
  value, and may hold `gradient`, which a fill takes, and `line-gradient`, which a line
  takes, alone in the capability's extension key (`gradients.read`). A token that aliases a
  colour takes each of the two keys it does not hold itself, so every role, family and
  order's end takes a gradient with no library edited, and a mode that gives the token a
  value replaces it whole. `Brand.resolve` gives the plain colour, and
  `Brand.gradients_of` the gradients. Either key with no `$value` beside it, as where a
  mode's file gives a token its gradient alone, lies in a group's `$extensions`, where it
  says nothing: it asks the brand's releaser for attention, `gradient-alone`.
- *The brand's glass* (DEC-100 points 1 and 2): the shared role `family.glass` alone may hold
  `glass` there, a blur and a see-through tint beside an opaque plain colour, and then no
  gradient (`glass.resolved`). A token that aliases it is glass too, save one that holds a
  `gradient` of its own, which its fill takes instead. `Brand.glass_of` gives it. Alone, with no
  `$value` beside it, it says nothing, which `glass-alone` reports.
- *A shadow* (DEC-098 points 1 and 2) is a token of the type `shadow`, one layer or a list
  (`shadows.resolved`). Only the foundations declare a role of it, which no brand owes a
  value, and `Brand.shadows_at` gives. A value axis changes its colours alone.
- *A picture role's value* is an empty group at the role's path, with no `$type`, since
  DTCG has no type for a file (DEC-025 point 4). Its `$extensions` name the file in the
  capability's extension key, `{"file": "<name>"}`, by its bare name in the version's
  `pictures/`. It aliases nothing, no token aliases it, and it merges as a token does.

**The axes a brand has** (DEC-004 point 2, DEC-021 point 2), which its keys span:

- *every shared value axis, whole:* a mode the brand does not give takes its values at
  the axis's default, and in a brand built on another its base's values there. So a new
  mode of the foundations reads no released brand as broken;
- *a shared size axis only where it gives one:* a brand with no base has one where a
  modifier varies it, with the modes that modifier gives. A brand built on another has
  its base's sizes. So a brand that gives no size keeps its combinations when the
  foundations declare a size axis, and a piece that names a size it lacks is refused,
  the refusal naming the brand, and its base, that do not give it (`combinations_of`);
- *each axis of its own, whole,* in a brand with no base, and a brand built on it keeps
  it. An `Axis` of a brand's own is `own`. A key, a combination and a name in code read it
  as they read a shared one (DEC-004 point 3).

**Resolution** merges the brand's sources in resolution order for a combination, over the
roles' defaults, then resolves aliases. Every shared role but a picture role and a shadow role
must resolve in every combination, to its declared type; a loop or a dangling alias fails; a
value axis that changes anything but a colour, a shadow's colours or a picture fails. A
picture role's value names a file of the version's `pictures/`, found by its exact name as
version control lists the folder, and read as any picture file is (`pictures.Folder`), or that
is a finding in the version.
Open roles name roles the brand may give values, or groups of them by whole segments.

**A picture role's file in each combination** (`Brand.given`, DEC-025 point 4) is the file
of the brand version that gives the role its value there, the brand's own or a base's,
since a picture role aliases nothing. Within one key over the size axes, a brand gives a
picture role a file in every combination of the value axes, or in none, and the files it
gives there share one proportion of width to height, so one scene serves every value mode.
A brand that breaks either is at fault where its own values take part
(`picture-role-modes`, `picture-role-proportion`); where its base's alone do, the base's
own finding says so.

**A brand and a library's own roles** (DEC-008 points 1 and 4 to 6, DEC-044 points 1 to
3):

- *reached where named, or its own, or along its chain:* a brand reaches a library's roles
  and its components' tokens, to give one a value, open it or alias it, only where its
  `builds-on` names a component library by the major the scope's version fits (`named`),
  where it is the library, or where the library is a brand along its chain of bases
  (`reached`). Naming a brand outside its chain reaches none of that brand's roles. A token
  it holds under the name of a library it reaches, or under `component.<library>`, gives
  one of its roles, or of its components' tokens, a value; one that names none of them, or
  is of another type, is a finding. Format 1 reads no brand's own roles, so every token
  under the name of a brand along its chain, outside `component`, is one. Under its own
  name, outside `component`, a token stays private, with no finding, until the capability
  reads a brand's own roles. Under the name of a library it does not reach, or under
  `component.<library>`, a token stays private, and where the scope holds that library, as
  under a lock, it asks for attention;
- *defaults below every brand:* a default lies under the base's tokens and the brand's own
  sources, and is resolved after the merge, so it follows the value the brand gives the
  role it aliases. A role whose chain of defaults reaches no value has none under the
  brand; a brand that names its library gives each of its roles with no default a value
  in every combination, or that is a finding;
- *exports:* a brand exports, beside the shared roles, each role of a library it reaches
  that it or its base gives a value (`roles`). It exports a shared picture role only
  where it or its base gives it a value (DEC-025 point 4), and such a role is `pictured`. It
  exports a shadow role on the same terms (DEC-098 point 2).
  Every role with a value under it but a picture role or a shadow role, a role left at its
  default included, is `valued`. The document of values holds the valued and the pictured;
- *pairs:* a library's pair is judged at a brand only where the brand's values reach it,
  through a value the brand or its base gives a library's role along either role's chain
  of defaults, and then in every combination; at its defaults it is its library's to
  judge.

**A brand built on another** (DEC-004 point 6) marks one entry of its `builds-on`, a
brand, `base: true`. The caller gives the version folder of each library the lock names
(`locked`), and the base is read from the one of its name, first, its own base before it;
its major is the one the entry names. In each combination:

- *merged before aliases are resolved:* the base's tokens come first, then the brand's
  own sources in its resolution order. The brand's value for a role its base opens wins in
  the combinations its sources cover, and the base's holds elsewhere; every token that
  aliases the role, the base's own included, follows the merged value. A value the brand
  gives a role its base does not open is a finding, and the base's value holds, but for a
  token of its own components, which no base holds, so it gives one a value with no base
  opening it (DEC-044 point 1);
- *each library's private tokens stay its own:* an alias reaches the exported roles and
  the tokens of the library that writes it, never a token its base keeps private, nor a
  token of a brand along its chain that its base does not export, open or not, each of
  which fails (DEC-044 point 2). So a base may reshape its private tokens freely;
- *the base's axes:* the brand varies values on its base's axes, by their names and modes,
  its base's sizes and its own axes among them. A modifier for another axis, one that
  declares an axis of its own, a context for another mode, or another default fails;
- *chains narrow:* the brand's open roles name only roles its base opens to it, and the
  tokens of its own components, so each link of a chain opens at most what the last opens
  and its own. A base opens a role of a library only where it reaches that library, and a
  brand built on it gives the role a value only where it reaches the library too: a
  component library by naming it, and a brand along its chain, its own components' tokens
  among them, through its base, naming none of that chain but its base (DEC-008 point 4,
  DEC-044 point 2).

A brand that cannot be resolved raises TokenError, carrying its findings. One that can is
a Brand, whose `findings` hold what is wrong but leaves it usable: an open role it does
not have, a value for a role its base does not open, a font file nothing holds, a picture
file nothing holds or the capability does not read, a picture role given in some value
combinations of a key and not in others or given files of two proportions there, a
declared pair below its contrast, an order's text between its two ends or a first end that
stands out less from the page's ground than the last (DEC-032 point 2), a
token under a library's name that gives none of its roles a value, a role of a library it
names that it leaves with no value. Of a brand's own components' tokens and their defaults,
the scope's findings say what is wrong, each naming the brand's version (`Scope.findings`,
DEC-044 point 4). Its `facts` hold what its version alone states: each
shared picture role it gives no value (DEC-025 point 9). A library's own `roles.yaml` is
no brand's: its findings are the scope's (`Scope.findings`), each naming the library's
version. Every finding of a brand names the brand's version as where it lies, so its level
is read where it lies (DEC-002 point 7); a fault of the lock, a base it names at another
major or not at all, names none, and always fails. A brand's findings hold its base's too,
each naming the base's version; a pair, an order's ends or a font family is judged at the
brand only where the brand's values change what the base gives.

Knows nothing of the working folder, pieces, the list or the configuration.
"""

from __future__ import annotations

import hashlib
import math
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path, PurePosixPath
from typing import Any

from _lib import (
    component_drawings,
    glass,
    gradient_contrast,
    gradients,
    keys,
    pictures,
    places,
    shadows,
)
from _lib.env import MissingFont, UnvaluedRole
from _lib.files import FileError, read_bound
from _lib.findings import ATTENTION, FACT, FAILS, Finding
from _lib.libraries import FOUNDATIONS, LibraryError, read_library
from _lib.names import (
    COMPONENT,
    ORDER,
    OWN,
    PRIVATE,
    is_name,
    is_segment,
    is_token_path,
    quoted,
    starts_with_own,
    takes_own_prefix,
)
from _lib.outlines import CLOSE_IT, SIGN_OUTLINE, Outline, read_outline
from _lib.reading import ReadError, read_json, read_yaml
from _lib.wcag import contrast_ratio

#: The capability's extension key in DTCG files (DEC-004 point 1).
EXTENSION = "pkit.visual-communication"

#: The DTCG versions format 1 reads, for token files and the Resolver document alike.
DTCG_VERSIONS = ("2025.10",)

#: The DTCG types format 1 reads.
TYPES = ("color", "dimension", "fontFamily", "fontWeight", "number", "typography")

#: The type of a picture role, whose value is a picture file of the brand's version
#: (DEC-025 point 4). DTCG has no type for a file, so no token takes it.
PICTURE = "picture"

#: The types only the foundations' roles have, which no brand owes a value and no component
#: token takes (DEC-025 point 4, DEC-098 points 1 and 2).
UNOWED = (PICTURE, shadows.SHADOW)

#: The finding on such a role another library declares, by its type.
_ROLE_ELSEWHERE = {PICTURE: "role-picture", shadows.SHADOW: "role-shadow"}

#: The types a token of a brand's files may have: those a role of any library takes, and a
#: shadow, which only a box casts.
TOKEN_TYPES = (*TYPES, shadows.SHADOW)

#: The types a role may have: the DTCG types format 1 reads, and a picture.
ROLE_TYPES = (*TOKEN_TYPES, PICTURE)

#: The folder of a brand's version that holds the files its picture roles name.
PICTURES = pictures.FOLDER

#: The keys a picture role's group may hold (DEC-025 point 4): no `$type` and no child.
_PICTURE_KEYS = ("$description", "$extensions", "$deprecated")

#: The members of a typography value, each with its type.
TYPOGRAPHY = {
    "fontFamily": "fontFamily",
    "fontSize": "dimension",
    "fontWeight": "fontWeight",
    "letterSpacing": "dimension",
    "lineHeight": "number",
}

#: The kinds of value a value axis may change (DEC-004 point 2): colours and pictures in
#: format 1.
VALUE_AXIS_TYPES = ("color", PICTURE)

#: The axes' kinds.
AXIS_KINDS = ("value", "size")

#: The word a piece names on an axis in place of a list of its modes: every mode its brand
#: gives there (DEC-092 point 2).
ALL = "all"

#: The key of the capability's extension point on a modifier that declares an axis of the
#: brand's own, which gives the axis's kind (DEC-004 points 1 and 2).
KIND = "kind"

_MODIFIER_KEYS = ("contexts", "default", "description", "$extensions")

#: The contrast each level of a pair must reach (WCAG 2.2: 1.4.3 and 1.4.11).
LEVELS = {"text": 4.5, "large-text": 3.0, "marks": 3.0}

#: How a font is measured in format 1 (DEC-004 point 9).
MEASURES = ("file",)

#: The word a brand writes in the capability's extension key on a typography role's token,
#: `true` alone, which says its lines are set tight on purpose (DEC-053 point 4).
TIGHT_LINES = "tight-lines"

#: The call for attention on `tight-lines` in a group's `$extensions`, where it says nothing
#: (DEC-053 point 4).
TIGHT_LINES_REFUSED = "tight-lines-refused"

#: The call for attention on a gradient with no `$value` beside it, which lies in a group's
#: `$extensions`, where it says nothing.
GRADIENT_ALONE = "gradient-alone"

#: The call for attention on a glass with no `$value` beside it, which says nothing there either
#: (DEC-100 point 1).
GLASS_ALONE = "glass-alone"

_ALIAS = re.compile(r"^\{([^{}]+)\}$")
_HASH = re.compile(r"^sha256:[0-9a-f]{64}$")
_TOKEN_KEYS = ("$value", "$type", "$description", "$extensions", "$deprecated")
_GROUP_KEYS = ("$type", "$description", "$extensions", "$deprecated")
_RESOLVER_KEYS = ("version", "name", "description", "sets", "modifiers", "resolutionOrder")

#: The folder of a component library's version that holds its components, one file each.
COMPONENTS = "components"

#: The key of a component's file that declares its component tokens, and the keys of each
#: token's declaration (DEC-035 point 1).
TOKENS = "tokens"
_DECLARATION_KEYS = ("type", "default")

#: The finding on a component token that cannot be read: `tokens` of another shape, a
#: token's name that is no name, a declaration that is not `{type, default}`, or a type
#: no role takes or a picture (DEC-035 points 2, 4 and 9).
TOKEN_SHAPE = "component-token-shape"

#: The keys of the declaration of an order's roles, under the foundations' `roles.yaml` key
#: `ORDER`, a name no colour family takes, each naming a colour role (DEC-032 point 1).
ORDER_KEYS = ("first", "last", "text", "ground")


class TokenError(Exception):
    """Declarations or a brand that cannot be read or resolved; `findings` says why."""

    def __init__(self, findings: Iterable[Finding]) -> None:
        self.findings = tuple(findings)
        super().__init__("; ".join(f.message for f in self.findings))


class UnknownRole(KeyError):
    """A token path the brand gives no value at: no role, or a role it leaves with none."""


class RoleWithoutValue(UnknownRole, UnvaluedRole):
    """A role the scope declares that has no value under the brand: a library's own role, or
    a component token, whose chain of defaults reaches none, which no brand of its chain
    gives one. The engine reads it as `env.UnvaluedRole`: it names the role's library,
    whether that library is a brand, and whether a brand of the chain reaches its roles
    (`Brand.chain_reaches`, DEC-008 points 4 and 9, DEC-044 point 4)."""


@dataclass(frozen=True)
class Axis:
    """An axis: its name, its kind (`value` or `size`), its modes and its default; `own`,
    whether it is a brand's own rather than shared (DEC-004 point 2)."""

    name: str
    kind: str
    modes: tuple[str, ...]
    default: str
    own: bool = False


@dataclass(frozen=True)
class Role:
    """A role, shared or a library's own: its token path, its type, and the role its default
    aliases, if any. A drawing's colour has in its place the value its file gives, `value`
    (DEC-097 point 2)."""

    path: str
    type: str
    default: str | None = None
    value: Mapping[str, Any] | None = None


@dataclass(frozen=True)
class ComponentToken:
    """A component token as its component declares it in its own file (DEC-004 point 7,
    DEC-035 points 1, 2 and 4): its token path, `component.<library>.<component>.<name>`,
    its type, the role its default aliases, the name of the component that declares it,
    and its file as findings name it. A colour a drawing of the component names aliases none:
    `value` is the one in the drawing's file, and `shown` the key path of the image that shows
    the drawing (DEC-097 point 2)."""

    path: str
    type: str
    default: str | None
    component: str
    file: str
    value: Mapping[str, Any] | None = None
    shown: str = ""

    @property
    def name(self) -> str:
        """The name the component gives the token, the last segment of its path."""
        return self.path.rpartition(".")[2]

    @property
    def where(self) -> str:
        """Its declaration's key path in its component's file."""
        return self.shown or f"{TOKENS}.{self.name}"


@dataclass(frozen=True)
class Pair:
    """Two colour roles that must contrast: `text` drawn on `under`, at `level`; `index`, its
    place in its file's `pairs`, from 0."""

    text: str
    under: str
    level: str
    index: int = field(default=0, compare=False)

    @property
    def minimum(self) -> float:
        return LEVELS[self.level]


@dataclass(frozen=True)
class Order:
    """An order's roles as the foundations declare them (DEC-032 point 1): `first`, the end
    an order's first place takes; `last`, the end its last place takes; `text`, the text on
    every step; and `ground`, the shared role of the page's ground, from which the first end
    stands out at least as much as the last (DEC-004 point 8)."""

    first: str
    last: str
    text: str
    ground: str

    @property
    def roles(self) -> tuple[str, str, str]:
        """The roles of an order, its two ends and its text. The ground is the page's."""
        return (self.first, self.last, self.text)


@dataclass(frozen=True)
class GivenPicture:
    """The file a brand gives a picture role in one combination (DEC-025 point 4): its bare
    name, `name`, and the brand version whose `pictures/` holds it, the brand's own or a
    base's, as `<brand>@<version>` and by its folder."""

    name: str
    library: str
    folder: Path

    @property
    def brand(self) -> str:
        """The name of the brand whose version holds the file."""
        return self.library.partition("@")[0]

    @property
    def path(self) -> Path:
        return self.folder / PICTURES / self.name


@dataclass(frozen=True)
class Declarations:
    """A library's declarations, its `roles.yaml`: the foundations' shared roles, axes,
    colour families, shapes, an order's roles and pairs (DEC-004, DEC-032 point 1, DEC-036
    point 1), or a component library's own roles and pairs (DEC-008 point 8).

    - `order`: an order's roles, where the foundations declare them; None in a version
      that declares none, as every version before them, and in a library's own roles.
    - `label`: `<name>@<version>` of the library they lie in, and `file` the file as
      findings name it.
    - `own`: for a library other than the foundations, its name, the group its own roles
      lie under; "" for the foundations, whose roles are shared.
    - `brand`: whether the library is a brand, of which format 1 reads its components'
      tokens alone, and no own role (DEC-044 point 1).
    - `builds_on`: the libraries it builds on, by name.
    - `tokens`: the component tokens its components declare, by token path (DEC-035
      points 1 and 2), the foundations' components among them.
    - `findings`: what is wrong in a library's own roles, or in its components' tokens,
      that leaves the rest usable. The foundations' declarations hold only a shape that
      is no closed outline within its square, and the findings of their components'
      tokens: anything else wrong in their `roles.yaml` refuses them.
    """

    roles: dict[str, Role]
    axes: dict[str, Axis]
    families: dict[str, dict[str, str]]
    pairs: tuple[Pair, ...]
    shapes: dict[str, Outline] = field(default_factory=dict)
    order: Order | None = None
    label: str = ""
    file: str = ""
    own: str = ""
    brand: bool = False
    builds_on: tuple[str, ...] = ()
    tokens: dict[str, ComponentToken] = field(default_factory=dict)
    findings: tuple[Finding, ...] = ()

    @property
    def top_groups(self) -> tuple[str, ...]:
        """The first segments of the shared roles, which no library takes as its name."""
        return tuple(sorted({path.split(".")[0] for path in self.roles}))

    @property
    def major(self) -> int | None:
        """The major of the version they lie in, as `label` gives it, or None."""
        major = self.label.partition("@")[2].partition(".")[0]
        return int(major) if major.isdigit() else None


# --- the foundations' declarations --------------------------------------------------------------


def read_declarations(path: Path, *, library: str = "", shown: str = "") -> Declarations:
    """The foundations' declarations in the `roles.yaml` at `path`. `library` is
    `<name>@<version>` of the library they lie in, and `shown` the file's path as findings
    name it. Raises TokenError. A shape that is no closed outline within its square is a
    finding they hold, which refuses nothing, since the shape still draws (DEC-036 point
    8)."""
    file = shown or path.as_posix()
    problems = _Problems(file, library)
    try:
        data = read_bound(path, "roles")
    except (ReadError, FileError) as exc:
        raise TokenError([problems.finding("roles-unreadable", str(exc))]) from exc
    roles = _read_roles(data.get("roles"), problems)
    axes = _read_axes(data.get("axes", {}), problems)
    families = _read_families(data.get("families", {}), roles, problems)
    shapes = _read_shapes(data.get("shapes", {}), problems)
    order = _read_order(data.get(ORDER), roles, families, problems)
    pairs = _read_pairs(data.get("pairs", []), roles, problems)
    if problems.found:
        raise TokenError(problems.found)
    unclosed = tuple(
        replace(
            problems.finding(SIGN_OUTLINE, f"the shape `{name}` {fault}", f"shapes.{name}"),
            fix=CLOSE_IT,
        )
        for name, shape in shapes.items()
        if (fault := shape.fault()) is not None
    )
    return Declarations(
        roles=roles,
        axes=axes,
        families=families,
        pairs=pairs,
        shapes=shapes,
        order=order,
        label=library,
        file=file,
        findings=unclosed,
    )


#: What a library other than the foundations does not declare, with what it is for.
_FOUNDATIONS_ONLY = {
    "axes": "the shared axes",
    "families": "the colour families",
    "shapes": "the shapes",
    ORDER: "an order's ends and its text",
}


def read_own_roles(
    path: Path,
    *,
    name: str,
    library: str = "",
    shown: str = "",
    builds_on: Iterable[str] = (),
    place: places.Place | None = None,
) -> Declarations:
    """The own roles and pairs of the component library `name`, in the `roles.yaml` at
    `path` (DEC-004 point 7, DEC-008 point 8): each role under the group of its name, none
    under the group of component tokens, and each pair naming one of them. It declares no
    axes, no colour families and no shapes: the foundations' alone are. `library` and `shown` are as
    for `read_declarations`, `builds_on` names the libraries it builds on, and `place` is
    the library's place, by which a message names it too (DEC-084 point 4).

    Never raises: what is wrong is kept as the declarations' `findings`, and a role or a
    pair that cannot be read is left out. A default is kept as its alias says; whether it
    holds the `Scope` judges, with the libraries the role may reach."""
    file = shown or path.as_posix()
    problems = _Problems(file, library)
    roles: dict[str, Role] = {}
    pairs: tuple[Pair, ...] = ()
    try:
        data = read_bound(path, "roles")
    except (ReadError, FileError) as exc:
        problems.add("roles-unreadable", str(exc))
    else:
        for key, what in _FOUNDATIONS_ONLY.items():
            if data.get(key):
                problems.add(
                    "roles-declaration",
                    f"`{key}` lies in the `roles.yaml` of {places.said(name, place)}, and only "
                    f"the foundations declare {what}: another library declares its own roles "
                    f"and their pairs alone, so the capability does not read it",
                    key,
                )
        roles = _read_roles(data.get("roles"), problems, own=name)
        pairs = _read_pairs(data.get("pairs", []), roles, problems, own=name)
    return Declarations(
        roles=roles,
        axes={},
        families={},
        pairs=pairs,
        label=library,
        file=file,
        own=name,
        builds_on=tuple(builds_on),
        findings=tuple(problems.found),
    )


def read_component_tokens(
    folder: Path, *, name: str, library: str = "", root: Path | None = None
) -> tuple[dict[str, ComponentToken], tuple[Finding, ...]]:
    """The component tokens each component of the version of the library `name` at
    `folder` declares under `tokens` in its own file, by token path, each at
    `component.<name>.<component>.<token>`, with what is wrong in them (DEC-035 points 1, 2
    and 4). `library` is `<name>@<version>`, and findings name files relative to `root`
    when given.

    Never raises: a token whose name is not a name, whose declaration is not `{type,
    default}`, whose type no role takes or is a picture, or that carries no default or one
    that is no alias, is left out, its finding kept. Whether its default holds the `Scope`
    judges. A component's file that cannot be read adds nothing: the engine reports it
    where it reads the component."""
    found: dict[str, ComponentToken] = {}
    problems: list[Finding] = []
    for path in sorted((folder / COMPONENTS).glob("*.yaml")):
        component = path.stem
        try:
            data = read_yaml(path)
        except ReadError:
            continue
        if not is_name(component) or not isinstance(data, Mapping) or TOKENS not in data:
            continue
        file = path.relative_to(root).as_posix() if root is not None else path.as_posix()
        said = _Problems(file, library)
        declared = data[TOKENS]
        if not isinstance(declared, Mapping):
            said.add(
                TOKEN_SHAPE,
                f"`{name}/{component}`: `{TOKENS}` is not a mapping of each token's name to its "
                f"declaration, `{{type, default}}`",
                TOKENS,
            )
        for token, decl in (declared if isinstance(declared, Mapping) else {}).items():
            token_path = f"{COMPONENT}.{name}.{component}.{token}"
            where = f"{TOKENS}.{token}"
            what = f"`{name}/{component}`: the token {quoted(token)}"
            if not is_name(token):
                said.add(
                    TOKEN_SHAPE,
                    f"{what} is not a name of lower-case words joined by hyphens: one name "
                    f"follows the component's in a token's path",
                    where,
                )
            elif not isinstance(decl, Mapping) or not set(decl) <= set(_DECLARATION_KEYS):
                said.add(TOKEN_SHAPE, f"{what} is not declared as `{{type, default}}`", where)
            elif decl.get("type") in UNOWED:
                said.add(
                    TOKEN_SHAPE,
                    f"{what} is of the type `{decl['type']}`, which no component token takes: only "
                    f"the foundations declare a {decl['type']} role",
                    where,
                )
            elif decl.get("type") not in TYPES:
                said.add(TOKEN_SHAPE, f"{what} names no type of {', '.join(TYPES)}", where)
            elif "default" not in decl:
                said.add(
                    "role-default",
                    f"{what} carries no default, and a component token always carries one, an "
                    f"alias to a role",
                    where,
                )
            else:
                alias = _alias_of(decl["default"])
                if alias is None:
                    said.add(
                        "role-default", f"{what} has a default that is no alias `{{role}}`", where
                    )
                else:
                    found[token_path] = ComponentToken(
                        token_path, decl["type"], alias, component, file
                    )
        problems.extend(said.found)
    return found, tuple(problems)


def _alias_of(value: Any) -> str | None:
    """The token path an alias `{a.b}` names; None where `value` is no alias."""
    match = _ALIAS.match(value) if isinstance(value, str) else None
    return match.group(1) if match is not None else None


def _read_roles(raw: Any, problems: _Problems, own: str = "") -> dict[str, Role]:
    """The roles `raw` maps; `own` names the library whose own roles they are, or is ""
    for the shared roles."""
    if not isinstance(raw, Mapping) or not raw:
        problems.add("roles-shape", "`roles` is not a mapping of token paths to roles", "roles")
        return {}
    roles: dict[str, Role] = {}
    for path, spec in raw.items():
        where = f"roles.{path}"
        if not is_token_path(path):
            problems.add("role-name", f"`{path}` is not a token path of lower-case words", where)
            continue
        if path.split(".")[0] == COMPONENT:
            problems.add(
                "role-name",
                f"`{path}` lies under `{COMPONENT}`, the group of component tokens",
                where,
            )
            continue
        if not own and path.split(".")[0] == PRIVATE:
            problems.add(
                "role-name",
                f"`{path}` lies under `{PRIVATE}`, the group of the private tokens a code "
                f"writer carries out, which no shared role takes",
                where,
            )
            continue
        if own and not path.startswith(f"{own}."):
            problems.add(
                "role-name",
                f"`{path}` lies outside `{own}`, the group of the library's own roles",
                where,
            )
            continue
        if not isinstance(spec, Mapping) or spec.get("type") not in ROLE_TYPES:
            problems.add(
                "role-type", f"the role `{path}` names no type of {', '.join(ROLE_TYPES)}", where
            )
            continue
        if own and spec["type"] in UNOWED:
            problems.add(
                _ROLE_ELSEWHERE[spec["type"]],
                f"the role `{path}` is of the type `{spec['type']}`, and only the foundations "
                f"declare a {spec['type']} role, so the capability does not read it",
                where,
            )
            continue
        default = spec.get("default")
        if default is not None and spec["type"] in UNOWED:
            problems.add(
                "role-default",
                f"the {spec['type']} role `{path}` carries a default, and a {spec['type']} role "
                f"carries none, since no brand owes it a value",
                where,
            )
            continue
        target = None
        if default is not None:
            match = _ALIAS.match(default) if isinstance(default, str) else None
            if match is None:
                problems.add(
                    "role-default", f"the default of `{path}` is not an alias `{{role}}`", where
                )
                continue
            target = match.group(1)
        roles[path] = Role(path=path, type=spec["type"], default=target)
    for role in roles.values():
        if role.default is None or own:
            continue  # an own role's default is the scope's to judge (`Scope`)
        aliased = roles.get(role.default)
        if aliased is None or aliased.default is not None or aliased.type != role.type:
            problems.add(
                "role-default",
                f"the default of `{role.path}` must alias a role of type `{role.type}` that has "
                f"no default itself, not `{role.default}`",
                f"roles.{role.path}",
            )
    for path in roles:
        for other in roles:
            if other.startswith(f"{path}."):
                problems.add(
                    "role-name", f"the role `{path}` is also a group of `{other}`", f"roles.{path}"
                )
                break
    return roles


def _read_axes(raw: Any, problems: _Problems) -> dict[str, Axis]:
    if not isinstance(raw, Mapping):
        problems.add("axes-shape", "`axes` is not a mapping of axes", "axes")
        return {}
    axes: dict[str, Axis] = {}
    for name, spec in raw.items():
        where = f"axes.{name}"
        if not is_name(name) or not isinstance(spec, Mapping):
            problems.add(
                "axis-shape",
                f"the axis `{name}` is not a name with its kind, modes and default",
                where,
            )
            continue
        if starts_with_own(name):
            problems.add(
                "axis-shape",
                f"the axis `{name}` starts with the word `{OWN}`, which only an axis of a brand's "
                f"own does: rename the shared axis",
                where,
            )
            continue
        modes = spec.get("modes")
        kind, default = spec.get("kind"), spec.get("default")
        if kind not in AXIS_KINDS:
            problems.add(
                "axis-shape", f"the axis `{name}` has no kind of {', '.join(AXIS_KINDS)}", where
            )
            continue
        if (
            not isinstance(modes, list)
            or len(modes) < 2
            or len(set(modes)) != len(modes)
            or not all(is_name(mode) for mode in modes)
        ):
            problems.add(
                "axis-shape", f"the axis `{name}` does not name two or more modes, each once", where
            )
            continue
        if default not in modes:
            problems.add(
                "axis-shape", f"the default of the axis `{name}` is not one of its modes", where
            )
            continue
        axes[name] = Axis(name=name, kind=kind, modes=tuple(modes), default=default)
    return axes


def _read_families(
    raw: Any, roles: Mapping[str, Role], problems: _Problems
) -> dict[str, dict[str, str]]:
    if not isinstance(raw, Mapping):
        problems.add("families-shape", "`families` is not a mapping of colour families", "families")
        return {}
    families: dict[str, dict[str, str]] = {}
    for name, members in raw.items():
        where = f"families.{name}"
        if not is_name(name) or not isinstance(members, Mapping) or not members:
            problems.add(
                "family-shape", f"the family `{name}` is not a name with its members", where
            )
            continue
        if name == ORDER:
            problems.add(
                "family-shape",
                f"the family `{name}` takes the name of an order's roles, which no family takes",
                where,
            )
            continue
        for member, role in members.items():
            if not is_name(member) or roles.get(role) is None or roles[role].type != "color":
                problems.add(
                    "family-shape",
                    f"the member `{member}` of the family `{name}` names no colour role",
                    f"{where}.{member}",
                )
        families[name] = dict(members)
    return families


def _read_shapes(raw: Any, problems: _Problems) -> dict[str, Outline]:
    """The shapes `raw` declares, each an outline by its name (DEC-036 point 1)."""
    if not isinstance(raw, Mapping):
        problems.add("shapes-shape", "`shapes` is not a mapping of shapes", "shapes")
        return {}
    shapes: dict[str, Outline] = {}
    for name, spec in raw.items():
        where = f"shapes.{name}"
        if not is_name(name):
            problems.add(
                "shape-shape",
                f"`{name}` is not a shape's name of lower-case words joined by hyphens",
                where,
            )
            continue
        outline = read_outline(spec)
        if isinstance(outline, str):
            problems.add("shape-shape", f"the shape `{name}` {outline}", where)
            continue
        shapes[name] = outline
    return shapes


def _read_order(
    raw: Any,
    roles: Mapping[str, Role],
    families: Mapping[str, Mapping[str, str]],
    problems: _Problems,
) -> Order | None:
    """An order's roles as `raw` declares them (DEC-032 point 1), or None where it declares
    none: four different colour roles, `first`, `last`, `text` and `ground`, of which the
    order's own three lie in no colour family."""
    if raw is None:
        return None
    if not isinstance(raw, Mapping) or set(raw) != set(ORDER_KEYS):
        keys = ", ".join(f"`{key}`" for key in ORDER_KEYS)
        problems.add(
            "order-shape", f"`{ORDER}` is not a mapping of {keys}, each to a colour role", ORDER
        )
        return None
    named = tuple(raw[key] for key in ORDER_KEYS)
    stray = [
        key
        for key, role in zip(ORDER_KEYS, named, strict=True)
        if not isinstance(role, str) or role not in roles or roles[role].type != "color"
    ]
    for key in stray:
        problems.add("order-shape", f"`{ORDER}.{key}` names no colour role", f"{ORDER}.{key}")
    if stray:
        return None
    if len(set(named)) != len(named):
        problems.add(
            "order-shape",
            f"`{ORDER}` names one role twice: an order's two ends, its text and the page's "
            f"ground are four roles",
            ORDER,
        )
        return None
    order = Order(*named)
    for family, members in families.items():
        for member, role in members.items():
            if role in order.roles:
                problems.add(
                    "order-shape",
                    f"the member `{member}` of the family `{family}` is `{role}`, a role of an "
                    f"order, which no family holds",
                    f"families.{family}.{member}",
                )
    return order


def _read_pairs(
    raw: Any, roles: Mapping[str, Role], problems: _Problems, own: str = ""
) -> tuple[Pair, ...]:
    """The pairs `raw` lists. Of the shared roles, each names two colour roles; of a
    library's own (`own`), each names one of its own roles, and whether the other is a
    colour role it may reach the `Scope` judges."""
    if not isinstance(raw, list):
        problems.add("pairs-shape", "`pairs` is not a list of pairs", "pairs")
        return ()
    pairs = []
    for index, spec in enumerate(raw):
        where = f"pairs.{index}"
        if not isinstance(spec, Mapping) or spec.get("level") not in LEVELS:
            problems.add("pair-shape", f"pair {index} names no level of {', '.join(LEVELS)}", where)
            continue
        text, under = spec.get("text"), spec.get("under")
        token = next(
            (r for r in (text, under) if isinstance(r, str) and r.split(".")[0] == COMPONENT),
            None,
        )
        if own and token is not None:
            problems.add(
                "pair-shape",
                f"pair {index} names `{token}`, a component token: no pair names one",
                where,
            )
            continue
        named = [r for r in (text, under) if r in roles] if own else [text, under]
        if own and is_token_path(text) and is_token_path(under) and not named:
            problems.add("pair-shape", f"pair {index} names none of the library's own roles", where)
            continue
        if not (is_token_path(text) and is_token_path(under)) or any(
            roles.get(r) is None or roles[r].type != "color" for r in named
        ):
            problems.add("pair-shape", f"pair {index} does not name two colour roles", where)
            continue
        pairs.append(Pair(text=text, under=under, level=spec["level"], index=index))
    return tuple(pairs)


# --- a scope: the roles one resolution reads ----------------------------------------------------


class Scope:
    """The roles one resolution reads (DEC-008 point 1): the foundations' shared roles, and
    the own roles of each component library resolved with them, and the component tokens
    of its components and of each brand's own, one version of each, as their declarations
    give them. A role's type reads from it with no brand.

    - `foundations`: the foundations' declarations; `axes`, `families`, `shapes` and
      `top_groups` are theirs.
    - `libraries`: each component library's declarations of its own roles and of its
      components' tokens, by its name, a library that declares neither among them, so a
      brand names it (DEC-009 point 3). The foundations' lie among them where the scope
      holds their version, with their components' tokens and no role, since their roles
      are shared (DEC-035 points 1 and 7). So does each brand's, marked `brand`, with its
      own components' tokens and no role, since format 1 reads no brand's own roles
      (DEC-044 point 1).
    - `roles`: every role, by its token path, each component token among them; `owner`,
      the library whose own role or component token each is, or "" for a shared role.
    - `tokens`: each component token, by its token path (DEC-035 points 1 and 2). It is
      resolved as a library's own role is (DEC-035 point 4), so the rest of the scope
      reads it as one, but for the release's comparison and the reading of its library's
      roles, which tell the two apart.
    - `defaults`: the default of each own role and component token that holds (DEC-008
      point 3, DEC-035 point 4): an alias to a role its library may reach, its own or one
      of a library it builds on, the shared roles included where it builds on the
      foundations, of its type, never a component token, in no loop. A default that does
      not hold is its library's finding, and gives the role no value.
    - `pairs`: the foundations' pairs, then each library's that names colour roles it may
      reach.
    - `placed`: the place each library lies at, by its name, by which a message names it too
      (`said`, DEC-084 point 4); a library it gives none of is named by its name alone.

    Its findings (`findings_of`) are each library's: those its files hold, then those its
    defaults and pairs show here. Each names the library's version."""

    def __init__(
        self,
        foundations: Declarations,
        libraries: Iterable[Declarations] = (),
        *,
        placed: Mapping[str, places.Place] | None = None,
    ) -> None:
        self.foundations = foundations
        self.placed = dict(placed or {})
        self.libraries = {declared.own: declared for declared in libraries if declared.own}
        if foundations.label:
            self.libraries[FOUNDATIONS] = replace(
                foundations, roles={}, axes={}, families={}, pairs=(), shapes={}
            )
        self.roles: dict[str, Role] = dict(foundations.roles)
        self.owner: dict[str, str] = dict.fromkeys(foundations.roles, "")
        self.tokens: dict[str, ComponentToken] = {}
        for name, declared in sorted(self.libraries.items()):
            for path, role in declared.roles.items():
                if path not in self.roles:
                    self.roles[path] = role
                    self.owner[path] = name
            for path, token in declared.tokens.items():
                if path not in self.roles:
                    self.roles[path] = Role(path, token.type, token.default, token.value)
                    self.owner[path] = name
                    self.tokens[path] = token
        self.defaults: dict[str, str] = {}
        self._found: dict[str, list[Finding]] = {
            name: list(declared.findings) for name, declared in self.libraries.items()
        }
        for name in sorted(self.libraries):
            self._check_defaults(name)
        self._check_loops()
        library_pairs: list[Pair] = []
        for name in sorted(self.libraries):
            library_pairs.extend(self._check_pairs(name))
            self._state_ends(name)
        self.pairs: tuple[Pair, ...] = (*foundations.pairs, *library_pairs)

    @property
    def axes(self) -> dict[str, Axis]:
        return self.foundations.axes

    @property
    def families(self) -> dict[str, dict[str, str]]:
        return self.foundations.families

    @property
    def shapes(self) -> dict[str, Outline]:
        return self.foundations.shapes

    @property
    def order(self) -> Order | None:
        return self.foundations.order

    @property
    def top_groups(self) -> tuple[str, ...]:
        return self.foundations.top_groups

    def type_of(self, token_path: str) -> str:
        """The type of the role at `token_path`, shared or a library's own. Raises
        UnknownRole for a path no declaration of the scope holds."""
        if token_path not in self.roles:
            raise UnknownRole(token_path)
        return self.roles[token_path].type

    def default_of(self, token_path: str) -> str | None:
        """The role the default of the role at `token_path` aliases: a shared role's as the
        foundations declare it, an own role's where it holds; None for none."""
        if self.owner.get(token_path):
            return self.defaults.get(token_path)
        role = self.roles.get(token_path)
        return role.default if role is not None else None

    def written_default(self, token_path: str) -> Any:
        """The default of the role at `token_path` as a token's file writes one: the alias of
        `default_of`, or a drawing's colour as its value (DEC-097 point 2); None for none."""
        default = self.default_of(token_path)
        if default is not None:
            return f"{{{default}}}"
        role = self.roles.get(token_path)
        return role.value if role is not None else None

    def said(self, name: str, version: object = None) -> str:
        """The library `name`, or its version `version`, as a message names it: by its name
        and its place, where the scope gives one (`places.said`, DEC-084 point 4)."""
        label = name if version is None else f"{name}@{version}"
        return places.said(label, self.placed.get(name))

    def said_label(self, label: str) -> str:
        """The version `label`, `<name>@<version>`, as a message names it (`said`)."""
        name, _, version = label.partition("@")
        return self.said(name, version or None)

    def findings_of(self, name: str) -> list[Finding]:
        """The findings of the library `name`'s own roles in this scope."""
        return list(self._found.get(name, []))

    @property
    def findings(self) -> list[Finding]:
        """The findings of every library's own roles in this scope, by the libraries'
        names."""
        return [finding for name in sorted(self._found) for finding in self._found[name]]

    def reach(self, name: str) -> set[str]:
        """The roles the library `name` may alias or pair with: its own, the shared roles
        for the foundations, and those of each library it builds on that the scope holds,
        the shared roles where it builds on the foundations (DEC-008 point 3)."""
        declared = self.libraries[name]
        reached = set(self.foundations.roles if name == FOUNDATIONS else declared.roles)
        for other in declared.builds_on:
            if other == FOUNDATIONS:
                reached.update(self.foundations.roles)
            elif other in self.libraries:
                reached.update(self.libraries[other].roles)
        return reached

    def _add(
        self, name: str, code: str, message: str, where: str, level: str = FAILS, file: str = ""
    ) -> None:
        """A finding of the library `name`, in `file`, or else in its `roles.yaml`."""
        declared = self.libraries[name]
        self._found[name].append(
            Finding(
                code,
                level,
                message,
                file=file or declared.file,
                where=where,
                library=declared.label,
            )
        )

    def _declared(self, name: str) -> list[tuple[str, Role, str, str]]:
        """Each own role of the library `name`, then each component token of its components
        the scope holds, in path order, with the file and the key path its declaration lies
        at: its `roles.yaml`, or its component's file (DEC-035 point 1)."""
        declared = self.libraries[name]
        own = [
            (path, role, declared.file, f"roles.{path}")
            for path, role in sorted(declared.roles.items())
        ]
        return own + [
            (path, self.roles[path], token.file, token.where)
            for path, token in sorted(declared.tokens.items())
            if self.tokens.get(path) is token
        ]

    def _check_defaults(self, name: str) -> None:
        """Each default of the library's own roles and of its components' tokens, against
        the roles it may reach (DEC-008 point 3, DEC-035 point 4). None aliases a role of
        an order (DEC-032 point 6)."""
        reach = self.reach(name)
        ordered = self.order.roles if self.order is not None else ()
        for path, role, file, where in self._declared(name):
            target = role.default
            if target is None:
                continue
            if target == COMPONENT or target.startswith(f"{COMPONENT}."):
                self._add(
                    name,
                    "role-default",
                    f"the default of `{path}` aliases `{target}`, a component token: a role "
                    f"defaults to a role, never to the token of one part",
                    where,
                    file=file,
                )
            elif target in ordered:
                self._add(
                    name,
                    "role-default",
                    f"the default of `{path}` aliases `{target}`, a role of an order: a brand "
                    f"tunes an order's colours for its steps alone, so no default aliases one",
                    where,
                    file=file,
                )
            elif target in reach and self.roles[target].type != role.type:
                self._add(
                    name,
                    "role-default",
                    f"the default of `{path}` aliases `{target}`, of type "
                    f"`{self.roles[target].type}`, not `{role.type}`",
                    where,
                    file=file,
                )
            elif target in reach:
                self.defaults[path] = target
            elif target in self.roles:
                holder = self.owner[target] or FOUNDATIONS
                self._add(
                    name,
                    "role-default",
                    f"the default of `{path}` aliases `{target}`, a role of "
                    f"{self.said(holder)}, which {self.said(name)} does not build on",
                    where,
                    file=file,
                )
            else:
                self._add(
                    name,
                    "default-dangling",
                    f"the default of `{path}` aliases `{target}`, which neither "
                    f"{self.said(name)} nor a library it builds on declares",
                    where,
                    file=file,
                )

    def _check_loops(self) -> None:
        """Each loop of defaults, at each own role in it; its defaults then give no value."""
        looped: set[str] = set()
        for start in sorted(self.defaults):
            chain = [start]
            current = start
            while current in self.defaults and current not in looped:
                current = self.defaults[current]
                if current in chain:
                    loop = chain[chain.index(current) :]
                    shown = " → ".join((*loop, current))
                    for path in loop:
                        looped.add(path)
                        self._add(
                            self.owner[path],
                            "default-loop",
                            f"the defaults make a loop: {shown}",
                            f"roles.{path}",
                        )
                    break
                chain.append(current)
        for path in looped:
            del self.defaults[path]

    def _check_pairs(self, name: str) -> list[Pair]:
        """The library's pairs that name colour roles it may reach; each one, at its
        defaults, rests on a pair the foundations, the library or a library it builds on
        declares, in either order, at a level that needs as much contrast or more (DEC-008
        point 6). A pair with an own role that has no default is judged only at the brands
        that give that role a value."""
        declared = self.libraries[name]
        reach = self.reach(name)
        declaring = [self.foundations, declared] + [
            self.libraries[other] for other in declared.builds_on if other in self.libraries
        ]
        rests = [pair for each in declaring for pair in each.pairs]
        kept = []
        for pair in declared.pairs:
            where = f"pairs.{pair.index}"
            stray = next(
                (
                    r
                    for r in (pair.text, pair.under)
                    if r not in reach or self.roles[r].type != "color"
                ),
                None,
            )
            if stray is not None:
                self._add(
                    name,
                    "pair-shape",
                    f"pair {pair.index} names `{stray}`, which is no colour role of "
                    f"{self.said(name)} or of a library it builds on",
                    where,
                )
                continue
            kept.append(pair)
            own = [r for r in (pair.text, pair.under) if self.owner.get(r) == name]
            if any(r not in self.defaults for r in own):
                continue
            text, under = (
                self.defaults.get(r, r) if r in own else r for r in (pair.text, pair.under)
            )
            if not any(
                {rest.text, rest.under} == {text, under} and rest.minimum >= pair.minimum
                for rest in rests
            ):
                self._add(
                    name,
                    "pair-defaults",
                    f"pair {pair.index}, `{pair.text}` on `{pair.under}`, falls at its defaults "
                    f"on `{text}` on `{under}`, which neither the foundations, "
                    f"{self.said(name)} nor a library it builds on declares as a pair at a "
                    f"level as strict as `{pair.level}`",
                    where,
                )
        return kept

    def _state_ends(self, name: str) -> None:
        """A fact for each own role, and each component token, whose chain of defaults ends
        at no shared role, so only a brand that gives a value along it draws it (DEC-008
        point 9, DEC-035 point 9). One whose own default does not hold has its failing
        finding instead, and a drawing's colour draws under every brand at its file's value."""
        for path, role, file, where in self._declared(name):
            if role.value is not None or (role.default is not None and path not in self.defaults):
                continue
            end, seen = path, {path}
            while end in self.defaults and self.defaults[end] not in seen:
                end = self.defaults[end]
                seen.add(end)
            if self.owner.get(end) == "":
                continue
            said = (
                f"`{path}` has no default"
                if end == path
                else f"the chain of defaults of `{path}` ends at `{end}`, which has none that holds"
            )
            self._add(
                name,
                "role-brand-only",
                f"{said}, so it ends at no shared role: only a brand that gives it a value "
                f"draws it",
                where,
                level=FACT,
                file=file,
            )


def read_scope(
    folders: Mapping[str, Path],
    *,
    root: Path | None = None,
    placed: Mapping[str, places.Place] | None = None,
) -> Scope:
    """The scope of the library versions whose folders `folders` gives, by name: the
    foundations' declarations and the component tokens their components declare, and each
    other library of kind `components`, with the own roles its `roles.yaml` declares
    (DEC-008 point 8) and the component tokens its components declare (DEC-035 point 1). A
    library that declares neither lies in the scope all the same, with none, since a brand
    that names it draws its tops (DEC-009 point 3). Each brand lies in it with the
    component tokens its own components declare, its drawings among them, and no own role,
    which format 1 does not read (DEC-044 point 1). A library whose `library.yaml` cannot
    be read adds nothing, its own check reporting it. Where `folders` holds no foundations,
    as for a library that builds on none, the scope holds no shared role. Findings name
    files relative to `root` when given, and a library by its place too where `placed`
    gives one, by its name. Raises TokenError for the foundations' declarations."""

    def shown(path: Path) -> str:
        return path.relative_to(root).as_posix() if root is not None else path.as_posix()

    foundations = Declarations(roles={}, axes={}, families={}, pairs=())
    if FOUNDATIONS in folders:
        roles = folders[FOUNDATIONS] / "roles.yaml"
        label = f"{FOUNDATIONS}@{roles.parent.name}"
        foundations = read_declarations(roles, library=label, shown=shown(roles))
        tokens, problems = _tokens_and_colours(
            folders[FOUNDATIONS], name=FOUNDATIONS, library=label, root=root
        )
        foundations = replace(
            foundations, tokens=tokens, findings=(*foundations.findings, *problems)
        )
    own = []
    for name, folder in sorted(folders.items()):
        if name == FOUNDATIONS:
            continue
        try:
            library = read_library(folder)
        except LibraryError:
            continue
        if library.kind not in ("components", "brand"):
            continue
        builds_on = [need.name for need in library.builds_on]
        tokens, problems = _tokens_and_colours(
            folder, name=library.name, library=library.label, root=root
        )
        path = folder / "roles.yaml"
        if library.kind == "components" and path.is_file():
            declared = read_own_roles(
                path,
                name=library.name,
                library=library.label,
                shown=shown(path),
                builds_on=builds_on,
                place=(placed or {}).get(library.name),
            )
        else:
            declared = Declarations(
                roles={},
                axes={},
                families={},
                pairs=(),
                label=library.label,
                own=library.name,
                brand=library.kind == "brand",
                builds_on=tuple(builds_on),
            )
        own.append(replace(declared, tokens=tokens, findings=(*declared.findings, *problems)))
    return Scope(foundations, own, placed=placed)


def _tokens_and_colours(
    folder: Path, *, name: str, library: str, root: Path | None
) -> tuple[dict[str, ComponentToken], tuple[Finding, ...]]:
    """The component tokens of a library's version: those its components declare, and each
    colour their drawings name (DEC-035 point 1, DEC-097 point 2)."""
    tokens, problems = read_component_tokens(folder, name=name, library=library, root=root)
    colours, faults = component_drawings.colours(folder, name=name, library=library, root=root)
    for each in colours:
        path = component_drawings.token_path(name, each.component, each.name)
        tokens[path] = ComponentToken(
            path, "color", None, each.component, each.file, each.value, each.where
        )
    return tokens, (*problems, *faults)


# --- a brand ------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Token:
    """A token as one file writes it: its type, given or passed down by its group in that
    file, its value, its extensions and the file; the library whose file holds it
    (`owner`, its label, or "" for a shared role's default), and how findings name that
    library's version folder (`prefix`)."""

    path: str
    type: str | None
    value: Any
    extensions: Mapping[str, Any]
    file: str
    owner: str = ""
    prefix: str = ""
    description: Any = None
    deprecated: Any = None
    #: The gradients it holds beside its plain colour, by their key (DEC-095 point 1).
    gradients: Mapping[str, gradients.Written] = field(default_factory=dict)
    #: The glass it holds beside its plain colour, as written; None for none (DEC-100 point 1).
    glass: Any = None

    @property
    def shown(self) -> str:
        """The token's file, as findings name it."""
        return f"{self.prefix}{self.file}"


@dataclass(frozen=True)
class GivenToken:
    """A token as one of a brand's token files gives it, before any merge: its path, its
    type, given or passed down by its group in that file, or None, its value as written, an
    alias kept, and its `$description` and `$deprecated`, each None where it has none."""

    path: str
    type: str | None
    value: Any
    description: Any = None
    deprecated: Any = None


@dataclass(frozen=True)
class Sources:
    """A brand version's own layers, as its Resolver document gives them (DEC-004 point 1):
    its resolution order, each entry `("sets" | "modifiers", <name>)`; each set's token
    files; each modifier's token files by the mode of each context it gives; and the tokens
    of each token file, by path. A picture role's value is no token here."""

    order: tuple[tuple[str, str], ...]
    sets: Mapping[str, tuple[str, ...]]
    modifiers: Mapping[str, Mapping[str, tuple[str, ...]]]
    files: Mapping[str, Mapping[str, GivenToken]]


@dataclass(frozen=True)
class _View:
    """The tokens of one combination before aliases are resolved (DEC-004 point 6, DEC-008
    point 1): the token that gives each role its value, whichever library of the chain
    writes it or the role's default; `merged`, the same before each own role's default that
    reaches no value is left out; each library's private tokens, by its label; the
    libraries whose roles each brand of the chain reaches, by its label (`Brand.reached`);
    and the tokens of the brands along each brand's chain that its base does not export, by
    its label, which no alias of that brand's reaches (DEC-044 point 2)."""

    roles: dict[str, _Token]
    merged: dict[str, _Token]
    private: dict[str, dict[str, _Token]]
    reaches: dict[str, frozenset[str]]
    unexported: dict[str, frozenset[str]]


@dataclass(frozen=True)
class _Resolved:
    """A token resolved: its type, its value and, of a colour, the gradients beside its plain
    colour, by their key, its own and those its aliases lead to (DEC-095 point 1), and the glass,
    found alike (DEC-100 point 2)."""

    type: str
    value: Any
    gradients: Mapping[str, gradients.Gradient] = field(default_factory=dict)
    glass: glass.Glass | None = None

    @property
    def colour(self) -> gradients.Colour:
        """A colour's value with its gradients beside it (`gradients`)."""
        return gradients.beside(self.value, self.gradients)


@dataclass(frozen=True)
class StepGiven:
    """Where a typography role's line height comes from in one combination (DEC-053,
    Context): the role's token, the one that gives it its value, or the one its default
    leads to, with the version whose file holds it (`token_version`) and whether it carries
    `tight-lines` (`word`); and the file, as findings name it, and the field, in words, that
    hold the number its line height takes, with the version whose file that is (`version`),
    reached from the role's token through each alias its value or its `lineHeight` takes."""

    token_version: str
    word: bool
    file: str
    field: str
    version: str


@dataclass(frozen=True)
class GivenIn:
    """A token a role's value rests on in one combination: its path, and the brand version
    whose files give it there (`version`, its label)."""

    version: str
    path: str


class _Problem(Exception):
    """A token that cannot be resolved; `shown` is its file as findings name it."""

    def __init__(self, code: str, message: str, shown: str, where: str) -> None:
        super().__init__(message)
        self.code, self.message, self.shown, self.where = code, message, shown, where


class Brand:
    """One brand version, read and checked against the roles of a scope (`Scope`), over its
    base when it builds on one.

    - `name`, `version`, `label` (`<name>@<version>`): as its `library.yaml` gives them.
    - `scope`: the roles it is resolved against.
    - `axes`: the axes it has, each a key's axis: every shared value axis, whole, whether
      it varies it or not, each shared size axis it or its base gives, with the modes
      given (DEC-021 point 2), and each axis of its own or its base's, whole (DEC-004 point
      2). They are the axes and modes it exports (DEC-004 point 5).
    - `named`: the component libraries of the scope it names among those it builds on, by
      the major their version fits, whose roles it reaches (DEC-008 point 4) and whose tops
      it draws (DEC-009 point 3). No brand is among them (`_named`).
    - `reached`: the libraries whose roles it reaches: those it names, itself and each
      brand along its chain (`along`), its base first (DEC-008 point 4, DEC-044 points 1
      and 2).
    - `roles`: the token paths it exports, in path order: the shared roles, each shared
      picture role and shadow role only where it or its base gives it a value (DEC-025 point
      4, DEC-098 point 2), and each
      role of a library it reaches that it or its base gives a value, its own components'
      tokens among them (DEC-008 point 5, DEC-044 point 1).
    - `valued`: every role with a value in every combination, in path order: its exports,
      and each other role of the scope's libraries, at its default. A picture role is none
      of them, since no brand owes one (DEC-025 point 4), nor is a shadow role (DEC-098 point 2).
    - `pictured`: each picture role it or its base gives a file in some combination, in
      path order (`given`). The document of values holds these beside `valued` (DEC-005
      point 7, DEC-025 point 4).
    - `open`: its open roles, as its `library.yaml` lists them.
    - `opened`: the roles a brand built on it may give values: those its open roles name,
      narrowed to those its base opens to it and its own components' tokens (DEC-044
      point 2).
    - `base`: the brand it builds on as its base, read, or None.
    - `findings`: what is wrong, leaving it usable: its own, then its base's.
    - `facts`: what its version states, and no piece: each shared picture role it gives no
      value, once (DEC-025 point 9), and each declared pair only some colours of a gradient
      fail, with the weakest ratio (DEC-095 point 6). The check of the version alone reports
      them, apart from `findings`, which a piece's lock reads too.
    - `sources`: its own layers as its Resolver document gives them, its base's apart
      (`Sources`), which the engine flattens along its chain for a code writer that writes a
      brand's layers (`layers`, DEC-091 point 4).
    """

    def __init__(
        self,
        *,
        name: str,
        version: str,
        folder: Path,
        scope: Scope,
        axes: dict[str, Axis],
        named: frozenset[str],
        roles: tuple[str, ...],
        valued: tuple[str, ...],
        pictured: tuple[str, ...],
        open_roles: tuple[str, ...],
        opened: frozenset[str],
        base: Brand | None,
        views: dict[str, _View],
        resolved: dict[str, dict[str, _Resolved]],
        hidden: dict[str, dict[str, _Resolved]],
        given: dict[str, dict[str, GivenPicture]],
        pictures_folder: pictures.Folder,
        fonts: dict[str, Path | None],
        findings: tuple[Finding, ...],
        facts: tuple[Finding, ...],
        sources: Sources,
    ) -> None:
        self.name = name
        self.version = version
        self.folder = folder
        self.scope = scope
        self.axes = axes
        self.named = named
        self.roles = roles
        self.valued = valued
        self.pictured = pictured
        self.open = open_roles
        self.opened = opened
        self.base = base
        self.findings = findings
        self.facts = facts
        self.sources = sources
        self._views = views
        self._resolved = resolved
        self._hidden = hidden
        self._given = given
        self._pictures = pictures_folder
        self._fonts = fonts

    @property
    def label(self) -> str:
        return f"{self.name}@{self.version}"

    @property
    def said(self) -> str:
        """The version as a message names it: by its name and its place (`Scope.said`)."""
        return self.scope.said(self.name, self.version)

    @property
    def along(self) -> tuple[str, ...]:
        """The names of the brands along its chain of bases, its base first, then each brand
        that base builds on as its base in turn (DEC-044 point 2)."""
        found: list[str] = []
        brand = self.base
        while brand is not None:
            found.append(brand.name)
            brand = brand.base
        return tuple(found)

    @property
    def reached(self) -> frozenset[str]:
        """The libraries whose roles it reaches, to give one a value, open it or alias it
        (DEC-008 point 4, DEC-044 points 1 and 2): each component library it names, itself,
        and each brand along its chain, which it reaches through its base."""
        return self.named | {self.name, *self.along}

    @property
    def kept_tokens(self) -> frozenset[str]:
        """The component tokens it keeps until its next major, since taking one away breaks:
        each it exports, given a value, and each it opens (DEC-004 point 5). A drawing's token
        among them that its file reads nowhere is stated as a fact (DEC-044 point 4)."""
        return frozenset(path for path in (*self.roles, *self.opened) if path in self.scope.tokens)

    def resolve(self, token_path: str, combination: Mapping[str, str]) -> Any:
        """The value of the role at `token_path` in `combination` (an axis left out takes
        its default), aliases resolved, in canonical form: a colour `{colorSpace,
        components, alpha}`, a dimension `{value, unit}`, a font family a list of names, a
        typography its five members so, a number. Raises RoleWithoutValue for a library's
        role that has no value under the brand, UnknownRole for a path it holds no role at
        or a picture role, whose file only an image shows (`given`), so no formula or paint
        reads it, or a shadow role, which only a box casts (`shadows_at`), and keys.BadKey for a
        combination the axes do not hold."""
        if token_path not in self.valued:
            if token_path in self.scope.roles and self.scope.owner[token_path]:
                library = self.scope.owner[token_path]
                declared = self.scope.libraries.get(library)
                raise RoleWithoutValue(
                    token_path,
                    library,
                    reached=self.chain_reaches(library),
                    of_brand=declared is not None and declared.brand,
                )
            raise UnknownRole(token_path)
        key = keys.key_of(combination, self.axes)
        return self._resolved[key][token_path].value

    def gradients_of(
        self, token_path: str, combination: Mapping[str, str]
    ) -> Mapping[str, gradients.Gradient]:
        """The gradients beside the plain colour of the role at `token_path` in `combination` (an
        axis left out takes its default), by their key, each stop's colour resolved; none
        where it holds none, or is no colour (DEC-095 point 1). `resolve` gives the plain
        colour alone, as the document of values holds it. Raises keys.BadKey for a combination
        the axes do not hold."""
        found = self._resolved[keys.key_of(combination, self.axes)].get(token_path)
        return {} if found is None else found.gradients

    def glass_of(self, token_path: str, combination: Mapping[str, str]) -> glass.Glass | None:
        """The glass beside the plain colour of the role at `token_path` in `combination` (an axis
        left out takes its default); None where it is none, or no colour (DEC-100 points 1 and 2).
        Raises keys.BadKey for a combination the axes do not hold."""
        found = self._resolved[keys.key_of(combination, self.axes)].get(token_path)
        return None if found is None else found.glass

    def beside(self, token_path: str, combination: Mapping[str, str]) -> Mapping[str, Any]:
        """All a renderer draws that lies beside the plain colour of the role at `token_path` in
        `combination`, by its key: its gradients (`gradients_of`) and its glass (`glass_of`)."""
        held = self.glass_of(token_path, combination)
        lit = self.gradients_of(token_path, combination)
        return lit if held is None else {**lit, glass.KEY: held}

    def shadows_at(self, combination: Mapping[str, str]) -> dict[str, shadows.Layers]:
        """The layers of each shadow role the brand, or a base below it, gives in `combination` (an
        axis left out takes its default), by the role's path (DEC-098 points 1 and 5). Raises
        keys.BadKey for a combination the axes do not hold."""
        values = self._resolved[keys.key_of(combination, self.axes)]
        return {path: held.value for path, held in values.items() if held.type == shadows.SHADOW}

    def given(self, token_path: str, combination: Mapping[str, str]) -> GivenPicture | None:
        """The file the brand, or a base below it, gives the picture role at `token_path` in
        `combination` (an axis left out takes its default); None where it gives the role
        none there, which no brand owes (DEC-025 point 4). Raises UnknownRole for a path
        that holds no picture role, and keys.BadKey for a combination the axes do not hold."""
        if self.scope.roles.get(token_path, Role("", "")).type != PICTURE:
            raise UnknownRole(token_path)
        return self._given[keys.key_of(combination, self.axes)].get(token_path)

    def step_of(self, token_path: str, combination: Mapping[str, str]) -> StepGiven | None:
        """Where the typography role at `token_path` takes its line height in `combination`
        (an axis left out takes its default), as the engine resolves the brand there
        (DEC-053, Context): its token, the one the merge leaves at the role or, for a
        default, the one the default leads to, and the number its line height takes,
        followed through each alias its value or its `lineHeight` takes. None where the
        brand gives the role no typography there. Raises keys.BadKey for a combination the
        axes do not hold."""
        view = self._views[keys.key_of(combination, self.axes)]
        token = view.roles.get(token_path)
        try:
            seen: set[tuple[str, str]] = set()
            while token is not None and token.owner == "":
                token = _followed(self.scope, token, view, seen)  # a default leads to a role
            if token is None:
                return None
            word = _tight(token.extensions.get(EXTENSION))
            number = token
            while (target := _alias_of(number.value)) is not None:
                number = _followed(self.scope, number, view, seen, target)
            if not isinstance(number.value, Mapping) or "lineHeight" not in number.value:
                return None
            member = number.value["lineHeight"]
            field = f"the `lineHeight` of `{number.path}`"
            if (target := _alias_of(member)) is not None:
                number = _followed(self.scope, number, view, seen, target)
                while (target := _alias_of(number.value)) is not None:
                    number = _followed(self.scope, number, view, seen, target)
                field = f"the value of `{number.path}`"
        except _Problem:
            return None
        return StepGiven(token.owner, word, number.shown, field, number.owner)

    def behind(self, token_path: str, combination: Mapping[str, str]) -> tuple[GivenIn, ...]:
        """The tokens the value of the role at `token_path` rests on in `combination` (an axis
        left out takes its default), as the merge leaves them there: the role's own, then each
        its value aliases in turn. A default no brand writes is followed and left out. Empty
        where the role has no value there. Raises keys.BadKey for a combination the axes do
        not hold."""
        view = self._views[keys.key_of(combination, self.axes)]
        token = view.roles.get(token_path)
        found: list[GivenIn] = []
        seen: set[tuple[str, str]] = set()
        while token is not None:
            if token.owner:
                found.append(GivenIn(token.owner, token.path))
            aliases = _alias_of(token.value) is not None
            token = _followed(self.scope, token, view, seen) if aliases else None
        return tuple(found)

    def picture_of(self, given: GivenPicture, named: str = "") -> pictures.Judged:
        """The file `given` names, read from the `pictures/` of the brand version that holds
        it, as that version judges it (`pictures.Folder.judge`), with its findings, which
        `named` names in words."""
        if given.library != self.label and self.base is not None:
            return self.base.picture_of(given, named)
        return self._pictures.judge(given.name, named=named, file="", where="")

    def chain_reaches(self, library: str) -> bool:
        """Whether the brand, or a brand of the chain below it, reaches the roles of the
        library `library` (`reached`, DEC-008 point 4): names it among those it builds on, is
        it, or has it along its chain. A role of such a library that has no value is that
        brand's finding (`library-role-missing`), or its library's where its default does not
        hold (DEC-044 point 4)."""
        brand: Brand | None = self
        while brand is not None:
            if library in brand.reached:
                return True
            brand = brand.base
        return False

    def type_of(self, token_path: str) -> str:
        """The DTCG type of the role at `token_path`, as its declaration gives it, whether
        the brand gives it a value or not (`Scope.type_of`). Raises UnknownRole."""
        return self.scope.type_of(token_path)

    def font_file(self, family: str) -> Path:
        """The committed font file that measures and draws `family` in the default font
        profile. Raises MissingFont, naming the family, when none is declared or held."""
        if family not in self._fonts:
            raise MissingFont(
                f"the font family `{family}` has no file in the brand {self.said}: "
                f"name one in `{EXTENSION}` `files` on its font token"
            )
        found = self._fonts[family]
        if found is None or not found.is_file():
            raise MissingFont(
                f"the font family `{family}` names a file the project does not hold, in the "
                f"brand {self.said}"
            )
        return found

    def families(self) -> tuple[str, ...]:
        """The font families the brand declares files for, in name order."""
        return tuple(sorted(self._fonts))

    def combinations(self) -> list[dict[str, str]]:
        """Every combination of the axes' modes, in key order."""
        return keys.combinations({axis.name: axis.modes for axis in self.axes.values()}, self.axes)

    def given_modes(self, axis: str) -> tuple[str, ...]:
        """The modes of `axis` the brand, or a brand it builds on, gives, in the axis's order,
        its default among them (DEC-092 point 2). A brand has every shared value axis whole,
        whether it varies it or not, so of one it gives the default and each mode a modifier
        along its chain gives a context; of a size axis, or an axis of its own, it gives
        each mode it has. None of an axis it does not have."""
        held = self.axes.get(axis)
        if held is None:
            return ()
        if held.kind != "value" or held.own:
            return held.modes
        given = {held.default}
        brand: Brand | None = self
        while brand is not None:
            given |= set(brand.sources.modifiers.get(axis, {}))
            brand = brand.base
        return tuple(mode for mode in held.modes if mode in given)

    def modes_named(self, named: Mapping[str, Iterable[str] | str]) -> dict[str, list[str]]:
        """The modes a piece names for each axis, `named`, with `all` read as every mode the
        brand gives there (`given_modes`, DEC-092 point 2), so nothing past this reads the
        word. `all` on a shared size axis the brand gives none of leaves the axis out, so it
        is drawn at its default, as naming no mode does; on an axis that is none of the
        brand's it names no mode, which `keys.combinations` refuses."""
        resolved: dict[str, list[str]] = {}
        for axis, modes in named.items():
            if modes != ALL:
                resolved[axis] = list(modes)
                continue
            given = self.given_modes(axis)
            shared = self.scope.axes.get(axis)
            if given or shared is None or shared.kind != "size":
                resolved[axis] = list(given)
        return resolved

    def combinations_of(self, named: Mapping[str, Iterable[str] | str]) -> list[dict[str, str]]:
        """Every combination of the modes a piece names for each axis, `named`, an axis it
        names none of taken at its default, in key order (`keys.combinations`), `all` read as
        every mode the brand gives there (`modes_named`). Raises keys.BadKey for an axis or a
        mode the brand does not have. Of a shared size axis it lacks, or a size of one, the
        refusal says the brand does not give it, since a brand has a size only where it or its
        base gives it (DEC-021 point 2)."""
        named = self.modes_named(named)
        for axis, modes in named.items():
            shared = self.scope.axes.get(axis)
            if shared is None or shared.kind != "size":
                continue
            if axis not in self.axes:
                raise keys.BadKey(
                    f"`{axis}` is a size axis that {self._not_giving()}: leave it out to draw "
                    f"the piece at its default, `{shared.default}`, or draw it in a brand that "
                    f"gives the axis"
                )
            given = self.axes[axis].modes
            if isinstance(modes, (list, tuple)):
                for mode in modes:
                    if mode in shared.modes and mode not in given:
                        raise keys.BadKey(
                            f"`{mode}` is a size of `{axis}` that {self._not_giving()} (the "
                            f"brand's sizes: {', '.join(given)})"
                        )
        return keys.combinations(named, self.axes)

    def _not_giving(self) -> str:
        """Who does not give a size the brand lacks, in words: the brand, and its base where
        it builds on one."""
        if self.base is None:
            return f"the brand {self.said} does not give"
        return f"neither the brand {self.said} nor its base {self.base.said} gives"


def read_brand(
    folder: Path,
    scope: Scope | Declarations,
    *,
    fonts: Path | None = None,
    root: Path | None = None,
    locked: Mapping[str, Path] | None = None,
    walked: bool = False,
    name: str | None = None,
) -> Brand:
    """The brand whose version folder is `folder`, read and checked against `scope`, or
    against the foundations' declarations alone, over its base when it marks one. `fonts`
    is the location's folder of fonts a brand names by hash. `locked` gives the version
    folder of each library the lock names, by its name; a base is read from it. Findings
    name files relative to `root` when given, else to the version folder they lie in.
    `walked` finds each picture file as it lies, not as git lists it, for a location a
    command built in the clone's local folder, which git ignores (`pictures.Folder`).
    `name` is the brand's, which a version folder at its place does not give, for a
    `library.yaml` that cannot be read (`_unreadable`). Raises TokenError."""
    shown = _shown(folder, root)
    try:
        library = read_bound(folder / "library.yaml", "library")
    except (ReadError, FileError) as exc:
        raise TokenError([_unreadable(exc, folder, shown, name)]) from exc
    if isinstance(scope, Declarations):
        scope = Scope(scope)
    reader = _BrandReader(folder, scope, library, shown, fonts, root, locked or {}, (), walked)
    return reader.read()


def _shown(folder: Path, root: Path | None) -> str:
    """How findings name a version folder: relative to `root`, or "" without one."""
    return folder.relative_to(root).as_posix() + "/" if root is not None else ""


def _unreadable(exc: Exception, folder: Path, shown: str, name: str | None) -> Finding:
    """A brand whose `library.yaml` cannot be read, naming the version its folder holds,
    so its level is read where it lies: the brand `name`, or, where none is given, the one
    the folder above `folder` is named for, as in a folder named for its library."""
    name = folder.parent.name if name is None else name
    return Finding(
        "brand-unreadable",
        FAILS,
        str(exc),
        file=f"{shown}library.yaml",
        library=f"{name}@{folder.name}",
    )


def _named(raw: Any, scope: Scope) -> frozenset[str]:
    """The component libraries of `scope` that a `builds-on`, `raw`, names by the major their
    version there fits (DEC-008 point 4). A brand it names is none of them: naming a brand
    reaches nothing of it, a base's roles reaching the brand through its chain (DEC-044
    points 2 and 3)."""
    return frozenset(
        entry["name"]
        for entry in (raw if isinstance(raw, list) else [])
        if isinstance(entry, Mapping)
        and entry.get("name") in scope.libraries
        and not scope.libraries[entry["name"]].brand
        and isinstance(entry.get("major"), int)
        and not isinstance(entry.get("major"), bool)
        and entry["major"] == scope.libraries[entry["name"]].major
    )


class _BrandReader:
    """Reads one brand version; collects what it finds as findings. `chain` names the
    brands built on it that are being read, the last built on it directly. `reached` is the
    libraries whose roles it reaches (`Brand.reached`), the brands along its chain among
    them once its base is read. `unexported` is the tokens of those brands that its base
    does not export, once its base is read (`_unexported`)."""

    def __init__(
        self,
        folder: Path,
        scope: Scope,
        library: Mapping[str, Any],
        shown: str,
        fonts: Path | None,
        root: Path | None,
        locked: Mapping[str, Path],
        chain: tuple[str, ...],
        walked: bool = False,
    ) -> None:
        self.folder = folder
        self.scope = scope
        self.library = library
        self.name = str(library.get("name"))
        self.label = f"{library.get('name')}@{library.get('version')}"
        self.said = scope.said(self.name, library.get("version"))
        self.named = _named(library.get("builds-on"), scope)
        self.reached = self.named | {self.name}
        self.unexported: frozenset[str] = frozenset()
        self.shown = shown
        self.fonts_folder = fonts
        self.root = root
        self.locked = locked
        self.chain = chain
        self.pictures = frozenset(
            path for path, role in scope.foundations.roles.items() if role.type == PICTURE
        )
        self.walked = walked
        self.picture_folder = pictures.Folder(
            folder, shown, "the brand's version", self.label, walked=walked
        )
        self.fatal: list[Finding] = []
        self.kept: list[Finding] = []
        self.stated: list[Finding] = []  # what the version states, wrong or not (`Brand.facts`)
        self.flat: dict[str, dict[str, _Token]] = {}
        self.own: dict[str, Axis] = {}

    # findings

    def _finding(
        self,
        code: str,
        message: str,
        file: str = "",
        where: str = "",
        level: str = FAILS,
        *,
        shown: str | None = None,
        fix: str = "",
        who: str = "",
    ) -> Finding:
        """A finding of this brand version; `shown`, when given, names its file as it is,
        such as a token file of its base."""
        return Finding(
            code,
            level,
            message,
            file=shown if shown is not None else f"{self.shown}{file}",
            where=where,
            fix=fix,
            library=self.label,
            who=who,
        )

    def _fail(self, code: str, message: str, file: str = "", where: str = "") -> None:
        self.fatal.append(self._finding(code, message, file, where))

    def _fail_problem(self, problem: _Problem) -> None:
        self.fatal.append(
            self._finding(problem.code, problem.message, where=problem.where, shown=problem.shown)
        )

    def _keep(
        self,
        code: str,
        message: str,
        file: str = "",
        where: str = "",
        level: str = FAILS,
        *,
        shown: str | None = None,
        fix: str = "",
        who: str = "",
    ) -> None:
        self.kept.append(
            self._finding(code, message, file, where, level, shown=shown, fix=fix, who=who)
        )

    # the whole

    def read(self) -> Brand:
        library = self.library
        if library.get("kind") != "brand":
            self._fail(
                "brand-kind",
                f"{self.said} is not a brand (`kind: {library.get('kind')}`)",
                "library.yaml",
                "kind",
            )
            raise TokenError(self.fatal)
        if library.get("dtcg") not in DTCG_VERSIONS:
            self._fail(
                "brand-dtcg",
                f"`dtcg: {library.get('dtcg')}` is not a DTCG version format 1 reads "
                f"({', '.join(DTCG_VERSIONS)})",
                "library.yaml",
                "dtcg",
            )
        base = self._read_base(library.get("builds-on"))
        if base is not None:
            self.reached |= {base.name, *base.along}
            self.unexported = self._unexported(base)
        resolver = self._read_resolver(library.get("resolver"), base)
        if self.fatal or resolver is None:
            raise TokenError(self._unique(self.fatal))
        order, sets, modifiers = resolver
        axes = self._axes(modifiers, base)
        views: dict[str, _View] = {}
        resolved: dict[str, dict[str, _Resolved]] = {}
        hidden: dict[str, dict[str, _Resolved]] = {}
        everything = keys.combinations({axis.name: axis.modes for axis in axes.values()}, axes)
        for combination in everything:
            key = keys.key_of(combination, axes)
            sources = self._sources(order, sets, modifiers, combination, base)
            views[key] = self._view(sources, base, key)
            resolved[key], hidden[key] = self._resolve_combination(views[key], key)
        if self.fatal:
            raise TokenError(self._unique(self.fatal))
        self._check_value_axes(axes, views, resolved, hidden)
        if self.fatal:
            raise TokenError(self._unique(self.fatal))
        self._check_library_tokens()
        self._check_library_roles(resolved, base)
        self._check_pictures()
        given = self._given(views, resolved, base)
        self._check_given(axes, given, base)
        open_roles, opened = self._check_open(library.get("open", []), base)
        fonts = self._read_fonts(resolved, hidden, base)
        self._check_pairs(views, resolved, base)
        self._check_order(resolved, base)
        valued = tuple(
            path
            for path in sorted(self.scope.roles)
            if self.scope.roles[path].type not in UNOWED
            and all(path in r for r in resolved.values())
        )
        cast = {
            path
            for values in resolved.values()
            for path, held in values.items()
            if held.type == shadows.SHADOW
        }
        pictures = {path for path in self.pictures if any(path in g for g in given.values())}
        exported = tuple(
            sorted(
                {
                    path
                    for path in valued
                    if not self.scope.owner[path]
                    or any(path in view.roles and view.roles[path].owner for view in views.values())
                }
                | pictures
                | cast
            )
        )
        return Brand(
            name=self.name,
            version=str(library.get("version")),
            folder=self.folder,
            scope=self.scope,
            axes=axes,
            named=self.named,
            roles=exported,
            valued=valued,
            pictured=tuple(sorted(pictures)),
            open_roles=open_roles,
            opened=opened,
            base=base,
            views=views,
            resolved=resolved,
            hidden=hidden,
            given=given,
            pictures_folder=self.picture_folder,
            fonts=fonts,
            findings=(*self._unique(self.kept), *(base.findings if base is not None else ())),
            facts=(
                *(
                    self._finding(
                        "picture-role-unvalued",
                        f"the brand gives the shared picture role `{path}` no value, which no "
                        f"brand owes it",
                        where=path,
                        level=FACT,
                    )
                    for path in sorted(self.pictures - pictures)
                ),
                *self._unique(self.stated),
            ),
            sources=self._own_sources(order, sets, modifiers),
        )

    def _own_sources(
        self,
        order: tuple[tuple[str, str], ...],
        sets: Mapping[str, tuple[str, ...]],
        modifiers: Mapping[str, Mapping[str, tuple[str, ...]]],
    ) -> Sources:
        """The brand's own layers, as its Resolver document gives them (`Sources`)."""
        files = {
            file: {
                path: GivenToken(path, token.type, token.value, token.description, token.deprecated)
                for path, token in held.items()
                if token.type != PICTURE
            }
            for file, held in self.flat.items()
        }
        return Sources(
            order, dict(sets), {name: dict(modes) for name, modes in modifiers.items()}, files
        )

    @staticmethod
    def _unique(found: list[Finding]) -> list[Finding]:
        """Each finding once: a fault in a shared file shows in every combination."""
        seen: set[tuple[str, str, str, str]] = set()
        out = []
        for finding in found:
            mark = (finding.code, finding.file, finding.where, finding.message)
            if mark not in seen:
                seen.add(mark)
                out.append(finding)
        return out

    # the base

    def _read_base(self, raw: Any) -> Brand | None:
        """The brand that `builds-on` marks as the base, read first from the folder the lock
        gives; None when it marks none, or when the base cannot be read, failing why."""
        marked = (
            [entry for entry in raw if isinstance(entry, Mapping) and "base" in entry]
            if isinstance(raw, list)
            else []
        )
        if not marked:
            return None
        name, major = marked[0].get("name"), marked[0].get("major")
        if (
            len(marked) > 1
            or marked[0].get("base") is not True
            or not is_name(name)
            or not isinstance(major, int)
            or isinstance(major, bool)
        ):
            self._fail(
                "base-shape",
                "`builds-on` does not mark one base as `{name, major, base: true}`: a brand "
                "has at most one base",
                "library.yaml",
                "builds-on",
            )
            return None
        if name == self.name or name in self.chain:
            loop = " → ".join((*self.chain, self.name, name))
            self._fail(
                "base-loop", f"the brands build on each other: {loop}", "library.yaml", "builds-on"
            )
            return None
        folder = self.locked.get(name)
        if folder is None or not (folder / "library.yaml").is_file():
            base = self.scope.said(name)
            self._fail_lock(
                f"{self.said} builds on its base {base} {major}, and the lock names no "
                f"version of it the project holds",
                f"name a version of {base} of major {major} in the lock",
            )
            return None
        shown = _shown(folder, self.root)
        try:
            data = read_bound(folder / "library.yaml", "library")
        except (ReadError, FileError) as exc:
            self.fatal.append(_unreadable(exc, folder, shown, name))
            return None
        if data.get("kind") != "brand":
            self._fail(
                "base-kind",
                f"the base {self.scope.said(name)} of {self.said} is not a brand "
                f"(`kind: {data.get('kind')}`): "
                f"a brand builds only on a brand as its base",
                "library.yaml",
                "builds-on",
            )
            return None
        version = str(data.get("version"))
        if version.partition(".")[0] != str(major):
            base = self.scope.said(name)
            self._fail_lock(
                f"the lock names {self.scope.said(name, version)}, but {self.said} builds on its "
                f"base {base} {major}",
                f"name a version of {base} of major {major} in the lock",
            )
            return None
        reader = _BrandReader(
            folder,
            self.scope,
            data,
            shown,
            self.fonts_folder,
            self.root,
            self.locked,
            (*self.chain, self.name),
            self.walked,
        )
        try:
            return reader.read()
        except TokenError as exc:
            self.fatal.extend(exc.findings)
            return None

    def _fail_lock(self, message: str, fix: str) -> None:
        """A base the lock does not give at the major the brand builds on: a fault only the
        lock that combines the versions shows, so it names no version and always fails
        (DEC-002 point 7)."""
        self.fatal.append(
            Finding(
                "base-lock",
                FAILS,
                message,
                file=f"{self.shown}library.yaml",
                where="builds-on",
                fix=fix,
            )
        )

    # the Resolver document

    def _read_resolver(
        self, path: Any, base: Brand | None
    ) -> (
        tuple[
            tuple[tuple[str, str], ...],
            dict[str, tuple[str, ...]],
            dict[str, dict[str, tuple[str, ...]]],
        ]
        | None
    ):
        rel = self._inside(path, "library.yaml", "resolver")
        if rel is None:
            return None
        try:
            doc = read_json(self.folder / rel)
        except ReadError as exc:
            self._fail("resolver-unreadable", str(exc), rel)
            return None
        if not isinstance(doc, Mapping):
            self._fail("resolver-shape", "the Resolver document is not an object", rel)
            return None
        for key in doc:
            if key not in _RESOLVER_KEYS:
                self._fail(
                    "resolver-shape",
                    f"the Resolver document has `{key}`, which format 1 does not read",
                    rel,
                    key,
                )
        if doc.get("version") not in DTCG_VERSIONS:
            self._fail(
                "resolver-shape",
                f"the Resolver document's `version` is not {', '.join(DTCG_VERSIONS)}",
                rel,
                "version",
            )
        raw_sets, raw_modifiers = doc.get("sets", {}), doc.get("modifiers", {})
        sets = self._read_sets(raw_sets, rel)
        modifiers = self._read_modifiers(raw_modifiers, rel, base)
        names = {
            "sets": set(raw_sets) if isinstance(raw_sets, Mapping) else set(),
            "modifiers": set(raw_modifiers) if isinstance(raw_modifiers, Mapping) else set(),
        }
        order = self._read_order(doc.get("resolutionOrder"), names, rel)
        if self.fatal:
            return None
        return order, sets, modifiers

    def _read_sets(self, raw: Any, rel: str) -> dict[str, tuple[str, ...]]:
        if not isinstance(raw, Mapping):
            self._fail("resolver-shape", "`sets` is not an object", rel, "sets")
            return {}
        sets = {}
        for name, spec in raw.items():
            where = f"sets.{name}"
            if not is_name(name):
                self._fail(
                    "resolver-shape",
                    f"the set `{name}` is not a name of lower-case words of letters and digits "
                    f"joined by hyphens",
                    rel,
                    where,
                )
                continue
            if not isinstance(spec, Mapping) or set(spec) - {"sources", "description"}:
                self._fail(
                    "resolver-shape",
                    f"the set `{name}` holds more than `sources` and `description`",
                    rel,
                    where,
                )
                continue
            sets[name] = self._read_sources(spec.get("sources"), rel, where)
        return sets

    def _read_modifiers(
        self, raw: Any, rel: str, base: Brand | None
    ) -> dict[str, dict[str, tuple[str, ...]]]:
        """Each modifier by the contexts of the modes it gives (DEC-004 point 1): a shared
        axis the brand varies, the axis's default among them, or, in a brand that builds on
        no other, an axis of its own (`_read_own`), whose kind the capability's extension
        point gives (DEC-004 point 2). A brand built on another keeps its base's axes, modes
        and defaults (DEC-004 point 6), and adds or changes none."""
        if not isinstance(raw, Mapping):
            self._fail("resolver-shape", "`modifiers` is not an object", rel, "modifiers")
            return {}
        axes = base.axes if base is not None else self.scope.axes
        modifiers = {}
        for name, spec in raw.items():
            where = f"modifiers.{name}"
            if not isinstance(spec, Mapping) or set(spec) - set(_MODIFIER_KEYS):
                self._fail(
                    "resolver-shape",
                    f"the modifier `{name}` holds more than `contexts`, `default`, "
                    f"`description` and `$extensions`",
                    rel,
                    where,
                )
                continue
            kind = self._own_kind(name, spec, rel, where)
            if kind == "":
                continue
            axis = axes.get(name)
            if kind is not None:
                axis = self._read_own(name, kind, spec, base, rel, where)
                if axis is None:
                    continue
                self.own[name] = axis
            if axis is None and base is not None:
                self._fail(
                    "base-axis",
                    f"the modifier `{name}` adds an axis, and a brand built on {base.said} "
                    f"varies only its base's axes: {', '.join(sorted(axes))}",
                    rel,
                    where,
                )
                continue
            if axis is None:
                self._fail(
                    "brand-axis",
                    f"the modifier `{name}` is no shared axis, and declares no axis of the "
                    f"brand's own (the shared axes: {', '.join(sorted(self.scope.axes))})",
                    rel,
                    where,
                )
                continue
            contexts = spec.get("contexts")
            added = sorted(set(contexts) - set(axis.modes)) if isinstance(contexts, Mapping) else []
            if base is not None and added:
                self._fail(
                    "base-axis",
                    f"the modifier `{name}` adds the mode {', '.join(f'`{m}`' for m in added)}, "
                    f"and a brand built on {base.said} varies only its base's modes of "
                    f"`{name}`: {', '.join(axis.modes)}",
                    rel,
                    f"{where}.contexts",
                )
                continue
            if base is not None and spec.get("default") != axis.default:
                self._fail(
                    "base-axis",
                    f"the modifier `{name}` changes the default to `{spec.get('default')}`, "
                    f"and a brand built on {base.said} keeps its base's default, "
                    f"`{axis.default}`",
                    rel,
                    f"{where}.default",
                )
                continue
            if not isinstance(contexts, Mapping) or added:
                self._fail(
                    "brand-axis",
                    f"the modifier `{name}` must have one context for each mode it gives, "
                    f"each a mode of the axis: {', '.join(axis.modes)}",
                    rel,
                    f"{where}.contexts",
                )
                continue
            if axis.default not in contexts:
                self._fail(
                    "brand-axis",
                    f"the modifier `{name}` must give the axis's default, `{axis.default}`, "
                    f"among its contexts",
                    rel,
                    f"{where}.contexts",
                )
                continue
            if spec.get("default") != axis.default:
                self._fail(
                    "brand-axis",
                    f"the modifier `{name}` must default to the axis's default, `{axis.default}`",
                    rel,
                    f"{where}.default",
                )
                continue
            modifiers[name] = {
                mode: self._read_sources(contexts[mode], rel, f"{where}.contexts.{mode}")
                for mode in axis.modes
                if mode in contexts
            }
        return modifiers

    def _own_kind(self, name: str, spec: Mapping[str, Any], rel: str, where: str) -> str | None:
        """The kind of the axis of the brand's own that the modifier `name` declares in the
        capability's extension point, `{"kind": "value"}` or `{"kind": "size"}` (DEC-004
        points 1 and 2); None where it declares none, as a modifier of a shared axis does,
        and "" where its extension cannot be read, a finding."""
        extensions = spec.get("$extensions", {})
        if not isinstance(extensions, Mapping):
            self._fail(
                "resolver-shape",
                f"`$extensions` of the modifier `{name}` is not an object",
                rel,
                f"{where}.$extensions",
            )
            return ""
        if EXTENSION not in extensions:
            return None
        declared = extensions[EXTENSION]
        if (
            not isinstance(declared, Mapping)
            or set(declared) != {KIND}
            or declared[KIND] not in (AXIS_KINDS)
        ):
            self._fail(
                "own-axis",
                f"the modifier `{name}` declares an axis of the brand's own, and gives no kind of "
                f"{', '.join(AXIS_KINDS)}: its `{EXTENSION}` holds `{KIND}` alone",
                rel,
                f"{where}.$extensions.{EXTENSION}",
            )
            return ""
        return str(declared[KIND])

    def _read_own(
        self,
        name: str,
        kind: str,
        spec: Mapping[str, Any],
        base: Brand | None,
        rel: str,
        where: str,
    ) -> Axis | None:
        """The axis of the brand's own the modifier `name` declares, of `kind` (DEC-004 point
        2): its modes are its contexts, in their order, two or more, and its default one of
        them. A brand built on another adds none (point 6). Its name takes the prefix `own-`,
        so it meets no shared axis (DEC-057 point 1). None where it does not hold, a
        finding."""
        if base is not None:
            self._fail(
                "base-axis",
                f"the modifier `{name}` declares an axis of the brand's own, and a brand built "
                f"on {base.said} adds no axis: it varies only its base's axes: "
                f"{', '.join(sorted(base.axes))}",
                rel,
                f"{where}.$extensions",
            )
            return None
        if not is_name(name):
            self._fail(
                "own-axis",
                f"the axis `{name}` of the brand's own is not a name of lower-case words of "
                f"letters and digits joined by hyphens",
                rel,
                where,
            )
            return None
        if not takes_own_prefix(name):
            renamed = f"`{OWN}-` and a word or more" if name == OWN else f"`{OWN}-{name}`"
            vary = (
                f", or leave out its `{EXTENSION}` to vary the shared axis of that name"
                if name in self.scope.axes
                else ""
            )
            self._fail(
                "own-axis-name",
                f"the axis `{name}` of the brand's own does not take the prefix `{OWN}-`, which "
                f"keeps it from meeting a shared axis: rename it {renamed}{vary}",
                rel,
                where,
            )
            return None
        contexts = spec.get("contexts")
        if (
            not isinstance(contexts, Mapping)
            or len(contexts) < 2
            or not all(is_name(mode) for mode in contexts)
        ):
            self._fail(
                "own-axis",
                f"the axis `{name}` of the brand's own must have one context for each of its "
                f"modes, two or more, each a name of lower-case words",
                rel,
                f"{where}.contexts",
            )
            return None
        default = spec.get("default")
        if default not in contexts:
            self._fail(
                "own-axis",
                f"the default of the axis `{name}` of the brand's own is not one of its modes: "
                f"{', '.join(contexts)}",
                rel,
                f"{where}.default",
            )
            return None
        return Axis(name=name, kind=kind, modes=tuple(contexts), default=str(default), own=True)

    def _axes(
        self, modifiers: Mapping[str, Mapping[str, tuple[str, ...]]], base: Brand | None
    ) -> dict[str, Axis]:
        """The axes the brand has (DEC-021 point 2, DEC-004 point 2): its base's, where it
        builds on one; else every shared value axis, whole, and each shared size axis a
        modifier varies, with the modes that modifier gives, in the order the foundations
        declare them, then each axis of its own."""
        if base is not None:
            return dict(base.axes)
        shared = {
            name: axis
            if axis.kind == "value"
            else Axis(
                name=name,
                kind=axis.kind,
                modes=tuple(mode for mode in axis.modes if mode in modifiers[name]),
                default=axis.default,
            )
            for name, axis in self.scope.axes.items()
            if axis.kind == "value" or name in modifiers
        }
        return {**shared, **self.own}

    def _read_sources(self, raw: Any, rel: str, where: str) -> tuple[str, ...]:
        if not isinstance(raw, list):
            self._fail("resolver-shape", f"`{where}` is not a list of sources", rel, where)
            return ()
        files = []
        for index, source in enumerate(raw):
            at = f"{where}.{index}"
            if not isinstance(source, Mapping) or set(source) != {"$ref"}:
                self._fail(
                    "resolver-shape",
                    f'the source `{at}` is not `{{"$ref": "<token file>"}}`',
                    rel,
                    at,
                )
                continue
            file = self._inside(source["$ref"], rel, at)
            if file is not None:
                files.append(file)
                self._flatten(file)
        return tuple(files)

    def _read_order(
        self, raw: Any, names: Mapping[str, set[str]], rel: str
    ) -> tuple[tuple[str, str], ...]:
        """The resolution order; `names` holds the document's own sets and modifiers."""
        if not isinstance(raw, list):
            self._fail("resolver-shape", "`resolutionOrder` is not a list", rel, "resolutionOrder")
            return ()
        order: list[tuple[str, str]] = []
        for index, item in enumerate(raw):
            where = f"resolutionOrder.{index}"
            ref = item.get("$ref") if isinstance(item, Mapping) and set(item) == {"$ref"} else None
            match = (
                re.fullmatch(r"#/(sets|modifiers)/([^/]+)", ref) if isinstance(ref, str) else None
            )
            if match is None:
                self._fail(
                    "resolver-shape",
                    f"`{where}` is not a reference to a set or a modifier",
                    rel,
                    where,
                )
                continue
            kind, name = match.group(1), match.group(2)
            if name not in names[kind]:
                self._fail(
                    "resolver-shape",
                    f"`{where}` names `{ref}`, which the document does not hold",
                    rel,
                    where,
                )
                continue
            if (kind, name) in order:
                self._fail("resolver-shape", f"`{where}` names `{ref}` a second time", rel, where)
                continue
            order.append((kind, name))
        named = {(kind, name) for kind, name in order}
        for kind, held in names.items():
            for name in sorted(held):
                if (kind, name) not in named:
                    self._fail(
                        "resolver-shape",
                        f"`resolutionOrder` does not name `#/{kind}/{name}`",
                        rel,
                        "resolutionOrder",
                    )
        return tuple(order)

    def _inside(self, path: Any, rel: str, where: str) -> str | None:
        """`path` as a file of the brand's version folder, or None, failing it."""
        if not isinstance(path, str) or not path:
            self._fail("brand-file", f"`{where}` names no file", rel, where)
            return None
        posix = PurePosixPath(path)
        if posix.is_absolute() or ".." in posix.parts or "\\" in path or "#" in path:
            self._fail(
                "brand-file",
                f"`{path}` is not a path within the brand's version folder",
                rel,
                where,
            )
            return None
        if not (self.folder / path).is_file():
            self._fail(
                "brand-file",
                f"`{path}` names a file the brand's version folder does not hold",
                rel,
                where,
            )
            return None
        return posix.as_posix()

    # token files

    def _flatten(self, file: str) -> None:
        if file in self.flat:
            return
        self.flat[file] = {}
        try:
            data = read_json(self.folder / file)
        except ReadError as exc:
            self._fail("tokens-unreadable", str(exc), file)
            return
        if not isinstance(data, Mapping):
            self._fail("tokens-shape", "a token file is not an object", file)
            return
        self._walk(data, "", None, file, top=True)

    def _walk(
        self,
        node: Mapping[str, Any],
        prefix: str,
        inherited: str | None,
        file: str,
        *,
        top: bool = False,
    ) -> None:
        group_type = node.get("$type", inherited)
        if "$type" in node and node["$type"] not in TOKEN_TYPES:
            self._fail(
                "token-type",
                f"`$type: {node['$type']}` is not a type format 1 reads ({', '.join(TOKEN_TYPES)})",
                file,
                prefix,
            )
            return
        self._group_word(node, prefix, file)
        self._lone_gradient(node, prefix, file)
        self._lone_glass(node, prefix, file)
        for key, child in node.items():
            if key.startswith("$"):
                if key not in _GROUP_KEYS and not (top and key == "$schema"):
                    self._fail(
                        "tokens-shape",
                        f"the group `{prefix or '(top)'}` has `{key}`, which format 1 does "
                        f"not read",
                        file,
                        prefix,
                    )
                continue
            path = f"{prefix}.{key}" if prefix else key
            if not is_segment(key):
                self._fail(
                    "token-name",
                    f"`{key}` is not a name of lower-case words of letters and digits",
                    file,
                    path,
                )
                continue
            if not isinstance(child, Mapping):
                self._fail("tokens-shape", f"`{path}` is neither a group nor a token", file, path)
                continue
            if path in self.pictures:
                self._picture(child, path, file)
            elif "$value" in child:
                self._token(child, path, group_type, file)
            else:
                self._walk(child, path, group_type, file)

    def _group_word(self, node: Mapping[str, Any], prefix: str, file: str) -> None:
        """`tight-lines` in a group's `$extensions` says nothing, since the word speaks for
        one role's step: it asks the releaser of the brand for attention, naming the role's
        token as where the word lies, and fails nothing (DEC-053 point 4). A picture role's
        group is read as its value instead (`_picture`)."""
        extensions = node.get("$extensions")
        given = extensions.get(EXTENSION) if isinstance(extensions, Mapping) else None
        if not isinstance(given, Mapping) or TIGHT_LINES not in given:
            return
        group = f"the group `{prefix}`" if prefix else "the file's top group"
        self._keep(
            TIGHT_LINES_REFUSED,
            f"{group} carries `{TIGHT_LINES}` in its `$extensions`, which says nothing there: "
            f"the word speaks for one typography role's line step, on that role's token",
            file,
            prefix,
            ATTENTION,
            fix=f"take `{TIGHT_LINES}` out of {group}'s `$extensions`, and write it on the token "
            f"of each role whose lines are set tight on purpose",
            who=f"the releaser of the brand {self.scope.said(self.name)}",
        )

    def _lone_gradient(self, node: Mapping[str, Any], prefix: str, file: str) -> None:
        """A gradient in a group's `$extensions`, most often of a token whose mode's file gives
        the gradient and leaves out the `$value`, reaches no colour. It asks the releaser of the
        brand for attention, and fails nothing, as format 1 fails nothing in a group's
        `$extensions` but a picture role's (DEC-053 point 4)."""
        extensions = node.get("$extensions")
        given = extensions.get(EXTENSION) if isinstance(extensions, Mapping) else None
        if not isinstance(given, Mapping) or not set(given) & set(gradients.KEYS):
            return
        held = [key for key in gradients.KEYS if key in given]
        it, named = ("it", "the gradient") if len(held) == 1 else ("them", "the gradients")
        if not prefix or any(not key.startswith("$") for key in node):
            fix = f"write {named} on the token of each colour meant, beside its `$value`"
        else:
            fix = (
                f"write the token `{prefix}` whole in this file, since it replaces the token "
                f"whole: `$type: color`, and its plain colour as its `$value`, beside {named}"
            )
        self._keep(
            GRADIENT_ALONE,
            f"{f'`{prefix}`' if prefix else 'the top of the file'} gives "
            f"{' and '.join(f'a `{key}`' for key in held)} with no `$value` beside {it}, so it "
            f"is read as a group, and no colour takes {named}",
            file,
            prefix,
            ATTENTION,
            fix=f"{fix}; or take {named} out",
            who=f"the releaser of the brand {self.scope.said(self.name)}",
        )

    def _lone_glass(self, node: Mapping[str, Any], prefix: str, file: str) -> None:
        """A glass in a group's `$extensions` reaches no colour, as a gradient there reaches none
        (`_lone_gradient`)."""
        extensions = node.get("$extensions")
        given = extensions.get(EXTENSION) if isinstance(extensions, Mapping) else None
        if not isinstance(given, Mapping) or glass.KEY not in given:
            return
        self._keep(
            GLASS_ALONE,
            f"{f'`{prefix}`' if prefix else 'the top of the file'} gives a `{glass.KEY}` with no "
            f"`$value` beside it, so it is read as a group, and no colour is glass by it",
            file,
            prefix,
            ATTENTION,
            fix=f"write the token `{glass.ROLE}` whole in this file, `$type: color`, its opaque "
            f"plain colour as its `$value`, and the glass beside it; or take the glass out",
            who=f"the releaser of the brand {self.scope.said(self.name)}",
        )

    def _token(self, node: Mapping[str, Any], path: str, inherited: str | None, file: str) -> None:
        for key in node:
            if key not in _TOKEN_KEYS:
                self._fail(
                    "tokens-shape",
                    f"the token `{path}` has `{key}`, which a token does not hold",
                    file,
                    path,
                )
                return
        type_ = node.get("$type", inherited)
        if type_ is not None and type_ not in TOKEN_TYPES:
            self._fail(
                "token-type",
                f"`$type: {type_}` is not a type format 1 reads ({', '.join(TOKEN_TYPES)})",
                file,
                path,
            )
            return
        extensions = node.get("$extensions", {})
        if not isinstance(extensions, Mapping):
            self._fail(
                "tokens-shape", f"the `$extensions` of `{path}` is not an object", file, path
            )
            return
        given = extensions.get(EXTENSION)
        if EXTENSION in extensions and type_ == "typography" and not _tight(given):
            self._fail(
                "tokens-shape",
                f"`{path}` carries `{EXTENSION}` holding more or other than "
                f"`{TIGHT_LINES}: true`, which a `typography` token holds there alone, to say "
                f"its lines are set tight on purpose",
                file,
                path,
            )
            return
        lit = type_ == "color" or (type_ is None and _holds_beside_a_colour(given))
        if EXTENSION in extensions and not lit and type_ not in ("fontFamily", "typography"):
            self._fail(
                "tokens-shape",
                f"`{path}` carries `{EXTENSION}`, which only a `fontFamily` token takes in "
                f"format 1, a `color` token for its gradients or its glass, and a `typography` "
                f"token as `{TIGHT_LINES}: true` alone",
                file,
                path,
            )
            return
        pane = given.get(glass.KEY) if lit and isinstance(given, Mapping) else None
        if pane is not None and not self._takes_glass(given, path, file):
            return
        written = (
            self._written_gradients(given, path, file)
            if lit and EXTENSION in extensions and pane is None
            else {}
        )
        if written is None:
            return
        if type_ == "fontFamily" and isinstance(given, Mapping) and TIGHT_LINES in given:
            self._fail(
                "tokens-shape",
                f"`{path}` carries `{TIGHT_LINES}`, which only a `typography` token takes: it "
                f"says that role's lines are set tight on purpose",
                file,
                path,
            )
            return
        self.flat[file][path] = _Token(
            path,
            type_,
            node["$value"],
            extensions,
            file,
            owner=self.label,
            prefix=self.shown,
            description=node.get("$description"),
            deprecated=node.get("$deprecated"),
            gradients=written,
            glass=pane,
        )

    def _takes_glass(self, given: Mapping[str, Any], path: str, file: str) -> bool:
        """Whether the token at `path`, which holds a glass in the capability's extension key,
        `given`, may: the brand's one glass, with nothing else there (DEC-100 point 1). Where not,
        it fails."""
        if path != glass.ROLE:
            said = f"holding `{glass.KEY}`, which the role `{glass.ROLE}` alone may hold"
        elif set(given) != {glass.KEY}:
            stray = min(set(given) - {glass.KEY})
            said = f"holding `{stray}` beside `{glass.KEY}`, which stands there alone"
        else:
            return True
        self._fail("tokens-shape", f"`{path}` carries `{EXTENSION}` {said}", file, path)
        return False

    def _written_gradients(
        self, given: Any, path: str, file: str
    ) -> dict[str, gradients.Written] | None:
        """The gradients the `color` token at `path` holds in the capability's extension key,
        `given` (DEC-095 point 1), each stop's colour a colour or an alias. None where what it
        holds is no such thing, which fails."""
        if not isinstance(given, Mapping) or not given or not set(given) <= set(gradients.KEYS):
            stray = sorted(set(given) - set(gradients.KEYS)) if isinstance(given, Mapping) else []
            held = f"holding `{stray[0]}`" if stray else "holding no gradient"
            self._fail(
                "tokens-shape",
                f"`{path}` carries `{EXTENSION}` {held}, where a `color` token holds "
                f"{' and '.join(f'`{key}`' for key in gradients.KEYS)} alone, beside its plain "
                f"colour",
                file,
                path,
            )
            return None
        found = {}
        for key in gradients.KEYS:
            if key not in given:
                continue
            try:
                found[key] = gradients.read(key, given[key])
                for place, (_, colour) in enumerate(found[key].stops, start=1):
                    if self._alias(colour) is None and _canonical_or_none("color", colour) is (
                        _INVALID
                    ):
                        raise ValueError(
                            f"has a stop {place} whose `color` is no {_SHAPES['color']}, and no "
                            f"alias of one"
                        )
            except ValueError as exc:
                self._fail("token-value", f"the `{key}` of `{path}` {exc}", file, path)
                return None
        return found

    def _picture(self, node: Mapping[str, Any], path: str, file: str) -> None:
        """The value of the picture role at `path` (DEC-025 point 4): an empty group, since
        DTCG has no type for a file, whose `$extensions` name the file by its bare name in
        the capability's extension key, `{"file": "<name>"}`, and alias nothing. It is kept
        as a token of the type `picture`, so it merges as a token does."""
        shape = (
            f"`{path}` is a picture role, so its value is an empty group whose `$extensions` "
            f'hold `{EXTENSION}` as `{{"file": "<name>"}}`'
        )
        stray = next((key for key in node if key not in _PICTURE_KEYS), None)
        extensions = node.get("$extensions")
        given = extensions.get(EXTENSION) if isinstance(extensions, Mapping) else None
        if stray is not None or not isinstance(given, Mapping) or set(given) != {"file"}:
            held = f", and it holds `{stray}`" if stray is not None else ""
            self._fail("picture-shape", f"{shape}{held}", file, path)
            return
        name = given["file"]
        if not pictures.is_bare_name(name):
            self._fail(
                pictures.NAME,
                f"`{path}` names `{name}`, which is no picture file's bare name: "
                f"{pictures.BARE_NAME}",
                file,
                path,
            )
            return
        self.flat[file][path] = _Token(
            path, PICTURE, name, {}, file, owner=self.label, prefix=self.shown
        )

    # resolution

    def _sources(
        self,
        order: tuple[tuple[str, str], ...],
        sets: Mapping[str, tuple[str, ...]],
        modifiers: Mapping[str, Mapping[str, tuple[str, ...]]],
        combination: Mapping[str, str],
        base: Brand | None,
    ) -> list[str]:
        """The brand's sources for `combination`, in resolution order. At a mode a modifier
        does not give, it takes the sources of the axis's default; in a brand built on
        another, none, so its base's values hold there (DEC-004 point 2)."""
        files: list[str] = []
        for kind, name in order:
            if kind == "sets":
                files.extend(sets[name])
                continue
            contexts, mode = modifiers[name], combination[name]
            if mode not in contexts and base is None:
                mode = self.scope.axes[name].default  # an axis of its own gives every mode
            files.extend(contexts.get(mode, ()))
        return files

    def _unexported(self, base: Brand) -> frozenset[str]:
        """The tokens of the brands along its chain that its base `base` does not export,
        since neither the base nor a brand below it gives one a value (`Brand.roles`). No
        alias of the brand's reaches one, open or not, as its aliases reach only what its
        base exports (DEC-004 point 6, DEC-044 point 2)."""
        along = {base.name, *base.along}
        exported = set(base.roles)
        return frozenset(
            path
            for path, library in self.scope.owner.items()
            if library in along and path not in exported
        )

    def _view(self, sources: list[str], base: Brand | None, key: str) -> _View:
        """The tokens of the combination `key` before aliases are resolved: the base's, or
        the roles' defaults without a base, then the brand's own sources in order, later
        winning (DEC-008 point 1). A role its base does not open keeps the base's token, a
        finding, but a token of the brand's own components, which it gives a value with no
        base opening it (DEC-044 point 1). A token at a role of a library whose roles the
        brand does not reach, or of another type than the role, stays private (DEC-008 point
        4)."""
        if base is None:
            merged = {
                path: _Token(path, role.type, default, {}, "", prefix=self.shown)
                for path, role in self.scope.roles.items()
                if (default := self.scope.written_default(path)) is not None
            }
            below: dict[str, dict[str, _Token]] = {}
            reaches: dict[str, frozenset[str]] = {}
            unexported: dict[str, frozenset[str]] = {}
        else:
            under = base._views[key]
            merged, below = dict(under.merged), under.private
            reaches, unexported = under.reaches, under.unexported
        own: dict[str, _Token] = {}
        for file in sources:
            for path, token in self.flat.get(file, {}).items():
                library = self.scope.owner.get(path)
                if (
                    library is None
                    or (library and library not in self.reached)
                    or (library and token.type not in (None, self.scope.roles[path].type))
                ):
                    own[path] = token
                elif base is None or path in base.opened or library == self.name:
                    merged[path] = token
                else:
                    why = (
                        f"does not name {self.scope.said(library)}, so it opens none of its roles"
                        if library and library not in base.reached
                        else "does not open it to the brand"
                    )
                    holds = (
                        "the base's value or the role's default" if library else "the base's value"
                    )
                    self._keep(
                        "role-not-open",
                        f"the brand gives `{path}` a value, but its base {base.said} {why}, so "
                        f"{holds} holds; it opens: {', '.join(sorted(base.opened)) or 'nothing'}",
                        where=path,
                        shown=token.shown,
                        fix=f"take `{path}` out of {token.file}",
                    )
        return _View(
            self._pruned(merged),
            merged,
            {**below, self.label: own},
            {**reaches, self.label: self.reached},
            {**unexported, self.label: self.unexported},
        )

    def _pruned(self, merged: Mapping[str, _Token]) -> dict[str, _Token]:
        """`merged` without each library role's default whose chain reaches no value: such
        a role has none under the brand (DEC-008 point 1)."""
        roles = dict(merged)
        while True:
            gone = [
                path
                for path, token in roles.items()
                if self._is_default(path, token)
                and (target := self._alias(token.value)) is not None
                and target not in roles
            ]
            if not gone:
                return roles
            for path in gone:
                del roles[path]

    def _is_default(self, path: str, token: _Token) -> bool:
        """Whether `token` is the default of a library's own role, which no brand writes."""
        return token.owner == "" and bool(self.scope.owner.get(path))

    def _resolve_combination(
        self, view: _View, key: str
    ) -> tuple[dict[str, _Resolved], dict[str, _Resolved]]:
        """Every role with a value in the combination `key`, resolved, and every private
        token of this brand; a base's private tokens are resolved only where an alias leads.
        A library role's default that leads to no value of its type leaves the role with
        none; a brand's value for it of another type is a finding, and gives it none."""
        self._check_paths(view)
        done: dict[tuple[str, str], _Resolved] = {}
        lit: dict[tuple[str, str], dict[str, gradients.Gradient]] = {}
        resolved: dict[str, _Resolved] = {}
        hidden: dict[str, _Resolved] = {}
        for path, token in view.roles.items():
            try:
                resolved[path] = self._lit(("", path), view, done, lit)
            except _Problem as problem:
                if not self._is_default(path, token):
                    self._fail_problem(problem)
        for path in view.private[self.label]:
            try:
                hidden[path] = self._lit((self.label, path), view, done, lit)
            except _Problem as problem:
                self._fail_problem(problem)
        for role in self.scope.foundations.roles.values():
            found = resolved.get(role.path)
            if role.path not in view.roles and role.type in UNOWED:
                continue
            if role.path not in view.roles:
                self._fail(
                    "role-missing",
                    f"the brand gives the role `{role.path}` no value in the combination `{key}`",
                    "",
                    role.path,
                )
            elif found is not None and found.type != role.type:
                self.fatal.append(
                    self._finding(
                        "role-type",
                        f"the role `{role.path}` is of type `{role.type}`, but the brand gives "
                        f"it a `{found.type}` in the combination `{key}`",
                        where=role.path,
                        shown=view.roles[role.path].shown,
                    )
                )
        for path, found in list(resolved.items()):
            role = self.scope.roles.get(path)
            if role is None or not self.scope.owner[path] or found.type == role.type:
                continue
            del resolved[path]
            token = view.roles[path]
            if token.owner == self.label:
                self._keep(
                    "library-token",
                    f"`{path}`, a role of `{self.scope.owner[path]}` of type `{role.type}`, is "
                    f"given a `{found.type}` in the combination `{key}`, so it gives the role "
                    f"no value",
                    where=path,
                    shown=token.shown,
                )
        return resolved, hidden

    def _check_paths(self, view: _View) -> None:
        shared_groups = set(self.scope.top_groups)
        tokens = {
            path: token for path, token in view.roles.items() if not self._is_default(path, token)
        }
        tokens.update(view.private[self.label])
        for path, token in tokens.items():
            if (
                token.owner == self.label
                and path.split(".")[0] in shared_groups
                and path not in self.scope.foundations.roles
            ):
                self._fail(
                    "token-shared-group",
                    f"`{path}` lies in the shared group `{path.split('.')[0]}` but is no shared "
                    f"role; a brand's own tokens lie in groups of their own",
                    token.file,
                    path,
                )
            for other in tokens:
                if other.startswith(f"{path}."):
                    self.fatal.append(
                        self._finding(
                            "tokens-shape",
                            f"`{path}` is a token in one file and a group in another",
                            where=path,
                            shown=token.shown,
                        )
                    )
                    break

    def _resolve(
        self,
        ref: tuple[str, str],
        view: _View,
        done: dict[tuple[str, str], _Resolved],
        chain: tuple[tuple[str, str], ...],
    ) -> _Resolved:
        """The value of the token `ref` names: `("", <role>)` for an exported role,
        `(<library>, <path>)` for a library's private token."""
        if ref in done:
            return done[ref]
        scope, path = ref
        token = view.private[scope][path] if scope else view.roles[path]
        if ref in chain:
            loop = " → ".join(step for _, step in (*chain[chain.index(ref) :], ref))
            raise _Problem("alias-loop", f"the aliases make a loop: {loop}", token.shown, path)
        chain = (*chain, ref)
        target = self._alias(token.value)
        if target is not None:
            found = self._resolve(self._target(token, target, path, view), view, done, chain)
            if found.type == PICTURE:
                raise _Problem(
                    "alias-type",
                    f"`{path}` aliases `{target}`, a picture role, whose value is a group no "
                    f"token aliases",
                    token.shown,
                    path,
                )
            if token.type is not None and token.type != found.type:
                raise _Problem(
                    "alias-type",
                    f"`{path}` is of type `{token.type}` but aliases `{target}`, of type "
                    f"`{found.type}`",
                    token.shown,
                    path,
                )
            done[ref] = found
            return found
        if token.type is None:
            raise _Problem(
                "token-type",
                f"`{path}` has no `$type`, and its group gives none",
                token.shown,
                path,
            )
        if token.type == PICTURE:
            value = token.value  # the file's bare name, read with its group (`_picture`)
        elif token.type == "typography":
            value = self._typography(token, view, done, chain)
        elif token.type == shadows.SHADOW:
            value = self._shadow(token, view, done, chain)
        else:
            value = _canonical(token.type, token.value, token.shown, path)
        found = _Resolved(token.type, value)
        done[ref] = found
        return found

    def _lit(
        self,
        ref: tuple[str, str],
        view: _View,
        done: dict[tuple[str, str], _Resolved],
        lit: dict[tuple[str, str], dict[str, gradients.Gradient]],
    ) -> _Resolved:
        """The value of the token `ref` names (`_resolve`), with the gradients and the glass beside
        it."""
        found = self._resolve(ref, view, done, ())
        held = self._gradients(ref, view, done, lit)
        pane = self._glass(ref, view, done)
        return replace(found, gradients=held, glass=pane) if held or pane else found

    def _glass(
        self, ref: tuple[str, str], view: _View, done: dict[tuple[str, str], _Resolved]
    ) -> glass.Glass | None:
        """The glass of the token `ref` names, which resolves: its own, or that of the token it
        aliases, unless its fill takes a gradient of its own (DEC-100 point 2)."""
        scope, path = ref
        token = view.private[scope][path] if scope else view.roles[path]
        if token.glass is None:
            target = self._alias(token.value)
            if target is None or gradients.FILL in token.gradients:
                return None
            return self._glass(self._target(token, target, path, view), view, done)

        def value_of(type_: str, raw: Any, member: str) -> Any:
            return self._member(token, type_, raw, f"{glass.KEY}.{member}", view, done, ())

        plain = self._resolve(ref, view, done, ())
        try:
            if plain.type == "color" and plain.value["alpha"] < 1:
                raise ValueError("lies beside a see-through colour, and its plain colour is opaque")
            return glass.resolved(token.glass, value_of)
        except ValueError as exc:
            raise _Problem(
                "token-value", f"the `{glass.KEY}` of `{path}` {exc}", token.shown, path
            ) from exc

    def _gradients(
        self,
        ref: tuple[str, str],
        view: _View,
        done: dict[tuple[str, str], _Resolved],
        lit: dict[tuple[str, str], dict[str, gradients.Gradient]],
    ) -> dict[str, gradients.Gradient]:
        """The gradients of the token `ref` names, which resolves: its own, and of each key it
        does not hold, that of the token it aliases (DEC-095 point 1). A stop that aliases a
        colour takes its plain colour, so a stop may name its own token's."""
        if ref in lit:
            return lit[ref]
        scope, path = ref
        token = view.private[scope][path] if scope else view.roles[path]
        target = self._alias(token.value)
        found: dict[str, gradients.Gradient] = {}
        if target is not None and token.glass is None:  # glass holds no gradient, its own or not
            found.update(self._gradients(self._target(token, target, path, view), view, done, lit))
        if token.gradients and self._resolve(ref, view, done, ()).type != "color":
            raise _Problem(
                "tokens-shape",
                f"`{path}` carries a gradient, which only a colour takes",
                token.shown,
                path,
            )
        for key, written in token.gradients.items():
            where = f"{path}.{key}"

            def colour_of(value: Any, where: str = where) -> gradients.Colour:
                led = self._alias(value)
                if led is None:
                    return _canonical("color", value, token.shown, where)
                stop = self._resolve(self._target(token, led, where, view), view, done, ())
                if stop.type != "color":
                    raise _Problem(
                        "alias-type",
                        f"a stop of `{where}` must be a `color`, but aliases a `{stop.type}`",
                        token.shown,
                        path,
                    )
                return stop.value

            found[key] = written.resolved(colour_of)
        lit[ref] = found
        return found

    def _target(self, token: _Token, target: str, where: str, view: _View) -> tuple[str, str]:
        """Where an alias in `token`, at `where`, leads (`_target_in`)."""
        return _target_in(self.scope, token, target, where, view)

    def _typography(
        self,
        token: _Token,
        view: _View,
        done: dict[tuple[str, str], _Resolved],
        chain: tuple[tuple[str, str], ...],
    ) -> dict[str, Any]:
        raw = token.value
        if not isinstance(raw, Mapping) or set(raw) != set(TYPOGRAPHY):
            raise _Problem(
                "token-value",
                f"`{token.path}` is a typography, which holds exactly {', '.join(TYPOGRAPHY)}",
                token.shown,
                token.path,
            )
        return {
            member: self._member(token, type_, raw[member], member, view, done, chain)
            for member, type_ in TYPOGRAPHY.items()
        }

    def _shadow(
        self,
        token: _Token,
        view: _View,
        done: dict[tuple[str, str], _Resolved],
        chain: tuple[tuple[str, str], ...],
    ) -> shadows.Layers:
        """The layers of a shadow, each member's alias followed (DEC-098 point 1)."""

        def value_of(type_: str, raw: Any, member: str) -> Any:
            return self._member(token, type_, raw, member, view, done, chain)

        try:
            return shadows.resolved(token.value, value_of)
        except ValueError as exc:
            message = f"the shadow `{token.path}` {exc}"
            raise _Problem("token-value", message, token.shown, token.path) from exc

    def _member(
        self,
        token: _Token,
        type_: str,
        raw: Any,
        member: str,
        view: _View,
        done: dict[tuple[str, str], _Resolved],
        chain: tuple[tuple[str, str], ...],
    ) -> Any:
        """The value of `type_` that `raw`, one `member` of a token's value, gives or aliases."""
        target = self._alias(raw)
        where = f"{token.path}.{member}"
        if target is None:
            return _canonical(type_, raw, token.shown, where)
        found = self._resolve(self._target(token, target, where, view), view, done, chain)
        if found.type != type_:
            raise _Problem(
                "alias-type",
                f"`{where}` must be a `{type_}`, but aliases a `{found.type}`",
                token.shown,
                token.path,
            )
        return found.value

    @staticmethod
    def _alias(value: Any) -> str | None:
        match = _ALIAS.match(value) if isinstance(value, str) else None
        return match.group(1) if match else None

    # checks across combinations

    def _check_value_axes(
        self,
        axes: Mapping[str, Axis],
        views: Mapping[str, _View],
        resolved: Mapping[str, Mapping[str, _Resolved]],
        hidden: Mapping[str, Mapping[str, _Resolved]],
    ) -> None:
        """A value axis of the brand's `axes` changes only colours, a shadow's among them, and
        gives a shadow in each of its modes or in none (DEC-098 point 2). A library's role its
        library leaves at its defaults changes only as the roles they alias do, which are
        judged themselves."""
        for key in resolved:
            combination = keys.parse_key(key, axes)
            for axis in axes.values():
                if axis.kind != "value" or combination[axis.name] == axis.default:
                    continue
                at_default = keys.key_of({**combination, axis.name: axis.default}, axes)
                for values, before in (
                    (resolved[key], resolved[at_default]),
                    (hidden[key], hidden[at_default]),
                ):
                    for path in sorted(set(values) | set(before)):
                        one, other = values.get(path), before.get(path)
                        if one == other:
                            continue
                        if (
                            values is resolved[key]
                            and self.scope.owner.get(path)
                            and not self._reached(path, views[key])
                            and not self._reached(path, views[at_default])
                        ):
                            continue
                        type_ = (
                            one.type if one is not None else other.type if other is not None else ""
                        )
                        if type_ in VALUE_AXIS_TYPES:
                            continue
                        code, changed = "value-axis-changes-size", f"`{path}`, a `{type_}`"
                        if type_ == shadows.SHADOW:
                            given = [None if e is None else e.value for e in (other, one)]
                            moved = shadows.moved(*given)
                            if moved is None:
                                continue
                            code = "shadow-role-modes" if None in given else code
                            changed = f"{changed}: {moved}"
                        self._fail(
                            code,
                            f"the value axis `{axis.name}` may change only colours and "
                            f"pictures, but its mode "
                            f"`{combination[axis.name]}` changes {changed}, in the "
                            f"combination `{key}`",
                            "",
                            path,
                        )

    def _reached(self, path: str, view: _View) -> bool:
        """Whether a value a brand of the chain gives a library's own role reaches the role
        at `path` in `view`: it or a library role along its chain of defaults (DEC-008
        point 6). A role that follows its defaults to a shared role is its library's."""
        seen: set[str] = set()
        while self.scope.owner.get(path) and path not in seen:
            seen.add(path)
            token = view.roles.get(path)
            if token is None:
                return False
            if not self._is_default(path, token):
                return True
            path = self._alias(token.value) or ""
        return False

    def _library_of(self, path: str) -> tuple[str, str]:
        """The library a brand's token at `path` lies under, and the group it lies in: the
        library's name, its own roles' group, or `component.<library>`, where the tokens of
        its components lie, the brand's own components' under its own name (DEC-008 point
        4, DEC-044 point 1). None, as "", for a token under `component` alone."""
        segments = path.split(".")
        if segments[0] != COMPONENT:
            return segments[0], segments[0]
        if len(segments) < 2:
            return "", ""
        return segments[1], f"{COMPONENT}.{segments[1]}"

    def _reach_of(self, library: str) -> str:
        """How the brand reaches the roles of `library`, one of `reached`, in words."""
        if library == self.name:
            return "the brand holds the components whose tokens lie there"
        if library in self.named:
            return f"the brand names {self.scope.said(library)}"
        return f"{self.scope.said(library)} is a brand along its chain"

    def _check_library_tokens(self) -> None:
        """Each of the brand's tokens under the name of a library of the scope, or under
        `component.<library>` (DEC-008 point 4, DEC-035 point 7, DEC-044 points 1 to 4):
        where the brand reaches the library's roles, one that is none of its roles or of its
        components' tokens, or is of another type, is a finding; where it does not, the token
        stays private and asks for attention. A brand reaches its own components' tokens, and
        those of each brand along its chain, whether or not it names that brand, and naming a
        brand outside its chain reaches nothing. The foundations are judged under
        `component.foundations` alone, since they have no own roles. Format 1 reads no
        brand's own roles, so a token under the brand's own name, outside `component`, is
        private and asks nothing, and every token under the name of a brand along its chain,
        outside `component`, names none of its roles."""
        for file, tokens in sorted(self.flat.items()):
            for path, token in tokens.items():
                library, group = self._library_of(path)
                declared = self.scope.libraries.get(library)
                under_tokens = group != library
                if declared is None or not (under_tokens or declared.own):
                    continue
                if library == self.name and not under_tokens:
                    continue  # until the capability reads a brand's own roles (DEC-044 point 1)
                role = (declared.tokens if under_tokens else declared.roles).get(path)
                theirs = "its components' tokens" if under_tokens else "its roles"
                said = self.scope.said(library)
                said_version = self.scope.said_label(declared.label)
                if library not in self.reached and declared.brand:
                    self._keep(
                        "library-token-private",
                        f"`{path}` lies under `{group}`, of the brand "
                        f"{said_version}, which is "
                        f"neither this brand nor one along its chain: the brand does not reach "
                        f"its roles, whether or not it names it, so the token stays private and "
                        f"gives {said} nothing",
                        file,
                        path,
                        ATTENTION,
                        fix=f"move `{path}` to a group of the brand's own: only {said} and "
                        f"the brands built on it give {theirs} values",
                        who=f"the releaser of the brand {self.scope.said(self.name)}",
                    )
                elif library not in self.reached:
                    self._keep(
                        "library-token-private",
                        f"`{path}` lies under `{group}`, which the brand does not name, by the "
                        f"major of {said_version}, among the libraries it "
                        f"builds on, so it stays private and gives {said} nothing",
                        file,
                        path,
                        ATTENTION,
                        fix=f"name {said} in `builds-on` to give {theirs} values, or move "
                        f"`{path}` to a group of the brand's own",
                        who=f"the releaser of the brand {self.scope.said(self.name)}",
                    )
                elif role is None and declared.brand and not under_tokens:
                    self._keep(
                        "library-token",
                        f"`{path}` lies under `{group}`, and {self._reach_of(library)}, but it is "
                        f"none of its roles, since the capability reads no brand's own roles: a "
                        f"token there gives one of them a value, and the brand's private tokens "
                        f"lie in groups of its own",
                        file,
                        path,
                    )
                elif role is None:
                    self._keep(
                        "library-token",
                        f"`{path}` lies under `{group}`, and {self._reach_of(library)}, but it "
                        f"is none of {theirs}: a token there gives one of them a value, and the "
                        f"brand's private tokens lie in groups of its own",
                        file,
                        path,
                    )
                elif token.type is not None and token.type != role.type:
                    noun = "component token" if under_tokens else "role"
                    self._keep(
                        "library-token",
                        f"`{path}` is of type `{token.type}`, but the {noun} `{path}` of "
                        f"{said} is of type `{role.type}`, so it gives the {noun} no value",
                        file,
                        path,
                    )

    def _check_library_roles(
        self, resolved: Mapping[str, Mapping[str, _Resolved]], base: Brand | None
    ) -> None:
        """A brand that names a library gives each of its roles without a default a value
        in every combination (DEC-008 point 4). Where its base names the library and leaves
        the role with none too, the finding is the base's."""
        for path, role in sorted(self.scope.roles.items()):
            library = self.scope.owner[path]
            if not library or library not in self.named or role.default is not None:
                continue
            missing = [key for key, values in resolved.items() if path not in values]
            if base is not None and library in base.named:
                missing = [key for key in missing if path in base._resolved[key]]
            if not missing:
                continue
            where = (
                "in any combination"
                if len(missing) == len(resolved)
                else "in the combination"
                + ("s " if len(missing) > 1 else " ")
                + ", ".join(f"`{key}`" for key in missing)
            )
            self._keep(
                "library-role-missing",
                f"the brand names {self.scope.said(library)}, and gives its role `{path}`, which "
                f"has no default, "
                f"no value {where}",
                "",
                path,
                fix=f"give `{path}` a value in every combination",
            )

    def _check_pictures(self) -> None:
        """Each file the brand's own picture values name, judged as any picture file is
        (DEC-025 points 2, 5 and 9): found by its exact name as version control lists the
        version's `pictures/`, no link, its bytes committed and of an encoding read. Each
        finding lies in the version. A base's values are its base's to judge."""
        folder = self.picture_folder
        for file, tokens in sorted(self.flat.items()):
            for path, token in sorted(tokens.items()):
                if token.type == PICTURE:
                    judged = folder.judge(
                        token.value,
                        named=f"the picture role `{path}`",
                        file=f"{self.shown}{file}",
                        where=path,
                    )
                    self.kept.extend(judged.findings)

    def _given(
        self,
        views: Mapping[str, _View],
        resolved: Mapping[str, Mapping[str, _Resolved]],
        base: Brand | None,
    ) -> dict[str, dict[str, GivenPicture]]:
        """The file each picture role takes in each combination, by its key: the one its
        token there names, in the `pictures/` of the brand version that writes the token,
        this one or a base below it, since a picture role aliases nothing (DEC-025 point 4)."""
        folders = {self.label: self.folder}
        below = base
        while below is not None:
            folders[below.label] = below.folder
            below = below.base
        given: dict[str, dict[str, GivenPicture]] = {}
        for key, values in resolved.items():
            given[key] = {}
            for path, found in values.items():
                owner = views[key].roles[path].owner
                if found.type == PICTURE and owner in folders:
                    given[key][path] = GivenPicture(found.value, owner, folders[owner])
        return given

    def _check_given(
        self,
        axes: Mapping[str, Axis],
        given: Mapping[str, Mapping[str, GivenPicture]],
        base: Brand | None,
    ) -> None:
        """Within one key over the size axes, a picture role takes a file in every
        combination of the value axes or in none, and the files it takes there share one
        proportion of width to height (DEC-025 point 4), so one scene draws its image alike
        in every value mode. Judged where the brand's own values take part; where its base's
        alone do, the base's own check says so. A file that cannot be read has its own
        finding, and takes no part in the proportion."""
        by_size: dict[str, list[str]] = {}
        for key in given:
            combination = keys.parse_key(key, axes)
            sized = {name: mode for name, mode in combination.items() if axes[name].kind == "size"}
            by_size.setdefault(keys.key_of(sized, axes), []).append(key)
        for path in sorted(self.pictures):
            for size, group in by_size.items():
                files = {key: given[key][path] for key in group if path in given[key]}
                if not any(each.library == self.label for each in files.values()):
                    continue
                at = "" if size == keys.DEFAULT_KEY else f" at `{size}`"
                if len(files) < len(group):
                    some = ", ".join(f"`{key}`" for key in group if key in files)
                    none = ", ".join(f"`{key}`" for key in group if key not in files)
                    self._keep(
                        "picture-role-modes",
                        f"the brand gives the picture role `{path}` a file in {some}, and none "
                        f"in {none}: within one key over the size axes, a picture role takes a "
                        f"file in every combination of the value axes, or in none",
                        "",
                        path,
                        fix=f"give `{path}` a file in every combination of the value axes{at}, "
                        f"or in none",
                    )
                self._check_proportion(path, at, files, base)

    def _check_proportion(
        self, path: str, at: str, files: Mapping[str, GivenPicture], base: Brand | None
    ) -> None:
        """The files the picture role at `path` takes in the combinations of one key over
        the size axes, `files` by key, share one proportion of width to height: a dark logo
        may hold twice the pixels, never another shape (DEC-025 point 4)."""
        shapes: dict[tuple[int, int], list[str]] = {}
        seen: set[GivenPicture] = set()
        for key, each in files.items():
            if each in seen:
                continue
            seen.add(each)
            if each.library == self.label or base is None:
                read = self.picture_folder.judge(each.name, named="", file="", where="").picture
            else:
                read = base.picture_of(each).picture
            if read is None or read.width <= 0 or read.height <= 0:
                continue
            divisor = math.gcd(read.width, read.height)
            shape = (read.width // divisor, read.height // divisor)
            shapes.setdefault(shape, []).append(
                f"`{each.name}`, {read.width} × {read.height} pixels, in `{key}`"
            )
        if len(shapes) < 2:
            return
        said = "; ".join(said for held in shapes.values() for said in held)
        self._keep(
            "picture-role-proportion",
            f"the picture role `{path}` takes files of {len(shapes)} proportions of width to "
            f"height{at}: {said}. The files a picture role takes over the value axes share one "
            f"proportion, since an image's height may come from it",
            "",
            path,
            fix=f"save each file `{path}` takes{at} at one proportion of width to height: a "
            f"mode's file may hold more pixels, never another shape",
        )

    def _check_open(self, raw: Any, base: Brand | None) -> tuple[tuple[str, ...], frozenset[str]]:
        """The open roles as `open` lists them, and the roles they open: those each entry
        names of the shared roles and the roles of the libraries whose roles the brand
        reaches, narrowed to those its base opens to it and the tokens of the brand's own
        components, which no base holds (DEC-004 point 6, DEC-008 point 4, DEC-044 points 1
        and 2). An entry that names a role of a brand outside its chain opens nothing, and
        fails, whether or not the brand names that brand (DEC-044 point 3)."""
        if not isinstance(raw, list):
            self._keep("open-shape", "`open` is not a list of roles", "library.yaml", "open")
            return (), frozenset()
        openable = {
            path
            for path, library in self.scope.owner.items()
            if not library or library in self.reached
        }
        added = frozenset(path for path in openable if self.scope.owner[path] == self.name)
        open_to_it = base.opened | added if base is not None else frozenset(openable)
        opened: set[str] = set()
        for entry in raw:
            named = {
                path
                for path in openable
                if is_token_path(entry) and (path == entry or path.startswith(f"{entry}."))
            }
            if not named:
                library = self.scope.owner.get(
                    next(
                        (
                            path
                            for path in sorted(self.scope.roles)
                            if is_token_path(entry)
                            and (path == entry or path.startswith(f"{entry}."))
                        ),
                        "",
                    )
                )
                self._keep("open-unknown", self._unknown(entry, library), "library.yaml", "open")
                continue
            closed = sorted(named - open_to_it)
            if closed and base is not None:
                self._keep(
                    "open-wider",
                    f"the open role `{entry}` opens {', '.join(f'`{p}`' for p in closed)}, which "
                    f"its base {base.said} does not open to it: a brand opens only roles open "
                    f"to it, and the tokens of its own components",
                    "library.yaml",
                    "open",
                    fix=f"take `{entry}` out of `open`, or name only roles {base.said} opens",
                )
            opened |= named & open_to_it
        return tuple(entry for entry in raw if isinstance(entry, str)), frozenset(opened)

    def _unknown(self, entry: str, library: str | None) -> str:
        """Why the open role `entry` opens nothing, `library` holding a role it names, if
        any: a library whose roles the brand does not reach, or no role at all."""
        declared = self.scope.libraries.get(library) if library else None
        if declared is not None and declared.brand:
            return (
                f"the open role `{entry}` names roles of {self.scope.said(library)}, a brand that "
                f"is neither "
                f"this brand nor one along its chain, whose roles it does not reach, whether or "
                f"not it names it, so it opens none of them"
            )
        if library:
            return (
                f"the open role `{entry}` names roles of {self.scope.said(library)}, which the "
                f"brand does not "
                f"name among the libraries it builds on, so it opens none of them"
            )
        return f"the open role `{entry}` names no role the brand exports, nor a group of them"

    def _read_fonts(
        self,
        resolved: Mapping[str, Mapping[str, _Resolved]],
        hidden: Mapping[str, Mapping[str, _Resolved]],
        base: Brand | None,
    ) -> dict[str, Path | None]:
        """The file of each font family, the base's first, then the brand's own; a family
        a value names with no file is a finding, unless the base names it too, whose
        finding it is."""
        fonts: dict[str, Path | None] = dict(base._fonts) if base is not None else {}
        declared: dict[str, tuple[Any, str, str]] = {}
        for file, tokens in self.flat.items():
            for path, token in tokens.items():
                extension = token.extensions.get(EXTENSION)
                if extension is None or token.type != "fontFamily":
                    continue  # a typography token's is its word, a colour's its gradients
                if (
                    not isinstance(extension, Mapping)
                    or set(extension) != {"files", "measure"}
                    or extension["measure"] not in MEASURES
                    or not isinstance(extension["files"], Mapping)
                ):
                    self._keep(
                        "font-shape",
                        f"`{EXTENSION}` on `{path}` must hold `files` and `measure` "
                        f"({', '.join(MEASURES)})",
                        file,
                        path,
                    )
                    continue
                for family, where in extension["files"].items():
                    if family in declared and declared[family][0] != where:
                        self._keep(
                            "font-shape", f"the family `{family}` is given two files", file, path
                        )
                        continue
                    declared[family] = (where, file, path)
        for family, (where, file, path) in declared.items():
            fonts[family] = self._font_path(family, where, file, path)
        named = _families(resolved, hidden)
        if base is not None:
            named -= _families(base._resolved, base._hidden)
        for family in sorted(named - set(fonts)):
            self._keep(
                "font-missing",
                f"the font family `{family}` has no file: name one in `{EXTENSION}` `files` on "
                f"its font token",
                "",
                family,
            )
        return fonts

    def _font_path(self, family: str, where: Any, file: str, path: str) -> Path | None:
        if (
            isinstance(where, Mapping)
            and set(where) == {"hash"}
            and _HASH.match(str(where["hash"]))
        ):
            found = self._held_font(where["hash"])
            if found is None:
                self._keep(
                    "font-missing",
                    f"the font family `{family}` names the file {where['hash']}, which the "
                    f"location's `fonts/` does not hold",
                    file,
                    path,
                )
            return found
        if isinstance(where, str):
            posix = PurePosixPath(where)
            if not posix.is_absolute() and ".." not in posix.parts and "\\" not in where:
                target = self.folder / where
                if not target.is_file():
                    self._keep(
                        "font-missing",
                        f"the font family `{family}` names `{where}`, which the brand's version "
                        f"folder does not hold",
                        file,
                        path,
                    )
                return target
        self._keep(
            "font-shape",
            f"the file of the font family `{family}` is neither a path within the brand's "
            f'version folder nor `{{"hash": "sha256:<hex>"}}`',
            file,
            path,
        )
        return None

    def _held_font(self, wanted: str) -> Path | None:
        if self.fonts_folder is None or not self.fonts_folder.is_dir():
            return None
        for candidate in sorted(self.fonts_folder.iterdir()):
            if candidate.is_file() and not candidate.is_symlink():
                if f"sha256:{hashlib.sha256(candidate.read_bytes()).hexdigest()}" == wanted:
                    return candidate
        return None

    def _check_pairs(
        self,
        views: Mapping[str, _View],
        resolved: Mapping[str, Mapping[str, _Resolved]],
        base: Brand | None,
    ) -> None:
        """Each pair of the scope in every combination; a combination where the pair is as
        its base gives it is the base's to report. A library's pair is judged only where
        the brand's values reach it, and then in every combination where both its roles
        have a value; at its defaults it is its library's (DEC-008 point 6).

        The upper colour is read plain. Over a gradient, the pair fails where the plain
        colour fails, or where no colour the gradient runs through passes, and where only
        some fall short the version states the weakest ratio as a fact. One with a
        translucent colour is left to the check as drawn, as a translucent plain colour is
        (DEC-095 point 6)."""
        for pair in self.scope.pairs:
            roles = (pair.text, pair.under)
            if any(self.scope.owner.get(r) for r in roles) and not any(
                self._reached(r, view) for r in roles for view in views.values()
            ):
                continue
            for key, values in resolved.items():
                if pair.text not in values or pair.under not in values:
                    continue
                text, under = values[pair.text].value, values[pair.under].value
                held = gradients.of(values[pair.under].gradients)
                below = base._resolved[key] if base is not None else {}
                if (
                    pair.text in below
                    and pair.under in below
                    and (text, under) == (below[pair.text].value, below[pair.under].value)
                    and held == gradients.of(below[pair.under].gradients)
                ):
                    continue
                clear = gradient_contrast.see_through(pair.under, values[pair.under].colour)
                if clear is not None:
                    said, mended = clear
                    self._keep(
                        "pair-translucent",
                        f"{said} in the combination `{key}`, so the contrast of "
                        f"`{pair.text}` on it depends on what lies under it",
                        "",
                        pair.under,
                        level=ATTENTION,
                        fix=f"give {mended} an opaque colour in `{key}`, or judge the contrast "
                        f"where it is drawn",
                        who=f"the releaser of the brand {self.scope.said(self.name)}",
                    )
                    held = None
                if under["alpha"] < 1:
                    continue
                ratio = contrast_ratio(text, under)
                if ratio < pair.minimum:
                    self._keep(
                        "pair-contrast",
                        f"`{pair.text}` on `{pair.under}` has the contrast {ratio:.2f} in the "
                        f"combination `{key}`, below the {pair.minimum} its level "
                        f"`{pair.level}` needs",
                        "",
                        pair.text,
                    )
                elif held is not None:
                    short = gradient_contrast.pair_shortfall(pair, key, text, held)
                    if short is not None:
                        found = self.stated if short.level == FACT else self.kept
                        found.append(replace(short, file=self.shown, library=self.label))

    def _check_order(
        self,
        resolved: Mapping[str, Mapping[str, _Resolved]],
        base: Brand | None,
    ) -> None:
        """An order's ends in every combination, where the foundations declare them (DEC-004
        point 8, DEC-032 point 2), at their defaults as at a brand's values: the order's
        text lies on one side of both ends, and the first end contrasts with the page's
        ground at least as much as the last. A combination where the four colours, their
        gradients among them, are as the base gives them is the base's to report, and one
        whose ground is translucent is not measured. The order's text on each end is a
        declared pair, which `_check_pairs` measures."""
        order = self.scope.foundations.order
        if order is None:
            return
        named = (order.first, order.last, order.text, order.ground)
        for key, values in resolved.items():
            if any(path not in values for path in named):
                continue
            colours = [values[path].colour for path in named]
            below = base._resolved[key] if base is not None else {}
            if all(path in below for path in named) and colours == [
                below[path].colour for path in named
            ]:
                continue
            first, last, text, ground = colours
            if ground["alpha"] < 1 or not gradients.opaque(ground):
                continue
            self._check_text_side(order, key, (first, last), text, ground)
            self._check_first_end(order, key, first, last, ground)

    def _check_text_side(
        self,
        order: Order,
        key: str,
        ends: tuple[Mapping[str, Any], Mapping[str, Any]],
        text: Mapping[str, Any],
        ground: Mapping[str, Any],
    ) -> None:
        """The order's text lighter than both ends, or darker than both, by WCAG's relative
        luminance, each end laid over the ground and the text over each end, as drawn: an
        end's plain colour, and every colour its gradient runs through (DEC-095 point 6).
        Else a step between the ends may come as light as the text."""
        sides = [gradient_contrast.sides(text, end, ground) for end in ends]
        every = [side for found in sides for side in found]
        if all(side > 0 for side in every) or all(side < 0 for side in every):
            return
        said = " and ".join(
            f"{gradient_contrast.compared(found)} `{role}`"
            for found, role in zip(sides, (order.first, order.last), strict=True)
        )
        self._keep(
            "order-text-between",
            f"`{order.text}` is {said} in the combination `{key}`, so a step between the ends "
            f"may come as light as it: an order's text is lighter than both its ends, or darker "
            f"than both",
            "",
            order.text,
            fix=f"give `{order.text}` a colour lighter than both ends in `{key}`, or darker than "
            f"both",
        )

    def _check_first_end(
        self,
        order: Order,
        key: str,
        first: Mapping[str, Any],
        last: Mapping[str, Any],
        ground: Mapping[str, Any],
    ) -> None:
        """The first end's contrast with the page's ground at least the last's, by WCAG's
        ratio, each end laid over the ground, and each of the three read from its average
        colour where it has a gradient (DEC-095 point 6). Equal ends pass."""
        first, last, ground = (gradients.average_of(each) for each in (first, last, ground))
        stands_first, stands_last = contrast_ratio(first, ground), contrast_ratio(last, ground)
        if stands_first >= stands_last or math.isclose(stands_first, stands_last):
            return
        self._keep(
            "order-first-weaker",
            f"`{order.first}` has the contrast {stands_first:.2f} with `{order.ground}`, the "
            f"page's ground, in the combination `{key}`, below the {stands_last:.2f} of "
            f"`{order.last}`: an order's first end stands out at least as much as its last",
            "",
            order.first,
            fix=f"swap the colours of the two ends in `{key}`, or move `{order.first}` further "
            f"from `{order.ground}`",
        )


def _target_in(
    scope: Scope, token: _Token, target: str, where: str, view: _View
) -> tuple[str, str]:
    """Where an alias in `token`, at `where`, leads: a role, or a private token of the
    library that writes `token` (DEC-004 point 6). A brand's token reaches a library's
    role only where that brand reaches the library's roles: names it, is it, or has it
    along its chain, and a token of a brand along its chain only where its base exports
    it, open or not; a default reaches any role (DEC-008 point 4, DEC-044 point 2). Raises
    _Problem for an alias into another library's private token, into a token of a brand
    along the chain that the base does not export, or one that leads nowhere."""
    library = scope.owner.get(target)
    if target in view.private.get(token.owner, {}) and (
        target not in view.roles or (library and library not in view.reaches[token.owner])
    ):
        return (token.owner, target)
    if target in view.roles and (
        not library or token.owner == "" or library in view.reaches[token.owner]
    ):
        if token.owner and target in view.unexported[token.owner]:
            raise _Problem(
                "alias-private",
                f"`{where}` aliases `{target}`, a token of the brand {scope.said(library)} "
                f"along its chain that its base does not export, since neither the base nor a "
                f"brand below it gives it a value: a brand aliases only the roles its base "
                f"exports, open or not",
                token.shown,
                token.path,
            )
        return ("", target)
    if library and token.owner:
        declared = scope.libraries.get(library)
        owner = scope.said_label(token.owner)
        why = (
            "which has no value under the brand"
            if library in view.reaches[token.owner]
            else f"a brand that is neither {owner} nor one along its chain, so it does not "
            f"reach its roles"
            if declared is not None and declared.brand
            else f"which {owner} does not name among the libraries it builds on"
        )
        raise _Problem(
            "alias-dangling",
            f"`{where}` aliases `{target}`, a role of {scope.said(library)}, {why}",
            token.shown,
            token.path,
        )
    holder = next(
        (owner for owner, held in view.private.items() if target in held),
        None,
    )
    if holder is not None:
        raise _Problem(
            "alias-private",
            f"`{where}` aliases `{target}`, which {scope.said_label(holder)} keeps private: a "
            f"brand aliases only the roles its base exports",
            token.shown,
            token.path,
        )
    raise _Problem(
        "alias-dangling",
        f"`{where}` aliases `{target}`, which the brand does not hold",
        token.shown,
        token.path,
    )


def _followed(
    scope: Scope,
    token: _Token,
    view: _View,
    seen: set[tuple[str, str]],
    target: str | None = None,
) -> _Token:
    """The token an alias in `token` leads to in `view`, `target` or else the one its value
    names, as resolution follows it (`_target_in`). Raises _Problem where it leads nowhere,
    or back to a token `seen` holds."""
    target = target if target is not None else _alias_of(token.value)
    if target is None:
        raise _Problem("token-value", f"`{token.path}` aliases nothing", token.shown, token.path)
    ref = _target_in(scope, token, target, token.path, view)
    if ref in seen:
        raise _Problem("alias-loop", f"the aliases of `{token.path}` loop", token.shown, token.path)
    seen.add(ref)
    library, path = ref
    return view.private[library][path] if library else view.roles[path]


def _holds_beside_a_colour(given: Any) -> bool:
    """Whether the capability's extension on a token of no type of its own, `given`, holds a
    gradient or a glass, which only a colour takes: resolution finds the type it aliases."""
    return isinstance(given, Mapping) and bool(set(given) & {*gradients.KEYS, glass.KEY})


def _tight(given: Any) -> bool:
    """Whether the capability's extension on a typography token, `given`, says its lines are
    set tight on purpose: `tight-lines: true` alone (DEC-053 point 4)."""
    return isinstance(given, Mapping) and set(given) == {TIGHT_LINES} and given[TIGHT_LINES] is True


def _families(*maps: Mapping[str, Mapping[str, _Resolved]]) -> set[str]:
    """The font families the resolved values name, in any combination."""
    named: set[str] = set()
    for resolved in maps:
        for values in resolved.values():
            for found in values.values():
                if found.type == "fontFamily":
                    named.update(found.value)
                elif found.type == "typography":
                    named.update(found.value["fontFamily"])
    return named


# --- values -------------------------------------------------------------------------------------


#: What each type is, as a refusal names it.
_SHAPES = {
    "color": "sRGB colour `{colorSpace: srgb, components, alpha?, hex?}`",
    "dimension": "dimension `{value, unit: px}`",
    "fontFamily": "font family: a name, or a list of names",
    "fontWeight": "font weight, a number from 1 to 1000",
    "number": "number",
}

#: What `_canonical_or_none` gives for a value that is not of its type.
_INVALID = object()


def _canonical(type_: str, value: Any, shown: str, where: str) -> Any:
    """`value` of `type_` in canonical form; _Problem, naming the file `shown`, when it is
    not of that type as format 1 reads it."""
    found = _canonical_or_none(type_, value)
    if found is _INVALID:
        raise _Problem("token-value", f"`{where}` is no {_SHAPES[type_]}", shown, where)
    return found


def canonical_value(type_: str, value: Any) -> Any:
    """`value`, of `type_` but a typography, in the canonical form resolution gives it, such
    as a colour without `hex` and with `alpha`. Raises ValueError where it is not of that
    type as format 1 reads it."""
    found = _canonical_or_none(type_, value)
    if found is _INVALID:
        raise ValueError(f"no {_SHAPES.get(type_, type_)}")
    return found


def _canonical_or_none(type_: str, value: Any) -> Any:
    if type_ == "color":
        if (
            isinstance(value, Mapping)
            and value.get("colorSpace") == "srgb"
            and set(value) <= {"colorSpace", "components", "alpha", "hex"}
            and isinstance(value.get("components"), list)
            and len(value["components"]) == 3
            and all(_unit(c) for c in value["components"])
            and _unit(value.get("alpha", 1))
            and (
                "hex" not in value
                or (
                    isinstance(value["hex"], str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", value["hex"])
                )
            )
        ):
            return {
                "colorSpace": "srgb",
                "components": list(value["components"]),
                "alpha": value.get("alpha", 1),
            }
    elif type_ == "dimension":
        if (
            isinstance(value, Mapping)
            and set(value) == {"value", "unit"}
            and _number(value["value"])
            and value["unit"] == "px"
        ):
            return {"value": value["value"], "unit": "px"}
    elif type_ == "fontFamily":
        names = [value] if isinstance(value, str) else value
        if (
            isinstance(names, list)
            and names
            and all(isinstance(n, str) and n.strip() for n in names)
        ):
            return list(names)
    elif type_ in ("fontWeight", "number"):
        if _number(value) and (type_ == "number" or 1 <= value <= 1000):
            return value
    return _INVALID


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _unit(value: Any) -> bool:
    return _number(value) and 0 <= value <= 1


class _Problems:
    """The findings of a declarations file."""

    def __init__(self, file: str, library: str) -> None:
        self.file, self.library = file, library
        self.found: list[Finding] = []

    def finding(self, code: str, message: str, where: str = "") -> Finding:
        return Finding(code, FAILS, message, file=self.file, where=where, library=self.library)

    def add(self, code: str, message: str, where: str = "") -> None:
        self.found.append(self.finding(code, message, where))
