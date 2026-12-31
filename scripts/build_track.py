"""Printable track for the clockwork loco: 3 identical modules -> 520 mm, plus joiner keys, fit-test piece and gauge sleds.
Print coordinates: bed at z=0, X along the track, Y across.  Change GAUGE and re-run if the fit test says so."""
import bpy, math, os, numpy as np
from blkit import *
GAUGE = float(os.environ.get('GAUGE', 28.0))   # clear distance between the inner faces of the rail heads
TOTAL, NMOD, TIES = 520.0, 3, 15               # length, modules, sleepers per module
PITCH = TOTAL/(NMOD*TIES)
HEAD, WEB, FOOT = 2.6, 1.3, 4.2                # rail widths
ZTIE, PLATE, ZRAIL = 8.9, .5, 15.6             # sleeper top, tie-plate thickness, rail top
ZF = ZTIE+PLATE; YR = GAUGE/2+HEAD/2           # underside of rail foot; rail centre line
WB, WT, ZB = 37.0, 27.5, 7.0                   # ballast: half width at the bed, half width on top, mean top height
KY, KN, KE, KL, KD, KC = 21.0, 3.4, 5.8, 10.5, 4.0, .15   # bow-tie joint: y position, half width at neck / end, half length, pocket depth, clearance per side
DY, DZ, DR, DL = 7.0, 4.2, 1.05, 8.5           # holes for 1.75 mm filament dowels

def ballast(L, seed, col, st=.3):
    """Angular stones as a height field, periodic in x so every module end matches the next."""
    rng = np.random.default_rng(seed); nx = int(round(L/st)); ny = int(round(2*WB/st)); x = np.linspace(0, L, nx+1); y = np.linspace(-WB, WB, ny+1); X, Y = np.meshgrid(x, y, indexing='ij')
    base = np.minimum(ZB, .9+(WB-np.abs(Y))*(ZB-.9)/(WB-WT)); H = base-.5
    for cell, rmin, rmax, cap in ((1.75, .95, 1.55, (.35, 1.15)), (1.15, .55, .85, (.2, .7))):
        cx = max(3, int(round(L/cell))); cw = L/cx; cy = int(2*WB/cell)+3; J = rng.random((cx, cy, 2)); r = rng.uniform(rmin, rmax, (cx, cy)); c = rng.uniform(*cap, (cx, cy)); a0 = rng.uniform(0, 2*np.pi, (cx, cy)); tilt = rng.normal(0, .16, (cx, cy, 2)); asp = rng.uniform(.72, 1.25, (cx, cy))
        I, K = np.floor(X/cw).astype(int), np.floor((Y+WB)/cell).astype(int)+1
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                i, j = I+di, np.clip(K+dj, 0, cy-1); im = i % cx; dx = X-(i+J[im, j, 0])*cw; dy = Y-((j-1+J[im, j, 1])*cell-WB); d = np.zeros_like(X)
                for k in range(5): t = a0[im, j]+k*2*np.pi/5+.35*np.sin(a0[im, j]*7+k*2.4); d = np.maximum(d, (dx*np.cos(t)*asp[im, j]+dy*np.sin(t)/asp[im, j]))
                H = np.maximum(H, base-.45+np.minimum(c[im, j]+dx*tilt[im, j, 0]+dy*tilt[im, j, 1], (r[im, j]-d)*2.2))
    H = np.maximum(H, .6); H[-1] = H[0]; return field('Ballast', X, Y, H, 0., col)
def field(name, X, Y, H, z0, col, smooth=0):
    n, m = X.shape; N = n*m; id = np.arange(N).reshape(n, m); V = np.r_[np.c_[X.ravel(), Y.ravel(), H.ravel()], np.c_[X.ravel(), Y.ravel(), np.full(N, z0)]]
    a, b, c, d = id[:-1, :-1].ravel(), id[1:, :-1].ravel(), id[1:, 1:].ravel(), id[:-1, 1:].ravel(); top = np.r_[np.c_[a, b, c], np.c_[a, c, d]]
    per = np.r_[id[:-1, 0], id[-1, :-1], id[:0:-1, -1], id[0, :0:-1]]; q = np.roll(per, -1); wall = np.r_[np.c_[q, per, per+N], np.c_[q, per+N, q+N]]
    ce = len(V); V = np.r_[V, [[X.mean(), Y.mean(), z0]]]; bot = np.c_[q+N, per+N, np.full(len(per), ce)]     # flat base as a fan
    F = np.r_[top, wall, bot]; u, inv = np.unique(F, return_inverse=True); return obj_from(name, V[u], inv.reshape(F.shape), col, smooth=smooth)
def noise1(rng, n, oct, lo=0, hi=1): t = np.linspace(0, 1, n); return sum(np.interp(t, np.linspace(0, 1, k), rng.normal(0, 1, k))/(i+1) for i, k in enumerate(oct))
def sleeper(xc, rng, col, st=.26):
    w, l = 5.2+rng.uniform(-.15, .15), 50+rng.uniform(-.9, .9); nx, ny = int(w/st)+1, int(l/st)+1; u = np.linspace(-w/2, w/2, nx); v = np.linspace(-l/2, l/2, ny); U, Vv = np.meshgrid(u, v, indexing='ij')
    wob = np.interp(v, np.linspace(-l/2, l/2, 9), rng.normal(0, .22, 9)); g = rng.normal(0, 1, 60); s = (U+wob[None]+w)*2.4; i = np.floor(s).astype(int); f = s-i; f = f*f*(3-2*f); grain = g[i % 60]*(1-f)+g[(i+1) % 60]*f
    fine = np.interp(v, np.linspace(-l/2, l/2, 60), rng.normal(0, 1, 60)); H = -.17+.15*np.clip(grain, -1.6, 1.1)+.03*fine[None]
    for _ in range(rng.integers(2, 4)): c0 = rng.uniform(-w*.36, w*.36); e = rng.choice([-1, 1]); ln = rng.uniform(7, 19); d = np.abs(U+wob[None]*1.5-c0); far = np.clip(1-(l/2-e*Vv)/ln, 0, 1); H -= .55*np.clip(1-d/.34, 0, 1)*far**.6          # drying cracks from the ends
    ed = np.minimum(w/2-np.abs(U), l/2-np.abs(Vv)); H -= .35*np.clip(1-ed/.4, 0, 1)**2; H = np.where(np.abs(np.abs(Vv)-YR) < 4.2, np.maximum(H, -.3), H)
    a = math.radians(rng.normal(0, .45)); X = xc+U*math.cos(a)-Vv*math.sin(a); return field('Sleeper', X, U*math.sin(a)+Vv*math.cos(a), ZTIE+np.maximum(H, -.85), 4.6, col)
def rail_section():
    h, w, f, z, t = HEAD/2, WEB/2, FOOT/2, ZF, ZRAIL; r = .55; R = [(h-r+r*math.cos(a), t-r+r*math.sin(a)) for a in np.linspace(0, math.pi/2, 6)]; k = h-w
    half = [(.8, z-3.4), (.8, z-1.3), (f, z), (f, z+.45), (w+.35, z+1.05), (w, z+1.5), (w, t-1.35-k), (h, t-1.35)]+R        # keel, foot, web, 45-degree undercut, head
    return np.array(half+[(-a, b) for a, b in half[::-1]])
def box(x0, x1, y0, y1, z0, z1, col): return obj_from('b', [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], col, recalc=True, smooth=0)
def merge(name, objs, col):
    """Join objects into one mesh (still separate shells)."""
    V, F, k = [], [], 0
    for o in objs: V += [tuple(v.co) for v in o.data.vertices]; F += [tuple(i+k for i in p.vertices) for p in o.data.polygons]; k = len(V)
    r = obj_from(name, V, F, col, smooth=0)
    for o in objs: me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    return r
def rails(L, xs, col, ends=True, yr=None, zoff=0.):
    yr = yr or YR; sec = rail_section(); hw = []; R = []
    for s in (1, -1):
        R.append(prism('Rails', [sec+[s*yr, 0]], 0, L, col, None, 'X', smooth=30))
        for x in xs:
            hw.append(box(x-2.15, x+2.15, s*yr-3.9, s*yr+3.9, ZTIE-1.0, ZF+.02, col))                                  # tie plate
            for dx, q in ((-1.25, 1), (1.25, 1), (-1.25, -1), (1.25, -1)): hw.append(box(x+dx-.5, x+dx+.5, *sorted((s*yr+q*(FOOT/2-.25), s*yr+q*(FOOT/2+.85))), ZF-.2, ZF+.95, col))      # spike heads
        if ends:
            for e in (0, L):
                d = 1 if e == 0 else -1; a, b = sorted((e, e+d*5.2))
                for q in (1, -1):
                    hw.append(box(a, b, *sorted((s*yr+q*.3, s*yr+q*(WEB/2+.38))), ZF+1.0, ZRAIL-1.9, col))              # half fishplate
                    for bx in (1.5, 3.8): hw.append(prism('b', [circle(e+d*bx, (ZF+ZRAIL)/2-.35, .62, 6)], s*yr+q*.3, s*yr+q*(HEAD/2-.02), col, None, 'Y', smooth=0))
    r = R[0]; boolean(r, [R[1]]+hw, smooth=30); r.name = r.data.name = 'Rails'; return r
def bowtie(L0, L1, grow, z0, z1, col, name='k', cham=0.):
    """Bow-tie along X centred on x=0; grow = extra per side."""
    def P(g): return np.array([(-KL-g, -KE-g), (0, -KN-g), (KL+g, -KE-g), (KL+g, KE+g), (0, KN+g), (-KL-g, KE+g)])
    lv = [(z0, grow-cham), (z0+cham, grow), (z1-(cham if name != 'k' else 0), grow)]+([(z1, grow-cham)] if name != 'k' and cham else []) if cham else [(z0, grow), (z1, grow)]
    if name == 'k' and cham: lv = [(z0-.01, grow+cham), (z0+cham, grow), (z1, grow)]          # pocket: flared mouth against elephant's foot
    V = [(x, y, z) for z, g in lv for x, y in P(g)]; m = len(lv); F = [(i*6+j, i*6+(j+1) % 6, i*6+6+(j+1) % 6, i*6+6+j) for i in range(m-1) for j in range(6)]+[tuple(range(6)), tuple(range(6*m-6, 6*m))]
    return obj_from(name, V, F, col, recalc=True, smooth=0)
def cutters(L, col):
    c = []
    for e in (0, L):
        for s in (1, -1): k = bowtie(0, 0, KC, 0, KD, col, cham=.35); k.data.transform(Matrix.Translation((e, s*KY, 0))); c.append(k); c.append(lathe('d', [(0, -DL), (DR, -DL), (DR, DL), (0, DL)], col, None, 'X', 24, (e, s*DY, DZ)))
    return c
def copy(o, name, col): n = bpy.data.objects.new(name, o.data.copy()); n.data.name = name; col.objects.link(n); return n
def module(n, tag, seed, disp, prt, M):
    """One module of n sleepers.  Returns (printable single solid, [ballast, sleepers, rails] as non-overlapping parts)."""
    L = n*PITCH; rng = np.random.default_rng(seed+100); xs = [(i+.5)*PITCH for i in range(n)]
    b = ballast(L, seed, disp); boolean(b, cutters(L, disp), 'DIFFERENCE', smooth=0); t = sleeper(xs[0], rng, disp); boolean(t, [sleeper(x, rng, disp) for x in xs[1:]], smooth=0); r = rails(L, xs, disp)
    one = copy(b, tag+'_print', prt); boolean(one, [copy(t, 't', prt), copy(r, 'r', prt)], smooth=0)
    boolean(t, [copy(r, 'r', disp)], 'DIFFERENCE', smooth=25); boolean(b, [copy(t, 't', disp), copy(r, 'r', disp)], 'DIFFERENCE', smooth=25)
    for o, m, nm in ((b, 'gravel', 'ballast'), (t, 'wood', 'sleepers'), (r, 'rail', 'rails')): o.data.materials.clear(); o.data.materials.append(M[m]); o.name = o.data.name = tag+'_'+nm
    one.data.materials.clear(); one.data.materials.append(M['test']); return one, [b, t, r]
def key(name, col, M, half=False):
    k = bowtie(0, 0, 0, 0, KD-.4, col, name, .3)
    if half: boolean(k, [box(.0, 30, -10, 10, -1, 10, col)], 'DIFFERENCE', smooth=0)
    k.data.materials.clear(); k.data.materials.append(M['key3d']); k.name = k.data.name = name; return k
SEG = {'0': 'abcdef', '2': 'abged', '5': 'afgcd', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg', '.': 'p'}
def digits(txt, x, y, h, z0, z1, col):
    """Seven-segment raised label, reads along +Y... returns list of boxes."""
    w, t, out = h*.55, .8, []; v = y
    for c in txt:
        P = {'a': (0, w, h-t, h), 'd': (0, w, 0, t), 'g': (0, w, h/2-t/2, h/2+t/2), 'f': (0, t, h/2, h), 'e': (0, t, 0, h/2), 'b': (w-t, w, h/2, h), 'c': (w-t, w, 0, h/2), 'p': (0, t, 0, t)}
        for s in SEG[c]: a, b, d, e = P[s]; out.append(box(x+d, x+e, v-b, v-a, z0, z1, col))        # text runs towards -Y, upright along +X
        v -= (t if c == '.' else w)+.9
    return out
def sled(g, col, M, L=46.):
    """Two bare rails at gauge g on a thin frame: sit the loco on it and see how it rolls."""
    yr = g/2+HEAD/2; dz = ZF-1.8; r = []; sec = rail_section(); sec = sec[sec[:, 1] > ZF-1.35]; sec[np.abs(sec[:, 1]-(ZF-1.3)) < .01] *= [0, 1]; sec = np.array([p for p in sec if abs(p[0]) > .01])-[0, dz]
    for s in (1, -1): r.append(prism('r', [sec+[s*yr, 0]], 0, L, col, None, 'X', smooth=0))
    b = box(0, L, -yr-3.2, -yr+3.2, 0, 1.9, col); parts = [box(0, L, yr-3.2, yr+3.2, 0, 1.9, col), box(0, 6, -yr, yr, 0, 1.9, col), box(L-6, L, -yr, yr, 0, 1.9, col), box(L/2-5.5, L/2+5.5, -yr, yr, 0, 1.9, col)]+r+digits('%.1f' % g, L/2-3.5, 7.4, 7, 1.8, 2.6, col)
    boolean(b, parts, smooth=0); b.name = b.data.name = 'Gauge_sled_%.1f' % g; b.data.materials.clear(); b.data.materials.append(M['test']); return b
