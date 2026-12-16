import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
BLENDER = os.environ.get('BLENDER') or shutil.which('blender') or ''
blender_env = runpy.run_path(str(ROOT / 'skills/blender-workshop/scripts/workshop.py'))['blender_env']


def run_blender(script, *args):
    return subprocess.run([BLENDER, '--background', '--factory-startup', '--disable-autoexec',
                           '--threads', '2', '--python-exit-code', '1', '--python', str(ROOT / script),
                           *(['--', *args] if args else [])],
                          capture_output=True, text=True, timeout=60, cwd=ROOT, env=blender_env(BLENDER))


@unittest.skipUnless(BLENDER, 'Blender is not installed; set BLENDER to run native fixtures')
class NativeExamplesTest(unittest.TestCase):
    def test_path_exclusion_holds_across_seeds_and_unmasked_control_fails_it(self):
        run = run_blender('examples/production/scatter.py')
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        lines = [line for line in run.stdout.splitlines() if line.startswith('SCATTER_EXCLUSION ')]
        self.assertEqual(len(lines), 1, run.stdout)
        proof = json.loads(lines[0].split(' ', 1)[1])
        self.assertEqual([case['seed'] for case in proof['masked']], [4, 19])
        for case in proof['masked']:
            self.assertGreater(case['bed_count'], 0)
            self.assertEqual(case['path_count'], 0)
            self.assertGreaterEqual(case['min_spacing'], 0.32 - 1e-5)
        self.assertNotEqual(proof['masked'][0]['positions'], proof['masked'][1]['positions'])
        self.assertGreater(proof['unmasked']['path_count'], 0)

    def test_deformation_example_measures_from_zero_shape_key_weight(self):
        with TemporaryDirectory(prefix='workshop-deform-') as work:
            output = Path(work) / 'technical'
            run = run_blender('skills/blender-workshop/scripts/deformation.py', str(output))
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            proof = json.loads((output / 'metrics.json').read_text(encoding='utf-8'))
            self.assertAlmostEqual(proof['shape_key_lift'], 0.15, places=4)
            self.assertGreater(proof['fk_tip_travel'], 0.7)
            self.assertLessEqual(proof['fk_root_travel'], 1e-5)

    def test_expression_corrective_keeps_its_reference_shape_inactive(self):
        run = run_blender('skills/blender-workshop/scripts/probe_expression.py')
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        line = next(line for line in run.stdout.splitlines() if line.startswith('LID_PROBE '))
        proof = json.loads(line.split(' ', 1)[1])
        self.assertLess(proof['uncorrected_combo_center_mm'], 0)
        self.assertGreater(proof['smallest_corrected_gap_mm'], 0)
        self.assertLess(proof['solo_control_change_mm'], 0.001)
