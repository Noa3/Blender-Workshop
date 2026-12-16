import bpy, bmesh
from math import cos, sin, tau, isclose
mesh = bmesh.new()
prev = []
for z, width, front, back in [(0, .4, -.9, -.3), (.4, .9, -1, .4), (1, 1.4, -.8, .8), (1.6, 1, -.6, .6)]:
    ring = [mesh.verts.new((width/2*cos(tau*i/16), (front+back)/2+(back-front)/2*sin(tau*i/16), z)) for i in range(16)]
    for i in range(len(prev)):
        mesh.faces.new((prev[i-1],prev[i],ring[i],ring[i-1]))
    xs, ys = [v.co.x for v in ring], [v.co.y for v in ring]
    assert all(isclose(a,b,abs_tol=1e-6) for a,b in zip((max(xs)-min(xs),min(ys),max(ys)),(width,front,back)))
    prev = ring
assert len(mesh.faces)==48 and sum(e.is_boundary for e in mesh.edges)==32
print('RING_CHECK',bpy.app.version_string,len(mesh.faces),'quads; widths and depths passed')
mesh.free()