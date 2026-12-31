"""Rebuild everything:  blender -b --python scripts/build_all.py      (optional env: GAUGE=28.0  NOEXPORT=1)
Writes loco_37_clockwork.blend and print/*.stl, *.3mf"""
import bpy, sys, os, math, time, numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import blkit as K, materials as MT, build_loco as BL, build_track as TR, exporters as EX
t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.name = 'Loco on track'
u = sc.unit_settings; u.system = 'METRIC'; u.scale_length = .001; u.length_unit = 'MILLIMETERS'
M = MT.library(os.path.join(ROOT, 'textures')); L = K.coll('Locomotive'); cs = [K.coll(n, L) for n in ('Tin body', 'Frame', 'Clockwork', 'Wheels and axles')]
root, A, O = BL.build(M, *cs); print('loco: %d parts, %.1fs' % (len(O), time.time()-t0))
# ---------------------------------------------------------------- track
T = K.coll('Track 520 mm'); P = K.coll('Print parts'); one, parts = TR.module(TR.TIES, 'Track_module', 7, T, P, M); LM = TR.TOTAL/TR.NMOD
for i in range(TR.NMOD):
    for o in parts:
        q = o if i == 0 else bpy.data.objects.new(o.name, o.data)
        if i: T.objects.link(q)
        q.name = '%s_%d' % (o.data.name, i+1); q.location = (-TR.TOTAL/2+i*LM, 0, 0)
tmp = K.coll('tmp'); fit, _ = TR.module(3, 'Fit_test', 11, tmp, P, M)
for o in list(tmp.objects): me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
bpy.data.collections.remove(tmp)
kk = TR.key('Joiner_key', P, M); plug = TR.key('End_plug', P, M, True); sleds = [TR.sled(g, P, M) for g in (27.5, 28., 28.5, 29.)]
for i in range(1, TR.NMOD):
    for s in (1, -1): q = bpy.data.objects.new('Joiner_key_in_place', kk.data); T.objects.link(q); q.location = (-TR.TOTAL/2+i*LM, s*TR.KY, .1)
fit.name = fit.data.name = 'Fit_test_track'; one.name = one.data.name = 'Track_module_print'; print('track: %.1fs' % (time.time()-t0))
# ---------------------------------------------------------------- set the loco on the rails and connect the motion
root['travel'] = 0.; root.id_properties_ui('travel').update(min=-190., max=200., soft_min=-190., soft_max=200., description='Distance rolled along the track in mm; wheels, gears, spring and key follow'); root.location = (0, 0, TR.ZRAIL+BL.RT)
W = 1/BL.RT; ratio = {'Axle_front': W, 'Axle_rear': W, 'Arbor_intermediate': -W*8/46, 'Arbor_main': W*8/46*6/60, 'Arbor_governor': -W*40/6}
def drive(idb, path, idx, expr):
    f = idb.driver_add(path, idx) if idx >= 0 else idb.driver_add(path); d = f.driver; d.type = 'SCRIPTED'; v = d.variables.new(); v.name = 't'; v.targets[0].id = root; v.targets[0].data_path = '["travel"]'; d.expression = expr
drive(root, 'location', 0, 't')
for n, r in ratio.items(): drive(A[n], 'rotation_euler', 1, 't * %.9f' % r)
sk = O['Mainspring'].data.shape_keys; drive(sk, 'key_blocks["Unwind"].value', -1, 't * %.9f' % (-ratio['Arbor_main']/math.radians(20)))
sc.frame_start, sc.frame_end, sc.render.fps = 1, 240, 24
for f, v in ((1, -185.), (240, 195.)): root['travel'] = v; root.keyframe_insert('["travel"]', frame=f)
# ---------------------------------------------------------------- stage, light, cameras
S = K.coll('Stage'); g = K.lathe('Table', [(0, 0), (820, 0)]+[(820+260*math.sin(t), 260-260*math.cos(t)) for t in np.linspace(.1, math.pi/2, 12)]+[(1080, 900)], S, MT.matte('Table top', [(150, 148, 144), (147, 145, 141)], .01, .7, 0.), 'Z', 96); g.location.z = -.05
w = bpy.data.worlds.new('Studio'); sc.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.62, .68, .78, 1); bg.inputs[1].default_value = .7
for n, loc, e, sz, c in (('Key light', (210, 330, 420), 2.6e6, 190, (1, .95, .88)), ('Fill light', (120, -480, 300), 1.9e6, 320, (.86, .93, 1)), ('Rim light', (-430, 120, 330), 1.3e6, 160, (1, .98, .95)), ('Top strip', (0, 0, 520), 5e5, 260, (1, 1, 1)), ('Under light', (60, 160, -380), 9e5, 240, (1, .97, .93))):
    l = bpy.data.lights.new(n, 'AREA'); l.energy = e; l.size = sz; l.color = c; o = bpy.data.objects.new(n, l); S.objects.link(o); o.location = loc; o.rotation_euler = (Vector((0, 0, 40))-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
CAMS = {'01 Front left': ((205, 285, 165), (-2, 0, 40), 62), '02 Rear right': ((-240, -270, 180), (-8, 0, 40), 62), '03 Clockwork, key side': ((70, 290, 130), (-6, 0, 32), 92), '04 Clockwork, gear side': ((-70, -270, 130), (-4, 0, 33), 92), '05 Underneath': ((-12, 62, -200), (-4, 0, 28), 56), '06 Wheel on rail': ((92, 96, 42), (20, 12, 22), 62), '07 Whole track': ((330, 520, 330), (0, 0, 14), 50), '08 Left side': ((-6, 520, 45), (-6, 0, 41), 110), '09 Print parts': ((0, 390, 420), (0, 160, 0), 60)}
for n, (l, t, f) in CAMS.items():
    c = bpy.data.cameras.new(n); c.lens = f; c.clip_start = 1; c.clip_end = 5000; o = bpy.data.objects.new(n, c); S.objects.link(o); o.location = l; o.rotation_euler = (Vector(t)-Vector(l)).to_track_quat('-Z', 'Y').to_euler()
sc.camera = bpy.data.objects['01 Front left']; sc.render.engine = 'CYCLES'; sc.cycles.samples = 128; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = 1800, 1200; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .55
# print parts: laid out beside the track, left out of the main view
one.location = (-125, 130, 0); fit.location = (62, 130, 0); kk.location = (122, 118, 0); plug.location = (127, 142, 0)
for i, o in enumerate(sleds): o.location = (-120+i*58, 200, 0)
vl = bpy.context.view_layer; vl.layer_collection.children['Print parts'].exclude = False; P.hide_render = True; vl.layer_collection.children['Print parts'].hide_viewport = True
# ---------------------------------------------------------------- checks
allo = list(O.values())+parts+[one, fit, kk, plug]+sleds; rep = {o.name: K.report(o) for o in allo}; bad = [n for n, r in rep.items() if r[0] or r[1] <= 0]; print('solids checked: %d, open or inverted: %s' % (len(rep), bad or 'none'))
for o in (one, fit, kk): print('%-20s %s mm, %.1f cm3' % (o.name, ' x '.join('%.2f' % d for d in o.dimensions), rep[o.name][1]/1000))
sc.frame_set(117); [setattr(a.spaces.active.shading, 'type', 'MATERIAL') for sr in bpy.data.screens for a in sr.areas if a.type == 'VIEW_3D']; [setattr(a.spaces.active, 'clip_end', 5000) for sr in bpy.data.screens for a in sr.areas if a.type == 'VIEW_3D']
out = os.path.join(ROOT, 'loco_37_clockwork.blend'); bpy.ops.file.pack_all(); import portable; portable.clean(); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True, relative_remap=False); print('saved %.1fs' % (time.time()-t0))
# ---------------------------------------------------------------- print files
if not os.environ.get('NOEXPORT'):
    a, b = [os.path.join(ROOT, 'print', d) for d in ('1_fit_test', '2_track')]; [os.makedirs(d, exist_ok=True) for d in (a, b)]; m = {o.name: EX.tris(o) for o in [one, fit, kk, plug]+sleds+parts}
    EX.stl(os.path.join(a, 'fit_test_track_PRINT_2.stl'), *m[fit.name]); EX.stl(os.path.join(b, 'track_module_PRINT_3.stl'), *m[one.name]); EX.stl(os.path.join(b, 'joiner_key_PRINT_4.stl'), *m[kk.name]); EX.stl(os.path.join(b, 'end_plug_PRINT_4.stl'), *m[plug.name])
    for s in sleds: EX.stl(os.path.join(a, s.name.lower()+'.stl'), *m[s.name])
    ob = lambda o: (o.name, [(o.name, *m[o.name])])
    EX.threemf(os.path.join(a, 'fit_test_plate.3mf'), [ob(fit), ob(kk)]+[ob(s) for s in sleds], [(0, 60, 185), (0, 100, 185), (1, 152, 170), (1, 152, 190)]+[(2+i, 45+(i % 2)*56, 60+(i//2)*48) for i in range(4)])
    EX.threemf(os.path.join(b, 'track_plate_3_modules.3mf'), [ob(one)], [(0, 41.3, y) for y in (51, 128, 205)])
    EX.threemf(os.path.join(b, 'keys_and_plugs_plate.3mf'), [ob(kk), ob(plug)], [(0, 100+(i % 2)*28, 110+(i//2)*18) for i in range(4)]+[(1, 100+(i % 2)*28, 150+(i//2)*18) for i in range(4)])
    pp = {'Track_module_ballast': 0, 'Track_module_sleepers': 1, 'Track_module_rails': 2}; EX.threemf(os.path.join(b, 'track_module_3_colour_parts.3mf'), [('Track_module_colour', [(o.data.name, *m[o.name]) for o in parts])], [(0, 41.3, 128)]); print('exported %.1fs' % (time.time()-t0))
