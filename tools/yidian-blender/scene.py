"""逸點亦旅示意場景（Blender 5.x / bpy）。鏡頭朝西，左為南。
用法: python scene.py <outdir> <job> [scale] [samples]
job: bg:0,3,5 | boat:0,3 | mask | bird | fly:起,迄（共 120 格，末格等於互動機位）"""
import bpy, math, random, sys
from mathutils import Vector, Matrix, noise
random.seed(11)
OUT, JOB = sys.argv[1], sys.argv[2]
SCALE = float(sys.argv[3]) if len(sys.argv) > 3 else 1
SPP = int(sys.argv[4]) if len(sys.argv) > 4 else 64
W, H = 1600, 720
# (太陽行程比例, 日落後分鐘)；網頁用同一張表
PH = [(.04,0),(.14,0),(.27,0),(.4,0),(.52,0),(.64,0),(.76,0),(.86,0),(.925,0),(.96,0),(.978,0),(.992,0),(1,8),(1,20),(1,35),(1,60)]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- 材質 ----------
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)+(1,)
def mat(name, col, rough=.7, vary=0, scale=3, bump=0, metal=0, spec=.4, sub=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links
    b=n['Principled BSDF']; b.inputs['Base Color'].default_value=lin(col); b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal; b.inputs['Specular IOR Level'].default_value=spec
    if vary or bump:
        t=n.new('ShaderNodeTexCoord'); z=n.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=scale; z.inputs['Detail'].default_value=6
        l.new(t.outputs['Object'],z.inputs['Vector'])
        if vary:
            h=n.new('ShaderNodeHueSaturation'); r=n.new('ShaderNodeMapRange'); r.inputs[1].default_value=.3; r.inputs[2].default_value=.7
            r.inputs[3].default_value=1-vary; r.inputs[4].default_value=1+vary
            l.new(z.outputs[0],r.inputs[0]); l.new(r.outputs[0],h.inputs['Value']); h.inputs['Color'].default_value=lin(col); l.new(h.outputs[0],b.inputs['Base Color'])
        if bump:
            q=n.new('ShaderNodeBump'); q.inputs['Strength'].default_value=bump; q.inputs['Distance'].default_value=.1; l.new(z.outputs[0],q.inputs['Height']); l.new(q.outputs[0],b.inputs['Normal'])
    return m
def leafmat(name,c1,c2):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links
    b=n['Principled BSDF']; b.inputs['Roughness'].default_value=.55
    o=n.new('ShaderNodeObjectInfo'); g=n.new('ShaderNodeNewGeometry'); a=n.new('ShaderNodeMath'); a.operation='ADD'
    l.new(o.outputs['Random'],a.inputs[0]); l.new(g.outputs['Random Per Island'],a.inputs[1])
    d=n.new('ShaderNodeMath'); d.operation='MULTIPLY'; d.inputs[1].default_value=.5; l.new(a.outputs[0],d.inputs[0])
    r=n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color=lin(c1); r.color_ramp.elements[1].color=lin(c2); l.new(d.outputs[0],r.inputs[0])
    l.new(r.outputs[0],b.inputs['Base Color'])
    t=n.new('ShaderNodeBsdfTranslucent'); l.new(r.outputs[0],t.inputs[0]); x=n.new('ShaderNodeMixShader'); x.inputs[0].default_value=.35
    l.new(b.outputs[0],x.inputs[1]); l.new(t.outputs[0],x.inputs[2]); l.new(x.outputs[0],n['Material Output'].inputs[0]); return m
EMIT=[]
def glow(name,col,emit,k,rough=.08):
    m=mat(name,col,rough); b=m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value=lin(emit)
    if name.startswith('glass'):
        N=m.node_tree.nodes; g=N.new('ShaderNodeNewGeometry'); v=N.new('ShaderNodeMath'); v.operation='POWER'; v.inputs[1].default_value=1.7; q=N.new('ShaderNodeMath'); q.operation='MULTIPLY'
        m.node_tree.links.new(g.outputs['Random Per Island'],v.inputs[0]); m.node_tree.links.new(v.outputs[0],q.inputs[0]); m.node_tree.links.new(q.outputs[0],b.inputs['Emission Strength']); EMIT.append((q.inputs[1],k))
    else: EMIT.append((b.inputs['Emission Strength'],k))
    return m
def tiles(name,col):
    m=mat(name,col,.65,0); n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']
    u=n.new('ShaderNodeUVMap'); k=n.new('ShaderNodeTexBrick'); k.inputs['Scale'].default_value=1; k.inputs['Brick Width'].default_value=.55; k.inputs['Row Height'].default_value=.42
    k.inputs['Mortar Size'].default_value=.03; c=lin(col); k.inputs['Color1'].default_value=c; k.inputs['Color2'].default_value=tuple(x*.68 for x in c[:3])+(1,); k.inputs['Mortar'].default_value=tuple(x*.25 for x in c[:3])+(1,)
    l.new(u.outputs[0],k.inputs['Vector']); l.new(k.outputs[0],b.inputs['Base Color'])
    q=n.new('ShaderNodeBump'); q.inputs['Strength'].default_value=.6; q.inputs['Distance'].default_value=.08; q.invert=True; l.new(k.outputs[1],q.inputs['Height']); l.new(q.outputs[0],b.inputs['Normal']); return m
M=dict(white=mat('white','f1ece2',.8,.05,1.2,.15), pink=mat('pink','d9a48c',.8,.07,1.2,.15), trim=mat('trim','fbf8f0',.6),
 slate=tiles('slate','5d646b'), sand=tiles('sand','b7a390'), stone=mat('stone','cbb08c',.85,.13,.9,.3), stone2=mat('stone2','a98c6c',.85,.15,.9,.3),
 wood=mat('wood','7b4f31',.55,.2,5,.2), dark=mat('dark','3d2a1e',.5,.15,5), bamboo=mat('bamboo','c08d4b',.45,.2,4), rock=mat('rock','8b8780',.9,.3,2,.8),
 grass=mat('grass','7f9a45',.95,.3,.6,.6), path=mat('path','b9ab94',.9,.12,2,.3), trunk=mat('trunk','6e5a45',.9,.25,6,.5), hull=mat('hull','14181c',.18,spec=.6),
 deck=mat('deck','e8e4da',.4), thatch=mat('thatch','9c7850',.95,.35,9,.6), seat=mat('seat','6b3a22',.45),
 glass=glow('glass','20333a','ff9f45',1.9), glassb=glow('glassb','1d3038','ffb768',.5), lamp=glow('lamp','f5e6c4','ffae55',26), pool=glow('pool','2cc3d8','27c9ff',.75,.05), warm=glow('warm','8a5d38','ff9440',.6),
 skin=mat('skin','d9a57f'), red=mat('red','d5502f'), teal=mat('teal','2d8c86'), bird=mat('bird','ffffff',.6), black=mat('black','151719',.5),
 leaf=leafmat('leaf','466d28','a0bb52'), man=leafmat('man','2f5526','7a9c42'), palm=leafmat('palm','3e6424','93a94a'), reed=leafmat('reed','6d7a32','c9b46a'))

# ---------- 幾何工具 ----------
col=sc.collection
def mesh(name,v,f,ma,uv=None,smooth=False,link=True):
    me=bpy.data.meshes.new(name); me.from_pydata(v,[],f); 
    if uv:
        u=me.uv_layers.new(); i=0
        for p in uv:
            for c in p: u.data[i].uv=c; i+=1
    for m in (ma if isinstance(ma,list) else [ma]): me.materials.append(m)
    if smooth: me.shade_smooth()
    me.update(); o=bpy.data.objects.new(name,me)
    if link: col.objects.link(o)
    return o
class B:  # 合併多個方塊與管件成單一網格
    def __init__(s): s.v=[]; s.f=[]; s.m=[]; s.mats=[]; s.uv=[]
    def mi(s,m):
        m=M[m]
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def add(s,v,f,m,uv=None):
        k=len(s.v); s.v+=[tuple(x) for x in v]; i=s.mi(m)
        for j,q in enumerate(f): s.f.append(tuple(k+a for a in q)); s.m.append(i); s.uv.append(uv[j] if uv else [(0,0)]*len(q))
    def box(s,x,y,z,a,b,c,m):  # 中心 x,y、底 z、尺寸
        a/=2;b/=2
        s.add([(x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z),(x-a,y-b,z+c),(x+a,y-b,z+c),(x+a,y+b,z+c),(x-a,y+b,z+c)],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def tube(s,pts,r,m,n=6):
        v=[];f=[];pts=[Vector(p) for p in pts]
        for i,p in enumerate(pts):
            d=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized(); a=d.cross(Vector((0,0,1)) if abs(d.z)<.95 else Vector((1,0,0))).normalized(); b=d.cross(a)
            q=r(i/(len(pts)-1)) if callable(r) else r
            v+=[p+(a*math.cos(t*2*math.pi/n)+b*math.sin(t*2*math.pi/n))*q for t in range(n)]
        for i in range(len(pts)-1):
            for t in range(n): f.append((i*n+t,i*n+(t+1)%n,(i+1)*n+(t+1)%n,(i+1)*n+t))
        f+=[tuple(range(n))[::-1],tuple((len(pts)-1)*n+t for t in range(n))]; s.add(v,f,m)
    def obj(s,name,link=True):
        o=mesh(name,s.v,s.f,s.mats,s.uv,link=link)
        o.data.polygons.foreach_set('material_index',s.m); return o
def inst(o,x,y,z,s=1,r=None,zs=None):
    c=bpy.data.objects.new(o.name,o.data); c.location=(x,y,z); c.rotation_euler[2]=random.random()*6.28 if r is None else r; c.scale=(s,s,zs or s); col.objects.link(c); return c

# ---------- 地形 ----------
def island(pts,z=1.0,seed=0,m='grass'):
    P=[]
    n=len(pts)
    for i in range(n):  # Catmull-Rom 平滑岸線
        p=[Vector(pts[(i+k)%n]).to_3d() for k in (-1,0,1,2)]
        for j in range(8):
            t=j/8; P.append(.5*((2*p[1])+(p[2]-p[0])*t+(2*p[0]-5*p[1]+4*p[2]-p[3])*t*t+(3*p[1]-p[0]-3*p[2]+p[3])*t**3))
    c=sum(P,Vector())/len(P); L=[(-.6,1.0,0),(.35,0,-.6),(z*.85,0,-1.8),(z,0,-3.4)]; v=[];k=len(P)
    for h,_,ins in L:
        for i,p in enumerate(P):
            d=(P[(i+1)%k]-P[i-1]).normalized(); nn=Vector((-d.y,d.x,0)); 
            if nn.dot(c-p)<0: nn=-nn
            q=p+nn*(-ins); v.append((q.x,q.y,h+.12*noise.noise(q*.4)))
    f=[(r*k+i,r*k+(i+1)%k,(r+1)*k+(i+1)%k,(r+1)*k+i) for r in range(3) for i in range(k)]+[tuple(3*k+i for i in range(k))]
    mesh('island',v,f,M[m]); return P
def inside(p,P):
    r=False;j=len(P)-1
    for i in range(len(P)):
        if (P[i].y>p[1])!=(P[j].y>p[1]) and p[0]<(P[j].x-P[i].x)*(p[1]-P[i].y)/(P[j].y-P[i].y)+P[i].x: r=not r
        j=i
    return r
I=[island([(-9,-15),(8,-17),(30,-15),(62,-17),(90,-8),(90,62),(20,70),(-12,60),(-16,30),(-13,6)]),
   island([(-22,-15),(-45,-17),(-80,-13),(-95,20),(-90,64),(-40,66),(-27,40),(-26,14)]),
   island([(-90,86),(-30,78),(30,84),(95,78),(120,100),(40,112),(-50,108),(-120,104)],.7), 
   island([(-150,140),(-60,128),(-10,136),(-30,150),(-120,156)],.6), island([(20,132),(90,126),(160,140),(110,154),(40,150)],.6),
   island([(-60,-50),(-27,-47),(-18,-51),(-20,-62),(-60,-66)],1.0), island([(20,-50),(30,-46),(60,-50),(60,-66),(22,-62)],1.0)]
# 水
def water():
    m=bpy.data.materials.new('water'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']
    b.inputs['Base Color'].default_value=lin('2a6258'); b.inputs['Roughness'].default_value=.04; b.inputs['IOR'].default_value=1.4
    g=n.new('ShaderNodeNewGeometry'); mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.5,1.5,1); l.new(g.outputs['Position'],mp.inputs[0])
    cd=n.new('ShaderNodeCameraData'); rr=n.new('ShaderNodeMapRange'); rr.inputs[1].default_value=90; rr.inputs[2].default_value=420; rr.inputs[3].default_value=.04; rr.inputs[4].default_value=.42; l.new(cd.outputs['View Distance'],rr.inputs[0]); l.new(rr.outputs[0],b.inputs['Roughness'])
    a=n.new('ShaderNodeTexNoise'); a.inputs['Scale'].default_value=.9; a.inputs['Detail'].default_value=4; l.new(mp.outputs[0],a.inputs['Vector'])
    q=n.new('ShaderNodeBump'); q.inputs['Strength'].default_value=.22; q.inputs['Distance'].default_value=.12; l.new(a.outputs[0],q.inputs['Height']); l.new(q.outputs[0],b.inputs['Normal'])
    return mesh('water',[(-900,-90,0),(900,-90,0),(900,2500,0),(-900,2500,0)],[(0,1,2,3)],m)
WATER=water()

# ---------- 植栽 ----------
def tree(name,m,n,blobs,h,ls):
    b=B(); b.tube([(0,0,-.3),(.1,.05,h*.45),(0,.1,h*.8)],lambda t:.16*(1-t*.6),'trunk')
    for _ in range(5):
        a=random.random()*6.28; b.tube([(0,0,h*.4),(math.cos(a)*h*.22,math.sin(a)*h*.22,h*.75)],.06,'trunk',4)
    for bx,by,bz,br in blobs:
        for _ in range(n):
            d=Vector([random.gauss(0,1) for _ in range(3)]).normalized(); p=Vector((bx,by,bz))+Vector((d.x,d.y,d.z*.75))*br*(random.random()**.35)
            u=Vector([random.gauss(0,1) for _ in range(3)]).normalized(); w=u.cross(d).normalized(); s=ls*(.7+random.random()*.7)
            b.add([p-u*s,p-w*s*.5,p+u*s,p+w*s*.5],[(0,1,2,3)],m)
    return b.obj(name,False)
def blobs(k,r,h): return [(random.uniform(-r,r),random.uniform(-r,r),h+random.uniform(-r*.45,r*.55),r*random.uniform(.55,.85)) for _ in range(k)]
TR=[tree('t%d'%i,'leaf',330,blobs(7,1.7,4.2),5,.2) for i in range(3)]
MG=[tree('m%d'%i,'man',170,blobs(7,2.1,2.7),3,.32) for i in range(3)]
SH=[tree('s%d'%i,'leaf',150,blobs(4,.6,.55),.8,.13) for i in range(2)]
def palm():
    b=B(); b.tube([(0,0,-.3),(.15,0,3),(.05,0,6.5)],lambda t:.2-.06*t,'trunk',8)
    for i in range(24):
        a=i*2.4; e=random.uniform(-.5,1.1); L=random.uniform(1.7,2.3); ax=Vector((math.cos(a),math.sin(a),0)); sd=Vector((-math.sin(a),math.cos(a),0)); P=[]
        for k in range(7):
            t=k/6; P.append(Vector((.05,0,6.5))+ax*L*t*math.cos(e*(1-t*.3))+Vector((0,0,L*(math.sin(e)*t-.55*t*t))))
        for k in range(1,6):
            for sg in(-1,1):
                for j in (0,.5):
                    p=P[k].lerp(P[k+1],j); q=p+sd*sg*.75*(1-k/8)+ax*.4-Vector((0,0,.3)); b.add([p-ax*.05,p+ax*.07,q],[(0,1,2)],'palm')
    return b.obj('palm',False)
PA=palm()
def tuft(n,h,m,sp):
    b=B()
    for _ in range(n):
        a=random.random()*6.28; r=random.random()*sp; x,y=math.cos(a)*r,math.sin(a)*r; L=h*random.uniform(.5,1); dx,dy=random.gauss(0,.25)*L,random.gauss(0,.25)*L; w=.02+.008*h; c,s=math.cos(a)*w,math.sin(a)*w
        b.add([(x-c,y-s,0),(x+c,y+s,0),(x+dx*.4+c*.7,y+dy*.4+s*.7,L*.6),(x+dx*.4-c*.7,y+dy*.4-s*.7,L*.6),(x+dx,y+dy,L)],[(0,1,2,3),(3,2,4)],m)
    return b.obj('tuft',False)
GR=[tuft(45,.45,'leaf',.5) for _ in range(3)]; RE=[tuft(38,2.1,'reed',.5) for _ in range(2)]
KEEP=[]  # (x,y,r) 不種植
def scatter(objs,P,n,z,smin,smax,cond=lambda x,y:True):
    xs=[p.x for p in P]; ys=[p.y for p in P]; k=t=0
    while k<n and t<n*30:
        t+=1; x,y=random.uniform(min(xs),max(xs)),random.uniform(min(ys),max(ys))
        if inside((x,y),P) and cond(x,y) and all((x-a)**2+(y-b)**2>r*r for a,b,r in KEEP):
            inst(random.choice(objs),x,y,z,random.uniform(smin,smax)); k+=1
RK=[]
for i in range(3):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.5); o=bpy.context.object
    for v in o.data.vertices: v.co*=1+.45*noise.noise(v.co*2.2+Vector((i*7,0,0)))
    o.data.materials.append(M['rock']); o.data.shade_smooth(); col.objects.unlink(o); RK.append(o)

# ---------- 別墅 ----------
def villa(x,y,r,wall='white',roof='slate',L=11,D=8,H=3.2,flip=1):
    b=B(); rise=2.3; ov=.75; rx=D*.12*flip
    b.box(0,0,-1,L+.1,D+.1,1.5,'rock'); b.box(0,0,.4,L,D,H,wall)
    # 山牆（屋脊沿 x）
    for s in(-1,1): b.add([(s*L/2,-D/2,H+.4),(s*L/2,D/2,H+.4),(s*L/2,rx,H+.4+rise)],[(0,1,2)],wall)
    z0=H+.4
    for sg in(-1,1):
        dy=(D/2+ov); run=abs(sg*dy-rx); sl=rise/(D/2-sg*rx) ; ze=z0+rise-sl*run; a=L/2+ov; ln=math.hypot(run,z0+rise-ze)
        T=.24; b.add([(-a,sg*dy,ze+T),(a,sg*dy,ze+T),(a,rx,z0+rise+T),(-a,rx,z0+rise+T)],[(0,1,2,3) if sg<0 else (3,2,1,0)],roof,[[(0,0),(2*a,0),(2*a,ln),(0,ln)] if sg<0 else [(0,ln),(2*a,ln),(2*a,0),(0,0)]])
        b.add([(-a,sg*dy,ze),(a,sg*dy,ze),(a,rx,z0+rise),(-a,rx,z0+rise)],[(3,2,1,0) if sg<0 else (0,1,2,3)],'trim')
        b.add([(-a,sg*dy,ze),(a,sg*dy,ze),(a,sg*dy,ze+T),(-a,sg*dy,ze+T)],[(0,1,2,3) if sg<0 else (3,2,1,0)],'trim')
        for e in(-1,1): b.add([(e*a,sg*dy,ze-.05),(e*a,rx,z0+rise-.05),(e*a,rx,z0+rise+T+.03),(e*a,sg*dy,ze+T+.03)],[(0,1,2,3),(3,2,1,0)],'trim')
    b.box(0,rx,z0+rise+.18,2*(L/2+ov),.3,.16,'trim')
    def win(cx,w,h,z,face):
        if face=='f': b.box(cx,-D/2-.02,z,w+.24,.12,h+.24,'dark'); b.box(cx,-D/2-.06,z+.12,w,.12,h,'glass'); b.box(cx,-D/2-.1,z+.1,.07,.12,h,'dark'); b.box(cx,-D/2-.1,z+h*.62,w,.12,.07,'dark')
        else: b.box(face*(L/2+.02),cx,z,.12,w+.24,h+.24,'dark'); b.box(face*(L/2+.06),cx,z+.12,.12,w,h,'glass'); b.box(face*(L/2+.1),cx,z+.1,.12,.07,h,'dark')
    win(-L*.3,1.2,1.5,1.4,'f'); win(-L*.02,2.4,2.3,.55,'f'); 
    for s in(-1,1): win(-1.4,1.1,1.5,1.4,s); win(1.4,1.1,1.5,1.4,s)
    # 木棚架與露台
    px=L*.33; b.box(px,-D/2-1.5,-.4,4,3,.95,'path')
    for i in(-1,1): b.box(px+i*1.8,-D/2-2.8,.5,.18,.18,2.6,'wood')
    b.box(px,-D/2-2.8,3.1,4.3,.2,.2,'wood')
    for i in range(11): b.box(px-2+i*.4,-D/2-1.45,3.28,.09,3.1,.14,'wood')
    b.box(px,-D/2-.03,.55,2.6,.12,2.3,'glass')
    for i in range(9): b.box(px-1.8+i*.45,-D/2-2.9,.5,.05,.05,.95,'wood')
    b.box(px,-D/2-2.9,1.4,3.8,.09,.08,'wood'); b.box(px,-D/2-1.4,2.75,.22,.22,.3,'lamp')
    o=b.obj('villa'); o.location=(x,y,1); o.rotation_euler[2]=r; KEEP.append((x,y,8)); return o
villa(-35,-3,.2,flip=1); villa(-52,4,-.1,'pink','sand',flip=-1); villa(-36,17,.32,'pink','sand',flip=-1); villa(-56,24,.05); villa(-38,38,.1,'white','slate'); villa(-62,42,0,'pink','slate')
villa(34,0,-.28,flip=1); villa(52,4,.1,'pink','sand',flip=-1); villa(45,20,-.3,'pink','slate'); villa(64,24,0); villa(72,-3,-.1,'white','sand')

# ---------- 主樓：六層、階狀、屋頂泳池與棚架酒吧 ----------
def hotel():
    b=B(); F=3.3
    def wing(x,y,w,d,n,z=0):
        b.box(x,y,z,w,d,n*F+.4,'stone2')
        for i in range(n):
            zz=z+i*F; b.box(x,y-d/2-.9,zz+F-.35,w+.7,2.3,.38,'stone'); k=int(w/3.6); s=w/k
            for j in range(k):
                cx=x-w/2+s*(j+.5); g='glass' if random.random()<.62 else 'glassb'
                b.box(cx,y-d/2-.03,zz+.45,s-.9,.12,F-1,'dark'); b.box(cx,y-d/2-.09,zz+.5,s-1.05,.1,F-1.15,g); b.box(cx,y-d/2-.13,zz+.5,.07,.1,F-1.15,'dark')
                b.box(x-w/2+s*j,y-d/2-.9,zz,.38,2.1,F-.3,'stone')
                if i: b.box(cx,y-d/2-1.95,zz+.95,s-.4,.06,.07,'dark'); [b.box(cx-s/2+.35+q*(s-.7)/9,y-d/2-1.95,zz,.045,.045,1,'dark') for q in range(10)]
                if (i*3+j*5)%7==0:  # 木格柵
                    for q in range(6): b.box(cx+s*.2+q*.17,y-d/2-1.9,zz,.08,.08,F-.4,'wood')
            b.box(x+w/2,y-d/2-.9,zz,.38,2.1,F-.3,'stone')
            for sd in(-1,1):
                for q in range(int(d/4)): b.box(x+sd*(w/2+.03),y-d/2+2+q*4,zz+.9,.12,1.4,1.7,'glass' if random.random()<.5 else 'glassb')
        b.box(x,y,z+n*F+.4,w+.8,d+.8,.3,'stone'); 
        for a,c,e,g in((0,-d/2-.2,w+.8,.25),(0,d/2+.2,w+.8,.25),(-w/2-.2,0,.25,d+.8),(w/2+.2,0,.25,d+.8)): b.box(x+a,y+c,z+n*F+.6,e,g,.75,'stone')
    wing(-12,2,22,13,5); wing(10,-1,24,14,6); wing(27,4,12,12,4)
    zt=5*F+.7   # 左翼屋頂泳池
    b.box(-12,-1.8,zt,18,5.4,1.25,'trim'); b.box(-12,-1.8,zt+1.15,17.5,4.9,.16,'pool'); b.add([(-20.9,-4.56,zt+.12),(-3.1,-4.56,zt+.12),(-3.1,-4.56,zt+1.2),(-20.9,-4.56,zt+1.2)],[(0,1,2,3)],'pool')
    zb=6*F+.7   # 屋頂酒吧
    b.box(10,1,zb,14,6,.2,'wood'); b.box(10,3.2,zb,14,1.6,2.8,'warm')
    for i in range(6): b.box(3.4+i*2.64,-1.7,zb,.22,.22,3.1,'dark'); b.box(3.4+i*2.64,-.4,zb+2.4,.2,.2,.28,'lamp')
    b.box(10,-1.7,zb+3,14.4,.25,.25,'dark')
    for i in range(30): b.box(3+i*.485,.8,zb+3.25,.12,6.2,.18,'wood')
    b.box(19,3,zb,4,5,3.4,'stone')
    # 迎賓大廳
    b.box(8,-10.6,3.6,17,6,.4,'dark'); 
    for i in range(7): b.box(.4+i*2.55,-13.2,0,.35,.35,3.6,'wood')
    b.box(8,-8.2,.3,15,.2,3,'warm')
    o=b.obj('hotel'); o.location=(9,56,1); o.scale=(.86,)*3
    for x in(-6,2,10,18,26,32): KEEP.append((x,55,13))
hotel()

# ---------- 竹編魚簍廊 ----------
def trap():
    b=B(); N=26; R=lambda t:2.0+1.5*math.sin(math.pi*min(1,t*1.05))**.8+.9*max(0,t-.8)*3
    pos=lambda t,a:Vector((-9+18*t, 1.6*math.sin(t*2.4), 0))+Vector((0,math.cos(a)*R(t),math.sin(a)*R(t)*1.18))
    for i in range(N+1): b.tube([pos(i/N,math.pi*k/14) for k in range(15)],.075 if i%5 else .13,'bamboo',5)
    for k in range(17):
        for s in(1,-1): b.tube([pos(i/30,min(math.pi,max(0,math.pi*(k/16+s*(i/30-.5)*.55)))) for i in range(31)],.05,'bamboo',4)
    for i in range(1,6): p=pos(i/6,math.pi/2); b.box(p.x,p.y,.1,.3,.3,.3,'lamp')
    b.box(0,.8,-.1,19,3.2,.2,'deck'); o=b.obj('trap'); o.location=(10,-3,1.1); o.rotation_euler[2]=-.12; o.scale=(1,1,1.1)
    for x in(2,7,12,17): KEEP.append((x,-3,5))
trap()

# ---------- 木拱橋 ----------
def bridge():
    b=B(); n=30; z=lambda t:1.0+2.5*math.sin(math.pi*t); X=lambda t:-10+20*t
    for i in range(n):
        t=i/n; u=(i+1)/n; b.add([(X(t),-1.5,z(t)),(X(u)-.05,-1.5,z(u)),(X(u)-.05,1.5,z(u)),(X(t),1.5,z(t))],[(0,1,2,3)],'wood')
    for y in(-1.55,1.55):
        for i in range(n):
            t=i/n;u=(i+1)/n; b.add([(X(t),y,z(t)-.55),(X(u),y,z(u)-.55),(X(u),y,z(u)+.1),(X(t),y,z(t)+.1)],[(0,1,2,3),(3,2,1,0)],'wood')
        b.tube([(X(i/n),y,z(i/n)+1.05) for i in range(n+1)],.08,'dark'); b.tube([(X(i/n),y,z(i/n)+.6) for i in range(n+1)],.045,'dark',4)
        for i in range(0,n+1,3): b.box(X(i/n),y,z(i/n),.13,.13,1.1,'dark')
        for i in(3,15,27): b.box(X(i/n),y,z(i/n)+1.1,.2,.2,.28,'lamp')
    o=b.obj('bridge'); o.location=(-18,-8,0); o.rotation_euler[2]=.06
bridge(); KEEP+=[(-7,-8,4),(-29,-8,4)]

# ---------- 步道、燈、石、植栽 ----------
def walk(P,w):
    v=[];f=[];P=[Vector(p).to_3d() for p in P]; Q=[]
    for i in range(len(P)-1):
        for j in range(8): Q.append(P[i].lerp(P[i+1],j/8))
    for i,p in enumerate(Q):
        d=(Q[min(i+1,len(Q)-1)]-Q[max(i-1,0)]).normalized(); n=Vector((-d.y,d.x,0))*w; v+=[(*(p-n)[:2],1.16),(*(p+n)[:2],1.16)]
    for i in range(len(Q)-1): f.append((2*i,2*i+1,2*i+3,2*i+2))
    mesh('walk',v,f,M['path']); KEEP.extend((q.x,q.y,w+.7) for q in Q[::3])
walk([(-8,-8),(-2,-10),(6,-11.5),(16,-11),(24,-10),(25,0),(30,14)],1.1); walk([(-2,-10),(-4,2),(0,18),(8,34),(9,42)],1.8); walk([(-29,-8),(-30,-12),(-44,-13),(-62,-11)],1)
bb=B()
for x,y in [(-3,-12.6),(4,-13.6),(12,-13.4),(20,-13),(28,-12.2),(-6,3),(-2,10),(6,17),(-31,-13.6),(-44,-14.2),(-56,-13),(36,-12.5),(50,-13),(64,-13)]:
    bb.box(x,y,1,.12,.12,1.5,'dark'); bb.box(x,y,2.5,.3,.3,.4,'lamp')
bb.obj('lamps')
for P,dn in((I[0],1),(I[1],1),(I[5],1),(I[6],1)):
    for i,p in enumerate(P):
        q=P[(i+1)%len(P)]; L=(q-p).length
        if p.y>25: continue
        for j in range(int(L*2.6)):
            a=p.lerp(q,random.random()); o=inst(random.choice(RK),a.x+random.gauss(0,.35),a.y+random.gauss(0,.35),random.uniform(0,.45),random.uniform(.5,1.35)); o.rotation_euler=(random.random()*6,random.random()*6,random.random()*6)
for P in I[:2]:
    scatter(GR,P,1500,1.0,.8,1.6,lambda x,y:y<20); scatter(SH,P,85,.95,.8,1.7,lambda x,y:y<34)
scatter(TR,I[0],38,.9,.7,1.05,lambda x,y:y>4 and not(-4<x<20 and y<42)); scatter(TR,I[1],24,.9,.7,1.1,lambda x,y:y>4)
for x,y,s in [(-3,-1,1.05),(0,6,.95),(23.5,-6,1.1),(27,10,1.15),(-31,2,1.05),(-47,-7,1.1),(52,-7,1.05),(19,14,1),(-1,24,1),(15,30,1.1),(-9,38,1.1),(27,34,1.1),(-24,30,1),(-29,20,1.1),(66,-8,1.1),(-8,18,1.05)]: inst(PA,x,y,.9,s)
for x,y in [(-28.5,-11),(-43,-9),(42,-9),(27,-8.5),(-5,-4)]: inst(TR[0],x,y,.9,.62)
scatter(MG,I[2],330,.4,.7,1.8); scatter([PA],I[2],26,.4,1,1.5); scatter(MG,I[3],130,.3,.8,1.3); scatter(MG,I[4],130,.3,.8,1.3)
KEEP.clear()
for P in I[5:]: scatter(RE,P,150,1,.8,1.35); scatter(GR,P,260,1.1,1,2); scatter(SH,P,8,1,1,1.6)
sk=B()  # 蚵架
for r in range(5):
    y=175+r*14
    for k in range(34):
        x=-120+k*7+r*3; sk.box(x,y,-.5,.2,.2,1.9,'dark')
    sk.box(-4,y,1.2,240,.25,.2,'dark')
sk.obj('oyster')

# ---------- 黑面琵鷺 ----------
def spoon(b,x,y,z,s=1,d=1):
    P=lambda *q:[(x+d*a*s,y+c*s,z+e*s) for a,c,e in q]
    b.tube(P((-.42,0,.78),(-.2,0,.86),(.05,0,.9),(.3,0,.95),(.42,0,1.05)),lambda t:s*(.03+.2*math.sin(math.pi*min(1,t*.85+.08))),'bird',10)
    b.tube(P((.34,0,1.0),(.5,0,1.15),(.46,0,1.35),(.52,0,1.5)),.055*s,'bird',8); b.tube(P((.44,0,1.48),(.53,0,1.54),(.62,0,1.5)),lambda t:s*(.05+.05*math.sin(math.pi*t)),'bird',8)
    b.tube(P((.6,0,1.5),(.7,0,1.36),(.78,0,1.2),(.82,0,1.1)),lambda t:s*(.04 if t<.7 else .065),'black',6)
    for a in(-.05,.08): b.tube(P((a,.05,.8),(a-.04,.05,.4),(a+.02,.05,-.3)),.018*s,'black',5)
sp=B()
for x,y,s,d in((-3.5,-20.2,1.5,1),(-1.6,-21.2,1.4,-1),(.8,-20.4,1.5,1),(22,-20.5,1.5,-1)): spoon(sp,x,y,.05,s,d)
sp.obj('spoon')
def flybird(k):
    b=B(); a=math.sin(k/12*2*math.pi); a2=math.sin(k/12*2*math.pi-.9)
    b.tube([(-.5,0,0),(-.25,0,.02),(.1,0,.02),(.4,0,.03),(.8,0,.06)],lambda t:.025+.13*math.sin(math.pi*min(1,t*.95+.05))**1.3,'bird',8); b.tube([(.78,0,.06),(.95,0,.04),(1.15,0,.01)],.035,'black',6); b.tube([(-.45,0,0),(-.85,0,-.03)],.022,'black',5)
    for s in(-1,1):
        q=[]
        for t in(0,.25,.5,.75,1):
            sp_=1.35*t; h=.62*a*t+.35*a2*t*t+.02; q.append((Vector((.26-.05*t-.22*t*t,s*sp_*math.cos(.4*a*t),h)),Vector((-.2-.2*t+.02*(t==1),s*sp_*math.cos(.4*a*t),h-.03))))
        for (f1,b1),(f2,b2) in zip(q,q[1:]): b.add([f1,f2,b2,b1],[(0,1,2,3)],'bird')
        b.add([q[4][0],q[4][0]+Vector((-.12,s*.1,0)),q[4][1]],[(0,1,2)],'black')
    return b.obj('fly')
# ---------- 遊船 ----------
BL=[]
def boat():
    b=B(); S=[]; n=16; hw=lambda t:1.25*(1-max(0,(t-.55)/.45)**2.3)*(1-.12*max(0,(.2-t)/.2))
    for i in range(n+1):
        t=i/n; x=-4.2+8.4*t+.0; w=hw(t); sh=.95+.45*max(0,t-.5)**1.6*2; S.append([(x,-w,sh),(x-.1*t,-w*.82,.25),(x-.5*t,-w*.35,-.3),(x-.5*t,w*.35,-.3),(x-.1*t,w*.82,.25),(x,w,sh)])
    v=[p for r in S for p in r]; b.add(v,[(i*6+j,(i+1)*6+j,(i+1)*6+j+1,i*6+j+1) for i in range(n) for j in range(5)]+[(5,4,3,2,1,0)],'hull')
    for s in(0,5): b.tube([S[i][s] for i in range(n+1)],.075,'deck',6)
    b.add([(S[i][0][0],S[i][0][1]*.95,.55 if i<11 else S[i][0][2]-.06) for i in range(n+1)]+[(S[i][5][0],S[i][5][1]*.95,.55 if i<11 else S[i][5][2]-.06) for i in range(n+1)],[(i,i+1,n+2+i,n+1+i) for i in range(n)],'deck')
    for x in(-3,-1.7,-.4,.9): b.box(x,0,.55,.55,1.9,.42,'seat'); b.box(x-.27,0,.95,.1,1.9,.55,'seat')
    for x in(-3.6,-1.3,1.4):
        for s in(-1,1): b.box(x,s*1.08,.9,.1,.1,1.75,'bamboo')
    for i in range(1500):  # 茅草頂
        x=random.uniform(-4.1,1.9); s=random.choice((-1,1)); t=random.random(); y=s*t*1.45; z=3.05-.42*t*t+random.uniform(-.03,.06); L=random.uniform(.35,.6); a=random.gauss(0,.16)
        b.add([(x-.035,y,z),(x+.035,y,z),(x+a+random.gauss(0,.05),y+s*L*.8,z-L*(.25+.6*t))],[(0,1,2)],'thatch')
    b.add([(-4,-1.4,2.65),(1.8,-1.4,2.65),(1.8,0,3.02),(-4,0,3.02),(1.8,1.4,2.65),(-4,1.4,2.65)],[(0,1,2,3),(3,2,4,5)],'thatch')
    for x in(-2.6,.6): b.box(x,0,2.3,.2,.2,.3,'lamp')
    for x in(-2.6,-.4,1.6):
        L=bpy.data.lights.new('bl','POINT'); L.color=(1,.62,.3); L.shadow_soft_size=.15; BL.append(L)
    o=b.obj('boat',False); P=[o]
    for x,y,m in((-2.95,-.45,'red'),(-1.65,.4,'teal'),(-1.65,-.5,'white'),(.95,-.4,'red'),(2.1,0,'dark')):
        for r,zz,mm,sz in((.27,1.32,m,1.3),(.16,1.86,'skin',1.1),(.17,1.92,'black',.9)):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=14,ring_count=8,radius=r); q=bpy.context.object; q.location=(x-(.04 if mm=='black' else 0),y,zz); q.scale[2]=sz; q.data.materials.append(M[mm]); q.data.shade_smooth(); P.append(q)
    return P
# ---------- 天光 ----------
def lerp3(K,x):
    for (a,A),(b,Bc) in zip(K,K[1:]):
        if x<=b: t=max(0,(x-a)/(b-a)); return [p+(q-p)*t for p,q in zip(A,Bc)]
    return K[-1][1]
hx=lambda *h:[c for k in h for c in lin(k)[:3]]
# x：太陽比例，日落後以 1+分鐘/100 計；[天頂, 中層, 地平, 雲]
SKY=[(0,hx('5f8fc0','a9c4d8','ffd3a4','ffe3cc')),(.12,hx('3f86c8','9cc9e4','e8ecdf','ffffff')),(.5,hx('2f7ac4','86bfe4','d5e8ec','ffffff')),(.8,hx('3a7dbd','9cc3d9','f2e0bd','fff4e0')),
 (.93,hx('3f78b8','c3a9a0','ffc27a','ffd9ae')),(.99,hx('3a62a6','c98488','ff9148','ffa070')),(1.08,hx('1f3468','99567a','f2683f','e0587a')),(1.2,hx('121f49','4b3d70','c45a4c','6d4570')),(1.35,hx('0a1330','1f2850','5a4763','2a2c4c')),(1.6,hx('050a1c','0e1735','23304f','141c36'))]
def world():
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; n=w.node_tree.nodes; l=w.node_tree.links; bg=n['Background']
    t=n.new('ShaderNodeTexCoord'); s=n.new('ShaderNodeSeparateXYZ'); l.new(t.outputs['Generated'],s.inputs[0])
    r=n.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=0; e[1].position=.42; e.new(.11); l.new(s.outputs['Z'],r.inputs[0])
    # 雲：把方向投到平面
    mx=n.new('ShaderNodeMath'); mx.operation='MAXIMUM'; mx.inputs[1].default_value=.015; l.new(s.outputs['Z'],mx.inputs[0]); ad=n.new('ShaderNodeMath'); ad.inputs[1].default_value=.12; l.new(mx.outputs[0],ad.inputs[0])
    dv=n.new('ShaderNodeVectorMath'); dv.operation='DIVIDE'; l.new(t.outputs['Generated'],dv.inputs[0]); cb=n.new('ShaderNodeCombineXYZ'); [l.new(ad.outputs[0],cb.inputs[i]) for i in range(3)]; l.new(cb.outputs[0],dv.inputs[1])
    mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.55,1.1,0); mp.inputs['Location'].default_value=(3.3,.8,0); l.new(dv.outputs[0],mp.inputs[0]); no=n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=1.1; no.inputs['Detail'].default_value=9; no.inputs['Roughness'].default_value=.58; no.inputs['Distortion'].default_value=.4; l.new(mp.outputs[0],no.inputs[0])
    mr=n.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'; mr.inputs[1].default_value=.5; mr.inputs[2].default_value=.74; mr.inputs[4].default_value=.8; l.new(no.outputs[0],mr.inputs[0])
    mc=n.new('ShaderNodeMix'); mc.data_type='RGBA'; l.new(mr.outputs[0],mc.inputs[0]); l.new(r.outputs[0],mc.inputs[6])
    # 太陽光暈
    d=n.new('ShaderNodeVectorMath'); d.operation='DOT_PRODUCT'; l.new(t.outputs['Generated'],d.inputs[0]); cl=n.new('ShaderNodeMath'); cl.operation='MAXIMUM'; cl.inputs[1].default_value=0; l.new(d.outputs['Value'],cl.inputs[0])
    out=mc.outputs[2]; G=[]
    for pw in(14,160,9000):
        q=n.new('ShaderNodeMath'); q.operation='POWER'; q.inputs[1].default_value=pw; l.new(cl.outputs[0],q.inputs[0]); v=n.new('ShaderNodeVectorMath'); v.operation='SCALE'; l.new(q.outputs[0],v.inputs['Scale']); a=n.new('ShaderNodeVectorMath'); l.new(out,a.inputs[0]); l.new(v.outputs[0],a.inputs[1]); out=a.outputs[0]; G.append(v.inputs[0])
    l.new(out,bg.inputs[0]); return bg,r,mc,d,G
WN=world()
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); col.objects.link(sun)
DISC=1  # 互動背景不畫太陽圓盤，由網頁即時繪製
def phase(i):
    f,mi=PH[i] if isinstance(i,int) else i; x=f+mi/100; bg,r,mc,d,G=WN; c=lerp3(SKY,x); e=r.color_ramp.elements
    e[0].color=(*c[6:9],1); e[1].color=(*c[3:6],1); e[2].color=(*c[0:3],1); mc.inputs[7].default_value=(*c[9:12],1)
    a=math.pi*f; el=.86*math.sin(a)+.035*(f<1)-mi*.0028; v=Vector((-(.25+.62*math.sin(a)),-math.cos(math.pi*f**1.7),el)).normalized(); d.inputs[1].default_value=v
    day=max(0,1-mi/9.0); low=max(0,1-math.sin(a)*2.2)
    sun.rotation_euler=v.to_track_quat('Z','Y').to_euler(); sun.data.angle=.012+.02*low; sun.data.color=lerp3([(0,(1,.93,.82)),(.6,(1,.78,.5)),(1,(1,.5,.22))],low); sun.data.energy=(4.3-2.2*low)*(1 if mi==0 else 0)
    g=lerp3([(0,(1,.95,.85)),(1,(1,.55,.25))],low); tw=max(0,1-mi/42)
    for s,k in zip(G,(.12+.35*low,(.35+.6*low)*DISC,30*DISC if mi==0 else 0)): s.default_value=[q*k*tw for q in g]
    bg.inputs[1].default_value=1.0 if x<1.2 else 1.15
    on=0 if x<.92 else min(1,(x-.92)/.16)
    for b,k in EMIT: b.default_value=k*on
    sc.view_settings.exposure=lerp3([(0,(.45,)),(.5,(.3,)),(.9,(.4,)),(1,(.45,)),(1.2,(1.05,)),(1.6,(1.7,))],x)[0]
# ---------- 鏡頭與輸出 ----------
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); col.objects.link(cam); sc.camera=cam
cam.location=(0,-80,11.5); cam.data.lens=36; cam.data.sensor_width=36; cam.data.clip_end=4000
cam.rotation_euler=(Vector((0,30,6.2))-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.shift_y=.0
r=sc.render; r.engine='CYCLES'; r.resolution_x=int(W*SCALE); r.resolution_y=int(H*SCALE); r.use_persistent_data=True
cy=sc.cycles; cy.samples=SPP; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.max_bounces=5; cy.diffuse_bounces=2; cy.glossy_bounces=3; cy.transmission_bounces=2; cy.sample_clamp_indirect=4; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.03; cy.caustics_reflective=False; cy.caustics_refractive=False
sc.view_settings.view_transform='AgX'; 
try: sc.view_settings.look='AgX - Punchy'
except Exception as e: print(e)
r.image_settings.file_format='PNG'
def go(name): r.filepath=f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True); print('DONE',name,flush=True)
kind,_,arg=JOB.partition(':'); ids=[int(a) for a in arg.split(',')] if arg else []
if kind=='bg':
    DISC=0
    for i in ids: phase(i); go(f'bg{i:02d}')
elif kind in('boat','bird'):
    keep=[]
    for o in list(col.objects):
        if o not in(cam,sun): bpy.data.objects.remove(o)
    r.film_transparent=True; r.image_settings.color_mode='RGBA'
    if kind=='boat':
        for o in boat():
            if o.name not in col.objects: col.objects.link(o)
            o.location.y-=27
        for L,x in zip(BL,(-2.6,-.4,1.6)): o=bpy.data.objects.new('bl',L); o.location=(x,-28.1,2.2); col.objects.link(o)
        r.use_border=False; cam.data.lens=36*4; tgt=Vector((0,-27,1.35)); cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler(); r.resolution_x=int(800*SCALE); r.resolution_y=int(360*SCALE)
        for i in ids:
            phase(i); on=max(0,min(1,(PH[i][0]+PH[i][1]/100-.92)/.16))
            for L in BL: L.energy=60*on
            go(f'boat{i:02d}')
    else:
        cam.location=(1.2,-9,-2.2); cam.data.lens=95; cam.rotation_euler=(Vector((.1,0,.05))-cam.location).to_track_quat('-Z','Y').to_euler(); r.resolution_x,r.resolution_y=200,140; phase(4)
        for k in range(12): o=flybird(k); go(f'bird{k:02d}'); bpy.data.objects.remove(o)
elif kind=='mask':  # R=水面 G=天空 B=深度(近=1)
    cy.samples=16; cy.use_denoising=False; sc.view_settings.view_transform='Raw'; sc.view_settings.look='None'; sc.view_settings.exposure=0
    def em(water):
        m=bpy.data.materials.new('k'); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; e=n.new('ShaderNodeEmission'); c=n.new('ShaderNodeCombineColor'); c.inputs[0].default_value=water; k=n.new('ShaderNodeCameraData'); q=n.new('ShaderNodeMath'); q.operation='DIVIDE'; q.inputs[0].default_value=18; l.new(k.outputs['View Distance'],q.inputs[1]); l.new(q.outputs[0],c.inputs[2]); l.new(c.outputs[0],e.inputs[0]); l.new(e.outputs[0],n['Material Output'].inputs[0]); return m
    a,b=em(0),em(1); sc.world.node_tree.nodes['Background'].inputs[1].default_value=1
    nt=sc.world.node_tree; nt.links.clear(); bg=nt.nodes['Background']; bg.inputs[0].default_value=(0,1,0,1); nt.links.new(bg.outputs[0],nt.nodes['World Output'].inputs[0])
    for me in bpy.data.meshes:
        k=len(me.materials); me.materials.clear(); me.materials.append(b if me==WATER.data else a); me.polygons.foreach_set('material_index',[0]*len(me.polygons)); me.update()
    go('mask')
elif kind=='fly':
    import os
    r.resolution_x,r.resolution_y=int(1120*SCALE),int(504*SCALE); phase((.9765,0)); cy.samples=min(SPP,12)
    KC=[Vector(p) for p in((-66,-34,33),(-46,-58,25),(-20,-76,16),(0,-80,11.5))]; KT=[Vector(p) for p in((5,48,13),(4,42,9),(1,33,6.5),(0,30,6.2))]
    bz=lambda K,t:(1-t)**3*K[0]+3*(1-t)**2*t*K[1]+3*(1-t)*t*t*K[2]+t**3*K[3]
    for k in range(ids[0],ids[1]):
        if os.path.exists(f'{OUT}/fly{k:03d}.png'): continue
        t=k/119; t=1-(1-t)**2.2*(1+.25*t) ; cam.location=bz(KC,t); cam.rotation_euler=(bz(KT,t)-cam.location).to_track_quat('-Z','Y').to_euler(); go(f'fly{k:03d}')
