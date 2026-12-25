import json
import os
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / 'skills' / 'blender-workshop'
WORKSHOP = SKILL / 'scripts' / 'workshop.py'
PRESETS = {'bottle', 'mug', 'table', 'chair', 'lantern', 'tree', 'house', 'car', 'humanoid', 'mannequin', 'sword', 'plant', 'rocks'}

try:
    import bpy  # noqa: F401
except ImportError:
    bpy = None


def run(*args, env=None, **kw):
    return subprocess.run([sys.executable, '-B', str(WORKSHOP), *args], capture_output=True, text=True, encoding='utf-8',
                          env={**os.environ, **(env or {})}, timeout=120, **kw)


class WindowsAndLookupTest(unittest.TestCase):
    def test_output_survives_a_legacy_console_encoding(self):
        # Windows pipes default to cp1252, which cannot print the arrows in the guides.
        out = run('section', 'human-production', env={'PYTHONIOENCODING': 'cp1252', 'PYTHONUTF8': '0'})
        self.assertEqual(out.returncode, 0, out.stderr)

    def test_catalog_needs_no_blender(self):
        out = run('make', '--list', env={'PATH': '/nonexistent', 'BLENDER_EXE': ''})
        self.assertEqual(out.returncode, 0, out.stderr)
        for name in PRESETS:
            self.assertIn(name, out.stdout)
        self.assertIn('denim', out.stdout)

    def test_find_routes_to_the_builder(self):
        for query, anchor in (('make a humanoid avatar', 'forge-humanoid'), ('Stoff Textur', 'forge-textiles'), ('build a lantern model', 'forge-make')):
            self.assertIn(anchor, run('find', '--', query).stdout, query)

    def test_blender_is_found_without_path(self):
        ns = runpy.run_path(str(WORKSHOP), run_name='workshop_under_test')
        find = ns['find_blender']
        self.assertEqual(find('/x/blender'), '/x/blender')
        with tempfile.TemporaryDirectory() as home:
            fake = Path(home) / 'blender-4.5.3-linux-x64'
            fake.mkdir()
            exe = fake / ('blender.exe' if os.name == 'nt' else 'blender')
            exe.write_text('')
            with mock.patch.dict(find.__globals__['os'].environ, {'BLENDER_EXE': '', 'PATH': ''}), \
                    mock.patch.object(Path, 'home', return_value=Path(home)):
                if os.name != 'nt':
                    self.assertEqual(find(), str(exe))
            with mock.patch.dict(find.__globals__['os'].environ, {'BLENDER_EXE': '/from/env/blender'}):
                self.assertEqual(find(), '/from/env/blender')

    def test_macro_weights_sum_to_one_per_axis(self):
        ns = runpy.run_path(str(SKILL / 'scripts' / 'forge.py'), run_name='forge_under_test')
        for g, a, m, w in ((0, 28, .5, .5), (1, 5, .2, .9), (.3, 70, 1, 0), (.5, 11, .5, .5)):
            ax = ns['_axis_weights'](g, a, m, w)
            for axis, weights in ax.items():
                self.assertAlmostEqual(sum(weights.values()), 1.0, places=6, msg=(axis, weights))
        self.assertEqual(len(ns['asset_list']()), 3 + 72 + 24)

    def test_python_command_matches_platform(self):
        ns = runpy.run_path(str(WORKSHOP), run_name='workshop_under_test')
        self.assertEqual(ns['PY'], 'python' if os.name == 'nt' else 'python3')

    def _glb(self, names, tris=1, alpha=None, bone_names=()):
        import json, struct, tempfile
        pos = struct.pack('<9f', 0, 0, 0, 1, 0, 0, 0, 1, 0) * tris
        js = {'asset': {'version': '2.0'}, 'buffers': [{'byteLength': len(pos)}], 'bufferViews': [{'buffer': 0, 'byteLength': len(pos)}],
              'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': 3 * tris, 'type': 'VEC3'}],
              'meshes': [{'primitives': [{'attributes': {'POSITION': 0}}]}] , 'nodes': [{'name': n, 'mesh': 0} for n in names]}
        if alpha:
            js['materials'] = [{'name': 'hair_cards', 'alphaMode': alpha}]
        raw = json.dumps(js).encode()
        raw += b' ' * (-len(raw) % 4)
        binc = pos + b' ' * (-len(pos) % 4)
        data = b'glTF' + struct.pack('<II', 2, 12 + 8 + len(raw) + 8 + len(binc)) + struct.pack('<II', len(raw), 0x4E4F534A) + raw + struct.pack('<II', len(binc), 0x004E4942) + binc
        f = Path(tempfile.mkdtemp()) / 'm.glb'
        f.write_bytes(data)
        return f

    def test_engine_checks_read_a_glb_without_blender(self):
        sys.path.insert(0, str(SKILL / "scripts"))
        import workshop
        _, err, _ = workshop.engine_check(self._glb(['Tshirt'], 21000), 'roblox', 'layered')
        self.assertTrue(any('20,000' in e for e in err))
        self.assertTrue(any('InnerCage' in e for e in err))
        _, err, _ = workshop.engine_check(self._glb(['Tshirt', 'Tshirt_InnerCage', 'Tshirt_OuterCage'], 10), 'roblox', 'layered')
        self.assertFalse([e for e in err if 'Cage' in e])
        _, err, warn = workshop.engine_check(self._glb(['rock-col'], 3, alpha='BLEND'), 'godot', 'prop')
        self.assertTrue(any('-col' in w for w in warn) and any('BLEND' in w for w in warn))

    def test_installer_copies_a_working_skill_without_network(self):
        with tempfile.TemporaryDirectory() as dest:
            out = subprocess.run([sys.executable, '-B', str(ROOT / 'tools' / 'install.py'), '--dest', dest], capture_output=True,
                                 text=True, encoding='utf-8', timeout=120)
            self.assertEqual(out.returncode, 0, out.stderr + out.stdout)
            self.assertTrue((Path(dest) / 'blender-workshop' / 'SKILL.md').is_file())
            again = subprocess.run([sys.executable, '-B', str(ROOT / 'tools' / 'install.py'), '--dest', dest], capture_output=True, text=True)
            self.assertNotEqual(again.returncode, 0)


@unittest.skipUnless(bpy, 'needs the bpy module or run inside Blender')
class ForgeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(SKILL / 'scripts'))
        import forge
        cls.forge = forge

    def test_every_preset_is_closed_grounded_and_in_one_piece(self):
        for name in sorted(PRESETS - {'humanoid'}):
            with self.subTest(name):
                self.forge.reset()
                self.forge.build(name)
                rep = self.forge.report(print_line=False)
                self.assertEqual(rep['min_z'], 0, rep)
                self.assertEqual(rep['loose_verts'], 0, rep)
                self.assertEqual(rep['issues'], [], rep)

    def test_fabrics_have_a_thread_structure(self):
        for fabric in ('cotton', 'denim', 'wool', 'linen', 'silk', 'velvet'):
            with self.subTest(fabric):
                self.forge.reset()
                m = self.forge.mat(fabric)
                kinds = {n.bl_idname for n in m.node_tree.nodes}
                self.assertIn('ShaderNodeBump', kinds)
                self.assertIn('ShaderNodeTexNoise', kinds)

    def test_rigged_figure_exports_with_weights(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.forge.run_spec({'make': [{'preset': 'mannequin', 'rig': True, 'shirt': 'wool'}], 'export': str(Path(tmp) / 'a.glb')})
            self.assertGreater((Path(tmp) / 'a.glb').stat().st_size, 10000)
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.gltf(filepath=str(Path(tmp) / 'a.glb'))
            self.assertTrue([o for o in bpy.data.objects if o.type == 'ARMATURE'])
            self.assertTrue([o for o in bpy.data.objects if o.type == 'MESH' and o.vertex_groups])

    def _assets(self):
        try:
            self.forge.ensure_assets()
        except Exception as exc:  # offline CI: the person tests need the CC0 base mesh once
            self.skipTest(f'human base mesh not available: {exc}')

    def test_person_is_anatomical_dressed_and_grounded(self):
        self._assets()
        self.forge.reset()
        self.forge.build('humanoid', gender=1, hair='short', beard='short', h=1.8)
        rep = self.forge.report(print_line=False)
        self.assertEqual(rep['issues'], [], rep)
        self.assertAlmostEqual(rep['size_m'][2], 1.8, delta=.03)
        self.assertEqual(rep['min_z'], 0, rep)
        names = {o.name for o in bpy.data.objects}
        self.assertTrue({'body', 'shirt', 'pants', 'shoesL', 'shoesR', 'hair', 'beard', 'eyeL', 'eyeR'} <= names, names)
        self.assertGreater(len(bpy.data.objects['hair'].data.curves), 10000)

    def test_person_cards_export_as_masked_alpha_and_strands_do_not_export(self):
        self._assets()
        import json
        import struct
        with tempfile.TemporaryDirectory() as tmp:
            self.forge.run_spec({'make': [{'preset': 'humanoid', 'hair_mode': 'cards', 'beard': 'short', 'rig': True}], 'export': str(Path(tmp) / 'p.glb')})
            data = (Path(tmp) / 'p.glb').read_bytes()
            doc = json.loads(data[20:20 + struct.unpack('<I', data[12:16])[0]])
            cards = [m for m in doc['materials'] if m['name'].endswith('_mat')]
            self.assertTrue(cards)
            for m in cards:
                self.assertEqual((m['alphaMode'], m.get('doubleSided')), ('MASK', True), m)
            self.assertTrue(doc.get('skins'))

    def test_spec_parts_and_report(self):
        rep = self.forge.run_spec({'parts': [{'kind': 'lathe', 'profile': [[0, 0], [.05, 0], [.08, .1], [.04, .2]], 'mat': 'ceramic'},
                                             {'kind': 'box', 'size': [.1, .1, .02], 'loc': [0, 0, .01], 'mat': 'steel', 'bevel': .003}]})
        self.assertEqual(rep['objects'], 2)
        self.assertAlmostEqual(rep['size_m'][2], .2, places=2)


if __name__ == '__main__':
    unittest.main()
