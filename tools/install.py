"""Install the Blender Workshop skill without the GitHub API: one download or none, any OS, standard library only.

    python tools/install.py                   # Hermes (default), from this checkout
    python tools/install.py --target claude   # or: codex, or --dest PATH
    python install.py                         # a lone copy of this file downloads the repository zip first

Why: `hermes skills install` fetches every file through the GitHub API, which allows 60 requests an hour without a
token, so it fails on a fresh PC. This copies the skill folder instead and then checks that it runs.
Windows: use `python` or `py -3`; Linux and macOS: `python3`.
"""
import argparse
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

NAME = 'blender-workshop'
ZIP = 'https://codeload.github.com/Noa3/Blender-Workshop/zip/refs/heads/main'


def destination(target, dest):
    if dest:
        return Path(dest).expanduser()
    home = Path.home()
    roots = {'hermes': Path(os.getenv('HERMES_HOME', home / '.hermes')) / 'skills',
             'claude': home / '.claude' / 'skills',
             'codex': Path(os.getenv('CODEX_HOME', home / '.codex')) / 'skills'}
    return roots[target]


def fetch_source(work):
    here = Path(__file__).resolve().parent.parent / 'skills' / NAME
    if (here / 'SKILL.md').is_file():
        return here
    print('No checkout next to this file: downloading', ZIP)
    with urllib.request.urlopen(ZIP, timeout=60) as response:
        data = response.read()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        root = Path(work).resolve()
        for member in archive.namelist():
            if not (root / member).resolve().is_relative_to(root):
                raise SystemExit(f'Refusing unsafe path in archive: {member}')
        archive.extractall(root)
    found = next(root.glob(f'*/skills/{NAME}'), None)
    if found is None:
        raise SystemExit('The download does not contain the skill.')
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--target', choices=('hermes', 'claude', 'codex'), default='hermes')
    parser.add_argument('--dest', help='skills folder to install into (overrides --target)')
    parser.add_argument('--force', action='store_true', help='replace an existing install')
    args = parser.parse_args()
    root = destination(args.target, args.dest)
    out = root / NAME
    if out.exists() and not args.force:
        raise SystemExit(f'{out} exists. Use --force to replace it.')
    with tempfile.TemporaryDirectory() as work:
        source = fetch_source(work)
        root.mkdir(parents=True, exist_ok=True)
        if out.exists():
            shutil.rmtree(out)
        shutil.copytree(source, out, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    script = out / 'scripts' / 'workshop.py'
    env = dict(os.environ, PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1')
    for check in (['find', '--', 'Is this Mirror seam welded?'], ['make', '--list']):
        run = subprocess.run([sys.executable, str(script), *check], capture_output=True, text=True, encoding='utf-8', env=env)
        if run.returncode:
            raise SystemExit(f'Installed to {out}, but `{" ".join(check)}` failed:\n{run.stderr}')
    caps = subprocess.run([sys.executable, str(script), 'caps'], capture_output=True, text=True, encoding='utf-8', env=env)
    print(f'Installed: {out}')
    print('Blender:', caps.stdout.splitlines()[0] if caps.returncode == 0 and caps.stdout else
          'not found automatically. Set BLENDER_EXE or pass --exe to commands that open Blender (lookup works without it).')
    print('Try:', Path(sys.executable).name, str(script), 'make --list')


if __name__ == '__main__':
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    main()
