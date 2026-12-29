"""Checks behind the 3.5 sections on repairing generated models and on layers that belong together.

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/repair_checks.py

Run in a fresh background process. The code blocks printed in the sections are extracted and executed, not copied.
Every scene is built here, so the right answer is known by construction. Nothing is downloaded.
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Vector

options = argparse.ArgumentParser()
options.add_argument('--references', type=Path, help='another copy of the chapters, for tests',
                     default=Path(__file__).resolve().parents[2] / 'skills/blender-workshop/references')
options.add_argument('--only', action='append', help='run one check by name; repeat for more')
options = options.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
CHAPTER = {'stray-color': 'materials', 'jagged-outline': 'modeling', 'outline-loft': 'modeling',
           'combination-key': 'figure-workflows', 'carry-expressions': 'figure-workflows'}
PLACE = Path(tempfile.mkdtemp())


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def run(topic, *swap):
    """Execute the code block of a section with the values a reader would set."""
    text = (options.references / f'{CHAPTER[topic]}.md').read_text(encoding='utf-8')
    code = re.search(rf'<a name="{topic}"></a>.*?```python\n(.*?)```', text, re.S)[1]
    for old, new in swap:
        check(old in code, f'{topic}: {old!r} is no longer in the printed code')
        code = code.replace(old, new)
    exec(compile(code, topic, 'exec'), {'__name__': topic})


def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def add(name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(map(float, p)) for p in points], [], faces)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    for other in bpy.context.selected_objects:
        other.select_set(False)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


def sheet(columns, rows):
    """Quads of a grid whose points are listed row by row."""
    return [(r * columns + c, r * columns + c + 1, (r + 1) * columns + c + 1, (r + 1) * columns + c)
            for r in range(rows - 1) for c in range(columns - 1)]


def shown(obj):
    bpy.context.view_layer.update()
    mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    flat = np.empty(len(mesh.vertices) * 3, 'f')
    mesh.vertices.foreach_get('co', flat)
    return flat.reshape(-1, 3)


def picture(name, pixels, space='sRGB'):
    height, width = pixels.shape[:2]
    image = bpy.data.images.new(name, width, height, alpha=True)
    image.colorspace_settings.name = space
    image.pixels.foreach_set(np.asarray(pixels, 'f').ravel())
    return image


def seam(levels):
    """Gray skin whose UV seam runs through the spot, on a blue sheet; a second material and a second spot, a Subdivision. Reads the stored color."""
    empty()
    size, count = 128, 13
    grid = np.linspace(0, 1, count)
    points = [(x, y, 0) for y in grid for x in grid]
    skin = add('Skin', points, sheet(count, count))
    for name in ('Skin', 'Other'):
        material = bpy.data.materials.new(name)
        if material.node_tree is None:
            material.use_nodes = True
        skin.data.materials.append(material)
        source = material.node_tree.nodes.new('ShaderNodeTexImage')
        material.node_tree.links.new(source.outputs['Color'], next(n for n in material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'])
    skin.active_material_index = 1    # the painted faces use the first one
    layer = skin.data.uv_layers.new(name='UVMap').data
    for face in skin.data.polygons:
        left = face.center.x < .5
        for i in face.loop_indices:
            x, y, _ = points[skin.data.loops[i].vertex_index]
            layer[i].uv = ((.05 + x * .6, .05 + y * .9) if left else (.65 + (x - .5) * .6, .05 + y * .9))
    y, x = (np.mgrid[0:size, 0:size] + .5) / size
    art = np.ones((size, size, 4))
    art[..., :3] = (0, 0, 1)
    inside = (((x > .04) & (x < .36)) | ((x > .64) & (x < .96))) & (y > .04) & (y < .96)
    art[inside, :3] = .5
    spots = [((.5, .3), .1), ((.5, .75), .1)]
    for (cx, cy), radius in spots:
        for shift, side in ((.05, x < .5), (.35, x > .5)):
            art[inside & side & (np.hypot((x - shift) / .6 - cx, (y - .05) / .9 - cy) < radius), :3] = (.9, .1, .1)
    sheet_image = picture('Base', art)
    for material in skin.data.materials:
        next(n for n in material.node_tree.nodes if n.type == 'TEX_IMAGE').image = sheet_image
    if levels:
        skin.modifiers.new('Finer', 'SUBSURF').levels = levels
    seen = []
    for number, ((cx, cy), radius) in enumerate(spots):
        group = 'Stain' if not number else 'Stain 2'
        ids = [i for i, p in enumerate(points) if math.hypot(p[0] - cx, p[1] - cy) < radius + .1]
        skin.vertex_groups.new(name=group).add(ids, 1, 'REPLACE')
        run('stray-color', ("'Stain', 400", f'{group!r}, 400'))
        bpy.context.view_layer.update()
        done = skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        for name in ('Stain', 'Stain 2')[:number + 1]:
            values = np.array([d.color[:3] for d in done.attributes[f'{name} color'].data])
            mask = np.array([d.value for d in done.attributes[f'{name} mask'].data]) > .5
            seen.append(float(abs(values[mask] - .5 ** 2.2).max()))
    wired = [any(n.type == 'ATTRIBUTE' for n in m.node_tree.nodes) for m in skin.data.materials]
    print(f'SEAM worst error of the fill on gray skin, {levels} subdivisions: first spot {seen[0]:.3f}, after a second one {seen[1]:.3f} and {seen[2]:.3f}')
    check(max(seen) < .02 and wired == [True, False], 'A seam, a second spot and another active material must not matter')
    skin.vertex_groups.new(name='Stain 3').add([0, 1, count, count + 1], 1, 'REPLACE')
    try:
        run('stray-color', ("'Base', 'Stain'", "'Another image', 'Stain 3'"))
    except AssertionError as refused:
        check('IMAGE must be one of' in str(refused), str(refused))
    else:
        check(False, 'An image the material does not use must be refused')
    for swap, words in ((('\'Stain\', 400', '\'Stain\', 400'), 'new painted group'), (("'Stain', 400", "'Nothing', 400"), 'new painted group')):
        try:
            run('stray-color', swap)
        except AssertionError as refused:
            check(words in str(refused), str(refused))
        else:
            check(False, 'A used or missing group must be refused')


# --- stray-color: a bent strip with a known gradient; its UV island lies beside a red one; a spot is painted on
def stray():
    empty()
    across, along, size = 32, 48, 256

    def truth(u, v):
        return np.stack([.15 + .5 * v, .10 + .15 * v + .05 * u, .35 + .4 * v], -1)

    u, v = (a.ravel() for a in np.meshgrid(np.linspace(0, 1, across + 1), np.linspace(0, 1, along + 1)))
    strip = add('Hair', np.stack([.1 * np.cos(u * np.pi), .1 * np.sin(u * np.pi) + .05 * np.sin(v * 3), v * .5], 1), sheet(across + 1, along + 1))
    corners = np.array([loop.vertex_index for loop in strip.data.loops])
    place = np.stack([.02 + .46 * u, .02 + .96 * v], 1)
    strip.data.uv_layers.new(name='UVMap').data.foreach_set('uv', place[corners].astype('f').ravel())
    y, x = np.mgrid[0:size, 0:size]
    pu, pv = ((x + .5) / size - .02) / .46, ((y + .5) / size - .02) / .96
    art = np.ones((size, size, 4))
    art[..., :3] = truth(pu.clip(0, 1), pv.clip(0, 1))
    art[:, size // 2:, :3] = (.8, .05, .05)
    fine = (np.hypot((pu - .93) * .628, pv - .5) > .22) & (x < size // 2)    # strands away from the spot, finer than the vertices
    art[fine, :3] += .05 * np.sin(x * 2.1)[fine][:, None]
    clean = art[..., :3].copy()

    def distance(a, b):
        return np.hypot((a - .93) * .628, b - .5)

    spot = (distance(pu, pv) < .10) & (x < size // 2)
    art[spot, :3] = (.75, .55, .42)
    picture('Base', art)
    marked = distance(u, v) < .125
    strip.vertex_groups.new(name='Stain').add(np.flatnonzero(marked).tolist(), 1, 'REPLACE')
    material = bpy.data.materials.new('Hair')
    if material.node_tree is None:
        material.use_nodes = True
    strip.data.materials.append(material)
    nodes, wire = material.node_tree.nodes, material.node_tree.links.new
    source = nodes.new('ShaderNodeTexImage')
    source.image = bpy.data.images['Base']
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    wire(source.outputs['Color'], shader.inputs['Base Color'])

    def bake(name):
        """What the material really shows, read back through a bake into a new image."""
        target = bpy.data.images.new(name, size, size)
        node = nodes.new('ShaderNodeTexImage')
        node.image = target
        nodes.active = node
        scene = bpy.context.scene
        scene.render.engine, scene.cycles.device, scene.cycles.samples = 'CYCLES', 'CPU', 1
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, margin=0)
        pixels = np.empty(size * size * 4, 'f')
        target.pixels.foreach_get(pixels)
        return pixels.reshape(size, size, 4)[..., :3]

    inner = (distance(pu, pv) < .10) & (pu < .99) & (x < size // 2)
    untouched = bake('before')
    before = abs(untouched - clean)[inner].max()
    found = {}
    for rounds in (10, 400):
        run('stray-color', ("'Stain', 400", f"'Stain', {rounds}"))
        found[rounds] = float(abs(bake(f'after {rounds}') - clean)[inner].max())
        if rounds == 10:    # start again from the untouched material
            strip.modifiers.clear()
            for name in ('raw', 'color', 'mask'):
                if f'Stain {name}' in strip.data.attributes:
                    strip.data.attributes.remove(strip.data.attributes[f'Stain {name}'])
            wire(source.outputs['Color'], shader.inputs['Base Color'])
    outside = abs(bake('again') - untouched)[(distance(pu, pv) > .16) & (x < size // 2)].max()
    seam(0)
    seam(3)
    healed, known = art[..., :3].copy(), ~spot    # the flat image grown inwards from its neighbors, as a 2D healing brush does
    while not known.all():
        total, count = np.zeros_like(healed), np.zeros(spot.shape)
        for shift in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            side = np.roll(known, shift, (0, 1))
            total += np.roll(healed * known[..., None], shift, (0, 1))
            count += side
        fresh = ~known & (count > 0)
        healed[fresh] = total[fresh] / count[fresh][:, None]
        known |= fresh
    flat = float(abs(healed - clean)[spot].max())
    print(f'STRAY worst color error: spot {before:.2f}, healed on the flat image {flat:.2f}, 10 rounds {found[10]:.2f}, '
          f'400 rounds {found[400]:.3f}; elsewhere {outside:.3f}; {marked.sum()} vertices marked')
    check(found[400] < .03 < found[10] and flat > before and outside < .005, 'The fill must reach the known color and leave the rest alone')


# --- clothes-shadow: which switch takes a sock out of an occlusion bake
def ghost():
    empty()
    size, angles = 64, np.linspace(0, 2 * np.pi, 49)

    def tube(name, radius, low, high):
        points = [(radius * math.cos(a), radius * math.sin(a), z) for z in np.linspace(low, high, 9) for a in angles]
        obj = add(name, points, sheet(49, 9))
        corners = np.array([loop.vertex_index for loop in obj.data.loops])
        place = np.stack([(corners % 49) / 48, (corners // 49) / 8], 1)
        obj.data.uv_layers.new(name='UVMap').data.foreach_set('uv', place.astype('f').ravel())
        return obj

    sock = tube('Sock', .053, -.2, 0)
    leg = tube('Leg', .05, -.25, .25)
    material = bpy.data.materials.new('Skin')
    if material.node_tree is None:
        material.use_nodes = True
    leg.data.materials.append(material)
    node = material.node_tree.nodes.new('ShaderNodeTexImage')
    node.image = image = bpy.data.images.new('Occlusion', size, size, float_buffer=True)
    material.node_tree.nodes.active = node
    scene = bpy.context.scene
    scene.render.engine, scene.cycles.device, scene.cycles.samples = 'CYCLES', 'CPU', 64
    scene.world = scene.world or bpy.data.worlds.new('World')
    scene.world.light_settings.distance = .05
    seen = {}
    for icon, switch in (('none', None), ('eye', sock.hide_set), ('monitor', 'hide_viewport'), ('camera', 'hide_render')):
        for state in (True, False):
            if callable(switch):
                switch(state)
            elif switch:
                setattr(sock, switch, state)
            if state:
                bpy.context.view_layer.objects.active = leg
                bpy.ops.object.bake(type='AO', margin=0)
                pixels = np.empty(size * size * 4, 'f')
                image.pixels.foreach_get(pixels)
                rows = pixels.reshape(size, size, 4)[..., 0]
                seen[icon] = float(rows[12:26].mean()), float(rows[48:60].mean())
    print('GHOST occlusion under the sock:', ', '.join(f'{icon} {value:.2f}' for icon, (value, _) in seen.items()), f"; bare leg {seen['none'][1]:.2f}")
    check(max(seen[i][0] for i in ('none', 'eye', 'monitor')) < .3 and seen['camera'][0] > .97, 'Only the camera icon takes clothes out of a bake')


# --- jagged-outline: the rim of a lock is a known arc, five of its vertices are knocked out of line
def jagged():
    radius, columns, rows = .12, 33, 5

    def lock(turned=False, lean=0.):
        empty()
        points = []
        for a in np.radians(20 + 100 * np.arange(columns) / (columns - 1)):
            points += [((radius - .008 * r) * math.cos(a), .004 * math.sin(3 * a) + .001 * r + lean * a, (radius - .008 * r) * math.sin(a)) for r in range(rows)]
        points = np.array(points)
        rim = np.arange(columns) * rows
        bad = rim[14:19]
        points[bad] *= 1 + np.array([.0022, -.0018, .0025, -.002, .0015])[:, None] / np.hypot(points[bad, 0], points[bad, 2])[:, None] * (1, 0, 1)
        obj = add('Lock', points, sheet(rows, columns))
        if turned:    # another place, turn and scale; the view turns with it
            obj.location, obj.rotation_euler, obj.scale = (3, -2, 1), (0, 0, math.pi / 2), (2, 2, 2)
            bpy.context.view_layer.update()
        return obj, rim, bad, points

    def off(points, ids):
        return float(abs(np.hypot(points[ids, 0], points[ids, 2]) - radius).max() * 1000)

    def select(obj, ids):
        for group in (obj.data.polygons, obj.data.edges, obj.data.vertices):
            group.foreach_set('select', np.zeros(len(group), dtype=bool))
        for i in ids:
            obj.data.vertices[int(i)].select = True

    obj, rim, bad, points = lock()
    start = off(points, bad)
    select(obj, bad)
    bpy.context.tool_settings.mesh_select_mode = (True, False, False)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.vertices_smooth(factor=.5, repeat=20)
    bpy.ops.object.mode_set(mode='OBJECT')
    smooth = off(shown(obj), bad)
    for turned, lean in ((False, 0), (True, 0), (False, .1)):    # the last one runs away from the viewer
        obj, rim, bad, points = lock(turned, lean)
        select(obj, rim[12:21])
        run('jagged-outline', *([('VIEW, LIMIT = (0, 1, 0), 0.003', 'VIEW, LIMIT = (-1, 0, 0), 0.006')] if turned else ()))
        after = shown(obj)
        others = np.setdiff1d(np.arange(len(points)), bad)
        check(np.allclose(after[others], points[others], atol=1e-7), 'Only the crooked run may move')
        check(np.allclose(after[:, 1], points[:, 1], atol=1e-6), 'The depth must stay')
        repaired = off(after, bad)
        check(repaired < .05, f'The line must follow the arc, {repaired:.3f} mm')
    try:    # once more on the same run: a second key would add the move again
        run('jagged-outline')
    except AssertionError as refused:
        check('Repaired before' in str(refused), str(refused))
    else:
        check(False, 'A repaired run must be refused')
    spans = []
    for run_length in (5, 17):
        first = 16 - run_length // 2
        angles = np.radians(20 + 100 * np.arange(first - 2, first + run_length + 2) / 32)
        x, z = radius * np.cos(angles), radius * np.sin(angles)
        chord = np.array([x[-1] - x[0], z[-1] - z[0]])
        along = ((x - x[0]) * chord[0] + (z - z[0]) * chord[1]) / (chord @ chord)
        height = ((x - x[0]) * -chord[1] + (z - z[0]) * chord[0]) / np.linalg.norm(chord)
        sound = [0, 1, -2, -1]
        spans.append((round(100 * (run_length + 1) / 32), float(abs(np.polyval(np.polyfit(along[sound], height[sound], 3), along) - height).max() * 1000)))
    obj, rim, bad, points = lock()
    for ids, limit, message in ((bad, '0.003', 'Needs'), (rim[12:21], '0.001', 'Needs'), (rim[12:20:2], '0.003', 'one open chain')):
        select(obj, ids)
        try:
            run('jagged-outline', ('0.003', limit))
        except AssertionError as refused:
            check(message in str(refused) or ids is bad, f'Refused for another reason: {refused}')
        else:
            check(ids is bad, 'A move beyond the limit and an open selection must be refused')
    print(f'JAGGED off the arc in mm: dents {start:.2f}, Smooth Vertices x20 {smooth:.2f}, curve through the neighbors {repaired:.3f}; '
          + ', '.join(f'a run over {angle} degrees {error:.2f}' for angle, error in spans))
    check(smooth > 2 * start, 'Smoothing must be the worse choice here')


# --- outline-loft: silhouettes of known bodies, volume of the built part
def loft():
    def outlines(half_x, half_y, power, bend=0.):
        """Front and side mask of a column whose section is |x/a|^p + |y/b|^p < 1; the axis can lean forward."""
        size = 400
        z = (np.arange(size) + .5) / size
        for name, half, shift in (('front', half_x, 0), ('side', half_y, bend)):
            across = (np.arange(size) + .5) / size - .5
            grow = .75 + .25 * np.sin(z * np.pi)
            inside = abs(across[None] - shift * z[:, None]) < (half * grow)[:, None]
            pixels = np.ones((size, size, 4))
            pixels[inside, :3] = 0
            image = picture(name, pixels)
            image.filepath_raw, image.file_format = str(PLACE / f'{name}.png'), 'PNG'
            image.save()
        section = 4 * half_x * half_y * math.gamma(1 + 1 / power) ** 2 / math.gamma(1 + 2 / power)
        return section * float((grow ** 2).mean()), 4 * half_x * half_y * float((grow ** 2).mean())

    report = {}
    for name, shape in {'round arm': (.12, .12, 2), 'oval torso': (.25, .15, 2), 'boxy torso': (.25, .15, 3), 'leaning neck': (.12, .14, 2, -.1)}.items():
        empty()
        true, block = outlines(*shape)
        run('outline-loft', ("'//front.png', '//side.png', 0.60", f"{str(PLACE / 'front.png')!r}, {str(PLACE / 'side.png')!r}, 1.0"),
            ('RINGS, SIDES = 14, 16', 'RINGS, SIDES = 14, 64'))
        part = bpy.data.objects['Part']
        points = shown(part)
        part.data.calc_loop_triangles()
        volume = sum(Vector(points[a]).dot(Vector(points[b]).cross(Vector(points[c]))) for a, b, c in (t.vertices for t in part.data.loop_triangles)) / 6
        report[name] = volume / true, block / true
        check(abs(np.ptp(points[:, 0]) - 2 * shape[0]) < .006 and abs(np.ptp(points[:, 2]) - 1) < .001, f'{name}: size')
        if name == 'leaning neck':
            check(points[points[:, 2] > .99][:, 1].mean() < -.08, 'Left in the side view is the front, -Y')
    print('LOFT volume against the true body, rings / block cut from the same two outlines:',
          ', '.join(f'{name} {ours:.2f} / {block:.2f}' for name, (ours, block) in report.items()))
    check(abs(report['round arm'][0] - 1) < .03 and abs(report['round arm'][1] - 4 / math.pi) < .01 and .87 < report['boxy torso'][0] < .91,
          'Rings must hit round parts, and the text names the loss on boxy ones')


# --- combination-key: jaw and pucker with a sculpted target for both
def face():
    empty()
    x, z = (a.ravel() for a in np.meshgrid(np.linspace(-.5, .5, 41), np.linspace(0, .2, 5)))
    points = np.stack([x, 0 * x, z], 1)
    obj = add('Face', points, sheet(41, 5))
    obj.shape_key_add(name='Basis', from_mix=False)
    jaw, pucker, fix = np.zeros((3, *points.shape))
    jaw[:, 2] = -.12 * np.exp(-(x / .18) ** 2)
    pucker[:, 1] = -.10 * np.exp(-(x / .15) ** 2)
    fix[:, 1] = .03 * np.exp(-((abs(x) - .15) / .05) ** 2)
    for name, move in (('open', jaw), ('pucker', pucker), ('open_pucker', jaw + pucker + fix)):
        obj.shape_key_add(name=name, from_mix=False).data.foreach_set('co', (points + move).astype('f').ravel())
    return obj, points, jaw, pucker, fix


def combination():
    obj, points, jaw, pucker, fix = face()
    block = obj.data.shape_keys.key_blocks

    def error(a, b, share):
        block['open'].value, block['pucker'].value = a, b
        return float(np.linalg.norm(shown(obj) - points - a * jaw - b * pucker - share * fix, axis=1).max() * 1000)

    block['open_pucker'].value = 1
    whole = error(1, 1, 1)
    block['open_pucker'].value = 0
    run('combination-key')
    check(max(error(1, 0, 0), error(0, 1, 0), error(1, 1, 1), error(.5, .5, .25)) < .01, 'Exact at both ends, a quarter at half and half')
    try:
        run('combination-key')
    except AssertionError as refused:
        check('Already done' in str(refused), str(refused))
    else:
        check(False, 'A second run would subtract the two keys again')
    for wrong in (None, 'other keys', 'Unmute'):    # a key masked to one side; another key left on; a muted key
        masked, points, *_ = face()
        block = masked.data.shape_keys.key_blocks
        masked.vertex_groups.new(name='half').add(np.flatnonzero(points[:, 0] < 0).tolist(), 1, 'REPLACE')
        block['open'].vertex_group = 'half'
        block['open'].value = block['pucker'].value = 1
        together = shown(masked)
        if wrong == 'other keys':
            masked.shape_key_add(name='brow', from_mix=False).value = 1
        block['open'].mute = wrong == 'Unmute'
        block['open_pucker'].data.foreach_set('co', together.ravel())
        block['open'].value = block['pucker'].value = 0
        try:
            run('combination-key')
        except AssertionError as refused:
            check(wrong and wrong in str(refused), str(refused))
            continue
        check(not wrong, f'{wrong}: must be refused')
        block['open'].value = block['pucker'].value = 1
        check(abs(shown(masked) - together).max() < 1e-5, 'With a mask nothing may change when nothing was sculpted')
    obj, points, jaw, pucker, fix = face()
    run('combination-key')
    block = obj.data.shape_keys.key_blocks
    curve = obj.data.shape_keys.animation_data.drivers[0].driver
    curve.expression = 'min(a, b)'
    check(error(.5, .5, .5) < .01 and curve.is_simple_expression, 'min must work without Python')
    curve.expression = 'a * b'
    for frame, value in ((1, 0), (11, 1)):
        for name in ('open', 'pucker'):
            block[name].value = value
            block[name].keyframe_insert('value', frame=frame)
    bpy.context.scene.frame_end = 11
    path = PLACE / 'face.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_animations=True)
    raw = path.read_bytes()
    length = struct.unpack('<I', raw[12:16])[0]
    head, body = json.loads(raw[20:20 + length]), raw[28 + length:]
    sampler = head['animations'][0]['samplers'][head['animations'][0]['channels'][0]['sampler']]
    access = head['accessors'][sampler['output']]
    start = head['bufferViews'][access['bufferView']].get('byteOffset', 0) + access.get('byteOffset', 0)
    weights = np.frombuffer(body, '<f4', access['count'], start).reshape(-1, 3)
    print(f'COMBINATION whole pose as key {whole:.0f} mm off, difference with driver 0; GLB weights in the middle {weights[len(weights) // 2].round(2).tolist()}')
    check(np.allclose(weights[len(weights) // 2], (.5, .5, .25), atol=.01), 'The export must sample the driver')


# --- carry-expressions: two meshes of the same lower face, a slit between the lips
def carry():
    slit = .0002

    def lips(name, across, along, line=0.):
        """Cylinder patch with a slit at z = 0 for the middle 60%. Vertices are doubled along it: lower and upper lip."""
        points, ids, faces, middle = [], {}, [], along // 2

        def point(i, j, upper):
            u, w = 2 * i / across - 1, 2 * j / along - 1
            split = j == middle and abs(u) < .6
            key = i, j, upper and split
            if key not in ids:
                ids[key] = len(points)
                points.append((.08 * math.sin(u), -.08 * math.cos(u), w * .05 + line * math.exp(-(w / .3) ** 2) + (slit * (1 if upper else -1) if split else 0)))
            return ids[key]

        for j in range(along):
            for i in range(across):
                faces.append([point(i, j, j >= middle), point(i + 1, j, j >= middle), point(i + 1, j + 1, j >= middle), point(i, j + 1, j >= middle)])
        rows = {index: key for key, index in ids.items()}
        below = np.array([rows[i][1] < middle or (rows[i][1] == middle and not rows[i][2] and abs(2 * rows[i][0] / across - 1) < .6) for i in range(len(points))])
        rim = np.array([rows[i][1] == middle and abs(2 * rows[i][0] / across - 1) < .6 for i in range(len(points))])
        return add(name, points, faces), np.array(points), below, rim

    def jaw(points, below):
        angle = np.arctan2(points[:, 0], -points[:, 1])
        fade = np.exp(-(angle / .5) ** 2 - (points[:, 2] / .03) ** 2) * below
        return np.stack([0 * fade, .003 * fade, -.012 * fade], 1)

    result = []
    for line, half in ((0, False), (.0006, False), (.0006, True)):
        empty()
        old, points, below, _ = lips('Old face copy', 40, 30)
        old.shape_key_add(name='Basis', from_mix=False)
        old.shape_key_add(name='open', from_mix=False).data.foreach_set('co', (points + jaw(points, below)).astype('f').ravel())
        smile = np.stack([0 * points[:, 0], 0 * points[:, 0], .01 * abs(points[:, 0]) / .08], 1)
        old.shape_key_add(name='smile', from_mix=False).data.foreach_set('co', (points + smile).astype('f').ravel())
        if half:    # the copy without the upper lip
            old.data.update()
            keep = bmesh.new()
            keep.from_mesh(old.data)
            bmesh.ops.delete(keep, geom=[f for f in keep.faces if f.calc_center_median().z > 0], context='FACES')
            keep.to_mesh(old.data)
            keep.free()
        new, points, below, rim = lips('New face', 26, 22, line)
        run('carry-expressions')
        keys = new.data.shape_keys.key_blocks
        check([k.name for k in keys] == ['Basis', 'open', 'smile'] and not new.modifiers, 'Names and order must arrive')
        check(not any(k.value for k in keys[1:]), 'The new face must start neutral')
        moved = {}
        for name in ('open', 'smile'):
            flat = np.empty(len(points) * 3, 'f')
            keys[name].data.foreach_get('co', flat)
            moved[name] = flat.reshape(-1, 3) - points
        check(half or abs(moved['smile'][:, 2] - .01 * abs(points[:, 0]) / .08).max() < .0002, 'Each key must carry only its own motion')
        error = np.linalg.norm(moved['open'] - jaw(points, below), axis=1) * 1000
        result.append((float(error.max()), float(error[rim & below].max())))
    for kind in ('SUBSURF', 'MIRROR', 'SMOOTH', 'SOLIDIFY'):    # what usually sits on a new face
        empty()
        old, points, below, _ = lips('Old face copy', 40, 30)
        old.shape_key_add(name='Basis', from_mix=False)
        old.shape_key_add(name='open', from_mix=False).data.foreach_set('co', (points + jaw(points, below)).astype('f').ravel())
        new, points, below, rim = lips('New face', 26, 22)
        new.modifiers.new(kind, kind)
        run('carry-expressions')
        flat = np.empty(len(points) * 3, 'f')
        new.data.shape_keys.key_blocks['open'].data.foreach_get('co', flat)
        worst = np.linalg.norm(flat.reshape(-1, 3) - points - jaw(points, below), axis=1).max() * 1000
        check(worst < .1 and [m.type for m in new.modifiers] == [kind], f'{kind} on the new face: {worst:.2f} mm off')
    new.modifiers.clear()
    new.data.shape_keys.key_blocks['open'].value = 1
    try:
        run('carry-expressions')
    except AssertionError as refused:
        check('to 0' in str(refused), str(refused))
    else:
        check(False, 'A key left on would be copied into every new one')
    print(f'CARRY worst error in mm, jaw travels 12: lips in place {result[0][0]:.2f}, mouth line 0.6 mm too high: lower lip {result[1][1]:.1f}, '
          f'against a copy without the upper lip {result[2][1]:.2f}')
    check(result[0][0] < .1 and result[1][1] > 5 and result[2][1] < .5, 'Accurate in place, and the lip that lies on the wrong side stays behind')


CHECKS = dict(stray=stray, ghost=ghost, jagged=jagged, loft=loft, combination=combination, carry=carry)
print('Blender', bpy.app.version_string)
for name in options.only or CHECKS:
    CHECKS[name]()
print('REPAIR_CHECKS_OK')
