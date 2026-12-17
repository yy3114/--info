# 3D icons for the 「動畫」 tab (exec'd inside gifts.py after models3.py).
# Helpers available: mat, srgb, put, bevel, subsurf, cyl, sph, cube, tube, group, add_bump, add_colvar, ico, holly, bow, math, bpy, Vector, random
MODELS_ICONS = {}

def mesh_obj(name, verts, faces, m=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o
    if m: put(o, m, smooth)
    return o

def prism(w, d, h, loc, m):
    """Gable roof: triangle (width w, height h) in XZ, extruded along Y by d."""
    x, y = w / 2, d / 2
    v = [(-x, -y, 0), (x, -y, 0), (0, -y, h), (-x, y, 0), (x, y, 0), (0, y, h)]
    f = [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    o = mesh_obj("prism", v, f, m, False); o.location = loc; return o

def glow(name, color, strength):
    return mat(name, color, 0.4, emit=color, strength=strength)

def pillow_heart(size, thick, m):
    """Puffy heart standing in the XZ plane, thickness along Y."""
    N, R = 72, 10
    outline = []
    for i in range(N):
        t = 2 * math.pi * i / N
        x = 16 * math.sin(t) ** 3
        z = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        outline.append((x / 17 * size, (z + 2) / 17 * size))
    cx, cz = 0.0, 0.25 * size
    verts, faces = [], []
    for side in (1, -1):
        base = len(verts)
        for k in range(R):
            s = 1 - k / R; dy = side * thick * math.sqrt(max(0.0, 1 - s * s)) ** 0.8
            for (x, z) in outline: verts.append((cx + (x - cx) * s, dy, cz + (z - cz) * s))
        verts.append((cx, side * thick, cz))
        for k in range(R - 1):
            for i in range(N):
                a = base + k * N + i; b = base + k * N + (i + 1) % N
                q = (a, b, b + N, a + N); faces.append(q if side > 0 else q[::-1])
        c = base + R * N
        for i in range(N):
            a = base + (R - 1) * N + i; b = base + (R - 1) * N + (i + 1) % N
            faces.append((a, b, c) if side > 0 else (b, a, c))
    # stitch: both sides share the outline ring (k=0) – merge by distance
    o = mesh_obj("heart", verts, faces, m)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=1e-5); bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    subsurf(o, 2)
    return o

# ================================================================ 泌尿群島：腎臟形小島
def island():
    random.seed(3)
    water = add_bump(mat("water", srgb("#2fb8c9"), 0.05, coat=0.8), 3.0, 0.25, "noise", 0.04, 2.0)
    add_colvar(water, srgb("#1d8fb0"), srgb("#5fd6d9"), 2.0, 0.35, 0.7)
    sand = add_bump(mat("sand", srgb("#f1d49a"), 0.8), 90, 0.2)
    grass = add_bump(mat("grass", srgb("#4caf50"), 0.6), 30, 0.35)
    add_colvar(grass, srgb("#3d9a43"), srgb("#79c25a"), 8.0)
    trunk = add_bump(mat("trunk", srgb("#9a6a3a"), 0.7), 18, 0.6, "wave:Z", 0.02, 1.0, "Object")
    leaf = add_bump(mat("leaf", srgb("#2e9d4a"), 0.4, coat=0.3), 80, 0.15, "wave:X", 0.01, 2.0)
    coco = mat("coco", srgb("#6b4423"), 0.5)
    foam = mat("foam", srgb("#ffffff"), 0.5, sss=0.2)
    red = mat("gift", srgb("#d62839"), 0.3, coat=0.5); gold = mat("gold", srgb("#f3c45a"), 0.25, metal=1.0)
    w = cyl(1.05, 0.1, (0, 0, 0.05), 96); put(w, water); bevel(w, 0.05, 4)
    # kidney-shaped island: elongated blob bent around Z
    s = sph(1.0, (0, 0, 0.1)); s.scale = (0.78, 0.36, 0.2); bpy.ops.object.transform_apply(scale=True)
    bd = s.modifiers.new("bend", "SIMPLE_DEFORM"); bd.deform_method = "BEND"; bd.deform_axis = "Z"; bd.angle = 2.7
    put(s, sand); subsurf(s, 1)
    g = sph(1.0, (0, 0.01, 0.2)); g.scale = (0.6, 0.25, 0.12); bpy.ops.object.transform_apply(scale=True)
    bd = g.modifiers.new("bend", "SIMPLE_DEFORM"); bd.deform_method = "BEND"; bd.deform_axis = "Z"; bd.angle = 2.7
    put(g, grass); subsurf(g, 1)
    # foam rim on the water around the island
    f = sph(1.0, (0, 0, 0.09)); f.scale = (0.86, 0.43, 0.03); bpy.ops.object.transform_apply(scale=True)
    bd = f.modifiers.new("bend", "SIMPLE_DEFORM"); bd.deform_method = "BEND"; bd.deform_axis = "Z"; bd.angle = 2.7
    put(f, foam)
    # palm tree
    px, py = -0.22, -0.02
    pts = [(px, py, 0.2), (px + 0.04, py, 0.55), (px + 0.14, py, 0.88), (px + 0.26, py + 0.02, 1.08)]
    tube(pts, 0.045, trunk)
    top = Vector(pts[-1])
    for i in range(7):
        a = 2 * math.pi * i / 7 + 0.3; L = 0.42
        d = Vector((math.cos(a), math.sin(a), 0))
        for seg, (u0, u1, pitch) in enumerate(((0.0, 0.55, -0.15), (0.5, 1.0, -0.75))):
            seg_len = L * (u1 - u0); c = top + d * L * (u0 + u1) / 2 + Vector((0, 0, 0.06 - 0.24 * (u0 + u1) / 2))
            lf = sph(1.0, tuple(c)); lf.scale = (seg_len / 2 + 0.03, 0.085 * (1.1 - 0.5 * seg), 0.014)
            lf.rotation_euler = (0, -pitch, a); put(lf, leaf)
    for k in range(3):
        a = k * 2.1; c = sph(0.05, tuple(top + Vector((0.06 * math.cos(a), 0.06 * math.sin(a), -0.07)))); put(c, coco)
    # tiny gift on the beach (Christmas touch)
    bx = cube((0.17, 0.17, 0.15), (0.38, 0.12, 0.27), (0, 0, 0.5)); put(bx, red, False); bevel(bx, 0.012, 3)
    r1 = cube((0.175, 0.04, 0.155), (0.38, 0.12, 0.27), (0, 0, 0.5)); put(r1, gold, False)
    r2 = cube((0.04, 0.175, 0.155), (0.38, 0.12, 0.27), (0, 0, 0.5)); put(r2, gold, False)
    # starfish
    st = mat("star", srgb("#ff8a3d"), 0.6)
    for (x, y) in ((0.05, 0.28), (-0.5, 0.12)):
        for i in range(5):
            a = 2 * math.pi * i / 5
            arm = sph(0.03, (x + 0.035 * math.cos(a), y + 0.035 * math.sin(a), 0.2)); arm.scale = (1.6, 0.6, 0.4); arm.rotation_euler = (0, 0, a); put(arm, st)
    return 1.1
MODELS_ICONS["ic-island"] = island

# ================================================================ 聖誕祝福：雪地小教堂
def chapel():
    snow = add_bump(mat("snow", srgb("#e4eef8"), 0.55, sss=0.25), 6, 0.3, "noise", 0.04, 3.0)
    wall = add_bump(mat("wall", srgb("#ecd6b5"), 0.7), 25, 0.12)
    roof = add_bump(mat("roof", srgb("#a8141c"), 0.3, coat=0.5), 22, 0.5, "wave:Y", 0.01, 0.5, "Object")
    woodm = add_bump(mat("door", srgb("#7a4420"), 0.5), 30, 0.4, "wave:X", 0.01, 0.5, "Object")
    win = glow("win", srgb("#ffc45e"), 9.0)
    gold = mat("gold", srgb("#f3c45a"), 0.2, metal=1.0)
    fir = add_bump(mat("fir", srgb("#1f7a44"), 0.5), 40, 0.4)
    # snow ground
    g = sph(1.0, (0, 0, 0)); g.scale = (1.05, 0.95, 0.12); put(g, snow); subsurf(g, 1)
    W, D, H = 0.62, 0.9, 0.52
    b = cube((W, D, H), (0, -0.05, H / 2 + 0.06)); put(b, wall, False); bevel(b, 0.02, 3)
    r = prism(W + 0.14, D + 0.12, 0.42, (0, -0.05, H + 0.05), roof); bevel(r, 0.015, 2)
    # snow along the roof ridge and eaves
    for k in range(9):
        y = -0.05 - (D + 0.1) / 2 + k * (D + 0.1) / 8
        sp = sph(0.065, (0, y, H + 0.46)); sp.scale = (1.2, 1.3, 0.7); put(sp, snow)
    # tower at the front
    T = 0.3; ty = -0.05 + D / 2 - T / 2 + 0.03
    t = cube((T, T, 0.55), (0, ty, H + 0.34)); put(t, wall, False); bevel(t, 0.015, 3)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=T * 0.78, radius2=0, depth=0.45, location=(0, ty, H + 0.83), rotation=(0, 0, math.pi / 4))
    sp = bpy.context.object; put(sp, roof, False)
    cv = cube((0.03, 0.03, 0.22), (0, ty, H + 1.15)); put(cv, gold, False)
    ch = cube((0.13, 0.03, 0.03), (0, ty, H + 1.19)); put(ch, gold, False)
    # round window on tower + belfry opening
    rw = cyl(0.06, 0.02, (0, ty + T / 2 + 0.005, H + 0.42), 32, rotation=(math.pi / 2, 0, 0)); put(rw, win)
    rr = bpy.ops.mesh.primitive_torus_add(major_radius=0.066, minor_radius=0.012, location=(0, ty + T / 2 + 0.012, H + 0.42), rotation=(math.pi / 2, 0, 0)); put(bpy.context.object, gold)
    # arched door
    fy = -0.05 + D / 2 + 0.008
    dd = cube((0.16, 0.02, 0.2), (0, fy, 0.16)); put(dd, woodm, False)
    da = cyl(0.08, 0.02, (0, fy, 0.26), 32, rotation=(math.pi / 2, 0, 0)); put(da, woodm)
    for x in (-0.12, 0.12): pass
    # wreath on door
    bpy.ops.mesh.primitive_torus_add(major_radius=0.045, minor_radius=0.014, location=(0, fy + 0.015, 0.22), rotation=(math.pi / 2, 0, 0)); put(bpy.context.object, fir)
    # side windows (glowing, arched)
    for y in (-0.3, 0.05):
        wv = cube((0.02, 0.1, 0.16), (W / 2 + 0.003, y, 0.32)); put(wv, win, False)
        wa = cyl(0.05, 0.02, (W / 2 + 0.003, y, 0.4), 24, rotation=(0, math.pi / 2, 0)); put(wa, win)
    # little fir trees with snow
    for (x, y, s) in ((-0.62, 0.25, 1.0), (0.6, -0.4, 0.8), (-0.55, -0.45, 0.75)):
        for k in range(3):
            bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.17 * s * (1 - k * 0.25), radius2=0, depth=0.28 * s, location=(x, y, 0.15 + k * 0.13 * s))
            c = bpy.context.object; put(c, fir)
        cap = sph(0.04 * s, (x, y, 0.15 + 0.4 * s)); put(cap, snow)
    return 1.45
MODELS_ICONS["ic-chapel"] = chapel

# ================================================================ 靈魂伴侶：兩顆蓬蓬愛心
def hearts():
    red = add_bump(mat("h1", srgb("#c8103e"), 0.1, coat=1.0, sss=0.03), 3, 0.05)
    pink = add_bump(mat("h2", srgb("#f25c8e"), 0.12, coat=1.0, sss=0.03), 3, 0.05)
    gold = mat("gold", srgb("#f3c45a"), 0.2, metal=1.0)
    h1 = pillow_heart(0.6, 0.15, red); h1.location = (-0.12, 0.05, 0.05); h1.rotation_euler = (0.08, -0.18, 0.12)
    h2 = pillow_heart(0.45, 0.12, pink); h2.location = (0.33, -0.18, 0.32); h2.rotation_euler = (0.05, 0.3, -0.25)
    # sparkles
    for (x, y, z, s) in ((0.55, 0.1, 1.05, 1.0), (-0.62, 0.0, 0.95, 0.7), (0.62, 0.05, 0.45, 0.55)):
        for rot in (0, math.pi / 2):
            bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.035 * s, radius2=0, depth=0.22 * s, location=(x, y, z), rotation=(0, rot, 0))
            put(bpy.context.object, gold, False)
            bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.035 * s, radius2=0, depth=0.22 * s, location=(x, y, z), rotation=(math.pi, rot, 0))
            put(bpy.context.object, gold, False)
    return 1.1
MODELS_ICONS["ic-hearts"] = hearts

# ================================================================ 無人機秀：聖誕燈無人機
def drone():
    shell = mat("shell", srgb("#e9edf3"), 0.18, coat=0.8)
    dark = mat("dark", srgb("#2b2f36"), 0.35)
    glass = mat("glass", srgb("#0d1b2a"), 0.05, coat=1.0)
    blade = mat("blade", srgb("#c9d1db"), 0.3)
    leds = [glow("l1", srgb("#ff1f3d"), 6), glow("l2", srgb("#19d873"), 6), glow("l3", srgb("#ffb800"), 6), glow("l4", srgb("#3b9bff"), 6)]
    z0 = 0.42
    b = cube((0.5, 0.62, 0.17), (0, 0, z0)); put(b, shell, False); bevel(b, 0.07, 5)
    dm = sph(0.17, (0, 0.06, z0 + 0.07)); dm.scale = (1, 1.2, 0.45); put(dm, glass)
    # gimbal camera
    gm = sph(0.07, (0, 0.27, z0 - 0.1)); put(gm, dark)
    ln = cyl(0.035, 0.03, (0, 0.335, z0 - 0.1), 32, rotation=(math.pi / 2, 0, 0)); put(ln, glass)
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        a = math.atan2(sy, sx); ex, ey = 0.62 * math.cos(a), 0.62 * math.sin(a)
        arm = cube((0.62, 0.07, 0.05), (ex / 2, ey / 2, z0 + 0.02), (0, 0, a)); put(arm, shell, False); bevel(arm, 0.02, 3)
        mo = cyl(0.065, 0.09, (ex, ey, z0 + 0.06), 32); put(mo, dark); bevel(mo, 0.01, 2)
        # two-blade rotor
        for k in (0, math.pi):
            bl = sph(0.2, (0, 0, 0)); bl.scale = (1.0, 0.12, 0.03)
            bl.location = (ex + 0.17 * math.cos(a * 2 + k + 0.4), ey + 0.17 * math.sin(a * 2 + k + 0.4), z0 + 0.12); bl.rotation_euler = (0.08, 0, a * 2 + k + 0.4); put(bl, blade)
        hub = cyl(0.03, 0.03, (ex, ey, z0 + 0.12), 24); put(hub, dark)
        # LED under each motor + landing leg
        l = sph(0.06, (ex, ey, z0 - 0.03)); put(l, leds[i])
        rg = cyl(0.27, 0.03, (ex, ey, z0 + 0.12), 48); put(rg, leds[i]); hole = cyl(0.25, 0.2, (ex, ey, z0 + 0.12), 48); boolean(rg, hole)
        leg = cyl(0.018, 0.26, (ex * 0.55, ey * 0.55, z0 - 0.15), 16); put(leg, dark)
        ft = sph(0.03, (ex * 0.55, ey * 0.55, z0 - 0.28)); put(ft, dark)
    # LED strip on the front
    for k in range(5):
        l = sph(0.018, (-0.12 + k * 0.06, 0.315, z0 - 0.01)); put(l, leds[k % 4])
    return 0.9
MODELS_ICONS["ic-drone"] = drone

# ================================================================ 粒子聖誕樹：發光粒子組成的樹
def ptree():
    random.seed(7)
    cols = [glow("p_g", srgb("#ffb800"), 4), glow("p_r", srgb("#ff1f3d"), 4), glow("p_w", srgb("#fff1c9"), 5),
            glow("p_gr", srgb("#19d873"), 4), glow("p_b", srgb("#3b9bff"), 4)]
    leafy = mat("pt_core", srgb("#145a36"), 0.35, coat=0.4)
    gold = mat("gold", srgb("#f3c45a"), 0.18, metal=1.0, emit=srgb("#ffcf55"), strength=1.5)
    H, R = 1.35, 0.55
    # faint inner cone so the particles read as a tree on a light background
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=R * 0.78, radius2=0.0, depth=H * 0.92, location=(0, 0, 0.12 + H * 0.46))
    put(bpy.context.object, leafy)
    # spiral garlands of particles
    for g, off in enumerate((0.0, math.pi)):
        n = 46
        for i in range(n):
            t = i / n; z = 0.12 + t * H * 0.9; r = R * (1 - t) + 0.03
            a = off + t * 4.2 * math.pi
            o = ico(0.032 * (1.15 - 0.4 * t), (r * math.cos(a), r * math.sin(a), z), 2); put(o, cols[g])
    # scattered sparkles
    for i in range(70):
        t = random.random() ** 0.8; z = 0.12 + t * H * 0.9; r = R * (1 - t) * random.uniform(0.85, 1.08) + 0.02
        a = random.uniform(0, 2 * math.pi)
        o = ico(random.uniform(0.014, 0.026), (r * math.cos(a), r * math.sin(a), z), 1); put(o, random.choice(cols[1:]))
    # star on top (extruded 5-point star)
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5; rr = 0.17 if i % 2 == 0 else 0.07
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    v = [(x, -0.035, z) for (x, z) in pts] + [(x, 0.035, z) for (x, z) in pts] + [(0, -0.06, 0), (0, 0.06, 0)]
    f = []
    for i in range(10):
        j = (i + 1) % 10
        f.append((i, j, j + 10, i + 10)); f.append((j, i, 20)); f.append((i + 10, j + 10, 21))
    s = mesh_obj("star", v, f, gold, False); s.location = (0, 0, 0.12 + H * 0.95)
    bevel(s, 0.008, 2)
    # base ring of light
    bpy.ops.mesh.primitive_torus_add(major_radius=R * 0.9, minor_radius=0.012, location=(0, 0, 0.06)); put(bpy.context.object, cols[0])
    return 1.5
MODELS_ICONS["ic-ptree"] = ptree
