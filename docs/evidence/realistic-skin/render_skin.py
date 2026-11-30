"""Cold reader: no material/geometry/light edits. One render, beauty PNG and GlossDir EXR from that render."""
import argparse, hashlib, json, math, sys
from array import array
from pathlib import Path
import bpy

def rnd(x):
    if isinstance(x,(int,bool,str)) or x is None: return x
    if isinstance(x,float): return round(x,8)
    return [rnd(i) for i in x]

def geom_sig(me):
    buf=array('f',[0.0])*(3*len(me.vertices)); me.vertices.foreach_get('co',buf)
    h=hashlib.sha256(buf.tobytes()); ix=array('i',[0])*len(me.loops); me.loops.foreach_get('vertex_index',ix); h.update(ix.tobytes())
    return h.hexdigest()

def state(sc):
    ob=next(o for o in sc.objects if o.type=='MESH'); nt=ob.active_material.node_tree; p=nt.nodes['Principled BSDF']; r=nt.nodes['Finish | range 0.06 plus lower endpoint']; b=nt.nodes['Relief | microheight only']; c=sc.cycles; v=sc.view_settings; rr=sc.render
    k=sc.objects['Key | fixed-distance orbit']; pivot=(0,0,.003); d=[k.location[j]-pivot[j] for j in range(3)]
    name=sc['frozen_state']; assert Path(bpy.data.filepath).stem==name
    assert not bpy.data.libraries and not [i for i in bpy.data.images if i.source=='FILE'] and not bpy.data.actions
    assert nt.nodes['Material Output'].inputs['Surface'].links[0].from_node==p
    assert nt.nodes['Principled BSDF'].inputs['Roughness'].links[0].from_node==r
    assert nt.nodes['Principled BSDF'].inputs['Normal'].links[0].from_node==b
    assert nt.nodes['Principled BSDF'].inputs['Base Color'].links[0].from_node==nt.nodes['Pigment | linear endpoints']
    lights={o.name:{'position_m':rnd(o.location),'euler_rad':rnd(o.rotation_euler),'size_x_m':rnd(o.data.size),'size_y_m':rnd(o.data.size_y),'color':rnd(o.data.color),'power_W':rnd(o.data.energy),'normalize':o.data.normalize,'shape':o.data.shape} for o in sc.objects if o.type=='LIGHT'}
    # Fingerprint every linked node, link and input default except this lab’s declared alternatives.
    ignored={(p.name,'Subsurface Weight'),(p.name,'Subsurface Scale'),(r.name,2),(b.name,'Strength')}; node_data=[]
    for n in sorted(nt.nodes,key=lambda n:n.name):
        ins=[(i,s.name,rnd(s.default_value)) for i,s in enumerate(n.inputs) if hasattr(s,'default_value') and (n.name,s.name) not in ignored and (n.name,i) not in ignored and s.type not in ('OBJECT','IMAGE','MATERIAL','COLLECTION')]
        extra={attr:getattr(n,attr) for attr in ('subsurface_method','distribution','noise_type','noise_dimensions','operation','invert') if hasattr(n,attr)}
        if hasattr(n,'color_ramp'): extra['ramp']=[(e.position,rnd(e.color)) for e in n.color_ramp.elements]
        node_data.append((n.bl_idname,n.name,ins,extra))
    node_data.append(sorted((x.from_node.name,x.from_socket.identifier,x.to_node.name,x.to_socket.identifier) for x in nt.links)); nh=hashlib.sha256(json.dumps(node_data,sort_keys=True).encode()).hexdigest()
    return {'native_scene':name+'.blend','blender':bpy.app.version_string,'build_hash':bpy.app.build_hash.decode(),'frame':sc.frame_current,'mesh':{'object':ob.name,'dimensions_m':rnd(ob.dimensions),'scale':rnd(ob.scale),'vertices':len(ob.data.vertices),'faces':len(ob.data.polygons),'geometry_sha256':geom_sig(ob.data)},'surface':{'method':p.subsurface_method,'weight':rnd(p.inputs['Subsurface Weight'].default_value),'rgb_radius':rnd(p.inputs['Subsurface Radius'].default_value),'scale_m':rnd(p.inputs['Subsurface Scale'].default_value),'roughness_floor':rnd(r.inputs[2].default_value),'roughness_amplitude':rnd(r.inputs[1].default_value),'bump_strength':rnd(b.inputs['Strength'].default_value),'bump_distance_m':rnd(b.inputs['Distance'].default_value),'thin_wall':p.inputs['Thin Wall'].default_value,'ior':rnd(p.inputs['IOR'].default_value),'sss_ior':rnd(p.inputs['Subsurface IOR'].default_value) if p.inputs.get('Subsurface IOR') else None,'sss_anisotropy':rnd(p.inputs['Subsurface Anisotropy'].default_value),'metallic':rnd(p.inputs['Metallic'].default_value),'specular_ior_level':rnd(p.inputs['Specular IOR Level'].default_value),'coat':rnd(p.inputs['Coat Weight'].default_value),'transmission':rnd(p.inputs['Transmission Weight'].default_value),'emission':rnd(p.inputs['Emission Strength'].default_value),'locked_graph_sha256':nh},'camera':{'location_m':rnd(sc.camera.location),'euler_rad':rnd(sc.camera.rotation_euler),'type':sc.camera.data.type,'scale_m':rnd(sc.camera.data.ortho_scale),'dof':sc.camera.data.dof.use_dof,'clip_m':rnd((sc.camera.data.clip_start,sc.camera.data.clip_end))},'lights':lights,'key_orbit':{'pivot_m':pivot,'length_m':rnd(math.hypot(*d)),'azimuth_deg_from_minus_y':round(math.degrees(math.atan2(d[0],-d[1])),4),'elevation_deg':round(math.degrees(math.atan2(d[2],math.hypot(*d[:2]))),4)},'world':{'color_linear':rnd(sc.world.node_tree.nodes['Background'].inputs['Color'].default_value),'strength':rnd(sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value)},'render':{'engine':rr.engine,'device':c.device,'pixel_size':[rr.resolution_x,rr.resolution_y],'percent':rr.resolution_percentage,'samples':c.samples,'seed':c.seed,'animated_seed':c.use_animated_seed,'adaptive':c.use_adaptive_sampling,'denoise':c.use_denoising,'view_layer_denoise':sc.view_layers[0].cycles.use_denoising,'bounces':{s:getattr(c,s) for s in ('max_bounces','diffuse_bounces','glossy_bounces','transmission_bounces','volume_bounces','transparent_max_bounces','min_light_bounces','sample_clamp_direct','sample_clamp_indirect','light_sampling_threshold')},'sampling_pattern':c.sampling_pattern,'filter_type':c.pixel_filter_type,'filter_width':c.filter_width,'display':[sc.display_settings.display_device,v.view_transform,v.look,v.exposure,v.gamma],'white_balance':v.use_white_balance,'dither':rr.dither_intensity,'transparent_film':rr.film_transparent,'unit_system':sc.unit_settings.system,'unit_scale':sc.unit_settings.scale_length,'beauty_format':'RGB8 PNG, FOLLOW_SCENE','aux_pass':'GlossDir, scene-linear RGB16F EXR'}}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--out',type=Path,required=True); a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]); out=a.out.resolve(); out.mkdir(exist_ok=True,parents=True)
    sc=bpy.context.scene; name=sc['frozen_state']; base=out/name
    if any(base.with_suffix(x).exists() for x in ('.exr','.png','.json')): raise RuntimeError('Refusing overwrite')
    record=state(sc); f=sc.render.image_settings; assert f.file_format=='PNG' and f.color_management=='FOLLOW_SCENE'; assert sc.view_layers[0].use_pass_glossy_direct
    f.media_type='MULTI_LAYER_IMAGE'; f.file_format='OPEN_EXR_MULTILAYER'; f.color_depth='16'; f.exr_codec='ZIP'; f.use_exr_interleave=True; sc.render.filepath=str(base.with_suffix('.exr'))
    bpy.ops.render.render(write_still=True)
    f.media_type='IMAGE'; f.file_format='PNG'; f.color_mode='RGB'; f.color_depth='8'; f.color_management='FOLLOW_SCENE'; bpy.data.images['Render Result'].save_render(str(base.with_suffix('.png')),scene=sc)
    base.with_suffix('.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n'); print('COLD REOPEN + RENDER',name,sc.cycles.samples)
if __name__=='__main__': main()
