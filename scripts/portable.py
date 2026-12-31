"""Keep this computer's folder names out of the saved file:  blender -b loco_37_clockwork.blend --python scripts/portable.py"""
import bpy
def put(owner, field, value):      # Blender keeps the tail of a longer old path after a shorter new one, so fill the field first
    setattr(owner, field, type(value)() + (b'_' if isinstance(value, bytes) else '_')*1000); setattr(owner, field, value)
def clean():
    for im in bpy.data.images:
        if im.source != 'FILE': continue
        rel = '//textures/'+bpy.path.basename(im.filepath); put(im, 'filepath_raw', rel)
        for p in im.packed_files: put(p, 'filepath', rel)
    for s in bpy.data.screens:
        for a in s.areas:
            for sp in a.spaces:
                if sp.type == 'FILE_BROWSER' and sp.params: put(sp.params, 'directory', b'//')
    for sc in bpy.data.scenes: sc.render.use_stamp_filename = False
if __name__ == '__main__': clean(); bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath, compress=True, relative_remap=False)
