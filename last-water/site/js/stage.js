// The set: loads the model, builds materials, sky, light and wind.
import * as T from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';

export const V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z);
export const time = {value: 0};
const SUN = V(-7.5, 6.4, 5.2).normalize();
const HAZE = new T.Color('#c08a5a'), HIGH = new T.Color('#5d6f78');

const LOOK = { // roughness, metalness, normal strength
  ground: [1, 0, 1.1], asphalt: [.95, 0, 1], rock: [.95, 0, .7], wood: [.85, 0, .8], cloth: [.95, 0, .8], leather: [.60, 0, .45],
  metal: [.55, .55, .9], paint: [.52, .1, .7], skin: [.58, 0, .55], hair: [.75, 0, 0], grass: [1, 0, 0], eye: [.12, 0, 0], glass: [.12, .2, 0],
  lens: [.08, .4, 0], jug: [.22, 0, 0], sign: [.7, .1, 0], board: [.85, 0, 0],
};

const noise = 'float h1(vec2 p){return fract(sin(dot(p,vec2(41.3,289.1)))*43758.5);}float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}';

function texture(url, srgb) {
  return new Promise(ok => {
    const i = new Image();
    i.onload = () => {
      const t = new T.Texture(i); t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 4;
      if (srgb) t.colorSpace = T.SRGBColorSpace;
      t.flipY = false; t.needsUpdate = true; ok(t);
    };
    i.src = url;
  });
}

function sky(scene) {
  // haze below, dusk above, a low sun on the left
  const m = new T.ShaderMaterial({
    side: T.BackSide, depthWrite: false, fog: false, uniforms: {sun: {value: SUN}, time},
    vertexShader: 'varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `varying vec3 d;uniform vec3 sun;uniform float time;${noise}
    void main(){vec3 v=normalize(d);float h=v.y;
      vec3 lo=vec3(.040,.030,.026),mid=vec3(.42,.255,.150),hi=vec3(.060,.085,.105);
      vec3 c=mix(lo,mid*.40,smoothstep(-.55,-.10,h));c=mix(c,mid,smoothstep(-.10,.02,h));c=mix(c,hi,smoothstep(.02,.42,h));
      float a=atan(v.x,v.z);float s=max(0.,dot(v,normalize(vec3(sun.x,.10,sun.z*-.2-.6))));c+=vec3(1.,.55,.25)*(pow(s,5.)*.35+pow(s,40.)*.6);
      float cl=vn(vec2(a*3.+time*.004,h*16.))*.6+vn(vec2(a*7.-time*.006,h*38.))*.4;c*=1.+(cl-.5)*.45*smoothstep(-.05,.18,h);
      float st=vn(vec2(a*2.+time*.03,h*5.-3.))*vn(vec2(a*6.+time*.05,h*9.));c+=vec3(.20,.12,.07)*st*smoothstep(-.6,-.1,h)*(1.-smoothstep(-.02,.2,h));
      gl_FragColor=vec4(c,1.);}`});
  const o = new T.Mesh(new T.SphereGeometry(140, 48, 32), m); o.renderOrder = -10; o.frustumCulled = false; scene.add(o);
  return m;
}

function skyline(scene) {
  // three receding layers: a dead city, and the machines that stopped halfway through it
  const W = 4096, H = 512, c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d');
  let s = 7; const r = (a = 0, b = 1) => { s = (s * 16807) % 2147483647; return a + (b - a) * (s / 2147483647); };
  const layer = (col, base, k) => {
    g.fillStyle = g.strokeStyle = col;
    g.beginPath(); g.moveTo(0, H); for (let x = 0; x <= W; x += 16) g.lineTo(x, base + Math.sin(x * 2 * Math.PI / W * 5 + k * 9) * 10 + Math.sin(x * 2 * Math.PI / W * 17 + k) * 5); g.lineTo(W, H); g.fill();
    for (let x = 40; x < W - 120;) {
      const w = r(24, 70) * k, h = r(30, 190) * k * (r() < .3 ? 1.35 : 1);
      if (r() < .62) { // broken tower
        g.beginPath(); g.moveTo(x, base + 20); g.lineTo(x, base - h * r(.75, 1)); for (let i = 1; i < 5; i++) g.lineTo(x + w * i / 5, base - h * r(.72, 1.05)); g.lineTo(x + w, base - h * r(.5, .95)); g.lineTo(x + w, base + 20); g.fill();
        if (r() < .4) { g.lineWidth = 1.5 * k; g.beginPath(); g.moveTo(x + w * .3, base - h * .9); g.lineTo(x + w * .3 + r(-6, 6), base - h - r(20, 60) * k); g.stroke(); }
      } else if (r() < .5) { // pylon
        g.lineWidth = 2.2 * k; const t = r(-.12, .12) * h; g.beginPath(); g.moveTo(x, base + 10); g.lineTo(x + 14 * k + t, base - h); g.lineTo(x + 28 * k, base + 10); for (const q of [.55, .78]) { g.moveTo(x - 6 * k + t * q, base - h * q); g.lineTo(x + 34 * k + t * q, base - h * q); } g.stroke();
      }
      x += w + r(10, 130) * k;
    }
  };
  const walker = (x, y, k, col) => { // an Overseer that never fell
    g.fillStyle = g.strokeStyle = col; g.lineCap = 'round'; g.beginPath(); g.ellipse(x, y - 210 * k, 82 * k, 62 * k, .12, 0, 7); g.fill(); g.fillRect(x - 60 * k, y - 190 * k, 120 * k, 44 * k);
    for (const [a, b, e] of [[-46, -95, -70], [44, 100, 78], [-10, 22, 8]]) { g.lineWidth = 15 * k; g.beginPath(); g.moveTo(x + a * k, y - 165 * k); g.lineTo(x + b * k, y - 95 * k); g.lineTo(x + e * k, y + 14); g.stroke(); }
    g.lineWidth = 4 * k; g.beginPath(); g.moveTo(x + 40 * k, y - 262 * k); g.lineTo(x + 52 * k, y - 320 * k); g.stroke();
  };
  layer('rgba(150,96,60,.55)', 372, .8); walker(2560, 380, .8, 'rgba(143,90,56,.62)');
  layer('rgba(112,70,44,.62)', 398, 1.05); walker(1690, 404, 1.15, 'rgba(98,60,38,.72)'); layer('rgba(74,46,30,.62)', 436, 1.2);
  const f = g.createLinearGradient(0, 380, 0, H); f.addColorStop(0, 'rgba(0,0,0,0)'); f.addColorStop(1, 'rgba(0,0,0,1)'); g.globalCompositeOperation = 'destination-out'; g.fillStyle = f; g.fillRect(0, 0, W, H);
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.wrapS = T.RepeatWrapping; t.anisotropy = 4;
  const m = new T.Mesh(new T.CylinderGeometry(95, 95, 34, 64, 1, true), new T.MeshBasicMaterial({map: t, transparent: true, side: T.BackSide, depthWrite: false, fog: false})); m.position.y = 6; m.rotation.y = 2.2; m.renderOrder = -9; scene.add(m);
}

export async function build(R, scene, bytes, tex, tick) {
  const maps = {};
  await Promise.all(Object.entries(tex).map(async ([k, u]) => { maps[k] = await texture(u, k.endsWith('_c')); }));
  tick(.75);
  const skyM = sky(scene); skyline(scene);
  scene.environment = new T.PMREMGenerator(R).fromScene(scene, .02, .1, 200).texture; scene.environmentIntensity = .55;

  const sun = new T.DirectionalLight('#ffc692', 5.4); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -.0005; sun.shadow.normalBias = .022; sun.shadow.radius = 2.2;
  scene.add(sun, sun.target);
  const aim = (c, r) => { sun.target.position.copy(c); sun.position.copy(c).addScaledVector(SUN, 16); sun.shadow.camera.near = 1; sun.shadow.camera.far = 34; Object.assign(sun.shadow.camera, {left: -r, right: r, top: r, bottom: -r}); sun.shadow.camera.updateProjectionMatrix(); sun.target.updateMatrixWorld(); };
  aim(V(0, 0, 0), 8);
  scene.add(new T.HemisphereLight('#8fb0c2', '#5c4334', .80));
  const rim = new T.DirectionalLight('#8fbcd8', 1.9); rim.position.set(6, 5, -7); scene.add(rim);
  const lamp = (p, k, d) => { const l = new T.PointLight('#ff9a45', k, d, 1.6); l.position.copy(p); scene.add(l); return l; };

  const mats = {};
  const make = n => {
    if (mats[n]) return mats[n];
    let m;
    if (n === 'water') {
      m = new T.ShaderMaterial({transparent: true, side: T.DoubleSide, uniforms: {time}, vertexShader: 'varying vec3 w;varying vec3 e;void main(){vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;e=cameraPosition-p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}',
        fragmentShader: `varying vec3 w;varying vec3 e;uniform float time;${noise}void main(){bool top=w.y>-1.785;vec2 q=top?w.xz*7.:w.xy*vec2(6.,3.);float a=vn(q+time*.35),b=vn(q*1.9-time*.28);float c=pow(1.-abs(a-b),9.);vec3 k=top?vec3(.03,.20,.23):mix(vec3(.005,.045,.06),vec3(.03,.25,.28),smoothstep(-2.35,-1.78,w.y));k+=vec3(.35,.85,.8)*c*(top?.55:.22);gl_FragColor=vec4(k*1.1,top?.92:.80);}`});
    } else if (n === 'glow' || n === 'lampglow' || n === 'boteye') {
      m = new T.MeshBasicMaterial({color: n === 'boteye' ? new T.Color(1.2, 3.2, 3.4) : n === 'lampglow' ? new T.Color(6, 2.7, .9) : '#ffffff', vertexColors: n === 'glow'});
    } else {
      const [ro, me, ns] = LOOK[n] || [.8, 0, 0];
      m = new T.MeshStandardMaterial({roughness: ro, metalness: me, vertexColors: true});
      if (maps[n + '_c']) m.map = maps[n + '_c'];
      if (maps[n + '_n'] && ns) { m.normalMap = maps[n + '_n']; m.normalScale.set(ns, ns); }
      if (['grass', 'cloth', 'sign', 'board', 'metal'].includes(n)) m.side = T.DoubleSide;
      if (n === 'lens') { m.emissive.set('#ff4a14'); m.emissiveIntensity = .05; }
      if (n === 'jug') { m.color.set('#3f8496'); m.emissive.set('#0c3a45'); m.emissiveIntensity = .4; }
      if (n === 'grass') m.onBeforeCompile = s => { s.uniforms.time = time; s.vertexShader = 'uniform float time;\n' + s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
        {vec4 wp=modelMatrix*vec4(position,1.);float k=uv.y*uv.y;float g=sin(time*1.7+wp.x*1.3+wp.z*.8)+.5*sin(time*4.1+wp.x*5.+wp.z*3.);transformed.x+=k*(.035+.028*g);}`).replace('#include <uv_vertex>', '#include <uv_vertex>'); m.defines = {...m.defines, USE_UV: ''}; };
      if (n === 'skin') m.onBeforeCompile = s => { s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', 'float fz=pow(1.-saturate(dot(normal,normalize(vViewPosition))),3.);outgoingLight+=diffuseColor.rgb*vec3(.55,.22,.12)*fz*.28;\n#include <opaque_fragment>'); };
    }
    m.name = n; return mats[n] = m;
  };

  const loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder);
  const g = await new Promise((ok, no) => loader.parse(bytes, '', ok, no));
  tick(.92);
  g.scene.traverse(o => {
    if (!o.isMesh) return;
    const n = o.material.name; o.material = make(n); o.castShadow = !['water', 'lampglow', 'glow', 'boteye', 'lens'].includes(n); o.receiveShadow = true;
    if (o.isSkinnedMesh) o.frustumCulled = false;
  });
  scene.add(g.scene);
  const found = {}, get = n => found[n] ||= g.scene.getObjectByName(n); // props leave this tree when they are regrouped
  g.scene.traverse(o => { if (o.name) found[o.name] ||= o; });

  // drifting dust
  const N = 420, P = new Float32Array(N * 3), S = new Float32Array(N); for (let i = 0; i < N; i++) { P.set([(Math.random() - .5) * 14, Math.random() * 5, (Math.random() - .5) * 13], i * 3); S[i] = Math.random(); }
  const dg = new T.BufferGeometry(); dg.setAttribute('position', new T.BufferAttribute(P, 3)); dg.setAttribute('s', new T.BufferAttribute(S, 1));
  const dust = new T.Points(dg, new T.ShaderMaterial({transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms: {time, px: {value: 1}},
    vertexShader: 'attribute float s;uniform float time,px;varying float a;void main(){vec3 p=position;p.x=mod(p.x+7.+time*(.25+s*.5),14.)-7.;p.y+=sin(time*.6+s*40.)*.25;p.z+=sin(time*.35+s*90.)*.3;vec4 m=viewMatrix*vec4(p,1.);a=(.25+.75*fract(s*17.))*smoothstep(7.,5.5,abs(p.x));gl_Position=projectionMatrix*m;gl_PointSize=clamp(px*(.010+.016*fract(s*31.))/-m.z,1.,14.);}',
    fragmentShader: 'varying float a;void main(){float d=length(gl_PointCoord-.5);gl_FragColor=vec4(vec3(1.,.66,.36)*a*.42*smoothstep(.5,.0,d),1.);}'})); dust.frustumCulled = false; scene.add(dust);

  return {root: g.scene, get, mats, sun, aim, lamp, dust, SUN, skyM, maps};
}
