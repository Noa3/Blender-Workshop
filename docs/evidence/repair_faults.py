"""Break the printed code of the 3.5 sections on purpose and see a named check of repair_checks.py fail.

    python3 docs/evidence/repair_faults.py

Needs `blender` on PATH. The faults go into a temporary copy of the chapters; the repository is not changed.
"""
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile

REPO = Path(__file__).resolve().parents[2]
REFERENCES = REPO / 'skills/blender-workshop/references'

# name: (check, chapter, printed code, faulty code)
FAULTS = {
    'blur without the mask': ('stray', 'materials', "link(named(GROUP, 'FLOAT'), blur.inputs['Weight'])\n", ''),
    'clean color everywhere': ('stray', 'materials', "((where.outputs['Fac'], 0), ", '('),
    'colors swapped': ('stray', 'materials', "(base.links[0].from_socket, 6), (color.outputs['Color'], 7)", "(base.links[0].from_socket, 7), (color.outputs['Color'], 6)"),
    'color read per vertex, not per corner': ('stray', 'materials', "image.outputs['Color'], 'CORNER')", "image.outputs['Color'], 'POINT')"),
    'active material instead of the painted one': ('stray', 'materials', 'ob.material_slots[slots.pop()].material', 'ob.active_material'),
    'filled after Subdivision': ('stray', 'materials', 'bpy.ops.object.modifier_move_to_index(modifier=GROUP, index=0)', 'pass'),
    'any image accepted': ('stray', 'materials', 'assert base.is_linked and IMAGE in used', 'assert base.is_linked or IMAGE in used'),
    'same names for every spot': ('stray', 'materials', "GROUP + ' mask', 'FLOAT', named", "'Clean mask', 'FLOAT', named"),
    'depth not removed from the chord': ('jagged', 'modeling', 'chord -= chord @ view * view\n', ''),
    'world direction written as local': ('jagged', 'modeling', 'world.inverted() @ Vector(side * step)', 'Vector(side * step)'),
    'curve through the dents': ('jagged', 'modeling', 'sound = [0, 1, -2, -1]', 'sound = list(range(len(chain)))'),
    'second repair allowed': ('jagged', 'modeling', "for k in old if k.name.startswith('Outline')", 'for k in ()'),
    'no limit': ('jagged', 'modeling', "assert abs(move).max() <= LIMIT, f'Needs {abs(move).max():.4f}: check the selection before you raise LIMIT'\n", ''),
    'side view turned around': ('loft', 'modeling', '(low + high) / 2 - width / 2', 'width / 2 - (low + high) / 2'),
    'half width doubled': ('loft', 'modeling', '(high - low) / 2 * scale', '(high - low) * scale'),
    'neutral shape not removed': ('combination', 'figure-workflows', '(read(key) - read(key.relative_key))', 'read(key)'),
    'mask of a key ignored': ('combination', 'figure-workflows', ' * np.repeat(mask, 3)', ''),
    'other keys left on': ('combination', 'figure-workflows', "assert not any(k.value for k in block[1:] if k.name not in (A, B, BOTH)), 'Set the other keys to 0 and make the third key again'\n", ''),
    'muted key accepted': ('combination', 'figure-workflows', "assert not (block[A].mute or block[B].mute), 'Unmute both keys and make the third key again'\n", ''),
    'second run allowed': ('combination', 'figure-workflows', "assert all(d.data_path != path for d in old), 'Already done: this key has a driver'\n", ''),
    'correction on too early': ('combination', 'figure-workflows', "driver.expression = 'a * b'", "driver.expression = 'max(a, b)'"),
    'expressions pile up': ('carry', 'figure-workflows', '    key.value = 0\nnew.modifiers', '    pass\nnew.modifiers'),
    'bound after Mirror or Subdivision': ('carry', 'figure-workflows', "bpy.ops.object.modifier_move_to_index(modifier='Carry', index=0)", 'pass'),
    'key of the new face left on': ('carry', 'figure-workflows', 'any(k.value for k in new.data.shape_keys.key_blocks[1:])', 'False'),
    'binding left behind': ('carry', 'figure-workflows', 'new.modifiers.remove(carry)\n', ''),
}


def run(check, folder):
    env = runpy.run_path(str(REPO / 'skills/blender-workshop/scripts/workshop.py'))['blender_env']('blender')
    done = subprocess.run(['blender', '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1',
                           '-P', str(REPO / 'docs/evidence/repair_checks.py'), '--', '--references', str(folder), '--only', check],
                          env=env, capture_output=True, text=True, timeout=600)
    errors = [line for line in (done.stdout + done.stderr).splitlines() if 'Error' in line and not line.startswith('Error: script')]
    return done.returncode, errors[0] if errors else ''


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
        print(f"{'noticed' if code else 'MISSED '}  {name}: {error}")
        if not code:
            missed.append(name)
if missed:
    raise SystemExit(f'Not noticed: {missed}')
print(f'REPAIR_FAULTS_OK {len(FAULTS)}')
