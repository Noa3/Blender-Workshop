"""Legs with a known walk, and the printed code of `ik-fk-switch` and `rotation-flip` run on them.

    blender -b --factory-startup --python-exit-code 1 -P docs/evidence/motion_checks.py -- [--chapter FILE] [--scenes DIR]

--scenes also saves the walks that tests/test_motion_workflow.py measures with `workshop.py feet`.
"""
from math import cos, pi, radians, sin
from pathlib import Path
import re
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

options = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def option(name, default=None):
    return options[options.index(name) + 1] if name in options else default


CHAPTER = Path(option('--chapter') or Path(__file__).resolve().parents[2] / 'skills/blender-workshop/references/motion.md')
FPS, SPEED, CYCLE, STANCE = 24, 1.2, 16, .6     # frames per second, m/s, frames per step cycle, share on the floor
HEEL, BALL = Vector((0, .05, 0)), Vector((0, -.12, .02))     # the foot rolls over these, the second is the toe joint


def check(right, message):
    if not right:
        raise RuntimeError(message)


def empty():
    bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)
    bpy.context.scene.render.fps = FPS


def legs(roll=0, pole_angle=None):
    """Hips, two legs with IK, feet that copy their control, and a mesh with shoes. It looks toward -Y."""
    empty()
    rig = bpy.data.objects.new('Rig', bpy.data.armatures.new('Rig'))
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')

    def bone(name, head, tail, parent=None, deform=True):
        new = rig.data.edit_bones.new(name)
        new.head, new.tail, new.use_deform = head, tail, deform
        new.parent = rig.data.edit_bones.get(parent) if parent else None
        return new

    bone('hips', (0, 0, .9), (0, 0, 1.6))
    for side, x in (('.L', .1), ('.R', -.1)):
        for name, head, tail, parent in (('thigh', (x, 0, .9), (x, -.03, .48), 'hips'), ('shin', (x, -.03, .48), (x, 0, .08), 'thigh' + side),
                                         ('foot', (x, 0, .08), (x, -.12, .02), 'shin' + side), ('toe', (x, -.12, .02), (x, -.19, .02), 'foot' + side)):
            bone(name + side, head, tail, parent).roll = roll if name in ('thigh', 'shin') else 0
        bone('ik_foot' + side, (x, 0, .08), (x, -.12, .02), deform=False)
        bone('ik_knee' + side, (x, -.6, .48), (x, -.7, .48), deform=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    points, faces, weights = [], [], []

    def box(low, high, name):
        first = len(points)
        points.extend((x, y, z) for x in (low[0], high[0]) for y in (low[1], high[1]) for z in (low[2], high[2]))
        faces.extend(tuple(first + i for i in face) for face in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)))
        weights.extend([name] * 8)

    box((-.15, -.1, .9), (.15, .1, 1.7), 'hips')
    for side, x in (('.L', .1), ('.R', -.1)):
        for low, high, name in ((.48, .9, 'thigh'), (.08, .48, 'shin')):
            box((x - .05, -.05, low), (x + .05, .05, high), name + side)
        box((x - .04, BALL.y, 0), (x + .04, HEEL.y, .08), 'foot' + side)
        box((x - .04, -.19, 0), (x + .04, BALL.y, .03), 'toe' + side)
    mesh = bpy.data.meshes.new('Body')
    mesh.from_pydata(points, [], faces)
    body = bpy.data.objects.new('Body', mesh)
    bpy.context.collection.objects.link(body)
    for i, name in enumerate(weights):
        (body.vertex_groups.get(name) or body.vertex_groups.new(name=name)).add([i], 1, 'REPLACE')
    body.modifiers.new('Armature', 'ARMATURE').object = rig
    body.parent = rig
    for side in ('.L', '.R'):
        ik = rig.pose.bones['shin' + side].constraints.new('IK')
        ik.target = ik.pole_target = rig
        ik.subtarget, ik.pole_subtarget, ik.chain_count = 'ik_foot' + side, 'ik_knee' + side, 2
        ik.pole_angle = -pi / 2 - roll if pole_angle is None else pole_angle
        turn = rig.pose.bones['foot' + side].constraints.new('COPY_ROTATION')
        turn.target, turn.subtarget = rig, 'ik_foot' + side
    return rig, body


def around(point, turn, axis='X'):
    return Matrix.Translation(point) @ Matrix.Rotation(turn, 4, axis) @ Matrix.Translation(-point)


def walk(rig, speed=SPEED, frames=None, moves=0, sink=0, floor=0, fps=FPS):
    """In place: a planted foot runs back at `speed`, lands on the heel, leaves over the ball. `moves` drives the figure itself."""
    cycle = CYCLE * fps // FPS
    frames = frames or cycle + 1
    bpy.context.scene.render.fps = fps
    rig.pose.bones['hips'].location.y = -.06     # a straight leg does not reach the ends of the stride
    for frame in range(1, frames + 1):
        for side, start in (('.L', 0), ('.R', .5)):
            at = ((frame - 1) / cycle + start) % 1
            step = speed * STANCE * cycle / fps
            if at < STANCE:
                y, lift, turn = step * (at / STANCE - .5), 0, 0
                toe = 0
                if at < .1:
                    turn, pivot = radians(-20) * (1 - at / .1), HEEL     # the toes are still up
                elif at > .45:
                    turn, pivot = radians(35) * (at - .45) / (STANCE - .45), BALL
                    toe = turn
                else:
                    pivot = HEEL
            else:
                part = (at - STANCE) / (1 - STANCE)
                y, lift = step * (.5 - part), .1 * sin(part * pi) + .03 * (1 - part)
                turn, pivot = radians(35) * (1 - part) + radians(-20) * part, HEEL * part + BALL * (1 - part)
                toe = max(turn, 0)     # the toes do not dig in while the heel is still high
            goal = rig.pose.bones['ik_foot' + side]
            goal.matrix = Matrix.Translation((0, y, lift - sink)) @ around(pivot, turn) @ goal.bone.matrix_local
            goal.rotation_mode = 'QUATERNION'
            for path in ('location', 'rotation_quaternion'):
                goal.keyframe_insert(path, frame=frame)
            ball = rig.pose.bones['toe' + side]
            ball.matrix_basis = Matrix.Rotation(toe, 4, 'X')
            ball.keyframe_insert('rotation_quaternion', frame=frame)
        rig.location = 0, -moves * (frame - 1) / fps, floor
        rig.keyframe_insert('location', frame=frame)
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, frames


def scenes(folder):
    folder.mkdir(parents=True, exist_ok=True)

    def save(name):
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / name), compress=False)

    rig, body = legs()
    walk(rig)
    save('place.blend')
    body.modifiers.new('Subdivision', 'SUBSURF').subdivision_type = 'SIMPLE'
    save('subdivided.blend')
    body.modifiers.remove(body.modifiers[-1])
    rig.animation_data.action.name = 'Walk'
    bpy.ops.export_scene.gltf(filepath=str(folder / 'place.glb'), export_animation_mode='ACTIVE_ACTIONS')
    rig, body = legs()
    walk(rig, frames=2 * CYCLE + 1, moves=SPEED)
    save('travels.blend')
    rig, body = legs()
    walk(rig, frames=2 * CYCLE + 1, moves=1.5)
    save('too_fast.blend')
    rig, body = legs()
    walk(rig, frames=2 * CYCLE + 1, moves=SPEED, sink=.03)
    save('sinks.blend')
    rig, body = legs()
    walk(rig, floor=.5)
    save('platform.blend')
    rig, body = legs()
    walk(rig)
    rig.scale = (100,) * 3       # as an FBX in centimeters
    save('large.blend')
    rig, body = legs()
    walk(rig, fps=30)            # Blender reads a GLB at 24 fps: keys between the frames, a clip that ends between them
    save('thirty.blend')
    bpy.ops.export_scene.gltf(filepath=str(folder / 'thirty.glb'), export_animation_mode='ACTIVE_ACTIONS')
    rig, body = legs()
    walk(rig)
    for side, x in (('.L', .1), ('.R', -.1)):     # soles that hang on the bone without weights, 30 mm too low
        bpy.context.scene.frame_set(1)
        mesh = bpy.data.meshes.new('Sole' + side)
        mesh.from_pydata([(x + a, b, -.03) for a, b in ((-.04, HEEL.y), (.04, HEEL.y), (.04, BALL.y), (-.04, BALL.y))], [], [(0, 1, 2, 3)])
        sole = bpy.data.objects.new('Sole' + side, mesh)
        bpy.context.collection.objects.link(sole)
        bone = rig.pose.bones['foot' + side]
        sole.parent, sole.parent_type, sole.parent_bone = rig, 'BONE', bone.name
        sole.matrix_world = bone.matrix @ bone.bone.matrix_local.inverted()
    save('hard_soles.blend')
    rig, body = legs()
    for side in ('.L', '.R'):
        goal = rig.pose.bones['ik_foot' + side]
        for frame, y in ((1, 0), (13, .1)):
            goal.matrix = Matrix.Translation((0, y, 0)) @ goal.bone.matrix_local
            goal.keyframe_insert('location', frame=frame)
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 13
    save('adrift.blend')
    # On the heel, on heel and then ball, around a far spot, and a skid: the turning spot runs along the floor.
    for name, spots, skid in (('pivot', (HEEL,), 0), ('heel_ball', (HEEL, BALL), 0), ('orbit', (Vector((0, .6, 0)),), 0), ('skid', (HEEL,), .015)):
        rig, body = legs()
        rig.pose.bones['hips'].location.y = -.2
        for frame in range(1, 14):
            for side, x in (('.L', .1), ('.R', -.1)):
                goal, turned = rig.pose.bones['ik_foot' + side], Matrix.Translation((skid * (frame - 1), 0, 0))
                for i, spot in enumerate(spots):
                    turn, about = radians(5) * min(12 // len(spots), max(0, frame - 1 - 12 // len(spots) * i)), Vector((x, spot.y, 0))
                    turned = turned @ around(about, turn, 'Z')
                goal.matrix = turned @ goal.bone.matrix_local
                goal.rotation_mode = 'QUATERNION'
                goal.keyframe_insert('location', frame=frame)
                goal.keyframe_insert('rotation_quaternion', frame=frame)
        bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 13
        save(name + '.blend')
    rig, body = legs()
    walk(rig)
    rig.animation_data.action.name = 'Walk'
    walked = rig.animation_data.action
    pose = rig.animation_data.action = bpy.data.actions.new('Pose')
    rig.pose.bones['hips'].keyframe_insert('location', frame=1)
    lamp = bpy.data.objects.new('Lamp', None)
    bpy.context.collection.objects.link(lamp)
    lamp.keyframe_insert('location', frame=1)
    lamp.keyframe_insert('location', frame=9)
    lamp.animation_data.action.name = 'Sway'
    pose.use_fake_user = walked.use_fake_user = True
    twin = rig.copy()
    twin.name = 'Twin'
    bpy.context.collection.objects.link(twin)
    cover = body.copy()
    cover.modifiers[0].object = cover.parent = twin
    bpy.context.collection.objects.link(cover)
    save('two.blend')
    bpy.data.objects.remove(cover)
    bpy.data.objects.remove(twin)
    rig.animation_data.action = walked
    bpy.ops.export_scene.fbx(filepath=str(folder / 'walk.fbx'), add_leaf_bones=False, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False)


def printed(anchor, **values):
    """Run the code of a section with other settings in its first lines."""
    text = CHAPTER.read_text(encoding='utf-8').split(f'<a name="{anchor}"></a>')[1].split('<a name=')[0]
    code = re.search(r'```python\n(.*?)```', text, re.S)[1]
    for names, old in re.findall(r'^([A-Z][A-Z, ]*) = (.*?)(?:    #.*)?$', code, re.M):
        now = [repr(values.get(n.strip(), v)) for n, v in zip(names.split(','), eval(f'({old},)'))]
        code = code.replace(f'{names} = {old}', f'{names} = {", ".join(now)}', 1)
    exec(compile(code, anchor, 'exec'), {'__name__': anchor})


def refused(words, action, *args, **values):
    try:
        action(*args, **values)
    except AssertionError as error:
        check(words in str(error), f'Expected {words!r}, got {error}')
        return
    raise RuntimeError(f'Accepted: {words}')


def joints(rig, frame, names):
    bpy.context.scene.frame_set(frame)
    return [rig.matrix_world @ p for n in names for p in (rig.pose.bones[n].head, rig.pose.bones[n].tail)]


def apart(a, b):
    return max((p - q).length for p, q in zip(a, b))


def switches():
    """Joints of one leg before and after the switch, in every frame that must not change."""
    names, worst, jump = ['thigh.L', 'shin.L', 'foot.L', 'toe.L'], 0, 0
    for roll, angle, mode in ((0, None, 'QUATERNION'), (.7, None, 'XYZ'), (0, .4, 'ZXY'), (-1.1, 2.5, 'AXIS_ANGLE')):
        rig, _ = legs(roll, angle)
        rig.scale, rig.rotation_euler = (1.3,) * 3, (0, 0, .6)
        for name in names:
            rig.pose.bones[name].rotation_mode = mode if name != 'toe.L' else 'QUATERNION'
        walk(rig, frames=33, moves=SPEED)
        old = {f: joints(rig, f, names) for f in range(1, 34)}
        shin = rig.pose.bones['shin.L'].constraints[0]
        shin.influence = 0
        jump = max(jump, apart(joints(rig, 12, names), old[12]))
        shin.influence = 1
        printed('ik-fk-switch', FRAME=12)
        worst = max(worst, *(apart(joints(rig, f, names), old[f]) for f in range(1, 13)))
        check(joints(rig, 20, names)[1] != old[20][1], 'The leg still follows the IK control after the switch')
        copies = rig.pose.bones['foot.L'].constraints[0]
        check(copies.influence == 0, 'The foot still follows the IK control after the switch')
        swing = rig.pose.bones['thigh.L']           # a pose of its own in FK, knee out of the plane
        bpy.context.scene.frame_set(20)
        swing.matrix = Matrix.Translation(swing.head) @ Matrix.Rotation(.35, 4, 'Y') @ Matrix.Translation(-swing.head) @ swing.matrix
        path = {'QUATERNION': 'quaternion', 'AXIS_ANGLE': 'axis_angle'}.get(mode, 'euler')
        swing.keyframe_insert('rotation_' + path, frame=20)
        old = {f: joints(rig, f, names) for f in range(1, 23)}
        printed('ik-fk-switch', FRAME=22, TO='IK')
        worst = max(worst, *(apart(joints(rig, f, names), old[f]) for f in range(1, 23)))
        bpy.context.scene.frame_set(24)
        check(copies.influence == 1, 'The foot does not follow the IK control again')
        refused('already', printed, 'ik-fk-switch', FRAME=24, TO='IK')
    rig, _ = legs()             # a foot that copies place and rotation of the target
    second = rig.pose.bones['foot.L'].constraints.new('COPY_LOCATION')
    second.target, second.subtarget = rig, 'ik_foot.L'
    walk(rig)
    printed('ik-fk-switch', FRAME=6)
    check([c.influence for c in rig.pose.bones['foot.L'].constraints] == [0, 0], 'One constraint of the foot was left on')
    rig, _ = legs()
    refused('two-bone IK', printed, 'ik-fk-switch', LOWER='thigh.L')
    rig.pose.bones['shin.L'].constraints[0].influence = 0
    thigh, shin = rig.pose.bones['thigh.L'], rig.pose.bones['shin.L']
    bpy.context.view_layer.update()
    shin.matrix = Matrix.Translation(thigh.tail) @ thigh.matrix.to_3x3().to_4x4()      # as straight as a pole
    refused('straight', printed, 'ik-fk-switch', FRAME=5, TO='IK')
    check(worst < .001, f'The switch moves a joint by {worst}')
    print(f'SWITCH joints stay within {worst * 1000:.2f} mm in every earlier frame and at the switch; without matching {jump * 1000:.0f} mm')


def between(a, b):
    """Angle between two orientations. The same one can come out as almost 0 or almost 360 degrees, depending on the processor."""
    angle = a.rotation_difference(b).angle % (2 * pi)
    return min(angle, 2 * pi - angle)


def flips():
    """Keys that say the same pose with other numbers. Between them the limb spins, afterwards it must not."""
    def tumble(frame):         # more than two full turns, tilted
        return Quaternion((0, 0, 1), frame * .16) @ Quaternion((1, 0, 0), .5 * sin(frame * .1))

    def swing(frame):          # past a right angle about the middle axis of XYZ
        return Quaternion((0, 0, 1), .2) @ Quaternion((0, 1, 0), 2.4 * sin(frame * .07))

    def nod(frame):            # and of YXZ
        return Quaternion((0, 0, 1), .2) @ Quaternion((1, 0, 0), 2.4 * sin(frame * .07))

    def convert(turn, mode):   # as programs do that keep the middle angle within 90 degrees: past it they turn the other two by 180
        angles, middle = turn.to_euler(mode), 'XYZ'.index(mode[1])
        if turned is not tumble and abs(angles[middle]) > pi / 2:
            for i, v in enumerate(angles[:]):
                angles[i] = (pi if v > 0 else -pi) - v if i == middle else v - pi if v > 0 else v + pi
            check(between(turn, angles.to_quaternion()) < .001, 'Not the same pose')
        return angles

    def values(rig):
        return [k.co.y for c in curves(rig.animation_data.action) for k in c.keyframe_points]

    worst, spin = 0, 0
    for mode, turned in (('QUATERNION', tumble), ('XYZ', tumble), ('YXZ', tumble), ('ZYX', tumble), ('XYZ', swing), ('YXZ', nod), ('QUATERNION', swing)):
        rig, _ = legs()
        arm = rig.pose.bones['hips']
        for thing in (arm, rig):
            thing.rotation_mode = mode
            for frame in range(1, 90, 4):
                turn = turned(frame)
                if mode == 'QUATERNION':
                    thing.rotation_quaternion = turn if turn.w >= 0 else -turn     # what a conversion from a matrix gives
                    thing.keyframe_insert('rotation_quaternion', frame=frame)
                else:
                    thing.rotation_euler = convert(turn, mode)
                    thing.keyframe_insert('rotation_euler', frame=frame)

        def errors():
            found = []
            for frame in range(1, 86):
                bpy.context.scene.frame_set(frame)
                for matrix in (arm.matrix_basis, rig.matrix_basis):
                    found.append(between(matrix.to_quaternion(), turned(frame)))
            return max(found)

        spin = max(spin, errors())
        before = values(rig)
        printed('rotation-flip')
        check(values(rig) == before, 'The first look already writes')
        printed('rotation-flip', WRITE=True)
        worst = max(worst, errors())
        before = values(rig)
        printed('rotation-flip', WRITE=True)
        check(values(rig) == before, 'A second run changes keys')
    check(spin > 3 and worst < .12, f'Spins by {spin} before and {worst} after the repair')
    print(f'FLIPS between the keys up to {spin * 57.3:.0f} degrees off before, {worst * 57.3:.1f} after')

    rig, _ = legs()            # free handles lie beside the reversed value and must not stay there
    arm = rig.pose.bones['hips']
    for frame, sign in ((1, 1), (9, -1), (17, 1)):
        arm.rotation_quaternion = sign * Quaternion((1, 0, 0), frame * .05)
        arm.keyframe_insert('rotation_quaternion', frame=frame)
    for curve in curves(rig.animation_data.action):
        for k in curve.keyframe_points:
            k.handle_left_type = k.handle_right_type = 'FREE'
            k.handle_left, k.handle_right = (k.co.x - 3, k.co.y), (k.co.x + 3, k.co.y)
    printed('rotation-flip', WRITE=True)
    for frame in range(1, 18):
        bpy.context.scene.frame_set(frame)
        check(abs(arm.matrix_basis.to_euler().x - frame * .05) < .1, f'Old handles bend frame {frame}')

    empty()                    # two objects share one action
    pair = [bpy.data.objects.new(name, None) for name in ('Rig', 'Other')]
    shared = bpy.data.actions.new('Shared')
    for thing in pair:
        bpy.context.collection.objects.link(thing)
        thing.rotation_mode = 'QUATERNION'
        thing.animation_data_create().action = shared
        for frame, sign in ((1, 1), (9, -1)):
            thing.rotation_quaternion = sign * Quaternion((1, 0, 0), frame * .05)
            thing.keyframe_insert('rotation_quaternion', frame=frame)
    printed('rotation-flip', WRITE=True)
    signs = []
    for thing in pair:
        bag, = (b for part in shared.layers for strip in part.strips for b in strip.channelbags if b.slot == thing.animation_data.action_slot)
        signs.append(bag.fcurves[0].keyframe_points[1].co.y > 0)
    check(signs == [True, False], f'Repair the named object and only that: {signs}')

    rig, _ = legs()            # keys of a mode that is no longer used
    old = rig.pose.bones['toe.R']
    for frame, turn in ((1, 3), (9, -3)):
        old.rotation_mode = 'XYZ'
        old.rotation_euler = turn, 0, 0
        old.keyframe_insert('rotation_euler', frame=frame)
        old.rotation_mode, old.rotation_quaternion = 'QUATERNION', (1, 0, 0, 0)
        old.keyframe_insert('rotation_quaternion', frame=frame)
    before = values(rig)
    printed('rotation-flip', WRITE=True)
    check(values(rig) == before, 'Keys of an unused rotation mode were changed')

    rig, _ = legs()            # a wheel that shall turn, beside a lone channel
    wheel, arm = rig.pose.bones['hips'], rig.pose.bones['toe.L']
    for frame, turn in ((1, 0), (9, 2 * pi)):
        wheel.rotation_mode = arm.rotation_mode = 'XYZ'
        wheel.rotation_euler = 0, turn, 0
        wheel.keyframe_insert('rotation_euler', frame=frame)
        arm.rotation_euler = turn - 3, 0, 0
        arm.keyframe_insert('rotation_euler', index=0, frame=frame)
    before = values(rig)
    printed('rotation-flip', PART='toe', WRITE=True)
    check(values(rig) == before, 'A wheel or a lone channel was changed')
    print('WHEEL left alone with PART')


def curves(action):
    return [c for part in action.layers for strip in part.strips for bag in strip.channelbags for c in bag.fcurves]


def slide(rig, first, last):
    """How far the sole of the left foot gets from where it stood, in meters."""
    body, places = bpy.data.objects['Body'], []
    sole = [v.index for v in body.data.vertices if v.co.z < .001 and body.vertex_groups[v.groups[0].group].name == 'foot.L']
    for frame in range(first, last + 1):
        bpy.context.scene.frame_set(frame)
        shown = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        places.append(sum((shown.matrix_world @ shown.data.vertices[i].co for i in sole), Vector()) / len(sole))
    return places


def claims():
    """Numbers the text gives for a rolling ankle and for the handles of a planted foot."""
    rig, _ = legs()
    walk(rig, frames=17, moves=SPEED)
    ankle = [p for f in range(1, 10) for p in joints(rig, f, ['foot.L'])[:1]]
    rolls = max((p - ankle[0]).xy.length for p in ankle)
    found = {}
    for kind in ('BEZIER', 'LINEAR'):
        rig, _ = legs()
        rig.pose.bones['hips'].location.y = -.06
        goal = rig.pose.bones['ik_foot.L']
        for frame, y, z in ((1, -.24, 0), (11, .24, 0), (14, 0, .1), (17, -.24, 0)):
            goal.matrix = Matrix.Translation((0, y, z)) @ goal.bone.matrix_local
            goal.keyframe_insert('location', frame=frame)
        for curve in curves(rig.animation_data.action):
            for k in curve.keyframe_points:
                k.interpolation = kind
        steady = [Vector((0, .048 * i, 0)) for i in range(11)]      # what a figure at a steady speed needs
        track = slide(rig, 1, 11)
        found[kind] = max(abs(p.y - track[0].y - s.y) for p, s in zip(track, steady))
    check(.04 < rolls < .05 and found['BEZIER'] > .02 and found['LINEAR'] < .002, f'{rolls}, {found}')
    print(f"CLAIMS the ankle moves {rolls * 1000:.0f} mm over a foot that does not slide; a step of 480 mm slides {found['BEZIER'] * 1000:.0f} mm "
          f"with default handles, {found['LINEAR'] * 1000:.0f} mm with linear keys")
    # avatar-sources: x from the front and y from the side give the place in a view from the character's left
    empty()
    camera = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    bpy.context.collection.objects.link(camera)
    camera.data.type, camera.data.ortho_scale = 'ORTHO', 2
    for degrees in (0, 20, 45, 70, 90):
        a = radians(degrees)
        camera.location = Vector((sin(a), -cos(a), 0)) * 5
        camera.rotation_euler = (-camera.location).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.view_layer.update()
        for x, y in ((0, -.09), (.031, -.075), (-.2, .13)):
            seen = (camera.matrix_world.inverted() @ Vector((x, y, .4))).x
            check(abs(seen - (x * cos(a) + y * sin(a))) < 1e-6, f'The view at {degrees} degrees disagrees with the rule')
    print(f'VIEWS a nose 90 mm in front lies {90 * sin(radians(45)):.0f} mm off at 45 degrees')


if option('--scenes'):
    scenes(Path(option('--scenes')))
    print('SCENES_OK')
else:
    switches()
    flips()
    claims()
    print('MOTION_CHECKS_OK', bpy.app.version_string)
