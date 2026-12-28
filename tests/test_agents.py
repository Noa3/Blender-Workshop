"""The skill in Claude Code, the Claude apps and Codex: accepted metadata, the plugin list, commands from any folder.

docs/evidence/agent_checks.py lets the real programs load it.
"""
import json
import os
from pathlib import Path
import re
import runpy
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
SKILL = Path(os.environ.get('WORKSHOP_SKILL_DIR') or REPO / 'skills/blender-workshop')
PYTHON = 'python' if os.name == 'nt' else 'python3'


def lookup(cwd, *args, script=SKILL / 'scripts/workshop.py'):
    return subprocess.run([sys.executable, '-B', str(script), *args], cwd=cwd, capture_output=True, encoding='utf-8', timeout=60)


class MetadataTest(unittest.TestCase):
    def setUp(self):
        self.lines = (SKILL / 'SKILL.md').read_text(encoding='utf-8').split('---\n', 2)[1].splitlines()

    def test_only_fields_of_the_agent_skills_standard(self):
        # claude.ai refuses an upload with any other key: "Unexpected key(s) in SKILL.md frontmatter".
        keys = {line.split(':')[0] for line in self.lines if re.match(r'\S', line)}
        self.assertEqual(keys, {'name', 'description', 'license', 'compatibility', 'metadata'})
        self.assertFalse([line for line in self.lines if re.search(r':\s*[\[{]', line)], 'skills-ref reads block lists only')

    def test_description_says_when_to_use_it_within_the_limits(self):
        text = next(line for line in self.lines if line.startswith('description: '))[13:]
        self.assertLessEqual(len(text), 1024)
        self.assertNotRegex(text, r'[<>]|: ')
        self.assertTrue(text.startswith('Use for Blender scene work. Model, shade, animate, check. '), 'Hermes shows about 57 characters, cut at a word')


class MarketplaceTest(unittest.TestCase):
    def test_the_plugin_is_the_folder_above_the_skill(self):
        # Codex reports a plugin as installed but loads nothing when `source` is the skill's own folder.
        market = json.loads((REPO / '.claude-plugin/marketplace.json').read_text(encoding='utf-8'))
        plugin, = market['plugins']
        self.assertEqual((market['name'], plugin['name']), ('noa3', 'blender-workshop'))
        folder = REPO / plugin['source']
        self.assertEqual([p.name for p in folder.iterdir() if p.name != '__pycache__'], ['blender-workshop'])
        self.assertEqual([(folder / p / 'SKILL.md').resolve() for p in plugin['skills']], [(REPO / 'skills/blender-workshop/SKILL.md').resolve()])
        self.assertNotIn('version', plugin, 'A fixed version would hold back every later update')


class AnyFolderTest(unittest.TestCase):
    """Claude Code and Codex stay in the project folder, not in that of the skill."""

    def test_printed_commands_run_from_the_folder_of_the_reader(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder, "Max O'Neil", 'blender workshop')
            shutil.copytree(SKILL, copy, ignore=shutil.ignore_patterns('__pycache__'))
            project = Path(folder, 'project')
            project.mkdir()
            script = copy / 'scripts/workshop.py'
            text = lookup(project, 'find', '--', 'flat iris gaze', script=script).stdout
            command = re.search(rf'{PYTHON} (.+) section ID', text)[1]
            self.assertEqual(Path(shlex.split(command)[0]).resolve(), script.resolve())
            if os.name != 'nt':
                run = subprocess.run(f'{PYTHON} {command} section avatar-eye', shell=True, cwd=project, capture_output=True, encoding='utf-8')
                self.assertIn('Section: avatar-eye', run.stdout, run.stderr)
            text = lookup(project, 'section', 'pose-strain', script=script).stdout
            self.assertNotIn(f'{PYTHON} scripts/', text)
            self.assertIn('scripts/workshop.py', text)

    def test_paths_are_quoted_for_the_shells_of_the_system(self):
        quoted = runpy.run_path(str(SKILL / 'scripts/workshop.py'))['quoted']
        for path in ("C:/Users/Max O'Neil/a.py", "C:/Users/O'Neil/a.py", 'C:/A&B/a.py', 'C:/Tools (x86)/a.py'):
            self.assertEqual(quoted(path, windows=True), f'"{path}"')    # cmd, PowerShell and Git Bash all read this
        self.assertEqual(quoted('C:/Users/Jörg/a-b_1.py', windows=True), 'C:/Users/Jörg/a-b_1.py')
        for path in ("/home/o'neil/a.py", '/a b/$x/`y`.py'):
            self.assertEqual(shlex.split(quoted(path, windows=False)), [path])

    @unittest.skipIf(os.name == 'nt', 'Windows keeps a folder that is in use and needs a permission for links')
    def test_linked_skill_deleted_project_and_foreign_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            link = Path(folder, 'link')
            link.symlink_to(SKILL, target_is_directory=True)
            self.assertIn(f'{PYTHON} scripts/workshop.py', lookup(link, 'find', '--', 'flat iris gaze', script=link / 'scripts/workshop.py').stdout)
            gone = Path(folder, 'gone')
            gone.mkdir()
            run = subprocess.run(f'cd {shlex.quote(str(gone))} && rmdir {shlex.quote(str(gone))} && {shlex.quote(sys.executable)} -B '
                                 f"{shlex.quote(str(SKILL / 'scripts/workshop.py'))} find -- 'flat iris gaze'", shell=True, capture_output=True)
            self.assertIn(b'avatar-eye', run.stdout, run.stderr)
            if sys.platform.startswith('linux'):    # macOS accepts only UTF-8 names
                odd = os.path.join(os.fsencode(folder), b'caf\xe9')
                shutil.copytree(os.fsencode(SKILL), odd)
                run = subprocess.run([sys.executable, '-B', os.path.join(odd, b'scripts/workshop.py'), 'find', '--', 'flat iris gaze'], cwd=folder, capture_output=True)
                self.assertIn(os.path.join(odd, b'scripts/workshop.py'), run.stdout, run.stderr)

    def test_inside_the_skill_folder_commands_stay_short(self):
        self.assertIn(f'{PYTHON} scripts/workshop.py section ID', lookup(SKILL, 'find', '--', 'flat iris gaze').stdout)


class SandboxTest(unittest.TestCase):
    def test_blender_starts_without_sound(self):
        # The Codex sandbox on Linux blocks PulseAudio; a Blender built with it then never quits.
        self.assertEqual(runpy.run_path(str(SKILL / 'scripts/workshop.py'))['blender_env']('blender')['ALSOFT_DRIVERS'], 'null')


if __name__ == '__main__':
    unittest.main()
