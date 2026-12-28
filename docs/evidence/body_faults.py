"""Break the printed code of the 3.3 sections on purpose and see a named check of body_checks.py fail.

    python3 docs/evidence/body_faults.py

Needs `blender` on PATH. The faults go into a temporary copy of the chapter; the repository is not changed.
"""
from pathlib import Path
import re
import runpy
import subprocess
import tempfile

REPO = Path(__file__).resolve().parents[2]
CHAPTER = REPO / 'skills/blender-workshop/references/figure-workflows.md'

# name: (printed code, faulty code, message of the check that has to notice it)
FAULTS = {
    'side in the middle of the name': (r"re.sub(r'(?i)([._ -][lr]|[._ -]?(left|right))?$', rf'Twist{k}\g<1>', limb, count=1)", "f'{limb}Twist{k}'",
                                       'The other arm must stay still'),
    'mirror not told about new groups': ("    skin.data.update()    # a Mirror modifier must notice the new groups\n", '', 'The other arm must stay still'),
    'plain Euler reading': ("'ROT_Y', 'SWING_TWIST_Y'", "'ROT_Y', 'AUTO'", 'The driver should read the twist alone'),
    'old weight stays': ('            old.remove([v.index])\n', '', 'The split must keep the sum of the weights'),
    'shared mesh split twice': ('for skin in {o.data: o for o in skins}.values():', 'for skin in skins:', 'The split must keep the sum of the weights'),
    'place of the rig ignored': ('bone.matrix_local.inverted() @ rig.matrix_world.inverted() @ skin.matrix_world', 'bone.matrix_local.inverted() @ skin.matrix_world',
                                 'Sleeve and skin must keep the same share'),
    'reach ignored': ('/ bone.length / reach', '/ bone.length', 'The helpers should end at the chosen reach'),
    'shoulder shares not negative': ('share = k / steps - (source == limb)', 'share = k / steps', 'The helpers should end at the chosen reach'),
    'blink scales before dividing': ('max(1, {total})', 'max(1, ({total}) * (1 - z))', 'The lid must stay inside its range'),
    'both eyes on one control': ("z=blink + side)", "z=blink + 'Left')", 'The lid must stay inside its range'),
    'only eight letters': ("'abcdefghijklmnopqrstuvwxy'", "'abcdefgh'", 'Every listed key needs its driver'),
    'missing key not named': ("assert not absent, f'Not on this face: {absent}'\n", '', 'KeyError'),
    'seams not merged': ('    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)    # imported meshes are split along UV seams\n', '',
                         'The tape must cross the notch and keep the arm apart'),
    'open ends not counted': ('len(edges.intersection(v.link_edges)) < 2', 'len(edges.intersection(v.link_edges)) < 1', 'A hole has to be reported'),
}


def run(text, folder):
    chapter = Path(folder, 'chapter.md')
    chapter.write_text(text, encoding='utf-8')
    env = runpy.run_path(str(REPO / 'skills/blender-workshop/scripts/workshop.py'))['blender_env']('blender')
    done = subprocess.run(['blender', '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1',
                           '-P', str(REPO / 'docs/evidence/body_checks.py'), '--', '--chapter', str(chapter)],
                          env=env, capture_output=True, text=True, timeout=600)
    return done.returncode, done.stdout + done.stderr


text = CHAPTER.read_text(encoding='utf-8')
missed = []
with tempfile.TemporaryDirectory() as folder:
    code, output = run(text, folder)
    if code or 'BODY_CHECKS_OK' not in output:
        raise SystemExit('The unchanged chapter does not pass:\n' + output[-2000:])
    for name, (printed, fault, message) in FAULTS.items():
        if text.count(printed) != 1:
            raise SystemExit(f'{name}: the printed code has changed, adapt this fault')
        code, output = run(text.replace(printed, fault), folder)
        found = re.search(message, output) if code else None
        print(f"{'noticed' if found else 'MISSED '}  {name}: {found[0] if found else output[-300:]}")
        if not found:
            missed.append(name)
if missed:
    raise SystemExit(f'Not noticed: {missed}')
print(f'BODY_FAULTS_OK {len(FAULTS)}')
