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
PRESETS = {'bottle', 'mug', 'table', 'chair', 'lantern', 'tree', 'house', 'car', 'humanoid', 'sword', 'plant', 'rocks'}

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

    def test_python_command_matches_platform(self):
        ns = runpy.run_path(str(WORKSHOP), run_name='workshop_under_test')
        self.assertEqual(ns['PY'], 'python' if os.name == 'nt' else 'python3')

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
        for name in sorted(PRESETS):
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
            self.forge.run_spec({'make': [{'preset': 'humanoid', 'rig': True, 'shirt': 'wool'}], 'export': str(Path(tmp) / 'a.glb')})
            self.assertGreater((Path(tmp) / 'a.glb').stat().st_size, 10000)
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.ops.import_scene.gltf(filepath=str(Path(tmp) / 'a.glb'))
            self.assertTrue([o for o in bpy.data.objects if o.type == 'ARMATURE'])
            self.assertTrue([o for o in bpy.data.objects if o.type == 'MESH' and o.vertex_groups])

    def test_spec_parts_and_report(self):
        rep = self.forge.run_spec({'parts': [{'kind': 'lathe', 'profile': [[0, 0], [.05, 0], [.08, .1], [.04, .2]], 'mat': 'ceramic'},
                                             {'kind': 'box', 'size': [.1, .1, .02], 'loc': [0, 0, .01], 'mat': 'steel', 'bevel': .003}]})
        self.assertEqual(rep['objects'], 2)
        self.assertAlmostEqual(rep['size_m'][2], .2, places=2)


if __name__ == '__main__':
    unittest.main()
