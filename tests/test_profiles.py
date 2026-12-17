import hashlib
from pathlib import Path
import subprocess
import sys
import unittest


SKILL = Path(__file__).resolve().parents[1] / 'skills/blender-workshop'
PROFILES = ('prototype', 'production', 'high-quality', 'cinematic', 'aaa-game', 'maximum-quality')


def command(*args):
    return subprocess.run([sys.executable, '-B', 'scripts/workshop.py', *args], cwd=SKILL,
                          capture_output=True, timeout=10)


class ProfilesTest(unittest.TestCase):
    def cli(self, *args, code=0):
        run = command(*args)
        self.assertEqual(run.returncode, code, run.stderr.decode())
        return (run.stderr if code else run.stdout).decode()

    def test_historical_place_and_craft(self):
        for query, topic in (('Kriens 1506', 'central-swiss-1500'),
                             ('Central Swiss farmhouse', 'central-swiss-1500'),
                             ('Holztrog', 'village-craft'), ('coopered barrel', 'village-craft'),
                             ('Dokumententruhe', 'village-craft'), ('wood grain', 'wood-species')):
            with self.subTest(query=query):
                answer = self.cli('find', '--', query)
                self.assertTrue(answer.startswith(f'Section: {topic} |'), answer[:110])
                for label in ('**Action:**', '**Pass:**', '**If it fails:**'):
                    self.assertIn(label, answer)
                self.assertLess(len(answer), 3300)

    def test_avatar_build_and_turn_diagnostics(self):
        for query, target in (('Wie kann ich einen Avatar erstellen?', 'avatar-build'),
                              ('create an anime avatar', 'avatar-build'),
                              ('Mund verschwindet im Profil', 'avatar-turn'),
                              ('ponytail twists at the tip', 'avatar-hair'),
                              ('avatar shading', 'soft-vrm')):
            with self.subTest(query=query):
                self.assertTrue(self.cli('find', '--', query).startswith(f'Section: {target} |'))
        for entry in ('avatar-build', 'avatar-turn', 'avatar-hair', 'avatar-acting'):
            section = self.cli('section', entry)
            self.assertIn('**Pass:**', section)
            self.assertIn('**If it fails:**', section)

    def test_material_routes_cover_wood_floor_and_fabrics(self):
        cases = (
            ('Welche Holzarten gibt es?', 'wood-species'),
            ('Eiche Maserung Textur', 'wood-species'),
            ('Holz Boden Dielen', 'floor-layouts'),
            ('Parkett oder Fischgräte', 'floor-layouts'),
            ('Filz Material', 'felt-fleece'),
            ('Wolltextur Pullover stricken', 'wool-knit'),
            ('Stoffarten Leinen und Denim', 'woven-cloth'),
            ('Prozedurale Textur in Blender generieren', 'material-textures'),
        )
        for query, target in cases:
            with self.subTest(query=query):
                text = self.cli('find', '--', query)
                self.assertTrue(text.startswith(f'Section: {target} | Route: material'), text[:120])
                self.assertIn('**Pass:**', text)
                self.assertIn('**If it fails:**', text)
                self.assertLess(len(text), 3200)
        for query, chapter in (('wood', 'materials.md#wood-species'),
                               ('floor', 'materials.md#floor-layouts'),
                               ('felt', 'materials.md#felt-fleece'),
                               ('knit', 'materials.md#wool-knit'),
                               ('woven', 'materials.md#woven-cloth')):
            with self.subTest(subject=query):
                self.assertIn(f'Read: references/{chapter}', self.cli('subject', query))

    def test_game_texture_maps_route_and_examples(self):
        cases = (
            ('Welche Textur Maps nutzt ein Spiel?', 'game-texture-maps'),
            ('PBR Maps und Channel Packing', 'game-texture-maps'),
            ('Normal Map backen', 'normal-and-specular-maps'),
            ('Specular Map aus Roughness', 'normal-and-specular-maps'),
            ('Wie generiere ich eine Normal Map?', 'normal-and-specular-maps'),
            ('Dirt Map erzeugen', 'dirt-wear-game-masks'),
            ('Kantenabnutzung an bemaltem Metall', 'dirt-wear-game-masks'),
            ('Parallax Shader im Spiel', 'parallax-game-delivery'),
            ('Beispiel PBR Textur', 'game-texture-examples'),
        )
        for query, target in cases:
            with self.subTest(query=query):
                text = self.cli('find', '--', query)
                self.assertTrue(text.startswith(f'Section: {target} | Route: material'), text[:120])
                self.assertIn('**Pass:**', text)
                self.assertIn('**If it fails:**', text)
                self.assertLess(len(text), 3700)
        for query, chapter in (('texture-maps', 'materials.md#game-texture-maps'),
                               ('normal-map', 'materials.md#normal-and-specular-maps'),
                               ('dirt', 'materials.md#dirt-wear-game-masks'),
                               ('parallax', 'materials.md#parallax-game-delivery'),
                               ('texture-examples', 'materials.md#game-texture-examples')):
            with self.subTest(subject=query):
                self.assertIn(f'Read: references/{chapter}', self.cli('subject', query))

    def test_find_delivery_profile_and_read_its_acceptance_checks(self):
        text = self.cli('find', '--profile', 'cinematic', '--', 'delivery budget')
        self.assertTrue(text.startswith('Section: production-profiles |'), text)
        section = self.cli('section', 'production-profiles')
        self.assertIn('#production-profiles', section.splitlines()[0])
        for name in PROFILES:
            with self.subTest(profile=name):
                self.assertRegex(text, rf'(?m)^\| `{name}` \| [^|\n]+ \| [^|\n]+ \|$')
                self.assertIn('Section: production-profiles |',
                              self.cli('find', '--profile', name, '--', 'production profile'))
        self.assertLess(len(text), 1600)

    def test_help_distinguishes_the_profile_filter_from_the_style_command(self):
        help_text = self.cli('--help')
        self.assertIn('--profile', help_text)
        self.assertIn('style', help_text)
        self.assertIn('--profile', self.cli('section', '--help'))
        self.assertIn('--seen', self.cli('style', '--help'))

    def test_profile_ranks_a_budget_match_but_keeps_style_independent(self):
        cases = [('prototype', 'production-profiles'), ('aaa-game', 'game-budget')]
        for profile, key in cases:
            with self.subTest(profile=profile):
                text = self.cli('find', '--profile', profile, '--style', 'anime-90s', '--', 'performance budget')
                self.assertTrue(text.startswith(f'Section: {key} |'), text)
        self.assertEqual(self.cli('find', '--profile', 'prototype', '--', 'mirror seam'),
                         self.cli('find', '--', 'mirror seam'))

    def test_explicit_profile_rejects_an_incompatible_id_and_its_suggestion(self):
        for cmd in ('find', 'section'):
            with self.subTest(cmd=cmd):
                error = self.cli(cmd, '--profile', 'prototype', 'game-budget', code=2)
                self.assertIn('No compatible', error)
                self.assertIn('prototype', error)
        self.assertIn('game-budget', self.cli('section', '--profile', 'aaa-game', 'godot-export'))
        self.assertNotIn('game-budget', self.cli('section', '--profile', 'prototype', 'godot-export'))
        error = self.cli('find', '--profile', 'anime-90s', 'delivery budget', code=2)
        self.assertIn('Unknown profile', error)
        for name in PROFILES:
            self.assertIn(name, error)

    def test_prototype_keeps_the_face_check_without_the_full_mask_recipe(self):
        query = ('--', 'face shadow')
        quick = self.cli('find', '--profile', 'prototype', *query)
        self.assertIn('Section: face-shadow |', quick)
        self.assertNotIn('face-shadow-controls', quick)
        self.assertIn('face-shadow-controls', self.cli('find', '--profile', 'cinematic', *query))

    def test_anime_style_card_gives_decisions_one_check_and_related_sections(self):
        text = self.cli('style', 'anime-90s')
        self.assertTrue(text.startswith('Style: anime-90s'), text)
        decisions = [line for line in text.splitlines() if line.startswith('- ')]
        self.assertIn(len(decisions), (2, 3))
        for cue in ('hair', 'shadow', 'hold'):
            self.assertIn(cue, ' '.join(decisions).lower())
        checks = [line for line in text.splitlines() if line.startswith('Check: ')]
        self.assertEqual(len(checks), 1)
        self.assertIn('delivery size', checks[0])
        self.assertIn('anime-90s-motion', text)
        self.assertLess(len(text), 700)

    def test_unknown_style_lists_only_supported_cards(self):
        styles = ('anime-90s', 'anime-2000s', 'modern-cel', 'arcsys', 'manga-ink',
                  'koikatsu', 'measured-cel', 'soft-vrm', 'semi-real', 'realistic', 'ps1', 'ps2')
        error = self.cli('style', 'cinematic', code=2)  # a budget, not a look
        for name in styles:
            with self.subTest(style=name):
                self.assertIn(name, error)
                text = self.cli('style', name)
                self.assertTrue(text.startswith(f'Style: {name} — '), text)
                self.assertIn(text.count('\n- '), (2, 3))
                self.assertEqual(text.count('\nCheck: '), 1)
                self.assertIn('Next IDs', text)
                self.assertLess(len(text), 700)

    def test_style_skips_seen_cards_recipes_and_related_ids(self):
        text = self.cli('style', 'anime-90s', '--seen', 'godot-export', '--seen', 'anime-90s-motion')
        self.assertIn('Check: ', text)
        self.assertIn('unity-export', text)
        self.assertNotIn('godot-export', text)
        self.assertNotIn('anime-90s-motion', text)
        for name, seen in [('anime-90s', 'anime-90s'), ('ps2', 'retro-ps2'), ('ps2', 'ps2')]:
            with self.subTest(style=name, seen=seen):
                read = self.cli('style', '--seen', seen, name)
                self.assertIn('Already read:', read)
                self.assertNotIn('Check:', read)
        self.assertEqual(self.cli('style', '90er-Anime'), self.cli('style', 'anime-90s'))

    def test_legacy_cli_bytes(self):
        # SHA-256 of stdout from e3b8010, including the trailing newline.
        cases = {
            ('step', 'game'): '73acf8236fe74f63165756ec4c46de58da6efe225bc4e1acfb2bfe24f2cc4053',
            ('card', 'anime', '--mode', 'inspect'): 'bd5d6ed4bff20b2b523fd237eade78ba3ed0d6c9a8e361e519a8bc54bff0cd30',
            ('subject', 'horses'): 'f8a64fa341e5290504012756331531d08cbbfdbbc3eee02e4fd6312b2b288b9e',
            ('check', 'templates/handoff.json'): '3f7e912cc436dd5def1b37690619434724c0bdd35b9e4d8d00c60f365a55ef92',
        }
        for args, expected in cases.items():
            with self.subTest(args=args):
                run = command(*args)
                self.assertEqual((run.returncode, run.stderr), (0, b''))
                self.assertEqual(hashlib.sha256(run.stdout).hexdigest(), expected)

    def test_new_style_symptoms_route_in_both_languages(self):
        cases = [
            (('find', '--', 'die', 'haut', 'wirkt', 'wie', 'wachs'), 'skin-plastic'),
            (('find', '--', 'guilty', 'gear', 'look'), 'arcsys-cel'),
            (('find', '--target', 'unity', '--', 'material', 'pink', 'in', 'engine'), 'engine-matrix'),
            (('find', '--', 'screens', 'crawl'), 'manga-ink'),
            (('find', '--', 'shadow', 'tint'), 'modern-cel-shadow-tint'),
        ]
        for argv, expected in cases:
            with self.subTest(query=' '.join(argv)):
                self.assertIn(f'Section: {expected} |', self.cli(*argv))

    def test_new_style_aliases_open_their_cards(self):
        for spoken, style in (('2000er-Anime', 'anime-2000s'), ('Guilty-Gear', 'arcsys'),
                              ('Screentone', 'manga-ink'), ('Genshin', 'modern-cel')):
            with self.subTest(style=spoken):
                self.assertEqual(self.cli('style', spoken), self.cli('style', style))


if __name__ == '__main__':
    unittest.main()
