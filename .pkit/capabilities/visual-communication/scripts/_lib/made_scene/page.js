// The page a 3D scene or a model is made in: what the command calls, and what went wrong there.

const held = { ready: false, failed: null, errors: [] };
window.pkit = held;

const LONGEST = 1500;
const said = (value) => (value?.stack ? String(value) : String(value?.message ?? value));
const note = (value) => held.errors.push(said(value).slice(0, LONGEST));

// three.js reports a shader it cannot make, or a lost card, here alone.
const report = console.error;
console.error = (...values) => {
  note(values.map(said).join(" "));
  report(...values);
};
addEventListener("error", (event) => note(event.error ?? event.message));
addEventListener("unhandledrejection", (event) => note(event.reason));

// Calls `make` with the code's module. What three.js reported on the way stops it, since a
// picture or a model made past an error may lack a part of the scene.
held.run = async (module, name, handed) => {
  held.errors.length = 0;
  const made = await (await import(module))[name](handed);
  if (held.errors.length) throw new Error(held.errors.join("; "));
  return made;
};

// Bytes as base64, which a call's answer can hold.
held.base64 = async (bytes) => {
  const reader = new FileReader();
  await new Promise((done, failed) => {
    reader.onload = done;
    reader.onerror = () => failed(reader.error);
    reader.readAsDataURL(new Blob([bytes]));
  });
  return reader.result.slice(reader.result.indexOf(",") + 1);
};

held.ready = true;
