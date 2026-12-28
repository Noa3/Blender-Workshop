import json
from pathlib import Path
import re
import runpy
import shlex
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SKILL = Path(__file__).resolve().parents[1] / 'skills/blender-workshop'


class RetrievalDepthTest(unittest.TestCase):
    def starter(self):
        tmp = TemporaryDirectory(prefix='workshop-depth-')
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        entry = (SKILL / 'SKILL.md').read_text(encoding='utf-8')
        for rel in {'SKILL.md', *re.findall(r'\]\(([\w./-]+)\)', entry)}:
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(SKILL / rel, root / rel)
        return root

    def cli(self, *args, skill=SKILL, code=0):
        run = subprocess.run([sys.executable, '-B', 'scripts/workshop.py', *args], cwd=skill,
                             capture_output=True, text=True, timeout=10)
        self.assertEqual(run.returncode, code, run.stderr)
        return run.stdout if code == 0 else run.stderr

    def test_legacy_find_does_not_offer_an_already_read_chapter(self):
        chapter = 'chapter-creatures-and-scale'
        self.assertIn('Next ID: ' + chapter, self.cli('find', '--', 'horses'))
        for seen in (('horses', chapter), ('horses',), (chapter,), ('dogs',)):
            with self.subTest(seen=seen):
                flags = [arg for key in seen for arg in ('--seen', key)]
                text = self.cli('find', *flags, '--', 'horses')
                self.assertIn('Already read', text)
                self.assertNotIn('Next ID', text)
                self.assertNotIn('hoof contact', text)

    def test_seen_child_body_is_omitted_not_just_its_continuation_id(self):
        parent = 'chapter-anime-recipe-b-other-render-targets'
        self.assertIn('Toon BSDF', self.cli('section', '--budget', '12000', parent))
        text = self.cli('section', '--seen', 'cycles-bands', parent)
        self.assertIn('Portable coordinate-driven bands', text)
        self.assertNotIn('Light-driven bands in Cycles', text)
        self.assertNotIn('Toon BSDF', text)

    def test_seen_detail_is_not_reoffered_as_an_inline_recipe_link(self):
        text = self.cli('find', '--seen', 'mirror-seam-check', 'Mirror seam')
        self.assertIn('Non-Manifold', text)
        self.assertNotIn('mirror-seam-check', text)
        self.assertNotIn('not installed', text)

    def test_catalog_aliases_share_one_subtree_and_one_suggestion(self):
        skill = self.starter()
        (skill / 'references/nested.md').write_text(
            '<a name="tree"></a>\n# Tree\n## Branch\n<a name="twig"></a>\n### Twig\n'
            'already read prose\n#### Leaf\nalready read detail\n### Sibling\nfresh prose\n',
            encoding='utf-8')
        path = skill / 'references/quick/catalog.json'
        catalog = json.loads(path.read_text(encoding='utf-8'))
        catalog.update({'tree-card': {'route': 'model', 'anchor': 'tree', 'related': ['twig-card', 'twig']},
                        'twig-card': {'route': 'model', 'anchor': 'twig'}})
        path.write_text(json.dumps(catalog), encoding='utf-8')
        control = self.cli('section', 'tree-card', skill=skill)
        self.assertIn('already read detail', control)
        suggestions = next(line for line in control.splitlines() if line.startswith('Next IDs'))
        self.assertEqual(suggestions.split(': ', 1)[1], 'twig-card')
        for command in ('section', 'find'):
            with self.subTest(command=command):
                text = self.cli(command, '--seen', 'twig-card', 'tree-card', skill=skill)
                self.assertIn('fresh prose', text)
                self.assertNotIn('already read', text)
                self.assertNotIn('Next IDs', text)
                self.assertIn('Already read', self.cli(command, '--seen', 'twig', 'twig-card', skill=skill))
        self.assertIn('Already read', self.cli('section', '--seen', 'twig-card', 'twig', skill=skill))
        self.assertIn('Already read', self.cli('section', '--seen', 'horses', 'chapter-creatures-and-scale'))

    def test_wide_section_has_bounded_executable_pages_with_no_lost_ids(self):
        key = 'video-study-notes-01'
        sections = runpy.run_path(str(SKILL / 'scripts/workshop.py'))['reference_sections']()
        parent = next(s for s in sections if s.key == key)
        expected = [s.key for s in parent.children]
        self.assertGreater(len(expected), 100)
        lead = parent.text(parent.children[0].start)
        text = self.cli('section', '--budget', '300', key)
        self.assertIn(lead, text)
        collected = []
        for page in range(1, len(expected) + 1):
            self.assertLess(len(text), 750, f'oversized continuation page {page}')
            if page > 1:
                self.assertLessEqual(len(text), 300)
                self.assertNotIn(lead, text)
            choices = next(line for line in text.splitlines() if line.startswith('Next IDs'))
            collected.extend(choices.split(': ', 1)[1].split(', '))
            cursor = next((line for line in text.splitlines() if line.startswith('Next page: ')), None)
            if not cursor:
                break
            command = shlex.split(cursor.removeprefix('Next page: '))
            self.assertEqual(command[:3], ['python' if sys.platform == 'win32' else 'python3', 'scripts/workshop.py', 'section'])
            self.assertEqual(command[command.index('--page') + 1], str(page + 1))
            text = self.cli(*command[2:])
        else:
            self.fail('cursor did not terminate')
        self.assertEqual(collected, expected)
        last_id = collected[-1]
        self.assertEqual(self.cli('section', '--budget', '100', last_id), self.cli('section', last_id))

    def test_page_cursor_preserves_seen_and_budget(self):
        key = 'video-study-notes-01'
        sections = runpy.run_path(str(SKILL / 'scripts/workshop.py'))['reference_sections']()
        children = next(s.children for s in sections if s.key == key)
        first, second = children[0].key, children[1].key
        text = self.cli('section', '--budget', '300', '--seen', first, key)
        self.assertIn('Next IDs (only if needed): ' + second, text)
        self.assertRegex(text, r'(?m)^Next page: ')
        cursor = next(line for line in text.splitlines() if line.startswith('Next page: '))
        command = shlex.split(cursor.removeprefix('Next page: '))
        self.assertEqual(command[command.index('--seen') + 1], first)
        self.assertEqual(command[command.index('--budget') + 1], '300')
        choices = next(line for line in self.cli(*command[2:]).splitlines() if line.startswith('Next IDs'))
        self.assertNotIn(first, choices)
        self.assertNotIn(second, choices)
        for invalid in ('0', '-1', '99999'):
            with self.subTest(page=invalid):
                self.assertIn('page', self.cli('section', '--page', invalid, key, code=2).lower())

    def test_starter_recommends_only_installed_bodies_and_anchors(self):
        skill = self.starter()
        path = skill / 'references/modeling.md'
        for contents in (None, '# A file without the requested anchor\n'):
            with self.subTest(contents=contents):
                if contents:
                    path.write_text(contents, encoding='utf-8')
                text = self.cli('find', 'Mirror seam', skill=skill)
                self.assertIn('Non-Manifold', text)
                self.assertNotIn('mirror-seam-check', text)  # neither an ID nor a dead Markdown link
                self.assertIn('full skill folder', text.lower())
        shutil.copyfile(SKILL / 'references/modeling.md', path)
        restored = self.cli('find', 'Mirror seam', skill=skill)
        self.assertIn('Next IDs (only if needed): mirror-seam-check', restored)
        self.assertNotIn('full skill folder', restored.lower())
        self.assertIn('boundary edges', self.cli('section', 'mirror-seam-check', skill=skill))
        self.assertIn('godot-export', self.cli('section', 'anime-90s', skill=skill))
        (skill / 'references/quick/godot-export.md').unlink()
        self.assertNotIn('godot-export', self.cli('section', 'anime-90s', skill=skill))

    def test_exact_missing_ids_explain_installation_instead_of_a_lookup_loop(self):
        skill = self.starter()
        (skill / 'references/quick/godot-export.md').unlink()
        # The video chapter is advertised by the installed Markdown index, not the catalog or TSV.
        for key in ('mirror-seam-check', 'cycles-bands', 'chapter-creatures-and-scale',
                    'video-study-notes-01', 'godot-export'):
            for command in ('section', 'find'):
                with self.subTest(command=command, key=key):
                    error = self.cli(command, key, skill=skill, code=2)
                    self.assertIn(key, error)
                    self.assertIn('full skill folder', error.lower())
                    self.assertNotIn("'find'", error)
                    self.assertNotIn('Unknown section', error)

    def test_legacy_starter_check_is_usable_without_offering_its_missing_chapter(self):
        text = self.cli('find', 'horses', skill=self.starter())
        self.assertIn('hoof contact', text)
        self.assertNotIn('Next ID', text)
        self.assertIn('full skill folder', text.lower())

    def test_free_text_can_choose_available_runner_up_but_not_an_unrelated_card(self):
        skill = self.starter()
        path = skill / 'references/quick/catalog.json'
        catalog = json.loads(path.read_text(encoding='utf-8'))
        catalog['mirror-seam']['terms'].append('weld probe')
        catalog['probe-detail'] = {'route': 'model', 'anchor': 'probe-detail', 'terms': ['measured weld probe']}
        path.write_text(json.dumps(catalog), encoding='utf-8')
        volume = skill / 'references/probes.md'
        volume.write_text('<a name="probe-detail"></a>\n# Probe control\n', encoding='utf-8')
        query = 'measured weld probe'
        self.assertIn('Section: probe-detail |', self.cli('find', query, skill=skill))
        volume.unlink()
        text = self.cli('find', query, skill=skill)
        self.assertIn('Section: mirror-seam |', text)
        self.assertNotIn('probe-detail', text)
        self.assertIn('full skill folder', text.lower())
        error = self.cli('find', '--engine', 'cycles', 'light-driven cel bands', skill=skill, code=2)
        self.assertIn('full skill folder', error.lower())
