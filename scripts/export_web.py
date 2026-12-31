"""Write the parts of loco_37_clockwork.blend as light meshes for the website:
blender -b loco_37_clockwork.blend --python scripts/export_web.py      (does not change the .blend)
Positions are in mm in the loco's own frame (track parts: one module's frame), relative to each part's turning centre."""
import bpy, os, sys, json, base64, math, numpy as np
from mathutils import Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE); OUT = os.path.join(ROOT, 'website', 'model')
import blkit as K, build_loco as BL
D = bpy.data; root = D.objects['LOCO']; root['travel'] = 0.; root.animation_data.action = None; bpy.context.scene.frame_set(1); root.update_tag(); bpy.context.view_layer.update()
assert abs(root.location.x) < 1e-6
BUDGET = {'Winding_key': 6000, 'Smokebox_front': 17000, 'Cab_roof': 7000, 'Wheel_front_left': 9000, 'Track_module_ballast_1': 26000, 'Track_module_sleepers_1': 14000}
FLAT = {'Track_module_ballast_1'}
MAT = {'Litho boiler': 'boiler', 'Litho cab left': 'cabL', 'Litho cab right': 'cabR', 'Litho cab front': 'cabF', 'Black tinplate': 'black', 'Black tinplate, dusty': 'foot', 'Black tinplate, worn roof': 'roof', 'Black tinplate, inside': 'dark',
       'Frame steel': 'frame', 'Steel': 'steel', 'Oiled steel': 'dsteel', 'Brass': 'brass', 'Spring steel': 'spring', 'Rusty steel': 'rusty', 'Cast lead alloy': 'lead', 'Cast lead alloy, key': 'keylead', 'Creosoted sleeper': 'wood', 'Ballast stone': 'gravel', 'Rail steel': 'rail', 'Joiner key': 'key3d'}
def mesh(o, rel, pivot):
    n = o.name; md = None; dec = n in BUDGET
    if dec:
        me0 = o.data; ob = D.objects.new('tmp_'+n, me0.copy()); bpy.context.scene.collection.objects.link(ob); me0.calc_loop_triangles(); r = BUDGET[n]/len(me0.loop_triangles)
        if r < 1: md = ob.modifiers.new('d', 'DECIMATE'); md.ratio = r; md.use_collapse_triangulate = True
        bpy.context.view_layer.update(); me = D.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); D.objects.remove(ob)
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38))
    else: me = o.data
    me.calc_loop_triangles(); nl, nv, nt = len(me.loops), len(me.vertices), len(me.loop_triangles)
    co = np.empty(nv*3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', vi)
    cn = np.empty(nl*3, np.float32); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3); tl = np.empty(nt*3, np.int32); me.loop_triangles.foreach_get('loops', tl); tm = np.empty(nt, np.int32); me.loop_triangles.foreach_get('material_index', tm)
    R = np.array(rel); co = co@R[:3, :3].T+R[:3, 3]-np.array(pivot); cn = cn@np.linalg.inv(R[:3, :3]); lo, hi = co.min(0), co.max(0); sz = np.maximum(hi-lo, 1e-6)
    q = np.round((co-lo)/sz*65535).astype(np.int64); N = np.round(cn/np.maximum(np.linalg.norm(cn, axis=1), 1e-9)[:, None]*127).astype(np.int64)
    flat = n in FLAT; cols = [q[vi]]+([] if flat else [N]); uv = None
    if me.uv_layers and not flat: uv = np.empty(nl*2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = np.round(np.clip(uv.reshape(-1, 2), 0, 1)*65535).astype(np.int64); cols.append(uv)
    key = np.concatenate(cols, 1); u, inv = np.unique(key[tl], axis=0, return_inverse=True); inv = inv.ravel(); order = np.argsort(tm, kind='stable'); idx = inv.reshape(-1, 3)[order]; tm = tm[order]
    ok = (idx[:, 0] != idx[:, 1]) & (idx[:, 1] != idx[:, 2]) & (idx[:, 0] != idx[:, 2]); idx, tm = idx[ok], tm[ok]
    # reorder vertices by first use (better cache use and better compression)
    f = idx.ravel(); _, first = np.unique(f, return_index=True); new = f[np.sort(first)]; remap = np.empty(len(u), np.int64); remap[new] = np.arange(len(new)); u = u[new]; idx = remap[idx]
    b = u[:, :3].astype('<u2').tobytes()
    if not flat: b += u[:, 3:6].astype('i1').tobytes()
    if uv is not None: b += b'\0'*(-len(b) % 2)+u[:, 6:8].astype('<u2').tobytes()
    b += b'\0'*(-len(b) % 4); wide = len(u) > 65535; b += idx.astype('<u4' if wide else '<u2').tobytes(); b += b'\0'*(-len(b) % 4)
    names = [MAT[m.name] if m else MAT[o.data.materials[0].name] for m in o.data.materials]; g = []
    for m in range(len(names)):
        w = np.where(tm == m)[0]
        if len(w): g.append([int(w[0])*3, len(w)*3, names[m]])
    r3 = lambda a: [round(float(x), 5) for x in a]
    return dict(v=len(u), i=int(idx.size), w=int(wide), flat=int(flat), uv=int(uv is not None), lo=r3(lo), sz=r3(sz), g=g, p=r3(pivot)), b
PIV = {'Axle_front': (BL.WB2, 0, 0), 'Axle_rear': (-BL.WB2, 0, 0), 'Arbor_main': (*BL.CG[:1], 0, BL.CG[1]), 'Arbor_intermediate': (BL.CB[0], 0, BL.CB[1]), 'Arbor_governor': (BL.CV[0], 0, BL.CV[1])}
LEV = (-25.0, 0, 15.0)     # the start/stop lever turns in this hole of the frame
def write(fn, objs, rel=None):
    info, blob, tri = {}, b'', 0
    for o in objs:
        if o.name in ('Mainspring', 'Wheel_front_right', 'Wheel_rear_left', 'Wheel_rear_right'): continue      # spring is drawn by the page, wheels share one mesh
        pv = PIV.get(o.parent.name, (0, 0, 0)) if o.parent else (0, 0, 0)
        if o.name in ('Start_stop_lever', 'Brake_arm', 'Brake_shoe'): pv = LEV
        m, b = mesh(o, (rel or root.matrix_world).inverted()@o.matrix_world, pv); m['o'] = len(blob); blob += b; info[o.name.replace('_1', '') if o.name.startswith('Track') else o.name.replace('_in_place', '')] = m; tri += m['i']//3
    open(os.path.join(OUT, fn), 'w').write('MODEL.add(%s,"%s");\n' % (json.dumps(info, separators=(',', ':')), base64.b64encode(blob).decode())); print('%-14s %3d meshes %7d triangles %6.0f KB' % (fn, len(info), tri, os.path.getsize(os.path.join(OUT, fn))/1024))
C = lambda n: [o for o in D.collections[n].objects if o.type == 'MESH']
write('clockwork.js', C('Clockwork')+C('Frame')+C('Wheels and axles')); write('body.js', C('Tin body'))
T = D.objects['Track_module_ballast_1'].matrix_world; tr = [D.objects['Track_module_%s_1' % s] for s in ('ballast', 'sleepers', 'rails')]
key, plug = D.objects['Joiner_key'], D.objects['End_plug']; key.location = plug.location = T.translation; bpy.context.view_layer.update(); write('track.js', tr+[key, plug], T.copy())
# bend lines, so the page can fold the frame and roll the boiler from the flat
pc = [(-29.0, BL.FY), (BL.FF, BL.FY), (BL.FF, -BL.FY), (BL.FR, -BL.FY), (BL.FR, BL.FY+.86), (-26.6, BL.FY+.86)]; fp = K.fillet(pc, 1.1, 5); half = BL.SEC; full = np.r_[(half*[-1, 1])[::-1], half[1:]]
def img(f): return 'data:image/png;base64,'+base64.b64encode(open(os.path.join(ROOT, 'textures', f), 'rb').read()).decode()
r = lambda a: np.round(a, 4).tolist()
open(os.path.join(OUT, 'artwork.js'), 'w').write('MODEL.bends=%s;\nMODEL.art=%s;\n' % (json.dumps(dict(frame=r(fp), boiler=r(full)), separators=(',', ':')), json.dumps(dict(boiler=img('boiler.png'), cabL=img('cab_L.png'), cabR=img('cab_R.png'), cabF=img('cab_front.png')), separators=(',', ':'))))
print('frame path', len(fp), 'boiler path', len(full))
