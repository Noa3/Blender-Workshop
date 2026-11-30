"""Blender 5.3.0. Build the editable original-courier variant, or render ONE pose.
Use run.py; it isolates Blender's directories and opens a fresh process for every frame.
Only the face's shadow endpoint changes between its two looks. No game shader or asset.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / 'CourierShadowTint.blend'
FRAMES = ROOT / 'work' / 'frames'
KNOB = 'Shade look / neutral to rose'
SHADE = {'neutral': '979797', 'shifted': 'cc8293'}
ORIGINAL_LIT = 'ffcca7'
SIZE = (160, 168)


def linear_rgba(s):
    def linear(c):
        x = c / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (*map(linear, bytes.fromhex(s)), 1.0)


def camera_setup(sc):
    cam = sc.camera
    target = Vector((-0.012, -0.014, 1.795))
    cam.location = target + Vector((0, -5.0, 0.12))
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 0.53
    cam.data.dof.use_dof = False
    key = bpy.data.objects['Key']
    assert key.data.type == 'SUN'
    key.rotation_euler = (math.radians(53), 0, math.radians(83))
    key.data.energy = 2
    key.data.color = (1, 1, 1)
    r = sc.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y = SIZE
    r.resolution_percentage = 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    r.use_motion_blur = r.film_transparent = False
    r.dither_intensity = 0
    cy = sc.cycles
    cy.device, cy.samples, cy.seed = 'CPU', 8, 7
    cy.use_denoising = cy.use_adaptive_sampling = cy.use_animated_seed = False
    bpy.context.view_layer.cycles.use_denoising = False
    cy.max_bounces = 2
    cy.pixel_filter_type, cy.filter_width = 'BLACKMAN_HARRIS', 1.05
    sc.display_settings.display_device = 'sRGB'
    v = sc.view_settings
    v.view_transform, v.look, v.exposure, v.gamma = 'Standard', 'None', 0, 1


def make_aovs(nt, uv, decision):
    # Non-colour shader outputs in the same camera samples, not thresholded beauty RGB.
    def add(name, kind):
        a = bpy.context.view_layer.aovs.add()
        a.name, a.type = name, kind
        n = nt.nodes.new('ShaderNodeOutputAOV')
        n.aov_name = name
        n.name = n.label = name
        return n
    data = add('FaceUVLit', 'COLOR')
    data.location = (1100, 40)
    cov = add('FaceCoverage', 'VALUE')
    cov.location = (1100, -180)
    cov.inputs['Value'].default_value = 1
    unpack = nt.nodes.new('ShaderNodeSeparateXYZ')
    unpack.location = (520, -120)
    pack = nt.nodes.new('ShaderNodeCombineColor')
    pack.location = (830, 0)
    pack.label = 'Probe only: U, V, final lit weight'
    nt.links.new(uv, unpack.inputs[0])
    nt.links.new(unpack.outputs['X'], pack.inputs[0])
    nt.links.new(unpack.outputs['Y'], pack.inputs[1])
    nt.links.new(decision, pack.inputs[2])
    nt.links.new(pack.outputs[0], data.inputs['Color'])


def require_courier():
    """Structural acceptance for the input instead of a serialized .blend hash.

    Rebuilt blends legitimately differ byte for byte (save timestamps), while
    the probe depends on named data: the head-pivot empty, the painted face
    mesh and the SUN key — matching what courier.py builds."""
    head = bpy.data.objects.get('Head')
    assert head is not None and head.type == 'EMPTY', 'Wrong input courier: Head is not the pivot empty'
    face = bpy.data.objects.get('FaceSkin')
    assert face is not None and face.type == 'MESH', 'Wrong input courier: FaceSkin is not a mesh'
    key = bpy.data.objects.get('Key')
    assert key is not None and key.type == 'LIGHT' and key.data.type == 'SUN', \
        'Wrong input courier: the designated key is not a sun'
    assert any(uv.name == 'FacePlate' for uv in face.data.uv_layers), \
        'Wrong input courier: FaceSkin has no FacePlate UV'
    assert face.active_material is not None, 'Wrong input courier: FaceSkin has no material'


def build():
    source = Path(bpy.data.filepath).resolve()
    assert source != SCENE, 'Edit the built input, not a saved variant'
    require_courier()
    bpy.context.preferences.filepaths.save_version = 0
    sc = bpy.context.scene
    camera_setup(sc)
    head = bpy.data.objects['Head']
    # Preserve the original turn action on the copy, but let manual yaw win.
    curves = head.animation_data.action.layers[0].strips[0].channelbags[0].fcurves
    [yaw_curve] = [c for c in curves if c.data_path == 'rotation_euler' and c.array_index == 2]
    yaw_curve.mute = True
    head.rotation_euler.z = 0
    assert head['WorldFixed'] == 0
    face = bpy.data.objects['FaceSkin']
    mat = face.active_material
    assert mat.users == 1, 'The face must not share this material with other parts'
    mat.name = 'Bellwater / FACE / original shadow-tint study'
    nt = mat.node_tree
    mix = nt.nodes['Shadow → lit skin']
    assert max(abs(a-b) for a,b in zip(mix.inputs[2].default_value, linear_rgba(ORIGINAL_LIT))) < 1e-6
    decision = mix.inputs[0].links[0].from_socket
    assert decision.node.name == 'Reserved nose plane'
    tex = nt.nodes['Cheek order · non-color'].image
    assert tex.packed_file and tex.colorspace_settings.name == 'Non-Color'
    knob = nt.nodes.new('ShaderNodeMixRGB')
    knob.name, knob.label = KNOB, 'FACE SHADE   /   0 grey   ·   1 rose'
    knob.location, knob.width = (325, 720), 245
    knob.inputs[0].default_value = 1
    knob.inputs[1].default_value = linear_rgba(SHADE['neutral'])
    knob.inputs[2].default_value = linear_rgba(SHADE['shifted'])
    nt.links.new(knob.outputs[0], mix.inputs[1])
    make_aovs(nt, nt.nodes['FacePlate / planar face island'].outputs[0], decision)
    for n in nt.nodes:
        n.select = False
    nt.nodes.active = knob
    knob.select = True
    bpy.ops.object.select_all(action='DESELECT')
    face.select_set(True)
    bpy.context.view_layer.objects.active = face
    sc.render.filepath = '//work/manual-preview.png'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode, sc.render.image_settings.color_depth = 'RGB', '8'
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE), compress=True)
    print('Editable variant:', SCENE)


def rounded(seq):
    return [round(float(x), 7) for x in seq]


def mat44(ob):
    return [rounded(row) for row in ob.matrix_world]


def render(args):
    assert Path(bpy.data.filepath).resolve() == SCENE, 'Render from the cold-opened variant'
    sc = bpy.context.scene
    head, face, key = (bpy.data.objects[n] for n in ('Head', 'FaceSkin', 'Key'))
    nt = face.active_material.node_tree
    head.rotation_euler.z = math.radians(args.yaw)
    nt.nodes[KNOB].inputs[0].default_value = float(args.look == 'shifted')
    head.update_tag()
    bpy.context.view_layer.update()
    deg = math.degrees
    graph_angle = deg(nt.nodes['Key azimuth minus Head yaw'].outputs[0].default_value)
    assert abs(graph_angle-(83-args.yaw)) < .001, (graph_angle, args.yaw)
    assert all(fc.driver.is_valid and fc.driver.is_simple_expression for fc in nt.animation_data.drivers)
    tag = f'{args.yaw:+03d}_{args.look}'
    FRAMES.mkdir(exist_ok=True, parents=True)
    # One render; serialize the same result twice, with a scene-linear AOV EXR and a display PNG.
    sc.render.filepath = str(FRAMES / (tag+'.exr'))
    fmt = sc.render.image_settings
    # Blender 5.3 filters file-format enums by media type; set the container first.
    fmt.media_type = 'MULTI_LAYER_IMAGE'
    fmt.file_format, fmt.color_mode, fmt.color_depth, fmt.exr_codec = 'OPEN_EXR_MULTILAYER', 'RGBA', '32', 'ZIP'
    bpy.ops.render.render(write_still=True)
    fmt.media_type = 'IMAGE'
    fmt.file_format = 'PNG'
    fmt.color_mode, fmt.color_depth = 'RGB', '8'
    bpy.data.images['Render Result'].save_render(str(FRAMES / (tag+'.png')), scene=sc)
    assert (FRAMES / (tag+'.png')).stat().st_size > 100 and (FRAMES / (tag+'.exr')).stat().st_size > 100
    cam, cy, r, v = sc.camera, sc.cycles, sc.render, sc.view_settings
    setup = dict(blender=bpy.app.version_string, build_hash=bpy.app.build_hash.decode(), engine=r.engine, device=cy.device,
                 size_px=[r.resolution_x,r.resolution_y], samples=cy.samples, seed=cy.seed,
                 denoise=cy.use_denoising, view_layer_denoise=bpy.context.view_layer.cycles.use_denoising,
                 adaptive=cy.use_adaptive_sampling, animated_seed=cy.use_animated_seed, bounces=cy.max_bounces,
                 pixel_filter=[cy.pixel_filter_type,round(cy.filter_width,3)], dither=r.dither_intensity,
                 motion_blur=r.use_motion_blur, exposure=v.exposure, gamma=v.gamma, look=v.look,
                 view=v.view_transform, display=sc.display_settings.display_device, frame=sc.frame_current,
                 camera=dict(name=cam.name, type=cam.data.type, ortho_scale=round(cam.data.ortho_scale,4),matrix_world=mat44(cam)),
                 key=dict(name=key.name, type=key.data.type, energy=key.data.energy, rgb=rounded(key.data.color),
                          rotation_euler_deg=rounded(map(deg,key.rotation_euler)),matrix_world=mat44(key)),
                 world=sc.world.name, head_controls={k:round(head[k],5) for k in ('WorldFixed','BacklightCeiling','SideBlend','EdgeSoftness','EyeAim','HairBandGain','HairBandSlide')},
                 palette_srgb_hex=dict(lit='#'+ORIGINAL_LIT, **{k:'#'+v for k,v in SHADE.items()}),
                 face_threshold_map=dict(name=nt.nodes['Cheek order · non-color'].image.name,space='Non-Color',uv='FacePlate',packed=True))
    rec = dict(setup=setup, yaw_deg=round(deg(head.rotation_euler.z),5), look=args.look,
               local_key_azimuth_deg=round(graph_angle,5), frame_tag=tag,
               camera_rgb_sha256=hashlib.sha256((FRAMES / (tag+'.png')).read_bytes()).hexdigest())
    (FRAMES / (tag+'.json')).write_text(json.dumps(rec,indent=2)+'\n')
    print('MEASURE',tag,rec['yaw_deg'],rec['local_key_azimuth_deg'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['build', 'render'])
    parser.add_argument('--yaw', type=int, default=0, choices=[-28, 0, 28])
    parser.add_argument('--look', choices=SHADE, default='shifted')
    argv = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert bpy.app.version[:3] == (5,3,0), bpy.app.version_string
    build() if argv.mode == 'build' else render(argv)
