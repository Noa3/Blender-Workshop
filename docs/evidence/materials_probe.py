"""Build the five material graphs used by the 2.5.0 wood/floor/cloth guide.

Run with the distro Blender in a clean environment:
    blender -b --factory-startup --disable-autoexec --python-exit-code 1 \
      -P docs/evidence/materials_probe.py
It writes one JSON marker line and never saves a .blend or renders.
"""
import json

import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)

PRINCIPLED = {
    'Base Color', 'Roughness', 'Normal', 'Sheen Weight', 'Sheen Roughness',
    'Sheen Tint', 'Coat Weight', 'Anisotropic', 'Anisotropic Rotation', 'Tangent',
}


def material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    bsdf = tree.nodes.new('ShaderNodeBsdfPrincipled')
    tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
    return mat, tree, bsdf


def node(tree, kind, **props):
    item = tree.nodes.new(kind)
    for key, value in props.items():
        setattr(item, key, value)
    return item


def ramp(tree, stops):
    item = tree.nodes.new('ShaderNodeValToRGB')
    positions = item.color_ramp.elements
    positions[0].position = stops[0][0]
    positions[0].color = stops[0][1]
    positions[1].position = stops[1][0]
    positions[1].color = stops[1][1]
    return item


def link(tree, source, target):
    tree.links.new(source, target)


def build_wood():
    mat, tree, bsdf = material('Probe_Wood_Oak')
    coords = node(tree, 'ShaderNodeTexCoord')
    mapping = node(tree, 'ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (1.0, 0.15, 1.0)
    noise = node(tree, 'ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 4.0
    noise.inputs['Detail'].default_value = 5.0
    noise.inputs['Roughness'].default_value = 0.6
    noise.inputs['Distortion'].default_value = 0.2
    color = ramp(tree, ((0.25, (0.16, 0.075, 0.03, 1.0)), (0.75, (0.46, 0.25, 0.11, 1.0))))
    wave = node(tree, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='X')
    wave.inputs['Scale'].default_value = 4.0
    wave.inputs['Distortion'].default_value = 2.0
    wave.inputs['Detail'].default_value = 2.0
    bump = node(tree, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.25
    bump.inputs['Distance'].default_value = 0.01
    mul = node(tree, 'ShaderNodeMath', operation='MULTIPLY')
    link(tree, coords.outputs['Object'], mapping.inputs['Vector'])
    link(tree, mapping.outputs['Vector'], noise.inputs['Vector'])
    link(tree, mapping.outputs['Vector'], wave.inputs['Vector'])
    link(tree, noise.outputs['Factor'], color.inputs['Factor'])
    link(tree, color.outputs['Color'], bsdf.inputs['Base Color'])
    link(tree, noise.outputs['Factor'], mul.inputs[0])
    link(tree, wave.outputs['Factor'], mul.inputs[1])
    link(tree, mul.outputs[0], bump.inputs['Height'])
    link(tree, bump.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Roughness'].default_value = 0.45
    bsdf.inputs['Coat Weight'].default_value = 0.15
    return mat


def build_floor():
    mat, tree, bsdf = material('Probe_Floor_Brick')
    coords = node(tree, 'ShaderNodeTexCoord')
    brick = node(tree, 'ShaderNodeTexBrick')
    brick.offset = 0.5
    brick.inputs['Scale'].default_value = 1.0
    brick.inputs['Brick Width'].default_value = 0.35
    brick.inputs['Row Height'].default_value = 0.09
    brick.inputs['Mortar Size'].default_value = 0.006
    brick.inputs['Color1'].default_value = (0.28, 0.15, 0.07, 1.0)
    brick.inputs['Color2'].default_value = (0.24, 0.12, 0.055, 1.0)
    brick.inputs['Mortar'].default_value = (0.06, 0.05, 0.04, 1.0)
    noise = node(tree, 'ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 35.0
    noise.inputs['Detail'].default_value = 3.0
    mul = node(tree, 'ShaderNodeMath', operation='MULTIPLY')
    bump = node(tree, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.3
    bump.inputs['Distance'].default_value = 0.004
    link(tree, coords.outputs['Object'], brick.inputs['Vector'])
    link(tree, coords.outputs['Object'], noise.inputs['Vector'])
    link(tree, brick.outputs['Color'], bsdf.inputs['Base Color'])
    link(tree, brick.outputs['Factor'], mul.inputs[0])
    link(tree, noise.outputs['Factor'], mul.inputs[1])
    link(tree, mul.outputs[0], bump.inputs['Height'])
    link(tree, bump.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Roughness'].default_value = 0.55
    return mat


def build_felt():
    mat, tree, bsdf = material('Probe_Felt')
    coords = node(tree, 'ShaderNodeTexCoord')
    large = node(tree, 'ShaderNodeTexNoise')
    large.inputs['Scale'].default_value = 35.0
    large.inputs['Detail'].default_value = 4.0
    large.inputs['Roughness'].default_value = 0.7
    fine = node(tree, 'ShaderNodeTexNoise')
    fine.inputs['Scale'].default_value = 180.0
    fine.inputs['Detail'].default_value = 2.0
    col = ramp(tree, ((0.3, (0.28, 0.11, 0.07, 1.0)), (0.7, (0.38, 0.17, 0.11, 1.0))))
    bump = node(tree, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.15
    bump.inputs['Distance'].default_value = 0.002
    link(tree, coords.outputs['Object'], large.inputs['Vector'])
    link(tree, coords.outputs['Object'], fine.inputs['Vector'])
    link(tree, large.outputs['Factor'], col.inputs['Factor'])
    link(tree, col.outputs['Color'], bsdf.inputs['Base Color'])
    link(tree, fine.outputs['Factor'], bump.inputs['Height'])
    link(tree, bump.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Roughness'].default_value = 0.9
    bsdf.inputs['Sheen Weight'].default_value = 0.5
    bsdf.inputs['Sheen Roughness'].default_value = 0.5
    bsdf.inputs['Sheen Tint'].default_value = (0.8, 0.72, 0.6, 1.0)
    return mat


def build_knit():
    mat, tree, bsdf = material('Probe_Wool_Knit')
    coords = node(tree, 'ShaderNodeTexCoord')
    mapping = node(tree, 'ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (8.0, 8.0, 1.0)
    wave = node(tree, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='X')
    wave.inputs['Scale'].default_value = 8.0
    wave.inputs['Distortion'].default_value = 0.6
    wave.inputs['Detail'].default_value = 1.0
    noise = node(tree, 'ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 25.0
    noise.inputs['Detail'].default_value = 2.0
    col = ramp(tree, ((0.3, (0.12, 0.20, 0.26, 1.0)), (0.7, (0.23, 0.34, 0.42, 1.0))))
    bump = node(tree, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.15
    bump.inputs['Distance'].default_value = 0.003
    link(tree, coords.outputs['UV'], mapping.inputs['Vector'])
    link(tree, mapping.outputs['Vector'], wave.inputs['Vector'])
    link(tree, coords.outputs['UV'], noise.inputs['Vector'])
    link(tree, noise.outputs['Factor'], col.inputs['Factor'])
    link(tree, col.outputs['Color'], bsdf.inputs['Base Color'])
    link(tree, wave.outputs['Factor'], bump.inputs['Height'])
    link(tree, bump.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Roughness'].default_value = 0.85
    bsdf.inputs['Sheen Weight'].default_value = 0.45
    bsdf.inputs['Sheen Roughness'].default_value = 0.55
    return mat


def build_woven():
    mat, tree, bsdf = material('Probe_Woven_Cloth')
    coords = node(tree, 'ShaderNodeTexCoord')
    warp = node(tree, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='X')
    weft = node(tree, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='Y')
    for wave in (warp, weft):
        wave.inputs['Scale'].default_value = 12.0
        wave.inputs['Distortion'].default_value = 0.3
        wave.inputs['Detail'].default_value = 1.0
    product = node(tree, 'ShaderNodeMath', operation='MULTIPLY')
    col = ramp(tree, ((0.25, (0.34, 0.35, 0.28, 1.0)), (0.75, (0.52, 0.52, 0.43, 1.0))))
    bump = node(tree, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.12
    bump.inputs['Distance'].default_value = 0.002
    link(tree, coords.outputs['UV'], warp.inputs['Vector'])
    link(tree, coords.outputs['UV'], weft.inputs['Vector'])
    link(tree, warp.outputs['Factor'], product.inputs[0])
    link(tree, weft.outputs['Factor'], product.inputs[1])
    link(tree, product.outputs[0], col.inputs['Factor'])
    link(tree, col.outputs['Color'], bsdf.inputs['Base Color'])
    link(tree, product.outputs[0], bump.inputs['Height'])
    link(tree, bump.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Roughness'].default_value = 0.9
    bsdf.inputs['Sheen Weight'].default_value = 0.25
    return mat


def main():
    builders = {
        'wood-species': build_wood,
        'floor-layouts': build_floor,
        'felt-fleece': build_felt,
        'wool-knit': build_knit,
        'woven-cloth': build_woven,
    }
    record = {'blender': bpy.app.version_string, 'materials': {}}
    for key, builder in builders.items():
        mat = builder()
        tree = mat.node_tree
        bsdf = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
        record['materials'][key] = {
            'material': mat.name,
            'node_types': sorted(n.bl_idname for n in tree.nodes),
            'links': len(tree.links),
            'missing_principled_inputs': sorted(PRINCIPLED - {i.name for i in bsdf.inputs}),
            'sheen': {name: round(bsdf.inputs[name].default_value, 3)
                      for name in ('Sheen Weight', 'Sheen Roughness')},
        }
        assert not record['materials'][key]['missing_principled_inputs']
        assert record['materials'][key]['links'] >= 5
    record['wave_properties'] = [
        p.identifier for p in bpy.types.ShaderNodeTexWave.bl_rna.properties
        if p.identifier in {'wave_type', 'bands_direction', 'rings_direction', 'wave_profile'}
    ]
    record['principled_inputs'] = sorted(i.name for i in bsdf.inputs)
    record['rendered'] = False
    print('MATERIALS_PROBE ' + json.dumps(record, sort_keys=True))


main()
