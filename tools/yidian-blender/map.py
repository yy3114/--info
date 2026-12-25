"""台江藏寶圖（示意，非實際比例）。沿用 scene.py 的材質與度假村模型。
用法: python map.py <outdir> <map|mask|chest|relic> [scale] [samples]"""
import sys, os, math, random
OUT,MJ=sys.argv[1:3]; A=sys.argv[3:]
HERE=os.path.dirname(os.path.abspath(__file__)); sys.argv=[sys.argv[0],OUT,'none']+(A or [])
exec(compile(open(HERE+'/scene.py').read(),'scene.py','exec'))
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

if JOB in('map','mask'):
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
    WATER=mesh('sea',[(-200,-260,0),(200,-260,0),(200,260,0),(-200,260,0)],[(0,1,2,3)],m)
    L=lambda *P:island([at(*p) for p in P],1.0)
    N1=L((.15,.07),(.3,.025),(.46,.05),(.5,.15),(.51,.3),(.46,.375),(.3,.37),(.13,.375),(.11,.28),(.19,.18))
    E1=L((.58,.03),(.8,-.06),(1.15,-.05),(1.15,.55),(.93,.555),(.74,.52),(.64,.43),(.575,.3),(.56,.15))
    S1=L((.73,.6),(.92,.62),(1.15,.6),(1.15,1.08),(.8,1.1),(.5,1.08),(.44,.92),(.48,.77),(.62,.7))
    Y1=L((.1,.86),(.17,.785),(.3,.775),(.38,.83),(.37,.93),(.27,.985),(.24,.93),(.24,.875),(.17,.89),(.13,.93))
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
    canal=[(.655,.47),(.71,.472),(.8,.455),(.9,.44),(1.02,.45)]; P=[Vector((*at(*p),1.12)) for p in canal]; v=[];Q=[P[i].lerp(P[i+1],j/6) for i in range(4) for j in range(6)]
    for i,p in enumerate(Q): d=(Q[min(i+1,23)]-Q[max(i-1,0)]).normalized(); n=Vector((-d.y,d.x,0))*2.6; v+=[tuple(p-n),tuple(p+n)]; KEEP.append((p.x,p.y,3))
    mesh('canal',v,[(2*i,2*i+1,2*i+3,2*i+2) for i in range(23)],m)
    for i,p in enumerate(Q[3:]):
        d=(Q[min(i+4,23)]-Q[i+2]).normalized(); n=Vector((-d.y,d.x,0))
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
    # 道路與植栽
    road([(.72,.14),(.68,.2),(.7,.33),(.84,.36),(.95,.33)]); road([(.4,.2),(.42,.3),(.4,.36)]); road([(.9,.76),(.86,.84),(.76,.88),(.7,.92)]); road([(.84,.36),(.9,.2),(1,.12)])
    b=B()
    for u,w in [(.92,.05),(.97,.07),(.93,.17),(.97,.22),(.6,.36),(.66,.4),(.9,.87),(.95,.84),(.97,.92),(.85,.95),(.5,.86),(.8,.98),(.91,.98)]:
        x,y=at(u,w); s=random.uniform(3,4.6); d=random.uniform(3,3.8); b.box(x,y,1,s,d,2.2,random.choice(('trim','pink','stone'))); gable(b,x,y,3.2,s,d,1.5,random.choice(('slate','sand','roofo'))); KEEP.append((x,y,4))
    b.obj('town')
    for P,n in((N1,75),(E1,150),(S1,130),(Y1,55)):
        ok=lambda x,y:abs(x)<92 and abs(y)<135
        scatter(TR,P,n,.9,.6,1,ok); scatter(SH,P,n,1,.9,1.6,ok); scatter([PA],P,n//9,.9,.7,.95,ok); scatter(GR,P,n*4,1,1,2,ok)
    # 鏡頭
    r=sc.render; cy=sc.cycles
    cam.data.type='ORTHO'; cam.data.ortho_scale=MH; d=Vector((0,-math.cos(TILT),math.sin(TILT))); cam.location=d*300; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); cam.data.clip_end=900
    r.resolution_x,r.resolution_y=int(1280*SCALE),int(1600*SCALE); sky('bcd6e6','ffffff',.75)
    sun.rotation_euler=Vector((-.55,-.45,.8)).to_track_quat('Z','Y').to_euler(); sun.data.energy=4.2; sun.data.angle=.03; sun.data.color=(1,.93,.8); sc.view_settings.exposure=.25
    if JOB=='map': go('map')
    else:
        cy.samples=8; cy.use_denoising=False; sc.view_settings.view_transform='Raw'; sc.view_settings.look='None'; sc.view_settings.exposure=0
        def em(c):
            k=bpy.data.materials.new('k'); k.use_nodes=True; n=k.node_tree.nodes; e=n.new('ShaderNodeEmission'); e.inputs[0].default_value=(*c,1); k.node_tree.links.new(e.outputs[0],n['Material Output'].inputs[0]); return k
        a,w=em((0,0,0)),em((1,1,1))
        for me in bpy.data.meshes: me.materials.clear(); me.materials.append(w if me.name.startswith(('sea','canal')) else a); me.polygons.foreach_set('material_index',[0]*len(me.polygons)); me.update()
        go('mapmask')
else:
    clear(); r.film_transparent=True; r.image_settings.color_mode='RGBA'; sky('d8dfe6','ffffff',.8); sun.rotation_euler=Vector((-.5,-.6,.8)).to_track_quat('Z','Y').to_euler(); sun.data.energy=3.6; sun.data.angle=.15; sc.view_settings.exposure=.35
    def cams(loc,tgt,res,lens=60): cam.data.lens=lens; cam.location=loc; cam.rotation_euler=(Vector(tgt)-cam.location).to_track_quat('-Z','Y').to_euler(); r.resolution_x=r.resolution_y=int(res*SCALE)
    if JOB=='chest':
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
        cams((-2.4,-7.2,3.6),(0,0,1.02),200,75)
        for k,f in enumerate((star,basket,sprout,bottle,lantern,ship,bricks,crystal,flag,shell,hut)):
            b=B(); f(b); o=b.obj('relic'); 
            if f is lantern: o.location.z=.25
            go(f'relic{k:02d}'); bpy.data.objects.remove(o)
