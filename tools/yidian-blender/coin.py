"""順流代幣：鎏金琺瑯，正面 logo、背面「順流」。（檔名不可叫 token.py，會蓋掉標準函式庫）
用法: python coin.py <outdir> <字型.ttf> <size> <samples> <起> <迄> [總格數=36] [款式=flow|goat|pomelo|junk|kidney|deer]"""
import bpy, sys, math, re, os
from mathutils import Matrix, Vector
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from shapely import affinity
out,FONT,Z,N,A,B=sys.argv[1],sys.argv[2],*map(int,sys.argv[3:7]); T=int(sys.argv[7]) if len(sys.argv)>7 else 36
K=sys.argv[8] if len(sys.argv)>8 else 'flow'
# 款式：金屬、暗金屬、外圈琺瑯、正面底色、背面圓底、正面下方四字、背面大字
TH=dict(flow=('f2b43a','b9781c','07323f','ff3d2a','d8321f','台江藏寶圖','順流'),goat=('f2b43a','b9781c','8e1220','ff5a3c','c8201c','三羊開泰','大吉'),
 pomelo=('f0c04a','a87a1c','0d4a26','ffd98a','1c7a3c','文旦飄香','團圓'),junk=('dfe6ee','8b98a8','0a2a5e','ff9a4a','134a9c','台江帆影','順風'),
 kidney=('f5a58c','b5604a','4a1238','ffe3d0','a81f5a','腎利人生','暢通'),deer=('d98a4a','8a4a20','123a34','9fdcc0','0f6a5c','鹿影迎春','平安'))[K]
HERE=os.path.dirname(os.path.abspath(__file__)); LOGO=os.path.join(HERE,'../../media/tmap/logo-mark.svg')
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
lin=lambda h:tuple((c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4) for c in(int(h[i:i+2],16)/255 for i in(0,2,4)))+(1,)
def mat(n,c,met=0,ro=.3,coat=0,em=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; I=b.inputs
    I['Base Color'].default_value=lin(c); I['Metallic'].default_value=met; I['Roughness'].default_value=ro; I['Coat Weight'].default_value=coat; I['Coat Roughness'].default_value=.04
    if em: I['Emission Color'].default_value=lin(c); I['Emission Strength'].default_value=em
    return m
gold=mat('gold',TH[0],1,.2); deep=mat('deep',TH[1],1,.38); field=mat('field',TH[2],.55,.3,1)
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
puck(R-.02,.05,.016,mat('red',TH[3],.25 if K=='flow' else .08,.16,1))
if K=='flow': flat(used.buffer(.004).intersection(disc(R-.008)),.057,.016,gold,.003)   # 底層是整片紅日，水波底下墊金
for c,g in seen if K=='flow' else []:
    if c=='e2452f': continue
    g=g.buffer(-.012).buffer(.0055)
    if c in col: h,e=col[c]; flat(g,.066 if c!='0b3a4a' else .062,.016,mat(c,h,.25,.16,1,e),.004)
for c,g in parts if K=='flow' else []:                                                         # 水滴與高光疊在最上面，鑲金邊
    if c in top: g=g.buffer(-.012).buffer(.012); flat(g.buffer(.012),.07,.02,gold,.004); flat(g.buffer(-.002),.08,.016,mat(c,col[c][0],.1,.12,1,.25),.004)
# 其他款式：shapely 拼出圖案，每塊都鑲金屬邊。層 (圖形, 顏色, 高度階)
from shapely.geometry import LineString, box
def E(x,y,a,b=None,rot=0): return affinity.translate(affinity.rotate(affinity.scale(Point(0,0).buffer(1,48),a,b or a),rot,origin=(0,0)),x,y)
def L(p,w,n=5):
    """平滑曲線（Catmull-Rom）加寬度"""
    q=[p[0],*p,p[-1]]; o=[]
    for i in range(1,len(q)-2):
        a,b,c,d=q[i-1:i+3]
        for t in[k/12 for k in range(12)]: o.append(tuple(.5*(2*b[j]+(c[j]-a[j])*t+(2*a[j]-5*b[j]+4*c[j]-d[j])*t*t+(3*b[j]-a[j]-3*c[j]+d[j])*t**3) for j in(0,1)))
    return LineString(o+[p[-1]]).buffer(w,16)
def P(p,s=.02):
    g=LineString([*p,p[0]]); return Polygon(p).buffer(-s).buffer(2*s,16).buffer(-s)
def C(p):
    """封閉平滑曲線"""
    n=len(p); o=[]
    for i in range(n):
        a,b,c,d=(p[(i+j)%n] for j in(-1,0,1,2))
        for t in[k/14 for k in range(14)]: o.append(tuple(.5*(2*b[j]+(c[j]-a[j])*t+(2*a[j]-5*b[j]+4*c[j]-d[j])*t*t+(3*b[j]-a[j]-3*c[j]+d[j])*t**3) for j in(0,1)))
    return Polygon(o).buffer(0)
U=unary_union; mir=lambda g:affinity.scale(g,-1,1,origin=(0,0)); two=lambda g:U([g,mir(g)])
def art():
    if K=='goat':
        horn=L([(.13,.27),(.27,.43),(.45,.36),(.47,.17),(.35,.09),(.29,.18)],.055)
        wool=U([E(.23*math.cos(a),.27+.11*math.sin(a),.105) for a in[2*math.pi*i/9 for i in range(9)]]+[E(0,.27,.23,.12)])
        body=U([E(.33*math.cos(a),-.42+.16*math.sin(a),.12) for a in[2*math.pi*i/11 for i in range(11)]]+[E(0,-.42,.33,.17)])
        return[(body,'fff4e0',0),(two(horn),'e8932a',1),(two(E(.36,-.02,.15,.07,-24)),'f0b08a',1),(E(0,-.09,.27,.29),'ffd9b8',2),(wool,'fffaf0',3),(two(E(.115,-.035,.044,.058)),'2a1410',3),(two(E(.18,-.19,.055,.035)),'ff7a6a',3),(U([E(0,-.18,.045,.028),L([(-.07,-.255),(-.03,-.28),(0,-.25),(.03,-.28),(.07,-.255)],.011)]),'8a2f22',3),(E(0,-.42,.075),'ffc21f',4)]
    if K=='pomelo':
        f=C([(0,.27),(.1,.24),(.2,.1),(.34,-.08),(.4,-.27),(.33,-.44),(.16,-.53),(0,-.54),(-.16,-.53),(-.33,-.44),(-.4,-.27),(-.34,-.08),(-.2,.1),(-.1,.24)])
        leaf=lambda x,y,r,k=1:affinity.translate(affinity.rotate(affinity.scale(E(0,.13,.13).intersection(E(.12,.13,.22)).intersection(E(-.12,.13,.22)),k,1.35*k,origin=(0,0)),r,origin=(0,0)),x,y)
        fl=U([E(.38+.075*math.cos(a),.16+.075*math.sin(a),.062,.042,math.degrees(a)) for a in[math.pi/2+2*math.pi*i/5 for i in range(5)]])
        return[(U([L([(0,.26),(.01,.36),(.05,.43)],.028)]),'7a4a1c',1),(leaf(.02,.31,-68,1.25),'1f9a4a',1),(leaf(0,.31,62,1.15),'35b85a',1),(f,'c4dc3a',2),(E(-.19,-.1,.045,.12,-28),'f2f8a8',3),(two(E(.12,-.24,.035,.045)),'3a2a10',3),(two(E(.21,-.33,.05,.032)),'ff9a7a',3),(L([(-.06,-.33),(0,-.365),(.06,-.33)],.013),'3a2a10',3),(fl,'fffaf0',4),(E(.38,.16,.036),'ffc21f',5)]
    if K=='junk':
        def sail(x,y,w,h,k):
            o=[P([(x-w*.42,y),(x+w*.58,y+.03),(x+w*.5,y+h*.72),(x-w*.1,y+h),(x-w*.4,y+h*.8)],.012)]; cut=[LineString([(x-w,y+h*t),(x+w,y+h*t+.05)]).buffer(.009) for t in(.2,.4,.6,.8)]; return o[0].difference(U(cut))
        hull=P([(-.5,-.12),(-.36,-.17),(.3,-.17),(.5,-.05),(.4,-.34),(-.34,-.34)],.02)
        wav=lambda y,ph,h:P([(-.75,-.75),*[(-.75+.05*i,y+h*math.sin(i*.9+ph)) for i in range(31)],(.75,-.75)],.004).intersection(disc(R-.03))
        return[(E(.3,.3,.15),'ffe27a',0),(U([box(-.215,-.16,-.19,.44),box(.165,-.16,.19,.28)]),'6a3a1c',1),(sail(-.19,-.08,.42,.5,1),'e8402a',2),(sail(.2,-.08,.3,.33,1),'ffb02a',2),(hull,'8a4a22',3),(P([(-.47,-.16),(-.36,-.205),(.3,-.205),(.46,-.12),(.44,-.17),(.3,-.25),(-.36,-.25),(-.45,-.21)],.006),'fff0d0',4),(wav(-.32,0,.03),'2fb0e0',5),(wav(-.44,1.7,.028),'0f66c0',6)]
    if K=='kidney':
        k=C([(.2,.42),(.34,.44),(.46,.32),(.48,.13),(.42,-.06),(.3,-.13),(.2,-.07),(.21,.04),(.26,.12),(.25,.22),(.17,.3)])
        ur=L([(.235,.14),(.13,.1),(.09,-.03),(.085,-.17),(.05,-.28)],.03)
        drop=P([(0,-.12),*[(.155*math.cos(a),-.39+.155*math.sin(a)) for a in[math.radians(d) for d in range(35,-216,-14)]]],.01)
        return[(two(ur),'ffc93c',1),(two(k),'e8486a',2),(two(L([(.36,.37),(.425,.27),(.43,.14)],.022)),'ffc0cc',3),(drop,'2fc0e8',4),(E(-.045,-.27,.016,.04,-25),'eafcff',5),(two(E(.062,-.375,.024,.032)),'0a2a4a',5),(L([(-.055,-.445),(0,-.48),(.055,-.445)],.013),'0a2a4a',5)]
    if K=='deer':
        an=U([L([(.09,.16),(.17,.29),(.2,.42),(.15,.54)],.026),L([(.18,.31),(.29,.36),(.34,.48)],.023),L([(.13,.22),(.27,.23),(.42,.31)],.022)])
        head=C([(0,.2),(.13,.18),(.2,.06),(.19,-.08),(.11,-.26),(.08,-.36),(0,-.39),(-.08,-.36),(-.11,-.26),(-.19,-.08),(-.2,.06),(-.13,.18)])
        bodyd=P([(-.16,-.24),(.16,-.24),(.4,-.6),(-.4,-.6)],.04).intersection(disc(R-.03))
        return[(bodyd,'b0602a',0),(U([E(-.24,-.5,.03),E(.24,-.5,.03),E(-.13,-.44,.026),E(.13,-.44,.026)]),'fff2d8',1),(two(an),'f6dca8',1),(two(E(.31,.1,.15,.066,24)),'c87a3c',1),(two(E(.315,.1,.09,.032,24)),'ffc8b0',2),(head,'d08040',2),(P([(0,-.02),(.07,-.18),(.08,-.33),(0,-.37),(-.08,-.33),(-.07,-.18)],.02),'fff2d8',3),(two(E(.115,-.03,.034,.046)),'26120a',4),(E(0,-.32,.05,.034),'3a1a10',5),(U([E(0,.1,.022),E(-.055,.07,.018),E(.055,.07,.018)]),'fff2d8',4)]
if K!='flow':
    for g,c,z in sorted(art(),key=lambda t:t[2]):
        g=g.intersection(disc(R-.03)); flat(g.buffer(.012),.06+z*.011,.018,gold,.003); flat(g,.068+z*.011,.016,mat(c,c,.1,.16,1,.06),.004)
# 文字：沿圓周排列
def glyph(ch,size):
    cu=bpy.data.curves.new('t','FONT'); cu.font=FN; cu.body=ch; cu.size=size; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=.016; cu.bevel_depth=.004 if size>.3 else 0; return cu
FN=bpy.data.fonts.load(FONT)
letter=mat('letter','ffd45e' if K in('flow','goat','pomelo') else 'fff0dc',.75,.3,0,.3)
def ring(s,size,r,step,mid,back,m=letter):
    for i,ch in enumerate(s):
        a=math.radians(mid-(i-(len(s)-1)/2)*step); o=link(bpy.data.objects.new('t',glyph(ch,size)),m); flip=-1 if math.sin(math.radians(mid))<0 else 1
        if flip<0: a=math.radians(mid+(i-(len(s)-1)/2)*step)
        M=Matrix.Translation((r*math.cos(a),r*math.sin(a),.058))@Matrix.Rotation(a-flip*math.pi/2,4,'Z')
        o.matrix_local=(Matrix.Rotation(math.pi,4,'Y') if back else Matrix())@M
def dots(r,degs,back,size=.017):
    for d in degs:
        a=math.radians(d); bpy.ops.mesh.primitive_uv_sphere_add(radius=size,segments=20,ring_count=12,location=(r*math.cos(a),r*math.sin(a),-.05 if back else .05)); o=bpy.context.object; o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons)); o.data.materials.append(gold); o.parent=root
ring('扭轉尿勢扭蛋機',.16,.775,15.5,90,False); ring(TH[5],.135 if K=='flow' else .165,.775,15.5 if K=='flow' else 19,-90,False); dots(.775,[*range(142,220,11),*range(-39,41,11)],False)
# 背面：放射光芒＋大字＋水波
puck(R,.045,.016,field,True)
rays=[Polygon([(.30*math.cos(a-.02),.30*math.sin(a-.02)),(.61*math.cos(a-.045),.61*math.sin(a-.045)),(.61*math.cos(a+.045),.61*math.sin(a+.045)),(.30*math.cos(a+.02),.30*math.sin(a+.02))]) for a in[2*math.pi*i/36 for i in range(36)]]
flat(unary_union(rays),.054,.01,deep,.003,True)
puck(.44,.058,.02,gold,True); puck(.42,.066,.02,mat('enam',TH[4],.3,.2,1),True)
for ch,y in((TH[6][0],.185),(TH[6][1],-.185)):
    o=link(bpy.data.objects.new('t',glyph(ch,.42)),gold); o.data.offset=.004 if K=='flow' else 0; o.data.bevel_depth=.004 if K=='flow' else .0015; o.matrix_local=Matrix.Rotation(math.pi,4,'Y')@Matrix.Translation((0,y,.088))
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
