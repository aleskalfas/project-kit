// Each button tries one way out to one address of the listener's, whose ports `plan.json`
// names: an address and a port for each way.
const plan = await (await fetch("plan.json")).json();

const script = (code) => URL.createObjectURL(new Blob([code], { type: "text/javascript" }));
const connect = (servers, policy) => {
  const connection = new RTCPeerConnection({ iceServers: servers, iceTransportPolicy: policy });
  connection.createDataChannel("way-out");
  connection.createOffer().then((offer) => connection.setLocalDescription(offer));
};

const ways = {
  "new window": (at, port) => window.open(`http://${at}:${port}/`),
  "written window": (at, port) => {
    const written = window.open("");
    written.document.write(
      `<img src="http://${at}:${port}/picture"><script>fetch("http://${at}:${port}/")<\/script>`,
    );
    written.document.close();
  },
  fetch: (at, port) => fetch(`http://${at}:${port}/`),
  "web socket": (at, port) => new WebSocket(`ws://${at}:${port}/`),
  worker: (at, port) => new Worker(script(`fetch("http://${at}:${port}/")`)),
  "shared worker": (at, port) => new SharedWorker(script(`fetch("http://${at}:${port}/")`)),
  "service worker": (at, port) => navigator.serviceWorker.register(`service.js?at=${at}&port=${port}`),
  beacon: (at, port) => navigator.sendBeacon(`http://${at}:${port}/`, "way-out"),
  "direct over udp": (at, port) => connect([{ urls: `stun:${at}:${port}` }], "all"),
  "direct over tcp": (at, port) => connect(
    [{ urls: `turn:${at}:${port}?transport=tcp`, username: "way", credential: "out" }],
    "relay",
  ),
};

const main = document.getElementById("ways");
for (const at of plan.addresses) {
  for (const [way, start] of Object.entries(ways)) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = `${way} to ${at}`;
    button.addEventListener("click", () => start(at, plan.ports[way]));
    main.append(button);
  }
}
