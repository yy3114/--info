"""順流代幣：鎏金琺瑯，正面 logo、背面「順流」。（檔名不可叫 token.py，會蓋掉標準函式庫）
用法: python coin.py <outdir> <字型.ttf> <size> <samples> <起> <迄> [總格數=36]"""
import bpy, sys, math, re, os
from mathutils import Matrix, Vector
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from shapely import affinity
out,FONT,Z,N,A,B=sys.argv[1],sys.argv[2],*map(int,sys.argv[3:7]); T=int(sys.argv[7]) if len(sys.argv)>7 else 36
HERE=os.path.dirname(os.path.abspath(__file__)); LOGO=os.path.join(HERE,'../../media/tmap/logo-mark.svg')
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
lin=lambda h:tuple((c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4) for c in(int(h[i:i+2],16)/255 for i in(0,2,4)))+(1,)
def mat(n,c,met=0,ro=.3,coat=0,em=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; I=b.inputs
    I['Base Color'].default_value=lin(c); I['Metallic'].default_value=met; I['Roughness'].default_value=ro; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.04
    if em: I['Emission Color'].default_value=lin(c); I['Emission Strength'].default_value=em
    return m
gold=mat('gold','f2b43a',1,.2); deep=mat('deep','b9781c',1,.38); field=mat('field','07323f',.55,.3,1)
root=bpy.data.objects.new('coin',None); sc.collection.objects.link(root)
def link(o,m): o.data.materials.append(m); sc.collection.objects.link(o); o.parent=root; return o
def flat(g,z,h,m,bev=.006,back=False):
    """shapely 圖形 → 有倒角的浮雕"""
    for p in(getattr(g,'geoms',None) or [g]):
        if p.geom_type!='Polygon' or p.area<1e-5: continue
        cu=bpy.data.curves.new('f','CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'; cu.extrude=h/2; cu.bevel_depth=bev; cu.bevel_resolution=2; cu.offset=-bev
        for r in[p.exterior,*p.interiors]:
            q=list(r.coords)[:-1]; s=cu.splines.new('POLY'); s.points.add(len(q)-1); s.use_cyclic_u=True
            for k,(x,y) in enumerate(q): s.points[k].co=(x,y,0,1)
        o=link(bpy.data.objects.new('f',cu),m); o.location.z=z
        if back: o.matrix_local=Matrix.Rotation(math.pi,4,'Y')@Matrix.Translation((0,0,z))
def lathe(prof,m,n=240,teeth=0):
    v,f=[],[]; k=len(prof)
    for i in range(n):
        a=2*math.pi*i/n
        for r,z,t in prof: q=r-(t*.011 if teeth and i%4<2 else 0); v.append((q*math.cos(a),q*math.sin(a),z))
    for i in range(n):
        for j in range(k): f.append((i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+(j+1)%k,i*k+(j+1)%k))
    me=bpy.data.meshes.new('l'); me.from_pydata(v,[],f); me.update(); me.polygons.foreach_set('use_smooth',[not teeth]*len(f)); return link(bpy.data.objects.new('l',me),m)
H=.085
lathe([(.97,-H,1),(1.0,-H+.03,1),(1.0,H-.03,1),(.97,H,1),(.9,H,0),(.9,-H,0)],gold,640,1)              # 邊緣的齒紋
for s in(1,-1):
    pf=[(.9+.035*math.cos(t),s*(H-.004+.035*math.sin(t)),0) for t in[math.pi*k/10 for k in range(11)]]+[(.86,0,0),(.94,0,0)]; lathe(pf if s>0 else pf[::-1],gold)
    pf=[(.665+.018*math.cos(t),s*(.062+.018*math.sin(t)),0) for t in[math.pi*k/8 for k in range(9)]]+[(.645,0,0),(.685,0,0)]; lathe(pf if s>0 else pf[::-1],gold)
disc=lambda r:Point(0,0).buffer(r,96)
def puck(r,z,h,m,back=False,r0=0):
    """圓盤或圓環：旋轉成形，沒有填面接縫"""
    q=[(r0,z-h/2,0),(r-.004,z-h/2,0),(r,z,0),(r-.004,z+h/2,0),(r0,z+h/2,0)]; o=lathe(q,m,192); o.data.polygons.foreach_set('use_smooth',[False]*len(o.data.polygons))
    if back: o.matrix_local=Matrix.Rotation(math.pi,4,'Y')
puck(.9,0,.09,deep)
for bk in(False,True): puck(.872,.046,.012,field,bk,.68)
# 正面：logo 分色琺瑯，色塊之間留金線
svg=open(LOGO).read(); R=.63; k=R/172
def path(d):
    out=[]
    for part in d.split('M')[1:]:
        q=[tuple(map(float,x.split())) for x in part.replace('Z','').split('L')]; out.append(Polygon([((x-200)*k,(200-y)*k) for x,y in q]).buffer(0))
    r=out[0]
    for p in out[1:]: r=r.symmetric_difference(p)
    return r
parts=[(c,path(d)) for c,d in re.findall(r'<path fill="#(\w+)"[^>]*? d="([^"]+)"',svg)]
puck(R,.045,.02,gold); used=None; seen=[]
top=('fff7e6','ffb3a0')
for c,g in reversed(parts[1:]):                                            # 上層先放，下層扣掉已佔用的範圍
    if c in top: continue
    g=g.intersection(disc(R-.012)); g=g.difference(used) if used is not None else g
    if c!='e2452f': used=g if used is None else used.union(g)
    seen.append((c,g))
col={'e2452f':('ff3d2a',.0),'12808a':('0c9aa8',.0),'7fd6e4':('5fe0f2',.12),'d9f5f8':('e6fbff',.1),'0b3a4a':('07323f',0),'ffc93c':('ffbe1a',.12),'fff7e6':('fff7e6',.15),'ffb3a0':('ffc0b0',.1)}
puck(R-.02,.05,.016,mat('red','ff3d2a',.25,.16,1)); flat(used.buffer(.004).intersection(disc(R-.008)),.057,.016,gold,.003)   # 底層是整片紅日，水波底下墊金
for c,g in seen:
    if c=='e2452f': continue
    g=g.buffer(-.012).buffer(.0055)
    if c in col: h,e=col[c]; flat(g,.066 if c!='0b3a4a' else .062,.016,mat(c,h,.25,.16,1,e),.004)
for c,g in parts:                                                         # 水滴與高光疊在最上面，鑲金邊
    if c in top: g=g.buffer(-.012).buffer(.012); flat(g.buffer(.012),.07,.02,gold,.004); flat(g.buffer(-.002),.08,.016,mat(c,col[c][0],.1,.12,1,.25),.004)
# 文字：沿圓周排列
def glyph(ch,size):
    cu=bpy.data.curves.new('t','FONT'); cu.font=FN; cu.body=ch; cu.size=size; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=.016; cu.bevel_depth=.004 if size>.3 else 0; return cu
FN=bpy.data.fonts.load(FONT)
letter=mat('letter','ffd45e',.75,.3,0,.3)
def ring(s,size,r,step,mid,back,m=letter):
    for i,ch in enumerate(s):
        a=math.radians(mid-(i-(len(s)-1)/2)*step); o=link(bpy.data.objects.new('t',glyph(ch,size)),m); flip=-1 if math.sin(math.radians(mid))<0 else 1
        if flip<0: a=math.radians(mid+(i-(len(s)-1)/2)*step)
        M=Matrix.Translation((r*math.cos(a),r*math.sin(a),.058))@Matrix.Rotation(a-flip*math.pi/2,4,'Z')
        o.matrix_local=(Matrix.Rotation(math.pi,4,'Y') if back else Matrix())@M
def dots(r,degs,back,size=.017):
    for d in degs:
        a=math.radians(d); bpy.ops.mesh.primitive_uv_sphere_add(radius=size,segments=20,ring_count=12,location=(r*math.cos(a),r*math.sin(a),-.05 if back else .05)); o=bpy.context.object; o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons)); o.data.materials.append(gold); o.parent=root
ring('順流扭蛋機',.165,.775,19,90,False); ring('台江藏寶圖',.135,.775,15.5,-90,False); dots(.775,[*range(142,220,11),*range(-39,41,11)],False)
# 背面：放射光芒＋大字＋水波
puck(R,.045,.016,field,True)
rays=[Polygon([(.30*math.cos(a-.02),.30*math.sin(a-.02)),(.61*math.cos(a-.045),.61*math.sin(a-.045)),(.61*math.cos(a+.045),.61*math.sin(a+.045)),(.30*math.cos(a+.02),.30*math.sin(a+.02))]) for a in[2*math.pi*i/36 for i in range(36)]]
flat(unary_union(rays),.054,.01,deep,.003,True)
puck(.44,.058,.02,gold,True); puck(.42,.066,.02,mat('enam','d8321f',.3,.2,1),True)
for ch,y in(('順',.185),('流',-.185)):
    o=link(bpy.data.objects.new('t',glyph(ch,.42)),gold); o.data.offset=.004; o.matrix_local=Matrix.Rotation(math.pi,4,'Y')@Matrix.Translation((0,y,.088))
ring('過關領幣',.165,.775,20,90,True); ring('一枚一轉',.165,.775,18,-90,True); dots(.775,[*range(136,226,11),*range(-44,46,11)],True)
# 攝影棚：長條燈在金屬上掃出光帶，兩側青色與珊瑚色邊光
def light(p,e,w,h,c):
    l=bpy.data.lights.new('a','AREA'); l.energy=e; l.shape='RECTANGLE'; l.size=w; l.size_y=h; l.color=c; q=bpy.data.objects.new('a',l); q.location=p; q.rotation_euler=(-Vector(p)).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(q)
light((-2.4,-4,3.2),260,1.2,4,(1,.95,.85)); light((2.8,-4.2,1.2),130,.5,4.5,(1,.9,.75)); light((-4.2,-.6,-.6),260,.7,4,(.15,.9,1)); light((4.2,-.4,-.4),240,.7,4,(1,.3,.16)); light((0,-3,-4),70,4,.6,(1,.8,.5)); light((0,-6,.4),60,2.6,2.6,(1,1,1)); light((0,1,5),200,4,1,(1,.95,.85))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; g=w.node_tree.nodes['Background']; g.inputs[0].default_value=(.55,.6,.7,1); g.inputs[1].default_value=.32
c=bpy.data.cameras.new('c'); c.lens=85; o=bpy.data.objects.new('c',c); o.location=(0,-6.05,0); o.rotation_euler=(math.pi/2,0,0); sc.collection.objects.link(o); sc.camera=o
sc.render.engine='CYCLES'; sc.cycles.samples=N; sc.cycles.use_denoising=True; sc.render.film_transparent=True; sc.view_settings.view_transform='Standard'; sc.render.resolution_x=sc.render.resolution_y=Z; sc.render.use_persistent_data=True
tilt=Matrix.Rotation(math.radians(7),4,'X')
for i in range(A,B):
    root.matrix_world=tilt@Matrix.Rotation(2*math.pi*i/T,4,'Z')@Matrix.Rotation(math.pi/2,4,'X')
    sc.render.filepath=f'{out}/c{i:02d}.png'; bpy.ops.render.render(write_still=True)
