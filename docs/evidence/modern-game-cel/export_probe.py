"""Export only FaceSkin at A and B from separate cold sessions and inspect the actual GLB JSON.
Run /usr/bin/python3 -B evidence/export_probe.py after evidence/run.py. No runtime rendering.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import sysconfig

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work'
OUT=WORK/'transfer'
SRC=ROOT/'CourierShadowTint.blend'


def export(tone):
    import bpy
    from importlib.util import find_spec
    assert Path(bpy.data.filepath).resolve()==SRC and tone in ('neutral','shifted')
    # System Blender can inherit an unrelated venv; use only this Blender Python's existing base package.
    if find_spec('numpy') is None:
        plat=Path(sysconfig.get_path('platlib',vars={'base':sys.base_prefix,'platbase':sys.base_exec_prefix}))
        assert (plat/'numpy'/'__init__.py').is_file(), 'Stock exporter needs its installed matching NumPy'
        sys.path.append(str(plat))
    face=bpy.data.objects['FaceSkin']
    face.active_material.node_tree.nodes['Shade look / neutral to rose'].inputs[0].default_value=float(tone=='shifted')
    bpy.ops.object.select_all(action='DESELECT'); face.select_set(True); bpy.context.view_layer.objects.active=face
    bpy.context.view_layer.update()
    res=bpy.ops.export_scene.gltf(filepath=str(OUT/(tone+'.glb')),export_format='GLB',use_selection=True,
                                 export_animations=False,export_yup=True,export_materials='EXPORT',
                                 export_texcoords=True,export_normals=True,export_extras=False,
                                 export_cameras=False,export_lights=False,export_attributes=False,
                                 export_unused_images=False,export_draco_mesh_compression_enable=False)
    assert res=={'FINISHED'}
    src=face.active_material.node_tree.nodes['Cheek order · non-color'].image
    (OUT/(tone+'-input.json')).write_text(json.dumps(dict(name=src.name,size=list(src.size),
        colorspace=src.colorspace_settings.name,sha256=hashlib.sha256(src.packed_file.data).hexdigest())))


def read_glb(path):
    data=path.read_bytes(); header=struct.unpack_from('<4sII',data)
    assert header==(b'glTF',2,len(data))
    n,kind=struct.unpack_from('<I4s',data,12); assert kind==b'JSON'
    doc=json.loads(data[20:20+n]); count,kind=struct.unpack_from('<I4s',data,20+n)
    assert kind==b'BIN\x00' and len(data)==28+n+count
    return doc,hashlib.sha256(data).hexdigest(),data[28+n:]


def compare():
    OUT.mkdir(exist_ok=True,parents=True)
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
    for k,d in {'TMPDIR':'tmp','XDG_CACHE_HOME':'cache','XDG_CONFIG_HOME':'config','XDG_DATA_HOME':'data','BLENDER_USER_RESOURCES':'blender-user'}.items():
        env[k]=str(WORK/d)
    docs={}; hashes={}; bodies={}; warnings=[]
    for tone in ('neutral','shifted'):
        r=subprocess.run([shutil.which('blender'),'-b','-t','2','--factory-startup','--disable-autoexec','--offline-mode',str(SRC),
                          '--python-exit-code','2','-P',str(Path(__file__).resolve()),'--',tone],capture_output=True,text=True,cwd=ROOT,env=env)
        log=r.stdout+r.stderr
        (OUT/(tone+'.log')).write_text(log)
        if r.returncode: raise RuntimeError(log)
        warnings.extend(x for x in log.splitlines() if 'WARNING' in x or 'ERROR' in x)
        docs[tone],hashes[tone],bodies[tone]=read_glb(OUT/(tone+'.glb'))
    a,b=docs['neutral'],docs['shifted']
    assert len(a['materials'])==len(b['materials'])==1
    attrs=sorted(a['meshes'][0]['primitives'][0]['attributes'])
    assert 'POSITION' in attrs and 'TEXCOORD_0' in attrs
    same=a['materials']==b['materials']
    packed={}
    for tone,doc in docs.items():
        material=doc['materials'][0]
        tex=doc['textures'][material['emissiveTexture']['index']]
        image=doc['images'][tex['source']]; view=doc['bufferViews'][image['bufferView']]
        start=view.get('byteOffset',0); data=bodies[tone][start:start+view['byteLength']]
        input_image=json.loads((OUT/(tone+'-input.json')).read_text())
        assert image['name']==input_image['name'] and image['mimeType']=='image/png'
        assert hashlib.sha256(data).hexdigest()==input_image['sha256']
        packed[tone]=dict(assigned_to='emissiveTexture',png_bytes=len(data),source_packed_image=input_image)

    record=dict(provenance='reproduced: /usr/bin/python3 -B evidence/export_probe.py',scope='stock Blender 5.3.0 glTF exporter, selected FaceSkin only, animation/extras/unused images off; file structure only; no importer or VRM extension test',
                generator=a['asset']['generator'],attributes=attrs,materials_equal=same,materials=a['materials'],
                image_counts={k:len(v.get('images',[])) for k,v in docs.items()},extension_names=a.get('extensionsUsed',[]),
                sha256=hashes,glb_bytes_equal=hashes['neutral']==hashes['shifted'],
                source_material='Bellwater / FACE / original shadow-tint study',source_knob={'neutral':0,'shifted':1},
                packed_mask_check=packed,log_notes=sorted(set(warnings)))
    assert same and record['glb_bytes_equal'] and set(record['image_counts'].values())=={1},record
    (ROOT/'evidence'/'gltf-structure.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record,indent=2))


if __name__=='__main__':
    if '--' in sys.argv: export(sys.argv[sys.argv.index('--')+1])
    else: compare()
