"""捲軸的一支軸：捲起的羊皮紙＋木軸頭＋銅環。python scroll.py <out.webp> [samples]"""
import bpy, sys, math, os, tempfile
from mathutils import Vector
out=sys.argv[1]; N=int(sys.argv[2]) if len(sys.argv)>2 else 48
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def mat(n,cols,rough,metal=0,scale=(1,1,1),bump=.15,ns=6):
    m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; b=t.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    c=t.nodes.new('ShaderNodeTexCoord'); p=t.nodes.new('ShaderNodeMapping'); p.inputs['Scale'].default_value=scale
    x=t.nodes.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value=ns; x.inputs['Detail'].default_value=9
    r=t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.32; r.color_ramp.elements[1].position=.68
    r.color_ramp.elements[0].color=(*cols[0],1); r.color_ramp.elements[1].color=(*cols[1],1)
    u=t.nodes.new('ShaderNodeBump'); u.inputs['Strength'].default_value=bump; u.inputs['Distance'].default_value=.05
    L=t.links.new; L(c.outputs['Object'],p.inputs[0]); L(p.outputs[0],x.inputs[0]); L(x.outputs[0],r.inputs[0]); L(r.outputs[0],b.inputs['Base Color']); L(x.outputs[0],u.inputs['Height']); L(u.outputs[0],b.inputs['Normal']); return m
paper=mat('paper',((.44,.27,.11),(.80,.60,.34)),.85,0,(1,1,.35),.25,3.2)
wood=mat('wood',((.07,.02,.01),(.24,.07,.03)),.35,0,(5,5,.6),.12)
gold=mat('gold',((.55,.32,.07),(.85,.58,.18)),.28,1)
def lathe(pts,m,n=96):
    v=[];f=[]
    for r,z in pts:
        for i in range(n): a=2*math.pi*i/n; v.append((r*math.cos(a),r*math.sin(a),z))
    for j in range(len(pts)-1):
        for i in range(n): k=(i+1)%n; f.append((j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i))
    me=bpy.data.meshes.new('l'); me.from_pydata(v,[],f); me.polygons.foreach_set('use_smooth',[True]*len(f)); o=bpy.data.objects.new('l',me); o.data.materials.append(m); sc.collection.objects.link(o)
# 紙捲：螺旋截面，外緣留一道紙邊；上下緣略不平
H=6.95; n=420; turns=3.2; v=[];f=[]; rows=60
for j in range(rows+1):
    for i in range(n+1):
        t=i/n; a=-1.15+2*math.pi*turns*t; r=.50+.16*t
        z=-H+2*H*j/rows
        if j in(0,rows): z+=.035*math.sin(a*2.3+j)+.02*math.sin(a*5.1)
        r+=.012*math.sin(z*1.7+a)+.006*math.sin(z*4.3+2*a); v.append((r*math.cos(a),r*math.sin(a),z))
for j in range(rows):
    for i in range(n): k=j*(n+1)+i; f.append((k,k+1,k+n+2,k+n+1))
me=bpy.data.meshes.new('p'); me.from_pydata(v,[],f); me.polygons.foreach_set('use_smooth',[True]*len(f)); o=bpy.data.objects.new('p',me); o.data.materials.append(paper); sc.collection.objects.link(o); o.modifiers.new('s','SOLIDIFY').thickness=.022
for s in(1,-1):
    lathe([(r,s*z) for r,z in((.0,6.6),(.30,6.6),(.30,7.0),(.44,7.02),(.44,7.10),(.30,7.14),(.26,7.22),(.40,7.34),(.45,7.48),(.40,7.62),(.24,7.72),(.0,7.74))],wood)
    lathe([(r,s*z) for r,z in((.30,6.98),(.50,7.0),(.52,7.05),(.50,7.10),(.30,7.12))],gold)
    lathe([(r,s*z) for r,z in((.0,7.88),(.10,7.86),(.15,7.79),(.13,7.72),(.0,7.68))],gold)
def light(p,e,s,c):
    l=bpy.data.lights.new('a','AREA'); l.energy=e; l.shape='RECTANGLE'; l.size=s; l.size_y=14; l.color=c; q=bpy.data.objects.new('a',l); q.location=p; q.rotation_euler=(Vector((0,0,0))-Vector(p)).to_track_quat('-Z','Z').to_euler(); sc.collection.objects.link(q)
light((-6.5,-4.2,0),1150,1,(1,.93,.8)); light((6,1.5,0),130,1.5,(1,.7,.45))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.9,.85,.75,1); w.node_tree.nodes['Background'].inputs[1].default_value=.13
c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=16; o=bpy.data.objects.new('c',c); o.location=(0,-20,0); o.rotation_euler=(math.pi/2,0,0); sc.collection.objects.link(o); sc.camera=o
sc.render.engine='CYCLES'; sc.cycles.samples=N; sc.cycles.use_denoising=True; sc.render.film_transparent=True; sc.view_settings.view_transform='Standard'
sc.render.resolution_x=160; sc.render.resolution_y=1600; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'
t=os.path.join(tempfile.mkdtemp(),'s.png'); sc.render.filepath=t; bpy.ops.render.render(write_still=True)
from PIL import Image
Image.open(t).save(out,quality=86,method=6)
