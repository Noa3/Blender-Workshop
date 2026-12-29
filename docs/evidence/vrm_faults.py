"""Break the printed code of `vrm-export`, `soft-vrm` and `avatar-receivers` on purpose and see a check of vrm_checks.py fail.

    python3 docs/evidence/vrm_faults.py

Needs `blender` on PATH with the VRM add-on, see vrm_checks.py. The faults go into a temporary copy of the chapters.
"""
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile

REPO = Path(__file__).resolve().parents[2]
REFERENCES = REPO / 'skills/blender-workshop/references'

# name: (check, chapter, printed code, faulty code)
FAULTS = {
    'no end for the last bone': ('whole', 'game-assets', "if not bone.name.endswith('_end'):", 'if False:'),
    'another end on every run': ('whole', 'game-assets', "if not bone.name.endswith('_end'):", 'if True:'),
    'branches accepted': ('guards', 'game-assets', "    assert all(len(b.children) < 2 for b in chain), f'{first} branches: list the first bone of each branch'\n", ''),
    'springs twice': ('whole', 'game-assets', 'if first not in [s.vrm_name for s in springs]:', 'if True:'),
    'moods not assigned': ('whole', 'game-assets', 'bpy.ops.vrm.assign_vrm1_expressions_automatically(armature_object_name=RIG)\n', ''),
    'head not compared': ('guards', 'game-assets', "assert head and head.z == max(p.z for p in human.values()), ", "assert head, "),
    'direction not compared': ('guards', 'game-assets', "assert human['leftHand'].x > head.x > human['rightHand'].x, ", 'assert True, '),
    'size not compared': ('guards', 'game-assets', 'assert .3 < head.z < 3, ', 'assert True, '),
    'result of the export ignored': ('guards', 'game-assets', "assert bpy.ops.export_scene.vrm(filepath=OUT, armature_object_name=RIG) == {'FINISHED'}, 'Not exported'", 'bpy.ops.export_scene.vrm(filepath=OUT, armature_object_name=RIG)'),
    'shadow stays white': ('toon', 'character-surfaces', '    toon.shade_color_factor = [c * s for c, s in zip(color, SHADE)]\n', ''),
    'shadow without the image': ('toon', 'character-surfaces', '    toon.shade_multiply_texture.index.source = image\n', ''),
    'image times old color': ('toon', 'character-surfaces', 'color = (1, 1, 1) if image else', 'color = (.5, .5, .5) if image else'),
    'transparency dropped': ('toon', 'character-surfaces', '    gltf.alpha_mode = mode\n', ''),
    'cutout blended': ('toon', 'character-surfaces', "'BLEND' if alpha.from_node.type == 'TEX_IMAGE' else 'MASK'", "'BLEND'"),
    'procedural color accepted': ('toon', 'character-surfaces', "    assert image or not link, f'{mat.name}: bake the base color to an image first'\n", ''),
    'empty expressions kept': ('tracking', 'game-assets', '    if not custom[i].morph_target_binds:\n        custom.remove(i)\n', '    pass\n'),
}


def run(check, folder):
    env = runpy.run_path(str(REPO / 'skills/blender-workshop/scripts/workshop.py'))['blender_env']('blender')
    env.update({k: v for k, v in os.environ.items() if k == 'BLENDER_USER_RESOURCES'})
    done = subprocess.run(['blender', '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1',
                           '-P', str(REPO / 'docs/evidence/vrm_checks.py'), '--', '--references', str(folder), '--only', check],
                          env=env, capture_output=True, text=True, timeout=600)
    if 'VRM_CHECKS_SKIPPED' in done.stdout:
        raise SystemExit('The VRM add-on is not installed')
    errors = [line for line in (done.stdout + done.stderr).splitlines() if 'Error' in line and not line.startswith('Error: script')]
    return done.returncode, errors[-1] if errors else ''


missed = []
for check in sorted({fault[0] for fault in FAULTS.values()}):    # a check that fails anyway would notice every fault
    code, error = run(check, REFERENCES)
    if code:
        raise SystemExit(f'{check} already fails on the printed code: {error}')
with tempfile.TemporaryDirectory() as folder:
    for name, (check, chapter, printed, fault) in FAULTS.items():
        shutil.copytree(REFERENCES, folder, dirs_exist_ok=True)
        text = (REFERENCES / f'{chapter}.md').read_text(encoding='utf-8')
        if text.count(printed) != 1:
            raise SystemExit(f'{name}: the printed code has changed, adapt this fault')
        Path(folder, f'{chapter}.md').write_text(text.replace(printed, fault), encoding='utf-8')
        code, error = run(check, folder)
        print(f"{'noticed' if code else 'MISSED '}  {name}: {error[:160]}")
        if not code:
            missed.append(name)
if missed:
    raise SystemExit(f'Not noticed: {missed}')
print(f'VRM_FAULTS_OK {len(FAULTS)}')
