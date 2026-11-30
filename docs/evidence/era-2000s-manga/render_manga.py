"""Render an original 3-way monochrome comparison, offline in Blender 5.3."""
import argparse
import math
from array import array
from pathlib import Path
import sys

import bpy
from mathutils import Vector

p = argparse.ArgumentParser()
p.add_argument('--courier', required=True, type=Path)
p.add_argument('--out', required=True, type=Path)
a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
a.out.mkdir(parents=True, exist_ok=True)
W = 480
PITCH = 9
SAMPLES = 32
MODES = ('poster', 'halftone', 'fixed')


def tile():
    # One original, periodic dot. Store black coverage, not a color swatch.
    n, radius = 128, 0.33
    im = bpy.data.images.new('Original dot tile', n, n, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    pixels = array('f')
    for y in range(n):
        for x in range(n):
            v = max(0, min(1, 0.5 + (radius - math.hypot((x+.5)/n-.5, (y+.5)/n-.5))*PITCH/0.75))
            pixels.extend((v, v, v, 1))
    im.pixels.foreach_set(pixels)
    im.update()
    return im


def material(name, mode, gain, bias, grid, image):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    nodes, link = nt.nodes, nt.links.new

    def put(v, inp):
        if isinstance(v, bpy.types.NodeSocket):
            link(v, inp)
        else:
            inp.default_value = v

    def op(kind, *args, clamp=False):
        n = nodes.new('ShaderNodeMath')
        n.operation, n.use_clamp = kind, clamp
        for i, v in enumerate(args):
            put(v, n.inputs[i])
        return n.outputs[0]

    if gain:
        norm = nodes.new('ShaderNodeNewGeometry').outputs['Normal']
        n = nodes.new('ShaderNodeVectorMath')
        n.operation = 'DOT_PRODUCT'
        put(norm, n.inputs[0])
        put(Vector((-0.6, -0.55, 0.7)).normalized(), n.inputs[1])
        tone = op('MULTIPLY_ADD', op('MAXIMUM', n.outputs['Value'], 0), gain, bias, clamp=True)
    else:
        tone = bias
    lit = op('GREATER_THAN', tone, 0.67)
    not_dark = op('GREATER_THAN', tone, 0.21)
    if mode == 'poster':
        value = op('MULTIPLY', not_dark, op('MULTIPLY_ADD', lit, 0.66, 0.34))
    else:
        window = nodes.new('ShaderNodeTexCoord').outputs['Window']
        sep = nodes.new('ShaderNodeSeparateXYZ')
        put(window, sep.inputs[0])
        x, y = sep.outputs['X'], sep.outputs['Y']
        c, s = math.cos(grid), math.sin(grid)
        k = W / PITCH
        u = op('MULTIPLY_ADD', x, k*c, op('MULTIPLY', y, -k*s))
        v = op('MULTIPLY_ADD', x, k*s, op('MULTIPLY', y, k*c))
        if mode == 'halftone':
            du, dv = [op('SUBTRACT', op('FRACT', q), 0.5) for q in (u, v)]
            d = op('SQRT', op('MULTIPLY_ADD', du, du, op('MULTIPLY', dv, dv)))
            # Radius from requested area, not a linear radius ramp.
            cover = op('MULTIPLY_ADD', tone, -0.72, 0.68)
            r = op('SQRT', op('DIVIDE', cover, math.pi))
            ink = op('MULTIPLY_ADD', op('SUBTRACT', r, d), PITCH/0.75, 0.5, clamp=True)
            # Fade out the last dots before paper; darks remain spot black.
            fade = op('MULTIPLY_ADD', tone, -5, 4.75, clamp=True)
            value = op('MULTIPLY', not_dark, op('SUBTRACT', 1, op('MULTIPLY', ink, fade)))
        else:
            vec = nodes.new('ShaderNodeCombineXYZ')
            put(u, vec.inputs['X']); put(v, vec.inputs['Y'])
            tex = nodes.new('ShaderNodeTexImage')
            tex.image, tex.interpolation, tex.extension = image, 'Linear', 'REPEAT'
            put(vec.outputs['Vector'], tex.inputs['Vector'])
            value = op('MULTIPLY', not_dark, op('MULTIPLY_ADD', op('SUBTRACT', 1, lit), op('MULTIPLY', -1, tex.outputs['Color']), 1))
    e = nodes.new('ShaderNodeEmission')
    put(value, e.inputs['Color'])
    link(e.outputs[0], nodes.new('ShaderNodeOutputMaterial').inputs['Surface'])
    return m


def setup(s):
    r = s.render
    r.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = SAMPLES
    s.cycles.use_adaptive_sampling = False
    s.cycles.use_denoising = False
    s.cycles.seed = 24
    r.threads_mode, r.threads = 'FIXED', 4
    r.resolution_x = r.resolution_y = W
    r.resolution_percentage = 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    r.use_border = False
    r.film_transparent = True
    r.use_freestyle = True
    r.line_thickness_mode = 'ABSOLUTE'
    r.line_thickness = 1
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '8'
    s.view_settings.view_transform = 'Standard'
    s.view_settings.look = 'None'
    s.view_settings.exposure = 0
    s.view_settings.gamma = 1
    r.dither_intensity = 0
    layer = s.view_layers[0]
    layer.use_freestyle = True
    fs = layer.freestyle_settings
    fs.as_render_pass = True
    while len(fs.linesets):
        fs.linesets.remove(fs.linesets[0])
    ls = fs.linesets.new('Visible form edges')
    ls.select_by_visibility = True
    ls.visibility = 'VISIBLE'
    ls.select_silhouette = ls.select_external_contour = True
    ls.select_border = ls.select_crease = ls.select_material_boundary = False
    ls.linestyle.color = (0, 0, 0)
    ls.linestyle.thickness = 1.65
    ls.linestyle.alpha = 1
    s.use_nodes = True
    c = bpy.data.node_groups.new('Paper + form + independent ink', 'CompositorNodeTree')
    s.compositing_node_group = c
    c.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = c.nodes.new('CompositorNodeRLayers')
    rl.layer = layer.name
    paper, ink = [c.nodes.new('CompositorNodeAlphaOver') for _ in range(2)]
    for n, label, loc in ((rl,'Form and Freestyle',(-300,0)),(paper,'White paper',(-60,0)),(ink,'Ink over paper',(180,0))):
        n.label, n.location = label, loc
    paper.inputs['Background'].default_value = (1,1,1,1)
    c.links.new(rl.outputs['Image'], paper.inputs['Foreground'])
    c.links.new(paper.outputs[0], ink.inputs['Background'])
    c.links.new(rl.outputs['Freestyle'], ink.inputs['Foreground'])
    out = c.nodes.new('NodeGroupOutput')
    out.location = (420,0)
    c.links.new(ink.outputs[0], out.inputs[0])
    return layer, ls, ink


def camera(s, target, offset, scale):
    d = bpy.data.cameras.new('Manga camera')
    o = bpy.data.objects.new('Manga camera', d)
    s.collection.objects.link(o)
    o.location = Vector(target) + Vector(offset)
    o.rotation_euler = (-Vector(offset)).to_track_quat('-Z', 'Y').to_euler()
    d.type, d.ortho_scale = 'ORTHO', scale
    s.camera = o


def head_group(obj):
    n = obj.name
    if n.startswith(('FaceSkin','Ear','Neck')): return (0.70, 0.26)
    if n.startswith(('EyeWhite','Glint','IrisFleck')): return (0, 1)
    if n.startswith(('Pupil','UpperLash','LowerLash','Brow','FaceContour','IrisRim','Cap / midnight','Cap / tide arrow')): return (0, 0.08)
    if n.startswith(('Crest','Cap / brass')): return (0.30, 0.56)
    if n.startswith(('Cap /','Queue / tie')): return (0.55, 0.19)
    if n.startswith('Iris'): return (0, 0.43)
    return (0.58, 0.14)


for fixture in ('ring','courier'):
    if fixture == 'ring':
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s = bpy.context.scene
        bpy.ops.mesh.primitive_torus_add(major_segments=96, minor_segments=48, major_radius=0.82, minor_radius=0.31)
        o = bpy.context.object
        o.name = 'Original ceramic seal ring'
        for f in o.data.polygons:
            f.use_smooth = True
        objects = [o]
        camera(s, (0,0,0), (2,-4,3.2), 2.75)
    else:
        bpy.ops.wm.open_mainfile(filepath=str(a.courier.resolve()), use_scripts=False)
        s = bpy.context.scene
        head = bpy.data.objects['Head']
        objects = [o for o in head.children_recursive if o.type == 'MESH'
                   and not o.name.startswith(('Crest','FaceContour'))] + [bpy.data.objects['Neck']]
        for o in s.objects:
            if o.type == 'MESH': o.hide_render = o not in objects
        for o in objects:
            if o.name.startswith(('FaceSkin','Ear','Neck','Windcut bob')):
                for f in o.data.polygons:
                    f.use_smooth = True
        camera(s, (-0.055,-0.02,1.755), (0.19,-2,0.03), 0.735)
    layer, lineset, ink = setup(s)
    if fixture == 'courier':
        # Don't trace every pupil, glint, lash, or sculpted lip. Their fills carry those marks.
        coll = bpy.data.collections.new('Ink-bearing masses')
        s.collection.children.link(coll)
        for o in objects:
            if o.name.startswith(('FaceSkin','Ear','Neck','Windcut','Fringe','Lock','Queue','Cap / floating','Cap / short')):
                coll.objects.link(o)
        lineset.select_by_collection = True
        lineset.collection = coll
    image = tile()
    for mode in MODES:
        mats = {}
        for o in objects:
            key = (0.91,0.07) if fixture == 'ring' else head_group(o)
            if key not in mats:
                mats[key] = material(f'{fixture} {mode} {key}', mode, *key, math.radians(22), image)
            o.data.materials.clear()
            o.data.materials.append(mats[key])
        s.render.filepath = str(a.out.resolve() / f'{fixture}-{mode}.png')
        bpy.ops.render.render(write_still=True)
        if mode == 'poster':
            ink.inputs['Factor'].default_value = 0
            s.render.filepath = str(a.out.resolve() / f'{fixture}-poster-no-ink.png')
            bpy.ops.render.render(write_still=True)
            ink.inputs['Factor'].default_value = 1
