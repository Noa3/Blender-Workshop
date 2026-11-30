"""Cold-open the authored fixture; compare decoded pixels to the actual central beauty PNG."""
from array import array
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import bpy

out = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
blend = out / 'Daymark.blend'
bpy.ops.wm.open_mainfile(filepath=str(blend), load_ui=False, use_scripts=False)
scene = bpy.context.scene
head = bpy.data.objects['Daymark / cheek cage']
carrier = bpy.data.objects['Daymark / cheek cage / geometric ink carrier']
assert head.data.has_custom_normals and not carrier.data.has_custom_normals
assert carrier.modifiers[0].type == 'SOLIDIFY' and carrier.modifiers[0].use_flip_normals
assert carrier.modifiers[1].type == 'NODES' and not bpy.data.libraries and not bpy.data.texts
external_images = [i.filepath for i in bpy.data.images if i.filepath and not i.packed_file]
assert not external_images and scene.render.engine == 'CYCLES' and scene.cycles.device == 'CPU'
assert all(str(v.type) != 'LIGHT' for v in scene.objects)
assert scene.camera and tuple(round(x, 5) for x in scene.camera.location) == (0., -8., .96)

def pixelhash(path):
    im=bpy.data.images.load(str(path),check_existing=False); n=len(im.pixels); v=array('f',[0])*n
    im.pixels.foreach_get(v); dimensions=list(im.size); answer=hashlib.sha256(v.tobytes()).hexdigest(); bpy.data.images.remove(im)
    return dimensions,answer

with tempfile.TemporaryDirectory(dir=out.parent/'.runtime',prefix='cold-') as d:
    test=Path(d)/'check.png'; scene.render.filepath=str(test); bpy.ops.render.render(write_still=True)
    original = pixelhash(out/'panel_+00_beauty.png'); cold = pixelhash(test)
    assert original == cold and cold[0] == [160,200], (original,cold)
report = {'provenance':'reproduced: sh evidence/blender_probe.sh reopen.py','blender':bpy.app.version_string,
          'scene':blend.name,'bytes':blend.stat().st_size,'head_vertices':len(head.data.vertices),'custom_head':head.data.has_custom_normals,
          'custom_hull_carrier':carrier.data.has_custom_normals,'live_hull_modifier_stack':[m.type for m in carrier.modifiers],
          'external_libraries':len(bpy.data.libraries),'embedded_texts':len(bpy.data.texts),'external_images':external_images,
          'raster':cold[0], 'cold_render_matches_center_beauty_decoded_rgba':True,'float_rgba_sha256_native_endian':cold[1]}
(out/'reopen.json').write_text(json.dumps(report,indent=2)+'\n'); print('REOPEN',json.dumps(report))
