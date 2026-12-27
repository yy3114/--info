"""巷口麵攤：大家來找碴。用 Blender (bpy) 程序化建出整個場景。
用法: python build_scene.py OUTDIR [--width 2400] [--samples 80] [--only A|B] [--norender]
產出: noodle-stall.blend（場景「圖A」「圖B」）、a.png、b.png、spots.json
"""
import bpy, bmesh, math, random, json, sys, os
from mathutils import Matrix, Vector
from contextlib import contextmanager
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[1:]
OUT = os.path.abspath(argv[0]); os.makedirs(OUT, exist_ok=True)
def opt(k, d): return type(d)(argv[argv.index(k)+1]) if k in argv else d
W = opt('--width', 2400); SAMPLES = opt('--samples', 80); ONLY = opt('--only', '')
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
SA = bpy.context.scene; SA.name = '圖A'
SB = bpy.data.scenes.new('圖B')

# ---------- collections ----------
def coll(name, scenes):
    c = bpy.data.collections.new(name)
    for s in scenes: s.collection.children.link(c)
    return c
C = {n: coll(n, (SA, SB)) for n in ('建築', '攤車', '桌椅', '機車', '街景', '燈光')}
DA, DB = coll('差異_A', (SA,)), coll('差異_B', (SB,))
COL = [C['建築']]; XF = [Matrix()]; DIFF = [None]
SPOTS = {}
@contextmanager
def group(name):
    COL.append(C[name]); yield; COL.pop()
@contextmanager
def at(x=0, y=0, z=0, rz=0, rx=0, ry=0, s=1):
    XF.append(XF[-1] @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Scale(s, 4)); yield; XF.pop()
@contextmanager
def only(side, key):
    COL.append(DA if side == 'A' else DB); DIFF.append(key); yield; COL.pop(); DIFF.pop()

# ---------- materials ----------
def mat(name, color, rough=.5, metal=0, noise=0, nscale=8, bump=0, bscale=60, emit=0, coat=0, trans=0, sub=0, dirt=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new
    col = (*color, 1); m.diffuse_color = col
    b.inputs['Base Color'].default_value = col
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Transmission Weight'].default_value = trans
    if sub: b.inputs['Subsurface Weight'].default_value = sub; b.inputs['Subsurface Scale'].default_value = .02
    if emit: b.inputs['Emission Color'].default_value = col; b.inputs['Emission Strength'].default_value = emit
    g = nt.nodes.new('ShaderNodeNewGeometry')
    if not emit:   # 表面使用痕跡：粗糙度不均
        q = nt.nodes.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = 11; q.inputs['Detail'].default_value = 8; q.inputs['Roughness'].default_value = .7
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = .35; mr.inputs['From Max'].default_value = .68; mr.inputs['To Min'].default_value = rough*(.92 if metal > .7 else .7); mr.inputs['To Max'].default_value = min(1, rough*(1.12 if metal > .7 else 1.45)+.01)
        L(g.outputs['Position'], q.inputs['Vector']); L(q.outputs['Fac'], mr.inputs['Value']); L(mr.outputs[0], b.inputs['Roughness'])
    if noise:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = nscale; n.inputs['Detail'].default_value = 6; n.inputs['Roughness'].default_value = .65
        r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .32; r.color_ramp.elements[1].position = .7
        d = dirt or tuple(c*(1-noise) for c in color)
        r.color_ramp.elements[0].color = (*d, 1); r.color_ramp.elements[1].color = col
        L(g.outputs['Position'], n.inputs['Vector']); L(n.outputs['Fac'], r.inputs['Fac']); L(r.outputs['Color'], b.inputs['Base Color'])
    if bump:
        n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = bscale; n2.inputs['Detail'].default_value = 4
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .01
        L(g.outputs['Position'], n2.inputs['Vector']); L(n2.outputs['Fac'], bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def brick_mat(name, c1, c2, mortar, w, h, axis='XZ', gap=.006, rough=.35, stain=.45, offset=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new; N = nt.nodes.new
    g = N('ShaderNodeNewGeometry'); s = N('ShaderNodeSeparateXYZ'); c = N('ShaderNodeCombineXYZ')
    L(g.outputs['Position'], s.inputs[0]); L(s.outputs[axis[0]], c.inputs[0]); L(s.outputs[axis[1]], c.inputs[1])
    t = N('ShaderNodeTexBrick'); t.inputs['Scale'].default_value = 1; t.inputs['Brick Width'].default_value = w; t.inputs['Row Height'].default_value = h
    t.inputs['Mortar Size'].default_value = gap; t.inputs['Mortar Smooth'].default_value = .2; t.offset = offset
    t.inputs['Color1'].default_value = (*c1, 1); t.inputs['Color2'].default_value = (*c2, 1); t.inputs['Mortar'].default_value = (*mortar, 1)
    L(c.outputs[0], t.inputs['Vector'])
    # 雨痕：垂直方向拉長的雜訊
    mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2.2, 2.2, .35); L(g.outputs['Position'], mp.inputs[0])
    n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.6; n.inputs['Detail'].default_value = 8; L(mp.outputs[0], n.inputs['Vector'])
    r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .38; r.color_ramp.elements[1].position = .62
    v = 1-stain; r.color_ramp.elements[0].color = (v, v*.95, v*.86, 1); r.color_ramp.elements[1].color = (1, 1, 1, 1)
    L(n.outputs['Fac'], r.inputs[0])
    mx = N('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
    L(t.outputs['Color'], mx.inputs[1]); L(r.outputs[0], mx.inputs[2]); L(mx.outputs[0], b.inputs['Base Color'])
    bp = N('ShaderNodeBump'); bp.invert = True; bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .006
    L(t.outputs['Fac'], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal']); b.inputs['Roughness'].default_value = rough
    return m

def asphalt():
    m = bpy.data.materials.new('柏油'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new; N = nt.nodes.new
    g = N('ShaderNodeNewGeometry')
    big = N('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = .75; big.inputs['Detail'].default_value = 5; L(g.outputs['Position'], big.inputs['Vector'])
    fine = N('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 90; fine.inputs['Detail'].default_value = 3; L(g.outputs['Position'], fine.inputs['Vector'])
    wet = N('ShaderNodeValToRGB'); wet.color_ramp.elements[0].position = .50; wet.color_ramp.elements[1].position = .60; L(big.outputs['Fac'], wet.inputs[0])
    wet.color_ramp.elements[0].color = (.78,)*3+(1,); wet.color_ramp.elements[1].color = (.16,)*3+(1,); L(wet.outputs[0], b.inputs['Roughness'])
    c = N('ShaderNodeValToRGB'); c.color_ramp.elements[0].color = (.045, .047, .055, 1); c.color_ramp.elements[1].color = (.15, .15, .16, 1); L(fine.outputs['Fac'], c.inputs[0])
    d = N('ShaderNodeValToRGB'); d.color_ramp.elements[0].position = .5; d.color_ramp.elements[1].position = .6; d.color_ramp.elements[1].color = (.45, .45, .5, 1); d.color_ramp.elements[0].color = (1, 1, 1, 1); L(big.outputs['Fac'], d.inputs[0])
    mx = N('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; L(c.outputs[0], mx.inputs[1]); L(d.outputs[0], mx.inputs[2]); L(mx.outputs[0], b.inputs['Base Color'])
    st = N('ShaderNodeMath'); st.operation = 'MULTIPLY'; L(fine.outputs['Fac'], st.inputs[0]); L(wet.outputs[0], st.inputs[1])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .7; bp.inputs['Distance'].default_value = .006; L(st.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return m

M = dict(
    tile=brick_mat('二丁掛磁磚', (.62, .50, .36), (.52, .40, .28), (.30, .27, .23), .24, .065),
    tile_side=brick_mat('二丁掛側牆', (.60, .48, .35), (.50, .39, .27), (.30, .27, .23), .24, .065, 'YZ'),
    mint=brick_mat('薄荷綠小方磚', (.30, .50, .43), (.24, .43, .37), (.42, .43, .38), .1, .1, gap=.004, offset=0, stain=.3),
    red_brick=brick_mat('紅磚', (.40, .13, .075), (.30, .09, .055), (.30, .27, .24), .23, .075, gap=.01, rough=.8),
    asphalt=asphalt(),
    concrete=mat('水泥', (.42, .41, .39), .85, noise=.45, nscale=3, bump=.35),
    steel=mat('不鏽鋼', (.72, .73, .74), .26, 1, bump=.04, bscale=30),
    steel_dark=mat('舊鐵', (.23, .24, .25), .5, .8, noise=.4),
    chrome=mat('鍍鉻', (.9, .9, .9), .08, 1),
    alu=mat('鐵捲門', (.36, .44, .47), .42, .45, noise=.35, nscale=2.5),
    red=mat('紅塑膠', (.72, .035, .025), .32, coat=.3, noise=.2),
    blue=mat('藍塑膠', (.02, .16, .62), .32, coat=.3, noise=.2),
    canvas_r=mat('帆布紅', (.66, .045, .03), .75, noise=.25, nscale=4, bump=.2, bscale=200),
    canvas_w=mat('帆布白', (.86, .80, .69), .75, noise=.2, nscale=4, bump=.2, bscale=200),
    white=mat('白瓷', (.90, .88, .83), .18, coat=.4),
    paper=mat('紙白', (.88, .85, .76), .8, noise=.08, nscale=3),
    black=mat('黑膠', (.018, .018, .02), .45),
    rubber=mat('橡膠', (.022, .022, .022), .85, bump=.2),
    ink=mat('墨字', (.03, .02, .02), .6), inkred=mat('紅字', (.68, .02, .015), .5),
    gold=mat('金字', (.95, .62, .12), .35, .3), wood=mat('木頭', (.36, .19, .085), .6, noise=.45, nscale=14),
    bamboo=mat('竹', (.66, .47, .22), .6, noise=.25, nscale=20),
    green=mat('葉', (.075, .24, .045), .5, noise=.5, nscale=12, sub=.1), terra=mat('陶盆', (.50, .18, .08), .8, noise=.3),
    pink=mat('花', (.90, .16, .30), .6), soil=mat('土', (.06, .035, .02), .95),
    teal=mat('機車烤漆', (.02, .30, .32), .2, coat=1), cream=mat('奶油烤漆', (.86, .76, .55), .25, coat=1),
    orange=mat('瓦斯橘', (.62, .60, .56), .45, .3, noise=.25), yellow=mat('警示黃', (.90, .56, .02), .55, noise=.25),
    noodle=mat('麵條', (.92, .72, .32), .45, sub=.15), soup=mat('湯', (.42, .20, .06), .06, coat=1),
    eggw=mat('蛋白', (.88, .74, .56), .35, sub=.2), yolk=mat('蛋黃', (.95, .42, .03), .4, sub=.2),
    soyegg=mat('滷蛋', (.33, .12, .04), .28, noise=.35, nscale=25, coat=.4), meat=mat('肉片', (.55, .26, .16), .5, noise=.4, nscale=40),
    tofu=mat('豆干', (.40, .19, .07), .5, noise=.3, nscale=40), kelp=mat('海帶', (.03, .09, .03), .3, coat=.4), scallion=mat('蔥花', (.25, .58, .10), .5),
    navy=mat('深藍布', (.05, .10, .30), .9), shirt=mat('淺藍布', (.30, .55, .78), .9, bump=.2, bscale=120), sock=mat('黃襪', (.95, .58, .05), .9, bump=.2, bscale=200),
    curtain=mat('窗簾', (.72, .42, .22), .9, emit=.45), curtain2=mat('亮窗', (1, .55, .20), .9, emit=1.0),
    sign=mat('招牌燈箱', (1, .66, .26), .5, emit=.62), bulb=mat('燈泡', (1, .60, .24), .4, emit=16), lamp=mat('路燈', (1, .72, .42), .4, emit=22),
    lantern=mat('燈籠', (.95, .06, .02), .6, emit=.28), bird=mat('麻雀', (.20, .105, .05), .8, noise=.5, nscale=30), birdb=mat('麻雀腹', (.62, .52, .40), .8),
    sauce=mat('辣醬', (.60, .06, .01), .25, coat=.6), soy=mat('醬油', (.05, .015, .008), .15, coat=.8), plate=mat('門牌', (.015, .22, .12), .4),
    skyblue=mat('水藍', (.16, .52, .66), .4), hill=mat('遠樓', (.23, .20, .28), .95, noise=.15, nscale=.3), eye=mat('貓眼', (.45, .62, .08), .1, coat=1), nose=mat('鼻', (.75, .25, .22), .5),
    redtail=mat('尾燈', (.7, .01, .01), .15, coat=1, emit=.2), headl=mat('大燈', (.95, .93, .82), .08, coat=1),
)
def glass():
    m = bpy.data.materials.new('玻璃'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    o = N('ShaderNodeOutputMaterial'); mx = N('ShaderNodeMixShader'); t = N('ShaderNodeBsdfTransparent'); g = N('ShaderNodeBsdfGlossy'); f = N('ShaderNodeLayerWeight')
    t.inputs[0].default_value = (.94, .98, .97, 1); g.inputs['Roughness'].default_value = .03; f.inputs[0].default_value = .12
    L(f.outputs['Fresnel'], mx.inputs[0]); L(t.outputs[0], mx.inputs[1]); L(g.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0]); return m
M['glass'] = glass()
def cat_mat():
    m = mat('橘貓', (.80, .34, .08), .85); nt = m.node_tree; N = nt.nodes.new; L = nt.links.new
    g = N('ShaderNodeTexCoord'); w = N('ShaderNodeTexWave'); w.bands_direction = 'Z'; w.inputs['Scale'].default_value = 6.5; w.inputs['Distortion'].default_value = 5; w.inputs['Detail Scale'].default_value = 1.6
    r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .25; r.color_ramp.elements[1].position = .5
    r.color_ramp.elements[0].color = (.52, .17, .03, 1); r.color_ramp.elements[1].color = (.95, .50, .16, 1)
    L(g.outputs['Object'], w.inputs[0]); L(w.outputs['Fac'], r.inputs[0]); L(r.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color']); return m
M['cat'] = cat_mat(); M['catw'] = mat('貓白毛', (.90, .82, .70), .9)
def steam_mat():
    m = bpy.data.materials.new('蒸氣'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    o = N('ShaderNodeOutputMaterial'); mx = N('ShaderNodeMixShader'); t = N('ShaderNodeBsdfTransparent'); e = N('ShaderNodeEmission'); e.inputs[0].default_value = (1, .86, .70, 1); e.inputs[1].default_value = 1.1
    tc = N('ShaderNodeTexCoord'); s = N('ShaderNodeSeparateXYZ'); L(tc.outputs['UV'], s.inputs[0])
    mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (3.2, 1.6, 1); L(tc.outputs['UV'], mp.inputs[0])
    n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.7; n.inputs['Detail'].default_value = 3; n.inputs['Distortion'].default_value = 1.2; L(mp.outputs[0], n.inputs['Vector'])
    r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .38; r.color_ramp.elements[1].position = .68; L(n.outputs['Fac'], r.inputs[0])
    def ma(op, a, b):
        x = N('ShaderNodeMath'); x.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: L(v, x.inputs[i])
        return x.outputs[0]
    u, v = s.outputs[0], s.outputs[1]
    ed = ma('MULTIPLY', ma('MULTIPLY', u, ma('SUBTRACT', 1, u)), 4); ve = ma('MULTIPLY', ma('SUBTRACT', 1, v), ma('MINIMUM', ma('MULTIPLY', v, 6), 1))
    L(ma('MULTIPLY', ma('MULTIPLY', r.outputs[0], ma('POWER', ed, 1.5)), ma('MULTIPLY', ve, .6)), mx.inputs[0])
    L(t.outputs[0], mx.inputs[1]); L(e.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0]); return m
M['steam'] = steam_mat()
def curtain_mat(name, c1, c2, e):
    m = mat(name, c2, .95, emit=e); nt = m.node_tree; N = nt.nodes.new; L = nt.links.new; b = nt.nodes['Principled BSDF']
    g = N('ShaderNodeNewGeometry'); w = N('ShaderNodeTexWave'); w.bands_direction = 'DIAGONAL'; w.inputs['Scale'].default_value = 4.2; w.inputs['Distortion'].default_value = 2.2; w.inputs['Detail Scale'].default_value = .6
    mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, .04); r = N('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (*c1, 1); r.color_ramp.elements[1].color = (*c2, 1)
    L(g.outputs['Position'], mp.inputs[0]); L(mp.outputs[0], w.inputs[0]); L(w.outputs['Fac'], r.inputs[0]); L(r.outputs[0], b.inputs['Base Color']); L(r.outputs[0], b.inputs['Emission Color']); return m
M['curtain'] = curtain_mat('窗簾', (.20, .08, .03), (.62, .32, .13), .45); M['curtain2'] = curtain_mat('亮窗簾', (.50, .19, .05), (1, .56, .20), .85)
M['leafdry'] = mat('落葉', (.55, .26, .05), .7, noise=.5, nscale=6); M['spark'] = mat('燈珠', (1, .62, .22), .4, emit=5); M['slate'] = mat('黑板', (.03, .07, .055), .85, noise=.35)
M['cabbage'] = mat('高麗菜', (.42, .62, .22), .5, noise=.4, nscale=9)
def fur(o, n, length, kids=14, down=.5):
    if o.type == 'CURVE':
        me = bpy.data.meshes.new_from_object(o); cu = o.data; k = bpy.data.objects.new(o.name, me); k.matrix_world = o.matrix_world; c = o.users_collection[0]; c.objects.link(k)
        if 'spot' in o: k['spot'] = o['spot']; SPOTS[o['spot']].remove(o); SPOTS[o['spot']].append(k)
        bpy.data.objects.remove(o); o = k
    ps = o.modifiers.new('毛', 'PARTICLE_SYSTEM').particle_system; ps.seed = 5; t = ps.settings; t.type = 'HAIR'; t.count = n; t.hair_length = length*.6; t.hair_step = 3; t.use_modifier_stack = True; t.use_advanced_hair = True
    k = length*.7; t.normal_factor = k; t.object_align_factor = (0, 0, -k*1.3*down); t.brownian_factor = k*.35
    t.child_type = 'INTERPOLATED'; t.child_percent = 2; t.rendered_child_count = kids; t.root_radius = .055; t.tip_radius = .01; t.radius_scale = .012; t.render_step = 3; t.roughness_2 = .0015; return o

# ---------- geometry helpers ----------
def add(name, data, m=None, loc=(0, 0, 0), rot=(0, 0, 0), smooth=None, bevel=0, seg=2):
    o = bpy.data.objects.new(name, data); COL[-1].objects.link(o)
    o.matrix_world = XF[-1] @ Matrix.Translation(loc) @ (Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X'))
    if m: data.materials.append(M[m] if isinstance(m, str) else m)
    if smooth is not None:
        data.shade_smooth()
        if smooth: data.set_sharp_from_angle(angle=math.radians(smooth))
    if bevel:
        b = o.modifiers.new('倒角', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'; b.harden_normals = True; data.shade_smooth()
    if DIFF[-1]: o['spot'] = DIFF[-1]; SPOTS.setdefault(DIFF[-1], []).append(o)
    return o
def mesh(name, v, f):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return me
def box(name, c, s, m, bevel=.006, rot=(0, 0, 0), taper=1):
    x, y, z = (k/2 for k in s); v = []
    for zz, t in ((-z, 1), (z, taper)): v += [(-x*t, -y*t, zz), (x*t, -y*t, zz), (x*t, y*t, zz), (-x*t, y*t, zz)]
    return add(name, mesh(name, v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]), m, c, rot, bevel=bevel)
def lathe(name, prof, m, c=(0, 0, 0), rot=(0, 0, 0), seg=40, smooth=35):
    v, f = [], []; n = len(prof)
    for i in range(seg):
        a = 2*math.pi*i/seg
        v += [(r*math.cos(a), r*math.sin(a), z) for r, z in prof]
    for i in range(seg):
        j = (i+1) % seg
        f += [(i*n+k, j*n+k, j*n+k+1, i*n+k+1) for k in range(n-1)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return add(name, me, m, c, rot, smooth)
def cyl(name, c, r, h, m, r2=None, rot=(0, 0, 0), seg=32, b=.004):
    r2 = r if r2 is None else r2; b = min(b, r*.4, h*.3)
    return lathe(name, [(0, 0), (r-b, 0), (r, b), (r2, h-b), (r2-b if r2 > b else 0, h), (0, h)], m, c, rot, seg)
def torus(name, c, R, r, m, rot=(0, 0, 0), seg=48, k=12, squash=1):
    return lathe(name, [(R+r*math.cos(2*math.pi*i/k), r*squash*math.sin(2*math.pi*i/k)) for i in range(k+1)], m, c, rot, seg, 60)
def ball(name, c, s, m, rot=(0, 0, 0), seg=32):
    s = (s,)*3 if isinstance(s, (int, float)) else s
    o = lathe(name, [(math.sin(math.pi*i/16), -math.cos(math.pi*i/16)) for i in range(17)], m, c, rot, seg, 180)
    o.data.transform(Matrix.Diagonal((*s, 1))); return o
def tube(name, pts, r, m, bez=True, res=6, taper=None):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True; cu.resolution_u = res
    s = cu.splines.new('BEZIER' if bez else 'POLY'); P = s.bezier_points if bez else s.points; P.add(len(pts)-1)
    for i, p in enumerate(pts):
        if bez: P[i].co = p; P[i].handle_left_type = P[i].handle_right_type = 'AUTO'
        else: P[i].co = (*p, 1)
        if taper: P[i].radius = taper[i]
    return add(name, cu, m)
def loft(name, secs, m, k=24, p=2.6, axis='x', rot=(0, 0, 0), c=(0, 0, 0)):
    """超橢圓斷面沿軸放樣; secs=[(軸位, 中心u, 中心v, 半寬u, 半高v)]"""
    v, f = [], []; n = len(secs)
    for t, cu, cv, a, b in secs:
        for i in range(k):
            q = 2*math.pi*i/k; cs, sn = math.cos(q), math.sin(q)
            u = cu+a*math.copysign(abs(cs)**(2/p), cs); w = cv+b*math.copysign(abs(sn)**(2/p), sn)
            v.append((t, u, w) if axis == 'x' else (u, w, t))
    for j in range(n-1): f += [(j*k+i, j*k+(i+1) % k, (j+1)*k+(i+1) % k, (j+1)*k+i) for i in range(k)]
    f += [tuple(range(k)), tuple(range((n-1)*k, n*k))]
    o = add(name, mesh(name, v, f), m, c, rot, 180); s = o.modifiers.new('細分', 'SUBSURF'); s.levels = s.render_levels = 2; return o
FONT = {k: bpy.data.fonts.load(os.path.join(HERE, 'fonts', k+'.ttf')) for k in ('brush', 'heavy', 'serif')}
def text(s, c, size, m, font='heavy', ex=.003, rot=(math.pi/2, 0, 0), align='CENTER', sp=1):
    cu = bpy.data.curves.new('字_'+s, 'FONT'); cu.body = s; cu.font = FONT[font]; cu.size = size*(1.75 if font == 'heavy' else 1); cu.extrude = ex; cu.align_x = align; cu.align_y = 'CENTER'; cu.space_character = sp
    return add('字_'+s, cu, m, c, rot)
def plane(name, c, w, h, m, rot=(math.pi/2, 0, 0)):
    me = bpy.data.meshes.new(name); me.from_pydata([(-w/2, -h/2, 0), (w/2, -h/2, 0), (w/2, h/2, 0), (-w/2, h/2, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(); [setattr(uv.data[i], 'uv', q) for i, q in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)])]
    return add(name, me, m, c, rot)

# ================= 建築 =================
def window(x, z, w, h, y=0, lit='curtain', bars=True):
    box('窗洞', (x, y-.0, z), (w, .04, h), lit, 0)
    for sx in (-1, 1): box('窗框', (x+sx*w/2, y-.03, z), (.06, .1, h+.06), 'alu')
    for sz in (-1, 0, 1): box('窗框', (x, y-.03, z+sz*h/2), (w+.06, .1 if sz else .05, .05), 'alu')
    box('窗中梃', (x, y-.035, z), (.05, .06, h), 'alu')
    if bars:   # 老式鐵窗花
        d = .32; X0, X1, Z0, Z1 = x-w/2-.12, x+w/2+.12, z-h/2-.1, z+h/2+.1; Y = y-d
        for zz in (Z0, z-h*.12, Z1):
            tube('鐵窗', [(X0, y, zz), (X0, Y, zz), (X1, Y, zz), (X1, y, zz)], .012, 'white', False)
        for i in range(int((X1-X0)/.13)+1):
            q = X0+(X1-X0)*i/int((X1-X0)/.13); tube('鐵窗', [(q, Y, Z0), (q, Y, Z1)], .007, 'white', False)
        for i in range(3):
            cx = X0+(X1-X0)*(i+.5)/3; cz = (z-h*.12+Z1)/2
            for a in range(5): torus('窗花', (cx+.085*math.cos(a*1.2566+.3), Y-.008, cz+.085*math.sin(a*1.2566+.3)), .06, .006, 'white', (math.pi/2, 0, 0), 20, 6)
        box('鐵窗底', (x, y-d/2, Z0), (X1-X0, d, .015), 'steel_dark', 0)
with group('建築'):
    box('店面牆', (-2.45, .15, 3), (8.1, .3, 6), 'tile', 0); box('側牆', (1.5, 4.6, 3), (.2, 9, 6), 'tile_side', 0)
    box('牆裙', (-2.45, -.012, .45), (8.1, .03, .9), 'mint', .003); box('踢腳', (-2.45, -.03, .05), (8.12, .06, .1), 'concrete')
    box('樓板線', (-2.45, -.05, 2.96), (8.14, .12, .12), 'concrete', .01)
    # 鐵捲門
    box('捲門底', (-4.05, -.02, 1.3), (2.2, .03, 2.6), 'steel_dark', 0)
    for i in range(30): box('捲門片', (-4.05, -.045, .1+i*.085), (2.16, .03, .076), 'alu', .012)
    for sx in (-1, 1): box('門柱', (-4.05+sx*1.13, -.05, 1.33), (.1, .1, 2.66), 'steel')
    box('捲門箱', (-4.05, -.1, 2.72), (2.4, .22, .3), 'alu', .015)
    text('禁止停車', (-4.05, -.067, 1.62), .2, 'inkred', 'brush', .001); box('告示紙', (-4.05, -.062, 1.62), (.95, .004, .34), 'paper', 0)
    window(-3.35, 3.98, 1.5, 1.15); window(-.5, 4.55, 1.3, 1.0, lit='curtain2', bars=False)
    # 冷氣與水管
    with at(1.0, -.2, 4.35):
        box('冷氣', (0, 0, 0), (.72, .34, .52), 'paper', .02); torus('風扇框', (-.1, -.175, 0), .2, .012, 'steel_dark', (math.pi/2, 0, 0))
        for i in range(9): box('柵', (-.1, -.176, -.17+i*.043), (.36, .006, .008), 'steel_dark', 0)
        for a in range(4): box('扇葉', (-.1, -.171, 0), (.34, .003, .06), 'black', 0, (0, a*math.pi/4, 0))
        for sx in (-.28, .28): box('冷氣架', (sx, .02, -.3), (.03, .4, .03), 'steel_dark')
    tube('冷媒管', [(1.25, -.06, 4.1), (1.3, -.05, 3.8), (1.42, -.05, 3.6), (1.42, -.05, .12)], .022, 'paper'); tube('水管', [(1.53, -.06, 6), (1.53, -.06, .1)], .035, 'steel_dark', False)
    for z in (1, 2.2, 3.4, 4.6): box('管束', (1.5, -.03, z), (.16, .05, .03), 'steel')
    # 側牆門窗、對面建物、巷底
    for y, z, h, m in ((2.0, 1.05, 2.1, 'plate'), (4.4, 1.6, .9, 'curtain2'), (3.1, 4.1, 1, 'curtain2'), (5.9, 4.1, 1, 'curtain')):
        box('側開口', (1.61, y, z), (.05, .95, h), m, .005)
        for q in (-1, 1): box('側框', (1.63, y+q*.5, z), (.08, .06, h+.08), 'steel_dark')
        box('側楣', (1.68, y, z+h/2+.06), (.3, 1.2, .05), 'concrete')
    box('對面樓', (5.6, 5, 3.1), (3.9, 7.6, 6.2), 'red_brick', 0); box('對面樓線', (5.6, 4.98, 2.95), (3.98, 7.7, .14), 'concrete'); box('對面簷', (5.6, 4.98, 5.4), (4.1, 7.8, .14), 'concrete')
    window(4.35, 4.0, .95, 1.1, 1.18, 'curtain2', False)
    box('巷底樓', (2.6, 11.2, 2.2), (6, .4, 4.4), 'concrete', 0); box('巷底窗', (2.35, 10.98, 2.9), (.7, .05, .8), 'curtain2'); box('巷底門', (3.0, 10.98, 1), (.8, .05, 2), 'wood')
    for x, y, w, h in ((.5, 22, 5, 5.6), (4.2, 24, 4, 6.8), (8, 23, 5, 5.2), (-3, 25, 5, 7)): box('遠樓', (x, y, h/2), (w, 1, h), 'hill', 0); [box('遠窗', (x-w/2+.5+i*.75, y-.51, h-.6-j*.8), (.34, .02, .42), 'curtain2' if (i*3+j*5+int(x*2)) % 4 == 0 else 'navy', 0) for i in range(int(w/.75)) for j in range(4)]
    with at(3.93, 1.17, 1.78): box('門牌', (0, 0, 0), (.34, .02, .2), 'plate', .008); text('巷口路', (0, -.013, .045), .07, 'white', ex=.001); text('12', (0, -.013, -.04), .1, 'white', ex=.001)
    with at(4.35, 1.16, 1.2): box('信箱', (0, -.05, 0), (.3, .12, .36), 'red', .015); box('信口', (0, -.113, .09), (.2, .006, .025), 'black', 0)

# ================= 地面、街景 =================
with group('街景'):
    box('路面', (0, 5, -.1), (40, 50, .2), 'asphalt', 0); box('騎樓地坪', (-2.45, -.55, .02), (8.1, 1.1, .05), 'concrete', .012)
    for i in range(14):   # 紅線
        if i != 5: box('紅線', (-6.3+i*.6, -2.18, .003), (.597, .1, .004), 'inkred', 0)
    box('水溝框', (2.55, .55, .004), (1.7, .34, .01), 'steel_dark', 0)
    for i in range(26): box('水溝蓋', (1.75+i*.064, .55, .012), (.03, .3, .012), 'steel', .003)
    cyl('人孔蓋', (.25, -4.05, 0), .33, .008, 'steel_dark'); torus('人孔環', (.25, -4.05, .008), .27, .006, 'steel')
    for i in range(5): box('人孔紋', (.25, -4.05+(i-2)*.09, .011), (.34, .02, .006), 'steel', 0)
    # 電線桿
    lathe('電線桿', [(0, 0), (.17, 0), (.13, 7), (0, 7)], 'concrete', (3.42, .15, 0))
    for i in range(6): cyl('警示帶', (3.42, .15, .35+i*.16), .172, .16, 'yellow' if i % 2 else 'black', .170, b=.0001)
    with at(3.42, .15, 0):
        box('橫擔', (0, 0, 5.1), (1.5, .08, .08), 'steel_dark')
        for x in (-.65, -.3, .3, .65): lathe('礙子', [(0, 0), (.04, 0), (.02, .04), (.045, .06), (.02, .1), (.04, .12), (0, .16)], 'white', (x, 0, 5.14))
        box('路燈臂', (-.32, -.12, 3.55), (.6, .05, .05), 'steel_dark', rot=(0, .18, .35)); lathe('路燈罩', [(0, .13), (.05, .12), (.19, 0), (.18, 0), (.04, .1), (0, .1)], 'plate', (-.62, -.23, 3.5)); ball('路燈泡', (-.62, -.23, 3.51), .065, 'lamp')
        box('廣告紙', (-.02, -.163, 1.75), (.24, .004, .36), 'paper', 0, (0, .05, 0)); text('雅房', (-.02, -.168, 1.83), .085, 'inkred', ex=.0005, rot=(math.pi/2, .05, 0)); text('出租', (-.02, -.168, 1.73), .085, 'ink', ex=.0005, rot=(math.pi/2, .05, 0))
        box('電表箱', (0, -.19, 2.35), (.24, .12, .32), 'steel', .01)
    for a, b, s in (((2.77, .15, 5.3), (-7, -.4, 5.6), .5), ((3.12, .15, 5.3), (-7, -.2, 5.35), .6), ((3.72, .15, 5.3), (9, -1, 5.4), .3), ((3.35, .2, 5.0), (3.4, 11, 4.3), .5), ((3.4, .15, 4.8), (2.0, 11, 4.0), .5)):
        A, B = Vector(a), Vector(b); tube('電線', [A.lerp(B, t/8)-Vector((0, 0, s*4*(t/8)*(1-t/8))) for t in range(9)], .011, 'black')
    A, B = Vector((3.32, .05, 4.42)), Vector((1.55, -.02, 4.28)); wire = [A.lerp(B, t/8)-Vector((0, 0, .09*4*(t/8)*(1-t/8))) for t in range(9)]; tube('低電線', wire, .012, 'black')
    def bird(p, d):
        with at(p.x, p.y, p.z+.075, rz=d, s=1.25):
            ball('鳥身', (0, 0, 0), (.085, .055, .06), 'bird', (0, -.45, 0)); ball('鳥腹', (.028, 0, -.012), (.062, .047, .05), 'birdb', (0, -.45, 0)); ball('鳥頭', (.07, 0, .065), .043, 'bird')
            lathe('喙', [(0, 0), (.012, 0), (0, .035)], 'black', (.108, 0, .063), (0, math.pi/2, 0), 10); box('尾羽', (-.115, 0, -.045), (.1, .035, .01), 'bird', .003, (0, -.5, 0))
            for y in (-.015, .015): tube('腳', [(0, y, -.04), (.005, y, -.075)], .003, 'black', False)
            for y in (-.034, .034): ball('鳥眼', (.092, y, .075), .0065, 'black', seg=10)
    bird(wire[2], math.pi*.9); bird(wire[4], .25)
    with only('A', 'bird'): bird(wire[5], math.pi*.85)
    # 盆栽
    def plant(x, y, s, fl, seed):
        r = random.Random(seed)
        with at(x, y, 0, s=s):
            lathe('盆', [(0, 0), (.12, 0), (.165, .24), (.185, .24), (.185, .29), (.155, .29), (.15, .25), (0, .25)], 'terra')
            for i in range(46):
                a = r.uniform(0, 6.28); t = r.uniform(.25, 1.25); L = r.uniform(.22, .42); d = Vector((math.cos(a)*math.sin(t), math.sin(a)*math.sin(t), math.cos(t)))
                w = Vector((-math.sin(a), math.cos(a), 0))*.035; b = Vector((0, 0, .27)); mid = b+d*L*.6+Vector((0, 0, .04)); tip = b+d*L-Vector((0, 0, .02+.05*t))
                add('葉', mesh('葉', [b, mid-w, mid+w, tip, mid-Vector((0, 0, .012))], [(0, 1, 4), (0, 4, 2), (1, 3, 4), (4, 3, 2)]), 'green', smooth=180)
            for i in range(fl):
                a = r.uniform(0, 6.28); q = r.uniform(.04, .2); c = Vector((math.cos(a)*q, math.sin(a)*q-.03, r.uniform(.5, .66)))
                for k in range(5): ball('瓣', c+Vector((.026*math.cos(k*1.257), -.012, .026*math.sin(k*1.257))), (.022, .01, .022), 'pink', seg=10)
                ball('蕊', c+Vector((0, -.022, 0)), .012, 'yellow', seg=10)
    plant(-2.72, -.35, 1.05, 6, 1); plant(-5.25, -.45, 1.3, 0, 2); plant(4.0, .85, 1.1, 7, 3); plant(4.5, .75, 1.35, 0, 4); plant(-3.62, -.4, .8, 0, 5)
    # 啤酒籃、水桶、掃把
    for k in range(3):
        with at(-4.45, -.55, .02+k*.3, rz=.08*(k-1)):
            for z in (.04, .15, .26): box('籃邊', (0, 0, z), (.46, .34, .045 if z != .15 else .03), 'yellow', .01)
            for sx in (-.2, -.07, .07, .2): box('籃柱', (sx, 0, .15), (.025, .335, .24), 'yellow', .004)
            if k == 2:
                for i in range(4):
                    for j in range(3): lathe('酒瓶', [(0, 0), (.036, 0), (.036, .17), (.014, .24), (.014, .29), (0, .29)], 'green', (-.16+i*.107, -.1+j*.1, .06), seg=16)
    lathe('水桶', [(0, .01), (.13, .01), (.17, .3), (.18, .3), (.14, 0), (0, 0)], 'skyblue', (-3.1, -1.15, 0)); cyl('水面', (-3.1, -1.15, .22), .155, .004, 'soup')
    tube('掃把柄', [(-5.0, -.35, .25), (-5.12, -.08, 1.45)], .014, 'bamboo', False); box('掃把頭', (-4.99, -.37, .14), (.28, .09, .26), 'bamboo', .02, (.2, .08, 0), .5)
    # 二樓曬衣
    tube('曬衣竿', [(-4.45, -.5, 4.42), (-2.15, -.5, 4.42)], .015, 'bamboo', False)
    for x in (-4.3, -2.3): tube('竿架', [(x, 0, 4.5), (x, -.5, 4.41)], .01, 'steel_dark', False)
    def cloth(pts, x, z, m, y=-.5, s=1):
        n = len(pts); o = add('衣物', mesh('衣物', [(px*s, 0, pz*s) for px, pz in pts], [tuple(range(n))]), m, (x, y, z)); k = o.modifiers.new('厚', 'SOLIDIFY'); k.thickness = .02; k.offset = 0; b = o.modifiers.new('圓', 'BEVEL'); b.width = .007; b.segments = 2; return o
    T = [(-.1, 0), (-.2, -.03), (-.38, -.2), (-.28, -.3), (-.2, -.23), (-.2, -.66), (.2, -.66), (.2, -.23), (.28, -.3), (.38, -.2), (.2, -.03), (.1, 0), (0, -.05)]
    cloth(T, -3.95, 4.42, 'shirt'); cloth([(-.17, 0), (.17, 0), (.21, -.62), (.03, -.62), (0, -.26), (-.03, -.62), (-.21, -.62)], -3.32, 4.42, 'navy')
    SK = [(-.05, 0), (.05, 0), (.055, -.2), (.15, -.24), (.155, -.3), (-.03, -.31), (-.055, -.25)]
    def sock(x): cloth(SK, x, 4.42, 'sock', s=1.1); box('夾', (x, -.51, 4.43), (.02, .04, .06), 'red', .003)
    sock(-2.9)
    with only('A', 'sock'): sock(-2.62)

# ================= 攤車 =================
with group('攤車'):
    X0, X1, Y0, Y1 = -2.1, 1.1, -1.75, -.85; cx, cy = (X0+X1)/2, (Y0+Y1)/2
    box('車身', (cx, cy, .52), (X1-X0-.06, Y1-Y0-.06, .60), 'steel', .012); box('檯面', (cx, cy, .85), (X1-X0+.06, Y1-Y0+.08, .06), 'steel', .014)
    box('前板', (cx, Y0+.015, .53), (X1-X0-.2, .03, .44), 'red', .012)
    text('陽春麵·餛飩湯·滷味', (cx, Y0-.004, .53), .27, 'gold', 'brush', .004)
    for x in (X0+.35, X1-.35):
        for y in (Y0+.12, Y1-.12): torus('車輪', (x, y, .13), .1, .03, 'rubber', (math.pi/2, 0, 0)); cyl('輪轂', (x, y+.025, .13), .075, .05, 'steel', rot=(math.pi/2, 0, 0))
    # 立柱與雨棚
    AX0, AX1 = -2.45, 1.4; zb, zf, yb, yf = 2.98, 2.56, -.03, -2.12
    for x in (X0+.04, X1-.04): tube('棚柱', [(x, Y0+.05, .88), (x, Y0+.05, 2.53)], .02, 'steel', False); tube('棚桿', [(x, 0, 2.86), (x, yf, zf-.06)], .015, 'steel', False)
    n = 15; w = (AX1-AX0)/n
    for i in range(n):
        m = 'canvas_r' if i % 2 == 0 else 'canvas_w'; x = AX0+i*w; v = []
        for j in range(9):
            t = j/8; y = yb+(yf-yb)*t; z = zb+(zf-zb)*t-.045*math.sin(t*math.pi); v += [(x, y, z), (x+w, y, z)]
        o = add('雨棚', mesh('雨棚', v, [(2*j, 2*j+1, 2*j+3, 2*j+2) for j in range(8)]), m, smooth=180); k = o.modifiers.new('厚', 'SOLIDIFY'); k.thickness = .012
        v = [(x, yf-.004, zf), (x+w, yf-.004, zf)]+[(x+w/2+w/2*math.cos(math.pi*q/10), yf-.012, zf-.1-.09*math.sin(math.pi*q/10)) for q in range(11)]
        o = add('棚垂片', mesh('棚垂片', v, [(0, 1)+tuple(range(2, 13))]), m); k = o.modifiers.new('厚', 'SOLIDIFY'); k.thickness = .01
    tube('棚前桿', [(AX0, yf+.02, zf-.02), (AX1, yf+.02, zf-.02)], .016, 'steel', False)
    # 招牌
    box('招牌框', (-.52, -.16, 3.42), (3.5, .2, .74), 'red', .03); box('招牌面', (-.52, -.262, 3.42), (3.34, .02, .6), 'sign', .01)
    for i, ch in enumerate('巷口麵攤'): text(ch, (-1.42+i*.66, -.275, 3.42), .56, 'inkred', 'brush', .008)
    with at(-1.98, -.275, 3.42):   # 招牌小麵碗圖
        add('碗圖', mesh('碗圖', [(.17*math.cos(math.pi+math.pi*q/16), 0, .17*math.sin(math.pi+math.pi*q/16)) for q in range(17)], [tuple(range(17))]), 'inkred')
        for i in (-1, 0, 1): tube('熱氣圖', [(i*.07, 0, .04), (i*.07+.02, 0, .08), (i*.07-.015, 0, .13), (i*.07+.01, 0, .18)], .009, 'inkred')
    # 燈泡串
    def bulb(x):
        tube('燈線', [(x, -1.95, 2.56), (x, -1.95, 2.24)], .006, 'black', False); cyl('燈座', (x, -1.95, 2.17), .024, .08, 'black'); ball('燈泡', (x, -1.95, 2.125), (.05, .05, .062), 'bulb')
    for i in range(5):
        x = -1.75+i*.62
        if i == 3:
            with only('A', 'bulb'): bulb(x)
        else: bulb(x)
    # 燈籠
    for x in (AX0+.02, AX1+.12):
        with at(x, -2.0, 1.98):
            lathe('燈籠', [(0, .2)]+[((.165*math.sin(math.pi*(.16+.68*i/24))+(.004 if i % 2 else 0)), .2-.4*i/24) for i in range(25)]+[(0, -.2)], 'lantern', smooth=60)
            for z in (.19, -.23): cyl('燈籠蓋', (0, 0, z), .085, .04, 'gold')
            tube('吊繩', [(0, 0, .22), (0, 0, .6)], .006, 'black', False); text('麵', (0, -.168, 0), .19, 'gold', 'brush', .002)
            for k in range(7): tube('流蘇', [(.03*math.cos(k), .03*math.sin(k), -.23), (.035*math.cos(k), .035*math.sin(k), -.4)], .006, 'gold', False)
    # 玻璃小菜櫃
    with at(-1.6, -1.3, .88):
        box('櫃底', (0, 0, .02), (.92, .6, .04), 'steel'); box('櫃頂', (0, 0, .62), (.94, .62, .04), 'steel', .01); box('層板', (0, .02, .32), (.88, .52, .012), 'glass', 0)
        for sx in (-1, 1):
            for sy in (-1, 1): box('櫃柱', (sx*.45, sy*.29, .32), (.022, .022, .6), 'steel', .003)
        box('櫃玻璃', (0, -.295, .32), (.88, .004, .56), 'glass', 0)
        def dish(x, z, y=-.08): lathe('盤', [(0, .012), (.09, .012), (.128, .035), (.13, .03), (.09, 0), (0, 0)], 'white', (x, y, z))
        for x in (-.29, 0, .29): dish(x, .04); dish(x, .328)
        for i, (a, b, c) in enumerate([(-.045, -.03, 0), (.045, -.03, 0), (0, .045, 0), (0, 0, .055)]): ball('滷蛋', (-.29+a, -.08+b, .085+c), (.042, .042, .048), 'soyegg', (i, i*2, 0))
        for i in range(9): box('豆干', (-.05+(i % 3)*.05, -.12+(i//3)*.045, .07+(i % 2)*.014), (.045, .045, .03), 'tofu', .005, (0, 0, i*.5))
        for i in range(12): torus('海帶', (.29+.055*math.cos(i*2.1), -.08+.045*math.sin(i*1.7), .07+.004*i), .028, .008, 'kelp', (i*.7, i*.4, 0), 16, 6)
        for i in range(9): cyl('肉片', (-.36+i*.017, -.08, .37), .045, .008, 'meat', rot=(0, 1.1, 0))
        for i in range(7): ball('貢丸', (.045*math.cos(i*1.047) if i < 6 else 0, -.08+(.045*math.sin(i*1.047) if i < 6 else 0), .368+(.035 if i == 6 else 0)), .028, 'tofu')
        for i in range(16): tube('青菜', [(.29+.06*math.cos(i), -.08+.06*math.sin(i), .35), (.29, -.08, .40), (.29+.07*math.cos(i+2.8), -.08+.06*math.sin(i+2.8), .37)], .007, 'scallion' if i % 3 else 'green')
        for i in range(3): cyl('便當盒', (.2, .1, .64+i*.055), .1, .05, 'paper', .115)
    # 煮麵鍋、麵切
    for k, x in enumerate((-.62, -.08)):
        lathe('鍋', [(0, 0), (.22, 0), (.23, .02), (.23, .24), (.245, .25), (.235, .26), (.215, .245), (.215, .15), (0, .15)], 'steel', (x, -1.32, .87)); cyl('鍋湯', (x, -1.32, 1.055), .216, .006, 'soup')
    for i, a in enumerate((2.5, .6, -.9)):
        with at(-.62+.11*math.cos(a), -1.32+.11*math.sin(a), 1.09, rz=a):
            torus('麵切圈', (0, 0, .03), .075, .007, 'steel'); lathe('麵切網', [(.075, .03), (.07, -.02), (.04, -.05), (0, -.055)], 'steel_dark', seg=20)
            tube('麵切柄', [(.07, 0, .03), (.16, 0, .13), (.34, 0, .33)], .011, 'bamboo')
            for q in range(10): torus('切麵', (.01*math.cos(q*2), .01*math.sin(q*3), .02+.003*q), .03+.003*(q % 5), .006, 'noodle', (.2*math.sin(q), .2*math.cos(q), 0), 20, 6)
    tube('大湯勺', [(-.08, -1.32, 1.07), (.02, -1.25, 1.2), (.14, -1.16, 1.42)], .011, 'steel')
    plane('蒸氣', (-.62, -1.42, 1.62), .8, 1.1, 'steam'); plane('蒸氣', (-.05, -1.40, 1.55), .65, .95, 'steam')
    # 疊碗、調味瓶、筷筒
    def bowl(c, s=1, m='white'):
        with at(*c, s=s):
            lathe('碗', [(0, .012), (.05, .012), (.055, 0), (.062, 0), (.062, .018), (.115, .06), (.135, .105), (.129, .106), (.11, .066), (.05, .024), (0, .02)], m); torus('碗藍邊', (0, 0, .1), .1335, .0035, 'blue', seg=40, k=6); torus('碗藍邊', (0, 0, .085), .127, .002, 'blue', seg=40, k=6)
    for i in range(7):
        c = (.42, -1.45, .88+i*.042)
        if i > 4:
            with only('A', 'bowls'): bowl(c, .95)
        else: bowl(c, .95)
    def bottle(c, m, cap, s=1):
        with at(*c, s=s): lathe('瓶', [(0, 0), (.04, 0), (.042, .01), (.042, .13), (.018, .18), (.016, .2), (0, .2)], m, seg=24); lathe('瓶嘴', [(.02, .195), (.022, .215), (.006, .26), (0, .26)], cap, seg=16)
    bottle((.66, -1.55, .88), 'soy', 'red'); bottle((.77, -1.5, .88), 'sauce', 'white'); bottle((.88, -1.56, .88), 'cream', 'yellow')
    def sticks(x, y, z, seed):
        r = random.Random(seed); lathe('筷筒', [(0, 0), (.045, 0), (.05, .14), (.045, .14), (.04, .01), (0, .01)], 'steel', (x, y, z), seg=24)
        for i in range(12): a = r.uniform(0, 6.28); tube('筷', [(x+.01*math.cos(a), y+.01*math.sin(a), z+.02), (x+.045*math.cos(a), y+.045*math.sin(a), z+.25)], .0042, 'red' if i % 3 else 'bamboo', False)
    sticks(.95, -1.3, .88, 1)
    # 瓦斯桶
    with at(1.42, -1.1, 0):
        lathe('瓦斯桶', [(0, .03), (.12, .03), (.12, 0), (.14, 0), (.16, .07), (.175, .12), (.175, .52), (.14, .62), (.05, .66), (0, .66)], 'orange'); torus('提環', (0, 0, .76), .1, .012, 'orange'); cyl('閥', (0, 0, .64), .02, .1, 'gold')
        for a in range(4): tube('環柱', [(.1*math.cos(a*1.57), .1*math.sin(a*1.57), .62), (.1*math.cos(a*1.57), .1*math.sin(a*1.57), .76)], .009, 'orange', False)
        text('瓦斯', (0, -.178, .33), .12, 'inkred', ex=.001); tube('瓦斯管', [(0, 0, .72), (-.1, .1, .85), (-.25, .2, .55), (-.4, .15, .5)], .012, 'red')
    # 牆面：時鐘、價目表
    with at(-.42, -.05, 1.72):
        cyl('鐘殼', (0, 0, 0), .2, .045, 'red', rot=(math.pi/2, 0, 0), seg=48, b=.01); cyl('鐘面', (0, -.043, 0), .172, .004, 'paper', rot=(math.pi/2, 0, 0), seg=48)
        for i in range(12): a = i*math.pi/6; box('刻度', (.147*math.sin(a), -.05, .147*math.cos(a)), (.011 if i % 3 else .018, .004, .025 if i % 3 else .036), 'ink', 0, (0, a, 0))
        def hands(h, mi):
            for ang, L, w in ((h/12*2*math.pi, .085, .02), (mi/60*2*math.pi, .13, .012)): box('針', (L/2*math.sin(ang), -.056, L/2*math.cos(ang)), (w, .004, L), 'ink', .001, (0, ang, 0))
        with only('A', 'clock'): hands(6+10/60, 10)
        with only('B', 'clock'): hands(6+50/60, 50)
        cyl('鐘軸', (0, -.05, 0), .012, .012, 'red', rot=(math.pi/2, 0, 0))
    with at(.45, -.04, 1.48):
        box('價目板', (0, 0, 0), (1.06, .03, .98), 'wood', .01); box('價目紙', (0, -.017, 0), (1.0, .006, .91), 'paper', 0); box('價目頭', (0, -.021, .37), (1.0, .006, .17), 'red', 0); text('價目表', (0, -.026, .37), .1, 'gold', ex=.001, sp=1.2)
        for i, (a, b) in enumerate((('陽春麵', '40'), ('乾意麵', '45'), ('餛飩湯', '50'), ('滷肉飯', '35'), ('燙青菜', '40'))):
            z = .20-i*.145; text(a, (-.46, -.022, z), .105, 'ink', ex=.0008, align='LEFT')
            if i == 2:
                with only('A', 'price'): text(b, (.45, -.022, z), .115, 'inkred', ex=.0008, align='RIGHT')
                with only('B', 'price'): text('60', (.45, -.022, z), .115, 'inkred', ex=.0008, align='RIGHT')
            else: text(b, (.45, -.022, z), .115, 'inkred', ex=.0008, align='RIGHT')

# ================= 桌椅 =================
def stool(x, y, m, rz=0):
    with at(x, y, 0, rz=rz):
        box('椅面', (0, 0, .445), (.31, .31, .035), m, .015); box('椅裙', (0, 0, .405), (.30, .30, .06), m, .01, taper=.97); cyl('椅孔', (0, 0, .4615), .024, .003, 'black')
        for sx in (-1, 1):
            for sy in (-1, 1):
                b = Vector((sx*.165, sy*.165, 0)); t = Vector((sx*.125, sy*.125, .42)); v = []
                for p, w in ((b, .024), (t, .034)): v += [p+Vector((-sx*w*2, 0, 0)), p, p+Vector((0, -sy*w*2, 0)), p+Vector((-sx*w*.8, -sy*w*.8, 0))]
                add('椅腳', mesh('椅腳', v, [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]), m, bevel=.004)
        for a in range(4):
            with at(rz=a*math.pi/2): box('橫檔', (0, -.147, .2), (.26, .014, .035), m, .004)
def noodles(c, egg=None, s=1):
    r = random.Random(hash(c[0]*100) % 97)
    bowl(c, 1.25*s)
    with at(*c, s=1.25*s):
        cyl('湯', (0, 0, .083), .121, .004, 'soup')
        for i in range(26):
            a = r.uniform(0, 6.28); R = r.uniform(.03, .062); q = r.uniform(0, .045); torus('麵', (q*math.cos(a), q*math.sin(a), .089+r.uniform(0, .012)), R, .0042, 'noodle', (r.uniform(-.14, .14), r.uniform(-.14, .14), 0), 28, 6)
        for i in range(3): cyl('叉燒', (-.055+i*.012, .045-i*.022, .103+i*.004), .034, .006, 'meat', rot=(.25, .1, 0))
        for i in range(16): a = r.uniform(0, 6.28); q = r.uniform(.01, .1); torus('蔥花', (q*math.cos(a), q*math.sin(a), .108), .0065, .0028, 'scallion', (r.uniform(-.5, .5), 0, 0), 10, 6)
        def half():
            ball('蛋', (.052, -.045, .108), (.052, .042, .03), 'eggw', (.35, 0, .3)); ball('蛋黃', (.052, -.053, .130), (.027, .022, .012), 'yolk', (.35, 0, .3))
        if egg == 'diff':
            with only('A', 'egg'): half()
        elif egg: half()
with group('桌椅'):
    with at(-1.45, -3.45, 0):
        box('桌面', (0, 0, .73), (1.15, .78, .035), 'steel', .014)
        for s in (-1, 1): tube('桌腳', [(s*.48, -.32, 0), (s*.40, .3, .71)], .016, 'steel', False); tube('桌腳', [(s*.48, .32, 0), (s*.40, -.3, .71)], .016, 'steel', False)
        noodles((-.28, -.14, .748), True); noodles((.24, -.12, .748), 'diff')
        for x in (-.07, .46): 
            for d in (0, .016): tube('筷子', [(x+d, -.27, .755), (x+d*1.5, .0, .755)], .0045, 'red', False)
        sticks(.02, .24, .748, 5); bottle((.17, .26, .748), 'sauce', 'white', .85); bottle((-.13, .27, .748), 'soy', 'red', .85)
        box('面紙盒', (.38, .23, .79), (.2, .11, .085), 'skyblue', .01); add('面紙', mesh('面紙', [(-.06, 0, 0), (.06, 0, 0), (.04, .02, .06), (-.02, -.02, .08)], [(0, 1, 2), (0, 2, 3)]), 'paper', (.38, .23, .832))
    stool(-2.32, -3.35, 'red', .15); stool(-1.7, -2.72, 'red', -.1); stool(-1.05, -2.7, 'red', .2)
    with only('A', 'stool'): stool(-.55, -3.55, 'red', -.12)
    with only('B', 'stool'): stool(-.55, -3.55, 'blue', -.12)
    # 橘貓坐在椅上
    stool(.78, -3.25, 'red', .1)
    with at(.78, -3.23, .463, rz=-.12, s=1.12):
        fur(loft('貓身', [(0, 0, .01, .10, .125), (.03, 0, .01, .122, .14), (.12, 0, .02, .115, .125), (.22, 0, 0, .088, .092), (.3, 0, -.02, .066, .068), (.33, 0, -.02, .05, .05)], 'cat', axis='z', p=2.1), 3000, .011)
        fur(ball('貓頭', (0, -.045, .39), (.095, .083, .08), 'cat'), 2200, .005, down=.25); ball('嘴圓', (-.022, -.124, .368), (.029, .022, .022), 'catw'); ball('嘴圓', (.022, -.124, .368), (.029, .022, .022), 'catw'); ball('鼻', (0, -.147, .381), (.01, .007, .008), 'nose', seg=12)
        fur(ball('胸毛', (0, -.078, .2), (.058, .045, .1), 'catw', (.12, 0, 0)), 800, .014, down=1)
        for s in (-1, 1):
            lathe('耳', [(0, 0), (.036, 0), (.02, .045), (.003, .078), (0, .078)], 'cat', (s*.056, -.035, .445), (0, s*.3, 0), 20); ball('耳內', (s*.06, -.06, .47), (.014, .006, .024), 'nose', (0, s*.3, 0), 12)
            ball('眼', (s*.038, -.119, .407), (.0205, .013, .0205), 'eye', seg=20); ball('瞳', (s*.038, -.1305, .407), (.0075, .004, .0165), 'black', seg=12)
            fur(loft('前腳', [(0, s*.045, -.115, .03, .042), (.02, s*.045, -.11, .029, .038), (.1, s*.047, -.09, .024, .026), (.2, s*.05, -.06, .03, .03)], 'cat', axis='z', p=2, k=12), 600, .006); ball('腳掌', (s*.045, -.128, .018), (.03, .038, .02), 'catw')
            for k in (-1, 0, 1): tube('鬍', [(s*.03, -.13, .37), (s*.12, -.12, .37+k*.018)], .0009, 'white', False)
        with only('A', 'tail'): fur(tube('貓尾', [(.07, .08, .04), (.17, .06, .05), (.235, .04, .15), (.215, .04, .27), (.25, .04, .36)], .024, 'cat', taper=[1.1, 1, 1, .95, .8], res=12), 1500, .010, down=.2)
        with only('B', 'tail'): fur(tube('貓尾', [(-.07, .08, .04), (-.17, .06, .05), (-.235, .04, .15), (-.215, .04, .27), (-.25, .04, .36)], .024, 'cat', taper=[1.1, 1, 1, .95, .8], res=12), 1500, .010, down=.2)

# ================= 機車 =================
with group('機車'), at(2.5, -2.05, 0, rz=math.radians(-142), s=1.06):
    for x in (-.62, .62):
        torus('輪胎', (x, 0, .235), .185, .05, 'rubber', (math.pi/2, 0, 0), squash=1.05); lathe('輪圈', [(0, .03), (.05, .03), (.06, .012), (.13, .012), (.145, .035), (.15, .035), (.15, -.035), (.145, -.035), (.13, -.012), (.06, -.012), (.05, -.03), (0, -.03)], 'steel', (x, 0, .235), (math.pi/2, 0, 0))
        for a in range(5): box('輻', (x+.09*math.cos(a*1.2566), 0, .235+.09*math.sin(a*1.2566)), (.1, .045, .025), 'steel_dark', .004, (0, -a*1.2566, 0))
    loft('後車身', [(-.93, 0, .66, .05, .05), (-.88, 0, .65, .10, .085), (-.7, 0, .60, .155, .14), (-.4, 0, .56, .165, .19), (-.16, 0, .52, .14, .22), (-.1, 0, .50, .12, .20)], 'teal', p=2.8)
    loft('座墊', [(-.86, 0, .77, .08, .025), (-.78, 0, .785, .125, .045), (-.5, 0, .785, .14, .05), (-.25, 0, .765, .12, .05), (-.08, 0, .745, .075, .035)], 'black', p=3)
    loft('腳踏', [(-.2, 0, .30, .15, .06), (0, 0, .28, .155, .045), (.3, 0, .28, .155, .045), (.42, 0, .32, .14, .06)], 'teal', p=5); box('腳踏墊', (.1, 0, .333), (.4, .24, .012), 'black', .004)
    with at(.455, 0, .27, ry=-.17): loft('前盾', [(0, 0, 0, .05, .12), (.06, 0, 0, .06, .17), (.3, .015, 0, .055, .19), (.55, .01, 0, .055, .165), (.68, 0, 0, .05, .11), (.72, 0, 0, .035, .08)], 'teal', axis='z', p=2.6); box('飾條', (.068, 0, .33), (.015, .07, .34), 'cream', .006); box('前牌', (.075, 0, .10), (.012, .2, .09), 'paper', .005); 
    loft('前土除', [(.40, 0, .42, .055, .035), (.5, 0, .50, .075, .035), (.62, 0, .525, .08, .032), (.76, 0, .48, .072, .035), (.86, 0, .40, .045, .03)], 'cream', p=2.5)
    for y in (-.075, .075): tube('前叉', [(.62, y, .235), (.47, y, .62)], .018, 'steel', False)
    ball('龍頭罩', (.35, 0, 1.03), (.12, .135, .085), 'teal', (0, .2, 0)); cyl('大燈框', (.415, 0, 1.035), .078, .05, 'chrome', rot=(0, math.pi/2+.05, 0)); ball('大燈', (.462, 0, 1.032), (.02, .066, .066), 'headl')
    for s in (-1, 1):
        tube('把手', [(.33, s*.1, 1.04), (.30, s*.2, 1.06), (.24, s*.34, 1.05)], .013, 'chrome'); tube('握把', [(.273, s*.255, 1.057), (.232, s*.37, 1.048)], .02, 'black', False); tube('煞車', [(.33, s*.2, 1.05), (.31, s*.35, 1.03)], .007, 'chrome', False)
        ball('方向燈', (.52, s*.15, .74), (.025, .035, .025), 'yellow')
        def mirror():
            tube('鏡桿', [(.30, s*.2, 1.07), (.29, s*.25, 1.2), (.30, s*.3, 1.3)], .008, 'black'); ball('後視鏡', (.30, s*.32, 1.36), (.022, .085, .062), 'black'); ball('鏡面', (.29, s*.32, 1.36), (.016, .077, .054), 'chrome')
        if s < 0:
            with only('A', 'mirror'): mirror()
        else: mirror()
    ball('尾燈', (-.93, 0, .66), (.03, .07, .04), 'redtail'); tube('排氣管', [(-.2, -.13, .2), (-.45, -.17, .2)], .02, 'steel'); cyl('消音器', (-.95, -.18, .30), .045, .5, 'steel_dark', .055, (0, math.pi/2+.18, 0)); box('引擎', (-.42, 0, .27), (.42, .2, .17), 'steel_dark', .03)
    tube('貨架', [(-.8, -.1, .75), (-1.02, -.1, .80), (-1.02, .1, .80), (-.8, .1, .75)], .011, 'chrome', False); tube('腳架', [(-.25, .1, .25), (-.2, .3, .01)], .012, 'steel', False)
    with at(-.52, 0, .84): lathe('安全帽', [(.135, 0), (.142, .03), (.138, .09), (.105, .15), (.055, .18), (0, .187)], 'cream', smooth=180).modifiers.new('厚', 'SOLIDIFY').thickness = .012; torus('帽邊', (0, 0, .005), .137, .008, 'black'); loft('帽簷', [(.11, 0, .045, .11, .008), (.19, 0, .035, .08, .007), (.215, 0, .03, .04, .006)], 'cream', p=2)


# ================= 細節層 =================
with group('攤車'):
    # 招牌燈珠、紅板鍍鉻框與鉚釘、雨棚滾邊
    for i in range(27):
        for z in (3.745, 3.095): ball('燈珠', (-2.2+i*3.36/26, -.275, z), .019, 'spark', seg=12)
    for i in range(1, 6):
        for x in (-2.225, 1.185): ball('燈珠', (x, -.275, 3.095+i*.65/6), .019, 'spark', seg=12)
    x0, x1 = X0+.1, X1-.1
    for z in (.32, .74): box('飾框', (cx, Y0-.008, z), (x1-x0+.03, .02, .022), 'chrome', .004)
    for x in (x0, x1): box('飾框', (x, Y0-.008, .53), (.022, .02, .44), 'chrome', .004)
    for i in range(20):
        for z in (.275, .79): ball('鉚釘', (X0+.09+i*(X1-X0-.18)/19, Y0+.03, z), .009, 'chrome', seg=10)
    for i in range(n):
        x = AX0+i*w; tube('棚滾邊', [(x+w/2+w/2*math.cos(math.pi*q/10), yf-.018, zf-.1-.09*math.sin(math.pi*q/10)) for q in range(11)], .006, 'canvas_w' if i % 2 == 0 else 'canvas_r', False)
    # 檯面食材
    with at(.72, -1.08, .88):
        lathe('蛋籃', [(0, 0), (.1, 0), (.15, .07), (.158, .07), (.105, -.005)], 'bamboo')
        for i in range(9): ball('生蛋', ((.075*math.cos(i*.785), .075*math.sin(i*.785), .075) if i < 8 else (0, 0, .1)), (.03, .03, .038), 'eggw', (1.2, i, 0), 16)
    with at(.98, -1.02, .93):
        for i in range(12): ball('高麗菜', (.018*math.cos(i*2.4), .018*math.sin(i*2.4), .012*math.sin(i*3)), (.085, .07, .08), 'cabbage', (i*.5, i*.9, i*1.3), 20)
    for i in range(12): tube('青蔥', [(.14+i*.011, -1.62, .895), (.15+i*.012, -1.5, .90), (.1+i*.02, -1.28, .905+.004*(i % 3))], .006, 'scallion' if i % 4 else 'white')
    # 牆面：日曆、手寫菜單條、插座與線槽
    with at(-1.02, -.03, 1.83):
        box('日曆', (0, 0, 0), (.27, .02, .36), 'paper', .003); box('日曆頭', (0, -.012, .145), (.27, .006, .07), 'red', 0); text('27', (0, -.013, -.01), .13, 'inkred', ex=.0005); text('今日', (0, -.013, -.125), .035, 'ink', ex=.0005)
    for i, t in enumerate(('手工麵', '老店味')):
        box('菜條', (-1.38-i*.25, -.02, 1.86), (.17, .006, .52), 'red' if i else 'paper', 0, (0, .02*(1-2*i), 0))
        for k, ch in enumerate(t): text(ch, (-1.38-i*.25, -.027, 2.02-k*.155), .15, 'gold' if i else 'ink', 'brush', .0006)
with group('建築'):
    for i, (x, z, a, t, m) in enumerate(((-3.38, 1.75, .05, '出租', 'inkred'), (-4.75, 1.18, -.04, '出租', 'ink'), (-3.5, 1.25, -.06, '雅房', 'ink'))):
        box('小廣告', (x, -.064, z), (.24, .004, .34), 'paper' if i != 1 else 'cream', 0, (0, a, 0)); text(t, (x, -.068, z+.07), .075, m, ex=.0004, rot=(math.pi/2, a, 0))
        for k in range(4): box('小字', (x, -.067, z-.02-k*.035), (.17-.03*(k % 2), .002, .009), 'ink', 0, (0, a, 0))
    for i in range(6): box('撕條', (-3.38+(i-2.5)*.038, -.064, 1.545), (.03, .004, .07), 'paper', 0, (0, .05+.12*math.sin(i*4), 0))
    box('鎖盒', (-4.05, -.075, .32), (.16, .04, .1), 'steel', .008); box('捲門把', (-4.05, -.075, .14), (.5, .03, .03), 'steel', .008)
    tube('牆線', [(-2.75, -.03, 2.9), (-2.75, -.03, 3.1), (-2.5, -.03, 3.12), (-2.5, -.03, 6)], .012, 'black', False); tube('牆線', [(-1.4, -.03, 3.8), (-1.4, -.03, 5.2), (1.4, -.03, 5.24)], .012, 'paper', False)
    box('接線盒', (-1.4, -.05, 4.25), (.16, .08, .2), 'steel', .01); box('窗台', (-.5, -.1, 4.0), (1.5, .24, .05), 'concrete', .008); box('窗台', (4.35, 1.08, 3.4), (1.2, .28, .05), 'concrete', .008)
    for i in range(3):   # 對面牆變電表
        box('電表', (4.75+i*.24, 1.14, 2.35), (.18, .1, .26), 'steel', .012); cyl('表面', (4.75+i*.24, 1.088, 2.38), .06, .012, 'white', rot=(math.pi/2, 0, 0)); tube('表管', [(4.75+i*.24, 1.16, 2.45), (4.75+i*.24, 1.16, 2.88)], .012, 'paper', False)
with group('街景'):
    with at(z=4.02): plant(-.85, -.13, .5, 5, 11); plant(-.45, -.13, .45, 0, 12); plant(-.1, -.13, .5, 6, 13)
    with at(z=3.42): plant(4.1, 1.05, .55, 0, 14); plant(4.6, 1.05, .55, 6, 15)
    plant(1.95, 1.3, .9, 0, 16); plant(1.95, 3.0, 1.0, 5, 17); plant(3.35, 1.7, .8, 0, 18)
    r = random.Random(4)   # 藤蔓沿屋角垂下
    for v in range(6):
        x = 3.72+v*.1 if v < 4 else 5.0+v*.12; top = 5.3; L_ = r.uniform(.5, 1.2); pts = [(x+.05*math.sin(k*1.3+v), 1.12, top-L_*k/6) for k in range(7)]; tube('藤', pts, .006, 'green')
        for k in range(34):
            q = Vector(pts[r.randint(0, 6)])+Vector((r.uniform(-.09, .09), r.uniform(-.08, 0), r.uniform(-.1, .1))); a = r.uniform(0, 6.28); e1 = Vector((math.cos(a), -.3, math.sin(a)))*.05; e2 = Vector((-math.sin(a), -.2, math.cos(a)))*.03
            add('藤葉', mesh('藤葉', [q-e1, q+e2, q+e1, q-e2], [(0, 1, 2), (0, 2, 3)]), 'green')
    for i in range(46):   # 落葉
        x, y = r.uniform(-4.4, 4.2), r.uniform(-4.6, -.2); a = r.uniform(0, 6.28)
        if -2.2 < x < 1.2 and y > -1.9: continue
        z = .055 if y > -1.1 and x < 1.6 else .008
        with at(x, y, z, rz=a, s=r.uniform(.7, 1.2)): add('落葉', mesh('落葉', [(-.045, 0, 0), (0, .022, .012), (.05, 0, .004), (0, -.022, .010), (0, 0, .001)], [(0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)]), 'leafdry')
    with at(-3.78, -1.45, 0, rz=.18):   # A 字小黑板
        for s in (-1, 1): box('板腳', (s*.22, 0, .36), (.035, .035, .74), 'wood', .004, (-.16, 0, 0)); box('板腳', (s*.22, .2, .35), (.03, .03, .72), 'wood', .004, (.16, 0, 0))
        with at(0, -.0, .40, rx=-.16):
            box('黑板', (0, -.012, .02), (.42, .02, .52), 'slate', .003)
            for z in (-.25, .29): box('板框', (0, -.014, z), (.46, .035, .035), 'wood', .004)
            text('營業中', (0, -.025, .17), .13, 'paper', 'brush', .0006); text('滷味', (0, -.025, .01), .13, 'gold', 'brush', .0006); text('10元', (0, -.025, -.14), .12, 'pink', 'brush', .0006)
    with at(3.2, 3.6, 0, rz=math.pi/2+.05, rx=.12):   # 巷內腳踏車
        for x in (-.52, .52):
            torus('車胎', (x, 0, .33), .31, .017, 'rubber', (math.pi/2, 0, 0))
            for a in range(10): tube('鋼絲', [(x, 0, .33), (x+.3*math.cos(a*.628), 0, .33+.3*math.sin(a*.628))], .002, 'chrome', False)
        for P in ([(-.52, 0, .33), (-.18, 0, .78), (.36, 0, .8), (-.05, 0, .3), (-.52, 0, .33)], [(-.05, 0, .3), (-.2, 0, .92)], [(.52, 0, .33), (.34, 0, .98)]): tube('車架', P, .017, 'blue', False)
        tube('車把', [(.25, -.25, 1.0), (.36, 0, 1.0), (.25, .25, 1.0)], .012, 'chrome'); ball('坐墊', (-.21, 0, .95), (.13, .07, .035), 'black'); box('車籃', (.58, 0, .85), (.25, .3, .2), 'steel_dark', .01, taper=1.2)
with group('桌椅'):
    with at(-1.45, -3.45, .748):   # 小菜碟、茶杯
        with at(-.02, .03, 0, s=.62): lathe('小碟', [(0, .012), (.09, .012), (.128, .035), (.13, .03), (.09, 0), (0, 0)], 'white'); [box('豆干絲', (-.04+(i % 4)*.027, -.04+(i//4)*.035, .03+.01*(i % 2)), (.05, .014, .014), 'tofu', .002, (0, 0, i*.9)) for i in range(12)]
        lathe('茶杯', [(0, .008), (.03, .008), (.037, .085), (.04, .085), (.032, 0), (0, 0)], 'white', (-.48, .16, 0)); cyl('茶', (-.48, .16, .066), .034, .003, 'soup')
        for x in (-.28, .24): lathe('湯匙', [(0, .004), (.025, .012), (.027, .012), (.012, 0), (0, 0)], 'white', (x+.02, -.31, 0)); box('匙柄', (x+.075, -.325, .012), (.08, .014, .007), 'white', .002, (0, -.06, -.25))
with group('機車'), at(2.5, -2.05, 0, rz=math.radians(-142), s=1.06):
    for s in (-1, 1):
        tube('側飾線', [(-.86, s*.115, .70), (-.6, s*.164, .67), (-.3, s*.160, .64), (-.13, s*.128, .60)], .007, 'chrome'); tube('側飾線', [(-.8, s*.12, .55), (-.55, s*.163, .52), (-.3, s*.163, .48), (-.14, s*.13, .45)], .005, 'cream')
    cyl('儀表', (.29, 0, 1.095), .05, .02, 'chrome', rot=(0, -.35, 0)); cyl('表盤', (.283, 0, 1.115), .042, .003, 'paper', rot=(0, -.35, 0))

# ================= 燈光、相機、算圖 =================
def light(name, kind, loc, energy, color, size=.1, target=None):
    l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = color
    if kind == 'AREA': l.size = size
    else: l.shadow_soft_size = size
    o = bpy.data.objects.new(name, l); C['燈光'].objects.link(o); o.location = loc
    if target: o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_glossy = kind != 'AREA'; return o
light('天空補光', 'AREA', (-4, -9, 7.5), 470, (.56, .70, 1), 6, (0, -1, 1)); light('暖側光', 'AREA', (7, -6, 4.5), 190, (1, .62, .38), 3, (0, -2, 1))
for x in (-1.6, -.5, .6): light('棚下燈', 'POINT', (x, -1.6, 2.2), 46, (1, .66, .34), .12)
light('招牌洗牆', 'AREA', (-.5, -1.5, 3.9), 25, (1, .7, .42), 2, (-.5, 0, 3.6)); light('路燈光', 'POINT', (2.8, -.12, 3.4), 90, (1, .72, .42), .1)
light('巷內燈', 'POINT', (2.7, 6, 3), 130, (1, .66, .36), .3); light('桌邊燈', 'POINT', (-.6, -4.6, 2.6), 42, (1, .75, .5), .5)
w = bpy.data.worlds.new('黃昏'); w.use_nodes = True; nt = w.node_tree; tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); r = nt.nodes.new('ShaderNodeValToRGB')
nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs[2], r.inputs[0]); nt.links.new(r.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .75
e = r.color_ramp.elements; e[0].color = (.95, .42, .22, 1); e[0].position = .05; e[1].color = (.07, .14, .36, 1); e[1].position = .62; q = e.new(.24); q.color = (.42, .34, .52, 1)
cam = bpy.data.objects.new('相機', bpy.data.cameras.new('相機')); C['燈光'].objects.link(cam); cam.location = (1.15, -9.7, 2.7); cam.data.lens = 38
cam.rotation_euler = (Vector((-.12, 0, 1.62))-cam.location).to_track_quat('-Z', 'Y').to_euler()
for s in (SA, SB):
    s.camera = cam; s.world = w; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = SAMPLES; c.use_adaptive_sampling = True; s.render.use_border = bool(opt('--border', ''));  c.adaptive_threshold = .015; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.seed = 3; c.sample_clamp_indirect = 4; c.max_bounces = 8; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False
    s.render.resolution_x = W; s.render.resolution_y = W*3//4; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = opt('--exposure', .35)
    s.render.image_settings.file_format = 'PNG'; s.render.filepath = '//render'

LABEL = dict(sock='二樓曬衣竿：少了一隻黃襪子', bird='電線上：三隻麻雀變兩隻', bulb='雨棚下：少了一顆燈泡', clock='牆上時鐘：6:10 變 6:50', price='價目表：餛飩湯 50 漲到 60', bowls='檯面疊碗：7 個剩 5 個', egg='右邊那碗麵：半顆蛋不見了', stool='塑膠椅：紅色變藍色', tail='橘貓：尾巴換邊', mirror='機車：少了一支後視鏡')
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = []
def bounds(o, s):
    ev = o.evaluated_get(s.view_layers[0].depsgraph if s != SA else dg); me = ev.to_mesh(); P = [world_to_camera_view(s, cam, o.matrix_world @ v.co) for v in me.vertices]; ev.to_mesh_clear(); return P
SB.view_layers[0].update()
for k in LABEL:
    P = [p for o in SPOTS[k] for p in bounds(o, SA if o.name in DA.objects else SB)]
    xs, ys = [p.x for p in P], [1-p.y for p in P]; out.append(dict(id=k, label=LABEL[k], box=[round(v, 4) for v in (min(xs), min(ys), max(xs), max(ys))]))
json.dump(out, open(OUT+'/spots.json', 'w'), ensure_ascii=False, indent=1)
print('objects', len(bpy.data.objects), 'spots', len(out))
for f in FONT.values(): f.pack()
bpy.ops.wm.save_as_mainfile(filepath=OUT+'/noodle-stall.blend', compress=True)
if '--norender' not in argv:
    for s, n in ((SA, 'a'), (SB, 'b')):
        if s.render.use_border:   # --border x0,y0,x1,y1 (左上原點, 0-1) 只算局部
            x0, y0, x1, y1 = map(float, opt('--border', '').split(',')); s.render.use_crop_to_border = True
            s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = x0, x1, 1-y1, 1-y0
        if ONLY and ONLY.lower() != n: continue
        s.render.filepath = f'{OUT}/{n}.png'; bpy.ops.render.render(write_still=True, scene=s.name)
        from PIL import Image, ImageFilter   # 後製光暈（兩圖同一套參數）
        import numpy as np
        im = Image.open(s.render.filepath).convert('RGB'); a = np.asarray(im, float)/255; h = np.clip((a.max(2, keepdims=True)-.86)/.14, 0, 1)*a; g = np.zeros_like(a)
        src = Image.fromarray((h*255).astype('uint8'))
        for rad, k in ((.005, .30), (.018, .30), (.05, .28)): g += np.asarray(src.filter(ImageFilter.GaussianBlur(rad*W)), float)/255*k*np.array([1, .78, .5])
        o = 1-(1-a)*(1-np.clip(g, 0, 1)); Image.fromarray((o*255).clip(0, 255).astype('uint8')).save(s.render.filepath)
