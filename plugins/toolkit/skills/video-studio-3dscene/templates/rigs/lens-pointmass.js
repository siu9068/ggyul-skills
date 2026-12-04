// lens-pointmass.js - screen-space point-mass gravitational lens over a procedural star sky.
// Taken from the black-hole video's world.js sky pass. The picture is a pure function of the
// uniforms: no clock, no RNG, stars come from a hash of the lensed source direction.
//
//   import { createLensSky, einsteinAngle2 } from './assets/3d/rigs/lens-pointmass.js';
//   const lens = createLensSky(H);  scene.add(lens.mesh);   // H: canvas height in px; drawn behind everything
//   function renderAt(t) {
//     /* pose the camera from t */ camera.updateMatrixWorld();
//     const D = camera.position.distanceTo(center);
//     lens.update(camera, { center, thetaE2: K * einsteinAngle2(rs(t), D), shadow: horizonAngle(t), ring: r(t) });
//     renderer.render(scene, camera);
//   }
//
// thetaE2 is the Einstein angle squared in rad^2 as seen from the camera. einsteinAngle2(rs, D) is the
// physical value for a source at infinity (4GM/(c^2 D) = 2 rs / D); a scene almost always multiplies it
// by an exaggeration factor K and must say so on screen. Lensing depends on mass, so keep thetaE2 fixed
// while a body of constant mass shrinks; an opaque star mesh in front hides the lensed sky inside its
// limb. shadow is the hole's angular radius in rad (0 while the body is a star). The output is already
// tone-mapped (ACES, gamma 2.2) in display colour.
import * as THREE from 'three';

export const einsteinAngle2 = (rs, D) => (2 * rs) / D;

const FRAG = /* glsl */ `
  uniform mat4 uInvVP; uniform vec3 uCam; uniform vec3 uCenter; uniform float uE2;
  uniform float uShadow; uniform float uRing; uniform vec3 uRingColor; uniform float uPix;
  varying vec2 vNdc;
  vec3 aces(vec3 x){ return clamp((x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14), 0.0, 1.0); }
  vec3 h33(vec3 p){ p = fract(p*vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx) * p.zyx); }
  // Cube-face star layer: at most one star per cell, kept away from cell edges, so no neighbour search.
  vec3 starLayer(vec3 d, float N, float prob, float seed, float lo, float hi, float ex, float fp){
    vec3 a = abs(d); vec2 uv; float face; vec3 sd;
    if (a.x >= a.y && a.x >= a.z){ uv = d.zy / a.x; face = d.x > 0.0 ? 0.0 : 1.0; }
    else if (a.y >= a.z){ uv = d.xz / a.y; face = d.y > 0.0 ? 2.0 : 3.0; }
    else { uv = d.xy / a.z; face = d.z > 0.0 ? 4.0 : 5.0; }
    vec2 g = (uv*0.5 + 0.5)*N, cell = floor(g);
    vec3 h = h33(vec3(cell, face*17.0 + seed));
    if (h.x > prob) return vec3(0.0);
    vec2 s = ((cell + 0.22 + 0.56*h.yz) / N)*2.0 - 1.0;
    if (face == 0.0) sd = vec3(1.0, s.y, s.x); else if (face == 1.0) sd = vec3(-1.0, s.y, s.x);
    else if (face == 2.0) sd = vec3(s.x, 1.0, s.y); else if (face == 3.0) sd = vec3(s.x, -1.0, s.y);
    else if (face == 4.0) sd = vec3(s.x, s.y, 1.0); else sd = vec3(s.x, s.y, -1.0);
    sd = normalize(sd);
    vec3 h2 = h33(vec3(cell.yx, face*29.0 + seed + 5.0));
    float r = length(d - sd);
    float sig0 = uPix*0.55, sig = max(sig0, fp*0.7);              // stretched images widen, not brighten
    float b = (lo + hi*pow(h2.x, ex)) * (sig0*sig0)/(sig*sig);
    vec3 tint = h2.y < 0.5 ? mix(vec3(0.72, 0.83, 1.0), vec3(1.0), h2.y*2.0) : mix(vec3(1.0), vec3(1.0, 0.80, 0.58), (h2.y - 0.5)*2.0);
    return tint * b * exp(-0.5*r*r/(sig*sig));
  }
  void main(){
    vec4 p = uInvVP * vec4(vNdc, 1.0, 1.0);
    vec3 dir = normalize(p.xyz/p.w - uCam);
    vec3 L = normalize(uCenter - uCam);
    float c = clamp(dot(dir, L), -1.0, 1.0), th = acos(c);
    vec3 perp = dir - L*c; float pl = length(perp);
    vec3 u = pl > 1e-7 ? perp/pl : vec3(0.0, 1.0, 0.0);
    float beta = th - uE2/max(th, 1e-5);                          // point-mass lens equation
    vec3 src = normalize(L*cos(beta) + u*sin(beta));
    float fp = length(fwidth(src));
    // with a hole, damp the faint inner images so they do not form a dashed swirl
    float w = uShadow > 0.0 ? mix(0.15, 1.0, smoothstep(0.82, 1.0, th/sqrt(max(uE2, 1e-12)))) : 1.0;
    vec3 col = w * (starLayer(src, 200.0, 0.25, 1.0, 0.012, 0.35, 4.0, fp)
                  + starLayer(src, 64.0, 0.32, 2.0, 0.04, 2.0, 5.0, fp)
                  + starLayer(src, 20.0, 0.35, 3.0, 0.15, 4.5, 6.0, fp));
    if (uShadow > 0.0){
      float x = th/uShadow, rpx = uShadow/uPix;
      float sw = max(0.022, 1.6/rpx);                             // ring about 2-4 px wide at any size
      col += uRing * uRingColor * exp(-0.5*pow((x - 1.055)/sw, 2.0));
      col *= smoothstep(1.0 - 0.9/rpx, 1.0 + 0.9/rpx, x);          // the hole: anti-aliased, black inside
    }
    gl_FragColor = vec4(pow(aces(max(col, 0.0)), vec3(1.0/2.2)), 1.0);
  }
`;

/** Full-screen sky pass. update() reads only its arguments, so any frame can be drawn in any order.
 * @param {number} heightPx - drawing-buffer height, sets star size and the ring width in pixels. */
export function createLensSky(heightPx) {
  const uniforms = {
    uInvVP: { value: new THREE.Matrix4() }, uCam: { value: new THREE.Vector3() },
    uCenter: { value: new THREE.Vector3() }, uE2: { value: 0 }, uShadow: { value: 0 },
    uRing: { value: 0 }, uRingColor: { value: new THREE.Color(1.0, 0.45, 0.12) }, uPix: { value: 0.001 },
  };
  const mesh = new THREE.Mesh(
    new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)),
    new THREE.ShaderMaterial({ uniforms, depthTest: false, depthWrite: false, fragmentShader: FRAG,
      vertexShader: 'varying vec2 vNdc; void main(){ vNdc = position.xy; gl_Position = vec4(position.xy, 0.0, 1.0); }' }));
  mesh.frustumCulled = false;
  mesh.renderOrder = -10;

  /**
   * @param {THREE.PerspectiveCamera} camera - posed for this frame, matrixWorld up to date.
   * @param {{center?: THREE.Vector3, thetaE2?: number, shadow?: number, ring?: number}} state
   */
  function update(camera, { center = new THREE.Vector3(), thetaE2 = 0, shadow = 0, ring = 0 } = {}) {
    camera.matrixWorldInverse.copy(camera.matrixWorld).invert();
    uniforms.uInvVP.value.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse).invert();
    uniforms.uCam.value.copy(camera.position);
    uniforms.uCenter.value.copy(center);
    uniforms.uE2.value = thetaE2;
    uniforms.uShadow.value = shadow;
    uniforms.uRing.value = ring;
    uniforms.uPix.value = THREE.MathUtils.degToRad(camera.fov) / heightPx;   // one pixel's angle
  }
  return { mesh, uniforms, update };
}
