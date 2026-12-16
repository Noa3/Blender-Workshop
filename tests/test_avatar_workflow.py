"""Exercise the public CLI, not internal ranking functions."""
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / 'skills/blender-workshop'


def invoke(*args, env=None):
    return subprocess.run([sys.executable, '-B', 'scripts/workshop.py', *args], cwd=SKILL,
                          text=True, capture_output=True, timeout=30, env=env)


class BlenderEnvironmentTest(unittest.TestCase):
    @unittest.skipUnless(sys.platform.startswith('linux'), 'Linux distribution build isolation')
    def test_probe_prefers_interpreter_next_to_distribution_blender(self):
        with tempfile.TemporaryDirectory() as folder:
            exe = Path(folder) / 'blender'
            exe.write_text(f'#!{sys.executable}\nimport os, json, shutil\n'
                           'print("WORKSHOP_CAPS " + json.dumps([shutil.which("python3"), '
                           'os.getenv("PYTHONPATH"), os.getenv("VIRTUAL_ENV"), os.getenv("LANG"), '
                           'os.getenv("UNRELATED_HOST_SETTING")]))\n')
            exe.chmod(0o755)
            expected = Path(folder) / 'python3'
            expected.symlink_to(sys.executable)
            env = dict(os.environ, PYTHONPATH='unrelated', VIRTUAL_ENV='unrelated', LANG='C',
                       UNRELATED_HOST_SETTING='do not forward')
            probe = invoke('caps', '--exe', str(exe), '--json', env=env)
            self.assertEqual(probe.returncode, 0, probe.stderr)
            self.assertEqual(json.loads(probe.stdout), [str(expected), None, None, 'C', None])


class RegistrationTest(unittest.TestCase):
    def setUp(self):
        # Same face, different crop and resolution. Both images use pixel coordinates, y down.
        self.job: dict = {'source': 'approved front', 'candidate': 'take-3 front', 'span_mm': 60,
                    'reference_px': [[20, 40], [70, 40]], 'render_px': [[30, 60], [130, 60]],
                    'checks': [{'feature': 'jaw tip', 'owner': 'skin', 'ref_px': [45, 110],
                                'got_px': [80, 200], 'tolerance_mm': 2},
                               {'feature': 'fringe', 'owner': 'hair', 'ref_px': [80, 50],
                                'got_px': [150, 80], 'tolerance_mm': 2}]}

    def measure(self, code):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'front.json'
            path.write_text(json.dumps(self.job))
            result = invoke('fit', str(path), '--json')
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        if code == 2:
            self.assertIn('Invalid fit', result.stderr)
            return
        return json.loads(result.stdout)

    def test_crop_and_resolution_do_not_change_likeness(self):
        report = self.measure(0)
        self.assertEqual(report['mm_per_px'], [1.2, 0.6])
        self.assertEqual(report['checks'][0]['reference_mm'], [0, -84])
        self.assertEqual([c['delta_mm'] for c in report['checks']], [[0, 0], [0, 0]])

    def test_catch_mirrored_asymmetry_and_vertical_drift(self):
        self.job['checks'][1]['got_px'] = [10, 90]
        report = self.measure(1)
        row = report['checks'][1]
        self.assertEqual(row['owner'], 'hair')
        self.assertEqual(row['delta_mm'], [-84, -6])
        self.assertEqual(row['status'], 'outside')

    def test_vertical_anchor_for_full_figure(self):
        self.job.update(reference_px=[[45, 40], [45, 90]], render_px=[[80, 60], [80, 160]])
        self.assertEqual(self.measure(0)['checks'][0]['reference_mm'], [0, -54])

    def test_subpixel_precision_is_not_a_pass(self):
        self.job['checks'][0]['tolerance_mm'] = 0.1
        self.assertEqual(self.measure(1)['checks'][0]['status'], 'unresolved')

    def test_two_registration_points_cannot_validate_themselves(self):
        self.job['checks'] = [dict(self.job['checks'][0], ref_px=[20, 40], got_px=[30, 60])]
        self.measure(2)

    def test_reject_ambiguous_axis_and_invalid_types(self):
        self.job['render_px'] = [[30, 60], [30, 160]]
        self.measure(2)
        self.job['render_px'] = [[30, 60], [130, 60]]
        self.job['checks'][0]['ref_px'] = [False, 1]
        self.measure(2)

    def test_do_not_fit_an_ambiguous_frame(self):
        for bad in ({'checks': []}, {'span_mm': True}, {'reference_px': [[5, 6], [5, 6]]},
                    {'render_px': [[130, 60], [30, 60]]}, {'span_mm': float('nan')},
                    {'render_px': [[30, 70], [130, 60]]}, {'checks': [dict(self.job['checks'][0], owner='')]},
                    {'checks': self.job['checks'] * 2}):
            with self.subTest(bad=bad):
                previous = self.job
                self.job = dict(previous, **bad)
                self.measure(2)
                self.job = previous


@unittest.skipUnless(shutil.which('blender'), 'Blender needed for saved-scene probe')
class KeyAuditTest(unittest.TestCase):
    def test_native_sweep_and_broken_controls(self):
        with tempfile.TemporaryDirectory() as folder:
            scene = Path(folder) / 'face with spaces.blend'
            env = runpy.run_path(str(SKILL / 'scripts/workshop.py'))['blender_env']('blender')
            build = '''
import bpy, sys
o = bpy.context.active_object
o.shape_key_add(name='Basis')
k = o.shape_key_add(name='jawOpen', from_mix=False)
k.data[0].co.z -= 0.25
k.value = 0.75
o.shape_key_add(name='empty', from_mix=False)
o.shape_key_add(name='masked', from_mix=False).data[1].co.x += 1
group = o.vertex_groups.new(name='nose')
group.add([3], 1, 'REPLACE')  # real weight data, but excludes the moved vertex (1)
o.data.shape_keys.key_blocks['masked'].vertex_group = group.name
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
'''
            subprocess.run(['blender', '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '3',
                            '--python-expr', build, '--', str(scene)], env=env, check=True,
                           capture_output=True, timeout=30)
            before = scene.read_bytes()
            good = invoke('keys', str(scene), 'Cube', '--key', 'jawOpen', '--json')
            self.assertEqual(good.returncode, 0, good.stderr)
            self.assertEqual(json.loads(good.stdout)['keys']['jawOpen']['max_delta'],
                             [0, 0.0625, 0.125, 0.1875, 0.25])
            bad = invoke('keys', str(scene), 'Cube', '--key', 'empty', '--key', 'missing', '--key', 'masked')
            self.assertEqual(bad.returncode, 1, bad.stderr)
            for name in ('empty', 'missing', 'masked'):
                self.assertIn(f'FAIL {name}:', bad.stdout)
            profile = invoke('keys', str(scene), 'Cube', '--arkit', '--json')
            self.assertEqual(profile.returncode, 1, profile.stderr)
            rows = json.loads(profile.stdout)['keys']
            self.assertEqual(len(rows), 52)
            self.assertEqual(sum(v['status'] == 'pass' for v in rows.values()), 1)
            self.assertEqual(scene.read_bytes(), before)


class AvatarRouteTest(unittest.TestCase):
    def test_brief_and_diagnostic_are_different_requests(self):
        for text, section in (
            ('3D VTuber with ARKit facial rig and spring bones from reference drawings', 'avatar-production'),
            ('3D VTuber mit ARKit und Spring Bones aus Referenzbildern', 'avatar-production'),
            ('VRM avatar spring bones hair clips through shoulder', 'avatar-springs'),
            ('VTuber ARKit eye blink clipping', 'avatar-eye'),
            ('VTuber avatar shading', 'soft-vrm'),
        ):
            with self.subTest(text=text):
                result = invoke('find', '--', text)
                self.assertTrue(result.stdout.startswith(f'Section: {section} |'), result.stdout[:110])

    def test_queries_reach_action_pass_and_recovery(self):
        cases = {
            'avatar-production': ['VTuber aus Referenzbildern erstellen', 'rigged 3D VTuber from concept art',
                                  'build a production ready VRM avatar'],
            'avatar-fit': ['match reference proportions', 'Gesicht passt nicht zur Vorlage', 'silhouette overlay'],
            'avatar-keys': ['arkit blendshapes facial rig shape keys', 'leere Shape Keys prüfen',
                            'blendshapes change rest pose'],
            'avatar-eye': ['Anime Augen Lider durchdringen beim Blinzeln', 'eyelid clipping', 'iris travel'],
            'avatar-springs': ['long anime hair strands spring bones', 'VRM spring bones',
                               'Haare gehen durch Schulter', 'hair looks like a cape'],
            'avatar-tailoring': ['Kleidung zu breit Taille Ärmel', 'coat sleeves too wide', 'clothes clipping'],
            'avatar-revision': ['stale render', 'falsche Basis beim Zusammenbau', 'stale sidecar'],
        }
        for name, queries in cases.items():
            for query in queries:
                with self.subTest(query=query):
                    result = invoke('find', '--profile', 'production', '--target', 'godot', '--', query)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertTrue(result.stdout.startswith(f'Section: {name} |'), result.stdout[:140])
                    for label in ('**Action:**', '**Pass:**', '**If it fails:**'):
                        self.assertIn(label, result.stdout)
