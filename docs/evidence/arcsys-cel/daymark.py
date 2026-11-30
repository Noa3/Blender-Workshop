"""Daymark: original harbor observer. Build one A/B sample per clean Blender process.

Usage from the study root: sh evidence/blender_probe.sh daymark.py panel 0 beauty
Modes: beauty, ids, no-hull, two-ids, registration. No external assets or add-ons.
"""
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

out_arg, variant, yaw_arg, mode = sys.argv[sys.argv.index('--') + 1:]
out = Path(out_arg).resolve()
yaw = int(yaw_arg)
assert variant in ('smooth', 'panel', 'untuned') and yaw in (-12, 0, 12)
assert mode in ('beauty', 'ids', 'no-hull', 'two-ids', 'registration')
assert bpy.app.version[:2] == (5, 3)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = 8
sc.cycles.seed = 17
sc.cycles.use_animated_seed = False
sc.cycles.use_adaptive_sampling = False
sc.cycles.use_denoising = False
sc.cycles.pixel_filter_type = 'BOX'
sc.cycles.max_bounces = 4
sc.cycles.transparent_max_bounces = 12
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 160, 200, 100
W, H = sc.render.resolution_x, sc.render.resolution_y
sc.render.film_transparent = False
sc.render.dither_intensity = 0
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode, sc.render.image_settings.color_depth = 'RGB', '8'
sc.view_settings.view_transform = 'Standard'
sc.view_settings.look = 'None'
sc.view_settings.exposure, sc.view_settings.gamma = 0.0, 1.0
sc.world = bpy.data.worlds.new('Paper, not a lighting input')
if sc.world.node_tree is None:
    sc.world.use_nodes = True
ids = mode in ('ids', 'two-ids')


def rgba(code):
    def linear(c):
        x = int(c, 16) / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (*[linear(code[i:i+2]) for i in (0, 2, 4)], 1.0)


BG = 'b8d2c9'
INK = '202338'
SKIN = ('9b5361', 'db8c7b', 'ffce9a')
KEY = tuple(Vector((-0.80, -0.52, 0.31)).normalized())  # surface towards imaginary key, world space
STOPS = (0.0, 0.30, 0.65)
sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = rgba('000000' if ids else BG)
cam = bpy.data.objects.new('Locked front orthographic camera', bpy.data.cameras.new('Daymark camera'))
sc.collection.objects.link(cam)
cam.location = (0, -8, 0.96)
cam.rotation_euler = (math.pi / 2, 0, 0)
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 2.88
sc.camera = cam
pivot = bpy.data.objects.new('Head yaw only', None)
sc.collection.objects.link(pivot)


def material(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    o = t.nodes.new('ShaderNodeOutputMaterial')
    return m, t, o


def flat(name, color):
    m, t, o = material(name)
    n = t.nodes.new('ShaderNodeEmission')
    n.inputs['Color'].default_value = rgba(color)
    t.links.new(n.outputs[0], o.inputs['Surface'])
    return m


def bands(name, colors, stops=STOPS):
    m, t, o = material(name)
    g = t.nodes.new('ShaderNodeNewGeometry')
    n = t.nodes.new('ShaderNodeVectorMath'); n.operation = 'NORMALIZE'
    d = t.nodes.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'
    d.inputs[1].default_value = KEY
    r = t.nodes.new('ShaderNodeMapRange'); r.data_type = 'FLOAT'; r.clamp = True
    r.inputs['From Min'].default_value = -1; r.inputs['From Max'].default_value = 1
    r.inputs['To Min'].default_value = 0; r.inputs['To Max'].default_value = 1
    ramp = t.nodes.new('ShaderNodeValToRGB'); cr = ramp.color_ramp; cr.interpolation = 'CONSTANT'
    cr.elements.remove(cr.elements[1]); cr.elements[0].position = stops[0]; cr.elements[0].color = rgba(colors[0])
    for p, c in zip(stops[1:], colors[1:], strict=True):
        cr.elements.new(p).color = rgba(c)
    emit = t.nodes.new('ShaderNodeEmission'); emit.inputs['Strength'].default_value = 1
    for a, b in [(g.outputs['Normal'], n.inputs[0]), (n.outputs['Vector'], d.inputs[0]), (d.outputs['Value'], r.inputs['Value']),
                 (r.outputs['Result'], ramp.inputs['Fac']), (ramp.outputs['Color'], emit.inputs['Color']), (emit.outputs[0], o.inputs['Surface'])]:
        t.links.new(a, b)
    return m


mat_skin = bands('Persimmon / shell / sand', SKIN)
mat_ear = bands('Ears', ('975262', 'ce8275', 'f7b688'))
mat_hair = bands('Ink-blue bob', ('252439', '354052', '516675'))
mat_cap = bands('Marker-orange felt', ('813f4e', 'bc5047', 'f27854'))
mat_capband = bands('Woven cap welt', ('713a4a', 'a44846', 'cf6148'))
mat_coat = bands('Blue-green work coat', ('254454', '366973', '529391'))
mat_scarf = bands('Knotted neckerchief', ('733c53', 'bc504f', 'f07858'))
mat_ink, mat_white, mat_iris = flat('Eyelid and pupil', INK), flat('Ivory', 'fff2ce'), flat('Iris / turquoise', '298984')
mat_brass, mat_deep = flat('Brass', 'f9cb76'), flat('Raised seam', '31525f')
mat_mouth = flat('Lip crease', '843e4f')
mat_none = flat('Delete this carrier face', '000000')
mat_idblack = flat('Diagnostic: other visible material', '000000')
mat_inkhull, tree, output = material('Inward ink shell; near backfaces transmit')
g = tree.nodes.new('ShaderNodeNewGeometry'); em = tree.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = rgba(INK)
tr = tree.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (1, 1, 1, 1)
mx = tree.nodes.new('ShaderNodeMixShader')
for a, b in ((g.outputs['Backfacing'], mx.inputs[0]), (em.outputs[0], mx.inputs[1]), (tr.outputs[0], mx.inputs[2]), (mx.outputs[0], output.inputs['Surface'])):
    tree.links.new(a, b)

ng = bpy.data.node_groups.new('Keep generated material; remove coincident carrier', 'GeometryNodeTree')
for io in ('INPUT', 'OUTPUT'):
    ng.interface.new_socket(name='Geometry', in_out=io, socket_type='NodeSocketGeometry')
gi = ng.nodes.new('NodeGroupInput'); go = ng.nodes.new('NodeGroupOutput')
select = ng.nodes.new('GeometryNodeMaterialSelection'); select.inputs['Material'].default_value = mat_none
delete = ng.nodes.new('GeometryNodeDeleteGeometry'); delete.domain = 'FACE'
for a, b in ((gi.outputs['Geometry'], delete.inputs['Geometry']), (select.outputs['Selection'], delete.inputs['Selection']), (delete.outputs['Geometry'], go.inputs['Geometry'])):
    ng.links.new(a, b)

hulls = []


def mesh_obj(name, verts, faces, mat, parent=None, smooth=False):
    m = bpy.data.meshes.new(name); m.from_pydata(verts, [], faces, shade_flat=not smooth); m.update()
    ob = bpy.data.objects.new(name, m); sc.collection.objects.link(ob); ob.parent = parent; m.materials.append(mat)
    return ob


def hull(ob, thick):
    # Copy the raw carrier before editing normals. The panel normals never drive extrusion.
    m = ob.data.copy(); h = bpy.data.objects.new(ob.name + ' / geometric ink carrier', m)
    sc.collection.objects.link(h); h.parent = ob.parent
    assert not m.has_custom_normals
    m.materials.clear(); m.materials.append(mat_none); m.materials.append(mat_inkhull)
    s = h.modifiers.new('Inflate with inward-facing generated shell', 'SOLIDIFY')
    s.thickness, s.offset, s.use_flip_normals, s.use_rim, s.material_offset = thick, 1.0, True, False, 1
    s.use_even_offset = True
    h.modifiers.new('Drop the coincident originals', 'NODES').node_group = ng
    hulls.append(h)
    return h


def rings(name, row_specs, n, mat, parent=None, smooth=True, transform=None):
    # (height, x radius, y radius, x center, y center); front is -Y. Outward faces.
    vs, fs = [], []
    for j, (z, rx, ry, cx, cy) in enumerate(row_specs):
        for i in range(n):
            a = math.tau * i / n
            if transform:
                x, y, zz = transform(j, a, z, rx, ry, cx, cy)
            else:
                x, y, zz = cx + rx * math.sin(a), cy - ry * math.cos(a), z
            vs.append((x, y, zz))
    for j in range(len(row_specs) - 1):
        for i in range(n):
            k = (i + 1) % n
            fs.append((j*n+i, j*n+k, (j+1)*n+k, (j+1)*n+i))
    fs.append(tuple(reversed(range(n)))); fs.append(tuple(range(len(vs)-n, len(vs))))
    return mesh_obj(name, vs, fs, mat, parent, smooth)


def ell(name, c, radii, mat, parent=None, n=14):
    specs = []
    for a in (-86, -60, -30, 0, 30, 60, 86):
        b = math.radians(a); specs.append((c[2] + radii[2]*math.sin(b), radii[0]*math.cos(b), radii[1]*math.cos(b), c[0], c[1]))
    return rings(name, specs, n, mat, parent)


R = [(.53,.11,.16,0,-.14),(.65,.37,.36,0,-.10),(.83,.54,.48,0,-.055),(1.02,.665,.555,0,-.014),
     (1.22,.724,.598,0,0),(1.43,.746,.614,0,.015),(1.65,.72,.60,0,.035),(1.84,.65,.55,0,.048),
     (2.00,.47,.44,0,.05),(2.06,.18,.22,0,.05)]
N = 24


def head_form(j, a, z, rx, ry, cx, cy):
    # The cheek diagonals are edge loops, not material-ID stripes. Topology is identical in A/B.
    twist = (-14,-12,-8,0,8,11,10,4,0,0)[j]
    b = a + math.radians(twist) * max(0.0, math.cos(a))**2
    return (cx + rx*math.sin(b), cy - ry*math.cos(b), z)


head = rings('Daymark / cheek cage', R, N, mat_skin, pivot, transform=head_form)
head_hull = hull(head, .027)
geo = hashlib.sha256()
for v in head.data.vertices:
    geo.update(struct.pack('<3f', *v.co))
for p in head.data.polygons:
    geo.update(struct.pack('<I', len(p.vertices)) + struct.pack('<' + 'I'*len(p.vertices), *p.vertices))


def panel_normal(row, i):
    az = ((i + 0.5) * 360.0 / N + 180.0) % 360.0 - 180.0
    # Four readable front regions (including the side); intentionally not a physical surface fit.
    if -30 < az < 30: representative = 0
    elif 30 <= az < 60: representative = 40
    elif 60 <= az < 105: representative = 83
    elif -75 <= az <= -30: representative = -51
    else: representative = round(az / 30) * 30
    tilt = (-0.84, -0.46, -0.08, 0.055, 0.10, 0.16, 0.30, 0.68, 1.35)[row]
    # First pass: the central jaw changes band in one piece at +12. Retain 'untuned' as a control.
    # Only retip two central underside rows: keep the thin chin underside dark and upper jaw lit.
    if variant == 'panel' and representative == 0 and row in (0, 1):
        tilt = (-1.20, 0.04)[row]
    a = math.radians(representative)
    return tuple(Vector((math.sin(a), -math.cos(a), tilt)).normalized())


mean_fit = None
if variant != 'smooth':
    m = head.data; normals = [None] * len(m.loops)
    for poly in m.polygons:
        if poly.index < N*(len(R)-1):
            norm = panel_normal(*divmod(poly.index, N))
        else:
            norm = tuple(poly.normal)
        for li in poly.loop_indices:
            normals[li] = norm
    m.normals_split_custom_set(normals); m.update()
    read = [Vector(v.vector) for v in m.corner_normals]
    mean_fit = min(Vector(expected).dot(actual) for actual, expected in zip(read, normals, strict=True))
    assert mean_fit > 0.999 and m.has_custom_normals, mean_fit

# Fixed torso, scarf and neck are controls: they do not yaw with the head.
chest = rings('Daymark / coat', [(-.59,.83,.40,0,.075),(-.38,1.01,.48,0,.055),(-.04,1.06,.47,0,.05),
  (.15,.99,.43,0,.04),(.31,.73,.37,0,.048),(.39,.36,.29,0,.045)], 18, mat_coat)
hull(chest, .022)
neck = rings('Neck', [(.25,.23,.23,0,.035),(.51,.235,.25,0,.04),(.78,.29,.31,0,.04)], 14, mat_ear)
scarf = rings('Folded neckerchief', [(.15,.44,.39,0,.01),(.23,.48,.41,0,.005),(.36,.415,.38,0,.015),
  (.48,.32,.32,0,.035),(.51,.27,.28,0,.035)], 16, mat_scarf, smooth=False)
hull(scarf, .013)
bpy.context.view_layer.update()


def surface_y(ob, x, z):
    ok, loc, _, _ = ob.ray_cast((x,-5,z), (0,1,0)); assert ok, (ob.name, x, z)
    return loc.y


def decal(name, carrier, xzs, delta, mat):
    # Fan triangles follow the curved carrier; centered hub avoids chord cuts through the forehead.
    xzs = list(xzs)
    if sum(x0*z1-x1*z0 for (x0,z0),(x1,z1) in zip(xzs, xzs[1:]+xzs[:1])) < 0: xzs.reverse()
    center = (sum(x for x,z in xzs)/len(xzs), sum(z for x,z in xzs)/len(xzs))
    coords = [(*p,) for p in xzs+[center]]
    vs = [(x, surface_y(carrier,x,z)-delta,z) for x,z in coords]
    return mesh_obj(name, vs, [(len(xzs),i,(i+1)%len(xzs)) for i in range(len(xzs))], mat, carrier.parent)


for side in (-1,1):
    def sym(xzs): return [(side*x,z) for x,z in xzs]
    ear = ell('Ear ' + str(side), (side*.702,-.005,1.22), (.115,.13,.205), mat_ear, pivot)
    hull(ear, .016)
    decal('Ear fold', ear, [(side*(.72+x),1.22+z) for x,z in [(-.021,.093),(.034,.055),(.040,-.016),(.010,-.06),(.009,.02)]], .010, mat_mouth)
    decal('Upper lid and eye contour', head, sym([(.068,1.325),(.158,1.383),(.376,1.422),(.529,1.408),(.452,1.31),(.305,1.277),(.169,1.285)]), .018, mat_ink)
    decal('Ivory eye', head, sym([(.098,1.323),(.190,1.356),(.393,1.394),(.477,1.391),(.421,1.325),(.304,1.295),(.190,1.301)]), .033, mat_white)
    decal('Iris', head, sym([(.239,1.357),(.300,1.374),(.329,1.358),(.323,1.326),(.297,1.303),(.258,1.306),(.236,1.328)]), .050, mat_iris)
    decal('Pupil', head, sym([(.263,1.352),(.291,1.359),(.300,1.342),(.293,1.322),(.271,1.321)]), .061, mat_ink)
    decal('Eye glint', head, sym([(.251,1.352),(.270,1.357),(.273,1.345),(.257,1.341)]), .067, mat_white)
    decal('Eyebrow', head, sym([(.120,1.454),(.263,1.501),(.432,1.518),(.487,1.496),(.301,1.473),(.142,1.435)]), .018, mat_hair)

# A projecting folded nose, plus a separate crease; no image textures.
points = [(-.033,1.356),(.043,1.33),(.111,1.103),(.038,1.073),(-.076,1.103)]
vs = [(x,surface_y(head,x,z)-.010,z) for x,z in points]
vs.append((.013, surface_y(head,.013,1.122)-.143, 1.122))
mesh_obj('Fold of nose', vs, [(0,5,4),(0,1,5),(1,2,5),(2,3,5),(3,4,5)], mat_ear, pivot)
decal('Lip crease', head, [(-.162,.931),(-.056,.947),(.031,.945),(.130,.961),(.071,.929),(-.045,.925)], .014, mat_mouth)

# A short ink-blue bob beneath a skewed signal-orange cap. No use of supplied or commercial assets.
def hair_form(j,a,z,rx,ry,cx,cy):
    front = max(0.0, math.cos(a))
    bottom = 1.04 + .59*front**2 + .040*math.sin(4*a+.3)*front + .055*math.sin(a)
    zz = (bottom, max(bottom+.09, 1.65), 1.86, 2.02)[j]
    return (cx+rx*math.sin(a),cy-ry*math.cos(a),zz)
hair = rings('Short bob', [(0,.76,.635,0,.024),(0,.79,.65,0,.045),(0,.72,.63,0,.06),(0,.53,.46,0,.07)], 24, mat_hair, pivot, transform=hair_form)
hull(hair, .017)
cap = rings('Asymmetric signal cap', [(1.79,.69,.605,-.005,.040),(1.89,.81,.66,-.02,.055),(2.055,.76,.61,-.085,.065),
 (2.18,.56,.44,-.145,.075),(2.235,.27,.24,-.195,.09)], 20, mat_cap, pivot,
 transform=lambda j,a,z,rx,ry,cx,cy:(cx+rx*math.sin(a),cy-ry*math.cos(a),z+.046*math.sin(a)))
hull(cap,.021)
welt = rings('Cap welt', [(1.745,.746,.631,-.002,.025),(1.765,.762,.642,-.002,.025),(1.85,.769,.646,-.002,.032),(1.867,.747,.641,-.002,.036)], 24, mat_capband, pivot,
 transform=lambda j,a,z,rx,ry,cx,cy:(cx+rx*math.sin(a),cy-ry*math.cos(a),z+.047*math.sin(a)))
bpy.context.view_layer.update()
decal('Cap signal flash', cap, [(.160,1.948),(.228,2.054),(.292,2.023),(.211,1.929)], .020, mat_brass)
decal('Cap signal second dash', cap, [(.246,1.955),(.293,2.020),(.322,2.006),(.270,1.940)], .021, mat_white)
# Lapel and daymark are on the coat, not attached to screen space.
decal('Crossed scarf tail', chest, [(-.31,.215),(-.10,.272),(.16,.193),(.38,-.075),(.204,-.038),(.26,-.159),(.08,-.095)], .06, mat_scarf)
decal('Coat placket', chest, [(-.31,.106),(-.279,.111),( .145,-.45),(.106,-.45)], .020, mat_deep)
for k in (0,.075):
    decal('Observer stripe', chest, [(.49,-.013-k),(.68,.038-k),(.68,-.008-k),(.49,-.056-k)], .022, mat_brass)

angles = (-12,0,12)
bpy.context.view_layer.update()


def project(point):
    p = world_to_camera_view(sc, cam, point)
    return (W*p.x, H*(1-p.y))  # integer pixel i has center i+0.5, from the top left


def correspondence():
    # Predeclared lower-face ROI in center pose (object/world X and Z in Blender units).
    # Bounding box is held fixed in screen mode; neutral-plane pixels are reprojected in head mode.
    px0, py0 = project(Vector((-.39,0,1.235))); px1, py1 = project(Vector((.61,0,.805)))
    box = [math.ceil(px0),math.ceil(py0),math.floor(px1),math.floor(py1)]  # half open
    c0 = project(Vector((0,0,0))); cx = project(Vector((1,0,0)))[0]-c0[0]; cz=project(Vector((0,0,1)))[1]-c0[1]
    records=[]
    for v in range(box[1],box[3]):
        for u in range(box[0],box[2]):
            x,z=(u+.5-c0[0])/cx,(v+.5-c0[1])/cz
            ok,p,_,_=head.ray_cast((x,-6,z),(0,1,0)); row=[]
            for ang in angles:
                if not ok: row.append(-1); continue
                rot=Matrix.Rotation(math.radians(ang),3,'Z'); pw=rot@p; uf,vf=project(pw)
                ori=rot.transposed()@Vector((pw.x,-6,pw.z)); direction=rot.transposed()@Vector((0,1,0))
                hit,p2,_,_=head.ray_cast(ori,direction)
                row.append(int(vf)*W+int(uf) if hit and (p-p2).length<.0001 and 0<=uf<W and 0<=vf<H else -1)
            records.extend(row)
    path=out/'correspondence.i32le'; path.write_bytes(struct.pack('<'+'i'*len(records),*records))
    camera = {'location':list(cam.location),'euler':list(cam.rotation_euler),'ortho_scale':cam.data.ortho_scale,
              'raster':[W,H],'projection_origin_xy_px':c0,'dx_px_per_bu':cx,'dz_px_per_bu':cz}
    ok, jaw, _, _ = head.ray_cast((0,-6,.75),(0,1,0)); assert ok
    jaw_pixels = [[int(value) for value in project(Matrix.Rotation(math.radians(ang),3,'Z') @ jaw)] for ang in angles]
    info={'angles':angles,'box_xyxy_half_open_top_left':box,'object_xz_box':[-.39,.805,.61,1.235], 'camera':camera,
          'central_jaw_landmark_object_local_xyz':list(jaw),'central_jaw_projected_top_left_xy_in_angle_order':jaw_pixels,
          'encoding':'3 little-endian signed int32 linear raster indices per neutral pixel, row major, angles listed; -1 = invisible',
          'width':W,'height':H,'frame_chart_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    (out/'registration.json').write_text(json.dumps(info,indent=2)+'\n')
    print('CHART',json.dumps(info))


if mode == 'registration':
    correspondence()
else:
    pivot.rotation_euler.z = math.radians(yaw); bpy.context.view_layer.update()
    de = bpy.context.evaluated_depsgraph_get(); outer = head_hull.evaluated_get(de).data
    assert len(outer.polygons) == len(head.data.polygons), (len(outer.polygons),len(head.data.polygons))
    assert {p.material_index for p in outer.polygons} == {1}
    # Sample ring side quads only: the radial direction is well defined on this original cage.
    face_orientation = max(p.normal.x*p.center.x + p.normal.y*p.center.y for p in outer.polygons if .85<p.center.z<1.7)
    assert face_orientation < 0
    if ids:
        diagnostic = bands('Diagnostic from same dot and stops', ('606060','a0a0a0','eeeeee') if mode=='ids' else ('606060','eeeeee'),
                           STOPS if mode=='ids' else (0,.65))
        for ob in sc.objects:
            if ob.type=='MESH' and ob not in hulls:
                ob.data.materials[0] = diagnostic if ob==head else mat_idblack
    for h in hulls: h.hide_render = ids or mode=='no-hull'
    stem = f'{variant}_{yaw:+03d}_{mode}'
    sc.render.filepath = str(out / (stem+'.png'))
    bpy.ops.render.render(write_still=True)
    meta={'stem':stem,'engine':sc.render.engine,'device':sc.cycles.device,'blender':bpy.app.version_string,'build_hash':bpy.app.build_hash.decode(),
          'samples':sc.cycles.samples,'adaptive':sc.cycles.use_adaptive_sampling,'denoise':sc.cycles.use_denoising,'seed':sc.cycles.seed,
          'raster':[W,H], 'camera_xyz':list(cam.location),'camera_euler':list(cam.rotation_euler),'ortho_scale':cam.data.ortho_scale,
          'view_transform':sc.view_settings.view_transform,'dither':sc.render.dither_intensity,'pixel_filter':sc.cycles.pixel_filter_type,
          'variant':variant,'yaw_z_degrees':yaw,'mode':mode,'key_world_unit':KEY,'sample_space':'Geometry node shading Normal in world space (not True Normal)',
          'stops':(0,.65) if mode=='two-ids' else STOPS,'skin_beauty_srgb8_hex':SKIN,'ink_srgb8_hex':INK,'bg_srgb8_hex':BG,
          'skin_id_srgb8':[96,160,238] if mode!='two-ids' else [96,238], 'head_geometry_sha256':geo.hexdigest(),'head_vertices':len(head.data.vertices),
          'head_faces':len(head.data.polygons),'head_loops':len(head.data.loops),'head_custom_normals':head.data.has_custom_normals,
          'min_requested_vs_read_corner_dot':mean_fit,'geometric_ink_carrier_custom_normals':head_hull.data.has_custom_normals,
          'head_hull_outward_thickness_bu':head_hull.modifiers[0].thickness, 'evaluated_head_hull_faces':len(outer.polygons),
          'max_middle_side_normal_dot_xy_center':face_orientation, 'hulls_visible':not head_hull.hide_render}
    (out/(stem+'.json')).write_text(json.dumps(meta,indent=2)+'\n')
    if (variant,yaw,mode)==('panel',0,'beauty'):
        # Leave a readable, live node graph and camera view in the offline editable fixture.
        def arrange(nt):
            levels={node.name:0 for node in nt.nodes}
            for _ in nt.nodes:
                for link in nt.links:
                    levels[link.from_node.name]=max(levels[link.from_node.name],levels[link.to_node.name]+1)
            occupied={}
            for node in nt.nodes:
                rank=levels[node.name]; node.location=(-245*rank,-230*occupied.get(rank,0)); occupied[rank]=occupied.get(rank,0)+1
                node.select=False
        for m in bpy.data.materials:
            if m.node_tree: arrange(m.node_tree)
        arrange(ng)
        bpy.ops.object.select_all(action='DESELECT'); head.select_set(True); bpy.context.view_layer.objects.active=head
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=='VIEW_3D': area.spaces.active.region_3d.view_perspective='CAMERA'
        sc['Study']='Original Daymark proxy. Render camera view; rotate only Head yaw only about Z. Cycles CPU. No borrowed asset.'
        sc.render.filepath='//Daymark-preview.png'
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(out/'Daymark.blend'),compress=True)
    print('DAYMARK',stem, 'cage',geo.hexdigest(),'min corner dot',mean_fit)
