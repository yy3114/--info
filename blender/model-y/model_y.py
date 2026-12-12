"""
Blender 腳本：中型電動跨界休旅（Model Y 比例），無任何品牌標誌。
用法：
  blender --background --python model_y.py            # 產生 .blend + 預覽圖
  或在 Blender「Scripting」分頁直接執行
尺寸依原廠公開規格：全長 4.751 m、全寬 1.921 m、全高 1.624 m、軸距 2.890 m
"""
import bpy, bmesh, math, os
from mathutils import Vector

OUT = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else bpy.path.abspath("//")

# ---------- 清場 ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

# ---------- 材質 ----------
def mat(name, color, metal=0.0, rough=0.4, emit=None, coat=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = 6.0
    return m

M_PAINT = mat("Paint_PearlWhite", (0.09, 0.095, 0.105), 0.4, 0.33, coat=1.0)  # 名稱保留供網頁換色；預設深灰金屬
M_GLASS = mat("Glass_Black", (0.003, 0.003, 0.004), 0.0, 0.06, coat=0.0)
M_GLASS.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.25
M_TRIM  = mat("Trim_Black", (0.015, 0.015, 0.015), 0.0, 0.5)
M_HEAD  = mat("Headlight", (0.9, 0.9, 0.95), 0.0, 0.1, emit=(1, 1, 1))
M_TAIL  = mat("Taillight", (0.4, 0.0, 0.0), 0.0, 0.15, emit=(1, 0.02, 0.01))
M_TIRE  = mat("Tire", (0.02, 0.02, 0.02), 0.0, 0.85)
M_RIM   = mat("Rim_Graphite", (0.10, 0.10, 0.11), 0.8, 0.35)
M_LENS  = mat("Lens_Dark", (0.01, 0.01, 0.012), 0.0, 0.05, coat=1.0)
M_FLOOR = mat("Floor", (0.6, 0.6, 0.62), 0.0, 0.6)

# ---------- 車身剖面關鍵站（x 由車頭往後, 單位 m）----------
# x, 底高, 腰線高, 頂高, 車身半寬, 頂部半寬
K = [
    (0.00, 0.32, 0.62, 0.66, 0.60, 0.45),
    (0.06, 0.24, 0.76, 0.80, 0.84, 0.62),
    (0.22, 0.19, 0.85, 0.89, 0.93, 0.72),
    (0.60, 0.18, 0.93, 0.97, 0.955, 0.78),
    (1.00, 0.18, 1.00, 1.04, 0.960, 0.80),
    (1.25, 0.18, 1.03, 1.07, 0.960, 0.80),
    (1.75, 0.18, 1.05, 1.42, 0.960, 0.74),
    (2.20, 0.18, 1.07, 1.60, 0.960, 0.70),
    (2.60, 0.18, 1.08, 1.624, 0.960, 0.70),
    (3.30, 0.18, 1.10, 1.58, 0.958, 0.69),
    (3.90, 0.19, 1.12, 1.48, 0.950, 0.66),
    (4.40, 0.23, 1.13, 1.34, 0.930, 0.60),
    (4.62, 0.31, 1.10, 1.17, 0.880, 0.52),
    (4.72, 0.41, 1.04, 1.07, 0.800, 0.50),
    (4.751, 0.47, 0.98, 1.00, 0.680, 0.45),
]

def interp(x, idx):
    """C1 連續的 Hermite（Catmull-Rom 斜率）插值，避免曲面出現波紋"""
    X = [k[0] for k in K]; Y = [k[idx] for k in K]; n = len(K)
    def slope(i):
        if i == 0: return (Y[1] - Y[0]) / (X[1] - X[0])
        if i == n - 1: return (Y[-1] - Y[-2]) / (X[-1] - X[-2])
        return (Y[i + 1] - Y[i - 1]) / (X[i + 1] - X[i - 1])
    for i in range(n - 1):
        if X[i] <= x <= X[i + 1]:
            h = X[i + 1] - X[i]; t = (x - X[i]) / h
            h00 = 2*t**3 - 3*t**2 + 1; h10 = t**3 - 2*t**2 + t
            h01 = -2*t**3 + 3*t**2;    h11 = t**3 - t**2
            return h00*Y[i] + h10*h*slope(i) + h01*Y[i+1] + h11*h*slope(i+1)
    return Y[-1]

def section(x):
    zb, zl, zt, w, wt = (interp(x, i) for i in range(1, 6))
    g = zt - zl
    half = [
        (0.0, zb), (0.6 * w, zb), (0.93 * w, zb + 0.03),
        (w, zb + 0.35 * (zl - zb)), (0.99 * w, zl - 0.06), (0.965 * w, zl),
        (0.93 * w + (wt - 0.93 * w) * 0.35, zl + 0.30 * g),
        (wt, zl + 0.80 * g), (0.65 * wt, zt - 0.015), (0.0, zt),
    ]
    ring = half + [(-y, z) for y, z in reversed(half[1:-1])]
    return [(x, y, z) for y, z in ring]

N = 70
xs = [K[-1][0] * (i / (N - 1)) for i in range(N)]
verts, faces = [], []
for x in xs:
    verts += section(x)
R = len(section(0))
for s in range(N - 1):
    for i in range(R):
        a = s * R + i; b = s * R + (i + 1) % R
        faces.append((a, b, b + R, a + R))
faces.append(tuple(reversed(range(R))))                        # 車頭封口
faces.append(tuple(range((N - 1) * R, N * R)))                 # 車尾封口

me = bpy.data.meshes.new("Body"); me.from_pydata(verts, [], faces)
body = bpy.data.objects.new("Body", me); scn.collection.objects.link(body)
for m in (M_PAINT, M_GLASS, M_TRIM):
    me.materials.append(m)
for fi in range(len(faces) - 2):
    st, seg = divmod(fi, R)
    xm = (xs[st] + xs[st + 1]) / 2
    if 1.23 < xm < 4.63 and 5 <= seg <= 12:
        me.polygons[fi].material_index = 1                      # 全黑玻璃艙（含玻璃車頂）
    elif 1.25 < xm < 4.10 and seg in (0, 1, 16, 17):
        me.polygons[fi].material_index = 2                      # 底部黑色飾條
# ---------- 零件分區（依剖面站位 x 與剖面段 seg）----------
PARTS = ["floor", "front_bumper", "hood", "fender_R", "fender_L", "door_FR", "door_FL", "door_RR", "door_RL",
         "quarter_R", "quarter_L", "windshield", "roof_glass", "rear_glass", "rear"]
SIDE_R, SIDE_L, TOP = {2, 3, 4}, {13, 14, 15}, set(range(5, 13))
def part_of(xm, seg):
    if seg in (0, 1, 16, 17): return "floor"
    if xm < 0.28: return "front_bumper"
    if xm > 4.50 and not (seg in TOP and xm < 4.63): return "rear"
    if seg in TOP:
        if xm < 1.23: return "hood"
        return "windshield" if xm < 2.10 else "roof_glass" if xm < 3.95 else "rear_glass"
    side = "R" if seg in SIDE_R else "L"
    if xm < 1.23: return "fender_" + side
    if xm < 2.50: return "door_F" + side
    if xm < 3.55: return "door_R" + side
    return "quarter_" + side
pa = me.attributes.new("part", "INT", "FACE")
for fi in range(len(faces)):
    if fi >= len(faces) - 2:
        pa.data[fi].value = PARTS.index("front_bumper" if fi == len(faces) - 2 else "rear"); continue
    st, seg = divmod(fi, R)
    pa.data[fi].value = PARTS.index(part_of((xs[st] + xs[st + 1]) / 2, seg))
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
bpy.context.view_layer.objects.active = body
sub = body.modifiers.new("Sub", "SUBSURF"); sub.levels = 2
bpy.ops.object.modifier_apply(modifier="Sub")

# ---------- 輪拱 ----------
WB, FX, RT, TRACK = 2.890, 0.93, 0.362, 0.818
for i, x in enumerate((FX, FX + WB)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.415, depth=2.4,
                                        location=(x, 0, RT), rotation=(math.pi / 2, 0, 0))
    cut = bpy.context.object
    bpy.context.view_layer.objects.active = body
    bo = body.modifiers.new(f"Arch{i}", "BOOLEAN"); bo.object = cut; bo.operation = "DIFFERENCE"
    bpy.ops.object.modifier_apply(modifier=bo.name)
    bpy.data.objects.remove(cut)

bpy.context.view_layer.objects.active = body; body.select_set(True)
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))   # 輪拱切口保持銳利，避免平滑瑕疵

# ---------- 燈組 / 進氣口：細分平面 + Shrinkwrap 貼合車身 ----------
def decal(name, m, loc, size, tilt=0.0, cuts=(3, 24), offset=0.004, axis="X"):
    """在車身外側放一片細分平面，沿軸向投影貼到車身上"""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=cuts[0], y_subdivisions=cuts[1], size=1, location=loc)
    o = bpy.context.object; o.name = name; o.scale = (*size, 1)
    o.rotation_mode = "ZYX"; o.rotation_euler = (0, math.pi / 2, tilt)  # 面朝 X 軸，tilt 為面內傾角
    o.data.materials.append(m)
    sw = o.modifiers.new("Wrap", "SHRINKWRAP"); sw.target = body
    sw.wrap_method = "PROJECT"; sw.use_project_z = True   # 平面法線（區域 Z）= 世界 X
    sw.use_negative_direction = True; sw.use_positive_direction = True; sw.offset = offset
    bpy.ops.object.shade_smooth()
    return o

decal("LightBar", M_HEAD, (-0.4, 0, 0.785), (0.012, 1.62), cuts=(2, 80), offset=0.006)   # 貫穿式燈條
for sgn in (1, -1):
    decal("HeadlampLens", M_LENS, (-0.4, sgn * 0.70, 0.56), (0.075, 0.24), tilt=sgn * 0.05, cuts=(4, 16))
    decal("HeadlampDRL", M_HEAD, (-0.4, sgn * 0.70, 0.60), (0.012, 0.22), tilt=sgn * 0.05, cuts=(2, 16), offset=0.007)
decal("Taillight", M_TAIL, (5.2, 0, 1.0), (0.035, 1.66), cuts=(3, 60))
decal("Intake", M_TRIM, (-0.4, 0, 0.38), (0.08, 1.05), cuts=(4, 40))

# ---------- 後照鏡 ----------
for sgn in (1, -1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1,
                                         location=(1.38, sgn * 1.00, 1.10))
    mir = bpy.context.object; mir.name = "Mirror"
    mir.scale = (0.10, 0.11, 0.065); mir.data.materials.append(M_PAINT)
    bpy.ops.object.shade_smooth()

# ---------- 套用貼花，再把車身依 part 屬性拆成獨立零件 ----------
for o in list(scn.objects):
    if any(m.type == "SHRINKWRAP" for m in o.modifiers):
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier="Wrap")

def split_body():
    out = {}
    vals = [0] * len(body.data.polygons); body.data.attributes["part"].data.foreach_get("value", vals)
    for pid, name in enumerate(PARTS):
        if pid not in vals: continue
        o = body.copy(); o.data = body.data.copy(); o.name = o.data.name = name
        scn.collection.objects.link(o)
        bm = bmesh.new(); bm.from_mesh(o.data); lay = bm.faces.layers.int["part"]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[lay] != pid], context="FACES")
        bm.to_mesh(o.data); bm.free()
        sol = o.modifiers.new("Thick", "SOLIDIFY"); sol.thickness = 0.008; sol.offset = -1
        out[name] = o
    bpy.data.objects.remove(body)
    return out
P = split_body()
# 貼花與後照鏡跟著所屬鈑件一起移動
def attach(child, parent):
    mw = child.matrix_world.copy(); child.parent = parent; child.matrix_world = mw
for o in list(scn.objects):
    if o.name.startswith(("LightBar", "HeadlampLens", "HeadlampDRL", "Intake")): attach(o, P["front_bumper"])
    if o.name.startswith("Taillight"): attach(o, P["rear"])
    if o.name.startswith("Mirror"): attach(o, P["door_FR" if o.location.y > 0 else "door_FL"])

EXPLODE = {   # 拆解位移（公尺；Blender 座標：-X 為車頭、+Z 向上）
    "front_bumper": (-1.0, 0, 0), "hood": (-0.25, 0, 0.95),
    "fender_R": (-0.25, 0.75, 0.1), "fender_L": (-0.25, -0.75, 0.1),
    "door_FR": (0, 0.95, 0.05), "door_FL": (0, -0.95, 0.05),
    "door_RR": (0.15, 0.95, 0.05), "door_RL": (0.15, -0.95, 0.05),
    "quarter_R": (0.35, 0.75, 0.1), "quarter_L": (0.35, -0.75, 0.1),
    "windshield": (-0.45, 0, 1.05), "roof_glass": (0, 0, 1.45), "rear_glass": (0.55, 0, 1.05),
    "rear": (1.0, 0, 0.1), "floor": (0, 0, -1.25),
}
for k, v in EXPLODE.items():
    if k in P: P[k]["explode"] = v

# ---------- 車輪 ----------
def wheel(x, y):
    side = 1 if y > 0 else -1
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=RT, depth=0.255,
                                        location=(x, y, RT), rotation=(math.pi / 2, 0, 0))
    t = bpy.context.object; t.name = "Tire"; t.data.materials.append(M_TIRE)
    bv = t.modifiers.new("Bevel", "BEVEL"); bv.width = 0.05; bv.segments = 5
    bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.262, depth=0.02,
                                        location=(x, y + side * 0.125, RT), rotation=(math.pi / 2, 0, 0))
    r = bpy.context.object; r.name = "Rim"; r.data.materials.append(M_RIM)
    parts = [t, r]
    for k in range(5):                                           # 五輻
        a = k * 2 * math.pi / 5
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + 0.12 * math.cos(a), y + side * 0.14,
                                                          RT + 0.12 * math.sin(a)),
                                        rotation=(0, -a, 0))
        s = bpy.context.object; s.scale = (0.24, 0.025, 0.07); s.rotation_euler[1] -= 0.35; s.data.materials.append(M_TRIM)
        parts.append(s)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.05, depth=0.03,
                                        location=(x, y + side * 0.15, RT), rotation=(math.pi / 2, 0, 0))
    c = bpy.context.object; c.data.materials.append(M_TRIM); parts.append(c)
    for o in parts:
        o["explode"] = (0, side * 1.25, 0)
    t.name = f"wheel_{'F' if x < 2 else 'R'}{'R' if side > 0 else 'L'}"
    return parts

for x in (FX, FX + WB):
    for y in (TRACK, -TRACK):
        wheel(x, y)

# ---------- 內部零件（示意，非原廠圖面）----------
M_BATT  = mat("Battery", (0.10, 0.13, 0.18), 0.6, 0.45)
M_CELL  = mat("Cell_Orange", (0.85, 0.35, 0.05), 0.2, 0.5)
M_ALU   = mat("Aluminium", (0.62, 0.63, 0.65), 1.0, 0.35)
M_STEEL = mat("Steel", (0.45, 0.45, 0.46), 1.0, 0.25)
M_CALI  = mat("Caliper", (0.55, 0.03, 0.03), 0.3, 0.35)
M_SEAT  = mat("Seat", (0.03, 0.03, 0.035), 0.0, 0.6)
M_SCREEN= mat("Screen", (0.02, 0.05, 0.10), 0.0, 0.1, emit=(0.15, 0.35, 0.7))
def box(name, loc, size, m, ex, rot=(0, 0, 0), bevel=0.01):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = size; o.data.materials.append(m)
    if bevel:
        b = o.modifiers.new("Bevel", "BEVEL"); b.width = bevel; b.segments = 2
    o["explode"] = ex; return o
def cyl(name, loc, r, d, m, ex, rot=(math.pi / 2, 0, 0), v=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.data.materials.append(m); bpy.ops.object.shade_smooth()
    o["explode"] = ex; return o

# 底盤電池組（含模組示意）
box("battery_pack", (2.38, 0, 0.26), (2.45, 1.46, 0.14), M_BATT, (0, 0, -0.6), bevel=0.02)
for i in range(4):
    for j in range(2):
        box(f"battery_module_{i}{j}", (1.42 + i * 0.64, (j - 0.5) * 0.70, 0.34), (0.56, 0.62, 0.025), M_CELL, (0, 0, -0.6), bevel=0.004)
# 前後驅動單元（雙馬達）與半軸
for x, nm, r in ((FX, "front_motor", 0.12), (FX + WB, "rear_motor", 0.14)):
    cyl(nm, (x + 0.05, 0.10, RT + 0.02), r, 0.36, M_ALU, (0, 0, -0.4))
    box(nm + "_gearbox", (x - 0.06, -0.14, RT + 0.02), (0.30, 0.20, 0.26), M_ALU, (0, 0, -0.4), bevel=0.03)
    for sgn in (1, -1):
        cyl(nm + f"_shaft_{'R' if sgn > 0 else 'L'}", (x, sgn * 0.45, RT), 0.025, 0.55, M_STEEL, (0, 0, -0.4))
# 煞車碟盤、卡鉗、避震器
for x in (FX, FX + WB):
    for sgn in (1, -1):
        tag = f"{'F' if x < 2 else 'R'}{'R' if sgn > 0 else 'L'}"
        cyl("brake_disc_" + tag, (x, sgn * 0.70, RT), 0.17, 0.028, M_STEEL, (0, sgn * 0.85, 0), v=48)
        box("caliper_" + tag, (x + 0.13, sgn * 0.70, RT + 0.08), (0.06, 0.07, 0.14), M_CALI, (0, sgn * 0.85, 0), rot=(0, 0.6, 0))
        cyl("strut_" + tag, (x, sgn * 0.62, RT + 0.32), 0.045, 0.48, M_STEEL, (0, sgn * 0.45, 0.45), rot=(0, 0, 0))
        cyl("spring_" + tag, (x, sgn * 0.62, RT + 0.28), 0.075, 0.22, M_CALI, (0, sgn * 0.45, 0.45), rot=(0, 0, 0))
# 座椅（駕駛座在 -Y，左駕）
def seat(tag, x, y, w=0.50):
    box("seat_cushion_" + tag, (x, y, 0.50), (0.50, w, 0.12), M_SEAT, (0, 0, 0.55), bevel=0.04)
    box("seat_back_" + tag, (x + 0.27, y, 0.80), (0.12, w, 0.60), M_SEAT, (0, 0, 0.55), rot=(0, -0.2, 0), bevel=0.04)
    box("seat_head_" + tag, (x + 0.33, y, 1.17), (0.08, w * 0.5, 0.16), M_SEAT, (0, 0, 0.55), bevel=0.03)
seat("FL", 2.05, -0.38); seat("FR", 2.05, 0.38)
for k, y in enumerate((-0.47, 0, 0.47)):
    seat(f"R{k}", 3.08, y, 0.44)
# 儀表板、中控螢幕、方向盤
box("dashboard", (1.48, 0, 0.88), (0.38, 1.62, 0.22), M_SEAT, (-0.35, 0, 0.5), bevel=0.05)
box("center_screen", (1.62, 0, 1.08), (0.02, 0.38, 0.24), M_SCREEN, (-0.35, 0, 0.5), rot=(0, -0.25, 0), bevel=0.005)
bpy.ops.mesh.primitive_torus_add(major_radius=0.17, minor_radius=0.018, location=(1.72, -0.38, 0.98), rotation=(0, math.radians(70), 0))
sw_ = bpy.context.object; sw_.name = "steering_wheel"; sw_.data.materials.append(M_SEAT); sw_["explode"] = (-0.35, 0, 0.5)
bpy.ops.object.shade_smooth()

# 拆解程度 0–1 的驅動：每個有 explode 屬性的零件，記下原位
for o in scn.objects:
    if "explode" in o:
        o["home"] = tuple(o.location)
def set_explode(t):
    for o in scn.objects:
        if "explode" in o and o.parent is None:
            o.location = Vector(o["home"]) + t * Vector(o["explode"])
        if o.name.startswith("Plane"):
            o.location.z = -1.15 * t                             # 地面跟著下降，底盤零件才不會沉到地下
    bpy.context.view_layer.update()

# ---------- 地面、燈光、相機 ----------
bpy.ops.mesh.primitive_plane_add(size=60, location=(2.4, 0, 0))
bpy.context.object.data.materials.append(M_FLOOR)

world = bpy.data.worlds.new("World"); scn.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.75, 0.8, 0.88, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8

bpy.ops.object.light_add(type="SUN", rotation=(math.radians(50), 0, math.radians(-30)))
bpy.context.object.data.energy = 3.5; bpy.context.object.data.angle = math.radians(8)
bpy.ops.object.light_add(type="AREA", location=(2.4, 0, 6))
bpy.context.object.data.energy = 800; bpy.context.object.data.size = 6

def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()

bpy.ops.object.camera_add(location=(-4.6, -6.2, 2.1))
cam = bpy.context.object; cam.data.lens = 50; look_at(cam, (2.0, 0, 0.75)); scn.camera = cam

# ---------- 算圖設定 ----------
scn.render.engine = "CYCLES"
scn.cycles.device = "CPU"; scn.cycles.samples = 96; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 1600, 900
scn.view_settings.view_transform = "AgX"

if bpy.app.background and os.environ.get("EXPLODE_TEST"):      # 快速檢查拆解圖
    scn.cycles.samples = 24; scn.render.resolution_x, scn.render.resolution_y = 1200, 750
    set_explode(1.0); cam.location = (-6.5, -10.0, 5.6); look_at(cam, (2.3, 0, 0.7))
    scn.render.filepath = os.environ["EXPLODE_TEST"]; bpy.ops.render.render(write_still=True)
elif bpy.app.background:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "model_y.blend"))
    for name, loc, tgt in [("preview_front34.png", (-4.6, -6.2, 2.1), (2.0, 0, 0.75)),
                           ("preview_rear34.png", (9.6, -5.8, 2.0), (2.6, 0, 0.75)),
                           ("preview_side.png", (2.4, -10.5, 0.9), (2.4, 0, 0.8))]:
        cam.location = loc; look_at(cam, tgt)
        scn.render.filepath = os.path.join(OUT, name)
        bpy.ops.render.render(write_still=True)
