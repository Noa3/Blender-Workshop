import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / 'skills/blender-workshop'


def cli(*args):
    return subprocess.run([sys.executable, '-B', *args], cwd=SKILL, capture_output=True, timeout=15)


VALID = {
    'name': 'sea-crate',
    'parts': [
        {'id': 'body', 'dims': [0.4, 0.3, 0.5], 'known_dims': 'published'},
        {'id': 'lid', 'dims': [0.4, 0.3, 0.04], 'known_dims': 'guessed:low', 'parent': 'body',
         'joint': {'type': 'hinge', 'axis': 'x', 'offset': [0.0, -0.15, 0.27]}},
    ],
    'facts': [{'what': 'overall height', 'value': 0.54, 'known': 'measured', 'source': 'caliper photo'}],
}


class BuildSpecTest(unittest.TestCase):
    def spec(self, mutate=lambda spec: None):
        payload = json.loads(json.dumps(VALID))
        mutate(payload)
        handle = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False)
        json.dump(payload, handle)
        handle.close()
        self.addCleanup(Path(handle.name).unlink)
        return handle.name

    def run_spec(self, path):
        return cli('scripts/buildspec.py', path)

    def test_valid_spec_passes_and_states_the_contract(self):
        run = self.run_spec(self.spec())
        self.assertEqual(run.returncode, 0, run.stdout)
        text = run.stdout.decode()
        self.assertIn('SPEC OK: sea-crate; parts=2 (joints=1)', text)
        self.assertIn('guessed=1', text)
        self.assertIn('fixed seed', text)

    def test_output_is_deterministic(self):
        path = self.spec(lambda s: s['parts'].append(
            {'id': 'rope', 'dims': [0.02, 0.02, 0.4], 'known_dims': 'derived'}))
        first, second = self.run_spec(path).stdout, self.run_spec(path).stdout
        self.assertEqual(first, second)

    def test_problems_name_the_place_and_a_fix(self):
        cases = {
            lambda s: s['parts'][0].update(dims=[0.4, -0.3, 0.5]): 'part \'body\'.dims',
            lambda s: s['parts'][1].update(known_dims='vibes'): 'part \'lid\'.known_dims',
            lambda s: s['parts'][1].update(known_dims='guessed'): 'part \'lid\'.known_dims',
            lambda s: s['parts'][1].update(parent='hull'): 'part \'lid\'.parent: \'hull\' is not a listed part',
            lambda s: s['facts'][0].pop('source'): 'fact[0].source',
            lambda s: s['parts'][1]['joint'].pop('axis'): 'joint.axis',
            lambda s: s['parts'][0].update(parent='body'): 'cannot contain itself',
            lambda s: s.update(extra=1): 'spec key \'extra\'',
        }
        for mutate, expected in cases.items():
            with self.subTest(expected=expected):
                run = self.run_spec(self.spec(mutate))
                text = run.stdout.decode()
                self.assertEqual(run.returncode, 1)
                self.assertIn('problem: ', text)
                self.assertIn(expected, text)
                self.assertIn('; fix:', text)

    def test_parent_cycle_is_reported_once_per_loop(self):
        def loop(spec):
            spec['parts'][0]['parent'] = 'lid'
        run = self.run_spec(self.spec(loop))
        self.assertEqual(run.returncode, 1)
        self.assertIn('cycle', run.stdout.decode())

    def test_broken_json_and_missing_file_exit_two(self):
        missing = cli('scripts/buildspec.py', 'definitely-missing.json')
        self.assertEqual(missing.returncode, 2)
        self.assertIn('was not found', missing.stderr.decode())
        handle = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False)
        handle.write('{"name": ')
        handle.close()
        self.addCleanup(Path(handle.name).unlink)
        broken = self.run_spec(handle.name)
        self.assertEqual(broken.returncode, 2)
        self.assertIn('line 1', broken.stderr.decode())


class ConceptRoutingTest(unittest.TestCase):
    def test_new_concepts_route_in_both_languages(self):
        cases = [
            (('find', '--', 'die', 'grösse', 'ist', 'nur', 'geraten'), 'build-spec'),
            (('find', '--', 'the', 'agent', 'guessed', 'the', 'size'), 'build-spec'),
            (('find', '--', 'skript', 'fertig', 'aber', 'unbewiesen'), 'critic-loop'),
            (('find', '--', 'quality', 'loop'), 'critic-loop'),
        ]
        for argv, expected in cases:
            with self.subTest(query=' '.join(argv)):
                run = cli('scripts/workshop.py', *argv)
                self.assertEqual(run.returncode, 0, run.stderr.decode())
                self.assertIn(f'Section: {expected} |', run.stdout.decode())

    def test_sections_resolve_without_foreign_sources(self):
        for anchor in ('build-spec', 'critic-loop'):
            with self.subTest(anchor=anchor):
                run = cli('scripts/workshop.py', 'section', anchor)
                self.assertEqual(run.returncode, 0)
                body = run.stdout.decode()
                self.assertLess(len(body), 3800)
                self.assertNotIn('### Sources', body)
                self.assertIn('If it fails', body)


if __name__ == '__main__':
    unittest.main()
