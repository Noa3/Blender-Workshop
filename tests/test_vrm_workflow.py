"""VRM export, MToon and live programs: lookup, and the printed code run in Blender with the VRM add-on."""
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL = Path(os.environ.get('WORKSHOP_SKILL_DIR') or REPO / 'skills/blender-workshop')
replay = runpy.run_path(str(REPO / 'tools/replay_lookup.py'))


class LookupTest(unittest.TestCase):
    def test_questions_open_the_topic(self):
        expected = {
            'vrm-export': ('export the character as VRM', 'Figur aus Blender als VRM exportieren', 'the clothes are missing in the VRM', 'in der VRM fehlen die Haare'),
            'avatar-receivers': ('Perfect Sync in VMagicMirror', 'which format does VTuber software need', 'welches Format braucht mein VTuber-Programm', 'avatar for TalkingHead'),
            'vrm-spring-chain': ('Zopfende bleibt steif in VRM', 'hair does not swing in the VRM', 'VRM Haare schwingen nicht'),
            'soft-vrm': ('mtoon', 'vrm'), 'face-capture': ('mediapipe', 'webcam mimik'), 'avatar-springs': ('VRM spring bones',),
        }
        for topic, questions in expected.items():
            for question, (opened, near) in zip(questions, replay['answers'](SKILL, questions)):
                with self.subTest(question=question):
                    self.assertEqual(opened, topic, near)

    def test_questions_of_the_reviewer(self):
        rows = json.loads((REPO / 'docs/evidence/lookup-questions.json').read_text(encoding='utf-8'))['review_3_6']
        found = replay['answers'](SKILL, [row['q'] for row in rows])
        first = [opened or (near or [None])[0] for opened, near in found]
        self.assertGreaterEqual(sum(topic in row['accept'] for row, topic in zip(rows, first) if row['accept']), 22)
        self.assertLessEqual(sum(bool(opened) and opened not in row['accept'] for row, (opened, _) in zip(rows, found)), 1)

    def test_sections_carry_action_result_and_recovery(self):
        for topic, chapter in {'vrm-export': 'game-assets', 'vrm-spring-chain': 'game-assets', 'avatar-receivers': 'game-assets', 'soft-vrm': 'character-surfaces'}.items():
            section = (SKILL / f'references/{chapter}.md').read_text(encoding='utf-8').split(f'<a name="{topic}"></a>')[1].split('<a name=')[0]
            with self.subTest(topic=topic):
                for part in ('**Action:**', '**Pass:**', '**If it fails:**'):
                    self.assertEqual(section.count(part), 1)
                compile(re.search(r'```python\n(.*?)```', section, re.S)[1], topic, 'exec')


@unittest.skipUnless(shutil.which('blender'), 'Blender is not installed')
class PrintedCodeTest(unittest.TestCase):
    def test_printed_code_in_blender(self):
        env = runpy.run_path(str(SKILL / 'scripts/workshop.py'))['blender_env']('blender')
        env.update({k: v for k, v in os.environ.items() if k == 'BLENDER_USER_RESOURCES'})
        run = subprocess.run(['blender', '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1', '-P', str(REPO / 'docs/evidence/vrm_checks.py'),
                              '--', '--references', str(SKILL / 'references')], env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600)
        if 'VRM_CHECKS_SKIPPED' in run.stdout:
            if os.environ.get('WORKSHOP_NEEDS_VRM'):
                self.fail('The VRM add-on should be installed here')
            self.skipTest('The VRM add-on is not installed')
        self.assertEqual(run.returncode, 0, run.stdout[-2000:] + run.stderr[-2000:])
        for line in ('8 of 18 presets empty', 'one per lock after renaming', 'fourteen wrong set-ups refused', 'MASK with its threshold kept, twelve materials refused', '46 of 52', 'VRM_CHECKS_OK'):
            self.assertIn(line, run.stdout)


if __name__ == '__main__':
    unittest.main()
