import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest


# WORKSHOP_SKILL_DIR lets a mutation run point these tests at a modified copy.
SKILL = Path(os.environ.get('WORKSHOP_SKILL_DIR') or Path(__file__).resolve().parents[1] / 'skills/blender-workshop')


def cli(*args):
    return subprocess.run([sys.executable, '-B', 'scripts/workshop.py', *args], cwd=SKILL,
                          capture_output=True, text=True, timeout=60)


VALID = {
    'name': 'sea-crate', 'kind': 'documented',
    'parts': [
        {'id': 'body', 'dims': [0.4, 0.3, 0.5], 'key': True, 'size': 'verified', 'shape': 'traced',
         'source': {'size': 'maker sheet SC-40, p.2', 'shape': 'front elevation 1:10'}},
        {'id': 'lid', 'dims': [0.4, 0.3, 0.04], 'parent': 'body', 'size': 'inferred:seen',
         'shape': 'inferred:designed', 'source': 'photo IMG_2041',
         'joint': {'type': 'hinge', 'axis': 'x', 'offset': [0, -0.15, 0.27], 'limits': [0, 110]}},
    ],
    'facts': [{'what': 'overall height', 'value': 0.54, 'known': 'user', 'source': 'owner caliper'}],
}


class SpecTest(unittest.TestCase):
    def write(self, payload=None, raw=None):
        handle = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8')
        handle.write(raw if raw is not None else json.dumps(payload))
        handle.close()
        self.addCleanup(Path(handle.name).unlink)
        return handle.name

    def mutated(self, change):
        payload = json.loads(json.dumps(VALID))
        change(payload)
        return self.write(payload)

    def test_valid_spec_reports_marks_and_a_stable_hash(self):
        path = self.write(VALID)
        first, second = cli('spec', path), cli('spec', path)
        self.assertEqual(first.returncode, 0, first.stdout)
        self.assertEqual(first.stdout, second.stdout)
        lines = first.stdout.splitlines()
        self.assertEqual(lines[0], 'SPEC OK: sea-crate · documented · parts 2 · joints 1 · key 1')
        self.assertIn('verified 1', lines[1])
        self.assertIn('seen 1', lines[1])
        self.assertIn('traced 1', lines[2])
        self.assertRegex(lines[3], r'^spec_sha256 [0-9a-f]{64}$')
        reordered = self.write(raw=json.dumps(VALID, sort_keys=True, indent=4))
        self.assertEqual(cli('spec', reordered).stdout.splitlines()[3], lines[3], 'key order must not change the hash')
        changed = self.mutated(lambda s: s['parts'][1]['dims'].__setitem__(2, 0.05))
        self.assertNotEqual(cli('spec', changed).stdout.splitlines()[3], lines[3])

    def test_each_review_gap_is_a_reported_problem(self):
        cases = {
            'bool size': (lambda s: s['parts'][0]['dims'].__setitem__(0, True), "part 'body'.dims"),
            'bool fact': (lambda s: s['facts'][0].update(value=True), 'fact[0].value'),
            'claim without source': (lambda s: s['parts'][0].pop('source'), "part 'body'.source: size verified"),
            'placeholder source': (lambda s: s['parts'][1].update(source='TBD'), "part 'lid'.source: size inferred:seen"),
            'root joint': (lambda s: s['parts'][1].pop('parent'), "part 'lid'.joint: a joint moves a part"),
            'unknown parent': (lambda s: s['parts'][1].update(parent='hull'), "'hull' is not a listed part"),
            'bad limits': (lambda s: s['parts'][1]['joint'].update(limits=[90, 10]), 'joint.limits'),
            'old vocabulary': (lambda s: s['parts'][0].update(size='published'), "part 'body'.size: 'published'"),
            'decorative fact': (lambda s: s['facts'][0].update(known='decorative'), 'fact[0].known'),
            'missing kind': (lambda s: s.pop('kind'), 'spec.kind'),
            'unknown key': (lambda s: s.update(extra=1), "spec key 'extra'"),
            'documented guess': (lambda s: s['parts'][0].update(size='inferred:designed'),
                                 'documented key part needs verified, user or traced size'),
            'documented without key': (lambda s: s['parts'][0].pop('key'), 'documented needs key parts'),
            'traced without scale': (lambda s: (s['parts'][0].update(size='inferred:designed'), s.update(kind='approximate'),
                                                s['facts'][0].update(known='inferred:described', source='brief')),
                                     'traced parts need a scale'),
        }
        for name, (change, expected) in cases.items():
            with self.subTest(case=name):
                run = cli('spec', self.mutated(change))
                self.assertEqual(run.returncode, 1, run.stdout)
                self.assertIn(expected, run.stdout)
                self.assertTrue(all(line.startswith('problem: ') and '; fix: ' in line
                                    for line in run.stdout.splitlines()), run.stdout)

    def test_a_parent_loop_is_reported_once_and_feeders_are_not_blamed(self):
        def loop(spec):
            spec['kind'] = 'approximate'
            spec['parts'][0]['parent'] = 'lid'
            spec['parts'].append({'id': 'rope', 'dims': [0.02, 0.02, 0.4], 'parent': 'lid',
                                  'size': 'inferred:designed', 'shape': 'inferred:designed'})
        run = cli('spec', self.mutated(loop))
        cycles = [line for line in run.stdout.splitlines() if 'parent cycle' in line]
        self.assertEqual(len(cycles), 1, run.stdout)
        self.assertNotIn('rope', cycles[0])

    def test_unusable_files_exit_two_with_a_location(self):
        for raw, expected in (('{"name": ', 'line 1'), ('{"name": "a", "name": "b"}', 'duplicate key'),
                              ('{"parts": [{"dims": [NaN, 1, 1]}]}', 'non-finite')):
            with self.subTest(raw=raw):
                run = cli('spec', self.write(raw=raw))
                self.assertEqual(run.returncode, 2)
                self.assertIn(expected, run.stderr)
        missing = cli('spec', 'definitely-missing.json')
        self.assertEqual(missing.returncode, 2)
        self.assertIn('was not found', missing.stderr)


FAKE_CAPS = {
    'version': '4.5.17', 'build': 'abc123', 'python': '3.11.11',
    'engines': ['BLENDER_EEVEE_NEXT', 'CYCLES', 'BLENDER_WORKBENCH'], 'cycles_devices': ['CPU'],
    'view_transforms': ['AgX', 'Standard'], 'compositor': 'scene_node_tree', 'composite_node': True,
    'principled_inputs': ['Base Color', 'Subsurface Weight'], 'subsurface_methods': ['BURLEY', 'RANDOM_WALK'],
    'material_use_nodes': True,
    'mesh': {'normals_split_custom_set': True, 'use_auto_smooth': False, 'corner_normals': True, 'color_attributes': True},
    'nodes': {'ShaderNodeRaycast': False, 'ShaderNodeShaderToRGB': True, 'GeometryNodeSetMeshNormal': False,
              'GreasePencilLineartModifier': True, 'LineartGpencilModifier': False},
    'freestyle': True, 'gltf_exporter': '4.5.48',
}


class CapsTest(unittest.TestCase):
    def fake(self, body):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder)
        exe = folder / 'blender'
        exe.write_text(f'#!{sys.executable}\nimport sys\n{body}\n', encoding='utf-8')
        exe.chmod(exe.stat().st_mode | stat.S_IXUSR)
        return str(exe)

    @unittest.skipIf(os.name == 'nt', 'uses a script as stand-in for Blender')
    def test_probe_record_becomes_a_short_decision_summary(self):
        exe = self.fake(f"print('noise'); print('WORKSHOP_CAPS ' + {json.dumps(json.dumps(FAKE_CAPS))})")
        run = cli('caps', '--exe', exe)
        self.assertEqual(run.returncode, 0, run.stderr)
        text = run.stdout
        self.assertIn('EEVEE id: BLENDER_EEVEE_NEXT', text)
        self.assertIn('Compositor output: Composite node in scene.node_tree', text)
        self.assertIn('Thin Wall no', text)
        self.assertIn('Shader Raycast no', text)
        self.assertTrue(text.rstrip().endswith('Filter lookups with: --blender 4.5'))
        self.assertLess(len(text), 1100)
        raw = cli('caps', '--exe', exe, '--json')
        self.assertEqual(json.loads(raw.stdout), FAKE_CAPS)

    @unittest.skipIf(os.name == 'nt', 'uses a script as stand-in for Blender')
    def test_a_failed_probe_is_an_error_not_a_summary(self):
        exe = self.fake("sys.stderr.write('Traceback: boom\\n'); sys.exit(3)")
        run = cli('caps', '--exe', exe)
        self.assertEqual(run.returncode, 2)
        self.assertIn('Probe failed (exit 3)', run.stderr)
        self.assertEqual(run.stdout, '')
        crashed_after_record = self.fake(
            f"print('WORKSHOP_CAPS ' + {json.dumps(json.dumps(FAKE_CAPS))}); sys.exit(139)")
        late = cli('caps', '--exe', crashed_after_record)
        self.assertEqual(late.returncode, 2, 'a build that crashes after printing is not a clean probe')
        self.assertIn('Probe failed (exit 139)', late.stderr)

    @unittest.skipUnless(shutil.which('blender'), 'no Blender on PATH')
    def test_real_blender_reports_its_own_version(self):
        run = cli('caps', '--json')
        self.assertEqual(run.returncode, 0, run.stderr)
        record = json.loads(run.stdout)
        self.assertRegex(record['version'], r'^\d+\.\d+')
        self.assertIn('CYCLES', record['engines'])
        self.assertEqual(sum(e.startswith('BLENDER_EEVEE') for e in record['engines']), 1)


class ConceptRoutingTest(unittest.TestCase):
    def test_new_entries_route_in_both_languages(self):
        cases = [
            (('find', '--', 'die', 'grösse', 'ist', 'nur', 'geraten'), 'build-spec'),
            (('find', '--', 'the', 'agent', 'guessed', 'the', 'size'), 'build-spec'),
            (('find', '--', 'skript', 'fertig', 'aber', 'unbewiesen'), 'critic-loop'),
            (('find', '--', 'quality', 'loop'), 'critic-loop'),
            (('find', '--', 'enum', 'BLENDER_EEVEE_NEXT', 'not', 'found'), 'version-compat'),
            (('find', '--', 'welche', 'blender', 'version', 'kann', 'was'), 'version-compat'),
        ]
        for argv, expected in cases:
            with self.subTest(query=' '.join(argv)):
                run = cli(*argv)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertIn(f'Section: {expected} |', run.stdout)

    def test_sections_resolve_without_foreign_sources(self):
        for anchor in ('build-spec', 'critic-loop', 'version-compat'):
            with self.subTest(anchor=anchor):
                run = cli('section', anchor)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertLess(len(run.stdout), 3800)
                self.assertNotIn('### Sources', run.stdout)
                self.assertIn('If it fails', run.stdout)


if __name__ == '__main__':
    unittest.main()
