"""Checks behind the 3.3 sections on twist helpers, blinking, girths and parametric bodies.

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/body_checks.py
    blender ... -P docs/evidence/body_checks.py -- --body body-light.glb

Run in a fresh background process. The code blocks printed in the sections are extracted and executed, not copied.
Every scene is built here and nothing is downloaded. The second call repeats the readings on a standard body that you
saved yourself with anime-body 0.2.0 ("light" mesh). That file has its own license and is not part of this repository.
"""
import argparse
import json
import math
import os
from pathlib import Path
import re
import struct
import sys
import tempfile

import bmesh
import bpy
from mathutils import Euler, Quaternion, Vector, geometry

options = argparse.ArgumentParser()
options.add_argument('--body', type=Path, help='GLB of the standard body, "light" mesh, saved with anime-body 0.2.0')
options.add_argument('--chapter', type=Path, help='another copy of the chapter, for tests',
                     default=Path(__file__).resolve().parents[2] / 'skills/blender-workshop/references/figure-workflows.md')
options = options.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
RADIUS, LENGTH, SEGMENTS = .04, .24, 48


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def printed(topic, **changes):
    """The code block of a section, with the values a reader would set."""
    code = re.search(rf'<a name="{topic}"></a>.*?```python\n(.*?)```', options.chapter.read_text(encoding='utf-8'), re.S)[1]
    for old, new in changes.get('swap', ()):
        check(old in code, f'{topic}: {old!r} is no longer in the printed code')
        code = code.replace(old, new)
    return code


def link(name, data):
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def evaluated(obj):
    bpy.context.view_layer.update()
    return obj.evaluated_get(bpy.context.evaluated_depsgraph_get())


def about_y(degrees):
    return Quaternion((0, 1, 0), math.radians(degrees))


def limb(radii=(RADIUS,), turn=Euler()):
    """A limb of two bones along its own +Y. Skin blends from Forearm to Hand over the 6 cm around the joint."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    data = bpy.data.armatures.new('Rig')
    rig = link('Rig', data)
    rig.rotation_euler = turn
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for name, start, end, parent in (('Chest', -.2, 0, None), ('Forearm', 0, LENGTH, 'Chest'), ('Hand', LENGTH, LENGTH + .08, 'Forearm')):
        bone = data.edit_bones.new(name)
        bone.head, bone.tail = (0, start, 0), (0, end, 0)
        bone.parent = data.edit_bones.get(parent) if parent else None
    bpy.ops.object.mode_set(mode='OBJECT')
    rings = 153
    skins = []
    for number, radius in enumerate(radii):
        points, faces = [], []
        for i in range(rings):
            y = -.06 + (LENGTH + .1) * i / (rings - 1)
            points += [(radius * math.cos(a), y, radius * math.sin(a)) for a in (math.tau * j / SEGMENTS for j in range(SEGMENTS))]
        for i in range(rings - 1):
            faces += [(i * SEGMENTS + j, i * SEGMENTS + (j + 1) % SEGMENTS, (i + 1) * SEGMENTS + (j + 1) % SEGMENTS, (i + 1) * SEGMENTS + j)
                      for j in range(SEGMENTS)]
        mesh = bpy.data.meshes.new('Skin')
        mesh.from_pydata(points, [], faces)
        skin = link(f'Skin{number}', mesh)
        groups = {bone.name: skin.vertex_groups.new(name=bone.name) for bone in data.bones}
        for v in mesh.vertices:
            hand = min(1, max(0, (v.co.y - LENGTH + .03) / .06))
            chest = min(1, max(0, (.03 - v.co.y) / .06))
            for name, weight in (('Hand', hand), ('Chest', chest), ('Forearm', 1 - hand - chest)):
                if weight:
                    groups[name].add([v.index], weight, 'REPLACE')
        skin.parent = rig
        skin.modifiers.new('Rig', 'ARMATURE').object = rig
        skins.append(skin)
    for bone in rig.pose.bones:
        bone.rotation_mode = 'QUATERNION'
    return rig, skins


def thinnest(skin, radius=RADIUS):
    """Smallest cross-section along the limb as a share of the rest section. Twisting keeps every ring flat."""
    points = [v.co.copy() for v in evaluated(skin).data.vertices]
    rest = SEGMENTS / 2 * radius ** 2 * math.sin(math.tau / SEGMENTS)
    share = []
    for i in range(0, len(points), SEGMENTS):
        ring = points[i:i + SEGMENTS]
        share.append(abs(sum(a.x * b.z - b.x * a.z for a, b in zip(ring, ring[1:] + ring[:1]))) / 2 / rest)
    return min(share)


def split(**values):
    code = printed('twist-bones', swap=[(old, new) for old, new in values.values()])
    exec(compile(code, 'twist-bones', 'exec'), {})


def twist_helpers():
    rig, (skin,) = limb()
    plain = {}
    for angle in (80, 120, 170):
        rig.pose.bones['Hand'].rotation_quaternion = about_y(angle)
        plain[angle] = thinnest(skin)
        check(abs(plain[angle] - math.cos(math.radians(angle / 2)) ** 2) < .002, 'Linear blending should follow cos²(angle / 2)')
    print('TWIST one blend:', {a: round(v, 3) for a, v in plain.items()})
    check(round(plain[80], 2) == .59 and round(plain[120], 2) == .25, 'Quoted values of the plain blend')
    for steps, quoted in ((3, .88), (6, .97)):
        # The rig is turned and a wider sleeve lies over the skin: the split must not depend on the object's place.
        rig, skins = limb((RADIUS, RADIUS * 1.3), Euler((.4, .2, 1.1)))
        twin = link('Twin', skins[0].data)    # shares the mesh: its weights must be split once, not twice
        twin.parent = rig
        twin.modifiers.new('Rig', 'ARMATURE').object = rig
        split(steps=('steps, reach = 6', f'steps, reach = {steps}'))
        for skin in skins:
            for v in skin.data.vertices:
                check(abs(sum(g.weight for g in v.groups) - 1) < 1e-5, 'The split must keep the sum of the weights')
        rest = thinnest(skins[0])
        check(abs(rest - 1) < 1e-4, 'The helpers must not change the rest shape')
        row = {}
        for angle in (80, 120, -120):
            rig.pose.bones['Hand'].rotation_quaternion = about_y(angle)
            row[angle] = thinnest(skins[0])
            sleeve = thinnest(skins[1], RADIUS * 1.3)
            check(abs(sleeve - row[angle]) < .002, 'Sleeve and skin must keep the same share')
        print('TWIST', steps, 'steps:', {a: round(v, 3) for a, v in row.items()})
        check(round(row[120], 2) == quoted and abs(row[120] - row[-120]) < .002, 'Quoted value of the helper chain')


def mirrored():
    """Half a mesh under a Mirror modifier, bones named .L and .R: turning one hand must not touch the other arm."""
    rig, (skin,) = limb()
    bpy.ops.object.mode_set(mode='EDIT')
    bones = rig.data.edit_bones
    for name in ('Forearm', 'Hand'):
        bones[name].name = name + '.L'
    for bone in bones:
        bone.head.x, bone.tail.x = .1, .1
    for name, parent in (('Forearm', 'Chest'), ('Hand', 'Forearm.R')):
        other = bones.new(name + '.R')
        other.head, other.tail = (Vector((-.1, *end.yz)) for end in (bones[name + '.L'].head, bones[name + '.L'].tail))
        other.parent = bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    for name in ('Forearm', 'Hand'):
        if group := skin.vertex_groups.get(name):
            group.name = name + '.L'
        skin.vertex_groups.new(name=name + '.R')
    for v in skin.data.vertices:
        v.co.x += .1
    skin.modifiers.new('Mirror', 'MIRROR')
    skin.modifiers.move(1, 0)
    hand = rig.pose.bones['Hand.L']
    hand.rotation_mode = 'QUATERNION'

    def other_arm():
        hand.rotation_quaternion = about_y(0)
        rest = [v.co.copy() for v in evaluated(skin).data.vertices]
        hand.rotation_quaternion = about_y(120)
        return max((v.co - r).length for v, r in zip(evaluated(skin).data.vertices, rest) if r.x < 0)

    before = other_arm()
    for side in 'LR':
        split(limb=("'Forearm', 'Hand'", f"'Forearm.{side}', 'Hand.{side}'"))
    after, thin = other_arm(), thinnest(skin)
    print('TWIST mirrored rig: the other arm moves %.4f m before and %.4f m after the split, section %.3f' % (before, after, thin))
    check(before < 1e-6 and after < 1e-6, 'The other arm must stay still')
    check(thin > .96, 'The split must also work on a mirrored mesh')


def shoulder():
    values = {}
    for fixed in (False, True):
        rig, (skin,) = limb()
        if fixed:
            split(source=("'Forearm', 'Hand'", "'Forearm', 'Forearm'"), reach=('steps, reach = 6, 1.0', 'steps, reach = 6, .65'))
            helpers = {g.index for g in skin.vertex_groups if 'Twist' in g.name}
            ends = max(v.co.y for v in skin.data.vertices if any(g.group in helpers and g.weight > 1e-6 for g in v.groups)) / LENGTH
            check(.6 < ends < .651, 'The helpers should end at the chosen reach')
        rig.pose.bones['Forearm'].rotation_quaternion = about_y(120)
        values[fixed] = thinnest(skin)
    print('TWIST upper arm turned 120: plain %.3f, with helpers %.3f' % (values[False], values[True]))
    check(values[False] < .26 and values[True] > .9, 'Undoing the twist should keep the shoulder thick')


def twist_reading():
    """Bend the wrist and twist it: what does the helper receive?"""
    rig, _ = limb()
    split(steps=('steps, reach = 6', 'steps, reach = 1'))
    helper, hand = rig.pose.bones['ForearmTwist1'], rig.pose.bones['Hand']

    def received():
        pose = evaluated(rig).pose.bones
        rest = rig.data.bones['Forearm'].matrix_local.inverted() @ rig.data.bones['ForearmTwist1'].matrix_local
        turn = (rest.inverted() @ pose['Forearm'].matrix.inverted() @ pose['ForearmTwist1'].matrix).to_quaternion()
        return math.degrees((2 * math.atan2(turn.y, turn.w) + math.pi) % math.tau - math.pi)

    def bend(degrees, twist):
        hand.rotation_quaternion = Quaternion((1, 0, 0), math.radians(degrees)) @ about_y(twist)

    driver = rig.animation_data.drivers[0].driver
    check(driver.is_simple_expression, 'The expression should not need Python')
    for degrees in (0, 45, 70):
        bend(degrees, 90)
        check(abs(received() - 90) < .1, 'The driver should read the twist alone')
    bend(0, 179)
    before = received()
    bend(0, 181)
    print('TWIST reading at 179 and 181 degrees: %.0f, %.0f' % (before, received()))
    check(before > 178 and received() < -178, 'The reading should flip past half a turn')
    helper.driver_remove('rotation_euler', 1)
    helper.rotation_euler = (0, 0, 0)
    copy = helper.constraints.new('COPY_ROTATION')
    copy.target, copy.subtarget, copy.use_x, copy.use_z = rig, 'Hand', False, False
    copy.owner_space = copy.target_space = 'LOCAL'
    row = {}
    for degrees in (0, 45, 70):
        bend(degrees, 90)
        row[degrees] = received()
    print('TWIST of 90 through Copy Rotation, wrist bent by:', {a: round(v, 1) for a, v in row.items()})
    check(abs(row[0] - 90) < .1 and abs(row[70] - 20) < 1, 'Quoted reading of Copy Rotation')


def delivery():
    rig, (skin,) = limb()
    split()
    skin.modifiers[0].use_deform_preserve_volume = True
    for frame, angle in ((1, 0), (21, 120)):
        rig.pose.bones['Hand'].rotation_quaternion = about_y(angle)
        rig.pose.bones['Hand'].keyframe_insert('rotation_quaternion', frame=frame)
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, 21
    helpers = {f'ForearmTwist{k}' for k in range(1, 7)}
    with tempfile.TemporaryDirectory() as folder:
        for sampled in (True, False):
            path = os.path.join(folder, f'{sampled}.glb')
            bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', **({} if sampled else {'export_force_sampling': False}))
            raw = Path(path).read_bytes()
            scene = json.loads(raw[20:20 + struct.unpack('<I', raw[12:16])[0]])
            moved = {scene['nodes'][c['target']['node']]['name'] for a in scene['animations'] for c in a['channels']}
            print('DELIVERY sampling', sampled, 'animated:', sorted(moved))
            check(helpers <= moved if sampled else moved == {'Hand'}, 'Unexpected set of exported channels')
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.join(folder, 'True.glb'))
    skin = next(o for o in bpy.data.objects if o.type == 'MESH' and o.find_armature())
    check(not next(m for m in skin.modifiers if m.type == 'ARMATURE').use_deform_preserve_volume, 'Preserve Volume should be lost')


def lids(down, swap=()):
    """A lid line of 21 points per eye. Every key moves it straight down by a known amount. Runs the printed code."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh = bpy.data.meshes.new('Face')
    mesh.from_pydata([(side * (1 + i * .1), i % 2 * .1, 0) for side in (1, -1) for i in range(21)], [],
                     [(i, i + 1, i + 2) for start in (0, 21) for i in range(start, start + 19)])
    face, rig = link('Face', mesh), link('Rig', bpy.data.armatures.new('Rig'))
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    rig.data.edit_bones.new('Head').tail = (0, 0, 1)
    bpy.ops.object.mode_set(mode='OBJECT')
    face.shape_key_add(name='Basis')
    for name, depth in down.items():
        for side, sign in (('Left', 1), ('Right', -1)):
            key = face.shape_key_add(name=name + side, from_mix=False)
            for point in key.data:
                if point.co.x * sign > 0:
                    point.co.z = -depth
    exec(compile(printed('blink-mix', swap=swap), 'blink-mix', 'exec'), {})
    check(all(d.driver.is_simple_expression for d in mesh.shape_keys.animation_data.drivers), 'The expressions should not need Python')

    def lid(**controls):
        for name in down:
            for side in ('Left', 'Right'):
                rig[name + side] = controls.get(name + side, 0.0)
        rig.update_tag()
        points = evaluated(face).data.vertices
        return -points[0].co.z, -points[21].co.z

    def weights():
        keys = (evaluated(face).data.shape_keys or mesh.shape_keys).key_blocks
        return sum(keys[name + 'Left'].value for name in down)

    return rig, face, lid, weights


def blink():
    down = {'blink': 10, 'joy': 9, 'wide': -3, 'half': 5, 'squint': 2}
    _, _, lid, total = lids(down)
    worst = 0
    for step in range(0, 5 ** 5, 7):    # every seventh of all mixes in quarter steps
        weights = [step // 5 ** i % 5 / 4 for i in range(5)]
        depth, other = lid(**{name + 'Left': w for name, w in zip(down, weights)})
        worst = max(worst, depth)
        check(-3.001 < depth < 10.001 and abs(other) < 1e-6, 'The lid must stay inside its range, the other eye still')
    for name in ('joy', 'wide', 'half', 'squint'):
        check(abs(lid(**{'blinkLeft': 1.0, name + 'Left': 1.0})[0] - 10) < 1e-4, 'A full blink must look the same under every expression')
        travel = [lid(**{'blinkLeft': i / 10, name + 'Left': 1.0})[0] for i in range(11)]
        check(travel == sorted(travel), 'The eye must not reopen on the way down')
    check(abs(lid(joyLeft=1.0)[0] - 9) < 1e-4, 'An expression alone keeps its full strength')
    # Half a blink over two full expressions, in the printed order and in the reverse one.
    sums = []
    for swap in ((), [("max(1, {total})", "max(1, ({total}) * (1 - z))")]):
        _, _, lid, total = lids(down, swap)
        lid(blinkLeft=.5, joyLeft=1.0, halfLeft=1.0)
        sums.append(total())
    ours, reverse = sums
    print('BLINK deepest lid %.2f of 10, plain sum %d; sum of weights %.2f, in the reverse order %.2f' % (worst, 10 + 9 + 5 + 2, ours, reverse))
    check(abs(ours - 1) < 1e-5 and abs(reverse - 1.5) < 1e-5, 'Quoted sums of the two orders')


def blink_on_other_faces():
    names = ['joy', 'wide', 'half', 'squint', 'glare', 'droop', 'narrow', 'smirk', 'sad', 'angry']
    listed = ("['joy', 'wide', 'half', 'squint']", repr(names))
    _, face, lid, total = lids({'blink': 10, **dict.fromkeys(names, 5)}, [listed])
    drivers = face.data.shape_keys.animation_data.drivers
    lid(blinkLeft=.5, **{name + 'Left': 1.0 for name in names})
    print('BLINK with %d other keys: %d drivers, sum of weights %.2f' % (len(names), len(drivers), total()))
    check(len(drivers) == 22 and abs(total() - 1) < 1e-5, 'Every listed key needs its driver')
    try:
        lids({'blink': 10, 'joy': 9})
    except AssertionError as error:
        print('BLINK on a face without some keys stops:', 'wideLeft' in str(error))
        check('wideLeft' in str(error) and not bpy.data.objects['Rig'].keys(), 'The code should name the missing key before it changes anything')
    else:
        raise RuntimeError('A missing key should stop the code')


def blink_delivery():
    row = {}
    for child in (False, True):
        rig, face, _, _ = lids({'blink': 10, 'joy': 9, 'wide': -3, 'half': 5, 'squint': 2})
        face.vertex_groups.new(name='Head').add(range(42), 1, 'REPLACE')
        face.modifiers.new('Rig', 'ARMATURE').object = rig
        face.parent = rig if child else None
        for frame, value in ((1, 0.0), (11, 1.0)):
            rig['blinkLeft'] = value
            rig.keyframe_insert('["blinkLeft"]', frame=frame)
        bpy.context.scene.frame_end = 11
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, 'face.glb')
            bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB')
            raw = path.read_bytes()
        scene = json.loads(raw[20:20 + struct.unpack('<I', raw[12:16])[0]])
        row[child] = any(c['target']['path'] == 'weights' for a in scene.get('animations', []) for c in a['channels'])
    print('DELIVERY of driven keys: modifier only %s, face as child of the rig %s' % (row[False], row[True]))
    check(row == {False: False, True: True}, 'Quoted condition for the export of driven keys')


def tape():
    names = {}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=256, radius1=.1, radius2=.1, depth=3)
    mesh = bpy.data.meshes.new('Body')
    bm.to_mesh(mesh)
    bm.free()
    link('Body', mesh)
    exec(compile(printed('tape-girth'), 'tape-girth', 'exec'), names)
    girths = names['girths']
    (round_loop, middle, ends), = girths('Body', 1.0)
    check(round(round_loop, 3) == .628 and abs(middle) < 1e-6 and ends == 0, 'Quoted girth of the test cylinder')
    # The same wall without the quarter between 0 and 90 degrees.
    corners = [(.1 * math.cos(a), .1 * math.sin(a)) for a in (math.pi / 2 + math.pi * 1.5 * i / 192 for i in range(193))]
    mesh = bpy.data.meshes.new('Open')
    mesh.from_pydata([(*c, z) for z in (0, 1) for c in corners], [], [(i, i + 1, i + 194, i + 193) for i in range(192)])
    link('Open', mesh)
    (open_loop, _, ends), = girths('Open', .5)
    print('TAPE cylinder without a quarter %.4f, open ends %d' % (open_loop, ends))
    check(round(open_loop, 3) == .613 and ends == 2, 'A hole has to be reported')
    # A notched prism whose sides share no vertices, as after an import, and a separate arm beside it.
    outline = [(0, 0), (.2, 0), (.2, .1), (.1, .05), (0, .1)]
    points, faces = [], []
    for a, b in zip(outline, outline[1:] + outline[:1]):
        faces.append(tuple(range(len(points), len(points) + 4)))
        points += [(*a, 0), (*b, 0), (*b, 1), (*a, 1)]
    for a, b in (((.5, 0), (.6, 0)), ((.6, 0), (.6, .1)), ((.6, .1), (.5, .1)), ((.5, .1), (.5, 0))):
        faces.append(tuple(range(len(points), len(points) + 4)))
        points += [(*a, 0), (*b, 0), (*b, 1), (*a, 1)]
    mesh = bpy.data.meshes.new('Split')
    mesh.from_pydata(points, [], faces)
    link('Split', mesh).location.z = 1
    found = girths('Split', 1.4)
    print('TAPE cylinder %.4f, notched prism %.4f, arm %.4f' % (round_loop, found[0][0], found[1][0]))
    check(len(found) == 2 and found[0][2] == found[1][2] == 0 and abs(found[0][0] - .6) < 1e-5 and abs(found[1][0] - .4) < 1e-5, 'The tape must cross the notch and keep the arm apart')
    return girths


def generated_body(path, girths):
    """Readings on the standard body of anime-body 0.2.0, against the measurements in its documentation."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    body, face = bpy.data.objects['body'], bpy.data.objects['face']
    helpers = [b for b in rig.pose.bones if 'twist' in rig.data.bones[b.name]]
    top = max((face.matrix_world @ v.co).z for v in face.data.vertices)
    keys = face.data.shape_keys.key_blocks
    print('BODY height %.3f, bones %d, helpers %d, movements %d, triangles %d' % (
        top, len(rig.data.bones), len(helpers), len(keys) - 1, len(body.data.polygons) + len(face.data.polygons)))
    check(not any(b.constraints for b in rig.pose.bones) and not rig.animation_data, 'The helpers arrive without constraints and drivers')
    check('_SHADE' in body.data.attributes and '_SHADE' in face.data.attributes, 'The shading attribute should arrive')

    def band(name, low, high, best):
        readings = [[g for g, x, _ in girths(name, low + (high - low) * i / 40) if abs(x) < .06 or low < .8] for i in range(41)]
        return best(max(r) for r in readings if r) * 100

    stated = {'bust': 65.9, 'waist': 49.91, 'hip': 77.58, 'thigh': 45.18, 'calf': 29.38, 'neck': 23.52}
    read = {'bust': band('body', 1.145, 1.18, max), 'waist': band('body', 1.005, 1.065, min), 'hip': band('body', .80, .86, max),
            'thigh': girths('body', .755)[0][0] * 100, 'calf': band('body', .34, .40, max), 'neck': girths('face', 1.317)[0][0] * 100}
    off = max(abs(read[k] - v) for k, v in stated.items()) * 10
    ends = [sum(e for _, _, e in girths(name, z)) for name, z in (('body', 1.17), ('body', 1.03), ('body', .83), ('body', .755), ('body', .37), ('face', 1.317))]
    print('BODY tape', {k: (round(v, 2), stated[k]) for k, v in read.items()}, 'largest difference %.2f mm, open ends' % off, ends)
    check(off < .35, 'The tape should agree with the stated girths')

    for bone in rig.pose.bones:
        bone.rotation_mode = 'QUATERNION'
    # Bone sizes read before posing. A section across the left forearm lies in a plane of constant X.
    start, end = ((rig.matrix_world @ rig.pose.bones[n].head).x for n in ('leftLowerArm', 'leftHand'))
    places = [start + (end + .01 - start) * i / 40 for i in range(4, 41)]

    def sections():
        bm = bmesh.new()
        bm.from_object(body, bpy.context.evaluated_depsgraph_get())
        bm.transform(body.matrix_world)
        areas = []
        for x in places:
            part = bm.copy()
            cut = bmesh.ops.bisect_plane(part, geom=[*part.verts, *part.edges, *part.faces], plane_co=(x, 0, 0), plane_no=(1, 0, 0))
            flat = [Vector((v.co.y, v.co.z)) for v in cut['geom_cut'] if isinstance(v, bmesh.types.BMVert)]
            loop = [flat[i] for i in geometry.convex_hull_2d(flat)]
            areas.append(abs(sum(a.x * b.y - b.x * a.y for a, b in zip(loop, loop[1:] + loop[:1]))) / 2)
            part.free()
        bm.free()
        return areas

    rest = sections()
    row = {}
    for driven in (False, True):
        if driven:
            for bone in helpers:
                side_limb, kind = re.fullmatch(r'(\w+Arm)(Twist|Swing)\d', bone.name).groups()
                bone.rotation_mode = 'XYZ'
                driver = bone.driver_add('rotation_euler', 0).driver
                driver.expression, read = f"twist * {rig.data.bones[bone.name]['twist']['weight']}", driver.variables.new()
                read.name, read.type, of = 'twist', 'TRANSFORMS', read.targets[0]
                of.id, of.transform_space = rig, 'LOCAL_SPACE'
                of.bone_target = side_limb if kind == 'Swing' else side_limb.replace('LowerArm', 'Hand')
                of.transform_type, of.rotation_mode = 'ROT_X', 'SWING_TWIST_X'
        for angle in (80, 120):
            rig.pose.bones['leftHand'].rotation_quaternion = Quaternion((1, 0, 0), math.radians(angle))
            bpy.context.view_layer.update()
            row[driven, angle] = min(a / b for a, b in zip(sections(), rest))
    print('BODY wrist section', {('driven' if d else 'as imported', a): round(v, 2) for (d, a), v in row.items()})
    check(round(row[False, 120], 2) == .32 and round(row[True, 120], 2) == .92, 'Quoted sections of the wrist')

    base = [p.co.copy() for p in keys['Basis'].data]
    moved = {n: [p.co - b for p, b in zip(keys[n].data, base)] for n in ('blinkLeft', 'joyLeft')}
    lash = max(range(len(base)), key=lambda i: moved['blinkLeft'][i].length)
    alone, both = moved['blinkLeft'][lash].length * 1000, (moved['blinkLeft'][lash] + moved['joyLeft'][lash]).length * 1000
    half = keys['halfLeft'].data[lash].co - base[lash]
    mixed = [(.5 * moved['blinkLeft'][lash] + w * (moved['joyLeft'][lash] + half)).length * 1000 for w in (.25, .5)]
    print('BODY lash travel: blink %.1f mm, blink and joy %.1f mm; half a blink over joy and half %.1f mm, in the reverse order %.1f mm' % (alone, both, *mixed))
    check(round(alone) == 33 and round(both) == 52, 'Quoted lash travel')


twist_helpers()
mirrored()
shoulder()
twist_reading()
delivery()
blink()
blink_on_other_faces()
blink_delivery()
tool = tape()
if options.body:
    generated_body(options.body.resolve(), tool)
print('BODY_CHECKS_OK', bpy.app.version_string)
