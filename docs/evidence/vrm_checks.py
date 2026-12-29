"""Checks behind `vrm-export`, `soft-vrm` and `avatar-receivers`: the printed code runs on figures whose right answer is known, and the written file is read back.

    blender --command extension install-file -r user_default -e VRM_Addon_for_Blender-Extension-4_10_8.zip
    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/vrm_checks.py

Needs the VRM add-on (MIT or GPL-3.0-or-later). Set BLENDER_USER_RESOURCES to an empty folder for both commands to leave your own Blender alone.
Without the add-on it prints VRM_CHECKS_SKIPPED. Add `-- --keep FOLDER` to keep the files for docs/evidence/vrm_receiver.mjs.
"""
import argparse
import contextlib
import io
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

import addon_utils
import bpy
from mathutils import Matrix, Quaternion, Vector

options = argparse.ArgumentParser()
options.add_argument('--references', type=Path, default=Path(__file__).resolve().parents[2] / 'skills/blender-workshop/references')
options.add_argument('--keep', type=Path)
options.add_argument('--only', action='append', help='run one check by name; repeat for more')
options = options.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
FOLDER = options.keep or Path(tempfile.mkdtemp())
FOLDER.mkdir(parents=True, exist_ok=True)
MODULE = 'bl_ext.user_default.vrm'
CHAPTER = {'vrm-export': 'game-assets', 'vrm-spring-chain': 'game-assets', 'avatar-receivers': 'game-assets', 'soft-vrm': 'character-surfaces'}
MOODS = ['angry', 'sad', 'relaxed', 'neutral', 'lookUp', 'lookDown', 'lookLeft', 'lookRight']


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
    space = {'__name__': topic}
    exec(compile(code, topic, 'exec'), space)
    return space


def export(name, locks=('braid1',), author='A. Uthor'):
    """Springs, then the export. -> glTF, bone positions, moods the code named as empty"""
    path = FOLDER / f'{name}.vrm'
    path.unlink(missing_ok=True)
    if locks:
        run('vrm-spring-chain', ("['braid1']", repr(list(locks))))
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        run('vrm-export', ("'/full/path/figure.vrm'", repr(str(path))), ("'Rig', '',", f"'Rig', {author!r},"))
    return *read(path), re.findall(r"'(\w+)'", said.getvalue().split('EMPTY')[1].split(']')[0])


def refused(words, action, *args):
    try:
        action(*args)
    except AssertionError as error:
        check(words in str(error), f'Expected {words!r}, got {error}')
    else:
        check(False, f'Not refused: {words}')


def read(path):
    data = path.read_bytes()
    gltf = json.loads(data[20:20 + struct.unpack('<I', data[12:16])[0]])
    parent = {c: i for i, n in enumerate(gltf['nodes']) for c in n.get('children', [])}

    def world(i):
        n = gltf['nodes'][i]
        q = n.get('rotation', (0, 0, 0, 1))
        own = Matrix.LocRotScale(Vector(n.get('translation', (0, 0, 0))), Quaternion((q[3], *q[:3])), Vector(n.get('scale', (1, 1, 1))))
        return world(parent[i]) @ own if i in parent else own
    bones = gltf['extensions']['VRMC_vrm']['humanoid']['humanBones']
    return gltf, {name: world(b['node']).translation for name, b in bones.items()}


def build():
    a = math.radians(40)
    def arm(side, d): return Vector((side*(.16 + math.cos(a)*d), 0, 1.42 - math.sin(a)*d))
    P = {'hips':((0,0,.95),(0,0,1.05),None),'spine':((0,0,1.05),(0,0,1.25),'hips'),'chest':((0,0,1.25),(0,0,1.46),'spine'),'neck':((0,0,1.46),(0,0,1.54),'chest'),'head':((0,0,1.54),(0,0,1.76),'neck')}
    for s,x in (('.L',1),('.R',-1)):
        P['upper_arm'+s]=(arm(x,0),arm(x,.27),'chest'); P['lower_arm'+s]=(arm(x,.27),arm(x,.52),'upper_arm'+s); P['hand'+s]=(arm(x,.52),arm(x,.68),'lower_arm'+s)
        P['upper_leg'+s]=((x*.09,0,.95),(x*.09,-.005,.5),'hips'); P['lower_leg'+s]=((x*.09,-.005,.5),(x*.09,0,.08),'upper_leg'+s); P['foot'+s]=((x*.09,0,.08),(x*.09,-.14,.02),'lower_leg'+s)
    for i in range(4): P['braid%d'%(i+1)]=((0,.1,1.66-.12*i),(0,.1,1.54-.12*i),'braid%d'%i if i else 'head')
    rig = bpy.data.objects.new('Rig', bpy.data.armatures.new('Rig')); bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for n,(h,t,p) in P.items():
        b = rig.data.edit_bones.new(n); b.head, b.tail = h, t
        if p: b.parent = rig.data.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    def mesh(name, verts, faces, weights, color):
        me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
        for bone, ids in weights.items(): ob.vertex_groups.new(name=bone).add(ids, 1, 'REPLACE')
        ob.parent = rig; ob.modifiers.new('Armature', 'ARMATURE').object = rig
        ma = bpy.data.materials.new(name); ma.use_nodes = True; next(n for n in ma.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (*color, 1); me.materials.append(ma)
        for p in me.polygons: p.use_smooth = True
        return ob
    def tubes(names, r):
        vs, fs, ws = [], [], {}
        for n in names:
            h, t = Vector(P[n][0]), Vector(P[n][1]); d = (t-h).normalized(); u = d.orthogonal().normalized(); v = d.cross(u); base = len(vs)
            for q in (h, t):
                for k in range(12): vs.append(q + (u*math.cos(k*math.pi/6)+v*math.sin(k*math.pi/6))*r)
            for k in range(12): fs.append((base+k, base+(k+1)%12, base+12+(k+1)%12, base+12+k))
            fs += [tuple(base+k for k in range(12))[::-1], tuple(base+12+k for k in range(12))]; ws[n] = list(range(base, base+24))
        return vs, fs, ws
    body = mesh('Body', *tubes([n for n in P if not n.startswith(('braid','head'))], .045), (.2,.3,.6))
    hair = mesh('Hair', *tubes(['braid%d'%i for i in (1,2,3,4)], .025), (.5,.1,.05))
    vs, fs = [], []; R, S = 24, 32
    for i in range(R+1):
        for j in range(S): f, g = math.pi*i/R, 2*math.pi*j/S; vs.append((.09*math.sin(f)*math.sin(g), -.1*math.sin(f)*math.cos(g), 1.65+.115*math.cos(f)))
    for i in range(R):
        for j in range(S): fs.append((i*S+j, (i+1)*S+j, (i+1)*S+(j+1)%S, i*S+(j+1)%S))
    face = mesh('Face', vs, fs, {'head': list(range(len(vs)))}, (.9,.7,.6))
    face.shape_key_add(name='Basis')
    def key(name, test, move):
        k = face.shape_key_add(name=name, from_mix=False); k.value = 0
        for i, v in enumerate(vs):
            if v[1] < -.02 and test(*v): k.data[i].co = Vector(v) + Vector(move)
    key('jawOpen', lambda x,y,z: z < 1.62 and abs(x) < .05, (0,0,-.03))
    for s, x0 in (('Left',1),('Right',-1)):
        key('eyeBlink'+s, lambda x,y,z: 1.66 < z < 1.69 and .015 < x*x0 < .06, (0,0,-.012)); key('mouthSmile'+s, lambda x,y,z: 1.58 < z < 1.62 and .02 < x*x0 < .05, (x0*.012,0,.012))
    key('mouthPucker', lambda x,y,z: 1.58 < z < 1.62 and abs(x) < .03, (0,-.015,0))
    return rig, body, face, hair


def fresh():
    """A new file for every figure, as for a user. The add-on remembers bones by their address in memory and forgets them only when a file is opened."""
    bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)
    addon_utils.enable(MODULE, default_set=True)    # for this process only
    return build()


def shader(obj):
    tree = obj.data.materials[0].node_tree
    return tree, next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')


def edit_bones(rig, change):
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    change(rig.data.edit_bones)
    bpy.ops.object.mode_set(mode='OBJECT')


def branch(name, parent):
    def change(bones):
        new, old = bones.new(name), bones[parent]
        new.parent, new.head, new.tail = old, old.tail, old.tail + Vector((.1, 0, 0))
    return change


def picture(obj, alpha=False, through=False):
    tree, principled = shader(obj)
    image = bpy.data.images.new('Cloth', 8, 8, alpha=True)
    image.pixels = [.8, .1, .1, .5] * 64
    image.pack()
    node = tree.nodes.new('ShaderNodeTexImage')
    node.image = image
    tree.links.new(node.outputs['Color'], principled.inputs['Base Color'])
    if alpha:
        out = node.outputs['Alpha']
        if through:
            step, turn = tree.nodes.new('ShaderNodeMath'), tree.nodes.new('ShaderNodeMath')    # the way the glTF importer writes a cutout
            step.operation, turn.operation = 'LESS_THAN', 'SUBTRACT'
            step.inputs[1].default_value, turn.inputs[0].default_value = .42, 1
            tree.links.new(out, step.inputs[0])
            tree.links.new(step.outputs[0], turn.inputs[1])
            out = turn.outputs[0]
        tree.links.new(out, principled.inputs['Alpha'])
    if not obj.data.uv_layers:
        obj.data.uv_layers.new()
    return tree, principled, node


def whole():
    """An A-pose arrives as a T-pose, keys survive a Mirror, and the last bone of the braid gets an end. A second run changes nothing."""
    rig, body, face, hair = fresh()
    face.modifiers.new('Finer', 'SUBSURF').levels = 1
    for number in (1, 2):
        gltf, at, empty = export(f'whole{number}')
        check(abs(at['leftHand'].y - at['leftUpperArm'].y) < .002 and at['leftHand'].x > .6, f'No T-pose: {at["leftHand"]}')
        check((at['head'] - Vector((0, 1.54, 0))).length < .001, f'Head at {at["head"]}')
        nodes = gltf['nodes']
        check(all('skin' in n for n in nodes if 'mesh' in n), 'A mesh lost its rig')
        faces = {n['name']: gltf['meshes'][n['mesh']]['primitives'][0] for n in nodes if 'mesh' in n}
        check(len(faces['Face'].get('targets', [])) == 6, 'Keys are missing')
        count = gltf['accessors'][faces['Face']['attributes']['POSITION']]['count']
        check(count > 2500, f'The modifier was not applied: {count}')
        check(sum('_end' in bone.name for bone in rig.data.bones) == 1, 'The braid needs one end, also after a second run')
        springs = gltf['extensions']['VRMC_springBone']['springs']
        check([[nodes[j['node']]['name'] for j in s['joints']] for s in springs] == [['braid1', 'braid2', 'braid3', 'braid4', 'braid4_end']], springs)
        preset = gltf['extensions']['VRMC_vrm']['expressions']['preset']
        check(sorted(k for k, e in preset.items() if not e.get('morphTargetBinds')) == sorted(MOODS) == sorted(empty), f'Empty moods: {empty}')
        check(preset['aa']['morphTargetBinds'][0]['weight'] == .5, 'The vowel weight changed')
        meta = gltf['extensions']['VRMC_vrm']['meta']
        check((meta['name'], meta['authors']) == (('Rig', ['A. Uthor']) if number == 1 else ('Lena', ['A. Uthor'])), f'Title or author: {meta}')
        rig.data.vrm_addon_extension.vrm1.meta.vrm_name = 'Lena'
    face.data.shape_keys.key_blocks['jawOpen'].name = 'jaw'    # the bind from the runs before points to nothing now
    empty = export('renamed')[2]
    check({'aa', *MOODS} <= set(empty) and 'blink' not in empty, f'A key was renamed: {empty}')
    print('WHOLE T-pose, 6 keys under a Subdivision, braid with end,', len(MOODS), 'of 18 presets empty, second run the same')


def springs():
    """The code is run again after the rig or the list has changed."""
    kept = lambda gltf: [[gltf['nodes'][j['node']]['name'] for j in s['joints']] for s in gltf['extensions'].get('VRMC_springBone', {}).get('springs', [])]
    rig = fresh()[0]
    export('springs')
    rig.data.vrm_addon_extension.spring_bone1.springs[0].joints[0].stiffness = 2.5    # tuned by hand
    rig.data.bones['braid1'].name = 'lock'
    gltf = export('springs', ['lock'])[0]
    check(kept(gltf) == [['lock', 'braid2', 'braid3', 'braid4', 'braid4_end']], f'After renaming a bone: {kept(gltf)}')
    check(gltf['extensions']['VRMC_springBone']['springs'][0]['joints'][0]['stiffness'] == 2.5, 'The tuned stiffness is gone')
    edit_bones(rig, branch('tip', 'braid4_end'))
    refused('incomplete spring', export, 'springs', ['lock'])
    fresh()
    check(kept(export('springless', [])[0]) == [], 'Springs without being asked')
    print('SPRINGS one per lock after renaming, tuning kept, a longer lock refused')


def guards():
    """Set-ups for which the add-on alone reports success."""
    bare = lambda: bpy.ops.export_scene.vrm(filepath=str(FOLDER / 'bare.vrm'), armature_object_name='Rig')
    def names(rig):
        for number, bone in enumerate(rig.data.bones):
            if not bone.name.startswith('braid'):
                bone.name = f'Bone.{number:03d}'
    def turned(rig):
        rig.rotation_euler.z = math.pi
    def small(rig):
        rig.scale = (.01, .01, .01)
    for name, change, words in (('names', names, 'Wrong bones'), ('turned', turned, 'look along -Y'), ('small', small, 'Head at 0.015 m')):
        rig = fresh()[0]
        change(rig)
        bpy.context.view_layer.update()
        refused(words, export, name)
        if bare() != {'FINISHED'}:
            bpy.ops.vrm.model_validate(armature_object_name='Rig')    # prints its reasons
            check(False, f'{name}: the add-on refuses this itself now, shorten the section')
        at = read(FOLDER / 'bare.vrm')[1]
        wrong = {'names': at['head'].y < at['leftUpperArm'].y, 'turned': at['leftUpperArm'].x * at['leftHand'].x < 0, 'small': at['head'].y < .02}
        check(wrong[name], f'{name}: exported correctly without the check, {at}')
    edit_bones(fresh()[0], lambda bones: bones.remove(bones['foot.L']))
    refused('Not exported', export, 'footless')
    edit_bones(fresh()[0], branch('fork', 'braid2'))
    refused('braid1 branches', export, 'forked')
    fresh()
    bpy.ops.mesh.primitive_cube_add()
    refused("Rig: ['Cube']", export, 'cube')
    hair = fresh()[3]
    hair.modifiers.clear()
    refused("Rig: ['Hair']", export, 'loose')
    fresh()
    refused('AUTHOR', export, 'nobody', ['braid1'], '')
    fresh()[0].data.vrm_addon_extension.spec_version = '0.0'
    refused('VRM 0.x', export, 'old', [])
    refused('VRM 0.x', run, 'vrm-spring-chain')
    refused('VRM 0.x', run, 'avatar-receivers')
    fresh()
    bpy.ops.curve.primitive_bezier_circle_add()
    refused("Rig: ['B", export, 'curve')
    hair = fresh()[3]
    hair.hide_select = True                              # the add-on leaves it out
    refused("Rig: ['Hair']", export, 'locked')
    fresh()[0].hide_select = True                        # the add-on writes every mesh without its bones
    refused('selectable', export, 'locked_rig', [])
    fresh()
    group = bpy.data.collections.new('Props')
    group.objects.link(bpy.data.objects.new('Stone', bpy.data.meshes.new('Stone')))
    copy = bpy.data.objects.new('Copy', None)
    copy.instance_type, copy.instance_collection = 'COLLECTION', group
    bpy.context.scene.collection.objects.link(copy)
    refused("Rig: ['Copy']", export, 'instance')
    rig = fresh()[0]
    bpy.ops.mesh.primitive_cube_add(size=.1)
    hat = bpy.context.object
    hat.name, hat.parent, hat.parent_type, hat.parent_bone = 'Hat', rig, 'BONE', 'head'
    check('Hat' in [n['name'] for n in export('hat')[0]['nodes']], 'A prop on a bone was left out')
    rig = fresh()[0]
    rig.location.z = -1
    bpy.context.view_layer.update()
    refused('on the floor', export, 'sunk')
    print('GUARDS fourteen wrong set-ups refused, three of them checked against the add-on alone, a prop on a bone kept')


def toon():
    """White shadows, doubled color and lost transparency of a plain switch, and the three of them after the printed code."""
    def scene():
        rig, body, face, hair = fresh()
        picture(body)
        picture(hair, alpha=True, through=True)
        picture(face, alpha=True)
        return body, face, hair
    kept = lambda gltf: {m['name']: (m['extensions']['VRMC_materials_mtoon'], m.get('alphaMode', 'OPAQUE'), m['pbrMetallicRoughness']) for m in gltf['materials']}
    for obj in scene():
        obj.data.materials[0].vrm_addon_extension.mtoon1.enabled = True
    plain = kept(export('switched')[0])
    check(all(m[0].get('shadeColorFactor', [1, 1, 1]) == [1, 1, 1] and m[1] == 'OPAQUE' for m in plain.values()), f'The add-on converts better now: {plain}')
    scene()
    for number in (1, 2):
        run('soft-vrm')
    done = kept(export('toon')[0])
    check({n: m[1] for n, m in done.items()} == {'Body': 'OPAQUE', 'Face': 'BLEND', 'Hair': 'MASK'}, f'Transparency: {done}')
    cut = next(m.vrm_addon_extension.mtoon1.alpha_cutoff for m in bpy.data.materials if m.name == 'Hair')
    check(abs(cut - .42) < .001, f'The threshold of the cutout became {cut}')
    for name, (own, _, base) in done.items():
        check(own['shadeMultiplyTexture']['index'] == base['baseColorTexture']['index'], f'{name}: the shadow has another image')
        check(base.get('baseColorFactor', [1, 1, 1, 1]) == [1, 1, 1, 1], f'{name}: color applied twice')
        check(all(abs(a - b) < 1e-3 for a, b in zip(own['shadeColorFactor'], (.72, .6, .68))), f'{name}: {own}')
    fresh()
    run('soft-vrm')
    skin = kept(export('flat')[0])['Face']
    check(all(abs(a - b) < 1e-3 for a, b in zip(skin[0]['shadeColorFactor'], (.648, .42, .408))), f'Shadow of a plain color: {skin}')
    hair = fresh()[3]
    hair.parent = None                                   # bound by its modifier only
    run('soft-vrm')
    check(hair.data.materials[0].vrm_addon_extension.mtoon1.enabled, 'A mesh that is not a child of the rig was left out')

    def refuse(words, change):
        tree, principled, node = picture(fresh()[1])
        change(tree, principled, node)
        refused(words, run, 'soft-vrm')

    def twice(name, tiled=False):
        """The FBX importer loads one file twice, for the color and for the alpha."""
        def change(tree, principled, node):
            second = tree.nodes.new('ShaderNodeTexImage')
            second.image = node.image.copy()
            node.image.filepath, second.image.filepath = '//cloth.png', name
            tree.links.new(second.outputs['Alpha'], principled.inputs['Alpha'])
            if tiled:
                tree.links.new(tree.nodes.new('ShaderNodeMapping').outputs[0], second.inputs['Vector'])
        return change
    body = fresh()[1]
    twice('//cloth.png')(*picture(body))
    run('soft-vrm')
    check(body.data.materials[0].vrm_addon_extension.mtoon1.alpha_mode == 'BLEND', 'The same file in a second node was not taken as its alpha')

    def other_mask(tree, principled, node):
        mask = tree.nodes.new('ShaderNodeTexImage')
        mask.image = node.image.copy()
        tree.links.new(mask.outputs['Alpha'], principled.inputs['Alpha'])

    def tiled(tree, principled, node):
        tree.links.new(tree.nodes.new('ShaderNodeMapping').outputs[0], node.inputs['Vector'])

    def faded(tree, principled, node):
        step = tree.nodes.new('ShaderNodeMath')
        step.operation = 'MULTIPLY'
        tree.links.new(node.outputs['Alpha'], step.inputs[0])
        tree.links.new(step.outputs[0], principled.inputs['Alpha'])
    refuse('bake the color', lambda t, p, n: t.links.new(t.nodes.new('ShaderNodeTexNoise').outputs[1], p.inputs['Base Color']))
    refuse('no tiling', tiled)
    refuse('no UV Map node', lambda t, p, n: t.links.new(t.nodes.new('ShaderNodeUVMap').outputs[0], n.inputs['Vector']))
    refuse('one threshold', lambda t, p, n: setattr(p.inputs['Alpha'], 'default_value', .4))
    refuse('take transparency', other_mask)
    refuse('take transparency', twice('//mask.png'))
    refuse('take transparency', twice('//cloth.png', tiled=True))
    refuse('take transparency', faded)

    def threshold(muted=False, turned=False, driven=False):
        def change(tree, principled, node):
            step = tree.nodes.new('ShaderNodeMath')
            step.operation, step.mute = 'GREATER_THAN', muted
            step.inputs[0].default_value = step.inputs[1].default_value = .2
            tree.links.new(node.outputs['Alpha'], step.inputs[turned])
            if driven:
                tree.links.new(tree.nodes.new('ShaderNodeValue').outputs[0], step.inputs[1])
            tree.links.new(step.outputs[0], principled.inputs['Alpha'])
        return change
    refuse('take transparency', threshold(muted=True))
    refuse('take transparency', threshold(driven=True))
    refuse('one threshold', threshold(turned=True))
    refuse('no Principled BSDF at the output', lambda t, p, n: t.links.new(t.nodes.new('ShaderNodeEmission').outputs[0], t.get_output_node('ALL').inputs['Surface']))
    print('TOON shadows tinted, BLEND and MASK with its threshold kept, twelve materials refused')


def tracking():
    """All 52 expressions stay for VMagicMirror, own ones too; those without effect are named."""
    rig, body, face, hair = fresh()
    custom = rig.data.vrm_addon_extension.vrm1.expressions.custom
    blush = custom.add()
    blush.custom_name = 'blush'
    blush.material_color_binds.add().material = face.data.materials[0]
    run('avatar-receivers')
    gltf, _, named = export('tracking')
    works = {'eyeBlinkLeft', 'eyeBlinkRight', 'jawOpen', 'mouthPucker', 'mouthSmileLeft', 'mouthSmileRight'}
    check(len(named) == 46 + len(MOODS) and not works.intersection(named) and 'blush' not in named, f'Named as empty: {named}')
    names = set(gltf['extensions']['VRMC_vrm']['expressions']['custom'])
    check(len(names) == 53 and works | {'blush', 'tongueOut'} <= names, f'{len(names)} expressions: {sorted(names)}')
    print('TRACKING 46 of 52 expressions named as empty, all exported, own one kept')


if any(m.__name__ == MODULE for m in addon_utils.modules()):
    for step in (whole, springs, guards, toon, tracking):
        if not options.only or step.__name__ in options.only:
            step()
    print('VRM_CHECKS_OK', bpy.app.version_string)
else:
    print('VRM_CHECKS_SKIPPED: the VRM add-on is not installed')
