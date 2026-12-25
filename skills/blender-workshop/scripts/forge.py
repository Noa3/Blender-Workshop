"""forge: build a clean, finished Blender model from a few short calls, then measure it. Few tokens, same result every time.

Run inside Blender (any OS, 4.2 LTS to 5.x), never in the user's open scene:
    blender -b --factory-startup --disable-autoexec --python forge.py -- spec.json
or, from a script of your own:  sys.path.insert(0, '<skill>/scripts'); from forge import *
or through the skill:           python scripts/workshop.py make spec.json   (finds Blender itself)

A spec is JSON:  {"make": [{"preset": "lantern", "mat": "brass"}], "parts": [{"kind": "box", "size": [1, 1, .1]}],
                  "stage": "studio", "export": "out/lantern.glb", "render": "out/lantern"}
Units are metres, Z is up, every object stands on z = 0 and is centred on x = y = 0 unless you give loc.
Everything is built with bmesh (no bpy.ops, no selection or mode state), gets bevels or subdivision, smooth shading and
a real material, and is checked at the end: FORGE_REPORT {...} is one line of numbers, not a picture to look at.
"""
import json
import math
import sys
from pathlib import Path

try:
    import bpy
    import bmesh
    from mathutils import Euler, Matrix, Vector, noise
except ImportError:  # plain Python can still read the catalog: `workshop.py make --list`
    bpy = None

__all__ = ['reset', 'mat', 'box', 'cyl', 'sphere', 'lathe', 'extrude', 'tube', 'loft', 'rock', 'limb', 'mirror',
           'array', 'finish', 'group', 'stage', 'render', 'report', 'export', 'bake', 'build', 'run_spec',
           'PRESETS', 'BUILDERS', 'PARTS']
COL = 'Forge'
STAGE_TAG = 'forge_stage'

# name: (base colour, roughness, metallic, extras). Colours are sRGB hex. Values follow measured reflectance ranges.
PRESETS = {
    'steel': ('#8d9096', .32, 1, {}), 'brushed': ('#aeb2b8', .38, 1, {'aniso': .6}), 'chrome': ('#d9dce0', .06, 1, {}),
    'gold': ('#d4a63a', .22, 1, {}), 'brass': ('#b8903a', .3, 1, {}), 'copper': ('#c0714f', .28, 1, {}),
    'iron': ('#3b3d40', .55, 1, {'noise': .35}), 'rust': ('#7a3f22', .85, .6, {'noise': .8, 'bump': .4}),
    'plastic': ('#c8372d', .38, 0, {'coat': .3}), 'matte': ('#777777', .8, 0, {}), 'rubber': ('#1c1c1e', .85, 0, {}),
    'paint': ('#2a5fa8', .35, 0, {'coat': 1.0}), 'ceramic': ('#efece4', .15, 0, {'coat': 1.0}),
    'wood': ('#8a5a33', .55, 0, {'grain': 1}), 'darkwood': ('#4a2e1c', .5, 0, {'grain': 1}), 'pine': ('#c99a62', .6, 0, {'grain': 1}),
    'leather': ('#5a3422', .55, 0, {'noise': .25, 'bump': .25}), 'fabric': ('#8a8f9c', .95, 0, {'noise': .2, 'bump': .15, 'sheen': .6}),
    'stone': ('#8c8a84', .85, 0, {'noise': .45, 'bump': .6}), 'concrete': ('#9a9a96', .9, 0, {'noise': .25, 'bump': .35}),
    'brick': ('#9c4a36', .85, 0, {'noise': .5, 'bump': .5}), 'plaster': ('#e6dfd0', .9, 0, {'noise': .08, 'bump': .1}),
    'leaf': ('#3f7a2e', .5, 0, {'noise': .3, 'sheen': .3}), 'bark': ('#4a3a2c', .9, 0, {'noise': .5, 'bump': .8}),
    'grass': ('#4d8a35', .8, 0, {'noise': .4}), 'sand': ('#d9c28f', .95, 0, {'noise': .15, 'bump': .2}),
    'skin': ('#e0ac8c', .5, 0, {'sss': .3, 'noise': .05}), 'cloth': ('#3d5a80', .9, 0, {'sheen': .5, 'bump': .1}),
    'cotton': ('#c9c3b6', .88, 0, {'weave': 'plain', 'sheen': .35}), 'denim': ('#2d4a73', .85, 0, {'weave': 'twill', 'sheen': .2}),
    'wool': ('#7d6a58', .97, 0, {'weave': 'knit', 'sheen': .8}), 'linen': ('#cdbf9f', .9, 0, {'weave': 'slub', 'sheen': .25}),
    'silk': ('#a8324a', .28, 0, {'weave': 'satin', 'sheen': 1.0, 'aniso': .5}), 'velvet': ('#5b1f3a', .8, 0, {'weave': 'pile', 'sheen': 1.0}),
    'hair': ('#2b1d15', .35, 0, {'aniso': .8, 'weave': 'strand'}), 'eye': ('#f4f1ec', .1, 0, {'coat': 1.0}), 'iris': ('#3d6f8c', .2, 0, {'coat': 1.0}),
    'glass': ('#ffffff', .03, 0, {'glass': 1}), 'tint': ('#9ec9d6', .05, 0, {'glass': 1}), 'water': ('#2f6f8f', .02, 0, {'glass': 1}),
    'glow': ('#ffb347', .5, 0, {'emit': 6}), 'white': ('#e8e8e8', .5, 0, {}), 'black': ('#161616', .5, 0, {}),
}


def _need():
    if bpy is None:
        raise RuntimeError('forge needs Blender: blender -b --factory-startup --disable-autoexec --python forge.py -- spec.json')


def _lin(c):
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4


def _rgb(value):
    if isinstance(value, str):
        h = value.lstrip('#')
        value = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(_lin(float(c)) for c in value[:3]) + (1.0,)


def _set(node, names, value):
    for name in names if isinstance(names, (tuple, list)) else (names,):
        if name in node.inputs:
            node.inputs[name].default_value = value
            return True
    return False


_MATS = {}


def mat(spec='matte', **over):
    """Material from a preset name ('brass', 'wood', 'glass', see PRESETS) or a colour '#rrggbb' / [r, g, b] in 0..1.
    Options: color, rough, metal, emit, noise (colour breakup 0..1), bump. Same call twice returns the same material."""
    _need()
    if isinstance(spec, bpy.types.Material):
        return spec
    key = json.dumps([spec, over], sort_keys=True, default=str)
    if key in _MATS and _MATS[key].name in bpy.data.materials:
        return _MATS[key]
    if isinstance(spec, str) and spec in PRESETS:
        color, rough, metal, ex = PRESETS[spec]
        name = spec
    else:
        color, rough, metal, ex, name = spec, .5, 0, {}, str(spec)
    color = over.get('color', color)
    rough, metal = over.get('rough', rough), over.get('metal', metal)
    ex = dict(ex, **{k: v for k, v in over.items() if k not in ('color', 'rough', 'metal')})
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, bsdf = nt.nodes.new('ShaderNodeOutputMaterial'), nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    base = _rgb(color)
    _set(bsdf, 'Base Color', base)
    _set(bsdf, 'Roughness', rough)
    _set(bsdf, 'Metallic', metal)
    _set(bsdf, ('Coat Weight', 'Clearcoat'), ex.get('coat', 0))
    _set(bsdf, ('Sheen Weight', 'Sheen'), ex.get('sheen', 0))
    _set(bsdf, ('Subsurface Weight', 'Subsurface'), ex.get('sss', 0))
    _set(bsdf, ('Anisotropic',), ex.get('aniso', 0))
    if ex.get('glass'):
        _set(bsdf, ('Transmission Weight', 'Transmission'), 1.0)
        _set(bsdf, 'IOR', 1.45)
    if ex.get('emit'):
        _set(bsdf, 'Emission Color', base)
        _set(bsdf, 'Emission Strength', float(ex['emit']))
    tex = nt.nodes.new('ShaderNodeTexCoord')
    weave = ex.get('weave')
    if weave:
        _weave(nt, tex, bsdf, base, weave)
    if ex.get('grain'):  # rings along the board: wave texture stretched on one axis
        wave = nt.nodes.new('ShaderNodeTexWave')
        wave.inputs['Scale'].default_value, wave.inputs['Distortion'].default_value = 6, 4
        mapping = nt.nodes.new('ShaderNodeMapping')
        mapping.inputs['Scale'].default_value = (1, 1, .12)
        nt.links.new(tex.outputs['Object'], mapping.inputs['Vector'])
        nt.links.new(mapping.outputs['Vector'], wave.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = tuple(c * .55 for c in base[:3]) + (1,)
        ramp.color_ramp.elements[1].color = tuple(min(1, c * 1.15) for c in base[:3]) + (1,)
        nt.links.new(wave.outputs['Fac'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    elif ex.get('noise') and not weave:
        noi = nt.nodes.new('ShaderNodeTexNoise')
        noi.inputs['Scale'].default_value, noi.inputs['Detail'].default_value = 8, 6
        nt.links.new(tex.outputs['Object'], noi.inputs['Vector'])
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.inputs['Factor'].default_value = min(1.0, float(ex['noise']))
        mix.inputs[6].default_value = base
        mix.inputs[7].default_value = tuple(c * .45 for c in base[:3]) + (1,)
        nt.links.new(noi.outputs['Fac'], mix.inputs['Factor'])
        nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    if ex.get('bump'):
        n2 = nt.nodes.new('ShaderNodeTexNoise')
        n2.inputs['Scale'].default_value, n2.inputs['Detail'].default_value = 40, 8
        nt.links.new(tex.outputs['Object'], n2.inputs['Vector'])
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value, bump.inputs['Distance'].default_value = float(ex['bump']), .01
        nt.links.new(n2.outputs['Fac'], bump.inputs['Height'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    _MATS[key] = m
    return m


def _math(nt, op, a, b=None, val=None):
    n = nt.nodes.new('ShaderNodeMath')
    n.operation = op
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            nt.links.new(x, n.inputs[i])
    return n.outputs[0]


def _weave(nt, tex, bsdf, base, kind):
    """Thread structure in object space (metres), so it keeps its real size on any mesh without UVs:
    one bump height from crossing sine threads plus fibre noise, and the colour breaks up along the threads.
    plain = over/under weave, twill = diagonal ribs (denim), knit = rounded loops, slub = uneven linen threads,
    satin = long floats (soft highlight), pile = velvet nap, strand = hair."""
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tex.outputs['Object'], sep.inputs['Vector'])
    x, y, z = sep.outputs
    k = {'plain': 520, 'twill': 620, 'knit': 200, 'slub': 450, 'satin': 900, 'pile': 300, 'strand': 1400}[kind]
    S = lambda v, f=1.0: _math(nt, 'SINE', _math(nt, 'MULTIPLY', v, k * f))
    if kind == 'twill':
        h = _math(nt, 'ADD', .5, _math(nt, 'MULTIPLY', S(_math(nt, 'ADD', x, _math(nt, 'ADD', y, z))), .5))
    elif kind == 'knit':
        loops = _math(nt, 'MULTIPLY', S(x), S(z, .5))
        h = _math(nt, 'ADD', .5, _math(nt, 'MULTIPLY', _math(nt, 'ABSOLUTE', loops), .5))
    elif kind == 'strand':
        h = _math(nt, 'ADD', .5, _math(nt, 'MULTIPLY', _math(nt, 'ADD', S(x), S(y, 1.3)), .25))
    else:  # plain, slub, satin, pile: crossing threads along all three axes so every surface direction shows a weave
        h = _math(nt, 'ADD', .5, _math(nt, 'MULTIPLY', _math(nt, 'ADD', _math(nt, 'MULTIPLY', S(x), S(y)),
                  _math(nt, 'ADD', _math(nt, 'MULTIPLY', S(y), S(z)), _math(nt, 'MULTIPLY', S(z), S(x)))), .2))
    fib = nt.nodes.new('ShaderNodeTexNoise')
    fib.inputs['Scale'].default_value, fib.inputs['Detail'].default_value = 600 if kind != 'slub' else 90, 8
    nt.links.new(tex.outputs['Object'], fib.inputs['Vector'])
    height = _math(nt, 'ADD', _math(nt, 'MULTIPLY', h, .75), _math(nt, 'MULTIPLY', fib.outputs['Fac'], .25))
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = {'satin': .15, 'pile': .6, 'knit': 1.0, 'strand': .5}.get(kind, .6)
    bump.inputs['Distance'].default_value = {'knit': .004, 'pile': .002}.get(kind, .0006)
    nt.links.new(height, bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    mix.inputs[6].default_value = tuple(c * .62 for c in base[:3]) + (1,)
    mix.inputs[7].default_value = tuple(min(1, c * 1.12) for c in base[:3]) + (1,)
    nt.links.new(height, mix.inputs['Factor'])
    nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])


# ---------------------------------------------------------------- scene and low-level objects
def reset(unit='m'):
    """Empty scene, metric units, one collection for everything forge makes."""
    _need()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MATS.clear()
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.length_unit = 'METRIC', 'METERS' if unit == 'm' else 'CENTIMETERS'
    sc.collection.children.link(bpy.data.collections.new(COL))
    return sc


def _col():
    _need()
    c = bpy.data.collections.get(COL)
    if c is None:
        c = bpy.data.collections.new(COL)
        bpy.context.scene.collection.children.link(c)
    return c


def _obj(name, bm, material=None, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = smooth
    o = bpy.data.objects.new(name, mesh)
    o.location, o.rotation_euler = loc, Euler([math.radians(a) for a in rot])
    _col().objects.link(o)
    if material is not None:
        o.data.materials.append(mat(material))
    return o


def box(name='box', size=(1, 1, 1), loc=(0, 0, 0), mat_='matte', bevel=0.0, rot=(0, 0, 0), **kw):
    """Cuboid; size = full (x, y, z). bevel = edge radius in metres (soft, rounded edge catches light)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    o = _obj(name, bm, kw.get('material', mat_), loc, rot, smooth=False)
    return finish(o, bevel=bevel) if bevel else o


def cyl(name='cyl', r=.5, h=1.0, loc=(0, 0, 0), mat_='matte', r2=None, seg=32, bevel=0.0, rot=(0, 0, 0), cap=True, **kw):
    """Cylinder or cone (r2 = top radius, default r); loc = centre. bevel rounds both rims."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    o = _obj(name, bm, kw.get('material', mat_), loc, rot, smooth=True)
    return finish(o, bevel=bevel) if bevel else o


def sphere(name='sphere', r=.5, loc=(0, 0, 0), mat_='matte', scale=(1, 1, 1), seg=32, **kw):
    """UV sphere / ellipsoid (scale = relative axes)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(8, seg // 2), radius=r)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    return _obj(name, bm, kw.get('material', mat_), loc)


def lathe(name='lathe', profile=((0, 0), (.5, 0), (.5, 1)), loc=(0, 0, 0), mat_='matte', seg=48, close=False, **kw):
    """Turn a (radius, height) outline around Z: bottles, vases, cups, columns, wheels, lamp shades, bells.
    Radius 0 closes on the axis. close=True also welds the last point to the first (a ring such as a tyre)."""
    bm = bmesh.new()
    verts = [bm.verts.new((r, 0, z)) for r, z in profile]
    for a, b in zip(verts, verts[1:]):
        bm.edges.new((a, b))
    if close:
        bm.edges.new((verts[-1], verts[0]))
    bmesh.ops.spin(bm, geom=list(bm.verts) + list(bm.edges), axis=(0, 0, 1), cent=(0, 0, 0), angle=math.tau, steps=seg)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(name, bm, kw.get('material', mat_), loc)


def extrude(name='extrude', outline=((0, 0), (1, 0), (1, 1), (0, 1)), depth=.1, loc=(0, 0, 0), mat_='matte', bevel=0.0, rot=(0, 0, 0), **kw):
    """Flat outline in the XY plane pulled up by depth: plates, gears, brackets, signs, floor plans, letters."""
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in outline])
    ext = bmesh.ops.extrude_face_region(bm, geom=[face])
    bmesh.ops.translate(bm, vec=(0, 0, depth), verts=[v for v in ext['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _obj(name, bm, kw.get('material', mat_), loc, rot, smooth=False)
    return finish(o, bevel=bevel) if bevel else o


def tube(name='tube', pts=((0, 0, 0), (0, 0, 1)), r=.02, mat_='matte', smooth=True, taper=1.0, cyclic=False, res=8, **kw):
    """Round pipe along points: cables, rails, branches, handles, rims. taper < 1 thins it toward the end; smooth=True curves it."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = '3D', r, max(2, res // 2), True
    sp = cu.splines.new('NURBS' if smooth and len(pts) > 3 else 'POLY')
    sp.points.add(len(pts) - 1)
    for i, (p, q) in enumerate(zip(sp.points, pts)):
        p.co = (*q, 1)
        p.radius = 1 + (taper - 1) * i / max(1, len(pts) - 1)
    sp.use_cyclic_u = cyclic
    if sp.type == 'NURBS':
        sp.order_u, sp.use_endpoint_u, sp.resolution_u = 4, True, 8
    tmp = bpy.data.objects.new(name + '_c', cu)
    _col().objects.link(tmp)
    mesh = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    bpy.data.curves.remove(cu)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if len(e.link_faces) == 1], sides=64)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    o = bpy.data.objects.new(name, mesh)
    _col().objects.link(o)
    o.data.materials.append(mat(kw.get('material', mat_)))
    for poly in mesh.polygons:
        poly.use_smooth = True
    return o


def loft(name='loft', rings=(), loc=(0, 0, 0), mat_='matte', cap=True, level=1, **kw):
    """Skin through cross-sections: car bodies, hulls, torsos, fish, wings, bottles with odd sections.
    rings = list of closed rings, each a list of (x, y, z) with the same point count and direction. level = subdivision."""
    bm = bmesh.new()
    grid = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(grid[0])
    for a, b in zip(grid, grid[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if cap:
        for ring in (grid[0], grid[-1][::-1]):
            bm.faces.new(ring)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _obj(name, bm, kw.get('material', mat_), loc)
    return finish(o, hard=False, level=level) if level else o


def ellipse(rx, ry, z, n=16, cx=0.0, cy=0.0):
    """One ring for loft(): n points on an ellipse at height z."""
    return [(cx + rx * math.cos(math.tau * i / n), cy + ry * math.sin(math.tau * i / n), z) for i in range(n)]


def rock(name='rock', r=.5, seed=1, rough=.35, flat=.7, loc=(0, 0, 0), mat_='stone', **kw):
    """Boulder: noise-displaced icosphere with a flattened base. Different seed, different stone."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=r)
    for v in bm.verts:
        p = v.co
        d = 1 + rough * noise.fractal(p * (2.2 / r) + Vector((seed * 7.1, seed * 3.3, seed * 1.7)), .6, 2.0, 5)
        v.co = Vector((p.x * d, p.y * d, p.z * d * flat))
        if v.co.z < -r * flat * .8:
            v.co.z = -r * flat * .8
    return _obj(name, bm, kw.get('material', mat_), loc)


def limb(name, a, b, r0, r1=None, mat_='skin', seg=16, **kw):
    """Capsule from point a to point b (radius r0 at a, r1 at b): arms, legs, fingers, tails, horns, pipes with round ends."""
    a, b = Vector(a), Vector(b)
    r1 = r0 if r1 is None else r1
    length = (b - a).length
    prof = [(0, -r0)] + [(r0 * math.sin(t * math.pi / 2 / 5), -r0 * math.cos(t * math.pi / 2 / 5)) for t in range(1, 5)]
    prof += [(r0, 0), (r1, length)] + [(r1 * math.cos(t * math.pi / 2 / 5), length + r1 * math.sin(t * math.pi / 2 / 5)) for t in range(1, 5)] + [(0, length + r1)]
    o = lathe(name, [(max(r, 0), z) for r, z in prof], mat_=kw.get('material', mat_), seg=seg)
    d = (b - a).normalized()
    o.location = a
    o.rotation_euler = Vector((0, 0, 1)).rotation_difference(d).to_euler()
    return o


# ---------------------------------------------------------------- modifiers and finishing
def finish(o, bevel=None, hard=True, level=2, angle=35):
    """Hard-surface (hard=True): bevel with clean normals. Organic (hard=False): subdivision level. Returns o."""
    if hard:
        if bevel is None:
            bevel = max(o.dimensions) * .01 if max(o.dimensions) else .005
        m = o.modifiers.new('Bevel', 'BEVEL')
        m.width, m.segments, m.limit_method, m.angle_limit = bevel, 3, 'ANGLE', math.radians(angle)
        if hasattr(m, 'harden_normals'):
            m.harden_normals = True
        o.modifiers.new('Normals', 'WEIGHTED_NORMAL').keep_sharp = True
    else:
        m = o.modifiers.new('Subsurf', 'SUBSURF')
        m.levels = m.render_levels = level
    for poly in o.data.polygons:
        poly.use_smooth = True
    return o


def mirror(o, axis='x', merge=.001):
    """Mirror across the object's own origin so the two halves stay welded (check: report() shows 0 open edges)."""
    m = o.modifiers.new('Mirror', 'MIRROR')
    m.use_axis = [axis == 'x', axis == 'y', axis == 'z']
    m.use_clip, m.merge_threshold = True, merge
    return o


def array(o, count=3, offset=(1.1, 0, 0), relative=True):
    """Repeat along an axis (fence posts, windows, steps, teeth); offset is in object sizes when relative."""
    m = o.modifiers.new('Array', 'ARRAY')
    m.count = count
    m.use_relative_offset, m.use_constant_offset = relative, not relative
    (m.relative_offset_displace if relative else m.constant_offset_displace)[:] = offset
    return o


def group(name, objs, loc=(0, 0, 0)):
    """Empty that moves a set of objects together (parent, keeps their world position)."""
    e = bpy.data.objects.new(name, None)
    e.location = loc
    _col().objects.link(e)
    for o in objs:
        o.parent = e
        o.matrix_parent_inverse = e.matrix_world.inverted()
    return e


def bake(objs=None):
    """Apply every modifier and world-space transform: what exports and the report measure is what you see."""
    dg = bpy.context.evaluated_depsgraph_get()
    done = []
    for o in list(objs or meshes()):
        if o.type != 'MESH':
            continue
        mesh = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        old, o.data = o.data, mesh
        o.modifiers.clear()
        bpy.data.meshes.remove(old)
        if o.parent is None:
            mesh.transform(o.matrix_world)
            o.matrix_world = Matrix.Identity(4)
        done.append(o)
    return done


def meshes():
    return [o for o in bpy.data.objects if o.type == 'MESH' and not o.get(STAGE_TAG)]


# ---------------------------------------------------------------- stage, render, report, export
def _bounds(objs):
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        for c in o.evaluated_get(dg).bound_box:
            w = o.matrix_world @ Vector(c)
            lo, hi = Vector(map(min, lo, w)), Vector(map(max, hi, w))
    return lo, hi


def stage(kind='studio', ground=True):
    """Light, floor, world and camera sized to the model. kind: studio (neutral), warm (golden hour), night, dark (product)."""
    for o in list(bpy.data.objects):
        if o.get(STAGE_TAG):
            bpy.data.objects.remove(o)
    objs = meshes()
    lo, hi = _bounds(objs) if objs else (Vector((-1, -1, 0)), Vector((1, 1, 1)))
    size, centre = max((hi - lo).length, .05), (lo + hi) / 2
    palette = {'studio': ((.8, .82, .86), 1.0, (1, .97, .92), (.75, .85, 1)), 'warm': ((.95, .75, .55), .8, (1, .72, .45), (.5, .6, 1)),
               'night': ((.03, .04, .09), .25, (.7, .8, 1), (1, .55, .3)), 'dark': ((.012, .012, .014), .15, (1, 1, 1), (.6, .7, 1))}[kind]
    world = bpy.data.worlds.get('ForgeWorld') or bpy.data.worlds.new('ForgeWorld')
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value, bg.inputs['Strength'].default_value = (*palette[0], 1), palette[1]
    bpy.context.scene.world = world

    def tag(o):
        o[STAGE_TAG] = True
        bpy.context.scene.collection.objects.link(o)
        return o

    def light(name, kind_, energy, color, pos, sz):
        ld = bpy.data.lights.new(name, 'AREA')
        ld.energy, ld.color, ld.size = energy * size ** 2 * 60, color, sz * size
        o = tag(bpy.data.objects.new(name, ld))
        o.location = centre + Vector(pos) * size
        o.rotation_euler = (centre - o.location).to_track_quat('-Z', 'Y').to_euler()

    light('Key', 'AREA', 1.0, palette[2], (1.2, -1.4, 1.6), 1.0)
    light('Fill', 'AREA', .35, palette[3], (-1.6, -.8, .6), 1.6)
    light('Rim', 'AREA', .8, (1, 1, 1), (-.3, 1.6, 1.1), .8)
    if ground:
        g = bmesh.new()
        bmesh.ops.create_grid(g, x_segments=1, y_segments=1, size=size * 40)
        fl = tag(_obj('Floor', g, mat('matte', color='#8a8a8a', rough=.7), (centre.x, centre.y, lo.z), smooth=False))
        fl[STAGE_TAG] = True
        for c in fl.users_collection:
            c.objects.unlink(fl)
        bpy.context.scene.collection.objects.link(fl)
    cam = tag(bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')))
    cam.data.lens, cam.data.clip_end = 70, size * 40
    bpy.context.scene.camera = cam
    bpy.context.scene['forge_frame'] = [centre.x, centre.y, centre.z, size]
    return cam


VIEWS = {'front': (0, 0), 'side': (90, 0), 'back': (180, 0), 'top': (0, 89), 'iso': (35, 22), 'low': (30, 5)}


def _aim(view):
    cam = bpy.context.scene.camera
    *centre, size = bpy.context.scene['forge_frame']
    az, el = VIEWS[view] if isinstance(view, str) else view
    d = size * .62 / math.tan(math.radians(14.5))
    a, e = math.radians(az - 90 + 0), math.radians(el)
    cam.location = Vector(centre) + Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * d
    cam.rotation_euler = (Vector(centre) - cam.location).to_track_quat('-Z', 'Y').to_euler()


def _engine(want):
    ids = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    if want == 'cycles' and 'CYCLES' in ids:
        return 'CYCLES'
    if want == 'eevee':
        return next((i for i in ids if i.startswith('BLENDER_EEVEE')), 'CYCLES')
    return 'BLENDER_WORKBENCH' if 'BLENDER_WORKBENCH' in ids else 'CYCLES'


def render(folder, views=('front', 'iso', 'side', 'top'), res=480, samples=24, engine='cycles'):
    """Render each view to folder/<view>.png and a contact sheet folder/sheet.png. Returns the sheet path.
    Look at the sheet once: silhouette from front and side, then iso for shape and material."""
    import numpy as np
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    if sc.camera is None:
        stage()
    sc.render.engine = _engine(engine)
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.image_settings.file_format, sc.render.film_transparent = 'PNG', False
    if sc.render.engine == 'CYCLES':
        sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = samples, True, 'CPU'
    tiles = []
    for v in views:
        _aim(v)
        path = folder / f'{v if isinstance(v, str) else "view"}.png'
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(str(path))
        arr = np.empty(len(img.pixels), dtype=np.float32)
        img.pixels.foreach_get(arr)
        tiles.append(arr.reshape(res, res, 4))
        bpy.data.images.remove(img)
    cols = 2 if len(tiles) > 2 else len(tiles)
    rows = math.ceil(len(tiles) / cols)
    sheet = np.ones((rows * res, cols * res, 4), dtype=np.float32)
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        sheet[(rows - 1 - r) * res:(rows - r) * res, c * res:(c + 1) * res] = t
    out = bpy.data.images.new('sheet', cols * res, rows * res, alpha=True)
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw, out.file_format = str(folder / 'sheet.png'), 'PNG'
    out.save()
    return str(folder / 'sheet.png')


def report(print_line=True, max_tris=None):
    """Measure instead of looking: size, triangles, open edges, loose parts, flipped or scaled objects, floating parts, floor contact."""
    objs = meshes()
    dg = bpy.context.evaluated_depsgraph_get()
    tris = open_edges = loose = ngons = 0
    issues, parts = [], []
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.evaluated_get(dg).to_mesh())
        tris += sum(len(f.verts) - 2 for f in bm.faces)
        ngons += sum(len(f.verts) > 4 for f in bm.faces)
        bad = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        # a mesh meant to be closed shows open edges; plates and cloth may legitimately have them, so report not judge
        open_edges += bad
        loose += sum(1 for v in bm.verts if not v.link_edges)
        if bad:
            issues.append(f'{o.name}: {bad} open edges')
        if min(o.scale) <= 0 or o.matrix_world.determinant() < 0:
            issues.append(f'{o.name}: negative scale, normals may be flipped')
        parts.append(o)
        bm.free()
    if not objs:
        return {'objects': 0, 'issues': ['no mesh objects']}
    lo, hi = _bounds(objs)
    dims = hi - lo
    names = [o.name for o in objs]
    for i, o in enumerate(objs):  # floating = bounding box touches no other part (with 2 % slack)
        if len(objs) > 1 and not o.parent and not o.get('forge_free'):
            a, b = _bounds([o])
            slack = .02 * max(dims)
            if not any(all(a[k] - slack <= _bounds([p])[1][k] and b[k] + slack >= _bounds([p])[0][k] for k in range(3))
                       for p in objs if p is not o):
                issues.append(f'{names[i]}: floats free of every other part')
    if abs(lo.z) > .01 * max(dims) + 1e-4:
        issues.append(f'lowest point is z={lo.z:.3f}, not on the ground (z=0)')
    if max_tris and tris > max_tris:
        issues.append(f'{tris} triangles, budget {max_tris}')
    rep = {'objects': len(objs), 'size_m': [round(x, 3) for x in dims], 'min_z': round(lo.z, 3), 'tris': tris, 'ngons': ngons,
           'open_edges': open_edges, 'loose_verts': loose, 'materials': sorted({s.material.name for o in objs for s in o.material_slots if s.material}),
           'issues': issues}
    if print_line:
        print('FORGE_REPORT ' + json.dumps(rep))
    return rep


def export(path, apply=True):
    """Write .glb / .gltf / .fbx / .obj / .blend / .usd by extension (modifiers applied first). Returns the path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    rigged = any(o.type == 'ARMATURE' for o in bpy.data.objects)
    if apply and not rigged:  # a rig keeps its modifiers: the exporter applies them while it writes the skin weights
        bake()
    ext = path.suffix.lower()
    sel = meshes() + [o for o in bpy.data.objects if o.type == 'ARMATURE']
    for o in bpy.data.objects:
        o.select_set(o in sel)
    if ext in ('.glb', '.gltf'):
        bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_apply=True, export_format='GLB' if ext == '.glb' else 'GLTF_SEPARATE')
    elif ext == '.fbx':
        bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, path_mode='COPY', embed_textures=True)
    elif ext == '.obj':
        (bpy.ops.wm.obj_export if hasattr(bpy.ops.wm, 'obj_export') else bpy.ops.export_scene.obj)(filepath=str(path), export_selected_objects=True)
    elif ext in ('.usd', '.usdc', '.usda'):
        bpy.ops.wm.usd_export(filepath=str(path), selected_objects_only=True)
    elif ext == '.blend':
        bpy.ops.wm.save_as_mainfile(filepath=str(path))
    else:
        raise ValueError('use .glb .gltf .fbx .obj .usd or .blend')
    return str(path)


# ---------------------------------------------------------------- presets: one call, a finished object
def _ground(objs):
    """Move a finished set so it stands on z = 0, centred on x = y = 0."""
    if not objs:
        return objs
    lo, hi = _bounds(objs)
    top = [o for o in objs if o.parent is None]
    for o in top:
        o.location -= Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    bpy.context.view_layer.update()
    return objs


def bottle(m='glass', cork='wood', h=.28, r=.04, **_):
    """Bottle with neck, shoulder and a stopper (h height, r body radius)."""
    o = lathe('bottle', [(0, 0), (r * .9, 0), (r, .01 * h * 4), (r, h * .55), (r * .85, h * .68), (r * .32, h * .8), (r * .3, h * .95),
                         (r * .36, h * .97), (r * .3, h * .985), (r * .26, h * .95), (r * .27, h * .8), (r * .8, h * .66), (r * .93, h * .55), (r * .93, .012), (0, .012)], mat_=m)
    s = cyl('stopper', r * .32, h * .09, (0, 0, h * 1.0), cork, bevel=.002)
    return [o, s]


def mug(m='ceramic', h=.095, r=.04, **_):
    """Mug with a rolled rim and a looped handle."""
    body = lathe('mug', [(0, .004), (r * .9, .004), (r, .012), (r, h - .004), (r * 1.04, h), (r * .96, h), (r * .93, h - .006), (r * .93, .012), (0, .012)], mat_=m)
    hdl = tube('handle', [(r * .98, 0, h * .78), (r * 1.7, 0, h * .8), (r * 1.8, 0, h * .35), (r * .98, 0, h * .2)], .0065, m)
    return [body, hdl]


def table(m='wood', w=1.4, d=.8, h=.75, top=.04, **_):
    """Table: top with a soft edge, four tapered legs and an apron under the top."""
    parts = [box('top', (w, d, top), (0, 0, h - top / 2), m, bevel=.006)]
    lx, ly = w / 2 - .06, d / 2 - .06
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        parts.append(cyl(f'leg{i}', .03, h - top, (sx * lx, sy * ly, (h - top) / 2), m, r2=.022, seg=20))
    parts += [box('apron_a', (w - .1, .02, .07), (0, ly, h - top - .035), m, bevel=.003), box('apron_b', (w - .1, .02, .07), (0, -ly, h - top - .035), m, bevel=.003),
              box('apron_c', (.02, d - .1, .07), (lx, 0, h - top - .035), m, bevel=.003), box('apron_d', (.02, d - .1, .07), (-lx, 0, h - top - .035), m, bevel=.003)]
    return parts


def chair(m='wood', seat_m='fabric', h=.46, w=.42, **_):
    """Chair: padded seat, four legs, stretchers, back with two posts and a rail."""
    parts = [box('seat', (w, w, .05), (0, 0, h), seat_m, bevel=.012)]
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        parts.append(cyl(f'leg{i}', .02, h - .025, (sx * (w / 2 - .03), sy * (w / 2 - .03), (h - .025) / 2), m, r2=.016, seg=16))
    for sx in (-1, 1):
        parts.append(box(f'post{sx}', (.03, .03, .45), (sx * (w / 2 - .03), -(w / 2 - .03), h + .225), m, bevel=.005))
        parts.append(box(f'stretch{sx}', (.015, w - .08, .015), (sx * (w / 2 - .03), 0, .15), m))
    parts += [box('rail_top', (w - .02, .03, .09), (0, -(w / 2 - .03), h + .38), m, bevel=.008), box('rail_low', (w - .06, .02, .06), (0, -(w / 2 - .03), h + .2), m, bevel=.005)]
    return parts


def lantern(m='iron', glass='tint', light='glow', h=.34, r=.08, **_):
    """Lantern: base, four posts, glass, flame, conical cap and a ring handle."""
    parts = [cyl('base', r * 1.1, .025, (0, 0, .0125), m, seg=8, bevel=.003), cyl('cap_base', r * 1.1, .02, (0, 0, h), m, seg=8, bevel=.003),
             cyl('cap', r * 1.05, h * .28, (0, 0, h + h * .14 + .01), m, r2=.015, seg=8), cyl('glass', r * .95, h - .03, (0, 0, h / 2), glass, seg=8),
             sphere('flame', r * .32, (0, 0, h * .38), light, (1, 1, 1.6), 16)]
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        parts.append(cyl(f'post{i}', .007, h, (r * .98 * math.cos(a), r * .98 * math.sin(a), h / 2), m, seg=8))
    parts.append(tube('ring', [(r * .7 * math.cos(t), 0, h * 1.28 + r * .7 * math.sin(t) * .8 + r * .55) for t in [i * math.tau / 12 for i in range(12)]], .006, m, cyclic=True, smooth=False))
    return parts


def tree(trunk='bark', leaf='leaf', h=3.5, seed=3, **_):
    """Tree: tapered trunk with root flare, forked branches, clustered noisy crowns."""
    parts = [lathe('trunk', [(0, 0), (h * .075, 0), (h * .05, h * .06), (h * .035, h * .4), (h * .022, h * .62), (0, h * .62)], mat_=trunk, seg=14)]
    import random
    rnd = random.Random(seed)
    top = h * .58
    for i in range(5):
        a = i * math.tau / 5 + rnd.random() * .6
        end = (math.cos(a) * h * .22, math.sin(a) * h * .22, top + h * (.1 + .08 * rnd.random()))
        parts.append(tube(f'branch{i}', [(0, 0, top * .8), (end[0] * .4, end[1] * .4, top * .95), end], h * .014, trunk, taper=.5))
        n = sphere(f'crown{i}', h * (.16 + .04 * rnd.random()), (end[0], end[1], end[2] + h * .06), leaf, (1, 1, .8), 20)
        for v in n.data.vertices:  # lumpy edge so it does not read as a ball
            v.co *= 1 + .22 * noise.noise(v.co * 7 + Vector((i, seed, 0)))
        parts.append(n)
    parts.append(sphere('crown_top', h * .2, (0, 0, h * .8), leaf, (1, 1, .85), 20))
    return parts


def house(wall='plaster', roof='brick', w=6.0, d=4.5, h=2.7, floors=1, **_):
    """Small house: walls, gable roof with overhang, door, windows with frames and glass, chimney, plinth."""
    H = h * floors
    parts = [box('plinth', (w + .2, d + .2, .3), (0, 0, .15), 'concrete'), box('walls', (w, d, H), (0, 0, .3 + H / 2), wall)]
    rh = d * .38
    roof_m = bpy.data.meshes.new('roof')
    bm = bmesh.new()
    ov = .35
    pts = [(-w / 2 - ov, -d / 2 - ov, 0), (w / 2 + ov, -d / 2 - ov, 0), (w / 2 + ov, d / 2 + ov, 0), (-w / 2 - ov, d / 2 + ov, 0)]
    vs = [bm.verts.new(p) for p in pts] + [bm.verts.new((-w / 2 - ov, 0, rh + .2)), bm.verts.new((w / 2 + ov, 0, rh + .2))]
    bm.faces.new((vs[0], vs[1], vs[5], vs[4]))
    bm.faces.new((vs[2], vs[3], vs[4], vs[5]))
    bm.faces.new((vs[0], vs[4], vs[3]))
    bm.faces.new((vs[1], vs[2], vs[5]))
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=.12)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    r = _obj('roof', bm, roof, (0, 0, .3 + H), smooth=False)
    parts.append(finish(r, bevel=.01))
    parts.append(box('door', (1.0, .08, 2.1), (0, -d / 2 - .02, .3 + 1.05), 'darkwood', bevel=.01))
    parts.append(box('door_frame', (1.2, .06, 2.2), (0, -d / 2 - .005, .3 + 1.1), 'white', bevel=.01))
    for f in range(floors):
        for i, x in enumerate((-w * .3, w * .3)):
            zc = .3 + h * f + h * .55
            parts += [box(f'frame{f}{i}', (1.3, .1, 1.3), (x, -d / 2, zc), 'white', bevel=.01), box(f'glass{f}{i}', (1.1, .05, 1.1), (x, -d / 2 - .03, zc), 'tint'),
                      box(f'sill{f}{i}', (1.5, .2, .06), (x, -d / 2 - .06, zc - .68), 'stone', bevel=.01)]
    parts.append(box('chimney', (.6, .6, rh + .9), (w * .28, d * .1, .3 + H + (rh + .9) / 2 - .1), 'brick', bevel=.01))
    return parts


def car(paint='paint', h=1.35, L=4.4, W=1.8, **_):
    """Car: lofted body shell, glass greenhouse, four wheels with tyres and rims, lights and bumpers."""
    xs = [(-L / 2, .70, .35, .72), (-L * .38, .88, .22, .84), (-L * .15, .9, .22, .92), (L * .1, .9, .22, .9), (L * .35, .86, .22, .74), (L / 2, .62, .3, .58)]
    rings = [[(x, wid * math.sin(math.tau * i / 20), z0 + (z1 - z0) * (1 - math.cos(math.tau * i / 20)) / 2) for i in range(20)] for x, wid, z0, z1 in xs]
    body = loft('body', rings, (0, 0, .12), paint, level=2)
    gh = loft('glass_house', [[(x, w_ * math.sin(math.tau * i / 16), z0 + (z1 - z0) * (1 - math.cos(math.tau * i / 16)) / 2) for i in range(16)]
                              for x, w_, z0, z1 in ((-L * .22, .72, .78, .8), (-L * .12, .74, .8, 1.34), (L * .1, .74, .8, 1.3), (L * .25, .72, .78, .82))], (0, 0, .12), 'tint', level=1)
    parts = [body, gh]
    for i, (x, y) in enumerate(((L * .3, 1), (L * .3, -1), (-L * .3, 1), (-L * .3, -1))):
        tyre = lathe(f'tyre{i}', [(.2, -.12), (.33, -.12), (.37, -.08), (.38, 0), (.37, .08), (.33, .12), (.2, .12), (.2, -.12)], mat_='rubber', seg=36)
        tyre.rotation_euler = (math.radians(90), 0, 0)
        tyre.location = (x, y * (W / 2 - .02), .38)
        rim = lathe(f'rim{i}', [(0, .1), (.22, .1), (.24, .05), (.2, -.1), (0, -.1)], mat_='chrome', seg=24)
        rim.rotation_euler = tyre.rotation_euler
        rim.location = (x, y * (W / 2 - .02), .38)
        parts += [tyre, rim]
    for s in (-1, 1):
        parts.append(box(f'headlight{s}', (.08, .3, .1), (L / 2 - .02, s * .55, .62), 'glow', bevel=.015))
        parts.append(box(f'taillight{s}', (.06, .32, .08), (-L / 2 + .02, s * .55, .72), 'plastic', bevel=.012))
    return parts


BUILDS = {  # width of torso/limbs, limb thickness, head size, all relative to the average adult
    'average': (1.0, 1.0, 1.0, 7.5), 'slim': (.88, .85, 1.0, 7.75), 'stocky': (1.18, 1.2, 1.0, 7.2), 'child': (.9, .95, 1.28, 5.5), 'heroic': (1.12, 1.05, .92, 8.0)}


def humanoid(h=1.75, build='average', skin='skin', shirt='cotton', pants='denim', shoes='leather', hair='hair', hair_style='short',
             eyes='#3d6f8c', clothed=True, rig=False, **_):
    """Clothed figure in one skin, 7.5 heads, rigged on request; shirt, pants and shoes get real fabric textures.
    One continuous body (Skin modifier on a joint graph), clothed by zone:
    shirt, trousers, shoes, belt and collar rings, face with eyes, nose and ears, hair. build: average slim stocky child heroic.
    shirt/pants/shoes take any textile or material preset (cotton denim wool linen silk velvet leather) or '#colour'.
    clothed=False leaves bare skin for you to dress. rig=True adds an armature with automatic weights."""
    wide, thick, head, heads = BUILDS[build]
    u = h / heads
    W = lambda v: v * wide
    T = lambda v: v * thick
    J = {}  # joint: (x, y, z, radius_x, radius_y)
    J['pelvis'] = (0, 0, h - 3.85 * u, W(.5) * u, .34 * u)
    J['waist'] = (0, 0, h - 3.0 * u, W(.44) * u, .3 * u)
    J['chest'] = (0, 0, h - 1.95 * u, W(.55) * u, .36 * u)
    J['neck0'] = (0, 0, h - 1.3 * u, .17 * u, .17 * u)
    J['neck1'] = (0, .01 * u, h - .8 * u * head, .16 * u, .17 * u)
    edges = [('pelvis', 'waist'), ('waist', 'chest'), ('chest', 'neck0'), ('neck0', 'neck1')]
    for side, sg in (('L', 1), ('R', -1)):
        ax = lambda v: sg * v
        J['clav' + side] = (ax(W(.45) * u), 0, h - 1.5 * u, .2 * u, .2 * u)
        J['shoulder' + side] = (ax(W(.82) * u), 0, h - 1.62 * u, T(.2) * u, T(.2) * u)
        J['elbow' + side] = (ax(W(.98) * u), .02 * u, h - 3.1 * u, T(.15) * u, T(.15) * u)
        J['wrist' + side] = (ax(W(1.08) * u), .08 * u, h - 4.1 * u, T(.085) * u, T(.075) * u)
        J['palm' + side] = (ax(W(1.1) * u), .1 * u, h - 4.45 * u, T(.1) * u, T(.04) * u)
        J['fingers' + side] = (ax(W(1.11) * u), .11 * u, h - 4.85 * u, T(.085) * u, T(.03) * u)
        J['thumb' + side] = (ax(W(1.0) * u), .2 * u, h - 4.45 * u, T(.04) * u, T(.04) * u)
        J['hip' + side] = (ax(W(.36) * u), 0, h - 4.0 * u, T(.27) * u, T(.27) * u)
        J['knee' + side] = (ax(W(.38) * u), .03 * u, h - 5.65 * u, T(.18) * u, T(.18) * u)
        J['ankle' + side] = (ax(W(.4) * u), 0, .3 * u, T(.105) * u, T(.105) * u)
        J['heel' + side] = (ax(W(.4) * u), -.12 * u, .1 * u, T(.11) * u, T(.1) * u)
        J['toe' + side] = (ax(W(.4) * u), .75 * u, .09 * u, T(.12) * u, T(.075) * u)
        edges += [('chest', 'clav' + side), ('clav' + side, 'shoulder' + side), ('shoulder' + side, 'elbow' + side), ('elbow' + side, 'wrist' + side),
                  ('wrist' + side, 'palm' + side), ('palm' + side, 'fingers' + side), ('palm' + side, 'thumb' + side),
                  ('pelvis', 'hip' + side), ('hip' + side, 'knee' + side), ('knee' + side, 'ankle' + side), ('ankle' + side, 'heel' + side), ('ankle' + side, 'toe' + side)]
    J = {k: (x, -y, z, rx, ry) for k, (x, y, z, rx, ry) in J.items()}  # figures look along -Y, like Blender's front view and glTF
    bm = bmesh.new()
    skin_layer = bm.verts.layers.skin.verify()
    vert = {}
    for name, (x, y, z, rx, ry) in J.items():
        v = bm.verts.new((x, y, z))
        v[skin_layer].radius = (rx * 1.55, ry * 1.55)
        vert[name] = v
    vert['pelvis'][skin_layer].use_root = True
    for p, q in edges:
        bm.edges.new((vert[p], vert[q]))
    body = _obj('body', bm, skin, smooth=True)
    m = body.modifiers.new('Skin', 'SKIN')
    m.use_smooth_shade, m.branch_smoothing = True, .6
    sub = body.modifiers.new('Subsurf', 'SUBSURF')
    sub.levels = sub.render_levels = 2
    bake([body])
    parts = [body]
    skin_m, shirt_m, pants_m, shoe_m = mat(skin), mat(shirt), mat(pants), mat(shoes)
    if clothed:
        for m_ in (shirt_m, pants_m, shoe_m):
            body.data.materials.append(m_)
        top = h - 1.25 * u
        for poly in body.data.polygons:
            c = poly.center
            ax_ = abs(c.x)
            i = 0
            if c.z < .34 * u and ax_ < W(.7) * u:
                i = 3  # shoes
            elif c.z < h - 3.2 * u:
                i = 2 if ax_ < .88 * W(1) * u else 0  # trousers; forearms and hands stay skin
            elif c.z < top:
                i = 1  # shirt with short sleeves
            poly.material_index = i
    # collar, belt and hems: thin rings that give cloth a thickness and an edge
    if clothed:
        ring = lambda n, r, z, rr, mt, sc=(1, 1, 1): _ring(n, r, z, rr, mt, sc)
        parts.append(ring('collar', .27 * u, h - 1.2 * u, .04 * u, shirt, (1, 1.05, 1)))
        parts.append(ring('belt', W(.7) * u, h - 3.2 * u, .07 * u, 'leather', (1, .72, 1)))
        for sg in (1, -1):
            parts.append(_cuff(f'hem{sg}', (sg * W(.38) * u, 0, .34 * u), T(.11) * u, pants))
    # head: an egg skinned over rings (wide at the cheek, narrow at the chin), then face parts placed from its radius R
    R = .5 * u * head
    zc = h - R
    prof = [(0.0, .02), (.1, .42), (.22, .66), (.38, .86), (.55, .97), (.72, 1.0), (.86, .9), (.96, .62), (1.0, .08)]
    rings = [ellipse(R * w_ * .9, R * w_ * (1.0 if t > .4 else .86), zc - R + 2 * R * t, 24, 0, R * .04 * (1 - t) if False else 0) for t, w_ in prof]
    head_o = loft('head', rings, mat_=skin, level=2)
    parts.append(head_o)
    for sg in (1, -1):
        parts.append(sphere(f'eye{sg}', .13 * R, (sg * .36 * R, -.8 * R, zc + .08 * R), 'eye', (1, 1, 1), 16))
        parts.append(sphere(f'iris{sg}', .075 * R, (sg * .36 * R, -.9 * R, zc + .08 * R), mat('iris', color=eyes), (1, .4, 1), 12))
        parts.append(sphere(f'ear{sg}', .17 * R, (sg * .88 * R, 0, zc - .05 * R), skin, (.3, .7, 1), 12))
    parts.append(sphere('nose', .13 * R, (0, -.9 * R, zc - .2 * R), skin, (.7, 1, 1.2), 12))
    parts.append(sphere('mouth', .2 * R, (0, -.82 * R, zc - .5 * R), mat('#b5544f', rough=.4), (1.3, .3, .4), 12))
    hs = sphere('hair', R * 1.06, (0, .05 * R, zc + .1 * R), hair, (.95, 1.0, 1.0), 28)
    if hair_style == 'bald':
        bpy.data.objects.remove(hs)
    else:
        for v in hs.data.vertices:  # leave the face open: pull the lower front of the shell back to a hairline
            if v.co.y < 0 and v.co.z < .4 * R:
                v.co.y *= .3
                v.co.z = max(v.co.z, -.2 * R)
            if hair_style == 'long' and v.co.y > -.1 * R and v.co.z < .1 * R:
                v.co.z -= (.1 * R - v.co.z) * 1.6
            v.co *= 1 + .02 * noise.noise(v.co * 40)
        parts.append(hs)
    for o in parts[1:]:
        if o.type == 'MESH' and o.name.startswith(('eye', 'iris', 'ear', 'nose', 'mouth', 'hair')):
            for poly in o.data.polygons:
                poly.use_smooth = True
    if rig:
        _rig(parts, J, h)
    return parts


def _ring(name, r, z, rr, material, sc=(1, 1, 1)):
    o = lathe(name, [(r + rr * math.cos(t), rr * math.sin(t)) for t in [i * math.tau / 10 for i in range(10)]], (0, 0, z), material, seg=36, close=True)
    o.scale = sc
    return o


def _cuff(name, loc, r, material):
    o = _ring(name, r, 0, r * .12, material)
    o.location = loc
    return o


def _rig(parts, J, h):
    """Armature with a bone per joint chain, parented with automatic weights (needs the objects in the view layer)."""
    arm = bpy.data.armatures.new('Rig')
    ao = bpy.data.objects.new('Rig', arm)
    _col().objects.link(ao)
    bpy.context.view_layer.objects.active = ao
    bpy.ops.object.mode_set(mode='EDIT')
    chains = [('pelvis', 'waist'), ('waist', 'chest'), ('chest', 'neck0'), ('neck0', 'neck1')]
    for s in 'LR':
        chains += [('chest', 'shoulder' + s), ('shoulder' + s, 'elbow' + s), ('elbow' + s, 'wrist' + s), ('wrist' + s, 'fingers' + s),
                   ('pelvis', 'knee' + s), ('knee' + s, 'ankle' + s), ('ankle' + s, 'toe' + s)]
    made = {}
    for a, b in chains:
        eb = arm.edit_bones.new(f'{a}>{b}')
        eb.head, eb.tail = J[a][:3], J[b][:3]
        if a in made:
            eb.parent = made[a]
        made.setdefault(b, eb)
        made.setdefault(a, eb)
    bpy.ops.object.mode_set(mode='OBJECT')
    body = parts[0]
    for o in bpy.data.objects:
        o.select_set(False)
    body.select_set(True)
    ao.select_set(True)
    bpy.context.view_layer.objects.active = ao
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    parts.append(ao)


def sword(blade='steel', grip='leather', metal='brass', L=1.0, **_):
    """Arming sword: tapered diamond blade with fuller, crossguard, wrapped grip, pommel (L = blade length)."""
    ring = lambda z, w, t: [(w, 0, z), (0, t, z), (-w, 0, z), (0, -t, z)]
    b = loft('blade', [ring(0, .025, .007), ring(L * .6, .022, .006), ring(L * .93, .014, .004), ring(L, 0.001, .001)], (0, 0, .24 + .09), blade, level=0)
    finish(b, bevel=.0015)
    return [b, box('guard', (.22, .03, .03), (0, 0, .325), metal, bevel=.008), cyl('grip', .014, .21, (0, 0, .22), grip, seg=12, bevel=.003),
            sphere('pommel', .03, (0, 0, .105), metal, seg=16)]


def plant(pot='ceramic', leaf='leaf', soil='darkwood', n=9, seed=2, **_):
    """Potted plant: pot, soil, curved stems with leaf blades fanned around."""
    import random
    rnd = random.Random(seed)
    parts = [lathe('pot', [(0, 0), (.07, 0), (.1, .16), (.115, .165), (.115, .18), (.095, .18), (.095, .165), (.065, .02), (0, .02)], mat_=pot), cyl('soil', .095, .02, (0, 0, .165), soil, seg=24)]
    for i in range(n):
        a = i * math.tau / n + rnd.random() * .4
        tip = (math.cos(a) * .22, math.sin(a) * .22, .45 + rnd.random() * .15)
        parts.append(tube(f'stem{i}', [(0, 0, .17), (math.cos(a) * .05, math.sin(a) * .05, .3), tip], .004, leaf))
        lf = sphere(f'leaf{i}', .09, tip, leaf, (1, .45, .1), 12)
        lf.rotation_euler = (0, math.radians(30), a)
        parts.append(lf)
    return parts


def rocks(m='stone', n=5, spread=1.2, seed=4, **_):
    """Scatter of boulders of different size and seed on the ground."""
    import random
    rnd = random.Random(seed)
    out = [rock(f'rock{i}', .18 + rnd.random() * .35, seed + i, .3, .65, (rnd.uniform(-spread, spread), rnd.uniform(-spread, spread), 0), m) for i in range(n)]
    for o in out:
        o['forge_free'] = True
        o.location.z = -min(v.co.z for v in o.data.vertices)  # each stone sits on the ground
    return out


BUILDERS = {f.__name__: f for f in (bottle, mug, table, chair, lantern, tree, house, car, humanoid, sword, plant, rocks)}
PARTS = {f.__name__: f for f in (box, cyl, sphere, lathe, extrude, tube, loft, rock, limb)}


def _material_args(kw):
    """JSON says "mat": "brass" (or "material"); the helpers take mat_, builders take m/skin/... as given."""
    kw = dict(kw)
    if 'mat' in kw:
        kw['mat_'] = kw['material'] = kw.pop('mat')
    return kw


def build(preset, ground=True, **kw):
    """Make one preset by name (see BUILDERS) and stand it on the ground. kw: size and material arguments of that preset."""
    _need()
    if preset not in BUILDERS:
        raise ValueError(f'unknown preset {preset!r}; choose from {", ".join(BUILDERS)}')
    kw = dict(kw)
    if 'mat' in kw:
        kw['m'] = kw.pop('mat')
    objs = BUILDERS[preset](**kw)
    return _ground(objs) if ground else objs


def run_spec(spec):
    """Execute a spec dict (see the module docstring). Returns the report."""
    _need()
    reset(spec.get('unit', 'm'))
    objs = []
    for item in spec.get('make', []):
        item = dict(item)
        loc = item.pop('loc', None)
        got = build(item.pop('preset'), **item)
        if loc:
            for o in got:
                if o.parent is None:
                    o.location += Vector(loc)
        objs += got
    for item in spec.get('parts', []):
        item = _material_args(item)
        kind = item.pop('kind')
        if kind not in PARTS:
            raise ValueError(f'unknown part kind {kind!r}; choose from {", ".join(PARTS)}')
        mirror_axis = item.pop('mirror', None)
        fin = item.pop('finish', None)
        o = PARTS[kind](**item)
        if fin is not None:
            finish(o, hard=bool(fin) and fin != 'organic', level=2)
        if mirror_axis:
            mirror(o, mirror_axis if isinstance(mirror_axis, str) else 'x')
        objs.append(o)
    bpy.context.view_layer.update()
    if spec.get('ground', True) and spec.get('parts') and not spec.get('make'):
        _ground(objs)
    rep = report(max_tris=spec.get('max_tris'))
    out = spec.get('render')
    if out or spec.get('stage'):
        stage(spec.get('stage', 'studio'))
    if out:
        print('FORGE_SHEET ' + render(out, tuple(spec.get('views', ('front', 'iso', 'side', 'top'))), spec.get('res', 480), spec.get('samples', 24), spec.get('engine', 'cycles')))
    if spec.get('export'):
        print('FORGE_EXPORT ' + export(spec['export']))
    return rep


def _main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if not argv:
        raise SystemExit('usage: blender -b --factory-startup --disable-autoexec --python forge.py -- spec.json')
    spec = json.loads(Path(argv[0]).read_text(encoding='utf-8'))
    run_spec(spec)


if __name__ == '__main__' and bpy is not None:
    _main()
