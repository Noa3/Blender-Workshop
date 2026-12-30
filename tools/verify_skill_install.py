"""Install a local snapshot with Hermes's real GitHub bundle/scan/install code.

Use the Hermes Python interpreter with PYTHONPATH pointing at the installed
Hermes workspace. Only the GitHub tree/blob transport is replaced. No network
or live Hermes profile is needed. Output must be a new directory.
"""
import argparse
from importlib import import_module
import json
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ID = 'Noa3/Blender-Workshop/skills/blender-workshop'
PREFIX = 'skills/blender-workshop/'
NAME = 'blender-workshop'


def byte_map(path):
    return {f.relative_to(path).as_posix(): f.read_bytes()
            for f in sorted(path.rglob('*')) if f.is_file()}


def check_install(skill, output):
    source = byte_map(skill)
    guard = import_module('tools.skills_guard')
    github = import_module('tools.skills_hub_github')
    installer = import_module('tools.skills_hub_install')
    view = import_module('tools.skills_tool').skill_view

    class SnapshotGitHub(github.GitHubSource):
        def __init__(self, tree):
            self.tree = tree
            self._tree_revisions = {}

        def _get_repo_tree(self, repo):
            if not self.tree:
                return None
            self._tree_revisions[repo] = 'local-snapshot'
            return ('local-snapshot', [{'path': PREFIX + rel, 'type': 'blob', 'mode': '100644'}
                                       for rel in source])

        def _fetch_file_bytes(self, repo, path, ref=None):
            return source.get(path.removeprefix(PREFIX))

        def _fetch_file_content(self, repo, path, ref=None):
            data = self._fetch_file_bytes(repo, path, ref)
            return data.decode('utf-8') if data else None

    def load(path=None):
        result = json.loads(view(NAME, file_path=path))
        if not result.get('success'):
            raise RuntimeError(result.get('error', 'skill_view failed'))
        return result

    def call(*args, status=0):
        result = subprocess.run([sys.executable, '-B', 'scripts/workshop.py', *args],
                                cwd=installed, text=True, capture_output=True, timeout=15)
        if result.returncode != status:
            raise RuntimeError(f'Unexpected status {result.returncode} for {args}: {result.stderr}')
        return result.stdout if status == 0 else result.stderr

    def require(needle, output):
        if needle not in output:
            raise RuntimeError(f'Missing {needle!r} in installed output.')

    bundle = SnapshotGitHub(tree=True).fetch(ID)
    if bundle is None or set(bundle.files) != set(source):
        raise RuntimeError('The tree loader did not include the complete skill.')
    quarantine = installer.quarantine_bundle(bundle)
    result = guard.scan_skill(quarantine, source=bundle.source, trust_level=bundle.trust_level)
    allowed, reason = guard.should_allow_install(result)
    if allowed is not True:
        raise RuntimeError(result.summary + '\n' + reason)
    installed = installer.install_from_quarantine(quarantine, NAME, '', bundle, result)
    if byte_map(installed) != source:
        raise RuntimeError('The installed bytes differ from the snapshot.')
    entry = load()
    require('version: "3.9.0"', entry['content'])
    require('Section: human-reference-fit', call('find', '--', 'fit body to photos'))
    require('Section: garment-layers', call('find', '--', 'Jacke über Hemd'))
    require('Already read: garment-motion-check.', call('find', '--seen', 'garment-motion-check',
                                                      '--', 'trousers clip when sitting'))
    require('Section: avatar-review', call('find', '--', 'anime character turnaround'))
    require('strain take.blend', call('find', '--', 'Der Rock verzerrt sich beim Laufen'))
    require('cuts take.blend', call('find', '--', 'cut feels jarring'))
    require('grid front.png', call('section', 'avatar-grid'))
    require('- read-timing: ', call('find', '--', 'the ending feels rushed'))
    require('orbit take.blend', call('section', 'avatar-orbit'))
    require('Section: avatar-production', call('find', '--', 'VTuber aus Referenzbildern'))
    require('Section: avatar-springs', call('find', '--', 'VRM spring bones'))
    require('keys take.blend', call('section', 'avatar-keys'))
    require('zero gap', load('references/quick/mirror-seam.md')['content'])
    require('two separate islands', call('find', 'Spiegelnaht'))
    require('MIRROR_SEAM', call('section', 'mirror-seam-check'))
    require('hoof contact', call('subject', 'horse'))
    require('blender', load('references/library/creator-notes.md')['content'].casefold())
    archive = output / 'Blender-Workshop-3.9.0-skill.zip'
    with ZipFile(archive, mode='x', compression=ZIP_DEFLATED, compresslevel=9) as zipped:
        for rel, data in source.items():
            info = ZipInfo(f'{NAME}/{rel}', date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zipped.writestr(info, data)
    with ZipFile(archive) as zipped:
        if zipped.testzip() is not None or {p: zipped.read(f'{NAME}/{p}') for p in source} != source:
            raise RuntimeError('The archive did not preserve the installed bytes.')

    # Older/no-tree transport: exercise the declared starter without pretending
    # it includes historical chapters and every optional lab.
    starter = SnapshotGitHub(tree=False).fetch(ID)
    if starter is None:
        raise RuntimeError('No link-only starter could be built.')
    fallback = output / 'starter'
    for rel, data in starter.files.items():
        path = fallback / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.encode('utf-8') if isinstance(data, str) else data)
    old = installed
    installed = fallback
    quick = call('find', 'Mirror seam')
    require('Non-Manifold', quick)
    if any('mirror-seam-check' in line for line in quick.splitlines() if line.startswith('Next ID')):
        raise RuntimeError('The link-only starter recommended a section it cannot open.')
    missing = call('section', 'mirror-seam-check', status=2)
    if 'install' not in missing.casefold() or 'unknown section' in missing.casefold():
        raise RuntimeError('A missing full-library section must explain how to get it, not suggest lookup again.')
    require('head-local', call('section', 'face-shadow'))
    require('Section: avatar-production', call('find', 'VTuber'))
    require('fit fit.json', call('section', 'avatar-fit'))
    require('Section: avatar-sources', call('find', '--', 'Kopf aus Drehvideo'))
    installed = old
    print(json.dumps({'kind': 'local snapshot, no remote publication', 'verdict': result.verdict,
                      'installed_files': len(source), 'explicit_starter_files': len(starter.files),
                      'listed_files': sum(map(len, entry['linked_files'].values())),
                      'archive': str(archive), 'content_hash': guard.content_hash(installed)}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('skill', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    skill, output = args.skill.resolve(), args.output.resolve()
    if not (skill / 'SKILL.md').is_file() or output.is_relative_to(skill):
        parser.error('use a skill folder and a new output directory outside it')
    output.mkdir(parents=True, exist_ok=False)
    os.environ['HERMES_HOME'] = str(output / 'isolated-home')
    check_install(skill, output)


if __name__ == '__main__':
    main()
