import bpy, math, random, sys, os
from mathutils import Vector
S=os.path.dirname(os.path.abspath(__file__)); random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; col=sc.collection
END=384
# ---------- materials
def srgb(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c)+(1,)
def mat(n,h,rough=.5,metal=0,coat=0,sheen=0,sss=0,emit=0):
    m=bpy.data.materials.new(n); m.use_nodes=True
    b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); c=srgb(h)
    def s(k,v):
        if k in b.inputs: b.inputs[k].default_value=v
    s('Base Color',c); s('Roughness',rough); s('Metallic',metal); s('Coat Weight',coat); s('Sheen Weight',sheen)
    s('Subsurface Weight',sss); s('Subsurface Radius',(.25,.15,.1))
    if emit: s('Emission Color',c); s('Emission Strength',emit)
    return m
RED=mat('red','C8141E',.22,coat=.8); GOLD=mat('gold','F2B03A',.24,1); BLUE=mat('old','5E7FB8',.3,coat=.6)
WOOL=mat('wool','FFF3E0',.95,sheen=.6,sss=0); FACE=mat('face','4A2E2A',.55); BLACK=mat('eye','0A0606',.1,coat=1)
WHITE=mat('white','FFFFFF',.3,emit=.6); BLUSH=mat('blush','F0776C',.7); SNOW=mat('snow','F4EEF2',.8,sss=0)
HILL1=mat('h1','8E9CCB',.9); HILL2=mat('h2','B7A6CF',.9)
TXT=mat('txt','FFE2A0',.35,.0,emit=.75); TXTN=mat('txtn','DDE8FF',.4,emit=.9)
TRED=mat('tred','D0121C',.6)
TRUNK=mat('trunk','5A3A30',.8); TREE=mat('tree','2F6E68',.8); 
def obj(n,data,parent=None,m=None):
    o=bpy.data.objects.new(n,data); col.objects.link(o); o.parent=parent
    if m and data: data.materials.clear(); data.materials.append(m)
    return o
def grab(m,parent,n):
    o=bpy.context.object; o.name=n; o.parent=parent; o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth=True
    return o
def ball(loc,sc_,m,parent=None,n='b',rot=(0,0,0),sub=4):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=loc,rotation=rot)
    o=grab(m,parent,n); o.scale=sc_ if hasattr(sc_,'__len__') else (sc_,)*3; return o
def cone(loc,r1,r2,h,m,parent=None,n='c'):
    bpy.ops.mesh.primitive_cone_add(vertices=40,radius1=r1,radius2=r2,depth=h,location=loc); return grab(m,parent,n)
# ---------- sheep: faces +X, feet at z=0, fleece centre z~.75
def fleece(seed):
    r=random.Random(seed); bm=[]
    pts=[(Vector((0,0,.8)),.56)]
    N=46
    for i in range(N):
        z=1-2*(i+.5)/N; a=i*2.39996; q=math.sqrt(1-z*z)
        pts.append((Vector((q*math.cos(a)*.62,q*math.sin(a)*.5,.8+z*.46)),r.uniform(.17,.215)))
    for p,rad in pts:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=rad,location=p); bm.append(bpy.context.object)
    for o in bm:o.select_set(True)
    bpy.context.view_layer.objects.active=bm[0]; bpy.ops.object.join(); o=bpy.context.object
    bpy.ops.object.transform_apply(location=True)
    md=o.modifiers.new('r','REMESH'); md.mode='VOXEL'; md.voxel_size=.024; md.use_smooth_shade=True
    s=o.modifiers.new('s','SMOOTH'); s.iterations=4; s.factor=.5; dc=o.modifiers.new('d','DECIMATE'); dc.ratio=.3
    bpy.ops.object.modifier_apply(modifier='r'); bpy.ops.object.modifier_apply(modifier='s'); bpy.ops.object.modifier_apply(modifier='d')
    for p in o.data.polygons:p.use_smooth=True
    o.data.materials.clear(); o.data.materials.append(WOOL); return o
def sheep(n,scarf):
    root=obj(n,None); body=obj(n+'_b',None,root)
    f=fleece(hash(n)%99 if 0 else len(n)); f.parent=body
    legs=[]
    for x in(-.32,.32):
        for y in(-.22,.22):
            L=obj('leg',None,body); L.location=(x,y,.45); legs.append(L)
            c=cone((0,0,-.2),.075,.095,.42,FACE,L)
    head=obj(n+'_h',None,body); head.location=(.62,0,1.12)
    ball((.12,0,0),(.3,.27,.33),FACE,head); ball((.3,0,-.13),(.17,.19,.15),FACE,head)
    for dx,dy,dz,q in((-.02,0,.3,.2),(.06,.13,.27,.14),(.06,-.13,.27,.14),(-.1,.12,.25,.15),(-.1,-.12,.25,.15)): ball((dx,dy,dz),q,WOOL,head,sub=3)
    eyes=[]
    for s in(-1,1):
        E=obj('eye',None,head); E.location=(.355,s*.145,.06); eyes.append(E)
        ball((0,0,0),(.06,.075,.09),WHITE,E); ball((.035,0,0),(.04,.05,.065),BLACK,E); ball((.068,-.018,.028),.017,WHITE,E,sub=2)
        ball((.33,s*.2,-.09),(.03,.05,.035),BLUSH,head)
        ball((.45,s*.05,-.1),(.015,.018,.013),BLACK,head,sub=2)
        ball((0,s*.35,.02),(.09,.19,.06),FACE,head,rot=(s*-.45,0,0))
        # curled golden horn
        cu=bpy.data.curves.new('horn','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.075; cu.bevel_resolution=6; cu.use_fill_caps=True
        sp=cu.splines.new('POLY'); K=30; sp.points.add(K-1)
        for i in range(K):
            t=i/(K-1); a=math.pi*.5+t*math.pi*1.75; rr=.2-.1*t
            sp.points[i].co=(-.02+rr*math.cos(a),s*(.22+.13*t),.12+rr*math.sin(a),1); sp.points[i].radius=1-.8*t
        obj('horn',cu,head,GOLD)
    ball((-.68,0,.9),.15,WOOL,body,sub=3)
    bpy.ops.mesh.primitive_torus_add(major_radius=.3,minor_radius=.075,major_segments=48,location=(.52,0,.86),rotation=(0,.75,0)); grab(scarf,body,'scarf')
    ball((.76,0,.62),.095,GOLD if scarf!=GOLD else RED,body)
    return dict(root=root,body=body,head=head,legs=legs,eyes=eyes)
# ---------- horse: faces +X, hooves at z=0, back at z~1.62
COAT=mat('coat','B5622F',.6,sheen=.3); MANE=mat('mane','3B211B',.8); CREAM=mat('cream','F6DDBF',.7); HOOF=mat('hoof','2E1D1A',.4)
def blob(parts,m,parent):
    bpy.ops.object.select_all(action='DESELECT'); os_=[]
    for loc,sc_,rot in parts:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=1,location=loc,rotation=rot); o=bpy.context.object; o.scale=sc_; os_.append(o)
    for o in os_:o.select_set(True)
    bpy.context.view_layer.objects.active=os_[0]; bpy.ops.object.join(); o=bpy.context.object; bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    md=o.modifiers.new('r','REMESH'); md.mode='VOXEL'; md.voxel_size=.035; q=o.modifiers.new('s','SMOOTH'); q.iterations=9; q.factor=.6
    bpy.ops.object.modifier_apply(modifier='r'); bpy.ops.object.modifier_apply(modifier='s')
    return grab(m,parent,'blob')
def horse():
    root=obj('HORSE',None); body=obj('HB',None,root)
    blob([((-.55,0,1.15),(.55,.47,.5),(0,0,0)),((0,0,1.12),(.75,.45,.48),(0,0,0)),((.55,0,1.18),(.5,.45,.5),(0,0,0))],COAT,body)
    legs=[]
    for x in(-.68,.62):
        for y in(-.25,.25):
            g=obj('hl',None,body); g.location=(x,y,.95); legs.append(g)
            cone((0,0,-.36),.115,.2,.78,COAT,g); ball((0,0,-.02),(.2,.18,.24),COAT,g); cone((0,0,-.62),.135,.12,.2,CREAM,g); cone((0,0,-.85),.16,.13,.2,HOOF,g)
    hd=obj('HH',None,body); hd.location=(.72,0,1.4)
    blob([((.06,0,.08),(.36,.3,.4),(0,.4,0)),((.2,0,.38),(.27,.22,.42),(0,.4,0)),((.38,0,.74),(.32,.27,.32),(0,0,0)),((.6,0,.62),(.33,.21,.22),(0,.45,0))],COAT,hd)
    ball((.8,0,.5),(.21,.22,.19),CREAM,hd); ball((.635,0,.83),(.2,.075,.16),CREAM,hd,rot=(0,.62,0))
    eyes=[]
    for q in(-1,1):
        E=obj('eye',None,hd); E.location=(.55,q*.235,.8); E.rotation_euler=(0,0,q*.75); eyes.append(E)
        ball((0,0,0),(.055,.085,.105),WHITE,E); ball((.032,0,0),(.038,.06,.078),BLACK,E); ball((.064,-.02,.03),.02,WHITE,E,sub=2)
        ball((.97,q*.09,.55),(.025,.028,.035),HOOF,hd,sub=2); ball((.68,q*.2,.6),(.05,.035,.04),BLUSH,hd)
        c=cone((.26,q*.17,1.1),.1,.015,.32,COAT,hd); c.rotation_euler=(q*-.22,-.1,0)
        c=cone((.3,q*.175,1.09),.055,.01,.22,BLUSH,hd); c.rotation_euler=(q*-.22,-.1,0)
    for i in range(9): # mane down the crest, forelock last
        t=i/8; ball((.3-.52*t+.1*math.sin(t*3),.04*(-1)**i,1.06-.88*t),(.15,.13,.17),MANE,hd,sub=3)
    for d in((.42,.05,1.06),(.5,-.05,1.0),(.56,.02,.93)): ball(d,(.13,.1,.09),MANE,hd,sub=3)
    tl=obj('HT',None,body); tl.location=(-1.02,0,1.36)
    blob([((-.08-.3*math.sin(t*1.7),0,.06-.95*t*t),(.13+.07*math.sin(t*3),)*3,(0,0,0)) for t in [i/8 for i in range(9)]],MANE,tl)
    # red saddle cloth with gold hem, collar and bell
    for sx,m,g in((.44,GOLD,.0),(.4,RED,.018)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=1,depth=1,location=(-.05,0,1.13),rotation=(0,math.pi/2,0)); o=grab(m,body,'cloth'); o.scale=(.515+g,.485+g,sx*2)
        import bmesh; bm=bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if abs(f.normal.z)>.9 or f.calc_center_median().x>(.32 if m==GOLD else .22)],context='FACES'); bm.to_mesh(o.data); bm.free()
        md=o.modifiers.new('t','SOLIDIFY'); md.thickness=.03; md.offset=1
    bpy.ops.mesh.primitive_torus_add(major_radius=.33,minor_radius=.06,major_segments=48,location=(.13,0,.22),rotation=(0,.5,0)); grab(RED,hd,'collar')
    ball((.43,0,.0),.12,GOLD,hd)
    return dict(root=root,body=body,head=hd,legs=legs,eyes=eyes,tail=tl)
# ---------- text
TF=bpy.data.fonts.load(S+'/f/TitanOne-Regular.ttf'); HF=bpy.data.fonts.load(S+'/f/Huninn-Regular.ttf')
def text(s,font,size,m,ext,bev,off=0):
    c=bpy.data.curves.new('t','FONT'); c.body=s; c.font=font; c.size=size; c.extrude=ext; c.bevel_depth=bev; c.bevel_resolution=4; c.offset=off
    c.align_x='CENTER'; return obj('T_'+s,c,None,m)
XS=[-2.62,-.87,.87,2.62]; H=3.5
def digit(ch,x,m):
    root=obj('D_'+ch,None); root.location=(x,0,0)
    t=text(ch,TF,2.4,m,.3,.07); t.parent=root; t.rotation_euler=(math.pi/2,0,0)
    bpy.context.view_layer.update(); bb=[Vector(b) for b in t.bound_box]
    x0,x1=min(b.x for b in bb),max(b.x for b in bb); y0,y1=min(b.y for b in bb),max(b.y for b in bb)
    sy=H/(y1-y0); sx=1.62/(x1-x0); t.scale=(sx,sy,1.0); t.location=(-(x0+x1)/2*sx,0,-y0*sy)
    for yy in(-.375,.375):
        k=text(ch,TF,2.4,RED if m==GOLD else GOLD,0,.022,-.1); k.data.fill_mode='NONE'; k.parent=root; k.rotation_euler=t.rotation_euler; k.scale=t.scale; k.location=(t.location.x,yy,t.location.z)
    return root
D=[digit('2',XS[0],RED),digit('0',XS[1],RED),digit('2',XS[2],RED),digit('6',XS[3],BLUE)]; D7=digit('7',XS[3],GOLD)
# ---------- animation helpers
def key(o,p,f,v=None):
    if v is not None:setattr(o,p,v)
    o.keyframe_insert(p,frame=f)
def ease(t): t=max(0,min(1,t)); return t*t*(3-2*t)
def spring(t,k=5.5,w=17): return 0 if t<=0 else 1-math.exp(-k*t)*math.cos(w*t)
FPS=24; T0=132  # the turn of the year
# ---------- landscape
bpy.ops.mesh.primitive_grid_add(x_subdivisions=220,y_subdivisions=220,size=110,location=(0,0,0)); g=grab(SNOW,None,'ground')
for v in g.data.vertices:
    x,y=v.co.x,v.co.y; d=max(0,abs(y)-1.6)
    v.co.z=-.02+(.12*math.sin(x*.7+1)*math.cos(y*.6)+.05*math.sin(x*1.9+y))*min(1,d/2)+ (0 if y>-2 else -.02*(y+2)**2 if y>-7 else -.5)
def hill(x,y,rx,rz,m): ball((x,y,-.6),(rx,5,rz),m,sub=6)
hill(-9,24,11,5.2,HILL2); hill(9,26,12,6.2,HILL2); hill(0,30,14,4.4,HILL2)
hill(-8,15,7,2.9,HILL1); hill(8.5,16,7.5,3.3,HILL1)
for x,y,s in((-5.2,5,1.25),(-4.1,7.5,.95),(5.3,6,1.35),(4.2,8.5,.9),(-6.2,9,1.4),(6.6,10,1.4),(-2.6,11,.8),(2.4,12,.8)):
    cone((x,y,.3*s),.13*s,.11*s,.7*s,TRUNK)
    for k in range(3): cone((x,y,(1+.62*k)*s),(.85-.2*k)*s,.05,1.05*s,TREE); cone((x,y,(1.27+.62*k)*s),(.5-.14*k)*s,.03,.62*s,SNOW)
BULB=[mat('bl%d'%i,h,.5,emit=e) for i,(h,e) in enumerate((('FFC35A',7),('FF6A4A',6),('FFE7B0',7)))]
WIN=mat('win','FFB648',.5,emit=5); WALL=mat('wall','C98B6B',.8); ROOF=mat('roof','F4EEF2',.8)
def trim(x,y,s_):
    for k in range(3):
        for i in range(9):
            a=i*2*math.pi/9+k*.5; q=(.78-.2*k)*s_; ball((x+q*math.cos(a),y+q*math.sin(a),(.62+.62*k)*s_+.05*math.sin(i*2)),.05*s_,BULB[(i+k)%3],sub=2)
    ball((x,y,2.98*s_),.13*s_,BULB[0],sub=2)
for q in((-5.2,5,1.25),(5.3,6,1.35),(-6.2,9,1.4),(6.6,10,1.4),(-4.1,7.5,.95),(4.2,8.5,.9)): trim(*q)
def box(loc,dim,m,rot=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=(0,0,rot)); o=bpy.context.object; o.scale=dim; o.data.materials.append(m); return o
for x,y,z,s_ in((-3.4,12.5,1.55,1.0),(3.1,13.2,1.7,1.1),(-5.6,13,2.1,.85)):
    box((x,y,z+.3*s_),(1.5*s_,1.1*s_,1.3*s_),WALL)
    bpy.ops.mesh.primitive_cylinder_add(vertices=3,radius=1.02*s_,depth=1.4*s_,location=(x,y,z+1.35*s_),rotation=(math.pi/2,0,0)); o=grab(ROOF,None,'roof'); o.scale=(1.05,.75,1)
    for p in o.data.polygons:p.use_smooth=False
    for dx in(-.36,.36): box((x+dx*s_,y-.56*s_,z+.45*s_),(.34*s_,.05,.42*s_),WIN)
    box((x+.4*s_,y,z+1.75*s_),(.22*s_,.22*s_,.7*s_),WALL)
hill(-11,-36,13,5.5,HILL2); hill(10,-38,14,6.5,HILL2); hill(0,-44,16,5,HILL2); hill(-15,-27,8,3,HILL1); hill(14,-28,8,3.4,HILL1)
hill(-34,-6,9,5,HILL2); hill(34,-4,9,5.5,HILL2); hill(-30,14,9,5,HILL2); hill(31,15,9,4.5,HILL2)
for x,y,q in((-7,-21,1.5),(-4,-24,1.2),(5.5,-22,1.5),(8.5,-24,1.8),(1,-27,1.3),(-10,-24,1.8),(-14,-2,1.5),(-16,4,1.8),(15,-3,1.6),(17,5,1.8)):
    cone((x,y,.3*q-.4),.13*q,.11*q,.7*q,TRUNK)
    for k in range(3): cone((x,y,(1+.62*k)*q-.4),(.85-.2*k)*q,.05,1.05*q,TREE); cone((x,y,(1.27+.62*k)*q-.4),(.5-.14*k)*q,.03,.62*q,SNOW)
MOON=mat('moon','FFF1C9',1,emit=1.6); moon=ball((-6.6,43,24.5),1.5,MOON,sub=5)
for f in range(1,END+1,3): key(moon,'location',f,(-6.6-3*ease((f-T0)/50),43,24.5+16*ease((f-T0)/50)))
FL=mat('flake','FFFFFF',.6,emit=.5)
for i in range(130):
    o=ball((0,0,0),1,FL,sub=1); x,y=random.uniform(-6,6),random.uniform(-4,7); z0=random.uniform(0,12); v=random.uniform(.6,1.1); ph=random.uniform(0,6); s_=random.uniform(.018,.042)
    pz=None
    for f in range(1,T0+40,2):
        z=(z0-v*f/FPS)%12; wrap=pz is not None and z>pz; pz=z
        key(o,'location',f,(x+.25*math.sin(f/22+ph),y,z)); key(o,'scale',f,(0 if wrap or z>11.7 or z<.2 else s_*(1-ease((f-T0-10)/28)),)*3)
SUN=mat('sun','FF7A2E',1,emit=1.0); sun=ball((0,34,-6),3.6,SUN,sub=5)
STAR=mat('star','FFF6DA',1,emit=6); stars=[]
for i in range(95):
    stars.append(ball((random.uniform(-15,15),44,random.uniform(6,34)),random.choice([.04,.055,.075,.11]),STAR,sub=1))
# impacts on digits: list of (frame, strength)
imp=[[] for _ in range(4)]
BLINK=[20,66,100,150,205,250,288,322,362]
def hops(sh,start,dur,size,pts,hs,spin=(),face=None):
    """pts: [(x,y,z)], hop i goes pts[i]->pts[i+1], durations list"""
    return dict(sh=sh,start=start,dur=dur,size=size,pts=pts,hs=hs,spin=spin)
L=-6.6; top=H+.02
def track(sh,size,segs,yaw,hold_after=True):
    """segs: list of (f0,f1,p0,p1,h,spin)"""
    r,b=sh['root'],sh['body']; prev_land=-99
    for f in range(1,END+1):
        seg=next((s for s in segs if s[0]<=f<s[1]),None)
        if seg:
            f0,f1,p0,p1,h,sp=seg; t=(f-f0)/(f1-f0); P=[p0[i]+(p1[i]-p0[i])*t for i in range(3)]; P[2]+=4*h*t*(1-t); P[0]-=(1.5 if sp>1 else 0)*4*t*(1-t)
            v=(1-2*t); sz=1+.13*abs(v) ; pitch=-v*.32+sp*2*math.pi*ease(t); leg=.75*math.sin(math.pi*t)
            if t<.12: sz=.8+.33*t/.12
        else:
            before=[s for s in segs if s[1]<=f]
            if before:
                s=before[-1]; P=list(s[3]); dt=(f-s[1])/FPS; sz=1-.3*math.exp(-6*dt)*math.cos(15*dt); sz+=.018*math.sin(f*.2+size*9)
                if f>=T0-16 and f<T0 and size>1.1: sz=.74
            else: P=list(segs[0][2]); sz=1
            pitch=0; leg=0
        key(r,'location',f,P); y=yaw(f); key(r,'rotation_euler',f,(0,0,y)); key(r,'scale',f,(size,)*3)
        key(b,'rotation_euler',f,(0,pitch,0)); q=1/math.sqrt(sz); key(b,'scale',f,(q,q,sz))
        for i,l in enumerate(sh['legs']): key(l,'rotation_euler',f,(0,(leg if i<2 else -leg),0))
        key(sh['head'],'rotation_euler',f,(0,.06*math.sin(f*.17+size),.13*math.sin(f*.09+size*5) if f>262 else 0))
        bl=any(abs(f-(B+int(size*7)%5))<=1 for B in BLINK); happy=f>186 and False
        for e in sh['eyes']: key(e,'scale',f,(1,1,.12 if bl else 1))
def run(start,d,n=5,p0=-5.4,pe=7.4):
    P=[(L+.6,0,0)]+[(x,0,top) for x in XS]+[(7.4,0,0)]; P[0]=(p0,0,0); P[-1]=(pe,0,0)
    segs=[]
    for i in range(n):
        segs.append((start+i*d,start+(i+1)*d,P[i],P[i+1],1.15 if i else .9,0))
        if i<4: imp[i].append((start+(i+1)*d,1))
    return segs
sA,sB,sC=sheep('A',RED),sheep('BB',GOLD),sheep('CCC',RED)
base=lambda f:-.72
turn=lambda a,b,end:(lambda f:-.72+(end+.72)*ease((f-a)/(b-a)))
segA=run(3,12,5,-5.4,8.9); segB=run(27,12,5,-7.2,7.3)
# return for the tableau: from the left/right wings
def back(segs,f0,frm,to,di):
    segs.append((f0,f0+26,frm,to,5,0)); imp[di].append((f0+26,1))
HX=-1.62; HB=1.62
segA.append((190,216,(8.9,0,0),(HX-.1,0,top+HB),4.6,0)); back(segB,206,(7.3,0,0),(XS[2],0,top),2)
segC=run(60,14,4,-9.1)
land7=T0+42
segC.append((T0,land7,(XS[3],0,top-1.6),(XS[3],0,top),4.6,2)); imp[3].append((land7,1.3))
def home(w0,w1,a,b,end): return lambda f:-.72-1.7*ease((f-w0)/(w1-w0))+(end+2.42)*ease((f-a)/(b-a))
def lively(segs,frames,h,d=11):
    P=segs[-1][3]
    for q in frames:
        w=q if isinstance(q,tuple) else (q,h,0); dd=d if not w[2] else 20
        segs.append((w[0],w[0]+dd,P,P,w[1],w[2]))
lively(segA,[228,244,266,280,294,316,330,344,366],.55); lively(segB,[250,273,287,301,(318,1.5,1),345,359,373],.7)
lively(segC,[196,212,226,259,280,(296,1.35,-1),323,337,351,365],.6)
for sg,di in((segB,2),(segC,3)):
    for q in sg:
        if q[0]>190 and q[2]==q[3]: imp[di].append((q[1],.45))
track(sA,.92,segA,home(150,180,236,256,-1.35)); track(sB,.92,segB,home(158,190,242,262,-1.55)); track(sC,1.22,segC,turn(236,262,-1.8))
# the horse: watches from the snow, then leaps up as host of the year
HS=horse(); J0,J1=160,186; imp[0].append((J1,1.1)); imp[1].append((J1,1.1))
G=(-4.7,2.0,0); TOPP=(HX,0,top); aL=[q[1] for q in segA if q[1]>=216]
for f in range(1,END+1):
    t=(f-J0)/(J1-J0); z=1
    if t<0:
        P=list(G); pr=max(0,math.sin(f*.21))**2; z=1+.012*math.sin(f*.2)-(.16*ease((f-J0+9)/7) if f>J0-9 else 0); pit=0; lg=(0,-.55*pr if f<J0-12 else 0,0,0)
    elif t<1:
        P=[G[i]+(TOPP[i]-G[i])*t for i in range(3)]; P[2]+=4*3.3*t*(1-t); pit=-.42*(1-2*t); z=1+.08*abs(1-2*t); k=.8*math.sin(math.pi*t); lg=(k,k*.8,-k,-k*.8)
    else:
        dt=(f-J1)/FPS; P=list(TOPP); z=1-.24*math.exp(-6*dt)*math.cos(15*dt)+.01*math.sin(f*.2); pit=0; pr=max(0,math.sin((f-262)*.2))**2 if f>262 else 0; lg=(0,0,0,-.7*pr if f>262 else 0)
        for a in aL:
            if f>=a: q=(f-a)/FPS; z-=(.13 if a==216 else .05)*math.exp(-7*q)*math.cos(16*q)
    yaw=-.62+.12*ease((f-240)/20)
    key(HS['root'],'location',f,P); key(HS['root'],'rotation_euler',f,(0,0,yaw)); q=1/math.sqrt(z); key(HS['body'],'scale',f,(q,q,z)); key(HS['body'],'rotation_euler',f,(0,pit,0))
    for l,v in zip(HS['legs'],lg): key(l,'rotation_euler',f,(0,v,0))
    look=-.35*ease((f-225)/30); key(HS['head'],'rotation_euler',f,(0,.07*math.sin(f*.2)+.06*math.sin(f*.09),look+.09*math.sin(f*.07)))
    key(HS['tail'],'rotation_euler',f,(.45*math.sin(f*.23),0,.2*math.sin(f*.17)))
    bl=any(abs(f-b-3)<=1 for b in BLINK)
    for e in HS['eyes']: key(e,'scale',f,(1,1,.12 if bl else 1))
    # sheep A rides the horse: follow the back as it gives
    if f>=216 and not any(a<=f<b for a,b,*_ in segA): key(sA['root'],'location',f,(HX-.1,0,top+HB*z))
# big sheep presses the 6 down: override z while standing on it
r=sC['root']
def h6(f):
    t0=116
    if f<t0:return 1
    if f<T0-4: return 1-.46*spring((f-t0)/FPS,7,12)
    return max(.02,.54*(1-(f-(T0-4))/4))
for f in range(116,T0): key(r,'location',f,(XS[3],0,H*max(h6(f),.35)+.02))
for i,d in enumerate(D):
    for f in range(1,END+1):
        z=1; dx=0
        for a,s in imp[i]:
            if f>=a: dt=(f-a)/FPS; z-=.2*s*math.exp(-5.5*dt)*math.cos(18*dt)*min(1,(dt+.03)/.04)
        if i==3:
            z*=h6(f)
            if 118<f<T0: dx=.05*math.sin(f*2.6)*(f-116)/16
        q=1/math.sqrt(max(z,.3)); key(d,'scale',f,(min(q,1.25),min(q,1.25),z)); key(d,'location',f,(XS[i]+dx,0,0))
    if i==3:
        for o in [d]+list(d.children):
            o.hide_render=False;o.keyframe_insert('hide_render',frame=1);o.hide_render=True;o.keyframe_insert('hide_render',frame=T0)
for f in range(1,END+1):
    z=.001 if f<T0-1 else max(.02,spring((f-T0+2)/FPS,4.2,13))
    for a,s in imp[3]:
        if a>T0 and f>=a: dt=(f-a)/FPS; z-=.2*s*math.exp(-5.5*dt)*math.cos(18*dt)
    q=1/math.sqrt(max(z,.4)); key(D7,'scale',f,(q,q,z) if f>=T0-1 else (.001,)*3); key(D7,'rotation_euler',f,(0,0,2*math.pi*(ease((f-T0)/22)-1)))
# ---------- captions
def pop(o,a,b=None,loc=None,amp=1):
    for f in range(1,END+1):
        s=max(.001,spring((f-a)/FPS,6.5,15)) if f>=a else .001
        if b and f>=b: s=max(.001,1-(f-b)/4)
        key(o,'scale',f,(s*amp,)*3)
for s,a,b in(('一隻羊',13,35),('兩隻羊',37,68),('三隻羊…',74,126)):
    t=text(s,HF,1.3,TXTN,.03,.012,0); t.location=(0,.86,-3); t['hud']=1; pop(t,a,b,amp=.235)
for i,ch in enumerate('新年快樂'):
    t=text(ch,HF,1.95,TRED,.12,.03,.006); t.rotation_euler=(math.pi/2,0,0); t.location=((i-1.5)*1.92,-.4,8.55); pop(t,T0+124+i*5)
    k=text(ch,HF,1.95,TXT,.0,.12,0); k.rotation_euler=(math.pi/2,0,0); k.location=((i-1.5)*1.92,-.22,8.55); pop(k,T0+124+i*5)
for i,(q,y) in enumerate((('馬兒還在',-2.9),('羊羊先來湊熱鬧',-5.2))):
    t=text(q,HF,1.2 if i==0 else .98,TRED,.06,.016,.004); t.rotation_euler=(math.radians(58),0,0); t.location=(0,y,.0 if i==0 else -.25); pop(t,T0+152+i*9)
# ---------- confetti (ballistic + drag)
star=bpy.data.meshes.new('st'); vs=[(math.cos(a)*r_,math.sin(a)*r_,0) for i in range(10) for a,r_ in[(i*math.pi/5,1 if i%2==0 else .45)]]; star.from_pydata(vs,[],[tuple(range(10))])
sq=bpy.data.meshes.new('sq'); sq.from_pydata([(-.7,-1,0),(.7,-1,0),(.7,1,0),(-.7,1,0)],[],[(0,1,2,3)])
CM=[GOLD,RED,mat('c3','FFD9C0',.5),mat('c4','57B7A8',.4)]; pcs=[]
for me in(star,sq):
    for m in CM:
        q=me.copy(); q.materials.append(m); pcs.append(q)
for i in range(190):
    o=obj('cf',random.choice(pcs[:4] if i%3 else pcs[4:])); s=random.uniform(.07,.14)
    a=random.uniform(0,2*math.pi); sp=random.uniform(3,13); el=random.uniform(.55,1.45)
    vx,vy,vz=sp*math.cos(a)*math.cos(el)-1.2,sp*math.sin(a)*math.cos(el)*.5,sp*math.sin(el)*1.5; kd=1.7; tv=random.uniform(.5,1.1); ph=random.uniform(0,6); w=[random.uniform(-6,6) for _ in range(3)]
    for f in range(T0-2,END+1,2):
        t=max(0,(f-T0)/FPS); e=(1-math.exp(-kd*t))/kd
        x=XS[3]+vx*e*1.6+.25*math.sin(t*2+ph)*min(1,t); y=-.3+vy*e; z=1.2+(vz+tv)*e*1.25-tv*t
        zz=max(.03,z); fr=t if z>.03 else 0
        key(o,'location',f,(x,y,zz)); key(o,'scale',f,(s if t>0 and z>.0 else .0001,)*3)
        key(o,'rotation_euler',f,(w[0]*t+ph,w[1]*t,w[2]*t))
# ---------- sun, sky, lights
for f in range(1,END+1,3):
    u=ease((f-T0)/62); key(sun,'location',f,(0,34,-6+13.2*u))
    for s in stars[:0]:pass
for s in stars:
    b=s.scale[0]; j=random.randint(0,20)
    key(s,'scale',T0+j,(b,)*3); key(s,'scale',T0+22+j,(.0001,)*3)
w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear(); N=nt.nodes.new; K=nt.links.new
tc=N('ShaderNodeTexCoord'); sep=N('ShaderNodeSeparateXYZ'); K(tc.outputs['Generated'],sep.inputs[0])
def ramp(st):
    r=N('ShaderNodeValToRGB'); e=r.color_ramp.elements
    while len(e)<len(st): e.new(.5)
    for x,(p,c) in zip(e,st): x.position=p; x.color=srgb(c)
    K(sep.outputs['Z'],r.inputs[0]); return r
nr=ramp([(0,'5B62A8'),(.12,'39408C'),(.3,'1B2160'),(.6,'0D1140')]); dr=ramp([(0,'FFC48A'),(.1,'FFA98A'),(.24,'F59AA6'),(.42,'A7A4DC'),(.8,'6FA0E0')])
mx=N('ShaderNodeMix'); mx.data_type='RGBA'; bg=N('ShaderNodeBackground'); ou=N('ShaderNodeOutputWorld')
ci=[i for i in mx.inputs if i.type=='RGBA']; K(nr.outputs[0],ci[0]); K(dr.outputs[0],ci[1]); K([o for o in mx.outputs if o.type=='RGBA'][0],bg.inputs[0]); K(bg.outputs[0],ou.inputs[0])
def lamp(n,t,loc,rot,c,**k):
    l=bpy.data.lights.new(n,t); l.color=srgb(c)[:3]
    for a,b in k.items(): setattr(l,a,b)
    o=obj(n,l); o.location=loc; o.rotation_euler=rot; return l
key_=lamp('key','AREA',(-6,-9,12),(math.radians(42),0,math.radians(-33)),'CFDcFF',size=6)
rim=lamp('rim','AREA',(5,7,8),(math.radians(-55),0,math.radians(-35)),'FFB070',size=5)
fill=lamp('fill','AREA',(7,-9,4),(math.radians(75),0,math.radians(38)),'FFD8C0',size=8)
nc,dc=srgb('B9CBFF'),srgb('FFE3BD')
for f in range(1,END+1,3):
    u=ease((f-T0)/50)
    fac=mx.inputs[0]; fac.default_value=u; fac.keyframe_insert('default_value',frame=f)
    bg.inputs[1].default_value=.75+.2*u; bg.inputs[1].keyframe_insert('default_value',frame=f)
    key_.energy=900+750*u; key_.keyframe_insert('energy',frame=f); key_.color=[a+(b-a)*u for a,b in zip(nc[:3],dc[:3])]; key_.keyframe_insert('color',frame=f)
    rim.energy=250+1100*u; rim.keyframe_insert('energy',frame=f); fill.energy=160+160*u; fill.keyframe_insert('energy',frame=f)
# ---------- camera
cd=bpy.data.cameras.new('cam'); cam=obj('cam',cd); sc.camera=cam; cd.sensor_fit='HORIZONTAL'; cd.lens=62
for o in bpy.data.objects:
    if o.get('hud'): o.parent=cam
    if o.type=='LIGHT': o.visible_camera=False
# frame: azimuth deg (0 = front, + = to the right), ground distance, height, aim xyz
WP=[(1,-38,9.5,2.3,-3.6,0,2.9),(26,-20,11,4.4,-1.6,0,4.0),(50,14,13.5,7.2,0,0,3.7),(80,34,20,12.5,0,1,2.6),(100,30,15,7.0,.9,0,3.2),(120,16,9.2,2.2,2.1,0,3.0),
(134,10,9.6,2.0,2.2,0,3.5),(150,24,15.0,4.6,.9,0,4.6),(176,95,15.5,8.2,.3,0,3.9),(204,190,15.0,10.2,0,0,3.4),(232,290,15.5,8.2,0,0,3.8),(258,350,16.6,6.4,0,0,4.6),(276,363,17.1,6.1,0,0,4.7),(330,358,16.7,6.1,0,0,4.7),(384,361.5,16.3,6.2,0,0,4.7)]
def pchip(xs,ys,x):
    n=len(xs); h=[xs[i+1]-xs[i] for i in range(n-1)]; d=[(ys[i+1]-ys[i])/h[i] for i in range(n-1)]; m=[0]*n
    for i in range(1,n-1):
        if d[i-1]*d[i]>0:
            w1,w2=2*h[i]+h[i-1],h[i]+2*h[i-1]; m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
    m[0]=d[0]*.6
    i=max(k for k in range(n-1) if xs[k]<=x); t=(x-xs[i])/h[i]
    return (1+2*t)*(1-t)**2*ys[i]+t*(1-t)**2*h[i]*m[i]+t*t*(3-2*t)*ys[i+1]+t*t*(t-1)*h[i]*m[i+1]
from mathutils import Matrix
FT=[w[0] for w in WP]
raw=[[pchip(FT,[w[k] for w in WP],f) for k in range(1,7)] for f in range(1,END+1)]
def sm(i,k): # gimbal-like smoothing
    W=[(j,math.exp(-(j/4)**2)) for j in range(-9,10)]; return sum(w*raw[min(max(i+j,0),END-1)][k] for j,w in W)/sum(w for _,w in W)
P=[[sm(i,k) for k in range(6)] for i in range(END)]
prev=None
for f in range(1,END+1):
    az,d,h,ax,ay,az_=P[f-1]; a=math.radians(az); sh=.14*math.exp(-(f-T0)/6)*math.sin(f*2.4) if f>=T0 else 0
    v=P[min(f+2,END-1)][0]-P[max(f-4,0)][0]; bank=math.radians(max(-7,min(7,v*.28)))
    aim=Vector((ax,ay,az_)); p=Vector((ax+math.sin(a)*d+sh,ay-math.cos(a)*d,h+sh+.05*math.sin(f/11)))
    q=(aim-p).to_track_quat('-Z','Y').to_matrix()@Matrix.Rotation(bank,3,'Z')
    e=q.to_euler('XYZ',prev) if prev else q.to_euler(); prev=e.copy()
    key(cam,'location',f,p); key(cam,'rotation_euler',f,e)
# linear interpolation everywhere
from bpy_extras import anim_utils
for ac in bpy.data.actions:
    for la in ac.layers:
        for st in la.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation='CONSTANT' if fc.data_path=='hide_render' else 'LINEAR'
# ---------- render
for m in bpy.data.materials:
    if m.name!='win': m.cycles.emission_sampling='NONE'
sc.render.engine='CYCLES'; c=sc.cycles; c.device='CPU'; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=3; c.diffuse_bounces=2; c.glossy_bounces=3; c.use_adaptive_sampling=True; c.adaptive_threshold=.05; c.denoising_quality='BALANCED'; c.denoising_prefilter='FAST'
c.caustics_reflective=False; c.caustics_refractive=False
sc.render.use_motion_blur=True; sc.render.motion_blur_shutter=.35; sc.render.use_persistent_data=True
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Punchy'
sc.view_settings.exposure=.8
sc.render.fps=FPS; sc.frame_start=1; sc.frame_end=END
sc.render.resolution_x=1080; sc.render.resolution_y=1920
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=S+'/newyear.blend')
