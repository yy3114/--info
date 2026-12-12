# Detailed prize models, v3 (exec'd inside gifts.py after models2.py; overrides the earlier, simpler models).
# Helpers from gifts.py / models2.py: mat, srgb, put, bevel, subsurf, cyl, sph, cube, boolean, stripe_mat, tube, group, sc, math, bpy, Vector
import random, os, tempfile
from PIL import Image as PImage, ImageDraw as PDraw, ImageFilter as PFilter

TEX = tempfile.mkdtemp()

def nodes(m):
    nt = m.node_tree; return nt.nodes, nt.links, nt.nodes["Principled BSDF"]

def add_bump(m, scale=40.0, strength=0.3, kind="noise", distance=0.01, detail=6.0, coords=None):
    N, L, B = nodes(m)
    if kind == "noise":
        t = N.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = scale; t.inputs["Detail"].default_value = detail; out = t.outputs["Fac"]
    elif kind == "edge":
        t = N.new("ShaderNodeTexVoronoi"); t.feature = "DISTANCE_TO_EDGE"; t.inputs["Scale"].default_value = scale; out = t.outputs["Distance"]
    elif kind == "dots":
        t = N.new("ShaderNodeTexVoronoi"); t.inputs["Scale"].default_value = scale; out = t.outputs["Distance"]
    else:  # wave rings around Z (piped / combed / knit look)
        t = N.new("ShaderNodeTexWave"); t.wave_type = "BANDS"; t.bands_direction = kind.split(":")[1] if ":" in kind else "Z"
        t.inputs["Scale"].default_value = scale; t.inputs["Distortion"].default_value = detail; out = t.outputs["Fac"]
    if coords:
        tc = N.new("ShaderNodeTexCoord"); L.new(tc.outputs[coords], t.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength; bp.inputs["Distance"].default_value = distance
    L.new(out, bp.inputs["Height"])
    if B.inputs["Normal"].is_linked: L.new(B.inputs["Normal"].links[0].from_socket, bp.inputs["Normal"])
    L.new(bp.outputs["Normal"], B.inputs["Normal"])
    return m

def add_colvar(m, c1, c2, scale=6.0, lo=0.35, hi=0.7, detail=4.0):
    N, L, B = nodes(m)
    t = N.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = scale; t.inputs["Detail"].default_value = detail
    cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements
    e[0].position = lo; e[0].color = (*c1, 1); e[1].position = hi; e[1].color = (*c2, 1)
    L.new(t.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], B.inputs["Base Color"])
    return m

def add_edge_dark(m, dark, lo=0.5, hi=0.58):
    """Darken convex edges (baked rims) using Cycles pointiness."""
    N, L, B = nodes(m)
    g = N.new("ShaderNodeNewGeometry")
    cr = N.new("ShaderNodeValToRGB"); e = cr.color_ramp.elements
    e[0].position = lo; e[0].color = (1, 1, 1, 1); e[1].position = hi; e[1].color = (*dark, 1)
    L.new(g.outputs["Pointiness"], cr.inputs["Fac"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
    if B.inputs["Base Color"].is_linked: L.new(B.inputs["Base Color"].links[0].from_socket, mx.inputs[6])
    else: mx.inputs[6].default_value = B.inputs["Base Color"].default_value
    L.new(cr.outputs["Color"], mx.inputs[7]); L.new(mx.outputs[2], B.inputs["Base Color"])
    return m

def add_dots(m, dot_color, scale=40.0, size=0.12):
    """Seeds / sprinkles: small dots of another colour (voronoi distance)."""
    N, L, B = nodes(m)
    t = N.new("ShaderNodeTexVoronoi"); t.inputs["Scale"].default_value = scale
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"; e = cr.color_ramp.elements
    e[0].position = 0.0; e[0].color = (*dot_color, 1); e[1].position = size; e[1].color = (0, 0, 0, 1)
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
    L.new(t.outputs["Distance"], cr.inputs["Fac"])
    inv = N.new("ShaderNodeMath"); inv.operation = "LESS_THAN"; inv.inputs[1].default_value = size
    L.new(t.outputs["Distance"], inv.inputs[0]); L.new(inv.outputs[0], mx.inputs[0])
    if B.inputs["Base Color"].is_linked: L.new(B.inputs["Base Color"].links[0].from_socket, mx.inputs[6])
    else: mx.inputs[6].default_value = B.inputs["Base Color"].default_value
    mx.inputs[7].default_value = (*dot_color, 1)
    L.new(mx.outputs[2], B.inputs["Base Color"])
    return m

def img_mat(name, path, rough=0.3, proj="FLAT", coords="Generated", mapping=None, coat=0.0, sss=0.0):
    m = mat(name, (1, 1, 1), rough, coat=coat, sss=sss); N, L, B = nodes(m)
    tx = N.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(path); tx.projection = proj; tx.extension = "REPEAT" if proj == "TUBE" else "EXTEND"
    tc = N.new("ShaderNodeTexCoord")
    if mapping:
        mp = N.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = mapping[0]; mp.inputs["Scale"].default_value = mapping[1]
        L.new(tc.outputs[coords], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], tx.inputs["Vector"])
    else:
        L.new(tc.outputs[coords], tx.inputs["Vector"])
    L.new(tx.outputs["Color"], B.inputs["Base Color"])
    return m

def ico(r, loc, sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, location=loc, subdivisions=sub); return bpy.context.object

def star_rosette(r, h, loc, m, pts=8, twist=1.6):
    """Piped whipped-cream star: star-section cone, twisted."""
    bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=0.0, depth=h, vertices=pts * 2, location=loc, end_fill_type="TRIFAN")
    o = bpy.context.object
    for i, v in enumerate(o.data.vertices):
        if i < pts * 2 and i % 2: v.co.x *= 0.62; v.co.y *= 0.62
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.subdivide(number_cuts=6); bpy.ops.object.mode_set(mode="OBJECT")
    tw = o.modifiers.new("tw", "SIMPLE_DEFORM"); tw.deform_method = "TWIST"; tw.angle = twist; tw.deform_axis = "Z"
    subsurf(o, 1); put(o, m)
    return o

def twisted_tier(r0, z0, h, m, tiers=3):
    """Soft-serve style swirl of whipped cream (stacked twisted star rings)."""
    objs = []
    for k in range(tiers):
        rr = r0 * (1 - k / (tiers + 0.6)); objs.append(star_rosette(rr, h * (1.0 - 0.1 * k), (0, 0, z0 + k * h * 0.42), m, pts=10, twist=2.2))
    return objs

def holly(loc, rot_z=0.0, s=1.0):
    leafm = add_bump(mat("holly", srgb("#1f7a3a"), 0.25, coat=0.7), 60, 0.15)
    berry = mat("berry", srgb("#d0102a"), 0.12, coat=1.0, sss=0.1)
    parts = []
    for a in (-0.55, 0.55, 1.6):
        l = sph(0.11, (0, 0, 0)); l.scale = (1.0, 0.42, 0.12)
        dp = l.modifiers.new("w", "DISPLACE"); t = bpy.data.textures.new("hw", "WOOD"); t.wood_type = "RINGS"; t.noise_scale = 0.08; dp.texture = t; dp.strength = 0.03
        put(l, leafm); bpy.context.view_layer.objects.active = l
        l.location = (0.1 * math.cos(a), 0.1 * math.sin(a), 0.01); l.rotation_euler = (0, 0, a); parts.append(l)
    for (x, y) in ((-0.025, 0.0), (0.025, 0.012), (0.0, -0.03)):
        b = sph(0.032, (x, y, 0.045)); put(b, berry); parts.append(b)
    return group(parts, loc, (0, 0, rot_z), s)

def bow(loc, rot, m, s=1.0):
    """Satin ribbon bow: two loops + two tails + knot."""
    parts = []
    for sx in (-1, 1):
        t = tube([(0, 0, 0), (sx * 0.08, 0, 0.07), (sx * 0.17, 0, 0.06), (sx * 0.16, 0, -0.02), (sx * 0.06, 0, -0.01), (0, 0, 0)], 0.022, m)
        t.data.bevel_depth = 0.0; t.data.extrude = 0.035; parts.append(t)
        t2 = tube([(0, 0, 0), (sx * 0.05, 0.0, -0.08), (sx * 0.09, 0.0, -0.16)], 0.0, m); t2.data.extrude = 0.03; parts.append(t2)
    k = sph(0.035, (0, 0, 0)); k.scale = (1, 0.8, 0.9); put(k, m); parts.append(k)
    for p in parts:
        if p.type == "CURVE": sol = p.modifiers.new("so", "SOLIDIFY"); sol.thickness = 0.006
    return group(parts, loc, rot, s)

# ================================================================ 巧克力豆餅乾
def cookies():
    dough = mat("dough", srgb("#c98a45"), 0.85)
    add_colvar(dough, srgb("#b06a2c"), srgb("#dba45e"), 9, 0.3, 0.75); add_edge_dark(dough, srgb("#8a4a1a"), 0.5, 0.6)
    add_bump(dough, 18, 0.45, "edge", 0.02); add_bump(dough, 90, 0.25, "noise", 0.004)
    chip = add_bump(mat("chip", srgb("#2e170a"), 0.32, coat=0.4), 70, 0.2)
    random.seed(3)
    def cookie(r, broken=False):
        c = cyl(r, 0.1, (0, 0, 0.05), verts=72); put(c, dough); bevel(c, 0.04, 5)
        d = c.modifiers.new("dp", "DISPLACE"); t = bpy.data.textures.new("n", "CLOUDS"); t.noise_scale = 0.09; d.texture = t; d.strength = 0.035
        ss = c.modifiers.new("ss", "SUBSURF"); ss.levels = ss.render_levels = 2
        parts = [c]
        for k in range(13):
            a = random.random() * 6.283; rr = r * 0.85 * math.sqrt(random.random())
            s = ico(0.028 + random.random() * 0.018, (rr * math.cos(a), rr * math.sin(a), 0.098), 1)
            s.scale = (1 + random.random() * 0.4, 1 + random.random() * 0.3, 0.7); s.rotation_euler = (random.random(), random.random(), random.random())
            put(s, chip, False); bevel(s, 0.006, 2); parts.append(s)
        if broken:
            cutter = cube((r * 2.2, r * 2.2, 0.6), (r * 1.08, 0, 0.05), (0, 0, 0.35))
            dc = cutter.modifiers.new("dp", "DISPLACE"); t2 = bpy.data.textures.new("nb", "CLOUDS"); t2.noise_scale = 0.05; dc.texture = t2; dc.strength = 0.06
            bpy.ops.object.select_all(action="DESELECT")
            for p in parts:
                md = p.modifiers.new("bo", "BOOLEAN"); md.object = cutter; md.solver = "EXACT"
            cutter.hide_render = True
        return parts
    # a little stack on the left, two flat in front, one broken half leaning on the stack, crumbs
    group(cookie(0.34), (-0.3, -0.02, 0.0), (0, 0, 0.3))
    group(cookie(0.33), (-0.28, 0.0, 0.11), (0.03, -0.02, 1.4))
    group(cookie(0.32), (-0.31, 0.03, 0.22), (-0.02, 0.03, 2.5))
    group(cookie(0.33), (0.36, -0.12, 0.0), (0, 0, 0.9))
    group(cookie(0.31), (0.12, 0.32, 0.0), (0, 0, 2.2))
    group(cookie(0.32, broken=True), (0.18, 0.08, 0.17), (0.0, -0.95, 3.4))
    for k in range(14):
        a = random.random() * 6.283; rr = 0.35 + random.random() * 0.35
        o = ico(0.012 + random.random() * 0.02, (0.15 + rr * math.cos(a) * 0.8, -0.1 + rr * math.sin(a) * 0.6, 0.01), 1)
        o.scale.z = 0.6; put(o, dough if k % 3 else chip, False)
    return 1.0

# ================================================================ 繽紛糖果 (+ 棒棒糖)
def candies():
    cols = ["#e63946", "#2fb36b", "#f3c45a", "#3d8bff", "#ff7aa8", "#9b5de5"]
    pos = [(-0.42, 0.18, 0.12, 0.4), (0.0, 0.34, 0.12, -0.3), (0.44, 0.16, 0.12, 0.9), (-0.24, -0.2, 0.12, -0.8), (0.26, -0.22, 0.12, 0.2), (0.02, 0.04, 0.31, 1.3)]
    for c, (x, y, z, rz) in zip(cols, pos):
        wrap = mat("cd" + c, srgb(c), 0.08, coat=1.0)
        add_bump(wrap, 26, 0.35, "wave:X", 0.01, 1.5)      # crinkled pleats on the twists
        add_bump(wrap, 120, 0.12, "noise", 0.002)
        body = stripe_mat("cw" + c, srgb(c), srgb("#ffffff"), scale=12, rough=0.08, rot=(0, 0.9, 0)); nodes(body)[2].inputs["Coat Weight"].default_value = 1.0
        b = sph(0.13, (0, 0, 0)); b.scale = (1.3, 1, 1); put(b, body); subsurf(b, 1)
        parts = [b]
        for s in (-1, 1):
            bpy.ops.mesh.primitive_cone_add(radius1=0.105, radius2=0.022, depth=0.09, vertices=40, location=(s * 0.205, 0, 0), rotation=(0, s * math.pi / 2, 0))
            k = bpy.context.object; put(k, wrap); parts.append(k)
            bpy.ops.mesh.primitive_cone_add(radius1=0.022, radius2=0.13, depth=0.12, vertices=28, location=(s * 0.305, 0, 0), rotation=(0, s * math.pi / 2, 0), end_fill_type="NOTHING")
            k = bpy.context.object; k.scale = (1, 0.42, 1)
            for i, v in enumerate(k.data.vertices):
                if v.co.z > 0: v.co.x *= 1.0 + 0.18 * math.sin(i * 2.7); v.co.y *= 1.0 + 0.18 * math.cos(i * 1.9)
            sol = k.modifiers.new("so", "SOLIDIFY"); sol.thickness = 0.006
            put(k, wrap); parts.append(k)
        group(parts, (x, y, z), (0, 0, rz))
    # swirl lollipop lying in front
    lm = mat("lolli", srgb("#ffffff"), 0.08, coat=1.0); N, L, B = nodes(lm)
    tc = N.new("ShaderNodeTexCoord"); gr = N.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    at = N.new("ShaderNodeMath"); at.operation = "ARCTAN2"; L.new(sep.outputs[1], at.inputs[0]); L.new(sep.outputs[0], at.inputs[1])
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L.new(tc.outputs["Object"], ln.inputs[0])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 38.0; L.new(ln.outputs["Value"], mul.inputs[0])
    add = N.new("ShaderNodeMath"); L.new(mul.outputs[0], add.inputs[0]); L.new(at.outputs[0], add.inputs[1])
    sn = N.new("ShaderNodeMath"); sn.operation = "SINE"; L.new(add.outputs[0], sn.inputs[0])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"
    cr.color_ramp.elements[0].color = (*srgb("#e63946"), 1); cr.color_ramp.elements[1].position = 0.5; cr.color_ramp.elements[1].color = (1, 1, 1, 1)
    L.new(sn.outputs[0], cr.inputs["Fac"]); L.new(cr.outputs["Color"], B.inputs["Base Color"])
    disc = cyl(0.19, 0.07, (0, 0, 0), verts=64); put(disc, lm); bevel(disc, 0.03, 5)
    stick = cyl(0.018, 0.5, (0, -0.42, 0), verts=16, rotation=(math.pi / 2, 0, 0)); put(stick, mat("stick", srgb("#f7f2e8"), 0.6))
    group([disc, stick], (-0.05, -0.34, 0.04), (0.05, 0, 1.25))
    return 1.0

# ================================================================ 拐杖糖（緞帶綁成一束）
def canes():
    ribbon = mat("rib", srgb("#c8102e"), 0.3, coat=0.3); nodes(ribbon)[2].inputs["Sheen Weight"].default_value = 0.6
    def cane_mat(i, c2):
        m = mat("cane%d" % i, srgb("#ffffff"), 0.12, coat=1.0); N, L, B = nodes(m)
        tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0.0, 0.0, 0.7)
        wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"; wv.inputs["Scale"].default_value = 4.0; wv.inputs["Distortion"].default_value = 0
        cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"; e = cr.color_ramp.elements
        e[0].position = 0.0; e[0].color = (*srgb(c2), 1); e[1].position = 0.34; e[1].color = (1, 1, 1, 1)
        e4 = cr.color_ramp.elements.new(0.58); e4.color = (*srgb("#2fb36b" if c2 != "#2fb36b" else "#d62839"), 1)
        e5 = cr.color_ramp.elements.new(0.66); e5.color = (1, 1, 1, 1)
        L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], wv.inputs["Vector"])
        L.new(wv.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], B.inputs["Base Color"])
        return m
    pts = [(-0.62, 0, 0), (-0.2, 0, 0), (0.25, 0, 0), (0.43, 0, 0), (0.56, 0.11, 0), (0.52, 0.24, 0), (0.39, 0.3, 0), (0.29, 0.29, 0)]
    # three canes fanned, lying on the table, tied together near the middle
    for i, (rz, c2, z, dy) in enumerate([(-0.16, "#d62839", 0.06, -0.06), (0.02, "#2fb36b", 0.17, 0.0), (0.18, "#d62839", 0.06, 0.07)]):
        t = tube(pts, 0.058, cane_mat(i, c2)); t.data.bevel_resolution = 8
        group([t], (0, dy, z), (0, 0, rz))
    band = cyl(0.15, 0.07, (0, 0, 0), verts=64); band.scale = (0.8, 1.15, 1); put(band, ribbon)
    hole = cyl(0.13, 0.3, (0, 0, 0), verts=64); hole.scale = (0.75, 1.1, 1); boolean(band, hole)
    group([band], (-0.12, 0.0, 0.1), (0, math.pi / 2, 0))
    bow((-0.12, 0.05, 0.26), (math.pi / 2 - 0.35, 0, 0), ribbon, 1.3)
    holly((-0.35, 0.42, 0.0), 0.6, 1.2)
    return 0.7

# ================================================================ 熱拿鐵（拉花、湯匙、餅乾）
def _latte_tex():
    S = 768; im = PImage.new("RGB", (S, S), (150, 92, 48)); d = PDraw.Draw(im)
    for r in range(S // 2, 0, -4):  # crema: darker towards the rim
        t = r / (S / 2); c = (int(176 - 60 * t ** 3), int(116 - 46 * t ** 3), int(66 - 28 * t ** 3)); d.ellipse((S / 2 - r, S / 2 - r, S / 2 + r, S / 2 + r), fill=c)
    art = PImage.new("L", (S, S), 0); da = PDraw.Draw(art)
    def heart(cx, cy, sz):
        pts = []
        for k in range(200):
            t = 2 * math.pi * k / 200
            x = 16 * math.sin(t) ** 3; y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            pts.append((cx + x * sz, cy - y * sz))
        return pts
    # tulip: stacked hearts, each cut by the next (milk pushed through)
    for i, (cy, sz) in enumerate([(470, 13.5), (380, 10.5), (310, 8.0), (258, 5.6)]):
        da.polygon(heart(S / 2, cy, sz), fill=255)
        if i < 3: da.polygon(heart(S / 2, cy - 34 - i * 6, sz * 0.82), fill=0)
    da.line((S / 2, 170, S / 2, 640), fill=0, width=10)
    art = art.filter(PFilter.GaussianBlur(3))
    foam = PImage.new("RGB", (S, S), (255, 246, 230))
    im = PImage.composite(foam, im, art)
    p = os.path.join(TEX, "latte.png"); im.save(p); return p

def latte():
    porc = mat("porc", srgb("#ffffff"), 0.08, coat=0.9)
    rim = mat("rimg", srgb("#d9a441"), 0.2, metal=1.0)
    steel = mat("steel", srgb("#d8d8dc"), 0.12, metal=1.0)
    s = cyl(0.66, 0.05, (0, 0, 0.025), verts=96); put(s, porc); bevel(s, 0.02, 4)
    sr = cyl(0.36, 0.06, (0, 0, 0.055), verts=96); put(sr, porc); bevel(sr, 0.025, 4)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.645, minor_radius=0.012, location=(0, 0, 0.05), major_segments=96); put(bpy.context.object, rim)
    bpy.ops.mesh.primitive_cone_add(radius1=0.29, radius2=0.45, depth=0.5, vertices=96, location=(0, 0, 0.34)); cup = bpy.context.object; put(cup, porc)
    bpy.ops.mesh.primitive_cone_add(radius1=0.26, radius2=0.42, depth=0.5, vertices=96, location=(0, 0, 0.38)); boolean(cup, bpy.context.object); bevel(cup, 0.015, 4)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.446, minor_radius=0.008, location=(0, 0, 0.585), major_segments=96); put(bpy.context.object, rim)
    surf = cyl(0.415, 0.02, (0, 0, 0.54), verts=96); put(surf, img_mat("art", _latte_tex(), 0.45, sss=0.15)); surf.rotation_euler.z = -0.5
    add_bump(surf.data.materials[0], 160, 0.08, "noise", 0.002)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.15, minor_radius=0.038, location=(0.47, 0, 0.37), rotation=(math.pi / 2, 0, 0)); hd = bpy.context.object; put(hd, porc)
    hd.scale.z = 1.15; boolean(hd, cube((0.3, 0.3, 0.6), (0.3, 0, 0.37)))
    # spoon on the saucer
    bowl = sph(0.07, (0, 0, 0)); bowl.scale = (1.5, 1, 0.25); put(bowl, steel)
    hdl = cube((0.36, 0.035, 0.012), (0.26, 0, 0.012)); put(hdl, steel, False); bevel(hdl, 0.008, 3)
    group([bowl, hdl], (-0.42, 0.28, 0.075), (0, 0.03, -0.75))
    # heart cookie leaning on the saucer
    ck = mat("hck", srgb("#d39a52"), 0.8); add_edge_dark(ck, srgb("#9a5a22")); add_bump(ck, 70, 0.2)
    ic = mat("hic", srgb("#e63946"), 0.35, sss=0.2)
    import bmesh
    me = bpy.data.meshes.new("hrt"); bm = bmesh.new(); vs = []
    for k in range(48):
        t = 2 * math.pi * k / 48; x = 16 * math.sin(t) ** 3; y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        vs.append(bm.verts.new((x * 0.011, y * 0.011, 0)))
    bm.faces.new(vs); bm.to_mesh(me); bm.free()
    h = bpy.data.objects.new("hrt", me); sc.collection.objects.link(h); sol = h.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.04
    bv = h.modifiers.new("b", "BEVEL"); bv.width = 0.012; bv.segments = 3; put(h, ck)
    h2 = h.copy(); h2.data = h.data.copy(); sc.collection.objects.link(h2); h2.scale = (0.8, 0.8, 1); h2.location.z = 0.04
    h2.data.materials.clear(); h2.data.materials.append(ic)
    group([h, h2], (0.52, 0.42, 0.12), (1.2, 0, -0.35))
    return 0.85

# ================================================================ 薑餅人（糖霜線條、領結、腮紅）
def gmen():
    ging = mat("gm", srgb("#a95f25"), 0.78); add_colvar(ging, srgb("#9a5220"), srgb("#bd7333"), 12)
    add_edge_dark(ging, srgb("#6e3510"), 0.5, 0.57); add_bump(ging, 110, 0.35, "noise", 0.003); add_bump(ging, 22, 0.12, "noise", 0.01)
    icing = mat("ic", srgb("#ffffff"), 0.35, sss=0.3)
    cheek = mat("ck", srgb("#ff8fa3"), 0.6)
    gum = [mat("g1", srgb("#e63946"), 0.15, coat=0.8, sss=0.3), mat("g2", srgb("#2fb36b"), 0.15, coat=0.8, sss=0.3), mat("g3", srgb("#f3c45a"), 0.15, coat=0.8, sss=0.3)]
    tie = mat("tie", srgb("#d62839"), 0.3, coat=0.5)
    def zig(x0, z0, x1, z1, y, n=5, amp=0.025):
        pts = []
        for k in range(n * 2 + 1):
            t = k / (n * 2); x = x0 + (x1 - x0) * t; z = z0 + (z1 - z0) * t
            dx, dz = -(z1 - z0), (x1 - x0); ln = math.hypot(dx, dz) or 1
            o = amp * (1 if k % 2 else -1) * (k not in (0, n * 2))
            pts.append((x + dx / ln * o, y, z + dz / ln * o))
        return tube(pts, 0.011, icing, 6)
    def man(scale, loc, rz, tie_col):
        parts = []
        def blob(co, r, sz):
            o = sph(r, co); o.scale = sz; put(o, ging); subsurf(o, 2); parts.append(o)
        blob((0, 0, 0.8), 0.2, (0.88, 0.4, 0.88))
        blob((0, 0, 0.47), 0.22, (0.84, 0.4, 1.05))
        for s in (-1, 1):
            blob((s * 0.25, 0, 0.57), 0.12, (1.5, 0.4, 0.6))
            blob((s * 0.12, 0, 0.16), 0.12, (0.64, 0.4, 1.6))
        y = 0.083
        for x in (-0.065, 0.065):
            e = sph(0.024, (x, y, 0.845)); e.scale.y = 0.6; put(e, icing); parts.append(e)
            c = sph(0.03, (x * 1.55, y - 0.004, 0.77)); c.scale = (1, 0.3, 0.75); put(c, cheek); parts.append(c)
        parts.append(tube([(-0.06, y, 0.765), (-0.03, y + 0.004, 0.735), (0.0, y + 0.004, 0.728), (0.03, y + 0.004, 0.735), (0.06, y, 0.765)], 0.011, icing, 10))
        for s in (-1, 1):   # wrist & ankle squiggles
            parts.append(zig(s * 0.33, 0.62, s * 0.33, 0.52, 0.045, 3, 0.02))
            parts.append(zig(s * 0.06 + s * 0.07, 0.08, s * 0.06 + s * 0.11, 0.06, 0.05, 3, 0.02) if False else zig(s * 0.07, 0.07, s * 0.17, 0.07, 0.05, 3, 0.018))
        for z, m in ((0.53, gum[0]), (0.44, gum[1]), (0.35, gum[2])):
            b = sph(0.032, (0, 0.08, z)); b.scale.y = 0.65; put(b, m); parts.append(b)
        for s in (-1, 1):  # bow tie
            bpy.ops.mesh.primitive_cone_add(radius1=0.045, radius2=0.008, depth=0.07, vertices=12, location=(s * 0.035, 0.085, 0.645), rotation=(0, -s * math.pi / 2, 0))
            o = bpy.context.object; o.scale.y = 0.45; put(o, tie_col); parts.append(o)
        k = sph(0.018, (0, 0.09, 0.645)); put(k, tie_col); parts.append(k)
        group(parts, loc, (0, 0, rz), scale)
    man(0.85, (-0.52, -0.05, 0), 0.35, tie)
    man(1.0, (0, 0.08, 0), 0.0, mat("tie2", srgb("#2fb36b"), 0.3, coat=0.5))
    man(0.85, (0.52, -0.05, 0), -0.35, mat("tie3", srgb("#3d6be0"), 0.3, coat=0.5))
    return 1.0

# ================================================================ 巧克力禮盒（紙模、金箔、緞帶蝴蝶結）
def chocbox():
    boxm = mat("bx", srgb("#7a1f2b"), 0.35, coat=0.4); add_bump(boxm, 200, 0.05)
    gold = mat("gold", srgb("#e6b84a"), 0.22, metal=1.0)
    satin = mat("satin", srgb("#d9a944"), 0.28, metal=0.6); nodes(satin)[2].inputs["Sheen Weight"].default_value = 0.5
    tray = mat("tray", srgb("#2a1208"), 0.4)
    cupm = add_bump(mat("cup", srgb("#5a2e14"), 0.45), 40, 0.5, "wave:X", 0.01, 0.0, "Object")
    dark = add_bump(mat("dark", srgb("#2e160a"), 0.22, coat=0.6), 140, 0.05)
    milk = add_bump(mat("milk", srgb("#6b3a1c"), 0.22, coat=0.6), 140, 0.05)
    white = add_bump(mat("whc", srgb("#f2e6cf"), 0.28, coat=0.5), 140, 0.05)
    drz = mat("drz", srgb("#f4e9d4"), 0.3)
    nut = add_bump(mat("nut", srgb("#a0642c"), 0.6), 60, 0.3)
    pinkd = mat("pk", srgb("#e56b8a"), 0.3)
    W, D = 1.1, 0.62
    b = cube((W, D, 0.16), (0, 0, 0.08)); put(b, boxm, False); bevel(b, 0.02, 3)
    boolean(b, cube((W - 0.08, D - 0.08, 0.2), (0, 0, 0.19))); bevel(b, 0.015, 2)
    t = cube((W - 0.08, D - 0.08, 0.02), (0, 0, 0.1)); put(t, tray, False)
    random.seed(11)
    kinds = ["dome_drz", "square_gold", "dome_nut", "heart", "square_swirl", "dome_white", "square_pink", "dome_gold"]
    for i in range(4):
        for j in range(2):
            x = -0.36 + i * 0.24; y = -0.12 + j * 0.24; kd = kinds[i * 2 + j]
            bpy.ops.mesh.primitive_cone_add(radius1=0.085, radius2=0.1, depth=0.07, vertices=40, location=(x, y, 0.145), end_fill_type="NGON")
            cu = bpy.context.object; put(cu, cupm)
            if kd.startswith("square"):
                c = cube((0.15, 0.15, 0.1), (x, y, 0.17)); bevel(c, 0.03, 4); put(c, milk if kd != "square_pink" else dark, False); subsurf(c, 1)
                top = 0.22
            elif kd == "heart":
                c = sph(0.08, (x, y, 0.17)); c.scale = (1, 0.9, 0.7); put(c, dark); top = 0.22
            else:
                c = sph(0.085, (x, y, 0.16)); c.scale.z = 0.78; put(c, white if kd == "dome_white" else (dark if (i + j) % 2 else milk)); top = 0.226
            if kd in ("dome_drz", "dome_white"):
                pts = [(x - 0.06 + 0.12 * k / 8, y + (0.03 if k % 2 else -0.03), top - 0.004 - 0.01 * abs(4 - k) / 4) for k in range(9)]
                tube(pts, 0.008, drz if kd == "dome_drz" else dark, 8)
            if kd in ("square_gold", "dome_gold"):
                for k in range(4):
                    f = cube((0.035, 0.03, 0.002), (x + random.uniform(-0.03, 0.03), y + random.uniform(-0.03, 0.03), top + 0.001), (random.uniform(-0.2, 0.2), random.uniform(-0.2, 0.2), random.random() * 3))
                    put(f, gold, False)
            if kd == "dome_nut":
                n = sph(0.035, (x, y, top + 0.01)); n.scale = (1, 0.85, 0.7); put(n, nut)
            if kd == "square_swirl":
                pts = [(x + 0.045 * math.cos(a) * (1 - a / 14), y + 0.045 * math.sin(a) * (1 - a / 14), top + 0.006) for a in [k * 0.6 for k in range(20)]]
                tube(pts, 0.008, drz, 6)
            if kd == "square_pink":
                for k in range(3): tube([(x - 0.06, y - 0.04 + k * 0.04, top + 0.004), (x + 0.06, y - 0.04 + k * 0.04, top + 0.004)], 0.007, pinkd, 4)
    # lid leaning behind, satin ribbon and a proper bow
    lid = cube((W + 0.04, 0.05, D + 0.04), (0, -D / 2 - 0.16, D / 2 + 0.02), (0.25, 0, 0)); put(lid, boxm, False); bevel(lid, 0.02, 3)
    r1 = cube((0.1, 0.06, D + 0.05), (0, -D / 2 - 0.148, D / 2 + 0.02), (0.25, 0, 0)); put(r1, satin, False)
    r2 = cube((W + 0.05, 0.06, 0.1), (0, -D / 2 - 0.148, D / 2 + 0.02), (0.25, 0, 0)); put(r2, satin, False)
    bow((0, -D / 2 - 0.1, D / 2 + 0.04), (math.pi / 2 + 0.25, 0, 0), satin, 1.4)
    return 0.9

# ================================================================ 棉花糖熱可可（雪花馬克杯、鮮奶油、拐杖糖）
def _mug_tex():
    Wt, Ht = 2048, 512; red = (200, 32, 44)
    im = PImage.new("RGB", (Wt, Ht), red); d = PDraw.Draw(im)
    for yy in (150, 362): d.rectangle((0, yy - 6, Wt, yy + 6), fill=(255, 255, 255))
    def flake(cx, cy, r):
        for k in range(6):
            a = k * math.pi / 3; x2, y2 = cx + r * math.cos(a), cy + r * math.sin(a)
            d.line((cx, cy, x2, y2), fill=(255, 255, 255), width=7)
            for f in (0.45, 0.7):
                bx, by = cx + r * f * math.cos(a), cy + r * f * math.sin(a)
                for s in (-1, 1):
                    d.line((bx, by, bx + r * 0.28 * math.cos(a + s * 0.8), by + r * 0.28 * math.sin(a + s * 0.8)), fill=(255, 255, 255), width=5)
        d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=(255, 255, 255))
    for k in range(8):
        flake(128 + k * 256, 256, 70 if k % 2 == 0 else 52)
        if k % 2: d.ellipse((128 + k * 256 - 128 - 6, 256 - 6, 128 + k * 256 - 128 + 6, 256 + 6), fill=(255, 255, 255))
    p = os.path.join(TEX, "mug.png"); im.save(p); return p

def cocoa():
    mug = img_mat("mug", _mug_tex(), 0.15, "TUBE", "Object", ((0, 0, -1), (1, 1, 2)), coat=0.7)
    red = mat("mugr", srgb("#c8202c"), 0.15, coat=0.7)
    choc = mat("cocoa", srgb("#4a2412"), 0.15, coat=0.3)
    cream = mat("cream", srgb("#fffaf2"), 0.55, sss=0.35)
    N, L, B = nodes(cream)   # cocoa-powder dusting on the cream
    t = N.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = 140; t.inputs["Detail"].default_value = 2
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"; e = cr.color_ramp.elements
    e[0].position = 0.0; e[0].color = (*srgb("#7a4422"), 1); e[1].position = 0.36; e[1].color = (*srgb("#fffaf2"), 1)
    L.new(t.outputs["Fac"], cr.inputs["Fac"]); L.new(cr.outputs["Color"], B.inputs["Base Color"])
    mallow = add_bump(mat("mallow", srgb("#fff8f0"), 0.75, sss=0.4), 90, 0.15)
    pink = add_bump(mat("mallowp", srgb("#ffd3e2"), 0.75, sss=0.4), 90, 0.15)
    m = cyl(0.5, 1.0, (0, 0, 0.5), verts=96); put(m, mug)
    boolean(m, cyl(0.44, 1.0, (0, 0, 0.58), verts=96)); bevel(m, 0.025, 4)
    c = cyl(0.439, 0.04, (0, 0, 0.84), verts=96); put(c, choc)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.24, minor_radius=0.07, location=(0.53, 0, 0.5), rotation=(math.pi / 2, 0, 0), major_segments=64)
    h = bpy.context.object; put(h, red); h.scale.z = 1.1; boolean(h, cube((0.4, 0.4, 0.9), (0.25, 0, 0.5)))
    twisted_tier(0.3, 0.92, 0.2, cream, 3)
    random.seed(7)
    for k in range(9):
        a = k * 2 * math.pi / 9 + random.random() * 0.3
        o = cube((0.075, 0.075, 0.065), (0.37 * math.cos(a), 0.37 * math.sin(a), 0.885), (random.random() * 0.4, random.random() * 0.4, random.random() * 3))
        put(o, pink if k % 3 == 0 else mallow); bevel(o, 0.025, 4)
    cane = stripe_mat("mcane", srgb("#ffffff"), srgb("#d62839"), scale=8, rough=0.1, rot=(0, 0.8, 0))
    tube([(-0.32, 0.2, 0.2), (-0.36, 0.22, 0.75), (-0.38, 0.23, 1.05), (-0.46, 0.25, 1.12), (-0.55, 0.27, 1.05), (-0.56, 0.27, 0.9)], 0.04, cane)
    holly((0.35, 0.55, 0.0), -0.4, 1.2)
    return 1.25

# ================================================================ 草莓聖誕蛋糕（擠花、草莓籽、聖誕巧克力牌）
def cake():
    cream = mat("cream", srgb("#fff6ec"), 0.45, sss=0.3)
    side = add_bump(mat("cside", srgb("#fff3e6"), 0.5, sss=0.3), 30, 0.25, "wave:Z", 0.008, 0.0, "Object")
    sponge = mat("sponge", srgb("#f2c98a"), 0.8)
    straw = mat("straw", srgb("#d8162a"), 0.18, coat=0.6, sss=0.2); add_dots(straw, srgb("#f3d36a"), 26, 0.08); add_bump(straw, 26, 0.35, "dots", 0.01)
    leaf = mat("leaf", srgb("#2f9a44"), 0.5)
    candle = stripe_mat("candle", srgb("#ffffff"), srgb("#e63946"), scale=9, rough=0.3, rot=(0.0, 0.5, 0.0))
    flame = mat("flame", srgb("#ffb02e"), 0.5, emit=srgb("#ffb02e"), strength=14)
    plate = mat("plate", srgb("#ffffff"), 0.12, coat=0.8)
    goldm = mat("gold", srgb("#e0b04a"), 0.2, metal=1.0)
    chocm = mat("plq", srgb("#3a1d0c"), 0.25, coat=0.6)
    whitech = mat("txt", srgb("#fff2dc"), 0.35)
    p = cyl(0.8, 0.05, (0, 0, 0.025), verts=96); put(p, plate); bevel(p, 0.02, 4)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.79, minor_radius=0.014, location=(0, 0, 0.05), major_segments=96); put(bpy.context.object, goldm)
    b = cyl(0.6, 0.5, (0, 0, 0.3), verts=96); put(b, side); bevel(b, 0.05, 5)
    top = cyl(0.57, 0.02, (0, 0, 0.551), verts=96); put(top, cream)
    n = 16
    for i in range(n):
        a = 2 * math.pi * i / n; star_rosette(0.07, 0.13, (0.5 * math.cos(a), 0.5 * math.sin(a), 0.6), cream, 8, 1.8)
    for i in range(26):
        a = 2 * math.pi * i / 26; d = sph(0.05, (0.61 * math.cos(a), 0.61 * math.sin(a), 0.085)); d.scale = (1.0, 1.0, 0.8); put(d, cream)
    for i, a in enumerate([0.15, 2.7, 3.7, 5.2]):
        x, y = 0.3 * math.cos(a), 0.3 * math.sin(a)
        s = sph(0.1, (x, y, 0.68)); s.scale = (1, 1, 1.25)
        for v in s.data.vertices:
            if v.co.z < 0: v.co.x *= 1 + v.co.z * 2.2; v.co.y *= 1 + v.co.z * 2.2
        put(s, straw); subsurf(s, 1)
        for k in range(5):
            aa = k * 2 * math.pi / 5
            bpy.ops.mesh.primitive_cone_add(radius1=0.03, radius2=0.0, depth=0.07, vertices=6, location=(x + 0.03 * math.cos(aa), y + 0.03 * math.sin(aa), 0.8), rotation=(math.cos(aa) * 1.3, -math.sin(aa) * 1.3, 0))
            o = bpy.context.object; o.scale = (1, 0.35, 1); o.rotation_euler = (math.sin(aa) * 1.2, -math.cos(aa) * 1.2, 0); o.location = (x + 0.04 * math.cos(aa) * 0.6, y + 0.04 * math.sin(aa) * 0.6, 0.795); put(o, leaf)
    c = cyl(0.03, 0.34, (0, 0, 0.73)); put(c, candle)
    f = sph(0.042, (0, 0, 0.95)); f.scale = (1, 1, 1.9); put(f, flame)
    # chocolate plaque "Merry Xmas" leaning in front of the candle
    pl = cube((0.36, 0.02, 0.13), (0, 0, 0)); put(pl, chocm, False); bevel(pl, 0.01, 3)
    bpy.ops.object.text_add(location=(0, 0.012, -0.022)); tx = bpy.context.object
    tx.data.body = "Merry Xmas"; tx.data.size = 0.056; tx.data.align_x = "CENTER"; tx.data.extrude = 0.003
    tx.rotation_euler = (math.pi / 2, 0, math.pi)
    tx.data.materials.append(whitech)
    group([pl, tx], (0.06, 0.26, 0.66), (0.35, 0, 0.45))
    holly((-0.42, 0.62, 0.05), 2.4, 1.0); holly((0.48, 0.55, 0.05), 0.4, 0.9)
    return 1.0

# ================================================================ 薑餅屋（屋瓦、冰柱、花圈、煙囪）
def house():
    ging = mat("ginger", srgb("#a0571f"), 0.75); add_colvar(ging, srgb("#93501c"), srgb("#b26628"), 10); add_bump(ging, 100, 0.3, "noise", 0.003)
    roofm = mat("roof", srgb("#6f3514"), 0.7); add_bump(roofm, 90, 0.25)
    shing = mat("shing", srgb("#8a4519"), 0.65); add_edge_dark(shing, srgb("#5a2a0e")); add_bump(shing, 120, 0.2)
    icing = mat("icing", srgb("#ffffff"), 0.35, sss=0.35); add_bump(icing, 60, 0.08)
    win = mat("win", srgb("#ffd76a"), 0.4, emit=srgb("#ffc04a"), strength=3.0)
    door = mat("door", srgb("#5e3214"), 0.6); add_bump(door, 30, 0.3, "wave:X", 0.005, 0.0, "Object")
    wreath = add_bump(mat("wr", srgb("#1f7a3a"), 0.5), 90, 0.6)
    gums = [mat(n, srgb(c), 0.15, coat=0.8, sss=0.3) for n, c in (("cr", "#e63946"), ("cg", "#2fb36b"), ("cy", "#f3c45a"), ("cb", "#3d8bff"), ("cp", "#ff7aa8"))]
    snow = add_bump(mat("snow", srgb("#ffffff"), 0.6, sss=0.4), 30, 0.3)
    W, D, H = 1.0, 0.8, 0.62
    base = cyl(0.95, 0.06, (0, 0, 0.03), verts=64); base.scale.y = 0.85; put(base, snow); bevel(base, 0.03, 4)
    dd = base.modifiers.new("dp", "DISPLACE"); tt = bpy.data.textures.new("sn", "CLOUDS"); tt.noise_scale = 0.2; dd.texture = tt; dd.strength = 0.03
    body = cube((W, D, H), (0, 0, H / 2 + 0.06)); put(body, ging, False); bevel(body, 0.03, 3)
    import bmesh
    for yy in (D / 2, -D / 2):
        me = bpy.data.meshes.new("gable"); bm = bmesh.new()
        vs = [bm.verts.new(v) for v in [(-W / 2, 0, H + 0.06), (W / 2, 0, H + 0.06), (0, 0, H + 0.48)]]
        bm.faces.new(vs); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("gable", me); sc.collection.objects.link(o); o.location.y = yy - (0.06 if yy < 0 else 0)
        sol = o.modifiers.new("so", "SOLIDIFY"); sol.thickness = 0.06; o.data.materials.append(ging)
    ang = math.atan2(0.42, W / 2); L = math.hypot(0.42, W / 2) + 0.14
    for s in (-1, 1):
        cx, cz = s * W / 4, H + 0.06 + 0.21 + 0.035
        r = cube((L, D + 0.18, 0.07), (cx, 0, cz), (0, s * ang, 0)); put(r, roofm, False); bevel(r, 0.02, 3)
        # shingle rows: overlapping rounded tiles
        rows, cols = 5, 9
        for i in range(rows):
            for j in range(cols):
                u = -L / 2 + 0.08 + i * (L - 0.12) / rows; v = -(D + 0.18) / 2 + 0.05 + (j + 0.5 * (i % 2)) * (D + 0.1) / cols
                if v > (D + 0.18) / 2 - 0.04: continue
                lx = u * math.cos(ang) * (-s) * -1; lz = -u * math.sin(ang) * s * -1
                tile = sph(0.055, (0, 0, 0)); tile.scale = (1.0, 0.9, 0.22)
                tile.location = (cx + s * u * math.cos(ang) * -1 * -1, v, cz + 0.04 - u * math.sin(ang) * 1 * (1 if True else 1))
                # place along slab: slab local x axis rotated by s*ang about Y
                ux, uz = math.cos(s * ang), -math.sin(s * ang)
                tile.location = (cx + ux * u - math.sin(s * ang) * 0.045 * 0 + (-uz) * 0.0, v, cz + uz * u + 0.045)
                nx, nz = math.sin(s * ang), math.cos(s * ang)
                tile.location = (cx + ux * u + nx * 0.04, v, cz + uz * u + nz * 0.04)
                tile.rotation_euler = (0, s * ang, 0); put(tile, shing)
        # snow layer near the ridge and icicles along the eave
        ux, uz = math.cos(s * ang), -math.sin(s * ang); nx, nz = math.sin(s * ang), math.cos(s * ang)
        e0 = (cx + ux * (s * L / 2), cz + uz * (s * L / 2))
        for k in range(13):
            yy = -(D + 0.18) / 2 + 0.03 + k * (D + 0.12) / 12
            sc_ = sph(0.045, (e0[0] + nx * 0.03, yy, e0[1] + nz * 0.03)); put(sc_, icing)
            if k % 2 == 0:
                bpy.ops.mesh.primitive_cone_add(radius1=0.022, radius2=0.0, depth=0.08 + 0.05 * ((k * 7) % 3) / 2, vertices=10, location=(e0[0] + nx * 0.02, yy, e0[1] - 0.06), rotation=(math.pi, 0, 0))
                put(bpy.context.object, icing)
    for k in range(9):   # gumdrops on the ridge
        yy = -(D + 0.1) / 2 + k * (D + 0.1) / 8
        g = sph(0.05, (0, yy, H + 0.06 + 0.47)); g.scale.z = 0.85; put(g, gums[k % 5]); add_bump(gums[k % 5], 160, 0.05) if False else None
    bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=D + 0.22, location=(0, 0, H + 0.06 + 0.44), rotation=(math.pi / 2, 0, 0), vertices=24); put(bpy.context.object, icing)
    ch = cube((0.16, 0.16, 0.3), (0.25, -0.12, H + 0.06 + 0.42)); put(ch, ging, False); bevel(ch, 0.015, 2)
    cs = cube((0.2, 0.2, 0.05), (0.25, -0.12, H + 0.06 + 0.58)); put(cs, snow, False); bevel(cs, 0.03, 4)
    fy = D / 2 + 0.01
    dr = cube((0.24, 0.04, 0.36), (0, fy, 0.24)); put(dr, door, False); bevel(dr, 0.05, 4)
    kb = sph(0.02, (0.07, fy + 0.03, 0.23)); put(kb, gums[2])
    bpy.ops.mesh.primitive_torus_add(major_radius=0.055, minor_radius=0.02, location=(0, fy + 0.035, 0.33), rotation=(math.pi / 2, 0, 0)); put(bpy.context.object, wreath)
    for k in range(6):
        a = k * math.pi / 3; b_ = sph(0.009, (0.055 * math.cos(a), fy + 0.055, 0.33 + 0.055 * math.sin(a))); put(b_, gums[0])
    for x in (-0.32, 0.32):
        w = cube((0.18, 0.04, 0.16), (x, fy, 0.44)); put(w, win, False)
        for (sx, sz, px, pz) in ((0.21, 0.025, x, 0.53), (0.21, 0.025, x, 0.35), (0.025, 0.2, x - 0.105, 0.44), (0.025, 0.2, x + 0.105, 0.44), (0.012, 0.16, x, 0.44), (0.18, 0.012, x, 0.44)):
            f = cube((sx, 0.03, sz), (px, fy + 0.012, pz)); put(f, icing, False)
    w = cube((0.04, 0.2, 0.16), (W / 2 + 0.01, 0, 0.44)); put(w, win, False)
    for (sy, sz, py, pz) in ((0.23, 0.025, 0, 0.53), (0.23, 0.025, 0, 0.35), (0.012, 0.16, 0, 0.44), (0.2, 0.012, 0, 0.44)):
        f = cube((0.03, sy, sz), (W / 2 + 0.02, py, pz)); put(f, icing, False)
    cane = stripe_mat("hcane", srgb("#ffffff"), srgb("#d62839"), scale=10, rough=0.1, rot=(0, 0.8, 0))
    for s in (-1, 1):
        tube([(s * 0.19, fy + 0.08, 0.06), (s * 0.19, fy + 0.08, 0.32), (s * 0.19 + s * 0.05, fy + 0.08, 0.38), (s * 0.19 + s * 0.1, fy + 0.08, 0.34), (s * 0.19 + s * 0.1, fy + 0.08, 0.3)], 0.016, cane)
    for k in range(6):   # candy path
        pz = fy + 0.12 + k * 0.08; g = sph(0.03, (0.03 * math.sin(k * 1.7), pz, 0.07)); g.scale.z = 0.5; put(g, gums[k % 5])
    for (x, z, m) in [(-0.42, 0.16, gums[1]), (0.42, 0.16, gums[2]), (-0.42, 0.66, gums[4]), (0.42, 0.66, gums[3])]:
        o = sph(0.04, (x, fy + 0.025, z)); o.scale = (1, 0.6, 1); put(o, m)
    return 1.25

# ================================================================ 雪花水晶球（小屋、雪人、三棵樹）
def globe():
    sc.render.film_transparent = True; sc.cycles.film_transparent_glass = True
    glass = bpy.data.materials.new("glass"); glass.use_nodes = True
    bs = glass.node_tree.nodes["Principled BSDF"]; bs.inputs["Transmission Weight"].default_value = 1.0
    bs.inputs["Roughness"].default_value = 0.0; bs.inputs["IOR"].default_value = 1.15; bs.inputs["Base Color"].default_value = (0.96, 0.99, 1, 1)
    wood = mat("wood", srgb("#6a3414"), 0.3, coat=0.8); add_bump(wood, 8, 0.25, "wave:Z", 0.006, 6.0, "Object")
    add_colvar(wood, srgb("#5a2a10"), srgb("#83461e"), 4)
    gold = mat("gold2", srgb("#e6b84a"), 0.22, metal=1.0)
    snow = add_bump(mat("snow", srgb("#ffffff"), 0.6, sss=0.35), 40, 0.25)
    tree = add_bump(mat("tree", srgb("#1f7a44"), 0.6), 50, 0.6)
    star = mat("star", srgb("#ffd45a"), 0.3, emit=srgb("#ffc93a"), strength=5)
    redh = mat("rh", srgb("#c8202c"), 0.4); winm = mat("hw", srgb("#ffd76a"), 0.4, emit=srgb("#ffc04a"), strength=3)
    coal = mat("coal", srgb("#1a1a1a"), 0.4); carrot = mat("car", srgb("#ff8a1e"), 0.4); scarf = mat("scf", srgb("#2f6fd6"), 0.6)
    bpy.ops.mesh.primitive_cone_add(radius1=0.5, radius2=0.39, depth=0.32, vertices=96, location=(0, 0, 0.16)); b = bpy.context.object; put(b, wood); bevel(b, 0.03, 4)
    for z, r in ((0.03, 0.5), (0.31, 0.395)):
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=0.014, location=(0, 0, z), major_segments=96); put(bpy.context.object, gold)
    pq = cube((0.2, 0.02, 0.08), (0, 0.45, 0.16), (-0.33, 0, 0)); put(pq, gold, False); bevel(pq, 0.008, 2)
    g = sph(0.46, (0, 0, 0.74)); put(g, glass); subsurf(g, 2)
    gr = sph(0.42, (0, 0, 0.37)); gr.scale.z = 0.3; put(gr, snow); subsurf(gr, 1)
    def fir(x, y, s):
        for (z, rr) in [(0.0, 0.16), (0.13, 0.12), (0.24, 0.08)]:
            bpy.ops.mesh.primitive_cone_add(radius1=rr * s, radius2=0, depth=0.2 * s, vertices=24, location=(x, y, 0.5 + z * s)); put(bpy.context.object, tree)
            bpy.ops.mesh.primitive_cone_add(radius1=rr * s * 0.85, radius2=0, depth=0.08 * s, vertices=24, location=(x, y, 0.5 + z * s + 0.07 * s)); put(bpy.context.object, snow)
    fir(-0.12, -0.08, 1.15); fir(0.2, -0.12, 0.8); fir(-0.27, 0.06, 0.7)
    s = sph(0.035, (-0.12, -0.08, 0.92)); put(s, star)
    hs = cube((0.16, 0.13, 0.11), (0.12, 0.1, 0.5)); put(hs, redh, False)
    rf = cube((0.2, 0.17, 0.03), (0.12, 0.1, 0.58), (0, 0, 0)); put(rf, snow, False); bevel(rf, 0.012, 3)
    wd = cube((0.04, 0.01, 0.04), (0.12, 0.166, 0.5)); put(wd, winm, False)
    for z, r in ((0.47, 0.055), (0.55, 0.042), (0.615, 0.032)):
        o = sph(r, (-0.04, 0.2, z)); put(o, snow)
    for x in (-0.052, -0.028): o = sph(0.006, (x, 0.23, 0.625)); put(o, coal)
    bpy.ops.mesh.primitive_cone_add(radius1=0.008, radius2=0, depth=0.04, location=(-0.04, 0.245, 0.612), rotation=(-math.pi / 2, 0, 0)); put(bpy.context.object, carrot)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.038, minor_radius=0.01, location=(-0.04, 0.2, 0.585)); put(bpy.context.object, scarf)
    random.seed(5)
    for k in range(70):
        a = random.random() * 6.283; rr = 0.38 * math.sqrt(random.random()); z = 0.46 + random.random() * 0.66
        if rr * rr + (z - 0.74) ** 2 > 0.41 ** 2: continue
        f = ico(0.008 + random.random() * 0.009, (rr * math.cos(a), rr * math.sin(a), z), 1); put(f, snow, False)
    return 1.2

# ================================================================ 馬卡龍＋金幣巧克力（裙邊、夾餡、壓花金幣）
def macaron():
    gold = mat("coin", srgb("#e9b949"), 0.2, metal=1.0); add_bump(gold, 25, 0.35, "noise", 0.004)
    fill = mat("fill", srgb("#fff6ea"), 0.5, sss=0.35); add_bump(fill, 50, 0.2)
    jam = mat("jam", srgb("#c8143a"), 0.2, coat=0.6, sss=0.2)
    def mac(c, loc, rot, jamc=False, sprinkle=None):
        m = mat("mc" + c, srgb(c), 0.5, sss=0.15); add_bump(m, 70, 0.12)
        if sprinkle: add_dots(m, srgb(sprinkle), 30, 0.06)
        feet = mat("mf" + c, srgb(c), 0.75, sss=0.1); add_bump(feet, 60, 0.9, "edge", 0.015)
        parts = []
        for z, sgn in ((0.045, -1), (0.145, 1)):
            s = sph(0.16, (0, 0, z)); s.scale.z = 0.36; put(s, m); subsurf(s, 1); parts.append(s)
            f = cyl(0.162, 0.026, (0, 0, z - sgn * 0.036), verts=64); put(f, feet); bevel(f, 0.008, 2)
            d = f.modifiers.new("dp", "DISPLACE"); t = bpy.data.textures.new("n", "VORONOI"); t.noise_scale = 0.012; d.texture = t; d.strength = 0.014; parts.append(f)
        fl = cyl(0.148, 0.05, (0, 0, 0.095), verts=64); put(fl, fill); bevel(fl, 0.02, 3); parts.append(fl)
        if jamc: j = cyl(0.07, 0.052, (0, 0, 0.095), verts=48); j.location.y = 0.088; put(j, jam); bevel(j, 0.012, 2); parts.append(j)
        group(parts, loc, rot)
    mac("#ff8fab", (-0.36, 0.12, 0.0), (0, 0, 0), True)
    mac("#8fd3a4", (0.0, 0.2, 0.0), (0, 0, 0))
    mac("#ffd76a", (-0.18, 0.15, 0.19), (0.12, 0.05, 0), sprinkle="#ffffff")
    mac("#b8a3ff", (0.36, 0.1, 0.0), (0, 0, 0), True)
    mac("#8fc8ff", (0.06, -0.05, 0.12), (1.35, 0, 0.3))
    import bmesh
    def coin(loc, rot):
        parts = []
        c = cyl(0.13, 0.035, (0, 0, 0), verts=72); put(c, gold); bevel(c, 0.01, 3)
        d = c.modifiers.new("dp", "DISPLACE"); t = bpy.data.textures.new("cr", "CLOUDS"); t.noise_scale = 0.03; d.texture = t; d.strength = 0.006; parts.append(c)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.115, minor_radius=0.01, location=(0, 0, 0.018), major_segments=64); r = bpy.context.object; r.scale.z = 0.6; put(r, gold); parts.append(r)
        me = bpy.data.meshes.new("star"); bm = bmesh.new(); vs = []
        for k in range(10):
            a = math.pi / 2 + k * math.pi / 5; rr = 0.07 if k % 2 == 0 else 0.03
            vs.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), 0)))
        bm.faces.new(vs); bm.to_mesh(me); bm.free()
        st = bpy.data.objects.new("star", me); sc.collection.objects.link(st); st.location.z = 0.0175
        so = st.modifiers.new("s", "SOLIDIFY"); so.thickness = 0.008; bv = st.modifiers.new("b", "BEVEL"); bv.width = 0.003
        st.data.materials.append(gold); parts.append(st)
        group(parts, loc, rot)
    coin((-0.32, -0.32, 0.018), (0, 0, 0.2)); coin((0.0, -0.42, 0.018), (0, 0, 1.1)); coin((0.33, -0.3, 0.12), (1.15, 0, 0.2))
    return 0.9

# ================================================================ 聖誕襪（針織紋、毛絨袖口、禮物）
def stocking():
    knit = mat("st", srgb("#c8202c"), 0.85, sss=0.1); nodes(knit)[2].inputs["Sheen Weight"].default_value = 0.8
    N, L, B = nodes(knit)   # intarsia band: white / green stripes near the top
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    cr = N.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"; e = cr.color_ramp.elements
    e[0].position = 0.0; e[0].color = (*srgb("#c8202c"), 1); e[1].position = 0.12; e[1].color = (1, 1, 1, 1)
    for pos, col in ((0.16, "#2a8f4a"), (0.22, "#ffffff"), (0.26, "#c8202c")): x = cr.color_ramp.elements.new(pos); x.color = (*srgb(col), 1)
    L.new(sep.outputs[2], cr.inputs["Fac"]); L.new(cr.outputs["Color"], B.inputs["Base Color"])
    add_bump(knit, 70, 0.5, "wave:X", 0.006, 2.0, "Object"); add_bump(knit, 220, 0.15)
    cuff = mat("cuff", srgb("#ffffff"), 1.0, sss=0.25); nodes(cuff)[2].inputs["Sheen Weight"].default_value = 1.0; add_bump(cuff, 160, 0.9, "noise", 0.01)
    grn = mat("hg", srgb("#2a8f4a"), 0.8); nodes(grn)[2].inputs["Sheen Weight"].default_value = 0.8; add_bump(grn, 70, 0.5, "wave:X", 0.006, 2.0, "Object")
    leg = cyl(0.25, 0.75, (0, 0, 0.55), verts=64); leg.scale.y = 0.62; put(leg, knit); bevel(leg, 0.08, 4)
    heel = sph(0.25, (0.02, 0, 0.22)); heel.scale = (1, 0.62, 0.95); put(heel, knit)
    foot = sph(0.22, (0.28, 0, 0.17)); foot.scale = (1.45, 0.62, 0.8); put(foot, knit)
    for co in ((-0.1, 0.0, 0.16), (0.53, 0.0, 0.15)):
        s = sph(0.12, co); s.scale = (0.8, 1.15, 0.95); put(s, grn)
    c = cyl(0.275, 0.22, (0, 0, 1.0), verts=64); c.scale.y = 0.7; put(c, cuff); bevel(c, 0.08, 6); subsurf(c, 2)
    d = c.modifiers.new("dp", "DISPLACE"); t = bpy.data.textures.new("n", "CLOUDS"); t.noise_scale = 0.025; d.texture = t; d.strength = 0.03
    bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.012, location=(-0.24, 0, 1.15), rotation=(math.pi / 2, 0, 0)); put(bpy.context.object, grn)
    cm = stripe_mat("scane", srgb("#ffffff"), srgb("#d62839"), scale=8, rough=0.1, rot=(0, 0.8, 0))
    tube([(0.1, 0, 0.9), (0.12, 0, 1.28), (0.14, 0, 1.42), (0.24, 0, 1.48), (0.32, 0, 1.42), (0.32, 0, 1.33)], 0.038, cm)
    gpap = add_dots(mat("gft", srgb("#f3c45a"), 0.35), srgb("#ffffff"), 16, 0.1)
    rib = mat("gfr", srgb("#2b59c3"), 0.3); nodes(rib)[2].inputs["Sheen Weight"].default_value = 0.6
    g = cube((0.22, 0.2, 0.22), (-0.08, 0.02, 1.16), (0, 0, 0.3)); put(g, gpap, False); bevel(g, 0.015, 2)
    for (sx, sy) in ((0.045, 0.21), (0.23, 0.045)):
        gb = cube((sx, sy, 0.225), (-0.08, 0.02, 1.16), (0, 0, 0.3)); put(gb, rib, False)
    bow((-0.08, 0.02, 1.28), (math.pi / 2, 0, 0.3), rib, 0.8)
    holly((0.06, 0.2, 1.1), 0.3, 0.9)
    return 1.5

MODELS3 = {"cookies": cookies, "candies": candies, "canes": canes, "latte": latte, "gmen": gmen, "chocbox": chocbox,
           "cocoa": cocoa, "cake": cake, "house": house, "globe": globe, "macaron": macaron, "stocking": stocking}
