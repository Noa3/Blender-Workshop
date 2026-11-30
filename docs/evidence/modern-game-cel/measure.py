"""Measure the rendered delivery PNGs using co-rendered, float32 EXR coverage/UV/lit AOVs.
Input order: Blender PNG top row first, OIIO EXR top row first. Never select shadows by their RGB.
The PNG grid is an unscaled 1:1 contact sheet, so the numbers refer to the visible delivery.
"""
import argparse
import colorsys
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import OpenImageIO as oiio
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FRAMES = ROOT/'work'/'frames'
EVID = ROOT/'evidence'
YAWS = (-28,0,28)
SIZE = (160,168)


def labs(image):
    """8-bit display sRGB -> linear sRGB -> XYZ (D65) -> CIELAB (same 2° white)."""
    s = image.astype(np.float64)/255
    rgb = np.where(s <= .04045, s/12.92, ((s+.055)/1.055)**2.4)
    xyz = rgb @ np.array([[.4124564,.3575761,.1804375],
                          [.2126729,.7151522,.0721750],
                          [.0193339,.1191920,.9503041]]).T
    t = xyz / np.array([.95047,1.,1.08883])
    d = 6/29
    f = np.where(t>d**3, np.cbrt(t), t/(3*d*d) + 4/29)
    X,Y,Z = np.moveaxis(f,-1,0)
    return np.stack([116*Y-16,500*(X-Y),200*(Y-Z)],axis=-1)


def aovs(path):
    f = oiio.ImageInput.open(str(path)); assert f, path
    channels = {}
    try:
        sub = 0
        while f.seek_subimage(sub,0):
            s = f.spec()
            assert (s.width,s.height)==SIZE
            names = list(s.channelnames)
            if 'ViewLayer.FaceUVLit.R' in names or 'ViewLayer.FaceCoverage.X' in names:
                part = f.read_image(sub,0,0,len(names))
                channels.update(zip(names, np.moveaxis(part,-1,0)))
            sub += 1
    finally:
        f.close()
    return np.stack([channels['ViewLayer.FaceUVLit.'+x] for x in 'RGB'] + [channels['ViewLayer.FaceCoverage.X']],axis=-1)


def load(yaw,look):
    tag = f'{yaw:+03d}_{look}'
    rec = json.loads((FRAMES/(tag+'.json')).read_text())
    image = FRAMES/(tag+'.png')
    assert hashlib.sha256(image.read_bytes()).hexdigest() == rec['camera_rgb_sha256']
    with Image.open(image) as im:
        assert im.size == SIZE and im.mode == 'RGB'
        pixels = np.array(im)
    return rec, pixels, aovs(FRAMES/(tag+'.exr'))


def rgb_mean(data):
    return np.round(np.mean(data,axis=0),4).tolist()


def summary(px):
    lab = labs(px)
    cab = np.hypot(lab[:,1],lab[:,2])
    return dict(mean_rgb8=rgb_mean(px),mean_Lstar=round(float(lab[:,0].mean()),5),
                mean_Cab=round(float(cab.mean()),5),mean_astar=round(float(lab[:,1].mean()),5),
                mean_bstar=round(float(lab[:,2].mean()),5)), lab[:,0], cab


def require_effect(n, dC, dL):
    if n < 24: raise ValueError('Fewer than 24 visible shadow pixels')
    if dC <= 20: raise ValueError('Shadow chroma gain must exceed 20 C*ab for this fixture')
    if abs(dL) >= 1: raise ValueError('Shadow also changed lightness (|mean delta L*| >= 1)')


def measure_pair(a,b):
    ra,pa,ma=a; rb,pb,mb=b
    assert ra['setup']==rb['setup'] and ra['yaw_deg']==rb['yaw_deg']
    assert ra['local_key_azimuth_deg']==rb['local_key_azimuth_deg']
    md=float(np.max(np.abs(ma-mb)))
    assert md==0., 'Tint moved the input mask, coverage, or UV'
    u,v,lit,cover=np.moveaxis(ma,-1,0)
    face=cover>=.99999
    shadow=face&(lit<=.01)
    deep_by_region={
        'cheek':shadow&(u>.08)&(u<.92)&(np.abs(u-.5)>=.08)&(v>=.24)&(v<.43),
        'jaw':shadow&(u>.14)&(u<.86)&(v>=.065)&(v<.20),
        'temple':shadow&(u>.08)&(u<.92)&(v>=.60)&(v<.73),
    }
    # No fixed screen rectangles: apply the same face-island bounds to each head pose.
    regions={}
    for name,which in deep_by_region.items():
        n=int(which.sum()); assert n>0, name
        a_stats,la,ca=summary(pa[which]); b_stats,lb,cb=summary(pb[which])
        dc=cb-ca; dl=lb-la
        require_effect(n, float(dc.mean()), float(dl.mean()))
        regions[name]=dict(n=n,neutral=a_stats,shifted=b_stats,mean_delta_Cab=round(float(dc.mean()),5),
                           median_delta_Cab=round(float(np.median(dc)),5),mean_delta_Lstar=round(float(dl.mean()),5))
    d8=np.abs(pa.astype(np.int16)-pb.astype(np.int16))
    controls={}
    for name,mask in {'non_face':cover<=1e-8,'lit_face':face&(lit>=1-1e-6)}.items():
        n=int(mask.sum()); assert n>=64, name
        mx=int(d8[mask].max()); assert mx<=1,(name,mx)
        controls[name]=dict(n=n,max_abs_rgb8=mx,changed_pixels=int((d8[mask].max(axis=1)>0).sum()))
    sig=hashlib.sha256(json.dumps({k:ra['setup'][k] for k in ('key','camera')},sort_keys=True).encode()).hexdigest()
    return dict(yaw_deg=int(ra['yaw_deg']),local_key_azimuth_deg=ra['local_key_azimuth_deg'],camera_key_signature=sig,
                aov_max_abs_delta=md,full_face_pixels=int(face.sum()),deep_shadow_pixels=int(shadow.sum()),shadow=regions,
                controls=controls,png_sha256={r['look']:r['camera_rgb_sha256'] for r in (ra,rb)})


def hsv_entry(hx):
    s=np.array(list(bytes.fromhex(hx.strip('#'))),dtype=np.uint8)
    h,sat,val=colorsys.rgb_to_hsv(*(x/255. for x in s))
    return dict(rgb8=s.tolist(),display_hsv_deg=round(h*360,3) if sat>0 else None,
                display_hsv_saturation=round(sat,5),display_hsv_value=round(val,5))


def font(size, bold=False):
    path=Path('/usr/share/fonts/TTF')/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
    try:
        return ImageFont.truetype(str(path), size=size)
    except OSError:
        return ImageFont.load_default(size=size)


def grid(cases):
    im=Image.new('RGB',(512,492),'#17202C')
    d=ImageDraw.Draw(im)
    white,light,muted='#F5F2E9','#DFE4EA','#AFBCC8'
    d.text((12,9),'One face mask, two shadow tones',font=font(20,True),fill=white)
    d.text((12,36),'Bellwater courier  /  Fixed camera and key  /  Head yaw by column',font=font(12),fill=light)
    xs=(12,176,340)
    for x,yaw in zip(xs,YAWS):
        d.line((x,57,x+159,57),fill='#3E4C5A')
        d.text((x+80,61),f'{yaw:+d}°' if yaw else '0°',anchor='mt',fill=white,font=font(13,True))
    for look,head,shade,y in [('neutral','A    NEUTRAL SHADOW   /   #979797','#979797',80),
                              ('shifted','B    ROSE SHADOW   /   #CC8293','#CC8293',277)]:
        d.rectangle((12,y+2,24,y+12),fill=shade)
        d.text((32,y),head,font=font(12,True),fill=white)
        for x,yaw in zip(xs,YAWS):
            native=Image.fromarray(cases[(yaw,look)][1]); assert native.size==SIZE
            im.paste(native,(x,y+18))
    d.rectangle((12,474,24,484),fill='#FFCCA7')
    d.text((32,471),'Lit #FFCCA7   ·   160 × 168 px per view   ·   Cycles CPU, 8 samples',font=font(12),fill=muted)
    out=EVID/'comparison.png'
    im.save(out,optimize=True)
    with Image.open(out) as saved:
        for look,top in [('neutral',98),('shifted',295)]:
            for x,yaw in zip(xs,YAWS):
                crop=np.asarray(saved.crop((x,top,x+SIZE[0],top+SIZE[1])))
                assert np.array_equal(crop,cases[(yaw,look)][1]), 'Grid changed the native delivery pixels'
    return dict(grid_size_px=list(im.size),file='comparison.png',file_bytes=out.stat().st_size,
                grid_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),native_tile_size_px=list(SIZE),
                native_top_left_xy={'x_by_yaw':list(xs),'y_neutral':98,'y_shifted':295},resampling='none; cropped grid tiles must equal the corresponding camera RGB arrays')


def main(red):
    # Known D65 neutral and saturated sRGB primary; detect gamma/white-point mistakes early.
    assert np.allclose(labs(np.array([[255,0,0]]))[0],[53.2408,80.0925,67.2032],atol=.002)
    assert np.hypot(*labs(np.array([[151,151,151]]))[0,1:])<.001
    cases={(y,k):load(y,k) for y in YAWS for k in ('neutral','shifted')}
    setup=cases[(0,'neutral')][0]['setup']
    assert all(x[0]['setup']==setup for x in cases.values())
    if red:
        # Exercise the identical data path with the actual neutral render in both slots.
        measure_pair(cases[(0,'neutral')],cases[(0,'neutral')]); raise RuntimeError('no-op unexpectedly passed')
    pairs=[measure_pair(cases[(y,'neutral')],cases[(y,'shifted')]) for y in YAWS]
    try:
        measure_pair(cases[(0,'neutral')],cases[(0,'neutral')])
    except ValueError as e:
        assert 'chroma' in str(e)
        negative=dict(rejected=True,reason=str(e),input='yaw 0 native neutral PNG/AOV used for both A and B',command='/usr/bin/python3 -B evidence/measure.py --no-op')
    else:
        raise AssertionError('No-op passed')
    palette={k:hsv_entry(h) for k,h in setup['palette_srgb_hex'].items()}
    delta_h=(palette['shifted']['display_hsv_deg']-palette['lit']['display_hsv_deg']+180)%360-180
    data=dict(provenance='reproduced: /usr/bin/python3 -B evidence/run.py --blend ../courier/Courier.blend',
              source_blend_sha256=(lambda p: p.read_text().strip() if p.exists() else
                                   'archived run predating work/source-sha256.txt')(
                                       Path(__file__).resolve().parents[1]/'work'/'source-sha256.txt'),
              setup=setup, method={'input':'8-bit RGB Standard sRGB camera PNGs (not the scene-linear EXR beauty); same pixel indices in each pair',
              'color':'decode standard sRGB -> linear sRGB -> XYZ D65 (2-degree white) -> CIELAB D65; Cab = hypot(a*,b*); paired arithmetic mean of C_shifted - C_neutral and L_shifted - L_neutral',
              'selection':'Co-rendered float UV/decision and coverage outputs. Require coverage >=0.99999 AND final lit <=0.01 for deep shadow; exclude black non-face, visible drawn strokes/eyes and coverage/feather boundaries. Summaries are visible surface pixels, not triangle area or cast shadows.',
              'uv_regions':{'cheek':'0.08<U<0.92, abs(U-0.5)>=0.08, 0.24<=V<0.43 (under-eye cheek planes, exclude nose centre)',
                            'jaw':'0.14<U<0.86, 0.065<=V<0.20 (lower face/chin)',
                            'temple':'0.08<U<0.92, 0.60<=V<0.73 (exposed upper face under fringe)'},
              'controls':'strictly lit = coverage>=0.99999 and lit>=0.999999; non-face = coverage<=1e-8; RGB8 channel differences, includes visible non-face parts and backdrop',
              'gates':'test-specific: >=24 selected pixels per shadow region, mean delta C*ab>20, |mean delta L*|<1, AOV delta=0; controls >=64 pixels, max absolute RGB8 change<=1',
              'portability':'One original skin endpoint in an authored emission mix. No change to other materials; no GI, fog, rim, outline, or runtime parity experiment.'},
              palette_display_hsv=palette,lit_to_shifted_hue_shortest_deg=round(delta_h,3),
              pairs=pairs,negative_control=negative,delivery=grid(cases),
              commands=json.loads((ROOT/'work'/'commands.json').read_text()))
    (EVID/'measurements.json').write_text(json.dumps(data,indent=2)+'\n')
    for p in pairs:
        print(p['yaw_deg'],{k:(v['n'],v['mean_delta_Cab'],v['mean_delta_Lstar']) for k,v in p['shadow'].items()},p['controls'])
    print('GRID:',data['delivery']);print('NEGATIVE:',negative)


if __name__ == '__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--no-op',action='store_true',help='Run the deliberately failing chroma control, without overwriting any output')
    main(ap.parse_args().no_op)
