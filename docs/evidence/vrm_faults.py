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
    'no end for the last bone': ('whole', 'game-assets', "if not names[-1].endswith('_end'):", 'if False:'),
    'another end on every run': ('whole', 'game-assets', "if not names[-1].endswith('_end'):", 'if True:'),
    'moods not assigned': ('whole', 'game-assets', 'bpy.ops.vrm.assign_vrm1_expressions_automatically(armature_object_name=RIG)\n', ''),
    'moods read from the scene': ('whole', 'game-assets', "[n for kind in moods.values() for n, mood in kind.items() if not any('Binds' in k and mood[k] for k in mood)]", '[k.name for k, e in vrm.expressions.preset.expression_preset_and_expressions() if not e.morph_target_binds]'),
    'title overwritten': ('whole', 'game-assets', 'vrm.meta.vrm_name or RIG', 'RIG'),
    'springs twice': ('springs', 'game-assets', '    if not old:\n', '    if True:\n'),
    'incomplete spring accepted': ('springs', 'game-assets', 'assert not old or len(old) == len(names), ', 'assert True, '),
    'branches accepted': ('guards', 'game-assets', 'assert all(len(b.children) < 2 for b in chain), ', 'assert True, '),
    'head not compared': ('guards', 'game-assets', 'assert head and head.z == max(p.z for p in human.values()), ', 'assert head, '),
    'direction not compared': ('guards', 'game-assets', "assert human['leftHand'].x > head.x > human['rightHand'].x, ", 'assert True, '),
    'size not compared': ('guards', 'game-assets', 'assert .3 < head.z < 3 and ', 'assert '),
    'floor not compared': ('guards', 'game-assets', ' and abs(feet) < .3, ', ', '),
    'curves exported': ('guards', 'game-assets', "hasattr(o.data, 'materials') or o.instance_collection", "o.type == 'MESH' or o.instance_collection"),
    'instances exported': ('guards', 'game-assets', "(hasattr(o.data, 'materials') or o.instance_collection)", "hasattr(o.data, 'materials')"),
    'locked rig accepted': ('guards', 'game-assets', "assert not rig.hide_select, 'Make the rig selectable, else no mesh gets its bones'\n", ''),
    'locked mesh left out': ('guards', 'game-assets', 'not o.hide_select and ', ''),
    'prop on a bone refused': ('guards', 'game-assets', "(o.parent == rig and o.parent_type == 'BONE' or", '(False or'),
    'strangers exported': ('guards', 'game-assets', 'assert not loose, ', 'assert True, '),
    'author left out': ('guards', 'game-assets', "    assert AUTHOR, 'Fill in AUTHOR'\n", ''),
    'version switched': ('guards', 'game-assets', "vrm = ext.vrm1\nassert ext.spec_version == '1.0', 'Set to VRM 0.x: switch to 1.0 in the VRM panel'", "vrm = ext.vrm1\next.spec_version = '1.0'"),
    'version switched for springs': ('guards', 'game-assets', "assert ext.spec_version == '1.0', 'Set to VRM 0.x: switch to 1.0 in the VRM panel'\nsprings", "ext.spec_version = '1.0'\nsprings"),
    'version ignored for tracking': ('guards', 'game-assets', "assert ext.spec_version == '1.0', 'Set to VRM 0.x: switch to 1.0 in the VRM panel'\nbpy.ops.vrm.assign_vrm1_expressions_from_arkit", 'bpy.ops.vrm.assign_vrm1_expressions_from_arkit'),
    'result of the export ignored': ('guards', 'game-assets', "assert bpy.ops.export_scene.vrm(filepath=OUT, armature_object_name=RIG) == {'FINISHED'}, 'Not exported'", 'bpy.ops.export_scene.vrm(filepath=OUT, armature_object_name=RIG)'),
    'shadow stays white': ('toon', 'character-surfaces', '    toon.shade_color_factor = [c * s for c, s in zip(color, SHADE)]\n', ''),
    'shadow without the image': ('toon', 'character-surfaces', 'toon.shade_multiply_texture.index.source = image', 'image'),
    'image times old color': ('toon', 'character-surfaces', 'color = (1, 1, 1) if image else', 'color = (.5, .5, .5) if image else'),
    'transparency dropped': ('toon', 'character-surfaces', 'gltf.alpha_mode, gltf.alpha_cutoff = mode, cut or .5', 'gltf.alpha_cutoff = cut or .5'),
    'threshold dropped': ('toon', 'character-surfaces', 'gltf.alpha_mode, gltf.alpha_cutoff = mode, cut or .5', 'gltf.alpha_mode = mode'),
    'cutout blended': ('toon', 'character-surfaces', "'MASK' if cut else", "'BLEND' if cut else"),
    'meshes without parent left out': ('toon', 'character-surfaces', 'worn | set(rig.children_recursive)', 'set(rig.children_recursive)'),
    'procedural color accepted': ('toon', 'character-surfaces', 'assert image or not base.links, ', 'assert True, '),
    'tiling and other UV maps accepted': ('toon', 'character-surfaces', "all(k.from_node.type == 'TEX_COORD' and k.from_socket.name == 'UV' for k in node.inputs['Vector'].links)", 'True'),
    'any alpha accepted': ('toon', 'character-surfaces', 'assert curve in (ramp, [a >= cut for a in ramp]), ', 'assert True, '),
    'other mask accepted': ('toon', 'character-surfaces', "(own == image or own.filepath == image.filepath != '')", 'own'),
    'second node of one file refused': ('toon', 'character-surfaces', " or own.filepath == image.filepath != ''", ''),
    'images without a file taken as one': ('toon', 'character-surfaces', " == image.filepath != ''", ' == image.filepath'),
    'muted node counted': ('toon', 'character-surfaces', ' and not node.mute and ', ' and '),
    'unused shader taken': ('toon', 'character-surfaces', "shader = out and next((k.from_node for k in out.inputs['Surface'].links), None)", "shader = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)"),
    'own expression named as empty': ('tracking', 'game-assets', "'Binds' in k and mood[k] for k in mood", "k == 'morphTargetBinds' for k in mood"),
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
