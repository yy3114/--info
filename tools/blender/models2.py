# Extra prize models (exec'd inside gifts.py; uses its helpers: mat, srgb, put, bevel, subsurf, cyl, sph, cube, boolean, sc, math, bpy, Vector)
import bmesh

def stripe_mat(name, c1, c2, scale=6.0, rough=0.25, coat=0.5, coords="Object", rot=(0.6, 0.0, 0.0)):
    m = mat(name, c1, rough, coat=coat); nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = rot
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Z"
    wv.inputs["Scale"].default_value = scale; wv.inputs["Distortion"].default_value = 0
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = "CONSTANT"
    cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].position = 0.5; cr.color_ramp.elements[1].color = (*c2, 1)
    nt.links.new(tc.outputs[coords], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    nt.links.new(wv.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m

def tube(points, r, m, res=24):
    cu = bpy.data.curves.new("c", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 6; cu.use_fill_caps = True
    sp = cu.splines.new("NURBS"); sp.points.add(len(points) - 1)
    for p, co in zip(sp.points, points): p.co = (*co, 1)
    sp.use_endpoint_u = True; sp.order_u = 3; sp.resolution_u = res
    o = bpy.data.objects.new("tube", cu); sc.collection.objects.link(o); o.data.materials.append(m)
    return o

def group(objs, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    e = bpy.data.objects.new("grp", None); sc.collection.objects.link(e)
    for o in objs: o.parent = e
    e.location = loc; e.rotation_euler = rot; e.scale = (scale,) * 3
    return e

# ---------------------------------------------------------------- 巧克力豆餅乾
def cookies():
    dough = mat("dough", srgb("#c98a45"), 0.85)
    chip = mat("chip", srgb("#3a1f0e"), 0.35, coat=0.3)
    import random; random.seed(3)
    def cookie(r):
        c = cyl(r, 0.1, (0, 0, 0.05), verts=48); put(c, dough); bevel(c, 0.035, 4)
        d = c.modifiers.new("dp", "DISPLACE"); t = bpy.data.textures.new("n", "CLOUDS"); t.noise_scale = 0.12; d.texture = t; d.strength = 0.025
        ss = c.modifiers.new("ss", "SUBSURF"); ss.levels = ss.render_levels = 2
        ch = []
        for k in range(9):
            a = random.random() * 6.283; rr = r * 0.75 * math.sqrt(random.random())
            s = sph(0.032 + random.random() * 0.012, (rr * math.cos(a), rr * math.sin(a), 0.105)); s.scale = (1, 1, 0.75); put(s, chip); ch.append(s)
        return [c] + ch
    group(cookie(0.36), (-0.34, 0.05, 0), (0, 0, 0.3))
    group(cookie(0.36), (0.36, 0.02, 0), (0, 0, 1.2))
    group(cookie(0.36), (0.0, -0.3, 0.0), (0, 0, 2.0))
    group(cookie(0.34), (0.02, 0.05, 0.11), (0.12, 0.05, 0.5))
    group(cookie(0.33), (-0.02, 0.22, 0.34), (1.2, 0, 0.1))      # one standing up, leaning back
    return 1.0

# ---------------------------------------------------------------- 繽紛糖果
def candies():
    cols = ["#e63946", "#2fb36b", "#f3c45a", "#3d8bff", "#ff7aa8", "#9b5de5"]
    pos = [(-0.42, 0.18, 0.12, 0.4), (0.0, 0.32, 0.12, -0.3), (0.42, 0.15, 0.12, 0.9), (-0.22, -0.2, 0.12, -0.8), (0.24, -0.22, 0.12, 0.2), (0.02, 0.02, 0.3, 1.3)]
    for c, (x, y, z, rz) in zip(cols, pos):
        m = mat("cd" + c, srgb(c), 0.12, coat=1.0)
        wm = stripe_mat("cw" + c, srgb(c), srgb("#ffffff"), scale=10, rough=0.15, rot=(0, 0.9, 0))
        b = sph(0.13, (0, 0, 0)); b.scale = (1.25, 1, 1); put(b, wm)
        parts = [b]
        for s in (-1, 1):
            bpy.ops.mesh.primitive_cone_add(radius1=0.1, radius2=0.025, depth=0.08, vertices=24, location=(s * 0.2, 0, 0), rotation=(0, s * math.pi / 2, 0))
            k = bpy.context.object; put(k, m); parts.append(k)
            bpy.ops.mesh.primitive_cone_add(radius1=0.025, radius2=0.12, depth=0.1, vertices=10, location=(s * 0.29, 0, 0), rotation=(0, s * math.pi / 2, 0))
            k = bpy.context.object; k.scale = (1, 0.45, 1); put(k, m, False); parts.append(k)
        group(parts, (x, y, z), (0, 0, rz))
    return 1.0

# ---------------------------------------------------------------- 拐杖糖
def canes():
    for i, (x, y, rz, tilt, c2) in enumerate([(-0.33, 0.05, 0.2, -0.12, "#d62839"), (-0.1, -0.08, -0.4, -0.04, "#2fb36b"),
                                              (0.12, 0.06, 0.5, 0.05, "#d62839"), (0.34, -0.06, -0.1, 0.13, "#2fb36b")]):
        m = stripe_mat("cane%d" % i, srgb("#ffffff"), srgb(c2), scale=7, rough=0.18, rot=(0.0, 0.8, 0.0))
        pts = [(0, 0, 0.06), (0, 0, 0.5), (0, 0, 0.95), (0, 0, 1.12), (0.1, 0, 1.24), (0.22, 0, 1.2), (0.28, 0, 1.08), (0.27, 0, 0.98)]
        t = tube(pts, 0.055, m)
        group([t], (x, y, 0), (0, tilt, rz))
    return 1.3

# ---------------------------------------------------------------- 熱拿鐵
def latte():
    porc = mat("porc", srgb("#ffffff"), 0.12, coat=0.8)
    coffee = mat("coffee", srgb("#b07a46"), 0.3)
    foam = mat("foam", srgb("#fff3e0"), 0.6, sss=0.2)
    s = cyl(0.62, 0.05, (0, 0, 0.025)); put(s, porc); bevel(s, 0.02, 3)
    s2 = cyl(0.3, 0.05, (0, 0, 0.06)); put(s2, porc); bevel(s2, 0.02, 3)
    bpy.ops.mesh.primitive_cone_add(radius1=0.3, radius2=0.45, depth=0.5, vertices=64, location=(0, 0, 0.33)); cup = bpy.context.object; put(cup, porc)
    bpy.ops.mesh.primitive_cone_add(radius1=0.26, radius2=0.415, depth=0.5, vertices=64, location=(0, 0, 0.37)); boolean(cup, bpy.context.object); bevel(cup, 0.02, 3)
    surf = cyl(0.41, 0.02, (0, 0, 0.53)); put(surf, coffee)
    # heart latte art: two flattened spheres + a cone
    h1 = sph(0.1, (-0.075, 0.03, 0.545)); h2 = sph(0.1, (0.075, 0.03, 0.545))
    bpy.ops.mesh.primitive_cone_add(radius1=0.15, radius2=0, depth=0.2, vertices=3, location=(0, -0.08, 0.545), rotation=(math.pi / 2, 0, 0)); h3 = bpy.context.object
    for o in (h1, h2, h3): o.scale.z = 0.08 if o is not h3 else 1; put(o, foam)
    h3.scale = (0.95, 0.08 / 0.2 * 2.5, 1)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.15, minor_radius=0.04, location=(0.47, 0, 0.36), rotation=(math.pi / 2, 0, 0)); hd = bpy.context.object; put(hd, porc)
    boolean(hd, cube((0.3, 0.3, 0.5), (0.3, 0, 0.36)))
    return 0.85

# ---------------------------------------------------------------- 薑餅人
def gmen():
    ging = mat("gm", srgb("#a95f25"), 0.75)
    icing = mat("ic", srgb("#ffffff"), 0.35, sss=0.3)
    red = mat("rb", srgb("#e63946"), 0.2, coat=0.6); grn = mat("gb", srgb("#2fb36b"), 0.2, coat=0.6)
    def man(scale, loc, rz):
        parts = []
        def blob(co, r, sz):
            o = sph(r, co); o.scale = sz; put(o, ging); subsurf(o, 1); parts.append(o)
        blob((0, 0, 0.78), 0.2, (0.85, 0.38, 0.85))          # head
        blob((0, 0, 0.47), 0.22, (0.82, 0.38, 1.05))         # body
        for s in (-1, 1):
            blob((s * 0.24, 0, 0.56), 0.12, (1.45, 0.38, 0.6))   # arms
            blob((s * 0.12, 0, 0.17), 0.12, (0.62, 0.38, 1.55))  # legs

        for x in (-0.06, 0.06):
            e = sph(0.022, (x, 0.075, 0.82)); put(e, icing); parts.append(e)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.05, minor_radius=0.011, location=(0, 0.072, 0.74), rotation=(math.pi / 2, 0, 0)); smile = bpy.context.object
        boolean(smile, cube((0.2, 0.2, 0.1), (0, 0.07, 0.78))); put(smile, icing); parts.append(smile)
        for z, m in ((0.52, red), (0.4, grn)):
            b = sph(0.03, (0, 0.075, z)); b.scale.y = 0.6; put(b, m); parts.append(b)
        group(parts, loc, (0, 0, rz), scale)
    man(0.85, (-0.5, -0.05, 0), 0.35)
    man(1.0, (0, 0.08, 0), 0.0)
    man(0.85, (0.5, -0.05, 0), -0.35)
    return 1.0

# ---------------------------------------------------------------- 巧克力禮盒
def chocbox():
    boxm = mat("bx", srgb("#7a1f2b"), 0.35, coat=0.4)
    gold = mat("gold", srgb("#e6b84a"), 0.25, metal=1.0)
    tray = mat("tray", srgb("#f3e3c6"), 0.6)
    dark = mat("dark", srgb("#3a1f0e"), 0.25, coat=0.4); milk = mat("milk", srgb("#6b3a1c"), 0.25, coat=0.4)
    drz = mat("drz", srgb("#e8c58a"), 0.3)
    W, D = 1.1, 0.62
    b = cube((W, D, 0.16), (0, 0, 0.08)); put(b, boxm, False); bevel(b, 0.02, 3)
    boolean(b, cube((W - 0.08, D - 0.08, 0.2), (0, 0, 0.19))); bevel(b, 0.015, 2)
    t = cube((W - 0.08, D - 0.08, 0.02), (0, 0, 0.1)); put(t, tray, False)
    for i in range(4):
        for j in range(2):
            x = -0.36 + i * 0.24; y = -0.12 + j * 0.24
            m = dark if (i + j) % 2 else milk
            if (i + j) % 3 == 0:
                c = cube((0.15, 0.15, 0.1), (x, y, 0.16)); bevel(c, 0.035, 4)
            else:
                c = sph(0.085, (x, y, 0.15)); c.scale.z = 0.75
            put(c, m)
            bpy.ops.mesh.primitive_torus_add(major_radius=0.04, minor_radius=0.008, location=(x, y, 0.215)); d = bpy.context.object; d.scale.y = 0.4; put(d, drz)
    # lid leaning behind with ribbon
    lid = cube((W + 0.04, 0.05, D + 0.04), (0, -D / 2 - 0.16, D / 2 + 0.02), (0.25, 0, 0)); put(lid, boxm, False); bevel(lid, 0.02, 3)
    r1 = cube((0.12, 0.06, D + 0.05), (0, -D / 2 - 0.15, D / 2 + 0.02), (0.25, 0, 0)); put(r1, gold, False)
    r2 = cube((W + 0.05, 0.06, 0.12), (0, -D / 2 - 0.15, D / 2 + 0.02), (0.25, 0, 0)); put(r2, gold, False)
    for s in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.09, minor_radius=0.03, location=(s * 0.09, -D / 2 - 0.1, D / 2 + 0.07), rotation=(1.4, s * 0.5, 0)); put(bpy.context.object, gold)
    return 0.9

# ---------------------------------------------------------------- 聖誕襪
def stocking():
    red = mat("st", srgb("#c8202c"), 0.85, sss=0.1)
    cuff = mat("cuff", srgb("#ffffff"), 0.95, sss=0.2)
    grn = mat("hg", srgb("#2fb36b"), 0.8)
    leg = cyl(0.25, 0.75, (0, 0, 0.55)); leg.scale.y = 0.62; put(leg, red); bevel(leg, 0.08, 4)
    heel = sph(0.25, (0.02, 0, 0.22)); heel.scale = (1, 0.62, 0.95); put(heel, red)
    foot = sph(0.22, (0.28, 0, 0.17)); foot.scale = (1.45, 0.62, 0.8); put(foot, red)
    # heel / toe patches
    for co in ((-0.1, 0.0, 0.16), (0.53, 0.0, 0.15)):
        s = sph(0.12, co); s.scale = (0.8, 1.15, 0.95); put(s, grn)
    c = cyl(0.27, 0.2, (0, 0, 1.0)); c.scale.y = 0.68; put(c, cuff); bevel(c, 0.06, 5)
    d = c.modifiers.new("dp", "DISPLACE"); t = bpy.data.textures.new("n", "CLOUDS"); t.noise_scale = 0.03; d.texture = t; d.strength = 0.02
    # goodies peeking out: candy cane + small gift + star
    cm = stripe_mat("scane", srgb("#ffffff"), srgb("#d62839"), scale=7, rough=0.18, rot=(0, 0.8, 0))
    tube([(0.08, 0, 0.9), (0.1, 0, 1.25), (0.12, 0, 1.38), (0.22, 0, 1.44), (0.3, 0, 1.38), (0.3, 0, 1.3)], 0.04, cm)
    g = cube((0.22, 0.2, 0.22), (-0.1, 0.02, 1.15), (0, 0, 0.3)); put(g, mat("gft", srgb("#f3c45a"), 0.4), False); bevel(g, 0.015, 2)
    gb = cube((0.05, 0.21, 0.23), (-0.1, 0.02, 1.15), (0, 0, 0.3)); put(gb, mat("gfr", srgb("#2b59c3"), 0.4), False)
    return 1.45

# ---------------------------------------------------------------- 雪花水晶球
def globe():
    sc.render.film_transparent = True; sc.cycles.film_transparent_glass = True
    glass = bpy.data.materials.new("glass"); glass.use_nodes = True
    bs = glass.node_tree.nodes["Principled BSDF"]; bs.inputs["Transmission Weight"].default_value = 1.0
    bs.inputs["Roughness"].default_value = 0.0; bs.inputs["IOR"].default_value = 1.2; bs.inputs["Base Color"].default_value = (0.95, 0.98, 1, 1)
    wood = mat("wood", srgb("#7a3f18"), 0.4, coat=0.6)
    gold = mat("gold2", srgb("#e6b84a"), 0.25, metal=1.0)
    snow = mat("snow", srgb("#ffffff"), 0.6, sss=0.3)
    tree = mat("tree", srgb("#1f8a4c"), 0.6)
    star = mat("star", srgb("#ffd45a"), 0.3, emit=srgb("#ffc93a"), strength=4)
    bpy.ops.mesh.primitive_cone_add(radius1=0.48, radius2=0.38, depth=0.3, vertices=64, location=(0, 0, 0.15)); b = bpy.context.object; put(b, wood); bevel(b, 0.03, 4)
    r = cyl(0.395, 0.05, (0, 0, 0.32)); put(r, gold); bevel(r, 0.015, 2)
    g = sph(0.46, (0, 0, 0.72)); put(g, glass); subsurf(g, 1)
    gr = sph(0.4, (0, 0, 0.36)); gr.scale.z = 0.35; put(gr, snow)
    for k, (z, rr) in enumerate([(0.55, 0.2), (0.72, 0.15), (0.86, 0.1)]):
        bpy.ops.mesh.primitive_cone_add(radius1=rr, radius2=0, depth=0.24, vertices=24, location=(0, 0, z)); put(bpy.context.object, tree)
    s = sph(0.035, (0, 0, 1.0)); put(s, star)
    import random; random.seed(5)
    for k in range(40):
        a = random.random() * 6.283; rr = 0.36 * math.sqrt(random.random()); z = 0.45 + random.random() * 0.6
        if rr * rr + (z - 0.72) ** 2 > 0.4 ** 2: continue
        f = sph(0.012 + random.random() * 0.01, (rr * math.cos(a), rr * math.sin(a), z)); put(f, snow)
    return 1.2

# ---------------------------------------------------------------- 馬卡龍＋金幣巧克力
def macaron():
    gold = mat("coin", srgb("#e9b949"), 0.22, metal=1.0)
    fill = mat("fill", srgb("#fff6ea"), 0.5, sss=0.3)
    def mac(c, loc, rot):
        m = mat("mc" + c, srgb(c), 0.55, sss=0.15); parts = []
        for z, sgn in ((0.045, -1), (0.145, 1)):
            s = sph(0.16, (0, 0, z)); s.scale.z = 0.35; put(s, m); parts.append(s)
            f = cyl(0.158, 0.022, (0, 0, z - sgn * 0.035)); put(f, m); bevel(f, 0.008, 2)
            d = f.modifiers.new("dp", "DISPLACE"); t = bpy.data.textures.new("n", "CLOUDS"); t.noise_scale = 0.01; d.texture = t; d.strength = 0.012; parts.append(f)
        fl = cyl(0.145, 0.05, (0, 0, 0.095)); put(fl, fill); bevel(fl, 0.02, 3); parts.append(fl)
        group(parts, loc, rot)
    mac("#ff8fab", (-0.36, 0.12, 0.0), (0, 0, 0))
    mac("#8fd3a4", (0.0, 0.2, 0.0), (0, 0, 0))
    mac("#ffd76a", (-0.18, 0.15, 0.19), (0.12, 0.05, 0))
    mac("#b8a3ff", (0.36, 0.1, 0.0), (0, 0, 0))
    mac("#8fc8ff", (0.06, -0.05, 0.12), (1.35, 0, 0.3))
    for (x, y, z, rx) in ((-0.32, -0.32, 0.02, 0), (0.0, -0.4, 0.02, 0), (0.32, -0.3, 0.12, 1.2)):
        c = cyl(0.13, 0.035, (x, y, z), rotation=(rx, 0, 0.2)); put(c, gold); bevel(c, 0.01, 2)
        r = cyl(0.095, 0.045, (x, y, z), rotation=(rx, 0, 0.2)); put(r, gold); bevel(r, 0.008, 2)
    return 0.9

MODELS2 = {"cookies": cookies, "candies": candies, "canes": canes, "latte": latte, "gmen": gmen,
           "chocbox": chocbox, "stocking": stocking, "globe": globe, "macaron": macaron}
