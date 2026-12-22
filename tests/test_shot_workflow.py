"""Shots and moving surfaces: lookup, strain, cuts and grid through the public CLI. Expected values are known by construction."""
import json
import os
from pathlib import Path
import runpy
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

REPO = Path(__file__).resolve().parents[1]
SKILL = Path(os.environ.get('WORKSHOP_SKILL_DIR') or REPO / 'skills/blender-workshop')
BLENDER = shutil.which('blender')


def cli(*args):
    return subprocess.run([sys.executable, '-B', 'scripts/workshop.py', *map(str, args)], cwd=SKILL,
                          capture_output=True, text=True, timeout=120)


def blender(script, *args, file=()):
    env = runpy.run_path(str(SKILL / 'scripts/workshop.py'))['blender_env']('blender')
    return subprocess.run(['blender', '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '3',
                           *(['-P', str(file)] if file else ['--python-expr', script]), '--', *map(str, args)],
                          env=env, capture_output=True, text=True, timeout=120)


TOPICS = (
    ('avatar-grid', 'Pixelkoordinaten aus der Zeichnung ablesen', 'read coordinates from a drawing'),
    ('pose-strain', 'Der Rock verzerrt sich beim Laufen', 'skirt stretches between the legs'),
    ('drawn-turn-angle', 'Kopfdrehung im Anime wirkt flach', 'far eye too wide after the turn'),
    ('rig-resize', 'Avatar skalieren', 'apply scale on an armature'),
    ('face-capture', 'Augenlid flattert bei der Aufnahme', 'facial capture'),
    ('read-timing', 'Animation zu schnell', 'too fast to follow'),
    ('expression-switch', 'Gesichtsausdruck springt', 'expression snaps'),
    ('line-boil', 'Linien wackeln', 'line boil'),
    ('beat-map', 'Animation zur Musik', 'beats drift after a minute'),
    ('cut-match', 'Achsensprung', 'cut feels jarring'),
    ('layered-cutout', 'Illustration animieren', 'images as planes'),
    ('video-control-pass', 'Tiefenkarte flackert', 'depth pass for an AI video'),
    ('interpolate-upscale', 'Video hochskalieren', 'frame interpolation'),
)


class LookupTest(unittest.TestCase):
    def test_each_topic_answers_in_both_languages(self):
        for topic, *queries in TOPICS:
            for query in queries:
                with self.subTest(query=query):
                    run = cli('find', '--', query)
                    self.assertEqual(run.returncode, 0, run.stderr)
                    self.assertTrue(run.stdout.startswith(f'Section: {topic} |'), run.stdout[:120])
                    for label in ('**Action:**', '**Pass:**', '**If it fails:**'):
                        self.assertEqual(run.stdout.count(label), 1)
                    self.assertLess(len(run.stdout), 2500)

    def test_neighbours_keep_their_answers(self):
        for query, topic in (('far eye touches silhouette', 'avatar-cheek'), ('Bewegung übertragen', 'human-retarget'),
                             ('VRM spring bones', 'avatar-springs'), ('Hose clippt beim Sitzen', 'garment-motion-check'),
                             ('parallax shader', 'parallax-game-delivery'), ('outline flickers', 'outline-distance'),
                             ('Schatten springt beim Kopfdrehen', 'face-shadow'), ('elbow collapses', 'joint-contact')):
            with self.subTest(query=query):
                self.assertTrue(cli('find', '--', query).stdout.startswith(f'Section: {topic} |'))

    def test_new_wording_leads_to_named_suggestions_not_a_dead_end(self):
        for query, topic in (('the ending feels rushed', 'read-timing'), ('steering wheel rust on edges', 'dirt-wear-game-masks'),
                             ('Figur läuft nach dem Schnitt in die andere Richtung', 'cut-match'),
                             ('shirt pokes through the jacket', 'garment-layers'),
                             ('agent made up the measurements', 'build-spec'),               # rare words count more
                             ('too many things happen at once in my clip', 'read-timing'),   # endings are ignored
                             ('script worked in 4.5 but fails in 5.2', 'version-compat')):
            with self.subTest(query=query):
                run = cli('find', '--', query)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertTrue(run.stdout.startswith('No exact match. Closest topics:'), run.stdout[:80])
                self.assertIn(f'\n- {topic}: ', run.stdout)
                self.assertLess(len(run.stdout), 420)
                self.assertNotIn(f'- {topic}: ', cli('find', '--seen', topic, '--', query).stdout)

    def test_unrelated_words_stay_unanswered(self):
        for query in ('xyzzy', 'What is the capital of France', 'Wie koche ich Nudeln', 'best pizza in Zurich',
                      'Kubernetes deployment fails'):
            with self.subTest(query=query):
                run = cli('find', '--', query)
                self.assertEqual((run.returncode, run.stdout), (2, ''))


STRAIN_SCENE = '''
import bpy, math, sys
from mathutils import Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, 24

def add(name, vertices, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    return obj

def linear(owner):
    action = owner.animation_data.action
    curves = action.fcurves if 'fcurves' in action.bl_rna.properties else [
        c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]
    for curve in curves:
        for point in curve.keyframe_points:
            point.interpolation = 'LINEAR'

square = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [(0, 1, 2), (0, 2, 3)]
sheet = add('Sheet', *square)
sheet.shape_key_add(name='Basis')
wide = sheet.shape_key_add(name='wide', from_mix=False)
for index in (1, 2):
    wide.data[index].co.x = 3
for frame, value in ((1, 0), (10, 1), (24, 1)):
    wide.value = value
    wide.keyframe_insert('value', frame=frame)
linear(sheet.data.shape_keys)

def shape(obj, name, index, place):
    obj.shape_key_add(name='Basis')
    key = obj.shape_key_add(name=name, from_mix=False)
    key.data[index].co = place
    for frame, value in ((1, 0), (10, 1)):
        key.value = value
        key.keyframe_insert('value', frame=frame)

# Areas 4.5 and 0.5: only the small triangle is pulled to four times its height.
shape(add('Patch', [(0, 0, 0), (3, 0, 0), (0, 3, 0), (4, 0, 0), (3, 1, 0)], [(0, 1, 2), (1, 3, 4)]), 'pull', 4, (3, 4, 0))
shape(add('Flap', *square), 'fold', 1, (0, 1, .01))      # one corner laid over the diagonal onto the other half

glide = add('Glide', *square)
for frame, x in ((1, 0), (11, 1), (12, 1.6), (24, 2.8)):
    glide.location.x = x
    glide.keyframe_insert('location', frame=frame)
linear(glide)

grow = add('Grow', *square)
copies = grow.modifiers.new('Array', 'ARRAY')
for frame, count in ((1, 1), (5, 2)):
    copies.count = count
    copies.keyframe_insert('count', frame=frame)

nod = add('Nod', *square)                              # long holds, one eased move, nothing wrong
for frame, z in ((1, 0), (8, 0), (15, .5), (24, .5)):
    nod.location.z = z
    nod.keyframe_insert('location', frame=frame)

add('Hidden', *square).hide_viewport = True

rings, sides = 21, 12
tube = add('Tube', [(.15 * math.cos(math.tau * j / sides), .15 * math.sin(math.tau * j / sides), i / 10)
                    for i in range(rings) for j in range(sides)],
           [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j)
            for i in range(rings - 1) for j in range(sides)])
rig = bpy.data.objects.new('Rig', bpy.data.armatures.new('Rig'))
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
for name, low in (('upper', 0), ('lower', 1)):
    bone = rig.data.edit_bones.new(name)
    bone.head, bone.tail = (0, 0, low), (0, 0, low + 1)
bpy.ops.object.mode_set(mode='OBJECT')
groups = {name: tube.vertex_groups.new(name=name) for name in ('upper', 'lower')}
for vertex in tube.data.vertices:
    share = min(1, max(0, (vertex.co.z - .8) / .4))
    groups['upper'].add([vertex.index], 1 - share, 'REPLACE')
    groups['lower'].add([vertex.index], share, 'REPLACE')
tube.modifiers.new('Armature', 'ARMATURE').object = rig
pose = rig.pose.bones['lower']
pose.rotation_mode = 'XYZ'
pose.rotation_euler.y = math.pi                      # already twisted on every frame
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
'''


@unittest.skipUnless(BLENDER, 'Blender needed for the surface probe')
class StrainTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        cls.scene = Path(cls.folder.name) / 'moving parts.blend'
        run = blender(STRAIN_SCENE, cls.scene)
        if run.returncode:
            raise RuntimeError(run.stdout + run.stderr)
        cls.saved = cls.scene.read_bytes()

    def probe(self, mesh, *options, code=0):
        run = cli('strain', self.scene, mesh, *options, *(() if code == 2 else ('--json',)))
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        self.assertEqual(self.scene.read_bytes(), self.saved)
        return run.stderr if code == 2 else json.loads(run.stdout)

    def test_known_stretch_is_measured_against_the_neutral_shape(self):
        report = self.probe('Sheet', code=1)
        self.assertEqual((report['triangles'], len(report['frames'])), (2, 24))
        rows = {row['frame']: row for row in report['frames']}
        self.assertAlmostEqual(rows[1]['stretch'], 1, places=5)
        self.assertAlmostEqual(rows[10]['stretch'], 3, places=5)
        self.assertEqual((rows[1]['over'], rows[10]['over']), (0, 1))
        self.assertAlmostEqual(rows[10]['area'][1], 3, places=5)
        self.assertEqual(self.probe('Sheet', '--limit', '3.1', '--range', '1', '9')['abrupt'], [])

    def test_share_is_weighted_by_area_and_folds_are_counted(self):
        self.assertAlmostEqual(self.probe('Patch', '--frames', '10', code=1)['frames'][0]['over'], .1, places=5)
        self.assertEqual([row['folded'] for row in self.probe('Flap', '--frames', '1', '10')['frames']], [0, 1])

    def test_a_shape_that_is_already_on_in_the_first_frame_is_compared_with_neutral(self):
        self.assertAlmostEqual(self.probe('Sheet', '--range', '12', '14', code=1)['frames'][0]['stretch'], 3, places=5)

    def test_squashing_counts_like_stretching(self):
        report = self.probe('Sheet', '--rest', '10', '--frames', '1', code=1)
        self.assertAlmostEqual(report['frames'][0]['stretch'], 3, places=5)
        self.assertAlmostEqual(report['frames'][0]['area'][0], 1 / 3, places=5)

    def test_an_object_that_jumps_reports_the_frame_not_the_surface(self):
        report = self.probe('Glide', code=1)
        self.assertEqual(max(row['over'] for row in report['frames']), 0)
        self.assertEqual([row['frame'] for row in report['abrupt']], [11])
        self.assertAlmostEqual(report['abrupt'][0]['change'], .5, places=4)
        text = cli('strain', self.scene, 'Glide').stdout
        self.assertIn('OK surface', text)
        self.assertIn('CHECK motion: abrupt at frame 11', text)
        self.assertEqual(self.probe('Glide', '--range', '1', '9')['abrupt'], [])

    def test_an_eased_move_between_holds_is_not_abrupt(self):
        report = self.probe('Nod')
        self.assertEqual(report['abrupt'], [])
        self.assertGreater(report['usual_change'], 0)

    def test_a_pose_wrong_on_every_frame_is_still_found(self):
        report = self.probe('Tube', '--range', '1', '3', code=1)
        self.assertGreater(report['frames'][0]['over'], .05)
        self.assertEqual(set(report['frames'][0]['at']['groups']), {'upper', 'lower'})
        self.assertEqual(self.probe('Tube', '--rest', '1', '--range', '1', '3')['abrupt'], [])
        self.assertIn('worst triangle collapsed near', cli('strain', self.scene, 'Tube', '--frames', '1').stdout)

    def test_unusable_requests_say_why(self):
        for options, reason in ((('Grow',), 'Vertex count changed'), (('Hidden',), 'visible mesh'), (('Nobody',), 'visible mesh'),
                                (('Rig',), 'visible mesh'), (('Sheet', '--range', '9', '3'), 'playback order'),
                                (('Sheet', '--limit', 'nan'), 'stretch limit'), (('Sheet', '--limit', '1'), 'stretch limit'),
                                (('Sheet', '--range', '1', '5000'), '600 frames')):
            with self.subTest(options=options):
                message = self.probe(*options, code=2)
                self.assertIn(reason, message)
                self.assertLess(len(message), 140, 'the reason, not the source of the probe')

    def test_older_probes_name_the_reason_too(self):
        for command in (('keys', self.scene, 'Nobody', '--key', 'wide'), ('orbit', self.scene, 'Nobody')):
            with self.subTest(command=command[0]):
                run = cli(*command)
                self.assertEqual(run.returncode, 2)
                self.assertEqual(run.stderr, 'Probe failed (exit 3): Choose a visible mesh in the saved view layer: Nobody\n')


CUT_SCENE = '''
import bpy, math, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps, scene.render.fps_base = 24, 1
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.frame_start, scene.frame_end = 1, 96

def linear(owner):
    action = owner.animation_data.action
    curves = action.fcurves if 'fcurves' in action.bl_rna.properties else [
        c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]
    for curve in curves:
        for point in curve.keyframe_points:
            point.interpolation = 'LINEAR'

def move(owner, *keys):
    for frame, place in keys:
        owner.location = place
        owner.keyframe_insert('location', frame=frame)
    linear(owner)

def camera(name, y, turn=0, scale=4, keys=()):
    data = bpy.data.cameras.new(name)
    data.type, data.ortho_scale = 'ORTHO', scale
    obj = bpy.data.objects.new(name, data)
    obj.location, obj.rotation_euler = (0, y, 0), (math.pi / 2, 0, turn)
    scene.collection.objects.link(obj)
    if keys:
        move(obj, *keys)
    return obj

def ball(name):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=.1)
    bpy.context.object.name = name
    return bpy.context.object

run = 47 / 24 * 2                                      # 2 units per second to the right in world space
hero = ball('Hero')
move(hero, (1, (-2, 0, 0)), (48, (run - 2, 0, 0)))
rig = bpy.data.objects.new('Rig', bpy.data.armatures.new('Rig'))
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
bone = rig.data.edit_bones.new('hand.R')
bone.head, bone.tail = (0, 0, -.1), (0, 0, .1)
bpy.ops.object.mode_set(mode='OBJECT')
move(rig, (1, (-2, 0, 0)), (48, (run - 2, 0, 0)))
rock = ball('Rock')
front, wide = camera('Front', -10), camera('Wide', -10, scale=5)
far = camera('Far', -10, scale=16)
behind = camera('Behind', 10, math.pi, scale=16)
follow = camera('Follow', -10, keys=((1, (-2, -10, 0)), (48, (run - 2, -10, 0))))
push = camera('Push', -6, keys=((48, (0, -8, 0)), (71, (0, -4, 0))))
pull = camera('Pull', -4, keys=((72, (0, -4, 0)), (96, (0, -8, 0))))
for lens in (push, pull):
    lens.data.type = 'PERSP'
for frame, cam in ((1, front), (12, wide), (18, far), (24, behind), (36, follow), (40, follow), (48, push), (72, pull)):
    scene.timeline_markers.new(cam.name, frame=frame).camera = cam
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
'''


@unittest.skipUnless(BLENDER, 'Blender needed for the cut probe')
class CutsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        cls.scene = Path(cls.folder.name) / 'edit.blend'
        run = blender(CUT_SCENE, cls.scene)
        if run.returncode:
            raise RuntimeError(run.stdout + run.stderr)
        cls.saved = cls.scene.read_bytes()

    def cuts(self, *options, code=1):
        run = cli('cuts', self.scene, *options, *(() if code == 2 else ('--json',)))
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        self.assertEqual(self.scene.read_bytes(), self.saved)
        return run.stderr if code == 2 else {row['frame']: row for row in json.loads(run.stdout)['cuts']}

    def test_direction_speed_and_rest_across_bound_cameras(self):
        rows = self.cuts('Hero')
        self.assertEqual(list(rows), [12, 18, 24, 36, 48, 72], 'a repeated marker for the running camera is not a cut')
        self.assertEqual(rows[12]['status'], 'MATCH')
        # 2 units per second, orthographic scale 4 over 16:9: 2 / 4 * 16 / 9 frame heights per second.
        self.assertAlmostEqual(rows[12]['out']['velocity'][0], 8 / 9, places=3)
        self.assertAlmostEqual(rows[12]['in']['speed'], 32 / 45, places=3)
        self.assertEqual((rows[18]['status'], rows[18]['note']), ('CHECK', 'speed changes to 0.31x'))
        self.assertEqual((rows[24]['status'], rows[24]['note']), ('CHECK', 'screen direction reverses'))
        self.assertLess(rows[24]['in']['velocity'][0], 0)
        self.assertEqual((rows[36]['status'], rows[36]['note']), ('CHECK', 'motion stops at the cut'))

    def test_push_answered_by_pull(self):
        rows = self.cuts('Rock', '--at', '72')
        self.assertEqual((rows[72]['status'], rows[72]['note']), ('CHECK', 'a push is answered by a pull'))
        self.assertGreater(rows[72]['out']['zoom'], 0)
        self.assertLess(rows[72]['in']['zoom'], 0)

    def test_bones_and_a_second_carrier(self):
        bone = self.cuts('Rig:hand.R', '--at', '12', code=0)
        self.assertAlmostEqual(bone[12]['out']['velocity'][0], 8 / 9, places=3)
        handed = self.cuts('Hero', '--into', 'Rock', '--at', '12')
        self.assertEqual(handed[12]['note'], 'motion stops at the cut')
        self.assertEqual(self.cuts('Rock', '--at', '12', code=0)[12]['status'], 'HOLD')
        text = cli('cuts', self.scene, 'Hero', '--at', '24').stdout
        self.assertIn('CHECK frame 24 (Far > Behind)', text)
        self.assertRegex(text, r'0\.22 right > 0\.22 left')

    def test_missing_evidence_is_skipped_or_refused(self):
        self.assertEqual(self.cuts('Hero', '--at', '2', code=0)[2]['status'], 'SKIP')
        for options, reason in ((('Nobody',), 'visible object'), (('',), 'visible object'), (('Rig:foot',), 'visible object'),
                                (('Hero', '--window', '0'), 'window')):
            with self.subTest(options=options):
                self.assertIn(reason, self.cuts(*options, code=2))


def write_png(path, pixels):
    """Eight-bit RGB rows, top row first."""
    rows = b''.join(b'\0' + b''.join(bytes(p) for p in row) for row in pixels)
    chunks = (b'IHDR', struct.pack('>2I5B', len(pixels[0]), len(pixels), 8, 2, 0, 0, 0)), (b'IDAT', zlib.compress(rows)), (b'IEND', b'')
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + b''.join(
        struct.pack('>I', len(data)) + name + data + struct.pack('>I', zlib.crc32(name + data)) for name, data in chunks))


def read_png(path):
    data, at, packed = path.read_bytes(), 8, b''
    while at < len(data):
        size, name = struct.unpack('>I4s', data[at:at + 8])
        body = data[at + 8:at + 8 + size]
        if name == b'IHDR':
            width, height, depth, kind = struct.unpack('>2I2B', body[:10])
            assert depth == 8 and kind in (2, 6)
            step = 3 if kind == 2 else 4
        packed += body if name == b'IDAT' else b''
        at += size + 12
    raw, rows, last = zlib.decompress(packed), [], bytes(width * step)
    for y in range(height):
        start = y * (width * step + 1)
        mode, line = raw[start], bytearray(raw[start + 1:start + 1 + width * step])
        for i in range(len(line)):
            a, b, c = line[i - step] if i >= step else 0, last[i], last[i - step] if i >= step else 0
            guess = min((a, b, c), key=lambda v: abs(a + b - c - v))
            line[i] = (line[i] + (0, a, b, (a + b) // 2, guess)[mode]) % 256
        rows.append([tuple(line[i:i + 3]) for i in range(0, len(line), step)])
        last = bytes(line)
    return rows


@unittest.skipUnless(BLENDER, 'Blender needed to read and write images')
class GridTest(unittest.TestCase):
    LEFT, TOP = 66, 34  # label margins of the written sheet

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.image = self.folder / 'front view.png'
        pixels = [[(200, 200, 200)] * 40 for _ in range(30)]
        pixels[12][31] = (255, 0, 0)                   # x 31, y 12 from the top left
        write_png(self.image, pixels)

    def grid(self, out, *options, image=None, code=0):
        run = cli('grid', image or self.image, '--out', self.folder / out, *options, *(('--json',) if not code else ()))
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        return run.stderr if code else (json.loads(run.stdout), read_png(self.folder / out))

    def assert_red(self, pixel):
        self.assertTrue(pixel[0] > 200 and max(pixel[1:]) < 60, pixel)

    def test_labels_and_crops_address_the_same_source_pixel(self):
        source = self.image.read_bytes()
        report, sheet = self.grid('full.png', '--step', '10')
        self.assertEqual((report['image'], report['step'], report['scale']), ([40, 30], 10, 16))
        self.assert_red(sheet[self.TOP + 12 * 16 + 8][self.LEFT + 31 * 16 + 8])
        line = sheet[self.TOP + 15 * 16 + 8][self.LEFT + 30 * 16]
        self.assertGreater(line[2] - line[0], 40, 'a blue line starts at source x 30')
        report, crop = self.grid('crop.png', '--region', '25', '10', '35', '20', '--step', '5')
        self.assertEqual((report['region'], len(crop[0]), len(crop)), ([25, 10, 35, 20], self.LEFT + 160, self.TOP + 160))
        self.assert_red(crop[self.TOP + 2 * 16 + 8][self.LEFT + 6 * 16 + 8])
        self.assertEqual(self.image.read_bytes(), source)

    def test_mark_surrounds_the_pixel_and_leaves_it_visible(self):
        _, sheet = self.grid('mark.png', '--step', '10', '--mark', '31', '12')
        x, y = self.LEFT + 31 * 16 + 8, self.TOP + 12 * 16 + 8
        self.assert_red(sheet[y][x])
        for dx, dy in ((15, 0), (-15, 0), (0, 15), (0, -15)):
            self.assertEqual(sheet[y + dy][x + dx], (255, 0, 255))

    def test_a_reduced_view_is_announced_and_keeps_positions(self):
        wide = self.folder / 'wide.png'
        rows = [[(200, 200, 200)] * 2800 for _ in range(40)]
        for row in rows:
            row[1990:2010] = [(255, 0, 0)] * 20
        write_png(wide, rows)
        report, sheet = self.grid('small.png', image=wide)
        self.assertEqual(report['scale'], .5)
        self.assert_red(sheet[self.TOP + 5][self.LEFT + 997])
        self.assertGreater(sheet[self.TOP + 5][self.LEFT + 985][1], 100)
        self.assertIn('This view is reduced', cli('grid', wide, '--out', self.folder / 'again.png').stdout)

    def test_nothing_is_overwritten_or_guessed(self):
        self.grid('once.png')
        for out, options, reason in (('once.png', (), 'nothing is overwritten'), ('note.jpg', (), 'new .png'),
                                     ('missing/new.png', (), 'existing folder'), ('a.png', ('--region', '5', '5', '50', '20'), 'Region must lie'),
                                     ('b.png', ('--mark', '41', '2'), 'outside the shown region'), ('c.png', ('--step', '-1'), 'positive step')):
            with self.subTest(out=out, options=options):
                self.assertIn(reason, self.grid(out, *options, code=2))
        notes = self.folder / 'notes.txt'
        notes.write_text('not an image')
        self.assertTrue(self.grid('d.png', image=notes, code=2))
        self.assertFalse((self.folder / 'd.png').exists())


@unittest.skipUnless(BLENDER, 'Blender needed for the recorded observations')
class EvidenceTest(unittest.TestCase):
    def test_numbers_quoted_in_the_sections_reproduce(self):
        run = blender('', file=REPO / 'docs/evidence/anime_shot_checks.py')
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn('ANIME_SHOT_CHECKS_OK', run.stdout)


if __name__ == '__main__':
    unittest.main()
