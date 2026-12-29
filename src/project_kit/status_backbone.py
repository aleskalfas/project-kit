"""Where the project's recorded version stands, as `pkit status` reads it.

The record is held against the version the running pkit ships, against the project's
pin, and, where a caller asks for the look, against the latest release. This module
decides; the text and the document each say it in their own form.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING

import click

from project_kit.manifest import BackboneManifest, read_backbone_manifest, read_kit_version
from project_kit.status_part import Part, read_part, unread_mapping, unread_text, why

if TYPE_CHECKING:
    from packaging.version import Version

    from project_kit.upgrade import ComponentMove

MANIFEST = ".pkit/manifest.yaml"
PIN = ".pkit/version-pin"


class ReleaseLook(Enum):
    """When a reading looks the latest release up."""

    NEVER = "never"
    AT_A_PIN = "at-a-pin"  # only where the project matches its pin (#3556)
    ASKED = "asked"  # whatever the project records


class Standing(Enum):
    """How the recorded version stands."""

    NO_MANIFEST = "no-manifest"
    NO_VERSION = "no-version"
    OTHER_RELEASE = "other-release"  # the running pkit ships another version
    INCOMPLETE = "incomplete"  # the target of an incomplete transition
    PIN_NAMES_NONE = "pin-names-none"
    PIN_DIFFERS = "pin-differs"
    MATCHES_PIN = "matches-pin"
    CURRENT = "current"
    UNTOLD = "untold"  # what it is held against could not be read


@dataclass(frozen=True)
class Registry:
    """The project's manifest: what was read, or why it does not read."""

    manifest: BackboneManifest | None
    unread: str | None = None

    @property
    def gap(self) -> str | None:
        """Why what is installed cannot be told, or None where the manifest says it."""
        if self.unread is not None:
            return self.unread
        if self.manifest is None:
            return f"no {MANIFEST} records what is installed"
        return None


@dataclass(frozen=True)
class LatestRelease:
    """One look for the latest release: the version, or why there is none to give."""

    version: Version | None
    unchecked: str = ""

    def newer_than(self, recorded: str) -> bool | None:
        """Whether it is newer than the version *recorded*, compared as public versions;
        None where the look gave no version, or *recorded* is none."""
        from project_kit.migrations import public_version

        held = public_version(recorded)
        return None if self.version is None or held is None else self.version > held


@dataclass(frozen=True)
class Backbone:
    """The recorded version, and how it stands."""

    recorded: str  # empty where the manifest records none
    standing: Standing
    shipped: str = ""  # the running pkit's version, empty where it does not read
    pin: str | None = None
    incomplete: bool = False  # a transition was left unfinished
    completed: str | None = None  # its recorded completion, where that is readable


def read_registry(target_root: Path) -> Registry:
    unread = unread_mapping(target_root / MANIFEST, MANIFEST)
    if unread is not None:
        return Registry(None, unread)
    try:
        return Registry(read_backbone_manifest(target_root))
    except KeyError as exc:
        said = f"an entry of its components has no {exc.args[0]!r}"
    except Exception as exc:  # a mapping whose values are not what the manifest holds
        said = why(exc)
    return Registry(None, f"{MANIFEST} does not read: {said}")


def read_backbone(target_root: Path, source_kit: Path, registry: Registry) -> Part[Backbone]:
    """The recorded version, and how it stands."""
    from project_kit.install import is_self_host
    from project_kit.upgrade import replay_lower_bound

    if registry.unread is not None:
        return Part(None, (registry.unread,))
    # No transition runs in the methodology's source repository (ADR-065 point 3). Nor is
    # a pin read there: the router runs the checkout's own code before any pin (ADR-039).
    transitions = not is_self_host(target_root, source_kit)
    pin = _pin(target_root) if transitions else Part[str](None)
    manifest = registry.manifest
    if manifest is None or not manifest.backbone_version:
        standing = Standing.NO_MANIFEST if manifest is None else Standing.NO_VERSION
        return Part(Backbone("", standing, pin=pin.value), pin.untold)
    shipped = _shipped_version(source_kit)
    incomplete = transitions and manifest.transition_incomplete
    standing, untold = _standing(manifest.backbone_version, shipped, pin, incomplete)
    return Part(
        Backbone(
            recorded=manifest.backbone_version,
            standing=standing,
            shipped=shipped.value or "",
            pin=pin.value,
            incomplete=incomplete,
            completed=manifest.completed_version if replay_lower_bound(manifest) else None,
        ),
        tuple(dict.fromkeys((*untold, *pin.untold))),
    )


def _standing(
    recorded: str, shipped: Part[str], pin: Part[str], incomplete: bool
) -> tuple[Standing, tuple[str, ...]]:
    """How *recorded* stands, and why that cannot be told where it cannot.

    Versions are compared as public versions, as a transition compares them (ADR-089
    point 5). The running pkit comes first, then an incomplete transition, then the pin:
    under a pin the running pkit is the pin's own release, so a record equal to it says
    only that the project matches its pin (#3556).
    """
    from project_kit.migrations import public_version

    if shipped.value is None:
        return Standing.UNTOLD, shipped.untold
    if public_version(recorded) != public_version(shipped.value):
        return Standing.OTHER_RELEASE, ()
    if incomplete:
        return Standing.INCOMPLETE, ()
    if pin.untold:
        return Standing.UNTOLD, pin.untold
    if pin.value is None:
        return Standing.CURRENT, ()
    pinned = public_version(pin.value)
    if pinned is None:
        return Standing.PIN_NAMES_NONE, ()
    if pinned != public_version(recorded):
        return Standing.PIN_DIFFERS, ()
    return Standing.MATCHES_PIN, ()


def _shipped_version(source_kit: Path) -> Part[str]:
    def read() -> str:
        version = read_kit_version(source_kit)
        if not version:
            raise click.ClickException("its VERSION file is empty")
        return version

    part = read_part(read)
    if part.value is None:
        return Part(None, tuple(f"the running pkit's version: {said}" for said in part.untold))
    return part


def _pin(target_root: Path) -> Part[str]:
    """The version the project pins: no value and nothing untold where it pins none."""
    from project_kit.router import pin_file_path, read_version_pin

    unread = unread_text(pin_file_path(target_root), PIN)
    if unread is not None:
        return Part(None, (unread,))
    return Part(read_version_pin(target_root))


def read_moves(
    target_root: Path, source_kit: Path, registry: Registry, backbone: Part[Backbone]
) -> Part[tuple[ComponentMove, ...]]:
    """Each component a transition to the running pkit's release would move (ADR-065
    point 8): none in the methodology's source repository, where no transition runs."""
    from project_kit.install import is_self_host
    from project_kit.upgrade import component_moves

    manifest = registry.manifest
    if manifest is None or not manifest.backbone_version:
        return Part(())  # the version part says what is missing
    if is_self_host(target_root, source_kit):
        return Part(())
    if backbone.value is not None and not backbone.value.shipped:
        return Part(None, backbone.untold)
    return read_part(lambda: tuple(component_moves(target_root, source_kit, manifest)))


def read_latest(backbone: Part[Backbone], look: ReleaseLook) -> LatestRelease | None:
    """The latest release where *look* asks for it, or why it was not checked; None where
    no look was made. Under the offline marker (ADR-057 point 3) nothing is looked up."""
    from project_kit.acting_account import OFFLINE_VARIABLE

    at_a_pin = backbone.value is not None and backbone.value.standing is Standing.MATCHES_PIN
    if not (look is ReleaseLook.ASKED or (look is ReleaseLook.AT_A_PIN and at_a_pin)):
        return None
    if os.environ.get(OFFLINE_VARIABLE):
        return LatestRelease(None, f"the offline marker ({OFFLINE_VARIABLE}) is set")
    found = latest_release()
    if found is None:
        return LatestRelease(None, "the release source could not be read")
    return LatestRelease(found)


def latest_release() -> Version | None:
    """The latest release, looked up as `pkit upgrade` looks it up (ADR-063 point 1), or
    None where the lookup fails. Status reaches the release source through this function
    alone, so its tests answer the lookup here."""
    from project_kit.upgrade import latest_released_version

    return latest_released_version()
