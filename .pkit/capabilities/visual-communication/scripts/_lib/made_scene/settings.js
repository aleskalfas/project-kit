// What one thing of three.js sets beyond what its kind starts with, and the file does not hold.

export const always = () => true;

// Each of `keys` whose value in `given` is not the one `first` starts with, and which `held` does
// not say the file holds as it is. So what a later three.js adds is never dropped in silence.
export function unheld(given, first, held, keys = Object.keys(given)) {
  return keys.filter((key) => {
    const value = given[key];
    if (value === undefined || same(value, first[key])) return false;
    return !held[key]?.(value, given);
  });
}

export function same(one, other) {
  if (one === other) return true;
  if (!one || typeof one !== "object" || one.constructor !== other?.constructor) return false;
  if (one.equals) return one.equals(other);
  const keys = Object.keys(one);
  return keys.length === Object.keys(other).length && keys.every((key) => same(one[key], other[key]));
}

// Whether the file holds a `userData` whole: it writes one as JSON, which drops or changes the rest.
export function asJson(value) {
  if (value === null || ["string", "boolean"].includes(typeof value)) return true;
  if (typeof value === "number") return Number.isFinite(value);
  if (Array.isArray(value)) return value.every(asJson);
  return Object.getPrototypeOf(value) === Object.prototype && Object.values(value).every(asJson);
}
