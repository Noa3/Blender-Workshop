"""Build original metric closed head sections. Write one frozen .blend per state; never render here."""
import argparse
from bisect import bisect_right
from math import sin, cos, pi, exp, radians, sqrt
from pathlib import Path
import sys
import bpy
from mathutils import Vector

NAMES = ('front-off','front-modest','front-long','rim-off','rim-modest','rim-long',
         'front-smooth-finish','front-wide-key','front-no-bump')

def g(t): return exp(-t*t) if abs(t)<8 else 0.0
def G(x,z,cx,cz,wx,wz): return g((x-cx)/wx)*g((z-cz)/wz)
def smooth(t):
    t=max(0,min(1,t)); return t*t*(3-2*t)

# z, half-width, anterior y, posterior y; mm; monotone cubic interpolation per dimension.
SECTIONS=[(-101,0,-37,-37),(-98,16,-58,-15),(-91,32,-70,6),(-78,47,-75,32),
          (-60,59,-76,52),(-38,66,-76,68),(-18,73,-76,81),(5,76.8,-75,90),
          (27,76.2,-78,95),(50,76.3,-80,95),(72,72.7,-76,88),(92,63,-66,77),
          (107,48,-50,62),(116,30,-29,42),(121,0,6,6)]

def profile(rows,z):
    i=max(0,min(len(rows)-2,bisect_right([r[0] for r in rows],z)-1)); h=rows[i+1][0]-rows[i][0]; t=(z-rows[i][0])/h
    def sec(k,j): return (rows[k+1][j]-rows[k][j])/(rows[k+1][0]-rows[k][0])
    def tangent(k,j):
        if k==0: return sec(0,j)
        if k==len(rows)-1: return sec(k-1,j)
        a,b=sec(k-1,j),sec(k,j)
        return 2*a*b/(a+b) if a*b>0 else 0
    return [(2*t**3-3*t*t+1)*rows[i][j]+(t**3-2*t*t+t)*h*tangent(i,j)+
            (-2*t**3+3*t*t)*rows[i+1][j]+(t**3-t*t)*h*tangent(i+1,j) for j in range(1,len(rows[0]))]

def relief(x,z):
    # Low-frequency cheek, chin and muzzle, then local lids, nasal wings, lips and grooves.
    a=abs(x); asym=1 if x>0 else -1; e=a-31.5
    p=8.3*G(a,z,42,-6,20,16)+3.0*G(a,z,37,-25,20,22)-2.0*G(a,z,53,-36,15,18)
    p+=6.5*G(x,z,0,-45,35,23)+9.8*G(x,z,0,-79,24,12)-2.0*G(x,z,0,-66,22,4.0)
    eye=12.7+0.8*asym+.060*e-1.5*(e/15)**2
    p+=-9.0*G(a,z,31,15,19,11)+6.4*G(a,z,31,eye+1,15,5.2)
    p+=-2.5*g(e/15.5)*g((z-eye)/.87)-1.9*g(e/15)*g((z-eye-6.1)/1.45)
    p+=3.1*G(a,z,32,eye-3.8,17,3.4)-1.4*G(a,z,34,eye-9.5,19,2.8)
    brow=27.5+1.0*asym+.08*e-3.9*(e/21)**2
    p+=6.5*g(e/22)*g((z-brow)/5.8)+2.8*G(x,z,0,25,12,10)
    p+=13.8*G(x,z,0,5,8.0,24)+9.0*G(x,z,0,-6,9.5,17)+21.8*G(x,z,0,-15,10,8.1)
    p+=9.0*G(a,z,11,-17.8,5.3,5.3)-4.6*G(a,z,8.7,-20.2,3.0,1.8)
    p+=3.7*G(x,z,0,-21.7,3.5,4.0)-1.9*G(a,z,15,-19.5,2.5,5.1)
    p+=1.7*G(a,z,4.2,-31,2.8,7)-1.3*G(x,z,0,-31,2.8,6)
    trace=-45.4+.95*g(x/3.6)-1.30*g((a-6.5)/4.9)+1.1*(x/22)**2+.019*x
    p+=4.9*g(x/19.8)*g((z-trace-2.55)/2.45)+5.8*g(x/18.8)*g((z-trace+3.5)/3.45)
    p-=2.2*g(x/21.2)*g((z-trace)/.86)+2.0*G(a,z,22,-44,3.2,2.8)
    p-=1.1*g((a-(17.5+.31*(-z-21)))/2.9)*g((z+32)/13.4)
    return p

verts=[]; faces=[]
def shell(fn, sides, levels, mirrored=False):
    """Closed longitude shell with welded poles. Winding is corrected before volume union."""
    south=len(verts); verts.append(fn(-pi/2,0)); rings=[]
    for j in range(1,levels):
        lat=-pi/2+pi*j/levels; ring=[]
        for i in range(sides):
            ring.append(len(verts)); verts.append(fn(lat,2*pi*i/sides))
        rings.append(ring)
    north=len(verts); verts.append(fn(pi/2,0))
    for i in range(sides):
        k=(i+1)%sides
        def face(t): faces.append(tuple(reversed(t)) if mirrored else t)
        face((south,rings[0][k],rings[0][i])); face((rings[-1][i],rings[-1][k],north))
        for lo,hi in zip(rings,rings[1:]): face((lo[i],lo[k],hi[k],hi[i]))

def head(lat,lon):
    z=10+111*sin(lat); w,front,back=profile(SECTIONS,z); c=cos(lon); x=w*sin(lon)
    y=(front+back)/2-(back-front)/2*(abs(c)**.79 if c>=0 else -abs(c)**1.03)
    y-=smooth((c-.06)/.56)*relief(x,z)
    return (x,y,z)

def pinna(lat,lon,sign):
    # Polar sheet: one closed shell with a cambered concha and thick helix/antihelix.
    # The lobule, rolled perimeter and inner Y fold are analytic, not image displacement.
    u,v=cos(lat)*cos(lon),cos(lat)*sin(lon); s=sin(lat); r=sqrt(u*u+v*v)
    h=31.8*v; along=15.9*u*(1+.16*v)+3.1*v
    helix=g((r-.805)/.128)*(1-.39*g((v+.81)/.40))
    stem=g((u-(.20+.17*v))/.14)*g((v+.10)/.54)
    fork=g((u-(-.09+.42*(v-.4)))/.14)*g((v-.44)/.26)
    tragus=G(u,v,-.49,-.13,.20,.20); lobe=G(u,v,.06,-.74,.57,.30)
    mid=4.6*u+.8*v+2.9*helix+1.8*stem+1.3*fork+2.1*tragus-2.0*G(u,v,-.17,.03,.44,.43)
    half=1.42+2.55*helix+1.28*stem+1.05*fork+2*tragus+2.55*lobe
    n=mid+s*half
    return (sign*(81.8+.63*along+.7766*n),8+.7766*along-.63*n,2.0+h)

NECK=[(-170,0,13,13),(-166,62,-51,76),(-145,53,-40,70),(-122,44,-29,65),
      (-96,40,-20,65),(-74,42,-22,63),(-53,40,-20,49),(-37,0,12,12)]
def neck(lat,lon):
    z=-103.5+66.5*sin(lat); w,front,back=profile(NECK,z); x=w*sin(lon)
    y=(front+back)/2-(back-front)/2*cos(lon)
    y-=smooth(cos(lon))*2.8*g((abs(x)-(24+.23*(z+115)))/5)*g((z+106)/48)
    return (x,y,z)

def model():
    shell(head,256,204); shell(neck,96,64)
    # For disk uv, param derivatives point to the front (+x,-y) for the positive ear.
    shell(lambda a,b:pinna(a,b,1),128,78); shell(lambda a,b:pinna(a,b,-1),128,78,True)
    me=bpy.data.meshes.new('Analytic head, tapered neck and rolled pinnae'); me.from_pydata([tuple(q*.001 for q in p) for p in verts],[],faces); me.update()
    ob=bpy.data.objects.new('Head | closed lid and rolled pinna study',me); bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active=ob; ob.select_set(True)
    # Recalculate each component's winding before taking the union. The render uses one skin boundary.
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    ob.data.remesh_voxel_size=.00066; ob.data.use_remesh_fix_poles=False; ob.data.use_remesh_preserve_volume=True
    bpy.ops.object.voxel_remesh()
    m=ob.modifiers.new('Ease voxel staircase, not the silhouette','SMOOTH'); m.factor=.43; m.iterations=3; bpy.ops.object.modifier_apply(modifier=m.name)
    ob.data.polygons.foreach_set('use_smooth',[True]*len(ob.data.polygons)); ob.data.update(); ob.name='Head | closed lid and rolled pinna study'
    return ob

def material(ob):
    mat=bpy.data.materials.new('Skin | original pigment, finish and microheight'); ob.data.materials.clear(); ob.data.materials.append(mat)
    nt=mat.node_tree; P=nt.nodes['Principled BSDF']; P.subsurface_method='RANDOM_WALK'; P.distribution='MULTI_GGX'; S=P.inputs
    settings={'Metallic':0,'IOR':1.45,'Specular IOR Level':.5,'Subsurface Radius':(1,.40,.22),'Subsurface Anisotropy':0.,'Transmission Weight':0,'Thin Wall':False,'Coat Weight':0,'Emission Strength':0}
    for k,v in settings.items(): S[k].default_value=v
    def node(typ,name,pos):
        n=nt.nodes.new(typ); n.name=n.label=name; n.location=pos; return n
    def wire(a,ao,b,bi): nt.links.new(a.outputs[ao],b.inputs[bi])
    tc=node('ShaderNodeTexCoord','Coordinates | unscaled object metres',(-1050,80))
    def noise(name,pos,scale,detail):
        n=node('ShaderNodeTexNoise',name,pos); n.noise_dimensions='3D'; n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail; n.inputs['Roughness'].default_value=.5; wire(tc,'Object',n,'Vector'); return n
    macro=noise('Pigment field | 98 per metre',(-800,320),98,2.0)
    cr=node('ShaderNodeValToRGB','Pigment | linear endpoints',(-490,320)); cr.color_ramp.elements[0].color=(.37,.149,.092,1); cr.color_ramp.elements[1].color=(.51,.230,.154,1)
    wire(macro,'Fac',cr,'Fac'); wire(cr,'Color',P,'Base Color')
    meso=noise('Finish field | 176 per metre',(-800,30),176,1.5)
    rough=node('ShaderNodeMath','Finish | range 0.06 plus lower endpoint',(-485,30)); rough.operation='MULTIPLY_ADD'; rough.inputs[1].default_value=.06; wire(meso,'Fac',rough,0); wire(rough,0,P,'Roughness')
    grain=noise('Microheight | 1350 per metre',(-800,-250),1350,1.0)
    bump=node('ShaderNodeBump','Relief | microheight only',(-470,-250)); bump.inputs['Distance'].default_value=.000065; bump.inputs['Filter Width'].default_value=.1; wire(grain,'Fac',bump,'Height'); wire(bump,'Normal',P,'Normal'); P.location=(-110,300)
    nt.nodes['Material Output'].location=(235,300)
    return P,rough,bump

def aim(obj,target): obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
def area(name,location,size,height,energy,target):
    d=bpy.data.lights.new(name,'AREA'); d.shape='RECTANGLE'; d.size=size; d.size_y=height; d.energy=energy; d.color=(1,1,1); d.normalize=True
    ob=bpy.data.objects.new(name,d); bpy.context.collection.objects.link(ob); ob.location=location; aim(ob,target); return ob

def scene_setup(sc):
    sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=1
    sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=96; sc.cycles.seed=23; sc.cycles.use_animated_seed=False; sc.cycles.use_adaptive_sampling=False; sc.cycles.use_denoising=False; sc.view_layers[0].cycles.use_denoising=False
    sc.cycles.max_bounces=12; sc.cycles.diffuse_bounces=4; sc.cycles.glossy_bounces=4; sc.cycles.transmission_bounces=8; sc.cycles.volume_bounces=0; sc.cycles.sample_clamp_direct=0; sc.cycles.sample_clamp_indirect=0
    sc.cycles.light_sampling_threshold=0; sc.render.resolution_x=352; sc.render.resolution_y=384; sc.render.resolution_percentage=100; sc.render.pixel_aspect_x=sc.render.pixel_aspect_y=1; sc.render.film_transparent=False; sc.render.use_sequencer=False
    sc.render.dither_intensity=0; sc.view_settings.view_transform='AgX'; sc.view_settings.look='None'; sc.view_settings.exposure=0; sc.view_settings.gamma=1; sc.view_settings.use_white_balance=False; sc.display_settings.display_device='sRGB'
    sc.view_layers[0].use_pass_glossy_direct=True
    sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGB'; sc.render.image_settings.color_depth='8'; sc.render.image_settings.color_management='FOLLOW_SCENE'
    w=bpy.data.worlds.new('Neutral world | no HDRI'); sc.world=w; bg=w.node_tree.nodes['Background']; bg.inputs['Color'].default_value=(.66,.72,.78,1); bg.inputs['Strength'].default_value=.043
    ca=bpy.data.cameras.new('Portrait ortho'); cam=bpy.data.objects.new('Locked portrait camera',ca); sc.collection.objects.link(cam); cam.location=(.404,-.687,.028); aim(cam,(0,0,-.001)); ca.type='ORTHO'; ca.ortho_scale=.255; ca.clip_start=.01; ca.clip_end=5; ca.dof.use_dof=False; sc.camera=cam
    key=area('Key | fixed-distance orbit',(0,-.39,0),.087,.116,3.75,(0,0,0)); area('Fixed frontal return',(.16,-.38,.10),.24,.20,.46,(0,0,0)); return key

def configure(name,sc,P,rough,bump,key):
    rim=name.startswith('rim'); az=radians(149 if rim else -23); el=radians(21); pivot=(0,0,.003); radius=.395
    key.location=(radius*cos(el)*sin(az),-radius*cos(el)*cos(az),pivot[2]+radius*sin(el)); aim(key,pivot)
    wide=name.endswith('wide-key'); key.data.size=.174 if wide else .087; key.data.size_y=.232 if wide else .116
    P.inputs['Subsurface Weight'].default_value=0 if name.endswith('-off') else 1
    P.inputs['Subsurface Scale'].default_value=.010 if name.endswith('-long') else .003
    rough.inputs[2].default_value=.17 if name.endswith('smooth-finish') else .31
    bump.inputs['Strength'].default_value=0 if name.endswith('no-bump') else .23
    sc['frozen_state']=name; bpy.context.view_layer.update()

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--out',type=Path,required=True); ap.add_argument('--only',nargs='+',choices=NAMES)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]); out=a.out.resolve(); out.mkdir(exist_ok=True,parents=True)
    if any(out.iterdir()): raise RuntimeError('Use a new, empty scene directory')
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; bpy.context.preferences.filepaths.save_version=0
    key=scene_setup(sc); ob=model(); P,rough,bump=material(ob)
    for name in a.only or NAMES:
        configure(name,sc,P,rough,bump,key); sc.render.filepath='//'+name+'.png'
        bpy.ops.wm.save_as_mainfile(filepath=str(out/(name+'.blend')),compress=True,check_existing=False)
    print('FROZEN STATES',len(a.only or NAMES),'vertices',len(ob.data.vertices),'faces',len(ob.data.polygons))
if __name__=='__main__': main()
