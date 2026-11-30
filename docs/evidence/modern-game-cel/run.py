"""Rebuild the small editable variant and render six camera/AOV pairs offline.
Use a Python with Pillow, NumPy and OpenImageIO (here: /usr/bin/python3). No installs.
All writes are local to the study, never to the original, repository or user's config.
"""
import argparse
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVID = ROOT / 'evidence'
WORK = ROOT / 'work'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--blend', type=Path, default=ROOT.parent/'courier'/'Courier.blend')
    p.add_argument('--render-only', action='store_true', help='Stop before analysis; useful without the image Python packages.')
    args = p.parse_args()
    src = args.blend.resolve(strict=True)
    dst = ROOT / 'CourierShadowTint.blend'
    assert src != dst, 'Edit the built input, not a saved variant'
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    for key, directory in {'TMPDIR':'tmp','XDG_CACHE_HOME':'cache','XDG_CONFIG_HOME':'config',
                           'XDG_DATA_HOME':'data','BLENDER_USER_RESOURCES':'blender-user'}.items():
        loc = WORK/directory
        loc.mkdir(exist_ok=True, parents=True)
        env[key] = str(loc)
    logdir = WORK/'logs'
    logdir.mkdir(exist_ok=True)
    # Provenance of the exact input used, recorded rather than gated: material.py
    # checks the named data this probe depends on, so rebuilt blends stay usable.
    (WORK/'source-sha256.txt').write_text(hashlib.sha256(src.read_bytes()).hexdigest()+'\n')
    exe = shutil.which('blender')
    assert exe, 'Blender 5.3.0 required'
    commands = []
    def blender(file, args, name):
        command = [exe,'-b','-t','2','--factory-startup','--disable-autoexec','--offline-mode',str(file),
                   '--python-exit-code','2','-P',str(EVID/'material.py'),'--',*args]
        commands.append(shlex.join(command))
        result = subprocess.run(command,capture_output=True,text=True,env=env,cwd=ROOT)
        (logdir/(name+'.log')).write_text(result.stdout+result.stderr)
        if result.returncode:
            raise RuntimeError(result.stdout+result.stderr)
        print(name,': OK',flush=True)
    blender(src,['build'],'build')
    for yaw in (-28,0,28):
        for look in ('neutral','shifted'):
            blender(dst,['render','--yaw',str(yaw),'--look',look],f'{yaw:+03d}_{look}')
    (WORK/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if not args.render_only:
        for script in ('measure.py','check_evidence.py'):
            subprocess.run([sys.executable,'-B',str(EVID/script)],check=True,cwd=ROOT,env=env)


if __name__ == '__main__':
    main()
