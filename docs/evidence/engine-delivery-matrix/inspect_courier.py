#!/usr/bin/env python3
"""Read Courier's GLB JSON and compare like quantities with the saved Godot take.

Usage: python3 inspect_courier.py Courier.glb godot-report.json [--out audit.json]
No Blender, Godot, external packages, BIN decoding, or network access. This is a
fixture inspection, not a conformance validator or a new render/import test.
"""
import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

SPEC = 'https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#coordinate-system-and-units'


def unpack_glb(raw):
    if len(raw) < 20:
        raise ValueError('truncated GLB header or first chunk')
    magic, version, length = struct.unpack_from('<4sII', raw)
    if magic != b'glTF' or version != 2 or length != len(raw):
        raise ValueError('GLB magic, version, or declared length mismatch')
    offset, chunks, document = 12, [], None
    while offset < length:
        if length - offset < 8:
            raise ValueError('truncated chunk header')
        size, tag = struct.unpack_from('<I4s', raw, offset)
        start = offset + 8
        if size % 4 or start + size > length:
            raise ValueError('unaligned or out-of-bounds chunk')
        if not chunks and tag != b'JSON':
            raise ValueError('first chunk is not JSON')
        if tag == b'JSON':
            if chunks:
                raise ValueError('duplicate or out-of-order JSON chunk')
            document = json.loads(raw[start:start + size].decode('utf-8'))
        chunks.append({'type': tag.rstrip(b'\0').decode('ascii', 'backslashreplace'),
                       'header_offset': offset, 'data_offset': start, 'length': size})
        offset = start + size
    if not isinstance(document, dict) or document.get('asset', {}).get('version') != '2.0':
        raise ValueError('not a glTF 2.0 asset')
    return {'magic': magic.decode(), 'version': version, 'length': length}, chunks, document


def inspect(raw, report):
    header, chunks, g = unpack_glb(raw)
    nodes, meshes = g['nodes'], g['meshes']
    (root,) = g['scenes'][g['scene']]['nodes']
    # Paths are for the default scene. Raw node count also includes transform-only nodes.
    paths, pending = {}, [(root, nodes[root]['name'])]
    while pending:
        i, path = pending.pop()
        if i in paths:
            raise ValueError('node repeated in the default scene')
        paths[i] = path
        pending.extend((j, f"{path}/{nodes[j]['name']}") for j in nodes[i].get('children', []))
    mesh_refs = [nodes[i]['mesh'] for i in paths if 'mesh' in nodes[i]]
    file_hash = hashlib.sha256(raw).hexdigest()
    head, = (n for i, n in enumerate(nodes) if paths.get(i) == 'Courier/Head')
    # This fixture has an untransformed root: its direct child's translation is world-space.
    if any(k in nodes[root] for k in ('translation', 'rotation', 'scale', 'matrix')) or 'matrix' in head:
        raise ValueError('fixture no longer has an identity-by-default root and a TRS head')
    local_head = head['translation']
    mats = g.get('materials', [])
    unlit = sorted(m['name'] for m in mats if 'KHR_materials_unlit' in m.get('extensions', {}))
    native = report['asset']
    native_unlit = sorted(m['name'] for m in native['materials'] if m['unshaded'])
    animations = []
    for clip in g.get('animations', []):
        channels = []
        for c in clip['channels']:
            sampler = clip['samplers'][c['sampler']]
            time = g['accessors'][sampler['input']]
            target = c['target']
            channels.append({'node_path': paths[target['node']], 'property': target['path'],
                             'interpolation': sampler.get('interpolation', 'LINEAR'),
                             'key_count': time['count'], 'first_key_s': time['min'][0],
                             'last_key_s': time['max'][0]})
        animations.append({'name': clip['name'], 'channels': channels})
    primitives = [p for m in meshes for p in m['primitives']]
    surfaces = sum(len(meshes[i]['primitives']) for i in mesh_refs)
    file = {'sha256': file_hash, 'asset_version': g['asset']['version'],
            'extensionsUsed': g.get('extensionsUsed', []), 'extensionsRequired': g.get('extensionsRequired', []),
            'node_count': len(nodes), 'default_scene_mesh_nodes': len(mesh_refs),
            'default_scene_primitive_instances': surfaces, 'material_count': len(mats),
            'unlit_material_count': len(unlit), 'head_translation_m': local_head,
            'morph_target_primitives': sum(bool(p.get('targets')) for p in primitives),
            'morph_meshes': [{'mesh_name': m['name'], 'targets_per_primitive': [len(p.get('targets', [])) for p in m['primitives']],
                              'target_names_extras': m.get('extras', {}).get('targetNames', []),
                              'default_mesh_weights': m.get('weights')}
                             for m in meshes if any(p.get('targets') for p in m['primitives'])],
            'weight_animation_channels': sum(c['property'] == 'weights' for a in animations for c in a['channels']),
            'animations': animations, 'basis_by_spec': {'up': '+Y', 'asset_front': '+Z',
                'handedness': 'right', 'linear_unit': 'metre', 'source': SPEC,
                'note': 'glTF 2.0 convention, not a measured axis or an upAxis property in the GLB.'}}

    def compare(actual, recorded, field, close=False):
        same = math.isclose(actual, recorded, rel_tol=0, abs_tol=1e-6) if close else actual == recorded
        return {'status': 'match' if same else 'mismatch', 'glb': actual, 'godot': recorded, 'report_field': field}

    runtime = report['animation']
    selected, = (a for a in animations if a['name'] == runtime['name'])
    checks = {
        'file_identity': compare(file_hash, native['sha256'], 'asset.sha256'),
        'container_layout': {'status': 'not reported', 'note': 'Header version, chunk order and byte lengths are file observations, not fields in the Godot take.'},
        'raw_node_total': {'status': 'not reported', 'glb': len(nodes), 'note': 'asset.mesh_instances excludes transform-only nodes.'},
        'mesh_instances': compare(len(mesh_refs), native['mesh_instances'], 'asset.mesh_instances'),
        'surfaces': compare(surfaces, native['surfaces'], 'asset.surfaces'),
        'raw_extensions': {'status': 'not reported', 'note': 'No extensionsUsed/Required arrays in the engine report; check the material outcome below.'},
        'unlit_materials': compare(len(unlit), len(native_unlit), 'asset.materials[*].unshaded'),
        'unlit_material_name_sets': {'status': 'match' if unlit == native_unlit else 'mismatch',
                                     'report_field': 'asset.materials[*].name filtered by unshaded'},
        'basis_declaration': {'status': 'not reported', 'note': 'Basis comes from the specification. The head height and grounded_metre_scale check corroborate the result, not the spec.'},
        'head_pivot_m': compare(local_head, native['head_pivot_m'], 'asset.head_pivot_m'),
        'grounded_metre_scale': {'status': 'recorded runtime control', 'godot': report['checks']['grounded_metre_scale'],
                                  'world_min_y_m': native['world_min_m'][1], 'world_max_y_m': native['world_max_m'][1]},
        'animation_names': compare(sorted(a['name'] for a in animations), sorted(runtime['available']), 'animation.available'),
        'target_paths': compare(sorted({c['node_path'] for c in selected['channels']}), sorted(runtime['tracks']), 'animation.tracks'),
        'last_key_vs_clip_length_s': compare(max(c['last_key_s'] for c in selected['channels']), runtime['length_s'], 'animation.length_s', close=True),
        'sampler_details': {'status': 'not reported', 'note': 'File interpolation and authored key count are not native track metadata here.',
                            'runtime_seek_count': len(runtime['samples'])},
        'morph_inventory': {'status': 'not reported', 'note': 'No native blend-shape inventory; asset.distinct_mark_meshes is a different test.',
                            'distinct_mark_meshes': native['distinct_mark_meshes']},
    }
    return {'provenance': 'reproduced: GLB JSON only; Godot report read, not rerun', 'header': header,
            'chunks': chunks, 'file': file, 'report_engine': report['engine']['official_build'],
            'against_godot_report': checks}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('glb', type=Path)
    ap.add_argument('godot_report', type=Path)
    ap.add_argument('--out', type=Path, help='write JSON to this path instead of stdout')
    args = ap.parse_args()
    try:
        result = inspect(args.glb.read_bytes(), json.loads(args.godot_report.read_text(encoding='utf-8')))
        text = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + '\n'
        if args.out is None:
            sys.stdout.write(text)
        else:
            args.out.write_text(text, encoding='utf-8')
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        ap.exit(2, f'{ap.prog}: {exc}\n')
    return int(any(v['status'] == 'mismatch' for v in result['against_godot_report'].values()))


if __name__ == '__main__':
    sys.exit(main())
