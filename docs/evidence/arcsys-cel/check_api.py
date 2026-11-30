"""Native Blender 5.3 probe: corner writer/readback and winding of a flipped Solidify."""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector

root = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
assert bpy.app.version[:2] == (5, 3)
# A shared vertex belongs to two smooth faces. Demand genuinely different corner values.
m = bpy.data.meshes.new('Corner probe')
m.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], [], [(0, 1, 2), (0, 3, 1)], shade_flat=False)
m.update()
wanted = [tuple(Vector((0.2, 0.1, 1)).normalized())] * 3 + [tuple(Vector((0.2, 1, 0.1)).normalized())] * 3
m.normals_split_custom_set(wanted)
m.update()
readback = [tuple(x.vector) for x in m.corner_normals]
minimum_dot = min(Vector(w).dot(Vector(v)) for w, v in zip(wanted, readback, strict=True))
assert minimum_dot > 0.999 and m.has_custom_normals and m.loops[0].vertex_index == m.loops[3].vertex_index
assert Vector(readback[0]).dot(Vector(readback[3])) < 0.5
# Which evaluated surface is outer? Do not rely on the label 'Flip'.
bpy.ops.mesh.primitive_cube_add(size=2)
o = bpy.context.object
for name in ['source faces', 'generated faces']:
    o.data.materials.append(bpy.data.materials.new(name))
s = o.modifiers.new('Probe positive thickness, offset +1', 'SOLIDIFY')
s.thickness, s.offset, s.use_flip_normals, s.use_rim, s.material_offset = 0.1, 1.0, True, False, 1
s.use_even_offset = True
bpy.context.view_layer.update()
e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
groups = {}
for slot in [0, 1]:
    faces = [p for p in e.polygons if p.material_index == slot]
    groups[str(slot)] = {'count': len(faces), 'distance_from_origin': sorted({round(p.center.length, 6) for p in faces}),
                         'normal_dot_radial_unit': sorted({round(p.normal.dot(p.center.normalized()), 6) for p in faces})}
result = {'version': bpy.app.version_string, 'build_hash': bpy.app.build_hash.decode(), 'mesh_custom_normal_layer_in_RNA': 'custom_normal_layer' in m.bl_rna.properties,
          'hasattr_instance_custom_normal_layer': hasattr(m, 'custom_normal_layer'), 'writer': m.normals_split_custom_set.__doc__,
          'readback_property': m.bl_rna.properties['corner_normals'].description, 'has_custom_normals': m.has_custom_normals,
          'attribute_inventory': [(a.name, a.domain, a.data_type) for a in m.attributes], 'shared_vertex': m.loops[0].vertex_index,
          'shared_vertex_loop_indices': [0, 3], 'shared_vertex_vectors': [readback[0], readback[3]], 'min_requested_vs_read_dot': minimum_dot,
          'solidify_probe': {'thickness': s.thickness, 'offset': s.offset, 'flip': s.use_flip_normals, 'rim': s.use_rim, 'material_offset': s.material_offset, 'by_slot': groups}}
(root / 'api.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, ensure_ascii=False))
