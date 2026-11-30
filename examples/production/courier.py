"""Bellwater / Last Ferry: an original, dressed 1990s-cel courier study.
Run in a disposable background Blender with --factory-startup. No external assets.
Axes: metres, +Z up, -Y forward. All the measurements below are in metres.
"""
import argparse
import json
import math
import sys
from pathlib import Path
from bisect import bisect_right

import bpy
from mathutils import Vector

pi = math.pi
sin, cos, sqrt, exp = math.sin, math.cos, math.sqrt, math.exp
rad = math.radians
V = Vector

def clamp(x, a=0., b=1.): return min(b, max(a, x))
def smooth(a,b,t):
    t=clamp((t-a)/(b-a)); return t*t*(3-2*t)
def mix(a,b,t): return a+(b-a)*t

def srgb(v):
    c = int(v,16)/255
    return c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4

def rgba(h): return tuple(srgb(h[i:i+2]) for i in (0,2,4))+(1.,)

# Midcentury ferry livery: cold tide glass, short tomato cape, brass route stamps.
HEX = dict(ink='292238', ink_warm='633b50', hair_deep='28253e', hair='423855',
    hair_mid='625276', hair_band='aa93b5', skin='ffcca7', shade='cc8080',
    rosy='e6a18b', ivory='fff0d3', white='fff9df', iris_dark='794c48',
    iris='d49048', iris_gold='ffd275', tide_deep='164d5c', tide='247d80',
    tide_lit='55aaa0', foam='b7d7bc', coral_dark='963f51', coral='d85751',
    coral_lit='f38261', gold_dark='9c654a', gold='dfa753', brass='ffd684',
    pants_deep='28324c', pants='3c4d63', pants_lit='59697b', sole='322b3e',
    boot='674958', boot_lit='94645f', paper='f9dda1', paper_shade='d7ad78',
    bg='566a80', ground='3e5062')
MAT = {}

def plain(name, rgb):
    """Is Camera Ray → Mix(Transparent, Emission): Blender glTF's unlit pattern."""
    m=bpy.data.materials.new(name); m.diffuse_color=rgb
    m.node_tree.nodes.clear(); nt=m.node_tree
    def node(t, x):
        n=nt.nodes.new(t); n.location=(x,0); return n
    light_path=node('ShaderNodeLightPath',-420); transparent=node('ShaderNodeBsdfTransparent',-200)
    emit=node('ShaderNodeEmission',-200); emit.location.y=-170; emit.inputs[0].default_value=rgb
    shader=node('ShaderNodeMixShader',50); out=node('ShaderNodeOutputMaterial',260)
    for a,b in [(light_path.outputs['Is Camera Ray'],shader.inputs[0]),(transparent.outputs[0],shader.inputs[1]),(emit.outputs[0],shader.inputs[2]),(shader.outputs[0],out.inputs[0])]: nt.links.new(a,b)
    return m


def obj_mesh(name,verts,faces,materials,indices=None,parent=None,uv=None):
    mesh=bpy.data.meshes.new(name); mesh.from_pydata(verts,[],faces); mesh.update()
    ob=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(ob)
    if parent is not None: ob.parent=parent
    if isinstance(materials,str): materials=[materials]
    for m in materials: mesh.materials.append(MAT[m] if isinstance(m,str) else m)
    if indices is not None:
        for p,i in zip(mesh.polygons,indices): p.material_index=i
    if uv is not None:
        layer=mesh.uv_layers.new(name='FacePlate')
        for loop in mesh.loops: layer.data[loop.index].uv=uv[loop.vertex_index]
    return ob


def empty(name,parent=None,at=(0,0,0)):
    ob=bpy.data.objects.new(name,None); bpy.context.collection.objects.link(ob)
    ob.empty_display_type='PLAIN_AXES'; ob.empty_display_size=.06
    ob.parent=parent; ob.location=at; return ob


def rings(name,rows,colors,parent=None,n=32,warp=None):
    """Each row is (z, x center, y center, x radius, y radius). UV-free clothing."""
    verts=[]; faces=[]; ids=[]
    for j,(z,x,y,rx,ry) in enumerate(rows):
        for i in range(n):
            a=2*pi*i/n; p=(x+rx*sin(a),y-ry*cos(a),z)
            verts.append(warp(*p,a,j) if warp else p)
    for j in range(len(rows)-1):
        for i in range(n):
            k=(i+1)%n; faces.append((j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i))
            a=(i+.5)*2*pi/n; dot=-.58*sin(a)+.78*cos(a)
            ids.append(0 if len(colors)==1 else (0 if dot<-.10 else (1 if dot<.81 or len(colors)<3 else 2)))
    faces.extend([tuple(reversed(range(n))),tuple(range((len(rows)-1)*n,len(rows)*n))]); ids.extend([0,len(colors)-1])
    return obj_mesh(name,verts,faces,colors,ids,parent)


def tube(name,rows,colors,parent,n=12):
    """Closed tapered cross-sections normal to a 3D limb / fabric / badge stroke."""
    pts=[V(r[:3]) for r in rows]; vs=[]; fs=[]; ids=[]
    for j,row in enumerate(rows):
        t=(pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)]).normalized(); guide=V((0,-1,0))
        if abs(t.dot(guide))>.95: guide=V((0,0,1))
        u=t.cross(guide).normalized(); v=t.cross(u).normalized()
        for i in range(n):
            a=2*pi*i/n; vs.append(tuple(pts[j]+u*(row[3]*cos(a))+v*(row[4]*sin(a))))
    for j in range(len(rows)-1):
        for i in range(n):
            k=(i+1)%n; fs.append((j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i))
            ids.append(0 if len(colors)==1 else (0 if i<n//2 else (2 if len(colors)>2 and i>n*.72 else 1)))
    fs.extend([tuple(reversed(range(n))),tuple(range((len(rows)-1)*n,len(rows)*n))]); ids.extend([0,len(colors)-1])
    return obj_mesh(name,vs,fs,colors,ids,parent)


def patch(name,coords,mat,parent,back=.0):
    # The visible face is in the X/Z plane; reverse the input winding if needed.
    verts=list(coords); normal=(V(verts[1])-V(verts[0])).cross(V(verts[2])-V(verts[0]))
    idx=list(range(len(verts))); idx=idx if normal.y<=0 else list(reversed(idx))
    fs=[tuple(idx)]
    if back:
        m=len(verts); verts += [(x,y+back,z) for x,y,z in coords]
        fs+=[tuple(i+m for i in reversed(idx))]+[(i,(i+1)%m,(i+1)%m+m,i+m) for i in range(m)]
    return obj_mesh(name,verts,fs,mat,parent=parent)


def xy_strip(name,points,widths,mat,parent,depth=0):
    """A calligraphic ribbon in X/Z with arbitrary front depth per point."""
    vs=[]; fs=[]
    for i,(x,y,z) in enumerate(points):
        a=points[max(0,i-1)]; b=points[min(len(points)-1,i+1)]
        dx,dz=b[0]-a[0],b[2]-a[2]; l=math.hypot(dx,dz) or 1
        ox,oz=-dz/l*widths[i]/2,dx/l*widths[i]/2
        vs.extend([(x+ox,y+depth,z+oz),(x-ox,y+depth,z-oz)])
        if i: fs.append((2*i-2,2*i-1,2*i+1,2*i))
    return obj_mesh(name,vs,fs,mat,parent=parent)


def badge(name,x,y,z,rx,rz,mat,parent,n=32):
    return patch(name,[(x+rx*cos(a*2*pi/n),y,z+rz*sin(a*2*pi/n)) for a in range(n)],mat,parent)


def head_profile(z):
    k=min(len(PROFILE)-2,max(0,bisect_right([r[0] for r in PROFILE],z)-1)); a,b=PROFILE[k:k+2]
    t=clamp((z-a[0])/(b[0]-a[0])); return [mix(aa,bb,t) for aa,bb in zip(a[1:],b[1:])]

# Head pivot at the neck, not the cheeks. Cheek, jaw and chin have separate widths.
PROFILE=[(.020,.009,-.046,.040,.035),(.034,.047,-.040,.080,.056),(.060,.084,-.022,.120,.082),
    (.088,.112,-.012,.139,.106),(.125,.140,-.004,.149,.140),(.170,.160,0,.154,.161),
    (.218,.173,.002,.153,.180),(.266,.174,.006,.154,.184),(.320,.166,.013,.148,.180),
    (.363,.145,.015,.132,.155),(.395,.104,.016,.095,.118),(.417,.046,.017,.047,.064),(.422,.006,.018,.008,.011)]

def nose(x,z):
    return .034*exp(-(x/.027)**2-((z-.154)/.024)**2)+.013*exp(-(x/.019)**2-((z-.188)/.050)**2)+.006*exp(-(x/.056)**2-((z-.096)/.021)**2)

def surface(x,z):
    rx,y,front,_=head_profile(z); co=sqrt(max(0,1-(x/rx)**2))
    return y-front*co**.70-nose(x,z)*co


def face_mesh(head):
    n=96; vz=sorted(set(round(mix(.020,.422,j/67),6) for j in range(68)) | {r[0] for r in PROFILE})
    vs=[]; fs=[]; uv=[]
    for z in vz:
        rx,y,f,b=head_profile(z)
        for i in range(n):
            a=2*pi*i/n; x=rx*sin(a); c=cos(a)
            vs.append((x,y-f*c**.70-nose(x,z)*c if c>=0 else y+b*(-c)**.9,z)); uv.append((.5+x/.36,(z-.020)/.402))
    for j in range(len(vz)-1):
        for i in range(n):
            k=(i+1)%n; fs.append((j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i))
    fs.extend([tuple(reversed(range(n))),tuple(range((len(vz)-1)*n,len(vz)*n))]); return obj_mesh('FaceSkin',vs,fs,'skin',parent=head,uv=uv)


def eye_bounds(s,x):
    t=clamp((s*x-.021)/.125); wave=sin(pi*t)**.76
    mid=.215 + .012*t
    return mid-.029*wave,mid+.040*wave


def eye_surface(s,x,z):
    dx=(s*x-.084)/.070; dz=(z-.226)/.056
    return surface(x,z)-.0022-.008*max(0,1-dx*dx-dz*dz)


def eye(head,s):
    side='R' if s==1 else 'L'; gaze=empty('EyeGaze.'+side,head); vs=[]; fs=[]
    for i in range(41):
        x=s*mix(.021,.146,i/40); lo,hi=eye_bounds(s,x)
        for j in range(7):
            z=mix(lo,hi,j/6); vs.append((x,eye_surface(s,x,z),z))
        if i:
            for j in range(6): fs.append(((i-1)*7+j,i*7+j,i*7+j+1,(i-1)*7+j+1))
    obj_mesh('EyeWhite.'+side,vs,fs,'ivory',parent=head)
    def iris_disk(label,cx,cz,rx,rz,depth,cols,cut=False):
        vs=[]; fs=[]; ids=[]
        for i in range(29):
            u=mix(-1,1,i/28); x=s*cx+rx*u; w=sqrt(max(0,1-u*u)); lo,hi=cz-rz*w,cz+rz*w
            if cut:
                elo,ehi=eye_bounds(s,x); lo=max(lo,elo+.0005); hi=min(hi,ehi-.0005)
            for j in range(9):
                z=mix(lo,hi,j/8); vs.append((x,eye_surface(s,x,z)-depth,z))
            if i:
                for j in range(8):
                    idx=(i-1)*9+j; fs.append((idx,idx+9,idx+10,idx+1))
                    z=(vs[idx][2]+vs[idx+10][2])*.5
                    ids.append(0 if len(cols)==1 or z>.232 else (1 if z>.209 else 2))
        return obj_mesh(label+'.'+side,vs,fs,cols,ids,gaze)
    iris_disk('IrisRim',.081,.230,.0305,.040,.0008,['ink'],True)
    iris_disk('Iris',.081,.230,.0264,.037,.0015,['iris_dark','iris','iris_gold'],True)
    iris_disk('Pupil',.081,.233,.0125,.027,.0021,['ink'],True)
    # The bright mark has one parent: moving an iris never leaves its glint on the lid.
    iris_disk('Glint',.081-s*.010,.241,.0085,.010,.0035,['white'])
    iris_disk('IrisFleck',.081+s*.013,.209,.003,.004,.003,['white'])
    points=[]; widths=[]
    for i in range(31):
        t=i/30; x=s*mix(.021,.146,t); z=eye_bounds(s,x)[1]+.0016
        points.append((x,eye_surface(s,x,z)-.0035,z)); widths.append(.002+.008*sin(pi*t*.77)**.75)
    points.append((s*.155,surface(s*.151,.240)-.003,.242)); widths.append(.0004)
    xy_strip('UpperLash.'+side,points,widths,'ink',head)
    pts=[]; widths=[]
    for i in range(14):
        t=mix(.49,.98,i/13); x=s*mix(.021,.146,t); z=eye_bounds(s,x)[0]
        pts.append((x,eye_surface(s,x,z)-.002,z)); widths.append(.0003+.0027*max(0,sin(pi*i/13))**.65)
    xy_strip('LowerLash.'+side,pts,widths,'ink_warm',head)
    curve=[(.032,.271,.001),(.050,.279,.006),(.073,.284,.008),(.098,.284,.007),(.121,.278,.004),(.139,.266,.0007)]
    xy_strip('Brow.'+side,[(s*x,surface(s*x,z)-.003,z) for x,z,_ in curve],[w for _,_,w in curve],'hair',head)
    return gaze


STROKES=[ # Interior only. Do not outline the entire face or double the upper lash.
    [(-.041,.102,.28),(-.027,.100,.85),(-.009,.101,1.),(.008,.103,.94),(.022,.108,.68),(.030,.114,.12)],
    [(-.011,.158,.20),(-.006,.150,.75),(.003,.148,1.),(.013,.153,.18)],
    [(.088,.155,.18),(.098,.162,1.),(.106,.166,.12)],
    [(.101,.151,.18),(.109,.157,.9),(.115,.160,.10)]]

def contour(head,wide):
    vs=[]; fs=[]; base=.016 if wide else .0025
    for j,row in enumerate(STROKES):
        if wide and j==3: continue
        start=len(vs)
        for i,(x,z,f) in enumerate(row):
            a=row[max(0,i-1)]; b=row[min(len(row)-1,i+1)]; dx,dz=b[0]-a[0],b[1]-a[1]; l=math.hypot(dx,dz)
            ox,oz=-dz/l*base*f*.5,dx/l*base*f*.5
            for xx,zz in [(x+ox,z+oz),(x-ox,z-oz)]: vs.append((xx,surface(xx,zz)-.0016,zz))
            if i:
                n=start+2*i; fs.append((n-2,n-1,n+1,n))
    return obj_mesh('FaceContourFar' if wide else 'FaceContour',vs,fs,'ink_warm',parent=head)


def cap_hair(head):
    n=64; k=13; vs=[]; fs=[]; ids=[]
    for j in range(k):
        t=j/(k-1)
        for i in range(n):
            a=i*2*pi/n; c=cos(a); bottom=.018+.300*smooth(-.12,.89,c)+.012*sin(7*a)
            z=mix(bottom,.425,t); width=(.178+.012*(1-t))*sqrt(max(.003,1-((z-.236)/.192)**2)) if z>.240 else .179+.010*cos(t*pi/2)
            depth=.189*sqrt(max(.003,1-((z-.233)/.192)**2)) if z>.235 else .178
            # Never let an interpolated bob ellipse slip *inside* the actual skull;
            # this otherwise exposes a false bald band in the 49-degree side view.
            rx,cy,front,back=head_profile(z); clearance=mix(.011,.004,smooth(.343,.370,z))
            width=max(width,rx+clearance); yy=.022-depth*c
            yy=min(yy,cy-(front+clearance)*c**.70) if c>=0 else max(yy,cy+(back+clearance)*(-c)**.90)
            vs.append((width*sin(a),yy,z));
    for j in range(k-1):
        for i in range(n):
            q=(i+1)%n; fs.append((j*n+i,j*n+q,(j+1)*n+q,(j+1)*n+i))
            a=(i+.5)*2*pi/n; ids.append(2 if -.80<sin(a)<-.12 and cos(a)>0 else int(cos(a)>.08))
    fs.extend([tuple(reversed(range(n))),tuple(range((k-1)*n,k*n))]); ids.extend([0,1]); obj_mesh('Windcut bob',vs,fs,['hair_deep','hair','hair_mid'],ids,head)


def lock_surface(rows,t,u):
    # Centerline and widths interpolate along growth. The last coordinate arches the lock.
    k=min(len(rows)-2,int(clamp(t)*(len(rows)-1))); f=t*(len(rows)-1)-k
    x,y,z,w=[mix(a,b,f) for a,b in zip(rows[k],rows[k+1])]; dx=rows[k+1][0]-rows[k][0]; dz=rows[k+1][2]-rows[k][2]; length=math.hypot(dx,dz) or 1
    ox,oz=-dz/length*w*u,dx/length*w*u
    zz=z+oz; underband=.021*smooth(.335,.360,zz) if y<-.075 else 0.
    return (x+ox,y-(1-abs(u))*.010*sin(pi*clamp(t))+.003*abs(u)+underband,zz)


def lock(name,rows,head,highlight=False):
    width=[-1.,-.68,-.20,.42,1.]; vs=[]; fs=[]; ids=[]; m=len(width); l=len(rows)
    for i in range(l):
        for u in width: vs.append(lock_surface(rows,i/(l-1),u))
    for i in range(l-1):
        for j in range(m-1):
            k=i*m+j; fs.append((k,k+1,k+1+m,k+m)); ids.append([0,1,2,1][j])
    # Back thickness makes the pointed tips read at a grazing angle too.
    vs += [(x,y+.015,z) for x,y,z in vs]; count=l*m
    for i in range(l-1):
        for j in [0,m-1]:
            a=i*m+j; fs.append((a,a+m,a+m+count,a+count)); ids.append(0)
    for i in range(l-1):
        for j in range(m-1):
            k=count+i*m+j; fs.append((k+m,k+1+m,k+1,k)); ids.append(0)
    ob=obj_mesh(name,vs,fs,['hair_deep','hair','hair_mid'],ids,head)
    if not highlight: return ob
    def stripe(offset):
        vs=[]
        for t,u,w in [(.20,-.38,.008),(.27,-.31,.19),(.34,-.26,.25),(.43,-.20,.14),(.53,-.15,.003)]:
            for v in (u-w,u+w):
                x,y,z=lock_surface(rows,t+offset,v); vs.append((x,y-.0017,z))
        return vs
    h=obj_mesh('Crest.'+name,stripe(0),[(j,j+1,j+3,j+2) for j in range(0,8,2)],'hair_band',parent=head)
    h.shape_key_add(name='Rest'); key=h.shape_key_add(name='Slide toward tip');
    for v,co in zip(key.data,stripe(.13)): v.co=co
    return ob


def make_hat(head):
    def tilt(x,y,z,a,j): return (x,y,z-.125*x+.028*y)
    rings('Cap / midnight underband',[(.347,.004,.009,.169,.157),(.354,.005,.009,.183,.171),(.383,.010,.012,.182,.171)],['ink','hair'],head,warp=tilt)
    rings('Cap / floating crown',[(.372,.009,.014,.184,.168),(.387,.008,.016,.198,.181),(.421,-.004,.019,.198,.179),(.452,-.020,.020,.167,.150),(.471,-.042,.023,.110,.099),(.476,-.054,.025,.055,.054)],['coral_dark','coral','coral_lit'],head,warp=tilt)
    # A low forward brim, tapered at both temples, not a disk through the skull.
    vs=[]; fs=[]; ids=[]
    for i in range(29):
        a=mix(-1.24,1.18,i/28); e=sin(pi*i/28)**.75; x=.18*sin(a); y=.008-.160*cos(a); z=.353-.125*x
        vs.extend([(x,y,z+.004),(x*1.025,y-.052*e-.002,z-.013*e),(x*1.025,y-.052*e-.002,z-.020*e-.001)])
        if i:
            k=3*i; fs.extend([(k-3,k,k+1,k-2),(k-2,k+1,k+2,k-1)]); ids.extend([1,0])
    obj_mesh('Cap / short visor',vs,fs,['ink','coral_dark'],ids,head)
    badge('Cap / seal rim',.075,-.150,.403,.026,.024,'ink_warm',head)
    badge('Cap / brass seal',.075,-.151,.403,.021,.019,'brass',head)
    patch('Cap / tide arrow',[(.062,-.152,.400),(.075,-.152,.415),(.087,-.152,.400),(.078,-.152,.403),(.075,-.152,.398),(.071,-.152,.403)],'coral_dark',head)


def make_head(root):
    head=empty('Head',root,(0,0,1.553)); face=face_mesh(head)
    for s in (-1,1):
        ear=rings('Ear.'+str(s),[(.144,s*.152,.0,.007,.015),(.159,s*.166,.0,.018,.027),(.190,s*.170,.002,.026,.026),(.213,s*.166,.004,.020,.023),(.220,s*.161,.004,.010,.012)],['shade','skin'],head,n=20)
        eye(head,s)
    thin=contour(head,False); far=contour(head,True); cap_hair(head)
    locks=[('Fringe / crosswind',[(.064,-.137,.368,.055),(.022,-.161,.341,.053),(-.022,-.164,.321,.046),(-.061,-.158,.306,.034),(-.106,-.146,.273,.002)],True),
        ('Fringe / narrow widow',[(.085,-.131,.360,.032),(.062,-.159,.333,.032),(.041,-.169,.316,.025),(.018,-.169,.297,.017),(-.007,-.164,.273,.001)],True),
        ('Fringe / open window',[(.074,-.130,.362,.031),(.096,-.148,.339,.031),(.122,-.135,.317,.027),(.145,-.116,.295,.019),(.161,-.093,.261,.001)],True),
        ('Lock / port', [(-.125,-.096,.338,.042),(-.153,-.101,.282,.039),(-.164,-.095,.220,.032),(-.160,-.094,.161,.025),(-.143,-.099,.109,.014),(-.124,-.104,.081,.001)],True),
        ('Lock / starboard',[(.145,-.083,.331,.040),(.167,-.090,.282,.032),(.172,-.078,.223,.029),(.161,-.081,.178,.023),(.144,-.088,.143,.001)],True),
        ('Lock / nape',[(-.155,.033,.272,.045),(-.188,.041,.207,.039),(-.197,.041,.142,.036),(-.189,.023,.083,.022),(-.216,-.007,.044,.002)],False),
        ('Lock / windtip',[(.153,.025,.273,.042),(.185,.030,.204,.049),(.193,.031,.144,.033),(.203,.011,.099,.025),(.229,-.020,.085,.001)],False)]
    for nm,rows,hi in locks: lock(nm,rows,head,hi)
    # Short, fan-shaped side queue. Ribbon cuffs break up the dark negative shape.
    tube('Queue / tie',[(-.146,.098,.210,.038,.039),(-.183,.102,.207,.035,.038),(-.198,.105,.201,.038,.036)],['gold_dark','gold','brass'],head)
    lock('Queue / upper leaf',[(-.188,.113,.201,.028),(-.239,.116,.199,.043),(-.280,.115,.170,.045),(-.313,.110,.154,.029),(-.349,.088,.165,.001)],head,True)
    lock('Queue / lower leaf',[(-.188,.111,.196,.030),(-.233,.103,.178,.049),(-.264,.094,.137,.049),(-.291,.080,.101,.031),(-.326,.061,.088,.001)],head,False)
    make_hat(head); return head,face,thin,far


def make_body(root):
    def loft(name,rows,colors,n=32): return rings(name,rows,colors,root,n=n)
    # Planted feet, one toe forward; faceted soles and the wide waistband frame the figure.
    for s in (-1,1):
        side='L' if s<0 else 'R'; x=.119*s; dy=-.048 if s==1 else .038
        def boot(rows): return [(z,x+dx*s,dy+y,rx,ry) for z,dx,y,rx,ry in rows]
        loft('Boot / welt.'+side,boot([(0,.025,-.046,.068,.121),(.018,.025,-.047,.075,.127),(.039,.025,-.046,.075,.124),(.048,.024,-.042,.072,.119)]),['sole','boot'],24)
        loft('Boot / leather.'+side,boot([(.036,.024,-.042,.073,.119),(.068,.025,-.051,.074,.112),(.089,.024,-.044,.069,.097),(.116,.020,-.016,.064,.076),(.18,.017,.008,.058,.059),(.263,.010,.008,.063,.060),(.343,.001,.010,.075,.066)]),['sole','boot','boot_lit'],24)
        for z,ra,rb,co in [(.305,.076,.068,['gold_dark','gold']),(.339,.078,.070,['ink','boot_lit'])]:
            loft('Boot / band '+str(z)+'.'+side,boot([(z,0,.009,ra,rb),(z+.022,0,.009,ra,rb)]),co,24)
        leg=[(x,dy+.012,.334,.068,.063),(x,dy+.01,.39,.069,.069),(s*.106,dy-.004,.465,.065,.072),(s*.105,dy-.014,.522,.076,.076),(s*.111,dy+.004,.614,.082,.086),(s*.105,.018,.756,.104,.104),(s*.090,.024,.905,.107,.111),(s*.084,.020,.976,.083,.098)]
        tube('Trouser / pleat.'+side,leg,['pants_deep','pants','pants_lit'],root,16)
        xy_strip('Boot / stitch.'+side,[(x+.012*s,dy-.060,.141),(x+.018*s,dy-.055,.219),(x+.016*s,dy-.055,.285)], [.001,.009,.003],'gold',root)
    loft('Trousers / high waist',[(.831,0,.025,.165,.108),(.909,0,.022,.189,.128),(1.006,0,.020,.157,.105),(1.053,0,.015,.148,.094)],['pants_deep','pants','pants_lit'])
    loft('Belt / webbing',[(.991,0,.014,.159,.110),(1.025,0,.014,.160,.110)],['ink','boot'])
    # A boxy cropped ferry jacket tapering to a knitted hem; volume remains under its capelet.
    loft('Jacket / rib hem',[(1.013,0,.010,.159,.107),(1.020,0,.009,.174,.115),(1.073,0,.009,.178,.116)],['tide_deep','tide'],32)
    loft('Jacket / storm shell',[(1.054,0,.011,.178,.116),(1.090,0,.013,.205,.141),(1.237,0,.009,.198,.144),(1.357,-.004,.011,.234,.148),(1.414,-.003,.017,.252,.139),(1.459,0,.017,.203,.120),(1.481,0,.010,.114,.086)],['tide_deep','tide','tide_lit'],36)
    # Two irregular angled panels read at thumbnail scale, not stitching noise.
    patch('Jacket / light pocket',[(-.18,-.069,1.172),(-.073,-.132,1.162),(-.069,-.134,1.132),(-.17,-.085,1.140)],'foam',root)
    patch('Jacket / pocket slit',[(.041,-.134,1.168),(.154,-.103,1.20),(.153,-.104,1.186),(.039,-.135,1.153)],'tide_deep',root)
    tube('Neck',[(0,.006,1.43,.071,.067),(0,.006,1.52,.065,.061),(0,.003,1.61,.067,.066)],['shade','rosy','skin'],root,24)
    def cape_warp(x,y,z,a,j): return x,y,z+(1-j/3)*(.035*sin(a+.50)-.030*cos(2*a-.5))
    rings('Capelet / signal red',[(1.340,0,.014,.277,.160),(1.371,0,.014,.279,.164),(1.452,-.006,.018,.208,.139),(1.499,-.008,.012,.098,.087)],['coral_dark','coral','coral_lit'],root,n=48,warp=cape_warp)
    for offset,width,col in [(.009,.004,'brass'),(.020,.002,'coral_dark')]:
        coords=[]
        for j in range(39):
            a=mix(-1.48,1.48,j/38); z=1.340+offset+.035*sin(a+.50)-.030*cos(2*a-.5)
            coords.append((.282*sin(a),.014-.166*cos(a),z))
        xy_strip('Capelet / narrow piping '+str(offset),coords,[width for _ in coords],col,root)
    rings('Collar / sailor roll',[(1.474,-.005,.009,.104,.091),(1.489,-.003,.007,.107,.095),(1.525,-.001,.006,.078,.077)],['coral_dark','coral','coral_lit'],root)
    # Exposed far arm and folded near arm. Mitts have an independent thumb and knuckle lobes.
    arms={'R':[(.197,.016,1.399,.086,.085),(.254,.024,1.345,.090,.087),(.299,.029,1.246,.075,.074),(.327,.018,1.200,.072,.071),(.344,-.007,1.217,.065,.067),(.370,-.047,1.266,.061,.065),(.388,-.071,1.298,.049,.051)],
          'L':[(-.199,.015,1.394,.090,.085),(-.239,.021,1.339,.093,.089),(-.276,.014,1.239,.076,.076),(-.284,-.010,1.198,.070,.073),(-.254,-.056,1.207,.068,.069),(-.207,-.100,1.247,.060,.062),(-.157,-.146,1.298,.047,.050)]}
    for side,rows in arms.items(): tube('Jacket / sleeve.'+side,rows,['tide_deep','tide','tide_lit'],root,16)
    tube('Cuff.R',[(.375,-.050,1.272,.061,.061),(.395,-.078,1.304,.055,.052),(.398,-.084,1.310,.050,.048)],['ink','foam'],root,16)
    tube('Cuff.L',[(-.181,-.124,1.273,.058,.057),(-.153,-.152,1.302,.052,.054),(-.149,-.155,1.309,.048,.049)],['ink','foam'],root,16)
    tube('Glove.R',[(.394,-.080,1.300,.038,.039),(.404,-.097,1.327,.048,.038),(.420,-.103,1.360,.040,.032),(.423,-.108,1.374,.030,.024)],['boot','gold','brass'],root,16)
    tube('Glove.L',[(-.151,-.144,1.294,.036,.034),(-.140,-.164,1.316,.048,.038),(-.121,-.176,1.347,.043,.033),(-.108,-.177,1.358,.026,.021)],['boot','gold','brass'],root,16)
    tube('Glove / hooked thumb.L',[(-.119,-.175,1.316,.021,.020),(-.095,-.187,1.327,.019,.018),(-.092,-.186,1.344,.014,.014),(-.101,-.184,1.353,.009,.009)],['gold_dark','brass'],root)
    for j in range(3):
        x=-.15+j*.011; z=1.344+j*.004
        tube('Glove / bent fingers '+str(j),[(x,-.180,z-.021,.009,.012),(x+.008,-.204,z-.003,.009,.010),(x+.019,-.203,z+.002,.007,.009)],['gold_dark','gold'],root,8)
    # Real folded route card in the raised hand, two corners protrude from the mitt.
    paper=[(.367,-.113,1.331),(.483,-.110,1.365),(.466,-.109,1.447),(.349,-.111,1.415)]
    patch('Route card / board',paper,'paper_shade',root,.008)
    patch('Route card / face',[(x,y-.001,z+.002) for x,y,z in paper],'paper',root)
    patch('Route card / red margin',[(.349,-.114,1.414),(.465,-.114,1.447),(.466,-.114,1.438),(.351,-.114,1.404)],'coral',root)
    xy_strip('Route card / waterway',[(.366,-.115,1.388),(.386,-.115,1.382),(.401,-.115,1.399),(.423,-.115,1.393),(.447,-.115,1.417)],[.004,.007,.007,.007,.003],'tide',root)
    badge('Route card / destination',.446,-.116,1.416,.007,.007,'coral',root)
    tube('Glove / hooked thumb.R',[(.398,-.108,1.329,.018,.016),(.390,-.125,1.351,.017,.015),(.397,-.129,1.366,.012,.010)],['gold_dark','brass'],root)
    # Satchel, flap and strap make the occupation visible even without the route card.
    strap=[(-.174,-.087,1.439),(-.120,-.137,1.367),(-.063,-.148,1.304),(.012,-.145,1.226),(.100,-.124,1.130),(.163,-.090,1.038),(.194,-.035,.983)]
    xy_strip('Sling / leather',strap,[.040,.042,.041,.040,.040,.044,.035],'ink_warm',root)
    xy_strip('Sling / woven center',[(x,y-.001,z) for x,y,z in strap],[.020,.020,.019,.019,.019,.020,.019],'gold',root)
    loft('Satchel / box bellows',[(.763,.204,-.014,.066,.052),(.778,.210,-.011,.106,.068),(.806,.212,-.010,.117,.076),(.946,.202,-.008,.114,.082),(.995,.195,-.007,.097,.067)],['ink_warm','boot','boot_lit'],24)
    patch('Satchel / ochre flap',[(.093,-.077,.966),(.148,-.103,1.003),(.275,-.096,.989),(.315,-.079,.960),(.290,-.096,.899),(.235,-.105,.864),(.125,-.101,.894)],'gold',root,.008)
    badge('Satchel / clasp',.222,-.107,.899,.023,.020,'ink_warm',root)
    badge('Satchel / clasp pin',.222,-.108,.900,.012,.010,'brass',root)
    # Two scarf tails sweep against the queue. Their negative gap is part of the silhouette.
    patch('Neckerchief / flying pennant',[(.062,.072,1.492),(.169,.080,1.527),(.247,.074,1.572),(.309,.080,1.597),(.273,.082,1.547),(.305,.083,1.549),(.249,.083,1.502),(.175,.083,1.472),(.083,.075,1.469)],'coral_lit',root,.009)
    patch('Neckerchief / under pennant',[(.082,.086,1.491),(.174,.088,1.482),(.260,.088,1.507),(.293,.088,1.507),(.267,.088,1.480),(.287,.088,1.475),(.224,.088,1.459),(.143,.088,1.455)],'coral_dark',root,.008)


BEATS=[(1,-18),(7,-11),(9,1),(11,17),(13,30),(15,26),(25,17),(27,3),(29,-11),(31,-18),(36,-18)]

def head_action(head):
    for f,angle in BEATS:
        head.rotation_euler.z=rad(angle); head.keyframe_insert(data_path='rotation_euler',index=2,frame=f,group='Held exposures')
    act=head.animation_data.action; act.name='HeadTurn'
    for fc in act.layers[0].strips[0].channelbags[0].fcurves:
        for pt in fc.keyframe_points: pt.interpolation='CONSTANT'
    return act


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene; sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=1.; sc.frame_start=1; sc.frame_end=36; sc.render.fps=24
    bpy.context.preferences.filepaths.save_version=0
    MAT.clear()
    for name,h in HEX.items(): MAT[name]=plain('BW / '+name,rgba(h))
    return sc


def export(folder, root, face, thin, far):
    # A distro Blender may inherit the launching shell's virtualenv. Its stock
    # glTF add-on needs the NumPy belonging to this same Python installation.
    # Use only an already-installed base package; do not install or persist paths.
    from importlib.util import find_spec
    import sysconfig
    if find_spec('numpy') is None:
        for scheme in ('platlib','purelib'):
            base=Path(sysconfig.get_path(scheme,vars={'base':sys.base_prefix,'platbase':sys.base_exec_prefix}))
            if (base/'numpy'/'__init__.py').is_file() and str(base) not in sys.path: sys.path.append(str(base))
        if find_spec('numpy') is None: raise RuntimeError('The stock Blender glTF exporter needs its matching NumPy. Run Blender outside the unrelated virtualenv.')
    # glTF has no core per-node visibility: give the receiver BOTH alternatives.
    bpy.ops.object.select_all(action='DESELECT'); root.select_set(True)
    for ob in root.children_recursive: ob.select_set(True)
    bpy.context.view_layer.objects.active=root
    bpy.ops.export_scene.gltf(filepath=str(folder/'Courier.glb'),export_format='GLB',use_selection=True,
        use_visible=False,use_renderable=False,export_yup=True,export_cameras=False,export_lights=False,
        export_animations=True,export_animation_mode='ACTIONS',export_force_sampling=False,
        export_frame_range=True,export_morph_animation=False,export_extras=False)
    far.hide_render=True; far.hide_set(True); thin.hide_render=False; thin.hide_set(False)


def driver(owner,path,variables,expression):
    """Restricted/simple Blender drivers. No frame handler, driver namespace or autoexec."""
    fc=owner.driver_add(path); d=fc.driver; d.type='SCRIPTED'
    for name,target,source in variables:
        v=d.variables.new(); v.name=name; v.type='SINGLE_PROP'; v.targets[0].id=target; v.targets[0].data_path=source
    d.expression=expression; return fc


def prop(head,name,default,lo,hi,text):
    head[name]=float(default); head.id_properties_ui(name).update(min=lo,max=hi,soft_min=lo,soft_max=hi,description=text)


def live_controls(head):
    prop(head,'EdgeSoftness',.028,.002,.12,'Half-width in threshold units. Widen a pixel-crawling boundary before adding bands.')
    prop(head,'SideBlend',.22,.01,.55,'Blend width around the local key side seam (sine of yaw), not degrees.')
    prop(head,'BacklightCeiling',.76,.55,1.,'Stop the painted shadow advancing at this threshold; preserve a side rim when backlit. At 1 the rim can vanish behind the bob.')
    prop(head,'WorldFixed',0,0,1,'Rejected control at 1: deliberately ignore the turning head when evaluating the nominated key.')
    prop(head,'EyeAim',0,-1,1,'Shared tangent aim, up to 10 mm; lid-normalized morphs keep pupils and graphic glints seated.')
    prop(head,'HairBandSlide',0,0,1,'Slide the shaped shine patch up to 0.13 of the named lock, from root toward tip.')
    prop(head,'HairBandGain',.86,0,1,'Strength of the painted broad crest; zero replaces the light paint with the middle hair color.')
    for side,s in [('L',-1),('R',1)]:
        for mesh in bpy.data.objects['EyeGaze.'+side].children:
            mesh.shape_key_add(name='Rest')
            for direction,label in [(-1,'Aim left'),(1,'Aim right')]:
                key=mesh.shape_key_add(name=label)
                for i,base in enumerate(mesh.data.vertices):
                    x,y,z=base.co; nx=x+.010*direction; lo,hi=eye_bounds(s,x); nlo,nhi=eye_bounds(s,nx)
                    nz=nlo+((z-lo)/max(.00001,hi-lo))*(nhi-nlo)
                    key.data[i].co=(nx,eye_surface(s,nx,nz)+(y-eye_surface(s,x,z)),nz)
                driver(key,'value',[('aim',head,'["EyeAim"]')], 'max(-aim,0)' if direction<0 else 'max(aim,0)')
    for ob in head.children:
        if ob.name.startswith('Crest.'):
            driver(ob.data.shape_keys.key_blocks['Slide toward tip'],'value',[('slide',head,'["HairBandSlide"]')],'slide')
    nt=MAT['hair_band'].node_tree; emit=next(n for n in nt.nodes if n.type=='EMISSION'); n=nt.nodes.new('ShaderNodeMixRGB'); n.label='Painted crest gain'; n.location=(-460,-240)
    n.inputs[1].default_value=rgba(HEX['hair_mid']); n.inputs[2].default_value=rgba(HEX['hair_band']); nt.links.new(n.outputs[0],emit.inputs[0]); driver(n.inputs[0],'default_value',[('gain',head,'["HairBandGain"]')],'gain')


def field_image():
    """Original hand-shaped cheek contours rasterized into two asymmetric UV fields."""
    n=160; img=bpy.data.images.new('Cheek order / R east, G west, B nose reserve',width=n,height=n,alpha=True,is_data=True)
    img.colorspace_settings.name='Non-Color'
    knots=[(0,.115,.115),(.11,.070,.045),(.21,.015,-.018),(.31,-.056,-.085),(.37,-.100,-.073),(.44,.015,.045),(.50,.100,.064),(.60,.072,.086),(.73,-.035,-.024),(.85,-.053,-.048),(1.,.025,.025)]
    vs=[r[0] for r in knots]; pix=[]
    for j in range(n):
        v=(j+.5)/n; k=min(len(knots)-2,max(0,bisect_right(vs,v)-1)); a,b=knots[k:k+2]; phase=smooth(a[0],b[0],v)
        east,west=[mix(a[i],b[i],phase) for i in (1,2)]
        for i in range(n):
            u=(i+.5)/n
            # The nose reserve is a narrow authored highlight, not a second normal map.
            reserve=.76*exp(-((u-.51)/.033)**2-((v-.353)/.032)**2)
            pix.extend([.008+.992*clamp(u+east)**1.56,.008+.992*clamp(1-u+west)**1.56,reserve,1.])
    img.pixels.foreach_set(pix); img.update(); img.pack(); return img


def live_face(face,head,key):
    m=bpy.data.materials.new('Bellwater / FACE · head-local key'); m.diffuse_color=rgba(HEX['skin']); nt=m.node_tree; nt.nodes.clear()
    def node(t,label,x,y):
        n=nt.nodes.new(t); n.name=label; n.label=label; n.location=(x,y); return n
    def wire(value,socket):
        if isinstance(value,(int,float)): socket.default_value=value
        else: nt.links.new(value,socket)
    def op(operation,label,x,y,a,b=None):
        n=node('ShaderNodeMath',label,x,y); n.operation=operation; wire(a,n.inputs[0]);
        if b is not None: wire(b,n.inputs[1])
        return n.outputs[0]
    def driven(label,x,y,args,expression):
        n=node('ShaderNodeValue',label,x,y); driver(n.outputs[0],'default_value',args,expression); return n.outputs[0]
    def smoothstep(label,x,y,val,lo,hi):
        n=node('ShaderNodeMapRange',label,x,y); n.interpolation_type='SMOOTHSTEP'; n.clamp=True
        for v,i in [(val,0),(lo,1),(hi,2)]: wire(v,n.inputs[i])
        return n.outputs[0]
    ang=driven('Key azimuth minus Head yaw',-1200,170,[('lamp',key,'rotation_euler[2]'),('head',head,'rotation_euler[2]'),('bad',head,'["WorldFixed"]')],'lamp - head * (1-bad)')
    elev=driven('Horizontal projection / pole fallback',-930,-210,[('tilt',key,'rotation_euler[0]')],'min(1,abs(sin(tilt))/.08)')
    width=driven('Threshold half-width',-290,-400,[('w',head,'["EdgeSoftness"]')],'w')
    side=driven('Side blend half-width',-940,560,[('w',head,'["SideBlend"]')],'w')
    east=op('SINE','Signed side',-980,245,ang); west=op('MULTIPLY','Negative side blend',-720,525,side,-1.)
    flip=smoothstep('Blend painted sides',-480,440,east,west,side)
    front=op('COSINE','Front projection',-978,30,ang); away=op('SUBTRACT','1 − front',-747,50,1.,front)
    half=op('MULTIPLY','Divide by two',-565,55,away,.5); raw=op('MULTIPLY','Shadow advance',-350,55,half,elev)
    ceiling=driven('Backlight ceiling',-350,-135,[('rim',head,'["BacklightCeiling"]')],'rim'); amount=op('MINIMUM','Keep a backlit rim',-145,45,raw,ceiling)
    tex=node('ShaderNodeTexImage','Cheek order · non-color',-975,950); tex.image=field_image(); tex.interpolation='Linear'; tex.extension='EXTEND'
    uv=node('ShaderNodeUVMap','FacePlate / planar face island',-1200,925); uv.uv_map='FacePlate'; nt.links.new(uv.outputs[0],tex.inputs[0]); sep=node('ShaderNodeSeparateColor','R east • G west • B nose',-690,925); nt.links.new(tex.outputs['Color'],sep.inputs[0]); choose=node('ShaderNodeMixRGB','Choose painted field',-192,575)
    for v,i in [(flip,0),(sep.outputs[1],1),(sep.outputs[0],2)]: wire(v,choose.inputs[i])
    lo=op('SUBTRACT','Terminator − width',-35,115,amount,width); hi=op('ADD','Terminator + width',-35,-90,amount,width)
    lit=smoothstep('Soft graphic edge',172,370,choose.outputs[0],lo,hi); reserve=op('MAXIMUM','Reserved nose plane',386,490,lit,sep.outputs[2]); c=node('ShaderNodeMixRGB','Shadow → lit skin',605,480); wire(reserve,c.inputs[0]); c.inputs[1].default_value=rgba(HEX['shade']); c.inputs[2].default_value=rgba(HEX['skin'])
    emit=node('ShaderNodeEmission','Drawn palette',820,475); nt.links.new(c.outputs[0],emit.inputs[0]); out=node('ShaderNodeOutputMaterial','Face surface',1040,475); nt.links.new(emit.outputs[0],out.inputs[0]); face.data.materials[0]=m


def studio(sc,head,face):
    sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=16; sc.cycles.use_denoising=False; sc.cycles.use_adaptive_sampling=False; sc.cycles.use_animated_seed=False; sc.cycles.seed=7; sc.cycles.max_bounces=2; sc.cycles.pixel_filter_type='BLACKMAN_HARRIS'; sc.cycles.filter_width=1.05
    sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.view_settings.exposure=0; sc.view_settings.gamma=1
    sc.render.film_transparent=False; sc.render.dither_intensity=0; sc.render.resolution_percentage=100; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGB'; sc.render.image_settings.color_depth='8'
    world=bpy.data.worlds.new('Slate / studio'); sc.world=world; world.node_tree.nodes['Background'].inputs['Color'].default_value=rgba(HEX['bg']); world.node_tree.nodes['Background'].inputs['Strength'].default_value=1
    light=bpy.data.lights.new('Designated key / azimuth',type='SUN'); key=bpy.data.objects.new('Key',light); sc.collection.objects.link(key); key.location=(-1,-2,3); key.rotation_euler=(rad(53),0,rad(-46)); light.energy=2
    cam_data=bpy.data.cameras.new('Orthographic film gate'); cam_data.type='ORTHO'; cam_data.clip_start=.01; cam=bpy.data.objects.new('Film gate',cam_data); sc.collection.objects.link(cam); sc.camera=cam
    vs=[(.37*cos(2*pi*i/72),.04+.17*sin(2*pi*i/72),.0002) for i in range(72)]; obj_mesh('Studio / contact shape',vs,[tuple(range(72))],'ground')
    live_controls(head); live_face(face,head,key); return cam,key


def camera(sc,cam,size,scale,target,declination):
    sc.render.resolution_x,sc.render.resolution_y=size; cam.data.ortho_scale=scale; p=V(target); cam.location=p+V((0,-5.,declination)); cam.rotation_euler=(p-cam.location).to_track_quat('-Z','Y').to_euler()


def evidence(folder,sc,cam,key,head,thin,far,preview):
    from bpy_extras.object_utils import world_to_camera_view
    frames=folder/'frames'; frames.mkdir(exist_ok=True); shots={}
    hero=((480,480),.725,(-.012,0,1.737),.18); figure=((300,360),2.24,(.04,0,1.025),.37); close=((240,240),.558,(0,-.014,1.79),.12); sequence=((176,176),.695,(0,0,1.74),.18); small=((112,144),2.24,(.04,0,1.025),.37)
    def reg(p):
        v=world_to_camera_view(sc,cam,p); return [round(v.x*sc.render.resolution_x,2),round((1-v.y)*sc.render.resolution_y,2)]
    def feature(ob,index):
        e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); return reg(e.matrix_world @ e.data.vertices[index].co)
    def record(name):
        bpy.context.view_layer.update(); sc.render.filepath=str(frames/(name+'.png')); bpy.ops.render.render(write_still=True)
        key_deg=math.degrees(key.rotation_euler.z); head_deg=math.degrees(head.rotation_euler.z)
        points={}
        for s in ('L','R'):
            for part in ('Glint','Pupil'): points[part+'.'+s]=feature(bpy.data.objects[part+'.'+s],14*9+4)
        crest=bpy.data.objects['Crest.Lock / port']; e=crest.evaluated_get(bpy.context.evaluated_depsgraph_get()); p=(e.data.vertices[4].co+e.data.vertices[5].co)*.5; points['Crest.port']=reg(e.matrix_world@p)
        for x,label in [(-.098,'cheek.L'),(.098,'cheek.R')]: points[label]=reg(head.matrix_world@V((x,surface(x,.126),.126)))
        shots[name]={'size':[sc.render.resolution_x,sc.render.resolution_y],'frame':sc.frame_current,'head_deg':round(head_deg,3),'key_deg':round(key_deg,3),'fixed_world':head['WorldFixed'],'points_px':points,'eye_aim':head['EyeAim'],'band_slide':head['HairBandSlide'],'band_gain':head['HairBandGain'],'edge_width':head['EdgeSoftness'],'side_blend':head['SideBlend'],'mark':'far' if not far.hide_render else ('thin' if not thin.hide_render else 'off')}
    def vis(mode):
        for ob,show in [(thin,mode=='thin'),(far,mode=='far')]: ob.hide_render=not show; ob.hide_set(not show)
    def knob(name,value): head[name]=float(value); head.update_tag()
    # Save the live, packed, editable portrait before intentionally breaking anything.
    sc.frame_set(11); camera(sc,cam,*hero); vis('thin'); bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT'); head.select_set(True); bpy.context.view_layer.objects.active=head
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D': area.spaces.active.region_3d.view_perspective='CAMERA'; area.spaces.active.shading.color_type='MATERIAL'
    sc.render.filepath='//frames/portrait.png'; bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Courier.blend'),compress=True)
    # Exercise the deliverable, not a warm dependency graph. Newly installed drivers
    # on an ID's node tree can otherwise retain stale values until relations rebuild.
    bpy.ops.wm.open_mainfile(filepath=str(folder/'Courier.blend')); sc=bpy.context.scene
    cam=sc.camera; key=bpy.data.objects['Key']; head=bpy.data.objects['Head']; thin=bpy.data.objects['FaceContour']; far=bpy.data.objects['FaceContourFar']
    skin=bpy.data.objects['FaceSkin'].active_material
    tex=next(n for n in skin.node_tree.nodes if n.type=='TEX_IMAGE').image
    saved={'default_mark_visibility':{ob.name:{'render':not ob.hide_render,'viewport':not ob.hide_get()} for ob in (thin,far)},
           'controls':{k:round(head[k],4) for k in ('EdgeSoftness','SideBlend','BacklightCeiling','WorldFixed','EyeAim','HairBandSlide','HairBandGain')},
           'packed_threshold':bool(tex.packed_file),'threshold_size':list(tex.size),'threshold_space':tex.colorspace_settings.name,
           'face_drivers_valid_and_simple':all(f.driver.is_valid and f.driver.is_simple_expression for f in skin.node_tree.animation_data.drivers)}
    sc.frame_set(11); record('portrait')
    camera(sc,cam,*figure); record('figure')
    if preview: return
    camera(sc,cam,*sequence)
    for f in range(1,37): sc.frame_set(f); record(f'motion-{f:02}')
    vis('off')
    for f in (1,9,13,17,29): sc.frame_set(f); record(f'mark-off-{f:02}')
    camera(sc,cam,*small); sc.frame_set(11)
    for mark in ('thin','off','far'): vis(mark); record('small-'+mark)
    vis('thin'); cam_params=close; camera(sc,cam,*cam_params)
    action=head.animation_data.action; channel=action.layers[0].strips[0].channelbags[0].fcurves[0]; channel.mute=True
    def angles(h,k): head.rotation_euler.z=rad(h); key.rotation_euler.z=rad(k); bpy.context.view_layer.update()
    for label,h,k in [('light-left',0,-68),('front',0,0),('light-right',0,68),('head-left',-49,32),('head-center',0,32),('head-right',49,32)]: angles(h,k); record(label)
    knob('WorldFixed',1)
    for label,h in [('fixed-left',-49),('fixed-center',0),('fixed-right',49)]: angles(h,32); record(label)
    knob('WorldFixed',0); angles(0,-68)
    knob('EyeAim',1); record('aim-right'); knob('EyeAim',0)
    knob('HairBandSlide',1); record('crest-slide'); knob('HairBandSlide',0)
    knob('HairBandGain',0); record('crest-muted'); knob('HairBandGain',.86)
    for label,w in [('hard',.002),('soft',.090)]: knob('EdgeSoftness',w); record('edge-'+label)
    knob('EdgeSoftness',.028)
    # Straddle a backlight seam: a hard selector kicks the remaining lit rim sideways.
    for name,blend in [('smooth',.22),('hard',.01)]:
        knob('SideBlend',blend)
        for sign in (-1,1): angles(0,sign*177); record('seam-'+name+('-a' if sign<0 else '-b'))
    channel.mute=False
    (folder/'shots.json').write_text(json.dumps({'blender':bpy.app.version_string,'engine':'Cycles CPU','samples':sc.cycles.samples,'view':'Standard, None / exposure 0 / gamma 1','cold_scene':saved,'shots':shots},indent=2)+'\n')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output','--out',dest='output',type=Path,required=True); ap.add_argument('--export-only',action='store_true'); ap.add_argument('--preview',action='store_true',help='build the blend, portrait and full figure only')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    folder=args.output.expanduser().resolve(); folder.mkdir(parents=True,exist_ok=True)
    sc=reset(); root=empty('Courier'); make_body(root); head,face,thin,far=make_head(root); head_action(head)
    sc.frame_set(1); export(folder,root,face,thin,far)
    print('Courier handoff:',folder/'Courier.glb',flush=True)
    if not args.export_only:
        cam,key=studio(sc,head,face); evidence(folder,sc,cam,key,head,thin,far,args.preview)


if __name__=='__main__': main()
