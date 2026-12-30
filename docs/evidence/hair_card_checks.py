"""Run the code printed in section curves-to-cards on a head with 800 known strands and read the exported GLB back.

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/hair_card_checks.py [-- --references DIR]
"""
from math import cos, pi, sin, sqrt
from pathlib import Path
import random
import runpy
import sys
import tempfile

import bpy
from mathutils import Vector

REPO = Path(__file__).resolve().parents[2]
arguments = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
references = Path(arguments[arguments.index('--references') + 1]) if '--references' in arguments else REPO / 'skills/blender-workshop/references'
Gltf = runpy.run_path(str(REPO / 'skills/blender-workshop/scripts/workshop.py'))['Gltf']
code = (references / 'game-assets.md').read_text(encoding='utf-8').split('<a name="curves-to-cards"></a>')[1].split('```python\n')[1].split('\n```')[0]
STRANDS, POINTS = 800, 6


def expect(condition, message):
    if not condition:
        raise RuntimeError(message)


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.1, segments=48, ring_count=24)
head = bpy.context.object
head.name, head.location, head.rotation_euler, head.scale = 'Head', (.3, .1, 1.6), (.2, .3, .4), (1, 1.4, 1.2)
data = bpy.data.hair_curves.new('Hair')
data.add_curves([POINTS] * STRANDS)
random.seed(1)
for strand in range(STRANDS):
    z, turn = random.uniform(-.1, .95), random.uniform(0, 2 * pi)
    root = Vector((sqrt(1 - z * z) * cos(turn), sqrt(1 - z * z) * sin(turn), z))
    for i in range(POINTS):
        t = i / (POINTS - 1)
        p = root * (.104 + .012 * t) + Vector((0, 0, -.09 * t * t))
        data.points[strand * POINTS + i].position = p if p.length > .108 else p.normalized() * .108
hair = bpy.data.objects.new('Hair', data)
hair.parent = head
bpy.context.scene.collection.objects.link(hair)
bpy.context.view_layer.update()


def nodes():
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder, 'hair.glb')
        bpy.ops.export_scene.gltf(filepath=str(file))
        return {row['name']: 'mesh' in row for row in Gltf(file).rows('nodes')}


expect(nodes() == {'Head': True, 'Hair': False}, 'the exporter treats curves differently now, adapt the section')
exec(code)
cards = bpy.data.objects['HairCards']
expect(len(cards.data.polygons) == STRANDS // 8 * (POINTS - 1), 'every eighth strand becomes one card')
expect(nodes()['HairCards'], 'the cards arrive as a mesh')
into = head.matrix_world.inverted()
outward, uv = 0, cards.data.uv_layers[0].data
for face in cards.data.polygons:
    a, b, c, d = (cards.data.vertices[i].co for i in face.vertices)
    expect(abs((a - b).length - .008) < 1e-5 and abs((c - d).length - .008) < 1e-5, 'the width is in metres although the head is scaled')
    p = into @ face.center
    outward += face.normal.dot(head.matrix_world.to_3x3().inverted().transposed() @ p) > .5 * (head.matrix_world.to_3x3().inverted().transposed() @ p).length
expect(outward > .97 * len(cards.data.polygons), f'only {outward} of {len(cards.data.polygons)} faces look away from the head')
for card in range(STRANDS // 8):
    corners = [uv[i].uv for i in range(card * (POINTS - 1) * 4, (card + 1) * (POINTS - 1) * 4)]
    expect((min(v for _, v in corners), max(v for _, v in corners)) == (0, 1), 'V covers the picture once')
    expect(corners[0][1] == 0 and corners[-1][1] == 1, 'the root is at the bottom of the picture, the tip at the top')
    expect(abs(min(u for u, _ in corners) - card % 4 / 4) < 1e-6 and abs(max(u for u, _ in corners) - card % 4 / 4 - .25) < 1e-6, 'each card shows one lock of the picture')
    first = cards.data.vertices[card * POINTS * 2].co.lerp(cards.data.vertices[card * POINTS * 2 + 1].co, .5)
    expect((first - hair.matrix_world @ data.points[card * 8 * POINTS].position).length < 1e-5, 'the root stays where it grew')
# strands straight along the surface normal have no side of their own; one-point strands have no length
upright, stubs = (bpy.data.hair_curves.new(name) for name in ('Upright', 'Stubs'))
upright.add_curves([3] * 8)
stubs.add_curves([1] * 8)
for i, point in enumerate(upright.points):
    point.position = (i // 3 * .1 - .35, 0, i % 3 * .1)
bpy.ops.mesh.primitive_plane_add(size=2)
floor = bpy.context.object
upright, stubs = (bpy.data.objects.new(data.name, data) for data in (upright, stubs))
for obj in (upright, stubs):
    bpy.context.scene.collection.objects.link(obj)
bpy.context.view_layer.update()
hair_cards(upright, floor)
brush = bpy.data.objects['HairCards.001'].data
expect(len(brush.polygons) == 16 and all(abs(face.area - .0008) < 1e-6 for face in brush.polygons), 'upright strands get their full width')
for wrong in ((head, head), (hair, hair), (stubs, floor)):
    try:
        hair_cards(*wrong)
    except (ValueError, TypeError, AttributeError):
        continue
    raise RuntimeError(f'{wrong[0].name} on {wrong[1].name} was accepted')
print(f'curves alone: an empty; cards: {len(cards.data.polygons) * 2} triangles, {outward} of {len(cards.data.polygons)} faces outward')
print('HAIR_CARDS_OK')
