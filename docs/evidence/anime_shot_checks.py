"""Synthetic checks behind the 3.1 shot and rig sections. Run in a fresh background process:

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/anime_shot_checks.py

Nothing is saved or rendered. No artwork, avatar, model weights or network access required.
"""
import math

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def camera(name, kind, location, target, **settings):
    data = bpy.data.cameras.new(name)
    data.type = kind
    for key, value in settings.items():
        setattr(data, key, value)
    cam = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = location
    cam.rotation_euler = (Vector(target) - Vector(location)).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    return cam


def turn_ratio():
    """Projected eye widths on a rigid head of radius 1. Eyes 18 degrees wide, centred at +-25 degrees azimuth."""
    scene = bpy.context.scene
    scene.render.resolution_x = scene.render.resolution_y = 1000
    ortho = camera('Flat', 'ORTHO', (0, -10, 0), (0, 0, 0), ortho_scale=4)
    portrait = camera('Portrait', 'PERSP', (0, -9, 0), (0, 0, 0), lens=85)

    def width(cam, centre, yaw):
        ends = [Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Vector((math.sin(a), -math.cos(a), 0))
                for a in (math.radians(centre - 9), math.radians(centre + 9))]
        left, right = (world_to_camera_view(scene, cam, p).x for p in ends)
        return max(0.0, right - left)

    for cam in (ortho, portrait):
        table = {yaw: (width(cam, 25, yaw) / width(cam, 25, 0), width(cam, -25, yaw) / width(cam, -25, 0))
                 for yaw in range(0, 61)}
        far, near = table[30]
        match = min(table, key=lambda yaw: abs(table[yaw][0] - .46))
        print('TURN', cam.name, 'yaw 30: far %.2f near %.2f' % (far, near),
              '| far 0.46 is reached at yaw', match, 'with near %.2f' % table[match][1])
        if cam is ortho:
            check(abs(far - math.cos(math.radians(55)) / math.cos(math.radians(25))) < 1e-4, 'Projection mismatch')
            check(38 <= match <= 42, 'Unexpected equivalent yaw')
    flat, curved = (width(ortho, side, 30) / width(ortho, side, 0) for side in (15, 35))
    print('TURN yaw 30, flat view: far %.2f with eyes at 15 degrees, %.2f at 35 degrees' % (flat, curved))
    check(flat > .7 and curved < .55, 'Eye placement should change the far ratio')


def strokes(name, mode=None, keyed=(1,)):
    # An empty bpy collection is falsy, so test for the attribute (4.5 name), not for its truth value.
    pool = bpy.data.grease_pencils_v3 if hasattr(bpy.data, 'grease_pencils_v3') else bpy.data.grease_pencils
    data = pool.new(name)
    layer = data.layers.new('Ink')
    for frame in keyed:
        drawing = layer.frames.new(frame).drawing
        drawing.add_strokes([12])
        for i, point in enumerate(drawing.strokes[0].points):
            point.position = (i * .1, 0, 0)
            point.radius = .01
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    if mode:
        noise = obj.modifiers.new('Boil', 'GREASE_PENCIL_NOISE')
        noise.factor, noise.noise_scale, noise.use_random, noise.random_mode, noise.step = .3, .6, True, mode, 2
    return obj


def mesh_boil(phase):
    """A mesh outline whose noise offset is floor((frame + phase) / 2)."""
    mesh = bpy.data.meshes.new('Outline')
    mesh.from_pydata([(i * .1, 0, 0) for i in range(12)], [(i, i + 1) for i in range(11)], [])
    obj = bpy.data.objects.new('Outline', mesh)
    bpy.context.scene.collection.objects.link(obj)
    tree = bpy.data.node_groups.new('Boil', 'GeometryNodeTree')
    for direction in ('INPUT', 'OUTPUT'):
        tree.interface.new_socket('Geometry', in_out=direction, socket_type='NodeSocketGeometry')
    node = tree.nodes.new
    time, add, half, floor = node('GeometryNodeInputSceneTime'), *(node('ShaderNodeMath') for _ in range(3))
    add.operation, half.operation, floor.operation = 'ADD', 'DIVIDE', 'FLOOR'
    add.inputs[1].default_value, half.inputs[1].default_value = phase, 2
    noise, place = node('ShaderNodeTexNoise'), node('GeometryNodeSetPosition')
    noise.noise_dimensions = '4D'
    start, end = node('NodeGroupInput'), node('NodeGroupOutput')
    for a, b in ((time.outputs['Frame'], add.inputs[0]), (add.outputs[0], half.inputs[0]),
                 (half.outputs[0], floor.inputs[0]), (floor.outputs[0], noise.inputs['W']),
                 (noise.outputs['Color'], place.inputs['Offset']), (start.outputs[0], place.inputs['Geometry']),
                 (place.outputs[0], end.inputs[0])):
        tree.links.new(a, b)
    obj.modifiers.new('Boil', 'NODES').node_group = tree
    return obj


def line_boil():
    odd = (1, 3, 5, 7, 9, 11)
    lines = {'steps': strokes('Boiling', 'STEP'), 'same settings, other object': strokes('Other', 'STEP'),
             'keyframes': strokes('Keyed', 'KEYFRAME', odd), 'no modifier': strokes('Still'),
             'mesh floor(f/2)': mesh_boil(0), 'mesh floor((f+1)/2)': mesh_boil(1)}

    def shape(obj, frame):
        data = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        if obj.type == 'MESH':
            points = [v.co for v in data.vertices]
        else:
            drawing = [k for k in data.layers[0].frames if k.frame_number <= frame][-1].drawing
            points = [p.position for p in drawing.strokes[0].points]
        return [tuple(round(c, 6) for c in p) for p in points]

    seen = {key: [] for key in lines}
    for frame in range(1, 13):
        bpy.context.scene.frame_set(frame)
        for key, obj in lines.items():
            seen[key].append(shape(obj, frame))
    even = [2, 4, 6, 8, 10, 12]
    for key, expected in (('steps', even), ('keyframes', [3, 5, 7, 9, 11]), ('no modifier', []),
                          ('mesh floor(f/2)', even), ('mesh floor((f+1)/2)', [3, 5, 7, 9, 11])):
        changes = [i + 2 for i in range(11) if seen[key][i] != seen[key][i + 1]]
        print('BOIL', key, '| new drawing at frames', changes)
        check(changes == expected, 'Unexpected phase: ' + key)
    check(seen['steps'] != seen['same settings, other object'], 'Two objects share one noise pattern')


def layered_planes():
    """Full-canvas cards at different depths, scaled by distance, must reproduce the flat drawing at rest."""
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    cam = camera('Stage', 'PERSP', (0, -8, 0), (0, 0, 0), lens=50)

    def corners(distance, compensate=True):
        k = distance / 8 if compensate else 1
        return [Vector((x * 1.6 * k, distance - 8, z * .9 * k)) for x in (-1, 1) for z in (-1, 1)]

    def screen(points):
        return [world_to_camera_view(scene, cam, p) for p in points]

    base = screen(corners(8))
    for name, distance in (('fringe', 7.6), ('face', 8), ('back hair', 8.5), ('background', 14)):
        shift = max((a - b).xy.length for a, b in zip(base, screen(corners(distance))))
        loose = max((a - b).xy.length for a, b in zip(base, screen(corners(distance, False))))
        check(shift < 1e-6, 'Compensated card moved at rest')
        cam.location.x = .2
        bpy.context.view_layer.update()
        moved = screen(corners(distance))[0].x - screen(corners(8))[0].x
        expected = -.2 * cam.data.lens / cam.data.sensor_width * (1 / distance - 1 / 8)
        check(abs(moved - expected) < 1e-5, 'Parallax formula mismatch')
        cam.location.x = 0
        bpy.context.view_layer.update()
        print('LAYER', name, 'rest offset %.1e' % shift, 'without scaling %.3f' % loose,
              'parallax at 0.2 truck %+.1f px of 1920' % (moved * 1920))


def depth_range():
    """A static wall must keep one grey level while something else approaches the camera."""
    wall, near_plane, far_plane = 10.0, 1.0, 12.0
    levels = []
    for prop in (6.0, 4.0, 2.0):
        lo, hi = 1 / wall, 1 / prop                       # per-frame min/max of inverse depth
        levels.append(((1 / 9 - lo) / (hi - lo), (1 / 9 - 1 / far_plane) / (1 / near_plane - 1 / far_plane)))
    print('DEPTH object at 9 m, per-frame range:', ['%.3f' % a for a, _ in levels],
          'fixed shot range:', ['%.3f' % b for _, b in levels])
    check(levels[0][0] / levels[-1][0] > 5 and len({b for _, b in levels}) == 1, 'Expected pumping only per frame')


def beats():
    fps, bpm = 30, 128
    exact = [round(i * fps * 60 / bpm) for i in range(33)]
    added = [i * round(fps * 60 / bpm) for i in range(33)]
    print('BEAT 128 BPM at 30 fps, beat 32: indexed', exact[-1], 'accumulated', added[-1])
    check(exact[-1] - added[-1] == 2, 'Unexpected drift')


def spring(length, stiffness, fps, drag=.4, gravity=0.0, seconds=3.0):
    """One joint of the published VRM update rule. Root snaps 45 degrees; returns the remaining angle over time."""
    axis = Vector((math.sin(math.radians(45)), 0, -math.cos(math.radians(45))))
    tail = previous = Vector((0, 0, -length))
    dt, angles = 1 / fps, []
    for _ in range(round(seconds * fps)):
        following = tail + (tail - previous) * (1 - drag) + axis * stiffness * dt + Vector((0, 0, -gravity * dt))
        previous, tail = tail, following.normalized() * length
        angles.append(math.degrees(math.atan2(tail.x, -tail.z)) - 45)  # negative: not there yet, positive: overshoot
    return angles


def spring_scale():
    def settle(angles, fps):
        return (max((i for i, a in enumerate(angles) if abs(a) > 4.5), default=-1) + 1) / fps

    base = settle(spring(.1, 1, 60), 60)
    large = settle(spring(.2, 1, 60), 60)
    fixed = settle(spring(.2, 2, 60), 60)
    print('SPRING settles after %.3f s; avatar scaled x2 %.3f s; with stiffness x2 as well %.3f s' % (base, large, fixed))
    check(abs(base - fixed) < 1e-9 < large - base, 'Scaling rule failed')
    droop = [spring(size, size * 10, 60, gravity=power)[-1] for size, power in ((.1, .5), (.2, .5), (.2, 1))]
    print('SPRING rest droop %.1f deg; scaled x2 without gravity %.1f; gravity scaled too %.1f' % tuple(droop))
    check(abs(droop[0] - droop[2]) < 1e-6 < abs(droop[0] - droop[1]), 'Gravity must scale with stiffness')
    for drag in (.1, .4):
        peak = {fps: max(spring(.1, .1, fps, drag)) for fps in (30, 60, 144)}
        print('SPRING drag', drag, 'overshoot', {k: round(v, 1) for k, v in peak.items()}, 'degrees by frame rate')
        check((peak[30] - peak[144] > 5) == (drag == .1), 'Frame-rate dependence changed')


def rig_resize():
    """Apply Scale on an armature against the recipe that restores bone-parented children and location keys."""
    def build():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        rig = bpy.data.objects.new('Rig', bpy.data.armatures.new('Rig'))
        bpy.context.scene.collection.objects.link(rig)
        bpy.context.view_layer.objects.active = rig
        rig.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        root = rig.data.edit_bones.new('root')
        root.head, root.tail = (0, 0, 0), (0, 0, 1.5)
        head = rig.data.edit_bones.new('head')
        head.head, head.tail, head.parent = (0, 0, 1.5), (0, 0, 1.7), root
        bpy.ops.object.mode_set(mode='OBJECT')
        prop = bpy.data.objects.new('Prop', None)
        bpy.context.scene.collection.objects.link(prop)
        prop.parent, prop.parent_type, prop.parent_bone = rig, 'BONE', 'head'
        pose = rig.pose.bones['root']
        for frame, x in ((1, 0), (10, .5)):
            pose.location.x = x
            pose.keyframe_insert('location', frame=frame)
        bpy.context.scene.frame_set(1)
        bpy.context.view_layer.update()
        return rig, prop

    def gap(rig, prop):
        return (prop.matrix_world.translation - rig.matrix_world @ rig.pose.bones['head'].head).length

    def step(rig):
        ends = []
        for frame in (1, 10):
            bpy.context.scene.frame_set(frame)
            ends.append(rig.matrix_world @ rig.pose.bones['root'].head)
        return (ends[1] - ends[0]).length

    def apply():
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bpy.context.view_layer.update()

    rig, prop = build()
    before, stride = gap(rig, prop), step(rig)
    bpy.context.scene.frame_set(1)
    rig.scale *= 2
    bpy.context.view_layer.update()
    apply()
    plain, plain_stride = gap(rig, prop), step(rig)

    rig, prop = build()
    rig.scale *= 2
    bpy.context.view_layer.update()
    wanted = prop.matrix_world.copy()
    apply()
    prop.matrix_world = wanted
    bpy.context.view_layer.update()
    print('RESIZE prop above head joint %.2f m; Apply Scale x2 alone %.2f; restored %.2f' % (before, plain, gap(rig, prop)))
    print('RESIZE keyed step %.2f m; after Apply Scale x2 still %.2f' % (stride, plain_stride))
    check(abs(gap(rig, prop) - 2 * before) < 1e-5 < abs(plain - 2 * before), 'Bone-parented children behaved differently')
    check(abs(plain_stride - stride) < 1e-5, 'Location keys were rescaled')


if __name__ == '__main__':
    check(bpy.app.background and not bpy.data.filepath,
          'Run only in a fresh Blender background process, without a scene file')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for run in (turn_ratio, line_boil, layered_planes, depth_range, beats, spring_scale, rig_resize):
        run()
    print('ANIME_SHOT_CHECKS_OK', bpy.app.version_string)
