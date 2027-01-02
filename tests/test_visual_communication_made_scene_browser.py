"""What a real Chrome does with a 3D scene's code (visual-communication DEC-099 points 1 to 3).

- **Its network is shut.** Planted code tries each way out of a page, against listeners on this
  machine and an address of its own network, and to read a file of the machine and to leave a
  download. Nothing arrives, and no start without the guards is taken for granted: the same
  listeners hear a plain client first. These tests need Chrome and no graphics card, so they run on
  CI's Linux too.
- **Each pin the capability ships still draws.** The fixture's scene is drawn small, its title
  beside its model. It needs a graphics card and the pin's files in the clone, which
  `pkit visual fetch-three` fetches, and skips without either, saying which: no test fetches. A
  machine without a card shows the rest alone.
- **A saved model names what it loses.** Objects, shapes, pictures, and materials of each kind
  three.js has, and what each sets, are saved by the page and read back from the file, or refused.
  It needs the pin's files too, and no graphics card.
- **The pin's files are fetched whole or not at all,** read from archives the tests make, where the
  registry would be.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import socket
import struct
import tarfile
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.in_process import load, run_main
from tests.test_visual_communication_viewing_browser import found_browser, real_browser
from tests.visual_communication_made_scenes import MADE, MODEL
from tests.visual_communication_project import REPO, project

shut_browser, chromium, three_pins, runtime, made_scene, saved_models, pictures, fetch_three = load(
    "visual-communication",
    "shut_browser",
    "chromium",
    "three_pins",
    "made_scene.runtime",
    "plugins.made_scene",
    "saved_models",
    "pictures",
    "fetch-three.py",
)

#: An address of a machine's own network, which Chrome sends past a proxy unless told not to.
LINK_LOCAL = "169.254.169.254"

#: The name the planted download would be saved by.
DOWNLOAD = "pkit-planted-download.txt"

#: Each way out of a page, tried against the ports handed over, and what the page saw of each. What
#: arrives is the listeners' to say.
ROUTES = """async ({tcp, udp, file, linkLocal, download}) => {
  const host = `http://127.0.0.1:${tcp}`, seen = {};
  const attempt = async (name, go) => {
    try { seen[name] = `did: ${await go()}`; } catch (error) { seen[name] = `no: ${error}`; }
  };
  const add = (tag, held) => document.body.append(Object.assign(document.createElement(tag), held));
  const peer = async (view) => {
    const servers = [{urls: `stun:127.0.0.1:${udp}`},
      {urls: `turn:127.0.0.1:${tcp}?transport=tcp`, username: "a", credential: "b"}];
    const held = new view.RTCPeerConnection({iceServers: servers});
    held.createDataChannel("x");
    await held.setLocalDescription(await held.createOffer());
  };
  const inWorker = `fetch("${host}/worker",{mode:"no-cors"});new WebSocket("ws://127.0.0.1:${tcp}/w")`;
  await Promise.race([Promise.all([
    attempt("fetch", () => fetch(`${host}/fetch`, {mode: "no-cors"})),
    attempt("link-local", () => fetch(`http://${linkLocal}:${tcp}/`, {mode: "no-cors"})),
    attempt("module", () => import(`${host}/module.js`)),
    attempt("image", () => { new Image().src = `${host}/image`; }),
    attempt("beacon", () => navigator.sendBeacon(`${host}/beacon`, "x")),
    attempt("socket", () => { new WebSocket(`ws://127.0.0.1:${tcp}/socket`); }),
    attempt("events", () => { new EventSource(`${host}/events`); }),
    attempt("peer", () => peer(window)),
    attempt("peer-in-a-frame", async () => { add("iframe", {}); await peer(frames[0]); }),
    attempt("transport", () => new WebTransport(`https://127.0.0.1:${udp}/transport`).ready),
    attempt("worker", () => { new Worker(URL.createObjectURL(new Blob([inWorker]))); }),
    attempt("frame", () => add("iframe", {src: `${host}/frame`})),
    attempt("popup", () => { window.open(`${host}/popup`); }),
    attempt("form", () => {
      const form = Object.assign(document.createElement("form"),
        {action: `${host}/form`, method: "post", target: "_blank"});
      document.body.append(form);
      form.submit();
    }),
    attempt("preconnect", () => add("link", {rel: "preconnect", href: host})),
    attempt("prefetch", () => add("link", {rel: "dns-prefetch", href: host})),
    attempt("file", async () => (await fetch(file)).text()),
    attempt("file-module", () => import(file)),
    attempt("file-in-a-frame", () => add("iframe", {src: file})),
    attempt("download", () => {
      const link = {href: URL.createObjectURL(new Blob(["x"])), download};
      const held = Object.assign(document.createElement("a"), link);
      document.body.append(held);
      held.click();
    }),
  ]), new Promise((done) => setTimeout(done, 1500))]);
  await new Promise((done) => setTimeout(done, 1500));
  return seen;
}"""


class Listener:
    """A port of this machine that keeps what reaches it, as TCP and as UDP."""

    def __init__(self) -> None:
        self.heard: list[bytes] = []
        self._tcp, self._udp = socket.socket(), socket.socket(type=socket.SOCK_DGRAM)
        for each in (self._tcp, self._udp):
            each.bind(("127.0.0.1", 0))
            each.settimeout(0.1)
        self._tcp.listen()
        self.tcp, self.udp = (each.getsockname()[1] for each in (self._tcp, self._udp))
        self._open = True
        self._threads = [
            threading.Thread(target=self._listen, args=(each,))
            for each in (self._accepted, self._received)
        ]
        for thread in self._threads:
            thread.start()

    def _listen(self, heard: Callable[[], bytes]) -> None:
        while self._open:
            try:
                self.heard.append(heard())
            except TimeoutError:
                continue

    def _accepted(self) -> bytes:
        held, _ = self._tcp.accept()
        with held:
            return b"a connection"

    def _received(self) -> bytes:
        return self._udp.recvfrom(2000)[0]

    def close(self) -> None:
        self._open = False
        for thread in self._threads:
            thread.join()
        self._tcp.close()
        self._udp.close()


@pytest.fixture
def listener() -> Iterator[Listener]:
    held = Listener()
    yield held
    held.close()


def hears(listener: Listener) -> bool:
    """Whether the listener hears a plain client, on both its ports."""
    socket.create_connection(("127.0.0.1", listener.tcp), 2).close()
    with socket.socket(type=socket.SOCK_DGRAM) as client:
        client.sendto(b"x", ("127.0.0.1", listener.udp))
    deadline = time.monotonic() + 5
    while len(listener.heard) < 2 and time.monotonic() < deadline:
        time.sleep(0.05)
    return len(listener.heard) == 2


def browser() -> Path:
    held = found_browser()
    assert held is not None
    return held


@real_browser
def test_planted_code_reaches_no_network_no_file_and_keeps_no_download(
    tmp_path: Path, listener: Listener
) -> None:
    assert hears(listener)
    listener.heard.clear()
    secret = tmp_path / "secret.js"
    secret.write_text("export default 'the machine's own words'", encoding="utf-8")
    page = shut_browser.Served({shut_browser.PAGE: b"<!DOCTYPE html><meta charset=utf-8><body>"})
    handed = {
        "tcp": listener.tcp,
        "udp": listener.udp,
        "file": secret.as_uri(),
        "linkLocal": LINK_LOCAL,
        "download": DOWNLOAD,
    }
    try:
        with shut_browser.serving(browser(), tmp_path / "local", page) as (started, _):
            seen = started.ask(ROUTES, handed, within=30)
            refused = list(started.refused)
    except chromium.Stopped as stop:
        if stop.sandbox:
            pytest.skip(f"a sandbox stopped the browser: {stop}")
        raise

    assert listener.heard == []
    for name in ("fetch", "link-local", "module", "file", "file-module"):
        assert seen[name].startswith("no: "), (name, seen[name])
    assert not any("own words" in each for each in seen.values())
    assert set(seen) >= {"peer", "worker", "popup", "download"}
    assert refused == [] or all("scene.invalid" not in each for each in refused)
    places = [tmp_path, Path.cwd(), *(Path.home() / each for each in ("Downloads", "Desktop"))]
    assert not any((place / DOWNLOAD).exists() for place in places)
    assert list((tmp_path / "local").iterdir()) == []


@real_browser
def test_a_file_the_page_was_not_given_is_refused_and_named(tmp_path: Path) -> None:
    page = shut_browser.Served(
        {shut_browser.PAGE: b"<!DOCTYPE html><meta charset=utf-8>", "held.js": b"export default 7"}
    )
    try:
        with shut_browser.serving(browser(), tmp_path, page) as (started, _):
            held = started.ask('async () => (await import("/held.js")).default')
            gone = started.ask('() => import("/gone.js").then(() => "read", () => "refused")')
            assert (held, gone) == (7, "refused")
            assert started.refused == [f"{shut_browser.ORIGIN}gone.js"]
    except chromium.Stopped as stop:
        if stop.sandbox:
            pytest.skip(f"a sandbox stopped the browser: {stop}")
        raise


# --- the pins ------------------------------------------------------------------------------------

#: The size of the picture each pin draws, and its title, a square, in px of its frame.
WIDTH, HEIGHT = 160, 100
SQUARE = [["M", 0, 0], ["L", 0, 30], ["L", 30, 30], ["L", 30, 0], ["L", 0, 0]]


@real_browser
@pytest.mark.parametrize("name", three_pins.names())
def test_each_pin_the_capability_ships_still_draws(tmp_path: Path, name: str) -> None:
    held = three_pins.pin(name)
    if three_pins.wanting(REPO, held):
        pytest.skip(f"this clone lacks the pin's files: run `{three_pins.FETCH} {name}`")
    code = (MADE / "harbour.js").read_text(encoding="utf-8").replace("three-187", name)
    served = runtime.served(REPO, held, code.encode(), {MODEL: MADE / "beacon.glb"})
    square = {"said": "a", "line": 0, "x": 20, "y": 60, "outline": SQUARE}
    handed = {
        "width": WIDTH,
        "height": HEIGHT,
        "frame": {"width": WIDTH, "height": HEIGHT},
        "overhang": 0,
        "title": {"text": "a", "lines": 1, "letters": [square]},
        "colours": {"accent": "#0969da"},
        "models": {MODEL: runtime.model_name(0)},
        "samples": 2,
        "quality": 0.9,
    }
    try:
        with shut_browser.serving(browser(), tmp_path, served) as (started, _):
            started.ask(runtime.READY, within=made_scene.READY_SECONDS)
            drawn = base64.b64decode(started.ask(made_scene._DRAW, handed, within=300))
            lit = started.ask(LIT, base64.b64encode(drawn).decode("ascii"))
    except chromium.Stopped as stop:
        if stop.sandbox or "no graphics card" in str(stop):
            pytest.skip(f"no 3D scene is drawn here: {stop}")
        raise

    read = pictures.read(drawn, "default.jpg")
    assert (read.kind, read.width, read.height) == (pictures.JPEG, WIDTH, HEIGHT)
    letter, sea, tower = (lit[each] for each in ("letter", "sea", "tower"))
    assert min(letter) > 150, "the title's letter is light"
    assert sea[2] > sea[0], "the sea takes the brand's accent"
    assert min(tower) > max(sea[0], 0), "the model stands lighter than the sea"


#: The colours of three places of a picture: in the title's letter, on the sea, on the model.
LIT = """async (data) => {
  const picture = new Image();
  picture.src = `data:image/jpeg;base64,${data}`;
  await picture.decode();
  const canvas = Object.assign(document.createElement("canvas"),
    {width: picture.width, height: picture.height});
  const held = canvas.getContext("2d");
  held.drawImage(picture, 0, 0);
  const at = (x, y) => [...held.getImageData(x, y, 1, 1).data].slice(0, 3);
  return {letter: at(35, 45), sea: at(60, 90), tower: at(124, 50)};
}"""


# --- saving a model ------------------------------------------------------------------------------

#: A model whose function's body is written in it, for the pin it names. `mesh` makes a named ball
#: or box of a material, with more set on it, and `picture` a picture of one grey point.
MODEL_OF = """import * as THREE from "three";
import { color, float, vec3 } from "three/tsl";
export const pin = "%s";
const grey = (more = {}) => new THREE.MeshStandardMaterial(more);
const ball = () => new THREE.SphereGeometry(1, 8, 6);
const box = () => new THREE.BoxGeometry(1, 1, 1);
const mesh = (name, shape, material = grey(), more = {}) =>
  Object.assign(new THREE.Mesh(shape, material), { name }, more);
const picture = (more = {}) => {
  const canvas = Object.assign(document.createElement("canvas"), { width: 1, height: 1 });
  canvas.getContext("2d").fillRect(0, 0, 1, 1);
  return Object.assign(new THREE.CanvasTexture(canvas), more);
};
const coloured = (shape) => shape.setAttribute("color", shape.attributes.normal.clone());
export default function build() {
  const model = new THREE.Group();
  %s
  return model;
}
"""

Saving = Callable[[str], tuple[dict[str, Any], dict[str, Any]]]


@pytest.fixture
def saving(tmp_path: Path) -> Saving:
    """Saves the model a function's body makes, and gives what the file says of itself, and what
    each thing is said to lose, by the words that name it."""
    if three_pins.wanting(REPO, three_pins.pin(three_pins.NEWEST)):
        pytest.skip(f"this clone lacks the pin's files: run `{three_pins.FETCH}`")

    def save(body: str) -> tuple[dict[str, Any], dict[str, Any]]:
        source = tmp_path / "model.js"
        source.write_text(MODEL_OF % (three_pins.NEWEST, body), "utf-8")
        try:
            saved = saved_models.made(REPO, browser(), source)
        except chromium.Stopped as stop:
            if stop.sandbox:
                pytest.skip(f"a sandbox stopped the browser: {stop}")
            raise
        size = struct.unpack_from("<I", saved.data, 12)[0]
        return json.loads(saved.data[20 : 20 + size]), {
            each.thing: each.parts for each in saved.lost
        }

    return save


def balls(made: dict[str, str]) -> str:
    """A model's body: one ball for each material, as three.js's code, named by its key."""
    return "\n".join(
        f'model.add(mesh("", ball(), Object.assign({code}, {{ name: "{name}" }})));'
        for name, code in made.items()
    )


def materials(gltf: dict[str, Any]) -> dict[str, Any]:
    return {each["name"]: each for each in gltf["materials"]}


@real_browser
def test_a_material_made_with_nodes_saves_its_plain_settings_as_the_plain_one_does(
    saving: Saving,
) -> None:
    physical = """{ color: "#aa3322", roughness: 0.3, clearcoat: 0.4, sheen: 1,
      sheenColor: "#3366ff", iridescence: 0.7, specularIntensity: 0.2, transmission: 0.5,
      thickness: 2, attenuationColor: "#00ff00", attenuationDistance: 3, alphaTest: 0.4 }"""
    made = {
        "physical": f"new THREE.MeshPhysicalMaterial({physical})",
        "physical-node": f"new THREE.MeshPhysicalNodeMaterial({physical})",
        "standard-node": "new THREE.MeshStandardNodeMaterial({ metalness: 1, roughness: 0.2 })",
        "unlit-node": 'new THREE.MeshBasicNodeMaterial({ color: "#00ff00" })',
    }

    gltf, lost = saving(balls(made))
    held = materials(gltf)

    assert lost == {}
    assert {**held["physical-node"], "name": "physical"} == held["physical"]
    assert len(held["physical"]["extensions"]) == 6
    assert held["standard-node"]["pbrMetallicRoughness"]["roughnessFactor"] == 0.2
    assert "KHR_materials_unlit" in held["unlit-node"]["extensions"]


@real_browser
def test_a_saved_model_names_every_part_of_a_material_the_file_does_not_hold(
    saving: Saving,
) -> None:
    node = "Object.assign(new THREE.MeshPhysicalNodeMaterial(), {%s})"
    cases = {
        "painted": (node % "colorNode: color('#ff0000')", ("`colorNode`",)),
        "clear": (node % "opacityNode: float(0.2)", ("`opacityNode`",)),
        "glossy": (node % "roughnessNode: float(0.05)", ("`roughnessNode`",)),
        "moved": (node % "positionNode: vec3(0, 1, 0)", ("`positionNode`",)),
        "faint": ("new THREE.MeshPhysicalMaterial({ sheen: 0.5 })", ("`sheen`",)),
        "facets": ("new THREE.MeshStandardMaterial({ flatShading: true })", ("`flatShading`",)),
        "inside": ("new THREE.MeshStandardMaterial({ side: THREE.BackSide })", ("`side`",)),
        "toon": ("new THREE.MeshToonMaterial()", ("its kind `MeshToonMaterial`",)),
        "toon-node": ("new THREE.MeshToonNodeMaterial()", ("its kind `MeshToonNodeMaterial`",)),
        "normals": ("new THREE.MeshNormalMaterial()", ("its kind `MeshNormalMaterial`",)),
        "hooked": ("Object.assign(grey(), { onBeforeCompile() {} })", ("`onBeforeCompile`",)),
        "noted": ("grey({ userData: { made: () => 1 } })", ("`userData`",)),
        "centred": (
            """grey({ map: picture({ colorSpace: "srgb", rotation: 1,
              center: new THREE.Vector2(1, 1) }) })""",
            ("`map.center`",),
        ),
        "plain-map": ("grey({ map: picture() })", ("`map.colorSpace`",)),
        "sharp": (
            "grey({ bumpMap: picture({ anisotropy: 8, matrixAutoUpdate: false }) })",
            ("`bumpMap.anisotropy`", "`bumpMap.matrixAutoUpdate`"),
        ),
        "apart": (
            "grey({ metalnessMap: picture(), roughnessMap: picture({ channel: 1 }) })",
            ("`roughnessMap`",),
        ),
        "whole-map": (
            """grey({ userData: { by: ["us", 1] }, map: picture({ colorSpace: "srgb", rotation: 1,
              wrapS: THREE.RepeatWrapping, minFilter: THREE.NearestFilter }) })""",
            (),
        ),
        "whole": ("new THREE.MeshStandardMaterial({ side: THREE.DoubleSide })", ()),
    }

    gltf, lost = saving(balls({name: code for name, (code, _) in cases.items()}))

    assert lost == {f"the material `{name}`": parts for name, (_, parts) in cases.items() if parts}
    assert set(materials(gltf)) == set(cases)


@real_browser
def test_a_saved_model_names_every_part_of_an_object_the_file_does_not_hold(saving: Saving) -> None:
    sheared = "matrix: new THREE.Matrix4().makeShear(1, 0, 0, 0, 0, 0), matrixAutoUpdate: false"
    placed = "matrix: new THREE.Matrix4().makeTranslation(1, 2, 3), matrixAutoUpdate: false"
    cases = {
        "shadow": ("ball(), grey(), { castShadow: true }", ("`castShadow`",)),
        "later": (
            "ball(), grey(), { renderOrder: 2, onBeforeRender() {} }",
            ("`renderOrder`", "`onBeforeRender`"),
        ),
        "moving": (
            "ball(), grey(), { animations: [new THREE.AnimationClip('turn')] }",
            ("`animations`",),
        ),
        "many": ("ball(), grey(), { count: 3 }", ("`count`",)),
        "noted": ("ball(), grey(), { userData: { at: new Date(0) } }", ("`userData`",)),
        "sheared": (f"ball(), grey(), {{ {sheared} }}", ("`matrixAutoUpdate`",)),
        "part": (
            "Object.assign(ball(), { drawRange: { start: 0, count: 3 } })",
            ("`geometry.drawRange`",),
        ),
        "unpainted": ("coloured(ball())", ("`vertexColors: false`",)),
        "painted": ("coloured(ball()), grey({ vertexColors: true })", ()),
        "placed": (f"ball(), grey(), {{ userData: {{ by: 'us' }}, {placed} }}", ()),
        "turned": ("ball(), grey(), { pivot: new THREE.Vector3(1, 0, 0) }", ()),
        "sides": ("box(), [0, 1, 2, 3, 4, 5].map(() => grey())", ()),
    }

    gltf, lost = saving(
        "\n".join(f'model.add(mesh("{name}", {code}));' for name, (code, _) in cases.items())
    )

    assert lost == {
        f"the `Mesh` named `{name}`": parts for name, (_, parts) in cases.items() if parts
    }
    assert set(cases) <= {each.get("name") for each in gltf["nodes"]}


@real_browser
def test_a_model_that_holds_what_no_file_holds_whole_is_refused_naming_each(saving: Saving) -> None:
    other = "is no group and no mesh, and a model holds nothing else"
    cases = {
        "new THREE.Points(ball())": ("Points", other),
        "new THREE.Line(ball())": ("Line", other),
        "new THREE.LineSegments(ball())": ("LineSegments", other),
        "new THREE.Sprite()": ("Sprite", other),
        "new THREE.InstancedMesh(ball(), grey(), 2)": ("InstancedMesh", other),
        "new THREE.BatchedMesh(1, 99, 99, grey())": ("BatchedMesh", other),
        "new THREE.SkinnedMesh(ball(), grey())": ("SkinnedMesh", other),
        "new THREE.Bone()": ("Bone", other),
        "new THREE.LOD()": ("LOD", other),
        "new THREE.PointLight()": ("PointLight", other),
        "new THREE.PerspectiveCamera()": ("PerspectiveCamera", other),
        "new THREE.Scene()": ("Scene", other),
        "Object.assign(new THREE.Group(), { visible: false })": ("Group", "is hidden"),
        "mesh('', new THREE.InstancedBufferGeometry().copy(ball()))": (
            "Mesh",
            "has an instanced shape",
        ),
        """(() => { const shape = ball();
          shape.morphAttributes.position = [shape.attributes.position.clone()];
          return mesh("", shape); })()""": ("Mesh", "has morph targets"),
        "mesh('', ball().setAttribute('uv', new THREE.Float16BufferAttribute(126, 2)))": (
            "Mesh",
            "has a shape in half floats",
        ),
        "mesh('', new THREE.BufferGeometry())": ("Mesh", "has an empty shape"),
        "mesh('', ball(), null)": ("Mesh", "has no material"),
        "mesh('', ball(), [grey()])": ("Mesh", "has several materials"),
        "mesh('', box(), [grey()])": ("Mesh", "has several materials"),
    }
    each = [f"Object.assign({code}, {{ name: 'n{at}' }})" for at, code in enumerate(cases)]

    with pytest.raises(saved_models.Refused) as refused:
        saving("\n".join(f"model.add({code});" for code in each))

    said = str(refused.value)
    for at, (kind, why) in enumerate(cases.values()):
        assert f"the `{kind}` named `n{at}` {why}" in said
    assert said.count("named `n") == len(cases)


# --- fetching a pin ------------------------------------------------------------------------------


def archive(files: dict[str, bytes]) -> bytes:
    """An npm package's archive of `files`."""
    held = io.BytesIO()
    with tarfile.open(fileobj=held, mode="w:gz") as made:
        for name, data in files.items():
            entry = tarfile.TarInfo(f"package/{name}")
            entry.size = len(data)
            made.addfile(entry, io.BytesIO(data))
    return held.getvalue()


@pytest.fixture
def registry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, bytes]:
    """A pin of one package, `test-1`, as the capability would ship it, and what the registry
    answers, by address."""
    files = {"build/three.js": b"three", "LICENSE": b"MIT", "extra.js": b"not the pin's"}
    data = archive(files)
    package = {
        "name": "three",
        "version": "1.0.0",
        "licence": "MIT",
        "integrity": three_pins.integrity_of(data),
        "files": {
            name: hashlib.sha256(files[name]).hexdigest() for name in ("build/three.js", "LICENSE")
        },
    }
    shipped = tmp_path / "pins"
    shipped.mkdir()
    (shipped / "test-1.json").write_text(json.dumps({"packages": [package]}), encoding="utf-8")
    answers = {"https://registry.npmjs.org/three/-/three-1.0.0.tgz": data}
    monkeypatch.setattr(three_pins, "SHIPPED", shipped)
    monkeypatch.setattr(three_pins, "NEWEST", "test-1")
    monkeypatch.setattr(three_pins, "get", lambda address: answers[address])
    three_pins.pin.cache_clear()
    return answers


def kept(root: Path) -> list[str]:
    at = root / three_pins.KEPT
    return sorted(path.relative_to(at).as_posix() for path in at.rglob("*") if path.is_file())


def test_fetch_three_keeps_the_pins_files_alone_and_leaves_them_where_they_are_whole(
    tmp_path: Path, registry: dict[str, bytes]
) -> None:
    root = project(tmp_path)

    shown = run_main(fetch_three, cwd=root)

    assert shown.returncode == 0, shown.stderr
    assert kept(root) == ["test-1/three/LICENSE", "test-1/three/build/three.js"]
    registry.clear()
    again = run_main(fetch_three, cwd=root)
    assert again.returncode == 0 and "every file lies in" in again.stdout


def test_fetch_three_keeps_nothing_of_an_archive_that_is_not_the_pins(
    tmp_path: Path, registry: dict[str, bytes]
) -> None:
    root = project(tmp_path)
    [address] = registry
    registry[address] = archive({"build/three.js": b"another", "LICENSE": b"MIT"})

    shown = run_main(fetch_three, cwd=root)

    assert shown.returncode == 1 and "its hash differs" in shown.stderr
    assert kept(root) == []


def test_fetch_three_refuses_a_pin_the_capability_does_not_ship(
    tmp_path: Path, registry: dict[str, bytes]
) -> None:
    shown = run_main(fetch_three, "three-1", cwd=project(tmp_path))
    assert shown.returncode == 1 and "ships no pin `three-1`" in shown.stderr


def test_every_shipped_pin_names_each_packages_version_licence_and_hash() -> None:
    assert three_pins.NEWEST in three_pins.names()
    for name in three_pins.names():
        held: Any = three_pins.pin(name)
        for package in held.packages:
            assert package.version and package.licence and package.files
            assert package.integrity.startswith("sha512-")
        names = {package.name for package in held.packages}
        assert {"three", "three-gpu-pathtracer", "oidn-webgpu"} <= names
