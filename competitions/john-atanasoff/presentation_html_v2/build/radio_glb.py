"""Export the procedurally built radio from the watch room as a web GLB (presentation copy only).
Read-only on the .blend: nothing is saved, the game's own assets are never written.
  tools/bl projects/games/last_light/blender/last_light_v078.blend -P radio_glb.py -- OUTDIR

V2 fix (bottom of the radio was missing in V1):
V1 cut the radio out of the merged room meshes by deleting every vertex outside a world box whose floor
(z 20.786) sat 6 mm above the case's base (z 20.780). That deleted the case's 12 base vertices and with
them the bottom face and the lower chamfer strip, so the radio was open underneath.
V2 keeps whole connected parts instead: a part (bmesh island) is kept when it lies entirely inside the
box grown by a small margin. Closed parts stay closed; parts that only cross the box (desk top, chart,
cables) are dropped instead of being sliced open."""
import bpy, bmesh, sys
from mathutils import Vector

out = sys.argv[sys.argv.index("--") + 1]
LO = Vector((-0.672, 2.58, 20.786))
HI = Vector((-0.02, 3.05, 21.20))
M = 0.012                                   # margin: the case base sits 6 mm under LO.z
LOm, HIm = LO - Vector((M, M, M)), HI + Vector((M, M, M))
inside = lambda p, lo, hi: all(lo[i] <= p[i] <= hi[i] for i in range(3))

sc = bpy.context.scene
iso = bpy.data.collections.new("RADIO_ISO")
sc.collection.children.link(iso)
dg = bpy.context.evaluated_depsgraph_get()


def islands(bm):
    seen, out_ = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, isl = [f], []
        seen.add(f.index)
        while stack:
            g = stack.pop(); isl.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index); stack.append(h)
        out_.append(isl)
    return out_


n = 0
for o in list(bpy.data.objects):
    if o.type != 'MESH' or o.name.startswith(("COL_", "UCX_")):
        continue
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    mw = o.matrix_world.copy()
    if not any(inside(mw @ v.co, LO, HI) for v in me.vertices):
        ev.to_mesh_clear(); continue
    bm = bmesh.new(); bm.from_mesh(me); ev.to_mesh_clear()
    bm.transform(mw)
    bm.faces.ensure_lookup_table(); bm.faces.index_update()
    keep = set()
    for isl in islands(bm):
        vs = {v for f in isl for v in f.verts}
        if all(inside(v.co, LOm, HIm) for v in vs) and any(inside(v.co, LO, HI) for v in vs):
            keep.update(f.index for f in isl)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    if not bm.faces:
        bm.free(); continue
    nm = bpy.data.meshes.new(o.name + "_iso")
    bm.to_mesh(nm); bm.free()
    for m in o.data.materials:
        nm.materials.append(m)
    no = bpy.data.objects.new(o.name + "_iso", nm)
    iso.objects.link(no); n += 1
print("ISO objects", n)

# open-edge audit: a closed case has no boundary edges on its base
for o in iso.objects:
    bm = bmesh.new(); bm.from_mesh(o.data)
    boundary = sum(1 for e in bm.edges if e.is_boundary)
    zmin = min(v.co.z for v in bm.verts)
    print("PART", o.name, "faces", len(bm.faces), "boundary_edges", boundary, "zmin", round(zmin, 4))
    bm.free()

# centre on the origin, base at z=0, for the web viewer
pts = [o.matrix_world @ Vector(c) for o in iso.objects for c in o.bound_box]
mn = Vector([min(p[i] for p in pts) for i in range(3)]); mx = Vector([max(p[i] for p in pts) for i in range(3)])
off = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
from mathutils import Matrix
for o in iso.objects:
    o.data.transform(Matrix.Translation(-off))
bpy.ops.object.select_all(action="DESELECT")
for o in iso.objects:
    o.select_set(True)
bpy.context.view_layer.objects.active = iso.objects[0]
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in iso.objects)
print("TRIS", tris, "SIZE", tuple(round(v, 3) for v in (mx - mn)))
bpy.ops.export_scene.gltf(filepath=out + "/radio.glb", export_format="GLB", use_selection=True,
    export_image_format="JPEG", export_jpeg_quality=88, export_apply=True, export_yup=True)
print("WROTE", out + "/radio.glb")
