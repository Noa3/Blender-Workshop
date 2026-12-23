"""Synthetic checks behind the 3.2 sections on scans, generated models, captures and web delivery.

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/outside_assets_checks.py

Run in a fresh background process. Every scene is built here; temporary files are removed again. Nothing is downloaded.
The splat checks need Blender 5.3 and are skipped on older versions.
"""
import math
import os
from pathlib import Path
import random
import re
import struct
import tempfile

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
import numpy as np

FOLDER = tempfile.TemporaryDirectory()
CHAPTER = Path(__file__).resolve().parents[2] / 'skills/blender-workshop/references/production.md'


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def path(name):
    return os.path.join(FOLDER.name, name)


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new('Black')
    if not scene.world.node_tree:
        scene.world.use_nodes = True
    background(scene).inputs['Color'].default_value = (0, 0, 0, 1)
    return scene


def background(scene):
    return next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')


def link(name, data):
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def pick(*objects):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[-1]


def from_bmesh(name, bm):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return link(name, mesh)


def quad(name, width, height, matrix=Matrix()):
    w, h = width / 2, height / 2
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [], [(0, 1, 2, 3)])
    obj = link(name, mesh)
    obj.matrix_world = matrix
    return obj


def material(obj, name):
    mat = bpy.data.materials.new(name)
    if not mat.node_tree:
        mat.use_nodes = True
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return mat.node_tree


def emission(obj, build=None):
    tree = material(obj, 'Glow')
    tree.nodes.clear()
    glow, out = tree.nodes.new('ShaderNodeEmission'), tree.nodes.new('ShaderNodeOutputMaterial')
    tree.links.new(glow.outputs[0], out.inputs['Surface'])
    if build:
        tree.links.new(build(tree), glow.inputs['Color'])


def camera(matrix, **settings):
    cam = link('Camera', bpy.data.cameras.new('Camera'))
    cam.matrix_world = matrix
    for key, value in settings.items():
        setattr(cam.data, key, value)
    bpy.context.scene.camera = cam
    return cam


def render(width, height, samples=64):
    """Scene-linear RGBA of a Cycles CPU render, bottom row first."""
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = 'CPU', samples, False
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = width, height, 100
    scene.render.filepath = path('render.exr')
    settings = scene.render.image_settings
    settings.file_format, settings.color_mode = 'OPEN_EXR', 'RGBA'
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(path('render.exr'))
    pixels = np.array(image.pixels[:]).reshape(height, width, 4)
    bpy.data.images.remove(image)
    return pixels


def shape(mesh):
    """Open edges, separate parts and enclosed volume."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    left, parts = set(bm.verts), 0
    while left:
        parts += 1
        stack = [left.pop()]
        while stack:
            for edge in stack.pop().link_edges:
                for vert in edge.verts:
                    if vert in left:
                        left.remove(vert)
                        stack.append(vert)
    result = sum(len(e.link_faces) == 1 for e in bm.edges), parts, bm.calc_volume()
    bm.free()
    return result


def unwrap(obj):
    pick(obj)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.01)
    bpy.ops.object.mode_set(mode='OBJECT')


def merge(obj, distance=1e-6):
    """Merge by Distance as a person runs it: the operator in Edit Mode, here with its smallest distance."""
    pick(obj)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=distance)
    bpy.ops.object.mode_set(mode='OBJECT')


def corner_normals(mesh):
    normals = [c.vector.copy() for c in mesh.corner_normals]
    return {tuple(round(v, 3) for v in (*face.center, *mesh.vertices[mesh.loops[i].vertex_index].co)): normals[i]
            for face in mesh.polygons for i in face.loop_indices}


def gltf_seams():
    fresh()
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=.4, matrix=Matrix.Diagonal((1, 1, 1.2, 1)))
    obj = from_bmesh('Body', bm)
    obj.data.polygons.foreach_set('use_smooth', [True] * len(obj.data.polygons))
    unwrap(obj)
    whole = len(obj.data.vertices)
    bpy.ops.export_scene.gltf(filepath=path('body.glb'), export_format='GLB')
    seen = {}
    for merged in (False, True):
        fresh()
        bpy.ops.import_scene.gltf(filepath=path('body.glb'))
        obj = next(o for o in bpy.data.objects if o.type == 'MESH')
        arrived = len(obj.data.vertices), *shape(obj.data)[:2]
        if merged:
            merge(obj)
            check((len(obj.data.vertices), *shape(obj.data)[:2]) == (whole, 0, 1), 'Merging did not restore the body')
        obj.modifiers.new('Less', 'DECIMATE').ratio = .1
        seen[merged] = shape(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh())[:2]
    print('SEAMS body of %d vertices arrives with %d, %d open edges, %d parts' % (whole, *arrived))
    print('SEAMS decimated to a tenth: %d open edges in %d parts; merged first: %d in %d' % (*seen[False], *seen[True]))
    check(arrived[0] > whole and arrived[1] > 0 and seen[False][0] > 0 and seen[True] == (0, 1), 'Seams behaved differently')

    # Hard edges: do the stored normals survive the merge? The distance counts in units of the mesh, not of the scene.
    fresh()
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.5, depth=1)
    obj = bpy.context.object
    obj.data.polygons.foreach_set('use_smooth', [len(p.vertices) == 4 for p in obj.data.polygons])
    bpy.ops.export_scene.gltf(filepath=path('edges.glb'), export_format='GLB')
    bent = {}
    for way in ('operator', 'bmesh.ops'):
        fresh()
        bpy.ops.import_scene.gltf(filepath=path('edges.glb'))
        obj = next(o for o in bpy.data.objects if o.type == 'MESH')
        stored = corner_normals(obj.data)
        if way == 'operator':
            merge(obj)
        else:
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
            bm.to_mesh(obj.data)
            bm.free()
        check(shape(obj.data)[:2] == (0, 1), 'The cylinder is still open')
        after = corner_normals(obj.data)
        check(after.keys() == stored.keys(), 'The corners cannot be compared')
        bent[way] = max(math.degrees(stored[k].angle(after[k], 0)) for k in stored)
    print('SEAMS stored normals after merging a hard-edged cylinder: Merge by Distance bends them by %.1f degrees, bmesh.ops.remove_doubles by %.1f' % tuple(bent.values()))
    check(bent['operator'] < .1 and bent['bmesh.ops'] > 1, 'Merging treats stored normals differently')
    left = {}
    for scale in (1, 1000):
        fresh()
        mesh = bpy.data.meshes.new('Pair')
        mesh.from_pydata([(0, 0, 0), (5e-6, 0, 0)], [], [])
        obj = link('Pair', mesh)
        obj.scale = (scale,) * 3
        merge(obj, 1e-5)
        left[scale] = len(obj.data.vertices)
    print('SEAMS distance 0.00001 joins two points 5 mm apart on an object scaled by 1000:', left[1000] == 1)
    check(left == {1: 1, 1000: 1}, 'The merge distance follows the object scale now')


    # Two closed boxes that share the place of one face: merged as a whole they grow together.
    fresh()
    bm = bmesh.new()
    for x in (0, 1):
        bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((x, 0, 0)))
    obj = from_bmesh('Touching', bm)
    merge(obj)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    crowded = sum(len(e.link_faces) > 2 for e in bm.edges)
    bm.free()
    print('SEAMS two touching boxes after merging the whole object: %d part, %d edges with more than two faces' % (shape(obj.data)[1], crowded))
    check((shape(obj.data)[1], crowded) == (1, 4), 'Touching parts are merged differently')


def cloth_voxels():
    parts = {}
    for case in ('no wall', 'wall as a modifier', 'wall applied'):
        fresh()
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=.2, depth=1, end_fill_type='NOTHING')
        obj = bpy.context.object
        if case != 'no wall':
            solid = obj.modifiers.new('Wall', 'SOLIDIFY')
            solid.thickness, solid.offset = .01, 0
            if case == 'wall applied':
                bpy.ops.object.modifier_apply(modifier='Wall')
        obj.data.remesh_voxel_size = .02
        bpy.ops.object.voxel_remesh()
        parts[case] = shape(obj.data)
        print('CLOTH open tube, %s (1 cm), voxel 2 cm: %d parts, volume %.4f m3' % (case, *parts[case][1:]))
    check(all(parts[case][1] > 1 and abs(parts[case][2]) < 1e-3 for case in ('no wall', 'wall as a modifier')), 'An open sheet should fall apart')
    check(parts['wall applied'][1] == 1 and parts['wall applied'][2] > .01, 'A wall should keep it whole')


def quadriflow():
    def sheet(bm):
        bmesh.ops.create_grid(bm, x_segments=24, y_segments=24, size=1)

    def turned(bm):
        sheet(bm)
        bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.index % 3 == 0])

    def fin(bm):
        sheet(bm)
        middle = [e for e in bm.edges if all(abs(v.co.y) < 1e-4 for v in e.verts)]
        for part in bmesh.ops.extrude_edge_only(bm, edges=middle)['geom']:
            if isinstance(part, bmesh.types.BMVert):
                part.co.z += .3
    seen = {}
    for name, build in (('an open sheet', sheet), ('faces turned the other way', turned), ('three faces on one edge', fin)):
        fresh()
        bm = bmesh.new()
        build(bm)
        obj = from_bmesh('Sheet', bm)
        obj.data.uv_layers.new(name='UVMap')
        pick(obj)
        seen[name] = bpy.ops.object.quadriflow_remesh(target_faces=225, seed=1) == {'FINISHED'}, len(obj.data.uv_layers)
        print('QUADRIFLOW %s: %s, %d UV layers left' % (name, 'accepted' if seen[name][0] else 'refused', seen[name][1]))
    check(list(seen.values()) == [(True, 0), (False, 1), (False, 1)], 'QuadriFlow accepts other meshes now')

    widest = {}
    for keep in (True, False):
        fresh()
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.5)
        mesh = bpy.context.object.data
        mesh.remesh_voxel_size, mesh.use_remesh_preserve_attributes = .05, keep
        bpy.ops.object.voxel_remesh()
        spans = [[mesh.uv_layers[0].uv[i].vector.x for i in p.loop_indices] for p in mesh.polygons] if len(mesh.uv_layers) else [[0, 0]]
        widest[keep] = max(max(span) - min(span) for span in spans)
    print('VOXELS UV map after a voxel remesh: with Preserve Attributes one face of 5 cm spans %.0f%% of the picture, without there is none' % (100 * widest[True]))
    check(widest[True] > .9 and widest[False] == 0, 'Voxel Remesh treats UV maps differently')


def bake_rays():
    """Where the rays of Selected to Active start and end. The original glows red, the next part green."""
    def hit(original, extrusion, limit=0, beyond=None):
        scene = fresh()
        low = quad('Low', 2, 2)
        unwrap(low)
        sources = []
        for height, color in ((original, (1, 0, 0, 1)), (beyond, (0, 1, 0, 1))):
            if height is not None:
                sources.append(quad('Source', 2, 2, Matrix.Translation((0, 0, height))))
                emission(sources[-1])
                next(n for n in sources[-1].active_material.node_tree.nodes if n.type == 'EMISSION').inputs['Color'].default_value = color
        image = bpy.data.images.new('Bake', 8, 8, float_buffer=True, is_data=True)
        tree = material(low, 'Target')
        node = tree.nodes.new('ShaderNodeTexImage')
        node.image = image
        tree.nodes.active = node
        scene.render.engine = 'CYCLES'
        scene.cycles.device, scene.cycles.samples = 'CPU', 1
        bake = scene.render.bake
        bake.use_selected_to_active, bake.cage_extrusion, bake.max_ray_distance, bake.margin = True, extrusion, limit, 0
        bpy.context.view_layer.update()
        pick(*sources, low)
        bpy.ops.object.bake(type='EMIT')
        red, green = np.array(image.pixels[:]).reshape(8, 8, 4)[3:5, 3:5, :2].mean((0, 1))
        return 'original' if red > .9 else 'next part' if green > .9 else 'nothing'
    seen = {'original 5 cm behind the new mesh, extrusion 0': hit(-.05, 0),
            'original 5 cm in front, extrusion 4 cm': hit(.05, .04),
            'original 5 cm in front, extrusion 6 cm': hit(.05, .06),
            'original 5 cm and next part 8 cm in front, extrusion 10 cm': hit(.05, .1, beyond=.08),
            'original missing, next part 50 cm behind': hit(None, .06, beyond=-.5),
            'the same with a limit of 20 cm': hit(None, .06, .2, beyond=-.5),
            'original 5 cm behind, extrusion 6 cm, limit 8 cm': hit(-.05, .06, .08),
            'original 5 cm behind, extrusion 6 cm, limit 12 cm': hit(-.05, .06, .12)}
    for case, found in seen.items():
        print('BAKE', case + ':', found)
    check(list(seen.values()) == ['original', 'nothing', 'original', 'next part', 'next part', 'nothing', 'nothing', 'original'], 'Bake rays start or end elsewhere')


def bake_extrusion():
    """The source glows with its own position, so each texel says which point it was taken from."""
    size, wrong = 256, {}
    for extrusion in (0, .01, .02, .03, .1):
        scene = fresh()
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=.5, matrix=Matrix.Diagonal((.5, .5, 1, 1)))
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=.4,       # an arm, 4 cm beside the body
                                  matrix=Matrix.Translation((.33, 0, 0)) @ Matrix.Diagonal((.1, .1, 1, 1)))
        source = from_bmesh('Source', bm)
        low = link('Low', source.data.copy())
        pick(low)
        low.modifiers.new('Less', 'DECIMATE').ratio = .06
        bpy.ops.object.modifier_apply(modifier='Less')
        unwrap(low)
        for obj in (source, low):
            obj.data.polygons.foreach_set('use_smooth', [True] * len(obj.data.polygons))

        def position(tree):
            place, lift = tree.nodes.new('ShaderNodeNewGeometry'), tree.nodes.new('ShaderNodeVectorMath')
            lift.inputs[1].default_value = (1, 1, 1)
            tree.links.new(place.outputs['Position'], lift.inputs[0])
            return lift.outputs[0]
        emission(source, position)
        image = bpy.data.images.new('Bake', size, size, float_buffer=True, is_data=True)
        tree = material(low, 'Target')
        node = tree.nodes.new('ShaderNodeTexImage')
        node.image = image
        tree.nodes.active = node
        scene.render.engine = 'CYCLES'
        scene.cycles.device, scene.cycles.samples = 'CPU', 1
        bake = scene.render.bake
        bake.use_selected_to_active, bake.cage_extrusion, bake.max_ray_distance, bake.margin = True, extrusion, 0, 0
        pick(source, low)
        bpy.ops.object.bake(type='EMIT')
        found = np.array(image.pixels[:]).reshape(size, size, 4)[..., :3] - 1
        wanted = positions(low.data, size)
        inside = ~np.isnan(wanted[..., 0])
        wrong[extrusion] = float((np.linalg.norm(found[inside] - wanted[inside], axis=1) > .03).mean())
    print('BAKE texels that stayed empty or came from more than 3 cm away, 1 m figure, arm 4 cm beside the body:',
          ', '.join('extrusion %g%%: %.1f%%' % (100 * k, 100 * v) for k, v in wrong.items()))
    check(wrong[0] > .5 and max(wrong[.01], wrong[.02], wrong[.03]) < .001 and wrong[.1] > .02, 'Bake extrusion behaved differently')


def positions(mesh, size):
    """The surface point under the centre of each texel."""
    mesh.calc_loop_triangles()
    result = np.full((size, size, 3), np.nan)
    for tri in mesh.loop_triangles:
        uv = np.array([mesh.uv_layers[0].uv[i].vector for i in tri.loops]) * size
        co = np.array([mesh.vertices[i].co for i in tri.vertices])
        low, high = np.floor(uv.min(0)).astype(int).clip(0, size - 1), np.ceil(uv.max(0)).astype(int).clip(0, size - 1)
        grid = np.stack(np.meshgrid(np.arange(low[0], high[0] + 1), np.arange(low[1], high[1] + 1)), axis=-1) + .5
        basis = np.array([uv[0] - uv[2], uv[1] - uv[2]]).T
        if abs(np.linalg.det(basis)) < 1e-12:
            continue
        ab = (grid - uv[2]) @ np.linalg.inv(basis).T
        weight = np.concatenate([ab, 1 - ab.sum(-1, keepdims=True)], axis=-1)
        inside = (weight >= 0).all(-1)
        result[low[1]:high[1] + 1, low[0]:high[0] + 1][inside] = (weight @ co)[inside]
    return result


def dressed_arm(extras):
    bm = bmesh.new()

    def tube(radius, start, stop, rows, caps):
        rings = [[bm.verts.new((radius * math.cos(math.tau * i / 24), radius * math.sin(math.tau * i / 24),
                                start + (stop - start) * k / rows)) for i in range(24)] for k in range(rows + 1)]
        for a, b in zip(rings, rings[1:]):
            for i in range(24):
                bm.faces.new((a[i], a[(i + 1) % 24], b[(i + 1) % 24], b[i]))
        if caps:
            bm.faces.new(rings[0][::-1])
            bm.faces.new(rings[-1])
    tube(.12, 0, 1.8, 40, True)
    if extras:
        tube(.14, .3, 1.5, 20, False)
        bmesh.ops.create_cube(bm, size=.03, matrix=Matrix.Translation((.135, 0, .9)))
    return from_bmesh('Arm', bm)


def automatic_weights(obj):
    rig = link('Rig', bpy.data.armatures.new('Rig'))
    pick(rig)
    bpy.ops.object.mode_set(mode='EDIT')
    parent = None
    for k in range(3):
        bone = rig.data.edit_bones.new('bone%d' % k)
        bone.head, bone.tail, bone.parent = (0, 0, .6 * k), (0, 0, .6 * (k + 1)), parent
        parent = bone
    bpy.ops.object.mode_set(mode='OBJECT')
    pick(obj, rig)
    return bpy.ops.object.parent_set(type='ARMATURE_AUTO')


def weight_sums(obj):
    return [sum(g.weight for g in v.groups) for v in obj.data.vertices]


def skipped_weights():
    fresh()
    obj = dressed_arm(True)
    answer, extras = automatic_weights(obj), 24 * 21 + 8
    bare = sum(w < 1e-4 for w in weight_sums(obj))
    print('WEIGHTS automatic weights answer %s; %d of %d vertices got none (sleeve and button have %d)' % (answer, bare, len(obj.data.vertices), extras))
    check(answer == {'FINISHED'} and bare == extras, 'Automatic weights behaved differently')
    bpy.ops.export_scene.gltf(filepath=path('rig.glb'), export_format='GLB')
    fresh()
    bpy.ops.import_scene.gltf(filepath=path('rig.glb'))
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    print('WEIGHTS joints after a glTF round trip:', [b.name for b in rig.data.bones])
    check('neutral_bone' in rig.data.bones, 'The exporter no longer adds neutral_bone')

    fresh()
    obj = dressed_arm(True)
    proxy = link('Proxy', obj.data.copy())
    pick(proxy)
    proxy.data.remesh_voxel_size = .018
    bpy.ops.object.voxel_remesh()
    automatic_weights(proxy)
    for group in proxy.vertex_groups:
        obj.vertex_groups.new(name=group.name)
    copy = obj.modifiers.new('Copy', 'DATA_TRANSFER')
    copy.object, copy.use_vert_data, copy.data_types_verts = proxy, True, {'VGROUP_WEIGHTS'}
    copy.vert_mapping, copy.layers_vgroup_select_src, copy.layers_vgroup_select_dst = 'POLYINTERP_NEAREST', 'ALL', 'NAME'
    pick(obj)
    bpy.ops.object.modifier_apply(modifier='Copy')
    sums = weight_sums(obj)
    print('WEIGHTS copied from a closed voxel proxy: smallest sum %.3f, largest %.3f' % (min(sums), max(sums)))
    check(min(sums) > .95 and max(sums) < 1.001, 'The proxy left vertices without weights')


def solved_camera():
    """Runs the block printed in the section solved-camera, with OpenCV axes and pixels counted from the image corner."""
    recipe = re.search(r'<a name="solved-camera"></a>.*?```python\n(.*?)```', CHAPTER.read_text(encoding='utf-8'), re.S)[1]
    scene, rng = fresh(), np.random.default_rng(3)
    scene.render.resolution_percentage = 50          # a setting the block has to put right

    def error(K, size, fit='HORIZONTAL'):
        turn, _ = np.linalg.qr(rng.normal(size=(3, 3)))
        pose = np.column_stack([turn * np.sign(np.linalg.det(turn)), rng.normal(size=3)])
        names = dict(K=K, world_to_camera=pose.tolist(), W=size[0], H=size[1])
        exec(recipe, names)
        cam = names['cam']
        check(scene.camera == cam and scene.render.resolution_percentage == 100, 'The printed block leaves another camera or a reduced picture')
        cam.data.sensor_fit = fit
        bpy.context.view_layer.update()
        worst = 0
        for _ in range(200):
            ahead = np.array([rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(2, 9)])
            u, v, w = np.array(K) @ ahead
            seen = world_to_camera_view(scene, cam, Vector(pose[:, :3].T @ (ahead - pose[:, 3])))
            worst = max(worst, math.hypot(seen.x * size[0] - u / w, (1 - seen.y) * size[1] - v / w))
        return worst
    cases = {'landscape': ([[1500, 0, 960], [0, 1500, 540], [0, 0, 1]], (1920, 1080)),
             'principal point off centre': ([[1500, 0, 1010], [0, 1500, 500], [0, 0, 1]], (1920, 1080)),
             'portrait': ([[1450, 0, 548], [0, 1450, 940], [0, 0, 1]], (1080, 1920)),
             'fx above fy': ([[1500, 0, 960], [0, 1420, 540], [0, 0, 1]], (1920, 1080)),
             'fy above fx': ([[1420, 0, 930], [0, 1500, 560], [0, 0, 1]], (1920, 1080))}
    worst = max(error(*case) for case in cases.values() for _ in range(5))
    auto = error(*cases['portrait'], 'AUTO')
    print('CAMERA five pinhole models: at most %.4f px off; portrait with sensor fit Auto: %.0f px off' % (worst, auto))
    check(worst < .01 and auto > 100, 'The camera recipe does not match the pinhole model')


def far_from_origin():
    fresh()
    for offset in (1_000, 100_000, 1_000_000, 2_600_000):
        mesh = bpy.data.meshes.new('Grid')
        mesh.from_pydata([(offset + .1 * i, 0, 0) for i in range(9)], [], [])
        stored = np.array([v.co.x for v in mesh.vertices]) - offset
        worst = float(np.abs(stored - .1 * np.arange(9)).max())
        print('FAR a 0.1 m grid %9d m from the origin is off by up to %.4f m' % (offset, worst))
    check(abs(worst - .1) < 1e-6, 'Expected collapsed grid points at 2,600 km')
    radius, minor = 6378137, 6356752.3142
    for name, latitude in (('Rome', 41.9), ('Pilatus', 46.98), ('Berlin', 52.52), ('Oslo', 59.91)):
        angle, step = math.radians(latitude), 1e-5
        drawn = radius * math.log(math.tan(math.pi / 4 + (angle + step) / 2) / math.tan(math.pi / 4 + (angle - step) / 2))
        # Meridian radius of the WGS 84 ellipsoid.
        squash = 1 - (minor / radius) ** 2
        real = 2 * step * radius * (1 - squash) / (1 - squash * math.sin(angle) ** 2) ** 1.5
        print('MERCATOR %-8s stretches the ground %.2f times, 1 / cos(latitude) is %.2f' % (name, drawn / real, 1 / math.cos(angle)))
        check(abs(drawn / real * math.cos(angle) - 1) < .005, 'Mercator stretch is not 1 / cos(latitude)')


def texture_size():
    wall, texture = (4, 3), (2, 2)                       # metres
    uv = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float)
    corner = uv * wall

    def repeat(scale):                                   # metres covered by one repeat, along and up
        return [float(np.linalg.norm(corner[b] - corner[a]) / np.linalg.norm((uv[b] - uv[a]) * scale)) for a, b in ((0, 1), (1, 2))]
    each = repeat((wall[0] / texture[0], wall[1] / texture[1]))
    one = repeat((math.sqrt(wall[0] * wall[1] / (texture[0] * texture[1])),) * 2)
    print('TILES 4 x 3 m wall, 2 x 2 m texture: scale per axis repeats every %.2f x %.2f m, one shared factor every %.2f x %.2f m' % (*each, *one))
    check(each == [2, 2] and one[0] > 2.3 and one[1] < 1.74, 'Texture scale arithmetic changed')

    # Cube Projection reads the proportions of the picture in the material.
    def covered(size, pixels, **options):
        fresh()
        obj = quad('Wall', *wall)
        obj.data.transform(Matrix.Rotation(math.radians(90), 4, 'X'))
        tree = material(obj, 'Bricks')
        tree.nodes.new('ShaderNodeTexImage').image = bpy.data.images.new('Bricks', *pixels)
        pick(obj)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.cube_project(cube_size=size, **options)
        bpy.ops.object.mode_set(mode='OBJECT')
        span = np.ptp([uv.vector[:] for uv in obj.data.uv_layers.active.uv], axis=0)
        return tuple(round(float(w / s), 3) for w, s in zip(wall, span))
    seen = {'square picture, size 2': covered(2, (64, 64)), 'picture 2:1, size 1': covered(1, (128, 64)), 'picture 1:2, size 1': covered(1, (64, 128)),
            'picture 2:1, size 2, Correct Aspect off': covered(2, (128, 64), correct_aspect=False)}
    for case, size in seen.items():
        print('TILES Cube Projection, %s: one repeat covers %g x %g m' % (case, *size))
    check(list(seen.values()) == [(2, 2), (2, 1), (1, 2), (2, 2)], 'Cube Projection measures pictures differently')

    # Where do the right side and the top of a picture of 2 x 2 m point, on faces that look along each axis or stand oblique?
    axes = {'+X': (1, 0, 0), '-X': (-1, 0, 0), '+Y': (0, 1, 0), '-Y': (0, -1, 0), '+Z': (0, 0, 1), '-Z': (0, 0, -1)}

    def projected(normal):
        normal = Vector(normal).normalized()
        up = Vector((0, 1, 0)) if abs(normal.z) > .7 else Vector((0, 0, 1))
        right = up.cross(normal).normalized()            # as seen from outside
        up = normal.cross(right)
        fresh()
        mesh = bpy.data.meshes.new('Face')
        mesh.from_pydata([-right - up, right - up, right + up, up - right], [], [(0, 1, 2, 3)])
        obj = link('Face', mesh)
        pick(obj)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.cube_project(cube_size=2)
        bpy.ops.object.mode_set(mode='OBJECT')
        corners = [mesh.uv_layers.active.uv[i].vector for i in range(4)]
        across, along = (corners[1] - corners[0]) / 2, (corners[3] - corners[0]) / 2          # change per metre
        cube = [right * across[i] + up * along[i] for i in range(2)]

        ramp = np.ones((64, 64, 4), np.float32)                                               # red grows with U, green with V
        ramp[..., 0], ramp[..., 1] = np.arange(64) / 64, np.arange(64)[:, None] / 64
        image = bpy.data.images.new('Ramp', 64, 64, float_buffer=True, is_data=True)
        image.pixels.foreach_set(ramp.ravel())

        def boxed(tree):
            place, size, picture = (tree.nodes.new('ShaderNode' + n) for n in ('TexCoord', 'Mapping', 'TexImage'))
            size.inputs['Scale'].default_value = size.inputs['Location'].default_value = (.5, .5, .5)
            picture.image, picture.projection = image, 'BOX'
            tree.links.new(place.outputs['Object'], size.inputs[0])
            tree.links.new(size.outputs[0], picture.inputs[0])
            return picture.outputs[0]
        emission(obj, boxed)
        view = Matrix((right, up, normal)).transposed().to_4x4()
        camera(Matrix.Translation(normal * 5) @ view, type='ORTHO', ortho_scale=1.6)
        seen = render(32, 32, 4)
        box = [right * float(seen[:, 24, i].mean() - seen[:, 8, i].mean()) / .8 + up * float(seen[24, :, i].mean() - seen[8, :, i].mean()) / .8
               for i in range(2)]
        return cube, box

    def side(direction):
        return max(axes, key=lambda name: Vector(axes[name]).dot(direction))
    ways = {name: [tuple(map(side, kind)) for kind in projected(normal)] for name, normal in axes.items()}
    for name, (cube, box) in ways.items():
        print('TILES face looking %s: right side and top of the picture point to %s, %s with Cube Projection, to %s, %s with Box' % (name, *cube, *box))
    check(all(way[1] == '+Z' for name in ('+X', '-X', '+Y', '-Y') for way in ways[name]), 'A wall no longer shows the picture upright')
    check([ways[name][k][1] for name in ('+Z', '-Z') for k in (0, 1)] == ['+Y', '+X'] * 2, 'Floors show the picture differently')
    mirrored = {k: [name for name, way in ways.items() if Vector(axes[way[k][1]]).cross(Vector(axes[name])).dot(Vector(axes[way[k][0]])) < 0] for k in (0, 1)}
    print('TILES mirrored by Cube Projection: %s; by Box: %s' % (', '.join(mirrored[0]), ', '.join(mirrored[1]) or 'none'))
    check(mirrored == {0: ['-X', '+Y', '-Z'], 1: []}, 'Other faces are mirrored now')
    slope = [.5 / min(v.length for v in kind) for kind in projected((0, -math.sin(math.radians(44)), math.cos(math.radians(44))))]
    print('TILES on a slope of 44 degrees one repeat is %.2f times too long with Cube Projection, %.2f times with Box' % tuple(slope))
    check(all(abs(s - 1 / math.cos(math.radians(44))) < .03 for s in slope), 'Slopes are treated differently')


def stable_seeds():
    names = ['Tree.%03d' % i for i in range(12)]
    more = sorted([*names, 'Tree.004b'])

    def shared(items):
        source = random.Random(7)
        return {name: source.random() for name in items}

    def own(items):
        return {name: random.Random(f'7:{name}').random() for name in items}
    moved = {label: sum(rule(names)[n] != rule(more)[n] for n in names) for label, rule in (('shared', shared), ('own', own))}
    print('SEEDS one tree added: %d of 12 others move with a shared generator, %d with one per name' % (moved['shared'], moved['own']))
    check(moved == {'shared': 7, 'own': 0}, 'Seeding behaved differently')

    # The same question in Geometry Nodes: a random value per ID, before and after one of twelve points is deleted.
    def values(delete, keep_id):
        fresh()
        mesh = bpy.data.meshes.new('Points')
        mesh.from_pydata([(i, 0, 0) for i in range(12)], [], [])
        obj = link('Points', mesh)
        group = bpy.data.node_groups.new('Values', 'GeometryNodeTree')
        for way in ('INPUT', 'OUTPUT'):
            group.interface.new_socket('Geometry', in_out=way, socket_type='NodeSocketGeometry')
        new, wire = group.nodes.new, group.links.new
        flow = new('NodeGroupInput').outputs[0]
        if keep_id:
            named = new('GeometryNodeSetID')
            wire(new('GeometryNodeInputIndex').outputs[0], named.inputs['ID'])
            wire(flow, named.inputs[0])
            flow = named.outputs[0]
        if delete:
            gone, equal = new('GeometryNodeDeleteGeometry'), new('FunctionNodeCompare')
            equal.data_type, equal.operation = 'INT', 'EQUAL'
            number = [s for s in equal.inputs if s.type == 'INT']
            number[1].default_value = 4
            wire(new('GeometryNodeInputIndex').outputs[0], number[0])
            wire(equal.outputs[0], gone.inputs['Selection'])
            wire(flow, gone.inputs[0])
            flow = gone.outputs[0]
        store, chance = new('GeometryNodeStoreNamedAttribute'), new('FunctionNodeRandomValue')
        store.inputs['Name'].default_value = 'value'
        wire(new('GeometryNodeInputID').outputs[0], chance.inputs['ID'])
        wire(chance.outputs['Value'], next(s for s in store.inputs if s.name == 'Value' and s.enabled))
        wire(flow, store.inputs[0])
        wire(store.outputs[0], new('NodeGroupOutput').inputs[0])
        obj.modifiers.new('Values', 'NODES').node_group = group
        shown = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        return {round(v.co.x): shown.attributes['value'].data[v.index].value for v in shown.vertices}
    moved = {}
    for keep_id in (False, True):
        whole, less = values(False, keep_id), values(True, keep_id)
        check(len(whole) == 12 and len(less) == 11 and len(set(whole.values())) == 12, 'The node group is wired wrongly')
        moved[keep_id] = sum(whole[x] != less[x] for x in less)
    print('SEEDS Geometry Nodes, one point deleted: %d of 11 others change without an ID, %d with Set ID before it' % (moved[False], moved[True]))
    check(moved == {False: 7, True: 0}, 'The ID node behaves differently')


def mirror_focus():
    def contrast(focus):
        fresh()
        upright = Matrix.Rotation(math.radians(90), 4, 'X')
        mirror = quad('Mirror', 2, 2, Matrix.Translation((0, 2, 0)) @ upright)
        tree = material(mirror, 'Mirror')
        shader = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
        shader.inputs['Metallic'].default_value, shader.inputs['Roughness'].default_value = 1, 0
        card = quad('Subject', 3, 3, Matrix.Translation((0, -3, 0)) @ upright)

        def stripes(tree):
            place, split = tree.nodes.new('ShaderNodeNewGeometry'), tree.nodes.new('ShaderNodeSeparateXYZ')
            fold, cut = tree.nodes.new('ShaderNodeMath'), tree.nodes.new('ShaderNodeMath')
            fold.operation, cut.operation = 'PINGPONG', 'GREATER_THAN'
            fold.inputs[1].default_value, cut.inputs[1].default_value = .02, .01
            tree.links.new(place.outputs['Position'], split.inputs[0])
            tree.links.new(split.outputs['X'], fold.inputs[0])
            tree.links.new(fold.outputs[0], cut.inputs[0])
            return cut.outputs[0]
        emission(card, stripes)
        cam = camera(upright, lens=85)
        cam.data.dof.use_dof, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = True, focus, 1
        row = render(160, 24, 256)[6:18, :, 0].mean(0)
        return float(row.std() / row.mean())
    seen = {focus: contrast(focus) for focus in (2, 3, 7)}
    print('MIRROR 2 m ahead, subject 5 m from it: stripe contrast %.2f focused on the glass, %.2f on the straight distance, %.2f on 2 + 5 m' % tuple(seen.values()))
    check(seen[7] > 5 * max(seen[2], seen[3]), 'The reflection should be sharp at the summed distance')


def panorama_shift():
    width, upright = 1920, Matrix.Rotation(math.radians(90), 4, 'X')

    def ball(side, depth):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.006 * depth, location=(side, depth, 0))
        emission(bpy.context.object)

    def middle(pixels):
        row = pixels[..., 0].sum(0)
        return float((row * (np.arange(len(row)) + .5)).sum() / row.sum())
    for side, depth, lens, moves in ((0, 5, 35, ((0, 0), (.1, 0))), (0, 100, 35, ((0, 0), (.1, 0))), (3, 4, 20, ((.1, 0), (0, .1)))):
        fresh()
        ball(side, depth)
        # Looking along +X makes the picture fit the world without a rotation.
        cam = camera(Matrix.Rotation(math.radians(-90), 4, 'Z') @ upright, type='PANO')
        holder = cam.data if hasattr(cam.data, 'panorama_type') else cam.data.cycles
        holder.panorama_type = 'EQUIRECTANGULAR'
        render(8192, 4096, 4)
        os.replace(path('render.exr'), path('panorama.exr'))
        for right, ahead in moves:
            fresh()
            ball(side, depth)
            camera(Matrix.Translation((right, ahead, 0)) @ upright, lens=lens)
            real = middle(render(width, 270, 16))
            scene = fresh()
            tree = scene.world.node_tree
            picture = tree.nodes.new('ShaderNodeTexEnvironment')
            picture.image = bpy.data.images.load(path('panorama.exr'))
            tree.links.new(picture.outputs[0], background(scene).inputs['Color'])
            camera(Matrix.Translation((right, ahead, 0)) @ upright, lens=lens)
            shift = abs(middle(render(width, 270, 16)) - real)
            focal = lens / 36 * width
            wanted = focal * right / depth if right else focal * side * (1 / (depth - ahead) - 1 / depth)
            print('PANORAMA %d mm, object %d m to the side and %3d m deep, camera moved %.1f m sideways, %.1f m ahead: %.1f px off, formula %.1f'
                  % (lens, side, depth, right, ahead, shift, wanted))
            check(abs(shift - wanted) < .3, 'The panorama formula does not hold')

    # With sensor fit Auto the sensor width belongs to the longer side. Moves to the side and upwards count alike.
    scene, shifts = fresh(), []
    cam = camera(Matrix(), lens=35)
    check(cam.data.sensor_fit == 'AUTO', 'New cameras have another sensor fit')
    for size in ((1920, 1080), (1080, 1920)):
        scene.render.resolution_x, scene.render.resolution_y = size
        for move in ((.1, 0, 0), (0, .1, 0)):
            seen = []
            for matrix in (Matrix(), Matrix.Translation(move)):
                cam.matrix_world = matrix
                bpy.context.view_layer.update()
                seen.append(world_to_camera_view(scene, cam, Vector((.5, .3, -5))))
            shifts.append(math.hypot((seen[1].x - seen[0].x) * size[0], (seen[1].y - seen[0].y) * size[1]))
    print('PANORAMA 35 mm, 5 m deep, 10 cm to the side or up, 1920 x 1080 and 1080 x 1920:', ', '.join('%.1f px' % s for s in shifts))
    check(max(abs(s - 35 / 36 * 1920 * .1 / 5) for s in shifts) < .1, 'The longer side no longer sets the scale')


def write_splats(name, splats):
    names = ['x', 'y', 'z', 'nx', 'ny', 'nz', 'f_dc_0', 'f_dc_1', 'f_dc_2', 'opacity',
             'scale_0', 'scale_1', 'scale_2', 'rot_0', 'rot_1', 'rot_2', 'rot_3']
    with open(path(name), 'wb') as file:
        file.write(('ply\nformat binary_little_endian 1.0\nelement vertex %d\n' % len(splats)
                    + ''.join(f'property float {n}\n' for n in names) + 'end_header\n').encode())
        for centre, color, opacity, size in splats:
            file.write(struct.pack('<17f', *centre, 0, 0, 0, *[(c - .5) / .28209479177387814 for c in color],
                                   math.log(opacity / (1 - opacity)), *map(math.log, size), 1, 0, 0, 0))


def splats():
    if bpy.app.version < (5, 3, 0):
        print('SPLATS skipped, needs Blender 5.3')
        return
    down = Matrix.Translation((0, 0, 8))

    def load(name):
        scene = fresh()
        bpy.ops.wm.ply_import(filepath=path(name))
        return scene, next(o for o in bpy.data.objects if o.type == 'POINTCLOUD')

    def mean(pixels, x, y):
        i, j = int(40 + 20 * x), int(40 + 20 * y)
        return pixels[j - 2:j + 3, i - 2:i + 3].reshape(-1, 4).mean(0)

    trained = (.8, .4, .2)
    write_splats('ground.ply', [((x * .1, y * .1, 0), trained, .99, (.1, .1, .01)) for x in range(-22, 23) for y in range(-22, 23)])
    scene, _ = load('ground.ply')
    camera(down, type='ORTHO', ortho_scale=4)
    scene.render.film_transparent = True
    shown, settings = {}, scene.render.image_settings
    for view in ('Standard', 'AgX'):
        scene.view_settings.view_transform = view
        render(80, 80)
        settings.file_format, settings.color_depth, scene.render.filepath = 'PNG', '8', path('view.png')
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(path('view.png'))
        shown[view] = np.array(image.pixels[:]).reshape(80, 80, -1)[38:43, 38:43, :3].reshape(-1, 3).mean(0).round(3).tolist()
    print('SPLATS trained color', trained, 'renders as', shown)
    check(max(abs(a - b) for a, b in zip(shown['Standard'], trained)) < .005 < abs(shown['AgX'][0] - .8), 'Splat colors changed')

    # A sun, a floating square and a shadow catcher just above the captured ground.
    scene, ground = load('ground.ply')
    camera(down, type='ORTHO', ortho_scale=4)
    sun = link('Sun', bpy.data.lights.new('Sun', 'SUN'))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 3, 0, (0, math.radians(45), 0)
    before = render(80, 80)
    quad('Square', .6, .6, Matrix.Translation((0, 0, 1)))
    alone = render(80, 80)
    catcher = quad('Catcher', 4.4, 4.4, Matrix.Translation((0, 0, .04)))
    catcher.is_shadow_catcher = True
    scene.render.film_transparent = True
    together = render(80, 80)
    ground.hide_render = True
    layer = render(80, 80)
    joined = layer[..., :3] + before[..., :3] * (1 - layer[..., 3:])
    lit, dark = (1.3, 1.3), (-1, 0)
    print('SPLATS brightness in the shadow of the square / the same place without the square: %.4f' % (mean(alone, *dark)[0] / mean(before, *dark)[0]))
    print('SPLATS catcher in the same render: ground alpha %.2f; two layers: shadow / lit ground %.2f' % (
        mean(together, *lit)[3], joined[38:43, 18:23, 0].mean() / joined[64:69, 64:69, 0].mean()))
    check(abs(mean(alone, *dark)[0] / mean(before, *dark)[0] - 1) < .001 and mean(together, *lit)[3] < .05, 'Splats now take shadows or show through a catcher')
    check(joined[38:43, 18:23, 0].mean() < .1 * joined[64:69, 64:69, 0].mean(), 'The layered shadow is missing')

    # The same ground with a surface shader instead of the default emission.
    scene, ground = load('ground.ply')
    camera(down, type='ORTHO', ortho_scale=4)
    sun = link('Sun', bpy.data.lights.new('Sun', 'SUN'))
    sun.data.energy, sun.data.angle, sun.rotation_euler = 3, 0, (0, math.radians(45), 0)
    quad('Square', .6, .6, Matrix.Translation((0, 0, 1)))
    tree = material(ground, 'Relit')
    tree.nodes.clear()
    color, matte, out = (tree.nodes.new(kind) for kind in ('ShaderNodeAttribute', 'ShaderNodeBsdfDiffuse', 'ShaderNodeOutputMaterial'))
    color.attribute_name = 'radiance'
    tree.links.new(color.outputs['Color'], matte.inputs['Color'])
    tree.links.new(matte.outputs[0], out.inputs['Surface'])
    relit = render(80, 80)
    print('SPLATS with a Diffuse BSDF: lit side %.3f, shadow %.3f (red channel; a mesh of this color would show %.3f)' % (
        mean(relit, *lit)[0], mean(relit, *dark)[0], .604 * 3 * math.cos(math.radians(45)) / math.pi))
    check(mean(relit, *dark)[0] < .2 * mean(relit, *lit)[0], 'A surface shader no longer takes shadows')

    # One long splat: does its size follow the object, and does it survive Apply?
    write_splats('long.ply', [((0, 0, 0), (1, 1, 1), .99, (.4, .1, .1))])
    lengths = {}
    for label in ('imported', 'object scale 2', 'scale applied'):
        scene, obj = load('long.ply')
        if label != 'imported':
            obj.scale = (2, 2, 2)
        if label == 'scale applied':
            pick(obj)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        camera(down, type='ORTHO', ortho_scale=8)
        scene.render.film_transparent = True
        weight = render(128, 128)[..., 3].sum(0)
        x = (np.arange(128) - 63.5) / 16
        lengths[label] = round(float(math.sqrt((weight * x * x).sum() / weight.sum())), 2)
    print('SPLATS spread of one long splat in metres:', lengths)
    check(lengths['object scale 2'] > 1.9 * lengths['imported'] and lengths['scale applied'] == lengths['imported'], 'Applying the scale behaved differently')


if __name__ == '__main__':
    check(bpy.app.background and not bpy.data.filepath, 'Run only in a fresh Blender background process, without a scene file')
    try:
        for run in (gltf_seams, cloth_voxels, quadriflow, bake_rays, bake_extrusion, skipped_weights, solved_camera, far_from_origin,
                    texture_size, stable_seeds, mirror_focus, panorama_shift, splats):
            run()
    finally:
        FOLDER.cleanup()
    print('OUTSIDE_ASSETS_CHECKS_OK', bpy.app.version_string)
