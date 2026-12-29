"""One file fetched from a public site on the web, or why not (DEC-010 point 3). It knows nothing of
what the file is for, and stands on the standard library.

- **Only a public site.** An address is judged by `web_address`. Its name is looked up once, each
  address the name leads to must be public, and the connection goes to one of those very addresses,
  so a name that answers otherwise a moment later leads nowhere else. Each redirect is judged anew.
- **Counted as it arrives.** The bytes, whatever the site said their number would be, and the time,
  over the lookup, the connection, the answer's head and each piece of its body.
- **A guest.** It says what it is, sends no cookie, asks for one thing and leaves, and takes a
  site's no as its answer. It asks a site only in its turn, which its caller gives (`Turn`), so
  that calls at once ask no site for two things.
- **Never through a proxy.** A proxy looks names up itself, so what was checked here would not hold.
- **What stops it** is one error, `NotFetched`, whose `why` a caller tells apart, and whose
  `no_network` says that asking another site would end alike."""

from __future__ import annotations

import contextlib
import errno
import http.client
import io
import ipaddress
import os
import socket
import ssl
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any
from urllib.request import getproxies

from _lib.pictures.taking import web_address
from _lib.pictures.taking.in_time import OUT_OF_TIME, RAN_OUT, within
from _lib.pictures.taking.web_address import WebAddress

#: What a site is told asks it.
AGENT = "pkit-product-pictures"

#: The variable that holds a run of the backbone's offline.
OFFLINE_VARIABLE = "PKIT_OFFLINE"

# --- why a file was not fetched ---------------------------------------------------------------

#: The address, or one it was sent on to, may not be asked.
ADDRESS = "address"
#: The site's name leads to an address that is not public.
NOT_PUBLIC = "not-public"
#: Sent on once too often.
REDIRECTS = "redirects"
#: The site answered no, such as 403, or that it is asked too much.
REFUSED = "refused"
#: The site has no such file, or could not answer.
NO_FILE = "no-file"
TOO_HEAVY = "too-heavy"
#: Fewer bytes came than the site said.
CUT_SHORT = "cut-short"
#: The site's name leads nowhere, or the site did not answer as one does.
NO_SITE = "no-site"
#: The network is out of reach: by the offline marker, for a sandbox, behind a proxy, or at all.
OFFLINE = "offline"
SANDBOX = "sandbox"
PROXY = "proxy"
NO_NETWORK = "no-network"

#: Those after which no other site can be asked from here either.
NO_NETWORKS = frozenset((OFFLINE, SANDBOX, PROXY, NO_NETWORK))

#: What a site answers where it does not want to be asked.
_NO = frozenset((401, 402, 403, 407, 429, 451))

_SENT_ON = frozenset((301, 302, 303, 307, 308))

_PIECE = 65536


class NotFetched(Exception):
    """Why a file was not fetched, one of the names above, and in words."""

    def __init__(self, why: str, words: str) -> None:
        super().__init__(words)
        self.why = why

    @property
    def no_network(self) -> bool:
        """Whether no other site can be asked from here either."""
        return self.why in NO_NETWORKS


#: The turn to ask the site of a name, waited for until a moment of the monotonic clock, and held
#: while the block runs. It raises TimeoutError where the turn does not come by then.
Turn = Callable[[str, float], contextlib.AbstractContextManager[None]]


def at_once(_site: str, _by: float) -> contextlib.AbstractContextManager[None]:
    """The turn of a caller that asks for one thing after another."""
    return contextlib.nullcontext()


@dataclass(frozen=True)
class Bounds:
    """How many bytes are received, how many redirects followed, how long a site may say nothing, in
    seconds, the moment of the monotonic clock by which all is done, and how a site's turn is waited
    for."""

    most_bytes: int
    redirects: int
    silent: float
    by: float
    turn: Turn = at_once

    def left(self) -> float:
        """How many seconds are left. Raises NotFetched where none are."""
        left = self.by - time.monotonic()
        if left <= 0:
            raise NotFetched(OUT_OF_TIME, RAN_OUT)
        return left

    def wait(self) -> float:
        """How long the site may now say nothing."""
        return min(self.left(), self.silent)


@dataclass(frozen=True)
class Fetched:
    """A file, the address it came from, after any redirect, and what the site says it is."""

    address: str
    media_type: str
    body: bytes


def fetch(address: str, bounds: Bounds) -> Fetched:
    """The file at `address`. Raises NotFetched."""
    if os.environ.get(OFFLINE_VARIABLE):
        raise NotFetched(OFFLINE, f"this run is held offline (`{OFFLINE_VARIABLE}` is set)")
    asked = _judged(address)
    for _ in range(bounds.redirects + 1):
        answer = _ask(asked, bounds)
        if isinstance(answer, Fetched):
            return answer
        asked = answer
    raise NotFetched(REDIRECTS, f"the site sent it on more than {bounds.redirects} times")


def _judged(address: str, sent_from: str = "") -> WebAddress:
    try:
        return web_address.read(address, sent_from)
    except web_address.Unfit as exc:
        raise NotFetched(ADDRESS, f"the address may not be asked: {exc}") from exc


def _ask(asked: WebAddress, bounds: Bounds) -> Fetched | WebAddress:
    """What `asked` answers: the file, or the address it is sent on to."""
    try:
        with bounds.turn(asked.host, bounds.by), _connected(asked.host, bounds) as connection:
            connection.request("GET", asked.target, headers={"User-Agent": AGENT, "Accept": "*/*"})
            return _answer(asked, connection.getresponse(), bounds)
    except TimeoutError as exc:
        bounds.left()
        raise NotFetched(
            NO_SITE, f"`{asked.host}` said nothing for {bounds.silent:g} seconds"
        ) from exc
    except ssl.SSLCertVerificationError as exc:
        raise NotFetched(NO_SITE, f"the certificate of `{asked.host}` does not hold") from exc
    except http.client.IncompleteRead as exc:
        raise NotFetched(CUT_SHORT, "the file was cut short on its way") from exc
    except (OSError, http.client.HTTPException) as exc:
        raise NotFetched(NO_SITE, f"`{asked.host}` did not answer as a site does") from exc


# --- the connection ---------------------------------------------------------------------------


@contextlib.contextmanager
def _connected(host: str, bounds: Bounds) -> Iterator[http.client.HTTPConnection]:
    """A connection to `host`, at an address judged public, closed at the end."""
    plain = _reached(host, _public_addresses(host, bounds), bounds)
    with contextlib.closing(plain):
        plain.settimeout(bounds.wait())
        with ssl.create_default_context().wrap_socket(plain, server_hostname=host) as secure:
            connection = http.client.HTTPConnection(host, web_address.PORT)
            connection.default_port = web_address.PORT
            connection.auto_open = 0
            connection.sock = _Bounded(secure, bounds)
            yield connection


def _public_addresses(host: str, bounds: Bounds) -> list[str]:
    """The addresses `host` leads to, in the system's order, each of them public."""
    found = [str(each[4][0]) for each in _looked_up(host, bounds)]
    for each in found:
        if not _public(each):
            raise NotFetched(NOT_PUBLIC, f"`{host}` leads to an address that is not public")
    return list(dict.fromkeys(found))


def _looked_up(host: str, bounds: Bounds) -> list[Any]:
    """What the system answers for `host`. Nothing of its own bounds the question."""

    def ask() -> list[Any]:
        return socket.getaddrinfo(host, web_address.PORT, type=socket.SOCK_STREAM)

    try:
        return within(bounds.wait(), ask)
    except TimeoutError:
        raise
    except OSError as exc:
        raise _out_of_reach(exc) or NotFetched(
            NO_SITE,
            f"`{host}` leads nowhere: there is no such site, or the network is out of reach",
        ) from exc


def _public(address: str) -> bool:
    """Whether `address` is one anybody on the internet reaches: none of this machine, of its
    network, of a group of machines, or that carries another inside it that is not."""
    read = ipaddress.ip_address(address)
    if isinstance(read, ipaddress.IPv6Address):
        inner = read.ipv4_mapped
        if inner is None and read in _TRANSLATED:
            inner = ipaddress.IPv4Address(int(read) & 0xFFFFFFFF)
        if inner is not None:
            read = inner
        elif read.sixtofour is not None or read.is_site_local:
            return False
    return read.is_global and not (read.is_multicast or read.is_reserved)


#: The addresses a network without IPv4 gives the sites that have no other.
_TRANSLATED = ipaddress.IPv6Network("64:ff9b::/96")


def _reached(host: str, addresses: list[str], bounds: Bounds) -> socket.socket:
    """A connection to the first of `addresses` that takes one."""
    failure: OSError | None = None
    for each in addresses:
        try:
            return socket.create_connection((each, web_address.PORT), timeout=bounds.wait())
        except OSError as exc:
            failure = exc
    raise (failure and _out_of_reach(failure)) or NotFetched(
        NO_SITE, f"`{host}` took no connection"
    ) from failure


def _out_of_reach(failure: OSError) -> NotFetched | None:
    """What keeps this machine from the network, where `failure` shows it."""
    # A lookup's codes are its own, and on some systems the numbers of the system's errors.
    looked_up = isinstance(failure, socket.gaierror)
    code = None if looked_up else failure.errno
    if code in (errno.EPERM, errno.EACCES):
        return NotFetched(SANDBOX, "a sandbox around this command keeps it from the network")
    answered = code == errno.ECONNREFUSED
    if not answered and {"https", "all"} & getproxies().keys():
        return NotFetched(
            PROXY,
            "this computer, or a sandbox around this command, reaches the network through a "
            "proxy, which this command does not use",
        )
    unanswered = looked_up and failure.errno == socket.EAI_AGAIN
    if unanswered or code in (errno.ENETUNREACH, errno.ENETDOWN):
        return NotFetched(NO_NETWORK, "the network is out of reach")
    return None


class _Bounded(io.RawIOBase):
    """What `http.client` asks of a connection, each piece of it within what is left of the time.
    Who made the connection closes it."""

    def __init__(self, connection: ssl.SSLSocket, bounds: Bounds) -> None:
        super().__init__()
        self._connection = connection
        self._bounds = bounds

    def sendall(self, data: bytes) -> None:
        self._connection.settimeout(self._bounds.wait())
        self._connection.sendall(data)

    def makefile(self, _mode: str) -> io.BufferedReader:
        return io.BufferedReader(_Bounded(self._connection, self._bounds))

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: Any) -> int:
        self._connection.settimeout(self._bounds.wait())
        return self._connection.recv_into(buffer)


# --- the answer -------------------------------------------------------------------------------


def _answer(
    asked: WebAddress, response: http.client.HTTPResponse, bounds: Bounds
) -> Fetched | WebAddress:
    status = response.status
    sent_on = response.getheader("Location")
    if status in _SENT_ON and sent_on:
        return _judged(_as_written(sent_on), str(asked))
    if status in _NO:
        raise NotFetched(REFUSED, f"`{asked.host}` refused it ({status})")
    if status != http.client.OK:
        raise NotFetched(NO_FILE, f"`{asked.host}` gave no file ({status})")
    if response.getheader("Content-Encoding", "identity").strip().lower() != "identity":
        raise NotFetched(NO_FILE, f"`{asked.host}` gave the file packed, unasked")
    body = _received(response, bounds)
    return Fetched(str(asked), response.getheader("Content-Type", ""), body)


def _as_written(header: str) -> str:
    """The text of a header, whose bytes the library reads as Latin-1 and sites write as UTF-8."""
    try:
        return header.encode("latin-1").decode("utf-8")
    except UnicodeError:
        return header


def _received(response: http.client.HTTPResponse, bounds: Bounds) -> bytes:
    """The body, counted as it arrives."""
    if response.length is not None and response.length > bounds.most_bytes:
        raise _too_heavy(bounds)
    body = bytearray()
    while piece := response.read1(_PIECE):
        body += piece
        if len(body) > bounds.most_bytes:
            raise _too_heavy(bounds)
    if response.length:
        raise NotFetched(CUT_SHORT, "the file was cut short on its way")
    return bytes(body)


def _too_heavy(bounds: Bounds) -> NotFetched:
    most = bounds.most_bytes / 1_000_000
    return NotFetched(TOO_HEAVY, f"the file is heavier than {most:g} megabytes")
