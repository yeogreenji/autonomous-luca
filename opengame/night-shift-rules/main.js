import * as THREE from './vendor/three.module.js';

// ---------------------------------------------------------------- constants
const NIGHT_LEN = 215;          // real seconds for 00:00 -> 06:00
const PLAYER = 'Minji';
const COUNTER_SPOT = new THREE.Vector3(0, 0, 0.95);
const DOOR_IN = new THREE.Vector3(0, 0, -9.6);
const DOOR = new THREE.Vector3(0, 0, -7.9);

const RULES = {
  1: 'Scan every item, then SELL. Be nice. We need the money.',
  2: 'If someone walks in WITHOUT A SHADOW, it is not a customer. When it reaches the counter, LOOK DOWN. Don’t look up until it leaves.',
  3: 'No salt after 3:00 AM. REFUSE the sale.',
  4: 'If the freezer door opens by itself, close it. Before you sell anything else.',
  5: 'If someone asks for “the usual”, ASK THEIR NAME. If they say YOUR name, press the ALARM.',
  6: 'If the lights go out, don’t touch the switch until the door chime rings TWICE. Then turn them on, fast.',
  7: 'If the phone rings, answer it. If the caller says they’re the manager, HANG UP. I never call.',
};
const NIGHTS = [
  { rules: [1, 2], script: [
    [8, 'c', {}], [45, 'c', {}], [90, 'c', { ghost: true }], [135, 'c', {}], [185, 'c', {}], [235, 'c', { ghost: true }], [285, 'c', {}] ] },
  { rules: [1, 2, 3, 4], script: [
    [8, 'c', {}], [50, 'c', { salt: true }], [85, 'freezer'], [115, 'c', {}], [160, 'c', { ghost: true }], [196, 'c', { salt: true }],
    [230, 'freezer'], [245, 'c', {}], [292, 'c', { salt: true }] ] },
  { rules: [1, 2, 3, 4, 5, 6], script: [
    [8, 'c', { usual: 'real' }], [55, 'c', {}], [100, 'c', { ghost: true }], [140, 'lights'], [175, 'c', { usual: 'fake' }],
    [225, 'c', { salt: true }], [255, 'freezer'], [270, 'c', {}], [310, 'c', { ghost: true }] ] },
  { rules: [1, 2, 3, 4, 5, 6, 7], script: [
    [8, 'c', {}], [45, 'c', { usual: 'real' }], [70, 'phone', 'delivery'], [92, 'c', { salt: true }], [120, 'freezer'],
    [145, 'c', { ghost: true }], [180, 'phone', 'manager'], [200, 'c', { usual: 'fake' }], [240, 'c', { salt: true }],
    [262, 'lights'], [290, 'c', {}] ] },
  { rules: [1, 2, 3, 4, 5, 6, 7], final: true, script: [
    [6, 'c', { ghost: true }], [40, 'c', { salt: true }], [58, 'phone', 'manager'], [78, 'c', { usual: 'fake' }], [100, 'freezer'],
    [118, 'c', {}], [140, 'lights'], [165, 'c', { ghost: true }], [196, 'c', { salt: true }], [212, 'phone', 'delivery'],
    [232, 'c', { usual: 'real' }], [250, 'freezer'], [268, 'c', {}], [298, 'c', { ghost: true }] ] },
];
const ITEMS = [
  { ko: '라면', en: 'RAMYEON', price: 1500, bg: '#e3241b', fg: '#ffd60a', shape: 'box' },
  { ko: '바나나우유', en: 'BANANA MILK', price: 1700, bg: '#ffd60a', fg: '#7a4b00', shape: 'jar' },
  { ko: '삼각김밥', en: 'KIMBAP', price: 1300, bg: '#1b1f2a', fg: '#7dff8a', shape: 'tri' },
  { ko: '커피', en: 'COFFEE', price: 1600, bg: '#5a3418', fg: '#fff', shape: 'can' },
  { ko: '과자', en: 'CHIPS', price: 1500, bg: '#ff7a00', fg: '#fff', shape: 'bag' },
  { ko: '우유', en: 'MILK', price: 1800, bg: '#f4f6fa', fg: '#1d3fd8', shape: 'box' },
  { ko: '컵라면', en: 'CUP NOODLE', price: 1200, bg: '#ffffff', fg: '#e3241b', shape: 'can' },
];
const SALT = { ko: '소금', en: 'SALT', price: 1100, bg: '#ffffff', fg: '#1d3fd8', shape: 'box' };
const LINES = ['Just these, thanks.', 'Long night?', 'Can I get a bag?', 'It’s freezing out there.', 'Ramyeon at this hour. Don’t judge me.',
  'Is the hot water working?', 'Card is fine, right?', 'You’re new here, aren’t you?', 'Quiet tonight, huh.', 'Receipt, please.'];
const LATE_LINES = ['Weren’t you working here last winter too?', 'You look pale. Get some sleep.', 'Didn’t the last night guy quit?',
  'How long have you been on this shift?', 'Huh. I thought this place had a different clerk.'];
const SALT_LINES = ['Salt. Just salt. A lot of it.', 'Only the salt, please. Quickly.', 'Do you have salt? I need salt.'];
const NAMES = ['Dae-ho', 'Mrs. Park', 'Jun', 'Seo-yeon', 'Mr. Kang'];

// ---------------------------------------------------------------- dom
const $ = (s) => document.querySelector(s);
const ui = {
  hud: $('#hud'), clock: $('#clock'), night: $('#night'), money: $('#money'), strikes: [...document.querySelectorAll('#strikes span')],
  rules: $('#rules'), note: $('#note'), dialog: $('#dialog'), speaker: $('#speaker'), line: $('#line'), toast: $('#toast'),
  sell: $('#bSell'), refuse: $('#bRefuse'), ask: $('#bAsk'), look: $('#bLook'), alarm: $('#bAlarm'),
  phoneBox: $('#phoneBox'), phoneLine: $('#phoneLine'), screen: $('#screen'), flash: $('#flash'), app: $('#app'),
};

// ---------------------------------------------------------------- audio (all synthesized)
let AC = null, master = null, humGain = null, dreadGain = null, dreadLP = null, beatT = 0, breathT = 0, scratchT = 0;
function audio() {
  if (AC) return AC;
  AC = new (window.AudioContext || window.webkitAudioContext)();
  master = AC.createGain(); master.gain.value = SAVE.settings.vol; master.connect(AC.destination);
  // fluorescent hum
  humGain = AC.createGain(); humGain.gain.value = 0.035; humGain.connect(master);
  [120, 240, 360].forEach((f, i) => { const o = AC.createOscillator(); o.type = i ? 'sine' : 'sawtooth'; o.frequency.value = f;
    const g = AC.createGain(); g.gain.value = i ? 0.25 : 0.12; const lp = AC.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 500;
    o.connect(g).connect(lp).connect(humGain); o.start(); });
  // rain on glass + distant traffic
  const n = AC.sampleRate * 4, rb = AC.createBuffer(1, n, AC.sampleRate), rd = rb.getChannelData(0); let last = 0;
  for (let i = 0; i < n; i++) { last = last * 0.97 + (Math.random() * 2 - 1) * 0.03; rd[i] = (Math.random() * 2 - 1) * 0.5 + last * 4; }
  const rs = AC.createBufferSource(); rs.buffer = rb; rs.loop = true; const rf = AC.createBiquadFilter(); rf.type = 'bandpass'; rf.frequency.value = 1400; rf.Q.value = 0.5;
  const rg = AC.createGain(); rg.gain.value = 0.045; rs.connect(rf).connect(rg).connect(master); rs.start();
  // dread bed: low detuned drone that swells when something is wrong
  dreadGain = AC.createGain(); dreadGain.gain.value = 0; dreadLP = AC.createBiquadFilter(); dreadLP.type = 'lowpass'; dreadLP.frequency.value = 220; dreadLP.Q.value = 4; dreadLP.connect(dreadGain).connect(master);
  [[55, 'sawtooth', 0.5], [55.7, 'sawtooth', 0.5], [82.4, 'triangle', 0.35], [174.6, 'sine', 0.12]].forEach(([f, ty, v]) => { const o = AC.createOscillator(); o.type = ty; o.frequency.value = f; const g = AC.createGain(); g.gain.value = v; o.connect(g).connect(dreadLP); o.start(); });
  const lfo = AC.createOscillator(); lfo.frequency.value = 0.07; const lg = AC.createGain(); lg.gain.value = 90; lfo.connect(lg).connect(dreadLP.frequency); lfo.start();
  return AC;
}
function tone(freq, dur, { type = 'sine', vol = 0.3, at = 0, attack = 0.005, slide = 0 } = {}) {
  if (!AC) return; const t = AC.currentTime + at; const o = AC.createOscillator(); const g = AC.createGain();
  o.type = type; o.frequency.setValueAtTime(freq, t); if (slide) o.frequency.exponentialRampToValueAtTime(Math.max(20, freq + slide), t + dur);
  g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + attack); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  o.connect(g).connect(master); o.start(t); o.stop(t + dur + 0.05);
}
function noise(dur, { vol = 0.3, at = 0, f = 1200, q = 1, type = 'bandpass', sweep = 0 } = {}) {
  if (!AC) return; const t = AC.currentTime + at; const n = Math.floor(AC.sampleRate * dur); const b = AC.createBuffer(1, n, AC.sampleRate);
  const d = b.getChannelData(0); for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
  const s = AC.createBufferSource(); s.buffer = b; const fl = AC.createBiquadFilter(); fl.type = type; fl.frequency.setValueAtTime(f, t); fl.Q.value = q;
  if (sweep) fl.frequency.exponentialRampToValueAtTime(Math.max(40, f + sweep), t + dur);
  const g = AC.createGain(); g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  s.connect(fl).connect(g).connect(master); s.start(t);
}
const sfx = {
  chime(at = 0) { tone(1318, 1.4, { vol: 0.18, at }); tone(1046, 1.6, { vol: 0.18, at: at + 0.32 }); tone(659, 1.6, { vol: 0.06, at }); },
  beep() { tone(2093, 0.09, { type: 'square', vol: 0.06 }); },
  sell() { tone(880, 0.08, { type: 'triangle', vol: 0.15 }); tone(1320, 0.18, { type: 'triangle', vol: 0.15, at: 0.08 }); noise(0.12, { vol: 0.1, f: 3000, at: 0.05 }); },
  step(vol = 0.05) { noise(0.06, { vol, f: 400 + Math.random() * 300, q: 2 }); },
  creak() { noise(1.3, { vol: 0.25, f: 300, q: 18, sweep: 500 }); tone(90, 1.2, { type: 'sawtooth', vol: 0.04, slide: 40 }); },
  thud() { tone(70, 0.3, { vol: 0.4, slide: -30 }); noise(0.15, { vol: 0.2, f: 200, type: 'lowpass' }); },
  ring() { for (let i = 0; i < 2; i++) { tone(440, 0.4, { type: 'square', vol: 0.05, at: i * 0.5 }); tone(480, 0.4, { type: 'square', vol: 0.05, at: i * 0.5 }); } },
  scare() { noise(1.2, { vol: 0.7, f: 900, q: 0.4, sweep: -700 }); tone(55, 1.3, { type: 'sawtooth', vol: 0.35, slide: -20 }); tone(1500, 0.6, { type: 'square', vol: 0.06, slide: -900 }); },
  alarm() { for (let i = 0; i < 4; i++) { tone(900, 0.25, { type: 'square', vol: 0.08, at: i * 0.5, slide: 500 }); tone(1400, 0.25, { type: 'square', vol: 0.08, at: i * 0.5 + 0.25, slide: -500 }); } },
  good() { tone(660, 0.12, { vol: 0.12 }); tone(990, 0.25, { vol: 0.12, at: 0.1 }); },
  bad() { tone(160, 0.5, { type: 'sawtooth', vol: 0.15 }); tone(120, 0.6, { type: 'sawtooth', vol: 0.12, at: 0.08 }); },
  click() { tone(1200, 0.03, { type: 'square', vol: 0.05 }); noise(0.05, { vol: 0.1, f: 2500 }); },
  heart(v = 0.5) { tone(52, 0.18, { vol: v, slide: -14 }); tone(48, 0.22, { vol: v * 0.8, at: 0.2, slide: -12 }); },
  breath() { noise(1.6, { vol: 0.09, f: 650, q: 0.7, sweep: -250 }); noise(1.2, { vol: 0.06, f: 420, q: 0.7, at: 1.5, sweep: 200 }); },
  scratch() { for (let i = 0; i < 3; i++) noise(0.05, { vol: 0.05, f: 4200 + Math.random() * 1500, q: 6, at: i * 0.09 }); },
  sting() { tone(110, 2.5, { type: 'sawtooth', vol: 0.12, attack: 0.6 }); tone(116.5, 2.5, { type: 'sawtooth', vol: 0.12, attack: 0.6 }); },
};

// ---------------------------------------------------------------- renderer & scene
const canvas = $('#c');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.92;
const scene = new THREE.Scene();
scene.background = new THREE.Color('#02040a');
scene.fog = new THREE.Fog('#070b0d', 7, 19);
const camera = new THREE.PerspectiveCamera(58, 1, 0.05, 60);
const CAM_POS = new THREE.Vector3(0, 1.78, 3.7);
camera.position.copy(CAM_POS);
const LOOK_UP = new THREE.Vector3(0, 1.15, -4);
const LOOK_DOWN = new THREE.Vector3(0, 0.9, 1.9); const CAM_LEAN = new THREE.Vector3(0, 1.62, 3.25);
const LOOK_FEET = new THREE.Vector3(0, 0, 2.75);
let lookTarget = LOOK_UP.clone(); const lookCur = LOOK_UP.clone();

function canvasTex(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; }
const mat = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.6, metalness: 0.05, ...o });

// floor
const floorTex = canvasTex(512, 512, (g, w) => { const T = w / 2; for (let y = 0; y < 2; y++) for (let x = 0; x < 2; x++) { g.fillStyle = (x + y) % 2 ? '#bfc4c9' : '#d3d6d8'; g.fillRect(x * T, y * T, T, T); }
  const img = g.getImageData(0, 0, w, w), d = img.data; for (let i = 0; i < d.length; i += 4) { const n = (Math.random() - 0.5) * 14; d[i] += n; d[i + 1] += n; d[i + 2] += n; } g.putImageData(img, 0, 0);
  for (let i = 0; i < 26; i++) { const x = Math.random() * w, y = Math.random() * w, r = 10 + Math.random() * 60; const gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, 'rgba(70,64,52,.16)'); gr.addColorStop(1, 'rgba(70,64,52,0)'); g.fillStyle = gr; g.fillRect(x - r, y - r, r * 2, r * 2); }
  g.strokeStyle = 'rgba(40,40,40,.18)'; for (let i = 0; i < 14; i++) { g.lineWidth = 1 + Math.random() * 2; g.beginPath(); const x = Math.random() * w, y = Math.random() * w; g.moveTo(x, y); g.quadraticCurveTo(x + 20, y + Math.random() * 20, x + 30 + Math.random() * 60, y + Math.random() * 10); g.stroke(); }
  g.strokeStyle = '#8f959c'; g.lineWidth = 3; g.strokeRect(0, 0, w, w); g.beginPath(); g.moveTo(T, 0); g.lineTo(T, w); g.moveTo(0, T); g.lineTo(w, T); g.stroke(); });
floorTex.wrapS = floorTex.wrapT = THREE.RepeatWrapping; floorTex.repeat.set(4, 7);
const floor = new THREE.Mesh(new THREE.PlaneGeometry(8.4, 14), mat('#ffffff', { map: floorTex, roughness: 0.28, metalness: 0.08 }));
floor.rotation.x = -Math.PI / 2; floor.position.set(0, 0, -2.6); floor.receiveShadow = true; scene.add(floor);
// walls & ceiling
const wallTex = canvasTex(256, 256, (g, w, h) => { g.fillStyle = '#e3e6e2'; g.fillRect(0, 0, w, h); const gr = g.createLinearGradient(0, h, 0, 0); gr.addColorStop(0, 'rgba(80,74,60,.35)'); gr.addColorStop(0.25, 'rgba(80,74,60,.08)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 9; i++) { const x = Math.random() * w; const dr = g.createLinearGradient(0, 0, 0, h); dr.addColorStop(0, 'rgba(90,80,60,.10)'); dr.addColorStop(1, 'rgba(90,80,60,0)'); g.fillStyle = dr; g.fillRect(x, 0, 2 + Math.random() * 5, h * (0.3 + Math.random() * 0.5)); } });
const wallMat = mat('#ffffff', { roughness: 0.9, map: wallTex });
const wallL = new THREE.Mesh(new THREE.PlaneGeometry(14, 3.2), wallMat); wallL.position.set(-4.2, 1.6, -2.6); wallL.rotation.y = Math.PI / 2; wallL.receiveShadow = true; scene.add(wallL);
const wallR = wallL.clone(); wallR.position.x = 4.2; wallR.rotation.y = -Math.PI / 2; scene.add(wallR);
const ceil = new THREE.Mesh(new THREE.PlaneGeometry(8.4, 14), mat('#dfe3ea', { roughness: 1, emissive: '#2a3230', emissiveIntensity: 1 })); ceil.rotation.x = Math.PI / 2; ceil.position.set(0, 3.2, -2.6); scene.add(ceil);
// stripe on walls (brand band)
[-4.18, 4.18].forEach((x, i) => { const b = new THREE.Mesh(new THREE.PlaneGeometry(14, 0.22), mat('#1d3fd8', { roughness: 0.5 }));
  b.position.set(x, 2.55, -2.6); b.rotation.y = i ? -Math.PI / 2 : Math.PI / 2; scene.add(b);
  const r = b.clone(); r.material = mat('#e3241b'); r.position.y = 2.3; r.scale.y = 0.4; scene.add(r); });

// front wall with glass door
const front = new THREE.Group(); scene.add(front);
const frontMat = mat('#eef1f6', { roughness: 0.9 });
[[-2.75, 3.0], [2.75, 3.0]].forEach(([x, w]) => { const p = new THREE.Mesh(new THREE.PlaneGeometry(w, 3.2), frontMat); p.position.set(x, 1.6, -9.6); front.add(p); });
const lintel = new THREE.Mesh(new THREE.PlaneGeometry(2.5, 0.9), frontMat); lintel.position.set(0, 2.75, -9.6); front.add(lintel);
const signTex = canvasTex(1024, 256, (g, w, h) => { g.fillStyle = '#1d3fd8'; g.fillRect(0, 0, w, h); g.fillStyle = '#e3241b'; g.fillRect(0, h - 46, w, 46);
  g.fillStyle = '#fff'; g.font = '900 120px "Apple SD Gothic Neo","Malgun Gothic",sans-serif'; g.textBaseline = 'middle'; g.fillText('24 편의점', 40, 98);
  g.font = '800 46px system-ui,sans-serif'; g.fillStyle = '#ffd60a'; g.fillText('OPEN ALL NIGHT', 640, 98); });
const sign = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 1.05), new THREE.MeshBasicMaterial({ map: signTex })); sign.position.set(0, 2.62, -9.55); scene.add(sign);
// outside night
const nightTex = canvasTex(512, 512, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#02030a'); gr.addColorStop(0.6, '#0b1430'); gr.addColorStop(1, '#141a24');
  g.fillStyle = gr; g.fillRect(0, 0, w, h); const r = g.createRadialGradient(370, 170, 4, 370, 170, 120); r.addColorStop(0, 'rgba(255,190,110,.9)'); r.addColorStop(1, 'rgba(255,190,110,0)');
  g.fillStyle = r; g.fillRect(0, 0, w, h); g.fillStyle = '#1a1e28'; g.fillRect(366, 170, 6, 300); g.fillStyle = '#0c0f16'; g.fillRect(0, 400, w, 112);
  for (let i = 0; i < 40; i++) { g.fillStyle = `rgba(160,190,255,${Math.random() * .25})`; g.fillRect(Math.random() * w, Math.random() * 400, 1, 14); } });
const outside = new THREE.Mesh(new THREE.PlaneGeometry(9, 6), new THREE.MeshBasicMaterial({ map: nightTex, fog: false })); outside.position.set(0, 2, -13); scene.add(outside);
// door panels (sliding)
const glassMat = new THREE.MeshStandardMaterial({ color: '#9fc4ff', transparent: true, opacity: 0.16, roughness: 0.05, metalness: 0.3 });
const frameMat = mat('#2a2f3a', { metalness: 0.6, roughness: 0.4 });
function doorPanel() { const g = new THREE.Group(); const gl = new THREE.Mesh(new THREE.PlaneGeometry(1.2, 2.3), glassMat); gl.position.y = 1.15; g.add(gl);
  const t = new THREE.Mesh(new THREE.BoxGeometry(1.24, 0.06, 0.06), frameMat); t.position.y = 2.3; g.add(t); const b = t.clone(); b.position.y = 0.03; g.add(b);
  const s1 = new THREE.Mesh(new THREE.BoxGeometry(0.06, 2.3, 0.06), frameMat); s1.position.set(-0.6, 1.15, 0); g.add(s1); const s2 = s1.clone(); s2.position.x = 0.6; g.add(s2);
  const pull = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.5, 0.05), mat('#c9ced8', { metalness: 0.9, roughness: 0.2 })); pull.position.set(0.45, 1.1, 0.05); g.add(pull); return g; }
const doorL = doorPanel(); doorL.position.set(-0.6, 0, -9.58); scene.add(doorL);
const doorR = doorPanel(); doorR.position.set(0.6, 0, -9.56); doorR.scale.x = -1; scene.add(doorR);
let doorOpen = 0, doorTarget = 0;

// lights
const hemi = new THREE.HemisphereLight('#dff5ec', '#6f7a72', 0.3); scene.add(hemi);
const sun = new THREE.DirectionalLight('#eafff5', 2.2); sun.position.set(4.2, 6.5, 0.5); sun.target.position.set(-0.8, 0, -3.5);
sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); const sc = sun.shadow.camera; sc.left = -5; sc.right = 5; sc.top = 8; sc.bottom = -8; sc.near = 1; sc.far = 16;
sun.shadow.bias = -0.0008; sun.shadow.radius = 3; scene.add(sun, sun.target);
const panels = []; const panelMat = new THREE.MeshStandardMaterial({ color: '#ffffff', emissive: '#effff8', emissiveIntensity: 1.6 });
for (let z = 1.5; z > -9; z -= 2.6) for (const x of [-1.6, 1.6]) { const p = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.04, 1.6), panelMat); p.position.set(x, 3.18, z); scene.add(p); panels.push(p); }
const exitTex = canvasTex(256, 96, (g, w, h) => { g.fillStyle = '#0a7d32'; g.fillRect(0, 0, w, h); g.fillStyle = '#fff'; g.font = '900 44px system-ui'; g.textBaseline = 'middle'; g.fillText('비상구 EXIT', 18, h / 2); });
const exitSign = new THREE.Mesh(new THREE.PlaneGeometry(0.7, 0.26), new THREE.MeshBasicMaterial({ map: exitTex })); exitSign.position.set(-3.0, 2.85, -9.5); scene.add(exitSign);

// posters, wall clock, the figure outside
function drawMissing(g, w, h, name, n) { g.fillStyle = '#f3efe3'; g.fillRect(0, 0, w, h); g.fillStyle = '#c4161c'; g.font = '900 54px system-ui,sans-serif'; g.textAlign = 'center'; g.fillText('MISSING', w / 2, 62);
  g.fillStyle = '#222'; g.font = '800 22px "Apple SD Gothic Neo","Malgun Gothic",sans-serif'; g.fillText('실종 · 야간 근무자', w / 2, 92);
  g.fillStyle = '#9a9a92'; g.fillRect(56, 108, w - 112, 150); g.fillStyle = '#4a4a46'; g.beginPath(); g.arc(w / 2, 168, 36, 0, Math.PI * 2); g.fill(); g.fillRect(w / 2 - 62, 206, 124, 52);
  if (n >= 4) { g.fillStyle = 'rgba(29,63,216,.9)'; g.fillRect(56, 224, w - 112, 34); g.fillStyle = '#fff'; g.font = '800 18px system-ui'; g.fillText('STORE UNIFORM', w / 2, 247); }
  g.fillStyle = '#111'; g.font = '900 34px system-ui,sans-serif'; g.fillText(name.toUpperCase(), w / 2, 298); g.font = '600 18px system-ui'; g.fillStyle = '#333';
  g.fillText('Last seen: night shift, 05:59', w / 2, 326); g.fillText('If you see them, do not look up.', w / 2, 350);
  for (let i = 0; i < 6; i++) { g.save(); g.translate(30 + i * 40, h - 34); g.rotate(Math.PI / 2); g.fillStyle = '#222'; g.font = '600 13px system-ui'; g.fillText('010-0000-0000', 0, 0); g.restore(); } }
const missingTex = canvasTex(320, 440, (g, w, h) => drawMissing(g, w, h, 'Do-yun', 0));
function setMissing(n) { const names = ['Do-yun', 'Do-yun', 'Do-yun', 'Do-y', PLAYER]; const c = missingTex.image; drawMissing(c.getContext('2d'), c.width, c.height, names[n] || PLAYER, n); missingTex.needsUpdate = true; }
const missing = new THREE.Mesh(new THREE.PlaneGeometry(0.62, 0.85), new THREE.MeshStandardMaterial({ map: missingTex, roughness: 0.95 })); missing.scale.set(-0.75, 0.75, 1); missing.position.set(0.15, 1.35, 0.03); missing.rotation.z = 0.03; doorR.add(missing);
const promoTex = canvasTex(320, 440, (g, w, h) => { g.fillStyle = '#ffd60a'; g.fillRect(0, 0, w, h); g.fillStyle = '#e3241b'; g.font = '900 120px system-ui'; g.textAlign = 'center'; g.fillText('2+1', w / 2, 150);
  g.fillStyle = '#1b1f2a'; g.font = '900 40px "Apple SD Gothic Neo","Malgun Gothic",sans-serif'; g.fillText('컵라면 행사', w / 2, 220); g.font = '700 22px system-ui'; g.fillText('CUP NOODLE · ALL NIGHT', w / 2, 256);
  g.fillStyle = '#e3241b'; g.fillRect(30, 300, w - 60, 90); g.fillStyle = '#fff'; g.font = '900 30px "Apple SD Gothic Neo","Malgun Gothic",sans-serif'; g.fillText('뜨거운 물 있어요', w / 2, 358); });
const promo = new THREE.Mesh(new THREE.PlaneGeometry(0.62, 0.85), new THREE.MeshStandardMaterial({ map: promoTex, roughness: 0.9 })); promo.position.set(2.2, 1.45, -9.57); promo.rotation.z = -0.02; scene.add(promo);
const hiringTex = canvasTex(256, 180, (g, w, h) => { g.fillStyle = '#fff'; g.fillRect(0, 0, w, h); g.fillStyle = '#1d3fd8'; g.font = '900 34px "Apple SD Gothic Neo","Malgun Gothic",sans-serif'; g.textAlign = 'center'; g.fillText('야간 알바 구함', w / 2, 52);
  g.fillStyle = '#111'; g.font = '700 22px system-ui'; g.fillText('NIGHT STAFF WANTED', w / 2, 88); g.font = '600 18px system-ui'; g.fillText('00:00 – 06:00 · start today', w / 2, 120); g.fillStyle = '#c4161c'; g.fillText('(again)', w / 2, 150); });
const hiring = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 0.35), new THREE.MeshStandardMaterial({ map: hiringTex, roughness: 0.95 })); hiring.position.set(3.2, 1.25, -9.57); scene.add(hiring);
const wallClockTex = canvasTex(256, 256, () => {});
function drawWallClock(min) { const c = wallClockTex.image, g = c.getContext('2d'), w = 256; g.clearRect(0, 0, w, w); g.fillStyle = '#f7f7f2'; g.beginPath(); g.arc(128, 128, 120, 0, Math.PI * 2); g.fill();
  g.lineWidth = 10; g.strokeStyle = '#1b1f2a'; g.stroke(); g.fillStyle = '#1b1f2a'; for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2; g.fillRect(128 + Math.sin(a) * 98 - 3, 128 - Math.cos(a) * 98 - 8, 6, 16); }
  const hA = ((min / 60) % 12) / 12 * Math.PI * 2, mA = (min % 60) / 60 * Math.PI * 2; g.lineCap = 'round'; g.lineWidth = 10; g.beginPath(); g.moveTo(128, 128); g.lineTo(128 + Math.sin(hA) * 58, 128 - Math.cos(hA) * 58); g.stroke();
  g.lineWidth = 6; g.beginPath(); g.moveTo(128, 128); g.lineTo(128 + Math.sin(mA) * 88, 128 - Math.cos(mA) * 88); g.stroke(); g.fillStyle = '#c4161c'; g.beginPath(); g.arc(128, 128, 8, 0, Math.PI * 2); g.fill(); wallClockTex.needsUpdate = true; }
const wallClock = new THREE.Mesh(new THREE.CircleGeometry(0.28, 32), new THREE.MeshStandardMaterial({ map: wallClockTex, transparent: true, roughness: 0.6 })); wallClock.position.set(-4.16, 2.0, -6.6); wallClock.rotation.y = Math.PI / 2; scene.add(wallClock); drawWallClock(0);
const watcherTex = canvasTex(128, 320, (g, w, h) => { const halo = g.createRadialGradient(w / 2, 150, 10, w / 2, 150, 90); halo.addColorStop(0, 'rgba(120,140,170,.35)'); halo.addColorStop(1, 'rgba(120,140,170,0)'); g.fillStyle = halo; g.fillRect(0, 0, w, h); g.fillStyle = '#9aa0a8'; g.beginPath(); g.ellipse(w / 2, 46, 21, 27, 0, 0, Math.PI * 2); g.fill(); g.fillStyle = '#05060a'; g.beginPath(); g.ellipse(w / 2, 36, 24, 22, 0, Math.PI, Math.PI * 2); g.fill(); g.fillStyle = '#05060a'; g.beginPath(); g.moveTo(w / 2 - 22, 78); g.quadraticCurveTo(w / 2 - 50, 120, w / 2 - 40, 300); g.lineTo(w / 2 + 40, 300); g.quadraticCurveTo(w / 2 + 50, 120, w / 2 + 22, 78); g.fill(); g.fillRect(w / 2 - 30, 290, 60, 30); });
const watcher = new THREE.Mesh(new THREE.PlaneGeometry(0.55, 1.75), new THREE.MeshBasicMaterial({ map: watcherTex, transparent: true, fog: false, depthWrite: false })); watcher.position.set(1.4, 0.95, -12.7); watcher.visible = false; scene.add(watcher);
// pale hands that rest on the counter while something without a shadow waits there
const handMat = new THREE.MeshStandardMaterial({ color: '#7d8883', roughness: 0.9 }); const nailMat = new THREE.MeshStandardMaterial({ color: '#2a1f22', roughness: 0.5 });
function makeHand(side) { const g = new THREE.Group(); const palm = new THREE.Mesh(new THREE.BoxGeometry(0.085, 0.022, 0.1), handMat); g.add(palm);
  for (let i = 0; i < 4; i++) { const f = new THREE.Mesh(new THREE.CapsuleGeometry(0.008, 0.085 + (i === 1 || i === 2 ? 0.02 : 0), 3, 6), handMat); f.rotation.x = Math.PI / 2; f.position.set(-0.03 + i * 0.02, -0.004, 0.1); g.add(f); const n = new THREE.Mesh(new THREE.BoxGeometry(0.012, 0.006, 0.016), nailMat); n.position.set(-0.03 + i * 0.02, 0.004, 0.155 + (i === 1 || i === 2 ? 0.01 : 0)); g.add(n); }
  const th = new THREE.Mesh(new THREE.CapsuleGeometry(0.009, 0.05, 3, 6), handMat); th.rotation.set(Math.PI / 2, 0, side * 0.7); th.position.set(side * 0.05, 0, 0.03); g.add(th);
  const wrist = new THREE.Mesh(new THREE.CapsuleGeometry(0.03, 0.3, 4, 8), handMat); wrist.rotation.x = Math.PI / 2; wrist.position.set(0, 0.01, -0.2); g.add(wrist);
  g.visible = false; counter.add(g); return g; }
let hands = [], handT = 0;
function showHands(on) { hands.forEach((h, i) => { h.visible = on; h.position.set(i ? 0.2 : -0.22, 1.058, 1.62); h.rotation.y = i ? -0.12 : 0.12; }); handT = 0; }
// someone walking past outside, and things that fall off shelves on their own
const passer = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 1.6), new THREE.MeshBasicMaterial({ map: watcherTex, transparent: true, fog: false, depthWrite: false, opacity: 0.85 })); passer.position.set(-6, 0.9, -12.75); passer.visible = false; scene.add(passer);
let passerV = 0, ambientT = 18, falling = null;
function ambientEvent() {
  if (Math.random() < 0.5) { passer.visible = true; passerV = (Math.random() < 0.5 ? 1 : -1) * (0.9 + Math.random() * 0.5); passer.position.x = passerV > 0 ? -5 : 5; return; }
  const it = ITEMS[(Math.random() * ITEMS.length) | 0]; const m = makeItem(it); m.userData.click = null; m.position.set(-1.55, 1.42, -3.6 + Math.random() * 2.2); scene.add(m);
  falling = { m, v: 0, vx: 0.6 + Math.random() * 0.4, life: 14 }; }

// shelves (left)
const shelfMat = mat('#f4f6fa', { roughness: 0.5 });
const productGeo = new THREE.BoxGeometry(0.16, 0.22, 0.12);
const palette = ['#e3241b', '#ffd60a', '#1d3fd8', '#ff7a00', '#0a7d32', '#ffffff', '#64d2ff', '#ff2d55', '#5a3418', '#1b1f2a'];
const PKG_WORDS = ['라면', '과자', '스낵', '우유', '커피', '젤리', '김', '두유', '초코', '쿠키'];
const pkgMats = palette.map((bg, i) => { const fg = ['#ffd60a', '#e3241b', '#ffffff', '#ffffff', '#ffffff', '#e3241b', '#1d3fd8', '#ffffff', '#ffd60a', '#7dff8a'][i];
  const t = canvasTex(128, 176, (g, w, h) => { g.fillStyle = bg; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(255,255,255,.9)'; g.fillRect(0, h * 0.58, w, h * 0.2);
    g.fillStyle = fg; g.font = '900 40px "Apple SD Gothic Neo","Malgun Gothic",sans-serif'; g.textAlign = 'center'; g.fillText(PKG_WORDS[i], w / 2, h * 0.42);
    g.fillStyle = bg === '#ffffff' ? '#1d3fd8' : bg; g.fillRect(14, h * 0.63, w - 28, 6); g.fillRect(14, h * 0.7, w * 0.5, 5);
    const sh = g.createLinearGradient(0, 0, w, 0); sh.addColorStop(0, 'rgba(0,0,0,.25)'); sh.addColorStop(0.3, 'rgba(255,255,255,.08)'); sh.addColorStop(1, 'rgba(0,0,0,.2)'); g.fillStyle = sh; g.fillRect(0, 0, w, h); });
  const side = new THREE.MeshStandardMaterial({ color: bg, roughness: 0.5 }); const front = new THREE.MeshStandardMaterial({ map: t, roughness: 0.45 });
  return [side, side, side, side, front, side]; });
function shelfUnit(x, z, len, rotY) {
  const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = rotY; scene.add(g);
  const back = new THREE.Mesh(new THREE.BoxGeometry(len, 1.75, 0.06), shelfMat); back.position.set(0, 0.875, -0.22); back.castShadow = true; back.receiveShadow = true; g.add(back);
  const per = Math.floor(len / 0.2); const buckets = palette.map(() => []);
  for (let lv = 0; lv < 4; lv++) { const y = 0.12 + lv * 0.42; const sh = new THREE.Mesh(new THREE.BoxGeometry(len, 0.03, 0.44), shelfMat); sh.position.set(0, y, 0); sh.receiveShadow = true; g.add(sh);
    const tag = new THREE.Mesh(new THREE.BoxGeometry(len, 0.05, 0.01), mat(lv % 2 ? '#ffd60a' : '#e3241b')); tag.position.set(0, y - 0.01, 0.225); g.add(tag);
    let run = (Math.random() * palette.length) | 0;
    for (let i = 0; i < per; i++) { if (Math.random() < 0.3) run = (Math.random() * palette.length) | 0; if (Math.random() < 0.06) continue;
      const s = 0.85 + Math.random() * 0.4; buckets[run].push([-len / 2 + 0.1 + i * 0.2 + (Math.random() - 0.5) * 0.02, y + 0.125 * s, 0.02 + (Math.random() - 0.5) * 0.04, s, (Math.random() - 0.5) * 0.12]); } }
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler();
  buckets.forEach((arr, k) => { if (!arr.length) return; const inst = new THREE.InstancedMesh(productGeo, pkgMats[k], arr.length); inst.castShadow = true;
    arr.forEach(([px, py, pz, sc, ry], j) => { q.setFromEuler(e.set(0, ry, 0)); m.compose(new THREE.Vector3(px, py, pz), q, new THREE.Vector3(1, sc, 1)); inst.setMatrixAt(j, m); }); g.add(inst); });
  return g;
}
shelfUnit(-3.95, -3.2, 5.4, Math.PI / 2);
shelfUnit(-1.85, -4.2, 3.2, Math.PI / 2); shelfUnit(-1.4, -4.2, 3.2, -Math.PI / 2);
// end-cap display
const endcap = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.9, 0.6), mat('#e3241b')); endcap.position.set(-1.62, 0.45, -2.2); endcap.castShadow = true; scene.add(endcap);
const popTex = canvasTex(256, 256, (g, w) => { g.fillStyle = '#ffd60a'; g.beginPath(); for (let i = 0; i < 24; i++) { const a = i / 24 * Math.PI * 2, r = i % 2 ? 100 : 124; g.lineTo(128 + Math.cos(a) * r, 128 + Math.sin(a) * r); } g.fill();
  g.fillStyle = '#e3241b'; g.font = '900 64px "Apple SD Gothic Neo","Malgun Gothic",sans-serif'; g.textAlign = 'center'; g.fillText('1+1', 128, 128); g.font = '800 30px system-ui'; g.fillText('행사', 128, 168); });
const pop = new THREE.Mesh(new THREE.PlaneGeometry(0.6, 0.6), new THREE.MeshBasicMaterial({ map: popTex, transparent: true })); pop.position.set(-1.62, 1.25, -1.88); scene.add(pop);

// fridge wall (right) with emissive interior and one door that can open
const fridge = new THREE.Group(); fridge.position.set(3.85, 0, -3.6); fridge.rotation.y = -Math.PI / 2; scene.add(fridge);
const fBody = new THREE.Mesh(new THREE.BoxGeometry(6.4, 2.3, 0.7), mat('#2a2f3a', { metalness: 0.5, roughness: 0.4 })); fBody.position.set(0, 1.15, -0.05); fBody.castShadow = true; fridge.add(fBody);
const fGlowTex = canvasTex(512, 256, (g, w, h) => { g.fillStyle = '#dff3ff'; g.fillRect(0, 0, w, h); for (let r = 0; r < 4; r++) for (let i = 0; i < 26; i++) {
  g.fillStyle = ['#0a7d32', '#ffd60a', '#e3241b', '#1d3fd8', '#ffffff', '#ff7a00', '#64d2ff'][(i * 7 + r * 3) % 7]; g.fillRect(6 + i * 19.5, 18 + r * 60, 14, 40); g.fillStyle = '#9fb3c4'; g.fillRect(0, 60 + r * 60, w, 4); } });
const fGlow = new THREE.Mesh(new THREE.PlaneGeometry(6.2, 2.1), new THREE.MeshStandardMaterial({ map: fGlowTex, emissive: '#ffffff', emissiveMap: fGlowTex, emissiveIntensity: 0.85 }));
fGlow.position.set(0, 1.15, 0.31); fridge.add(fGlow);
const fridgeDoors = [];
for (let i = 0; i < 5; i++) { const pivot = new THREE.Group(); pivot.position.set(-3.1 + i * 1.24 + 1.24, 0.06, 0.37); fridge.add(pivot);
  const d = new THREE.Group(); d.position.set(-0.62, 0, 0); pivot.add(d);
  const gl = new THREE.Mesh(new THREE.PlaneGeometry(1.16, 2.1), glassMat); gl.position.y = 1.08; d.add(gl);
  const fr = new THREE.Mesh(new THREE.BoxGeometry(1.2, 2.16, 0.04), new THREE.MeshStandardMaterial({ color: '#2a2f3a', transparent: true, opacity: 0.0 })); fr.position.y = 1.08; d.add(fr);
  [[0, 2.15, 1.2, 0.05], [0, 0.02, 1.2, 0.05], [-0.58, 1.08, 0.05, 2.16], [0.58, 1.08, 0.05, 2.16]].forEach(([x, y, w, h]) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.05), frameMat); b.position.set(x, y, 0.01); d.add(b); });
  const handle = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.6, 0.06), mat('#c9ced8', { metalness: 0.9 })); handle.position.set(-0.5, 1.1, 0.06); d.add(handle);
  fridgeDoors.push({ pivot, hit: fr, open: 0, target: 0 }); }
const freezerDoor = fridgeDoors[4];
freezerDoor.hit.userData.click = 'freezer';
const fridgeLight = new THREE.PointLight('#bfe6ff', 0.0, 4); fridgeLight.position.set(3.2, 1.4, -1.6); scene.add(fridgeLight);

// counter
const counter = new THREE.Group(); scene.add(counter);
hands = [makeHand(-1), makeHand(1)];
const cBody = new THREE.Mesh(new THREE.BoxGeometry(3.4, 1.0, 0.75), mat('#1d3fd8', { roughness: 0.5 })); cBody.position.set(0, 0.5, 2.0); cBody.castShadow = true; cBody.receiveShadow = true; counter.add(cBody);
const cTop = new THREE.Mesh(new THREE.BoxGeometry(3.5, 0.05, 0.85), mat('#f4f6fa', { roughness: 0.3 })); cTop.position.set(0, 1.02, 2.0); cTop.receiveShadow = true; counter.add(cTop);
const cStripe = new THREE.Mesh(new THREE.BoxGeometry(3.42, 0.12, 0.01), mat('#ffd60a')); cStripe.position.set(0, 0.85, 1.62); counter.add(cStripe);
// register
const reg = new THREE.Group(); reg.position.set(1.25, 1.05, 2.05); counter.add(reg);
const regBase = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.12, 0.4), mat('#1b1f2a')); regBase.position.y = 0.06; reg.add(regBase);
const regScreenTex = canvasTex(256, 128, (g, w, h) => { g.fillStyle = '#081008'; g.fillRect(0, 0, w, h); });
const regScreen = new THREE.Mesh(new THREE.PlaneGeometry(0.36, 0.18), new THREE.MeshBasicMaterial({ map: regScreenTex })); regScreen.position.set(0, 0.29, -0.03); regScreen.rotation.x = -0.35;
const regPole = new THREE.Mesh(new THREE.BoxGeometry(0.04, 0.2, 0.04), mat('#1b1f2a')); regPole.position.set(0, 0.17, -0.05); reg.add(regPole, regScreen); reg.scale.setScalar(0.62);
function drawRegister(text, sub = '') { const c = regScreenTex.image; const g = c.getContext('2d'); g.fillStyle = '#081008'; g.fillRect(0, 0, 256, 128);
  g.fillStyle = '#7dff8a'; g.font = '700 44px ui-monospace,monospace'; g.textAlign = 'right'; g.fillText(text, 240, 64); g.font = '600 20px ui-monospace,monospace'; g.fillText(sub, 240, 104); regScreenTex.needsUpdate = true; }
// phone
const phone = new THREE.Group(); phone.position.set(-1.3, 1.05, 2.15); counter.add(phone);
const phBase = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.07, 0.2), mat('#e3241b')); phBase.position.y = 0.035; phone.add(phBase);
const phHand = new THREE.Mesh(new THREE.CapsuleGeometry(0.035, 0.2, 4, 8), mat('#e3241b')); phHand.rotation.z = Math.PI / 2; phHand.position.set(0, 0.1, 0); phone.add(phHand);
const phHit = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.3, 0.35), new THREE.MeshBasicMaterial({ visible: false })); phHit.position.y = 0.1; phHit.userData.click = 'phone'; phone.add(phHit);
const phLed = new THREE.Mesh(new THREE.SphereGeometry(0.015), new THREE.MeshBasicMaterial({ color: '#330000' })); phLed.position.set(0.09, 0.075, 0.07); phone.add(phLed);
// name note & clutter
const noteTex = canvasTex(256, 256, (g, w) => { g.fillStyle = '#f8fbff'; g.fillRect(0, 0, w, w); g.strokeStyle = 'rgba(29,63,216,.2)'; for (let y = 30; y < w; y += 22) { g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke(); }
  g.fillStyle = '#1d3fd8'; g.font = '600 30px Hand,cursive'; ['RULES', '1. scan, sell', '2. no shadow =', '   look down', '...'].forEach((s, i) => g.fillText(s, 16, 40 + i * 34)); });
const deskNote = new THREE.Mesh(new THREE.PlaneGeometry(0.24, 0.24), new THREE.MeshStandardMaterial({ map: noteTex, roughness: 0.9 })); deskNote.rotation.x = -Math.PI / 2; deskNote.rotation.z = 0.2; deskNote.position.set(-0.75, 1.047, 2.25); counter.add(deskNote);
// light switch on a pillar at right of counter
const pillar = new THREE.Mesh(new THREE.BoxGeometry(0.3, 3.2, 0.3), wallMat); pillar.position.set(2.05, 1.6, 2.55); pillar.castShadow = true; scene.add(pillar);
const swPlate = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.2, 0.13), mat('#f4f6fa')); swPlate.position.set(1.89, 1.35, 2.4); scene.add(swPlate);
const swToggle = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.07, 0.04), mat('#e3241b')); swToggle.position.set(1.87, 1.38, 2.4); scene.add(swToggle);
const swHit = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.4, 0.3), new THREE.MeshBasicMaterial({ visible: false })); swHit.position.set(1.85, 1.35, 2.4); swHit.userData.click = 'switch'; scene.add(swHit);
// own floor behind counter (for the ending)
const behind = new THREE.Mesh(new THREE.PlaneGeometry(3.4, 1.2), mat('#ffffff', { map: floorTex.clone(), roughness: 0.35 })); behind.material.map.repeat.set(3, 1); behind.rotation.x = -Math.PI / 2; behind.position.set(0, 0.002, 2.95); behind.receiveShadow = true; scene.add(behind);
const stool = new THREE.Group(); stool.position.set(0.75, 0, 2.95); scene.add(stool);
const seat = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.18, 0.05, 20), mat('#e3241b')); seat.position.y = 0.62; seat.castShadow = true; stool.add(seat);
for (let i = 0; i < 3; i++) { const a = i / 3 * Math.PI * 2; const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, 0.62), mat('#c9ced8', { metalness: 0.8 })); leg.position.set(Math.cos(a) * 0.13, 0.31, Math.sin(a) * 0.13); leg.castShadow = true; stool.add(leg); }
const bucket = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.13, 0.3, 18), mat('#ffd60a')); bucket.position.set(-0.85, 0.15, 3.0); bucket.castShadow = true; scene.add(bucket);
const mop = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.015, 1.3), mat('#5a3418')); mop.position.set(-0.8, 0.7, 3.0); mop.rotation.z = 0.25; mop.castShadow = true; scene.add(mop);
const endLight = new THREE.SpotLight('#fff4e0', 0, 6, 0.6, 0.5, 1); endLight.position.set(0.2, 3.1, 3.3); endLight.target.position.set(0, 0, 2.9); endLight.castShadow = true; endLight.shadow.mapSize.set(1024, 1024); scene.add(endLight, endLight.target);
// rain outside
const rainTex = canvasTex(256, 512, (g, w, h) => { g.clearRect(0, 0, w, h); for (let i = 0; i < 220; i++) { g.strokeStyle = `rgba(170,200,255,${0.15 + Math.random() * 0.35})`; g.lineWidth = 1; const x = Math.random() * w, y = Math.random() * h; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 3, y + 18 + Math.random() * 14); g.stroke(); } });
rainTex.wrapS = rainTex.wrapT = THREE.RepeatWrapping; rainTex.repeat.set(3, 2);
const rain = new THREE.Mesh(new THREE.PlaneGeometry(9, 6), new THREE.MeshBasicMaterial({ map: rainTex, transparent: true, fog: false, depthWrite: false })); rain.position.set(0, 2, -12.5); scene.add(rain);

// ---------------------------------------------------------------- items on counter
function itemTex(it) { return canvasTex(256, 256, (g, w, h) => { g.fillStyle = it.bg; g.fillRect(0, 0, w, h); g.fillStyle = it.fg; g.textAlign = 'center';
  g.font = `900 ${it.ko.length > 3 ? 46 : 70}px "Apple SD Gothic Neo","Malgun Gothic",sans-serif`; g.fillText(it.ko, w / 2, 120); g.font = '800 28px system-ui,sans-serif'; g.fillText(it.en, w / 2, 170);
  g.fillRect(40, 196, w - 80, 6); g.fillStyle = '#000'; for (let i = 0; i < 20; i++) g.fillRect(60 + i * 7, 212, (i % 3) + 1, 30); }); }
const itemTexCache = new Map();
function makeItem(it) {
  if (!itemTexCache.has(it.en)) itemTexCache.set(it.en, itemTex(it));
  const tex = itemTexCache.get(it.en); const m = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.45 }); const side = new THREE.MeshStandardMaterial({ color: it.bg, roughness: 0.45 });
  let mesh;
  if (it.shape === 'can') mesh = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 0.16, 20), [side, side, side]), mesh.material = [m, side, side];
  else if (it.shape === 'jar') mesh = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.065, 0.17, 18), [m, side, side]);
  else if (it.shape === 'tri') { mesh = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.05, 3), [side, m, side]); mesh.rotation.x = Math.PI / 2; mesh.rotation.y = Math.PI; }
  else if (it.shape === 'bag') mesh = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.24, 0.07), [side, side, side, side, m, side]);
  else mesh = new THREE.Mesh(new THREE.BoxGeometry(0.17, 0.12, 0.14), [side, side, m, side, m, side]);
  mesh.castShadow = true; mesh.userData.click = 'item'; mesh.userData.item = it; return mesh;
}

// ---------------------------------------------------------------- customers
const skin = ['#e6c2a2', '#d6a684', '#b98262', '#86583c', '#eed3bb'];
const jackets = ['#2b3a67', '#7a2a26', '#2a2f3a', '#2f4a3a', '#8a5a2b', '#5b6270', '#9a8a5a', '#c9ccd2', '#3d2f55', '#15181f'];
const hairs = ['#0b0b0e', '#2b1d14', '#4a3423', '#b9b9b9', '#6d4c2f'];
class Customer {
  constructor(traits) {
    this.t = traits; this.g = new THREE.Group(); this.state = 'enter'; this.wait = 0; this.phase = Math.random() * 6; this.items = []; this.scanned = 0; this.timer = 0;
    const h = 0.92 + Math.random() * 0.14; const jc = jackets[(Math.random() * jackets.length) | 0];
    const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.24, 0.55, 6, 14), mat(jc, { roughness: 0.75 })); body.position.y = 1.08; body.scale.set(1, 1, 0.72);
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.16, 20, 16), mat(skin[(Math.random() * skin.length) | 0], { roughness: 0.7 })); head.position.y = 1.62;
    const hair = new THREE.Mesh(new THREE.SphereGeometry(0.17, 20, 12, 0, Math.PI * 2, 0, Math.PI * 0.55), mat(hairs[(Math.random() * hairs.length) | 0], { roughness: 0.9 })); hair.position.y = 1.64; hair.rotation.x = -0.25;
    const eyeM = new THREE.MeshBasicMaterial({ color: '#0b0b0e' });
    const e1 = new THREE.Mesh(new THREE.SphereGeometry(0.024, 10, 10), eyeM); e1.position.set(-0.058, 1.64, 0.142); const e2 = e1.clone(); e2.position.x = 0.055;
    const brow = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.012, 0.01), eyeM); brow.position.set(-0.058, 1.685, 0.148); brow.rotation.z = 0.12; const brow2 = brow.clone(); brow2.position.x = 0.055; brow2.rotation.z = -0.12;
    const nose = new THREE.Mesh(new THREE.ConeGeometry(0.018, 0.05, 8), head.material); nose.rotation.x = Math.PI / 2; nose.position.set(0, 1.61, 0.165);
    const mouth = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.008, 0.01), new THREE.MeshBasicMaterial({ color: '#5a2a24' })); mouth.position.set(0, 1.56, 0.148);
    if (traits.ghost) { head.material = mat('#c9cfd2', { roughness: 0.9 }); e1.scale.set(1.2, 1.5, 1); e2.scale.set(1.2, 1.5, 1); nose.material = head.material; mouth.scale.x = 0.5; }
    const legM = mat(['#1b1f2a', '#334155', '#1e3a8a', '#3f3f46'][(Math.random() * 4) | 0], { roughness: 0.8 });
    this.legL = new THREE.Mesh(new THREE.CapsuleGeometry(0.08, 0.55, 4, 8), legM); this.legL.position.set(-0.1, 0.38, 0); this.legR = this.legL.clone(); this.legR.position.x = 0.1;
    this.armL = new THREE.Mesh(new THREE.CapsuleGeometry(0.06, 0.48, 4, 8), body.material); this.armL.position.set(-0.29, 1.08, 0); this.armL.rotation.z = -0.08; this.armR = this.armL.clone(); this.armR.position.x = 0.29; this.armR.rotation.z = 0.08;
    const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.07, 0.12, 10), head.material); neck.position.y = 1.47;
    const sh = new THREE.Mesh(new THREE.SphereGeometry(0.3, 16, 10, 0, Math.PI * 2, 0, Math.PI / 2), body.material); sh.scale.set(1.05, 0.45, 0.72); sh.position.y = 1.32;
    this.parts = [body, head, hair, e1, e2, brow, brow2, nose, mouth, neck, sh, this.legL, this.legR, this.armL, this.armR];
    if (Math.random() < 0.35) { const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.07, 18), mat(jackets[(Math.random() * jackets.length) | 0])); cap.position.y = 1.75; const brim = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.02, 0.16), cap.material); brim.position.set(0, 1.72, 0.17); this.parts.push(cap, brim); }
    if (Math.random() < 0.4) { const bp = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.42, 0.18), mat(jackets[(Math.random() * jackets.length) | 0], { roughness: 0.8 })); bp.position.set(0, 1.1, -0.24); this.parts.push(bp); }
    this.parts.forEach((p) => { p.castShadow = !traits.ghost; p.receiveShadow = false; this.g.add(p); });
    this.head = head; this.g.scale.setScalar(h); this.g.position.copy(DOOR_IN); this.g.rotation.y = 0; scene.add(this.g);
    const shelfSpot = new THREE.Vector3(-0.55 + Math.random() * 0.4, 0, -4.2 + Math.random() * 2.2);
    this.path = [DOOR.clone(), shelfSpot, COUNTER_SPOT.clone()]; this.speed = traits.ghost ? 1.05 : 1.3 + Math.random() * 0.25;
    this.stepAcc = 0;
  }
  walkTo(target, dt) {
    const p = this.g.position; const d = new THREE.Vector3().subVectors(target, p); d.y = 0; const dist = d.length();
    if (dist < 0.04) return true; d.normalize(); const step = Math.min(dist, this.speed * dt); p.addScaledVector(d, step);
    const ang = Math.atan2(d.x, d.z); this.g.rotation.y += (ang - this.g.rotation.y) * Math.min(1, dt * 8);
    this.phase += dt * 7.5; const s = Math.sin(this.phase) * 0.45; this.legL.rotation.x = s; this.legR.rotation.x = -s; this.armL.rotation.x = -s * 0.8; this.armR.rotation.x = s * 0.8;
    this.g.position.y = Math.abs(Math.sin(this.phase)) * 0.03;
    this.stepAcc += dt; if (this.stepAcc > 0.42) { this.stepAcc = 0; if (!this.t.ghost) sfx.step(0.04 + Math.max(0, (p.z + 9) / 10) * 0.05); }
    return false;
  }
  idle(dt) { this.legL.rotation.x *= 0.85; this.legR.rotation.x *= 0.85; this.armL.rotation.x *= 0.85; this.armR.rotation.x *= 0.85; this.g.position.y *= 0.8;
    this.phase += dt; this.head.rotation.y = Math.sin(this.phase * 0.7) * 0.15; }
  face(target, dt) { const d = new THREE.Vector3().subVectors(target, this.g.position); const ang = Math.atan2(d.x, d.z); this.g.rotation.y += (ang - this.g.rotation.y) * Math.min(1, dt * 6); }
  remove() { scene.remove(this.g); this.items.forEach((i) => counter.remove(i)); this.items = []; }
}

// ---------------------------------------------------------------- save, settings, watcher
const SAVE_KEY = 'nightshiftrules.v1';
const SAVE = (() => { try { return { unlocked: 0, week: 0, endings: [], perfect: [], best: 0, settings: { vol: 0.7, sway: 1, grain: true }, ...JSON.parse(localStorage.getItem(SAVE_KEY) || '{}') }; }
  catch (e) { return { unlocked: 0, week: 0, endings: [], perfect: [], best: 0, settings: { vol: 0.7, sway: 1, grain: true } }; } })();
function save() { try { localStorage.setItem(SAVE_KEY, JSON.stringify(SAVE)); } catch (e) {} }
function applySettings() { if (master) master.gain.value = SAVE.settings.vol; document.getElementById('grain').classList.toggle('hidden', !SAVE.settings.grain); }
const WATCH = [null, [-0.85, 0.72], [0.7, 0.82], [-0.35, 0.95], [0.2, 1.05]];
let watchBase = null;
function setWatcher(n) { watchBase = WATCH[Math.min(n, 4)]; watcher.visible = !!watchBase; if (watchBase) { watcher.position.set(watchBase[0], 0.95 * watchBase[1], -12.7); watcher.scale.setScalar(watchBase[1]); } }
function watcherAtDoor(on) { if (!watchBase && !on) return; if (on) { watcher.visible = true; watcher.position.set(0.25, 1.0, -10.1); watcher.scale.setScalar(1.12); } else setWatcher(G.endless ? 3 : G.night); }

// ---------------------------------------------------------------- game state
const G = { mode: 'title', night: 0, t: 0, money: 0, nightMoney: 0, strikes: 0, look: false, cust: null, queue: [], ev: { freezer: null, lights: null, phone: null },
  log: [], kept: 0, gap: 0, ending: null, rule0: false, total: 0, best: [] };
function minutes() { return Math.min(360, Math.floor((G.t / NIGHT_LEN) * 360)); }
function clockStr(m = minutes()) { const h = Math.floor(m / 60), mm = m % 60; return `${String(h).padStart(2, '0')}:${String(mm).padStart(2, '0')}`; }
function rulesFor(n) { return G.endless ? G.endlessDef.rules : NIGHTS[n].rules; }
function hasRule(r) { return rulesFor(G.night).includes(r); }

function renderRules(newOnes = []) {
  ui.rules.innerHTML = ''; rulesFor(G.night).forEach((r) => { const li = document.createElement('li'); li.value = r; li.textContent = RULES[r]; if (newOnes.includes(r)) li.className = 'new'; ui.rules.appendChild(li); });
  if (G.rule0) { const li = document.createElement('li'); li.className = 'red'; li.textContent = 'Before you clock out, look down at your own shadow.'; ui.rules.prepend(li); }
}
function setMoney() { ui.money.textContent = '₩' + G.money.toLocaleString(); }
function setStrikes() { ui.strikes.forEach((s, i) => s.classList.toggle('on', i < G.strikes)); }
let toastT = 0;
function toast(msg, kind = '') { ui.toast.textContent = msg; ui.toast.className = 'show ' + kind; toastT = 2.6; }
let dialogT = 0;
function say(who, text, dur = 3.5) { ui.speaker.textContent = who; ui.line.textContent = text; ui.dialog.classList.remove('hidden'); dialogT = dur; }
function strike(reason) {
  G.strikes++; G.perfect = false; G.log.push(`Night ${G.night + 1}, ${clockStr()}: ${reason}`); setStrikes(); sfx.bad(); toast(reason, 'bad');
  ui.app.classList.remove('shake'); void ui.app.offsetWidth; ui.app.classList.add('shake');
  if (G.strikes >= 3) setTimeout(() => gameOver(reason), 900);
}
function good(msg) { G.kept++; sfx.good(); toast(msg, 'good'); }
function scare() { sfx.scare(); ui.flash.style.background = '#7a0000'; ui.flash.style.opacity = 0.85; setTimeout(() => { ui.flash.style.opacity = 0; ui.flash.style.background = '#000'; }, 380);
  if (G.cust) { G.cust.g.position.z = 1.35; G.cust.head.scale.setScalar(1.25); } }
function updateButtons() {
  const c = G.cust; const at = c && c.state === 'counter';
  ui.refuse.disabled = !at || G.look; ui.sell.disabled = !at || G.look || !(c.items.length && c.scanned >= c.items.length);
  ui.ask.classList.toggle('hidden', !(at && c.t.usual && !c.asked)); ui.ask.disabled = G.look;
  ui.look.classList.toggle('active', G.look); ui.look.firstChild.textContent = G.look ? 'LOOK UP ' : 'LOOK DOWN ';
}

// ---------------------------------------------------------------- flow
function endlessNight(k) {
  const script = []; let t = 6; const pool = ['c', 'c', 'c', 'ghost', 'salt', 'usual', 'freezer', 'lights', 'phone'];
  while (t < 300) { const p = pool[(Math.random() * pool.length) | 0];
    if (p === 'c') script.push([t, 'c', {}]); else if (p === 'ghost') script.push([t, 'c', { ghost: true }]); else if (p === 'salt') script.push([t, 'c', { salt: true }]);
    else if (p === 'usual') script.push([t, 'c', { usual: Math.random() < 0.5 ? 'real' : 'fake' }]); else if (p === 'phone') script.push([t, 'phone', Math.random() < 0.5 ? 'manager' : 'delivery']); else script.push([t, p]);
    t += Math.max(14, 38 - k * 4) + Math.random() * 14; }
  return { rules: [1, 2, 3, 4, 5, 6, 7], script };
}
function curNight() { return G.endless ? G.endlessDef : NIGHTS[G.night]; }
function buildQueue() {
  const replay = G.endless || (SAVE.week || 0) > 0 || G.retry;
  G.queue = curNight().script.map(([at, type, arg]) => ({ at: replay ? Math.max(4, at + Math.round((Math.random() - 0.5) * 14)) : at, type, arg: arg && typeof arg === 'object' ? { ...arg } : arg, done: false }));
  if (replay && !G.endless) G.queue.forEach((q) => { if (q.type === 'c' && !q.arg.ghost && !q.arg.salt && !q.arg.usual && G.night > 0 && Math.random() < 0.15) q.arg.ghost = true; });
  G.queue.sort((a, b) => a.at - b.at);
}
function startNight(n) { showHands(false);
  G.night = n; G.t = 0; G.strikes = 0; G.nightMoney = 0; G.look = false; G.rule0 = false; G.gap = 0; G.kept = 0; G.ev = { freezer: null, lights: null, phone: null };
  if (G.cust) G.cust.remove(); G.cust = null; setLights(true); freezerDoor.target = 0; ui.phoneBox.classList.add('hidden');
  buildQueue(); setStrikes(); setMoney(); ui.night.textContent = G.endless ? `ENDLESS ${G.endlessK + 1}` : `NIGHT ${n + 1}`; const prev = n && !G.endless ? NIGHTS[n - 1].rules : [];
  renderRules(rulesFor(n).filter((r) => !prev.includes(r))); ui.note.classList.remove('collapsed'); G.noteAt = 16; ui.hud.classList.remove('hidden'); ui.screen.classList.add('hidden');
  drawRegister('0', 'READY'); setMissing(G.endless ? 4 : n); setWatcher(G.endless ? 3 : n); drawWallClock(0); G.perfect = true; lookTarget.copy(LOOK_UP); camera.position.copy(CAM_POS); endLight.intensity = 0; G.mode = 'play'; sfx.chime();
  say('MANAGER’S NOTE', n === 0 ? 'Rules are on the right. Press Tab to hide or show them.' : 'New rules are highlighted. Read them.', 4);
}
function intro(n) {
  G.mode = 'card'; ui.hud.classList.add('hidden'); const prev = n ? NIGHTS[n - 1].rules : []; const fresh = rulesFor(n).filter((r) => !prev.includes(r));
  const flavor = ['Your first night. Easy, the manager said.', 'Second night. Someone wrote on the back of the note in pencil: “don’t sell the salt”.',
    'Third night. The day shift left you a sticky note: “the regulars know your name. some of them shouldn’t.”', 'Fourth night. The manager’s number isn’t in the phone. It never was.',
    'Last night of the week. The note looks longer than you remember.'][n];
  card(`<div class="kicker">NIGHT ${n + 1} OF 5 · 00:00</div><h2>${['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'][n]}</h2><p>${flavor}</p>
    ${fresh.length ? `<p class="hand">New rules:</p><ul>${fresh.map((r) => `<li>${RULES[r]}</li>`).join('')}</ul>` : ''}
    <button class="big" id="go">START SHIFT</button>`, { go: () => startNight(n) });
}
function card(html, handlers) { ui.hud.classList.add('hidden'); ui.screen.innerHTML = `<div class="card">${html}</div>`; ui.screen.classList.remove('hidden');
  Object.entries(handlers).forEach(([id, fn]) => { const b = document.getElementById(id); if (b) b.onclick = () => { audio(); sfx.click(); fn(); }; }); }
function endNight() {
  G.mode = 'card'; G.total += G.nightMoney; const n = G.night;
  if (!G.perfect) G.weekClean = false;
  if (G.perfect && !G.endless && !SAVE.perfect.includes(n)) { SAVE.perfect.push(n); }
  if (G.endless) { G.endlessK++; SAVE.best = Math.max(SAVE.best, G.endlessK); save();
    card(`<div class="kicker">ENDLESS SHIFT · 06:00</div><h2>Shift ${G.endlessK} survived</h2><p>Sales: <b>₩${G.nightMoney.toLocaleString()}</b> · Strikes: <b>${G.strikes}/3</b> · Best: <b>${SAVE.best}</b></p>
      <p class="hand">The next night is shorter between visitors. It always is.</p><button class="big" id="go">NEXT SHIFT</button><button class="big alt" id="menu">MENU</button>`,
      { go: () => endlessStart(false), menu: title }); return; }
  if (curNight().final) return;
  SAVE.unlocked = Math.max(SAVE.unlocked, n + 1); save();
  card(`<div class="kicker">06:00 · SHIFT OVER</div><h2>Night ${n + 1} survived</h2>
    <p>Sales: <b>₩${G.nightMoney.toLocaleString()}</b> · Rules followed: <b>${G.kept}</b> · Strikes: <b>${G.strikes}/3</b>${G.perfect ? ' · <b class="gold">PERFECT NIGHT</b>' : ''}</p>
    <p class="hand">${['The morning guy didn’t ask how it went. He looked at the floor behind you for a long time.', 'You count the salt. There’s more than yesterday.',
      'On the way home you realise nobody on the street has a shadow at this hour. It’s just the light. Probably.', 'Your phone has a missed call from the store. At 03:33. You were at the store at 03:33.'][n]}</p>
    <button class="big" id="go">NEXT NIGHT</button>`, { go: () => intro(n + 1) });
}
function gameOver(reason) {
  if (G.mode !== 'play') return; G.mode = 'card'; if (G.cust) G.cust.remove(); G.cust = null; ui.phoneBox.classList.add('hidden'); G.weekClean = false;
  if (G.endless) { SAVE.best = Math.max(SAVE.best, G.endlessK); save();
    card(`<div class="kicker">ENDLESS SHIFT · ${clockStr()}</div><h2>Shift over.</h2><p>${reason}</p><p>Shifts survived: <b>${G.endlessK}</b> · Best: <b>${SAVE.best}</b></p>
      <button class="big" id="go">CLOCK IN AGAIN</button><button class="big alt" id="menu">MENU</button>`, { go: () => endlessStart(true), menu: title }); return; }
  card(`<div class="kicker">NIGHT ${G.night + 1} · ${clockStr()}</div><h2>You broke the rules.</h2><p>${reason}</p>
    <p class="hand">The day shift will find the note on the counter. Your name has been crossed out.</p>
    <button class="big" id="go">TRY NIGHT ${G.night + 1} AGAIN</button><button class="big alt" id="menu">MENU</button>`, { go: () => { G.retry = true; intro(G.night); }, menu: title });
}
function endlessStart(fresh) { G.endless = true; if (fresh) { G.endlessK = 0; G.money = 0; } G.endlessDef = endlessNight(G.endlessK); G.night = 4;
  card(`<div class="kicker">ENDLESS SHIFT · NIGHT ${G.endlessK + 1}</div><h2>All seven rules.</h2><p>Visitors come faster every night. Three strikes and the shift is over.</p>
    <button class="big" id="go">START SHIFT</button>`, { go: () => startNight(4) }); }
function newWeek(from = 0) { G.endless = false; G.retry = false; G.money = 0; G.total = 0; G.weekClean = from === 0; intro(from); }
const ENDINGS = ['Clocked Out', 'The Night Shift', 'The Back of the Note'];
function title() {
  G.mode = 'title'; G.endless = false; if (G.cust) G.cust.remove(); G.cust = null; setLights(true); setWatcher(0); setMissing(0); ui.hud.classList.add('hidden');
  const cont = SAVE.unlocked > 0 && SAVE.unlocked < 5;
  const stats = `Endings ${SAVE.endings.length}/3 · Perfect nights ${SAVE.perfect.length}/5${SAVE.week ? ` · Endless best ${SAVE.best}` : ''}`;
  card(`<div class="kicker">24H CONVENIENCE STORE · 00:00–06:00</div><h1>Night Shift<br>Rules</h1>
    <p class="lede">Your first week behind the counter. The pay is fine. The manager left you a list of rules.<br>Follow every one of them.</p>
    <div class="menu">${cont ? `<button class="big" id="cont">CONTINUE · NIGHT ${SAVE.unlocked + 1}</button>` : ''}<button class="big${cont ? ' alt' : ''}" id="start">${SAVE.unlocked ? 'NEW WEEK' : 'CLOCK IN'}</button>
    ${SAVE.week ? '<button class="big alt" id="endless">ENDLESS SHIFT</button>' : ''}</div>
    <div class="links"><button id="how">How to play</button><button id="settings">Settings</button><button id="credits">Credits</button></div>
    <p class="small">${stats}<br>Mouse + keyboard · headphones recommended · about 20 minutes</p>`,
    { cont: () => newWeek(SAVE.unlocked), start: () => newWeek(0), endless: () => endlessStart(true), how: howTo, settings, credits });
}
function howTo() { card(`<div class="kicker">HOW TO PLAY</div><h2>Read the note.</h2><ul>
  <li><b>Click</b> items on the counter to scan them, then <b>SELL</b> (S).</li><li><b>REFUSE</b> (R) a sale, <b>ASK NAME</b> (N), sound the <b>ALARM</b> (A).</li>
  <li><b>LOOK DOWN</b> (Space) at the counter. You can’t do anything else while you look down.</li><li><b>Click</b> the freezer door, the light switch (pillar on your right) and the red phone.</li>
  <li><b>Tab</b> shows or hides the rules. New rules arrive each night.</li><li>Three broken rules and the night is over. Every night saves your progress.</li></ul>
  <p class="hand">Watch the floor. Watch who has a shadow.</p><button class="big" id="back">BACK</button>`, { back: title }); }
function settings() { card(`<div class="kicker">SETTINGS</div><h2>Settings</h2>
  <label class="set">Volume <input type="range" id="vol" min="0" max="1" step="0.05" value="${SAVE.settings.vol}"></label>
  <label class="set">Camera sway <input type="range" id="sway" min="0" max="1.5" step="0.1" value="${SAVE.settings.sway}"></label>
  <label class="set"><input type="checkbox" id="gr" ${SAVE.settings.grain ? 'checked' : ''}> Film grain</label>
  <button class="big" id="back">BACK</button><button class="big alt" id="reset">RESET PROGRESS</button>`, { back: title, reset: () => { SAVE.unlocked = 0; SAVE.week = 0; SAVE.endings = []; SAVE.perfect = []; SAVE.best = 0; save(); title(); } });
  const v = document.getElementById('vol'), w = document.getElementById('sway'), gr = document.getElementById('gr');
  v.oninput = () => { SAVE.settings.vol = +v.value; audio(); applySettings(); save(); }; w.oninput = () => { SAVE.settings.sway = +w.value; save(); };
  gr.onchange = () => { SAVE.settings.grain = gr.checked; applySettings(); save(); }; }
function credits() { card(`<div class="kicker">CREDITS</div><h2>Night Shift Rules</h2><p>Made for OpenGame Game Jam #1 by Brie Lab.</p>
  <p>Built with three.js (MIT). Handwriting font: Caveat (SIL Open Font License). Every sound is synthesized live in the browser. No images or audio files from anywhere else.</p>
  <button class="big" id="back">BACK</button>`, { back: title }); }

// ---------------------------------------------------------------- customers flow
function spawn(traits) {
  const c = new Customer(traits); G.cust = c; doorTarget = 1; sfx.chime();
  if (traits.usual) c.wantsUsual = true;
}
function placeItems(c) {
  const list = []; const n = 1 + ((Math.random() * 3) | 0);
  for (let i = 0; i < n; i++) list.push(ITEMS[(Math.random() * ITEMS.length) | 0]);
  if (c.t.salt) { list.length = Math.random() < 0.5 ? 0 : 1; list.push(SALT, SALT); }
  list.forEach((it, i) => { const m = makeItem(it); m.position.set(-0.5 + i * (1.0 / Math.max(1, list.length - 1 || 1)) * (list.length > 1 ? 1 : 0) + (list.length === 1 ? 0.5 : 0), 1.12, 1.82 + (i % 2) * 0.08);
    m.rotation.y += (Math.random() - 0.5) * 0.5; counter.add(m); c.items.push(m); });
  c.scanned = 0; c.total = 0; drawRegister('0', `${c.items.length} ITEMS`);
}
function arrive(c) {
  c.state = 'counter'; c.timer = 0;
  if (c.t.ghost) { c.arrived = G.t; c.down = 0; showHands(true); say('CUSTOMER?', '…', 6); return; }
  if (c.t.usual) { say('REGULAR', 'Hey. The usual, please.'); return; }
  placeItems(c);
  const late = G.night >= 3 && Math.random() < 0.5;
  say('CUSTOMER', c.t.salt ? SALT_LINES[(Math.random() * SALT_LINES.length) | 0] : late ? LATE_LINES[(Math.random() * LATE_LINES.length) | 0] : LINES[(Math.random() * LINES.length) | 0]);
}
function leave(c, line) { if (c.t.ghost) showHands(false); if (line) say(c.t.ghost ? '' : 'CUSTOMER', line, 2.5); c.state = 'leave'; c.items.forEach((i) => counter.remove(i)); c.items = []; drawRegister('0', 'READY'); }
function scanItem(m) {
  const c = G.cust; if (!c || c.state !== 'counter' || G.look || m.userData.scanned) return;
  m.userData.scanned = true; c.scanned++; c.total += m.userData.item.price; sfx.beep(); m.position.x += 0.9; m.position.z += 0.18; m.rotation.y += 1.2;
  drawRegister('₩' + c.total.toLocaleString(), `${c.scanned}/${c.items.length}`); updateButtons();
}
function act(a) {
  if (G.mode === 'ending' && a === 'look') return endingLook();
  if (G.mode !== 'play') return; const c = G.cust; audio();
  if (a === 'look') {
    G.look = !G.look; lookTarget.copy(G.look ? LOOK_DOWN : LOOK_UP); ui.flash.style.opacity = G.look ? 0.35 : 0;
    if (!G.look && c && c.t.ghost && c.state === 'counter') { strike('You looked up. It was still there.'); scare(); leave(c); }
    if (G.rule0 && G.look) return endingLook();
    updateButtons(); return;
  }
  if (a === 'alarm') {
    sfx.alarm();
    if (c && c.state === 'counter' && c.t.usual === 'fake' && c.asked) { good('Rule 5 kept. The alarm wails. When you look up, no one is there.'); c.g.visible = false; leave(c); return; }
    if (c && c.state === 'counter' && c.t.ghost) { strike('Rule 2: you don’t press anything. You look down.'); scare(); leave(c); return; }
    strike('False alarm. The manager will hear about this.'); if (c && c.state === 'counter') leave(c, 'What the…?!'); return;
  }
  if (!c || c.state !== 'counter') return;
  if (a === 'ask') { if (!c.t.usual || c.asked) return; c.asked = true; sfx.click();
    if (c.t.usual === 'fake') { say('REGULAR', `You know me, ${PLAYER}. You’ve always known me.`, 6); c.head.rotation.z = 0.25; }
    else { const nm = NAMES[(Math.random() * NAMES.length) | 0]; say('REGULAR', `${nm}. Same as always. You’re new, huh?`); placeItems(c); }
    updateButtons(); return; }
  if (a === 'sell') {
    if (c.t.ghost) { strike('Rule 2: that was not a customer.'); scare(); leave(c); return; }
    if (c.t.usual === 'fake') { strike(`Rule 5: it said your name. You sold to it anyway.`); scare(); leave(c); return; }
    if (G.ev.freezer && hasRule(4)) { strike('Rule 4: the freezer was open. Close it before you sell.'); }
    if (c.t.salt && minutes() >= 180 && hasRule(3)) { strike('Rule 3: you sold salt after 3 AM.'); sfx.sting(); }
    else if (c.t.salt && minutes() < 180) good('Before 3 AM. Salt is fine.');
    G.money += c.total; G.nightMoney += c.total; setMoney(); sfx.sell(); drawRegister('₩' + c.total.toLocaleString(), 'THANK YOU'); leave(c, 'Thanks.'); return;
  }
  if (a === 'refuse') {
    if (c.t.ghost) { strike('Rule 2: you spoke to it. Never speak to it.'); scare(); leave(c); return; }
    if (c.t.usual === 'fake') { strike('Rule 5: it said your name. You needed the ALARM.'); scare(); leave(c); return; }
    if (c.t.salt && minutes() >= 180 && hasRule(3)) { good('Rule 3 kept. “Sorry, no salt after three.”'); leave(c, 'You’ll regret that.'); c.angry = true; return; }
    leave(c, 'Seriously? Unbelievable.'); toast('You lost a sale for no reason.', ''); return;
  }
}

// ---------------------------------------------------------------- events
function setLights(on) {
  panelMat.emissiveIntensity = on ? 1.6 : 0.0; sun.intensity = on ? 2.2 : 0.0; hemi.intensity = on ? 0.3 : 0.03; humGain && (humGain.gain.value = on ? 0.035 : 0.0);
  fGlow.material.emissiveIntensity = on ? 0.85 : 0.45; fridgeLight.intensity = on ? 0 : 1.2; swToggle.position.y = on ? 1.38 : 1.32; watcherAtDoor(!on);
}
function startEvent(type, arg) {
  if (type === 'freezer') { G.ev.freezer = { t: 0 }; freezerDoor.target = 1; sfx.creak(); if (hasRule(4)) toast('Something creaked…', ''); }
  if (type === 'lights') { G.ev.lights = { t: 0, chimeAt: 7 + Math.random() * 4, chimes: 0, after: null }; setLights(false); noise(0.4, { vol: 0.3, f: 120, type: 'lowpass' }); }
  if (type === 'phone') { G.ev.phone = { t: 0, kind: arg, answered: false, ringT: 0 }; }
}
function click(kind, obj) {
  audio();
  if (G.mode !== 'play') return;
  if (kind === 'item') return scanItem(obj);
  if (kind === 'freezer') { if (freezerDoor.target > 0.5) { freezerDoor.target = 0; sfx.thud(); if (G.ev.freezer) { G.ev.freezer = null; good('Rule 4 kept. Freezer closed.'); } } return; }
  if (kind === 'switch') { sfx.click(); const L = G.ev.lights; if (!L) { toast('The lights are fine.', ''); return; }
    if (L.chimes < 2) { strike('Rule 6: you touched the switch before the chime rang twice.'); setLights(true); G.ev.lights = null; scare(); return; }
    setLights(true); G.ev.lights = null; good('Rule 6 kept. Lights back on.'); return; }
  if (kind === 'phone') { const P = G.ev.phone; if (!P || P.answered) return; P.answered = true; sfx.click(); ui.phoneBox.classList.remove('hidden');
    ui.phoneLine.textContent = P.kind === 'manager' ? '“Hey, it’s me, the manager. I’m out back, I forgot my keys. Come unlock the back door for me?”'
      : '“Hi, it’s the delivery company. Ramyeon pallet at 7 AM, just leave the back gate like it is. Thanks!”'; }
}
function phoneChoice(c) {
  const P = G.ev.phone; if (!P) return; ui.phoneBox.classList.add('hidden'); G.ev.phone = null; sfx.click();
  if (P.kind === 'manager') { if (c === 'hangup') good('Rule 7 kept. The manager never calls.'); else { strike('Rule 7: you listened to the “manager”.'); say('PHONE', '“Thank you. I’ll come in through the front, then.”', 4); } }
  else if (c === 'hangup') toast('That was just the delivery company.', ''); else good('Delivery noted.');
}

// ---------------------------------------------------------------- ending (night 5)
function triggerRule0() { G.rule0 = true; renderRules(); ui.note.classList.remove('collapsed'); G.noteAt = G.t + 12; sfx.sting(); toast('The note changed.', 'bad'); say('THE NOTE', 'There is a new line at the top. It is in your handwriting.', 6); }
function endingLook() {
  G.mode = 'ending'; G.look = true; lookTarget.copy(LOOK_FEET); camera.position.set(0, 2.05, 3.95); sun.intensity = 0.25; hemi.intensity = 0.12; endLight.intensity = 9; panelMat.emissiveIntensity = 0.3; ui.flash.style.opacity = 0; ui.hud.classList.add('hidden'); sfx.sting();
  setTimeout(() => { card(`<div class="kicker">05:59</div><h2>The floor behind the counter is lit.</h2>
    <p>The counter casts a shadow. The register casts a shadow.<br>You don’t.</p><p class="hand">Every customer who came in without a shadow looked a little like the clerk in the old staff photo.</p>
    <button class="big" id="out">CLOCK OUT</button><button class="big alt" id="stay">STAY ONE MORE NIGHT</button>${G.weekClean && G.perfect ? '<button class="big alt" id="back">TURN THE NOTE OVER</button>' : ''}`, {
      out: () => finale('out'), stay: () => finale('stay'), back: () => finale('back') }); }, 3200);
}
function finale(which) {
  const total = (G.total).toLocaleString(); const idx = which === 'out' ? 0 : which === 'stay' ? 1 : 2;
  if (!SAVE.endings.includes(idx)) SAVE.endings.push(idx); SAVE.week = 1; SAVE.unlocked = 0; save();
  const txt = [`<h2>Clocked Out</h2><p>06:00. The day-shift kid comes in, reads the note, and doesn’t look up when you pass the counter.</p><p>Outside, the sun is up. Behind you, the door chime rings twice.</p>`,
    `<h2>The Night Shift</h2><p>You straighten the note and add a line of your own:</p><p class="hand">“If someone comes in without a shadow, just look down. They’re only tired. They don’t want to be seen.”</p>`,
    `<h2>The Back of the Note</h2><p>You never broke a single rule. So you turn the note over, the way nobody ever does.</p><p class="hand">“${PLAYER}, if you’re reading this, you made it. Do-yun didn’t. Put up a new hiring sign. Somebody has to read the rules to the next one.”</p><p>The handwriting is the manager’s. The signature is yours.</p>`][idx];
  card(`<div class="kicker">THE WEEK IS OVER · ENDING ${idx + 1} OF 3</div>${txt}<p>Week sales: <b>₩${total}</b> · Endings found: <b>${SAVE.endings.length}/3</b></p>
    ${idx < 2 && !SAVE.endings.includes(2) ? '<p class="small">There is a third ending. It needs a week without a single broken rule.</p>' : ''}
    <p class="small">Endless Shift is now open on the title screen.</p><button class="big" id="again">TITLE</button>`, { again: title });
}

// ---------------------------------------------------------------- update loop
let SPEED = Number(new URLSearchParams(location.search).get('speed') || 1);
const clock = new THREE.Clock(); let mouseX = 0, mouseY = 0, idleT = 0;
function update(dt) {
  // door animation
  rainTex.offset.y += dt * 1.6;
  doorOpen += (doorTarget - doorOpen) * Math.min(1, dt * 4); doorL.position.x = -0.6 - doorOpen * 1.1; doorR.position.x = 0.6 + doorOpen * 1.1;
  fridgeDoors.forEach((d) => { d.open += (d.target - d.open) * Math.min(1, dt * 2.2); d.pivot.rotation.y = d.open * 1.25; });
  // camera
  const tgt = lookTarget.clone(); if (G.mode === 'play' || G.mode === 'title' || G.mode === 'card') { const sw = SAVE.settings.sway; tgt.x += mouseX * (G.look ? 0.15 : 0.6) * sw; tgt.y += -mouseY * (G.look ? 0.1 : 0.35) * sw; }
  if (G.mode === 'title' || G.mode === 'card') { idleT += dt; tgt.x += Math.sin(idleT * 0.2) * 0.6; }
  lookCur.lerp(tgt, Math.min(1, dt * 5)); if (G.mode === 'play') camera.position.lerp(G.look ? CAM_LEAN : CAM_POS, Math.min(1, dt * 4)); camera.lookAt(lookCur);
  if (toastT > 0) { toastT -= dt; if (toastT <= 0) ui.toast.className = ''; }
  if (dialogT > 0) { dialogT -= dt; if (dialogT <= 0) ui.dialog.classList.add('hidden'); }
  // flicker
  if (G.mode === 'play' && !G.ev.lights && Math.random() < 0.004) { panelMat.emissiveIntensity = 0.4; setTimeout(() => { if (!G.ev.lights) panelMat.emissiveIntensity = 1.6; }, 60 + Math.random() * 90); }
  if (G.mode !== 'play') { if (G.cust && G.mode === 'ending') {} return; }

  G.t += dt; if (G.noteAt && G.t > G.noteAt) { G.noteAt = 0; ui.note.classList.add('collapsed'); } const m = minutes(); if (m !== G.lastMin) { G.lastMin = m; ui.clock.textContent = clockStr(m); drawWallClock(m); }
  if (watchBase && !G.ev.lights && Math.random() < 0.002) watcher.visible = !watcher.visible || Math.random() < 0.7;
  // scheduled
  for (const q of G.queue) {
    if (q.done || q.at > m) continue;
    if (q.type === 'c') { if (G.cust || G.ev.lights || G.gap > 0 || m > 335) continue; q.done = true; spawn(q.arg); break; }
    if (q.type === 'lights') { if (G.cust || G.ev.lights) continue; q.done = true; startEvent('lights'); continue; }
    if (q.type === 'freezer') { if (G.ev.freezer) continue; q.done = true; startEvent('freezer'); continue; }
    if (q.type === 'phone') { if (G.ev.phone) continue; q.done = true; startEvent('phone', q.arg); continue; }
  }
  if (G.gap > 0) G.gap -= dt;
  // freezer
  if (hands[0].visible) { handT += dt; if (G.look) hands.forEach((h) => { h.position.z = Math.min(1.98, h.position.z + dt * 0.08); }); hands[1].children[1].rotation.z = Math.sin(handT * 9) * 0.15 * (G.look ? 1 : 0); }
  if (passer.visible) { passer.position.x += passerV * dt; passer.position.y = 0.9 + Math.abs(Math.sin(passer.position.x * 4)) * 0.03; if (Math.abs(passer.position.x) > 5.2) passer.visible = false; }
  if (falling) { const f = falling; f.life -= dt; if (f.m.position.y > 0.07) { f.v -= 9.8 * dt; f.m.position.y = Math.max(0.07, f.m.position.y + f.v * dt); f.m.position.x += f.vx * dt; f.m.rotation.z += dt * 6; if (f.m.position.y <= 0.07) { sfx.thud(); } } if (f.life <= 0) { scene.remove(f.m); falling = null; } }
  if (dreadGain) { const c = G.cust, ghost = c && c.t.ghost && c.state !== 'leave';
    const lvl = G.rule0 ? 0.11 : ghost ? (c.state === 'counter' ? 0.13 : 0.07) : G.ev.lights ? 0.08 : G.ev.freezer ? 0.04 : 0.012;
    dreadGain.gain.value += (lvl - dreadGain.gain.value) * Math.min(1, dt * 0.8);
    if (ghost && c.state === 'counter') { breathT -= dt; if (breathT <= 0) { breathT = 3.4; sfx.breath(); }
      if (G.look) { beatT -= dt; if (beatT <= 0) { beatT = Math.max(0.55, 0.95 - (c.down || 0) * 0.08); sfx.heart(0.45); } scratchT -= dt; if (scratchT <= 0) { scratchT = 1.3 + Math.random(); sfx.scratch(); } } }
    else { breathT = 0.8; beatT = 0; } }
  ambientT -= dt; if (ambientT <= 0) { ambientT = 22 + Math.random() * 20; if (!G.ev.lights && !(G.cust && G.cust.t.ghost)) ambientEvent(); }
  if (G.ev.freezer) { G.ev.freezer.t += dt; if (G.ev.freezer.t > 10 && hasRule(4)) { G.ev.freezer = null; strike('Rule 4: the freezer stayed open.'); freezerDoor.target = 0; sfx.thud(); } }
  // lights
  const L = G.ev.lights; if (L) { L.t += dt;
    if (L.chimes === 0 && L.t > L.chimeAt) { L.chimes = 1; sfx.chime(); doorTarget = 0.25; setTimeout(() => (doorTarget = 0), 700); }
    if (L.chimes === 1 && L.t > L.chimeAt + 2.2) { L.chimes = 2; L.after = L.t; sfx.chime(); doorTarget = 0.25; setTimeout(() => (doorTarget = 0), 700); }
    if (L.chimes === 2 && L.t - L.after > 9) { G.ev.lights = null; setLights(true); strike('Rule 6: you left the lights off too long.'); scare(); } }
  // phone
  const P = G.ev.phone; if (P && !P.answered) { P.t += dt; P.ringT -= dt; phLed.material.color.set(Math.sin(G.t * 12) > 0 ? '#ff3b30' : '#330000');
    if (P.ringT <= 0) { sfx.ring(); P.ringT = 2.2; } if (P.t > 13) { G.ev.phone = null; phLed.material.color.set('#330000'); strike('Rule 7: you didn’t answer the phone.'); } }
  else phLed.material.color.set('#330000');
  // customer
  const c = G.cust;
  if (c) {
    if (c.state === 'enter') { if (c.g.position.z > -8.6) doorTarget = 0; if (c.walkTo(c.path[0], dt)) { c.path.shift(); if (c.path.length === 1) { c.state = 'browse'; c.wait = 1.2 + Math.random() * 1.6; } } }
    else if (c.state === 'browse') { if (c.path.length === 1 && c.wait > 0) { c.idle(dt); c.face(new THREE.Vector3(-1.4, 0, c.g.position.z), dt); c.wait -= dt; } else if (c.walkTo(c.path[0], dt)) { arrive(c); } }
    else if (c.state === 'counter') {
      c.idle(dt); c.face(CAM_POS, dt); c.timer += dt;
      if (c.t.ghost) {
        c.head.rotation.z += (0.32 - c.head.rotation.z) * dt * 0.4;
        if (G.look) { c.down += dt; if (c.down > 4) { good('Rule 2 kept. It left.'); leave(c); } }
        else if (G.t - c.arrived > 6.5) { strike('Rule 2: you looked at it for too long.'); scare(); leave(c); }
      } else {
        if (G.look && c.timer > 2 && !c.huh) { c.huh = true; say('CUSTOMER', 'Hello? Are you… okay?'); }
        if ((G.look && c.timer > 8) || c.timer > 28) { leave(c, 'Forget it.'); toast('The customer gave up.', ''); }
      }
    } else if (c.state === 'leave') {
      c.head.scale.setScalar(1);
      if (c.g.position.z < -8.3) doorTarget = 1;
      if (c.walkTo(DOOR_IN, dt)) { c.remove(); G.cust = null; G.gap = 1.5 + Math.random() * 2; doorTarget = 0; if (!c.t.ghost) sfx.chime(); }
    }
  }
  updateButtons();
  // night end
  const pending = G.queue.some((q) => !q.done && (q.type !== 'c' || m <= 335));
  if (curNight().final && m >= 330 && !G.cust && !G.rule0 && !G.ev.lights) { triggerRule0(); }
  if (m >= 360 && !G.cust && !G.ev.lights && !G.ev.phone) {
    if (curNight().final) { if (!G.rule0) triggerRule0(); G.t = NIGHT_LEN; return; }
    if (!pending || m >= 360) endNight();
  }
}

// ---------------------------------------------------------------- input
const ray = new THREE.Raycaster(); const ndc = new THREE.Vector2();
canvas.addEventListener('pointermove', (e) => { mouseX = (e.clientX / innerWidth) * 2 - 1; mouseY = (e.clientY / innerHeight) * 2 - 1;
  ndc.set(mouseX, -mouseY); ray.setFromCamera(ndc, camera); const hit = ray.intersectObjects(scene.children, true).find((h) => h.object.userData.click);
  canvas.style.cursor = hit && G.mode === 'play' ? 'pointer' : 'default'; });
canvas.addEventListener('pointerdown', (e) => { ndc.set((e.clientX / innerWidth) * 2 - 1, -(e.clientY / innerHeight) * 2 + 1); ray.setFromCamera(ndc, camera);
  const hit = ray.intersectObjects(scene.children, true).find((h) => h.object.userData.click); if (hit) click(hit.object.userData.click, hit.object); });
document.querySelectorAll('#actions button').forEach((b) => b.addEventListener('click', () => act(b.dataset.act)));
document.querySelectorAll('#phoneBox button').forEach((b) => b.addEventListener('click', () => phoneChoice(b.dataset.act)));
$('#noteToggle').addEventListener('click', () => { G.noteAt = 0; ui.note.classList.toggle('collapsed'); });
addEventListener('keydown', (e) => {
  if (e.repeat) return; const k = e.key.toLowerCase();
  if (k === 'tab') { e.preventDefault(); G.noteAt = 0; ui.note.classList.toggle('collapsed'); return; }
  if (k === ' ') { e.preventDefault(); act('look'); return; }
  if (k === 's' && !ui.sell.disabled) act('sell'); if (k === 'r' && !ui.refuse.disabled) act('refuse'); if (k === 'a') act('alarm');
  if (k === 'n' && !ui.ask.classList.contains('hidden')) act('ask');
});
{ const gc = document.createElement('canvas'); gc.width = gc.height = 256; const gg = gc.getContext('2d'); const id = gg.createImageData(256, 256);
  for (let i = 0; i < id.data.length; i += 4) { const v = Math.random() * 255; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 255; } gg.putImageData(id, 0, 0);
  document.getElementById('grain').style.backgroundImage = `url(${gc.toDataURL()})`; }
title(); applySettings();
function resize() { const w = innerWidth, h = innerHeight; renderer.setSize(w, h, false); camera.aspect = w / h; camera.fov = w / h < 1.4 ? 68 : 58; camera.updateProjectionMatrix(); }
addEventListener('resize', resize); resize();
drawRegister('0', 'CLOSED');
window.__game = { getAudio: () => ({ AC, master }), G, act, click, startNight, intro, title, endlessStart, SAVE, setSpeed: (v) => { SPEED = v; } };
renderer.setAnimationLoop(() => { const dt = Math.min(0.05, clock.getDelta()) * SPEED; update(dt); renderer.render(scene, camera); });
