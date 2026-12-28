"""24 個地標立體圖 → 古地圖墨線淡彩圖集: python map_pop.py <render_dir> <media_dir>"""
import sys,cv2,numpy as np
from PIL import Image
S,D=sys.argv[1:3]; C=320; A=Image.new('RGBA',(6*C,4*C)); rng=np.random.default_rng(2)
def antique(rgb,keep,lo=.55,hi=.5):
    """古地圖色：只留紅、橙、土黃的一部分顏色，綠和藍一律變成褐黃"""
    x=np.clip(rgb,0,255).astype(np.uint8); h=cv2.cvtColor(x,cv2.COLOR_RGB2HSV); g=cv2.cvtColor(x,cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    w=(((h[...,0]<19)|(h[...,0]>168))&(h[...,1]>70)).astype(np.float32); w=cv2.GaussianBlur(w,(0,0),1)[...,None]*keep
    t=np.clip(lo+hi*g,0,1)[...,None]; return (np.array([92,58,32],np.float32)*(1-t)+np.array([244,220,172],np.float32)*t)*(1-w)+x*np.array([1,.92,.8],np.float32)*w
for k in range(24):
    im=np.array(Image.open(f'{S}/pop{k:02d}.png').convert('RGBA').resize((C-12,C-12),Image.LANCZOS)); im=cv2.copyMakeBorder(im,6,6,6,6,cv2.BORDER_CONSTANT,value=0)
    a=im[...,3].astype(np.float32)/255; rgb=im[...,:3].astype(np.float32)*a[...,None]+np.array([231,205,157],np.float32)*(1-a[...,None])
    sm=rgb.astype(np.uint8)
    for _ in range(2): sm=cv2.bilateralFilter(sm,7,34,6)
    g=cv2.cvtColor(sm,cv2.COLOR_RGB2GRAY).astype(np.float32)/255; g=np.clip(g*1.1,0,1)
    dog=cv2.GaussianBlur(g,(0,0),.9)-.985*cv2.GaussianBlur(g,(0,0),1.9); ink=np.clip(1-(-dog+.004)*46,0,1)
    m=(a>.5).astype(np.uint8); edge=cv2.GaussianBlur((cv2.dilate(m,np.ones((3,3),np.uint8))-cv2.erode(m,np.ones((3,3),np.uint8))).astype(np.float32),(0,0),.8)
    line=ink*(1-np.clip(edge*1.15,0,1)*.95)
    base=antique(sm,.42,.34,.8)+rng.normal(0,2,(C,C,1))
    out=base*line[...,None]+np.array([74,44,24],np.float32)*(1-line[...,None]); al=np.clip(np.maximum(cv2.GaussianBlur(a,(0,0),.6),edge*1.1),0,1)
    A.paste(Image.fromarray(np.dstack([np.clip(out,0,255),al*255]).astype(np.uint8),'RGBA'),(k%6*C,k//6*C))
A.save(D+'/pop.webp',quality=82,method=6)
# 挖到寶物時露出的底圖：由彩色地圖改成褐黃色（來源是 map.py map 的算圖或現有 map.webp）
if len(sys.argv)>3:
    m=np.array(Image.open(sys.argv[3]).convert('RGB')); o=antique(m,.6,.26,1.15); Image.fromarray(np.clip(o,0,255).astype(np.uint8)).save(D+'/map.webp',quality=82,method=6)
