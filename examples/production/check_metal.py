"""Verify a reopened metal.blend and its PNGs; optional contact sheets use Pillow."""
from array import array
import json
import math
from pathlib import Path
import sys


# Top-left PNG coordinates; (left, top) included, (right, bottom) excluded.
SIZE = (512, 352)
TOP = (205, 80, 307, 85)       # horizontal strip entirely on the back of the flat annulus
CROWN = (120, 185, 370, 243)   # broad front wall, not the floor
LIP = (145, 251, 269, 295)     # left front of the foot, straddling its square lip
GLINT = (104, 184, 219, 231)   # front-left key reflection, excludes the fixed return
LIGHTS = ('neutral', 'grazing')
FINISHES = ('metal', 'plastic', 'rough', 'tight')


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def rounded(values, digits=5):
    return tuple(round(v, digits) for v in values)


def check_scene(scene):
    import bpy
    from mathutils import Vector
    body, boom = scene.objects['Guide collar'], scene.objects['Key boom']
    bevel = body.modifiers['Edge break']
    nodes = body.active_material.node_tree.nodes
    node = nodes['Principled BSDF']
    surface = nodes['Material Output'].inputs['Surface']
    require(surface.is_linked and surface.links[0].from_node == node and len(nodes) == 2,
            'expected the untextured Principled to directly shade the part')
    sockets = node.inputs
    allowed = [(sockets[s].path_from_id('default_value'), 0) for s in ('Metallic', 'Roughness')]
    allowed.extend([(bevel.path_from_id('width'), 0), ('rotation_euler', 1)])
    curves = [fc for action in bpy.data.actions for layer in action.layers for strip in layer.strips
              for bag in strip.channelbags for fc in bag.fcurves]
    require(sorted((fc.data_path, fc.array_index) for fc in curves) == sorted(allowed),
            'only Metallic, Roughness, edge width and key-boom pitch may be animated')
    require(all(k.interpolation == 'CONSTANT' for fc in curves for k in fc.keyframe_points), 'interpolated test stops')
    require(not bpy.data.libraries and not any(im.source == 'FILE' for im in bpy.data.images), 'external asset in fixture')
    v, r, cy = scene.view_settings, scene.render, scene.cycles
    require((scene.unit_settings.system, scene.unit_settings.scale_length, rounded(body.scale)) ==
            ('METRIC', 1, (1, 1, 1)), 'object or unit scale changed')
    require(rounded(sockets['Base Color'].default_value) == (.73, .39, .18, 1) and
            (sockets['IOR'].default_value, sockets['Specular IOR Level'].default_value,
             sockets['Coat Weight'].default_value) == (1.5, .5, 0), 'a second material control changed')
    require((scene.display_settings.display_device, v.view_transform, v.look, v.exposure, v.gamma) ==
            ('sRGB', 'AgX', 'None', 0, 1) and r.image_settings.color_management == 'FOLLOW_SCENE', 'display lock changed')
    require((r.engine, cy.device, cy.samples, cy.seed, cy.use_animated_seed, cy.use_adaptive_sampling,
             cy.use_denoising) == ('CYCLES', 'CPU', 96, 23, False, False, True), 'sampling lock changed')
    require((r.resolution_x, r.resolution_y) == SIZE and r.resolution_percentage == 100, 'framing changed')
    cam = scene.camera
    require(cam.name == 'Locked camera' and cam.data.type == 'ORTHO' and round(cam.data.ortho_scale, 5) == .095
            and rounded(cam.location) == (.105, -.165, .112), 'camera or magnification changed')
    aim = (Vector((0, 0, .0105)) - cam.location).normalized()
    require((cam.matrix_world.to_quaternion() @ Vector((0, 0, -1)) - aim).length < 1e-5, 'camera aim changed')
    require((bevel.segments, bevel.offset_type, bevel.profile) == (6, 'OFFSET', .5), 'edge profile changed')
    for name, width, height, power in [('Wide strip', .036, .062, .16), ('Narrow strip', .015, .062, .16*15/36),
                                      ('Fixed rear softbox', .070, .110, .13), ('Fixed return', .086, .067, .025)]:
        obj = scene.objects[name]
        require(obj.data.shape == 'RECTANGLE' and obj.data.normalize and rounded(obj.data.color) == (1, 1, 1)
                and rounded((obj.data.size, obj.data.size_y, obj.data.energy)) == rounded((width, height, power)),
                f'{name}: card size, color, power or normalization changed')
        if name.endswith('strip'):
            require(obj.parent == boom and round(obj.location.x, 5) == .140, 'split key detached or off boom')
    require(scene.objects['Fixed black blade'].parent == scene.objects['Fixed rear softbox'], 'missing fixed flag')

    rows = []
    names = {m.frame: m.name for m in scene.timeline_markers}
    require(len(names) == len(scene.timeline_markers) == scene.frame_end == 8, 'expected eight distinct frame stops')
    for frame in range(1, 9):
        scene.frame_set(frame)
        light, finish = LIGHTS[(frame-1)//4], FINISHES[(frame-1)%4]
        name = f'{light}-{finish}'
        require(names[frame] == name, f'frame {frame}: wrong label')
        direction = boom.matrix_world.to_quaternion() @ Vector((1, 0, 0))
        actual = rounded((sockets['Metallic'].default_value, sockets['Roughness'].default_value,
                          bevel.width * 1000, math.degrees(math.asin(direction.z))), 3)
        expected = (0 if finish == 'plastic' else 1, .48 if finish == 'rough' else .12,
                    .12 if finish == 'tight' else 1.2, 50 if light == 'neutral' else 10)
        require(actual == expected, f'{name}: (Metallic, Roughness, radius mm, pitch °) {actual} != {expected}')
        # At +Y the foot has a 90° lip. Measure the actual evaluated tangent inset,
        # not just the requested modifier value (clamping can silently reduce it).
        obj = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        section = [v.co for v in obj.data.vertices if abs(v.co.x) < 1e-7 and v.co.y > .034]
        inset = 1000 * (max(p.y for p in section) - max(p.y for p in section if abs(p.z - .0055) < 1e-7))
        require(abs(inset - expected[2]) < .01, f'{name}: evaluated lip {inset:.3f} mm')
        rows.append(dict(frame=frame, png=name+'.png', metallic=actual[0], roughness=actual[1],
                         bevel_mm=actual[2], measured_lip_mm=round(inset, 4), key_elevation_deg=actual[3]))
    return rows


def pixels(path):
    import bpy
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        image.colorspace_settings.name = 'Non-Color'  # read saved display codes without an sRGB decode
        require(tuple(image.size) == SIZE and image.channels == 4, f'unexpected image layout: {path}')
        rgba = array('f', [0]) * (SIZE[0] * SIZE[1] * 4)
        image.pixels.foreach_get(rgba)
        return rgba
    finally:
        bpy.data.images.remove(image)


def luma(rgba, box):
    x0, y0, x1, y1 = box
    for y in range(y0, y1):
        for x in range(x0, x1):
            i = 4 * ((SIZE[1]-1-y)*SIZE[0] + x)
            yield 255 * (.2126*rgba[i] + .7152*rgba[i+1] + .0722*rgba[i+2])


def span(rgba):
    values = sorted(luma(rgba, TOP))
    return values[len(values)*9//10] - values[len(values)//10]


def mean_difference(a, b, box):
    return sum(abs(x-y) for x, y in zip(luma(a, box), luma(b, box))) / ((box[2]-box[0]) * (box[3]-box[1]))


def key_y(rgba):
    levels = [max(0, value - 150) for value in luma(rgba, GLINT)]
    require(sum(levels) > 0, 'no bright key in the front-left crop')
    w = GLINT[2] - GLINT[0]
    return sum((GLINT[1] + i//w)*v for i, v in enumerate(levels)) / sum(levels)


def check_images(folder):
    images = {(l, f): pixels(folder / f'{l}-{f}.png') for l in LIGHTS for f in FINISHES}
    evidence = {'png_rects_xyxy_from_top_left': {'top': TOP, 'crown': CROWN, 'lip': LIP, 'key': GLINT},
                'top_span_p90_minus_p10_display_codes': {}, 'vs_metal_mean_abs_display_codes': {}}
    for light in LIGHTS:
        base, plastic, rough, tight = (images[light, f] for f in FINISHES)
        spans = [span(im) for im in (base, plastic, rough, tight)]
        require(spans[0] > 50, f'{light}: top-face reflection span {spans[0]:.1f} <= 50 codes')
        require(spans[0] - spans[2] > 35, f'{light}: roughness did not soften the reflected flag')
        require(spans[0] - spans[1] > 20, f'{light}: dielectric looks like the bare metal on the annulus')
        body, lip, unchanged = (mean_difference(base, plastic, CROWN), mean_difference(base, tight, LIP),
                                mean_difference(base, tight, TOP))
        require(body > 15, f'{light}: dielectric body did not change')
        require(lip > 3 and unchanged < 5, f'{light}: edge change not localized to the lip')
        evidence['top_span_p90_minus_p10_display_codes'][light] = dict(zip(FINISHES, rounded(spans, 1)))
        evidence['vs_metal_mean_abs_display_codes'][light] = dict(plastic_crown=round(body, 1),
                                                                 tight_lip=round(lip, 1), tight_top=round(unchanged, 1))
    key = [key_y(images[l, 'metal']) for l in LIGHTS]
    require(key[1] - key[0] > 6, 'grazing key did not move down the crown')
    light_diff = {f: round(mean_difference(images['neutral', f], images['grazing', f], GLINT), 1) for f in FINISHES}
    require(min(light_diff.values()) > 8, f'duplicate or unchanged light condition: {light_diff}')
    evidence['key_centroid_y_px_weight_above_code_150'] = dict(zip(LIGHTS, rounded(key, 1)))
    evidence['relight_key_crop_mean_abs_display_codes'] = light_diff
    return evidence


def verify():
    import bpy
    folder = Path(bpy.data.filepath).parent
    manifest = {'blender': bpy.app.version_string, 'scene': Path(bpy.data.filepath).name,
                'render': 'Cycles CPU, 96 fixed samples, seed 23, denoised; 512x352 RGB8 sRGB/AgX, None, 0 EV, gamma 1',
                'frames': check_scene(bpy.context.scene), 'display_png_checks': check_images(folder)}
    path = folder / 'metal-check.json'
    path.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(f'PASS: eight native stops and PNGs; four animated inputs, measured lips, flag contrast and moving key. {path}')


def plates(folder):
    """Optional presentation only. Numerical evidence always uses the original PNGs."""
    from PIL import Image, ImageDraw, ImageFont
    def sheet(file, title, sub, columns, rows, crop=None):
        w, h = (384, 264) if crop is None else (crop[2]-crop[0], crop[3]-crop[1])
        gap, pad, header = 8, 14, 75
        canvas = Image.new('RGB', (2*pad + len(columns)*w + (len(columns)-1)*gap,
                                  header + len(rows)*(h+32) + pad), '#202428')
        pen = ImageDraw.Draw(canvas)
        def text(x, y, value, size, color):
            pen.text((x, y), value, fill=color, font=ImageFont.load_default(size=size))
        text(pad, 8, title, 22, '#f4eee4'); text(pad, 37, sub, 14, '#c4c5c3')
        for i, col in enumerate(columns):
            text(pad+i*(w+gap), 59, col, 14, '#e5c198')
        for j, (row, names) in enumerate(rows):
            y = header + j*(h+32)
            text(pad, y+4, row, 14, '#e4e5e5')
            for i, name in enumerate(names):
                with Image.open(folder / (name+'.png')) as source:
                    tile = source.convert('RGB')
                    tile = tile.crop(crop) if crop else tile.resize((w, h), Image.Resampling.LANCZOS)
                    canvas.paste(tile, (pad+i*(w+gap), y+27))
        canvas.save(folder / file, 'WEBP', quality=88, method=6)
    sheet('metal-material-light.webp', 'Guide collar  /  material and light',
          'Same warm base, 0.12 roughness and 1.20 mm lip. Only the split key moves between columns.',
          ['50°  /  neutral key', '10°  /  grazing key'],
          [('Bare metal  /  Metallic 1', ['neutral-metal', 'grazing-metal']),
           ('Dielectric  /  Metallic 0', ['neutral-plastic', 'grazing-plastic'])])
    sheet('metal-finish-edge.webp', 'Guide collar  /  finish or form?',
          'Identical 1:1 crops. Compare each change to the first column; compare rows for light only.',
          ['Reference  /  0.12, 1.20 mm', 'Roughness only  /  0.48', 'Lip radius only  /  0.12 mm'],
          [(f'{angle}° key', [f'{light}-{f}' for f in ('metal', 'rough', 'tight')])
           for light, angle in zip(LIGHTS, (50, 10))], (112, 134, 400, 310))


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--plates':
        plates(Path(sys.argv[2]))  # ordinary Python with Pillow >= 10.1 and WebP
    else:
        verify()  # stock Blender; no Pillow, NumPy, add-on or asset download
