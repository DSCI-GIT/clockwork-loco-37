import bpy, os
def _bsdf(name, **kw):
    m = bpy.data.materials.get(name)
    if m: return m, None, None, None
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    for k, v in kw.items(): b.inputs[k].default_value = v
    return m, nt, b, nt.nodes.new('ShaderNodeTexCoord')
def lin(c): return tuple(((x/255)/12.92 if x/255 <= .04045 else ((x/255+.055)/1.055)**2.4) for x in c)+(1,)
class NB:
    def __init__(s, nt, tc): s.nt, s.tc = nt, tc
    def noise(s, scale, detail=4, rough=.55, dist=0.):
        n = s.nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; n.inputs['Roughness'].default_value = rough; n.inputs['Distortion'].default_value = dist
        s.nt.links.new(s.tc.outputs['Object'], n.inputs['Vector']); return n.outputs[0]
    def ramp(s, f, a, b, lo=0., hi=1.):
        n = s.nt.nodes.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; n.inputs[1].default_value = a; n.inputs[2].default_value = b; n.inputs[3].default_value = lo; n.inputs[4].default_value = hi; s.nt.links.new(f, n.inputs[0]); return n.outputs[0]
    def math(s, op, a, b):
        n = s.nt.nodes.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: s.nt.links.new(v, n.inputs[i])
        return n.outputs[0]
    def mix(s, f, a, b):
        n = s.nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; c = [i for i in n.inputs if i.type == 'RGBA']
        if isinstance(f, (int, float)): n.inputs[0].default_value = f
        else: s.nt.links.new(f, n.inputs[0])
        for i, v in zip(c, (a, b)):
            if isinstance(v, tuple): i.default_value = v
            else: s.nt.links.new(v, i)
        return next(o for o in n.outputs if o.type == 'RGBA')
    def up(s): g = s.nt.nodes.new('ShaderNodeNewGeometry'); x = s.nt.nodes.new('ShaderNodeSeparateXYZ'); s.nt.links.new(g.outputs['Normal'], x.inputs[0]); return x.outputs[2]
    def point(s): g = s.nt.nodes.new('ShaderNodeNewGeometry'); return g.outputs['Pointiness']
    def bump(s, b, h, dist, strength=.4): n = s.nt.nodes.new('ShaderNodeBump'); n.inputs['Strength'].default_value = strength; n.inputs['Distance'].default_value = dist; s.nt.links.new(h, n.inputs['Height']); s.nt.links.new(n.outputs[0], b.inputs['Normal'])
RUST = lin((116, 66, 38)); DUST = lin((132, 116, 88))
def tin(name, base, rough=.42, rust=.62, dust=.25, metallic=0., image=None, coat=0., spec=.5):
    """Painted / lithographed tinplate: gloss variation, rust patches, dust on up-facing faces."""
    m, nt, b, tc = _bsdf(name, Metallic=metallic, Roughness=rough)
    if nt is None: return m
    N = NB(nt, tc); c = base
    if image:
        im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(image, check_existing=True); im.interpolation = 'Cubic'; im.extension = 'EXTEND'; uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; nt.links.new(uv.outputs[0], im.inputs[0]); c = im.outputs[0]
    n1 = N.noise(.16, 6, .62); n2 = N.noise(1.3, 5, .7); sp = N.noise(4.5, 2, .5)
    c = N.mix(N.ramp(n2, .35, .75, 0, .035 if image else .12), c, lin((120, 110, 100)))
    rm = N.math('MULTIPLY', N.ramp(n1, rust, rust+.09), N.ramp(n2, .38, .56)); c = N.mix(N.math('MULTIPLY', rm, .8), c, RUST)
    c = N.mix(N.ramp(sp, .755, .80, 0, .55), c, lin((150, 142, 130)))
    if dust: c = N.mix(N.math('MULTIPLY', N.math('MULTIPLY', N.ramp(N.up(), .55, .98), N.ramp(N.noise(.5, 6, .7), .30, .70)), dust), c, DUST)
    nt.links.new(c, b.inputs['Base Color']); r = N.math('ADD', N.math('MULTIPLY', rm, .35), N.ramp(n2, .3, .7, rough-.06, rough+(.05 if image else .14))); nt.links.new(r, b.inputs['Roughness'])
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .16; N.bump(b, n2, .012 if image else .05, .35); return m
def metal(name, col, rough=.35, dirt=.5, dirtcol=(52, 44, 36), bump=.03, scale=1.2, bright=None):
    m, nt, b, tc = _bsdf(name, Metallic=1., Roughness=rough)
    if nt is None: return m
    N = NB(nt, tc); n = N.noise(scale, 6, .65); k = N.ramp(n, .38, .68); c = N.mix(N.math('MULTIPLY', k, dirt), lin(col), lin(dirtcol))
    if bright: c = N.mix(N.ramp(N.point(), .515, .56, 0, .8), c, lin(bright))
    nt.links.new(c, b.inputs['Base Color']); nt.links.new(N.ramp(n, .3, .75, rough-.08, rough+.25), b.inputs['Roughness']); nt.links.new(N.math('SUBTRACT', 1., N.math('MULTIPLY', k, dirt*.6)), b.inputs['Metallic']); N.bump(b, N.noise(scale*4, 3), bump, .5); return m
def matte(name, cols, scale=2., rough=.85, bump=.08, bscale=None, stretch=None):
    m, nt, b, tc = _bsdf(name, Roughness=rough)
    if nt is None: return m
    if stretch:
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; nt.links.new(tc.outputs['Object'], mp.inputs[0]); tc2 = type('T', (), {'outputs': {'Object': mp.outputs[0]}})(); N = NB(nt, tc2)
    else: N = NB(nt, tc)
    n = N.noise(scale, 5, .6); c = N.mix(N.ramp(n, .32, .68), lin(cols[0]), lin(cols[1]))
    if len(cols) > 2: c = N.mix(N.ramp(N.noise(scale*.37, 3), .5, .66, 0, .7), c, lin(cols[2]))
    nt.links.new(c, b.inputs['Base Color']); N.bump(b, N.noise(bscale or scale*3, 4), bump, .5); return m
def stones(name):
    m, nt, b, tc = _bsdf(name, Roughness=.88)
    if nt is None: return m
    N = NB(nt, tc); v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = .62; nt.links.new(tc.outputs['Object'], v.inputs['Vector']); s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(v.outputs['Color'], s.inputs[0])
    c = N.mix(N.ramp(s.outputs[0], 0., 1.), lin((112, 108, 103)), lin((160, 155, 147))); c = N.mix(N.ramp(s.outputs[1], .72, .8, 0, .75), c, lin((134, 119, 102))); c = N.mix(N.ramp(s.outputs[2], .86, .92, 0, .7), c, lin((84, 83, 84)))
    c = N.mix(N.ramp(N.noise(3.5, 5, .7), .35, .7, 0, .35), c, lin((70, 64, 58))); nt.links.new(c, b.inputs['Base Color']); N.bump(b, N.noise(6., 4), .06, .5); return m
def library(tex):
    p = lambda f: os.path.join(tex, f)
    return dict(
        boiler=tin('Litho boiler', (0, 0, 0, 1), .33, .70, .10, image=p('boiler.png'), coat=.35), cabL=tin('Litho cab left', (0, 0, 0, 1), .33, .70, 0, image=p('cab_L.png'), coat=.35), cabR=tin('Litho cab right', (0, 0, 0, 1), .33, .70, 0, image=p('cab_R.png'), coat=.35),
        cabF=tin('Litho cab front', (0, 0, 0, 1), .38, .72, 0, image=p('cab_front.png'), coat=.2), brown=tin('Brown tinplate', lin((62, 42, 37)), .38, .66, 0, coat=.25),
        black=tin('Black tinplate', lin((25, 25, 28)), .38, .66, .06), foot=tin('Black tinplate, dusty', lin((26, 26, 28)), .46, .57, .85), roof=tin('Black tinplate, worn roof', lin((44, 41, 39)), .5, .53, .30), dark=tin('Black tinplate, inside', lin((17, 17, 19)), .5, .66, .55),
        frame=metal('Frame steel', (92, 84, 75), .42, .85, (36, 30, 26), scale=.8), steel=metal('Steel', (150, 145, 138), .3, .55, (54, 46, 38)), dsteel=metal('Oiled steel', (112, 106, 98), .34, .6, (46, 40, 35), scale=1.5),
        brass=metal('Brass', (206, 160, 78), .28, .35, (110, 78, 40)), spring=metal('Spring steel', (150, 126, 92), .26, .45, (74, 58, 42), scale=.6), rusty=metal('Rusty steel', (92, 68, 54), .55, .8, (80, 48, 32), scale=.9),
        lead=metal('Cast lead alloy', (104, 101, 95), .45, .75, (52, 46, 39), bump=.07, scale=.9), keylead=metal('Cast lead alloy, key', (78, 81, 86), .4, .45, (44, 44, 46), bump=.07, scale=.7),
        wood=matte('Creosoted sleeper', [(74, 53, 38), (44, 31, 23), (96, 78, 60)], 1.1, .85, .1, stretch=(1, .12, 1)), gravel=stones('Ballast stone'), rail=metal('Rail steel', (142, 136, 128), .34, .7, (78, 54, 40), scale=1.1, bump=.02),
        test=matte('Test-piece PLA', [(196, 198, 200), (188, 190, 192)], .3, .5, .0), key3d=matte('Joiner key', [(196, 92, 34), (186, 84, 30)], .3, .5, .0))
