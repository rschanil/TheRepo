import * as T from 'three';
import {build, V, time} from './stage.js';
import {makePost} from './post.js';
import {Person} from './people.js';
import {CHOICES, END, BARKS} from './story.js';
import * as audio from './audio.js';
const {sfx} = audio;

const $ = i => document.getElementById(i), calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
const tick = k => { $('bar').firstChild.style.width = k * 100 + '%'; };
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), ease = k => k * k * (3 - 2 * k), lerp = (a, b, k) => a + (b - a) * k;

const canvas = $('c'), R = new T.WebGLRenderer({canvas, antialias: false, powerPreference: 'high-performance', stencil: false});
R.shadowMap.enabled = true; R.shadowMap.type = T.PCFSoftShadowMap; R.shadowMap.autoUpdate = false; R.toneMapping = T.NoToneMapping; R.outputColorSpace = T.LinearSRGBColorSpace;
const scene = new T.Scene(), cam = new T.PerspectiveCamera(30, 1, .1, 400), post = makePost(R);

// ---- load
tick(.05);
const [a, b] = await Promise.all([import('./data-scene.js'), import('./data-textures.js')]); tick(.55);
self.createImageBitmap = undefined;
const S = await build(R, scene, Uint8Array.from(atob(a.default), c => c.charCodeAt(0)).buffer, b.default, tick);

// ---- props that move
const solid = o => { // merge a node's quantised mesh into plain floats in the node's own space
  o.updateWorldMatrix(true, true); let m; o.traverse(q => { if (q.isMesh) m = q; });
  const g = new T.BufferGeometry(), k = m.matrixWorld, n = new T.Matrix3().getNormalMatrix(k), P = m.geometry.attributes.position, N = m.geometry.attributes.normal, C = m.geometry.attributes.color, p = new Float32Array(P.count * 3), q = new Float32Array(P.count * 3), c = new Float32Array(P.count * 3), v = V();
  for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(k).toArray(p, i * 3); v.fromBufferAttribute(N, i).applyMatrix3(n).normalize().toArray(q, i * 3); v.fromBufferAttribute(C, i).toArray(c, i * 3); }
  g.setAttribute('position', new T.BufferAttribute(p, 3)); g.setAttribute('normal', new T.BufferAttribute(q, 3)); g.setAttribute('color', new T.BufferAttribute(c, 3)); g.setIndex(m.geometry.index); o.removeFromParent(); return [g, m.material];
};
const group = (names, at, yaw = 0) => { const g = new T.Group(); for (const n of names) g.add(S.get(n)); g.position.copy(at); g.rotation.y = yaw; scene.add(g); return g; };
const CART = V(-2.95, .0, .78), CYAW = .70;
const cart = group(['Cart', 'WheelL', 'WheelR', 'LampCart'], CART, CYAW), wheels = [S.get('WheelL'), S.get('WheelR')];
const jugParts = [solid(S.get('Jug')), solid(S.get('JugCap'))];
const jugs = jugParts.map(([g, m]) => { const i = new T.InstancedMesh(g, m, 40); i.castShadow = i.receiveShadow = true; i.frustumCulled = false; cart.add(i); return i; });
const JM = []; { const o = new T.Object3D(); let s = 5; const r = () => ((s = (s * 16807) % 2147483647) / 2147483647) - .5; for (let l = 0; l < 2; l++) for (let x = 0; x < 5; x++) for (let z = 0; z < 4; z++) { o.position.set(-.56 + x * .28 + r() * .03, .64 + l * .345, -.36 + z * .24 + r() * .02); o.rotation.set(0, Math.round(r() * 4) * Math.PI / 2 + r() * .25, 0); o.updateMatrix(); JM.push(o.matrix.clone()); } }
const zero = new T.Matrix4().makeScale(0, 0, 0);
const stack = n => { for (const j of jugs) { JM.forEach((m, i) => j.setMatrixAt(i, i < n ? m : zero)); j.instanceMatrix.needsUpdate = true; } };
const loose = new T.Group(); for (const [g, m] of jugParts) { const x = new T.Mesh(g, m); x.castShadow = x.receiveShadow = true; loose.add(x); } scene.add(loose);
const botN = ['Bot_body', 'Bot_head', 'Bot_eye', 'Bot_leg0', 'Bot_leg1', 'Bot_leg2', 'Bot_leg3', 'Bot_scarf'], BOT = V(2.35, .02, 2.62), bot = group(botN, BOT), legs = [0, 1, 2, 3].map(i => S.get('Bot_leg' + i)), bhead = [S.get('Bot_head'), S.get('Bot_eye')];
const B = {at: BOT.clone(), yaw: -1.2, path: null, ph: 0, low: 0, lowT: 0, tilt: 0, look: null, gy: 0, sit: 0};
const gun = new T.Group(); { const m = new T.MeshStandardMaterial({color: '#4a4a4e', roughness: .42, metalness: .8}), w = new T.MeshStandardMaterial({color: '#4d2f1c', roughness: .7}); const bx = (x, y, z, px, py, pz, mt = m, rx = 0) => { const o = new T.Mesh(new T.BoxGeometry(x, y, z), mt); o.position.set(px, py, pz); o.rotation.x = rx; o.castShadow = true; gun.add(o); }; bx(.026, .034, .20, 0, .030, .10); bx(.018, .018, .10, 0, .034, .24); bx(.028, .10, .042, 0, -.020, .012, w, .25); bx(.036, .044, .05, 0, .022, .07); scene.add(gun); }
const muzzle = new T.PointLight('#ffd9a0', 0, 9, 1.6); scene.add(muzzle);
const lampA = S.lamp(V(2.35, 1.62, 1.55), 7, 4.5), lampB = S.lamp(V(), 2.2, 2.6);

// crows, dropped onto whatever is beneath them
const ray = new T.Raycaster(), crows = [];
{ const src = ['Crow_body', 'Crow_wingL', 'Crow_wingR'].map(n => { const o = S.get(n); return solid(o); });
  const spots = [[1.35, -3.55], [2.05, -3.62], [4.2, -3.2], [-1.35, -4.62], [-1.1, -4.4]], hit = []; S.root.traverse(o => { if (o.isMesh && !o.isSkinnedMesh) hit.push(o); }); scene.updateMatrixWorld(true);
  for (const [x, z] of spots) { let best = null; for (let k = 0; k < 22; k++) { const q = V(x + Math.sin(k * 2.4) * k * .012, 12, z + Math.cos(k * 2.4) * k * .012); ray.set(q, V(0, -1, 0)); const h = ray.intersectObjects(hit, false)[0]; if (h && (!best || h.point.y > best.y)) best = h.point.clone(); }
    if (!best || best.y < 1.6) continue; const g = new T.Group(), p = src.map(([ge, m]) => { const o = new T.Mesh(ge, m); o.castShadow = true; g.add(o); return o; }); g.scale.setScalar(1.25); g.position.copy(best); g.rotation.y = x * 5 + z; scene.add(g); crows.push({g, p, home: best, yaw: g.rotation.y, fly: -1, seed: x * 3 + z}); } }

// ---- the people
const PUMP = V(.95, 0, 3.25), KP = V(.625, .035, 3.495), KY = -.927;
const Kp = new Person(S, 'Keeper', {at: KP, face: KY, pose: 'sit', seed: 3, scale: 1.02}), Hob = new Person(S, 'Hob', {at: V(-1.42, 0, 2.62), face: 1.15, pose: 'hob', seed: 1}), Bex = new Person(S, 'Bex', {at: V(-.72, 0, 1.72), face: .62, pose: 'bex', seed: 2}), Pim = new Person(S, 'Pim', {at: V(-1.12, 0, 4.05), face: 1.75, pose: 'pim', seed: 5});
const cast = [Kp, Hob, Bex, Pim], START = cast.map(p => [p.at.clone(), p.yaw]);
const headOf = p => () => p.head(V()), feet = () => V(-.10, .1, 4.0);

// ---- camera. A shot is a point, two angles and the size of what must fit
const D = {t: V(), yaw: 0, pitch: 0, dist: 10}, from = {t: V(), yaw: 0, pitch: 0, dist: 10}, user = {yaw: 0, pitch: 0, zoom: 1, vy: 0};
let shot = null, flyT = 1, flyL = 1, shiftX = 0, shiftY = 0, drift = 0, freeLook = false;
const near = (p, off, pitch = .05, w = .62, h = .72, dy = -.03) => () => { const yaw = p.name === 'Pim' ? p.yaw + off : off, t = p.head(V()); t.y += dy; return {t, yaw, pitch, w, h}; };
const SHOTS = {
  title: () => ({t: V(.1, -.2, 0), yaw: .36, pitch: .235, w: 13.2, h: 9.4}),
  whole: () => ({t: V(0, .3, 0), yaw: .36, pitch: .44, w: 12.8, h: 9.2}),
  arrive: () => ({t: V(-1.35, .75, 2.1), yaw: .46, pitch: .25, w: 5.4, h: 4.4}),
  table: () => ({t: V(-.52, .72, 2.95), yaw: .50, pitch: .29, w: 3.7, h: 2.9}),
  keeper: near(Kp, -.66, .04, .74, .86, -.10), hob: near(Hob, .62, .03), bex: near(Bex, .42, .0), pim: near(Pim, -.62, .02),
  pimlook: () => ({t: V(-.55, .78, 3.95), yaw: 1.28, pitch: .16, w: 1.5, h: 1.5}),
  boots: () => ({t: V(-.02, .22, 4.02), yaw: -.25, pitch: .34, w: 1.15, h: 1.0}),
  cart: () => ({t: V(-2.45, .85, 1.35), yaw: .66, pitch: .30, w: 2.7, h: 2.3}),
  drink: () => ({t: V(.32, .62, 3.38), yaw: -.16, pitch: .15, w: 1.55, h: 1.45}),
  gun: () => ({t: V(-.20, 1.0, 2.35), yaw: .52, pitch: .10, w: 2.1, h: 2.0}),
  after: () => ({t: V(-.2, .8, 2.9), yaw: .30, pitch: .42, w: 4.4, h: 3.8}),
  hers: () => ({t: Kp.head(V()).add(V(-.1, -.2, 0)), yaw: -.35, pitch: .12, w: 1.25, h: 1.25}),
  newboots: () => ({t: V(Pim.at.x, .74, Pim.at.z), yaw: .62, pitch: .14, w: 1.5, h: 1.85}),
  barefoot: () => ({t: V(.2, .42, 3.8), yaw: -.32, pitch: .20, w: 1.7, h: 1.4}),
  leaving: () => ({t: V(-.55, .75, .2), yaw: .30, pitch: .27, w: 5.6, h: 4.8}),
  lookback: () => { const t = Pim.head(V()); t.y -= .16; return {t, yaw: .30, pitch: .03, w: 1.05, h: 1.1}; },
  company: () => ({t: V(.38, .42, 3.55), yaw: -.30, pitch: .15, w: 1.9, h: 1.55}),
};
function solve(s) { const f = Math.tan(cam.fov * Math.PI / 360), av = 1 - Math.abs(shiftY) * 2, ah = 1 - Math.abs(shiftX) * 2; return Math.max(s.w / (2 * f * cam.aspect * ah), s.h / (2 * f * av)); }
let cur = 'title';
function view(n, {cut = false, len = 2.2} = {}) { cur = n; shot = SHOTS[n]; user.yaw = user.pitch = 0; user.zoom = 1; drift = 0; from.t.copy(D.t); from.yaw = D.yaw; from.pitch = D.pitch; from.dist = D.dist; flyL = len; flyT = cut || calm ? len : 0; const s = shot(); S.aim(s.t.clone().setY(.3), clamp(s.w * 1.25 + 1.2, 2.6, 8.2)); }
function camera(dt) {
  flyT = Math.min(flyL, flyT + dt); drift += dt; const s = shot(), k = ease(clamp(flyT / flyL, 0, 1));
  const pan = $('panel'), open = !pan.hidden, wideUI = open && pan.offsetWidth < innerWidth * .7, ty = open && !wideUI ? clamp((pan.offsetHeight - 50) / innerHeight, 0, .62) / 2 : !$('title').hidden ? .10 : 0, tx = wideUI ? .24 : 0, q = self.STILL ? 1 : 1 - Math.exp(-dt * 5);
  shiftY += (ty - shiftY) * q; shiftX += (tx - shiftX) * q;
  if (!drag) { user.yaw += user.vy * dt; user.vy *= Math.exp(-dt * 4); if (!freeLook) { user.yaw *= Math.exp(-dt * .5); user.pitch *= Math.exp(-dt * .5); } }
  const dist = solve(s), life = calm ? 0 : 1;
  D.t.lerpVectors(from.t, s.t, k); D.yaw = lerp(from.yaw, s.yaw, k); D.pitch = lerp(from.pitch, s.pitch, k); D.dist = Math.exp(lerp(Math.log(from.dist), Math.log(dist), k));
  const yaw = D.yaw + user.yaw + life * Math.sin(drift * .21) * .035, pitch = clamp(D.pitch + user.pitch, -.05, 1.35), r = D.dist * user.zoom * (1 - life * .035 * Math.min(1, drift / 14));
  cam.position.set(Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch)).multiplyScalar(r).add(D.t); cam.position.y = Math.max(cam.position.y, D.t.y > 0 && s.w < 6 ? .12 : -6); cam.lookAt(D.t);
  cam.setViewOffset(innerWidth, innerHeight, shiftX * innerWidth, shiftY * innerHeight, innerWidth, innerHeight);
  post.U.foc.value = r; post.U.K.value = clamp(.030 / Math.sqrt(Math.max(s.w, .3)), .006, .03) * (s.w < 1.4 ? .62 : 1);
}

// ---- small timeline helpers. A new run cancels the old one
let run = 0; const timers = [];
const wait = s => new Promise(ok => timers.push({t: s, ok}));
const tween = (len, f) => new Promise(ok => timers.push({t: len, len, f, ok}));
const STOP = Symbol('stop'), guard = async (id, p) => { const r = await p; if (id !== run) throw STOP; return r; };
let next = null, taps = 0;
const advance = () => { if (next) { const n = next; next = null; sfx.tap(); n(); return true; } };
const panel = (who, text) => { $('who').textContent = who || ''; $('line').textContent = text; $('panel').classList.toggle('told', !who); $('opts').replaceChildren(); $('more').hidden = false; $('panel').hidden = false; $('bark').hidden = true; };
const say = (who, text) => { panel(who, text); $('more').style.visibility = 'visible'; return new Promise(ok => { next = ok; }); };
const hush = () => { $('panel').hidden = true; };
const fade = async (id, mid) => { await guard(id, tween(.45, k => { post.U.fade.value = k; })); mid(); await guard(id, wait(.35)); tween(.6, k => { post.U.fade.value = 1 - k; }); };

// ---- party cards
const STATE = {Hob: ['weak', 'he/him'], Bex: ['fine'], Pim: ['sore feet']}, cards = {};
function card(n, text, hurt) { const c = cards[n]; if (c.i.textContent === text) return; c.i.textContent = text; c.el.classList.toggle('hurt', !!hurt); c.el.classList.remove('new'); void c.el.offsetWidth; c.el.classList.add('new'); }
for (const p of [Hob, Bex, Pim]) { const el = document.createElement('button'), cv = document.createElement('canvas'), d = document.createElement('span'), nm = document.createElement('b'), i = document.createElement('i'); cv.width = cv.height = 156; nm.textContent = p.name; d.append(nm, i); el.append(cv, d); el.onclick = () => bark(p.name); $('party').append(el); cards[p.name] = {el, cv, i}; }
const water = n => { if ($('jugs').textContent !== String(n)) { $('jugs').textContent = n; $('water').classList.remove('hit'); void $('water').offsetWidth; $('water').classList.add('hit'); } };

// ---- reset
let holding = null, leaving = null, gunOut = false;
function reset() {
  timers.length = 0; next = null; holding = leaving = null; gunOut = false; gun.visible = false; loose.visible = false; stack(40); $('jugs').textContent = 40; freeLook = false; post.U.fade.value = 0; post.U.grim.value = 0; muzzle.intensity = 0;
  cast.forEach((p, i) => { p.at.copy(START[i][0]); p.yaw = START[i][1]; p.turn = undefined; p.path = null; p.pose = p.base; p.life = 1; p.walking = 0; p.speed = 7; p.stance = 'walk'; p.snap = true; p.shake = 0; });
  Kp.breath = 2.2; Kp.shake = .035; Kp.show('bare', false); Kp.show('boots', true); Pim.show('boots', false); Pim.show('bare', true); Bex.show('gunin', true);
  Hob.gaze = headOf(Kp); Bex.gaze = headOf(Kp); Pim.gaze = feet; Kp.gaze = () => Hob.at.clone().setY(.95);
  cart.position.copy(CART); cart.rotation.y = CYAW; Object.assign(B, {yaw: -1.2, path: null, low: 0, lowT: 0, sit: 0}); B.at.copy(BOT); B.look = headOf(Kp);
  for (const c of crows) { c.fly = -1; c.g.visible = true; c.g.position.copy(c.home); c.g.rotation.set(0, c.yaw, 0); }
  card('Hob', 'weak', 1); card('Bex', 'fine'); card('Pim', 'sore feet', 1); for (const c of Object.values(cards)) c.el.classList.remove('new');
}

// ---- the scene
const ROAD = new T.CatmullRomCurve3([[-6.4, 2.1], [-4.6, 1.35], [-2.95, .78], [-1.35, -.75], [-.35, -2.5], [.15, -4.2], [.45, -6.4]].map(([x, z]) => V(x, 0, z)));
const roadL = ROAD.getLength(); let s0 = 0; { let m = 9; for (let i = 0; i <= 400; i++) { const d = ROAD.getPointAt(i / 400).distanceTo(CART); if (d < m) { m = d; s0 = i / 400 * roadL; } } }
const onRoad = s => { const u = clamp(s / roadL, 0, 1), p = ROAD.getPointAt(u), t = ROAD.getTangentAt(u); return [p, t]; };

async function intro(id) {
  $('title').hidden = true; $('hud').hidden = false; $('party').hidden = false; view('arrive', {len: 5});
  await guard(id, say('', 'Forty jugs on the cart. Forty people at home. One each, until the rains.'));
  view('keeper', {cut: true}); await guard(id, say('', 'The wellkeeper filled them for you this morning. Somebody has shot him since.'));
  Kp.pose = 'reach'; await guard(id, say('Wellkeeper', 'One drink. Then I’ll tell you about the road.')); Kp.pose = 'sit';
  view('bex', {cut: true}); await guard(id, say('Bex', 'He’s dead already.'));
  view('pimlook', {cut: true}); Pim.pose = 'look'; wait(1.8).then(() => { if (id === run) Pim.gaze = () => cam.position; });
  await guard(id, say('', 'Pim says nothing. Pim is looking at the man’s boots. Then at you.'));
  choose(id);
}
function choose(id) {
  mode = 'choose'; view('table'); Pim.pose = 'pim'; panel('', 'What do you do?'); $('more').hidden = true;
  for (const c of CHOICES) { const o = document.createElement('button'), l = document.createElement('b'), s = document.createElement('span'), m = document.createElement('small'); o.className = 'o'; o.id = 'opt' + c.k; l.textContent = c.k; s.textContent = c.text; m.textContent = c.cost; o.append(l, s, m); o.onclick = e => { e.stopPropagation(); if (mode !== 'choose') return; mode = 'play'; sfx.tap(); play(OUT[c.k], id, c.k); }; $('opts').append(o); }
}
async function play(f, id, k) { try { await f(id); await guard(id, wait(.2)); finish(k); } catch (e) { if (e !== STOP) throw e; } }
const OUT = {
  async A(id) {
    hush(); view('cart', {len: 1.8}); Hob.gaze = null; Kp.gaze = headOf(Hob);
    await guard(id, Hob.go([V(-1.95, 0, 1.95), V(-2.18, 0, 1.62)], 1.1)); Hob.turn = Math.atan2(CART.x - Hob.at.x, CART.z - Hob.at.z); await guard(id, wait(.45));
    Hob.pose = 'carry'; await guard(id, wait(.5)); stack(39); water(39); loose.visible = true; holding = () => ({p: Hob.hands(V()).add(V(0, -.17, 0)), y: Hob.yaw, tilt: 0}); sfx.jug();
    Bex.gaze = headOf(Hob); await guard(id, Promise.all([say('', 'You nod. Hob takes one down without looking at Bex.')]));
    hush(); view('table', {len: 1.6}); await guard(id, Hob.go([V(-1.3, 0, 2.55), V(-.12, 0, 3.12)], 1.15, 'kneel', 'carry')); Hob.turn = Math.atan2(KP.x - Hob.at.x, KP.z + .05 - Hob.at.z);
    Hob.gaze = headOf(Kp); view('drink', {len: 1.6}); await guard(id, wait(1.1)); Kp.pose = 'sip';
    const lip = () => Kp.head(V()).add(V(-.225, -.235, .055)); let k = 0; holding = () => ({p: Hob.hands(V()).add(V(0, -.17, 0)).lerp(lip(), k), y: Hob.yaw, tilt: -1.05 * k});
    await guard(id, tween(.9, x => { k = ease(x); })); sfx.water(); await guard(id, wait(1.7)); Kp.shake = .01; await guard(id, tween(.8, x => { k = 1 - ease(x); }));
    Kp.pose = 'sit'; Kp.breath = 1.4; const rest = V(.02, .0, 3.62); let d = 0; const h = holding; holding = () => { const o = h(); return {p: o.p.lerp(rest, d), y: o.y, tilt: 0}; }; await guard(id, tween(.7, x => { d = ease(x); })); sfx.jug();
    view('keeper', {cut: true}); await guard(id, say('Wellkeeper', 'Cold. I forgot how cold I kept it.'));
    Kp.gaze = () => cam.position; await guard(id, say('Wellkeeper', 'The road, then. If the wind smells of mint, don’t drink. Don’t even stop.'));
    view('bex', {cut: true}); Bex.gaze = () => cam.position; await guard(id, say('Bex', 'That jug had somebody’s name on it.')); card('Bex', 'counting', 1); card('Hob', 'weak, lighter'); $('people').textContent = '40 at home';
  },
  async B(id) {
    hush(); view('gun', {len: 1.4}); Bex.pose = 'drawn'; Bex.turn = Math.atan2(KP.x - Bex.at.x, KP.z - Bex.at.z); await guard(id, wait(.55)); gunOut = true; gun.visible = true; Bex.show('gunin', false); sfx.cock();
    await guard(id, say('Bex', 'Look at the hills, old man. Tell me how many.'));
    view('hers', {cut: true}); Kp.gaze = () => V(-14, 5.5, -7); await guard(id, say('Wellkeeper', 'Three. There were always thr—'));
    hush(); view('gun', {cut: true}); Bex.speed = 12; Bex.pose = 'aim'; Bex.gaze = headOf(Kp); Pim.gaze = () => V(-6, .5, 7); Pim.turn = -.6; await guard(id, wait(.75));
    sfx.shot(); $('flash').style.transition = 'none'; $('flash').style.opacity = calm ? 0 : .5; muzzle.position.copy(gunTip()); muzzle.intensity = 60; post.U.grim.value = .75; Kp.speed = 9; Kp.pose = 'slack'; Kp.life = 0; Kp.gaze = null; B.lowT = 1; sfx.wings(); crows.forEach((c, i) => { c.fly = -.06 * i - .05 + .1; });
    await guard(id, wait(.06)); $('flash').style.transition = 'opacity .5s'; $('flash').style.opacity = 0; tween(.12, x => { muzzle.intensity = 60 * (1 - x); });
    await guard(id, wait(.5)); view('whole', {cut: true}); await guard(id, wait(3.0)); Bex.speed = 4; Bex.pose = 'drawn'; Bex.gaze = null; tween(5, x => { post.U.grim.value = .75 - .5 * x; });
    view('after', {cut: true}); await guard(id, say('', 'The hills give the sound back four times.'));
    Pim.gaze = () => cam.position; view('pim', {cut: true}); await guard(id, say('Pim', 'He was still talking.')); card('Bex', 'one round left'); card('Pim', 'sore feet, silent', 1); card('Hob', 'weak, praying', 1);
  },
  async C(id) {
    hush(); view('table', {len: 1}); Pim.gaze = feet; await guard(id, Pim.go([V(-.62, 0, 4.22)], .85, 'squat')); Pim.turn = 1.95; view('barefoot', {len: 1.5}); Kp.gaze = headOf(Pim); await guard(id, wait(1.0));
    await guard(id, say('Wellkeeper', 'They pinch. The left one.'));
    hush(); sfx.cloth(); wait(.7).then(sfx.cloth);
    await fade(id, () => { Kp.show('boots', false); Kp.show('bare', true); Pim.show('boots', true); Pim.show('bare', false); Pim.at.set(-1.0, 0, 4.12); Pim.pose = 'look'; Pim.snap = true; Pim.yaw = 1.2; Pim.turn = 1.2; Pim.gaze = () => V(-.85, 0, 4.3); Kp.gaze = () => V(-.95, .1, 4.15); view('newboots', {cut: true}); });
    card('Pim', 'boots, a bit big'); await guard(id, wait(.9)); await guard(id, say('Pim', 'Thank you.')); view('barefoot', {cut: true});
    await guard(id, say('', 'It is the worst thing anyone says all day.')); Hob.gaze = () => V(-4, 0, 6); card('Hob', 'weak, ashamed', 1);
  },
  async D(id) {
    hush(); view('leaving', {len: 2.4}); Kp.gaze = headOf(Bex); Hob.gaze = Bex.gaze = Pim.gaze = null; const f = V(Math.cos(CYAW), 0, -Math.sin(CYAW)), sd = V(Math.sin(CYAW), 0, Math.cos(CYAW)), P = (x, z) => CART.clone().addScaledVector(f, x).addScaledVector(sd, z);
    const line = say('Wellkeeper', 'The road. Don’t you want to know about the ro—');
    const ready = Promise.all([Hob.go([P(2.3, .75), P(2.35, .1), P(1.72, 0)], 1.35, 'pull'), Bex.go([P(-.2, 1.35), P(-1.45, .9), P(-1.45, 0)], 1.35, 'pull'), Pim.go([V(-1.6, 0, 2.2), P(1.0, 1.35)], 1.0)]);
    await guard(id, Promise.all([line, ready])); hush();
    for (const p of [Hob, Bex]) { p.stance = 'pull'; p.pose = 'pull'; p.turn = undefined; } leaving = {s: s0, v: 0, end: s0 + 3.75}; sfx.creak();
    Pim.turn = undefined; wait(1.6).then(() => { if (id === run) Pim.go([V(-.75, 0, .75), V(.15, 0, -.45)], .72, 'stand'); });
    await guard(id, say('', 'Nobody turns round.'));
    while (Pim.path || !leaving || leaving.s < s0 + 2.2) await guard(id, wait(.1));
    hush(); Pim.turn = .42; await guard(id, wait(.7)); Pim.gaze = headOf(Kp); view('lookback', {cut: true}); await guard(id, say('', 'Then Pim does.')); card('Pim', 'sore feet, watching you', 1);
    Kp.gaze = () => B.at.clone().setY(.4); hush(); view('company', {len: 2.4}); B.path = [V(1.75, .02, 2.15), V(.55, .02, 2.35), V(.02, .03, 3.12)]; sfx.chirp();
    while (B.path) await guard(id, wait(.1)); B.sit = 1; B.yawT = .75; await guard(id, wait(1.2)); await guard(id, say('Wellkeeper', 'Oh. It’s you.')); sfx.chirp(); B.look = () => cam.position;
  },
};
function finish(k) {
  mode = 'free'; freeLook = true; sfx.toll(); panel('', END[k][0]); $('panel').classList.remove('told'); $('more').hidden = true; const p = document.createElement('small'); p.textContent = END[k][1]; p.style.cssText = 'color:var(--dim);font-size:19px;margin:-4px 0 6px;line-height:1.2';
  const row = document.createElement('div'); row.className = 'row'; const a = document.createElement('button'), b = document.createElement('button'); a.className = 'go'; a.textContent = 'Choose again'; b.className = 'alt'; b.textContent = 'Look around';
  a.onclick = e => { e.stopPropagation(); again(); }; b.onclick = e => { e.stopPropagation(); hush(); view('whole'); back.hidden = false; }; row.append(a, b); $('opts').replaceChildren(p, row);
}
const back = document.createElement('button'); back.textContent = 'Choose again'; back.hidden = true; back.style.cssText = 'position:fixed;right:16px;bottom:calc(20px + var(--sb));padding:11px 18px 13px;background:#1a1009cc;border-radius:4px;min-height:48px'; back.onclick = () => again(); document.body.append(back);
function again() { sfx.tap(); back.hidden = true; const id = ++run; reset(); choose(id); view('table', {cut: true}); }

// ---- touch: drag to look, pinch to lean in, tap to go on or to ask about something
let mode = 'title', drag = null, pinch = 0; const pts = new Map();
canvas.addEventListener('pointerdown', e => { pts.set(e.pointerId, [e.clientX, e.clientY]); canvas.setPointerCapture?.(e.pointerId); drag = {x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY, t: performance.now(), many: pts.size > 1}; if (pts.size === 2) { const [p, q] = [...pts.values()]; pinch = Math.hypot(p[0] - q[0], p[1] - q[1]) * user.zoom; } });
canvas.addEventListener('pointermove', e => { if (!pts.has(e.pointerId)) return; pts.set(e.pointerId, [e.clientX, e.clientY]); if (pts.size === 2) { const [p, q] = [...pts.values()]; user.zoom = clamp(pinch / Math.max(20, Math.hypot(p[0] - q[0], p[1] - q[1])), .28, 1.6); drag.many = true; return; } if (!drag || drag.many) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY; const w = freeLook ? 9 : .75; user.yaw = clamp(user.yaw - dx * .0065, -w, w); user.pitch = clamp(user.pitch + dy * .005, -.5, .9); user.vy = -dx * .0065 * 30; });
const up = e => { pts.delete(e.pointerId); if (!drag) return; const still = Math.hypot(e.clientX - drag.x0, e.clientY - drag.y0) < 9 && performance.now() - drag.t < 450 && !drag.many; if (!pts.size) drag = null; if (still && e.type === 'pointerup') { user.vy = 0; if (!advance() && (mode === 'choose' || mode === 'free')) ask(e.clientX, e.clientY); } };
canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
canvas.addEventListener('wheel', e => { user.zoom = clamp(user.zoom * Math.exp(e.deltaY * .001), .28, 1.6); e.preventDefault(); }, {passive: false});
$('panel').addEventListener('click', () => advance()); addEventListener('keydown', e => { if (e.repeat || e.target.closest?.('button')) return; if (e.key === ' ' || e.key === 'Enter') advance(); const i = 'abcd'.indexOf(e.key.toLowerCase()); if (mode === 'choose' && i >= 0) $('opt' + 'ABCD'[i]).click(); });
const spots = [['Hob', () => Hob.at.clone().setY(1.0), .6], ['Bex', () => Bex.at.clone().setY(1.05), .6], ['Pim', () => Pim.at.clone().setY(.95), .55], ['Keeper', () => KP.clone().setY(.5), .55], ['Bot', () => B.at.clone().setY(.4), .42], ['Shepherd', () => V(-3.15, 1.0, -3.2), 1.7], ['Sign', () => V(3.1, 2.8, -3.6), 1.7], ['Shack', () => V(3.05, 1.2, .55), 1.1], ['Cart', () => cart.position.clone().setY(.8), .95]];
function ask(x, y) { ray.setFromCamera(new T.Vector2(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2), cam); let best = null, bd = 1e9; const s = new T.Sphere(), h = V(); for (const [n, p, r] of spots) { s.set(p(), r); if (ray.ray.intersectSphere(s, h)) { const d = h.distanceTo(cam.position); if (d < bd) { bd = d; best = n; } } } if (best) bark(best); else $('bark').hidden = true; }
let barkT = 0;
function bark(n) {
  if (mode !== 'choose' && mode !== 'free') return; const p = {Hob, Bex, Pim, Keeper: Kp}[n]; if (p && p.life) { p.gaze = () => cam.position; if (n === 'Hob') { Hob.cough = 1; sfx.cough(); } } if (n === 'Bot') sfx.chirp(); const [w, t] = BARKS[n === 'Keeper' && !Kp.life ? 'Dead' : n], el = $('bark'); el.replaceChildren(); if (w) { const q = document.createElement('b'); q.textContent = w + ' '; el.append(q); } el.append(t); el.hidden = true; void el.offsetWidth; el.hidden = false; barkT = 5.5;
}
$('go').onclick = () => { audio.start(); const id = ++run; mode = 'play'; intro(id).catch(e => { if (e !== STOP) throw e; }); };
$('snd').onclick = () => { const v = $('snd').getAttribute('aria-pressed') !== 'true'; $('snd').setAttribute('aria-pressed', v); audio.start(); audio.mute(!v); };
document.addEventListener('visibilitychange', () => audio.sleep(document.hidden));

// ---- one step of the world
const tip = V(), qh = new T.Quaternion();
const gunTip = () => { gun.updateMatrixWorld(true); return gun.localToWorld(V(0, .034, .32)); };
let nextCough = 9, frame = 0;
function step(dt) {
  time.value += dt; const t = time.value;
  for (let i = timers.length - 1; i >= 0; i--) { const q = timers[i]; q.t -= dt; if (q.f) q.f(clamp(1 - q.t / q.len, 0, 1)); if (q.t <= 0) { timers.splice(timers.indexOf(q), 1); q.ok(); } }
  if (barkT > 0 && (barkT -= dt) <= 0) { $('bark').hidden = true; if (mode === 'choose') { Hob.gaze = Bex.gaze = headOf(Kp); Pim.gaze = feet; if (Kp.life) Kp.gaze = () => Hob.at.clone().setY(.95); } }
  if ((nextCough -= dt) < 0 && mode !== 'title') { nextCough = 14 + Math.random() * 12; if (!leaving) { Hob.cough = 1; sfx.cough(); } }
  if (leaving) {
    const L = leaving; L.v += ((L.s > L.end - .5 ? 0 : .62) - L.v) * dt * 1.6; L.s += L.v * dt; const [p, d] = onRoad(L.s), y = Math.atan2(-d.z, d.x); cart.position.copy(p); cart.rotation.y = y; cart.position.y = .012 * Math.sin(L.s * 9); for (const w of wheels) w.rotation.z = -(L.s - s0) / .42;
    for (const [q, o] of [[Hob, 1.72], [Bex, -1.42]]) if (!q.path) { const [a, e] = onRoad(L.s + o); q.at.copy(a); q.yaw = Math.atan2(e.x, e.z); q.phase += L.v * dt * 4.8; q.walking = clamp(L.v * 2.2, 0, 1); }
  }
  for (const p of cast) { const s0_ = Math.floor(p.phase / Math.PI); p.update(dt); if (p.walking > .5 && Math.floor(p.phase / Math.PI) !== s0_) sfx.step(); }
  if (holding) { const h = holding(); loose.position.copy(h.p); loose.rotation.set(0, h.y, 0); loose.rotateX(-h.tilt); }
  if (gunOut) { Bex.b.handR.getWorldPosition(gun.position); Bex.b.foreR.getWorldPosition(tip); const d = gun.position.clone().sub(tip).normalize(); gun.position.addScaledVector(d, .085); qh.setFromUnitVectors(V(0, 0, 1), d); gun.quaternion.copy(qh); if (Bex.pose === 'aim') { gun.lookAt(Kp.head(V())); } }
  // the little machine
  if (B.path) { const g = B.path[0], d = V().copy(g).sub(B.at).setY(0), l = d.length(); if (l < .04) { B.path.shift(); if (!B.path.length) B.path = null; } else { const w = Math.atan2(d.x, d.z), da = Math.atan2(Math.sin(w - B.yaw), Math.cos(w - B.yaw)); B.yaw += clamp(da, -3 * dt, 3 * dt); B.at.addScaledVector(d.normalize(), Math.min(l, .62 * dt * (Math.abs(da) < .7 ? 1 : .15))); B.at.y = lerp(B.at.y, g.y, dt * 2); B.ph += dt * 15; } } else if (B.yawT !== undefined && B.sit) { B.yaw += Math.atan2(Math.sin(B.yawT - B.yaw), Math.cos(B.yawT - B.yaw)) * Math.min(1, dt * 4); }
  B.low += ((B.lowT || B.sit * .8) - B.low) * Math.min(1, dt * 6); bot.position.copy(B.at); bot.position.y -= B.low * .15; bot.rotation.set(B.sit ? -.10 * B.low : .04 * Math.sin(t * .9), B.yaw, B.path ? Math.sin(B.ph) * .03 : 0);
  legs.forEach((l, i) => { const s = (i === 0 || i === 3) ? 1 : -1, x = i % 2 ? -1 : 1; l.rotation.set(B.path ? Math.sin(B.ph) * .28 * s : 0, 0, x * B.low * .55 + (B.path ? Math.max(0, Math.cos(B.ph) * s) * .16 * x : 0)); });
  { const g = B.look ? B.look() : Kp.at, w = Math.atan2(g.x - B.at.x, g.z - B.at.z) - B.yaw, y = clamp(Math.atan2(Math.sin(w), Math.cos(w)), -.9, .9); B.gy += (y - B.gy) * Math.min(1, dt * 3); for (const h of bhead) h.rotation.set(-.12 + B.lowT * .5 + Math.sin(t * .8) * .05, B.gy, Math.sin(t * .37) > .55 ? .28 : -.05); }
  S.mats.boteye.color.setRGB(1.2, 3.2, 3.4).multiplyScalar((B.lowT ? .08 : 1) * (Math.sin(t * 1.3) > .985 ? .1 : 1));
  for (const c of crows) { if (c.fly > -.5 || c.fly < -.99) { } if (c.fly >= -.6 && c.fly !== -1) { c.fly += dt; const k = Math.max(0, c.fly), a = c.yaw + k * .35; c.g.position.copy(c.home).add(V(-k * 2.4 - Math.sin(c.seed) * k * .6, k * 1.5 + .5 * Math.sin(k * 1.2), -k * 1.1 + Math.cos(c.seed * 2) * k * .5)); c.g.rotation.set(-.25, Math.atan2(2.4, 1.1), .1 * Math.sin(k * 3), 'YXZ'); const f = Math.sin(k * 19 + c.seed) * .85; c.p[1].rotation.z = f; c.p[2].rotation.z = -f; c.p[1].scale.set(1, 1, 1); c.p[2].scale.set(1, 1, 1); if (k > 9) c.g.visible = false; } else { c.p[1].rotation.z = -1.25; c.p[2].rotation.z = 1.25; c.p[1].scale.set(.45, 1, 1); c.p[2].scale.set(.45, 1, 1); c.g.rotation.y = c.yaw + (Math.sin(t * .5 + c.seed * 9) > .8 ? .5 : 0); } }
  const fl = 1 + .10 * Math.sin(t * 11) * Math.sin(t * 7.3) + .06 * Math.sin(t * 23); lampA.intensity = 7 * fl; lampB.intensity = 2.0 * (2 - fl); lampB.position.copy(V(1.42, .52, -.50).applyAxisAngle(V(0, 1, 0), cart.rotation.y)).add(cart.position);
  S.mats.lens.emissiveIntensity = .05 + (Math.sin(t * .31) > .96 ? .8 * Math.abs(Math.sin(t * 19)) : 0);
  camera(dt);
}
let W = 0, H = 0, dpr = Math.min(self.devicePixelRatio || 1, 2), low = 1;
function size() { W = innerWidth; H = innerHeight; const k = dpr * low; R.setPixelRatio(k); R.setSize(W, H, false); post.size(Math.round(W * k), Math.round(H * k)); cam.aspect = W / H; cam.updateProjectionMatrix(); S.dust.material.uniforms.px.value = H * k * 1.87; }
function render() { cam.updateMatrixWorld(); if (self.STILL || frame++ % 2 === 0) R.shadowMap.needsUpdate = true; post.U.t.value = time.value; R.info.autoReset = false; R.info.reset(); post.draw(scene, cam); }

// ---- first pictures: the party's portraits, then the title
reset(); shot = SHOTS.title;
{ const keep = [innerWidth, innerHeight]; R.setPixelRatio(1); R.setSize(312, 312, false); post.size(312, 312); cam.aspect = 1; for (let i = 0; i < 3; i++) step(.4); cam.clearViewOffset(); cam.aspect = 1;
  for (const [p, y] of [[Hob, Hob.yaw - .45], [Bex, Bex.yaw - .3], [Pim, Pim.yaw - .5]]) { const h = p.head(V()); S.aim(h, 1.6); cam.position.copy(h).add(V(Math.sin(y) * 1.05, .03, Math.cos(y) * 1.05)); cam.lookAt(h.x, h.y - .015, h.z); cam.updateProjectionMatrix(); post.U.foc.value = 1.05; post.U.K.value = .012; p.gaze = () => cam.position; for (let i = 0; i < 4; i++) p.update(.5); render(); cards[p.name].cv.getContext('2d').drawImage(canvas, 0, 0, 156, 156); }
  reset(); }
size(); addEventListener('resize', size); view('title', {cut: true}); step(.016); from.t.copy(D.t); from.dist = D.dist; from.yaw = D.yaw; from.pitch = D.pitch; $('title').hidden = false; step(.016); render(); tick(1);
$('load').classList.add('out'); setTimeout(() => $('load').remove(), self.STILL ? 0 : 950);

let last = 0, slow = 0, fast = 0, frames = 0;
function loop(now) { requestAnimationFrame(loop); if (document.hidden) { last = now; return; } const raw = (now - last) / 1000; last = now; const dt = Math.min(.05, raw || .016); step(dt); render();
  if (++frames > 40 && raw < .5) { if (raw > .030) { if (++slow > 45 && low > .5) { low = Math.max(.5, low - .14); slow = 0; size(); } } else slow = Math.max(0, slow - .5); } }
self.dbg = {R, S, B, cast: {Kp, Hob, Bex, Pim}, step, render, view: (n, c = true) => view(n, {cut: c}), run: (s, dt = 1 / 30) => { for (let i = 0; i < s / dt; i++) step(dt); }, advance, state: () => ({mode, cur, waiting: !!next, text: $('line').textContent, pim: Pim.at.toArray(), bot: B.at.toArray(), user: {...user}}), D, cam, post, SHOTS, size, low: () => low};
if (!self.STILL) requestAnimationFrame(loop);
