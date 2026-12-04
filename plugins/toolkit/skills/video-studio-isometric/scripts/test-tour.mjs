// Self-check for kit/tour.mjs: node scripts/test-tour.mjs
import assert from "node:assert/strict";
import { follow, held, integrate, pulse, spring, stepResponse } from "../kit/tour.mjs";

const keys = [[0, 10], [1, 20], [2, 5]];
assert.equal(held(0.5, keys), 10);
assert.equal(held(1, keys), 20);
assert.equal(follow(0.99, keys), 10);
assert.ok(Math.abs(follow(1.99, keys) - 20) < 10 * Math.exp(-0.99 / 0.28) + 1e-9);
assert.ok(Math.abs(follow(9, keys) - 5) < 1e-6);
for (const [k, c] of [[420, 26], [400, 40], [100, 60]]) {
  assert.equal(stepResponse(0, k, c), 0);
  assert.ok(Math.abs(stepResponse(10, k, c) - 1) < 1e-4, `settles k=${k} c=${c}`);
  // velocity starts at zero: tiny age gives a tiny response
  assert.ok(stepResponse(1e-4, k, c) < 1e-5);
}
const peak = (k, c) => Math.max(...Array.from({ length: 400 }, (_, i) => stepResponse(i / 200, k, c)));
assert.ok(peak(420, 26) > 1.01, "underdamped overshoots");
assert.ok(peak(400, 40) <= 1 + 1e-9, "critical does not overshoot");
assert.ok(peak(100, 60) <= 1 + 1e-9, "overdamped does not overshoot");
assert.ok(Math.abs(spring(1.0001, keys) - spring(0.9999, keys)) < 0.01, "continuous at a key");
assert.ok(Math.abs(spring(12, keys) - 5) < 1e-4);
assert.equal(pulse(0), 0);
assert.ok(pulse(0.08) > 0.99 && pulse(1) < 0.01);
const fall = (s, t, dt) => { s.v -= 9.8 * dt; s.y += s.v * dt; };
const a = integrate(1, 1 / 240, { y: 0, v: 0 }, fall);
assert.deepEqual(integrate(1, 1 / 240, { y: 0, v: 0 }, fall), a, "same t, same state");
assert.ok(Math.abs(a.y + 4.9) < 0.05, `free fall ${a.y}`);
console.log("test-tour: ok");
