"""Synthetic Blender checks. Run in a fresh background process with --factory-startup.

No files saved, no renders, no human model or third-party assets required.
"""
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def surface(name, vertices, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def evaluated(obj):
    return obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data


def seam():
    panels = surface('Panels', [(x, 0, z) for z in (0, .2) for x in (-.15, 0, .15)],
                     [(0, 1, 4, 3), (1, 2, 5, 4)])
    mesh = panels.data
    uv = mesh.uv_layers.new(name='Pattern')
    for face in mesh.polygons:
        for i in face.loop_indices:
            v = mesh.vertices[mesh.loops[i].vertex_index].co
            uv.data[i].uv = (.5 + v.z, .5 - v.x) if face.index else (v.x + .15, v.z)
    panels.shape_key_add(name='Basis')
    bend = panels.shape_key_add(name='Bend')
    for index in (1, 4):
        bend.data[index].co.y += .03
    for weight in (0, .25, .5, .75, 1):
        bend.value = weight
        bpy.context.view_layer.update()
        result = evaluated(panels)
        for index in (1, 4):
            i, j = [loop.index for loop in result.loops if loop.vertex_index == index]
            check(abs(result.vertices[index].co.y - weight * .03) < 1e-6, 'Incorrect seam travel')
            corners = result.uv_layers.active.data
            check((corners[i].uv - corners[j].uv).length > .1, 'Lost UV split')
        print('SEAM', weight, round(1000 * result.vertices[1].co.y, 3), 'mm')


def projection():
    scene = bpy.context.scene
    scene.render.resolution_x = scene.render.resolution_y = 1000
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    camera = bpy.data.objects.new('View', bpy.data.cameras.new('Orthographic'))
    scene.collection.objects.link(camera)
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 2
    for position, expected in [((0, -4, 1), [220, 220]), ((4, 0, 1), [130, 150])]:
        camera.location = position
        camera.rotation_euler = (Vector((0, 0, 1)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
        bpy.context.view_layer.update()
        widths = []
        for depth in (.13, .15):
            xs = [world_to_camera_view(scene, camera, Vector((x, y, 1))).x
                  for x in (-.22, .22) for y in (-depth, depth)]
            widths.append(round((max(xs) - min(xs)) * 1000, 2))
        check(widths == expected, f'Unexpected projected span: {widths}')
        print('PROJECTION', position, widths, 'px')


def drape():
    n = 9
    swatch = surface('Swatch', [(i * .05, j * .05, 1) for j in range(n) for i in range(n)],
                     [(p, p + 1, p + n + 1, p + n) for p in range(n * (n - 1)) if p % n != n - 1])
    pins = swatch.vertex_groups.new(name='Pinned')
    pins.add(list(range(n)), 1.0, 'REPLACE')
    cloth = swatch.modifiers.new('Drape', 'CLOTH')
    cloth.settings.vertex_group_mass = pins.name
    cloth.point_cache.use_disk_cache = False
    for frame in range(1, 13):
        bpy.context.scene.frame_set(frame)
        z = [v.co.z for v in evaluated(swatch).vertices]
        error = max(abs(h - 1) for h in z[:n])
        drop = 1 - z[-5]
        check(error < .001, 'Pin moved vertically')
        if frame == 1:
            check(abs(drop) < .001, 'Swatch did not start flat')
        if frame in (1, 6, 12):
            print('DRAPE', frame, 'pin Z error', error, 'free midpoint drop', drop)
    check(drop > .05, 'Free edge did not drop')


if __name__ == '__main__':
    check(bpy.app.background and not bpy.data.filepath and not bpy.data.is_dirty,
          'Run only in a fresh Blender background process, without a scene file')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    seam()
    projection()
    drape()
    print('HUMAN_CHECKS_OK', bpy.app.version_string)
