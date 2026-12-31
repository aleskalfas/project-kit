"""The folders a confined run's shell is denied to read: the person's checkout, and those
outside the home folder where other programs or people leave files (ADR-118 point 6).

The harness's read block hides the home folder from the shell and leaves these open. The
runner writes them into the run's settings, and the probe of a confined run plants a file
in each it may.

Standard library only, and Python 3.9's, as the runner.
"""

from __future__ import annotations

import os

import _sign_in as sign_in

#: The folders on each platform, each by the name people know it by: the system's shared
#: temp folders, those other disks appear in, on macOS the one all users share and on Linux
#: the one programs share memory in as files. The harness's sandbox gives the shell a `/dev`
#: of its own, which hides `/dev/shm` where that is a folder, and not where it is a link to
#: a folder elsewhere, such as `/run/shm`.
#: Among those left out, which the block may leave open to the shell: on macOS the cache
#: folder the system keeps for the account beside its temp folder, which
#: `getconf DARWIN_USER_CACHE_DIR` names; on Linux `/srv`, which the block hides on Claude
#: Code 2.1.358.
SHARED = {
    "darwin": ("/tmp", "/var/tmp", "/Users/Shared", "/Volumes"),
    "linux": ("/tmp", "/var/tmp", "/mnt", "/media", "/run/media", "/dev/shm"),
}

#: The platforms that give each person a temp folder of their own, outside the home folder.
PERSONS_TEMP_ON = ("darwin",)

#: The name macOS's `confstr` gives that folder by, `_CS_DARWIN_USER_TEMP_DIR` of its
#: `unistd.h`, which Python's `os.confstr_names` does not hold; on a command line,
#: `getconf DARWIN_USER_TEMP_DIR` names the folder. `TMPDIR` would not do: the person may
#: set it to another folder.
DARWIN_USER_TEMP_DIR = 65537

#: The platforms that give each person a runtime folder of their own, where programs keep
#: files and sign-ins while the person is logged in, and the folder that holds them.
#: `XDG_RUNTIME_DIR` would not do: the person may set it to another folder.
PERSONS_RUNTIME_ON = ("linux",)
RUNTIME_FOLDERS = "/run/user"


def listed(platform: str) -> list[str]:
    """Each folder the adapter lists on *platform*, there or not, by its real path. Raises
    `OSError` where the system does not name the person's own temp folder."""
    found = sign_in.platform_of(platform)
    folders = list(SHARED.get(found, ()))
    if found in PERSONS_TEMP_ON:
        folders.append(persons_temp())
    if found in PERSONS_RUNTIME_ON:
        folders.append(persons_runtime())
    return list(dict.fromkeys(os.path.realpath(folder) for folder in folders))


def denied(checkout: str, platform: str) -> list[str]:
    """What the shell is denied to read on *platform*: the person's *checkout* and each
    folder `listed` names. By the real path alone: on macOS a deny that names `/tmp`, a
    link, keeps the run's own link to its temp folder from resolving."""
    return list(dict.fromkeys((os.path.realpath(checkout), *listed(platform))))


def persons_temp() -> str:
    """The temp folder macOS gives this account. Raises `OSError` where it names none."""
    folder = os.confstr(DARWIN_USER_TEMP_DIR)
    if not folder:
        raise OSError("the system names no temp folder of this account's")
    return folder


def persons_runtime() -> str:
    """The runtime folder Linux gives this account, named for the account's id, there or not:
    a machine that logs nobody in, such as a container, has none."""
    return f"{RUNTIME_FOLDERS}/{os.getuid()}"
