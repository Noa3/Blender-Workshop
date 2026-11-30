import json
from pathlib import Path
import subprocess
import sys
import unittest


SKILL = Path(__file__).resolve().parents[1] / 'skills' / 'blender-workshop'
MIRROR = 'Meine Mirror-Naht sieht geschlossen aus. Wie prüfe ich, ob sie wirklich verschweisst ist?'


class RetrievalTest(unittest.TestCase):
    def cli(self, *args, code=0):
        result = subprocess.run([sys.executable, '-B', str(SKILL / 'scripts/workshop.py'), *args],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, code, result.stderr)
        return result.stdout if code == 0 else result.stderr

    def test_mirror_question_leads_with_topology_not_appearance(self):
        text = self.cli('find', MIRROR)
        self.assertIn('mirror-seam', text)
        for fragment in ('disposable duplicate', 'Non-Manifold', 'Select Linked', 'zero gap', 'two'):
            self.assertIn(fragment.casefold(), text.casefold())
        self.assertNotIn('widen the cutter', text.casefold())
        self.assertLess(len(text), 1800)

    def test_mirror_detail_is_addressable_without_loading_a_volume(self):
        text = self.cli('section', 'mirror-seam-check')
        self.assertIn('boundary edges', text)
        self.assertIn('coincident', text.casefold())
        self.assertIn('mirror_seam.py', text)
        self.assertNotIn('### A. Make a real opening', text)
        self.assertLess(len(text), 3600)

    def test_no_shell_mirror_page_is_the_same_action_and_check(self):
        page = (SKILL / 'references/quick/mirror-seam.md').read_text(encoding='utf-8').strip()
        self.assertIn(page, self.cli('find', MIRROR))
        self.assertIn('Non-Manifold', page)
        self.assertLess(len(page), 1400)

    def test_symptoms_choose_face_control_not_generic_anime(self):
        for query in ('Wie erzeuge ich für eine originale Anime-Figur einen kontrollierbaren Gesichtsschatten?',
                      'Der Schatten springt beim Kopfdrehen', 'face shadow pops on a head turn'):
            with self.subTest(query=query):
                text = self.cli('find', query)
                self.assertIn('Section: face-shadow', text)
                self.assertIn('head-local', text)
                self.assertIn('light', text.casefold())
                self.assertIn('face-shadow-controls', text)
                self.assertNotIn('Shader to RGB:', text)

    def test_engine_selects_the_compatible_toon_recipe(self):
        query = 'light-driven cel bands'
        self.assertIn('Shader to RGB', self.cli('find', '--engine', 'EEVEE', query))
        cycles = self.cli('find', '--engine', 'Cycles', query)
        self.assertIn('Toon BSDF', cycles)
        self.assertNotIn('Section: eevee-bands', cycles)

    def test_blender_version_changes_the_radial_array_recommendation(self):
        query = 'Kreisarray für Zifferblatt'
        self.assertIn('Object Offset', self.cli('find', '--blender', '4.5.9', query))
        for release in ('5.0', '5.2', '5.3'):
            with self.subTest(release=release):
                self.assertIn('Count Method', self.cli('find', '--blender', release, query))
        self.assertIn('version', self.cli('find', '--blender', 'five', query, code=2).lower())
        self.assertIn('No compatible', self.cli('find', '--blender', '3.6', query, code=2))

    def test_style_and_platform_combine_without_reloading_shared_export(self):
        query = 'Erstelle einen originalen Charakter im 90er-Anime-Look für die Godot-Spielkamera'
        initial = self.cli('find', '--style', 'anime-90s', '--target', 'Godot', query)
        self.assertIn('Section: anime-90s', initial)
        self.assertIn('godot-export', initial)
        self.assertNotIn('unity-export', initial)
        read = self.cli('find', '--style', 'anime-90s', '--target', 'godot', '--seen', 'godot-export', query)
        self.assertNotIn('godot-export', read)
        duplicate = self.cli('section', '--seen', 'godot-export', 'godot-export')
        self.assertIn('Already read', duplicate)
        self.assertNotIn('GLB', duplicate)

    def test_zoom_followup_is_a_differential_camera_test(self):
        text = self.cli('find', '--target', 'godot', 'Beim Herauszoomen verschwindet die Gesichtskontur.')
        self.assertIn('Section: outline-distance', text)
        self.assertIn('mip', text.casefold())
        self.assertIn('same', text.casefold())
        self.assertNotIn('Section: anime-90s', text)

    def test_a_small_budget_keeps_the_action_and_check_together(self):
        ordinary = self.cli('find', MIRROR)
        compact = self.cli('find', '--budget', '300', MIRROR)
        self.assertIn('Non-Manifold', compact)
        self.assertIn('zero gap', compact)
        self.assertLessEqual(len(compact), len(ordinary))

    def test_long_chapter_pages_at_headings_with_resolvable_ids(self):
        output = self.cli('section', '--budget', '1000', 'chapter-character-shaders')
        self.assertLess(len(output), 3300)
        self.assertIn('choose what follows the light', output)
        choices = next(line.split(': ', 1)[1] for line in output.splitlines() if line.startswith('Next IDs'))
        first = choices.split(', ')[0]
        self.assertNotEqual(first, 'chapter-character-shaders')
        self.assertIn('Koikatsu family', self.cli('section', first))

    def test_quick_page_titles_are_searchable_without_catalog_duplication(self):
        for path in sorted((SKILL / 'references/quick').glob('*.md')):
            with self.subTest(page=path.stem):
                title = path.read_text(encoding='utf-8').splitlines()[0].removeprefix('# ')
                text = self.cli('find', '--', title)
                self.assertIn(f'Section: {path.stem} |', text)

    def test_symptom_word_order_and_readme_starter(self):
        cases = (
            ('Wenn ich herauszoome, verschwindet die Kontur', 'outline-distance'),
            ('Warum sieht mein Metall nach Plastik aus?', 'metal-plastic'),
            ('Plants from my Geometry Nodes setup are scattered on a path.', 'scatter-exclusion'),
        )
        for query, key in cases:
            with self.subTest(query=query):
                self.assertIn(f'Section: {key} |', self.cli('find', '--', query))

    def test_style_does_not_override_a_specific_diagnosis(self):
        for query in ('90s anime outline disappears', '90er Anime Look: Die Kontur verschwindet beim Zoom'):
            with self.subTest(query=query):
                text = self.cli('find', '--target', 'godot', '--style', 'anime-90s', '--', query)
                self.assertIn('Section: outline-distance |', text)

    def test_film_style_profile_keeps_game_proof_conditional(self):
        text = self.cli('find', '--target', 'film', '--engine', 'cycles', '--', '90s anime')
        self.assertIn('Section: anime-90s |', text)
        self.assertIn('For a film', text)
        self.assertNotIn('Do this in the target game as well as Blender', text)
        self.assertNotIn('godot-export', text)

    def test_cycles_face_recipe_avoids_the_eevee_relighting_section(self):
        text = self.cli('find', '--engine', 'cycles', '--', 'face shadow controls')
        self.assertIn('face-eye-hair', text)
        self.assertNotIn('face-light-palette', text)

    def test_section_respects_explicit_renderer_when_following_an_id(self):
        text = self.cli('section', '--engine', 'cycles', 'face-shadow-controls')
        self.assertIn('face-eye-hair', text)
        self.assertNotIn('face-light-palette', text)
        text = self.cli('section', '--engine', 'cycles', 'face-light-palette', code=2)
        self.assertIn('No compatible', text)

    def test_sections_omit_embedded_recipes_for_another_renderer(self):
        text = self.cli('section', '--engine', 'eevee', '--budget', '12000',
                        'chapter-anime-recipe-b-other-render-targets')
        self.assertIn('Portable coordinate-driven bands', text)
        self.assertNotIn('Toon BSDF', text)
        self.assertNotIn('cycles-bands', text)

    def test_section_does_not_offer_an_incompatible_inline_recipe_link(self):
        text = self.cli('section', '--engine', 'eevee', 'measured-cel')
        self.assertIn('#eevee-bands', text)
        self.assertNotIn('#cycles-bands', text)

    def test_continuation_command_keeps_the_effective_facets(self):
        text = self.cli('section', '--target', 'game', '--engine', 'URP', '--blender', '5.2',
                        '--style', 'anime-90s', '--budget', '300', 'video-study-notes-01')
        cursor = next((line for line in text.splitlines() if line.startswith('Next page: ')), '')
        self.assertTrue(cursor, 'A wide section must publish a copyable page cursor.')
        for option in ('--target unity', '--engine urp', '--blender 5.2', '--style anime-90s'):
            self.assertIn(option, cursor)

    def test_native_renderer_narrows_generic_game_destination(self):
        text = self.cli('find', '--target', 'game', '--engine', 'URP', '--', 'game asset')
        self.assertIn('unity-export', text)
        self.assertNotIn('godot-export', text)
        self.assertIn('incompatible', self.cli('find', '--target', 'godot', '--engine', 'HDRP', '--',
                                              'game asset', code=2).lower())

    def test_section_does_not_treat_a_path_as_an_id(self):
        self.assertIn('section ID', self.cli('section', '../../SKILL.md', code=2))
        self.assertIn('Unknown section', self.cli('section', 'nothing-like-this', code=2))


if __name__ == '__main__':
    unittest.main()
