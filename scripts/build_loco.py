"""Clockwork tinplate locomotive no. 37.  X forward, Y to the loco's left (key side), Z up, origin mid-wheelbase at axle height."""
import bpy, math, numpy as np
from mathutils import Matrix, Vector
from blkit import *
import gears as G
# ------------------------------------------------------------------ dimensions (mm).  * = given by the owner, others measured from the photos
WB2 = 17.4          # * half of the 34.8 axle spacing
RT = 10.55          # * tread radius (21.1 dia)
YI, YO = 11.8, 17.6 # * inner / outer wheel faces (23.6 inside, 5.8 thick)
RF = 14.6           #   flange radius (photo estimate)
FY, FR, FF, FB, FT = 6.7, -30.3, 20.95, -3.8, 19.42      # frame box: half width, rear, front, bottom, top
CG, CB, CV = (4.85, 13.70), (-8.39, 7.74), (-22.42, 8.78)   # great-wheel arbor, intermediate arbor, governor arbor
ZT = 19.8           # footplate top
RB, ZB = 16.4, 33.5 # boiler radius / centre height
XB0, XB1 = -27.6, 46.9
def ang(a, b): return math.atan2(b[1]-a[1], b[0]-a[0])

def build(M, body, frame, clock, run):
    O = {}; root = empty('LOCO', (0, 0, 0), run, 12, 'ARROWS')
    def add(o, p=None): parent(o, p or root); O[o.name] = o; return o
    # rotating sub-assemblies ----------------------------------------------------
    A = {k: parent(empty(k, (c[0], 0, c[1]), run if 'Axle' in k else clock, 3, 'CIRCLE'), root) for k, c in {'Axle_front': (WB2, 0), 'Axle_rear': (-WB2, 0), 'Arbor_main': CG, 'Arbor_intermediate': CB, 'Arbor_governor': CV}.items()}
    # precise centres: slide the solved arbor positions the last tenths so every pair sits exactly at its module-0.44 centre distance
    # ================================================================== CLOCKWORK
    b1 = ang(CG, CB); b2 = ang(CB, (-WB2, 0)); b3 = ang((-WB2, 0), CV)
    # --- main arbor: square winding shaft, great wheel 60, ratchet, click, spring
    am = A['Arbor_main']
    W60 = G.wheel(60, b1); gw = prism('Great_wheel_60T', [W60, circle(0, 0, 1.62, 24)], -1.5, -.7, clock, M['dsteel']); add(gw, am)
    add(lathe('Main_arbor', [(0, -7.25), (.95, -7.25), (.95, -5.7), (1.6, -5.7), (1.6, -.2), (2.05, -.2), (2.05, 5.5), (1.95, 5.6), (1.95, 7.1), (0, 7.1)], clock, M['steel'], n=40), am)
    sq = prism('Winding_square', [rrect(-1.45, -1.45, 1.45, 1.45, .25, 3)], 6.9, 27.5, clock, M['rusty']); add(rotY(sq, 38), am)
    disc = prism('Spring_backing_disc', [circle(0, 0, 11, 72), circle(0, 0, 2.1, 24)], -.65, -.35, clock, M['dsteel']); add(disc, am)
    n = 12; rp = []
    for k in range(n): a = -2*math.pi*k/n+math.radians(4); rp += [(4.5*math.cos(a), 4.5*math.sin(a)), (3.35*math.cos(a-.10), 3.35*math.sin(a-.10))]
    add(prism('Ratchet_wheel_12T', [np.array(rp)[::-1], circle(0, 0, 1.6, 24)], -2.25, -1.55, clock, M['steel']), am)
    # click (pawl) pivoted on the great wheel, tip in a ratchet tooth, held by a wire spring
    ca = math.radians(205); piv = np.array((7.3*math.cos(ca), 7.3*math.sin(ca))); tip = np.array((3.9*math.cos(ca+.62), 3.9*math.sin(ca+.62))); d = tip-piv; L = np.linalg.norm(d); d /= L; q = np.array((-d[1], d[0]))
    click = np.r_[[piv+q*1.25*math.cos(t)-d*1.25*math.sin(t) for t in np.linspace(0, math.pi, 12)], [piv-q*.95+d*L*.5, tip-q*.35, tip+q*.2, piv+q*.95+d*L*.45]]
    if (inside(dens(click, .05), [np.array(rp)]).any() or inside(dens(np.array(rp), .05), [click]).any()): print('CLICK OVERLAPS RATCHET')
    ck = prism('Click', [click], -2.25, -1.55, clock, M['steel']); boolean(ck, [lathe('r', [(0, -2.6), (.55, -2.6), (.7, -2.45), (.7, -1.0), (0, -1.0)], clock, M['steel'], n=20, c=(piv[0], 0, piv[1]))]); add(ck, am)
    cs = [(10.3*math.cos(ca+x), -1.9, 10.3*math.sin(ca+x)) for x in (.75, .6, .45, .3)]+[(9.0*math.cos(ca+.12), -1.9, 9.0*math.sin(ca+.12)), (*(piv+q*-1.45+d*.3),)[:1]+(-1.9,)+(*(piv+q*-1.45+d*.3),)[1:]]
    add(sweep('Click_spring', catmull(cs, 5), circle(0, 0, .22, 8), clock, M['steel']), am); add(lathe('Click_spring_rivet', [(0, -2.35), (.6, -2.3), (.7, -1.5), (0, -1.5)], clock, M['steel'], n=16, c=(cs[0][0], 0, cs[0][2])), am)
    # mainspring: flat strip, packed outer coils, loose inner coils.  Shape key 'Unwind' turns the inner end by -20 deg.
    turnsO, turnsI, ro, rm, ri, ts = 10.2, 3.6, 12.25, 8.55, 2.2, .30; th = np.linspace(0, 2*np.pi*(turnsO+turnsI), int(120*(turnsO+turnsI))); s = th/th[-1]; k = turnsI/(turnsO+turnsI)
    rad = np.where(s < k, ri+(rm-ri)*(s/k)**.92, rm+(ro-rm)*(s-k)/(1-k)); end = -math.pi/2-.055; phi = end+(th[-1]-th)      # coils run clockwise outwards (seen from the key side it unwinds as the loco goes forward); outer end hooks over the frame flap
    def strip(dph):
        f = phi+dph*(1-s)**2.2; c = np.c_[rad*np.cos(f), rad*np.sin(f)]; t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; nn = np.c_[t[:, 1], -t[:, 0]]; a, b = c+nn*ts/2, c-nn*ts/2
        return np.stack([np.c_[a[:, 0], np.full(len(c), y), a[:, 1]] if w else np.c_[b[:, 0], np.full(len(c), y), b[:, 1]] for y, w in ((-.25, 1), (5.25, 1), (5.25, 0), (-.25, 0))], 1).reshape(-1, 3)
    V = strip(0.); m = len(V)//4; F = [(i*4+j, i*4+(j+1) % 4, i*4+4+(j+1) % 4, i*4+4+j) for i in range(m-1) for j in range(4)]+[(0, 1, 2, 3)[::-1], tuple(range(4*m-4, 4*m))]
    sp = obj_from('Mainspring', V+np.array([CG[0], 0, CG[1]]), F, clock, [M['spring']], recalc=True, smooth=40); add(sp); sp.shape_key_add(name='Basis'); sk = sp.shape_key_add(name='Unwind'); V2 = strip(math.radians(20))+np.array([CG[0], 0, CG[1]]); sk.data.foreach_set('co', V2.astype(np.float32).ravel()); sk.slider_max = 1; sk.slider_min = -1
    # --- intermediate arbor: 6-leaf steel pinion (full width) + 46-tooth wheel
    ai = A['Arbor_intermediate']; add(prism('Intermediate_pinion_6L', [G.pinion(6, 60, b1+math.pi)], -1.75, 5.75, clock, M['steel']), ai)
    add(prism('Intermediate_wheel_46T', [G.wheel(46, b2), circle(0, 0, .8, 20)], -3.9, -3.1, clock, M['dsteel']), ai)
    add(lathe('Intermediate_arbor', [(0, -7.0), (.5, -7.0), (.55, -5.8), (.8, -5.7), (.8, -4.3), (1.5, -4.3), (1.5, -3.88), (.82, -3.88), (.82, -3.12), (1.9, -3.12), (1.9, -2.7), (.8, -2.7), (.8, 5.7), (.55, 5.8), (.5, 7.0), (0, 7.0)], clock, M['steel'], n=28), ai)
    # --- rear axle gears
    ar = A['Axle_rear']; add(prism('Axle_brass_pinion_8L', [G.pinion(8, 46, b2+math.pi), circle(0, 0, .97, 24)], -4.65, -2.3, clock, M['brass']), ar)
    add(prism('Axle_wheel_40T', [G.wheel(40, b3), circle(0, 0, .97, 24)], -5.6, -4.8, clock, M['dsteel']), ar); add(lathe('Axle_wheel_hub', [(.97, -4.82), (2.3, -4.82), (2.3, -4.6), (.97, -4.6)], clock, M['brass'], n=32, closed=True), ar)
    # --- governor: fluted pinion, friction drum
    av = A['Arbor_governor']; add(prism('Governor_pinion_6L', [G.pinion(6, 40, b3+math.pi)], -5.65, 5.6, clock, M['steel']), av)
    add(lathe('Governor_arbor', [(0, -7.0), (.45, -7.0), (.5, -5.8), (.8, -5.72), (.8, 5.68), (.5, 5.8), (.45, 7.0), (0, 7.0)], clock, M['steel'], n=24), av)
    add(lathe('Governor_drum', [(.8, -.9), (2.45, -.9), (2.7, -.7), (2.7, 2.6), (2.45, 2.8), (2.2, 2.8), (2.2, -.3), (.8, -.3)], clock, M['dsteel'], n=48, closed=True), av)
    # brake: spring-steel shoe over the drum on a flat arm turned by the start/stop lever
    cv = np.array(CV); sh = [(cv[0]+3.05*math.cos(a), cv[1]+3.05*math.sin(a)) for a in np.linspace(math.radians(25), math.radians(150), 16)]; sh = np.array([(-17.6, 12.2), (-18.9, 11.1)]+sh+[(-26.2, 11.6), (-26.0, 13.6), (-25.4, 15.0)])
    sec = rect(-1.6, -.17, 1.6, .17); add(sweep('Brake_shoe', np.c_[sh[:, 0], np.full(len(sh), .95), sh[:, 1]], sec, clock, M['dsteel'], up=(0, 1, 0)) if False else ribbon('Brake_shoe', sh, -.7, 2.4, .34, clock, M['dsteel']))
    # ================================================================== FRAME
    pc = [(-29.0, FY), (FF, FY), (FF, -FY), (FR, -FY), (FR, FY+.86), (-26.6, FY+.86)]; path = fillet(pc, 1.1, 5); sL = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    def fmap(p, v): x = np.interp(p, sL, path[:, 0]); y = np.interp(p, sL, path[:, 1]); x = x+np.where(p < 0, p, 0)+np.where(p > sL[-1], p-sL[-1], 0); return np.c_[x, y, v]
    def pos(x, y): i = segdist_param(path, sL, (x, y)); return i
    pL = lambda x: pos(x, FY); pRr = lambda x: pos(x, -FY); pB = lambda y: pos(FR, y); e = sL[-1]
    out = np.array([(0, FB), (pL(-.9), FB), (pL(-.9), .55), (pL(-.55), .9), (pL(4.05), .9), (pL(4.4), .55), (pL(4.4), FB), (e-1.2, FB), (e, FB+1.2), (e, 11), (e-2.6, 12), (e-4.2, 12), (e-4.2, FT), (0, FT)])
    holes = [circle(pL(WB2), 0, 1.4, 24), circle(pL(-WB2), 0, 1.1, 24), circle(pL(CG[0]), CG[1], 2.02, 28), circle(pL(CB[0]), CB[1], .58, 16), circle(pL(CV[0]), CV[1], .53, 16), circle(pL(-25.0), 15.0, .85, 18),
             circle(pRr(WB2), 0, 1.4, 24), circle(pRr(-WB2), 0, 1.1, 24), circle(pRr(CG[0]), CG[1], 1.02, 20), circle(pRr(CB[0]), CB[1], .58, 16), circle(pRr(CV[0]), CV[1], .53, 16), circle(pB(1.2), 2.6, .8, 18), rrect(pB(-.2), 9.0, pB(-.2)+2.0, 14.2, .3)]
    for x in (-4.0, 5.5): c = pRr(x); holes.append(np.r_[[(c-2.4, 17.6), (c-2.4, 16.6)], [(c+2.4*math.cos(t), 16.6+1.45*math.sin(t)) for t in np.linspace(math.pi, 2*math.pi, 12)][1:], [(c+2.4, 17.6)]])
    fr = sheet('Frame', [out[::1]]+holes, fmap, .8, frame, [M['frame']], gu=[u for u in sL[1:-1]], flip=True, smooth=30); add(fr)
    for i, x in enumerate((-4.0, 5.5)): add(prism('Frame_tab_%d' % (i+1), [np.r_[[(x-1.9, 17.9)], [(x+1.9*math.cos(t), 16.8+1.3*math.sin(t)) for t in np.linspace(math.pi, 2*math.pi, 12)], [(x+1.9, 17.9)]]], -7.9, -7.35, frame, M['steel']))
    ft = lambda u, v: np.c_[*[np.interp(u, fs, fp[:, i]) for i in (0, 1)], v]; fp = fillet([(6.4, FY), (4.42, FY), (4.42, 1.1)], .9, 5); fs = np.r_[0, np.cumsum(np.linalg.norm(np.diff(fp, axis=0), axis=1))]
    add(sheet('Spring_anchor_flap', [np.array([(1.0, FB), (fs[-1]-.5, FB), (fs[-1], FB+.5), (fs[-1], .4), (fs[-1]-.5, .9), (1.0, .9)])], ft, .8, frame, [M['frame']], gu=fs[1:-1], flip=False))
    xe, ze = V[-4:, 0].mean()+CG[0], V[-4:, 2].mean()+CG[1]; hook = np.array([(xe+.5, ze+.01), (xe-.35, ze-.02), (xe-.38, -2.6)]); add(ribbon('Mainspring_outer_hook', fillet(hook, .4, 4), 1.3, 5.0, .3, clock, M['spring']))
    add(ribbon('Frame_rear_bright_tab', fillet([(-29.55, 14.4), (-29.0, 13.3), (-28.6, 10.6)], .4, 4), -1.8, -.4, .4, frame, M['steel']))
    # ================================================================== RUNNING GEAR
    axp = lambda mid: [(0, -15.3), (.75, -15.3), (.95, -15.1), (.95, -6.3), (mid, -6.0), (mid, 6.0), (.95, 6.3), (.95, 15.1), (.75, 15.3), (0, 15.3)]           # axle ends sit inside the hollow hubs
    add(lathe('Front_axle', axp(1.3), run, M['steel'], n=36), A['Axle_front']); add(lathe('Rear_axle', axp(.95), run, M['steel'], n=36), ar)
    w0 = wheel_mesh('Wheel_master', run, M['lead'])
    for nm, ax, sgn, ph in (('Wheel_front_left', 'Axle_front', 1, 9), ('Wheel_front_right', 'Axle_front', -1, 27), ('Wheel_rear_left', 'Axle_rear', 1, 16), ('Wheel_rear_right', 'Axle_rear', -1, 3)):
        w = bpy.data.objects.new(nm, w0.data.copy()); w.data.name = nm; run.objects.link(w)
        if sgn < 0: xform(w, Matrix.Rotation(math.pi, 4, 'Z'))
        rotY(w, ph); add(w, A[ax])
    me = w0.data; bpy.data.objects.remove(w0); bpy.data.meshes.remove(me)
    # key ------------------------------------------------------------------
    hub = lathe('Winding_key', [(0, 24.8), (2.7, 24.8), (3.0, 25.1), (3.0, 29.2), (2.5, 30.0), (0, 30.0)], clock, M['keylead'], n=40); parts = []
    for s_ in (1, -1):
        parts.append(prism('w', [catmull(np.array([(0, 25.6), (2.6, 25.4), (4.4, 25.9), (6.0, 27.6), (7.8, 28.2), (9.4, 29.3), (9.75, 31.0), (8.9, 32.4), (7.3, 32.95), (5.8, 32.2), (5.1, 30.9), (3.6, 30.2), (0, 30.3)])*[s_, 1], 5, True)], -1.0, 1.0, clock, M['keylead'], axis='Z'))
        parts.append(lathe('l', [(0, -1.35), (1.7, -1.35), (2.2, -1.0), (2.35, 0), (2.2, 1.0), (1.7, 1.35), (0, 1.35)], clock, M['keylead'], axis='Z', n=28, c=(7.4*s_, 30.55, 0)))
    boolean(hub, parts); boolean(hub, [prism('n', [rrect(-1.42, -1.42, 1.42, 1.42, .2, 3)], 24, 27.4, clock, M['keylead'])], 'DIFFERENCE')
    r = hub.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = .13; r.adaptivity = 0; sm = hub.modifiers.new('s', 'SMOOTH'); sm.factor = .5; sm.iterations = 6; apply_mods(hub); finish(hub.data, 60); rotY(hub, 38+45+90); add(hub, am)
    # start/stop lever ------------------------------------------------------
    lv = fillet([(-24.0, 3.2, 13.6), (-25.0, 4.6, 15.0), (-25.0, 8.0, 15.0), (-25.6, 20.5, 13.3), (-25.8, 22.5, 8.2), (-28.9, 25.2, 2.6), (-27.5, 36.9, 6.4)], [1, 1, 2, 2.6, 4, 5, 1], 7); add(sweep('Start_stop_lever', lv, circle(0, 0, .75, 14), clock, M['dsteel']))
    add(ribbon('Brake_arm', fillet([(-26.4, 14.8), (-25.0, 16.2), (-23.2, 15.4), (-22.2, 12.05)], .8, 4), 2.6, 4.2, .5, clock, M['dsteel']))
    # ================================================================== BODY
    build_body(M, body, add)
    return root, A, O

def segdist_param(path, sL, p):
    p = np.array(p, float); a, b = path[:-1], path[1:]; ab = b-a; t = np.clip(((p-a)*ab).sum(1)/(ab**2).sum(1), 0, 1); d = np.linalg.norm(a+t[:, None]*ab-p, axis=1); i = d.argmin(); return sL[i]+t[i]*(sL[i+1]-sL[i])
def ribbon(name, path, y0, y1, t, col, mat):
    """Flat strip bent along an (x,z) path, width along Y."""
    P = np.asarray(path, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[T[:, 1], -T[:, 0]]; A, B = P+N*t/2, P-N*t/2; L = np.r_[A, B[::-1]]; m = len(P)
    V = np.r_[np.c_[L[:, 0], np.full(2*m, y0), L[:, 1]], np.c_[L[:, 0], np.full(2*m, y1), L[:, 1]]]; F = []
    for i in range(m-1): j = 2*m-1-i; F += [(i, i+1, j-1, j), (2*m+j, 2*m+j-1, 2*m+i+1, 2*m+i), (i, 2*m+i, 2*m+i+1, i+1), (j-1, 2*m+j-1, 2*m+j, j)]
    F += [(0, 2*m-1, 4*m-1, 2*m), (m-1, 3*m-1, 3*m, m)]; return obj_from(name, V, F, col, [mat], recalc=True)
def wheel_mesh(name, col, mat):
    """Cast wheel, left-hand (outside face towards +Y): tread 21.1, flange on the inner side, 9 raised curved spokes."""
    p = [(8.3, YI), (13.9, YI), (14.35, YI+.12), (RF, YI+.45), (RF, YI+.75), (14.3, YI+1.1), (12.0, YI+1.25), (11.2, YI+1.42), (10.75, YI+1.62), (RT, YI+1.95), (RT, YO-.25), (RT-.2, YO), (9.75, YO), (9.6, YO-.15), (9.35, 13.6), (8.95, 13.05), (8.3, 12.95)]
    w = lathe(name, p, col, mat, n=180, closed=True, smooth=28); ho = []
    for k in range(9):
        a0 = 2*math.pi*k/9; q = [(3.25, .13), (4.2, .19), (5.6, .235), (7.0, .255), (8.2, .262), (8.62, .235)]; up = [(r*math.cos(a0+t+.05*(r-3)), r*math.sin(a0+t+.05*(r-3))) for r, t in q]; dn = [(r*math.cos(a0-t+.05*(r-3)), r*math.sin(a0-t+.05*(r-3))) for r, t in q[::-1]]; ho.append(catmull(np.array(dn+up), 4, True))
    web = prism('web', [circle(0, 0, 8.9, 120)]+ho, YI+.05, YI+1.15, col, mat); pr = [web, lathe('hub', [(.95, YI-1.2), (1.75, YI-1.2), (2.0, YI-.9), (2.3, YI+.3), (3.35, YI+1.0), (2.75, 14.4), (2.05, 16.3), (1.8, 16.75), (1.15, 16.75), (.95, 16.5)], col, mat, n=48, closed=True)]
    for k in range(9):
        a0 = 2*math.pi*(k+.5)/9; V, F = [], []; R = np.linspace(1.6, 9.45, 12)
        for r in R:
            a = a0+.05*(r-3); u = (r-1.6)/7.85; top = 15.3-2.0*u+.9*max(0, u-.8)/.2*.6; hw = .62*(1-.25*u); c, s = math.cos(a), math.sin(a)
            for y, h in ((YI+.6, hw*1.25), (YI+.6, -hw*1.25), (top-.25, -hw*.55), (top, -hw*.2), (top, hw*.2), (top-.25, hw*.55)): V.append((r*c-h*s, y, r*s+h*c))
        F = [(i*6+j, i*6+(j+1) % 6, i*6+6+(j+1) % 6, i*6+6+j) for i in range(11) for j in range(6)]+[tuple(range(6)), tuple(range(66, 72))]; pr.append(obj_from('sp', V, F, col, [mat], recalc=True))
    return boolean(w, pr, smooth=30)

# ---------------------------------------------------------------------------- tin body
def section():
    """Boiler half section, arc length from top centre -> (y,z); lower flanks taper in to the footplate."""
    a = np.linspace(0, math.pi/2, 40); P = np.c_[RB*np.sin(a), ZB+RB*np.cos(a)]; t = np.linspace(0, 1, 22)[1:, None]; B = (1-t)**2*np.array([[RB, ZB]])+2*t*(1-t)*np.array([[RB, 28.]])+t*t*np.array([[13.6, ZT]]); return np.r_[P, B]
SEC = section(); SS = np.r_[0, np.cumsum(np.linalg.norm(np.diff(SEC, axis=0), axis=1))]
roofz = lambda y: 58.0-.0114*y*y
def build_body(M, col, add):
    # boiler wrapper -------------------------------------------------------
    HG = SS[-1]; XC, RC = 35.8, 5.8
    def bm(u, v): s = np.abs(v); return np.c_[u, -np.sign(v)*np.interp(s, SS, SEC[:, 0]), np.interp(s, SS, SEC[:, 1])]
    hole = np.array([(XC+(RC-.15)*math.cos(t), RB*math.asin((RC-.15)*math.sin(t)/RB)) for t in np.linspace(0, 2*math.pi, 40, endpoint=False)])
    uvb = lambda u, v: np.c_[(u-XB0)/(XB1-XB0), 1-(39.8+np.clip(v, -39.75, 39.75))/79.6]
    gv = [s*k for k in SS[1:-1:1] for s in (1, -1)]+[0]
    add(sheet('Boiler', [rect(XB0, -HG, XB1-.35, HG), hole], bm, .32, col, [M['boiler'], M['dark']], gv=gv, uv=uvb, flip=True))
    # chimney --------------------------------------------------------------
    zb = ZB+math.sqrt(RB**2-RC**2)-.9; ch = lathe('Chimney', [(RC-.33, zb), (RC, zb), (RC, 58.85), (RC-.16, 59.05), (RC-.33, 58.85)], col, M['black'], 'Z', 72, (XC, 0, 0), closed=True)
    add(ch); add(prism('Chimney_seam', [rect(XC-RC-.09, -.5, XC-RC+.1, .5)], zb+1.6, 58.6, col, M['black'], 'Z'))
    # smokebox front: embossed ring, 13 rivets, raised monogram --------------
    R2 = 16.95; k = R2/RB; O = np.array([(y*k, ZB+(z-ZB)*k if z > ZB else z) for y, z in SEC]); O = np.r_[O, (O*[-1, 1])[::-1][:-1]]; O[:, 1] = np.maximum(O[:, 1], ZT+.02); O = O[::-1]
    O = O[:-1] if np.allclose(O[0], O[-1]) else O; O = np.roll(O, -int(np.argmin(np.abs(O[:, 0])+(O[:, 1] > ZB)*99)), 0); hit = np.where((np.abs(O[:, 0]+.1) < 1.75) & (O[:, 1] > 45))[0]; sg = np.sign(O[hit[0]-1, 0])
    e0, e1 = (1.5, -1.7) if sg > 0 else (-1.7, 1.5); zt = ZB+math.sqrt(R2**2-1.6**2); O = np.r_[O[:hit[0]], [(e0, zt), (e0, 48.7), (e1, 48.7), (e1, zt)], O[hit[-1]+1:]]        # notch at the top
    mk = lambda *p: catmull(np.array([(-14+x/40, 47-y/40) for x, y in p]), 5)
    strokes = [mk((200, 510), (250, 440), (330, 375), (410, 325), (480, 312), (545, 305)), mk((350, 400), (430, 370), (500, 345), (590, 345), (650, 365), (655, 400)), mk((200, 520), (260, 600), (330, 670), (370, 710)), mk((400, 440), (390, 600), (380, 740), (370, 820)), mk((470, 240), (540, 215), (610, 235), (660, 300), (650, 360)), mk((380, 235), (415, 320)),
               mk((640, 515), (730, 400), (825, 460)), mk((490, 440), (495, 540), (440, 555)), mk((560, 540), (640, 590), (690, 660), (670, 720)), mk((430, 690), (460, 745), (560, 770), (680, 755), (740, 700), (800, 670)), mk((740, 570), (790, 600), (850, 575))]
    riv = [(-12.75, 40.9), (-9.25, 45.75), (-4, 46.75), (2, 47.5), (7.1, 45), (11.4, 40.75), (13.4, 35.4), (-14.25, 29.5), (-12, 25.25), (11.5, 25), (6.75, 21.5), (.5, 21.25), (-6.5, 21.5)]
    def emb(y, z):
        P = np.c_[y, z]; h = .5*np.clip(1-((np.hypot(y, z-33.4)-11.6)/.62)**2, 0, 1)
        for a, b in riv: h = np.maximum(h, .55*np.sqrt(np.clip(1-((y-a)**2+(z-b)**2)/.8**2, 0, 1)))
        d = np.min([segdist(P, s, False) for s in strokes], 0); return np.maximum(h, .5*np.clip(1-(d/.55)**2, 0, 1))
    st = .24; g = np.stack(np.meshgrid(np.arange(-16.8, 16.8, st), np.arange(ZT, 51, st)), -1).reshape(-1, 2); g[:, 0] += (np.round(g[:, 1]/st) % 2)*st/2; g = g[inside(g, [O])]; g = g[segdist(g, O) > .16]
    add(sheet('Smokebox_front', [O], lambda u, v: np.c_[XB1+emb(u, v), u, v], .35, col, [M['black']], pts=g, smooth=60))
    add(ribbonx('Smokebox_front_rim', O, XB1-1.25, XB1-.05, .33, col, M['black']))
    add(ribbon('Smokebox_top_tab', fillet([(XB1-3.2, 50.35), (XB1-.2, 50.35), (XB1+.5, 48.6)], .5, 4), -1.35, 1.15, .35, col, M['black']))
    # footplate --------------------------------------------------------------
    x0, x1, w = -61.7, 55.9, 18.6; sd, fd, rd = 4.8, 6.4, 4.1; r = .7; q = r*math.pi/2-2*r   # bend allowance (flat pattern is shorter than the square corner)
    def fold(s, e):   # returns in-plane position and drop for distance s measured on the flat pattern, edge at e
        a = np.abs(s)-(e-r); t = np.clip(a/r, 0, math.pi/2); d = np.maximum(a-r*math.pi/2, 0); return np.sign(s)*np.where(a > 0, e-r+r*np.sin(t), np.abs(s)), np.where(a > 0, r-r*np.cos(t)+d, 0)
    cx, hx = (x0+x1)/2, (x1-x0)/2
    def fm(u, v): X, dz = fold(u-cx, hx); Y, dy = fold(v, w); return np.c_[X+cx, Y, ZT-dz-dy]
    S, Fd, Rd = w+sd+q, x1+fd+q, x0-rd-q; j = .25
    prof = [(x1-j, -w+j), (Fd, -w+j), (Fd, w-j), (x1-j, w-j), (x1-j, w+fd+q-.3), (x1-1.2, w+fd+q), (x1-6.2, w+fd+q), (x1-7.4, S)]+[(CG[0]+4.3*math.cos(t), S-((CG[1]+4.3*math.sin(t))-(ZT-sd))) for t in np.linspace(math.asin(1.3/4.3)+.001, math.pi-math.asin(1.3/4.3)-.001, 18)]+[(x0+j, S), (x0+j, w-j), (Rd, w-j)]
    tail = [(Rd, 7.8), (x0-1.4, 7.2), (x0-1.2, 6.8), (x0-1.2, 4.2), (Rd, 3.8)]          # open notch beside the coupling
    L = np.array(prof+tail+[(Rd, -w+j), (x0+j, -w+j), (x0+j, -S), (x1-7.4, -S), (x1-6.2, -w-fd-q), (x1-1.2, -w-fd-q), (x1-j, -w-fd-q+.3)])
    hl = [rect(FR+.9, -5.7, FF-1.0, 5.7), np.array([(x0-.1, 3.25), (x0-.1, -3.3), (x0-.9, -3.6), (x0-.9, -8.4), (x0-1.3, -8.9), (x0-2.3, -8.9), (x0-2.7, -8.4), (x0-2.7, -.5), (x0-1.9, 3.25)]), rrect(42.5, -6.8, 43.3, -2.8, .2), rrect(33.0, 9.5, 33.8, 13.0, .2), rrect(29.5, -13.2, 32.5, -10.4, .3)]
    L2 = L; gx = [cx+s*(hx-r+r*t) for t in np.linspace(0, math.pi/2, 6) for s in (1, -1)]; gy = [s*(w-r+r*t) for t in np.linspace(0, math.pi/2, 6) for s in (1, -1)]
    add(sheet('Footplate', [L2]+hl, fm, .35, col, [M['foot'], M['black']], gu=gx, gv=gy, smooth=30))
    # boiler tabs under the floor, split round tab at front right
    add(prism('Boiler_tab_front', [rrect(42.7, -6.4, 43.1, -3.2, .15)], 18.0, 20.2, col, M['steel'], 'Z')); add(prism('Boiler_tab_left', [rrect(33.2, 9.8, 33.6, 12.7, .15)], 18.4, 20.2, col, M['steel'], 'Z'))
    st = prism('Split_tab', [circle(31, -11.8, 1.9, 28), rrect(30.8, -14.2, 31.2, -11.2, .1)] if False else [circle(31, -11.8, 1.9, 28)], 19.0, 19.35, col, M['rusty'], 'Z'); boolean(st, [prism('c', [rect(30.85, -14, 31.15, -11.2)], 18, 20, col, None, 'Z')], 'DIFFERENCE'); add(st)
    # coupling tongue ---------------------------------------------------------
    cp = fillet([(-46.6, 19.42), (-60.6, 19.42), (-68.3, 19.75), (-65.1, .9)], [1, 3, 2.0, 1], 8); cs = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cp, axis=0), axis=1))]; e = cs[-1]
    tl = np.r_[[(0, -1.1), (1.8, -3.0)], [(e-2.2+2.2*math.sin(t), -3+2.2-2.2*math.cos(t)) for t in np.linspace(0, math.pi/2, 8)], [(e-2.2+2.2*math.cos(t), 3-2.2+2.2*math.sin(t)) for t in np.linspace(0, math.pi/2, 8)], [(1.8, 3.0), (0, 1.1)]]
    add(sheet('Coupling_tongue', [tl], lambda u, v: np.c_[np.interp(u, cs, cp[:, 0]), v, np.interp(u, cs, cp[:, 1])], .9, col, [M['rusty']], gu=cs[1:-1], flip=True))
    rv = lambda nm, x, y, z, r, m, up=1: add(lathe(nm, [(0, z-.5*up), (r*.6, z-.5*up), (r*.6, z), (r, z), (r*.9, z+.3*up), (r*.5, z+.55*up), (0, z+.62*up)], col, m, 'Z', 28, (x, y, 0)))
    rv('Coupling_rivet_top', -48.6, 0, ZT, 1.6, M['rusty']); rv('Coupling_rivet_under', -48.6, 0, 18.2, 1.3, M['rusty'], -1)
    # cab front wall -----------------------------------------------------------
    XF = XB0; W = 19.24; RC2 = .8; yy = np.linspace(-(W-RC2), W-RC2, 33); zt = roofz(yy)-.4
    F = np.r_[[(-(W-RC2), ZT+.02), (-8.0, ZT+.02), (-7.2, ZT+1.3), (6.8, ZT+1.3), (7.6, ZT+.02), (W-RC2, ZT+.02)], np.c_[yy, zt][::-1]]
    ho = [rrect(-15.7, 29.5, -14.4, 35.0, .25), rrect(14.4, 29.5, 15.7, 35.0, .25), np.r_[[(2.6*math.cos(t), 48.9+1.7*math.sin(t)) for t in np.linspace(math.pi, 2*math.pi, 14)]]]
    add(sheet('Cab_front', [F]+ho, lambda u, v: np.c_[np.full(len(u), XF), u, v], .32, col, [M['cabF'], M['dark']], uv=lambda u, v: np.c_[(u+19.3)/38.6, (v-17)/41.5]))
    for s in (1, -1): add(ribbonx('Boiler_tab_cab_%s' % ('L' if s > 0 else 'R'), np.array([(s*14.75, 30.0), (s*14.6, 34.5)]), XF-2.4, XF+.2, .3, col, M['black'], closed=False))
    add(prism('Boiler_tab_cab_top', [np.r_[[(2.2*math.cos(t), 48.75+1.4*math.sin(t)) for t in np.linspace(math.pi, 2*math.pi, 14)]]], XF-1.0, XF-.65, col, M['black'], 'X'))
    # cab sides ---------------------------------------------------------------
    win = catmull(np.array([(-68+x/20, 55-y/20) for x, y in [(177, 122), (205, 119), (240, 122), (290, 138), (325, 165), (343, 200), (346, 235), (338, 275), (318, 308), (285, 335), (240, 358), (205, 372), (178, 384)]]), 5); win = np.r_[win, dens([win[-1], win[0]], 1.2, False)[1:-1]]
    def grow(L, d): t = np.roll(L, -1, 0)-np.roll(L, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.c_[t[:, 1], -t[:, 0]]; s = np.sign(((L-L.mean(0))*n).sum(1).mean()); return L+n*s*d
    ring = np.concatenate([dens(grow(win, d), .35) for d in (.3, .6, .9, 1.2)]); XT = -59.3; rr = 1.2
    for side, s in (('Left', 1), ('Right', -1)):
        def cm(u, v, s=s):
            a = np.clip((XT-u)/rr, 0, None); b = np.clip((u-(XF-RC2))/RC2, 0, math.pi/2); x = np.where(u < XT, XT-rr*np.sin(a), np.where(u > XF-RC2, XF-RC2+RC2*np.sin(b), u)); y = np.where(u < XT, W-rr+rr*np.cos(a), np.where(u > XF-RC2, W-RC2+RC2*np.cos(b), W))
            d = segdist(np.c_[u, v], win); y = y+np.where(inside(np.c_[u, v], [grow(win, 1.35)]), .75*np.clip(1-d/1.25, 0, 1)**1.5, 0); return np.c_[x, s*y, v]
        xr = XT-rr*math.radians(300); zt = float(roofz(W))-.45; L = np.array([(xr, 17.9), (XF-3, 17.2), (XF, 17.2), (XF, ZT-.1), (XF+RC2*.57, ZT), (XF+RC2*.57, zt), (xr, zt)]); f = 1 if s > 0 else 0
        T = 'cabL' if s > 0 else 'cabR'; uv = (lambda u, v: np.c_[(-27.2-u)/34.5, (v-17)/36.5]) if s > 0 else (lambda u, v: np.c_[(u+61.7)/34.5, (v-17)/36.5])
        add(sheet('Cab_side_%s' % side.lower(), [L, win], cm, .32, col, [M[T], M['dark']], gu=[XT-rr*math.radians(a) for a in range(0, 300, 15)]+[XF-RC2+RC2*math.radians(a) for a in range(0, 90, 15)], pts=ring, uv=uv, flip=s > 0, smooth=40))
    # roof ----------------------------------------------------------------------
    ys = np.linspace(0, 19.5, 40); P = [(y, roofz(y)) for y in ys]; sl = math.atan(2*.0114*19.5); r = .95; c = (19.5-r*math.sin(sl), roofz(19.5)-r*math.cos(sl))
    P += [(c[0]+r*math.sin(a), c[1]+r*math.cos(a)) for a in np.linspace(sl, math.radians(94), 9)[1:]]; y_, z_ = P[-1]; P += [(y_-.02, z_-.9), (y_-.05, 51.2)]+[(y_-.05-.35+.35*math.cos(a), 51.2-.35*math.sin(a)) for a in np.linspace(0, math.pi, 7)[1:]]+[(y_-.75, 52.0)]
    P = np.array(P); ps = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; HR = ps[-1]; X0, X1 = -69.0, -24.6
    s162 = np.interp(16.2, P[:40, 0], ps[:40]); ridge = lambda d, w, h: h*np.exp(-(d/w)**2)
    def rh(u, v): a = np.abs(v); core = a < s162; h = np.max([ridge(u-x, .32, .42) for x in (-58., -46.8, -35.6)], 0)*(a < s162+.3)+ridge(a-s162, .32, .4)+ridge(u-(X0+.7), .45, .45)*(a < s162+3)+ridge(u-(X1-.6), .4, .3)*(a < s162+3); return np.minimum(h, .5)
    def rm(u, v): a = np.abs(v); y = np.interp(a, ps, P[:, 0]); z = np.interp(a, ps, P[:, 1]); d = .05; ty = np.interp(a+d, ps, P[:, 0])-np.interp(a-d, ps, P[:, 0]); tz = np.interp(a+d, ps, P[:, 1])-np.interp(a-d, ps, P[:, 1]); l = np.maximum(np.hypot(ty, tz), 1e-9); h = rh(u, v); return np.c_[u, np.where(v < 0, -1, 1)*(y-tz/l*h), z+ty/l*h]
    ux = [X0+.02]+[x+d for x in (-58., -46.8, -35.6) for d in (-.6, -.35, -.18, 0, .18, .35, .6)]+[X0+.7+d for d in (-.5, -.25, 0, .25, .5, .9)]+[X1-.6+d for d in (-.4, -.2, 0, .2, .45)]
    vv = [s*x for x in list(ps[1:-1:2])+list(ps[40:-1])+[s162+d for d in (-.6, -.35, -.18, .001, .18, .35, .6)] for s in (1, -1)]+[0]; vv = sorted(set(np.round(vv, 4))); se = float(np.interp(1e9, ps, ps)); s_e = ps[45]
    tabs = [rrect(x-1.95, s*s_e-.45, x+1.95, s*s_e+.45, .15) if s > 0 else rrect(x-1.95, -s_e-.45, x+1.95, -s_e+.45, .15) for x in (-54.5, -35.5) for s in (1, -1)]
    add(sheet('Cab_roof', [rrect(X0, -HR, X1, HR, .8)]+tabs, rm, .35, col, [M['roof'], M['dark']], gu=ux, gv=vv, smooth=50))
    for i, x in enumerate((-54.5, -35.5)):
        for s in (1, -1):
            tp = fillet([(y_-.75, 52.6), (y_-.35, 53.35), (y_+.28, 53.25), (y_+.34, 50.6)], [.3, .3, .5, .3], 4); ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(tp, axis=0), axis=1))]; E = ln[-1]
            sh = np.r_[[(-1.8, 0), (1.8, 0), (1.8, E-1.2)], [(1.8*math.cos(t), E-1.2+1.2*math.sin(t)) for t in np.linspace(0, math.pi, 12)][1:-1], [(-1.8, E-1.2)]]
            add(sheet('Roof_tab_%d%s' % (i+1, 'L' if s > 0 else 'R'), [sh], lambda u, v, s=s, x=x: np.c_[x+u, s*np.interp(v, ln, tp[:, 0]), np.interp(v, ln, tp[:, 1])], .32, col, [M['steel']], gv=ln[1:-1], flip=s < 0))
def ribbonx(name, path, x0, x1, t, col, mat, closed=True):
    """Thin band following a (y,z) outline, width along X; thickness goes inwards."""
    P = np.asarray(path, float); T = (np.roll(P, -1, 0)-np.roll(P, 1, 0)) if closed else np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[T[:, 1], -T[:, 0]]
    if closed and ((P-P.mean(0))*N).sum() < 0: N = -N
    Q = P-N*t; m = len(P); V = [(x, *p) for x, A in ((x0, P), (x1, P), (x1, Q), (x0, Q)) for p in A]; F = []
    for i in range(m if closed else m-1): j = (i+1) % m; F += [(a*m+i, a*m+j, (a+1) % 4*m+j, (a+1) % 4*m+i) for a in range(4)]
    if not closed: F += [(0, m, 2*m, 3*m), (m-1, 4*m-1, 3*m-1, 2*m-1)]
    return obj_from(name, V, F, col, [mat], recalc=True)
