"""Measure a path-exclusion mask on evaluated Geometry Nodes points in Blender."""
from itertools import combinations
import json
from math import dist

import bpy


def fixture():
    mesh = bpy.data.meshes.new('Two sampling faces')
    mesh.from_pydata([(-2, -1.5, 0), (0, -1.5, 0), (2, -1.5, 0),
                     (-2, 1.5, 0), (0, 1.5, 0), (2, 1.5, 0)], [],
                    [(0, 1, 4, 3), (1, 2, 5, 4)])
    mesh.update()
    obj = bpy.data.objects.new('Scatter path and bed', mesh)
    bpy.context.collection.objects.link(obj)
    tree = bpy.data.node_groups.new('Path eligibility', 'GeometryNodeTree')
    tree.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    tree.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    modifier = obj.modifiers.new('Path exclusion', 'NODES')
    modifier.node_group = tree
    nodes, links = tree.nodes, tree.links
    source = nodes.new('NodeGroupInput')
    output = nodes.new('NodeGroupOutput')
    position = nodes.new('GeometryNodeInputPosition')
    x = nodes.new('ShaderNodeSeparateXYZ')
    eligible = nodes.new('ShaderNodeMath')
    eligible.operation = 'GREATER_THAN'
    eligible.inputs[1].default_value = 0.0
    distribute = nodes.new('GeometryNodeDistributePointsOnFaces')
    distribute.distribute_method = 'POISSON'
    distribute.inputs['Distance Min'].default_value = 0.32
    distribute.inputs['Density Max'].default_value = 80
    points = nodes.new('GeometryNodePointsToVertices')
    links.new(source.outputs['Geometry'], distribute.inputs['Mesh'])
    links.new(position.outputs['Position'], x.inputs['Vector'])
    links.new(x.outputs['X'], eligible.inputs[0])
    selection = links.new(eligible.outputs[0], distribute.inputs['Selection'])
    links.new(distribute.outputs['Points'], points.inputs['Points'])
    links.new(points.outputs['Mesh'], output.inputs['Geometry'])
    return obj, tree, distribute, selection


def measure(obj, distribute, seed):
    distribute.inputs['Seed'].default_value = seed
    bpy.context.view_layer.update()
    result = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = result.to_mesh()
    try:
        xy = sorted(tuple(v.co[:2]) for v in mesh.vertices)
    finally:
        result.to_mesh_clear()
    return {'seed': seed, 'bed_count': sum(px > 0 for px, _ in xy),
            'path_count': sum(px <= 0 for px, _ in xy),
            'min_spacing': round(min((dist(a, b) for a, b in combinations(xy, 2)), default=0.0), 6),
            'positions': [[round(axis, 6) for axis in point] for point in xy]}


def main():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError('Use a fresh background process without opening a .blend file.')
    obj, tree, distribute, selection = fixture()
    masked = [measure(obj, distribute, seed) for seed in (4, 19)]
    tree.links.remove(selection)
    distribute.inputs['Selection'].default_value = True
    unmasked = measure(obj, distribute, 4)
    print('SCATTER_EXCLUSION ' + json.dumps({'blender': bpy.app.version_string,
                                             'masked': masked, 'unmasked': unmasked}, sort_keys=True))


if __name__ == '__main__':
    main()
