"""Props from a description, names for Godot and limits of Roblox: lookup, the engine checks and `make` in Blender."""
import base64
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

REPO = Path(__file__).resolve().parents[1]
SKILL = Path(os.environ.get('WORKSHOP_SKILL_DIR') or REPO / 'skills/blender-workshop')
SCRIPT = SKILL / 'scripts/workshop.py'
TOPICS = {'part-kit': 'modeling', 'godot-names': 'game-assets', 'roblox-limits': 'game-assets', 'curves-to-cards': 'game-assets'}
answers = runpy.run_path(str(REPO / 'tools/replay_lookup.py'))['answers']
blender = runpy.run_path(str(REPO / 'tests/test_scan_workflow.py'))['blender']


def run(*arguments):
    return subprocess.run([sys.executable, '-B', str(SCRIPT), *map(str, arguments)], capture_output=True, text=True, encoding='utf-8')


class LookupTest(unittest.TestCase):
    def test_german_and_english_questions_open_the_topic(self):
        expected = {
            'part-kit': ('make a simple prop quickly', 'schnell ein einfaches Modell bauen', 'Requisite aus Beschreibung bauen', 'z-fighting between two parts', 'Teile schweben in der Luft'),
            'godot-names': ('object disappears after Godot import', 'Objekt fehlt nach dem Import in Godot', 'Why does my door get a collision box in Godot although I never made one?',
                            'Meine Fahrrad-Animation läuft in Godot in Endlosschleife', 'Wenn ich mein Modell in Godot importiere, verschwindet ein Objekt einfach, warum?'),
            'roblox-limits': ('Roblox triangle limit', 'GLB für Roblox prüfen', 'R15 body parts names', 'layered clothing roblox cage missing'),
            'curves-to-cards': ('hair curves missing in glb export', 'Haare fehlen nach GLB Export'),
        }
        for topic, questions in expected.items():
            for question, (opened, near) in zip(questions, answers(SKILL, questions)):
                with self.subTest(question=question):
                    self.assertEqual(opened, topic, near)

    def test_neighboring_questions_keep_their_topic(self):
        questions = {'export to Godot': 'godot-export', 'Wie bringe ich mein Modell nach Godot?': 'godot-export', 'Godot zeigt meine Texturen nicht an': 'godot-export', 'hair cards for Godot': 'hair-cards', 'Haarkarten': 'hair-cards', 'check my glb before importing into Godot': 'godot-export', 'build spec': 'build-spec', 'layered clothing': None,
                     'bake to a cage mesh': None, 'my animation has a loop': None, 'the shadow flickers': None, 'hair floats above the head': None, 'the lantern is too dark': None}
        for (question, topic), (opened, _) in zip(questions.items(), answers(SKILL, list(questions))):
            with self.subTest(question=question):
                self.assertNotIn(opened, TOPICS)
                if topic:
                    self.assertEqual(opened, topic)

    def test_questions_asked_before_the_topics_existed(self):
        rows = json.loads((REPO / 'docs/evidence/lookup-questions.json').read_text(encoding='utf-8'))['before_3_9']
        found = answers(SKILL, [row['q'] for row in rows])
        named = [(row, opened or (near or [None])[0]) for row, (opened, near) in zip(rows, found) if row['accept']]
        self.assertGreaterEqual(sum(first in row['accept'] for row, first in named), 19)
        self.assertFalse([row['q'] for row, (opened, _) in zip(rows, found) if opened in TOPICS and opened not in row['accept']])

    def test_sections_carry_action_result_and_recovery(self):
        for topic, chapter in TOPICS.items():
            section = (SKILL / f'references/{chapter}.md').read_text(encoding='utf-8').split(f'<a name="{topic}"></a>')[1].split('<a name=')[0]
            with self.subTest(topic=topic):
                for part in ('**Action:**', '**Pass:**', '**If it fails:**'):
                    self.assertEqual(section.count(part), 1)

    def test_every_shape_and_key_is_documented(self):
        section = (SKILL / 'references/modeling.md').read_text(encoding='utf-8').split('<a name="part-kit"></a>')[1].split('<a name=')[0]
        script = runpy.run_path(str(SCRIPT))
        names = [*script['MAKE_SHAPES'], *script['MAKE_LOOK'], *script['MAKE_COMMON'], *(key for needed, more in script['MAKE_SHAPES'].values() for key in (*needed, *more))]
        self.assertEqual([name for name in names if f'`{name}`' not in section and f'"{name}"' not in section], [])


class EngineTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def check(self, target, gltf, *flags, code=None):
        file = self.folder / 'model.gltf'
        file.write_text(json.dumps(dict(asset={'version': '2.0'}, **gltf)), encoding='utf-8')
        done = run('engine', target, file, *flags)
        if code is not None:
            self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stdout + done.stderr

    def test_names_do_what_godot_did(self):
        """Left: names exported from Blender. Right: what Godot 4.8 made of them on import."""
        nodes = {'Front_Wheel': 'VehicleWheel3D', 'Rock_rigid': 'RigidBody3D', 'Window_Col': 'collision body', 'Crate-col': 'collision body', 'Door$noimp': 'left out', 'Column': None,
                 'Protocol': None, 'Car_vehicle': 'VehicleBody3D', 'Floor_navmesh': 'navigation', 'Wall_OCC': 'gets an occluder', 'Lamp_wheel.001': 'VehicleWheel3D', 'Lamp_wheel2': 'VehicleWheel3D',
                 'Box colonly': None, 'Color_Colonly': 'invisible collision', 'Tail_convcol_big': None, 'My$colBox': 'collision body', 'Shelf_noimp': 'left out', 'Steering_Wheels': None, 'Gate_col.L': None}
        for name, wanted in nodes.items():
            with self.subTest(object=name):
                text = self.check('godot', dict(nodes=[dict(name=name, mesh=0)], meshes=[dict(name='plain', primitives=[])]), code=int(bool(wanted) and '-' not in name))
                self.assertEqual(f'object {name}: ' in text, bool(wanted), text)
                self.assertIn(wanted or 'No name triggers', text)
        empties = dict.fromkeys(('E_col', 'E_convcol', 'E_colonly', 'E_convcolonly', 'E_navmesh', 'E_occ', 'E_occonly', 'E_rigid'), False)
        empties.update({'E_wheel': True, 'E_vehicle': True, 'E_noimp': True})
        meshes = dict.fromkeys(('Data_colonly', 'Data_convcolonly', 'Data_occonly', 'Data_navmesh', 'Data_noimp', 'Data_wheel', 'Data_vehicle', 'Data_rigid'), False)
        meshes.update({'Data_col': True, 'Data_convcol': True, 'Data_occ': True})
        for name, counts in empties.items():
            with self.subTest(empty=name):
                self.assertEqual(f'CHECK empty {name}' in self.check('godot', dict(nodes=[dict(name=name)])), counts)
        for name, counts in meshes.items():
            with self.subTest(mesh=name):
                self.assertEqual(f'CHECK mesh data {name}' in self.check('godot', dict(nodes=[dict(name='Plain', mesh=0)], meshes=[dict(name=name, primitives=[])])), counts)

    def test_bones_materials_and_animations_for_godot(self):
        text = self.check('godot', dict(nodes=[dict(name='Bone_wheel')], skins=[dict(joints=[0])], materials=[dict(name='Glass_alpha'), dict(name='Leaf-vcol'), dict(name='Alphabet')],
                                        animations=[dict(name=n) for n in ('Walk_loop', 'Bicycle', 'LoopStart', 'Motorcycle ride', 'Idle', 'cycleB', 'Walk_Loop_fast')]), code=1)
        self.assertNotIn('Bone_wheel', text)
        self.assertIn('CHECK material Glass_alpha', text)
        self.assertIn('NOTE material Leaf-vcol', text)
        self.assertNotIn('Alphabet', text)
        self.assertIn('repeat: Walk_loop, Bicycle, LoopStart, cycleB; that play once: Motorcycle ride, Idle, Walk_Loop_fast', text)

    def model(self, names, triangles=12, bones=None, materials=1, **more):
        """Meshes with a given number of triangles; `bones` holds joints and weights of every vertex, joint 0 is the root."""
        data = b''
        accessors, views, attributes = [dict(count=triangles * 3, componentType=5125, type='SCALAR'), dict(count=3, componentType=5126, type='VEC3')], [], dict(POSITION=1)
        nodes = [dict(name=name, mesh=i, **({'skin': 0} if bones else {})) for i, name in enumerate(names)]
        if bones:
            for i in range(0, len(bones[0]), 4):
                for kind, letter, number in (('JOINTS', 'H', 5123), ('WEIGHTS', 'f', 5126)):
                    rows = [[pair[kind == 'WEIGHTS'] for pair in row[i:i + 4]] for row in bones]
                    views.append(dict(buffer=0, byteOffset=len(data), byteLength=len(rows) * 4 * struct.calcsize(letter)))
                    attributes[f'{kind}_{i // 4}'] = len(accessors)
                    accessors.append(dict(bufferView=len(views) - 1, count=len(rows), componentType=number, type='VEC4'))
                    data += b''.join(struct.pack('<4' + letter, *row) for row in rows)
            first = len(nodes)
            nodes += [dict(name='Root', children=list(range(first + 1, first + 9)))] + [dict(name=f'Bone{i}') for i in range(8)]
            more['skins'] = [dict(joints=list(range(first, first + 9)))]
        primitives = [dict(indices=0, attributes=attributes, material=i) for i in range(materials)]
        return dict(dict(nodes=nodes, meshes=[dict(primitives=primitives) for _ in names], accessors=accessors, bufferViews=views,
                         buffers=[dict(byteLength=len(data), uri='data:application/octet-stream;base64,' + base64.b64encode(data).decode())]), **more)

    def test_roblox_counts_triangles_materials_and_meshes(self):
        for kind, limit in (('mesh', 20000), ('rigid', 4000)):
            self.check('roblox', self.model(['Hat'], limit), '--kind', kind, code=0)
            self.assertIn(f'{limit + 1} triangles', self.check('roblox', self.model(['Hat'], limit + 1), '--kind', kind, code=1))
        self.assertIn('2 materials', self.check('roblox', self.model(['Hat'], materials=2), code=1))
        self.assertIn('this file has 2', self.check('roblox', self.model(['Hat', 'Band']), '--kind', 'rigid', code=1))
        self.assertIn('2 clips', self.check('roblox', self.model(['Hat'], animations=[{}, {}]), code=1))

    def test_meshes_with_the_same_name_count_each(self):
        self.assertIn('this file has 2', self.check('roblox', self.model(['Hat', 'Hat']), '--kind', 'rigid', code=1))
        unnamed = self.model(['Hat', 'Hat'])
        unnamed['nodes'] = [dict(mesh=0), dict(mesh=0)]
        self.assertIn('this file has 2', self.check('roblox', unnamed, '--kind', 'rigid', code=1))

    def test_roblox_cages(self):
        self.assertIn('missing: Coat_OuterCage', self.check('roblox', self.model(['Coat', 'Coat_InnerCage']), '--kind', 'layered', code=1))
        self.check('roblox', self.model(['Coat', 'Coat_InnerCage', 'Coat_OuterCage']), '--kind', 'layered', code=0)

    def test_roblox_body(self):
        parts = [part for _, group in runpy.run_path(str(SCRIPT))['ROBLOX_BODY'].values() for part in group]
        self.assertEqual(len(parts), 15)
        names = [part + ending for part in parts for ending in ('_Geo', '_OuterCage')]
        self.check('roblox', self.model(names, 416), '--kind', 'body', code=0)
        text = self.check('roblox', self.model(names, 417), '--kind', 'body', code=1)
        self.assertEqual(text.count('together 1248 are allowed'), 4)
        self.assertIn('too many here: Sword', self.check('roblox', self.model([*names, 'Sword'], 100), '--kind', 'body', code=1))
        self.assertIn('too many here: Head_Geo', self.check('roblox', self.model([*names, 'Head_Geo'], 100), '--kind', 'body', code=1))
        text = self.check('roblox', self.model([n for n in names if n not in ('LeftHand_Geo', 'Head_OuterCage')]), '--kind', 'body', code=1)
        self.assertIn('missing meshes: LeftHand_Geo\n', text)
        self.assertIn('missing outer cages: Head_OuterCage\n', text)

    def test_roblox_bones(self):
        four, five = [(i, .25) for i in range(1, 5)], [(i, .2) for i in range(1, 6)] + [(0, 0)] * 3
        self.check('roblox', self.model(['Hat'], bones=[four] * 3), code=0)
        self.assertIn('up to 5 bones per vertex', self.check('roblox', self.model(['Hat'], bones=[four + [(0, 0)] * 4, five, five]), code=1))
        self.assertIn('2 vertices follow the root bone', self.check('roblox', self.model(['Hat'], bones=[four, [(0, .5), (1, .5), (0, 0), (0, 0)], [(0, 1), (0, 0), (0, 0), (0, 0)]]), code=1))
        scaled = self.model(['Hat'], bones=[four] * 3)
        scaled['nodes'][2]['scale'] = [1, 1.1, 1]
        self.assertIn('scale other than 1: Bone0', self.check('roblox', scaled, code=1))

    def test_roblox_images(self):
        png = b'\x89PNG\r\n\x1a\n' + struct.pack('>I4sII', 13, b'IHDR', 4096, 16)
        jpg = b'\xff\xd8\xff\xe0' + struct.pack('>H', 16) + bytes(14) + b'\xff\xc0' + struct.pack('>HBHH', 17, 8, 16, 4096) + bytes(10)
        riff = b'RIFF' + bytes(4) + b'WEBP'
        wide, high = 4096 - 1, 16 - 1
        webp = (riff + b'VP8X' + bytes(8) + wide.to_bytes(3, 'little') + high.to_bytes(3, 'little'), riff + b'VP8L' + bytes(4) + b'\x2f' + (wide | high << 14).to_bytes(4, 'little') + bytes(8),
                riff + b'VP8 ' + bytes(4) + bytes(3) + b'\x9d\x01\x2a' + struct.pack('<HH', 4096, 16))
        self.assertIn('NOTE image 0: size not checked', self.check('roblox', self.model(['Hat'], images=[dict(uri='data:image/ktx2;base64,' + base64.b64encode(b'\xabKTX 20\xbb' + bytes(40)).decode())]), code=0))
        for data in (png, jpg, *webp):
            model = self.model(['Hat'], images=[dict(name='skin', uri='data:image/x;base64,' + base64.b64encode(data).decode())])
            self.check('roblox', model, code=0)
            for kind in ('rigid', 'body'):
                self.assertIn('CHECK image skin: 4096 x 16, at most 2048', self.check('roblox', model, '--kind', kind, code=1))

    def test_unreadable_files_are_refused(self):
        compressed = self.model(['Hat'], bones=[[(1, 1), (0, 0), (0, 0), (0, 0)]] * 3)
        del compressed['accessors'][2]['bufferView']
        self.assertIn('compressed (Draco)', self.check('roblox', compressed, code=2))
        for name, data in (('a.glb', b'glTF' + bytes(4)), ('b.gltf', b'{"asset"'), ('c.gltf', b'[]'), ('d.fbx', b'Kaydara')):
            (self.folder / name).write_bytes(data)
            done = run('engine', 'godot', self.folder / name)
            self.assertEqual((done.returncode, done.stdout), (2, ''), name)
            self.assertNotIn('Traceback', done.stderr)


@unittest.skipUnless(shutil.which('blender'), 'Blender is not installed')
class MakeTest(unittest.TestCase):
    def test_parts_have_the_calculated_volume_size_and_place(self):
        done = subprocess.run([sys.executable, '-B', str(REPO / 'docs/evidence/part_checks.py'), '--script', str(SCRIPT)], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('PART_CHECKS_OK', done.stdout)

    def test_hair_curves_become_cards(self):
        run = blender(REPO / 'docs/evidence/hair_card_checks.py', '--references', SKILL / 'references')
        self.assertEqual(run.returncode, 0, run.stdout[-2000:] + run.stderr[-2000:])
        for line in ('HAIR_CARDS_OK', 'curves alone: an empty; cards: 1000 triangles, 500 of 500 faces outward'):
            self.assertIn(line, run.stdout)

    def test_the_printed_stool_passes_all_checks(self):
        section = (SKILL / 'references/modeling.md').read_text(encoding='utf-8').split('<a name="part-kit"></a>')[1]
        with tempfile.TemporaryDirectory() as folder:
            spec, model = Path(folder, 'stool.json'), Path(folder, 'stool.glb')
            spec.write_text(section.split('```json\n')[1].split('\n```')[0], encoding='utf-8')
            done = run('make', spec, '--out', model)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertIn('5 parts', done.stdout)
            self.assertNotIn('NOTE', done.stdout)
            self.assertEqual(run('engine', 'godot', model).returncode, 0)
            self.assertEqual(run('engine', 'roblox', model).returncode, 0)


if __name__ == '__main__':
    unittest.main()
