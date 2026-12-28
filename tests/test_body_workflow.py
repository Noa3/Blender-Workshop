"""Twist helpers, blinking, girths and parametric bodies: lookup, and the printed code run in Blender."""
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL = Path(os.environ.get('WORKSHOP_SKILL_DIR') or REPO / 'skills/blender-workshop')
CHAPTER = SKILL / 'references/figure-workflows.md'
TOPICS = ('twist-bones', 'blink-mix', 'tape-girth', 'parametric-body')
replay = runpy.run_path(str(REPO / 'tools/replay_lookup.py'))


class LookupTest(unittest.TestCase):
    def test_german_and_english_questions_open_the_topic(self):
        expected = {
            'twist-bones': ('How do I set up twist bones for the arm?', 'the wrist gets thin when turning the hand',
                            'Handgelenk wird dünn beim Drehen', 'Preserve Volume is missing in the engine'),
            'blink-mix': ('the blink closes too far during laughing', 'combine eye expressions',
                          'Blinzeln und Lachen zusammen', 'Beim Blinzeln stechen die Wimpern in die Wange'),
            'tape-girth': ('measure the circumference of a leg', 'Umfang messen am Modell', 'Brustumfang messen'),
            'parametric-body': ('anime base mesh', 'Anime Basiskörper', 'a body with body sliders'),
        }
        for topic, questions in expected.items():
            for question, (opened, near) in zip(questions, replay['answers'](SKILL, questions)):
                with self.subTest(question=question):
                    self.assertEqual(opened, topic, near)

    def test_neighboring_questions_keep_their_topic(self):
        questions = {'eye blink clipping': 'avatar-eye', 'forearm twist': 'pose-strain', 'candy wrapper': 'pose-strain',
                     'body measurements': 'human-proportions', 'treasure chest lid': None, 'model a tape measure': None}
        for (question, topic), (opened, _) in zip(questions.items(), replay['answers'](SKILL, list(questions))):
            with self.subTest(question=question):
                self.assertEqual(opened, topic)

    def test_questions_typed_before_the_topics_existed(self):
        rows = json.loads((REPO / 'docs/evidence/lookup-questions.json').read_text(encoding='utf-8'))['before_3_3']
        found = replay['answers'](SKILL, [row['q'] for row in rows])
        right = sum((opened or (near or [None])[0]) in row['accept'] for row, (opened, near) in zip(rows, found))
        self.assertGreaterEqual(right, 27)
        self.assertFalse([row['q'] for row, (opened, _) in zip(rows, found) if opened and opened not in row['accept']])

    def test_questions_of_the_reviewer(self):
        rows = json.loads((REPO / 'docs/evidence/lookup-questions.json').read_text(encoding='utf-8'))['review_3_3']
        found = replay['answers'](SKILL, [row['q'] for row in rows])
        right = sum((opened or (near or [None])[0]) in row['accept'] for row, (opened, near) in zip(rows, found))
        self.assertGreaterEqual(right, 21)
        self.assertLessEqual(sum(bool(opened) and opened not in row['accept'] for row, (opened, _) in zip(rows, found)), 1)


class ContentTest(unittest.TestCase):
    def section(self, topic):
        return CHAPTER.read_text(encoding='utf-8').split(f'<a name="{topic}"></a>')[1].split('<a name=')[0]

    def test_sections_carry_action_result_and_recovery(self):
        for topic in TOPICS:
            with self.subTest(topic=topic):
                for part in ('**Action:**', '**Pass:**', '**If it fails:**'):
                    self.assertEqual(self.section(topic).count(part), 1)

    def test_blink_divides_before_it_scales(self):
        # The reverse order lets all weights together reach 1.5 (docs/evidence/body_checks.py).
        self.assertIn("{letter} * (1 - z) / max(1, {total})", self.section('blink-mix'))

    def test_vrm_override_weakens_the_blink_not_the_expression(self):
        # VRMC_vrm-1.0, expressions.md, "blend details": SetBlinkWeight(blinkWeight * factor)
        text = self.section('blink-mix')
        self.assertIn('`overrideBlink` set to `blend` weakens the blink by the strength of the expression', text)
        self.assertIn('not both', text)

    def test_foreign_model_comes_with_its_terms(self):
        text = self.section('parametric-body')
        for words in ('Handing on the model itself is not allowed', 'credit', 'Model Data Terms'):
            self.assertIn(words, text)
        self.assertFalse([p for p in SKILL.rglob('*') if p.suffix in ('.glb', '.vrm', '.bin')])


@unittest.skipUnless(shutil.which('blender'), 'Blender is not installed')
class BlenderTest(unittest.TestCase):
    def test_printed_code_gives_the_quoted_numbers(self):
        env = runpy.run_path(str(SKILL / 'scripts/workshop.py'))['blender_env']('blender')
        run = subprocess.run(['blender', '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '3',
                              '-P', str(REPO / 'docs/evidence/body_checks.py'), '--', '--chapter', str(CHAPTER)],
                             env=env, capture_output=True, text=True, timeout=600)
        self.assertEqual(run.returncode, 0, run.stdout[-2000:] + run.stderr[-2000:])
        self.assertRegex(run.stdout, r'(?m)^BODY_CHECKS_OK \d')
        for line in ('TWIST mirrored rig: the other arm moves 0.0000 m before and 0.0000 m after', 'BLINK with 10 other keys: 22 drivers',
                     'BLINK on a face without some keys stops: True', 'DELIVERY of driven keys: modifier only False, face as child of the rig True',
                     'TAPE cylinder without a quarter 0.6126, open ends 2'):
            self.assertIn(line, run.stdout)


if __name__ == '__main__':
    unittest.main()
