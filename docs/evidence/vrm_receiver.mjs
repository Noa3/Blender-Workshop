// Opens the files of vrm_checks.py in three-vrm, in a headless browser, and asserts what arrives.
//   blender ... -P docs/evidence/vrm_checks.py -- --keep FOLDER
//   In an empty folder: npm install three@0.188.0 @pixiv/three-vrm@3.7.0 playwright-core
//   Copy this file there:  CHROMIUM=/usr/bin/chromium node vrm_receiver.mjs FOLDER
import fs from 'node:fs'
import http from 'node:http'
import path from 'node:path'
import { chromium } from 'playwright-core'

const here = import.meta.dirname, folder = path.resolve(process.argv[2])
const page_ = `<!doctype html><meta charset=utf-8><style>body{margin:0}</style>
<script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js","three/addons/":"/node_modules/three/examples/jsm/","@pixiv/three-vrm":"/node_modules/@pixiv/three-vrm/lib/three-vrm.module.js"}}</script>
<script type=module>
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { VRMLoaderPlugin } from '@pixiv/three-vrm'
const R = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); R.setSize(420, 640); document.body.append(R.domElement)
const scene = new THREE.Scene(); scene.background = new THREE.Color(0xd8dce4)
const cam = new THREE.PerspectiveCamera(28, 420 / 640, .01, 50); cam.position.set(1.1, 1.1, 3.8); cam.lookAt(0, .95, 0)
const sun = new THREE.DirectionalLight(0xffffff, 3); sun.position.set(1, 2, 3); scene.add(sun, new THREE.AmbientLight(0xffffff, .6))
let vrm
window.load = async (url) => {
  if (vrm) scene.remove(vrm.scene)
  const loader = new GLTFLoader(); loader.register((p) => new VRMLoaderPlugin(p))
  vrm = (await loader.loadAsync(url)).userData.vrm; scene.add(vrm.scene); vrm.update(0)
  const at = (n) => vrm.humanoid.getRawBoneNode(n).getWorldPosition(new THREE.Vector3()).toArray().map((x) => +x.toFixed(3))
  return { spec: vrm.meta.metaVersion, head: at('head'), leftHand: at('leftHand') }
}
window.express = (name) => { // how far the face moves, in mm
  const M = vrm.expressionManager; M.expressions.forEach((e) => { e.weight = 0 }); if (!M.getExpression(name)) return null
  M.setValue(name, 1); vrm.update(0); let most = 0
  vrm.scene.traverse((o) => { if (!o.isMesh || !o.morphTargetInfluences) return
    const T = o.geometry.morphAttributes.position, d = new THREE.Vector3(), t = new THREE.Vector3()
    for (let i = 0; i < o.geometry.attributes.position.count; i++) { d.set(0, 0, 0); o.morphTargetInfluences.forEach((w, k) => { if (w) d.addScaledVector(t.fromBufferAttribute(T[k], i), w) }); most = Math.max(most, d.length()) } })
  return +(most * 1000).toFixed(1)
}
window.sway = (names) => { // the hips move to and fro for one second: largest turn of each bone in degrees
  const hips = vrm.humanoid.getNormalizedBoneNode('hips'), bones = names.map((n) => vrm.scene.getObjectByName(n)), rest = bones.map((b) => b.quaternion.clone()), most = bones.map(() => 0), x = hips.position.x
  for (let f = 0; f < 60; f++) { hips.position.x = x + .3 * Math.sin(f / 6); vrm.update(1 / 60); bones.forEach((b, i) => { most[i] = Math.max(most[i], b.quaternion.angleTo(rest[i]) * 57.3) }) }
  hips.position.x = x; return most.map((v) => +v.toFixed(1))
}
window.draw = () => { R.render(scene, cam); return R.domElement.toDataURL() }
window.ready = true
</script>`
const server = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0])
  if (u === '/') return r.setHeader('content-type', 'text/html').end(page_)
  fs.readFile(u.startsWith('/v/') ? path.join(folder, u.slice(3)) : path.join(here, u), (e, d) => e ? r.writeHead(404).end() : r.setHeader('content-type', u.endsWith('.js') ? 'text/javascript' : 'application/octet-stream').end(d))
})
await new Promise((done) => server.listen(0, '127.0.0.1', done))
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] })
const page = await browser.newPage(), faults = []
page.on('pageerror', (e) => faults.push(e.message))
await page.goto(`http://127.0.0.1:${server.address().port}/`); await page.waitForFunction('window.ready')
const check = (ok, text) => { if (!ok) faults.push(text) }
for (const name of ['whole1', 'toon', 'tracking']) {
  const got = await page.evaluate((u) => load(u), `/v/${name}.vrm`)
  const face = await page.evaluate(() => Object.fromEntries(['aa', 'blink', 'happy', 'sad', 'jawOpen', 'tongueOut'].map((n) => [n, express(n)])))
  const sway = await page.evaluate(() => sway(['braid1', 'braid2', 'braid3', 'braid4', 'braid4_end']))
  console.log(name, JSON.stringify({ ...got, face, sway }))
  check(got.spec === '1' && Math.abs(got.head[1] - 1.54) < .01 && Math.abs(got.leftHand[1] - 1.42) < .01, `${name}: pose`)
  check(face.aa > 1 && face.blink > 1 && face.happy > 1 && face.sad === 0, `${name}: expressions`)
  check(name === 'tracking' ? face.jawOpen > 1 && face.tongueOut === null : face.jawOpen === null, `${name}: tracking`)
  check(sway.slice(0, 4).every((v) => v > 1) && sway[4] === 0, `${name}: springs`)
  await page.evaluate(() => express('aa'))
  fs.writeFileSync(path.join(folder, `${name}.png`), Buffer.from((await page.evaluate(() => draw())).slice(22), 'base64'))
}
await browser.close(); server.close()
if (faults.length) { console.error(faults.join('\n')); process.exit(1) }
console.log('VRM_RECEIVER_OK')
