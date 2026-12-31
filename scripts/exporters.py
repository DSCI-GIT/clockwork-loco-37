"""STL and 3MF writers.  Millimetres, no scaling."""
import bpy, os, zipfile, numpy as np, struct
def tris(o):
    me = o.data; me.calc_loop_triangles(); V = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', V); T = np.empty(len(me.loop_triangles)*3, np.int32); me.loop_triangles.foreach_get('vertices', T); return V.reshape(-1, 3), T.reshape(-1, 3)
def stl(path, V, T):
    a = V[T].astype('<f4'); n = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]; r = np.zeros(len(T), np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])); r['n'] = n; r['v'] = a
    with open(path, 'wb') as f: f.write(b'mm'.ljust(80, b' ')+struct.pack('<I', len(T))+r.tobytes())
def mesh_xml(V, T): return '<mesh><vertices>'+''.join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % tuple(v) for v in V.tolist())+'</vertices><triangles>'+''.join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(t) for t in T.tolist())+'</triangles></mesh>'
def threemf(path, objects, items):
    """objects: [(name, [(partname, V, T), ...])]; items: [(object index, dx, dy)] on the bed."""
    res, ids, k = [], [], 1
    for name, parts in objects:
        if len(parts) == 1: res.append(f'<object id="{k}" type="model" name="{name}">{mesh_xml(*parts[0][1:])}</object>'); ids.append(k); k += 1
        else:
            c = []
            for pn, V, T in parts: res.append(f'<object id="{k}" type="model" name="{pn}">{mesh_xml(V, T)}</object>'); c.append(k); k += 1
            res.append(f'<object id="{k}" type="model" name="{name}"><components>'+''.join(f'<component objectid="{i}"/>' for i in c)+'</components></object>'); ids.append(k); k += 1
    b = ''.join(f'<item objectid="{ids[i]}" transform="1 0 0 0 1 0 0 0 1 {x:.4f} {y:.4f} 0"/>' for i, x, y in items)
    x = '<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>'+''.join(res)+f'</resources><build>{b}</build></model>'
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'); z.writestr('3D/3dmodel.model', x)
