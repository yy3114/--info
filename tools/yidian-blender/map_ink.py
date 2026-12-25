"""彩色地圖 → 羊皮紙墨線稿: python map_ink.py <render_dir> <media_dir>"""
import sys,cv2,numpy as np,glob
from PIL import Image
S,D=sys.argv[1:3]; rng=np.random.default_rng(4)
im=cv2.imread(S+'/map.png')[:,:,:3]; H,W=im.shape[:2]; sea=cv2.resize(cv2.imread(S+'/mapmask.png',0),(W,H)).astype(np.float32)/255
def fbm(o,b=4):
    a=np.zeros((H,W),np.float32)
    for i in range(o): k=b*2**i; a+=cv2.resize(rng.random((k*5//4+2,k+2)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)/2**i
    return (a-a.min())/(a.max()-a.min())
sm=im.copy()
for _ in range(3): sm=cv2.bilateralFilter(sm,7,38,7)
g=cv2.cvtColor(sm,cv2.COLOR_BGR2GRAY).astype(np.float32)/255; g=np.clip(g*1.1,0,1)
dog=cv2.GaussianBlur(g,(0,0),.9)-.985*cv2.GaussianBlur(g,(0,0),1.9); ink=np.clip(1-(-dog+.004)*42,0,1); ink=np.where(dog>.0,1,ink)
coast=cv2.morphologyEx((sea>.5).astype(np.uint8),cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8)); ls=sea>.5
dist=cv2.distanceTransform(ls.astype(np.uint8),cv2.DIST_L2,5)
wob=fbm(4,6)*9; rip=np.ones((H,W),np.float32)
for d,a in((7,.55),(14,.36),(23,.22)): rip-=a*np.exp(-((dist+wob*.5-2-d)/1.0)**2)*ls   # 海岸水波線
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
w=np.sin((yy+5*np.sin(xx/15))/11*np.pi); cell=fbm(3,16); rip-=.4*((w>.955)&(cell>.6)&(dist>38))
shade=np.clip(.5+g*.75,0,1.05); shade=np.where(ls,1,shade)
paper=np.array([138,195,231],np.float32)*(.86+.2*fbm(6)[...,None]); grain=rng.normal(0,2.6,(H,W,1)).astype(np.float32)
st=fbm(3,3); paper*=(1-.13*np.exp(-((st-.62)/.035)**2))[...,None]
line=np.minimum(np.where(ls,1,ink),1-.85*cv2.GaussianBlur(coast.astype(np.float32),(0,0),.7)*1.0)*np.clip(rip,0,1)
inkc=np.array([28,48,78],np.float32); base=paper*shade[...,None]*np.where(ls,.955,1)[...,None]+grain
tint=im.astype(np.float32)*.13+base*.87; out=tint*line[...,None]+inkc*(1-line[...,None])
e=np.minimum(np.minimum(xx,W-xx),np.minimum(yy,H-yy))+fbm(5,8)*60-30; burn=np.clip(e/70,0,1)[...,None]; out=out*(.42+.58*burn**.6)
Image.fromarray(np.clip(out,0,255).astype(np.uint8)[:,:,::-1]).save(D+'/ink.webp',quality=80,method=6)
Image.open(S+'/map.png').convert('RGB').save(D+'/map.webp',quality=82,method=6)
def atlas(n,cols,size,q):
    F=sorted(glob.glob(f'{S}/{n}*.png'))
    if not F: return
    A=Image.new('RGBA',(cols*size,-(-len(F)//cols)*size))
    for i,f in enumerate(F): A.paste(Image.open(f).convert('RGBA').resize((size,size),Image.LANCZOS),(i%cols*size,i//cols*size))
    A.save(f'{D}/{n}.webp',quality=q,method=6)
atlas('chest',4,360,84); atlas('relic',4,200,88)
for n in('dial','needle'):
    if glob.glob(f'{S}/{n}.png'): Image.open(f'{S}/{n}.png').convert('RGBA').resize((720,720),Image.LANCZOS).save(f'{D}/{n}.webp',quality=86,method=6)
