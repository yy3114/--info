# Blender headless: build a gift model and render a transparent PNG (with soft shadow) for the website.
# usage: blender -b --python gifts.py -- <cocoa|cake|house> <out.png> [samples]
import bpy, math, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
KIND, OUT = argv[0], argv[1]
SAMPLES = int(argv[2]) if len(argv) > 2 else 96

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def mat(name, color, rough=0.5, metal=0.0, sss=0.0, emit=None, strength=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat: b.inputs["Coat Weight"].default_value = coat
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.3, 0.15, 0.1)
        b.inputs["Subsurface Scale"].default_value = 0.05
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m

def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

def put(o, m, smooth=True):
    o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    return o

def bevel(o, w=0.02, seg=3):
    md = o.modifiers.new("bv", "BEVEL"); md.width = w; md.segments = seg; md.limit_method = "ANGLE"
    return o

def subsurf(o, lv=2):
    md = o.modifiers.new("ss", "SUBSURF"); md.levels = lv; md.render_levels = lv
    return o

def cyl(r, d, loc, verts=64, **kw):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=loc, vertices=verts, **kw); return bpy.context.object

def sph(r, loc, **kw):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=32, ring_count=16, **kw); return bpy.context.object

def cube(size, loc, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object
    o.scale = size; bpy.ops.object.transform_apply(scale=True); return o

def boolean(a, b, op="DIFFERENCE"):
    md = a.modifiers.new("bo", "BOOLEAN"); md.object = b; md.operation = op; md.solver = "EXACT"
    bpy.context.view_layer.objects.active = a; bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.data.objects.remove(b, do_unlink=True)

# ---------------------------------------------------------------- models
def cocoa():
    red = mat("mug", srgb("#c8202c"), 0.18, coat=0.6)
    inner = mat("inner", srgb("#f4ece2"), 0.25)
    choc = mat("cocoa", srgb("#4a2412"), 0.15, coat=0.3)
    mallow = mat("mallow", srgb("#fff8f0"), 0.7, sss=0.4)
    pink = mat("mallowp", srgb("#ffd3e2"), 0.7, sss=0.4)
    stripe = mat("stripe", srgb("#ffffff"), 0.3)
    m = cyl(0.5, 1.0, (0, 0, 0.5)); put(m, red)
    hole = cyl(0.43, 1.0, (0, 0, 0.58)); boolean(m, hole)
    bevel(m, 0.025, 4)
    # inside wall colour: thin cylinder slightly smaller than hole
    c = cyl(0.429, 0.04, (0, 0, 0.86)); put(c, choc)
    # handle
    bpy.ops.mesh.primitive_torus_add(major_radius=0.24, minor_radius=0.065, location=(0.52, 0, 0.5), rotation=(math.pi / 2, 0, 0))
    h = bpy.context.object; put(h, red)
    cut = cube((0.4, 0.4, 0.8), (0.25, 0, 0.5)); boolean(h, cut)
    # white snowflake-ish stripe band
    band = cyl(0.503, 0.05, (0, 0, 0.42)); put(band, stripe)
    hole2 = cyl(0.48, 0.2, (0, 0, 0.42)); boolean(band, hole2)
    # marshmallows
    for (x, y, z, rz, mm) in [(-0.15, 0.08, 0.92, 0.3, mallow), (0.12, -0.1, 0.93, 0.9, pink), (0.05, 0.2, 0.9, 0.1, mallow), (-0.05, -0.22, 0.89, 1.4, mallow)]:
        o = cube((0.17, 0.17, 0.14), (x, y, z), (0.3, 0.2, rz)); put(o, mm); bevel(o, 0.04, 4)
    return 1.15  # framing height

def cake():
    cream = mat("cream", srgb("#fff6ec"), 0.45, sss=0.3)
    sponge = mat("sponge", srgb("#f2c98a"), 0.8)
    jam = mat("jam", srgb("#e94a6a"), 0.3, sss=0.2)
    straw = mat("straw", srgb("#d8162a"), 0.22, coat=0.5, sss=0.2)
    leaf = mat("leaf", srgb("#2f9a44"), 0.5)
    candle = mat("candle", srgb("#5aa9ff"), 0.35, coat=0.3)
    flame = mat("flame", srgb("#ffb02e"), 0.5, emit=srgb("#ffb02e"), strength=12)
    plate = mat("plate", srgb("#ffffff"), 0.2, coat=0.5)
    p = cyl(0.78, 0.05, (0, 0, 0.025)); put(p, plate); bevel(p, 0.02, 3)
    b = cyl(0.6, 0.5, (0, 0, 0.3)); put(b, cream); bevel(b, 0.06, 5)
    j = cyl(0.604, 0.06, (0, 0, 0.28)); put(j, jam)
    # piped cream dollops on rim
    n = 14
    for i in range(n):
        a = 2 * math.pi * i / n
        d = sph(0.085, (0.5 * math.cos(a), 0.5 * math.sin(a), 0.57)); d.scale = (1, 1, 0.8); put(d, cream)
    # strawberries
    for i, a in enumerate([0.3, 2.4, 4.4]):
        x, y = 0.25 * math.cos(a), 0.25 * math.sin(a)
        s = sph(0.12, (x, y, 0.66)); s.scale = (1, 1, 1.25); put(s, straw)
        bpy.ops.mesh.primitive_cone_add(radius1=0.09, radius2=0, depth=0.05, vertices=7, location=(x, y, 0.8)); put(bpy.context.object, leaf)
    c = cyl(0.035, 0.36, (0, 0, 0.73)); put(c, candle)
    f = sph(0.045, (0, 0, 0.96)); f.scale = (1, 1, 1.9); put(f, flame)
    return 1.0

def house():
    ging = mat("ginger", srgb("#a0571f"), 0.75)
    roof = mat("roof", srgb("#7a3d16"), 0.7)
    icing = mat("icing", srgb("#ffffff"), 0.35, sss=0.3)
    win = mat("win", srgb("#ffd76a"), 0.4, emit=srgb("#ffc04a"), strength=2.5)
    door = mat("door", srgb("#6b3a17"), 0.6)
    candy_r = mat("cr", srgb("#e63946"), 0.2, coat=0.6)
    candy_g = mat("cg", srgb("#2fb36b"), 0.2, coat=0.6)
    candy_y = mat("cy", srgb("#f3c45a"), 0.2, coat=0.6)
    W, D, H = 1.0, 0.8, 0.62
    body = cube((W, D, H), (0, 0, H / 2)); put(body, ging, False); bevel(body, 0.03, 3)
    # gable triangles (front/back)
    import bmesh
    for yy in (D / 2, -D / 2):
        me = bpy.data.meshes.new("gable"); bm = bmesh.new()
        vs = [bm.verts.new(v) for v in [(-W / 2, 0, H), (W / 2, 0, H), (0, 0, H + 0.42)]]
        bm.faces.new(vs); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("gable", me); sc.collection.objects.link(o); o.location.y = yy
        sol = o.modifiers.new("so", "SOLIDIFY"); sol.thickness = 0.06
        o.data.materials.append(ging)
    # roof slabs
    ang = math.atan2(0.42, W / 2); L = math.hypot(0.42, W / 2) + 0.12
    for s in (-1, 1):
        r = cube((L, D + 0.16, 0.07), (s * W / 4, 0, H + 0.21 + 0.03), (0, s * ang, 0)); put(r, roof, False); bevel(r, 0.02, 3)
        # icing scallops along roof eave
        for k in range(7):
            yy = -D / 2 - 0.05 + k * (D + 0.1) / 6
            e = sph(0.05, (s * (W / 2 + 0.06), yy, H - 0.01)); put(e, icing)
    # ridge icing
    bpy.ops.mesh.primitive_cylinder_add(radius=0.045, depth=D + 0.2, location=(0, 0, H + 0.44), rotation=(math.pi / 2, 0, 0), vertices=24)
    put(bpy.context.object, icing)
    # gable edge icing (front)
    for s in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=L - 0.05, vertices=16,
            location=(s * W / 4 * 1.02, D / 2 + 0.09, H + 0.25), rotation=(0, math.pi / 2 + s * ang, 0)); put(bpy.context.object, icing)
    # door & windows on front face (y = +D/2)
    dd = cube((0.24, 0.04, 0.36), (0, D / 2 + 0.01, 0.18)); put(dd, door, False); bevel(dd, 0.05, 4)
    kb = sph(0.022, (0.07, D / 2 + 0.04, 0.17)); put(kb, candy_y)
    for x in (-0.32, 0.32):
        w = cube((0.18, 0.04, 0.16), (x, D / 2 + 0.01, 0.38)); put(w, win, False)
        f = cube((0.22, 0.03, 0.2), (x, D / 2 + 0.005, 0.38)); put(f, icing, False)
    # side window
    w = cube((0.04, 0.2, 0.16), (W / 2 + 0.01, 0, 0.38)); put(w, win, False)
    f = cube((0.03, 0.24, 0.2), (W / 2 + 0.005, 0, 0.38)); put(f, icing, False)
    # candy buttons
    for (x, z, m) in [(0, 0.82, candy_r), (-0.42, 0.1, candy_g), (0.42, 0.1, candy_y), (-0.2, 0.62, candy_g), (0.2, 0.62, candy_y)]:
        o = sph(0.045, (x, D / 2 + 0.03, z)); o.scale = (1, 0.6, 1); put(o, m)
    return 1.2

import os
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "models2.py")).read())
MODELS3 = {}
if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "models3.py")):
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "models3.py")).read())
MODELS_ICONS = {}
if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons.py")):
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons.py")).read())
h = {"cocoa": cocoa, "cake": cake, "house": house, **MODELS2, **MODELS3, **MODELS_ICONS}[KIND]()

# ---------------------------------------------------------------- shadow catcher floor
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, 0)); fl = bpy.context.object
fl.is_shadow_catcher = True

# ---------------------------------------------------------------- lights (warm living room)
def area(loc, energy, size, color):
    bpy.ops.object.light_add(type="AREA", location=loc); l = bpy.context.object
    l.data.energy = energy; l.data.size = size; l.data.color = color
    l.rotation_euler = (Vector((0, 0, h / 2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
area((-2.2, 2.0, 3.2), 420, 2.2, (1.0, 0.86, 0.68))   # key, warm, upper-left-front
area((2.6, 1.2, 1.6), 140, 2.5, (1.0, 0.93, 0.85))    # fill right
area((0.5, -2.6, 2.4), 260, 1.6, (1.0, 0.78, 0.5))    # warm rim from the tree lights behind
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.42, 0.3, 0.2, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.35

# ---------------------------------------------------------------- camera: same slightly-from-above view as the table photo
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 70
el, az, dist = math.radians(22), math.radians(28), 3.9 * max(h, 1.1)
tgt = Vector((0, 0, h * 0.45))
cam.location = tgt + Vector((math.sin(-az) * math.cos(el) * dist, math.cos(-az) * math.cos(el) * dist, math.sin(el) * dist))
# camera looks from +Y toward the front faces (models face +Y)
cam.location = Vector((tgt.x + dist * math.cos(el) * math.sin(az), tgt.y + dist * math.cos(el) * math.cos(az), tgt.z + dist * math.sin(el)))
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()

# ---------------------------------------------------------------- render
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = False   # this Blender build has no OpenImageDenoise
sc.cycles.use_adaptive_sampling = True
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = int(os.environ.get("GRES", "480"))
if os.environ.get("VT") == "std":   # icons: Standard view for punchier colours
    sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "Medium High Contrast"
else:
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("RENDERED", OUT)
