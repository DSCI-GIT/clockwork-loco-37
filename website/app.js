// The four views (film, parts, run, track), the camera, the labels and the controls.
const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), $ = id => document.getElementById(id), esc = s => String(s).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';');
const byId = Object.fromEntries(PARTS.map(p => [p.id, p])), owner = {}; PARTS.forEach(p => p.m.forEach(m => owner[m] = p));

function startApp() {
  const T = THREE, stage = $('stage'), canvas = $('view'), small = Math.min(innerWidth, innerHeight) < 600, calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: true }); renderer.outputEncoding = T.sRGBEncoding; renderer.toneMapping = T.ACESFilmicToneMapping; renderer.toneMappingExposure = .8; renderer.shadowMap.enabled = true; renderer.shadowMap.type = T.PCFSoftShadowMap;
  const S = buildScene(MODEL, small), N = S.nodes, all = Object.keys(N), camera = new T.PerspectiveCamera(30, 1, 5, 4000), pm = new T.PMREMGenerator(renderer); S.scene.environment = pm.fromScene(S.env, .03).texture; S.onload = () => wake();
  let awake = 0; const wake = (ms = 1500) => { awake = Math.max(awake, performance.now() + ms); };

  // ================================================================ film: the whole picture as a function of the time on the slider
  const starts = []; let total = 0; STEPS.forEach(s => { starts.push(total); total += s.d; });
  const seg0 = (u, a, b) => seg(u, a, b), ease = (u, a, b) => smooth(seg(u, a, b));
  const track3 = [0, 1, 2].map(i => ['ballast' + i, 'sleepers' + i, 'rails' + i]), KEYS = [0, 1, 2, 3].map(i => 'jkey' + i), PLUGS = [0, 1, 2, 3].map(i => 'plug' + i), DOWELS = [0, 1, 2, 3].map(i => 'dowel' + i), TRACK = [...track3.flat(), ...KEYS, ...PLUGS, ...DOWELS];
  const locoIds = all.filter(k => !TRACK.includes(k)), BODY = PARTS.filter(p => p.g === 'body').flatMap(p => p.m), MAIN = ['Main_arbor', 'Great_wheel_60T', 'Spring_backing_disc', 'Ratchet_wheel_12T', 'Click', 'Click_spring', 'Click_spring_rivet', 'Mainspring', 'Mainspring_outer_hook'];
  const G = {}, base = () => Object.assign(G, { fold: [1, 1, 1, 1], boil: 1, lever: 1, g: 0, n: 0, w: 0, x: 0, lift: 0 });
  const reset = () => { base(); for (const k of all) { const t = N[k].to; t.x = t.y = t.z = t.a = t.h = 0; } };
  const list = v => Array.isArray(v) ? v : [v], alpha = (ids, a) => list(ids).forEach(k => N[k].to.a = a), glow = (ids, h) => list(ids).forEach(k => N[k].to.h = Math.max(N[k].to.h, h));
  const move = (ids, v, k = 1) => list(ids).forEach(i => { const t = N[i].to; t.x += v[0] * k; t.y += v[1] * k; t.z += v[2] * k; });
  const fly = (ids, u, a, b, v) => { alpha(ids, seg0(u, a, a + .09)); move(ids, v, 1 - ease(u, a, b)); };      // fade in away from home, then travel home
  const apart = k => APART[k] || (owner[k] ? owner[k].ex : [0, 0, 0]);
  function spread(gap, keyZ) { move(track3[0].concat(DOWELS.slice(0, 2)), [-gap, 0, 0]); move(track3[2].concat(DOWELS.slice(2)), [gap, 0, 0]); PLUGS.forEach((k, i) => move(k, [i < 2 ? -gap : gap, 0, -keyZ])); KEYS.forEach((k, i) => move(k, [(i < 2 ? -gap : gap) / 2, 0, -keyZ])); }
  const RUN = 430, RIDE = [-150, 185], ramp = w => { const a = .16, b = .9, f = w < a ? w * w / 2 / a : w < b ? w - a / 2 : b - a / 2 + (w - b) - (w - b) * (w - b) / 2 / (1 - b); return f / (1 - a / 2 - (1 - b) / 2); };      // ease in, steady, ease out
  function film(t) {
    reset(); const U = STEPS.map((s, i) => clamp((t - starts[i]) / s.d, 0, 1)); let i = STEPS.length - 1; while (i > 0 && t < starts[i]) i--;
    if (i === 0) {      // finished engine lifts off the track, comes apart and fades
      const u = U[0], e = ease(u, .3, .82), a = 1 - seg0(u, .84, .99); locoIds.forEach(k => { alpha(k, a); move(k, apart(k), e); }); alpha(TRACK, 1 - seg0(u, .2, .4)); G.lift = 44 * ease(u, .1, .5); move(TRACK, [0, 0, -30], ease(u, .15, .45)); return i;
    }
    let u; G.lift = 44; G.lever = 0;
    u = U[1]; alpha(['Frame', 'Frame_rear_bright_tab', 'Spring_anchor_flap'], seg0(u, 0, .08)); G.fold = [ease(U[7], .03, .5), ease(u, .3, .6), ease(u, .6, .9), ease(U[7], .5, .72)];
    // shafts are put together beside the frame, lowered level with their holes, then pushed in
    const shaft = (ids, u, y, z, a, b, c) => { move(ids, [0, 0, z], 1 - ease(u, a, b)); move(ids, [0, y, 0], 1 - ease(u, b - .03, c)); };
    u = U[2]; fly('Rear_axle', u, 0, .1, [0, 0, 8]); fly('Axle_wheel_40T', u, .1, .34, [0, -26, 0]); fly('Axle_wheel_hub', u, .16, .4, [0, 26, 0]); fly('Axle_brass_pinion_8L', u, .24, .48, [0, 30, 0]); shaft(['Rear_axle', 'Axle_wheel_40T', 'Axle_wheel_hub', 'Axle_brass_pinion_8L'], u, 46, 32, .52, .72, .97);
    u = U[3]; fly('Governor_arbor', u, 0, .1, [0, 0, 8]); fly('Governor_pinion_6L', u, .08, .34, [0, -24, 0]); fly('Governor_drum', u, .16, .42, [0, 24, 0]); shaft(['Governor_arbor', 'Governor_pinion_6L', 'Governor_drum'], u, 40, 28, .48, .7, .97);
    u = U[4]; fly('Intermediate_arbor', u, 0, .1, [0, 0, 8]); fly('Intermediate_wheel_46T', u, .08, .34, [0, -26, 0]); fly('Intermediate_pinion_6L', u, .16, .42, [0, 26, 0]); shaft(['Intermediate_arbor', 'Intermediate_wheel_46T', 'Intermediate_pinion_6L'], u, 42, 32, .48, .7, .97);
    u = U[5]; fly('Main_arbor', u, 0, .1, [0, 0, 8]); fly('Spring_backing_disc', u, .1, .28, [0, -22, 0]); fly('Great_wheel_60T', u, .2, .42, [0, -28, 0]); fly('Ratchet_wheel_12T', u, .42, .62, [0, -24, 0]); fly(['Click', 'Click_spring', 'Click_spring_rivet'], u, .62, .84, [0, -20, 0]);
    u = U[6]; fly(['Mainspring', 'Mainspring_outer_hook'], u, .02, .38, [0, 40, 0]); shaft(MAIN, u, 46, 34, .44, .68, .97);
    u = U[7]; fly('Winding_square', u, .74, .97, [0, 26, 0]);
    u = U[8]; fly('Front_axle', u, 0, .36, [0, 52, 0]);[['Wheel_front_left', .34, 1], ['Wheel_front_right', .42, -1], ['Wheel_rear_left', .54, 1], ['Wheel_rear_right', .62, -1]].forEach(([k, a, s]) => fly(k, u, a, a + .34, [0, 38 * s, 0]));
    u = U[9]; fly(['Brake_shoe', 'Brake_arm'], u, .02, .4, [0, 0, 34]); fly('Start_stop_lever', u, .32, .74, [0, 38, 0]); G.lever = ease(u, .8, .95);
    const up = 62 * (1 - ease(U[15], .08, .68)); u = U[10]; fly('Footplate', u, 0, .32, [0, 0, 26]); fly('Coupling_tongue', u, .3, .62, [-22, 0, -14]); fly('Coupling_rivet_top', u, .58, .85, [0, 0, 18]); fly('Coupling_rivet_under', u, .62, .88, [0, 0, -14]);
    u = U[11]; fly('Boiler', u, 0, .02, [0, 0, 0]); move('Boiler', [0, 0, 34], 1 - ease(u, .6, .88)); G.boil = ease(u, .14, .58); fly(['Boiler_tab_front', 'Boiler_tab_left', 'Split_tab'], u, .8, .97, [0, 0, 3]);
    u = U[12]; fly(['Smokebox_front', 'Smokebox_front_rim'], u, 0, .42, [38, 0, 0]); fly('Smokebox_top_tab', u, .4, .6, [8, 0, 10]); fly(['Chimney', 'Chimney_seam'], u, .5, .9, [0, 0, 36]);
    u = U[13]; fly('Cab_front', u, 0, .32, [-34, 0, 0]); fly(['Boiler_tab_cab_L', 'Boiler_tab_cab_R', 'Boiler_tab_cab_top'], u, .32, .46, [-5, 0, 0]); fly('Cab_side_left', u, .46, .78, [0, 36, 0]); fly('Cab_side_right', u, .58, .92, [0, -36, 0]);
    u = U[14]; fly('Cab_roof', u, 0, .46, [0, 0, 36]);['1L', '2L', '1R', '2R'].forEach((k, j) => fly('Roof_tab_' + k, u, .48 + j * .07, .7 + j * .07, [0, k[1] === 'L' ? 14 : -14, 0]));
    move(BODY, [0, 0, up]); u = U[15]; fly(['Frame_tab_1', 'Frame_tab_2'], u, .7, .94, [0, -14, 0]);
    u = U[16]; fly('Winding_key', u, .04, .6, [0, 40, 0]);
    // winding, half a turn of the wrist at a time
    u = U[17]; const tw = 6 * seg0(u, .22, .97), half = Math.floor(tw), wound = (half + smooth(seg(tw - half, 0, .72))) / 2; G.w = G.n = wound;
    const clear = ease(U[17], .02, .16) * (1 - ease(U[18], .93, 1)); const see = k => 1 - clear * (1 - k); if (clear > 0) { BODY.forEach(k => N[k].to.a = see(.1)); alpha(['Frame', 'Frame_rear_bright_tab', 'Frame_tab_1', 'Frame_tab_2'], see(.22)); alpha(['Wheel_front_left', 'Wheel_rear_left', 'Wheel_front_right', 'Wheel_rear_right'], see(.24)); alpha(['Brake_arm', 'Spring_anchor_flap'], see(.5)); }
    u = U[18]; if (u > 0) { G.lever = 1 - ease(u, .03, .08) + ease(u, .92, .97); G.g = RUN * ramp(seg0(u, .08, .95));[['Great_wheel_60T', .16], [['Intermediate_pinion_6L', 'Intermediate_wheel_46T'], .34], [['Axle_brass_pinion_8L', 'Axle_wheel_40T', 'Axle_wheel_hub'], .52], [['Governor_pinion_6L', 'Governor_drum'], .7]].forEach(([k, a]) => glow(k, seg0(u, a, a + .04) * (1 - seg0(u, a + .13, a + .19)) * .8)); }
    if (t >= starts[19]) {
      u = U[19]; const v = U[20], a = seg0(u, 0, .1); alpha(TRACK, a); G.lift = 44 + 52 * ease(u, 0, .3); spread(74 * (1 - ease(u, .2, .9)), 0); alpha([...KEYS, ...PLUGS], seg0(v, .04, .14)); KEYS.forEach((k, j) => move(k, [0, 0, -30], 1 - ease(v, .12 + j * .1, .42 + j * .1))); PLUGS.forEach((k, j) => move(k, [0, 0, -30], 1 - ease(v, .4 + j * .08, .7 + j * .08)));
      u = U[21]; G.x = RIDE[0] * ease(u, 0, .5); G.lift = Math.min(G.lift, 96 * (1 - ease(u, .3, .9)));
      u = U[22]; const d = (RIDE[1] - RIDE[0]) * ramp(seg0(u, .06, .94)); G.x += d; G.g += d; if (u > 0) G.lever = 1 - ease(u, .02, .06) + ease(u, .93, .97);
    }
    G.n = G.w - G.g / MM_PER_TURN; return i;
  }

  // ================================================================ state of the page
  const st = { tab: 'build', t: 0, playing: false, speed: 1, apart: .0, sel: null, filter: 'all', pulse: -1, see: true, sep: 0, look: 'above', step: -1 };
  const R = { g: 0, n: 2, w: 2, lever: 1, x: -150, v: 0, on: 'stand', turn: 0, hop: -1, speed: 45 };
  let soft = 0, free = false; const jump = (s = .9) => { soft = s; wake(s * 1000 + 800); };
  const cam = { c: [0, 0, 44, 350, 48, 17], goal: [0, 0, 44, 350, 48, 17] };
  const DIR = { footplate: [0, 0, 1], tongue: [-1, 0, -.6], boiler: [0, 0, 1], btabs: [0, 0, -1], chimney: [0, 0, 1], smokebox: [1, 0, 0], cabfront: [-1, 0, 0], cabtabs: [-1, 0, 0], cabL: [0, 1, 0], cabR: [0, -1, 0], roof: [0, 0, 1], rtabs: [0, 1, 0], wheels: [0, 1, 0], ftabs: [0, -1, 0], shoe: [0, 0, 1], barm: [0, 0, 1], frame: [0, 0, 0], flap: [0, 1, 0], disc: [0, -1, 0], rails: [0, 0, 1], sleepers: [0, 0, 1], ballast: [0, 0, 0], jkeys: [0, 0, -1], plugs: [0, 0, -1], dowels: [0, 0, 1], great: [0, -1, 0], ratchet: [0, -1, 0], click: [0, -1, 0], clickspring: [0, -1, 0], iwheel: [0, -1, 0], awheel: [0, -1, 0], gpinion: [0, -1, 0] };
  const LOOK = { key: [62, 16], square: [62, 16], btabs: [60, -32], jkeys: [62, -34], plugs: [62, -34], tongue: [150, -14], cabtabs: [150, 14], cabfront: [140, 16], cabR: [-60, 16], roof: [126, 26], rtabs: [118, 12], smokebox: [18, 12], ftabs: [-70, 22], flap: [40, -28], wheels: [50, 10], rails: [40, 18], sleepers: [50, 34], ballast: [56, 24], dowels: [50, 22], footplate: [56, 32], frame: [58, 34], shoe: [205, 38], barm: [150, 38], lever: [112, 14], gdrum: [205, 40] };

  function partsView() {
    reset(); const e = st.apart, sel = st.sel && byId[st.sel], onTrack = sel ? sel.g === 'track' : st.filter === 'track'; G.lift = onTrack ? 60 : 24 + 40 * e;
    for (const k of locoIds) { alpha(k, onTrack ? 0 : 1); move(k, apart(k), e); }
    if (onTrack) { alpha(TRACK, 1); spread(46 * e, 34 * e); move(TRACK, [0, 0, 40 * e + 8]); for (const p of PARTS) if (p.g === 'track' && !['jkeys', 'plugs', 'dowels', 'ballast'].includes(p.id)) move(p.m, p.ex, e); }
    if (sel) {
      for (const k of onTrack ? TRACK : locoIds) { const p = owner[k]; alpha(k, p === sel ? 1 : sel.with.includes(p.id) ? .66 : p.id === 'spring' || p.g !== sel.g ? .05 : .13); } glow(sel.m, Math.max(N[sel.m[0]].size.x, N[sel.m[0]].size.z) < 13 ? .8 : .26);
      if (st.pulse >= 0) { const q = 1 - ease(st.pulse, .22, .85), d = DIR[sel.id] || [0, 1, 0]; for (const k of sel.m) { const f = /right|R$/.test(k) && sel.m.length > 1 ? -1 : 1; move(k, [d[0] * 34, d[1] * 34 * f, d[2] * 34], q); }
        if (sel.id === 'frame') G.fold = [1 - ease(st.pulse, 0, .12) + ease(st.pulse, .5, .75), 1, 1, 1 - ease(st.pulse, 0, .12) + ease(st.pulse, .75, .92)]; if (sel.id === 'boiler') { G.boil = 1 - ease(st.pulse, 0, .1) + ease(st.pulse, .16, .55); } }
      const c = new T.Vector3(), one = N[sel.m[0]]; let r = 0; const several = sel.m.length > 1 && !['clickspring', 'awheel', 'spring', 'chimney', 'smokebox', 'frame', 'tongue'].includes(sel.id) && sel.g !== 'track' ? sel.m : [sel.m[sel.g === 'track' && sel.m.length === 3 ? 1 : 0]];
      several.forEach(k => { const q = N[k]; c.add(new T.Vector3(q.pivot[0] + q.centre.x + apart(k)[0] * e, q.pivot[1] + q.centre.y + apart(k)[1] * e, q.pivot[2] + q.centre.z + apart(k)[2] * e)); r = Math.max(r, q.size.x, q.size.y, q.size.z); }); c.multiplyScalar(1 / several.length);
      const look = LOOK[sel.id] || (sel.ex[1] < 0 ? [-58, 18] : [60, 18]); cam.goal = [c.x, c.y, c.z + (onTrack ? 8 : AXLE_Z + G.lift), clamp(r * 5.2, 72, 420) + (several.length > 1 ? 60 : 0), ...look];
    } else {
      if (st.filter !== 'all' && !onTrack) for (const k of locoIds) if (owner[k].g !== st.filter) alpha(k, .07);
      cam.goal = onTrack ? [0, 0, 16 + 30 * e, 640 + 160 * e, 62, 26 - 40 * e] : [2 - 4 * e, 0, 62 + 80 * e, 320 + 275 * e, 54, 16];
    }
  }
  function runView(dt) {
    reset(); const track = R.on === 'track';
    if (R.turn > 0) { const s = Math.min(R.turn, dt * 1.15); R.turn -= s; R.n += s; R.w += s; } const go = !R.lever && R.n > 0 && R.hop < 0, want = go ? R.speed : 0; R.v += (want - R.v) * (1 - Math.exp(-dt * (R.lever ? 14 : 3))); if (Math.abs(R.v) < .05 && !want) R.v = 0;
    let d = R.v * dt; if (d / MM_PER_TURN > R.n) { d = R.n * MM_PER_TURN; R.v = 0; } R.g += d; R.n = Math.max(0, R.n - d / MM_PER_TURN); if (track) R.x += d;
    if (track && R.x > 190 && R.hop < 0) { R.hop = 0; R.v = 0; } let lift = 0, x = R.x; if (R.hop >= 0) { R.hop += dt / 1.7; const h = clamp(R.hop, 0, 1); x = 190 + (-170 - 190) * ease(h, .15, .85); lift = 46 * Math.sin(Math.PI * smooth(h)); if (h >= 1) { R.hop = -1; R.x = -170; x = -170; lift = 0; } }
    alpha(locoIds, 1); if (track) { alpha(TRACK, 1); G.x = x; G.lift = lift; } else { G.lift = 44; G.x = 0; } G.g = R.g; G.n = R.n; G.w = R.w; G.lever = R.lever;
    if (st.see) { alpha(BODY, .1); alpha(['Frame', 'Frame_rear_bright_tab', 'Frame_tab_1', 'Frame_tab_2'], .22); alpha(['Spring_anchor_flap', 'Brake_arm'], .5); alpha(['Wheel_front_left', 'Wheel_rear_left', 'Wheel_front_right', 'Wheel_rear_right'], .24); } if (R.hot) glow(R.hot, .8);
    cam.goal = track ? [x * .86, 0, 42, 390, 62, 15] : [-3, 0, 84, 240, 62, 15]; return R.v > 0 || R.turn > 0 || R.hop >= 0 || (go && R.v < R.speed);
  }
  function trackView() {
    reset(); const e = st.sep; alpha(locoIds, st.look === 'below' ? 0 : 1); alpha(TRACK, 1); G.lift = 62 * smooth(seg(e, 0, .35)); G.x = st.look === 'wheel' ? 0 : -86; spread(72 * smooth(seg(e, .3, 1)), 30 * smooth(seg(e, 0, .45))); move(TRACK, [0, 0, 34], smooth(seg(e, 0, .4))); G.lift += 34 * smooth(seg(e, 0, .4));
    cam.goal = st.look === 'below' ? [0, 0, 4 + 14 * e, 640 + 150 * e, 66, -34] : st.look === 'wheel' ? [15, 14, 25 + 34 * e, 100 + 260 * e, 30, 7] : [0, 0, 26 + 40 * e, 650 + 170 * e, 62, 24];
  }

  // ================================================================ camera and pointer
  const target = new T.Vector3(), toWorld = v => new T.Vector3(v[0], v[2], -v[1]); let W = 1, H = 1;
  function placeCamera() {
    const [x, y, z, d, az, el] = cam.c, a = az * Math.PI / 180, b = el * Math.PI / 180, k = d * Math.max(1, 1.42 / (W / H)), p = [x + k * Math.cos(b) * Math.cos(a), y + k * Math.cos(b) * Math.sin(a), z + k * Math.sin(b)];
    target.copy(toWorld([x, y, z])); camera.position.copy(toWorld(p)); camera.lookAt(target); camera.near = Math.max(2, k * .08); camera.far = k + 1600; camera.updateProjectionMatrix();
    const s = clamp(k * .42, 80, 330); S.key.target.position.copy(target); S.key.position.copy(target).add(new T.Vector3(190, 430, -300)); const sc = S.key.shadow.camera; if (Math.abs(sc.right - s) > 2) { sc.left = sc.bottom = -s; sc.right = sc.top = s; sc.near = 100; sc.far = 1100; sc.updateProjectionMatrix(); } S.key.target.updateMatrixWorld();
  }
  function size() { const r = stage.getBoundingClientRect(); W = Math.max(1, r.width); H = Math.max(1, r.height); renderer.setPixelRatio(Math.min(devicePixelRatio || 1, small ? 1.6 : 2)); renderer.setSize(W, H, false); camera.aspect = W / H; $('lines').setAttribute('viewBox', `0 0 ${W} ${H}`); wake(); }
  const sizer = new ResizeObserver(size); sizer.observe(stage); size();
  const setFree = v => { free = v; $('recentre').hidden = !v; };
  const pts = new Map(); let moved = 0, pinch = 0, mid = null, last = null;
  const pan = (dx, dy) => { const k = cam.c[3] * Math.max(1, 1.42 / (W / H)) * .536 / H, a = cam.c[4] * Math.PI / 180, b = cam.c[5] * Math.PI / 180; cam.c[0] += k * (dx * Math.sin(a) + dy * Math.sin(b) * -Math.cos(a) * -1 * -1); cam.c[1] += k * (-dx * Math.cos(a) - dy * Math.sin(b) * Math.sin(a)); cam.c[2] += k * dy * Math.cos(b); };
  canvas.addEventListener('pointerdown', e => { canvas.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; pinch = 0; mid = null; hideTip(); wake(); });
  canvas.addEventListener('pointermove', e => {
    if (!pts.has(e.pointerId)) { if (e.pointerType === 'mouse') hover(e); return; } const p = pts.get(e.pointerId), dx = e.clientX - p[0], dy = e.clientY - p[1]; pts.set(e.pointerId, [e.clientX, e.clientY]); moved += Math.abs(dx) + Math.abs(dy); if (moved < 5) return; setFree(true); wake();
    if (pts.size === 1) { if (e.shiftKey || e.buttons & 6) pan(dx, dy); else { cam.c[4] -= dx * .4; cam.c[5] = clamp(cam.c[5] + dy * .35, -80, 88); } }
    else { const [a, b] = [...pts.values()], q = Math.hypot(a[0] - b[0], a[1] - b[1]), m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; if (pinch) { cam.c[3] = clamp(cam.c[3] * pinch / q, 45, 1400); pan(m[0] - mid[0], m[1] - mid[1]); } pinch = q; mid = m; }
  });
  const up = e => { if (pts.delete(e.pointerId) && moved < 5 && e.type === 'pointerup') tap(e); pinch = 0; mid = null; }; canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up); canvas.addEventListener('contextmenu', e => e.preventDefault());
  canvas.addEventListener('wheel', e => { e.preventDefault(); setFree(true); cam.c[3] = clamp(cam.c[3] * Math.exp(clamp(e.deltaY, -120, 120) * .0014), 45, 1400); wake(); }, { passive: false });
  const ray = new T.Raycaster(); function pick(e) { const r = canvas.getBoundingClientRect(); ray.setFromCamera({ x: (e.clientX - r.left) / W * 2 - 1, y: 1 - (e.clientY - r.top) / H * 2 }, camera); const hit = ray.intersectObjects(all.filter(k => N[k].node.visible && N[k].cur.a > .3).map(k => N[k].mesh), false)[0]; return hit && owner[hit.object.userData.id]; }
  const tip = $('tip'); let tipAt = 0; function hideTip() { tip.hidden = true; canvas.style.cursor = 'grab'; }
  function showTip(p, e, pinned) { const r = stage.getBoundingClientRect(); tip.innerHTML = `<b>${esc(p.name)}</b>${pinned ? `<button type="button" data-part="${p.id}">About this part</button>` : ''}`; tip.hidden = false; tip.classList.toggle('pinned', !!pinned); const w = tip.offsetWidth, x = clamp(e.clientX - r.left + 14, 8, W - w - 8), y = clamp(e.clientY - r.top + 16, 8, H - tip.offsetHeight - 8); tip.style.transform = `translate(${x}px,${y}px)`; canvas.style.cursor = 'pointer'; }
  function hover(e) { const n = performance.now(); if (n - tipAt < 70 || tip.classList.contains('pinned') && !tip.hidden) return; tipAt = n; const p = pick(e); p ? showTip(p, e) : hideTip(); }
  canvas.addEventListener('pointerleave', () => { if (!tip.classList.contains('pinned')) hideTip(); });
  function tap(e) { const p = pick(e); if (!p) { hideTip(); if (st.tab === 'parts' && st.sel) select(null); return; } if (st.tab === 'parts') { hideTip(); select(p.id); } else { play(false); showTip(p, e, true); } }

  // ================================================================ labels drawn beside the parts
  const ANCHOR = { Frame: [-4, -6.7, 9], Boiler: [12, 0, 49.9], Cab_roof: [-46, 0, 58.4], Footplate: [30, 14, 19.8], Smokebox_front: [47.3, 0, 33], rails1: [86, 15.3, 15.6], Wheel_front_left: [0, 12.3, 13.6], Cab_side_left: [-44, 19.2, 30], Cab_front: [-27.6, 10, 50], Start_stop_lever: [-2.6, 23.5, -9], Mainspring: [0, 5.2, 10.6], Great_wheel_60T: [0, -1.1, 12.8], Intermediate_wheel_46T: [-6, -3.5, 7.2], Axle_wheel_40T: [-5, -5.2, -6.5], jkey0: [0, 0, 0], Coupling_tongue: [-66, 0, 8] };
  const tags = {}; const v3 = new T.Vector3();
  function labels(want, dt) {
    const glide = 1 - Math.exp(-dt * 14);
    const lines = $('lines'), seen = {}, placed = []; for (const [k, words] of want) {
      const q = N[k], a = ANCHOR[k]; if (!q || q.cur.a < .3) continue; if (a) q.node.localToWorld(v3.set(a[0], a[1], a[2])); else q.spin.localToWorld(v3.copy(q.centre)); v3.project(camera); if (v3.z > 1) continue; const x = (v3.x + 1) / 2 * W, y = (1 - v3.y) / 2 * H; if (x < -20 || x > W + 20 || y < -20 || y > H + 20) continue;
      let t = tags[k]; if (!t) { const el = document.createElement('div'); el.className = 'tag'; $('tags').append(el); const g = document.createElementNS('http://www.w3.org/2000/svg', 'g'); g.innerHTML = '<line></line><circle r="4"></circle>'; lines.append(g); t = tags[k] = { el, g }; } if (t.words !== words) { t.words = words; t.el.textContent = words; t.w = t.el.offsetWidth; t.h = t.el.offsetHeight; }
      seen[k] = 1; const left = x < W * .5, room = Math.min(90, W * .13); placed.push({ t, x, y, left, lx: W < 560 ? (left ? 8 : W - t.w - 8) : clamp(left ? x - room - t.w : x + room, 10, W - t.w - 10), ly: clamp(y - H * .13 - t.h / 2, 10, H - t.h - 10) });
    }
    placed.sort((a, b) => a.ly - b.ly); placed.forEach((p, i) => { for (let again = true, n = 0; again && n < 8; n++) { again = false; for (let j = 0; j < i; j++) { const q = placed[j]; if (p.lx < q.lx + q.t.w + 8 && q.lx < p.lx + p.t.w + 8 && p.ly < q.ly + q.t.h + 7.9 && q.ly < p.ly + p.t.h + 7.9) { p.ly = q.ly + q.t.h + 8; again = true; } } } });
    for (const p of placed) { const t = p.t; if (t.x === undefined || t.off) { t.x = p.lx; t.y = p.ly; } t.x += (p.lx - t.x) * glide; t.y += (p.ly - t.y) * glide; t.off = false; t.el.style.transform = `translate(${t.x.toFixed(1)}px,${t.y.toFixed(1)}px)`; t.el.style.opacity = 1; t.g.style.opacity = 1; const [l, c] = t.g.children, ex = clamp(p.x, t.x, t.x + t.w), ey = p.y > t.y + t.h ? t.y + t.h : p.y < t.y ? t.y : t.y + t.h / 2; l.setAttribute('x1', ex); l.setAttribute('y1', ey); l.setAttribute('x2', p.x); l.setAttribute('y2', p.y); c.setAttribute('cx', p.x); c.setAttribute('cy', p.y); }
    for (const k in tags) if (!seen[k]) { tags[k].el.style.opacity = 0; tags[k].g.style.opacity = 0; tags[k].off = true; }
  }

  // ================================================================ every frame
  const show = { fold: [1, 1, 1, 1], boil: 1, lever: 1, x: 0, lift: 0 }; let before = performance.now();
  function frame(now) { requestAnimationFrame(frame); step(now); }
  function step(now) {
    const real = Math.max(0, now - before) / 1000, dt = Math.min(.3, real); before = now; let busy = st.playing || soft > 0 || pts.size > 0, want = [], i = 0;
    if (!busy && now > awake && st.pulse < 0 && !(st.tab === 'run' && (R.v || R.turn > 0 || R.hop >= 0 || (!R.lever && R.n > 0)))) return;
    if (st.tab === 'build') {
      if (st.playing) { st.t = Math.min(total, st.t + Math.min(1.5, real) * st.speed); if (st.t >= total) play(false); $('time').value = st.t; } i = film(st.t); if (i !== st.step) { st.step = i; drawStep(); } const s = STEPS[i], u = clamp((st.t - starts[i]) / s.d, 0, 1), view = (q, u) => typeof q.cam === 'function' ? q.cam(u, G.x) : q.cam, here = view(s, u);
      if (i > 0) { const from = view(STEPS[i - 1], 1), k = ease(u, 0, Math.min(.5, 2 / s.d)); cam.goal = here.map((v, j) => { let a = from[j]; if (j === 4) a = v + ((a - v + 540) % 360 + 360) % 360 - 180; return a + (v - a) * k; }); } else cam.goal = here;
      want = (s.tag || []).filter(q => u >= q[2] && u <= q[3]);
    } else if (st.tab === 'parts') { if (st.pulse >= 0) { st.pulse += dt / 2.7; if (st.pulse >= 1) st.pulse = -1; wake(700); } partsView(); if (st.sel) want = [[byId[st.sel].m[0].replace('0', st.sel === 'rails' || st.sel === 'sleepers' || st.sel === 'ballast' ? '1' : '0'), byId[st.sel].name]]; }
    else if (st.tab === 'run') { if (runView(dt)) wake(400); want = st.see ? [['Mainspring', 'Mainspring'], ['Great_wheel_60T', '60 teeth'], ['Intermediate_wheel_46T', '46 teeth'], ['Axle_wheel_40T', '40 teeth'], ['Governor_drum', 'Governor']] : [['Winding_key', 'Key'], ['Start_stop_lever', 'Lever']]; readout(); }
    else { trackView(); want = st.look === 'wheel' ? (st.sep < .05 ? [['Wheel_front_left', 'Flange'], ['rails1', 'Rail']] : []) : [['jkey0', 'Joiner key'], ['dowel2', st.sep > .5 ? 'Alignment pin' : ''], ['plug1', 'End plug']].filter(q => q[1] && (st.sep > .15 || st.look === 'below')); }
    const direct = st.tab === 'build' && soft <= 0, k = direct ? 1 : 1 - Math.exp(-dt * 7), kc = direct ? 1 : 1 - Math.exp(-dt * 4.5); soft = Math.max(0, soft - dt);
    for (const id of all) { const c = N[id].cur, t = N[id].to; c.x += (t.x - c.x) * k; c.y += (t.y - c.y) * k; c.z += (t.z - c.z) * k; c.a += (t.a - c.a) * k; c.h += (t.h - c.h) * k; }
    const kr = st.tab === 'run' && R.on === 'track' && soft <= 0 ? 1 : k; show.x += (G.x - show.x) * kr; show.lift += (G.lift - show.lift) * kr; show.boil += (G.boil - show.boil) * k; show.lever += (G.lever - show.lever) * k; show.fold = show.fold.map((v, j) => v + (G.fold[j] - v) * k);
    if (Math.abs(show.boil - G.boil) < .001) show.boil = G.boil; show.fold = show.fold.map((v, j) => Math.abs(v - G.fold[j]) < .001 ? G.fold[j] : v);
    if (!free) cam.c = cam.c.map((v, j) => { let g = cam.goal[j]; if (j === 4) g = v + ((g - v + 540) % 360 + 360) % 360 - 180; return v + (g - v) * kc; }); else if (st.tab === 'run' && R.on === 'track' || st.tab === 'build' && st.step === STEPS.length - 1) { cam.c[0] += cam.goal[0] - (cam.follow ?? cam.goal[0]); } cam.follow = cam.goal[0];
    S.turn(G.g, G.n, G.w, show.lever); S.apply(show); S.scene.updateMatrixWorld(); placeCamera(); renderer.render(S.scene, camera); labels(want, dt);
  }

  // ================================================================ controls
  const chip = p => `<button type="button" class="chip" data-part="${p.id}">${esc(p.name)}</button>`;
  function play(v) { if (v === st.playing) return; if (v && st.t >= total - .01) { st.t = 0; jump(); } st.playing = v; $('play').innerHTML = v ? ICON.pause + '<span>Pause</span>' : ICON.play + '<span>' + (st.t >= total - .01 ? 'Play again' : 'Play') + '</span>'; if (v) { setFree(false); hideTip(); } wake(); }
  function seek(t, s) { st.t = clamp(t, 0, total); $('time').value = st.t; if (s) jump(s); setFree(false); hideTip(); wake(); }
  const ICON = { play: '<svg viewBox="0 0 24 24"><path d="M7 4.5v15l12-7.5z"/></svg>', pause: '<svg viewBox="0 0 24 24"><path d="M6 5h4.5v14H6zM13.5 5H18v14h-4.5z"/></svg>' };
  function drawStep() {
    const s = STEPS[st.step]; $('b-ch').textContent = s.ch < 0 ? 'Ready to start' : CHAPTERS[s.ch]; $('b-title').textContent = s.title; $('b-text').textContent = s.text; $('b-parts').innerHTML = s.parts.map(k => chip(byId[k])).join(''); $('b-parts-h').hidden = !s.parts.length;
    document.querySelectorAll('#steps button').forEach((b, i) => { b.toggleAttribute('aria-current', i === st.step); b.classList.toggle('done', i < st.step); }); document.querySelectorAll('#chapters button').forEach((b, i) => b.toggleAttribute('aria-current', i === s.ch)); $('time').setAttribute('aria-valuetext', s.title);
  }
  $('time').max = total; $('time').step = .01;
  $('steps').innerHTML = STEPS.map((s, i) => `${i && s.ch !== STEPS[i - 1].ch ? `<li class="head">${CHAPTERS[s.ch]}</li>` : ''}<li><button type="button" data-step="${i}">${esc(s.title)}</button></li>`).join('');
  $('chapters').innerHTML = CHAPTERS.map((c, i) => { const d = STEPS.filter(s => s.ch === i).reduce((a, s) => a + s.d, 0); return `<button type="button" data-ch="${i}" style="flex-grow:${d}">${c}</button>`; }).join(''); $('chapters').style.paddingLeft = (STEPS[0].d / total * 100) + '%';
  $('play').onclick = () => play(!st.playing); $('time').oninput = e => { play(false); st.t = +e.target.value; setFree(false); hideTip(); wake(); };
  $('prev').onclick = () => { const i = st.step; seek(starts[st.t - starts[i] > 1 ? i : Math.max(0, i - 1)] + .001, .8); }; $('next').onclick = () => seek(st.step < STEPS.length - 1 ? starts[st.step + 1] + .001 : total, .8); $('speed').onchange = e => { st.speed = +e.target.value; };
  $('steps').onclick = e => { const b = e.target.closest('[data-step]'); if (b) { seek(starts[+b.dataset.step] + .001, .8); play(true); } }; $('chapters').onclick = e => { const b = e.target.closest('[data-ch]'); if (b) { seek(starts[STEPS.findIndex(s => s.ch === +b.dataset.ch)] + .001, .8); play(true); } };
  $('recentre').onclick = () => { setFree(false); jump(); };

  function select(id, quiet) {
    st.sel = id; st.pulse = id && !quiet && !calm ? 0 : -1; setFree(false); jump(); const p = id && byId[id]; $('p-list').hidden = !!p; $('p-one').hidden = !p; if (!p) { drawList(); return; }
    const q = N[p.m[0]].size, mm = [q.x, q.y, q.z].sort((a, b) => b - a).map(v => v < 10 ? v.toFixed(1) : Math.round(v)).join(' × ');
    $('p-name').textContent = p.name; $('p-group').textContent = GROUPS[p.g]; $('p-text').textContent = p.text; $('p-fit').textContent = p.fit; $('p-size').textContent = mm + ' mm' + (p.m.length > 1 && /\(\d/.test(p.name) ? ' each' : ''); $('p-sure').textContent = SURE[p.sure]; $('p-with').innerHTML = p.with.map(k => chip(byId[k])).join(''); $('panel').scrollTop = 0;
  }
  function drawList() {
    const f = $('find').value.trim().toLowerCase(), hit = PARTS.filter(p => (st.filter === 'all' || p.g === st.filter) && (!f || (p.name + ' ' + p.text).toLowerCase().includes(f))); $('p-count').textContent = hit.length ? '' : 'No part matches that. Try “gear” or “tab”.';
    $('p-items').innerHTML = Object.keys(GROUPS).map(g => { const l = hit.filter(p => p.g === g); return l.length ? `<h3>${GROUPS[g]}</h3><ul>${l.map(p => `<li><button type="button" data-part="${p.id}">${esc(p.name)}</button></li>`).join('')}</ul>` : ''; }).join('');
  }
  $('find').oninput = drawList; $('filters').innerHTML = [['all', 'All parts'], ...Object.entries(GROUPS)].map(([k, v]) => `<button type="button" class="chip" data-filter="${k}" aria-pressed="${k === 'all'}">${v}</button>`).join('');
  $('filters').onclick = e => { const b = e.target.closest('[data-filter]'); if (!b) return; st.filter = b.dataset.filter; document.querySelectorAll('#filters button').forEach(x => x.setAttribute('aria-pressed', x === b)); setFree(false); jump(); drawList(); };
  $('apart').oninput = e => { st.apart = e.target.value / 100; setFree(false); wake(); }; $('back').onclick = () => select(null); $('again').onclick = () => { st.pulse = 0; jump(.3); }; const order = PARTS.map(p => p.id); $('p-prev').onclick = () => select(order[(order.indexOf(st.sel) + order.length - 1) % order.length]); $('p-next').onclick = () => select(order[(order.indexOf(st.sel) + 1) % order.length]);
  document.addEventListener('click', e => { const b = e.target.closest('[data-part]'); if (b) { hideTip(); if (st.tab !== 'parts') go('parts'); select(b.dataset.part); } });

  const TRAIN = [['Great wheel', '60 teeth', 1, ['Great_wheel_60T']], ['Middle shaft', '6 and 46 teeth', 10, ['Intermediate_pinion_6L', 'Intermediate_wheel_46T', 'Intermediate_arbor']], ['Rear axle and wheels', '8 and 40 teeth', 57.5, ['Axle_brass_pinion_8L', 'Axle_wheel_40T', 'Axle_wheel_hub', 'Rear_axle']], ['Governor', '6 teeth', 383.3, ['Governor_pinion_6L', 'Governor_drum', 'Governor_arbor']]];
  $('train').innerHTML = TRAIN.map((t, i) => `<li><button type="button" data-train="${i}"><b>${t[2] === 1 ? '1' : t[2] === 57.5 ? '57½' : Math.round(t[2])}</b><span>${t[0]}<small>${t[1]}</small></span></button></li>`).join('');
  const hot = e => { const b = e.target.closest('[data-train]'); R.hot = b ? TRAIN[+b.dataset.train][3] : null; if (b && !st.see) { st.see = true; $('see').setAttribute('aria-pressed', true); } wake(900); }; ['pointerover', 'focusin', 'click'].forEach(n => $('train').addEventListener(n, hot));['pointerleave', 'focusout'].forEach(n => $('train').addEventListener(n, () => { R.hot = null; wake(900); }));
  function readout() { $('r-turns').textContent = R.n.toFixed(1); $('r-left').textContent = (R.n * MM_PER_TURN / 1000).toFixed(1) + ' m'; $('r-wheel').textContent = Math.floor(R.g * RATIO.axle / 2 / Math.PI); $('gauge').style.width = (R.n / S.spring.max * 100) + '%'; $('wind').disabled = R.n + R.turn > S.spring.max - .5; const s = R.hop >= 0 ? 'End of the track. Lifting it back to the start.' : R.turn > 0 ? 'Winding. The click slips over the ratchet.' : R.n <= 0 ? 'The spring has run down. Wind the key.' : R.lever ? 'The brake is on. Release the lever to start.' : R.on === 'track' ? 'Driving along the track.' : 'Running off the track, with the wheels in the air.'; if ($('r-say').textContent !== s) $('r-say').textContent = s; const l = R.lever ? 'Release the brake' : 'Put the brake on'; if ($('lever').textContent !== l) $('lever').textContent = l; }
  $('wind').onclick = () => { if (R.n + R.turn <= S.spring.max - .5) R.turn += .5; wake(); }; $('lever').onclick = () => { R.lever = R.lever ? 0 : 1; wake(); }; $('see').onclick = e => { st.see = !st.see; e.currentTarget.setAttribute('aria-pressed', st.see); jump(.8); }; $('rate').oninput = e => { R.speed = +e.target.value; wake(); };
  $('where').onclick = e => { const b = e.target.closest('[data-on]'); if (!b) return; R.on = b.dataset.on; R.x = -150; R.hop = -1; document.querySelectorAll('#where button').forEach(x => x.setAttribute('aria-pressed', x === b)); setFree(false); jump(); };
  $('sep').oninput = e => { st.sep = e.target.value / 100; setFree(false); wake(); }; $('looks').onclick = e => { const b = e.target.closest('[data-look]'); if (!b) return; st.look = b.dataset.look; document.querySelectorAll('#looks button').forEach(x => x.setAttribute('aria-pressed', x === b)); setFree(false); jump(); };

  const TABS = ['build', 'parts', 'run', 'track'];
  function go(tab, first) {
    if (!TABS.includes(tab)) tab = 'build'; if (tab === st.tab && !first) return; play(false); st.tab = tab; hideTip(); setFree(false); jump(first ? .01 : 1.1); TABS.forEach(t => { $('tab-' + t).setAttribute('aria-selected', t === tab); $('tab-' + t).tabIndex = t === tab ? 0 : -1; $('bar-' + t).hidden = $('say-' + t).hidden = t !== tab; }); $('panel').scrollTop = 0; $('panel').setAttribute('aria-labelledby', 'tab-' + tab);
    if (tab === 'parts') { if (first) select(null); else if (!st.sel) drawList(); } if (location.hash.slice(1) !== tab && !(first && tab === 'build')) try { history.replaceState(null, '', '#' + tab); } catch { }
  }
  document.querySelector('nav').onclick = e => { const b = e.target.closest('[role=tab]'); if (b) { if (b.id === 'tab-parts') { st.sel = null; $('p-list').hidden = false; $('p-one').hidden = true; } go(b.id.slice(4)); } };
  document.querySelector('nav').onkeydown = e => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (d) { const t = TABS[(TABS.indexOf(st.tab) + d + 4) % 4]; go(t); $('tab-' + t).focus(); } };
  addEventListener('hashchange', () => go(location.hash.slice(1)));
  addEventListener('keydown', e => { if (/^(INPUT|SELECT|TEXTAREA|BUTTON|SUMMARY)$/.test(e.target.tagName) || e.ctrlKey || e.metaKey || e.altKey) return; if (e.key === 'Escape' && st.sel) select(null); if (st.tab !== 'build') return; if (e.key === ' ') { e.preventDefault(); play(!st.playing); } else if (e.key === 'ArrowRight') $('next').click(); else if (e.key === 'ArrowLeft') $('prev').click(); });

  const keep = () => ({ tab: st.tab, t: st.t, apart: st.apart, sel: st.sel, sep: st.sep, look: st.look, find: $('find').value, n: R.n, w: R.w, g: R.g, on: R.on, speed: R.speed }), boot = d => {
    d = d && d.tab ? d : {}; if (d.tab) { st.t = clamp(+d.t || 0, 0, total); $('time').value = st.t; st.apart = +d.apart || 0; $('apart').value = st.apart * 100; st.sep = +d.sep || 0; $('sep').value = st.sep * 100; $('find').value = d.find || ''; R.n = +d.n || 0; R.w = +d.w || 0; R.g = +d.g || 0; R.speed = +d.speed || 45; $('rate').value = R.speed; }
    st.playing = true; play(false); drawList(); go(d.tab || location.hash.slice(1) || 'build', true); if (d.sel && byId[d.sel] && st.tab === 'parts') select(d.sel, true); drawSection(); $('load').hidden = true; document.body.classList.add('ready'); wake(3000); requestAnimationFrame(frame);
  };
  try { self.claude?.hot?.snapshot?.(keep); } catch { } if (self.claude?.hot?.ready) self.claude.hot.ready(boot); else boot(self.claude?.hot?.data);
  self.LOCO = { st, R, S, G, N, cam, camera, seek, go, select, film, starts, total, show, renderer, wake, get free() { return free; }, draw(t) { st.t = t; soft = 0; free = false; wake(50); step(performance.now()); } };
}

// ------------------------------------------------------------------ cross-section of the wheels on the rails, drawn to scale
function drawSection() {
  const K = 6.6, cx = 178, X = y => (cx + y * K).toFixed(1), Zz = z => (334 - z * K).toFixed(1), poly = (p, c) => `<path class="${c}" d="M${p.map(q => X(q[0]) + ' ' + Zz(q[1])).join('L')}Z"/>`, A = 26.15;
  const prof = [[8.3, 11.8], [13.9, 11.8], [14.35, 11.92], [14.6, 12.25], [14.6, 12.55], [14.3, 12.9], [12, 13.05], [11.2, 13.22], [10.75, 13.42], [10.55, 13.75], [10.55, 17.35], [10.35, 17.6], [9.75, 17.6], [9.6, 17.45], [9.35, 13.6], [8.95, 13.05], [2, 12.95], [2.2, 16.6], [.95, 16.6], [.95, 11.2], [2, 11.4], [2.2, 11.85]];
  const wheel = (s, k) => poly(prof.map(([r, y]) => [s * y, A + k * r]), 'w'), rail = s => poly([[-2.1, 9.4], [-2.1, 9.85], [-1, 10.45], [-.65, 10.9], [-.65, 13.6], [-1.3, 14.25], [-1.3, 15.3], [-1, 15.6], [1, 15.6], [1.3, 15.3], [1.3, 14.25], [.65, 13.6], [.65, 10.9], [1, 10.45], [2.1, 9.85], [2.1, 9.4]].map(([a, z]) => [s * 15.3 + a, z]), 'r');
  const dim = (a, b, z, words, from) => `<path class="d" d="M${X(a)} ${Zz(from)}V${Zz(z) * 1 - 4}M${X(b)} ${Zz(from)}V${Zz(z) * 1 - 4}M${X(a)} ${Zz(z)}H${X(b)}"/><text x="${cx}" y="${Zz(z) * 1 - 6}">${words}</text>`;
  document.getElementById('section').innerHTML = `<path class="g" d="M${X(-25)} ${Zz(0)}V${Zz(7.2)}L${X(-22)} ${Zz(7.7)}L${X(-19)} ${Zz(7)}L${X(-10)} ${Zz(7.5)}L${X(0)} ${Zz(7)}L${X(9)} ${Zz(7.6)}L${X(18)} ${Zz(7)}L${X(25)} ${Zz(7.4)}V${Zz(0)}Z"/><path class="t" d="M${X(-25)} ${Zz(4.6)}H${X(25)}V${Zz(8.9)}H${X(-25)}Z"/>${rail(1)}${rail(-1)}${[1, -1].map(s => wheel(s, 1) + wheel(s, -1)).join('')}<path class="r" d="M${X(-15.3)} ${Zz(A - .95)}H${X(15.3)}V${Zz(A + .95)}H${X(-15.3)}Z"/>` +
    dim(-17.6, 17.6, 46, 'Outside the wheels 35.2', 37) + dim(-11.8, 11.8, 32.4, 'Inside 23.6', 28.4) + dim(-14, 14, 18.4, 'Between the rails 28.0', 15.7);
}
