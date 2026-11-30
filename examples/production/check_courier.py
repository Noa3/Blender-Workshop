"""Offline acceptance for the Courier export and rendered evidence (ordinary Python)."""
import argparse
import json
import math
import struct
from pathlib import Path


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def read_glb(path):
    require(path.is_file(), f"Missing shared character export: {path}")
    raw = path.read_bytes()
    magic, version, size, length, tag = struct.unpack_from('<4sIIII', raw)
    require((magic, version, size, tag) == (b'glTF', 2, len(raw), 0x4e4f534a), 'Invalid GLB header')
    return json.loads(raw[20:20 + length]), raw[28 + length:]


def glb_contract(folder):
    doc, binary = read_glb(folder / 'Courier.glb')
    nodes = doc['nodes']; by_name = {n.get('name'): i for i, n in enumerate(nodes)}
    names = ('Courier', 'Head', 'FaceContour', 'FaceContourFar')
    require(all(n in by_name for n in names), f'Missing named pivot or contour: {by_name.keys()}')
    root, head, thin, far = [by_name[n] for n in names]
    require(head in nodes[root].get('children', []), 'Head must turn at its own pivot under grounded Courier')
    require(all(i in nodes[head].get('children', []) for i in (thin, far)), 'Both named marks must belong directly to Head')
    require(set(doc['scenes'][doc['scene']]['nodes']) == {root}, 'Export must contain only the character')
    require(all('mesh' in nodes[i] for i in (thin, far)), 'Contours must be geometry, not placeholder pivots')
    require(nodes[thin]['mesh'] != nodes[far]['mesh'], 'Two line weights need distinct meshes')
    def acc(i):
        a = doc['accessors'][i]; view = doc['bufferViews'][a['bufferView']]
        n = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]; fmt = '<' + {5126: 'f', 5125: 'I', 5123: 'H'}[a['componentType']] * n
        offset = a.get('byteOffset', 0) + view.get('byteOffset', 0)
        return [struct.unpack_from(fmt, binary, offset + k * view.get('byteStride', struct.calcsize(fmt))) for k in range(a['count'])]
    def rotate(q, p):
        x, y, z, w = q; a, b, c = p
        tx, ty, tz = 2*(y*c-z*b), 2*(z*a-x*c), 2*(x*b-y*a)
        return (a+w*tx+y*tz-z*ty, b+w*ty+z*tx-x*tz, c+w*tz+x*ty-y*tx)
    def world(i, p):
        while i is not None:
            node = nodes[i]; require('matrix' not in node, 'Fixture expects transform components')
            p = rotate(node.get('rotation',(0,0,0,1)), [v*s for v,s in zip(p,node.get('scale',(1,1,1)))])
            p = tuple(v+d for v,d in zip(p,node.get('translation',(0,0,0))))
            i = parents.get(i)
        return p
    parents = {c:i for i,node in enumerate(nodes) for c in node.get('children',[])}
    def points(i):
        return [world(i,p) for prim in doc['meshes'][nodes[i]['mesh']]['primitives'] for p in acc(prim['attributes']['POSITION'])]
    all_y = [p[1] for i,n in enumerate(nodes) if 'mesh' in n for p in points(i)]
    pivot = world(head, (0,0,0))
    require(abs(min(all_y)) < .012 and 1.85 < max(all_y) < 2.15, f'Y-up metres, grounded feet: bounds {min(all_y)}..{max(all_y)}')
    require(1.4 < pivot[1] < 1.78, f'Head not pivoting at neck: {pivot}')
    for i in (thin, far):
        pts = points(i); require(min(p[2] for p in pts) > pivot[2]+.035, 'Interior marks must face game +Z ahead of pivot')
    anim = next((a for a in doc.get('animations', []) if a['name']=='HeadTurn'), None)
    assert anim is not None, 'Need the real HeadTurn clip'
    ch = next((c for c in anim['channels'] if c['target']=={'node':head,'path':'rotation'}), None)
    assert ch is not None, 'HeadTurn does not animate the named pivot'
    sam = anim['samplers'][ch['sampler']]; times = acc(sam['input']); rot = acc(sam['output'])
    require(sam.get('interpolation')=='STEP', 'Export smeared the held exposures')
    span = max(math.degrees(2*math.acos(min(1,abs(sum(a*b for a,b in zip(rot[0],q)))))) for q in rot)
    require(span > 32 and times[-1][0]-times[0][0] >= .85, f'No sustained, visible head turn: {span:.1f} deg')
    solid = doc['materials']; require(all('KHR_materials_unlit' in m.get('extensions',{}) for m in solid), 'Portable preview is explicitly unlit; no live Blender shader may leak through')
    print(f"GLB OK: {len(nodes)} nodes; {min(all_y):.4f}..{max(all_y):.4f} m Y; pivot {tuple(round(x,4) for x in pivot)}; HeadTurn {span:.1f} degrees; {len(solid)} unlit materials")
    return {'nodes':len(nodes),'y_bounds_m':[round(min(all_y),6),round(max(all_y),6)],'head_pivot_m':[round(v,6) for v in pivot],
            'clip':anim['name'],'interpolation':sam['interpolation'],'key_times_s':[round(t[0],6) for t in times],'turn_degrees':round(span,3),'unlit_materials':len(solid)}


def render_contract(folder,candidate='local'):
    """Decode actual sRGB stills. Never use the shader values as the rendered result."""
    from PIL import Image, ImageChops
    proof=folder/'shots.json'
    require(proof.is_file(), 'No actual lighting, held-motion or distance renders')
    run=json.loads(proof.read_text()); shots=run['shots']; images={}
    for shot,data in shots.items():
        img=Image.open(folder/'frames'/(shot+'.png')).convert('RGB')
        require(list(img.size)==data['size'], f'Bad render dimensions: {shot}')
        images[shot]=img
    def rgb(img): return zip(*[iter(img.tobytes())]*3)
    def pixel_change(a,b,threshold=12):
        d=ImageChops.difference(images[a],images[b]); return sum(max(p)>=threshold for p in rgb(d))
    def shade_counts(tag):
        img=images[tag]; mid=img.width/2
        return [sum(abs(r-204)+abs(g-128)+abs(b-128)<18 for r,g,b in rgb(img.crop(box))) for box in ((0,0,int(mid),img.height),(int(mid),0,img.width,img.height))]
    light_l,light_r=shade_counts('light-left'),shade_counts('light-right')
    require(light_l[1]>light_l[0]+150 and light_r[0]>light_r[1]+150, f'Moving only the key must trade the rose cheek from side to side: {light_l}, {light_r}')
    def lower_face(tag):
        return sum(abs(r-204)+abs(g-128)+abs(b-128)<18 for r,g,b in rgb(images[tag].crop((0,139,240,205))))
    signed={label:[lower_face(prefix+'-'+side) for side in ('left','right')] for label,prefix in [('local','head'),('world','fixed')]}
    def correct_response(pair): return pair[0]>pair[1]+400
    require(correct_response(signed[candidate]),f'Rejected {candidate} candidate: the lower-face shadow must grow on the -49° turn, not the +49° turn. Rose pixels [-49,+49]: {signed[candidate]}')
    require(not correct_response(signed['world']),f'Fixed-world negative passed the same directional check: {signed}')
    local_world={side:pixel_change('head-'+side,'fixed-'+side) for side in ('left','right')}
    require(min(local_world.values())>60, f'Ignoring the head frame must be visibly wrong in BOTH orientations: {local_world}')
    require(pixel_change('motion-01','motion-05',2)==0 and pixel_change('motion-17','motion-23',2)==0, 'A held drawing crawls')
    require(pixel_change('motion-05','motion-13',20)>350, 'Turn must change the image, not just the action metadata')
    quiet=pixel_change('small-off','small-thin',25); broad=pixel_change('small-off','small-far',25)
    require(broad>=4 and broad>=quiet+3, f'Distant thin mark was not defeated by the wide variant: thin={quiet}, far={broad}')
    cold=run.get('cold_scene',{}); require(cold.get('default_mark_visibility')=={'FaceContour':{'render':True,'viewport':True},'FaceContourFar':{'render':False,'viewport':False}}, 'Saved Blender scene double-exposes or loses an interior mark')
    require(cold['packed_threshold'] and cold['threshold_space']=='Non-Color' and cold['face_drivers_valid_and_simple'],'Cold scene did not retain the offline face field and native drivers')
    require(all(f'motion-{i:02}' in shots for i in range(1,37)), 'Need all 36 actual exposures, not a sequence interpolated from two stills')
    mark_pixels={str(i):pixel_change(f'motion-{i:02}',f'mark-off-{i:02}',12) for i in (1,9,13,17,29)}
    require(min(mark_pixels.values())>=4, f'Interior line disappears during the turn: {mark_pixels}')
    require([shots[n]['head_deg'] for n in ('light-left','front','light-right')]==[0,0,0], 'Light-only fixture rotates the head')
    require([shots[n]['key_deg'] for n in ('head-left','head-center','head-right','fixed-left','fixed-right')]==[32]*5, 'Head-only and wrong-space fixtures must use one fixed lamp')
    require(pixel_change('head-center','fixed-center',2)==0, 'The two coordinate conventions must coincide when the head is at zero')
    def sample(name,feature):
        xy=shots[name]['points_px'][feature]; return tuple(images[name].getpixel((int(xy[0]),int(xy[1]))))
    def matched(name,feature,color,radius=1):
        # At grazing angles the far pupil occupies only a few pixels. Demand a real
        # target-colored pixel by the predicted surface, not the color of its material.
        x,y=map(int,shots[name]['points_px'][feature]); return min(sum(abs(a-b) for a,b in zip(p,color)) for p in rgb(images[name].crop((x-radius,y-radius,x+radius+1,y+radius+1))))
    views=['head-left','head-center','head-right']; feature_samples={}
    for n in views:
        feature_samples[n]={}
        for tag,c in [('Glint.L',(255,249,223)),('Glint.R',(255,249,223)),('Pupil.L',(41,34,56)),('Pupil.R',(41,34,56)),('Crest.port',(162,140,174))]:
            error=matched(n,tag,c); require(error<35, f'{n}: {tag} missing at projected surface ({error})'); feature_samples[n][tag]=sample(n,tag)
    def displacement(a,b,tag): return math.dist(shots[a]['points_px'][tag],shots[b]['points_px'][tag])
    aim={tag:round(displacement('light-left','aim-right',tag),2) for tag in ('Glint.L','Glint.R','Pupil.L','Pupil.R')}
    require(min(aim.values())>3 and max(aim.values())-min(aim.values())<.4 and pixel_change('light-left','aim-right')>100, f'Glints do not travel with the irises: {aim}')
    crest=displacement('light-left','crest-slide','Crest.port'); require(crest>6 and matched('crest-slide','Crest.port',(162,140,174))<35 and sample('crest-muted','Crest.port')==(98,82,118), 'Hair crest did not slide along the lock and mute')
    seam={k:pixel_change('seam-'+k+'-a','seam-'+k+'-b') for k in ('smooth','hard')}; require(seam['hard']>seam['smooth']+10, f'Hard-selector pop was not rejected: {seam}')
    # Count only colors lying strictly between the two skin colors in the lower face.
    def transition_width(n):
        return sum(210<r<248 and 137<g<195 and 131<b<164 and abs((r-204)/51-(g-128)/76)<.16 for r,g,b in rgb(images[n].crop((45,143,192,198))))
    transition={n:transition_width('edge-'+n) for n in ('hard','soft')}; require(transition['soft']>transition['hard']+50, f'EdgeSoftness is not changing the painted boundary: {transition}')
    readings={'rose_pixels_left_right':{'key_left':light_l,'key_right':light_r},'fixed_key_lower_face_rose_pixels_minus_plus_49':signed,'changed_local_vs_world':local_world,
              'different_hold_pixels':[pixel_change('motion-01','motion-05',2),pixel_change('motion-17','motion-23',2)],
              'turn_changed_pixels':pixel_change('motion-05','motion-13',20),'native_contour_pixels_at_delta25':{'thin':quiet,'far':broad},
              'native_contour_pixels_at_delta64':{k:pixel_change('small-off','small-'+k,64) for k in ('thin','far')},'motion_mark_pixels_at_delta12':mark_pixels,'projected_eye_aim_shift_px':aim,'crest_slide_px':round(crest,2),'fixed_key_feature_center_srgb':feature_samples,
              'backlight_seam_pixels_at_delta12':seam,'intermediate_cheek_pixels':transition}
    return readings


def evidence(folder,dest,glb,readings):
    """Make small review plates from the native renders, never draw the character here."""
    import hashlib
    from bisect import bisect_right
    from PIL import Image, ImageDraw, ImageFont
    dest.mkdir(parents=True,exist_ok=True); run=json.loads((folder/'shots.json').read_text()); shots=run['shots']
    def take(name): return Image.open(folder/'frames'/(name+'.png')).convert('RGB')
    def web(name,image): image.save(dest/name,format='WEBP',lossless=True,method=6)
    def native(shot,filename):
        im=take(shot)
        if filename.endswith('.png'): im.save(dest/filename,format='PNG',optimize=True)
        else: web(filename,im)
        require(Image.open(dest/filename).convert('RGB').tobytes()==im.tobytes(),f'Native still changed in packing: {filename}')
    native('portrait','courier-portrait.webp'); native('figure','courier-figure.webp'); native('small-far','courier-game.png')
    native('motion-01','courier-motion-01.png'); native('motion-13','courier-motion-13.png')
    def font(size,bold=False):
        try: return ImageFont.truetype('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf',size)
        except OSError: return ImageFont.load_default(size=size)
    def sheet(name,number,title,rows,cols,w):
        pad,gap=16,8; width=2*pad+w*cols+gap*(cols-1)
        heights=[max(im.height for _,im in cells) for _,cells in rows]
        out=Image.new('RGB',(width,78+sum(57+h for h in heights)+8),'#202c3b'); d=ImageDraw.Draw(out)
        d.text((pad,11),'BELLWATER   /   LAST FERRY     •     FIELD PLATE '+number,font=font(11,True),fill='#a6d8c2')
        d.text((pad,30),title,font=font(27,True),fill='#fff1d6'); d.line((pad,68,width-pad,68),fill='#516172'); y=78
        for (heading,cells),h in zip(rows,heights):
            hfont=font(13,True)
            require(d.textlength(heading,font=hfont)<=width-2*pad,f'Proof heading too long: {heading}')
            d.text((pad,y),heading,font=hfont,fill='#ffad8c'); y+=24
            for i,(caption,img) in enumerate(cells):
                x=pad+(w+gap)*i; d.rectangle((x,y,x+w-1,y+h-1),fill='#344456'); out.paste(img,(x+(w-img.width)//2,y+(h-img.height)//2))
                d.text((x,y+h+4),caption,font=font(12),fill='#e8eddd')
            y+=h+33
        web(name,out)
    def cells(names,labels): return [(label,take(name)) for name,label in zip(names,labels)]
    sheet('face-turns.webp','01','Who owns the cheek shadow?',[
        ('A    HEAD STILL   /   turn only the nominated key',cells(['light-left','front','light-right'],['Key -68°','Key 0°','Key +68°'])),
        ('B    KEY STILL   /   hold the lamp at +32° and turn the head',cells(['head-left','head-center','head-right'],['Head -49°','Head 0°','Head +49°'])),
        ('C    REJECT   /   same head poses, but the face shader ignores the head yaw',cells(['fixed-left','fixed-center','fixed-right'],['Wrong: shadow retreats','Zero: conventions coincide','Wrong: shadow grows']))],3,240)
    sheet('courier-timing.webp','02','Look up from the route card',[
        ('24 FPS    /    Two-frame turn exposures interrupt the first six-frame hold.',cells(['motion-01','motion-05','motion-09','motion-13'],['01   Listen / -18°','05   Still holding','09   Crossing / +1°','13   Overshoot / +30°'])),
        ('SETTLE    /    The neck turns; the shoulder, original drawings and camera do not chase it.',cells(['motion-15','motion-17','motion-23','motion-31'],['15   Settle / +26°','17   Same drawing','23   Same drawing','31   Return / -18°']))],4,176)
    def crop(name,box,scale=1):
        im=take(name).crop(box); return im.resize((im.width*scale,im.height*scale),Image.Resampling.NEAREST)
    sheet('face-controls.webp','03','Keep the drawing on its surface',[
        ('EYES    /    Pupil and glint follow the curved carrier. The lid stays put.',
         [(c,crop(n,(x,102,x+82,146),2)) for c,n,x in [('Aim 0 / neutral','light-left',44),('Aim +1 / right','aim-right',44),('Head +49° / near eye','head-right',101)]]),
        ('HAIR    /    Slide the highlight along the lock, or reduce its painted gain.',
         [(c,crop(n,(29,77,86,154),2)) for c,n in [('Slide 0 / gain 0.86','light-left'),('Slide 1 / gain 0.86','crest-slide'),('Slide 0 / gain 0','crest-muted')]]),
        ('CHEEK    /    Same light. Change only the UV threshold half-width.',
         [(c,crop(n,(65,140,165,194),2)) for c,n in [('0.002 / hard','edge-hard'),('0.028 / chosen','light-left'),('0.090 / wide','edge-soft')]])],3,216)
    smalls=['small-off','small-thin','small-far']; labels=['No interior mark','Thin / close master','Wide / distance master']
    sheet('courier-distance.webp','04','A line at game size',[
        ('NATIVE    /    Same frame, same full figure, 112 × 144 each.',cells(smalls,labels)),
        ('LOUPE    /    Same 34 × 34 crop at 5×. Judge the native row first.',
         [(c,crop(n,(38,8,72,42),5)) for c,n in zip(['No stroke']+[f'{readings["native_contour_pixels_at_delta64"][v]} pixels at delta 64' for v in ('thin','far')],smalls)])],3,182)
    sheet('face-seam.webp','05','Cross the backlight seam',[
        ('SMOOTH    /    SideBlend 0.22; the rim holds still.',
         [(k,crop('seam-smooth-'+v,(32,105,208,201))) for k,v in [('Key -177°','a'),('Key +177°','b')]]),
        ('REJECT    /    SideBlend 0.01; the rim jumps sides.',
         [(k,crop('seam-hard-'+v,(32,105,208,201))) for k,v in [('Key -177°','a'),('Key +177°','b')]])],2,204)
    # Time the lossless animation at the nearest millisecond, then compare every
    # nominal exposure against the decoded stream (WebP may coalesce identical holds).
    frames=[take(f'motion-{i:02}') for i in range(1,37)]; ticks=[round(1000*i/24) for i in range(37)]
    path=dest/'courier-headturn.webp'; frames[0].save(path,format='WEBP',save_all=True,append_images=frames[1:],duration=[b-a for a,b in zip(ticks,ticks[1:])],loop=0,lossless=True,method=6)
    with Image.open(path) as animation:
        ends=[]; decoded=[]; total=0; states=getattr(animation,'n_frames',1)
        for i in range(states):
            animation.seek(i); decoded.append(animation.convert('RGB').tobytes()); total+=animation.info['duration']; ends.append(total)
        require(total==ticks[-1] and states>=8,'WebP discarded motion or altered the running time')
        for i,im in enumerate(frames): require(decoded[bisect_right(ends,(ticks[i]+ticks[i+1])/2)]==im.tobytes(),f'Decoded WebP disagrees at source frame {i+1}')
    record={'asset':'Bellwater / Last Ferry','blender':run['blender'],'engine':run['engine'],'samples':run['samples'],'color_management':run['view'],
            'glb_sha256':hashlib.sha256((folder/'Courier.glb').read_bytes()).hexdigest(),'glb':glb,'cold_scene':run['cold_scene'],
            'camera_shots':len(shots),'native_motion_frames':len(frames),'webp_decoded_states':states,'webp_verified_duration_ms':total,
            'verified_exposure_centers':len(frames),'pixels':readings}
    (dest/'courier-readings.json').write_text(json.dumps(record,indent=2)+'\n')
    print(f'Proof images: {dest}; decoded WebP {states} states, {total} ms, all {len(frames)} original exposures matched')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output', type=Path, help='directory containing Courier.glb and optional renders')
    ap.add_argument('--renders', action='store_true', help='also check the actual controlled PNG renders')
    ap.add_argument('--candidate', choices=('local','world'),default='local',help='world intentionally fails the same signed cheek check')
    ap.add_argument('--evidence',type=Path, help='write lossless review images and a JSON record here; implies --renders')
    args=ap.parse_args(); glb=glb_contract(args.output)
    if args.renders or args.evidence:
        readings=render_contract(args.output,args.candidate); print(json.dumps(readings,indent=2))
        if args.evidence: evidence(args.output,args.evidence,glb,readings)
