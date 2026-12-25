// Posing: every joint is a plain [x, y, z] turn. +x leans forward, thighs and arms swing forward with -x.
import * as T from 'three';
import {V, time} from './stage.js';

const BONES = ['hips', 'spine', 'chest', 'neck', 'head', 'armL', 'foreL', 'handL', 'armR', 'foreR', 'handR', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR'];
const down = {armL: [.05, 0, -.30], armR: [.05, 0, .30], foreL: [-.28, 0, -.05], foreR: [-.28, 0, .05]};
export const POSE = {
  stand: {...down, thighL: [-.03, .08, .02], thighR: [.05, -.1, -.03], shinR: [.04, 0, 0], footR: [-.09, 0, 0]},
  hob: {...down, spine: [.10, 0, 0], chest: [.10, 0, 0], head: [-.16, 0, 0], armL: [-.25, 0, -.24], foreL: [-1.15, -.75, 0], armR: [.02, 0, .27], foreR: [-.35, 0, 0], thighL: [-.10, .1, 0], shinL: [.14, 0, 0], thighR: [.02, -.12, 0]},
  bex: {...down, hips: [0, .18, .035], chest: [-.03, .05, -.04], armL: [-.35, 0, -.24], foreL: [-1.50, -1.15, .25], armR: [-.10, 0, .20], foreR: [-.42, .1, .1], thighL: [-.06, .22, .10], thighR: [.05, -.12, -.05], footL: [.05, 0, -.10]},
  pim: {...down, spine: [.05, 0, 0], armL: [-.12, 0, -.22], foreL: [-.75, -.3, 0], armR: [-.05, 0, .26], foreR: [-.6, .3, 0], thighL: [-.05, .12, .04], thighR: [-.12, -.10, -.02], shinR: [.24, 0, 0], footR: [-.12, 0, .06]},
  carry: {...down, spine: [.10, 0, 0], armL: [-.72, 0, -.30], armR: [-.72, 0, .30], foreL: [-.62, -.32, .12], foreR: [-.62, .32, -.12]},
  kneel: {spine: [.32, 0, 0], chest: [.20, 0, 0], head: [-.25, 0, 0], armL: [-.95, 0, -.26], armR: [-.85, 0, .30], foreL: [-.45, -.28, .1], foreR: [-.62, .28, -.1], thighL: [-1.50, .10, 0], shinL: [1.52, 0, 0], footL: [0, 0, 0], thighR: [-.08, -.08, 0], shinR: [1.62, 0, 0], footR: [.75, 0, 0], drop: -.425},
  squat: {spine: [.42, 0, 0], chest: [.25, 0, 0], head: [-.35, 0, 0], armL: [-1.05, 0, -.20], armR: [-1.05, 0, .20], foreL: [-.40, -.25, 0], foreR: [-.40, .25, 0], thighL: [-1.95, .30, 0], shinL: [2.25, 0, 0], footL: [-.28, 0, 0], thighR: [-1.95, -.30, 0], shinR: [2.25, 0, 0], footR: [-.28, 0, 0], drop: -.52},
  aim: {...down, hips: [0, .5, 0], chest: [0, -.1, 0], head: [.02, -.3, 0], armR: [-1.28, -.42, .30], foreR: [-.12, 0, 0], handR: [0, 0, 0], armL: [.05, 0, -.25], thighL: [-.22, .1, .06], shinL: [.10, 0, 0], thighR: [.16, -.25, -.08], shinR: [.05, 0, 0]},
  drawn: {...down, hips: [0, .3, 0], armR: [-.18, 0, .24], foreR: [-.28, 0, 0], thighL: [-.10, .1, .06], thighR: [.08, -.2, -.05]},
  look: {...down, spine: [.12, 0, 0], armL: [-.1, 0, -.2], foreL: [-.5, -.2, 0], armR: [-.1, 0, .2], foreR: [-.5, .2, 0], thighL: [-.42, .1, .02], shinL: [.52, 0, 0], footL: [-.1, 0, 0], thighR: [.02, -.1, 0]},
  pull: {spine: [.26, 0, 0], chest: [.10, 0, 0], head: [-.25, 0, 0], armL: [-.40, 0, -.10], armR: [-.40, 0, .10], foreL: [-.62, 0, 0], foreR: [-.62, 0, 0]},
  walk: {spine: [.06, 0, 0], armL: [0, 0, -.28], armR: [0, 0, .28], foreL: [-.32, 0, 0], foreR: [-.32, 0, 0]},
  sit: {head: [-.12, 0, .06], neck: [-.03, 0, 0]},
  sip: {head: [-.42, .1, 0], neck: [-.12, 0, 0], armR: [-.25, 0, .1]},
  reach: {head: [-.05, 0, 0], chest: [.10, 0, 0], armR: [-.45, .1, -.05], foreR: [-.25, 0, 0]},
  slack: {head: [.62, .1, .34], neck: [.22, 0, .12], chest: [.10, 0, -.10], spine: [.04, 0, -.05], armL: [.20, 0, .18], foreL: [.30, 0, .15], armR: [.06, 0, -.05]},
};
const e = new T.Euler(), q = new T.Quaternion(), q2 = new T.Quaternion(), v = V(), UP = V(0, 1, 0);
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const angle = a => Math.atan2(Math.sin(a), Math.cos(a));

export class Person {
  constructor(stage, name, {at, face, pose, base, seed = 0, scale = 1}) {
    this.name = name; this.root = stage.get(name); this.root.scale.setScalar(scale); this.k = scale; this.seed = seed;
    this.b = {}; for (const b of BONES) this.b[b] = stage.get(`${name}_${b}`);
    this.hip0 = this.b.hips.position.clone(); this.rest = {};
    for (const b of BONES) this.rest[b] = this.b[b].quaternion.clone();
    this.meshes = {}; for (const t of ['bare', 'boots', 'gunin']) this.meshes[t] = [];
    stage.root.traverse(o => { if (!o.isMesh) return; for (let p = o; p; p = p.parent) { const m = p.name?.match(/^(\w+?)_(\w+)_(bare|boots|gunin)$/); if (m && m[1] === name) { this.meshes[m[3]].push(o); break; } } });
    this.at = at.clone(); this.yaw = face; this.pose = pose; this.base = base || pose; this.gaze = null; this.gy = this.gp = 0; this.speed = 7; this.phase = 0; this.walking = 0; this.breath = 1; this.life = 1; this.drop = 0; this.cough = 0; this.step = null; this.shake = 0;
    this.cur = {}; for (const b of BONES) this.cur[b] = new T.Quaternion(); this.snap = true;
  }
  show(tag, on) { for (const m of this.meshes[tag]) m.visible = on; }
  head(out = V()) { return this.b.head.getWorldPosition(out).add(v.set(0, .085 * this.k, 0)); }
  hands(out = V()) { this.b.handL.getWorldPosition(out); this.b.handR.getWorldPosition(v); return out.add(v).multiplyScalar(.5); }
  /** Walk a list of points; resolves on arrival. */
  go(points, speed = 1.0, done = this.base, stance = 'walk') { this.stance = stance; return new Promise(ok => { this.path = {pts: points.map(p => p.clone()), speed, ok, done}; this.pose = stance; }); }
  update(dt) {
    const t = time.value + this.seed * 7.3;
    if (this.path) {
      const p = this.path, to = p.pts[0]; v.copy(to).sub(this.at).setY(0); const d = v.length();
      if (d < .04) { p.pts.shift(); if (!p.pts.length) { this.path = null; this.pose = p.done; p.ok(); } }
      else { const w = Math.atan2(v.x, v.z), da = angle(w - this.yaw); this.yaw += clamp(da, -5 * dt, 5 * dt); const s = Math.min(d, p.speed * dt * clamp(1.25 - Math.abs(da) * .7, .15, 1)); this.at.addScaledVector(v.normalize(), s); this.phase += s / this.k * 4.6; }
      if (p.face !== undefined) this.yaw = p.face;
    } else if (this.turn !== undefined) { const da = angle(this.turn - this.yaw); this.yaw += da * Math.min(1, dt * 5); }
    this.walking += ((this.path ? 1 : 0) - this.walking) * Math.min(1, dt * 7);
    const P = POSE[this.pose], k = this.snap ? 1 : 1 - Math.exp(-dt * this.speed), W = this.walking, ph = this.phase;
    this.drop += ((P.drop || 0) - this.drop) * k;
    const br = Math.sin(t * (this.breath > 1 ? 2.3 : 1.5)) * .5 + .5, sway = Math.sin(t * .53) * .5 + Math.sin(t * .31 + 1) * .5;
    // where the eyes go
    let gy = 0, gp = 0;
    if (this.gaze && this.life) { const g = typeof this.gaze === 'function' ? this.gaze() : this.gaze; this.b.head.getWorldPosition(v); const dx = g.x - v.x, dy = g.y - v.y - .08, dz = g.z - v.z; gy = clamp(angle(Math.atan2(dx, dz) - this.yaw), -1.15, 1.15); gp = clamp(-Math.atan2(dy, Math.hypot(dx, dz)), -.6, .7); }
    this.gy += (gy - this.gy) * Math.min(1, dt * 4) + (this.snap ? gy - this.gy : 0); this.gp += (gp - this.gp) * Math.min(1, dt * 4);
    const c = this.cough > 0 ? (this.cough -= dt, Math.max(0, Math.sin(time.value * 17)) * Math.min(1, this.cough * 2)) : 0;
    for (const b of BONES) {
      const a = P[b] || [0, 0, 0]; let [x, y, z] = a;
      if (b === 'thighL') x -= W * .50 * Math.sin(ph); else if (b === 'thighR') x += W * .50 * Math.sin(ph);
      else if (b === 'shinL') x += W * (.12 + .75 * Math.max(0, Math.cos(ph))); else if (b === 'shinR') x += W * (.12 + .75 * Math.max(0, -Math.cos(ph)));
      else if (this.stance === 'walk' && b === 'armL') x += W * .34 * Math.sin(ph); else if (this.stance === 'walk' && b === 'armR') x -= W * .34 * Math.sin(ph);
      else if (b === 'hips') { z += W * .035 * Math.sin(ph); y += W * .07 * Math.sin(ph); }
      q.setFromEuler(e.set(x, y, z, 'YXZ')); this.cur[b].slerp(q, k); q.copy(this.cur[b]);
      // life on top of the pose
      let ax = 0, ay = 0, az = 0;
      if (this.life) {
        if (b === 'chest') { ax = -.018 * this.breath * br + c * .16; az = sway * .010; } else if (b === 'spine') { ax = .008 * this.breath * br + c * .10; ay = sway * .02; }
        else if (b === 'armL' || b === 'armR') { az = (b === 'armL' ? 1 : -1) * .012 * this.breath * br; }
        else if (b === 'neck') { ay = this.gy * .38; ax = this.gp * .3; } else if (b === 'head') { ay = this.gy * .55 + Math.sin(t * .7) * .015; ax = this.gp * .6 + Math.sin(t * .9) * .012 + c * .22; }
        else if (b === 'handR' || b === 'handL') ax = Math.sin(t * 31) * this.shake;
      }
      if (ax || ay || az) q.multiply(q2.setFromEuler(e.set(ax, ay, az, 'YXZ')));
      this.b[b].quaternion.copy(this.rest[b]).multiply(q2.set(q.x, -q.z, q.y, q.w)); // bones keep Blender's z-up axes
    }
    this.b.hips.position.copy(this.hip0); this.b.hips.position.y += this.drop * this.hip0.y / .95 + W * (.018 * Math.abs(Math.cos(ph)) - .02) - (this.sink || 0);
    if (this.pose !== 'sit' && this.hip0.y > .5) this.b.hips.position.x += sway * .006;
    this.root.position.copy(this.at); this.root.rotation.y = this.yaw; this.root.updateMatrixWorld(true); this.snap = false;
  }
}
