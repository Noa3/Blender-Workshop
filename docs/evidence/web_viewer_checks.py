"""Colors, lamps and a camera move: Blender against three.js and Babylon.js. Evidence for the web-viewer section.

    mkdir /tmp/web && cd /tmp/web
    npm install --ignore-scripts --legacy-peer-deps three@0.188.0 babylonjs@9.40.0 babylonjs-loaders@9.40.0
    python3 REPO/docs/evidence/web_viewer_checks.py /tmp/web

Needs Blender and Chromium on PATH. Chromium draws in software, so no graphics card is involved. Everything is written to the
given folder. Blender runs this same file to build the scenes.
"""
import functools
import http.server
import json
import math
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import threading

PATCHES = [(.02,) * 3, (.18,) * 3, (.5,) * 3, (1,) * 3, (4,) * 3, (16,) * 3, (.8, .05, .02), (.02, .1, .8), (4, .25, .1), (.1, .5, 4)]
LAMPS = {'SUN': 3, 'POINT': 100, 'SPOT': 100, 'AREA': 100}
MODES = {'SPEC': 'Standard', 'COMPAT': 'Unitless'}
FRAMES = (1, 13, 25, 49)
VIEWS = {'Standard', 'AgX', 'Khronos PBR Neutral', 'ACES 1.3'}

PAGE = '''<!doctype html><meta charset="utf-8"><link rel="icon" href="data:,"><pre id="result"></pre>
<script src="node_modules/babylonjs/babylon.js"></script>
<script src="node_modules/babylonjs-loaders/babylonjs.loaders.js"></script>
<script type="importmap">{"imports": {"three": "./node_modules/three/build/three.module.js",
  "three/addons/": "./node_modules/three/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const input = INPUT, out = { three: THREE.REVISION, babylon: BABYLON.Engine.Version, tones: {}, lamps: {}, camera: {} };
const load = async url => { const g = await new GLTFLoader().loadAsync(url); g.scene.updateMatrixWorld(true); return g; };
const read = (gl, n) => Array.from({ length: n }, (_, i) => {
  const p = new Uint8Array(4); gl.readPixels(i * 16 + 8, 8, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, p); return [p[0], p[1], p[2]]; });
const fresh = tone => { const r = new THREE.WebGLRenderer({ preserveDrawingBuffer: true });
  if (tone !== undefined) r.toneMapping = tone; r.setPixelRatio(1); r.setClearColor(0, 1); return r; };

const probe = fresh();
out.threeDefault = probe.toneMapping === THREE.NoToneMapping ? 'NoToneMapping' : probe.toneMapping;
probe.dispose();
for (const [name, tone] of [['three default', undefined], ['three AgX', THREE.AgXToneMapping],
    ['three Neutral', THREE.NeutralToneMapping], ['three ACESFilmic', THREE.ACESFilmicToneMapping]]) {
  const g = await load('patches.glb'), r = fresh(tone);
  r.setSize(input.patches * 16, 16, false); r.render(g.scene, g.cameras[0]);
  out.tones[name] = read(r.getContext(), input.patches); r.dispose(); r.forceContextLoss();
}
for (const file of input.lamps) {
  const g = await load(file + '.glb'), r = fresh(), t = new THREE.WebGLRenderTarget(17, 17, { type: THREE.FloatType });
  r.setRenderTarget(t); r.render(g.scene, g.cameras[0]);
  const b = new Float32Array(4); r.readRenderTargetPixels(t, 8, 8, 1, 1, b);
  out.lamps['three ' + file] = b[0]; r.dispose(); r.forceContextLoss();
}
for (const file of ['camera', 'camera_pointer']) {
  const g = await load(file + '.glb'), mixer = new THREE.AnimationMixer(g.scene), cam = g.cameras[0];
  const clip = mixer.clipAction(g.animations[0]); clip.setLoop(THREE.LoopOnce); clip.clampWhenFinished = true; clip.play();
  out.camera['three.js ' + file] = input.frames.map(f => [0, 1].map(shift => {
    mixer.setTime((f - shift) / 24); g.scene.updateMatrixWorld(true);
    const v = new THREE.Vector3().setFromMatrixPosition(cam.matrixWorld); return [v.x, -v.z, v.y, cam.fov]; }));
}
const play = async file => {                      // Babylon.js counts loaded clips at 60 frames per second
  const canvas = Object.assign(document.createElement('canvas'), { width: 1920, height: 1080 });
  const engine = new BABYLON.Engine(canvas, false), scene = new BABYLON.Scene(engine);
  scene.useRightHandedSystem = true;
  await BABYLON.SceneLoader.AppendAsync('./', file + '.glb', scene);
  const cam = scene.activeCamera = scene.cameras[0], groups = scene.animationGroups;
  const rows = input.frames.map(f => [0, 1].map(shift => {
    for (const group of groups) { group.start(false); group.pause(); group.goToFrame((f - shift) / 24 * 60); }
    scene.render(); const v = cam.globalPosition; return [v.x, -v.z, v.y, BABYLON.Tools.ToDegrees(cam.fov)]; }));
  scene.dispose(); engine.dispose(); return rows;
};
const babylon = async (file, width, tone) => {
  const canvas = Object.assign(document.createElement('canvas'), { width, height: 16 });
  const engine = new BABYLON.Engine(canvas, false, { preserveDrawingBuffer: true }), scene = new BABYLON.Scene(engine);
  scene.clearColor = new BABYLON.Color4(0, 0, 0, 1);
  await BABYLON.SceneLoader.AppendAsync('./', file + '.glb', scene);
  if (tone !== undefined) Object.assign(scene.imageProcessingConfiguration, { toneMappingEnabled: true, toneMappingType: tone });
  scene.activeCamera = scene.cameras[0]; await scene.whenReadyAsync(); scene.render(); scene.render();
  const pixels = read(engine._gl, width / 16); scene.dispose(); engine.dispose(); return pixels;
};
const M = BABYLON.ImageProcessingConfiguration;
out.tones['babylon default'] = await babylon('patches', input.patches * 16);
out.tones['babylon Neutral'] = await babylon('patches', input.patches * 16, M.TONEMAPPING_KHR_PBR_NEUTRAL);
out.tones['babylon ACES'] = await babylon('patches', input.patches * 16, M.TONEMAPPING_ACES);
for (const file of ['camera', 'camera_pointer']) out.camera['Babylon.js ' + file] = await play(file);
for (const file of input.lamps) out.lamps['babylon ' + file] = (await babylon(file, 16))[0][0] / 255;
document.getElementById('result').textContent = 'RESULT' + JSON.stringify(out);
</script>
'''


def build(folder):
    import bpy
    import numpy as np

    def fresh(width, height, span):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera'))
        cam.data.type, cam.data.ortho_scale = 'ORTHO', span
        cam.location, cam.rotation_euler = (0, -10, 0), (math.pi / 2, 0, 0)
        scene.collection.objects.link(cam)
        scene.camera = cam
        scene.render.resolution_x, scene.render.resolution_y = width, height
        scene.render.engine = 'CYCLES'
        scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = 'CPU', 16, False
        return scene, cam

    def wall(x, size, base=(0, 0, 0), glow=None):
        h = size / 2
        mesh = bpy.data.meshes.new('Wall')
        mesh.from_pydata([(x - h, 0, -h), (x + h, 0, -h), (x + h, 0, h), (x - h, 0, h)], [], [(0, 1, 2, 3)])
        mat = bpy.data.materials.new('Wall')
        if not mat.node_tree:
            mat.use_nodes = True
        shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        shader.inputs['Roughness'].default_value, shader.inputs['Specular IOR Level'].default_value = 1, 0
        shader.inputs['Base Color'].default_value = (*base, 1)
        if glow:
            strength = max(1, *glow)
            shader.inputs['Emission Color'].default_value = (*[c / strength for c in glow], 1)
            shader.inputs['Emission Strength'].default_value = strength
        mesh.materials.append(mat)
        obj = bpy.data.objects.new('Wall', mesh)
        bpy.context.scene.collection.objects.link(obj)

    def pixels(scene, view=None):
        settings, name = scene.render.image_settings, str(folder / ('view.png' if view else 'linear.exr'))
        settings.file_format, settings.color_mode = ('PNG' if view else 'OPEN_EXR'), 'RGB'
        if view:
            settings.color_depth, scene.view_settings.view_transform = '8', view
        scene.render.filepath = name
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(name)
        result = np.array(image.pixels[:]).reshape(image.size[1], image.size[0], -1)[..., :3]
        bpy.data.images.remove(image)
        os.remove(name)
        return result

    def export(name, **options):
        bpy.ops.export_scene.gltf(filepath=str(folder / name), export_format='GLB', export_cameras=True, **options)
        data = (folder / name).read_bytes()
        return json.loads(data[20:20 + int.from_bytes(data[12:16], 'little')])

    def use_eevee(scene):
        for name in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
            try:
                scene.render.engine = name
            except TypeError:
                continue

    scene, _ = fresh(len(PATCHES) * 16, 16, len(PATCHES))
    for i, color in enumerate(PATCHES):
        wall(i - (len(PATCHES) - 1) / 2, 1, glow=color)
    try:
        scene.view_settings.view_transform = '?'
    except TypeError as error:                      # the message lists the views of this build
        offered = VIEWS & set(re.findall(r"'([^']+)'", str(error)))
    result = {'version': bpy.app.version_string, 'views': {}, 'lamps': {}, 'camera': []}
    for view in sorted(offered):
        shown = pixels(scene, view) * 255
        result['views'][view] = [shown[8, i * 16 + 8].tolist() for i in range(len(PATCHES))]
    export('patches.glb')

    for kind, energy in LAMPS.items():
        scene, _ = fresh(17, 17, .2)
        wall(0, 4, base=(.5, .5, .5))
        lamp = bpy.data.lights.new(kind, kind)
        lamp.energy = energy
        if kind in ('POINT', 'SPOT'):
            lamp.shadow_soft_size = 0
        if kind == 'SPOT':
            lamp.spot_size, lamp.spot_blend = math.radians(60), 0
        obj = bpy.data.objects.new(kind, lamp)
        obj.location, obj.rotation_euler = (0, -2, 0), (math.pi / 2, 0, 0)
        scene.collection.objects.link(obj)
        result['lamps'][kind] = float(pixels(scene)[6:11, 6:11].mean())
        written = {}
        for engine in ('Cycles', 'EEVEE'):
            if engine == 'EEVEE':
                use_eevee(scene)
            for mode in MODES:                       # the browser gets the files written with EEVEE active
                name = f'{kind}_{mode}.glb' if engine == 'EEVEE' else 'cycles.glb'
                gltf = export(name, export_lights=True, export_import_convert_lighting_mode=mode)
            written[engine] = gltf.get('extensions', {}).get('KHR_lights_punctual', {}).get('lights', [{}])[0].get('intensity')
        if kind == 'SUN':
            result['sun'] = written

    fresh(17, 17, .2)
    wall(0, 1)
    tree = bpy.data.objects['Wall'].active_material.node_tree
    noise = tree.nodes.new('ShaderNodeTexNoise')
    tree.links.new(noise.outputs[0], next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Roughness'])
    result['procedural'] = export('noise.glb')['materials'][0]['pbrMetallicRoughness']

    scene, cam = fresh(1920, 1080, 6)
    cam.data.type = 'PERSP'
    scene.render.fps, scene.frame_start, scene.frame_end = 24, FRAMES[0], FRAMES[-1]
    for frame, x, lens in ((1, 0, 35), (25, 2, 50), (49, 3, 85)):
        cam.location.x, cam.data.lens = x, lens
        cam.keyframe_insert('location', frame=frame)
        cam.data.keyframe_insert('lens', frame=frame)
    wall(0, 1)
    result['clip'] = {}
    for label, slide in (('starting at 0', True), ('default', False)):
        plain = export('camera.glb', export_anim_slide_to_zero=slide)
        times = plain['accessors'][plain['animations'][0]['samplers'][0]['input']]
        result['clip'][label] = times['min'] + times['max']
    scene.render.fps, scene.render.fps_base = 30, 1.001
    ntsc = export('camera_ntsc.glb')
    result['ntsc'] = [ntsc['accessors'][ntsc['animations'][0]['samplers'][0]['input']]['max'][0], scene.frame_end * 1.001 / 30]
    scene.render.fps, scene.render.fps_base = 24, 1
    result['zoom'] = {}
    for mode in ('ACTIONS', 'SCENE'):
        zoomed = export('camera_pointer.glb', export_pointer_animation=True, export_animation_mode=mode)
        result['zoom'][mode] = any(channel['target']['path'] == 'pointer' for clip in zoomed['animations'] for channel in clip['channels'])
    for frame in FRAMES:
        scene.frame_set(frame)
        height = 2 * math.degrees(math.atan(math.tan(cam.data.angle / 2) * 1080 / 1920))
        result['camera'].append([*cam.matrix_world.translation, height])
    (folder / 'blender.json').write_text(json.dumps(result))


def browse(folder):
    page = PAGE.replace('INPUT', json.dumps({'patches': len(PATCHES), 'frames': FRAMES, 'lamps': [f'{k}_{m}' for k in LAMPS for m in MODES]}))
    (folder / 'check.html').write_text(page, encoding='utf-8')

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=folder))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        run = subprocess.run(['chromium', '--headless=new', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
                              f'--user-data-dir={folder}/profile', '--virtual-time-budget=120000', '--dump-dom',
                              f'http://127.0.0.1:{server.server_port}/check.html'], capture_output=True, text=True, timeout=300)
    finally:
        server.shutdown()
    found = re.search(r'RESULT(\{.*\})', run.stdout)
    if not found:
        raise RuntimeError('The page returned nothing. ' + run.stderr[-1500:])
    return json.loads(found[1])


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def main(folder):
    # A foreign Python on PATH confuses the Blender packages of some distributions.
    workshop = runpy.run_path(str(Path(__file__).resolve().parents[2] / 'skills/blender-workshop/scripts/workshop.py'))
    subprocess.run(['blender', '-b', '--factory-startup', '--disable-autoexec', '--python-exit-code', '1', '-P', __file__, '--', str(folder)],
                   check=True, stdout=subprocess.DEVNULL, env=workshop['blender_env']('blender'))
    blender, web = json.loads((folder / 'blender.json').read_text()), browse(folder)
    print(f"Blender {blender['version']}, three.js r{web['three']} (default {web['threeDefault']}), Babylon.js {web['babylon']}")
    limits = {('three default', 'Standard'): 1, ('babylon default', 'Standard'): 5, ('three Neutral', 'Khronos PBR Neutral'): 7,
              ('babylon Neutral', 'Khronos PBR Neutral'): 10, ('babylon ACES', 'ACES 1.3'): 11, ('three AgX', 'AgX'): None,
              ('three ACESFilmic', 'ACES 1.3'): None, ('three default', 'AgX'): None}
    for (tone, view), limit in limits.items():
        if view not in blender['views']:
            continue
        worst = max(abs(a - b) for x, y in zip(web['tones'][tone], blender['views'][view]) for a, b in zip(x, y))
        print(f'TONE {tone} against Blender {view}: at most {worst:.0f} of 255 levels apart')
        check(worst <= limit if limit else worst > 20, 'Tone mapping changed')
    print(f"LAMP a sun of 3 is written as {blender['sun']['Cycles']} with Cycles active and as {blender['sun']['EEVEE']} with EEVEE")
    check(blender['sun'] == {'Cycles': 1 if blender['version'].startswith('5.2') else 3, 'EEVEE': 3}, 'The exported sun changed')
    print('MATERIAL Noise on Roughness arrives as', blender['procedural'])
    check('metallicRoughnessTexture' not in blender['procedural'], 'Procedural nodes are exported now')
    for kind, truth in blender['lamps'].items():
        for mode, label in MODES.items():
            three, babylon = web['lamps'][f'three {kind}_{mode}'], web['lamps'][f'babylon {kind}_{mode}']
            babylon = math.inf if babylon >= 1 else babylon / 12.92 if babylon <= .04045 else ((babylon + .055) / 1.055) ** 2.4
            print(f'LAMP {kind}, lighting mode {label}: three.js {three / truth:.2f} times Blender, Babylon.js',
                  'overexposed' if math.isinf(babylon) else f'{babylon / truth:.2f} times')
            if kind == 'AREA':
                check(three == babylon == 0, 'Area lights now survive the export')
            elif mode == 'COMPAT':
                check(max(abs(three / truth - 1), abs(babylon / truth - 1)) < .02, 'Lamp units changed')
            else:
                check(three / truth > 600 and math.isinf(babylon), 'Lamp units changed')
    print('CAMERA clip on frames 1-49 at 24 fps, seconds in the file:', blender['clip'])
    check([round(v * 24) for v in blender['clip']['default']] == [1, 49] and blender['clip']['starting at 0'][0] == 0, 'Clips start elsewhere')
    written, played = blender['ntsc']
    print('CAMERA at 29.97 fps the last frame is written at %.4f s and played by Blender at %.4f s: %.2f%% short' % (written, played, 100 - 100 * written / played))
    check(.19 < 100 - 100 * written / played < .21, 'Fractional frame rates are exported differently')
    print('CAMERA zoom written with Export Animation Pointer, by animation mode:', blender['zoom'])
    check(blender['zoom'] == {'ACTIONS': blender['version'].startswith('5.3'), 'SCENE': True}, 'The zoom depends on other settings now')
    for file, rows in web['camera'].items():
        for shift, label in enumerate(('frame / fps', '(frame - 1) / fps')):
            error = max(math.dist(row[shift][:3], truth[:3]) for row, truth in zip(rows, blender['camera']))
            print(f'CAMERA {file}, time = {label}: position at most {error:.3f} m off')
            check(error < .001 if shift == 0 else error > .05, 'The time origin of exported clips changed')
        fov, truth = [row[0][3] for row in rows], [row[3] for row in blender['camera']]
        print(f'CAMERA {file}: field of view {[round(v, 1) for v in fov]}, Blender {[round(v, 1) for v in truth]}')
        if file == 'Babylon.js camera_pointer':
            check(max(abs(a - b) for a, b in zip(fov, truth)) < .1, 'Babylon.js no longer plays the zoom')
        else:
            check(max(fov) - min(fov) < .01, 'This zoom arrives now')
    print('WEB_VIEWER_CHECKS_OK')


if __name__ == '__main__':
    target = Path(sys.argv[-1]).resolve()
    build(target) if 'bpy' in sys.modules else main(target)
