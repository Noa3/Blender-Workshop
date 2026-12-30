"""Planted feet, IK and FK, flipped rotations: lookup, the feet command on known walks, and the printed code run in Blender."""
import json
from math import cos, pi, sin
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL = Path(os.environ.get('WORKSHOP_SKILL_DIR') or REPO / 'skills/blender-workshop')
CHAPTER = SKILL / 'references/motion.md'
TOPICS = ('planted-foot', 'ik-fk-switch', 'rotation-flip')
replay = runpy.run_path(str(REPO / 'tools/replay_lookup.py'))


def cli(*args):
    return subprocess.run([sys.executable, '-B', 'scripts/workshop.py', *map(str, args)], cwd=SKILL, capture_output=True, text=True, encoding='utf-8', timeout=300)


def evidence(*args):
    env = runpy.run_path(str(SKILL / 'scripts/workshop.py'))['blender_env']('blender')
    return subprocess.run(['blender', '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1', '-P', str(REPO / 'docs/evidence/motion_checks.py'),
                           '--', '--chapter', str(CHAPTER), *map(str, args)], env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600)


class LookupTest(unittest.TestCase):
    def test_questions_open_the_topic(self):
        expected = {
            'planted-foot': ('foot sliding', 'the feet slide when my character walks', 'Füße rutschen beim Laufen', 'die Figur gleitet beim Laufen über den Boden'),
            'ik-fk-switch': ('how do I switch from IK to FK', 'zwischen IK und FK umschalten', 'the arm jumps when I change the IK influence'),
            'rotation-flip': ('quaternion flip', 'gimbal lock', 'der Arm dreht sich zwischen zwei Keyframes falsch herum'),
            'human-retarget': ('mocap retarget', 'feet slide after transferring mocap'), 'mesh-intake': ('flipped normals', 'umgedrehte Flächen'),
        }
        for topic, questions in expected.items():
            for question, (opened, near) in zip(questions, replay['answers'](SKILL, questions)):
                with self.subTest(question=question):
                    self.assertEqual(opened, topic, near)

    def test_questions_typed_before_the_topics_existed(self):
        rows = json.loads((REPO / 'docs/evidence/lookup-questions.json').read_text(encoding='utf-8'))['before_3_7']
        found = replay['answers'](SKILL, [row['q'] for row in rows])
        right = sum((opened or (near or [None])[0]) in row['accept'] for row, (opened, near) in zip(rows, found))
        self.assertGreaterEqual(right, 18)
        self.assertFalse([row['q'] for row, (opened, _) in zip(rows, found) if opened and opened not in row['accept']])

    def test_sections_carry_action_result_and_recovery(self):
        for topic in TOPICS:
            section = CHAPTER.read_text(encoding='utf-8').split(f'<a name="{topic}"></a>')[1].split('<a name=')[0]
            with self.subTest(topic=topic):
                for part in ('**Action:**', '**Pass:**', '**If it fails:**'):
                    self.assertEqual(section.count(part), 1)
                for code in re.findall(r'```python\n(.*?)```', section, re.S):
                    compile(code, topic, 'exec')


class VerdictTest(unittest.TestCase):
    """The judgement on steps that need no Blender."""
    verdict = staticmethod(runpy.run_path(str(SKILL / 'scripts/workshop.py'))['feet_verdict'])

    def clip(self, steps, travel=(0, 0)):
        steps = [step and dict(middle=[0, 0], move=step, turn=0, patch=[[0, 0]]) for step in steps]
        return dict(steps=[[step] for step in steps], lows=[[0]] * (len(steps) + 1), travel=travel)

    def test_even_steps_are_a_walk_in_place(self):
        found = self.verdict(self.clip([[0, .05]] * 8 + [None] * 4 + [[0, .05]] * 8), 1.7)
        self.assertEqual((found['state'], found['treadmill'], found['need'], found['in_the_air']), ('moving', True, [0, -.05], 4))
        self.assertAlmostEqual(found['as_is'][0], .4)
        self.assertAlmostEqual(found['moved'][0], 0)

    def test_a_foot_that_scrapes_back_and_forth_is_no_walk(self):
        self.assertEqual(self.verdict(self.clip([[0, .05]] * 5 + [None] + [[0, -.05]] * 5), 1.7)['state'], 'slides')

    def test_a_turning_foot_keeps_one_spot_or_two(self):
        drift = runpy.run_path(str(SKILL / 'scripts/workshop.py'))['drift']
        sole = [[.04, -.12], [.04, .12], [-.04, .12], [-.04, -.12]]

        def turning(path):      # places of the middle, 5 degrees per frame
            return dict(steps=[[dict(middle=a, move=[b[0] - a[0], b[1] - a[1]], turn=pi / 36, patch=[[(x * cos(at * pi / 36) - y * sin(at * pi / 36)), (x * sin(at * pi / 36) + y * cos(at * pi / 36))] for x, y in sole])]
                               for at, (a, b) in enumerate(zip(path, path[1:]))])

        def heel(frames, y=-.12):
            return [[sin(at * pi / 36) * y, .3 - cos(at * pi / 36) * y] for at in range(frames)]
        self.assertLess(drift(turning(heel(19)), 0, [0, 18], limit=.017), 1e-9)
        # Each step has a spot that stands, but it runs along the floor: 8 mm per frame, 57 cm in one turn.
        self.assertGreater(drift(turning([[.008 * at, 0] for at in range(73)]), 0, [0, 72], limit=.017), .1)
        # The same turn on the heel, seen in a clip in place that runs back 50 mm per frame.
        back = [[x, y + .05 * at] for at, (x, y) in enumerate(heel(19))]
        self.assertLess(drift(turning(back), 0, [0, 18], (0, .05), .017), 1e-9)

    def test_a_foot_that_never_lifts_does_not_walk(self):
        self.assertEqual(self.verdict(self.clip([[0, .05]] * 9), 1.7)['state'], 'slides')

    def test_small_drift_stays_below_the_limit_and_each_contact_counts_alone(self):
        self.assertEqual(self.verdict(self.clip(([[.002, 0]] * 8 + [None]) * 5), 1.7)['state'], 'still')
        self.assertEqual(self.verdict(self.clip([None] * 5), 1.7)['state'], 'none')


@unittest.skipUnless(shutil.which('blender'), 'Blender is not installed')
class BlenderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = tempfile.TemporaryDirectory()
        cls.dir = Path(cls.home.name)
        run = evidence('--scenes', cls.dir)
        if 'SCENES_OK' not in run.stdout:
            raise AssertionError(run.stdout[-1500:] + run.stderr[-1500:])

    @classmethod
    def tearDownClass(cls):
        cls.home.cleanup()

    def feet(self, name, *args, code=0):
        run = cli('feet', self.dir / name, '--json', *args)
        self.assertEqual(run.returncode, code, run.stdout[-600:] + run.stderr)
        return json.loads(run.stdout)

    def test_a_walk_in_place_gives_its_speed_in_every_format(self):
        for name in ('place.blend', 'subdivided.blend', 'place.glb', 'walk.fbx', 'thirty.blend'):
            with self.subTest(file=name):
                report = self.feet(name)
                clip, = report['clips']
                self.assertEqual((report['feet'], report['unit'], clip['verdict']['state'], clip['verdict']['treadmill']), (['foot.L', 'foot.R'], 'm', 'moving', True))
                self.assertAlmostEqual(report['height'], 1.7, places=3)
                for value, expected in zip(clip['verdict']['need'], (0, -1.2 / report['rate'])):
                    self.assertAlmostEqual(value, expected, places=4)
                self.assertLess(clip['verdict']['moved'][0], .001)
        text = cli('feet', self.dir / 'place.glb').stdout
        self.assertIn('OK, walks in place: the feet fit a figure that travels 1.2 m/s toward (0, -1); it travels not at all.', text)
        self.assertLess(len(text), 500)

    def test_a_rolling_foot_stands_and_a_wrong_travel_is_named(self):
        self.assertEqual(self.feet('travels.blend')['clips'][0]['verdict']['state'], 'still')
        self.feet('too_fast.blend', code=1)
        self.assertIn('CHECK slide: the feet fit a figure that travels 1.2 m/s toward (0, -1); it travels 1.5 m/s toward (0, -1).',
                      cli('feet', self.dir / 'too_fast.blend').stdout)

    def test_turning_on_the_heel_stands_and_turning_around_a_far_spot_slides(self):
        for name in ('pivot.blend', 'heel_ball.blend'):
            clip, = self.feet(name)['clips']
            self.assertEqual(clip['verdict']['state'], 'still')
            self.assertLess(clip['verdict']['as_is'][0], .002)
        for name in ('orbit.blend', 'skid.blend'):
            self.assertGreater(self.feet(name, code=1)['clips'][0]['verdict']['as_is'][0], .1)

    def test_both_feet_adrift_are_no_walk_in_place(self):
        self.feet('adrift.blend', code=1)
        self.assertRegex(cli('feet', self.dir / 'adrift.blend').stdout,
                         r'CHECK slide: 100 mm \(foot\.[LR], frames 1-13\); a foot stays down in all these frames, so it is no walk in place; measure a whole cycle')

    def test_a_clip_whose_keys_lie_between_the_frames(self):
        clip, = self.feet('thirty.glb')['clips']
        self.assertEqual((clip['verdict']['state'], clip['verdict']['treadmill']), ('moving', True))
        self.assertAlmostEqual(clip['verdict']['need'][1] * 24, -1.2, places=2)

    def test_soles_that_hang_on_a_bone(self):
        self.feet('hard_soles.blend', code=1)
        self.assertRegex(cli('feet', self.dir / 'hard_soles.blend').stdout, r'CHECK floor: foot\.[LR] sinks [34]\d mm into it')

    def test_the_floor(self):
        self.feet('sinks.blend', code=1)
        self.assertIn('CHECK floor: foot.R sinks 30 mm into it', cli('feet', self.dir / 'sinks.blend').stdout)
        self.assertIn('no foot touches it; the lowest point is 500 mm above', cli('feet', self.dir / 'platform.blend').stdout)
        clip, = self.feet('platform.blend', '--floor', .5)['clips']
        self.assertEqual(clip['verdict']['state'], 'moving')
        self.assertAlmostEqual(min(map(min, clip['lows'])), 0, places=4)

    def test_a_large_figure_is_judged_by_its_own_size(self):
        report = self.feet('large.blend')
        self.assertAlmostEqual(report['height'], 170, places=2)
        self.assertAlmostEqual(report['clips'][0]['verdict']['need'][1], -5, places=2)

    def test_clips_and_rigs(self):
        self.assertIn('Name one armature with --rig', cli('feet', self.dir / 'two.blend').stderr)
        report = self.feet('two.blend', '--rig', 'Rig', '--clip', 'Walk', '--clip', 'Pose')
        self.assertEqual([c['clip'] for c in report['clips']], ['Walk'])
        self.assertEqual(report['skipped'], ['Pose has 1 frame, choose 2 to 600 with --range'])
        self.assertAlmostEqual(report['clips'][0]['verdict']['need'][1], -.05, places=4)
        self.assertEqual(report['clips'][0]['verdict']['in_the_air'], 0, 'hips that carry no key keep their place')
        self.assertEqual(self.feet('travels.blend', 'foot.L', '--range', 1, 6)['clips'][0]['frames'], list(range(1, 7)))

    def test_bad_input_is_refused(self):
        for args, words in ((('place.blend', 'nope'), 'No armature with these bones'), (('place.blend', 'ik_foot.L'), 'Bones with skin: foot.L'),
                            (('place.glb', '--clip', 'Run'), 'No clip named Run. In this file: Animation'), (('place.blend', '--range', 6, 6), 'playback order'),
                            (('place.blend', '--floor', 'nan'), 'finite floor')):
            with self.subTest(args=args):
                run = cli('feet', self.dir / args[0], *args[1:])
                self.assertEqual((run.returncode, run.stdout), (2, ''))
                self.assertIn(words, run.stderr)

    def test_printed_code(self):
        run = evidence()
        self.assertEqual(run.returncode, 0, run.stdout[-2000:] + run.stderr[-2000:])
        for line in ('SWITCH joints stay within 0.01 mm in every earlier frame and at the switch; without matching 400 mm',
                     'FLIPS between the keys up to 180 degrees off before, 6.1 after', 'WHEEL left alone with PART', 'CLAIMS the ankle moves 45 mm', 'slides 46 mm with default handles, 0 mm with linear keys',
                     'a nose 90 mm in front lies 64 mm off at 45 degrees', 'MOTION_CHECKS_OK'):
            self.assertIn(line, run.stdout)


if __name__ == '__main__':
    unittest.main()
