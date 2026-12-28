"""The backbone configuration file: forgiving reads, one consent-gated write (COR-048).

`.pkit/project/config.yaml` holds the project's declarations to the backbone
(COR-048 point 1). Two access paths, one each way:

- **Reading is forgiving** (point 4): `read_config` returns the file's mapping,
  or an empty mapping when the file is absent, empty, unparsable or not a
  mapping. A reader never fails because of the file; `pkit validate` is the
  strict side (`config_validate`).
- **Writing is consent-gated** (point 5): every writer of the file goes through
  `write_config`, which re-reads the file, applies the caller's mutation,
  validates the result against the backbone-shipped schema (refusing to write
  an invalid file), asks for consent once, and writes atomically. Consent is an
  interactive confirmation, an explicit `--yes`, or a refusal naming the exact
  command to run — a non-interactive run without `--yes` never writes silently.
  A mutation that changes nothing writes nothing and asks nothing.
  `preview_config` computes the same result without writing it, so a command's
  dry run shows the diff of exactly what the write would make.
- **A write changes only the keys it sets.** An existing file is edited in its
  text (`yaml_splice`): the lines of the keys the mutation changes, and no
  other byte — its lists, comments, blank lines, indentation, key order and
  line endings stay as written, so the diff of a one-key write is that key's
  line. A change the edit cannot make exactly is refused, and nothing is
  written. A file the backbone creates, or a blank one, is written whole,
  opening with the editor directive (ADR-056).
- **A change of the internal root keeps the project's rule sets found**
  (COR-051 point 6). Where the location rule would leave a rule-set file of
  the old root's `rule-sets/` unclaimed under the new root, the same write
  adds that folder to `friction.places`, under the same consent
  (`KeptRuleSets`). The entry is only added; where adding it would rewrite
  another line, nothing is written (`RuleSetPlaceUnwritable`).
"""

from __future__ import annotations

import difflib
import io
import os
import re
import sys
from collections.abc import Callable, Mapping, MutableMapping
from dataclasses import dataclass, replace
from pathlib import Path, PurePosixPath
from typing import Any, cast

import click
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012
from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedMap
from ruamel.yaml.error import YAMLError

from project_kit import backbone_schemas, yaml_splice

#: The adopter-owned backbone project config, relative to the target root.
PROJECT_CONFIG_RELPATH = Path(".pkit") / "project" / "config.yaml"

#: The editor directive stamped at the top of a config file the backbone
#: creates, pointing at the backbone-shipped schema relative to the file
#: (`.pkit/schemas/backbone/config.schema.json`, ADR-056 point 1). The
#: validate pass (`config_validate`) is the strict reader; this is for editors.
EDITOR_DIRECTIVE = "# yaml-language-server: $schema=../schemas/backbone/config.schema.json"

# The schema kind under `.pkit/schemas/backbone/` (ADR-056 point 1).
CONFIG_SCHEMA_KIND = "config"

#: The key that turns the landing check's refusal on (COR-066 point 4; ADR-081 point 5).
REFUSE_PROPOSALS_KEY = "decisions.refuse-proposals"


def project_config_path(target_root: Path) -> Path:
    return target_root / PROJECT_CONFIG_RELPATH


# --- reading -----------------------------------------------------------------


def read_config(target_root: Path) -> dict[str, Any]:
    """The configuration file's mapping, or `{}` for every zero-config state.

    Absent, empty, unreadable, unparsable or non-mapping files all yield the
    empty mapping (COR-048 points 3 and 4); the validate pass reports the
    broken ones separately.
    """
    path = project_config_path(target_root)
    if not path.is_file():
        return {}
    try:
        data = YAML(typ="safe").load(path.read_text(encoding="utf-8"))
    except (OSError, YAMLError):
        return {}
    return dict(data) if isinstance(data, Mapping) else {}


# --- consent -----------------------------------------------------------------


class ConsentRefused(click.ClickException):
    """Nobody could consent: non-interactive without `--yes` (COR-048 point 5, #2003)."""


@dataclass(frozen=True)
class Consent:
    """How a write to the configuration file — or any other write that takes
    its consent forms (COR-048 point 5) — may be authorised.

    `yes` is the explicit confirmation flag; `interactive` says whether a
    prompt can be shown (`None` detects a terminal on stdin); `rerun` is the
    exact command the refusal names, so a non-interactive caller learns what
    to run rather than what went wrong. The rest default to the configuration
    file and are set by a writer of another file: `target` is the file the
    prompt and the refusal name, `rule` the record the refusal cites, `preview`
    a command that shows the change without writing it, named by the refusal,
    and `detail` what the write would change, said above the question and in
    the refusal (ending in a newline).
    """

    yes: bool = False
    interactive: bool | None = None
    rerun: str = "the same command with --yes"
    target: str = PROJECT_CONFIG_RELPATH.as_posix()
    rule: str = "COR-048 point 5"
    preview: str | None = None
    detail: str = ""

    def confirm(self, description: str) -> None:
        """Return when the write is consented to; raise otherwise.

        `description` names what would be written, for the prompt and the
        refusal. Declining the prompt aborts (`click.Abort`, non-zero), so a
        chained next step never runs as if the write had happened.
        """
        if self.yes:
            return
        interactive = stdin_is_tty() if self.interactive is None else self.interactive
        if not interactive:
            see_first = f"To see the change first, run:\n  {self.preview}\n" if self.preview else ""
            raise ConsentRefused(
                f"refusing to write {self.target} without consent: "
                f"stdin is not a terminal and --yes was not given ({self.rule}).\n"
                f"{self.detail}"
                f"Nothing was written. {see_first}To consent non-interactively, run:\n"
                f"  {self.rerun}"
            )
        click.confirm(f"{self.detail}{description} in {self.target}?", default=True, abort=True)


def stdin_is_tty() -> bool:
    """Whether stdin is an interactive terminal; an absent or closed stdin is not, nor
    is a replacement stream with no `isatty`."""
    stdin = sys.stdin
    if stdin is None:
        return False
    try:
        return bool(stdin.isatty())
    except (AttributeError, ValueError, OSError):  # ValueError: I/O on a closed file
        return False


def confirm_at_terminal(
    question: str, *, refusal: str, default: bool = False, abort: bool = False
) -> bool:
    """Ask `question` of the person at the terminal; refuse when there is none (#2003).

    A confirmation that guards a person's decision is answered only at a
    terminal. Off one (stdin piped, as in `echo y | pkit …`, redirected, absent
    or closed) the question is never shown and no answer is read: `refusal` is
    raised as `ConsentRefused`, exit 1. The caller handles its own `--yes`
    first, and words `refusal` to say what was not done and what to run.
    """
    if not stdin_is_tty():
        raise ConsentRefused(refusal)
    return click.confirm(question, default=default, abort=abort)


# --- writing -----------------------------------------------------------------


class InvalidConfigWrite(click.ClickException):
    """The mutated configuration would not validate; nothing was written."""


class UnwritableConfig(click.ClickException):
    """The existing file cannot be preserved through a write (unparsable or not a mapping)."""


class RuleSetPlaceUnwritable(UnwritableConfig):
    """The old rule-set folder cannot be declared without rewriting other lines of
    the file (COR-051 point 6); nothing was written. Names the entry to add by
    hand, and the command to run again once `naming` has given it."""

    def __init__(self, folder: str, rerun: str | None = None) -> None:
        self.folder = folder
        then = f"then run:\n  {rerun}" if rerun else "then run the command again."
        super().__init__(
            f"cannot add {folder} to friction.places without rewriting other lines of "
            f"{PROJECT_CONFIG_RELPATH.as_posix()}; the new internal root would leave the "
            f"project rule sets there unfound (COR-051 point 6). Nothing was written. Add it "
            f"by hand, as an item of the list under `friction:` → `places:`:\n"
            f"  - {folder}\n"
            f"{then}"
        )

    def naming(self, rerun: str) -> RuleSetPlaceUnwritable:
        """The same refusal, naming `rerun` as the command to run again."""
        return RuleSetPlaceUnwritable(self.folder, rerun)


@dataclass(frozen=True)
class KeptRuleSets:
    """The project's default rule-set folder a change of the internal root
    declares as a place, so the sets there stay found (COR-051 point 6)."""

    folder: str  # `<old root>/rule-sets`, the entry added to `friction.places`
    old_root: str
    old_source: str  # where the old root came from: `explicit` or `default`
    new_root: str

    def detail(self) -> str:
        """What the write adds and why, said above the consent question and in its refusal."""
        return (
            f"The new internal root would leave the project rule sets in {self.folder} "
            f"unfound, so the write also adds {self.folder} to friction.places "
            f"(COR-051 point 6).\n"
        )

    def notice(self) -> str:
        """What the command says once written: what it recorded and in which file,
        then where the sets stand and how to move them — two lines."""
        home = (PurePosixPath(self.new_root) / "rule-sets").as_posix()
        return (
            f"recorded project rule sets = {self.folder}  ({PROJECT_CONFIG_RELPATH.as_posix()})\n"
            f"  derived from the internal root before this change, {self.old_root} "
            f"({self.old_source}); they stay found here. To move them: move the files under "
            f"{home}, then remove {self.folder} from friction.places."
        )


@dataclass(frozen=True)
class ConfigChange:
    """What a write would make of the configuration file: its text before and
    after, and the old rule-set folder it declares as a place, if any."""

    path: Path
    before: str  # empty when the file does not exist
    after: str
    kept_rule_sets: KeptRuleSets | None = None

    @property
    def changes(self) -> bool:
        return self.after != self.before

    def diff(self) -> str:
        """The change as a unified diff of the file, repository-relative."""
        rel = PROJECT_CONFIG_RELPATH.as_posix()
        return "".join(
            difflib.unified_diff(
                self.before.splitlines(keepends=True),
                self.after.splitlines(keepends=True),
                fromfile=f"a/{rel}",
                tofile=f"b/{rel}",
            )
        )


def preview_config(target_root: Path, mutate: Callable[[CommentedMap], None]) -> ConfigChange:
    """What `write_config` would write, computed the way it computes it and
    written nowhere: re-read the file round-trip, apply `mutate` to the mapping
    in place, validate the result against the backbone-shipped config schema
    (an invalid result is refused; a tree without the schema is not validated —
    ADR-056 point 1), and render the text: an existing file with the keys the
    mutation changed edited in place and every other byte kept (`yaml_splice`;
    a change it cannot make exactly is refused), and a file the write creates,
    or a blank one, written whole and opening with the editor directive. No
    consent is asked: nothing is written. A command's dry run shows its diff.

    A mutation that changes the internal documentation root also keeps the
    project's rule sets in the old root's `rule-sets/` found (COR-051 point 6):
    where the location rule would leave a rule-set file there unclaimed under
    the new root, the same change adds that folder to `friction.places`
    (`kept_rule_sets`). The entry is only added: where adding it would rewrite
    any other line, `RuleSetPlaceUnwritable` is raised and nothing is to be
    written. Every writer of the root goes through here, so each does it."""
    path = project_config_path(target_root)
    before = _read_existing(path)
    data = _load_round_trip(before)
    unchanged = yaml_splice.plain(data)
    mutate(data)
    kept = _kept_rule_sets(target_root, unchanged, data)
    without = yaml_splice.plain(data)
    if kept is not None:
        _refuse_unless_valid(target_root, data)  # the change asked for, before the entry
        _declare_place(data, kept.folder)
    _refuse_unless_valid(target_root, data)
    if before is None or not before.strip():
        return ConfigChange(path=path, before=before or "", after=_fresh(data), kept_rule_sets=kept)
    after = _spliced(before, data)
    if kept is not None and not _only_added(_spliced(before, without), after):
        raise RuleSetPlaceUnwritable(kept.folder)
    return ConfigChange(path=path, before=before, after=after, kept_rule_sets=kept)


def _spliced(before: str, data: Mapping[str, Any]) -> str:
    try:
        return yaml_splice.splice(before, data)
    except yaml_splice.SpliceRefused as exc:
        raise UnwritableConfig(
            f"cannot write {PROJECT_CONFIG_RELPATH.as_posix()} changing only the keys it sets: "
            f"{exc}. Nothing was written; edit the file by hand."
        ) from exc


def _kept_rule_sets(
    target_root: Path, unchanged: Mapping[str, Any], data: Mapping[str, Any]
) -> KeptRuleSets | None:
    """The old default rule-set folder the mutated `data` must declare as a place,
    or None: the internal root `unchanged` gives does not change, or no rule-set
    file of its folder would go unfound under the new one (COR-051 point 6)."""
    from project_kit import docs_roots  # it reads the configuration through this module
    from project_kit import friction_discovery as fd

    old = docs_roots.roots_from(unchanged.get(docs_roots.DOCS_KEY))
    new = docs_roots.roots_from(yaml_splice.plain(data).get(docs_roots.DOCS_KEY))
    if old.internal == new.internal:
        return None
    settings = fd.read_friction_settings(target_root)
    folder = fd.rule_set_folder_left_behind(target_root, settings, new.internal.as_posix())
    if folder is None:
        return None
    return KeptRuleSets(
        folder=folder,
        old_root=old.internal.as_posix(),
        old_source=old.internal_source.value,
        new_root=new.internal.as_posix(),
    )


def _declare_place(data: CommentedMap, folder: str) -> None:
    """Add `folder` as the last of the project's `friction.places`, creating the
    key, or the block, where the file lacks it. A shape it cannot add an item to
    is refused."""
    root = cast(MutableMapping[str, Any], data)
    friction: Any = root.get("friction")
    if friction is None:
        friction = CommentedMap()
        root["friction"] = friction
    if not isinstance(friction, MutableMapping):
        raise RuleSetPlaceUnwritable(folder)
    block = cast(MutableMapping[str, Any], friction)
    places: Any = block.get("places")
    if places is None:
        block["places"] = [folder]
    elif isinstance(places, list):
        cast(list[Any], places).append(folder)
    else:
        raise RuleSetPlaceUnwritable(folder)


def _only_added(base: str, after: str) -> bool:
    """Whether `after` is `base` with lines added and none changed or removed. A last
    line that only gains its line break, so a line can follow it, is unchanged."""
    matcher = difflib.SequenceMatcher(a=base.splitlines(), b=after.splitlines(), autojunk=False)
    return all(tag in ("equal", "insert") for tag, *_ in matcher.get_opcodes())


def write_config(
    target_root: Path,
    mutate: Callable[[CommentedMap], None],
    *,
    consent: Consent,
    description: str = "Write the configuration",
) -> Path:
    """The one write path for `.pkit/project/config.yaml` (COR-048 point 5).

    Computes the result as `preview_config` does — re-read, mutate, validate
    (an invalid result is refused, nothing written) — asks `consent`, then
    writes that text atomically, byte for byte. A result that changes nothing
    is neither asked about nor written. Returns the file's path; `apply_config`
    returns the change written.
    """
    return apply_config(target_root, mutate, consent=consent, description=description).path


def apply_config(
    target_root: Path,
    mutate: Callable[[CommentedMap], None],
    *,
    consent: Consent,
    description: str = "Write the configuration",
) -> ConfigChange:
    """`write_config`, returning the change it wrote — or would have, when it
    changes nothing. Where the change declares the old rule-set folder as a
    place (`ConfigChange.kept_rule_sets`), the one consent names both changes."""
    try:
        change = preview_config(target_root, mutate)
    except RuleSetPlaceUnwritable as exc:
        raise exc.naming(consent.rerun) from None
    path = change.path
    if not change.changes:
        return change
    kept = change.kept_rule_sets
    if kept is not None:
        consent = replace(consent, detail=consent.detail + kept.detail())
        description = f"{description} and add {kept.folder} to friction.places"
    consent.confirm(description)

    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    try:
        with tmp.open("w", encoding="utf-8", newline="") as stream:
            stream.write(change.after)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
    return change


def _read_existing(path: Path) -> str | None:
    """The file's text as written — its line breaks unread — or None when it does not exist."""
    if not path.is_file():
        return None
    try:
        return path.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise UnwritableConfig(f"cannot read {PROJECT_CONFIG_RELPATH.as_posix()}: {exc}") from exc


def _fresh(data: CommentedMap) -> str:
    """The text of a file the write creates: the editor directive, then the mapping."""
    stream = io.StringIO()
    stream.write(EDITOR_DIRECTIVE + "\n")
    YAML().dump(data, stream)
    return stream.getvalue()


def _load_round_trip(text: str | None) -> CommentedMap:
    """The file's text as a round-trip mapping; an empty one when the file is
    absent or holds nothing. An unparsable or non-mapping file is refused: a
    write that cannot keep the project's content is not one to make silently."""
    if text is None:
        return CommentedMap()
    try:
        loaded = YAML().load(text)
    except YAMLError as exc:
        raise UnwritableConfig(
            f"{PROJECT_CONFIG_RELPATH.as_posix()} does not parse as YAML "
            f"({str(exc).splitlines()[0]}); fix it before writing to it "
            f"(`pkit validate` reports the details)."
        ) from exc
    if loaded is None:
        return CommentedMap()
    if not isinstance(loaded, CommentedMap):
        raise UnwritableConfig(
            f"{PROJECT_CONFIG_RELPATH.as_posix()} is not a mapping of keys to values; "
            f"fix it before writing to it."
        )
    return loaded


def _refuse_unless_valid(target_root: Path, data: Mapping[str, Any]) -> None:
    try:
        schema = load_config_schema(target_root)
    except backbone_schemas.BackboneSchemaMissing:
        return  # a tree recorded before the schema landed: nothing to check against
    errors = sorted(
        schema_validator(schema).iter_errors(yaml_splice.plain(data)),
        key=lambda e: (list(e.absolute_path), e.message),
    )
    if not errors:
        return
    lines = [
        f"refusing to write {PROJECT_CONFIG_RELPATH.as_posix()}: the result would not validate "
        f"against the backbone configuration schema. Nothing was written."
    ]
    for error in errors:
        pointer = "/".join(str(p) for p in error.absolute_path)
        where = f"/{pointer}" if pointer else "(file)"
        lines.append(f"  {where}: {error.message}")
    raise InvalidConfigWrite("\n".join(lines))


def load_config_schema(target_root: Path) -> dict[str, Any]:
    """The backbone configuration schema from the project's tree (ADR-056 point 1)."""
    return backbone_schemas.load_backbone_schema(target_root, CONFIG_SCHEMA_KIND)


def schema_validator(schema: Mapping[str, Any]) -> Draft202012Validator:
    """A validator whose `$ref`s resolve within the schema itself."""
    registry = Registry().with_resource(
        uri=schema.get("$id", f"{CONFIG_SCHEMA_KIND}.schema.json"),
        resource=Resource.from_contents(schema, default_specification=DRAFT202012),
    )
    return Draft202012Validator(schema, registry=registry)


# --- `pkit config set` -------------------------------------------------------

#: The block owned by the project's own records (COR-048 point 2): the backbone
#: never writes into it, so the configuration command refuses it.
PROJECT_BLOCK = "project"


class UnknownConfigKey(click.ClickException):
    """The dotted key names nothing the schema knows, or something it cannot set."""


@dataclass(frozen=True)
class ResolvedKey:
    """A dotted key resolved against the schema to a settable scalar leaf."""

    segments: tuple[str, ...]
    leaf: Mapping[str, Any]  # the leaf's schema, `$ref`s followed

    @property
    def dotted(self) -> str:
        return ".".join(self.segments)


def resolve_key(schema: Mapping[str, Any], dotted: str) -> ResolvedKey:
    """Walk `dotted` through the schema's `properties` / `patternProperties`.

    Refuses an empty segment, the reserved `project` block and anything under
    it, an unknown key (naming the nearest known one), and a key whose leaf is a
    mapping or a list — those are edited in the file, not set from a command.
    """
    segments = tuple(dotted.split("."))
    if not dotted or any(not s for s in segments):
        raise UnknownConfigKey(f"key {dotted!r} is not a dotted path of non-empty segments.")
    if segments[0] == PROJECT_BLOCK:
        raise UnknownConfigKey(
            f"key {dotted!r} is under the reserved `{PROJECT_BLOCK}` block, which the project's "
            f"own records own (COR-048 point 2); the backbone never writes it. Edit the file "
            f"directly."
        )
    node: Mapping[str, Any] = _deref(schema, schema)
    for depth, segment in enumerate(segments):
        properties = node.get("properties") or {}
        patterns = node.get("patternProperties") or {}
        if segment in properties:
            child = properties[segment]
        else:
            matched = [p for p in patterns if re.search(p, segment)]
            if not matched:
                where = ".".join(segments[:depth]) or "the top level"
                if properties:
                    reason = backbone_schemas.render_unknown_key(segment, tuple(properties))
                else:
                    reason = f"key {segment!r} does not match the address form this block expects."
                raise UnknownConfigKey(f"at {where}: {reason}")
            child = patterns[matched[0]]
        node = _deref(schema, child)
    kind = node.get("type")
    if kind in ("object", "array") or "properties" in node or "items" in node:
        raise UnknownConfigKey(
            f"key {dotted!r} holds {'a list' if kind == 'array' else 'a mapping'}, not a single "
            f"value; `config set` sets scalars only. Edit the file directly "
            f"({PROJECT_CONFIG_RELPATH.as_posix()})."
        )
    return ResolvedKey(segments=segments, leaf=node)


#: The key of the standing consents (COR-078 point 3), which only a person writes:
#: never on a confirmation flag, and never with nobody at a terminal (point 4).
STANDING_CONSENTS = ("cleanup", "standing-consents")


def standing_consent_refusal(key: ResolvedKey, *, yes: bool) -> str | None:
    """Why the configuration command refuses to write `key`, or None where it may ask.

    A standing consent is given only by a person: the command takes no `--yes` for it,
    and asks only at a terminal, so nothing writes it with nobody to ask (COR-078 point
    4; ADR-121 point 8). The edit, in a change the person authorises, is the other way."""
    if key.segments[: len(STANDING_CONSENTS)] != STANDING_CONSENTS:
        return None
    if not yes and stdin_is_tty():
        return None
    why = "with --yes" if yes else "without a terminal"
    return (
        f"refusing to write {key.dotted} {why}: a standing consent is given only by a person, "
        f"at a terminal, where this command asks once, or by an edit of "
        f"{PROJECT_CONFIG_RELPATH.as_posix()} in a change the person authorises (COR-078 "
        "point 4). Nothing was written."
    )


def delegation_refusal(dotted: str) -> str | None:
    """Why the configuration command writes nothing of the delegation setting, which only a
    person's change writes (COR-072 point 9; ADR-126 point 6), nor the delegate's old
    place, or None where `dotted` names neither."""
    if dotted.split(".")[0] != "delegation" and dotted != "friction.delegate":
        return None
    return (
        f"refusing to write {dotted}: the `delegation` setting says what agents decide in a "
        f"person's place, so a person writes it, by an edit of "
        f"{PROJECT_CONFIG_RELPATH.as_posix()} in a change they authorise (COR-072 point 9). "
        "Nothing was written."
    )


def coerce_value(key: ResolvedKey, raw: str) -> Any:
    """Turn the command-line text into the leaf's declared type; the schema
    validation in `write_config` then judges enum, pattern and length."""
    kind = key.leaf.get("type", "string")
    if kind == "integer":
        try:
            return int(raw)
        except ValueError:
            raise UnknownConfigKey(f"key {key.dotted!r} takes an integer, not {raw!r}.") from None
    if kind == "number":
        try:
            return float(raw)
        except ValueError:
            raise UnknownConfigKey(f"key {key.dotted!r} takes a number, not {raw!r}.") from None
    if kind == "boolean":
        lowered = raw.strip().lower()
        if lowered in ("true", "yes", "on", "1"):
            return True
        if lowered in ("false", "no", "off", "0"):
            return False
        raise UnknownConfigKey(f"key {key.dotted!r} takes true or false, not {raw!r}.")
    return raw


def set_value(data: CommentedMap, key: ResolvedKey, value: Any) -> None:
    """Assign `value` at `key`, creating intermediate mappings; replaces a
    non-mapping intermediate (the schema pass would refuse that state anyway)."""
    set_path(data, key.segments, value)


def set_path(data: CommentedMap, segments: tuple[str, ...], value: Any) -> None:
    """Assign `value` at the key path `segments`, as `set_value` does — for a
    writer that knows its key path rather than resolving a dotted key; the
    schema validation in `write_config` judges the result either way."""
    node: Any = data
    for segment in segments[:-1]:
        child = node.get(segment)
        if not isinstance(child, Mapping):
            child = CommentedMap()
            node[segment] = child
        node = child
    node[segments[-1]] = value


def _deref(root: Mapping[str, Any], node: Mapping[str, Any]) -> Mapping[str, Any]:
    """Follow a local `$ref` (`#/$defs/...`) to its target, merging sibling keys."""
    seen = 0
    while "$ref" in node and seen < 16:
        ref = str(node["$ref"])
        if not ref.startswith("#/"):
            break
        target: Any = root
        for token in ref[2:].split("/"):
            token = token.replace("~1", "/").replace("~0", "~")
            target = target[token] if isinstance(target, Mapping) else None
            if target is None:
                return node
        merged = dict(target)
        merged.update({k: v for k, v in node.items() if k != "$ref"})
        node = merged
        seen += 1
    return node
