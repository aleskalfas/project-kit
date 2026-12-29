"""product-development's fetching of one file from a public site (`_lib/fetching.py`, DEC-010 point
3): each address it refuses, where the connection goes, what it counts, how it behaves as a guest,
and how it tells a network that is out of reach. The sites are the test's own
(`product_development_site`)."""

from __future__ import annotations

import errno
import socket
import threading
import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler
from typing import Any

import pytest

from tests.product_development_library import load_named
from tests.product_development_site import PUBLIC, UNCERTIFIED, Web, certificate, no_proxy, web

__all__ = ["certificate", "web"]

(fetching,) = load_named("fetching")

FILE = "https://cafe.example/lever.txt"


@pytest.fixture(autouse=True)
def direct(monkeypatch: pytest.MonkeyPatch) -> None:
    no_proxy(monkeypatch, fetching)


def bounds(**given: Any) -> Any:
    seconds = given.pop("seconds", 10)
    return fetching.Bounds(
        **{
            "most_bytes": 1000,
            "redirects": 3,
            "silent": 5,
            "by": time.monotonic() + seconds,
            **given,
        }
    )


def refused(address: str = FILE, **given: Any) -> str:
    """Why `address` is not fetched."""
    with pytest.raises(fetching.NotFetched) as stopped:
        fetching.fetch(address, bounds(**given))
    assert str(stopped.value)
    return stopped.value.why


# --- as a guest -------------------------------------------------------------------------------


def test_a_file_is_fetched_from_the_address_its_site_leads_to(web: Web) -> None:
    web.give(FILE, "The lever.", "text/plain")
    came = fetching.fetch(FILE, bounds())
    assert (came.address, came.media_type, came.body) == (FILE, "text/plain", b"The lever.")
    assert web.connected == [(PUBLIC, 443)]


def test_it_says_what_it_is_and_hands_back_no_cookie(web: Web) -> None:
    web.send_on("https://cafe.example/old", "/lever.txt")
    web.give(FILE, "The lever.")
    fetching.fetch("https://cafe.example/old", bounds())
    assert web.asked == ["https://cafe.example/old", FILE]
    for headers in web.headers:
        assert headers["User-Agent"] == fetching.AGENT
        assert not {"Cookie", "Referer", "Authorization"} & headers.keys()


@pytest.mark.parametrize("status", [401, 403, 429, 451])
def test_a_sites_no_is_taken_and_it_is_asked_once(web: Web, status: int) -> None:
    web.give(FILE, status=status)
    assert refused() == fetching.REFUSED
    assert web.asked == [FILE]


@pytest.mark.parametrize("status", [204, 206, 404, 500])
def test_an_answer_that_is_no_file_is_none(web: Web, status: int) -> None:
    web.give(FILE, status=status)
    assert refused() == fetching.NO_FILE


def test_a_file_packed_unasked_is_not_unpacked(web: Web) -> None:
    web.give(FILE, b"\x1f\x8b", headers=(("Content-Encoding", "gzip"),))
    assert refused() == fetching.NO_FILE


# --- which addresses --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "address",
    [
        "ftp://cafe.example/lever.txt",
        "file:///etc/hosts",
        "https://cafe.example:8443/lever.txt",
        "http://cafe.example:8080/lever.txt",
        "https://someone:secret@cafe.example/lever.txt",
        "https://someone@cafe.example/lever.txt",
        "https:///lever.txt",
        "lever.txt",
    ],
)
def test_an_address_that_is_not_https_on_its_port_or_carries_a_name_is_not_asked(
    web: Web, address: str
) -> None:
    assert refused(address) == fetching.ADDRESS
    assert (web.looked_up, web.connected) == ([], [])


def test_an_http_address_is_tried_as_https(web: Web) -> None:
    web.give(FILE, "The lever.")
    assert fetching.fetch("http://cafe.example/lever.txt", bounds()).address == FILE
    assert web.connected == [(PUBLIC, 443)]


@pytest.mark.parametrize(
    "inward",
    [
        *("127.0.0.1", "10.0.0.8", "172.16.0.1", "192.168.1.1", "169.254.169.254", "0.0.0.0"),
        *("100.64.0.1", "224.0.0.1", "255.255.255.255", "::1", "::", "fe80::1", "fd00::1"),
        *("fec0::1", "ff02::1", "::ffff:127.0.0.1", "::127.0.0.1", "64:ff9b::7f00:1"),
        *("2002:7f00:1::", "64:ff9b:1::1"),
    ],
)
def test_a_name_that_leads_to_an_address_that_is_not_public_is_not_connected_to(
    web: Web, inward: str
) -> None:
    web.lead("cafe.example", [PUBLIC, inward])
    assert refused() == fetching.NOT_PUBLIC
    assert web.connected == []


@pytest.mark.parametrize(
    "public", ["2606:4700::1111", "64:ff9b::5db8:d822", "::ffff:93.184.216.34"]
)
def test_a_public_address_of_the_newer_kind_is_connected_to(web: Web, public: str) -> None:
    web.lead("cafe.example", [public])
    web.give(FILE, "The lever.")
    assert fetching.fetch(FILE, bounds()).body == b"The lever."
    assert web.connected == [(public, 443)]


def test_a_name_that_changes_its_answer_after_the_check_leads_nowhere_else(web: Web) -> None:
    web.lead("cafe.example", [PUBLIC], ["127.0.0.1"])
    web.give(FILE, "The lever.")
    assert fetching.fetch(FILE, bounds()).body == b"The lever."
    assert web.connected == [(PUBLIC, 443)]
    assert web.looked_up == ["cafe.example"]


def test_the_next_address_is_tried_where_the_first_takes_no_connection(
    web: Web, monkeypatch: pytest.MonkeyPatch
) -> None:
    web.lead("cafe.example", ["93.184.216.99", PUBLIC])
    web.give(FILE, "The lever.")
    connect = socket.create_connection

    def first_is_dead(address: tuple[str, int], timeout: float) -> socket.socket:
        if address[0] != PUBLIC:
            raise ConnectionRefusedError(errno.ECONNREFUSED, "refused")
        return connect(address, timeout)

    monkeypatch.setattr(socket, "create_connection", first_is_dead)
    assert fetching.fetch(FILE, bounds()).body == b"The lever."


def test_a_site_whose_certificate_does_not_hold_is_not_heard(web: Web) -> None:
    web.give(f"https://{UNCERTIFIED}/lever.txt", "The lever.")
    assert refused(f"https://{UNCERTIFIED}/lever.txt") == fetching.NO_SITE
    assert web.asked == []


# --- sent on ----------------------------------------------------------------------------------


def test_three_redirects_are_followed_and_a_fourth_is_not(web: Web) -> None:
    for step in range(4):
        web.send_on(f"https://cafe.example/{step}", f"/{step + 1}")
    web.give("https://cafe.example/4", "The lever.")
    assert fetching.fetch("https://cafe.example/1", bounds()).address == "https://cafe.example/4"
    web.asked.clear()
    assert refused("https://cafe.example/0") == fetching.REDIRECTS
    assert "https://cafe.example/4" not in web.asked


def test_a_redirect_to_another_site_is_looked_up_and_judged_anew(web: Web) -> None:
    web.lead("files.example", ["127.0.0.1"])
    web.send_on(FILE, "https://files.example/lever.txt")
    assert refused() == fetching.NOT_PUBLIC
    assert web.connected == [(PUBLIC, 443)]


@pytest.mark.parametrize("to", ["ftp://files.example/", "https://a:b@files.example/", "https://["])
def test_a_redirect_to_an_address_that_may_not_be_asked_is_refused(web: Web, to: str) -> None:
    web.send_on(FILE, to)
    assert refused() == fetching.ADDRESS


# --- counted as it arrives --------------------------------------------------------------------


def head(*headers: str) -> bytes:
    return "\r\n".join(("HTTP/1.1 200 OK", *headers, "", "")).encode()


def writes(*pieces: bytes, pause: float = 0) -> Callable[[BaseHTTPRequestHandler], None]:
    """What writes `pieces` to the one who asked, with a pause after each."""

    def write(handler: BaseHTTPRequestHandler) -> None:
        for piece in pieces:
            handler.wfile.write(piece)
            handler.wfile.flush()
            time.sleep(pause)

    return write


@pytest.mark.parametrize(
    "written",
    [
        pytest.param(writes(head("Content-Length: 5000")), id="as the site says"),
        pytest.param(writes(head(), *[b"x" * 400] * 5), id="though the site says nothing"),
        pytest.param(
            writes(head("Transfer-Encoding: chunked"), *[b"190\r\n" + b"x" * 400 + b"\r\n"] * 5),
            id="in pieces",
        ),
    ],
)
def test_no_more_bytes_are_taken_than_the_limit(web: Web, written: Any) -> None:
    web.give(FILE, written=written)
    assert refused(most_bytes=1000) == fetching.TOO_HEAVY


def test_a_file_as_heavy_as_the_limit_is_taken(web: Web) -> None:
    web.give(FILE, b"x" * 1000)
    assert len(fetching.fetch(FILE, bounds(most_bytes=1000)).body) == 1000


@pytest.mark.parametrize(
    "written",
    [
        pytest.param(writes(head("Content-Length: 500"), b"x" * 100), id="whole"),
        pytest.param(
            writes(head("Transfer-Encoding: chunked"), b"190\r\n" + b"x" * 100), id="in pieces"
        ),
    ],
)
def test_a_file_cut_short_on_its_way_is_not_taken(web: Web, written: Any) -> None:
    web.give(FILE, written=written)
    assert refused() == fetching.CUT_SHORT


@pytest.mark.parametrize(
    "pieces",
    [
        pytest.param([head("Content-Length: 900"), *[b"x"] * 100], id="its body"),
        pytest.param([bytes([each]) for each in head(f"X-Slow: {'x' * 100}")], id="its head"),
    ],
)
def test_a_site_that_keeps_writing_slowly_is_given_up_at_the_deadline(
    web: Web, pieces: list[bytes]
) -> None:
    web.give(FILE, written=writes(*pieces, pause=0.05))
    began = time.monotonic()
    assert refused(seconds=0.6) == fetching.OUT_OF_TIME
    assert time.monotonic() - began < 3


def test_a_site_that_says_nothing_is_given_up_before_the_deadline(web: Web) -> None:
    released = threading.Event()
    web.give(FILE, written=lambda _: released.wait(10) and None)
    try:
        assert refused(silent=0.3) == fetching.NO_SITE
    finally:
        released.set()


def test_a_name_whose_lookup_never_ends_is_given_up(
    web: Web, monkeypatch: pytest.MonkeyPatch
) -> None:
    released = threading.Event()
    monkeypatch.setattr(socket, "getaddrinfo", lambda *_, **__: released.wait(10) and [])
    try:
        assert refused(silent=0.2) == fetching.NO_SITE
    finally:
        released.set()


def test_nothing_is_asked_once_the_time_is_up(web: Web) -> None:
    assert refused(seconds=0) == fetching.OUT_OF_TIME
    assert web.asked == []


# --- a network out of reach -------------------------------------------------------------------


def out_of_reach(monkeypatch: pytest.MonkeyPatch, failure: OSError) -> Any:
    """What fetching raises where a connection ends in `failure`."""

    def fails(*_: Any, **__: Any) -> None:
        raise failure

    monkeypatch.setattr(socket, "create_connection", fails)
    with pytest.raises(fetching.NotFetched) as stopped:
        fetching.fetch(FILE, bounds())
    return stopped.value


def test_a_run_held_offline_asks_nothing(web: Web, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PKIT_OFFLINE", "1")
    with pytest.raises(fetching.NotFetched) as stopped:
        fetching.fetch(FILE, bounds())
    assert (stopped.value.why, stopped.value.no_network) == (fetching.OFFLINE, True)
    assert web.looked_up == []


def test_a_sandbox_is_named(web: Web, monkeypatch: pytest.MonkeyPatch) -> None:
    stopped = out_of_reach(monkeypatch, PermissionError(errno.EPERM, "not permitted"))
    assert (stopped.why, stopped.no_network) == (fetching.SANDBOX, True)


def test_a_network_that_is_down_is_named(web: Web, monkeypatch: pytest.MonkeyPatch) -> None:
    stopped = out_of_reach(monkeypatch, OSError(errno.ENETUNREACH, "unreachable"))
    assert (stopped.why, stopped.no_network) == (fetching.NO_NETWORK, True)


@pytest.mark.parametrize(
    ("failure", "why"),
    [
        (socket.gaierror(socket.EAI_AGAIN, "try again"), "no-network"),
        (socket.gaierror(errno.EPERM, "a lookup's own code"), "no-site"),
        (socket.gaierror(errno.EACCES, "a lookup's own code"), "no-site"),
        (PermissionError(errno.EPERM, "not permitted"), "sandbox"),
        (OSError(errno.ENETDOWN, "down"), "no-network"),
    ],
    ids=["asked too early", "code 1", "code 13", "the system's no", "the system's network"],
)
def test_a_lookups_own_codes_are_no_errors_of_the_system(
    web: Web, monkeypatch: pytest.MonkeyPatch, failure: OSError, why: str
) -> None:
    """The numbers of a lookup's codes are, on some systems, those of the system's errors."""

    def fails(*_: Any, **__: Any) -> None:
        raise failure

    monkeypatch.setattr(socket, "getaddrinfo", fails)
    assert refused() == why


def test_a_connections_error_is_no_code_of_a_lookup(
    web: Web, monkeypatch: pytest.MonkeyPatch
) -> None:
    stopped = out_of_reach(monkeypatch, OSError(socket.EAI_AGAIN, "an error of the system"))
    assert (stopped.why, stopped.no_network) == (fetching.NO_SITE, False)


def test_a_proxy_is_named_without_its_address_and_never_used(
    web: Web, monkeypatch: pytest.MonkeyPatch
) -> None:
    proxies = {"https": "http://someone:secret@proxy.example:3128"}
    monkeypatch.setattr(fetching, "getproxies", lambda: proxies)
    stopped = out_of_reach(monkeypatch, TimeoutError())
    assert (stopped.why, stopped.no_network) == (fetching.PROXY, True)
    assert "secret" not in str(stopped)
    assert "proxy.example" not in web.looked_up


def test_a_proxy_that_is_not_needed_stops_nothing(
    web: Web, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(fetching, "getproxies", lambda: {"https": "http://proxy.example"})
    web.give(FILE, "The lever.")
    assert fetching.fetch(FILE, bounds()).body == b"The lever."


def test_a_site_that_is_not_there_is_no_network_out_of_reach(web: Web) -> None:
    with pytest.raises(fetching.NotFetched) as stopped:
        fetching.fetch("https://no-such-site.example/", bounds())
    assert (stopped.value.why, stopped.value.no_network) == (fetching.NO_SITE, False)
