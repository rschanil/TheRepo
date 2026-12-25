// Every sound is synthesised here; nothing is downloaded.
let AC, out, wind, noiseBuf, echo, on = true;
const now = () => AC.currentTime;
export function start() {
  if (AC) return AC.resume();
  AC = new (self.AudioContext || self.webkitAudioContext)(); AC.resume();
  out = AC.createGain(); out.gain.value = on ? .9 : 0; const c = AC.createDynamicsCompressor(); c.threshold.value = -12; c.ratio.value = 4; out.connect(c).connect(AC.destination);
  const n = AC.sampleRate * 4; noiseBuf = AC.createBuffer(2, n, AC.sampleRate); for (let k = 0; k < 2; k++) { const d = noiseBuf.getChannelData(k); let b = 0; for (let i = 0; i < n; i++) { b = .97 * b + .03 * (Math.random() * 2 - 1); d[i] = (Math.random() * 2 - 1) * .25 + b * 3; } for (let i = 0; i < 4000; i++) d[i] = d[i] * i / 4000 + d[n - 4000 + i] * (1 - i / 4000); }
  const ir = AC.createBuffer(2, AC.sampleRate * 3.6, AC.sampleRate); for (let k = 0; k < 2; k++) { const d = ir.getChannelData(k); let lp = 0; for (let i = 0; i < d.length; i++) { const t = i / AC.sampleRate; let a = Math.exp(-t * 1.7) * .22; for (const [q, g] of [[.33, 1], [.71, .75], [1.24, .5], [1.95, .32]]) { const u = t - q - k * .02; if (u > 0) a += g * Math.exp(-u * 22); } lp += (Math.random() * 2 - 1 - lp) * Math.max(.05, .5 - t * .15); d[i] = lp * a; } }
  echo = AC.createConvolver(); echo.buffer = ir; const eg = AC.createGain(); eg.gain.value = 1.1; echo.connect(eg).connect(out);
  // wind: two bands that wander, and a thin whistle through the pylon
  wind = AC.createGain(); wind.gain.value = 0; wind.gain.linearRampToValueAtTime(.55, now() + 5); wind.connect(out);
  for (const [f, q, g, r, d] of [[210, .6, .62, .07, 130], [520, 1.1, .22, .11, 260], [1150, 9, .05, .053, 330]]) { const s = AC.createBufferSource(); s.buffer = noiseBuf; s.loop = true; s.playbackRate.value = .8 + Math.random() * .3; const b = AC.createBiquadFilter(); b.type = 'bandpass'; b.frequency.value = f; b.Q.value = q; const a = AC.createGain(); a.gain.value = g; const o = AC.createOscillator(), og = AC.createGain(), o2 = AC.createOscillator(), o2g = AC.createGain(); o.frequency.value = r; og.gain.value = d; o.connect(og).connect(b.frequency); o2.frequency.value = r * 1.7; o2g.gain.value = g * .55; o2.connect(o2g).connect(a.gain); s.connect(b).connect(a).connect(wind); s.start(); o.start(); o2.start(); }
  // a low bed, barely there
  for (const [f, g] of [[55, .05], [82.4, .028], [110.6, .014]]) { const o = AC.createOscillator(), a = AC.createGain(); o.type = 'triangle'; o.frequency.value = f; a.gain.value = 0; a.gain.linearRampToValueAtTime(g, now() + 9); o.connect(a).connect(out); o.start(); }
}
export function mute(m) { on = !m; if (out) out.gain.setTargetAtTime(on ? .9 : 0, now(), .08); }
export function sleep(s) { if (AC) s ? AC.suspend() : AC.resume(); }
function burst(len, type, f0, f1, q, g, wet = 0, at = 0) {
  if (!AC) return; const t = now() + at, s = AC.createBufferSource(); s.buffer = noiseBuf; const b = AC.createBiquadFilter(); b.type = type; b.Q.value = q; b.frequency.setValueAtTime(f0, t); b.frequency.exponentialRampToValueAtTime(f1, t + len);
  const a = AC.createGain(); a.gain.setValueAtTime(0, t); a.gain.linearRampToValueAtTime(g, t + .004); a.gain.exponentialRampToValueAtTime(.0008, t + len); s.connect(b).connect(a); a.connect(out); if (wet) { const w = AC.createGain(); w.gain.value = wet; a.connect(w).connect(echo); } s.start(t, Math.random() * 3); s.stop(t + len + .1);
}
function tone(f0, f1, len, g, type = 'sine', at = 0, wet = 0) { if (!AC) return; const t = now() + at, o = AC.createOscillator(), a = AC.createGain(); o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + len); a.gain.setValueAtTime(0, t); a.gain.linearRampToValueAtTime(g, t + .01); a.gain.exponentialRampToValueAtTime(.0008, t + len); o.connect(a).connect(out); if (wet) a.connect(echo); o.start(t); o.stop(t + len + .05); }
export const sfx = {
  tap: () => burst(.05, 'bandpass', 1400, 700, 1.2, .10),
  step: () => { burst(.10, 'lowpass', 700, 180, .7, .16); burst(.07, 'bandpass', 2600, 1500, 1, .035); },
  jug: () => { tone(170, 120, .16, .18); burst(.12, 'bandpass', 900, 400, 2, .10); },
  water: () => { for (let i = 0; i < 16; i++) tone(420 + Math.random() * 520, 700 + Math.random() * 700, .07, .035, 'sine', i * .11 + Math.random() * .05); burst(1.9, 'bandpass', 1500, 900, .8, .035); },
  shot: () => { burst(.22, 'lowpass', 9000, 260, .5, 1.3, .9); burst(.03, 'highpass', 3000, 2000, .5, .8); tone(150, 38, .28, .8); if (wind) { wind.gain.cancelScheduledValues(now()); wind.gain.setTargetAtTime(.06, now() + .1, .25); wind.gain.setTargetAtTime(.55, now() + 4.5, 2.5); } },
  wings: () => { for (let i = 0; i < 22; i++) burst(.07, 'bandpass', 900, 420, 1.2, .10 * Math.exp(-i * .10), .1, i * .085 + Math.random() * .02); },
  cloth: () => { burst(.30, 'bandpass', 1700, 700, .7, .10); burst(.22, 'bandpass', 1200, 500, .7, .08, 0, .28); },
  cock: () => { burst(.03, 'bandpass', 3200, 2400, 4, .35); burst(.03, 'bandpass', 2200, 1700, 4, .30, 0, .11); },
  creak: () => { tone(310, 260, .35, .018, 'sawtooth'); tone(236, 280, .30, .014, 'sawtooth', .3); },
  chirp: () => { tone(880, 1320, .09, .05, 'triangle'); tone(1320, 990, .13, .04, 'triangle', .12); },
  cough: () => { burst(.13, 'bandpass', 520, 330, 1.4, .30); burst(.12, 'bandpass', 480, 300, 1.4, .24, 0, .34); burst(.16, 'bandpass', 430, 260, 1.4, .20, 0, .66); },
  toll: () => { tone(98, 97, 4.2, .16, 'sine', 0, 1); tone(147.2, 146, 3, .06, 'sine', .02, 1); },
};
