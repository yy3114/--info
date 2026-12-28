"""台江藏寶圖（示意，非實際比例）。沿用 scene.py 的材質與度假村模型。
用法: python map.py <outdir> <map|bare|mask|pop|chest|relic|gacha> [scale] [samples]"""
import sys, os, math, random
import json
OUT,MJ=sys.argv[1:3]; A=sys.argv[3:]
HERE=os.path.dirname(os.path.abspath(__file__)); sys.argv=[sys.argv[0],OUT,'none']+(A or [])
exec(compile(open(HERE+'/scene.py').read(),'scene.py','exec'))
ONLY=os.environ.get('ONLY','').split(',') if os.environ.get('ONLY') else None  # 例：ONLY=egg 只重算蛋
JOB=MJ; random.seed(5); MW,MH=160,200; TILT=math.radians(55)
def at(u,v): return ((u-.5)*MW,(.5-v)*MH/math.sin(TILT))
def clear():
    for o in list(col.objects):
        if o not in(cam,sun): bpy.data.objects.remove(o)
def sky(top,hor,s=1):
    phase((.36,0)); bg=WN[0]; nt=sc.world.node_tree
    for l in list(bg.inputs[0].links): nt.links.remove(l)
    bg.inputs[0].default_value=lin(top); bg.inputs[1].default_value=s
M.update(salt=mat('salt','ffffff',.8,.04,2,.4),brick=mat('brick','b4553a',.85,.2,3,.3),roofo=tiles('roofo','d9822b'),redp=mat('redp','b3271e',.5),gold=mat('gold','e8b23a',.25,metal=1),sandb=mat('sandb','ecd9a8',.95,.08,1,.3),
 brine=mat('brine','8fc6c4',.05,spec=.8),cloth1=mat('cloth1','d8432e',.8),cloth2=mat('cloth2','f0b93a',.8),cloth3=mat('cloth3','2f8f8a',.8),sail=mat('sail','f4e7c8',.9,.1,1),oak=mat('oak','6b3f22',.55,.3,4,.4),iron=mat('iron','4a4238',.35,metal=1),
 glassy=mat('glassy','bfe6e2',.05,spec=.8),shell=mat('shell','cfc7bd',.7,.3,5,.8),pinkc=mat('pinkc','f29bb0',.8),bluec=mat('bluec','3f7fc4',.8),green=mat('green','4f8f3a',.6,.15,5))
def cone(b,x,y,z,r,h,m,n=14,top=0,jit=0):
    v=[];k=6
    for i in range(k+1):
        t=i/k
        for j in range(n):
            a=j/n*6.283; q=(r+(top-r)*t**.85)*(1+jit*(random.random()-.5)*(1-t)); v.append((x+q*math.cos(a),y+q*math.sin(a),z+h*t))
    b.add(v,[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(k) for j in range(n)]+[tuple(k*n+j for j in range(n))],m)
def gable(b,x,y,z,w,d,h,m,ov=.5):
    a=w/2+ov;c=d/2+ov
    b.add([(x-a,y-c,z),(x+a,y-c,z),(x+a,y,z+h),(x-a,y,z+h),(x-a,y+c,z),(x+a,y+c,z)],[(0,1,2,3),(3,2,5,4),(0,3,4),(1,5,2)],m,[[(0,0),(2*a,0),(2*a,c),(0,c)],[(0,c),(2*a,c),(2*a,0),(0,0)],[(0,0)]*3,[(0,0)]*3])
def put(b,name,u,v,r=0,s=1,z=1):
    o=b.obj(name); o.location=(*at(u,v),z); o.rotation_euler[2]=r; o.scale=(s,)*3; return o

if JOB in('map','mask','pop','bare'):
    # 度假村縮小放到地圖中央
    bpy.data.objects.remove(WATER); S=.46; cx,cy=at(.42,.565)
    T=Matrix.Translation((cx,cy,.25))@Matrix.Scale(S,4)@Matrix.Translation((0,-30,0)); bpy.context.view_layer.update()
    for o in list(col.objects):
        if o in(cam,sun): continue
        if o.location.y>76 or o.location.y<-22 or abs(o.location.x)>80 or o.name.startswith(('oyster',)): bpy.data.objects.remove(o); continue
        if o.name.startswith('island') and min(v.co.y for v in o.data.vertices)>70 or o.name.startswith('island') and max(v.co.y for v in o.data.vertices)<-30: bpy.data.objects.remove(o); continue
        o.matrix_world=T@o.matrix_world
        if o.name.startswith('trap'): o.scale*=1.55
    KEEP.clear()
    m=bpy.data.materials.new('sea'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=lin('3f9aa0'); b.inputs['Roughness'].default_value=.25
    z=m.node_tree.nodes.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=90; z.inputs['Detail'].default_value=3; q=m.node_tree.nodes.new('ShaderNodeBump'); q.inputs['Strength'].default_value=.35; q.inputs['Distance'].default_value=.4
    m.node_tree.links.new(z.outputs[0],q.inputs['Height']); m.node_tree.links.new(q.outputs[0],b.inputs['Normal'])
    WATER=mesh('sea',[(-300,-400,0),(400,-400,0),(400,400,0),(-300,400,0)],[(0,1,2,3)],m)
    L=lambda *P:island([at(*p) for p in P],1.0)
    N1=L((.15,.07),(.3,.025),(.46,.05),(.5,.15),(.51,.3),(.46,.375),(.3,.37),(.13,.375),(.11,.28),(.19,.18))
    E1=L((.6,-.12),(.62,-.34),(1.2,-.4),(1.75,-.36),(1.75,.54),(1.3,.53),(.93,.555),(.74,.52),(.64,.43),(.575,.3),(.56,.15))
    S1=L((.73,.6),(.92,.62),(1.3,.6),(1.75,.61),(1.75,1.45),(1,1.5),(.47,1.45),(.5,1.2),(.44,.92),(.48,.77),(.62,.7))
    Y1=L((.1,.86),(.17,.785),(.3,.775),(.38,.83),(.37,.93),(.27,.985),(.24,.93),(.24,.875),(.17,.89),(.13,.93))
    N2=L((.1,-.2),(.3,-.3),(.5,-.24),(.54,-.12),(.47,-.03),(.3,-.055),(.13,-.02),(.07,-.1))
    W1=L((.02,.06),(.05,.035),(.07,.1),(.065,.17),(.035,.2),(.025,.13))
    def hold(u,v,r): KEEP.append((*at(u,v),r))
    def road(P,w=.7): walk([at(*p) for p in P],w)
    # 1 七股鹽山
    b=B(); cone(b,0,0,-.5,11,13,'salt',22,.8,.22); cone(b,9,-4,-.5,7,7.5,'salt',18,.5,.25); cone(b,-9,-3,-.5,6,5,'salt',16,.5,.25)
    for i in range(9): b.box(-2+i*.9,-10+i*1.05,-.1+i*1.15,1.4,.7,.3,'wood')
    put(b,'saltmt',.31,.125); hold(.31,.12,17)
    # 2 安順鹽場
    b=B()
    for i in range(6):
        for j in range(4):
            b.box(i*4.4-11,j*4.4-6.6,-.05,4,4,.25,'brine'); 
            for q in(0,1): b.box(i*4.4-11+2.2*(q*2-1),j*4.4-6.6,-.05,.35,4.6,.5,'brick'); b.box(i*4.4-11,j*4.4-6.6+2.2*(q*2-1),-.05,4.6,.35,.5,'brick')
            if (i+j)%2: cone(b,i*4.4-11,j*4.4-6.6,.1,1.25,1.7,'salt',10,.05,.2)
    b.box(15.5,3,0,5,4,2.8,'oak'); gable(b,15.5,3,2.8,5,4,2,'slate'); put(b,'pans',.29,.295,.06); hold(.29,.295,15); hold(.4,.28,6)
    # 3 府城天險：鎮門宮與帆船
    b=B(); b.box(0,0,0,6,4,.6,'stone'); b.box(0,0,.6,5,3.2,2.6,'redp'); gable(b,0,0,3.2,5,3.2,1.6,'roofo'); 
    for x in(-1.6,0,1.6): b.box(x,-1.65,.6,.9,.12,2,'dark')
    put(b,'gate',.155,.32,.1); hold(.155,.32,6)
    b=B(); hullp=[(-7,0),(-5,2),(2,2.1),(6,1),(8.5,0),(6,-1),(2,-2.1),(-5,-2)]; n=8
    b.add([(x*.8,y*.6,-.4) for x,y in hullp]+[(x,y,2.2+(.05*x*x*.6 if x<0 else .03*x*x)) for x,y in hullp],[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+[tuple(range(n,2*n))],'oak')
    for x,h,w in((-3,11,4.6),(2.4,13,5.4)):
        b.box(x,0,2,.35,.35,h,'dark'); 
        b.add([(x-w*.5,-.3,4),(x+w*.5,-.3,4),(x+w*.62,-.3,h-1),(x-w*.35,-.3,h+.3)],[(0,1,2,3)],'sail')
        for k in range(5): b.box(x+.3,-.42,4.6+k*(h-5)/5,w*1.05,.14,.14,'oak')
    b.box(2.4,0,15,2,.06,1,'cloth1'); put(b,'junk',.075,.4,.35,1.1,0)
    # 4 遊客中心高腳屋
    b=B()
    for x in range(-2,3):
        for y in(-2.5,0,2.5): b.box(x*3.4,y,-1.2,.35,.35,4,'dark')
    b.box(0,0,2.8,17,8,.4,'wood')
    for x,w in((-5,5.4),(1.2,5),(6.4,3.6)): b.box(x,0,3.2,w,5.4,3,'trim'); b.box(x,-2.75,3.8,w-1,.1,1.7,'glassb'); gable(b,x,0,6.2,w,5.4,2.1,'slate')
    put(b,'stilts',.72,.1); hold(.72,.1,12); b=B()
    # 5 聖母廟
    def temple():
        b=B(); b.box(0,0,0,26,15,1,'stone'); b.box(0,-9,0,8,4,.6,'stone')
        def hall(x,y,w,d,h,z=1,two=True):
            b.box(x,y,z,w,d,h,'redp'); k=int(w/2)
            for i in range(k+1): b.box(x-w/2+i*w/k,y-d/2-.5,z,.32,.32,h,'gold')
            b.box(x,y-d/2-.06,z+.2,w*.5,.1,h*.75,'dark')
            def roof(zz,ww,dd,hh):
                gable(b,x,y,zz,ww,dd,hh,'roofo',1.3); b.box(x,y,zz+hh-.05,ww+2.2,.4,.45,'gold')
                for s in(-1,1): b.tube([(x+s*(ww/2+.6),y,zz+hh+.2),(x+s*(ww/2+1.5),y,zz+hh+.7),(x+s*(ww/2+2),y,zz+hh+1.6)],.16,'gold',5)
            roof(z+h,w,d,2.2)
            if two: b.box(x,y,z+h+1.4,w*.66,d*.6,2.2,'redp'); roof(z+h+3.6,w*.66,d*.6,2)
        hall(0,2,13,7,4.2); hall(-10,-1,5,5,3,1,False); hall(10,-1,5,5,3,1,False)
        for x in(-3,3): b.box(x,-7.5,1,.9,.9,1.3,'gold')
        return b
    put(temple(),'temple',.77,.265); hold(.77,.265,19)
    # 6 四草綠色隧道
    canal=[(.655,.47),(.71,.472),(.8,.455),(.9,.44),(1.05,.45),(1.3,.47),(1.65,.46)]; P=[Vector((*at(*p),1.12)) for p in canal]; v=[];Q=[P[i].lerp(P[i+1],j/6) for i in range(6) for j in range(6)]
    for i,p in enumerate(Q): d=(Q[min(i+1,35)]-Q[max(i-1,0)]).normalized(); n=Vector((-d.y,d.x,0))*2.6; v+=[tuple(p-n),tuple(p+n)]; KEEP.append((p.x,p.y,3))
    mesh('canal',v,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(35)],m)
    for i,p in enumerate(Q[3:]):
        d=(Q[min(i+4,35)]-Q[i+2]).normalized(); n=Vector((-d.y,d.x,0))
        if abs(p.x-at(.8,.45)[0])<9: continue
        for s in(-1,1): inst(random.choice(MG),*(p+n*s*3.6)[:2],.8,random.uniform(1.15,1.5)); inst(random.choice(MG),*(p+n*s*6)[:2],.8,random.uniform(1,1.3))
    b=B(); b.box(0,0,1.1,7,2.4,.35,'bamboo')
    for x in range(-3,4): b.box(x,0,1.45,.12,2.3,.08,'oak')
    for x,c in((-2,'cloth1'),(-.6,'cloth2'),(.9,'cloth3'),(2.3,'cloth1')): cone(b,x,.1,1.5,.55,1.1,c,8,.2); cone(b,x,.1,2.75,.75,.45,'thatch',10,.02)
    put(b,'raft',.8,.457,.12,1.5,0)
    # 7 花園夜市
    b=B(); CL=['cloth1','cloth2','cloth3','trim','pinkc','bluec']
    for i in range(5):
        for j in range(3):
            x,y=i*5-10,j*5.6-5; b.box(x,y,0,3.6,2.6,1.3,'wood')
            for sx in(-1,1):
                for sy in(-1,1): b.box(x+sx*1.7,y+sy*1.2,0,.12,.12,3,'dark')
            for k in range(6): b.add([(x-2.1+k*.7,y-1.9,2.7),(x-1.4+k*.7,y-1.9,2.7),(x-1.4+k*.7,y+1.6,3.6),(x-2.1+k*.7,y+1.6,3.6)],[(0,1,2,3)],CL[(i+j*2)%6] if k%2 else 'trim')
            h=random.uniform(7,10); b.box(x+1.8,y+1.4,0,.13,.13,h,'dark'); b.box(x+2.6,y+1.4,h-3.6,1.5,.08,3.4,CL[(i*2+j)%6]); b.box(x,y-1.7,2.1,.4,.4,.5,'lamp')
    put(b,'market',.85,.7,-.05); hold(.85,.7,18)
    # 8 安平古堡
    b=B(); b.box(0,0,0,24,17,2.4,'brick'); b.box(0,1.5,2.4,17,12,2.2,'brick'); b.box(0,0,2.4,24.4,.3,.3,'stone')
    for k in range(9): b.box(-11.6+k*2.9,-8.3,2.4,1.3,.5,.8,'brick')
    for k in range(7): b.box(0,-9-k*.55,0,5,.6,2.4-k*.34,'stone')
    b.box(-3,2,4.6,9,6,3,'trim'); gable(b,-3,2,7.6,9,6,2.4,'roofo'); 
    for k in range(4): b.box(-6.3+k*2.2,-1.05,5.3,1,.1,1.5,'dark')
    b.box(6,3,4.6,3,3,9,'trim'); b.box(6,3,13.6,3.8,3.8,.4,'brick'); b.box(6,3,14,2.2,2.2,2,'trim'); cone(b,6,3,16,2,3.4,'cloth1',4,.05)
    put(b,'fort',.62,.85,.08); hold(.62,.85,20)
    # 9 漁光島沙灘
    pts=[at(*p) for p in((.245,.93),(.24,.875),(.17,.89),(.13,.935),(.16,.865),(.23,.845),(.275,.88),(.285,.95))]; mesh('beach',[(x,y,1.2) for x,y in pts],[tuple(range(8))],M['sandb']); hold(.2,.87,9); hold(.26,.9,5)
    b=B()
    for x,y,c in((-5,0,'cloth1'),(0,1.4,'cloth2'),(5.6,-1,'cloth3')): b.box(x,y,0,.14,.14,2.9,'trim'); cone(b,x,y,2.4,1.9,.9,c,10,.05); b.box(x+1.6,y-.8,0,1,2,.15,'trim')
    put(b,'umb',.215,.862)
    # 蚵架與漁船
    b=B()
    for r in range(4):
        for k in range(8): b.box(k*2.2-8,r*3-4,-.4,.22,.22,1.6,'dark')
        b.box(0,r*3-4,1.1,17.4,.3,.25,'bamboo')
    put(b,'rack',.085,.62,.2,1,0)
    for x,y in((.36,.72),(.4,.73),(.1,.7)):
        b=B(); b.tube([(-2.6,0,.5),(-1,0,.25),(1,0,.25),(3,0,.9)],lambda t:.75*math.sin(math.pi*(.15+.7*t)),'cloth3',8); b.box(-.6,0,.7,1.3,1,1.2,'trim'); put(b,'fb',x,y,random.uniform(-.5,.8),1,0)
    sp=B()
    for u,w,d in((.535,.42,1),(.53,.435,-1),(.555,.44,1),(.52,.4,1)): x,y=at(u,w); spoon(sp,x,y,.05,2.6,d)
    sp.obj('sp')
    # ---- 擴充地圖 ----
    def saltpan(nx,ny,sz,cone_=True):
        b=B()
        for i in range(nx):
            for j in range(ny):
                x,y=(i-(nx-1)/2)*sz,(j-(ny-1)/2)*sz; b.box(x,y,-.05,sz*.94,sz*.94,.25,'cloth3' if (i*3+j)%4==0 else 'brine'); b.box(x+sz/2,y,0,.3,sz,.45,'stone'); b.box(x,y+sz/2,0,sz,.3,.45,'stone')
                if cone_ and (i+j)%2==0: cone(b,x,y,.1,sz*.36,sz*.5,'salt',12,.05,.15)
        return b
    b=saltpan(5,3,5.4); b.box(17,2,0,.5,.5,4,'dark'); gable(b,17,2,3.6,4,4,2,'thatch'); put(b,'jingzai',.2,-.13,-.08); hold(.2,-.13,17); hold(.31,-.14,6)
    b=B(); b.box(0,0,0,17,11,.3,'brine'); b.box(0,0,.3,7,9.5,4.2,'trim'); gable(b,0,0,4.5,9.5,7,5,'bluec',.4)
    for k in range(4): b.box(-2.6+k*1.75,-4.8,.7,1.1,.12,3,'cloth3')
    b.box(0,-5.6,.3,3,2,4.5,'trim'); cone(b,0,-5.6,4.8,2,6,'bluec',4,.05); b.box(0,-5.6,10.5,.25,.25,2.6,'trim'); b.box(0,-5.6,11.7,1.4,.25,.25,'trim'); put(b,'church',.43,-.145,.05); hold(.43,-.145,12)
    b=B()   # 扇形鹽田
    for ri in range(5):
        for k in range(11):
            a0,a1=math.radians(8+k*14.9),math.radians(8+(k+1)*14.9-1.4); q0,q1=5+ri*4.2,8.8+ri*4.2; A=[(q*math.cos(a),q*math.sin(a),.12) for q,a in((q0,a0),(q1,a0),(q1,a1),(q0,a1))]
            b.add(A,[(0,1,2,3)],'salt' if (ri*5+k*3)%7==0 else 'cloth3' if (ri+k)%3==0 else 'brine')
    b.box(0,1,0,4,3,3,'trim'); gable(b,0,1,3,4,3,1.8,'roofo'); put(b,'fan',.79,-.075); 
    for x,y in((.79,-.12),(.72,-.11),(.86,-.11)): hold(x,y,14)
    b=B(); b.box(0,0,-.05,30,14,.2,'brine')   # 黑面琵鷺保護區
    for x in(-9,-3,3): b.box(x,-8,0,.4,.4,4,'dark')
    b.box(-3,-8,3.6,15,4,.4,'wood'); b.box(-3,-8,4,14,3.4,2.6,'bamboo'); gable(b,-3,-8,6.6,14,3.4,1.6,'thatch'); b.box(-3,-9.75,5,12,.1,.8,'dark')
    for k in range(9): spoon(b,random.uniform(-13,13),random.uniform(-4,5.5),.15,1.9,random.choice((-1,1)))
    put(b,'spoonbill',1.16,-.12); hold(1.16,-.12,19)
    b=B()   # 國聖港燈塔：黑白相間鋼架
    for k in range(6):
        z=k*2.6; w=2.7-k*.36
        for sx in(-1,1):
            for sy in(-1,1): b.box(sx*w/2,sy*w/2,z,.36,.36,2.7,'dark' if k%2 else 'trim')
        b.box(0,0,z+2.4,w+.4,w+.4,.3,'dark' if k%2 else 'trim'); b.box(0,0,z,w*.75,w*.75,2.6,'dark' if k%2 else 'trim')
    b.box(0,0,15.6,1.6,1.6,1.4,'glassb'); cone(b,0,0,17,1.3,1.2,'dark',10,.05); put(b,'light',.045,.125); hold(.045,.12,5)
    mesh('dune',[(x,y,1.15) for x,y in(at(*p) for p in((.025,.13),(.034,.07),(.05,.045),(.062,.1),(.058,.165),(.036,.19)))],[tuple(range(6))[::-1]],M['sandb'])
    b=B()   # 四草砲台
    for i in range(9): b.box(-14+i*3.5,0,0,3,2.4,3.2,'stone'); b.box(-14+i*3.5,0,3.2,1.5,2.4,1,'stone'); cone(b,-14+i*3.5,-1.25,1.3,.55,.1,'dark',10,.5)
    b.box(0,0,0,31,2,2.6,'stone2'); b.box(0,8,0,17,5,3.4,'trim'); gable(b,0,8,3.4,17,5,1.8,'slate')
    for x in(-8,0,8): b.tube([(x,2.6,1),(x,-.4,1.8)],.4,'iron',8)
    put(b,'sicao',1.17,.17); hold(1.17,.16,17)
    b=B()   # 赤崁樓
    b.box(0,0,0,26,14,1.8,'brick')
    for x in(-6.5,6.5):
        b.box(x,0,1.8,9,7.5,3.4,'redp'); gable(b,x,0,5,9,7.5,1.6,'roofo',1.3); b.box(x,0,6,6,4.6,2.6,'redp'); gable(b,x,0,8.6,6,4.6,2.4,'roofo',1.2)
        for k in range(5): b.box(x-3.6+k*1.8,-4.1,1.8,.35,.35,3.2,'cloth3')
    for k in range(9): b.box(-10+k*2.5,-7.6,0,1,.5,2.6,'stone'); b.box(-10+k*2.5,-8,0,1.5,1.3,.6,'stone2')
    put(b,'chihkan',1.36,.3,-.05); hold(1.36,.3,18)
    # 南鯤鯓代天府
    b=temple(); 
    for x in(-11,-5.5,0,5.5,11): b.box(x,-16,0,.8,.8,6,'stone')
    b.box(0,-16,5.2,26,1,.8,'stone'); gable(b,0,-16,6.3,12,1.6,1.6,'cloth3',1); put(b,'kunshen',1.38,-.115,.04,.95); hold(1.38,-.1,21)
    b=B()   # 孔廟
    b.box(0,4,0,14,10,1.2,'stone'); b.box(0,4,1.2,10,6.5,3.6,'redp'); gable(b,0,4,4.8,10,6.5,1.8,'roofo',1.4); b.box(0,4,6,7,4,1.8,'redp'); gable(b,0,4,7.8,7,4,2,'roofo',1.1)
    for x in(-11,11): b.box(x,1,0,3,17,2.6,'redp'); gable(b,x,1,2.6,3,17,1.4,'roofo',.4)
    b.box(0,-8,0,25,.8,2.6,'redp'); b.box(0,-8,2.6,25.4,1.2,.4,'roofo'); b.box(0,-8.1,0,4,1.4,4,'redp'); gable(b,0,-8.1,4,5,2,1.3,'roofo',.5); put(b,'confucius',1.36,.76); hold(1.36,.76,18)
    b=B()   # 神農街
    for sy in(-1,1):
        for k in range(8):
            h=random.uniform(3.4,5); c=('oak','trim','brick','wood')[(k*3+sy)%4]; b.box(-14+k*4,sy*4.4,0,3.7,4,h,c); gable(b,-14+k*4,sy*4.4,h,3.7,4,1.4,('slate','roofo')[k%2],.2); b.box(-14+k*4,sy*2.2,h-1.6,.8,.7,1.1,'cloth1' if k%2 else 'lamp')
    b.box(0,0,.02,33,3.4,.12,'stone'); put(b,'shennong',1.1,.75,-.12); hold(1.1,.75,19)
    b=B()   # 安平樹屋
    for x in(-5,5): b.box(x,0,0,.7,11,4.4,'brick'); 
    for y in(-5,0,5): b.box(0,y,0,10,.7,4.4,'brick')
    b.box(13,-3,0,9,6,4,'trim'); gable(b,13,-3,4,9,6,2.2,'roofo'); 
    for k in range(5): b.box(9.6+k*1.7,-6.1,.3,.9,.12,2.6,'cloth3')
    for k in range(16): x,y=random.uniform(-5,5),random.uniform(-5.4,5.4); b.tube([(x,y,8),(x+random.uniform(-1,1),y,4),(x+random.uniform(-2,2),y-random.uniform(0,2),0)],.22,'trunk',6)
    put(b,'treehouse',.98,.9); hold(.98,.9,15); x,y=at(.98,.9)
    for k in range(7): inst(random.choice(MG),x+random.uniform(-5,5),y+random.uniform(-3,6),4.5,random.uniform(1.3,1.7))
    b=B()   # 億載金城
    b.box(0,0,.02,34,27,.15,'brine'); b.box(0,0,.1,25,18,2.6,'brick'); b.box(0,0,2.5,21,14,.3,'grass')
    for sx in(-1,1):
        for sy in(-1,1): b.box(sx*12,sy*8.5,.1,6,5.5,2.7,'brick'); b.box(sx*12,sy*8.5,2.8,4.6,4.2,.1,'grass')
    for k in range(5): b.tube([(-7+k*3.5,-4.5,3.6),(-7+k*3.5,-8.4,4.2)],.55,'iron',9)
    b.box(0,-11,.3,2.6,8,.5,'wood'); b.box(0,-9.1,0,5,1.6,4.4,'brick'); b.box(0,-9.95,.4,2,.1,2.6,'dark'); put(b,'eternal',.68,1.12,.04); hold(.68,1.12,21)
    b=B()   # 奇美博物館
    b.box(0,0,0,36,16,.8,'stone'); b.box(0,0,.8,30,9,5.4,'trim'); b.box(0,0,6.2,31,10,.5,'stone')
    for k in range(13): b.box(-14.4+k*2.4,-5.2,.8,.6,.6,5.2,'trim'); b.box(-13.2+k*2.4,-4.56,1.6,1.1,.1,3.4,'glassb') if k<12 else None
    b.box(0,-1,.8,10,12,6.4,'trim'); gable(b,0,-1,7.2,10,12,2,'trim',.4); cone(b,0,1,6.6,4,3.2,'trim',20,3.9); cone(b,0,1,9.8,4,3.4,'slate',20,.6); cone(b,0,1,13.2,.5,2,'gold',8,.05)
    b.box(0,-15,0,13,7,.3,'brine'); cone(b,0,-15,.3,1.4,1.6,'trim',14,.3); b.box(0,-24,0,2,6,.2,'stone')
    put(b,'chimei',1.24,1.13); hold(1.24,1.12,23); hold(1.24,1.19,10)
    road([(1.0,.12),(1.1,.02),(1.3,.03),(1.42,.0)]); road([(.95,.33),(1.15,.27),(1.28,.38),(1.5,.36)]); road([(1.0,.78),(1.0,.83)]); road([(1.21,.73),(1.26,.77)]); road([(1.1,.82),(1.2,.95),(1.24,1.02)]); road([(.76,.95),(.7,1.02)]); road([(.8,1.12),(1.0,1.1),(1.12,1.14)])
    b=B()
    for u,w in [(1.02,.3),(1.06,.36),(1.44,.18),(1.46,.24),(1.05,.05),(1.24,.06),(1.46,.05),(1.22,.62),(1.28,.95),(1.44,.95),(1.47,.9),(.86,1.2),(.95,1.16),(1.02,1.2),(1.44,1.05),(1.46,1.12),(.55,1.2),(.9,1.05),(1.16,.93),(.66,-.2),(1.0,-.2)]:
        x,y=at(u,w); s_=random.uniform(3,4.6); d_=random.uniform(3,3.8); b.box(x,y,1,s_,d_,2.2,random.choice(('trim','pink','stone'))); gable(b,x,y,3.2,s_,d_,1.5,random.choice(('slate','sand','roofo'))); KEEP.append((x,y,4))
    b.obj('town2')
    # 道路與植栽
    road([(.72,.14),(.68,.2),(.7,.33),(.84,.36),(.95,.33)]); road([(.4,.2),(.42,.3),(.4,.36)]); road([(.9,.76),(.86,.84),(.76,.88),(.7,.92)]); road([(.84,.36),(.9,.2),(1,.12)])
    b=B()
    for u,w in [(.92,.05),(.97,.07),(.93,.17),(.97,.22),(.6,.36),(.66,.4),(.9,.87),(.95,.84),(.97,.92),(.85,.95),(.5,.86),(.8,.98),(.91,.98)]:
        x,y=at(u,w); s=random.uniform(3,4.6); d=random.uniform(3,3.8); b.box(x,y,1,s,d,2.2,random.choice(('trim','pink','stone'))); gable(b,x,y,3.2,s,d,1.5,random.choice(('slate','sand','roofo'))); KEEP.append((x,y,4))
    b.obj('town')
    for P,n in((N1,75),(E1,420),(S1,360),(Y1,55),(N2,55)):
        ok=lambda x,y:-88<x<172 and abs(y)<200
        scatter(TR,P,n,.9,.6,1,ok); scatter(SH,P,n,1,.9,1.6,ok); scatter([PA],P,n//9,.9,.7,.95,ok); scatter(GR,P,n*4,1,1,2,ok)
    # 鏡頭
    r=sc.render; cy=sc.cycles
    cam.data.type='ORTHO'; cam.data.ortho_scale=MH*1.5; d=Vector((0,-math.cos(TILT),math.sin(TILT))); cam.location=d*500+Vector((.25*MW,0,0)); cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); cam.data.clip_end=1500
    r.resolution_x,r.resolution_y=int(1920*SCALE),int(2400*SCALE); sky('bcd6e6','ffffff',.75)
    sun.rotation_euler=Vector((-.55,-.45,.8)).to_track_quat('Z','Y').to_euler(); sun.data.energy=4.2; sun.data.angle=.03; sun.data.color=(1,.93,.8); sc.view_settings.exposure=.25
    LMK=('hotel','trap','raft','pans','temple','junk','gate','fort','saltmt','market','beach','umb','stilts','jingzai','church','fan','spoonbill','light','sicao','chihkan','kunshen','confucius','shennong','treehouse','eternal','chimei')
    # bare：拿掉地標的底圖與遮罩，地標另外用 pop 疊上去；樹屋的榕樹一起拿掉。mask 要配 BARE=1
    if JOB=='map': go('map')
    if JOB=='bare' or JOB=='mask' and os.environ.get('BARE'):
        bpy.context.view_layer.update(); x,y=at(.98,.9)
        for o in bpy.data.objects:
            if o.type=='MESH' and (o.name.split('.')[0] in LMK or any(o.data is m_ or o.data==getattr(m_,'data',None) for m_ in MG) and (o.matrix_world.translation.xy-Vector((x,y))).length<8): o.hide_render=True
        if JOB=='bare': go('map')
    if JOB=='pop':
        # 24 個地標各算一張去背立體圖（順序同網頁的 POS）；相機放低並轉一點角度，看得到兩個面
        LM=[('hotel',),('trap',),('raft',),('pans',),('temple',),('junk',),('fort',),('saltmt',),('market',),('beach','umb'),('stilts',),('jingzai',),('church',),('fan',),('spoonbill',),('light',),('sicao',),('chihkan',),('kunshen',),('confucius',),('shennong',),('treehouse',),('eternal',),('chimei',)]
        TREES={9:(.215,.885,13),21:(.98,.9,7)}
        bpy.context.view_layer.update(); allo=[o for o in bpy.data.objects if o.type=='MESH']
        import numpy as np
        r.film_transparent=True; r.image_settings.color_mode='RGBA'; el,yaw=math.radians(40),math.radians(20)
        d=Vector((-math.sin(yaw)*math.cos(el),-math.cos(yaw)*math.cos(el),math.sin(el))); q=(-d).to_track_quat('-Z','Y'); cam.rotation_euler=q.to_euler(); X,Y=q@Vector((1,0,0)),q@Vector((0,1,0)); META={}
        ONLY=[int(x) for x in os.environ.get('ONLY','').split(',') if x] or range(24)
        for k in ONLY:
            pick=[o for o in allo if o.name.split('.')[0] in LM[k]]
            if k in TREES:
                u,w,R=TREES[k]; x,y=at(u,w); pick+=[o for o in allo if o not in pick and any(o.data is m_ or o.data==getattr(m_,'data',None) for m_ in list(MG)+(list(TR)+list(SH) if k==9 else [])) and (o.matrix_world.translation.xy-Vector((x,y))).length<R]
            if k==2: # 兩排紅樹林夾著竹筏
                old=set(bpy.data.objects); x,y=at(.8,.457)
                for i in range(6):
                    for sd,s_ in((1,1.25),(-1,.8)): inst(MG[i%len(MG)],x-10+i*4,y+sd*5.4+i*.4,.8,s_)
                bpy.context.view_layer.update(); new=[o for o in bpy.data.objects if o not in old]; pick+=new; allo+=new
            for o in allo: o.hide_render=o not in pick
            pts=np.array([tuple(o.matrix_world@v.co) for o in pick for v in o.data.vertices]); a=pts@np.array(X); b_=pts@np.array(Y); w_,h_=np.ptp(a),np.ptp(b_)
            c_=X*float(a.min()+w_/2)+Y*float(b_.min()+h_/2); cam.location=c_+d*500; cam.data.ortho_scale=max(w_,h_)*1.05; r.resolution_x=r.resolution_y=int(400*SCALE); META[k]=[round(float(w_),1),round(float(h_),1)]; go(f'pop{k:02d}')
        print('META',json.dumps(META))
    if JOB=='mask':
        cy.samples=8; cy.use_denoising=False; sc.view_settings.view_transform='Raw'; sc.view_settings.look='None'; sc.view_settings.exposure=0
        def em(c):
            k=bpy.data.materials.new('k'); k.use_nodes=True; n=k.node_tree.nodes; e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=(*c,1); k.node_tree.links.new(e.outputs[0],n['Material Output'].inputs[0]); return k
        a,w=em((0,0,0)),em((1,1,1))
        for me in bpy.data.meshes: me.materials.clear(); me.materials.append(w if me.name.startswith(('sea','canal')) else a); me.polygons.foreach_set('material_index',[0]*len(me.polygons)); me.update()
        go('mapmask')
else:
    clear(); r.film_transparent=True; r.image_settings.color_mode='RGBA'; sky('d8dfe6','ffffff',.8); sun.rotation_euler=Vector((-.5,-.6,.8)).to_track_quat('Z','Y').to_euler(); sun.data.energy=3.6; sun.data.angle=.15; sc.view_settings.exposure=.35
    def cams(loc,tgt,res,lens=60): cam.data.lens=lens; cam.location=loc; cam.rotation_euler=(Vector(tgt)-cam.location).to_track_quat('-Z','Y').to_euler(); r.resolution_x=r.resolution_y=int(res*SCALE)
    if JOB=='gacha':   # 扭蛋機：正面平行投影，1 單位＝100 個畫面座標（網頁舞台 800×1000）
        def ob(o,m_,bev=0,smooth=True):
            o.data.materials.clear(); o.data.materials.append(M[m_])
            if bev: k=o.modifiers.new('b','BEVEL'); k.width=bev; k.segments=6
            if smooth: o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
            return o
        def rb(x,y,z,w,d,h,m_,bev=.12): bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z+h/2)); o=bpy.context.object; o.data.transform(Matrix.Diagonal((w,d,h,1))); return ob(o,m_,bev)
        def sph(x,y,z,q,m_,sy=1): bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=q,location=(x,y,z)); o=bpy.context.object; o.scale=(1,sy,1); return ob(o,m_)
        def ring(x,y,z,R,t,m_): bpy.ops.mesh.primitive_torus_add(major_radius=R,minor_radius=t,major_segments=96,minor_segments=20,location=(x,y,z),rotation=(math.pi/2,0,0)); return ob(bpy.context.object,m_)
        def disc(x,y,z,R,d,m_,bev=.05): bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=R,depth=d,location=(x,y,z),rotation=(math.pi/2,0,0)); return ob(bpy.context.object,m_,bev,False)
        def front(w,h,z,k): cam.data.type='ORTHO'; cam.data.ortho_scale=max(w,h); cam.location=(0,-30,z); cam.rotation_euler=(math.pi/2,0,0); r.resolution_x,r.resolution_y=int(w*k*SCALE),int(h*k*SCALE)
        M['lac']=mat('lac','b3271e',.22,spec=.7); M['lac2']=mat('lac2','7d1712',.3,spec=.6); M['cream']=mat('cream','f6e6bf',.5); M['hole']=mat('hole','1d0f0a',.7); M['back']=mat('back','cfe6df',.6)
        sun.rotation_euler=Vector((-.45,-.8,.75)).to_track_quat('Z','Y').to_euler(); sun.data.energy=3; sun.data.angle=.25
        if not ONLY or 'sign' in ONLY:   # 扭轉尿勢扭蛋機招牌：形狀由 logo.py 產生，以環境變數 LOGO 指定 shapes.json
            for n_,h_,q_ in(('w0','12808a',.25),('shn','ffb3a0',.3),('navy','0b2f3f',.4),('white','fffdf2',.3),('yel','ffd152',.28),('w1','8fdcea',.12),('w2','3fa9cf',.12),('w3','f4fdff',.12),('milk','fbf3e2',.16),('egg','e2452f',.18)): M[n_]=mat(n_,h_,q_,spec=.7)
            def plate(P,y,dp,bv,m_,off=0):
                c=bpy.data.curves.new('p','CURVE'); c.dimensions='2D'; c.fill_mode='BOTH'; c.extrude=dp; c.bevel_depth=bv; c.bevel_resolution=5; c.offset=off
                q=c.splines.new('POLY'); q.points.add(len(P)-1); q.use_cyclic_u=True
                for i,(x,z) in enumerate(P): q.points[i].co=(x,z,0,1)
                o=bpy.data.objects.new('p',c); bpy.context.collection.objects.link(o); o.rotation_euler=(math.pi/2,0,0); o.location=(0,y,0); c.materials.append(M[m_]); return o
            top=lambda x:.62+.16*math.cos(x/3.8*math.pi*.5)+.07*math.sin(x*1.9+.5); bot=lambda x:-.68+.09*math.sin(x*2.6)
            def shape(g):   # g：往外擴的寬度
                n=90; X=3.62; P=[(-X+2*X*i/n,top(-X+2*X*i/n)+g) for i in range(n+1)]; e=lambda s_,a0,a1:[(s_*X+(.34+g)*math.cos(t),(top(s_*X)+bot(s_*X))/2+((top(s_*X)-bot(s_*X))/2+g)*math.sin(t)) for t in(a0+(a1-a0)*k/18 for k in range(1,18))]
                return P+e(1,math.pi/2,-math.pi/2)+[(X-2*X*i/n,bot(X-2*X*i/n)-g) for i in range(n+1)]+e(-1,-math.pi/2,-math.pi*1.5)
            plate(shape(.11),.12,.1,.05,'gold'); plate(shape(0),-.02,.08,.03,'w0')
            for n_ in('white','yel','egg','w1','w3','shn'):
                q=M[n_].node_tree.nodes['Principled BSDF']; q.inputs['Emission Color'].default_value=q.inputs['Base Color'].default_value; q.inputs['Emission Strength'].default_value=.3
            Z=json.load(open(os.environ['LOGO']))   # logo.py 輸出的形狀
            def relief(n_,x,z,k,y,dp,bv,m_):
                c=bpy.data.curves.new('l','CURVE'); c.dimensions='2D'; c.fill_mode='BOTH'; c.extrude=dp; c.bevel_depth=bv; c.bevel_resolution=3; c.offset=0 if n_=='word' else -bv; c.materials.append(M[m_])
                for g in Z[n_]:
                    for P in g:
                        q=c.splines.new('POLY'); q.points.add(len(P)-1); q.use_cyclic_u=True
                        for i,(a,b_) in enumerate(P): q.points[i].co=(x+a*k,z+b_*k,0,1)
                o=bpy.data.objects.new('l',c); bpy.context.collection.objects.link(o); o.rotation_euler=(math.pi/2,0,0); o.location=(0,y,0)
            wx=-2.28; wk=5.95/Z['W']
            relief('line',wx,.14,wk,-.16,.05,.004,'navy'); relief('word',wx,.14,wk,-.3,.07,.014,'white'); relief('drops',wx,.14,wk,-.3,.09,.014,'w1')
            for n_,y,dp,bv,m_ in(('ring',-.2,.1,.03,'navy'),('shell',-.36,.05,.02,'egg'),('water',-.36,.05,.02,'w0'),('w1',-.42,.03,.01,'w1'),('w2',-.42,.03,.01,'w3'),('lip',-.46,.05,.012,'navy'),('lipin',-.52,.03,.012,'yel'),('drop',-.44,.04,.015,'white'),('shine',-.42,.02,.008,'shn')): relief(n_,-3.12,.1,.72,y,dp,bv,m_)
            for k,(m_,z,ph,rr,x0,x1) in enumerate((('w2',-.66,.3,.105,-4,3.55),('w1',-.79,1.2,.09,-3.8,3.8),('w3',-.89,2.1,.05,-3.4,3.25))):
                b=B(); n=80; b.tube([(x0+(x1-x0)*i/n,-.42-.05*k,z+.075*math.sin((x0+(x1-x0)*i/n)*2.6+ph)) for i in range(n+1)],lambda t,rr=rr:rr*max(.12,min(1,t*7,(1-t)*7))**.6,m_,14); b.obj('w')
            for x,z,q in((-4.05,-.42,.075),(-3.82,-.2,.05),): sph(x,-.45,z,q,'w1')
            front(8.8,2.4,-.05,150); go('sign'); clear()
            if ONLY==['sign']: sys.exit()
        # 機身
        rb(0,0,.35,6.3,3,3.25,'lac',.3); rb(0,0,3.35,6.7,3.3,.3,'gold',.12); rb(0,0,.1,6.7,3.3,.4,'lac2',.15)
        for x in(-2.6,2.6): rb(x,0,-.02,.9,2.6,.25,'iron',.08)
        disc(-1.45,-1.52,1.6,1.12,.14,'gold'); disc(-1.45,-1.6,1.6,1.0,.12,'lac2')
        rb(1.45,-1.53,.62,2.5,.12,1.95,'gold',.12); rb(1.45,-1.6,.76,2.2,.1,1.67,'hole',.1); rb(1.45,-1.75,.56,2.3,.5,.22,'gold',.07)
        # 圓窗
        disc(0,.4,6.35,3.05,.2,'back'); ring(0,-.2,6.35,3.06,.2,'gold'); ring(0,-.32,6.35,2.93,.05,'lac2')
        for k in range(16): t=k*math.pi/8; sph(3.06*math.cos(t),-.4,6.35+3.06*math.sin(t),.07,'lac')
        rb(0,0,3.5,4.2,2.2,.35,'lac',.12)
        rb(0,0,9.28,2.6,1.6,.28,'lac',.12); sph(0,0,9.5,.42,'gold'); 
        cy.samples=int(cy.samples*1.0); front(8,10,5,150); _=(ONLY and 'machine' not in ONLY) or go('machine'); clear()
        if ONLY==['machine']: sys.exit()
        
        disc(0,0,0,.92,.3,'gold',.08); disc(0,-.16,0,.78,.1,'lac',.04); rb(0,-.42,-.27,1.62,.5,.54,'gold',.2); disc(0,-.7,0,.12,.1,'lac2')
        front(2.2,2.2,0,160); (ONLY or go('knob')); clear()
        for k,c in enumerate(('d8432e','e8b23a','2f8f8a','7a5aa6','3f7fc4','4f8f3a','e27a9b')): M['c%d'%k]=mat('c%d'%k,c,.18,spec=.7)
        cl=mat('clr','eaf6f4',.08,spec=.9); q=cl.node_tree.nodes['Principled BSDF']; q.inputs['Alpha'].default_value=.42; M['clr']=cl
        def half(up,m_):
            n=48;k=14;v=[];R=1
            for i in range(k+1):
                t=i/k*math.pi/2
                for j in range(n): a=j/n*6.2832; v.append((R*math.cos(t)*math.cos(a),R*math.cos(t)*math.sin(a),(1 if up else -1)*R*math.sin(t)))
            f=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(k) for j in range(n)]; b=B(); b.add(v,f if up else [t[::-1] for t in f],m_); o=b.obj('half'); o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons)); return o
        def rim(m_): bpy.ops.mesh.primitive_torus_add(major_radius=.99,minor_radius=.055,major_segments=80,location=(0,0,0)); return ob(bpy.context.object,m_)
        # egg：不透明的蛋，7 色 × 4 種傾角（翻滾時換格）；bot：打開後的下半
        M['milk']=mat('milk','fbf3e2',.16,spec=.8)
        for nm in('egg','bot'):
            if ONLY and nm not in ONLY: continue
            for k in range(7):
                for t in range(4 if nm=='egg' else 1):
                    o=[half(0,'c%d'%k),rim('c%d'%k)]
                    if nm=='egg':
                        o.append(half(1,'milk')); o[1].scale=(1,1,.8)
                        for q in o: q.rotation_euler=((-.75,-.2,.45,1.15)[t],0,0)
                    else: sph(0,0,-.02,.94,'hole').scale=(1,1,.03)
                    front(2.24,2.24,0,107); cam.location=(0,-30*math.cos(.22),30*math.sin(.22)); cam.rotation_euler=(math.pi/2-.22,0,0); go(f'{nm}{k}'+(f'_{t}' if nm=='egg' else '')); clear()
        if ONLY: sys.exit()
        half(1,'clr'); rim('clr'); go('top0'); clear()
        # 獎品
        def pz(k): cam.data.type='PERSP'; cams((-2.4,-7.2,3.6),(0,0,1.05),300,98); go(f'prize{k}'); clear()
        b=B(); cone(b,0,0,0,.62,1.75,'trim',40,.82); cone(b,0,0,.5,.7,.75,'oak',40,.79); cone(b,0,0,1.72,.88,.16,'dark',40,.84); cone(b,0,0,1.88,.72,.12,'dark',40,.68); b.obj('p'); pz(0)
        rb(0,0,.1,2.1,1.2,1.05,'cloth3',.1); rb(0,-.61,.3,1.5,.03,.6,'cream',.01); b=B(); b.box(0,0,1.14,1.1,.4,.03,'dark')
        for k in range(5): b.add([(-.5,-.1+.05*k,1.1),(.5,-.1+.05*k,1.1),(.42-.1*k,-.2+.12*k,2.0-.08*k),(-.15,-.1+.05*k,2.25-.12*k),(-.52+.06*k,-.25+.1*k,1.85)],[(0,1,2,3,4)],'trim')
        b.obj('p'); pz(1)
        b=B(); b.tube([(0,0,0),(0,0,.12),(0,0,1.25),(0,0,1.6),(0,0,1.85),(0,0,2.1)],lambda t:.62 if t<.62 else .62-.38*min(1,(t-.62)/.25),'c4',36); cone(b,0,0,.35,.635,.75,'trim',36,.635); cone(b,0,0,.6,.645,.22,'c1',36,.645); cone(b,0,0,2.1,.27,.24,'trim',24,.27); b.obj('p'); pz(2)
        for i in range(3):
            for j in range(4): rb(-.52+i*.52,-.1,.12+j*.5,.48,.26,.46,'oak',.07)
        rb(0,-.1,0,1.72,.36,1.15,'lac',.06); rb(0,-.1,1.12,1.74,.38,.07,'gold',.02); rb(0,-.29,.35,1.2,.02,.45,'cream',.01); pz(3)
        rb(0,0,.1,1.35,.09,2.05,'lac',.05); rb(0,-.05,1.55,1.36,.05,.6,'c0',.04); bpy.ops.mesh.primitive_cylinder_add(vertices=4,radius=.42,depth=.05,location=(0,-.08,1.15),rotation=(math.pi/2,0,0)); ob(bpy.context.object,'gold',.01,False); rb(0,-.05,.3,.9,.03,.05,'gold',.01); rb(.55,.25,.05,1.2,.05,1.75,'cloth2',.03); pz(4)
        b=B(); n=18; m2=12; v=[]
        for sy in(-1,1):
            for i in range(n+1):
                for j in range(m2+1):
                    x=i/n*2-1; z=j/m2*2-1; t=max(0,(1-x**4)*(1-min(1,abs(z)/.86)**4)); v.append((x*1.12*(1-.03*t),sy*(.38*t**.6+.012)+.02*math.sin(i*2.2)*t,1.0+z*.92))
        f=[]
        for s_ in(0,1):
            o_=s_*(n+1)*(m2+1)
            for i in range(n):
                for j in range(m2): q=(o_+i*(m2+1)+j,o_+(i+1)*(m2+1)+j,o_+(i+1)*(m2+1)+j+1,o_+i*(m2+1)+j+1); f.append(q if s_==0 else q[::-1])
        b.add(v,f,'c1'); b.box(0,-.4,.78,1.5,.03,.55,'lac')
        for k in range(7): b.tube([(-.62+t*.062,-.44,.86+k*.065+.022*math.sin(t*1.3+k)) for t in range(21)],.03,'cream',6)
        b.obj('p'); pz(5)
        rb(0,0,0,1.7,1.7,1.2,'cloth3',.05); rb(0,0,1.15,1.85,1.85,.35,'cloth3',.05); rb(0,0,0,.32,1.74,1.21,'gold',.01); rb(0,0,1.14,.32,1.89,.38,'gold',.01); b=B()
        for s_ in(-1,1): b.tube([(0,0,1.5),(s_*.35,-.05,1.95),(s_*.75,-.05,1.9),(s_*.6,-.05,1.6),(0,0,1.52)],.09,'gold',10)
        b.obj('p'); pz(6)
    elif JOB=='chest':
        def half(b,lid):
            n=12; W2,D2=2,1.25
            if not lid:
                for x,y,w,d in((0,-D2,4,.18),(0,D2,4,.18),(-W2,0,.18,2.6),(W2,0,.18,2.6)): b.box(x,y,0,w,d,1.7,'oak')
                b.box(0,0,0,4,2.5,.2,'oak')
                for z in(.42,.86,1.3): b.box(0,-D2-.1,z,3.9,.03,.035,'dark')
                for x in(-1.95,-.95,.95,1.95): b.box(x,-D2-.06,0,.28,.14,1.72,'gold')
                for z in(0,1.5): b.box(0,-D2-.07,z,4.2,.12,.2,'gold')
                b.box(0,-D2-.16,1.05,.62,.12,.72,'gold'); b.box(0,-D2-.24,1.28,.14,.06,.28,'dark')
            else:  # 鉸鏈在 y=+D2, z=0
                for x0,x1,m_,e in((-2.05,2.05,'oak',0),(-2.12,-1.82,'gold',.07),(1.82,2.12,'gold',.07),(-1.1,-.82,'gold',.07),(.82,1.1,'gold',.07)):
                    P=[(-D2-(1.33+e)*math.cos(math.pi*i/n),(1.0+e)*math.sin(math.pi*i/n)) for i in range(n+1)]
                    b.add([(x,y,z) for x in(x0,x1) for y,z in P],[(i,i+1,n+2+i,n+1+i) for i in range(n)]+[(n+1+i,n+2+i,i+1,i) for i in range(n)]+[tuple(range(n+1))[::-1],tuple(range(n+1,2*n+2))],m_)
                b.box(0,-2*D2-.1,-.22,.5,.12,.5,'gold')
        b=B(); half(b,0); b.obj('box'); b=B(); half(b,1); lid=b.obj('lid'); lid.location=(0,1.25,1.72)
        coins=[]
        for i in range(210):
            b=None; bpy.ops.mesh.primitive_cylinder_add(vertices=18,radius=.24,depth=.055) if i==0 else None
            if i==0: C=bpy.context.object; C.data.materials.append(M['gold']); col.objects.unlink(C)
            o=bpy.data.objects.new('c',C.data); col.objects.link(o); x,y=random.uniform(-1.7,1.7),random.uniform(-1,1); o.location=(x,y,1.05+.62*(1-(x/2)**2)*(1-(y/1.3)**2)+random.uniform(-.25,.05)); o.rotation_euler=(random.gauss(0,.5),random.gauss(0,.5),0)
        for x,y,m_ in((-.9,-.3,'cloth1'),(.7,.1,'cloth3'),(.1,-.6,'bluec')):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.27,location=(x,y,1.75)); o=bpy.context.object; g=mat('gem'+m_,{'cloth1':'d81e3a','cloth3':'10a37f','bluec':'2b6fe0'}[m_],.05,spec=1); o.data.materials.append(g)
        L=bpy.data.lights.new('in','POINT'); L.color=(1,.75,.3); L.shadow_soft_size=.4; lo=bpy.data.objects.new('in',L); lo.location=(0,0,2.3); col.objects.link(lo)
        cams((-3.2,-9,5.4),(0,.1,1.55),360,50)
        for k in range(16):
            t=k/15; e=1-(1-t)**2.4; e+=.09*math.sin(t*math.pi*2.2)*(1-t); lid.rotation_euler[0]=-1.95*e; L.energy=260*e; go(f'chest{k:02d}')
    else:
        def moss(b): pass
        def bottle(b):
            z=0
            for h,c in((.45,'cloth1'),(.35,'cloth2'),(.4,'trim'),(.35,'cloth3'),(.3,'pinkc')): cone(b,0,0,z,.8,h,c,24,.8); z+=h
            cone(b,0,0,z,.82,.45,'glassy',24,.34); cone(b,0,0,z+.4,.3,.5,'bamboo',16,.36)
        def basket(b):
            for i in range(11):
                t=i/10; q=.35+.62*math.sin(math.pi*(.12+t*.72)); b.tube([(q*math.cos(a/16*6.283),q*math.sin(a/16*6.283),t*2.2) for a in range(17)],.04,'bamboo',6)
            for k in range(14):
                for s in(-1,1): b.tube([((.35+.62*math.sin(math.pi*(.12+t/12*.72)))*math.cos(k/14*6.283+s*t*.09),(.35+.62*math.sin(math.pi*(.12+t/12*.72)))*math.sin(k/14*6.283+s*t*.09),t/12*2.2) for t in range(13)],.032,'bamboo',5)
        def star(b):
            v=[(0,-.35,1.1),(0,.35,1.1)]+[((1.15 if i%2==0 else .5)*math.sin(i*math.pi/5),0,1.1+(1.15 if i%2==0 else .5)*math.cos(i*math.pi/5)) for i in range(10)]
            b.add(v,[(0,2+(i+1)%10,2+i) for i in range(10)]+[(1,2+i,2+(i+1)%10) for i in range(10)],'gold')
        def sprout(b):
            b.tube([(0,0,0),(.08,0,.8),(-.03,0,1.5)],lambda t:.09+.09*math.sin(math.pi*t),'green',12)
            for s in(-1,1):
                for hh,l in((1.5,1),(1.75,.75)): p=Vector((-.03,0,hh)); q=p+Vector((s*l,-.12,.55)); n=Vector((-s*.2,-.3,.32)); b.add([p,p.lerp(q,.5)+n,q,p.lerp(q,.5)-n],[(0,1,2,3)],'green')
            cone(b,0,0,-.05,.6,.3,'oak',14,.35)
        def crystal(b,mm='salt'):
            for x,y,h,q,a in((0,0,2,.45,0),(.55,.1,1.3,.32,.3),(-.55,0,1.45,.34,-.28),(.2,-.45,.9,.27,.1),(-.3,-.5,.7,.24,-.2)):
                p=Vector((x,y,0)); d=Vector((a,0,1)).normalized(); b.tube([p,p+d*h*.8,p+d*h],lambda t:q if t<.7 else .04,'glassy' if h>1 else mm,6)
            cone(b,0,0,-.1,1,.35,'salt',16,.5,.2)
        def lantern(b):
            for i in range(9): pass
            b.tube([(0,0,.35+1.3*i/12) for i in range(13)],lambda t:.32+.58*math.sin(math.pi*(.06+.88*t)),'cloth1',20); b.tube([(0,0,.22),(0,0,.4)],.36,'gold',16); b.tube([(0,0,1.62),(0,0,1.8)],.36,'gold',16); b.tube([(0,0,1.8),(0,0,2.3)],.04,'gold')
            for k in range(8): b.tube([(math.cos(k*.785)*.14,math.sin(k*.785)*.14,.22),(math.cos(k*.785)*.17,math.sin(k*.785)*.17,-.4)],.035,'cloth2',5)
        def ship(b):
            hp=[(-1.2,0),(-.8,.4),(.5,.42),(1.1,.15),(1.35,0),(1.1,-.15),(.5,-.42),(-.8,-.4)]
            b.add([(x*.75,y*.6,.1) for x,y in hp]+[(x,y,.65+.1*x*x) for x,y in hp],[(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)]+[tuple(range(8,16)),tuple(range(8))[::-1]],'oak')
            for x,h,w in((-.45,1.5,.95),(.45,1.9,1.1)):
                b.box(x,0,.6,.07,.07,h,'dark'); b.add([(x-w*.5,-.08,.95),(x+w*.5,-.08,.95),(x+w*.55,-.08,h+.25),(x-w*.3,-.08,h+.5)],[(0,1,2,3)],'sail')
        def bricks(b):
            for z,x,y in((0,-.55,0),(0,.55,0),(.5,0,0)): b.box(x,y,z,1.02,.7,.46,'brick')
            b.box(.1,-.02,.96,.75,.55,.42,'stone')
        def flag(b):
            b.box(-.7,0,0,.09,.09,2.5,'dark'); n=12; v=[]
            for i in range(n+1):
                for z in(1.05,2.35): v.append((-.66+1.7*i/n,.16*math.sin(i*.75)*i/n,z-.12*(i/n)))
            b.add(v,[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)]+[(2*i+1,2*i+3,2*i+2,2*i) for i in range(n)],'cloth1'); cone(b,.15,-.14,1.45,.01,.01,'cloth2')
            b.box(-.7,0,0,.8,.8,.14,'oak')
        def shell(b):
            n=18;v=[(0,0,.15)]
            for k in(1,2,3):
                for i in range(n): a=math.pi*(-.12+1.24*i/(n-1)); q=k/3*1.45*(1+.05*(i%2)); v.append((q*math.cos(a),-.5*math.sin(k/3*math.pi*.55)+.05*(i%2),.15+q*math.sin(a)))
            f=[(0,1+i,2+i) for i in range(n-1)]+[(1+k*n+i,1+(k+1)*n+i,2+(k+1)*n+i,2+k*n+i) for k in range(2) for i in range(n-1)]
            b.add(v,f,'pinkc'); b.tube([(-.35,0,.1),(.35,0,.1)],.16,'pinkc',8)
        def hut(b):
            for x in(-.9,0,.9):
                for y in(-.5,.5): b.box(x,y,0,.12,.12,.95,'dark')
            b.box(0,0,.9,2.4,1.5,.12,'wood'); b.box(0,0,1.02,1.7,1.05,.7,'trim'); b.box(0,-.54,1.14,.4,.05,.5,'dark'); gable(b,0,0,1.72,1.7,1.05,.65,'slate',.2)
        def light(b):
            for k in range(5): w=.95-k*.13; b.box(0,0,k*.4,w,w,.4,'dark' if k%2 else 'trim')
            b.box(0,0,2,.36,.36,.3,'glassb'); cone(b,0,0,2.3,.34,.25,'redp',12,.02)
        def church(b): b.box(0,.3,0,1.2,1.6,.9,'trim'); gable(b,0,.3,.9,1.6,1.2,.8,'bluec',.1); b.box(0,-.6,0,.5,.5,1.1,'trim'); cone(b,0,-.6,1.1,.42,.9,'bluec',4,.02); b.box(0,-.6,1.9,.07,.07,.5,'gold'); b.box(0,-.6,2.15,.32,.07,.07,'gold')
        def tile(b):
            for i in range(3):
                for j in range(3): b.box(i*.62-.62,j*.62-.62,0,.58,.58,.16,('brick','stone','cloth3','oak')[(i*2+j)%4])
            cone(b,0,0,.16,.75,1.05,'salt',18,.05,.2)
        def fan(b):
            for k in range(9):
                a0,a1=math.radians(10+k*17.8),math.radians(10+(k+1)*17.8-1.5)
                for q0,q1,m_ in((.3,.95,'cloth3'),(1,1.65,'salt' if k%2 else 'brine')): b.add([(q*math.cos(a),0,.1+q*math.sin(a)) for q,a in((q0,a0),(q1,a0),(q1,a1),(q0,a1))],[(0,1,2,3)],m_)
        def bird(b): spoon(b,-.1,0,0,1.35,1)
        def shot(b):
            for x,y,z in((-.5,0,.42),(.5,0,.42),(0,-.5,.42),(0,-.1,1.12)):
                b.tube([(x,y,z-.42+.84*i/10) for i in range(11)],lambda t:max(.02,.42*math.sin(math.pi*t)),'iron',20)
        def stele(b): cone(b,0,0,0,1.05,.35,'stone2',18,.75); b.box(.95,-.2,.15,.35,.35,.3,'stone2'); b.box(0,0,.35,.95,.3,1.75,'stone'); b.box(0,-.16,.6,.65,.03,1.2,'dark'); b.box(0,0,2.1,1.1,.36,.25,'stone2')
        def token(b): b.box(0,0,.4,.95,.16,1.7,'redp'); cone(b,0,0,2.1,.5,.35,'gold',4,.05); b.box(0,-.1,.6,.6,.04,1.3,'gold'); b.box(0,0,.1,1.2,.5,.3,'oak')
        def scroll(b):
            b.box(0,0,.35,1.9,.06,1.3,'sail')
            for z in(.35,1.65): b.tube([(-1.1,0,z),(1.1,0,z)],.12,'oak',12); b.tube([(-1.25,0,z),(-1.1,0,z)],.17,'gold',12); b.tube([(1.1,0,z),(1.25,0,z)],.17,'gold',12)
            for k in range(4): b.box(-.55+k*.37,-.05,.65,.1,.03,.75,'dark')
        def violin(b):
            b.add([(x,-.12,z) for x,z in P_]+[(x,.12,z) for x,z in P_],[tuple(range(20))[::-1],tuple(range(20,40))]+[(i,(i+1)%20,(i+1)%20+20,i+20) for i in range(20)],'roofo'); b.box(0,-.16,1.1,.13,.1,1.15,'dark'); b.box(0,-.1,2.2,.2,.16,.25,'oak'); b.box(0,-.16,.25,.2,.08,.35,'dark')
            for s_ in(-1,1): b.box(s_*.2,-.14,.6,.05,.03,.35,'dark')
        P_=[]
        for i in range(20): t=i/20*6.2832; z=math.cos(t); w=.62 if z<-.15 else .5; P_.append(((w-.2*math.exp(-(z/.22)**2))*math.sin(t)**1 if abs(z)<.97 else 0,.72+.72*z))
        def root(b):
            b.box(0,.1,0,1.5,.35,1.2,'brick'); 
            for k in range(7): x=-.6+k*.2; b.tube([(x*.5,-.05,1.5),(x,-.16,1),(x*1.25,-.2,.5),(x*1.6,-.3,0)],.05,'trunk',7)
            for k in range(26): a=random.random()*6.28; q=random.random()**.5; cone(b,q*math.cos(a),.1+q*.5*math.sin(a),1.4+random.uniform(0,.55),.27,.3,'green',7,.05,.5)
        def cannon(b):
            b.tube([(-.95,0,1.25),(1.25,0,1.5)],lambda t:.3-.12*t,'iron',16); b.tube([(1.2,0,1.495),(1.32,0,1.51)],.23,'iron',16); b.box(-.1,0,.55,1.7,.55,.5,'oak')
            for x in(-.7,.55): b.tube([(x,-.42,.35),(x,.42,.35)],.35,'dark',16)
        def lamp(b): b.box(0,0,.3,.9,.9,1.2,'lamp'); [b.box(x,y,.2,.12,.12,1.4,'oak') for x in(-.45,.45) for y in(-.45,.45)]; b.box(0,0,.15,1.1,1.1,.15,'oak'); cone(b,0,0,1.55,.95,.5,'slate',4,.1); [b.box(0,-.46,z,.95,.05,.05,'oak') for z in(.7,1.1)]
        def coin(b):
            for k in range(3): cone(b,-.35+k*.35,.1*k,k*.16,.75,.15,'gold',28,.75)
            b.tube([(0,-.75,1.45),(0,-.6,1.45)],.72,'gold',28); b.box(0,-.78,1.25,.36,.06,.36,'dark')
        cams((-2.4,-7.2,3.6),(0,0,1.02),200,75)
        for k,f in enumerate((star,basket,sprout,bottle,lantern,ship,bricks,crystal,flag,shell,hut,tile,church,fan,bird,light,shot,stele,token,scroll,lamp,root,cannon,violin,coin)):
            b=B(); f(b); o=b.obj('relic'); 
            if f is lantern: o.location.z=.25
            go(f'relic{k:02d}'); bpy.data.objects.remove(o)
