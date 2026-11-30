"""Measure actual Cycles PNGs; build the 1:1 comparison sheet. Python 3 stdlib only.
Usage: python3 evidence/measure.py evidence
"""
from collections import Counter
import hashlib
import json
import struct
import sys
from pathlib import Path
import zlib

OUT = Path(sys.argv[1]).resolve()
MODES = ('smooth', 'panel')
ANGLES = (-12, 0, 12)


def read_png(path):
    data = path.read_bytes()
    assert data[:8] == b'\x89PNG\r\n\x1a\n'
    k = 8; packed = []
    while k < len(data):
        length, name = struct.unpack_from('>I4s', data, k); k += 8
        chunk = data[k:k+length]; crc, = struct.unpack_from('>I', data, k+length); k += length+4
        assert crc == zlib.crc32(name+chunk) & 0xffffffff
        if name == b'IHDR':
            w,h,depth,col,c,f,inter = struct.unpack('>2I5B',chunk); assert (depth,col,c,f,inter)==(8,2,0,0,0)
        if name == b'IDAT': packed.append(chunk)
        if name == b'IEND': break
    bits = zlib.decompress(b''.join(packed)); step = w*3; rows = []; prior=bytes(step)
    assert len(bits) == h*(step+1)
    for y in range(h):
        k=y*(step+1); method=bits[k]; row=bytearray(bits[k+1:k+step+1]); assert 0<=method<=4
        for i in range(step):
            a=row[i-3] if i>=3 else 0; b=prior[i]; c=prior[i-3] if i>=3 else 0
            if method==1: predictor=a
            elif method==2: predictor=b
            elif method==3: predictor=(a+b)//2
            elif method==4:
                guess=a+b-c; da,db,dc=abs(guess-a),abs(guess-b),abs(guess-c)
                predictor=a if da<=db and da<=dc else b if db<=dc else c
            else: predictor=0
            row[i]=(row[i]+predictor)&255
        rows.append(row); prior=row
    return w,h,b''.join(rows)


def save_png(path,w,h,rgb):
    def chunk(t,b): return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
    payload=b''.join(b'\0'+rgb[i:i+w*3] for i in range(0,w*h*3,w*3))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(payload,9))+chunk(b'IEND',b''))


def jsonread(name): return json.loads((OUT/name).read_text())

def stem(v,a,mode): return f'{v}_{a:+03d}_{mode}'

def load(v,a,m):
    w,h,r=read_png(OUT/(stem(v,a,m)+'.png')); assert (w,h)==(W,H)
    return r


def pixels(b): return zip(b[::3],b[1::3],b[2::3],strict=True)

def linear(i):
    v=i/255; return v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4


def classify(rgb):
    levels=(0,96,160,238); ll=[linear(i) for i in levels]
    ids=[min(range(4),key=lambda j:abs(linear(i)-ll[j])) for i in range(256)]
    assert rgb[::3]==rgb[1::3]==rgb[2::3]
    return bytes(ids[v] for v in rgb[::3])


reg=jsonread('registration.json'); W,H=(reg['width'],reg['height']); x0,y0,x1,y1=reg['box_xyxy_half_open_top_left']; w,h=x1-x0,y1-y0
n=w*h; raw=(OUT/'correspondence.i32le').read_bytes(); assert hashlib.sha256(raw).hexdigest()==reg['frame_chart_sha256']
registered=list(struct.iter_unpack('<iii',raw)); assert len(registered)==n
fixed=[(y*W+x,)*3 for y in range(y0,y1) for x in range(x0,x1)]
assert all(t[1] in (-1,f[1]) for t,f in zip(registered,fixed,strict=True))
meta=[jsonread(stem(v,a,m)+'.json') for v in MODES for a in ANGLES for m in ('beauty','ids')]
controlled=('engine','device','blender','build_hash','samples','adaptive','denoise','seed','raster','camera_xyz','camera_euler','ortho_scale',
            'view_transform','dither','pixel_filter','key_world_unit','stops','head_geometry_sha256','head_faces','head_vertices','head_loops',
            'geometric_ink_carrier_custom_normals','evaluated_head_hull_faces','head_hull_outward_thickness_bu')
for k in controlled: assert all(m[k]==meta[0][k] for m in meta), k
assert all((m['variant']=='panel')==m['head_custom_normals'] for m in meta)
assert all(m['hulls_visible']==(m['mode']=='beauty') for m in meta)
assert all(m['engine']=='CYCLES' and m['device']=='CPU' and not m['denoise'] and not m['adaptive'] for m in meta)
ID={(v,a):classify(load(v,a,'ids')) for v in MODES for a in ANGLES}
BEAUTY={(v,a):load(v,a,'beauty') for v in MODES for a in ANGLES}
bins=[-W-1,-W,-W+1,-1,0,1,W-1,W,W+1]


def compare(chart):
    labels={(v,a):[-1 if row[j]<0 else ID[v,a][row[j]] for row in chart] for v in MODES for j,a in enumerate(ANGLES)}
    visible={i for i,row in enumerate(chart) if all(p>=0 and all(ID[v,a][p+d]!=0 for d in bins) for j,(p,a) in enumerate(zip(row,ANGLES)) for v in MODES)}
    eligible={i for i in visible if i%w<w-1 and i//w<h-1 and i+1 in visible and i+w in visible}
    assert eligible
    def near(i):
        yy,xx=divmod(i,w)
        return {y*w+x for y in range(max(0,yy-1),min(h,yy+2)) for x in range(max(0,xx-1),min(w,xx+2))}
    result={}
    for v in MODES:
        edges={a:{i for i in eligible if (labels[v,a][i]!=labels[v,a][i+1] or labels[v,a][i]!=labels[v,a][i+w])} for a in ANGLES}
        pairs=[]
        for a,b in zip(ANGLES,ANGLES[1:]):
            p,q=edges[a],edges[b]; x=len(p^q); assert len(p)>0 and len(q)>0
            pairs.append({'from_to_yaw_deg':[a,b],'boundary_before_px':len(p),'boundary_after_px':len(q),'lost_px':len(p-q),'gained_px':len(q-p),
                          'boundary_xor_px':x,'xor_pct_of_eligible':round(100*x/len(eligible),3),
                          'lost_beyond_1px':sum(not (near(i)&q) for i in p),'gained_beyond_1px':sum(not (near(i)&p) for i in q),
                          'band_label_changes_px':sum(labels[v,a][i]!=labels[v,b][i] for i in eligible)})
        result[v]=pairs
    return {'raster_sites_in_rect':n,'common_skin_after_1px_guard':len(visible),'eligible_right_down_sites':len(eligible),'adjacent':result},eligible


screen,_=compare(fixed); tracked,elig=compare(registered)
# Independent control: only switch off the hulls. Count exact paper pixels replaced by exact ink.
hull=BEAUTY['panel',0]; no_hull=load('panel',0,'no-hull'); ink=tuple(bytes.fromhex(meta[0]['ink_srgb8_hex'])); bg=tuple(bytes.fromhex(meta[0]['bg_srgb8_hex']))
changes=list(zip(pixels(no_hull),pixels(hull),strict=True))
raw_ink=sum(a==bg and b==ink for a,b in changes)
constant=set()
for i in elig:
    p=registered[i][1]
    if all(ID['panel',0][p+d]==ID['panel',0][p] for d in bins): constant.add(p)
changed_interior=sum(changes[p][0]!=changes[p][1] for p in constant)
assert raw_ink>0 and len(constant)>150


def plateaus(rgb):
    gr=rgb[::3]; record=Counter(gr[y*W+x] for y in range(1,H-1) for x in range(1,W-1) if all(gr[y*W+x+d]==gr[y*W+x] for d in bins))
    return dict(sorted(record.items()))


p3=plateaus(load('panel',0,'ids')); p2=plateaus(load('panel',0,'two-ids'))
assert set(p3)=={0,96,160,238} and set(p2)=={0,96,238}, (p2,p3)
band_coverage={v:[dict(sorted(Counter(ID[v,a]).items())) for a in ANGLES] for v in MODES}
assert all(set(c)=={0,1,2,3} for vv in band_coverage.values() for c in vv)
# A/B shoulders beneath the neck and exterior paper are controls for unintended material/camera changes.
control_xyxy=[0,150,W,H]; start=3*150*W
shoulder_diffs={str(a):sum(a0!=b0 for a0,b0 in zip(pixels(BEAUTY['smooth',a][start:]),pixels(BEAUTY['panel',a][start:]),strict=True)) for a in ANGLES}
assert not any(shoulder_diffs.values())
# The initial authored jaw was an honest failed comparison. Check the same surface landmark
# (outside the primary cheek ROI) before/after retipping two central rows, with the original ramp.
jaw_points=reg['central_jaw_projected_top_left_xy_in_angle_order']; jaw={}
for v in ('untuned','panel'):
    rows=[]
    for a,(x,y) in zip(ANGLES,jaw_points,strict=True):
        m=jsonread(stem(v,a,'ids')+'.json'); assert all(m[k]==meta[0][k] for k in controlled)
        assert m['head_custom_normals']
        rgb=load(v,a,'ids'); p=y*W+x; sample=[rgb[(p+d)*3] for d in bins]
        assert len(set(sample))==1 and sample[0] in (96,160,238)
        rows.append(sample[0])
    jaw[v]=rows
assert jaw['untuned'][-1]!=jaw['untuned'][1] and len(set(jaw['panel']))==1
checks={'retipped_jaw_control':{'landmark_local_xyz':reg['central_jaw_landmark_object_local_xyz'], 'raster_xy_in_angle_order':jaw_points,
             'uniform_3x3_gray_srgb8_at_landmark':jaw,'attribution':'Only two central jaw-row normal elevations changed from untuned to panel; ramp, world direction, cage and camera did not.'},
        'unchanged_between_rows':{k:meta[0][k] for k in controlled},'A_B_shoulder_control_xyxy':control_xyxy,'A_B_shoulder_pixel_differences':shoulder_diffs,
        'hull_off_control':{'hulls_switched_off':'all geometric ink carriers; eyelid, mouth and costume marks remain',
          'pure_paper_without_to_pure_ink_with_px_full_raster':raw_ink,'any_rgb_change_px_full_raster':sum(a!=b for a,b in changes),
          'central_visible_cheek_constant_id_3x3_px':len(constant),'central_visible_cheek_rgb_changes_px':changed_interior},
        'neutral_center_id_plateaus':{'method':'Count centers of constant 3x3 equal gray PNG texels. Black = non-skin. No antialiased edge is treated as a third swatch.',
                                     'three_stop':p3,'two_stop':p2},'full_frame_nearest_id_histograms_in_angle_order':band_coverage}

# Small original bitmap lettering; tile pixels below are copied without scaling, overlays or compression loss.
FONT={
 'A':'0e11111f111111','B':'1e11111e11111e','C':'0f10101010100f','D':'1e11111111111e','E':'1f10101e10101f',
 'F':'1f10101e101010','G':'0f10101311110f','H':'1111111f111111','I':'0e04040404040e','J':'0101010111110e',
 'K':'11121418141211','L':'1010101010101f','M':'111b1515111111','N':'11191515131111','O':'0e11111111110e',
 'P':'1e11111e101010','Q':'0e11111115120d','R':'1e11111e141211','S':'0f10100e01011e','T':'1f040404040404',
 'U':'1111111111110e','V':'11111111110a04','W':'1111111515150a','X':'11110a040a1111','Y':'11110a04040404',
 'Z':'1f01020408101f','0':'0e11131519110e','1':'040c040404040e','2':'0e11010204081f','3':'1e01010601011e',
 '4':'02060a121f0202','5':'1f10101e01011e','6':'0710101e11110e','7':'1f010204080808','8':'0e11110e11110e',
 '9':'0e11110f01011e','-':'0000001f000000','+':'0004041f040400','.':'00000000000c0c','/':'01010204081010',
 ':':'000c0c000c0c00',' ':'00000000000000','|':'04040404040404'}
GW,GH=512,486
paper=bytes.fromhex('f1eadb'); dark=bytes.fromhex('243b45'); accent=bytes.fromhex('a8493e'); faded=bytes.fromhex('55716f'); blank=bytearray(paper*(GW*GH))

def rect(x,y,sx,sy,col):
    for j in range(y,y+sy): blank[3*(GW*j+x):3*(GW*j+x+sx)]=col*sx

def text(x,y,word,col,scale=1):
    for c in word:
        rows=bytes.fromhex(FONT[c]); assert len(rows)==7
        for j,b in enumerate(rows):
            for i in range(5):
                if b & (16>>i): rect(x+i*scale,y+j*scale,scale,scale,col)
        x+=6*scale

rect(0,0,GW,26,dark); text(10,6,'DAYMARK / CHEEK TURN',paper,2); text(370,10,'CYCLES CPU  /  5.3',bytes.fromhex('c0d6cc'))
tile_coords={}; xl=(10,176,342)
for row,v in enumerate(MODES):
    ly=(34,253)[row]; top=ly+12
    label=('A / SMOOTH NORMALS','B / PANEL NORMALS')[row]; text(10,ly,label,accent)
    for col,a in enumerate(ANGLES):
        x=xl[col]; text(x+W-35,ly,('-12','0','+12')[col],dark)
        tile_coords[v,a]=(x,top); r=BEAUTY[v,a]
        for j in range(H): blank[3*(GW*(j+top)+x):3*(GW*(j+top)+x+W)]=r[3*j*W:3*(j+1)*W]
rect(10,470,492,1,faded); text(10,476,'HEAD YAW IN DEGREES  /  FIXED WORLD KEY  /  ORIGINAL PROXY',dark)
image=OUT/'comparison.png'; save_png(image,GW,GH,blank); gw,gh,actual=read_png(image)
assert (gw,gh)==(GW,GH) and image.stat().st_size<=1000000 and max(gw,gh)<=512
for (v,a),(x,y) in tile_coords.items():
    tile=b''.join(actual[3*(j*GW+x):3*(j*GW+x+W)] for j in range(y,y+H)); assert tile==BEAUTY[v,a]

res={'provenance':'reproduced: sh evidence/render_all.sh && python3 evidence/measure.py evidence (from study root)',
     'yaw_deg_in_order':ANGLES,'roi_xyxy_half_open_top_left':[x0,y0,x1,y1],'screen_space':screen,'head_registered':tracked,
     'method':{'source':'Paired Cycles material-ID renders reuse the shading-normal dot and constant stops; only colors switch to gray. Other visible materials and world are black; ink hulls are off.',
               'labels':'Convert PNG gray to linear; nearest of sRGB8 0/96/160/238 (background, shadow, middle, light). Exclude a site if any pixel in its 3x3 footprint is classified non-skin in any of the six ID rasters.',
               'eligibility':'Require center, right and down neighbors on the common visible chart; no comparisons against holes or rectangle edges.',
               'edge':'An eligible site is an edge if its band differs from its right or lower neighbor. XOR is the size of the symmetric difference of adjacent binary edge sets (lost plus gained); not all changed fill pixels.',
               'frames':'Fixed screen uses identical pixel coordinates; head-registered uses neutral cheek-cage ray intersections, rotated per pose, self-visibility tested, nearest-pixel sampled. Quantization/AA are not removed.',
               'limits':'Sparse adjacent poses, not consecutive frames of a rendered clip. Raw boundary XOR penalizes even one-pixel shifts. Tracked face and screen have different common sets; compare variants within each chart.'},
     'checks':checks,'comparison':{'path':image.name,'raster':[GW,GH],'bytes':image.stat().st_size,'tiles_match_input_pixels':True,
                                  'sha256':hashlib.sha256(image.read_bytes()).hexdigest()}}
(OUT/'measurements.json').write_text(json.dumps(res,indent=2)+'\n')
print(json.dumps({'screen':screen,'tracked':tracked,'hull':checks['hull_off_control'],'plateaus':checks['neutral_center_id_plateaus'],'comparison':res['comparison']},indent=2))
