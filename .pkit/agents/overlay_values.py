"""What the agents overlay gives a category, read once for every part (COR-075, ADR-110).

An agent's definition names a project's paths by `<category>` placeholders, and
the overlay, `.pkit/agents/project/overlay.yaml`, gives each category its value
(COR-013 point 5). This module is the one reader of those values: the adapters'
deploy and runner, the `pkit` command, the lifecycle area's ownership module and
a capability's checks call it, and none reads a value itself. So every part
starts from the same text for each value (COR-075 point 9).

**What a definition names.** Given a definition's front matter as its caller
parsed it, `named_categories` says which categories it names and through which
channel. A category is named where an entry of a reference field is its
placeholder whole (`placeholder`). `owns`, `needs`, `answers`, and `reads`'
`paths` and `records` are required: a category one of them names that the
overlay names nothing for refuses the agent. `reads.patterns` is optional: a
category only it names is dropped where the overlay names nothing. A
placeholder anywhere else names no category, save in the tool access, as the
next paragraph says. The categories come in the order the front matter first
names each, its fields read as written.

**What a tool access names.** Given the reader of tool access's answer and the
tools an adapter declares as starting an agent, `access_placeholders` says which
entries hold a category's placeholder as their whole argument, in which form, and
whether each one's tool starts an agent (ADR-124 point 3). In a grant, an entry of
such a tool names an agent category, neither required nor optional: undefined, it
refuses nothing and is stated as None (`stated_mapping_with`). What it grants is
the check of COR-079 point 4's to say, `agent_categories.py` beside this module.
An argument that holds a placeholder and is not one whole names agents, never a
category; `partial_placeholders` says which entries hold one.

**What the overlay gives.** `read` reads the overlay's text, which its caller
holds; `read_file` reads the file as it stands. Each text is parsed once in a
process. For an agent and a category, `Overlay.given` answers the agent's
override where `overrides.<agent>` holds the category's key, else the top-level
value; for a command's own use, `Overlay.top_level` answers the top-level value.
An override's key with no value still replaces the top-level value, and names
nothing. An override's `model` and `effort` are no categories: this module
neither reads nor gives them.

**The overlay is read as nodes,** composed by the YAML library and read by this
module's own code, so no loader decides what a value is:

- A scalar is the text written, its quoting and escapes undone, whatever its
  tag. A key is its text too.
- Null is a plain, untagged scalar that is empty, `~`, or `null` in any of its
  three spellings. A quoted `"null"` is text.
- Aliases resolve, and merge keys (`<<`) are applied: the mapping's own keys
  first, then each merged key it does not hold, the earlier merged mapping
  first. A collection's tag is ignored.
- A mapping that holds a key twice does not read.

**Each value in one form.** A category's value is a tuple of strings, or None
where the overlay names nothing. A list gives its entries in order, any other
single value a tuple of one. A null within a list is no entry. A list or a
mapping, as an entry or as the whole value, is given as one string, its compact
JSON. Each such entry, and each null within a list, is named in
`Given.warnings`: warned of, never refused.

**An overlay that does not read** is one whose text does not parse as YAML,
holds a mapping with a key twice, or has a top level, an `overrides` or an
override for an agent that is not a mapping. `read` raises `DoesNotRead` for it,
naming why, whichever agent is asked. An absent overlay, an empty one and one of
comments alone read, and name nothing; so do an `overrides`, or an agent's key
under it, left with no value.

**What else it answers:** the stated mapping, from each category a definition
names to its value (`stated_mapping`); the payload of a deployed copy's mark
for a mapping, and the mapping a payload records (`payload`,
`recorded_mapping`); the mapping as an indented block (`block`); whether a
recorded mapping is out of date with the overlay (`differing`, `out_of_date`);
and the escaping the payload and the block share (`escaped`). It compares no
value as a path: comparing paths is the lifecycle area's ownership module's
rule, and this module never loads that module. The words of a statement and
the prefixes of a mark's lines are each adapter's.

Propagated neutral code at the root of the agents area, beside the reader of
tool access and the picker: sync copies it into every project, and it imports
nothing of the `pkit` command or an adapter. Only the standard library at
module level; the YAML library is imported inside the function that reads. A
caller loads it from its file, without adding the area to Python's import path
and without writing bytecode into the tree. A function keeps its name and its
answer (ADR-110 point 1).
"""

from __future__ import annotations

import functools
import json
import re
import unicodedata
from collections.abc import Collection, Iterable, Mapping
from pathlib import Path
from typing import Any, NamedTuple

#: A required channel: a category it names that the overlay names nothing for
#: refuses the agent.
REQUIRED = "required"
#: An optional channel: a category only it names is dropped where the overlay
#: names nothing.
OPTIONAL = "optional"

#: The reference fields of a definition's front matter, each its path of keys,
#: with its channel, in the order the deploy expands them.
FIELDS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("owns",), REQUIRED),
    (("needs",), REQUIRED),
    (("answers",), REQUIRED),
    (("reads", "paths"), REQUIRED),
    (("reads", "records"), REQUIRED),
    (("reads", "patterns"), OPTIONAL),
)

#: The overlay's reserved key of per-agent overrides.
OVERRIDES = "overrides"

#: The keys of an agent's override that set its execution policy, which are no
#: categories (#1047): this module neither reads nor gives them.
POLICY_KEYS: tuple[str, ...] = ("model", "effort")

_CHANNELS = dict(FIELDS)
_FRONT_MATTER = re.compile(r"^---\n(.*?\n)---\n", re.DOTALL)
# A placeholder in the argument of a tool, whose category an empty one does not name.
_IN_ARGUMENT = re.compile(r"<([^<>]*)>")
_NULL_SPELLINGS = ("", "~", "null", "Null", "NULL")
_NULL_TAG = "tag:yaml.org,2002:null"
_MERGE_TAG = "tag:yaml.org,2002:merge"
_MERGE_KEY = "<<"
# The categories of the characters escaped wherever a value is shown: control
# characters (C0, DEL and C1), format characters, surrogates, and the line and
# paragraph separators (ADR-110 point 2).
_HIDDEN_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Zl", "Zp"})


class DoesNotRead(Exception):
    """The overlay does not read; the message says why."""


# --- what a definition names -----------------------------------------------------


class Named(NamedTuple):
    """A category a definition names: its channel, and the fields naming it, each
    written with dots (`owns`, `reads.patterns`), in the order written."""

    category: str
    channel: str
    fields: tuple[str, ...]


def placeholder(entry: object) -> str | None:
    """The category an entry names where it is a `<category>` placeholder whole,
    else None."""
    if isinstance(entry, str) and entry.startswith("<") and entry.endswith(">"):
        return entry[1:-1]
    return None


def reference_fields(front_matter: object) -> list:
    """Each reference field the front matter holds as a list, in the order written:
    `(path, channel, entries)`, `path` being its keys."""
    found: list = []
    if not isinstance(front_matter, Mapping):
        return found
    for key, value in front_matter.items():
        if key == "reads" and isinstance(value, Mapping):
            for sub, entries in value.items():
                path = (key, sub)
                if path in _CHANNELS and isinstance(entries, list):
                    found.append((path, _CHANNELS[path], entries))
        elif (key,) in _CHANNELS and isinstance(value, list):
            found.append(((key,), _CHANNELS[(key,)], value))
    return found


def named_categories(front_matter: object) -> tuple[Named, ...]:
    """Each category the front matter names, in the order first named. A category
    any required field names is required; one only `reads.patterns` names is
    optional."""
    fields: dict = {}
    required: set = set()
    for path, channel, entries in reference_fields(front_matter):
        for entry in entries:
            category = placeholder(entry)
            if category is None:
                continue
            named_in = fields.setdefault(category, [])
            dotted = ".".join(path)
            if dotted not in named_in:
                named_in.append(dotted)
            if channel == REQUIRED:
                required.add(category)
    return tuple(
        Named(category, REQUIRED if category in required else OPTIONAL, tuple(named_in))
        for category, named_in in fields.items()
    )


class AccessPlaceholder(NamedTuple):
    """An entry of a tool access whose whole argument is a category's placeholder:
    the entry as the reader of tool access gives it, the category, the form it stands
    in, and whether its tool is declared as starting an agent."""

    entry: Any
    category: str
    form: str
    starts_agent: bool


def access_placeholders(
    access: Any, starting_tools: Collection[str]
) -> tuple[AccessPlaceholder, ...]:
    """Each entry of *access*, the reader of tool access's whole answer, whose argument
    is one placeholder whole, in the order written. *starting_tools* are the tools the
    adapter declares as starting an agent. A placeholder that is part of an argument is
    none, two in one argument among them."""
    return tuple(
        AccessPlaceholder(entry, whole.group(1), access.form, entry.tool in starting_tools)
        for entry in access.entries
        if (whole := _IN_ARGUMENT.fullmatch(entry.argument or "")) and whole.group(1)
    )


def partial_placeholders(access: Any, starting_tools: Collection[str]) -> tuple[Any, ...]:
    """Each entry of *access* whose tool is one of *starting_tools* and whose argument
    holds a placeholder without being one that names a category whole, in the order
    written: such an argument is read as agents' names (ADR-124 point 3)."""
    whole = {held.entry for held in access_placeholders(access, starting_tools)}
    return tuple(
        entry
        for entry in access.entries
        if entry.tool in starting_tools
        and entry not in whole
        and _IN_ARGUMENT.search(entry.argument or "")
    )


def front_matter_text(text: str) -> str | None:
    """The YAML between a definition's opening `---` lines, or None where it has
    none."""
    match = _FRONT_MATTER.match(text)
    return match.group(1) if match else None


# --- what the overlay gives ----------------------------------------------------------


class Given(NamedTuple):
    """What the overlay gives one category.

    `values` is the category's entries, or None where the overlay names nothing.
    `key` is the overlay key that gives it, `<category>` or
    `overrides.<agent>.<category>`, or None where no key does: a key with no value
    gives None too. `warnings` names each entry written as a list or a mapping, and
    each null within a list.
    """

    values: tuple[str, ...] | None
    key: str | None = None
    warnings: tuple[str, ...] = ()

    @property
    def bare(self) -> bool:
        """Whether a key gives the category with no value."""
        return self.key is not None and self.values is None


_ABSENT = Given(None)


class Overlay(NamedTuple):
    """An overlay as read: each top-level category and each agent's override,
    each read in this module's one form. `overrides` leaves out the policy keys.
    An overlay that names nothing is `Overlay({}, {})`."""

    top: dict[str, Given]
    overrides: dict[str, dict[str, Given]]

    def given(self, agent: str, category: str) -> Given:
        """What the overlay gives *category* for *agent*: the agent's override where
        it holds the category's key, else the top-level value."""
        own = self.overrides.get(agent)
        if own is not None and category in own:
            return own[category]
        return self.top_level(category)

    def top_level(self, category: str) -> Given:
        """What the overlay's top level gives *category*, for a command's own use."""
        return self.top.get(category, _ABSENT)


def read_file(path: Path) -> Overlay:
    """The overlay at *path* as it stands; an absent file names nothing. Raises
    `DoesNotRead`, or `OSError` where the file cannot be read."""
    path = Path(path)
    if not path.is_file():
        return Overlay({}, {})
    return read(path.read_text(encoding="utf-8"))


def read(text: str) -> Overlay:
    """The overlay whose text is *text*, parsed once in a process. Raises
    `DoesNotRead`, naming why."""
    return _read(text)


@functools.lru_cache(maxsize=32)
def _read(text: str) -> Overlay:
    data = _parse(text)
    if data is None:
        return Overlay({}, {})
    if not isinstance(data, dict):
        raise DoesNotRead(f"its top level is {_kind(data)}, not a mapping")
    overrides: dict = {}
    raw_overrides = data.get(OVERRIDES)
    if raw_overrides is not None:
        if not isinstance(raw_overrides, dict):
            raise DoesNotRead(f"its `{OVERRIDES}` is {_kind(raw_overrides)}, not a mapping")
        for agent, block in raw_overrides.items():
            if block is None:
                continue
            if not isinstance(block, dict):
                raise DoesNotRead(
                    f"its override for an agent, `{OVERRIDES}.{agent}`, is {_kind(block)}, "
                    "not a mapping"
                )
            overrides[agent] = {
                category: _given(f"{OVERRIDES}.{agent}.{category}", value)
                for category, value in block.items()
                if category not in POLICY_KEYS
            }
    top = {
        category: _given(category, value)
        for category, value in data.items()
        if category != OVERRIDES
    }
    return Overlay(top, overrides)


def _given(key: str, raw: Any) -> Given:
    """What the raw value *raw* of the overlay key *key* gives, in the one form."""
    if raw is None:
        return Given(None, key)
    warnings: list = []
    if isinstance(raw, dict):
        text = _compact(raw)
        warnings.append(_written_as(key, text, "a mapping"))
        return Given((text,), key, tuple(warnings))
    if not isinstance(raw, list):
        return Given((raw,), key)
    entries: list = []
    for item in raw:
        if item is None:
            warnings.append(f"{key}: an entry with no value within its list is no entry")
            continue
        if isinstance(item, (list, dict)):
            text = _compact(item)
            warnings.append(
                _written_as(key, text, "a list" if isinstance(item, list) else "a mapping")
            )
            entries.append(text)
            continue
        entries.append(item)
    return Given(tuple(entries), key, tuple(warnings))


def _written_as(key: str, text: str, what: str) -> str:
    return (
        f"{key}: the entry {text} is written as {what}, which names no path, record or "
        "hook; it is given as that text"
    )


def _kind(value: Any) -> str:
    if isinstance(value, list):
        return "a list"
    if isinstance(value, dict):
        return "a mapping"
    return f"the scalar {json.dumps(value, ensure_ascii=False)}"


# --- the nodes -----------------------------------------------------------------------


def _parse(text: str) -> Any:
    """*text* composed into nodes and read as None, strings, lists and dicts."""
    from ruamel.yaml import YAML  # imported where it reads: see the module's docstring

    try:
        node = YAML(typ="rt", pure=True).compose(text)
    except Exception as exc:  # the library's own hierarchy
        raise DoesNotRead(
            f"its text does not parse as YAML: {' '.join(str(exc).split())}"
        ) from None
    if node is None:
        return None
    return _node_value(node, [])


def _enter(node: Any, stack: list) -> None:
    """Push the collection *node* on *stack*, the collections being read, refusing
    one already on it: an alias or a merge key naming a node that holds itself."""
    if any(seen is node for seen in stack):
        raise DoesNotRead("an alias names a node that holds itself")
    stack.append(node)


def _node_value(node: Any, stack: list) -> Any:
    kind = type(node).__name__
    if kind == "ScalarNode":
        return None if _is_null(node) else node.value
    _enter(node, stack)
    try:
        if kind == "SequenceNode":
            return [_node_value(item, stack) for item in node.value]
        return _mapping_value(node, stack)
    finally:
        stack.pop()


def _mapping_value(node: Any, stack: list) -> dict:
    own: dict = {}
    merged: list = []
    for key_node, value_node in node.value:
        if _is_merge(key_node):
            if merged:
                raise DoesNotRead(f"a mapping holds the key {_MERGE_KEY!r} twice")
            merged = _merge_sources(value_node, stack)
            continue
        key = _key(key_node, stack)
        if key in own:
            raise DoesNotRead(f"a mapping holds the key {key!r} twice")
        own[key] = _node_value(value_node, stack)
    for source in merged:
        for key, value in source.items():
            own.setdefault(key, value)
    return own


def _merge_sources(node: Any, stack: list) -> list:
    """The mappings a merge key names, the earlier first."""
    kind = type(node).__name__
    nodes = node.value if kind == "SequenceNode" else [node]
    sources = []
    for item in nodes:
        if type(item).__name__ != "MappingNode":
            raise DoesNotRead(f"a merge key {_MERGE_KEY!r} names something other than a mapping")
        _enter(item, stack)
        try:
            sources.append(_mapping_value(item, stack))
        finally:
            stack.pop()
    return sources


def _key(node: Any, stack: list) -> str:
    """A key's text: a scalar's as written, a collection's as its compact JSON."""
    if type(node).__name__ == "ScalarNode":
        return node.value
    return _compact(_node_value(node, stack))


def _is_null(node: Any) -> bool:
    return node.style is None and node.value in _NULL_SPELLINGS and str(node.tag) == _NULL_TAG


def _is_merge(node: Any) -> bool:
    return (
        type(node).__name__ == "ScalarNode"
        and node.style is None
        and node.value == _MERGE_KEY
        and str(node.tag) == _MERGE_TAG
    )


# --- the stated mapping, and a copy's record of it ----------------------------------


def stated_mapping(front_matter: object, overlay: Overlay, agent: str) -> dict:
    """The mapping a statement states for *agent*: each category its front matter
    names, in order, to the value the overlay gives it, or None."""
    return {
        named.category: overlay.given(agent, named.category).values
        for named in named_categories(front_matter)
    }


def stated_mapping_with(
    front_matter: object, overlay: Overlay, agent: str, agent_categories: Iterable[str]
) -> dict:
    """`stated_mapping`, with each agent category the definition's grant names after
    the categories its front matter's fields name."""
    mapping = stated_mapping(front_matter, overlay, agent)
    for category in agent_categories:
        mapping.setdefault(category, overlay.given(agent, category).values)
    return mapping


def escaped(json_text: str) -> str:
    """*json_text*, one line of JSON, with every hidden or confusable character
    written as JSON's `\\uXXXX`: control characters, format characters, surrogates,
    and the line and paragraph separators. Every other character stays as written."""
    out: list = []
    for char in json_text:
        if unicodedata.category(char) not in _HIDDEN_CATEGORIES:
            out.append(char)
            continue
        code = ord(char)
        if code > 0xFFFF:
            code -= 0x10000
            out.append(f"\\u{0xD800 + (code >> 10):04x}\\u{0xDC00 + (code & 0x3FF):04x}")
        else:
            out.append(f"\\u{code:04x}")
    return "".join(out)


def payload(mapping: Mapping) -> str:
    """The mapping as one line of compact JSON, escaped: what a copy's mark
    records. An empty mapping is `{}`."""
    return _compact(_as_json(mapping))


def block(mapping: Mapping) -> str:
    """The mapping as JSON indented by two spaces, each line escaped: what a
    statement shows."""
    text = json.dumps(_as_json(mapping), ensure_ascii=False, indent=2)
    return "\n".join(escaped(line) for line in text.split("\n"))


def recorded_mapping(text: str) -> dict | None:
    """The mapping a payload records, or None where it does not read as one."""
    try:
        data = json.loads(text)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    mapping: dict = {}
    for category, values in data.items():
        if values is None:
            mapping[category] = None
        elif isinstance(values, list) and all(isinstance(value, str) for value in values):
            mapping[category] = tuple(values)
        else:
            return None
    return mapping


def differing(recorded: Mapping, overlay: Overlay, agent: str) -> tuple[str, ...]:
    """Each category of the recorded mapping whose value the overlay now gives
    otherwise for *agent*, compared as text."""
    return tuple(
        category
        for category, values in recorded.items()
        if overlay.given(agent, category).values != values
    )


def out_of_date(
    recorded: Mapping | None, front_matter: object, overlay: Overlay, agent: str
) -> bool:
    """Whether a copy is out of date with the overlay: a category its recorded
    mapping holds now has another value, or, recording none, its definition names
    a category (COR-075 point 7)."""
    if recorded is None:
        return bool(named_categories(front_matter))
    return bool(differing(recorded, overlay, agent))


def _as_json(mapping: Mapping) -> dict:
    return {
        category: list(values) if values is not None else None
        for category, values in mapping.items()
    }


def _compact(value: Any) -> str:
    return escaped(json.dumps(value, ensure_ascii=False, separators=(",", ":")))
