"""Build props with known volume, size and place through `workshop.py make` and compare what arrives in the GLB.

    python3 docs/evidence/part_checks.py [--script path/to/workshop.py] [--only shapes]

Needs `blender` on PATH. The files are read back without Blender, by the reader of `workshop.py engine`.
"""
import argparse
import json
from math import cos, pi, radians, sin
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile
import zlib

REPO = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser()
parser.add_argument('--script', type=Path, default=REPO / 'skills/blender-workshop/scripts/workshop.py')
parser.add_argument('--only')
options = parser.parse_args()
Gltf = runpy.run_path(str(REPO / 'skills/blender-workshop/scripts/workshop.py'))['Gltf']
WOOD = {'wood': {'color': '#8a5a33'}}
folder = Path(tempfile.mkdtemp())


def png(kind, row):
    """A picture of 2 x 1 pixels: kind 2 is RGB, 6 has transparency."""
    parts = (b'IHDR', struct.pack('>IIBBBBB', 2, 1, 8, kind, 0, 0, 0)), (b'IDAT', zlib.compress(b'\0' + row)), (b'IEND', b'')
    return b'\x89PNG\r\n\x1a\n' + b''.join(struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d)) for k, d in parts)


LEAF = png(6, b'\xc0\x20\x20\xff\x20\x20\xc0\x00')


def expect(condition, message):
    if not condition:
        raise SystemExit(f'PART_CHECK failed: {message}')


def near(found, wanted, message, tolerance=1e-4):
    expect(abs(found - wanted) <= tolerance, f'{message}: {found:.6g} instead of {wanted:.6g}')


def make(parts, *flags, materials=WOOD, ending='.glb', code=0, **extra):
    spec, out = folder / 'prop.json', folder / f'prop{ending}'
    spec.write_text(json.dumps(dict(name='Prop', materials=materials, parts=parts, **extra)), encoding='utf-8')
    run = subprocess.run([sys.executable, '-B', str(options.script), 'make', str(spec), '--out', str(out), '--replace', *flags],
                         capture_output=True, text=True, encoding='utf-8')
    expect(run.returncode == code, f'exit {run.returncode} instead of {code}: {run.stdout}{run.stderr}')
    return out, run.stdout + run.stderr


def rotate(q, v):
    x, y, z, w = q
    a = (y * v[2] - z * v[1] + w * v[0], z * v[0] - x * v[2] + w * v[1], x * v[1] - y * v[0] + w * v[2])
    return tuple(v[i] + 2 * (q[(i + 1) % 3] * a[(i + 2) % 3] - q[(i + 2) % 3] * a[(i + 1) % 3]) for i in range(3))


def read(file):
    """name: triangles in Blender's axes, UV triangles, box, signed volume."""
    gltf, found = Gltf(file), {}
    for node in gltf.rows('nodes'):
        if 'mesh' not in node:
            continue
        expect(min(node.get('scale', (1, 1, 1))) > 0, f"{node['name']} has a negative scale")
        solid, flat = [], []
        for part in gltf.rows('meshes')[node['mesh']]['primitives']:
            place = [tuple(c + t for c, t in zip(rotate(node.get('rotation', (0, 0, 0, 1)), p), node.get('translation', (0, 0, 0)))) for p in gltf.values(part['attributes']['POSITION'])]
            place, uv = [(x, -z, y) for x, y, z in place], gltf.values(part['attributes']['TEXCOORD_0'])
            corners = [row[0] for row in gltf.values(part['indices'])]
            solid += [[place[i] for i in corners[k:k + 3]] for k in range(0, len(corners), 3)]
            flat += [[uv[i] for i in corners[k:k + 3]] for k in range(0, len(corners), 3)]
        points = [p for t in solid for p in t]
        volume = sum(a[0] * (b[1] * c[2] - b[2] * c[1]) + a[1] * (b[2] * c[0] - b[0] * c[2]) + a[2] * (b[0] * c[1] - b[1] * c[0]) for a, b, c in solid) / 6
        found[node['name']] = dict(solid=solid, uv=flat, volume=volume, low=[min(p[i] for p in points) for i in range(3)], high=[max(p[i] for p in points) for i in range(3)])
    return found


def area(t):
    a, b = ([t[k][i] - t[0][i] for i in range(len(t[0]))] for k in (1, 2))
    if len(a) == 2:
        return abs(a[0] * b[1] - a[1] * b[0]) / 2
    return sum((a[i] * b[(i + 1) % 3] - a[(i + 1) % 3] * b[i]) ** 2 for i in range(3)) ** .5 / 2


def readable(name, mesh):
    """Seen from outside no face shows its picture mirrored. V points down in glTF, so the area is negative."""
    turned = [t for t in mesh['uv'] if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 1e-9]
    expect(not turned, f"{len(turned)} of {len(mesh['uv'])} faces of {name} show the picture mirrored")


def box(name='a', size=(1, 1, 1), at=(0, 0, 0), **more):
    return dict(name=name, shape='box', material='wood', size=list(size), at=list(at), **more)


def shapes():
    n, ring = 32, 32 / 2 * sin(2 * pi / 32)   # area of a polygon with 32 corners and radius 1
    row = [box('box', (.4, .2, .1), bevel=.01),
           dict(name='can', shape='cylinder', material='wood', radius=.1, height=.3),
           dict(name='cone', shape='cylinder', material='wood', radius=.1, top=0, height=.3),
           dict(name='ball', shape='ball', material='wood', size=[.2, .3, .4], sides=64),
           dict(name='bowl', shape='lathe', material='wood', profile=[[0, 0], [.1, 0], [.1, .1], [.08, .1], [.08, .02], [0, .02]]),
           dict(name='tyre', shape='lathe', material='wood', profile=[[.08, 0], [.1, 0], [.1, .05], [.08, .05], [.08, 0]]),
           dict(name='frame', shape='plate', material='wood', outline=[[0, 0], [.3, 0], [.3, .2], [0, .2]], holes=[[[.1, .05], [.2, .05], [.2, .15], [.1, .15]]], height=.03),
           dict(name='rod', shape='pipe', material='wood', points=[[0, 0, 0], [0, 0, .5]], radius=.02, sides=12, smooth=False),
           dict(name='spike', shape='pipe', material='wood', points=[[0, 0, 0], [0, 0, .5]], radius=.02, end=.01, sides=12, smooth=False),
           dict(name='loop', shape='pipe', material='wood', closed=True, radius=.01, points=[[.1 * cos(2 * pi * i / 16), .1 * sin(2 * pi * i / 16), .01] for i in range(16)]),
           dict(name='elbow', shape='pipe', material='wood', smooth=False, radius=.02, points=[[0, 0, .02], [.3, 0, .02], [.3, 0, .02], [.3, .2, .02]]),
           dict(name='square', shape='pipe', material='wood', smooth=False, closed=True, radius=.02, sides=4, points=[[0, 0, 0], [.4, 0, 0], [.4, 0, .3], [0, 0, .3], [0, 0, 0]])]
    down = [dict(name='top_down', shape='lathe', material='wood', profile=[[0, .5], [.2, .5], [.2, 0], [0, 0]])]
    for i, part in enumerate(row + down):
        part['at'] = [i + 1, 0, 0]
    got = read(make([dict(part, mirror='x') for part in row + down], code=1)[0])
    expect(len(got) == 26, 'every shape and its mirrored copy')
    for name, mesh in got.items():
        readable(name, mesh)
    for name in ('top_down1', 'top_down2'):
        wall = [(p[2], uv[1]) for t, s in zip(got[name]['uv'], got[name]['solid']) if len({round(p[2], 3) for p in s}) == 2 for uv, p in zip(t, s)]
        expect(max(v for z, v in wall if z > .4) < min(v for z, v in wall if z < .1), 'the picture stands upright on a profile drawn from the top')
    out, text = make(row, code=1)
    expect('open' not in text and 'tight' not in text, f'a closed shape counts as open or too tight: {text}')
    got = read(out)
    twelve = 6 * sin(pi / 6)
    for name, volume, size in (('can', ring * .01 * .3, (.2, .2, .3)), ('cone', ring * .01 * .1, (.2, .2, .3)), ('bowl', ring * (.01 * .1 - .0064 * .08), (.2, .2, .1)),
                               ('tyre', ring * (.01 - .0064) * .05, (.2, .2, .05)), ('frame', (.06 - .01) * .03, (.3, .2, .03)), ('rod', twelve * .0004 * .5, (.04, .04, .5)),
                               ('spike', twelve * .5 / 3 * (.0004 + .0002 + .0001), (.04, .04, .5))):
        near(got[name]['volume'], volume, f'volume of {name}', volume * .001)
        for axis in range(3):
            wide = got[name]['high'][axis] - got[name]['low'][axis]
            near(wide, size[axis], f'size of {name}', size[axis] * .035 if name in ('rod', 'spike') and axis < 2 else 1e-4)   # across its flats a 12-sided pipe is 3.4% narrower
        near(got[name]['low'][2], 0, f'{name} stands on the floor')
    expect(.0076 < got['box']['volume'] < .008, 'the bevel takes a little off the box, not nothing and not much')
    near(got['ball']['volume'], pi / 6 * .024, 'volume of ball', .0005)
    near(got['elbow']['volume'], twelve * .0004 * .5, 'volume of a pipe with a sharp corner', 1e-7)
    near(got['square']['volume'], 2 * .0004 * 1.4, 'volume of a square frame', 1e-7)
    near(got['loop']['volume'], 2 * pi * .1 * twelve * .0001, 'volume of loop', 1e-6)
    for name, wanted in (('box', 1), ('can', 1), ('frame', 1), ('rod', 1), ('ball', None), ('bowl', None)):   # curved in two directions, so stretched a little
        ratio = sum(map(area, got[name]['uv'])) / sum(map(area, got[name]['solid']))
        expect(abs(ratio / wanted - 1) < .06 if wanted else .8 < ratio < 1.6, f'UVs of {name} are not in metres: {ratio:.2f}')
    long_side = max(((u[1] - v[1]) ** 2, abs(p[0] - q[0])) for t, s in zip(got['box']['uv'], got['box']['solid']) for u, p in zip(t, s) for v, q in zip(t, s))
    near(long_side[0] ** .5, long_side[1], 'V follows the longest side of a box', .001)
    print(f"shapes: 12 closed, faces outward, volume within 0.1% of the formula, pictures readable, also mirrored; can {got['can']['volume'] * 1e6:.0f} cm3")


def copies():
    peg = dict(name='peg', shape='plate', material='wood', outline=[[0, 0], [.2, 0], [0, .1]], height=.05)
    got = read(make([dict(peg, at=[.5, 0, 0], ring=4), box('slab', (2, 2, .1), (0, 0, -.1))])[0])
    for i, (x, y) in enumerate(((.5, 0), (0, .5), (-.7, -.1), (0, -.7))):
        for axis, value in enumerate((x, y)):
            near(got[f'peg{i + 1}']['low'][axis], (x, y)[axis] if i != 1 else (-.1, .5)[axis], f'ring copy {i + 1}')
    got = read(make([dict(peg, at=[.5, .3, 0], mirror='xy'), box('slab', (2, 2, .1), (0, 0, -.1))])[0])
    for i, (low, high) in enumerate((((.5, .3), (.7, .4)), ((-.7, .3), (-.5, .4)), ((.5, -.4), (.7, -.3)), ((-.7, -.4), (-.5, -.3)))):
        for axis in range(2):
            near(got[f'peg{i + 1}']['low'][axis], low[axis], f'mirror copy {i + 1}')
            near(got[f'peg{i + 1}']['high'][axis], high[axis], f'mirror copy {i + 1}')
        near(got[f'peg{i + 1}']['volume'], .0005, f'mirror copy {i + 1} faces outward', 1e-6)
    got = read(make([box('plank', (.1, .5, .02), row=dict(count=4, step=[.1, 0, 0])), box('beam', (1, .1, .1), (.2, 0, -.1))])[0])
    for i in range(4):
        near(got[f'plank{i + 1}']['low'][0], -.05 + .1 * i, 'row')
    got = read(make([box('arm', (1, .1, .1), (0, 0, .5), turn=[0, 0, 90]), box('post', (.1, .1, .5)), box('lid', (.4, .1, .1), (0, 0, .6), turn=[0, 90, 0])])[0])
    near(got['arm']['high'][1], .5, 'turn about Z')
    near(got['lid']['high'][0], .1, 'turn about Y')
    print('copies: ring, row, mirror and turn at the calculated places, mirrored faces outward')


def problems():
    red = dict(WOOD, red={'color': '#aa2222'})
    pair = [box(), dict(box('b', (1, .4, .7), (.5, .2, .3)), material='red')]
    _, text = make(pair, materials=red, code=1)
    expect('CHECK flicker: a and b show 2e+03 cm2 in one plane' in text, text)
    expect('NOTE 1 pairs share a plane' in make([pair[0], dict(pair[1], material='wood')])[1], 'one plain color is only a note')
    (folder / 'dot.png').write_bytes(png(2, b'\xc0\x20\x20\x20\x20\xc0'))
    picture = {'wood': {'image': 'dot.png', 'size': .5}}
    out, text = make([pair[0], dict(pair[1], material='wood')], materials=picture, code=1)
    expect('CHECK flicker' in text, 'one picture flickers too')
    for axis, wanted, message in ((0, 2, 'a picture 0.5 m wide repeats twice on 1 m'), (1, 4, 'and is 0.25 m high')):
        for t in read(out)['a']['uv']:
            near(max(p[axis] for p in t) - min(p[axis] for p in t), wanted, message)
    wide = read(make([box(size=(.5, .02, .5))], materials=picture)[0])['a']    # a sign as wide as its picture
    for t, s in zip(wide['uv'], wide['solid']):
        faces = [axis for axis in range(3) if max(p[axis] for p in s) - min(p[axis] for p in s) < 1e-6]
        if faces == [1]:
            near(min(u for u, _ in t), 0, 'the picture starts at the corner of the sign')
            near(max(u for u, _ in t), 1, 'and ends at the other corner')
            left = 1 if s[0][1] < 0 else -1    # from behind left and right change places
            expect(all((u - .5) * p[0] * left > 0 for (u, _), p in zip(t, s)), 'the picture is not mirrored')
    expect('CHECK' not in make([box(), dict(box('b', at=(0, 0, 1)), material='red')], materials=red)[1], 'faces against each other do not flicker')
    sunk = [box(), dict(box('b', (.5, .5, .5)), material='red')]
    expect('CHECK' not in make(sunk, materials=red)[1], 'two undersides on the floor are never seen')
    expect('CHECK flicker' in make([dict(part, at=[0, 0, .2]) for part in sunk], materials=red, code=1)[1], 'above the floor they are')
    expect('CHECK' not in make([box(), dict(box('b', at=(1, 0, .003)), material='red')], materials=red)[1], '3 mm apart do not flicker')
    expect('CHECK flicker' in make([box(size=(2, 1, 1.00018)), dict(box('b', (.5, .5, 1.00022)), material='red')], materials=red, code=1)[1], 'planes a hair apart, on both sides of a rounding step')
    expect('CHECK flicker' in make([box(turn=[20, 30, 40]), dict(box('b', turn=[20, 30, 40], size=(1, .5, .5)), material='red')], materials=red, code=1)[1], 'tilted planes')
    _, text = make([box(), box('b', at=(0, 0, 1.05)), box('c', (.1, .1, .1), at=(0, 0, 2.05))], code=1)
    expect('CHECK loose: a touches nothing' in text, text)    # b and c form the larger group
    expect('CHECK loose: seed touches nothing' in make([box(), box('seed', (.1, .1, .1), (0, 0, .4))], code=1)[1], 'a part inside another without contact')
    expect('CHECK loose' not in make([box(), box('b', at=(0, 0, 1.001))])[1], '1 mm on a metre still counts as contact')
    ball = dict(name='ball', shape='ball', material='wood', size=[.2, .2, .2])
    for gap, loose in ((0, False), (.001, False), (.0021, True), (.003, True)):    # the prop is 2 m wide, so 2 mm are the limit
        for part in (ball, box('b', (.2, .2, .2)), box('b', (.2, .2, .2), bevel=.01)):
            expect(('CHECK loose' in make([box(size=(2, 2, .1)), dict(part, at=[0, 0, .1 + gap])], code=int(loose))[1]) == loose, f"{part['name']} {gap * 1000} mm above a slab")
        lean = [0, -(.2 + gap) * sin(pi / 4), (.2 + gap) * cos(pi / 4) - .1]    # over a slab tilted by 45 degrees the boxes around the parts overlap
        expect(('CHECK loose' in make([box(size=(2, 2, .1), turn=[45, 0, 0]), dict(ball, at=lean)], code=int(loose))[1]) == loose, f'ball {gap * 1000} mm above a tilted slab')
    _, text = make([dict(name='cup', shape='lathe', material='wood', profile=[[0, 0], [.1, 0], [.1, .2]])], code=1)
    expect('CHECK open: cup has 32 open edges' in text, text)
    expect('NOTE the lowest point is at 0.2 m' in make([box(at=(0, 0, .2))])[1], 'above the floor')
    wide = [dict(box('slab', (20, 20, 1)), material='red'), box('tile', (1, 1, 1.003))]
    expect('CHECK' not in make(wide, materials=red)[1], '3 mm apart do not flicker on 20 m either')
    expect('CHECK loose: tile touches nothing' in make([wide[0], box('tile', (1, 1, 1), (0, 0, 1.03))], materials=red, code=1)[1], '3 cm of air under a part of a 20 m prop')
    expect('CHECK' not in make([box('x', (1, .1, .1), bevel=.005), box('y', (.1, 1, .1), (0, 0, .1), bevel=.005)])[1], 'beveled bars that rest on each other touch')
    _, text = make([box()] + [box(f'seed{i}', (.1, .1, .1), (0, 0, 2 + i)) for i in range(9)], code=1)
    expect(text.count('touches nothing') == 6 and 'CHECK loose: 3 more' in text, text)
    _, text = make([dict(name='hook', shape='pipe', material='wood', radius=.05, smooth=False, points=[[0, 0, 0], [0, 0, .3], [.04, 0, .3], [.04, 0, 0]])], code=1)
    expect('CHECK tight: hook' in text, text)
    print('problems: flicker 2,000 of 2,000 cm2, loose, open, above the floor; neighbors without a fault stay quiet')


def results():
    parts = [box(), dict(box('b', (.5, .5, .5), (0, 0, 1)), material='red')]
    red = dict(WOOD, red={'color': '#aa2222', 'metal': 1, 'rough': .2, 'alpha': .5, 'glow': 3})
    out, _ = make(parts, materials=red, join=True)
    got, gltf = read(out), Gltf(out)
    expect(list(got) == ['PropMesh'] and len(gltf.rows('meshes')[0]['primitives']) == 2, 'join writes one mesh with both materials')
    near(got['PropMesh']['volume'], 1.125, 'joined volume')
    look = next(m for m in gltf.rows('materials') if m['name'] == 'red')
    near(look['pbrMetallicRoughness']['baseColorFactor'][0], .402, 'color #aa in linear light', .002)
    near(look['pbrMetallicRoughness']['roughnessFactor'], .2, 'roughness')
    near(look['emissiveFactor'][0] * look['extensions']['KHR_materials_emissive_strength']['emissiveStrength'], 3 * .402, 'glow', .005)
    expect(look['alphaMode'] == 'BLEND' and not look.get('doubleSided'), 'alpha, and one-sided faces')
    (folder / 'leaf.png').write_bytes(LEAF)
    look = Gltf(make([box()], materials={'wood': {'image': 'leaf.png', 'glow': 3}})[0]).rows('materials')[0]
    expect(look['alphaMode'] == 'MASK', 'transparent pixels are cut out')
    expect('emissiveTexture' in look and 'baseColorTexture' in look['pbrMetallicRoughness'], 'with glow the picture glows')
    for ending in ('.GLB', '.Fbx', '.BLEND'):
        for old in [f for f in folder.glob('prop.*') if f.suffix != '.json']:
            old.unlink()
        make([box()], ending=ending)
        expect(sorted(f.name for f in folder.glob('prop.*')) == sorted(['prop' + ending, 'prop.json']), f'{ending} is written under exactly this name')
    for ending, head in (('.fbx', b'Kaydara'), ('.blend', None)):
        data = make(parts, materials=red, ending=ending)[0].read_bytes()
        expect(len(data) > 10000 and (head is None or data.startswith(head)), f'{ending} is empty')
    sheet = folder / 'look.png'
    # red on the left under a blue lid, blue on the right: from above everything is blue, from the left nearly everything is red
    _, text = make([box('left', at=(-.5, 0, 0)), dict(box('right', at=(.5, 0, 0)), material='blue'), dict(box('lid', (1, 1.1, .05), (-.5, 0, 1)), material='blue')],
         '--sheet', str(sheet), materials={'wood': {'color': '#ff0000', 'rough': 1}, 'blue': {'color': '#0000ff', 'rough': 1}})
    expect('3 parts, 36 triangles, 2 materials' in text, text)
    data = sheet.read_bytes()
    wide, high = struct.unpack_from('>II', data, 16)
    expect((wide, high, data[24]) == (960, 720, 8), f'sheet is {wide} x {high}')
    raw, at = b'', 8
    while at < len(data):
        length, kind = struct.unpack_from('>I4s', data, at)
        raw += data[at + 8:at + 8 + length] if kind == b'IDAT' else b''
        at += 12 + length
    raw, step = zlib.decompress(raw), {2: 3, 6: 4}[data[25]]
    rows, last = [], bytearray(wide * step)
    for y in range(high):
        start = y * (wide * step + 1)
        kind, line = raw[start], bytearray(raw[start + 1:start + 1 + wide * step])
        for i in range(len(line)):
            a, b, c = line[i - step] if i >= step else 0, last[i], last[i - step] if i >= step else 0
            p = a + b - c
            line[i] = (line[i] + (0, a, b, (a + b) // 2, min((a, b, c), key=lambda v: abs(p - v)))[kind]) & 255
        rows.append(line)
        last = line

    def side(x0, y0, size):
        """Share and mean column of the red and of the blue pixels in one view, 0 to 1."""
        found = {}
        for name, strong, weak in (('red', 0, 2), ('blue', 2, 0)):
            hits = [x for y in range(y0, y0 + size) for x in range(x0, x0 + size) if rows[y][x * step + strong] > 2 * rows[y][x * step + weak] and rows[y][x * step + strong] > 2 * rows[y][x * step + 1] and rows[y][x * step + strong] > 60]
            found[name], found[name + ' at'] = len(hits) / size ** 2, (sum(hits) / max(1, len(hits)) - x0) / size
        return found
    big, front, left, top = side(0, 0, 720), side(720, 0, 240), side(720, 240, 240), side(720, 480, 240)
    seen = f'views: {big} {front} {left} {top}'
    expect(min(big['red'], big['blue']) > .05 and big['red at'] < big['blue at'], seen)
    expect(min(front['red'], front['blue']) > .1 and front['red at'] < .4 < .6 < front['blue at'], seen)
    expect(left['red'] > .1 and left['blue'] < .2 * left['red'], seen)
    expect(top['blue'] > .1 and top['red'] < .01, seen)
    print('results: one joined mesh, colors, .fbx, .blend; the sheet shows front, left and top in this order')


def refusals():
    good = box()
    (folder / 'text.png').write_text('no picture')
    (folder / 'leaf.png').write_bytes(LEAF)
    out, _ = make([good])
    before = out.read_bytes()

    def plate(*holes):
        return dict(name='p', shape='plate', material='wood', outline=[[0, 0], [1, 0], [1, 1], [0, 1]], height=.05, holes=list(holes))
    make([plate([[.2, .2], [.4, .2], [.4, .4]], [[.6, .6], [.8, .6], [.8, .8], [.6, .6]])])
    # what programs write: the last point almost on the first, neighbors a micrometre apart
    round_ = [[.1 * cos(2 * pi * i / 64), .1 * sin(2 * pi * i / 64)] for i in range(65)]
    expect(round_[0] != round_[-1], 'the sample has no rounding error')
    disc = dict(name='disc', shape='plate', material='wood', outline=round_, height=.05)
    stadium = dict(disc, name='stadium', outline=[[x + .2 * cos(pi * (k + i / 16) - pi / 2), .2 * sin(pi * (k + i / 16) - pi / 2)] for k, x in ((0, .3), (1, -.3)) for i in range(17)] + [[-.3 + 1e-6, -.2]])
    tyre = dict(name='tyre', shape='lathe', material='wood', profile=[[.08, 0], [.1, 0], [.1, .05], [.08, .05], [.08, 1e-17]])
    for part, volume in ((disc, 32 * sin(2 * pi / 64) * .01 * .05), (tyre, 16 * sin(2 * pi / 32) * (.01 - .0064) * .05), (stadium, (.24 + 16 * sin(2 * pi / 32) * .04) * .05)):
        near(read(make([part])[0])[part['name']]['volume'], volume, f"volume of {part['name']}", 1e-6)
    out.write_bytes(before)
    out.write_bytes(before)
    for text, parts, extra in (
            ('unknown key "colour"', [dict(good, colour=1)], {}), ('"size" is missing', [{k: v for k, v in good.items() if k != 'size'}], {}),
            ('"size" has to be three numbers above 0', [dict(good, size=[1, 0, 1])], {}), ('"shape" has to be one of', [dict(good, shape='cube')], {}),
            ('no material "gold"', [dict(good, material='gold')], {}), ('the name is used twice', [good, good], {}),
            ('this is 800', [dict(good, ring=200, mirror='xy')], {}), ('"ring" has to be a whole number', [dict(good, ring=1)], {}),
            ('"image" has to be a file beside', [good], dict(materials={'wood': {'image': 'gone.png'}})), ('"color" has to be "#rrggbb"', [good], dict(materials={'wood': {'color': 'red'}})),
            ('lies on the axis', [dict(name='l', shape='lathe', material='wood', profile=[[0, 0], [0, 1]])], {}), ('Expected 1 to 500 parts', [], {}),
            ('"sides" has to be a whole number from 3', [dict(good, shape='ball', sides=2)], {}), ('the name is used twice (a1', [dict(good, ring=2), dict(good, name='a1')], {}),
            ('hole 1 touches the outline', [plate([[0, .4], [.3, .4], [.3, .6], [0, .6]])], {}), ('hole 1 touches the outline', [plate([[-.3, .4], [.3, .4], [.3, .6], [-.3, .6]])], {}),
            ('hole 1 lies outside', [plate([[2, 0], [3, 0], [3, 1], [2, 1]])], {}), ('hole 2 and hole 1 lie in each other', [plate([[.2, .2], [.8, .2], [.8, .8], [.2, .8]], [[.4, .4], [.6, .4], [.6, .6]])], {}),
            ('the outline crosses', [dict(plate(), outline=[[0, 0], [1, 1], [1, 0], [0, 1]])], {}), ('the outline folds back', [dict(plate(), outline=[[0, 0], [1, 0], [2, 0]])], {}),
            ('the profile crosses', [dict(name='l', shape='lathe', material='wood', profile=[[0, 0], [.2, .5], [.2, 0], [0, .5]])], {}),
            ('needs 2 different points', [dict(name='p', shape='pipe', material='wood', radius=.1, points=[[0, 0, 0], [0, 0, 0]])], {}),
            ('p: the pipe turns back', [dict(name='p', shape='pipe', material='wood', radius=.1, smooth=False, points=[[0, 0, 0], [0, 0, 1], [0, 0, 0]])], {}),
            ('cannot read the picture text.png', [good], dict(materials={'wood': {'image': 'text.png'}})), ('leave out "alpha"', [good], dict(materials={'wood': {'image': 'leaf.png', 'alpha': .5}}))):
        said = make(parts, code=2, **extra)[1]
        expect(text in said, f'no clear refusal: {text} in {said}')
        expect(out.read_bytes() == before, 'a refused description keeps the old result, even with --replace')
    run = subprocess.run([sys.executable, '-B', str(options.script), 'make', str(folder / 'prop.json'), '--out', str(out)], capture_output=True, text=True)
    expect(run.returncode == 2 and 'Add --replace' in run.stderr and out.read_bytes() == before, 'an existing file is kept')
    picture = folder / 'leaf.png'
    said = make([good], '--sheet', str(picture), materials={'wood': {'image': 'leaf.png'}}, code=2)[1]
    expect('leaf.png belongs to the description' in said and picture.read_bytes() == LEAF, 'the picture of a material is never overwritten')
    print('refusals: 25 wrong descriptions named, old results and pictures are kept')


CHECKS = dict(shapes=shapes, copies=copies, problems=problems, results=results, refusals=refusals)
try:
    for name, check in CHECKS.items():
        if options.only in (None, name):
            check()
finally:
    for file in folder.iterdir():
        file.unlink()
    folder.rmdir()
print('PART_CHECKS_OK')
