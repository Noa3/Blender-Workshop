"""Read-only Blender node/bake capability probe for the 2.6.0 game-texture pass.

Run with:
    blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
      -P docs/evidence/game_textures_probe.py
Prints one JSON marker line; saves no .blend and renders nothing.
"""
import json

import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
mat = bpy.data.materials.new('GameTextureProbe')
mat.use_nodes = True
tree = mat.node_tree
nodes = {
    'normal_map': 'ShaderNodeNormalMap',
    'image_texture': 'ShaderNodeTexImage',
    'ambient_occlusion': 'ShaderNodeAmbientOcclusion',
    'geometry': 'ShaderNodeNewGeometry',
    'bump': 'ShaderNodeBump',
    'displacement': 'ShaderNodeDisplacement',
    'principled': 'ShaderNodeBsdfPrincipled',
}
record = {'blender': bpy.app.version_string, 'nodes': {}}
for key, kind in nodes.items():
    node = tree.nodes.new(kind)
    entry = {
        'kind': kind,
        'inputs': [i.name for i in node.inputs],
        'outputs': [o.name for o in node.outputs],
    }
    if kind == 'ShaderNodeNormalMap':
        entry['space_enum'] = [e.identifier for e in node.bl_rna.properties['space'].enum_items]
        entry['has_uv_map'] = hasattr(node, 'uv_map')
    if kind in {'ShaderNodeBump', 'ShaderNodeDisplacement'}:
        entry['properties'] = [p.identifier for p in node.bl_rna.properties
                               if not p.is_readonly and p.identifier in {'space', 'height'}]
    record['nodes'][key] = entry

bake = bpy.context.scene.render.bake
record['bake'] = {
    'properties_present': sorted(p for p in (
        'type', 'normal_space', 'normal_r', 'normal_g', 'normal_b', 'use_selected_to_active',
        'cage_extrusion', 'max_ray_distance', 'margin', 'use_clear', 'target', 'normal_r'
    ) if hasattr(bake, p)),
    'normal_space_enum': [e.identifier for e in bake.bl_rna.properties['normal_space'].enum_items],
}
try:
    colorspaces = [e.identifier for e in
                   bpy.types.ColorManagedInputColorspaceSettings.bl_rna.properties['name'].enum_items]
    record['colorspaces_checked'] = sorted(set(colorspaces) & {'sRGB', 'Non-Color'})
except Exception as exc:  # capability report, never a blocker
    record['colorspaces_checked'] = f'unavailable: {exc}'
record['rendered'] = False
record['bake_run'] = False
print('GAME_TEXTURES_PROBE ' + json.dumps(record, sort_keys=True))
