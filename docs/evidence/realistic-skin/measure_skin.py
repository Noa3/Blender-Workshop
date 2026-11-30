"""Measure original, top-left pixel crops; verify native locks, repeats, a false control and the presentation plate.
Ordinary Python: NumPy, Pillow with lossless WebP, and the OpenEXR Python bindings (v3). No network.
"""
import argparse, copy, hashlib, json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import OpenEXR

HERE=Path(__file__).resolve().parent
REGIONS=json.loads((HERE/'regions.json').read_text())
GRID=[f'{light}-{style}' for light in ('front','rim') for style in ('off','modest','long')]
EXTRA=['front-smooth-finish','front-wide-key','front-no-bump']
Y709=np.array([.2126,.7152,.0722])

def require(condition,message):
    if not condition: raise AssertionError(message)

def rounded(x,digits=3): return np.round(x,digits).tolist()

def rgb(path):
    with Image.open(path) as im:
        require(im.size==(352,384) and im.mode=='RGB',f'{path}: wrong beauty format')
        return np.array(im)

def gloss(path):
    f=OpenEXR.File(str(path),separate_channels=True); chans=f.channels()
    return np.dstack([chans['ViewLayer.Glossy Direct.'+c].pixels for c in 'RGB'])

def crop(a,tag):
    x0,y0,x1,y1=REGIONS[tag]; return a[y0:y1,x0:x1]

def color_stats(p):
    """Display quantities only. Convert the sRGB display image to D65 L*a*b*, not to the original scene radiance."""
    p=p.astype(np.float64); avg=p.mean((0,1)); yp=p@Y709; v=p/255
    lin=np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
    M=np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.0721750],[.0193339,.1191920,.9503041]])
    xyz=(lin@M.T)/np.array([.95047,1.,1.08883]); d=6/29
    f=np.where(xyz>d**3,np.cbrt(xyz),xyz/(3*d*d)+4/29)
    L=116*f[:,:,1]-16; a=500*(f[:,:,0]-f[:,:,1]); b=200*(f[:,:,1]-f[:,:,2]); C=np.hypot(a,b)
    return {'n_pixels':int(p.shape[0]*p.shape[1]),'rgb_mean_codes':rounded(avg),'Yprime_mean_codes':round(float(yp.mean()),3),
            'Yprime_p90_minus_p10_codes':round(float(np.quantile(yp,.9)-np.quantile(yp,.1)),3),'R_minus_G_mean_codes':round(float(avg[0]-avg[1]),3),
            'red_share_of_mean_display_RGB':round(float(avg[0]/avg.sum()),5),'Lstar_mean':round(float(L.mean()),3),'astar_mean':round(float(a.mean()),3),
            'bstar_mean':round(float(b.mean()),3),'Cstar_ab_mean':round(float(C.mean()),3),'pixels_any_channel_at_255':int((p.max(axis=2)==255).sum())}

def width(passrgb,tag):
    sig=(crop(passrgb,tag).astype(np.float64)@Y709).mean(axis=0)
    sig=np.convolve(np.pad(sig,2,mode='edge'),np.array([1,2,3,2,1])/9,mode='valid')
    base=float(np.quantile(sig,.1)); k=int(sig.argmax()); peak=float(sig[k]); half=(base+peak)/2
    lo=k; hi=k
    while lo>0 and sig[lo-1]>=half: lo-=1
    while hi+1<len(sig) and sig[hi+1]>=half: hi+=1
    require(0<lo<=hi<len(sig)-1,'FWHM clipped by crop edge')
    left=lo-1+(half-sig[lo-1])/(sig[lo]-sig[lo-1]); right=hi+(half-sig[hi])/(sig[hi+1]-sig[hi]); x0=REGIONS[tag][0]
    return {'region':tag,'peak_x_px':x0+k,'lo_x_px':round(float(x0+left),3),'hi_x_px':round(float(x0+right),3),
            'width_px':round(float(right-left),3),'baseline_p10':round(base,5),'peak':round(peak,5),'half_prominence':round(half,5)}

def check_locks(meta):
    master=meta['front-modest']; key='Key | fixed-distance orbit'; K=master['lights'][key]
    for n,s in meta.items():
        require(s['native_scene']==n+'.blend' and s['blender']=='5.3.0','wrong frozen scene or Blender version')
        for k in ('blender','build_hash','frame','mesh','camera','world','render'): require(s[k]==master[k],f'{n}: changed lock {k}')
        surf=s['surface'].copy(); variable={v:surf.pop(v) for v in ('weight','scale_m','roughness_floor','bump_strength')}
        expect={'weight':0 if n.endswith('-off') else 1,'scale_m':.010 if n.endswith('-long') else .003,
                'roughness_floor':.17 if n.endswith('smooth-finish') else .31,'bump_strength':0 if n.endswith('no-bump') else .23}
        require(all(abs(variable[k]-v)<1e-6 for k,v in expect.items()),f'{n}: incorrect material stop {variable}')
        require(surf=={k:v for k,v in master['surface'].items() if k not in variable},f'{n}: graph, method or secondary material control differs')
        require(s['lights']['Fixed frontal return']==master['lights']['Fixed frontal return'],f'{n}: fill moved')
        o=s['key_orbit']; az=149 if n.startswith('rim') else -23
        require(abs(o['length_m']-.395)<1e-5 and o['elevation_deg']==21 and o['azimuth_deg_from_minus_y']==az,f'{n}: key orbit mismatch')
        li=s['lights'][key]; aperture=2 if n.endswith('wide-key') else 1
        for i,sz in [('size_x_m',.087),('size_y_m',.116)]: require(abs(li[i]-sz*aperture)<1e-5,f'{n}: key size')
        for f in ('power_W','normalize','color','shape'): require(li[f]==K[f],f'{n}: key changed {f}')
        lr=meta[('rim' if n.startswith('rim') else 'front')+'-modest']['lights'][key]
        require(li['position_m']==lr['position_m'] and li['euler_rad']==lr['euler_rad'],f'{n}: independent movement')
    R=master['render']; require((R['engine'],R['device'],R['samples'],R['seed'],R['adaptive'],R['denoise'],R['view_layer_denoise'],R['animated_seed'])==('CYCLES','CPU',96,23,False,False,False,False),'sampling lock')
    require(R['display']==['sRGB','AgX','None',0,1] and R['unit_scale']==1 and R['percent']==100 and master['mesh']['scale']==[1,1,1],'display, units or scale mismatch')
    require(master['surface']['method']=='RANDOM_WALK' and not master['surface']['thin_wall'] and master['surface']['emission']==0,'wrong transport')

def checks(frames,geometry):
    """Wide fixture-specific acceptance margins. Perturbations from one copy are not independent biological samples."""
    yy=lambda n:frames[n]['ear']['Yprime_mean_codes']; warm=lambda n:frames[n]['cheek']['R_minus_G_mean_codes']; wid=lambda n:frames[n]['glint']['width_px']
    require(yy('rim-modest')-yy('rim-off')>70,'rear thin-ear signal absent: modest must lift ear interior by >70 display codes over off')
    require(yy('rim-long')-yy('rim-modest')>20,'longer reach did not brighten thin ear under rear key')
    require(abs(yy('front-off')-yy('rim-off'))<4,'opaque interior not a stable return-light control')
    require(warm('rim-modest')-warm('rim-off')>6 and warm('rim-long')-warm('rim-modest')>12,'rear shadow cheek did not warm in both steps')
    for l in ('front','rim'):
        vals=[wid(l+'-'+s) for s in ('off','modest','long')]; require(max(vals)-min(vals)<1,'SSS moved the isolated glint by a full pixel or more')
    require(wid('front-modest')-wid('front-smooth-finish')>3,'finish-only change did not broaden key glint')
    require(wid('front-wide-key')-wid('front-modest')>5,'aperture-only change did not broaden key glint')
    require(geometry['connected_components']==1 and geometry['nonmanifold_edges']==0 and geometry['inconsistent_winding_edges']==0,'fixture boundary defective')
    require(geometry['regions']['ear']['camera_chord_mm_p10_p50_p90'][2]<6 and geometry['regions']['cheek']['camera_chord_mm_p10_p50_p90'][0]>70,'crops mix thin ear, thick cheek or background')

def digest(a): return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()

def font(size,bold=False):
    try: return ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
    except OSError: return ImageFont.load_default(size=size)

def make_plate(path,images,frames):
    # Unmarked full 1:1 source tiles. No screen grab, resampling, exposure or retouching.
    w,h=352,384; pad,gap=20,12; W=2*pad+3*w+2*gap; H=1282
    can=Image.new('RGB',(W,H),'#20262a'); dr=ImageDraw.Draw(can); white='#f2efe9'; secondary='#c0c8c8'; accent='#e9b68d'; line='#475257'
    def text(x,y,s,size=15,color=white,bold=False): dr.text((x,y),s,font=font(size,bold),fill=color,stroke_width=0)
    text(pad,13,'MATERIAL STUDY   /   01',12,accent,True); text(pad,32,'Read the ear, not the shine',30,white,True)
    text(pad,77,'Same closed head and white key. Across: transport only. Down: key azimuth only. All six panels are native pixels.',16,secondary)
    for j,(heading,sub) in enumerate([('01   Scattering off','Weight 0  /  scale inactive'),('02   Modest travel','Weight 1  /  scale 3 mm'),('03   Longer travel','Weight 1  /  scale 10 mm')]):
        x=pad+j*(w+gap); text(x,114,heading,20,white,True); text(x,141,sub,14,secondary)
    offsets={}
    for li,(l,label) in enumerate([('front','FRONT KEY   /   −23°'),('rim','REAR KEY   /   +149°')]):
        ty=174+li*451; text(pad,ty,label,15,accent,True); dr.line((240,ty+11,W-pad,ty+11),fill=line,width=1)
        for j,s in enumerate(('off','modest','long')):
            n=l+'-'+s; x=pad+j*(w+gap); y=ty+26; can.paste(Image.fromarray(images[n]),(x,y)); offsets[n]=[x,y,x+w,y+h]; m=frames[n]
            text(x, y+h+6, f"Ear Y′ {m['ear']['Yprime_mean_codes']:.1f}   ·   Cheek a* {m['cheek']['astar_mean']:.1f}   ·   Glint {m['glint']['width_px']:.1f} px",14,secondary)
    text(pad,1076,'READOUT',12,accent,True)
    text(pad,1096,'Ear = inside the outer fold, not the white outline. Cheek = the shadow just in front of the ear. Glint = forehead reflection width.',15,white)
    text(pad,1124,'Y′ is a display code; a* is red–green on the displayed image. Glint width is measured on a separate, scene-linear glossy pass.',14,secondary)
    text(pad,1164,'EXTRA CHECK  /  FRONT-LIGHT FOREHEAD CROPS, 1:1',12,accent,True); dr.line((395,1173,W-pad,1173),fill=line,width=1)
    extras={}; srcbox=(74,66,168,136)
    for j,(n,heading,setting) in enumerate([('front-smooth-finish','Smoother finish','roughness 0.17–0.23'),('front-modest','Same modest reference','roughness 0.31–0.37'),('front-wide-key','Larger source only','2× width and height')]):
        x=pad+j*(w+gap); y=1192; can.paste(Image.fromarray(images[n]).crop(srcbox),(x,y)); extras[n]=[x,y,x+94,y+70]
        text(x+105,y,heading,16,white,True); text(x+105,y+23,setting,14,secondary); text(x+105,y+44,f"Glint {frames[n]['glint']['width_px']:.1f} px",15,accent,True)
    can.save(path,'WEBP',lossless=True,method=6)
    require(path.stat().st_size<=1_000_000,'lossless comparison exceeds one megabyte')
    with Image.open(path) as p:
        for n,box in offsets.items(): require(np.array_equal(np.array(p.crop(box).convert('RGB')),images[n]),f'{n}: lossless plate packing failed')
        for n,box in extras.items(): require(np.array_equal(np.array(p.crop(box).convert('RGB')),images[n][66:136,74:168]),f'{n}: glint crop packing failed')
    return {'file':path.name,'dimensions_px':[W,H],'bytes':path.stat().st_size,'codec':'lossless WebP','unannotated_original_tile_boxes_xyxy':offsets,'six_decoded_tiles_identical_to_originals':True,'extra_forehead_source_xyxy':srcbox,'extra_forehead_plate_tiles_xyxy':extras}

def summarize(run,output,challenge=False):
    raw=run/'raw'; rep=run/'repeat'; geo=json.loads((run/'geometry.json').read_text()); names=GRID+EXTRA
    meta={n:json.loads((raw/(n+'.json')).read_text()) for n in names}; check_locks(meta)
    images={n:rgb(raw/(n+'.png')) for n in names}; passes={n:gloss(raw/(n+'.exr')) for n in names}
    if challenge: images['rim-modest']=rgb(raw/'rim-off.png')
    frames={}
    for n in names:
        a=images[n]; tag=('rim' if n.startswith('rim') else 'front')+'_glint_profile'; s=meta[n]['surface']; k=meta[n]['lights']['Key | fixed-distance orbit']; o=meta[n]['key_orbit']
        frames[n]={'stop':{'weight':s['weight'],'scale_mm':s['scale_m']*1000,'nominal_RGB_radius_mm':rounded(np.array(s['rgb_radius'])*s['scale_m']*1000,4),
            'azimuth_deg':o['azimuth_deg_from_minus_y'],'roughness_floor':s['roughness_floor'],'bump_strength':s['bump_strength'],'key_size_mm':rounded(np.array([k['size_x_m'],k['size_y_m']])*1000,3)},
            **{r:color_stats(crop(a,r)) for r in ('ear','cheek','forehead')},'glint':width(passes[n],tag),'RGB8_pixels_sha256':digest(a),'gloss_pass_RGB16F_pixels_sha256':digest(passes[n])}
        require(np.all(crop(a,'background')==crop(images['front-off'],'background')),'camera/background registration changed')
    checks(frames,geo)
    if challenge: raise AssertionError('wrong-file challenge unexpectedly passed')
    for n in GRID:
        p=rgb(rep/(n+'.png')); q=gloss(rep/(n+'.exr')); repeat_meta=json.loads((rep/(n+'.json')).read_text()); require(meta[n]==repeat_meta,'cold control state differs')
        frames[n]['cold_repeat']={'max_abs_RGB8_codes':int(abs(images[n].astype(int)-p.astype(int)).max()),'identical_gloss_pass_pixels':np.array_equal(passes[n],q)}
        require(frames[n]['cold_repeat']=={'max_abs_RGB8_codes':0,'identical_gloss_pass_pixels':True},f'{n}: rerender mismatch')
    false=copy.deepcopy(frames); false['rim-modest']['ear']=false['rim-off']['ear']; why=None
    try: checks(false,geo)
    except AssertionError as e: why=str(e)
    require(why and 'rear thin-ear signal absent' in why,'false control was not rejected for its missing ear signal')
    m=meta['front-modest']; diff={}
    for k in EXTRA:
        a=crop(images['front-modest'].astype(float),'forehead')@Y709; b=crop(images[k].astype(float),'forehead')@Y709
        diff[k]={'forehead_mean_absolute_display_Yprime_difference':round(float(abs(a-b).mean()),3),'glint_width_change_px':round(frames[k]['glint']['width_px']-frames['front-modest']['glint']['width_px'],3)}
    masterlock={k:m[k] for k in ('blender','build_hash','mesh','surface','camera','lights','key_orbit','world','render')}
    methods={'coordinates':'rectangles [left,top,right,bottom); original 352 × 384 RGB8 PNG, unscaled, top-left origin. Each anatomical rectangle is the same in all cells.',
      'color':'Yprime = .2126R+.7152G+.0722B on saved AgX/sRGB byte codes (not scene luminance). R−G and mean per-pixel CIE L*a*b* D65 from decoded display RGB are color proxies. +a* is redward, C*ab=hypot(a*,b*). No radiant transmittance, measured tissue coefficient or statistical confidence inferred.',
      'tightness':'From the original 16-bit-float Cycles Glossy Direct EXR, form linear .2126R+.7152G+.0722B; average rows in the room-appropriate forehead band. Smooth columns [1,2,3,2,1]/9, baseline p10; contiguous main peak width at half its height above that baseline, interpolated in pixels. This pass (not a beauty threshold) isolates specular shape; do not interpret its raw amplitude as final beauty radiance. Each lighting row uses its own registered band because the key reflection moves.',
      'negative':'Replace only rim-modest beauty with rim-off, leave the reopened state and glossy pass alone; measured rear thin-ear acceptance must fail before the repeat/hash gate.',
      'controls':'Off→modest: Weight only. Modest→long: Scale only at fixed RGB Radius. Front↔rim: same white key orbits its fixed pivot. Extra controls each differ only from front-modest.'}
    output.mkdir(parents=True,exist_ok=True); plate=output/'skin-light-grid.webp'; target=output/'measurements.json'; require(not plate.exists() and not target.exists(),'use a fresh output directory')
    plateinfo=make_plate(plate,images,frames)
    obj={'status':'assessed: real cold-open delivery renders; quantified at 352×384 before plate assembly','analysis_version':1,'input_locations':'relative to --run: raw/{stop}.png, raw/{stop}.exr, raw/{stop}.json, scenes/{stop}.blend; repeat/ for independent cold runs','methods':methods,'crop_rects_xyxy':REGIONS,'native_locks_from_front_modest':masterlock,'geometry':geo,'frames':frames,'extra_controls_vs_front_modest':diff,'negative_control_rejection':why,'plate':plateinfo}
    target.write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
    print('PASS: 6 grid cells, 3 independent control stills, 6 pixel-identical cold repeats; topology, material/light locks, color, ear and glint acceptance, wrong-file check and lossless grid.'); print('plate',plateinfo['bytes'],'bytes;',target)
    for n,p in frames.items(): print(n, 'ear Y′',p['ear']['Yprime_mean_codes'],'ear R-G',p['ear']['R_minus_G_mean_codes'],'cheek a*',p['cheek']['astar_mean'],'cheek C*',p['cheek']['Cstar_ab_mean'],'glint px',p['glint']['width_px'])
    print('extra',diff)
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--run',required=True,type=Path); p.add_argument('--out',type=Path); p.add_argument('--challenge',action='store_true'); a=p.parse_args();
    if not a.challenge and a.out is None: p.error('set --out to a new directory or use --challenge')
    summarize(a.run,a.out,a.challenge)
