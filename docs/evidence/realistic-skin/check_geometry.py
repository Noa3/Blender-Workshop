"""Check topology and measure the actual first entry-to-exit distance along camera rays. No scene edits."""
import argparse, json, sys
from pathlib import Path
from array import array
from math import floor
from statistics import median
import bpy, bmesh

def quant(vals,p):
    s=sorted(vals); t=p*(len(s)-1); i=floor(t); return s[i]+(t-i)*(s[min(i+1,len(s)-1)]-s[i])
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--out',required=True,type=Path); ap.add_argument('--regions',type=Path); ap.add_argument('--map',type=Path); a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]); a.out.parent.mkdir(exist_ok=True,parents=True)
    if a.out.exists() or (a.map and a.map.exists()): raise RuntimeError('Refusing overwrite')
    sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get(); ob=next(o for o in sc.objects if o.type=='MESH'); me=ob.evaluated_get(dg).data
    bm=bmesh.new(); bm.from_mesh(me); vol=bm.calc_volume(signed=True); bad=sum(not e.is_manifold for e in bm.edges); inconsistent=sum(not e.is_contiguous for e in bm.edges); sizes=[]
    for v in bm.verts: v.tag=False
    for v in bm.verts:
        if v.tag: continue
        n=0; todo=[v]; v.tag=True
        while todo:
            vv=todo.pop(); n+=1
            for e in vv.link_edges:
                u=e.other_vert(vv)
                if not u.tag: u.tag=True; todo.append(u)
        sizes.append(n)
    bm.free(); assert len(sizes)==1 and bad==0 and inconsistent==0 and vol>0,(sizes,bad,inconsistent,vol)
    assert all(abs(v-1)<1e-7 for v in ob.scale) and ob.matrix_world.translation.length<1e-8
    cam=sc.camera; W,H=sc.render.resolution_x,sc.render.resolution_y; scale=cam.data.ortho_scale/max(W,H); rot=cam.matrix_world.to_quaternion(); right=rot@Vector((1,0,0)); up=rot@Vector((0,1,0)); direction=rot@Vector((0,0,-1)); tree=BVHTree.FromObject(ob,dg); eps=.00001
    regions={} if not a.regions else json.loads(a.regions.read_text())
    hits=array('f',[0])*(W*H*4)  # first chord (mm) then first front XYZ (mm)
    rects=[(0,0,W,H)] if a.map else [v for k,v in regions.items() if k in ('cheek','ear','forehead')]
    for x0,y0,x1,y1 in rects:
        for y in range(y0,y1):
            row=cam.location+up*((H/2-y-.5)*scale)
            for x in range(x0,x1):
                start=row+right*((x+.5-W/2)*scale)
                p,n,idx,d=tree.ray_cast(start,direction)
                if p is None: continue
                p2,n2,idx2,d2=tree.ray_cast(p+eps*direction,direction)
                if p2 is None or n.dot(direction)>=0 or n2.dot(direction)<=0: continue
                i=4*(y*W+x); hits[i]=(p2-p).length*1000
                for j in range(3): hits[i+j+1]=p[j]*1000
    if a.map:
        if sys.byteorder!='little': hits.byteswap()
        a.map.write_bytes(hits.tobytes())
        if sys.byteorder!='little': hits.byteswap()
    results={}
    for k,(x0,y0,x1,y1) in regions.items():
        if k not in ('cheek','ear','forehead'): continue
        ix=[4*(y*W+x) for y in range(y0,y1) for x in range(x0,x1)]; val=[hits[i] for i in ix]
        assert min(val)>0,f'{k}: crop includes background or bad crossings'
        results[k]={'xyxy':[x0,y0,x1,y1],'pixels':len(val),'camera_chord_mm_p10_p50_p90':[round(quant(val,p),3) for p in (.1,.5,.9)],'front_hit_world_mm_median_xyz':[round(median(hits[i+j+1] for i in ix),3) for j in range(3)]}
    output={'checked_scene':Path(bpy.data.filepath).name,'connected_components':len(sizes),'nonmanifold_edges':bad,'inconsistent_winding_edges':inconsistent,'signed_volume_l':round(vol*1000,5),'object_dimensions_mm':[round(v*1000,3) for v in ob.dimensions],'delivery_mm_per_pixel':round(scale*1000,5),'chord_definition':'At pixel center, distance from first outside-to-inside crossing to next inside-to-outside crossing along the locked orthographic camera ray, not normal thickness or optical distance.','regions':results}; a.out.write_text(json.dumps(output,indent=2)+'\n'); print('GEOMETRY',output)
if __name__=='__main__': main()
