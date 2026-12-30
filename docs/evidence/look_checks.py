"""Checks behind the 3.8 sections on scenes for real-time looks: haze, wet ground, water depth, repeats, window rooms, tracks.

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/look_checks.py -- --eevee

Run in a fresh background process. The code blocks printed in the sections are extracted and executed, not copied.
Every scene is built here, so the right answer is known by construction. Nothing is downloaded.
"""
import argparse
import math
from pathlib import Path
import re
import shutil
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Matrix, Vector

options = argparse.ArgumentParser()
options.add_argument('--references', type=Path, help='another copy of the chapters, for tests',
                     default=Path(__file__).resolve().parents[2] / 'skills/blender-workshop/references')
options.add_argument('--eevee', action='store_true', help='repeat haze and rooms in EEVEE; needs a graphics card')
options.add_argument('--only', action='append', help='run one check by name; repeat for more')
options = options.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
CHAPTER = {'outdoor-air': 'lighting', 'wet-ground': 'materials', 'water-depth': 'materials', 'tile-repeat': 'materials', 'window-rooms': 'materials'}
PLACE = Path(tempfile.mkdtemp())
EEVEE = 'BLENDER_EEVEE' if bpy.app.version >= (5, 0) else 'BLENDER_EEVEE_NEXT'
ENGINES = ('CYCLES', EEVEE) if options.eevee else ('CYCLES',)


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def refuses(call, *args, **settings):
    try:
        call(*args, **settings)
    except ValueError:
        return True
    return False


def printed(topic, call=False):
    """Run the block of a section; without call its last line, the reader's own, is left out."""
    text = (options.references / f'{CHAPTER[topic]}.md').read_text(encoding='utf-8')
    code = re.search(rf'<a name="{topic}"></a>.*?```python\n(.*?)```', text, re.S)[1].rstrip()
    if not call:
        code = code.rsplit('\n', 1)[0]
    space = {'__name__': topic}
    exec(compile(code, topic, 'exec'), space)
    return space


def fresh(world=(0, 0, 0), size=(200, 200), samples=16, engine='CYCLES', sharp=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = engine
    if engine == 'CYCLES':
        scene.cycles.device, scene.cycles.samples, scene.cycles.seed, scene.cycles.use_denoising = 'CPU', samples, 3, False
        if sharp:
            scene.cycles.pixel_filter_type, scene.cycles.filter_width = 'BOX', .01
    elif sharp:
        scene.render.filter_size = 0
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.view_settings.view_transform = 'Standard'
    scene.world = bpy.data.worlds.new('World')
    if not scene.world.node_tree:
        scene.world.use_nodes = True
    next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (*world, 1)
    return scene


def mesh(name, points, faces, mat=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata([tuple(map(float, p)) for p in points], [], faces)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    if mat:
        data.materials.append(mat)
    bpy.context.view_layer.objects.active = obj
    return obj


def flat(name, x0, y0, x1, y1, mat=None, z=0):
    return mesh(name, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], mat)


def block(name, low, high, mat=None):
    points = [(x, y, z) for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2])]
    return mesh(name, points, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat)


def sheet(name, x0, y0, x1, y1, columns, rows, height=lambda x, y: 0, mat=None):
    points = [(x, y, height(x, y)) for y in np.linspace(y0, y1, rows) for x in np.linspace(x0, x1, columns)]
    return mesh(name, points, [(r * columns + c, r * columns + c + 1, (r + 1) * columns + c + 1, (r + 1) * columns + c)
                               for r in range(rows - 1) for c in range(columns - 1)], mat)


def material(name='Test'):
    mat = bpy.data.materials.new(name)
    if not mat.node_tree:
        mat.use_nodes = True
    return mat


def shader(kind, color=(1, 1, 1), socket=None, volume=None, **inputs):
    """A material with one shader; socket(mat) may drive its color; volume adds a second shader node."""
    mat = material()
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new('ShaderNodeOutputMaterial')
    node = tree.nodes.new('ShaderNode' + kind)
    if color is not None:
        node.inputs[0].default_value = (*color, 1)
    if socket:
        tree.links.new(socket(mat), node.inputs[0])
    for name, value in inputs.items():
        node.inputs[name].default_value = value
    tree.links.new(node.outputs[0], out.inputs['Volume' if kind.startswith('Volume') else 'Surface'])
    if volume:
        air = tree.nodes.new('ShaderNodeVolumeAbsorption')
        air.inputs['Color'].default_value, air.inputs['Density'].default_value = (*volume[0], 1), volume[1]
        tree.links.new(air.outputs[0], out.inputs['Volume'])
    return mat


def show(mat, socket):
    """Show one value of a finished material as light."""
    tree = mat.node_tree
    glow = tree.nodes.new('ShaderNodeEmission')
    tree.links.new(socket, glow.inputs[0])
    out = next(n for n in tree.nodes if n.type == 'OUTPUT_MATERIAL')
    tree.links.new(glow.outputs[0], out.inputs['Surface'])


def camera(place, target, lens=50, ortho=None):
    data = bpy.data.cameras.new('Camera')
    obj = bpy.data.objects.new('Camera', data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location, data.lens, data.clip_end = place, lens, 1e5
    obj.rotation_euler = (Vector(target) - Vector(place)).to_track_quat('-Z', 'Y').to_euler()
    if ortho:
        data.type, data.ortho_scale = 'ORTHO', ortho
    bpy.context.scene.camera = obj


def sun(degrees, disc=.53):
    data = bpy.data.lights.new('Sun', 'SUN')
    data.energy, data.angle = 3, math.radians(disc)
    obj = bpy.data.objects.new('Sun', data)
    bpy.context.scene.collection.objects.link(obj)
    high = math.radians(degrees)
    obj.rotation_euler = Vector((math.cos(high), 0, math.sin(high))).to_track_quat('Z', 'Y').to_euler()


def render():
    scene = bpy.context.scene
    image = scene.render.image_settings
    image.file_format, image.color_depth = 'OPEN_EXR', '32'
    target = PLACE / 'shot.exr'
    target.unlink(missing_ok=True)
    scene.render.filepath = str(target)
    bpy.ops.render.render(write_still=True)
    picture = bpy.data.images.load(str(target), check_existing=False)
    picture.colorspace_settings.name = 'Non-Color'
    values = np.empty(len(picture.pixels), 'f')
    picture.pixels.foreach_get(values)
    values = values.reshape(picture.size[1], picture.size[0], -1)[..., :3]
    bpy.data.images.remove(picture)
    return values


def air():
    haze = printed('outdoor-air')['haze']
    for engine in ENGINES:
        seen = {}
        for where in ('none', 'World', 'box'):
            scene = fresh((.05, .05, .05), (60, 60), 64, engine)
            flat('Ground', -20, -20, 20, 20, shader('BsdfDiffuse', (.5, .5, .5)))
            sun(40)
            camera((0, -6, 3), (0, 0, 0))
            if where == 'World':
                tree = scene.world.node_tree
                fog = tree.nodes.new('ShaderNodeVolumeScatter')
                fog.inputs['Density'].default_value = .0005
                tree.links.new(fog.outputs[0], next(n for n in tree.nodes if n.type == 'OUTPUT_WORLD').inputs['Volume'])
            if where == 'box':
                haze(1400, 60, 300)
            seen[where] = float(render().mean())
        print(f'ground lit by sun and sky, {engine}: ' + ', '.join(f'{k} {v:.2f}' for k, v in seen.items()))
        check(seen['none'] > .3 and seen['World'] < .001 and abs(seen['box'] / seen['none'] - 1) < .04, 'fog in the World')
        for height in (0, 60):
            left = []
            for distance in (200, 800, 1600):
                fresh((0, 0, 0), (40, 40), 64, engine)
                haze()
                mesh('Card', [(-9, distance, height - 9), (9, distance, height - 9), (9, distance, height + 9), (-9, distance, height + 9)],
                     [(0, 1, 2, 3)], shader('Emission'))
                camera((0, 0, height), (0, 1, height), 36 * distance / 18)
                left.append(float(render()[15:25, 15:25].mean()))
            wanted = [.5 ** (d / 800 * math.exp(-height / 60)) for d in (200, 800, 1600)]
            print(f'contrast left, {engine}, {height} m up: ' + ' '.join(f'{v:.3f}' for v in left) + ' expected ' + ' '.join(f'{v:.3f}' for v in wanted))
            check(np.allclose(left, wanted, atol=.02), 'haze over distance')
    left = []
    for color in (1, .8):
        fresh((0, 0, 0), (40, 40), 32)
        block('Air', (-900, -5, -900), (900, 900, 900), shader('VolumeScatter', (color,) * 3, Density=math.log(2) / 800))
        mesh('Card', [(-9, 800, -9), (9, 800, -9), (9, 800, 9), (-9, 800, 9)], [(0, 1, 2, 3)], shader('Emission'))
        camera((0, 0, 0), (0, 1, 0), 1600)
        left.append(float(render()[15:25, 15:25].mean()))
    print(f'half distance with white {left[0]:.3f}, with the default gray {left[1]:.3f}, 0.5^0.8 = {.5 ** .8:.3f}')
    check(abs(left[0] - .5) < .005 and abs(left[1] - .5 ** .8) < .005, 'scatter color')
    kept = []
    for half in (800, 200):
        for degrees in (40, 10):
            light = []
            for hazy in (False, True):
                fresh(size=(40, 40), samples=1024)
                flat('Ground', -20, -20, 20, 20, shader('BsdfDiffuse', (.5, .5, .5)))
                sun(degrees)
                camera((0, 0, 5), (0, 0, 0), ortho=4)
                if hazy:
                    haze(half)
                    if bpy.app.version < (5, 0):    # 4.5 walks through the air in steps and is 0.03 too bright with long ones
                        bpy.context.scene.cycles.volume_step_rate = .2
                light.append(float(render().mean()))
            kept.append(light[1] / light[0])
            check(.5 ** (60 / half / math.sin(math.radians(degrees))) - .01 < kept[-1] < 1, 'more light lost than the direct sun has')
    print('light left on the ground at 40 and 10 degrees: half 800 {:.2f} {:.2f}, half 200 {:.2f} {:.2f}'.format(*kept))
    check(np.allclose(kept, (.96, .87, .82, .55), atol=.02), 'low sun in the haze')
    ground, black = (lambda: shader('BsdfDiffuse', (.5, .5, .5))), (lambda: shader('BsdfDiffuse', (0, 0, 0)))
    found = []
    for degrees in (10, 15, 45):
        fresh(size=(2000, 20))
        flat('Ground', -30, -5, 20, 5, ground())
        block('Wall', (-.01, -3, 0), (0, 3, 1), black())
        sun(degrees, 0)
        camera((-7, 0, 30), (-7, 0, 0), ortho=20)
        row = render()[10, :, 0]
        dark = np.where(row < np.median(row[-200:]) / 2)[0]
        found.append((dark.max() - dark.min() + 1) / 100 - .01)
        check(abs(found[-1] - 1 / math.tan(math.radians(degrees))) < .03, 'shadow length')
    blur = []
    for disc in (.53, 3):
        fresh(size=(1200, 40), samples=256)
        flat('Ground', -20, -5, 20, 5, ground())
        block('Wall', (-.05, -2, 0), (.05, 2, 1), black())
        sun(12, disc)
        camera((-3, 0, 30), (-3, 0, 0), ortho=12)
        row = render()[10:30, :600, 0].mean(0)
        full = row[:100].mean()
        blur.append((np.where(row < .1 * full)[0].min() - np.where(row < .9 * full)[0].min()) / 100)
    print('shadow of 1 m at 10, 15, 45 degrees: ' + ' '.join(f'{v:.2f}' for v in found) + f'; soft tip {blur[0]:.2f} m and {blur[1]:.2f} m')
    check(abs(blur[0] - .15) < .02 and abs(blur[1] - .84) < .06, 'soft tip')
    fall = [math.sqrt(2 * h / 9.81) for h in (2, 20)]
    check(abs(fall[1] / fall[0] - math.sqrt(10)) < 1e-9, 'time of a fall')
    fresh()
    printed('outdoor-air', call=True)
    check(len(bpy.data.objects) == 1 and tuple(round(v) for v in bpy.data.objects[0].dimensions) == (6000, 6000, 365), 'printed call')
    check(refuses(haze) and len(bpy.data.objects) == 1, 'second box')
    check(not bpy.context.scene.eevee.use_volume_custom_range, 'EEVEE of 4.5 ends the haze after 100 m')


def normal_picture(color=(.75, .5, .9)):
    picture = bpy.data.images.new('Ripples', 8, 8, float_buffer=True)
    picture.colorspace_settings.name = 'Non-Color'
    picture.pixels.foreach_set(np.tile(np.array((*color, 1), 'f'), 64))
    picture.pack()
    return picture


def wet():
    make = printed('wet-ground')['wet']

    def ground(slope=0, rough=None, **settings):
        fresh(size=(400, 400), samples=1, sharp=True)
        mat = material()
        tree = mat.node_tree
        skin = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
        skin.inputs['Base Color'].default_value = (.4, .3, .2, 1)
        bumps, picture = tree.nodes.new('ShaderNodeNormalMap'), tree.nodes.new('ShaderNodeTexImage')
        picture.image = normal_picture()
        tree.links.new(picture.outputs[0], bumps.inputs['Color'])
        tree.links.new(bumps.outputs[0], skin.inputs['Normal'])
        if rough:
            map_ = tree.nodes.new('ShaderNodeTexImage')
            map_.image = normal_picture((rough,) * 3)
            tree.links.new(map_.outputs[0], skin.inputs['Roughness'])
        obj = sheet('Ground', -20, -20, 20, 20, 5, 5, lambda x, y: slope * x, mat)
        layer = obj.data.uv_layers.new(name='UVMap')
        for loop in obj.data.loops:
            layer.data[loop.index].uv = obj.data.vertices[loop.vertex_index].co.xy / 40
        camera((0, 0, 50), (0, 0, 0), ortho=40)
        make(mat, **settings)
        return mat, skin

    def picture_of(name, **settings):
        mat, skin = ground(**settings)
        show(mat, next(n for n in mat.node_tree.nodes if n.label == 'Puddles').outputs[0] if name == 'pool' else skin.inputs[name].links[0].from_socket)
        return render()

    pool, normal, rough, color = (picture_of(name) for name in ('pool', 'Normal', 'Roughness', 'Base Color'))
    inside, outside = pool[..., 0] > .99999, pool[..., 0] < .00001
    print(f'puddles on {inside.mean():.0%} of flat ground, normal up inside {normal[inside, 2].min():.4f}, outside {normal[outside, 2].mean():.3f}; '
          f'roughness {rough[inside, 0].mean():.2f} and {rough[outside, 0].mean():.2f}')
    check(.3 < inside.mean() < .7 and normal[inside, 2].min() > .9998 and normal[outside, 2].mean() < .95, 'the puddle keeps the ripples')
    check(np.allclose(rough[inside, 0], .02, atol=1e-3) and np.allclose(rough[outside, 0], .5 * .4, atol=1e-3), 'roughness')
    mapped = picture_of('Roughness', rough=.9)[..., 0]
    check(np.allclose(mapped[inside], .02, atol=1e-3) and np.allclose(mapped[outside], .9 * .4, atol=1e-3), 'roughness texture lost')
    check(np.allclose(color[outside].mean(0), (.2, .15, .1), atol=2e-3), 'dark ground')
    low, high = (float((picture_of('pool', level=v)[..., 0] > .5).mean()) for v in (-.01, .01))
    slope = picture_of('pool', slope=.1)[..., 0]
    edge = [np.where(row < .5)[0].min() for row in slope]
    print(f'level -1 cm {low:.0%}, +1 cm {high:.0%}; on a slope of 10% the shore wanders {np.ptp(edge) / 10:.2f} m')
    check(low < inside.mean() < high and np.ptp(edge) / 10 <= .41 and slope[:, 0].min() == 1 and slope[:, -1].max() == 0, 'level line')
    mat, _ = ground()
    check(refuses(make, mat), 'second run')
    fresh()
    empty = material()
    empty.node_tree.nodes.clear()
    check(refuses(make, empty), 'no Principled')
    check(refuses(make, None), 'no material')
    loose = material()
    loose.node_tree.links.clear()
    check(refuses(make, loose), 'Principled without a connection')
    mat = material()
    obj = flat('Ground', -1, -1, 1, 1, mat)
    obj.active_material = mat
    printed('wet-ground', call=True)
    check(any(n.label == 'Puddles' for n in mat.node_tree.nodes), 'printed call')
    ratio = []
    for rough in (.02, .2, .35):
        fresh(size=(400, 400), samples=512)
        flat('Ground', -50, -5, 50, 80, shader('BsdfPrincipled', (0, 0, 0), Roughness=rough))
        mesh('Lamp', [(-.25, 20, 2.75), (.25, 20, 2.75), (.25, 20, 3.25), (-.25, 20, 3.25)], [(0, 1, 2, 3)], shader('Emission', (50, 50, 50)))
        camera((0, 0, 1.7), (0, 12, 0))
        below = render()[:200 + int(400 * 50 / 36 * 1.7 / 12) - 3, :, 0]
        rows, columns = np.where(below > np.percentile(below, 99.95) / 2)
        ratio.append((np.ptp(rows) + 1) / (np.ptp(columns) + 1))
    print('streak, height to width at roughness 0.02, 0.2, 0.35: ' + ' '.join(f'{v:.1f}' for v in ratio))
    check(ratio[0] < 1.3 and 2.4 < ratio[1] < 3.1 and 2.7 < ratio[2] < 3.6, 'streaks')


def water():
    measure = printed('water-depth')['water_depth']
    fresh()
    ground = sheet('Ground', -20, -10, 40, 10, 61, 21, lambda x, y: -x / 10)
    sea = sheet('Water', -10, -9, 60, 9, 141, 19)
    pier = flat('Pier', 5, -10, 8, 10, z=1)
    bpy.context.view_layer.update()
    depth = np.array(measure(sea, ground))
    x = np.array([v.co.x for v in sea.data.vertices])
    wanted = np.where(x > 40, 50, np.clip(x / 10, 0, None))
    check(np.allclose(depth[abs(x - 40) > .01], wanted[abs(x - 40) > .01], atol=1e-4), 'depth on a beach')
    band = x[(depth > 0) & (depth < .15)]
    print(f'depth 10, 20, 30 m out: {depth[x == 10][0]:.2f} {depth[x == 20][0]:.2f} {depth[x == 30][0]:.2f}; land {depth[x < 0].max():.1f}; foam up to {band.max():.1f} m')
    ground.select_set(True), pier.select_set(True)
    bpy.context.view_layer.objects.active = ground
    bpy.ops.object.join()
    again = np.array(measure(sea, ground))
    check(again[(x > 5.1) & (x < 7.9)].max() == 0, 'a pier of one sheet facing up counts as land, as the text says')
    for face in ground.data.polygons:
        if face.center.z > .9 and abs(face.center.x - 6.5) < .1:
            face.flip()
    ground.data.update()
    again = np.array(measure(sea, ground))
    check(np.allclose(again[abs(x - 40) > .01], depth[abs(x - 40) > .01], atol=1e-4), 'water under a pier')
    stored = np.empty(len(x), 'f')
    sea.data.attributes['depth'].data.foreach_get('value', stored)
    check(np.allclose(stored, again) and sum(a.name.startswith('depth') for a in sea.data.attributes) == 1, 'second run')
    check(refuses(measure, flat('Water quad', 0, 0, 1, 1), ground), 'four corners')
    before = stored.copy()
    twin = bpy.data.objects.new('Twin', sea.data)
    bpy.context.scene.collection.objects.link(twin)
    check(refuses(measure, sea, ground), 'shared mesh')
    bpy.data.objects.remove(twin)
    for kind, values in (('ARRAY', {'count': 3}), ('OCEAN', {'geometry_mode': 'GENERATE'})):
        modifier = sea.modifiers.new(kind, kind)
        for name, value in values.items():
            setattr(modifier, name, value)
        check(refuses(measure, sea, ground), f'{kind} adds vertices')
        sea.modifiers.remove(modifier)
    bpy.context.view_layer.objects.active = sea
    bpy.ops.object.mode_set(mode='EDIT')
    check(refuses(measure, sea, ground), 'Edit Mode without a change')
    wave = sea.modifiers.new('Wave', 'WAVE')    # keeps the number of vertices, so only the mode gives it away
    wave.show_in_editmode = True
    check(refuses(measure, sea, ground), 'Edit Mode with a modifier')
    sea.modifiers.remove(wave)
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.subdivide()
    check(refuses(measure, sea, ground), 'Edit Mode')
    bpy.ops.object.mode_set(mode='OBJECT')
    measure(sea, ground)
    check(len(sea.data.attributes['depth'].data) == len(sea.data.vertices) > len(before), 'subdivided water')
    printed('water-depth', call=True)
    tint, light = (.55, .9, .95), []
    for density in (0, .5):
        fresh(size=(20, 20), samples=256)
        flat('Sand', -200, -200, 200, 200, shader('BsdfDiffuse', (.5, .5, .5)), z=-2)
        block('Water', (-100, -100, -2.01), (100, 100, 0), shader('BsdfTransparent', volume=(tint, density)))
        sun(90)
        camera((0, 0, 5), (0, 0, 0))
        light.append(render()[8:12, 8:12].mean((0, 1)))
    left = light[1] / light[0]
    print('light left by 2 m of water, down and up: ' + ' '.join(f'{v:.2f}' for v in left))
    check(np.allclose(left, [math.exp(-(1 - c) * .5 * 4) for c in tint], atol=.004), 'color by depth')


def stains(pixels=256):
    noise = np.fft.fft2(np.random.default_rng(1).normal(size=(pixels, pixels)))
    x, y = np.meshgrid(*[np.fft.fftfreq(pixels) * pixels] * 2)
    value = np.real(np.fft.ifft2(noise * np.exp(-(np.hypot(x, y) / 14) ** 2)))
    return (value - value.min()) / np.ptp(value)


def picture(values, name='Stones'):
    image = bpy.data.images.new(name, *values.shape[::-1], float_buffer=True)
    image.colorspace_settings.name = 'Non-Color'
    image.pixels.foreach_set(np.dstack([values] * 3 + [np.ones_like(values)]).astype('f').ravel())
    image.pack()
    return image


def tiles():
    shuffle = printed('tile-repeat')['shuffle']

    def ground(values, change, repeats=8, second=None):
        fresh(size=(800, 800), samples=1, sharp=True)
        mat = material()
        tree = mat.node_tree
        skin = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
        for name, picked in (('Base Color', values), ('Roughness', second)):
            if picked is not None:
                node = tree.nodes.new('ShaderNodeTexImage')
                node.image, node.interpolation = picture(picked), 'Closest' if second is None and picked.max() == 1 and len(np.unique(picked)) == 2 else 'Linear'
                tree.links.new(node.outputs[0], skin.inputs[name])
        obj = flat('Ground', 0, 0, 1, 1, mat)
        for corner, uv in zip(obj.data.uv_layers.new(name='UVMap').data, ((0, 0), (1, 0), (1, 1), (0, 1))):
            corner.uv = [v * repeats for v in uv]
        camera((.5, .5, 2), (.5, .5, 0), ortho=1)
        change(mat)
        return mat, skin

    def look(*args, socket='Base Color', **settings):
        mat, skin = ground(*args, **settings)
        show(mat, skin.inputs[socket].links[0].from_socket)
        return render()[..., 0]

    def turned(mat):
        tree = mat.node_tree
        node = next(n for n in tree.nodes if n.type == 'TEX_IMAGE')
        def new(kind, *values, **settings):
            made = tree.nodes.new('ShaderNode' + kind)
            for key, value in settings.items():
                setattr(made, key, value)
            for target, value in zip(made.inputs, values):
                if isinstance(value, bpy.types.NodeSocket):
                    tree.links.new(value, target)
                else:
                    target.default_value = value
            return made.outputs[0]
        place = tree.nodes.new('ShaderNodeTexCoord').outputs['UV']
        dice = new('TexWhiteNoise', new('VectorMath', place, operation='FLOOR'))
        quarter = new('Math', new('Math', new('Math', dice, 4, operation='MULTIPLY'), operation='FLOOR'), math.pi / 2, operation='MULTIPLY')
        turn = tree.nodes.new('ShaderNodeVectorRotate')
        turn.rotation_type = 'Z_AXIS'
        turn.inputs['Center'].default_value = (.5, .5, 0)
        tree.links.new(new('VectorMath', place, operation='FRACTION'), turn.inputs['Vector'])
        tree.links.new(quarter, turn.inputs['Angle'])
        tree.links.new(turn.outputs[0], node.inputs['Vector'])

    def alike(image, shift=100):
        return float(np.corrcoef(image[:, :-shift].ravel(), image[:, shift:].ravel())[0, 1])

    def jump(image):
        step = abs(np.diff(image, axis=1))
        return step[:, [i * 100 - 1 for i in range(1, 8)]].mean() / step[:, [i * 100 + 49 for i in range(8)]].mean()

    values = stains()
    plain, spun, moved = look(values, lambda mat: None), look(values, turned), look(values, shuffle)
    bigger = look(values, lambda mat: None, repeats=4)
    print(f'alike one repeat further: plain {alike(plain):.2f}, turned {alike(spun):.2f}, shifted {alike(moved):.2f}; twice as big {alike(bigger, 200):.2f}')
    print(f'jump at tile edges against the middle: plain {jump(plain):.1f}, turned {jump(spun):.1f}, shifted {jump(moved):.1f}; contrast {moved.std() / plain.std():.2f}')
    check(alike(plain) > .99 and alike(bigger, 200) > .99 and alike(moved) < .35, 'repeat')
    check(jump(plain) < 1.2 and jump(moved) < 1.2 and jump(spun) > 1.8 and .9 < moved.std() / plain.std() < 1, 'tile edges')
    steps = [float(abs(np.diff(image, axis=1)).max()) for image in (plain, moved)]
    print(f'largest step between two pixels: plain {steps[0]:.2f}, shifted {steps[1]:.2f}')
    check(steps[1] < 1.3 * steps[0], 'hard edges between the copies')
    pair = [look(values, shuffle, second=values, socket=name) for name in ('Base Color', 'Roughness')]
    check(np.allclose(*pair, atol=1e-5) and pair[0].std() > .05, 'maps drift apart')
    joints = np.ones((256, 256))
    joints[::32], joints[:, ::64] = 0, 0
    lines = {name: look(joints, lambda mat, grid=grid: shuffle(mat, grid=grid), repeats=4) for name, grid in (('free', None), ('grid', (4, 8)))}
    lines['plain'] = look(joints, lambda mat: None, repeats=4)
    wrong = {name: float((abs(lines[name] - lines['plain']) > .02).mean()) for name in ('free', 'grid')}
    print(f'pixels where joints moved: free {wrong["free"]:.0%}, whole bricks {wrong["grid"]:.1%}')
    check(wrong['grid'] < .002 and wrong['free'] > .05, 'bricks')
    mat, _ = ground(values, shuffle)
    check(refuses(shuffle, mat), 'second run')
    mat, skin = ground(values, lambda mat: None)
    mat.node_tree.links.new(next(n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE').outputs['Alpha'], skin.inputs['Alpha'])
    check(refuses(shuffle, mat), 'cutout')
    check(refuses(shuffle, None) and refuses(shuffle, material()), 'nothing to shuffle')
    mat, _ = ground(values, lambda mat: None)
    inner, outer = bpy.data.node_groups.new('Inner', 'ShaderNodeTree'), bpy.data.node_groups.new('Outer', 'ShaderNodeTree')
    inner.nodes.new('ShaderNodeTexImage')
    outer.nodes.new('ShaderNodeGroup').node_tree = inner
    mat.node_tree.nodes.new('ShaderNodeGroup').node_tree = outer
    count = len(mat.node_tree.nodes)
    check(refuses(shuffle, mat) and len(mat.node_tree.nodes) == count, 'image in a group')
    ground(values, lambda mat: printed('tile-repeat', call=True))
    check(sum(n.label == 'Shuffled' for n in bpy.context.object.active_material.node_tree.nodes) == 2, 'printed call')


def facade():
    rooms = printed('window-rooms')['rooms']
    size = (3, 4, 3)

    def place(mat):
        tree = mat.node_tree
        node = tree.nodes.new('ShaderNodeVectorMath')
        node.operation, node.inputs[1].default_value = 'DIVIDE', size
        tree.links.new(tree.nodes.new('ShaderNodeTexCoord').outputs['Object'], node.inputs[0])
        return node.outputs[0]

    worst, far = 0, 0
    for name, move in (('plain', Matrix()), ('turned', Matrix.Translation((5, 2, 1)) @ Matrix.Rotation(.7, 4, 'Z')), ('scaled', Matrix.Diagonal((2, 1.5, .5, 1)))):
        for engine in ENGINES if name == 'plain' else ('CYCLES',):
            for eye in ((4.5, -9, 4.5), (-3, -5, 1), (12, -4, 8)):
                views = []
                for built in (False, True):
                    fresh(size=(300, 200), samples=4, engine=engine, sharp=True)
                    if built:
                        glow, gap = shader('Emission', socket=place), .0005
                        for x in range(3):
                            for z in range(3):
                                room = mesh('Room', [(a, b, c) for a in (gap, 3 - gap) for b in (0, 4) for c in (gap, 3 - gap)],
                                            [(0, 1, 3, 2), (4, 5, 7, 6), (0, 4, 6, 2), (1, 3, 7, 5), (2, 6, 7, 3)], glow)
                                room.matrix_world = move @ Matrix.Translation((3 * x, 0, 3 * z))
                    else:
                        pane = mesh('Pane', [(0, 0, 0), (9, 0, 0), (9, 0, 9), (0, 0, 9)], [(0, 1, 2, 3)])
                        pane.active_material = rooms(pane)
                        pane.matrix_world = move
                        show(pane.active_material, next(n for n in pane.active_material.node_tree.nodes if n.label == 'Room 0-1').outputs[0])
                    camera(move @ Vector(eye), move @ Vector((4.5, 0, 4.5)), 28)
                    views.append(render())
                both = (views[0].max(-1) > 0) & (views[1].max(-1) > 0)
                gap = abs(views[0] - views[1]).max(-1)[both]
                check(both.sum() > 10000, 'nothing to compare')
                if engine == 'CYCLES':
                    worst, far = max(worst, float(np.percentile(gap, 99))), max(far, float((gap > .02).mean()))
                else:
                    check(np.percentile(gap, 95) < .02, f'EEVEE {np.percentile(gap, 95)}')
    print(f'against built rooms: 99% of the pixels within {worst:.4f}, more than 0.02 off {far:.1%}')
    check(worst < .002 and far < .012, 'rooms')
    fresh(size=(400, 400), samples=16)
    pane = mesh('Pane', [(0, 0, 0), (60, 0, 0), (60, 0, 60), (0, 0, 60)], [(0, 1, 2, 3)])
    printed('window-rooms', call=True)
    camera((30, -50, 30), (30, 0, 30), ortho=60)
    image = render()[..., 0]
    lit = np.mean([image[20 * r + 7:20 * r + 13, 20 * c + 7:20 * c + 13].mean() > .1 for r in range(20) for c in range(20)])
    print(f'rooms with light {lit:.0%} of 400')
    check(.52 < lit < .68, 'share of lit rooms')
    fresh(size=(300, 300), samples=16, sharp=True)
    pane = mesh('Pane', [(0, 0, 0), (3, 0, 0), (3, 0, 3), (0, 0, 3)], [(0, 1, 2, 3)])
    pane.active_material = rooms(pane, lit=1)
    camera((1.5, -3, 1.5), (1.5, 0, 1.5), 36)
    image = render()[..., 0]
    back, side, floor = (float(image[r - 3:r + 3, c - 3:c + 3].mean()) for r, c in ((150, 150), (150, 20), (20, 150)))
    print(f'brightness of back wall {back:.2f}, side wall {side:.2f}, floor {floor:.2f}')
    check(side < .8 * back and floor < .8 * back, 'surfaces look alike, the room reads as a colored card')
    check(refuses(rooms, mesh('Inside out', [(0, 0, 0), (0, 0, 9), (9, 0, 9), (9, 0, 0)], [(0, 1, 2, 3)])), 'inside out')
    check(refuses(rooms, flat('Floor', 0, 0, 1, 1)), 'lying pane')
    corners = [(0, 0, 0), (9, 0, 0), (9, 0, 9), (0, 0, 9)]
    thick, row, mixed = (mesh(name, corners, [(0, 1, 2, 3)]) for name in ('Thick', 'Row', 'Mixed'))
    thick.modifiers.new('Solidify', 'SOLIDIFY').thickness = .1
    row.modifiers.new('Array', 'ARRAY').count = 3
    mixed.data.materials.append(material('Wall')), mixed.data.materials.append(material('Glass'))
    empty = bpy.data.objects.new('Empty', None)
    check(refuses(rooms, thick), 'pane with a back')
    check(not refuses(rooms, row), 'a row of panes is fine')
    check(refuses(rooms, mixed) and refuses(rooms, empty), 'not a mesh of its own')
    floor = flat('Floor in Edit Mode', 0, 0, 1, 1)
    bpy.ops.object.mode_set(mode='EDIT')
    check(refuses(rooms, floor), 'Edit Mode hides the faces')
    bpy.ops.object.mode_set(mode='OBJECT')


def tracks():
    def walk(rim=0, dissolve=0, slide=False, cells=200, last=80):
        scene = fresh()
        scene.frame_start, scene.frame_end = 1, last
        ground = sheet('Ground', -1, -.5, 1, .5, cells + 1, cells // 2 + 1)

        def paint(obj, kind):
            modifier = obj.modifiers.new('Paint', 'DYNAMIC_PAINT')
            modifier.ui_type = kind
            with bpy.context.temp_override(object=obj, active_object=obj):
                bpy.ops.dpaint.type_toggle(type=kind)
            return modifier

        def brush(name, length, width):
            obj = block(name, (-length / 2, -width / 2, -.1), (length / 2, width / 2, .1))
            path = ((1, -.6, .4), (10, -.6, .02), (16, -.6, .02), (24, 0, .4), (30, 0, .02), (36, 0, .02), (44, .6, .4))
            if not slide:
                path = path[:3] + ((20, -.6, .4),) + path[3:6] + ((40, 0, .4),) + path[6:]
            for frame, x, z in path:
                obj.location = (x, 0, z)
                obj.keyframe_insert('location', frame=frame)
            action = obj.animation_data.action
            curves = [c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves] if hasattr(action, 'layers') else action.fcurves
            for curve in curves:
                for key in curve.keyframe_points:
                    key.interpolation = 'LINEAR'
            paint(obj, 'BRUSH')
            home = bpy.data.collections.new(name)
            home.objects.link(obj)
            return home

        settings = paint(ground, 'CANVAS').canvas_settings
        for index, (factor, home) in enumerate([(1, brush('Sole', .28, .10))] + ([(-rim, brush('Rim', .34, .16))] if rim else [])):
            if index:
                with bpy.context.temp_override(object=ground, active_object=ground):
                    bpy.ops.dpaint.surface_slot_add()
            surface = settings.canvas_surfaces[index]
            surface.surface_type, surface.displace_factor, surface.brush_collection = 'DISPLACE', factor, home
            surface.frame_start, surface.frame_end = 1, last
            if dissolve:
                surface.use_dissolve, surface.dissolve_speed = True, dissolve
        story = {}
        for frame in range(1, last + 1):
            scene.frame_set(frame)
            data = ground.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            place = np.empty(len(data.vertices) * 3, 'f')
            data.vertices.foreach_get('co', place)
            place = place.reshape(-1, 3)
            first = (abs(place[:, 0] + .6) < .1) & (abs(place[:, 1]) < .03)
            row = place[(abs(place[:, 0] + .6) < .001) & (place[:, 1] > -.001)]
            wall = min(row[row[:, 2] > -.001, 1]) - max(row[row[:, 2] < -.07, 1], default=0)
            story[frame] = (float(place[first, 2].mean()), float(place[:, 2].max()), float((place[:, 2] < -.005).mean() * 2), float(wall))
        return story

    plain, smeared, ridge, snow = walk(), walk(slide=True), walk(rim=.35), walk(dissolve=60)
    print(f'track {-100 * plain[12][0]:.1f} cm, at the end {-100 * plain[80][0]:.1f} cm; two soles cover {plain[80][2] * 1e4:.0f} cm2, dragged {smeared[80][2] * 1e4:.0f} cm2')
    check(abs(plain[12][0] + .08) < .002 and abs(plain[80][0] + .08) < .002 and plain[80][1] < .001, 'depth of a track')
    check(abs(plain[80][2] - .056) < .004 and smeared[80][2] > plain[80][2] * 1.2, 'dragged block')
    print(f'with a rim {100 * ridge[80][1]:.1f} cm high the track is {-100 * ridge[80][0]:.1f} cm deep')
    check(abs(ridge[80][1] - .028) < .002 and abs(ridge[80][0] + .054) < .002, 'rim')
    print(f'fresh snow: {-100 * snow[16][0]:.1f} cm, 22 frames later {-100 * snow[38][0]:.1f} cm, 64 later {-100 * snow[80][0]:.1f} cm')
    check(abs(snow[38][0] + .01) < .003 and abs(snow[80][0]) < .001, 'closing')
    coarse = walk(cells=40)
    print(f'wall of the track {100 * plain[80][3]:.1f} cm with cells of 1 cm, {100 * coarse[80][3]:.1f} cm with cells of 5 cm')
    check(abs(plain[80][3] - .01) < .002 and abs(coarse[80][3] - .05) < .002, 'wall of one cell')


CHECKS = {'air': air, 'wet': wet, 'water': water, 'tiles': tiles, 'facade': facade, 'tracks': tracks}
for name in options.only or CHECKS:
    CHECKS[name]()
shutil.rmtree(PLACE)
print('LOOK_CHECKS_OK', bpy.app.version_string)
