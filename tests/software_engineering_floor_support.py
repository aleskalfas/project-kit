"""What the tests of software-engineering's floor of checks share: the check run as a process
over an adopter, and a Python environment for its Python bundle (software-engineering
DEC-005)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import sysconfig
from pathlib import Path
from typing import Any

import pytest

from tests.adopter_repo import AdopterRepo

#: software-engineering's folder in an adopter, relative to its root.
SE_REL = Path(".pkit") / "capabilities" / "software-engineering"

#: The Python bundle's settings for ruff and for pyright, relative to an adopter's root.
RUFF_SETTINGS = ".pkit/capabilities/software-engineering-python/settings/ruff.toml"
PYRIGHT_SETTINGS = ".pkit/capabilities/software-engineering-python/settings/pyright.json"

#: A `pyproject.toml` whose ruff and pyright configurations each extend the bundle's.
EXTENDS = (
    f'[tool.ruff]\nextend = "{RUFF_SETTINGS}"\n\n[tool.pyright]\nextends = "{PYRIGHT_SETTINGS}"\n'
)


def run_check(
    repo: AdopterRepo, *args: str, environment: Path | None = None
) -> tuple[int, dict[str, Any], str]:
    """Run the floor's check as a process with `--json`, `environment` named as the active
    one where given; its exit code, its document and its standard error."""
    env = {**os.environ}
    env.pop("PKIT_OFFLINE", None)
    env.pop("VIRTUAL_ENV", None)
    if environment is not None:
        env["VIRTUAL_ENV"] = str(environment)
    proc = subprocess.run(
        [sys.executable, str(repo.root / SE_REL / "scripts" / "check.py"), *args, "--json"],
        cwd=repo.root,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    try:
        document = json.loads(proc.stdout)
    except ValueError:
        pytest.fail(f"no document: {proc.stdout}\n{proc.stderr}")
    return proc.returncode, document, proc.stderr


def python_environment(folder: Path) -> Path:
    """`folder`, laid out as a virtual environment of the interpreter this one runs on: its
    `bin/python` runs the counter and the finder and answers pyright for the import path,
    which reaches this environment's packages, pyright's Node runtime among them, through a
    path entry; its `bin/ruff` and `bin/pyright` are those beside this interpreter. Its own
    packages hold no install of project-kit in place, whose entry would point into no
    checkout of the repository under check."""
    here = Path(sys.executable).parent
    for tool in ("ruff", "pyright"):
        assert (here / tool).is_file(), f"{tool} is a development package of project-kit"
    base = Path(sys.executable).resolve()
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "pyvenv.cfg").write_text(
        f"home = {base.parent}\ninclude-system-site-packages = false\nversion = {version}\n",
        encoding="utf-8",
    )
    (folder / "bin").mkdir()
    (folder / "bin" / "python").symlink_to(base)
    for tool in ("ruff", "pyright"):
        (folder / "bin" / tool).symlink_to(here / tool)
    packages = site_packages(folder)
    packages.mkdir(parents=True)
    (packages / "_project_kit_packages.pth").write_text(
        f"{sysconfig.get_paths()['purelib']}\n", encoding="utf-8"
    )
    return folder


def site_packages(environment: Path) -> Path:
    """The folder of `environment`'s own packages."""
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    return environment / "lib" / f"python{version}" / "site-packages"


def install_in_place(environment: Path, name: str, project: Path, entry: Path) -> None:
    """A distribution `name` installed in `environment` in place from `project`, as
    `uv sync` installs a project's own package: its `.pth` file names `entry`, and its
    `direct_url.json` marks it editable (PEP 610)."""
    packages = site_packages(environment)
    info = packages / f"{name}-0.0.0.dist-info"
    info.mkdir()
    (info / "METADATA").write_text(
        f"Metadata-Version: 2.1\nName: {name}\nVersion: 0.0.0\n", encoding="utf-8"
    )
    (info / "direct_url.json").write_text(
        json.dumps({"url": project.as_uri(), "dir_info": {"editable": True}}), encoding="utf-8"
    )
    (info / "RECORD").write_text(
        f"_{name}.pth,,\n{info.name}/METADATA,,\n{info.name}/RECORD,,\n", encoding="utf-8"
    )
    (packages / f"_{name}.pth").write_text(f"{entry}\n", encoding="utf-8")
