"""Build and render an original guide collar. Run with stock Blender; see metal.md."""
import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


# All lengths are metres. These are frame stops, not an animation to judge in motion.
FINISHES = (
    # name, Metallic, Roughness, bevel offset (a radius at the square lips)
    ('metal',   1.0, .12, .00120),
    ('plastic', 0.0, .12, .00120),
    ('rough',   1.0, .48, .00120),
    ('tight',   1.0, .12, .00012),
)
LIGHT_STOPS = (('neutral', 50.0), ('grazing', 10.0))


def link(name, data=None):
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def material(name, color, roughness):
    mat = bpy.data.materials.new(name)
    if mat.node_tree is None:  # 4.x; 5.3 creates the tree with the material.
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes['Principled BSDF']
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Roughness'].default_value = roughness
    return mat, bsdf


def collar():
    # A continuous turned section: opposed wrench flats on the base, crowned outer
    # wall, a recessed seat and a real through-bore. Each tag shades the outgoing face.
    profile = [(.037, 0, 'flange'), (.037, .0055, 'flat'), (.031, .0055, 'round')]
    for angle in range(0, 57, 4):
        a = math.radians(angle)
        profile.append((.031 - .014 * (1 - math.cos(a)), .0085 + .014 * math.sin(a),
                        'flat' if angle == 56 else 'round'))
    top = profile[-1][1]
    profile.extend([(.0165, top, 'round'), (.0165, .0155, 'flat'),
                    (.0105, .0155, 'round'), (.0105, 0, 'flat')])
    n = 160
    vertices, faces, smooth = [], [], []
    for j, (r, z, surface) in enumerate(profile):
        for i in range(n):
            a = math.tau * i / n
            c, s = math.cos(a), math.sin(a)
            radius = min(r, .0345 / max(abs(c), 1e-8)) if j < 2 else r
            vertices.append((radius * c, radius * s, z))
            k, h = (j + 1) % len(profile), (i + 1) % n
            faces.append((j*n+i, j*n+h, k*n+h, k*n+i))
            on_flat = r * abs(math.cos(a + math.pi/n)) > .0345
            smooth.append(surface == 'round' or (surface == 'flange' and not on_flat))
    mesh = bpy.data.meshes.new('Continuous turned section')
    mesh.from_pydata(vertices, [], faces)
    mesh.polygons.foreach_set('use_smooth', smooth)
    mesh.update()
    obj = link('Guide collar', mesh)
    mat, bsdf = material('One finish — fixed warm base', (.73, .39, .18), .12)
    obj.data.materials.append(mat)
    bsdf.inputs['IOR'].default_value = 1.5
    bsdf.inputs['Specular IOR Level'].default_value = .5
    bsdf.inputs['Coat Weight'].default_value = 0
    bevel = obj.modifiers.new('Edge break', 'BEVEL')
    bevel.limit_method = 'ANGLE'
    bevel.angle_limit = math.radians(33)
    bevel.offset_type = 'OFFSET'
    bevel.segments = 6
    bevel.profile = .5
    bevel.use_clamp_overlap = False
    return bsdf, bevel


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat('-Z', 'Y').to_euler()


def panel(name, watts, width, height):
    lamp = bpy.data.lights.new(name, 'AREA')
    lamp.shape, lamp.energy, lamp.size, lamp.size_y = 'RECTANGLE', watts, width, height
    lamp.color = (1, 1, 1)
    lamp.normalize = True
    return link(name, lamp)


def studio(scene):
    camera = link('Locked camera', bpy.data.cameras.new('Orthographic inspection'))
    camera.data.type, camera.data.ortho_scale, camera.data.clip_start = 'ORTHO', .095, .001
    camera.location = (.105, -.165, .112)
    aim(camera, (0, 0, .0105))
    scene.camera = camera
    bpy.ops.mesh.primitive_plane_add(size=.8)
    floor = bpy.context.object
    floor.name = 'Graphite sweep'
    floor.data.materials.append(material('Matte sweep', (.033, .040, .049), .80)[0])
    world = bpy.data.worlds.new('Neutral surround')
    if world.node_tree is None:
        world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value, bg.inputs['Strength'].default_value = (.25, .25, .25, 1), .20
    scene.world = world

    # Two white ribbons + an unlit gap are the reflection target. Rotate their
    # common boom, not their power, size, distance, color or gap.
    boom = link('Key boom')
    boom.location.z = .012
    boom.rotation_euler.z = math.radians(-132)
    for name, width, power, y in (('Wide strip', .036, .16, -.025),
                                   ('Narrow strip', .015, .16*15/36, .019)):
        light = panel(name, power, width, .062)
        light.parent, light.location = boom, (.140, y, 0)
        light.rotation_euler = Vector((-1, 0, 0)).to_track_quat('-Z', 'Y').to_euler()
    # A real black card in front of the fixed bank cuts a diagonal into its
    # reflection. Nothing is stamped on the part or added in compositing.
    bounce = panel('Fixed rear softbox', .13, .070, .110)
    face = Vector((0, 0, .0201))
    bounce.location = face + .115 * Vector((-.105, .165, .1015)).normalized()
    aim(bounce, face)
    bounce.rotation_euler.rotate_axis('Z', math.radians(23))
    mesh = bpy.data.meshes.new('Black card rectangle')
    mesh.from_pydata([(-.005, -.063, 0), (.005, -.063, 0),
                      (.005, .063, 0), (-.005, .063, 0)], [], [(0, 1, 2, 3)])
    blade = link('Fixed black blade', mesh)
    blade.parent, blade.location = bounce, (0, 0, -.002)
    blade.data.materials.append(material('Black card', (.002, .002, .002), 1)[0])
    side = panel('Fixed return', .025, .086, .067)
    side.location = (.115, .029, .050)
    aim(side, (0, 0, .012))
    return boom


def setup(scene):
    scene.unit_settings.system, scene.unit_settings.scale_length = 'METRIC', 1
    scene.render.engine = 'CYCLES'
    scene.cycles.device, scene.cycles.samples = 'CPU', 96
    scene.cycles.use_denoising, scene.cycles.use_adaptive_sampling = True, False
    scene.cycles.seed, scene.cycles.use_animated_seed = 23, False
    scene.cycles.max_bounces = 6
    scene.display_settings.display_device = 'sRGB'
    view = scene.view_settings
    view.view_transform, view.look, view.exposure, view.gamma = 'AgX', 'None', 0, 1
    render = scene.render
    render.resolution_x, render.resolution_y, render.resolution_percentage = 512, 352, 100
    render.image_settings.file_format, render.image_settings.color_mode = 'PNG', 'RGB'
    render.image_settings.color_depth = '8'
    render.dither_intensity = 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path, help='new or empty output directory')
    parser.add_argument('--scene-only', action='store_true', help='build the editable frame stops without rendering')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    out = args.out.resolve()
    if out.exists() and any(out.iterdir()):
        parser.error('choose a new or empty --out directory; refusing to mix runs')
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    setup(scene)
    bsdf, bevel = collar()
    boom = studio(scene)
    for light, elevation in LIGHT_STOPS:
        for finish, metallic, roughness, radius in FINISHES:
            frame = 1 + len(scene.timeline_markers)
            scene.timeline_markers.new(f'{light}-{finish}', frame=frame)
            for socket, value in (('Metallic', metallic), ('Roughness', roughness)):
                bsdf.inputs[socket].default_value = value
                bsdf.inputs[socket].keyframe_insert('default_value', frame=frame)
            bevel.width = radius
            bevel.keyframe_insert('width', frame=frame)
            boom.rotation_euler.y = -math.radians(elevation)
            boom.keyframe_insert('rotation_euler', index=1, frame=frame)
    # Python-inserted keys need explicit holds; setting the editor preference
    # alone left the two material models blended on subframes in Blender 5.3.
    for action in bpy.data.actions:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:
                            key.interpolation = 'CONSTANT'
                        curve.update()
    scene.frame_start, scene.frame_end = 1, len(scene.timeline_markers)
    scene.frame_set(1)
    scene.render.filepath = '//rerender-'
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = scene.objects['Guide collar']
    scene.objects['Guide collar'].select_set(True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.region_3d.view_perspective = 'CAMERA'
    bpy.ops.wm.save_as_mainfile(filepath=str(out / 'metal.blend'), compress=True)
    if not args.scene_only:
        for marker in sorted(scene.timeline_markers, key=lambda m: m.frame):
            scene.frame_set(marker.frame)
            scene.render.filepath = str(out / f'{marker.name}.png')
            bpy.ops.render.render(write_still=True)
    print(f'Metal lab: {out} ({scene.frame_end} frame stops)')


if __name__ == '__main__':
    main()
