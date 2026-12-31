"""Render the saved cameras:  blender -b loco_37_clockwork.blend --python scripts/render.py      (env ONLY=01,03  SPP=128  SCALE=100)"""
import bpy, os
sc = bpy.context.scene; ROOT = os.path.dirname(bpy.data.filepath); pr = bpy.context.preferences.addons['cycles'].preferences
for t in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'NONE'):
    try: pr.compute_device_type = t; pr.get_devices(); break
    except Exception: pass
for d in pr.devices: d.use = d.type != 'CPU'
sc.cycles.device = 'GPU' if any(d.use for d in pr.devices) else 'CPU'; sc.cycles.samples = int(os.environ.get('SPP', 128)); sc.render.resolution_percentage = int(os.environ.get('SCALE', 100)); sc.render.use_stamp_filename = False; only = [s for s in os.environ.get('ONLY', '').split(',') if s]
left = ['Wheel_front_left', 'Wheel_rear_left']; right = ['Wheel_front_right', 'Wheel_rear_right']; body = ['Tin body', 'Frame']; track = ['Track 520 mm', 'Table']
SHOTS = {'01 Front left': ('01_front_left', []), '02 Rear right': ('02_rear_right', []), '03 Clockwork, key side': ('03_clockwork_key_side', body+left), '04 Clockwork, gear side': ('04_clockwork_gear_side', body+right), '05 Underneath': ('05_underneath', track), '06 Wheel on rail': ('06_wheel_on_rail', []), '07 Whole track': ('07_whole_track', []), '08 Left side': ('08_left_side', []), '09 Print parts': ('09_print_parts', ['Tin body', 'Frame', 'Clockwork', 'Wheels and axles', 'Track 520 mm'])}
for cam, (fn, hide) in SHOTS.items():
    if only and cam[:2] not in only: continue
    hid = [o for o in bpy.data.objects if not o.hide_render and (o.name in hide or any(c.name in hide for c in o.users_collection))]
    for o in hid: o.hide_render = True
    pp = bpy.data.collections['Print parts']; pp.hide_render = cam[:2] != '09'; bpy.context.view_layer.layer_collection.children['Print parts'].hide_viewport = pp.hide_render
    sc.camera = bpy.data.objects[cam]; sc.render.filepath = os.path.join(ROOT, 'renders', fn+'.png'); bpy.ops.render.render(write_still=True)
    for o in hid: o.hide_render = False
