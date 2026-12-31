import bpy,sys,os,time
S=os.path.dirname(os.path.abspath(__file__)); pct,spp,out=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]; fr=[int(x) for x in sys.argv[4].split(',')] if ',' in sys.argv[4] else list(range(*[int(x) for x in sys.argv[4].split('-')]))
bpy.ops.wm.open_mainfile(filepath=S+'/newyear.blend'); sc=bpy.context.scene; os.makedirs(S+'/'+out,exist_ok=True)
sc.render.resolution_percentage=pct; sc.cycles.samples=spp
if len(sys.argv)>5: sc.render.threads_mode='FIXED'; sc.render.threads=2; fr=fr[int(sys.argv[5])::2]
for f in fr:
    p=f'{S}/{out}/{f:04d}.png'
    if os.path.exists(p): continue
    t=time.time(); sc.frame_set(f); sc.render.filepath=p; bpy.ops.render.render(write_still=True); print('FRAME',f,round(time.time()-t,1),flush=True)
