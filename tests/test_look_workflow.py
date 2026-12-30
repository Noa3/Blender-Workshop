"""Haze, wet ground, water depth, repeats, window rooms and tracks: lookup and the printed code run in Blender."""
import json
import os
from pathlib import Path
import runpy
import shutil
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL = Path(os.environ.get('WORKSHOP_SKILL_DIR') or REPO / 'skills/blender-workshop')
TOPICS = {'outdoor-air': 'lighting', 'wet-ground': 'materials', 'water-depth': 'materials', 'tile-repeat': 'materials',
          'window-rooms': 'materials', 'ground-tracks': 'living-worlds'}
answers = runpy.run_path(str(REPO / 'tools/replay_lookup.py'))['answers']
blender = runpy.run_path(str(REPO / 'tests/test_scan_workflow.py'))['blender']


class LookupTest(unittest.TestCase):
    def test_german_and_english_questions_open_the_topic(self):
        expected = {
            'outdoor-air': ('the sun is gone since I added fog', 'Luftperspektive in einer Landschaft'),
            'light-shafts': ('god rays through a window', 'Sonnenstrahlen im Wald'),
            'wet-ground': ('wet street at night', 'Pfützen auf der Straße'),
            'water-depth': ('water color by depth', 'Uferschaum an den Felsen'),
            'tile-repeat': ('the texture repeats all over the ground', 'die Textur wiederholt sich auf dem Boden'),
            'window-rooms': ('interior mapping for a facade', 'Räume hinter Fenstern ohne Modell'),
            'ground-tracks': ('footprints behind the character', 'Spuren im Schnee'),
        }
        for topic, questions in expected.items():
            for question, (opened, near) in zip(questions, answers(SKILL, questions)):
                with self.subTest(question=question):
                    self.assertEqual(opened, topic, near)

    def test_neighboring_questions_keep_their_topic(self):
        questions = {'parallax occlusion': 'parallax-game-delivery', 'real texture size': 'texture-real-size', 'procedural texture': 'material-textures',
                     'floor tiles': 'floor-layouts', 'real terrain': 'real-terrain', 'the footprint of the building': None,
                     'the windows of the train do not open': None, 'water bottle with a label': None, 'the room is too dark': None,
                     'simulate a river': None, 'dry the hair after a swim': None}
        for (question, topic), (opened, _) in zip(questions.items(), answers(SKILL, list(questions))):
            with self.subTest(question=question):
                self.assertNotIn(opened, {*TOPICS, 'light-shafts'})
                if topic:
                    self.assertEqual(opened, topic)

    def test_questions_asked_before_the_topics_existed(self):
        rows = json.loads((REPO / 'docs/evidence/lookup-questions.json').read_text(encoding='utf-8'))['before_3_8']
        found = answers(SKILL, [row['q'] for row in rows])
        named = [(row, opened or (near or [None])[0]) for row, (opened, near) in zip(rows, found) if row['accept']]
        self.assertGreaterEqual(sum(first in row['accept'] for row, first in named), 24)
        self.assertFalse([row['q'] for row, (opened, _) in zip(rows, found) if opened in {*TOPICS, 'light-shafts'} and opened not in row['accept']])

    def test_whole_sentences_of_a_reviewer(self):
        rows = json.loads((REPO / 'docs/evidence/lookup-questions.json').read_text(encoding='utf-8'))['review_3_8']
        found = answers(SKILL, [row['q'] for row in rows])
        for row, (opened, near) in zip(rows, found):
            with self.subTest(question=row['q']):
                if row['accept']:
                    self.assertIn(opened or (near or [None])[0], row['accept'])
                else:
                    self.assertIsNone(opened)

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
        run = blender(REPO / 'docs/evidence/look_checks.py', '--references', SKILL / 'references')
        self.assertEqual(run.returncode, 0, run.stdout[-2000:] + run.stderr[-2000:])
        for line in ('LOOK_CHECKS_OK', 'none 0.33, World 0.00, box 0.32', 'at 10, 15, 45 degrees: 5.67 3.73 1.00; soft tip 0.15 m and 0.84 m',
                     'puddles on 50% of flat ground', 'roughness 0.02 and 0.20', 'light left on the ground at 40 and 10 degrees', '0.02, 0.2, 0.35: 1.0 2.8 3.1', 'down and up: 0.41 0.82 0.90',
                     'plain 1.00, turned 0.13, shifted 0.25', 'turned 2.7, shifted 0.9; contrast 0.94', 'whole bricks 0.0%', 'within 0.0014',
                     'rim 2.8 cm high the track is 5.4 cm deep', '22 frames later 1.0 cm, 64 later 0.0 cm'):
            self.assertIn(line, run.stdout)


if __name__ == '__main__':
    unittest.main()
