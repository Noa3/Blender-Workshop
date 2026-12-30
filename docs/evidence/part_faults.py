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
    'V across the grain': ('shapes', 'key=lambda i: high[i] - low[i])', 'key=lambda i: low[i] - high[i])'),
    'faces inside out': ('shapes', 'if bm.calc_volume(signed=True) < 0:', 'if bm.calc_volume(signed=True) > 0:'),
    'bevel ignored': ('shapes', '    if bevel > 0:\n', '    if False:\n'),
    'hole filled': ('shapes', 'for line in (outline, *holes)):', 'for line in (outline,)):'),
    'plate centered on the floor': ('shapes', 'mesh.transform(Matrix.Translation((0, 0, height / 2)))', 'pass'),
    'closed pipe left open': ('shapes', 'for i in range(count if closed else count - 1):\n        for k', 'for i in range(count - 1):\n        for k'),
    'pipe without ends': ('shapes', '    if not closed:\n        flat(', '    if False:\n        flat('),
    'end radius ignored': ('shapes', "part.get('end', part['radius'])", "part['radius']"),
    'corners pinched': ('shapes', 'p + out - way * (out.dot(miter) / way.dot(miter))', 'p + out'),
    'doubled points kept': ('shapes', '    while closed and len(kept) > 1 and (kept[0]', '    while False and (kept[0]'),
    'profile from the top upside down': ('shapes', '        flip(bm, 1)\n', ''),
    'mirrored board shows a mirrored picture': ('shapes', "    if part['shape'] in ('box', 'plate'):\n        project(mesh)", "    if part['shape'] in ('box', 'plate'):\n        pass"),
    'mirrored pipe shows a mirrored picture': ('shapes', '        flip(bm, 0)\n', ''),
    'ring half way round': ('copies', 'Matrix.Rotation(2 * pi * i / count, 4', 'Matrix.Rotation(pi * i / count, 4'),
    'mirror shows the back': ('copies', '    mesh.flip_normals()\n', ''),
    'mirror as negative scale': ('copies', 'if matrix.determinant() < 0:', 'if False:'),
    'row starts one step late': ('copies', "Vector(part['row']['step']) * i)", "Vector(part['row']['step']) * (i + 1))"),
    'degrees taken as radians': ('copies', 'Euler([radians(v) for v', 'Euler([v for v'),
    'planes a hair apart overlooked': ('problems', 'for step in (0, 1)', 'for step in (0,)'),
    'overlap of the boxes instead of the faces': ('problems', 'area = shared(one[1], two[1], one[2])', 'area = 1'),
    'undersides on the floor flicker': ('problems', 'if n[2] < -.9999 and', 'if False and'),
    'plain color flickers': ('problems', "if not row['plain']]", ']'),
    'picture counts as plain color': ('problems', " and 'image' not in spec['materials'][looks[pair[0]]]", ''),
    'nested part counts as attached': ('problems', 'if trees[i].overlap(trees[j]) or', 'if (a.min(0) < b.min(0)).all() and (a.max(0) > b.max(0)).all() or trees[i].overlap(trees[j]) or'),
    'loose part overlooked': ('problems', "for team in report['teams'][1:7]:", 'for team in ():'),
    'gap of a millimetre is loose': ('problems', 'reach = min(max(size * .002, 2e-5), .002)', 'reach = 1e-6'),
    'contact at twice the gap': ('problems', 'v.normal * (reach / 2) for', 'v.normal * reach for'),
    'gap grows with the prop': ('problems', 'reach = min(max(size * .002, 2e-5), .002)', 'reach = max(size * .002, 2e-5)'),
    'flat faces that rest on each other are loose': ('problems', 'or swollen[i].overlap(swollen[j]) or', 'or'),
    'large props flicker sooner': ('problems', 'gap = min(max(size * 2e-4, 1e-5), .001)', 'gap = max(size * 2e-4, 1e-5)'),
    'seventh loose part not counted': ('problems', "if len(report['teams']) > 7:", 'if False:'),
    'tight bend overlooked': ('problems', "for name in report['tight']:", 'for name in ():'),
    'open edges overlooked': ('problems', "        if row['open']:", '        if False:'),
    'picture size upside down': ('problems', "scale = 1 / look.get('size', 1)", "scale = look.get('size', 1)"),
    'picture starts in the middle': ('problems', 'high[u] - co[u] if back else co[u] - low[u], co', '-co[u] if back else co[u], co'),
    'picture mirrored': ('problems', 'back = ((v - u) % 3 == 1) != (face.normal[axis] > 0)', 'back = False'),
    'picture stretched to a square': ('problems', '* scale * width / max(1, height)', '* scale'),
    'transparent pixels ignored': ('results', 'if dots[3::4].min() < .99:', 'if False:'),
    'picture does not glow': ('results', "        if look.get('glow'):\n            mat.node_tree", "        if False:\n            mat.node_tree"),
    'ending in capitals': ('results', "f'draft{path.suffix.lower()}'", "f'draft{path.suffix}'"),
    'materials miscounted with a sheet': ('results', '    offered = [', '    looks = offered = ['),
    'join ignored': ('results', "if spec.get('join'):", 'if False:'),
    'color without the curve of the screen': ('results', "return [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in parts] + [1]", 'return parts + [1]'),
    'both sides drawn': ('results', 'mat.use_nodes = mat.use_backface_culling = True', 'mat.use_nodes = True'),
    'side views swapped': ('results', 'np.concatenate(pages[:0:-1])', 'np.concatenate(pages[1:])'),
    'unknown keys accepted': ('refusals', "            if not wanted:\n                raise ValueError(f'{where}: unknown", "            if False:\n                raise ValueError(f'{where}: unknown"),
    'picture of a material overwritten': ('refusals', 'if any(wanted[key].samefile(source) for source in inputs):', 'if False:'),
    'unreadable picture accepted': ('refusals', 'if not image.size[0]:', 'if False:'),
    'hole anywhere': ('refusals', 'if not inside(lines[i][1][0], sides[0]):', 'if False:'),
    'hole at the edge': ('refusals', 'if any(_sides_meet(*one, *two) for one in sides[i] for two in sides[j]):', 'if False:'),
    'holes in each other': ('refusals', 'if j and (inside(', 'if False and (inside('),
    'crossing lines accepted': ('refusals', 'elif _sides_meet(a, b, c, d):', 'elif False:'),
    'rounding errors refused': ('refusals', 'math.dist(p, kept[-1]) > 2e-6', 'p != kept[-1]'),
    'last point almost on the first': ('refusals', 'math.dist(kept[0], kept[-1]) <= 2e-6', 'kept[0] == kept[-1]'),
    'pipe may turn back': ('refusals', 'if before.dot(way) < -.9:', 'if False:'),
    'copies not counted': ('refusals', 'total += copies', 'total += 1'),
    'old file overwritten': ('refusals', '            if not args.replace:\n', '            if False:\n'),
    'godot: case matters': ('engine', "re.sub(r'[\\d.\\s]+$', '', name.lower())\n    for", "re.sub(r'[\\d.\\s]+$', '', name)\n    for"),
    'godot: digits hide the ending': ('engine', "text = re.sub(r'[\\d.\\s]+$', '', name.lower())\n    for", 'text = name.lower()\n    for'),
    'godot: dollar overlooked': ('engine', " or '$' + ending in text", ''),
    'godot: bones count as objects': ('engine', 'if i not in joints]\n    named', ']\n    named'),
    'godot: mesh data overlooked': ('engine', "for key in ('col', 'convcol', 'occ')}", 'for key in ()}'),
    'godot: empties like objects': ('engine', "{key: GODOT_NODES[key] for key in ('noimp', 'vehicle', 'wheel')}", 'GODOT_NODES'),
    'godot: loop anywhere': ('engine', "re.match('loop|cycle', name.lower())", "re.search('loop|cycle', name.lower())"),
    'roblox: limit of a mesh for accessories': ('engine', 'if counts[name] > 4000:', 'if counts[name] > 20000:'),
    'roblox: second set of bones overlooked': ('engine', 'for i in range(8) if f', 'for i in range(1) if f'),
    'roblox: same names count once': ('engine', 'solid, counts = [name for name, _ in meshes if name not in cages], Counter()', 'solid, counts = list({name: 0 for name, _ in meshes if name not in cages}), Counter()'),
    'roblox: extra meshes in a body': ('engine', '        if more:\n', '        if False:\n'),
    'roblox: webp not read': ('engine', "if data[:4] == b'RIFF' and", 'if False and'),
    'roblox: root overlooked': ('engine', 'held + bool(roots & set(used))', 'held'),
    'roblox: 4096 for a body': ('engine', "4096 if kind == 'mesh' else 2048", "2048 if kind in ('rigid', 'layered') else 4096"),
    'roblox: parts of a limb counted alone': ('engine', "total = sum(counts.get(part + '_Geo', 0) for part in parts)", "total = max(counts.get(part + '_Geo', 0) for part in parts)"),
    'roblox: cages overlooked': ('engine', "if kind == 'layered' and lack:", 'if False:'),
    'hair: cards look inwards': ('hair', 'flat = along.cross(', 'flat = -along.cross('),
    'hair: scale of the head': ('hair', 'mesh.from_pydata(points, [], faces)', 'mesh.from_pydata([into @ p for p in points], [], faces)'),
    'hair: whole picture on each card': ('hair', 'number % strips / strips', '0'),
    'hair: tips at the bottom': ('hair', 'way[i - 1] / way[-1], way[i] / way[-1]', '1 - way[i - 1] / way[-1], 1 - way[i] / way[-1]'),
    'hair: upright strands flat': ('hair', '(flat if flat.length > .001 else along.orthogonal())', 'flat'),
    'hair: nothing to convert': ('hair', "    if not faces: raise", "    if False: raise"),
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
