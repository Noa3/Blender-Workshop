"""The lookup and the Blender checks on Linux, macOS and Windows. .github/workflows/platforms.yml runs this on all three."""
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(os.environ.get('WORKSHOP_SKILL_DIR') or Path(__file__).resolve().parents[1] / 'skills/blender-workshop')
WINDOWS = os.name == 'nt'
workshop = runpy.run_path(str(SKILL / 'scripts/workshop.py'))


def cli(*args, python=sys.executable, **env):
    """Bytes in and out: decoding is part of what is tested here."""
    return subprocess.run([str(python), '-B', 'scripts/workshop.py', *map(str, args)], cwd=SKILL,
                          capture_output=True, timeout=300, env={**os.environ, **env})


def executable(folder, body):
    file = Path(folder, 'blender')
    file.write_text(f'#!{sys.executable}\nimport sys\n{body}\n', encoding='utf-8')
    file.chmod(0o755)
    return file


class ConsoleTest(unittest.TestCase):
    def test_text_arrives_whole_through_a_pipe_with_a_windows_code_page(self):
        for args in (('section', 'twist-bones'), ('section', 'pose-strain'), ('find', '--', 'Brustumfang messen'), ('--help',)):
            with self.subTest(args=args):
                run = cli(*args, PYTHONUTF8='0', PYTHONIOENCODING='cp1252')
                self.assertEqual(run.returncode, 0, run.stderr[-300:])
                run.stdout.decode('utf-8')
                self.assertNotIn(b'\r', run.stdout)    # the same bytes everywhere; Git Bash would keep the return
        self.assertIn('→', cli('section', 'twist-bones', PYTHONUTF8='0', PYTHONIOENCODING='cp1252').stdout.decode('utf-8'))

    def test_printed_commands_name_a_python_that_the_system_has(self):
        for args in (('find', '--', 'flat iris gaze'), ('section', 'pose-strain')):
            with self.subTest(args=args):
                text = cli(*args).stdout.decode('utf-8')
                self.assertIn('python scripts/workshop.py' if WINDOWS else 'python3 scripts/workshop.py', text)
                self.assertEqual('python3 scripts/' in text, not WINDOWS)

    def test_replaced_or_missing_streams_do_not_stop_the_lookup(self):
        code = "import contextlib, io, runpy, sys\nsys.argv = ['workshop.py', 'find', '--', 'measure girth']\n" \
               "main = runpy.run_path('scripts/workshop.py')['main']\nwith contextlib.redirect_stdout(io.StringIO()) as text:\n    main()\n" \
               "assert 'tape-girth' in text.getvalue()\nsys.stdout = sys.stderr = None\nmain()\n"
        run = subprocess.run([sys.executable, '-B', '-c', code], cwd=SKILL, capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr)

    @unittest.skipUnless(WINDOWS, 'cmd.exe passes single quotes on as text')
    def test_quotes_of_the_examples_do_no_harm_in_cmd(self):
        run = subprocess.run(f'"{sys.executable}" -B scripts/workshop.py find -- \'measure girth\'', cwd=SKILL, shell=True, capture_output=True)
        self.assertIn(b'tape-girth', run.stdout, run.stderr)


class FindBlenderTest(unittest.TestCase):
    def test_newest_installed_version_wins(self):
        with tempfile.TemporaryDirectory() as folder:
            windows = [Path(folder, f'Blender {v}', 'blender.exe') for v in ('4.5', '5.10', '5.3')]
            apps = [Path(folder, name, 'Contents/MacOS/Blender') for name in ('Blender.app', 'Blender old.app')]
            for file, version in zip(windows + apps, ('4.5', '5.10', '5.3', '5.3', '4.5')):
                file.parent.mkdir(parents=True)
                file.touch()
                (file.parents[1] / 'Resources' if file in apps else file.parent).joinpath(version).mkdir(parents=True)
            self.assertEqual(workshop['newest_blender'](windows), windows[1])
            self.assertEqual(workshop['newest_blender'](apps[::-1]), apps[0])
            self.assertIsNone(workshop['newest_blender']([]))

    @unittest.skipIf(WINDOWS, 'uses a script as stand-in for Blender')
    def test_an_app_folder_is_accepted_and_foreign_bytes_do_not_stop_the_check(self):
        with tempfile.TemporaryDirectory() as folder:
            inside = Path(folder, 'Blender.app/Contents/MacOS')
            inside.mkdir(parents=True)
            record = json.dumps({'version': '5.3.1'})
            executable(inside, f"sys.stdout.buffer.write(b'Pfad \\x81\\xff\\n'); sys.stdout.flush(); print('WORKSHOP_CAPS ' + {record!r})").rename(inside / 'Blender')
            run = cli('caps', '--json', '--exe', Path(folder, 'Blender.app'))
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(run.stdout), {'version': '5.3.1'})

    def test_a_missing_blender_is_explained(self):
        if sys.platform in ('darwin', 'win32') and workshop['newest_blender'](workshop['installed_blenders']()):
            self.skipTest('Blender is installed')
        run = cli('caps', PATH=str(SKILL))
        self.assertEqual(run.returncode, 2)
        self.assertIn(b'--exe', run.stderr)


def installed():
    try:
        return workshop['find_blender']()
    except (KeyError, ValueError):
        return None


@unittest.skipUnless(installed() or shutil.which('blender'), 'Blender is not installed')
class InstalledBlenderTest(unittest.TestCase):
    @unittest.skipUnless(sys.platform in ('darwin', 'win32'), 'Linux packages put Blender on PATH')
    def test_the_official_installer_is_enough(self):
        clean = os.pathsep.join(p for p in os.environ['PATH'].split(os.pathsep) if 'blender' not in p.lower())
        self.assertIsNone(shutil.which('blender', path=clean))
        run = cli('caps', '--json', PATH=clean)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn('CYCLES', json.loads(run.stdout)['engines'])

    def test_a_model_in_a_folder_with_umlauts_and_spaces(self):
        with tempfile.TemporaryDirectory() as folder:
            model = Path(folder, 'Köln – Türe 門', 'Würfel groß.obj')
            model.parent.mkdir()
            corners = [(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
            faces = [(1, 2, 4, 3), (5, 7, 8, 6), (1, 5, 6, 2), (3, 4, 8, 7), (1, 3, 7, 5)]    # one side is open
            model.write_text('o Würfel\n' + ''.join('v %d %d %d\n' % c for c in corners) + ''.join('f %d %d %d %d\n' % f for f in faces), encoding='utf-8')
            run = cli('intake', model, '--json', PYTHONUTF8='0', PYTHONIOENCODING='cp1252')
            self.assertIn(run.returncode, (0, 1), run.stderr.decode('utf-8', 'replace'))
            self.assertEqual([row['object'] for row in json.loads(run.stdout)['objects']], ['Würfel'])

    def test_the_python_inside_blender_runs_the_lookup(self):
        home = Path(installed() or shutil.which('blender')).resolve().parent
        found = [p for base in (home, home.parent / 'Resources') for p in base.glob('[0-9]*.[0-9]*/python/bin/python*')
                 if p.name == 'python.exe' or p.suffix[1:].isdigit()]
        if not found:
            self.skipTest('This build uses the Python of the system')
        print('PYTHON IN BLENDER', found[0], file=sys.stderr)
        run = cli('find', '--', 'measure girth', python=found[0], PYTHONUTF8='0', PYTHONIOENCODING='cp1252')
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn(b'tape-girth', run.stdout)


if __name__ == '__main__':
    unittest.main()
