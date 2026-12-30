"""Break `feet`, the check for flipped faces and the printed code of 3.7 on purpose, and see a test fail each time.

    python3 docs/evidence/motion_faults.py

Needs `blender` on PATH. The faults go into a temporary copy of the skill; the repository is not changed.
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[2]
SKILL = REPO / 'skills/blender-workshop'
TOOL, TEXT, MOTION, SCAN = 'scripts/workshop.py', 'references/motion.md', ('test_motion_workflow.py', ''), ('test_scan_workflow.py', 'flipped')

# name: (test, file, code, faulty code)
FAULTS = {
    'the whole foot counts, not what touches the floor': (MOTION, TOOL, 'np.maximum(a[:, 2], b[:, 2]) < floor + size * .004', 'np.maximum(a[:, 2], b[:, 2]) < floor + size'),
    'floor height ignored': (MOTION, TOOL, 'n[:, 2].min()) - floor for n in now', 'n[:, 2].min()) for n in now'),
    'speed per frame printed as per second': (MOTION, TOOL, '{speed * rate:.3g}', '{speed:.3g}'),
    'own travel of the figure ignored': (MOTION, TOOL, '[body - foot for body, foot in', '[-foot for body, foot in'),
    'a wrong travel passes as a walk in place': (MOTION, TOOL, "fits = found['treadmill'] and", 'fits ='),
    'turning on the heel slides': (MOTION, TOOL, 'if weight < 1e-9:', 'if True:'),
    'any far spot counts as part of the sole': (MOTION, TOOL, 'return spot if inside else', 'return spot if True else'),
    'heel and then ball refused': (MOTION, TOOL, 'if far > limit and abs(', 'if False and abs('),
    'spot searched without the speed': (MOTION, TOOL, "gone = complex(*step['middle']), cmath.rect(1, step['turn']), speed * at", "gone = complex(*step['middle']), cmath.rect(1, step['turn']), 0"),
    'feet adrift pass as a walk': (MOTION, TOOL, "lifts = all(run != [0, len(clip['steps'])] for _, run in runs)", 'lifts = True'),
    'frames beside the clip measured': (MOTION, TOOL, 'np.ceil(span[0] - .001)', 'np.floor(span[0])'),
    'soles that hang on a bone ignored': (MOTION, TOOL, "carrier = obj.parent if obj.parent_type == 'BONE' else obj.find_armature()", 'carrier = obj.find_armature()'),
    'swinging legs count as travel': (MOTION, TOOL, 'points[:, 2] > (points[:, 2].min() + points[:, 2].max()) / 2', 'points[:, 2] < .8'),
    'contacts run into each other': (MOTION, TOOL, 'if runs and runs[-1][1] == at:', 'if runs:'),
    'scale of the figure ignored': (MOTION, TOOL, 'heights = [(o.matrix_world @ v.co).z', 'heights = [v.co.z'),
    'rest pose instead of the saved pose': (MOTION, TOOL, 'bone.matrix_basis = stance[bone]', 'bone.matrix_basis.identity()'),
    'bones without skin accepted': (MOTION, TOOL, 'for v in o.data.vertices for g in v.groups if g.weight > .01}}', 'for g in [type("G", (), dict(group=i)) for i in range(len(o.vertex_groups))]}}'),
    'sinking foot not reported': (MOTION, TOOL, "if low < -found['limit']:", 'if False:'),
    'flipped neighbors not compared': (SCAN, TOOL, '(ahead[start] == ahead[np.minimum(start + 1, len(key) - 1)])', '(ahead[start] != ahead[start])'),
    'good neighbors reported': (SCAN, TOOL, '(ahead[start] == ahead[np.minimum(start + 1, len(key) - 1)])', '(ahead[start] == ahead[start])'),
    'unusual pole angle not corrected': (MOTION, TEXT, 'for _ in range(2):', 'for _ in range(1):'),
    'frames before the switch change': (MOTION, TEXT, 'key([*chain, goal, pole], FRAME - 1)\n', ''),
    'foot still follows the target': (MOTION, TEXT, '[ik, *ends]', '[ik]'),
    'only one constraint of the foot switched': (MOTION, TEXT, '[ik, *ends]', '[ik, *list(ends)[:1]]'),
    'pole left where it was': (MOTION, TEXT, '        place(pole, ', '        (lambda *a: None)(pole, '),
    'target left where it was': (MOTION, TEXT, '    place(goal, move @ goal.bone.matrix_local)\n', ''),
    'straight limb accepted': (MOTION, TEXT, "    assert bend(knee).length > .01 * (foot - hip).length, 'The limb is straight'\n", ''),
    'second switch to the same mode accepted': (MOTION, TEXT, "assert round(ik.influence) == (TO == 'FK'), 'The limb is in this mode already'\n", ''),
    'good quaternions turned over': (MOTION, TEXT, 'zip(last, now)) < 0', 'zip(last, now)) > 0'),
    'order of the Euler angles ignored': (MOTION, TEXT, 'Euler(now, order).to_matrix().to_euler(order, Euler(last, order))', "Euler(now, 'XYZ').to_matrix().to_euler('XYZ', Euler(last, 'XYZ'))"),
    'only whole turns repaired': (MOTION, TEXT, 'Euler(now, order).to_matrix().to_euler(order, Euler(last, order))', '[a - round((a - b) / 6.283185) * 6.283185 for a, b in zip(now, last)]'),
    'the first look writes': (MOTION, TEXT, 'zip(keys, new) if WRITE else ()', 'zip(keys, new)'),
    'PART ignored': (MOTION, TEXT, ' and PART in curve.data_path', ''),
    'keys of another object changed': (MOTION, TEXT, ' if bag.slot == slot', ''),
    'keys of an unused mode changed': (MOTION, TEXT, "if four != (order == 'QUATERNION') or order == 'AXIS_ANGLE':", 'if False:'),
    'old handles kept': (MOTION, TEXT, "k.co.y, k.handle_left_type, k.handle_right_type = v, 'AUTO_CLAMPED', 'AUTO_CLAMPED'", 'k.co.y = v'),
    'lone channels repaired': (MOTION, TEXT, 'if None in curves or', 'curves = [c or curves[0] for c in curves]\n        if'),
}


def passes(skill, test):
    file, name = test
    run = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-p', file, *(('-k', name) if name else ())], cwd=REPO,
                         env=dict(os.environ, WORKSHOP_SKILL_DIR=str(skill)), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900)
    lines = [line for line in run.stderr.splitlines() if line.startswith(('FAIL:', 'ERROR:'))]
    return run.returncode == 0 and 'skipped' not in run.stderr, lines[0] if lines else run.stderr[-200:]


missed = []
for test in (MOTION, SCAN):    # a test that fails anyway would notice every fault
    good, line = passes(SKILL, test)
    if not good:
        raise SystemExit(f'{test[0]} already fails on the intact skill: {line}')
for name, (test, file, right, wrong) in FAULTS.items():
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder) / 'skill'
        shutil.copytree(SKILL, copy, ignore=shutil.ignore_patterns('__pycache__'))
        text = (copy / file).read_text(encoding='utf-8')
        if text.count(right) != 1:
            raise SystemExit(f'{name}: the code has changed, adapt this fault')
        (copy / file).write_text(text.replace(right, wrong), encoding='utf-8')
        good, line = passes(copy, test)
        print('MISSED' if good else 'noticed', name, '|', line, flush=True)
        missed += [name] if good else []
if missed:
    raise SystemExit(f'Not noticed: {missed}')
print('MOTION_FAULTS_OK', len(FAULTS))
