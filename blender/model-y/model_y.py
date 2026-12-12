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
decal("Intake", M_TRIM, (-0.4, 0, 0.34), (0.10, 1.10), cuts=(4, 40))

# ---------- 後照鏡 ----------
for sgn in (1, -1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1,
                                         location=(1.38, sgn * 1.00, 1.10))
    mir = bpy.context.object; mir.name = "Mirror"
    mir.scale = (0.10, 0.11, 0.065); mir.data.materials.append(M_PAINT)
    bpy.ops.object.shade_smooth()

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
    return parts

for x in (FX, FX + WB):
    for y in (TRACK, -TRACK):
        wheel(x, y)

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

if bpy.app.background:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "model_y.blend"))
    for name, loc, tgt in [("preview_front34.png", (-4.6, -6.2, 2.1), (2.0, 0, 0.75)),
                           ("preview_rear34.png", (9.6, -5.8, 2.0), (2.6, 0, 0.75)),
                           ("preview_side.png", (2.4, -10.5, 0.9), (2.4, 0, 0.8))]:
        cam.location = loc; look_at(cam, tgt)
        scn.render.filepath = os.path.join(OUT, name)
        bpy.ops.render.render(write_still=True)
