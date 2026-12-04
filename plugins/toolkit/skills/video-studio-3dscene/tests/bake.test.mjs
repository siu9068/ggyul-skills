// Self-test for the baked (seekable) helpers. Run: node tests/bake.test.mjs
import assert from 'node:assert/strict';
import { bakeDoublePendulum, pendulumAt, doublePendulumEnergy } from '../templates/models/physics-models.js';
import { bakeWalk, walkAt, routeStep } from '../templates/kits/kit-walk.js';

// Pendulum: two bakes agree exactly, reads are order-free, energy holds over 10 s.
const s0 = [2.0, 0, 2.4, 0];
const a = bakeDoublePendulum(s0, { seconds: 10 }), b = bakeDoublePendulum(s0, { seconds: 10 });
assert.deepEqual(pendulumAt(a, 1.0), pendulumAt(b, 1.0));
const first = pendulumAt(a, 1.0); pendulumAt(a, 7.3); pendulumAt(a, 0.2);
assert.deepEqual(pendulumAt(a, 1.0), first);
const drift = Math.abs(doublePendulumEnergy(pendulumAt(a, 10)) - doublePendulumEnergy(s0));
assert.ok(drift < 1e-3, `energy drift ${drift}`);

// Walker: bake leaves the live state untouched, and walkAt(t) is the same in any read order.
const state = { phase: 0, time: 0, position: [0, 0, 0], heading: 0, distance: 0, waypoint: 1,
                speed: 1.2, route: [[0, 0], [4, 0], [4, 4]], loop: false, moving: true };
const before = JSON.stringify(state);
const track = bakeWalk(state, 6, 60, s => routeStep(s, 1 / 60));
assert.equal(JSON.stringify(state), before);
const at2 = walkAt(track, 2.0); walkAt(track, 5.5); walkAt(track, 0.1);
assert.deepEqual(walkAt(track, 2.0), at2);
assert.ok(walkAt(track, 6).distance > walkAt(track, 2).distance);

console.log(`OK bake: pendulum t=1.0 [${first.map(v => v.toFixed(4))}], energy drift ${drift.toExponential(1)}; ` +
            `walk t=2.0 distance ${at2.distance.toFixed(3)} m`);
