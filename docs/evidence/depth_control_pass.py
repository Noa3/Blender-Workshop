"""Render a fixed-range depth pass and compare it with a per-frame range. Run in a fresh background process:

    blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P docs/evidence/depth_control_pass.py

A wall stays 10 m away while a prop approaches. Three 160 x 90 px frames go to a temporary folder that is deleted.
"""
import math
from pathlib import Path
import tempfile

import bpy
import numpy as np

NEAR, FAR = 1.0, 12.0


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def grey(distance):
    return (1 / distance - 1 / FAR) / (1 / NEAR - 1 / FAR)


def box(name, size, location):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name, obj.scale = name, size
    return obj


def depth_nodes(scene):
    """1 / depth, then Map Range from 1/far..1/near to 0..1. 5.x and 4.5 differ only in the tree and the pass name."""
    if hasattr(scene, 'compositing_node_group'):
        tree = bpy.data.node_groups.new('Depth', 'CompositorNodeTree')
        scene.compositing_node_group = tree
        tree.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        end = tree.nodes.new('NodeGroupOutput')
    else:
        scene.use_nodes = True
        tree = scene.node_tree
        tree.nodes.clear()
        end = tree.nodes.new('CompositorNodeComposite')
    layers, inverse, limits = (tree.nodes.new(n) for n in ('CompositorNodeRLayers', 'ShaderNodeMath', 'ShaderNodeMapRange'))
    inverse.operation, inverse.inputs[0].default_value = 'DIVIDE', 1
    limits.clamp = True
    for index, value in ((1, 1 / FAR), (2, 1 / NEAR), (3, 0), (4, 1)):
        limits.inputs[index].default_value = value
    tree.links.new(layers.outputs.get('Depth') or layers.outputs['Z'], inverse.inputs[1])
    tree.links.new(inverse.outputs[0], limits.inputs[0])
    tree.links.new(limits.outputs[0], end.inputs[0])


def main():
    check(bpy.app.background and not bpy.data.filepath, 'Run only in a fresh Blender background process')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene, render = bpy.context.scene, bpy.context.scene.render
    render.engine, render.dither_intensity = 'CYCLES', 0
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.device = 1, False, 'CPU'
    render.resolution_x, render.resolution_y, render.resolution_percentage = 160, 90, 100
    settings = render.image_settings
    settings.file_format, settings.color_mode, settings.color_depth = 'PNG', 'BW', '16'
    box('Wall', (30, .1, 30), (0, 10.05, 0))
    prop = box('Prop', (.6, .6, .6), (0, 6.3, 0))
    camera = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
    camera.rotation_euler.x = math.pi / 2
    scene.collection.objects.link(camera)
    scene.camera = camera
    scene.view_layers[0].use_pass_z = True
    depth_nodes(scene)
    with tempfile.TemporaryDirectory() as folder:
        for view in ('Raw', 'Standard'):
            scene.view_settings.view_transform = view
            walls = []
            for frame, front in enumerate((6, 4, 2), 1):
                prop.location.y = front + .3
                render.filepath = str(Path(folder) / f'{view}{frame}.png')
                bpy.ops.render.render(write_still=True)
                image = bpy.data.images.load(render.filepath)
                image.colorspace_settings.name = 'Non-Color'
                values = np.array(image.pixels[:], dtype=np.float32).reshape(90, 160, 4)[..., 0]
                walls.append(float(values[45, 5]))
                near = float(values.max())
                print('DEPTH', view, 'prop at', front, 'm: wall %.4f, prop %.4f' % (walls[-1], near))
                if view == 'Raw':
                    print('  the same wall if each frame were scaled to its own maximum: %.3f' % (walls[-1] / near))
                    check(abs(walls[-1] - grey(10)) < 1e-3 and abs(near - grey(front)) < 1e-3, 'Unexpected depth value')
            check(max(walls) - min(walls) < 1e-4, 'The wall changed although the range is fixed')
            check((abs(walls[0] - grey(10)) < 1e-3) == (view == 'Raw'), 'Unexpected view transform result')
    print('DEPTH_PASS_OK', bpy.app.version_string)


if __name__ == '__main__':
    main()
