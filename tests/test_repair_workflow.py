"""Repair of generated models, expressions on new meshes, layers and overlays: lookup, CLI and the printed code run in Blender."""
import json
import math
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL = Path(os.environ.get('WORKSHOP_SKILL_DIR') or REPO / 'skills/blender-workshop')
TOPICS = {'stray-color': 'materials', 'clothes-shadow': 'materials', 'jagged-outline': 'modeling', 'outline-loft': 'modeling',
          'combination-key': 'figure-workflows', 'carry-expressions': 'figure-workflows', 'cover-check': 'figure-workflows'}
replay = runpy.run_path(str(REPO / 'tools/replay_lookup.py'))
shots = runpy.run_path(str(REPO / 'tests/test_shot_workflow.py'))
cli, blender, read_png, write_png = (shots[name] for name in ('cli', 'blender', 'read_png', 'write_png'))


class LookupTest(unittest.TestCase):
    def test_german_and_english_questions_open_the_topic(self):
        expected = {
            'stray-color': ('skin color bleeds into the hair of the generated texture', 'Farbflecken in der Textur'),
            'clothes-shadow': ('the shadow of the old clothes is still there', 'Schatten der alten Kleidung bleibt auf der Haut'),
            'jagged-outline': ('jagged hair after generation', 'gezackte Kante am Haar'),
            'outline-loft': ('build a part from front and side drawings', 'Volumen aus mehreren Ansichten'),
            'combination-key': ('combination shape key', 'zwei Shape Keys gleichzeitig falten den Mund'),
            'carry-expressions': ('transfer shape keys to the new head', 'Shape Keys übertragen'),
            'cover-check': ('skin pokes through the shirt', 'Haut schaut beim Laufen durch die Kleidung'),
        }
        for topic, questions in expected.items():
            for question, (opened, near) in zip(questions, replay['answers'](SKILL, questions)):
                with self.subTest(question=question):
                    self.assertEqual(opened, topic, near)

    def test_neighboring_questions_keep_their_topic(self):
        questions = {'shape keys': 'avatar-keys', 'leere Shape Keys': 'avatar-keys', 'ponytail twists': 'avatar-hair',
                     'silhouette overlay': 'avatar-fit', 'blink during a smile': 'blink-mix', 'a jagged mountain ridge': None,
                     'light shines through the skin of the ear': None}
        for (question, topic), (opened, _) in zip(questions.items(), replay['answers'](SKILL, list(questions))):
            with self.subTest(question=question):
                self.assertNotIn(opened, set(TOPICS) - {topic})
                if topic:
                    self.assertEqual(opened, topic)

    def test_questions_of_the_reviewer(self):
        asked = json.loads((REPO / 'docs/evidence/lookup-questions.json').read_text(encoding='utf-8'))
        rows = asked['review_3_5'] + asked['fresh_3_5']
        found = replay['answers'](SKILL, [row['q'] for row in rows])
        named = [(row, opened, opened or (near or [None])[0]) for row, (opened, near) in zip(rows, found) if row['accept']]
        self.assertGreaterEqual(sum(first in row['accept'] for row, _, first in named), 41)
        self.assertFalse([row['q'] for row, opened, _ in named if opened and opened not in row['accept']])
        self.assertFalse([row['q'] for row, (opened, _) in zip(rows, found) if not row['accept'] and opened in TOPICS])

    def test_sections_carry_action_result_and_recovery(self):
        for topic, chapter in TOPICS.items():
            text = (SKILL / f'references/{chapter}.md').read_text(encoding='utf-8')
            section = text.split(f'<a name="{topic}"></a>')[1].split('<a name=')[0]
            with self.subTest(topic=topic):
                for part in ('**Action:**', '**Pass:**', '**If it fails:**'):
                    self.assertEqual(section.count(part), 1)


@unittest.skipUnless(shutil.which('blender'), 'Blender is not installed')
class PrintedCodeTest(unittest.TestCase):
    def test_printed_code_gives_the_quoted_numbers(self):
        run = blender('', '--references', SKILL / 'references', file=REPO / 'docs/evidence/repair_checks.py')
        self.assertEqual(run.returncode, 0, run.stdout[-2000:] + run.stderr[-2000:])
        for line in ('REPAIR_CHECKS_OK', 'first spot 0.00', 'eye 0.00, monitor 0.00, camera 1.00', 'dents 2.50, Smooth Vertices x20 7.3',
                     'round arm 1.00 / 1.27', 'boxy torso 0.89', 'whole pose as key 156 mm off', 'GLB weights in the middle [0.5, 0.5, 0.25]'):
            self.assertIn(line, run.stdout)

    def test_frill_stays_on_the_hem_only_with_array_first(self):
        run = blender("""
import bpy, math
def reach(order):
    curve = bpy.data.curves.new('Hem', 'CURVE'); curve.dimensions = '3D'
    line = curve.splines.new('POLY'); line.points.add(95); line.use_cyclic_u = True
    for i, p in enumerate(line.points): p.co = (.2 * math.cos(math.tau * i / 96), .2 * math.sin(math.tau * i / 96), 0, 1)
    hem = bpy.data.objects.new('Hem', curve); bpy.context.collection.objects.link(hem)
    width = 96 * .4 * math.sin(math.pi / 96) / 24
    points = [(width * i / 16, .012 * r * math.sin(math.tau * i / 16), -.05 * r) for r in (0, 1) for i in range(17)]
    mesh = bpy.data.meshes.new('Fold'); mesh.from_pydata(points, [], [(i, i + 1, i + 18, i + 17) for i in range(16)])
    fold = bpy.data.objects.new('Fold', mesh); bpy.context.collection.objects.link(fold)
    for kind in order:
        m = fold.modifiers.new(kind, kind)
        if kind == 'ARRAY': m.count, m.use_merge_vertices, m.merge_threshold = 24, True, 1e-4
        else: m.object, m.deform_axis = hem, 'POS_X'
    bpy.context.view_layer.update()
    done = fold.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    return max(abs(math.hypot(v.co.x, v.co.y) - .2) for v in done.vertices if abs(v.co.z) < 1e-6)
print('FRILL %.3f %.3f' % (reach(('ARRAY', 'CURVE')), reach(('CURVE', 'ARRAY'))))
""")
        self.assertRegex(run.stdout, r'FRILL 0\.000 0\.4\d\d', run.stderr[-800:])


LAYERS = """
import bpy, math, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
def tube(name, radius, half, sides=96, rows=40, material=None):
    points = [(radius(a, z) * math.cos(a), radius(a, z) * math.sin(a), z)
              for z in (half * (2 * r / rows - 1) for r in range(rows + 1)) for a in (math.tau * s / sides for s in range(sides))]
    faces = [(r * sides + s, r * sides + (s + 1) % sides, (r + 1) * sides + (s + 1) % sides, (r + 1) * sides + s) for r in range(rows) for s in range(sides)]
    mesh = bpy.data.meshes.new(name); mesh.from_pydata(points, [], faces)
    obj = bpy.data.objects.new(name, mesh); bpy.context.collection.objects.link(obj)
    if material: mesh.materials.append(bpy.data.materials.new(material))
    return obj
tube('Arm', lambda a, z: .05, .15, material='Skin')
tube('Dented', lambda a, z: .049 if a < math.radians(36) and abs(z) < .05 else .052, .1, material='Cloth')
tube('Good', lambda a, z: .052, .1)
tube('Same', lambda a, z: .05, .1)
tube('Twelve', lambda a, z: .052, .1, 12); tube('Eleven', lambda a, z: .052, .1, 11)
shell = tube('Thick', lambda a, z: .052, .1).modifiers.new('s', 'SOLIDIFY'); shell.thickness, shell.offset = .003, 1
loose = tube('Loose', lambda a, z: .052, .1)
for frame, x in ((1, 0), (10, .003)):
    loose.location.x = x; loose.keyframe_insert('location', frame=frame)
for name, radius, half in (('MirrorArm', lambda a, z: .05, .15), ('MirrorGood', lambda a, z: .052, .1)):
    tube(name, radius, half).scale.x = -1
for name, r in (('Shirt', .053), ('ShirtUnder', .0495)):
    wall = tube(name, lambda a, z, r=r: r, .1).modifiers.new('s', 'SOLIDIFY'); wall.thickness, wall.offset = .002, -1
wide = tube('ShirtWide', lambda a, z: .0495, .1).modifiers.new('s', 'SOLIDIFY'); wide.thickness, wide.offset = .002, 1
tube('Jacket', lambda a, z: .05, .15)
baked = tube('Baked', lambda a, z: .053, .1); wall = baked.modifiers.new('s', 'SOLIDIFY'); wall.thickness = .002
bpy.context.view_layer.update()
baked.data = bpy.data.meshes.new_from_object(baked.evaluated_get(bpy.context.evaluated_depsgraph_get())); baked.modifiers.clear()
def join(name, parts):
    for obj in bpy.context.selected_objects: obj.select_set(False)
    for obj in parts: obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); parts[0].name = name
def closed(name, radius, half, x, z=0):
    obj = tube(name, lambda a, z: radius, half, 24, 8); obj.location = (x, 0, z)
    mesh = obj.data; n = len(mesh.vertices); points = [v.co[:] for v in mesh.vertices]; faces = [tuple(p.vertices) for p in mesh.polygons]
    whole = bpy.data.meshes.new(name); whole.from_pydata(points, [], faces + [tuple(range(24))[::-1], tuple(range(n - 24, n))]); obj.data = whole
    return obj
band = tube('Band', lambda a, z: .053, .03); band.modifiers.new('s', 'SOLIDIFY').thickness = .002
bpy.context.view_layer.update()
band.data = bpy.data.meshes.new_from_object(band.evaluated_get(bpy.context.evaluated_depsgraph_get())); band.modifiers.clear()
join('Mixed', [tube('Liner', lambda a, z: .047, .1), band])
for name, weight, invert, factor in (('Inverted', 0, True, 0), ('Factor', 0, False, 1), ('Half', .5, False, 0)):    # outer side at 50.5, 50.5 and 49.5 mm
    obj = tube(name, lambda a, z: .0485, .1); obj.vertex_groups.new(name='w').add(range(len(obj.data.vertices)), weight, 'REPLACE')
    m = obj.modifiers.new('s', 'SOLIDIFY'); m.thickness, m.offset, m.vertex_group, m.invert_vertex_group, m.thickness_vertex_group = .002, 1, 'w', invert, factor
join('Hand', [closed('Palm', .12, .6, 5, .8)] + [closed('Finger', .008, .04, 5 + .02 * i) for i in range(4)])
for i in range(4): tube('Sheath%d' % i, lambda a, z: .009, .03, 24, 8).location.x = 5 + .02 * i
join('Glove', [bpy.data.objects['Sheath%d' % i] for i in range(4)])
tube('Ring', lambda a, z: .0085, .005, 24, 2).location.x = 5
box = bpy.data.collections.new('Outfit'); hidden = tube('Instanced', lambda a, z: .052, .1)
bpy.context.collection.objects.unlink(hidden); box.objects.link(hidden)
hidden.driver_add('location', 0).driver.expression = '__import__("math").sin(1) * 0'
holder = bpy.data.objects.new('Holder', None); holder.instance_type, holder.instance_collection = 'COLLECTION', box; bpy.context.collection.objects.link(holder)
lid = tube('Lid', lambda a, z: .05, .003); lid.location.z = .155    # a ring just above the end of the arm
far = tube('Far', lambda a, z: .052, .1); far.location.x = 3
driven = tube('Driven', lambda a, z: .052, .1)
driven.driver_add('location', 0).driver.expression = '__import__("math").sin(1)'
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-2])
for obj in bpy.data.objects: obj.select_set(obj.name in ('Arm', 'Dented'))
bpy.ops.export_scene.gltf(filepath=sys.argv[-1], use_selection=True)
"""


@unittest.skipUnless(shutil.which('blender'), 'Blender is not installed')
class LayersTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.scene, cls.glb = Path(folder.name, 'two layers.blend'), Path(folder.name, 'layers.glb')
        run = blender(LAYERS, cls.scene, cls.glb)
        assert cls.glb.is_file(), run.stdout[-1500:] + run.stderr[-1500:]

    def layers(self, *args, code=0, file=None):
        run = cli('layers', file or self.scene, *args, *(('--json',) if code < 2 else ()))
        self.assertEqual(run.returncode, code, run.stdout + run.stderr)
        return run.stderr if code == 2 else json.loads(run.stdout)['frames']

    def assert_dent(self, row, places=True):
        near = 100 / 125    # the cover with the reach around it is 24 to 25 cm long, the dent 10 cm by 36 of 360 degrees
        self.assertAlmostEqual(row['through'], .1 * .1 / .24 * near * 1.25, delta=.012)
        self.assertAlmostEqual(row['deepest'], .001, delta=.0002)
        if places:
            x, y, z = row['spots'][0]['at']
            self.assertTrue(-3 < math.degrees(math.atan2(y, x)) < 39 and abs(z) < .055, row['spots'])

    def test_a_dent_is_found_with_size_depth_and_place(self):
        before = self.scene.read_bytes()
        self.assert_dent(self.layers('Arm', 'Dented', code=1)[0])
        self.assertEqual(self.scene.read_bytes(), before)

    def test_materials_in_a_glb_work_like_objects(self):
        self.assert_dent(self.layers('Skin', 'Cloth', code=1, file=self.glb)[0], places=False)    # the importer turns the axes

    def test_a_cover_that_fits_reports_its_gap(self):
        for part, cover in (('Arm', 'Good'), ('Arm', 'Thick'), ('MirrorArm', 'MirrorGood')):
            with self.subTest(cover=cover):
                row, = self.layers(part, cover)
                self.assertEqual(row['through'], 0)
                self.assertAlmostEqual(row['gap'], .002, delta=.0001)
                self.assertGreater(row['covered'], .8)

    def test_surfaces_in_the_same_place_are_named(self):
        row, = self.layers('Arm', 'Same', code=1)
        self.assertGreater(row['touching'], .8)

    def test_a_coarse_sleeve_cuts_into_a_round_arm(self):
        self.assertEqual(self.layers('Arm', 'Twelve')[0]['through'], 0)
        self.assertGreater(self.layers('Arm', 'Eleven', code=1)[0]['through'], .1)

    def test_only_the_frame_that_slips_is_flagged(self):
        rows = self.layers('Arm', 'Loose', '--frames', 1, 10, code=1)
        self.assertEqual([bool(row['through']) for row in rows], [False, True])
        self.assertAlmostEqual(rows[1]['deepest'], .001, delta=.0002)

    def test_a_part_without_anything_over_it_is_not_called_fine(self):
        run = cli('layers', self.scene, 'Arm', 'Lid')
        self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        self.assertIn('nowhere in front', run.stdout)

    def test_several_covers_count_together(self):
        self.assertEqual(self.layers('Arm', 'Dented', 'Good')[0]['through'], 0)

    def test_a_blocked_driver_is_never_a_clean_result(self):
        run = cli('layers', self.scene, 'Arm', 'Driven')
        self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        self.assertIn('driver', run.stdout.lower())

    def test_a_driver_inside_a_collection_instance_counts_too(self):
        run = cli('layers', self.scene, 'Arm', 'Instanced')
        self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        self.assertIn('driver', run.stdout.lower())

    def test_cloth_with_thickness_is_judged_by_its_outer_side(self):
        for part, code, depth in (('Shirt', 1, .003), ('ShirtUnder', 0, None), ('ShirtWide', 1, .0015)):
            with self.subTest(part=part):
                row, = self.layers(part, 'Jacket', code=code)
                if code:
                    self.assertGreater(row['through'], .9)
                    self.assertAlmostEqual(row['deepest'], depth, delta=.0002)
                else:
                    self.assertEqual(row['through'], 0)
                    self.assertAlmostEqual(row['gap'], .0005, delta=.0001)

    def test_baked_thickness_is_never_called_fine(self):
        run = cli('layers', self.scene, 'Baked', 'Jacket')
        self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        self.assertIn('second wall', run.stdout)

    def test_a_small_piece_with_baked_thickness_is_named_with_its_place(self):
        row, = self.layers('Mixed', 'Jacket', code=1)
        self.assertEqual(row['through'], 0)
        self.assertGreater(row['hidden'], .05)
        self.assertAlmostEqual(row['wall'][0], .002, delta=.0002)
        self.assertLess(abs(row['wall'][3]), .031)

    def test_solidify_weights_count_as_blender_counts_them(self):
        for part, code, depth in (('Inverted', 1, .0005), ('Factor', 1, .0005), ('Half', 0, .0005)):
            with self.subTest(part=part):
                row, = self.layers(part, 'Jacket', code=code)
                self.assertAlmostEqual(row['deepest'] if code else row['gap'], depth, delta=.0001)

    def test_fingers_are_not_taken_for_a_lining(self):
        row, = self.layers('Hand', 'Glove')
        self.assertEqual((row['through'], row['hidden']), (0, 0))
        run = cli('layers', self.scene, 'Hand', 'Ring')    # through the next finger the ring lies behind a second wall
        self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        self.assertIn('a finger beside a ring', run.stdout)
        self.assertNotIn('THROUGH', run.stdout)

    def test_frames_outside_the_scene_are_named(self):
        run = cli('layers', self.scene, 'Arm', 'Good', '--frames', -5, 99999)
        self.assertIn('outside the scene range', run.stdout)

    def test_unusable_requests_say_why(self):
        for args, words in ((('Arm', 'Nope'), 'Objects and materials: '), (('Arm', 'Arm'), 'two different parts'), (('Arm', 'Far'), 'further apart'),
                            (('Arm', 'Good', '--points', 5), '100 to'), (('Arm', 'Good', '--reach', -1), 'reach')):
            with self.subTest(args=args):
                self.assertIn(words, self.layers(*args, code=2))
        self.assertIn('.glb', self.layers('Arm', 'Good', code=2, file=SKILL / 'SKILL.md'))


@unittest.skipUnless(shutil.which('blender'), 'Blender is not installed')
class OverlayTest(unittest.TestCase):
    """A drawn square at half the scale of the render: its lines must land on the edges of the rendered square."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        white, black, gray = (255, 255, 255), (0, 0, 0), (128, 128, 128)
        on = lambda x, y: 100 <= x <= 300 and 60 <= y <= 260 and (x in (100, 101, 299, 300) or y in (60, 61, 259, 260))
        write_png(self.folder / 'drawing.png', [[black if on(x, y) else white for x in range(400)] for y in range(300)])
        write_png(self.folder / 'render.png', [[gray if 50 <= x <= 150 and 20 <= y <= 120 else white for x in range(200)] for y in range(140)])
        self.job = {'source': 'drawing', 'candidate': 'take 1', 'span_mm': 200, 'reference_px': [[200, 60], [200, 260]], 'render_px': [[100, 20], [100, 120]],
                    'checks': [{'feature': 'edge', 'owner': 'body', 'ref_px': [300, 160], 'got_px': [150, 70], 'tolerance_mm': 3}]}

    def overlay(self, *images, out='over.png', job=None):
        (self.folder / 'fit.json').write_text(json.dumps(job or self.job), encoding='utf-8')
        return cli('fit', self.folder / 'fit.json', '--overlay', self.folder / out, '--images', *(self.folder / name for name in images or ('drawing.png', 'render.png')))

    def test_lines_land_where_the_anchors_say(self):
        run = self.overlay()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn('0.5x', run.stdout)
        sheet = read_png(self.folder / 'over.png')
        self.assertEqual((len(sheet[0]), len(sheet)), (200, 140))
        red = lambda x, y: sheet[y][x][0] > 200 and max(sheet[y][x][1:3]) < 120
        for x, y in ((50, 70), (150, 70), (100, 20), (100, 120)):
            with self.subTest(at=(x, y)):
                self.assertTrue(any(red(x + dx, y + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)), sheet[y][x])
        self.assertFalse(any(red(x, 70) for x in (*range(10, 46), *range(56, 145), *range(156, 190))))

    def test_nothing_is_overwritten_or_guessed(self):
        self.overlay()
        kept = (self.folder / 'over.png').read_bytes()
        self.assertIn('nothing is overwritten', self.overlay().stderr)
        self.assertEqual((self.folder / 'over.png').read_bytes(), kept)
        far = {**self.job, 'render_px': [[100, 20], [100, 520]]}
        run = self.overlay(out='far.png', job=far)
        self.assertEqual(run.returncode, 2)
        self.assertIn('outside', run.stderr)
        self.assertFalse((self.folder / 'far.png').exists())
        run = cli('fit', self.folder / 'fit.json', '--overlay', self.folder / 'alone.png')
        self.assertEqual(run.returncode, 2)
        self.assertIn('belong together', run.stderr)

    def test_an_empty_drawing_is_announced(self):
        write_png(self.folder / 'empty.png', [[(255, 255, 255)] * 400 for _ in range(300)])
        self.assertIn('Hardly any line', self.overlay('empty.png', 'render.png').stdout)


if __name__ == '__main__':
    unittest.main()
