"""Small geometry kit for the tin-loco build (Blender 5.x).  1 Blender unit = 1 mm."""
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt

def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c)
    return c

def obj_from(name, V, F, col, mats=(), mi=None, uvs=None, smooth=35, recalc=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in f) for f in F])
    if recalc:
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index', np.asarray(mi, np.int32))
    if uvs is not None:
        l = me.uv_layers.new(name='UVMap'); idx = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', idx)
        l.data.foreach_set('uv', np.asarray(uvs, np.float32)[idx].ravel())
    finish(me, smooth)
    o = bpy.data.objects.new(name, me); col.objects.link(o); return o

def finish(me, smooth=35):
    me.validate(); me.update()
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.set_sharp_from_angle(angle=math.radians(smooth))
    me.update()

# ---------------------------------------------------------------- 2-D helpers
def circle(cx, cy, r, n=32, a0=0): a = a0+np.linspace(0, 2*np.pi, n, endpoint=False); return np.c_[cx+r*np.cos(a), cy+r*np.sin(a)]
def rect(x0, y0, x1, y1): return np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], float)
def rrect(x0, y0, x1, y1, r, n=5):
    P = []
    for cx, cy, a in ((x1-r, y0+r, -90), (x1-r, y1-r, 0), (x0+r, y1-r, 90), (x0+r, y0+r, 180)):
        for t in np.linspace(a, a+90, n): P.append((cx+r*math.cos(math.radians(t)), cy+r*math.sin(math.radians(t))))
    return np.array(P)
def dens(P, step, closed=True):
    P = np.asarray(P, float); Q = np.r_[P, P[:1]] if closed else P; out = []
    for a, b in zip(Q[:-1], Q[1:]):
        k = max(1, int(np.ceil(np.linalg.norm(b-a)/step))); out += [a+(b-a)*i/k for i in range(k)]
    if not closed: out.append(Q[-1])
    return np.array(out)
def catmull(P, n=8, closed=False):
    P = np.asarray(P, float); m = len(P); out = []
    for i in range(m if closed else m-1):
        g = (lambda k: P[k % m]) if closed else (lambda k: P[min(max(k, 0), m-1)])
        p0, p1, p2, p3 = g(i-1), g(i), g(i+1), g(i+2)
        for t in np.arange(n)/n: out.append(.5*((2*p1)+(p2-p0)*t+(2*p0-5*p1+4*p2-p3)*t*t+(3*p1-p0-3*p2+p3)*t**3))
    if not closed: out.append(P[-1])
    return np.array(out)
def fillet(P, r, n=6, closed=False):
    """Round the corners of a polyline (2-D or 3-D) with radius r."""
    P = [np.asarray(p, float) for p in P]; out = []; m = len(P)
    for i in range(m):
        if not closed and i in (0, m-1): out.append(P[i]); continue
        a, b, c = P[i-1], P[i], P[(i+1) % m]; u = a-b; v = c-b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u /= lu; v /= lv
        ang = math.acos(np.clip(u@v, -1, 1))
        if math.pi-ang < 1e-3: out.append(b); continue
        rr = r[i] if hasattr(r, '__len__') else r; d = min(rr/math.tan(ang/2), .49*lu, .49*lv); rr = d*math.tan(ang/2); bis = (u+v)/np.linalg.norm(u+v); cen = b+bis*rr/math.sin(ang/2)
        s, e = b+u*d-cen, b+v*d-cen; w = math.acos(np.clip(s@e/(rr*rr), -1, 1))
        for t in np.linspace(0, 1, n+1): out.append(cen+(s*math.sin((1-t)*w)+e*math.sin(t*w))/math.sin(w))
    return np.array(out)
def inside(P, loops):
    c = np.zeros(len(P), bool)
    for L in loops:
        L = np.asarray(L); A, B = L, np.roll(L, -1, 0)
        for s in range(0, len(P), 4000):
            x, y = P[s:s+4000, 0][:, None], P[s:s+4000, 1][:, None]; k = (A[:, 1] > y) != (B[:, 1] > y); dy = np.where(B[:, 1] == A[:, 1], 1, B[:, 1]-A[:, 1])
            c[s:s+4000] ^= (np.count_nonzero(k & (x < (B[:, 0]-A[:, 0])*(y-A[:, 1])/dy+A[:, 0]), 1) % 2).astype(bool)
    return c
def segdist(P, L, closed=True):
    P = np.asarray(P, float); L = np.asarray(L, float); A = L if closed else L[:-1]; B = np.roll(L, -1, 0) if closed else L[1:]; d = np.full(len(P), 1e9); ab = B-A; q = np.maximum((ab**2).sum(1), 1e-12)
    for s in range(0, len(P), 4000):
        ap = P[s:s+4000, None]-A; t = np.clip((ap*ab).sum(2)/q, 0, 1); d[s:s+4000] = np.sqrt(((ap-t[..., None]*ab)**2).sum(2)).min(1)
    return d

# ---------------------------------------------------------------- bent sheet: flat pattern -> mapped surface with thickness
def tri2d(loops, lines=(), pts=None, eps=1e-5):
    V, E = [], []
    for L in loops: k = len(V); n = len(L); V += list(L); E += [(k+i, k+(i+1) % n) for i in range(n)]
    for a, b in lines: k = len(V); V += [a, b]; E.append((k, k+1))
    if pts is not None and len(pts): V += list(pts)
    r = delaunay_2d_cdt([Vector((float(a[0]), float(a[1]))) for a in V], E, [], 0, eps, False)
    P = np.array([(v.x, v.y) for v in r[0]]); T = np.array([f for f in r[2] if len(f) == 3], int); c = P[T].mean(1); T = T[inside(c, loops)]
    a = P[T]; ar = (a[:, 1, 0]-a[:, 0, 0])*(a[:, 2, 1]-a[:, 0, 1])-(a[:, 1, 1]-a[:, 0, 1])*(a[:, 2, 0]-a[:, 0, 0]); T[ar < 0] = T[ar < 0][:, ::-1]; T = T[np.abs(ar) > 1e-10]
    u, inv = np.unique(T, return_inverse=True); return P[u], inv.reshape(T.shape)
def sheet(name, loops, fmap, t, col, mats, gu=(), gv=(), pts=None, uv=None, flip=False, smooth=35, h=.02):
    L = np.concatenate([np.asarray(l) for l in loops]); lo, hi = L.min(0)-1, L.max(0)+1
    P, T = tri2d(loops, [((u, lo[1]), (u, hi[1])) for u in gu]+[((lo[0], v), (hi[0], v)) for v in gv], pts)
    S = fmap(P[:, 0], P[:, 1]); du = fmap(P[:, 0]+h, P[:, 1])-fmap(P[:, 0]-h, P[:, 1]); dv = fmap(P[:, 0], P[:, 1]+h)-fmap(P[:, 0], P[:, 1]-h)
    n = np.cross(du, dv); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    if flip: n = -n; T = T[:, ::-1]
    N = len(P); V = np.r_[S, S-n*t]; e = np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]; key = {}
    for a, b in e.tolist(): key[(a, b)] = 1
    bd = [(a, b) for (a, b) in key if (b, a) not in key]
    F = T.tolist()+(T[:, ::-1]+N).tolist()+[(b, a, a+N, b+N) for a, b in bd]; mi = [0]*len(T)+[len(mats)-1]*(len(T)+len(bd))
    uvs = None
    if uv: q = uv(P[:, 0], P[:, 1]); uvs = np.r_[q, q]
    return obj_from(name, V, F, col, mats, mi, uvs, smooth)
def prism(name, loops, a0, a1, col, mat, axis='Y', smooth=35):
    """Flat plate.  axis='Y': 2-D = (x,z); 'X': (y,z); 'Z': (x,y)."""
    P, T = tri2d(loops); N = len(P); f = {'Y': lambda h: np.c_[P[:, 0], np.full(N, h), P[:, 1]], 'X': lambda h: np.c_[np.full(N, h), P], 'Z': lambda h: np.c_[P, np.full(N, h)]}[axis]
    e = set(map(tuple, np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]].tolist())); bd = [(a, b) for a, b in e if (b, a) not in e]
    F = T.tolist()+(T[:, ::-1]+N).tolist()+[(b, a, a+N, b+N) for a, b in bd]
    return obj_from(name, np.r_[f(max(a0, a1) if axis != 'Y' else min(a0, a1)), f(min(a0, a1) if axis != 'Y' else max(a0, a1))], F, col, [mat] if mat else [], smooth=smooth)
def lathe(name, prof, col, mat, axis='Y', n=96, c=(0, 0, 0), closed=False, smooth=35):
    """prof = [(r,h)...]; closed=True for a ring section, else it should start and end on the axis."""
    a = np.linspace(0, 2*np.pi, n, endpoint=False); V, I, F = [], [], []
    for r, h in prof:
        k = len(V)
        if r < 1e-6: V.append((0, 0, h)); I.append([k]*n)
        else: V += [(r*math.cos(t), r*math.sin(t), h) for t in a]; I.append(list(range(k, k+n)))
    m = len(prof)
    for i in range(m if closed else m-1):
        A, B = I[i], I[(i+1) % m]
        for j in range(n):
            q = [A[j], A[(j+1) % n], B[(j+1) % n], B[j]]; q = [v for k, v in enumerate(q) if v != q[k-1]]
            if len(set(q)) > 2: F.append(q)
    V = np.array(V, float); V = {'Y': V[:, [1, 2, 0]], 'X': V[:, [2, 0, 1]], 'Z': V}[axis]+np.array(c, float)
    return obj_from(name, V, F, col, [mat] if mat else [], recalc=True, smooth=smooth)
def sweep(name, path, sec, col, mat, up=(0, 0, 1), smooth=35):
    """Sweep a closed 2-D section along a 3-D path (parallel-transport frame), capped ends."""
    P = np.asarray(path, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; u = np.cross(np.array(up, float), T[0]); u /= np.linalg.norm(u); V = []; sec = np.asarray(sec, float); m = len(sec)
    for i, p in enumerate(P):
        u = u-T[i]*(u@T[i]); u /= np.linalg.norm(u); w = np.cross(T[i], u); V += [p+u*s[0]+w*s[1] for s in sec]
    F = [(i*m+j, i*m+(j+1) % m, (i+1)*m+(j+1) % m, (i+1)*m+j) for i in range(len(P)-1) for j in range(m)]+[tuple(range(m))[::-1], tuple(range((len(P)-1)*m, len(P)*m))]
    return obj_from(name, V, F, col, [mat] if mat else [], recalc=True, smooth=smooth)

# ---------------------------------------------------------------- object operations
def apply_mods(o):
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); old = o.data; o.modifiers.clear(); o.data = me; me.name = o.name; bpy.data.meshes.remove(old); return o
def boolean(a, bs, op='UNION', smooth=35, solver='MANIFOLD'):
    for b in bs:
        m = a.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.solver = solver; m.object = b
    apply_mods(a); finish(a.data, smooth)
    for b in bs: me = b.data; bpy.data.objects.remove(b); bpy.data.meshes.remove(me)
    return a
def xform(o, M): o.data.transform(M); o.data.update(); return o
def rotY(o, deg, c=(0, 0, 0)): c = Vector(c); return xform(o, Matrix.Translation(c) @ Matrix.Rotation(math.radians(deg), 4, 'Y') @ Matrix.Translation(-c))
def parent(o, p): o.parent = p; return o
def empty(name, loc, col, size=4, kind='PLAIN_AXES'): e = bpy.data.objects.new(name, None); e.location = loc; e.empty_display_size = size; e.empty_display_type = kind; col.objects.link(e); return e
def report(o):
    bm = bmesh.new(); bm.from_mesh(o.data); nm = sum(not e.is_manifold for e in bm.edges); v = bm.calc_volume(signed=True); bm.free(); return nm, v
