"""Break `make`, `engine` and the printed hair code on purpose and see a named check fail.

    python3 docs/evidence/part_faults.py

Needs `blender` on PATH. The faults go into a temporary copy of the skill; the repository is not changed.
"""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[2]
SKILL = REPO / 'skills/blender-workshop'
SCRIPT, CHAPTER = 'scripts/workshop.py', 'references/game-assets.md'

# name: (check, right, wrong)
FAULTS = {
    'plate keeps the UVs of the curve': ('shapes', "    while mesh.uv_layers:    # a filled curve brings its own\n        mesh.uv_layers.remove(mesh.uv_layers[0])\n", ''),
    'ball with the UVs of a big ball': ('shapes', '(u * (x + y) / 4, v * (x + y + 2 * z) / 8)', '(u, v)'),
    'V across the grain': ('shapes', 'key=lambda i: size[i])', 'key=lambda i: -size[i])'),
    'faces inside out': ('shapes', 'if bm.calc_volume(signed=True) < 0:', 'if bm.calc_volume(signed=True) > 0:'),
    'bevel ignored': ('shapes', '    if bevel > 0:\n', '    if False:\n'),
    'hole filled': ('shapes', 'for line in (outline, *holes):', 'for line in (outline,):'),
    'plate centered on the floor': ('shapes', 'mesh.transform(Matrix.Translation((0, 0, height / 2)))', 'pass'),
    'closed pipe left open': ('shapes', 'for i in range(count if closed else count - 1):\n        for k', 'for i in range(count - 1):\n        for k'),
    'pipe without ends': ('shapes', '    if not closed:\n        flat(', '    if False:\n        flat('),
    'end radius ignored': ('shapes', "part.get('end', part['radius'])", "part['radius']"),
    'ring half way round': ('copies', 'Matrix.Rotation(2 * pi * i / count, 4', 'Matrix.Rotation(pi * i / count, 4'),
    'mirror shows the back': ('copies', '                mirrored.flip_normals()\n', ''),
    'mirror as negative scale': ('copies', 'if matrix.determinant() < 0:', 'if False:'),
    'row starts one step late': ('copies', "Vector(part['row']['step']) * i)", "Vector(part['row']['step']) * (i + 1))"),
    'degrees taken as radians': ('copies', 'Euler([radians(v) for v', 'Euler([v for v'),
    'planes a hair apart overlooked': ('problems', 'for step in (0, 1)', 'for step in (0,)'),
    'overlap of the boxes instead of the faces': ('problems', 'area = shared(one[1], two[1], one[2])', 'area = 1'),
    'undersides on the floor flicker': ('problems', 'if n[2] < -.9999 and', 'if False and'),
    'plain color flickers': ('problems', "if not row['plain']]", ']'),
    'picture counts as plain color': ('problems', " and 'image' not in spec['materials'][objects[pair[0]].data.materials[0].name]", ''),
    'nested part counts as attached': ('problems', 'if trees[i].overlap(trees[j]) or', 'if (a.min(0) < b.min(0)).all() and (a.max(0) > b.max(0)).all() or trees[i].overlap(trees[j]) or'),
    'loose part overlooked': ('problems', "for team in report['teams'][1:7]:", 'for team in ():'),
    'gap of a millimetre is loose': ('problems', 'reach = max(size * .002, 2e-4)', 'reach = 1e-6'),
    'open edges overlooked': ('problems', "        if row['open']:", '        if False:'),
    'picture size upside down': ('problems', "scale = 1 / look.get('size', 1)", "scale = look.get('size', 1)"),
    'picture stretched to a square': ('problems', '* scale * width / max(1, height)', '* scale'),
    'join ignored': ('results', "if spec.get('join'):", 'if False:'),
    'color without the curve of the screen': ('results', "return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in parts] + [1]", 'return parts + [1]'),
    'both sides drawn': ('results', 'mat.use_nodes = mat.use_backface_culling = True', 'mat.use_nodes = True'),
    'side views swapped': ('results', 'np.concatenate(pages[:0:-1])', 'np.concatenate(pages[1:])'),
    'unknown keys accepted': ('refusals', "            if not wanted:\n                raise ValueError(f'{where}: unknown", "            if False:\n                raise ValueError(f'{where}: unknown"),
    'copies not counted': ('refusals', "total += part.get('ring', 1) * ", 'total += 1 or '),
    'old file overwritten': ('refusals', 'and wanted[key].exists() and not args.replace', 'and False'),
    'godot: case matters': ('engine', "re.sub(r'[\\d.\\s]+$', '', name.lower())\n    for", "re.sub(r'[\\d.\\s]+$', '', name)\n    for"),
    'godot: digits hide the ending': ('engine', "text = re.sub(r'[\\d.\\s]+$', '', name.lower())\n    for", 'text = name.lower()\n    for'),
    'godot: dollar overlooked': ('engine', " or '$' + ending in text", ''),
    'godot: bones count as objects': ('engine', 'if i not in joints]\n    named', ']\n    named'),
    'godot: mesh data overlooked': ('engine', "for key in ('col', 'convcol', 'occ')}", 'for key in ()}'),
    'godot: empties like objects': ('engine', "{key: GODOT_NODES[key] for key in ('noimp', 'vehicle', 'wheel')}", 'GODOT_NODES'),
    'godot: loop anywhere': ('engine', "re.match('loop|cycle', name.lower())", "re.search('loop|cycle', name.lower())"),
    'roblox: limit of a mesh for accessories': ('engine', 'if counts[name] > 4000:', 'if counts[name] > 20000:'),
    'roblox: second set of bones overlooked': ('engine', 'for i in range(8) if f', 'for i in range(1) if f'),
    'roblox: root overlooked': ('engine', 'held + bool(roots & set(used))', 'held'),
    'roblox: 4096 for a body': ('engine', "4096 if kind == 'mesh' else 2048", "2048 if kind in ('rigid', 'layered') else 4096"),
    'roblox: parts of a limb counted alone': ('engine', "total = sum(counts.get(part + '_Geo', 0) for part in parts)", "total = max(counts.get(part + '_Geo', 0) for part in parts)"),
    'roblox: cages overlooked': ('engine', "if kind == 'layered' and lack:", 'if False:'),
    'hair: cards look inwards': ('hair', 'flat = along.cross(', 'flat = -along.cross('),
    'hair: scale of the head': ('hair', 'mesh.from_pydata(points, [], faces)', 'mesh.from_pydata([into @ p for p in points], [], faces)'),
    'hair: whole picture on each card': ('hair', 'number % strips / strips', '0'),
    'hair: tips at the bottom': ('hair', 'way[i - 1] / way[-1], way[i] / way[-1]', '1 - way[i - 1] / way[-1], 1 - way[i] / way[-1]'),
    'hair: every ignored': ('hair', '.curves)[::every]', '.curves)'),
}


def run(check, skill):
    environment = {**os.environ, 'WORKSHOP_SKILL_DIR': str(skill)}
    if check == 'engine':
        command = [sys.executable, '-B', '-m', 'unittest', 'tests.test_part_workflow.EngineTest']
    elif check == 'hair':
        command = ['blender', '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1', '-P', 'docs/evidence/hair_card_checks.py', '--', '--references', str(skill / 'references')]
    else:
        command = [sys.executable, '-B', 'docs/evidence/part_checks.py', '--script', str(skill / SCRIPT), '--only', check]
    done = subprocess.run(command, cwd=REPO, env=environment, capture_output=True, encoding='utf-8', errors='replace', timeout=900)
    lines = [line for line in (done.stdout + done.stderr).splitlines() if re.match(r'PART_CHECK failed|\w*(Error|Exception)\b', line)]
    return done.returncode, lines[0][:150] if lines else ''


missed = []
for check in sorted({fault[0] for fault in FAULTS.values()}):    # a check that fails anyway would notice every fault
    code, error = run(check, SKILL)
    if code:
        raise SystemExit(f'{check} already fails without a fault: {error}')
with tempfile.TemporaryDirectory() as folder:
    for name, (check, right, wrong) in FAULTS.items():
        copy = Path(folder, 'skill')
        shutil.copytree(SKILL, copy, dirs_exist_ok=True)
        file = CHAPTER if check == 'hair' else SCRIPT
        text = (SKILL / file).read_text(encoding='utf-8')
        if text.count(right) != 1:
            raise SystemExit(f'{name}: found {text.count(right)} times, adapt this fault')
        (copy / file).write_text(text.replace(right, wrong), encoding='utf-8')
        code, error = run(check, copy)
        print(f"{'noticed' if code else 'MISSED '}  {name}: {error}", flush=True)
        if not code:
            missed.append(name)
if missed:
    raise SystemExit(f'Not noticed: {missed}')
print(f'PART_FAULTS_OK {len(FAULTS)}')
