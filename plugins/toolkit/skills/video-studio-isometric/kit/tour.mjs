// Tour helpers for video scenes: every value is a pure function of the scene time t (seconds).
// keys are [[time, value], ...] sorted by time; the first value holds from the start of the scene.
// A spring or follow from rest is linear, so a run of target changes is the sum of step responses.

export function held(t, keys) {
  let value = keys[0][1];
  for (const [at, next] of keys) if (t >= at) value = next;
  return value;
}

export function ease(x) {
  const c = Math.min(1, Math.max(0, x));
  return c * c * (3 - 2 * c);
}

// Exponential follow with time constant tau: brisk, velocity jumps at each key.
export function follow(t, keys, tau = 0.28) {
  let value = keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    const age = t - keys[i][0];
    if (age > 0) value += (keys[i][1] - keys[i - 1][1]) * (1 - Math.exp(-age / tau));
  }
  return value;
}

// Unit step response of x'' = stiffness (1 - x) - damping x', starting at rest.
export function stepResponse(age, stiffness, damping) {
  if (age <= 0) return 0;
  const w = Math.sqrt(stiffness);
  const zeta = damping / (2 * w);
  if (Math.abs(zeta - 1) < 1e-6) return 1 - Math.exp(-w * age) * (1 + w * age);
  if (zeta < 1) {
    const wd = w * Math.sqrt(1 - zeta * zeta);
    return 1 - Math.exp(-zeta * w * age) * (Math.cos(wd * age) + ((zeta * w) / wd) * Math.sin(wd * age));
  }
  const root = w * Math.sqrt(zeta * zeta - 1);
  const s1 = -zeta * w + root;
  const s2 = -zeta * w - root;
  return 1 + (s2 * Math.exp(s1 * age) - s1 * Math.exp(s2 * age)) / (s1 - s2);
}

// A real spring through the keys (upstream rig values: stiffness 420, damping 26 overshoots once).
// Critical damping is damping = 2 * sqrt(stiffness): arrives with no overshoot, good for the camera.
export function spring(t, keys, { stiffness = 420, damping = 26 } = {}) {
  let value = keys[0][1];
  for (let i = 1; i < keys.length; i++) value += (keys[i][1] - keys[i - 1][1]) * stepResponse(t - keys[i][0], stiffness, damping);
  return value;
}

// One-shot event envelope (flash, click): smooth attack over rise, exponential decay over fall.
export function pulse(age, rise = 0.08, fall = 0.13) {
  if (age <= 0) return 0;
  return age < rise ? ease(age / rise) : Math.exp(-(age - rise) / fall);
}

// State that follows a signal that is not a run of steps (a plunger riding whatever is under it):
// integrate from a fresh state at t = 0 with a fixed step every frame. Same t, same state, any order.
export function integrate(t, dt, init, step) {
  const state = structuredClone(init);
  const n = Math.floor(t / dt + 1e-9);
  for (let i = 0; i < n; i++) step(state, i * dt, dt);
  return state;
}
