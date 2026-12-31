// Turns the exported meshes into a jointed 3D model: materials, folding tin, the mainspring and the gear train.
// Everything inside `world` uses the Blender axes: x forwards, y to the key side, z up, in mm.

const RT = 10.55, AXLE_Z = 26.15, LM = 520 / 3;                      // wheel radius on the rail, axle height above the table, one track piece
const RATIO = { axle: 1 / RT, middle: -8 / 46 / RT, great: 8 / 46 * 6 / 60 / RT, governor: -40 / 6 / RT };   // radians for each mm rolled
const MM_PER_TURN = 2 * Math.PI / RATIO.great;                         // 3811 mm of travel for one turn of the key
const LEVER = [-25, 0, 15], GREAT = [4.85, 0, 13.7];

function buildScene(MODEL, small) {
  const T = THREE, scene = new T.Scene(), world = new T.Group(); world.rotation.x = -Math.PI / 2; scene.add(world);
  const loco = new T.Group(), track = new T.Group(); world.add(loco, track);
  const nodes = {}, time = { value: 0 };

  // ---------------------------------------------------------------- materials: painted tin, worn metal, wood and stone, all with 3D noise
  const lin = c => new T.Color(c[0] / 255, c[1] / 255, c[2] / 255).convertSRGBToLinear();
  const tin = (base, rough, rust, dust, map) => ({ k: 0, a: base || [255, 255, 255], b: [120, 110, 100], p: [.16, map ? .03 : .10, rust, dust], r: [rough - .05, rough + .1], m: 0, map });
  const metal = (a, rough, dirt, b, s) => ({ k: 1, a, b, p: [s, dirt, 0, 0], r: [rough - .06, rough + .22], m: 1 });
  const KIND = {
    boiler: tin(0, .33, .84, .08, 'boiler'), cabL: tin(0, .33, .86, 0, 'cabL'), cabR: tin(0, .33, .86, 0, 'cabR'), cabF: tin(0, .4, .86, 0, 'cabF'),
    black: tin([30, 30, 33], .38, .8, .06), foot: tin([32, 31, 33], .46, .7, .6), roof: tin([50, 46, 44], .5, .68, .3), dark: tin([24, 23, 25], .5, .8, .3),
    frame: metal([112, 103, 93], .42, .75, [46, 38, 33], .5), steel: metal([172, 167, 160], .3, .5, [70, 60, 50], .8), dsteel: metal([136, 129, 120], .34, .55, [62, 54, 47], .9),
    brass: metal([224, 176, 88], .28, .35, [122, 86, 44], .8), spring: metal([186, 156, 108], .26, .4, [92, 72, 50], .5), rusty: metal([116, 84, 66], .55, .8, [92, 54, 36], .7),
    lead: metal([128, 124, 117], .45, .65, [66, 58, 50], .6), keylead: metal([98, 102, 108], .4, .4, [54, 54, 57], .5), rail: metal([132, 126, 118], .34, .7, [84, 60, 45], .7),
    wood: { k: 2, a: [92, 66, 47], b: [52, 37, 28], p: [1.1, 1, 0, 0], r: [.8, .95], m: 0 }, gravel: { k: 3, a: [98, 94, 89], b: [146, 140, 131], p: [.62, 1, 0, 0], r: [.85, .95], m: 0 },
    key3d: { k: 4, a: [206, 62, 38], b: [206, 62, 38], p: [1, 0, 0, 0], r: [.5, .55], m: 0 }, pin: { k: 4, a: [236, 236, 232], b: [236, 236, 232], p: [1, 0, 0, 0], r: [.4, .45], m: 0 }
  };
  const textures = {};
  function texture(n) {
    if (textures[n]) return textures[n];
    const t = textures[n] = new T.Texture(); t.encoding = T.sRGBEncoding; t.anisotropy = 8; const im = new Image();
    im.onload = () => { const s = Math.min(1, (small ? 1200 : 2048) / Math.max(im.width, im.height)), c = document.createElement('canvas'); c.width = Math.round(im.width * s); c.height = Math.round(im.height * s); const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(im, 0, 0, c.width, c.height); t.image = c; t.needsUpdate = true; api.onload && api.onload(); };
    im.src = MODEL.art[n]; return t;
  }
  const HEAD = `varying vec3 vO; varying float vUp; uniform vec3 uA,uB,uGlow; uniform vec4 uP; uniform vec2 uR; uniform float uHi;
    float h3(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
    float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
    float fb(vec3 p){float s=0.,a=.5;for(int i=0;i<4;i++){s+=a*n3(p);p=p*2.03+7.1;a*=.55;}return s/.9;}
    float gR,gM;`;
  const COLOR = [
    `vec3 c=diffuseColor.rgb*uA;float n1=fb(vO*uP.x+3.),n2=fb(vO*1.1);c=mix(c,uB,smoothstep(.4,.75,n2)*uP.y);float ru=smoothstep(uP.z,uP.z+.08,n1)*smoothstep(.4,.56,n2)*.8;c=mix(c,vec3(.174,.054,.019),ru);c=mix(c,vec3(.231,.174,.098),smoothstep(.55,.98,vUp)*smoothstep(.34,.66,fb(vO*.5))*uP.w);gR=mix(uR.x,uR.y,smoothstep(.3,.7,n2))+ru*.35;gM=0.;diffuseColor.rgb=c;`,
    `float n=fb(vO*uP.x+11.),k=smoothstep(.42,.72,n)*uP.y;diffuseColor.rgb=mix(uA,uB,k);gR=mix(uR.x,uR.y,smoothstep(.3,.75,n));gM=1.-k*.6;`,
    `float n=fb(vec3(vO.x*1.1,vO.y*.13,vO.z)+5.),q=fb(vec3(vO.x*4.,vO.y*.3,vO.z*4.));diffuseColor.rgb=mix(uA,uB,smoothstep(.34,.66,n))*(.72+.5*q);gR=uR.x;gM=0.;`,
    `vec2 g=vO.xy*uP.x+vec2(vO.z*.22),gi=floor(g),gf=fract(g);float bd=9.;vec3 id=vec3(0.);for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){vec2 o=vec2(x,y);vec3 s=vec3(gi+o,1.);vec2 j=vec2(h3(s),h3(s+31.));vec2 r=o+j-gf;float d=dot(r,r);if(d<bd){bd=d;id=vec3(h3(s+7.),h3(s+17.),h3(s+27.));}}vec3 c=mix(uA,uB,id.x);c=mix(c,vec3(.24,.185,.13),step(.76,id.y)*.7);c=mix(c,vec3(.09,.088,.09),step(.88,id.z)*.65);diffuseColor.rgb=c*(.78+.4*fb(vO*3.));gR=.9;gM=0.;`,
    `diffuseColor.rgb=uA;gR=uR.x;gM=0.;`];
  function material(kind) {
    const K = KIND[kind], m = new T.MeshStandardMaterial({ side: T.DoubleSide, flatShading: kind === 'gravel', envMapIntensity: K.m ? 1.15 : .9 }); if (K.map) m.map = texture(K.map);
    const u = m.userData.u = { uA: { value: K.map ? new T.Color(1, 1, 1) : lin(K.a) }, uB: { value: lin(K.b) }, uP: { value: new T.Vector4(...K.p) }, uR: { value: new T.Vector2(...K.r) }, uHi: { value: 0 }, uGlow: { value: lin([255, 66, 38]) } };
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, u);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vO; varying float vUp;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvO=position; vUp=(modelMatrix*vec4(normal,0.)).y;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + HEAD).replace('#include <map_fragment>', '#include <map_fragment>\n{' + COLOR[K.k] + 'diffuseColor.rgb=mix(diffuseColor.rgb,uGlow*.62,uHi);gM*=1.-uHi*.85;}').replace('#include <roughnessmap_fragment>', 'float roughnessFactor=clamp(gR,.08,1.);').replace('#include <metalnessmap_fragment>', 'float metalnessFactor=gM;')
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          float rim=1.-abs(dot(normal,normalize(vViewPosition))); totalEmissiveRadiance+=uGlow*uHi*(.05+.35*rim*rim);
          diffuseColor.a*=mix(.25+1.7*rim*rim,1.,smoothstep(.45,1.,opacity));`);
    };
    m.customProgramCacheKey = () => 'k' + K.k + (K.map ? 'm' : '') + (kind === 'gravel' ? 'f' : ''); return m;
  }

  // ---------------------------------------------------------------- meshes
  const geos = {};
  function geometry(name) {
    if (geos[name]) return geos[name];
    const m = MODEL.meshes[name], buf = m.buf; let o = m.o; const g = new T.BufferGeometry(), q = new Uint16Array(buf, o, m.v * 3), p = new Float32Array(m.v * 3); o += m.v * 6;
    for (let i = 0; i < p.length; i++) p[i] = m.lo[i % 3] + q[i] / 65535 * m.sz[i % 3];
    g.setAttribute('position', new T.BufferAttribute(p, 3));
    if (m.flat) g.setAttribute('normal', new T.BufferAttribute(new Float32Array(m.v * 3), 3));
    else { const n = new Int8Array(buf, o, m.v * 3), f = new Float32Array(m.v * 3); for (let i = 0; i < f.length; i++) f[i] = n[i] / 127; g.setAttribute('normal', new T.BufferAttribute(f, 3)); o += m.v * 3; }
    if (m.uv) { o += o % 2; g.setAttribute('uv', new T.BufferAttribute(new Uint16Array(buf.slice(o, o + m.v * 4)), 2, true)); o += m.v * 4; }
    o += (4 - o % 4) % 4; g.setIndex(new T.BufferAttribute(m.w ? new Uint32Array(buf, o, m.i) : new Uint16Array(buf, o, m.i), 1));
    m.g.forEach((r, i) => g.addGroup(r[0], r[1], i)); g.computeBoundingBox(); g.computeBoundingSphere(); g.userData.kinds = m.g.map(r => r[2]); return geos[name] = g;
  }
  // one node per piece: `node` carries its place (and offsets), `spin` turns about the part's own centre
  function add(id, geo, kinds, parent, pivot, axle, base) {
    const node = new T.Group(), spin = new T.Group(), mats = kinds.map(material), mesh = new T.Mesh(geo, mats.length > 1 ? mats : mats[0]);
    node.position.set(...pivot); parent.add(node); node.add(spin); spin.add(mesh); if (base) mesh.quaternion.copy(base); mesh.castShadow = mesh.receiveShadow = true; mesh.userData.id = id;
    const c = geo.boundingBox.getCenter(new T.Vector3()), size = geo.boundingBox.getSize(new T.Vector3()); if (base) c.applyQuaternion(base);
    return nodes[id] = { id, node, spin, mesh, mats, pivot, axle, centre: c, size, cur: { x: 0, y: 0, z: 0, a: 0, h: 0 }, to: { x: 0, y: 0, z: 0, a: 0, h: 0 }, shown: -1 };
  }
  const AXLES = { Great_wheel_60T: 'great', Spring_backing_disc: 'great', Click: 'great', Click_spring: 'great', Click_spring_rivet: 'great', Main_arbor: 'arbor', Winding_square: 'arbor', Winding_key: 'arbor', Ratchet_wheel_12T: 'arbor',
    Intermediate_pinion_6L: 'middle', Intermediate_wheel_46T: 'middle', Intermediate_arbor: 'middle', Axle_brass_pinion_8L: 'axle', Axle_wheel_40T: 'axle', Axle_wheel_hub: 'axle', Rear_axle: 'axle', Front_axle: 'axle',
    Wheel_front_left: 'axle', Governor_pinion_6L: 'governor', Governor_arbor: 'governor', Governor_drum: 'governor', Start_stop_lever: 'lever', Brake_arm: 'shoe', Brake_shoe: 'shoe' };
  const TRACK = ['Track_module_ballast', 'Track_module_sleepers', 'Track_module_rails', 'Joiner_key', 'End_plug'];
  for (const n in MODEL.meshes) if (!TRACK.includes(n)) add(n, geometry(n), geometry(n).userData.kinds, loco, MODEL.meshes[n].p, AXLES[n]);
  const Y = new T.Vector3(0, 1, 0), Z = new T.Vector3(0, 0, 1), rot = (ax, d) => new T.Quaternion().setFromAxisAngle(ax, d * Math.PI / 180), wheel = geometry('Wheel_front_left');
  for (const [id, x, ph, flip] of [['Wheel_front_right', 17.4, 27, 1], ['Wheel_rear_left', -17.4, 16, 0], ['Wheel_rear_right', -17.4, 3, 1]]) { const q = rot(Y, ph); if (flip) q.multiply(rot(Z, 180)); q.multiply(rot(Y, -9)); add(id, wheel, ['lead'], loco, [x, 0, 0], 'axle', q); }
  // the click swings on its own rivet
  const click = nodes.Click, ca = 205 * Math.PI / 180, piv = new T.Vector3(7.3 * Math.cos(ca), 0, 7.3 * Math.sin(ca)), swing = new T.Group(); swing.position.copy(piv); click.mesh.position.sub(piv); click.spin.add(swing); swing.add(click.mesh);
  const tip = new T.Vector3(3.9 * Math.cos(ca + .62), 0, 3.9 * Math.sin(ca + .62)), arm = tip.clone().sub(piv), clickSign = Math.sign(tip.x * arm.z - tip.z * arm.x);      // turning this way lifts the tip off the ratchet
  // track: three pieces, two joints, four end pockets
  for (let i = 0; i < 3; i++) [['ballast', 'Track_module_ballast'], ['sleepers', 'Track_module_sleepers'], ['rails', 'Track_module_rails']].forEach(([a, b]) => { nodes[a + i] || add(a + i, geometry(b), geometry(b).userData.kinds, track, [-260 + i * LM, 0, 0]); });
  const pin = new T.CylinderGeometry(.875, .875, 16, 20); pin.rotateZ(Math.PI / 2); pin.computeBoundingBox();
  [[-1, 1], [-1, -1], [1, 1], [1, -1]].forEach(([j, s], i) => { add('jkey' + i, geometry('Joiner_key'), ['key3d'], track, [j * LM / 2, s * 21, .1]); add('dowel' + i, pin, ['pin'], track, [j * LM / 2, s * 7, 4.2]); add('plug' + i, geometry('End_plug'), ['key3d'], track, [j * 260, s * 21, .1], null, j < 0 ? rot(Z, 180) : null); });

  // ---------------------------------------------------------------- tin that folds: every point rides on one straight stretch between bend lines
  function folder(node, path, thick, A, B, fixed, bendOf) {
    const g = node.mesh.geometry = node.mesh.geometry.clone(), P = g.attributes.position, N = g.attributes.normal, n = P.count, p0 = P.array.slice(), n0 = N.array.slice(), S = path.length - 1, seg = new Uint16Array(n), la = new Float32Array(n), lb = new Float32Array(n), len = [], h0 = [], px = [], py = [], h = [];
    for (let i = 0; i < S; i++) { const dx = path[i + 1][0] - path[i][0], dy = path[i + 1][1] - path[i][1]; len.push(Math.hypot(dx, dy)); h0.push(Math.atan2(dy, dx)); }
    const turn = i => { let d = h0[i] - h0[i - 1]; return d - 2 * Math.PI * Math.round(d / 2 / Math.PI); };
    for (let k = 0; k < n; k++) { const x = p0[3 * k + A], y = p0[3 * k + B]; let best = 1e9; for (let i = 0; i < S; i++) { const c = Math.cos(h0[i]), s = Math.sin(h0[i]), a = (x - path[i][0]) * c + (y - path[i][1]) * s, b = -(x - path[i][0]) * s + (y - path[i][1]) * c, q = Math.max(0, Math.min(len[i], a)), d = Math.hypot(a - q, Math.min(Math.abs(b), Math.abs(b + thick))); if (d < best - 1e-6) { best = d; seg[k] = i; la[k] = a; lb[k] = b; } } }
    g.computeBoundingSphere(); g.boundingSphere.radius *= 2.2; let last = '';
    const f = (...amount) => {      // amount for every bend, 0 = flat, 1 = finished
      const key = amount.map(v => v.toFixed(4)).join(); if (key === last) return; last = key; h[fixed] = h0[fixed]; px[fixed] = path[fixed][0]; py[fixed] = path[fixed][1];
      for (let i = fixed + 1; i < S; i++) { h[i] = h[i - 1] + turn(i) * amount[bendOf(i)]; px[i] = px[i - 1] + len[i - 1] * Math.cos(h[i - 1]); py[i] = py[i - 1] + len[i - 1] * Math.sin(h[i - 1]); }
      for (let i = fixed - 1; i >= 0; i--) { h[i] = h[i + 1] - turn(i + 1) * amount[bendOf(i + 1)]; px[i] = px[i + 1] - len[i] * Math.cos(h[i]); py[i] = py[i + 1] - len[i] * Math.sin(h[i]); }
      for (let k = 0; k < n; k++) { const i = seg[k], c = Math.cos(h[i]), s = Math.sin(h[i]); P.array[3 * k + A] = px[i] + la[k] * c - lb[k] * s; P.array[3 * k + B] = py[i] + la[k] * s + lb[k] * c; const d = h[i] - h0[i], dc = Math.cos(d), ds = Math.sin(d), u = n0[3 * k + A], v = n0[3 * k + B]; N.array[3 * k + A] = u * dc - v * ds; N.array[3 * k + B] = u * ds + v * dc; }
      P.needsUpdate = N.needsUpdate = true;
    };
    f.rider = i => { const d = h[i] - h0[i], c = Math.cos(d), s = Math.sin(d); return { turn: d, x: px[i] - (path[i][0] * c - path[i][1] * s), y: py[i] - (path[i][0] * s + path[i][1] * c) }; };      // how something fixed to stretch i has moved
    return f;
  }
  const foldFrame = folder(nodes.Frame, MODEL.bends.frame, .8, 0, 1, 12, i => Math.floor((i - 1) / 6)), rollBoiler = folder(nodes.Boiler, MODEL.bends.boiler, .32, 1, 2, 60, () => 0);
  foldFrame(1, 1, 1, 1); rollBoiler(1);

  // ---------------------------------------------------------------- mainspring: a strip of constant length, packed at the wall when run down and round the shaft when wound
  const spring = (() => {
    const M = small ? 1100 : 1700, V = new Float32Array(M * 24), Nn = new Float32Array(M * 24), idx = [], g = new T.BufferGeometry(); let last = null;
    for (let i = 0; i < M - 1; i++) for (let s = 0; s < 4; s++) { const a = i * 8 + s * 2, b = a + 8; idx.push(a, a + 1, b + 1, a, b + 1, b); }
    g.setAttribute('position', new T.BufferAttribute(V, 3)); g.setAttribute('normal', new T.BufferAttribute(Nn, 3)); g.setIndex(idx); g.boundingBox = new T.Box3(new T.Vector3(-12.4, -.25, -12.4), new T.Vector3(12.4, 5.25, 12.4)); g.boundingSphere = new T.Sphere(new T.Vector3(), 14);
    const node = add('Mainspring', g, ['spring'], loco, GREAT); const ri = 2.2, ro = 12.25, w = .3628, loose = 3.6, out = 10.2, end = -Math.PI / 2 - .055, len = (ni, no) => ni * (ri + w * ni / 2) + loose * (ri + w * ni + ro - w * no) / 2 + no * (ro - w * no / 2), L0 = len(0, out);
    const inner = n => { let a = 0, b = out + n; for (let k = 0; k < 40; k++) { const m = (a + b) / 2; len(m, out + n - m) > L0 ? a = m : b = m; } return (a + b) / 2; };
    let max = 0; while (max < 12 && out + max - inner(max) > .6) max += .05;
    function set(n) {
      if (last !== null && Math.abs(n - last) < 1e-5) return; last = n; const ni = n <= 0 ? 0 : inner(n), no = out + n - ni, tot = ni + loose + no, ra = ri + w * ni, rb = ro - w * no;
      const at = k => { const t = k / (M - 1) * tot; let r; if (t < ni) r = ri + w * t; else if (t > ni + loose) r = ro - w * (tot - t); else { const q = (t - ni) / loose; r = ra + (rb - ra) * Math.pow(q, .95); } const f = end + 2 * Math.PI * (tot - t); return [r * Math.cos(f), r * Math.sin(f)]; };
      let p = at(0), nx = at(1), pv = p;
      for (let k = 0; k < M; k++) { const tx = nx[0] - pv[0], tz = nx[1] - pv[1], l = Math.hypot(tx, tz) || 1, ux = tz / l, uz = -tx / l, a = [p[0] + ux * .15, p[1] + uz * .15], b = [p[0] - ux * .15, p[1] - uz * .15], o = k * 24, put = (i, q, y, n1, n2, n3) => { V[o + i * 3] = q[0]; V[o + i * 3 + 1] = y; V[o + i * 3 + 2] = q[1]; Nn[o + i * 3] = n1; Nn[o + i * 3 + 1] = n2; Nn[o + i * 3 + 2] = n3; };
        put(0, a, -.25, ux, 0, uz); put(1, a, 5.25, ux, 0, uz); put(2, a, 5.25, 0, 1, 0); put(3, b, 5.25, 0, 1, 0); put(4, b, 5.25, -ux, 0, -uz); put(5, b, -.25, -ux, 0, -uz); put(6, b, -.25, 0, -1, 0); put(7, a, -.25, 0, -1, 0); pv = p; p = nx; nx = k + 2 < M ? at(k + 2) : p; if (k === M - 2) nx = p; }
      g.attributes.position.needsUpdate = g.attributes.normal.needsUpdate = true;
    }
    set(0); return { set, max: Math.floor(max * 2) / 2, node };
  })();

  // ---------------------------------------------------------------- light
  const env = new T.Scene(), box = (c, i, x, y, z, w, h, d) => { const m = new T.Mesh(new T.BoxGeometry(w, h, d), new T.MeshBasicMaterial({ color: new T.Color(c).convertSRGBToLinear().multiplyScalar(i), side: T.DoubleSide })); m.position.set(x, y, z); env.add(m); };
  box(0xe9dcc0, .55, 0, 0, 0, 40, 26, 40); box(0xffffff, 7, 6, 12.5, -6, 16, .2, 12); box(0xfff2dd, 5, 19, 3, -8, .2, 10, 14); box(0xe6f0ff, 3.6, -4, 4, 19.5, 26, 9, .2); box(0xffffff, 3.4, -19.5, 5, -2, .2, 8, 16); box(0x6b5030, .5, 0, -12.9, 0, 40, .2, 40);
  const key = new T.DirectionalLight(0xfff1dc, 2.1), side = new T.DirectionalLight(0xfff6ea, 1.25); key.castShadow = true; key.shadow.mapSize.set(small ? 1024 : 2048, small ? 1024 : 2048); key.shadow.bias = -.0006; key.shadow.normalBias = .25; key.shadow.radius = 3.5; scene.add(key, key.target, side);
  const under = new T.DirectionalLight(0xfff4e4, 1.3); under.position.set(60, -300, -120); scene.add(under); side.position.set(80, 220, 380);
  const floor = new T.Mesh(new T.PlaneGeometry(3000, 3000), new T.ShadowMaterial({ opacity: .3, color: 0x2a0f08 })); floor.position.z = -.06; floor.receiveShadow = true; world.add(floor);

  const api = { scene, world, loco, track, nodes, env, key, floor, spring, foldFrame, rollBoiler,
    // turn everything to match: g = mm rolled, n = turns stored in the spring, wound = turns ever put in, lever = 1 when the brake is on
    turn(g, n, wound, lever) {
      const great = RATIO.great * g, arbor = great - 2 * Math.PI * wound, a = { axle: RATIO.axle * g, middle: RATIO.middle * g, governor: RATIO.governor * g, great, arbor, lever: -.17 * lever, shoe: -.044 * lever };
      for (const k in nodes) { const q = nodes[k]; if (q.axle) q.spin.rotation.y = a[q.axle]; }
      spring.set(n); const t = ((wound * 12) % 1 + 1) % 1; swing.rotation.y = -clickSign * .24 * (t < .82 ? Math.max(0, t) / .82 : (1 - t) / .18);
    },
    // push the eased state of every piece into the 3D objects
    apply(G) {
      loco.position.set(G.x, 0, AXLE_Z + G.lift); foldFrame(...G.fold); rollBoiler(G.boil); const L = foldFrame.rider(0), R = foldFrame.rider(18);
      for (const k in nodes) {
        const q = nodes[k], c = q.cur; q.node.position.set(q.pivot[0] + c.x, q.pivot[1] + c.y, q.pivot[2] + c.z); const r = k === 'Spring_anchor_flap' ? L : k === 'Frame_rear_bright_tab' ? R : null; if (r) { q.node.position.x += r.x; q.node.position.y += r.y; q.node.rotation.z = r.turn; }
        const on = c.a > .012; q.node.visible = on; if (!on) continue; const clear = c.a < .985;
        for (const m of q.mats) { m.opacity = c.a; if (m.transparent !== clear) { m.transparent = clear; m.needsUpdate = true; } m.depthWrite = c.a > .5; m.userData.u.uHi.value = c.h; } q.mesh.castShadow = c.a > .5; q.mesh.renderOrder = clear ? 2 : 0;
      }
    } };
  return api;
}
