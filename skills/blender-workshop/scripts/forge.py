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
    k = {'plain': 1000, 'twill': 900, 'knit': 260, 'slub': 700, 'satin': 1400, 'pile': 500, 'strand': 1400}[kind]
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
    mix.inputs[6].default_value = tuple(c * .82 for c in base[:3]) + (1,)
    mix.inputs[7].default_value = tuple(min(1, c * 1.06) for c in base[:3]) + (1,)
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


CLOSE = {  # name: (x, z) as fractions of half-width / height, size as a fraction of height, azimuth, elevation
    'face': (0, .935, .085, 0, 3), 'profile': (0, .935, .085, 90, 3), 'three_quarter': (0, .935, .09, 40, 5), 'hands': (.82, .6, .2, 25, 20),
    'torso': (0, .72, .3, 15, 5), 'feet': (.2, .06, .22, 30, 15), 'legs': (0, .3, .5, 20, 5),
}


def _aim(view):
    cam = bpy.context.scene.camera
    *centre, size = bpy.context.scene['forge_frame']
    if isinstance(view, str) and view in CLOSE:  # a close-up of the figure: framed from its own bounds, so any height works
        objs = meshes()
        lo, hi = _bounds(objs)
        fx, fz, fs, az, el = CLOSE[view]
        height = hi.z - lo.z
        centre = [(lo.x + hi.x) / 2 + fx * (hi.x - lo.x) / 2, (lo.y + hi.y) / 2 - .05 * height / 1.75, lo.z + fz * height]
        size = fs * height * 1.8
    else:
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
        path = folder / f'{v if isinstance(v, str) else "view"}.png'  # names: front side back top iso low face profile three_quarter hands torso feet legs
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
        if bad and not o.get('forge_open'):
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
    lo, hi = _bounds([o for o in objs if o.type == 'MESH'] or objs)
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


# ---------------------------------------------------------------- people: the CC0 MakeHuman base mesh
MPFB_SHA = '30c159e4632ce72a6c0c6ec9650987cf432608cc'  # pinned: the files below never change under you
MPFB_RAW = f'https://raw.githubusercontent.com/makehumancommunity/mpfb2/{MPFB_SHA}/src/mpfb/data/'
AGES, GENDERS, RACES = ('baby', 'child', 'young', 'old'), ('female', 'male'), ('african', 'asian', 'caucasian')
LEVELS = (('min', 'average', 'max'))


def asset_dir():
    """Where the human base mesh is kept: $FORGE_ASSETS, else the user cache folder of the OS."""
    import os
    if os.environ.get('FORGE_ASSETS'):
        return Path(os.environ['FORGE_ASSETS'])
    base = os.environ.get('LOCALAPPDATA') or os.environ.get('XDG_CACHE_HOME') or str(Path.home() / '.cache')
    return Path(base) / 'blender-workshop' / 'human'


def asset_list():
    """(url path, cache name) of every file the person builder reads: ~13 MB, CC0 (MakeHuman community, MPFB 2)."""
    files = [('3dobjs/base.obj', 'base.obj'), ('rigs/standard/rig.default.json', 'rig.json'), ('rigs/standard/weights.default.json', 'weights.json')]
    for g in GENDERS:
        for a in AGES:
            for m in LEVELS:
                for w in LEVELS:
                    n = f'universal-{g}-{a}-{m}muscle-{w}weight.target.gz'
                    files.append((f'targets/macrodetails/{n}', n))
    for r in RACES:
        for g in GENDERS:
            for a in AGES:
                n = f'{r}-{g}-{a}.target.gz'
                files.append((f'targets/macrodetails/{n}', n))
    return files


def ensure_assets(download=True):
    """Make sure the base mesh files are in asset_dir(); download the missing ones (raw.githubusercontent.com, no login)."""
    import urllib.request
    root = asset_dir()
    root.mkdir(parents=True, exist_ok=True)
    for remote, name in asset_list():
        path = root / name
        if path.is_file() and path.stat().st_size:
            continue
        if not download:
            raise FileNotFoundError(f'{path} is missing: run `workshop.py assets` once (needs internet), or set FORGE_ASSETS')
        with urllib.request.urlopen(MPFB_RAW + remote, timeout=60) as response:
            data = response.read()
        tmp = path.with_suffix(path.suffix + '.part')
        tmp.write_bytes(data)
        tmp.replace(path)
    note = root / 'LICENSE.txt'
    if not note.exists():
        note.write_text('Base mesh, targets, rig and weights: MakeHuman community, MPFB 2 (github.com/makehumancommunity/mpfb2), '
                        'released under CC0 1.0. Pinned to ' + MPFB_SHA + '.\n', encoding='utf-8')
    return root


def _axis_weights(g, age_years, muscle, weight):
    """MakeHuman's macro blend: each axis gives two neighbouring targets and their weights."""
    ages = [(1, 'baby'), (11, 'child'), (25, 'young'), (90, 'old')]
    a = min(max(age_years, 1), 90)
    out_age = {}
    for (y0, n0), (y1, n1) in zip(ages, ages[1:]):
        if y0 <= a <= y1:
            t = (a - y0) / (y1 - y0)
            out_age = {n0: 1 - t, n1: t}
            break
    lvl = lambda v, lo: {lo + 'x': 0} if False else ({'min': 1 - 2 * v, 'average': 2 * v} if v < .5 else {'average': 2 - 2 * v, 'max': 2 * v - 1})
    return {'gender': {'female': 1 - g, 'male': g}, 'age': out_age, 'muscle': lvl(muscle, ''), 'weight': lvl(weight, '')}


def human_shape(gender=.5, age=28, muscle=.5, weight=.5, race=None):
    """Vertex offsets (decimetres, MakeHuman units) of the macro blend, as {index: [dx, dy, dz]}.
    race = {'caucasian': 1} or any mix of african / asian / caucasian (default: caucasian)."""
    import gzip
    ax = _axis_weights(gender, age, muscle, weight)
    root = asset_dir()
    delta = {}

    def add(name, k):
        with gzip.open(root / name, 'rt') as fh:
            for line in fh:
                p = line.split()
                if len(p) == 4 and not line.startswith('#'):
                    d = delta.setdefault(int(p[0]), [0.0, 0.0, 0.0])
                    d[0] += float(p[1]) * k
                    d[1] += float(p[2]) * k
                    d[2] += float(p[3]) * k
    mix = race or {'caucasian': 1.0}
    total = sum(mix.values())
    for r, wr in mix.items():
        for g, wg in ax['gender'].items():
            for a, wa in ax['age'].items():
                if wr * wg * wa / total > 1e-4:
                    add(f'{r}-{g}-{a}.target.gz', wr * wg * wa / total)
    for g, wg in ax['gender'].items():
        for a, wa in ax['age'].items():
            for m, wm in ax['muscle'].items():
                for w, ww in ax['weight'].items():
                    if wg * wa * wm * ww > 1e-4:
                        add(f'universal-{g}-{a}-{m}muscle-{w}weight.target.gz', wg * wa * wm * ww)
    return delta


def _read_base():
    """Parse base.obj into vertices, body faces (with uv) and the vertex indices of each helper/joint group."""
    verts, uvs, faces, groups, cur = [], [], [], {}, None
    with open(asset_dir() / 'base.obj', encoding='utf-8') as fh:
        for line in fh:
            if line.startswith('v '):
                verts.append(tuple(map(float, line.split()[1:4])))
            elif line.startswith('vt '):
                uvs.append(tuple(map(float, line.split()[1:3])))
            elif line.startswith('g '):
                cur = line[2:].strip()
            elif line.startswith('f '):
                idx = [tuple(int(i) - 1 if i else -1 for i in tok.split('/')[:2]) for tok in line.split()[1:]]
                if cur == 'body':
                    faces.append(idx)
                else:
                    groups.setdefault(cur, set()).update(i[0] for i in idx)
    return verts, uvs, faces, groups


def _blender_xyz(p, scale):
    return Vector((p[0] * scale, -p[2] * scale, p[1] * scale))  # MakeHuman is Y-up, faces +Z; Blender is Z-up, front view looks along +Y


def person_body(name='body', gender=.5, age=28, muscle=.5, weight=.5, h=None, material='skin', race=None):
    """The CC0 MakeHuman body in Blender units. Returns (object, joints) where joints maps group names to centres."""
    ensure_assets()
    verts, uvs, faces, groups = _read_base()
    delta = human_shape(gender, age, muscle, weight, race)
    pts = []
    for i, p in enumerate(verts):
        d = delta.get(i)
        pts.append((p[0] + d[0], p[1] + d[1], p[2] + d[2]) if d else p)
    nbody = max(i[0] for f in faces for i in f) + 1
    low = min(p[1] for p in pts[:nbody])
    top = max(p[1] for p in pts[:nbody])
    scale = (h / ((top - low))) if h else .1
    shifted = [(p[0], p[1] - low, p[2]) for p in pts]
    bm = bmesh.new()
    bv = [bm.verts.new(_blender_xyz(p, scale)) for p in shifted[:nbody]]
    uv_layer = bm.loops.layers.uv.verify()
    for f in faces:
        try:
            face = bm.faces.new([bv[i[0]] for i in f])
        except ValueError:
            continue
        for loop, i in zip(face.loops, f):
            if i[1] >= 0:
                loop[uv_layer].uv = uvs[i[1]]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = _obj(name, bm, material, smooth=True)
    joints = {g: sum((_blender_xyz(shifted[i], scale) for i in ids), Vector()) / len(ids) for g, ids in groups.items() if g.startswith('joint-')}
    joints['_scale'] = scale
    joints['_all'] = [_blender_xyz(p, scale) for p in shifted]
    return obj, joints


SKIN_TONES = {'pale': '#efc9b4', 'fair': '#e2b08f', 'olive': '#c99a72', 'tan': '#b9825a', 'brown': '#8a5a3c', 'dark': '#5b3b2b'}
# colour, melanin, redness (Principled Hair BSDF) for realistic strands
HAIR_COLORS = {'black': ('#14100e', .95, 0), 'darkbrown': ('#2a1b12', .85, .05), 'brown': ('#4a2f1d', .85, .04), 'chestnut': ('#6a3a1f', .7, .2),
               'auburn': ('#7a3418', .45, .6), 'red': ('#9a3a1a', .3, 1.0), 'blond': ('#c9a063', .12, .1), 'platinum': ('#e0d2ae', .04, 0),
               'grey': ('#8c8b88', .02, 0), 'white': ('#d9d8d4', 0, 0)}


def _vnode(nt, kind, **kw):
    n = nt.nodes.new(kind)
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def _link(nt, a, b):
    nt.links.new(a, b)


def skin_material(tone='fair', mouth_z=1.58, bump=1.0):
    """Skin: subsurface, colour breakup, fine pores and wrinkles, darker lips (placed by the face landmarks)."""
    base = _rgb(SKIN_TONES.get(tone, tone))
    m = bpy.data.materials.new('skin_' + str(tone))
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, bsdf = _vnode(nt, 'ShaderNodeOutputMaterial'), _vnode(nt, 'ShaderNodeBsdfPrincipled')
    _link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    tc = _vnode(nt, 'ShaderNodeTexCoord')
    # colour breakup: slightly redder and darker patches
    blotch = _vnode(nt, 'ShaderNodeTexNoise')
    blotch.inputs['Scale'].default_value, blotch.inputs['Detail'].default_value = 9, 4
    _link(nt, tc.outputs['Object'], blotch.inputs['Vector'])
    mix = _vnode(nt, 'ShaderNodeMix', data_type='RGBA')
    mix.inputs[6].default_value = base
    mix.inputs[7].default_value = (base[0] * .92, base[1] * .66, base[2] * .6, 1)
    _link(nt, blotch.outputs['Fac'], mix.inputs['Factor'])
    # lips: an ellipse around the mouth in object space
    mp = _vnode(nt, 'ShaderNodeMapping')
    mp.inputs['Location'].default_value = (0, 0, -mouth_z)
    mp.inputs['Scale'].default_value = (1 / .03, 1, 1 / .0105)
    _link(nt, tc.outputs['Object'], mp.inputs['Vector'])
    sep = _vnode(nt, 'ShaderNodeSeparateXYZ')
    _link(nt, mp.outputs['Vector'], sep.inputs['Vector'])
    comb = _vnode(nt, 'ShaderNodeCombineXYZ')
    _link(nt, sep.outputs['X'], comb.inputs['X'])
    _link(nt, sep.outputs['Z'], comb.inputs['Z'])
    ln = _vnode(nt, 'ShaderNodeVectorMath', operation='LENGTH')
    _link(nt, comb.outputs['Vector'], ln.inputs[0])
    front = _vnode(nt, 'ShaderNodeMath', operation='LESS_THAN')  # only the front of the head: y < -0.06
    _link(nt, sep.outputs['Y'], front.inputs[0])
    front.inputs[1].default_value = -.06
    lipramp = _vnode(nt, 'ShaderNodeValToRGB')
    lipramp.color_ramp.elements[0].position, lipramp.color_ramp.elements[1].position = .55, .95
    lipramp.color_ramp.elements[0].color, lipramp.color_ramp.elements[1].color = (1, 1, 1, 1), (0, 0, 0, 1)
    _link(nt, ln.outputs['Value'], lipramp.inputs['Fac'])
    lipmask = _vnode(nt, 'ShaderNodeMath', operation='MULTIPLY')
    _link(nt, lipramp.outputs['Color'], lipmask.inputs[0])
    _link(nt, front.outputs['Value'], lipmask.inputs[1])
    lips = _vnode(nt, 'ShaderNodeMix', data_type='RGBA')
    _link(nt, lipmask.outputs['Value'], lips.inputs['Factor'])
    _link(nt, mix.outputs[2], lips.inputs[6])
    lips.inputs[7].default_value = (base[0] * .85, base[1] * .38, base[2] * .4, 1)
    _link(nt, lips.outputs[2], bsdf.inputs['Base Color'])
    _set(bsdf, 'Roughness', .46)
    _set(bsdf, ('Subsurface Weight', 'Subsurface'), .18)
    _set(bsdf, 'Subsurface Radius', (1.0, .22, .12))
    _set(bsdf, 'Subsurface Scale', .006)
    _set(bsdf, ('Specular IOR Level', 'Specular'), .5)
    pores = _vnode(nt, 'ShaderNodeTexNoise')
    pores.inputs['Scale'].default_value, pores.inputs['Detail'].default_value, pores.inputs['Roughness'].default_value = 1200, 10, .65
    _link(nt, tc.outputs['Object'], pores.inputs['Vector'])
    fine = _vnode(nt, 'ShaderNodeTexNoise')
    fine.inputs['Scale'].default_value, fine.inputs['Detail'].default_value = 160, 6
    _link(nt, tc.outputs['Object'], fine.inputs['Vector'])
    both = _vnode(nt, 'ShaderNodeMath', operation='ADD')
    _link(nt, pores.outputs['Fac'], both.inputs[0])
    _link(nt, fine.outputs['Fac'], both.inputs[1])
    bp = _vnode(nt, 'ShaderNodeBump')
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = .35 * bump, .0006
    _link(nt, both.outputs['Value'], bp.inputs['Height'])
    _link(nt, bp.outputs['Normal'], bsdf.inputs['Normal'])
    return m


def eye_material(iris='#4a7a95'):
    """Eyeball: pupil, iris with fibres and a dark limbal ring, white sclera, clear coat. Front looks along -Y."""
    m = bpy.data.materials.new('eye')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, bsdf = _vnode(nt, 'ShaderNodeOutputMaterial'), _vnode(nt, 'ShaderNodeBsdfPrincipled')
    _link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    tc = _vnode(nt, 'ShaderNodeTexCoord')
    sep = _vnode(nt, 'ShaderNodeSeparateXYZ')
    _link(nt, tc.outputs['Object'], sep.inputs['Vector'])
    comb = _vnode(nt, 'ShaderNodeCombineXYZ')
    _link(nt, sep.outputs['X'], comb.inputs['X'])
    _link(nt, sep.outputs['Z'], comb.inputs['Z'])
    ln = _vnode(nt, 'ShaderNodeVectorMath', operation='LENGTH')
    _link(nt, comb.outputs['Vector'], ln.inputs[0])
    rn = _vnode(nt, 'ShaderNodeMath', operation='DIVIDE')
    _link(nt, ln.outputs['Value'], rn.inputs[0])
    rn.inputs[1].default_value = .0115
    fib = _vnode(nt, 'ShaderNodeTexNoise')
    fib.inputs['Scale'].default_value, fib.inputs['Detail'].default_value = 420, 3
    _link(nt, tc.outputs['Object'], fib.inputs['Vector'])
    wob = _vnode(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD')
    _link(nt, fib.outputs['Fac'], wob.inputs[0])
    wob.inputs[1].default_value = .14
    _link(nt, rn.outputs['Value'], wob.inputs[2])
    ramp = _vnode(nt, 'ShaderNodeValToRGB')
    ic = _rgb(iris)
    stops = [(0, (.01, .01, .012, 1)), (.2, (.01, .01, .012, 1)), (.24, (ic[0] * .5, ic[1] * .5, ic[2] * .5, 1)), (.36, ic),
             (.45, (ic[0] * .75, ic[1] * .75, ic[2] * .75, 1)), (.5, (.03, .03, .03, 1)), (.53, (.78, .72, .68, 1)), (1.0, (.84, .8, .76, 1))]
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = stops[0]
    el[1].position, el[1].color = stops[1]
    for pos, col in stops[2:]:
        e = el.new(pos)
        e.color = col
    _link(nt, wob.outputs['Value'], ramp.inputs['Fac'])
    _link(nt, ramp.outputs['Color'], bsdf.inputs['Base Color'])
    _set(bsdf, 'Roughness', .12)
    _set(bsdf, ('Coat Weight', 'Clearcoat'), 1.0)
    _set(bsdf, ('Coat Roughness', 'Clearcoat Roughness'), .02)
    return m


def _landmarks(j):
    g = lambda k: j[k]
    eye = (g('joint-l-eye') + g('joint-r-eye')) / 2
    head_pts = [p for p in j['_all'] if p.z > eye.z - .1 and abs(p.x) < .12]
    top = max(p.z for p in head_pts)
    front_mid = [p for p in head_pts if abs(p.x) < .012 and p.y < eye.y]
    chin_z = min(p.z for p in front_mid if p.z > eye.z - .2)
    return {'eye': eye, 'top': top, 'chin_z': chin_z, 'mouth_z': eye.z - .062 * (top - eye.z) / .11, 'neck_z': g('joint-neck').z,
            'face_y': min(p.y for p in head_pts)}


def _body_faces(bm):
    return [(f, f.calc_center_median()) for f in bm.faces]


def _sample_surface(bm, ok, count, rnd, normal_flip=False):
    """Random points on the faces near the growth area: returns [(point, normal, density)] weighted by area. ok(point, normal) returns a
    density 0..1 (a bool also works); a root is kept with that probability, so the border of the area thins out instead of stepping."""
    import bisect
    faces = [f for f in bm.faces if ok(f.calc_center_median(), f.normal) or any(ok(v.co, v.normal) for v in f.verts)]
    if not faces:
        return []
    cum, total = [], 0.0
    for f in faces:
        total += f.calc_area()
        cum.append(total)
    out = []
    for _ in range(count):
        f = faces[min(bisect.bisect(cum, rnd.random() * total), len(faces) - 1)]
        v = f.verts
        a, b = rnd.random(), rnd.random()
        if a + b > 1:
            a, b = 1 - a, 1 - b
        tri = (v[0], v[1], v[2]) if rnd.random() < .5 or len(v) < 4 else (v[0], v[2], v[3])
        p = tri[0].co + (tri[1].co - tri[0].co) * a + (tri[2].co - tri[0].co) * b
        n = (tri[0].normal + (tri[1].normal - tri[0].normal) * a + (tri[2].normal - tri[0].normal) * b).normalized()
        d = float(ok(p, n))
        if d > 0 and rnd.random() < d:
            out.append((p, n, d))
    return out


def _groom_paths(roots, style, rnd, lm, colliders, clump=.35, guides=600, kd=None, normals=None):  # normals = (vertex positions, vertex normals)
    """Strand polylines (numpy, one row per strand). A strand leaves the skin at a small angle (lift), runs along the surface in the
    style's flow direction (projected onto the surface), then falls with gravity; it never gets closer than 1.5 mm to the skin or inside
    the head/neck/shoulder colliders; strands are pulled partly toward the nearest of a few guide strands (clumps)."""
    import numpy as np
    P0 = np.array([[*r[0]] for r in roots], dtype=np.float64)
    N0 = np.array([[*r[1]] for r in roots], dtype=np.float64)
    D0 = np.array([r[2] if len(r) > 2 else 1.0 for r in roots])
    count, pts = len(P0), style['points']
    # every clump of neighbouring strands has its own length; strands near the border of the growth area are shorter
    gn = min(guides, count)
    gi0 = np.array(sorted(rnd.sample(range(count), gn)))
    near0 = np.argmin(((P0[:, None, :] - P0[gi0][None, :, :]) ** 2).sum(-1), axis=1)
    glen = np.array([rnd.uniform(.72, 1.0) for _ in range(gn)])
    length = np.array([rnd.uniform(*style['length']) for _ in range(count)]) * glen[near0] * (.35 + .65 * D0 ** .7)
    if style.get('taper'):  # tapered cut: sides and nape shorter than the top
        z0, z1 = style['taper']
        u = np.clip((P0[:, 2] - z0) / (z1 - z0), 0, 1)
        length = length * (.4 + .6 * u * u * (3 - 2 * u))
    flow = np.tile(np.array(style.get('flow', (0, .3, -1)), dtype=np.float64), (count, 1))
    if style.get('sym'):  # moustache and brows grow away from the middle
        flow[:, 0] *= np.where(P0[:, 0] >= 0, 1, -1)
    if style.get('radial'):  # growth from a crown whorl: hair runs away from it, with a side parting at the front
        wh = np.array(style['whorl'], dtype=np.float64)
        rad = P0 - wh
        rad[:, 2] *= .6
        rad /= np.linalg.norm(rad, axis=1, keepdims=True) + 1e-9
        front = np.clip((wh[1] - P0[:, 1]) / .08, 0, 1)  # in front of the whorl (front is -Y)
        part = (P0[:, 0] - style.get('part', .03)) * 30
        rad[:, 0] += front * np.tanh(part) * .7
        flow = flow * (1 - style['radial']) + rad * style['radial']
    grav = style.get('gravity', 1.0)
    curl = style.get('curl', 0)
    lift = style.get('lift', .25)
    tang = flow - N0 * (N0 * flow).sum(1)[:, None]
    weak = np.linalg.norm(tang, axis=1) < .15
    tang[weak] = np.array(style.get('fallback', (0, .6, 0)))
    tang /= np.linalg.norm(tang, axis=1, keepdims=True) + 1e-9
    d = N0 * lift + tang * (1 - lift)
    d += np.array([[rnd.uniform(-1, 1) * .05, rnd.uniform(-1, 1) * .05, rnd.uniform(-1, 1) * .035] for _ in range(count)])
    d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    side = np.array([rnd.uniform(-1, 1) for _ in range(count)])
    path = np.zeros((count, pts, 3))
    path[:, 0] = P0
    for i in range(1, pts):
        t = i / (pts - 1)
        d = d + np.array([0, 0, -1.0]) * grav * t ** 1.2 * (3.0 / (pts - 1))
        if curl:
            d[:, 0] += curl * np.sin(t * 9 + side * 6) * .25
            d[:, 1] += curl * np.cos(t * 9 + side * 6) * .25
        d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
        path[:, i] = path[:, i - 1] + d * (length / (pts - 1))[:, None]
        for c, r, k in colliders:  # ellipsoid colliders (centre, radii): push points that sank in back to the surface
            q = (path[:, i] - c) / r
            dist = np.linalg.norm(q, axis=1)
            inside = dist < 1.0
            if inside.any():
                path[inside, i] = c + q[inside] / dist[inside, None] * r * 1.005
        if kd is not None:  # stay off the skin: nearest body vertex, signed distance along its normal
            vco, vn = normals
            for n in range(count):
                _, idx, _ = kd.find(Vector(path[n, i]))
                off = float((path[n, i] - vco[idx]) @ vn[idx])
                if off < .0015:
                    path[n, i] += vn[idx] * (.0015 - off)
    if clump and count > guides * 2:
        gi, near = gi0, near0
        G = path[gi]
        w = (np.linspace(0, 1, pts) ** .9 * clump)[None, :, None]
        shift = (G[near] - path)
        shift -= shift[:, :1, :]
        path = path + shift * w
    return path


def _cap(bm_body, ok, name, color, off=.0009, mix=0.0):
    """Matte shell of the skin under the hair (1 mm out): the part you see between strands, so the scalp never shows through."""
    bm = bmesh.new()
    cache = {}
    for f in bm_body.faces:
        if ok(f.calc_center_median(), f.normal) > .85 and all(ok(v.co, v.normal) > .6 for v in f.verts):
            vs = []
            for v in f.verts:
                if v.index not in cache:
                    cache[v.index] = bm.verts.new(v.co + v.normal * off)
                vs.append(cache[v.index])
            try:
                bm.faces.new(vs)
            except ValueError:
                pass
    hex_, mel, red = HAIR_COLORS.get(color, (color, .6, .1))
    m = bpy.data.materials.new(name + '_cap')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    c = _rgb(hex_)
    b.inputs['Base Color'].default_value = tuple(x * (.45 if not mix else .6) for x in c[:3]) + (1,)
    b.inputs['Roughness'].default_value = .6
    o = _obj(name, bm, m)
    o['forge_open'] = True
    return o


def _hair_curves(name, path, material, radius=.00006):
    import numpy as np
    n, pts, _ = path.shape
    hc = bpy.data.hair_curves.new(name)
    hc.add_curves([pts] * n)
    hc.points.foreach_set('position', path.astype(np.float32).ravel())
    rad = np.tile(np.linspace(1, .25, pts), n).astype(np.float32) * radius
    if 'radius' not in hc.attributes:
        hc.attributes.new('radius', 'FLOAT', 'POINT')
    hc.attributes['radius'].data.foreach_set('value', rad)
    hc.materials.append(material)
    o = bpy.data.objects.new(name, hc)
    _col().objects.link(o)
    return o


def hair_material(color='brown', strands=True, tint=None):
    hex_, mel, red = HAIR_COLORS.get(color, (color, .6, .1))
    m = bpy.data.materials.new('hair_' + str(color))
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = _vnode(nt, 'ShaderNodeOutputMaterial')
    if strands:
        h = _vnode(nt, 'ShaderNodeBsdfHairPrincipled')
        try:
            h.parametrization = 'MELANIN'
        except TypeError:
            pass
        _set(h, 'Melanin', mel)
        _set(h, 'Melanin Redness', red)
        _set(h, 'Roughness', .42)
        _set(h, 'Radial Roughness', .5)
        _set(h, 'Coat', 0.0)
        _set(h, 'Random Color', .12)
        _set(h, 'IOR', 1.55)
        _link(nt, h.outputs[0], out.inputs['Surface'])
        m['forge_color'] = hex_
    return m


HAIR_STYLES = {  # points, length range (m), flow = direction the hair is combed (projected onto the surface), lift = share of the surface normal at the root
    'buzz': dict(points=3, length=(.003, .006), lift=.9, flow=(0, .3, -1), gravity=0),
    'short': dict(points=8, length=(.028, .06), lift=.4, flow=(0, .45, -1), gravity=.4, radial=.75, fallback=(0, .5, 0)),
    'medium': dict(points=10, length=(.06, .13), lift=.3, flow=(0, .35, -1), gravity=1.0, radial=.7, fallback=(0, .5, 0)),
    'long': dict(points=14, length=(.24, .42), lift=.2, flow=(0, .3, -1), gravity=2.6, radial=.6, fallback=(0, .6, 0)),
    'curly': dict(points=10, length=(.06, .11), lift=.5, flow=(0, .2, -1), gravity=.9, curl=1.0, fallback=(0, .4, 0)),
}
BEARD_STYLES = {
    'stubble': dict(points=3, length=(.0015, .003), lift=.9, flow=(0, 0, -1), gravity=0),
    'short': dict(points=5, length=(.01, .022), lift=.25, flow=(0, 0, -1), gravity=.6, fallback=(0, 0, -1)),
    'full': dict(points=8, length=(.03, .065), lift=.1, flow=(0, -.05, -1), gravity=1.7, fallback=(0, 0, -1)),
    'mustache': dict(points=5, length=(.012, .026), lift=.35, flow=(.9, -.15, -.55), gravity=.6, sym=True, fallback=(0, 0, -1)),
}


def _ramp(m, width):
    """0 at margin -width/4 rising smoothly to 1 at +3/4 width: the soft edge of a growth area (m = signed distance inside, metres)."""
    t = max(0.0, min(1.0, (m + width * .25) / width))
    return t * t * (3 - 2 * t)


def _scalp_ok(lm):
    """Scalp density: 1 inside, a soft hairline (about 1.4 cm) at the forehead, temples and nape, bare around the ears."""
    e = lm['eye']

    def ok(p, n):
        zline = e.z + .074 - .018 * min(1, abs(p.x) / .06)
        m = max(min(p.z - zline, p.y - (e.y - .03)), min(p.y - (e.y + .012), p.z - (e.z + .012)), min(p.y - (e.y + .035), p.z - (e.z - .035)),
                min(p.y - (e.y + .075), p.z - (lm['neck_z'] + .015)))
        ear = max(abs(p.x) - .066, (e.z - .06) - p.z, p.z - (e.z + .022), (e.y + .06) - p.y, p.y - (e.y + .125))
        m = min(m, ear + .004, .105 - abs(p.x), p.z - (lm['neck_z'] + .015))
        m += noise.noise(p * 140) * .004  # an irregular hairline
        return _ramp(m, .014)
    return ok


def _beard_ok(lm, region):
    """Beard density: full along chin and jaw, thinner and shorter up the cheeks, none on the lips, a separate moustache above the mouth."""
    e, mz, cz = lm['eye'], lm['mouth_z'], lm['chin_z']

    def ok(p, n):
        if p.y > e.y + .075 and not (p.z < cz + .01 and n.z < -.2):
            return 0
        lipm = (math.sqrt((p.x / .033) ** 2 + ((p.z - mz) / .0145) ** 2) - 1) * .012
        sides = min(.097 - abs(p.x), p.z - (cz - .045), (e.y + .08) - p.y)
        if region == 'mustache':
            return _ramp(min(sides, lipm, p.z - (mz + .006), (mz + .034) - p.z, .052 - abs(p.x)), .008)
        if region == 'stubble':
            top = (e.z - .04) - p.z
            return _ramp(min(sides, lipm, top), .012) * (1 if p.z < mz + .03 or abs(p.x) > .04 else 0)
        if abs(p.x) < .055 and mz - .004 < p.z < mz + .04:
            return 0  # the moustache zone belongs to the moustache; the beard does not cover the mouth
        cheek = max(0.0, min(1.0, 1 - (p.z - (mz - .012)) / .05))  # thins out up the cheek
        d = _ramp(min(sides, lipm, (e.z - .05) - p.z), .016)
        return d * (.28 + .72 * cheek) * (.85 + .15 * math.cos(abs(p.x) * 120))
    return ok


def _cards(name, path, rnd, width, material, cols=4):
    """Ribbons along strand paths, UV-mapped into an atlas of `cols` strand-clump columns. Returns an object."""
    import numpy as np
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    n, pts, _ = path.shape
    centre = path[:, 0].mean(axis=0) + np.array([0, 0, -.05])
    for i in range(n):
        P = path[i]
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
        out = P - centre
        out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-9
        B = np.cross(T, out)
        B /= np.linalg.norm(B, axis=1, keepdims=True) + 1e-9
        col = rnd.randrange(cols)
        w = width * rnd.uniform(.8, 1.25)
        left, right = [], []
        for k in range(pts):
            tk = k / (pts - 1)
            hw = w * (1 - .55 * tk ** 1.5) / 2
            left.append(bm.verts.new(Vector(P[k] - B[k] * hw)))
            right.append(bm.verts.new(Vector(P[k] + B[k] * hw)))
        for k in range(pts - 1):
            f = bm.faces.new((left[k], right[k], right[k + 1], left[k + 1]))
            for loop in f.loops:
                kk = [left[k], right[k], right[k + 1], left[k + 1]].index(loop.vert)
                u0 = (col + (0 if kk in (0, 3) else 1)) / cols
                loop[uv].uv = (u0, (k + (0 if kk < 2 else 1)) / (pts - 1))
    o = _obj(name, bm, material, smooth=True)
    o['forge_open'] = True  # ribbons are open surfaces by design
    return o


def hair_atlas(color, cols=4, w=128, h=1024, seed=3):
    """Strand-clump atlas as an RGBA Blender image: every column is a clump of thin wavy strands that thin out toward the tip,
    darker at the root, lighter at the tip, with an alpha channel. The hair colour is baked in (glTF-safe)."""
    import numpy as np
    rng = np.random.default_rng(seed)
    hexc = HAIR_COLORS.get(color, (color,))[0].lstrip('#')
    base = np.array([int(hexc[i:i + 2], 16) / 255 for i in (0, 2, 4)])  # sRGB values: the image is tagged sRGB
    img = np.zeros((h, cols * w, 4), dtype=np.float32)
    yy = np.linspace(0, 1, h)
    for c in range(cols):
        for _ in range(16):
            x0 = rng.uniform(.1, .9) * w
            amp, ph, fr = rng.uniform(1, 5), rng.uniform(0, 6.3), rng.uniform(2, 6)
            end = rng.uniform(.62, 1.0)
            wid = rng.uniform(.9, 1.8)
            shade = rng.uniform(.65, 1.25)
            xs = x0 + np.sin(yy * fr + ph) * amp * (.3 + yy)
            for row in range(h):
                if yy[row] > end:
                    break
                taper = max(0.25, 1 - (yy[row] / end) ** 3)
                cx = xs[row]
                lo, hi = int(max(0, cx - 3)), int(min(w, cx + 4))
                for x in range(lo, hi):
                    a = max(0.0, 1 - abs(x - cx) / (wid * taper + .6))
                    if a > img[row, c * w + x, 3]:
                        k = shade * (.85 + .6 * yy[row])
                        img[row, c * w + x, :3] = np.clip(base * k, 0, 1)
                        img[row, c * w + x, 3] = a
    image = bpy.data.images.new('hair_atlas', cols * w, h, alpha=True)
    image.pixels.foreach_set(img.ravel())
    image.pack()
    return image


def card_material(color, cols=4, name='hair_cards'):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out, bsdf = _vnode(nt, 'ShaderNodeOutputMaterial'), _vnode(nt, 'ShaderNodeBsdfPrincipled')
    _link(nt, bsdf.outputs['BSDF'], out.inputs['Surface'])
    tex = _vnode(nt, 'ShaderNodeTexImage')
    tex.image = hair_atlas(color, cols)
    tex.interpolation = 'Linear'
    _link(nt, tex.outputs['Color'], bsdf.inputs['Base Color'])
    clip = _vnode(nt, 'ShaderNodeMath', operation='GREATER_THAN')  # glTF reads this pattern as alphaMode MASK with this cutoff
    clip.inputs[1].default_value = .3
    _link(nt, tex.outputs['Alpha'], clip.inputs[0])
    _link(nt, clip.outputs['Value'], bsdf.inputs['Alpha'])
    _set(bsdf, 'Roughness', .45)
    _set(bsdf, ('Specular IOR Level', 'Specular'), .4)
    for attr, val in (('surface_render_method', 'DITHERED'), ('blend_method', 'CLIP'), ('alpha_threshold', .35), ('use_backface_culling', False)):
        try:
            setattr(m, attr, val)
        except (AttributeError, TypeError):
            pass
    return m


_JOINTS = {}


def _seg(p, a, b):
    """Distance of p to the segment a-b and the position along it (0..1)."""
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / (ab.dot(ab) + 1e-12)))
    return (p - (a + ab * t)).length, t


def garment(body, kind, j, material, ease=None, thickness=.003, sleeve='short', length='long', name=None):
    """A shell cut from the body surface and pushed out by an ease, then given thickness and fabric folds.
    kind: shirt | pants | shoes. Hem, neckline and sleeve ends are planar cuts, not jagged face edges."""
    import random
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.verts.ensure_lookup_table()
    S = {1: (j['joint-l-shoulder'], j['joint-l-elbow'], j['joint-l-hand']), -1: (j['joint-r-shoulder'], j['joint-r-elbow'], j['joint-r-hand'])}
    hip, knee, ankle = j['joint-l-upper-leg'], j['joint-l-knee'], j['joint-l-ankle']
    pelvis, neck = j['joint-pelvis'], j['joint-neck']

    def arm_of(p):
        best = None
        for sg, (a, e, w) in S.items():
            for (u, v, t0, t1) in ((a, e, 0.0, .5), (e, w, .5, 1.0)):
                d, t = _seg(p, u, v)
                if best is None or d < best[0]:
                    best = (d, sg, t0 + t * (t1 - t0))
        return best  # distance, side, 0..1 along the arm

    def cut(point, normal, keep):
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=point, plane_no=normal)
        doomed = [f for f in bm.faces if not keep(f.calc_center_median())]
        bmesh.ops.delete(bm, geom=doomed, context='FACES')

    zhem = pelvis.z - .02 if kind == 'shirt' else None
    if kind == 'shirt':
        cut(Vector((0, 0, neck.z - .02)), Vector((0, 0, 1)), lambda c: c.z < neck.z - .02)
        cut(Vector((0, 0, zhem)), Vector((0, 0, 1)), lambda c: c.z > zhem or (arm_of(c)[0] < .085 and c.z > pelvis.z + .1))
        t_end = {'short': .42, 'long': .97, 'none': 0.04}[sleeve]
        for sg, (a, e, w) in S.items():
            tip = a + (e - a) * (t_end / .5) if t_end <= .5 else e + (w - e) * ((t_end - .5) / .5)
            axis = ((e - a) if t_end <= .5 else (w - e)).normalized()
            cut(tip, axis, lambda c, tip=tip, axis=axis, sg=sg: not (c.x * sg > .2 and (c - tip).dot(axis) > 0))
    elif kind == 'pants':
        belt = pelvis.z + .05
        cut(Vector((0, 0, belt)), Vector((0, 0, 1)), lambda c: c.z < belt and abs(c.x) < .32)
        zlow = {'long': ankle.z + .035, 'capri': knee.z - .12, 'shorts': knee.z + .12}[length]
        cut(Vector((0, 0, zlow)), Vector((0, 0, 1)), lambda c: c.z > zlow and not (c.y < ankle.y - .075 and c.z < ankle.z + .16))
    bm.verts.ensure_lookup_table()
    bm.normal_update()
    edge_z = {}  # hems, belt and neckline are horizontal planar cuts: keep their height exactly
    for pz in {'shirt': (zhem, neck.z - .02), 'pants': (pelvis.z + .05, ankle.z + .035 if length == 'long' else (knee.z - .12 if length == 'capri' else knee.z + .12)),
               }[kind]:
        for v in bm.verts:
            if abs(v.co.z - pz) < 2e-4:
                edge_z[v.index] = v.co.z
    from mathutils.kdtree import KDTree
    bpos = [v.co.copy() for v in bm.verts if any(e.is_boundary for e in v.link_edges)]
    bkd = KDTree(max(1, len(bpos)))
    for i_, co_ in enumerate(bpos):
        bkd.insert(co_, i_)
    bkd.balance()
    rnd = random.Random(7)
    base_ease = ease if ease is not None else {'shirt': .016, 'pants': .011, 'shoes': .017}[kind]
    for v in bm.verts:
        p = v.co
        amt = base_ease
        if kind == 'shirt':
            d, sg, t = arm_of(p)
            if d < .1:
                amt = base_ease * .9
            amt += .006 * max(0.0, 1 - abs(p.z - (pelvis.z + .22)) / .2)  # a looser waist
        elif kind == 'pants':
            amt = base_ease
        # folds: creases that wrap limbs near elbows, knees, waist (sine in the axial coordinate, damped away from the joint)
        fold = 0.0
        joints = [(j['joint-l-elbow'], 0), (j['joint-r-elbow'], 0), (pelvis + Vector((0, 0, .17)), 1)] if kind == 'shirt' else \
                 [(j['joint-l-knee'], 2), (j['joint-r-knee'], 2), (j['joint-l-ankle'] + Vector((0, 0, .05)), 2), (j['joint-r-ankle'] + Vector((0, 0, .05)), 2)] if kind == 'pants' else []
        for jp, axis in joints:
            dz = (p - jp).length
            if dz < .11:
                fold += .0042 * math.cos(((p.z if axis else (p - jp).dot(Vector((0, 0, 1)))) * 180) + abs(p.x) * 40) * math.exp(-(dz / .06) ** 2)
        wob = noise.noise(p * 9 + Vector((3, 1, 2))) * .0025 + noise.noise(p * 3.2 + Vector((7, 2, 5))) * .006 * (1 if kind == 'shirt' else .6)  # fine and broad wrinkles
        if kind == 'shirt':  # long vertical drapes that grow towards the hem, plus a crease where the sleeve meets the torso
            hemf = max(0.0, min(1.0, (neck.z - .1 - p.z) / .35))
            fold += .0075 * noise.noise(Vector((p.x * 38, p.y * 38, p.z * 4.5))) * (.3 + hemf)
        if bpos:  # the cut edges (collar, cuffs, hem) stay clean and straight
            edge = bkd.find(p)[2]
            k = max(0.0, min(1.0, edge / .018))
            fold, wob = fold * k, wob * k
        v.co = p + v.normal * (amt + fold + wob)
        if kind == 'pants' and v.co.z < knee.z + .06:  # below the knee the leg is a straight cone, whatever the calf and ankle do
            sg = 1 if p.x >= 0 else -1
            kx = Vector((sg * knee.x, knee.y, knee.z))
            ax_ = Vector((sg * ankle.x, ankle.y, ankle.z))
            t = max(0.0, min(1.0, (kx.z - v.co.z) / (kx.z - ax_.z)))
            q = kx + (ax_ - kx) * t
            radial = Vector((v.co.x - q.x, v.co.y - q.y, 0))
            if radial.length > 1e-6:
                w = max(0.0, min(1.0, (knee.z + .06 - v.co.z) / .12))
                cone = (.098 - (.098 - .088) * t)
                v.co = Vector((q.x, q.y, v.co.z)) + radial.normalized() * (radial.length * (1 - w) + cone * w)
    for v in bm.verts:
        if v.index in edge_z:
            v.co.z = edge_z[v.index]
    for f in bm.faces:
        f.smooth = True
    border = bpos
    o = _obj(name or kind, bm, material, smooth=True)
    if border:  # hem, cuffs, collar and waistband: a band about 2 cm wide that is twice as thick as the cloth
        from mathutils.kdtree import KDTree
        kd = KDTree(len(border))
        for i, co in enumerate(border):
            kd.insert(co, i)
        kd.balance()
        vg = o.vertex_groups.new(name='hem')
        for v in o.data.vertices:
            if kd.find(v.co)[2] < .02:
                vg.add([v.index], 1.0, 'REPLACE')
    m = o.modifiers.new('Thickness', 'SOLIDIFY')
    m.thickness, m.offset = thickness * 2.2, 1 if border else -1
    if border:
        m.vertex_group, m.thickness_vertex_group = 'hem', .45
    return o


def shoes_of(j, material, sole='rubber', scale=1.0, name='shoes'):
    """Shoes lofted over the foot: a heel, a rounded toe box and a flat sole, one per foot, sized from the ankle and toe joints."""
    objs = []
    for sg, (ak, tk) in ((1, ('joint-l-ankle', 'joint-l-foot-2')), (-1, ('joint-r-ankle', 'joint-r-foot-2'))):
        a, t = j[ak], j[tk]
        y0, y1 = a.y + .07 * scale, t.y - .075 * scale  # heel back .. toe front (front is -Y)
        stations = [(0.0, .02, .07), (.08, .045, .09), (.22, .052, .1), (.38, .052, .105), (.58, .05, .08), (.78, .046, .055), (.93, .035, .04), (1.0, .015, .018)]
        rings = []
        for u, hw, hh in stations:
            y = y0 + (y1 - y0) * u
            cx = a.x + (t.x - a.x) * u
            hw, hh = (hw + .004) * scale, (hh + .003) * scale
            ring = []
            for i in range(20):
                ang = math.tau * i / 20
                cs, sn = math.cos(ang), math.sin(ang)
                ex = math.copysign(abs(cs) ** .6, cs)  # a squarer section than an ellipse: flat bottom, upright sides
                ez = math.copysign(abs(sn) ** .6, sn)
                ring.append((cx + hw * ex, y, hh * (1 + ez) / 2 if ez > -.98 else 0.0))
            rings.append(ring)
        o = loft(f'{name}{"L" if sg > 0 else "R"}', rings, mat_=material, level=1)
        o.data.materials.append(mat(sole))
        for poly in o.data.polygons:
            if poly.normal.z < -.5:
                poly.material_index = 1
        objs.append(o)
    return objs


def person(h=1.75, gender=.5, age=28, build=.5, muscle=.5, race=None, tone='fair', hair='short', hair_color='brown', beard='none', beard_color=None,
           eyes='#4a7a95', shirt='cotton', pants='denim', shoes='leather', sleeve='short', length='long', clothed=True, hair_mode='auto',
           rig=False, seed=5, **_):
    """Realistic person from the CC0 MakeHuman body (downloaded once, ~13 MB): gender 0..1, age in years, build = weight 0..1,
    muscle 0..1, race = {'caucasian': 1, ...}, tone = pale fair olive tan brown dark. Clothes are cut from the body surface with
    real fabrics (shirt, pants, shoes; sleeve short|long|none, length long|capri|shorts). hair = bald buzz short medium long curly,
    beard = none stubble short full mustache, hair_color = black darkbrown brown chestnut auburn red blond platinum grey white.
    hair_mode = strands (Blender hair curves, best render) | cards (mesh ribbons with an alpha atlas, for glTF engines) | both | auto."""
    import random
    import numpy as np
    rnd = random.Random(seed)
    body, j = person_body('body', gender, age, muscle, build, h, 'matte', race)
    _JOINTS['last'] = j
    lm = _landmarks(j)
    body.data.materials.clear()
    body.data.materials.append(skin_material(tone, lm['mouth_z']))
    parts = [body]
    # eyes
    scale = h / 1.75
    for side, key in ((1, 'joint-l-eye'), (-1, 'joint-r-eye')):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=.0118 * scale)
        eye = _obj('eye' + ('L' if side > 0 else 'R'), bm, eye_material(eyes), tuple(j[key]), smooth=True)
        parts.append(eye)
    # hair and beard: strands for Blender, cards for engines
    mode = hair_mode
    if mode == 'auto':
        mode = 'strands'
    bmesh_body = bmesh.new()
    bmesh_body.from_mesh(body.data)
    bmesh_body.normal_update()
    from mathutils.kdtree import KDTree
    vco = np.array([[*v.co] for v in bmesh_body.verts])
    vnr = np.array([[*v.normal] for v in bmesh_body.verts])
    kd = KDTree(len(vco))
    for i_, v_ in enumerate(vco):
        kd.insert(Vector(v_), i_)
    kd.balance()
    head_c = (lm['eye'] + Vector((0, .05, .01)))
    colliders = [(np.array(head_c), np.array([.098, .118, .125]) * scale, 0), (np.array([0, -.015, lm['neck_z'] - .01]), np.array([.058, .062, .075]) * scale, 0),
                 (np.array([0, 0.01, lm['neck_z'] - .17]), np.array([.2, .12, .12]) * scale, 0)]

    def groom(name, ok, style, count, color, width, guides=240):
        roots = _sample_surface(bmesh_body, ok, count, rnd)
        if len(roots) < 20:
            return []
        paths = _groom_paths(roots, style, rnd, lm, colliders, clump=.5, guides=guides * 3, kd=kd, normals=(vco, vnr))
        out = []
        if mode in ('strands', 'both') and style['length'][1] > .004 and name == 'hair':
            out.append(_cap(bmesh_body, ok, name + '_cap', color))
        if mode in ('strands', 'both'):
            out.append(_hair_curves(name, paths, hair_material(color, True), radius=.00011 if style['length'][1] > .01 else .00006))
        if mode in ('cards', 'both') and style['length'][1] > .02:
            cap = min(len(paths), guides * 5)
            idx = np.array(sorted(rnd.sample(range(len(paths)), cap)))
            out.append(_cards(name + '_cards', paths[idx], rnd, width, card_material(color, name=name + '_mat')))
        return out
    if hair != 'bald':
        st = HAIR_STYLES[hair]
        n = {'buzz': 30000, 'short': 50000, 'medium': 55000, 'long': 60000, 'curly': 50000}[hair]
        st = dict(st, whorl=(0.0, lm['eye'].y + .062, lm['eye'].z + .105), part=.03 * scale)
        if hair in ('short', 'medium'):
            st['taper'] = (lm['eye'].z - .03, lm['eye'].z + .09)
        parts += groom('hair', _scalp_ok(lm), st, n, hair_color, .045 * scale)
        if hair == 'buzz':
            pass
    if beard != 'none':
        bc = beard_color or hair_color
        n = {'stubble': 30000, 'short': 24000, 'full': 36000, 'mustache': 8000}[beard]
        parts += groom('beard', _beard_ok(lm, beard), BEARD_STYLES[beard], n, bc, .02 * scale, guides=100)
        if beard in ('short', 'full'):
            parts += groom('moustache', _beard_ok(lm, 'mustache'), BEARD_STYLES['mustache'], 9000, bc, .012 * scale, guides=40)
    # eyebrows: short strands above the eyes
    brow_color = {'brown': 'darkbrown', 'chestnut': 'brown', 'auburn': 'darkbrown', 'red': 'auburn', 'blond': 'chestnut', 'platinum': 'blond'}.get(hair_color, hair_color)
    for side in (1, -1):
        e = j['joint-l-eye' if side > 0 else 'joint-r-eye']
        ok = lambda p, n, e=e, side=side: .017 * scale < side * p.x < .066 * scale and abs(p.z - (e.z + (.021 + .006 * (side * p.x - .017) / .05) * scale)) < .0065 * scale and p.y < e.y + .03 and n.y < -.2
        roots = _sample_surface(bmesh_body, lambda p, n, ok=ok: 1 if ok(p, n) else 0, 700, rnd)
        if len(roots) > 20:
            st = dict(points=3, length=(.008, .012), lift=.55, flow=(.45 * side, -.1, .25), gravity=.03)
            paths = _groom_paths(roots, st, rnd, lm, [], clump=0, guides=10, kd=kd, normals=(vco, vnr))
            if mode in ('strands', 'both'):
                parts.append(_hair_curves('brow', paths, hair_material(brow_color, True), radius=.00007))
    # skin-distance data for the grooming
    pass
    bmesh_body.free()
    if clothed:
        if pants and pants != 'none':
            parts.append(garment(body, 'pants', j, mat(pants), length=length))
        if shirt and shirt != 'none':
            parts.append(garment(body, 'shirt', j, mat(shirt), sleeve=sleeve))
        if shoes and shoes != 'none':
            parts += shoes_of(j, mat(shoes), scale=scale)
    if mode != 'cards':  # engine delivery keeps the base mesh resolution; renders get one subdivision
        body.modifiers.new('Subsurf', 'SUBSURF').levels = 1
    for o in parts:
        o['forge_free'] = True
    return parts


def person_rig(body, j, parts, rootname='Rig'):
    """MakeHuman 'default' skeleton (163 bones incl. face and fingers) fitted to this body, with the published skin weights.
    Garments, shoes and hair cards inherit the weights of the nearest body vertex; eyes follow their eye bones."""
    import json as _json
    from mathutils import kdtree
    root = asset_dir()
    rig = _json.loads((root / 'rig.json').read_text(encoding='utf-8'))
    rig = rig.get('bones', rig)
    weights = _json.loads((root / 'weights.json').read_text(encoding='utf-8'))['weights']
    allv, scale = j['_all'], j['_scale']
    jc = {k: v for k, v in j.items() if k.startswith('joint-')}

    def place(spec):
        strat = spec.get('strategy')
        if spec.get('cube_name') in jc:
            return jc[spec['cube_name']]
        if strat == 'MEAN' and spec.get('vertex_indices'):
            pts = [allv[i] for i in spec['vertex_indices']]
            return sum(pts, Vector()) / len(pts)
        d = spec['default_position']
        return Vector((d[0], -d[2], d[1])) * (scale * 10)
    arm = bpy.data.armatures.new(rootname)
    ao = bpy.data.objects.new(rootname, arm)
    _col().objects.link(ao)
    bpy.context.view_layer.objects.active = ao
    bpy.ops.object.mode_set(mode='EDIT')
    bones = {}
    for name, spec in rig.items():
        eb = arm.edit_bones.new(name)
        eb.head, eb.tail = place(spec['head']), place(spec['tail'])
        if (eb.tail - eb.head).length < 1e-4:
            eb.tail = eb.head + Vector((0, 0, .005))
        bones[name] = eb
    for name, spec in rig.items():
        par = spec.get('parent')
        if par in bones:
            bones[name].parent = bones[par]
            bones[name].use_connect = bool(spec.get('use_connect')) and (bones[name].head - bones[par].tail).length < 1e-3
    bpy.ops.object.mode_set(mode='OBJECT')
    n = len(body.data.vertices)
    for name, lst in weights.items():
        if name not in rig:
            continue
        vg = body.vertex_groups.new(name=name)
        for idx, w in lst:
            if idx < n and w > 1e-4:
                vg.add([idx], w, 'REPLACE')
    kd = kdtree.KDTree(n)
    for i, v in enumerate(body.data.vertices):
        kd.insert(v.co, i)
    kd.balance()
    groups = {vg.index: vg.name for vg in body.vertex_groups}
    for o in parts:
        if o is body or o.type != 'MESH':
            continue
        if o.name.startswith('eye'):
            vg = o.vertex_groups.new(name='eye.L' if o.name.endswith('L') else 'eye.R')
            vg.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
        else:
            made = {}
            for v in o.data.vertices:
                _, i, _ = kd.find(v.co)
                for g in body.data.vertices[i].groups:
                    name = groups[g.group]
                    if name not in made:
                        made[name] = o.vertex_groups.new(name=name)
                    made[name].add([v.index], g.weight, 'REPLACE')
        if o.name.startswith('eye') or o.vertex_groups:
            m = o.modifiers.new('Armature', 'ARMATURE')
            m.object = ao
        o.parent = ao
    m = body.modifiers.new('Armature', 'ARMATURE')
    m.object = ao
    body.parent = ao
    for o in parts:
        if o.type == 'CURVES':
            o.parent = ao
    parts.append(ao)
    return ao


def humanoid(h=1.75, rig=False, **kw):
    """Realistic person: the CC0 MakeHuman body with skin, eyes, brows, hair and beard (strands or cards), cut-to-fit clothes and shoes.
    gender 0..1, age years, build 0..1, muscle 0..1, tone, hair (bald buzz short medium long curly), hair_color, beard (none stubble short full mustache),
    shirt pants shoes (fabric or colour), sleeve, length, hair_mode (strands|cards|both), rig. First use downloads ~13 MB (CC0); offline: a mannequin."""
    try:
        ensure_assets()
    except Exception as exc:  # no network and no cache: still return something usable
        print(f'FORGE_NOTE realistic person needs the base mesh ({exc}); built the stylised mannequin instead')
        return mannequin(h=h, rig=rig)
    parts = person(h=h, rig=False, **kw)
    if rig:
        person_rig(parts[0], _JOINTS['last'], parts)
    return parts


BUILDS = {  # width of torso/limbs, limb thickness, head size, all relative to the average adult
    'average': (1.0, 1.0, 1.0, 7.5), 'slim': (.88, .85, 1.0, 7.75), 'stocky': (1.18, 1.2, 1.0, 7.2), 'child': (.9, .95, 1.28, 5.5), 'heroic': (1.12, 1.05, .92, 8.0)}


def mannequin(h=1.75, build='average', skin='skin', shirt='cotton', pants='denim', shoes='leather', hair='hair', hair_style='short',
             eyes='#3d6f8c', clothed=True, rig=False, **_):
    """Stylised mannequin (no download needed): one skinned body, 7.5 heads, offline fallback for `humanoid`.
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


BUILDERS = {f.__name__: f for f in (bottle, mug, table, chair, lantern, tree, house, car, humanoid, mannequin, sword, plant, rocks)}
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
