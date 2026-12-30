"""Generated, scanned and outside models: lookup and the intake check through the public CLI. Expected values are known by construction."""
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL = Path(os.environ.get('WORKSHOP_SKILL_DIR') or REPO / 'skills/blender-workshop')
BLENDER = shutil.which('blender')
QUESTIONS = json.loads((REPO / 'docs/evidence/lookup-questions.json').read_text(encoding='utf-8'))
answers = runpy.run_path(str(REPO / 'tools/replay_lookup.py'))['answers']


def cli(*args):
    return subprocess.run([sys.executable, '-B', 'scripts/workshop.py', *map(str, args)], cwd=SKILL,
                          capture_output=True, text=True, timeout=180)


def blender(script, *args):
    env = runpy.run_path(str(SKILL / 'scripts/workshop.py'))['blender_env']('blender')
    source = ['--python', str(script)] if isinstance(script, Path) else ['--python-expr', script]
    return subprocess.run(['blender', '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '3',
                           *source, '--', *map(str, args)], env=env, capture_output=True, text=True, timeout=600)


SCENES = r'''
import bpy, bmesh, math, sys
from mathutils import Matrix, Vector
out = sys.argv[sys.argv.index('--') + 1]
move, grow = Matrix.Translation, lambda *s: Matrix.Diagonal((*s, 1))


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def ball(bm, segments, rings, radius, matrix=Matrix()):
    return bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=radius, matrix=matrix)['verts']


def add(name, bm, matrix=Matrix()):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.matrix_world = matrix
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


def unwrap(obj):
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(island_margin=.01)
    bpy.ops.object.mode_set(mode='OBJECT')


def save(name):
    bpy.ops.wm.save_as_mainfile(filepath=out + '/' + name + '.blend')


def glb(name):
    bpy.ops.export_scene.gltf(filepath=out + '/' + name + '.glb', export_format='GLB')


# A body with a crumb beside it, a second shell inside it and a texture whose transparency is switched off.
def figure(name, extras, alpha):
    fresh()
    bm = bmesh.new()
    ball(bm, 48, 24, .4, grow(1, 1, 1.2))
    if extras:
        ball(bm, 12, 6, .02, move((.45, 0, .3)))
        ball(bm, 24, 12, .3)
    obj = add('Figure', bm)
    unwrap(obj)
    material = bpy.data.materials.new('Skin')
    material.use_nodes = True
    nodes = material.node_tree.nodes
    image = bpy.data.images.new('Paint', 64, 64, alpha=True)
    image.pixels = [v for i in range(4096) for v in (.7, .5, .3, alpha if i % 64 < 16 else 1)]
    image.pack()
    texture = nodes.new('ShaderNodeTexImage')
    texture.image = image
    shader = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    material.node_tree.links.new(texture.outputs['Color'], shader.inputs['Base Color'])
    obj.data.materials.append(material)
    save(name)
    glb(name)
    bpy.ops.wm.obj_export(filepath=out + '/' + name + '.obj', export_materials=False)


figure('faulty', True, .2)
figure('clean', False, 1)


# An arm on three bones with a sleeve and a button that automatic weights skip.
def arm(name, extras):
    fresh()
    bm = bmesh.new()
    def tube(radius, start, stop, rows, caps):
        rings = [[bm.verts.new((radius * math.cos(math.tau * i / 16), radius * math.sin(math.tau * i / 16), start + (stop - start) * k / rows))
                  for i in range(16)] for k in range(rows + 1)]
        for a, b in zip(rings, rings[1:]):
            for i in range(16):
                bm.faces.new((a[i], a[(i + 1) % 16], b[(i + 1) % 16], b[i]))
        if caps:
            bm.faces.new(rings[0][::-1])
            bm.faces.new(rings[-1])
    tube(.12, 0, 1.8, 30, True)
    if extras:
        tube(.14, .3, 1.5, 10, False)
        bmesh.ops.create_cube(bm, size=.03, matrix=move((.165, 0, .9)))
    obj = add('Arm', bm)
    unwrap(obj)
    rig = bpy.data.objects.new('Rig', bpy.data.armatures.new('Rig'))
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for k in range(3):
        bone = rig.data.edit_bones.new('bone%d' % k)
        bone.head, bone.tail = (0, 0, .6 * k), (0, 0, .6 * (k + 1))
    bpy.ops.object.mode_set(mode='OBJECT')
    obj.select_set(True)
    rig.select_set(True)
    print('PARENT', bpy.ops.object.parent_set(type='ARMATURE_AUTO'))
    save(name)
    glb(name)


arm('skipped', True)
arm('followed', False)

# One object per fault, plus two that must stay quiet.
fresh()
def painted():
    bm = bmesh.new()
    bm.loops.layers.uv.new('UVMap')
    return bm
def cube(name, x, matrix=Matrix(), flip=False, size=1):
    bm = painted()
    bmesh.ops.create_cube(bm, size=size, calc_uvs=True)
    if flip:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return add(name, bm, move((x, 0, 0)) @ matrix)
cube('Good', 0)
cube('Mirrored', 2, grow(-1, 1, 1))
cube('Tiny', 4000, size=.002)
cube('InsideOut', 4, flip=True)
bm = painted()
bmesh.ops.create_grid(bm, x_segments=4, y_segments=4, size=.5, calc_uvs=True)
add('Sheet', bm, move((6, 0, 0)))
bm = painted()
bmesh.ops.create_cube(bm, size=1, calc_uvs=True)
bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])
add('Doubled', bm, move((8, 0, 0)))
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1)
bm.verts.new((0, 0, 3))
a, b, c = (bm.verts.new((x, 0, 2)) for x in (0, .5, 1))
bm.faces.new((a, b, c))
add('Rubbish', bm, move((10, 0, 0)))
bm = painted()
bmesh.ops.create_grid(bm, x_segments=4, y_segments=4, size=.5, calc_uvs=True)
torn = add('Torn', bm, move((12, 0, 0)))
torn.data.vertices[0].co.x = math.nan                  # a corner of the grid: two of its 32 triangles
cube('Collapsed', 14, grow(0, 0, 0))
save('faults')

# One closed body with two holes away from its middle, and a rig that forgets one end of it.
fresh()
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=2)
bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=7, use_grid_fill=True)
for middle, reach in (((1, .5, .5), .3), ((-.375, -1, .125), .1)):
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.calc_center_median() - Vector(middle)).length < reach], context='FACES')
obj = add('Crate', bm, move((0, 0, 3)))
rig = bpy.data.objects.new('Rig', bpy.data.armatures.new('Rig'))
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
rig.data.edit_bones.new('spine').tail = (0, 0, 1)
bpy.ops.object.mode_set(mode='OBJECT')
obj.vertex_groups.new(name='spine').add([v.index for v in obj.data.vertices if v.co.z < .9], 1, 'REPLACE')
obj.modifiers.new('Armature', 'ARMATURE').object = rig
save('holes')

# Things that are easily overlooked or mistaken for each other.
fresh()
def cubes(name, x, *places):
    bm = painted()
    for size, place in places:
        bmesh.ops.create_cube(bm, size=size, matrix=move(place), calc_uvs=True)
    return add(name, bm, move((x, 0, 0)))
cubes('Touching', 0, (2, (0, 0, 0)), (.125, (1.0625, 1.0625, 1.0625)))        # one common corner, no common edge
cubes('Nested', 5, (2, (0, 0, 0)), (.5, (0, 0, 0)), (2, (4, 0, 0)), (.5, (4, 0, 0)))
leaves = cube('Leaves\n  CHECK forged', 15)
for k in range(3):                                      # no face uses the third material
    material = bpy.data.materials.new('Leaf%d' % k)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    texture = nodes.new('ShaderNodeTexImage')
    texture.image = bpy.data.images.new('Leaf%d' % k, 4, 4, alpha=True)
    texture.image.pixels = [.2, .5, .1, .3] * 16
    texture.image.pack()
    material.node_tree.links.new(texture.outputs['Color'], next(n for n in nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'])
    leaves.data.materials.append(material)
leaves.data.polygons[0].material_index = 1
def shelve(obj, name):
    shelf = bpy.data.collections.new(name)
    shelf.objects.link(obj)
    bpy.context.scene.collection.objects.unlink(obj)
    return shelf
bpy.context.scene.collection.children.link(shelve(cube('Ordinary', 20), 'glTF_not_exported'))   # the importer's name, used by a person
library = shelve(cube('Library', 0), 'Shelf')
for k in range(2):
    holder = bpy.data.objects.new('Holder', None)
    holder.instance_type, holder.instance_collection, holder.location = 'COLLECTION', library, (5 + k, 6, 7)
    bpy.context.scene.collection.objects.link(holder)
bound = cube('Bound', 25)
bound.vertex_groups.new(name='neutral_bone').add(range(8), 1, 'REPLACE')
rig = bpy.data.objects.new('Rig', bpy.data.armatures.new('Rig'))
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
rig.data.edit_bones.new('neutral_bone').tail = (0, 0, 1)
bpy.ops.object.mode_set(mode='OBJECT')
bound.modifiers.new('Armature', 'ARMATURE').object = rig
shape = cube('Bone shape', 30)
rig.pose.bones[0].custom_shape = shape
shape.hide_set(True)
save('lookalikes')

# Meshes that are hidden, repeated, in another scene, or shown although a bone uses them. All are 0.2 m wide.
fresh()
scene = bpy.context.scene
def small(name, x):
    obj = cube(name, x)
    obj.scale = (.2,) * 3
    return obj
def repeat(shelf, *places):
    for place in places:
        holder = bpy.data.objects.new('Holder', None)
        holder.instance_type, holder.instance_collection, holder.location.z = 'COLLECTION', shelf, place
        scene.collection.objects.link(holder)
small('Monitor off', 1).hide_viewport = True
small('Eye off', 2).hide_set(True)
excluded = shelve(small('Excluded', 3), 'Backup')
scene.collection.children.link(excluded)
bpy.context.view_layer.layer_collection.children['Backup'].exclude = True
moving = small('Moving', 0)
for frame, x in ((1, 0), (21, 8)):
    moving.location.x = x
    moving.keyframe_insert('location', frame=frame)
scene.frame_set(11)
moving.hide_viewport = True
stone = small('Stone', 5)                               # stands in the scene and is repeated
shelf = bpy.data.collections.new('Stones')
shelf.objects.link(stone)
repeat(shelf, 10, 20, 30)
template = small('Template', 6)                         # hidden, only its copies are seen
shelf = bpy.data.collections.new('Templates')
shelf.objects.link(template)
repeat(shelf, 40, 50)
template.hide_set(True)
rig = bpy.data.objects.new('Rig', bpy.data.armatures.new('Rig'))
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
for k in range(2):
    rig.data.edit_bones.new('Bone').tail = (0, 0, 1)
bpy.ops.object.mode_set(mode='OBJECT')
rig.pose.bones[0].custom_shape, rig.pose.bones[1].custom_shape = small('Handle', 7), small('Widget', 8)
bpy.data.objects['Widget'].hide_set(True)
other = small('Other scene', 9)
bpy.data.scenes.new('Other').collection.objects.link(other)
scene.collection.objects.unlink(other)
save('places')

fresh()
bpy.ops.import_scene.gltf(filepath=sys.argv[-1] + '/skipped.glb')
save('skipped again')

# Two faces of a ball face inwards. Cloth with a lining is closed and in order.
fresh()
bm = bmesh.new()
ball(bm, 24, 12, 1)
for spot in (Vector((1, .1, .1)), Vector((-.1, 1, -.4))):    # not by number: Blender orders the faces anew in each run
    min(bm.faces, key=lambda f: (f.calc_center_median() - spot).length).normal_flip()
turned = add('Turned', bm)
turned.data.uv_layers.new()
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=6, y_segments=6, size=.5, matrix=move((3, 0, 0)))
bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.02)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
add('Lined', bm)
glb('turned')
for name, merge in (('recalculated', False), ('merged first', True)):
    fresh()
    bpy.ops.import_scene.gltf(filepath=out + '/turned.glb')
    bpy.context.view_layer.objects.active = bpy.data.objects['Turned']
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    if merge:
        bpy.ops.mesh.remove_doubles(threshold=1e-6)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    save(name)
'''


TOPICS = (
    ('mesh-intake', 'Generiertes Modell prüfen', 'decimate opens the seams'),
    ('mesh-rebuild', 'Finger verschmelzen beim Remesh', 'remesh loses the UVs'),
    ('ai-3d-models', 'KI 3D Modell aus einem Bild', 'image to 3D model'),
    ('photo-scan', 'Fotogrammetrie', 'scan an object with photos'),
    ('generated-textures', 'Schatten aus der Textur entfernen', 'the photo texture already has shadows'),
    ('texture-real-size', 'reale Texturgröße', 'this brick texture is far too big'),
    ('skipped-weights', 'Vertices ohne Gewichte', 'automatic weights failed'),
    ('room-walk', 'Die Möbel blockieren die Tür', 'furniture placement'),
    ('splat-scene', 'Die Splats werfen keinen, also gar kein Schatten', 'gaussian splat'),
    ('real-terrain', 'echtes Gelände', 'digital elevation model'),
    ('panorama-world', 'Der Boden rutscht unter dem HDRI', 'HDRI ground slides'),
    ('stable-seeds', 'Das Skript ist jedes Mal anders', 'the script is different every run'),
    ('solved-camera', 'Kamera steht nach dem Import in falsche Richtung', 'COLMAP'),
    ('live-blender', 'Blender fernsteuern', 'Blender MCP'),
    ('mirror-focus', 'Fokus im Spiegel', 'the reflection is out of focus'),
    ('web-viewer', 'GLB zu hell im Browser', 'three.js'),
)

HINTS = (('ai-3d-models', '3D Modell aus einem Bild'), ('generated-textures', 'light baked into the texture'),
         ('texture-real-size', 'Die Ziegel sind viel zu groß'), ('real-terrain', 'Die Berge sind zu flach'), ('solved-camera', 'Kameramatrix'),
         ('live-blender', 'MCP server'), ('room-walk', 'Möbel platzieren'), ('stable-seeds', 'reproducible script'), ('skipped-weights', 'neutral bone'))


class LookupTest(unittest.TestCase):
    def test_each_topic_answers_in_both_languages(self):
        for topic, *queries in TOPICS:
            for query in queries:
                with self.subTest(query=query):
                    run = cli('find', '--', query)
                    self.assertTrue(run.stdout.startswith(f'Section: {topic} |'), run.stdout[:120] + run.stderr)
                    for label in ('**Action:**', '**Pass:**', '**If it fails:**'):
                        self.assertEqual(run.stdout.count(label), 1)
                    self.assertLess(len(run.stdout), 3100)

    def test_wording_that_needs_context_leads_to_the_topic(self):
        # Berge can also look flat through a long lens. Such phrases do not open the section, but it is the first suggestion.
        for (topic, query), (opened, near) in zip(HINTS, answers(SKILL, [query for _, query in HINTS])):
            with self.subTest(query=query):
                self.assertEqual((opened, near[:1]), (None, [topic]))

    def test_questions_on_other_subjects_do_not_open_these_topics(self):
        topics = {topic for topic, *_ in TOPICS}
        rows = [row for name, group in QUESTIONS.items() if name not in ('about', 'aimed_3_2') for row in group]
        self.assertGreater(len(rows), 500)
        for row, (opened, _) in zip(rows, answers(SKILL, [row['q'] for row in rows])):
            with self.subTest(question=row['q']):
                self.assertNotIn(opened, topics - set(row['accept']))

    def test_listed_phrases_stay_narrow(self):
        # A reviewer wrote these against the listed phrases, such as Meshroom in the text of a logo. Some still open a section.
        rows = QUESTIONS['aimed_3_2']
        wrong = [(row['q'], opened) for row, (opened, _) in zip(rows, answers(SKILL, [row['q'] for row in rows]))
                 if opened and opened not in row['accept']]
        self.assertLessEqual(len(wrong), 13, wrong)


@unittest.skipUnless(BLENDER, 'Blender not installed')
class IntakeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.home.name)
        run = blender(SCENES, cls.dir)
        if run.returncode or run.stdout.count("PARENT {'FINISHED'}") != 2:
            raise AssertionError(run.stdout[-1500:] + run.stderr[-1500:])

    @classmethod
    def tearDownClass(cls):
        cls.home.cleanup()

    def intake(self, name, *args):
        run = cli('intake', self.dir / name, '--json', *args)
        self.assertIn(run.returncode, (0, 1), run.stderr)
        rows = {row['object']: row for row in json.loads(run.stdout)['objects']}
        self.assertEqual(run.returncode, int(any(row['checks'] for row in rows.values())))
        return rows

    def test_generated_model_reports_crumb_inner_shell_and_hidden_alpha(self):
        triangles = 48 * 2 * 23 + 12 * 2 * 5 + 24 * 2 * 11
        for name in ('faulty.blend', 'faulty.glb'):
            with self.subTest(file=name):
                row, = self.intake(name).values()
                self.assertEqual((row['triangles'], len(row['parts'])), (triangles, 3))
                self.assertEqual([p['inside'] for p in row['parts']], [False, True, False])
                crumb = row['parts'][2]
                self.assertLess(crumb['share'], .005)
                for value, expected in zip(crumb['centre'], (.45, 0, .3)):
                    self.assertAlmostEqual(value, expected, places=4)
                self.assertEqual([round(one['share'], 2) for one in row['hidden_alpha']], [.25])
                self.assertEqual(sum(p['open_edges'] + p['crowded_edges'] for p in row['parts']), 0)
                self.assertEqual([round(v, 2) for v in row['size']], [.87, .8, .96])
                self.assertEqual(len(row['checks']), 3)

    def test_seam_copies_are_counted_and_never_called_holes(self):
        welded = 48 * 23 + 2
        self.assertEqual(self.intake('clean.blend')['Figure']['copies'], 0)
        row = self.intake('clean.glb')['Figure']
        self.assertGreater(row['copies'], 0)
        self.assertEqual(row['vertices'] - row['copies'], welded)
        self.assertEqual((len(row['parts']), row['checks']), (1, []))
        self.assertIn(f"{row['copies']} repeat a position", cli('intake', self.dir / 'clean.glb').stdout)

    def test_obj_is_read_like_the_other_formats(self):
        row, = self.intake('faulty.obj').values()
        self.assertEqual((len(row['parts']), sum(p['inside'] for p in row['parts'])), (3, 1))

    def test_parts_without_weights_are_found_in_the_scene_and_after_export(self):
        skipped = 16 * 11 + 8
        row = self.intake('skipped.blend')['Arm']
        self.assertEqual(row['unweighted'], skipped)
        self.assertEqual([p['unweighted'] for p in row['parts']], [0, 16 * 11, 8])
        for name in ('skipped.glb', 'skipped again.blend'):     # the exporter ties them to neutral_bone
            with self.subTest(file=name):
                row = self.intake(name)['Arm']
                self.assertEqual([p['unweighted'] for p in row['parts']], [0, 16 * 11, 8])
                self.assertTrue(any('follow no bone or only neutral_bone' in note for note in row['checks']))
        for name in ('followed.blend', 'followed.glb'):
            with self.subTest(file=name):
                rows = self.intake(name)
                self.assertEqual(list(rows), ['Arm'])   # not the importer's bone shape
                self.assertEqual((rows['Arm']['unweighted'], rows['Arm']['checks']), (0, []))

    def test_each_fault_is_named_on_its_own_object(self):
        rows = self.intake('faults.blend')
        for name in ('Good', 'Mirrored', 'Tiny'):       # a negative scale or a far, tiny part is no fault
            self.assertEqual(rows[name]['checks'], [], name)
        expected = dict(InsideOut='facing inwards', Sheet='16 open edges in 1 rim', Doubled='three or more faces meet',
                        Collapsed='12 triangles without area')
        for name, words in expected.items():
            self.assertEqual(len(rows[name]['checks']), 1, rows[name]['checks'])
            self.assertIn(words, rows[name]['checks'][0])
        self.assertEqual(rows['Rubbish']['checks'], ['1 triangle without area', '1 vertex position without a face'])
        torn = rows['Torn']
        self.assertEqual((torn['broken'], torn['triangles'], [round(v, 4) for v in torn['size']]), (1, 32, [1, 1, 0]))
        self.assertIn('1 vertex position not a number: automatic weights fail for the whole mesh', torn['checks'])
        self.assertEqual({name: row['uv_layers'] for name, row in rows.items() if not row['uv_layers']}, {'Rubbish': 0})

    def test_faults_in_one_large_part_are_located_where_they_are(self):
        row = self.intake('holes.blend')['Crate']
        self.assertEqual(len(row['parts']), 1)
        self.assertEqual([spot['edges'] for spot in row['borders']], [8, 4])
        for spot, middle in zip(row['borders'], ((1, .5, 3.5), (-.375, -1, 3.125))):
            for value, expected in zip(spot['centre'], middle):
                self.assertAlmostEqual(value, expected, places=4)
        spot, = row['stray']                         # the top face, not the middle of the crate
        self.assertEqual(spot['vertices'], 81)
        for value, expected in zip(spot['centre'], (0, 0, 4)):
            self.assertAlmostEqual(value, expected, places=4)
        self.assertIn('81 of ', next(note for note in row['checks'] if 'follow no bone' in note))

    def test_flipped_faces_are_found_and_need_a_merge_before_the_repair(self):
        rows = self.intake('turned.glb')
        self.assertEqual((rows['Lined']['flips'], rows['Lined']['checks']), ([], []))
        self.assertEqual([p['edges'] for p in rows['Turned']['flips']], [4, 4])
        self.assertIn('8 edges between faces that point opposite ways', rows['Turned']['checks'][0])
        flipped = {name: sum(p['edges'] for p in self.intake(name + '.blend')['Turned']['flips']) for name in ('recalculated', 'merged first')}
        self.assertEqual(flipped, {'recalculated': 52, 'merged first': 0})       # the numbers in the text of mesh-intake

    def test_lookalikes_are_told_apart(self):
        rows = self.intake('lookalikes.blend')
        leaves = 'Leaves\n  CHECK forged'
        self.assertEqual(set(rows), {'Touching', 'Nested', leaves, 'Ordinary', 'Library', 'Bound'}, 'all but the bone shape')
        self.assertEqual([p['triangles'] for p in rows['Touching']['parts']], [12, 12])
        self.assertIn('1 part below 0.5% of the area', rows['Touching']['checks'][0])
        self.assertEqual([p['inside'] for p in rows['Nested']['parts']], [False, False, True, True])
        self.assertEqual([one['image'] for one in rows[leaves]['hidden_alpha']], ['Leaf0', 'Leaf1'])
        self.assertEqual((rows['Library']['instances'], rows['Library']['lowest'], rows['Ordinary']['instances']), (2, 6.5, 0))
        self.assertEqual((rows['Bound']['unweighted'], rows['Bound']['checks']), (0, []))
        text = cli('intake', self.dir / 'lookalikes.blend').stdout
        self.assertIn('Leaves\\n  CHECK forged: 12 triangles', text, 'a name cannot add a line to the report')
        self.assertIn('Library (shown by 2 instances', cli('intake', self.dir / 'lookalikes.blend', '--mesh', 'Library').stdout)

    def test_hidden_and_repeated_meshes_are_measured_where_they_are(self):
        run = cli('intake', self.dir / 'places.blend', '--json')
        report = json.loads(run.stdout)
        self.assertEqual(run.returncode, 0, run.stderr)
        rows = {row['object']: row for row in report['objects']}
        middle = lambda name: [round(v, 3) for v in rows[name]['parts'][0]['centre']]
        self.assertEqual({name: middle(name)[0] for name in rows}, {'Monitor off': 1, 'Eye off': 2, 'Excluded': 3, 'Moving': 4,
                                                                    'Stone': 5, 'Template': 6, 'Handle': 7})
        self.assertEqual({round(v, 3) for row in rows.values() for v in row['size']}, {.2})
        self.assertEqual([(row['object'], row['instances']) for row in rows.values() if row['visible'] or row['instances']],
                         [('Handle', 0), ('Stone', 3), ('Template', 2)])
        self.assertEqual((middle('Stone')[2], middle('Template')[2]), (0, 40))
        self.assertEqual(sorted(report['left_out']), ['Other scene', 'Widget'])
        self.assertIn("Left out (in another scene, in none, or only a bone's shape): Other scene, Widget. Name one with --mesh.",
                      cli('intake', self.dir / 'places.blend').stdout)
        for name, place, words in (('Other scene', 9, '(not visible in this scene)'), ('Widget', 8, '(not visible in this scene)'),
                                   ('Stone', 5, '(and 3 instances)'), ('Template', 6, '(shown by 2 instances, positions of the first)')):
            with self.subTest(mesh=name):
                row = self.intake('places.blend', '--mesh', name)[name]
                self.assertAlmostEqual(row['parts'][0]['centre'][0], place, places=4)
                self.assertTrue(cli('intake', self.dir / 'places.blend', '--mesh', name).stdout.startswith(f'{name} {words}: '))

    def test_text_is_short_and_names_only_what_needs_a_look(self):
        run = cli('intake', self.dir / 'faults.blend')
        self.assertEqual(run.returncode, 1)
        self.assertIn('9 meshes', run.stdout)
        self.assertIn('6 with a CHECK', run.stdout)
        self.assertNotIn('Good:', run.stdout)
        self.assertLess(len(run.stdout), 1500)
        run = cli('intake', self.dir / 'faults.blend', '--mesh', 'Good')
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertTrue(run.stdout.startswith('Good: 12 triangles, 1 part, 1 x 1 x 1 m, lowest point -0.5\n  8 vertices\n'), run.stdout)
        self.assertIn('  12 vertices, no UV map\n', cli('intake', self.dir / 'faults.blend', '--mesh', 'Rubbish').stdout)

    def test_bad_input_is_refused_and_nothing_is_written(self):
        before = {p.name: p.read_bytes() for p in self.dir.iterdir()}
        (self.dir / 'notes.txt').write_text('no model')
        for args, words in (((self.dir / 'notes.txt',), 'Expected a local'), ((self.dir / 'missing.glb',), 'missing.glb'),
                            ((self.dir / 'faults.blend', '--mesh', 'Nobody'), 'No mesh object named Nobody')):
            with self.subTest(args=args):
                run = cli('intake', *args)
                self.assertEqual(run.returncode, 2)
                self.assertIn(words, run.stderr)
                self.assertEqual(run.stdout, '')
        (self.dir / 'notes.txt').unlink()
        self.assertEqual({p.name: p.read_bytes() for p in self.dir.iterdir()}, before)


@unittest.skipUnless(BLENDER, 'Blender not installed')
class EvidenceTest(unittest.TestCase):
    def test_numbers_quoted_in_the_sections_reproduce(self):
        run = blender(REPO / 'docs/evidence/outside_assets_checks.py')
        self.assertEqual(run.returncode, 0, run.stdout[-1500:] + run.stderr[-1500:])
        self.assertIn('OUTSIDE_ASSETS_CHECKS_OK', run.stdout)


if __name__ == '__main__':
    unittest.main()
