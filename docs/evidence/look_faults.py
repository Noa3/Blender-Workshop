"""Break the printed code of the 3.8 sections on purpose and see a named check of look_checks.py fail.

    python3 docs/evidence/look_faults.py

Needs `blender` on PATH. The faults go into a temporary copy of the chapters; the repository is not changed.
"""
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import tempfile

REPO = Path(__file__).resolve().parents[2]
REFERENCES = REPO / 'skills/blender-workshop/references'

# name: (check, section, printed code, faulty code)
FAULTS = {
    'gray scatter color': ('air', 'outdoor-air', "add('VolumeScatter', (1, 1, 1, 1), air)", "add('VolumeScatter', (.8, .8, .8, 1), air)"),
    'haze thicker with height': ('air', 'outdoor-air', ' -top, operation=', ' top, operation='),
    'same haze at every height': ('air', 'outdoor-air', "add('Math', thin, operation='EXPONENT')[0]", '1'),
    'EEVEE range of 4.5 left on': ('air', 'outdoor-air', 'use_volume_custom_range = False', 'use_volume_custom_range = True'),
    'box ends too low': ('air', 'outdoor-air', 'ground + 6 * top', 'ground + top / 2'),
    'two boxes add up': ('air', 'outdoor-air', "if 'Haze' in bpy.context.scene.objects: raise ValueError('delete the old Haze box first, two boxes add up')\n", 'pass\n'),
    'puddle ripples like the ground': ('wet', 'wet-ground', "mix('VECTOR', 4, old('Normal'), here['True Normal'], 1)", "mix('VECTOR', 4, old('Normal'), old('Normal'), 1)"),
    'puddles on the hills': ('wet', 'wet-ground', 'max(uneven, .01) / 20, 1, 0)', 'max(uneven, .01) / 20, 0, 1)'),
    'relief of the mesh ignored': ('wet', 'wet-ground', "add('SeparateXYZ', here['Position'])[2])", '0)'),
    'dry color kept': ('wet', 'wet-ground', '(.5, .5, .5)', '(1, 1, 1)'),
    'second run allowed': ('wet', 'wet-ground', "if any(n.label == 'Puddles' for n in tree.nodes): raise ValueError('this material is wet already')\n", 'pass\n'),
    'material without Principled': ('wet', 'wet-ground', "if len(skin) != 1: raise ValueError('expected one connected Principled BSDF')\n", 'if not skin: return\n'),
    'roughness texture dropped': ('wet', 'wet-ground', "num('MULTIPLY', old('Roughness'), damp)", '.5 * damp'),
    'Principled without a connection': ('wet', 'wet-ground', " and n.outputs[0].links]", ']'),
    'wet: no material': ('wet', 'wet-ground', "if not mat: raise ValueError('the active slot has no material')\n", 'pass\n'),
    'shared water': ('water', 'water-depth', "if water.data.users > 1: raise ValueError('this water mesh is shared: make it single-user first')\n", 'pass\n'),
    'modifiers that add vertices': ('water', 'water-depth', ' or len(water.evaluated_get(graph).data.vertices) != len(water.data.vertices)', ''),
    'water in Edit Mode': ('water', 'water-depth', "water.mode == 'EDIT' or ", ''),
    'land counts as deep': ('water', 'water-depth', 'buried = above is not None and up.z > 0', 'buried = False'),
    'every bridge counts as land': ('water', 'water-depth', 'buried = above is not None and up.z > 0', 'buried = above is not None'),
    'a second attribute each time': ('water', 'water-depth', 'if old: water.data.attributes.remove(old)\n', 'pass\n'),
    'single quad accepted': ('water', 'water-depth', "if len(water.data.vertices) < 100: raise ValueError('subdivide the water: depth is stored per vertex')\n", 'pass\n'),
    'missing ground is shallow': ('water', 'water-depth', 'is not None else open_sea)', 'is not None else 0)'),
    'one shift for all': ('tiles', 'tile-repeat', "num('MULTIPLY', noise.outputs[0], kinds)", "num('MULTIPLY', noise.outputs[0], 0)"),
    'hard change between copies': ('tiles', 'tile-repeat', '.3, .7, 0, 1, interpolation_type', '.3, .7, 1, 0, interpolation_type'),
    'half bricks': ('tiles', 'tile-repeat', "add('VectorMath', shift, operation='FLOOR')[0]", 'shift'),
    'shuffled twice': ('tiles', 'tile-repeat', "if any(n.label == 'Shuffled' for n in tree.nodes): raise ValueError('this material is shuffled already')\n", 'pass\n'),
    'cutout accepted': ('tiles', 'tile-repeat', "if any(n.outputs['Alpha'].links for n in pictures): raise ValueError('cutouts would no longer fit their color')\n", 'pass\n'),
    'image hidden in a group': ('tiles', 'tile-repeat', "if hidden(tree): raise ValueError('ungroup the images first, or the maps drift apart')\n", 'pass\n'),
    'group in a group overlooked': ('tiles', 'tile-repeat', '(hidden(n.node_tree) or any(', '(any('),
    'nothing to shuffle': ('tiles', 'tile-repeat', "if not pictures: raise ValueError('no connected image in this material')\n", 'pass\n'),
    'pane with a back': ('facade', 'window-rooms', 'pane.evaluated_get(bpy.context.evaluated_depsgraph_get()).data', 'pane.data'),
    'pane in Edit Mode': ('facade', 'window-rooms', "pane.mode == 'EDIT' or ", ''),
    'wall and glass in one mesh': ('facade', 'window-rooms', ' or len(pane.material_slots) > 1', ''),
    'view in world directions': ('facade', 'window-rooms', "convert_to='OBJECT'", "convert_to='WORLD'"),
    'back wall at the wrong depth': ('facade', 'window-rooms', '(width, depth, height), (.5', '(width, depth / 2, height), (.5'),
    'farthest wall instead of the nearest': ('facade', 'window-rooms', "num('MINIMUM', num('MINIMUM', way[0], way[1]), way[2])", "num('MAXIMUM', num('MINIMUM', way[0], way[1]), way[2])"),
    'all surfaces equally bright': ('facade', 'window-rooms', "num('MULTIPLY_ADD', side, .3, num('MULTIPLY', floor, .3))", '0'),
    'every room lit': ('facade', 'window-rooms', "num('LESS_THAN', dice[0], lit)", '1'),
    'pane inside out accepted': ('facade', 'window-rooms', "if any(p.normal.y > -.999 for p in shape.polygons): raise ValueError('every pane has to be flat and face local -Y')\n", 'pass\n'),
}
CHAPTER = {'outdoor-air': 'lighting'}


def run(check, folder):
    env = runpy.run_path(str(REPO / 'skills/blender-workshop/scripts/workshop.py'))['blender_env']('blender')
    done = subprocess.run(['blender', '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1',
                           '-P', str(REPO / 'docs/evidence/look_checks.py'), '--', '--references', str(folder), '--only', check],
                          env=env, capture_output=True, text=True, timeout=600)
    errors = [line for line in (done.stdout + done.stderr).splitlines() if re.match(r'\w+Error\b', line)]
    return done.returncode, errors[0] if errors else ''


missed = []
for check in sorted({fault[0] for fault in FAULTS.values()}):    # a check that fails anyway would notice every fault
    code, error = run(check, REFERENCES)
    if code:
        raise SystemExit(f'{check} already fails on the printed code: {error}')
with tempfile.TemporaryDirectory() as folder:
    for name, (check, topic, printed, fault) in FAULTS.items():
        shutil.copytree(REFERENCES, folder, dirs_exist_ok=True)
        chapter = CHAPTER.get(topic, 'materials')
        head, mark, rest = (REFERENCES / f'{chapter}.md').read_text(encoding='utf-8').partition(f'<a name="{topic}"></a>')
        section, end, tail = rest.partition('\n```\n')
        if section.count(printed) != 1:
            raise SystemExit(f'{name}: the printed code has changed, adapt this fault')
        Path(folder, f'{chapter}.md').write_text(head + mark + section.replace(printed, fault) + end + tail, encoding='utf-8')
        code, error = run(check, folder)
        print(f"{'noticed' if code else 'MISSED '}  {name}: {error}")
        if not code:
            missed.append(name)
if missed:
    raise SystemExit(f'Not noticed: {missed}')
print(f'LOOK_FAULTS_OK {len(FAULTS)}')
